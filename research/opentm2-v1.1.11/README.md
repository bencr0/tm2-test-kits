# OpenTM2 v1.1.11: evaluation for the TM2 PC mod

**This folder is a deep dive into the three OpenTM2 v1.1.11 archives (the source release twice, plus the Windows x64
build), written for the TM2 PC mod.** It covers:

- what OpenTM2 is and how every part of it works;
- how it helps the mod's roadmap;
- which features the mod lacks entirely;
- the game knowledge OpenTM2 holds, and how that knowledge was found again in the 1997 PC exe;
- task checklists, and handoffs that let future sessions continue the work.

Start with the [evaluation](EVALUATION.md), then the [questions for the owner](QUESTIONS.md).

OpenTM2 is a PC port of the PlayStation Twisted Metal 2, by Tokatta007 (`github.com/Tokatta007/OpenTM2`). Its own
code and docs are MIT-licensed. The TM2 PC mod patches the 1997 Windows version of the game instead. The two share the
game's original code lineage, but not its addresses.

## Documents

| Document | What it answers |
|---|---|
| [EVALUATION.md](EVALUATION.md) | The verdict, the top opportunities, the risks and the recommendation, on a few pages |
| [QUESTIONS.md](QUESTIONS.md) | The decisions only the owner can make: archive handling, direction, collaboration, distribution |
| [ARCHIVE_INVENTORY.md](ARCHIVE_INVENTORY.md) | Exactly what the three uploads contain: hashes, sizes, missing submodules, licensing |
| [ROADMAP_MAPPING.md](ROADMAP_MAPPING.md) | For every roadmap item (N1-N18, D1-D11, F1-F9) and built feature area: what OpenTM2 offers, how to reuse it, next steps |
| [FEATURE_GAPS.md](FEATURE_GAPS.md) | What OpenTM2 has that the mod lacks entirely, what the mod has that OpenTM2 lacks, and what neither has |
| [GAME_KNOWLEDGE.md](GAME_KNOWLEDGE.md) | The game knowledge encoded in OpenTM2, by topic, and the method for finding it in the PC exe |
| [STRATEGY.md](STRATEGY.md) | Keep patching, adopt OpenTM2, hybrid, or collaborate: costs, risks and a recommendation |
| [CHECKLISTS.md](CHECKLISTS.md) | The complex task checklists by workstream, with dependencies and owner decision points |
| [rosetta/](rosetta/README.md) | Verified pilots that locate PlayStation facts in the PC exe, the address map and the static-analysis tools |
| [handoffs/](handoffs/README.md) | Self-contained work packages for future sessions, and the protocol for picking one up |

## Subsystem notes

Each note covers one part of the OpenTM2 source. Every note has the same sections:

- a summary;
- the files;
- how it works;
- the features;
- the game knowledge;
- quality;
- relevance to the TM2 PC mod;
- open questions;
- a task checklist.

Together the notes cover all 377 files of the source release. The notes cite OpenTM2 as `path:line` in the v1.1.11
source.

| Note | Covers |
|---|---|
| [01 Build, release, updater](subsystems/01-build-release-updater.md) | Top-level docs, CMake build, settings, first-run setup, release packing, the self-updater, RecompLauncher |
| [02 Recompiler and runtime](subsystems/02-recompiler-runtime.md) | The MIPS-to-C static recompiler, rebasing, the function inventory, the PS1 CPU/BIOS/hardware runtime, fixtures |
| [03 Hybrid build and decomp hooks](subsystems/03-hybrid-decomp.md) | The release "hybrid" build from TM2-Decomp C, the port hooks patch, the A/B checker, build comparisons |
| [04 Rendering core](subsystems/04-rendering-core.md) | GPU and GTE emulation, the PSY-Z backend, precise vertices, frame interpolation, the render plan |
| [05 Renderer and SDL patches](subsystems/05-rendering-patches-late.md) | The 33 PSY-Z patches and the SDL patches: depth buffer, seams, HD textures, Vulkan/D3D12, scaling |
| [06 Audio, video and input](subsystems/06-audio-video-input.md) | CD and XA audio, movies (MDEC), music, controllers, mod audio and video |
| [07 Assets, disc and UI build](subsystems/07-assets-disc-uibuild.md) | Disc reading, art tools, the HD menu builder, use of the 1997 PC version's files, portraits |
| [08 Options menus](subsystems/08-ui-options.md) | The 20,000-line options and menus module: pages, modes, online menus |
| [09 UI drawing, modes and local play](subsystems/09-ui-modes-local-play.md) | Drawing, fonts, menu fibers, photo mode, custom battles, local multiplayer |
| [10 Vanilla Plus fixes, balance and AI](subsystems/10-vplus-fixes-balance-ai.md) | The switchable fixes, the balance rules, AI changes, car tables, mod cars |
| [11 Kill cam, replays, HUD and routes](subsystems/11-vplus-features-routes-hud.md) | Kill cam, replays, mirrors, world marks, HUD layout, secret-arena routes, hills |
| [12 Netcode](subsystems/12-netcode.md) | UDP, sessions, rollback, game-state snapshots, desync checks, lobby, voice |
| [13 Master server and ranked play](subsystems/13-master-server-ranked.md) | The master server, relays, ranked stats and their formats |
| [14 Profiles and feats](subsystems/14-profiles-feats.md) | Player profiles, saves, feats and battle statistics |
| [15 Mods](subsystems/15-mods-system.md) | Character, skin and arena mods: files, limits, checks, online transfer |
| [16 Tests, QA and performance](subsystems/16-tests-qa-perf.md) | Test baselines, fixtures, performance tools, issue templates |
| [17 Windows release binaries](subsystems/17-windows-release-binary.md) | Static analysis of `OpenTM2.exe` and `tm2pc.exe`: toolchain, imports, embedded tables, runtime surface |

## Handoffs

Each handoff is a work package a new session can pick up without this conversation. Follow the
[protocol](handoffs/README.md), which covers claiming, reading the inputs, working the checklist and handing back.
Update the status here when it changes.

| ID | Handoff | Roadmap | Needs | Status |
|---|---|---|---|---|
| H01 | [Attach and survey TM2-Decomp and PSY-Z](handoffs/H01-decomp-and-psyz-survey.md) | N13-N18, all exe work | Read access to the two repositories (owner approval) | open |
| H02 | [The game's AI and difficulty system; an AI DIFFICULTY 1-10 spec](handoffs/H02-ai-difficulty-system.md) | N13, F2, N4, N16 | The rosetta pilots; H01 helps | open |
| H03 | [PS1-to-PC Rosetta stone: the address map](handoffs/H03-ps1-pc-rosetta-stone.md) | All exe items | A copy of the PC exe; Python with pefile/capstone (Ghidra optional) | open (pilots 01-04 done or running) |
| H04 | [Level formats, the level structure study and prototype levels](handoffs/H04-level-formats-and-structure-study.md) | N17, N18, D1 | The owner's PC game files (TERRAIN, LEVELDB) | open |
| H05 | [Car models, new car slots, the prototype vehicle pipeline](handoffs/H05-car-pipeline-and-new-car-slots.md) | D9, F6, F9, D10, D7, D8, N16 | Session B's converters; H03 | open |
| H06 | [Rendering: seams, depth, blending, HD textures, resolution](handoffs/H06-rendering-fixes-transfer.md) | D1, D11, N6-N10, graphics wishes | H03 | open |
| H07 | [Online: rollback, sessions, master server, host migration, freezes](handoffs/H07-online-architecture.md) | F1, F3, F4, N12, D4 | Two PCs for tests | open |
| H08 | [Faster deterministic testing for the build chains](handoffs/H08-deterministic-testing.md) | F8 | The owner's test kit | open |
| H09 | [Hands-on evaluation of OpenTM2](handoffs/H09-hands-on-opentm2-evaluation.md) | Strategy | The owner's Windows PC and PS1 USA disc | open (owner) |
| H10 | [AI playtests and metrics on OpenTM2](handoffs/H10-ai-playtest-bot-on-opentm2.md) | N14, N15, N16, F2 | H09 | open |
| H11 | [If adopting: port the mod's unique features into OpenTM2](handoffs/H11-port-pc-mod-features-to-opentm2.md) | All feature areas | The owner's decision (QUESTIONS C1) | open (decision) |
| H12 | [Collaboration with the OpenTM2 project](handoffs/H12-collaboration-and-upstream.md) | Strategy | The owner's decision (QUESTIONS D1) | open (decision) |
| H13 | [Release kits without shipping a modified game exe](handoffs/H13-distribution-without-game-files.md) | Release process | The owner's decision (QUESTIONS D2) | open (decision) |
| H14 | [New match types and more players in the PC exe](handoffs/H14-match-modes-and-local-multiplayer.md) | Feature gaps, F1, F3 | The players and match rules pilot (rosetta/08) | open |
| H15 | [Audio: music without the CD, sound options and sound replacement](handoffs/H15-audio-and-music.md) | Feature gaps (audio) | The audio pilot (rosetta/09); the owner's own game files | open |

## How this evaluation was made

- **Extraction.** The archives were extracted into empty folders and studied statically. Nothing from them was built
  or run. The two source archives are byte-identical.
- **Subsystem notes.** Seventeen reader agents worked in parallel, one per OpenTM2 subsystem (sixteen for the source,
  one for the Windows binaries); an eighteenth summarised the project's own pages privately. Each read its files
  completely and wrote one note.
- **Fact-check of every note.** An independent agent checked about 60 load-bearing claims of each note against the
  source and fixed what was wrong: 1,047 claims checked, 270 fixed (26%).
- **Rosetta pilots.** Nine static disassemblies of the mod's own x97n test-kit exe tested whether the PlayStation
  knowledge holds for the PC version. The car stats pilot was done firsthand. For pilots 02-09, an independent agent
  re-derived every finding from the exe (144 findings: 110 confirmed, 34 corrected, none refuted), and the session
  lead re-checked the headline addresses by hand.
- **Syntheses.** One agent wrote each synthesis (roadmap mapping, feature gaps, game knowledge, strategy). Two
  independent verifiers then checked its key claims, one against the source and one for applicability to the PC exe,
  and a third agent fact-checked 67 to 130 further claims per document (382 in all, 60 fixed).
- **Checklists and handoffs.** One agent wrote the checklists and three agents the fifteen handoffs. Each output was
  fact-checked, then a coverage critic and an accuracy critic reviewed the whole folder, and their findings were
  applied.

The rules for this folder:

- No personal details of the owner or anyone around the project. Public names of upstream projects and their
  authors appear only as credits and repository links (OpenTM2 by Tokatta007, PSY-Z, Opus), as their licences ask.
- No game files and no game-derived bulk data.
- OpenTM2 is credited wherever its code or decoded formats are quoted.

See the [handoff rules](handoffs/README.md#rules-for-every-handoff).
