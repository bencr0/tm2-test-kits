# Archive inventory: the three OpenTM2 v1.1.11 uploads

**The three archives hold two things: the OpenTM2 v1.1.11 source release (the `.zip` and the `.tar.gz`, whose contents
are byte-identical) and the matching Windows x64 binary release.** No game files are in any of them. Three git
submodules (the TM2 decompilation, PSY-Z and Opus) are empty folders in the source release, so the source cannot be
built from these archives alone.

Checked on 2026-12-05 in a cloud session. Nothing in the archives was executed; all analysis is static.

## The files

| Upload | Kind | Size (bytes) | SHA-256 |
|---|---|---|---|
| `OpenTM2-v1.1.11-Windows-x64.zip` | Binary release (GitHub release asset) | 18,715,046 | `8c0c186e4d3fbe7c4e2bd7b38607a5ccc75826027c914e4107705855449fbb17` |
| `OpenTM2-1.1.11.zip` | Source release ("Source code (zip)") | 3,373,109 | `d092bfe743bec47a02518b8164366c80134f5ea6f8f74fd11b2074f86ef6bace` |
| `OpenTM2-1.1.11.tar.gz` | Source release ("Source code (tar.gz)") | 3,191,608 | `f86ba6cbbf1a0dc319df02f2e639e6c20d52c483fa969549b17731aaf70fbb0d` |

- `diff -rq` of the two extracted source trees reports no difference: 377 files, 442 archive entries with folders.
- Upstream: `github.com/Tokatta007/OpenTM2` (releases), website `opentm2.pages.dev`, distributed also through
  RecompLauncher (`recomplauncher.json`).
- Version history visible in the source: v1.0.0 on 2026-11-20 to v1.1.11 on 2026-12-05 (`BALANCE_CHANGES.md`). The
  version numbers ran through 1.0.0-1.0.25 and 1.1.0-1.1.11 in those 15 days (23 distinct versions are named in the
  source), so updates are frequent, sometimes several a day. The built-in updater installs the first `.zip` asset of
  the GitHub "latest" release (`docs/RELEASE.md`).

## The Windows x64 release (21 files, 70,837,102 bytes unpacked)

| File | Size (bytes) | Date in zip | Note |
|---|---|---|---|
| `OpenTM2.exe` | 70,063,616 | 2026-12-05 | PE32+ GUI x86-64; SHA-256 `732f03576c8f3c16d4b99cdd417b61783a1e193efba008880dcb12fed292c128`. See [the binary notes](subsystems/17-windows-release-binary.md). |
| `tm2pc.exe` | 145,920 | 2026-11-28 | PE32+ GUI x86-64; SHA-256 `14a72230db976bac19ae645c20784af57f2c958f411ccfbcc8a843150af5b0fd`. Older date than the main exe. See the binary notes. |
| `fonts/` (4 files) | 525,382 total | 2026-12-05 | Averia Serif Libre Bold (SIL OFL), the Flexure glyph atlas (restricted, below) |
| `art/` (7 files) | 67,979 total | 2026-12-05 | Kill-feed pictures and the heart pickup by the artist Gibbers; mode icons from game-icons.net (CC BY 3.0) |
| `mods/` (7 files) | 32,871 total | 2026-10-25 to 2026-11-30 | The mod templates and guides for arenas, characters and skins |
| `recomplauncher.json` | 1,334 | 2026-11-28 | The RecompLauncher manifest |

Every packaged asset (`fonts/`, `art/`, `mods/`, `recomplauncher.json`) is byte-identical to its copy in the source
tree. Only `assets/icon/` (the icon and its `.rc`) is source-only, since it is compiled into the exe.

## The source release (377 files)

| Folder | Files | What it holds |
|---|---|---|
| `src/` | 130 | The PC runtime, menus, netcode, Vanilla Plus, profiles, mods, settings |
| `tools/` | 108 | The MIPS-to-C recompiler, disc/art/audio tools, master server, net simulator, tests, perf tools |
| `third_party/` | 46 | Single-file libraries (dr_flac/dr_mp3, miniz, pl_mpeg, stb_truetype/stb_vorbis) and 35 patches (33 for PSY-Z, 2 for SDL); the 36th patch is `decomp/patches/0001-port-hooks.patch` |
| `tests/` | 29 | Recorded test baselines (JSON) |
| `docs/` | 28 | 24 design documents, the function inventory JSON, stats samples, images |
| `assets/` | 20 | Fonts, art, icon, mod templates |
| `decomp/` | 6 | OpenTM2's changes to the decompilation's C (hybrid build) |
| `.github/` | 3 | Issue templates |
| `references/TM2-Decomp/` | 0 | Empty submodule |

By language: 97 `.c` files (82,438 lines) and 55 `.h` files (32,498 lines), of which 72,857 lines are first-party C in
`src/`, `tools/` and `decomp/`; 49 Python files (8,611 lines); 27 Markdown files (4,503 lines); 36 patches (49,646
lines); 36 JSON files (111,986 lines, mostly test baselines, stats samples and the function inventory).

The largest first-party files: `src/ui/options.c` (20,144 lines), `src/vplus/fixes.c` (8,523), `src/assets/uibuild.c`
(2,379), `src/net/game_tm2.c` (2,057), `src/net/lobby.c` (1,417), `src/profile/profile.c` (1,391),
`src/net/session.c` (1,382).

## What is missing from the archives

| Missing | Why it matters | Where it lives |
|---|---|---|
| `references/TM2-Decomp/` (submodule) | The hybrid release build and much game knowledge (named C for every game function, docs such as `ARENA_SWITCHES.md` and `TEXTURE_BANKS.md` that OpenTM2's docs cite) | `github.com/Tokatta007/TM2-Decomp` |
| `third_party/psyz/` (submodule) | The renderer/SPU/window library the 33 `psyz-*.patch` files apply to | `github.com/Xeeynamo/psyz` |
| `third_party/opus/` (submodule) | Voice chat codec (pinned v1.5.2 per `CMakeLists.txt:191`) | `github.com/xiph/opus` |
| The retail executable `SCUS_943.06` and disc | Needed for any build and to run the game; never distributed | The player's own PlayStation disc (USA, SCUS-94306) |
| The 1997 PC version | Optional input for sharper menus and arena textures | The player's own PC disc or install |

OpenTM2's `.gitignore` also names private reference checkouts its author keeps beside the repository and never
commits: the PC version of TM2, the "OpenPete" source, mods kept for study, the Rogue Trip partial decompilation, and
decomp tools (m2c, splat, llvm-mingw).

## Licensing in brief

- **OpenTM2's own code and docs: MIT** (`LICENSE`), copyright 2026 Tokatta007 and the OpenTM2 contributors.
- **Not covered by MIT:** Twisted Metal 2's code and content (the build recompiles the code from the player's own
  disc); third-party code (each under its own license: miniz MIT-style, stb and dr_libs public domain or MIT-0,
  pl_mpeg MIT, PSY-Z MPL-2.0 core, SDL zlib, Opus BSD; per the file headers and `CMakeLists.txt:20,47,191`); the game-icons.net symbols (CC BY 3.0); Averia Serif Libre
  (SIL OFL 1.1).
- **The Flexure glyph atlas (`assets/fonts/flexure.atlas`) is restricted:** used by permission of T26 under a
  non-commercial game license; it may be used only in this Twisted Metal 2 port and its derivatives (forks, community
  builds, mods, other platforms) while the game stays free; it may not be extracted for any other project, and no
  Flexure font file may ever be added.
- **Practical consequence for the TM2 PC mod:** OpenTM2's code and documentation can be studied, quoted with
  attribution, and reused under MIT. Reusing the Flexure atlas outside an OpenTM2 derivative is not allowed. Game
  knowledge in OpenTM2 (addresses, formats, tables) is facts about a copyrighted game; the safe pattern is the one
  OpenTM2 itself follows: ship code and documentation, never the game's files.

## Handling notes

- The archives were extracted into separate empty folders of the session scratchpad; nothing was built or run. Binary
  analysis used a Python venv (`pefile`, `capstone`) with isolated interpreter mode.
- None of the archive content is committed to this repository; only these notes are. See the open questions in
  [QUESTIONS.md](QUESTIONS.md) for the owner's decision on keeping copies.
