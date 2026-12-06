# UI primitives, game modes and local play (OpenTM2 v1.1.11 subsystem notes)

> Scope: the port's own 2D drawing and text, the battle font on PC screens, the online Options coroutine, photo mode, 3-16 player local play and split screen, per-human input, the Versus podium, team paint, and the design docs of the new modes.
> Read in full: `src/ui/{draw.c, draw.h, gamefont.c, gamefont.h, menu_fiber.c, menu_fiber.h, photo.c, text.c, ui.h}`, `src/vplus/{four.c, humans.c, podium.c, podium.h}`, `docs/{CUSTOM_BATTLE.md, CUSTOM_TOURNAMENT.md, NETWORK_MENUS.md}`, `src/profile/battle.h`. `src/vplus/team_paint.h` mapped only (about 160 KB of generated tables). Context, targeted reads only: `src/overrides.json`, `src/vplus/fixes.c`, `src/ui/options.c`, `src/vplus/port_config.c`, `src/vplus/cars.h`, `src/runtime/rebase_table.h`, `tools/art/{team_masks.py, ui_assets.py}`, `tools/disc/tim.py`. See also `08-ui-options.md`, `10-vplus-fixes-balance-ai.md`, `07-assets-disc-uibuild.md`.

## Summary

This slice is the "play the game differently" layer of OpenTM2. None of the new modes is a new game code path: every Challenge Match, Survival run and custom or Versus tournament stage runs inside the game's own challenge mode (session mode 3), and the port reshapes it by wrapping about 30 recompiled PS1 functions (`wrap:` entries in `src/overrides.json`): round end, enemy counts, AI target choice, weapon and pickup rules, energy attacks, the HUD message line, the radar and the car load. The UI primitives (`draw.c`, `text.c`, `gamefont.c`) are small, clean C on SDL3 and stb_truetype. `gamefont.c` re-implements the game's `fontPrint` exactly, so it documents the battle font format and its tint rule. `four.c` and `humans.c` show what 3-4 player split screen really costs: moved arrays for four human records, extra view-mode rows, extra frame records and order tables, copied HUD and radar records, per-player pad tables and sound instances. Photo mode and the podium share one technique: copy the whole guest machine, re-render the frozen world from a custom camera, then put the copy back, so the battle never changes. Maturity is high for what ships (dated playtests, scripted test scenarios), but the headline items (16 cars, duplicates, texture banks, Dark Tooth on any arena, per-car specials, posed podium cars, the per-human input path) need the decomp "hybrid" build and decomp docs that are not in this archive. For the TM2 PC mod the value is mostly knowledge (PS1 addresses, record offsets, constants, asset names, per-arena limits: anchors for a PS1-to-PC map), several portable techniques (outlined text, font tint, CLUT team recolour, re-render free camera, input timing for scripted tests), and a design blueprint for modes the PC game lacks. Direct code reuse is limited to small self-contained pieces.

## Files

| File | Lines | Role |
|---|---|---|
| src/ui/ui.h | 22 | Options entry points: `ui_vblank` (F1 or guide/touchpad opens the pages anywhere), `ui_shot` (page to BMP), `ui_battle_live`, `ui_survival` |
| src/ui/draw.h | 63 | `Image` (RGB888) and `TextColor` types; picture and text API |
| src/ui/draw.c | 223 | BMP/PNG load (SDL3), bilinear scale, colour-keyed sprite blend, rotated quad, fill, gradient darken, cheap blur, BMP writer |
| src/ui/text.c | 369 | Menu lettering: Flexure signed-distance atlas or Averia (stb_truetype); outline, drop shadow, gradient fill |
| src/ui/gamefont.h / .c | 15 / 136 | The game's in-battle fonts (UAFONT1.TIM) drawn at window resolution, tinted texel x colour / 128 |
| src/ui/menu_fiber.h / .c | 8 / 60 | Windows-fiber coroutine: the Options pages beside a running online match |
| src/ui/photo.c | 529 | Photo mode, photo-mode rewind camera, spectator freecam, shutter effect |
| src/vplus/four.c | 853 | Humans 3-16: load and bind, tournament opponent count, views 3-4, HUD/radar copies, players 3-4 pads and sound loops |
| src/vplus/humans.c | 464 | Every human's input word for any player count, offline and online (hybrid build only) |
| src/vplus/podium.h / .c | 35 / 521 | Versus Tournament podium scene on New York's roof (five camera shots) |
| src/vplus/team_paint.h | 118 (~160 KB) | Generated per-car body-CLUT paint masks, keep masks, merge/copy splits, recolour strengths |
| docs/CUSTOM_BATTLE.md | 608 | Design log: Challenge Match / Custom Battle, Survival, teams, 16 cars, kill cam, and "What the game's code says" |
| docs/CUSTOM_TOURNAMENT.md | 76 | Custom Tournament (local and online co-op) and the Versus setup |
| docs/NETWORK_MENUS.md | 97 | Network Play pages: browser, host, lobby, playlist vote, host migration |

## How it works

### 1. Menu drawing: draw.c, text.c, gamefont.c

- The Options pages are composed on the CPU into an RGB888 `Image` at the window's size and handed to PSY-Z with `Psyz_VideoSetDisplayRGB24` (`src/ui/draw.h:1-2`, `src/ui/options.c:10606`). While they are open the game is stopped (`src/ui/ui.h:9-13`). Layout is in the game's 640x480 coordinates.
- Primitives: `draw_image` bilinear with clamp and mirror (`src/ui/draw.c:51-80`); `draw_image_keyed`, a premultiplied blend that skips key-colour texels and never samples outside the sprite's frame (`draw.c:82-115`); `draw_rotated` for the dealt line-up cards (`draw.c:188-223`); `draw_fill` (`draw.c:117-127`); `draw_darken_x` (`draw.c:129-134`); `draw_blurred` = 16x12 box average then bilinear upscale (`draw.c:136-154`); `image_save_bmp` (`draw.c:156-186`). All per-pixel float on one thread: fine for menus, slow for full-screen per-frame work (the line-up at 2560x1440 had to cache landed cards, `docs/CUSTOM_BATTLE.md:474-477`).
- `text.c` has two glyph sources (`src/ui/text.c:1-11`): `fonts/flexure.atlas` (magic `TM2GLYF1`, 8-int header, scale and distance floats, 13-int glyph records, kerning triplets, 8-bit signed-distance pixels; `text.c:26-71`), Flexure being the game's own menu face, licensed by T26 for this port only (`assets/fonts/Flexure-NOTICE.txt`); and Averia Serif Libre (OFL) through stb_truetype as the fallback (`text.c:73-102`, `TM2PC_FONT=averia`).
- `text_draw` (`text.c:273-354`): rasterise coverage, stamp it for weight, sharpen signed-distance edges with `(t-0.5)*2.2+0.5` (`text.c:323-327`), dilate by `r = max(1, size/14)` with a separable max filter (`text.c:225-242, 279`), then per pixel: drop shadow offset `r+1` down-right at 150/255 black, black outline, coloured fill with a top-to-bottom gradient over the letter body (0.72 of ascent) (`text.c:328-352`). The game's own marks are composed from Flexure glyphs: ':' as two small square dots, i/j with a dot accent, '=' raised (`text.c:250-271`).
- `gamefont.c` follows the game's `fontPrint` (decomp `font_print.c`, PS1 `0x80113724`) and `fontMapUsefulCharacter` (`0x80113500`) (`src/ui/gamefont.c:3-9`): remap '.' to ';', '!' to '\', ',' to '^', apostrophe to '`', '*' to '{' (plus the port's '(' to '[' and ')' to ']', where the game's strings keep parentheses); codes '0'..'|' are glyphs 0..76, anything else glyph 47 (blank); a glyph's bottom sits at cursor y + its y offset; the cursor moves by width + font spacing; a space uses glyph 47's width (`gamefont.c:58-79`). The sheet is grey and tinted `texel * colour / 128` (`gamefont.c:127`). Data: `ui/gamefont.bmp/.txt` from `tools/art/ui_assets.py`: UAFONT1.TIM with CPFONT.TIM below it, drawn 4x (Scale2x then doubled), magenta = transparent; glyph tables read from the PS1 exe at `0x8016297C` (fonts 0, 1, 5), `0x80162B4C` (font 6) and `0x80162D58` (shell font 2), 6 bytes a glyph (u, v, w, h, s16 y offset) (`tools/art/ui_assets.py:264-270`). Text format: `font <id> <spacing> [v]`, then `u v w h yoff` lines (`gamefont.c:36-50`).

### 2. Options beside an online match: menu_fiber.c

Online nobody pauses, so the Options loop runs on a Windows fiber (`CreateFiberEx`, 256 KB committed, 16 MB reserved; `src/ui/menu_fiber.c:23-35`). Each game VBlank resumes it for one page frame (`mf_frame`, `src/ui/options.c:10695-10711`); inside the fiber `ui_vsync` yields instead of presenting (`options.c:65-72`). Same thread, so window, GPU and audio need no locks. Non-Windows builds return 0 and keep the pages out of the online menu (`menu_fiber.c:54-59`).

### 3. Photo mode, freecam, rewind camera: photo.c

- Re-render without stepping (`src/ui/photo.c:101-157`): take the other view-1 frame record (pair at `0x8018118C`, current slot `0x80180EE4`); if split, make view 1 full screen with viewCreate `0x80155888`; set the camera parent's matrix to identity (4096 = 1.0) and zero its offsets so the camera object's own rotation and position are world space; write pitch/yaw at camera `+0xA0/+0xA4` (4096 units a turn) and x/y/z at `+0xA8/+0xAC/+0xB0`; use H of view-mode row 1 (`+0x08/+0x0C`) as zoom; then ClearOTagR `0x80141938` (4096 entries), viewProc(0) `0x80155E80`, fxSpritesDraw `0x80110BE4`, debrisDraw `0x8014B484`, renderScene `0x80152284`, DrawSync `0x801414CC`, PutDrawEnv `0x80141AA4` (record `+0x10`), PutDispEnv `0x80141BA0` (the other record's `+0x6C`), DrawOTag `0x80141A30`.
- Guest RAM (16 MB), the 1 KB scratchpad and the GTE registers are copied before and restored after every drawn frame, so drawing never touches the battle (`photo.c:67-88, 154`); that is what keeps rewind replays exact.
- Camera (`photo.c:312-351`): sticks and D-pad move and turn, R1/L1 up and down, speed 20 or 60 a step, pitch clamped to +-900, kept within 20,000 units of the car (80,000 for the spectator freecam, `photo.c:380`) and 70..2600 above the floor found by worldGroundHeightAt `0x800EF340` (x, y, z in a buffer; returns the floor under it, a bridge deck when above it; `photo.c:46-54`). The sky dome, viewGetFollowObj(0) `0x801563A0`, is moved to the camera so long flights do not leave it (`photo.c:91-100`).
- Square saves `screenshots/photo_YYYYMMDD_hhmmss.bmp` (widescreen-aware capture) with a synthesised shutter click and a 16-frame bars-and-flash overlay (`photo.c:159-252`). Rewind (L2/R2 over the last 30 s, X to jump or play) uses the kill cam's snapshots; photo.c only moves the mark (`photo.c:433-493`). Test switches: `TM2PC_PHOTO_AT`, `_TEST`, `_STILL`, `_RAM` (RAM plus raw 1024x512 VRAM dump at the 30th frame), `_STATS`, `_TRACE`, `TM2PC_REWIND_TEST`, `TM2PC_SHUTTER_DUMP`.
- Possible gap (unverified): `render_frame` never calls streaksDraw `0x800D8230` (weapon streaks, arcs, flames), which `four.c` calls for views 3-4 (`four.c:579-581`).

### 4. Players 3-16 and split screen: four.c

- Count and cars: `four_setup_cars` keeps the human count (3-16) and humans 3+'s cars (`src/vplus/four.c:28-45`). The load wrap of sessionLoadArenaAndCars `0x8012BAFC` (`four.c:110-253`) writes the real count into settings `+4`, humans 3+'s cars into the decomp's `sessionPortHumanCars`, decides texture banks, Gun Game spare car files, arena hazard switches and balance words, and sets `portCarOptions` (bit 1 car models in port memory; bits 2-3 spread starts and raised weapon pools past 11 cars; bit 4 per-car engine voices; bit 5 texture banks; bit 6 Dark Tooth's fight anywhere; bit 8 Dark Tooth in car select; bit 10 Dark Tooth as an ordinary opponent; `four.c:234-236`). humanCarsSetCount `0x8011A268` is raised from 2 to N (`four.c:84-88`).
- Tournament size, wrap of tournamentOpponentCount `0x8012AFE8(settings, level)`: retail takes each human off the level's car count (Moscow: 5 computer cars alone, 4 in co-op); the port gives co-op and 3-4 players the one-player count, capped by arena room, the settings' opponent slots (10 in retail), 13 distinct types and the arena's VRAM types (`four.c:55-80`).
- Views (`four.c:356-445`): the game runs as a two-view horizontal split (viewSplitScreenMode `0x801809E4` = 2); four.c re-creates views with viewCreateWithCamera `0x80119CA0` using view-mode rows 9-12 (copies of row 1 at 160x120, H 114, quarter offsets) or row 2 (top half) / row 5 (left half) for player 1 of three. Views 3-4 get their own frame records (`0x80DD0000`) and order tables (`0x80DC0000`) in port RAM; the packet buffer of a frame record grows 4x (retail `0x17CF0` bytes, `four.c:369-418`). After view 2's renderScene inside rtMainLoop (return address `0x800D1318..0x800D1A08`) it draws views 3-4: ClearOTagR, viewProc(k), streaksDraw draw-only, debrisDraw, fxSpritesDraw, renderScene (`four.c:497-587`), and shows them after HUD 2 with hudDrawSplitHorizontal `0x800F9D48` (`four.c:592-618`).
- Each view's chase camera: viewCarCameraUpdate `0x80102BE8` runs with viewSplitScreenMode set to that view's shape (0 one view, 1 side by side, 2 top/bottom) (`four.c:629-649`).
- HUD (`four.c:755-806`): HUD record 1900 bytes (hudPlayerRecords `0x801828F0`), radar record `0x370` retail or `0x430` with 15 blips (hudRadars `0x801837C8`); records 3-4 are copies of record 2 after hudInitPanels `0x800FB0B0`, hudInitIcons `0x800FAA0C`, hudRadarInit `0x800FC5C4`, and radar arrows after `0x800FD00C`.
- Input (`four.c:267-328`): players 3-4 read their actions through port 0's table: padActiveBindings `0x801A4BEC` / padConfiguredBindings `0x801A4CEC` (2 x 128 bytes) built by the layout apply `0x801206F4`, swapped in around padCheckAction `0x80150CFC` with padButtonsLatched `0x80180D34` set to that player's buttons.
- Sound (`four.c:330-354`): soundStartPlayerLoop `0x800D3244` / soundStopPlayerLoop `0x800D328C` for sides 2+ go to the shared list (`0x800D32BC` / `0x800D3304`) as instance 20 + side.
- Hotkeys, carViewHotkeys `0x8011C530`: record bytes `+0xD9` rear view, `+0xDA` radar, `+0xDB` weapon list; rollback-safe handling (`four.c:651-729`).
- With the hybrid's portConfig (`port_config_on()`) the decomp C draws views, radars and HUDs and these wraps step aside (`four.c:403, 477, 570, 639, 837`).

### 5. Every human's input: humans.c (hybrid build only)

- With the decomp symbols `portHumanPad`, `portHumanSteer`, `portHumanThrottle`, `portHumanOptions`, `portHumanBindings`, `portHumanLocal` (`src/vplus/humans.c:43-58`), each game step writes every human's input word (byte-swapped padButtonsDecoded half), steering 0..4096, throttle 0..4096 with flags (`0x8000` trade, `0x4000` jump safety, `0x2000` armed) and an "easy" word (`humans.c:324-419`).
- Every machine uses the bare Standard layout table; a player's own bindings are turned into Standard buttons on their own machine (`humans.c:152-213`), which removed online desyncs from differing tables.
- Energy-code fix (`humans.c:270-321`): the game reads the D-pad once a step (50 ms) and counts a direction only after a step with no direction ("armed", carReadMoveCodes, record `+0xF0`); taps between steps were lost. humans.c watches every VBlank and sends "armed" in the input.
- Online map of human to machine slot, with `OPT_NO_CHEATS` and `OPT_RADAR_AI` (every radar shows computer cars; retail only player 1's) (`humans.c:19, 61-73`).

### 6. The modes on top of the game

- Data model (`src/profile/battle.h:27-116`): `GameType` (mode, respawn, drivers bitmask, teams, friendly fire, weapon bitmask, `ammo[7]`, `refill[7]`, infinite, roulette, energy bitmask, health, turbo, pickup respawn, specials and recharge, `ai_targets`, hazards, destructibles, fall-off, spawn shield, Juggernaut, Gun Game, Hunted, King of the Hill, sudden death, team lives, mines) and `MatchSetup` (arena 0..11, up to 15 opponents, difficulty 0..2, lives, kills, time limit, points, teams). Up to 24 user types in `[game_type1..24]`, the match in `[battle]` (`docs/CUSTOM_BATTLE.md:375`). `CustomTour` (6-8 stages: arena, enemies, bosses, roster, lives) and `BattlePlaylist` (16 entries) at `battle.h:156-201`.
- Flow: Challenge Match pages, lobby, then the game's car select; the game's level select `0x8012FD30` and opponent select `0x80131EEC` are wrapped to jump to the globe `0x801334E8` (`src/ui/options.c:16970-16998`). The game's challenge mode plays rounds until Quit; the port ends the match itself and counts kills for every car (`CUSTOM_BATTLE.md:166-168`). Custom tournament stages are Challenge Matches too, because the game's tournament ties the arena to the level number and hangs Minion, Dark Tooth, next-level text, the Easy stop and the ending on it (`docs/CUSTOM_TOURNAMENT.md:35-38`).
- Line-up: the game's card deal `0x8012A910` (9 cards, layouts at `0x80164618`) is replaced by `ui_CardScreen` past 9 cars and in Challenge Matches (up to 16 cards, 4x4) (`options.c:19664-19700`, `CUSTOM_BATTLE.md:425-429`).
- Rule hooks (all `wrap:` in `src/overrides.json`):

| PS1 address | Function | What the modes do with it | Source |
|---|---|---|---|
| 0x8011E214 | roundIsWon | hold the game's win while the port decides (2+ players, boss waves) | overrides.json:127, fixes.c:8146-8151 |
| 0x8011C248 / 0x8011E16C | aiCarsRemaining / "Enemies: N" | teams count other teams only; add respawns, Survival waves, bosses | overrides.json:50-51, fixes.c:3349-3375 |
| 0x8011BBD4 | aiCarDamageUpdate(i) | computer-car lives and respawn timing | overrides.json:49, fixes.c:3331-3347 |
| 0x8011C8E4 | humanCarNearest(pos, exclude) | teams: nearest player of another team | overrides.json:101, fixes.c:2001-2037 |
| 0x80103CA0 | aiWeaponFireDecide | Gun Game: computer cars fire their level's weapon | overrides.json:43, CUSTOM_BATTLE.md:596-598 |
| 0x800F7D54 | aiFollowRouteTarget | King of the Hill: the hill as route aim point | overrides.json:63, CUSTOM_BATTLE.md:233-240 |
| 0x8010388C / 0x800FDCAC | weaponTick / weaponBlockInit | infinite, refill, roulette, spawn weapons | overrides.json:42, 44 |
| 0x8010AE04 / 0x8010AED0 | pickupReset / pickupRespawnTick | pickup kinds, period, health and turbo off | overrides.json:38-39 |
| 0x801046FC | weaponFireEnergyAttack | energy attacks on/off | overrides.json:41 |
| 0x800DECA8 | carReadMoveCodes | code input, trade code | overrides.json:58 |
| 0x800FBBC4 / 0x800FC928 | hudMessagePost / hudRadarPlotCar | status lines; team, Juggernaut, hill colours | overrides.json:61, 76 |
| 0x80121A2C | bitmapParseContainer | team paint as each car's textures load | overrides.json:60, fixes.c:7082-7088 |
| 0x8012E908 / 0x8012F5F8 / 0x801307EC / 0x8012BE5C | 1P menu / 2P menu / car select / session runner | new menu items, live car select, results | overrides.json:96-98, 114 |

  Respawns use humanCarPlaceAtStart `0x800FD6C4` and aiPlaceOnRouteNode `0x800F6518` (`CUSTOM_BATTLE.md:102-103`). Kill credit: the game writes a car's killer byte only when an attacker destroys it and never clears it, so the port clears it at each death and credits the last hitter within 6 s (`CUSTOM_BATTLE.md:183-195`).

### 7. Podium and team paint

- `podium.c`: after the last Versus stage a New York round loads and ends at once; each frame is re-rendered as photo mode does, from one of five eased shots ending at 12, 19, 26, 31 and 36 s, at (7191, 3100) on the east roof (floor about 7400) facing south; the top three are posed by the decomp's `portCarPose` (request 108) on blocks 170 x 190 with heights 110/80/55, scaled up for wide cars (Dark Tooth about 1.7x); all other cars hidden through object `+8` (`src/vplus/podium.c:1-15, 26-55, 130-191, 387-437, 452-521`). Per-type lift and forward fixes, the cast raised 3 units so shadows stop z-fighting, and during this render GTE translation smoothing and "near-ties to the later polygon" ordering (`podium.c:213-268, 495-512`).
- `team_paint.h`: per car in car-number order (Hammerhead .. Dark Tooth) a 256-bit mask of the body CLUT entries (image 0 of `TMS\<code>.TMS`) that take the team colour, e.g. Hammerhead 153 entries, Spectre 20, Minion 172; Twister's accent stripes with their own per-team hues; 1-bit keep masks (128x128, Minion 256x128) and merge/copy splits for parts that share paint colours but keep them; Dark Tooth (`TMS\BB.TMS`) per-image tables for images 0, 2, 4, 18, 19, 20, 27, 28; strengths `team_smin` and `team_vgain` (`src/vplus/team_paint.h:7-23, 25-41, 45-81, 99-117`). `team_recolor` turns a 15-bit colour into HSV, sets the team hue (red 0, blue 225, green 120, yellow 55), floors saturation (red 0.68, yellow 0.72), applies gain (yellow x1.3), keeps the STP bit and never outputs 0x0000, the transparent colour (`src/vplus/fixes.c:7090-7128`). The recoloured CLUT overwrites the car's own body CLUT (slot n*20+0 of vramTexSlots `0x80181034`) because vramUploadClut's "first free pixel" search overwrote other cars' textures (`fixes.c:7153-7160`, `CUSTOM_BATTLE.md:311-315`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Options overlay | CPU-composed pages at window resolution, game paused | ui.h:9-13, draw.h:1-2 | shipped |
| Menu lettering | Flexure/Averia, outline, shadow, gradient | text.c:273-354 | shipped |
| Battle font on PC screens | fontPrint rules, tint /128 | gamefont.c:86-136 | shipped |
| Online Options coroutine | pages beside a live match | menu_fiber.c | shipped (Windows only) |
| Photo mode + rewind | free camera over a frozen battle, 30 s timeline, BMP and shutter | photo.c:406-529 | shipped |
| Spectator freecam | photo camera while the battle runs | photo.c:353-384 | shipped |
| 3-4 player split screen | quarter/half views, HUDs, radars, pads, sound | four.c:356-853 | shipped |
| Up to 16 humans | human records 3-16 (online) | four.c:1-8, cars.h:12 | shipped (hybrid) |
| Per-human input path | Standard-table translation, analog steer/throttle, armed codes | humans.c | shipped (hybrid) |
| Challenge Match game types | 6 modes, built-in and 24 user types | battle.h:10-73, CUSTOM_BATTLE.md:14-25 | shipped |
| LCS, Deathmatch, Juggernaut, Gun Game, Hunted, King of the Hill | the six rule sets | CUSTOM_BATTLE.md:33-39, 170-266 | shipped (moving hill: unknown) |
| Teams 2-4 | friendly fire, team paint, team AI | CUSTOM_BATTLE.md:299-321, 483-488 | shipped |
| Kill streaks, kill feed, scoreboard, results | Unreal Tournament-style streaks | CUSTOM_BATTLE.md:143-168, 351-369 | shipped |
| Lobby | local and online, teams, cars | CUSTOM_BATTLE.md:270-295 | shipped (draft) |
| Survival | 10 rounds, Dark Tooth final boss on any arena | CUSTOM_BATTLE.md:330-335, 379-404 | shipped |
| Custom Tournament | 6-8 stages, bosses, roster, lives | CUSTOM_TOURNAMENT.md:7-54 | shipped |
| Versus Tournament + podium | online stages, boss rounds, podium | CUSTOM_TOURNAMENT.md:18-29, podium.c | shipped |
| Network menus | browser, host, lobby, playlist vote, host migration | NETWORK_MENUS.md:3-80 | shipped (master server to come) |
| 16 cars, duplicates, texture banks | more cars and types per arena | CUSTOM_BATTLE.md:504-585 | shipped (hybrid only) |
| Hazard / destructible switches | per game type | CUSTOM_BATTLE.md:69-75 | shipped (hybrid) |

## Game knowledge harvested

PS1 retail addresses (SCUS-94306) unless noted. They are Rosetta anchors; the PC exe will differ.

**Data and records**

- Session settings `0x8016475C`: `+0` mode (2 co-op tournament, 3 challenge, 4 two-player Deathmatch; 0-1 not documented here), `+4` humans, `+5` opponents, `+8/+9` players 1-2 cars, `+24` level (`four.c:21, 64-68, 117, 141`; `podium.c:90`; `fixes.c:3366`). Opponent i's car: settingsGetOpponentCar `0x8013783C` (`four.c:171`).
- humanCars `0x80187B10`, records of `0x814` (retail holds 2); offsets `+0x90` type, `+0x14C` stats, `+0x1F0` HP, `+0x6DC+0x20` start position, `+0x6FC` x/y/z, `+0x710` heading 0..4095, `+0xD9/+0xDA/+0xDB` hotkeys, `+0xF0` move-code armed (`rebase_table.h:16, 47`; `cars.h:23`; `four.c:660-716`; `photo.c:415-417`; `podium.c:81-83`; `humans.c:276`).
- aiCars `0x80188B5C`, 9 records of `0x854`: `+0x30` type, `+0x6C` destroyed, `+0x4FC` stats, `+0x5A0` HP, `+0x73C` position (`cars.h:24, 38`; `four.c:838-851`; `fixes.c:3335-3338`). aiCarObjects `0x80188B38`, humanCarObjects `0x80180FEC`; object `+8` visible, `+0xA8..+0xB0` position (`podium.c:218-221, 378-384`).
- Car stats block: `+0x42` ride height, `+0x46` roof, `+0x48` wheel track, `+0x4E` front axle, `+0x50` rear axle (`podium.c:206-212, 414-417`).
- humanCarTotal `0x80181014`, aiCarTotal `0x8018101C`, gameMode `0x80180FC4` (2 = co-op) (`humans.c:22`, `four.c:839`).
- Views: view-mode table `0x8017EC44`, `0x60` a row (`+0x08/+0x0C` H, `+0x18/+0x1C` w/h, `+0x20/+0x24` x/y; row 1 full, 2 top half, 5 left half); frame records (`+0` order table, `+4` packet start, `+8` cursor, `+0xC` end, `+0x10` DRAWENV, `+0x6C` DISPENV) in pairs of `0x80` at `0x8018118C` (view 1), `0x8018128C` (view 2), `0x8018138C/0x8018140C` (mirror); viewCameraObjects `0x80181110`, viewCameraObjectTable `0x80181024` (`four.c:369-397, 440-442`; `photo.c:38-40, 105-133`; `rebase_table.h:23-27`).
- HUD: hudPlayerRecords `0x801828F0` (1900 bytes each), hudRadars `0x801837C8` (`0x370` = `0x70` + 12 blips x `0x40`), hudRadarVisible `0x80180A6C`, hudWeaponListVisible `0x80180A70`, hudMessageTextSprites `0x80181E34` (`four.c:657, 760-761`; `CUSTOM_BATTLE.md:500-501`).
- Pickups: one timer (pickupRespawnTick `0x8010AED0`), a random spot back every 200 frames (health only half the time); pickupAmmoTable `0x8018429C` (2 each, remote bombs 1, 24-slot bay); kinds 417 full health, 418 a third, 430 turbo +100 (`CUSTOM_BATTLE.md:93-96`). vramTexSlots `0x80181034`, 20-byte slots, x `+12`, y `+16` (`fixes.c:7153-7155`).

**Behaviours and constants**

- Limits: 11 cars (2 human + 9 computer records), 9 opponent cards; start points LA 10, Moscow 10, Paris 11, Amazonia 11, New York 10, Antarctica 15, Holland 15, Hong Kong 14; car models packed after the arena's DMD in a 737,300-byte load area with no bounds check (25-39 KB a car; arenas 298-473 KB) (`CUSTOM_BATTLE.md:82-92`). VRAM car types per arena: Moscow and Holland 14, LA, Amazonia and New York 12, Antarctica 10, Hong Kong 9, Paris 8 (`CUSTOM_BATTLE.md:418-421`); Dark Tooth has 31 images and takes the room of about 7 cars (`CUSTOM_BATTLE.md:122-123, 394-397`).
- Timing: 20 game steps a second in retail one-player (3 VBlanks), co-op 15 (`port_config.c:54-56`); the D-pad is read once a step with the "armed" rule (`humans.c:270-277`); death delay 420 VBlanks (7 s) (`CUSTOM_BATTLE.md:444-446`). Angles 4096 a turn.
- Radar: a car within 400 height units of the radar's owner is plotted every frame, else on 1 frame in 5 (`rand() % 5`), a faint dot; player 2 on radar 1, player 1 on radar 2, computer cars on radar 1 and on radar 2 only in co-op (`four.c:808-834, 847`). Blips are LINE_F2 packets whose code the game sets once, so a TILE written there sticks (`CUSTOM_BATTLE.md:220-222`).
- Energy attacks: kinds 100-106 = freeze, mines, napalm, shield, jump, invisibility, Minion's volley, which any car can fire with its code (`CUSTOM_BATTLE.md:97-98`).
- Cameras: views 1-4 and 7 chase (7 follows a computer car), 5-6 fixed track cameras, 8 none, so a port can drive it (`CUSTOM_BATTLE.md:128-132`). One rand stream and a fixed timestep make the game deterministic for its inputs (`CUSTOM_BATTLE.md:136-141`).
- streaksDraw `0x800D8230` (weapon streaks, arcs, flames) also runs weaponDropsUpdate `0x80109D58` and weaponFlameUpdate `0x8010A7A0`, once per view: twice a frame in split screen (`four.c:485-488`).
- The doc states that the game's weaponTick refills a computer car's ammo to 1 every tick (`CUSTOM_BATTLE.md:597-598`); the port's wrapper does not, so this is retail behaviour (medium confidence).
- Retail tournament: level number = arena; Minion after Amazonia, Dark Tooth last (`CUSTOM_TOURNAMENT.md:31, 36-38`). Engine sounds: Minion `0x41`, Sweet Tooth `0x3C` (`four.c:118-121`); 24 voices (`CUSTOM_BATTLE.md:575`).
- Gun Game special damage on one car: Thumper 47, Mr. Grimm 40, Roadkill 40, Minion 37, Shadow 25, Outlaw 2 20, Warthog 18, Sweet Tooth 15, Axel 15, Spectre 12 (`battle.h:92-93`).
- Car identities: type = index << 4: `0x10` Sweet Tooth, `0x20` Hammerhead, `0x30` Outlaw 2, `0x40` Warthog, `0x50` Mr. Grimm, `0x60` Grasshopper, `0x70` Thumper, `0x80` Spectre, `0x90` Roadkill, `0xA0` Twister, `0xB0` Axel, `0xC0` Mr. Slam, `0xD0` Shadow, `0xE0` Minion, `0xF0` Dark Tooth (`podium.c:285-289`). Car numbers 0-14 run Hammerhead .. Dark Tooth; car-select order is Roadkill, Twister, Axel, Mr. Slam, Shadow, Hammerhead, Outlaw 2, Warthog, Mr. Grimm, Grasshopper, Thumper, Spectre, Sweet Tooth, Minion, Dark Tooth (`podium.c:290-296`). Disc codes HH, OT, WH, MG, PV, TH, SP, RK, IR, AX, FL, HS, ST, MN and BB for Dark Tooth (`tools/art/team_masks.py:34-36`, `team_paint.h:100`). Masks `BATTLE_SPECIAL_AS 0x6BBA` and `BATTLE_SPECIAL_FILES 0x2B22` are bit (type >> 4) (`battle.h:86-90`).
- Pad table: padButtonHeld numbers 1-14 = Select, Start, L1, L2, Up, Down, Left, Right, R1, R2, Triangle, Cross, Square, Circle; car actions `0x16` steer right, `0x17` steer left, `0x18` accelerate, `0x19` brake/reverse, `0x1A` forward, `0x1B` reverse (`humans.c:158-170, 214-250`).
- Assets: `SCREEN\SHOWOPS<level>.TIM` line-up backgrounds (PC: 640x480), `SCREEN\<car>PLATE.TIM` cards 128x64, a card every 11 frames with sound 3 (`CUSTOM_BATTLE.md:99-101`); HUD weapon icons are DMD object 1260 in each level's TMS (`CUSTOM_BATTLE.md:104`); `CARSEL.TMS` image 0 is Minion's car-select texture (256x128) (`team_paint.h:113`). OpenTM2's tools also read PC files: `SHELLDB1\CARSEL.TPC` portraits 64x128, `LEVELSEL.TPC` 512x256, `SHELLDB3\SC-<code>.PCX` (`ui_assets.py:18-46`); a `.TPC` is a TIM pack whose 15-bit colours are RGB (red and blue swapped), flag bit 4 unknown (`tools/disc/tim.py:1-13`).
- Arena hazards: Antarctica's ice, lava (Amazonia, LA section 14), fire patches (LA, Moscow bridges), Hong Kong trains; destructibles: LA bridge and timed target, Moscow's four bridges and dish, Eiffel Tower (with an AI route patch), New York's event, Holland's barns (`CUSTOM_BATTLE.md:69-75`).

## Quality, maturity and risks

- Code is readable, commented in plain prose with dated reasons, and full of test switches (`TM2PC_*`) and deterministic scenarios; shipped features have playtest notes.
- Two builds: the plain recompiled build and the hybrid (decomp C plus portConfig). `four.c` carries two paths (`port_config_on()`), and hybrid-only features silently degrade without decomp symbols (`port_sym`): podium cars stay where the round left them (`podium.c:389-394`), humans.c does nothing (`humans.c:57-59`).
- The decomp docs cited everywhere (SURVIVAL.md, SIXTEEN_CARS.md, TEAM_COLORS.md, FOUR_PLAYERS.md, HUMANS16_PLAN.md, CAR_GROUPS.md, CAR_STATS.md, TEXTURE_BANKS.md, ARENA_SWITCHES.md, AI_LIVES.md, COOP_LIVES.md) are not in the archive: the TM2-Decomp submodule is empty.
- The docs are design logs that mix plan and shipped: Survival was planned at 15 rounds (`CUSTOM_BATTLE.md:113-115`) but ships with 10 (`CUSTOM_BATTLE.md:381-402`); Hunted is still `MODE_ODDBALL` (`battle.h:10`); `battle.h:120` says only Last Car Standing and Deathmatch have teams, while `CUSTOM_BATTLE.md:220, 243-244` adds King of the Hill and Hunted.
- Licensing: OpenTM2's code is MIT; `flexure.atlas` is not (T26 licence, this port and its derivatives only, non-commercial; `assets/fonts/Flexure-NOTICE.txt`), so the TM2 PC mod must not reuse it; Averia is OFL. `team_paint.h` holds indices derived from game textures.
- Per-pixel CPU compositing is slow at high resolutions; `menu_fiber.c` is Windows-only; hard-coded port RAM scratch addresses (`0x80DF6800`, `0x80DF6A00`, `0x80DD1200`) tie code to the port's memory map.

## Relevance to the TM2 PC mod

- **N1 TEXT bundle** (technique to port, knowledge): `text.c`'s outline (dilate by max(1, size/14)) plus offset drop shadow plus fill is a direct recipe for a letter edge on dark HUD text; `gamefont.c` shows how to draw the battle font on results and shell screens with the game's own glyph tables (6-byte records). OpenTM2 also prints the HUD minus 3 pixels up because the font's dash sits low (`CUSTOM_BATTLE.md:466`).
- **D2 menu text colour** (knowledge): the PS1 font path tints by texture modulation, `texel * colour / 128` with 128 neutral (`gamefont.c:9, 127`). A PC 2D path that ignores vertex colour loses exactly this; fix by a modulate in the blit or pre-tinted glyph surfaces per colour.
- **N5 radar colours** (knowledge): plot function `hudRadarPlotCar(type, delta position, angle, radar)` `0x800FC928`, record `0x70 + 0x40` per blip, the 400-unit / 1-in-5 rule, LINE_F2 blips with a once-set code, and the per-player visibility byte. Use them to find the PC radar code and its dot colour source.
- **N13 / F2 difficulty and N15** (knowledge): difficulty 0..2 plus "CPU logic" (Classic, Everyone equal, Only target humans; `battle.h:25`), Survival "always Hard, only target humans" (`CUSTOM_BATTLE.md:109-111`), retail per-level tournament counts (level's cars minus humans: Moscow 5 alone, 4 co-op), and computer cars apparently never running out of ammo.
- **N14 bot driver** (knowledge, technique): step = 50 ms (co-op 67 ms); energy codes need each direction held across a step and a step with no direction between them; this also applies to the scripted PowerShell game tests that send keys. Determinism makes replays reproducible. For kills/min, remember the never-cleared killer byte (track per death or use a 6-second last-hit rule).
- **N16 / F9 / D7 / D8 vehicles** (knowledge): stats-block offsets (ride height, roof, wheel track, axles) give wheel placement and car size; the Juggernaut multipliers (health %, weapon %, ram %) model per-car scaling; specials are car-bound and OpenTM2 needed decomp work to let any car fire another's (and five specials were refused).
- **N17 / N18 levels** (knowledge, technique): start-point counts, hazard lists, the model-area and VRAM budgets per arena, and the photo-mode free camera plus a worldGroundHeightAt grid probe (`podium.c:100-114` prints an ASCII height map) as a level-survey method.
- **D9 / F6 / D10 imported cars** (knowledge): new car slots were a decomp-scale job for OpenTM2 (car groups, texture banks, per-car specials and sounds), so replacing stock cars stays the cheap path; disc codes, car-select and plate assets, and the TPC colour order help D10. Whether the PS1 737,300-byte load area matches the PC mod's enlarged model data block is a hypothesis worth testing.
- **D11 car flicker** (knowledge): OpenTM2's PS1 ordering rule, "near-ties inside an order-table slot go to the later polygon" (`podium.c:507-512`), and its 3-unit shadow lift (`podium.c:266-268`) are hints for an exact-sort fix.
- **N7-N10 fire** (knowledge): per-view draw order and function anchors: streaksDraw (streaks, arcs, flames), fxSpritesDraw, debrisDraw, renderScene; the split-screen double update quirk. **N6**: the HSV-on-CLUT recolour is reusable for lamp or fire palettes.
- **N12 / F1 online** (design reference): host migration (the machine there longest becomes host; "HOST DROPPED", then "NEW HOST: NAME"), lobby, ready, vote-kick and password rules (`NETWORK_MENUS.md:3-22, 49-58`); `TM2PC_NET_LOCAL=1` runs two instances on one PC. OpenTM2's UDP rollback netcode does not port to DirectPlay.
- **Modes the PC mod lacks** (adopt OpenTM2 or port a subset): Challenge Match variants, Survival, custom tournaments, photo mode, team colours, scoreboard and streaks, 3-4 player split screen. A minimal x86 Deathmatch needs the PC equivalents of the session block, roundIsWon, the enemy counters, car-destroyed and the killer byte, humanCarPlaceAtStart / aiPlaceOnRouteNode and hudMessagePost (L). Team play adds humanCarNearest, a friendly-fire check and CLUT recolour (L). Survival adds AI parking and respawn (L-XL); split screen is XL.

## Open questions

1. Does the PC exe keep the PS1 split-screen code (viewSplitScreenMode, view rows 2 and 5, hudDrawSplitHorizontal / Vertical)?
2. Is the PC mod's enlarged model data block the PS1 737,300-byte car-model load area?
3. Do the PC car textures (`*.TPC`) keep the PS1 body CLUT order, so `team_paint.h` masks apply unchanged?
4. Is the PC game step also 50 ms with the same "armed" energy-code rule for keyboard input?
5. Where are the PC `fontPrint` and its glyph tables?
6. What are session modes 0 and 1, and what exactly is the tournament's "Easy stop"?
7. Does photo mode really omit weapon streaks (no streaksDraw call)?
8. Retail split orientation: `four.c:357-358` hints that some arenas split side by side; which?
9. Strategy: adopt or contribute to OpenTM2 for new modes, keeping the PC mod for PC-only features?

## Task checklist for a future session

- [ ] Get the TM2-Decomp repository (empty submodule here) and read SURVIVAL.md, SIXTEEN_CARS.md, TEAM_COLORS.md, FOUR_PLAYERS.md, CAR_STATS.md, AI_LIVES.md and ARENA_SWITCHES.md; add their facts to this file.
- [ ] Build a PS1-to-PC table for the hook list in section 6, using distinctive constants: 200-frame pickup timer, kinds 417/418/430, 420-VBlank death delay, 1900-byte HUD record, `0x370` radar record, record strides `0x814`/`0x854` if kept, 11-frame card deal.
- [ ] Find the PC session-settings block (mode, humans, opponents, cars, level) by diffing memory while choosing a Challenge match, arena and opponents.
- [ ] Find the PC killer byte and car-destroyed routine; make N14 kill metrics reset per death; compare with the 6-second last-hit rule.
- [ ] In the PowerShell test kit, send energy codes with each direction held 100 ms and a 100 ms gap; measure the success rate against shorter taps.
- [ ] N5: locate the PC radar plot routine and record; confirm the 400-unit and 1-in-5 rules; prototype per-type dot colours.
- [ ] N1 / D2: locate the PC battle-font draw path; test a texel x colour / 128 modulate; prototype an outline-plus-shadow pass for dark HUD text.
- [ ] Team colours offline: decode one PC car `.TPC` CLUT and compare with the PS1 `TMS\<code>.TMS` image 0; if the order matches, apply the masks and `team_recolor` to make team-coloured files with no exe change.
- [ ] Deathmatch spike: find the PC humanCarPlaceAtStart, aiPlaceOnRouteNode and roundIsWon equivalents; test a forced respawn from the test harness.
- [ ] Photo-mode spike: find the PC camera object (position, rotation) and render call; test re-rendering with the world step frozen.
- [ ] N15 / N18: sample floor heights per arena on a grid (OpenTM2's worldGroundHeightAt or the PC equivalent); tabulate start points and the hill spots in `src/vplus/hill_spots.c`.
- [ ] Ask the user whether to adopt OpenTM2 for new modes, contribute PC findings upstream, or port a small subset.
