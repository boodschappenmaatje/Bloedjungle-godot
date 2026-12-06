#!/usr/bin/env python3
"""Tests voor start.py (zonder Blender): python3 tools/importstraat/test_start.py"""
import os, sys, tempfile, zipfile, importlib.util

spec = importlib.util.spec_from_file_location("start", os.path.join(os.path.dirname(os.path.abspath(__file__)), "start.py"))
s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)


def check(ok, msg):
    if not ok:
        print("MISLUKT:", msg); sys.exit(1)


check(s.lees_naam("gebouw_kazerne_h8.glb") == ("gebouw", "kazerne", "h8"), "type+naam+maat")
check(s.lees_naam("plant_varen_h1,2.glb") == ("plant", "varen", "h1.2"), "komma in maat")
check(s.lees_naam("Meshy_AI_Dam 01.glb") == (None, "meshy_ai_dam_01", None), "geen type")
check(s.stel_naam_samen("voertuig", "pickup", "l5.4") == "voertuig_pickup_l5.4.glb", "samenstellen")
check(s.stel_naam_samen("prop", "kist", None) == "prop_kist.glb", "samenstellen zonder maat")
check(s.parse_maat("H8") == ("h", 8.0), "maat parsen")
try:
    s.parse_maat("8"); check(False, "foute maat moet falen")
except s.Fout:
    pass
with tempfile.TemporaryDirectory() as d:
    z = os.path.join(d, "m.zip")
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("map/model.glb", b"glTF"); f.writestr("__MACOSX/map/._model.glb", b"x"); f.writestr("readme.txt", "x")
    g = s.vind_glbs(z, d)
    check(len(g) == 1 and g[0].endswith("model.glb"), "zip met .glb: %s" % g)
    bad = os.path.join(d, "bad.zip")
    with zipfile.ZipFile(bad, "w") as f:
        f.writestr("../evil.glb", b"x")
    try:
        s.vind_glbs(bad, d); check(False, "zip-slip moet falen")
    except s.Fout:
        pass
    fbx = os.path.join(d, "fbxmap"); os.makedirs(fbx); open(os.path.join(fbx, "a.fbx"), "w").write("x")
    try:
        s.vind_glbs(fbx, d); check(False, "alleen fbx moet falen")
    except s.Fout as e:
        check("GLB" in str(e), "fbx-melding noemt GLB")
    # droogloop: volledige route zonder Blender
    glb = os.path.join(d, "gebouw_kazerne_h8.glb"); open(glb, "wb").write(b"glTF")
    rc = s.main([glb, "--droog", "--geen-vragen", "--uit", os.path.join(d, "uit")])
    check(rc == 0, "droogloop geeft 0, kreeg %s" % rc)
check(s.python_opdracht(("blender", "/x/blender"), "straat.py", ["a", "b"]) == ["/x/blender", "-b", "--python", "straat.py", "--", "a", "b"], "blender-opdracht")
print("IMPORTSTRAAT START TEST PASS")
