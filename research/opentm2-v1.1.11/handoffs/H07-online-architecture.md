# H07: Online: rollback, sessions, master server, host migration, freezes

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: F1, F3, F4, N12, D4 | Effort: 30-50 h (desk 12-20 h, a one-PC rehearsal 3-4 h, three two-PC evenings of about 2 h, write-up 6-8 h; patch builds come on top) | Needs: two Windows PCs with the 1997 PC game, the same mod build and the VPN the owner and the friend already use (the owner schedules the sessions); the scripted test kit; Python with `pefile` and `capstone` for the desk part; for option C, the PlayStation USA disc for both players and [H09](H09-hands-on-opentm2-evaluation.md); an owner decision at the end ([QUESTIONS](../QUESTIONS.md) C1, D3)

## Goal

**Give the owner a verified choice for the TM2 PC mod's online play, with evidence from the PC exe and from two-PC
tests.** The three options:

| Option | In one line |
|---|---|
| **A. Keep DirectPlay, with fixes** | The 1997 game's own DirectPlay netcode over the VPN, plus targeted patches (far view, Alt-Tab, host migration) and better test tools. |
| **B. A custom lockstep or rollback layer in the PC exe** | Replace how the PCs keep in step with an input-exchange design, as OpenTM2 does. Judge feasibility and the determinism it needs. |
| **C. Play online through OpenTM2** | The owner and the friend play OpenTM2's online mode; no code moves. |

Along the way, settle four roadmap items with logs on two PCs: whether the far camera view freezes online and why
(F4), what the stock game does when the host leaves (F1), which loop stops on a fullscreen Alt-Tab (F3), and the
pending two-PC rows of builds x96d-x96p (N12, D4).

## Why this matters (what OpenTM2 gives us)

**OpenTM2 has a finished, modern online stack, and a precise list of what makes this game's simulation drift between
machines.** Its code cannot go into the 1997 exe, but its design and its lessons can. Terms used below:

- **DirectPlay:** Microsoft's networking library of the 1990s, which the 1997 game uses for online play. Its
  **keepalive** option drops a player who stops answering.
- **Lockstep:** every PC runs a step only when it has every player's input for that step.
- **Rollback:** every PC runs ahead on guessed inputs and re-runs the last steps when a guess was wrong. It needs a game
  state that can be saved and re-run many times a second.
- **Desync:** the PCs' game states drift apart. A **state hash** is a checksum of the game state, compared between PCs.
- **Host migration:** another PC takes over as host when the host leaves.
- **Master server and relay:** a server that lists games and passes packets between PCs that cannot reach each other.

**What OpenTM2 has** ([note 12](../subsystems/12-netcode.md), [note 13](../subsystems/13-master-server-ranked.md)):

| Part | OpenTM2 v1.1.11 (source) |
|---|---|
| Topology | A star: the host relays every machine's inputs; up to 16 machines and 16 players on one UDP socket with its own reliable channel (`src/net/session.h:1-25`) |
| Netcode | Rollback with 1 step (50 ms) of input delay and up to 8 steps (400 ms) of guessing; lockstep only in builds without the decompilation's rollback pieces (`src/net/game_tm2.c:1-10`, `:905-911`; `src/net/rollback.c:156-256`) |
| Desync check and repair | A state hash every 8th step; the host sends its whole state (about 3.6 MB packed) or the differing blocks (about 300 KB) to a machine that differs (`src/net/session.h:17`, `src/net/session.c:1094-1155`, `src/net/game_tm2.c:353-630`) |
| Host migration | One successor rule on every machine, a 400 ms gather window, and a "cut-off" rule for a machine that was itself disconnected (`src/net/session.c:634-674`, `:897-921`; `src/net/session.h:25`) |
| Stalls | The loop never blocks: online menus run beside the match (`src/ui/menu_fiber.c:1-5`); a machine keeps sending while it waits and forgives others' silence after its own stall (`src/net/game_tm2.c:1411`, `:1519-1579`; `src/net/session.c:1321-1325`); 5 s of silence means gone, 20 s while waiting for the host's state (`src/net/session.h:18-21`) |
| Build check | A hash of the whole exe; a machine with another hash is refused (`src/net/lobby.c:93-114`, `:721-723`) |
| Server list and NAT | Hosts register every 4 s, entries expire after 15 s; hole punching through the master; a relay after 3 s without an answer; UPnP (`src/net/master.h:60-61`; `tools/master/master.c:160-200`; `src/net/lobby.c:857-921`, `:1073-1081`; `src/net/upnp.c:1-11`) |
| Test tools | A lag, jitter, loss and spike simulator (`src/net/game_tm2.c:1072-1133`); a log line every 600 steps with hashes, stalls and pings (`:1677-1690`); a deliberate one-machine change as a negative control (`src/net/rb_state.c:131-138`); two copies compared from the battle start (`tools/test/net_lockstep.py`); 11 simulated-network scenarios (`tools/net_sim/net_sim.c:198-208`) |
| Determinism hazards | The game's simulation depends on what each machine draws: animations draw random numbers as they are drawn, radar blips draw them, the retail AI skips cars the local camera cannot see, mines and flames tick once per drawn view (`docs/HYBRID.md:220-223`; `docs/HARDENING.md:44-52`) |

**What the PC exe has** (x97n test-kit exe, static, not yet checked in game):

- **The DirectPlay session** allows 8 players and sets the host-migration and keepalive flags (`dwFlags` 0x44, host
  `Open` `0x4AA690`-`0x4AA735`). The mod puts its own tag in `dwUser3` and checks it on joining
  ([pilot 08](../rosetta/08-players-cars-and-match-rules.md) F14).
- **Network matches** have only the DirectPlay players, no computer cars. Each player record holds its DirectPlay id at
  `+0x894`. Kills and deaths travel as game messages 3, 4 and 5 into `0x50E0B4[8]` and `0x50E0D4[8]`. A leaver's car
  gets health -1 and is wrecked (pilot 08 F15).
- **The host change is handled.** On `DPSYS_HOST` the new host sets its host flag (dword `0x50F9A8 + 0x0C`) through
  `0x4AAA60`, sends a type-0x11 message, calls `SetPlayerData` at `0x464262` and resets 20 network entries. The mod
  hooks this path, `DPSYS_SESSIONLOST` and the leaver path for its HOST LEFT page (pilot 08 F15). An earlier two-PC
  run, where the joiner played on alone after the host left, fits this; whether a match keeps its state intact after
  the host quits is untested ([ROADMAP_MAPPING](../ROADMAP_MAPPING.md) F1).
- **No shared random seed.** `rand()` (`0x4899C2`) is reseeded from each PC's own clock at every battle start
  (`0x457574`, `0x457780`, `0x457C99`), and no seed exchange was found ([pilot 05](../rosetta/05-radar-views-hud.md)
  F1). So the stock netcode most likely shares states and events, not only inputs: it is not lockstep.
- **The far view (F4).** In a network game the camera code skips view 4's update: `0x43CDF8: call 0x4632B0; test al,
  al; jne 0x43DA61`. The tail only re-sends the camera position stored in the car, so the picture most likely stops
  following the car. By its layout this is stock 1997 code (pilot 05 F13, F14).
- **Does drawing feed the simulation on the PC?** Partly. The computer-car update gate reads no camera (pilot 05 F16),
  and the PC has no "can't be seen" AI throttle ([pilot 02](../rosetta/02-ai-and-difficulty.md) F13). The battle's
  scene walk does cull by camera depth and steps random animations; a catch-up loop makes the number of random draws
  per frame probably equal on every PC, but their order depends on what is visible (pilot 05 F17, medium confidence).
- **A local freeze path** (static: pilot 05 F2 and its open lead "The world update and `[0x510DC4]` online", with
  pilot 08 F9's tick hook). The battle loop runs the world update when the menu flag `[0x510DC4]` is 0, or in a
  network game whatever the flag (`0x46C8ED`-`0x46C8FF`). The mod's wrapper `0xE12E30` adds `cmp [0x510DC4], 0; jne ret`, and the mod's tick hook `0xE13200` returns 0 ticks while the flag is
  set, which stops the match clock `0x58A944`. So in a network game, anything that sets `[0x510DC4]` stops that PC's
  world and clock while the other PC runs on. Check what the ONLINE MENU, the old Esc menu and an Alt-Tab do to this
  flag. Note too that the mod's own two-player pass sets the flag to 1 while it redraws view 1
  (`0xE19CB0`-`0xE19D10`); that mode is offline only, since its flag is set only when the game is not networked
  (pilot 08 F16).
- **Candidate DirectPlay calls** from the lead-finder script (to confirm): `Send` at `0x463E27`, `0x463EF0`,
  `0x463F65`; `Receive` at `0x463FDB`; `SetPlayerData` at `0x464111`, `0x464262`, `0x46604E`, `0x4660E1`,
  `0x4674CE`. If each PC publishes its own car as DirectPlay "player data", that is the sync model.

**What does not carry over:** OpenTM2's netcode itself (SDL, UDP and decompilation hooks), and rollback in general,
which needs a whole game state that can be saved and replayed. A server list could copy the master server's design; a
relay for DirectPlay would need a network shim (XL, [note 13](../subsystems/13-master-server-ranked.md)).

## Inputs to read first

1. [rosetta/05-radar-views-hud.md](../rosetta/05-radar-views-hud.md): F1 (random numbers and the seed), F12-F14 (view
   keys, the camera update and the view-4 network skip), F16 (the AI gate), F17 (random numbers and drawing), the
   "world update and `[0x510DC4]` online" lead, and its Next steps.
2. [rosetta/08-players-cars-and-match-rules.md](../rosetta/08-players-cars-and-match-rules.md): F1 (player records),
   F7-F9 (round end, match loop), F14 (the session), F15 (network players, leavers, the host change), and the table of
   the mod's changes.
3. [subsystems/12-netcode.md](../subsystems/12-netcode.md) and [subsystems/13-master-server-ranked.md](../subsystems/13-master-server-ranked.md).
4. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md): N12, D4, F1, F3, F4, B5, B10.
5. [FEATURE_GAPS.md](../FEATURE_GAPS.md) section 1.1, including "What is realistic for the PC mod's two-PC test".
6. [STRATEGY.md](../STRATEGY.md): options A and C, and "Gate 2: the online path".
7. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) sections 3 (random numbers and determinism) and 13 (multiplayer).
8. OpenTM2, read as data: `docs/ONLINE_PLAN.md` (partly stale, see note 12), `docs/HARDENING.md:44-52`,
   `src/net/session.c:634-674`, `src/net/game_tm2.c:1072-1133` and `:1677-1690`.

## Prerequisites and setup

- **Desk work** runs anywhere with a copy of the newest mod exe (the x97n kit is this repository's `x97n-test`
  release, `TM2_x97n_test_kit.zip`; download steps in [H03](H03-ps1-pc-rosetta-stone.md)), Python 3, `pefile`,
  `capstone` and the scripts in [`rosetta/tools/`](../rosetta/tools/README.md) (`match_dpcalls.py`,
  `ai_relocrefs.py`, `dis.py`, `xref.py`). Run them
  with `python -I` from a folder that does not hold the exe. Re-find the mod's own addresses in a newer build first.
- **Two-PC sessions** need both PCs on the same build (checked by exe hash and the kit's game-file check), the VPN, the
  test lock on the owner's PC while it runs, and the friend's agreement and time. At the last count both PCs' main
  installs were several builds behind the newest release, so update both first.
- **The logger is read-only.** It reads game memory and writes nothing to the game, as the kit's rules require. Any
  behaviour change goes into a test build with a DEBUG row.
- **Option C** needs the PlayStation USA disc for both players, OpenTM2 installed as in
  [H09](H09-hands-on-opentm2-evaluation.md), and the owner's approval to use OpenTM2's public servers.
- **Privacy.** DirectPlay logs and network captures hold addresses, player names and session ids. Keep them on the
  PCs; publish only summaries.

## Checklist

**Phase 1: desk work (static)**

- [ ] 1. Claim the handoff. Record the exe and its MD5.
- [ ] 2. Map the game's network messages: confirm the candidate `Send`, `Receive` and `SetPlayerData` sites, then list
      every message type the game builds (the kill and death messages 3, 4, 5; the host announcement 0x11; others),
      with sender, receiver and payload fields.
- [ ] 3. Find what each PC sends every frame for its own car (player data or messages), and how a PC applies the
      others' cars. Write the sync model in one page: who owns what, what is sent, how often, and what each PC
      computes for itself.
- [ ] 4. List what can differ between PCs by design: the random seed, pickups (the mod's NET PICKUP FIX), time of day
      with DAY LENGTH, per-PC options (colours, text sizes, GAME SPEED and frame rate). Mark which ones touch game state.
- [ ] 5. List every writer and reader of `[0x510DC4]` (relocation index, `ai_relocrefs.py`), and say which online paths
      set it: the ONLINE MENU, the stock Esc menu with NET PAUSE FIX off, Alt-Tab, the HOST LEFT page.
- [ ] 6. F4: search for every writer of the car's camera fields (`+0xC` and `+0x14`). Confirm that in a network game
      nothing else moves view 4's camera. Write the two patch candidates: remove the 6-byte `jne` at `0x43CDFF`
      (`0F 85 5C 0C 00 00`), or map view 4 to view 1 (the same far offset) in the mod's view-cycle tables `0xE102C0`
      and `0xE102D0` during network games.
- [ ] 7. F1: list every reader of the host flag (dword `0x50F9A8 + 0x0C`) and what each does. Likely candidates:
      pickups, the round end (event 8 in network modes 5 and 6), the Endurance start-point re-deal (`0x45A1DE`,
      `0x4327FC`) and the level change in mode 5. The confirmed list is the set of host-only duties a migration must
      hand over.
- [ ] 8. F3: find what the game does on losing focus in exclusive fullscreen (`WM_ACTIVATEAPP`, lost DirectDraw
      surfaces and their restore, any wait loop) and whether DirectPlay's receive keeps running meanwhile.
- [ ] 9. Specify the two-PC state log: sampled every 100 ms and on every change of the kill and death counters, with a
      wall clock. Fields: match clock `0x58A944`, in-match flag `0x520E94`, network flag `0x50F9C0`, host flag
      `0x50F9B4`, menu flag `0x510DC4`, player count `0x5075E0`, and for each player record (`0x5030A8 + n*0x898`) the
      DirectPlay id `+0x894`, health `+0x1D8`, position `+0x6E4`-`+0x6EC`, angle `+0x6F8`, dead byte `+0x9A`; kills
      `0x50E0B4[8]`, deaths `0x50E0D4[8]`; car 0's camera position `0x5030BC`-`0x5030C4` and view byte `0x5031AE`; the
      seed at `[0xC85BC0] + 0xC`.
- [ ] 10. Write the comparer: it aligns the two logs by events (kills, deaths, round ends) and by match clock, and
      reports the first disagreement in discrete state (health, kills, deaths, pickups). Remote cars lag by the ping,
      so compare positions only with a tolerance. Prove it on two logs where one field was changed by hand (negative
      control).
- [ ] 11. Add a build gate: before connecting, both PCs print the exe hash and the result of the kit's game-file check;
      the logger refuses to start on a mismatch.

**Phase 2: one-PC rehearsal (the owner's PC; two game windows over loopback, as for x96d-x96g)**

- [ ] 12. Run the logger on both windows through one short match; check that the comparer finds no disagreement, and
      that it does find a deliberate one (negative control).
- [ ] 13. F4 rehearsal: one window in view 4. Does its camera stop while its car moves (camera `0x5030BC` against
      position `0x50378C`)?
- [ ] 14. F1 rehearsal: quit the host window with the HOST LEFT row off. Record the joiner's host flag, network flag,
      match clock and its car's state for 30 s.
- [ ] 15. Menu-flag rehearsal: open the ONLINE MENU and read `[0x510DC4]` and the match clock on both windows.

**Phase 3: two-PC sessions (the owner and the friend)**

- [ ] 16. Session 1: a baseline match with the logger on both PCs. Then F4: one PC in view 4, logged. If the camera
      stops, test the patch candidate build in the same session.
- [ ] 17. Session 2: F1, the host quits with the HOST LEFT row off: does the joiner become host, and does its match go
      on? Then F3: a fullscreen Alt-Tab on each PC in turn, logged with timestamps. Which PC stalls, for how long, and
      does DirectPlay drop the player?
- [ ] 18. Session 3: the pending online rows of x96d-x96p (D4) with the logger on. Attach the comparer's report to
      each failed row.

**Phase 4: the options paper**

- [ ] 19. Option A: list the fixes with evidence and effort: F4 patch; F3 advice (play online in DESKTOP FILL, a
      borderless window) and, if true fullscreen must work, keeping the loop and DirectPlay's receive running while
      minimised; F1 design r1 (keep the match after a host change, with OpenTM2's successor and cut-off rules); the
      menu-flag gate; the build gate; an optional server list (note 13 rates a list server M and a relay XL).
- [ ] 20. Option B: write the determinism requirements and check each against the exe: a fixed tick per frame (tick
      word `[0x4E8300]`, getter `0x4931D4`), one seed for both PCs (the three seeding sites), input applied at the
      game's input read on the same frame (not located yet; see [H08](H08-deterministic-testing.md)), every random-number
      caller reached in the same order (the scene walk's visibility order, the radar), no game-state effect from local
      options or menus (`[0x510DC4]`, GAME SPEED, DAY LENGTH), identical floating-point results (same exe, same FPU
      settings). State the verdict for lockstep and for rollback, with effort. Rollback needs the whole simulation
      saved and re-run many times a second: expect "impractical".
- [ ] 21. Option C: from H09's online test (if done), the facts: both players need the disc and the same OpenTM2
      version; OpenTM2 online always applies its balance rules (`src/vplus/vplus.c:306`); none of the mod's visuals
      come along; no VPN is needed (relay, UPnP). Record ping, stalls and the 600-step log lines.
- [ ] 22. Write the recommendation and the owner's decisions ([QUESTIONS](../QUESTIONS.md) C1, D3). Add a handoff for
      any large follow-up (for example "F1 design r1").
- [ ] 23. Update the progress log, the address map rows (verified ones only) and the status.

## Deliverables

- `research/opentm2-v1.1.11/results/H07-online-options.md`: the options paper (A, B, C), with evidence, effort, risks
  and the decisions for the owner.
- `research/opentm2-v1.1.11/results/H07-sync-model.md`: how the PC exe keeps two PCs in step, message by message, with
  addresses and confidence.
- The state logger (PowerShell, read-only) for the next test kit, and the comparer (Python) in
  [`rosetta/tools/`](../rosetta/tools/README.md) (prefix `net_`), each with a usage note.
- Test-build specs for Session A: the F4 fix candidate, and any fix for the menu-flag gate.
- A short public summary of each two-PC session. Raw logs stay on the PCs.

## Acceptance criteria

- The sync model names, with addresses, what each PC sends and how it applies the other's data; every claim has a
  confidence.
- F4 is confirmed or ruled out with logged numbers from two PCs. If confirmed, a patch candidate was tested on two
  PCs.
- F1: the stock behaviour after a host quit is recorded, and the host-only duties are listed.
- F3: the stalling loop is identified with timestamps from both PCs.
- The comparer has passed its negative control.
- The options paper gives a recommendation and lists the owner's decisions.
- No public file holds IP addresses, VPN details, player names, session ids or local paths.

## Pitfalls

- **Raw per-frame hashes will not match between PCs.** Each PC reseeds `rand()` from its own clock and steps by its own
  measured frame time, and remote cars lag by the ping. Compare discrete state, aligned by events and time.
- **"Stock" is a layout inference.** The view-4 skip and the session flags were read in the x97n exe, which the mod
  patched in many places. Recheck them on a stock 1997 exe before claiming the 1997 developers wrote them.
- **Do not "fix" the menu-flag gate blindly.** The mod uses `[0x510DC4]` on purpose (its two-player pass sets it while
  redrawing). Understand each user of the flag first.
- **DirectPlay's keepalive** drops a player whose connection goes silent. A debugger break or a paused VM also stops
  DirectPlay's own threads, so it looks like a quit to the other PC. Whether a stalled game loop alone (a long stall,
  a fullscreen Alt-Tab) gets a player dropped is open: DirectPlay sends its keepalive from its own thread, not from
  the game loop ([pilot 08](../rosetta/08-players-cars-and-match-rules.md), roadmap item F3). Item 17 tests it.
- **Two windows on one PC are not two PCs.** The loopback has no lag or loss; a rehearsal pass proves the tools, not the
  netcode.
- **The friend's time is limited.** Prepare each session's steps and builds in advance; keep sessions short; respect
  the owner's test lock.
- **Option C changes the game.** OpenTM2 online plays the PlayStation game with OpenTM2's balance rules, not the PC
  version. Its self-updater installs new versions without a hash or signature check ([note 17](../subsystems/17-windows-release-binary.md)),
  and its public servers log names and addresses ([note 13](../subsystems/13-master-server-ranked.md), risk 10).
- **Nothing outward-facing** without the owner: no contact with the OpenTM2 author, no public servers, no uploads.
- **Credit OpenTM2** ("from OpenTM2 by Tokatta007, MIT") if any of its code or formats are quoted or ported.

## Progress log
