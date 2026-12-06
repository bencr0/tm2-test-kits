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

OpenTM2 lets players add data-only mods in folders next to the exe: **skins** (a new body and textures for a stock
car), **characters** (shown as "Vehicles": a new car-select entry on a base car with its own name, art, model, stats,
size, special numbers, AI habits, sounds and ending), **arenas** (a new level played as level 13) and **tournament
packs** (checked, never loaded). A mod's identity is its 128-bit random `uid` plus an FNV-1a 64 fingerprint of its
allowed files, which lets a server's mods download to joiners and be verified byte for byte. The code is compact
(2,075 lines plus 577 in `mod_cars.c`), defensive and shipped: skins, characters, arenas and online sync work in
v1.1.11; tournament packs, King of the Hill hills, a model converter and DMD/TMS format specs do not exist. **For D9/F6
the answer is yes, with a catch:** up to 128 mod cars (one 128-entry table that skins and characters share,
`src/vplus/mod_cars.c:33`), but each is "a base car with overrides": the game's
settings byte keeps the base's number (0..14), so the base's special behaviour, sounds and code paths run, while the
port swaps model/texture files and patches stats-block fields. It needed decomp-side support (requests 42, 70, 71,
73, 87 and 130, plus `portCarSource` and request 35's `portCarSpecialLoad`), so it is a design to copy, not code for
the 1997 PC exe. For N13/N16 the slice holds the PS1 car stats-block offsets with the 15 cars'
ranges, the AI personality fields, the fire chance and the level formulas behind the built-in difficulty. For N17/N18
it lists what a level is made of and how to load a new one through the game's own Holland code path.

## Files

| File | Lines | Role |
|---|---:|---|
| `src/mods/mods.h` | 103 | `Mod`, `ModStats`, kinds, limits, public API |
| `src/mods/mods.c` | 740 | INI parser, manifest and per-kind checks, stat/AI/special key tables, switches, `--check-mod`, `--new-mod` |
| `src/mods/mod_arena.h` | 20 | `MOD_ARENA_LEVEL 13`, `MOD_ARENA_PLAYS_AS 7`, arena API |
| `src/mods/mod_arena.c` | 357 | `arena.ini` reader and the level-13 loader wraps |
| `src/mods/mod_files.h` | 39 | `ModFile`, `ModReceive`, size limits |
| `src/mods/mod_files.c` | 398 | allowed names per kind, content sniffing, FNV-1a fingerprint, staged receiver, `--test-mod-download` self-test |
| `src/net/lobby_mods.h` | 27 | `LobbyMod`, states, `LOBBY_MODS_MAX 96` |
| `src/net/lobby_mods.c` | 391 | server mod list, LM_LIST/ASK/FILES/PART/FAIL protocol, skin index across machines |
| `assets/mods/README.txt` | 70 | modder overview: layout, manifest, uid, checking, online |
| `assets/mods/characters/_TEMPLATE/GUIDE.txt`, `mod.ini` | 222, 52 | character files, every `[character]`/`[ai]` key with ranges, sounds, ending video |
| `assets/mods/skins/_TEMPLATE/GUIDE.txt`, `mod.ini` | 98, 13 | skin files, recolouring a TMS, team paint, limits |
| `assets/mods/arenas/_TEMPLATE/GUIDE.txt`, `mod.ini` | 150, 10 | arena files, object numbers, route rules, every `arena.ini` key |
| `docs/MODDING.md` | 372 | design document (2026-10-15) with build notes to 2026-11-30; open questions |
| `docs/ARENA_LOADING.md` | 120 | how a level loads, what a mod arena needs, what is impossible |
| `tools/mods/clone_arena.py` | 136 | makes an arena mod from the player's own disc's Holland (level 7 only) |

## How it works

### 1. Scan, checks and switches (`mods.c`)

- `mods_scan()` (`src/mods/mods.c:504-541`) globs `mods/{characters,skins,arenas,tournaments}/*`, skips names starting
  with `_` or `.` (`:515`), and per folder runs `check_manifest` + `check_kind`, then `mod_package` (fingerprint), then
  `check_across` (duplicate uids, `requires`, four passes so a mod needing a broken mod is broken), then sorts by kind
  and name. At most `MODS_MAX = 512` (`src/mods/mods.h:6`). A failed mod keeps its first problem in `why[120]`; the log
  says `mods: <dir>: <why>` (`mods.c:537`).
- INI parser (`mods.c:41-88`): `;` starts a comment anywhere (values cannot hold `;`), 256 lines, keys case-insensitive.
- Manifest (`mods.c:288-312`): `id` lowercase letters, digits and `-`; `name` required; `uid` exactly 32 lowercase hex
  digits; `kind` must match the folder; `game_version` from 1 to `MODS_FORMAT` (1).
- Same uid twice: same id and files → "keep one"; same id, other files → both kept, the `<id>~...` folder becomes `alt`
  (a server's version, online only); other id → "a copied folder?" (`mods.c:451-476`).
- **Key reference** (beyond the stats and `[ai]` keys under "Game knowledge"). `[mod]`: `id`, `uid`, `name`, `kind`,
  `version`, `author`, `game_version`, `requires` (comma-separated ids). `[character]`: `base` (car name), `special`
  (`own` or a template name), `special_recharge` 300..2400, `special_max` 1..6, `special_damage`/`_freeze_damage`/
  `_blast_damage` 0..8191, `special_life` 1..8191, `_speed` 1..150, `_turn` 1..4095, `_range`/`_height`/`_turn_back`
  1..4000, `_duration` 40..400, `_freeze_time` 1..6000, `_burn_time` 1..2000, `_blast_radius` 1..400,
  `ai_special_ahead`/`_behind` 1..100, `step_height` 40..160, `radar_color = r, g, b`, `team_paint = 16-47, 80`,
  `scream = male|female`; `[ai] fire_chance` 1..100 (`mods.c:201,210-285,356-362`). `[skin]`: `car`, `team_paint`, `scream`.
  `arena.ini [arena]`: `name`, `sky`, `points`, `starts`, `sections`, `surfaces`, `surfaces_extra`, `short_chase`,
  `warp1..3 = x, y, z, x, y, z, pair`, `warpN_exit = node, node`, `fall_limit`, `fall_death`, `health_spot = x, y`
  (`mod_arena.c:79-128`). `[tournament]` (design, `MODDING.md:270-281`): `name`, `drivers`, `levels`,
  `[levelN] arena/enemies/boss/text`, `[endings]`; only `levels`, `drivers` and `arena` are checked.
  `OpenTM2.ini [network] mod_download_limit` (MB or `none`, `src/settings.c:352`).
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
- Loading (`mod_cars.c:363-425`): before `sessionLoadArenaAndCars` (8012BAFC), each car on a mod gets `car.tms` and
  `car.dmd` read into high guest RAM `0x80E64000..0x81000000` (~1.6 MB, at most 16 mods a match), and its load group's
  `portCarSource` entry (tms ptr, size, dmd ptr, size) points there; too big falls back to the base car. If the
  special template's shot lives in its own car's file (Sweet Tooth, Mr. Grimm, Spectre, Roadkill, Axel, Shadow: mask
  `0x2B22` by type>>4), that file is loaded too.
- Car select loads the shown mod car's `carselect.dmd/.tms` (else `car.*`) into one of 4 slots (128 KB DMD in the slot,
  bigger models "in place" in high RAM) (`mod_cars.c:427-563`). Sounds (`engine.wav` ≤4 s, `special.wav` ≤6 s,
  `scream.wav` ≤4 s) become SPU ADPCM in a 512 KB per-character port bank, leaving the game's SPU RAM untouched
  (`MODDING.md:38-48,170`). Endings: `ending.mpg` (MPEG-1/MP2, ≤854×480, ≤2 min, ≤40 MB) then a page (`ending.bmp`, "<NAME>
  WINS", `ending.txt`), earned per profile by uid on a Medium/Hard tournament win (character GUIDE `:184-217`).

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
5. `roundStartMusic` (80128DB4) also gets 7 (level 13 had no music); the port then plays `music.*` or another track.
   `worldFallLimitZ`/`worldFallDeathZ` (8011EC0C/8011ECC4) answer `fall_limit`/`fall_death` (`mod_arena.c:290-309`).
6. `worldWarpsSetup` (80115310) clears the pad, target and pair fields of all three 40-byte warp records and writes
   `warp1..3`; `portArenaRules` (decomp request 114, 0x1C bytes) gets the hidden health spot and the AI teleporter
   exits (`mod_arena.c:315-357`).
7. `SCREEN\SHOWOPS13.TIM` (not on the disc; the game retried for 5 s) is built from `lineup.bmp` as a 16-bit 320×240 TIM
   for VRAM (640,0) (`mod_arena.c:193-218`).

### 4. Online sync (`mod_files.c`, `lobby_mods.c`)

- Hosting: the host's skins, characters and arenas that are on (at most 96) become the server's list
  (`src/net/lobby_mods.c:278-309`); the LAN/master listing carries a count and 48 characters of names
  (`src/net/lobby.h:183-184`).
- Protocol on the lobby's reliable channel (ids from `LOBBY_EXT_FIRST = 64`, messages ≤ `SES_APP_MAX = 16384`):
  LM_LIST (64) `count; {kind u8, uid[32], fingerprint u64, bytes u32, id, name}`; LM_ASK (65) 3 × u32 bitmask;
  LM_FILES (66) `mod, count; {name, size u32, hash u64}`; LM_PART (67) `mod, file, offset u32, len u16, ≤8192 bytes`;
  LM_FAIL (68) `mod`. Strings are length-prefixed. One 8 KB part per joiner per frame (`lobby_mods.c:19-20,185-260,324-334`).
- Joiner: missing mods (by uid and fingerprint) → pop-up (Download or Leave), capped by `mod_download_limit`
  (default 50 MB, `src/settings.c:341`). The receiver (`src/mods/mod_files.c:174-300`) checks the whole list first
  (ids, 1..64 files, allowed names, per-file and 512 MB total limits, `mod.ini` present), writes `mods/<kind>/<id>.part/`
  at strictly sequential offsets, checks every hash, the contents and the fingerprint, then renames it into place (or
  beside an existing folder as `<id>~<fingerprint low 32 bits, hex>`).
- Determinism: in a server only its mods are on and mod cars are numbered in its order, so the port tables (match
  state hashed by rollback) are equal on every machine (`mod_cars.c:41-48,145-147`). A player's skin travels as its
  index in the server's list; Dark Tooth's phase-2 look is `LOBBY_SKIN_DT2 = -2` (`lobby_mods.c:374-391`).

### 5. Tournament packs and tools

- Tournament packs: only `[tournament] levels` (1..16), each `[levelN] arena` and `drivers` are checked
  (`mods.c:407-418`); nothing loads them, and Options > Mods has pages only for Skins, Vehicles and Arenas
  (`options.c:5239-5258`). `MODDING.md:262-282` is the unbuilt design.
- CLI (`src/main.c:691-709`): `--check-mod`, `--new-mod` (uid from `rand_s` or `/dev/urandom`), `--test-mod-download`
  (install, then a changed byte, a path in a name, a program as a model and the limit must be refused,
  `mod_files.c:322-398`), `--test-mod-sound`; test variables `TM2PC_TEST_MOD_ARENA=<id>`, `TM2PC_TEST_P1_SKIN=m`,
  `TM2PC_NET_AUTOMODS=1`, `TM2PC_MODS_DEBUG`.
- `tools/mods/clone_arena.py` reads the player's own PS1 disc image (ISO 9660 on 2352-byte Mode 2 Form 1 sectors) and
  writes Holland's files, `arena.ini`, a plain sky-coloured `card.bmp` and `lineup.bmp` from `SCREEN\SHOWOPS7.TIM`;
  only level 7 is in its table (`tools/mods/clone_arena.py:17-26,85-86`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Mod scan and checks | every folder checked at start; first problem kept and shown grayed | `mods.c:504-541` | shipped |
| `--check-mod`, `--new-mod` | modder CLI: one folder's problems; a new folder with a fresh uid | `mods.c:645-740` | shipped |
| Options > Mods | Skins / Vehicles / Arenas pages, on/off per uid, "Mod Cars/Skins in Random" | `options.c:5239-5292` | shipped |
| Skins | new body + textures on a stock car; everything else stays the car's; Select cycles looks | skin GUIDE; `mod_cars.c:117-125` | shipped |
| Characters (new car slots) | car number 0x20+m on a base car: name, portraits, CAR INFO, plate, model, stats, size | `mods.c:350-394`; `mod_cars.c` | shipped |
| Character numbers | stats-block fields, special template + 13 fields, `[ai]` personality and fire chance, radar colour, team paint | `mods.c:140-285` | shipped |
| Character sounds, endings | WAV → SPU ADPCM in an own bank; MPEG-1 video + page, unlocked per profile by uid | `mod_wav.c`; `mod_video.c` | shipped |
| Random drivers | CPU drivers may be characters (default on) or wear skins (default off); not in Tournament or online | `mods.c:562-577`; `options.c:17013-17018` | shipped |
| Arena mods | level 13 through Holland's loader, `arena.ini` for the per-level values | `mod_arena.c` | shipped |
| King of the Hill hills for mod arenas | `hill1 = x, y, z` | arena GUIDE `:138-140` | plan-only |
| Tournament packs | arenas in order, roster, bosses, texts, endings | `mods.c:407-418`; `MODDING.md:262-282` | plan-only (checked only) |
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
  (Hammerhead, Grasshopper, Twister, Mr. Slam, Dark Tooth) only work on their own car (character GUIDE `:104-105`).
- Pickup weapon template ids: fire 0x101, homing 0x102, remote bomb 0x103, power 0x104, napalm 0x105, ricochet 0x106,
  Mega Napalm 0x10A, freeze 0x164 (`mods.c:230-232`).

**The PS1 car stats block**: `[character]` key, field offset, width in bytes, stock range across the 15 cars
and the range a mod may set (`mods.c:140-157`; character GUIDE `:81-124`):

| Key | Off | W | Stock range; mod range | Key | Off | W | Stock range; mod range |
|---|---|---|---|---|---|---|---|
| `top_speed` | 0x52 | 2 | 92 (Sweet Tooth, Mr. Slam)..141 (Twister); mod 80..150 | `track_width` (hit box) | 0x48 | 2 | 50 (Shadow)..173 (Dark Tooth); mod 40..180 |
| `acceleration` | 0xAC | 4 | 4 (Mr. Slam)..11 (Mr. Grimm); mod 3..12 | `front_axle` | 0x4E | 2 | 41..216; mod 30..230 |
| `brakes` | 0x5C | 2 | 1 (Hammerhead)..4 (Thumper); mod 1..5 | `rear_axle` (stored negative) | 0x50 | 2 | 33..269; mod 30..280 |
| `turning` (speed below which it turns less) | 0x4C | 2 | 65..105; mod 60..110 | `ride_height` | 0x42 | 2 | 12..116; mod 8..120 |
| `steering` (low-speed rate) | 0x6C | 2 | 3..8; mod 2..9 | `roof_height` | 0x46 | 2 | 32..106; mod 24..110 |
| `slide_speed` | 0x56 | 2 | 25 (Hammerhead)..150 (Minion); mod 20..150 | rollover (derived) | 0x3E | 2 | see below |
| `armor` = max HP (+20 for a human) | 0x3A | 2 | 65 (Mr. Grimm)..300 (Dark Tooth); mod 50..300 | `[ai] patience` | 0x24 | 2 | 12..180; mod 10..200 |
| `mass` (100 doubles a human's special damage) | 0x7A | 2 | 5 (Mr. Grimm)..60 (Minion), Dark Tooth 100; mod 5..90 | | | | |

- Track width by car (0..14): 86, 52, 56, 53, 73, 52, 52, 52, 72, 116, 74, 50, 66, 108, 173; rollover threshold: the same
  except Mr. Grimm 159 and Sweet Tooth 44 (`mods.c:156-157`). Step height 40 (Mr. Grimm)..160 (Dark Tooth); special
  recharge 360 (Sweet Tooth)..1600 (Thumper) frames; max specials 3..5 (character GUIDE `:97,106-107`).
- AI personality fields, `[ai]` keys (2 bytes each; `mods.c:178-189`): `hunt` +0x7C (at full health; 20 Outlaw..100
  Hammerhead, Mr. Slam, Minion), `hunt_hurt` +0x7E, `attack` +0x80 (0..80 Outlaw), `attack_hurt` +0x82 (hunt + attack
  ≤ 100, the rest is flee), `hunt_time` +0x86 (300..3600 Hammerhead; most cars 600 ticks, character GUIDE `:155`),
  `attack_time` +0x88 (300..1800 Mr. Grimm), `flee_time` +0x8A (300..600), `retaliate` +0x8E (7..100 % of its health
  one car may take), `pass` +0x90 (0..90); mod limits 0..100 for chances, 150..3600 for times. The mood is re-rolled
  when its time is up, blending from the full-health to the hurt chances.
- Fire chance: stock cars 35 in a Challenge Match; the game's first computer car always gets 100, whatever its car
  (`MODDING.md:52-53`).
- Special numbers (character GUIDE `:108-120`): shot life 50 frames (spiral, boomerang 200); shot speed cap 150; taser
  reach 80, arc 40; Axel's shockwave radius 800, height 200; freeze damage 7, 300 ticks; burn 100 frames; Shadow's
  blast 25, radius 75; boomerang turns back at 300.

**Levels.**
- Level numbers (settings +0x18): 1 Los Angeles, 2 Moscow, 3 Paris, 4 Amazonia, 5 New York, 6 Antarctica, 7 Holland,
  8 Hong Kong, 9 no files, 10 Suicide Swamp, 11 Cyburbia, 12 Roof Tops (`src/ui/options.c:494-496`;
  `ARENA_LOADING.md:41-44`). Holland's file stem is `DEN` (`clone_arena.py:18,89-90`).
- Load order: level TMS, the cars' TMS, then the level DMD (to 0x80019C40, objects walked by `worldLoadObject`); each
  `arenaLoad<Name>` keeps its section and surface counts in code, not in the files (`ARENA_LOADING.md:45-53`). More
  addresses: `levelFileStem` 8012ABD0, `levelDisplayName` 8012ACB8 ("UNKNOWN LEVEL" for unknown numbers),
  `arenaLoadSwamp` 80119F4C, `arenaLoadRoofTops` 80119FDC (`ARENA_LOADING.md:59`; `src/overrides.json:139,141`).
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
- Limits: 140 route points, 35 sections, 225 surfaces, 15 start points (any route points, as Holland's list below
  shows; `mods.c:343`), 4 links per point, 3 teleporters, 50 pickups (arena GUIDE `:36-37,44,88-95`). The level DMD
  and the cars share 0x80019C40-0x800CDC54 (737,300 bytes); disc levels are 300-540 KB (`ARENA_LOADING.md:91`; arena
  GUIDE `:39-40`).
- Computer cars chase the target inside its section; elsewhere they drive to `next[mine][theirs]`, then into
  `next_section`, taking at each point the link nearest their goal (arena GUIDE `:97-99`). Rules: points ≥ 700 from
  fall edges; jumps with a run-up point ~900 before and a landing point ~850 past the edge; point 0 open, since Dark
  Tooth's warp can send cars there on any level (`:101-112`).
- DMD object numbers: pickups 401-430, breakables 500-520, teleporter pads 693-697, shared effects 650-691, icons 1260,
  radar arrows 1290-1293 (arena GUIDE `:36-37`; `ARENA_LOADING.md:94`). Target 510 is Holland's barn: destroying one
  switches off Holland's sections in any arena (arena GUIDE `:37-38`).
- VRAM: a level TMS must leave room for the cars, shadows and turbo flame; where Dark Tooth has no room, Minion
  replaces him as boss, as on Paris (arena GUIDE `:40-43`). Los Angeles has only 10 start points (`:82`).
- Holland reference: 58 route points; starts 0, 2, 13, 15, 17, 19, 21, 25, 27, 30, 34, 43, 45, 46, 47; 7 sections;
  8 surfaces; sky (0x8F, 0x6F, 0x50); warp1 4800, 4600, 24 → 4072, 3960, 520; warp2 4752, -4960, 24 → 4112, -4160, 520;
  AI exits 46→9, 47→38; hidden health spot: a 64×64 square at (-1168, -6200), once a match (`clone_arena.py:17-26`;
  arena GUIDE `:61-66`).
- Level formulas (`ARENA_LOADING.md:81-89`): `weaponFireInterval = (80 - 4*level) >> diff` (decomp
  `D/round_reset.c:74`); AI strength `3*level` (`D/ai_route_nodes.c:45`); AI waits `(8 - level)*60`; AI rules keyed on
  levels 3, 5, 6 and 8. **Retail bug:** the two fire timers in `aiMovementUpdate` (800E8F38), `(8 - level)*60 + 180`
  and `+ 120`, shrink past level 8 and reach 0 or less on levels 10-12 (both on 11 and 12), so on Roof Tops a
  lined-up computer car fired every frame (about 20 specials in a row); OpenTM2 treats levels above 8 as 7 inside
  that call (`mod_arena.c:272-285`;
  `secret_routes.c:118-131`, AI weapon cooldown at AI record +0x82E).

**Other.**
- PS1 file magics: DMD starts with `DXSP`, TMS with `TXSP` (`mod_files.c:69-70`). A car's body texture is image 0 of its
  TMS, 8-bit with a 256-entry CLUT, 128×128 (Minion 256×128); colour 0 is see-through (`team_paint.h:1-3,40-45`; skin
  GUIDE `:41-46`).
- A car's moving parts, special-weapon objects and damage looks are found by node number, so a new model must keep the
  base's node tree and numbers; the hit box comes from the size fields, not the mesh (character GUIDE `:56-62`). Dark
  Tooth's head is the transform node over root 249 in his car-select model (`mod_cars.c:489-496`).
- Name fields are fixed letter-sprite arrays: 16 letters for car names (longer overwrote the lives text), 15 on the
  target panel (A-Z, 0-9, space) (`mod_cars.c:160-167,225-233`).
- PS1 → PC file map: `TMS\<code>.TMS` ↔ `CARSDB\<code>.TPC` for all 15 car codes, and level packs ↔ `LEVELDB\<stem>.TPC`
  (BURB, DEN, DISH, FREEWAY, GLACIER, HKONG, ISLANDS, PARIS, ROOF, SROOF, SWAMP; GLACIER2, PARIS2, ROOF2 share the
  PC pack) (`tools/asset_check/hd_audit.c:93-103`); a `.TPC` is a TIM pack with RGB colours (`asset_check.c:5,41`).

## Quality, maturity and risks

- **Strong:** every limit named, readable refusals, a download self-test, deterministic online numbering, an honest
  "not possible from a mod" list (`ARENA_LOADING.md:104-113`). Guest memory is a bounds-checked 16 MB array
  (`src/runtime/psx_cpu.h:62-80`) in both builds (the hybrid is recompiled MIPS too, `docs/HYBRID.md:3-9`), so the
  claim that mod data cannot reach the PC (`mod_files.c:5-6`) is plausible; a crafted DMD can still crash the game.
- **Stale docs:** arena template `assets/mods/arenas/_TEMPLATE/mod.ini:1` "Not loaded yet"; skin GUIDE `:95` "computer cars always use the original
  look" (`random_skins` exists); the character guide's 128 KB car-select limit (in-place loading lifts it);
  `ARENA_LOADING.md:34` lists health spot, AI exits and line-up picture as not done; `mod_files.c:11` says
  `<id>~<uid>`, the code uses the fingerprint (`:274`).
- **Gaps:** no route-reachability, DMD/TMS parsing (only magic and size), shared-object or VRAM checks; nothing uses
  `bio.txt`, `radar.bmp` or `wide.bmp` beyond `wide.bmp`'s size check (`mods.c:403`; grep); `--new-mod tournament`
  fails (no tournament `_TEMPLATE`); a custom tournament saves a mod arena by list position, which moves when mods are
  toggled (`ARENA_LOADING.md:34-36`).
- **Limits that disagree:** a car DMD/TMS may be 16 MB locally (`mods.c:107`), 4 MB online (`mod_files.c:57-58`), and
  must fit ~1.6 MB of high RAM with the match's other mod cars (`mod_cars.c:402-404`). `MODDING.md:367-368` says signed
  bytes leave room for about 96 mod cars; the code says 128 (`mod_cars.c:33`).
- **Modder pitfall:** allowed names are matched case-sensitively in lower case (`mod_files.c:30-47`); on Windows
  `CAR.DMD` passes the local check but is left out of the online package, so joiners get "arrived but cannot be used".
- **Dependence:** car and arena features need decomp variant symbols (`portModCars`, `portCarProfile`,
  `portArenaRules`...); with the decomp submodule empty, their layouts are known only from the port's writes.

## Relevance to the TM2 PC mod

- **D9/F6 (other games' cars; new slots or replacements).** Knowledge + technique to port, effort XL. OpenTM2's
  answer is a look layer: keep the game's car index at the base car and add a mod-car id → {base, model file, texture
  file, stats patch list, name, pictures}. In the 1997 exe that means hooking (1) where the car file names
  (`CARSDB\<code>.TPC` and the model's `.DPC`) are built, (2) where a car's stats block is fetched, (3) car-select
  display, name and portrait. That avoids touching every per-car switch; true new car types (own special behaviour)
  stay out of reach, as in OpenTM2. Reason to adopt OpenTM2: it already ships this on the PS1 code, with a 128-entry mod-car
  table shared by skins and characters, and online sync.
- **D7/D8/D10 (imported Head-On Thumper; Rogue Trip cars).** Knowledge, high value: wheels, gun positions and special
  objects are found by node number, so an imported model must carry the base car's node numbering; the hit box must be
  set through the size fields (+0x48, +0x4E, +0x50, +0x42, +0x46, rollover +0x3E scaled by track width).
- **F9 (Blender vehicle templates).** Knowledge only: no DMD writer or spec exists in OpenTM2. It gives the export
  requirements: the base car's node tree and numbers, body texture as image 0 (8-bit CLUT, 128×128), colour 0
  transparent, team-paint palette ranges, size limits.
- **N16 (prototype vehicles).** Knowledge + technique: the parameter list with offsets and safe ranges is a ready spec
  for a PC prototype-car editor if the PC exe keeps the PS1 stats-block layout. The roadmap already has the PC stats as
  fixed numbers in the exe's per-car-type stats switch, so test there: does Mr. Grimm's case write 53 at +0x48, 159 at
  +0x3E and 65 at +0x3A? Copy the clamped `{offset, width, value}` patch-list design.
- **N13/F2 (difficulty 1-10).** Knowledge, high value: the built-in difficulty is level-scaled formulas (fire interval
  `(80 - 4*level) >> diff`, strength `3*level`, waits `(8 - level)*60`), per-car AI personality fields and a fire
  chance (35 stock, 100 for the first AI car). A 1-10 scale can set a stand-in "level" plus scaled personality and fire chance.
- **N15 (per-level AI notes, harder AI).** Knowledge: check whether the PC version has the fire-timer bug on levels above 8
  (AI firing every frame on Roof Tops); the route rules and the section/exit-point logic explain AI pathing per level.
- **N17/N18 (prototype levels, level study).** Knowledge + technique, effort XL: the level file set (DMD, TMS, GRP
  6036 B, RMP 6300 B = 225 × 28, PTS ≤ 3360 B = 140 × 24), the record layouts above, the hard-coded per-level values,
  and the loader trick (an unused level number falling into Holland's default case, file names rewritten). The PC
  shares the level stems (`LEVELDB\DEN.TPC`). New geometry needs a DMD writer; start by editing Holland's files.
- **Online content sync (no roadmap item yet; would follow D9/F6).** Technique: uid + fingerprint identity, the
  server's order as shared numbering, staged and verified downloads, if the PC mod ever syncs custom cars or levels
  over DirectPlay.
- **N14.** Tooling idea: env-driven scripted matches (`TM2PC_TEST_MOD_ARENA`) fit the PC mod's PowerShell tests.
- **N5/N6.** Knowledge: the radar dot colour is a per-car value; arena sky is one `viewSetBgColor(r, g, b)` call per level.
- **D5.** Knowledge: name buffers are fixed letter-sprite arrays (overflow overwrote the lives text): length-check names.
- **F5 (TM1 content).** OpenTM2's design makes TM1 drivers missing from TM2 (Crimson Fury, Darkside, Yellow Jacket)
  characters and TM1 looks skins (`MODDING.md:213-218`); a community Darkside already exists. Reason to adopt/contribute.

## Open questions

1. Does the 1997 PC exe's per-car-type stats switch write the PS1 car stats-block layout (offsets above)?
2. Are PC `.DPC` models the PS1 DMD format family, and what 4-byte magic do `.DPC`/`.TPC` start with?
3. Does the PC data hold `TERRAIN\*.PTS/.GRP/.RMP` equivalents, or are routes and sections inside `LEVELDB` files?
4. Does the PC version have the level > 8 fire-timer bug?
5. Do mod-car numbers above 0x7F work everywhere (128 vs "about 96")?
6. Does any game screen print "UNKNOWN LEVEL" for level 13 (`levelDisplayName` is not wrapped)?
7. Which tool do community modders use to write DMD files (high-poly cars exist)?
8. Which car-type codes (0x20, 0x60, 0xA0, 0xC0, 0x00/0xF0 are unused above) belong to the five own-car specials?

## Task checklist for a future session

- [ ] With the PC exe: read its per-car-type stats switch for the track-width / rollover / armor values
      (`mods.c:147,156-157`) as immediates; record the offsets each case writes and whether the layout matches.
- [ ] If it matches, write a PC "car profile" spec: the 13 stat keys, step height, recharge, max specials and the
      `[ai]` fields, with OpenTM2's safe ranges, as the N16/F2 parameter set.
- [ ] Hex-dump the first 64 bytes of a PC car `.DPC` and a `LEVELDB\*.TPC` (owner's copy, never committed) and
      compare with `DXSP`/`TXSP`; read the asset-tools notes for TPC findings.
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
