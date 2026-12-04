"""Rapport voor de importer: RAPPORT.md. (plaatjesvel en viewer volgen in render_vel.py / viewer.py)"""
from pathlib import Path


def maak(rap, uit):
    r = rap; L = []
    L.append(f"# Importrapport: {r['naam']}\n")
    L.append(f"- Model: `{Path(r['model']).name}` → `{Path(r['glb']).name}` ({r['glb_mb']} MB)")
    L.append(f"- Driehoeken {r['driehoeken']:,}, materialen {r['materialen']}, texturen {r['texturen']}, knopen {r['knopen']}")
    if "maat_factor" in r:
        L.append(f"- Op maat gezet, schaalfactor {r['maat_factor']}")
    sk = r.get("skelet")
    if sk:
        L.append(f"\n## Skelet\n- {sk['botten']} botten, {sk['gekoppeld']} herkend als mensenbot; kijkrichting {sk['kijkrichting']}; heuphoogte {sk['heuphoogte']} m")
        L.append(f"- Ontbrekend: {sk['mist'] or 'niets'}")
    L.append("\n## Animaties gezet (bestaande bibliotheek)\n")
    L.append("| Clip | Bron |\n|---|---|")
    for t in r["toegevoegd"]:
        L.append(f"| {t['clip']} | {t['bron']} |")
    if r["ontbrekend"]:
        L.append(f"\n**Ontbrekend:** {', '.join(r['ontbrekend'])}")
    if r["overgeslagen"]:
        L.append("\n**Overgeslagen:** " + "; ".join(f"{o['clip']} ({o['reden']})" for o in r["overgeslagen"]))
    if r["eigen"]:
        L.append("\n## Eigen animaties\n")
        for e in r["eigen"]:
            L.append(f"- `{e['clip']}` ({e['soort']}{', automatisch' if e['auto'] else ''}): " + ", ".join(k['knoop'] + (f" as {k['as']}" if 'as' in k else "") for k in e["knopen"]))
    if r["waarschuwingen"]:
        L.append("\n## Let op\n" + "\n".join(f"- {w}" for w in r["waarschuwingen"]))
    if r.get("plaatjes"):
        L.append("\n## Plaatjes per animatie (vaste camera en licht, 5 momenten per clip)\n")
        for p in r["plaatjes"]:
            L.append(f"![{p}](rapport/{p})")
    L.append("\n## Niet getest\n- iPhone-prestaties en native fps: NIET GETEST.\n- Godot-import en afspelen: zie testresultaat in de PR.")
    (Path(uit) / "RAPPORT.md").write_text("\n".join(L) + "\n")
