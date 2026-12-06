# H13: Release kits without shipping a modified game exe

Status: open (decision: QUESTIONS D2) | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: release process (ROADMAP_MAPPING B10); helps N12 and H12 | Effort: 10-18 h | Needs: the owner's
decision (QUESTIONS D2); the owner's own retail game exe on a Windows PC (never committed or uploaded); Session A's
patched exe for each build

## Goal

Design and prototype a patch-based way to ship the TM2 PC mod. The public kits would carry a small patch file and a
patcher, never a game file. The patcher builds the mod's exe on the player's PC from the player's own copy of the game:
it checks the original exe's hash, backs it up, patches, checks the result's hash, and can roll back. The work also
audits what else in the kits comes from the game. Present the result neutrally: it is a risk reduction for the owner to
decide on, not a decision already made.

## Why this matters (what OpenTM2 gives us)

- **Today the public test kits ship a modified copy of the game's exe.** The x97n kit, a 1.25 MB zip on this
  repository's releases page, contains:

| File | Size (bytes) | Origin |
|---|---|---|
| `TM2_V148x97n_windowed.exe` (MD5 `c4128b3ae5cd3172788f9174036a1f13`) | 2,585,088 | **the game's exe, modified by the mod** |
| `scripts\` (10 PowerShell scripts: `lib`, `run_all`, `s0`, `desk_test`, `driver`, `pace`, `start_match`, `death_probe`, `finish`, `kit_config`) | 1,765-116,795 each | the mod's own |
| `ddprobe\` (`ddprobe.c`, `build.cmd`, `ddprobe.exe`) | 188-126,464 | the mod's own tool |
| `README_FIRST.txt`, `HANDOFF_x97n_TEST_2026-11-28.md`, `MANIFEST_md5.txt` | 823-5,337 | the mod's own text |
| `results\` | empty | output folder |

  `scripts\s0.ps1` copies the kit's exe over the test copy's exe (the folder `$T` and name `$PN` set in
  `scripts\kit_config.ps1`). That copy is the step a patcher replaces. A modified game file is still the game's
  copyrighted file; a rights holder could ask for such releases to be taken down
  ([STRATEGY.md, licensing and distribution](../STRATEGY.md#licensing-and-distribution)).
- **OpenTM2 ships no game files and checks the player's own copy.** "OpenTM2 includes no game files" (`README.md:14`;
  `LICENSE:28-30`). Before it starts, it checks the player's disc: the retail executable must be 737,280 bytes
  (`src/main.c:485`, `:539`), and a fingerprint of every file's name and size goes to the log (`src/main.c:525-537`).
  It builds its menu pictures on the player's PC: "Nothing made from either disc leaves the player's PC"
  (`docs/FIRST_RUN_SETUP.md:30`).
- **OpenTM2's updater shows a safe swap, and one thing not to copy.** It extracts each file to `NAME.new`, renames the
  old file to `NAME.old`, then moves `NAME.new` into place, and restores the `.old` files in reverse order on any failure
  (`src/runtime/update.c:191-262`). It never writes the player's own files (`src/runtime/update.c:45-64`). But it
  installs the first `.zip` of the newest release with no hash or signature check (`src/runtime/update.c:157-165`;
  [subsystem 17](../subsystems/17-windows-release-binary.md)). Copy the swap, add the checks.
- **It helps the two-PC test (N12).** Both PCs can prove by hash that they started from the same original exe and
  applied the same patch.
- **It makes collaboration easier (H12).** Both projects would then follow the same "no game files" practice.

## Inputs to read first

1. [STRATEGY.md](../STRATEGY.md): [licensing and distribution](../STRATEGY.md#licensing-and-distribution) and decision
   point 4.
2. [QUESTIONS.md](../QUESTIONS.md): D2 (this decision) and D1 (H12 waits for it).
3. [FEATURE_GAPS.md](../FEATURE_GAPS.md): section 1.9 (distribution and updater) and section 1.11 ("Updates", "Build
   check online").
4. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md): B10, the install kits.
5. [Subsystem 01](../subsystems/01-build-release-updater.md): first-run setup, updater, packaging, and its task
   checklist (SHA-256 sums; verify the original `TM2.EXE` before patching; the `.new`/`.old`/rollback pattern; a data
   fingerprint).
6. [Subsystem 17](../subsystems/17-windows-release-binary.md): updater trust; the release exes are unsigned.
7. [Rosetta README](../rosetta/README.md): "The x97n exe is not stock" and the address-map header (the x97n MD5);
   [pilot 09](../rosetta/09-audio-and-music.md) F7 and F18 (a no-CD change and movie NOPs whose origin is open).
8. OpenTM2: `README.md:14`, `:30-42`; `LICENSE:24-39`; `src/main.c:481-546`; `docs/FIRST_RUN_SETUP.md:1-30`;
   `src/runtime/update.c:45-64`, `:152-262`; `tools/release/pack_release.py:17-43`.
9. The current kit: the x97n release asset. Download it into a new empty folder and read `README_FIRST.txt`,
   `MANIFEST_md5.txt`, `scripts\s0.ps1` and `scripts\kit_config.ps1` as data; run nothing.
10. The main install kit and its tools (INSTALL, UPDATE, CHECK, FIREWALL, DIAGNOSTIC, HANG_REPORT; CHECK covers 313 game
    files): on the owner's PC. Private: read, never copy personal details.

## Prerequisites and setup

- **The owner's decision**, QUESTIONS [D2](../QUESTIONS.md#d2-ship-test-kits-as-patches-instead-of-a-modified-exe):
  from the next kit, later, or no. The audit and the design are harmless without it; publishing a changed kit needs it.
- **The base exe**, meaning the original exe a patch starts from: the retail `TM2.EXE` from the owner's own disc or
  install. Record its version, size, MD5 and SHA-256 (a stronger hash than MD5). Never commit or upload it.
- **The chain's real base.** Find out which exact exe Session A's builds start from. If it is not the plain retail exe
  (for example, an exe that already carried an older no-CD patch: pilot 09 F7 leaves the origin of x97n's no-CD change
  open), the owner decides how to rebase (Phase 2).
- **The target exes:** x97n (in the public kit) and the next builds (from Session A).
- **Tools:** Python 3 for the patch generator, run where the base exe is (the owner's PC or Session A's build PC);
  Windows PowerShell 5.1 for the patcher, which the kits already use. A third-party diff tool needs its licence and the
  origin of its binary checked first.
- **A test copy of the game** on a Windows PC: never the copy someone plays from (the kit's own rule).

## Checklist

### Phase 1: audit what the kits contain

- [ ] List every file of the newest public test kit (done for x97n above; repeat for any newer kit) and of the main
      install kit: path, size, hash, and one class each:
  - **a** the mod's own (scripts, tools, text);
  - **b** a game file, unchanged;
  - **c** a game file the mod changed (the exe, data files);
  - **d** made from game files (texture banks, level renders, screenshots, converted levels);
  - **e** content from other games (vehicles converted from Head-On, Harbor City or Rogue Trip, which belong to other
    companies; TM1 cars such as the `DS` and `CF` car files of [pilot 06](../rosetta/06-car-slots-and-car-files.md)
    F21, from a game the player may not own);
  - **f** third-party tools and their licences (dgVoodoo2, ReShade and shader packs, Real-ESRGAN);
  - **g** personal data (registry exports, logs, paths, hardware details).
- [ ] Give each class an action: ship as is; ship as a patch against the player's own file; build on the player's PC
      from the player's own files; leave out (the player installs it); never ship.
- [ ] Check the kits' text files for personal details, as this repository's rules require.
- [ ] Record which files the CHECK tool's 313-file list covers (names only). The patcher can reuse it as a data
      fingerprint, like OpenTM2's disc fingerprint (`src/main.c:525-537`).

### Phase 2: settle the base

- [ ] Record each known base exe: version, size, MD5, SHA-256, where it came from (disc install, patch level). Check
      whether the second test PC has the same base.
- [ ] Compare x97n with the base. Confirm that the original layout is kept: the mod adds sections (`.tm2mod`, `.tm2bss`,
      `.tm2code`, `.tm2ext`, `.tm2dpc`) and rewrote about 1,045 operands in place
      ([rosetta README](../rosetta/README.md)). Count the changed bytes and the added size; this sizes the patch.
- [ ] Settle the no-CD change and the movie NOPs (pilot 09 F7, F18): in the base, or the mod's own? If they came from
      an outside patch, ask the owner whether the mod should make them its own changes, so that the patch applies to
      the plain retail exe.

### Phase 3: choose the patch format

- [ ] Compare the options on patch size, third-party binaries, licence, how easy the patch is to review, what happens
      on a wrong base, and effort. Prototype the top two on x97n.

| Option | What it is | For | Against |
|---|---|---|---|
| VCDIFF delta, for example `xdelta3` | A standard binary-diff format (RFC 3284) and its command-line tool | Mature; small patches; widely used for game patches | A third-party exe in the kit (licence and origin to check, per version); still needs our own hash checks, since a wrong base can give a wrong file |
| `bsdiff` / `bspatch` | A binary diff tuned for executables | Small patches for code changes; BSD licence | Needs a `bspatch` binary or a port; less common on Windows |
| Own byte-run patch | A list of (offset, new bytes), the added tail and the new size, with base and result hashes, applied by a PowerShell script | No third-party binary; every byte can be reviewed; matches how the mod changes the exe (layout kept, sections added) | Our own code to test; bigger if changes are scattered; breaks if a future build ever moves original bytes |
| Rebuild from the build spec | Replay Session A's list of changes on the player's exe | The most transparent | Needs the chain's toolchain on the player's PC |

### Phase 4: prototype the tools

- [ ] **Generator** `make_patch.py`: base exe plus mod exe in; patch file and `patch_info.json` out (base name, size,
      MD5, SHA-256; result size, MD5, SHA-256; build name; format version). It runs where the exes are and never
      uploads anything.
- [ ] **Patcher** `apply_patch.ps1`, in this order:
  1. find the target exe in the test copy (from `kit_config.ps1`), and refuse while the game is running;
  2. check its size and hashes against the base; on a mismatch stop with a plain message, for example "This is not
     the expected TM2.EXE (version, size). Nothing was changed.";
  3. if the target already has the result's hash, say so and stop;
  4. back it up as `<name>.exe.before_<build>`, never overwriting an existing backup;
  5. write the result to `<name>.exe.new` and check its size and hashes;
  6. swap: the old file to `<name>.exe.old`, the `.new` file into place;
  7. log every step and both hashes to `results\patch.log`;
  8. on any failure, restore and report.
- [ ] **Rollback** `restore_exe.ps1`: put the backup back and check its hash against the base.
- [ ] Test both scripts with synthetic files only (a fake base and result): wrong base, already patched, missing file,
      read-only file, a run stopped between writing `.new` and the swap, a full disk (simulated).
- [ ] Dry run on real files, on the owner's Windows PC: base plus patch must give exactly the x97n exe (MD5
      `c4128b3ae5cd3172788f9174036a1f13`; record its SHA-256 too). Then restore, and compare with the base.

### Phase 5: the new kit layout and tools

- [ ] Propose the layout:

```text
TM2_<build>_test_kit\
  README_FIRST.txt         how to patch, check and restore; base and result hashes
  MANIFEST_sha256.txt      every file (MD5 too, for the existing habit)
  patch\<build>.patch      the patch: the mod's own bytes, no game file
  patch\patch_info.json    base and result: name, size, MD5, SHA-256
  scripts\apply_patch.ps1  check, back up, patch, check, swap, log
  scripts\restore_exe.ps1  roll back
  scripts\s0.ps1 ...       the test scripts; s0 patches instead of copying an exe
  ddprobe\ ...             the mod's own probe
  HANDOFF_<build>_TEST_<date>.md
  results\
```

- [ ] Change `s0.ps1`: replace its copy step with a call to `apply_patch.ps1`, or with a check that the test copy's exe
      already has the result's hash. Keep the "test copy only" rule.
- [ ] Main install kit: INSTALL applies the patch to the player's own exe; UPDATE applies the new build's patch, always
      from the base (never chained from the previous build); CHECK prints the result's MD5 and SHA-256 with
      "RESULT: OK" and the build name; DIAGNOSTIC and HANG_REPORT log both hashes.
- [ ] Release notes: base, result and patch hashes, SHA-256 next to MD5 (subsystem 01's checklist).
- [ ] For every other game-derived file found in Phase 1, write the plan per file: a patch, a local build step, or out.

### Phase 6: present it to the owner

- [ ] Write a one-page decision note, neutral in tone:
  - what changes for a player: one more step, the same result;
  - what it removes: shipping a modified game file;
  - what it costs: the tools, and a rule that both PCs need the same original exe;
  - the risks: a PC with another original version cannot patch until it has its own patch; security tools sometimes
    flag programs that write exes;
  - the options: from the next kit, later, or no.
- [ ] Record the owner's answer in the QUESTIONS answers log (D2) and update the README index status.

## Deliverables

- `research/opentm2-v1.1.11/distribution/KIT_AUDIT.md`: every file of the public kit with its class and action; for the
  main kit, the classes, counts and actions, without personal details.
- `research/opentm2-v1.1.11/distribution/PATCH_DESIGN.md`: the base rule, the format comparison and the choice, the
  patch and info file layout, the patcher's steps and messages, the kit layout, the tool changes, a release-note
  template, and the decision note.
- `research/opentm2-v1.1.11/distribution/tools/`: `make_patch.py`, `apply_patch.ps1`, `restore_exe.ps1` and their tests
  (synthetic files only).
- Never in git: patch files, exes or game files. A patch is a release asset made by the build chain.

## Acceptance criteria

- On a test copy: base exe plus patch gives exactly the x97n exe (MD5 `c4128b3ae5cd3172788f9174036a1f13`, SHA-256
  recorded); the rollback gives back exactly the base.
- A wrong base, an exe already patched, and a missing or locked file each stop with a clear message and change nothing.
- A stopped run leaves either the original exe or the checked result, never a half-written exe.
- The new kit holds no game file and nothing made from one; KIT_AUDIT lists every file of the old and the new kit with
  its class.
- The kit's existing flow (`README_FIRST.txt`, `s0`, `run_all`, `finish`) works unchanged apart from the patch step.
- The decision note is neutral and lists the owner's options.

## Pitfalls

- **One patch fits one base.** The owner's PC and the second test PC must have the same original exe (version and
  hash). Otherwise make one patch per known base.
- **Never commit or upload the base exe or a patched exe.** The generator runs locally.
- **A patch may still hold a few original bytes.** The mod's code caves keep copies of the instructions its hooks
  displaced ([rosetta README](../rosetta/README.md), method step 4). A byte-run patch stores them as data; a VCDIFF
  delta can usually copy them from the player's own base instead. Either way it is small; say so in the audit.
- **MD5 alone is weak against deliberate tampering.** Add SHA-256; keep MD5 for the kit's habit.
- **Do not copy OpenTM2's unchecked download** (`src/runtime/update.c:157-165`).
- **A running exe is locked by Windows.** Refuse while the game runs (the kit's scripts already track `$PN`).
- **Folder rules.** Keep the kit's rules: outside OneDrive, no `[ ]` in the path.
- **Security tools** sometimes flag programs that write exes. Keep the patcher a readable script; never pack it.
- **Third-party diff tools** change licence between versions; check the exact build you would ship.
- **Data files.** If a kit changes game data files (levels, cars), the same rule applies. Vehicles converted from other
  games cannot become patches against files the player does not own: they need the player's own copy of that game and
  a converter, or they stay out.
- **Decide nothing for the owner.** Write the options neutrally and leave the choice to the owner.

## Progress log

