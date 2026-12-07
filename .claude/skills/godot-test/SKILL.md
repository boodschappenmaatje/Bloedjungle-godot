---
name: godot-test
description: Draai de Godot-tests die bij de gewijzigde bestanden horen en geef een kort OK/FOUT-overzicht. Gebruik als de gebruiker /godot-test zegt of voordat een Draft PR wordt geopend.
disable-model-invocation: true
argument-hint: [testnaam ...]
---

# Godot-tests draaien

Tests staan in `tests/*_test.gd` en draaien headless via `tools/run_tests.sh`. Argumenten: $ARGUMENTS

## Stappen
1. **Godot aanwezig?** `godot --version` (de SessionStart-hook zet in cloudsessies Godot 4.7.2 klaar). Zo niet: zeg dat en stop, verzin geen resultaat.
2. **Welke tests?**
   - Zijn er argumenten, gebruik die testnamen (zonder `.gd`).
   - Anders: `git diff origin/main...HEAD --name-only` en `git status --short`. Kies tests die bij de gewijzigde scripts/scènes horen (zoek met `grep -l "<bestandsnaam of class>" tests/*_test.gd`). Is er geen koppeling, draai de naaste thematische test of vraag welke.
   - Draai **niet** de hele suite, behalve op uitdrukkelijk verzoek of als meer dan een vijfde van de gekozen tests faalt.
3. **Draai:** `tools/run_tests.sh <test1> <test2> ...` (per test maximaal 170 s; één test per aanroep als het lang duurt). Eerste keer na verse checkout: wacht tot de asset-import klaar is, anders geven alle tests onterecht "Parse Error: Identifier ... not declared".
4. **Bij FOUT:** herhaal alleen de mislukte tests na elke fix en meld dat in één regel ("3 van 40 mislukt, alleen die draai ik opnieuw"). Pas nooit een test aan of sla hem over om groen te krijgen.
5. **Rapporteer kort:** per test OK/FOUT met de eerste foutregel, en sluit af met: "Native iPhone-test: NIET GETEST" tenzij er een echte native meting is.
