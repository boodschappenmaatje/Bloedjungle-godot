"""Minimale GLB-lezer/-schrijver (zonder Blender): knopen, skins, clips lezen en clips toevoegen."""
import json, struct
import numpy as np


class Glb:
    def __init__(self, path):
        d = open(path, "rb").read()
        if d[:4] != b"glTF":
            raise ValueError(f"{path}: geen GLB (Git LFS-pointer?)")
        n = struct.unpack("<I", d[12:16])[0]
        self.j = json.loads(d[20:20 + n])
        off = 20 + n
        self.bin = bytearray()
        if off < len(d):
            bl = struct.unpack("<I", d[off:off + 4])[0]
            self.bin = bytearray(d[off + 8: off + 8 + bl])
        self.path = path
        self.j.setdefault("nodes", []); self.j.setdefault("accessors", []); self.j.setdefault("bufferViews", [])
        self.parent = {c: i for i, nd in enumerate(self.j["nodes"]) for c in nd.get("children", [])}

    # ---------------------------------------------------------------- lezen
    def acc(self, i):
        a = self.j["accessors"][i]; bv = self.j["bufferViews"][a["bufferView"]]
        comp = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8, 5120: np.int8, 5122: np.int16}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride")
        if stride and stride != np.dtype(comp).itemsize * k:
            raw = np.frombuffer(self.bin, np.uint8, a["count"] * stride, o).reshape(a["count"], stride)
            return raw[:, :np.dtype(comp).itemsize * k].copy().view(comp).reshape(a["count"], k).astype(np.float64)
        return np.frombuffer(self.bin, comp, a["count"] * k, o).reshape(a["count"], k).astype(np.float64)

    def naam(self, i):
        return self.j["nodes"][i].get("name", f"node{i}")

    def skin(self, idx=0):
        sk = self.j.get("skins", [])
        return sk[idx] if len(sk) > idx else None

    def base_schaal_en_rotatie(self, top):
        """Samengestelde schaal + rotatiematrix + positie van alle knopen BOVEN `top` (de armature-ouders)."""
        chain = []; k = self.parent.get(top)
        while k is not None:
            chain.append(k); k = self.parent.get(k)
        M = np.eye(4)
        for k in reversed(chain):
            M = M @ self.local_matrix(k)
        return M

    def local_rest(self, i):
        from scipy.spatial.transform import Rotation as R
        L = self.local_matrix(i)
        sc = np.linalg.norm(L[:3, :3], axis=0)
        return L[:3, 3].copy(), R.from_matrix(L[:3, :3] / sc), sc

    def local_matrix(self, i):
        from scipy.spatial.transform import Rotation as R
        nd = self.j["nodes"][i]
        if "matrix" in nd:
            return np.array(nd["matrix"], float).reshape(4, 4).T
        L = np.eye(4)
        L[:3, :3] = R.from_quat(nd.get("rotation", [0, 0, 0, 1])).as_matrix() * np.array(nd.get("scale", [1, 1, 1]))
        L[:3, 3] = nd.get("translation", [0, 0, 0])
        return L

    def clips(self):
        return [a.get("name", f"clip{i}") for i, a in enumerate(self.j.get("animations", []))]

    def clip(self, name):
        """{node: {'t': (tijden, (n,3)), 'r': (tijden, (n,4))}}"""
        a = next(a for a in self.j["animations"] if a.get("name") == name)
        out = {}
        for ch in a["channels"]:
            s = a["samplers"][ch["sampler"]]; tgt = ch["target"]
            if tgt["path"] not in ("translation", "rotation"):
                continue
            out.setdefault(tgt["node"], {})[tgt["path"][0]] = (self.acc(s["input"])[:, 0], self.acc(s["output"]))
        return out

    # ---------------------------------------------------------------- schrijven
    def add_array(self, arr, typ, minmax=False):
        while len(self.bin) % 4:
            self.bin.append(0)
        a = np.ascontiguousarray(arr, np.float32); o = len(self.bin); self.bin += a.tobytes()
        self.j["bufferViews"].append({"buffer": 0, "byteOffset": o, "byteLength": a.nbytes})
        acc = {"bufferView": len(self.j["bufferViews"]) - 1, "componentType": 5126, "count": int(a.shape[0]), "type": typ}
        if minmax:
            acc["min"] = a.min(0).tolist(); acc["max"] = a.max(0).tolist()
        self.j["accessors"].append(acc)
        return len(self.j["accessors"]) - 1

    def add_clip(self, name, kanalen, fps=30.0, extra=None):
        """kanalen: lijst (node, 'translation'|'rotation'|'scale', waarden (F,3|4)). Tijd = frame/fps."""
        anims = self.j.setdefault("animations", [])
        bestaand = {a.get("name") for a in anims}
        n0, k = name, 2
        while name in bestaand:
            name = f"{n0}_{k}"; k += 1
        F = kanalen[0][2].shape[0]
        ti = self.add_array(np.arange(F)[:, None] / fps, "SCALAR", True)
        an = {"name": name, "channels": [], "samplers": []}
        if extra:
            an["extras"] = extra
        for node, pad, data in kanalen:
            typ = "VEC4" if pad == "rotation" else "VEC3"
            an["samplers"].append({"input": ti, "output": self.add_array(data, typ), "interpolation": "LINEAR"})
            an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": node, "path": pad}})
        anims.append(an)
        return name

    def save(self, path):
        if not self.j.get("buffers"):
            self.j["buffers"] = [{"byteLength": 0}]
        while len(self.bin) % 4:
            self.bin.append(0)
        self.j["buffers"][0]["byteLength"] = len(self.bin)
        self.j["buffers"][0].pop("uri", None)
        js = json.dumps(self.j, separators=(",", ":")).encode()
        js += b" " * ((4 - len(js) % 4) % 4)
        out = b"glTF" + struct.pack("<II", 2, 12 + 8 + len(js) + 8 + len(self.bin))
        out += struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(self.bin), b"BIN\0") + bytes(self.bin)
        open(path, "wb").write(out)
