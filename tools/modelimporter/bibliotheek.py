"""Animatiebibliotheek: welke clips hebben we al (VQ2, NVIDIA, Meshy-API, Mixamo, Quaternius-CC0, eigen map)?"""
import glob, json, os, re, subprocess, sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[1]
PRIVAAT = Path(os.environ.get("BLOEDJUNGLE_PRIVAAT", REPO.parent / "bloedjungle"))
CACHE = Path(os.environ.get("MODELIMPORTER_CACHE", HIER / ".cache"))
BIEB = Path(os.environ.get("MODELIMPORTER_BIEB", HIER / "bibliotheek"))   # eigen en gedownloade extra bronnen (.glb, .fbx)


def pakketdir():
    """Meegeleverde bibliotheek (gebouwd door maak_pakket.py; in de .exe naast de code)."""
    if os.environ.get("MODELIMPORTER_PAKKET"):
        return Path(os.environ["MODELIMPORTER_PAKKET"])
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "pakket"
    return HIER / "pakket"

# Spelnaam -> voorkeursvolgorde (bron-regex, clip-regex). De eerste die bestaat wint.
# Namen zijn het contract van scripts/soldier_model.gd.
STANDAARD = {
    "stil":        [("vq2_soldaat", r"^stil$"), ("mixamo", r"stil"), ("meshyapi", r"^Combat_Stance$"), ("ual", r"^Idle_Loop$")],
    "lopen":       [("vq2_soldaat", r"^lopen$"), ("mixamo", r"lopen"), ("ual", r"^Walk_Loop$")],
    "rennen":      [("vq2_soldaat", r"^rennen$"), ("mixamo", r"rennen"), ("ual", r"^Jog_Fwd_Loop$")],
    "sprinten":    [("vq2_acties", r"^sprinten$"), ("ual", r"^Sprint_Loop$")],
    "achteruit":   [("vq2_soldaat", r"^achteruit$"), ("mixamo", r"achteruit"), ("meshyapi", r"^Walk_Backward_with_Gun$")],
    "schieten":    [("vq2_soldaat", r"^schieten$"), ("mixamo", r"schieten"), ("ual", r"^Pistol_Shoot$")],
    "herladen":    [("vq2_acties", r"^herladen$"), ("vq2_soldaat", r"^herladen$"), ("mixamo", r"herladen"), ("meshyapi", r"^Standing_Reload$")],
    "steken":      [("vq2_soldaat", r"^steken$"), ("mixamo", r"steken"), ("meshyapi", r"^Attack$")],
    "geraakt":     [("vq2_soldaat", r"^geraakt$"), ("mixamo", r"geraakt"), ("meshyapi", r"^Hit_Reaction$")],
    "dood1":       [("vq2_soldaat", r"^dood1$"), ("mixamo", r"dood1"), ("meshyapi", r"^Shot_and_Fall_Backward$")],
    "dood2":       [("vq2_soldaat", r"^dood2$"), ("mixamo", r"dood2"), ("meshyapi", r"^Shot_and_Fall_Forward$")],
    "rollen":      [("vq2_acties", r"^rollen$"), ("ual", r"^Roll$"), ("meshyapi", r"^Roll_Dodge$")],
    "klimmen":     [("vq2_klimmen", r"^klimmen$"), ("meshyapi", r"^Fast_Ladder_Climb$")],
    "zitten":      [("vq2_zitten", r"^zitten$"), ("ual", r"^Sitting_Idle_Loop$"), ("meshyapi", r"^Chair_Sit_Idle_M$")],
    "explosie_dood": [("vq2_acties", r"^explosie_dood$"), ("meshyapi", r"^Shot_and_Blown_Back$")],
    "brand_rennen": [("vq2_acties", r"^brand_rennen$"), ("meshyapi", r"^Stumble_Walk$")],
    "brand_val":   [("vq2_acties", r"^brand_val$"), ("meshyapi", r"^falling_down$")],
    "zij_links":   [("vq2_nv", r"^zij_links$"), ("meshyapi", r"^Walk_Left_with_Gun$")],
    "zij_rechts":  [("vq2_nv", r"^zij_rechts$")],
    "terug":       [("vq2_nv", r"^terug$")],
    "draai_links": [("vq2_nv", r"^draai_links$"), ("meshyapi", r"^Rifle_Turn_Left$")],
    "draai_rechts": [("vq2_nv", r"^draai_rechts$")],
    "stoppen":     [("vq2_nv", r"^stoppen$")],
    "granaat":     [("mixamo", r"granaat"), ("meshyapi", r"^Over_Shoulder_Throw$")],
    "kruipen":     [("mixamo", r"kruipen"), ("meshyapi", r"^Crawl_and_Look_Back$")],
    "liggen":      [("mixamo", r"liggen"), ("meshyapi", r"^Stand_To_Side_Lying$")],
    "gewond":      [("mixamo", r"gewond"), ("meshyapi", r"^Fall_Dead_from_Abdominal_Injury$")],
    "opstaan":     [("mixamo", r"opstaan"), ("meshyapi", r"^Sit_to_Stand_Transition_M$")],
    "helpen":      [("mixamo", r"helpen"), ("meshyapi", r"^Prone_Reach_Help$")],
    "springen":    [("mixamo", r"springen"), ("ual", r"^Jump_Loop$")],
    "bukken":      [("mixamo", r"bukken"), ("ual", r"^Crouch_Idle_Loop$")],
}
# Wat "basis" betekent (de set die elk mannetje in het spel nodig heeft)
SETS = {
    "basis": ["stil", "lopen", "rennen", "achteruit", "schieten", "herladen", "steken", "geraakt", "dood1", "dood2",
              "rollen", "sprinten", "klimmen", "zitten", "zij_links", "zij_rechts", "terug", "draai_links", "draai_rechts", "stoppen"],
    "alles": list(STANDAARD),
}
LUSSEN = {"stil", "lopen", "rennen", "sprinten", "achteruit", "zij_links", "zij_rechts", "terug", "zitten", "kruipen", "liggen", "gewond"}

# Zoektermen (Engels, voor ontbrekende clips): spelnaam -> regex op clipnamen in álle bronnen en in catalogi
SYNONIEMEN = {
    "kruipen": r"crawl|prone", "granaat": r"throw|grenade|toss", "springen": r"jump|land", "liggen": r"prone|lying|lie",
    "bukken": r"crouch|kneel", "gewond": r"wound|injur|laying", "opstaan": r"get.?up|stand.?up|sit_to_stand|stand",
    "helpen": r"help|revive|kneel", "stil": r"idle|stance", "lopen": r"walk", "rennen": r"run|jog", "sprinten": r"sprint",
    "achteruit": r"back", "schieten": r"shoot|fire", "herladen": r"reload", "steken": r"stab|attack|melee|slash",
    "geraakt": r"hit|react", "dood1": r"death|die|dead|fall", "dood2": r"death|die|dead|fall", "rollen": r"roll|dodge",
    "klimmen": r"climb|ladder", "zitten": r"sit|chair", "zwemmen": r"swim", "dansen": r"dance", "rijden": r"driv",
}


def pad(p):
    if p.startswith("privaat:"):
        return PRIVAAT / p[8:]
    return REPO / p


def _bronlijst():
    cfg = json.loads((HIER / "bronnen.json").read_text())
    return cfg


def fbx_naar_glb(fbx):
    """Mixamo-FBX (alleen botten) -> GLB-cache via headless Blender (pip bpy)."""
    CACHE.mkdir(exist_ok=True)
    uit = CACHE / (Path(fbx).stem + ".glb")
    if uit.exists() and uit.stat().st_mtime >= Path(fbx).stat().st_mtime:
        return uit
    code = (
        "import bpy,sys\n"
        "bpy.ops.wm.read_factory_settings(use_empty=True)\n"
        f"bpy.ops.import_scene.fbx(filepath={str(fbx)!r})\n"
        f"bpy.ops.export_scene.gltf(filepath={str(uit)!r}, export_format='GLB', export_animations=True, export_skins=True,"
        " export_force_sampling=True, export_optimize_animation_size=False, use_selection=False)\n"
    )
    subprocess.run([sys.executable, "-I", "-c", code], check=True, capture_output=True)
    return uit


def bronbestanden(met_fbx=True):
    """[(bron_id, glb-pad, licentie)]"""
    cfg = _bronlijst(); out = []
    pk = pakketdir()
    if (pk / "index.json").exists():
        for e in json.loads((pk / "index.json").read_text()):
            if (pk / e["bestand"]).exists():
                out.append((e["id"], pk / e["bestand"], e["licentie"]))
        for f in sorted(glob.glob(str(BIEB / "**" / "*.glb"), recursive=True)):
            out.append(("bieb", Path(f), "zie bibliotheek/BRONNEN.md"))
        return out
    for b in cfg["glb"]:
        if b["id"] == "bieb":
            for f in sorted(glob.glob(str(BIEB / "**" / "*.glb"), recursive=True)):
                out.append(("bieb", Path(f), b["licentie"]))
            continue
        pats = [b["pad"]] if "pad" in b else [b["glob"]]
        for p in pats:
            q = pad(p)
            for f in sorted(glob.glob(str(q), recursive=True)) if "*" in p else ([str(q)] if q.exists() else []):
                out.append((b["id"], Path(f), b["licentie"]))
    if met_fbx:
        for b in cfg["fbx"]:
            for f in sorted(glob.glob(str(BIEB / "mixamo" / "anim_*.fbx") if "bibliotheek/mixamo" in b["glob"] else str(pad(b["glob"])))):
                try:
                    out.append((b["id"], fbx_naar_glb(f), b["licentie"]))
                except Exception as e:
                    print(f"[bieb] FBX {f} overgeslagen: {str(e)[:80]}")
    return out


def index(met_fbx=True):
    """Alle clips: lijst dicts {bron, bestand, clip, licentie}."""
    from glbio import Glb
    res = []
    for bid, f, lic in bronbestanden(met_fbx):
        try:
            g = Glb(f)
        except Exception as e:
            print(f"[bieb] {f} overgeslagen: {e}"); continue
        names = g.clips()
        for c in names:
            res.append(dict(bron=bid, bestand=str(f), clip=c, licentie=lic, bestandsnaam=Path(f).name))
    return res


def kies(doel, idx):
    """Beste lokale clip voor spelnaam `doel` of None."""
    for bron, rx in STANDAARD.get(doel, []):
        for e in idx:
            if e["bron"] == bron and re.search(rx, e["clip"] if bron != "mixamo" else e["bestandsnaam"], re.I):
                return e
    return None


def zoek_verwant(doel, idx, max_n=5):
    """Als `doel` ontbreekt: clips in alle bronnen die er op lijken (ter suggestie)."""
    rx = SYNONIEMEN.get(doel, re.escape(doel))
    return [e for e in idx if re.search(rx, e["clip"], re.I)][:max_n]
