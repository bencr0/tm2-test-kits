# Build, release, updater, settings and first-run setup (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 is built, started, configured, set up on first run, updated and packaged, plus its licensing and
> its hardening audit. Files: `README.md`, `LICENSE`, `CMakeLists.txt`, `.gitignore`, `.gitmodules`,
> `.github/ISSUE_TEMPLATE/*.yml`, `recomplauncher.json`, `src/main.c`, `src/settings.c/.h`, `docs/RELEASE.md`,
> `docs/FIRST_RUN_SETUP.md`, `docs/HARDENING.md`, `src/runtime/update.c/.h`, `src/runtime/update_ui.c`,
> `src/runtime/setup.c/.h`, `tools/release/pack_release.py`, `tools/test/update_test.py`,
> `third_party/{dr_libs,miniz,pl_mpeg,stb}` (versions and licenses only), `assets/icon/*`, `docs/images/*`. Also read for
> context: `src/runtime/stub_main.c`, `src/runtime/env_cache.h/.c`, the build inputs `src/overrides.json` and
> `src/rebase.json` (structure), and the names and touched files of `third_party/patches/*` (contents: note 05).

## Summary

OpenTM2 builds with CMake and Ninja for Windows x64, using an llvm-mingw clang. At build time a Python recompiler turns
a PlayStation executable into 20 generated C files (16 of them hold the functions). For a plain build that executable is
the retail `SCUS_943.06`; for releases it is the "hybrid" image that TM2-Decomp builds from C. The C files are linked
with the native runtime, PSY-Z/SDL3, Opus and miniz; 35 ordered patch files are applied to PSY-Z and SDL at every
configure. `src/main.c` is a short, well-commented boot sequence: logging, a crash filter, a freeze watchdog, settings,
an update offer, first-run setup, a disc check, and finally a PS-X EXE loader into 16 MB of guest RAM. It also exposes a
large test surface: input tapes, frame limits, headless runs, per-frame state hashes, screenshots, and about 490
`TM2PC_*` environment switches project-wide. Settings live in a self-documenting `OpenTM2.ini` with 12 sections (it
replaced `tm2pc.ini` in v1.0.25). The first-run setup builds the menu art from the player's own PS1 disc and,
optionally, the 1997 PC version, so releases carry no game data. The self-updater is shipped, with an end-to-end test
script that predates the v1.0.25 rename: it uses the GitHub "releases/latest" API, WinHTTP and a `.new`/`.old` swap with
rollback, but it has no hash or signature check. The subsystem is mature, although several docs still use the
pre-v1.0.25 names. For the TM2 PC mod its value is mostly technique and knowledge, not code: the distribution model (no
game files, a validated user copy), build-identity hashing for online play, crash and freeze diagnostics, a
deterministic test harness, the INI design, and a set of PS1 addresses and engine limits that feed the PS1-to-PC rosetta
work.

## Files

| File | Lines | Role |
|---|---|---|
| `README.md` | 106 | Player and builder overview, features, build commands, license summary |
| `LICENSE` | 39 | MIT for OpenTM2's own code, plus what it does not cover |
| `CMakeLists.txt` | 244 | Patch queue, code generation, targets, flags, the version |
| `.gitignore` / `.gitmodules` | 24 / 9 | Keeps retail files, the PC version and any Flexure font out of git; three submodules |
| `.github/ISSUE_TEMPLATE/` (3) | 93 | Bug report (log required), idea, no blank issues; **no CI workflows** |
| `recomplauncher.json` | 42 | RecompLauncher manifest (install, setup step, start, saves) |
| `src/main.c` | 887 | Entry point, CLI flags, logs, crash/freeze diagnostics, test hooks, disc check, boot loader, pacing |
| `src/settings.c` / `.h` | 562 / 116 | INI reader/writer; `[game] [network] [update] [gameplay] [video] [audio] [controls]`, per-player HUD |
| `src/runtime/update.c` / `.h` / `update_ui.c` | 373 / 37 / 113 | Updater: WinHTTP, JSON scrape, zip swap, rollback, restart; the pre-game question and progress window |
| `src/runtime/setup.c` / `.h` | 461 / 17 | First-run setup window, headless `--prepare`, `--setup` relaunch |
| `docs/RELEASE.md` | 55 | Updater behaviour, release steps, RecompLauncher |
| `docs/FIRST_RUN_SETUP.md` | 84 | Why `ui/` is built locally; PC-versus-PS1 art audit |
| `docs/HARDENING.md` | 91 | 47-item audit before mods and online: crashes, desync sources, limits |
| `tools/release/pack_release.py` | 48 | Writes `build/release/OpenTM2-<ver>-Windows-x64.zip` |
| `tools/test/update_test.py` | 117 | Updater end-to-end test against a local fake GitHub server; still copies `build/port-hooks/tm2pc.exe`, the launcher since v1.0.25 |
| `src/runtime/stub_main.c` | 32 | `tm2pc.exe`, the legacy-name launcher (shipped) |
| `src/runtime/env_cache.h/.c` | 11 / 72 | Cached `getenv`, force-included into every source |
| `third_party/` single-file libs | 42,547 | Decoders, zip, font rasteriser (not read in full) |
| `third_party/patches/` | 35 files | 33 `psyz-*.patch` + 2 `sdl-*.patch` |
| `assets/icon/*`, `docs/images/*` | 3 lines; 3 images | Icon resource (7 sizes, 16-256 px); logo (Flexure lettering) and 1024 px icon |

## How it works

### Build pipeline (`CMakeLists.txt`)

1. **Toolchain.** llvm-mingw clang, with `llvm-windres` from the same folder for the icon (`CMakeLists.txt:10-16`);
   Python 3 and Git are required (`CMakeLists.txt:18,24`).
2. **Patch queue.** Every configure runs `git checkout HEAD -- .` in `third_party/psyz`, cleans the shader files that
   patches add, then `git apply`s each `psyz-*.patch` in name order. The same happens for PSY-Z's SDL submodule with
   `sdl-*.patch` (`CMakeLists.txt:24-63`). The patches are `CONFIGURE_DEPENDS`, and a failed patch stops the
   configure. The large patches (0.4-0.6 MB) carry pregenerated DXIL, SPIR-V and MSL shader headers.
3. **Code generation.** `tools/recomp/recompile.py` takes `--exe TM2_EXE`, `--inventory`,
   `--overrides src/overrides.json` and `--files 16`, plus `--rebase src/rebase.json` or the decomp's
   `--addrmap`/`--port-json`. It writes `gen/funcs_00..15.c`, `dispatch.c`, `funcs_alt.c`, `addrmap.c`, `exe_image.c`
   and `funcs.h` (`CMakeLists.txt:66-106`). The retail default input is `references/TM2-Decomp/bin/SCUS_94306R.EXE`;
   the hybrid release build passes the decomp's `TM2_SOURCE_PORT.EXE` and its maps (`README.md:60-72`).
   `overrides.json` lists 155 PS1 function addresses that the port replaces (11) or wraps (144).
4. **Targets.** `tm2pc` is output as `OpenTM2.exe` (a GUI program, `-mwindows`) and holds about 80 runtime sources, miniz
   and the generated files (`CMakeLists.txt:108-188,207-216`). `tm2pc_launcher` becomes `tm2pc.exe`
   (`CMakeLists.txt:213-215`), and `font_atlas` is built only on request (`CMakeLists.txt:234-236`). The game links
   psyz, Opus (pinned v1.5.2, library only), `ws2_32` and `winhttp` (`CMakeLists.txt:190-201`).
5. **Flags.** Generated code compiles with `-w` (`CMakeLists.txt:217`), and `env_cache.h` is force-included into
   every source (`CMakeLists.txt:219`). Release types add `-O3 -ffp-contract=off -flto=thin`: no fused multiply-adds,
   so every PC computes the same floats for rollback, and never `-ffast-math` or `-march=native`
   (`CMakeLists.txt:220-226`).
6. **One version.** `TM2PC_VERSION "v1.1.11"` is defined once (`CMakeLists.txt:203-204`). The updater, the log's
   first line, the release zip's name and the updater test all read it.
7. **Post-build.** `assets/fonts`, `assets/art` and `assets/mods` are copied next to the exe (`CMakeLists.txt:239-244`).

### Startup sequence (`src/main.c:659-887`)

1. **Logs.** `--prepare` is found first. `setup_output()` keeps a terminal's console. Otherwise it writes `OpenTM2.log`
   and keeps the run before as `OpenTM2-prev.log`; `--prepare` writes `OpenTM2-setup.log`. Under RecompLauncher
   (`RECOMPLAUNCHER` set), stdout stays the launcher's pipe for progress lines (`src/main.c:591-621`).
2. **Diagnostics.** SDL warnings go into the log, 50 at most (`src/main.c:646-657`). An exception filter logs the
   code, the exe-relative fault offset, the bad address and up to 24 exe-relative addresses found on the stack (likely
   return addresses), for `llvm-addr2line` (`src/main.c:42-59`). After 10 s without a presented frame, a watchdog
   thread logs `FROZEN` with the guest's `ra`, `a0-a3`, `sp` and the order-table walk (`src/main.c:623-644`; heartbeat:
   `src/runtime/gpu_psyz.c:466`).
3. **Arguments and folders.** The arguments are parsed, the folders `music/`, `profiles/` and `ui/` are set next to the
   exe, the version line is logged, and mods are scanned (`src/main.c:672-764`).
4. **Settings.** `tm2pc.ini` is copied once to `OpenTM2.ini`, which is then loaded or created; the video settings are
   logged on two lines (`src/main.c:768-794`).
5. **Setup and update.** `--prepare` runs `setup_prepare()` and exits. Otherwise `update_pregame()` and
   `setup_pregame()` run, then profiles load (`src/main.c:797-810`).
6. **Guest machine.** 16 MB RAM (`GUEST_RAM_BYTES 0x01000000`, not mirrored, so moved arrays fit at `0x80DE0000+`),
   1 KB scratchpad, idle pads `0xFFFF`, and root counters on autoclear (`src/main.c:832-838`).
7. **Disc check.** `disc_problem()` checks every `FILE` of the `.cue`, reads ISO 9660, logs a fingerprint (FNV-1a over
   every path and size) and requires `/SCUS_943.06` of 737,280 bytes (`src/main.c:482-546`). A bad disc gets a
   plain-language box and one relaunch into setup (`src/main.c:840-846`).
8. **Boot.** `load_boot_exe()` takes the disc's executable, or the build's embedded image at the hybrid layout. It
   parses the PS-X EXE header, copies the payload and port sections, and sets `pc/gp/sp/fp` (`src/main.c:551-585`).
   Moved arrays get their retail contents, then `rc_call` enters the game (`src/main.c:875-883`).
9. **Per frame.** `rt_frame_boundary()` runs the port-config sync and the test hooks (`src/main.c:271-387`).
   `rt_pace_wait()` paces to 59.826 Hz with `Sleep(1)` plus a spin, resyncs instead of catching up after a stall over
   0.25 s, and fills the gaps with interpolated frames (`src/main.c:433-452`).

### Settings (`src/settings.c`)

A table maps each section to a key parser and a writer (`src/settings.c:423-440`). `settings_load` strips `;`
comments, ignores unknown sections and keys, writes a full default file when none exists, and appends any sections an
older file lacks (`src/settings.c:466-517`). `settings_save_section` copies the file to `<ini>.new`, rewrites only the
named section, then removes and renames (`src/settings.c:522-562`). Most written keys carry a comment with their
values; a few `hud_*` keys, such as `hud_buttons` and `hud_top`, do not (`src/settings.c:251-286`). Per-player HUD
settings use one X-macro field list; a profile's `[hud]` is parsed by temporarily swapping it into `settings_video`
(`src/settings.c:151-193`).

### First-run setup (`src/runtime/setup.c`)

`setup_pregame` skips itself when `ui/setup.txt` (`version N`, `pc 0|1`) shows at least `UI_BUILD_VERSION` (3,
`src/assets/uibuild.h:6`), or when the old Python tools made `ui/`. A newer builder with the same discs rebuilds
without asking (`src/runtime/setup.c:274-286`). The DPI-scaled 640x330 window has Browse, Image..., Folder...,
drag-and-drop, Quit and Build (`src/runtime/setup.c:203-255,301-334`). `disc_kind` sorts a disc into retail PS1,
another `SCUS_943.06` (prototype or demo), another readable disc (taken as the PC version), or unreadable
(`src/runtime/setup.c:125-133`). Validation catches a missing `.bin`, a packed archive, a `.bin` without its `.cue`
and the wrong disc in either box, and asks before a PS1-only build (`src/runtime/setup.c:258-272,335-360`).
`ui_build()` runs on a thread, and success stores both paths in `[game]` (`src/runtime/setup.c:155-162,390-395`).
`setup_prepare` is the headless twin, printing `progress 0.42 <text>` lines, and `setup_restart` relaunches with
`--setup` (`src/runtime/setup.c:399-461`).

### Updater (`src/runtime/update.c`, `update_ui.c`)

- **Pre-game** (`src/runtime/update_ui.c:55-113`). It first takes `lobby_build_id()`, the online build identity (an
  FNV-1a hash of the exe file, `src/net/lobby.c:93-114`), before an update can replace the file. It waits up to 4 s for
  the check. A newer version gets a Yes/No box; Yes opens a progress window, where closing cancels and keeps the old
  files. Then it restarts, or warns and starts the game as it is.
- **Check** (`src/runtime/update.c:152-180,296-313`). It first deletes the `.old` files listed in `update/old.txt`.
  The URL is `TM2PC_UPDATE_URL`, else `[update] url` when `check = on` and `RECOMPLAUNCHER` is unset. A WinHTTP GET (UA
  `TM2PC-Updater/v1.1.11`, at most 1 MiB, TLS only for `https`) is scraped with `strstr` for `tag_name` and the first
  `browser_download_url` ending in `.zip` (`src/runtime/update.c:67-149`). `version_newer` compares four numeric parts
  (`src/runtime/update.c:30-41`).
- **Install** (`src/runtime/update.c:191-262`). It downloads to `update/<tag>.zip` and strips a common top folder.
  Each file is extracted to `NAME.new` (miniz checks each entry's CRC-32: `third_party/miniz/miniz.c:4877-4886`), the
  old `NAME` is renamed `NAME.old` (Windows allows that for a running exe), and `NAME.new` becomes `NAME`. Any failure
  restores the `.old` files in reverse order.
- **Protected paths** (`src/runtime/update.c:45-64`). Never written: `OpenTM2.ini`, `OpenTM2.log`, `OpenTM2-prev.log`,
  `OpenTM2-setup.log`, `tm2pc.ini`, `tm2pc.log`, `tm2pc-prev.log`, `profiles/`, `music/`, `mods/`, `screenshots/`,
  `replays/` and `update/`, nor any path with `..`, `:` or a leading slash. The exception is `mods/README.txt` and
  `mods/<kind>/_TEMPLATE/<file>`, which are refreshed.
- **Restart** (`src/runtime/update.c:340-365`). `CreateProcessA` starts the same exe path with the original command
  line, calls `AllowSetForegroundWindow`, waits up to 15 s for the new window, then exits. Options also offers "Update
  to vX", then "Restart for vX" (`docs/RELEASE.md:18-22`).

### Packaging and RecompLauncher

`pack_release.py` reads the version from `CMakeLists.txt`. It zips `OpenTM2.exe`, `tm2pc.exe`, `fonts/` and `art/`,
plus `recomplauncher.json` and the mod guides, under one folder `OpenTM2-<ver>/` (`tools/release/pack_release.py:17-43`).
The uploaded v1.1.11 zip matches exactly: 21 files, and the manifest is byte-identical to the source's. Releases are
created by hand: the tag is exactly the version and the zip is attached (`docs/RELEASE.md:36-40`). `.github/` holds
only issue templates, so there is no CI. The manifest (`recomplauncher.json:1-42`) declares the PS1 disc (`kind:
iso`, checked by `iso9660: SCUS_943.06`) and an optional `pc` input (an image or a folder). It starts
`OpenTM2.exe --game={game}` and prepares with `--prepare --game={game} --pc={input:pc}` (600 s timeout; done when
`ui/setup.txt` exists; `version "3"` = `UI_BUILD_VERSION`). Its saves are `profiles/`, `OpenTM2.ini` and `tm2pc.ini`,
and it needs Windows 10 or later.

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Patch-queue build | Ordered PSY-Z/SDL patches applied at each configure | `CMakeLists.txt:24-63` | shipped |
| Codegen step | 20 C files (functions split over 16) from the PS1 exe | `CMakeLists.txt:66-106` | shipped |
| Deterministic floats | `-ffp-contract=off`, no fast-math | `CMakeLists.txt:220-226` | shipped |
| Legacy launcher | `tm2pc.exe` starts `OpenTM2.exe` | `src/runtime/stub_main.c:8-32` | shipped |
| Logs | Console or `OpenTM2.log` (+`-prev`, `-setup`) | `src/main.c:591-621` | shipped |
| Crash report | Exe offsets and stack return addresses | `src/main.c:42-59` | shipped |
| Freeze watchdog | 10 s without a frame: logs guest registers | `src/main.c:623-644` | shipped |
| Disc validation | Files present, exe size, fingerprint | `src/main.c:482-546` | shipped |
| Self-documenting INI | 12 sections, migration, section rewrite | `src/settings.c:423-562` | shipped |
| First-run setup | `ui/` from the player's discs | `src/runtime/setup.c:274-397` | shipped |
| Headless setup | `--prepare` with progress lines | `src/runtime/setup.c:399-441` | shipped |
| Auto-updater | Check, ask, download, swap, rollback, restart | `src/runtime/update.c`, `update_ui.c` | shipped |
| Update and pack tools | Local fake-server test (stale exe name since v1.0.25); versioned zip | `tools/test/update_test.py`; `tools/release/pack_release.py` | shipped |
| RecompLauncher support | Manifest; no self-update under it | `recomplauncher.json`; `src/runtime/update.c:304-306` | shipped |
| Test harness | Tapes, frame limits, state hashes, shots | `src/main.c:158-470,672-743` | shipped |
| Online build identity | Hash of the exe file | `src/runtime/update_ui.c:57-61` | shipped |

**Command-line flags** (`src/main.c:661-742`):

- **Discs:** `--game PATH` or `--game=PATH` (a bare argument is also the disc), `--pc` (with `--prepare`).
- **Setup and settings:** `--prepare`, `--setup`, `--settings FILE` (skips the updater and setup unless
  `TM2PC_UPDATE_URL`/`TM2PC_SETUP_PS1` are set), `--preset original|vanilla_plus`.
- **Test runs:** `--frames N`, `--vblanks N` (stop and print a summary; exit code 2 if anything unexpected happened),
  `--headless` (null GPU, no pacing), `--tape FILE` and `--tape-vblank FILE` (one hex pad word per line), `--trace`,
  `--frame-log FILE`, `--wav FILE`.
- **Screenshots:** `--shots 120,1700v` (frame or VBlank, plus a VRAM dump), `--shot-dir`, `--ui-shot page,row,WxH,f.bmp`.
- **Tools:** `--check-mod DIR`, `--new-mod KIND ID`, `--test-mod-sound`, `--test-mic-level`, `--test-mod-download`,
  `--list-controllers`, `--upnp-check`.

**INI keys and defaults** (`OpenTM2.ini`; `tm2pc.ini` before v1.0.25):

| Section | Keys (default) | Source |
|---|---|---|
| `[game]` | `disc` (none; remembered from the command line or setup), `pc_version` (none) | `src/settings.c:30-64` |
| `[network]` | `masters` (empty = two built-in master servers, port 27522), `mod_download_limit` (50; `none`), `high_ping_assist` (auto), `discord` (on), `discord_join` (on), `discord_app_id` | `src/settings.c:340-368`; `src/settings.h:105` |
| `[update]` | `check` (on), `url` (`api.github.com/repos/Tokatta007/OpenTM2/releases/latest`) | `src/settings.c:369-381`; `src/settings.h:114` |
| `[profile]` | `name` (last profile) | `src/profile/profile.c:327-337` |
| `[gameplay]` | `difficulty` (medium; easy/medium/hard), `world_map` (on) | `src/settings.c:290-323` |
| `[video]` | `resolution` (auto, 1-8), `dithering` (auto), `textures` (sharpest/playstation), `menu_sides` (extension/blur/black), `frame_rate` (60; original/60/uncapped), `wobble` (none; ps1/smooth), `hidden_surfaces` (depth/ps1), `window` (borderless; window/exclusive, F4), `renderer` (direct3d12/vulkan), `display_mode` (`desktop` or `WxH@Hz`), `widescreen` (on), `draw_distance` (farthest; original/far), `split`, plus 22 `hud_*` keys (e.g. `hud_style` tm2/black/2012, `hud_size` 50-150) | `src/settings.c:68-148,195-286` |
| `[audio]` | `music`/`effects`/`videos` (100), `menu_sounds` (on), `level_songs` (on), `voice_mode` (push_to_talk), `voice_volume` (100, up to 200), `mic_gate` (6, 1-10), `microphone` (default), `mic_auto_level` (on) | `src/settings.c:290,382-418` |
| `[controls]` | `keypad2` (standard; run_n_gun/control_freak/deadly_force) plus key bindings | `src/settings.c:325-338` |
| `[vanilla_plus]` | `preset` plus one key per change | `src/vplus/vplus.c:237-285` |
| `[music]` | `folder` (music), `at_end` (next), `include_original` (off), one key per disc track | `src/music/music.c:78-104,149-187` |
| `[mods]` | `random_characters` (on), `random_skins` (off), `<uid> = on/off` | `src/mods/mods.c:560-598` |
| `[replays]` | `record` (on), `keep` (20, from 10 to 200) | `src/vplus/replay.c:40-73` |

## Game knowledge harvested

All addresses are PS1 `SCUS-94306` (retail layout); none are PC-exe addresses.

| Topic | Fact | Source |
|---|---|---|
| Retail exe | `SCUS_943.06` is 737,280 bytes; the only executable accepted | `src/main.c:482-485`; `src/runtime/setup.c:123-130` |
| PS-X EXE header | Magic at 0; pc0 +0x10, gp0 +0x14, text addr +0x18, size +0x1C, sp +0x30; payload at file +0x800; default SP `0x801FFFF0` | `src/main.c:565-582` |
| Timing | VBlank 59.826 Hz; the game logic runs "20 steps a second, each shown three times" | `src/runtime/runtime.h:20`; `src/settings.c:212-213` |
| Tick counter | u16 at `0x8017EBF8`: the ticks the game measured per frame | `src/main.c:285-287` |
| Pad word | `8014A31C` PadDecode. The decoded word is the raw active-low halfword inverted and byte-swapped: bit 0 L2 .. bit 7 Square, bit 8 Select .. bit 15 Left | `src/main.c:164-171`; `src/overrides.json:8` |
| Humans | `humanCarTotal` at `0x80181014`; a human car record is `0x814` (2,068) bytes, two in retail at `0x80187B10` | `src/main.c:303`; `src/vplus/cars.h:23`; `src/rebase.json:5-10` |
| Car records | `0x80187B10-0x8018D674` is hashed per frame as "the cars' records and the rand state" | `src/main.c:289-297` |
| Car-pair tables | Five 15x15 tables: `0x8018D674` (12 B), `0x8018E100` (4), `0x8018E484` (12), `0x8018EF10` (2), `0x8018F0D4` (4), ending `0x8018F458` | `src/main.c:308-317` |
| Packet buffers | `renderView0Frames` `0x8018118C`: six `0x80` records (views 1-2, mirror), +4 start, +8 cursor, +0xC end | `src/main.c:244-255` |
| Noisy RAM | Sound pool/libsnd `0x17F400-0x180300`, libspu `0x17E100-0x17E200`, `0x1A5200-0x1A5B00`, stack bottom `0x1FE000-0x200000` | `src/main.c:325-330` |
| Settings block | `0x8016475C`: +36 difficulty (0-2), +37 world map, +38/+39 keypad layouts (four named) | `src/ui/options.c:130,139-147`; `src/settings.c:292-293` |
| Draw distance | Retail far value 4800 at `0x80180DAC` (working copy `0x80180DA8`). GTE depth saturates above about 8000; Far/Farthest are 6000/8000, or 16000/32000 with the decomp's range pass. Forced to Farthest online because it is hashed game memory | `src/vplus/fixes.c:1450-1490` |
| HUD/radar arrays | `hudPlayerRecords` `0x801828F0` (2x1,900 B), `hudRadars` `0x801837C8` (2x880 B), radar arrow prims `0x80182308..`, `viewModeTable` `0x8017EC44` (864 B) | `src/rebase.json:117-201` |
| AI entry points | AiCarDrive `800E7EDC`, AiMovementUpdate `800E8F38`, AiUpdateMood `800E8A84`, AiShouldChaseDirect `800EBB74`, AiNearSectionEdge `800F02D0`, AiFollowRouteTarget `800F7D54`, StartNodePick `800F636C`, AiFireDecide `80103CA0`, AiCarShouldUpdate `8011B7D8`, AiCarDamageUpdate `8011BBD4` | `src/overrides.json:3-128` |
| Level hooks | LevelDmdFileName `8012A998`, LevelTmsFileName `8012AA5C`, WorldWarpsSetup `80115310`, WorldFallLimitZ/DeathZ `8011EC0C`/`8011ECC4` | `src/overrides.json:83-84,146-149` |
| View-dependent simulation | Retail skips the AI updates of "unseen" cars, which depends on the local cameras (#18). The game's draw functions `streaksDraw`/`weaponArcsDraw` tick mines and flames and deal lightning damage per drawn view (#19). #17 and #20 are the port's own | `docs/HARDENING.md:47-50` |
| Engine limits | From an audit of the port's C (several mirror retail data): 14 characters; car type = `type >> 4` (16 types); 15 opponent slots / 12 opponent cars; 8+3 arenas; 3 King of the Hill hills (the port's own mode, `src/vplus/fixes.c:6501`); pickups 32/50; 15 start points; loops capped at 9/11/13 computer cars | `docs/HARDENING.md:3,62-69` |
| Disc formats | PS1 needs `.cue/.bin` (Mode 2 XA plus CD audio); the PC disc is data only. The doc names the PC install as the folder with `TM2.EXE`, but the code takes any readable disc or folder without `SCUS_943.06` | `docs/FIRST_RUN_SETUP.md:9-12`; `src/runtime/setup.c:125-133` |
| PC art | `LEVELDB/*.TPC` vs PS1 `TMS/*.TMS`; `HONGKONG.TPC` (388 images) has no PS1 twin by name; `CARCARDS` only on PC; 108 PC arena textures are the PS1 picture at 2x; no car texture is sharper | `docs/FIRST_RUN_SETUP.md:44-50,76-84` |

## Quality, maturity and risks

- **Mature and careful.** Most user-facing errors say what to do (not all: "Cannot open the disc image",
  `src/main.c:849`), logs carry what bug reports need, and the updater has an end-to-end test that checks the protected
  files. That script still copies `build/port-hooks/tm2pc.exe`, which since v1.0.25 is the launcher, not the game, and
  reads `tm2pc.log` (`tools/test/update_test.py:20,33,71`), so as written it looks stale (a static reading).
- **Updater trust.** Trust rests only on TLS and the GitHub account: there is no hash or signature check, and both
  release exes are unsigned (their PE certificate tables are empty). An `http://` URL from the INI or the environment
  is accepted, with no TLS.
- **Updater rough edges.** The tag name goes into a file path unsanitised (`src/runtime/update.c:197`), which is safe
  under GitHub's ref rules but not with a custom server. The first `.zip` asset wins (`src/runtime/update.c:160-164`).
  A failure can leave a `NAME.new`, the zip, and newly added files behind (`src/runtime/update.c:205,234,242-251`). The
  protected list ignores Windows name normalisation (trailing dots, 8.3 names), which matters only with an untrusted
  publisher, and such a publisher could ship a malicious exe anyway.
- **Launcher.** If the game was started through `tm2pc.exe`, the launcher exits at an update restart while the new
  game runs (`src/runtime/stub_main.c:26`).
- **Build-type order.** The `-O3/LTO` check runs before the default build type is set (`CMakeLists.txt:223-229`), so the
  README's plain build (`README.md:56`) misses both on its first configure (a reading of CMake semantics, not tested).
  Every configure also discards local edits in the PSY-Z and SDL submodules, by design.
- **Doc drift.** The pre-v1.0.25 `tm2pc.*` names survive in `docs/RELEASE.md:6,24,37,45`,
  `.github/ISSUE_TEMPLATE/bug_report.yml:66-67` and the `settings`/`update.h` headers. `update.h:3` says releases carry
  `ui/` (they never do). The draw-distance comments disagree (`src/settings.h:52` vs `src/settings.c:234`); each is right
  for a different build.
- **INI quirks.** `split` defaults to "arena" but reads back as side_by_side (`src/settings.c:82,236`).
  `hud_message_text` is global yet written into each profile's `[hud]`. Lines over 1024 characters split, and the
  section rewrite removes the file before the rename.
- **Reproducibility.** The archive records no submodule commits, and the hybrid build needs the decomp's toolchain.

**Third-party inventory.**

| Library | Version (source) | License | Used in |
|---|---|---|---|
| dr_flac / dr_mp3 | v0.13.4 / v0.7.4; COMMIT `dfe8377631000664666519fdb83da193fd8037f4` | Public domain or MIT-0 | `src/music/decoders.c:8-11` |
| miniz | 3.0.2 (`CMakeLists.txt:202`; `MZ_VERSION "11.0.2"`, header text says 3.0.0); no COMMIT | MIT | updater, `net/game_tm2.c`, `vplus/replay.c` |
| pl_mpeg | COMMIT `c871f2be022ece7ef4f64230b4fb8e1fb9eb6023` | MIT | `src/mods/mod_video.c:12-13` |
| stb_truetype / stb_vorbis | v1.26 / v1.22; COMMIT `2c980bb59875b0d32144a71867fbdebb2f77cd20` | MIT or public domain | `src/ui/text.c`, `tools/font/make_atlas.c`, decoders |
| Opus | v1.5.2 (`CMakeLists.txt:191`); submodule empty | BSD | voice chat |
| PSY-Z | submodule `Xeeynamo/psyz`, empty; commit unknown | MPL-2.0 core | renderer, SPU, window |
| SDL3 | inside PSY-Z; 3.4.16 per note 17 | zlib | everything platform |

**Licensing.** OpenTM2's own code and docs are MIT (`LICENSE:1-21`). Not covered (`LICENSE:25-39`): the game,
third-party code, the Flexure atlas, the logo, Averia Serif Libre (SIL OFL) and the game-icons.net art (CC BY 3.0).
The Flexure atlas may be used only in this port and its derivatives while they stay free; it may not be extracted, and
no Flexure font file may be added (`assets/fonts/Flexure-NOTICE.txt:4-14`; `.gitignore:20-22`).

**HARDENING (`docs/HARDENING.md`).** The audit is dated 2026-10-15 and covers crash risks #1-8, bugs #27-28, state
outside game memory #9-15, nondeterminism #16-26, mod limits #29-39 and minor items #40-47. No item is marked fixed,
but later code handles some (online rules force one draw distance, `src/vplus/fixes.c:1459`), so statuses look stale.

## Relevance to the TM2 PC mod

- **N12 two-PC online test (technique-port, S).** Copy `lobby_build_id` (a hash of the whole exe) and the disc
  fingerprint (paths and sizes). Print a patched-exe hash and a data fingerprint (`LEVELDB\`, `SHELLDB1\`,
  `*.DPC/*.TPC`, `SINTAB.DAT`) in the diagnostic kit, and possibly on the online Esc page. DirectPlay matches sessions
  by application GUID, not by build. `docs/HARDENING.md:44-56` doubles as a checklist of desync sources.
- **F3/F4 freezes online (knowledge + technique, M, medium/low confidence).** An external freeze watchdog: the
  PowerShell kit reads a frame counter, logs `FROZEN` after 10 s and takes a dump. Also copy the pacer's "resync,
  don't catch up" rule after a stall (`src/main.c:442-443`), which matters for Alt-Tab. Hypothesis for F4: retail
  simulation depends on the view (HARDENING #18-19), and OpenTM2 forces one draw distance online, so a far camera may
  change one PC's game state. Test it with per-frame car-state hashes.
- **N4 AI freeze (knowledge, M).** OpenTM2 wraps the AI entry points AiCarDrive, AiMovementUpdate, AiFireDecide and
  AiCarShouldUpdate. Only the last decides whether a computer car updates at all (it holds retail's "can't be seen"
  throttle, HARDENING #18); OpenTM2 overrides it in AI-vs-AI matches (`src/vplus/fixes.c:4656-4662,4804-4809`). Find
  the PC equivalents (H03) and gate those.
- **N13/F2 difficulty (knowledge + technique).** The game's difficulty is one byte (easy/medium/hard) at settings
  block +36, written after the title screen. AiUpdateMood, AiShouldChaseDirect and AiFireDecide hold aggression and
  fire decisions. A 1-10 INI key can follow `[gameplay]` (H02).
- **N14 bot driver (technique-port, M-L).** The tape format (a 16-bit pad word per step or VBlank, player 2 high), the
  pad bits, the tick counter, `humanCarTotal`, the car-record range and the state hash are a blueprint. An in-exe tape
  reader and hash logger would beat sending keys (H08, H10); whether the PC exe keeps a PS1-style pad word is unverified.
- **N15/N17/N18 levels and AI paths (knowledge).** Rosetta targets: AiFollowRouteTarget, AiNearSectionEdge,
  StartNodePick, the level file-name helpers and the fall/warp functions. Limits: 15 start points, pickups 32/50,
  8+3 arenas (H04).
- **N16, D9/F6 cars (knowledge).** The car-type nibble (16 types), 14 characters, 15/12 opponent slots and the loop
  caps are likely ceilings for new car slots in the PC code too (they come from an audit of the port's C; H05).
- **N5 radar colours (knowledge, low-medium).** The per-player radar record (880 B) and radar arrow prims are search
  targets.
- **N1, D2, D10 menus (knowledge).** The PC version's shell pictures (`SHELLDB`, the car info screens) are at twice
  the PS1 resolution, and `CARCARDS` exists only on PC (formats: note 07).
- **D3, D6 (technique, low).** Window/borderless/exclusive with an F4 toggle and a borderless default; `hud_size` is
  clamped to 50-150 %.
- **Release process (tooling; H13, QUESTIONS D2).** OpenTM2 ships no game files. Copy its patterns: validate the
  original `TM2.EXE` (size and hash), patch locally, protect user files, swap with rollback, log one version string
  first, and test with a pack script and a local fake server. Add SHA-256 sums.
- **Adopt or contribute (H12).** OpenTM2 has auto-updates, launcher installs, log-required issue templates and
  exe-relative crash offsets for symbolising; the upstream fixes are in the checklist.

## Open questions

1. Which commits of PSY-Z, SDL and TM2-Decomp built v1.1.11? The archive does not record them.
2. Will OpenTM2 sign releases or publish checksums?
3. Could RecompLauncher's schema (not fetched) check a folder plus an exe hash, as a PC-version mod would need?
4. Does the PC exe throttle AI updates by camera visibility, as the PS1 does (HARDENING #18)? This is the F4
   hypothesis.
5. Does the PC exe build a PS1-style 16-bit pad word that a bot could write directly?
6. Does the 1997 PC game logic also step at 20 Hz?
7. Where does the PC version keep its difficulty byte?

## Task checklist for a future session

- [ ] Add a build fingerprint to the diagnostic kit: a hash of the patched exe, compared on both PCs before every N12
      test. Stretch goal: show it on the online Esc page.
- [ ] Add a data fingerprint (file names and sizes of `LEVELDB\`, `SHELLDB1\`, `CARSDB\`, `*.DPC/*.TPC`, `SINTAB.DAT`),
      like `src/main.c:525-537`.
- [ ] Publish SHA-256 sums with every kit. Have the installer verify the original `TM2.EXE` (size and hash) before
      patching, and refuse other versions with an actionable message.
- [ ] Move the installer to the protected-files plus `.new`/`.old`/rollback pattern.
- [ ] Add an external freeze watchdog and an exe-offset crash logger to the PowerShell kit, for F3 and F4.
- [ ] Rosetta (H03): find the PC equivalents of AiCarDrive, AiMovementUpdate, AiFireDecide, AiCarShouldUpdate,
      AiUpdateMood and the settings-block difficulty byte (N4, N13).
- [ ] Test the F4 hypothesis: hash car records per frame on two PCs, near versus far camera; check for an AI throttle
      that depends on visibility.
- [ ] Spike N14: an in-exe tape reader, a per-step state hash and an "exit after N frames" switch (with H08).
- [ ] Design the mod's INI after `src/settings.c`: commented defaults, unknown keys ignored, missing sections appended,
      versioned migration. Cover N5, N6, N7-N10 and F2.
- [ ] Write a release script: one version source, one top folder named for the version, and a local fake-server test of
      any "new kit available" check.
- [ ] Optional: a "new kit available" notice from the GitHub releases API.
- [ ] If collaborating (H12): report the build-type order, the stale `tm2pc.*` names, tag sanitising and update
      leftovers.
- [ ] Fact-check fix: `ARCHIVE_INVENTORY.md`'s `third_party/` row says 36 patches for PSY-Z and SDL; there are 35
      (33 PSY-Z and 2 SDL). Its archive-wide count of 36 `.patch` files is right: the 36th is
      `decomp/patches/0001-port-hooks.patch`.
