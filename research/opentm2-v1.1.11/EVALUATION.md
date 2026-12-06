# Evaluation: what OpenTM2 v1.1.11 means for the TM2 PC mod

> DRAFT in progress (2026-12-05): the sections marked "pending" are filled in from the verified syntheses when they
> finish.

**OpenTM2 is the most useful outside resource the TM2 PC mod has had, in two different ways.**

- **As documentation.** OpenTM2, and the TM2 decompilation behind it, explains how the game works: car stats, the
  computer drivers' personalities and difficulty formulas, routes and level files, weapons, the radar and the camera
  views. Static checks of the mod's own exe show that this knowledge applies to the 1997 PC version:
  - the PC exe keeps every car's stats in the same structure, with the same values, as the PlayStation game;
  - it loads the same `TERRAIN` route, section and surface files that OpenTM2 decodes.
- **As a platform.** OpenTM2 already does much of what the mod is blocked on in the closed PC exe:
  - a real depth buffer, high resolutions and widescreen, and HD textures;
  - menus that draw like any other frame;
  - rollback online play with a server browser;
  - four-player split screen and 16-car matches;
  - mod support for new cars and arenas, and deterministic tests.

It is not a drop-in replacement. It runs the PlayStation code, needs the player's own PlayStation disc, and has none of
the mod's own features: COLORS, GLOW FX, the day-night cycle, tunnel shading, FX Studio.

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
  - Graphics, sound and input go through PSY-Z and SDL3, with 33 patches of OpenTM2's own
    ([04](subsystems/04-rendering-core.md), [05](subsystems/05-rendering-patches-late.md)).
  - The patches add precise vertices and seam fixes, a depth buffer, HD textures taken from the 1997 PC version, and
    Vulkan/Direct3D 12 output.
- **Gameplay and modes.**
  - Online play with rollback netcode, a lobby and master server, ranked statistics, voice chat
    ([12](subsystems/12-netcode.md), [13](subsystems/13-master-server-ranked.md)).
  - Up to four players in split screen and 16 cars ([09](subsystems/09-ui-modes-local-play.md)).
  - New match types and tournaments: Deathmatch, Juggernaut, Gun Game, Hunted, King of the Hill, teams, Survival.
  - Profiles and feats ([14](subsystems/14-profiles-feats.md)); kill cam, replays and a photo mode with rewind
    ([11](subsystems/11-vplus-features-routes-hud.md)).
- **Vanilla Plus:** 51 switchable fixes and balance rules (52 are defined; one is retired), with an "Original" preset that plays as the PlayStation game
  ([10](subsystems/10-vplus-fixes-balance-ai.md)).
- **Mods:** new characters, skins and arenas ([15](subsystems/15-mods-system.md)).
- **Tooling:** a large test and QA harness with recorded baselines ([16](subsystems/16-tests-qa-perf.md)), and a
  self-updater ([01](subsystems/01-build-release-updater.md)).
- **The project moves fast.**
  - v1.0.0 came out on 2026-11-20 and v1.1.11 on 2026-12-05: 23 versions in 15 days.
  - The author also keeps a decompilation of the game, and a partial one of Rogue Trip ("the same engine family").

## The headline finding: the knowledge carries over to the PC exe

The main question was whether facts about the PlayStation code help a mod of the PC exe. To test it, the mod's x97n
test-kit exe was disassembled (never run) and compared with OpenTM2's documentation.

**Car stats** ([rosetta/01](rosetta/01-car-stats.md)):

- The PC exe's car stats function (`0x43846C`, Thumper's case at the `0x438B21` the roadmap knew) fills the same
  stats block as the PlayStation game.
- 23 of the 24 fields OpenTM2 documents sit at the same offsets and hold the PlayStation values. Acceleration sits 4
  bytes earlier.
- The car type codes are the same.
- The computer drivers' personality fields are now located for every car: hunt, attack and flee chances and times,
  retaliate, pass and patience.

**Levels and routes:**

- The PC exe loads `TERRAIN\<level>.PTS`, `.GRP` and `.RMP`, the same route, section and surface files the PlayStation
  game loads.
- OpenTM2 ships readers that decode those files (`tools/routes/`).

**More pilots** on the AI and difficulty, the weapons, the level loaders, the radar and the camera views:
see [rosetta/](rosetta/README.md). The status is pending.

So the cost of several roadmap items drops sharply. The AI difficulty work (N13), enemy prototypes (N16), the level
structure study and prototype levels (N17, N18) and the radar colours (N5) can start from documented structures
instead of fresh reverse engineering. Every fact still has to be checked in the PC exe, as the acceleration offset
shows.

## How OpenTM2 helps the current roadmap

Pending: a summary of [ROADMAP_MAPPING.md](ROADMAP_MAPPING.md).

## Features the TM2 PC mod lacks entirely

Pending: a summary of [FEATURE_GAPS.md](FEATURE_GAPS.md).

## What OpenTM2 lacks that the TM2 PC mod has

Pending: a summary of [FEATURE_GAPS.md](FEATURE_GAPS.md), section 2.

## Strategy

Pending: a summary of [STRATEGY.md](STRATEGY.md).

## Risks and caveats

- **Addresses and code do not transfer.** OpenTM2's addresses are PlayStation addresses, and its code runs PlayStation
  code. Every fact has to be found again in the PC exe ([rosetta/](rosetta/README.md),
  [H03](handoffs/H03-ps1-pc-rosetta-stone.md)).
- **The best knowledge is in the decompilation, which these archives do not contain.** OpenTM2 cites its documents
  (`CAR_STATS.md`, the AI notes, `RETAIL_BUGS.md` and others) without including them. Reading the decomp is the next
  step ([H01](handoffs/H01-decomp-and-psyz-survey.md)), and needs the owner's approval to attach it.
- **Game files.** OpenTM2 ships no game files and builds everything from the player's own discs. The mod's public test
  kits include a patched game exe ([H13](handoffs/H13-distribution-without-game-files.md)).
- **Licences.** OpenTM2's code is MIT and must be credited when reused. The Flexure glyph atlas is not MIT: it may be
  used only inside OpenTM2 and its derivatives.
- **Pace.** Upstream ships several versions a day, so these notes describe v1.1.11. Recheck facts against the newest
  version before building on them.
- **Updater.** OpenTM2's self-updater installs the newest GitHub release without a hash or signature check
  ([17](subsystems/17-windows-release-binary.md)). This matters only when running it on a PC.

## What happens next

- [CHECKLISTS.md](CHECKLISTS.md) holds the task checklists by workstream.
- [handoffs/](handoffs/README.md) holds 15 work packages for future sessions, indexed in the [README](README.md#handoffs).
- The decisions that need the owner are in [QUESTIONS.md](QUESTIONS.md).
