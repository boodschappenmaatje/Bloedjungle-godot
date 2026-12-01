# CLAUDE.md — Bloedjungle (Claude Code)

## Permanente standaard: BLOEDJUNGLE HIGH QUALITY SHOWCASE (VQ2 als ondergrens)

**Dit is een verplicht projectcontract.** Voor **elke** 3D-model-/animatie-/viewer-taak geldt de canonieke [docs/ASSET_QUALITY_STANDARD.md](docs/ASSET_QUALITY_STANDARD.md), inclusief de High Quality Showcase-productie, interactieve ontwerpgoedkeuring en de bestaande VQ2-ondergrens. De gebruiker hoeft die standaard niet in zijn korte verzoek te herhalen.

Lees vervolgens [docs/vq2/README.md](docs/vq2/README.md) en de relevante `bron/<asset>/`-generator/README, `assets/*.glb` en betrokken Godot-scènes/scripts. De bestaande **VQ2-kazerne, wachttoren en legerjeep** zijn de geaccepteerde visuele/productietechnische referentie. Dit project is 3D top-down, realistische militaire jungle, met Windows 11 en de native iPhone-app (OTA) als primaire doelen.

### Verplicht uitvoeren
0. **Nieuw model:** overleg eerst met de gebruiker over uiterlijk, gamefuncties, animaties (werkelijke Blender-clips versus Godot-gestuurd), effecten en prestatiebudget; leg de Asset Design Specification vast; begin geen definitieve productie vóór expliciete goedkeuring. **Bestaand model vervangen:** voer de korte opdracht uit op basis van bestaande code, behoud alle gameplaycontracten, stel geen vragen over al bekende informatie.
0. **Productieketen:** gebruik waar beschikbaar de lokale Bloedjungle 3D Production Pipeline 1.0 — High Quality Showcase op de gekoppelde iMac voor apart HQ-bronmodel en geoptimaliseerde Godot-gameversie. Meld ontbrekende lokale toegang en verzin geen render- of fysieke iPhone-testresultaten.
1. Bouw **werkelijke** Blender-assets met geloofwaardige vormen, top-down leesbaarheid, hoogwaardige PBR-brontexturen, correcte normals/UV's en gecontroleerde slijtage. Lever bewerkbare `.blend`, reproduceerbare Blender-Python-code en importeerbare `.glb` op. Gebruik voor zware taken waar mogelijk gratis headless Blender of GitHub Actions; geen betaalde provider zonder toestemming.
1a. Lever bij ieder model ook een afzonderlijke `.usdz`-preview voor iPhone Bestanden/Quick Look, met PBR-materialen en afgesproken animaties wanneer de bron die betrouwbaar bevat. Gebruik iCloud Drive `Bloedjungle Previews` wanneer beschikbaar; de `.blend` en Godot-`.glb` blijven de bron/game-export. Zie de canonieke standaard voor export, validatie en fallback.
2. Behoud bestaande Godot-functies, assetpaden, pivots, collision, deuren, dak/klim-/slooplogica, rigs en animatiecontracten. De **statische** `legerjeep.glb` is niet `jeep.glb` met bestuurbare gameplay.
3. Voeg alle nieuwe/gewijzigde 3D-modellen toe aan de **bestaande** `tools/blender-vq2-viewer/` met 360°/zoom, gamecamera, oud/nieuw waar relevant en **zichtbaar werkende animatiebediening** voor echte GLB-clips. Voor scriptgestuurde animaties ook een Godot-demonstratie. Geen nepclips.
4. Test echte GLB-uitvoer, Godot-import en regressies; maak voor/na-opnames met identieke camera en belichting; rapporteer triangle/material/texture en performance. Noem niet-uitgevoerde iPhone/Safari/Xogot-metingen expliciet.
5. Gebruik een **aparte branch + Draft PR** bij game-/modelwijzigingen. **Niet naar main mergen of naar de gedeelde `updates`-OTA publiceren** zonder afzonderlijke expliciete gebruikersgoedkeuring.

**Voorkom stijlversplintering:** `docs/ASSET_QUALITY_STANDARD.md` is de enige inhoudelijke standaard, ook voor ChatGPT Codex via `AGENTS.md`. Wijzig deze canonieke standaard als de gebruiker een nieuwe versie goedkeurt; schrijf geen zelfstandige tegenstrijdige Claude-stijlregels.

Voor niet-3D-taken zijn deze regels niet onnodig van toepassing.

## Primaire game-testomgeving (vaste gebruikersafspraak, 30 oktober 2026)
- **Test Bloedjungle primair op de native iPhone-app via de bestaande OTA-updateprocedure.** De gebruiker geeft expliciete toestemming per gewenste merge/publicatie; merge of OTA nooit stilzwijgend voor andere wijzigingen.
- **Xogot haalt op de iPhone te lage FPS** en is daarom geen betrouwbare maatstaf voor native prestaties. Gebruik Xogot hooguit voor snelle import-/editorproeven en noem Xogot-FPS nooit gelijk aan native-app-FPS.
- Voor beeldsnelheid, touchgedrag, camera en grote gevechten is de **native iPhone-app** de doorslaggevende acceptatietest. Meld "NIET GETEST" wanneer geen echte native meting beschikbaar is. Indien expliciet om OTA-test wordt gevraagd: controleer de bestaande `.github/workflows/ota.yml`, publiceer alleen na toestemming en verifieer de release-workflow.

## Productrichting: Generals-achtige RTS met speelbare soldaat (vastgesteld 1 november 2026)
Lees voor elke gameplay-/basis-/eenheden-/vijandtaak eerst [docs/GENERALS_PLAN.md](docs/GENERALS_PLAN.md): daar staan Dennis' gekozen onderdelen, prioriteiten, fasering (Generals-kern eerst), wat niet gekozen is en dat de huidige golven eruit gaan. Eén stap per keer, Draft PR, niet mergen of OTA publiceren zonder aparte goedkeuring. Wijzig het plan in dat document, niet hier.

## Ponytail (codeerstijl, toegevoegd 1 december 2026)
Ponytail (https://github.com/DietrichGebert/ponytail, MIT, commit ebd8654) staat standaard aan op niveau **full**, ook in cloudsessies waar de plugin niet laadt. Volg bij elke codeertaak de regels in [.claude/skills/ponytail/SKILL.md](.claude/skills/ponytail/SKILL.md). De skills `/ponytail [lite|full|ultra|off]`, `/ponytail-review`, `/ponytail-audit`, `/ponytail-debt`, `/ponytail-gain` en `/ponytail-help` staan in `.claude/skills/`. Uitzetten met "stop ponytail" of "normal mode".
Bij strijd winnen de projectregels hierboven (Nederlands antwoorden, High Quality Showcase, Draft PR, geen merge/OTA zonder go): Ponytail schrapt nooit iets wat die regels of de gebruiker vragen.
