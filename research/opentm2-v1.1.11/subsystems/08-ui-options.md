# Options pages, shell screens and in-battle menus (OpenTM2 v1.1.11 subsystem notes)

> Scope: OpenTM2's whole front end. Files covered: `src/ui/options.c` (read in large part; the unread parts are listed under Files), `docs/OPTIONS.md` and `docs/MENUS_PLAN.md` (both read in full). Context lines were read from `src/ui/menu_fiber.{c,h}`, `src/settings.{c,h}`, `src/overrides.json`, `src/runtime/hle.c`, `src/controls/bindings.c`, `src/mods/mods.c` and `src/vplus/{vplus.c,replay.c,fixes.c}`. Paths are relative to the OpenTM2 1.1.11 source archive. Addresses are PS1 (USA) RAM addresses.

## Summary

All of OpenTM2's menus live in one 20,144-line C file, `src/ui/options.c`. It replaces the game's Options screen. Through `wrap:` entries in `overrides.json`, it also wraps 24 of the game's shell functions: the title, the 1 and 2 Player menus, car, level and opponent select, the pause menu, the session runner, the message screens and the main loop. When there is no live input, the game's own screens run instead.

The pages are data-driven. `build(page)` fills an array of `Row` structs, each with get and set callbacks. `run()` is a 60 Hz loop that composes the page on the CPU at window resolution and shows it through PSY-Z's 24-bit display. The game is stopped while the loop runs. When the pages close, only the INI sections whose "changed" bit is set are rewritten.

During a battle, the following are drawn as overlays of opaque rectangles with a dark edge around the letters:

- the scoreboard;
- the kill-cam banner;
- the photo-mode legend;
- the online menu and vote boxes;
- the quit prompt.

Each overlay is redrawn only when a hash of its data changes, and at most 4 times a second.

Online, the game never pauses. Start opens a menu over the running match, and the Options pages run in a Windows fiber that gets one frame per game VBlank.

The file also holds much PS1 game knowledge: the session block at `0x8016475C` and its setters, the password format, the pause menu's fonts and colours, sound ids, arena tables and car tables.

For the TM2 PC mod this is a source of design ideas and knowledge, not of code. The code depends on the recompiled PS1 runtime, SDL and PSY-Z. The docs have drifted from the code in at least eight places.

## Files

| File | Lines | Role |
|---|---|---|
| `src/ui/options.c` | 20,144 | Every page, the title, Local Play, sign-in, Challenge Match and Custom Tournament setup, the network browser and lobby, the car select overlay, the pause and online menus, the scoreboard and results, the quit prompt, test hooks |
| `docs/OPTIONS.md` | 305 | Each page, its INI section, the game's options block, volumes, sounds, bindings, profiles, pictures, testing |
| `docs/MENUS_PLAN.md` | 162 | The menu redesign: flow, 2-player sign-in, car select, to-do list, tournament saves, order of work |
| `src/ui/menu_fiber.c`, `.h` (context) | 60, 8 | A fiber coroutine that runs Options beside an online match |
| `src/settings.c`, `.h` (context) | 562, 116 | INI sections, keys and defaults |
| `src/overrides.json` (context) | 158 | The 24 `wrap:ui_*` entries (lines 33-119) |

**Coverage of `options.c`.**

Read in full or in large part:
- 1-2680
- 4021-4440
- 5015-6330
- 8920-11064
- 12860-13200
- 13327-13530
- 13870-13960
- 14915-15300
- 15636-16060
- 17199-17800
- 19663-19935

Only the comments or the function heads were skimmed:
- 11064-11830 (sign-in)
- 15925-16700 (session runner, message screens, tournament menus)
- 16700-17199 (`ui_shot`, level select, opponent select)
- 17974-18740 (the online menu's frame, the quit prompt, the scoreboard)
- 20085-20144 (Discord)

Not read:
- 2680-4020 (network helpers, browser)
- 4440-5015 (playlist, votes, `net_action`)
- 6330-8920 (drawing helpers)
- 11830-12860 (custom and versus runs, podium)
- 13200-13327 (`net_play`)
- 13530-13870 and 13960-14915 (car select overlay, split and live car select)
- 15300-15636 (car select drawing)
- 18740-19663 (results drawing, boss intro, records)
- 19935-20085 (mod endings)

## How it works

### 1. Hooks into the game loop

**`ui_vblank`** (`src/ui/options.c:10753-10792`) runs from the runtime's VBlank (`src/runtime/hle.c:220`). It works through these steps in order:

1. If the quit prompt is open, it returns.
2. If the fiber is open, it runs `mf_frame` and the scoreboard, then returns.
3. It releases the held page picture.
4. It runs `scoreboard_frame` and the car select hooks.
5. It handles the menu key (F1):
   - online during a battle, it calls `mf_open`, so the match goes on;
   - otherwise it calls `run(PAGE_MAIN)` synchronously, which stops the game.

**`ui_frame_start`** (`:246`, called at `src/runtime/hle.c:312`) keeps the last page picture on screen until the game has drawn 2 frames, or for at most 600 VBlanks (`:206-256`). This avoids a black flash on return.

**`ui_vsync`** (`:65-70`) presents a page and polls the network, then runs Escape's quit check. Inside the fiber it yields to the game instead.

**Shell wrappers** (`src/overrides.json:33-119`). Each `ui_X(CPU *c)` either calls `F_<addr>_orig(c)` or sets `c->r[2]` to the next screen's address. For example, the title chooses between:
- the 1 Player menu `8012E908`;
- the 2 Player menu `8012F5F8`;
- Options `80133C08`;
- the attract demo `8012DE3C` (`:10810-10813`).

**Menu fiber** (`src/ui/menu_fiber.c:23-53`). It uses `CreateFiberEx` with 256 KB committed and 16 MB reserved for the stack (`:33`). On other systems it is a stub that returns 0 (`:54-60`). `mf_open` and `mf_frame` (`src/ui/options.c:10683-10708`) force the pages closed when the round ends or a kill cam replays.

### 2. Page and row model

**Pages.** There are 63 pages in `PageId` (`:391-400`), with their titles and parents at `:401-419`. Three pseudo-pages exist (`:420`):
- `PAGE_NONE` (-1): not made yet; plays the "denied" sound;
- `PAGE_MOVIES` (-2);
- `PAGE_ACTION` (-3).

**`Row`** (`:422-465`) holds:
- kind, `label[48]`, desc, page or arg;
- get and set;
- values, or NULL for a level bar, plus count;
- flags such as `locked`, `dim`, `small`, `info`, `hidden`, `signed_in` and `unranked`;
- `act`, one of about 70 `ACT_` actions (`:467-475`).

**Building and limits.** `add()` (`:1274-1298`) enforces `ROWS_MAX` = 128 (`:498`). An overflowing page ends in a row that reads "MORE THAN FIT: TURN SOME OFF".

`build()` (`:5081-6129`) has one `case` per page. Battle setup is in `build_battle()` (`:2098-2470`) and Custom Tournament in `:2472-2608`. Back follows `came_from`, then `page_parent`.

**Save bits.** `changed` holds one bit per INI section to write (`:530-532`): GAMEPLAY 1, VIDEO 2, AUDIO 4, CONTROLS 8, VPLUS 16, MUSIC 32, BATTLE 64.

### 3. Drawing

**Layout.** Everything is laid out on the game's 640x480 screen. A `View` {s, ox, oy} scales it to the window height and centres it (`:6236-6260`). The constants are at `:90-117`:
- title at y 34;
- list from y 104 to 378;
- items 28 px tall, 36 apart;
- legend box at (60,421), 520x27;
- descriptions of 2 lines at most.

**Colours** (`:121-133`): white labels, orange values and a copper highlight bar, plus gold, silver, bronze and team colours. On wide windows the sides show the glass extended, a blurred copy, or black (`:6259-6311`). The canvas is capped at 2560x1440 (`:9605-9616`).

**`load_art`** (`:6161-6230`) loads three things:
- the port's PNG pictures;
- the game's font sheets (`gfont_load`);
- a TTF lettering face.

**`compose()`** (`:8920-9302`):
- caches each page's background;
- lets eight special pages draw themselves: naming, portraits, save cards, movies, password, browser, lobby, votes;
- draws list rows with binding columns, using PlayStation symbols or Xbox letters by controller type;
- draws level bars, UNRANKED tags, a portrait, the description, and a legend that depends on the state.

**Display.** The page is shown with `Psyz_VideoSetDisplayRGB24` (`docs/OPTIONS.md:284-289`).

### 4. Input, sounds and music

**Input.** `run()` (`:9653-10642`) paces itself to 60 Hz with SDL timers (`:10612-10616`). A held button repeats after 18 frames, then every 5. The PS1 pad bits are at `:84-87`.

**Rebinding.** X starts a capture; any button or key then sets the binding, and Triangle clears it. There are three columns: CONTROLLER, ALT and KEYBOARD (`:526-528`). The argument is player*16 + action (`:1159-1201`).

**Menu sounds** are written straight to the SPU voice registers, on the highest silent voice (`:150-200`). With the decomp's 48-voice extension, voices 44-47 are reserved for them.

| Sound | vol | pitch | start | ADSR |
|---|---|---|---|---|
| Cursor | 0x1932 | 0x050A | 0x1A70 | 0x80FF/0x4E00 |
| Select | 0x274E | 0x050A | 0x1264 | 0x80FF/0x5FC0 |

The "denied" sound is the cursor sound at pitch 0x0380 (`:323-378`). The closing boom goes through the game's own driver (`game_boom`, `:360`):
1. soundPlay `800D3334`(0x1D, 0, 0, 99);
2. soundUpdate `800D34C0`;
3. soundFlush `800D34E8`.

**Menu music** is sound 27, played on two voices. Only one copy is kept, and it restarts after 30 silent VBlanks (`:10847-10945`). Title music is driven through the vtable of the music object at `80180BCC` (`music_call`, `:10821-10826`).

### 5. Settings persistence

**The INI file.** There is one INI file, `tm2pc.ini`, with sections [game], [network], [update], [profile], [gameplay], [video], [audio], [controls], [vanilla_plus], [music], [mods] and [replays] (`src/settings.c:427-439`). The writers put comment lines above their keys (`src/settings.c:216-239`; `src/vplus/replay.c:68-73`).

**On closing** (`:10617-10641`), each section marked in `changed` is written with `settings_save_section`. Then:
- **Controls** also saves both players' profiles and applies the new buttons from the next step, without a restart.
- **Video** calls `video_settings_changed`.
- **Battle setup** is saved in the profile.

The Replays rows save at once (`:693-698`).

**The game's own options.** `apply_game_settings` (`:138-148`) writes the game's options into its settings block: +36 difficulty, +37 map, +38/+39 keypads. It does this when the title starts and again whenever a value changes.

### 6. Shell flow

**Title** (`ui_TitleScreen`, `:13327-13456`):
- The profile screen comes first.
- Then LOCAL PLAY, NETWORK PLAY and OPTIONS (`:10934`). Network Play runs the port's own `net_play`.
- The attract demo starts when the title song ends, or after 3600 VBlanks without music. The game's own wait is 2020 VBlanks (`:10800-10814`).

**Local Play** (`docs/MENUS_PLAN.md:8-24`):
- The path is Players, then 1 Player (Tournament, Challenge Match, Survival), then Tournament (New, Load, Password, Custom).
- In the 2-player sign-in, each half of the screen reads its own controller. Start on a second controller joins, and Square opens Controls for both players (`:11028-11037`).

**Hand-off to the game** (`local_play_from`, `:12860-13050`). The pages call setters on the block S = `0x8016475C`:

| Setter | Sets |
|---|---|
| `80137930` | humans |
| `80137948` | mode: 1 tournament, 2 co-op, 3 challenge, 4 two-player versus |
| `80137814` | level |
| `80137820` | lives per player: 3, 6 or 1 |
| `80137918` | opponents |
| `801378A4` | a player's car |
| `801377E4` | difficulty |
| `801377FC` | Dark Tooth stage flag |

Then it returns the next screen:
- car select `801307EC`;
- level select `8012FD30`;
- next level `801334C0`.

Options opened from the title (`:13463-13486`) returns History `8013629C`, the credits `80136A3C`, or the title.

### 7. In battle

**Pause** (`ui_PauseMenu`, `:15800-15883`, wraps `80129528`):
- It stops the music and freezes the game.
- `compose_pause` (`:15660-15700`) draws BATTLE PAUSED over the frame, darkened by half, in the game's own fonts and colours. The items are RESUME, OPTIONS, PHOTO MODE and QUIT (`:15649`).
- The tournament password, written by `801292A4` at `80191074`, is shown for level 2 and up, except with cars 12 and 13.
- Paused time is subtracted from `vblank_offset`.

**Online menu** (`:17679-17800`):
- The items are RESUME, OPTIONS, PLAYERS, TEXT CHAT and QUIT (`:17697`).
- The player's car is held still while it is open (`ui_net_menu_holds`, `:17749`).
- QUIT asks "QUIT THE MATCH?" with NO selected first. A computer driver then takes the car.
- Select answers kick votes and back-to-lobby votes.
- If the link fails, "Connection lost" is posted (`:17744-17747`).

**Overlays.** They use `Psyz_VideoSetOverlay` with opaque rectangles.
- `dark_edge` (`:17636-17667`) paints the unlit pixels next to lit ones with (14,14,16), because pure black is see-through in blended pieces.
- `scoreboard_frame` (`:18543-18733`) shows the first of these that applies: the win banner, the online menu, the Versus board, the spectating banner, the scoreboard.
- It hashes the shown data with FNV-1a and redraws at most every 250 ms (`:18673-18700`).

Other overlays:
- the "FINAL KILL" banner with letterbox bars of h/9 (`:17549-17570`);
- the photo legend with a 30 s rewind timeline (`:17572-17630`);
- QUIT OPENTM2?, opened by Escape over anything while the game runs on. NO is selected first and other input is cut while it is open (`:18335-18454`). It is polled at `src/runtime/gpu_psyz.c:140`.

**Results** (`:17199-17548`):
- Cars are sorted by place, then lives, points, kills and damage.
- Plates are 128x64.
- The columns are KILLS, DEATHS and DAMAGE, then LIVES, POINTS or LEVEL.
- More than 8 cars gives two columns.

### 8. Tests and tooling

Environment variables:

| Variable | What it does | Where |
|---|---|---|
| `TM2PC_UI_SCRIPT` | Scripted presses for player 1: each held 3 VBlanks, 9 VBlanks between, from VBlank 600 | `:9303-9385` |
| `TM2PC_P2_SCRIPT` | The same for player 2 | `:11356` |
| `TM2PC_NET_TEST_MENU_SEQ` | A menu sequence for network tests | (skimmed) |
| `TM2PC_TEST_OPPONENTS` | Fixes the opponents' cars | `:16997` |
| `TM2PC_TEST_STORY_MENU` | Opens the online menu after story screen N | `:16159` |
| `TM2PC_DESC_CHECK` | Checks that descriptions fit | `:9617-9651` |
| `TM2PC_SEED` | Sets the seed | `:10644-10660` |

`ui_shot(page, sel, w, h, bmp)` (`:16701`) renders any page to a BMP (`--ui-shot`, `docs/OPTIONS.md:291-305`).

## Features and behaviour

| Feature | What | Where | Maturity |
|---|---|---|---|
| Options pages | 63 data-driven pages, legend, descriptions | `src/ui/options.c:391-475, 5081-6129` | shipped |
| Section-wise saving | Only changed INI sections are rewritten | `:10617-10641` | shipped |
| Title screen | Profile first, then 3 items, sharp art | `:10934, 13327-13456` | shipped |
| Local Play and sign-in | Players, split 2-player sign-in, profiles | `:11028-11440, 12860-13050` | shipped |
| Challenge Match setup | Game types, modes, rules, hazards, teams | `:1451-2470` | shipped |
| Custom Tournament | 6 or 8 stages, bosses, Versus option | `:2472-2608, 11797-11830` | shipped |
| Survival | Ten rounds, Minion or Dark Tooth last | `:1600-1614, 5545` | shipped |
| Network pages | Browser, filters, host, lobby, players | `:4021-4438, 5296-5465` | shipped (code mostly unread) |
| Pause menu | RESUME, OPTIONS, PHOTO MODE, QUIT | `:15636-15883` | shipped |
| Online in-match menu | Over the running game, votes, chat | `:17679-17800` | shipped |
| Options beside a match | Fiber, one frame per VBlank | `src/ui/menu_fiber.c`; `:10683-10708` | shipped (Windows only) |
| Overlays | Scoreboard, banners, legend, hash-throttled | `:17549-17678, 18543-18733` | shipped |
| Quit prompt | QUIT OPENTM2?, game runs on | `:18335-18454` | shipped |
| Results and line-up | Plates, columns, tilted cards | `:17199-17548, 19663-19810` | shipped |
| Replays page | Record, keep, watch, rename, delete | `:685-700, 5180-5238` | partial (labelled Beta) |
| Mods page | Random toggles, three kinds, download limit | `:5239-5295, 1313-1355` | shipped |
| Stats page | Per-profile counters | `:1359-1429` | shipped |
| Password entry | Six symbols, game's check | `:1431-1449` | shipped (only with "Remove password menu" off) |
| Menu sounds and music | Direct SPU voices, one loop | `:150-200, 10847-10945` | shipped |
| Duplicate cars | Listed, locked "Coming soon" | `:6095-6121` | plan-only |
| Net Versus page | "SOON" | `:5454` | plan-only |
| UI scripts and page dumps | Env-driven tests, BMP output | `:9303-9385, 16701` | shipped |

### Options catalogue

Defaults come from `src/settings.c:68, 290` and `src/controls/bindings.c:100-140`. "?" means the default was not checked.

| Page (INI) | Options: values (default) `key` |
|---|---|
| Options (main) | Update row (title, when one is out); Profile; Gameplay; Video; Audio; Controls; Server slots (online host); Vanilla Plus; Movies; Replays; Stats; Online Settings; Game discs (PS1 + PC or PS1 ONLY); Mods; Quit Game. In a battle only Video, Audio, Controls (`:5096-5144`) |
| Gameplay [gameplay] | Difficulty: Easy, Medium, Hard (Medium) `difficulty`, locked in a battle; World map: on/off (on) `world_map` (`:5629-5635`) |
| Video [video] | Window: window, borderless, fullscreen (borderless) `window`; Display Mode: desktop or a mode `display_mode`; Resolution: auto, 1X-8X (auto) `resolution`; Frame rate: original, 60 fps, uncapped (60) `frame_rate`; Widescreen (on) `widescreen`; Menu sides: extension, blur, black (extension) `menu_sides`; Split screen: top and bottom, side by side (side by side) `split`; Textures: sharpest, PlayStation (sharpest) `textures`; Dithering: auto, on, off (auto) `dithering`; Wobble: PS1, smooth, none (none) `wobble`; Hidden surfaces: PS1, depth (depth) `hidden_surfaces`; Draw distance: original, far, farthest (farthest; locked online) `draw_distance`; Renderer: Direct3D 12, Vulkan (D3D12) `renderer`; Customize HUD (`:5636-5681`) |
| Customize HUD [video] `hud_*`, per profile | Profile; Preview 1-4 players; Style: TM2 icon, TM2 list, TM:Black, TM:2012; Layout: adaptive, classic; Size 50-150%; Turbo; Speedometer; Lives; Rear-view mirror: off, on, small; Mirror height; Radar & health raised; Radar; Energy bar; Turbo shown as; Target; Messages; Message text; Enemy markers; Marker health; Marker names: players, all cars, off; Lock-on reticle; Team scores. Defaults ? (`:5826-5882`) |
| Audio [audio] | Music, Sound effects, Videos 0-100% (100) `music`, `effects`, `videos`; Menu sounds (on) `menu_sounds`; Even out song volumes (on) `level_songs`; Custom music page; voice chat: Talk (push to talk) `voice_mode`, Microphone `microphone`, Mic gate 1-10 (6) `mic_gate`, Voice volume 0-200% (100) `voice_volume`, Mic auto level (on), Mic test meter (`:5883-5908`) |
| Custom music [music] | Per arena and menu: Default, Random, In order, Folder random, Folder in order, Song, Off; When a song ends; Include the arena's original song (`:834-905, 5909-5938`) |
| Controls [controls] and profile | Controllers page; Player; Profile; Controller type: auto, PlayStation, Xbox (auto); Menu hints: controller, keyboard; Analog steering (on); Analog throttle (on); Disable backwards steering (on); Jump on L1 + R1 (off); Jump-Weapon Switch Safety: off, 50-250 ms (50); Easy Energy Attacks (off); Vibration 0-100% (100); Light bar: player/team colour, health, off; Layout: Standard, Run 'N Gun, Control Freak, Deadly Force, Custom (Standard) `keypad1`; 12 actions × 3 columns `p1_accelerate`, `p1_accelerate_key`...; 9 energy attacks; Start, Select, Scoreboard, Text chat, Push to talk; Previous/Next song `next_song`; Quit (`:5939-6071`; `docs/OPTIONS.md:37`) |
| Controllers [controls] | Player 1-4 controller; connected list with lit dots; Recheck (`:6072-6094`) |
| Vanilla Plus [vanilla_plus] | Mode: Original, Vanilla Plus, Custom `preset`; 52 changes by category, each on/off, except: car select multi (3 values), final kill cam (off, 1-3 shots), duplicate cars (locked) (`:6095-6121`; `src/vplus/vplus.c`) |
| Mods [mods] | Mod Cars in Random (on) `random_characters`; Mod Skins in Random `random_skins`; Skins, Vehicles, Arenas lists (`:5239-5295`; `src/mods/mods.c:580-591`) |
| Online Settings [network] | Player ID, Copy it; Show my username; High Ping Assist: off, auto `high_ping_assist`; Discord status `discord`; Discord join `discord_join`; Master servers; Mod download limit 10 MB to no limit (50) `mod_download_limit`; Friend requests (`:5329-5371`) |
| Replays [replays] | Always record `record`; Replays kept 10-200 `keep`; per replay: Watch, Start from, Rename, Delete (`:5180-5238`) |
| Stats, Profiles, Movies, Discs | Counters per profile; New, Portrait, Rename, Delete (hold X for 3.5 s); Intro, 14 endings, Credits, Mods; choose the discs again (`:5145, 5514, 5567-5628`) |
| Challenge Match (profile) | Game type; Arena; Opponents (Number, Difficulty, CPU logic: classic, all equal, humans only); Drivers (Minion and Dark Tooth in random); Arena hazards (Hazards, Destructibles, Falling off map); Teams (Friendly fire); Lives, Kills, Points or Time limit; Create lobby. Edit: Mode, Spawn shield, Team lives, Sudden death, Respawn time, Weapons and pickups, Energy attacks, Rename, Description, Save, Delete (`:2098-2470`) |
| Mode sub-pages | King of the Hill: Hill moves, Hills. Hunted: Targets, Targets can attack, With teams. Gun Game: Order, Infinite ammo, Ammo per weapon. Juggernaut: Toughness, Full Health on Switch, Weapon damage, Ram damage, Infinite ammo, Invisibility, Force Juggernaut car (`:5757-5825`) |
| Custom Tournament (profile) | Stages 6 or 8; per stage Arena, Enemies, Bosses; Player and CPU Drivers; Difficulty; Player lives; Computer car lives; Versus: Lives, Sudden death, Winner's ending (`:2472-2608`) |
| Host Server | Game, Single Match or Playlist, Name, Public or Private plus Password, Voice chat, Kill cam, Laggy players (play on or wait), Ranked, Slots, Teams, Scramble teams (`:4021-4096`) |

## Game knowledge harvested

**Session block** `0x8016475C`:
- +36 difficulty 0-2, +37 map (1 = on), +38/+39 keypad layouts 0-3 (`src/ui/options.c:128-148`; `docs/OPTIONS.md:41-46`).
- Byte 0 appears to be the mode (3 = Challenge, `:16993`).
- The setters and the screen hand-off are listed in section 6 (`:12860-13050`).

**Shell screens:**

| Screen | Address |
|---|---|
| Title | `8012DF84` |
| 1 Player | `8012E908` |
| 2 Player | `8012F5F8` |
| Options | `80133C08` |
| Attract | `8012DE3C` |
| History | `8013629C` |
| Credits | `80136A3C` |
| Car select (ends at opponent select) | `801307EC` (`80131EEC`) |
| Level select | `8012FD30` |
| Session runner | `8012BE5C` |
| Pause | `80129528` |
| Message lines | `8012B5FC` |
| Scroll text | `80136BB0` |
| Main loop | `800D1318` |
| Pad wait | `801290CC` |
| Screen wait | `801291CC` |

Sources: `src/overrides.json:33-119`; `:10810-10813`; `:13463-13486`. The game starts the attract demo after 2020 idle VBlanks (`:10806-10807`).

**Passwords.** Six base-5 symbols (`:1431-1449`):
- level = ((code>>1)&7)+1;
- car = ((code>>4)&15)-4, in 0..11;
- the Dark Tooth flag (bit 9) is valid only on level 8;
- the check is (car+1)*(level-1)%13 in bits 10-13;
- bits 0 and 8, and anything above bit 13, must be zero.

**Pause menu.**
- The fonts come from `font_init` `801142B0`: font 6 for the title at y 60; fonts 0 and 1 for the items at 140 + 20i; font 5 for the password. Text is centred on x 159 of 320x240.
- Colours: title (115,84,35), item (93,30,23), chosen (115,61,27), password (255,161,0).
- The game darkens the frame by half (`:15660-15700`).

**Sounds.**
- 0x1D is the menu boom, 27 the submenu music loop (sample `EF4C` on two voices), 28 and 29 the pause cursor and confirm.
- Samples: cursor `1A70`, explosion `1264` (`:323-378, 15710-15798`; `docs/OPTIONS.md:62-65`).
- Music object `80180BCC`: slot 2 with argument 11 starts the title song, slot 3 stops it. Volume words: `80180E0C` CD, `80180E18` effects, `80180E24`/`80180E28` max and min (`:10815-10826`).

**Movies.**
- The table at `801648C4` has 12 bytes per car: name pointer, frames, wide.
- The intro is `\MOVIES\INTRO.STR;1`, 0x4E5 frames.
- The player is at `8012B898` (`:9411-9478`).

**Levels:**

| No. | Arena |
|---|---|
| 1 | Los Angeles |
| 2 | Moscow |
| 3 | Paris |
| 4 | Amazonia |
| 5 | New York |
| 6 | Antarctica |
| 7 | Holland |
| 8 | Hong Kong |
| 9 | unused |
| 10 | Suicide Swamp |
| 11 | Cyburbia |
| 12 | Roof Tops |
| 13 | OpenTM2's mod arena slot |

Sources: `:494-496, 1531-1541`.

**Car room.**
- The game has 2 + 9 car records.
- Car textures limit each arena; totals including humans are Paris 8, Hong Kong 9, Antarctica 10 (`:1541-1543`). The UI says "up to 9; Paris 7, Hong Kong 8" computer cars (`:2214`).
- Beside Dark Tooth's 31 images, `boss_room` by level is {0,3,10,0,6,3,6,9,3,0,0,0,0} (`:1600-1612`).

**Car order (inferred):** Hammerhead, Outlaw 2, Warthog, Mr. Grimm, Grasshopper, Thumper, Spectre, Roadkill, Twister, Axel, Mr. Slam, Shadow, Sweet Tooth, Minion, Dark Tooth (`:2476-2480`). This fits the password range of 0-11 and the pause menu skipping 12 and 13.

**Other rules:**
- A random pickup comes back every 200 frames (`:1561`).
- The level select board turns 22.5° per frame for 16 frames (`:1585-1589`).
- Easy ends the tournament after level 4, and a password for level 5 or later entered on Easy plays Medium (`docs/OPTIONS.md:46-48`).
- Endings are earned on Medium and Hard (`:5630`).
- Map 0 skips the globe (`sub_801334E8`).

**Bindings.**
- Layouts become bindings in `sub_801206F4`, from the 43-row table `D_80162F64`.
- Action codes: accelerate 0x18, brake 0x19, left 0x17, right 0x16, turbo 0x1D, machine gun 0x1E, fire 0x1F, next weapon 0x20, previous 0x21 (`docs/OPTIONS.md:86-96`).

**Car data offsets:** turning speed +76, steering +94/+108, slide speed +86 (`docs/MENUS_PLAN.md:118-119`).

**Scene-graph node layouts.** `team_walk` patches CLUT ids by walking the scene graph (`:15236-15266`):

| Node type | Count | Children or primitives |
|---|---|---|
| 0 (mesh) | +0x10 | primitives at +0x0C |
| 1 | +0x14 | +0x18 |
| 3 | +0x0B | +0x20 |
| 4 | +0x12 | +0x14 |
| 5 | +0x26 | +0x28 |
| 9 | +6 | +0x10 |

**Flags:** `0x801809E4` == 1 means a vertical split. `80181014` holds the human count (`:19879-19929`).

## Quality, maturity and risks

- **One 20k-line monolith** with file-wide static state and about 70 actions. It works, but it is hard to extract, and page logic is spread between `build()` and `run()`.
- **Docs drift.**
  - The file header (`:1-17`) says Mods is "not made yet" and that Movies opens History.
  - `docs/OPTIONS.md:28` misses "Mod Skins in Random" and the three mod lists.
  - OPTIONS.md:37 describes two binding columns; the code has three.
  - Jump safety stops at 150 ms in the docs and at 250 ms in the code (`:1000`).
  - The docs miss the Uncapped frame rate and PHOTO MODE.
  - `docs/MENUS_PLAN.md:153-162` says Load and Custom are not made; both are made now.
  - The SOON rows (`docs/OPTIONS.md:39`) shrank to duplicate cars.
  - `docs/MENUS_PLAN.md:120` says `carsel_stats` while the registry says `carinfo_stats` (`src/vplus/vplus.c:76`).
- **Draw distance disagreement.** `settings.h` says 4800/6000/8000 units. `docs/OPTIONS.md` says 16000/32000, which only the hybrid build uses (`src/vplus/fixes.c:1476-1494`).
- **Windows only.** The online Options fiber does not exist on other systems (`src/ui/menu_fiber.c:54-60`).
- **Fragile sound timing.** Direct SPU writes depend on voice ENVX and the game's VBlank keying, and several comments note sounds being cut (`:10800-10806, 13436-13447`).
- **External sources.** Knowledge cites decomp documents (`SIXTEEN_CARS.md`, `TOURNAMENT_PASSWORDS.md`, `CAR_STATS.md`, `SURVIVAL.md`) that are not in the archive, because the decomp submodule is empty.
- **Unchecked items.** The car order is inferred, and the HUD defaults were not checked.
- **Unread code.** About a third of the file was not read (listed above).

## Relevance to the TM2 PC mod

| Roadmap ID | What this slice offers | Mode |
|---|---|---|
| N1 | `dark_edge` (an unlit ring in (14,14,16) around lit text) for HUD and shell text over any background; results and pause screens redrawn sharp in the game's own fonts instead of scaling its low-resolution text | technique-port |
| D2 | The game's own menu font colours (above). OpenTM2 never tints the game's 2D text: it draws the letters itself, which is one way past the vertex-colour problem | knowledge |
| D6 | OpenTM2 caps HUD size at 150% in 10% steps. Locked rows explain why and play a "denied" sound, a pattern for hiding or locking 200% | knowledge |
| D3, F3 | Online nothing pauses. Menus run beside the match (fiber), and the quit prompt never stops the game. Window and display mode are separate options (`docs/OPTIONS.md:31`) | technique-port |
| F4 | Draw distance is forced to Farthest online because "every player's must be the same" (`:5675`). This is a lead: check whether the PC exe's camera or draw distance feeds lockstep state | knowledge |
| N12, F1 | The online menu's PLAYERS list (mute, kick vote, make host, friend request), back-to-lobby vote, chat, a QUIT that hands the car to a computer driver, and the "Connection lost" notice. These are inputs for the mod's online Esc menu, HOST LEFT page and host migration | knowledge |
| N13, F2 | Difficulty lives at block +36 (0-2), set by `801377E4`, with the Easy rules above; a match difficulty separate from the tournament; CPU logic (classic, all equal, humans only). These give rosetta targets for a 1-10 scale | knowledge |
| N14 | A scripted-press model (3 on, 9 off, from VBlank 600), BMP dumps per page, and the Stats counters as a metric list (kills per weapon, falls, freezes, damage) | tooling |
| N15-N18 | The level numbering, car room per arena, `boss_room`, the hazard and destructible lists per arena (`build_battle`), and Survival's 10 rounds | knowledge |
| N5, N6 | Team colours red (228,24,36), blue (50,110,235), green (50,190,70), yellow (238,190,60); enemy markers in radar colour; light bar modes | knowledge |
| D7-D10, F6, F9 | The Mods page model (Skins, Vehicles, Arenas, Random toggles, download limit) and the scene-graph walk for recolouring | knowledge (PC layout unverified) |
| D5 | A naming grid (10 columns, SHIFT, DELETE, DONE) for typed names with a pad | technique-port |
| N4 | `ui_net_menu_holds` keeps a car still while its player is in a menu | knowledge |

**UX to borrow**, compared with the mod's pages:

**DEBUG.** OpenTM2 has no debug page; tests use environment variables. Its Vanilla Plus page gives every change one switch, plus an Original / Vanilla Plus / Custom preset that reads "Custom" when mixed. The mod's DEBUG rows could gain a short description line and a preset row.

**COLORS and GLOW FX.** OpenTM2 has no colour editor and no glow options. The mod leads here.

**TEXT SIZE.** OpenTM2 keeps one HUD size per profile, with a live 1-4 player preview. It has no menu text size, because its pages scale to the window.

**Online Esc menu.** Ideas to borrow:
- a confirm step with NO selected first;
- a PLAYERS sub-page;
- TEXT CHAT;
- holding the car still;
- a computer driver taking over on quit.

**Name tags.** OpenTM2's markers have separate health and name switches, with names set to players, all cars or off. See `11-vplus-features-routes-hud.md` for how they are drawn.

**General patterns:**
- a two-line description under every row;
- a legend that matches the controller type;
- hold-to-delete;
- saving only the changed sections, with comments in the INI;
- denied and cursor sounds taken from the game's own samples.

## Open questions

1. Does the PC exe keep a settings block like `0x8016475C`, and setters like `80137814`/`801377E4`? Rosetta pilot targets for N13 and F2.
2. Why must draw distance match online? Is `D_80180DA8` read by game logic, and does that bear on F4?
3. Is the inferred car order 0-14 the game's internal car index on PC too?
4. Do the PC front end's fonts reuse the PS1 font sheets and the pause colours, which would matter for D2?
5. Which HUD defaults apply to a new profile? Not checked.
6. What do the unread lines 2680-4020 and 4440-5015 do for the browser, votes and playlists, and is any of it relevant to F1?
7. Should the TM2 PC mod adopt OpenTM2's section-wise INI with comments for its own settings?

## Task checklist for a future session

- [ ] Read `src/ui/options.c:2680-4020` and `4440-5015` (network browser, votes, playlists) and add the F1/N12-relevant behaviour here.
- [ ] Read `:6330-8920` for the legend, description and HUD-preview drawing; note sizes useful for N1 and D6.
- [ ] Rosetta: find the PC exe's equivalents of `8012CE7C` (password decode), `801377E4` (difficulty setter) and the +36 difficulty byte; record them under `research/opentm2-v1.1.11/rosetta/`.
- [ ] Rosetta: locate the PC pause menu and compare its font ids and colours with `compose_pause` (D2).
- [ ] Prototype the `dark_edge` ring in the mod's HUD text path and compare it with the current letter edge (N1).
- [ ] Draft the mod's online Esc menu r2: QUIT confirm with NO first, PLAYERS page, car held still, computer takeover (N12, F1).
- [ ] Decide how to treat 200% text size, using OpenTM2's lock-with-reason pattern (D6).
- [ ] Check in the PC exe whether the camera or draw distance enters the online state (F4 lead).
- [ ] Add a scripted-press runner to the mod's PowerShell kit with OpenTM2's timings, plus per-page screenshots (N14).
- [ ] Fix-list for OpenTM2 docs drift if the owner wants to contribute upstream (8 items above).
