# Tests, baselines, QA practices and performance tools (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 tests itself, and what that suggests for faster, deterministic testing of the TM2 PC mod. It covers the recorded per-frame baselines, scripted scenarios, function fixtures, the profiler, the unlock switch and the bug templates.
> Files covered: `tests/baselines/*.json` (29), `tools/perf/README.md`, `sampler.py`, `symtop.py`, `waits.py`, `tools/test/tm2pc-unlocked.bat`, `tools/recomp/test_fixtures.py`, `fixture_io.py`, `tools/recomp/runtime/fixture_runner.c`, `.github/ISSUE_TEMPLATE/bug_report.yml`, `config.yml`, `idea.yml`.
> Read for context (owned by other notes): `tools/test/compare_builds.py` (which writes and checks the baselines), `tools/test/net_lockstep.py`, `src/main.c`, `src/runtime/hle.c`, `src/ui/options.c`, `src/vplus/fixes.c`, `docs/HYBRID.md`, `docs/RUNTIME.md`, `docs/RECOMP_PROTOTYPE.md`, `docs/HARDENING.md`.

## Summary

OpenTM2's testing rests on one property: the recompiled game is deterministic. The game's emulated time moves one VBlank at a time inside its own VSync, whatever the host's speed. On top of that are five layers:

1. A whole-game regression harness. `compare_builds.py` drives 114 scripted scenarios through environment-variable hooks: menu scripts, pad scripts by VBlank, injected kills, freezes and wins, and fixed seeds. Each run writes a per-frame state log: frame, VBlank, and an FNV-1a hash of the car records.
2. 29 recorded baselines of the release ("hybrid") build, checked frame by frame, plus 64-bit hashes of the screenshots.
3. Function fixtures, which replay captured PS1 CPU states through single recompiled functions.
4. A per-call A/B sandbox with a negative control.
5. A small Windows sampling profiler.

The harness is mature in practice: its comments record false passes that were found and closed. But it is a one-developer, Windows-only, local setup:

- there is no CI;
- runs are real-time and windowed: the baseline set takes about 52 minutes in sequence;
- what it needs is not in the archive (build folders, test profiles, the disc, the capture tools).

For the TM2 PC mod, the value is the method, not the code. An in-exe test mode would make build tests repeatable, independent of window focus, and traceable to the first frame that differs. It needs four parts:

- a virtual clock;
- a fixed seed;
- scripted input at the game's own input layer;
- a per-frame state hash.

The test hooks also encode much PS1 game knowledge: car-record fields, the damage, freeze and teleport functions, route nodes and AI traces. That knowledge serves N4 and N13-N18.

## Files

| File | Lines | Role |
|---|---:|---|
| `tests/baselines/*.json` (29 files) | 41,971 (923-3,930 each) | Known-good results of the hybrid build: per-frame `frame VBlank hash` lines plus screenshot hashes |
| `tools/perf/README.md` | 19 | The profiling recipe and its 2026-11-18 finding |
| `tools/perf/sampler.py` | 73 | Suspends each thread of a process about 1,000 times a second and records RIP (and optionally stack words) |
| `tools/perf/symtop.py` | 33 | Hottest functions of the two busiest threads, by `llvm-nm` symbols |
| `tools/perf/waits.py` | 48 | What the main thread waits in, with the exe callers taken from stack words |
| `tools/test/tm2pc-unlocked.bat` | 5 | Starts the game with `TM2PC_UNLOCK_ALL=1` |
| `tools/recomp/test_fixtures.py` | 147 | Builds the fixture runner and replays every `.fix` file in parallel |
| `tools/recomp/fixture_io.py` | 50 | The `.fix` reader and writer (the `RCFX` format) |
| `tools/recomp/runtime/fixture_runner.c` | 58 | Runs one recompiled function from a captured state (linked with `runtime_stub.c`, 102 lines) |
| `.github/ISSUE_TEMPLATE/bug_report.yml` | 74 | Bug form: description, steps, version, area, Windows, controller, PC disc, log, media |
| `.github/ISSUE_TEMPLATE/config.yml`, `idea.yml` | 5, 14 | No blank issues, a link to the releases; the idea form |
| (context) `tools/test/compare_builds.py` | 554 | Scenario table, a/b compare, `--record`/`--check`, `--jobs` |

## How it works

### 1. The deterministic base

- **Emulated time.** VSync is replaced, and "emulated time advances here, one VBlank at a time" (`docs/RUNTIME.md:41`).
  - Pacing to real time (59.826 Hz, `src/runtime/runtime.h:20`) is a separate wait (`src/main.c:393-452`).
  - `--headless` skips that wait (`src/main.c:404-405`).
- **The game's step.** The game runs one step every 3 VBlanks (`docs/RUNTIME.md:78`). Every baseline confirms it: after the battle starts, each frame is exactly 3 VBlanks after the one before (apart from the pause in `pause`).
- **Headless mode.**
  - It uses the null GPU backend, which only counts draw commands and cannot take a screenshot (`capture` returns 0, `src/runtime/gpu_null.c:44`).
  - It is fast: "1,200 frames take 0.8 seconds headless" (`docs/RUNTIME.md:74`).
  - The scenario harness still runs windowed, in real time, because it compares screenshots.
- **Determinism traps OpenTM2 found and pins down:**
  - Animation code on the drawing side draws from the game's one `rand()` stream (the BIOS LCG word at `0x80009010`). It now gets a stream of its own (`src/vplus/interp.c:735-759`).
  - Retail AI updates skip "unseen" cars, so they depend on the cameras (`docs/HARDENING.md:48`).
  - With 3-4 players, the radars call `rand()` once per radar per car, so the count follows the local views (`:47`).
  - Doubles are used in distance tests (`:55`).
  - The build disables fused multiply-adds (`-ffp-contract=off`, `CMakeLists.txt:220-224`).
  - So the harness sets `TM2PC_NO_PRECISE_C` for every run and defaults every scenario to `frame_rate = original`, `draw_distance = original` and `split = top_bottom` (`compare_builds.py:268-275,347-349`). A few scenarios set their own (`one60`, `far`, `feed_side`); none of the 29 baselines does.

### 2. Driving a run without a human

| Hook | Behaviour | Where |
|---|---|---|
| `TM2PC_UI_SCRIPT` | Menu presses, one comma-separated token per step from tick 600. Each is held 3 ticks then released for 9; `-` waits; each step is logged as "script: step N x on PAGE" | `src/ui/options.c:9305-9309,9353-9385` |
| Screen scripts | `TM2PC_CARSEL_SCRIPT` and `_P2.._P4`, `TM2PC_P2_SCRIPT..P4`, `TM2PC_PAUSE_SCRIPT[_AFTER]`, `TM2PC_TMENU_SCRIPT`, `TM2PC_NET_SCRIPT`, `TM2PC_LOBBY_SCRIPT` | `options.c:11378-11380,11396,11452-11454,11955,13210,14011,14397-14398,15855` |
| `TM2PC_PAD1..4_SCRIPT` | `"V:cross+up,V2:-"` holds buttons from VBlank V to the next entry. Parsed once (re-parsing cost a third of a frame, `hle.c:120-121`) and masked into the active-low pad word | `src/runtime/hle.c:92-152,163` |
| `TM2PC_PAD_SCRIPT_BATTLE` | Counts VBlanks from each battle's start. A car that moved under 120 units in 45 VBlanks backs out for 90 VBlanks, then drives on turning for 40 (`UNSTICK_*`) | `hle.c:26-89` |
| `--tape`, `--tape-vblank` | One hex pad word per frame boundary (or per VBlank). Player 1 is the low half, in the decoded format of `8014A31C` | `src/main.c:9-13,158-172,454-469` |
| `TM2PC_SEED` | Seeds the port's own random picks (`SDL_srand`); the harness uses 7 | `options.c:10649`, `compare_builds.py:347` |
| Cheats in `test_kills()` | `TEST_KILL "P@V"`: humans 1-16 through `carApplyDamage`; computer cars 50-58 (car k is 50+k) by zeroing health `+0x5A0`, unless `_BY` credits a player. Plus `_SELF`. `TEST_FEED` (only with `TEST_KILL`), `TEST_FREEZE`, `TEST_HURT`, `TEST_WIN_EVERY`, `TEST_WARP`, `TEST_EIFFEL`, `AI_TRACE` | `src/vplus/fixes.c:2796-2975` |
| Fixed setup | `TEST_ARENA`, `TEST_P1_CAR`, `TEST_RANDOM_CAR`, `TEST_SURV_ROUND`, `UNLOCK_ALL` (the last used by `tm2pc-unlocked.bat`, not the harness); test profiles `CBTest` and `Caesar` restored after every run; the ini is built from the play build's | `compare_builds.py:63-265,268-337` |

There are about 480 `TM2PC_*` switches: grep finds 484 distinct `getenv` names in `src/`, and note 17 counts 482 in the release exe. They are read through a hash table built once, before `main`, because calling `getenv` every frame took a third of a 4-player match's main thread (`src/runtime/env_cache.h:1-4`, `env_cache.c:1-3`, `CMakeLists.txt:218-219`).

### 3. Observing: the state log and screenshots

- **The state log.** At each frame boundary (`rt_frame_boundary`, `src/main.c:271-387`), `TM2PC_STATE_LOG` hashes the following with FNV-1a 32 (basis 2166136261, prime 16777619):
  - Retail RAM `0x80187B10..0x8018D674`: the human and computer-car records (`main.c:296-301`).
    - Camera and view bytes are masked (`human_rec_state_word`, `src/vplus/cars.h:28-37`).
    - Pointers into moved arrays are mapped back to their retail addresses (`main.c:227-242`).
  - Humans 3-16 of the 16-player build (`main.c:302-307`).
  - Five 15x15 car-pair tables, with entries of 12/4/12/2/4 bytes, at `0x8018D674`, `0x8018E100`, `0x8018E484`, `0x8018EF10` and `0x8018F0D4` (`main.c:308-317`).
  - Each line is `frame VBlank hash` (`main.c:336`).
- **Variants:**
  - `STATE_FULL` hashes all guest RAM except the noisy ranges: the sound instance pool, libspu, the stack bottom, and one function the source build compiles differently (`main.c:318-335`).
  - `STATE_BLOCKS` adds 128 hashes of 64 KB each (`:337-342`).
  - `STATE_WORDS` writes the hashed words by address, for line diffs (`:344-368`).
  - `STATE_DUMP` saves RAM at frame N (`:369-374`).
  - `WATCH8` logs each change of one byte (`:276-284`).
- **The rand seed is not hashed.** The comments say "the random state" (`main.c:289`, `docs/HYBRID.md:38`), but the default hash does not include the BIOS seed at `0x80009010`. A `rand()` divergence shows up only once it changes a car.
- **Screenshots.**
  - `--shots "3600v,..."` takes a screenshot at a VBlank; a plain number means a frame boundary (`main.c:734-741`).
  - The file is `vblank-NNNNN.bmp` (`frame-NNNNN.bmp` at a frame boundary), plus a `-vram.bmp` dump unless `TM2PC_SHOT_NO_VRAM` is set (`main.c:174-184`, `:397-399`, `:376-378`).
  - The capture is the frame as rendered, at the internal resolution (`third_party/patches/psyz-03-capture-scaled.patch`).
  - `TM2PC_LIVE_SHOT=N` rewrites `live.bmp` every N seconds, which can be watched while the PC is locked (`main.c:186-225`).
- **Self-describing logs.** Every log carries:
  - the version (`main.c:763`);
  - the video settings (`:783-793`);
  - a disc fingerprint (`:525-536`);
  - a crash report with exe offsets and stack return addresses (`:39-59`);
  - a freeze watchdog line after 10 s with no frame (`:623-644`);
  - "frame time" lines for slow VBlanks (`src/runtime/hle.c:224-238`).

### 4. Comparing: a/b runs and baselines

- **`run()`** (`compare_builds.py:340-363`):
  1. Starts from a fresh folder, ini and profiles.
  2. Sets the environment: dummy SDL audio, no window activation, seed 7, a state log, `NO_PRECISE_C`, `NO_STATS_ASK` and `RUMBLE_LOG`.
  3. Starts the exe with `--shot-dir` and `--shots`, then kills it at the scenario's wall-clock time limit.
  4. Restores the fixtures.
- **`compare()`** (a/b, `:366-387`) requires all of these:
  - the same VBlank and hash on every frame;
  - the same start;
  - equal lengths;
  - the first screenshots equal byte for byte;
  - no `runtime:` or `game called exit` lines in the log.
- **`--record` / `--check`** (`:390-421,527-541`):
  - `result_of` keeps `frame VBlank hash`, plus `sha256[:16]` of each `vblank-*[0-9].bmp`, so VRAM dumps are excluded. It drops a last line cut off mid-write (`:399-406`).
  - `baseline_check` compares the frames both runs have. It fails if the run has under half the baseline's frames (a boot crash once passed with 0 frames, `:414-416`), and it names the screenshots that differ.
- **`--jobs N`** (`:457-499`):
  - Scenarios are split longest first, each to the least-loaded worker.
  - Each worker gets its own dev folder, synced by size and mtime, with files deleted when the source no longer has them (a stale test mod once changed one result, `:424-454`).
- **The two-instance variant.** In `net_lockstep.py`, a host and a joiner on one PC (UDP over the loopback address) compare their logs from the battle's first frame (`:35-39,67-75`).

### 5. The 29 baselines

Format: `{"frames": ["0 907 68c9464c", ...], "shots": {"vblank-03600.bmp": "3f088f920a93e9bf"}}`, written with `indent=0` (`compare_builds.py:537`). The set is named in `BASELINE_SET` (`:394-396`). The baselines were recorded after the last check against the plain build, which was equal at 11 cars or fewer (`:390-392`).

| Group | Baselines | What they pin |
|---|---|---|
| 1 player | `one`, `pause`, `surv_boss`, `align1` | Firing; pause and resume; Survival round 10 with Dark Tooth; TM:Black HUD alignment |
| 2-player Challenge | `two`, `mirrors`, `lives`, `teams`, `kills`, `feed`, `feed2`, `dm_suicide`, `jugg_suicide`, `koth`, `interp_killcam`, `spect_hud2`, `surv2`, `jugg_car`, `jugg_end` | HUD styles and mirrors, lives, teams (AI vs AI), scheduled kills and the kill feed, suicides, KOTH, the kill cam with interpolation, spectating, co-op Survival, a forced Juggernaut to the end of the match |
| 16 cars | `sixteen`, `sixteen_a3`, `sixteen_a8`, `sixteen_same`, `sixteen_twister`, `sixteen_slam`, `sixteen_teams` | 14 opponents; arenas 3 and 8; one car type; 16 Twisters or 16 Mr. Slams; 4 teams |
| 3-4 players | `three`, `spect_hud4`, `surv4` | 3-player co-op; 4-player spectating HUD; 4-player Survival from round 9 |

My own parse of all 29 files (read as data, nothing run) found:

- **Size and menus.**
  - Runs are 916-3,923 frames long, with 0-4 screenshots each (`jugg_end` has none).
  - Every menu frame has the same hash, `68c9464c`, because the car records do not change in the menus.
  - The menus log one frame per VBlank. The 2-player path has two loading gaps of about 92 VBlanks.
- **When the battle starts.** The first changed hash, that is, the battle start, comes at:
  - VBlank 1107 on the 1-player menu path;
  - 1773 for the 2-player Challenge;
  - 1751 and 1815 for arenas 3 and 8;
  - 1323 for the 4-player Challenge;
  - 2390 for `three` and 2415 for `surv4`.
- **Pause.** `pause.json` has one 65-VBlank gap, where it is paused.
- **Interpolation does not change the game state.** `interp_killcam` equals `teams` frame for frame. `feed` also equals `two`, but only because its hook never fired (see Slips), so it is no evidence about the kill feed.
- **Mirrors do change it.** `mirrors` parts from `two` at frame 461 (VBlank 2286). This fits the camera-dependent AI throttle (`HARDENING.md:48`), but the cause is not proven.
- **Kills land on time.** A scheduled kill shows at the first frame boundary at or after its VBlank: `@2600` appears at VBlank 2601 in `dm_suicide` and `spect_hud2`, and `@3000` appears at 3000 in `kills` and `feed2`.

### 6. Function fixtures

- **The `.fix` format** (`fixture_io.py:1-8`):
  - the magic `RCFX`, then version 1, the function, the frame and an interrupted flag;
  - the entry state: 34 CPU words (r0-r31, hi, lo), 64 GTE words, 1 KB scratchpad, then the 2 MB RAM, zlib-compressed;
  - the exit state, the same, except that its RAM is stored as entry XOR exit.
- **The runner.**
  - `fixture_runner.c` loads one state, calls `rc_call(func)` and writes the result. Its exit code is 2 when the stub runtime saw an unexpected event (`fixture_runner.c:1-8,42,57`).
  - The stub provides the dispatch, and BIOS `rand`/`srand` on the seed word, `memcpy`/`memset`, string functions, `abs`, `printf` and `puts`. It logs everything else as unexpected (`runtime_stub.c:9-80`).
- **The checks** (`test_fixtures.py:76-110`):
  - Strict: all RAM, the scratchpad, `v0` and the preserved registers s0-s7, gp, sp, fp, ra (`STRICT_REGS`, `:35`).
  - Reported only: the other registers.
  - A run times out after 10 s, which usually means the function waits for hardware (`:84-89`).
- **Results.** 655 captured, 633 pass, 0 fail, 18 time out, 4 interrupted. With the GTE, 310 of 310 clean fixtures pass (`docs/RECOMP_PROTOTYPE.md:32-51`).
- **Capture is not in the archive.** The capture used DuckStation's debugger interface, which must first be asked for its target description to report the GTE registers (`:51`). That harness and `capture_fixtures.py` are missing (`:66-67`).
- **Possible bit-rot.** See note 02 (a symbol the stub lacks).

### 7. Performance tools

- **Measuring.**
  - `TM2PC_BENCH=V0,V1[,p]` logs "bench: N VBlanks in S s" between two VBlanks, unpaced unless `p` is given (`main.c:406-428`).
  - `TM2PC_FRAME_TIMES=ms` splits each slow VBlank into the game's code, the drawing lists, the GPU's VBlank, the port's work and pacing (`hle.c:224-238`).
  - `TM2PC_TEST_SLOW_MS` imitates a slower PC (`main.c:436-440`).
- **`sampler.py`.**
  - It opens the threads with suspend, get-context and query rights.
  - It reads the x64 `CONTEXT`: flags `0x100001` at +0x30, RIP at +0xF8, RSP at +0x98. It writes `tid module rva` lines; with `all`, and always in `ucrtbase.dll`, it adds 128 stack words (`sampler.py:44-68`).
- **`symtop.py` and `waits.py`.** They name the exe offsets with `llvm-nm` against the image base `0x140000000` (`symtop.py:5-14`, `waits.py:13-16`).
- **The finding.** The tools found that PSY-Z cycled its vertex buffers on every flush, and SDL's D3D12 backend then searched a growing list. That cost about a third of the main thread at the farthest draw distance, fixed by `psyz-26-vertex-ring.patch` (`tools/perf/README.md:17-19`).

### 8. The unlock switch and the issue templates

- **`tm2pc-unlocked.bat`.** It sets `TM2PC_UNLOCK_ALL=1` and starts `tm2pc.exe` (`:4-5`).
  - `shared_count()` then reports every character as unlocked, which offers every driver, Dark Tooth and the secret arenas. Nothing is written to the profile (`src/profile/profile.c:86-90`).
  - `tm2pc.exe` is now a launcher. It passes the environment on to `OpenTM2.exe` (`src/runtime/stub_main.c:16-22`).
- **The bug form** asks for:
  - what happened and the steps;
  - the version (required);
  - the area (Setup, Menus, Tournament, Challenge, Survival, Online/LAN, Split-screen, Mods, Other);
  - the Windows version;
  - the controller;
  - "Did you use the PC version disc in setup?";
  - the log (required);
  - media (`bug_report.yml:5-74`).
- **`config.yml`** turns blank issues off and links to the latest release.

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Per-frame state log | FNV-1a of car records and pair tables per frame, plus full, block, word and dump variants | `src/main.c:289-375` | shipped (test builds and release exe) |
| Scenario harness | 114 scenarios (98 named, 16 generated; `tour` defined twice); a/b compare | `compare_builds.py:63-265,366-387` | shipped (dev only) |
| Baselines | `--record` and `--check` of 29 scenarios, prefix compare, too-few-frames guard, screenshot hashes | `compare_builds.py:390-421` | shipped (dev only) |
| Parallel jobs | N dev folders, longest-first scheduling | `compare_builds.py:424-499` | shipped |
| Menu, pad and screen scripts | Fixed-timing menu steps; VBlank-indexed pads for 4 players; unstick routine | `options.c:9305-9385`, `hle.c:26-152` | shipped |
| Input tapes | Per frame or per VBlank pad words | `main.c:158-172,454-469` | shipped |
| Test cheats | Kill, freeze, hurt, win-every, warp, Eiffel fall, AI trace, fire-request counter | `fixes.c:2796-2975`, `secret_routes.c:126-140` | shipped (no online gate found; see Maintenance cost) |
| Function fixtures | Entry/exit state replay of single functions | `test_fixtures.py`, `fixture_runner.c` | partial (capture tools absent) |
| Two-instance lockstep test | Host and joiner on one PC, logs compared | `tools/test/net_lockstep.py` | shipped (dev) |
| Crash, freeze and slow-frame logs | Exe offsets and stack; 10 s watchdog; frame-time split | `main.c:39-59,623-644`, `hle.c:224-238` | shipped |
| Sampling profiler | Thread sampling, symbols, wait chains | `tools/perf/*` | experimental (worked once, documented) |
| Unlock-all switch | Every driver and secret arena, profile untouched | `tm2pc-unlocked.bat`, `profile.c:86-90` | shipped |
| Issue forms | Bug and idea templates | `.github/ISSUE_TEMPLATE/*` | shipped (log name stale) |

## Game knowledge harvested

All addresses are retail PS1 addresses (SCUS-94306). The PC exe differs (see Relevance).

- **Car records.** `humanCars` `0x80187B10`, `0x814` bytes each; computer cars `0x80188B5C`, `0x854` each (`src/vplus/cars.h:23-38`, `src/runtime/rebase_table.h:16`). Camera and view bytes `+0x006..7`, `+0x00C..+0x08F` and `+0x10C..+0x113` are not game state (`cars.h:28-37`).
- **Human fields used by the test hooks** (`fixes.c:2825-2826,2898-2901,2943-2969`, `hle.c:56-64`):

  | Offset | Field |
  |---|---|
  | `+0x004` | car id |
  | `+0x090` | object |
  | `+0x09C` | wreck flag |
  | `+0x0A9` | frozen |
  | `+0x166` | freeze countdown (300) |
  | `+0x168` | frozen by a missile |
  | `+0x186` | max HP |
  | `+0x1F0` | health |
  | `+0x6FC` | x, y, z position |

- **Computer-car fields** (`fixes.c:2859,2868-2884,2907-2910`, `secret_routes.c:129`, `fixes.c:4807`):

  | Offset | Field |
  |---|---|
  | `+0x030` | object |
  | `+0x079` | frozen |
  | `+0x462`, `+0x464`, `+0x466` | route nodes (previous, current, next) |
  | `+0x46A` | section |
  | `+0x4FC` | stats: top speed `+0x52`, acceleration `+0xAC`, max HP `+0x3A`, mass `+0x7A` |
  | `+0x501` | wreck state (4: broken up) |
  | `+0x516`, `+0x518` | freeze countdown, frozen by a missile |
  | `+0x5A0` | health (0: `aiCarDamageUpdate` destroys the car) |
  | `+0x73C` | position |
  | `+0x808` | weapons; fire chance at `+0x808+0x0A` |
  | `+0x82E` | weapon cooldown |

- **Globals.**
  - `humanCarTotal` `0x80181014`, computer-car count `0x8018101C`, `aiCarTargets` `0x801879FC` (-1: the nearest player) (`fixes.c:2838,2841,2872`; `main.c:303`).
  - The level is at `0x8016475C+0x18` (`src/vplus/secret_routes.c:72`).
  - Route nodes `aiRouteNodes` at `0x801B1DE8`, 24 bytes each: x and y s32, z s16 at +8, link count s8 at +22. The node count is at `0x80180AD8`; start-point node ids at `0x801B2B28` (s16[15]) and their taken flags at `0x801B2B46` (`fixes.c:389-392,465-471`).
- **Functions.**
  - `carApplyDamage` `0x800E5628` takes (victim object id, amount, direction, type, attacker id) (`fixes.c:2850,2961-2969,3009-3012,3052-3053`). Type 0 is a quiet wreck and type 1 a weapon's death; attacker -1 means none. A human's object id is h+1 for h < 7, 9 for h = 7, and h+3 above that; computer car k is 50+k.
  - The freeze "ice" `0x80124C00`, `worldWarpStart` `0x8011566C`, `eiffelTowerStartFall` `0x800D6710` (`fixes.c:2806,2813,2901`).
  - `worldGroundHeightAt` `0x800EF340`, which drives the heightmap grid (`fixes.c:1538-1547`).
  - `aiMovementUpdate` `0x800E8F38` (`secret_routes.c:131`), `aiCarShouldUpdate` `0x8011B7D8` (`src/overrides.json:79`), the spawn pick `0x800F636C` (`fixes.c:462`).
  - The feat hooks wrap launch `0x801052BC`, weapon hit `0x800DC65C`, destroyed `0x8011BE10` and pickup `0x8010AFC8` (`overrides.json:23-37`).
- **Random numbers.**
  - BIOS `rand`: `seed = seed*0x41C64E6D + 0x3039`, which returns `(seed>>16)&0x7FFF`, with the seed at `0x80009010` (`src/runtime/bios.c:103-115`).
  - The animations draw from it: `0x80151BC4`, `0x80151CB8`, `0x80151DF4` (`interp.c:741-759`).
- **Timing.**
  - The frame limiter `0x800D1628` waits for 3 fields, at a cap of 20 fps (`RUNTIME.md:78`).
  - The game's tick word, logged per frame, is at `0x8017EBF8` (`main.c:285-287`).
- **Pads.** The tape word is the raw pad halfword inverted and byte-swapped: bit 0 is L2 and bit 15 is Left (`main.c:164-170`).
- **PC `.TPC` files** are TIM packs with RGB colours (`tools/test/asset_check.py:39`, `tools/disc/tim.py:3-14`; see note 07).

## Quality, maturity and risks

- **Strong practices.**
  - Negative controls: `TM2PC_AB_BREAK` spoils results on purpose (`src/runtime/abcheck.c:85-87`), and a "neither" run differed from frame 231 (`docs/HYBRID.md:98-101`).
  - Guards against false passes (`compare_builds.py:414-416`; `HYBRID.md:153-154`).
  - The first differing frame is reported.
  - Logs describe themselves.
- **Not runnable from the archive.**
  - It needs `build/port-dev` with both exes, `build/test-fixtures` (the CBTest and Caesar profiles), the play build's ini, a PS1 disc and Windows.
  - Fixture capture is absent.
  - There is no CI: `.github` holds templates only.
- **Slow and machine-bound.**
  - Runs are real-time with wall-clock time limits: 3,130 s, about 52 min, for the baseline set in sequence.
  - Screenshot hashes depend on the GPU, the driver and the inherited resolution setting. Only the state lines are portable.
  - I could not check whether these baselines still pass on v1.1.11.
- **Slips found in this slice.**
  - The `tour` key is defined twice (`compare_builds.py:107,227`; also in note 03).
  - The `feed` scenario sets `TM2PC_TEST_FEED` without `TEST_KILL`, so it tests nothing beyond `two`: their frames are identical (`fixes.c:2940-2954`).
  - The `secret` scenario sets `TM2PC_AI_DEBUG`, which nothing in `src/` reads (`compare_builds.py:137`).
  - The a/b `compare()` still demands equal lengths and has no cut-line fix, so it may flake.
  - `symtop.py` ignores 4-field lines (every `ucrtbase` or `all` sample, `symtop.py:17-19`) and names only modules called `tm2pc*` (`:21`), so the release `OpenTM2.exe` would need a rename.
  - The bug form asks for `tm2pc.log` and `tm2pc-prev.log`, but the game writes `OpenTM2.log` and `OpenTM2-prev.log` (`bug_report.yml:66-67`, `src/main.c:607-611`).
  - The docs say 8 MB of RAM; the code uses 16 MB (`psx_cpu.h:66`).
- **Maintenance cost.**
  - When a balance change is intended, old baselines need a rules switch (`TM2PC_TEST_PRE42`, `src/vplus/vplus.c:311`) or a re-record.
  - The test hooks change gameplay. An open audit item says to disable them online (`HARDENING.md:4,83`), but `test_kills()` runs with no online check (`fixes.c:3190`), and `TEST_WARP` and `TEST_EIFFEL` are meant to run alike on every machine for online desync tests (`fixes.c:2799-2815`).

## Relevance to the TM2 PC mod

The mod's build test today sends keys with SendInput, reads process memory (writing only documented DEBUG bytes), and takes screenshots. A build takes about 2-2.5 hours from spec to release when it passes first time, and builds average 1.8 fix rounds. OpenTM2 suggests moving the driver and the observer inside the game.

- **Build-chain testing (all items; handoff H08). Technique to port.** A test-mode patch, gated by one switch read once at start (the `env_cache` lesson), would provide:
  - a script of inputs by game frame, applied at the game's input-read function instead of SendInput, so it does not depend on window focus and works when the PC is locked;
  - a fixed `rand` seed;
  - a fixed tick per frame;
  - a per-frame `frame tick hash` log of the car records;
  - the same baseline JSON and prefix check, with a guard for too few frames.

  On the PC side, the rosetta pilots found:
  - `rand()` at `0x4899C2`, seeded from the clock at battle start ([pilot 05](../rosetta/05-radar-views-hud.md) F1; [pilot 02](../rosetta/02-ai-and-difficulty.md));
  - human records of `0x898` bytes from `0x5030A8`, and AI records of `0x880` bytes at `0xE2110C` in the x97n kit ([pilot 02](../rosetta/02-ai-and-difficulty.md) F14; [pilot 08](../rosetta/08-players-cars-and-match-rules.md) F1-F2);
  - the mood clock adds the frame's ticks ([pilot 02](../rosetta/02-ai-and-difficulty.md) F9).

  So the hash and the fixed timestep are within reach. A failing run would then name the first differing frame. This should cut both the test time and the number of fix rounds; that is an estimate, not a measurement.
- **N14 (technique and knowledge).** OpenTM2 has no bot that plays like a human. It has:
  - VBlank pad scripts;
  - a stuck-recovery three-point turn (`hle.c:26-89`);
  - kill and win cheats;
  - an AI trace (place, section, route nodes, health, target) (`fixes.c:2862-2886`);
  - a fire-request counter (`secret_routes.c:126-140`).

  The metrics should come from in-game hooks on the PC equivalents of `carApplyDamage` and "destroyed", not from polling.
- **N13/F2 (technique and knowledge).** A difficulty sweep needs A/B runs that differ only in the setting: the same seed, the same frame rate and camera settings, and the same scripts. Watch for per-frame `rand()` consumers: on the PC the radar's `rand()%5` runs in the world update, once per frame for each pair of cars 400 or more apart in height, and pilot 05 found no battle draw code that reaches `rand()` ([pilot 05](../rosetta/05-radar-views-hud.md) F17). So the 60/120/240 fps modes change the stream only if they run the world update more often. That is unverified.
- **N4 (technique).** "Freeze" is proven when the hash of the AI records stays constant across frames while the hash of the human records changes. OpenTM2's freeze writes (`fixes.c:2887-2918`) and its `aiCarShouldUpdate` gate are leads.
- **N12/F1/F3/F4 (technique).**
  - Two copies on one PC, with their logs compared from the battle start (`net_lockstep.py`), is the model for a two-instance DirectPlay test. Whether DirectPlay allows two copies on one PC is unknown.
  - A freeze watchdog that logs the registers, and scripted window changes (`TM2PC_TEST_RESIZE`, `src/runtime/gpu_psyz.c:433-437`), would help reproduce the Alt-Tab and far-view freezes.
  - The lag, loss and cut injection (`src/net/game_tm2.c:1086-1088,1285-1287`) has a PC analogue in a local proxy.
- **N1/D2/D6/N5/N6/D11 (technique).** Once the game state is deterministic, screenshots at fixed frames become pixel-exact visual regression checks. Two shortcuts help:
  - a "win every N" cheat that reaches the results screens fast;
  - a "draw one screen and exit" mode (`--ui-shot`, `main.c:814-823`) for front-end text.
- **N15/N17/N18 (technique).** Route-node dumps, arena extents, a heightmap sampled from the ground-height function, and spawn traces (`fixes.c:465-471,1525-1547,6819-6826`) are a ready list of probes to recreate on the PC.
- **The frame-rate code (tooling).**
  - The sampler works on any process, but the PC exe is 32-bit. It needs `Wow64GetThreadContext` (Eip `0xB8`, Esp `0xC4`) and `TH32CS_SNAPMODULE32`, and names come from our disassembly instead of `llvm-nm`.
  - A frame-time split log is cheap to add.
- **Bug reports (tooling).** Copy the form: the version, the mode, Windows, the controller, a required log, and the previous log after a crash. Make the mod's log print its version and settings at start.
- **Adopt or contribute (adopt-opentm2).** Adopting OpenTM2 would bring this harness and its headless speed (1,200 frames in 0.8 s), once the missing build folders and test profiles are recreated.

## Open questions

1. Which time sources does the PC exe use for its frame step (`timeGetTime`, `QueryPerformanceCounter`, ticks at `0x4931D4`)? Can one patch freeze them into a fixed step?
2. Does any PC battle code call `rand()` once per drawn frame (pilot 05 found none in the draw path; the radar's calls run in the world update)? Does the mod's 60/120/240 fps code multiply those calls?
3. Can two instances of the PC exe run on one PC (DirectPlay, DirectDraw exclusive mode, a single-instance mutex)?
4. What causes `mirrors` to part from `two` at frame 461? Does the PC exe have the same camera-dependent AI update, given that pilot 05 says the PC AI gate does not read the camera?
5. Are the 29 baselines still valid for v1.1.11's balance changes (`BALANCE_CHANGES.md`)?
6. Which bytes of the PC human record are camera or view state, to mask them the way `human_rec_state_word` does?
7. Can a no-draw test mode run the PC simulation faster than real time without changing it?

## Task checklist for a future session

- [ ] **1. Confirm the PC test-mode hooks.** With the rosetta tools, find the input-read function, the `srand` call at battle start, the frame tick source (`0x4931D4`), and the human and AI record arrays (pilots 02 and 05). Record each address with a disassembly excerpt.
- [ ] **2. Specify the switch.** One switch (an env var or `TESTMODE.INI`), read once at start. Inputs: a fixed seed, a fixed tick, a script file, and a log path.
- [ ] **3. Build the state log.** Write `frame tick hash` per game frame, with FNV-1a 32 over every human and AI record. Mask the camera bytes, which needs Q6.
  - Accept: two runs of the same build give identical logs.
- [ ] **4. Add scripted input.**
  - Frame-indexed pad entries `F:cross+up,F2:-`.
  - Menu steps held 3 and released 9 ticks.
  - Accept: a scripted 2-player battle starts on the same frame in 5 of 5 runs.
- [ ] **5. Add the cheats.** Kill car N at frame F (the PC `carApplyDamage` equivalent), freeze an AI car, set health, and destroy all AI every N frames.
- [ ] **6. Write the harness.** Port `compare_builds.py`'s shape:
  - a scenario table with time limits;
  - `--record` and `--check`;
  - prefix compare;
  - fail under 50% of the frames;
  - the first differing frame;
  - `sha256[:16]` screenshot hashes;
  - `--jobs` in copied folders, if Q3 allows.
- [ ] **7. Add negative controls.** A switch that spoils one record on purpose must make the check fail. Avoid scenarios that test nothing, as `feed` does.
- [ ] **8. Add diagnostics.** An unhandled-exception logger (exe offsets and stack), a 10 s freeze watchdog, and the version and settings lines at start.
- [ ] **9. Visual checks.** Screenshots at fixed frames for N1, D2, N5, N6 and D11, and a results-screen route through "win every N".
- [ ] **10. Port the profiler.** Adapt `sampler.py` for WOW64 and map the samples to our function names. Profile the 120/240 fps builds.
- [ ] **11. Build on it.** An N14 bot (scripts plus stuck recovery plus metrics from damage and destroyed hooks) and the N4 freeze proof (AI hash constant).
- [ ] **12. Try a two-instance N12 run** on one PC, with the logs compared from the battle start.
- [ ] **13. Fix the bug template.** Write the mod's own (log names, version, mode, Windows version, controller).
