"""Ontbrekende animaties zoeken.

Volgorde per ontbrekende spel-animatie:
 1. zoek een verwante clip in álle lokale bronnen (VQ2, NVIDIA, Meshy-API, Mixamo, CC0-sets), op Engelse trefwoorden
 2. haal de vrije online sets op (vrije_bronnen.json, alleen commerciële licenties) en zoek opnieuw
 3. als het nog niet lukt: schrijf ontbrekend.md met precies wat je zelf (gratis) bij Mixamo kunt downloaden;
    zet die .fbx in de map bibliotheek/mixamo/ en draai de importer opnieuw.
Geen betaalde API. (Meshy-animaties bestellen kost Meshy-credits: dat doet de importer nooit zonder opdracht.)
"""
import io, json, re, shutil, sys, urllib.request, zipfile
from pathlib import Path

import bibliotheek as B

HIER = Path(__file__).resolve().parent
BIEB = B.BIEB
MIXAMO_ZOEK = {  # spelnaam -> (zoekterm op mixamo.com, bestandsnaam)
    "kruipen": ("Crawling / Prone Forward", "anim_kruipen.fbx"), "granaat": ("Toss Grenade", "anim_granaat.fbx"),
    "springen": ("Jumping Down", "anim_springen.fbx"), "liggen": ("Prone Idle", "anim_liggen.fbx"),
    "bukken": ("Crouch Idle", "anim_bukken.fbx"), "gewond": ("Wounded Idle", "anim_gewond.fbx"),
    "opstaan": ("Getting Up", "anim_opstaan.fbx"), "helpen": ("Kneeling Idle", "anim_helpen.fbx"),
}


def haal_online(log):
    cfg = json.loads((HIER / "vrije_bronnen.json").read_text())
    nieuw = 0
    for b in cfg["bronnen"]:
        doel = BIEB / b["id"]
        if doel.exists() and any(doel.glob("**/*.glb")):
            continue
        for url in b["zip"]:
            try:
                log(f"download {b['naam']} ({b['licentie']}) ...")
                data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bloedjungle-importer"}), timeout=60).read()
                z = zipfile.ZipFile(io.BytesIO(data)); doel.mkdir(parents=True, exist_ok=True)
                for n in z.namelist():
                    if n.lower().endswith(".glb"):
                        (doel / Path(n).name).write_bytes(z.read(n)); nieuw += 1
                (doel / "LICENTIE.txt").write_text(f"{b['naam']}\n{b['licentie']}\n{url}\n")
                break
            except Exception as e:
                log(f"  mislukt: {str(e)[:80]}")
    return nieuw


def vul_aan(rap, idx, gekozen, g, tgt, cache, kopieer_clip, log):
    from glbio import Glb
    import humanoid
    ontbr = list(rap["ontbrekend"])
    # bibliotheek-map: {id}/*.glb zijn bronnen met id 'bieb'
    def herindexeer():
        return B.index(met_fbx=True)
    # 1. verwante lokale clips
    voorstellen = {}
    for doel in ontbr:
        for e in B.zoek_verwant(doel, idx):
            if e["bron"] in ("ual", "bieb", "meshyapi", "vq2_soldaat", "vq2_acties"):
                voorstellen[doel] = e; break
    # 2. online, daarna opnieuw
    rest = [d for d in ontbr if d not in voorstellen]
    if rest and haal_online(log):
        idx = herindexeer()
        for doel in rest:
            for e in B.zoek_verwant(doel, idx):
                voorstellen[doel] = e; break
    for doel, e in list(voorstellen.items()):
        try:
            c = kopieer_clip(g, tgt, cache, e, doel, rap)
        except Exception as ex:
            rap["overgeslagen"].append(dict(clip=doel, reden=repr(ex)[:100])); continue
        if c:
            rap["toegevoegd"].append(dict(clip=c, bron=f"{e['bron']}:{e['clip']} (gezocht, controleer of het past!)"))
            rap["ontbrekend"].remove(doel)
            log(f"'{doel}' gevonden als {e['bron']}:{e['clip']}")
    if rap["ontbrekend"]:
        regels = ["# Ontbrekende animaties", "",
                  "Niet automatisch te vinden. Download ze gratis bij https://www.mixamo.com (FBX Binary, Without Skin, 30 fps, In Place voor lopen/kruipen),",
                  "zet de bestanden in `tools/modelimporter/bibliotheek/mixamo/` en draai de importer opnieuw (Mixamo heeft geen publieke API, dus dit kan niet automatisch).", ""]
        for d in rap["ontbrekend"]:
            z = MIXAMO_ZOEK.get(d)
            regels.append(f"- **{d}**: zoek op Mixamo naar *{z[0]}*, bewaar als `{z[1]}`" if z else f"- **{d}**: geen bekende vrije bron; zoekterm bijv. `{B.SYNONIEMEN.get(d, d)}`")
        rap.setdefault("ontbrekend_tekst", "\n".join(regels))
    return rap
