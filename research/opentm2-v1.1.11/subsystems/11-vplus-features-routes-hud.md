# Kill cam, replays, mirrors, world marks, HUD, hill spots and secret-arena AI routes (OpenTM2 v1.1.11 subsystem notes)

> Scope: `src/vplus/{killcam.c, mirrors.c, replay.c, replay.h, world_marks.c, world_marks.h, hud_layout.c, hud_layout.h, hud_styles.c, hill_spots.c, secret_routes.c, cyburbia_route.inc, roof_tops_route.inc}`, `docs/SECRET_ROUTES.md`, `docs/REPLAYS.md`, `tools/routes/{cyburbia.py, roof_tops.py, roof_tops_grp.py}`. Every file was read in full. Paths are relative to the OpenTM2 1.1.11 source archive (MIT licence). Addresses are PS1 (USA) RAM addresses.

## Summary

This slice holds OpenTM2's presentation features and the computer-car routes of the three secret arenas. The presentation features are a final kill cam, a 30-second photo-mode rewind, automatic replays, a rear-view mirror per split-screen player, markers and a lock-on reticle over cars, an adaptive HUD and two extra HUD styles. The kill cam, rewind and replays rely on the recompiled game playing out the same from the same RAM and inputs (`src/vplus/killcam.c:3-31`).

The most valuable part for the TM2 PC mod is the route work. It documents the computer-car level data byte for byte:

- the 24-byte route points (`.PTS`);
- the 6036-byte section file (`.GRP`);
- the 28-byte surfaces (`.RMP`);
- the section lookup and route walk that use them.

Two Python generators show a complete authoring method, and our own re-run of their trip simulation on the shipped Cyburbia data reproduced the published results. The PC exe names the same `TERRAIN\<stem>` files for 11 stems, including SWAMP, CYB and SROOF (rosetta pilot 04). So this is direct groundwork for N17 and N18, and a lead for F5.

Everything in the slice ships. The main risks are the missing decomp source behind the route rules, and a replay design doc that has drifted from the code.

## Files

| File | Lines | Role |
|---|---|---|
| `src/vplus/secret_routes.c` | 146 | Secret-arena loader wraps, route fixes, Roof Tops rules |
| `src/vplus/cyburbia_route.inc`, `roof_tops_route.inc` | 310, 158 | Generated routes and their RAM writers |
| `tools/routes/cyburbia.py` | 472 | Cyburbia generator and walk simulator |
| `tools/routes/roof_tops.py` | 381 | Roof Tops generator over the retail `SROOF.*` files |
| `tools/routes/roof_tops_grp.py` | 70 | GRP, PTS and RMP readers; `worldSectionAt` replica |
| `docs/SECRET_ROUTES.md` | 121 | Route design, results, in-game metrics |
| `src/vplus/killcam.c` | 1158 | Snapshots, input log, state hash, kill cam, photo rewind, spectator camera, network state |
| `src/vplus/replay.c`, `replay.h` | 945, 33 | `.tm2r` recorder and player; Options > Replays |
| `docs/REPLAYS.md` | 49 | Replay design, dated as a plan |
| `src/vplus/mirrors.c` | 231 | Rear-view mirror per split-screen player |
| `src/vplus/world_marks.c`, `.h` | 112, 36 | Camera projection, lock-on query, car positions as drawn |
| `src/vplus/hud_layout.c`, `.h` | 858, 17 | Adaptive HUD relayout, dividers, mirror placement |
| `src/vplus/hud_styles.c` | 1114 | Two HUD styles, kill-feed icons, world marks, hill box, podium |
| `src/vplus/hill_spots.c` | 97 | King of the Hill spots |

Outside the slice, only the cited lines were read: `src/mods/mod_arena.c`, `src/vplus/{fixes.c, cars.h, interp.c, vplus.c}`, `src/settings.c`, `src/runtime/psx_cpu.h` and `assets/mods/arenas/_TEMPLATE/GUIDE.txt`.

## How it works

### 1. The level AI data format

**Loading.** `arenaLoadSuicideSwamp` (80119F4C), `arenaLoadCyburbia` (80119F94) and `arenaLoadRoofTops` (80119FDC) each load the PTS, GRP and RMP (`src/vplus/secret_routes.c:1-4`) into fixed tables: route points at `aiRouteNodes` 0x801B1DE8 (140 × 24 bytes), the GRP at 0x801A9848 (6036 bytes), surfaces at 0x801B0418 (225 × 28 bytes) (`src/mods/mod_arena.c:28-45`).

**Coordinates.** x and y lie on the ground and z points up (`tools/routes/roof_tops.py:12`; `src/vplus/world_marks.h:34`), in integer world units. Cyburbia's street grid is 2400 apart (`tools/routes/cyburbia.py:57-59`). Roof Tops' roofs stand at z 6960-8000 over a street at 0 (`tools/routes/roof_tops.py:24-55`).

**Route point, 24 bytes** (`src/vplus/cyburbia_route.inc:259-273`; `tools/routes/cyburbia.py:15-16`):

| Offset | Type | Field |
|---|---|---|
| +0x00, +0x04 | s32 | x, y |
| +0x08 | s16 | z: the floor, or the ramp height on a ramp |
| +0x0A | s16[4] | linked point ids (directed) |
| +0x12 | s8[4] | lane per link = top speed: -2 a quarter, -1 a third, 0 half, 1 two thirds, 2 full (`docs/SECRET_ROUTES.md:26-28`) |
| +0x16 | u8 | link count, 1-4 |
| +0x17 | u8 | the point's section ("route group") |

The count is at `aiRouteNodeCount` 0x80180AD8. Start points must be points 0-14 (`src/vplus/cyburbia_route.inc:274-280`):

- `startNodeList`, s16[15], at 0x801B2B28;
- taken flags, u8[15], at 0x801B2B46;
- a u8 count at 0x801B2B55.

**GRP, 6036 bytes, 35 section slots** (`tools/routes/roof_tops_grp.py:5-19`; `src/vplus/cyburbia_route.inc:282-309`):

| Offset | Shape | Field |
|---|---|---|
| +0x000 | 12 bytes | not decoded |
| +0x00C | {s32 x, y, floor}[35] | box lower corner, floor height |
| +0x1B0, +0x23C | s32[35] | box width (x), depth (y) |
| +0x2C8, +0x30E | s16[35] | sin, cos of the rotation, 4.12 (0, 4096 = none) |
| +0x354 | s8[35][35] | next node [mine][target's]: exit point in my section; -1 = chase straight |
| +0x81D | s8[35][35] | next section [mine][target's] |
| +0xCE6 | s8[35][35] | link table; not decoded |
| +0x11AF | u8[35] | `aiRouteFollowRanges`; not decoded |
| +0x11D2, +0x11F5, +0x1218 | u8[35] | rotated, hasFloor, hasDrop |
| +0x123B, +0x125E | u8[35] | shape (0 box, 1 pointed hexagon, 2 triangle), ground class |
| +0x1281 | u8[35][35] | speed table [from section][to section] |
| +0x174A, +0x176D | u8[35] | first, last surface (RMP index) |
| +0x1790 | u8 | section count, read by `worldSectionAt` |

Observed values: the link table is 0 in Cyburbia, SROOF and New York; the follow ranges are 0x57 in OpenTM2's Cyburbia and 0 in SROOF and New York (`tools/routes/roof_tops.py:6-7`; `src/vplus/cyburbia_route.inc:292, 304`).

**RMP surface, 28 bytes** (`<BBhhhhh4hii`; `tools/routes/roof_tops_grp.py:65-70`): type u8 (values not decoded; the generator uses only type-0 surfaces, `tools/routes/roof_tops.py:131`), f1 u8 and sc s16 (both not decoded), then w, l, sin, cos and corner heights h0-h3 (s16), then origin x, y (s32). The generator models height as a bilinear blend of the corners (`tools/routes/roof_tops.py:132-138`), which is not a verified game routine.

**Section lookup** (`worldSectionAt` 800EFF34; "line for line" replica at `tools/routes/roof_tops_grp.py:22-56`):

1. Walk the sections in index order, with z raised by 80.
2. A box matches if (x, y) is inside it after the optional 4.12 rotation. Shape 2 keeps the triangle under the diagonal; shape 1 keeps a hexagon with pointed left and right quarters.
3. The first match whose floor is below z+80 wins. Failing that, the last match wins; with no match at all, the last section.

So index order is priority, floors separate stacked levels, and the last section is the catch-all: the street (13) on Roof Tops, `ring_e_s` on Cyburbia (`tools/routes/cyburbia.py:167`).

### 2. How a computer car follows a route

The decomp sources are not in the archive. This is the generators' replica of `aiFollowRouteTarget` (800F7D54) and `aiPickLinkNode` (800F7B00) (`tools/routes/cyburbia.py:258-291`; `tools/routes/roof_tops.py:167-187`). It agrees with `docs/SECRET_ROUTES.md:41-45`.

1. If the target is in my section, or `next[mine][theirs]` is -1, aim at the target.
2. Otherwise aim at the exit point `next[mine][theirs]`. Once on it, aim at a successor in `next_section`: the first match when `GsGetWorkBase_0()&1` is set, else the last (`tools/routes/cyburbia.py:270-272, 283-286`).
3. At each point, take the successor nearest the aim point by squared distance.
   - Going back costs +80 and wins at most 3 times in a row.
   - In a section with hasDrop set, only successors in a given section count (the generators pass the car's own); with none, the car takes link 0.
   - Ties go to the first link, so links are stored by direction: east, north, west, south (`tools/routes/cyburbia.py:126-134`).

The replicas cover only a personality value f001 below 2 (`tools/routes/cyburbia.py:137, 259, 271`). The other branch is undocumented.

Other rules:

- **Speed table** (`aiRouteSpeedLimit`, `tools/routes/roof_tops.py:110-125`): while my section differs from my next point's, the car throttles (with turbo) below the value and brakes above 1.25 times it; 0 means no forced speed. Retail SROOF has 60 everywhere and 110/120 on jumps; New York has 0 on flat crossings and 30-50 on drops.
- **Point 0.** Dark Tooth's Hong Kong warp test fires at point 0 when the car's section is 4 or higher and warps are on (`tools/routes/cyburbia.py:236-237`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:109`).
- **New York (level 5)** (`src/vplus/secret_routes.c:69-71`):
  - `aiShouldChaseDirect` (800EBB74) allows a straight chase only for a melee special at the target;
  - `aiNearSectionEdge` (800F02D0) brakes within 480 of a section edge, also on Antarctica.

### 3. How the routes were generated

**Cyburbia** (`tools/routes/cyburbia.py`):

1. **Graph.** Each point carries a road class: 2 straight or crossing, 1 corner or bridge end, 0 fork branch or wiggle. A link's lane is the lower class of its two ends (`:22`, `:252`).
   - A fan mod's 173-point route was the draft, "used only for where the roads are". Points were thinned, forks reduced to one junction, and points moved off walls (`:6-13`).
   - In-game logs justified cuts, such as a plaza chute that throws cars into a walled pocket (`:119-123`).
2. **Sections.** Section 0 is retail's plaza box. 24 street rectangles are merged cells of a 13 × 7 grid, each "greedy-convex": the walk between any two of its points stays inside (`:146-157`, `:210-221`); the merge list came from an unshipped `opt_sections.py`. 10 ring pieces reach out to ±40000. Non-plaza sections reuse retail's section-1 ground, surfaces 40-45 (`:159-168`, `:222-223`).
3. **Tables** (`:314-344`). For each section pair (S, T), every exit point e of S and next section F is scored: the mean greedy walk inside S to e, plus the worst case over e's successors f in F of |ef| plus the shortest path from f into T (the game may pick any of them). The cheapest (e, F) fills the tables; the diagonal holds -1 and S. The loop check only reports, despite its docstring (`:346-359`).
4. **Output.** Starts get ids 0-14 and the rest sort by (section, y, x). The writer emits the C `.inc`; `--json` adds a `route.json` (`:242-254`, `:361-377`).

**Roof Tops** (`tools/routes/roof_tops.py`; it needs the extracted disc `TERRAIN` folder in `TM2_TERRAIN`):

- **Points.** It keeps all 14 retail sections and writes 52 points. Retail's 9 starts stay as points 0-8, with 0 and 7 moved (`:6-10`, `:24-55`, `:104-108`).
- **Jumps.** As on New York: a run-up point about 900 before the edge, and a landing about 850 past the far edge (`docs/SECRET_ROUTES.md:63-66`).
- **Lane caps.** A ray cast in 25-unit steps finds where the ground falls to the street. The lane is capped by that run-out: 1 below 1500 units, 0 below 1200, -1 below 900. Jumps are not capped (`:146-158`, `:243-251`).
- **Tables.** The same cost model, plus the in-section filter. Retail's next section is kept when it costs within 15% of the best (`:203-236`).
- **Holds.** Some cells have no drivable way: the target is in the street, the pit or D's 7400 level. They become a hold point on the car's own roof, chosen for the longest run-out. Before this, one falling car pulled every chaser off after it (`:253-285`).
- **Speed edits.** 19 entries change (`:110-126`): 0 on flat crossings, 30 on drops, 40 up a ramp, 80 on two jumps that land close to a wall and 120 on one jump.

**Independent check.** Our own script, outside the archive, re-ran the walk on the shipped Cyburbia tables, confirming `docs/SECRET_ROUTES.md:47-48`:

- all 16,002 trips arrive under both tie-break variants, with no section loops;
- the median trip equals the shortest path, the 90th percentile is 1.212 times it, the worst 5.0 times;
- Cyburbia has 324 directed links (2 one-way), lanes {0: 44, 1: 32, 2: 248};
- Roof Tops has 131 links, 19 one-way (jumps, drops, ramps, the pit exit, and two roof links leaving landing points), and its 3 pit points are reachable only by falling.

Roof Tops was not simulated: that needs the retail hasDrop flags.

### 4. The per-arena fixes

Retail's routes are unfinished. Every point's section byte is 6, so a car's section never matched its route (`src/vplus/secret_routes.c:5-6`).

- **Suicide Swamp** keeps its 8 points with section bytes 0,0,0,0,0,1,1,1, its two sections joined through the corridor (node 4 for 0 → 1, node 5 for 1 → 0); inside a section, cars chase straight (`:7-9`, `:45-53`).
- **Cyburbia** and **Roof Tops** get the new routes (`:55-67`).
- **On Roof Tops** (`:72-139`):
  - the level (sessionSettings 0x8016475C +0x18) reads as 5 during `aiShouldChaseDirect` and `aiNearSectionEdge`;
  - a wrapped `aiMovementUpdate` (800E8F38) clears the straight chase (AI +0x3B) and a special's follow-through (AI +0x458) when the target is on another roof;
  - on every level above 8 (all three secret arenas, not only Roof Tops), the same wrapper makes the level read as 7 for the fire timers (`:126-132`; `src/mods/mod_arena.c:272-285`).

### 5. Kill cam, rewind and replays

**Recording.** Each frame logs each human's pad, steering, easy buttons and throttle, plus an FNV-1a hash of the human records (camera bytes masked) and the AI records (`src/vplus/killcam.c:100-102, 152-160`; `src/vplus/cars.h:28-37`). Every 15 frames the machine is snapshotted, 10 kept: the 16 MB guest RAM, scratchpad, CPU, clocks, interrupts, events, timers and registered host blocks (`killcam.c:43-58, 233-250, 814-821`).

**Kill cam.** When the round ends within 120 frames of a kill, it restores the newest snapshot at least 42 frames before the kill and replays frames −42 to +39 up to three times, from five shot types (orbit, aerial, chase, the shot's path, low), checking the hash each frame (`killcam.c:219-221, 421-440, 482-484, 647-845`). The camera stays above `worldGroundHeightAt` (800EF340) and in front of walls (`killcam.c:854-860, 1055-1158`).

**Rewind.** Photo-mode rewind keeps 16 snapshots, 120 VBlanks apart (`killcam.c:214-216, 498-639`). The snapshot doubles as the "TM2S" network state (`killcam.c:274-343`).

**Replay files** (`replays/auto_YYYYMMDD_HHMMSS.tm2r`) start with `OTM2RPL1`, then chunks of a tag byte, a u32 length and data (`src/vplus/replay.c:1-17, 191-210`):

- H: text header with the layout (`rc_layout_id` plus a state hash), every Vanilla Plus value and each mod (`:142-190`);
- B, M, T: battle-start text, the raw `MatchSetup` and `GameType` (`:346-348`); A: the arena (`:259-264`);
- K: a frame number plus the network state, zero-run packed and deflated (`:220-275`);
- F: deflated 150-frame blocks; each frame is a u32 cars hash, a u64 input mask and one u32 per set bit (`:37`, `:110-140`);
- E: frame count and result (`:376-395`).

Frames are written once final, so rollback never changes them (`:7`, `:360-361`).

**Playback** applies the file's settings (refusing if a mod is missing), loads the arena and swaps in the keyframe at frame 1 (`:734-783`). R2 and L2 set 50-400% speed (`:658-661`), hash mismatches are only counted (`:675-676`), and the build must have the same layout string (`:142-166`). The INI section `[replays]` holds `record` (default on) and `keep` (10-200, default 20) (`:40-42, 63-77`).

**Timing.** The game steps 20 times a second (`src/vplus/interp.c:3-4`). Other comments imply other rates, so seconds derived from frame counts are approximate.

### 6. Mirrors, markers, HUD and hill spots

**Mirrors** (`src/vplus/mirrors.c:1-14, 46-72, 87-92, 124-203`). The retail mirror is view mode 4: view 0's camera turned 180°, at 101×30. Per player, the port copies view-mode row 4 to row 13, turns the camera (yaw +0x800, pitch −56), makes `viewGetMode` (801562B8) answer 4 and calls the game's draw functions (`viewProc` 80155E80, `renderScene` 80152284 and others). Each mirror can be Full, Small or Off.

**Markers.** Projection uses `viewEyePositions`, the 4.12 `viewMatrices` and the 0x60-byte `viewModeTable` row: hx +0x08, hy +0x0C, w +0x18, h +0x1C (`src/vplus/world_marks.c:1-56`). Lock-on uses the game's `weaponFindTargetAhead` (80109F94), a cone of range 8000 (`world_marks.c:58-83`). Triangles, health bars and names scale with distance, are culled at 9000/17000/33000, ignore occlusion and are blended between steps (`src/vplus/hud_styles.c:952-1114`).

**Adaptive HUD** (`src/vplus/hud_layout.c:47-180, 504-520, 617-624, 696-741`). The wrapped `DrawOTag` (80141A30) copies each HUD GP0 primitive, groups it by screen corner, and moves and scales each group: size 50-150%, the radar clamped to 0.5-1, the others √k clamped to 0.7-1. Sprites become textured quads, and letters round from the bottom so a line keeps one height.

**HUD styles.** TM:Black and TM2012 drop the game's health, energy, weapon and turbo parts and redraw them from the car record (`hud_styles.c:50-57, 428-534`).

**Hill spots.** There are 62 spots for arenas 1-8: 8 each, 6 for Moscow. They were picked from route points at least 2500 apart and checked in game (`src/vplus/hill_spots.c:1-5, 90`). Hills have a radius of 700, and the AI drives to them (`src/vplus/fixes.c:6750-6800`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Secret arenas with AI | Swamp, Cyburbia, Roof Tops with computer cars | `src/vplus/secret_routes.c:45-67` | shipped |
| Cyburbia route | 127 points, 35 sections | `src/vplus/cyburbia_route.inc` | shipped |
| Roof Tops route and rules | 52 points, jumps, holds, New York rules | `src/vplus/roof_tops_route.inc`; `secret_routes.c:69-146` | shipped |
| Route generators | Authoring and trip simulation | `tools/routes/*.py` | shipped; two helper scripts missing |
| Kill cam, rewind, spectator camera | 1-3 replays of the last kill; about 30 s rewind; kill cam shots while watching | `src/vplus/killcam.c:498-639, 647-845, 865-1052`; `src/vplus/vplus.c:82-83` | shipped |
| Replays | Auto-record, watch, rename, delete, pause, speed; while watching, the chase, cinematic and free cameras on any car, and photo mode from the pause menu (its rewind snapshots restart at a replay's keyframe) | `src/vplus/replay.c:306-395, 606-783, 909-933`; `src/vplus/fixes.c:3884-3894`; `src/vplus/killcam.c:520-529` | shipped; the viewer's cameras live outside `replay.c`, and `docs/REPLAYS.md:49` still lists that step as a plan |
| Split-screen mirrors | One per player | `src/vplus/mirrors.c:124-231` | shipped |
| Markers and world marks | Triangles, health, names, lock-on reticle, Hunted diamond, hill box, podium | `src/vplus/hud_styles.c:645-933, 983-1114` | shipped; markers off by default |
| Adaptive HUD, HUD styles | Per-view relayout at 50-150%; TM:Black and TM2012 | `src/vplus/hud_layout.c:78-280, 560-741`; `hud_styles.c:428-534` | shipped |
| King of the Hill spots | 62 spots | `src/vplus/hill_spots.c:9-97` | shipped |

## Game knowledge harvested

Notes 10 and 15 cover the AI record, fire timers and mod-arena loader; this adds what this slice shows.

**Limits.** 140 points, 35 sections, 225 surfaces, 15 starts, 4 links per point (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:88-95`; the 225 surfaces: `src/mods/mod_arena.c:13, 34`).

**AI record** (0x854 bytes; 9 records from 0x80188B5C; `src/vplus/cars.h:15, 24, 38`). Fields (`secret_routes.c:86-139`; `src/vplus/fixes.c:2871-2878`):

| Offset | Field |
|---|---|
| +0x3B | straight chase |
| +0x458 | special follow-through |
| +0x462, +0x464, +0x466 | three route-point fields (roles not stated) |
| +0x46A | section |
| +0x4FC | stats block |
| +0x5A0 | hp |
| +0x73C, +0x740, +0x744 | position |
| +0x82E | weapon cooldown |

Globals: `aiCarTargets` at 0x801879FC (-1 = nearest player), `aiCarTotal` at 0x8018101C, and the human count at 0x80181014.

**Human record** (0x814 bytes; `fixes.c:7030-7031`; `secret_routes.c:98`; `hud_styles.c:428-534`): stats block +0x14C, hp +0x1F0 and max hp +0x186 (the block's +0xA4 and +0x3A), position +0x6FC/+0x700, route group +0x9C+0x2C, selected weapon +0x7D5, ammo s16[10] +0x7D6, energy +0x7F8 and turbo +0x7FA (both 0-1000). The PC stats block is at car +0x138 (rosetta pilot 01); other PC offsets are unverified.

**Difficulty.** `aiMovementUpdate`'s two fire timers are (8 − level)·60 + 180 and (8 − level)·60 + 120 frames. At levels 11-12 they reach 0 or below, so a lined-up car fired every frame on Roof Tops; the port clamps this (`src/mods/mod_arena.c:272-276`; `secret_routes.c:126-132`). `gameGetLevel` (80129AF8) feeds the "3 * level" and "(8 - level) * 60" formulas (`mod_arena.c:8-9`).

**Level numbers** (sessionSettings 0x8016475C +0x18; `hill_spots.c:11-79`; `docs/SECRET_ROUTES.md:3`; `mod_arena.c:1`): 1 Los Angeles, 2 Moscow, 3 Paris, 4 Amazonia, 5 New York, 6 Antarctica, 7 Holland, 8 Hong Kong, 10 Suicide Swamp, 11 Cyburbia, 12 Roof Tops, 13 mod arenas.

**Roof Tops** (`roof_tops.py:19-20, 24-55`). The 14 sections are A west, A east and A south (7760), platforms P and Q (7440), B (6960), C (7200), the pit (7400), D (8000), D's lower level (7400), E (7520), F and G (7760) and the street (0). The ramps are RMP 0 B→Q, 1 C→D, 2 E→F and 3 F→D.

**Cyburbia.** Retail has two sections: the plaza box (x 9888-23712, y 288-9312, surfaces 0-39) and everything else (surfaces 40-45) (`cyburbia.py:161, 222-223`).

**HUD.** Health colours are green at 41% and up, yellow at 13% and up, orange above 0 and red at 0 (`hud_styles.c:223-230`). The HUD green is `fontSetColor` (80114284) with (36,150,36), where 128 means the font's own colour (`hud_styles.c:208, 622`). The HUD record is 1900 bytes per player (`hud_layout.c:560-575`).

**Effects.** 150 effect sprites of 48 bytes (400 in big builds); when all are in use, new explosions are skipped (`killcam.c:692-696`; `interp.c:86`).

**Views and sound.** `viewSplitScreenMode` 0x801809E4, `viewFov` 0x80180DE4, `rtRearViewActive` 0x801809DC, `hudSplitDivider` 0x80183EE8 (`mirrors.c:24-34`; `hud_layout.c:36-39`); `taskMgrStopAll` 801605B4; loop sounds turbo 0, gun 9, burn/lava 32 (`killcam.c:442-476`).

## Quality, maturity and risks

The route work is engineering grade: a simulator mirrors the game's walk, our re-run matched it, and in-game metrics back it. Cyburbia had 13 stalls against retail New York's 17 and a mean speed of 575 against 379; Roof Tops had 3 falls in 16 cars against New York's 4 (`docs/SECRET_ROUTES.md:50-52, 91-98`).

Risks:

- **Second-hand rules.** The decomp submodule is empty, so the route rules are known only from Python replicas that cover f001 below 2.
- **Missing scripts.** `opt_sections.py` and `val.py` are not shipped (`cyburbia.py:12-13`; `roof_tops_grp.py:1`). `roof_tops.py` needs the retail `TERRAIN` files (`roof_tops_grp.py:3`).
- **Undecoded fields.** GRP bytes 0x000-0x00B, the follow ranges, the link table, the ground class, and RMP f1 and sc.
- **Replay doc drift.** `docs/REPLAYS.md` says 600-frame blocks, writing 4 s behind, and stopping on divergence. The code uses 150-frame blocks, writes final frames, and only counts mismatches (`replay.c:37, 360-361, 675-676`).
- **Wrong count.** `secret_routes.c:13` says 51 Roof Tops points; the data has 52.
- **Memory.** Each snapshot copies the full 16 MB guest RAM (`killcam.c:233-250`; `src/runtime/psx_cpu.h:66`). By our arithmetic rewind needs about 256 MB, against the menu's "about 150 MB" (`vplus.c:88-89`). Not measured.
- **Roof Tops.** Falls remain in fights, and the pit exit may be blocked (`SECRET_ROUTES.md:100-113`).
- **Step rate.** `interp.c:3-4` says 20 steps a second; `replay.c:37` calls 150 frames "about 5 s".
- **By design.** Replays need the same memory layout, and markers show through walls.

## Relevance to the TM2 PC mod

- **N17 (knowledge, tooling).** The format and rules suffice to write `.PTS` and `.GRP` files from scratch. Rule of thumb: "lay out every section so that heading for any of its points works from anywhere in it" (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:97-99`). Port the generator method (graph, greedy-convex sections, cost-model tables, trip simulation) as our own MIT-credited tool that emits files. Flat prototypes can reuse a retail level's ground sections, as Cyburbia did. Effort M; PC parity is pending (rosetta pilot 04, H04).
- **N18 (tooling).** Rewrite the `roof_tops_grp.py` readers, run them on the owner's PC `TERRAIN` files for all 11 stems, and plot each level's sections, floors, route graph, starts and speed table. Keep game data local.
- **F5 (technique port; maybe data reuse).** Suicide Swamp is "the Jet Moto course" (`secret_routes.c:9`); Cyburbia and Roof Tops are TM1 arenas (general knowledge). If the PC files match and the PC game allows computer cars there, OpenTM2's routes could ship as replacement `TERRAIN` files. The fire-timer clamp and New York rules would still need exe patches, and the data licence is open.
- **N13, F2 (knowledge).** The level drives AI strength (fire timers, "3 * level"). `ma_ai_rank` shows the technique: change the level the AI reads only during `aiMovementUpdate`. A 1-10 difficulty could map to levels that way, with lane caps and speed-table values as speed controls (note 10, H02, rosetta pilot 02).
- **N14 (knowledge, technique).** Metrics: falls, stalls in VBlanks, mean speed, sections reached (`docs/SECRET_ROUTES.md:50-51, 91-98`), fire requests (`secret_routes.c:127-137`). Trace fields to find on PC: `fixes.c:2871-2878`. The per-frame car hash is a cheap determinism probe (also N12, H08, H10).
- **N15 (knowledge).** Failure modes: walled chutes, little edge run-out, chasing off a roof, the cascade after a falling car. Fixes: hold points, lane caps, the own-roof chase rule. The 62 hill spots list each arena's main areas.
- **N4 (knowledge).** `aiMovementUpdate` (800E8F38) is the per-car update. Rosetta pilot 02 has already matched its PC twin and listed N4's fix points, so this only cross-checks them.
- **Name tags, built (technique port).** Health bar in the game's colours, distance-scaled size with clamps, culling by draw distance, a lock-on highlight never red in team games, blending between steps for 120/240 fps.
- **D6, D2 (technique port, knowledge).** The mod's built TEXT SIZE could borrow the relayout: intercept HUD primitives, group by screen region, scale per group, round letters from the bottom. OpenTM2 caps HUD size at 150% (`src/settings.c:132-134`), which supports hiding the 200% option (D6). D2: HUD text colour is a `fontSetColor` tint with 128 neutral, which PC menus must apply (rosetta pilot 05).
- **N7-N10 (knowledge).** The 150-sprite effect pool drops explosions when full; measure the PC pool before adding emitters.
- **F4 (knowledge).** The 0x60-byte view-mode rows (mode 4 = mirror) help rosetta pilot 05 find the PC view table.
- **Features the mod lacks (adopt OpenTM2).** The kill cam, rewind and replays need whole-machine snapshots of a deterministic runtime, and the split-screen mirrors re-run the game's renderer per player. On the PC exe only a death or spectator camera ported from `place_camera` (`killcam.c:1055-1158`) is realistic; the rest argues for H11 and H12 (QUESTIONS C1, D1).

## Open questions

1. Are the PC `TERRAIN` files byte-identical to the PS1's (GRP 6036, RMP 6300, PTS a multiple of 24)?
2. Does the PC game allow computer cars on levels 10-12, and share the section-6 defect?
3. What do GRP bytes 0x000-0x00B, the follow ranges, the link table and the ground class do?
4. What does `aiPickLinkNode` do when f001 is 2 or more? Is f001 among the personality fields rosetta pilot 01 located?
5. What unit is the speed table, relative to lane fractions and top speed?
6. Rosetta pilot 02 found the same fire-timer formulas and level-5/6 roof checks in the PC exe; do the 60/120/240 fps builds change those frame-based timers?
7. Is the PC game deterministic for given inputs?
8. Is the step rate 20 a second (`interp.c`) or about 30 (`replay.c:37`)?
9. May OpenTM2's route data be reused, given that the Cyburbia draft came from a fan mod? MIT covers only OpenTM2's own work.

## Task checklist for a future session

- [ ] 1. Re-implement the GRP, PTS and RMP readers and `section_at` in our repo, crediting OpenTM2 (MIT). Commit no game data.
- [ ] 2. On the owner's PC, list the sizes of every `TERRAIN\*.PTS/.GRP/.RMP` (expect 6036, 6300, multiples of 24) and record them in rosetta pilot 04.
- [ ] 3. Dump each PC level's sections and route graph to local JSON; commit only summary tables to H04.
- [ ] 4. Check the PC CYB, SROOF and SWAMP files for the section-6 defect and Roof Tops' lost points.
- [ ] 5. Port the walk simulator with both tie-break variants. Validate it on PC New York: do all trips arrive?
- [ ] 6. Plot every level (sections, points, links coloured by lane, starts) as N18 study sheets.
- [ ] 7. N17 prototype: a flat arena on Holland's ground with 2 sections and about 20 points; generate, simulate, then test in game (needs a PC level-swap method, H04).
- [ ] 8. In the PC exe, find `aiFollowRouteTarget` and `aiPickLinkNode` from the route-point loader, using the 24-byte stride and the +0x354/+0x81D offsets (H03); rosetta pilot 02 already has `aiMovementUpdate`.
- [ ] 9. Confirm in game the PC fire timers and level-5/6 checks that rosetta pilot 02 located (H02).
- [ ] 10. Map the PC car-struct fields from "Game knowledge harvested"; add an AI trace and a per-frame car hash to the test kit (N14, H08, H10).
- [ ] 11. Measure the PC effect-sprite pool before the N7-N10 work.
- [ ] 12. Optional: prototype a PC death or spectator camera from `place_camera`'s five shots; feed the result into QUESTIONS C1.
