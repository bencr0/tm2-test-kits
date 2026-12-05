# Mod system: characters, skins, arenas, tournaments, mod files and online sync (OpenTM2 v1.1.11 subsystem notes)

> Scope: the `mods/` folder system end to end: scan and checks, Options > Mods, characters and skins (new car slots
> built on a base car), endings, tournament packs, arena mods (level 13), online download and sync of a server's mods,
> modder tools. Files: `src/mods/mods.c/.h`, `src/mods/mod_arena.c/.h`, `src/mods/mod_files.c/.h`,
> `src/net/lobby_mods.c/.h`, `assets/mods/README.txt`, `assets/mods/{characters,skins,arenas}/_TEMPLATE/{GUIDE.txt,mod.ini}`,
> `docs/MODDING.md`, `docs/ARENA_LOADING.md`, `tools/mods/clone_arena.py` (all read fully). Read for context:
> `src/vplus/mod_cars.c` (fully), `src/mods/mod_wav.c`, `src/mods/mod_video.c`, `src/vplus/team_paint.h` (skimmed), and
> the cited lines of `src/ui/options.c`, `src/vplus/secret_routes.c`, `src/vplus/fixes.c`, `tools/routes/cyburbia.py`,
> `tools/asset_check/hd_audit.c`.

## Summary

OpenTM2 lets players add data-only mods in folders next to the exe: **skins** (a new body and textures for one of the
15 cars), **characters** (shown as "Vehicles": a new car-select entry built on a base car, with its own name, art,
model, stats, size, special-template numbers, AI habits, sounds and ending), **arenas** (a new level played as level 13)
and **tournament packs** (checked, never loaded). Each mod has a `mod.ini` with a 128-bit random `uid`; a mod's
identity is that uid plus an FNV-1a 64 fingerprint of its allowed files, which lets a server's mods download to joiners
and be verified byte for byte. The code is compact (about 1,950 lines in the slice plus 577 in `mod_cars.c`), defensive
(every key range-checked; every downloaded file checked by name, size, hash and content) and shipped: skins,
characters, arenas and online sync work in v1.1.11. Tournament packs, King of the Hill hills, a model converter and
written DMD/TMS format specs do not exist. **For D9/F6 the answer is yes, with a catch:** OpenTM2 adds up to 128 new car
slots, but every one is "a base car with overrides". The game's settings byte keeps the base's number (0..14), so the
base's special behaviour, sound bank and code paths run, while the port swaps the model/texture files and patches
stats-block fields. That took six decomp-side changes, so it is a design to copy, not code for the 1997 PC exe. For
N13/N16 the slice holds the PS1 car stats-block offsets with the 15 cars' value ranges, the AI personality fields, the
fire chance and the level formulas behind the game's built-in difficulty. For N17/N18 it lists exactly what a level is
made of and how to load a new one through the game's own Holland code path.

## Files

| File | Lines | Role |
|---|---:|---|
| `src/mods/mods.h` | 103 | `Mod`, `ModStats`, kinds, limits, public API (scan, switches, online set, WAV/video, Dark Tooth phase-2 look) |
| `src/mods/mods.c` | 740 | INI parser, manifest and per-kind checks, stat/AI/special key tables, cross-mod checks, switches, `--check-mod`, `--new-mod` |
| `src/mods/mod_arena.h` | 20 | `MOD_ARENA_LEVEL 13`, `MOD_ARENA_PLAYS_AS 7`, arena API |
| `src/mods/mod_arena.c` | 357 | `arena.ini` reader, the level-13 loader wraps (files, routes, sky, warps, fall heights, music, health spot, line-up TIM) |
| `src/mods/mod_files.h` | 39 | `ModFile`, `ModReceive`, size limits |
| `src/mods/mod_files.c` | 398 | allowed names per kind, content sniffing, FNV-1a fingerprint, staged receiver, `--test-mod-download` self-test |
| `src/net/lobby_mods.h` | 27 | `LobbyMod`, states, `LOBBY_MODS_MAX 96` |
| `src/net/lobby_mods.c` | 391 | server mod list, LM_LIST/ASK/FILES/PART/FAIL protocol, skin index across machines |
| `assets/mods/README.txt` | 70 | modder overview: layout, manifest, uid, checking, online |
| `assets/mods/characters/_TEMPLATE/GUIDE.txt`, `mod.ini` | 222, 52 | character files, every `[character]`/`[ai]` key with ranges, sounds, ending video |
| `assets/mods/skins/_TEMPLATE/GUIDE.txt`, `mod.ini` | 98, 13 | skin files, recolouring a TMS, team paint, limits |
| `assets/mods/arenas/_TEMPLATE/GUIDE.txt`, `mod.ini` | 150, 10 | arena files, object numbers, route rules, every `arena.ini` key |
| `docs/MODDING.md` | 372 | design document (2026-10-15) with build notes to 2026-10-30; open questions |
| `docs/ARENA_LOADING.md` | 120 | how a level loads, what a mod arena needs, what is impossible |
| `tools/mods/clone_arena.py` | 136 | makes an arena mod from the player's own disc's Holland (level 7 only) |

## How it works

### 1. Scan, checks and switches (`mods.c`)

- `mods_scan()` (`src/mods/mods.c:504-541`) globs `mods/{characters,skins,arenas,tournaments}/*`, skips names starting
  with `_` or `.` (`:515`), and per folder runs `check_manifest` + `check_kind`, then `mod_package` (fingerprint), then
  `check_across` (duplicate uids, `requires`, four passes so a mod needing a broken mod is broken), then sorts by kind
  and name. At most `MODS_MAX = 512` (`src/mods/mods.h:6`). A failed mod keeps its first problem in `why[120]`; the log
  says `mods: <dir>: <why>` (`mods.c:537`).
- INI parser (`mods.c:41-88`): `[section]`, `key = value`, `;` comments anywhere on a line (values cannot contain `;`),
  256 lines at most, keys case-insensitive.
- Manifest (`mods.c:288-312`): `id` lowercase letters, digits and `-`; `name` required; `uid` exactly 32 lowercase hex
  digits; `kind` must match the folder; `game_version` from 1 to `MODS_FORMAT` (1).
- Two folders with the same uid: same id and same fingerprint → "keep one"; same id, other files → both kept, the one
  in a `<id>~...` folder becomes `alt` (a server's version, used only online); different id → "a copied folder?"
  (`mods.c:451-476`).
- Switches live in `[mods]` of `OpenTM2.ini` (renamed from `tm2pc.ini` at v1.0.25, `src/main.c:768-774`):
  `random_characters` (default on), `random_skins` (default off), then `<uid> = on|off`; an unlisted mod is on
  (`mods.c:548-599`). `mod_on()` (`mods.c:621-632`) needs `ok`; while a server's set is active only mods whose uid and
  fingerprint are in it are on. `mods_generation()` changes on every switch so dependent tables rebuild.

### 2. Characters and skins become "mod cars" (`mod_cars.c`, with decomp support)

- Each skin or character without a problem gets car number `0x20 + m` (m in scan order; online, the server's list
  order), up to `MOD_CARS = 128` (`src/vplus/mod_cars.c:33,38-53`).
- **The game's settings byte keeps the base car (0..14)**; the mod number lives in port arrays
  (`portSettingsHumanCar`, int16 per human), and `settingsGetOpponentCar` (8013783C) answers the mod number for a
  computer car "while its byte is the base" (`mod_cars.c:289-299,393-394`).
- Decomp-side tables, rewritten whenever the generation changes (`mod_cars.c:211-258`):
  - `portModCars[m]`, 0x20 bytes: +0 on (off: `carIsSelectable` refuses it), +1 base, +4 name pointer (16 letters for the
    game's font), +0x0C CAR INFO picture (the base's from `carBioPictureFiles` 80164868), +0x10..+0x18 ending movie
    (the base's from the winner-movie table 801648C4, 12 bytes per car, or a `\MODS\ENDING<m>` marker for characters).
  - `portCarProfile[m]`, 0xA0 bytes (`mod_cars.c:148-183`): +0 valid, +1 patch count, +2 flags, +4 step height,
    +6 special recharge, +8 pickup capacity (24, "every car's"), +0x0A max specials, +0x0B..+0x0D radar RGB, +0x10
    target-panel name pointer, +0x40 up to 24 patches `{offset u8, width u8, value s16}` applied over the base's stats block.
  - `portSpecialProfile[m]`, 0x48 bytes (`mod_cars.c:187-208`): +0 template, +2 count, +3/+4 AI chance ahead/behind,
    +5 fire chance, +8 up to 16 `{field u8, -, value s16}`.
- Loading (`mod_cars_load`, `mod_cars.c:363-425`): before `sessionLoadArenaAndCars` (8012BAFC), each car (human or
  computer) on a mod gets `car.tms` then `car.dmd` read into high guest RAM `0x80E64000..0x81000000` (about 1.6 MB, at
  most 16 distinct mods a match), and its load group's `portCarSource` entry (tms ptr, size, dmd ptr, size) points
  there. Too big: "its files did not fit (the car's own instead)". If the special template's shot lives in its own
  car's file (Sweet Tooth, Mr. Grimm, Spectre, Roadkill, Axel, Shadow: mask `0x2B22` by type>>4), that file is loaded too.
- Car select: carousel children for numbers ≥ 0x20 start as the base's turning car; the shown mod car's
  `carselect.dmd/.tms` (else `car.*`) is loaded into one of 4 slots (`CARSEL_SLOT 0x203C0`, 128 KB DMD in the slot,
  bigger models "in place" at the top of the high-RAM area) (`mod_cars.c:427-563`). Select cycles a car's looks; characters
  come after the regular cars in Left/Right (character GUIDE `:4-6`).
- Sounds: `engine.wav` (≤4 s), `special.wav` (≤6 s), `scream.wav` (≤4 s) are encoded to SPU ADPCM (`mod_wav.c`) and
  played from a 512 KB per-character port bank (PSY-Z patch 22), so the game's 512 KB of SPU RAM is untouched
  (`docs/MODDING.md:38-48`).
- Endings: `ending.mpg` (MPEG-1 video, MP2 audio, ≤854×480, ≤2 min, ≤40 MB; `mod_video.c`), then a page (`ending.bmp`
  or the portrait, "<NAME> WINS", `ending.txt`); earned per profile in `[mod_endings]` by uid on a Medium or Hard
  tournament win; Options > Movies > Mods (`MODDING.md:55-61`; character GUIDE `:184-217`).

### 3. Arenas: one level number for every mod arena (`mod_arena.c`)

1. Menus list arenas that are on after the secret arenas; a choice is `ARENA_MOD_BASE (100) + k`, at most 48
   (`src/ui/options.c:1468`); `arena_level()` calls `mod_arena_choose(uid)` and returns 13 (`options.c:1531-1537`).
2. Wraps of `settingsLevelDmdFileName`/`TmsFileName` (8012A998/8012AA5C) rewrite the names to `DMD\MODARENA.DMD` and
   `TMS\MODARENA.TMS` (`mod_arena.c:233-242`; `fixes.c:4484-4485`); `vp_FileLoad` (wraps `fileioLoadFileIntoRam`
   8014DA30) serves them from `arena.dmd`/`arena.tms` at the game's address, the DMD at 0x80019C40
   (`src/vplus/fixes.c:1263-1273`; `mod_arena.c:221-231`).
3. `arenaSetup` (8011995C) has no case 13, so its default `arenaLoadHolland` (80119EFC) runs; the wrap
   `ma_ArenaLoadHolland` (`mod_arena.c:246-270`) sets `arenaShortChaseRange`, calls `viewSetBgColor(sky)`, writes the
   route count, fills `startNodeList` (always 15 entries, wrapping round the list), and loads `arena.pts`, `arena.grp`
   and `arena.rmp` into the game's tables with their counts.
4. `gameGetLevel` (80129AF8) answers 7 for level 13, so every per-level rule and AI formula takes Holland's and no
   level event starts (`mod_arena.c:280-285`).
5. `roundStartMusic` (80128DB4) is given 7 (level 13 had no music mode); the port then plays `music.{wav,mp3,flac,ogg}`,
   the Custom Music row, or a random arena track (`mod_arena.c:150-155,290-294`).
6. `worldFallLimitZ`/`worldFallDeathZ` (8011EC0C/8011ECC4) answer `fall_limit`/`fall_death` (`mod_arena.c:299-309`).
7. `worldWarpsSetup` (80115310) zeroes all three 40-byte warp records and writes `warp1..3`; `portArenaRules` (decomp
   request 114, 0x1C bytes) gets the hidden health spot and the AI teleporter exits (`mod_arena.c:315-357`).
8. `SCREEN\SHOWOPS13.TIM` (not on the disc; the game retried for 5 s) is built from `lineup.bmp` as a 16-bit 320×240 TIM
   for VRAM (640,0) (`mod_arena.c:193-218`).

### 4. Online sync (`mod_files.c`, `lobby_mods.c`)

- Hosting: the host's skins, characters and arenas that are on (at most 96) become the server's list
  (`src/net/lobby_mods.c:278-309`); the LAN/master listing carries a count and 48 characters of names
  (`src/net/lobby.h:183-184`).
- Protocol on the lobby's reliable channel (ids from `LOBBY_EXT_FIRST = 64`, messages ≤ `SES_APP_MAX = 16384`):
  LM_LIST (64) `count; {kind u8, uid[32], fingerprint u64, bytes u32, id, name}`; LM_ASK (65) 3 × u32 bitmask;
  LM_FILES (66) `mod, count; {name, size u32, hash u64}`; LM_PART (67) `mod, file, offset u32, len u16, ≤8192 bytes`;
  LM_FAIL (68) `mod`. Strings are length-prefixed. One 8 KB part per joiner per frame (`lobby_mods.c:19-20,185-260,324-334`).
- Joiner: `got_list` rescans and counts what is missing by uid and fingerprint; none missing → `mods_online_set`,
  READY; else ASK → pop-up (Download or Leave), capped by `[network] mod_download_limit` (default 50 MB,
  `src/settings.c:341,352`). States: NONE, WAITING, ASK, DOWNLOADING, READY, FAILED (`lobby_mods.h:8-9`).
- Receiver (`src/mods/mod_files.c:174-300`): checks the whole list first (kind, id, uid, 1..64 files, allowed names, no
  duplicates, per-file and 512 MB total limits, `mod.ini` present), writes into `mods/<kind>/<id>.part/` at strictly
  sequential offsets, then checks each file's hash and contents, recomputes the fingerprint and renames the folder
  into place, or beside an existing one as `<id>~<fingerprint low 32 bits, hex>`.
- Determinism: in a server only its mods are on and mod cars are numbered in its order, so the port tables (match
  state hashed by rollback) are equal on every machine (`mod_cars.c:41-48,145-147`). A player's skin travels as its
  index in the server's list; Dark Tooth's phase-2 look is `LOBBY_SKIN_DT2 = -2` (`lobby_mods.c:374-391`).

### 5. Tournament packs and tools

- Tournament packs: only `[tournament] levels` (1..16), each `[levelN] arena` and `drivers` are checked
  (`mods.c:407-418`); nothing loads them, and Options > Mods has pages only for Skins, Vehicles and Arenas
  (`options.c:5239-5258`). `MODDING.md:254-282` is the unbuilt design.
- CLI (`src/main.c:691-709`): `--check-mod <folder>`, `--new-mod <kind> <id>` (fresh uid from `rand_s` or
  `/dev/urandom`, `mods.c:690-740`), `--test-mod-download <mod> <game folder>` (install, then a changed byte, a path in
  a name, a program as a model and the limit must all be refused, `mod_files.c:322-398`), `--test-mod-sound`. Test
  variables: `TM2PC_TEST_MOD_ARENA=<id>`, `TM2PC_TEST_P1_SKIN=m`, `TM2PC_NET_AUTOMODS=1`, `TM2PC_MODS_DEBUG`.
- `tools/mods/clone_arena.py` reads the player's own PS1 disc image (ISO 9660 on 2352-byte Mode 2 Form 1 sectors) and
  writes Holland's files, `arena.ini`, a plain sky-coloured `card.bmp` and `lineup.bmp` from `SCREEN\SHOWOPS7.TIM`;
  only level 7 is in its table (`tools/mods/clone_arena.py:17-26,85-86`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Mod scan and checks | every folder checked at start; first problem kept and shown grayed | `mods.c:504-541` | shipped |
| `--check-mod`, `--new-mod` | modder CLI: all problems of one folder; new folder with a fresh uid | `mods.c:645-740` | shipped |
| Options > Mods | Skins / Vehicles / Arenas pages, on/off per uid, "Mod Cars/Skins in Random" | `options.c:5239-5292` | shipped |
| Skins | new body + textures on a stock car; stats, special, sounds, hit box stay the car's; Select cycles looks | skin GUIDE; `mod_cars.c:117-125` | shipped |
| Characters (new car slots) | car number 0x20+m on a base car: name, portraits, CAR INFO, plate, model, stats, size | `mods.c:350-394`; `mod_cars.c` | shipped |
| Stat overrides | 13 stats-block fields + step height, recharge, max specials, radar colour, range-checked | `mods.c:140-264` | shipped |
| Special templates | 10 drivers' specials + 8 pickup weapons, 13 numeric fields, AI fire chances | `mods.c:227-255` | shipped |
| AI personality | `[ai]` hunt/attack/flee chances and times, retaliate, pass, patience, fire chance | `mods.c:178-202` | shipped |
| Team paint | palette entries of `car.tms` image 0 that take the team colour | `mods.c:268-285` | shipped |
| Death scream | `scream = male/female` or `scream.wav` | `mods.c:360-362` | shipped |
| Character sounds | engine/special/scream WAV → SPU ADPCM, own voice bank | `mod_wav.c`; `MODDING.md:38-48` | shipped |
| Endings | MPEG-1 video + page, per-profile unlock by uid, Movies > Mods | `mod_video.c`; `MODDING.md:55-61` | shipped |
| Random drivers | CPU drivers may be characters (default on) or wear skins (default off); not in Tournament or online | `mods.c:562-577`; `options.c:17013-17018` | shipped |
| Arena mods | level 13 through Holland's loader: files, routes, sky, starts, warps, fall heights, health spot, music, line-up | `mod_arena.c` | shipped |
| King of the Hill hills for mod arenas | `hill1 = x, y, z` | arena GUIDE `:138-140` | plan-only |
| Tournament packs | arenas in order, roster, bosses, texts, endings | `mods.c:407-418`; `MODDING.md:254-282` | plan-only (checked only) |
| Online mod sync | server list, ask/download, staged and verified install, alt versions | `lobby_mods.c`; `mod_files.c` | shipped |
| Route/model checks | route reachability, DMD shared objects, VRAM places | `MODDING.md:306-320`; `ARENA_LOADING.md:94-98` | plan-only |
| Model converter / DMD spec | common 3D formats or TM1 files to DMD | `MODDING.md:355,359-360` | plan-only |

## Game knowledge harvested

**Car identities.**
- Car-select numbers 0..14: Hammerhead, Outlaw 2, Warthog, Mr. Grimm, Grasshopper, Thumper, Spectre, Roadkill, Twister,
  Axel, Mr. Slam, Shadow, Sweet Tooth, Minion, Dark Tooth (`mods.c:19-22`).
- Disc file codes: HH, OT, WH, MG, PV, TH, SP, RK, IR, AX, FL, HS, ST, MN, BB in the same order; models `DMD\<code>.DMD`,
  textures `TMS\<code>.TMS` (character GUIDE `:31-32,65-66`).
- Car-type codes used as special templates: Sweet Tooth 0x10, Outlaw 0x30, Warthog 0x40, Mr. Grimm 0x50, Thumper 0x70,
  Spectre 0x80, Roadkill 0x90, Axel 0xB0, Shadow 0xD0, Minion 0xE0 (`mods.c:228-230`). The other five specials
  (Hammerhead, Grasshopper, Twister, Mr. Slam, Dark Tooth) only work on their own car (character GUIDE `:104-105`);
  that they hold the five missing codes is my inference, not stated.
- Pickup weapon template ids: fire 0x101, homing 0x102, remote bomb 0x103, power 0x104, napalm 0x105, ricochet 0x106,
  Mega Napalm 0x10A, freeze 0x164 (`mods.c:230-232`).

**The PS1 car stats block** (field offsets and widths in bytes; ranges seen across the 15 cars; `mods.c:140-157`,
character GUIDE `:81-124`):

| Field | Off | W | Stock range | Field | Off | W | Stock range |
|---|---|---|---|---|---|---|---|
| top speed | 0x52 | 2 | 92 (Sweet Tooth, Mr. Slam)..141 (Twister) | track width (hit box) | 0x48 | 2 | 50 (Shadow)..173 (Dark Tooth) |
| acceleration | 0xAC | 4 | 4 (Mr. Slam)..11 (Mr. Grimm) | front axle | 0x4E | 2 | 41..216 |
| brakes | 0x5C | 2 | 1 (Hammerhead)..4 (Thumper) | rear axle (stored negative) | 0x50 | 2 | 33..269 |
| turning (speed below which it turns less) | 0x4C | 2 | 65..105 | ride height | 0x42 | 2 | 12..116 |
| steering (low-speed rate) | 0x6C | 2 | 3..8 | roof height | 0x46 | 2 | 32..106 |
| slide speed | 0x56 | 2 | 25 (Hammerhead)..150 (Minion) | rollover threshold | 0x3E | 2 | see below |
| armor = max HP (+20 for a human) | 0x3A | 2 | 65 (Mr. Grimm)..300 (Dark Tooth) | AI patience | 0x24 | 2 | 12..180 |
| mass (100 doubles a human's special damage) | 0x7A | 2 | 5 (Mr. Grimm)..60 (Minion), Dark Tooth 100 | | | | |

- Track width by car (0..14): 86, 52, 56, 53, 73, 52, 52, 52, 72, 116, 74, 50, 66, 108, 173; rollover threshold: the same
  except Mr. Grimm 159 and Sweet Tooth 44 (`mods.c:156-157`). Step height 40 (Mr. Grimm)..160 (Dark Tooth); special
  recharge 360 (Sweet Tooth)..1600 (Thumper) frames; max specials 3..5 (character GUIDE `:97,106-107`).
- AI personality fields (2 bytes each; `mods.c:178-189`): hunt chance at full health +0x7C (20 Outlaw..100
  Hammerhead, Mr. Slam, Minion), hunt when hurt +0x7E, attack +0x80 (0..80 Outlaw), attack when hurt +0x82 (hunt +
  attack ≤ 100, the rest is flee), hunt time +0x86 (300..3600 Hammerhead), attack time +0x88 (300..1800 Mr. Grimm),
  flee time +0x8A (300..600; most cars 600 ticks), retaliate +0x8E (7..100 % of its health one car may take), pass
  +0x90 (0..90). The mood is re-rolled when its time is up, blending from the full-health to the hurt chances.
- Fire chance: stock cars 35 in a Challenge Match; the game's first computer car always gets 100, whatever its car
  (`MODDING.md:52-53`).
- Special numbers (character GUIDE `:108-120`): shot life mostly 50 frames (spiral and boomerang 200); 150 is the
  speed cap for every shot; taser reach 80 and arc 40; Axel's shockwave radius 800 and height 200; Minion's freeze
  damage 7 and freeze time 300 ticks; burn time 100 frames; Shadow's blast 25 at the centre, radius 75; boomerang turns
  back after 300.

**Levels.**
- Level numbers (settings +0x18): 1 Los Angeles, 2 Moscow, 3 Paris, 4 Amazonia, 5 New York, 6 Antarctica, 7 Holland,
  8 Hong Kong, 9 no files, 10 Suicide Swamp, 11 Cyburbia, 12 Roof Tops (`src/ui/options.c:494-496`;
  `ARENA_LOADING.md:41-44`). Holland's file stem is `DEN` (`clone_arena.py:18,89-90`).
- Load chain: `sessionLoadArenaAndCars` 8012BAFC loads `TMS\<stem>.TMS`, the cars' TMS, then `DMD\<stem>.DMD` to
  0x80019C40 and walks its objects with `worldLoadObject`; `arenaSetup` 8011995C switches to `arenaLoad<Name>`, which
  sets sky and chase range and loads `TERRAIN\X.PTS/.GRP/.RMP`, with section and surface counts in code
  (`ARENA_LOADING.md:45-53`). Also `levelFileStem` 8012ABD0, `levelDisplayName` 8012ACB8 ("UNKNOWN LEVEL" for unknown
  numbers), `arenaLoadSwamp` 80119F4C, `arenaLoadRoofTops` 80119FDC (`src/overrides.json:139,141`).
- Loaded tables (`mod_arena.c:28-44`): `sessionSettings` 0x8016475C; `aiRouteNodes` 0x801B1DE8 (140 × 24 bytes);
  `aiRouteNodeCount` 0x80180AD8; `startNodeList` 0x801B2B28 (15 s16 nodes, 15 "used" bytes, count at +0x2D);
  `worldSectionGrpFile` 0x801A9848 (6036 bytes); `terrainSectionCount` 0x80180AD4; `worldSurfaces` 0x801B0418
  (225 × 28 bytes); `terrainSurfaceCount` 0x80180ACC; surface extra 0x80180AD0 (Hong Kong 2, others 0);
  `arenaShortChaseRange` 0x80181030; `worldWarps` 0x80187934 (3 × 40 bytes: +2 pair, +8 pad x,y,z s32, +0x14 target
  x,y,z s32); `viewSetBgColor` 0x8015659C; `startNodesClearUsed` 0x801019DC.
- Route point, 24 bytes: +0 x s32, +4 y s32, +8 z s16, +0x0A next[4] s16, +0x12 lane[4] s8, +0x16 count, +0x17 section
  (`tools/routes/cyburbia.py:15-16`). Lane byte = link speed: -2 a quarter, -1 a third, 0 half, 1 two thirds, 2 full.
- GRP tables, [35][35] each: next node s8 at +0x354, next section s8 at +0x81D (`src/vplus/secret_routes.c:26-28`),
  link table at +0xCE6 (`cyburbia.py:462`), speed table at +0x1281 (`docs/SECRET_ROUTES.md:66`); the rest of the 6036
  bytes is not described here.
- Limits: 140 route points, 35 sections, 225 surfaces, 15 start points (route points 0..14), 4 links per point,
  3 teleporters, 50 pickups (arena GUIDE `:36,88-95`). The level DMD and the cars share 0x80019C40-0x800CDC54 (737,300
  bytes); disc levels are 300-540 KB (`ARENA_LOADING.md:91`; arena GUIDE `:39-40`).
- How computer cars use routes: in the target's section they chase it; elsewhere they drive to `next[mine][theirs]`
  and on into `next_section`; at each point they take the link nearest where they are going (arena GUIDE `:97-99`).
  Route-making rules: points ≥ 700 from fall edges; jumps with a run-up point ~900 before the edge and a landing point
  ~850 past it; point 0 not in a closed-off spot, since Dark Tooth's warp can send cars there on any level (`:101-112`).
- DMD object numbers: pickups 401-430, breakables 500-520, teleporter pads 693-697, shared effects 650-691, icons 1260,
  radar arrows 1290-1293 (arena GUIDE `:36-37`; `ARENA_LOADING.md:94`). Target 510 is Holland's barn: destroying one
  switches off Holland's sections in any arena (arena GUIDE `:37-38`).
- VRAM: a level TMS must leave room for the cars, shadows and turbo flame and hold Roadkill's and Dark Tooth's key
  images; where Dark Tooth has no room, Minion replaces him as boss, as on Paris (`ARENA_LOADING.md:96-97`; arena GUIDE
  `:40-43`). Los Angeles has only 10 start points (arena GUIDE `:82`).
- Holland reference: 58 route points; starts 0, 2, 13, 15, 17, 19, 21, 25, 27, 30, 34, 43, 45, 46, 47; 7 sections;
  8 surfaces; sky (0x8F, 0x6F, 0x50); warp1 4800, 4600, 24 → 4072, 3960, 520; warp2 4752, -4960, 24 → 4112, -4160, 520;
  AI exits 46→9, 47→38; hidden health spot: a 64×64 square at (-1168, -6200), once a match (`clone_arena.py:17-26`;
  arena GUIDE `:61-66`).
- Level formulas (`ARENA_LOADING.md:81-89`): `weaponFireInterval = (80 - 4*level) >> diff` (decomp
  `round_reset.c:74`); AI strength `3*level` (`ai_route_nodes.c:45`); AI waits `(8 - level)*60`; AI rules keyed on
  levels 3, 5, 6 and 8. **Retail bug:** the two fire timers in `aiMovementUpdate` (800E8F38), `(8 - level)*60 + 180`
  and `+ 120`, reach 0 or less past level 8, so on Roof Tops a lined-up computer car fired every frame (about 20
  specials in a row); OpenTM2 treats levels above 8 as 7 inside that call (`mod_arena.c:272-285`;
  `secret_routes.c:118-131`, AI weapon cooldown at AI record +0x82E).

**Other.**
- PS1 file magics: DMD starts with `DXSP`, TMS with `TXSP` (`mod_files.c:69-70`). A car's body texture is image 0 of its
  TMS, 8-bit with a 256-entry CLUT, 128×128 (Minion 256×128); colour 0 is see-through (`team_paint.h:1-3,40-45`; skin
  GUIDE `:41-46`).
- A car's moving parts, special-weapon objects and damage looks are found by node number, so a new model must keep the
  base's node tree and numbers; the hit box comes from the size fields, not the mesh (character GUIDE `:56-62`). Dark
  Tooth's head is the transform node over root 249 in his car-select model (`mod_cars.c:489-496`).
- Name fields are fixed letter-sprite arrays: 16 letters for car names (a longer one overwrote the lives text, decomp
  request 105), 15 upper-case letters, digits and spaces on the target panel; the car-select font has no round brackets
  (`mod_cars.c:160-167,225-233`; character GUIDE `:50-51`).
- PS1 → PC file map: `TMS\<code>.TMS` ↔ `CARSDB\<code>.TPC` for all 15 car codes, and level packs ↔ `LEVELDB\<stem>.TPC`
  (BURB, DEN, DISH, FREEWAY, GLACIER, HKONG, ISLANDS, PARIS, ROOF, SROOF, SWAMP; GLACIER2, PARIS2, ROOF2 share the
  PC pack) (`tools/asset_check/hd_audit.c:93-103`); a `.TPC` is a TIM pack with RGB colours (`asset_check.c:5,41`).

## Quality, maturity and risks

- **Strong:** single-purpose files, every limit named, refusals with readable reasons, a self-test for the download
  path, deterministic online numbering, and an honest "not possible from a mod" list (`ARENA_LOADING.md:104-113`).
  Guest-memory writes go through the bounds-checked 16 MB guest RAM (`src/runtime/psx_cpu.h:62-80`), and the hybrid
  build is also recompiled MIPS (`docs/HYBRID.md:3-9`), so the claim that mod data cannot reach the PC
  (`mod_files.c:5-6`) is plausible. A crafted DMD can still crash or corrupt the game's own state.
- **Docs out of date:** the arena template `mod.ini` says "Not loaded yet" (`arenas/_TEMPLATE/mod.ini:1`); the skin
  guide says computer cars always use the original look (`skins/_TEMPLATE/GUIDE.txt:95`), but `random_skins` exists;
  the character guide's 128 KB car-select limit predates in-place loading; `ARENA_LOADING.md:34` still lists the
  health spot, AI exits and line-up picture as not done; `mod_files.c:11` says `<id>~<uid>` while the code uses the
  fingerprint (`:274`).
- **Gaps:** no route-reachability check, no DMD/TMS parsing (only magic and size), no shared-object or VRAM check; `bio.txt`,
  `radar.bmp` and `wide.bmp` are allowed or checked but nothing reads them (grep); `--new-mod tournament` fails because no
  tournament `_TEMPLATE` ships; a custom tournament saves a mod arena by list position, which moves when mods are toggled
  (`ARENA_LOADING.md:34-36`).
- **Limits that disagree:** a car DMD/TMS may be 16 MB locally (`mods.c:107`) but only 4 MB online (`mod_files.c:57-58`)
  and must fit the ~1.6 MB high-RAM area with the other mod cars of the match (`mod_cars.c:30-31,402-404`). MODDING.md
  says signed-byte car numbers leave room for about 96 mod cars (`:367-368`), while the code and the skin guide say 128
  (`mod_cars.c:33`; skin GUIDE `:98`). It is unclear whether numbers above 0x7F work everywhere.
- **Modder pitfall:** allowed names are matched case-sensitively in lower case (`mod_files.c:30-47`); on Windows
  `CAR.DMD` passes the local check but is left out of the online package, so joiners get "arrived but cannot be used".
- **Dependence:** every car and arena feature depends on decomp variant symbols (`portModCars`, `portCarProfile`,
  `portSpecialProfile`, `portCarSource`, `portArenaRules`...) found with `port_sym`; with the decomp submodule empty
  in this archive their layouts are only known from the writes in `mod_cars.c`/`mod_arena.c`.

## Relevance to the TM2 PC mod

- **D9/F6 (other games' cars; new slots or replacements).** Knowledge + technique to port, effort XL. OpenTM2's answer is
  a look layer: keep the game's car index at the base car, and add a mod-car id → {base, model file, texture file,
  stats patch list, name, pictures}. In the 1997 exe that means hooking (1) where `CARSDB\<code>.DPC/.TPC` names are
  built, (2) where a car's stats block is fetched, (3) car-select display, name and portrait. That avoids touching
  every per-car switch in the code; true new car types (own special behaviour) stay out of reach, as in OpenTM2. Reason
  to adopt OpenTM2: it already ships this on the PS1 code, with 128 slots and online sync.
- **D7/D8/D10 (imported Head-On Thumper).** Knowledge, high value: wheels, gun positions and special objects are found
  by node number, so an imported model must carry the base car's node numbering; the hit box must be set through the
  size fields (+0x48, +0x4E, +0x50, +0x42, +0x46, rollover +0x3E scaled by track width).
- **F9 (Blender vehicle templates).** Knowledge only: no DMD writer or spec exists in OpenTM2. It gives the export
  requirements: the base car's node tree and numbers, body texture as image 0 (8-bit CLUT, 128×128), colour 0
  transparent, team-paint palette ranges, size limits.
- **N16 (prototype vehicles).** Knowledge + technique: the validated parameter list (offsets, widths, safe ranges, stock
  extremes) is a ready spec for a PC "prototype car" editor, if the PC exe keeps the PS1 stats-block layout. Test that
  first: search the PC exe for a block where +0x48 = 53, +0x3E = 159 and +0x3A = 65 (Mr. Grimm). The `{offset, width,
  value}` patch list with clamped ranges is the safe design.
- **N13/F2 (difficulty 1-10).** Knowledge, high value: the game's own difficulty is made of level-scaled formulas (fire
  interval `(80 - 4*level) >> diff`, strength `3*level`, waits `(8 - level)*60`), per-car AI personality fields, and a
  fire chance (35 for stock cars, 100 for the first AI car). A 1-10 scale can drive a stand-in "level" for the formulas
  plus scaled personality and fire chance.
- **N4/N15 (AI fixes, stronger AI).** Knowledge: check whether the PC version has the fire-timer bug on levels above 8
  (AI firing every frame on Roof Tops); the route rules and the section/exit-point logic explain AI pathing per level.
- **N17/N18 (prototype levels, level study).** Knowledge + technique, effort XL: the exact level file set (DMD, TMS,
  GRP 6036 B, RMP 6300 B = 225 × 28, PTS ≤ 3360 B = 140 × 24), the record layouts above, the per-level values the game
  hard-codes, and the loader trick (an unused level number that falls into Holland's default case, file names
  rewritten). The PC version shares the level stems (`LEVELDB\DEN.TPC` ...). Prototype levels still need a DMD writer;
  the realistic start is editing Holland's own files, as `clone_arena.py` does.
- **N12/F1 (online).** Technique: uid + fingerprint identity, the server's order as the shared numbering, staged and
  verified downloads. Useful if the PC mod ever syncs custom cars or levels over DirectPlay; also a reminder that
  mismatched car data between PCs breaks a shared match.
- **N14 (bot driver).** Tooling idea: env-driven scripted matches (`TM2PC_TEST_MOD_ARENA`, `TM2PC_NET_AUTOMODS`) match the
  PC mod's PowerShell test style.
- **N5/N6.** Knowledge: per-car radar dot colour is a per-car value (characters override it); arena sky is one
  `viewSetBgColor(r, g, b)` call per level, an easy colour hook if the PC code mirrors it.
- **D5 (random driver names).** Knowledge: name buffers are fixed letter-sprite arrays (16 letters; overflow overwrote
  the lives text), so custom names must be length-checked.
- **F5 (TM1 content).** OpenTM2 plans TM1's Crimson Fury, Darkside and Yellow Jacket as characters and TM1 looks as skins
  (`MODDING.md:213-218`); a community Darkside character already exists. Reason to adopt/contribute rather than redo.

## Open questions

1. Does the 1997 PC exe keep the PS1 car stats-block layout (offsets above), so the 15 blocks can be found by value?
2. Are the PC `.DPC` models the same format family as PS1 DMD (`DXSP` magic), and what 4-byte magic do `.DPC`/`.TPC` start with?
3. Does the PC data hold `TERRAIN\*.PTS/.GRP/.RMP` equivalents, or are routes and sections inside `LEVELDB` files?
4. Does the PC version have the level > 8 fire-timer bug?
5. Do mod-car numbers above 0x7F work everywhere (128 vs "about 96")?
6. Does any game screen print "UNKNOWN LEVEL" for level 13, since `levelDisplayName` is not wrapped?
7. Which tool do community modders use to write DMD files (high-poly cars exist)?
8. Which of the missing car-type codes (0x20, 0x60, 0xA0, 0xC0, 0x00/0xF0) belongs to which of the five own-car specials?

## Task checklist for a future session

- [ ] With the PC exe: search its data for the 15 stats blocks using the track-width / rollover / armor signature
      (`mods.c:147,156-157`); record offsets and whether the layout matches.
- [ ] If it matches, write a PC "car profile" spec: the 13 stat keys, step height, recharge, max specials and the
      `[ai]` fields, with OpenTM2's safe ranges, as the N16/F2 parameter set.
- [ ] Hex-dump the first 64 bytes of a PC `CARSDB\*.DPC` and a `LEVELDB\*.TPC` (owner's copy, never committed) and
      compare with `DXSP`/`TXSP`; ask the asset slice for its TPC findings.
- [ ] Map the PC level loader: find the equivalents of `arenaSetup`'s default case, the level file-name builder and the
      route/GRP/RMP tables (use the PS1 addresses above as the map).
- [ ] Check the PC AI fire timers on Roof Tops (bot test: count AI fire events per minute against Holland).
- [ ] Design note for D9/F6: the "look layer" (mod-car id → base + files + stat patches + name) and the three PC hook
      points; estimate against replacing stock cars.
- [ ] For D7/D8: list the node numbers of wheels, guns and special objects in a stock PC car model before importing
      Head-On Thumper.
- [ ] Prototype level: start from Holland's PC files; change only route points and starts first, then geometry once a
      DMD/DPC writer exists.
- [ ] Ask upstream (OpenTM2 issues) whether the DMD/TMS specs or a converter are coming, and whether contributions on
      TM1 characters are wanted.
- [ ] Fix-list for upstream docs (stale lines above), if the owner wants to contribute.
