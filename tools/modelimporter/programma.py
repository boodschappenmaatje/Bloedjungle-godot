#!/usr/bin/env python3
"""Bloedjungle Model Importer: het programma (venster).

Start een kleine lokale server (alleen op dit toestel, 127.0.0.1) en opent een eigen venster (Edge/Chrome in app-modus,
anders je browser). Niets gaat het internet op, behalve als je 'ontbrekende animaties zoeken' aanzet.

    python3 tools/modelimporter/programma.py            # venster openen
    python3 tools/modelimporter/programma.py --geen-venster --poort 8777   # alleen de server (tests)
Op Windows: de .exe uit de GitHub-workflow 'Model importer (Windows)' doet hetzelfde zonder Python.
"""
import argparse, json, os, re, shutil, subprocess, sys, threading, time, traceback, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

HIER = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

DATA = Path(os.environ.get("MODELIMPORTER_DATA") or (Path.home() / "Documents" / "Bloedjungle" / "importer"))
INBOX, UIT = DATA / "inbox", DATA / "uitvoer"
os.environ.setdefault("MODELIMPORTER_BIEB", str(DATA / "bibliotheek"))
os.environ.setdefault("MODELIMPORTER_CACHE", str(DATA / "cache"))
for d in (INBOX, UIT):
    d.mkdir(parents=True, exist_ok=True)

STANDAARD_WENSEN = dict(set="basis", maat="", zoek=True, auto=True, godot_map="", eigen=[])
JOBS = {}
LAATSTE_PING = [time.time()]
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".json": "application/json", ".md": "text/plain; charset=utf-8",
        ".glb": "model/gltf-binary", ".jpg": "image/jpeg", ".png": "image/png", ".css": "text/css"}


def wensen_laden():
    p = DATA / "wensen.json"
    try:
        return {**STANDAARD_WENSEN, **json.loads(p.read_text())}
    except Exception:
        return dict(STANDAARD_WENSEN)


def veilige_naam(n):
    return re.sub(r"[^A-Za-z0-9_.\-]+", "_", Path(n).name).strip("._") or "model"


def start_job(p):
    import importeer
    job = f"{int(time.time() * 1000)}"
    st = dict(id=job, status="bezig", log=[], rapport=None, fout=None, uit=None)
    JOBS[job] = st
    bestand = INBOX / veilige_naam(p["bestand"])
    naam = re.sub(r"[^A-Za-z0-9_]+", "_", bestand.stem).strip("_").lower()
    uit = UIT / naam
    st["uit"] = naam

    def log(*a):
        st["log"].append(" ".join(str(x) for x in a))

    def werk():
        try:
            if uit.exists():
                shutil.rmtree(uit)
            rap = importeer.verwerk(bestand, uit, set_=p.get("set", "basis") or "basis", eigen=p.get("eigen") or [],
                                    maat=(p.get("maat") or None), auto=bool(p.get("auto", True)), zoek_aan=bool(p.get("zoek", False)),
                                    naam=naam, plaatjes=False, log_fn=log)
            st["rapport"] = rap; st["status"] = "klaar"
        except Exception as e:
            st["fout"] = f"{type(e).__name__}: {e}"; st["log"].append(traceback.format_exc()[-800:]); st["status"] = "fout"
    threading.Thread(target=werk, daemon=True).start()
    return job


class H(BaseHTTPRequestHandler):
    server_version = "BloedjungleImporter"

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        d = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)

    def _bestand(self, pad):
        if not pad.is_file():
            self.send_response(404); self.end_headers(); return
        d = pad.read_bytes()
        self.send_response(200); self.send_header("Content-Type", MIME.get(pad.suffix.lower(), "application/octet-stream"))
        self.send_header("Content-Length", str(len(d))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(d)

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            return self._bestand(HIER / "ui.html")
        if u.path == "/api/ping":
            LAATSTE_PING[0] = time.time(); return self._json(dict(ok=True))
        if u.path == "/api/wensen":
            return self._json(wensen_laden())
        if u.path == "/api/status":
            st = JOBS.get(q.get("job", [""])[0])
            if not st:
                return self._json(dict(fout="onbekende opdracht"), 404)
            rap = st["rapport"]
            kort = None if not rap else {k: rap.get(k) for k in ("naam", "driehoeken", "materialen", "texturen", "glb_mb", "toegevoegd", "ontbrekend",
                                                                   "overgeslagen", "eigen", "waarschuwingen", "skelet", "alle_clips")}
            if kort and kort.get("skelet"):
                kort["skelet"] = {k: v for k, v in kort["skelet"].items() if k != "koppeling"}
            return self._json(dict(status=st["status"], log=st["log"], fout=st["fout"], uit=st["uit"], rapport=kort))
        if u.path.startswith("/uit/"):
            rel = unquote(u.path[5:]); pad = (UIT / rel).resolve()
            if UIT.resolve() not in pad.parents:
                self.send_response(403); self.end_headers(); return
            return self._bestand(pad)
        if u.path.startswith("/viewer/"):
            return self._bestand(HIER / "viewer" / u.path[8:])
        self.send_response(404); self.end_headers()

    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        n = int(self.headers.get("Content-Length", 0))
        if u.path == "/api/upload":
            naam = veilige_naam(q.get("naam", ["model.glb"])[0])
            if not naam.lower().endswith(".glb"):
                return self._json(dict(fout="Alleen .glb-bestanden (Meshy: kies 'GLB' bij het downloaden)."), 400)
            with open(INBOX / naam, "wb") as f:
                left = n
                while left > 0:
                    blok = self.rfile.read(min(1 << 20, left))
                    if not blok:
                        break
                    f.write(blok); left -= len(blok)
            return self._json(dict(bestand=naam))
        body = json.loads(self.rfile.read(n) or b"{}")
        if u.path == "/api/start":
            (DATA / "wensen.json").write_text(json.dumps({k: body.get(k, STANDAARD_WENSEN[k]) for k in STANDAARD_WENSEN}, indent=1))
            return self._json(dict(job=start_job(body)))
        if u.path == "/api/kopieer":
            naam = re.sub(r"[^A-Za-z0-9_]+", "_", body["naam"]); proj = Path(body["godot_map"])
            if not (proj / "project.godot").exists():
                return self._json(dict(fout="Dit is geen Godot-projectmap (project.godot ontbreekt)."), 400)
            doel = proj / "assets" / f"{naam}.glb"
            shutil.copy(UIT / naam / f"{naam}.glb", doel)
            return self._json(dict(pad=str(doel)))
        if u.path == "/api/open-map":
            pad = UIT / re.sub(r"[^A-Za-z0-9_]+", "_", body.get("naam", ""))
            try:
                if sys.platform.startswith("win"):
                    os.startfile(str(pad))  # noqa
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", str(pad)])
                else:
                    subprocess.Popen(["xdg-open", str(pad)])
            except Exception as e:
                return self._json(dict(fout=str(e)), 500)
            return self._json(dict(ok=True))
        self.send_response(404); self.end_headers()


def open_venster(url):
    kand = []
    if sys.platform.startswith("win"):
        for var in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
            base = os.environ.get(var)
            if base:
                kand += [Path(base) / "Microsoft/Edge/Application/msedge.exe", Path(base) / "Google/Chrome/Application/chrome.exe"]
    for exe in kand:
        if exe.exists():
            subprocess.Popen([str(exe), f"--app={url}", "--window-size=1180,860"]); return
    for naam in ("microsoft-edge", "google-chrome", "chromium"):
        p = shutil.which(naam)
        if p:
            subprocess.Popen([p, f"--app={url}", "--window-size=1180,860"]); return
    webbrowser.open(url)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--poort", type=int, default=0); ap.add_argument("--geen-venster", action="store_true")
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.poort), H)
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print("Bloedjungle Model Importer draait op", url, "| data:", DATA, flush=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    if not a.geen_venster:
        open_venster(url)
        # sluit af als het venster dicht is (de pagina pingt elke paar seconden)
        gezien = False
        while True:
            time.sleep(2)
            if time.time() - LAATSTE_PING[0] < 6:
                gezien = True
            elif (gezien and time.time() - LAATSTE_PING[0] > 12) or (not gezien and time.time() - LAATSTE_PING[0] > 90):
                break
    else:
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
