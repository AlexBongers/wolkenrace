# Wolkenrace

Een vrolijke, snelle 3D-wolkenrace voor **Samsung Galaxy Tab A9+** (en andere Android-tablets) én desktop — gebouwd met **Godot 4.7.2** en **100% zelf gemodelleerde Blender 5.3 assets**.

Twee feeën racen hoog boven een wolkenzee van wolk naar wolk, scheren door snelheidsringen, verzamelen magnetische gouden sterren en strijden om de koninklijke 3D-trofee op het wolkenpodium:
- **Sterrenvleugels** (koningsblauw & goud, sterrendiadeem, filigraan sterrenvleugels, sterrenstaf en gloeiende sterrenstof-trail)
- **Regenboogvleugels** (bloemenkroon & pastel-regenboogjurk, 6-kleurige regenboogvleugels, regenboogstaf en zijdezachte regenbooglint-trail)

## Impressie (live Godot 4.7.2 — v1.2.0)

| Startscherm | Zonne-Wolkenbaan |
| :---: | :---: |
| ![Startscherm](blender/previews/game_01_start.png) | ![Zonne-Wolkenbaan](blender/previews/game_02_sunny_race.png) |

| Regenboog-Avond | Sterrenhemel-Express |
| :---: | :---: |
| ![Regenboog-Avond](blender/previews/game_05_sunset_race.png) | ![Sterrenhemel-Express](blender/previews/game_03_starry_race.png) |

| Trofeepodium |
| :---: |
| ![Trofeepodium](blender/previews/game_04_podium_trophy.png) |

## Kenmerken
- **100% Blender 5.3 assets (lean & mean)**: alle 20 3D-modellen zijn in Blender gebouwd met gebundelde texture-atlassen voor minimale draw calls — inclusief beide expressieve feeën, spring- en turbowolken, gevleugelde gouden en 6-kleurige regenboogringen, verzamelbare sterren, het zwevende *Wolkenkasteel* met warme gloeiende ramen en vlaggetjes, druppelvormige heteluchtballonnen, luchtregebogen, maansikkel op een wolkje, opwaartse windwerveling, 3D-sterrenparticles en de gedraaide gouden vleugeltrofee op het 1e/2e-podium.
- **Eigen storybook-shaders**:
  - **Storybook-luchtshader (`sky_storybook.gdshader`)**: zonnige cirrus-wolken, gouden zonsondergang-gloed én een golvend noorderlicht (Aurora Borealis) met fonkelende sterrenhemel op *Sterrenhemel-Express*.
  - **Pluche wolkenshader (`cloud_stylized.gdshader`)**: baan-specifieke wolkenkleuren met tegenlicht-randgloed, atmosferische dieptemist én vloeiende camera-proximity fade zodat wolken nooit het zicht blokkeren.
  - **Zijdezachte flight-trails & ringportalen (`ribbon_trail.gdshader`, `ring_portal.gdshader`, `shadow_blob.gdshader`)**: gloeiende sterrenstof- en regenbooglinten, ringportalen die vloeiend wegdoven bij de camera, en zachte radiale wolkenschaduwen onder de feeën.
- **1 speler vs. 1 AI-fee**: tik direct op je favoriete fee op het startscherm (of gebruik de knoppen); de AI vliegt automatisch met de andere fee met vloeiende, framerate-onafhankelijke besturing en kindvriendelijke rubber-banding.
- **Diepere, soepele race-gameplay**:
  - **Super Start (Raketstart)**: druk precies bij **GO!** op Boost voor een vliegende gouden start.
  - **Van wolk naar wolk & wolk-ketting**: wolken veren echt in bij landing; opeenvolgende wolken bouwen een ritmebonus op en gouden **Turbo-Wolken** lanceren je extra ver naar voren.
  - **Snelheidsringen & combo's**: gouden en 6-kleurige regenboogringen geven turboboost met oplopende melodische klanken, dynamische camera-FOV, schermrand-speedlines en windruis.
  - **Magnetische gouden sterren, slipstream & inhaal-celebration**: verzamel zwevende sterren langs de route (tot 10 sterren verhogen je topsnelheid en vullen je boostmeter), profiteer van slipstream-zuiging vlak achter je rivaal en hoor een feestelijk signaal wanneer je de 1e plek verovert.
  - **Zachte begeleiding**: zachte radiale wolkschaduw onder je fee voor makkelijker landen, plus een opwaartse windwerveling als je te laag zakt.
- **3 unieke wolkenbanen met elk een eigen soundtrack**:
  1. *Zonne-Wolkenbaan* — heldere daglucht, heteluchtballonnen en regenboogboog (*Gouden Zonnetrofee*, `race_sunny.mp3`)
  2. *Regenboog-Avond* — warme zonsondergang met dubbele luchtregebogen en extra regenboogringen (*Regenboogbeker*, eigen `race_sunset.mp3`)
  3. *Sterrenhemel-Express* — diepblauwe sterrennacht met noorderlicht, maansikkel, extra turbowolken en gloeiend Wolkenkasteel (*Sterrenkroon-trofee*, `race_starry.mp3`)
- **3 snelheidsstanden & 2 stuurstanden**: *★ Rustig*, *★★ Normaal* en *★★★ Turbo*, plus een 1-tik schakelaar tussen **Vrij 3D** sturen en **Simpel** sturen (automatische hoogtehulp voor jongere kinderen).
- **Feestelijk 3D-trofeepodium & persoonlijke records**: beide feeën staan op het 1e/2e-wolkenpodium rond de draaiende gouden vleugeltrofee (of zilveren wolkenmedaille bij 2e plek) in een regen van 3D-sterrenconfetti; behaalde trofeeën én beste tijden per baan worden lokaal opgeslagen met een *NIEUW RECORD!*-badge.
- **Geverifieerde prestaties (doel >= 30 FPS)**:
  - **Desktop- & mobiele renderer-benchmark over alle 3 banen (`--benchmark`)**: **60,0 FPS gemiddeld (P95: 60,0 FPS)** op zowel **OpenGL Compatibility** (159 draw calls, ~78k primitives) als **Vulkan Forward+** (141 draw calls, ~73k primitives), met nul fouten en nul warnings.
  - **100% offline & kindvriendelijk**: geen advertenties, geen internettoegang, zwevende multi-touch duimstick met richtingspijltjes, grote Boost-knop met live radiale oplaadring, volledige geluid-dempen-knop, auto-pauze bij app-wissel én gamepad/toetsenbord-ondersteuning.

## Android APK installeren op Samsung tablets

Download `Wolkenrace.apk` van de [Releases-pagina](../../releases) (bevat zowel `arm64-v8a` als `armeabi-v7a`, Android 7.0+ / API 24–35):
1. Zet `Wolkenrace.apk` op de Samsung tablet (via directe download uit Releases, Quick Share of USB in `Downloads`).
2. Open **Mijn bestanden** -> **Downloads** en tik op `Wolkenrace.apk`.
3. Sta eenmalig *Installeren van onbekende apps* toe en tik op **Installeren**.

## Zelf bouwen & testen

### Vereisten
- Godot 4.7.2 (inclusief Android export templates)
- Android SDK 35 + OpenJDK 17 (voor APK-export)
- Optioneel voor hergenereren van assets: Blender 5.3.0, Python 3 en `ffmpeg`

### Spelen, screenshots & benchmarken op desktop
```bash
godot --path godot
godot --path godot -- --benchmark --show-fps
godot --path godot --rendering-method gl_compatibility -- --benchmark --show-fps
godot --path godot -- --screenshot-test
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
