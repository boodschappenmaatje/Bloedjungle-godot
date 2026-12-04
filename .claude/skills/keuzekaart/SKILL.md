---
name: keuzekaart
description: Maak een keuzekaart (Artifact) voor Dennis bij een nieuwe stap, model of gameplayfunctie. Gebruik als de gebruiker /keuzekaart zegt of een stap begint waarvoor eerst keuzes nodig zijn (zie docs/GENERALS_PLAN.md).
disable-model-invocation: true
argument-hint: <onderwerp>
---

# Keuzekaart voor Bloedjungle

Dennis wil bij elke stap eerst keuzes voorgelegd krijgen over uiterlijk, gevoel, techniek en prestaties, en daarna pas laten bouwen. Onderwerp: $ARGUMENTS

## Stappen
1. **Lees eerst** wat er al is: `docs/GENERALS_PLAN.md`, de relevante code/scènes en bestaande keuzes in het projectgeheugen. Stel geen vragen over wat al vaststaat en bied geen opties aan die al gekozen of afgewezen zijn.
2. **Bedenk 6-12 vragen**, elk met 2-3 opties (A, B, C) en een duidelijke aanbeveling. Per vraag een korte uitleg in gewone taal: hoe het eruitziet of speelt, wat het aan prestaties kost (fps-eis: minimaal 60 fps op de native iPhone-app), wat het aan werk of risico betekent. Sluit af met een samenvatting van de aanbevolen reeks, bijvoorbeeld "1A-9A".
3. **Maak één Artifact (HTML)** in het Nederlands, mobiel-eerst (Dennis gebruikt iPhone/iPad): eerst `quickstart` met intent `other` en de skill `artifact-design` laden. Stijl zoals eerdere kaarten (bijv. `generals/garnizoen/garnizoen-keuzes.html` in de projectbestanden): één smalle kolom, per vraag grote tikbare kaarten met letter, aanbevolen optie gemarkeerd, een vaste balk onderin met de gekozen code ("1A 2B ..."), licht en donker thema.
4. **Maak de keuze doorgeefbaar**: Dennis tikt, de balk toont de code, hij plakt of typt die in de thread. Gebruik de `artifact-capabilities` skill alleen als opslag echt nodig is.
5. **Bouw niets** vóór Dennis gekozen heeft. Zet de kaart-link en de aanbeveling in een korte reactie.
6. **Na zijn keuze:** sla de gekozen reeks en de link op in het projectgeheugen (één bestand per onderwerp), bouw daarna alleen de gekozen varianten als Draft PR. Niet mergen of OTA publiceren zonder aparte go.
