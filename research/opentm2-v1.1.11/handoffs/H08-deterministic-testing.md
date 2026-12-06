# H08: Faster deterministic testing for the build chains

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: F8 (keep the test rules), and the cost of every build-chain item (about 2-2.5 h per build that passes first time, 1.8 fix rounds on average); helps N4, N12, N13, N14, D11 | Effort: 50-90 h (spec 8-12 h, kit-only changes 10-15 h, 3-5 test-mode builds through the chain, harness 10-15 h, measurement over 3-5 normal builds) | Needs: the owner's scripted test kit (the x97n kit's `lib.ps1` and scripts, or newer); the owner's Windows PC with a test copy of the game; [H03](H03-ps1-pc-rosetta-stone.md)'s address rows (records, random numbers, ticks); Session A for the exe test mode; the owner's approval of the test mode's switch and DEBUG bytes

## Goal

**Make the build chains' game tests repeatable, unattended and faster, by building OpenTM2's kind of test harness for
the 1997 PC exe.** Concretely:

1. A **test mode in the exe**, off by default: a fixed random seed, a fixed time step, recorded input applied inside
   the game, and a per-frame state hash written to a log.
2. A **harness** for the PowerShell kit, modelled on OpenTM2's `compare_builds.py`: a scenario table, recorded
   baselines, a check that names the first differing frame, golden screenshots, and guards against false passes.
3. A **migration plan** from today's key-driven kit, with the time saved measured, not guessed.

## Why this matters (what OpenTM2 gives us)

**OpenTM2's tests rest on one property: the same inputs give the same game, frame for frame.** It then records a hash
of the game state at every frame, so a failing run names the first frame and the data that differ. Terms used below:

- **VBlank:** one screen refresh, 60 a second. The PlayStation game counts time in them and steps once every 3.
- **Deterministic:** the same build, settings and inputs always produce the same game states.
- **Fixed time step:** every game frame advances the game clock by the same amount, whatever the PC's speed.
- **State hash:** a checksum (here FNV-1a, a simple fast hash) of chosen game memory, logged every frame.
- **Baseline:** the recorded log and screenshot hashes of a known-good build, to check later builds against.
- **Negative control:** a deliberate one-value change that must make the check fail, proving the check works.

**What OpenTM2 does** ([note 16](../subsystems/16-tests-qa-perf.md), [note 03](../subsystems/03-hybrid-decomp.md)):

| Part | OpenTM2 v1.1.11 (source) |
|---|---|
| Deterministic base | Emulated time moves one VBlank at a time inside the game's own VSync; the game steps every 3 VBlanks (`docs/RUNTIME.md:78`). Headless runs skip the real-time wait: 1,200 frames in 0.8 s (`docs/RUNTIME.md:74`; `src/main.c:1-12`, `:404-405`) |
| Inputs without a human | Input tapes, one pad word per frame (`src/main.c:158-172`); pad scripts by VBlank, `"V:cross+up,V2:-"` (`src/runtime/hle.c:92-152`); menu scripts (`src/ui/options.c:9305-9385`); a "stuck" rule for scripted cars: under 120 units in 45 VBlanks, back out turning for 90, drive on turning for 40, other side after 4 tries (`src/runtime/hle.c:25-33`) |
| State log | Per frame `frame VBlank hash`: FNV-1a over the human and computer-car records and the five 15 x 15 car-pair tables, with camera and view bytes masked (`src/main.c:289-336`; `src/vplus/cars.h:28-37`) |
| Scenarios and baselines | 114 scenarios (`tools/test/compare_builds.py:62-265`), 29 in the baseline set (`:393-396`); `--record` and `--check` (`:399-421`); a run with under half the baseline's frames fails, because a boot crash once passed with 0 frames (`:416`); screenshots kept as `sha256[:16]` (`:399-406`); parallel runs in copied folders (`:428-499`) |
| Fixed settings | Every run pins the frame rate, the draw distance and the split-screen shape, because drawing changes the simulation (`compare_builds.py:268-275`); a fixed seed for the port's own random picks (`:347`) |
| Test cheats | Kill car N at VBlank V, freeze, hurt, win every N VBlanks, warp (`src/vplus/fixes.c:2796-2975`) |
| Other guards | A per-function A/B check with a deliberate-break switch as negative control (`src/runtime/abcheck.c:85-87`); version, settings and disc lines at the top of every log; a freeze watchdog after 10 s (`src/main.c:623-644`) |

Its lessons are as useful as its code: pin anything that changes what is drawn; hash only game state; guard against
runs that test nothing (its `feed` scenario set a switch that never fired); screenshot hashes depend on the GPU and
driver, while state hashes do not.

**What the TM2 PC mod's kit does today** (the x97n kit's scripts):

- It drives the real game from outside: keys through `SendInput` with 250 ms holds (`Keys` in `lib.ps1`), menus walked
  by reading the menu bytes `0x510DC4` (open), `0x510DAC` (page) and `0x510DB0` (cursor), screenshots by copying the
  window from the screen (`Shot`), a script player that steers at the nearest computer car (`driver.ps1`), and a match
  starter that allows only identity-checked stock cars (`start_match.ps1`).
- It is careful: read-only memory except documented DEBUG bytes, a test lock, the game's registry keys exported and
  restored with an MD5 check, the exe's MD5 checked before every launch.
- Its own comments record the flaky spots: a first key sometimes missed after launch (about 2 runs in 15), a key lost
  during a menu walk, a desktop notification over the window that stopped a part, and a dark screen that froze the
  picture while the game ran on (the `LiveCheck` step was added for it). Keys only work while the game window is in
  front.

**What the PC exe offers a test mode** (x97n test-kit exe, static, not yet checked in game):

| Need | PC exe facts |
|---|---|
| Fixed seed | `rand()` `0x4899C2` and `srand()` `0x4899E6` are the C library generator; `srand` is called with the clock (`0x493038`) at `0x457574`, `0x457780` and `0x457C99`; the seed lives at `[0xC85BC0] + 0xC` ([pilot 05](../rosetta/05-radar-views-hud.md) F1) |
| Fixed time step | The tick getter `0x4931D4` returns `[0x4E8300]`; the frame function sets it to 60 / fps (at least 1); the mod's frame-rate code writes `[0x4E8300]` and `[0x4E8304]` itself (for example at `0x12C7D55`-`0x12C7D5F`); the mod's tick hook `0xE13200` returns 0 ticks while `[0x510DC4]` is set; the match clock is `0x58A944` ([pilot 03](../rosetta/03-weapons-and-specials.md) F1, [pilot 08](../rosetta/08-players-cars-and-match-rules.md) F9) |
| State to hash | 8 player records of `0x898` bytes from `0x5030A8`; computer-car records of `0x880` bytes from `0xE2110C` (count `0x50C2B0`); the five car-pair tables `0x50C2C8`-`0x50E0AB`, the same set OpenTM2 hashes ([pilot 08](../rosetta/08-players-cars-and-match-rules.md) F1, F2, F4) |
| Inputs | The input-read function is not located yet. The game imports `DirectInputCreateA`; the per-car key bytes sit at player record `+0xD3` (next view), `+0xD4` (direct view), `+0xD6` (radar), `+0xD7` (weapon list) ([pilot 05](../rosetta/05-radar-views-hud.md) F9, F12) |
| Cheats | Car damage `0x4210E4` (victim, amount, direction, type, attacker); `carDestroyed` `0x45A39C`; health at player `+0x1D8` and computer car `+0x58C`; the won flag `0x502F94` ([pilot 03](../rosetta/03-weapons-and-specials.md) F16, [pilot 08](../rosetta/08-players-cars-and-match-rules.md) F6, F8) |
| Hazards | The scene walk culls by camera depth and steps random animations in visibility order (pilot 05 F17); the radar draws random numbers by car heights (F2, F3); some timers count frames, not ticks, so the frame rate changes them ([GAME_KNOWLEDGE](../GAME_KNOWLEDGE.md) section 2) |

## Inputs to read first

1. [subsystems/16-tests-qa-perf.md](../subsystems/16-tests-qa-perf.md): the whole note, including its task checklist.
2. [rosetta/05-radar-views-hud.md](../rosetta/05-radar-views-hud.md) F1 (random numbers), F17 (random numbers and
   drawing).
3. [rosetta/08-players-cars-and-match-rules.md](../rosetta/08-players-cars-and-match-rules.md) F1, F2, F4, F6-F9.
4. [rosetta/03-weapons-and-specials.md](../rosetta/03-weapons-and-specials.md) F1 (60 Hz ticks) and F16 (damage).
5. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) sections 2 and 3 (timing, random numbers and determinism).
6. [FEATURE_GAPS.md](../FEATURE_GAPS.md) section 1.8 and rank 4; [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md) F8, N14,
   B6 (the frame-pacing regression checks).
7. The test kit's own scripts: `lib.ps1` (helpers), `s0.ps1` and `finish.ps1` (launch, registry restore, lock),
   `start_match.ps1`, `driver.ps1`, `pace.ps1`, `death_probe.ps1`, `run_all.ps1`.
8. OpenTM2, read as data: `tools/test/compare_builds.py` (the whole file, 554 lines), `src/main.c:271-387`,
   `src/runtime/hle.c:22-152`.

## Prerequisites and setup

- **Desk work** runs anywhere with a copy of the newest mod exe, Python 3, `pefile`, `capstone` and the scripts in
  [`rosetta/tools/`](../rosetta/tools/README.md). Re-find the mod's own addresses in a newer build first. The x97n exe
  and the kit's scripts (its `scripts` folder) are in this repository's `x97n-test` release,
  `TM2_x97n_test_kit.zip`; [H03](H03-ps1-pc-rosetta-stone.md) has the download steps.
- **Game runs** happen only on the owner's Windows PC, on a test copy, inside the kit's lock and registry-restore
  wrapper, never while the owner plays.
- **The test mode is an exe change.** Session A builds it through the normal chain (spec, build twice, two reviews,
  game test). It must be off by default and refuse to run in a network game.
- **Owner approvals:** the test-mode switch and its documented DEBUG bytes or INI keys; any change to the test rules.
- **Keep the owner's rules:** test copies only, stock cars only (identity-checked), the test lock, registry restore,
  build twice, at most 2 matches in a row.

## Checklist

**Phase 1: locate the hooks (static)**

- [ ] 1. Claim the handoff. Record the exe, its MD5 and the kit version you start from.
- [ ] 2. Find the input read: the DirectInput device calls (`GetDeviceState` and friends, through the interface's
      vtable) and the code that turns them into the per-car key bytes (`+0xD3`, `+0xD4`, `+0xD6`, `+0xD7` and the
      driving keys). Record the function and the buffer a tape would fill each frame.
- [ ] 3. Confirm the seeding: the three `srand` sites, the seed's address (`[0xC85BC0] + 0xC`, through the function
      pointer `0x4E89C4` -> `0x4BC7DA`), and any other `srand` caller.
- [ ] 4. Map the time step: who writes `[0x4E8300]` (stock frame function and the mod), how the mod's 60/120/240 pacing
      decides when the world updates, and where the pacing wait is (the mod's frame-pacing counters near `0x12A57A0`).
- [ ] 5. Build the hash's mask list: in the player record, the camera fields (`+0xC`, `+0x14`), the view bytes
      (`+0x106`, `+0x107`) and any other per-PC or per-run word (pointers to DirectDraw objects, timers in
      microseconds). Start from OpenTM2's mask (`src/vplus/cars.h:28-37`) and the PC record layout.
- [ ] 6. Find a file writer the test mode can reuse (the mod already logs its MCI calls,
      [pilot 09](../rosetta/09-audio-and-music.md) F18), and the place in the mod's present code where the back buffer
      can be read for an exe-side screenshot.

**Phase 2: specify**

- [ ] 7. Write the test-mode spec: one switch read once at start (a `TESTMODE.INI` beside the exe, or a documented DEBUG
      byte); keys for the seed, the fixed ticks per frame, the tape file, the log file, screenshot frames, cheats
      (kill car N at frame F, win every N frames, set health) and an unpaced "fast" mode; a log header with the build's
      MD5 and every setting that changes the game; a hard refusal while the network flag `0x50F9C0` is 1.
- [ ] 8. Get the owner's approval of the spec.

**Phase 3: improve the kit before any exe change**

- [ ] 9. Pin the settings that change what is drawn or how time steps, and log them at the start of every run: the
      camera view, the graphics detail option (far plane 300, 500 or 65536), the WINDOW mode and render size, GAME
      SPEED, COLORS reset to ORIGINAL.
- [ ] 10. Port OpenTM2's stuck rule into `driver.ps1` (the 45/120/90/40/4 numbers above, with VBlanks converted to the
      PC's 60 Hz ticks).
- [ ] 11. Add the four guards to the kit and to the test rules (F8): a negative control in every comparison, fixed save
      and config files restored before each run, switches read once, and "too few frames" counted as a failure.
- [ ] 12. Give every part a machine-readable result (one JSON line: part, PASS or FAIL, first difference, counters) that
      the build chain can read without a person.

**Phase 4: the exe test mode, version 1 (a test build by Session A)**

- [ ] 13. Fixed seed, fixed ticks and the state log (`frame ticks hash`, FNV-1a over the records and car-pair tables,
      masked). Accept: two runs with the same keys give identical logs up to the first key-timing difference.
- [ ] 14. The input tape in battle, frame-indexed (for example `F:UP+FIRE,F2:-`), counted from the battle's first frame.
      Accept: five runs of the same scenario give identical logs from the battle start to the end.
- [ ] 15. The cheats from item 7. Accept: a scheduled kill lands on its frame in every run.
- [ ] 16. A negative-control switch that changes one record word at frame F. Accept: the check fails at frame F, and
      only there.

**Phase 5: the harness**

- [ ] 17. Port `compare_builds.py`'s shape to the kit (PowerShell, or Python on the owner's PC): a scenario table (name,
      time limit, settings, tape, screenshot frames), `record` and `check`, a prefix compare, the "under half the
      frames" failure, the first differing frame, `sha256[:16]` screenshot hashes.
- [ ] 18. Write the first 8-12 scenarios: menu to battle on Los Angeles against the identity-checked stock Shadow;
      pause and resume; a death and the round restart (as `death_probe.ps1`); the round end; the two-player mode; each
      WINDOW mode; GAME SPEED 60, 120 and 240 with the pacing counters; every DEBUG row set to ORIGINAL against the
      unpatched look.
- [ ] 19. Exe-side screenshots at fixed frames (version 2 of the test mode) as golden images. Pin them per machine;
      the state hash stays the primary check.
- [ ] 20. Try the fast mode: no pacing wait, a present every Nth frame. Measure the speed-up and check that its state
      logs equal the paced run's.
- [ ] 21. Two copies of the window build already run on one PC: x96d-x96g passed one-PC two-window online tests
      ([ROADMAP_MAPPING](../ROADMAP_MAPPING.md) D4). The kit drives one process (`Proc` in `lib.ps1` takes the first
      one with the test exe's name), so check what parallel runs need (process selection, the test lock, the shared
      registry keys) and add them if that is safe. The same tools serve the one-PC rehearsal of
      [H07](H07-online-architecture.md).

**Phase 6: migrate and measure**

- [ ] 22. Before switching anything, measure today's cost on 3-5 normal builds: the time of each chain step (spec,
      build, reviews, game test, release), the number of fix rounds, and the reruns caused by flaky keys.
- [ ] 23. Run the new suite next to the old parts for 3 builds. Count what each caught and how often each flaked.
- [ ] 24. Switch the chain's game-test step to the new suite plus one short key-driven smoke pass (menus and the real
      input path still need it). Update the written test rules.
- [ ] 25. Report the measured saving, update the progress log and set the status.

## Deliverables

- `research/opentm2-v1.1.11/results/H08-testmode-spec.md` (create the folder if needed): the test-mode spec for
  Session A, with every hook address and the mask list.
- `research/opentm2-v1.1.11/results/H08-migration-plan.md`: the phases, the measured before-and-after numbers, and
  the updated test rules.
- The kit changes and the harness, shipped in the next test kit with usage notes. Baseline files hold only frame
  numbers, hashes and screenshot hashes, so they may be published; screenshots stay on the owner's PC.
- New static scripts in [`rosetta/tools/`](../rosetta/tools/README.md) (prefix `test_`), listed in its README.

**Expected saving, to be replaced by the measurements of items 22-25.** These are estimates, not results:

| Today | With the test mode | Why |
|---|---|---|
| Reruns after a missed key, a lost focus, a notification or a dark screen | Mostly gone in battle | The tape is read inside the game; no window focus is needed |
| A failure is found by eye, then reproduced by hand | The first differing frame and field are printed | Faster diagnosis should cut fix rounds (1.8 today; a guess: 1.2-1.4) |
| A part runs in real time and needs the game window in front | Unattended; possibly faster than real time | The fast mode's speed-up is unknown until item 20 measures it |
| ORIGINAL rows checked by screenshots and eye | Checked by state hashes and pixel-exact images | Regressions show up as a diff, not as an impression |

A rough guess for planning: 20-60 minutes saved per build on average, most of it from fewer fix rounds and reruns.

## Acceptance criteria

- Five runs of the same scenario on the same build give identical state logs, and identical exe-side screenshots on
  the same machine.
- The negative control fails exactly at its frame; a scenario that changes nothing is detected and removed.
- The suite runs with the game window in the background or the screen off: no `SendInput` is needed in battle.
- The test mode is off by default, refuses network games, and leaves the game's settings and saves untouched.
- Before-and-after numbers exist for at least 3 builds, and the written test rules are updated.

## Pitfalls

- **Drawing changes the game.** The scene walk draws random numbers in the order things are visible
  ([pilot 05](../rosetta/05-radar-views-hud.md) F17). Keep the camera view, the detail option, the WINDOW mode and the
  render size fixed in every scenario, or logs will differ for no real reason.
- **The frame rate changes the game.** Ticks per frame follow the frame rate, and some timers count frames. Run each
  scenario at one fixed GAME SPEED, and test the mod's 60/120/240 pacing in scenarios of its own.
- **Hash only game state.** Leave out cameras, view bytes, pointers to DirectDraw objects, microsecond timers and the
  mod's own diagnostic counters, or every run differs.
- **Screenshot hashes are machine-bound.** They depend on the GPU, the driver, dgVoodoo2 and the render size (OpenTM2's
  own lesson). Keep golden images per machine.
- **Test hooks must never reach online play.** OpenTM2's own audit lists this as item 46, still open
  (`docs/HARDENING.md:3-4`, `:83`), and its kill cheat has no online check. Gate the test mode on the network flag.
- **The x97n addresses move.** The mod's sections are rebuilt each build; re-find the mod's addresses before each spec.
- **Do not weaken the existing rules.** The new suite adds to the kit's safety (test copies, stock cars, registry
  restore, test lock); it does not replace it. Keep one key-driven smoke pass so the real input path stays tested.
- **Credit OpenTM2** ("from OpenTM2 by Tokatta007, MIT") if any of its harness code is ported.

## Progress log
