#!/usr/bin/env python3
"""Plaatjesvel per animatie: <glb> <uitmap> [clip,clip,...] [--frames 5]. Draait headless Blender (pip bpy).
Per clip een rij beelden (gelijk verdeeld over de clip), vaste camera en licht, samen in uitmap/vel_<clip>.jpg en overzicht.jpg.
"""
import sys, os, math
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw

args = sys.argv[1:]
glb, uit = os.path.abspath(args[0]), os.path.abspath(args[1])
alleen = args[2].split(",") if len(args) > 2 and not args[2].startswith("--") else None
NF = int(args[args.index("--frames") + 1]) if "--frames" in args else 5
KLEIN = "--klein" in args
os.makedirs(uit, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
objs = [o for o in sc.objects]
mesh = [o for o in objs if o.type == "MESH"]
arm = [o for o in objs if o.type == "ARMATURE"]
acties = {a.name: a for a in bpy.data.actions}
# afmeting van het model (rust)
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in mesh for c in o.bound_box]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
mid = (mn + mx) / 2; groot = max((mx - mn).length, 0.5)

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 12; sc.cycles.use_denoising = False
sc.cycles.max_bounces = 2
zon = bpy.data.objects.new("zon", bpy.data.lights.new("zon", "SUN")); sc.collection.objects.link(zon)
zon.data.energy = 3.5; zon.rotation_euler = (math.radians(50), 0, math.radians(30))
sc.render.resolution_x = 300; sc.render.resolution_y = 400
sc.render.film_transparent = False
w = bpy.data.worlds.new("w"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.5, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sc.world = w
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = max(mx.z - mn.z, (mx.x - mn.x) * 0.9, (mx.y - mn.y) * 0.9) * 1.3


def kijk(richting, hoek_h=18):
    d = groot * 3
    cam.location = mid + Vector((math.sin(math.radians(richting)) * d, -math.cos(math.radians(richting)) * d, d * math.sin(math.radians(hoek_h))))
    cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()


kijk(35)
namen = [n for n in acties if (alleen is None or any(n == a or n.startswith(a) for a in alleen))]
sheets = []
tmp = os.path.join(uit, "_tmp"); os.makedirs(tmp, exist_ok=True)
for n in namen:
    f0, f1 = 1e9, -1e9
    for o in objs:
        ad = o.animation_data
        if not ad:
            continue
        ad.action = None
        for t in ad.nla_tracks:
            t.mute = (t.name != n)
            if t.name == n:
                for st in t.strips:
                    f0 = min(f0, st.frame_start); f1 = max(f1, st.frame_end)
    if f1 < f0:
        f0, f1 = 1, 30
    ims = []
    for k in range(NF):
        fr = f0 + (f1 - f0) * k / max(1, NF - 1) * (0.97 if NF > 1 else 0)
        sc.frame_set(int(fr), subframe=fr - int(fr))
        p = os.path.join(tmp, f"{n}_{k}.png"); sc.render.filepath = p
        bpy.ops.render.render(write_still=True); ims.append(Image.open(p).convert("RGB"))
    W, Hh = ims[0].size
    vel = Image.new("RGB", (W * NF, Hh + 22), (20, 22, 20))
    for k, im in enumerate(ims):
        vel.paste(im, (k * W, 22))
    ImageDraw.Draw(vel).text((6, 5), f"{n}   frames {int(f0)}-{int(f1)}", fill=(255, 255, 255))
    vel.save(os.path.join(uit, f"vel_{n.replace('|','_')}.jpg"), quality=82)
    sheets.append(vel)
    print("vel", n, flush=True)
if sheets:
    Wt = max(s.size[0] for s in sheets)
    tot = Image.new("RGB", (Wt, sum(s.size[1] for s in sheets)), (20, 22, 20))
    y = 0
    for s in sheets:
        tot.paste(s, (0, y)); y += s.size[1]
    tot.save(os.path.join(uit, "overzicht.jpg"), quality=80)
