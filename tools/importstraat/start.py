#!/usr/bin/env python3
"""Importstraat-startprogramma: sleep een Meshy-download erin, kijk het rapport, keur goed. Geen AI, dus geen tokens.

Gebruik:
    python3 tools/importstraat/start.py                      # vraagt om een bestand (of sleep het op Importstraat.command / .bat)
    python3 tools/importstraat/start.py model.zip            # Meshy-zip of -map met .glb
    python3 tools/importstraat/start.py kazerne.glb --type gebouw --maat h8
Opties:
    --type gebouw|plant|voertuig|prop   (zonder: de bestandsnaam, anders een vraag)
    --maat h8 | b1.5 | l5.4             h = hoogte, b = breedte, l = lengte in meters (zonder: standaardmaat van het type)
    --naam naam                         naam in de bibliotheek (zonder: bestandsnaam)
    --tris N  --tex N                   driehoekbudget / textuurgrootte (zonder: de typeregels)
    --uit MAP                           uitmap (standaard: import_uit/ in de repository)
    --geen-vragen                       nooit iets vragen (standaardwaarden; niet goedkeuren)
    --keur-goed                         na het rapport meteen goedkeuren (anders vraagt het programma het)
    --pr                                na goedkeuren: branch + commit + Draft PR (gh); nooit mergen
    --droog                             alleen laten zien wat er gedraaid zou worden
Draait straat.py en rapport.py (zelfde stappen als draai.sh) met Blender (pip install bpy, of een geïnstalleerde Blender).
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HIER, "..", ".."))
TYPES = {"gebouw": ("h", 8.0), "plant": ("h", 2.0), "voertuig": ("l", 5.0), "prop": ("h", 1.0)}
BLENDER_PADEN = [
    "/Applications/Blender.app/Contents/MacOS/Blender",
    r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 5.0\blender.exe",
]


class Fout(Exception):
    pass


# ------------------------------------------------------------------ invoer: zip / map / glb -> lijst .glb's

def veilig_uitpakken(zippad, doel):
    """Pakt een zip uit en weigert paden die buiten de doelmap uitkomen (zip-slip)."""
    doel = os.path.abspath(doel)
    with zipfile.ZipFile(zippad) as z:
        for lid in z.namelist():
            vol = os.path.abspath(os.path.join(doel, lid))
            if vol != doel and not vol.startswith(doel + os.sep):
                raise Fout("onveilige zip (pad buiten de uitmap): %s" % lid)
        z.extractall(doel)


def vind_glbs(pad, werkmap):
    pad = os.path.abspath(pad)
    if os.path.isfile(pad) and pad.lower().endswith(".zip"):
        uit = os.path.join(werkmap, "uitgepakt_" + re.sub(r"\W+", "_", os.path.basename(pad)))
        veilig_uitpakken(pad, uit)
        pad = uit
    if os.path.isfile(pad):
        if not pad.lower().endswith(".glb"):
            raise Fout("%s is geen .glb of .zip. Download bij Meshy het formaat GLB (de straat leest alleen .glb)." % os.path.basename(pad))
        return [pad]
    if not os.path.isdir(pad):
        raise Fout("niet gevonden: %s" % pad)
    glbs = []
    for map_, _, bestanden in os.walk(pad):
        if "__MACOSX" in map_:
            continue
        for b in sorted(bestanden):
            if b.lower().endswith(".glb") and not b.startswith("._"):
                glbs.append(os.path.join(map_, b))
    if not glbs:
        extra = any(b.lower().endswith((".fbx", ".obj")) for _, _, bs in os.walk(pad) for b in bs)
        raise Fout("geen .glb gevonden in %s%s" % (pad, " (wel .fbx/.obj: download bij Meshy het formaat GLB)" if extra else ""))
    return glbs


# ------------------------------------------------------------------ naam, type en maat

def schone_naam(tekst):
    return re.sub(r"[^a-z0-9_]+", "_", tekst.lower()).strip("_")[:48] or "model"


def lees_naam(bestand):
    """(type of None, naam, maatcode of None) uit bijv. gebouw_kazerne_h8.glb."""
    base = os.path.splitext(os.path.basename(bestand))[0]
    typ = base.split("_")[0].lower()
    typ = typ if typ in TYPES else None
    maat = None
    m = re.search(r"_([hbl])(\d+(?:[.,]\d+)?)$", base, re.I)
    if m:
        maat = m.group(1).lower() + m.group(2).replace(",", ".")
        base = base[: m.start()]
    if typ and "_" in base:
        base = base.split("_", 1)[1]
    return typ, schone_naam(base), maat


def parse_maat(code):
    m = re.fullmatch(r"([hbl])(\d+(?:\.\d+)?)", code.strip().lower().replace(",", "."))
    if not m:
        raise Fout("maat '%s' klopt niet; gebruik bijvoorbeeld h8, b1.5 of l5.4" % code)
    return m.group(1), float(m.group(2))


def stel_naam_samen(typ, naam, maat):
    delen = [typ, naam]
    if maat:
        letter, waarde = parse_maat(maat)
        delen.append("%s%s" % (letter, ("%g" % waarde)))
    return "_".join(delen) + ".glb"


def kies_uit_lijst(vraag, opties, standaard, mag_vragen):
    if not mag_vragen:
        return standaard
    print(vraag)
    for i, o in enumerate(opties, 1):
        print("  %d) %s%s" % (i, o, "  (standaard)" if o == standaard else ""))
    while True:
        a = input("Keuze [Enter = %s]: " % standaard).strip()
        if a == "":
            return standaard
        if a.isdigit() and 1 <= int(a) <= len(opties):
            return opties[int(a) - 1]
        if a in opties:
            return a
        print("Kies een nummer of naam uit de lijst.")


# ------------------------------------------------------------------ Blender vinden en straat/rapport draaien

def vind_blender(omgeving=os.environ):
    """('bpy', None) als `import bpy` werkt, ('blender', pad) voor een geïnstalleerde Blender, anders None."""
    if omgeving.get("IMPORTSTRAAT_BLENDER"):
        return ("blender", omgeving["IMPORTSTRAAT_BLENDER"])
    try:
        r = subprocess.run([sys.executable, "-I", "-c", "import bpy"], capture_output=True, timeout=120)
        if r.returncode == 0:
            return ("bpy", None)
    except (OSError, subprocess.TimeoutExpired):
        pass
    pad = shutil.which("blender")
    if pad:
        return ("blender", pad)
    for p in BLENDER_PADEN:
        if os.path.exists(p):
            return ("blender", p)
    return None


def python_opdracht(blender, script, args):
    soort, pad = blender
    if soort == "bpy":
        return [sys.executable, "-I", script] + args
    return [pad, "-b", "--python", script, "--"] + args


def draai(opdracht, filter_=None, droog=False):
    print("  $", " ".join('"%s"' % a if " " in a else a for a in opdracht))
    if droog:
        return 0
    p = subprocess.Popen(opdracht, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    for regel in p.stdout:
        if filter_ is None or filter_ in regel:
            print("   ", regel.rstrip())
    return p.wait()


def open_bestand(pad):
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", pad])
        elif sys.platform.startswith("win"):
            os.startfile(pad)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", pad])
    except OSError:
        print("  (kon %s niet automatisch openen)" % pad)


# ------------------------------------------------------------------ één model

def verwerk(glb, a, werkmap, blender):
    typ0, naam0, maat0 = lees_naam(glb)
    mag_vragen = not a.geen_vragen
    typ = a.type or typ0 or kies_uit_lijst("Wat voor model is %s?" % os.path.basename(glb), list(TYPES), "prop", mag_vragen)
    naam = schone_naam(a.naam) if a.naam else naam0
    maat = a.maat or maat0
    if maat is None and mag_vragen:
        letter, std = TYPES[typ]
        antw = input("Maat in meters, bijvoorbeeld %s%g [Enter = standaard %s%g]: " % (letter, std, letter, std)).strip()
        maat = antw or None
    staging = os.path.join(werkmap, "in")
    os.makedirs(staging, exist_ok=True)
    doelnaam = stel_naam_samen(typ, naam, maat)
    doel = os.path.join(staging, doelnaam)
    shutil.copy2(glb, doel)
    uitbasis = os.path.abspath(a.uit or os.path.join(ROOT, "import_uit"))
    uitmap = os.path.join(uitbasis, naam)
    regels = {}
    if a.tris:
        regels["tris"] = a.tris
    if a.tex:
        regels["tex"] = a.tex
    straat_args = [doel, uitmap]
    if regels:
        rpad = os.path.join(werkmap, naam + ".json")
        with open(rpad, "w") as f:
            json.dump(regels, f)
        straat_args += ["--regels", rpad]
    print("\n== %s  (type %s, maat %s)" % (naam, typ, maat or "standaard"))
    rc = draai(python_opdracht(blender, os.path.join(HIER, "straat.py"), straat_args), "[straat", a.droog)
    if rc != 0:
        raise Fout("straat.py mislukte (code %d) voor %s" % (rc, naam))
    rc = draai(python_opdracht(blender, os.path.join(HIER, "rapport.py"), [doel, uitmap]), None, a.droog)
    if rc != 0:
        raise Fout("rapport.py mislukte (code %d) voor %s; zie boven" % (rc, naam))
    if a.droog:
        return uitmap, None
    st = json.load(open(os.path.join(uitmap, "stats.json")))
    print("\n  Klaar: %s driehoeken -> %s, texturen %s" % (st["voor"]["tris"], st["na"]["tris"], st["na"]["texturen"]))
    print("  Rapport: %s" % os.path.join(uitmap, "RAPPORT.md"))
    for p in (os.path.join(uitmap, "rapport", "overzicht.jpg"), os.path.join(uitmap, "RAPPORT.md")):
        if os.path.exists(p) and not a.geen_vragen:
            open_bestand(p)
    return uitmap, st


def keur_goed(uitmap, naam_bib):
    args = [sys.executable, os.path.join(HIER, "keur_goed.py"), uitmap]
    if naam_bib:
        args += ["--naam", naam_bib]
    if subprocess.call(args) != 0:
        raise Fout("keur_goed.py mislukte")


def maak_draft_pr(st, naam):
    """Branch + commit + Draft PR. Merget of publiceert nooit."""
    if not shutil.which("gh") or not shutil.which("git"):
        raise Fout("git en gh (GitHub CLI) zijn nodig voor --pr")
    branch = "import/%s-%s" % (naam, datetime.date.today().strftime("%Y%m%d"))
    run = lambda *c: subprocess.check_call(list(c), cwd=ROOT)
    run("git", "checkout", "-b", branch)
    run("git", "add", "assets/bibliotheek")
    run("git", "commit", "-m", "Importstraat: %s (%s) in de bibliotheek" % (naam, st["type"]))
    run("git", "push", "-u", "origin", branch)
    body = ("Model uit de importstraat (Meshy): %s, %s driehoeken, texturen %s.\n\n"
            "Rapport lokaal in import_uit/%s/RAPPORT.md. iPhone: NIET GETEST. Niet mergen en niet naar OTA publiceren zonder aparte goedkeuring."
            % (naam, st["na"]["tris"], st["na"]["texturen"], naam))
    run("gh", "pr", "create", "--draft", "--title", "Importstraat: %s" % naam, "--body", body)


# ------------------------------------------------------------------ hoofdprogramma

def lees_pad_van_gebruiker():
    print("Sleep het Meshy-bestand (.zip of .glb) of de map hierheen en druk op Enter:")
    antw = input("> ").strip().strip('"').strip("'")
    return antw.replace("\\ ", " ")  # macOS Terminal escapet spaties


def main(argv=None):
    p = argparse.ArgumentParser(description="Importstraat-startprogramma voor Meshy-modellen")
    p.add_argument("paden", nargs="*")
    p.add_argument("--type", choices=sorted(TYPES))
    p.add_argument("--maat")
    p.add_argument("--naam")
    p.add_argument("--tris", type=int)
    p.add_argument("--tex", type=int)
    p.add_argument("--uit")
    p.add_argument("--geen-vragen", action="store_true")
    p.add_argument("--keur-goed", action="store_true")
    p.add_argument("--pr", action="store_true")
    p.add_argument("--droog", action="store_true")
    a = p.parse_args(argv)
    paden = a.paden or ([] if a.geen_vragen else [lees_pad_van_gebruiker()])
    if not paden or not paden[0]:
        print(__doc__)
        return 1
    blender = vind_blender()
    if blender is None and not a.droog:
        print("Blender niet gevonden. Installeer een van beide:\n"
              "  - pip install bpy        (python 3.11 of 3.13)\n"
              "  - Blender van blender.org (of zet IMPORTSTRAAT_BLENDER op het pad naar blender)")
        return 2
    blender = blender or ("bpy", None)
    gelukt, mislukt = [], []
    with tempfile.TemporaryDirectory(prefix="importstraat_") as werkmap:
        glbs = []
        for pad in paden:
            try:
                glbs += vind_glbs(pad, werkmap)
            except Fout as e:
                print("FOUT:", e)
                mislukt.append(pad)
        for glb in glbs:
            try:
                uitmap, st = verwerk(glb, a, werkmap, blender)
                gelukt.append((uitmap, st))
            except (Fout, KeyboardInterrupt) as e:
                print("FOUT:", e)
                mislukt.append(glb)
        if not a.droog and not a.geen_vragen or a.keur_goed:
            for uitmap, st in gelukt:
                if st is None:
                    continue
                ok = a.keur_goed or input("\nMooi? '%s' in de bibliotheek zetten? (j/n) " % st["naam"]).strip().lower() in ("j", "ja", "y")
                if ok:
                    keur_goed(uitmap, None)
                    if a.pr or (not a.keur_goed and input("Branch en Draft PR maken? (j/n) ").strip().lower() in ("j", "ja", "y")):
                        maak_draft_pr(st, st["naam"])
                else:
                    print("Niet goedgekeurd. Pas indien nodig --tris/--tex/--maat aan en draai opnieuw.")
    print("\nKlaar: %d gelukt, %d mislukt." % (len(gelukt), len(mislukt)))
    return 0 if not mislukt else 1


if __name__ == "__main__":
    sys.exit(main())
