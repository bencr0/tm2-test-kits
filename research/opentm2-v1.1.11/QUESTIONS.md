# Questions for the owner

**These are the decisions this evaluation cannot make for the owner.** Each question gives the context, the options
and a recommendation. The four most important were also asked at the end of the evaluation session; their answers
belong in the log at the bottom.

The [checklists](CHECKLISTS.md#0-decisions-for-the-owner) keep the complete list of owner decisions (OD1-OD26), with
what each one unblocks. It includes the decisions the handoffs raise later, such as the AI DIFFICULTY curve, the
music route and which rendering items to pursue.

## A. Handling the uploaded files

### A1. Should copies of the archives be kept?

- **Today:** the archives are not in the repository. Only notes and SHA-256 hashes are kept (see the
  [archive inventory](ARCHIVE_INVENTORY.md)). All three come from the public OpenTM2 releases, tag v1.1.11, and can be
  downloaded again and checked against the hashes.
- **Options:**
  1. Keep them out of the repository and re-download by tag when needed (recommended).
  2. Commit the source zip (3.4 MB, MIT) under `research/` as a pinned reference.
  3. Attach all three as assets of a release in this repository, which keeps the git history small.
  4. Use Git LFS.
- **Why option 1:** the Windows release is 18.7 MB zipped, with a 70 MB exe, and binaries should not live in git
  history. Upstream ships several versions a day, so a pinned copy goes stale quickly; the hashes are enough to prove
  which version these notes describe.

### A2. Should the research notes stay in this public repository?

- **Today:** the notes are in the public `tm2-test-kits` repository. They hold no personal details, but they do
  publish the project's plans and PC exe addresses.
- **Options:**
  1. Keep everything public (current).
  2. Move the whole research folder to a private repository.
  3. Keep the OpenTM2 notes public and move the roadmap mapping and strategy to a private place.

### A3. May future sessions run OpenTM2's tools?

- **Today:** nothing from the archives was executed. The Python route tools (`tools/routes/`) and the test harness
  could be useful on the owner's own files.
- **Options:**
  1. Yes, in a cloud sandbox, on files the owner provides.
  2. Only on the owner's PC.
  3. No, read-only study only.

## B. Game files and hands-on testing

### B1. Does the owner have the PlayStation USA disc (SCUS-94306) or an image of it?

- OpenTM2 needs it: the build recompiles the game from the player's own disc.
- Without it there is no hands-on evaluation (handoff [H09](handoffs/H09-hands-on-opentm2-evaluation.md)), no
  OpenTM2-based AI playtests (H10) and no OpenTM2 online test.
- The 1997 PC version is an optional extra input: OpenTM2 uses it for sharper art.

### B2. Which PC is the main development and test PC now?

The project pages mention two setups that may be different machines:

- a PC with a high-resolution laptop-style display;
- a PC with a 32:9 ultrawide monitor, which the test-kit handoff calls the friend's PC.

The answer decides where the hands-on evaluation runs.

## C. The direction of the project

### C1. What should OpenTM2 be for the TM2 PC mod?

- **Options** (as in [STRATEGY.md](STRATEGY.md)):
  - (A) Keep patching the PC exe and mine OpenTM2 for knowledge and techniques.
  - (B) Adopt OpenTM2 as the new base, and port the PC mod's own features to it as options or mods.
  - (C) Hybrid: keep the PC mod for what is unique to the PC version, and move some work to OpenTM2. The smallest
    form, "C-online", is just playing OpenTM2 online with the friend; no code moves.
  - (D) Collaborate with the OpenTM2 author. This goes with any of the others.
- **Recommendation:** (A) now. Add a light (D) once the test kits ship patches instead of a modified exe (D2 below).
  Decide on C-online after the hands-on evening (H09). Revisit (B) only on the triggers listed in the strategy.
- **Why:** the nine [Rosetta pilots](rosetta/README.md) showed that the 1997 PC exe is the PlayStation game's code,
  recompiled, so OpenTM2's knowledge makes most roadmap items cheaper in the PC exe itself. What only OpenTM2 can give
  is a short list: rollback online play, 3-4 player split screen, kill cams and replays, more than 8 online players.

### C2. What should the next build chain do first?

- **Options:**
  1. AI difficulty (N13; the owner's earlier pick). The difficulty byte, its speed and handling percentage, the
     fire-interval and fire-chance formulas and every car's AI personality fields are located
     ([pilot 02](rosetta/02-ai-and-difficulty.md), [H02](handoffs/H02-ai-difficulty-system.md)).
  2. The level structure study (N18; marked "first task"). The PC exe loads the same `TERRAIN` route files that
     OpenTM2 decodes, a reader script is ready, and the mod's lab levels can load new route files
     ([pilot 04](rosetta/04-levels-and-routes.md), [H04](handoffs/H04-level-formats-and-structure-study.md)).
  3. The two-PC online test (N12), with a state log and the far-view patch candidate (F4) first
     ([pilot 05](rosetta/05-radar-views-hud.md), [H07](handoffs/H07-online-architecture.md)).
  4. Graphics (N5-N10, D11): the radar colours, and a depth buffer, are now located
     ([pilots 05 and 07](rosetta/README.md), [H06](handoffs/H06-rendering-fixes-transfer.md)).
- The pilots make all four cheaper than the roadmap assumed; 1 and 2 most.

### C3. May a future session attach the TM2-Decomp and PSY-Z repositories?

- Their submodules are empty in the archives.
- The decomp's docs, such as `CAR_STATS.md`, the AI notes, the file formats and the retail bugs, are the
  highest-yield next read: handoff [H01](handoffs/H01-decomp-and-psyz-survey.md).
- In this session, attaching TM2-Decomp read-only was blocked by the session's permission settings. To allow it:
  1. Add the repositories to a session, or allow the `add_repo` tool.
  2. Then start the H01 session.

## D. Community, distribution and online

### D1. Contact the OpenTM2 author?

- **Options:**
  1. Have a session draft a message for the owner to send (handoff
     [H12](handoffs/H12-collaboration-and-upstream.md)).
  2. Not now.
  3. No.
- **What the TM2 PC mod could offer:**
  - knowledge of the PC version's files (OpenTM2 already reads the PC version for art);
  - car converters;
  - FX ideas.
- No session will contact anyone without the owner's go-ahead.

### D2. Ship test kits as patches instead of a modified exe?

- The public test kits include a patched copy of the game's exe. OpenTM2 ships no game files and builds everything
  from the player's own disc.
- A patch file applied to the player's own exe, with checksums before and after, would bring the kits in line with
  that practice (handoff [H13](handoffs/H13-distribution-without-game-files.md)).
- **Options:** yes from the next kit, later, or no.

### D3. Try OpenTM2's online play with the friend?

- OpenTM2 has rollback netcode, a lobby and master server, and a relay. That is an alternative to DirectPlay over a
  VPN for the planned two-PC test.
- Both players need the PlayStation disc and OpenTM2.

## E. Things the research found that only the owner knows

### E1. Is audio or music work wanted?

- The research found that the PC exe plays music only from a real game CD in the default drive, and stays silent
  otherwise. Music from files, separate music and effects volumes, and a sound pack all look practical
  ([pilot 09](rosetta/09-audio-and-music.md), [H15](handoffs/H15-audio-and-music.md)).
- The project has recorded no audio wish, so this is an offer, not a roadmap item.

### E2. What is the respawn hook in the x97n exe?

- The x97n test-kit exe has a hook (`0x458758 -> 0xE16DC0`) that, when its option byte `0x129CA41` is set, puts a
  dead local player back at a start point, the way the stock Endurance network mode does. The project's records do
  not mention it ([pilot 08](rosetta/08-players-cars-and-match-rules.md)).
- Is it a DEBUG row, an experiment, or something else? A respawning Deathmatch would build on it.

## Answers log

| Date | Question | Answer | Follow-up |
|---|---|---|---|
| | | | |
