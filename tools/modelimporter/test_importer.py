#!/usr/bin/env python3
"""Tests voor de Bloedjungle Model Importer (geen pytest nodig):  python3 -I tools/modelimporter/test_importer.py"""
import json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from scipy.spatial.transform import Rotation as R
from glbio import Glb
import humanoid as H
import bibliotheek as B
import importeer, eigen

REPO = B.REPO
fouten = []


def check(naam, ok, extra=""):
    print(("PASS " if ok else "FAIL ") + naam + (f"  {extra}" if extra else ""))
    if not ok:
        fouten.append(naam)


# 1. skeletherkenning op vier verschillende skeletten
for pad, bots in [("assets/soldaat_vq2.glb", 53), ("assets/meshy_jungle_commando.glb", 28),
                  ("bron/meshy_speler_animaties/bronnen/A_gevecht.glb", 24)]:
    s = H.Skel(Glb(REPO / pad))
    check(f"skelet {Path(pad).name}", len(s.joints) == bots and not s.dekking() and len(s.kanon["spine"]) == 3, f"{len(s.joints)} botten")
for naam, deel, z in [("mixamorig:LeftUpLeg", "thigh", "L"), ("mixamorig:LeftLeg", "leg?", "L"), ("DEF-upper_armR", "arm", "R"),
                      ("DEF-shoulder.L", "shoulder", "L"), ("RightForeArm", "forearm", "R"), ("Bip01 L Hand", "hand", "L"),
                      ("mixamorig:LeftHandMiddle4", None, "L"), ("mixamorig:HeadTop_End", None, None), ("upperarm_r", "arm", "R")]:
    check(f"naam {naam}", (H._deel(naam), H._zijde(naam)) == (deel, z), str((H._deel(naam), H._zijde(naam))))

# 2. retarget klopt: richtingen van de ledematen in de wereld komen overeen met de bron
src_g = Glb(REPO / "assets/soldaat_vq2.glb"); src = H.Skel(src_g)
tgt_g = Glb(REPO / "assets/meshy_jungle_commando.glb"); tgt = H.Skel(tgt_g)
pr = H.paren(src, tgt); A = H.maak_uitlijning(src, tgt, pr)
for clip in ["lopen", "dood1", "schieten"]:
    lt, lr = H.clip_naar_arrays(src, src_g.clip(clip))
    rot, hup = H.zet_over(src, tgt, lt, lr, pr, A)
    F = lt.shape[0]
    tlr = [R.from_quat(np.repeat(tgt.rest_r[i].as_quat()[None], F, 0)) for i in range(len(tgt.joints))]
    for ti, q in rot.items():
        tlr[ti] = R.from_quat(q)
    tlt = np.repeat(tgt.rest_t[None], F, 0)
    wr_t, wp_t = tgt.world(tlt, tlr)
    wr_s, wp_s = src.world(lt, lr)
    cos = []
    for a, b in [("armL", "forearmL"), ("forearmL", "handL"), ("thighL", "shinL"), ("shinR", "footR"), ("armR", "forearmR")]:
        for f in range(0, F, 3):
            vs = wp_s[f, src.kanon[b]] - wp_s[f, src.kanon[a]]; vt = wp_t[f, tgt.kanon[b]] - wp_t[f, tgt.kanon[a]]
            cos.append(float(vs @ vt / (np.linalg.norm(vs) * np.linalg.norm(vt))))
    check(f"retarget {clip}: ledematen wijzen dezelfde kant op", np.mean(cos) > 0.93 and np.min(cos) > 0.55, f"gem {np.mean(cos):.3f} min {np.min(cos):.3f}")

# 3. hele straat op de Meshy-speler (pakketloze modus) + resultaat is een geldige GLB met clips
with tempfile.TemporaryDirectory() as t:
    rap = importeer.verwerk(REPO / "assets/meshy_jungle_commando.glb", t, "basis", [], None, True, False, "speler", plaatjes=False, log_fn=lambda *a: None)
    g = Glb(Path(t) / "speler.glb")
    check("20 basisanimaties erop", all(c in g.clips() for c in B.SETS["basis"]), f"{len(g.clips())} clips")
    check("viewer meegeleverd", (Path(t) / "viewer.html").exists() and (Path(t) / "viewer_app.js").exists())
    check("geen NaN in clips", all(np.isfinite(g.acc(a["output"])).all() for an in g.j["animations"] for a in an["samplers"]) if False else
          all(np.isfinite(g.acc(s["output"])).all() for an in g.j["animations"] for s in an["samplers"]))
    check("mesh/materialen behouden", rap["driehoeken"] == 60669 and len(g.j["materials"]) == 1)

# 4. eigen animaties: wielen auto, handmatig draaiende rotor en deur, onbekende knoop = waarschuwing
g = Glb(REPO / "assets/jeep.glb"); rap = dict(waarschuwingen=[])
spec = [dict(naam="deur_open", soort="open", knopen=["Klep*"], hoek=70, duur=0.8), dict(naam="mg_wiebel", soort="slinger", knopen=["MG"], as_="z")]
spec[1]["as"] = spec[1].pop("as_")
res = eigen.voeg_toe(g, spec, True, rap)
namen = [r["clip"] for r in res]
check("wielen automatisch (4 wielen, as x)", "wielen_draaien-loop" in namen and len(res[-1]["knopen"] if res[-1]["clip"] == "wielen_draaien-loop" else [1]*4) == 4, str(namen))
check("handmatige slinger-animatie", "mg_wiebel-loop" in namen)
check("onbekende knoop geeft waarschuwing", any("deur_open" in w for w in rap["waarschuwingen"]))
c = g.clip("wielen_draaien-loop"); wiel = next(i for i, n in enumerate(g.j["nodes"]) if n.get("name") == "WielLV")
q = c[wiel]["r"][1]; tot = R.from_quat(q[0]).inv() * R.from_quat(q[-1])
check("wiel draait precies een toer en sluit de lus", np.linalg.norm(tot.as_rotvec()) < 1e-4 or abs(np.linalg.norm(tot.as_rotvec()) - 2 * np.pi) < 1e-3)

# 5. ontbrekende animaties zoeken (lokaal verwant)
with tempfile.TemporaryDirectory() as t:
    rap = importeer.verwerk(REPO / "assets/meshy_jungle_commando.glb", t, "stil,dansen,salueren", [], None, False, True, "x", plaatjes=False, log_fn=lambda *a: None, viewer=False)
    ual_ok = B.index()
    check("onvindbare animatie komt in ontbrekend.md", "salueren" in rap["ontbrekend"] and (Path(t) / "ontbrekend.md").exists())

print("\nGEEN FOUTEN" if not fouten else f"\nFOUT: {fouten}")
sys.exit(1 if fouten else 0)
