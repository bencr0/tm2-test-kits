# H01: Attach and survey TM2-Decomp and PSY-Z

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: N13-N18, F2, D1, D7-D11, F4, F6, F9; all exe work (feeds H02-H06) | Effort: 6-12 hours (reading and writing only; nothing is built) | Needs: read access to `github.com/Tokatta007/TM2-Decomp` and `github.com/Xeeynamo/psyz` (the owner may have to allow it, [QUESTIONS](../QUESTIONS.md) C3); no game files

## Goal

Attach the two repositories read-only, pin them to the commits OpenTM2 v1.1.11 was built from, and write a survey that
later sessions can work from. The survey has five parts:

1. **A map of the decomp.** Every document in the decomp's `docs/` and every C unit in `src/semantic/`, each mapped to
   the TM2 PC mod's roadmap topics. (A **decomp**, short for decompilation, is a C rewrite of the game that compiles
   back to the original bytes. TM2-Decomp is the PlayStation game's.)
2. **The port switches.** Every `TM2_PORT_*` define (a compile-time switch in the decomp's C) and every numbered
   "decomp request" (a change OpenTM2 asked the decomp to make), with its status.
3. **What a build needs.** The game files, toolchain and time a decomp build takes. Record it only; do not build.
4. **A map of PSY-Z.** PSY-Z is the library that gives OpenTM2 its PlayStation-style GPU renderer, window and sound
   chip on SDL3 (`CMakeLists.txt:20-21`). Record its layout and licence, the files OpenTM2's 33 patches change, and
   the roadmap topics they inform.
5. **Answers.** The questions the rosetta pilots left open that only the decomp can settle (list in the checklist),
   each answered with a decomp `path:line`, or marked "not in the decomp".

Facts only. No decomp code or data is copied into this repository beyond short quotes that its licence allows.

## Why this matters (what OpenTM2 gives us)

- **Context.** OpenTM2 is a PC port of the PlayStation Twisted Metal 2 (by Tokatta007; MIT for its own code). The
  TM2 PC mod patches the 1997 Windows version's exe instead. The two share the game's code lineage but not its
  addresses, so every PlayStation fact must be found again in the PC exe before a patch relies on it
  ([rosetta/README](../rosetta/README.md)).
- **OpenTM2 rests on the decomp, but the archives hold none of it.** The three submodules are empty
  ([ARCHIVE_INVENTORY](../ARCHIVE_INVENTORY.md), "What is missing"; `.gitmodules:1-9`). OpenTM2's release build
  compiles the decomp's C plus a small overlay ([subsystem note 03](../subsystems/03-hybrid-decomp.md)). In OpenTM2's
  first pilot build (2026-10-09), 1947 of its 1948 functions compiled to the retail bytes (`docs/HYBRID.md:52-55`).
- **OpenTM2 cites about 50 decomp documents and several decomp C files for its PlayStation facts.** Examples:
  `CAR_STATS.md` for the stats block (`src/mods/mods.c:137`), `AI_VS_AI.md` for moods and the pack director
  (`src/vplus/fixes.c:3468`), `ARENA_SWITCHES.md` for the per-level code switches (`docs/ARENA_LOADING.md:113`),
  `TEXTURE_BANKS.md` for car texture room (`src/runtime/gpu.c:27`), and `D/round_reset.c:74` for the fire-interval
  formula (`docs/ARENA_LOADING.md:82`). `D/` means `references/TM2-Decomp/src/semantic/` (`docs/ARENA_LOADING.md:6`).
  Reading named C is much faster than reverse engineering.
- **The rosetta pilots found that the 1997 PC exe is the PlayStation game's code, recompiled**
  ([rosetta/README](../rosetta/README.md)). So decomp knowledge maps onto the PC exe, once each fact is found again
  there (handoff [H03](H03-ps1-pc-rosetta-stone.md)). Several pilot findings are "medium" only because the decomp
  was not available, for example the fire interval's base of 300 on the PC against OpenTM2's 80
  ([rosetta/02](../rosetta/02-ai-and-difficulty.md) F4).
- **PSY-Z is the base of OpenTM2's rendering work.** OpenTM2's depth buffer, seam fixes, HD textures and blend modes
  are 33 patches to PSY-Z (`third_party/patches/psyz-*.patch`; [note 04](../subsystems/04-rendering-core.md),
  [note 05](../subsystems/05-rendering-patches-late.md)). They only read clearly next to the code they patch. PSY-Z's
  core is MPL-2.0 (`CMakeLists.txt:20`).

## Inputs to read first

Read in this order:

1. [subsystems/03-hybrid-decomp.md](../subsystems/03-hybrid-decomp.md): how the hybrid build works, what OpenTM2's
   overlay changes, the decomp request catalogue and the decomp document names.
2. [ARCHIVE_INVENTORY.md](../ARCHIVE_INVENTORY.md): what is missing and the licensing in brief.
3. [rosetta/README.md](../rosetta/README.md): the method and the address map. Then the "Not found / open" section of
   each pilot, at least [01](../rosetta/01-car-stats.md), [02](../rosetta/02-ai-and-difficulty.md),
   [03](../rosetta/03-weapons-and-specials.md), [04](../rosetta/04-levels-and-routes.md),
   [06](../rosetta/06-car-slots-and-car-files.md) and [08](../rosetta/08-players-cars-and-match-rules.md).
4. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) sections 15 ("Doubtful or conflicting facts") and 16 (the open leads).
5. [subsystems/04-rendering-core.md](../subsystems/04-rendering-core.md) and
   [subsystems/05-rendering-patches-late.md](../subsystems/05-rendering-patches-late.md): the PSY-Z patches.
6. [QUESTIONS.md](../QUESTIONS.md) C3 (permission to attach) and D1 (no contact upstream without the owner).
7. OpenTM2 v1.1.11 (MIT; `github.com/Tokatta007/OpenTM2`, tag v1.1.11), read as data:
   - `.gitmodules:1-9`: the three submodule URLs (TM2-Decomp, PSY-Z, Opus);
   - `README.md:44-72`: the two builds; the player's own `SCUS_943.06` goes to
     `references/TM2-Decomp/bin/SCUS_94306R.EXE` (`README.md:52-53`, `CMakeLists.txt:66`);
   - `decomp/README.md:1-39`: the overlay and the changes it checks;
   - `docs/HYBRID.md`: the hybrid build; `docs/ARENA_LOADING.md:1-120`: a worked example of a decomp survey;
   - `tools/decomp/wc.py:24-31,167-213`: the decomp folders the build copies, and the defines it builds with;
   - `tools/decomp/publish.py:14-17`: the decomp's table outputs (`symbols.tsv`, `addrmap.tsv`, `functions.tsv`...);
   - `CMakeLists.txt:20-43`: how PSY-Z is reset to a pinned commit and patched.

**Starting list: the decomp documents OpenTM2 cites** (one citing line each; the survey must account for each):

| Topic | Documents (one citation in OpenTM2) |
|---|---|
| AI and difficulty | `AI_VS_AI.md` (`src/vplus/fixes.c:3468`), `AI_LIVES.md` (`src/vplus/fixes.c:3249`), `CAR_STATS.md` (`src/mods/mods.c:137`), `BALANCE.md` (`src/vplus/interp.c:56`) |
| Cars, slots, models | `CAR_GROUPS.md` (`src/vplus/mod_cars.c:3`), `CAR_GROUPS_PLAN.md` (`src/ui/options.c:19665`), `CAR_PROFILES.md` (`src/ui/options.c:14285`), `PER_CAR_PLAN.md` (`docs/MODDING.md:34`), `SIXTEEN_CARS.md` (`src/vplus/fixes.c:1255`), `TEXTURE_BANKS.md` (`src/runtime/gpu.c:27`), `SPECIAL_TEMPLATES.md` (`src/mods/mods.c:227`), `GUN_GAME_SPECIALS.md` (`src/vplus/four.c:194`), `DARK_TOOTH_PLAYER.md` (`src/vplus/four.c:118`), `CAR_SELECT_CAR.md` (`src/ui/options.c:14257`), `TEAM_COLORS.md` (`tools/art/team_masks.py:72`), `SANTA.md` (`src/assets/uibuild.c:2002`), `FILE_FORMATS.md` (`src/vplus/fixes.c:6531`), `PICKUP_LOOKS.md` (`src/vplus/fixes.c:4811`), `UNLOCKS.md` (`src/profile/profile_hooks.c:30`) |
| Levels | `ARENA_SWITCHES.md` (`docs/ARENA_LOADING.md:113`), `SECRET_LEVELS.md` (`src/vplus/secret_routes.c:2`), `MOD_ARENAS.md` (`src/mods/mod_arena.c:192`), `HIDDEN_AREAS.md` (`src/runtime/gpu.c:97`), `CODE_MAP.md` (`src/vplus/fixes.c:548`) |
| Rendering | `FAR_DISTANCE.md` (`src/vplus/port_config.c:45`), `FAR_LOD.md` (`src/runtime/runtime.h:149`), `DRAW_DISTANCE.md` (`src/vplus/fixes.c:1476`), `WIDESCREEN.md` (`src/vplus/wide.c:2`), `RENDER_ANSWERS.md` (`src/runtime/gpu.c:345`), `FX_SPRITE_STACK_POINTER.md` (`docs/HYBRID.md:160`) |
| Main loop, randomness, players, online | `MAIN_LOOP.md` (`docs/RENDER_PLAN.md:4`), `RAND_CALLERS.md` (`src/vplus/interp.c:737`), `RETAIL_BUGS.md` (`src/profile/feat_hooks.c:272`), `ONLINE_ROLLBACK.md` (`src/net/rb_state.c:1`), `RELOCATIONS.md` (`tools/recomp/rebase.py:6`), `HUMANS16_PLAN.md` (`src/vplus/humans.c:1`), `FOUR_HUMANS.md` (`tools/recomp/rebase.py:17`), `FOUR_PLAYERS.md` (`src/vplus/four.c:362`) |
| Modes, match flow, menus, input, sound | `GAME_EVENTS.md` (`src/profile/feats.h:6`), `COOP_LIVES.md` (`src/vplus/fixes.c:1871`), `SURVIVAL.md` (`src/ui/options.c:1604`), `TOURNAMENT_FLOW.md` (`src/ui/options.c:15886`), `TOURNAMENT_PASSWORDS.md` (`src/ui/options.c:1434`), `MATCH_START.md` (`src/ui/options.c:15908`), `CUSTOM_TOURNAMENT_ANSWERS.md` (`src/ui/options.c:2334`), `PLAYTEST_ANSWERS.md` (`src/vplus/port_config.c:45`), `OPTIONS_CONTROLS.md` (`src/controls/bindings.c:8`), `ANALOG_STEERING.md` (`src/runtime/input.c:414`), `SPU_VOICES.md` (`src/ui/options.c:155`) |
| Not a decomp document | `STATS_V1_1_PLAN.md` lives in OpenTM2's private dev docs (`src/net/ranked.h:1`); do not expect it |

**Starting list: decomp C files OpenTM2 names.** `D/shell_main.c`, `D/arena_setup.c`, `D/car_tick.c:220`,
`D/round_reset.c:74`, `D/ai_route_nodes.c:45`, `D/ai_steps.c:526,747-771,1451`, `D/ai_route_helpers.c:249`
(`docs/ARENA_LOADING.md:45-88`). OpenTM2's patch changes 20 decomp files, 18 of them in `src/semantic/`
(`decomp/patches/0001-port-hooks.patch`; its `diff --git` lines list them: `camera.c`, `fx_explosions.c`,
`weapon_targets.c`, `rt_main.c`, `world_update.c`, `view_system.c` and others).

**Starting list: the `TM2_PORT_*` defines OpenTM2 v1.1.11 builds** (`tools/decomp/wc.py:169-196,213`):

| Topic | Defines (decomp request) |
|---|---|
| OpenTM2's overlay | `TM2_PORT_HOOKS` (`decomp/README.md:9-10`), `TM2_PORT_FAR_LOD` (30) |
| Cars, roster, slots | `TM2_PORT_CAR_GROUPS`, `TM2_PORT_CARS=16`, `TM2_PORT_CAR_SWAP` (32 steps 1-3); `TM2_PORT_TEXTURE_BANKS` (32 step 4); `TM2_PORT_CAR_DROPIN` (33, 50); `TM2_PORT_CAR_SPECIALS`, `TM2_PORT_DARK_TOOTH` (33); `TM2_PORT_CAR_SOUND` (33-3); `TM2_PORT_SPECIAL_AS` (35); `TM2_PORT_DT_PLAYER` (36); `TM2_PORT_CAR_NUMBERS` (42); `TM2_PORT_CAR_PROFILE` (70-71); `TM2_PORT_SPECIAL_PROFILE` (73); `TM2_PORT_CAR_POSE` (108) |
| Players, sound | `TM2_PORT_HUMANS=16` (no request number); `TM2_PORT_SPU48` (34) |
| Rules and hazards | `TM2_PORT_HAZARDS` (38); `TM2_PORT_BALANCE` (40-41); `TM2_PORT_FALL_WHEELS` (107); `TM2_PORT_WRECK_FALL` (117); `TM2_PORT_HUMAN_WRECK` (126) |
| AI and arenas | `TM2_PORT_MOD_ARENA` (114); `TM2_PORT_DT_SWOOP` (121); `TM2_PORT_TEAM_LOCKS` (123); `TM2_PORT_WHOLE_MAPS` (111); `TM2_PORT_FWY_GROUND` (112) |
| Rendering | `TM2_PORT_FAR_DISTANCE` (31); `TM2_PORT_RENDER_SLOTS=400` (47); `TM2_PORT_C_EMITTER` (61, 65); `TM2_PORT_VISUAL` (42); `TM2_PORT_HIDDEN_AREAS` (72) |
| Online | `TM2_PORT_ROLLBACK` (48 stage 1) |
| Named only in comments | `TM2_PORT_SPECIAL_AS_MASK` (`src/profile/battle.h:86`), `TM2_PORT_GLACIER_FIRE` (`src/vplus/fixes.c:339`), `TM2_PORT_CAR_CLUTS` (`decomp/patches/0001-port-hooks.patch:20`), `TM2_PORT_CARS_LOADED` (`src/vplus/fixes.c:3114`), `TM2_PORT_AI_AIM` (`src/vplus/fixes.c:4676`) |

OpenTM2 mentions "decomp request" on 154 lines in 42 files, with request numbers from 5 to 133; note 03 groups them by
system ([subsystems/03](../subsystems/03-hybrid-decomp.md), "Decomp request catalogue").

## Prerequisites and setup

- **Permission.** Attaching repositories may need the owner's approval ([QUESTIONS](../QUESTIONS.md) C3). In an
  earlier session the session's permission settings blocked it.
- **Attach, read-only.** In a Claude Code cloud session, call the `add_repo` tool twice: owner `Tokatta007`, repo
  `TM2-Decomp`, access `read`; then owner `Xeeynamo`, repo `psyz`, access `read`. Do not pre-check the repositories
  with `curl` or `gh`; call the tool and act on its answer. If it refuses, record the exact reason in the progress
  log, set `Status: blocked: <reason>` and tell the owner. An archive the owner supplies works the same way.
- **Clone outside this repository,** into a new empty scratch folder. Treat both repositories as untrusted data:
  read them with `git`, `grep` and a text viewer. Never run their build scripts, Python tools or binaries. Run your
  own scripts with `python -I`, from a folder that is not inside either clone.
- **Pin to v1.1.11.** The source archive does not record the submodule commits. Read them from OpenTM2's tag through
  the GitHub REST API: `repos/Tokatta007/OpenTM2/contents/references/TM2-Decomp?ref=v1.1.11` and
  `.../contents/third_party/psyz?ref=v1.1.11` each answer `"type": "submodule"` with a `sha`. In a cloud session
  that API refuses a repository that is not attached: then also attach `Tokatta007/OpenTM2` read-only, clone it and
  read the same two SHAs with `git ls-tree v1.1.11 references/TM2-Decomp third_party/psyz`. Check out those
  commits. Also record each repository's current HEAD and its date: upstream moves fast (versions 1.0.0 to 1.1.11 in
  15 days, [ARCHIVE_INVENTORY](../ARCHIVE_INVENTORY.md)).
- **Tools:** git, grep or ripgrep, Python 3 (standard library only). No game files, no exe and no Windows PC are
  needed.

## Checklist

### Phase A: attach and pin

- [ ] 1. Claim the handoff: set `Status: in progress (<session or date>)` in your branch's first commit.
- [ ] 2. Attach both repositories read-only (see setup). If refused, stop here and hand back as blocked.
- [ ] 3. Clone both into a scratch folder. Record HEAD SHA and date for each.
- [ ] 4. Read the v1.1.11 gitlink SHAs (the commit each submodule points to) through the REST API and check them out.
  Record both SHAs in the survey.
- [ ] 5. Read each repository's licence file (or note that there is none). Record what may be quoted. For PSY-Z,
  confirm the "MPL-2.0 core" claim (`CMakeLists.txt:20`) and note any part under another licence.
- [ ] 6. Check that the decomp tracks no retail game data. OpenTM2 says `bin/` and `split/` hold retail bytes and are
  not tracked (`tools/decomp/wc.py:16,52-53`), and its tools expect a disc image under `cdimage/`
  (`tools/disc/extract_images.py:34`). List the top-level folders and their sizes. If retail data is tracked, quote
  nothing from those folders and tell the owner.

### Phase B: map the decomp

- [ ] 7. Inventory the layout: `docs/`, `src/semantic/`, `include/semantic/`, `config/US/`, `tools/`. Count files and
  lines per folder.
- [ ] 8. List every `docs/*.md` with its title and a one-line summary. Mark each document of the starting list above as
  found, renamed or missing.
- [ ] 9. List every C unit in `src/semantic/` with the functions it defines, using semantic names and retail addresses
  where the source gives them. If the decomp keeps a code map or a committed symbol table (`CODE_MAP.md`,
  `symbols.tsv`), use it, and note whether it is committed or only a build output (`tools/decomp/publish.py:14-17`).
  A committed symbol table is the best seed for H03's address map.
- [ ] 10. Map each document and each unit to roadmap topics: AI and difficulty (N4, N13-N15, F2); cars, stats and slots
  (N16, D7-D10, F6, F9); levels, routes and files (N17, N18, F5); rendering and draw order (D1, D11, N6-N10); radar,
  HUD and text (N5, D2, N1); cameras, randomness and online (F1, F3, F4, N12); match rules (H14); audio (H15).
  Use "none" where nothing applies.

### Phase C: settle the pilots' open questions

- [ ] 11. Answer each question below from the decomp. Write each as: the question; the decomp evidence (`path:line`
  and a short paraphrase in your own words); what it means for the PC exe (each fact still has to be found again
  there, [H03](H03-ps1-pc-rosetta-stone.md)).
  - The fire interval: is the PS1 base 80 (`D/round_reset.c:74`) where the PC exe has 300
    ([rosetta/02](../rosetta/02-ai-and-difficulty.md) F4)?
  - A difficulty performance percent: does the PS1 code scale computer cars by 75, 120 or 140 per difficulty, as the
    PC does (rosetta/02 F3)? Search near the difficulty reads for those three numbers.
  - The three dead difficulty compares (rosetta/02 F16): are they in the PS1 C too?
  - "AI strength `3*level`" (`D/ai_route_nodes.c:45`): is it the fire chance, `17 + 3L + 12D` on the PC
    (rosetta/02 F5)? What are the per-car bases?
  - The AI waits (`D/ai_steps.c:526,1451`) and the level rules on levels 3, 5, 6 and 8
    (`D/ai_steps.c:747-771`, `D/ai_route_helpers.c:249`; rosetta/02 F12).
  - The pack director that "keeps about three hunting" (`AI_VS_AI.md` 7, `src/vplus/fixes.c:3468-3470`), AI aiming
    (`weapon_targets.c`; the macro `AI_AIM_TARGET`, `decomp/patches/0001-port-hooks.patch:358-361`), AI-on-AI damage
    divided by 4 (`AI_VS_AI.md` 3, `src/profile/feat_hooks.c:282`) and "hurt only in range of its own target"
    (`src/vplus/fixes.c:3248-3259`): none was found in the PC exe yet (rosetta/02, "Not found / open").
  - `CAR_STATS.md`: the stats fields the pilots could not name (`+0x02`, `+0x0E`, `+0x2A`, `+0x34`, `+0x5E`, `+0x6A`,
    `+0x6E`, `+0xDA`-`+0xE0`); acceleration at `+0xAC` (PC `+0xA8`) and health at `+0xA4` (PC `+0xA0`)
    ([rosetta/01](../rosetta/01-car-stats.md), [rosetta/03](../rosetta/03-weapons-and-specials.md) F18; health:
    [rosetta/02](../rosetta/02-ai-and-difficulty.md) F9, [rosetta/05](../rosetta/05-radar-views-hud.md) F2).
  - Holland's teleporter landing height: 520 (`tools/mods/clone_arena.py:24`) or 544, as in the PC exe
    ([rosetta/04](../rosetta/04-levels-and-routes.md) F9)? And the start-point count per arena (rosetta/04 F3).
  - The GRP header (bytes 0-11), the follow byte, the ground byte's values, the RMP `sc` field and the RMP "extra"
    (rosetta/04, "Not decoded"). Look in `FILE_FORMATS.md` and the terrain loaders.
  - The model node kinds and the texture container (`FILE_FORMATS.md`, `SANTA.md`): the PC's node walker `0x49EEE0`
    has 16 node kinds not yet decoded ([rosetta/06](../rosetta/06-car-slots-and-car-files.md) F6; H05).
  - The stock number of computer-car records: 9 or 11 ([rosetta/06](../rosetta/06-car-slots-and-car-files.md) F9,
    [rosetta/08](../rosetta/08-players-cars-and-match-rules.md) F2). The decomp can give only the PS1's record count
    and whether its clear loops also run to 11; the PC's stock count needs a stock exe ([H03](H03-ps1-pc-rosetta-stone.md)).
  - `RETAIL_BUGS.md`, `RAND_CALLERS.md` and `MAIN_LOOP.md`: which retail bugs and which draw-coupled random draws
    exist ([rosetta/03](../rosetta/03-weapons-and-specials.md) F13-F15, [rosetta/05](../rosetta/05-radar-views-hud.md)
    F17; roadmap F4, N12).
  - `ARENA_SWITCHES.md` section 2: the census of per-level code switches, against the PC's level events
    ([rosetta/04](../rosetta/04-levels-and-routes.md) F15).
  - `TEXTURE_BANKS.md`, `SIXTEEN_CARS.md` and `CAR_GROUPS.md`: the limits behind new car slots (H05).

### Phase D: the port switches and decomp requests

- [ ] 12. Grep the decomp for every `TM2_PORT_` name and every `#if`/`#ifdef` on one. Write a table: define, what it
  changes (units and functions), default, request number, built by OpenTM2 v1.1.11 or not (`tools/decomp/wc.py:169-196,213`),
  roadmap relevance. Start from the table in the inputs.
- [ ] 13. Build the decomp request catalogue: number, one-line title, status (built in OpenTM2's build, done upstream,
  planned), the document that defines it, roadmap relevance. Combine OpenTM2's mentions (grep `request [0-9]+` in the
  OpenTM2 tree) with any request list the decomp keeps.

### Phase E: what a decomp build needs (record only)

- [ ] 14. From the decomp's README and build scripts, read without running: list the inputs (the player's own
  `SCUS_943.06`, renamed `SCUS_94306R.EXE` under `bin/`, `README.md:52-53`; a disc image for the disc tools), the
  toolchain (OpenTM2's wrapper assumes Windows, a directory junction and the decomp's bundled Python,
  `tools/decomp/wc.py:32,83`), the outputs (`tools/decomp/publish.py:14-17`), and the time (about 45 s per variant
  build, 4.5 min after a sync, `decomp/README.md:14-16`). Note what the TM2 PC mod would gain from building it (the
  symbol and address tables) and what the owner would have to supply.

### Phase F: map PSY-Z

- [ ] 15. Inventory PSY-Z: folders, public headers (in the PSY-Z repository, `psyz/include/psyz/video.h`, `gpu.h`,
  `spu.h`, `system.h`), the SDL3 GPU and GL back ends (`psyz/src/platform/sdl3_gpu.c`, `sdl3_gl.c`) and the shaders.
  These are the files OpenTM2's patches change most.
- [ ] 16. Map each of the 33 `third_party/patches/psyz-*.patch` files to the PSY-Z files it changes (its `+++ b/`
  lines) and to a topic: depth buffer (20, 24), seams and precise vertices (12, 13, 16, 23, 25), HD textures and
  texture banks (08, 10, 15, 19, 21, 32), presentation and scaling (02-05, 09, 11, 14, 29), overlay (07, 30, 31),
  sound (01, 06, 17, 22), input (28), robustness (18, 26, 27, 33). For each topic, name the PC exe counterpart from
  [rosetta/07](../rosetta/07-draw-order-and-depth.md) (the Direct3D path) and feed it to
  [H06](H06-rendering-fixes-transfer.md).
- [ ] 17. Record how PSY-Z turns the PlayStation's semi-transparency modes into GPU blend states. It matters for the
  smoke rows (N8) and for H06.

### Phase G: write up and hand back

- [ ] 18. Write the survey (see Deliverables). Link every claim to a decomp `path:line` at the pinned commit.
- [ ] 19. Link the survey from [rosetta/README.md](../rosetta/README.md) (method step 1) and from the rows it settles in
  [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) section 15. Add a dated line under each pilot "Not found / open" item it
  answers; do not rewrite the pilots.
- [ ] 20. Run the public-safety check: no personal details, no local paths, no copied code beyond short credited
  quotes, no game data.
- [ ] 21. Hand back: set `Status:`, summarise in the progress log, update the status in the research
  [README](../README.md#handoffs). If the survey opens new work, add a handoff and an index row.

## Deliverables

All under `research/opentm2-v1.1.11/decomp-survey/`:

- `README.md`: the pins (v1.1.11 SHAs and HEAD SHAs with dates), the licences and what they allow, the build needs,
  and a short guide to the other files.
- `docs-map.md`: every decomp document and every `src/semantic/` unit, with a summary and roadmap topics; the
  starting list above accounted for.
- `port-defines.md`: the `TM2_PORT_*` table and the decomp request catalogue.
- `answers.md`: each Phase C question with its evidence and its consequence for the PC exe.
- `psyz-map.md`: PSY-Z's layout and licence, and the 33 patches mapped to files, topics and PC counterparts.

Small files may be merged into `README.md`. Facts and short quotes only.

## Acceptance criteria

- Both repositories' pinned and HEAD SHAs are recorded with dates, and their licences are stated.
- Every file in the decomp's `docs/` appears in `docs-map.md`, and every document in the starting list is marked
  found, renamed or missing.
- Every `TM2_PORT_*` name in the decomp is listed, with the 34 that OpenTM2 v1.1.11 builds marked.
- Every Phase C question has an answer with a decomp `path:line`, or "not in the decomp" with what was searched.
- Nothing from either repository was built or run. No decomp code beyond short credited quotes, and no game data,
  is committed.

## Pitfalls

- **HEAD is not v1.1.11.** Survey at the pinned commits; note later changes separately.
- **Facts about the PlayStation exe are not PC addresses.** The decomp's addresses are MIPS `0x800xxxxx`. The PC exe
  has other record sizes (`0x898`/`0x880` against `0x814`/`0x854`), another settings layout (difficulty at `+0x28`
  against `+36`) and 60 Hz ticks, three per PlayStation frame ([rosetta/README](../rosetta/README.md), "What carries
  over"). Every answer still needs H03 before a patch relies on it.
- **Retail bytes.** If any folder holds game data (`bin/`, `split/`, `cdimage/`), never copy from it, and never commit
  decomp build outputs.
- **No licence means no rights.** If the decomp has no licence, record facts in your own words and quote only a few
  words. OpenTM2's MIT licence covers OpenTM2's own code only ([ARCHIVE_INVENTORY](../ARCHIVE_INVENTORY.md)).
- **Untrusted code.** Do not run `build.py`, `tools/*.py` or OpenTM2's `tools/decomp/wc.py`; OpenTM2's wrapper for the
  decomp build assumes Windows anyway (`tools/decomp/wc.py:32,83`).
- **Outward-facing steps need the owner.** Do not open issues, comment or contact the authors
  ([QUESTIONS](../QUESTIONS.md) D1).
- **Two `docs/` folders.** OpenTM2 and the decomp both keep one, and OpenTM2 often cites a bare document name. Check
  which repository a citation means: OpenTM2's own documents are the 23 `.md` files in its `docs/` folder, plus
  `BALANCE_CHANGES.md` and `README.md` at its root.

## Progress log
