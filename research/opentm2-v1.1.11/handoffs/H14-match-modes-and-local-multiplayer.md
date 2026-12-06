# H14: New match types and more players in the PC exe

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: feature gaps (match types, local play: FEATURE_GAPS ranks 6, 9, 17, 20); F1 and F3 (online player
counts: leavers and stalls); N12, N14 | Effort: 10-16 h for the static checks, the ranking and the spec; the first
build is a separate build chain | Needs: the players and match rules pilot (rosetta/08); a copy of the x97n exe for
static checks (the public test kit); the owner's Windows PC and scripted test kit for read-only checks in game

## Goal

Decide which of OpenTM2's match types and player counts are worth building into the 1997 PC exe, and make the first
one ready to build. Deliver three things:

1. **A ranked feasibility table** for the PC exe, from the rosetta pilots plus the static and in-game checks below.
2. **A spec for the first mode worth prototyping,** behind an in-game row with an ORIGINAL setting (the owner's rule
   for every change), with its patch sites, the data it needs and a scripted-kit test plan.
3. **A clear list of what is only realistic by playing on OpenTM2.**

## Why this matters (what OpenTM2 gives us)

- **The mod has none of OpenTM2's match types.** OpenTM2 plays six modes inside the game's Challenge Match: Last Car
  Standing, Deathmatch (respawns; first to the kill goal wins), Juggernaut, Gun Game, Hunted and King of the Hill, plus
  teams and Survival (`src/profile/battle.h:10`; `docs/CUSTOM_BATTLE.md:33-39`; `src/profile/battle.c:161-176`). It
  also has 3-4 player split screen and up to 16 cars (`README.md:19-21`; `src/vplus/four.c`).
- **What the original game already has.** Its two-player Deathmatch is settings mode 4: two players and no computer
  cars (OpenTM2, `src/vplus/fixes.c:3366`); a death ends the round, the round restarts, and the code keeps a tally
  ([pilot 08](../rosetta/08-players-cars-and-match-rules.md) F7, F9, F11). The stock PC game has one local player, so
  mode 4 survives only in its code. The mod's two-player mode comes close: its option `0x129C000` set to 1 removes the
  computer cars, and 2 makes the match co-op mode 2 (pilot 08 F16); whether option 1 runs mode 4's rules is not traced.
  **What OpenTM2 adds** is a respawning, most-kills-wins Deathmatch and the other match types.
- **The PC exe keeps OpenTM2's round rules at known places** ([pilot 08](../rosetta/08-players-cars-and-match-rules.md)):
  a player's death queues event 1 after 420 ticks (F7); the last computer car's death queues event 3 (F8); the match
  loop returns the event and a switch on the mode handles it (F9); kills are credited from the victim's stats `+7`
  (F5, F6); start points are a list of 15 with taken flags (F13). The pilot rates offline Deathmatch and Gun Game
  practical, teams medium, Juggernaut and King of the Hill practical for the rules but hard for their markers,
  Survival hard, 16 cars hard but bounded, and 4-player split screen hard.
- **The mod already has building blocks:** a respawn hook (`0x458758 -> 0xE16DC0`, option byte `0x129CA41`; its
  purpose is QUESTIONS [E2](../QUESTIONS.md#e2-what-is-the-respawn-hook-in-the-x97n-exe)), a text kill feed ("FRAGGED",
  "SCOOPED", "is on a KILLING SPREE"; `0xE1EF60`), per-player lives (`0xE20201 + i`) and a second view.
- **The PC already has a respawning network mode.** In Endurance (network mode 7), a death does not end the round: the
  host deals every player a new start point (`0x4327FC`; medium confidence, pilot 08 F7). Network kills and deaths are
  already counted and sent (`0x50E0B4[8]`, `0x50E0D4[8]`; messages 3, 4 and 5; pilot 08 F15). That is a lead for an
  online kill-goal mode.
- **OpenTM2 documents the rules in detail:** respawns at the start point farthest from other cars, kill credit,
  suicides, and the last hitter within 6 seconds (`docs/CUSTOM_BATTLE.md:170-266`; `src/vplus/fixes.c:1868-1878`,
  `:2414-2500`). That saves design time, even though its code does not port.

## Inputs to read first

1. [Pilot 08](../rosetta/08-players-cars-and-match-rules.md), all of it: findings F1-F16, the table of the mod's
   changes in this area, "Not found / open", the feasibility table and the next steps.
2. [FEATURE_GAPS.md](../FEATURE_GAPS.md): sections 1.2 (modes), 1.3 (local multiplayer), 1.11 (respawn matches, split
   screen) and 4 (the priority table).
3. [STRATEGY.md](../STRATEGY.md): "The owner's goals" (new match types, four-player split screen).
4. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md), section 13 (multiplayer).
5. OpenTM2's docs: `docs/CUSTOM_BATTLE.md:1-140` (words, flow, settings, "What the game's code says"), `:170-266` (each
   mode's rules), `:379-404` (Survival's boss), `:504-560` (16 cars); `docs/CUSTOM_TOURNAMENT.md:1-54`.
6. OpenTM2's code: `src/profile/battle.h:9-120` (the game type and the match settings), `src/profile/battle.c:161-176`
   (the 7 built-in game types), `src/vplus/fixes.c:1868-1878` (a lost life without a round restart), `:2414-2470` (the
   round-end event filter), `:2472-2500` (the start point farthest from the others), `:3248-3458` (computer cars with
   lives; `:3444` restarts one with `aiCarStart`), `src/vplus/hill_spots.c:1-97`, `src/vplus/four.c:1-30`,
   `:355-445` (players 3-16, views), `src/vplus/humans.c:1-60` (every player's input; hybrid build only),
   `src/profile/feat_hooks.c:351-454` (the match tally and kill list).
7. Subsystem notes [09](../subsystems/09-ui-modes-local-play.md) (modes, local play), [10](../subsystems/10-vplus-fixes-balance-ai.md)
   (computer-car lives, AI against AI), [11](../subsystems/11-vplus-features-routes-hud.md) (hill spots, world marks)
   and [14](../subsystems/14-profiles-feats.md) (kill credit, tally, `battle.c`).
8. Related pilots: [03](../rosetta/03-weapons-and-specials.md) F2 (weapon blocks: player `+0x848`, computer car
   `+0x834`) and F16 (car damage `0x4210E4`); [05](../rosetta/05-radar-views-hud.md) F4-F6 (radar plotter and colours);
   [04](../rosetta/04-levels-and-routes.md) F3, F8 (start lists, route points); [02](../rosetta/02-ai-and-difficulty.md)
   F14 (computer-car targets).
9. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md): F1 (host migration), F3 (fullscreen Alt-Tab online), N12, N14.

## Prerequisites and setup

- **Static checks (any session):** a copy of the x97n exe, `TM2_V148x97n_windowed.exe` (MD5
  `c4128b3ae5cd3172788f9174036a1f13`) from this repository's x97n test-kit release. Download it into a new empty folder
  and never commit it. Python with `pefile` and `capstone`, and the scripts in [`../rosetta/tools/`](../rosetta/tools/),
  run with `python -I` from a folder that does not contain the exe.
- **Checks in game:** the owner's Windows PC, a test copy of the game and the scripted kit (it reads memory, sends keys
  and writes only documented DEBUG bytes). No automated game window while the owner plays (the test lock).
- **Helpful:** a stock 1997 exe, because the mod moved the computer-car records, the per-level car counts and the lives
  (pilot 08, "Not found / open").
- **Owner answers:** QUESTIONS E2 (what the respawn hook is), and the choice of the first mode once the table is ready.

## Checklist

### Phase 1: settle the open leads (static)

- [ ] **The player's respawn.** Confirm that the player-car setup `0x437850` resets a car for a respawn: its start-point
      pick at `0x437B5B`, its stats call at `0x437F22` (then +20 armor at `0x437F27`), its stock Endurance call at
      `0x458798` and the mod's respawn call at `0xE16E28` (pilot 08, next steps). Write down what it resets: HP
      (`+0x1D8`), the dead byte (`+0x9A`), position (`+0x6E4`), weapons (`+0x848`), the state block.
- [ ] **The computer car's restart.** Find the function around `0x43B08F` (it reads the start count) and `0x43B097` (it
      picks a start point), and the function at `0x43B0CC` that makes the computer-car stats call at `0x43B2E1`
      ([pilot 06](../rosetta/06-car-slots-and-car-files.md)). Use `weap_funcof.py` and `xref.py`. Is one of them the
      twin of OpenTM2's `aiCarStart` (`0x800FFEFC`, "a full per-car reset", `src/vplus/fixes.c:3444`)? Can it run again
      for a dead record (dead byte `+0x68`, HP `+0x58C`)?
- [ ] **The killer byte.** Find what writes stats `+7` on the PC and whether anything clears it at a death. On the
      PlayStation it is never cleared, so a fall names the killer of the car's last life
      (`docs/CUSTOM_BATTLE.md:183-190`; pilot 08 F6).
- [ ] **The mod's respawn hook.** Read `0xE16DC0`-`0xE16E46` and the use of `0x129CA41` in full; write down what it does
      in each mode, together with the owner's answer to E2.
- [ ] **The mod's two-player modes.** Check whether option `0x129C000` = 1 (no computer cars) runs settings mode 4, with
      its death events 4 and 3 and its tally (pilot 08 F7, F9), or mode 3 without computer cars. A mode-4 path would
      give a two-player Deathmatch for free.
- [ ] **Endurance.** Trace mode 7 from end to end: the re-deal (`0x45A1DE`, `0x4327FC`), how the local player's car
      comes back, what ends the match, and the WINS / LOSSES / KILLS page (`0x476A52`).
- [ ] **16-car limits outside the car module.** List every `cmp reg, 0xF` and every 15-entry array indexed by a car slot
      in the HUD target lists and the AI target choice, and check the opponent screen (`0x481A23`) with 10 or more
      opponents (pilot 08, next steps).

### Phase 2: read the rules in game (owner's PC, read-only)

- [ ] One-player Challenge Match with N computer cars: read `0x5075E0` (expect 1), `0x50C2B0` (N), `0x503084` (N + 1),
      the kind bytes at `0x502FDC + slot`, and each slot's id at `[0x503048 + 4*slot] + 0x158` (1, then 50, 51, ...).
- [ ] Destroy the computer cars (offline DEBUG cheats are fine): watch `0x50C2B4` fall. At the last one expect
      `0x502F94` = 1, `0x502F78` = 1, `0x58A93C` = 1, event byte `0x58A920` = 3, and the delay at `0x58A91C` counting
      down from 420 (210 after Dark Tooth).
- [ ] Lose a car once: expect event 1 queued with 420 (or 210); record player record 0's dead byte and HP
      (`0x5030A8 + 0x9A`, `+0x1D8`).
- [ ] If E2's answer allows, set the respawn option and record the respawn delay and place against the start list
      (`0x4FE1B4`, taken flags `0x4FE1D2`, count `0x4FE1E1`).

### Phase 3: the ranked feasibility table

- [ ] Correct this first ranking with the results of Phases 1-2. Keep a reason for every change.

| Rank | Mode or feature | In the PC exe | Effort | Main sites and data | Depends on |
|---|---|---|---|---|---|
| 1 | Deathmatch with respawns, offline | Practical, once the resets are confirmed | M: 3-5 builds | Death site `0x458A86`; `carDestroyed` `0x45A39C`; start picker `0x43289C`; player setup `0x437850`; computer-car death call `0x4595FB`; a new kill table | Phase 1 resets |
| 2 | Gun Game | Practical | S-M on top of rank 1 | On each kill, set the killer's weapon block (player `+0x848`, computer car `+0x834`) to the next weapon, in OpenTM2's order (`src/profile/battle.h:82-84`); computer cars fire that weapon (PC fire roll in `0x43E6E0`) | Rank 1 |
| 3 | King of the Hill: rules, radar mark, HUD text | Practical; a drawn hill is hard | M; L with a drawn hill | Hill spots: OpenTM2's 62 (`src/vplus/hill_spots.c`, credited), if PC coordinates match ([pilot 04](../rosetta/04-levels-and-routes.md)); a per-frame position test (player `+0x6E4`, computer car `+0x728`); a mark through the radar plotter `0x436A40`; computer cars aim for the hill through the route walk `0x4334C8` | Rank 1 scoring |
| 4 | Juggernaut, Hunted | Practical to hard | M-L | A role per car; a damage scale in `0x4210E4`; targets `0xE200F4`; a per-car radar colour (the colour switch `0x436CB1`-`0x436F4A`); a marker over the car is the hard part | Rank 1 |
| 5 | Teams | Medium | L | Computer cars pick only enemies (targets `0xE200F4`, `aiGetTargetCar` `0x45AFC8`); a friendly-fire filter in the damage path; the won test counts enemies; team paint is a colour-table change (OpenTM2's masks need the PC's colour order checked) | Rank 1 |
| 6 | Online kill goal on Endurance (mode 7) | Unverified; practical to hard | M, after N12 | The network kill counts and messages exist (pilot 08 F15); the host re-deals start points (pilot 08 F7); add a goal and an end | N12; roadmap F1, F3 |
| 7 | Survival (waves of computer cars) | Hard | L | Computer cars are made only at match set-up, so waves reuse dead records (pilot 08 F3); bosses need their own work | Ranks 1, 3 |
| 8 | 16-car matches | Hard but bounded | L-XL | The eight groups of fixed limits in pilot 08's feasibility table | Phase 1 limits |
| 9 | 3-4 player split screen | Hard | L (FEATURE_GAPS rank 20) | 13 view-index guards, the per-view loop's limit `0xA0413C`, 2-entry per-view arrays, input for players 3 and 4 (pilot 08 F16) | |
| 10 | More than 8 online players | Impractical for now | | 8-entry player arrays and DirectPlay's `dwMaxPlayers` 8 (pilot 08 F1, F14) | |

- [ ] Add a short note on roadmap F1 and F3. More players online means more leavers and more stalls. F1 (host
      migration: keep the match going when the host leaves) and F3 (fullscreen Alt-Tab still freezes online) decide
      whether a 3-8 player online match survives. Whether DirectPlay's keepalive drops a PC whose game loop stalls is
      an untested hypothesis, and pilot 08 doubts it: the keepalive detects dead connections, not a stalled game loop
      ([pilot 08](../rosetta/08-players-cars-and-match-rules.md), roadmap items). Their design is
      [H07](H07-online-architecture.md)'s.

### Phase 4: the spec for the first mode

- [ ] Choose the first mode with the owner. The default proposal is offline DEATHMATCH (rank 1): it builds on the
      existing respawn hook, and its kill table also serves Gun Game, Juggernaut and King of the Hill.
- [ ] Write the spec from this proposal, corrected by Phases 1-2:

| Item | Proposal |
|---|---|
| Row | DEBUG > MATCH: MATCH RULES = ORIGINAL (default) or DEATHMATCH; KILLS TO WIN = 5, 10, 15 or 20; RESPAWN TIME = 3, 5 or 7 s. Offline only: the DEBUG pages are not offered online (an owner decision), and in a network game the rules act as ORIGINAL whatever the saved value |
| Scope | A one-player Challenge Match (mode 3) against computer cars |
| A player's death | At the death site the mod already hooks (`0x458A86 -> 0xE1C300`): queue no round-end event; after RESPAWN TIME, place the car at a start point (the one farthest from the other cars, OpenTM2's rule, `src/vplus/fixes.c:2472-2500`; or the stock random pick `0x43289C`), then run the player-car setup `0x437850` |
| A computer car's death | At its death call `0x4595FB`: after RESPAWN TIME, restart the record with the function found in Phase 1. The level-won test (`0x45979F -> 0xE12F00`) must not fire while DEATHMATCH is on |
| Kill credit | Read the killer from stats `+7` in `carDestroyed` (read at `0x45A48B`; the mod's hook `0x45A482 -> 0xE15C80`) and add one to the new kill table; clear the killer byte at every death; with no killer, credit the last car that hurt the victim within 6 s, which needs a hook in car damage `0x4210E4` (`docs/CUSTOM_BATTLE.md:191-195`); a suicide costs a kill (`:183-190`) |
| Win and loss | The first car to KILLS TO WIN ends the match: the player, event 3 (won) after 420 ticks through `0x46CA68`; a computer car, event 1 (lost) |
| HUD | "KILLS n / goal" where the lives digit is drawn (the mod's hook `0x434E50 -> 0xE1C520`), plus the existing kill feed |
| New data | The kill table (16 entries, by car slot), 16 respawn timers, the goal and the row values, as new mod variables |
| ORIGINAL | Every hook passes straight to the stock path: a death queues event 1 as before, and no new state is written |

- [ ] For each patch site, name the stock instructions it displaces, or the mod hook it chains onto. Never overwrite an
      existing mod hook.
- [ ] Write the scripted-kit test plan from this table, with the expected value of every read:

| Test | Steps | Read (read-only) | Pass |
|---|---|---|---|
| T1 ORIGINAL unchanged | Row ORIGINAL; lose the car once | Event queue: `0x58A93C`, `0x58A920`, `0x58A91C` | Event 1 with 420, as stock |
| T2 player respawn | DEATHMATCH; lose the car | Dead byte `+0x9A`, HP `+0x1D8`, position `+0x6E4` of record 0; the queue count | No event queued; after RESPAWN TIME the dead byte is 0, HP is full and the position is a start point |
| T3 computer-car respawn | DEATHMATCH; destroy one computer car | Its record at `0xE2110C + n*0x880`: `+0x68`, `+0x58C`, `+0x728` | Back after RESPAWN TIME at a start point; `0x50C2B4` consistent |
| T4 kill credit | Destroy a car with a weapon; then fall off once | The kill table; the killer byte | +1 for the player; a fall gives the last hitter within 6 s, else -1 as a suicide |
| T5 win | Reach the goal | Event queue; the results page | Event 3 queued; mode 3's results |
| T6 loss | Let a computer car reach the goal (speed it up with DEBUG rows) | Event queue | Event 1 |
| T7 HUD | Screenshots at each TEXT SIZE | | "KILLS n / goal" readable |
| T8 online lock | Set DEATHMATCH offline, then host an online match | Whether a DEBUG page opens; the event queue at a death | No DEBUG page online; deaths follow the stock network rules, as ORIGINAL |
| T9 soak | 10 respawns per side, within the kit's limit of two matches in a row | All of the above | No crash; counts stay consistent |

### Phase 5: the OpenTM2-only list and the hand-back

- [ ] Write the list of what is only realistic by playing OpenTM2, with a reason for each. Start from this one:
  - rollback online play, automatic resync, and joining or rejoining a running match: they need a game state that can
    be saved and replayed, which the 1997 exe does not have ([FEATURE_GAPS 1.1](../FEATURE_GAPS.md));
  - more than 8 online players (OpenTM2: 16 machines, `src/net/session.h:15`);
  - 4-player split screen in practice (L here, a build chain of a week or more; shipped in OpenTM2,
    `src/vplus/four.c:356-853`);
  - 16 cars with duplicate car types and per-car looks (OpenTM2 needs the decomp's car groups and texture banks,
    `docs/CUSTOM_BATTLE.md:504-560`);
  - Survival with Dark Tooth's whole fight on any arena (decomp-side work, `docs/CUSTOM_BATTLE.md:379-404`);
  - the kill cam and replays (whole-state snapshots);
  - custom and versus tournaments with a lobby, playlists and votes (`docs/CUSTOM_TOURNAMENT.md`;
    `docs/NETWORK_MENUS.md`); ranked statistics and a server browser (`tools/master/`).
- [ ] Tick pilot 08's next steps that this work did, add new findings to its "Not found / open", and pass confirmed
      addresses to the session lead for the [address map](../rosetta/README.md#address-map). Set Status and fill the
      progress log.

## Deliverables

- `research/opentm2-v1.1.11/match-modes/FEASIBILITY.md`: the ranked table with the Phase 1-2 results, the F1/F3 note and
  the OpenTM2-only list.
- `research/opentm2-v1.1.11/match-modes/SPEC_<MODE>.md` (for example `SPEC_DEATHMATCH.md`): the first mode's spec, its
  patch sites and data, and the scripted-kit test plan.
- Updates to [pilot 08](../rosetta/08-players-cars-and-match-rules.md) (ticked next steps, new open points) and, through
  the session lead, the rosetta address map.

## Acceptance criteria

- Every ranked row has a rating, an effort, the PC sites with the pilot finding each comes from, and its dependencies.
  Every rating that changed says why.
- The spec names every patch site with the stock instructions it displaces or the mod hook it chains onto, every new
  variable, the row and its values, and an ORIGINAL path that leaves the stock behaviour untouched.
- The test plan lists, for every test, the addresses read and the expected values, and follows the kit's rules
  (read-only, documented DEBUG bytes only, test copies only).
- The OpenTM2-only list gives a reason for each item, with a link to the evidence.
- No exe, game file or memory dump is committed.

## Pitfalls

- **The x97n exe is not stock.** The mod moved the computer-car records to `0xE2110C`, rewrote about 1,045 operands,
  rewrote the per-level car-count table, caps the opponents at 9 on three of four paths (the level-select page in mode
  3 is uncapped), and moved the per-player lives to `0xE20201 + i` (pilot 08). Check every site against the mod's
  changes first.
- **Hook collisions.** `0x458A86`, `0x45979F`, `0x4597A8`, `0x45A482`, `0x458758`, `0x46C77F`, `0x46CA0D` and
  `0x475E46` are already the mod's hooks. Chain onto the mod's code; never overwrite it.
- **Time triples, with two exceptions.** The PC counts 60 Hz ticks, three per PlayStation game frame, so an OpenTM2
  count in game frames (20 a second) becomes 3 times as many ticks ([rosetta README](../rosetta/README.md)). But a
  value OpenTM2 gives in VBlanks (60 a second) keeps its number, such as the round-end delay of 420, the same on both
  machines (pilot 08 F7), and counters that step once per frame keep OpenTM2's numbers
  ([pilot 03](../rosetta/03-weapons-and-specials.md) F1). The 420-tick delay is 7 seconds.
- **One car per type.** A car type plays only once per match (pilot 08 F3; [pilot 06](../rosetta/06-car-slots-and-car-files.md)),
  so a forced Juggernaut car or duplicate cars are hard.
- **Deaths outside the damage function.** Falls and leavers set HP directly ([ROADMAP_MAPPING B9](../ROADMAP_MAPPING.md)),
  so kill credit must handle "no killer"; the killer byte may be stale from an earlier life.
- **Random numbers.** The game's `rand()` (`0x4899C2`) is shared by 418 call sites and seeded from the clock
  ([pilot 05](../rosetta/05-radar-views-hud.md) F1). New code that calls it shifts the game's random sequence: avoid it,
  and never online.
- **Online.** Keep new modes offline until the two-PC test (N12) and a study of how the PCs sync. DirectPlay messages 3,
  4 and 5 carry only kills and deaths.
- **Hill spots** are OpenTM2's coordinates, picked from PlayStation route points: check them against the PC's route
  files, and credit OpenTM2 (MIT).
- **The kit's rules:** build twice, at most two matches in a row, the test lock while the owner plays, and every change
  behind a row with an ORIGINAL setting.

## Progress log

