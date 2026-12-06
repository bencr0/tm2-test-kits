# Evaluation: what OpenTM2 v1.1.11 means for the TM2 PC mod

**OpenTM2 is the most useful outside resource the TM2 PC mod has had. Its biggest value is as documentation: the
1997 PC exe turned out to be the PlayStation game's code, recompiled, so OpenTM2's knowledge of the PlayStation game
applies to the mod's exe almost everywhere it was tested.** Nine static checks of the mod's own exe found the car
stats, the computer drivers and the difficulty system, the weapons, the level and route files, the radar, the draw
order, the car slots, the match rules and the sound code, with the PlayStation's layouts and numbers. OpenTM2 bears
on 26 of the 38 roadmap items, and most of the 13 it helps most now start from a located patch point instead of a
search.

OpenTM2 is also a modern platform with features the closed exe can hardly get: rollback online play, four-player
split screen, 16-car matches, kill cams and replays, mod support and a deterministic test harness. It is not a
drop-in replacement. It runs the PlayStation game, needs every player's own PlayStation disc, and has none of the
mod's own work: the lighting and colour layer, the CRT look, FX Studio, the text sizes and the name tags.

**Recommendation:** keep building on the PC exe and use OpenTM2, with the decompilation behind it, as the map of the
game's code. Collaborate lightly with the OpenTM2 author once the test kits stop shipping a modified game exe.
Decide whether to move online play to OpenTM2 after the owner has played it for an evening. The decisions are in
[QUESTIONS.md](QUESTIONS.md).

## What was in the uploads

- **Two source archives** of OpenTM2 v1.1.11. The zip and the tar.gz are byte-identical: 377 files, MIT for OpenTM2's
  own code.
- **The Windows x64 release:** a 70 MB `OpenTM2.exe`, a small launcher, fonts, art and the mod guides.
- **Missing:** no game files are included. Three submodules are empty, so the source cannot be built from these
  archives alone: the TM2 decompilation, the PSY-Z renderer library and Opus.
- Details, hashes and licensing are in the [archive inventory](ARCHIVE_INVENTORY.md).

## What OpenTM2 is

- **A PC port of the PlayStation Twisted Metal 2 (USA).** It runs the game's own code on a native Windows runtime.
  - **Recompiled build.** A static recompiler turns the MIPS code of the player's `SCUS_943.06` into C
    ([02](subsystems/02-recompiler-runtime.md)).
  - **Hybrid build.** The release build instead compiles the matching C of the TM2 decompilation, with OpenTM2's hooks
    ([03](subsystems/03-hybrid-decomp.md)).
- **A runtime that stands in for the PlayStation hardware.**
  - Graphics, sound and input go through PSY-Z and SDL3, with 35 patches of OpenTM2's own (33 for PSY-Z, 2 for SDL)
    ([04](subsystems/04-rendering-core.md), [05](subsystems/05-rendering-patches-late.md)).
  - The patches add precise vertices and seam fixes, a depth buffer, HD textures taken from the 1997 PC version, and
    Vulkan/Direct3D 12 output.
- **Gameplay and modes.**
  - Online play with rollback netcode, a lobby and master server, ranked statistics, voice chat
    ([12](subsystems/12-netcode.md), [13](subsystems/13-master-server-ranked.md)).
  - Up to four players in split screen and 16 cars ([09](subsystems/09-ui-modes-local-play.md)).
  - New match types and tournaments: a respawning Deathmatch, Juggernaut, Gun Game, Hunted, King of the Hill, teams,
    Survival.
  - Profiles and feats ([14](subsystems/14-profiles-feats.md)); kill cam, replays and a photo mode with rewind
    ([11](subsystems/11-vplus-features-routes-hud.md)).
- **Vanilla Plus:** 51 switchable fixes and balance rules (52 are defined; one is retired), with an "Original" preset
  that plays as the PlayStation game ([10](subsystems/10-vplus-fixes-balance-ai.md)).
- **Mods:** new characters, skins and arenas ([15](subsystems/15-mods-system.md)).
- **Tooling:** a large test and QA harness with recorded baselines ([16](subsystems/16-tests-qa-perf.md)), and a
  self-updater ([01](subsystems/01-build-release-updater.md)).
- **The project moves fast.**
  - v1.0.0 came out on 2026-11-20 and v1.1.11 on 2026-12-05: 23 versions in 15 days.
  - The author also keeps a decompilation of the game, and a partial one of Rogue Trip ("the same engine family").

## The headline finding: the PC exe is the PlayStation game underneath

The main question was whether facts about the PlayStation code help a mod of the PC exe. Nine pilots disassembled the
mod's x97n test-kit exe (never ran it) and looked for what OpenTM2 documents. An independent agent re-derived every
finding of pilots 02-09: none was refuted, and 34 of 144 were corrected in detail. The session lead re-checked the
headline addresses by hand. Details and the full address map: [rosetta/](rosetta/README.md).

| Pilot | What carried over | What it unlocks |
|---|---|---|
| [01 Car stats](rosetta/01-car-stats.md) | The stats block, its values and the car type codes: 23 of 24 fields | Enemy prototypes (N16), per-car AI personality |
| [02 AI and difficulty](rosetta/02-ai-and-difficulty.md) | The difficulty byte, the fire-interval and fire-chance formulas, the mood roll, the level rules. Plus a speed and handling percentage per difficulty (75/120/140) that OpenTM2 does not document | AI DIFFICULTY 1-10 (N13, F2), the OPPONENT AI fix (N4) |
| [03 Weapons](rosetta/03-weapons-and-specials.md) | The weapon block, damage per shot, special recharges, three of four retail bugs | Balance options, gun positions (D8) |
| [04 Levels and routes](rosetta/04-levels-and-routes.md) | The same `TERRAIN` route, section and surface files, loaders and limits. The mod's lab levels already load their own files | The level study (N18), prototype levels (N17) |
| [05 Radar, views, HUD text](rosetta/05-radar-views-hud.md) | The radar rule, records and per-car colour switch. The stock camera code skips the far view's update in a network game | Radar colours (N5), the far view freezing online (F4) |
| [06 Car slots](rosetta/06-car-slots-and-car-files.md) | The 15 car numbers, `CARSDB` loading and model install. The mod already adds cars on a base car, as OpenTM2 does | Imported cars (D9, F6) |
| [07 Draw order and depth](rosetta/07-draw-order-and-depth.md) | The ordering tables and slot formula, so car flicker has the same cause. Every Direct3D vertex already carries depth, but no depth buffer is made | Car flicker (D11), a depth buffer for real depth effects |
| [08 Players and match rules](rosetta/08-players-cars-and-match-rules.md) | The round rules, 15 car slots, 8 players, DirectPlay with host migration on | New match types, host migration (F1) |
| [09 Audio and music](rosetta/09-audio-and-music.md) | The PlayStation's sound calls and music choice, re-hosted on DirectSound and CD audio | Music from files, separate volumes |

Two rules come out of it. **Data layouts and constants carry over; addresses and whole records do not** (a PC car
object is laid out differently around the same stats block). **Check each timer's unit:** the special recharge counts
60 Hz ticks on the PC, three per PlayStation step, so it is 3 times OpenTM2's number, while the AI mood times and the
freeze keep their numbers and shot and bullet lives count frames ([GAME_KNOWLEDGE](GAME_KNOWLEDGE.md), section 2). One
exception is still open: the fire interval's base is 300 on the PC against OpenTM2's 80, which the decompilation
should settle.

## How OpenTM2 helps the current roadmap

Full mapping, item by item: [ROADMAP_MAPPING.md](ROADMAP_MAPPING.md).

- **OpenTM2 bears on 26 of the 38 roadmap items, 13 of them strongly, almost always as documentation.**
- **Located patch points:** N4 (OPPONENT AI fix), N5 (radar colours), N13 and F2 (difficulty), N16 (enemy
  prototypes), N17 and N18 (levels), D2 (front-end text colour), D9 and F6 (imported cars) and D11 (car flicker). D8
  (gun positions) and F4 (far view online) also start from located code.
- **Ready designs:** N12 (the two-PC test) and N14 (bot metrics) can borrow OpenTM2's state hashes and test method.
- **Effort:** the desk research for N4, N5 and N13 is largely done. What remains is reading memory in game with the
  scripted test kit (two PCs for F4), then small patches. The large items (F1, F6, F9) stay large, with fewer unknowns.
- **Where OpenTM2 does not help:** the lighting and colour work (OpenTM2 has no lighting, no colour options and no
  fog), project chores (N2, N11, F7) and the mod's own designs (N7, D5).
- **What does not carry over:** OpenTM2's rollback code, the PlayStation's near-polygon cutting, its render limits and
  its camera-view table.

## Features the TM2 PC mod lacks entirely

Full list, with feasibility for each: [FEATURE_GAPS.md](FEATURE_GAPS.md).

- **OpenTM2 has more than sixty features the mod lacks**, from rollback online play and a server browser to six match
  types, local play for 3-4 players, a depth buffer, true widescreen, music from files, mods, profiles and a
  deterministic test harness.
- **About a third are practical in the 1997 exe**, mostly starting from patch points the pilots found:
  - music from files, with separate music and effects volumes;
  - a respawning Deathmatch, Gun Game and King of the Hill (the original game already has a two-player Deathmatch);
  - OpenTM2's retail-bug fixes, as switchable rows;
  - a deterministic test mode and an outside stats tracker;
  - kits that ship a patch instead of a modified exe.
- **Practical to hard:** a depth buffer (the vertices already carry depth), Hor+ widescreen (the mod already has an
  x-squeeze hook), host migration that keeps the match going, 16-car matches.
- **Only by adopting OpenTM2:** rollback, automatic resync, joining a running match, more than 8 online players, the
  kill cam, replays and rewind. They all need a game whose whole state can be saved and replayed, which the 1997 exe
  is not.

The feature gaps document ranks them. Its top five: AI difficulty 1-10, a level survey tool, a two-PC state log before
the online test, a deterministic test mode, and music from files (an offer; the owner has recorded no audio wish).

## What OpenTM2 lacks that the TM2 PC mod has

- Day and night, tunnel light and fire glow, the COLORS page and the in-game CRT look.
- FX Studio and its ReShade and dgVoodoo2 layer.
- Text sizes for menus and messages, and name tags that hide behind walls.
- The DEBUG and CHEATS pages.
- A car-import pipeline and black-box scripted game tests.
- The 1997 PC version itself: its look, its rules and its files.

OpenTM2's source was searched for each of these; its nearest features are a HUD size setting, sharp menus and name
markers without an occlusion test. Switching would lose them until they were rebuilt
([FEATURE_GAPS.md](FEATURE_GAPS.md), section 2).

## Strategy

Full comparison: [STRATEGY.md](STRATEGY.md).

| Option | Verdict |
|---|---|
| **A. Keep patching the PC exe, mine OpenTM2** | **Yes, now.** The pilots made it much cheaper. |
| **B. Adopt OpenTM2 as the new base** | **Not now.** Revisit only if the hands-on test is positive, both players own the disc, the author welcomes contributions, and a one-feature pilot is clearly cheaper there. |
| **C. Hybrid** | **Decide after the hands-on test, online first:** the owner and the friend could play OpenTM2 online with no code at all. |
| **D. Collaborate with the OpenTM2 author** | **Yes, after the kits change** to patches. |

A private fork would be alone online: OpenTM2 matches players by a hash of the exact exe. Sharing its players means
contributing to the official build.

## Recommended next steps

1. **Answer the questions** in [QUESTIONS.md](QUESTIONS.md), above all: the direction (C1), the PlayStation disc (B1)
   and attaching the decompilation (C3).
2. **Next build chain:** AI difficulty (N13) or the level study (N18). Both now start from located code
   ([H02](handoffs/H02-ai-difficulty-system.md), [H04](handoffs/H04-level-formats-and-structure-study.md)).
3. **Before the two-PC test (N12):** add the state log, test the far-view patch candidate (F4), and check a lead the
   radar pilot found: the mod's own wrapper `0xE12E30` skips the world update in network games while a game-state
   word is set, where the stock code would still run it ([pilot 05](rosetta/05-radar-views-hud.md),
   [H07](handoffs/H07-online-architecture.md)).
4. **Attach TM2-Decomp read-only** and survey it ([H01](handoffs/H01-decomp-and-psyz-survey.md)): it holds the docs
   OpenTM2 cites but does not ship, and it settles open questions such as the fire-interval base.
5. **One evening with OpenTM2** if the PlayStation disc is available
   ([H09](handoffs/H09-hands-on-opentm2-evaluation.md)).
6. **Switch the kits to patches** ([H13](handoffs/H13-distribution-without-game-files.md)).

## How this evaluation was checked

- **Subsystem notes:** one reader per subsystem, then an adversarial fact-check of each note. Of 1,047 claims
  checked, 270 (26%) were fixed: 85 overstated, 73 wrong, 60 wrong citations, 39 wrong roadmap mappings and 13
  unsupported.
- **Pilots:** each finding re-derived from the exe by an independent agent, then fixed; the session lead re-checked
  the headline addresses by hand.
- **Syntheses:** two verifiers per document (source evidence, and applicability to the PC exe), then a fact-check of
  30 or more further claims: 382 checked, 60 fixed.
- **Handoffs and checklists:** fact-checked per file, then reviewed by a coverage critic and an accuracy critic.

## Risks and caveats

- **Addresses and code do not transfer.** Every fact has to be found again in the PC exe, as the pilots did, and
  every pilot address still needs an in-game check with the scripted kit.
- **The x97n exe is not stock.** The mod moved arrays and rewrote about 1,045 operands in place. Values called
  "stock" need a recheck on an unmodified 1997 exe.
- **The best knowledge is in the decompilation, which these archives do not contain.** OpenTM2 cites its documents
  (`CAR_STATS.md`, the AI notes, `RETAIL_BUGS.md` and others) without including them. Attaching it needs the owner's
  approval ([H01](handoffs/H01-decomp-and-psyz-survey.md)).
- **Game files.** OpenTM2 ships no game files and builds everything from the player's own discs. The mod's public test
  kits include a patched game exe ([H13](handoffs/H13-distribution-without-game-files.md)).
- **Licences.** OpenTM2's code is MIT and must be credited when reused. The Flexure glyph atlas is not MIT: it may be
  used only in OpenTM2 and its derivatives. The licence of some hand-drawn art is unclear.
- **Pace.** Upstream ships several versions a day, so these notes describe v1.1.11. Recheck facts against the newest
  version before building on them.
- **Updater.** OpenTM2's self-updater installs the newest GitHub release without a hash or signature check
  ([17](subsystems/17-windows-release-binary.md)). This matters only when running it on a PC.

## What happens next

- [CHECKLISTS.md](CHECKLISTS.md) holds the task checklists by workstream.
- [handoffs/](handoffs/README.md) holds 15 work packages for future sessions, indexed in the [README](README.md#handoffs).
- The decisions that need the owner are in [QUESTIONS.md](QUESTIONS.md).
