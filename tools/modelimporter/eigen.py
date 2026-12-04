"""Eigen animaties op knopen: draaiende wielen, rotors, deuren, luiken, slingers, schuiven, pulseren.

Twee manieren:
 1. automatisch uit knoopnamen (Wiel*/Wheel*/Tire -> wielen_draaien-loop, Rotor/Propeller/Schroef/Fan -> rotor_draaien-loop)
 2. met een JSON-lijst (--eigen eigen.json), bijvoorbeeld:
    [
      {"naam": "wielen_draaien", "soort": "draai", "knopen": ["Wiel*"], "as": "auto", "toeren": 1, "duur": 1.0, "lus": true},
      {"naam": "kofferbak_open", "soort": "open", "knopen": ["Klep"], "as": "x", "hoek": -70, "duur": 0.8},
      {"naam": "antenne_wiebel", "soort": "slinger", "knopen": ["Antenne"], "as": "z", "hoek": 8, "duur": 2.0, "lus": true},
      {"naam": "luik_schuift", "soort": "schuif", "knopen": ["Luik"], "vector": [0, 0, 1.2], "duur": 1.0},
      {"naam": "lamp_pulseert", "soort": "pulseer", "knopen": ["Lamp"], "schaal": 1.25, "duur": 0.8, "lus": true}
    ]
 knopen = namen of patronen met * (hoofdletters maken niet uit). as = x|y|z (in de eigen ruimte van de knoop) of auto
 (= de dunste afmeting van het deel: bij een wiel dus de as). 'richting': -1 draait de andere kant op.
 Lussen krijgen automatisch het achtervoegsel -loop in de clipnaam (zo laadt Godot ze als lus, net als bij de jeep).
"""
import fnmatch, math, re
import numpy as np
from scipy.spatial.transform import Rotation as R

FPS = 30.0
AUTO = [
    dict(naam="wielen_draaien", soort="draai", herken=r"(^|[^a-z])(wiel|wheel|tire|tyre)", toeren=1, duur=1.0, lus=True),
    dict(naam="rotor_draaien", soort="draai", herken=r"(rotor|propeller|schroef|(^|[^a-z])fan|ventilator|blade)", toeren=1, duur=0.25, lus=True),
]


def _bbox_lokaal(g, knoop):
    """Bbox (min,max) van alle meshes van `knoop` en zijn kinderen, in de lokale ruimte van `knoop`."""
    mn = np.full(3, np.inf); mx = np.full(3, -np.inf)

    def loop(i, M):
        nd = g.j["nodes"][i]
        if "mesh" in nd:
            for p in g.j["meshes"][nd["mesh"]]["primitives"]:
                a = g.j["accessors"][p["attributes"]["POSITION"]]
                lo, hi = np.array(a["min"]), np.array(a["max"])
                h = np.array([[x, y, z, 1] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
                w = (M @ h.T).T[:, :3]
                np.minimum(mn, w.min(0), out=mn); np.maximum(mx, w.max(0), out=mx)
        for c in nd.get("children", []):
            loop(c, M @ g.local_matrix(c))
    loop(knoop, np.eye(4))
    return (mn, mx) if np.isfinite(mn).all() else (None, None)


def _wereld_rot(g, i):
    M = np.eye(4); k = i; ch = []
    while k is not None:
        ch.append(k); k = g.parent.get(k)
    for k in reversed(ch):
        M = M @ g.local_matrix(k)
    return M


def _kies(g, patronen):
    out = []
    for i, nd in enumerate(g.j["nodes"]):
        nm = nd.get("name", "")
        if any(fnmatch.fnmatch(nm.lower(), p.lower()) for p in patronen):
            out.append(i)
    return out


def _as_vector(as_, mn, mx):
    if as_ in ("x", "y", "z"):
        return np.eye(3)["xyz".index(as_)], as_
    if mn is None:
        return np.array([1.0, 0, 0]), "x"
    k = int(np.argmin(mx - mn))
    return np.eye(3)[k], "xyz"[k]


def _bouw_kanalen(g, knoop, sp):
    """Kanalen (node, pad, waarden) voor één knoop volgens spec `sp`, plus info-dict."""
    soort = sp["soort"]; duur = float(sp.get("duur", 1.0)); lus = bool(sp.get("lus", soort in ("draai", "slinger", "pulseer")))
    F = max(2, int(round(duur * FPS)) + 1); t = np.linspace(0, 1, F)
    nd = g.j["nodes"][knoop]
    t0, r0, s0 = g.local_rest(knoop)
    mn, mx = _bbox_lokaal(g, knoop)
    kan = []
    info = dict(knoop=g.naam(knoop))
    if soort in ("draai", "open", "slinger"):
        ax, axnaam = _as_vector(sp.get("as", "auto"), mn, mx)
        richting = float(sp.get("richting", 1))
        if soort == "draai":
            # voorwaarts rollen zoals bij de jeep: positieve hoek om de wereld-as die naar +x wijst
            W = _wereld_rot(g, knoop)[:3, :3]
            aw = W @ ax; aw = aw / (np.linalg.norm(aw) or 1)
            teken = 1.0 if aw[0] >= 0 else -1.0   # geijkt op de wielen van jeep.glb (Rijden-loop, in het spel gecontroleerd)
            hoek = teken * richting * 2 * math.pi * float(sp.get("toeren", 1)) * t
        elif soort == "open":
            hoek = np.radians(float(sp.get("hoek", 90))) * richting * t
            if sp.get("heen_en_terug", False):
                hoek = np.radians(float(sp.get("hoek", 90))) * richting * np.sin(np.pi * t)
        else:
            hoek = np.radians(float(sp.get("hoek", 10))) * richting * np.sin(2 * np.pi * t)
        rl = R.from_rotvec(ax[None] * hoek[:, None])
        q = (r0 * rl).as_quat()
        for f in range(1, F):
            if np.dot(q[f], q[f - 1]) < 0:
                q[f] = -q[f]
        kan.append((knoop, "rotation", q))
        # draaipunt: als het midden van het deel niet op de oorsprong van de knoop ligt, translatie compenseren
        if mn is not None and sp.get("draaipunt", "midden") == "midden":
            c = (mn + mx) / 2
            groot = float(np.linalg.norm(mx - mn)) or 1.0
            if np.linalg.norm(c - np.dot(c, ax) * ax) > 0.04 * groot:
                c_perp = c.copy()
                tr = t0[None] + r0.apply(c_perp[None] - rl.apply(c_perp[None] * np.ones((F, 1))))
                kan.append((knoop, "translation", tr))
                info["draaipunt_gecorrigeerd"] = [round(float(x), 3) for x in c]
        info["as"] = axnaam
    elif soort == "schuif":
        v = np.array(sp.get("vector", [0, 0, 1.0]), float)
        w = t if not sp.get("heen_en_terug") else np.sin(np.pi * t)
        kan.append((knoop, "translation", t0[None] + v[None] * w[:, None]))
    elif soort == "pulseer":
        f = float(sp.get("schaal", 1.2)); w = 1 + (f - 1) * (0.5 - 0.5 * np.cos(2 * np.pi * t))
        kan.append((knoop, "scale", s0[None] * w[:, None]))
    else:
        raise ValueError(f"onbekende soort {soort!r}")
    return kan, lus, info


def voeg_toe(g, spec, auto=True, rapport=None):
    """Voeg eigen clips toe aan g; geeft lijst met wat er gedaan is."""
    klaar = []
    taken = list(spec)
    if auto:
        gebruikt = {s["naam"] for s in spec}
        for a in AUTO:
            if a["naam"] in gebruikt:
                continue
            kn = [i for i, nd in enumerate(g.j["nodes"])
                  if re.search(a["herken"], nd.get("name", "").lower()) and _bbox_lokaal(g, i)[0] is not None
                  and not any(re.search(a["herken"], g.naam(p).lower()) for p in [g.parent.get(i)] if p is not None)]
            if kn:
                t = dict(a); t["knopen"] = [g.naam(i) for i in kn]; t["_auto"] = True; taken.append(t)
    for sp in taken:
        idx = _kies(g, sp["knopen"])
        if not idx:
            if rapport is not None:
                rapport["waarschuwingen"].append(f"eigen animatie {sp['naam']!r}: geen knoop gevonden voor {sp['knopen']}")
            continue
        kanalen = []; infos = []; lus = False
        for i in idx:
            try:
                k, lus_, info = _bouw_kanalen(g, i, sp)
            except Exception as e:
                if rapport is not None:
                    rapport["waarschuwingen"].append(f"eigen animatie {sp['naam']!r} knoop {g.naam(i)}: {e}")
                continue
            kanalen += k; infos.append(info); lus = lus or lus_
        if not kanalen:
            continue
        # alle kanalen even lang maken (zelfde duur per spec, dus gelijk)
        naam = sp["naam"] + ("-loop" if lus and not sp["naam"].endswith("-loop") else "")
        naam = g.add_clip(naam, kanalen, extra=dict(eigen=True, soort=sp["soort"], lus=lus))
        klaar.append(dict(clip=naam, soort=sp["soort"], auto=bool(sp.get("_auto")), knopen=infos, duur=sp.get("duur", 1.0)))
    return klaar
