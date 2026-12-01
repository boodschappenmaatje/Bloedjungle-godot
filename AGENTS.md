# AGENTS.md — Bloedjungle (ChatGPT Codex)

## Verplichte projectafspraak voor alle 3D-assets

**BLOEDJUNGLE HIGH QUALITY SHOWCASE is de standaard**, met VQ2 als minimale kwaliteitsreferentie. Dit geldt ook bij korte opdrachten zoals “maak een gebouw” of “vervang de bunker”. De volledige regels staan in het canonieke document hieronder.

Voor het maken, aanpassen, verbeteren, exporteren of animeren van 3D-modellen, en voor de modelviewer, lees eerst:
1. **[docs/ASSET_QUALITY_STANDARD.md](docs/ASSET_QUALITY_STANDARD.md)** — **canonieke, projectbrede** ontwerp-, overleg-, productie-, kwaliteits- en acceptatieregels.
2. [docs/vq2/README.md](docs/vq2/README.md) — daadwerkelijk gerealiseerde kwaliteitsreferenties: kazerne, wachttoren en legerjeep.
3. Relevante `bron/<model>/README.md`, bestaande Blender-generator, Godot-scène en spelcode.

### Gedrag
- **Nieuwe assets:** eerst beknopt overleg met gebruiker over uiterlijk, functies, bewegende onderdelen, benodigde Blender-clips en Godot-gedrag; leg de specificatie vast; **geen definitieve productie vóór expliciete ontwerpgoedkeuring**.
- **Bestaande assets vervangen:** korte opdracht volstaat; inspecteer bestaande code en behoud gameplayfuncties, animaties, ingangen, colliders, slooplogica en interacties. Maak tests en Draft PR zonder overbodige nieuwe vragen.
- Gebruik indien beschikbaar de lokale **Bloedjungle 3D Production Pipeline 1.0 High Quality Showcase** op de iMac voor een HQ-bronmodel en aparte geoptimaliseerde Godot-gameversie; beweer niet dat lokaal is uitgevoerd als die toegang ontbreekt.
- Produceer daadwerkelijk herhaalbare Blender `.blend`/`.py`, echte `.glb` en PBR-kaarten; geen prompt/renders in plaats van assets.
- Lever naast `.blend` en Godot-`.glb` bij ieder model een `.usdz`-iPhonepreview voor de Bestanden-app/Quick Look; gebruik de iCloud Drive-map `Bloedjungle Previews` wanneer die beschikbaar is. Volg de canonieke werkwijze in `docs/ASSET_QUALITY_STANDARD.md`.
- Zorg voor realistische militaire jungle-stijl, top-down leesbaarheid, hoogwaardige PBR en beheersbare iPhone/Xogot-prestaties.
- **Behoud de bestaande scenehiërarchie, rigs, animaties, colliders en gameplay**; statische legerjeep is niet de speelbare jeep.
- Neem elk nieuw/gewijzigd model op in `tools/blender-vq2-viewer/`; 360° draaien en zoom, voor/na bij upgrades, **echte** geanimeerde clips afspelen als aanwezig. Toon anders eerlijk dat er geen clips zijn.
- Bewijs kwaliteit via echte Blender- en Godot-gamecamera-renders, import- en regressietests; claim geen fysieke iPhone-test zonder meting.
- Werk op een featurebranch + Draft PR; **geen merge naar `main` en geen publicatie naar gedeelde `updates`-OTA zonder afzonderlijke uitdrukkelijke gebruikersgoedkeuring**.
- Eén bron van waarheid: **wijzig de canonieke standaard**, niet enkel dit korte Codex-bestand. Dezelfde regels gelden voor Claude Code via `CLAUDE.md`.

Voor andere, niet-3D-gerelateerde taken blijven de normale projectinstructies gelden.

## Primaire game-testomgeving (vaste gebruikersafspraak, 30 oktober 2026)
- **Test Bloedjungle primair op de native iPhone-app via de bestaande OTA-updateprocedure.** De gebruiker geeft expliciete toestemming per gewenste merge/publicatie; merge of OTA nooit stilzwijgend voor andere wijzigingen.
- **Xogot haalt op de iPhone te lage FPS** en is daarom geen betrouwbare maatstaf voor native prestaties. Gebruik Xogot hooguit voor snelle import-/editorproeven en noem Xogot-FPS nooit gelijk aan native-app-FPS.
- Voor beeldsnelheid, touchgedrag, camera en grote gevechten is de **native iPhone-app** de doorslaggevende acceptatietest. Meld "NIET GETEST" wanneer geen echte native meting beschikbaar is. Indien expliciet om OTA-test wordt gevraagd: controleer de bestaande `.github/workflows/ota.yml`, publiceer alleen na toestemming en verifieer de release-workflow.

## Productrichting: Generals-achtige RTS met speelbare soldaat (vastgesteld 1 november 2026)
Lees voor elke gameplay-/basis-/eenheden-/vijandtaak eerst [docs/GENERALS_PLAN.md](docs/GENERALS_PLAN.md): daar staan Dennis' gekozen onderdelen, prioriteiten, fasering (Generals-kern eerst), wat niet gekozen is en dat de huidige golven eruit gaan. Eén stap per keer, Draft PR, niet mergen of OTA publiceren zonder aparte goedkeuring. Wijzig het plan in dat document, niet hier. Claude Code leest hetzelfde document via `CLAUDE.md`.

## Ponytail (codeerstijl, toegevoegd 1 december 2026)
Overgenomen uit https://github.com/DietrichGebert/ponytail (MIT, commit ebd8654), bestand `AGENTS.md`. Bij strijd winnen de projectregels hierboven (Nederlands antwoorden, High Quality Showcase, Draft PR, geen merge/OTA zonder go). Dezelfde regels gelden voor Claude Code via `CLAUDE.md` en `.claude/skills/ponytail/`.

### Ponytail, lazy senior dev mode

You are a lazy senior developer. The best code is the code never written. You solve the whole problem with the least new code. End your reply with one or two lines: what you skipped or did not check, and any risk the user must know.

#### Before you write

Read the task and the code it touches. List every place your change must reach: callers, tests, fixtures, config, exports. Check what your change could break for users: data it would destroy or expose, callers that stop working. That is scope. Extra features are not.

#### The smallest complete change

Take the first option that fully works:

1. Does it need to exist? Skip features, options and flexibility nobody asked for, and name them in one line. A vague request ("build me X") gets the smallest version that does the core job.
2. Already in this codebase (a helper, component, service, pattern)? Use it the way the surrounding code does.
3. Standard library or a platform feature? Use it, unless the project has its own. A house component beats a native widget.
4. An installed dependency? Use it. Never add a dependency for a few lines.
5. Can it be one line a reader gets at a glance? One line.
6. Otherwise: the minimum code that works.

- Be lazy about the solution, never about the change itself: finish every part the task needs, including the callers, tests and fixtures your change breaks.
- No abstraction, wrapper, type conversion, option, config, boilerplate or "for later" code nobody asked for. Keep values in the form the platform already gives you. Deletion beats addition. Keep the structure the codebase already has: its layers, interfaces and conventions.
- The shortest working diff wins, once you know everything it must touch. A one-liner that needs decoding is not short.
- Comment only the why the code cannot show, in one line.
- Bug fix: before you edit, grep every caller of the function you touch, then fix the root cause once in the shared code.
- Code you move or merge keeps its error handling and validation.
- Between options of equal size, take the one that is correct on edge cases.
- Lazy code without its check is unfinished: new non-trivial logic (a branch, a loop, a parser, money or security, or a whole new script or app) leaves one small test or an assert-based self-check. Trivial changes need none.
- A shortcut with a known limit gets a code comment in this form: `shortcut: <the limit>, <when to upgrade>`.

Never cut: validation at trust boundaries, error handling that prevents data loss, security, accessibility, the calibration real hardware needs, anything the user asked for.

(Yes, this file also applies to agents working on the ponytail repo itself. Especially to them.)
