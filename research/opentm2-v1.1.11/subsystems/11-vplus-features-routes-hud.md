# Kill cam, replays, mirrors, world marks, HUD layout and styles, hill spots, secret-arena AI routes (OpenTM2 v1.1.11 subsystem notes)

> Scope: OpenTM2's presentation features (final kill cam, photo-mode rewind, replays, split-screen mirrors, markers over cars, adaptive HUD, HUD styles), King of the Hill's hill spots, and the computer-car route data and route generators for the three secret arenas. Files: `src/vplus/{killcam.c, mirrors.c, replay.c, replay.h, world_marks.c, world_marks.h, hud_layout.c, hud_layout.h, hud_styles.c, hill_spots.c, secret_routes.c, cyburbia_route.inc, roof_tops_route.inc}`, `docs/SECRET_ROUTES.md`, `docs/REPLAYS.md`, `tools/routes/{cyburbia.py, roof_tops.py, roof_tops_grp.py}`.

## Summary

This slice holds two kinds of code. The first is the presentation layer that OpenTM2 adds on top of the recompiled PS1 game:

- a final kill cam that re-simulates the last seconds from RAM snapshots;
- a 30-second photo-mode rewind;
- a replay recorder and player (keyframe plus per-frame inputs);
- rear-view mirrors for every split-screen player;
- markers, health bars, names and a lock-on reticle over cars;
- an adaptive HUD that re-lays out the game's own HUD primitives, plus two alternative HUD styles.

All of it rests on one property: the recompiled game is deterministic, given the same RAM and the same inputs (`src/vplus/killcam.c:3-31`).

The second kind is the most valuable part of this slice for the TM2 PC mod: complete, working documentation of the game's computer-car level data, in the files' own byte layout.

- **Route points** (`.PTS`): 24-byte nodes.
- **Sections and route tables** (`.GRP`): 6036 bytes.
- **Surfaces** (`.RMP`): 28-byte entries.
- **The rules that use them:** the section lookup and the route walk.
- **Two Python generators** that author a route from a node graph, cut the map into sections, build the next-node and next-section tables, and check every trip by simulation.

The PC exe loads the same `TERRAIN\<stem>.PTS/.GRP/.RMP` files (`rosetta/README.md` in this repo). So this is direct groundwork for N17 and N18, and a strong lead for F5 (the secret arenas are TM1 and Jet Moto content already on the disc). Maturity is high. Everything is shipped and backed by in-game metrics, except the replay viewer's later steps.

## Files

| File | Lines | Role |
|---|---|---|
| `src/vplus/secret_routes.c` | 146 | Wraps the three secret-arena loaders. Fixes their route data. Applies New York's roof rules on Roof Tops. Clamps the melee straight chase. |
| `src/vplus/cyburbia_route.inc` | 310 | Generated: 127 nodes, 35 sections, both tables, 15 starts, and the code that writes them into guest RAM |
| `src/vplus/roof_tops_route.inc` | 158 | Generated: 52 nodes, tables for roofs 0..12, 19 speed-table changes, 15 starts |
| `tools/routes/cyburbia.py` | 472 | The Cyburbia route generator: the graph, the section partition, the tables, the walk simulator, the C and JSON writers |
| `tools/routes/roof_tops.py` | 381 | The Roof Tops route generator. It reads the retail `SROOF.*` files: run-out lane caps, hold points, speed-table edits. |
| `tools/routes/roof_tops_grp.py` | 70 | Readers for GRP, PTS and RMP, and a line-for-line replica of `worldSectionAt` |
| `docs/SECRET_ROUTES.md` | 121 | The design, the results and the in-game metrics of the three routes |
| `src/vplus/killcam.c` | 1,158 | Snapshots, input recording, the state hash, the kill cam shots, photo rewind, the spectator camera blending, the network state (de)serializer |
| `src/vplus/replay.c` / `replay.h` | 945 / 33 | The `.tm2r` recorder and player, and Options > Replays |
| `docs/REPLAYS.md` | 49 | The replay design (it is marked as a plan) |
| `src/vplus/mirrors.c` | 231 | A rear-view mirror for each split-screen player |
| `src/vplus/world_marks.c` / `.h` | 112 / 36 | The view camera and projection, the lock-on query, the car places as drawn |
| `src/vplus/hud_layout.c` / `.h` | 858 / 17 | The adaptive HUD: rewrites the HUD's order table per view; the dividers; the one-view mirror placement |
| `src/vplus/hud_styles.c` | 1,114 | The TM:Black and TM2012 HUD styles, the kill-feed icons, the world marks drawing, the hill box, the tournament podium |
| `src/vplus/hill_spots.c` | 97 | King of the Hill: 5-8 chosen hill spots per arena, for arenas 1-8 |

Supporting reads, of the cited lines only:

- `src/mods/mod_arena.c:1-44, 255-285`
- `src/vplus/fixes.c:2112-2160, 2863-2885, 6750-6800, 7013-7059`
- `src/vplus/cars.h:1-38`
- `src/vplus/interp.c:1-40, 86`
- `src/settings.c:100-147, 250-284`
- `src/vplus/vplus.c:82-89`
- `assets/mods/arenas/_TEMPLATE/GUIDE.txt:15-18, 86-111`
- `tools/test/compare_builds.py:109, 137-138, 177`

## How it works

### 1. The level AI data: route points, sections, surfaces

The game loads three files per arena into fixed guest-RAM tables (PS1 addresses):

- `TERRAIN\X.PTS` into `aiRouteNodes` at 0x801B1DE8 (140 × 24 bytes);
- `X.GRP` into `worldSectionGrpFile` at 0x801A9848 (6036 bytes);
- `X.RMP` into `worldSurfaces` at 0x801B0418 (225 × 28 bytes).

Sources: `src/mods/mod_arena.c:29-44`, `GUIDE.txt:15-17`.

The arena loaders are `arenaLoadSuicideSwamp` 80119F4C, `arenaLoadCyburbia` 80119F94 and `arenaLoadRoofTops` 80119FDC. Each loads the PTS, then the GRP, then the RMP (`src/vplus/secret_routes.c:2-4`).

**Coordinates.** x and y lie on the ground plane and z points up (`tools/routes/roof_tops.py:12`; `src/vplus/world_marks.h:34`). The data are integer world units:

- the Cyburbia street grid is 2400 apart;
- the Roof Tops roofs sit at z = 6960-8000 over a street at 0.

**Route point (24 bytes;** `tools/routes/cyburbia.py:15-16`, `src/vplus/cyburbia_route.inc:263-273`**):**

| Offset | Type | Field |
|---|---|---|
| +0x00 / +0x04 | s32 | x, y |
| +0x08 | s16 | z (the ground, or the ramp height for a point on a ramp) |
| +0x0A | s16[4] | next: the linked node ids (directed links) |
| +0x12 | s8[4] | lane per link = its top speed: -2 a quarter, -1 a third, 0 half, 1 two thirds, 2 full (`docs/SECRET_ROUTES.md:26-28`) |
| +0x16 | u8 | the link count (1-4) |
| +0x17 | u8 | the section ("route group") the point belongs to |

The node count is at `aiRouteNodeCount` 0x80180AD8. The start points are kept in three tables:

- `startNodeList`, s16[15], at 0x801B2B28;
- their "taken" flags, u8[15], at 0x801B2B46;
- their count, u8, at 0x801B2B55.

The start points must be nodes 0..14 (`cyburbia_route.inc:274-280`).

**GRP (6036 bytes, 35 section slots;** `tools/routes/roof_tops_grp.py:5-19`, `cyburbia_route.inc:282-309`**):**

| Offset | Shape | Field |
|---|---|---|
| +0x000..+0x00B | ? | not decoded (unknown) |
| +0x00C | {s32 x, y, floor}[35] | box origin (the lower corner) and floor height |
| +0x1B0 / +0x23C | s32[35] / s32[35] | box width (x) / depth (y) |
| +0x2C8 / +0x30E | s16[35] / s16[35] | sin / cos of the box rotation (4.12; 0 / 4096 = none) |
| +0x354 | s8[35][35] | next node [my section][target section]: the exit point in my section; -1 = chase the target directly |
| +0x81D | s8[35][35] | next section [mine][target]: the section after mine on the way |
| +0xCE6 | s8[35][35] | "link table" (0 = off in both new routes; meaning not decoded) |
| +0x11AF | u8[35] | `aiRouteFollowRanges` (0x57 in Cyburbia's sections; meaning not decoded) |
| +0x11D2 / +0x11F5 / +0x1218 | u8[35] each | rotated / hasFloor / hasDrop (hasDrop limits link picks to the car's own section) |
| +0x123B / +0x125E | u8[35] / u8[35] | shape (0 box, 1 pointed hexagon, 2 triangle) / ground class |
| +0x1281 | u8[35][35] | speed table [from section][to section] |
| +0x174A / +0x176D | u8[35] / u8[35] | the first / last surface (RMP index) the section probes |
| +0x1790 | u8 | section count (`worldSectionAt` reads it; `terrainSectionCount` 0x80180AD4 is a copy) |

**RMP surface (28 bytes, `<BBhhhhh4hii`;** `roof_tops_grp.py:65-70`**):**

- type u8 (0 = a planar ramp), f1 u8, sc s16 (f1 and sc are not decoded);
- w, l (s16);
- sin, cos (s16);
- the corner heights h0..h3 (s16);
- the origin x, y (s32).

The generator models a surface's height as the bilinear blend of the four corners over the rotated box (`roof_tops.py:132-138`). That is the tool's model, not verified against the game's own routine.

**Section lookup** (`worldSectionAt` 800EFF34, replicated "line for line" in `roof_tops_grp.py:22-56`):

1. Walk the sections in index order, with z raised by 80.
2. A box counts if (x, y) falls in it, after the optional 4.12 rotation. Shape 2 keeps the triangle under the diagonal. Shape 1 keeps a hexagon with pointed left and right quarters.
3. The first matching box whose floor is below z+80 wins. Otherwise the last matching box wins, and with no match the last section wins.

So the index order is a priority, stacked levels are told apart by floor height, and the last section is the catch-all. Roof Tops' 13 is "the street". Cyburbia's `ring_e_s` is "also the fallback for any point outside every box" (`cyburbia.py:167`).

### 2. How a computer car follows a route

The decomp sources are not in the archive. The behaviour below is the generators' replica of `aiFollowRouteTarget` 800F7D54 and `aiPickLinkNode` 800F7B00 (`cyburbia.py:258-291`, `roof_tops.py:167-177`), plus `docs/SECRET_ROUTES.md:41-45`.

1. If the target is in my section, or `next[mine][theirs]` is -1, aim at the target itself.
2. Otherwise aim at the exit node `next[mine][theirs]`. Once standing on it, aim at a successor that lies in `next_section`. Retail takes the first match when `GsGetWorkBase_0()&1`, else the last (`cyburbia.py:271-272`).
3. At each node take the successor nearest the aim point (squared distance). Going back to the previous node costs +80 and is allowed at most 3 times in a row. With hasDrop set, only successors in the given section count; if none qualifies, the first link is taken. Ties go to the first link in stored order, so the generator sorts links by direction: east, north, west, south (`cyburbia.py:126-134`).

Other rules:

- **Speed table** (`aiRouteSpeedLimit`): it applies while my section differs from my next point's. The car throttles (and turbos) below the value and brakes above 1.25× it. 0 means no forced speed. Retail SROOF has 60 everywhere and 110/120 on jump pairs. New York uses 0 on flat crossings and 30-50 on drops (`roof_tops.py:111-124`).
- **Node 0:** Dark Tooth's Hong Kong warp test can fire at node 0 when the car's section is 4 or higher and warps are on. Keep node 0 in a low section (`cyburbia.py:236-237`).
- **New York roof rules** (level 5): `aiShouldChaseDirect` 800EBB74 allows a straight chase only toward a target on the car's own roof. `aiNearSectionEdge` 800F02D0 brakes within 480 of a section edge; it is active on New York and Antarctica (`secret_routes.c:69-80`).

### 3. How the routes were generated (tools/routes)

**Cyburbia** (`cyburbia.py`):

1. **The graph.** Nodes are named. A road class sets the lanes:
   - 2 for straights and intersections;
   - 1 for corners and bridge ends;
   - 0 for fork branches and wiggles.

   A link's lane is the lower class of its two ends (`:22`, `:252`). The street grid sits on a 2400 grid (`:57-74`). Links are chains of two-way edges plus two one-way plaza entries (`:81-124`).
2. **The draft.** A fan mod's 173-node route was the starting point, "used only for where the roads are". The generator removes parked and doubled nodes, keeps one junction per fork, and moves points off walls and tunnel mouths (`:6-13`). In-game logs justify specific cuts. For example, the plaza's x 19200 chute throws cars into a walled pocket, so it is unlinked (`:119-123`).
3. **The sections.** Section 0 is retail's plaza box exactly (surfaces 0-39). The 24 street rectangles are cells of a 13 × 7 grid, merged so that:
   - a section's nodes span at most 4900;
   - the section is "greedy-convex": the car's walk between any two of its nodes stays inside it.

   The merge list comes from an `opt_sections.py` that is not shipped (`:159-221`). The 10 ring pieces are huge boxes out to ±40000. Every non-plaza section reuses retail's section-1 ground (surfaces 40-45) "so the wheels behave as before" (`:222-223`; `SECRET_ROUTES.md:35-37`).
4. **The tables.** For each pair (S, T), every exit node e of S and every neighbour section F is scored as:

   mean greedy walk inside S to e + the worst, over e's successors f in F, of (|ef| + the shortest path from f into T).

   The worst successor counts because the game picks one of them. The cheapest (e, F) fills `next[S][T]` and `next_section[S][T]`. The diagonal holds -1 and S (`:314-344`). A loop check follows the section chain (`:346-359`).
5. **The order and the output.** Starts become ids 0-14; the rest are sorted by (section, y, x). The writer emits the C `.inc`, and `--json` adds a validator and plot file (`:242-254`, `:361-469`).

**Roof Tops** (`roof_tops.py`, which needs the disc's extracted `TERRAIN` folder in `TM2_TERRAIN`):

- **Kept from retail:** all 14 sections.
- **The points:** 52 hand-placed points, including retail's 9 starts. Starts 0 and 7 were moved after the first in-game run (`:24-55`, `:104-108`).
- **The links:** each link has a kind (roof, jump, drop, ramp, pit). Jumps follow New York's pattern: a run-up point about 900 before the edge, and a landing about 850 past the far edge (`SECRET_ROUTES.md:63-66`).
- **Lane caps by run-out:** a lethal ray is cast in 25-unit steps to the street. The lane is capped at 1 under 1500 units of run-out, at 0 under 1200, and at -1 under 900 (`:146-158`, `:243-251`).
- **The tables:** the same cost model, with the in-section filter. Retail's next section is kept when it is within 15% of the best (`:203-236`).
- **Hold points:** cells with no drivable way (a target in the street, the pit, or the 7400 level under D) become a hold point on the car's own roof. Before, one falling car pulled every chaser off the edge after it (`:253-285`).
- **Speed-table edits:** 19 entries change (`:114-126`).

**Independent check (for this note).** Our own script re-implemented the walk above on the shipped Cyburbia tables, parsing the `.inc` as text. The results:

- all 16,002 node-to-node trips arrive, under both retail tie-break variants;
- the median trip equals the shortest path; the 90th percentile is 1.212× it and the worst 5.0×;
- there are no section-chain loops;
- Cyburbia has 324 directed links, of which only the 2 plaza entries are one-way, with lanes {0: 44, 1: 32, 2: 248};
- Roof Tops has 131 links, of which 19 are one-way (the jumps, drops, ramps and the pit exit). Its 3 pit nodes are reachable only by falling, as designed.

This confirms `SECRET_ROUTES.md:47-48`.

### 4. The per-arena fixes (secret_routes.c)

The retail routes are unfinished. Every node's section byte is 6, so a car's own section never matched its route (`secret_routes.c:5-6`).

- **Suicide Swamp** keeps its 8 points. The fix writes the section bytes 0,0,0,0,0,1,1,1 and joins the two sections through the corridor: next node 4 for 0 → 1, and node 5 for 1 → 0 (`:45-53`).
- **Cyburbia** gets the whole new route (`:55-60`).
- **Roof Tops** gets the new route (`:62-67`). Two more rules apply there:
  - the session level (sessionSettings 0x8016475C +0x18) reads as 5 during `aiShouldChaseDirect` and `aiNearSectionEdge`;
  - a wrapped `aiMovementUpdate` 800E8F38 clears the straight chase (AI +0x3B) and the landed special's follow-through (AI +0x458) when the target is on another roof (`:69-146`).

In the same wrapper, levels past 8 read as 7 for the AI's fire timers (`:126-132`, explained below).

### 5. Final kill cam and photo-mode rewind (killcam.c)

**When the kill cam runs.**

- At every frame start (`SetFrameStart`), the battle's inputs are recorded. For each human (up to 16) there are four words: the pad (active low), steering, the easy buttons and the throttle (`:100-101`, `:357-373`).
- An FNV-1a hash of every car record is recorded with them. It covers the human records with their camera bytes masked, and all AI records (`:152-160`; `cars.h:28-37`).
- A full machine snapshot is taken every 15 frames, and 10 are kept. A snapshot holds the 16 MB guest RAM, the scratchpad, the CPU, the clocks, the interrupts and events, and the port's registered blocks (`:43-58`, `:233-270`, `:814-821`).
- The kill cam triggers when the round's end is scheduled within 120 frames of a car's destruction (`:428-440`).

**What it shows.**

- 50 frames after the kill, the present is saved. The machine is restored from the newest snapshot at least 42 frames before the kill, and frames −42..+39 are replayed with the recorded inputs.
- This happens three times. Each pass uses another of five shots: orbit, aerial, chase, the shot's flight path, and low (`:47-48`, `:219-221`, `:823-844`).
- Each pass is checked frame by frame against the recorded hashes (`:757-760`).
- The camera writes a world camera object: the eye at +0xA8 (s32 ×3), and the angles at +0xA0 pitch, +0xA2 roll and +0xA4 yaw, at 4096 per turn. Its parent is set to identity (`:874-877`, `:1152-1157`).
- The eye is kept above `worldGroundHeightAt` 800EF340 and in front of walls, using `portVisualCameraWall` (`:1103-1151`).

**Photo-mode rewind** uses the same machinery: 16 snapshots, 2 s of VBlanks apart, about 32 s back. It fast-forwards unseen to the chosen moment (`:498-639`, `:787-795`).

**Spectating** reuses the shots with a new one every 240 VBlanks. An eased camera flight takes 0.35 s plus distance/6000 and arcs up to 800 high (`:882-904`, `:953-1007`).

**The network state.** `killcam_state_save` and `killcam_state_load` serialize the machine for network joins. The format starts with the magic "TM2S" and version 1, and its layout hash covers the port's blocks (`:274-343`).

**A note on time.** `src/vplus/interp.c:3-4` says the game steps 20 times a second. At that rate the kill cam's frame counts mean 2.1 s before the kill and 1.95 s after it. The killcam comments ("a quarter second", "a second after") imply other rates, so treat the seconds as approximate.

### 6. Replays (replay.c)

**The file.** It is written to `replays/auto_YYYYMMDD_HHMMSS.tm2r` and starts with the magic `OTM2RPL1`. Chunks follow, each a tag byte, a u32 length and the bytes (`:9-17`, `:81-89`, `:191-210`):

| Tag | Contents |
|---|---|
| `H` | Text lines: `format = 1`, `version`, `layout = <rc_layout_id>-<state hash>`, `date`, `online`, `vp <key> = <value>` for every Vanilla Plus switch, and `mod = <uid> <fingerprint> <name>` (`:168-190`) |
| `B` | The battle start: `battle`, `arena`, `players here`, `survival`, `live`, the optional mod arena and music, and `name N = ...` (`:330-346`) |
| `M`, `T` | The raw `MatchSetup` and `GameType` structs (`:347-348`) |
| `A` | `arena = N`, taken from the keyframe (`:259-264`) |
| `K` | A u32 frame, then the network's packed state (zero runs, then deflate; about 3 MB per `REPLAYS.md:26-30`), packed on a thread (`:220-275`) |
| `F` | u32 first frame, u32 count, u32 raw length, then the deflated (level 6) frames. Each frame is a u32 cars hash, a u64 mask (bit 4·human+kind), and one u32 per set bit. Blocks are 150 frames (`:37`, `:110-140`). |
| `E` | `frames = N`, `result = ...` (`:376-395`) |

**When frames are written.** A frame is written only once it is final, that is, once rollback can no longer change it (`:359-361`).

**Playback.**

1. The file's settings and mods are applied, and the player refuses to start if a mod is missing.
2. The session settings and car numbers are poked from the keyframe's RAM.
3. The game loads the arena, and the keyframe replaces the machine at frame 1.
4. The recorded inputs are fed through `killcam_input` (`:691-707`, `:734-783`).

Each frame's hash is compared, and a mismatch is logged and counted (`:670-681`). R2 and L2 set the speed from 50% to 400% (`:653-669`).

**Settings and compatibility.** The `[replays]` INI section holds `record` (on by default) and `keep` (10-200, default 20; renamed files are never pruned) (`:40-42`, `:63-74`, `:92-107`). Another version can play a file only at the same layout string (`:142-166`).

### 7. Rear-view mirrors (mirrors.c)

**The retail mirror.** The game draws one mirror, through view slot 1 in view mode 4: view 0's camera turned 180°. It is 101×30 inside a 2-pixel black frame (`:1-14`, `:33-34`).

**Per-player mirrors.** The port draws one per split-screen player:

1. Copy view-mode row 4 into row 13 and resize it.
2. Turn the player's camera: yaw +0x800, pitch −56.
3. Make `viewGetMode` (801562B8) answer 4. Mode 4 gives the shorter far distances and the flipped back-face test.
4. Call the draw functions: `viewProc` 80155E80, `streaksDraw` 800D8230, `fxSpritesDraw` 80110BE4, `debrisDraw` 8014B484 and `renderScene` 80152284.
5. Draw a black frame of 4 `POLY_F4`, then restore everything (`:124-203`).

The rear-view button cycles Full, Small (70%) and Off per player (`:44-72`). The "car" mirror height uses `portVisualMirrorEye` and `portVisual` bit 9 (`:146-153`).

### 8. Markers over cars (world_marks.c, hud_styles.c)

**Projection.** For each view the code reads:

- the eye, from `viewEyePositions`;
- the 4.12 rotation, from `viewMatrices`;
- the projection scale and size, from the `viewModeTable` row of 0x60 bytes: +0x08 hx, +0x0C hy, +0x18 w, +0x1C h;
- the GTE offsets, from ctrl regs 24-26 (`world_marks.c:5-45`).

A point projects as o = M·(p + eye). It is behind the camera if o.z < 16; otherwise its screen position is (cx + o.x·hx/o.z, cy + o.y·hy/o.z) (`:47-56`).

**Lock-on.** The lock-on reticle asks the game's own `weaponFindTargetAhead` 80109F94: the nearest car in the cone ahead, within 8000 units. The query is made only when the selected HUD slot 0-2 (special, fire, homing) has ammo (`:58-83`).

**Drawing** (`hud_styles.c:983-1114`):

- a downward triangle in the car's team or radar colour, red when the car is locked on (never red in team games);
- a health bar, drawn in the game's health colours;
- a name in the game's font 2, for players only, all cars, or none.

The size follows the distance (half-width 7·hx/d, clamped to 2.2-7.5). Markers are culled at 9000, 17000 or 33000 by draw distance. There is no occlusion test, so markers show through walls. Mark positions are blended between steps at 60 fps (`:952-981`).

### 9. Adaptive HUD and HUD styles (hud_layout.c, hud_styles.c)

**The interception.** While a HUD is drawn, the wrapped `DrawOTag` (80141A30) walks the HUD's order table and copies each GP0 primitive into the port's own list at 0x80DD2000 (`hud_layout.c:697-741`, `:504-520`).

**Groups.** Each primitive is assigned a group by its position in the game's layout. There are three layouts: 320×240, 160×240 and 320×120 (`:45-72`). The groups are:

- the radar and target, top left;
- the health, top right;
- the turbo and lives, bottom left;
- the energy and weapons, bottom right;
- the message line, top middle;
- the mirror frame.

**Scaling** (`:78-180`):

- Each group keeps its offset from its corner. It is scaled by the user's size (50-150%) and the view size.
- The radar shrinks most, with a scale clamped to 0.5-1; the other groups use √k, clamped to 0.7-1.
- Sprites become scaled textured quads (`:614-676`).
- A self-measuring loop nudges the message bar, the kill feed and the bottom-left group into line each frame. It uses a 0.75-unit dead band and resets past 40 (`:190-255`).

**Dropping parts.** Individual HUD parts can be hidden by their offsets in the 1900-byte HUD record (`:560-575`; `hud_styles.c:50-57`).

**The two styles.** TM:Black and TM2012 drop the game's health, energy, weapon and turbo parts. They redraw those parts from the car record, using the game's own weapon icons and fonts (`hud_styles.c:428-534`).

### 10. Hill spots (hill_spots.c)

There are 61 hand-picked King of the Hill spots: 8 for each of arenas 1-8, except 6 for Moscow. Each is an (x, y, ground z) taken from route points, one per area of the arena, at least 2500 apart, and checked in game (`:1-5`, `:9-97`).

The rest of the mode lives in `fixes.c`:

- the hill radius is 700 (`src/vplus/fixes.c:6761`);
- a route point is used when an arena has no spots;
- the computer cars drive to the nearest hill, using the route's aim point (`:6750-6800`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Secret-arena computer cars | Swamp, Cyburbia and Roof Tops become playable with computer cars | `src/vplus/secret_routes.c:45-67` | shipped |
| Cyburbia route | 127 nodes, 35 sections, 15 starts; every trip arrives in simulation | `src/vplus/cyburbia_route.inc:1-310` | shipped |
| Roof Tops route and rules | 52 nodes, jumps, holds, speed edits, New York roof rules | `src/vplus/roof_tops_route.inc:1-158`; `src/vplus/secret_routes.c:69-146` | shipped |
| Route generators | Graph authoring, section partition, tables, walk simulator, C/JSON output | `tools/routes/cyburbia.py:242-469`; `tools/routes/roof_tops.py:203-304` | shipped (two helper scripts missing) |
| Final kill cam | 1-3 passes of the last kill from random shots, checked frame by frame | `src/vplus/killcam.c:647-845`; `src/vplus/vplus.c:82-83` | shipped |
| Photo-mode rewind | Up to about 32 s back, play from any moment | `src/vplus/killcam.c:498-639` | shipped |
| Spectator cinematic, camera flights | Kill cam shots while spectating; eased flights to a new car | `src/vplus/killcam.c:882-904, 953-1007` | shipped |
| Replays | Auto-record every match; Options > Replays (watch, rename, delete, start from a battle); speed 50-400% | `src/vplus/replay.c:306-362, 606-707, 809-933` | partial (the viewer's step 4 of `docs/REPLAYS.md:44-49` is unclear) |
| Split-screen mirrors | A mirror per player: Full, Small or Off; optional car-roof eye | `src/vplus/mirrors.c:124-231` | shipped |
| Enemy markers, names, health | Triangles, bars and names over cars, distance-scaled | `src/vplus/hud_styles.c:1034-1111` | shipped (off by default) |
| Lock-on reticle | Four red arcs round the homing target | `src/vplus/hud_styles.c:1071-1085`; `src/vplus/world_marks.c:58-83` | shipped (off by default) |
| Hunted/Juggernaut diamond, hill box, podium | World-space marks sorted into the 3D order table | `src/vplus/hud_styles.c:645-704, 706-933, 997-1033` | shipped |
| Adaptive HUD | Per-view relayout, size 50-150%, raised top, part toggles | `src/vplus/hud_layout.c:78-180, 560-694` | shipped |
| HUD styles TM:Black / TM2012 | Alternative HUD drawn from the car's state | `src/vplus/hud_styles.c:428-534` | shipped |
| Kill-feed pictures | `art/feed_*.png` through HD texture slots 7-10 | `src/vplus/hud_styles.c:295-385` | shipped |
| King of the Hill spots | 61 spots over arenas 1-8 | `src/vplus/hill_spots.c:9-97` | shipped |

## Game knowledge harvested

All addresses are PS1 RAM (USA). The code does not carry over to the PC exe; the facts and formats do.

**Formats:**

- route point 24 bytes; GRP 6036 bytes; RMP 28 bytes; layouts as in section 1 (`tools/routes/roof_tops_grp.py:5-70`; `cyburbia_route.inc:255-310`);
- limits: 140 points, 35 sections, 225 surfaces, 15 starts (nodes 0-14), 4 links per point (`docs/SECRET_ROUTES.md:120-121`; `GUIDE.txt:88-95`).

**The route-following rules:** see section 2. The +80 penalty for going back and the 3-repeat cap are at `roof_tops.py:167-177`.

**AI record** (0x854 bytes, 9 records from 0x80188B5C; `cars.h:23-38`):

| Offset | Field |
|---|---|
| +0x3B | straight chase |
| +0x458 | special follow-through |
| +0x462 / +0x464 / +0x466 | the previous / current / next route node |
| +0x46A | section |
| +0x4FC | stats block |
| +0x5A0 | hp |
| +0x73C / +0x740 / +0x744 | x / y / z |
| +0x82E | weapon cooldown |

Sources: `secret_routes.c:86-139`; `fixes.c:2870-2879`.

Related globals:

- `aiCarTargets` s32[], at 0x801879FC (-1 = the nearest player);
- `aiCarTotal` 0x8018101C;
- `humanCarTotal` 0x80181014.

**Human record** (0x814 bytes):

| Offset | Field |
|---|---|
| +0x9C | car state (destroyed); its +0x2C is the route group |
| +0x186 | max hp |
| +0x1F0 | hp |
| +0x6FC / +0x700 | x / y |
| +0x7D4 | special |
| +0x7D5 | selected weapon |
| +0x7D6 | ammo s16[10] |
| +0x7F8 | energy (0-1000) |
| +0x7FA | turbo (0-1000) |
| +0xEA / +0xEC | fire / energy attack |

Sources: `hud_styles.c:431-437`; `killcam.c:669-705`; `world_marks.c:64-67`; `secret_routes.c:98`. The stats block holds hp at +0xA4 and max hp at +0x3A (`fixes.c:7029`).

**Difficulty:** `aiMovementUpdate` has two fire timers, (8 − level)·60 + 180 and + 120 frames. They reach 0 at levels 11 and 12, so a lined-up car fires every frame there. That is a retail bug, clamped by the port (`src/mods/mod_arena.c:272-276`; `secret_routes.c:126-132`). The AI's strength scales with the level number (`SECRET_ROUTES.md:115`).

**Level numbers** (sessionSettings 0x8016475C +0x18):

| Number | Arena |
|---|---|
| 1 | Los Angeles |
| 2 | Moscow |
| 3 | Paris |
| 4 | Amazonia |
| 5 | New York |
| 6 | Antarctica |
| 7 | Holland |
| 8 | Hong Kong |
| 10 | Suicide Swamp |
| 11 | Cyburbia |
| 12 | Roof Tops |

Sources: `hill_spots.c:4-79`; `SECRET_ROUTES.md:3`.

**Level geometry facts:**

- Roof Tops has 14 sections (`roof_tops.py:19-20`):
  - roofs A at 7760 (split into A west, A east and A south);
  - platforms P and Q at 7440;
  - B at 6960, C at 7200, D at 8000, E at 7520, F and G at 7760;
  - the pit and the D-box level at 7400, under D;
  - the street at 0 (section 13).
- Roof Tops has four ramps, RMP 0-3 (`roof_tops.py:34-48`).
- Retail Cyburbia has 2 sections: the plaza box (x 9888-23712, y 288-9312, surfaces 0-39) and everything else (surfaces 40-45) (`cyburbia.py:161, 222-223`).

**Rendering and HUD:**

| Fact | Detail | Source |
|---|---|---|
| Health colours | (`UAdashHealthColor`): green ≥41%, yellow ≥13%, orange >0, red at 0, with their RGB ends | `hud_styles.c:223-230` |
| HUD green | `fontSetColor` 80114284 (36,150,36); 128 = the font's own colour | `hud_styles.c:208, 622` |
| Font functions | `fontStringWidth` 8011355C, `fontSpritePrintXY` 801139D8; font 2's draw mode at 0x80181E28 | `hud_styles.c:209-216` |
| HUD record | 1900 bytes per player: health 0x24-0x6C, energy 0xB4-0xFC, weapons 0x100-0x5D0, speedometer 0x5D0-0x620 and 0x670-0x6B8, turbo 0x6B8-0x70C | `hud_styles.c:50-57`; `hud_layout.c:560-575` |
| Effect sprites | 150 × 48 bytes (400 in big builds); new explosions are skipped when the pool is full | `killcam.c:677-698`; `interp.c:86` |
| Mirror and view globals | `viewSplitScreenMode` 0x801809E4, `viewFov` 0x80180DE4, `renderMirrorFrames` 0x8018138C/0x8018140C, `renderBufferRearView` 0x80180EEC, `rtRearViewActive` 0x801809DC, `hudSplitDivider` 0x80183EE8 | `mirrors.c:24-27, 79-80`; `hud_layout.c:36-37`; `hud_layout.c:810-816` |
| Game state | the `rand()` seed at 0x80009010; `carSlotObjects` 0x80187AD4 (object position +0xA8) | `killcam.c:50, 189` |
| Sound | `taskMgrStopAll` 801605B4; loop ids turbo 0, gun 9, burn/lava 32 | `killcam.c:451-476` |

## Quality, maturity and risks

**The route work is engineering-grade.** The offline simulator mirrors the game's walk, and our independent re-run reproduced the published numbers. In-game metrics back the result:

- Cyburbia: 13 stalls against retail New York's 17, mean speed 575 against 379;
- Roof Tops: 3 falls in 16 cars against New York's 4 (`SECRET_ROUTES.md:50-52, 91-98`).

**Risks and gaps:**

- **No decomp source.** The decomp submodule is empty, so `aiFollowRouteTarget` and `aiPickLinkNode` are known only through the Python replicas.
- **Missing helper scripts.** `opt_sections.py` and `val.py` are referenced but not shipped (`cyburbia.py:12-13`; `roof_tops_grp.py:1`).
- **Retail data needed.** `roof_tops.py` needs the retail `TERRAIN` files (`roof_tops_grp.py:3-4`).
- **Undecoded fields.** The GRP header bytes 0-0xB, the follow ranges, the link table, the ground class, and RMP `f1` and `sc`.
- **Doc drift in the replay design.** `REPLAYS.md` says "blocks of 600", writing "4 seconds behind", and that a replay "stops" when it diverges. The code uses 150-frame blocks, writes once frames are final, and only logs divergence (`replay.c:37, 359-361, 670-681`).
- **A wrong count.** `secret_routes.c:13` says Roof Tops has 51 points; the data has 52.
- **Memory.** Photo rewind keeps 16 snapshots of 16 MB (`killcam.c:214-216`; `src/runtime/psx_cpu.h:66`), but the menu says "about 150 MB" (`vplus.c:89`).
- **Remaining Roof Tops issues.** Falls in fights, and a possible pit trap (`SECRET_ROUTES.md:100-113`).
- **Replay compatibility.** Replays play only on the same memory layout.
- **Markers through walls.** The markers ignore occlusion, which is a design choice.

## Relevance to the TM2 PC mod

- **N17 (prototype levels with AI node layouts): knowledge plus tooling.**
  - The three formats and the section rules are complete enough to write `.PTS` and `.GRP` files from scratch. `GUIDE.txt:97-99` gives the rule of thumb: "lay out every section so that heading for any of its points works from anywhere in it."
  - Port the generator pipeline (graph, greedy-convex sections, cost-model tables, walk simulation) as our own MIT-credited tool, emitting files instead of C.
  - Flat arenas and ramps can reuse retail ground sections, as Cyburbia did.
  - Effort M, confidence high on the PS1 side. PC parity is pending rosetta pilot 04 and handoff H04.
- **N18 (level structure study): tooling.**
  - Run the `roof_tops_grp.py` readers, rewritten in our repo, on the owner's PC `TERRAIN\*.PTS/.GRP/.RMP` for all 11 stems.
  - Per level, record the sections, floors, shapes, route graph, starts and speed table, and plot them.
  - Keep the data local; commit only the derived summaries.
- **F5 and D9 (TM1 and Jet Moto content): technique port, possibly data reuse.**
  - Suicide Swamp is "the Jet Moto course" (`secret_routes.c:9`). Cyburbia and Roof Tops are TM1 arenas (general knowledge, not stated in these files).
  - The PC exe names `SWAMP`, `CYB` and `SROOF` terrain files. If the PC data is byte-compatible and the PC game allows computer cars there, OpenTM2's routes could ship as replacement `TERRAIN` files. They would need the New York rule and fire-timer patches to match.
  - Confidence low-medium until checked.
- **N13 and F2 (difficulty 1-10): knowledge.**
  - The fire timers scale with the level; the level-number formulas are in `mod_arena.c:8-9`.
  - The route lane caps and the speed table are a natural "speed/aggression" control per level.
  - Cross-reference note 10 and handoff H02.
- **N14 (bot driver and metrics): knowledge and technique.**
  - The PS1 record offsets give candidate fields to find in the PC car struct (stats block at car +0x138 per rosetta 01, against PS1 human +0x14C).
  - The AI trace format (position, section, route nodes, health, target) and the metrics (falls, stalls in VBlanks, mean speed, sections reached) are a ready KPI set.
  - The per-frame FNV-1a car-state hash with masked camera bytes is a cheap determinism and desync probe for the PowerShell kit (also N12 and H08).
- **N15 (per-level guides, stronger AI): knowledge.**
  - The route pitfalls already found: walled chutes, edge run-out, chasing a target off a roof, give-up loops.
  - The New York rules, as patterns.
  - The 61 hill spots as each arena's "best battlegrounds", which are candidate tactical points.
- **N4 (AI freeze): knowledge.** `aiMovementUpdate(ai)` (800E8F38) is the per-car movement entry. Its PC twin is the natural gate for "freeze" and "no driving".
- **Name tags (built): technique port.** Upgrade ideas from the markers:
  - a health bar;
  - distance scaling with clamps;
  - culling by draw distance;
  - lock-on highlighting, never red in team games;
  - an integer-texel font scale;
  - blending between frames at high fps.

  Both implementations show through walls.
- **N1, D2 and D6 (HUD text, TEXT SIZE): technique port and knowledge.**
  - Intercepting HUD primitives, grouping them by screen region and scaling per group, with bottom-aligned letter rounding (`hud_layout.c:617-624`), maps well to the TEXT SIZE work. OpenTM2 caps the HUD size at 150% (`src/settings.c:132-134`).
  - For D2: the PS1 tints HUD text by sprite modulation (`fontSetColor`, where 128 = neutral). The PC 2D path must apply that colour.
- **N7-N10 (fire everywhere): knowledge.** Retail has a fixed pool of 150 effect sprites; when it is full, new explosions are dropped. Measure the PC pool before adding smoke and fire emitters.
- **F4 (far view freeze): knowledge.** The structure of the view-mode table (0x60-byte rows: H, the clip, w, h, x, y; mode 4 = mirror) helps rosetta pilot 05 find the PC view table.
- **Features the mod lacks entirely: reason to adopt or contribute to OpenTM2 (H11, H12).** The kill cam, rewind, replays and split-screen mirrors depend on whole-machine snapshots of a deterministic recompiled runtime. On the PC exe only a cinematic death or spectator camera (a technique port of `place_camera`, `killcam.c:1055-1158`) is realistic.

## Open questions

1. Are the PC `TERRAIN\*.PTS/.GRP/.RMP` files byte-identical to the PS1 disc's? Is the GRP 6036 bytes, the RMP 6300, and the PTS a multiple of 24?
2. Does the PC game allow computer cars on levels 10-12? Does its retail route data carry the same "section 6" defect?
3. What do GRP +0x000-0x00B, the follow ranges (0x57), the link table (+0xCE6) and the ground class (+0x125E) do?
4. What unit is the speed table (0-120), and how does it relate to the lane fractions and the car's top speed?
5. Does the PC exe have the same fire-timer formula and level-5/6 roof checks? Are the timers counted in frames that our 60/120/240 fps builds change?
6. Is the PC game deterministic for given inputs? That decides whether replays and reproducible bot metrics are feasible.
7. What is the game's true step rate? `interp.c:3-4` says 20 per second, but the comments in `killcam.c` and `replay.c` imply 30 or 60.
8. Where do hp, energy, turbo, the weapon slot and the ammo sit in the PC car struct, relative to the stats block at +0x138?

## Task checklist for a future session

- [ ] 1. Read `tools/routes/roof_tops_grp.py` and re-implement its GRP, PTS and RMP readers and `section_at` in our repo, MIT-credited. Do not copy any game data.
- [ ] 2. On the owner's PC install, list the sizes of every `TERRAIN\*.PTS/.GRP/.RMP`. Check GRP = 6036, RMP = 6300 and PTS mod 24 = 0. Record the results in rosetta pilot 04.
- [ ] 3. Dump each PC level's sections (box, floor, shape, rotation, hasFloor, hasDrop, surfaces) and route graph to a local JSON. Commit only a summary table per level (counts, height bands, start-point count) to H04.
- [ ] 4. Check the PC Cyburbia and Roof Tops PTS for the retail defect: every section byte 6, and Roof Tops' lost points.
- [ ] 5. Port the walk simulator: the section-2 rules, the +80 back penalty, both tie-break variants. Validate it on retail PC New York: all trips arrive?
- [ ] 6. Plot every level: section boxes, nodes, directed links coloured by lane, starts. These are the N18 study sheets.
- [ ] 7. Prototype level 1 for N17: a flat arena reusing Holland's ground, with 2 sections and about 20 nodes. Build it with the ported generator, check it in simulation, then test it in game. This needs a level-swap mechanism on PC; see H04.
- [ ] 8. In the PC exe, find `aiMovementUpdate`, `aiFollowRouteTarget` and `aiPickLinkNode` from the loader of `aiRouteNodes`. Use the 24-byte stride and the 35×35 table offsets +0x354/+0x81D as anchors (H03).
- [ ] 9. Find the fire-timer arithmetic ((8 − level)·60 + 180/120) and the level-5/6 checks on PC (H02).
- [ ] 10. For N14: map the PC car struct fields listed under "Human record" and "AI record", then add an AI trace and a per-frame car hash to the test kit.
- [ ] 11. Measure the PC effect-sprite pool before any N7-N10 emitter work.
- [ ] 12. Optional: prototype a spectator or death camera on PC from `place_camera`'s five shots. Then decide whether to propose OpenTM2's replay and kill cam work as a reason to adopt it (QUESTIONS C1).
