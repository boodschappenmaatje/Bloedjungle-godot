#!/usr/bin/env python3
"""Bloedjungle 3D-modelimporter: model erin, skelet herkennen, bestaande animaties erop, eigen animaties erbij, rapport eruit.

    python3 -I tools/modelimporter/importeer.py <model.glb> <uitmap> [opties]

Opties:
    --set basis|alles|naam,naam   welke spel-animaties (standaard: basis, 20 stuks). Zie bibliotheek.py
    --eigen eigen.json            eigen animaties (draaiende wielen enz.), zie eigen.py / README
    --maat h1.8                   op maat zetten in meter (h hoogte, l lengte, b breedte), grond op 0
    --zonder-auto                 geen automatische eigen animaties (wielen, rotor, deuren) uit knoopnamen
    --zoek                        ontbrekende animaties zoeken in vrije bronnen (zie zoek.py)
Uitvoer in <uitmap>: <naam>.glb (voor Godot), RAPPORT.md, rapport.json, (rapport/*.jpg en viewer.html via rapport.py)
"""
import argparse, json, os, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from glbio import Glb
import humanoid as H
import bibliotheek as B
import eigen as E

T0 = time.time()


def log(*a):
    print(f"[importeer {time.time() - T0:5.1f}s]", *a, flush=True)


def tel_driehoeken(g):
    n = 0
    for m in g.j.get("meshes", []):
        for p in m["primitives"]:
            if "indices" in p:
                n += g.j["accessors"][p["indices"]]["count"] // 3
            elif "POSITION" in p["attributes"]:
                n += g.j["accessors"][p["attributes"]["POSITION"]]["count"] // 3
    return n


def bbox_model(g):
    """Wereld-bbox van de meshes (rust), via POSITION-min/max en knoopmatrices. Skin-meshes: bind-houding (zonder skin)."""
    mn = np.full(3, np.inf); mx = np.full(3, -np.inf)
    for i, nd in enumerate(g.j["nodes"]):
        if "mesh" not in nd:
            continue
        M = np.eye(4); k = i; chain = []
        while k is not None:
            chain.append(k); k = g.parent.get(k)
        if "skin" not in nd:
            for k in reversed(chain):
                M = M @ g.local_matrix(k)
        else:
            sk = g.j["skins"][nd["skin"]]
            M = np.eye(4)  # skin-mesh: eigen transform telt niet in glTF; wereld = joint-ruimte
        for p in g.j["meshes"][nd["mesh"]]["primitives"]:
            a = g.j["accessors"][p["attributes"]["POSITION"]]
            lo, hi = np.array(a["min"]), np.array(a["max"])
            hoek = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            w = (M @ hoek.T).T[:, :3]
            mn = np.minimum(mn, w.min(0)); mx = np.maximum(mx, w.max(0))
    return mn, mx


def pas_maat_toe(g, spec):
    """Wikkel de scène in een knoop met schaal zodat as h/l/b = meter; grond (y=0)."""
    mn, mx = bbox_model(g)
    as_ = {"b": 0, "h": 1, "l": 2}[spec[0]]
    f = float(spec[1:]) / (mx[as_] - mn[as_])
    sc = g.j["scenes"][g.j.get("scene", 0)]
    wortel = {"name": "Import", "scale": [f, f, f], "translation": [0, float(-mn[1] * f), 0], "children": list(sc["nodes"])}
    g.j["nodes"].append(wortel)
    sc["nodes"] = [len(g.j["nodes"]) - 1]
    g.parent = {c: i for i, nd in enumerate(g.j["nodes"]) for c in nd.get("children", [])}
    return f


def kopieer_clip(g_tgt, tgt, src_cache, entry, naam, rapport):
    """Een bibliotheekclip op het doelskelet zetten en toevoegen aan g_tgt. Geeft clip-naam of None."""
    bestand = entry["bestand"]
    if bestand not in src_cache:
        gs = Glb(bestand); src_cache[bestand] = (gs, H.Skel(gs))
    gs, sk = src_cache[bestand]
    mist = sk.dekking()
    if mist:
        rapport["overgeslagen"].append(dict(clip=naam, reden=f"bronskelet mist {mist}"))
        return None
    pr = src_cache.setdefault(("pr", bestand), H.paren(sk, tgt))
    A = src_cache.setdefault(("A", bestand), H.maak_uitlijning(sk, tgt, pr))
    lt, lr = H.clip_naar_arrays(sk, gs.clip(entry["clip"]))
    rot, hup = H.zet_over(sk, tgt, lt, lr, pr, A)
    kan = []
    ht = tgt.kanon["hips"]
    for ti, q in rot.items():
        kan.append((tgt.joints[ti], "rotation", q))
    kan.append((tgt.joints[ht], "translation", hup))
    # quaternion-tekens doorlopend maken (korte weg)
    for k, (node, pad_, q) in enumerate(kan):
        if pad_ == "rotation":
            q = q.copy()
            for f in range(1, len(q)):
                if np.dot(q[f], q[f - 1]) < 0:
                    q[f] = -q[f]
            kan[k] = (node, pad_, q)
    F = kan[0][2].shape[0]
    return g_tgt.add_clip(naam, kan, extra=dict(bron=f"{entry['bron']}:{entry['clip']}", licentie=entry["licentie"],
                                                lus=naam in B.LUSSEN, frames=F, fps=30))


def verwerk(model, uit, set_="basis", eigen=None, maat=None, auto=True, zoek_aan=False, naam=None,
            plaatjes=True, log_fn=None, viewer=True):
    """Hele straat voor één model. eigen = lijst dicts (zie eigen.py). Geeft het rapport (dict)."""
    global log
    if log_fn:
        log = log_fn
    uit = Path(uit); uit.mkdir(parents=True, exist_ok=True)
    naam = naam or re.sub(r"[^A-Za-z0-9_]+", "_", Path(model).stem).strip("_").lower()
    g = Glb(model)
    rap = dict(model=str(model), naam=naam, driehoeken=tel_driehoeken(g), knopen=len(g.j["nodes"]),
               materialen=len(g.j.get("materials", [])), texturen=len(g.j.get("images", [])),
               bestaande_clips=g.clips(), toegevoegd=[], overgeslagen=[], ontbrekend=[], eigen=[], waarschuwingen=[])
    log(f"{naam}: {rap['driehoeken']} driehoeken, {rap['knopen']} knopen, {rap['texturen']} texturen")
    if maat:
        f = pas_maat_toe(g, maat); rap["maat_factor"] = round(f, 5); log("maat", maat, "factor", f)

    # ---- 1. skelet herkennen en animaties erop
    tgt = None
    if g.skin():
        tgt = H.Skel(g)
        mist = tgt.dekking()
        rap["skelet"] = dict(botten=len(tgt.joints), gekoppeld=sum(len(v) if isinstance(v, list) else 1 for v in tgt.kanon.values()),
                             schaal=round(tgt.s, 4), kijkrichting=[round(float(x), 2) for x in tgt.kijkrichting()],
                             heuphoogte=round(float(tgt.hoogte_heup()), 3), mist=mist,
                             koppeling={k: ([tgt.names[i] for i in v] if isinstance(v, list) else tgt.names[v]) for k, v in tgt.kanon.items()})
        log("skelet:", len(tgt.joints), "botten; mist:", mist or "niets")
        if mist:
            rap["waarschuwingen"].append(f"mensenskelet niet compleet herkend (mist {mist}); geen mensenanimaties gezet")
            tgt = None
    else:
        rap["waarschuwingen"].append("geen skelet in het model: alleen eigen animaties (wielen, deuren, ...) mogelijk; voor mensen/dieren eerst laten riggen (Meshy: Rigging)")
    if tgt is not None:
        idx = B.index()
        gekozen = B.SETS.get(set_) or [x.strip() for x in set_.split(",") if x.strip()]
        cache = {}
        for doel in gekozen:
            e = B.kies(doel, idx)
            if e is None:
                rap["ontbrekend"].append(doel); continue
            try:
                c = kopieer_clip(g, tgt, cache, e, doel, rap)
            except Exception as ex:
                rap["overgeslagen"].append(dict(clip=doel, reden=repr(ex)[:120])); continue
            if c:
                rap["toegevoegd"].append(dict(clip=c, bron=f"{e['bron']}:{e['bestandsnaam'] if e['bron'] == 'mixamo' else e['clip']}"))
        log(f"{len(rap['toegevoegd'])} animaties gezet, ontbrekend: {rap['ontbrekend'] or 'geen'}")
        if rap["ontbrekend"] and zoek_aan:
            import zoek
            zoek.vul_aan(rap, idx, gekozen, g, tgt, cache, kopieer_clip, log)
            if rap.get("ontbrekend_tekst"):
                (uit / "ontbrekend.md").write_text(rap["ontbrekend_tekst"] + "\n")

    # ---- 2. eigen animaties (wielen, rotoren, deuren, ...)
    rap["eigen"] = E.voeg_toe(g, eigen or [], auto=auto, rapport=rap)
    log("eigen animaties:", [e["clip"] for e in rap["eigen"]] or "geen")

    glb_uit = uit / f"{naam}.glb"
    g.save(glb_uit)
    rap["glb"] = str(glb_uit); rap["glb_mb"] = round(glb_uit.stat().st_size / 1e6, 2)
    rap["alle_clips"] = Glb(glb_uit).clips()
    log("klaar:", glb_uit, rap["glb_mb"], "MB")
    if viewer:
        import shutil
        vdir = Path(__file__).resolve().parent / "viewer"
        for f in ("viewer.html", "viewer_app.js"):
            if (vdir / f).exists():
                shutil.copy(vdir / f, uit / f)
        rap["viewer"] = "viewer.html"
    if plaatjes and not getattr(sys, "frozen", False):
        import subprocess, importlib.util
        if importlib.util.find_spec("bpy"):
            keuze = [c for c in ["stil", "lopen", "rennen", "dood1", "rollen", "klimmen"] if c in rap["alle_clips"]]
            keuze += [e["clip"] for e in rap["eigen"]]
            if rap["alle_clips"] and not keuze:
                keuze = rap["alle_clips"][:4]
            if keuze:
                try:
                    subprocess.run([sys.executable, "-I", str(Path(__file__).resolve().parent / "render_vel.py"), str(glb_uit),
                                    str(uit / "rapport"), ",".join(keuze), "--frames", "5"], check=True, capture_output=True, timeout=900)
                    rap["plaatjes"] = sorted(p.name for p in (uit / "rapport").glob("vel_*.jpg"))
                except Exception as ex:
                    rap["waarschuwingen"].append(f"plaatjesvel mislukt: {str(ex)[:100]}")
    (uit / "rapport.json").write_text(json.dumps(rap, indent=1, ensure_ascii=False))
    import rapport
    rapport.maak(rap, uit)
    return rap


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model"); ap.add_argument("uit")
    ap.add_argument("--set", default="basis"); ap.add_argument("--eigen"); ap.add_argument("--maat")
    ap.add_argument("--zonder-auto", action="store_true"); ap.add_argument("--zoek", action="store_true")
    ap.add_argument("--naam"); ap.add_argument("--geen-rapport", action="store_true")
    a = ap.parse_args()
    spec = json.loads(Path(a.eigen).read_text()) if a.eigen else []
    verwerk(a.model, a.uit, a.set, spec, a.maat, not a.zonder_auto, a.zoek, a.naam, plaatjes=not a.geen_rapport)


if __name__ == "__main__":
    main()
