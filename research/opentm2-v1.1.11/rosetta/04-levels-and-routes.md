# Pilot 04: levels, routes and TERRAIN files in the 1997 PC exe

**Verdict: the PC exe handles levels the PlayStation way. OpenTM2's level formats, limits and route tools carry over
to the PC game. The TM2 PC mod already loads its lab levels this way, so a prototype level (N17) can be tried by
dropping in files, within limits: exactly 58 route points and 8 surfaces (fixed in the mod's code), safe places for
Holland's 15 start points (point numbers up to 47), and full-size files.** The exe loads the same
`TERRAIN\<stem>.PTS/.GRP/.RMP` files for the same 11 arenas, through one level switch whose default is Holland
(`0x4576A8`). Each arena's loader holds its counts in code and copies a fixed 3360, 6036 or 6300 bytes into fixed
buffers. The section lookup (`0x42CBA8`) matches OpenTM2's replica line for line. The computer cars' route walk
(`0x4334C8`) contains the walk OpenTM2 simulates (chase or route, the exit-point rule, the link pick); its moods 2 and
3, its has-drop filter and Dark Tooth's teleporter tests were read from the PC code alone. Holland is the arena OpenTM2
gives full numbers for, and it matches in every value checked: 58 route points, the same 15 start points, 7 sections, 8
surfaces, the sky colour, the hidden health spot, both teleporters and the computer cars' teleporter exits. The one
difference is the teleporters' landing height: 544 on the PC, 520 in OpenTM2. The exe also holds every arena's
teleporters, teleporter exits, health-spot square, fall heights and level events in code. The mod's lab levels (level 9
and levels 13-20) load `TERRAIN\LABn.*` through a copy of Holland's loader, but the mod does not wrap the level getter.
Every other per-level rule sees the raw level, so a lab level has no teleporters, no computer-car exits and no level
events, and it gets the default health spot. A reader for the files (`terrain_dump.py`) is ready, but it is untested on
real game files.

This was a desk check made on 2026-12-06, the fourth Rosetta pilot. The exe was disassembled, never run, and nothing
was patched. OpenTM2's source was read as data; nothing from it was built or run. The in-game checks are listed
under [Next steps](#next-steps).

## What was examined

| Item | Value |
|---|---|
| File | the x97n test-kit exe, `TM2_V148x97n_windowed.exe` (MD5 `c4128b3ae5cd3172788f9174036a1f13`, SHA-256 `5e27c415c2060b47558c5ab6551c8df73f6ff1fa84afb4000bd9511d922d0e9d`) |
| Build | PE timestamp 1997-10-31. Watcom sections `BEGTEXT` (code, `0x410000`), `DGROUP` (data, `0x4E0000`) and `.bss` (`0x4F0000`). The mod's sections: `.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code` `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000` |
| Code read | the 33 TERRAIN loaders `0x43B4C0`-`0x43CD9E`; `arenaSetup` and its 11 loader copies `0x4576A8`-`0x457C7D`; the level-name code `0x47451C`-`0x47552E`, `0x474B8C`-`0x474C78`, and the switches at `0x4762A5` and `0x476889`; `worldSectionAt` `0x42CBA8`-`0x42CE29`; the surface test `0x42B9A8`-`0x42BAAC`; the route walk `0x4334C8`-`0x433B94` and `0x432940`; the teleporters `0x453F8C`-`0x454AA1`; the human car tick `0x4165C5`-`0x416626` and `0x4167E1`-`0x4168E1`; the computer car tick `0x4253CF`-`0x42542B`; the fall heights `0x45C228`-`0x45C2B0`; the AI chase test `0x4296E3`-`0x4297B0`; the route patches `0x4325A8`-`0x4327FA`; the run-time surface writer `0x43B440`-`0x43B4BD`; the type-2 height function `0x42C098`-`0x42C17B`; the nearest-point function `0x42C3E0`; the teleporter trigger `0x4197D7`-`0x4198FB`; the level-event switch `0x46C87E`-`0x46C8C1`; Antarctica's `0x455014`; the mod's code `0xE12D50`-`0xE12DBE`, `0xE16100`-`0xE16152`, `0xE18C00`, `0xE19400`-`0xE194AF`, `0xE1DFC0` and `0xE1A000`-`0xE1A8A9` |
| Method | Static only, with Python, `pefile` and `capstone`. A linear listing of `BEGTEXT`. The base relocations, as an exact index of the references to each buffer and count. Register tracking through each loader and switch case ([`terrain_loaders.py`](tools/terrain_loaders.py), [`terrain_cases.py`](tools/terrain_cases.py)). Whole-file reference scans with the shared [`xref.py`](tools/xref.py), [`dataref.py`](tools/dataref.py) and [`ai_relocrefs.py`](tools/ai_relocrefs.py). Every quoted instruction was checked against the exe with [`terrain_quotecheck.py`](tools/terrain_quotecheck.py) |
| OpenTM2 v1.1.11 (MIT licence), read as data | `docs/ARENA_LOADING.md:13-17,41-53,59,74-84`; `src/mods/mod_arena.c:1-15,28-44,53,244-266,296-356`; `tools/mods/clone_arena.py:15-25`; `tools/routes/roof_tops_grp.py:5-70`; `tools/routes/cyburbia.py:1-4,15-16,236-237,258-291,453`; `tools/routes/roof_tops.py:3,180`; `docs/SECRET_ROUTES.md:12-16,26-27,35-48,66-74,120-121`; `src/vplus/secret_routes.c:1-7`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:44,50-66,82,90-92,126-130`; `tools/asset_check/hd_audit.c:93-99`; `src/ui/options.c:494-496`; `docs/CUSTOM_BATTLE.md:71-73,102-103`; `src/vplus/hill_spots.c:1-5`; `src/vplus/fixes.c:2806` |
| Searched for | the strings `TERRAIN\<stem>` and `TERRAIN4\<stem>` with `.PTS`, `.GRP` or `.RMP` (39 found); the copy sizes `0xD20`, `0x1794` and `0x189C`; every relocated reference to the route-point, GRP and RMP buffers, the start list, the three counts, the RMP "extra", the teleporter records, the chase byte and `0x502F7C`; every caller of the level getter `0x474508` (and every direct read of the level byte) that dispatches through a jump table; OpenTM2's Holland numbers (teleporters, health spot, teleporter exits) in the cases found; any call, jump or pointer to the 11 loader copies and to the copy of the exit function; calls and jumps into the mod's sections inside `arenaSetup`, the level getter `0x474508` and each per-level switch (`modjumps.py`); every relocated reference to `0x502F18` and to the level byte `0x624EC7` |

## Findings

| Id | PS1 fact (OpenTM2 source) | PC exe location | Evidence summary | Confidence |
|---|---|---|---|---|
| F1 | Each arena's loader loads `TERRAIN\X.PTS`, `X.GRP` (6036 bytes) and `X.RMP` (6300 bytes) and holds the counts in code, not in the files (`docs/ARENA_LOADING.md:49-53`); the buffers and counts (`src/mods/mod_arena.c:29-36,42-44`) | 33 loaders `0x43B4C0`-`0x43CCC0` (11 stems x 3); buffers: PTS `0x4FE1E4`, GRP `0x4FCA18`, RMP `0x4FB17C`; counts `0x4FE1B0`, `0x4FE1AC`, `0x4FB174`; extra `0x4FB178` | Each loader stores its counts as immediates, builds the file's path (`0x499408`), reads the file into a scratch buffer (`0x498D18`) and copies exactly `0xD20`, `0x1794` or `0x189C` bytes. Holland: 58, 7, 8 and 0, as in `tools/mods/clone_arena.py:18-19`. The stored section count and the extra are never read | high |
| F2 | `arenaSetup`: a level switch to `arenaLoad<Name>` functions, whose default is Holland; each loader sets the sky colour and the short chase range, then loads the files (`docs/ARENA_LOADING.md:49-53`): the PTS, then the GRP, then the RMP (`src/vplus/secret_routes.c:2-3`) | `0x4576A8` (`AL` = level; one caller, `0x475B08`); table `0x457678`; Holland's case `0x45795C` is the default; shared tail `0x4577B8`; `viewSetBgColor` `0x494D80`; 11 unreferenced loader copies `0x457A84`-`0x457C7D` | `dec al; cmp al, 0xB; ja 0x45795c`: level 0 and levels above 12 run Holland's case (the mod takes 9 and 13-20 first, F14). Each case calls `0x494D80(r, g, b)`, then the PTS, GRP and RMP loaders. Holland's sky (143, 111, 80) equals `clone_arena.py:18`. Standalone copies of the 11 loaders sit after the switch, and nothing calls them. The mod hooks the function in four places (`0x4576CB`, `0x4576F3`, `0x457744`, `0x457A23`) | high |
| F3 | The start list: 15 s16 route points, 15 used bytes, then the count (`src/mods/mod_arena.c:31`); Holland's 15 points (`clone_arena.py:19`) | `0x4FE1B4` (s16[15]), `0x4FE1D2` (u8[15]), count `0x4FE1E1`; Holland's list and the clear loop in `0x43C824` | The count is at list `+0x2D`, as on the PS1. Holland's stores give 0, 2, 13, 15, 17, 19, 21, 25, 27, 30, 34, 43, 45, 46, 47: OpenTM2's list exactly. The count byte differs per arena (8 to 15) | high |
| F4 | The level file stem and the level's name, with "UNKNOWN LEVEL" for other numbers (`docs/ARENA_LOADING.md:59`); PS1 `TMS\<stem>.TMS` = PC `LEVELDB\<stem>.TPC` (`tools/asset_check/hd_audit.c:93-99`); levels 1-8 and 10-12 (`src/ui/options.c:494-496`) | `.DPC` builder `0x47454C` (table `0x47451C`); `.TPC` builder `0x47460C` (table `0x4745DC`); six more functions that use the stem; name functions `0x474B8C` and `0x474C1C`; two more name switches | `LEVELDB\` + FREEWAY, DISH, PARIS, ISLANDS, ROOF, GLACIER, DEN, HKONG, (9: default), SWAMP, BURB, SROOF + `.DPC` or `.TPC`. The default case of ten of the functions now calls the mod (`0xE1A742`, `0xE1A75D`, `0xE1A778`) | high |
| F5 | `worldSectionAt`, replicated line for line by OpenTM2 (`tools/routes/roof_tops_grp.py:22-56`) | `0x42CBA8` (`EAX` x, `EDX` y, `EBX` z); 14 callers, plus the mod's `0x12AE5BB` | z + 80; the count byte `GRP+0x1790`; rotation by sin and cos, divided by 4096 toward zero; shapes 0, 1 and 2 with the same divisions; the first box that holds the point with its floor below z + 80 wins; no box gives count - 1 | high |
| F6 | The computer cars' route walk, `aiFollowRouteTarget` with `aiPickLinkNode` (`tools/routes/cyburbia.py:258-291`; `docs/SECRET_ROUTES.md:41-45`); Dark Tooth's teleport at point 0 on any level (`docs/SECRET_ROUTES.md:38-39`; `cyburbia.py:236-237`) | `0x4334C8` (10 callers, plus the mod's `jmp` at `0xE17AF4`) | `35 * section` into `GRP+0x354` (exit point) and `GRP+0x81D` (next section); the exit-point rule keyed on bit 0 of `0x4931F4`'s value; the nearest link, with +80 for the previous point while repeats < 3 (`0x433A72`); the has-drop filter `GRP+0x1218`, on the route path for moods 0 and 1 only; Dark Tooth's two teleporter tests, with no level test. OpenTM2's replica covers moods 0 and 1 without the filter; moods 2 and 3, the filter and Dark Tooth's tests were read from the PC code | high |
| F7 | Limits: 140 route points, 35 sections, 225 surfaces, 15 start points, 3 teleporters, 4 links (`src/mods/mod_arena.c:12-14,29-38`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:44,90-92`) | the copies and layouts of F1, F3 and F9; the route-point layout | Fixed copies `0xD20` = 140 x 24 and `0x189C` = 225 x 28; GRP arrays of 35; Hong Kong uses 140 points and Antarctica 35 sections; the link loops stop at the count byte `+0x16`, with no clamp to 4 | high (sizes); medium (no run-time checks) |
| F8 | The file formats (`tools/routes/roof_tops_grp.py:5-19,57-70`; `tools/routes/cyburbia.py:15-16`) | a read site for each field (tables in [F8](#f8-the-terrain-file-formats-field-by-field)) | Every PTS field, every named GRP field, the RMP stride and every RMP field but `sc` are read at OpenTM2's offsets. The GRP's first 12 bytes are never read directly. A type-2 surface uses its fields as a radius range and an angle range | high (PTS, GRP); medium (RMP type 2) |
| F9 | Teleporters: `worldWarpsSetup(level)` fills 3 records of 40 bytes, and the game resets only part of each (`src/mods/mod_arena.c:11,38,334-356`); `worldWarpStart(index, car, human)` (`src/vplus/fixes.c:2806`); Holland's two (`clone_arena.py:24`) | `0x453FAC` (one caller, the tail at `0x4577D1`); records `0x502EA0`; `worldWarpStart` `0x4543F8` (9 callers) | The reset clears only `+0`, `+4` and `+0x20`. Holland: (4800, 4600, 24) to (4072, 3960, 544) and (4752, -4960, 24) to (4112, -4160, 544), pair bytes 2 and 2. All equal OpenTM2 except the landing height: 544 against 520. Moscow and levels 9 and above have none. The trigger accepts pad objects 694-697 (indexes 0-3), and `worldWarpStart` has no bound check | high |
| F10 | The computer cars' teleporter exits, `aiWarpSetExitNode`: per arena and teleporter, the route point a computer car comes out at and the one it heads for; Holland's 46, 9 and 47, 38 (`docs/ARENA_LOADING.md:16-17`; `clone_arena.py:21-22,25`; `src/mods/mod_arena.c:53`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:54`) | inline in the teleporter tick `0x45450C` (one caller, `0x459F1A`): switch at `0x454855`, table `0x4544EC`; car `+0x5BC` and `+0x52C`; then `0x432940`. An unreferenced copy at `0x4548A0` (table `0x454880`) | Holland's case `0x45481B`: teleporter 0 sets `+0x5BC` = 46 and `+0x52C` = 9; teleporters 1 and 2 set 47 and 38. That is OpenTM2's line exactly. Seven arenas have exits; Moscow and levels above 8 have none | high |
| F11 | The hidden health spot: a 64 x 64 square; a player's car that stops in it gets its health back, once a match; Holland's corner is (-1168, -6200) (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:61-66`; `clone_arena.py:25`; `docs/ARENA_LOADING.md:16-17`) | the human car tick `0x4167E1`-`0x4168E1`; table `0x415ED0` | Skipped if car `+0x139` is set or the word `+0x6CE` is not 0. The corner comes from a level switch (`ESI` x, `EBX` y); Holland's is -1168, -6200. Then health `+0x1D8` = armor (`+0x172`) and `+0x139` = 1 | high |
| F12 | `worldFallLimitZ(car, human)` and `worldFallDeathZ`: the heights a car is lost and destroyed at (`src/mods/mod_arena.c:14,296-309`; `docs/CUSTOM_BATTLE.md:102`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:129-130`) | `0x45C248` (table `0x45C228`) and `0x45C2A0`; human tick `0x4165C5`-`0x416626`; computer tick `0x4253CF`-`0x42542B` | The limit is -8000 on most arenas, 6000 on New York and Roof Tops, 3840 on Antarctica, and 0 for a human car in one Hong Kong zone. The death height is 80, or -800 on Hong Kong. Below the limit a car is marked as falling; then, below the death height, its health is set to -1 | high (code); medium (names) |
| F13 | The short chase range (`src/mods/mod_arena.c:37,249`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:126`) | byte `0x50C2C4`; getter `0x45B2F4`; AI use at `0x429780` | Written only by the arena loaders: 1 on Paris, Amazonia, New York, Holland and Hong Kong, 0 on LA, Moscow and Antarctica. It is not written on levels 10-12, which keep the previous arena's value. With 0, the chase distance doubles before the clamp to 320..4800 | high |
| F14 | (The TM2 PC mod's own work. OpenTM2's equivalent: a mod arena plays as a spare level number with Holland's rules, `src/mods/mod_arena.c:1-11`) | lab levels: `0xE1A700` (level 9 and 13-20), `0xE1A000` (the loader), `0xE1A742`/`0xE1A75D`/`0xE1A778` (names); the Paris switch `0xE16100`-`0xE16152` | Level 9 and levels 13-20 load `TERRAIN\LAB1.*`-`LAB9.*` and `LEVELDB\LABn.*`, with Holland's sky, chase byte, start list and counts (58, 7, 8). The level getter `0x474508` is not wrapped, so every other per-level rule sees 9 or 13-20 (OpenTM2's getter answers 7). Paris loads `TERRAIN4\PARIS.*` when the mod's mode byte `0xE127C4` is 3 and the settings mode `0x624EA8` is 1 | high (code) |
| F15 | The level events, "LA's quakes, Moscow's bridges, Paris's tower..." (`src/mods/mod_arena.c:10`). Leads: the Eiffel Tower's AI route patch (`docs/CUSTOM_BATTLE.md:72-73`); Antarctica's collapsing ice (`docs/CUSTOM_BATTLE.md:71`); Hong Kong's section rules | the level-event switch `0x46C87E` (table `0x46C6E0`); `0x4325A8`, `0x4325C8`; `0x4325F8`; `0x42C3E0`, `0x45C2B4`, `0x45C300`; `0x43B440`; `0x455014`, `0x45548E`-`0x455535`; `0x472B74`; `0x502F7C` | A level switch runs event functions on LA, Moscow, Paris, New York and Holland only, each through a mod wrapper. Paris's event (`0x411FCC`) rewrites route data in place; so does a Hong Kong patch when the first computer car is Dark Tooth. Section floors and ground bytes change during play (Holland's event writes the ground bytes). A flag Holland sets is cleared again by the shared tail | high (event switch); medium (other code); low (purpose) |

### F1. The loaders, their counts and their buffers

There are 33 loader functions, one per stem and file kind, at `0x43B4C0`-`0x43CCC0`. They all follow one pattern.
Holland's route loader, `0x43C8F8`:

```
0043c903  mov edx, 0x3a                    ; 58 route points
0043c908  mov ebx, 2
0043c90d  mov dword ptr [0x4fe1b0], edx    ; the route point count
0043c913  call 0x43c824                    ; Holland's start list (F3)
0043c918  mov edx, 0x4e062f                ; "TERRAIN\DEN.PTS"
0043c91d  mov eax, esp
0043c91f  mov ecx, 0xd20                   ; 3360 bytes = 140 x 24
0043c924  call 0x499408                    ; build the file's full path
0043c929  mov edx, esp
0043c92b  mov eax, dword ptr [0xa3a5c8]    ; the scratch buffer
0043c930  mov edi, 0x4fe1e4                ; the route-point buffer
0043c935  call 0x498d18                    ; read the file (now a jmp to the mod's reader, 0xE10B48)
0043c93a  mov esi, dword ptr [0xa3a5c8]
0043c940  push edi
0043c941  mov eax, ecx
0043c943  shr ecx, 2
0043c946  movsd dword ptr es:[edi], dword ptr [esi]    ; bytes F2 A5: works as rep movsd
0043c948  mov cl, al
0043c94a  and cl, 3
0043c94d  repne movsb byte ptr es:[edi], byte ptr [esi] ; bytes F2 A4: works as rep movsb
```

The GRP loaders store the section count at `0x4FE1AC` and copy `0x1794` bytes to `0x4FCA18`. The RMP loaders store
the surface count at `0x4FB174` and an "extra" value at `0x4FB178`, then copy `0x189C` bytes to `0x4FB17C`. The copy
always has the full size, whatever the size of the file.

Two of the stored values are never read. The base relocations list every absolute reference in the original code.
`0x4FE1AC`, the section count, has 11 references, and `0x4FB178`, the extra, has 11. In both cases they are the
loaders' own stores and nothing else; the mod's lab loader also stores both. The section lookup reads the count byte
inside the GRP file instead (`GRP+0x1790` = `0x4FE1A8`, F5). The route point count `0x4FE1B0` and the surface count
`0x4FB174` are read elsewhere (for example at `0x42C438` and `0x42B263`).

The values, as `terrain_loaders.py` reads them from the code:

| Level | Arena | TERRAIN stem | LEVELDB stem | RMP / GRP / PTS loader | Route points | Start points | Sections | Surfaces (+extra) | Sky (r, g, b) | Chase byte |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Los Angeles | FWY | FREEWAY | `0x43B4C0` / `0x43B940` / `0x43BE70` | 79 | 10 | 19 | 128 | 104, 88, 72 | 0 |
| 2 | Moscow | DISH | DISH | `0x43B528` / `0x43B9A0` / `0x43BFFC` | 33 | 10 | 12 | 56 | 100, 100, 93 | 0 |
| 3 | Paris | PARIS | PARIS | `0x43B660` / `0x43BAC0` / `0x43C470` | 118 | 11 | 22 | 67 | 80, 105, 110 | 1 |
| 4 | Amazonia | LAVA | ISLANDS | `0x43B5F8` / `0x43BA60` / `0x43C2D0` | 94 | 11 | 23 | 206 | 60, 45, 20 | 1 |
| 5 | New York | ROOF | ROOF | `0x43B730` / `0x43BB80` / `0x43C734` | 101 | 10 | 24 | 26 | 0, 0, 0 | 1 |
| 6 | Antarctica | ICE | GLACIER | `0x43B590` / `0x43BA00` / `0x43C1C4` | 79 | 15 | 35 | 141 | 0, 61, 72 | 0 |
| 7 | Holland (the default) | DEN | DEN | `0x43B798` / `0x43BBE0` / `0x43C8F8` | 58 | 15 | 7 | 8 | 143, 111, 80 | 1 |
| 8 | Hong Kong | HKONG | HKONG | `0x43B6C8` / `0x43BB20` / `0x43C634` | 140 | 14 | 25 | 200 (+2) | 50, 60, 65 | 1 |
| 9 | (no files; the mod: LAB1, F14) | - | - | - | - | - | - | - | - | - |
| 10 | Suicide Swamp | SWAMP | SWAMP | `0x43B800` / `0x43BC40` / `0x43C9DC` | 8 | 8 | 2 | 50 | 106, 180, 218 | not written |
| 11 | Cyburbia | CYB | BURB | `0x43B868` / `0x43BC9C` / `0x43CB48` | 10 | 10 | 2 | 46 | 110, 110, 100 | not written |
| 12 | Roof Tops | SROOF | SROOF | `0x43B8D0` / `0x43BCF8` / `0x43CCC0` | 9 | 9 | 14 | 10 | 0, 20, 0 | not written |

Why these match the PS1:

- Holland's 58 points, 7 sections, 8 surfaces, extra 0 and sky equal `tools/mods/clone_arena.py:18-19`.
- The secret arenas' 8, 10 and 9 route points equal `docs/SECRET_ROUTES.md:12-16`.
  - Suicide Swamp's 2 sections are the two OpenTM2 joins: "the west field 0, the rest 1"
    (`src/vplus/secret_routes.c:7`; `docs/SECRET_ROUTES.md:14`).
  - Cyburbia's 2 sections and 46 surfaces show in "retail's plaza box, with its surfaces 0..39" and "retail's
    section-1 ground (floor 0, surfaces 40..45)" (`docs/SECRET_ROUTES.md:35-36`).
  - Roof Tops' 14 sections are "Retail's 14 sections" (`docs/SECRET_ROUTES.md:67`).
- Hong Kong's extra 2 is `mod_arena.c:36` ("Hong Kong's 2, the rest 0"). LA's 10 start points are in `assets/mods/arenas/_TEMPLATE/GUIDE.txt:82`.
- The three sizes are OpenTM2's `PTS_BYTES`, `GRP_BYTES` and `RMP_BYTES` (`mod_arena.c:42-44`).

The 33 original strings sit at `0x4E0440`-`0x4E0672`. The mod adds six more: `TERRAIN4\PARIS.RMP/.GRP/.PTS`
(`0xE16153`-`0xE16179`) and `TERRAIN\LAB1.RMP/.GRP/.PTS` (`0xE1A10F`-`0xE1A131`). The three Paris loaders now take
their name from the mod: `0x43B685`, `0x43BADD` and `0x43C525` jump to `0xE16100`, `0xE16116` and `0xE1612C` (F14).

### F2. The level switch `arenaSetup`

`0x4576A8` takes the level in `AL`. Its one caller, `0x475B08`, passes the byte at settings `+0x1F`
(`mov eax, [eax+0x1c]; sar eax, 0x18`). The level getter `0x474508` reads the same byte, `0x624EC7`. The mode getter
`0x474500` reads `0x624EA8`, the settings' first byte. On the PS1, OpenTM2 has the level at settings `+0x18`
(`docs/ARENA_LOADING.md:41`; `src/mods/mod_arena.c:28`).

```
00457a1e  call 0x49527c
00457a23  jmp 0xe1a840                    ; the mod's lab-level hook (one of four);
                                          ; the displaced "dec al; cmp al, 0xb" is at 0xE1A72C
00457a2a  ja 0x45795c                     ; level 0 or above 12: Holland's case
00457a30  and eax, 0xff
00457a35  jmp dword ptr cs:[eax*4 + 0x457678]
...
0045795c  mov dl, 1
0045795e  mov ebx, 0x50                   ; b
00457963  mov eax, 0x8f                   ; r
00457968  mov byte ptr [0x50c2c4], dl     ; short chase range = 1 (F13)
0045796e  mov edx, 0x6f                   ; g
00457973  mov ecx, 1
00457978  call 0x494d80                   ; viewSetBgColor(143, 111, 80)
0045797d  call 0x43c8f8                   ; DEN.PTS
00457982  call 0x43bbe0                   ; DEN.GRP
00457987  call 0x43b798                   ; DEN.RMP
0045798c  mov dword ptr [0x502f7c], ecx   ; 1 (F15)
00457992  jmp 0x4577b8                    ; the shared tail
...
004577b8  call 0x4107c0
004577bd  call 0x411270
004577c2  mov eax, dword ptr [esp - 3]
004577c6  xor esi, esi
004577c8  sar eax, 0x18                   ; the level again
004577cb  mov dword ptr [0x502f7c], esi   ; cleared again
004577d1  call 0x453fac                   ; worldWarpsSetup(level) (F9)
```

- `0x494D80` stores its three arguments at `0xA03B64`, `0xA03B68` and `0xA03B6C`. This is OpenTM2's
  `viewSetBgColor(r, g, b)` (`mod_arena.c:39`).
- The table at `0x457678` has 12 entries: LA `0x45778E`, Moscow `0x4577D8`, Paris `0x457861`, Amazonia `0x457831`,
  New York `0x4578C6`, Antarctica `0x457802`, Holland `0x45795C` (the default itself), Hong Kong `0x457896`, level 9
  `0xE1A000`, Suicide Swamp `0x4578ED`, Cyburbia `0x457915`, Roof Tops `0x45793A`. The entry for level 9 points into
  the mod's code: the mod changed the table as well as hooking the dispatch (F14). That entry is never used: the hook's
  `cmp al, 9` at `0xE1A703` sends level 9 to the lab loader before the table jump at `0x457A35`, and only the mod's
  `push 0x457a2a; ret` (`0xE1A730`) reaches the dispatch. So what the stock exe held there has no effect on play; it
  was not checked.
- Eleven standalone copies of the loaders follow the switch: `0x457A84` (LA), `0x457AB4` (Moscow), `0x457AE4`
  (Antarctica), `0x457B18` (Amazonia), `0x457B48` (Paris), `0x457B78` (Hong Kong), `0x457BA8` (New York), `0x457BD0`
  (Holland), `0x457C0C` (Suicide Swamp), `0x457C34` (Cyburbia) and `0x457C5C` (Roof Tops, `ret` at `0x457C7D`).
  - Each is a small function ending in `ret`, with the same chase byte, sky and loader calls as its case. LA's:
    `push ebx; push edx; mov ebx, 0x48; xor ah, ah; mov edx, 0x58; mov byte ptr [0x50c2c4], ah; mov eax, 0x68;
    call 0x494d80; call 0x43be70; call 0x43b940; call 0x43b4c0; pop edx; pop ebx; ret`.
  - No call, jump or pointer anywhere in the file reaches them (`xref.py`, `dataref.py`).
  - They are the PS1's `arenaLoad<Name>` functions (`docs/ARENA_LOADING.md:49`; `src/vplus/secret_routes.c:2`;
    `clone_arena.py:16`). The switch holds the same code inline.
- **The mod hooks `arenaSetup` in four places** (`modjumps.py` over `0x4576A8`-`0x457A84`): `0x4576CB call 0xE1E980`
  and `0x4576F3 call 0x12AF6A0` (in a loop over the `[0x503084]` entries; not studied), `0x457744 jmp 0xE19400`, and
  `0x457A23 jmp 0xE1A840` (the lab levels, F14). `0xE19400` resets and sets some of the mod's flags, then returns:

  ```
  00e19405  mov byte ptr [0x129c001], 0
  00e1940c  mov byte ptr [0x129c061], 0
  00e19413  mov byte ptr [0x129c0f8], 2
  00e1941a  mov byte ptr [0x129c180], 0
  00e19421  cmp byte ptr [0x129c000], 0
  00e19428  je 0xe19459
  00e1942a  cmp byte ptr [0x624ea9], 2      ; the settings' second byte
  00e19431  jne 0xe19459
  00e19433  call 0x4632b0
  00e19438  test al, al
  00e1943a  jne 0xe1947f
  00e1943c  mov byte ptr [0x129c001], 1     ; read by the fall test 0xE1DFC0 (F12)
  00e19443  call 0xe1e100                   ; then 0xE1EB40, 0x436010, 0xE1EB40
  ...
  00e19459  cmp byte ptr [0x624ea9], 1      ; else: 0x129C180 = 1 when this is 1, the mode
  ...                                       ; 0x624EA8 is 1 or 3 and 0x4632B0 returns 0
  00e1949b  call 0x12ace00
  ...
  00e194a5  mov edx, 0xffffffff             ; likely the displaced instruction
  00e194aa  jmp 0x457749
  ```

### F3. The start-point list

```
0043c829  xor eax, eax
0043c82b  inc eax
0043c82c  xor dl, dl
0043c82e  mov byte ptr [eax + 0x4fe1d1], dl ; clear the 15 used bytes 0x4FE1D2..0x4FE1E0
0043c834  cmp eax, 0xf
0043c837  jl 0x43c82b
0043c839  mov ebx, 2
0043c83e  mov ecx, 0xd
0043c843  mov esi, 0xf
0043c848  mov edi, 0x11
0043c84d  mov dh, 0xf                     ; the count, stored at 0x4FE1E1 (list + 0x2D)
0043c84f  mov eax, 0x13
0043c854  mov word ptr [0x4fe1b6], bx     ; start 1 = point 2
0043c85b  mov word ptr [0x4fe1b8], cx     ; start 2 = point 13
...
0043c870  mov byte ptr [0x4fe1e1], dh
```

The layout is OpenTM2's `startNodeList`: 15 s16 points, 15 used bytes, then the count at `+0x2D` (`mod_arena.c:31`,
`:254`). Holland's 15 entries, sorted by address, are exactly `clone_arena.py:19`.

The count byte per arena is: LA 10, Moscow 10, Paris 11, Amazonia 11, New York 10, Antarctica 15, Holland 15, Hong
Kong 14, Suicide Swamp 8, Cyburbia 10, Roof Tops 9. OpenTM2's mod loader writes 15 "as every arena's"
(`mod_arena.c:254`). On the PC the count differs per arena (see the open questions).

### F4. The level file names (`LEVELDB\<stem>.DPC` and `.TPC`) and the level names

```
0047454c  mov al, byte ptr [0x624ec7]     ; the level
00474551  dec al
00474553  push 0x4e222c                   ; "DPC"
00474558  cmp al, 0xb
0047455a  ja 0x4745b6
0047455c  and eax, 0xff
00474561  jmp dword ptr cs:[eax*4 + 0x47451c]
00474569  mov eax, 0x4e2241               ; "FREEWAY" (level 1)
...
004745b6  call 0xe1a742                   ; default (level 9, above 12): the mod's LABn or "UNKNOWN LEVEL"
004745bb  push eax
004745bc  push 0x4e2230                   ; "LEVELDB\"
004745c1  push 0x4e2239                   ; "%s%s.%s"
004745c6  push 0x9f6920
004745cb  call 0x4b27e6                   ; a sprintf: "LEVELDB\FREEWAY.DPC"
```

- **The stems by level** are FREEWAY, DISH, PARIS, ISLANDS, ROOF, GLACIER, DEN, HKONG, (9: none), SWAMP, BURB and
  SROOF. OpenTM2 pairs each PS1 file `/TMS/<stem>.TMS` with the PC file `/LEVELDB/<same stem>.TPC`
  (`tools/asset_check/hd_audit.c:93-99`). The PS1's second versions (`GLACIER2`, `PARIS2`, `ROOF2`) map to the same
  PC file. The route files use other stems for four arenas: FWY, LAVA, ICE and CYB.
- **Eight functions use the stem**, and each one's default case (level 9 and above 12) calls the mod's `0xE1A742`.
  Six build a `LEVELDB\` file name with a `sprintf` (`0x4745B6`, `0x474676`, `0x47481C`, `0x4748D8`, `0x47544F`,
  `0x47550C`). Two return the stem itself (`0x474721`, `0x474B53`).
- **Two name functions** take the level in `DL` and also call the mod for their default.
  - `0x474B8C` returns the long name, such as "Holland : Field of Screams", or the mod's "Lab n : Test" or "It's a
    Secret" (`0x474BE3`).
  - `0x474C1C` returns the short name, such as "Holland", or the mod's "Lab n" or "Unknown Level" (`0x474C73`).
- **Two more name switches** do not use the mod's name functions: `0x4762A5` (table `0x475CB4`) and `0x476889`
  (table `0x475CE4`). Both list the long names in level order. Their default and their slot for level 9 (`0x47625E`,
  `0x476854`) load the `DGROUP` string at `0x4E2422`, which now reads "Lab 1 : Test".
  - Both switch on the settings' level byte with `inc al; dec al` in front of the usual `cmp al, 0xb`. So the name
    shown is for the level after the current one. Lead: they name the next arena, between rounds.
  - The first sits in a function that also loads the arena (`call 0x475af8` at `0x4761DD`), right after a mod call
    (`0x47629B` to `0xE13E48`) that returns the same level byte.
- **Lead (medium): the mod wrote its lab names over the retail defaults.** In `DGROUP`, the place after each name
  list holds a mod name in a 14-byte slot, padded with zeros:
  - `LAB1` at `0x4E2284`, after `SROOF`;
  - `Lab 1 : Test` at `0x4E2422`, after "Los Angeles : Roof Tops";
  - `Lab 1` at `0x4E2491`, after "Roof Tops".

  Fourteen bytes is the size of each default that the mod now keeps in its own section at `0xE1A7C2`-`0xE1A7DE`:
  "UNKNOWN LEVEL", "It's a Secret" and "Unknown Level", 13 letters plus the end zero. OpenTM2 names the PS1's default
  "UNKNOWN LEVEL" too (`docs/ARENA_LOADING.md:59`). No code reads `0x4E2284` or `0x4E2491`, and only the two switches
  above read `0x4E2422`.

### F5. `worldSectionAt`

```
0042cbaf  mov dword ptr [esp + 8], eax    ; x
0042cbb3  mov dword ptr [esp + 0xc], edx  ; y
0042cbb7  add ebx, 0x50                   ; z + 80
0042cbc0  mov al, byte ptr [0x4fe1a8]     ; GRP+0x1790: the section count
0042cbd1  dec eax                         ; the answer if no box holds the point: count - 1
...
0042cd60  mov edx, dword ptr [eax + 0x4fca28] ; GRP+0x10: box corner y
0042cd66  mov ebp, dword ptr [eax + 0x4fca24] ; GRP+0x0C: box corner x
0042cd6e  mov dl, byte ptr [edi + 0x4fdbea]   ; GRP+0x11D2: rotated?
0042cd7e  mov ebp, dword ptr [ebp + 0x4fcd24] ; then sar 0x10: cos, GRP+0x30E
0042cd90  mov edi, dword ptr [edi + 0x4fccde] ; then sar 0x10: sin, GRP+0x2C8
0042cd9e  sub edx, eax                        ; dx*cos - dy*sin
0042cda0  mov eax, edx
0042cda2  sar edx, 0x1f
0042cda5  shl edx, 0xc
0042cda8  sbb eax, edx
0042cdaa  sar eax, 0xc                        ; / 4096, rounded toward zero
...
0042cde4  mov edi, dword ptr [esi + 0x4fcbc8] ; GRP+0x1B0: width
0042cdf2  mov ebp, dword ptr [esi + 0x4fcc54] ; GRP+0x23C: length
0042ce06  mov dl, byte ptr [eax + 0x4fdc53]   ; GRP+0x123B: shape (0 box; 1 and 2 at 0x42CBDE)
...
0042cd05  cmp eax, dword ptr [edx + 0x4fca2c] ; GRP+0x14: the floor below z + 80?
```

Every step of OpenTM2's replica (`roof_tops_grp.py:22-56`) is here, in the same order:

- z + 80;
- the rotation, rounded toward zero (`if t2 < 0: t2 += 4095`, then `>> 12`);
- the bounds test `0 <= dx <= w` and `0 <= dy <= l`;
- shape 2: `dx*l/w >= dy`;
- shape 1: the cut corners at a quarter of the width and half the length, with the same four divisions;
- a box that holds the point is remembered, and the search stops at the first such box whose floor is below z + 80;
- no box gives count - 1.

The 14 callers are `0x4107E9`, `0x4108AD`, `0x411351`, `0x42C316`, `0x42C805`, `0x42C81D`, `0x42C835`, `0x42C84D`,
`0x437F6D`, `0x442A69`, `0x442BC6`, `0x446F23`, `0x447076` and `0x4545A6` (the teleporter tick, F10).
`terrain_dump.py` re-implements this function from the PC code.

### F6. The route walk `aiFollowRouteTarget`

`0x4334C8` takes the computer car's record in `EAX`, and a forced point or -1 in `EDX`. A forced point is written to
the record's next point (`+0x45A`), with lane 0 (`+0x470`), and the walk is skipped (`0x4334D5`-`0x4334EA`). Otherwise
the walk runs on the record's previous point (`+0x456`), current point (`+0x458`) and next point (`+0x45A`). These are
the `0x880`-byte AI records at `0xE2110C` of [pilot 02](02-ai-and-difficulty.md). The target's section comes from its
record: `+0xC6` for a human car, `+0x45E` for a computer car.

```
00433621  mov ebx, dword ptr [edi + 0x456]
00433627  sar ebx, 0x10                   ; the current point (+0x458)
...
00433633  mov eax, dword ptr [eax*8 + 0x4fe1f8]
0043363a  sar eax, 0x18                   ; its section byte (point +0x17)
00433643  mov dword ptr [esp + 0x38], eax ; my section (the walk's section slot)
...
004336e5  mov ebx, dword ptr [esp + 0x38]
004336e9  lea eax, [ebx*8]
004336f0  add eax, ebx
004336f2  shl eax, 2
004336f5  sub eax, ebx                    ; 35 * my section
004336f7  mov ebx, dword ptr [edx + eax + 0x4fcd69] ; EDX = the target's section
004336fe  sar ebx, 0x18                   ; GRP+0x354 [mine][theirs]: the exit point
00433701  mov eax, dword ptr [edx + eax + 0x4fd232]
00433708  mov dword ptr [esp + 0x48], ebx
0043370c  sar eax, 0x18                   ; GRP+0x81D [mine][theirs]: the next section
...
0043386c  mov eax, dword ptr [edx + 0x4fe1ec] ; at the exit point: link k (point +0x0A + 2k)
00433872  sar eax, 0x10
00433875  imul edi, eax, 0x18
00433878  mov edi, dword ptr [edi + 0x4fe1f8]
0043387e  sar edi, 0x18                   ; the link's section (point +0x17)
00433881  cmp edi, ebp                    ; in the next section?
00433883  jne 0x433857
00433885  mov dword ptr [esp + 0x58], eax ; remember it
00433889  mov dword ptr [esp + 0x38], ebp ; the slot now holds the next section
0043388d  call 0x4931f4                   ; mov eax, [0xa0364c]
00433892  test al, 1
00433894  je 0x433857                     ; bit 0 clear: keep looking (the last match wins)
...
00433a41  cmp edx, ebx                    ; distance squared < best?
00433a43  jge 0x433a83
00433a45  mov ebp, dword ptr [ecx + 0x454]
00433a4b  sar ebp, 0x10                   ; the previous point (+0x456)
00433a4e  cmp eax, ebp
00433a50  je 0x433a64
00433a52  mov ebx, edx                    ; another point: best = d
...
00433a64  mov ebp, dword ptr [ecx + 0x462]
00433a6a  sar ebp, 0x10                   ; the repeat count (+0x464)
00433a6d  cmp ebp, 3
00433a70  jge 0x433a83
00433a72  lea ebx, [edx + 0x50]           ; the previous point: best = d + 80
```

- **Chase or route.** If the target is in the car's own section (`0x43374E`), or the table's exit point is -1
  (`0x43375F`), the walk clears the route flag (record `+0x3E`) and the car heads for the target's own position
  (`0x433807` to `0x433905`). Otherwise it sets the flag (`0x4337CA`) and heads for the exit point; at the exit point,
  for a link into the next section. This is OpenTM2's walk (`docs/SECRET_ROUTES.md:42-43`; `cyburbia.py:280-288`).
- **The exit-point rule.** If bit 0 of the value at `0xA0364C` is set, the first link into the next section wins;
  otherwise the last. OpenTM2 says: "retail breaks on the first match when GsGetWorkBase_0()&1, else keeps the last"
  (`cyburbia.py:270-272`, `:283-286`).
- **The link pick**, for moods 0 and 1 with no has-drop filter, is OpenTM2's `pick_link` line for line
  (`cyburbia.py:258-267`). The car takes the link nearest the place it heads for. The previous point is taken only
  while the repeat count is below 3, and then counts as 80 further. The repeat count goes up by one when the car takes
  its previous point (turns back), and is otherwise reset to 0 (`0x433B5B`-`0x433B75`). The chosen point goes to
  `+0x45A` and its lane to `+0x470`.
- **Moods** (record `+1`). OpenTM2's replica covers moods 0 and 1 only ("f001 < 2", `cyburbia.py:259,271`). The
  other two were read from the PC code:
  - mood 3 picks a random link that is not the previous point: `rand() % count` (`call 0x4899C2` at `0x433531`, then
    `idiv` at `0x43353E`), with that link's lane (`0x433597`);
  - mood 2 aims at the target's own position (`0x433829`) and takes the farthest link instead of the nearest
    (`0x433A1D`-`0x433A2A`, `0x433B12`-`0x433B56`).
- **The has-drop filter** works only on the route path (flag `+0x3E` set) and only for moods 0 and 1. The walk keeps a
  section in a local slot (`[esp+0x38]`): the car's own section (the section byte of its current point), or the next
  section once a link into it was found at the exit point (`0x433889`). If that section's has-drop byte
  (`GRP+0x1218`, read at `0x4338D0`) is set, only links in that section count (`0x433AC1`-`0x433AD7`). In every
  other case the slot becomes -1 (`0x4339EF`) and every link counts. It is the "hasDrop filter" of
  `tools/routes/roof_tops.py:180`. OpenTM2's `pick_link` covers the case without it (`cyburbia.py:259`).
- **Dark Tooth** (type `0xF0` at record `+0x30`) has two teleporter tests, and neither tests the level:
  - when the table has an exit point, his section is above 3, the target's is below 4 and his current point is 0, he
    takes teleporter 2 (`worldWarpStart(2, car, 0)` at `0x4337F5`);
  - when the exit point is below 0, his section is below 4, the target's is above 4 and his current point is 66, 68,
    70 or 72, he takes teleporter 1 (`worldWarpStart(1, car, 0)` at `0x4337B2`).

  After each call the code stores a section number in the slot: 3 (`0x433803`) or 24 (`0x4337C0`). Both stores are
  dead. Both branches clear the route flag `+0x3E` (`0x4337FF`, `0x4337BC`), so `0x433814` sends the walk to the chase
  path, which sets the slot to -1 at `0x4339EF` before any read:

  ```
  004337b2  call 0x4543f8                    ; worldWarpStart(1, car, 0): EAX = 1, EDX = car, EBX = 0
  004337b7  mov ebx, 0x18
  004337bc  mov byte ptr [edi + 0x3e], 0     ; route flag off
  004337c0  mov dword ptr [esp + 0x38], ebx  ; 24 into the slot (never read)
  ...
  004337f5  call 0x4543f8                    ; worldWarpStart(2, car, 0)
  004337fa  mov eax, 3
  004337ff  mov byte ptr [edi + 0x3e], 0     ; route flag off
  00433803  mov dword ptr [esp + 0x38], eax  ; 3 into the slot (never read)
  ...
  00433814  mov bh, byte ptr [edi + 0x3e]
  0043381a  test bh, bh
  0043381c  je 0x433905                      ; flag off: the chase path (it does not read the slot)
  ...
  004338cc  mov eax, dword ptr [esp + 0x38]  ; route path, moods 0 and 1
  004338d0  cmp byte ptr [eax + 0x4fdc30], 0 ; GRP+0x1218: has drop?
  004338d7  jne 0x4339f7                     ; set: keep the section (filter on)
  004338dd  jmp 0x4339ef                     ; clear: no filter
  ...
  004339ef  mov dword ptr [esp + 0x38], 0xffffffff ; also the end of the chase path and of moods 2 and 3
  004339f7  mov eax, dword ptr [esp + 0x38]
  004339fb  mov dword ptr [esp + 0x60], eax  ; the filter section (-1: none)
  ...
  00433ab5  movsx edx, byte ptr [ecx + 1]    ; the mood
  00433abc  cmp edx, 1
  00433abf  jg 0x433ad9                      ; moods 2 and 3: no filter
  00433ac1  mov ebp, dword ptr [esp + 0x60]
  00433ac5  test ebp, ebp
  00433ac7  jl 0x433ad9                      ; -1: no filter
  00433ac9  imul edx, eax, 0x18
  00433acc  mov edx, dword ptr [edx + 0x4fe1f8]
  00433ad2  sar edx, 0x18                    ; the link's section byte
  00433ad5  cmp edx, ebp
  00433ad7  jne 0x433a83                     ; another section: skip this link
  ```

  The first test is OpenTM2's: "Dark Tooth's Hong Kong warp can fire at point 0 on any level"
  (`docs/SECRET_ROUTES.md:38-39`), "at node 0 when route >= 4 and the warps are on" (`cyburbia.py:236-237`).

### F7. The limits

| Limit | OpenTM2 | PC evidence |
|---|---|---|
| 140 route points | `mod_arena.c:12,29`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:90` | Every PTS copy is `0xD20` = 140 x 24 bytes, including the mod's LAB loader. Hong Kong uses 140. No loader or reader checks a count: each count is a constant |
| 35 sections | `mod_arena.c:13`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:44,90` | The GRP layout has arrays of 35 and 35 x 35 tables (the `35 * s` index of F6). Antarctica uses 35. The count byte comes straight from the file |
| 225 surfaces | `mod_arena.c:13,34`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:44` | Every RMP copy is `0x189C` = 225 x 28 bytes, and the surface index is scaled by 28 (`0x42B9BB`-`0x42B9C5`). Amazonia uses 206, and Hong Kong 200 + 2 |
| 15 start points | `mod_arena.c:31`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:91` | 15 s16 entries, 15 used bytes and the count at `+0x2D`. The clear loop stops at 15 (`0x43C834`) |
| 3 teleporters | `mod_arena.c:38`; `docs/ARENA_LOADING.md:77` | 3 records of 40 bytes from `0x502EA0`. The reset loop stops at `0x78` = 3 x 40 (`0x453FD2`). The pad trigger accepts four object numbers (indexes 0-3), and `worldWarpStart` does not check the index (F9) |
| 4 links per point | `cyburbia.py:15-16`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:92` | Four s16 links at `+0x0A` and four lane bytes at `+0x12`. The loops of F6 stop at the count byte `+0x16` (for example `0x433868`), and no clamp to 4 was seen there. A count above 4 would read the lane bytes as links |

### F8. The TERRAIN file formats, field by field

Formats as decoded by OpenTM2, MIT (`tools/routes/roof_tops_grp.py:5-19,57-70`, `tools/routes/cyburbia.py:15-16`,
`src/mods/mod_arena.c:29-36`). The last column is where the PC exe reads each field, which shows that the PC uses the
same layout. Offsets are in bytes; s = signed, u = unsigned.

**PTS (route points):** records of 24 bytes; the PC copies 140 records into `0x4FE1E4`. The file has no header and no
count: the count is a constant in the loader.

| Offset | Field | Type | PC read site |
|---|---|---|---|
| `+0x00` | x | s32 | `mov edx, dword ptr [eax*8 + 0x4fe1e4]` (`0x4338AF`) |
| `+0x04` | y | s32 | `mov eax, dword ptr [eax*8 + 0x4fe1e8]` (`0x4338B8`) |
| `+0x08` | z | s16 | `mov eax, dword ptr [ebp + 0x4fe1ea]`, then `sar eax, 0x10` (`0x433941`) |
| `+0x0A` | links (4 point numbers) | s16[4] | `mov ax, word ptr [ebx + edx*2 + 0x4fe1ee]` (`0x43354C`) |
| `+0x12` | lanes: each link's top speed, from -2 (a quarter) to 2 (full) (`docs/SECRET_ROUTES.md:26-27`) | s8[4] | `movsx ax, byte ptr [edx + eax*8 + 0x4fe1f6]` (`0x433597`) |
| `+0x16` | link count | u8 | `mov eax, dword ptr [eax*8 + 0x4fe1f7]`, then `sar eax, 0x18` (`0x43350E`) |
| `+0x17` | section | u8 | `mov eax, dword ptr [eax*8 + 0x4fe1f8]`, then `sar eax, 0x18` (`0x433633`) |

**GRP (sections):** 6036 bytes, copied to `0x4FCA18`. The arrays have 35 entries. The tables are [from section][to
section], 35 x 35.

| Offset | Field | Type | PC read site |
|---|---|---|---|
| `+0x000` | 12 bytes | ? | no direct read: the only references to `0x4FCA10`-`0x4FCA23` are the 11 loaders' `mov edi, 0x4fca18` |
| `+0x00C` | box corner x, y and floor z, per section | s32 x 3 | `0x42CD66` (x), `0x42CD60` (y), `0x42CD05` (floor) |
| `+0x1B0` | width | s32[35] | `0x42CDE4` |
| `+0x23C` | length | s32[35] | `0x42CDF2` |
| `+0x2C8` | sin (4096 = 1.0) | s16[35] | `0x42CD90` |
| `+0x30E` | cos | s16[35] | `0x42CD7E` |
| `+0x354` | next point: the exit point (-1: chase the target straight, `docs/SECRET_ROUTES.md:74`) | s8[35][35] | `0x4336F7` |
| `+0x81D` | next section | s8[35][35] | `0x433701` |
| `+0xCE6` | link table | s8[35][35] | `0x433678` (when the record's byte `+0x449` is set) |
| `+0x11AF` | follow | u8[35] | `0x427902`, `0x427AB5` (multiplied by 64) |
| `+0x11D2` | rotated | u8[35] | `0x42CD6E` |
| `+0x11F5` | has floor | u8[35] | `0x42C3A5` |
| `+0x1218` | has drop (the link filter of F6) | u8[35] | `0x4338D0` |
| `+0x123B` | shape (0 box, 1 cut-corner box, 2 triangle) | u8[35] | `0x42CE06` |
| `+0x125E` | ground | u8[35] | `0x42A641`, `0x42A65F`, `0x42A67B`, `0x42A691` (four reads in a row, likely one per wheel; the values 3 and 4 are tested) |
| `+0x1281` | speed: a jump's or drop's speed from one section to another (`docs/SECRET_ROUTES.md:66-73`) | u8[35][35] | `0x430425` |
| `+0x174A` | first surface | u8[35] | `0x42C36B` |
| `+0x176D` | last surface | u8[35] | `0x42C371` |
| `+0x1790` | section count | u8 | `0x42CBC0`, `0x42CD48` |

**RMP (surfaces):** records of 28 bytes, 225 of them, copied to `0x4FB17C`.

| Offset | Field (OpenTM2's name) | Type | PC read site |
|---|---|---|---|
| `+0x00` | type | u8 | `mov al, byte ptr [ebx]` (`0x42B9CD`) |
| `+0x01` | f1 | u8 | type 2: chooses the height interpolation in `0x42C098` (`mov ah, byte ptr [ecx + 1]`, `0x42C0E9`): set, between all four heights; clear, between two of them |
| `+0x02` | sc | s16 | - |
| `+0x04` | w | s16 | type 2: inner radius (`0x42BA82`) |
| `+0x06` | l | s16 | type 2: outer radius (`0x42BA94`) |
| `+0x08` | sn | s16 | type 2: first angle (`0x42BA28`) |
| `+0x0A` | cs | s16 | type 2: last angle; a value above `0x800` makes the range wrap (`0x42BA01`, `0x42BA3E`) |
| `+0x0C` | h (four heights) | s16[4] | type 2: interpolated by angle and distance in `0x42C098` (not fully decoded) |
| `+0x14` | x | s32 | `mov eax, dword ptr [ebx + 0x14]` (`0x42B9F1`) |
| `+0x18` | y | s32 | `mov edx, dword ptr [ebx + 0x18]` (`0x42B9EE`) |

The surface test `0x42B9A8` scales the index by 28 (`shl ebx, 3; sub ebx, edi; shl ebx, 2; add ebx, 0x4fb17c`). For
type 2, it takes the angle (`0x48B71C`) and the integer distance from (x, y), and tests them against the ranges above,
before it calls `0x42C098`. That reading of type 2 is the PC's. OpenTM2 names these fields for flat surfaces only. The
run-time writer `0x43B440` (F15) stores a sine and a cosine at `+0x08`/`+0x0A` (from `0x48B624` and `0x48B690`,
quarter-wave table lookups with 4096 units per turn), which supports OpenTM2's names `sn` and `cs` for the other
surfaces. No read of `sc` (`+0x02`) was seen. (`0x42C187` reads byte `+1` of another record, not of a surface: one of
four 72-byte records at `ESI + 0x18`, `+0x60`, `+0xA8` and `+0xF0`, likely one per wheel (`0x42A09B`-`0x42A10D`),
whose fields reach `+0x44` in the caller `0x42B8A4`.)

[`terrain_dump.py`](tools/terrain_dump.py) reads a TERRAIN folder with this layout and prints the points, links,
sections, tables and surfaces as text or JSON. It reports links to missing points, more than 4 links, one-way links,
points that point 0 cannot reach, counts over the limits and surface ranges outside the RMP. It also checks each
point's section byte against the section lookup of F5. It passed all 44 checks on synthetic files from
[`terrain_mkfixture.py`](tools/terrain_mkfixture.py). **It is untested on real game files.**

### F9. Teleporters

`worldWarpsSetup` is `0x453FAC`. Its 8-entry jump table sits just before it, at `0x453F8C`. The reset loop and
Holland's case:

```
00453fb2  mov edx, eax                    ; the level
00453fb4  xor eax, eax
00453fb6  add eax, 0x28
00453fb9  xor bl, bl
00453fbb  mov byte ptr [eax + 0x502e78], bl   ; record +0x00
00453fc1  xor bh, bh
00453fc3  mov word ptr [eax + 0x502e7c], bx   ; record +0x04
00453fca  xor ebx, ebx
00453fcc  mov dword ptr [eax + 0x502e98], ebx ; record +0x20
00453fd2  cmp eax, 0x78                   ; 3 records of 40 bytes
00453fd5  je 0x4543e4                     ; then: dec edx; cmp edx, 7; ja 0x452fb5 (return); jmp cs:[edx*4 + 0x453f8c]
...
00454356  mov eax, 0x12c0                 ; 4800
0045435b  mov edx, 0x11f8                 ; 4600
00454360  mov ebx, 0x18                   ; 24
00454365  mov ecx, 0xfe8                  ; 4072
0045436a  mov esi, 0xf78                  ; 3960
0045436f  mov edi, 0x220                  ; 544 (OpenTM2: 520)
00454374  mov ebp, 0x1290                 ; 4752
00454379  mov dword ptr [0x502ea8], eax   ; record 0 +0x08 ...
```

| Record field | OpenTM2 (`mod_arena.c:334,345-355`) | Holland on the PC | Holland in OpenTM2 (`clone_arena.py:24`) |
|---|---|---|---|
| `+0x02` | its pair (0..2) | 2, 2 | 2, 2 |
| `+0x08`/`+0x0C`/`+0x10` | the pad's place (x, y, z) | (4800, 4600, 24), (4752, -4960, 24) | the same |
| `+0x14`/`+0x18`/`+0x1C` | where it sends a car | (4072, 3960, **544**), (4112, -4160, **544**) | (4072, 3960, **520**), (4112, -4160, **520**) |

- **The reset** clears only bytes `+0`, `+4` and `+0x20` of each record. OpenTM2 says the same: "the game's resets
  only some of each: an unused one kept the last arena's places" (`mod_arena.c:334-335`).
- **The height.** The constant 520 (`0x208`) does not occur anywhere in `worldWarpsSetup` (`0x453FAC`-`0x4543F6`).
  Holland's 544 is loaded once (`0x45436F`) and stored in both records (`0x454396`, `0x4543A8`).
- **Teleporters per arena:** LA 2, Moscow 0, Paris 2, Amazonia 2, New York 2, Antarctica 2, Holland 2, Hong Kong 3.
  Moscow's case and levels above 8 go straight to the return (`0x452FB5`). To list every arena's numbers, run
  `terrain_cases.py EXE 0x453f8c 8 --first 1 --base 0x502ea0 --stride 40 --set ebx=0` (`EBX` is 0 at the dispatch).
- **The rest of the record**, from the PC code: `+0` active, `+1` human, `+4` timer, `+0x20` the car, `+0x24` a
  pointer to an object whose `+0xE8`..`+0xF0` receive the pad's position (not decoded; the reset leaves it alone).
- **`worldWarpStart` is `0x4543F8`.** `EAX` = teleporter, `EDX` = car, `BL` = human flag. OpenTM2 calls it with the
  same three arguments (`src/vplus/fixes.c:2806`).
  - It returns at once for Dark Tooth (type `0xF0`) at teleporter 0.
  - It finds the record at `0x502EA0 + 40 * n` and goes on only if that record and its pair's (`+2`) are inactive.
  - It sets `+4` = 0, `+0` = 1, `+1` = `BL` and `+0x20` = car.
  - Its 9 callers include Dark Tooth's two tests (F6, `0x4337B2`, `0x4337F5`).
- **What fires a teleporter.** The human car code first accepts only the object words `0x2B6`-`0x2B9` (694-697:
  `cmp eax, 0x2b6; jl` and `cmp eax, 0x2b9; jg` at `0x41985A`-`0x41986A`, on the word loaded at `0x4197D7`). It then
  passes the object number minus `0x2B6` as the teleporter (`0x4198E8`-`0x4198FB`: `sar eax, 0x10; mov edx, edi;
  sub eax, 0x2b6; call 0x4543f8`), so the index is 0 to 3. The trigger is the pad object, not the record (medium).
  OpenTM2's guide says the pads are objects 693-697 in the arena's DMD (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:50`); the PC accepts 694-697.
  `worldWarpStart` does not check the index (`lea edx, [eax*4]; add edx, eax; shl edx, 3; add edx, 0x502ea0`).
  Index 3 (object 697) would address `0x502F18`, past the three records: a pointer that 55 instructions in
  `0x455EB7`-`0x457070` load or store. Whether any arena's DMD holds object 697 was not checked.

### F10. The computer cars' teleporter exits (`aiWarpSetExitNode`)

The teleporter tick is `0x45450C`, called only at `0x459F1A`. For each active record it counts the timer up. At 10 it
moves the car to the destination and calls `worldSectionAt` there (`0x4545A6`). For a computer car (record `+1` = 0),
it then runs a level switch inline. The switch sets the point the car comes out at and the point it heads for, and
calls `0x432940`:

```
00454855  call 0x474508                   ; the level
0045485a  dec al
0045485c  mov ebx, ecx                    ; the car
0045485e  xor dl, dl                      ; no exit unless a case sets DL
00454860  cmp al, 7
00454862  ja 0x45461d                     ; levels 9 and above: no exit
00454868  and eax, 0xff
0045486d  jmp dword ptr cs:[eax*4 + 0x4544ec]
...
0045481b  mov eax, dword ptr [esp + 0xa]
0045481f  sar eax, 0x10                   ; which teleporter (0..2)
00454822  test eax, eax
00454824  jne 0x45483b
00454826  mov word ptr [ecx + 0x52c], 9    ; Holland, teleporter 0: heads for point 9
0045482f  mov dword ptr [ecx + 0x5bc], 0x2e ;                     comes out at point 46
00454839  jmp 0x45484e
0045483b  mov word ptr [ecx + 0x52c], 0x26 ; teleporters 1 and 2: heads for point 38
00454844  mov dword ptr [ecx + 0x5bc], 0x2f ;                    comes out at point 47
0045484e  mov dl, 1
00454850  jmp 0x45461d
...
0045461d  test dl, dl
0045461f  je 0x454628
00454621  mov eax, ebx
00454623  call 0x432940
```

OpenTM2's Holland line is `'warp1_exit = 46, 9', 'warp2_exit = 47, 38', 'warp3_exit = 47, 38'`
(`clone_arena.py:25`): "a computer car leaving it: the route point it comes out at, the one it heads for"
(`assets/mods/arenas/_TEMPLATE/GUIDE.txt:54`; `mod_arena.c:53`). The PC values are the same. Every arena's exits, as (comes out at, heads for):

| Arena | Teleporter 0 | Teleporter 1 | Teleporter 2 | Case |
|---|---|---|---|---|
| Los Angeles | 74, 53 | 74, 53 | 74, 53 | `0x454608` |
| Moscow | none | none | none | `0x45461D` |
| Paris | 86, 49 | 87, 88 | 87, 88 | `0x45474D` |
| Amazonia | 82, 55 | 61, 59 | 61, 59 | `0x454713` |
| New York | 0, 2 | 59, 60 | 59, 60 | `0x454787` |
| Antarctica | 67, 69 | 52, 51 | 52, 51 | `0x4546D9` |
| Holland | 46, 9 | 47, 38 | 47, 38 | `0x45481B` |
| Hong Kong | 79, 81 | 0, 11 | 66, 134 | `0x4547BD` |

- `0x432940` puts the car on its route. It takes a random link of the point at `+0x5BC` and calls
  `aiFollowRouteTarget` with it (`0x432993`), then with the point itself (`0x4329B7`). Its role matches OpenTM2's
  `aiPlaceOnRouteNode` (`docs/CUSTOM_BATTLE.md:103`); that name is a medium-confidence match.
- A standalone copy, `0x4548A0` (`EAX` = car, `EDX` = teleporter; table `0x454880`; `ret` at `0x454AA1`), holds the
  same values. Nothing in the file calls it or points to it (`xref.py`, `dataref.py`). It is `aiWarpSetExitNode`,
  inlined into the tick like the arena loaders of F2.
- OpenTM2 lists the exits and the health spot as the two per-level rules left from Holland that "need data, a decomp
  request" (`docs/ARENA_LOADING.md:15-17`; `mod_arena.c:311-329`). Both are in the PC exe (F10, F11).

### F11. The hidden health spot

In the human car tick:

```
004167e1  cmp byte ptr [ecx + 0x139], 0   ; already used this match?
004167e8  jne 0x4168d8
004167ee  cmp word ptr [ecx + 0x6ce], 0   ; must be 0 (likely the speed: OpenTM2 says the car must stop)
004167f6  jne 0x4168d8
004167fc  call 0x474508                   ; the level
00416801  dec al
00416803  cmp al, 0xb
00416805  ja 0x416896                     ; default: (10800, 2000)
0041680b  and eax, 0xff
00416810  jmp dword ptr cs:[eax*4 + 0x415ed0]
...
00416866  mov ebx, 0xffffe7c8             ; Holland: y = -6200
0041686b  mov esi, 0xfffffb70             ;          x = -1168
...
004168a0  lea eax, [esi + 0x40]           ; a 64 x 64 square
004168a3  mov edi, dword ptr [ecx + 0x6e4] ; car x
004168a9  lea edx, [ebx + 0x40]
004168ac  cmp esi, edi                    ; x <= car x <= x + 64
004168b4  mov eax, dword ptr [ecx + 0x6e8] ; car y
004168ba  cmp ebx, eax                    ; y <= car y <= y + 64
004168c2  mov eax, dword ptr [ecx + 0x170]
004168c8  mov byte ptr [ecx + 0x139], 1   ; used
004168cf  sar eax, 0x10                   ; the word at +0x172: armor (pilot 01)
004168d2  mov dword ptr [ecx + 0x1d8], eax ; health = armor
```

[Pilot 05](05-radar-views-hud.md) found the human car records (`0x898` bytes apart from `0x5030A8`), with x `+0x6E4`,
height `+0x6EC` and health `+0x1D8`. Armor `+0x172` is from [pilot 01](01-car-stats.md). Holland's corner equals
`clone_arena.py:25` and `assets/mods/arenas/_TEMPLATE/GUIDE.txt:63`. The other arenas' corners, read with
`terrain_cases.py EXE 0x415ed0 12 --first 1`:

| Arena | Corner (x, y) | Arena | Corner (x, y) |
|---|---|---|---|
| Los Angeles | 8104, 3464 | Holland | -1168, -6200 |
| Moscow | -2320, -984 | Hong Kong | -2720, 2656 |
| Paris | -2768, -3008 | Suicide Swamp | 800, -2672 |
| Amazonia | 168, 11760 | Cyburbia | 22624, 11584 |
| New York | 192, 800 | Roof Tops, level 9 and levels above 12 (the default) | 10800, 2000 |
| Antarctica | 14824, -2704 | | |

So the mod's lab levels get the default square at (10800, 2000).

### F12. Fall heights

```
0045c248  push ebx
0045c249  mov ebx, eax                    ; the car (DL = human)
0045c24b  call 0x474508
0045c250  sub al, 5
0045c252  cmp al, 7
0045c254  ja 0x45c293                     ; levels 1-4 and above 12: -8000
0045c25b  jmp dword ptr cs:[eax*4 + 0x45c228]
0045c263  mov eax, 0xffffe0c0             ; Hong Kong: -8000, but 0 for a human car
0045c268  test dl, dl                     ;   with z (+0x6EC) < 0 and y (+0x6E8) < -13920
...
0045c285  mov eax, 0xf00                  ; Antarctica: 3840
0045c28c  mov eax, 0x1770                 ; New York, Roof Tops: 6000
0045c293  mov eax, 0xffffe0c0             ; the others: -8000
...
0045c29a  mov eax, 0xfffffce0             ; -800
0045c29f  ret
0045c2a0  call 0x474508                   ; worldFallDeathZ
0045c2a5  cmp al, 8
0045c2a7  jb 0x45c2ab
0045c2a9  jbe 0x45c29a                    ; Hong Kong: -800
0045c2ab  mov eax, 0x50                   ; the others: 80
```

The human car tick uses them like this:

```
004165c5  cmp byte ptr [ecx + 0xb9], 0    ; falling already?
004165cc  jne 0x4165eb
004165ce  mov edx, 1                      ; human
004165d3  mov eax, ecx
004165d5  call 0x45c248                   ; the limit
004165da  cmp eax, dword ptr [ecx + 0x6ec]
004165e0  jle 0x416626
004165e2  mov byte ptr [ecx + 0xb9], 1    ; z below the limit: falling
004165e9  jmp 0x416626
004165eb  call 0xe18c00                   ; the death height (the mod's wrapper of 0x45C2A0)
004165f0  cmp eax, dword ptr [ecx + 0x6ec]
004165f6  jle 0x41660b
004165f8  call 0xe1dfc0                   ; the mod's test
004165fd  jne 0x41660b
004165ff  mov dword ptr [ecx + 0x1d8], 0xffffffff ; z below the death height: health -1
...
00416617  cmp eax, dword ptr [ecx + 0x6ec]
0041661d  jge 0x416626
0041661f  mov byte ptr [ecx + 0xb9], 0    ; z back above the limit: not falling
```

- **In effect**, a car on most arenas dies once it falls below -8000. On New York and Roof Tops a car is marked as
  falling below 6000 and dies below 80; on Antarctica, below 3840 and 80. OpenTM2 calls the two heights the ones "a car
  is lost and destroyed at" (`mod_arena.c:14`), with -8000 and 80 as its template's example (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:129-130`).
- **The computer tick** does the same with flag `+0x87`, z `+0x730` and health `+0x58C`, and the human flag 0
  (`0x4253CF`-`0x42542B`). It still calls `0x45C2A0` directly (`0x4253FA`).
- **The mod's changes.** `0xE18C00` calls `worldFallDeathZ` and takes 3000 off the result for the first human car
  (`0x5030A8`) when the mod's byte `0x1292405` is set. `0xE1DFC0` tests the car's first word and the mod's byte
  `0x129C001` before the health write: the write happens when the word is 0, or when it is 1 and the byte is set. The
  mod's `arenaSetup` hook `0xE19400` clears or sets that byte at each arena load (F2). The mod's own code calls both
  height functions too (`0x12A24B3`, `0x12A24D1`).
- Which function is the limit and which the death height follows OpenTM2's use: health -1 below `worldFallDeathZ`
  (`docs/CUSTOM_BATTLE.md:102`).

### F13. The short chase range

```
00429780  call 0x45b2f4                   ; mov al, byte ptr [0x50c2c4]
00429785  test al, al
00429787  jne 0x42978b
00429789  add esi, esi                    ; long chase: twice the distance
0042978b  cmp esi, 0x140                  ; clamp to 320..4800
...
004297a7  cmp esi, dword ptr [ebx + 0x28]
```

The original code writes the byte in 16 places: the 8 live cases of `arenaSetup` and 8 of its 11 standalone copies
(F2). The mod's lab case writes it too (`0xE1A00C`). There is one reader, the getter `0x45B2F4`, which is called only
at `0x429780`. The cases for levels 10-12 (`0x4578ED`-`0x457957`) do not write it, so Suicide Swamp, Cyburbia and
Roof Tops keep whatever the arena before them set. OpenTM2's mod loader always writes it (`mod_arena.c:249`).
OpenTM2's guide matches the effect: "1: computer cars chase from nearer (small arenas), 0: from farther (big ones)"
(`assets/mods/arenas/_TEMPLATE/GUIDE.txt:126`).

### F14. The TM2 PC mod's lab levels and the Paris switch

The mod hooks the switch (one of its four hooks in `arenaSetup`, F2): `0x457A23` jumps to `0xE1A840`, which ends with
`push 0xe1a700; ret`. Levels 9 and 13-20 go to the mod's own case:

```
00e1a700  mov al, byte ptr [esp]          ; the level
00e1a703  cmp al, 9
00e1a705  je 0xe1a70f
00e1a707  cmp al, 0xd                     ; 13..20
00e1a709  jb 0xe1a72c
00e1a70b  cmp al, 0x14
00e1a70d  ja 0xe1a72c
00e1a70f  push eax
00e1a710  call 0xe1a736                   ; the digit: '1' for 9, level - 11 for 13..20
00e1a715  mov byte ptr [0xe1a11a], al     ; patched into TERRAIN\LAB1.RMP, .GRP (0xE1A12B) and .PTS (0xE1A13C)
...
00e1a725  mov eax, 0xe1a000
00e1a72a  jmp eax
00e1a72c  dec al                          ; the other levels: the displaced code, then back to 0x457A2A
...
00e1a000  mov dl, 1
00e1a002  mov ebx, 0x50
00e1a007  mov eax, 0x8f
00e1a00c  mov byte ptr [0x50c2c4], dl     ; Holland's chase byte
00e1a012  mov edx, 0x6f
00e1a017  mov ecx, 1
00e1a01c  mov esi, 0x494d80
00e1a021  call esi                        ; Holland's sky
00e1a023  call 0xe1a0a3                   ; PTS: count 58, Holland's start list (call 0x43c824), 0xD20 bytes
00e1a028  call 0xe1a075                   ; GRP: count 7, 0x1794 bytes
00e1a02d  call 0xe1a03f                   ; RMP: count 8, extra 0, 0x189C bytes
00e1a032  mov dword ptr [0x502f7c], ecx
00e1a038  mov esi, 0x4577b8               ; the retail tail
00e1a03d  jmp esi
```

- **The names follow.** `0xE1A742` gives `LABn` to the eight stem functions of F4 (so `LEVELDB\LABn.DPC` and `.TPC`).
  `0xE1A75D` gives "Lab n : Test" and `0xE1A778` gives "Lab n". All three test the level at `0xE1A793`.
- **Only the files, names, sky, chase byte and start list follow Holland.** OpenTM2's mod arena also plays as a spare
  level number with its own files, but OpenTM2's `gameGetLevel` answers 7 (Holland) for it, so every per-level rule
  and AI formula takes Holland's (`src/mods/mod_arena.c:8-10`; `docs/ARENA_LOADING.md:15-17`). The TM2 PC mod does not
  wrap the level getter: `0x474508` is still `mov al, byte ptr [0x624ec7]; ret`, and 89 sites in the original code
  call it directly. The per-level switches `0x453FAC` (F9), `0x454855` (F10), `0x4167FC` (F11), `0x45C248`
  and `0x45C2A0` (F12) hold no mod hook (`modjumps.py`), and the level-event switch `0x46C87E` has no case above 7
  (F15). So a lab level gets:
  - no teleporter setup: the reset runs, then `worldWarpsSetup` returns, so the records stay inactive with the
    previous arena's places (F9);
  - no computer-car exits (F10);
  - the default health spot (10800, 2000) (F11);
  - the default fall heights, -8000 and 80, which are also Holland's (F12);
  - no level events (F15);
  - the level-based AI formulas computed with 9 to 20 ([pilot 02](02-ai-and-difficulty.md)).

  OpenTM2 also reads the counts, sky and start list from `arena.ini` (`mod_arena.c:7,12-15`); here they are fixed in
  the mod's code.
- **The Paris switch.** `0xE16142` tests `cmp byte ptr [0xe127c4], 3` and `cmp byte ptr [0x624ea8], 1` (the mod's
  mode byte and the settings' mode). When both hold, the three Paris loaders load `TERRAIN4\PARIS.*` instead of
  `TERRAIN\PARIS.*`, with the retail counts.
- **The hook at `0xE1A840`** also sets four of the mod's variables. When the mod's mode byte is not 3 and the level's
  entry in a table at `0xE1A8AC` is not 0 (levels up to 20), it stores the entry minus 1 at `0x1292348` and sets three
  flags (`0x1292340`, `0x1292344`, `0x1292380`) to 1. Otherwise it clears the flags if they were set. The table's
  entries are non-zero for levels 1-8 and 10-12 only (for example 52501 for Holland), so on a lab level the hook only
  clears the flags. What the values mean was not studied.

### F15. The level events, and leads

- **The level events (high).** A level switch inside `0x46C6FC` (which the mod calls at `0x12AC400`) runs the event
  functions of five arenas, each through a mod wrapper that returns at once unless `[0x510DC4]` (a menu and game-state
  word known from the owner's test kit) is 0:

  ```
  0046c87e  call 0x474508                   ; the level
  0046c883  dec al
  0046c885  cmp al, 6
  0046c887  ja 0x46c8c1                     ; level 0 and levels above 7: no event
  0046c889  and eax, 0xff
  0046c88e  jmp dword ptr cs:[eax*4 + 0x46c6e0]
  0046c896  call 0xe12d50                   ; Moscow: 0x410DF4
  0046c89b  call 0xe12d60                   ;         and 0x411B48
  0046c8a0  jmp 0x46c8c1
  0046c8a2  call 0xe12d70                   ; LA: 0x4116B0
  0046c8a7  call 0xe12d80                   ;     and 0x47259C
  0046c8ac  jmp 0x46c8c1
  0046c8ae  call 0xe12d90                   ; New York: 0x4727A8
  0046c8b3  jmp 0x46c8c1
  0046c8b5  call 0xe12da0                   ; Holland: 0x472B74
  0046c8ba  jmp 0x46c8c1
  0046c8bc  call 0xe12db0                   ; Paris: 0x411FCC
  0046c8c1  call 0xe12e20                   ; Amazonia and Antarctica come straight here
  ...
  00e12da0  cmp dword ptr [0x510dc4], 0     ; Holland's wrapper; the other six are alike
  00e12da7  jne 0xe12dae                    ; (0xE12DAE: ret)
  00e12da9  jmp 0x472b74
  ```

  - The table at `0x46C6E0` holds LA `0x46C8A2`, Moscow `0x46C896`, Paris `0x46C8BC`, Amazonia `0x46C8C1`, New York
    `0x46C8AE`, Antarctica `0x46C8C1` and Holland `0x46C8B5`. Each event function is reached only through its
    wrapper (`xref.py`, `dataref.py`).
  - Why this matches the PS1: OpenTM2 names the level events "LA's quakes, Moscow's bridges, Paris's tower..." and says
    they read their own levels and never start on a mod arena (`src/mods/mod_arena.c:10`). Here LA and Moscow have
    two functions each, and Paris's holds the tower's route patch (next item). The mod's lab levels get no event
    either (F14).
  - Holland's function writes the ground bytes ("Ground bytes" below). The LA, Moscow and New York functions were not
    studied.
- **The Eiffel Tower's route patch.** OpenTM2 lists "the Eiffel Tower (and its AI route patch)" among the
  destructibles (`docs/CUSTOM_BATTLE.md:72-73`), and "Paris's tower" among the level events (`mod_arena.c:10`).
  - `0x4325A8` sets the surface range of sections 13 and 15 to 54..66 (`GRP+0x174A`/`+0x176D`).
  - `0x4325C8` sets the link count of route points 90, 92, 93, 95, 100, 104 and 106 to 2.
  - `0x4325A8` is called at `0x4120FE` and `0x4325C8` right after it, at `0x412103`, once a word at `0x4F0908` passes
    `0x444` (`0x4120C8`-`0x4120DB`). Both calls sit in `0x411FCC`, Paris's level event above, so they run on Paris
    only.
  - `0x4325C8` is also called at `0x459612` and `0x45A390`, each after `call 0x474508; cmp al, 3` and a test that
    `0x50C2B4` is below 3.

  Lead (medium): the tower's fall changes the surfaces and the route.
- **A Hong Kong route patch for Dark Tooth.** `0x457CBC` calls `0x4325F8` on level 8 when the first computer car's
  type is `0xF0` (`cmp word ptr [0xe2113c], 0xf0`, which is AI record 0 `+0x30`). `0x4325F8` rewrites route data in
  place:
  - the link counts and links of about a dozen points;
  - points 84-95, each moved to x = -4800 or 4800 with one link (84-86 to point 4, 87-89 to 9, 90-92 to 11, 93-95
    to 2; the loops at `0x4326BF`-`0x43275B`);
  - section 24's rows in the next-point, next-section and link tables (`0x43275D`-`0x4327F0`).

  The number 24 also appears in `0x42C3E0`'s Hong Kong remap (below). Dark Tooth's teleporter-1 test only stores 24
  in a local that is overwritten before use (F6), so that shared number is at most a hint. No OpenTM2 counterpart was
  found.
- **Hong Kong's section rules.**
  - `0x42C3E0` finds the route point nearest a car (by |dx| + |dy| + |dz|) among the points in the car's section
    (`+0xC6` for a human car, `+0x45E` for a computer car). For a computer car on Hong Kong, sections 4-7 count as
    section 24 (`call 0x474508; cmp al, 8` and `mov dword ptr [esp + 8], 0x18` at `0x42C414`-`0x42C42B`). A human
    car (`DL` set) jumps past that test (`0x42C3FF jmp 0x42c433`), so human cars are not remapped.
  - `0x45C2B4` returns 2 on Hong Kong for sections 4-11, 14-15 and 17-18, and 0 otherwise. `0x45C300` tests the
    same ranges on any level.
  - With that 2, `0x42B256`-`0x42B289` tests the last two surfaces of the list (count - 2 and count - 1).
- **Surfaces that move.** `0x43B440` rewrites surface record count - 1 - n at run time, from object n of a list whose
  pointer is at `0x502F18` (records of 56 bytes). It is called at `0x456F66` and `0x457092`, and `0x43B4B0` (called at
  `0x456FE3`) returns the same index, count - 1 - n:

  ```
  0043b444  mov edx, dword ptr [0x4fb174]        ; the surface count
  0043b44a  dec edx
  0043b44b  sub edx, eax                         ; count - 1 - n
  0043b44d  mov eax, ecx
  0043b44f  call 0x48b624                        ; sine of the angle in ECX
  ...
  0043b45f  mov word ptr [edx*4 + 0x4fb184], di  ; +0x08 (EDX = 7 x the index here)
  0043b467  call 0x48b690                        ; cosine
  0043b46c  mov word ptr [edx*4 + 0x4fb186], ax  ; +0x0A
  0043b476  mov dword ptr [edx*4 + 0x4fb190], eax ; +0x14: x
  0043b480  mov dword ptr [edx*4 + 0x4fb194], eax ; +0x18: y
  0043b48b  mov word ptr [edx*4 + 0x4fb188], ax  ; +0x0C and +0x0E: the object's z
  0043b49b  mov word ptr [edx*4 + 0x4fb18c], bx  ; +0x10 and +0x12: BX
  ```

  Lead (medium): the last surfaces of an RMP are slots for moving objects, and the RMP "extra", which the PC stores
  but never reads (F1), counts them. Hong Kong is the only arena with an extra (2), and on Hong Kong `0x42B256` tests
  exactly the last two surfaces.
- **Section floors that change in play.** `0x45548E`-`0x455535` sets the floor of a section (`GRP+0x14` + 12n) to -1
  and calls `0x42F850(n, -80)`. For some sections it does the same for their neighbours: 6 to 7 and 8, 13 to 14, 19
  to 20, 22 to 23, and 26 to 27. Sections above 24 exist only on Antarctica (35 sections, F1). Only Antarctica's
  `arenaSetup` case (and its unused copy) calls `0x455014` after its loaders (`0x45782A`, `0x457B0E`). That function
  walks a table of 35 records of 36 bytes at `0x5029A0`, up to the count `[0x502E80]`, and the floor-change code uses
  the same table and count (`0x455417`-`0x455449`). Lead (medium): Antarctica's collapsing ice
  (`docs/CUSTOM_BATTLE.md:71`).
- **Ground bytes.** The function at `0x472B74` writes the ground bytes of sections 1 and 3 (`0x4FDC77`, `0x4FDC79`;
  four writes, at least three of them 0), in one of two loops chosen by `0x45C338` (2 or 4, or another value). It is
  Holland's level event (reached only through the wrapper `0xE12DA0`, above), so it runs on Holland only.
- **A Holland flag.** Holland's case writes 1 to `0x502F7C`, and so do its copy and the mod's lab case. The shared tail
  writes 0 there again before `worldWarpsSetup`, and the two calls in between do not read it. Another function clears
  it too (`0x457477`). The only reader, the getter `0x45B2FC`, is used by the AI chase test at `0x4296F6`
  (`mov esi, 0xc80` when set). So the read always sees 0. It is a retail quirk to compare with the PS1's
  `arenaLoadHolland` (`docs/ARENA_LOADING.md:13`).

## Not found / open

- **King of the Hill spots:** none in the game. OpenTM2 chose its own from each arena's route points
  (`src/vplus/hill_spots.c:1-5`), so there is nothing to find in the exe. `terrain_dump.py` lists the route points to
  choose from.
- **The teleporter height:** 544 on the PC against 520 in `clone_arena.py:24`. Either the port changed it, or
  OpenTM2's script has a slip. Settling it needs the decomp or a PS1 memory read.
- **The start count:** the PC sets the count byte per arena (8 to 15). OpenTM2's mod loader writes 15 "as every
  arena's" (`mod_arena.c:254`). Compare with the PS1 loaders.
- **Run-time checks:** no check of the route point, section or link counts was found in the loaders,
  `worldSectionAt` or the route walk. Not every reader of the route points was read.
- **The two name switches at `0x4762A5` and `0x476889`:** which screens use them, and whether they name the next
  arena, as the level + 1 index suggests (F4).
- **Not decoded:**
  - the GRP header (no direct read), the follow byte, the ground byte's values, and the link table's use beyond
    `0x433678`;
  - the RMP heights beyond type 2's interpolation (`0x42C098`), and the purpose of the RMP "extra" (stored, never
    read; F15 has a lead);
  - the objects of the list at `0x502F18` that move the last surfaces (F15);
  - the teleporter record's `+0x24` pointer, and the word at human car `+0x6CE`;
  - the LA, Moscow and New York level events (F15);
  - the mod's per-level table at `0xE1A8AC`, and its `arenaSetup` hooks `0xE1E980` and `0x12AF6A0` (F2).
- **The scratch buffer:** whether the mod's file reader (`0xE10B48`) clears the scratch buffer before it reads was not
  checked. It matters for files shorter than the copy.
- **The `DGROUP` name slots:** the three 14-byte slots now hold the mod's lab names (F4). Whether they held "UNKNOWN
  LEVEL", "It's a Secret" and "Unknown Level" needs a stock exe.
- **The PC files themselves:** no game files were used, so it was not checked whether the PC's `TERRAIN` files equal
  the PS1's byte for byte. `terrain_dump.py` has not been run on real files.
- **The stock exe:** everything here was found in the x97n test-kit exe. The original code keeps its layout there,
  but each address should be rechecked on a stock 1997 exe, including the level-9 entry of the switch table (F2; it
  has no effect on play).

## What this means for the roadmap

- **N17, prototype test levels.**
  - **The level swap exists.** The TM2 PC mod already has a level swap. Level 9 (`LAB1`) and levels 13-20
    (`LAB2`-`LAB9`) load their own `TERRAIN\LABn.*` and `LEVELDB\LABn.*` files through a copy of Holland's loader
    (F14). Only the files, names, sky, chase byte and start list follow Holland; every other per-level rule sees the
    raw level (below).
  - **The counts.** The mod's code holds 58 route points (`0xE1A0AE`), 7 sections (`0xE1A080`) and 8 surfaces
    (`0xE1A04A`).
    - The section count does not matter: the game never reads it, and uses the count byte inside the GRP (F1, F5). A
      lab GRP can have any number of sections up to 35 if its byte at `+0x1790` is right.
    - The route point count and the surface count are read. A prototype must match 58 and 8, or the mod must take
      them from the files or a config, as OpenTM2's `arena.ini` does.
  - **The start list** is Holland's (points 0-47). So those 15 point numbers must be safe places on a lab route, and a
    route whose count comes from its file needs at least 48 points.
  - **Pad every file to its full size** (3360, 6036 and 6300 bytes). The loaders always copy the full size out of a
    shared scratch buffer. Unless the reader clears that buffer (not checked), a short file leaves old bytes in the
    tail. OpenTM2 clears its buffers first (`mod_arena.c:257,261,265`).
  - **What a lab level inherits:**
    - no teleporter records (F9). The reset leaves the previous arena's pads, landings and pairs in place, so a lab
      DMD with pad objects would send cars to the landings of the arena played before (OpenTM2 warns of this,
      `mod_arena.c:334-335`);
    - no computer-car exits (F10);
    - the default health spot at (10800, 2000) (F11);
    - the default fall heights, -8000 and 80, which are also Holland's (F12);
    - no level events (F15);
    - Holland's chase byte (F13);
    - the raw level number in every other per-level switch, because the level getter `0x474508` is not wrapped. The
      AI formulas that grow with the level number are in [pilot 02](02-ai-and-difficulty.md) (its F5 and F7);
      OpenTM2 makes its mod arena answer Holland's number for this reason (`src/mods/mod_arena.c:8-10`;
      `docs/ARENA_LOADING.md:81-84`).
  - **A level-getter wrapper** like OpenTM2's would answer 7 to every caller of `0x474508` (89 sites in the original
    code, 4 in the mod's): the health spot, the computer-car exits, the fall heights, the level events and the AI
    formulas would follow Holland. File names, level names and the loader would keep the lab number: none of them calls
    the getter. They read the level byte `0x624EC7` directly, take it from settings `+0x1F`, or get it from their
    callers (F2, F4). Two catches (inference):
    `worldWarpsSetup` takes the level from `arenaSetup`'s own argument (`0x4577C2`-`0x4577D1`), so the teleporters
    would still need a patch of their own; and Holland's level event (`0x472B74`, the ground bytes of sections 1 and
    3) would then run on lab levels too.
  - **Names.** The mod's name functions cover the stems, the long names and the short names. The two other name
    switches fall back to the `DGROUP` slot that now reads "Lab 1 : Test" (F4).
  - **Route tools.** OpenTM2's route generators (`tools/routes/cyburbia.py:1-4`, `roof_tops.py:3`) write route points
    and GRP tables in the layout the PC reads (F8), as C arrays for the port. The walk they simulate is the PC's walk
    for moods 0 and 1 without the has-drop filter (F6); Cyburbia's generated sections have the has-drop byte 0
    (`cyburbia.py:453`). So their trip check carries over for those moods: "every one of the 16,002 point-to-point
    trips arrives" (`docs/SECRET_ROUTES.md:47-48`). Moods 2 and 3 are not covered.
- **N18, the level structure study.**
  - F1 gives every arena's counts, starts, sky and chase byte. F9 to F12 give the teleporters, the computer-car exits,
    the health squares and the fall heights, and F15 the level events.
  - Run `terrain_dump.py` on the owner's PC `TERRAIN` folder, with `--points` and `--surfaces` from F1, to list each
    arena's sections, route graph and tables. Keep the output local.
  - The in-game reads below confirm the loaded copies.
- **D1, the tunnel road seam.** The TERRAIN data feed the ground height, the sections and the computer cars.
  - Every relocated reference to the three buffers in the original code sits in one of these places
    (`ai_relocrefs.py`):
    - the AI and world code at `0x423000`-`0x437FFF`;
    - the loaders, and near them `0x43B08F` (a read of the start count) and the run-time surface writer `0x43B440`
      (8 RMP references, `0x43B463`-`0x43B4A7`; F15);
    - `0x455000`-`0x455FFF`: section boxes, widths, lengths and floors (`0x4551D6`-`0x455217`,
      `0x455783`-`0x4557C6`, `0x4559EF`-`0x455CDB`, and the floor changes of F15);
    - Holland's level event `0x472B74` (ground bytes, F15).

    No other code reads them directly.
  - So pilot 07's candidate "T-junctions in the level data itself" points to the arena's drawn meshes (DMD), not to
    these files (inference).
  - If a fix must be limited to tunnels, `worldSectionAt` (`0x42CBA8`) can tell which section a point is in (lead).
- **TM1, Jet Moto and Warhawk content (roadmap item F5).**
  - Suicide Swamp, Cyburbia and Roof Tops load through the same switch, with 8, 10 and 9 route points and 2, 2 and 14
    sections (F1).
  - OpenTM2's replacement routes for Cyburbia and Roof Tops could ship as PC `TERRAIN` files of the same layout. Their
    route point count, surface count and start list are code constants (the loaders at `0x43CB48`, `0x43CCC0`,
    `0x43B868` and `0x43B8D0`), so a patch must change those too. The section count is read from the file.
  - These arenas get no chase byte (F13), no teleporters (F9), no computer-car exits (F10) and no level events (F15).
  - OpenTM2 found that the shipped secret-arena PTS files carry section byte 6 in every point
    (`src/vplus/secret_routes.c:5-6`). `terrain_dump.py`'s section check reports exactly that kind of mismatch.

## Next steps

All in-game steps are reads with the owner's scripted kit. None writes to game memory.

- [ ] On each arena, read:
  - the level byte `0x624EC7`;
  - the counts `0x4FE1B0`, `0x4FE1AC`, `0x4FB174` and `0x4FB178`;
  - the start list `0x4FE1B4` (15 x s16), the used bytes `0x4FE1D2` (15 bytes) and the count `0x4FE1E1`.

  Compare them with the table in F1.
- [ ] Read the sky `0xA03B64`, `0xA03B68`, `0xA03B6C` and the chase byte `0x50C2C4` on each arena. Then play Suicide
  Swamp right after Los Angeles, and again right after Holland: the chase byte should be 0, then 1 (F13).
- [ ] On Holland, read the teleporter records `0x502EA0` (120 bytes). Expect 544 at `+0x1C` of records 0 and 1 (F9).
  If a PS1 memory read is possible, settle 544 against 520.
- [ ] On Holland, watch a computer car go through a teleporter. Read its AI record (`0x880` bytes apart from
  `0xE2110C`): expect `+0x5BC` = 46 and `+0x52C` = 9 after teleporter 0, or 47 and 38 after teleporter 1 (F10).
- [ ] Read the loaded route points `0x4FE1E4` (count x 24 bytes), the GRP `0x4FCA18` (6036 bytes) and the RMP
  `0x4FB17C` (6300 bytes) into local files. Compare them with the owner's `TERRAIN` files byte for byte. Keep the
  dumps local; never commit them.
- [ ] Run `terrain_dump.py` on the owner's PC `TERRAIN` folder, all 11 stems, with the counts from F1. Record only the
  counts and the problems it reports. Fix the reader if anything disagrees with the in-game reads.
- [ ] For each computer car, read these fields over a few seconds: `+0x456`, `+0x458` and `+0x45A` (previous, current
  and next route point), `+0x464` (repeat count) and `+0x470` (lane). The next point should always be one of the
  current point's links.
- [ ] For human car 0 (`0x5030A8`), read x `+0x6E4`, y `+0x6E8`, z `+0x6EC`, health `+0x1D8` and the flag `+0x139`.
  Stop inside Holland's square (x -1168..-1104, y -6200..-6136): health should return to the armor value once (F11).
  Read `+0x6CE` too, to see what it holds when the car stops.
- [ ] On New York, read z `+0x6EC` and the falling flag `+0xB9` while driving off a roof (limit 6000, death height 80)
  (F12).
- [ ] On Hong Kong with Dark Tooth as the first computer car, read route points 84-95 (x should be -4800 or 4800, with
  one link each) to confirm the patch of F15.
- [ ] On Paris, read the word `0x4F0908` and the link-count bytes (`0x4FE1E4 + 24 x point + 0x16`) of route points 90,
  92, 93, 95, 100, 104 and 106 before and after the tower falls. Expect the counts to become 2 once the word passes
  `0x444` (F15).
- [ ] On Hong Kong, read the surface count `0x4FB174` and the last two surface records (`0x4FB17C + 28 x (count - 2)`,
  56 bytes) for a few seconds. If their x and y (`+0x14`, `+0x18`) change, they are the moving surfaces of F15.
- [ ] On a lab level (9 or 13-20), read the teleporter records `0x502EA0` (120 bytes): the active bytes (`+0`) should
  stay 0, with the previous arena's places still in the records (F9, F14).
- [ ] Recheck the addresses on a stock 1997 exe:
  - the strings at `0x4E0440`-`0x4E0672`, the loaders, `arenaSetup` and its table entry for level 9;
  - the name functions and the three 14-byte name slots (F4).
- [ ] N17: write a generator for a flat test route on Holland's ground in the layout of F8. Use 58 points and 8
  surfaces, or make the mod's counts data-driven first. Check it with `terrain_dump.py`, then load it as `LAB1`.
- [ ] Add F1-F15 to the address map in the [Rosetta README](README.md).
