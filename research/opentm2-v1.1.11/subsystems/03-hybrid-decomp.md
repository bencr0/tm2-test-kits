# Hybrid build: TM2-Decomp C plus OpenTM2 port hooks (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2's release ("hybrid") build is made from the TM2 decompilation's C plus OpenTM2's own overlay, what the overlay changes in the game, the game knowledge it encodes, and a tree-wide catalogue of "decomp requests". Files covered (all read fully): `decomp/README.md`, `decomp/files/include/semantic/port_hooks.h`, `decomp/files/src/port/port_ai.c`, `port_radar.c`, `port_views.c`, `decomp/patches/0001-port-hooks.patch`, `docs/HYBRID.md`, `tools/decomp/wc.py`, `tools/decomp/publish.py`, `tools/test/compare_builds.py`, `tools/test/changed_sites.py`. Context read to interpret them (owned by other slices): `src/vplus/port_config.c`, `src/runtime/addrmap.c`, `src/runtime/abcheck.c`, `tools/recomp/recompile.py` (port parts), `tools/recomp/rebase_arrays.tsv`, `tools/test/check_addresses.py`, and the host functions the overlay replaced in `src/vplus/fixes.c` / `four.c`.

All addresses below are PS1 retail (`SCUS_943.06`) addresses unless stated. None of them has been verified against the 1997 PC executable.

## Summary

The hybrid is OpenTM2's play build since 2026-10-11 (`docs/HYBRID.md:206-210`). Instead of recompiling the retail PS1 executable, it recompiles an executable that the TM2-Decomp project builds from its own C source. That source is essentially a full matching decompilation: 1947 of 1948 functions compile to retail's bytes (`docs/HYBRID.md:54-55`). OpenTM2 adds a small overlay. It has three new C units (247 lines), a 64-byte settings block and a 486-line patch to 20 decomp files (18 C units, one config table, one build tool). Changes to the game's C are meant to sit under `#ifdef TM2_PORT_HOOKS` (`decomp/README.md:9-10`); the Dark Tooth hunk is gated by `PORT_BOSS_ANYWHERE` (0 without it) instead, and the `fxSpritesDraw` hunk is not guarded at all (patch lines 248-263, 398-434). Most of OpenTM2's larger game changes (16 cars, Dark Tooth anywhere, balance, rollback, far distance) live upstream in the decomp as 32 further `TM2_PORT_*` defines, all but `TM2_PORT_HUMANS=16` tagged with a numbered "decomp request" (`tools/decomp/wc.py:167-196`). The verification is unusually strong. Builds are compared frame by frame with RAM state hashes and byte-exact screenshots, single functions are A/B-checked in a sandbox, and negative controls back the A/B check (`TM2PC_AB_BREAK`) and the first overlay changes (rule-off runs) (`docs/HYBRID.md:35-49,98-101`, `src/runtime/abcheck.c:1-16,85-87`, `decomp/README.md:31-32`). For the TM2 PC mod, the overlay itself is not reusable code (different executable, different CPU). Its value is knowledge: the PS1 names, addresses and record layouts of the AI update gate, AI aiming, radar plotting, camera and split-view code. It also shows that the PS1 game's simulation depends on what each machine draws, which is a concrete lead for F4/N12. The biggest research gain would come from fetching TM2-Decomp itself. It is an empty submodule in this archive, and GitHub access to it was not enabled for this session.

## Files

| File | Lines | Role |
|---|---:|---|
| `decomp/README.md` | 39 | Overlay layout, `wc.py` usage, table of the 9 changes with what each replaced and how it was checked |
| `decomp/files/include/semantic/port_hooks.h` | 71 | `struct TM2PortConfig` (64 B), port function prototypes, high-RAM layout (`PORT_*`), `PORT_PRECISE_PUT` subpixel ring |
| `decomp/files/src/port/port_ai.c` | 67 | `portAiAim`: AI-vs-AI aimed-shot target choice |
| `decomp/files/src/port/port_radar.c` | 56 | `portRadarPlot`: radars of players 3-4 with the game's 1-in-5 rule |
| `decomp/files/src/port/port_views.c` | 124 | `portViewBuffersInit`, `portViewsDraw`, `portViewsPresent`: split screen views 2..N |
| `decomp/patches/0001-port-hooks.patch` | 486 | Changes to decomp files (camera, AI update, aiming, Dark Tooth anywhere, view table rows 9-12, main loop, sprite subpixels, build cache) |
| `docs/HYBRID.md` | 233 | Design decision, build matrix, checks, pilot results, solved bugs, roadmap |
| `tools/decomp/wc.py` | 262 | `sync` / `build` / `diff` of the decomp working copy; the list of decomp port defines |
| `tools/decomp/publish.py` | 36 | Publishes `TM2_SOURCE_PORT.EXE` + `.json` + maps for OpenTM2's CMake |
| `tools/test/compare_builds.py` | 554 | 114 scripted scenarios (98 named + 16 generated) run on two builds; state log + screenshot compare; baselines; parallel jobs |
| `tools/test/changed_sites.py` | 37 | Flags return-address matches that fall inside functions the overlay changed |

## How it works

**Build chain.** The decomp checkout (`references/TM2-Decomp`) is read-only. `wc.py sync` copies its `bin config include src tools split reference` folders and its manifest files into `build/decomp-wc` (`tools/decomp/wc.py:28-31,73-114`). It links the toolchain by a Windows junction (`mklink /J`, line 83) and copies the objects of the decomp's newest finished build (`work/build-*` with `source_reloc_e0/report.json`, lines 40-44). Then it applies `decomp/files` and the patch. When a hunk no longer applies, it does a three-way `git merge-file` against the decomp commit the patch was made on (`BASE_REV`). Line endings are normalised because the decomp's files are CRLF (lines 117-164; `docs/HYBRID.md:211-214`). `wc.py build` runs the decomp's `tools/build_source_only.py --relocatable --sdk-from-lib --port-variant` with `TM2_PORT_HOOKS`, `TM2_PORT_FAR_LOD`, the `PORT_DEFINES` list and one `--port-unit` per `src/port/*.c` (lines 199-213). It then runs the decomp's own proof against the E0 build (`verify_reloc.py --e0`, skipped with `--quick`), publishes, and writes `rollback_regions.tsv` (lines 214-223). The patch adds a compile cache keyed by preprocessed source, recipe, defines and tool hashes (`work/pv_cache`, patch lines 463-481). A build takes ~45 s, or ~4.5 min after a sync (`decomp/README.md:14-16`). `wc.py diff` writes the patch back against the synced `.base` copy (lines 226-258).

**Outputs.** `publish.py` copies `TM2_SOURCE.EXE` to `TM2_SOURCE_PORT.EXE` along with `addrmap.tsv`, `symbols.tsv`, `pointer_slots.tsv`, `functions.tsv`, `jumptables.tsv`, `*_ida.tsv`, `recomp_inventory.json` and `port_{data,text,rodata}.bin`. It writes `TM2_SOURCE_PORT.json` (schema `tm2-source-port-v1`) with the sha256, defines, limits, port sections, port arrays (with addresses from `symbols.tsv`) and `changed_functions` (retail VA, name, unit, size delta) (`tools/decomp/publish.py:14-35`). OpenTM2's CMake takes `TM2_EXE`, `TM2_ADDRMAP`, `TM2_INVENTORY` and `TM2_PORT_JSON` from there (`docs/HYBRID.md:26-27`, `decomp/README.md:20-21`).

**Address layer.** The host code names game code and data by retail address. In a build at a new layout, `GA(retail)` maps through the generated `rc_addrmap` table (binary search plus a 1,024-entry cache), and `gr()` maps back (`src/runtime/addrmap.c:13-58`). The recompiler flattens `addrmap.tsv`: "port" rows (arrays the variant enlarged and moved) are split out of the data rows around them. Rewritten functions (`code_entry`) only map over the shorter of the old and new size (`tools/recomp/recompile.py:318-340`). Wrapped originals are always named `F_<retail>_orig` (lines 354-355). The build boots from its own embedded image and loads its port sections (`docs/HYBRID.md:29-33`). The recompiler also turns port arrays into constants: `rc_port_config`, `rc_view_mode_rows` (rows = size/96), `rc_ai_cars_max` (size/0x854), `rc_hud_radar_bytes`, `rc_car_pair_stride`, `rc_projectile_count` and `rc_shield_count` (`tools/recomp/recompile.py:456-565`).

**Settings bridge.** `portConfig` is a 64-byte `.port_bss` block (`port_hooks.h:15-31`; patch lines 8, 165-168). Its fields are `ai_vs_ai` +0x00, `humans` +0x01 (3 or 4, else 0), `left` +0x02, `radar_solid` +0x03, `boss_anywhere` +0x04, `precise` +0x05, `teams` +0x06, `team_human[4]` +0x07, `team_ai[16]` +0x0B and `team_human_more[12]` +0x1B. The host fills it at every frame boundary and again whenever a setting changes mid-frame (`src/vplus/port_config.c:28,102-123`; `docs/HYBRID.md:141-143`). In other builds `rc_port_config` is 0 and the host's own wraps do the same work. `TM2PC_NO_PORT_CONFIG=1` forces the wraps, which is how the C is compared with the wrap (`port_config.c:19-24`).

**Hooks in the game's C** (patch line refs):
- `aiCarShouldUpdate` (8011B7D8, in `fx_explosions.c`): with `ai_vs_ai`, it returns `aiCars[i].wreck_state != 4`, so every live car drives whether or not it is near a human (lines 113-120).
- `weaponFindTargetAhead` (80109F94) and `weaponFindTargetBehind` (8010A2AC) call `portAiAim(owner, out, MODE)` first (lines 339-371).
- `aiCarsCountRemaining` (8011C248): Dark Tooth's two-stage fight on any arena (lines 244-263).
- `viewCarCameraUpdate` (80102BE8): a guard for views 3-4 that were never made, and `viewSplitScreenMode` temporarily set to the view's shape so the chase offsets fit a half or quarter (lines 38-66).
- `viewSetFollowObj` (80156344): sky-dome copies for views 3-4 (lines 321-336).
- `rtMainLoop`: the view-2 code is replaced by `portViewsDraw()` and the split display by `portViewsPresent()` (lines 194-230).
- `shellInitMachine` (80128B74): ends with `portViewBuffersInit()` (lines 303-309).
- `streaksDraw` (800D8230): `weaponDropsUpdate` and `weaponFlameUpdate` tick only for views 0-1 (lines 270-282).
- `fxSpritesDraw` (80110BE4): 1/16-pixel corners pushed to `PORT_PRECISE_RING` (lines 394-434).
- `viewModeTable`: rows 9-12, the quarter views (lines 131-157).

Eight files' hunks only add `#include "semantic/port_hooks.h"` (bitmap_init, car_damage, car_object_contact, car_restart, projectile_hit, screen_pause_menu, weapon_tick_init, world_update). The code that uses `PORT_BOSS_ANYWHERE` and `portRadarPlot` there must already be upstream. `docs/CUSTOM_BATTLE.md:384-393` confirms this for Dark Tooth, and `src/vplus/four.c:837` says `portRadarPlot` is called from `worldUpdate` (the overlay's own comments name `rtMainLoop` instead: `port_radar.c:2`, `decomp/README.md:36`). The call site is not in this archive. Inference, not verified.

**Verification.** Three layers are used:
- **Per-frame state log.** `TM2PC_STATE_LOG` writes an FNV-1a hash per frame boundary over 0x80187B10..0x8018D674 (car records), with camera bytes masked and pointers mapped back to retail, plus the five 15x15 car-pair tables. `_FULL` hashes all 8 MB except known-noisy ranges, `_BLOCKS` adds per-64 KB hashes and `_DUMP` saves RAM (`src/main.c:289-343`; `docs/HYBRID.md:37-43`).
- **Per-call A/B check.** The source version runs sandboxed, with hardware writes held back. State is restored, retail runs for real, and RAM, scratchpad, registers v0/v1/s0-s7/sp/fp/ra and hardware writes are compared. `TM2PC_AB_BREAK=N` deliberately spoils results as a negative control (`src/runtime/abcheck.c:56-131`).
- **Scenario comparisons.** `compare_builds.py` runs each scenario once per executable (seed 7, dummy audio, scripted menus and pads, injected kills and wins) and compares state-log fields 1-2 per frame plus the first screenshot byte for byte. A run fails if it exits early, has fewer frames or prints runtime errors (`tools/test/compare_builds.py:340-387`). `--record`/`--check` keep baselines in `tests/baselines`, and `--jobs N` runs scenarios in parallel dev folders (lines 390-499).

`tools/test/changed_sites.py` guards a specific trap: host code that recognises game calls by return address breaks when the overlay moves code inside a function. This happened in the kill feed (`docs/HYBRID.md:225-233`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Hybrid play build | Game code from TM2-Decomp C + overlay, recompiled | `docs/HYBRID.md:206-210` | shipped |
| Working copy sync/merge/build/diff | Reproducible overlay over a moving upstream; 3-way merge | `tools/decomp/wc.py:73-258` | shipped (Windows-only) |
| Settings bridge `portConfig` | Host settings visible to game C | `port_hooks.h:17-31`; `src/vplus/port_config.c:102-123` | shipped |
| AI vs AI update | All live AI cars update when AI fight AI | patch 113-120 | shipped |
| AI vs AI aiming | AI shot locks onto its own live AI target; if it hunts a human (-1), or with teams, the nearest enemy human; with teams never a teammate, else no lock; without teams a dead target falls back to retail | `port_ai.c:14-67` | shipped |
| Radars 3-4 | Every player and AI on every radar, retail 1-in-5 twinkle rule | `port_radar.c:21-56` | shipped |
| Split views 2..N in one path | 2-4 players; views 3-4 get streaks too | `port_views.c:64-99` | shipped |
| Split present + HUDs | Each view then its HUD (vertical/horizontal kinds) | `port_views.c:105-124` | shipped |
| Quarter view rows 9-12 | 160x120 quarters, H 114 | patch 131-157 | shipped |
| Chase offsets by view shape | Camera offsets per half/quarter; guard for absent views | patch 38-66 | shipped |
| Dark Tooth anywhere | Stage 2 on first death on any arena | patch 244-263 | shipped; superseded by `portCarOptions` bit 6 (`src/vplus/four.c:189-190`) |
| Subpixel effect sprites | Smooth sprite corners (no wobble) | patch 394-434; `port_hooks.h:51-68` | shipped (off online: `port_config.c:115-123`) |
| A/B function check | Sandbox compare per call | `src/runtime/abcheck.c` | shipped (tests) |
| Scenario comparator + baselines | 114 scenarios, 2 builds or baselines | `tools/test/compare_builds.py` | shipped (tests) |
| Moved-call detector | Return-address matches in changed functions | `tools/test/changed_sites.py` | shipped (tests) |
| Console comparison | Emulator harness pairing retail with candidate | `docs/HYBRID.md:49` | plan-only |

## Game knowledge harvested

### AI (N4, N13, N14, N15)
- **Per-car update gate.** `aiCarShouldUpdate(i)` at 8011B7D8 returns u8. In retail, outside the attract demo, a car with `wreck_state == 4` (blown apart) never updates, and other cars are throttled when "unseen" (patch 117-124; `src/vplus/fixes.c:4656-4662`; `docs/HARDENING.md:48`). OpenTM2's AI-vs-AI version is simply `wreck_state != 4`. The host version reads that byte at AI record +0x501 (`fixes.c:4807`).
- **Who an AI car hunts.** `aiCarTargets[]` is at 801879FC, one s32 per AI car: an AI car index, or -1 for "the nearest human" (`fixes.c:2872`; `port_ai.c:25`). In retail every car hunts the nearest human, and the attract demo sets AI-to-AI targets (`fixes.c:2279`, `3255-3258`).
- **Aimed shots.** AI shots use mode 0. Retail takes `AI_AIM_TARGET(owner)` outside the attract demo (patch 358-361). Comments say retail effectively aimed at player 1 (`port_ai.c:59-60`; `fixes.c:4657-4659`); the macro itself is upstream (unverified). `portAiAim` picks the nearest enemy using integer distance (x and y only, each /16, squared, unsigned 32-bit: `port_ai.c:43-51`). The target written is the object's position (object +0xA8: `fixes.c:4691`).
- **Player homing cone** (`weaponFindTarget*`). Ahead: local y >= 12, y >= |x|, y < 8001, and for AI targets also z < 401. Behind: the mirror image. The nearest qualifying target wins, AI cars before players (`fixes.c:4694-4697`).
- **Moods and the pack director.** The mood byte is at AI +0x001: 0 = route ahead of the target, 1 = hunt (the only mood that drives straight at it), 2 = away (farthest route node, mines), 3 = random node. A "pack director" keeps about three cars hunting (`fixes.c:3468-3473`, citing decomp `AI_VS_AI.md` 7).
- **Damage rules.** AI-on-AI damage is divided by 4 in `carApplyDamage`. This is why "computer cars fight each other slowly", decomp request 17 (`src/profile/feat_hooks.c:282`; `docs/CUSTOM_BATTLE.md:331`). An AI car is only hurt while in range of its own target (flag at AI +0x034: `fixes.c:3256-3257`, `3613`).
- **AI record fields** (0x854 bytes, base 80188B5C, object pointers at 80188B38): dead flag +0x6C (`fixes.c:1973`), hp +0x5A0 and max hp +0x536 s16 (`fixes.c:3478-3479`), pos +0x73C/+0x740 (`fixes.c:4679-4680`), yaw +0x750 (`fixes.c:3551`), type +0x30 (`src/vplus/four.c:850`), stats block +0x4FC, state block +0x6C, weapons block +0x808 (patch 73-74), and fire chance at weapons +0x0A (`fixes.c:2885`).
- **Dark Tooth.** Car type 0xF0, level 8. When the last enemy is down: if `wreck_timer <= 0` the game calls `carStatsDarkToothStage2`, `carBuildCollisionBox` and clears `dead`. Otherwise, while `wreck_timer >= 121`, it calls `carSpinOut(car, 0, 12, 0)`. `aiBossDefeatedFlag` stops it repeating (patch 248-266). Stage 2 is "the head on the car, 110 HP" (`docs/CUSTOM_BATTLE.md:380-382`).

### Radar (N5)
- **Plot function.** `hudRadarPlotCar(type, delta[3], yaw, radar)` is at 800FC928 and draws a 2x2 blip from two LINE_F2 primitives, coloured by car type (`port_radar.c:16`; `fixes.c:6494`; `four.c:833`).
- **Visibility rule.** A car within 400 units of the owner's height (index 2 = vertical) is plotted every frame. One further above or below shows only when `rand() % 5 == 0`, a faint twinkling dot (`port_radar.c:5-7,25-29`). `rand` is at 80138888 (`four.c:830`).
- **Who appears where.** Retail plots player 2 on radar 1, player 1 on radar 2, and AI cars on radar 1. AI cars appear on radar 2 only in co-op, where `gameMode == 2` (`port_radar.c:8`, `50`; `four.c:839`, `gameMode` at 80180FC4).
- **Radar record.** `hudRadars` is at 801837C8, 0x370 bytes per HUD: 0x70 plus 0x40 per blip, 12 blips. Lines start at +0x30, the count is at +0x360 and the buffer index at +0x36C (`fixes.c:6496-6498`; `recompile.py:539-540`).
- **Related addresses.** Arrow arrays `hudRadarArrow{Up,Down,Left,Right}Prims` 80182308/48/88/C8 and `...Sprites` 80183EA8/B8/C8/D8; `hudRadarVisible` 80180A6C (one byte per player) (`tools/recomp/rebase_arrays.tsv:30-37`; `four.c:657`). Retail's arrow parser writes Down/Left/Right as `UpSprites[2..7]` (`rebase_arrays.tsv:5-6`).

### Views and camera (F4)
- **Camera functions.** `viewCarCameraUpdate(car, i)` at 80102BE8 switches on the car's `view` and calls `viewSetPosition(cam_pos, player)` (patch 39-60). The chase camera is `viewChaseCamera` at 80102CC4 (patch 68). View 7 is the spectator chase of `aiGetWatchedCar()` (`fixes.c:3553`, `3752`).
- **Split mode.** `viewSplitScreenMode` is at 801809E4: 0 = one view, 1 = side by side (`hudDrawSplitVertical`), 2 = top/bottom (`hudDrawSplitHorizontal`). It also selects the chase offsets (patch 46-53, 216-229; `four.c:369`).
- **View-mode table.** `viewModeTable` is at 8017EC44: 9 rows of 0x60 bytes. Each row holds H at +0x08/+0x0C, 320x240 at +0x10/+0x14 (likely the screen size; unverified), view w/h at +0x18/+0x1C, x/y at +0x20/+0x24, axis scales {4096, 3690, 3690} at +0x28, and cull planes at +0x30 (right, left, near) and +0x48 (top, bottom, far) (`docs/RENDER_PLAN.md:27-30`; `four.c:384-396`; patch rows 132-156). Row 1 has H 228 and side planes at (∓3355, 2349), which is ±35°.
- **Frame records** (`TM2BufferInitRecord`, 0x80 bytes): OT at +0x0 (4096 entries, `DrawOTag(ot+4095)`), packet start +0x4, cursor +0x8, end +0xC, DRAWENV +0x10, DISPENV +0x6C. `renderView0Frames[6]` at 8018118C holds view 1 A/B, view 2 A/B and mirror A/B. Retail packet buffers are 0x17CF0 bytes (`port_views.c:26-58,80-123`; `four.c:369-379`; DISPENV: patch 213).
- **Sky.** The sky dome is a per-view follow object: `csAlloc`, `f0 = 0xFFF`, `csSetModel(obj->f11C)` (patch 322-334).

### Simulation coupled to drawing (F4, N12)
The PS1 game changes its own state from inside drawing code:
- The animations draw `rand()` while they are drawn (`animStepWeightedRandom` 80151CB8). A different draw distance or camera therefore plays the battle out differently (`docs/HYBRID.md:73-75,220-223`).
- The AI throttle skips "unseen" cars, which depends on split mode, frustum, draw distance and mirror (`docs/HARDENING.md:48`).
- Mine and flame ticks and lightning damage run per drawn view inside `streaksDraw` (`docs/HARDENING.md:49`; patch 274-282).
- Radar blips draw `rand()` (`docs/HYBRID.md:163-168`).

OpenTM2 lists these as must-fix items before online play (`docs/ONLINE_PLAN.md:84-87`; `docs/HARDENING.md:47-49`) and moved the animators to a random stream of their own (`docs/HYBRID.md:222-223`).

### Car and match memory map (N14)
- **Human cars.** `humanCars` at 80187B10, 2 records x 0x814. Fields: dead +0x9C, hp +0x1F0, pos +0x6FC, yaw +0x710, type +0x90. Camera/view bytes at +0x006..7, +0x00C..+0x08F and +0x10C..+0x113 are per-machine, not game state (`rebase_arrays.tsv:9`; `src/vplus/cars.h:23-38`; `four.c:830,845`; `fixes.c:4678`).
- **Human stats blocks.** Stats +0x14C, state +0x9C, weapons +0x7C8. hp sits at stats +0xA4 in both human and AI records (patch 73-74; derived from +0x1F0 and +0x5A0).
- **Counts and objects.** `humanCarTotal` 80181014, `aiCarTotal` 8018101C, `humanCarObject()` at 8011CB50, `carSlotObjects` 80187AD4 (`fixes.c:1973,4675,4684`; `cars.h:14`).
- **Car-pair tables.** 8018D674, 8018E100, 8018E484, 8018EF10 and 8018F0D4, each 15x15 entries of 12/4/12/2/4 bytes (`src/main.c:306-316`).
- **Step timing.** Ticks measured per step: u16 at 8017EBF8. Steps are normally 3 ticks (20 steps/s); retail co-op ran 15 steps/s (`src/main.c:285-287`; `port_config.c:54-56`). The BIOS `rand()` seed is at 80009010 (`recompile.py:469-470`).
- **Per-player arrays.** `hudPlayerRecords` 801828F0 (0x76C each), `viewCameraObjects` 80181110, `viewModes` 80181120, `viewMatrices` 801A51C0, ... (`rebase_arrays.tsv:9-37`).

### Effects and limits (N7-N10, D11)
- **Effect sprites.** `fxSpritesDraw` reads 8-byte frames (u, v, w, h, tpage, clut). It projects with `sx = ofsx + x*h1/z`, sizes sprites at `w*scale*h1/z >> 3` (clamped to 512), draws a POLY_FT4 with corners at +8/+16/+24/+32 (rotated by rcos/rsin when needed) and does `AddPrim(ot + z)` (patch 392-436). The tpage word carries the PS1 blend mode, which is where smoke's additive look comes from on PS1. That last point is general PS1 knowledge, not from this file.
- **Streaks.** `streaksDraw` draws `fxSheetDisplay` (full-screen flash, `fxSheetStart(time,r,g,b)`), `weaponArcsDraw` (lightning) and 40 `bulletRecords` tracers (patch 270-285).
- **Other names** visible in the patch: `groundFireSpawn`, `fxSmokeA48`, `fxExplosion96`, `debrisBurstAt`, `lightGetEnv`.
- **Retail caps.** 280 meshes per view and 97,520 packet bytes per frame. A full queue dropped what it walked last, the player's own car first (`port_config.c:45-53`). Also 16 projectiles of 980 B, 4 shields, 12 radar blips, 9 AI records (`recompile.py:535-547`) and 2 human records (`rebase_arrays.tsv:9`).

### Decomp request catalogue (a map of understood systems)
154 lines mention "decomp request" across 42 files, and 292 mention "request N". Requests 5-133 are referenced, many numbers more than once. Status follows from whether `wc.py` builds the request's define or the host reads its symbol. Unnumbered requests: a missed function 8015FCA0 (`docs/RECOMP_INVENTORY.md:135`), DMD relocation and a data-driven `arenaSetup` (`docs/ARENA_LOADING.md:115-120`), and drafts R1-R3 (near pass, draw caps, 60 fps record layouts: `docs/RENDER_PLAN.md:512-550`).

| System | Requests | Status / note |
|---|---|---|
| Build pipeline | 26 (16-row view table), 27 (`--port-define`/`--port-unit`), 29 (`worldRadarPlotHumans`), 89, 96 (port stack) | done (`docs/HYBRID.md:83,161`; `decomp/README.md:23`) |
| Rendering / draw distance | 30 far LOD, 31 far distance + caps, 46, 47 (400 render slots, 390 KB per-view buffers), 61/65 C emitter, 72/75 hidden areas, 92/93, 98, 99, 102, 105, 106, 110, 116, 122 | in build (`wc.py:180-187`; `port_config.c:42-53`) |
| Cars / roster / slots | 9, 19, 32 (car groups, 16 cars, swap, texture banks), 33 (per-car specials/sound/Dark Tooth, drop-in), 35, 36, 42 (car numbers, mod cars 0x20+m), 70/71/73 (car and special profiles), 87, 108, 109, 118, 130 | in build (`wc.py:169-196`) |
| AI | 17 (AI-on-AI /4: known), 22/101 (Roof Tops routes), 85 (start on route link), 91 (unjam), 114 (mod arena warp exits), 121 (Dark Tooth swoop), 123 (team locks, all target records), 125, 131 (AI burn in lava) | in build except 17 (an explanation) |
| Rules / balance | 10, 14, 38 (hazards off), 40-42, 45, 63/96/100 (camera kept inside walls: retired, `src/vplus/vplus.c:167-170`), 67, 77, 95, 103, 107, 117, 120 (`RETAIL_BUGS.md` 45), 124, 126, 127, 132, 133 | in build |
| Online / rollback | 44 (where the game breaks determinism), 48 (fixed ticks), 50, 51, 54, 55, 57, 58, 60, 86 | in build (`port_config.c:54-87`) |
| Menus / HUD / input / audio | 5, 7, 8, 34 (48 SPU voices), 66/121 (analog), 79, 81 | made |

The decomp's own documents named in the tree (about 50, none present) include: `AI_VS_AI.md`, `AI_LIVES.md`, `CAR_STATS.md`, `CAR_GROUPS.md`, `FILE_FORMATS.md`, `CODE_MAP.md`, `RETAIL_BUGS.md`, `RAND_CALLERS.md`, `MAIN_LOOP.md`, `DRAW_DISTANCE.md`, `WIDESCREEN.md`, `FAR_LOD.md`, `SECRET_LEVELS.md`, `TEAM_COLORS.md`, `SURVIVAL.md`, `ONLINE_ROLLBACK.md` and `BALANCE.md`.

## Quality, maturity and risks
- **Mature and well tested.** Equal state and screenshots across 1P, 2P, 3P and 4P runs and a whole ~10,500-frame co-op tournament (`docs/HYBRID.md:120-129,156-170`). Negative controls are built in.
- **Not buildable from this archive.** `references/TM2-Decomp` is empty, and the include-only hunks depend on upstream code. The toolchain is Windows-only (`cmd /c mklink /J`, `toolchain/python/python.exe`: `wc.py:32,83`) and needs a player-supplied PS1 executable (`README.md:52-53`).
- **Stale and superseded bits.** `portConfig.boss_anywhere` was replaced by `portCarOptions` bit 6 but is still written (`four.c:189-190`; `port_config.c:108`). `ARENA_LOADING.md:34` says request 114 is not done while `wc.py:191` builds it.
- **Possible limit.** `portRadarPlot` loops AI cars only to `k < 9` (`port_radar.c:52`), while `portAiAim` uses `TM2_MAX_AI_CARS` (`port_ai.c:26`). With 16-car matches, AI cars 10-15 may be missing from radars 2-4. Not verified.
- **Fragile return-address matching** in changed functions; `changed_sites.py` keeps an ALLOWED list of 23 sites (`changed_sites.py:8-15`).
- **Test-tool slip.** The scenario key `tour` is defined twice in `SCENARIOS` (`compare_builds.py:107` and `227`), so the King-of-the-Hill tour is silently replaced by the custom-tournament run.
- **Determinism traps.** Drawing affects simulation (see above), so the comparisons pin `frame_rate = original`, `draw_distance = original`, `split = top_bottom` and `TM2PC_NO_PRECISE_C` (`compare_builds.py:268-275,347-349`).

## Relevance to the TM2 PC mod
- **N4 (knowledge).** The PS1 game gates each AI car's whole update through one predicate, `aiCarShouldUpdate`. Finding its PC equivalent and forcing it to 0 is a candidate "freeze" switch, to compare with the in-place fix already researched for N4. Note the extra rule that wreck state 4 never updates.
- **N5 (knowledge).** The radar rules give signature constants to locate the PC radar code: |dz| >= 400, `rand() % 5`, 12 blips, a 2x2 blip from two lines, colour by car type. They also show where the blip lines (the dots) sit in the radar record; the frame and box primitives are not located here.
- **N13/F2 (knowledge).** Concrete AI levers: moods, a pack director with about 3 hunters, target choice (`aiCarTargets`), AI-on-AI /4 damage, "hurt only in range", and fire chance at weapons +0x0A. The homing cone (12/8001/401) is the players' search; AI shots skip it outside the attract demo (patch 358-361). Per-car AI numbers (mood chances and times, retaliate, pass, patience) are stats-block fields described in decomp `CAR_STATS.md` 2 (absent; offsets in `src/mods/mods.c:175-188`).
- **N14 (technique-port, tooling).** The PS1 car-record map (0x814/0x854 strides, hp/pos/yaw offsets) is the first hypothesis to test in PC memory. Add the FNV-1a per-frame hash over car records, the fail-on-short-run rule and the negative controls to our PowerShell kit's existing scripted-key tests.
- **F4/N12 (knowledge).** Far camera = more drawn = different `rand()` and AI-throttle results. That is a testable desync hypothesis for the PC DirectPlay game, assuming the PC exe kept these code paths, which is unverified.
- **N7-N10, D11 (knowledge).** Where PS1 effect sprites and tracers are drawn, their primitive type, size math, OT depth and the per-view tick quirk.
- **N16, D9/F6 (knowledge).** Dark Tooth's stage switch, the stats-block offsets, and the scale of OpenTM2's "new car slots" work (requests 32/33: per-car groups, texture banks, CLUT rows). This supports the view that D9/F6 car-slot work is large.
- **Adopt/contribute.** OpenTM2 targets the PS1 game. For our goals the decomp is the reference text to read, not code to reuse.

**What fetching TM2-Decomp would add:**
- the C of all 1948 functions, mostly with semantic names (some units keep address-based names: patch line 290), so behaviour can be read instead of reverse-engineered;
- the ~50 design and analysis documents listed above (AI, car stats, file formats, retail bugs, rand callers, main loop);
- symbol, address-map and function tables (`symbols.tsv`, `functions.tsv`, `addrmap.tsv`; here they are build outputs, `tools/decomp/publish.py:14-17`, so they may need a build);
- the `config/US` tables, and the AI route, level and DMD data handling (N17/N18).

## Open questions
- Is TM2-Decomp public, and under what licence? This session got HTTP 403 ("GitHub access ... not enabled").
- Does the 1997 PC executable keep the PS1 structs (0x814/0x854 records, the same field offsets)?
- Does PC network play run AI cars, and does the PC exe also call `rand()` while drawing? (Decides the F4 hypothesis.)
- What are the values of the car's `view` byte (camera modes)? Only view 7 is named here.
- What exactly is `AI_AIM_TARGET` in retail?
- Is `portRadarPlot`'s `k < 9` a real 16-car limitation?

## Task checklist for a future session
- [ ] Get TM2-Decomp read access (the owner enables GitHub access or supplies an archive). Unpack it as untrusted data and inventory `docs/`, `src/semantic/`, `include/semantic/`, `config/US/`.
- [ ] Read decomp `AI_VS_AI.md`, `AI_LIVES.md`, `CAR_STATS.md` and the C of `aiCarShouldUpdate`, `weaponFindTargetAhead`/`Behind` and the mood/pack-director code. Write an N13 lever table (field, range, effect).
- [ ] Read `RAND_CALLERS.md`, `MAIN_LOOP.md` and `RETAIL_BUGS.md`. List every simulation write made from draw code (F4/N12).
- [ ] Build a PS1-to-PC signature table for 8 targets (`aiCarShouldUpdate`, `hudRadarPlotCar`, `viewCarCameraUpdate`, `viewChaseCamera`, `streaksDraw`, `fxSpritesDraw`, `animStepWeightedRandom`, `weaponFindTargetAhead`) from distinctive constants (400 and %5; 0x854; 12/8001/401; 228/3690; 0x17CF0; 280). Search the PC exe statically.
- [ ] In a live PC game, test the record hypothesis: find player hp/pos/yaw, check the 0x814 human stride and the 0x854 AI stride, the AI mood +0x001, dead +0x6C, wreck state +0x501 and hp +0x5A0.
- [ ] N4: compare the PC update-gate equivalent, forced to 0 under the DEBUG "freeze" option, with the in-place fix already researched. The scripted test checks that AI positions stay constant over 300 frames.
- [ ] N5: map the PC radar blip and frame primitives, then add colour options per car type, frame and box. Use a screenshot diff test.
- [ ] F4/N12: on two PCs, run the same match, switch one to the far camera, log a per-frame hash of the car records on both, and find the first differing frame. Set a breakpoint on `rand` during rendering.
- [ ] N14: add the comparator method (seeded runs, state log, negative control, fail on short runs) to the PowerShell kit's scripted tests.
