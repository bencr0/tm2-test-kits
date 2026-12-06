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
a PlayStation executable into 16 generated C files. For a plain build that executable is the retail `SCUS_943.06`; for
releases it is the "hybrid" image that TM2-Decomp builds from C. The C files are linked with the native runtime,
PSY-Z/SDL3, Opus and miniz; 35 ordered patch files are applied to PSY-Z and SDL at every configure. `src/main.c` is a
short, well-commented boot sequence: logging, a crash filter, a freeze watchdog, settings, an update offer, first-run
setup, a disc check, and finally a PS-X EXE loader into 16 MB of guest RAM. It also exposes a large test surface: input
tapes, frame limits, headless runs, per-frame state hashes, screenshots, and about 490 `TM2PC_*` environment switches
project-wide. Settings live in a self-documenting `OpenTM2.ini` with 12 sections (it replaced `tm2pc.ini` in v1.0.25).
The first-run setup builds the menu art from the player's own PS1 disc and, optionally, the 1997 PC version, so
releases carry no game data. The self-updater is shipped and tested: it uses the GitHub "releases/latest" API, WinHTTP
and a `.new`/`.old` swap with rollback, but it has no hash or signature check. The subsystem is mature, although
several docs still use the pre-v1.0.25 names. For the TM2 PC mod its value is mostly technique and knowledge, not code:
the distribution model (no game files, a validated user copy), build-identity hashing for online play, crash and freeze
diagnostics, a deterministic test harness, the INI design, and a set of PS1 addresses and engine limits that feed the
PS1-to-PC rosetta work.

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
| `src/runtime/update.c` / `.h` | 373 / 37 | Updater core: WinHTTP, JSON scrape, zip swap, rollback, restart |
| `src/runtime/update_ui.c` | 113 | Pre-game update question and progress window |
| `src/runtime/setup.c` / `.h` | 461 / 17 | First-run setup window, headless `--prepare`, `--setup` relaunch |
| `docs/RELEASE.md` | 55 | Updater behaviour, release steps, RecompLauncher |
| `docs/FIRST_RUN_SETUP.md` | 84 | Why `ui/` is built locally; PC-versus-PS1 art audit |
| `docs/HARDENING.md` | 91 | 47-item audit before mods and online: crashes, desync sources, limits |
| `tools/release/pack_release.py` | 48 | Writes `build/release/OpenTM2-<ver>-Windows-x64.zip` |
| `tools/test/update_test.py` | 117 | Updater end-to-end test against a local fake GitHub server |
| `src/runtime/stub_main.c` | 32 | `tm2pc.exe`, the legacy-name launcher (shipped) |
| `src/runtime/env_cache.h/.c` | 11 / 72 | Cached `getenv`, force-included into every source |
| `third_party/` single-file libs | 42,547 | Decoders, zip, font rasteriser (not read in full) |
| `third_party/patches/` | 35 files | 33 `psyz-*.patch` + 2 `sdl-*.patch` |
| `assets/icon/opentm2.rc` + `.ico` | 3 / 50 KB | Icon resource: 7 sizes, 16 to 256 px |
| `docs/images/*.png` | 2 files | Logo 1712x300 (Flexure lettering) and icon 1024x1024 |

## How it works

### Build pipeline (`CMakeLists.txt`)

1. **Toolchain.** llvm-mingw clang, with `llvm-windres` from the same folder for the icon (`CMakeLists.txt:10-16`);
   Python 3 and Git are required (`CMakeLists.txt:18,24`).
2. **Patch queue.** Every configure runs `git checkout HEAD -- .` inside `third_party/psyz`, `git clean`s the shader files
   that patches add, then `git apply`s every `third_party/patches/psyz-*.patch` in name order. The same is done for
   PSY-Z's own SDL submodule with `sdl-*.patch` (`CMakeLists.txt:24-63`). The patches are `CONFIGURE_DEPENDS`, so a new
   patch reconfigures on its own; any failure is fatal. PSY-Z is then built as a subdirectory (`CMakeLists.txt:64`). The
   big patches (psyz-12, 15, 16, 19, 20, 32, 0.4-0.6 MB each) carry precompiled DXIL, SPIR-V and MSL shader headers, so no
   shader compiler is needed.
3. **Code generation.** `tools/recomp/recompile.py --exe TM2_EXE --out gen --inventory ... --overrides src/overrides.json
   --files 16` plus either `--rebase src/rebase.json` or the decomp's `--addrmap`/`--port-json`, and optional A/B
   arguments. It writes `gen/funcs_00..15.c`, `dispatch.c`, `funcs_alt.c`, `addrmap.c`, `exe_image.c` and `funcs.h`
   (`CMakeLists.txt:66-106`). The retail default is `references/TM2-Decomp/bin/SCUS_94306R.EXE`
   (`CMakeLists.txt:66-67`). The hybrid release build passes `TM2_SOURCE_PORT.EXE` with its `addrmap.tsv`, inventory and
   port JSON (`README.md:60-72`). `overrides.json` names 155 PS1 functions the port replaces (11) or wraps (144).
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
2. **Diagnostics.** SDL warnings are copied into the log, 50 at most (`src/main.c:646-657`). An unhandled-exception
   filter logs the code, the exe-relative fault offset, the read/write address and up to 24 exe-relative return
   addresses scanned from the stack, for `llvm-addr2line` (`src/main.c:42-59`). A watchdog thread logs `FROZEN` with
   the guest's `ra`, `a0-a3`, `sp` and the order-table walk after 10 s without a presented frame
   (`src/main.c:623-644`). Presented frames bump the heartbeat (`src/runtime/gpu_psyz.c:466`).
3. **Arguments**, then folders next to the exe: `music/`, `profiles/`, `ui/` (`src/main.c:672-760`). The version line
   is logged first, then mods are scanned (`src/main.c:763-764`).
4. **Settings.** `tm2pc.ini` is copied once to `OpenTM2.ini`; the file is loaded or created, music folders are made,
   and the video settings go into the log on one line (`src/main.c:768-794`).
5. `--prepare` runs `setup_prepare()` and exits (`src/main.c:797-798`). Otherwise `update_pregame()` and
   `setup_pregame()` run, then profiles load (`src/main.c:799-810`).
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
named section, then removes and renames (`src/settings.c:522-562`). Every written key carries a comment with its
values. Per-player HUD settings use one X-macro field list; a profile's `[hud]` is parsed by temporarily swapping it
into `settings_video` (`src/settings.c:151-193`).

### First-run setup (`src/runtime/setup.c`)

`setup_pregame` reads `ui/setup.txt` (`version N`, `pc 0|1`). It returns at once when the builder version is at least
`UI_BUILD_VERSION` (3, `src/assets/uibuild.h:6`), or when the old Python tools made `ui/`
(`src/runtime/setup.c:274-282`). A newer builder with the same discs rebuilds without asking
(`src/runtime/setup.c:286`). The 640x330 window, scaled for DPI, offers Browse (`.cue;.bin`), Image..., Folder...,
drag-and-drop, Quit and Build (`src/runtime/setup.c:203-255,301-334`). `disc_kind` sorts an image or folder into
retail PS1 (`SCUS_943.06` = 737,280 B), another `SCUS_943.06` (prototype or demo), another readable disc (taken as the
PC version), or unreadable (`src/runtime/setup.c:125-133`). Validation covers a missing `.bin`, a packed archive, a
`.bin` without its `.cue`, the wrong disc in either box, and a confirmation for a PS1-only build
(`src/runtime/setup.c:335-360,258-272`). The build runs `ui_build()` on a thread with a progress bar; success stores
both paths in `[game]` (`src/runtime/setup.c:155-162,390-395`). `setup_prepare` is the headless twin, printing
`progress 0.42 <text>` lines (`src/runtime/setup.c:399-441`). `setup_restart` relaunches with `--setup`
(`src/runtime/setup.c:443-461`).

### Updater (`src/runtime/update.c`, `update_ui.c`)

- **Pre-game** (`src/runtime/update_ui.c:55-113`). It first takes `lobby_build_id()`, the online build identity: an
  FNV-1a hash of the exe file (`src/net/lobby.c:93-114`), taken before an update can replace the file. It starts the
  check and waits up to 4 s. A newer version gets a Yes/No box; Yes opens a 520x170 window with MB, percent and time
  left, where closing cancels and keeps the old files. Then it restarts, or warns and starts the game as it is.
- **Check** (`src/runtime/update.c:152-180,296-313`). It first deletes the `.old` files listed in `update/old.txt`,
  retrying every 2 s for 30 s. The URL is `TM2PC_UPDATE_URL`, else `[update] url` when `check = on` and
  `RECOMPLAUNCHER` is not set. A WinHTTP GET (automatic proxy, UA `TM2PC-Updater/v1.1.11`, at most 1 MiB, TLS only for
  `https`) is scraped with `strstr` for `tag_name` and the first `browser_download_url` ending in `.zip`
  (`src/runtime/update.c:67-82,90-149`). `version_newer` compares four numeric parts and ignores suffixes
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
only issue templates, so there is no CI. The manifest declares the following (`recomplauncher.json:1-42`):

- the PS1 disc (`kind: iso`, checked by `iso9660: SCUS_943.06`);
- an optional `pc` input (`iso/cue/mdf/mds/img/ccd/bin` or a folder);
- start `OpenTM2.exe --game={game}`;
- prepare `--prepare --game={game} --pc={input:pc}` (600 s timeout, done when `ui/setup.txt` exists, `version "3"` =
  `UI_BUILD_VERSION`);
- saves `profiles/`, `OpenTM2.ini` and `tm2pc.ini`; Windows 10 or later.

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Patch-queue build | Resets PSY-Z/SDL and applies ordered patches at every configure | `CMakeLists.txt:24-63` | shipped |
| MIPS-to-C codegen step | 16 generated C files from the PS1 exe, with overrides and rebasing | `CMakeLists.txt:66-106` | shipped |
| Deterministic float flags | `-O3 -ffp-contract=off -flto=thin`, no fast-math | `CMakeLists.txt:220-226` | shipped |
| Legacy launcher | `tm2pc.exe` starts `OpenTM2.exe` and returns its exit code | `src/runtime/stub_main.c:8-32` | shipped |
| Log routing and rotation | Console, `OpenTM2.log` + `-prev`, `-setup` | `src/main.c:591-621` | shipped |
| Crash report | Exception code, exe offsets, stack return addresses | `src/main.c:42-59` | shipped |
| Freeze watchdog | 10 s without a frame: logs guest registers | `src/main.c:623-644` | shipped |
| Disc validation | `.cue`/`.bin` presence, retail exe size, fingerprint, plain messages | `src/main.c:482-546` | shipped |
| Self-documenting INI | 12 sections, comments, migration, partial rewrite | `src/settings.c:423-562` | shipped |
| First-run setup | Builds `ui/` from the player's discs; drag-and-drop; validation | `src/runtime/setup.c:274-397` | shipped |
| Headless setup | `--prepare` with machine-readable progress | `src/runtime/setup.c:399-441` | shipped |
| Auto-updater | GitHub latest, ask, download, swap, rollback, restart | `src/runtime/update.c`, `update_ui.c` | shipped |
| Update test | Local fake GitHub server, checks protected files | `tools/test/update_test.py:28-113` | shipped |
| Release packer | Versioned zip with exact contents | `tools/release/pack_release.py:20-44` | shipped |
| RecompLauncher support | Manifest; no self-update under the launcher | `recomplauncher.json`; `src/runtime/update.c:304-306` | shipped |
| Test harness | Tapes, frame limits, headless, state hashes, screenshots, bench | `src/main.c:158-470,672-743` | shipped |
| Online build identity | Hash of the exe file (taken before updates) | `src/runtime/update_ui.c:57-61` | shipped |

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
| `[video]` | `resolution` (auto, 1-8), `dithering` (auto), `textures` (sharpest/playstation), `menu_sides` (extension/blur/black), `frame_rate` (60; original/60/uncapped), `wobble` (none; ps1/smooth), `hidden_surfaces` (depth/ps1), `window` (borderless; window/exclusive, F4), `renderer` (direct3d12/vulkan), `display_mode` (desktop or WxH@Hz), `widescreen` (on), `draw_distance` (farthest; original/far), `split`, plus 22 `hud_*` keys (`hud_style` tm2/black/2012, `hud_size` 50-150, `hud_enemy_markers` off, `hud_marker_names` players/all/off, `hud_lock_on` off, ...) | `src/settings.c:68-148,195-286` |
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
| Engine limits | From an audit of the port's C (several mirror retail data): 14 characters; car type = `type >> 4` (16 types); 15 opponent slots / 12 opponent cars; 8+3 arenas; 3 hills; pickups 32/50; 15 start points; loops capped at 9/11/13 computer cars | `docs/HARDENING.md:3,62-69` |
| Disc formats | PS1 needs `.cue/.bin` (Mode 2 XA plus CD audio); the PC disc is data only. The doc names the PC install as the folder with `TM2.EXE`, but the code takes any readable disc or folder without `SCUS_943.06` | `docs/FIRST_RUN_SETUP.md:9-12`; `src/runtime/setup.c:125-133` |
| PC art | `LEVELDB/*.TPC` vs PS1 `TMS/*.TMS`; `HONGKONG.TPC` (388 images) has no PS1 twin by name; `CARCARDS` only on PC; 108 PC arena textures are the PS1 picture at 2x; no car texture is sharper | `docs/FIRST_RUN_SETUP.md:44-50,76-84` |

## Quality, maturity and risks

- **Mature and careful.** Every user-facing error is phrased as an action, logs carry what bug reports need, and the
  updater has an end-to-end test that checks the protected files.
- **Updater trust.** Trust rests only on TLS and the GitHub account: there is no hash or signature check, and both
  release exes are unsigned (their PE certificate tables are empty). An `http://` URL from the INI or the environment
  is accepted, with no TLS.
- **Updater rough edges.** The tag name goes into a file path unsanitised (`src/runtime/update.c:197`); GitHub's ref
  rules make this safe, a custom server would not. The first `.zip` asset wins (`src/runtime/update.c:160-164`). After
  a failure, a `NAME.new` can be left behind, the zip stays in `update/`, and files added before the failure are not
  removed (`src/runtime/update.c:205,234,242-251`). The protected list matches strings; Windows name normalisation
  (trailing dots, 8.3 names) is not considered. This only matters with an untrusted publisher, and such a publisher
  could ship a malicious exe anyway.
- **Launcher after an update.** `tm2pc.exe` waits on the old `OpenTM2.exe`, so after an update restart the launcher
  exits while the new game keeps running (`src/runtime/stub_main.c:26`).
- **Build-type order.** The `-O3/LTO` check runs before the default build type is set (`CMakeLists.txt:223-229`). The
  README's plain build (`README.md:56`) gets neither on its first configure (a reading of CMake semantics, not tested).
- **Destructive configure.** Every configure discards local edits in the PSY-Z and SDL submodules (by design).
- **Doc drift.** The pre-v1.0.25 names survive: `tm2pc.ini/.exe/.log` in `docs/RELEASE.md:6,24,37,45`, the bug template
  (`.github/ISSUE_TEMPLATE/bug_report.yml:66-67`), and the `settings.c`/`update.h` headers. `update.h:3` says releases
  carry `ui/`, but they never do. The draw-distance comments disagree (`src/settings.h:52` says 6000/8000,
  `src/settings.c:234` says 16000/32000): both are right, for different builds.
- **INI quirks.** `split` defaults to "arena" but reads back as side_by_side (`src/settings.c:82,236`).
  `hud_message_text` is global yet written into each profile's `[hud]`. Lines over 1024 characters split
  (`docs/HARDENING.md:72`). `settings_save_section` removes the file before the rename.
- **Not reproducible from this archive.** The submodule commits (PSY-Z, SDL, TM2-Decomp) are not recorded, and the
  hybrid build needs the decomp's own toolchain.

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

**HARDENING (`docs/HARDENING.md`).** The audit is dated 2026-10-15 and its items are marked open unless noted, but
none is marked fixed, even though later code clearly handles several (16 cars, online rules). Its parts:

- crash risks #1-8 (unbounded arrays, slot masks `& 15`);
- bugs #27-28;
- state outside game memory, which rollback misses, #9-15;
- nondeterminism #16-26;
- mod limits #29-39;
- minor items #40-47.

## Relevance to the TM2 PC mod

- **N12 two-PC online test (technique-port, S).** Copy two ideas: `lobby_build_id` (a hash of the whole exe) and the
  disc fingerprint (paths and sizes). Print a build hash of the patched exe and a data fingerprint (`LEVELDB\`,
  `SHELLDB1\`, `*.DPC/*.TPC`, `SINTAB.DAT`) in the diagnostic kit, and possibly on the online Esc page. DirectPlay never
  checks that both PCs run the same build. `docs/HARDENING.md:44-56` is a ready checklist of desync sources to test.
- **F3/F4 freezes online (knowledge + technique, M, medium/low confidence).** Port the freeze watchdog externally: the
  PowerShell kit reads a frame counter each second, logs `FROZEN` after 10 s and takes a dump. Copy the pacer's
  "resync, don't catch up" rule after a stall (`src/main.c:442-443`), which matters for Alt-Tab. Hypothesis for F4:
  retail code runs simulation that depends on the view (HARDENING #18-19), and OpenTM2 had to force the draw distance
  online, so a far camera on one PC may change game state on that PC only. Test it with per-frame car-state hashes on
  both PCs.
- **N4 opponent AI freeze (knowledge, M).** The wrap points AiCarDrive, AiMovementUpdate, AiFireDecide and
  AiCarShouldUpdate are where OpenTM2 gates AI. Find their PC equivalents through the rosetta work (H03) and gate those
  for "freeze" and "no driving".
- **N13/F2 difficulty (knowledge + technique).** The game's own difficulty is a single byte (easy/medium/hard) at
  settings block +36, written only after the title screen has run. AiUpdateMood, AiShouldChaseDirect and AiFireDecide
  are where aggression and fire decisions live. A 1-10 scale can sit in an INI key in the same style (H02).
- **N14 bot driver (technique-port, M-L).** The tape design (one 16-bit pad word per game step or VBlank, player 2 in
  the high half), the pad bit layout, the tick counter, `humanCarTotal`, the car-record range and the per-frame state
  hash give a blueprint. Put a tape reader and a hash logger in the exe; it is faster and more deterministic than
  sending keys (H08, H10). Whether the PC exe keeps a PS1-style pad word is unverified.
- **N15/N17/N18 levels and AI paths (knowledge).** Rosetta targets: AiFollowRouteTarget, AiNearSectionEdge,
  StartNodePick, the level file-name helpers and the world fall/warp functions. Mind the limits: 15 start points,
  pickups 32/50, 3 hills, 8+3 arenas (H04).
- **N16, D9/F6 cars (knowledge).** The car-type nibble (`type >> 4`, 16 types), 14 characters, 15/12 opponent slots and
  the 9/11/13 loop caps are probably shared with the PC code, and they are the ceilings for new car slots (H05).
- **N5 radar colours (knowledge, low-medium).** The per-player radar record (880 B) and the radar arrow prims/sprites
  are search targets for the PC radar drawing.
- **N1, D2, D10 menus (knowledge).** FIRST_RUN_SETUP lists which shell pictures the PC version has (`SHELLDB`, the car
  info screens, `CARCARDS` on PC only), and that the PC menu art is twice the PS1's resolution (note 07 has the formats).
- **D3 fullscreen, D6 text size (technique, low).** Window/borderless/exclusive with an F4 toggle, `display_mode`
  WxH@Hz and a borderless default are a reference design. `hud_size` is clamped to 50-150 %.
- **Release process (tooling; H13, QUESTIONS D2).** The mod ships a patched game exe; OpenTM2 ships none and builds from
  the player's copy. Patterns to copy:
  - validate the original `TM2.EXE` by size and hash, with plain messages;
  - patch locally and protect the user's files;
  - swap files as `.new`/`.old` with rollback;
  - keep one version string, embedded and logged first;
  - use a pack script and a local fake-server updater test.
  Improve on OpenTM2 by publishing SHA-256 sums.
- **Adopt or contribute (H12).** OpenTM2 already does auto-updates, launcher installs, issue templates with required
  logs and symbolised crash offsets. The fixes to offer upstream are the build-type order, the stale names, and the
  tag-path and leftover-file cleanups.

## Open questions

1. Which commits of PSY-Z, SDL and TM2-Decomp built v1.1.11? The archive does not record them.
2. Will OpenTM2 sign releases or publish checksums?
3. Does RecompLauncher's schema allow a folder-plus-exe-hash game check that would fit a PC-version mod? The schema
   URL was not fetched.
4. Does the PC exe throttle AI updates by camera visibility, as the PS1 does (HARDENING #18)? This is the F4
   hypothesis.
5. Does the PC exe build a PS1-style 16-bit pad word that a bot could write directly?
6. Does the 1997 PC game logic also step at 20 Hz?
7. Where does the PC version keep its difficulty byte?
8. Did OpenTM2 intend the first-configure gap in the optimisation flags?

## Task checklist for a future session

- [ ] Add a build fingerprint to the diagnostic kit: a hash of the patched exe, compared on both PCs before every N12
      test. Stretch goal: show it on the online Esc page.
- [ ] Add a data fingerprint (file names and sizes of `LEVELDB\`, `SHELLDB1\`, `CARSDB\`, `*.DPC/*.TPC`, `SINTAB.DAT`),
      like `src/main.c:525-537`.
- [ ] Publish SHA-256 sums with every kit. Have the installer verify the original `TM2.EXE` (size and hash) before
      patching, and refuse other versions with an actionable message.
- [ ] Move the installer to the protected-files plus `.new`/`.old`/rollback pattern, and clean leftovers at the next
      run.
- [ ] Add an external freeze watchdog and an exe-offset crash logger to the PowerShell test kit; use them to reproduce
      F3 and F4.
- [ ] Rosetta (H03): find the PC equivalents of AiCarDrive, AiMovementUpdate, AiFireDecide, AiCarShouldUpdate,
      AiUpdateMood and the settings-block difficulty byte (N4, N13).
- [ ] Test the F4 hypothesis: hash car records per frame on two PCs, near versus far camera; check for an AI throttle
      that depends on visibility.
- [ ] Spike N14: an in-exe tape reader, a per-step state hash and an "exit after N frames" switch (with H08).
- [ ] Design the mod's INI after `src/settings.c`: commented defaults, unknown keys ignored, missing sections appended,
      versioned migration. Cover N5, N6, N7-N10 and F2.
- [ ] Write a release script: one version source, one top folder named for the version, and a local fake-server test of
      any "new kit available" check.
- [ ] Optional: a "new kit available" notice from the GitHub releases API (notice only, or verified by SHA-256).
- [ ] If collaborating (H12): report the CMake build-type order, the stale `tm2pc.*` names, tag-name sanitising and the
      update leftovers.
- [ ] Fact-check fix: `ARCHIVE_INVENTORY.md` says 36 patches; there are 35 (33 PSY-Z and 2 SDL).
