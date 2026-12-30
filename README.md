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
  - **Pluche wolkenshader (`cloud_stylized.gdshader`)**: baan-specifieke wolkenkleuren met tegenlicht-randgloed en atmosferische dieptemist, volledig vertex-belicht en zónder `discard` (100% hardware Early-Z/LRZ actief op Adreno 619), gecombineerd met CPU-camera-clearance zodat wolken nooit het zicht blokkeren.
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
- **Geverifieerde prestaties & Samsung Galaxy Tab A9+ optimalisaties (Snapdragon 695 / Adreno 619, 1920×1200)**:
  - **Mobiel profiel (`--rendering-method gl_compatibility -- --benchmark --mobile-sim`, uncapped)**: **230,8 FPS gemiddeld (4,33 ms/frame)**, **P95: 210,0 FPS**, **P99: 187,0 FPS**, **117 draw calls**, **~42k triangles** (ruim 50% minder driehoeken en ~40% minder piek-draw-calls t.o.v. v1.2.0), met slechts **3,1 MB** voor alle 20 3D-modellen + textures samen.
  - **Desktop Vulkan Forward+ (`--benchmark`)**: **60,0 FPS (vsync)**, **P95/P99: 60,0 FPS**, 134 draw calls, ~59k triangles, nul fouten/warnings.
  - **Specifiek voor Galaxy Tab A9+**: strakke 60 FPS frame-pacing (geen 90 Hz judder of thermal throttling), adaptieve 3D-resolutieschaal (`0.60–0.76`, terwijl 2D-HUD scherp op 1920×1200 blijft), schaduwpass op mobiel uitgeschakeld (vervangen door de zachte radiale wolkschaduw), zero-`discard` vertex-lit wolken voor Adreno Early-Z/LRZ, GPU-shader pre-warm op het startscherm tegen mid-race haperingen, en zero-allocation ring-buffer trails & getypeerde datastructuren.
  - **100% offline & kindvriendelijk**: geen advertenties, geen internettoegang, zwevende multi-touch duimstick met richtingspijltjes, grote Boost-knop met live radiale oplaadring, volledige geluid-dempen-knop, auto-pauze bij app-wissel én gamepad/toetsenbord-ondersteuning.

## Android APK installeren op Samsung tablets

Download `Wolkenrace.apk` rechtstreeks vanaf Cloudflare:
- **Downloadpagina**: <https://wolkenrace.exl999.workers.dev>
- **Directe APK-link**: <https://wolkenrace.exl999.workers.dev/Wolkenrace.apk>

(Ook beschikbaar via de [GitHub Releases-pagina](../../releases); bevat zowel `arm64-v8a` als `armeabi-v7a`, Android 7.0+ / API 24–36):
1. Open <https://wolkenrace.exl999.workers.dev> op de Samsung Galaxy Tab A9+ en tik op **Download Wolkenrace.apk**.
2. Open **Mijn bestanden** -> **Downloads** en tik op `Wolkenrace-v1.2.0.apk`.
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
godot --path godot --rendering-method gl_compatibility -- --benchmark --mobile-sim --show-fps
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
