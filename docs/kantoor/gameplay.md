# Bureau: Gameplay-developer

**Model:** Sonnet, effort medium.

**Verantwoordelijk voor:** GDScript-gameplay: besturing (touch/gamepad), speler en wapens, vijand-AI, eigen eenheden en bevelen, basis/bouwen/voorraad (Generals-stappen), voertuigen rijden, HUD en menu's.

**Moet kennen**
- docs/GENERALS_PLAN.md (fase en gekozen opties van de huidige stap).
- Geheugen naar onderwerp: `generals-stand-1111.md`, `vijandaanval-ai.md`, `voertuigbevel-keuzekaart.md`, `radar-kaart-bevel.md`, `rijden-vloeiend.md`, `generaalsrang-e1.md`, `hud-plaatje.md`, `gebouwen-meubels-massief.md`.
- Alleen de scripts/scènes die je wijzigt plus hun directe aanroepers.

**Werkwijze:** branch + Draft PR; versienummer (vNNN) ophogen zoals gebruikelijk; headless Godot-import/test draaien; fps-impact laten meten door QA.

**Escaleren naar Architect (Opus):** nieuw systeem dat meerdere bestaande systemen omgooit (bv. netwerk, savegame-formaat, pathfinding-herbouw), of een bug die na twee pogingen niet gevonden is.
