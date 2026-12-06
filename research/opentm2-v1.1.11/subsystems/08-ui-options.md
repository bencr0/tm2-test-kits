# Options pages, shell screens and in-battle menus (OpenTM2 v1.1.11 subsystem notes)

> Scope: OpenTM2's whole front end. Files covered: `src/ui/options.c` (read in large part; the unread parts are listed under Files), `docs/OPTIONS.md` and `docs/MENUS_PLAN.md` (both read in full). Context lines come from `src/ui/menu_fiber.{c,h}`, `src/settings.{c,h}`, `src/overrides.json`, `src/runtime/hle.c`, `src/controls/bindings.c`, `src/mods/mods.c`, `src/vplus/{vplus.c,replay.c,fixes.c}`, `src/profile/profile.c`, `src/net/game_tm2.c` and `docs/HYBRID.md`. Addresses are PS1 (USA) RAM addresses.

## Summary

Nearly all of OpenTM2's menus live in one 20,144-line C file (the pre-game setup and update windows are in `src/runtime/setup.c` and `update_ui.c`). It replaces the game's Options screen and, through `wrap:` entries in `overrides.json`, wraps 24 shell functions: title, 1 and 2 Player menus, car, level and opponent select, pause, session runner, message screens and main loop. Without live input (tests, tapes) the game's own screens run.

The pages are data-driven. `build(page)` fills an array of `Row` structs that carry get and set callbacks. `run()` is a 60 Hz loop that composes the page on the CPU at window resolution and shows it through PSY-Z's 24-bit display, with the game stopped. When the pages close, only the INI sections that changed are rewritten.

In battle, the scoreboard, banners, online menu, votes and quit prompt are drawn as overlays, mostly opaque rectangles; the win banner's words go straight on the game with a dark edge around the letters. The scoreboard and the online menu are redrawn only when a hash of their data changes, the scoreboard at most 4 times a second; the others only when what they show changes.

Online nothing pauses. Start opens a menu over the running match, and the Options pages run in a Windows fiber that gets one frame per game VBlank.

The file also holds much PS1 knowledge: the session block at `0x8016475C` and its setters, the password format, pause fonts and colours, sound ids, and arena and car tables.

For the TM2 PC mod it is a source of design ideas and knowledge, not of code: everything depends on the recompiled runtime, SDL and PSY-Z. The docs have drifted from the code in at least eight places.

## Files

| File | Lines | Role |
|---|---|---|
| `src/ui/options.c` | 20,144 | Pages, title, sign-in, battle setup, network pages, car select overlay, pause and online menus, scoreboard, results, quit prompt, test hooks |
| `docs/OPTIONS.md` | 305 | Each page and its INI section, the game's options block, volumes, sounds, bindings, profiles, pictures, testing |
| `docs/MENUS_PLAN.md` | 162 | Menu redesign: flow, 2-player sign-in, car select, to-do list, tournament saves, order of work |
| `src/ui/menu_fiber.c`, `.h` (context) | 60, 8 | Fiber coroutine for Options beside an online match |
| `src/settings.c`, `.h` (context) | 562, 116 | INI sections, keys, defaults |
| `src/overrides.json` (context) | 158 | The 24 `wrap:ui_*` entries (lines 33-119) |

**Coverage of `options.c`:**

- **Read:** 1-2680, 4021-4440, 5015-6330, 8920-11064, 12860-13200, 13327-13530, 13870-13960, 14915-15300, 15636-16060, 17199-17800 and 19663-19935.
- **Skimmed (comments or function heads only):** 11064-11830 (sign-in), 15925-17199 (message screens, tournament menus, `ui_shot`, level and opponent select), 17974-18740 and 20085-20144.
- **Not read:** 2680-4020 (browser), 4440-5015 (votes, playlists), 6330-8920 (drawing helpers), 11830-12860 (custom and versus runs), 13200-13327 (`net_play`), 13530-13870, 13960-14915 and 15300-15636 (car select), 18740-19663 (results drawing), 19935-20085 (mod endings).

## How it works

### 1. Hooks into the game loop

**`ui_vblank`** (`src/ui/options.c:10753-10792`) runs from the runtime's VBlank (`src/runtime/hle.c:220`). It does the following, in order:

1. Returns at once if the quit prompt is open.
2. If the fiber is open, runs `mf_frame` and the scoreboard, and returns.
3. Releases the held page picture once its time is up.
4. Runs `scoreboard_frame` and the car select hooks.
5. Handles F1. Online during a battle it calls `mf_open`. Otherwise it calls `run(PAGE_MAIN)` synchronously, so the game stops.

**`ui_frame_start`** (`:246`, called at `src/runtime/hle.c:312`) keeps the last page on screen until the game has drawn 2 frames, or for at most 600 VBlanks (`:206-256`).

**`ui_vsync`** (`:65-70`) presents the page, polls the network and checks for Escape's quit prompt. Inside the fiber it yields to the game instead.

**Wrappers** (`src/overrides.json:33-119`). Each `ui_X(CPU *c)` either calls `F_<addr>_orig(c)` or sets `c->r[2]` to the next screen. The title, for example, picks among the 1 Player menu `8012E908`, Options `80133C08` and the attract demo `8012DE3C` (`:10810-10813`).

**The fiber** (`src/ui/menu_fiber.c:23-53`) uses `CreateFiberEx` with 256 KB committed and 16 MB reserved for its stack (`:33`). Other systems get stubs that return 0 (`:54-60`). `mf_open` and `mf_frame` (`src/ui/options.c:10683-10708`) force the pages closed when the round ends.

### 2. Page and row model

**Pages.** There are 63 pages in `PageId` (`:391-400`); titles and parents are at `:401-419`. Three pseudo-pages are defined at `:421`:

- `PAGE_NONE` (-1): plays the "denied" sound;
- `PAGE_MOVIES` (-2);
- `PAGE_ACTION` (-3).

**Rows.** A `Row` (`:422-465`) holds:

- kind, `label[48]` and desc;
- a page or arg;
- get and set callbacks;
- values (NULL means a level bar);
- flags (`locked`, `dim`, `small`, `info`, `hidden`, `unranked` and more);
- `act`, one of about 70 actions (`:467-475`).

`add()` (`:1274-1298`) caps a page at `ROWS_MAX` = 128 (`:498`). A page that overflows ends with "MORE THAN FIT: TURN SOME OFF".

**Builders.** `build()` (`:5081-6129`) has one `case` per page. Battle setup is in `build_battle()` (`:2098-2470`) and Custom Tournament in `:2472-2608`. Back goes to `came_from`, or else `page_parent`.

**Save bits.** `changed` (`:530-532`) marks the sections to save: GAMEPLAY 1, VIDEO 2, AUDIO 4, CONTROLS 8, VPLUS 16, MUSIC 32, BATTLE 64.

### 3. Drawing

**Layout.** Pages are laid out on the game's 640x480 screen. A `View` {s, ox, oy} scales that to the window height and centres it (`:6236-6260`). Constants (`:90-117`): title at y 34, list at y 104-378, items 28 px tall and 36 apart, legend at (60,421) sized 520x27, descriptions of 2 lines at most.

**Colours** (`:114-117`): white labels, orange values and a copper highlight bar.

**Wide windows.** The sides are glass extended, a blurred copy, or black (`:6259-6311`). The canvas is capped at the pixel count of 2560x1440 (about 3.7 million pixels, the display's aspect kept) and scaled up by the display (`:9605-9616`).

**Assets.** `load_art` (`:6161-6230`) loads BMP pictures from `ui/` (one PNG), the game's font sheets (`gfont_load`) and a TTF face.

**Composing.** `compose()` (`:8920-9302`) caches each page's background. Eight special pages draw themselves (naming, portraits, save cards, movies, password, browser, lobby, votes). Rows can show binding columns (PlayStation symbols or Xbox letters), level bars and UNRANKED tags, with a portrait, the description and a state-dependent legend.

The finished page is shown with `Psyz_VideoSetDisplayRGB24` (`docs/OPTIONS.md:284-289`).

### 4. Input, sounds and music

**Input.** `run()` (`:9653-10642`) paces itself with SDL timers (`:10612-10616`). A held button repeats after 18 frames, then every 5. The PS1 pad bits are at `:84-87`.

**Rebinding.** X starts a capture; any button or key then sets the binding, and Triangle clears it. There are three columns: CONTROLLER, ALT and KEYBOARD (`:527-528`). The argument is player*16 + action (`:1159-1201`).

**Menu sounds** are written straight to the SPU registers, on the highest silent voice (`:150-200`); with the 48-voice extension, voices 44-47 are reserved for them. As {volume, pitch, start, ADSR}: cursor {0x1932, 0x050A, 0x1A70, 0x80FF/0x4E00}, select {0x274E, 0x050A, 0x1264, 0x80FF/0x5FC0}; "denied" is the cursor at pitch 0x0380 (`:323-378`).

The closing boom uses the game's own driver (`:360`): soundPlay `800D3334`(0x1D, 0, 0, 99), then soundUpdate `800D34C0` and soundFlush `800D34E8`.

**Menu music** is sound 27 on two voices. Only one copy plays, and it restarts after 30 silent VBlanks (`:10847-10945`). The title song is driven through the music object at `80180BCC` (`:10821-10826`).

### 5. Settings persistence

**The file.** Settings go to one `tm2pc.ini`, with sections [game], [network], [update], [profile], [gameplay], [video], [audio], [controls], [vanilla_plus], [music], [mods] and [replays] (`src/settings.c:427-439`). Each writer puts comment lines above its keys (`src/settings.c:216-239`; `src/vplus/replay.c:68-73`).

**On closing** (`:10617-10641`), each changed section is written. Some sections do more:

- **Controls** also saves both players' profiles and applies the new buttons from the next step.
- **Video** calls `video_settings_changed`.
- **Battle setup** is saved in the profile.

Replays rows save at once (`:694-699`).

**The game's own options.** `apply_game_settings` (`:138-148`) writes difficulty (+36), map (+37) and the keypads (+38/+39) into the game's block. It runs when the title starts and on every change.

### 6. Shell flow

**Title** (`:13327-13456`). The profile screen comes first. Then the title offers LOCAL PLAY, NETWORK PLAY and OPTIONS (`:10934`); Network Play runs the port's `net_play`. The attract demo waits for the title song to end, or 3600 VBlanks without music. The game's own wait is 2020 VBlanks (`:10800-10814`).

**Local Play** (`:5492-5563`; the older plan in `docs/MENUS_PLAN.md:8-24` differs). The path is Players, then 1 Player (Tournament, Challenge Match, Survival), then Tournament (New, Load, Password, Custom).

In the 2-player sign-in, each half of the screen reads its own controller. Start on a second pad joins, and Square opens Controls (`:11028-11037`).

**Hand-off** (`:12860-13050`). The settings go into the block at `0x8016475C` through the game's setters: humans `80137930`; mode `80137948` (1 tournament, 2 co-op, 3 challenge, 4 two-player versus); level `80137814`; lives `80137820` (3, 6 or 1); opponents `80137918`; car `801378A4`; difficulty `801377E4`; Dark Tooth flag `801377FC`. It then returns car select `801307EC`, level select `8012FD30` or next level `801334C0`. Options opened from the title returns History `8013629C`, the credits `80136A3C` or the title (`:13463-13486`).

### 7. In battle

**Pause** (`:15800-15883`, wraps `80129528`). It stops the music and freezes the game. `compose_pause` (`:15660-15700`) draws BATTLE PAUSED over the frame, darkened by half, in the game's own fonts and colours. The items are RESUME, OPTIONS, PHOTO MODE and QUIT (`:15649`).

The tournament password comes from `801292A4`, which writes it at `80191074`. It is shown from level 2, except with cars 12 and 13. Paused time is added to `vblank_offset`, so the game's clock (VBlanks minus that offset) leaves it out (`:15880`).

**Online menu** (`:17679-17800`). The items are RESUME, OPTIONS, PLAYERS, TEXT CHAT and QUIT (`:17697`).

- The player's car is held still while the menu is open (`ui_net_menu_holds`, `:17749`).
- QUIT asks "QUIT THE MATCH?" with NO selected first; a computer driver then takes the car.
- Select answers kick votes and back-to-lobby votes.
- A lost link posts "Connection lost" (`:17744-17747`).

**Overlays** use `Psyz_VideoSetOverlay` with opaque rectangles, plus some blended pieces.

- `dark_edge` (`:17636-17667`) paints unlit pixels next to lit ones in (14,14,16), because pure black is see-through in blended pieces. Only the win banner's words use it (`:18508-18525`).
- `scoreboard_frame` (`:18543-18733`) shows the first item that applies: the win banner, the online menu, the Versus board, spectating, or the scoreboard. It hashes the data with FNV-1a and redraws at most every 250 ms (`:18673-18700`).
- Others:
  - "FINAL KILL" with letterbox bars of h/9 (`:17549-17570`);
  - the photo legend with a 30 s rewind timeline (`:17572-17630`);
  - QUIT OPENTM2?, which Escape opens over anything while the game runs on. NO is selected first and other input is cut (`:18335-18454`; polled at `src/runtime/gpu_psyz.c:140`).

**Results** (`:17199-17548`). Cars are sorted by place, then lives, points, kills and damage. Each has a 128x64 plate, with columns KILLS, DEATHS, DAMAGE and then LIVES, POINTS or LEVEL. More than 8 cars gives two columns.

### 8. Tests and tooling

Environment variables: `TM2PC_UI_SCRIPT` presses buttons, each held 3 VBlanks with 9 between, from VBlank 600 (`:9303-9385`); `TM2PC_P2_SCRIPT` does the same for player 2 (`:11356`); `TM2PC_NET_TEST_MENU_SEQ` drives network tests; `TM2PC_TEST_OPPONENTS` fixes the opponents (`:16997`); `TM2PC_TEST_STORY_MENU` opens the online menu after story screen N (`:16159`); `TM2PC_DESC_CHECK` checks that descriptions fit (`:9617-9651`); `TM2PC_SEED` fixes the seed (`:10644-10660`).

`ui_shot` (`:16701`, `--ui-shot`) renders any page to a BMP (`docs/OPTIONS.md:291-305`).

## Features and behaviour

| Feature | What | Where | Maturity |
|---|---|---|---|
| Options pages | 63 data-driven pages, legend, descriptions | `src/ui/options.c:391-475, 5081-6129` | shipped |
| Section-wise saving | Only changed INI sections rewritten | `:10617-10641` | shipped |
| Title screen | Profile first, three items | `:10934, 13327-13456` | shipped |
| Local Play, sign-in | Players, split sign-in, profiles | `:11028-11440, 12860-13050` | shipped |
| Challenge Match setup | Game types, modes, rules, hazards, teams | `:1451-2470` | shipped |
| Custom Tournament | 6 or 8 stages, bosses, Versus | `:2472-2608` | shipped |
| Survival | Ten rounds, Minion or Dark Tooth last | `:1600-1614, 5545` | shipped |
| Network pages | Browser, filters, host, lobby | `:4021-4438, 5296-5465` | shipped (mostly unread) |
| Pause menu | RESUME, OPTIONS, PHOTO MODE, QUIT | `:15636-15883` | shipped |
| Online in-match menu | Over the running game, votes, chat | `:17679-17800` | shipped |
| Options beside a match | Fiber, a frame per VBlank | `src/ui/menu_fiber.c` | shipped (Windows only) |
| Overlays | Scoreboard (hash-throttled), banners | `:17549-17678, 18543-18733` | shipped |
| Quit prompt | Game runs on, NO first | `:18335-18454` | shipped |
| Results, line-up | Plates, columns, tilted cards | `:17199-17548, 19663-19810` | shipped |
| Replays page | Record, keep, watch, rename, delete | `:685-700, 5180-5238` | partial (Beta) |
| Mods page | Random toggles, three kinds | `:5239-5295` | shipped |
| Stats page | Per-profile counters | `:1359-1429` | shipped |
| Password entry | Six symbols, the game's check | `:1431-1449` | shipped (passwords on only) |
| Menu sounds, music | Direct SPU voices, one loop | `:150-200, 10847-10945` | shipped |
| Duplicate cars, Network Versus | Shown locked as coming soon | `:6095-6121, 5454` | plan-only |
| UI scripts, page dumps | Env-driven, BMP output | `:9303-9385, 16701` | shipped |

### Options catalogue

Defaults come from `src/settings.c:68, 290` and `src/controls/bindings.c:100-140`. A "?" means the default was not checked.

| Page (INI) | Options: values (default) `key` |
|---|---|
| Options (main) | Update row (from the title, when an update is out); Profile; Gameplay; Video; Audio; Controls; Server slots (online host); Vanilla Plus; Movies; Replays; Stats; Online Settings; Game discs (PS1 + PC or PS1 ONLY); Mods; Quit Game. During a battle only Video, Audio and Controls appear (`:5096-5144`) |
| Gameplay [gameplay] | Difficulty: Easy, Medium, Hard (Medium) `difficulty`, locked outside the title's Options; World map (on) `world_map` (`:5629-5635`) |
| Video [video] | Window: window, borderless, fullscreen (borderless) `window`; Display Mode: desktop or a mode `display_mode`; Resolution: auto, 1X-8X (auto) `resolution`; Frame rate: original, 60, uncapped (60) `frame_rate`; Widescreen (on) `widescreen`; Menu sides: extension, blur, black (extension) `menu_sides`; Split screen: top-bottom, side by side (side by side) `split`; Textures: sharpest, PlayStation (sharpest) `textures`; Dithering: auto, on, off (auto) `dithering`; Wobble: PS1, smooth, none (none) `wobble`; Hidden surfaces: PS1, depth (depth) `hidden_surfaces`; Draw distance: original, far, farthest (farthest; locked online) `draw_distance`; Renderer: Direct3D 12, Vulkan (D3D12) `renderer`; Customize HUD (`:5636-5681`) |
| Customize HUD [video] `hud_*`, per profile | Profile; Preview 1-4 players; Style: TM2 icon, TM2 list, TM:Black, TM:2012; Layout: adaptive, classic; Size 50-150%; Turbo; Speedometer; Lives; Rear-view mirror: off, on, small; Mirror height; Radar & health raised; Radar; Energy bar; Turbo shown as; Target; Messages; Message text; Enemy markers; Marker health; Marker names: players, all cars, off; Lock-on reticle; Team scores. Defaults ? (`:5826-5882`) |
| Audio [audio] | Music, Sound effects, Videos 0-100% (100) `music` `effects` `videos`; Menu sounds (on) `menu_sounds`; Even out song volumes (on) `level_songs`; Custom music; Talk (push to talk) `voice_mode`; Microphone `microphone`; Mic gate 1-10 (6) `mic_gate`; Voice volume 0-200% (100) `voice_volume`; Mic auto level (on); Mic test (`:5883-5908`) |
| Custom music [music] | Per arena and menu: Default, Random, In order, Folder random, Folder in order, Song, Off; When a song ends; Include the arena's original song (`:834-905, 5909-5938`) |
| Controls [controls], profile | Controllers; Player; Profile; Controller type: auto, PlayStation, Xbox (auto); Menu hints; Analog steering (on); Analog throttle (on); Disable backwards steering (on); Jump on L1 + R1 (off); Jump-Weapon Switch Safety: off, 50-250 ms (50); Easy Energy Attacks (off); Vibration 0-100% (100); Light bar: player/team colour, health, off; Layout: Standard, Run 'N Gun, Control Freak, Deadly Force, Custom (Standard) `keypad1`; 12 actions × 3 columns `p1_accelerate`, `p1_accelerate_key`...; 9 energy attacks (the row order lists 9 of the 10, so Freeze shows twice and Weapons for health gets no row: `:6017`); Start, Select, Scoreboard, Text chat, Push to talk; Previous/Next song `next_song`; Quit (`:5939-6071`; `docs/OPTIONS.md:37`) |
| Controllers [controls] | Player 1-4 controller; connected list with lit dots; Recheck (`:6072-6094`) |
| Vanilla Plus [vanilla_plus] | Mode: Original, Vanilla Plus, Custom `preset`; then 51 changes by category, on/off (52 defined, the camera-walls one retired: `src/vplus/vplus.c:170`). Exceptions: car select multi (3 values), final kill cam (off, 1-3 shots), duplicate cars (locked) (`:6095-6121`) |
| Mods [mods] | Mod Cars in Random (on) `random_characters`; Mod Skins in Random `random_skins`; Skins, Vehicles, Arenas lists (`:5239-5295`; `src/mods/mods.c:580-591`) |
| Online Settings [network] | Player ID; Show my username; High Ping Assist: off, auto `high_ping_assist`; Discord status `discord`; Discord join `discord_join`; Master servers; Mod download limit 10 MB to no limit (50) `mod_download_limit`; Friend requests (`:5329-5371`) |
| Replays [replays] | Always record `record`; Replays kept 10-200 `keep`; per replay: Watch, Start from, Rename, Delete (`:5180-5238`) |
| Stats, Profiles, Movies | Counters; New, Portrait, Rename, Delete (hold X for 3.5 s); Intro, 14 endings, Credits, Mods (`:5514, 5567-5628`) |
| Challenge Match (profile) | Game type; Arena; Opponents (Number, Difficulty, CPU logic: classic, all equal, humans only); Drivers (Minion, Dark Tooth in random); Arena hazards (Hazards, Destructibles, Falling off map); Teams (Friendly fire); Lives, Kills, Points or Time limit; Create lobby. Edit: Mode, Spawn shield, Team lives, Sudden death, Respawn time, Weapons and pickups, Energy attacks, Rename, Description, Save, Delete (`:2098-2470`) |
| Mode sub-pages | King of the Hill: Hill moves, Hills. Hunted: Targets, Targets can attack, With teams. Gun Game: Order, Infinite ammo, Ammo per weapon. Juggernaut: Toughness, Full Health on Switch, Weapon and Ram damage, Infinite ammo, Invisibility, Force Juggernaut car (`:5757-5825`) |
| Custom Tournament (profile) | Stages 6 or 8; per stage Arena, Enemies, Bosses; Player and CPU Drivers; Difficulty; Player lives; Computer car lives; Versus: Lives, Sudden death, Winner's ending (`:2472-2608`) |
| Host Server | Game; Single Match or Playlist; Name; Public or Private plus Password; Voice chat; Kill cam; Laggy players; Ranked; Slots; Teams; Scramble teams (`:4021-4096`) |

## Game knowledge harvested

**Session block** `0x8016475C`:

- +36 difficulty 0-2, +37 map, +38/+39 keypads 0-3 (`:128-148`; `docs/OPTIONS.md:41-46`).
- Byte 0 appears to be the mode, with 3 for Challenge (`:16993`).
- The setters are in section 6.

**Shell screens.** Title `8012DF84`, 1 Player `8012E908`, 2 Player `8012F5F8`, Options `80133C08`, attract `8012DE3C`, History `8013629C`, credits `80136A3C`, car select `801307EC` (ending at opponent select `80131EEC`), level select `8012FD30`, session runner `8012BE5C`, pause `80129528`, message lines `8012B5FC`, scroll text `80136BB0`, main loop `800D1318`, pad wait `801290CC`, screen wait `801291CC` (`src/overrides.json:33-119`; attract, History and credits, which are not wrapped: `:10813, 132, 13486`). The game goes to the attract demo after 2020 idle VBlanks (`:10806-10807`).

**Passwords** (`:1431-1449`). Six base-5 symbols:

- level = ((code>>1)&7)+1;
- car = ((code>>4)&15)-4, valid 0-11;
- bit 9 is the Dark Tooth flag, valid on level 8 only;
- bits 10-13 are a check, (car+1)*(level-1)%13;
- bits 0 and 8 and anything above bit 13 must be zero.

**Pause menu** (`:15660-15700`). Fonts come from `font_init` `801142B0`: title font 6 at y 60 in (115,84,35); items font 0 at y 140 + 20i in (93,30,23); the chosen item font 1 in (115,61,27); the password font 5 in (255,161,0). All text is centred on x 159 of 320x240.

**Sounds.**

- 0x1D is the menu boom.
- 27 is the submenu loop: sample `EF4C` on two voices.
- 28 and 29 are the pause cursor and confirm.
- The cursor sample is `1A70` and the explosion `1264` (`:323-378, 15710-15798`; `docs/OPTIONS.md:62-65`).

**Music.** Through the music object `80180BCC`, slot 2 with argument 11 starts the title song and slot 3 stops it. Volume words: `80180E0C` CD, `80180E18` effects, `80180E24`/`80180E28` maximum and minimum (`:10815-10826`).

**Movies** (`:9411-9478`). The table at `801648C4` has 12 bytes per car: name pointer, frames, wide. The intro is `\MOVIES\INTRO.STR;1`, 0x4E5 frames. The movie player is `8012B898`.

**Levels** (`:494-496, 1531-1541`). 1 Los Angeles, 2 Moscow, 3 Paris, 4 Amazonia, 5 New York, 6 Antarctica, 7 Holland, 8 Hong Kong, 9 unused, 10 Suicide Swamp, 11 Cyburbia, 12 Roof Tops; OpenTM2 uses 13 for mod arenas.

**Car room.**

- The game has 2 + 9 car records.
- Car textures limit the total per arena, humans included: Paris 8, Hong Kong 9, Antarctica 10 (`:1541-1543`). The UI says computer cars go "up to 9; Paris 7, Hong Kong 8" (`:2214`).
- With Dark Tooth (31 images), `boss_room` by level is {0,3,10,0,6,3,6,9,3,0,0,0,0} (`:1600-1612`).

**Car order** (the game's car numbers 0-14, 14 being Dark Tooth: `src/profile/profile.c:35-38, 58`; the same list at `:2478-2480`): Hammerhead, Outlaw 2, Warthog, Mr. Grimm, Grasshopper, Thumper, Spectre, Roadkill, Twister, Axel, Mr. Slam, Shadow, Sweet Tooth, Minion, Dark Tooth. This fits the password range (0-11) and the pause menu skipping cars 12 and 13. Car select's columns start at Roadkill (7) (`:6789`).

**Other rules:**

- A random pickup returns every 200 frames (`:1561`).
- The level select board turns 22.5° per frame for 16 frames (`:1585-1589`).
- On Easy the tournament ends after level 4, and a password for level 5 or later plays at Medium (`docs/OPTIONS.md:47-48`).
- Endings are earned on Medium and Hard (`:5630`).
- With Map at 0, the globe is skipped (`sub_801334E8`).

**Bindings** (`docs/OPTIONS.md:86-96`). Layouts become bindings in `sub_801206F4`, from the 43-row table `D_80162F64`. Action codes: steer right 0x16, steer left 0x17, accelerate 0x18, brake 0x19, turbo 0x1D, machine gun 0x1E, fire 0x1F, next weapon 0x20, previous weapon 0x21.

**Car data** (`docs/MENUS_PLAN.md:118-119`): turning speed at +76, steering at +94/+108, slide speed at +86.

**Scene-graph layout** (`team_walk`, `:15236-15266`), as node type: count offset / children offset. Type 0 (mesh): +0x10 / +0x0C (primitives); 1: +0x14 / +0x18; 3: +0x0B / +0x20; 4: +0x12 / +0x14; 5: +0x26 / +0x28; 9: +6 / +0x10.

**Flags.** `0x801809E4` == 1 means a vertical split (`:18616`); `80181014` holds the human count (`:19920`).

## Quality, maturity and risks

- **One 20k-line monolith.** File-wide static state and about 70 actions. It works, but it is hard to extract.
- **Docs drift, at least 8 items:**
  1. The header (`:1-17`) still calls Mods "not made yet".
  2. `docs/OPTIONS.md:28` misses Mod Skins in Random (of the Mods page it names only Mod Cars in Random and "each mod's switch by kind").
  3. OPTIONS.md:37 shows two binding columns; the code has three.
  4. Jump safety is 150 ms in the docs and 250 ms in the code (`:1000`).
  5. The docs miss the Uncapped frame rate and PHOTO MODE.
  6. `docs/MENUS_PLAN.md:153-162` says Load and Custom are not made.
  7. The SOON rows (`docs/OPTIONS.md:39`) are now only Duplicate cars.
  8. `docs/MENUS_PLAN.md:120` says `carsel_stats` where `src/vplus/vplus.c:76` says `carinfo_stats`.
- **Draw distance.** `src/settings.h:52` says 4800/6000/8000, the values without the decomp's far distance; `docs/OPTIONS.md:32` and the INI comment (`src/settings.c:234`) say 16000/32000, which the hybrid build uses through `portFarDistance` (`src/vplus/fixes.c:1476-1494`). `docs/HYBRID.md:23` calls the hybrid the play build, so the docs match what players run and `settings.h` is the stale one.
- **Platform.** The fiber exists on Windows only (`src/ui/menu_fiber.c:54-60`).
- **Sound timing is fragile.** Direct SPU writes depend on the game's VBlank keying, and the comments record sounds being cut (`:10800-10806, 13436-13447`).
- **Missing sources.** The knowledge cites decomp documents (`SIXTEEN_CARS.md`, `TOURNAMENT_PASSWORDS.md`, `CAR_STATS.md`, `SURVIVAL.md`) that are not in the archive.
- **Not verified here.** The HUD defaults were not checked, and about a third of the file is unread.

## Relevance to the TM2 PC mod

| Roadmap ID | What this slice offers | Mode |
|---|---|---|
| N1 | `dark_edge`, an unlit ring in (14,14,16) around lit text, readable over anything. Results and pause screens redrawn sharp in the game's own fonts | technique-port |
| D2 | The game's menu font colours (above). OpenTM2's menus draw the letters themselves, but in battle it does tint the game's own font: fontSetColor `80114284` sets the RGB at +4 of the font's 20-byte sprite template at `80187238` (`src/vplus/fixes.c:259-271, 4207-4211`), a rosetta target for the PC front end's text colour | knowledge |
| D6 | HUD size stops at 150%. Locked rows explain why and play a "denied" sound, a pattern for hiding or locking 200% | knowledge |
| D3, F3 | Online nothing pauses: menus run beside the match and the quit prompt never stops it. Window and display mode are separate options | technique-port |
| F4 | Draw distance is forced to Farthest online because "every player's must be the same" (`:5672`). Lead: check whether the PC exe's camera or draw distance feeds lockstep state | knowledge |
| F1 | PLAYERS list (mute, kick vote, make host, friend request), back-to-lobby vote, chat, a QUIT that hands the car to a computer driver, "Connection lost". Inputs for host migration and the HOST LEFT page. The online Esc menu items have no roadmap ID, and the mod keeps that menu to RESUME and LEAVE MATCH by decision | knowledge |
| N13, F2 | Difficulty at block +36 (0-2) via `801377E4`; the Easy rules; per-match difficulty; CPU logic. Rosetta targets for a 1-10 scale | knowledge |
| N14 | The scripted-press model (3 on, 9 off, from VBlank 600), page BMP dumps, and the Stats counters as a metrics list | tooling |
| N15-N18 | Level numbering, car room per arena, `boss_room`, the hazard and destructible lists, Survival's 10 rounds | knowledge |
| N5 | Team colours red (228,24,36), blue (50,110,235), green (50,190,70), yellow (238,190,60); enemy markers in radar colour | knowledge |
| D7-D10, F6, F9 | The Mods page model, and a scene-graph walk for recolouring (PC layout unverified) | knowledge |
| D5 | A naming grid: 10 columns plus SHIFT, DELETE, DONE; useful only if names are to be typed in the game, since D5 takes them from the owner's list | technique-port |
| none | `ui_net_menu_holds` keeps a player's car still while that player is in a menu, by feeding it a neutral pad (`src/net/game_tm2.c:1714`). It does not stop computer cars, so it is no model for N4's AI freeze rows | knowledge |

### UX to borrow, compared with the mod's pages

- **DEBUG:** OpenTM2 has no debug page (tests use environment variables), but each change gets one switch under an Original / Vanilla Plus / Custom preset that reads Custom when mixed. Idea: a description line and a preset row on DEBUG pages.
- **COLORS, GLOW FX:** no equivalent; the mod leads here.
- **TEXT SIZE:** one HUD size per profile with a live 1-4 player preview; pages scale to the window.
- **Online Esc menu:** the mod keeps it to RESUME and LEAVE MATCH by decision. If that is reopened, borrow the QUIT confirm with NO first, PLAYERS, TEXT CHAT, the car held still and the computer takeover.
- **Name tags:** separate health and name switches (players, all cars, off); drawing is in `11-vplus-features-routes-hud.md`.

**Patterns for any page:** a two-line description under each row; a legend that matches the controller type; hold-to-delete; saving only the changed sections, with comments in the INI; cursor and denied sounds from the game's own samples.

## Open questions

1. Does the PC exe keep a block like `0x8016475C` and setters like `801377E4`? These are rosetta targets for N13 and F2.
2. Why must draw distance match online? Does game logic read `D_80180DA8`, and does that bear on F4?
3. Is the PS1 car order (0-14) also the PC game's internal car index?
4. Do the PC front end's fonts and pause colours match the PS1's, which bears on D2?
5. What HUD defaults does a new profile get?
6. Is anything in the unread network code (2680-4020, 4440-5015) relevant to F1?
7. Should the mod adopt section-wise INI saving with comments?

## Task checklist for a future session

- [ ] Read `src/ui/options.c:2680-4020` and `4440-5015` (browser, votes, playlists) and add the behaviour relevant to F1.
- [ ] Read `:6330-8920` (legend, descriptions, HUD preview drawing) and note the sizes useful for N1 and D6.
- [ ] Rosetta: find the PC equivalents of `8012CE7C` (password decode), `801377E4` (difficulty setter) and the +36 byte. Record them under `research/opentm2-v1.1.11/rosetta/`.
- [ ] Rosetta: locate the PC pause menu and compare its font ids and colours with `compose_pause` (D2).
- [ ] Prototype the `dark_edge` ring in the mod's HUD text path and compare it with the current letter edge (N1).
- [ ] If the owner reopens the RESUME / LEAVE MATCH-only online menu, draft an r2: QUIT confirm with NO first, a PLAYERS page, the car held still, a computer driver taking over (no roadmap ID; the takeover bears on F1).
- [ ] Decide on 200% text size using OpenTM2's lock-with-reason pattern (D6).
- [ ] Check whether the PC exe's camera or draw distance enters the online state (F4 lead).
- [ ] Add a scripted-press runner with OpenTM2's timings, and per-page screenshots, to the mod's PowerShell kit (N14).
- [ ] If the owner wants to contribute upstream, send OpenTM2 a fix list for the 8 doc drifts.
