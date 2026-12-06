# H02: The game's AI and difficulty system, and an AI DIFFICULTY 1-10 spec

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: N13, F2, N4, N16 (also N14, N15) | Effort: 12-20 hours at the desk, plus 2-3 test sessions on the owner's PC | Needs: the x97n test-kit exe (this repository's `x97n-test` release) and Python with `pefile` and `capstone` for the desk part; the owner's Windows PC, a test copy of the game and the scripted test kit for the in-game reads; the owner's choices for the 1-10 curve; [H01](H01-decomp-and-psyz-survey.md) helps but is not required

## Goal

Turn what is already known about the computer drivers ("the AI") into three things the build chains can use:

1. **A consolidated reference.** What OpenTM2 and the decomp say about the AI, where the 1997 PC exe has each piece,
   and every place the PC exe reads the per-car AI fields.
2. **An AI DIFFICULTY 1-10 specification.** One value per lever per level, with an ORIGINAL setting that leaves the
   game exactly as it is, and the patch point of every lever. The owner's roadmap asks for "aim, speed, aggression,
   weapon use, reaction time, per-level AI tables" (N13, F2).
3. **A locate plan and a test plan.** The AI pieces still missing in the PC exe, with anchors to search for (this feeds
   [H03](H03-ps1-pc-rosetta-stone.md)), and a read-only in-game test plan for the scripted test kit, run where
   possible.

This handoff writes research and a spec. Building the 1-10 feature is a separate build chain, after the owner approves
the spec.

## Why this matters (what OpenTM2 gives us)

- **Context.** OpenTM2 is a PC port of the PlayStation Twisted Metal 2 (by Tokatta007; MIT for its own code). The
  TM2 PC mod patches the 1997 Windows version's exe instead. The two share the game's code lineage but not its
  addresses, so every PlayStation fact must be found again in the PC exe before a patch relies on it
  ([rosetta/README](../rosetta/README.md)).
- **The owner marked N13 "do first".** Easy, Medium and Hard are coarse. The roadmap wants ten steps and a harder AI
  than retail Hard (N15).
- **OpenTM2 documents the AI's data and rules for the PlayStation game.** The per-car `[ai]` keys with their stock
  ranges (`src/mods/mods.c:175-201`, `assets/mods/characters/_TEMPLATE/GUIDE.txt:144-163`), the level formulas
  (`docs/ARENA_LOADING.md:81-88`), the mood roll (`src/vplus/fixes.c:5437-5459`), the update gate
  (`decomp/patches/0001-port-hooks.patch:113-123`), the fire decision (`src/vplus/fixes.c:5806-5826`) and AI aiming
  (`src/vplus/fixes.c:4656-4697`). OpenTM2 itself offers only Easy, Medium and Hard (`src/settings.c:292`) plus a
  choice of whom computer cars target (`src/profile/battle.h:25`).
- **Two verified pilots already found most of it in the PC exe.** [Rosetta pilot 01](../rosetta/01-car-stats.md)
  located every car's AI personality fields with their values in the x97n exe (still to confirm on a stock exe).
  [Pilot 02](../rosetta/02-ai-and-difficulty.md) located the difficulty byte, a performance percent per difficulty that OpenTM2 does not document, the fire-interval
  and fire-chance formulas, the mood roll, the retaliation budget, pass, patience, the level rules and the update
  gate. So this handoff starts from located code, not from a search.
- **A difficulty scale needs the PC's own numbers.** The PC fire interval's base is 300, not OpenTM2's 80, and PC
  timers count 60 Hz ticks, three per PlayStation frame ([rosetta/02](../rosetta/02-ai-and-difficulty.md) F4,
  [rosetta/03](../rosetta/03-weapons-and-specials.md) F1).

## Inputs to read first

1. [rosetta/02-ai-and-difficulty.md](../rosetta/02-ai-and-difficulty.md), all of it. It records what is located, what
   is not, and its next steps. Continue from those next steps; do not repeat the pilot.
2. [rosetta/01-car-stats.md](../rosetta/01-car-stats.md): the stats function `0x43846C`, the type codes, the per-car
   personality table and the mod's stats tail hook (`0x438547 -> 0xE11700`).
3. [rosetta/03-weapons-and-specials.md](../rosetta/03-weapons-and-specials.md), F4, F6, F12 and F15 and "What this
   means for the roadmap": the weapon rules that differ for computer cars.
4. [rosetta/05-radar-views-hud.md](../rosetta/05-radar-views-hud.md) F1 and F16: `rand()` and the update gate.
5. [rosetta/README.md](../rosetta/README.md): the method, the address map and its rules.
6. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md) items N4, N13, N14, N15, N16 and F2.
7. [subsystems/10-vplus-fixes-balance-ai.md](../subsystems/10-vplus-fixes-balance-ai.md) ("Computer cars (AI)") and
   [subsystems/15-mods-system.md](../subsystems/15-mods-system.md) (the `[ai]` keys).
8. OpenTM2 v1.1.11 sources (MIT), read as data:
   - `src/mods/mods.c:175-201`: the `[ai]` keys, offsets and ranges; `assets/mods/characters/_TEMPLATE/GUIDE.txt:144-163`:
     what each key does, with the stock cars' values;
   - `docs/ARENA_LOADING.md:81-88`: the fire interval `(80 - 4*level) >> diff`, "AI strength `3*level`", the waits
     `(8 - level)*60`, the level rules on levels 3, 5, 6 and 8;
   - `src/mods/mod_arena.c:272-285` and `src/vplus/secret_routes.c:118-139`: the two fire timers and OpenTM2's fix
     that reads levels past 8 as 7 while the movement update runs;
   - `docs/MODDING.md:49-54`: the fire chance (stock cars 35 in a Challenge Match; the first computer car there always
     100);
   - `src/vplus/fixes.c:3468-3473` (moods and the pack director), `:4656-4697` (AI versus AI, aiming, the homing cone),
     `:4804-4809` (the update gate wrap), `:5437-5459` (the mood wrap), `:5806-5826` (the fire decision wrap),
     `:3248-3259` (hurt only in range of its own target);
   - `src/profile/feat_hooks.c:282`: computer car on computer car damage is divided by 4;
   - `src/overrides.json:3-5,42-44,49-51,55,63,77-79,87`: OpenTM2's AI wraps (`vp_AiMovementUpdate`,
     `vp_AiShouldChaseDirect`, `vp_AiNearSectionEdge`, `vp_WeaponTick`, `vp_AiFireDecide`, `vp_WeaponBlockInit`,
     `vp_AiCarDamageUpdate`, `vp_AiCountRemaining`, `vp_AiCountAlive`, `vp_AiUpdateMood`, `vp_AiFollowRouteTarget`,
     `vp_FindTargetAhead`, `vp_FindTargetBehind`, `vp_AiCarShouldUpdate`, `vp_AiCarDrive`). Most serve OpenTM2's
     match types (lives, teams, King of the Hill); the reference should say which change AI behaviour.

### What is already located (start here)

All PC addresses are in the x97n test-kit exe, found by static disassembly and not yet checked in game. `rec` is a
computer car's record (`0x880` bytes from `0xE2110C`, where the mod moved them); `stats` is its stats block at
`rec+0x4EC`. `L` is the level (1-8 the arenas, 10-12 the secret arenas), `D` the difficulty (0 Easy, 1 Medium,
2 Hard).

| Piece | PC exe | PS1 fact (OpenTM2) |
|---|---|---|
| Difficulty byte | Settings `0x624EA8 + 0x28` = `0x624ED0`; copied to `0x502F98` by setDifficulty `0x45B370`; getter `0x45B3DC` (22 callers) | Settings `+36` (`src/ui/options.c:130`) |
| Level | Byte `0x624EC7`; getter `0x474508` (89 callers) | `gameGetLevel` (`src/mods/mod_arena.c:8-9`) |
| Performance percent | 75, 120 or 140 written to `stats+0x76`/`+0x78` of every computer car (`0x43A93C`); humans 100; scales acceleration force `stats+0xB0`, steering rate `stats+0x62` and route speed `rec+0x478` (`0x43324D`, which tests exactly 75, 120 and 140); getter `0x45B488` | Not documented (may be PC-only) |
| Fire interval | `0x447B70`: `[0x4FFED8] = (300 - 4L) >> min(D, 2)`; reloads the cooldown `rec+0x85A` | `(80 - 4*level) >> diff` (`docs/ARENA_LOADING.md:82`) |
| Fire chance | `0x4102F4`: `rec+0x83E` = per-car base `+ 3L + 12D`; base 17 for eight cars, 20 Mr. Slam, 22 Warthog, 30 Roadkill and Shadow, fixed 80 for Sweet Tooth, Minion and Dark Tooth; `+45` on levels 5 and 6, `+15` in mode 2, 100 for the first computer car in mode 3, capped at 100 | Weapons block `+0x0A`; stock cars 35 in a Challenge Match, the first computer car 100 (`docs/MODDING.md:51-53`); "AI strength `3*level`" (`docs/ARENA_LOADING.md:83`) |
| Fire roll | `0x43E6E0` (`0x43E7AE`-`0x43E8BF`): fires when fire chance > `rand()/328` inside an aim window; fire bytes `rec+0x5B`, `+0x5D` (and `+0x5C`) | `aiWeaponFireDecide` (`src/vplus/fixes.c:5806-5823`) |
| Fire timers | `0x423A11` (`(8 - L)*60 + 180`), `0x423CCC` and a copy at `0x428156` (`+ 120`); counter `rec+0x86A` | `src/mods/mod_arena.c:272-276` |
| Movement update | `0x422E08`, called once per car at `0x4591B2` (now through the mod's FREEZE ALL wrapper `0xE178D1`) from the AI loop `0x458470` | `aiMovementUpdate` `0x800E8F38` |
| Mood roll | Inline at `0x42332D`-`0x4234A7`: mood `rec+0x01`, clock `+0x10`, time `+0x12`; hunt 1, attack 2, else flee 3 | `aiUpdateMood` (`src/vplus/fixes.c:5437-5459`) |
| Retaliation budget | `stats+0x8C` = armor x retaliate / 100 (`0x4385AE`); lowered by hits (`0x4214D3`); tested at `0x423338` | `src/mods/mods.c:186` |
| Pass, patience | Pass roll `0x424E22`; patience test `0x424FCA` (re-plan `0x427838`) | `src/mods/mods.c:187-188` |
| Level rules | `0x4295FC` (New York chase), `0x42CE2C` (480 from a section edge), `0x427838` (New York chance 1/16, 1/8, 1/4 by difficulty; Hong Kong; Paris) | `src/vplus/secret_routes.c:69-85` |
| Update gate | Inline at `0x45916F`: a wreck test only, no "can't be seen" throttle | `aiCarShouldUpdate` (`decomp/patches/0001-port-hooks.patch:113-123`) |
| Personality fields | `stats+0x7C` hunt, `+0x7E` hunt hurt, `+0x80` attack, `+0x82` attack hurt, `+0x86`/`+0x88`/`+0x8A` hunt, attack and flee times, `+0x8E` retaliate, `+0x90` pass, `+0x24` patience; every car's stock values in [rosetta/01](../rosetta/01-car-stats.md) | `src/mods/mods.c:178-189` |
| Computer cars' weapon rules | Ammo and specials refilled and energy set to 3000 every frame (`0x43F3F8`-`0x43F493`); machine gun fires every 5 frames instead of 2 (`0x443FE4`/`0x443FF3`); bullets live 20 frames but hit within 5 instead of 10 (`0x412F4E`, `0x4131F6`-`0x413207`); weaker homing (freeze missile turn 4, napalm 7, players 15; spawns `0x414114`, `0x414530`) | [rosetta/03](../rosetta/03-weapons-and-specials.md) F4, F6, F12 |
| Other difficulty branches | Braking estimate `/8` Easy, `/2` Medium (`0x4248FC`); a Medium-and-Hard action (`0x4250B9`); 120 or 60 at `0x416DD8`; Easy-only Mr. Slam code (`0x41A6F9`); three dead compares | [rosetta/02](../rosetta/02-ai-and-difficulty.md) F16 |
| The mod's OPPONENT AI rows (N4) | Act only when `[0xE127C4] == 3` and `[0x624EA8] == 1` (predicate `0xE1769A`); NO ATTACKING and NO DRIVING leave paths open | [rosetta/02](../rosetta/02-ai-and-difficulty.md) F15 |

**Not found yet:** AI aiming (`weaponFindTargetAhead`/`Behind`), the pack director, the AI-on-AI damage rule, "hurt
only in range of its own target", the computer car's control block, the lava and wreck rules, and the meanings of
`rec+0x460`, `rec+0xC8` and `rec+0x5C` ([rosetta/02](../rosetta/02-ai-and-difficulty.md), "Not found / open").

## Prerequisites and setup

- **The exe.** Download `TM2_x97n_test_kit.zip` from this repository's `x97n-test` release into an empty scratch
  folder outside the repository (for example `gh release download x97n-test -p TM2_x97n_test_kit.zip -D <folder>`; in
  a cloud session `gh release download` is refused, so use the REST API: `gh api repos/{owner}/{repo}/releases/tags/x97n-test`
  gives the asset id, and `gh api repos/{owner}/{repo}/releases/assets/<id> -H "Accept: application/octet-stream"`
  writes the zip to standard output). Check that
  `TM2_V148x97n_windowed.exe` has MD5 `c4128b3ae5cd3172788f9174036a1f13`. Never commit it. The kit's `scripts/` folder
  (`lib.ps1`, `start_match.ps1`, `driver.ps1`) is the base for the test plan.
- **Python.** A virtual environment with `pefile` and `capstone`. Run the [rosetta tools](../rosetta/tools/README.md)
  with `python -I`, from a folder that does not contain the exe.
- **OpenTM2 source.** The v1.1.11 source release (`github.com/Tokatta007/OpenTM2`, tag v1.1.11), extracted into its own
  empty folder; check its SHA-256 against [ARCHIVE_INVENTORY](../ARCHIVE_INVENTORY.md). Read it as data; run nothing
  from it.
- **In-game reads need the owner.** They run on the owner's Windows PC, on a test copy of the game, with the kit. Follow
  the kit's rules: read memory only (write nothing but the documented DEBUG bytes, and toggle DEBUG rows through the
  menu); respect the test lock (no automated test types into the game while the owner plays); build twice; at most
  two matches in a row; save and restore the game's registry settings. The kit's `start_match.ps1` only accepts
  enemy positions whose car passed its identity check (positions 13 Mr. Grimm and 14 Shadow at the time of x97n),
  because the mod's Challenge list also holds imported cars. Keep that rule; verify a new position before using it.
- **Optional:** [H01](H01-decomp-and-psyz-survey.md)'s answers (the PS1 fire-interval base, whether the PS1 has the
  percent table), and a stock 1997 exe to confirm that the values are stock ([H03](H03-ps1-pc-rosetta-stone.md)).

## Checklist

### Phase A: complete the reference

- [ ] 1. Claim the handoff (`Status: in progress (<session or date>)`).
- [ ] 2. Re-run three of pilot 02's reproduce commands on the x97n exe and check that the output matches the pilot
  (for example `dis.py EXE 0x4102F4 0x2F0` and `ai_relocrefs.py EXE 0x624ED0`). This proves the set-up.
- [ ] 3. Find every reader and writer of the AI fields. Write a linear listing of `BEGTEXT` and of the mod's sections
  (`ai_lindis.py`), then run `ai_fieldscan.py` with the record offsets `rec+0x4EC+field`: hunt `0x568`, hunt hurt
  `0x56A`, attack `0x56C`, attack hurt `0x56E`, blended hunt `0x570`, hunt time `0x572`, attack time `0x574`, flee time
  `0x576`, budget `0x578`, retaliate `0x57A`, pass `0x57C`, patience `0x510`, percent `0x562`/`0x564`. (`ai_fieldscan.py`
  also catches Watcom's way of loading a 16-bit field at F: a dword load from F-2, then `sar 0x10`.) Mark each site live
  or dead with `xref.py`, `dataref.py` and `ai_relocrefs.py`; pilot 02 lists several unreferenced copies.
- [ ] 4. List the 22 callers of the difficulty getter `0x45B3DC` (`xref.py EXE 0x45B3DC`) and the callers of the percent
  getter `0x45B488`. For each caller, note what the difficulty changes there. Read `0x45B488` and the computer-car
  set-up at `0x43B2C0`: does the getter derive the percent from `0x502F98` or from a stored value? The spec's hook
  depends on it.
- [ ] 5. Write a table of OpenTM2's AI wraps (`src/overrides.json` lines in Inputs): what each changes, whether it is
  AI behaviour or match bookkeeping, and the PC twin from the table above (or "not found").
- [ ] 6. If H01 is done, copy in its answers on the fire-interval base (`D/round_reset.c:74`), the percent table, the
  dead compares and the level-3 and level-8 rules. Otherwise list them as open, with the decomp file to read. One cross
  check for the fire chance: OpenTM2 measured "stock cars 35" in a Challenge Match (`docs/MODDING.md:52-53`, arena and
  difficulty not stated). The PC formula gives 35 for, say, a base-17 car on Moscow at Medium (17 + 6 + 12) or Mr. Slam on
  Los Angeles at Medium (20 + 3 + 12); see whether the decomp's formula agrees.

### Phase B: the locate plan for the missing pieces (feeds H03)

- [ ] 7. For each missing piece, write the PS1 anchors and a PC search plan. Start from these leads:

  | Missing piece | PS1 anchors (OpenTM2) | Where to start in the PC exe |
  |---|---|---|
  | AI aiming | Ahead: `y >= 12`, `y >= abs(x)`, `y < 8001`, and `z < 401` for computer cars; the nearest wins (`src/vplus/fixes.c:4694-4697`); computer cars aim through `AI_AIM_TARGET` (`decomp/patches/0001-port-hooks.patch:358-361`) | Immediates `0x1F41` (8001) and `0x191` (401) near each other; the readers of the target table `0xE200F4` (`0x45AFD5`, `0x45B00F`, `0x45C66B`) |
  | Pack director ("about three hunting") | `src/vplus/fixes.c:3468-3470` | A loop over the `0x880` records that counts mood byte `+0x01` equal to 1 and compares with 3; writes of moods 2 and 3 outside `0x42332D` |
  | AI-on-AI damage divided by 4 | `src/profile/feat_hooks.c:282` | A `sar reg, 2` in car damage `0x4210E4` on a path where both car ids are 50 or more |
  | Hurt only in range of its own target | Record `+0x034` (`src/vplus/fixes.c:3248-3259,3613`) | Reads of `rec+0x34` in `0x4210E4` and in the update (the record's first fields kept the PS1 offsets, rosetta/02 F9) |
  | Control block (for N4's NO DRIVING) | Control block at record `+0x44`, fire at `+0x1A`, special at `+0x1C` (`src/vplus/fixes.c:5818`); `aiClearControls` `0x800EC938` (`src/vplus/fixes.c:2729`) | The PC fire bytes sit 3 bytes lower (`rec+0x5B`), so the block likely starts near `rec+0x41`; a routine that zeroes it; the driving routine `0x418CF0` |
  | Lava and wreck rules | Lava 3 HP every 61 ticks (`src/vplus/fixes.c:5640`); a wreck burns only within 4320 of its target (`src/vplus/fixes.c:8418-8422`) | Immediates `0x3D` with 3 near the ground-byte tests (`0x42A641`-`0x42A691`); immediate `0x10E0` |
  | Fields known only by use | `rec+0x460`, `rec+0xC8`, `rec+0x5C` (rosetta/02 F6, F11) | Their writers |

- [ ] 8. Try the first two rows (aiming, pack director) at the desk. Record each find with its evidence in the format
  of the [address map](../rosetta/README.md#address-map), marked "x97n, static". Leave the rest as tasks for H03.

### Phase C: the AI DIFFICULTY 1-10 specification

- [ ] 9. Ask the owner (or record as an open decision): where the row lives (the DEBUG page's OPPONENT AI section, or
  OPTIONS next to DIFFICULTY); whether levels 8-10 may change the weapon rules (Stage 3 below); and whether the
  levels-past-8 fire-timer fix becomes its own row. Until the owner answers, write the spec with the defaults below.
- [ ] 10. Write the spec from this draft. Principles:
  - **ORIGINAL** (the default) leaves every lever stock and follows the game's own Easy, Medium or Hard.
  - **Anchors:** level 3 reproduces stock Easy, 5 Medium and 7 Hard exactly, so the anchors can be checked against the
    stock game. Levels 1-2 are easier than Easy, 8-10 harder than Hard.
  - **Never raise the level number to make the AI harder.** The level also picks the arena, its events and its music,
    and above 8 it breaks the fire timers (ROADMAP F2). Scale the levers instead.
  - **Band.** Code that reads the difficulty but has no lever of its own sees a band: 0 for levels 1-3, 1 for 4-6, 2 for
    7-10 (stored in `0x502F98`). The menu byte `0x624ED0` stays the player's choice, so the tournament's Easy rules
    (it stops after Amazonia, `0x48521B`) are unchanged.

  Draft values (to refine with measurements; the owner chooses the curve):

  | Lever | PC patch point | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
  |---|---|---|---|---|---|---|---|---|---|---|---|
  | Performance percent (acceleration force, steering rate) | setDifficulty `0x45B370`, getter `0x45B488` | 60 | 68 | 75 | 98 | 120 | 130 | 140 | 145 | 150 | 155 |
  | Route-speed factor | `0x43324D` (replace the three exact compares with a lookup by level) | 0.55 | 0.6 | 2/3 | 0.83 | 1 | 1.1 | 6/5 | 1.25 | 1.3 | 1.35 |
  | Braking-estimate divisor (meaning is a lead) | `0x4248FC` | 8 | 8 | 8 | 2 | 2 | 2 | 1 | 1 | 1 | 1 |
  | Fire interval: `(300 - 4L)` x k, at least 20 ticks | `0x447B70` | 1.5 | 1.25 | 1 | 0.71 | 0.5 | 0.35 | 0.25 | 0.2 | 0.16 | 0.13 |
  | (Los Angeles, L = 1, in ticks) | | 444 | 370 | 296 | 210 | 148 | 103 | 74 | 59 | 47 | 38 |
  | Fire-chance term (replaces `12D`) | `0x4102F4` | -16 | -8 | 0 | 6 | 12 | 18 | 24 | 32 | 40 | 50 |
  | Fire-chance offset for the fixed-80 cars | `0x4102F4` | -16 | -8 | 0 | 0 | 0 | 0 | 0 | 8 | 14 | 20 |
  | Fire-timer thresholds x f, at least 60 ticks | `0x423A11`, `0x423CCC`, `0x428156` | 1.6 | 1.3 | 1 | 1 | 1 | 1 | 1 | 0.85 | 0.75 | 0.65 |
  | New York straight-chase chance | `0x4279A6` | 1/16 | 1/16 | 1/16 | 1/8 | 1/8 | 1/8 | 1/4 | 1/4 | 1/2 | 1/2 |
  | Hunt and attack chances (full and hurt) | stats tail hook `0x438547 -> 0xE11700` | x0.6 | x0.8 | x1 | x1 | x1 | x1 | x1 | flee x0.75 | flee x0.5 | flee x0.25 |
  | Flee time, at least 150 | same | x1.5 | x1.25 | x1 | x1 | x1 | x1 | x1 | x0.85 | x0.7 | x0.55 |
  | Retaliate (lower turns on attackers sooner), 5-100 | same | x1.5 | x1.25 | x1 | x1 | x1 | x1 | x1 | x0.8 | x0.65 | x0.5 |
  | Pass, 0-100 | same | -20 | -10 | 0 | 0 | 0 | 0 | 0 | +10 | +20 | +30 |
  | Patience (lower re-plans sooner), at least 10 | same | x1.5 | x1.25 | x1 | x1 | x1 | x1 | x1 | x0.85 | x0.7 | x0.55 |
  | Stage 3: machine-gun refire, frames | `0x443FE4`/`0x443FF3` | 7 | 6 | 5 | 5 | 5 | 5 | 5 | 4 | 3 | 3 |
  | Stage 3: machine-gun hit radius | `0x4131F6`-`0x413207` | 4 | 5 | 5 | 5 | 5 | 5 | 5 | 6 | 8 | 10 |
  | Stage 3: homing turn, freeze / napalm | `0x414114`, `0x414530` | stock | stock | stock | stock | stock | stock | stock | stock | 8 / 10 | 12 / 15 |

  Notes for the spec:
  - "flee x0.75" means: the flee share (100 - hunt - attack) shrinks to 75%, and the freed share goes to hunt and
    attack in proportion, so hunt + attack stays at most 100 (`src/mods/mods.c:198-200`).
  - At the anchors every value equals stock: percent 75/120/140, route factor 2/3, 1, 6/5, fire interval
    `(300 - 4L) >> D` (`300 - 4L` is a multiple of 4, so the factors 1, 0.5 and 0.25 are exact), fire-chance term
    0/12/24, and x1 elsewhere. The fixed-80 cars ignore the difficulty in stock, so their offset is 0 at levels 3-7.
  - Use integer arithmetic, and clamp every result to its field: the fire chance is a byte (keep it 1-100), the
    personality fields are 16-bit words with OpenTM2's ranges (`src/mods/mods.c:178-189`).
  - Keep the per-car bases, the `3L` term, the level bonuses (`+45` on levels 5 and 6), the mode bonuses and the cap at
    100. They are the per-level AI tables the roadmap asks for. A per-arena override table can come later (Stage 4).
  - The personality changes go through the stats tail hook the mod already has. It runs before the budget is computed
    at `0x4385AE`, so a changed armor or retaliate value reaches the budget. Apply them to computer cars only: the hook
    already tells a player car (`ECX - 0x138` in `0x5030A8`-`0x5097C8`) from a computer car (`ECX - 0x4EC` in the record
    range).
  - The computer-car set-up reads the percent through the getter (`0x43B2C0` calls `0x45B488`,
    [rosetta/02](../rosetta/02-ai-and-difficulty.md) F3), so the getter must answer the level's percent too.
- [ ] 11. Map the owner's words to the levers, in the spec: speed = percent, route factor, braking; aggression = mood
  chances, retaliate, pass, patience, fire chance; weapon use = fire chance, fire interval, fire timers; reaction time =
  fire interval, flee time, patience; aim = Stage 3 (and AI aiming, once located); per-level AI tables = the stock
  level terms kept, plus an optional per-arena override.
- [ ] 12. Write the stages: Stage 1 the percent, route factor, fire interval, fire chance and New York chance (one
  build); Stage 2 the personality scaling through the stats tail hook (one build); Stage 3 the weapon rules (owner's
  choice); Stage 4 per-arena overrides (optional). The levels-past-8 fix (OpenTM2's "levels past 8 read as 7" while
  `0x422E08` runs, including the timer copy in `0x427DD8`) is its own row with an ORIGINAL setting: it is a bug fix,
  not a difficulty level.
- [ ] 13. State the interactions: the row has no effect online (network matches have no computer cars,
  [rosetta/08](../rosetta/08-players-cars-and-match-rules.md)); it must not depend on the OPPONENT AI rows' predicate
  `0xE1769A`; the mod's AGGRESSION row (a throttle on the weapon step, rosetta/02 F15) can stay as a test tool.

### Phase D: the in-game test plan

- [ ] 14. Write `kit/ai_probe.ps1`: a read-only logger that dot-sources the kit's `lib.ps1` and uses its `D`, `B8` and
  `RB` reads. It sends no keys and writes no memory. Every 50 ms, for each computer car `i` (count `[0x50C2B0]`,
  record `rec = 0xE2110C + i*0x880`), it logs: type `rec+0x30` (word), mood `+0x01`, clock `+0x10`, time `+0x12`,
  health `+0x58C`, budget `+0x578`, percent `+0x562`, fire chance `+0x83E`, cooldown `+0x85A`, timer counter `+0x86A`,
  distance `+0x28`, fire bytes `+0x5B`, `+0x5C`, `+0x5D`, position `+0x728`, and the target `[0xE200F4 + 4*i]`; plus
  once per second the level `0x624EC7`, the difficulty bytes `0x624ED0` and `0x502F98`, the mode `0x502FA4`, the fire
  interval `[0x4FFED8]` and the player's health `[0x5030A8 + 0x1D8]`. CSV output stays on the owner's PC.
- [ ] 15. Write `TEST_PLAN.md` with these stock reads and their expected values (Los Angeles, L = 1):

  | Read | Expected |
  |---|---|
  | `0x624ED0` and `0x502F98` at each difficulty (`start_match.ps1 -Diff 0/1/2`) | equal: 0, 1, 2; mode `0x502FA4` = 3 in a Challenge Match |
  | Percent word `rec+0x562` (and `+0x564`); the player's `0x5030A8 + 0x1AE` | 75, 120, 140 by difficulty; the player 100 |
  | Fire interval `[0x4FFED8]` | 296, 148, 74 |
  | Fire chance `rec+0x83E` of the only enemy in a one-enemy Challenge Match | 100 (the mode-3 rule) |
  | Fire chance of a second enemy (`start_match.ps1` sets up one enemy: this read needs a kit change that adds a second verified enemy) | base + 3 + 12D: Mr. Grimm (base 17) 20, 32, 44; Shadow (base 30) 33, 45, 57 |
  | Mood time `rec+0x12` over two minutes | one of the car's hunt, attack or flee times: Mr. Grimm 300, 1800, 300; Shadow 600, 600, 600. When the budget runs out, the attack time is multiplied by 1 to 4 |
  | Budget `rec+0x578` at the start, then while hit | armor x retaliate / 100: Mr. Grimm 4, Shadow 40 (unless the mod's stats hook changed the armor); drops with each hit; mood 2 once negative |
  | Fire bytes and cooldown for 300 frames | fire events per minute; cooldown reloads to the interval after a roll fails |
  | N4 pre-check: `[0xE127C4]`, `[0x624EA8]`, `[0x50C2B0]` with the mod's mode at 3 in a tournament | if the count is 0, the OPPONENT AI rows never meet a computer car (ROADMAP N4) |

  The probe samples about 20 times a second, so it misses single frames. Count events from counter changes, not from
  single samples.
- [ ] 16. Write the measurement plan for the finished feature: the kit's `driver.ps1` plays against each verified enemy
  at levels ORIGINAL, 3, 5, 7 and the new levels. Metrics: the player's damage taken per minute, time to kill, AI fire
  events per minute, time in each mood, win rate. At least 6 matches per setting over several sessions (two in a row
  at most). `rand()` is seeded from the clock, so runs differ: report the mean and the spread. The anchors must match
  stock Easy, Medium and Hard within that spread. Later, a fixed seed ([H08](H08-deterministic-testing.md)) and
  OpenSkill ratings (`tools/master/ranked_stats.c:177-218`) can rank the settings.
- [ ] 17. Hand the probe and the plan to the owner's PC session. Record the results as counts and summaries only.

### Phase E: hand back

- [ ] 18. Add the high-confidence findings to the [address map](../rosetta/README.md#address-map) (exe and confidence
  marked), and tick the related next steps in [rosetta/02](../rosetta/02-ai-and-difficulty.md) with a dated note.
- [ ] 19. Run the public-safety check (no personal details, no local paths, no game data).
- [ ] 20. Set `Status:`, write the progress log, update the status in the research [README](../README.md#handoffs).

## Deliverables

All under `research/opentm2-v1.1.11/ai-difficulty/`:

- `README.md`: the consolidated reference: OpenTM2's and the decomp's AI knowledge, the PC locations, every reader and
  writer of the AI fields with live or dead status, the 22 difficulty-getter callers, OpenTM2's AI wraps, and the open
  list with the locate plan.
- `SPEC.md`: the AI DIFFICULTY 1-10 specification: levers, values per level, anchors, ORIGINAL, patch points, stages,
  the separate levels-past-8 fix, interactions, and the owner's decisions (or the defaults used).
- `TEST_PLAN.md`: the read-only test plan, then the results of the owner's sessions as summaries.
- `kit/ai_probe.ps1`: the read-only logger, to copy into the kit's `scripts/` folder.

## Acceptance criteria

- Every reader and writer of the ten personality fields, the budget and the percent is listed, in `BEGTEXT` and in the
  mod's sections, each marked live or dead with its evidence.
- All 22 callers of `0x45B3DC` are listed and classified.
- The spec gives a value for every lever at every level, reproduces stock exactly at levels 3, 5 and 7, names the
  patch point of every lever, and says what ORIGINAL does.
- The test plan lists every read above with its expected value, and the probe writes no memory and sends no keys.
- Either the owner's results are summarised, or `Status:` says the plan waits for the owner's session.
- Anything newly located is in the address map with exe, confidence and evidence. No game files or memory dumps are
  committed.

## Pitfalls

- **The route-speed code tests exact values.** `0x43324D` compares the percent with exactly 75, 120 and 140. A new
  percent skips the scaling unless that code changes too; setDifficulty, the getter `0x45B488` and the route code must
  stay in step.
- **The mood roll has no function to hook.** It is inline in `0x422E08`; the out-of-line copy `0x425818` is dead. Change
  the personality fields at set-up instead.
- **The first computer car of a Challenge Match always has fire chance 100.** A one-enemy test cannot show the formula.
- **Levels past 8 break the fire timers on the PC too.** The `+120` timer reaches 0 at Suicide Swamp (10), both are 0 or
  less from Cyburbia (11), and the mod's lab levels 13-20 are worse. Measure difficulty on levels 1-8 until the fix row
  exists.
- **Computer cars never run out of ammo.** Their ammo and energy are refilled every frame, so "weapon use" means the
  fire chance, the interval and the timers, not ammo.
- **Ticks and frames.** The fire interval and the mood times count 60 Hz ticks. Bullet life and the gun's refire count
  frames, which follow the frame rate ([rosetta/03](../rosetta/03-weapons-and-specials.md) F1). How the mod's 60/120/240
  fps pacing changes the frame-counted rules is untested.
- **The x97n exe is patched.** The mod rewrote 1,045 operands in place and hooks the stats tail. Confirm the stock values
  on a stock exe ([H03](H03-ps1-pc-rosetta-stone.md)) before quoting them as stock.
- **Mode 2 adds 15 to the fire chance,** and the mod's hook `0xE1C180` can force mode 2 in two-player games
  ([rosetta/02](../rosetta/02-ai-and-difficulty.md) F5).
- **Use the PC's numbers.** The PC fire-interval base is 300, not OpenTM2's 80; health is at `stats+0xA0`, not `+0xA4`;
  acceleration is at `+0xA8`, not `+0xAC`.
- **Read-only in game.** Never write the OPPONENT AI bytes or any game memory from a script; toggle rows through the menu.

## Progress log
