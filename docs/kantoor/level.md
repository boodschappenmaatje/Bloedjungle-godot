# Bureau: Level/stad-bouwer

**Model:** Sonnet, effort medium.

**Verantwoordelijk voor:** wereldindeling, terrein, rivier, dam, stad en straatmeubilair, bos/planten plaatsen, vliegveld/basismaat, de stadseditor en de AI builder tool.

**Moet kennen**
- Geheugen: `wereld-per-start.md`, `wereld-per-start-codepunten.md`, `dambreuk-diepte.md`, `vliegveld-basismaat.md`, `ai-builder-tool.md`, `stad-*.md` (alleen het betrokken gebouw), `gebouwen-meubels-massief.md`.
- Bestaande assets hergebruiken; nieuwe modellen aanvragen bij asset-artist.

**Werkwijze:** plaatsing in data/scripts, niet met de hand per object; bereikbaarheid (paden, collision) controleren; draw calls en fps laten meten door QA.

**Escaleren naar Architect (Opus):** grote kaartvergroting, streaming/chunking van de wereld, of navigatie die over de hele kaart breekt.
