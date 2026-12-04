"""Skelet herkennen (botnamen -> vaste mensenbotten) en animaties van het ene humanoide skelet op het andere zetten.

Methode (zelfde als bron/soldaat_vq2/nvidia/retarget.py, maar voor elk skelet): per bot de wereldrotatie-delta ten
opzichte van de rusthouding, plus een uitlijning van de rust-botrichting en een draai voor de kijkrichting.
De heup krijgt de verplaatsing geschaald naar de beenlengte. Vingers en gezicht worden niet overgezet (blijven rust).
"""
import re
import numpy as np
from scipy.spatial.transform import Rotation as R, Slerp

KANON_ZIJDE = ["shoulder", "arm", "forearm", "hand", "thigh", "shin", "foot", "toe"]


# ------------------------------------------------------------------ naamherkenning
def _norm(naam):
    n = naam.split(":")[-1]
    n = re.sub(r"^(def|mch|org|bip\d*|bip)[-_ .]", "", n, flags=re.I)
    return n


def _splits(naam):
    """Botnaam -> (basisnaam in kleine letters zonder tekens, zijde 'L'/'R'/None)."""
    n = _norm(naam)
    zijde = None
    m = re.search(r"(left|right)", n, flags=re.I)
    if m:
        zijde = "L" if m.group(1).lower() == "left" else "R"; n = n[:m.start()] + n[m.end():]
    else:
        m = re.search(r"(^|[._\- ])([LRlr])(?=[._\- ]|$)", n)        # "L_arm", "arm_L", "upperarm_r", "Bip01 L Hand"
        if m:
            zijde = m.group(2).upper(); n = n[:m.start(2)] + n[m.end(2):]
        else:
            m = re.search(r"(?<=[a-z0-9])([LR])(\.?\d*)$", n)         # "armL", "arm.L", "thighR"
            if m:
                zijde = m.group(1); n = n[:m.start(1)] + n[m.end(1):]
    low = re.sub(r"[^a-z0-9]", "", n.lower())
    return re.sub(r"\d+$", "", low), zijde


def _zijde(naam):
    return _splits(naam)[1]


def _deel(naam):
    low = _splits(naam)[0]
    if re.search(r"(index|thumb|middle|ring|pinky|finger)", low) and not re.search(r"^(forearm)", low):
        return None
    if re.search(r"(headtop|headend|headfront|eye|jaw|brow|tongue|hair|^ear)", low):
        return None
    if re.search(r"toe(end|tip)", low):
        return None
    for pat, d in [(r"^(hips?|pelvis)$", "hips"), (r"^(spine\d*|chest\d*|upperchest|torso\d*)$", "spine"),
                   (r"^neck\d*$", "neck"), (r"^head$", "head"),
                   (r"^(shoulder|clavicle|collar)", "shoulder"), (r"^forearm|^lowerarm|^lowarm", "forearm"),
                   (r"^(upperarm|uparm|arm)$", "arm"), (r"^hand$", "hand"),
                   (r"^(thigh|upleg|upperleg)$", "thigh"), (r"^(shin|calf|lowerleg|lowleg)$", "shin"),
                   (r"^leg$", "leg?"), (r"^foot$", "foot"), (r"^(toebase|toe|toes|ball)$", "toe")]:
        if re.search(pat, low):
            return d
    return None


class Skel:
    """Skelet uit een GLB: joints (node-indices), ouders, rustlocaal, wereldrust. Alles in meter (armature-schaal ingebakken)."""
    def __init__(self, glb, skin_idx=0):
        sk = glb.skin(skin_idx)
        if sk is None:
            raise ValueError("model heeft geen skelet (skin)")
        self.glb = glb
        self.joints = list(sk["joints"])
        self.idx = {n: i for i, n in enumerate(self.joints)}
        self.names = [glb.naam(n) for n in self.joints]
        n = len(self.joints)
        self.parents = np.array([self.idx.get(glb.parent.get(j), -1) for j in self.joints])
        top = next(j for j, p in zip(self.joints, self.parents) if p < 0)
        M = glb.base_schaal_en_rotatie(top)
        s = float(np.linalg.norm(M[:3, 0])) or 1.0
        self.s = s
        self.base_rot = R.from_matrix(M[:3, :3] / s)
        self.base_pos = M[:3, 3].copy()
        self.rest_t = np.array([glb.local_rest(j)[0] for j in self.joints]) * s
        self.rest_r = R.from_quat(np.array([glb.local_rest(j)[1].as_quat() for j in self.joints]))
        self.rest_wr, self.rest_wp = self._world_rest()
        self.kanon = self._herken()

    def _world_rest(self):
        n = len(self.joints); wr = [None] * n; wp = np.zeros((n, 3))
        for i in range(n):
            p = self.parents[i]
            if p < 0:
                wr[i] = self.base_rot * self.rest_r[i]; wp[i] = self.base_pos + self.base_rot.apply(self.rest_t[i])
            else:
                wr[i] = wr[p] * self.rest_r[i]; wp[i] = wp[p] + wr[p].apply(self.rest_t[i])
        return wr, wp

    def world(self, lt, lr):
        """lt (F,n,3), lr: lijst van n Rotation-objecten (lengte F) -> wereldrotaties en -posities (F,n,3)."""
        n = len(self.joints); F = lt.shape[0]; wr = [None] * n; wp = np.zeros((F, n, 3))
        for i in range(n):
            p = self.parents[i]
            if p < 0:
                wr[i] = self.base_rot * lr[i]; wp[:, i] = self.base_pos + self.base_rot.apply(lt[:, i])
            else:
                wr[i] = wr[p] * lr[i]; wp[:, i] = wp[:, p] + wr[p].apply(lt[:, i])
        return wr, wp

    def local(self, wr):
        """wereldrotaties (lijst Rotation, lengte F) -> lokale rotaties."""
        out = []
        for i in range(len(self.joints)):
            p = self.parents[i]
            out.append((self.base_rot.inv() if p < 0 else wr[p].inv()) * wr[i])
        return out

    # ---------------------------------------------------------------- herkenning
    def _herken(self):
        k = {}
        kandidaten = {}
        for i, nm in enumerate(self.names):
            d = _deel(nm)
            if d is None:
                continue
            z = _zijde(nm)
            kandidaten.setdefault((d, z), []).append(i)
        heeft_upleg = any(d == "thigh" for d, _ in kandidaten)
        # "leg" alleen: bij Mixamo (UpLeg + Leg) is het de scheen, bij SOMA (Leg + Shin) het dijbeen
        for (d, z), lst in list(kandidaten.items()):
            if d == "leg?":
                kandidaten.pop((d, z))
                kandidaten.setdefault(("shin" if heeft_upleg else "thigh", z), []).extend(lst)
        for (d, z), lst in kandidaten.items():
            if d == "spine":
                continue
            key = d if z is None else f"{d}{z}"
            k[key] = lst[0]
        # hiërarchie als vangnet voor zijde: onbekende zijde via x-positie (links = +x in rust)
        # romp: alle spine-botten tussen heupen en nek, op hoogte
        sp = sorted([i for (d, z), lst in kandidaten.items() if d == "spine" for i in lst], key=lambda i: self.rest_wp[i][1])
        k["spine"] = sp
        return k

    def dekking(self):
        nodig = ["hips", "neck", "head"] + [f"{d}{z}" for d in ["arm", "forearm", "hand", "thigh", "shin", "foot"] for z in "LR"]
        mist = [x for x in nodig if x not in self.kanon]
        if not self.kanon.get("spine"):
            mist.append("spine")
        return mist

    def zijde_via_positie(self):
        """Als links/rechts niet aan de naam te zien was: corrigeer met x in de rusthouding (links = +x)."""
        return self

    def kijkrichting(self):
        """Gezicht van het model in wereldcoördinaten (horizontaal), uit de schouder/dij-as en omhoog = +Y."""
        k = self.kanon
        for a, b in [("armL", "armR"), ("thighL", "thighR")]:
            if a in k and b in k:
                lr = self.rest_wp[k[a]] - self.rest_wp[k[b]]
                lr[1] = 0
                f = np.cross(lr, [0, 1, 0])
                return f / (np.linalg.norm(f) or 1)
        return np.array([0, 0, 1.0])

    def hoogte_heup(self):
        k = self.kanon
        voet = [self.rest_wp[k[x]][1] for x in ("footL", "footR") if x in k] or [self.rest_wp[:, 1].min()]
        return self.rest_wp[k["hips"]][1] - min(voet)


def _kind_richting(sk, kn):
    """Richtingsvector (wereld, rust) van kanonieke bot kn naar zijn 'volgende' bot; None als onbekend."""
    k = sk.kanon
    i = k.get(kn) if not kn.startswith("spine#") else k["spine"][int(kn[6:])]
    if i is None:
        return None
    volgende = None
    if kn == "hips":
        volgende = k["spine"][0] if k["spine"] else k.get("neck")
    elif kn.startswith("spine#"):
        j = int(kn[6:]); volgende = k["spine"][j + 1] if j + 1 < len(k["spine"]) else k.get("neck")
    else:
        d, z = (kn[:-1], kn[-1]) if kn[-1] in "LR" else (kn, "")
        nxt = {"neck": "head", "shoulder": "arm", "arm": "forearm", "forearm": "hand", "thigh": "shin", "shin": "foot", "foot": "toe"}.get(d)
        if nxt:
            volgende = k.get(nxt + z)
        if volgende is None and d in ("hand", "head", "toe"):
            kids = [j for j in range(len(sk.joints)) if sk.parents[j] == i]
            if kids:
                v = np.mean([sk.rest_wp[j] for j in kids], axis=0) - sk.rest_wp[i]
                return v / (np.linalg.norm(v) or 1) if np.linalg.norm(v) > 1e-6 else None
    if volgende is None:
        return None
    v = sk.rest_wp[volgende] - sk.rest_wp[i]
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else None


def paren(src, tgt):
    """Lijst (src_index, tgt_index, kanonieke_naam) van gekoppelde botten."""
    out = [(src.kanon["hips"], tgt.kanon["hips"], "hips")]
    ss, ts = src.kanon.get("spine", []), tgt.kanon.get("spine", [])
    if ss and ts:
        h0 = src.rest_wp[src.kanon["hips"]][1]; h1 = src.rest_wp[src.kanon["neck"]][1]
        th0 = tgt.rest_wp[tgt.kanon["hips"]][1]; th1 = tgt.rest_wp[tgt.kanon["neck"]][1]
        sf = [(src.rest_wp[i][1] - h0) / (h1 - h0 or 1) for i in ss]
        for j, ti in enumerate(ts):
            f = (tgt.rest_wp[ti][1] - th0) / (th1 - th0 or 1)
            si = ss[int(np.argmin([abs(f - x) for x in sf]))]
            out.append((si, ti, f"spine#{j}"))
    for kn in ["neck", "head"] + [f"{d}{z}" for d in KANON_ZIJDE for z in "LR"]:
        if kn in src.kanon and kn in tgt.kanon:
            out.append((src.kanon[kn], tgt.kanon[kn], kn))
    return out


def _yaw(van, naar):
    """Rotatie om Y die de horizontale richting `van` op `naar` draait."""
    a = np.arctan2(van[0], van[2]); b = np.arctan2(naar[0], naar[2])
    return R.from_euler("y", b - a)


def maak_uitlijning(src, tgt, pr):
    A = {}
    for si, ti, kn in pr:
        a = _kind_richting(src, kn.replace("spine#", "spine#") if False else kn)
        b = _kind_richting(tgt, kn)
        # voor spine#j gebruikt src de bot si (kan een andere j zijn): richting via eigen index
        if kn.startswith("spine#"):
            a = _richting_van_index(src, si)
        A[kn] = R.identity() if a is None or b is None else R.align_vectors([a], [b])[0]
    return A


def _richting_van_index(sk, i):
    ss = sk.kanon["spine"]
    j = ss.index(i)
    return _kind_richting(sk, f"spine#{j}")


def zet_over(src, tgt, src_lt, src_lr, pr=None, A=None, yaw=None):
    """Een clip van src naar tgt. src_lt (F,n,3 in meter), src_lr lijst Rotation (lengte F) per src-bot.
    Geeft (rot_per_tgtbot: dict tgt_index -> (F,4) quaternion lokaal, heup_translatie (F,3) lokaal in tgt-eenheden)."""
    pr = pr or paren(src, tgt)
    A = A or maak_uitlijning(src, tgt, pr)
    yaw = yaw if yaw is not None else _yaw(src.kijkrichting(), tgt.kijkrichting())
    F = src_lt.shape[0]
    wr_s, wp_s = src.world(src_lt, src_lr)
    gezet = {}
    for si, ti, kn in pr:
        delta = wr_s[si] * src.rest_wr[si].inv()
        gezet[ti] = yaw * delta * yaw.inv() * A[kn] * tgt.rest_wr[ti]
    n = len(tgt.joints); wr_t = [None] * n
    rest_rep = lambda r: R.from_quat(np.repeat(r.as_quat()[None], F, 0))
    for j in range(n):
        if j in gezet:
            wr_t[j] = gezet[j]
        else:
            p = tgt.parents[j]
            wr_t[j] = (rest_rep(tgt.base_rot) if p < 0 else wr_t[p]) * rest_rep(tgt.rest_r[j])
    lr = tgt.local(wr_t)
    hs, ht = src.kanon["hips"], tgt.kanon["hips"]
    schaal = tgt.hoogte_heup() / (src.hoogte_heup() or 1)
    verpl = yaw.apply(wp_s[:, hs] - src.rest_wp[hs]) * schaal
    heup_wp = tgt.rest_wp[ht] + verpl
    # lokaal: ouder van de heup (wereld) uit wr_t
    p = tgt.parents[ht]
    if p < 0:
        lt = tgt.base_rot.inv().apply(heup_wp - tgt.base_pos)
    else:
        # wereldpositie van de ouder in rust (ouders van de heup bewegen niet mee, behalve root: rest)
        lt = wr_t[p].inv().apply(heup_wp - tgt.rest_wp[p])
    rot = {}
    for si, ti, kn in pr:
        rot[ti] = lr[ti].as_quat()
    # ook ongekoppelde botten onder gekoppelde: lokaal = rust, dus niets te schrijven
    return rot, lt / tgt.s


def clip_naar_arrays(src, clip, fps=30.0):
    """Clip ({node:{t,r}}) -> (lt (F,n,3 meter), lr lijst Rotation (F)), op vaste fps; ontbrekende botten = rust."""
    duur = 0.0
    for d in clip.values():
        for v in d.values():
            duur = max(duur, float(v[0][-1]))
    F = max(2, int(round(duur * fps)) + 1)
    tijd = np.arange(F) / fps
    n = len(src.joints)
    lt = np.repeat((src.rest_t)[None], F, 0)
    lrq = [None] * n
    for i, node in enumerate(src.joints):
        d = clip.get(node, {})
        if "r" in d and len(d["r"][0]) > 1:
            t, q = d["r"]
            q = q / np.linalg.norm(q, axis=1, keepdims=True)
            lrq[i] = Slerp(t, R.from_quat(q))(np.clip(tijd, t[0], t[-1]))
        elif "r" in d:
            lrq[i] = R.from_quat(np.repeat(d["r"][1][:1], F, 0))
        else:
            lrq[i] = R.from_quat(np.repeat(src.rest_r[i].as_quat()[None], F, 0))
        if "t" in d and len(d["t"][0]) > 1:
            t, v = d["t"]
            lt[:, i] = np.stack([np.interp(tijd, t, v[:, c]) for c in range(3)], 1) * src.s
        elif "t" in d:
            lt[:, i] = d["t"][1][0] * src.s
    return lt, lrq
