# Wolkenrace

Een vrolijke, snelle 3D-wolkenrace voor op **Samsung Galaxy Tab A9+** tablets (native Android APK) én desktop — gemaakt met **Godot 4.7.2** en **Blender 5.3**.

Twee feeën racen hoog boven een zee van wolken van wolk naar wolk, scheren door snelheidsringen en strijden om de gouden trofee:
- **Sterrenvleugels** (koningsblauw & goud, glinsterende sterrenvleugels met sterrenstof-trail)
- **Regenboogvleugels** (pastel-regenboog, 6-kleurige regenboogvleugels met regenbooglint-trail)

## Impressie

| Startscherm | Zonne-Wolkenbaan |
| :---: | :---: |
| ![Startscherm](blender/previews/game_01_start.png) | ![Zonne-Wolkenbaan](blender/previews/game_02_sunny_race.png) |

| Sterrenhemel-Express | Trofeepodium |
| :---: | :---: |
| ![Sterrenhemel-Express](blender/previews/game_03_starry_race.png) | ![Trofeepodium](blender/previews/game_04_podium_trophy.png) |

## Kenmerken
- **1 speler vs. 1 AI-fee**: kies op het startscherm je favoriete fee; de AI vliegt automatisch met de andere fee en gebruikt eerlijke, kindvriendelijke rubber-banding zodat elke race spannend maar winbaar blijft.
- **Van wolk naar wolk**: pluizige springwolken veren echt in bij aanraking met een vrolijke *cloud bounce*; gouden **Turbo-Wolken** lanceren je extra ver naar voren. Een zachte schaduw recht onder je fee helpt bij het landen, en een opwaartse luchtstroom vangt je vriendelijk op als je te laag zakt.
- **Door ringen & speed feeling**: gouden ringen en 6-kleurige regenboogringen bouwen combo's op met stijgende toonhoogte, dynamische camera-FOV, schermrand-speedlines, windruis en glinsterende 3D-vleugeltrails.
- **3 unieke wolkenbanen**:
  1. *Zonne-Wolkenbaan* — helderblauwe lucht, witte wolken, gouden ringen (*Gouden Zonnetrofee*)
  2. *Regenboog-Avond* — warme zonsondergang met grote regenboogboog (*Regenboogbeker*)
  3. *Sterrenhemel-Express* — diepblauwe sterrennacht met gloeiende ringen (*Sterrenkroon-trofee*)
- **3 snelheidsstanden & 2 stuurstanden**: *Rustig*, *Normaal* en *Turbo*, plus een 1-tik schakelaar tussen **Vrij 3D** sturen en **Simpel** sturen (automatische hoogtehulp voor jongere kinderen).
- **Feestelijk 3D-trofeepodium**: bij de finish draait de winnende 3D gouden vleugeltrofee (of zilveren wolkenmedaille bij 2e plek) in een regen van confetti en worden behaalde trofeeën opgeslagen op de tablet.
- **100% offline, tekstarm en 60 FPS**: getuned voor de Samsung Galaxy Tab A9+ (Snapdragon 695 / Adreno 619, Mobile Vulkan renderer) met zwevende multi-touch duimstick, grote Boost-knop én Bluetooth-controller/toetsenbord-ondersteuning.

## Android APK installeren op Samsung tablets

Download `Wolkenrace.apk` van de [Releases-pagina](../../releases) (of bouw hem lokaal met het commando hieronder):
1. Zet `Wolkenrace.apk` op de Samsung tablet (via directe download uit Releases, Quick Share of USB in `Downloads`).
2. Open **Mijn bestanden** -> **Downloads** en tik op `Wolkenrace.apk`.
3. Sta eenmalig *Installeren van onbekende apps* toe en tik op **Installeren**.

## Zelf bouwen

### Vereisten
- Godot 4.7.2 (inclusief Android export templates)
- Android SDK 35 + OpenJDK 17 (voor APK-export)
- Optioneel voor hergenereren van assets: Blender 5.3.0, Python 3 en `ffmpeg`

### Spelen op desktop
```bash
godot --path godot
```
Besturing op desktop: `WASD` of pijltjestoetsen om te sturen, `Spatie`/`Shift` voor Vleugelslag-boost, `Esc` voor pauze (of een aangesloten gamepad).

### APK opnieuw bouwen (headless CLI)
```bash
cd godot
godot --headless --export-debug "Android (Samsung Tablet)" ../dist/Wolkenrace.apk
```

### 3D-modellen en audio opnieuw genereren
```bash
blender --background --python blender/build_fairies.py
blender --background --python blender/build_world_assets.py
python3 tools/generate_audio.py
```
