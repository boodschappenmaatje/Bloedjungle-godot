# Het Bloedjungle-kantoor

Vaste rollen ("bureaus") voor al het werk aan Bloedjungle. Doel: elke klus bij het goedkoopste model dat hem aankan, met korte vaste instructies, zodat agents minder hoeven te herlezen en minder credits verbruiken.

Overzicht voor Dennis: het kantoor-scherm https://claude.ai/artifact/Shx4BedEZu4j2UVzJbrFTu (privé, alleen Dennis). Daar staat bovenaan **Wacht op jou** (alleen wat Dennis' keuze of actie nodig heeft, met A/B-knoppen), daaronder de **testwachtrij** (gemergde versies die nog niet op zijn iPhone getest zijn), de **vaste rollen** en per bureau wie bezig is. Helemaal bovenaan staat de **3D-commandopost**: elk bureau is een soldaat die laat zien wat hij doet. Rollen, de twee lijsten, alarm, stapmeldingen en het verdelen van grote klussen: zie [rollen.md](rollen.md).

## Bureaus

| Bureau | Bestand | Model / effort | Doet |
|---|---|---|---|
| Producer | [producer.md](producer.md) | Sonnet, low | Verdeelt werk, keuzekaarten, bewaakt merge/OTA-regels, werkt kantoor bij |
| Gameplay-developer | [gameplay.md](gameplay.md) | Sonnet, medium | GDScript, besturing, AI, Generals-stappen, HUD |
| 3D/asset-artist | [asset-artist.md](asset-artist.md) | Sonnet, medium | Blender, Meshy, importstraat, VQ2-viewer, .glb/.usdz |
| VFX/audio | [vfx-audio.md](vfx-audio.md) | Sonnet, medium | Effecten, deeltjes, shaders, geluid |
| Level/stad-bouwer | [level.md](level.md) | Sonnet, medium | Wereld, stad, terrein, rivier, dam, plaatsing assets |
| QA/performance | [qa.md](qa.md) | Haiku (Sonnet bij twijfel), low | Import/regressietests, fps-budget, voor/na-opnames, rapport |
| Architect | [architect.md](architect.md) | Opus, high, alleen op afroep | Grote ontwerpkeuzes, vastgelopen bugs, refactors |

## Werkwijze (routering door de coordinator / Producer)

1. **Nieuwe vraag van Dennis** -> Producer kiest één bureau op trefwoord:
   - model, Meshy, Blender, texture, viewer, .glb -> **asset-artist**
   - knop, besturing, vijand-AI, eenheid, basis, Generals, HUD, menu -> **gameplay**
   - explosie, vuur, rook, deeltjes, schot, geluid -> **vfx-audio**
   - stad, kaart, terrein, rivier, dam, bomen plaatsen, builder -> **level**
   - fps, hapert, test, regressie, "werkt het?" -> **qa**
   - meerdere bureaus tegelijk, of 2x vastgelopen -> **architect** (eerst Dennis vragen: Opus kost meer)
2. Producer start één thread per taak met in de opdracht: `Bureau: <bureau>. Rol: <Bouwer|Modelmaker|Tester|Reviewer|Opruimer>. Lees docs/kantoor/<bureau>.md en docs/kantoor/rollen.md.` plus de taak en de relevante geheugenbestanden. Niet de hele geschiedenis meesturen.
3. Een grote klus over meerdere rollen tegelijk verdelen mag alleen na Dennis' ja op Wacht op jou (zie rollen.md, afspraak 6A). Anders: een taak die twee bureaus raakt krijgt één eigenaar (het bureau met het meeste werk); het andere bureau levert via een korte vervolgthread.
4. Elke thread werkt het kantoor-scherm bij bij start (`bezig`), bij wachten op Dennis (`wacht`) en bij afronding (`klaar`), voor zowel zijn bureau als zijn rol, en schrijft bij elke checkliststap één regel in `logboek` (stapmelding). Gaat CI, export of OTA mis, dan zet hij `alarm`. Moet Dennis kiezen, dan komt de vraag ook in `wachtopjou`; na een OTA komt de versie in `testwachtrij`. Zie "Kantoor bijwerken" hieronder.
5. Na het werk: QA-check (goedkoop) vóór de Draft PR wordt gemeld, behalve bij pure documentwijzigingen.

## Spaarregels voor alle bureaus

- Lees alleen je eigen bureaubestand, de genoemde geheugenbestanden en de bestanden die je gaat wijzigen. Geen volledige repo-verkenning, geen subagents tenzij Dennis erom vraagt.
- Zwaar of herhaald werk (renders, batch-exports, tests) via een script of GitHub Actions, niet stap voor stap in de chat.
- Één stap per keer, Draft PR, **nooit mergen of OTA publiceren zonder Dennis' aparte go** (zie CLAUDE.md).
- Opschalen naar Opus of effort high alleen na expliciete melding aan Dennis (geheugen `model-en-effort.md`).
- Testresultaten niet herhalen als er niets veranderd is; alleen falende tests opnieuw draaien.

## Kantoor bijwerken

Het kantoor-scherm leest een kleine database in het artifact (collectie `bureaus`, één document per rol: `producer`, `gameplay`, `asset`, `vfx`, `level`, `qa`, `architect`). Een thread werkt zijn bureau bij met de ArtifactData-tool (`update`, met `if_version` van de laatste read):

```json
{ "status": "bezig|wacht|klaar|vrij", "taak": "korte zin", "model": "Sonnet medium",
  "thread": "cmsg_...", "pr": "#123 of leeg", "bijgewerkt": "2026-11-29T12:00:00Z" }
```

Daarnaast één regel in collectie `logboek` (`add`/`set` met nieuwe id): `{ "rol", "tekst", "tijd" }`. Dat kost één kleine tool-call per statuswissel, geen API-kosten.
