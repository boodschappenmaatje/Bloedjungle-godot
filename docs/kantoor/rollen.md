# Vaste rollen, Wacht op jou en testwachtrij

Naast de zeven **bureaus** (vakgebied + model) krijgt elke thread één vaste **rol**: wat de agent in deze thread doet. Een rol werkt altijd vanuit één bureau. De coordinator geeft beide mee: `Bureau: <bureau>. Rol: <rol>. Lees docs/kantoor/<bureau>.md en docs/kantoor/rollen.md.`

## De vijf rollen

| Rol | Model | Bureau | Doet | Doet niet |
|---|---|---|---|---|
| **Bouwer** | Sonnet, medium | Gameplay, Level of VFX | Bouwt één gekozen stap op een eigen branch, Draft PR met tests en voor/na-beelden; zet een vraag op Wacht op jou als Dennis moet kiezen | Mergen, OTA, modellen maken |
| **Modelmaker** | Sonnet, medium | 3D / Assets | Maakt of verwerkt 3D-modellen (Blender, Meshy, importstraat) volgens `docs/ASSET_QUALITY_STANDARD.md`: .blend, .glb, .usdz, VQ2-viewer | Gameplaycode buiten het inbouwen van het model |
| **Tester** | Haiku, low | QA / Prestatie | Headless tests, import, fps, voor/na; zet elke merge + OTA in de testwachtrij; leest meldingen uit het foutenlogboek en koppelt ze aan een versie | Fixes bouwen (geeft het door aan een Bouwer) |
| **Reviewer** | Sonnet, medium (Opus op afroep) | Producer | Leest elke Draft PR na vóór Dennis' go: regressies, gameplaycontracten, CLAUDE.md; merget en publiceert OTA **alleen** na Dennis' expliciete go | Zelf features bouwen |
| **Opruimer** | Haiku, low | Producer | Houdt kantoor, wachtrij en projectgeheugen bij; sluit afgehandelde vragen; stelt een lijst verouderde Draft PR's/branches voor en sluit pas na Dennis' akkoord | Iets verwijderen zonder akkoord |

## Kantoor-scherm: drie nieuwe collecties

Zelfde artifact en tool als de bureaus (ArtifactData, `update` met `if_version`). Alleen de eigenaar (Dennis, en threads die als hem schrijven) mag schrijven.

### `rollen` (doc-id = `bouwer`, `modelmaker`, `tester`, `reviewer`, `opruimer`)

```json
{ "status": "bezig|wacht|klaar|vrij", "taak": "korte zin", "thread": "cmsg_...", "pr": "#123", "bijgewerkt": "ISO-tijd" }
```

Bij start `bezig`, bij wachten op Dennis `wacht`, bij afronden `vrij` met lege taak.

### `wachtopjou` (één document per vraag of actie voor Dennis)

```json
{ "volgorde": 1, "soort": "keuze|actie", "rol": "Bouwer", "status": "open|beantwoord|afgehandeld",
  "vraag": "korte vraag", "uitleg": "één of twee zinnen",
  "opties": [{"code":"A","label":"...","gevolg":"wat er gebeurt"}, {"code":"B","label":"...","gevolg":"..."}],
  "aanbevolen": "A", "link": "https://claude.ai/artifact/... (keuzekaart, optioneel)",
  "pr": ["312"], "thread": "cmsg_..." }
```

- Alleen zetten wat echt Dennis' keuze of actie nodig heeft. Twee tot vier opties, één aanbevolen.
- Dennis tikt een letter: de pagina schrijft `gekozen`, `gekozen_tijd` en `status: "beantwoord"`.
- De thread of Opruimer leest beantwoorde vragen (`query` op `status == beantwoord`), voert de keuze uit en zet daarna `status: "afgehandeld"` (verdwijnt van het scherm).
- Een tik is een keuze, geen vrijbrief: **mergen en OTA blijven een aparte, expliciete go van Dennis** zoals in CLAUDE.md. Een tik "Ja, mergen" op een merge-vraag geldt als die go voor precies die PR.

### `testwachtrij` (één document per versie die gemerged + OTA is)

```json
{ "volgorde": 1, "status": "wacht|goed|probleem", "versie": "v249", "gemerged": "ISO-tijd",
  "titel": "wat er nieuw is", "testen": "waar Dennis op moet letten", "pr": ["327"] }
```

- De Reviewer of Tester zet een nieuw document direct na een geslaagde OTA (nieuwste krijgt `volgorde` 1, schuif de rest op of gebruik een lager getal).
- Dennis tikt **Werkt** (`status: "goed"`, `getest`) of **Probleem** met een korte tekst (`status: "probleem"`, `opmerking`).
- De Tester kijkt bij elke ronde naar `status == probleem` en start via de coordinator een fix-thread voor een Bouwer.

## 3D-commandopost (2 december, Dennis koos 1A 2A 3A 4A 5A 6A 7B)

Bovenaan het kantoor-scherm staat een 3D-commandopost in de jungle. Elk bureau is een soldaat (onze VQ2-soldaat) met een statuslamp:

| Lamp | Betekenis | Soldaat |
|---|---|---|
| groen | `bezig` | staat aan zijn bureau en typt, ballon met de laatste stap |
| geel | `wacht` (op Dennis) | staat met zijn hand omhoog |
| rood + zwaailicht | alarm | staat aan zijn bureau, ballon met wat er mis is |
| blauw | `klaar` | juicht kort, staat naast zijn bureau |
| grijs | `vrij` | zit op de bank |

Een rol hoort bij een bureau: Bouwer → Gameplay, Modelmaker → 3D / Assets, Tester → QA, Reviewer en Opruimer → Producer. Werkt een Bouwer vanuit Level of VFX, zet dan `"bureau": "level"` (of `vfx`) in het `rollen`-document. Het bureau toont de drukste stand van het bureau zelf en zijn rollen.

Dennis tikt op een soldaat (taak, PR, thread, vraag beantwoorden) of op het whiteboard (testwachtrij: Werkt of Probleem). Met **Volg** vliegt de camera naar wie bezig is, met **Rondlopen** loopt hij zelf rond met een joystick.

### Alarm

Zet bij een mislukte CI-run, export of OTA `"alarm": "korte zin"` in het eigen `bureaus`- of `rollen`-document (bijvoorbeeld `"OTA #548 mislukt: signing"`). Haal het weg met `{"alarm": {"__delete__": true}}` zodra het weer werkt. Een `probleem` in de testwachtrij zet vanzelf alarm op QA.

## Stapmeldingen (afspraak 4A)

Elke thread schrijft bij **elke stap van zijn checklist** één regel in `logboek`, zodat de soldaat in de commandopost laat zien wat er nu gebeurt:

```json
{ "rol": "gameplay", "tekst": "Stap 2/4: parachutisten bouwen", "tijd": "ISO-tijd" }
```

- `rol` is het bureau-id (`producer`, `gameplay`, `asset`, `vfx`, `level`, `qa`, `architect`) of het rol-id (`bouwer`, `modelmaker`, `tester`, `reviewer`, `opruimer`).
- Nieuw document met een eigen doc-id, bijvoorbeeld `20261202-1612-gameplay`. Kort houden (max. ±70 tekens).
- Alleen bij een nieuwe checkliststap, niet bij elke opdracht: een paar regels per taak.

## Grote klussen verdelen (afspraak 6A)

Een klus wordt alleen over meerdere agents tegelijk verdeeld als Dennis daar ja op zegt:

1. De Producer (of de coordinator) ziet een grote klus, bijvoorbeeld een nieuw model én gameplay én tests.
2. Hij zet een vraag op **Wacht op jou**: "Verdelen over Bouwer + Modelmaker + Tester?" met A = ja, verdelen (sneller, meer credits) en B = nee, één thread (zuiniger). Aanbevolen kiest hij per klus.
3. Bij A start de coordinator per rol een eigen thread met een duidelijke grens (welke bestanden van wie), een gezamenlijke branch-afspraak en één Draft PR per rol. Bij B blijft het één thread.
4. Elke deelthread zet zijn eigen rol op `bezig` en schrijft stapmeldingen; zo staan er in de commandopost meerdere soldaten tegelijk aan het werk.

Zonder Dennis' ja wordt er nooit verdeeld.
