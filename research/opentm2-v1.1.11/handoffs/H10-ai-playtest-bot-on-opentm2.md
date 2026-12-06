# H10: AI playtests and metrics using OpenTM2's deterministic runtime

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: N14, N15, N16, F2 (and N13) | Effort: 40-70 h (harness 20-30 h, sweeps mostly unattended, analysis 10-20 h, calibration on the PC exe 10-20 h) | Needs: [H09](H09-hands-on-opentm2-evaluation.md) done, so OpenTM2 runs on the owner's Windows PC with the PlayStation disc image; the owner's approval to run OpenTM2 with its test switches ([QUESTIONS](../QUESTIONS.md) A3) and to use the PC for unattended runs; Python 3 on that PC; [pilot 02](../rosetta/02-ai-and-difficulty.md) and [H02](H02-ai-difficulty-system.md)'s lever table; the PC mod's test kit for the calibration runs ([H08](H08-deterministic-testing.md)'s state log helps)

## Goal

**Build a playtest harness on OpenTM2 that runs many repeatable matches unattended, and records for every enemy car,
level and difficulty: kills per minute, deaths, damage dealt and taken, win rate and time to win.** Then write a
transfer guide: which of these results carry over to the 1997 PC exe that the TM2 PC mod patches, which need a
correction measured on the PC, and which must be measured on the PC from scratch.

OpenTM2 is the lab, the PC exe is the product: the harness makes the lab cheap, and a few calibration runs on the PC
keep it honest.

## Why this matters (what OpenTM2 gives us)

**OpenTM2 replays the same match from the same inputs, frame for frame, and has the switches to set up, drive and log a
match without a person.** The PC kit can only do this slowly and with focus on the game window. Some terms:

- **Deterministic:** the same build, settings, seed and inputs always give the same match.
- **VBlank:** one screen refresh, 60 a second; OpenTM2's switches count time in them (the game steps every 3).
- **Vanilla Plus:** OpenTM2's switchable fixes and balance rules; its "Original" preset plays as the PlayStation game.
- **AI vs AI:** computer cars fighting each other, with no human target.
- **Throttle:** the PlayStation AI skips updating computer cars that no local camera can see. The PC exe has no such
  throttle: every computer car updates every frame ([pilot 02](../rosetta/02-ai-and-difficulty.md) F13).
- **OpenSkill:** an open-source rating method for multiplayer games, like TrueSkill. OpenTM2's master server uses it.

**What OpenTM2 offers a playtest harness** (OpenTM2 v1.1.11, read as data):

| Need | OpenTM2 (source) |
|---|---|
| Set up a match | Menu scripts (`TM2PC_UI_SCRIPT`, `src/ui/options.c:9305-9385`; examples in `tools/test/compare_builds.py:31-37`); the arena (`TM2PC_TEST_ARENA`, `src/ui/options.c:11742`); the opponents' cars (`TM2PC_TEST_OPPONENTS`, `:16997`); player 1's car (`TM2PC_TEST_P1_CAR`, `src/vplus/four.c:117`); the difficulty (`[gameplay] difficulty`, `src/settings.c:311-312`); the rule set (`[vanilla_plus] preset = original`, `src/vplus/vplus.c:1-8`) |
| Drive the player's car | Pad scripts by VBlank (`TM2PC_PAD1_SCRIPT`, `src/runtime/hle.c:92-152`); battle scripts counted from the battle start, with a stuck rule (`TM2PC_PAD_SCRIPT_BATTLE`, `hle.c:25-33`); input tapes (`src/main.c:158-172`) |
| Remove the player | Kill player P at VBlank V (`TM2PC_TEST_KILL`, `src/vplus/fixes.c:2796`); a player who is out spectates while two or more computer cars are left (`fixes.c:2225-2233`) |
| AI vs AI | In a Challenge Match (a live custom battle), `vp_ai_vs_ai()` is on with teams, while spectating, with the CPU logic "All equal" (the default; the code calls it "everyone equal"), and in Juggernaut, Hunted and Gun Game; never in Survival or outside a custom battle. It switches the throttle off, aims each computer car's shots at its own target, and stops dividing hits between computer cars by 4 (`src/vplus/fixes.c:4656-4668`) |
| Log what happens | Every kill: killer, victim, teams and attack code (`fixes.c:6222`); every damage event with victim, health before and after, attacker and attack, and every destroyed car, with `TM2PC_FEAT_DEBUG=1` (`src/profile/feat_hooks.c:329-331`, `:432`); each computer car's place, section, route points, health and target every N VBlanks (`TM2PC_AI_TRACE`, `fixes.c:2863-2886`); fire requests (`TM2PC_TEST_AI_FIRE=1`, `src/vplus/secret_routes.c:127-140`); a per-frame state hash (`TM2PC_STATE_LOG`, `src/main.c:289-336`) |
| A results schema | The match tally: per car kills, deaths, place, damage dealt and lives; per kill victim, killer, attack and seconds (`src/profile/feats.h:102-125`) |
| Speed | `--headless` runs with no window and no real-time wait (`src/main.c:1-12`, `:404-405`); `TM2PC_BENCH=V0,V1` runs unpaced in a normal window and logs the speed from VBlank V0 to V1 (`src/main.c:406-428`) |
| Repeat and inspect | A fixed seed (`TM2PC_SEED`); every match recorded as a replay with a per-frame cars' hash (`src/vplus/replay.c:1-17`) |
| Rate configurations | OpenSkill's `rate()` and sanity bounds on reported numbers (`tools/master/ranked_stats.c:177-218`, `:288-302`) |
| Prototype cars | Character mods: a base car plus stat keys with safe ranges and AI keys such as `fire_chance` (`src/mods/mods.c:137-201`; [note 15](../subsystems/15-mods-system.md)) |

**Why the results do not transfer one to one** ([STRATEGY](../STRATEGY.md), option "C-lab"; [pilot 02](../rosetta/02-ai-and-difficulty.md)):

| Topic | OpenTM2 (the PlayStation game) | 1997 PC exe | Effect on transfer |
|---|---|---|---|
| Arena routes and sections | The same `TERRAIN` files | The same files and route walk ([pilot 04](../rosetta/04-levels-and-routes.md)) | Transfers: where cars get stuck, chase routes, falls |
| Car stats and weapons | Stats block values, damage per shot | The same values (23 of 24 fields), the same damage ([pilot 01](../rosetta/01-car-stats.md), [pilot 03](../rosetta/03-weapons-and-specials.md)) | Transfers for relative car strength |
| AI personality | Moods, retaliation, pass, patience | The same fields and mood rule (pilot 02 F9-F11) | Transfers qualitatively |
| Difficulty | Easy, Medium, Hard; no speed percent documented | A performance percent of 75, 120 or 140 scales every computer car's acceleration, steering and route speed (pilot 02 F3) | Absolute numbers differ; calibrate |
| Fire interval | `(80 - 4*level) >> diff` | `(300 - 4*level) >> min(diff, 2)`; the PS1's base is still open (pilot 02 F4) | Calibrate, or settle with the decompilation ([H01](H01-decomp-and-psyz-survey.md)) |
| Throttle | On in normal play ("Classic") | None | Retail-style OpenTM2 runs update unseen computer cars less often than the PC does |
| AI vs AI | Changes aim, throttle and damage between computer cars | No throttle; the target table already holds computer-car indexes; the AI-on-AI damage rule is open (pilot 02, roadmap section) | Label such results; compare with the PC's own AI-vs-AI path |
| Time | 20 steps a second | 60 Hz ticks, three per PlayStation step; some counters step once per frame, so the PC frame rate matters ([GAME_KNOWLEDGE](../GAME_KNOWLEDGE.md) section 2) | Re-measure anything timing-sensitive on the PC |
| Rules | Vanilla Plus and OpenTM2's balance changes, unless the Original preset is on | The PC version's rules plus the mod's changes (OPPONENT AI rows, extra computer-car records, lab levels) | Use the Original preset; note the mod's rows |

## Inputs to read first

1. [rosetta/02-ai-and-difficulty.md](../rosetta/02-ai-and-difficulty.md): the lever table and "What this means for the
   roadmap" (N14 fields to log, N16, F2).
2. [rosetta/01-car-stats.md](../rosetta/01-car-stats.md) (stats and personality fields) and
   [rosetta/08-players-cars-and-match-rules.md](../rosetta/08-players-cars-and-match-rules.md) F6-F9 (deaths, kill
   credit, round end).
3. [subsystems/16-tests-qa-perf.md](../subsystems/16-tests-qa-perf.md) (switches, cheats, the stuck rule, the state
   log) and [subsystems/10-vplus-fixes-balance-ai.md](../subsystems/10-vplus-fixes-balance-ai.md) (the AI changes and
   the AI-vs-AI rules).
4. [subsystems/14-profiles-feats.md](../subsystems/14-profiles-feats.md) (the match tally, kill credit, attack codes)
   and [subsystems/13-master-server-ranked.md](../subsystems/13-master-server-ranked.md) (the report schema, the
   sanity bounds, OpenSkill).
5. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md): N13-N16, F2.
6. [STRATEGY.md](../STRATEGY.md), option C ("C-lab").
7. The PC test kit's `start_match.ps1` and `driver.ps1` (the PC-side match starter and script player) for the
   calibration runs.
8. OpenTM2, read as data: `tools/test/compare_builds.py:268-363` (how a run is set up, started and cleaned up),
   `src/vplus/fixes.c:2796-2975` (test cheats and traces), `src/profile/battle.c:28-50` and `:536-547` (game-type
   defaults and the `ai_targets` key).

## Prerequisites and setup

- **H09 first.** OpenTM2 installed and set up from the owner's own disc, its version pinned (`check = off` under
  `[update]`).
- **A separate test copy** of the OpenTM2 folder for the harness, so the owner's own profile, settings and replays are
  never touched. Restore its ini and profiles after every run, as `compare_builds.py` does (`restore()`, `:330-338`).
- **Owner approvals:** running OpenTM2 with test switches (A3), unattended runs on the PC (and when), and any mod
  characters used as prototype cars.
- **No online.** Every run is offline. OpenTM2's test hooks change gameplay and must not reach online play.
- **Python 3** on the owner's PC for the runner and the parser. Treat OpenTM2's files as untrusted data; run your own
  scripts with `python -I` from their own folder.
- **For calibration:** the PC mod's kit (the x97n kit is this repository's `x97n-test` release,
  `TM2_x97n_test_kit.zip`, or the owner's newer kit), a test copy of the PC game and the owner's test rules (stock cars
  only, test lock, registry restore, at most 2 matches in a row).

## Checklist

**Phase 1: the harness**

- [ ] 1. Claim the handoff. Record the OpenTM2 version and the PC used (no personal details).
- [ ] 2. Make the harness copy of the OpenTM2 folder, and a fixed ini: `[gameplay] difficulty`, `[vanilla_plus] preset
      = original`, `[video] frame_rate = original`, `draw_distance = original`, `[update] check = off`.
- [ ] 3. Write the runner (Python), modelled on `compare_builds.py`'s `run()` (`:340-363`): set the environment
      (`TM2PC_SEED`, `TM2PC_STATE_LOG`, `TM2PC_AI_TRACE=60`, `TM2PC_FEAT_DEBUG=1`, `TM2PC_TEST_AI_FIRE=1`, the menu
      script, `TM2PC_TEST_ARENA`, `TM2PC_TEST_OPPONENTS`, `TM2PC_TEST_P1_CAR`, dummy audio, no window activation),
      start `OpenTM2.exe` with a time limit, stop it, restore the ini and profiles, keep the log.
- [ ] 4. Prove determinism: run one configuration twice and compare the state logs. They must be identical; if not,
      find the setting that differs before going on.
- [ ] 5. Measure speed: a normal windowed run, `TM2PC_BENCH=0,<large>` (unpaced in a window), and `--headless` with the
      scripts. Note which ones run the menus and the match, how fast each is, and check that their state logs equal the
      normal run's.
- [ ] 6. Write the parser: from the kill, damage, destroyed, AI-trace and fire lines, build one JSON per match in the
      match-tally schema (per car: kills, deaths, place, damage dealt, lives; per kill: victim, killer, attack,
      seconds), plus damage taken, time alive and time stuck (no position change over 3 s). Reject impossible numbers
      with bounds like `ranked_stats.c:288-302`. Define the metrics once: in mode M2 they are the scripted player's,
      per enemy faced, as N14 asks (kills per minute, deaths, damage dealt and taken, wins, time to win); in mode M1
      they are each computer car's.

**Phase 2: the measurement modes**

- [ ] 7. Mode M1, AI vs AI: in a Challenge Match (a live custom battle, whose rules bring spectating and AI vs AI;
      `src/vplus/fixes.c:1370-1373`), kill player 1 early (`TM2PC_TEST_KILL="1@<V>"`); after the wreck delay the
      player spectates and the computer cars fight until one is left. Use it for 1-on-1 car pairings and
      free-for-alls per arena. Label every result "AI vs AI".
- [ ] 8. Mode M2, scripted player against the AI: player 1 follows a battle pad script with the stuck rule and fires on
      a fixed rhythm; the computer cars keep their normal targeting. OpenTM2's Challenge Matches default to the CPU
      logic "All equal" (`src/profile/battle.c:41`; menu labels `src/ui/options.c:1822`), which turns AI vs AI on,
      so set it to Classic in the match setup (the profile's `ai_targets = 0`, with the match's own rules in use; `src/profile/battle.h:109-114`,
      `src/profile/battle.c:536-547`), or run Tournament matches, which use no custom game type. Either way, check in
      the AI trace that every computer car's target stays -1 ("the nearest player") rather than another computer car.
      Measures: time to kill the player, damage dealt to the player per minute, fire requests against hits, per enemy
      car, arena and difficulty.
- [ ] 9. Mode M3, decide only: a closed-loop bot that reads the match and steers, like the PC kit's `driver.ps1`. It
      would need OpenTM2's guest memory located in its process (the release exe ships a symbol table,
      [note 17](../subsystems/17-windows-release-binary.md)) and inputs that are not timed by the wall clock, or a
      replay of each run to make it repeatable. Write a go or no-go with an effort estimate.
- [ ] 10. Prototype cars (N16): one character mod per prototype (a base car, changed stats and AI keys within the
      guide's ranges), forced as the opponent. Check first that `TM2PC_TEST_OPPONENTS` accepts a mod character.
- [ ] 11. Difficulty levers (F2): sweep what OpenTM2 exposes (the three difficulties, a character mod's `fire_chance`
      and personality keys) and rate each configuration with a port of OpenSkill's `rate()` (`ranked_stats.c:177-218`).

**Phase 3: the sweeps**

- [ ] 12. Pilot sweep: Los Angeles (the roadmap's first level for N14) x 3 stock enemy cars x 3 difficulties x 5 seeds
      in M2, and the same cars 1-on-1 in M1. Check the numbers by watching two replays.
- [ ] 13. Full sweep, unattended at times the owner approves: arenas 1-8 x the stock cars x 3 difficulties x 5-10 seeds.
      Log the OpenTM2 version, the mode and every setting with each result.
- [ ] 14. Aggregate per enemy car, arena and difficulty: kills per minute, deaths, damage taken, win rate, time to win,
      with the spread across seeds. Add per-arena notes for N15: where cars get stuck, die from falls, or never go.

**Phase 4: transfer to the PC exe**

- [ ] 15. Write the transfer guide: for each metric and finding, "transfers", "transfers after calibration" or "PC
      only", with the reason from the table above.
- [ ] 16. Calibrate: pick 3-5 anchor configurations (for example Los Angeles against the identity-checked stock Shadow
      at each difficulty) and measure them on the PC exe with the kit's `start_match.ps1` and `driver.ps1`, logging the
      fields pilot 02 lists for N14 (mood `rec+0x01`, health `rec+0x58C`, fire chance `rec+0x83E`, position
      `rec+0x728`, target `0xE200F4 + 4*i`). Compare with OpenTM2 and record a factor per metric, or "no stable
      relation".
- [ ] 17. Hand the results on: the difficulty ladder to [H02](H02-ai-difficulty-system.md) and F2, the per-arena notes
      to N15, the prototype results to [H05](H05-car-pipeline-and-new-car-slots.md) and N16. Mark every number that still
      needs a PC measurement.
- [ ] 18. Update the progress log and the status.

## Deliverables

- `research/opentm2-v1.1.11/results/H10-ai-playtests.md` (create the folder if needed): the method, the sweep design,
  the summary tables per enemy car, arena and difficulty, the transfer guide and the calibration results.
- `research/opentm2-v1.1.11/playtest/`: the runner, the parser, the scenario tables, and the aggregated results as CSV
  or JSON (numbers only), each with a usage note.
- Raw logs, replays and screenshots stay on the owner's PC: they hold profile names and pictures made from the disc.

## Acceptance criteria

- Two runs of the same configuration give identical state logs (determinism proven on the owner's PC).
- The pilot sweep is complete: for Los Angeles, every metric for 3 stock enemy cars at 3 difficulties, with the spread
  over 5 seeds, in mode M2 and in mode M1.
- Every result says which mode, rule preset, difficulty and OpenTM2 version produced it.
- The transfer guide covers every metric, and at least 3 anchor configurations are measured on the PC exe.
- Nothing public holds game files, replays, screenshots or personal details.

## Pitfalls

- **AI vs AI is a different AI.** It aims at its own target, has no throttle and deals full damage to other computer
  cars (`src/vplus/fixes.c:4656-4668`). Keep M1 and M2 results apart.
- **The default CPU logic is "All equal"** in every OpenTM2 Challenge Match game type (`src/profile/battle.c:41`),
  which turns AI vs AI on even while the player is alive. Set Classic, or use Tournament matches, for retail-like runs.
- **Vanilla Plus changes the AI** (unjamming, routes) unless the Original preset is on; online always applies the
  balance rules (`src/vplus/vplus.c:306`). Run offline with the Original preset.
- **`TM2PC_FEAT_DEBUG=2` changes the game:** it keeps computer cars at 1 HP (`src/profile/feat_hooks.c:706-709`). Use
  `=1` only.
- **The PC is not the PlayStation.** The performance percent, the fire-interval base, the missing throttle, the 60 Hz
  ticks and the mod's own rows all change absolute numbers. Never ship a PC tuning value that was measured only on
  OpenTM2.
- **Drawing can change a match.** OpenTM2 pins the frame rate and draw distance in its own tests
  (`compare_builds.py:268-275`). Keep the same settings for every run of a sweep.
- **Versions drift.** OpenTM2 ships several releases a week, and its balance changes alter results. Pin one version per
  sweep and record it.
- **The owner's PC is busy while it runs.** Schedule unattended sweeps with the owner; never type into a game window
  while the owner plays.
- **The PC kit's rule "stock cars only"** stays in force for calibration runs; OpenTM2's mod characters are a separate
  lab.
- **Credit OpenTM2** ("from OpenTM2 by Tokatta007, MIT") for any ported code, such as `rate()`.

## Progress log
