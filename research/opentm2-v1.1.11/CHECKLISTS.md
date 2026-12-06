# Task checklists: the work that follows the OpenTM2 evaluation

**These checklists turn the evaluation's findings into work for the TM2 PC mod's build chains, in thirteen
workstreams: the owner's decisions (0) and twelve work areas (A-L).** Each workstream gives its goal, the roadmap
items and [handoffs](handoffs/README.md) it covers, then ordered phases. Every phase says what it needs first, what to
do, and when it counts as done. Most phases start from a patch point that the nine [Rosetta pilots](rosetta/README.md)
already located in the 1997 PC exe, so the first step is usually a read-only check in game, not a search. The tasks
come from the [roadmap mapping](ROADMAP_MAPPING.md), the [feature gaps](FEATURE_GAPS.md), the [strategy](STRATEGY.md),
the [game knowledge](GAME_KNOWLEDGE.md), the pilots' next steps and the task checklists of the
[subsystem notes](README.md#subsystem-notes), merged, deduplicated and checked against the pilots. Nothing here is
decided until the owner answers the questions in [workstream 0](#0-decisions-for-the-owner) and
[QUESTIONS.md](QUESTIONS.md).

## Workstreams and their dependencies

Phase IDs such as `B.2` and owner decisions such as `OD3` are explained under
[How to read these checklists](#how-to-read-these-checklists).

| Workstream | Goal in brief | Handoffs |
|---|---|---|
| [0 Decisions for the owner](#0-decisions-for-the-owner) | The answers that unblock or redirect the rest | H09, H11, H12, H13 wait on it |
| [A Knowledge extraction and the decomp](#a-knowledge-extraction-and-the-decomp) | Verified, located facts about the PC exe | H01, H03 |
| [B AI and difficulty](#b-ai-and-difficulty) | Working OPPONENT AI rows, AI DIFFICULTY 1-10, a measuring bot | H02 (H10) |
| [C Levels and arenas](#c-levels-and-arenas) | The level study and test levels the AI can drive | H04 |
| [D Cars and models](#d-cars-and-models) | New and prototype cars through the mod's base-car records | H05 |
| [E Rendering and FX](#e-rendering-and-fx) | The located picture fixes, then depth and widescreen | H06 |
| [F Online](#f-online) | A measured two-PC test and the fixes it points to | H07 |
| [G Testing and QA](#g-testing-and-qa) | Faster, repeatable, self-checking game tests | H08 |
| [H Distribution and legal hygiene](#h-distribution-and-legal-hygiene) | Kits without game files; credits and checksums | H13 |
| [I Collaboration](#i-collaboration) | Session coordination; a light exchange with OpenTM2 | H12 |
| [J Optional adoption of OpenTM2](#j-optional-adoption-of-opentm2) | A cheap, safe test of whether OpenTM2 should take any part | H09, H10, H11 |
| [K Match modes, rules and players](#k-match-modes-rules-and-players) | New match types, retail-bug fixes, more cars, player extras | H14 |
| [L Audio and music](#l-audio-and-music) | Music without the CD, separate volumes, sound packs | H15 |

At the end: [where each roadmap item lives](#where-each-roadmap-item-lives) and the [sources](#sources).

Two workstreams carry the others: **A** turns OpenTM2's knowledge into verified PC addresses, and **G** gives the
tests that prove each build. The owner's decisions (**0**) gate the decomp survey, the patch-based kits, the OpenTM2
trials and all audio work.

```mermaid
flowchart TD
    OD["0 Owner decisions"]
    A["A Knowledge and the decomp"]
    G["G Testing and QA"]
    B["B AI and difficulty"]
    C["C Levels and arenas"]
    D["D Cars and models"]
    E["E Rendering and FX"]
    F["F Online"]
    K["K Match modes and players"]
    L["L Audio and music"]
    H["H Distribution and legal hygiene"]
    I["I Collaboration"]
    J["J Optional adoption of OpenTM2"]

    OD --> A & H & J & L
    A --> B & C & D & E & F & K & L
    G --> B & E & F & K
    C -- "route facts, study sheets" --> B
    B -- "fire-timer fix" --> C
    D -- "stats table" --> B
    D -- "car types, texture room" --> K
    H -- "kits without a game exe" --> I
    I -- "decomp access" --> A
    F -- "two-PC result" --> J
    J -- "hands-on verdict" --> F
```

**What can start now, and what waits:**

| Phase | Starts now? | Waits on |
|---|---|---|
| A.1 address map, A.6 inventory, A.7 upstream watch | yes (static) | nothing |
| G.1 guards, G.2 diagnostics, G.3 test cheats | yes | nothing |
| H.1 kit audit, H.3 licences, I.1 Session B | yes | nothing |
| A.4 verification reader, then the reads in B.1, C.2, D.1, E.1, F.1, K.1 | yes, on the owner's PC | the test lock |
| B.2 OPPONENT AI fix | after its first step, a count read in game | A.4 |
| C.1 level study | yes, on the owner's PC | nothing (the files stay local) |
| E.2 car flicker, E.3 seam tests | the static steps, yes | A.4 for their reads |
| C.3 prototype levels | no | C.1, C.2, OD24 |
| G.4 deterministic test mode | no | G.1, OD23, A.5 target 8 (the input read) |
| A.2 decomp survey | no | OD3 |
| A.3 stock-exe recheck | no | OD20 |
| A.8 file tools, the texture catalogue in E.4 | no | OD6 |
| H.2 patch kits, then I.2 the message | no | OD9, OD20 and H.1, then OD10 |
| J.1 hands-on evening | no | OD4, OD5 |
| All of L | no | OD12 |

**A first month, in order of payoff** (it follows the strategy's [plan](STRATEGY.md#recommendation-and-plan)):

1. The owner answers OD1-OD3, OD9 and OD12, the decisions with the most phases behind them.
2. AI: A.4 → B.1 → B.2 (N4) → B.3 → OD14 → B.5 stage 1.
3. Levels: C.1 → C.2 → B.4 → C.3.
4. Online: F.1 → OD21 → F.2 → F.3.
5. Hygiene: H.1 → H.2 → I.2.
6. Alongside: G.1-G.3 and E.1.

## How to read these checklists

- **Phase IDs** are a workstream letter, a dot and a number: `B.2` is phase 2 of workstream B. Roadmap items keep
  their own IDs without a dot, so `F.1` (a phase) and `F1` (host migration) are different things. ROADMAP_MAPPING's
  labels for features already built (B1-B10) are written "built area B6". Roadmap IDs link to their section in
  [ROADMAP_MAPPING.md](ROADMAP_MAPPING.md).
- **Needs** names what must be finished first: phases, owner decisions (`OD1`-`OD26`, in
  [workstream 0](#0-decisions-for-the-owner)) or things only the owner has. "(needs X.n)" after one item is that
  item's own dependency.
- **Done when** is the acceptance test. A phase is done only when every point holds and its result is written down:
  in the [address map](rosetta/README.md#address-map), the handoff's progress log or the release notes.
- **Effort** uses the [roadmap mapping's scale](ROADMAP_MAPPING.md#how-to-read-this-document): S is one or two builds,
  M a few builds, L a build chain of a week or more, XL open-ended. A build takes about 2-2.5 hours when it passes
  first time. Desk research is counted in sessions.
- **Kinds of check:** *(static)* is desk work on a copy of the exe with the [rosetta tools](rosetta/tools/README.md);
  *(in game)* is a read-only memory read or screenshot by the owner's scripted test kit; *(two PCs)* needs both online
  PCs.
- **Addresses** come from the x97n test-kit exe, the mod build the pilots disassembled. They are static findings, not
  yet verified in game. The mod moved some arrays and rewrote about 1,045 operands, so "stock" values need a stock
  1997 exe ([A.3](#a3-recheck-on-a-stock-1997-exe)).

**Terms used below:**

| Term | Meaning |
|---|---|
| Pilot | A desk check that looked for OpenTM2's PlayStation facts in the PC exe ([rosetta/](rosetta/README.md)); cited as pilot 01-09 and their findings F1, F2 ... |
| Decomp | TM2-Decomp, the OpenTM2 author's C rewrite of the PlayStation game, which compiles back to the original bytes for 1947 of its 1948 functions. OpenTM2's release build uses it. It is not in the archives. |
| Hook, code cave, immediate | A hook redirects code into the mod's own code; a code cave is spare space for that code; an immediate is a number written inside an instruction. |
| Base car | A stock car whose stats, special and sounds an added car borrows. The mod and OpenTM2 both add cars this way. |
| ORIGINAL row | The mod's rule: every change sits behind an in-game option whose ORIGINAL setting restores today's behaviour exactly. |
| Ordering table | The game's list of 4096 depth slots. Polygons go into a slot by depth and are drawn far to near ("painter's order"). |
| Depth buffer (Z-buffer) | A depth value kept per pixel, so near surfaces hide far ones whatever the draw order. |
| Deterministic | The same inputs always give the same game. |
| State hash | A checksum of the game state (here FNV-1a, a simple fast hash), compared between runs or PCs. |
| Negative control | A deliberate fault that a check must catch, to prove the check works. |
| `TERRAIN` files | Each arena's `.PTS` route points, `.GRP` sections and `.RMP` surfaces, the same on the PlayStation and the PC. |
| MCI | The Windows multimedia interface; the PC exe plays CD music and movies through it. |
| Hor+ | A wider view to the sides at the same height, instead of a stretched picture. |

## Rules for every phase

- **A Rosetta step in every spec.** Before a build relies on an OpenTM2 or decomp fact, find it in the PC exe, prove
  it from the instructions, and confirm it with a read in game ([method](rosetta/README.md#method)). Addresses never
  transfer from the PlayStation; data layouts and constants usually do. Check each time value: the special recharge
  counts 60 Hz ticks, three times OpenTM2's number; the mood times and the 300-tick freeze, already in ticks, keep
  theirs; projectile life, bullet life, the gun cooldown and the Los Angeles quake time count PC frames
  ([GAME_KNOWLEDGE](GAME_KNOWLEDGE.md) section 2).
- **The build chain stays as it is:** spec, build twice, two reviews, scripted game test, release. Roadmap [F8] keeps
  these rules; [G.1](#g1-guards-for-the-test-rules-f8) adds guards.
- **ORIGINAL on every row.** Visual rows stay local online. Rules that change the game must be the same on both PCs
  online.
- **The test kit only reads.** It writes only documented DEBUG bytes, and it never types into a game window while
  the owner plays (the OWNER PLAYING test lock).
- **Record what is verified.** Each address goes into the [address map](rosetta/README.md#address-map) with the exe it
  was found in. Mark it "verified in game" only after a kit check.
- **Follow the handoff [protocol](handoffs/README.md#protocol) and
  [rules](handoffs/README.md#rules-for-every-handoff).** This repository is public: no personal details, no game
  files, no game-derived dumps (keep `TERRAIN`, sound-bank, image and memory dumps local). Credit OpenTM2 ("from
  OpenTM2 by Tokatta007, MIT"). Nothing outward-facing happens without the owner.

## 0. Decisions for the owner

**Goal:** get the owner's answers that unblock or redirect the other workstreams, and log each one.

- **Sources:** [QUESTIONS.md](QUESTIONS.md), the [strategy's decision points](STRATEGY.md#decision-points-for-the-owner)
  and the open questions of the subsystem notes.
- **Where answers go:** the [answers log](QUESTIONS.md#answers-log), and the progress log of each handoff the answer
  unblocks.

| ID | Decision (source) | Options and recommendation | Unblocks | When |
|---|---|---|---|---|
| OD1 | The direction (QUESTIONS C1). It also covers what matters more: the 1997 PC version itself or the best game to play with friends, and whether online stays between two players (STRATEGY questions 3, 4) | A keep patching, B adopt OpenTM2, C hybrid, D collaborate. **Recommended:** A now, a light D after H.2, C-online after J.1, B only on the strategy's [triggers](STRATEGY.md#triggers-to-reconsider-option-b) | J.4, J.5, the scope of I | now |
| OD2 | The next build chain (QUESTIONS C2; roadmap [N3]) | N13 AI difficulty (B), N18 level study (C), N12 two-PC test (F), graphics (E). **Recommended:** N13 or N18; both start from located code. Keep chain 7's order (OPPONENT AI fix, RADAR rows, COLOUR FEATURES), which is also the order of preparation | the order of B, C, E, F | now |
| OD3 | Attach TM2-Decomp and PSY-Z read-only (QUESTIONS C3) | Yes or no. **Recommended:** yes: add the repositories to a session, or allow the `add_repo` tool | A.2, and the open questions in B.1, D.2 | now |
| OD4 | The PlayStation USA disc (SCUS-94306) as `.cue` + `.bin` for the owner, and for the friend; and one evening with OpenTM2, which means downloading and running it (QUESTIONS B1; STRATEGY decision 2) | A fact, then yes or not now. **Recommended:** one evening, if the disc is available | J.1-J.4, the PlayStation side of A.8, C.1's optional probe, E.4's smoke trace, K.3's team paint, L.5 | now |
| OD5 | Which PC is the main development and test PC (QUESTIONS B2)? | A fact | where J.1 and the kit run | now |
| OD6 | May sessions run OpenTM2's Python tools on the owner's files (QUESTIONS A3)? | In a cloud sandbox on files the owner provides; only on the owner's PC; or no. No recommendation recorded. The tools are the image extractor (`tools/disc/`) and the route tools (`tools/routes/`) | A.8, the texture catalogue in E.4, C.1's sprite list, J.3, L.5 | before A.8 |
| OD7 | Keep copies of the archives (QUESTIONS A1)? | **Recommended:** no; re-download by tag and check the hashes in [ARCHIVE_INVENTORY.md](ARCHIVE_INVENTORY.md) | H.4 | any time |
| OD8 | Do the research notes stay public (QUESTIONS A2)? | All public (today), all private, or split | H.4 | any time |
| OD9 | Ship test kits as a patch, not a modified exe (QUESTIONS D2; STRATEGY decision 4) | **Recommended:** yes, from the next kit | H.2, then I.2 | before any contact (OD10) |
| OD10 | Contact the OpenTM2 author, and what may be shared (QUESTIONS D1; STRATEGY question 6) | **Recommended:** a session drafts a message after H.2; the owner sends it or not | I.2, I.3 | after OD9 |
| OD11 | The online path (QUESTIONS D3; STRATEGY decision 3) | DirectPlay over a VPN, OpenTM2 online, or both. **Recommended:** run the two-PC DirectPlay test (F.2) first, then compare after J.1 | J.2; the depth of F.4-F.7 | after F.2 and J.1 |
| OD12 | Is audio or music work wanted (QUESTIONS E1)? | An offer, not a roadmap item | all of L | any time |
| OD13 | What is the x97n respawn hook (QUESTIONS E2: `0x458758` → `0xE16DC0`, option byte `0x129CA41`)? | A DEBUG row, an experiment, or something else; may K.2 build on it? | K.1, K.2 | before K.2 |
| OD14 | The AI DIFFICULTY 1-10 curve and row (handoff H02) | After B.3's specification: which levers each step moves and how hard 1 and 10 should feel; where the row lives (the OPPONENT AI page or OPTIONS beside DIFFICULTY); whether the top steps may change the computer cars' weapon rules; whether the levels-past-8 fix (B.4) gets its own row | B.5 | after B.3 |
| OD15 | How imported cars enter the game (roadmap [D9]); then, per car, its base car and the modes it appears in (H05) | Base-car extended cars, replacing stock cars, or a true 16th car type (XL). **Recommended:** base-car extended cars | D.3, D.7, K.6 | before D.3 |
| OD16 | The music route, if OD12 is yes | Route A, a `winmm` wrapper DLL (no exe change), or route B, hooks in the exe. **Suggested:** start with route A ([FEATURE_GAPS](FEATURE_GAPS.md#4-priorities-value-x-effort) rank 5) | L.2 | before L.2 |
| OD17 | Any online infrastructure beyond the VPN: a server list, a relay, stats; who hosts and pays ([note 13](subsystems/13-master-server-ranked.md) question 1)? | None (VPN only), a list server, or a relay. **Suggested:** decide after F.2 and J.2 | F.7's server items | after F.2 |
| OD18 | Which retail-bug fixes and balance rules become rows, and how they behave online ([note 10](subsystems/10-vplus-fixes-balance-ai.md) task 12) | Each with ORIGINAL; online, either locked or set by the host for both PCs | K.4 | before K.4 |
| OD19 | Is local play for 3-4 players a goal ([FEATURE_GAPS](FEATURE_GAPS.md#4-priorities-value-x-effort) rank 20)? | Yes or no | K.7 | any time |
| OD20 | Provide an unmodified 1997 `TM2.EXE` on the owner's PC (never committed), and say which version it is (OpenTM2 names 1.0.3; STRATEGY question 8) | A fact | A.3, the validation hashes in H.2 | soon |
| OD21 | The date and build of the two-PC test (roadmap [N12]) | Both PCs need the same full kit | F.2 | when F.1 is done |
| OD22 | If work ever moves to OpenTM2: contribute upstream or keep a fork (STRATEGY decision 7) | **Recommended:** upstream: OpenTM2 matches online players by a hash of the exact exe, so a fork meets only itself | J.5 | only with B or C-split |
| OD23 | Approve the test mode's switch and its documented DEBUG bytes or INI keys, and any change to the test rules (handoff H08) | Yes, with changes, or no | G.4, G.5 | before G.4's build |
| OD24 | How prototype levels enter the game (handoff H04) | (a) the lab levels as they are, (b) counts and starts from a file, (c) a level-getter wrapper, (d) OpenTM2 arena mods. **Recommended (H04):** (a) for the first test route, then (b) and (c) before any AI test on a lab level | C.3 | before C.3 |
| OD25 | Do TM1's own game files exist, for the TM1 levels the study names (handoff H04)? | A fact | the TM1 part of C.1 | before C.1's TM1 part |
| OD26 | Which rendering items to pursue after H06's decision table: a full depth buffer, an HD texture loader, a render size beyond 640x480, menus as frames (handoff H06) | Per item | E.5's stage 2, E.7 | after E.5's stage 1 |

**Done when:** each answer is in the [answers log](QUESTIONS.md#answers-log) with its date, and every phase that waited
on it has been started, re-planned or dropped.

## A. Knowledge extraction and the decomp

**Goal:** turn OpenTM2 and the decomp into verified, located facts about the 1997 PC exe, so every build starts from a
proven patch point.

- **Roadmap:** every exe item, above all [N4], [N5], [N13], [N16], [N17], [N18], [D2], [D9], [D11], [F2], [F4].
- **Handoffs:** [H01](handoffs/H01-decomp-and-psyz-survey.md) (the decomp and PSY-Z),
  [H03](handoffs/H03-ps1-pc-rosetta-stone.md) (the Rosetta stone).
- **Who:** cloud sessions for static work; Session A and the kit on the owner's PC for reads in game.
- **Key sources:** [rosetta/README.md](rosetta/README.md), [GAME_KNOWLEDGE.md](GAME_KNOWLEDGE.md) section 16.

### A.1 Keep the address map and the method in shape

Needs: nothing. Effort: one or two sessions (static).

- [ ] Bring the [address map](rosetta/README.md#address-map) level with the pilots:
  - [ ] add the rows each pilot's next steps ask for that are still missing (pilot 02 F1, F2, F5-F10, F13, F14;
        pilot 04 F1-F15; pilot 05 F2, F4-F8, F13, F14, F18; pilot 09 F1-F6, F10-F16; the verified rows of pilots
        06-08);
  - [ ] fix the table "Addresses the test kit already used": [pilot 08](rosetta/08-players-cars-and-match-rules.md) F9
        identifies `0x520E94` (the in-match flag) and `0x58A944` (the tick total), which the table still calls
        unidentified.
- [ ] Start a symbol table, one per exe version, next to the address map: PC address, PlayStation address or field,
      PlayStation name, exe and its MD5, evidence, confidence, verified in game (yes or no).
- [ ] Add a raw-address lint to the build chain: it flags every hard-coded address in the mod's patch sources that is
      not in the symbol table.
- [ ] Add a "Rosetta step" section to the spec template: the OpenTM2 or decomp source (`path:line`), the PC address,
      the proving instructions, and the read in game that confirms it.
- [ ] Keep the table below current, so no session redoes answered work.

**Done when:** every row the pilots asked for is in the map or marked pending; the symbol table holds the same rows;
the spec template has the Rosetta section.

**Subsystem-note tasks that the pilots already answered (do not redo):**

| Task in the subsystem notes | Answer | Source |
|---|---|---|
| Find the PC AI functions: movement update, mood, fire decision, update gate, car damage (notes 01, 02, 10) | Movement `0x422E08`; mood roll inline at `0x42332D`; fire roll in weaponTick `0x43E6E0`; gate inline at `0x45916F`; car damage `0x4210E4` | pilots 02, 03 |
| Probe the PlayStation strides `0x814`/`0x854` and offsets in the PC process (notes 02, 03, 04, 06, 11) | PC records are `0x898` bytes (players, `0x5030A8`) and `0x880` (computer cars, `0xE2110C` in x97n); stats at `+0x138` / `+0x4EC` | pilots 01, 02, 08 |
| Search for the view-mode table and the 4800 far value (note 04) | Neither exists in the PC exe | pilot 05 F15, pilot 07 F16 |
| Find the bucket sort; check for a Z-buffer (notes 04, 05) | Tables `0x510E70` and `0x518E80`, slot function `0x48F798`; no Z surface, Z states off | pilot 07 |
| Lower the car meshes' shift (note 05) | Do not: on the PC the shift also moves the near and far planes; scale the key instead | pilot 07 |
| Check for an AI throttle that follows visibility (notes 01, 03, 12) | None: every live computer car updates each frame | pilot 02 F13, pilot 05 F16 |
| Find the random animation steppers (note 04) | The scene walk `0x4A0E20` draws `rand()` at `0x4A0B2B` and `0x4A0BBF` | pilot 05 F17 |
| Find the difficulty byte, the settings block, the human count (notes 08, 09, 14) | `0x624ED0` (settings `0x624EA8` `+0x28`); humans `+1`, opponents `+2`, cars `+5`/`+0xD`, level `+0x1F` | pilot 02 F1, pilot 06 F10, pilot 08 F10 |
| Find the password code and the difficulty setter (note 08) | Password encoder `0x4777A0`; setDifficulty `0x45B370` | pilot 06 F20, pilot 02 F3 |
| Find the killer byte and carDestroyed (notes 09, 14) | Stats `+7`; `0x45A39C` | pilot 08 F5, F6 |
| Locate the radar plot routine and its colours (notes 03, 04, 09, 10) | Plotter `0x436A40`; colour switch `0x436CB1` | pilot 05 F4, F5 |
| Find the route-following functions (note 11) | The route walk `0x4334C8` | pilot 04 F6 |
| Read the stats switch; map the mod guide's stat keys (notes 15, 17) | `0x43846C`; 23 of 24 fields at OpenTM2's offsets | pilot 01 |
| Map the level loader; check for route data (notes 15, 17) | arenaSetup `0x4576A8`; the same `TERRAIN` files, 33 loaders | pilot 04 F1, F2 |
| Find the HP field (note 14 guessed `+0xA4`) | Stats `+0xA0`: player `+0x1D8`, computer car `+0x58C` | pilot 02 F9, pilot 05 F2 |
| Decode the TPC header and the DPC relocation (note 07 questions 1 and 3, note 15) | "TCPM" and "DCPM", version `0x43`; count or base at `+0xC`; models rebased in place by `0x4502B0` | pilot 06 F6, F7 |

### A.2 Survey TM2-Decomp and PSY-Z (H01)

Needs: OD3. Effort: two to four sessions (desk).

- [ ] Attach both repositories read-only, as untrusted data: a new empty folder, nothing built or run. Record the
      commit hashes.
- [ ] Inventory the decomp's `docs/`, `src/semantic/`, `include/semantic/` and `config/US/`, and record its licence
      (unknown today).
- [ ] Read these and record every fact that bears on the PC, with a decomp `path:line`:
  - [ ] `CAR_STATS.md` and `CAR_PROFILES.md`: stats `+0x02`, `+0x0E`, `+0x2A`, `+0x34`, `+0x44`, `+0x5E`, `+0x6A`,
        `+0x6E` and `+0xD4`-`+0xE0`; the acceleration offset (`+0xA8` on the PC, `+0xAC` in OpenTM2).
  - [ ] The AI: `AI_VS_AI.md`, `AI_LIVES.md`, and the C of `aiCarShouldUpdate`, `weaponFindTargetAhead`/`Behind`, the
        mood code and the pack director.
  - [ ] `D/round_reset.c:74` (the fire-interval base: 300 on the PC, 80 in OpenTM2), `D/ai_route_nodes.c:45` and
        `D/ai_steps.c:526,747-771,1451` (the 75/120/140 percent table, the dead compares, the level-3 and level-8
        rules).
  - [ ] `RAND_CALLERS.md` and `MAIN_LOOP.md`: every simulation write made from drawing code (for F.1 and G.4).
  - [ ] `RETAIL_BUGS.md`, `GAME_EVENTS.md` and `PORTRAIT_UNLOCKS.md`: candidates for K.4, and hook points for B.6 once
        mapped to PC addresses.
  - [ ] `SURVIVAL.md`, `SIXTEEN_CARS.md`, `TEAM_COLORS.md`, `FOUR_PLAYERS.md`, `ARENA_SWITCHES.md`, `COOP_LIVES.md`:
        inputs for K.
  - [ ] The model and texture format documents, for D.4.
  - [ ] The rollback document, with OpenTM2's `docs/HARDENING.md` sections 3-4: the full list of determinism hazards
        (for G.4).
- [ ] Settle Holland's teleporter landing height (544 on the PC, 520 in OpenTM2's `tools/mods/clone_arena.py:24`) if
      the decomp has it.
- [ ] PSY-Z: read patches `psyz-17` to `psyz-33`, above all 24 (depth behind the eye), 26 (vertex ring), 29 (smooth
      present scale) and 30 (overlay blend), for E.5 and E.6.

**Done when:** each question above has an answer with its decomp source, or is marked "not in the decomp"; the H01
log lists what was read; no decomp source is copied into this repository (facts and references only).

### A.3 Recheck on a stock 1997 exe

Needs: OD20. Effort: one or two sessions (static).

- [ ] Record the stock exe's size, MD5, SHA-256 and version. Keep the exe on the owner's PC.
- [ ] Re-run each pilot's scripts on it and diff the output with x97n. Start with `carstats.py` (all 15 cases), and
      run it on the newest mod exe too, to prove no build patched the stats switch.
- [ ] Read the stock values the mod overwrote ([pilot 06](rosetta/06-car-slots-and-car-files.md) next steps): the
      model buffer at `0x4753B5` (expect `B9 18 60 62 00`); the operands at `0x4583F7`, `0x4583DC`, `0x4583EA`,
      `0x45761B` and `0x496FFB` (the stock computer-car tables and texture table); the opponent divisor `0x477751`;
      the per-level table `0x474DDC`-`0x474E0B`; the Sweet Tooth jumps `0x477681` and `0x477718`; the code strings
      `0x4E22BB` and `0x4E22D0`.
- [ ] Confirm the stock computer-car array (9 records in `0x5075E8`-`0x50C2AF`), the target array at `0x502FB4`, the
      lives array and the DirectPlay session flags (`dwFlags` 0x44)
      ([pilot 08](rosetta/08-players-cars-and-match-rules.md)).
- [ ] Recheck the code the pilots call stock only by its layout: the far-view skip `0x43CDF8`-`0x43CE04`, the AI gate
      `0x45916F`-`0x45918C`, the empty `0x452D28`, the radar's range check `0x436AD1`-`0x436AF6` and reset `0x4367C5`,
      the five CD search loops and the movie wrapper `0x4751DC`, the packet-buffer set-up `0x46CC01`-`0x46CC3D`, and
      any caller of the table-B setter `0x46CBAC`.
- [ ] Read the three 14-byte level-name slots and the level-9 entry of the level switch
      ([pilot 04](rosetta/04-levels-and-routes.md)).

**Done when:** every address-map row says "same in stock", "differs (stock value ...)" or "moved by the mod", and each
"stock by its layout" claim is confirmed or corrected.

### A.4 The in-game verification pass

Needs: the owner's PC with the test kit. Effort: S per scenario set.

- [ ] Add a read-only reader to the kit: for each scenario, a named list of addresses and types, sampled at set frames,
      written to a CSV next to the screenshots. It never writes game memory.
- [ ] Run the shared reads first:
  - [ ] the settings block `0x624EA8`-`0x624ED0` in the menu and in a match (mode `+0`, humans `+1`, opponents `+2`,
        level `+0x1F`, difficulty `+0x28`);
  - [ ] the record arrays: players from `0x5030A8` (`0x898` apart), computer cars from `0xE2110C` (`0x880` apart),
        the counts `0x5075E0` and `0x50C2B0`;
  - [ ] the renderer flag `0xC85008` (1 with Direct3D), the Z states `0xC84F94`-`0xC84F9C` (expect 0, 0, 4), the tick
        word `[0x4E8300]` and the frame rate `[0x4E8304]`.
- [ ] Give each workstream's reads to its first phase (B.1, C.2, D.1, E.1, F.1, K.1, L.1) and merge every result into
      the address map.

**Done when:** the shared reads match the pilots or the differences are recorded, and the reader serves the other
phases.

### A.5 New pilots and open leads

Needs: A.1. Effort: one session per pilot (static), plus reads.

Nine targets no pilot has covered ([GAME_KNOWLEDGE](GAME_KNOWLEDGE.md#16-cross-referencing-to-the-1997-pc-exe)
section 16). Run them in the order of the phase that needs them first:

| # | Target | Feeds | Start from in the PC exe |
|---|---|---|---|
| 1 | Effect sprites: fire, smoke, explosions, the screen flash | E.4 (N6-N10) | a 48-byte stride with a bound of 150, a 512 clamp; the dispatcher `0x4B67D0`; the bullet and projectile pools nearby |
| 2 | Damage rules: AI-on-AI damage divided by 4, the in-range rule, lava, burning, the wreck range 4320 | B.5, B.6, D.2 | car damage `0x4210E4` and its budget write `0x4214D3` |
| 3 | The game object pool | B.6 (positions), name tags | per-slot pointers `0x503088`, slot objects `0x503048`, the scene walk `0x4A0E20` |
| 4 | Pickups and their respawn | B.6, C.3, K.2 | the object callback `0x44F20C` and its id switch `0x44F86D`; the pickup fire `0x444004` |
| 5 | Field of view and projection | E.6 (Hor+) | scale `[0x9F7818]`/`[0x9F781C]`, centre `[0x9F7810]`/`[0x9F7814]`, the clipper `0x48F59C`, the viewport `0x4B5E50` |
| 6 | Level events and destructibles | B.6 (Los Angeles), B.7, C.1 | the level-event switch `0x46C87E`; Los Angeles' events `0x4116B0` |
| 7 | HUD layout and fonts | E.1 (D2, N1) | the 15 callers of `0x452D28`; colour bytes `0x502818`; palette `0x5025F8`; messages `0x4E68AC` |
| 8 | Controls and the input read | G.4, B.6, K.5 | the strings "InputKeyboardMap" and "InputJoystickMap"; `DirectInputCreateA`; the mod's player-2 keys `0xE19800` |
| 9 | The car texture budget | D.5 | the texture install `0x496FD8`; the mod's count cap `0x7F0` |

- [ ] Write each pilot in the usual shape (verdict, findings with address, excerpt and confidence, not found, roadmap
      meaning, next steps), and have an independent agent re-derive its findings.
- [ ] Close the open leads, or re-file each with what was searched:
  - [ ] the AI's aimed shots (readers of the target table `0xE200F4`: `0x45AFD5`, `0x45B00F`, `0x45C66B`) and the
        pack director;
  - [ ] the Easy-to-Medium change whose message (`0x46EDF4`) is followed by no write to `0x624ED0`;
  - [ ] how many computer cars fit (loops bounded by `[0x50C2B0]` or `[0x624EAA]`), and what the car-pair tables hold
        (35 references in `0x459BEE`-`0x45C21D`);
  - [ ] the Endurance respawn (the re-deal at `0x45A1DE`) and whether network players share a random seed;
  - [ ] the GRP header, the RMP heights and the "extra" value (`0x42C098`);
  - [ ] the power missile's 15, the burn time (flag set at `0x4128BE`), the boomerang's catch test and the unread
        special cases (`0x44111A`, `0x4418B2`, `0x441CD1`, `0x4421A6`);
  - [ ] whether `0x4446B4`, `0x4485E4` and `0x448990` are ever called (if `0x4446B4` runs, its splash call skips the
        mod's tag wrapper);
  - [ ] where the HUD is drawn in a match (`0x41321C`, `0x45052C`, `0x489D20`), which E.5 needs.

**Done when:** each target has a re-derived pilot in [rosetta/](rosetta/README.md), and each lead is settled or
re-filed.

### A.6 A PC-exe inventory

Needs: nothing. Effort: one or two sessions (static).

- [ ] Inventory the exe with a static tool (Ghidra headless or similar; nothing is run): functions, call graph, jump
      tables, imports (DirectDraw, Direct3D, DirectPlay, DirectSound, DirectInput, WinMM), and the callers of `rand`
      (`0x4899C2`) and of the clock (`0x493038`).
- [ ] Write it as JSON shaped like OpenTM2's `docs/recomp_inventory.json` (functions, jump tables, callbacks, sources
      of time and randomness), with the mod's sections marked.

**Done when:** the JSON lists the pilots' functions at their addresses and the 418 direct `rand` calls of
[pilot 05](rosetta/05-radar-views-hud.md) F1, and holds names and addresses only, no code bytes.

### A.7 Follow upstream

Needs: a new OpenTM2 release. Effort: S per release.

- [ ] Check any download against the SHA-256 in [ARCHIVE_INVENTORY.md](ARCHIVE_INVENTORY.md), or record the new
      release's hash before analysing it.
- [ ] Re-run the release-binary pipeline of [note 17](subsystems/17-windows-release-binary.md): export
      `rc_port_symbols`, `rc_port_functions` and `rc_addrmap` to TSV (names and addresses only), recover the four
      LTO-folded constants with capstone, and diff symbols, address map and port names against v1.1.11.
- [ ] Before a build relies on an OpenTM2 fact from these notes, recheck it in the newest release: upstream shipped
      23 versions in 15 days.

**Done when:** a dated diff note lists the changes that bear on the PC mod.

### A.8 Reuse OpenTM2's file tools on the owner's files

Needs: OD6. Effort: one or two sessions.

- [ ] Review `tools/disc/cdimage.py`, `tim.py`, `pcx.py` and `extract_images.py`; copy them into the mod's tools with
      their MIT notice; run `python -I extract_images.py --pc <install> --all --out <scratch>` on the owner's PC.
      Keep the output out of git.
- [ ] Write a TPC dump script for every `LEVELDB`, `CARSDB` and `SHELLDB*` `.TPC`: the header ("TCPM", version
      `0x43`, count at `+0xC`), the entry count from walking the sizes from `0x10`, and a table of TIM flag bit 4
      against bit depth, size, see-through pixels and STP bits, with a hypothesis for bit 4.
- [ ] Confirm each file type's colour order on the owner's files (TPC red-high; stand-alone TIM in the PlayStation's
      order).
- [ ] Build a PlayStation-to-PC texture index per pack, starting from OpenTM2's `src/assets/hd_picks.h` and extending
      it by content (same size or twice the size) (needs OD4).
- [ ] With the PlayStation disc (needs OD4): extract the three 77 x 6-byte glyph tables from `SCUS_943.06` and search
      `TM2.EXE` for them (for E.1).

**Done when:** the scripts are in the mod's tools with credits, their findings are in the research notes, and no
extracted image or dump is committed.

## B. AI and difficulty

**Goal:** make the computer drivers controllable and measurably harder: OPPONENT AI rows that really stop the AI, a
confirmed map of the difficulty system, and an AI DIFFICULTY 1-10 option tuned with a scripted bot.

- **Roadmap:** [N3] (chain order), [N4], [N13], [N14], [N15], [F2]; [N16] with
  [D.2](#d2-stats-guns-and-specials-from-a-table-n16-d8).
- **Handoffs:** [H02](handoffs/H02-ai-difficulty-system.md); [H10](handoffs/H10-ai-playtest-bot-on-opentm2.md) for
  playtests on OpenTM2 (J.3).
- **Who:** Session A (exe and research); the owner for OD14.
- **Key sources:** [pilot 02](rosetta/02-ai-and-difficulty.md), [pilot 01](rosetta/01-car-stats.md),
  [pilot 03](rosetta/03-weapons-and-specials.md).
- **Worth knowing:** the PC exe updates every live computer car each frame; it has no "can't be seen" throttle
  (pilot 02 F13). Network matches have no computer cars at all (pilot 08 F15), so AI rows do not touch online play.

### B.1 Confirm the difficulty system in game (N13)

Needs: A.4. Effort: one kit session and a write-up.

- [ ] Read `0x624ED0` and `0x502F98` at each difficulty, in the menu and in a match, in a Challenge Match (mode 3) and
      in a tournament (mode 1). Expect 0, 1 and 2 in both. The kit's `start_match.ps1` already logs part of this.
- [ ] Read the level byte `0x624EC7` on each arena: 1-8, and 10-12 on the secret arenas.
- [ ] Read the performance percent: word `0xE2110C + i*0x880 + 0x4EC + 0x76` for each computer car (75, 120 or 140
      by difficulty), and `0x5030A8 + 0x138 + 0x76` for the player (100).
- [ ] Read the fire interval, dword `0x4FFED8`: expect `(300 - 4*level) >> difficulty`, for example 148 on Medium on
      level 1.
- [ ] Read the fire chance, byte `rec+0x83E`, for each computer car against pilot 02 F5 (Sweet Tooth, Minion and Dark
      Tooth: 80 plus bonuses).
- [ ] Read a computer car's weapon block (record `+0x834`): its ammo stuck at 1 and its energy `+0x30` at 3000
      (pilot 03 F4), the refill that B.3 may scale.
- [ ] Log one car's mood `rec+0x01`, clock `+0x10` and time `+0x12` for two minutes: the time should equal one of the
      car's hunt, attack or flee times (pilot 01).
- [ ] Hit one car repeatedly while logging its retaliation budget, word `rec+0x578`: its mood should become 2 once the
      budget goes negative.
- [ ] On Suicide Swamp (level 10), log one car's `rec+0x5B`, `rec+0x86A` and `rec+0x28` for 300 frames. With its
      target beyond 3200, expect the fire byte set about every other frame: the levels-past-8 bug (pilot 02 F7).
- [ ] Settle the fire-interval base (300 against 80) and whether the PlayStation has the percent table (needs A.2).
- [ ] Write the system up as B.3's input: one lever table with the Easy, Medium and Hard values and the addresses.

**Done when:** every read matches pilot 02, or the difference is recorded and explained, and the lever table is in
the H02 deliverable.

### B.2 OPPONENT AI rows that really stop the AI (N4)

Needs: A.4, for the count read that comes first below. Effort: S (one build and the scripted check).

What is known ([pilot 02](rosetta/02-ai-and-difficulty.md) F15): every row except INFIGHTING acts only when the mod's
mode byte `[0xE127C4]` is 3 and the settings mode `[0x624EA8]` is 1 (the 17-byte predicate at `0xE1769A`). In exactly
that set-up the mod's opponent-cap tail `0xE12E5A` writes 0 to the opponents byte `[0x624EAA]` (pilots 06 F13 and 08
F12), and setting the mod's mode byte to 3 also picks lab level 9 (`0xE12A8C`-`0xE12A95`, [N4]). FREEZE ALL is the
only row that skips the whole update (the call at `0x4591B2`); NO ATTACKING and NO DRIVING leave paths open.

- [ ] (in game) Read the computer-car count `[0x50C2B0]` with the mod's mode at 3 in a tournament (settings mode 1).
      A 0 makes the predicate's sense the main bug.
- [ ] Fix the predicate so the rows also act in Challenge Matches and co-op tournaments, or make the mode test
      explicit. The researched 17-byte in-place fix very likely rewrites this test (an inference): compare the two
      before building.
- [ ] NO ATTACKING: clear the fire bytes `rec+0x5B` and `rec+0x5D` right after the update at `0x4591B2` (this covers
      every path), or gate the four timer writes (`0x423A3C`, `0x423D7B`, `0x424C90`, `0x428205`) and the direct
      fire-roll call `0x424C94`.
- [ ] NO DRIVING: gate every path to the driving routine `0x418CF0`, including the direct calls at `0x4221A7` and
      `0x4277E2`; or clear the computer car's control block after the update (its PC offset is still to find; by the
      PlayStation layout it starts near `rec+0x41`).
- [ ] (static) Prove with `ai_callgraph.py --gated` that no direct call bypasses the new gates.

**Done when (in game, in a tournament and in a Challenge Match):** with each row on, for 300 frames the positions
`rec+0x728`-`rec+0x730` stay constant (FREEZE ALL, NO DRIVING) and the fire bytes `rec+0x5B`-`rec+0x5D` stay clear (NO
ATTACKING); with the rows off, play is unchanged.

### B.3 The AI DIFFICULTY 1-10 specification (F2)

Needs: B.1. Effort: one or two sessions (design).

- [ ] Build the specification on pilot 02's
      [lever table](rosetta/02-ai-and-difficulty.md#what-this-means-for-the-roadmap):
      the performance percent, the braking estimate, the fire interval, the fire chance, the fire timers and New
      York's chase chance. Add the personality fields per car (pilot 01) and the computer cars' weapon rules from
      [pilot 03](rosetta/03-weapons-and-specials.md#what-this-means-for-the-roadmap): the ammo and energy refill, the
      cooldown `[0x4FFED8]`, the machine-gun rate and the homing turn.
- [ ] Give each lever's value at each of the ten steps, and show where stock Easy, Medium and Hard fall on the scale.
- [ ] Respect the three cautions:
  - [ ] the route-speed code tests exactly 75, 120 and 140 (`0x43324D`), so a new percent changes that code together
        with setDifficulty `0x45B370` and its getter;
  - [ ] the mood roll is inline at `0x42332D` with no function to hook, so scale the personality fields at set-up
        through the stats tail hook (D.2);
  - [ ] never scale by raising the level: B.4's fix would undo it, and the level also picks the arena. Scale the timer
        constants (8, 180, 120) instead, with a floor above 0.
- [ ] Define the row: its name, ORIGINAL (today's three-step choice) and where the value is stored.
- [ ] **Owner decision OD14:** the curve, where the row lives, and how far the top steps may go.

**Done when:** the specification, with its per-step table, is in the H02 deliverable, and OD14 is logged.

### B.4 Fix the fire timers past level 8

Needs: B.1's Suicide Swamp log. Effort: S.

- [ ] Port OpenTM2's fix as a technique (`src/mods/mod_arena.c:280-285`): while the movement update `0x422E08` runs
      (with its timer copy in `0x427DD8`), the level getter `0x474508` answers 7 for levels past 8. Or patch the three
      timer sites `0x423A11`, `0x423CCC` and `0x428156` with a floor above 0.
- [ ] Put it behind a row whose ORIGINAL keeps the retail behaviour.

**Done when (in game):** on Suicide Swamp and on a lab level, the B.1 log no longer shows the fire byte set every
other frame; a count of computer-car shots per minute on Roof Tops, before and after the fix and against Holland's,
shows the drop; on levels 1-8 the timers read as before.

### B.5 Build AI DIFFICULTY 1-10 in stages (F2)

Needs: B.3, OD14; D.2 for stage 3. Effort: M.

- [ ] Stage 1: the performance percent and the fire chance.
- [ ] Stage 2: the fire interval and the fire timers (scaled constants with a floor).
- [ ] Stage 3: the personality fields (hunt and attack chances, mood times) through the stats table (needs D.2).
- [ ] Stage 4, optional: the computer cars' weapon rules (refill, cooldown, gun rate), one immediate each.
- [ ] After each stage, measure with B.6's bot and rate the steps with OpenSkill, an open rating method for
      multiplayer games: port OpenTM2's `rate()` (`tools/master/ranked_stats.c:177-218`) to a script, and check the
      port against a hand-computed two-player case and a three-team case first.

**Done when:** at each step the B.1 reads return the specification's values, the stock anchors return the stock
values, and the bot's ratings rise with the step.

### B.6 The scripted driver and its metrics (N14)

Needs: A.4; C.1 for route navigation; G.3 helps; G.4 for repeatable runs. Effort: M-L.

- [ ] Log kills from the mod's existing kill-feed hooks (`0x458A67`, `0x45A103`, `0x4595E7`, `0x45A365`; the killer
      at stats `+7`, read by carDestroyed `0x45A39C`) into a ring buffer the kit reads: victim, killer, frame.
- [ ] Optional second version: a ring buffer at the car-damage entry `0x4210E4` (victim, amount, direction, type,
      attacker, return address, frame), for exact damage and attack types.
- [ ] Port OpenTM2's stuck rule into the PowerShell driver (`src/runtime/hle.c:25-33`, `:68-80`): a car that moved
      under 120 units in 45 VBlanks backs out turning for 90, drives on turning for 40, and tries the other side after
      4 tries. Time it by game frames (the tick total `0x58A944`), not the wall clock.
- [ ] Navigate by the arena's route points (C.1).
- [ ] Write one JSON per match in OpenTM2's schema: per car kills, deaths, place, damage, lives; per kill the victim,
      killer, attack and seconds (`src/profile/feats.h:105-113`, `:122-125`); plus damage taken and time alive.
- [ ] Guard the numbers: accept a killer byte only if it changed since that car's last death or matches its last
      hitter (retail never clears it); clamp a wreck's HP at 0; tag falls (they set health to -1 outside the damage
      function) and burning; check whether AI-on-AI damage is quartered (A.5 target 2).
- [ ] Log per computer car: the mood `rec+0x01`, `+0x10`, `+0x12`; health `rec+0x58C`; budget `rec+0x578`; fire
      chance `rec+0x83E`; cooldown `rec+0x85A`; fire bytes `+0x5B`-`+0x5D`; position `+0x728`; target
      `0xE200F4 + 4*i`.
- [ ] Keep the test rules: at most two matches in a row, and the OWNER PLAYING lock.
- [ ] Note in Los Angeles results that its quake finale can be skipped by a retail bug, present on the PC too (K.4).

**Done when:** a scripted series on Los Angeles writes one JSON per match with kills a minute, deaths, damage, win
rate and time to win per enemy faced; with G.4, two runs of the same input give identical metrics.

### B.7 Level guides and a harder AI (N15)

Needs: C.1, B.6. Effort: M.

- [ ] One guide per arena (the 11 with `TERRAIN` files) from one template: C.1's study sheet; pilot 04's facts (counts,
      starts, teleporters, hidden health spot, fall heights, chase byte); pilot 02's level rules (Paris, New York,
      Antarctica, Hong Kong); OpenTM2's hill spots as the named areas (`src/vplus/hill_spots.c:1-12`); its route lessons
      (`docs/SECRET_ROUTES.md`: walled chutes, little run-out at edges, chasing off roofs, the cascade after one car
      falls).
- [ ] Record bot runs per arena (B.6) as the baseline.
- [ ] Try the F2 levers arena by arena, and OpenTM2's AI changes as candidate rows with ORIGINAL: computer cars that
      unjam, and that burn in lava like players ([note 10](subsystems/10-vplus-fixes-balance-ai.md)).

**Done when:** each arena has a guide with baseline bot metrics, and every AI change shows its effect in the bot's
numbers.

## C. Levels and arenas

**Goal:** measure every arena and build test levels the game's AI can drive, starting from the `TERRAIN` route files
the PC exe shares with the PlayStation game.

- **Roadmap:** [N17], [N18], [F5] (the secret arenas); input to [N15].
- **Handoffs:** [H04](handoffs/H04-level-formats-and-structure-study.md).
- **Who:** Session A for the exe and the reads; the offline level renderer for heights and angles.
- **Key sources:** [pilot 04](rosetta/04-levels-and-routes.md), [note 11](subsystems/11-vplus-features-routes-hud.md).

### C.1 The level structure study (N18)

Needs: the owner's PC `TERRAIN` folder (the files and their dumps stay local). Effort: M.

- [ ] Prove the reader on synthetic files first: `terrain_mkfixture.py` and its 44 checks.
- [ ] Run `terrain_dump.py` on all 11 stems (FWY, DISH, ICE, LAVA, PARIS, HKONG, ROOF, DEN, SWAMP, CYB, SROOF), with
      `--points` and `--surfaces` from pilot 04 F1. Commit only counts and the problems it reports.
- [ ] Fix the reader wherever it disagrees with C.2's reads in game.
- [ ] Draw a study sheet per arena: sections, route points, links coloured by lane, starts, teleporters and the hidden
      health spot.
- [ ] Add heights and angles from the mod's offline level renderer; the geometry is in the level model files
      (`LEVELDB\<stem>.DPC`), not in `TERRAIN`. Measure path widths; wall, drop, platform and ramp heights and angles;
      sightlines; pickups and spawns.
- [ ] Sample floor heights on a 200-unit grid with the section lookup (the PC's `0x42CBA8`, re-implemented in
      `terrain_dump.py`).
- [ ] Optional (needs OD6): a per-level sprite list from `extract_images.py` without `--all`.
- [ ] Optional (needs OD4, OD6, J.1): cross-check each arena's extent with OpenTM2's `TM2PC_ARENA_EXTENT=all` probe
      (`src/vplus/fixes.c:1525-1534`).
- [ ] TM1 coverage: TM2 carries only Cyburbia and Roof Tops, plus Jet Moto's Suicide Swamp. Other TM1 levels need
      TM1's own files; plan that part only if they exist (OD25).

**Done when:** every arena has a sheet and a measurement table (committed as summaries only), and the reader agrees
byte for byte with the tables loaded in game (C.2).

### C.2 Confirm the level facts in game

Needs: A.4. Effort: S (one kit session).

- [ ] On each arena read: the level byte `0x624EC7`; the counts `0x4FE1B0`, `0x4FE1AC`, `0x4FB174` and `0x4FB178`; the
      start list `0x4FE1B4` (15 x s16), its used bytes `0x4FE1D2` and count `0x4FE1E1`; the sky `0xA03B64`-`0xA03B6C`.
- [ ] Read the chase byte `0x50C2C4` on Suicide Swamp played after Los Angeles, then after Holland: expect 0, then 1.
- [ ] Copy the loaded route points `0x4FE1E4`, sections `0x4FCA18` (6036 bytes) and surfaces `0x4FB17C` (6300 bytes)
      to local files and compare them byte for byte with the game's files. Never commit them.
- [ ] Holland: the teleporter records `0x502EA0` (expect 544 at `+0x1C`); a computer car through teleporter 0 reads
      `+0x5BC` = 46 and `+0x52C` = 9 (47 and 38 after teleporter 1).
- [ ] Each computer car's route fields `+0x456`, `+0x458`, `+0x45A`, `+0x464` and `+0x470`: the next point is always
      one of the current point's links.
- [ ] Player car 0: position `+0x6E4`-`+0x6EC`, health `+0x1D8` and flag `+0x139` inside Holland's health square
      (x -1168..-1104, y -6200..-6136); the falling flag `+0xB9` on New York's roofs.
- [ ] The level events: Hong Kong with Dark Tooth first (route points 84-95); Paris before and after the tower falls
      (word `0x4F0908` and the link counts); Hong Kong's last two surfaces moving.
- [ ] A lab level: the teleporter records stay inactive (`+0` = 0), with the previous arena's places still in them.

**Done when:** each read matches pilot 04 or the difference is recorded, and the rows are marked "verified in game".

### C.3 Prototype test levels (N17)

Needs: C.1, C.2, OD24; B.4 before any AI test on a lab level. Effort: M for routes; new shapes are C.5.

What exists ([pilot 04](rosetta/04-levels-and-routes.md) F14): the mod's lab levels (level 9 and levels 13-20) load
`TERRAIN\LABn.*` and `LEVELDB\LABn.*` with Holland's sky, chase byte, start list and counts. The mod's code fixes 58
route points and 8 surfaces, and both are read; its section count (7) is never read, because the game uses the GRP's
own count byte at `+0x1790`.

- [ ] Write a generator for a flat test route on Holland's ground in pilot 04's F8 layout, re-implementing OpenTM2's
      method (`tools/routes/cyburbia.py`, `tools/routes/roof_tops.py`; credited): 58 points and 8 surfaces, or first
      make the mod's counts come from the files or an INI, as OpenTM2's `arena.ini` does.
- [ ] Keep Holland's start list valid: its 15 start points (point numbers up to 47) must be safe places, so a route
      needs at least 48 points.
- [ ] Pad the files to 3360, 6036 and 6300 bytes (the loaders copy the full size from a shared buffer), check them with
      `terrain_dump.py`, and load them as `LAB1`.
- [ ] Port OpenTM2's trip simulator with both tie-break variants; every point-to-point trip must arrive for moods 0
      and 1 (moods 2 and 3 are not covered). Validate it on New York first.
- [ ] Before AI tests, make the level getter `0x474508` answer 7 for lab levels, as OpenTM2's mod arena does
      (`src/mods/mod_arena.c:8-10`). The lab loader and the name hooks read the level byte directly, so they keep the
      lab number. Two catches: the teleporters take the level from arenaSetup's own argument, and Holland's level
      event `0x472B74` would then run on lab levels. At least apply B.4.
- [ ] Teleporters: a lab level inherits the previous arena's pads and landings, so use no pad objects or clear the
      records on lab levels.
- [ ] Ramps, platforms and slopes: as RMP surfaces on Holland's geometry first; new shapes need C.5.
- [ ] Optional: replace one level-select card (`LEVELSEL.TPC`, `SHELLDB3\SC-*.PCX` at 344 x 260) in a scratch copy and
      test it.

**Done when (in game):** a computer car drives the generated route on a lab level for 5 minutes without sticking (the
route fields always move to a linked point), the loaded tables equal the files, and the lab level plays Holland's AI
rules (the B.1 fire reads give level 7's values).

### C.4 The secret arenas with computer cars (F5)

Needs: C.1, B.4. Effort: M.

- [ ] Check the PC `SWAMP`, `CYB` and `SROOF` files with `terrain_dump.py`'s section check, for the defects OpenTM2
      found in the shipped files: section byte 6 in every point (`src/vplus/secret_routes.c:1-6`) and Roof Tops' lost
      points.
- [ ] Rebuild the routes with OpenTM2's method as PC files of the same layout (Cyburbia and Roof Tops ship with only
      their start points).
- [ ] Patch the loaders' fixed route-point counts, surface counts and start lists (`0x43CB48`, `0x43CCC0`, `0x43B868`,
      `0x43B8D0`); the section count comes from the file.
- [ ] Check whether the PC lets computer cars play on these arenas at all (not yet checked).
- [ ] Remember they have no chase byte, teleporters, computer-car exits or level events.
- [ ] Check the licence of any route data before shipping it (H.3).

**Done when:** computer cars drive each secret arena for 5 minutes (C.3's trip check), with B.4's fix on, and the
route files' origin and licence are recorded.

### C.5 New arena geometry (later)

Needs: C.3; a model writer (D.4). Effort: L-XL.

- [ ] Start from Holland's model files: change route points and starts first, geometry once a DPC writer exists.
- [ ] Stay inside the limits: 140 route points, 35 sections, 225 surfaces, 15 starts, 3 teleporters, 4 links a point.

**Done when:** one lab level with new geometry loads, draws, and is driven by computer cars.

## D. Cars and models

**Goal:** bring new and prototype vehicles into real matches through the mod's base-car records, with stats, guns and
files driven by data instead of code caves.

- **Roadmap:** [N16], [D7], [D8], [D9], [D10], [F6], [F9]; [F5] (TM1 cars); [built area B8][B8].
- **Handoffs:** [H05](handoffs/H05-car-pipeline-and-new-car-slots.md).
- **Who:** Session A for the exe; Session B for the converters and the Blender templates.
- **Key sources:** [pilot 06](rosetta/06-car-slots-and-car-files.md), [pilot 01](rosetta/01-car-stats.md),
  [pilot 03](rosetta/03-weapons-and-specials.md) F18.
- **Worth knowing:** the mod already adds cars OpenTM2's way, on a base car: car numbers 15-63, 64-byte records at
  `0xE1B000`, and model ids `0x14xx`-`0x1Dxx` remapped to the base type when installed (16 records filled). The stats
  tail hook `0xE11700` copies only a record's armor and top speed (when its flag bit 0 is set).

### D.1 Choose the route and check the existing records

Needs: OD15, A.4. Effort: one kit session.

- [ ] **Owner decision OD15** (base-car extended cars recommended).
- [ ] (static) Map which code reads each field of the 64-byte record (readers `0xE11C20`, `0xE11C40`, `0xE11C60`,
      `0xE11DC0`, `0xE117C0` and the stats hook `0xE11700`), and decode the 16 records with `cars_records.py`.
- [ ] (in game) Record 15 ("Outlaw", flag bit 0 set): its car reads stats `+0x3A` = 110 and `+0x52` = 115 (player
      `+0x138`, computer car `+0x4EC`).
- [ ] (in game) In a match, read the model count `[0x503084]`, the type words `0x503028` (15), the full ids `0xE20300`,
      the human slot types `0x5075B0`, the counts `[0x5075E0]` and `[0x50C2B0]`, and the totals `[0x9F6918]` and
      `[0x9F691C]`.
- [ ] (in game) With one human and the most computer cars (up to 11 on the uncapped level-select path `0x47B8B2`),
      read `[0x624EAA]`, `[0x50C2B0]`, the tables `0xE20094` and `0xE20040`, and the records at
      `0xE2110C + 0x880*j`: how many computer cars a match really holds.

**Done when:** the record field map is in the H05 log, and the reads match pilot 06 or the differences are recorded.

### D.2 Stats, guns and specials from a table (N16, D8)

Needs: D.1. Effort: S for the mechanism (part is built); after it, data changes need no rebuild.

- [ ] Extend the stats tail hook (`0x438547` → `0xE11700`) to copy every stats field from a side table (the 64-byte
      record has no free field), within OpenTM2's safe ranges (`src/mods/mods.c:137-153`; "a mass of 100 doubles a
      human's damage").
- [ ] Cover the machine-gun muzzle offsets `+0xD4`, `+0xD6`, `+0xD8` and the launch height `+0x44`: D8 sets the
      Head-On Thumper's from the table instead of a Thumper-only code cave.
- [ ] Cover the AI personality fields (`+0x7C`-`+0x90`, `+0x24`), for B.5's stage 3.
- [ ] Specials: a new hook at the weapon-block init's shared tail `0x4381BC`, keyed on the car type, sets the recharge
      `+0x2C` (in ticks: three times OpenTM2's frames) and the most specials. Shared cases (Sweet Tooth's is also
      Minion's) make in-place patches risky.
- [ ] For a prototype computer car, also cover its fire-chance base in `0x4102F4`, the melee set `0x45B3FC` if its
      special is short-range, and the type tests in the fire timers (Hammerhead `0x20`) and in the Easy-only Mr. Slam
      branch `0x41A6F9`.
- [ ] A DEBUG page or an INI file changes a test enemy between matches. If an INI, design it after OpenTM2's
      `src/settings.c` (commented defaults, unknown keys ignored, missing sections appended, a version for migration),
      so later rows (N5-N10, F2) can share it.
- [ ] Avoid in-place edits where the compiler reuses registers: Mr. Grimm's pass and Sweet Tooth's `+0x34` are written
      from `BX`, and Roadkill has no case of his own (the default `0x439FA8`).
- [ ] (in game) Before changing them, read a player's weapon block (car `+0x848`: `+0x0E` specials, `+0x0B` most,
      `+0x2C` recharge, `+0x2E` counter, `+0x30` energy; expect Sweet Tooth's 5 and 1080) and stats `+0x44` (car
      `+0x17C`: 44 for Sweet Tooth, 0 for Axel) (pilot 03 next steps).
- [ ] Find each special's launch point (not covered yet; A.5).

**Done when (in game):** a test enemy given Dark Tooth's armor or Twister's speed reads it back at
`rec+0x4EC + offset` (a player at `0x5030A8 + 0x138 + offset`); the Thumper's machine-gun shots leave from the new
offsets in a screenshot; with the table empty, every car reads its stock values.

### D.3 Imported cars as real cars (D9, F6)

Needs: D.1, D.2; files from D.4. Effort: M per car.

- [ ] Per car: its record (code; model id whose low byte is the base type; base type; name; picture), a
      `CARSDB\<code>.DPC` with that model id and a header base `+0xC` matching its pointers, a `CARSDB\<code>.TPC`,
      the CAR INFO picture through record field `+0x30` (hook `0xE11DC0`), and its bit in the roster masks at
      `0xE12BEC` for each mode where it should appear.
- [ ] Close the four gaps that do not follow the record yet: the winner movie (the 14-entry table `0x4E81D0`), the HUD
      name (by type, table `0x4E6870`, unless the mod's `0xE11D00` hook covers it), the password (cars 0-11 only), and
      the line-up and car-select cards (line-up id `0x2329 + car`; car select in D.6).
- [ ] Plan the roster around one car per base per match: the same-car test `0xE117C0` rejects a second car on the
      same base on the local paths. Check the network car picks. The owner picks each car's base and modes (OD15).
- [ ] Before each new batch of cars, read the texture totals in a full match (D.5).
- [ ] TM1 cars (F5) should enter as base-car extended cars too ([F5]'s next steps). Darkside and Crimson Fury are not
      extended cars: they already sit in stock car slots 0 and 7, in place of Hammerhead and Roadkill, with their own
      `DS` and `CF` files on those cars' stats; Hammerhead and Roadkill come back as extended cars 26 and 28 (pilot 06
      F21).

**Done when (in game):** the car appears in the modes its roster bits allow, plays a full match against stock cars,
shows its own picture and name, and keeps the texture totals inside D.5's limits.

### D.4 Car files and the converters (D7, D10, F9)

Needs: nothing for the static parts. Effort: L overall.

- [ ] Read the first `0x20` bytes of one stock `CARSDB` DPC and TPC on the owner's PC: "DCPM" or "TCPM", version
      `0x43`, base `+0xC`, word `+0x10`, table pointer `+0x14`.
- [ ] Port the reading logic of OpenTM2's `santa()` (`src/assets/uibuild.c:2002-2081`, MIT; one billboard model, not
      a full car) into a read-only DPC and TPC tool. Test it on a stock car file, then on `T0.DPC` and `T0.TPC`.
- [ ] Decode the 16 node kinds of the model node walker `0x49EEE0`. List the wheel, gun and special-object node numbers
      of a stock car before importing the Head-On Thumper (an imported model keeps its base car's node numbers).
- [ ] Turn the node kinds into the Blender template's marker list: wheels, machine guns, weapon launch points, turbo,
      billboard and animated parts (F9; D7's turning wheels fold in here).
- [ ] Converter fixes for the Rogue Trip cars (D10): give see-through texels (colour `0x0000`) their neighbours'
      average colour before export, in 4 passes (`src/assets/uibuild.c:2280-2299`); write TPC colours red-high
      (`0RRRRRGGGGGBBBBB`); check the rotor and fan textures' filter flag (texture record `+0x2C`); test whether the PC
      culls back faces for the one-sided fins.
- [ ] Cross-check Session B's converters against these facts (I.1).

**Done when:** the reader parses every node of a stock car file and of `T0.DPC`, with every rebased pointer inside
the file; the node kinds are documented in a pilot; a converted test car loads with clean rotor edges and correct fins.

### D.5 The texture budget (built area B8)

Needs: A.4. Effort: S.

- [ ] In a match with the most cars, read the model total `[0x9F6918]` and the texture total `[0x9F691C]`.
- [ ] Find which limit bites first: the stock texture buffer at `0x74AF98` (very likely 2,800,000 bytes), the mod's
      count check `0x7F0` against `[0xA36C54]` (at `0x12A36E1`), or the texture table the mod moved to `0xE40000`.

**Done when:** the headroom for the next batch of cars is written down in bytes and in textures.

### D.6 Car select and its cards (D10)

Needs: A.4 for the reads. Effort: S-M.

- [ ] (static) Trace the car-select scenes `SHELLDB1\CARSDS`, `AICARSDS` and `CARCARDS` (loaded at `0x47DCDC`,
      `0x480945` and `0x482496`): count the card objects (`0x2329` and up), check whether car select uses
      `0x2329 + car`, and find where it limits the list.
- [ ] (in game) Read the cursor `0x4E8021`, the unlock flags `0x9F6C1C` and `0x9F6C1D`, and the mod's mode byte
      `[0xE127C4]`, which picks the roster mask.

**Done when:** an extended car can show its own card in car select, or the blocker is named.

### D.7 Bigger steps, only on a decision

Needs: OD15 and the owner's interest. Effort: L-XL each.

- [ ] Lift the one-car-per-base rule: give each car its own per-type state (special, sounds, radar colour, the model
      table's type word).
- [ ] A true 16th car type: every list under option (b) in pilot 06's
      [roadmap section](rosetta/06-car-slots-and-car-files.md#what-this-means-for-the-roadmap), and a new code range
      that avoids the mod's ids `0x1400`-`0x1DFF` and the menus' ids from `0x2328`.
- [ ] Data-driven character mods ([FEATURE_GAPS](FEATURE_GAPS.md#4-priorities-value-x-effort) rank 19): a folder per
      car with its name, pictures, model, textures, stat overrides and AI personality on a base car, checked by an
      outside tool.
- [ ] Skins: other looks for a stock car, cycled in car select (hard: a per-car file choice and car-select changes).

**Done when:** each has a written estimate before any build starts.

## E. Rendering and FX

**Goal:** fix the located picture problems (radar colours, front-end text colour, car flicker, the tunnel seam) and
open the way to depth-based effects and in-game widescreen.

- **Roadmap:** [N1], [N5], [N6], [N7], [N8], [N9], [N10], [D1], [D2], [D3], [D5], [D6], [D11]; built areas [B1], [B2],
  [B3], [B4], [B6], [B7]; the owner's picture wishes.
- **Handoffs:** [H06](handoffs/H06-rendering-fixes-transfer.md).
- **Who:** Session A; the owner's FX stack (dgVoodoo2 and ReShade) for the depth and widescreen checks.
- **Key sources:** [pilot 05](rosetta/05-radar-views-hud.md), [pilot 07](rosetta/07-draw-order-and-depth.md),
  [notes 04](subsystems/04-rendering-core.md) and [05](subsystems/05-rendering-patches-late.md).

### E.1 Located quick wins: radar, front-end text, the text bundle (N5, D2, N1, D5, D6)

Needs: A.4. Effort: S per item.

- [ ] (in game) Radar reads: the box bytes `0x4FAA40`-`0x4FAA43` (expect `11 26 05 2A` with the renderer flag set,
      `11 26 05 28` without), the frame bytes `0x4FAA58`-`0x4FAA5B` (expect `24 96 24 28`, with no frame on screen),
      each line's colour at `0x4FAA70 + 16*k` with Mr. Slam, Shadow and Dark Tooth in the arena, and the radar key
      flipping `0x4E685E` between 1 and 0.
- [ ] RADAR rows (N5):
  - [ ] BOX: write record `+4..+6` after the init from the mod's pre-init wrapper `0xE1E980`, or patch the immediates
        at `0x4368B2`, `0x4368C0` and `0x4368CE`.
  - [ ] DOTS: patch the per-type cases, or replace the switch at `0x436CB1` with a mod table. The mod's own radar
        copies the line colour (`0xE1FC7B`), so one change covers both radars.
  - [ ] FRAME: add a draw of record `+0x18`, which the stock code sets up but never sends; ORIGINAL keeps no frame.
        First trace the mod's own radar (`0xE1FA0E`) to see whether it already draws one.
  - [ ] Give Dark Tooth's dot a visible default (stock: black on a dark box). Do not copy OpenTM2's preview colours:
        on the PC Mr. Slam's dot is yellow (200, 200, 0) and the purple (160, 5, 200) is Shadow's.
- [ ] Front-end text colour (D2):
  - [ ] Take screenshots of a front-end menu and of the HUD to see which colours the letters show. The per-font bytes
        `0x502818`-`0x50281F` are written but never read directly, so a read alone cannot tell.
  - [ ] Prototype the palette route on one menu (font palette entries 230-255, written at `0x452A9F`-`0x452D16`; a
        low-confidence lead). Then the call-site route: point the 15 five-byte `call 0x452D28` at a mod function that
        stores the colour, and apply it where the font is drawn (`0x45222C`; font functions `0x4519F0`-`0x452850`).
        Never patch `0x452D28` itself: the font set-up shares its `ret`.
  - [ ] ORIGINAL keeps today's look; a working tint would otherwise apply the menus' requested orange (255, 161, 0).
- [ ] Text bundle (N1): a light letter edge on the game's own font path (each string drawn 4 or 8 times at 1-pixel
      offsets in the edge colour, then the coloured pass: the cheap form of OpenTM2's `dark_edge`,
      `src/ui/options.c:17636-17638`, with the colours swapped); find which font functions in `0x4519F0`-`0x452850` the
      results and shell screens call, and whether the HUD TEXT hook reaches them (shared with D2); keep LIGHT CRT in
      the mod's own CRT code.
- [ ] Hide the 200% TEXT SIZE option, or lock it with a one-line reason; keep AUTO (D6). OpenTM2's HUD size stops at
      150% (`src/settings.c:132-134`).
- [ ] Random names (D5): check each name on the owner's list where the PC's font draws it. OpenTM2 gives the
      PlayStation game's limits, 16 letters on its screens and 15 on the target panel (`docs/MODDING.md:119-121`);
      confirm them on the PC screens first.

**Done when:** screenshot checks show each row's effect, ORIGINAL screenshots equal today's pixel for pixel (G.6), and
both radars show the chosen colours.

### E.2 Car flicker: an exact sort inside each slot (D11)

Needs: nothing for the static steps; A.4 for the reads. Effort: S-M, against the old estimate of about 200 bytes of
code and 128 KB of data.

Why it flickers ([pilot 07](rosetta/07-draw-order-and-depth.md) F4-F10): the PC uses the PlayStation's 4096-slot
ordering table and slot formula (`0x48F798`). A car spans about 25 slots, and parts that share a slot swap order as
the car turns (OpenTM2, `src/vplus/precise.c:17-22`).

- [ ] Record the known flicker cases, in car select and in a match, and check that each is a same-slot swap.
- [ ] (static) Confirm that packet `+0x10` is unused in code-`0x80` packets.
- [ ] (static) Trace the mod's slot code `0x12A8822`, which has its own copy of the slot bands and the `0xFFE` clamp.
      Keep the mod's walk hook at `0x4B6780` and its insert hook at `0x49167C` working.
- [ ] (static) Trace the callers `0x4A1046` and `0x4A118B` back to the mesh entry lists, so the entries' shifts
      (`+0x10`) can be read in game for cars and for the arena.
- [ ] (in game) In a battle, check that the current table `0x4E7C68` is always `0x510E70`. With a car filling the
      screen, read the last key `0x9F7D58`, the scale `0x9F7D14` and the largest z `0x9F7D1C`; snapshot table A's
      heads (`0x58291C`, 16 KB) and count the car's slots against "about 25".
- [ ] Replace the head insert at `0x491677` with one that keeps each slot's list in descending depth. Each packet
      already holds its vertices' depth (`+0x14 + 0x20*i + 8`). Stop at the slot's end marker (`&heads[slot-1]`, or 0
      for slot 0).
- [ ] Add a tie rule for near-equal depths (an epsilon, or insertion order): an exact sort can flip decals, and guns
      over doors, that today's order keeps steady (OpenTM2 added one for its podium scene, `src/runtime/gpu.c:378-386`).
- [ ] Give other packet codes, and meshes with a fixed depth key (flag `0x9F7D48`), a rule such as keeping their
      insertion order.
- [ ] Do not use OpenTM2's shift trick: on the PC a mesh's shift also moves the near and far planes.

**Done when:** a scripted capture (one screenshot per frame, in car select and in a match) shows none of the recorded
swaps; with the row off the order is exactly today's; the frame rate at 240 fps does not drop.

### E.3 The tunnel road seam (D1)

Needs: A.4. Effort: S per test.

What is left ([pilot 07](rosetta/07-draw-order-and-depth.md)): the PlayStation's near-polygon cutting does not exist
on the PC, which clips in 3D. Still possible: the near drop at `0x48F0FF` (a polygon whose largest depth is 1.0
scaled unit or less is dropped), bleeding from bilinear filtering (chosen per texture), gaps between meshes drawn
separately, T-junctions in the level meshes, or the mod's level-8 extra packets.

- [ ] (in game) Read the filter state `0xC84FAC` while the seam is on screen (1 linear, 0 point), and the filter flag
      `+0x2C` of the tunnel textures' records (`0xE40000 + 0x30 * id`).
- [ ] Test build: force point filtering on the tunnel textures. Does the line go?
- [ ] Test build: a magenta clear colour. A crack then shows magenta.
- [ ] Test build: move the camera across the near-drop distance at a tunnel mouth. Does the line change?
- [ ] Fix the cause found: for bleeding, inset the road's texture coordinates by half a texel (OpenTM2's rule); for a
      crack, grow the polygon edges slightly (OpenTM2 grows them 0.3 pixel, patch `psyz-16`) or match the clear
      colour to the road.
- [ ] If the fix must stay in tunnels, the section lookup `0x42CBA8` tells which section a point is in.

**Done when:** one test isolates the cause (the line changes with exactly one variable), and the fix removes the line
at every tunnel mouth where it shows, with ORIGINAL unchanged.

### E.4 FX leads: smoke, trails, car fire, colour features (N6-N10, built areas B1, B2)

Needs: A.5 target 1 for N7 and N9; A.8 (so OD6) for the texture catalogue. Effort: S-M each.

- [ ] SMOKE rows (N8): find the render states set before smoke is drawn (`draw_vtcalls.py` on `SetRenderState`,
      around the dispatcher `0x4B67D0`). Rows: ORIGINAL (additive), DARK (multiply: source ZERO, destination
      INVSRCCOLOR), HALF (half blend with dark texels). Optional (needs OD4, OD6): trace the PlayStation smoke blend
      with OpenTM2's polygon trace (`TM2PC_POLY_TRACE`, `src/runtime/gpu.c:247`).
- [ ] Trails (N9): follow the projectile update from the 13 spawn functions (`0x413F4C`-`0x4146F8`) to its effect
      spawns, by type code (10 fire, 11 homing, 12 power, 14 freeze, 15 napalm); recolour them through the FIRE
      SPRITES path.
- [ ] Car fire (N10): tag each car's fire textures from the image catalogue of the `CARSDB` packs and the `RC_` files
      (A.8); add a DEBUG keep-burning row that holds the burning flag (car `+0xB4`, set at `0x4128BE`); test whether
      INFIGHTING makes burning wrecks vanish early (the PlayStation keeps a computer car's wreck only while its target
      is within 4320, `src/vplus/fixes.c:8418-8422`).
- [ ] COLOUR FEATURES (N6): tag the tunnel lamp, road, scenery-fire and Los Angeles explosion-column textures in the
      catalogue; check whether scenery fire uses the older-format graphics that HUE SWAP skips. Los Angeles' events
      (`0x4116B0`, records `0x4F0420`) are a lead for the column.
- [ ] Fire glow reach (N7): nothing from OpenTM2. If longer reach needs more emitters, locate the effect pool first
      (A.5 target 1).
- [ ] Sky tint (built area B1): test whether the sky meshes are the ones with a fixed depth key (flag `0x9F7D48`); if
      so, a SKY-only tint can follow that flag.
- [ ] Split-screen wall glow (built area B2): set a "view being drawn" byte in the mod's second pass (view 1 is set up
      at `0xE1E100`) and let the wall glow read it. First read, in the mod's two-player mode, the split mode
      `0x520E90` (expect 0) and the highest view index `0xA0413C` (expect 1; 0 in a one-player match).

**Done when:** each row passes its scripted screenshot check with ORIGINAL unchanged, and in split screen the wall
glow lights only its own view.

### E.5 A depth buffer

Needs: A.4; the HUD's draw path (an A.5 lead). Effort: M for cars only, L-XL for full depth.

What exists ([pilot 07](rosetta/07-draw-order-and-depth.md) F2, F3, F13): every Direct3D vertex already carries `sz`
(the view z) and `rhw` (1/z), but no Z surface is created and the Z states are off.

- [ ] Find where the HUD is drawn in a match (`0x41321C`, `0x45052C`, `0x489D20`, `0x4A0E20` or the mod's code), and
      whether it goes through table A.
- [ ] Create a Z surface (`DDSCAPS_ZBUFFER`, `DDSD_ZBUFFERBITDEPTH`) and attach it to the render target before
      `CreateDevice` (`0x4B5E1C`).
- [ ] Turn on `ZENABLE` and `ZWRITEENABLE` (defaults at `0x4B5C34` and `0x4B5C3A`; `ZFUNC` is already `LESSEQUAL`);
      remap `sz` into 0..1 at `0x491511` (for example 1 - 0.1 * `rhw`, from the 0.1 near plane); clear the depth at
      each BeginScene (`0x4B5F94`) and at each view's table walk, the mod's second pass included.
- [ ] Stage 1, cars only: test and write depth for opaque car polygons, test only for see-through ones.
- [ ] Stage 2, everything (needs OD26), by OpenTM2's rules (`docs/RENDER_PLAN.md:298-315`): see-through polygons
      test but do not write; additive effects never write; the sky, backdrops and packets without depth (codes other
      than `0x80`) are drawn in order without the test; a small push per slot keeps decals on their walls (a quarter
      depth unit, `src/runtime/gpu.c:387-392`); shadows get a small pull toward the eye (`src/runtime/gpu.c:350-362`).
- [ ] Draw the HUD and the constant-depth 2D after the 3D, or without the depth test.
- [ ] Test with and without the dgVoodoo2 wrapper the owner plays through.

**Done when:** with the row on, a scripted capture of every arena shows no new sorting faults; with the row off the
picture is exactly today's; after stage 2 a depth-reading test effect shows a real depth image instead of a flat one.

### E.6 In-game widescreen and frame pacing (built area B6, D3)

Needs: A.4; A.5 target 5 helps. Effort: S for the checks; Hor+ was rated L and may be less.

- [ ] Pacing (built area B6): at 60, 120 and 240 fps, read the tick word `[0x4E8300]` and the frame rate
      `[0x4E8304]`, and time a known event. The game speed must not change.
- [ ] Frame-bound timers: projectile life, bullet life, the gun cooldown and the Los Angeles quake time count frames on
      the PC ([GAME_KNOWLEDGE](GAME_KNOWLEDGE.md) section 2). Measure a missile's range and a bullet's life at 60, 120
      and 240 fps.
- [ ] Compare the mod's frame-rate code with OpenTM2's rules: snap a blended pose when a car jumps more than 400 units
      (cameras 512, `src/vplus/interp.c:319`), and restart the frame clock after a stall over 0.25 s instead of
      catching up (`src/main.c:442-443`).
- [ ] Hor+ in the DESKTOP modes: start from the mod's x-squeeze hook `0xE10D00`, where both exits of the vertex
      transform (`0x48C6B3`, `0x48C73F`) already go. Read `[0x9F7808]` and `[0x9F780C]` in each window mode, take k
      from the mode's aspect, then check the other emitters and the 2D and billboard paths, and squeeze the HUD back.
- [ ] Apply OpenTM2's picture-scaling rules (integer nearest, sharp bilinear; `psyz-29-smooth-present-scale.patch`)
      to the DESKTOP and letterboxed modes, and check text sharpness.
- [ ] Fullscreen checks (D3): run the TEXT and HUD screenshot set in the fullscreen exe; script the mode switch in the
      kit if the checks repeat.

**Done when:** game speed, missile range and bullet life are the same at 60, 120 and 240 fps (to within one frame's
worth); a 16:9 and a 32:9 window show more to the sides with an unstretched HUD; ORIGINAL keeps today's view.

### E.7 Later picture wishes

Needs: E.5 and OD26 for the depth-based items (lights, fog, the HD loader); the owner's priorities for the rest.
Effort: L or more each, S for the optional rows.

- [ ] Dynamic lights: headlights and tail lights at night, and a soft circular fire light instead of whole-face
      lighting ([FEATURE_GAPS](FEATURE_GAPS.md) section 3: large, after the depth buffer).
- [ ] A render size beyond 640x480 in the window build: today the windowed exe always draws 640x480 and wrappers only
      scale it, while the fullscreen copy already reaches a true 3x size ([FEATURE_GAPS](FEATURE_GAPS.md) section 1.11).
- [ ] An HD texture loader beyond the game's limits (large in the PC mod; OpenTM2's CRC-matched slots are the model,
      [note 05](subsystems/05-rendering-patches-late.md)).
- [ ] Menus presented as frames, so outside effects keep running there (hard).
- [ ] In-engine fog (the game never uses fog) and weather (medium to large).
- [ ] A free camera over a paused game, or a death camera: the camera code is mapped
      ([pilot 05](rosetta/05-radar-views-hud.md) F10-F15); find the camera object and test drawing with the world
      step frozen (hard; rewind needs OpenTM2).
- [ ] Accessibility: colour-blind presets on the COLORS page and a high-contrast HUD.
- [ ] Optional rows after OpenTM2: a health bar and a distance-scaled size for name tags (built area B4); a HUD relayout
      only if TEXT SIZE needs one, after tracing the HUD's draw path (built area B3); its shadow rules if shadows
      flicker again (built area B7); a one-line help text under each DEBUG row, and locked rows that show their reason
      (OpenTM2's pattern, `src/ui/options.c:5671-5672`).

**Done when:** each wish has a scoped plan with its first located patch point before any build.

## F. Online

**Goal:** make DirectPlay play between two PCs reliable and diagnosable: a measured two-PC test, the far-view fix,
Alt-Tab safety, and a host change that keeps the match.

- **Roadmap:** [N2], [N12], [D4], [F1], [F3], [F4]; built areas [B5], [B10].
- **Handoffs:** [H07](handoffs/H07-online-architecture.md).
- **Who:** Session A; the owner and the friend for the two-PC runs.
- **Key sources:** [pilot 08](rosetta/08-players-cars-and-match-rules.md) F14, F15,
  [pilot 05](rosetta/05-radar-views-hud.md) F1, F13, F14, [note 12](subsystems/12-netcode.md).
- **Worth knowing:** OpenTM2's rollback netcode does not port: it needs a game state that can be saved and replayed,
  which the 1997 exe does not have. Rollback, resync and joining a running match come only with OpenTM2 (J).

### F.1 Prepare the two-PC test (N12, N2, D4)

Needs: A.4; H.2's hash check helps. Effort: S-M.

- [ ] A build gate: both PCs print the exe hash and a game-data fingerprint (names and sizes in `LEVELDB\`,
      `SHELLDB1\` and `CARSDB\`, the `*.DPC` and `*.TPC` files, `SINTAB.DAT`), and the test does not start on a
      mismatch. OpenTM2 refuses a different exe by an FNV-1a hash of the whole file (`src/net/lobby.c:93-114`,
      `:721-723`).
- [ ] A state log on both PCs: each player record's position (`+0x6E4`) and health (`+0x1D8`) with the match clock
      `0x58A944`, the kill counts `0x50E0B4` and each record's DirectPlay id (`+0x894`). Compare discrete state aligned
      by event or time: raw per-frame hashes would differ from the first frame, because each PC steps by its own frame
      ticks and remote cars lag by the ping.
- [ ] (static) Read how the PCs keep in step: the DirectPlay messages for kills, deaths and player data (pilot 08 F15).
- [ ] The seed: at a battle start read the pointer at `0xC85BC0`, then the dword at that address `+ 0xC`, and check
      that `0x4E89C4` still holds `0x4BC7DA`. Expect different seeds on the two PCs.
- [ ] The far view (an N2 row): log car 0's camera position `0x5030BC`-`0x5030C4` and its position
      `0x50378C`-`0x503794` in view 4.
- [ ] The host flag (an N2 row): the dword at `0x50F9A8 + 0x0C` on both PCs; after the host quits, the other PC's
      becomes 1. Confirm the network-game flag `0x50F9C0` reads 1 (0 offline).
- [ ] The world-update lead: in a network game the stock battle frame runs the world update even when `[0x510DC4]`
      is not 0 (`0x46C8ED`-`0x46C8FF`), but the mod's wrapper `0xE12E30` skips it then. List its writers and readers
      (`ai_relocrefs.py`), and read `[0x510DC4]` and the match clock during a battle, with the ONLINE MENU closed and
      open.
- [ ] Add the x96p rows to the two-PC checklist page, plus three optional rows: the same exe hash, the far-view camera
      log, the host flag after the host quits (N2).
- [ ] A comparer that reports the first differing moment and field, proved by a negative control (one deliberate
      difference on one copy).
- [ ] Rehearse on one PC with two windows before each online build, logs compared from the battle start, as OpenTM2's
      `tools/test/net_lockstep.py` does (D4).

**Done when:** a one-PC, two-window rehearsal writes both logs, the comparer finds the planted difference, and the
checklist page has the new rows.

### F.2 Run the two-PC test (N12, D4)

Needs: F.1, OD21, the friend's PC on the same full kit. Effort: one evening.

- [ ] Run the checklist page's stages with the F.1 logs on both PCs, including the online rows of x96d-x96p (D4).
- [ ] One run with shaped traffic: 100 and 200 ms of lag, ±60 ms of jitter, 5% and 15% loss, and a 600 ms spike. Log
      freezes, ghost players and divergences. Use a local lag proxy like OpenTM2's (`src/net/game_tm2.c:1072-1133`) or
      a Windows shaping tool.

**Done when:** every checklist row is pass, fail or skip with a note; both PCs' logs are saved locally; each failure
has its first differing moment from the comparer.

### F.3 The far view online (F4)

Needs: F.2's view-4 log. Effort: S and one two-PC check.

- [ ] Confirm the view: car 0's view bytes `0x5031AE` and `0x5031AF` cycle 2, 3, 4, 1, 6, 7 as the view key is
      pressed.
- [ ] (static) Search for every writer of the car's camera fields (`+0xC` and `+0x14`): pilot 05's "nothing else
      updates them" is an inference.
- [ ] Confirm the cause: if the camera stops while the car moves in view 4, the freeze is the camera code's network
      skip at `0x43CDF8` (`call 0x4632B0; test al, al; jne 0x43DA61`), stock 1997 code by its layout (A.3 confirms).
- [ ] Fix it behind a row: remove the 6-byte `jne` at `0x43CDFF` (`0F 85 5C 0C 00 00`), or map view 4 to view 1 (the
      same far offset) in the mod's view cycle tables (`0xE102C0`, `0xE102D0`) during network games.
- [ ] Test on two PCs and watch for side effects: the 1997 developers' reason for the skip is unknown.
- [ ] If the whole game hangs instead, rule out this skip first; then log draw calls, state changes and frame time in
      view 4 online, and check for a loop in a slot list (the walk `0x4B6780` has no guard against a packet linked
      twice).

**Done when:** on two PCs view 4 follows the car for a whole match, with no new divergence in the F.1 logs.

### F.4 Fullscreen Alt-Tab online (F3)

Needs: F.2. Effort: S for the advice; the real fix is unchanged by OpenTM2 and not estimated here.

- [ ] Recommend the window build's DESKTOP FILL for online play: it looks fullscreen but is a window, the case x96d
      already fixed. Say so in the kit's start-here file.
- [ ] (static) Find what the game does when it loses focus in exclusive fullscreen (`WM_ACTIVATEAPP`, lost DirectDraw
      surfaces).
- [ ] Reproduce the fullscreen Alt-Tab freeze with timestamped logs on both PCs and find which loop stops.
- [ ] If true fullscreen must work online: keep the game loop and DirectPlay's receive running while minimised, or a
      shared pause with a notice, and forgive the other PC's silence after a stall (OpenTM2's
      `src/net/session.c:1321-1325`). DirectPlay's keepalive is on, so a silent PC can be dropped and its car wrecked.

**Done when:** the advice is in the kit and the owner accepts it, or a fullscreen PC survives a 30-second Alt-Tab in a
two-PC match.

### F.5 Host migration that keeps the match (F1)

Needs: F.2. Effort: L-XL.

- [ ] (two PCs) Quit the host with the HOST LEFT row off and record what the stock game does. The exe opens its
      sessions with host migration and keepalive on (`dwFlags` 0x44), and the new host sets its flag through
      `0x4AAA60`.
- [ ] List the host-only duties: every reader of the host flag (dword `0x50F9A8 + 0x0C`), pickups, the round end, time
      sync.
- [ ] Write design r1: keep the match state consistent after the change, with OpenTM2's successor rule (the player who
      joined first among those left; `docs/ONLINE_PLAN.md:210-216`) and notices ("HOST DROPPED", then the new host's
      name). A computer driver taking over a leaver's car is impractical here: network matches create no computer
      cars.
- [ ] Test the host leaving with three PCs, if a third is available.

**Done when:** in a two-PC match the joiner plays on in the same match after the host quits, with pickups, the round
end and scores still working, and the HOST LEFT page becomes a choice.

### F.6 The ONLINE MENU hold (built area B5)

Needs: F.2. Effort: S if a hold is needed.

- [ ] Check what the local car does while the ONLINE MENU is open. If it keeps the last input, feed it neutral input,
      as OpenTM2 does for a player in its menu (`src/net/game_tm2.c:1712-1714`).
- [ ] Keep the two-item menu (RESUME, LEAVE MATCH), by the owner's decision.

**Done when:** with the menu open, the local car rolls to a stop on both screens.

### F.7 Optional network helpers

Needs: OD17 for anything with a server; nothing for local helpers. Effort: S to XL.

- [ ] "Waiting for X since T" lines and a periodic summary in the online logs (after `src/net/game_tm2.c:1437-1499`,
      `:1677-1690`).
- [ ] A reachability probe: two UDP sockets and a DirectPlay port check per network; record direct, relayed or blocked.
- [ ] A UPnP port helper outside the exe (practical; whether DirectPlay's ports work through it is unverified).
- [ ] A Discord presence helper that reads game memory, on OpenTM2's IPC framing (`src/net/discord.c`, MIT, credited).
- [ ] Only with OD17: a list-server specification (authenticated, rate-limited, gated by the build hash, giving hosts'
      addresses for the game's join box), or a relay, which needs a Winsock shim (XL).

**Done when:** each helper runs on both PCs and never writes game memory.

## G. Testing and QA

**Goal:** make the build chain's game tests faster, repeatable and self-checking, with a deterministic test mode, test
cheats, and guards against tests that prove nothing.

- **Roadmap:** [F8]; support for [N12], [N14] and [D4]; [built area B9][B9].
- **Handoffs:** [H08](handoffs/H08-deterministic-testing.md).
- **Who:** Session A (exe changes and the kit).
- **Key sources:** [note 16](subsystems/16-tests-qa-perf.md), [FEATURE_GAPS](FEATURE_GAPS.md) section 1.8,
  [pilot 05](rosetta/05-radar-views-hud.md) F1, F17.

### G.1 Guards for the test rules (F8)

Needs: nothing. Effort: S, once.

- [ ] A negative control in every comparison: a deliberate difference must make the check fail.
- [ ] Fixed save and config files restored before each run, as the registry is today.
- [ ] Test switches read once at start.
- [ ] A run that ends with too few frames counts as a failure (OpenTM2 fails a run with under half the baseline's
      frames, `tools/test/compare_builds.py:414-416`).
- [ ] The guards sit next to "build twice", retries and "at most 2 matches in a row" in the kit's rules.
- [ ] A bug-report template for the mod: log names, build, mode, Windows version, controller.

**Done when:** the kit's rules list the guards, and one planted failure per guard is caught.

### G.2 Crash and freeze diagnostics

Needs: nothing. Effort: S-M.

- [ ] An unhandled-exception logger in the exe that writes exe offsets and the stack (after OpenTM2's
      `src/main.c:42-59`).
- [ ] A freeze watchdog outside the exe: a "FROZEN" line after 10 s without a frame (after `src/main.c:623-644`),
      folded into the kit's hang-report tool.
- [ ] Version and settings lines at the start of each log.
- [ ] Fault-injection and timed-key switches in the kit, read once at start, after OpenTM2's test switches (for
      example its scripted window resize, `TM2PC_TEST_RESIZE`, `src/runtime/gpu_psyz.c:433-437`), to reproduce the
      Alt-Tab and far-view freezes.

**Done when:** a deliberate crash in a test build logs its exe offset, and a deliberate 15-second stall logs FROZEN.

### G.3 Test cheats as DEBUG rows (built area B9)

Needs: nothing. Effort: S each.

- [ ] "Win now", "kill car N" (through the car damage function `0x4210E4`), "freeze computer car N", "set health" and
      "destroy all computer cars every N frames" (after OpenTM2's test cheats, `src/vplus/fixes.c:2796-2975`).
- [ ] Test GOD MODE against a fall on New York's roofs: falls set health to -1 outside the damage function.

**Done when:** a scripted test reaches the results screen within a minute through "win now", and GOD MODE survives a
fall or the gap is written down.

### G.4 A deterministic test mode (H08)

Needs: G.1, OD23; A.5 target 8 (the input read). Effort: M.

- [ ] Confirm the hooks: the input-read function (not located yet), the three `srand` sites (`0x457574`, `0x457780`,
      `0x457C99`), the tick source (`0x4931D4`, returning `[0x4E8300]`) and the record arrays.
- [ ] One switch, read once at start (an environment variable or a `TESTMODE.INI`): a fixed seed, a fixed tick per
      frame, an input script, a log path and an exit after N frames.
- [ ] Feed the scripted inputs at the game's input read, keyed by game frame (OpenTM2's `V:cross+up,V2:-` format,
      `src/runtime/hle.c:92-93`), so tests no longer depend on window focus. Menu presses last 3 ticks with 9
      between, after OpenTM2's menu script (3 VBlanks and 9, `src/ui/options.c:9305-9309`).
- [ ] Keep the camera view and draw distance fixed: the battle's scene walk draws `rand()` in the order things are
      visible (pilot 05 F17). Read the far value `0x4E82B4` for each detail setting (expect 300, 500 and 65536) to pin
      it.
- [ ] A state log: one line per game frame with the frame, its ticks and an FNV-1a hash of every player and computer
      record, leaving out the camera fields (at least car `+0xC` and `+0x14`), as OpenTM2 leaves out camera and view
      bytes.
- [ ] Count the `rand()` calls inside the scene walk per frame, and read its visible-node count `0xA81C0C`, in view 1
      and in view 4. If the calls differ, give the animations a random stream of their own, as OpenTM2 did
      (`docs/HYBRID.md:220-223`).

**Done when:** two runs of the same build give identical logs; a scripted battle starts on the same frame in 5 of 5
runs; a visual-only patch leaves the hashes unchanged; a planted record change is caught at its first frame.

### G.5 A record-and-check harness

Needs: G.4. Effort: M.

- [ ] Port the shape of OpenTM2's `tools/test/compare_builds.py`: a scenario table with time limits; `--record` and
      `--check`; a prefix compare; failure under 50% of the frames; the first differing frame; screenshot hashes; runs
      in parallel in copied folders, if the test PC allows it.
- [ ] Avoid scenarios that test nothing (OpenTM2's `feed` scenario equals `two` frame for frame).

**Done when:** a small baseline set records once, re-checks clean on the same build, and fails on a deliberate one-byte
change.

### G.6 Visual checks at fixed frames

Needs: G.4, or the current kit at fixed moments. Effort: S.

- [ ] Screenshots at fixed frames for N1, D2, N5, N6 and D11, compared pixel for pixel with ORIGINAL, and a route to
      the results screens through G.3's "win now".

**Done when:** every row in workstream E has a "must not change" check with the row off.

### G.7 Profiling and an x86 A/B harness (later)

Needs: G.4. Effort: M.

- [ ] Port OpenTM2's sampling profiler (`tools/perf/sampler.py:44-68`, MIT) to the 32-bit game under WOW64, the layer
      that runs 32-bit programs on 64-bit Windows. Map the samples to the symbol table (A.1) and profile the 120 and
      240 fps builds.
- [ ] An A/B harness for functions the mod rewrites: snapshot, run the original, restore, run the patch, compare; with
      a deliberate-fault negative control.

**Done when:** a profile of a 240 fps match names its top functions, and the A/B harness catches its planted fault.

## H. Distribution and legal hygiene

**Goal:** ship test kits and tools without game files or other projects' restricted material, with checksums that
prove what each PC runs.

- **Roadmap:** [built area B10][B10] (the install kits); the release process.
- **Handoffs:** [H13](handoffs/H13-distribution-without-game-files.md).
- **Who:** Session A for kits and installers; the owner for every release and deletion.
- **Key sources:** [STRATEGY](STRATEGY.md) (licensing and distribution), [ARCHIVE_INVENTORY](ARCHIVE_INVENTORY.md),
  [notes 01](subsystems/01-build-release-updater.md) and [17](subsystems/17-windows-release-binary.md).

### H.1 Audit the kits

Needs: nothing. Effort: one session.

- [ ] List exactly what each public test-kit release and the repository history contain: the patched exe, any other
      game file or game-derived data, tools, scripts and documents.
- [ ] Check the kits' text files for personal details. Mark anything that should not be public for the owner. Delete
      nothing without the owner.
- [ ] Record each known base exe: version, size, MD5, SHA-256 and where it came from. Settle whether the no-CD change
      and the movie NOPs ([pilot 09](rosetta/09-audio-and-music.md) F7, F18) are in the base or are the mod's own.

**Done when:** the audit table and the base-exe list are in the H13 progress log.

### H.2 Kits that ship a patch

Needs: OD9; OD20 (the original exe's version and hash); H.1. Effort: S-M.

- [ ] Choose a patch format applied to the player's own `TM2.EXE`, and record both checksums: the original's and the
      patched result's.
- [ ] Write the generator, patcher and rollback scripts planned in
      [H13](handoffs/H13-distribution-without-game-files.md). The patcher validates the original (size and hash; any
      other version is refused with a message that says what to do), applies the patch, checks the result and keeps
      a rollback copy (OpenTM2's protected-files and `.new`/`.old` pattern).
- [ ] Test the scripts on synthetic files first (wrong base, already patched, missing file), then a dry run on real
      files on the owner's PC: the base plus the patch must give exactly the x97n exe (same MD5).
- [ ] CHECK prints the exe hash; release pages carry SHA-256 sums; kit results keep the exe MD5 they already record.
- [ ] One version source, and a release script that makes one top folder named for the version.
- [ ] Optional: a "new kit available" notice from the GitHub releases API, tested against a local fake server, with a
      hash check. Do not copy OpenTM2's updater, which installs releases without any hash or signature check
      ([note 17](subsystems/17-windows-release-binary.md)).

**Done when:** a clean install on a test copy turns the original exe into the patched one with matching hashes, a
wrong original is refused, rollback restores the original, and the next kit ships no game exe.

### H.3 Licences and credit

Needs: nothing. Effort: ongoing.

- [ ] Every copied OpenTM2 file keeps its copyright and permission notice (`LICENSE:12-13`) and the credit "from
      OpenTM2 by Tokatta007, MIT"; a re-implementation names the OpenTM2 `path:line` it follows.
- [ ] Never reuse the Flexure glyph atlas: it may be used only in OpenTM2 and its derivatives
      (`assets/fonts/Flexure-NOTICE.txt:4-14`).
- [ ] Ask before reusing the kill-feed and heart art: `LICENSE:39` and `assets/art/CREDITS.txt:14-21` disagree.
- [ ] Never copy TM2-Decomp source, including the context lines in `decomp/patches/0001-port-hooks.patch`: its licence
      is unknown. Facts and references only.
- [ ] PSY-Z's core is MPL-2.0. That matters only if changed PSY-Z files are ever distributed (J.5).
- [ ] Ship pipelines, never their outputs from commercial games' files: no converted cars, upscaled texture banks,
      extracted images or sounds. Check any route data's licence before shipping it (C.4).

**Done when:** these lines are a checklist in the release script, ticked for each release.

### H.4 Repository hygiene

Needs: OD7, OD8. Effort: S.

- [ ] Keep the OpenTM2 archives out of the repository (OD7), and verify any download against its recorded SHA-256.
- [ ] Before each commit to the research folder, scan it for personal names, usernames, local paths, IP addresses,
      emails and private links.
- [ ] Keep every dump local: `TERRAIN`, sound bank, images, memory.
- [ ] Follow OD8 on what stays public.

**Done when:** the scan runs on every research commit and finds nothing.

## I. Collaboration

**Goal:** keep the two build chains working from the same facts and, if the owner agrees, open a light exchange with
the OpenTM2 author.

- **Roadmap:** [N11]; QUESTIONS D1.
- **Handoffs:** [H12](handoffs/H12-collaboration-and-upstream.md).
- **Who:** Session B for coordination; any session for the draft; only the owner sends anything.
- **Key sources:** [STRATEGY](STRATEGY.md) option D, the subsystem notes' task checklists.

### I.1 Inside the project

Needs: nothing. Effort: S.

- [ ] Resume Session B's coordination (N11): point it at [pilot 06](rosetta/06-car-slots-and-car-files.md) and at
      roadmap item [F9]: the "DCPM" and "TCPM" headers, the relocation and the node walker, for its converters (D.4).
- [ ] Update the handoff index in the [README](README.md#handoffs) whenever a handoff's status changes.

**Done when:** Session B's board has the facts, and the index matches every handoff's Status line.

### I.2 Draft a message to the OpenTM2 author (H12)

Needs: OD10; H.2 (the kits no longer ship a modified exe). Effort: S.

- [ ] Offer: the PC facts OpenTM2 lacks (the difficulty performance percent, the gun muzzle offsets, the far view's
      network skip, the 60 Hz timers, the TPC and DPC headers and relocation, TPC flag bit 4 if A.8 explains it); the
      converters as code each player runs on their own files; name tags that hide behind walls; the bug reports and doc
      fixes below.
- [ ] Ask: access to TM2-Decomp and its licence; whether outside contributions are welcome, AI-written ones included;
      whether model and texture specifications or a converter are coming; whether TM1 character work is wanted; the
      licence of the kill-feed and heart art; checksums or signing for releases.
- [ ] Collect the bug reports and doc fixes from the notes: updater edge cases, the build-type order, stale `tm2pc.*`
      names and tag sanitising ([note 01](subsystems/01-build-release-updater.md)); a possible radar limit in 16-car
      matches and a duplicated test scenario ([03](subsystems/03-hybrid-decomp.md),
      [16](subsystems/16-tests-qa-perf.md)); eight doc drifts ([08](subsystems/08-ui-options.md)); stale netcode docs
      ([12](subsystems/12-netcode.md)); the Juggernaut custom-mode tag and the save-order risk
      ([13](subsystems/13-master-server-ranked.md)); stale mod-guide lines ([15](subsystems/15-mods-system.md)); small
      audio defects ([06](subsystems/06-audio-video-input.md)).
- [ ] Recheck every item against OpenTM2's newest release before listing it (A.7).
- [ ] Include only what the owner has approved to share.

**Done when:** a draft for the owner is in the H12 deliverable, with every item rechecked.

### I.3 The owner decides; follow up

Needs: I.2. Effort: S.

- [ ] The owner sends the message, edits it, or not. Log the answer in QUESTIONS.md.
- [ ] Decomp access → A.2. Contributions welcome → J.4 and J.5. Every issue or pull request upstream waits for the
      owner's go-ahead, item by item.
- [ ] Optional, with the owner's go-ahead for a web check: look at OpenTM2's public server list and stats at a few
      times of day to size its community.

**Done when:** the answer and each follow-up are logged.

## J. Optional adoption of OpenTM2

**Goal:** find out, cheaply and safely, whether OpenTM2 should take over any part of the project, starting with one
hands-on evening.

- **Roadmap:** strategy (QUESTIONS B1, C1, D3); feeds [N12], [N14], [N15], [N16] and [F2].
- **Handoffs:** [H09](handoffs/H09-hands-on-opentm2-evaluation.md), [H10](handoffs/H10-ai-playtest-bot-on-opentm2.md),
  [H11](handoffs/H11-port-pc-mod-features-to-opentm2.md).
- **Who:** the owner for J.1 and J.2; sessions for J.3-J.5.
- **Key sources:** [STRATEGY](STRATEGY.md) (gates 1-3 and the triggers for option B),
  [FEATURE_GAPS](FEATURE_GAPS.md) section 2 (what switching would lose).

### J.1 A hands-on trial (H09)

Needs: OD4 (the disc image and the evening), OD5. Effort: one or two evenings of the owner's time.

- [ ] Safety first: a virtual machine or a non-admin Windows account without personal files; check the download's
      SHA-256 (A.7); set `check = off` under `[update]` in `OpenTM2.ini` before the first start (its updater installs
      releases unchecked); turn `discord_join` off; never set `TM2PC_UPDATE_URL`.
- [ ] Install the release build; no build is needed. Never point it at the modded game folder (its PC reader relies on
      fixed index tables). For the optional sharper art, use a clean PC install or disc image (OpenTM2 names PC
      version 1.0.3).
- [ ] Play a few matches. Try the depth buffer, widescreen and frame-rate options, and ReShade on it. Compare the feel
      with the PC version.
- [ ] If the friend has the disc, and the owner agrees to use OpenTM2's public servers, play one online match together;
      keep the log's network lines (one every 600 steps) and note whether it needed NAT traversal or the relay,
      against the VPN set-up.

**Done when:** a short verdict (feel, looks, online, and what the mod's features would add) is in the H09 log, and OD1
and OD11 are asked again with it.

### J.2 The online path (gate 2)

Needs: F.2, J.1, OD11. Effort: a decision.

- [ ] If the two-PC DirectPlay test passes and the owner is happy with it: online stays on the PC exe.
- [ ] If DirectPlay keeps failing, or OpenTM2's online play is clearly better and both players own the disc: move
      online play to OpenTM2 (C-online). That means OpenTM2's balance rules online and none of the mod's visuals.

**Done when:** the choice is in the answers log.

### J.3 OpenTM2 as an AI lab (H10)

Needs: J.1, OD6. Effort: M-L.

- [ ] Run computer-against-computer matches while spectating, or with "Everyone equal" targets, with the Original
      preset; keep OpenTM2's state log (`TM2PC_STATE_LOG`, `src/main.c:289`) and its match tally.
- [ ] Correct for what that mode changes: aimed shots steer at each car's own target, every car updates each frame,
      and hits between computer cars are not divided by 4 (`src/vplus/fixes.c:4656-4668`). The PC's difficulty system
      also differs (the 75/120/140 percent).
- [ ] Use the lab only to rank ideas. Re-measure every result on the PC with B.6's bot before a PC build relies on it.

**Done when:** every lab result that reached a PC build has a matching PC measurement.

### J.4 A one-feature pilot (the trigger for option B)

Needs: OD1 (interest in B), OD4; the build toolchain (CMake, Ninja, Python 3, llvm-mingw clang, and TM2-Decomp for a
release-style build). Effort: M.

- [ ] Build one mod feature as an OpenTM2 option, for example SUNSET TINT or the CRT filter, and measure the chain time
      against the same feature's PC builds.
- [ ] Keep it visual-only: it must never change game memory or use the game's shared random numbers, which drawing a
      view can consume.

**Done when:** a written comparison of chain time and quality reaches the owner.

### J.5 Port the mod's features (H11)

Needs: OD1 set to B or C-split; OD22; I.3 (contributions welcome). Effort: XL.

- [ ] Contribute to the official build, not a private fork: OpenTM2 matches online players by a hash of the exact exe,
      so a fork meets only copies of itself.
- [ ] Port in order of value to OpenTM2's players: COLORS-style options, name-tag occlusion, then the lighting, each as
      a switchable option.
- [ ] Contributed code is MIT; changed PSY-Z files are published under the MPL (H.3).

**Done when:** each ported feature is merged upstream, or the owner has stopped the work.

## K. Match modes, rules and players

**Goal:** add match types, retail-bug fixes, more cars and extras for players to the PC exe, each behind a row with
an ORIGINAL setting.

- **Roadmap:** feature gaps ([FEATURE_GAPS](FEATURE_GAPS.md#4-priorities-value-x-effort) ranks 6, 7, 9, 12, 14, 17 and
  20); [N16]'s opponent caps.
- **Handoffs:** [H14](handoffs/H14-match-modes-and-local-multiplayer.md).
- **Who:** Session A.
- **Key sources:** [pilot 08](rosetta/08-players-cars-and-match-rules.md),
  [pilot 03](rosetta/03-weapons-and-specials.md), [FEATURE_GAPS](FEATURE_GAPS.md) sections 1.2, 1.3, 1.7 and 1.10.
- **Worth knowing:** the original game already has a two-player Deathmatch (settings mode 4), and the stock network
  mode Endurance appears to respawn cars online. What OpenTM2 adds is a respawning Deathmatch won on kills, and other
  match types. More than 8 online players is impractical in the PC exe (8 is its design); that comes only with
  OpenTM2.

### K.1 The car reset that respawns reuse

Needs: OD13, A.4. Effort: S (static and reads).

- [ ] (static) Confirm the player-car set-up `0x437850` as the reset: its stock Endurance call at `0x458798` and the
      mod's respawn call at `0xE16E28`. Then find how the local player's car comes back in a stock Endurance match
      (the re-deal at `0x45A1DE`, `0x4327FC`).
- [ ] (static) Find the computer car's restart: the computer-car set-up that picks a start point (`0x43B097`) and
      `0x43B0CC`, which makes the computer car's stats call (`0x43B2E1`). Can it run again for a dead record?
- [ ] (static) Find what writes the killer byte (stats `+7`), and whether anything clears it at a death.
- [ ] (static) Check whether the mod's two-player option `0x129C000` = 1, which removes the computer cars
      (`0xE1C1C0`), runs settings mode 4 with its own death events and tally: that would give a two-player
      Deathmatch for free.
- [ ] **Owner decision OD13:** what the respawn hook (`0x458758` → `0xE16DC0`, option byte `0x129CA41`) is, and
      whether K.2 builds on it.
- [ ] (in game) In a one-player Challenge Match with N enemies, read `0x5075E0` (1), `0x50C2B0` (N), `0x503084`
      (N + 1), the kind bytes `0x502FDC` and each slot's id (`[0x503048 + 4*slot] + 0x158`: 1, then 50, 51 ...). Watch
      `0x50C2B4` fall with each kill; at the last one expect the won flag `0x502F94` = 1, the event byte `0x58A920` = 3
      and the delay `0x58A91C` counting down from 420.
- [ ] (in game) Lose a tournament round: expect event 1 queued, then settings `+0x17` (`0x624EBF`) one lower; compare
      it with the mod's lives byte `0xE20201` and the HUD's "Lives:" digit.

**Done when:** a test build brings a dead car back at a free start point with full health, and the round-end reads
match pilot 08.

### K.2 Offline Deathmatch with respawns (rank 6)

Needs: K.1. Effort: M.

- [ ] At the player-death site the mod already hooks (`0x458A86`), skip the round-end event and bring the car back
      through the reset, at a start point from `0x43289C`.
- [ ] The same respawn for computer cars at `0x4595FB`.
- [ ] Kills from stats `+7` in carDestroyed (`0x45A39C`), counted in a new offline table (the stock `0x50E0B4[8]` is
      per player).
- [ ] OpenTM2's rules as options (`docs/CUSTOM_BATTLE.md:33-39`, `:183-195`): first to N kills; a car destroyed by its
      own weapons, or with no killer, loses a kill, unless it was hit by another car within the last 6 seconds, which
      then gets the kill. The car comes back at the start point farthest from the others, with full health and two
      seconds of shield (`src/vplus/fixes.c:1869-1878`).
- [ ] A DEBUG row first, with ORIGINAL. The stock two-player Deathmatch (mode 4) stays as it is.

**Done when (in game):** a match runs to the kill goal with respawns for players and computer cars, the kill counts
equal the kill feed's, and ORIGINAL plays as today.

### K.3 More match types (rank 9)

Needs: K.2. Effort: M each.

- [ ] Gun Game: on each kill, reset the killer's weapon block (player `+0x848`, computer car `+0x834`) to the next
      weapon in OpenTM2's order: fire, homing, ricochet, remote, lightning, napalm, power, a ram kill, the machine gun
      (`src/profile/battle.h:82-84`).
- [ ] King of the Hill: hill spots from the route points (OpenTM2 picked 5-8 per arena, `src/vplus/hill_spots.c:1-12`,
      with a radius of 700, `src/vplus/fixes.c:6761`), a per-frame test on car positions (`+0x6E4`, `+0x728`), and a
      score. Drawing the hill is the hard part.
- [ ] Juggernaut and Hunted: a role per car, a damage scale in the damage path (`0x4210E4`), scores from the kill
      credit. The HUD marker is the hard part.
- [ ] Teams: the target table `0xE200F4` picks only enemies, a friendly-fire filter sits in the damage path, and the
      won test (`0x45979F`-`0x459804`) counts only enemies. Team paint may need no exe change: compare one PC car
      TPC's palette with the PlayStation's image 0 and, if the order matches, make team-coloured files with
      OpenTM2's masks (needs OD4, A.8).
- [ ] Later: Survival waves (hard: the PC creates computer cars only at match set-up, so waves must reuse dead
      records), and single rows for pickups and hazards once each switch is found.

**Done when:** each mode plays a scripted match to its end condition with correct scores, behind its own row.

### K.4 Retail-bug fixes and balance rows (rank 7)

Needs: OD18; A.2 helps (`RETAIL_BUGS.md`). Effort: S each.

- [ ] (in game) First confirm the mechanism behind each row (pilot 03 next steps): the player car's state `+0x0A`
      (car `+0xA4`) on flat ground, a ramp and a roof, then a remote bomb on each; the Los Angeles event records
      (`0x4F0420 + 0xC4*k`) during a quake; the ricochet pool (`0x4FF8D0`, 48 bytes a slot) while a bomb rolls; a
      frozen car's `+0x152` counting down from 300, with `+0x154` and `+0xA7` set.
- [ ] Take [pilot 03's patch-point table](rosetta/03-weapons-and-specials.md#what-this-means-for-the-roadmap) one row
      at a time, each with ORIGINAL:
  - [ ] the Los Angeles quake finale: keep the end time in a word (`0x411919`-`0x41194B`);
  - [ ] the Shadow and remote-bomb slope bug: `mov edx, 0x32` → `0x19` at `0x44A00D` and `0x44A192`;
  - [ ] the ricochet's safe launch (`0x44AF97`, `0x44B9C5`, or a distance test);
  - [ ] freezing again for half as long (the 300-tick writes `0x412839` and `0x412A6F`);
  - [ ] balance rules, only if the owner wants them: fire 7 → 10 and homing 10 → 7 (`0x444404`, `0x44416D`),
        machine guns at half damage (`0x4130D2`-`0x4130D9`), recharges through D.2's tail hook, Grasshopper's free
        energy jump (`0x4437B3`, `0x4437EC`).
- [ ] Spawn spacing: hook the start-point picker `0x43289C`.
- [ ] Online, rules must be the same on both PCs: lock the rows online, or let the host's choice apply to both (OD18).
- [ ] Check level 2's events (`0x410DF4`) for the same signed-byte bug as Los Angeles.
- [ ] Write the retail balance baseline into the mod's docs.

**Done when:** each fix shows in a scripted test (for example, the Los Angeles finale plays once its time passes 107),
and ORIGINAL reproduces the retail behaviour.

### K.5 Energy attacks on one key (rank 14)

Needs: A.5 target 8. Effort: S-M.

- [ ] In the kit, send each energy code with every direction held 100 ms and a 100 ms gap, and measure the success
      rate against shorter taps.
- [ ] Find how the PC reads the energy-attack codes (the dispatch is at `0x443C75`). Test keyboard Left and Right held
      together; if they cancel, port OpenTM2's newer-direction rule (`src/runtime/input.c:275-295`).
- [ ] An input-macro row: one key per energy attack.
- [ ] Later: gamepads per player and rebinding stay hard until the PC's input path is mapped (A.5 target 8).

**Done when:** each macro key fires its attack in 10 of 10 tries in a scripted test.

### K.6 More cars in a match (rank 17)

Needs: D.1 (how many fit), OD15 (one car per type). Effort: L.

- [ ] Lift the limits in [pilot 08's order](rosetta/08-players-cars-and-match-rules.md#what-this-means-for-the-roadmap):
      the 15-slot list (guard `0x457432`); the five car-pair tables and their stride immediates; the computer-car
      clears, the getter's 0-11 clamp and the mod's cap of 9; 15 start points per level; the radar's 12 blips; the
      opponent screen's 9 icons; the shared pools (16 projectiles, 40 bullets, 10 bombs); one car per type.
- [ ] First list every `cmp reg, 0xF` and every 15-entry array indexed by a slot outside the car module (HUD target
      lists, AI target choice), and check the opponent screen (`0x481A23`) with 10 or more opponents.
- [ ] (in game) Read the opponents byte `0x624EAA` and the count `0x50C2B0` after the level-select page in mode 3, the
      uncapped path at `0x47B8B2`.

**Done when:** a match at the new maximum runs 10 minutes with every car drawn, on the radar, and able to pick up and
fire.

### K.7 Local play for 3-4 players (rank 20)

Needs: OD19. Effort: L-XL.

- [ ] Only if couch play becomes a goal: start from the 13 view-index guards and the highest view index `0xA0413C`,
      then every 2-entry per-view array behind them (cameras, view records, camera parents, radar records, HUD bytes),
      a split mode for quarters, two more views drawn each frame, and input for players 3 and 4. OpenTM2's list of 29
      moved arrays (`tools/recomp/rebase_arrays.tsv`) is a checklist of kinds of arrays, not a map.

**Done when:** a written plan with the PC's own array list exists before any build.

### K.8 Extras for players: a stats tracker, rumble, a training mode (rank 12)

Needs: B.6 (the metrics schema) for the tracker; nothing for the rest. Effort: S-M each.

- [ ] A stats tracker outside the exe: the watcher's read-only memory reads, B.6's match schema, and a per-player file
      of kills, deaths, kills per weapon and feats (OpenTM2 keeps 12 counters, 35 flags and 49 stats,
      `src/profile/feats.h:11-78`).
- [ ] Rumble for hits, wrecks and weapon fire from an outside helper: OpenTM2's `rumble.c` only reads the game
      (`src/vplus/rumble.c:56-156`), so a helper can do the same.
- [ ] A training mode from existing rows: GOD MODE, the OPPONENT AI rows (B.2) and G.3's cheats, plus damage numbers if
      wanted.
- [ ] Unlocks earned by endings (practical to hard): the PC's unlock flags for Sweet Tooth and Minion are `[0x9F6C1C]`
      and `[0x9F6C1D]` (pilot 06 F11); where the game records endings is still to find.

**Done when:** after a scripted match the tracker's file matches B.6's JSON and the kill feed, and the rumble helper
reacts to hits without writing memory.

## L. Audio and music

**Goal:** if the owner wants it (OD12), music without the CD, separate music and effects volumes, and replaceable
sounds.

- **Roadmap:** none; an offer ([FEATURE_GAPS](FEATURE_GAPS.md#4-priorities-value-x-effort) rank 5).
- **Handoffs:** [H15](handoffs/H15-audio-and-music.md).
- **Who:** Session A.
- **Key sources:** [pilot 09](rosetta/09-audio-and-music.md), [note 06](subsystems/06-audio-video-input.md).
- **Worth knowing:** audio is not blank in the mod. The x97n exe already has a WAV loader with its own DirectSound
  buffer (the WALL SOUND option), a log of its MCI calls, a crash guard in `soundStop` and a patch around movies
  (pilot 09 F18). Music is CD audio: with no game CD in the drive, the game plays none and shows no error.

### L.1 Reads and the sound bank

Needs: OD12, A.4. Effort: one session.

- [ ] Run `audio_grydump.py --waves` on the owner's `GRY\UA2C.GRY` on the owner's PC (never commit the file): check
      the magic, at least 67 programs, at most 70 waves, the wave rates, and that the layout ends at the end of the
      file. This also settles whether there is a per-arena bank.
- [ ] (in game) Read the current CD track `[0x626014] + 4`: 11 on the title; level + 1 on arenas 1-8; 8, 2 and 6 on
      levels 10, 11 and 12; in the Dark Tooth fight 11, then 10, with `0x621181` = 1; 10 in the attract demo.
- [ ] (in game) Read `0xC850D4` (CD opened) and `0xC850BC` (the MCI device id) with and without a game CD, and
      `0xC850E0` (3), `0xC85040` (2250), `0x4E7CC0` (127) and `0xC85098` (the CD volume).
- [ ] After a movie, read the mod's `TM2MCI.LOG`.

**Done when:** the reads match pilot 09 and the bank's limits are confirmed.

### L.2 Music without the CD

Needs: L.1, OD16. Effort: S-M.

- [ ] Route A: a `winmm` wrapper DLL, a stand-in for the Windows multimedia library that the game loads instead of
      the system one. It answers the CD-audio MCI commands the exe uses (open `cdaudio`, set the time format and the
      door, status of tracks, mode and media, play from and to, pause, stop, seek, close) by playing files, passes the
      movie command strings through, and handles the CD volume. No exe change.
- [ ] Or route B, hooks in the exe: redirect the music object's play, pause and resume slots (vtable `0x4E62AC`, or
      `0x4B92E0`, `0x4B931C`, `0x4B9334`), the CD volume (`0x4B8F48`) and the end callback to a streaming DirectSound
      buffer, starting from WALL SOUND's buffer code.
- [ ] Follow OpenTM2's track rules (`src/runtime/cd_audio.c:197-232`, `:321-334`): a start past the first second is a
      resume; positions are reported inside the game's own track; the old song stops at once. Keep the Dark Tooth
      alternation.
- [ ] Start with looping WAV; then more formats (OpenTM2's decoders are public domain and its `music.c` is MIT),
      per-track choices (file, folder, random or in order) for tracks 2-11, levelling and fades.
- [ ] Test every arena, pause and resume, the tournament's transitions, the Dark Tooth fight and Alt-Tab.

**Done when:** with no CD in the drive, every arena, the title and the Dark Tooth fight play their files, and the test
list passes.

### L.3 Separate volumes and better sound

Needs: L.1. Effort: S.

- [ ] MUSIC VOLUME row: write `0x4E7CC0` and apply it with `0x4B8F48`, as every track start does. Pilot 09 gives a
      range of 0-100 but expects 127 at start, so confirm the range with L.1's read first.
- [ ] EFFECTS VOLUME row: a factor in the live per-voice volume code, the flag-4 branch of `0x4BBAF8`
      (`0x4BBB2C`-`0x4BBC27`); not in `0x4BA68C`, which nothing calls.
- [ ] Fix the retail CD-volume clamp (the upper clamp is overwritten by the lower one, in `0x46F9A8` and nine inline
      copies) as a row with ORIGINAL.
- [ ] Try the primary sound format at 22050 and 44100 Hz (`0x4B95A4`, `0x4B95BE`) and listen. It helps only if the
      bank's waves have a higher rate.

**Done when:** each volume row changes only its own channel, and ORIGINAL sounds as today.

### L.4 Sound packs

Needs: L.1. Effort: S-M; per-car sounds are hard.

- [ ] A sound pack: rebuild `UA2C.GRY` with new waves within 70 waves and 2,500,000 bytes, or hook the buffer creation
      `0x4BA4EC` to load a WAV per wave index, as WALL SOUND does. Ship the tool, never the sounds (H.3).
- [ ] The highlighted car's special sound in car select: `soundPlay(code, 0, 0, 99)` with the car's code (pilot 09
      F13), then update and flush, from a hook where the highlight changes.
- [ ] Music for a mod level 9: a choice in `0x473F60` (by the stock rule it would get Dark Tooth's track 10).
- [ ] Later, with D: per-car sounds, by remapping each place that plays by car type (the engine tree `0x45B7EC`, the
      fire switch `0x4401FC` and its copy, Hammerhead's and Mr. Slam's own routines, the scream at `0x45A51D`).

**Done when:** a pack replaces a chosen sound for every car in game, and removing it restores the stock sound.

### L.5 Movie and sound tools for other PlayStation games (F5, optional)

Needs: OD4, OD6. Effort: M.

- [ ] Build a credited STR-to-PNG and WAV extractor from OpenTM2's `src/runtime/mdec.c` and `movie.c`; test it on
      TM2's disc, then on TM1 or Rogue Trip if owned, and note the format differences.

**Done when:** the extractor reads one movie from each disc owned, with its output kept local.

## Where each roadmap item lives

| Item | Phase | Item | Phase | Item | Phase |
|---|---|---|---|---|---|
| [N1] TEXT bundle | E.1 | [N14] scripted driver | B.6 | [D9] imported cars | D.1, D.3 |
| [N2] two-PC checklist rows | F.1 | [N15] level guides | B.7 | [D10] Rogue Trip details | D.4, D.6 |
| [N3] chain 7 order | OD2 | [N16] enemy prototypes | D.2, B.5 | [D11] car flicker | E.2 (E.5) |
| [N4] OPPONENT AI fix | B.2 | [N17] prototype levels | C.3 | [F1] host migration | F.5 |
| [N5] RADAR rows | E.1 | [N18] level study | C.1, C.2 | [F2] AI DIFFICULTY 1-10 | B.3-B.5 |
| [N6] COLOUR FEATURES | E.4 | [D1] tunnel seam | E.3 | [F3] fullscreen Alt-Tab | F.4 |
| [N7] fire glow reach | E.4 | [D2] front-end text colour | E.1 | [F4] far view online | F.3 |
| [N8] SMOKE rows | E.4 | [D3] fullscreen checks | E.6 | [F5] TM1 and other content | C.4, D.3, L.5 |
| [N9] trails | E.4 | [D4] online rows on two PCs | F.1, F.2 | [F6] more imported cars | D.3, D.5 |
| [N10] car fire | E.4 | [D5] random names | E.1 | [F7] housekeeping | done; nothing from OpenTM2 |
| [N11] Session B | I.1 | [D6] hide 200% | E.1 | [F8] test rules | G.1 |
| [N12] two-PC test | F.1, F.2 | [D7] turning wheels | D.4 | [F9] Blender templates | D.4 |
| [N13] difficulty research | B.1 | [D8] gun positions | D.2 | | |

The built areas of [ROADMAP_MAPPING](ROADMAP_MAPPING.md): [B1] and [B2] in E.4; [B3], [B4] and [B7] in E.7; [B5] in
F.6; [B6] in E.6; [B8] in D.5; [B9] in G.3; [B10] in F.1 and H.2.

## Sources

- **Syntheses:** [EVALUATION.md](EVALUATION.md), [ROADMAP_MAPPING.md](ROADMAP_MAPPING.md),
  [FEATURE_GAPS.md](FEATURE_GAPS.md), [STRATEGY.md](STRATEGY.md), [GAME_KNOWLEDGE.md](GAME_KNOWLEDGE.md),
  [QUESTIONS.md](QUESTIONS.md).
- **Rosetta pilots** and the address map: [rosetta/README.md](rosetta/README.md), pilots
  [01](rosetta/01-car-stats.md) to [09](rosetta/09-audio-and-music.md), and their next steps.
- **Subsystem notes** [01](subsystems/01-build-release-updater.md) to [17](subsystems/17-windows-release-binary.md):
  each note's task checklist, merged here and checked against the pilots.
- **OpenTM2 v1.1.11 source** (`github.com/Tokatta007/OpenTM2`, MIT for its own code), read as data and never built or
  run; cited as `path:line`.
- **The TM2 PC mod's roadmap and build records**, summarised without private details.

[N1]: ROADMAP_MAPPING.md#n1-finish-the-x96p-text-bundle
[N2]: ROADMAP_MAPPING.md#n2-add-the-x96p-rows-to-the-two-pc-checklist-page
[N3]: ROADMAP_MAPPING.md#n3-decide-chain-7
[N4]: ROADMAP_MAPPING.md#n4-opponent-ai-fix-debug-freeze-and-no-driving-rows-really-stop-the-ai
[N5]: ROADMAP_MAPPING.md#n5-radar-colour-rows-frame-box-dots
[N6]: ROADMAP_MAPPING.md#n6-colour-features-tunnel-lamp-on-walls-and-road-scenery-fire-la-explosion-column-and-ledge-flames
[N7]: ROADMAP_MAPPING.md#n7-fire-f2-fire-glow-reach
[N8]: ROADMAP_MAPPING.md#n8-fire-f3-smoke-rows-darker-see-through
[N9]: ROADMAP_MAPPING.md#n9-fire-f4-napalm-and-missile-trails
[N10]: ROADMAP_MAPPING.md#n10-fire-f5-car-fire-and-dark-tooths-head-fire
[N11]: ROADMAP_MAPPING.md#n11-resume-session-b-coordination
[N12]: ROADMAP_MAPPING.md#n12-two-pc-online-test
[N13]: ROADMAP_MAPPING.md#n13-research-the-games-own-difficulty-system
[N14]: ROADMAP_MAPPING.md#n14-scripted-driver-plays-matches-against-the-cpu-with-metrics
[N15]: ROADMAP_MAPPING.md#n15-level-guides-tactics-and-ai-notes-per-level-a-harder-ai
[N16]: ROADMAP_MAPPING.md#n16-enemy-prototype-vehicles
[N17]: ROADMAP_MAPPING.md#n17-prototype-test-levels
[N18]: ROADMAP_MAPPING.md#n18-level-structure-study
[D1]: ROADMAP_MAPPING.md#d1-tunnel-road-seam
[D2]: ROADMAP_MAPPING.md#d2-hud-text-colour-on-front-end-menus
[D3]: ROADMAP_MAPPING.md#d3-fullscreen-checks-of-x96n-x96p
[D4]: ROADMAP_MAPPING.md#d4-online-rows-of-x96d-x96p-need-two-pcs
[D5]: ROADMAP_MAPPING.md#d5-random-names-from-the-owners-list
[D6]: ROADMAP_MAPPING.md#d6-hide-the-200-text-size-option
[D7]: ROADMAP_MAPPING.md#d7-head-on-thumper-wheels-that-turn-replaced-by-f9
[D8]: ROADMAP_MAPPING.md#d8-head-on-thumper-gun-positions
[D9]: ROADMAP_MAPPING.md#d9-how-head-on-harbor-city-and-rogue-trip-cars-enter-the-real-game
[D10]: ROADMAP_MAPPING.md#d10-rogue-trip-cars-car-select-picture-see-through-rotor-and-fan-cards-one-sided-fins
[D11]: ROADMAP_MAPPING.md#d11-car-flicker-exact-sort-fix
[F1]: ROADMAP_MAPPING.md#f1-host-migration
[F2]: ROADMAP_MAPPING.md#f2-ai-difficulty-1-10
[F3]: ROADMAP_MAPPING.md#f3-fullscreen-alt-tab-still-freezes-online
[F4]: ROADMAP_MAPPING.md#f4-camera-view-4-far-view-may-freeze-online
[F5]: ROADMAP_MAPPING.md#f5-tm1-jet-moto-and-warhawk-content
[F6]: ROADMAP_MAPPING.md#f6-more-head-on-harbor-city-and-rogue-trip-cars-as-real-cars
[F7]: ROADMAP_MAPPING.md#f7-housekeeping
[F8]: ROADMAP_MAPPING.md#f8-keep-the-test-rules
[F9]: ROADMAP_MAPPING.md#f9-prototype-vehicle-templates-in-blender-back-into-t0dpc-and-t0tpc
[B1]: ROADMAP_MAPPING.md#b1-colors-options
[B2]: ROADMAP_MAPPING.md#b2-glow-fx
[B3]: ROADMAP_MAPPING.md#b3-text-size
[B4]: ROADMAP_MAPPING.md#b4-name-tags
[B5]: ROADMAP_MAPPING.md#b5-online-esc-menu-and-host-left-page
[B6]: ROADMAP_MAPPING.md#b6-frame-pacing-window-and-desktop-modes
[B7]: ROADMAP_MAPPING.md#b7-shadows-x97k-x97l-fixes
[B8]: ROADMAP_MAPPING.md#b8-bigger-model-data-block-bigdpc-x97m
[B9]: ROADMAP_MAPPING.md#b9-debug-menu-and-god-mode
[B10]: ROADMAP_MAPPING.md#b10-directplay-over-vpn-install-kits
