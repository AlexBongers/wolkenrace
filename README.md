# Wolkenrace

Een vrolijke, snelle 3D-wolkenrace voor **Samsung Galaxy Tab A9+** (en andere Android-tablets) én desktop — gebouwd met **Godot 4.7.2** en **100% zelf gemodelleerde Blender 5.3 assets**.

Twee feeën racen hoog boven een wolkenzee van wolk naar wolk, scheren door snelheidsringen, verzamelen gouden sterren en strijden om de 3D-trofee op het wolkenpodium:
- **Sterrenvleugels** (koningsblauw & goud, filigraan sterrenvleugels met sterrenstaf en sterrenstof-trail)
- **Regenboogvleugels** (bloemenkroon & pastel-regenboogjurk, 6-kleurige regenboogvleugels met regenboogstaf en regenbooglint-trail)

## Impressie (live Android 15 1920×1200 + podium)

| Startscherm | Zonne-Wolkenbaan |
| :---: | :---: |
| ![Startscherm](blender/previews/game_01_start.png) | ![Zonne-Wolkenbaan](blender/previews/game_02_sunny_race.png) |

| Sterrenhemel-Express | Trofeepodium |
| :---: | :---: |
| ![Sterrenhemel-Express](blender/previews/game_03_starry_race.png) | ![Trofeepodium](blender/previews/game_04_podium_trophy.png) |

## Kenmerken
- **100% Blender 5.3 assets (lean & mean)**: alle 20 3D-modellen zijn in Blender gebouwd met gebundelde texture-atlassen voor minimale draw calls — inclusief beide gedetailleerde feeën, spring- en turbowolken, gevleugelde gouden en regenboogringen, verzamelbare sterren, het zwevende *Wolkenkasteel*, heteluchtballonnen, luchtregebogen, maansikkel, opwaartse windwerveling, 3D-sterrenparticles en het 1e/2e-trofeepodium.
- **1 speler vs. 1 AI-fee**: kies op het startscherm je favoriete fee; de AI vliegt automatisch met de andere fee met kindvriendelijke rubber-banding zodat elke race spannend maar winbaar blijft.
- **Diepere, soepele race-gameplay**:
  - **Van wolk naar wolk & wolk-ketting**: wolken veren echt in bij landing; opeenvolgende wolken bouwen een ritmebonus op en gouden **Turbo-Wolken** lanceren je extra ver naar voren.
  - **Snelheidsringen & combo's**: gouden en 6-kleurige regenboogringen geven turboboost met oplopende melodische klanken, dynamische camera-FOV, schermrand-speedlines en windruis.
  - **Gouden sterren & slipstream**: verzamel zwevende sterren langs de route (tot 10 sterren verhogen je topsnelheid en vullen je boostmeter) en profiteer van slipstream-zuiging vlak achter je rivaal.
  - **Zachte begeleiding**: zachte 3D-wolkschaduw onder je fee voor makkelijker landen, plus een opwaartse windwerveling als je te laag zakt.
- **3 unieke wolkenbanen**:
  1. *Zonne-Wolkenbaan* — heldere daglucht, heteluchtballonnen en regenboogboog (*Gouden Zonnetrofee*)
  2. *Regenboog-Avond* — warme zonsondergang met dubbele luchtregebogen (*Regenboogbeker*)
  3. *Sterrenhemel-Express* — diepblauwe sterrennacht met maansikkel, 3D-sterrenhemel en gloeiend Wolkenkasteel (*Sterrenkroon-trofee*)
- **3 snelheidsstanden & 2 stuurstanden**: *Rustig*, *Normaal* en *Turbo*, plus een 1-tik schakelaar tussen **Vrij 3D** sturen en **Simpel** sturen (automatische hoogtehulp voor jongere kinderen).
- **Feestelijk 3D-trofeepodium**: beide feeën staan op het 1e/2e-wolkenpodium rond de draaiende gouden vleugeltrofee (of zilveren wolkenmedaille bij 2e plek) in een regen van 3D-sterrenconfetti; behaalde trofeeën worden lokaal opgeslagen.
- **Geverifieerde prestaties (doel >= 30 FPS)**:
  - **Virtuele Android 15 tablet (1920×1200, OpenGL ES 3.1, AVD `wolkenrace_tab_a9`)**: **57–60 FPS** (gemiddeld 59,7 FPS tijdens racen, 135–178 draw calls, 64k–109k triangles).
  - **Desktop-benchmark over alle 3 banen (`--benchmark`)**: **108–129 FPS** op OpenGL Compatibility (P95: 99–120 FPS) en **205 FPS** op Vulkan Mobile (P95: 180 FPS), zonder memory leaks bij afsluiten.
  - **100% offline & kindvriendelijk**: geen advertenties, geen internettoegang, zwevende multi-touch duimstick, grote Boost-knop én gamepad/toetsenbord-ondersteuning.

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

### Spelen & benchmarken op desktop
```bash
godot --path godot
godot --path godot -- --benchmark --show-fps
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
