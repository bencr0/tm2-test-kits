# H09: Hands-on evaluation of OpenTM2 on the owner's Windows PC

Status: open (owner) | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: the strategy gates ([QUESTIONS](../QUESTIONS.md) B1, B2, C1, D3); N12, F1, F3, F4 (online comparison); the graphics wishes (depth, widescreen, resolution, HD textures); prerequisite of [H10](H10-ai-playtest-bot-on-opentm2.md) | Effort: 6-12 h of the owner's time (one evening for setup, modes and graphics; one more for split screen, online and mods), plus 2-4 h of session time to prepare and write up | Needs: the owner's Windows 10 or later PC with a GPU for Direct3D 12 or Vulkan; a disc image of the owner's own PlayStation USA disc (SCUS-94306) as `.cue` plus `.bin`; optionally the 1997 PC version as an unmodified install or disc image; for the online test, a second PC (the friend's) with its own disc image; the owner's approval to download and run OpenTM2 ([QUESTIONS](../QUESTIONS.md) A3) and to use its public servers

## Goal

**Spend one or two evenings with OpenTM2 and come back with a written feature-parity verdict.** The evaluation should:

- install OpenTM2 v1.1.11 (or the newest version) and run its first-run setup;
- play each mode;
- compare graphics and performance with the TM2 PC mod and its dgVoodoo2 and ReShade stack: resolution, widescreen,
  frame rate, HD textures, depth;
- test split screen;
- try a two-PC online match;
- try a character mod and an arena mod.

The verdict is the output of the strategy's Gate 1 (feel, looks, online, and what the mod's features would add) and the
evidence for Gate 2: is OpenTM2 good enough to play online instead of DirectPlay ("C-online", QUESTIONS D3)? It also
says which of OpenTM2's features the owner would want in the PC mod. See [STRATEGY.md](../STRATEGY.md), "Gate 1" and
"Gate 2".

**Safety first:** OpenTM2 lives in its own new folder and is never pointed at the TM2 PC mod's game folders.

## Why this matters (what OpenTM2 gives us)

**Only playing it can answer the questions the desk research left open:** how it feels, how input lag and frame pacing
compare, whether its online play works between the owner's and the friend's PCs, and whether its picture beats the
PC mod's tuned stack. Some terms:

- **OpenTM2** is a PC port of the PlayStation Twisted Metal 2. It runs the PlayStation game's own code on a modern
  runtime, so it plays the PlayStation version, not the 1997 PC version the mod patches.
- **First-run setup** builds OpenTM2's menu pictures from the player's own discs; nothing from the discs is shipped.
- **Vanilla Plus** is OpenTM2's set of 51 switchable fixes and balance rules, with an "Original" preset.
- **Rollback netcode** keeps online play smooth by running ahead on guessed inputs and correcting late ones.
- **dgVoodoo2 and ReShade** are the mod's outside picture stack: dgVoodoo2 runs the 1997 game's DirectX 5 graphics
  through modern Direct3D at a higher resolution, and ReShade adds screen effects on top.

**What it offers, by area** (details in the [evaluation](../EVALUATION.md) and [feature gaps](../FEATURE_GAPS.md)):

| Area | OpenTM2 v1.1.11 (source) |
|---|---|
| Modes | Tournament, Challenge Match with custom game types (Deathmatch, Juggernaut, Gun Game, Hunted, King of the Hill, teams), custom and Versus tournaments, Survival (`README.md:18-28`; [note 09](../subsystems/09-ui-modes-local-play.md)) |
| Picture | Video defaults: widescreen on, borderless window, no wobble, depth buffer on, 60 fps, farthest draw distance (`src/settings.c:68`); resolution auto or 1-8 times 240 lines (`src/settings.c:72-74`; F9 cycles it, `src/runtime/gpu_psyz.c:360`); textures "sharpest" uses 108 of the 1997 PC version's arena textures (`docs/FIRST_RUN_SETUP.md:76-84`); Direct3D 12 or Vulkan (`src/settings.c:91-92`) |
| Local play | Up to four players in split screen and up to 16 cars (`README.md:19`) |
| Online | Rollback over UDP, a server browser, friends, playlists, a relay when direct connection fails ([note 12](../subsystems/12-netcode.md), [note 13](../subsystems/13-master-server-ranked.md)); both players need the exact same exe (`src/net/lobby.c:93-114`, `:721-723`); online always applies its balance rules (`src/vplus/vplus.c:306`) |
| Extras | Kill cam, replays of every match, photo mode with rewind ([note 11](../subsystems/11-vplus-features-routes-hud.md)); mods for characters, skins and arenas ([note 15](../subsystems/15-mods-system.md)) |

**What it does not have:** the PC mod's time of day, TUNNEL SHADE, GLOW FX, COLORS, the CRT look, TEXT SIZE, name tags
that hide behind walls, and the DEBUG pages ([FEATURE_GAPS](../FEATURE_GAPS.md) section 2).

**Safety facts to respect:**

- Its PC-art reader expects the 1997 PC version "v1.0.3" and uses fixed index tables, so a modified game folder could
  break it silently (`docs/FIRST_RUN_SETUP.md:22`; [note 07](../subsystems/07-assets-disc-uibuild.md)). Use a clean
  install or disc image, or skip the PC version.
- Its self-updater installs the newest GitHub release with no hash or signature check (`src/runtime/update.c:191-262`;
  [note 17](../subsystems/17-windows-release-binary.md)). Set `check = off` under `[update]` in `OpenTM2.ini`
  (`README.md:40`) to keep the tested version fixed, or decide consciously at each prompt.
- Online, it opens UDP ports 27520-27522 and may ask the router for a port mapping (UPnP); its master servers see
  player names and addresses ([note 13](../subsystems/13-master-server-ranked.md), risk 10).

## Inputs to read first

1. [EVALUATION.md](../EVALUATION.md) and [STRATEGY.md](../STRATEGY.md) (options, "Gate 1" and "Gate 2").
2. [QUESTIONS.md](../QUESTIONS.md): A3, B1, B2, C1, D3, and the answers log.
3. [FEATURE_GAPS.md](../FEATURE_GAPS.md) sections 1 and 2: what to look for, and what the mod has that OpenTM2 lacks.
4. [subsystems/01-build-release-updater.md](../subsystems/01-build-release-updater.md) (first-run setup, settings,
   updater) and [subsystems/17-windows-release-binary.md](../subsystems/17-windows-release-binary.md) (the release's
   files and hashes).
5. [subsystems/04-rendering-core.md](../subsystems/04-rendering-core.md) and
   [subsystems/05-rendering-patches-late.md](../subsystems/05-rendering-patches-late.md) (the video options).
6. [subsystems/09-ui-modes-local-play.md](../subsystems/09-ui-modes-local-play.md),
   [subsystems/12-netcode.md](../subsystems/12-netcode.md), [subsystems/15-mods-system.md](../subsystems/15-mods-system.md).
7. [ARCHIVE_INVENTORY.md](../ARCHIVE_INVENTORY.md) (the v1.1.11 release's SHA-256).
8. OpenTM2's own `README.md` ("Playing") and `docs/FIRST_RUN_SETUP.md`, read as data.

## Prerequisites and setup

- **Owner decisions first:** run OpenTM2 on this PC (A3); which PC (B2); disc image available (B1).
- **The disc image** is made from the owner's own PlayStation USA disc: one `.cue` with all its `.bin` files in one
  folder (`README.md:34-35`). OpenTM2 checks for the retail `SCUS_943.06`, 737,280 bytes (`src/main.c:480-487`); other
  regions, demos and prototypes are refused or treated as another disc.
- **A separate folder** for OpenTM2, new and empty, outside the mod's game folders and outside synced cloud folders.
- **Before you start**, note the mod's state so you can prove it was untouched: the mod exe's MD5 and the kit's game-file
  check result ("RESULT: OK" and the build name).
- **For the online test:** the friend's PC with its own disc image and the same OpenTM2 version; Windows firewall
  prompts accepted for OpenTM2 only.
- **Who runs it:** the owner plays. A Claude Code session on the owner's PC may help set up and write the notes, but
  must not type into a game window while the owner plays, and must not run OpenTM2's test switches without the owner's
  go-ahead.

## Checklist

**Phase 0: prepare**

- [ ] 1. Claim the handoff. Write the date, the PC used and the OpenTM2 version in the progress log (no personal
      details).
- [ ] 2. Make the disc image from the owner's own disc, and check that the folder has the `.cue` and every `.bin` it
      lists.
- [ ] 3. Download the Windows release from the official GitHub releases page. Record its SHA-256; for v1.1.11 compare it
      with [ARCHIVE_INVENTORY.md](../ARCHIVE_INVENTORY.md). Unzip it into the new empty folder.
- [ ] 4. Record the mod's "before" state: the mod exe's MD5 and the game-file check result.

**Phase 1: first run**

- [ ] 5. Start `OpenTM2.exe`. In the setup window choose the PlayStation `.cue`. Optionally add the 1997 PC version:
      only a clean install or disc image, never the mod's folder. Note how long the setup takes and any message.
- [ ] 6. After the first start, set `check = off` under `[update]` in `OpenTM2.ini` (or note the decision to keep
      updates on). Note whether the "sharpest" textures are available (the setup builds them only with the PC version).

**Phase 2: modes (single player)**

- [ ] 7. Play one or two Tournament arenas, a Challenge Match against one and against several computer cars, and a
      Survival run to round 3. Note feel, difficulty and anything that differs from the PC version.
- [ ] 8. Play one custom game type each: Deathmatch, Gun Game, King of the Hill, and a team match. Note which you would
      want in the PC mod.
- [ ] 9. Switch Vanilla Plus between "Original" and the default. Note the balance differences you feel.
- [ ] 10. Try the kill cam, watch one replay, and use photo mode with rewind.

**Phase 3: graphics and performance (same PC, same monitor)**

- [ ] 11. Pick 3-4 fixed spots used before in the mod's own comparisons (for example the Paris tower deck, a Los
      Angeles tunnel mouth, the car-select car, a Hong Kong street). In OpenTM2, take screenshots there with: resolution
      auto and the highest step; widescreen on and off; hidden surfaces "depth" and "ps1"; textures "sharpest" and
      "playstation"; frame rate original, 60 and uncapped; window, borderless and fullscreen (`exclusive` in the ini).
- [ ] 12. Take the same shots in the PC mod with its usual stack: its DESKTOP window modes, GAME SPEED 60, 120 and 240,
      the usual dgVoodoo2 profile and ReShade look.
- [ ] 13. Compare and note: sharpness, widescreen field of view, car flicker on the car-select car and in a match, the
      tunnel road seam, sky and far scenery, HUD and menu sharpness, frame pacing and input lag by feel.
- [ ] 14. Optional, with the owner's go-ahead: try ReShade on OpenTM2 (Direct3D 12 or Vulkan). Does it see a depth
      buffer? This was never tested.

**Phase 4: split screen**

- [ ] 15. Two players side by side and top and bottom; three or four if controllers are at hand. Note each player's HUD,
      the frame rate and the controls set-up effort.

**Phase 5: online (two PCs)**

- [ ] 16. Both PCs on the same OpenTM2 version (the lobby refuses a different exe). Host on one PC and join from the
      other: by the server browser, or directly on the LAN or by address. Note whether the VPN is needed, ping,
      "connection trouble" messages, and smoothness.
- [ ] 17. Test what troubles the mod online: Alt-Tab during a match, the far camera view, the host leaving mid-match
      (OpenTM2 migrates the host), and a player joining a running match (OpenTM2 lets them watch, then play the next
      match). After the match, copy the lines OpenTM2's log writes every 600 steps (hashes, stalls, pings;
      `src/net/game_tm2.c:1677-1690`) into the private notes for [H07](H07-online-architecture.md).

**Phase 6: mods**

- [ ] 18. Install one character mod and one arena mod into OpenTM2's `mods/characters/` and `mods/arenas/` folders. The
      `mods/README.txt` and the `_TEMPLATE` guides explain the files; `OpenTM2.exe --check-mod <folder>` checks one
      (`src/main.c:691`). Use only
      mods the owner chose and keep them private. Check that each appears in the Options pages, then play one match
      with each. Note how easy it was and what broke.

**Phase 7: verdict and clean-up**

- [ ] 19. Fill the parity sheet (see Deliverables): one row per area, the OpenTM2 result, the PC mod result, the
      winner, and a note.
- [ ] 20. Write the owner's answers: C-online yes, no or later (QUESTIONS D3); which OpenTM2 features the PC mod should
      gain; what the mod's own features would add to OpenTM2; interest in collaboration (QUESTIONS D1). Add them to the
      answers log in [QUESTIONS.md](../QUESTIONS.md).
- [ ] 21. Prove the mod was untouched: the mod exe's MD5 and the game-file check match the "before" state from item 4.
- [ ] 22. Decide whether OpenTM2's folder stays (for [H10](H10-ai-playtest-bot-on-opentm2.md)) or goes. Never copy an
      OpenTM2 file into the mod's folders, and never share anything made from the discs.
- [ ] 23. Update the progress log and the status; update the strategy gate in [STRATEGY.md](../STRATEGY.md) if the
      owner decides.

## Deliverables

- `research/opentm2-v1.1.11/results/H09-hands-on-verdict.md` (create the folder if needed): the parity sheet and the
  owner's verdict, with no personal details, local paths, addresses or screenshots of game art.
- The parity sheet, at least these rows:

  | Area | What to compare |
  |---|---|
  | Modes | Tournament, Challenge, Survival, custom game types, Versus |
  | Feel | Handling, AI, difficulty, frame pacing, input lag |
  | Picture | Resolution, widescreen, depth (car flicker, seams), textures, HUD and menus, frame rate |
  | Split screen | 2-4 players, HUDs, performance |
  | Online | Connection without a VPN, smoothness, host leaving, joining late, Alt-Tab |
  | Mods | Install effort, what works |
  | The mod's own features | Which ones the owner would miss on OpenTM2 |
  | Verdict | C-online; features wanted in the PC mod; collaboration |

- Private, on the owner's PC: screenshots, OpenTM2's logs, notes for [H07](H07-online-architecture.md) and
  [H10](H10-ai-playtest-bot-on-opentm2.md).
- Optional, only with the owner's go-ahead: a list of OpenTM2 problems found, for [H12](H12-collaboration-and-upstream.md).

## Acceptance criteria

- Every phase is ticked or marked "skipped" with a reason.
- The parity sheet covers modes, picture (resolution, widescreen, frame rate, depth, textures), split screen, online,
  mods and the mod's own features.
- The owner's verdict on C-online is written down and added to the answers log.
- The mod's folders are proven untouched (item 21), and OpenTM2's update setting is recorded.
- Nothing from the discs, no screenshots and no personal details are in the public repository.

## Pitfalls

- **The wrong disc.** Only the USA disc's `SCUS_943.06` works (737,280 bytes). A `.cue` with a missing `.bin`, or a
  packed archive, is refused by the setup ([note 01](../subsystems/01-build-release-updater.md)).
- **The wrong PC version.** OpenTM2 targets PC "v1.0.3". Another release, or the mod's modified folder, can break its
  PC-art build without a clear error. If in doubt, set up with the PlayStation disc only.
- **An update mid-test.** The updater can replace the exe between sessions. Online, both players then need the same new
  version.
- **Not the same game.** OpenTM2 plays the PlayStation game at its 20 steps a second, with OpenTM2's balance rules
  online; the mod plays the 1997 PC game. Judge feel and features, not small rule differences.
- **The friend's PC.** The friend installs OpenTM2 with their own disc image; nothing is copied between the PCs.
- **GPU support.** OpenTM2 needs Direct3D 12 or Vulkan; its OpenGL fallback lacks most features
  ([note 05](../subsystems/05-rendering-patches-late.md)).
- **Test switches change the game.** OpenTM2 reads about 480 `TM2PC_*` environment switches; leave them unset for this
  evaluation.
- **Nothing outward-facing without the owner:** no posts, issues or messages to the OpenTM2 project, and no mod or
  screenshot uploads.

## Progress log
