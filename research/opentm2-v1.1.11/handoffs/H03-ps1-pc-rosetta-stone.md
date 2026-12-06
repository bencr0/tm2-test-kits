# H03: PS1-to-PC "Rosetta stone": locate decomp knowledge in the 1997 PC exe

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: all exe items: N4, N5, N12-N18, D1, D2, D8, D9, D11, F1-F6, F9, B6, B8 | Effort: 8-12 hours for the stock-exe recheck, then 4-8 hours per new target (open-ended) | Needs: the x97n test-kit exe (this repository's `x97n-test` release) and Python with `pefile` and `capstone`; the owner's own stock 1997 exe for the recheck (never committed); the owner's Windows PC and the scripted test kit for "verified in game" marks; Ghidra or a similar disassembler is optional

## Goal

Keep the PS1-to-PC address map growing and make it trustworthy. The map lives in
[rosetta/README.md](../rosetta/README.md#address-map); keep it there. Four parts:

1. **Confirm the existing entries on a stock exe.** Every entry so far comes from one patched exe, the mod's x97n
   test-kit exe. Check each one against an unpatched 1997 exe, and read the stock values the pilots could only infer.
2. **Cover the targets no pilot has covered yet,** in the priority order below, one pilot document per target.
3. **Mark each entry** with the exe it was checked in, and "verified in game" (with a date) once the scripted kit has
   read it.
4. **Optionally, set up a disassembler project** seeded from the map, so that later sessions work faster.

Each entry stays a fact: PlayStation symbol or field, PC address, confidence, evidence (pilot and finding), exe.

## Why this matters (what OpenTM2 gives us)

- **Context.** OpenTM2 is a PC port of the PlayStation Twisted Metal 2 (by Tokatta007; MIT for its own code). The
  TM2 PC mod patches the 1997 Windows version's exe instead. The two share the game's code lineage but not its
  addresses, so every PlayStation fact must be found again in the PC exe before a patch relies on it
  ([rosetta/README](../rosetta/README.md)).
- **OpenTM2 and the decomp document the PlayStation game address by address.** OpenTM2 names 155 game functions it
  wraps or replaces (`src/overrides.json`), sizes all 1,775 functions (`docs/recomp_inventory.json`;
  `docs/RECOMP_INVENTORY.md:20-64`), gives the car records' sizes and base addresses (`src/vplus/cars.h:1-38`; their
  fields are spread through `src/vplus/fixes.c`) and lists the per-player arrays
  (`tools/recomp/rebase_arrays.tsv:1-37`). The decomp adds named C for every function
  ([H01](H01-decomp-and-psyz-survey.md)).
- **The PC exe is that game, recompiled.** Nine pilots found the PlayStation layouts, constants and rules in the PC exe
  ([rosetta/README.md](../rosetta/README.md), "What carries over, and what does not"). Addresses never carry over and
  whole records changed size, so every fact must be found again. Once found, a roadmap item starts from a patch point
  instead of a search ([ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md), Summary).
- **The original priority targets are covered by pilots:**

  | Target | Pilot | What is still open |
  |---|---|---|
  | Car stats table | [01](../rosetta/01-car-stats.md) | Unnamed stats fields; values on a stock exe |
  | AI parameters | [02](../rosetta/02-ai-and-difficulty.md) | AI aiming, the pack director, AI-on-AI damage (handoff [H02](H02-ai-difficulty-system.md)) |
  | Weapon damage, fire interval | [03](../rosetta/03-weapons-and-specials.md), [02](../rosetta/02-ai-and-difficulty.md) F4 | The power missile's 15, the burn time, four unread special cases |
  | Level and route loaders | [04](../rosetta/04-levels-and-routes.md) | The GRP header, RMP heights, three arenas' level events (handoff [H04](H04-level-formats-and-structure-study.md)) |
  | Radar draw | [05](../rosetta/05-radar-views-hud.md) | The stock range check (overwritten in x97n), the mod's own radar frame |
  | HUD text draw | [05](../rosetta/05-radar-views-hud.md) F18-F19 | Where front-end letters get their colour (D2); where the HUD is drawn in a match ([07](../rosetta/07-draw-order-and-depth.md)) |
  | Object sort, draw order | [07](../rosetta/07-draw-order-and-depth.md) | The emitters' list sizes, table B, the mod's slot code `0x12A8822` |
  | Camera views | [05](../rosetta/05-radar-views-hud.md) F10-F15 | The far view online (two PCs), the view field's offset |
  | Car slots, players, audio | [06](../rosetta/06-car-slots-and-car-files.md), [08](../rosetta/08-players-cars-and-match-rules.md), [09](../rosetta/09-audio-and-music.md) | Stock array sizes hidden by the mod's patches; the model node kinds (handoff [H05](H05-car-pipeline-and-new-car-slots.md)) |

- **The big caveat is the exe.** The mod rewrote 1,045 absolute operands in place to point into its own sections (982
  of them into `.tm2bss`), hooks many sites (such as the stats tail, `0x438547 -> 0xE11700`), and moved arrays such as
  the computer-car records to `0xE2110C`
  ([rosetta/06](../rosetta/06-car-slots-and-car-files.md), "Not found / open"). The stock addresses and sizes of
  everything it moved can only be read from a stock exe.

## Inputs to read first

1. [rosetta/README.md](../rosetta/README.md): the pilots, what carries over, the method, the address map and its rules.
2. [rosetta/tools/README.md](../rosetta/tools/README.md): what each script does. Most targets need only these.
3. Each pilot's verdict, "Not found / open" and "Next steps":
   [01](../rosetta/01-car-stats.md), [02](../rosetta/02-ai-and-difficulty.md),
   [03](../rosetta/03-weapons-and-specials.md), [04](../rosetta/04-levels-and-routes.md),
   [05](../rosetta/05-radar-views-hud.md), [06](../rosetta/06-car-slots-and-car-files.md),
   [07](../rosetta/07-draw-order-and-depth.md), [08](../rosetta/08-players-cars-and-match-rules.md),
   [09](../rosetta/09-audio-and-music.md). Pilot 06 explains the in-place operand rewrites and the `.bss` alias trap.
4. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) section 1 (the PS1 symbol map) and section 16 (the method, the next
   targets and the open leads).
5. [subsystems/02-recompiler-runtime.md](../subsystems/02-recompiler-runtime.md) (OpenTM2's symbol map files) and
   [subsystems/17-windows-release-binary.md](../subsystems/17-windows-release-binary.md) (how a binary was studied
   statically).
6. If done: [H01](H01-decomp-and-psyz-survey.md)'s survey. A committed decomp symbol table, if the survey found one, is
   the best list of PS1 names to look for.
7. OpenTM2 v1.1.11 (MIT), read as data: `src/overrides.json`, `docs/recomp_inventory.json`,
   `docs/RECOMP_INVENTORY.md:20-64`, `src/runtime/rebase_table.h`, `tools/recomp/rebase_arrays.tsv:1-37`,
   `src/vplus/cars.h:1-38`.

## Prerequisites and setup

- **The x97n exe.** Download `TM2_x97n_test_kit.zip` from this repository's `x97n-test` release into an empty scratch
  folder outside the repository (`gh release download x97n-test -p TM2_x97n_test_kit.zip -D <folder>`; in a cloud
  session that is refused, so use the REST API as [H02](H02-ai-difficulty-system.md) describes: the asset id from
  `repos/{owner}/{repo}/releases/tags/x97n-test`, then the asset with `Accept: application/octet-stream`). Check that
  `TM2_V148x97n_windowed.exe` has MD5
  `c4128b3ae5cd3172788f9174036a1f13` (PE timestamp 1997-10-31 19:57:44 UTC). Never commit it.
- **A stock exe, from the owner.** Phase B needs an unpatched `TM2.EXE` from the owner's own installation or disc. Do
  not look for one anywhere else. Either work on the owner's PC (an attached computer, with the owner's go-ahead), or
  have the owner place a copy in a private scratch location. Record only its facts: size, MD5, SHA-256, PE timestamp,
  section table. It must be the same release the mod patches: compare the PE timestamp and the section layout with
  x97n's. (OpenTM2 calls the PC release it reads v1.0.3, `docs/FIRST_RUN_SETUP.md:22`.) If it differs, say so and compare
  with care.
- **Optionally, the owner's newest mod exe,** to check that the map still holds for the current build.
- **Python.** A virtual environment with `pefile` and `capstone`. Run every script with `python -I`, from a folder that
  does not contain the exe.
- **A disassembler (optional).** Ghidra (headless or with its interface), or rizin or radare2 if Ghidra cannot be
  installed. The exe was built with Watcom: arguments travel in `EAX`, `EDX`, `EBX` and `ECX`. Check whether your
  tool knows that convention; if not, define a custom calling convention or annotate functions by hand. A project
  folder holds the exe's bytes: keep it in scratch and never commit it.
- **In-game checks need the owner's PC** and the kit, with its rules: read memory only (only the documented DEBUG
  bytes may be written, and DEBUG rows are toggled through the menu), respect the test lock while the owner plays,
  build twice, at most two matches in a row.

## Checklist

### Phase A: set up and reproduce

- [ ] 1. Claim the handoff (`Status: in progress (<session or date>)`).
- [ ] 2. Get the x97n exe and check its MD5. Reproduce one command from each of three pilots and compare with the pilot
  docs: `carstats.py EXE out.json` (pilot 01), `terrain_loaders.py EXE` (pilot 04), `cars_swscan.py EXE 0xe` (pilot 06,
  the eleven car-number switches).
- [ ] 3. Run `terrain_quotecheck.py EXE <pilot>.md` on every pilot doc. It decodes each quoted instruction again at its
  address and reports mismatches. Pilot 04 passed (345 lines); fix or report any other mismatch.

### Phase B: confirm the map on a stock exe

- [ ] 4. Get the stock exe's facts from the owner (see setup) and record them. Compare its sections with x97n's: expect
  the same `BEGTEXT` (`0x410000`), `DGROUP` (`0x4E0000`) and `.bss` (`0x4F0000`), and none of the mod's sections
  (`.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code` `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000`).
- [ ] 5. Make a patch census: compare `BEGTEXT` and `DGROUP` byte for byte between the two exes. Classify each
  difference with the relocation table (the exe's list of every absolute address in its original code): a hook (a `call`/`jmp` into the mod's sections), an operand rewritten in place
  (pilot 06's `cars_inplace.py` lists 1,045), a run of `nop`s, or anything else. Record counts per range and the hook
  addresses, not bytes. Write it as a small script in `rosetta/tools/` with a README row.
- [ ] 6. Read the stock values the pilots inferred, on the stock exe. At least:
  - `0x4753B5` (pilot 06 expects `B9 18 60 62 00`, a 1,200,000-byte model buffer at `0x626018`), the opponent divisor
    at `0x477751`, the cars per level at `0x474DDC`-`0x474E0B`, the Sweet Tooth jumps at `0x477681` and `0x477718`, and
    the code strings at `0x4E22BB` and `0x4E22D0` (expected HH and RK) ([06](../rosetta/06-car-slots-and-car-files.md));
  - the stock targets of the rewritten operands at `0x4583F7`, `0x4583DC`, `0x4583EA`, `0x45761B` and `0x496FFB`: the
    stock computer-car records (expected 9 records at `0x5075E8`-`0x50C2AF`), their tables and the texture table
    ([06](../rosetta/06-car-slots-and-car-files.md), [08](../rosetta/08-players-cars-and-match-rules.md));
  - the target array (expected `0x502FB4`), the lives array (expected settings `+0x17 + i`) and the DirectPlay flags
    `0x44` ([08](../rosetta/08-players-cars-and-match-rules.md));
  - the radar's range check `0x436AD1`-`0x436AF6` (unreadable in x97n) and its end-of-draw reset at `0x4367C5`
    ([05](../rosetta/05-radar-views-hud.md));
  - `0x43CDF8`-`0x43CE04` (the far view's network skip), `0x45916F`-`0x45918C` (the AI gate), `0x452D28` (the empty
    `fontSetColor`) ([05](../rosetta/05-radar-views-hud.md));
  - the stats switch values: run `carstats.py` on the stock exe and diff with x97n ([01](../rosetta/01-car-stats.md));
  - the level-9 entry of the level switch table `0x457678` and the three 14-byte name slots at `0x4E2284`, `0x4E2422`,
    `0x4E2491` ([04](../rosetta/04-levels-and-routes.md));
  - the five CD search loops and the movie wrapper `0x4751DC` ([09](../rosetta/09-audio-and-music.md));
  - any caller of the table-B setter `0x46CBAC`, and the packet-buffer set-up at `0x46CC01`-`0x46CC3D`
    ([07](../rosetta/07-draw-order-and-depth.md)).
- [ ] 7. For every row of the address map, record the stock result: same address and code, different (say how), or not
  checkable. Add the result to the map, for example as a column "Checked in" (`x97n`, `x97n + stock`) and a note on any
  difference. Keep the tables readable; do not start a second copy of the map.
- [ ] 8. Write the results as a pilot document, `rosetta/NN-stock-exe-recheck.md` (NN = the next free number), in the
  usual shape. Add a dated line under each pilot "Not found / open" item it settles.

### Phase C: new targets

- [ ] 9. Pick targets in this order, unless the owner's current priority says otherwise ([QUESTIONS](../QUESTIONS.md)
  C2). Start each from the anchors in [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) section 16:

  | # | Target | For | PS1 anchors (OpenTM2) | PC starting points |
  |---|---|---|---|---|
  | 1 | AI aiming, the pack director, AI-on-AI damage, the control block | N13, F2, N4, N16 | `src/vplus/fixes.c:3468-3470,4656-4697`; `src/profile/feat_hooks.c:282` | H02's locate plan; the target-table readers `0x45AFD5`, `0x45B00F`, `0x45C66B`; car damage `0x4210E4` |
  | 2 | Effect sprites (fire, smoke, explosions, screen flash) | N6-N10 | 150 x 48 bytes at `0x80185144`; drawer `0x80110BE4` (`src/vplus/interp.c:81-95`; `decomp/patches/0001-port-hooks.patch:392-436`) | A `0x30` stride with a bound of 150 (`0x96`); `sar 3` and a 512 clamp; textured quads in the dispatcher `0x4B67D0`; neighbours of the bullet pool `0x4F0910` |
  | 3 | The game object pool | N14, name tags | 128 x `0x128` at `0x8019A950` (`src/vplus/interp.c:19,55-57,176-190`) | The slot objects `0x503048` and per-slot pointers `0x503088`; the scene walk `0x4A0E20` |
  | 4 | Pickups and their respawn | N14, N17 | 50 x 16 bytes at `0x80183F7C`; `pickupRespawnTick` `0x8010AED0` (`src/vplus/fixes.c:1352-1360,4812-4824,4940`) | The object callback `0x44F20C` and its id switch `0x44F86D` (ids 401-430 are `0x191`-`0x1AE`); a period of 200 or 600 |
  | 5 | Field of view and projection | B6 (Hor+ widescreen) | `docs/RENDER_PLAN.md:27-31,176-182` | The projection `0x48C890` and its scale `[0x9F7818]`; the clipper `0x48F59C`; the viewport set-up `0x4B5E50` |
  | 6 | Level events and destructibles | N14, N15, N18 | `src/vplus/fixes.c:2806-2813`; `src/profile/feat_hooks.c:597-601,671-703` | The level-event switch `0x46C87E`; LA's events `0x4116B0`; pilot 04 F15's leads |
  | 7 | HUD layout and fonts; where front-end letters get their colour | D2, N1 | `src/assets/uibuild.c:448-453`; `src/ui/gamefont.c:3-9`; `src/vplus/rumble.c:162-168` | The 15 callers of `0x452D28`; colour bytes `0x502818`; palette `0x5025F8`; the match loop's emit calls `0x41321C`, `0x45052C`, `0x489D20` |
  | 8 | Controls and input mapping | N14, local two-player | `src/controls/bindings.c:3-58` | The strings "InputKeyboardMap" and "InputJoystickMap"; `DirectInputCreateA`; the mod's player-2 key table `0xE19800` |
  | 9 | Car texture budget | D9, D10, F6 | `docs/CUSTOM_BATTLE.md:121-123`; `src/vplus/cars.c:41,65-67` | The texture install `0x496FD8`; the mod's `0x7F0` texture cap; the texture table at `0xE40000` |
  | 10 | The respawn reset and the car-pair tables | H14 match types | `src/vplus/fixes.c:1869-1878`; `src/main.c:306-316` | The player-car set-up `0x437850`; the 35 references in `0x459BEE`-`0x45C21D` |

- [ ] 10. For each target: collect the PS1 anchors (constants, strides, field offsets, call shapes); search the PC exe
  (immediates, the relocation index, loop bounds with `match_loopbounds.py`, string references); prove each match from
  the instructions; then have it re-derived independently (a second session or agent works it out from scratch, as for
  pilots 02-09). Rate the confidence only after the re-derivation.
- [ ] 11. Write each target as a pilot document `rosetta/NN-<topic>.md` in the usual shape: verdict; what was examined;
  findings with address, short excerpt and confidence; not found; what it means for the roadmap; next steps;
  reproduce. Add new scripts to `rosetta/tools/` with a README row. Run the quote checker on the new document.
- [ ] 12. Add each high-confidence finding to the address map, in the section for its topic or in a new one. Also settle
  the test kit's own addresses that are still unexplained: `0x510DB0` and `0x510DAC` (menu words not yet tied to a game
  structure), and `0x520E94` and `0x58A944`, which the [rosetta README](../rosetta/README.md) lists as not identified
  while [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) section 2 calls them the in-match flag and the tick total (pilot 08 F9).
  Make the two documents agree.

### Phase D: a disassembler project (optional)

- [ ] 13. If a disassembler is available, load the x97n and stock exes into a scratch project (image base `0x400000`).
  Set the Watcom convention. Write `rosetta/tools/map_export.py`, which reads the address map tables in
  [rosetta/README.md](../rosetta/README.md) and writes labels (address, name, pilot) in a format the tool imports
  (a symbol script for Ghidra, a flags file for rizin). The README stays the single source; the export is generated.
- [ ] 14. Export a function list (start, end, direct callers) of each exe to a scratch file and use it to answer "which
  function holds this address" quickly. Commit only facts drawn from it, never the project or the listings.

### Phase E: verified in game

- [ ] 15. Collect the cheap read-only checks from the pilots' next steps into one probe script that dot-sources the kit's
  `lib.ps1` (its `D`, `B8` and `RB` reads), sends no keys and writes no memory. Group the reads by screen (menu, a
  Challenge Match on Los Angeles, Holland) so the owner runs few sessions.
- [ ] 16. After the owner's run, mark the confirmed rows "verified in game" with the date and the exe, and record any
  surprise in the pilot document.

### Phase F: hand back

- [ ] 17. Update the pilot table and the address map in [rosetta/README.md](../rosetta/README.md), and the PC column of
  [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) where a "—" became a finding.
- [ ] 18. Run the public-safety check: no exe, no game files, no memory dumps, no project files, no personal details or
  local paths; disassembly only as short excerpts.
- [ ] 19. Set `Status:` (for an open-ended handoff, `paused: <next target>` is fine), write the progress log, and update
  the status in the research [README](../README.md#handoffs).

## Deliverables

- [rosetta/README.md](../rosetta/README.md): the address map with a stock-exe result for every row, "verified in game"
  marks, new rows, and new pilots in the pilot table.
- `rosetta/NN-stock-exe-recheck.md`: the stock exe's identity, the patch census, the stock values read, and the rows that
  differ.
- `rosetta/NN-<topic>.md`: one pilot document per new target.
- `rosetta/tools/`: the patch-census script, any new search scripts, and optionally `map_export.py`, each with a row in
  [rosetta/tools/README.md](../rosetta/tools/README.md).
- Optionally, a read-only probe script for the kit, next to the pilot it serves.

## Acceptance criteria

- Every address-map row has a stock-exe result (same, different with how, or not checkable), and the stock exe's
  identity is recorded by hashes, timestamp and sections.
- The patch census accounts for the 1,045 rewritten operands and lists every hook site.
- Each new target has a pilot document with evidence, a re-derivation by an independent pass, and passes the quote
  checker.
- The map marks the exe for every entry, and "verified in game" only after a kit run.
- No exe, game file, memory dump, disassembler project or bulk listing is committed.

## Pitfalls

- **The x97n exe is patched.** A stock-looking layout is not proof. Hooks moved original instructions into the mod's
  code (for example the level switch's `dec al; cmp al, 0xb`, displaced to `0xE1A72C` by the hook at `0x457A23`,
  [rosetta/04](../rosetta/04-levels-and-routes.md) F2), and 1,045 operands point into the mod's sections.
- **The `.bss` alias.** `pefile` maps a `.bss` address onto file offsets because the section has no file data; values
  read there are the file's own bytes under a shifted address. Use relocated operands instead
  ([rosetta/06](../rosetta/06-car-slots-and-car-files.md), "Not found / open").
- **Hook displacements look like addresses.** A plain relocation scan reports the mod's `call`/`jmp` displacements as
  references. Use `cars_cleanrefs.py`.
- **Watcom code shapes.** A 16-bit field at F is often loaded as a dword from F-2, then `sar 0x10`. A `switch` becomes a
  compare tree or a jump table, and jump tables break a linear disassembly (use `skipdata`, or `cars_swscan.py`). The
  compiler reuses a register that holds a known constant (pilot 01: Mr. Grimm's pass is written from `BX`).
- **Dead copies.** The exe holds unreferenced copies of live code (`0x425818`, `0x459F3C`, `0x43F5D8` and more). Check
  the callers of every match. Calls through pointers cannot be ruled out statically.
- **Units and layouts.** PC timers count 60 Hz ticks (three per PS1 frame) while some counters count frames; record
  sizes differ (`0x898`/`0x880` against `0x814`/`0x854`); fields near a block's end can shift by 4 (acceleration,
  health).
- **The map follows builds.** Each new mod build can move the mod's own code, data and hooks. Note which exe each fact
  holds for, and recheck the mod-related rows against the newest build before a patch relies on them.
- **Read-only in game.** Never write game memory from a script beyond the documented DEBUG bytes.

## Progress log
