# H04: Level file formats, the level structure study and prototype levels

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: N17, N18, D1 (also F5, N14, N15) | Effort: 12-20 hours of scripts and specs, plus 1-2 sessions on the owner's PC; a prototype level's own build chain comes after | Needs: the owner's own PC game files (`TERRAIN\*.PTS/.GRP/.RMP` for 11 arenas, `LEVELDB\*.DPC/.TPC`), used on the owner's PC or in a private scratch folder, never committed; Python 3; the scripted test kit for in-game reads; the mod's offline level renderer for geometry; owner decisions on the prototype route and on TM1 levels

## Goal

1. **Confirm the level file formats on real files.** Run the ready reader on all 11 arenas' route files, read the
   level model headers, and compare the files with the tables the game loads, in game.
2. **Build the measurement layer for the level structure study (N18).** Per level: sections, the route graph, link
   speeds, start points, drops and jumps, surfaces and ramps, teleporters, fall heights and the health spot, and what
   the geometry adds.
3. **Specify how prototype levels get into the game (N17)** and produce a first flat test route that loads as the
   mod's lab level `LAB1`, or record the owner's other choice.
4. **Record what the files mean for the tunnel seam (D1).**

Three file kinds hold an arena's AI data, all in `TERRAIN\`: **PTS**, the route points the computer cars drive
between; **GRP**, the sections (boxes that cut the arena into areas) and the tables that join them; **RMP**, the
surfaces (ramps and raised ground). The arena's model and textures are separate files in `LEVELDB\` (`.DPC`, `.TPC`).

## Why this matters (what OpenTM2 gives us)

- **Context.** OpenTM2 is a PC port of the PlayStation Twisted Metal 2 (by Tokatta007; MIT for its own code). The
  TM2 PC mod patches the 1997 Windows version's exe instead. The two share the game's code lineage but not its
  addresses, so every PlayStation fact must be found again in the PC exe before a patch relies on it
  ([rosetta/README](../rosetta/README.md)).
- **N18 is the owner's "first task" and N17 is approved.** Both waited on the level and AI-node formats.
- **OpenTM2 decoded the route files and their limits for the PlayStation game.** Readers and a line-for-line replica of
  the section lookup (`tools/routes/roof_tops_grp.py:1-70`); a route generator with a walk simulator and a GRP writer
  (`tools/routes/cyburbia.py:1-30,258-291,440-472`); the limits (140 route points, 35 sections, 225 surfaces, 15
  start points, 3 teleporters, 4 links per point: `src/mods/mod_arena.c:12-14,29-44`,
  `assets/mods/arenas/_TEMPLATE/GUIDE.txt:86-112`); route-design rules from its own secret-arena work
  (`docs/SECRET_ROUTES.md`); and a loader that plays a new arena on a spare level number with Holland's rules
  (`src/mods/mod_arena.c:1-15,244-285`; `docs/ARENA_LOADING.md`).
- **Pilot 04 found the same files, loaders and limits in the PC exe** ([rosetta/04](../rosetta/04-levels-and-routes.md)).
  The PC loads `TERRAIN\<stem>.PTS/.GRP/.RMP` for the same 11 arenas through one level switch (`0x4576A8`, default
  Holland), copies exactly 3360, 6036 and 6300 bytes into fixed buffers, and runs the same section lookup
  (`0x42CBA8`) and route walk (`0x4334C8`). Holland matches OpenTM2's numbers value for value, except the teleporter
  landing height (544 against 520).
- **The mod can already load its own levels.** Level 9 and levels 13-20 load `TERRAIN\LAB1.*`-`LAB9.*` and
  `LEVELDB\LABn.*` through a copy of Holland's loader (`0xE1A000`, `0xE1A700`; rosetta/04 F14). A prototype route can
  be tried by dropping in files, within limits.
- **A reader is ready but untested on real files.** [`terrain_dump.py`](../rosetta/tools/terrain_dump.py) prints and
  checks a `TERRAIN` folder; it passed 44 checks on synthetic files ([rosetta/tools/README.md](../rosetta/tools/README.md)).

## Inputs to read first

1. [rosetta/04-levels-and-routes.md](../rosetta/04-levels-and-routes.md), all of it: F1 (per-arena counts, starts,
   sky and chase byte), F8 (the file formats field by field), F14 (the lab levels), F15 (level events), "What this
   means for the roadmap" and "Next steps". Continue from its next steps.
2. [rosetta/tools/README.md](../rosetta/tools/README.md): `terrain_dump.py`, `terrain_mkfixture.py`,
   `terrain_loaders.py`, `terrain_cases.py`, `terrain_quotecheck.py`.
3. [subsystems/11-vplus-features-routes-hud.md](../subsystems/11-vplus-features-routes-hud.md): how OpenTM2's routes
   were generated, and its checklist (items 1-9 overlap this handoff).
4. [subsystems/15-mods-system.md](../subsystems/15-mods-system.md), section 3 (arenas) and "Levels".
5. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) sections 7 (levels) and 11 (files: PS1 and PC names).
6. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md) items N17, N18, D1, F5.
7. [rosetta/02-ai-and-difficulty.md](../rosetta/02-ai-and-difficulty.md) F7 and F12 (the fire timers break above level 8;
   the AI's level rules), [rosetta/06-car-slots-and-car-files.md](../rosetta/06-car-slots-and-car-files.md) F4-F6 (how
   `LEVELDB` models and textures load, the "DCPM" container), [rosetta/07-draw-order-and-depth.md](../rosetta/07-draw-order-and-depth.md)
   F11 (near polygons, for D1).
8. OpenTM2 v1.1.11 (MIT), read as data:
   - `docs/ARENA_LOADING.md:1-120`: how a level loads and what a new arena needs; `D` is the decomp's
     `src/semantic/` (`:6`);
   - `assets/mods/arenas/_TEMPLATE/GUIDE.txt:1-150`: the arena files, object numbers (pickups 401-430, breakables
     500-520, teleporter pads 693-697), route rules and every `arena.ini` key;
   - `src/mods/mod_arena.c:1-60,244-357`: the level-13 loader, the buffers, the level getter trick, fall heights,
     teleporters;
   - `src/vplus/secret_routes.c:1-146`: the secret arenas' broken routes and OpenTM2's fixes; its data in
     `src/vplus/cyburbia_route.inc` and `src/vplus/roof_tops_route.inc`;
   - `tools/routes/roof_tops_grp.py:1-70`, `tools/routes/cyburbia.py`, `tools/routes/roof_tops.py`: readers, the walk
     simulator, generators;
   - `tools/mods/clone_arena.py:1-40`: Holland's values as an `arena.ini` (only level 7 is in its table);
   - `docs/SECRET_ROUTES.md:12-74`: what the retail routes lacked and the route rules that worked;
   - `src/vplus/hill_spots.c:1-12`: 5-8 chosen spots per arena (a ready list of each arena's main areas);
   - `tools/asset_check/hd_audit.c:93-104`: the PS1-to-PC file map; `src/assets/uibuild.c:2002-2081`: OpenTM2 reading
     the PC files `LEVELDB\GLACIER.DPC` and `.TPC`, with pointers built for base `0x80019C40` (`:2010`, `:2067`).

### Facts to start from (from pilot 04)

| Item | PC exe (x97n, static) |
|---|---|
| Loaders | 33, at `0x43B4C0`-`0x43CCC0` (11 arenas x 3 files); counts held in code, not in the files |
| Buffers and counts | PTS `0x4FE1E4` (count `0x4FE1B0`), GRP `0x4FCA18` (stored count `0x4FE1AC`, never read; the lookup reads the GRP's own byte at `+0x1790`), RMP `0x4FB17C` (count `0x4FB174`, "extra" `0x4FB178`, never read) |
| Start list | 15 route-point numbers at `0x4FE1B4`, 15 used bytes at `0x4FE1D2`, count `0x4FE1E1` (8 to 15 per arena) |
| Level switch | `0x4576A8` (`AL` = level; table `0x457678`; default Holland `0x45795C`); sky colour through `0x494D80` |
| Other per-level values | Teleporters `0x453FAC` (records `0x502EA0`); computer-car teleporter exits in `0x45450C`; health spot in the player tick `0x4167E1`; fall heights `0x45C248`, `0x45C2A0`; short chase byte `0x50C2C4`; level events `0x46C87E` |
| Stems | Route files: FWY, DISH, PARIS, LAVA, ROOF, ICE, DEN, HKONG, SWAMP, CYB, SROOF. Level models: FREEWAY, DISH, PARIS, ISLANDS, ROOF, GLACIER, DEN, HKONG, SWAMP, BURB, SROOF (`.DPC`/`.TPC`) |
| Lab levels | Level 9 and 13-20: `TERRAIN\LABn.*` with Holland's sky, chase byte and start list; counts fixed in the mod's code: 58 route points (`0xE1A0AE`), 7 sections (`0xE1A080`, not read), 8 surfaces (`0xE1A04A`) |

## Prerequisites and setup

- **The owner's game files.** The `TERRAIN` and `LEVELDB` folders of the owner's own PC installation. Either a session
  works on the owner's PC (an attached computer, with the owner's go-ahead), or the owner copies the files into a
  private scratch folder for a cloud session. They never enter the repository. Commit only counts, problem lists and
  summary tables, never dumps of the files.
- **Python 3.** The file readers (`terrain_dump.py`, `terrain_mkfixture.py`) need only the standard library; the scripts
  that read the exe (`terrain_loaders.py`, `terrain_cases.py`, `terrain_quotecheck.py`) also need `pefile` and
  `capstone`. Run them with `python -I` from a folder outside the game files.
- **The scripted test kit** for the in-game reads, on the owner's PC, with its rules: read memory only (only the
  documented DEBUG bytes may be written), respect the test lock while the owner plays, at most two matches in a row,
  build twice before any test of a new build.
- **The mod's offline level renderer** (an existing tool of the owner's project that already reads level files) is the
  route to geometry measurements; agree with the owner how to use its output.
- **OpenTM2's tools are untrusted.** Do not run them ([QUESTIONS](../QUESTIONS.md) A3 asks the owner); re-implement
  what you need in our own scripts, credited "from OpenTM2 by Tokatta007, MIT".
- **TM1 levels** (the roadmap's "every TM1 and TM2 level") need TM1's own files. Only the TM1 arenas that TM2 carries
  (Cyburbia, Roof Tops) and the Jet Moto course (Suicide Swamp, `src/vplus/secret_routes.c:9`) are in TM2's files.
  Ask the owner whether TM1 files exist before planning that part.

## Checklist

### Phase A: confirm the formats on real files

- [ ] 1. Claim the handoff (`Status: in progress (<session or date>)`).
- [ ] 2. List the size of every `TERRAIN\*.PTS/.GRP/.RMP` and `LEVELDB\*.DPC/.TPC`. Expect GRP 6036 bytes, RMP 6300,
  PTS a multiple of 24 up to 3360. Record the sizes in the study (they are facts, not data).
- [ ] 3. Run `terrain_dump.py <TERRAIN folder> <STEM> --json <scratch>/<STEM>.json --points N --surfaces N` once per
  stem, all 11, with N from pilot 04's F1 table (for example `DEN --points 58 --surfaces 8` for Holland); the two counts
  apply to every stem given, and without them the reader guesses. Record only the counts and the problems it reports.
  Where the reader and the files disagree, fix the reader and note why.
- [ ] 4. Check the secret arenas' files for the defect OpenTM2 reports: section byte 6 in every route point
  (`src/vplus/secret_routes.c:5-6`; Swamp has 8 points, Cyburbia 10, Roof Tops 9, `docs/SECRET_ROUTES.md:12-16`).
  `terrain_dump.py`'s section check reports exactly this.
- [ ] 5. Read the first `0x20` bytes of every `LEVELDB` `.DPC` and `.TPC`: "DCPM" or "TCPM", version `0x43`, the base at
  `+0xC`, the word at `+0x10`, the table pointer at `+0x14`; the texture count at `+0xC` ([rosetta/06](../rosetta/06-car-slots-and-car-files.md)
  F6, F7). Confirm whether every level model uses base `0x80019C40`, as OpenTM2 assumes for `GLACIER.DPC`.
- [ ] 6. In game (kit, read-only), on each arena: the level byte `0x624EC7`; the counts `0x4FE1B0`, `0x4FE1AC`,
  `0x4FB174`, `0x4FB178`; the start list `0x4FE1B4` (15 words), `0x4FE1D2` (15 bytes) and `0x4FE1E1`; the sky
  `0xA03B64`/`0xA03B68`/`0xA03B6C`; the chase byte `0x50C2C4`. Compare with pilot 04's F1 table.
- [ ] 7. In game, on Holland and one other arena: read the loaded route points (`0x4FE1E4`, count x 24 bytes), GRP
  (`0x4FCA18`, 6036 bytes) and RMP (`0x4FB17C`, 6300 bytes) into scratch files on the owner's PC, and compare them with
  the files byte for byte. Keep the dumps there; record only "equal" or the differing offsets.
- [ ] 8. On Holland, read the teleporter records `0x502EA0` (120 bytes): the landing height at `+0x1C` of records 0
  and 1 should be 544 (OpenTM2 says 520). Watch a computer car use a teleporter: its record (`0xE2110C + i*0x880`)
  should show `+0x5BC` = 46 and `+0x52C` = 9 after teleporter 0 (rosetta/04 F9, F10).

### Phase B: the measurement layer (N18)

- [ ] 9. Write `rosetta/tools/terrain_measure.py` on top of `terrain_dump.py`'s parsing. Per level, compute: each
  section's box (corner, width, length, rotation, shape, floor height) and area; the route graph (points, links,
  one-way links, a histogram of lane speeds, link lengths, point degree, reachability from every start point, the
  longest shortest path); start points (count, spacing); drop and jump links (the has-drop byte `GRP+0x1218`, the
  speed table `GRP+0x1281`); surfaces by type with their height range and slope (from the four heights at `RMP+0x0C`
  and the surface size), and the type-2 surfaces' radius and angle ranges (rosetta/04 F8).
- [ ] 10. Write `rosetta/tools/terrain_walk.py`: the computer cars' route walk for moods 0 and 1, re-implemented in our
  own code after OpenTM2's simulator (`tools/routes/cyburbia.py:258-291`; its `pick_link` and `simulate`), credited. For
  each level, run every point-to-point trip and report the trips that do not arrive. OpenTM2's Cyburbia route passes
  all 16,002 (`docs/SECRET_ROUTES.md:47-48`). State the limits: the PC walk also has moods 2 and 3, the has-drop filter
  and Dark Tooth's teleporter tests, which the simulator does not cover (rosetta/04 F6).
- [ ] 11. Test both scripts on synthetic files first (`terrain_mkfixture.py`, extended with cases for the new
  measurements), then run them on the owner's files.
- [ ] 12. Put the per-level constants that live in code into one table: teleporters (F9), computer-car exits (F10), the
  health spot (F11), fall heights (F12), the chase byte (F13), level events (F15), and the AI's level rules
  ([rosetta/02](../rosetta/02-ai-and-difficulty.md) F12).
- [ ] 13. Geometry: path widths between walls, wall and obstacle heights, sightlines, pickups and spawn surroundings come
  from the level models, not from `TERRAIN`. Agree with the owner how the offline level renderer exports what the
  study needs (for example a height grid and wall segments per level), and merge that into the study. Pickup
  positions are objects 401-430 in the level model (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:36-38`); finding them needs
  the model's object list, which is H05's node-kind work ([H05](H05-car-pipeline-and-new-car-slots.md)).
- [ ] 14. Write one study sheet per arena (a summary table, plus plots made locally). Commit the tables. Plots drawn
  from game data stay local unless the owner approves them.

### Phase C: prototype levels (N17)

- [ ] 15. Write the options for getting a prototype level into the game, with costs:

  | Option | What it takes | Limits |
  |---|---|---|
  | (a) The mod's lab levels as they are | Route files with exactly 58 points and 8 surfaces, files padded to 3360, 6036 and 6300 bytes, Holland's start points (point numbers up to 47) in safe places, and `LEVELDB\LABn.DPC/.TPC` (a copy of Holland's to start) | No teleporters, no computer-car exits, no level events, the default health spot (10800, 2000); the AI formulas see level 9 or 13-20, so on 13-20 a lined-up computer car fires every frame (rosetta/04 F14, rosetta/02 F7) |
  | (b) Data-driven lab counts | A mod change: read the route-point and surface counts, the start list and the sky from a small file per lab level, as OpenTM2's `arena.ini` does (`src/mods/mod_arena.c:12-15,244-270`) | One build; the section count already comes from the GRP |
  | (c) A level-getter wrapper | A mod change: `0x474508` answers 7 (Holland) for lab levels, as OpenTM2's does for its level 13 (`src/mods/mod_arena.c:280-285`) | One build. File names, level names and the loader read the level byte directly, so they keep the lab number. Teleporters take the level from `arenaSetup`'s argument and need their own patch, and Holland's level event would then run on lab levels (rosetta/04, "What this means") |
  | (d) OpenTM2 arena mods | `arena.ini` plus PlayStation model files (`arena.dmd`, `arena.tms`) on OpenTM2, with the PlayStation disc | Only useful if the owner moves work to OpenTM2 ([QUESTIONS](../QUESTIONS.md) C1, [H09](H09-hands-on-opentm2-evaluation.md)) |

  Recommend (a) for the first test route, then (b) and (c) before any AI testing on lab levels. Record the owner's
  decision.
- [ ] 16. Write `rosetta/tools/terrain_gen_flat.py`: a generator for a flat test route with our own coordinates (no game
  data), for example two box sections on open ground, 58 points so it fits option (a), lanes set by a simple rule, start
  points at Holland's 15 numbers, and next-point and next-section tables from shortest paths. It pads every file to its
  full size. Check its output with `terrain_dump.py` and `terrain_walk.py`. Commit the generator and its tests; generate
  the files locally.
- [ ] 17. Write the hand-off to the build chain: how to load the test route as `LAB1` (no exe change needed with option
  (a)), what to check in game (the counts and start list in Phase A's reads, then computer cars following the route),
  and what must come first for AI tests (option (c), or at least OpenTM2's fire-timer fix, [H02](H02-ai-difficulty-system.md)).
  New shapes (platforms, slopes, long roads) need new level models, which needs a model writer: link it to
  [H05](H05-car-pipeline-and-new-car-slots.md).

### Phase D: the tunnel seam (D1)

- [ ] 18. Record what the route files mean for D1: they draw nothing, so the seam lives in the level models or in the
  renderer. Candidates from pilot 07: a polygon dropped when its largest depth is 1.0 or less (`0x48F0FF`), texture
  filtering chosen per texture (flag `+0x2C` in the texture records at `0xE40000`), and gaps or T-junctions in the
  meshes. Give [H06](H06-rendering-fixes-transfer.md) the tunnel's section numbers (from `worldSectionAt`, `0x42CBA8`)
  so a test build can limit a fix to tunnels.

### Phase E: hand back

- [ ] 19. Add dated results to pilot 04's "Next steps"; add new facts to the [address map](../rosetta/README.md#address-map)
  (exe and confidence marked) and to [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) section 7.
- [ ] 20. Run the public-safety check: no game files, dumps or game-derived plots; no personal details or local paths.
- [ ] 21. Set `Status:`, write the progress log, and update the status in the research [README](../README.md#handoffs).

## Deliverables

- `research/opentm2-v1.1.11/levels/README.md`: the PC level file formats as confirmed on real files (PTS, GRP, RMP; the
  `LEVELDB` headers), the file sizes, the reader's results, the in-game comparisons, and the per-level constants table.
- `research/opentm2-v1.1.11/levels/STUDY.md`: one summary table per arena from the measurement layer, and the plan for
  geometry measurements.
- `research/opentm2-v1.1.11/levels/PROTOTYPE_LEVELS.md`: the options, the owner's decision, the lab-level pipeline and
  the build-chain hand-off.
- `rosetta/tools/terrain_measure.py`, `terrain_walk.py`, `terrain_gen_flat.py` and extended fixtures, each with a row
  in [rosetta/tools/README.md](../rosetta/tools/README.md).
- Dated updates to [rosetta/04](../rosetta/04-levels-and-routes.md)'s next steps.

## Acceptance criteria

- `terrain_dump.py` has run on all 11 arenas, and every reported problem is explained (a file defect, a reader fix, or
  a known retail defect such as the secret arenas' section byte).
- The loaded tables equal the files on at least Holland and one other arena, or the differences are explained.
- The per-level constants table covers all 11 arenas.
- The walk simulator passes its synthetic tests and has a report for every arena.
- The prototype decision is recorded, and the generator's files pass the reader's checks and the walk.
- No game file, dump or game-derived bulk data is committed.

## Pitfalls

- **Counts live in code.** A PTS file has no header and no count. The route-point and surface counts bind every loader,
  the lab loader included (58 and 8). The section count comes from the GRP's byte at `+0x1790`.
- **Pad every file.** The loaders copy the full size out of a shared scratch buffer. A short file leaves stale bytes in
  the tail unless the reader clears the buffer, which was not checked (rosetta/04, "Not found / open").
- **Lab levels inherit things.** Holland's start list (points up to 47), Holland's chase byte, and the previous arena's
  teleporter records: a lab model with pad objects would send cars to the last arena's landings
  (`src/mods/mod_arena.c:334-335` warns of the same).
- **Levels above 8 break the AI's fire timers.** Test computer-car behaviour on lab levels only after option (c) or the
  fire-timer fix ([rosetta/02](../rosetta/02-ai-and-difficulty.md) F7).
- **At most 4 links per point.** No clamp was found: a link count above 4 makes the walk read the lane bytes as links
  (rosetta/04 F7).
- **RMP fields.** OpenTM2 names the fields for flat surfaces only; the type-2 reading (a radius and an angle range) is the
  PC's; `sc` is never read; the "extra" is stored but never read (possibly the moving surfaces, rosetta/04 F15).
- **Stems differ.** Four arenas use other stems for the route files than for the level models (FWY/FREEWAY, LAVA/ISLANDS,
  ICE/GLACIER, CYB/BURB).
- **Level numbers differ between projects.** OpenTM2's mod arena is level 13 (`src/mods/mod_arena.h:6`); the TM2 PC
  mod's lab levels are 9 and 13-20. Do not mix them.
- **Route data is not all OpenTM2's to give.** Its Cyburbia route was drafted from a fan mod's route
  (`tools/routes/cyburbia.py:5-6`). Reuse OpenTM2's methods; check the licence before reusing any route data.
- **Game data stays local.** Sizes, counts and problem lists are facts; dumps, plots of real routes and copies of files
  are not for the repository.

## Progress log
