# Assets, disc images and the first-run UI build (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 reads the player's own game discs (the PS1 disc image and the 1997 PC version's disc or install),
> decodes TIM / TPC / PCX art, builds its menu pictures and the PC "sharper arena textures" table on first run, and the
> Python and C art/asset tools behind it. Files: `src/assets/{discfs.c,discfs.h,tim.c,tim.h,uibuild.c,uibuild.h,hd_picks.h,movie_picks.h}`,
> `tools/disc/*`, `tools/art/*` (the `.pbm` masks noted only), `tools/asset_check/*`, `tools/font/make_atlas.c`,
> `tools/test/{asset_check.py,ui_build_check.py}`, `docs/{MENU_ART.md,PORTRAIT_UNLOCKS.md}`, `assets/art/*`,
> `assets/fonts/*` (notices). All read fully, except: `tools/art/net_background.py` lines 80-150 (its C twin,
> `uibuild.c:708-1001`, was read fully), and the PNG/IO helpers of `team_masks.py` / `team_preview.py` (skimmed).
> Read for context: `docs/FIRST_RUN_SETUP.md`, and the cited lines of `src/runtime/setup.c` and `src/vplus/hd_textures.c`.

## Summary

This slice is OpenTM2's "bring your own discs" layer. The port ships no game art. On first start, `ui_build()`
(`src/assets/uibuild.c:2325`) opens the PS1 disc image and, if given, the 1997 PC version (ISO or installed folder).
It decodes PlayStation TIM images, the PC's `.TPC` texture packs and its 24-bit PCX screens. It then writes about 78
BMPs (about 75 MB, `docs/FIRST_RUN_SETUP.md:3`) into `ui/`, plus `hd_arena.bin`: 108 PC arena textures that are the
PS1's at twice the size. The C builder is a picture-for-picture port of about 3,200 lines of Python
(`tools/art/ui_assets.py` and helpers), and a test checks it byte for byte against that Python
(`tools/test/ui_build_check.py`). To get identical bits it reimplements CPython's float `sum()`, `math.hypot` and the
MT19937 `random` module, and on Windows it loads `pow`/`exp` from ucrtbase (`uibuild.c:24-59, 1697-1776`). It is
mature, deterministic and tested. For the TM2 PC mod the builder code itself is of little use, because it makes
OpenTM2's own menus. But the slice is the best available map of **which 1997 PC files hold which pictures, and how they
are encoded**:

- `.TPC` is a 16-byte header, then `{u32 size; TIM}` entries;
- its 15-bit colours are RGB-ordered, and its TIM flags carry an unexplained bit 4;
- `.DPC` pointers (shown for `GLACIER.DPC`) are PS1 addresses based at `0x80019C40` (file offset = pointer - base);
- the PC menu screens are 640x480;
- the PC CD's ISO names use `_` where the installed files use `-`.

It also offers:

- a tested way to match PS1 textures to PC textures (`hd_audit.c`);
- the PS1 font glyph tables (N1, D2);
- the addresses of the PS1 functions that report game events (N14);
- arena-picture templates (N17);
- MIT-licensed extraction tools we can adopt after review.

## Files

| File | Lines | Role |
|---|---|---|
| `src/assets/discfs.h` / `.c` | 19 / 267 | Disc image or folder file system: ISO 9660 walk, `.cue`/`.mds`/`.ccd`, 2048/2352/2448-byte sectors, raw sectors for movies |
| `src/assets/tim.h` / `.c` | 28 / 162 | TIM, TIM-pack (`.TMS`/`.TPC`) scan and PCX decoding to RGBA |
| `src/assets/uibuild.h` / `.c` | 13 / 2379 | The first-run builder: 17 steps writing `ui/*.bmp`, `gamefont.txt`, `santa.tms/.dmd`, `hd_arena.bin`, `setup.txt` |
| `src/assets/hd_picks.h` | 113 | Generated: 108 pairs (PS1 pack, index) to (PC pack, index) |
| `src/assets/movie_picks.h` | 100 | Generated: 95 movie stills (id, who, movie, frame, crop x, gain) |
| `tools/disc/cdimage.py` | 117 | Python ISO 9660 reader for a raw `.cue`/`.bin` (data track) |
| `tools/disc/tim.py`, `pcx.py` | 140, 55 | Python TIM/TPC and PCX decoders and a PNG writer (the originals of `tim.c`) |
| `tools/disc/extract_images.py` | 209 | Gallery extractor for the PS1 disc or a PC folder (`--pc`): PNGs, shared vs per-level sprites, `index.html` |
| `tools/disc/extract_music.py` | 59 | `.DA` music entries to WAV (44.1 kHz stereo) |
| `tools/art/ui_assets.py` | 559 | Python original of `uibuild.c`; `--templates` writes the mod arena-picture templates |
| `tools/art/clean_menus.py` | 235 | Removes baked-in menu text by pixel voting over 13 screens that share one glass picture |
| `tools/art/carsel_road.py` | 179 | Texture synthesis under car select's legend box |
| `tools/art/net_background.py` | 253 | Harmonic fill and block quilting to clean `NETMAIN.PCX` |
| `tools/art/duel_text.py` | 272 | Sets new lines in COWIN's lettering, using COWIN's own glyphs |
| `tools/art/carinfo_stats.py` | 127 | Changes the stat balls (ARMOR / SPECIAL WEAPON / SPEED) on Car Info pictures |
| `tools/art/santa.py` | 112 | Turns the PC Santa (from `GLACIER.DPC`/`.TPC`) into PS1 `santa.tms` + `santa.dmd` |
| `tools/art/movie_portraits.py` / `.json` | 141 / 97 | Movie stills via ffmpeg (`psxstr`); 95 picks |
| `tools/art/hd_picks.txt`, `hd_picks_h.py`, `movie_picks_h.py` | 111, 25, 20 | Pick lists and their C-header generators |
| `tools/art/team_masks.py`, `team_preview.py`, `team_masks/*.pbm` | 536, 129, 22 files | Team-colour CLUT masks per car (generator of `src/vplus/team_paint.h`). Masks are 1-bit PBMs: 128x128, Dark Tooth's 256/128/64/32 |
| `tools/art/portrait_sheet.py` | 153 | Portrait review gallery and `.xlsx` |
| `tools/art/turntable.py`, `hud_preview.sh` | 87, 33 | Dev captures driven by environment variables, menu scripts and input tapes |
| `tools/art/icons/*` | 9 SVG + 1 HTML | game-icons.net symbols (CC BY 3.0) for the mode icons |
| `tools/asset_check/asset_check.c`, `ui_build_check.c`, `hd_audit.c` | 56, 23, 135 | C test drivers. `hd_audit` finds PS1-to-PC texture twins by content |
| `tools/test/asset_check.py`, `ui_build_check.py` | 86, 68 | Harnesses that check the C output equals the Python output |
| `tools/font/make_atlas.c` | 161 | Signed-distance glyph atlas (`TM2GLYF1`) from a font, via stb_truetype |
| `docs/MENU_ART.md`, `docs/PORTRAIT_UNLOCKS.md` | 73, 170 | Menu-cleaning inventory; portrait unlock table and event-function addresses |
| `assets/art/*` | 6 PNG + `CREDITS.txt` | `mode_icons.png` 2304x256, kill-feed pictures (32x32 / 64x32), heart pickup 35x64 |
| `assets/fonts/*` | 4 files | Averia Serif Libre (SIL OFL); `flexure.atlas` (T26 permission, restricted) |

## How it works

### Disc layer (`discfs.c`)

`discfs_open(path)` (`discfs.c:166`) accepts either a folder or an image file.

- **Folder:** walked recursively, at most 8 levels deep (`discfs.c:114-158`).
- **`.cue`:** the first `FILE` (the data track) beside it; if that file is missing, `cue_bin_fallback` from
  `runtime/cd.c` (`discfs.c:86-112`).
- **`.mds` / `.ccd`:** the same-named `.mdf` / `.img` (`discfs.c:187-188`).

The sector size is detected, not trusted (`discfs.c:192-204`):

- a sync pattern `00 FF x10 00` means 2352-byte raw sectors;
- the mode byte then says where the user data is: mode 2 at +24, otherwise +16;
- a second sync at 2448 but not at 2352 means 2448-byte raw sectors with subchannel data.

The primary volume descriptor at LBA 16 must say `CD001`; the root record at PVD+156 starts the walk
(`discfs.c:206-209`). The walk strips `;1` and a trailing dot, and gives up on directories over 1 MB
(`discfs.c:53-84`). Paths are stored upper-case, from `/`. `discfs_find` ignores case and treats `-` and `_` as equal,
"the PC disc's ISO 9660 names have '_' where its installed files have '-'" (`discfs.c:232-242`). `discfs_raw` returns
whole 2352-byte sectors, which the STR movies need (`discfs.c:224-229`).

### Decoders (`tim.c`)

`tim_parse` (`tim.c:16-63`) reads standard PS1 TIMs:

- magic `0x10`;
- flags: bits 0-1 give 4/8/16/24 bpp, bit 3 means a CLUT is present;
- only flag bits 0, 1, 3 and 4 are accepted (`tim.c:10-14`), because bit 4 is set on many PC `.TPC` images;
- 4/8-bit images without a palette get a grey ramp.

`tim_scan` (`tim.c:65-79`) finds every TIM in a pack. It steps 4 bytes at a time and skips each parsed TIM, rounded up
to 4 bytes. **It never reads pack headers.** `tim_rgba` (`tim.c:81-114`) expands each 5-bit channel as
`x<<3 | x>>2`, treats colour `0x0000` as transparent, and swaps red and blue when `swap_rb` is set (PC `.TPC`).
`pcx_rgba` (`tim.c:122-162`) decodes RLE PCX with 8 bits per plane: either 1 plane with the `0x0C` marker and a
768-byte palette at the end of the file, or 3 planes (24-bit).

### Builder (`uibuild.c`)

`ui_build(ps1, pc, out, progress, ctx)` (`uibuild.c:2325-2379`) first checks its two sources (`:2334-2340`):

- the PS1 disc must hold `/SCUS_943.06` (USA);
- the PC source must hold `/SHELLDB1/TITLE.TPC` and `/LEVELDB/GLACIER.TPC`.

It then runs 17 steps (`:2348-2353`): menus, the menus' backgrounds, the network screen, Vanilla Plus car info, the
co-op duel screen, car select, the Antarctica Santa, Sweet Tooth's hair, portraits and car info, arenas, weapon icons,
the sharper battle textures, the Credits picture, the movie portraits, the opponent plates, the highlight bar and the
game's font.

A `Source` (`:82-90`) caches one decoded pack (up to 1,024 TIMs). Without a PC source, a "stand-in" Source on the PS1
disc takes the PC's place (`:92-134`):

- each `.TPC` path becomes the `.TMS` of the same name;
- `/SHELLDB1/SHOWOPS*` becomes `/SCREEN/`;
- index tables per picture map PC indices to PS1 ones (`PORTRAITS_PS1`, `ICONS_PS1`, `ps1_of_pc`);
- 320x240 screens are doubled to 640x480.

In that mode, steps that need PC-only data fail softly (`:2359-2362`).

Output is 24-bit BMP; keyed pictures use magenta `FF00FF` where transparent (`:152-192`). `ui/setup.txt` holds
`version 3` and `pc 0|1` (`uibuild.h:6`, `:2372-2376`). The setup window calls the builder on a thread
(`src/runtime/setup.c:158, 357`). A newer `UI_BUILD_VERSION` rebuilds from the discs saved in `tm2pc.ini` without
asking (`FIRST_RUN_SETUP.md:66-67`, `setup.c:282-286`).

Picture techniques, each a small reusable idea:

- **Pixel voting:** 13 screens share one glass picture. Where at least 3 agree on a pixel (2 for dark pixels), it is
  bare glass; text areas are replaced from that clean plate (`:497-573`).
- **Tone matching:** monotone per-channel curves map the voted plate to GLASS2's levels (`:575-604`).
- **NETMAIN cleaning:** harmonic fills (over-relaxed Gauss-Seidel, factor 1.9) and 6x6 block quilting remove the boxes
  from NETMAIN (`:708-973`).
- **Road synthesis:** 14x14 patches, 400 candidates each, seed 7, continue the road under car select's legend
  (`:1778-2000`).
- **Glyph cutting:** letters are cut from COWIN, with a radial colour model, to set new lines in its lettering
  (`:1071-1695`).
- **CRC-keyed HD table:** see section C below (`:2243-2312`).

### Tools and tests

The Python tools under `tools/disc` are the originals of the C readers (`tim.h:1-2`: the C replaces them).

- `tools/test/asset_check.py` runs the C `asset_check` over the PS1 `.cue`, the PC folder and the PC ISO. Every image
  must have the same size and RGBA CRC as the Python decode (`asset_check.py:54-82`).
- `ui_build_check.py` requires every output file to be byte-identical to the Python build, except the movie stills
  (average difference under 3 per channel) and the new files (`ui_build_check.py:19-64`).
- `hd_audit.c` found the candidates for the 108 HD pairs; each pair was checked by eye and three were added by hand
  (`hd_picks.txt:1-3`).
- Dev captures run the game with a fixed seed, a VBlank-indexed input tape and environment-variable menu scripts
  (`hud_preview.sh:21-27`, `turntable.py:58-63`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Disc/folder reader | ISO 9660 on `.cue/.bin`, `.iso`, `.mdf/.mds`, `.img/.ccd`; 2048/2352/2448-byte sectors; folder walk | `discfs.c:166-212` | shipped |
| TIM/TPC/PCX decoding | RGBA from 4/8/16/24-bit TIMs; RGB-ordered `.TPC`; 8/24-bit PCX | `tim.c:16-162` | shipped |
| First-run UI build | About 78 BMPs plus 6 data/text files in `ui/`, about 2 s | `uibuild.c:2325` | shipped |
| PS1-only mode | Builds from the PS1 disc alone (screens doubled, index maps) | `uibuild.c:92-134, 2356-2362` | shipped |
| Menu text removal | Voting, tone curves, legend detection, removal of the PS1's rule line | `uibuild.c:497-706` | shipped |
| NETMAIN cleaning | Harmonic fill and quilting | `uibuild.c:708-1001` | shipped |
| Car-select road | Patch synthesis and an extended centre dash | `uibuild.c:1778-2000` | shipped |
| Co-op duel text | New lines from COWIN's glyphs (PC) or hand-picked shapes (PS1) | `uibuild.c:1071-1695` | shipped |
| Vanilla Plus car info | Adds or removes stat balls on the BIOS INFO pictures | `uibuild.c:1003-1069` | shipped |
| Santa restoration | PC GLACIER Santa to `santa.tms`/`.dmd` for the PS1 level | `uibuild.c:2002-2089`; `santa.py` | shipped |
| Movie portraits | 95 STR stills decoded by the runtime's MDEC, 120x240 crops | `uibuild.c:2138-2241` | shipped |
| HD arena textures | 108 PC textures (2x), keyed by the PS1 TIM's CRC-32, in `hd_arena.bin` | `uibuild.c:2243-2312`; `hd_picks.h` | shipped |
| Game font sheet | UAFONT1 + CPFONT, Scale2x then 2x; glyph tables read from SCUS | `uibuild.c:448-495` | shipped |
| Gallery extractor | Every image to PNG plus HTML (PS1 disc or PC folder) | `tools/disc/extract_images.py` | shipped (dev tool) |
| HD audit | Matches PS1 `.TMS` images to PC `.TPC` images by content | `tools/asset_check/hd_audit.c` | shipped (dev tool) |
| SDF font atlas | `TM2GLYF1` atlas from a font (CMake target excluded from the default build) | `tools/font/make_atlas.c` | shipped (dev tool) |
| Team colour masks | Masks of CLUT entries per car; HSV recolour | `team_masks.py`, `team_preview.py` | shipped (generator) |
| Arena picture templates | A 2:1 frame and a card template for arena mods | `ui_assets.py:421-464` | shipped (Python only) |
| Portrait unlocks | 137-portrait table; feats from wrapped game functions | `docs/PORTRAIT_UNLOCKS.md` | shipped (doc; the code is in another slice) |

## Game knowledge harvested

### A. The 1997 PC version files that OpenTM2 reads (exact list)

| Path (PC disc or install) | Format and contents | What OpenTM2 takes | Source |
|---|---|---|---|
| `/SHELLDB1/TITLE.TPC` | TPC; images 1-19 are 128x128 frames | Sweet Tooth's flaming hair, 19 frames, one per frame at 30/s | `uibuild.c:216-227`; `ui_assets.py:17-19` |
| `/SHELLDB1/TITLE.TIM` | TIM 640x480 | Title picture | `uibuild.c:329` |
| `/SHELLDB1/CARSEL.TPC` | TPC: 64x128 portraits; image 1 the SELECT CAR / CAR INFO title sheet; image 24 the 1-player emblem, 25 the 2-player emblem | Two portraits per driver, pairs `{8,14},{5,0},{26,9},{3,15},{4,16},{10,17},{7,18},{6,19},{11,20},{12,21},{13,22},{2,23},{27,28},{29,30}` in car-select order | `uibuild.c:229-230, 333-341` |
| `/SHELLDB1/CARSEL.TIM` | TIM 640x480; its legend box is solid black in every version | Car-select background | `uibuild.c:1789`; `clean_menus.py:52-54` |
| `/SHELLDB1/LEVELSEL.TPC` | TPC: image 0 the bare brick wall; images 1-8 arena pictures, 512x256; image 2's frame opening is (15,8)-(496,248) | Arena n uses TPC image `{0,2,3,1,5,6,4,8,7}[n]` | `uibuild.c:275-318`; `ui_assets.py:46, 534-542` |
| `/SHELLDB1/SINGLE.TIM`, `MULTI.TIM`, `SHOWOPS1-8.TIM`; `/SHELLDB2/OPTS.TIM`, `AUDIO.TIM`, `HISTORY.TIM` | TIM 640x480, all on one shared glass picture | The voted clean plate; line-ups | `uibuild.c:343-350, 500-505` |
| `/SHELLDB2/GLASS2.TIM` | TIM 640x480 | Clean glass; reference for tone matching | `uibuild.c:325, 695` |
| `/SHELLDB2/COWIN.TIM`; `CREDIT01, 02, 04, 05, 06, 07.TIM` | TIM 640x480 | Co-op win lettering; emblem plate | `uibuild.c:1206-1260, 1414-1695` |
| `/SHELLDB3/NETMAIN.PCX` | 24-bit PCX 640x480; boxes for MULTIPLAYER OPTIONS, SELECT NETWORK PROVIDER, DRIVER NAME, DRIVER ALIAS | Network background | `uibuild.c:711-716, 858`; `net_background.py:39-47` |
| `/SHELLDB3/SC-{NONE,LA,MOSC,PARIS,AMAZ,NY,ANT,HOLL,HONG,SWAMP,CYB,OROOF}.PCX` | 24-bit PCX 344x260 with a 10-pixel stone border | Level-select cards, arena choice 0-11 | `uibuild.c:274-313`; `ui_assets.py:402-422` |
| `/SHELLDB3/LOAD_BG`, `SAVE_BG`, `LOAD`, `SAVE`, `AUDIO_BG` `.PCX` | PCX | Cleaned PC load, save and audio screens (Python tools only) | `clean_menus.py:42-49` |
| `/BIOS/<code>INFO.TIM` (14 drivers) | TIM 640x480; stat ball slots at x 203, 231, 261, 289, 317; rows near y 373, 402, 431 | Car info; a 240x480 portrait cropped from each car's own x0 | `uibuild.c:233-235, 249-260, 1005` |
| `/LEVELDB/BURB.TPC` | TPC | HUD icons, images 302, 299, 305, 43, 306, 307, 304, 105, 33, 301 = homing, fire, power, napalm, remote, ricochet, lightning, health, turbo, special | `uibuild.c:355`; `ui_assets.py:361-364` |
| `/LEVELDB/{BURB,DEN,DISH,FREEWAY,GLACIER,HKONG,ISLANDS,PARIS,ROOF,SWAMP}.TPC` | TPC; 108 images at twice the size of their PS1 twins, at most 256x256 | Sharper arena textures | `hd_picks.h:4-113`; `uibuild.c:2275` |
| `/LEVELDB/GLACIER.DPC` (at least 0x3C430 bytes) and `GLACIER.TPC` images 296-298 (64x64, 8-bit) | DPC model + TPC | The Santa pedestrian, "516 #2" | `uibuild.c:2008-2089` |
| (dev only) `/LEVELDB/SROOF.TPC`; `/CARSDB/{AX,BB,FL,HH,HS,IR,MG,MN,OT,PV,RK,SP,ST,TH,WH}.TPC` | TPC | Audit only; no car texture is sharper on the PC | `hd_audit.c:93-105`; `FIRST_RUN_SETUP.md:79` |

**Never read:** `TM2.EXE` (only named as the marker of the install folder, `FIRST_RUN_SETUP.md:11`), `SINTAB.DAT`, the
PC's BMP/RAW/WAV files, any `CARSDB` `.DPC`, any `LEVELDB` `.DPC` other than GLACIER, and the PC's movies and audio.
Movies and music come from the PS1 disc.

### B. PC format details

1. **TPC container.** OpenTM2 treats `.TPC` as a 16-byte header followed by back-to-back `{u32 size; TIM bytes}`
   entries. It finds the k-th image by walking the sizes from offset 0x10 (`santa.py:31-43`, `uibuild.c:2024-2027`).
   The PS1's `.TMS` "TXSP" container instead has: magic `TXSP` (0x50535854), version 0x43, a stamp, a count, then one
   4-byte key per image before the entries (`uibuild.c:2016-2021`, `hd_textures.c:121-127`). So the PC pack seems to
   drop the key table. This is inferred: OpenTM2 does not decode the 16-byte header.
2. **TPC colour order.** 15-bit colours are stored `0RRRRRGGGGGBBBBB` (red high), the reverse of the PS1's
   `SBBBBBGGGGGRRRRR`. Bit 15 is kept. The conversion is `(c&0x8000)|((c&0x1F)<<10)|(c&0x3E0)|((c>>10)&0x1F)`
   (`santa.py:46-47`, `uibuild.c:2036-2039`). The PC's stand-alone `.TIM` files keep the PS1 order; without the swap,
   the car cards, the hair and the bars come out blue (`tim.py:9-14`).
3. **TIM flag bit 4** is "set on many images in the 1997 PC version's .TPC packs, meaning unknown" (`tim.py:3-7`,
   `tim.c:13`).
4. **Transparency.** `0x0000` is transparent everywhere. The team recolour writes `0x0421` instead of black, so as not
   to punch holes (`team_preview.py:56-66`, `team_masks.py:248-250`).
5. **Sizes.**
   - PC menu screens are 640x480: the PS1's 320x240 doubled (`uibuild.c:126-133`).
   - "Most PC arena textures are the PS1's at the same size; 108 are the same picture at twice the size"; "Cars: none
     sharper" (`FIRST_RUN_SETUP.md:76-79`).
   - An earlier audit by name and index counted "1,411 images"; that was wrong, because the packs' orders differ
     (`FIRST_RUN_SETUP.md:48, 76-78`).
   - `HONGKONG.TPC` (388 images) has no PS1 twin by that name; `CARCARDS` is PC-only (`FIRST_RUN_SETUP.md:48-50`).
6. **DPC.** `GLACIER.DPC`, the only DPC read, is a memory image whose pointers are absolute PS1 addresses built for
   base `0x80019C40` ("relocated at install", `santa.py:24`, `uibuild.c:2010`). File offset = pointer - `0x80019C40`
   (`uibuild.c:2067-2071`). The same address is where the PS1 game parses an arena's pack:
   `bitmapParseContainer(0x80019C40, 0)` (`hd_textures.c:3`).
   In `GLACIER.DPC` (`santa.py:75-101`):
   - the "select 516 #2" node is 16 bytes at 0x03C41C (`09 05 04 02 02 00 03 00 ...`);
   - the standing and hit animation nodes are 0x20 bytes each, at 0x03C2B4 and 0x03C3F0, with the next pointer at
     +0x1C;
   - five 44-byte mesh nodes sit at 0x03C1FC, 258, 2DC, 338 and 394, each with a primitive pointer at +0x0C;
   - the PC billboard primitive holds s16 half width, half length and "extra" at +6;
   - the PS1 form of the primitive is 36 bytes: `04 01 09 09`, a vertex, the sizes, then six words with 64x64 UVs.
7. **PCX.** The SHELLDB3 screens are 24-bit (3 planes of 8 bits) RLE (`pcx.py:1-5`).
8. **Disc names.** The PC CD's ISO names have `_` where the install has `-` (`discfs.c:236`). OpenTM2 targets PC
   "v1.0.3" (`FIRST_RUN_SETUP.md:22`).

### C. How PC textures are matched to PS1 textures

- **Offline content audit** (`hd_audit.c:36-128`). For each PS1 image, every PC image of the same or double size is a
  candidate. The score is the see-through mismatch (%) plus the mean absolute colour error after averaging the PC image
  down 2x2; among the double-size candidates, the best brightness correlation is also reported. People then checked the
  pairs by eye. The final list, `hd_picks.txt`, has 108 pairs: HKONG 39, PARIS 31, FREEWAY 11, ROOF 7, SWAMP 7,
  GLACIER 6, DEN 3, ISLANDS 2, DISH 1, BURB 1. The PC's changed effects and details were left out (`hd_picks.txt:1-3`).
- **Runtime key.** The CRC-32 (polynomial 0xEDB88320) of the PS1 TIM's bytes (`uibuild.c:2245-2253, 2273`).
  `hd_arena.bin` holds `"TM2H"`, version 1, a count, then entries `{crc, u16 w, u16 h, RGBA}`; see-through pixels take
  their neighbours' colour (4 passes) (`uibuild.c:2257-2311`). The renderer checks the VRAM pixel and CLUT CRCs before
  it swaps a texture (`hd_textures.c:156-162`).
- **Menus** use fixed index tables per picture: `PORTRAITS` vs `PORTRAITS_PS1`, `ICONS` vs `ICONS_PS1`, `tpc_of` vs
  `ps1_of_pc` (`uibuild.c:229-232, 279-280, 355-356`).

### D. PS1 disc facts

- **Executable.** `SCUS_943.06` is the USA executable. Its load address is read from the PS-X EXE header at 0x18;
  file offset = address - base + 0x800 (`uibuild.c:474-483`). The setup window also uses its size, 737,280 bytes, to
  recognise the disc (`src/runtime/setup.c:130`).
- **Font glyph tables** in `SCUS_943.06`: 77 glyphs (`'0'` to `'|'`) of 6 bytes each, `{u, v, w, h, s16 yoff}`.
  - `0x8016297C`: fonts 0, 1 and 5 (font 5 has spacing 7);
  - `0x80162B4C`: font 6;
  - `0x80162D58`: shell font 2, CPFONT (`uibuild.c:448-449`, `ui_assets.py:264-271`).

  The sheets are `/SCREEN/UAFONT1.TIM` (in battle) and `/SCREEN/CPFONT.TIM` (shell). The game's own typeface is
  Flexure, by T26 (`MENU_ART.md:3-5`, `assets/fonts/Flexure-NOTICE.txt:4-6`).
- **STR movie sectors.** A video sector's user data starts `60 01`. The sector number is at +4, the sectors per frame at
  +6, the frame number at +8, width at +16 and height at +18; 2016 payload bytes follow from +32. Subheader submode bit
  2 marks audio (`uibuild.c:2155-2165`). Two short movies use version-1 frame headers (`movie_portraits.py:46-61`).
- **Ending movies:** MONSTERT Hammerhead, COPCAR Outlaw 2, HUMVEE Warthog, MRGRIM Mr. Grimm, DUNE Grasshopper,
  IMPALLA Thumper, VETTE Spectre, ROADKILL, INDY Twister, AXEL, FRONTL Mr. Slam, HEARSE Shadow, SWEET, MINION
  (`portrait_sheet.py:33-34`).
- **Shared gameplay images.** Each arena pack carries about 140 shared gameplay images (HUD, weapons, pickups,
  explosions), with level-specific palettes (`extract_images.py:131-142`).
- **Car textures.** A car's body texture is image 0 of `/TMS/<code>.TMS`: 128x128, 8-bit. Dark Tooth's paint spans
  several `BB.TMS` images, each with its own CLUT (`team_masks.py:485-488`). His image-0 mask is 256x256, so that
  image is probably 256x256 too (an inference from the mask's header). Minion's car-select texture is `CARSEL.TMS`
  image 0, 256x128, with its CLUT at VRAM (768,36) (`team_masks.py:346, 364-368, 440-446`).

### E. Tables

- **Car codes**, in car-select index order: 0 HH Hammerhead, 1 OT Outlaw 2, 2 WH Warthog, 3 MG Mr. Grimm,
  4 PV Grasshopper, 5 TH Thumper, 6 SP Spectre, 7 RK Roadkill, 8 IR Twister, 9 AX Axel, 10 FL Mr. Slam, 11 HS Shadow,
  12 ST Sweet Tooth, 13 MN Minion, 14 BB Dark Tooth (`uibuild.c:233-235`, `team_masks.py:34-36`,
  `turntable.py:10-11`). The car-select screen shows Roadkill first (`portrait_sheet.py:35`).
- **Arena choice:** 0 Random, then the card codes LA, MOSC, PARIS, AMAZ, NY, ANT, HOLL, HONG; 9 Suicide Swamp,
  10 Cyburbia, 11 Roof Tops (`uibuild.c:274`, `ui_assets.py:403-405`). Expanding the codes into city names is ours.
  Roof Tops is `SROOF`, level 12 (`tools/routes/roof_tops.py:1`).
- **Vanilla Plus ratings** for the info screen (armor, special, speed), by car index: `VP_STATS`
  (`uibuild.c:1007-1008`, `carinfo_stats.py:29-41`).

### F. Event functions (PS1 addresses, `PORTRAIT_UNLOCKS.md:19-26`)

OpenTM2 counts feats by wrapping these functions:

| Event | PS1 address |
|---|---|
| damage | `800E5628` |
| weapon hit | `800DC65C` |
| destroyed | `8011BE10` |
| hit test (freezes) | `800D6FD8` |
| pickup | `8010AFC8` |
| pedestrian | `80124384` |
| splash | `8010B5C4` |
| lightning | `80107B00` |
| Eiffel Tower | `800D6710` |
| launch (rear fire, specials) | `801052BC`, `80105A7C` |

The return address tells which call site fired. Top speed and turbo are read every frame.

## Quality, maturity and risks

- **Mature and tested.** Every decoded image is checked against the Python decode, and the builder's output byte for
  byte. Float handling is deterministic. Errors go through `fail()` with readable messages.
- **Locked to one version.** Only `SCUS_943.06` (USA) and PC "v1.0.3" are supported. Many coordinates are hard-coded
  (`COVERED`, `FIT`, `QUILT`, `SLOTS_X`, `DASH_END = 436`, the `NEW` shape picks). The PS1 COWIN pieces were "picked
  by hand (the disc is one fixed version)" (`uibuild.c:1262-1265`). A PC release with other pack orders would break many
  index tables silently; only a missing image (`uibuild.c:122`) or one of the few size checks (the 640x480 screens,
  `:673`; the HD textures, `:2275-2278`) fails loudly.
- **Robustness gaps.**
  - Entry paths are 128-byte buffers and are truncated silently (`discfs.c:16-17, 39-40`).
  - The Windows folder walk uses ANSI `FindFirstFileA`, so non-ASCII folder names may fail.
  - Seeks use `long` offsets (fine for CD-sized images).
  - Joliet, Rock Ridge and multi-extent files are ignored (fine for these discs).
- **Licensing.**
  - The output is game art and is never shipped (`FIRST_RUN_SETUP.md:3, 30`).
  - `flexure.atlas` may be used only in OpenTM2 and its derivatives (`Flexure-NOTICE.txt:11-14`), so not by the TM2
    PC mod.
  - Averia is under the SIL OFL. The mode icons are CC BY 3.0 and need their credit (`assets/art/CREDITS.txt:1-12`).
  - The kill-feed and heart pictures are credited to a community artist "for OpenTM2", with no separate licence
    stated (`CREDITS.txt:14-21`). Ask before reusing them.
- **Docs out of date.** `PORTRAIT_UNLOCKS.md:27-28` still lists Santa as "not yet", although `uibuild.c` builds it.
  `FIRST_RUN_SETUP.md:48` keeps the superseded 1,411 count (corrected at `:76-78`).
- **Missing references.** The empty TM2-Decomp submodule holds docs these tools cite (`TEAM_COLORS.md`, `SANTA.md`:
  `team_masks.py:72`, `santa.py:7`).
- **Windows-only assumptions.** The Python tools assume `references/...` paths and Windows tools: PowerShell and
  `cygpath` in `hud_preview.sh:31`, `C:/ffmpeg` in `movie_portraits.py:40`.

## Relevance to the TM2 PC mod

- **Asset tooling: D1, D10, N6, N7-N10, N18** (tooling, code reuse).
  - `tools/disc/extract_images.py --pc FOLDER --all` (with `cdimage.py`, `tim.py` and `pcx.py`, which it imports) reads
    a PC install directly.
  - It writes every TPC/TIM/PCX image as a PNG, plus an HTML gallery with pack index, size, bpp, palette count, VRAM
    x,y and byte offset (`extract_images.py:180-205`).
  - This is the fastest way to find the fire, smoke, glow, tunnel-lamp and road textures in `LEVELDB/*.TPC` (N6-N10,
    D1) and the car textures (D10).
  - MIT-licensed: copy after review, and run with `python -I` on our own copy.
- **F9, D9, D10, N16** (knowledge, technique to port). The mod's converter already builds vehicles for the test slot
  (D9, D10), so these facts are an independent check on what it writes, not a first spec.
  - TPC: the layout, the RGB555 order, flag bit 4 and `0x0000` transparency.
  - DPC: the base `0x80019C40` (file offset = pointer - base) and the GLACIER node layouts, a second source of concrete
    PC DPC facts.
  - The mod's bigger model data block (`.tm2dpc`) work must keep this pointer base in mind.
  - `santa()` is a worked example of rebuilding a model image with rebased pointers.
  - Effort L-XL: the DPC header and the PC exe's relocation are not covered here.
- **N1, D2** (knowledge, technique).
  - Find the three 77x6-byte glyph tables in `TM2.EXE` by byte pattern; they give the metrics of the HUD and shell
    fonts.
  - Scale2x followed by a 2x copy gives a crisp 4x font sheet.
  - The SDF atlas design (`make_atlas.c`) makes a "letter edge" cheap: draw the band just outside the glyph's edge
    (value 128) in the outline colour.
  - Use Averia (OFL) or our own font. Do not use Flexure.
- **N14** (knowledge, technique).
  - The event-function addresses (damage, destroyed, pickup, launch) are the hook points for kills, deaths and damage
    metrics. Map them to the PC exe with the rosetta method.
  - `hud_preview.sh` shows deterministic replays: a fixed seed, a VBlank-indexed input tape and screenshots at a given
    VBlank. This is a pattern for our PowerShell test harness.
- **N17** (technique, knowledge). In the PC data a regular arena has two pictures (the three secret arenas have only the
  card, `uibuild.c:300`):
  - a 512x256 picture in `LEVELSEL.TPC` (2:1 brick frame, opening (15,8)-(496,248));
  - a 344x260 `SC-*.PCX` card with a 10-pixel border.

  `ui_assets.py --templates` writes the modder templates (`wide_template.png`, `card_template.png`, `PICTURES.txt`).
- **N18, N15** (tooling). `extract_images.py`, run without `--all` (`extract_images.py:103`), separates the shared
  gameplay images from each level's own sprites (pedestrians, statues, trees), which gives a per-level sprite inventory. The list of packs is in
  `hd_audit.c:93-105`.
- **N16** (knowledge, technique). The Car Info panel shows ARMOR, SPECIAL WEAPON and SPEED as 0-5 balls.
  `restat` can redraw a prototype car's info screen. `VP_STATS` holds Vanilla Plus's proposed ratings.
- **N12** (knowledge). Our installer and diagnostic kits must not assume that CD file names equal installed names
  (`_` vs `-`). `NETMAIN.PCX` names the fields of the PC network screen.
- **F5** (tooling, low confidence). `discfs`/`cdimage` read any PS1 ISO 9660 image. If TM1, Jet Moto or Warhawk use TIM
  packs (unknown), the same extractor applies.
- **Content fact.** Santa (pedestrian 516 #2) exists only in the PC version's Antarctica (`santa.py:1`). The PC mod
  already has him; note it for the PS1-vs-PC comparisons in N18.
- **Adopt or contribute.** OpenTM2 already relies on the PC version for its sharpest art. Our PC format findings, once
  we have them (the TPC header, flag bit 4, DPC relocation: open questions 1-3), would be a natural contribution.

## Open questions

1. What are the 16 header bytes of a PC `.TPC` (magic, version, count?), and is there really no key table?
2. What does TIM flag bit 4 mean in PC `.TPC` images (transparency, semi-transparency, a 2x texture, a filtering hint)?
3. Does the PC exe relocate DPC pointers from `0x80019C40` at load? Where, and is there a relocation table? Does a
   `.DPC` start with a "DXSP"-like header (the PS1 `.DMD` header: `uibuild.c:2047`)?
4. What and where is `CARCARDS` (PC only)? On the PC, which arena uses `HONGKONG.TPC` and which `HKONG.TPC`?
5. What are the `/TM2PC...` paths that `asset_check.py:65` filters out of the C listing?
6. Is our PC build the "v1.0.3" that OpenTM2 targets?
7. Are the 77x6-byte glyph tables present, unchanged, in `TM2.EXE`?
8. Does the PC exe use the TIM VRAM x/y fields (texture-page emulation)? This matters for texture patching and for D11.
9. May the kill-feed and heart pictures be reused under MIT? (Ask OpenTM2's author.)

## Task checklist for a future session

- [ ] 1. Review `tools/disc/{cdimage,tim,pcx,extract_images}.py`, then copy them into the mod's tools with their MIT
  notice. Run `python -I extract_images.py --pc <install> --all --out <scratch>`. Keep the output out of git.
- [ ] 2. Write a TPC dump script for every `LEVELDB`, `CARSDB` and `SHELLDB*` `.TPC`: the first 16 bytes, the entry
  count found by walking the sizes from 0x10, and a comparison with the TIMs that `tim_scan` finds. Record the header
  fields.
- [ ] 3. Tabulate the TIM flags of every image: bit 4 against bpp, size, transparent pixels and STP bits. Write down a
  hypothesis for bit 4.
- [ ] 4. Confirm the colour order of each file type on our files (TPC RGB, TIM BGR). Add it to GAME_KNOWLEDGE.
- [ ] 5. DPC: check that `u32 @ 0x03C1FC+0x0C` minus `0x80019C40` lands inside `GLACIER.DPC`; repeat on a `CARSDB`
  `.DPC`. Find the PC exe's DPC loader and relocation. Document the node formats for F9 and for the `.tm2dpc` block.
- [ ] 6. Extract the three glyph tables from `SCUS_943.06` (file offset = table - load address + 0x800). Search
  `TM2.EXE` for them; note the hits for N1 and D2.
- [ ] 7. Map the event functions from `PORTRAIT_UNLOCKS.md` to PC addresses (rosetta pilots) and propose N14 hook
  points.
- [ ] 8. Build a PS1-to-PC texture index map for each pack with an `hd_audit`-like script (same or 2x size, see-through
  plus colour error). This lets OpenTM2's per-texture fixes be ported to the PC.
- [ ] 9. N17: document the `LEVELSEL.TPC` and `SC-*.PCX` requirements; replace one card in a scratch copy and test.
- [ ] 10. N18: build a per-level sprite inventory with `extract_images`' shared-vs-own split.
- [ ] 11. N1: choose a font (Averia under OFL, or our own) and prototype an SDF letter edge.
- [ ] 12. Put open questions 1-9 to the owner, and ask OpenTM2's author about art licensing.
