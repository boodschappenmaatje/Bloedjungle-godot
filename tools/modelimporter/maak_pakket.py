#!/usr/bin/env python3
"""Verzamel de animatiebibliotheek in tools/modelimporter/pakket/ (komt in de .exe).

    python3 -I tools/modelimporter/maak_pakket.py [--alles]

Standaard alleen bronnen waarvan de bestanden in deze (publieke) repo staan: VQ2/NVIDIA/Meshy-API.
Mixamo (Adobe-voorwaarden) en Quaternius-UAL staan in de privé-repo en gaan alleen mee met --alles
(voor een .exe die je alleen zelf gebruikt, niet voor een publiek artefact).
"""
import json, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bibliotheek as B

alles = "--alles" in sys.argv
uit = B.HIER / "pakket"
if uit.exists():
    shutil.rmtree(uit)
(uit / "animaties").mkdir(parents=True)
index = []; MB = 0
for bid, f, lic in B.bronbestanden(met_fbx=alles):
    if not alles and bid in ("mixamo", "ual", "bieb"):
        continue
    naam = f"{bid}__{Path(f).name}"
    shutil.copy(f, uit / "animaties" / naam)
    index.append(dict(id=bid, bestand=f"animaties/{naam}", licentie=lic)); MB += Path(f).stat().st_size / 1e6
(uit / "index.json").write_text(json.dumps(index, indent=1))
print(f"pakket: {len(index)} bestanden, {MB:.1f} MB -> {uit}")
