# Strategy: what the TM2 PC mod should do now that OpenTM2 exists

> Written 2026-12-06 from the OpenTM2 v1.1.11 source, the [subsystem notes](README.md#subsystem-notes) and the
> [Rosetta pilots](rosetta/README.md). It answers [QUESTIONS](QUESTIONS.md) C1 and frames D1-D3. Nothing here is
> decided until the owner answers. OpenTM2 is `github.com/Tokatta007/OpenTM2`; its sources are cited as `path:line`.
> Handoff numbers (H01-H15) refer to the work packages indexed in the [README](README.md#handoffs).

**Recommendation: keep the 1997 PC exe as the mod's base (option A), and use OpenTM2, with the decompilation behind
it, as the map of the game's code. Add a light collaboration with the OpenTM2 author (option D) once the test kits no
longer ship a modified game exe. Do not adopt OpenTM2 as the new base now (option B). Decide on a partial move
(option C), starting with online play only, after the owner has played OpenTM2 for an evening with a PlayStation
disc.**

The reasons, in short:

- **The knowledge transfers, so option A just became much cheaper.** Nine desk checks of the mod's own exe (the
  "Rosetta pilots") found the PlayStation game's structures in the 1997 PC exe: car stats, the computer drivers'
  personalities and difficulty, weapons, route files, radar, draw order, car slots, match rules and audio. Several
  wishes that looked blocked by the closed exe now have a concrete path. A depth buffer is one of them.
- **What only OpenTM2 can give is a short list.** Rollback online play, four-player split screen, more than 8 online
  players, and kill cams with replays are impractical or very hard in the closed exe. Most other roadmap items have a
  path in the PC exe, and OpenTM2's test methods can be rebuilt there.
- **Adopting would cost the mod what makes it unique.** OpenTM2 has none of the mod's lighting and colour work: time
  of day, TUNNEL SHADE, GLOW FX, COLORS, the CRT look. It runs the PlayStation game, not the PC one, and every player
  needs the PlayStation USA disc.
- **A private fork would be alone online.** OpenTM2 matches players by a hash of the exact exe file, so a fork built
  by the owner would only meet copies of itself. Sharing OpenTM2's players means contributing to the official build,
  and nobody has asked the author yet whether outside contributions are welcome.
- **Online play is where a move could pay off soonest.** If the owner and the friend both own the disc, OpenTM2 gives
  them modern online play today, with no code to write. The price: OpenTM2's balance rules, and none of the mod's
  visuals.

## Terms used in this document

| Term | Meaning |
|---|---|
| Decomp (decompilation) | C source code, reconstructed from the game's machine code, that compiles back to the same machine code. OpenTM2 builds on TM2-Decomp, by the same author. In OpenTM2's pilot of 2026-10-09, 1947 of the 1948 functions in the decomp's `TM2_SOURCE_E0.EXE` compiled to the retail bytes (`docs/HYBRID.md:52-54`). |
| Recompiler | A tool that turns the PlayStation's MIPS machine code into C automatically ([02](subsystems/02-recompiler-runtime.md)). |
| Hybrid build | OpenTM2's release build. The decomp's C, with OpenTM2's hooks, is built into a PlayStation executable, which the recompiler then turns into PC code ([03](subsystems/03-hybrid-decomp.md)). |
| Rollback netcode | Each PC guesses the inputs it has not yet received, runs on, and re-runs the last few steps when a guess was wrong, so the game never waits. Lockstep instead waits for every input before each step. |
| Ordering table | The PlayStation's list of draw slots by depth. Polygons are drawn from far to near ("painter's order"). |
| Depth buffer | A per-pixel depth image, so near surfaces hide far ones whatever order they are drawn in. |
| Code cave | Space in or added to the exe where a binary patch puts new code. |
| State hash | A fingerprint of the game's memory, taken every frame, to prove that two runs (or two PCs) are identical. |
| Vanilla Plus | OpenTM2's 51 switchable fixes and balance rules (52 are defined, one of them retired: `src/vplus/vplus.c:42-153,170`), with an "Original" preset ([10](subsystems/10-vplus-fixes-balance-ai.md)). |
| Master server | A server that lists online games and helps PCs behind home routers reach each other ([13](subsystems/13-master-server-ranked.md)). |

## The four options at a glance

| Option | What it means | Main gain | Main loss | Effort | Verdict |
|---|---|---|---|---|---|
| **A. Keep patching, mine OpenTM2** | The PC exe stays the base. OpenTM2 and the decomp are read as documentation; their techniques are rebuilt in the exe and the test kit. | Keeps everything built so far; each roadmap item gets cheaper | Rollback, 4-player split screen, replays and OpenTM2's online players stay out of reach | Ongoing; research S-M per topic | **Main line** |
| **B. Adopt OpenTM2** | Play and test on OpenTM2. Port the mod's own features as OpenTM2 options or mods, upstream or in a fork. | A modern base with source code: online, split screen, depth, mods, deterministic tests | The PC game itself, a month of PC builds, DirectPlay play with existing installs, the dgVoodoo half of FX Studio | XL | **Not now** |
| **C. Hybrid** | The PC mod keeps the PC-specific goals; online, AI, level and mode work moves to OpenTM2. | Each platform does what it is best at | Two codebases and two test kits; work in one does not appear in the other | S (online only) to L | **Decide after the hands-on test, online first** |
| **D. Collaborate** | Share PC-version knowledge with the OpenTM2 author, report bugs, ask about the decomp. | Answers, goodwill, a possible home for the mod's ideas | Little: some time, and the project becomes known to the author | S-M | **Yes, after the kits change (H13)** |

Effort sizes are rough estimates: **S** = a session or a few hours; **M** = a few sessions (one to three days);
**L** = one to three weeks of build-chain work; **XL** = more than a month, or open-ended.

The options can be combined. D goes with any of the others, and C is a mix of A and B.

## What changed: the PC exe is the PlayStation game underneath

The 1997 PC version was ported from the same game code as the PlayStation version. The pilots tested how far that
holds. Each was a desk check: the mod's x97n test-kit exe was disassembled, never run. Pilot 01 was done firsthand;
the others were verified by independent agents. The in-game checks are still to do.

| Pilot | What carried over to the PC exe | What differs | What it unlocks in option A |
|---|---|---|---|
| [01 Car stats](rosetta/01-car-stats.md) (firsthand) | The stats block: 23 of 24 documented fields at the same offsets, with the PlayStation values; the same 15 car type codes | Acceleration sits at `+0xA8`, not `+0xAC` | Enemy prototypes (N16): the stats are immediates in the stats switch at `0x43846C`, except two that the compiler writes from a register |
| [02 AI and difficulty](rosetta/02-ai-and-difficulty.md) | The personality fields, the mood rule, the per-level rules | A performance percent (75, 120, 140) that OpenTM2 does not document; no "can't be seen" update throttle; AI record `0x880` bytes instead of `0x854`, with its stats, weapon and position fields at other offsets (the mood fields keep theirs); possibly the fire interval (base 300 against OpenTM2's 80: medium confidence, still open until the decomp settles the PlayStation value) | AI DIFFICULTY 1-10 (N13, F2): the difficulty byte (`0x624ED0`) and its three effects are mapped, and so are N4's fix points |
| [03 Weapons](rosetta/03-weapons-and-specials.md) | The weapon block, ids, damage numbers and recharge | PC countdown timers count 60 Hz ticks, three per PlayStation frame; counters that step once per frame keep OpenTM2's numbers | Balance work; the three retail bugs checked, which OpenTM2 fixes, have their mechanism in the PC exe |
| [04 Levels and routes](rosetta/04-levels-and-routes.md) | The same `TERRAIN\<stem>.PTS/.GRP/.RMP` files for the same 11 arenas; the route walk line for line | One teleporter height (544 on the PC, 520 in OpenTM2) | The level study (N18) and prototype levels (N17): the mod's lab levels already load `TERRAIN\LABn.*` |
| [05 Radar, views, HUD](rosetta/05-radar-views-hud.md) | The radar records, the blip rule and the box colour | The HUD text-colour call is an empty function on the PC | Radar colours (N5); the far-view freeze online (F4): the mod's own lead, the code at `0x43CDF8`, skips view 4's camera update in network games. That is the likely cause (stock by its layout, unproven; to confirm in the two-PC test) |
| [06 Car slots](rosetta/06-car-slots-and-car-files.md) | The car pipeline, car numbers and type codes | The PC's own model and texture containers (`DCPM`, `TCPM`), with the PlayStation header layout | New cars (D9, F6): the mod already uses a "base car" method like OpenTM2's, but two cars on the same base cannot meet in one match |
| [07 Draw order and depth](rosetta/07-draw-order-and-depth.md) | The 4096-slot ordering table and its slot formula, so the cause of car flicker | Polygons are clipped in 3D, not cut on screen | Car flicker (D11) fixes; **a depth buffer**: the Direct3D vertices already carry depth, but no depth surface is ever created |
| [08 Players and match rules](rosetta/08-players-cars-and-match-rules.md) | The car bookkeeping and round rules | Sized for 8 players, 15 car slots and one local view | Offline Deathmatch respawns and Gun Game look practical, teams medium; Juggernaut and King of the Hill are practical for the rules but hard for the marker and the hill drawing. DirectPlay's host-migration flag is set in the x97n exe (a stock exe should confirm it), groundwork for F1 |
| [09 Audio](rosetta/09-audio-and-music.md) | The sound and music code and its track rules | Music is CD audio through Windows MCI; effects use DirectSound | Music without the CD and separate volumes are practical |

Two lessons come with this:

- **Every fact still needs its own check.** The knowledge holds field by field inside the stats block, but the
  acceleration offset differs, the records around it are laid out differently (the AI record is `0x880` bytes, not
  `0x854`; the player record `0x898`, not `0x814`; the settings block has other offsets), and the difficulty system
  has a part that OpenTM2 does not document.
- **The checks are cheap.** The nine pilots were made by parallel sessions on 2026-12-05 and 2026-12-06, using the
  static scripts in [`rosetta/tools/`](rosetta/tools/).

## What OpenTM2 has that the PC exe cannot easily get

| OpenTM2 feature | Where in OpenTM2 | In the 1997 PC exe |
|---|---|---|
| Rollback online play, resync, joining a running match | `src/net/` ([12](subsystems/12-netcode.md)) | Impractical: rollback needs a game state that can be saved and re-run without drawing |
| Server browser, hole punching, relay, no VPN needed | `tools/master/`, `src/net/` ([13](subsystems/13-master-server-ranked.md)) | A list server is M; a relay needs a network shim (XL) |
| More than 8 online players (up to 16) | `src/net/session.h:15` (16 machines), `src/vplus/cars.h:12` (16 players) | Impractical for now: 8 is the PC's design ([rosetta/08](rosetta/08-players-cars-and-match-rules.md)) |
| Four-player split screen | `src/vplus/four.c` ([09](subsystems/09-ui-modes-local-play.md)) | Hard (XL): 13 places refuse a view index above 1 |
| 16-car matches | The decomp's `TM2_PORT_CARS=16` (`tools/decomp/wc.py:167-169`) | Hard but bounded: eight groups of fixed limits, mostly in the car module. The last is that cars bind by type, so each car needs its own slot and model, or 16 different types are needed, and a new type is a large job ([rosetta/08](rosetta/08-players-cars-and-match-rules.md), [rosetta/06](rosetta/06-car-slots-and-car-files.md)) |
| Kill cam, rewind, replays | `src/vplus/killcam.c`, `src/vplus/replay.c` ([11](subsystems/11-vplus-features-routes-hud.md)) | Impractical, except a death camera |
| Deterministic scripted tests with state hashes | `src/main.c`, `tools/test/` ([16](subsystems/16-tests-qa-perf.md)) | Partly: an in-exe test mode (handoff H08) needs a virtual clock, a fixed seed, input at the game's own input layer and a per-frame state hash. The PC's `rand()` is seeded from the clock, shared by about 400 call sites, and drawn in an order that depends on what is visible ([rosetta/05](rosetta/05-radar-views-hud.md)) |
| Depth buffer, widescreen, high resolution, 60 fps and uncapped frames | PSY-Z patches, `src/runtime/gpu.c` ([04](subsystems/04-rendering-core.md), [05](subsystems/05-rendering-patches-late.md)) | A depth buffer looks feasible ([rosetta/07](rosetta/07-draw-order-and-depth.md)); the mod already has window modes and 60/120/240 fps |
| Mods: characters and skins (one table of 128 mod cars for both), arenas, online sync | `src/mods/`, `src/vplus/mod_cars.c:1-3,33` ([15](subsystems/15-mods-system.md)) | The mod already has a base-car slot system: car numbers 15-63, 16 of them filled; whether they appear in normal car select is not yet traced ([rosetta/06](rosetta/06-car-slots-and-car-files.md)) |
| Music from files, rebinding, rumble | `src/music/`, the input code ([06](subsystems/06-audio-video-input.md)) | Music from files is practical ([rosetta/09](rosetta/09-audio-and-music.md)) |

## The owner's goals: which platform fits each

| Goal (roadmap) | Best fit | Why |
|---|---|---|
| Lighting, colours, glow, CRT, readable text (N1, N5-N10, D2) | A | These exist only in the mod. OpenTM2 has no CRT or scanline code ([05](subsystems/05-rendering-patches-late.md)), and a search of its `src/` and `docs/` finds no time-of-day, tunnel-lighting or colour-code feature ([feature gaps](FEATURE_GAPS.md), section 2). It has HUD styles, team colours and markers over cars. |
| Picture quality: depth, HD textures, menus as frames | B today; A now has a path for depth | OpenTM2 has a depth buffer, widescreen and high resolutions. Its sharper arena textures are 108 pictures taken from the PC version (`docs/FIRST_RUN_SETUP.md:76-79`), which the mod already runs. The PC exe's vertices already carry depth ([rosetta/07](rosetta/07-draw-order-and-depth.md)). |
| External FX: dgVoodoo2, ReShade, FX Studio | A | dgVoodoo2 wraps old DirectX games; OpenTM2 draws with Direct3D 12 or Vulkan (`src/main.c:792`). Whether ReShade works on OpenTM2 is untested. |
| AI difficulty 1-10, smarter AI (N13-N16, F2) | A, with OpenTM2 as the reference | The PC AI differs where difficulty works: the performance percent and the missing visibility throttle, and possibly the fire interval (medium confidence, still open) ([rosetta/02](rosetta/02-ai-and-difficulty.md)). Tuning done on OpenTM2 would need redoing on the PC. |
| Level study, prototype levels (N17, N18) | A, with OpenTM2's route tools | The same route files; the mod's lab levels already load them ([rosetta/04](rosetta/04-levels-and-routes.md), [11](subsystems/11-vplus-features-routes-hud.md)). |
| Online with the friend (N12, F1, F3, F4) | A (DirectPlay over a VPN: one two-PC session so far; the newer online builds still await their two-PC test, N12 and D4); C has the stronger technology | In the x97n exe the PC session sets DirectPlay's host-migration flag (a stock exe should confirm it), but the mod's HOST LEFT page still ends the match when the host leaves. F4 has a likely cause, to confirm in the two-PC test. OpenTM2 has rollback, but both players need the disc. |
| Online with a wider community | B or C, on the official build | OpenTM2 has public servers; the PC mod has none. |
| New match types | A (practical to hard, by mode), or C (already in OpenTM2) | [rosetta/08](rosetta/08-players-cars-and-match-rules.md) rates offline Deathmatch respawns and Gun Game practical, teams medium, and Juggernaut and King of the Hill practical for the rules but hard for the marker and the hill drawing. Playing them online over DirectPlay was not assessed, but the stock network mode "Endurance Match" already works like a deathmatch with respawns (medium confidence). |
| Four-player split screen | C or B | XL in the PC exe. |
| Imported cars (D9, D10, F6, F9) | A, or B as character mods | Both use the base-car method. |
| Faster, more reliable build tests (F8, the test rules) | A, borrowing OpenTM2's methods | Input tapes and state hashes inside the exe (H08). |
| Kits without game files | B by design; A through patches | OpenTM2 ships no files from the discs; the mod can ship patches (H13). |

## Option A: keep patching the PC exe and mine OpenTM2

**What it means.** The PC exe stays the base. Every roadmap item starts with a short "Rosetta" step: read what
OpenTM2 and the decomp say, find it in the PC exe, verify it, then build. OpenTM2's techniques (input tapes, state
hashes, a freeze watchdog, build-identity checks) are rebuilt in the mod's own exe and test kit.

**Benefits**

- Nothing built so far is lost: about a month of builds (x89 to x97), the test kit, the watcher, FX Studio, and
  DirectPlay play with the existing installs.
- Each roadmap item gets cheaper. The pilots already did the groundwork for N4, N5, N13, N16, N18, D11, F1 and F4.
- The mod stays the PC version: its look, its rules and its files.
- No new prerequisites: no PlayStation disc and no new toolchain.

**Costs**

- Binary patching stays slow: about 2 to 2.5 hours per build when it passes first time, and 1.8 fix rounds on
  average.
- Each OpenTM2 fact needs its own check in the PC exe: S per fact with the scripts, more for in-game checks.
- OpenTM2's techniques must be rebuilt in x86 code, not copied.

**Risks**

- **Hard limits of the closed exe.** Rollback, four-player split screen and replays stay out of reach (table above).
- **Mistaken transfers.** A PlayStation fact taken on trust can be wrong on the PC, as the acceleration offset shows.
- **Stale notes.** OpenTM2 moves fast, and these notes describe v1.1.11.
- **Distribution.** The public kits ship a modified game exe (see [Licensing and distribution](#licensing-and-distribution)).

**What is lost.** OpenTM2's ready platform: rollback online with public servers, split screen for four, kill cams
and replays, 16 online players, and its community. The owner can still play those in OpenTM2, just not inside the
mod.

**Effort.** Ongoing, as today. The research step is S-M per topic. The known big items, with the notes' estimates:

- a depth buffer: M for a depth pass on cars only, L-XL for full depth ([05](subsystems/05-rendering-patches-late.md),
  [rosetta/07](rosetta/07-draw-order-and-depth.md));
- music from files: practical ([rosetta/09](rosetta/09-audio-and-music.md));
- new match types: practical to hard, by mode; about M for a first offline Deathmatch, once the car reset is
  confirmed ([rosetta/08](rosetta/08-players-cars-and-match-rules.md); [feature gaps](FEATURE_GAPS.md), section 4);
- 16-car matches: hard but bounded (eight groups of fixed limits, the last being a slot and model, or a type, for
  each car);
- four-player split screen: XL.

**Prerequisites.** None new. Useful: read access to TM2-Decomp (handoff H01, owner approval), and a stock 1997 exe
to recheck addresses against.

**Licensing.** OpenTM2's own code and tools may be reused under MIT, which requires keeping its copyright and
permission notice (`LICENSE:12-13`). The MIT covers only OpenTM2's own code (`LICENSE:25-26`): the decomp patch
(`decomp/patches/0001-port-hooks.patch`) carries TM2-Decomp source, whose licence is unknown, as context lines. The
Flexure atlas may not be reused. The kit question (H13) stays open until the owner decides.

**Community and online.** The mod's online play stays between the owner and the friend over a VPN, with up to 8
players by design.

**Cadence.** The mod's own, which already reached several builds a day.

**Fit with the build chains.** The best fit today: the chain, the kit and the static tools exist and work. Two
improvements come from OpenTM2: an in-exe test mode with input tapes and per-frame state hashes (H08), and a Rosetta
step in every spec.

## Option B: adopt OpenTM2 as the new base

**What it means.** The owner and the friend play OpenTM2. The mod's own features are rewritten in C as OpenTM2
options or mods: in the official build if the author accepts contributions, otherwise in a fork.

**Benefits**

- **Source code instead of code caves.** Features are written, reviewed and tested as normal C.
- **Built in:** rollback online with a server browser, relay and host migration; up to 16 players; four-player split
  screen; 16-car matches; a depth buffer; widescreen and high resolutions; 60 fps and uncapped frames; mods with up
  to 128 mod cars, shared by skins and characters; music from files; kill cam, replays and photo mode; 51 switchable
  fixes and balance rules (`README.md:16-28`; `src/vplus/vplus.c:42-153,170`; notes
  [04](subsystems/04-rendering-core.md), [06](subsystems/06-audio-video-input.md),
  [09](subsystems/09-ui-modes-local-play.md), [11](subsystems/11-vplus-features-routes-hud.md),
  [12](subsystems/12-netcode.md), [15](subsystems/15-mods-system.md)).
- **A deterministic test harness:** input tapes, a headless mode, per-frame state hashes, 114 scripted scenarios
  (one name is defined twice, `tools/test/compare_builds.py:107,227`, and the later definition wins) and 29 recorded
  baselines. The baseline runs themselves are real-time and windowed ([16](subsystems/16-tests-qa-perf.md)).
- **Clean distribution:** no files from the game's discs in the releases (`LICENSE:28-30`; see the nuance under
  [Licensing and distribution](#licensing-and-distribution)).

**Costs**

- **Rewriting the mod's features.** Time of day, SUNSET TINT, TUNNEL SHADE (the dark tunnel walls and per-tunnel car
  tints are still previews), HEAT GLOW and the GLOW FX page, COLORS with presets and per-level saving, the CRT and B&W
  filters, TEXT SIZE and HUD TEXT colour: several dozen menu rows. XL in total. Each one may well be quicker in C
  than in x86; a one-feature pilot would measure that.
- **Setting up the build.** Windows, CMake, Ninja, Python 3 and an llvm-mingw clang (`README.md:46`). The release-style
  build also needs TM2-Decomp set up and built first, with its game files and its own toolchain (`README.md:60-72`),
  and the decomp scripts are Windows-only ([03](subsystems/03-hybrid-decomp.md)). The three submodules are empty in
  the source archive (`.gitmodules:1-9`).
- **Learning a large codebase.** About 65,000 lines of C in the `.c` files under `src/`, including a 20,144-line
  options module (`src/ui/options.c`) and an 8,523-line fixes module (`src/vplus/fixes.c`).
- **Recreating the test setup.** The harness needs build folders and test profiles that are not in the archive
  ([16](subsystems/16-tests-qa-perf.md)).

**Risks**

- **Online split.** OpenTM2's lobby identifies a build by an FNV-1a hash of the whole exe file
  (`src/net/lobby.c:93-114`) and refuses a joining machine whose hash differs (`src/net/lobby.c:721-723`). The master
  server lists only servers of the same build (`src/net/master.h:10`). A fork plays only with copies of itself.
- **Fork drift.** Upstream went from v1.0.0 to v1.1.11 in 15 days, with two releases on 2026-12-04
  (`BALANCE_CHANGES.md:10,26,34,102`). A fork needs frequent merges.
- **Decomp dependence.** Rollback needs the hybrid build's pieces; without them the netcode falls back to lockstep
  (`src/net/game_tm2.c:8-9,907-908`). 16 cars and mod cars also need decomp symbols
  ([09](subsystems/09-ui-modes-local-play.md), [15](subsystems/15-mods-system.md)). Many game changes live in the
  decomp itself as numbered "decomp requests" (`tools/decomp/wc.py:167-196`). The decomp's licence is unknown.
- **One author's direction.** The official build follows its author's choices. Online play always applies all of
  OpenTM2's balance rules (`src/vplus/vplus.c:306`; `BALANCE_CHANGES.md:3-4`), and they change between releases.
- **Updater trust.** The self-updater installs the newest GitHub release with no hash or signature check
  (`src/runtime/update.c:191-262`; [01](subsystems/01-build-release-updater.md),
  [17](subsystems/17-windows-release-binary.md)). Setting `check = off` turns it off (`README.md:40`).

**What is lost**

- **The PC game itself.** OpenTM2 runs the PlayStation code. PC behaviour that OpenTM2 lacks, such as the
  difficulty performance percent (possibly PC-only, [rosetta/02](rosetta/02-ai-and-difficulty.md)), goes unless it
  is recreated.
- **The PC work.** About a month of PC builds, and the PC-specific knowledge: addresses, the kit's memory map, the
  watcher.
- **DirectPlay play** with the existing installs.
- **Part of FX Studio.** The dgVoodoo2 half (profiles, scalers, the HDR route) goes, and possibly more, until ReShade is
  tested on OpenTM2.
- **The original rules online.**
- **Independence.** The owner no longer controls the base.

**Effort.** XL: setup M, learning M, porting the features XL, then upkeep with every upstream release.

**Prerequisites**

- The PlayStation USA disc (SCUS-94306) as a `.cue` with its `.bin` files, for the owner and for every online friend
  (`README.md:14,34-35`). The game checks for the 737,280-byte `SCUS_943.06` (`src/main.c:484-485`).
- Windows 10 or later (`recomplauncher.json:39-41`), and a GPU for Direct3D 12 or Vulkan.
- Optional: the 1997 PC version for sharper art; OpenTM2's setup names v1.0.3 (`docs/FIRST_RUN_SETUP.md:22`).
- For builds: the toolchain and the decomp above.

**Licensing.** OpenTM2's code is MIT: a fork keeps its notice. The Flexure atlas may stay in a fork or mod "as long as
the game stays free and non-commercial" (`assets/fonts/Flexure-NOTICE.txt:11-12`). PSY-Z's core is MPL-2.0
(`CMakeLists.txt:20`), so a fork that distributes changed PSY-Z files must publish those changes under the MPL, as
OpenTM2 does with its patch files. The licence of the kill-feed and heart art is unclear: `LICENSE:39` labels all of
`assets/art` as CC BY 3.0 icons from game-icons.net, but `assets/art/CREDITS.txt:14-21` says these pictures were drawn
by hand for OpenTM2 and gives them no licence.

**Community and online.** Upstream: OpenTM2's whole player base. A fork: only its own users.

**Cadence.** Upstream's: at least two releases on 2026-12-04 alone.

**Fit with the build chains.** Good in principle. C changes are easier to review than x86 patches, and about 490
`TM2PC_*` environment switches and a `--headless` mode (`src/main.c:3,687`) suit scripted tests
([01](subsystems/01-build-release-updater.md), [16](subsystems/16-tests-qa-perf.md)). But the chain would have to be
rebuilt: a new toolchain, a new test method, merges with upstream, and Windows sessions for every build.

## Option C: hybrid

**What it means.** The PC mod keeps what is specific to the PC version: the graphics and colour work, the external FX
stack, the PC content and PC single-player. Online play, AI research, level work and new modes move to OpenTM2.

C comes in three sizes:

| Variant | What moves | Effort |
|---|---|---|
| **C-online, online only** | The owner and the friend play OpenTM2 online. No code. | S |
| **C-lab, OpenTM2 as a lab** | OpenTM2's computer-versus-computer play (while spectating, or with "Everyone equal" targets) and scripted runs measure the AI and routes. That mode changes the AI it measures: the "can't be seen" throttle is off, aimed shots steer at each car's own target, and hits between computer cars are not divided by 4 (`src/vplus/fixes.c:4656-4668`). Vanilla Plus also changes how computer cars unjam, and some routes, unless the Original preset is on (`src/vplus/vplus.c:301`); and the PC's difficulty system differs ([rosetta/02](rosetta/02-ai-and-difficulty.md)). So the data describes neither the retail PlayStation AI nor the PC AI, and every result must be re-verified on the PC. | M-L |
| **C-split, full split** | New modes, levels and online features are built only in OpenTM2. | L, then ongoing |

**Benefits**

- Modern online play quickly (C-online).
- No need to build rollback, split screen or new modes into the exe.
- The PC mod keeps its identity.

**Costs**

- Two platforms, two test methods, two sets of addresses.
- Results move between them by hand. AI tuning from OpenTM2 has to be redone for the PC, whose difficulty system
  differs ([rosetta/02](rosetta/02-ai-and-difficulty.md)). Level geometry needs converting between the PlayStation
  (`.DMD`, `.TMS`) and PC (`.DPC`, `.TPC`) containers, although the route files are the same
  ([rosetta/04](rosetta/04-levels-and-routes.md), [rosetta/06](rosetta/06-car-slots-and-car-files.md)).

**Risks**

- Spreading the build chains thin.
- The mod's visuals do not come along online. Bringing them would be option B work.
- Players have to run two games.

**What is lost.** Online, the mod's visuals and the PC rules, since OpenTM2 online always applies its own balance
rules. The mod's online work (the online menu, the HOST LEFT page, name tags) goes unused; OpenTM2 has its own
equivalents ([08](subsystems/08-ui-options.md), [11](subsystems/11-vplus-features-routes-hud.md),
[12](subsystems/12-netcode.md)).

**Effort.** C-online: S (install and play). C-lab: M-L. C-split: L, then ongoing.

**Prerequisites.** As for B, for whatever moves: the disc for everyone who plays online; the toolchain only for C-lab or
C-split builds. C-lab can start with the release exe and its test switches.

**Licensing.** Both models at once: the PC kits (H13 applies) and OpenTM2's.

**Community and online.** OpenTM2's public servers for online, and the PC mod for its own players.

**Cadence.** Two release streams to follow.

**Fit with the build chains.** Moderate. The two existing sessions (A for the exe, B for models and coordination)
would each have to learn OpenTM2, or a third session would own it.

## Option D: collaborate with the OpenTM2 author

**What it means.** A session drafts a message, and the owner sends it if they want. The offer: PC-version knowledge,
and the bug reports and doc fixes these notes found. The ask: access to TM2-Decomp and its licence, and whether
outside contributions are welcome.

**What the mod can offer**

- **PC-version facts.** OpenTM2 already adopts PC-version behaviour: machine-gun bullets fly 25% farther "as in the
  PC version" (`src/vplus/vplus.c:136`; `BALANCE_CHANGES.md:88`), the PC's Santa (`src/vplus/vplus.h:43`) and
  Warthog's trim (`docs/VANILLA_PLUS.md:35`), plus the PC's art. The pilots found PC rules that OpenTM2 does not
  document, such as the difficulty performance percent ([rosetta/02](rosetta/02-ai-and-difficulty.md)).
- **PC file formats.** The TPC and DPC headers and the DPC relocation, which pilot 06 found
  ([rosetta/06](rosetta/06-car-slots-and-car-files.md)), and later the meaning of the TPC flag bit 4. OpenTM2's PC
  reader works around all three: it skips the pack headers, accepts bit 4 unexplained and reads only one DPC
  ([07](subsystems/07-assets-disc-uibuild.md)).
- **Model converters.** OpenTM2's mod guides announce a converter from common 3D formats as planned
  (`assets/mods/skins/_TEMPLATE/GUIDE.txt:82`). The mod's converters already write PC car files.
- **Other candidates** from the [feature gaps](FEATURE_GAPS.md): the texture-upscaling pipeline, for OpenTM2's HD
  texture slots (not the upscaled banks, which are made from the game's files), and name tags that hide behind walls.
- **Bug reports and doc fixes** from the notes' checklists: updater edge cases
  ([01](subsystems/01-build-release-updater.md)), a possible radar limit in 16-car matches and a duplicated test
  scenario ([03](subsystems/03-hybrid-decomp.md), [16](subsystems/16-tests-qa-perf.md)), stale docs
  ([08](subsystems/08-ui-options.md), [12](subsystems/12-netcode.md)).

**What the mod would get**

- Access to the decomp's documents (`CAR_STATS.md`, the AI notes, the retail bugs, the file formats), the most
  valuable next read (H01).
- A contact for PlayStation-side questions. The author also keeps a partial decompilation of Rogue Trip, "the same
  engine family" (`README.md:92-94`), whose cars the mod already converts (D10).
- A possible home for the mod's visual ideas, if the owner later wants one.

**Benefits.** Cheap, and useful under every other option.

**Costs.** S to draft a message; M per contribution.

**Risks**

- No answer, or a polite no.
- The project becomes known to the author.
- The kits' modified exe may sit awkwardly next to OpenTM2's "no game files" stance.
- Contributed code would be under MIT.

**What is lost.** Nothing material.

**Prerequisites.** The owner's go-ahead: by the handoff rules, nothing outward-facing happens without it
([handoff rules](handoffs/README.md#rules-for-every-handoff)). Best done after the kits stop shipping a modified exe
(H13).

**Licensing.** Contributions to OpenTM2 fall under its MIT licence.

**Community.** It opens a door to OpenTM2's Discord and players.

**Fit with the build chains.** No change. A session prepares the material, and the owner decides what to send.

**A sign of a similar workflow.** A build comment says that OpenTM2 keeps its SDL fixes as local patches because "SDL
takes no AI-written contributions" (`CMakeLists.txt:47-48`). Its design notes record "the user's" decisions (for
example `docs/CUSTOM_BATTLE.md:3`). Both suggest an author directing an AI coding assistant, much as the owner directs
the build chains. This is an inference; OpenTM2 does not say so.

## Side by side

### Prerequisites

| Prerequisite | A | B | C | D |
|---|---|---|---|---|
| PlayStation USA disc (SCUS-94306) as `.cue` + `.bin` | no | yes, every player | yes, for what moves (online: every player) | no (yes for a hands-on look) |
| Windows 10 or later (`recomplauncher.json:39-41`) | already | yes | yes | no |
| Build toolchain: CMake, Ninja, Python 3, llvm-mingw clang (`README.md:46`) | no | yes | only for C-lab or C-split builds | no |
| TM2-Decomp set up and built (`README.md:60-62`) | no (read it: H01) | only for builds (the release exe already has rollback, 16 cars and mod cars) | only for C-lab or C-split builds | no |
| The 1997 PC version | yes | optional, for sharper art | yes | no |
| The owner's decision | none to continue; decisions 4 and 6 below (H13, H01) help | QUESTIONS C1 | QUESTIONS C1, D3 | QUESTIONS D1 |

### Licensing and distribution

| Item | Status | What it means |
|---|---|---|
| OpenTM2's own code and docs | MIT (`LICENSE:1-21`), for OpenTM2's own code only (`LICENSE:25-26`); copies keep the copyright and permission notice (`LICENSE:12-13`) | A: reuse tools and snippets with the notice, but not the TM2-Decomp source quoted in `decomp/patches/`. B: a fork keeps the notice. D: contributions become MIT. |
| Flexure glyph atlas | Used by permission of T26, only in OpenTM2 and its derivatives, while free and non-commercial (`assets/fonts/Flexure-NOTICE.txt:4-14`) | A: not usable. B: may stay in a fork or mod. |
| Community art (kill feed, heart) | Unclear: `LICENSE:39` labels all of `assets/art` as CC BY 3.0 game-icons.net icons, but `assets/art/CREDITS.txt:14-21` says these were drawn by hand for OpenTM2, with no licence given | Ask before any reuse. |
| PSY-Z renderer | MPL-2.0 core (`CMakeLists.txt:20`) | B: a fork that distributes changed PSY-Z files must publish the changes under the MPL. |
| TM2-Decomp | Licence unknown; not accessible to these sessions | B and C builds depend on it; A reads it as a reference. |
| The game's code and content | © their owners (`LICENSE:25-30`) | All options. |

**Game files.** OpenTM2 says that no game files are included in its repository or releases (`LICENSE:28-30`;
`README.md:14`). It makes its menu pictures from the player's own discs on first start
([07](subsystems/07-assets-disc-uibuild.md)) and reads the game's data from the player's disc. One nuance: its
release exe embeds a game executable image built from the TM2-Decomp's C, which it boots instead of the disc's
executable (`src/main.c:548-563`); the binary analysis measured that image at 753,664 bytes
([17](subsystems/17-windows-release-binary.md)). So OpenTM2 ships compiled game code, but no file copied from the
game's media.

The TM2 PC mod's public test-kit releases ship a modified copy of the game's exe. That is a changed copy of one of the
game's copyrighted files. What follows from it:

- OpenTM2's practice avoids shipping original files; the mod's kits do not.
- A rights holder could ask for such releases to be taken down. Patches avoid that exposure for the exe.
- A collaboration (D) is easier to propose when both projects follow the same practice.
- Launchers such as RecompLauncher assume the player supplies the game (`recomplauncher.json:6-21`).
- The fix is handoff H13: a patch applied to the player's own exe, with checksums before and after, much as OpenTM2
  validates the player's disc (`src/main.c:482-546`). It would also help the two-PC test, because both PCs would
  prove the same base exe and the same patch. An audit of exactly what each kit contains is its first step.

### Community and online population

| | TM2 PC mod | OpenTM2 |
|---|---|---|
| Who plays online today | The owner and one friend, over a VPN | Unknown. The public infrastructure exists: two default master servers (`src/settings.h:102-105`), a server list posted to Discord, and ranked stats published as JSON since v1.1.0 ([13](subsystems/13-master-server-ranked.md)) |
| Who can join | Anyone with the 1997 PC version, the kit and the VPN | Anyone with the PlayStation USA disc and the same OpenTM2 exe |
| Players per match | Up to 8 (the DirectPlay session, [rosetta/08](rosetta/08-players-cars-and-match-rules.md)) | Up to 16 machines and players (`src/net/session.h:15`; `src/vplus/cars.h:12`) |
| Signs of a community | The public test-kit releases | A Discord and a website (`README.md:4-6`); bug reports credited to players in code comments within days of release (for example `src/ui/options.c:13350`, dated 2026-12-01); a server with more than 32 mods led to a higher limit in v1.1.3 (`src/net/lobby_mods.c:22`); community art (`assets/art/CREDITS.txt:14-21`) |
| How to measure | Not needed | Look at the public server list and stats at a few times of day, with the owner's go-ahead for that web check |

If the mod is meant for a public audience one day, OpenTM2 will compete for it. For play between the owner and the
friend, population matters less than reliability.

### Maintenance cadence

| | TM2 PC mod | OpenTM2 |
|---|---|---|
| Recent pace | Builds x89 to x97 from early November to early December 2026, several a day at peak | v1.0.0 on 2026-11-20 to v1.1.11 on 2026-12-05 (`BALANCE_CHANGES.md:102,10`); version numbers ran through 1.0.0-1.0.25 (v1.0.25: `src/main.c:769`) and 1.1.0-1.1.11; v1.1.8 and v1.1.10 both on 2026-12-04 (`BALANCE_CHANGES.md:26,34`) |
| History | Builds since at least early November 2026 | Dated design notes from early October 2026 (`docs/ONLINE_PLAN.md:3`, `docs/RECOMP_PROTOTYPE.md:32`); the hybrid became the play build on 2026-10-11 (`docs/HYBRID.md:206`) |
| Delivery | GitHub releases; kits with install, update and check tools | GitHub releases, a self-updater (`src/runtime/update.c`) and RecompLauncher (`README.md:41-42`) |
| People | The owner and Claude Code sessions | One main author "and the OpenTM2 contributors" (`LICENSE:3`), plus community testers and artists |
| What it implies | Changes stay under the owner's control | Notes go stale within days: recheck facts against the newest release; a fork drifts fast |

### Fit with the Claude Code build chains

| Aspect | A | B | C | D |
|---|---|---|---|---|
| Change process | Unchanged: spec, build twice, two reviews, scripted game test, release | New: C changes, CMake builds, decomp sync and build (about 45 s, about 4.5 min after a sync: `decomp/README.md:15-16`), merges with upstream | Both processes | None |
| Where sessions run | The owner's PC for builds and game tests; cloud sessions for static research | Windows for builds and tests (`README.md:46`); cloud sessions for reading | Both | Cloud |
| Testing | SendInput, memory reads and screenshots, inside a build cycle of about 2 to 2.5 hours; improvable with H08 | Input tapes, state hashes and baselines; the baseline set runs in real time, windowed, about 52 minutes in sequence ([16](subsystems/16-tests-qa-perf.md)) | Both | None |
| Review | x86 patches, with traps such as compiler register reuse ([rosetta/01](rosetta/01-car-stats.md)) | C changes, in some very large files | Both | None |
| Research | A Rosetta step per item (S-M) | Read the code directly | Both | Questions answered upstream |

## Recommendation and plan

**Main line: A, plus D once the kits change. C-online (online only) is decided after the hands-on test. B is revisited
only on clear triggers.**

### Now: no decision needed

1. **Continue the roadmap on the PC exe**, each item starting from its pilot:
   - N13 and F2, AI difficulty: the difficulty byte and its three effects are mapped
     ([rosetta/02](rosetta/02-ai-and-difficulty.md)).
   - N18, the level study: a reader for the `TERRAIN` files is ready, but untested on real game files
     ([rosetta/04](rosetta/04-levels-and-routes.md)).
   - N4, the OPPONENT AI fix: the fix points are listed ([rosetta/02](rosetta/02-ai-and-difficulty.md)).
   - N5, radar colours: the colour table and the frame the stock code never sends
     ([rosetta/05](rosetta/05-radar-views-hud.md)).
   - D11, car flicker: an exact sort inside each slot needs no new table
     ([rosetta/07](rosetta/07-draw-order-and-depth.md)).
2. **Add an in-exe test mode** with input tapes and per-frame state hashes (H08), modelled on OpenTM2's harness
   ([16](subsystems/16-tests-qa-perf.md)). It needs a virtual clock, a fixed seed, input at the game's own input layer
   and a per-frame state hash. The hard part is `rand()`: one clock-seeded generator shared by about 400 call sites,
   drawn in an order that depends on what is visible ([rosetta/05](rosetta/05-radar-views-hud.md)).
3. **Run the planned two-PC DirectPlay test** (N12). It shows whether DirectPlay is good enough for two players.

### Gate 1: the hands-on evaluation (H09)

- **Needs:** the PlayStation USA disc image (`.cue` + `.bin`), the owner's Windows PC and one evening. Optional: a
  clean PC install or disc image for sharper art. Do not point OpenTM2 at the modded folder: its PC reader relies on
  fixed index tables ([07](subsystems/07-assets-disc-uibuild.md)).
- **Do:** install the release (no build needed); play a few matches; try the depth, widescreen and frame-rate
  options; try ReShade on it; compare the feel with the PC version; if the friend has the disc, play one online match.
- **Output:** a short verdict covering feel, looks and online, and what the mod's features would add.

### Gate 2: the online path (QUESTIONS D3)

- If the two-PC DirectPlay test passes and the owner is happy with it, keep option A for online play.
- If DirectPlay keeps failing, or OpenTM2's online play is clearly better and both players own the disc, move online
  play to OpenTM2 (C-online). That means accepting OpenTM2's balance rules and playing online without the mod's visuals.

### Gate 3: collaboration (QUESTIONS D1, D2)

1. Switch the kits to patches (H13).
2. A session drafts a message (H12): the PC-version findings, the bug reports and doc fixes, and the questions about
   the decomp and about contributions.
3. The owner sends it, or not.

### Triggers to reconsider option B

Reconsider adoption only if all of these hold:

- The hands-on test is positive, and the owner and the friend own the disc.
- The author welcomes outside contributions, AI-written ones included.
- A one-feature pilot, for example SUNSET TINT or the CRT filter as an OpenTM2 option, takes clearly less chain time
  than the same feature took in the PC exe.
- The owner prefers OpenTM2's audience to the PC version itself.

Even then, contribute the features to the official build rather than keeping a private fork, because a fork's exe
hash cuts it off from OpenTM2's online players. Visual-only options fit OpenTM2's online model as long as they never
change game memory or use the game's shared random-number generator. OpenTM2 warns that drawing a view can consume it
([04](subsystems/04-rendering-core.md)).

## Decision points for the owner

| # | Decision | Options | Recommendation | When |
|---|---|---|---|---|
| 1 | The direction (QUESTIONS C1) | A, B, C, or decide after H09 | A now; C-online after H09; B only on the triggers above | Now |
| 2 | The hands-on test (H09) | Yes / not now | Yes, one evening, if the disc is available | The next free evening |
| 3 | The online path (QUESTIONS D3) | DirectPlay over a VPN / OpenTM2 online / both | Run the two-PC DirectPlay test first, then compare | After N12 and H09 |
| 4 | Kits without a modified exe (QUESTIONS D2, H13) | From the next kit / later / no | From the next kit | Before contacting anyone |
| 5 | Contacting the author (QUESTIONS D1, H12) | Draft a message / not now / no | Draft one after H13 | After decision 4 |
| 6 | Attaching TM2-Decomp read-only (QUESTIONS C3, H01) | Yes / no | Yes | Now |
| 7 | If work ever moves: upstream or fork | Upstream / fork | Upstream | Only with B or C-split |

## Questions to ask the owner

1. Do you own the PlayStation USA disc of Twisted Metal 2 (SCUS-94306), or an image made from it? Does your friend?
2. Will you spend one evening trying OpenTM2 (H09), and, if your friend has the disc, one online match with them?
3. What matters more to you: the 1997 PC version itself (its look, its rules, its files), or the best Twisted Metal 2
   to play with friends?
4. Should online play stay between you and your friend, or reach a wider community?
5. Which comes first in the next month: AI difficulty (N13), the level study (N18), the two-PC online test (N12), or
   graphics (N5-N10)?
6. May a session draft a message to the OpenTM2 author for you to send? What may it share: the PC-version findings,
   the bug reports, the fact that the mod's features exist?
7. Should the next test kit ship a patch for your own exe instead of a modified exe (H13)?
8. Which PC version do you have? OpenTM2 names v1.0.3 for its sharper art. Is there an unmodified install or disc
   image to point it at?
9. If work ever moves to OpenTM2, would you contribute your features to the official build (shared with every OpenTM2
   player, under MIT), or keep a private fork (only for you and your friend)?

## Sources

- **Subsystem notes:** [01](subsystems/01-build-release-updater.md) build, licence and updater;
  [03](subsystems/03-hybrid-decomp.md) hybrid build; [04](subsystems/04-rendering-core.md) and
  [05](subsystems/05-rendering-patches-late.md) rendering; [07](subsystems/07-assets-disc-uibuild.md) discs and PC
  files; [09](subsystems/09-ui-modes-local-play.md) modes; [10](subsystems/10-vplus-fixes-balance-ai.md) Vanilla Plus;
  [11](subsystems/11-vplus-features-routes-hud.md) routes and HUD; [12](subsystems/12-netcode.md) netcode;
  [13](subsystems/13-master-server-ranked.md) master server; [15](subsystems/15-mods-system.md) mods;
  [16](subsystems/16-tests-qa-perf.md) tests; [17](subsystems/17-windows-release-binary.md) release binaries.
- **Rosetta pilots** 01-09 and the address map: [rosetta/README.md](rosetta/README.md).
- **OpenTM2 v1.1.11 source**, read as data and never built or run: cited inline as `path:line`.
- **The mod's roadmap and build records**, for the goals, the build process and the build history.
- **Related documents:** the [evaluation](EVALUATION.md), the [feature gaps](FEATURE_GAPS.md), the
  [questions](QUESTIONS.md), the [archive inventory](ARCHIVE_INVENTORY.md) and the [handoff index](README.md#handoffs).
