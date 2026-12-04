# Bloedjungle Model Importer

Programma (en commando) om een model uit Meshy **game-klaar** te maken, inclusief animaties. Volgt
[docs/ASSET_QUALITY_STANDARD.md](../../docs/ASSET_QUALITY_STANDARD.md). Gratis, lokaal, geen betaalde API. Bouwt voort op de
[importstraat](../importstraat/README.md) (zwaar statisch model → licht model met gebakken texturen); de importer voegt het
**skelet, de animaties en eigen bewegingen** toe.

## Gebruiken

**Windows-programma (aanbevolen).** Download `BloedjungleModelImporter-Windows.zip` onder *Actions > Model importer (Windows) >
Artifacts*, pak uit, start `BloedjungleModelImporter.exe`. Er opent een eigen venster:

1. **Sleep je Meshy-`.glb`** in het venster (Meshy: download als *GLB*, met *rigging* aan als het een mens/dier is).
2. **Kies je wensen**: basis- of alle animaties (of eigen lijst), maat in meter, ontbrekende animaties zelf zoeken, wielen/rotors automatisch laten draaien, Godot-projectmap.
3. **Eigen animaties** erbij (draaiende wielen, deur open, antenne wiebelt, ...): naam van het onderdeel, soort, waarde, duur.
4. **Maak game-klaar**. Rechts verschijnen de viewer (360°, gamecamera, een knop per animatie, tijdlijn) en het rapport.
5. **Kopieer naar het spel** zet `<naam>.glb` in `assets/` van je Godot-project. Je wensen worden onthouden.

Uitvoer staat in `Documenten\Bloedjungle\importer\uitvoer\<naam>\`: `<naam>.glb`, `RAPPORT.md`, `rapport.json`, `viewer.html`, evt. `ontbrekend.md`.

**Zonder venster** (Python 3.12 + `pip install numpy scipy`; optioneel `bpy==5.3.0 pillow` voor plaatjesvellen en Mixamo-FBX):

```
python3 -I tools/modelimporter/importeer.py model.glb uitmap --set basis --maat h1.8 --zoek --eigen eigen.json
python3 tools/modelimporter/programma.py        # het venster
```

## Wat het doet

| Stap | Wat |
|---|---|
| Skelet herkennen | botnamen van Mixamo/Meshy (`mixamorig:`), Meshy-API, VQ2 (`DEF-`), Rigify/Quaternius, Unreal, Biped → 22 vaste mensenbotten (romp 1-4 botten, links/rechts, `Leg`-dubbelzinnigheid Mixamo versus SOMA). Mist er een bot, dan staat dat in het rapport en worden er geen mensenanimaties gezet. |
| Animaties erop (retarget) | wereldrotatie-delta per bot t.o.v. de rusthouding + uitlijning van de botrichting + draai naar de kijkrichting; heupverplaatsing geschaald naar beenlengte. Vingers/gezicht blijven in rust. Mesh, materialen en texturen blijven ongemoeid. |
| Bibliotheek | VQ2 (10 + acties + klimmen + zitten), 6 NVIDIA-MotionBricks-bewegingen, 62 Meshy-API-clips, Mixamo-FBX (privé-repo), Quaternius-UAL CC0 (privé-repo), eigen map `bibliotheek/`. Spelnamen = contract van `scripts/soldier_model.gd` (`stil`, `lopen`, `rennen`, `dood1`, ...). Voorkeursvolgorde en alternatieven staan in `bibliotheek.py` (`STANDAARD`). Per clip staat de bron + licentie in de GLB (`animations[].extras`). |
| Ontbrekende animaties | (1) verwante clip in alle lokale bronnen (Engelse trefwoorden), (2) gratis CC0-sets van internet (`vrije_bronnen.json`), (3) `ontbrekend.md` met precies wat je gratis bij Mixamo kunt halen. Mixamo heeft geen publieke API: dit kan niet automatisch. Geen betaalde API; Meshy-animaties bestellen kost jouw Meshy-credits en doet de importer nooit zelf. |
| Eigen animaties | `eigen.py`: draaien (as automatisch = dunste afmeting, draaipunt-correctie), openen, wiebelen, schuiven, pulseren. Wielen/rotors worden automatisch herkend aan de naam. Lussen krijgen `-loop` in de clipnaam (Godot laat dat achtervoegsel weg en zet de lus aan, net als bij de jeep). |
| Op maat zetten | `--maat h1.8`: wikkelknoop met schaal, grond op 0. |
| Rapport en viewer | `RAPPORT.md`, `viewer.html` (echte GLB-clips met knoppen), met bpy ook plaatjesvellen per animatie. |

### Eigen animaties (`eigen.json`)

```json
[
  {"naam": "wielen_draaien", "soort": "draai", "knopen": ["Wiel*"], "as": "auto", "toeren": 1, "duur": 1.0, "lus": true},
  {"naam": "kofferbak_open", "soort": "open",  "knopen": ["Klep"], "as": "x", "hoek": -70, "duur": 0.8},
  {"naam": "antenne_wiebel", "soort": "slinger", "knopen": ["Antenne"], "as": "z", "hoek": 8, "duur": 2.0, "lus": true},
  {"naam": "luik_schuift",   "soort": "schuif", "knopen": ["Luik"], "vector": [0, 0, 1.2], "duur": 1.0},
  {"naam": "lamp_pulseert",  "soort": "pulseer", "knopen": ["Lamp"], "schaal": 1.25, "duur": 0.8, "lus": true}
]
```
Een onderdeel moet een **eigen knoop** in het model zijn (met de draaipunt in het midden, of laat de importer het midden corrigeren).
Zit een wiel vast aan één grote mesh (typisch Meshy-voertuig), dan eerst losknippen: de importstraat doet dat met `delen` in het regelbestand.

## Wat het (nog) niet doet

- Geen skelet in het model → alleen eigen animaties; mensen/dieren eerst laten riggen (Meshy: *Rigging*). Alleen **mensen**skeletten (twee armen, twee benen); dieren/viervoeters nog niet.
- Het model niet decimeren of opnieuw bakken: dat blijft de importstraat voor statische modellen. Geskinde modellen (Meshy-speler) worden niet opnieuw gebakt.
- Gameplay (rijden, deuren-collision, schade) blijft per model werk. De importer zet het model niet zelf in de scène.
- Vingers en gezicht worden niet geanimeerd. Wapenhouding/IK blijft in Godot (`SoldierModel`).
- iPhone-prestaties: **NIET GETEST** (alleen op de native app te meten). Windows-`.exe` is op Linux met PyInstaller en in CI voor Windows gebouwd; echte Windows-gebruikerstest ontbreekt tot Dennis het probeert.
- De CC0-downloads in `vrije_bronnen.json` zijn niet vanuit de ontwikkelomgeving getest (geen toegang); de eerste echte run meldt of het lukt.

## Tests

```
python3 -I tools/modelimporter/test_importer.py                     # skelet, retarget, eigen animaties, zoeken
tools/modelimporter/godot_test.sh <speler.glb> <jeep.glb>           # Godot 4.7.2: laadt de uitvoer, animaties spelen
cd tools/modelimporter/viewer && npm ci && npm run build            # viewer_app.js opnieuw bouwen (three 0.180)
python3 tools/modelimporter/maak_pakket.py                          # animatiepakket voor de .exe
```
