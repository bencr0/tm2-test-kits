# Pilot 04: levels, routes and TERRAIN files in the 1997 PC exe

**Verdict: the PC exe handles levels the PlayStation way, so OpenTM2's level formats, limits and route tools apply
to the PC game. It loads the same `TERRAIN\<stem>.PTS/.GRP/.RMP` files for the same 11 arenas, through one level
switch whose default is Holland (`0x4576A8`). Each arena's loader holds its counts in code and copies a fixed 3360,
6036 or 6300 bytes into fixed buffers. The section lookup (`0x42CBA8`) and the computer cars' route walk (`0x4334C8`)
match OpenTM2's replicas line for line: the same 24-byte route points, the same 35 x 35 section tables and the same
link rule. Holland, the arena OpenTM2 gives full numbers for, matches in every value checked (58 route points, the
same 15 start points, 7 sections, 8 surfaces, the sky colour, the hidden health spot and both teleporters), except
one height: the teleporters' destination height is 544 on the PC and 520 in OpenTM2. The PC exe also holds every
arena's teleporters, health-spot square and fall heights in code. The TM2 PC mod already builds on this design: its
lab levels (level 9 and levels 13-20) load `TERRAIN\LABn.*` files with Holland's settings, so a prototype level
(N17) can be tried by dropping in files. A reader for the files (`terrain_dump.py`) is ready, but it is untested on
real game files.**

This was a desk check made on 2026-12-06, the fourth Rosetta pilot. The exe was disassembled, never run, and nothing
was patched. OpenTM2's source was read as data; nothing from it was built or run. The in-game checks are listed
under [Next steps](#next-steps).

## What was examined

| Item | Value |
|---|---|
| File | the x97n test-kit exe, `TM2_V148x97n_windowed.exe` (MD5 `c4128b3ae5cd3172788f9174036a1f13`, SHA-256 `5e27c415c2060b47558c5ab6551c8df73f6ff1fa84afb4000bd9511d922d0e9d`) |
| Build | PE timestamp 1997-10-31; Watcom sections `BEGTEXT` (code, `0x410000`), `DGROUP` (data, `0x4E0000`), `.bss` (`0x4F0000`); the mod's sections `.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code` `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000` |
| Code read | the TERRAIN loaders `0x43B4C0`-`0x43CD5F`; `arenaSetup` `0x4576A8`-`0x457C5C`; the level name builders `0x47451C`-`0x475520`; `worldSectionAt` `0x42CBA8`-`0x42CE29`; the surface test `0x42B9A8` and the ground code near `0x42C2E0`; the route walk `0x4334C8`-`0x433B94`; the teleporters `0x453F8C`-`0x4544E7`; the human car tick near `0x4165C5`-`0x4168E1`; the computer car tick near `0x4253B1`-`0x42542B`; the fall heights `0x45C228`-`0x45C2B0`; the AI chase test `0x4296C5`-`0x4297B0`; the mod's hooks `0xE16100`-`0xE1617F`, `0xE1A000`-`0xE1A8A9` |
| Method | Static only, with Python, `pefile` and `capstone`: a linear listing of `BEGTEXT`; the base relocations as an exact index of the references to each buffer and count; register tracking through each loader and switch case ([`terrain_loaders.py`](tools/terrain_loaders.py), [`terrain_cases.py`](tools/terrain_cases.py)) |
| OpenTM2 v1.1.11 (MIT licence), read as data | `docs/ARENA_LOADING.md:13-17,41-53,59,74-80`; `src/mods/mod_arena.c:1-14,28-44,245-262,296-309,334-356`; `tools/mods/clone_arena.py:15-25`; `tools/routes/roof_tops_grp.py:5-70`; `tools/routes/cyburbia.py:15-16,236-237,258-291`; `tools/routes/roof_tops.py:7,180`; `docs/SECRET_ROUTES.md:12-16,35-45`; `src/vplus/secret_routes.c:1-6`; `assets/mods/arenas/_TEMPLATE/GUIDE.txt:44,50-65,82,90,126-131`; `tools/asset_check/hd_audit.c:93-97`; `src/ui/options.c:494-496`; `docs/CUSTOM_BATTLE.md:73,102`; `src/vplus/hill_spots.c:1-5`; `src/vplus/fixes.c:2806` |
| Searched for | the strings `TERRAIN<digits>\<stem>.PTS/.GRP/.RMP` (39 found); the copy sizes `0xD20`, `0x1794`, `0x189C`; Holland's teleporter and health-spot numbers as immediates (4800, 4600, 24, 4072, 3960, 520, 4752, -4960, 4112, -4160, -1168, -6200); the fall heights -8000 and 80; every relocated reference into the GRP buffer, the route-point buffer and the start list; every caller of the level getter `0x474508` that dispatches through a jump table |

## Findings

| Id | PS1 fact (OpenTM2 source) | PC exe location | Evidence summary | Confidence |
|---|---|---|---|---|
| F1 | Each arena's loader loads `TERRAIN\X.PTS`, `X.GRP` (6036 bytes) and `X.RMP` (6300 bytes) and holds the counts in code (`docs/ARENA_LOADING.md:49-53`); the buffers and counts (`src/mods/mod_arena.c:29-36,42-44`) | 33 loaders `0x43B4C0`-`0x43CCC0` (11 stems x 3); buffers PTS `0x4FE1E4`, GRP `0x4FCA18`, RMP `0x4FB17C`; counts `0x4FE1B0`, `0x4FE1AC`, `0x4FB174`, extra `0x4FB178` | Each loader stores its counts as immediates, builds the name (`0x499408`), reads the file into a scratch buffer (`0x498D18`, pointer `[0xA3A5C8]`) and copies exactly `ECX` = `0xD20`, `0x1794` or `0x189C` bytes. Holland: 58, 7 and 8 (`tools/mods/clone_arena.py:18-20`); Hong Kong's extra is 2 (`mod_arena.c:36`) | high |
| F2 | `arenaSetup`: a level switch whose default is Holland; each loader sets the sky colour and the short chase range, then loads the PTS, GRP and RMP (`docs/ARENA_LOADING.md:49-52`; `src/vplus/secret_routes.c:3`) | `0x4576A8` (`AL` = level; one caller `0x475B08`); table `0x457678`; default `0x45795C`; shared tail `0x4577B8`; `viewSetBgColor` `0x494D80` | `dec al; cmp al, 0xB` (moved into the mod's hook) and `ja 0x45795c`: level 0 and levels above 12 run Holland's case. Each case calls `0x494D80(r, g, b)`, then the PTS, GRP and RMP loaders, in that order. Holland's sky (143, 111, 80) equals `clone_arena.py:18` | high |
| F3 | The start list: 15 s16 route points, 15 used bytes, then the count (`src/mods/mod_arena.c:31`); Holland's 15 points (`clone_arena.py:19`) | `0x4FE1B4` (s16[15]), `0x4FE1D2` (u8[15]), count `0x4FE1E1`; the clear loop in `0x43C824` | The count is at list `+0x2D`, as on the PS1. Holland's stores give 0, 2, 13, 15, 17, 19, 21, 25, 27, 30, 34, 43, 45, 46, 47: OpenTM2's list exactly. The count byte differs per arena (8 to 15) | high |
| F4 | The level file stems, with "UNKNOWN LEVEL" for other numbers (`docs/ARENA_LOADING.md:59`); PS1 `TMS\<stem>.TMS` = PC `LEVELDB\<stem>.TPC` (`tools/asset_check/hd_audit.c:93-97`); levels 1-8 and 10-12 (`src/ui/options.c:494-496`) | `.DPC` builder `0x47454C` (table `0x47451C`), `.TPC` builder `0x47460C` (table `0x4745DC`), six more builders and two display-name functions up to `0x475520` | `LEVELDB\` + FREEWAY, DISH, PARIS, ISLANDS, ROOF, GLACIER, DEN, HKONG, (9: default), SWAMP, BURB, SROOF + `.DPC` or `.TPC`. The default case of all ten functions now calls the mod (`0xE1A742`, `0xE1A75D`, `0xE1A778`) | high |
| F5 | `worldSectionAt`, replicated line for line by OpenTM2 (`tools/routes/roof_tops_grp.py:22-56`) | `0x42CBA8` (`EAX` x, `EDX` y, `EBX` z); 14 callers plus the mod's `0x12AE5BB` | `add ebx, 0x50` (z + 80); the count byte `GRP+0x1790`; rotation by sin and cos with division by 4096 toward zero; shapes 0, 1 and 2 with the same divisions; the first box whose floor is below wins; no box gives count - 1 | high |
| F6 | The computer cars' route walk, `aiFollowRouteTarget` with `aiPickLinkNode` (`tools/routes/cyburbia.py:258-291`; `docs/SECRET_ROUTES.md:41-45`); Dark Tooth's teleport at point 0 (`cyburbia.py:236-237`) | `0x4334C8` (10 callers plus the mod's `jmp` at `0xE17AF4`) | A `35 * section` index into `GRP+0x354` (next point) and `GRP+0x81D` (next section); the exit-point rule with the bit from `0x4931F4`; the nearest link, with +80 on the previous point while repeats < 3; the has-drop filter `GRP+0x1218`; Dark Tooth (`0xF0`) teleports at point 0 | high |
| F7 | The limits: 140 route points, 35 sections, 225 surfaces, 15 start points, 3 teleporters, 4 links (`src/mods/mod_arena.c:12-14,29-38`; `GUIDE.txt:44,90`) | the copies and layouts of F1, F3 and F9; the route-point layout | Fixed copies `0xD20` = 140 x 24 and `0x189C` = 225 x 28; GRP arrays of 35; Hong Kong uses all 140 points and Antarctica all 35 sections; the link loops stop at the count byte `+0x16` with no clamp to 4 | high (sizes); medium (no run-time checks) |
| F8 | The file formats (`tools/routes/roof_tops_grp.py:5-13,57-70`; `tools/routes/cyburbia.py:15-16`) | a read site for each field (tables in [F8](#f8-the-terrain-file-formats-field-by-field)) | Every PTS field, 18 of the 19 GRP fields and the RMP stride and fields are read at OpenTM2's offsets. The GRP's first 12 bytes are never read. A type-2 surface reads its fields as a radius range and an angle range (a PC observation) | high |
| F9 | Teleporters: `worldWarpsSetup(level)` fills 3 records of 40 bytes and resets only part of each (`src/mods/mod_arena.c:11,38,334-356`); Holland's two (`clone_arena.py:24`) | `0x453FAC` (`EAX` = level; called from the tail at `0x4577D1`); records `0x502EA0`; `worldWarpStart` `0x4543F8` | The reset clears only `+0`, `+4` and `+0x20`. Holland: (4800, 4600, 24) to (4072, 3960, 544) and (4752, -4960, 24) to (4112, -4160, 544), pair bytes 2 and 2. All equal OpenTM2 except the destination height, 544 against 520. Moscow and levels 9-12 have none | high |
| F10 | The hidden health spot: a 64 x 64 square; a player's car that stops in it gets its health back once a match; Holland's corner is (-1168, -6200) (`GUIDE.txt:61-65`; `clone_arena.py:25`; `docs/ARENA_LOADING.md:16`) | the human car tick `0x4167E1`-`0x4168D2`; table `0x415ED0` | Skipped if car `+0x139` is set or the word `+0x6CE` is not 0; the corner comes from a level switch (`ESI` x, `EBX` y); Holland's is -1168, -6200; then health `+0x1D8` = armor (`+0x172`) and `+0x139` = 1 | high |
| F11 | `worldFallLimitZ(car, human)` and `worldFallDeathZ`; below the death height the car's health is set to -1 (`src/mods/mod_arena.c:296-309`; `docs/CUSTOM_BATTLE.md:102`; `GUIDE.txt:129-130`) | `0x45C248` (table `0x45C228`) and `0x45C2A0`; human tick `0x4165C5`-`0x416626`; computer tick `0x4253DE`-`0x42542B` | The limit is -8000 on most arenas, 6000 on New York and Roof Tops, 3840 on Antarctica and 0 for a human car in one Hong Kong zone. The death height is 80, or -800 on Hong Kong. Health `+0x1D8` (human) or `+0x58C` (computer) is set to -1 | high (code); medium (names) |
| F12 | The short chase range (`src/mods/mod_arena.c:37,249`; `GUIDE.txt:126`) | byte `0x50C2C4`; getter `0x45B2F4`; AI use at `0x429780` | Written only by `arenaSetup`: 1 on Paris, Amazonia, New York, Holland and Hong Kong, 0 on LA, Moscow and Antarctica, and not written on levels 10-12, which keep the previous arena's value. With 0, the chase distance doubles before the clamp to 320..4800 | high |
| F13 | (The TM2 PC mod's own; OpenTM2's equivalent: a mod arena plays as a spare level number with Holland's rules, `src/mods/mod_arena.c:1-10`) | lab levels: `0xE1A700` (level 9 and 13-20), `0xE1A000` (the loader), `0xE1A742`/`0xE1A75D`/`0xE1A778` (names); Paris switch `0xE16100`-`0xE16152` | Level 9 and levels 13-20 load `TERRAIN\LAB1.*`-`LAB9.*` and `LEVELDB\LABn.*` with Holland's sky, chase byte, start list and counts (58, 7, 8). Paris loads `TERRAIN4\PARIS.*` when the mod's mode byte `0xE127C4` is 3 and the settings mode `0x624EA8` is 1 | high (code) |
| F14 | Leads: the Eiffel tower's AI route patch (`docs/CUSTOM_BATTLE.md:73`); Hong Kong's section rules; a Holland-only flag | `0x4325A8`, `0x4325C8`; `0x42C3E0`, `0x45C2B4`, `0x45C300`; `0x502F7C` | In-place rewrites of Paris route data after a level-3 test; three Hong Kong section-range rules; a flag Holland sets that the shared tail clears again at once | low (leads) |

### F1. The loaders, their counts and their buffers

There are 33 loader functions, one per stem and file kind, at `0x43B4C0`-`0x43CCC0`. They all follow one pattern.
Holland's route loader:

```
0043c903  mov edx, 0x3a                   ; 58 route points
0043c908  mov ebx, 2
0043c90d  mov dword ptr [0x4fe1b0], edx   ; route point count
0043c913  call 0x43c824                   ; the start list (F3)
0043c918  mov edx, 0x4e062f               ; "TERRAIN\DEN.PTS"
0043c91d  mov eax, esp
0043c91f  mov ecx, 0xd20                  ; 3360 bytes = 140 x 24
0043c924  call 0x499408                   ; build the file name (location kind 2 in EBX)
0043c92b  mov eax, dword ptr [0xa3a5c8]   ; the scratch buffer
0043c930  mov edi, 0x4fe1e4               ; the route-point buffer
0043c935  call 0x498d18                   ; read the file (hooked by the mod: 0xE10B48)
0043c93a  mov esi, dword ptr [0xa3a5c8]
0043c941  mov eax, ecx
0043c943  shr ecx, 2
0043c946  repne movsd                     ; (F2 A5) ECX/4 dwords
0043c948  mov cl, al
0043c94a  and cl, 3
0043c94d  repne movsb                     ; (F2 A4) the rest
```

The GRP loaders store the section count to `0x4FE1AC` and copy `0x1794` bytes to `0x4FCA18`. The RMP loaders store
the surface count to `0x4FB174`, an "extra" value to `0x4FB178`, and copy `0x189C` bytes to `0x4FB17C`. The copy
always has the full size, whatever the file's size. The section lookup reads its count from the file itself
(`GRP+0x1790` = `0x4FE1A8`), not from `0x4FE1AC` (F5).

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
| 9 | (no files; the mod: LAB1, F13) | - | - | - | - | - | - | - | - | - |
| 10 | Suicide Swamp | SWAMP | SWAMP | `0x43B800` / `0x43BC40` / `0x43C9DC` | 8 | 8 | 2 | 50 | 106, 180, 218 | not written |
| 11 | Cyburbia | CYB | BURB | `0x43B868` / `0x43BC9C` / `0x43CB48` | 10 | 10 | 2 | 46 | 110, 110, 100 | not written |
| 12 | Roof Tops | SROOF | SROOF | `0x43B8D0` / `0x43BCF8` / `0x43CCC0` | 9 | 9 | 14 | 10 | 0, 20, 0 | not written |

Why these match the PS1:

- Holland's 58 points, 7 sections, 8 surfaces, 0 extra and sky equal `tools/mods/clone_arena.py:18-20`.
- The secret arenas' 8, 10 and 9 route points and 2, 2 and 14 sections agree with `docs/SECRET_ROUTES.md:12-16` and
  `:35-37`. Cyburbia's retail surfaces are 0..45 there, and the PC loader stores 46.
- Hong Kong's extra 2 is `mod_arena.c:36` ("Hong Kong's 2, the rest 0"). LA's 10 start points are `GUIDE.txt:82`.
- The three sizes are OpenTM2's `PTS_BYTES`, `GRP_BYTES` and `RMP_BYTES` (`mod_arena.c:42-44`).

The 33 original strings sit at `0x4E0440`-`0x4E0661`. The mod adds six more: `TERRAIN4\PARIS.RMP/.GRP/.PTS`
(`0xE16153`-`0xE16179`) and `TERRAIN\LAB1.RMP/.GRP/.PTS` (`0xE1A10F`-`0xE1A131`, F13). The three Paris loaders no
longer load their string themselves: their `mov edx, <string>` was moved into the mod's code (`0x43B685`,
`0x43BADD` and `0x43C525` jump to `0xE16100`, `0xE16116` and `0xE1612C`).

### F2. The level switch `arenaSetup`

`0x4576A8` takes the level in `AL`. Its one caller, `0x475B08`, passes the byte at settings `+0x1F`; the level getter
`0x474508` reads `0x624EC7`. (OpenTM2 has the level at settings `+0x18` on the PS1: `docs/ARENA_LOADING.md:41`.)

```
00457a1e  call 0x49527c
00457a23  jmp 0xe1a840                    ; the mod's hook; the displaced "dec al; cmp al, 0xb" is at 0xE1A72C
00457a2a  ja 0x45795c                     ; level 0 or above 12: Holland's case
00457a30  and eax, 0xff
00457a35  jmp dword ptr cs:[eax*4 + 0x457678]
...
0045795c  mov dl, 1
0045795e  mov ebx, 0x50                   ; b
00457963  mov eax, 0x8f                   ; r
00457968  mov byte ptr [0x50c2c4], dl     ; short chase range = 1 (F12)
0045796e  mov edx, 0x6f                   ; g
00457978  call 0x494d80                   ; viewSetBgColor(143, 111, 80)
0045797d  call 0x43c8f8                   ; DEN.PTS
00457982  call 0x43bbe0                   ; DEN.GRP
00457987  call 0x43b798                   ; DEN.RMP
0045798c  mov dword ptr [0x502f7c], ecx   ; ECX = 1 (F14)
00457992  jmp 0x4577b8                    ; the shared tail
...
004577b8  call 0x4107c0
004577bd  call 0x411270
004577c6  xor esi, esi
004577cb  mov dword ptr [0x502f7c], esi   ; cleared again
004577d1  call 0x453fac                   ; worldWarpsSetup(level) (F9)
```

- `0x494D80` stores its three arguments to `0xA03B64`, `0xA03B68` and `0xA03B6C`: OpenTM2's `viewSetBgColor(r, g, b)`
  (`mod_arena.c:39`).
- The table has 12 entries. Index 6 (Holland) is the default itself. Index 8 (level 9) points to Holland's case in the
  stock layout; the mod sends it to `0xE1A000` (F13).
- Copies of the eight retail cases, `0x457A84`-`0x457C5C`, have no references: dead code, like the standalone stats
  setters of pilot 01.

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
0043c84d  mov dh, 0xf                     ; the count, stored to 0x4FE1E1 (list + 0x2D)
0043c854  mov word ptr [0x4fe1b6], bx     ; start 1 = point 2
0043c85b  mov word ptr [0x4fe1b8], cx     ; start 2 = point 13
...
```

The layout is OpenTM2's `startNodeList`: 15 s16 points, 15 used bytes, then the count at `+0x2D`
(`mod_arena.c:31`, `:253`). Holland's 15 entries, sorted by address, are exactly `clone_arena.py:19`. The count byte
per arena: LA 10, Moscow 10, Paris 11, Amazonia 11, New York 10, Antarctica 15, Holland 15, Hong Kong 14, Suicide
Swamp 8, Cyburbia 10, Roof Tops 9. OpenTM2's mod loader writes 15 "as every arena's" (`mod_arena.c:253`); on the PC
the count differs per arena (an open question below).

### F4. The level file names (`LEVELDB\<stem>.DPC` and `.TPC`)

```
0047454c  mov al, byte ptr [0x624ec7]     ; the level
00474551  dec al
00474553  push 0x4e222c                   ; "DPC"
00474558  cmp al, 0xb
0047455a  ja 0x4745b6
00474561  jmp dword ptr cs:[eax*4 + 0x47451c]
00474569  mov eax, 0x4e2241               ; "FREEWAY" (level 1)
...
004745b6  call 0xe1a742                   ; default (level 9, above 12): the mod's LABn or "UNKNOWN LEVEL"
004745bb  push eax
004745bc  push 0x4e2230                   ; "LEVELDB\"
004745c1  push 0x4e2239                   ; "%s%s.%s"
004745c6  push 0x9f6920
004745cb  call 0x4b27e6                   ; sprintf -> "LEVELDB\FREEWAY.DPC"
```

- The stems by level are FREEWAY, DISH, PARIS, ISLANDS, ROOF, GLACIER, DEN, HKONG, (9: none), SWAMP, BURB and SROOF.
  OpenTM2 pairs the PS1's `TMS\FREEWAY.TMS`, `GLACIER.TMS`, `ISLANDS.TMS`, `BURB.TMS` and the rest with the PC's
  `LEVELDB\<same stem>.TPC` (`tools/asset_check/hd_audit.c:93-97`). The PS1's second versions (`GLACIER2`, `PARIS2`,
  `ROOF2`) map to the same PC file.
- The route files use other stems for four arenas: FWY, LAVA, ICE and CYB.
- Ten per-level functions fall to a default case for level 9: eight file-name builders (calls to the mod's
  `0xE1A742` at `0x4745B6`, `0x474676`, `0x474721`, `0x47481C`, `0x4748D8`, `0x474B53`, `0x47544F`, `0x47550C`) and
  two display-name functions (`0x474BE3`: "Holland : Field of Screams" and the like, default "It's a Secret";
  `0x474C73`: "Holland" and the like, default "Unknown Level"). The mod keeps the three retail default strings at
  `0xE1A7C2`-`0xE1A7DE` ("UNKNOWN LEVEL", "It's a Secret", "Unknown Level"); OpenTM2 names the PS1's default
  "UNKNOWN LEVEL" too (`docs/ARENA_LOADING.md:59`).

### F5. `worldSectionAt`

```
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

Every step of OpenTM2's replica (`roof_tops_grp.py:22-56`) is here, in order:

- z + 80;
- the rotation, rounding toward zero (`if t < 0: t += 4095`, then `>> 12`);
- the bounds test `0 <= dx <= w` and `0 <= dy <= l`;
- shape 2: `dy <= dx*l/w`;
- shape 1: the quarter-width and half-length cut corners, with the same four divisions;
- a box that holds the point is remembered, and the search stops at the first one whose floor is below z + 80;
- no box gives count - 1.

`terrain_dump.py` re-implements this function from the PC code.

### F6. The route walk `aiFollowRouteTarget`

`0x4334C8` takes the computer car's record in `EAX` and an optional forced point in `EDX`. A forced point is written
to the record's next point (`+0x45A`) with lane 0 (`+0x470`). Otherwise the record's previous point (`+0x456`),
current point (`+0x458`) and next point (`+0x45A`) drive the walk. These AI records are the `0x880`-byte records at
`0xE2110C` of [pilot 02](02-ai-and-difficulty.md).

```
004336e5  mov ebx, dword ptr [esp + 0x38] ; my section (point +0x17)
004336e9  lea eax, [ebx*8]
004336f0  add eax, ebx
004336f2  shl eax, 2
004336f5  sub eax, ebx                    ; 35 * my section
004336f7  mov ebx, dword ptr [edx + eax + 0x4fcd69]
004336fe  sar ebx, 0x18                   ; GRP+0x354 [mine][target's]: the exit point
00433701  mov eax, dword ptr [edx + eax + 0x4fd232]
0043370c  sar eax, 0x18                   ; GRP+0x81D [mine][target's]: the next section
...
0043386c  mov eax, dword ptr [edx + 0x4fe1ec] ; a link (point +0x0A + 2k)
00433878  mov edi, dword ptr [edi + 0x4fe1f8] ; its section (point +0x17)
00433881  cmp edi, ebp                    ; in the next section?
00433885  mov dword ptr [esp + 0x58], eax ; remember it
0043388d  call 0x4931f4                   ; returns [0xA0364C]
00433892  test al, 1
00433894  je 0x433857                     ; bit 0 clear: keep looking (the last match wins)
```

- **The exit-point rule** is OpenTM2's: at the exit point, take a link into the next section; "retail breaks on the
  first match when GsGetWorkBase_0()&1, else keeps the last" (`cyburbia.py:270-272`, `:281-283`).
- **The link pick** adds 80 to the distance of the previous point while the repeat count is below 3 (`add eax, 0x50`
  at `0x4339B4`), as `cyburbia.py:258-267`. Point positions, links, lanes, link counts and sections are read at
  `+0x0`/`+0x4`, `+0x0A`, `+0x12`, `+0x16` and `+0x17` (F8).
- **Mood 3** (record `+1`) picks a random link that is not the previous point (`call 0x4899C2`, rand, then `idiv` by
  the link count), and stores its lane.
- **The has-drop filter** (`cmp byte ptr [eax + 0x4fdc30], 0` at `0x4338D0`, `GRP+0x1218`) is the "hasDrop filter"
  of `tools/routes/roof_tops.py:180`.
- **Dark Tooth** (`cmp ax, 0xf0` on record `+0x30`, `0x43376E` and `0x4337CE`): when the car's section is below 4,
  the target's is above 3 and the current point is 0, it calls `worldWarpStart(2, car, 0)` (`0x4337F5`). There is no
  level test, so it can fire on any arena: OpenTM2's warning that "Dark Tooth's Hong Kong warp can fire at point 0
  on any level" (`docs/SECRET_ROUTES.md:38-39`; `cyburbia.py:236-237`). A second test sends him through teleporter
  1 from points 66, 68, 70 or 72 (`0x433795`-`0x4337B2`).

### F7. The limits

| Limit | OpenTM2 | PC evidence |
|---|---|---|
| 140 route points | `mod_arena.c:12,29`; `GUIDE.txt:90` | Every PTS copy is `0xD20` = 140 x 24 bytes, including the mod's LAB loader. Hong Kong uses 140. No loader or reader checks a count: each count is a constant |
| 35 sections | `mod_arena.c:13`; `GUIDE.txt:44,90` | The GRP layout has arrays of 35 and 35 x 35 tables (the `35 * s` index of F6); Antarctica uses 35. The count byte is read straight from the file |
| 225 surfaces | `mod_arena.c:13,34`; `GUIDE.txt:44` | Every RMP copy is `0x189C` = 225 x 28 bytes; the surface index is scaled by 28 (`0x42B9BB`-`0x42B9C5`); Amazonia uses 206 and Hong Kong 200 + 2 |
| 15 start points | `mod_arena.c:31` | 15 s16 entries, 15 used bytes, count at `+0x2D`; the clear loop stops at 15 (`0x43C834`) |
| 3 teleporters | `mod_arena.c:38`; `docs/ARENA_LOADING.md:77` | 3 records of 40 bytes from `0x502EA0`; the reset loop stops at `0x78` = 3 x 40 (`0x453FD2`) |
| 4 links per point | `cyburbia.py:15-16` | Four s16 links at `+0x0A` and four lane bytes at `+0x12`. The loops of F6 stop at the count byte `+0x16`; no clamp to 4 was seen there, so a count above 4 would read the lane bytes as links |

### F8. The TERRAIN file formats, field by field

Formats as decoded by OpenTM2, MIT (`tools/routes/roof_tops_grp.py:5-13,57-70`, `tools/routes/cyburbia.py:15-16`,
`src/mods/mod_arena.c:29-36`). The last column is where the PC exe reads the field, which shows that the PC uses the
same layout. Offsets are in bytes; s = signed, u = unsigned.

**PTS (route points):** records of 24 bytes; the PC copies 140 records into `0x4FE1E4`. The file has no header and
no count: the count is a constant in the loader.

| Offset | Field | Type | PC read site |
|---|---|---|---|
| `+0x00` | x | s32 | `mov edx, dword ptr [eax*8 + 0x4fe1e4]` (`0x4338AF`) |
| `+0x04` | y | s32 | `mov eax, dword ptr [eax*8 + 0x4fe1e8]` (`0x4338B8`) |
| `+0x08` | z | s16 | `mov eax, dword ptr [ebp + 0x4fe1ea]`, then `sar 0x10` (`0x433941`) |
| `+0x0A` | links (4 point numbers) | s16[4] | `mov ax, word ptr [ebx + edx*2 + 0x4fe1ee]` (`0x43354C`) |
| `+0x12` | lanes (each link's speed class) | s8[4] | `movsx ax, byte ptr [edx + eax*8 + 0x4fe1f6]` (`0x433597`) |
| `+0x16` | link count | u8 | `mov eax, dword ptr [eax*8 + 0x4fe1f7]`, then `sar 0x18` (`0x43350E`) |
| `+0x17` | section | u8 | `mov eax, dword ptr [eax*8 + 0x4fe1f8]`, then `sar 0x18` (`0x433633`) |

**GRP (sections):** 6036 bytes, copied to `0x4FCA18`. The arrays have 35 entries; the tables are [from section][to
section], 35 x 35.

| Offset | Field | Type | PC read site |
|---|---|---|---|
| `+0x000` | 12 bytes | ? | never read (the only references to `0x4FCA18` are the 11 loaders' copy destination) |
| `+0x00C` | box corner x, y and floor z, per section | s32 x 3 | `0x42CD66` (x), `0x42CD60` (y), `0x42CD05` (floor) |
| `+0x1B0` | width | s32[35] | `0x42CDE4` |
| `+0x23C` | length | s32[35] | `0x42CDF2` |
| `+0x2C8` | sin (4096 = 1.0) | s16[35] | `0x42CD90` |
| `+0x30E` | cos | s16[35] | `0x42CD7E` |
| `+0x354` | next point (the exit point; -1: chase the target straight) | s8[35][35] | `0x4336F7` |
| `+0x81D` | next section | s8[35][35] | `0x433701` |
| `+0xCE6` | link table | s8[35][35] | `0x433678` |
| `+0x11AF` | follow | u8[35] | `0x427902`, `0x427AB5` |
| `+0x11D2` | rotated | u8[35] | `0x42CD6E` |
| `+0x11F5` | has floor | u8[35] | `0x42C3A5` |
| `+0x1218` | has drop (the successor filter) | u8[35] | `0x4338D0` |
| `+0x123B` | shape (0 box, 1 cut-corner box, 2 triangle) | u8[35] | `0x42CE06` |
| `+0x125E` | ground | u8[35] | `0x42A641` (per wheel; value 4 is special) |
| `+0x1281` | speed (jump and drop speeds) | u8[35][35] | `0x430425` |
| `+0x174A` | first surface | u8[35] | `0x42C36B` |
| `+0x176D` | last surface | u8[35] | `0x42C371` |
| `+0x1790` | section count | u8 | `0x42CBC0` |

**RMP (surfaces):** records of 28 bytes; 225 of them, copied to `0x4FB17C`.

| Offset | Field (OpenTM2's name) | Type | PC read site |
|---|---|---|---|
| `+0x00` | type | u8 | `mov al, byte ptr [ebx]` (`0x42B9CD`) |
| `+0x01` | f1 | u8 | - |
| `+0x02` | sc | s16 | - |
| `+0x04` | w | s16 | type 2: inner radius (`0x42BA82`) |
| `+0x06` | l | s16 | type 2: outer radius (`0x42BA94`) |
| `+0x08` | sn | s16 | type 2: first angle (`0x42BA28`) |
| `+0x0A` | cs | s16 | type 2: last angle; above `0x800` the range wraps (`0x42BA01`) |
| `+0x0C` | h (four heights) | s16[4] | (in `0x42C098`, not decoded) |
| `+0x14` | x | s32 | `mov eax, dword ptr [ebx + 0x14]` (`0x42B9F1`) |
| `+0x18` | y | s32 | `mov edx, dword ptr [ebx + 0x18]` (`0x42B9EE`) |

The surface test `0x42B9A8` scales the index by 28 (`shl ebx, 3; sub ebx, edi; shl ebx, 2; add ebx, 0x4fb17c`). For
type 2 it takes the angle (`0x48B71C`) and the distance from (x, y) and tests them against the ranges above. That
reading of type 2 is the PC's; OpenTM2 names those fields for flat surfaces only.

[`terrain_dump.py`](tools/terrain_dump.py) reads a TERRAIN folder with this layout and prints the points, links,
sections, tables and surfaces as text or JSON. It checks for links to missing points, one-way links, unreachable
points, the limits, and each point's section byte against the section lookup of F5. It passed all 44 checks on
synthetic files from [`terrain_mkfixture.py`](tools/terrain_mkfixture.py). **It is untested on real game files.**

### F9. Teleporters

`worldWarpsSetup` is `0x453FAC`. Its 8-entry jump table sits just before it, at `0x453F8C`. The reset loop and
Holland's case:

```
00453fb2  mov edx, eax                    ; the level
00453fb4  xor eax, eax
00453fb6  add eax, 0x28
00453fb9  xor bl, bl
00453fbb  mov byte ptr [eax + 0x502e78], bl  ; record +0x00
00453fc3  mov word ptr [eax + 0x502e7c], bx  ; record +0x04
00453fcc  mov dword ptr [eax + 0x502e98], ebx ; record +0x20
00453fd2  cmp eax, 0x78                   ; 3 records of 40 bytes
00453fd5  je 0x4543e4                     ; then: dec edx; cmp edx, 7; ja (return); jmp cs:[edx*4 + 0x453f8c]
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

| Record field | OpenTM2 (`mod_arena.c:345-355`) | Holland on the PC | Holland in OpenTM2 (`clone_arena.py:24`) |
|---|---|---|---|
| `+0x02` | pair (0..2) | 2, 2 | 2, 2 |
| `+0x08`/`+0x0C`/`+0x10` | the pad's x, y, z | (4800, 4600, 24), (4752, -4960, 24) | the same |
| `+0x14`/`+0x18`/`+0x1C` | where it sends a car | (4072, 3960, **544**), (4112, -4160, **544**) | (4072, 3960, **520**), (4112, -4160, **520**) |

- The reset clears only bytes `+0`, `+4` and `+0x20` of each record. OpenTM2 says the same: "the game's resets only
  some of each: an unused one kept the last arena's places" (`mod_arena.c:334-335`).
- Teleporters per arena: LA 2, Moscow 0, Paris 2, Amazonia 2, New York 2, Antarctica 2, Holland 2, Hong Kong 3.
  Moscow's case and levels above 8 jump straight to the return. To list every arena's numbers:
  `terrain_cases.py EXE 0x453f8c 8 --first 1 --base 0x502ea0 --stride 40 --set ebx=0` (`EBX` is 0 at the dispatch).
- `worldWarpStart` is `0x4543F8` (`EAX` = teleporter, `EDX` = car, `BL` = human flag; OpenTM2 calls it with the
  same three arguments at `src/vplus/fixes.c:2806`). It finds the record at `0x502EA0 + 40 * n`, checks Dark Tooth
  (`cmp edx, 0xf0`) and the pair's record (`+2`). It has 9 callers in the car and AI code.

### F10. The hidden health spot

In the human car tick:

```
004167e1  cmp byte ptr [ecx + 0x139], 0   ; already used this match?
004167e8  jne 0x4168d8
004167ee  cmp word ptr [ecx + 0x6ce], 0   ; stopped?
004167f6  jne 0x4168d8
004167fc  call 0x474508                   ; the level
00416801  dec al
00416803  cmp al, 0xb
00416805  ja 0x416896                     ; default: (10800, 2000)
00416810  jmp dword ptr cs:[eax*4 + 0x415ed0]
...
00416866  mov ebx, 0xffffe7c8             ; Holland: y = -6200
0041686b  mov esi, 0xfffffb70             ;          x = -1168
...
004168a0  lea eax, [esi + 0x40]           ; a 64 x 64 square
004168a3  mov edi, dword ptr [ecx + 0x6e4] ; car x
004168ac  cmp esi, edi                    ; x <= car x <= x + 64
004168b4  mov eax, dword ptr [ecx + 0x6e8] ; car y
004168ba  cmp ebx, eax                    ; y <= car y <= y + 64
004168c2  mov eax, dword ptr [ecx + 0x170]
004168c8  mov byte ptr [ecx + 0x139], 1   ; used
004168cf  sar eax, 0x10                   ; the word at +0x172: armor (pilot 01)
004168d2  mov dword ptr [ecx + 0x1d8], eax ; health = armor
```

Car x `+0x6E4`, y `+0x6E8` and health `+0x1D8` are the offsets pilot 05 found in the human car records (`0x898`
bytes from `0x5030A8`). Holland's corner equals `clone_arena.py:25` and `GUIDE.txt:63`. The other arenas' corners,
read with `terrain_cases.py EXE 0x415ed0 12 --first 1`:

| Arena | Corner (x, y) | Arena | Corner (x, y) |
|---|---|---|---|
| Los Angeles | 8104, 3464 | Holland | -1168, -6200 |
| Moscow | -2320, -984 | Hong Kong | -2720, 2656 |
| Paris | -2768, -3008 | Suicide Swamp | 800, -2672 |
| Amazonia | 168, 11760 | Cyburbia | 22624, 11584 |
| New York | 192, 800 | Roof Tops, level 9 and above 12 (the default) | 10800, 2000 |
| Antarctica | 14824, -2704 | | |

So the mod's lab levels get the default square at (10800, 2000).

### F11. Fall heights

```
0045c248  push ebx
0045c249  mov ebx, eax                    ; the car (DL = human)
0045c24b  call 0x474508
0045c250  sub al, 5
0045c252  cmp al, 7
0045c254  ja 0x45c293                     ; levels 1-4 and above 12: -8000
0045c25b  jmp dword ptr cs:[eax*4 + 0x45c228]
0045c263  mov eax, 0xffffe0c0             ; Hong Kong: -8000, but 0 for a human car
0045c268  test dl, dl                     ;   with z < 0 and y < -13920
...
0045c285  mov eax, 0xf00                  ; Antarctica: 3840
0045c28c  mov eax, 0x1770                 ; New York, Roof Tops: 6000
0045c293  mov eax, 0xffffe0c0             ; the others: -8000
...
0045c2a0  call 0x474508                   ; worldFallDeathZ
0045c2a5  cmp al, 8
0045c2a7  jb 0x45c2ab
0045c2a9  jbe 0x45c29a                    ; Hong Kong: -800
0045c2ab  mov eax, 0x50                   ; the others: 80
```

- The human tick (`0x4165C5`-`0x416626`) sets a falling flag (car `+0xB9`) when z (`+0x6EC`) drops below the limit,
  and clears it when z is above the limit again. While falling, below the death height, it sets health `+0x1D8` to
  -1. The computer tick does the same with `+0x87`, z `+0x730` and health `+0x58C` (`0x4253DE`-`0x42542B`).
- The mod already hooks the human death test: `0x4165EB` calls `0xE18C00` instead of `0x45C2A0`, then `0xE1DFC0`;
  `0x12A24B3` and `0x12A24D1` call both functions.
- OpenTM2's template gives -8000 and 80 as the example values (`GUIDE.txt:129-130`); the per-arena values above are
  PC readings. Which function is the "limit" and which the "death" height follows OpenTM2's use: health -1 below
  `worldFallDeathZ` (`docs/CUSTOM_BATTLE.md:102`).

### F12. The short chase range

```
00429780  call 0x45b2f4                   ; mov al, byte ptr [0x50c2c4]
00429785  test al, al
00429787  jne 0x42978b
00429789  add esi, esi                    ; long chase: twice the distance
0042978b  cmp esi, 0x140                  ; clamp to 320..4800
...
004297a7  cmp esi, dword ptr [ebx + 0x28]
```

The byte has 16 writers, all in `arenaSetup` (8 live cases and 8 dead copies), and one reader, the getter
`0x45B2F4`. The cases for levels 10-12 (`0x4578ED`-`0x457957`) do not write it, so Suicide Swamp, Cyburbia and Roof
Tops keep whatever the arena before them set. OpenTM2's mod loader always writes it (`mod_arena.c:249`).

### F13. The TM2 PC mod's lab levels and the Paris switch

The mod hooks the switch (`0x457A23` to `0xE1A840`, then `0xE1A700`). Levels 9 and 13-20 go to its own case:

```
00e1a703  cmp al, 9
00e1a707  cmp al, 0xd                     ; 13..20
00e1a70b  cmp al, 0x14
00e1a710  call 0xe1a736                   ; the digit: '1' for 9, level - 11 for 13..20
00e1a715  mov byte ptr [0xe1a11a], al     ; patch it into TERRAIN\LAB1.RMP/.GRP/.PTS
00e1a725  mov eax, 0xe1a000
00e1a72a  jmp eax
...
00e1a000  mov dl, 1
00e1a002  mov ebx, 0x50
00e1a007  mov eax, 0x8f
00e1a00c  mov byte ptr [0x50c2c4], dl     ; Holland's chase byte
00e1a012  mov edx, 0x6f
00e1a01c  mov esi, 0x494d80
00e1a021  call esi                        ; Holland's sky
00e1a023  call 0xe1a0a3                   ; PTS: count 58, Holland's start list (call 0x43c824), 0xD20 bytes
00e1a028  call 0xe1a075                   ; GRP: count 7, 0x1794 bytes
00e1a02d  call 0xe1a03f                   ; RMP: count 8, extra 0, 0x189C bytes
00e1a032  mov dword ptr [0x502f7c], ecx
00e1a038  mov esi, 0x4577b8               ; the retail tail (teleporters: none above level 8)
00e1a03d  jmp esi
```

- The names follow: `0xE1A742` gives `LABn` to the eight file-name builders of F4 (so `LEVELDB\LABn.DPC` and
  `.TPC`); `0xE1A75D` gives "Lab 1 : Test"; `0xE1A778` gives "Lab 1".
- This is OpenTM2's mod-arena design on the PC: a spare level number, Holland's rules, the arena's own files
  (`src/mods/mod_arena.c:1-10`). The difference: the counts, sky and start list are fixed in the mod's code, where
  OpenTM2 reads them from `arena.ini`.
- The Paris switch: `0xE16142` tests `cmp byte ptr [0xe127c4], 3` and `cmp byte ptr [0x624ea8], 1` (the mod's mode
  byte and the settings mode of [pilot 02](02-ai-and-difficulty.md)). When both hold, the three Paris loaders load
  `TERRAIN4\PARIS.*` instead of `TERRAIN\PARIS.*`, with the retail counts.
- The hook at `0xE1A840` also sets four of the mod's variables (`0x1292340`-`0x1292380`) from a per-level table at
  `0xE1A8AC`, when the mod's mode byte is not 3. That table was not studied.

### F14. Leads

- **The Eiffel tower's route patch.** OpenTM2 lists "the Eiffel Tower (and its AI route patch)" among the
  destructibles (`docs/CUSTOM_BATTLE.md:73`). On the PC, `0x4325A8` rewrites Paris's surface ranges for sections 13
  and 15, and `0x4325C8` rewrites route points, start entries and next-point, next-section and link table entries in
  place. `0x4325C8` is called at `0x459612` and `0x45A390`, each after a level-3 test (`0x459600`, `0x45A37E`), and
  both are called from `0x4120FE`. Lead: the tower's fall.
- **Hong Kong's section rules.** `0x42C3E0` maps sections 4-7 to section 24 on level 8; `0x45C2B4` returns 2 on
  level 8 for sections 4-11, 14-15 and 17-18; `0x45C300` tests the same ranges. Dark Tooth's first warp test (F6)
  also sets section 24.
- **A Holland flag.** Holland's case writes 1 to `0x502F7C` (and so does the mod's lab case), but the shared tail
  writes 0 there before the round. The only reader, the getter `0x45B2FC`, is used by the AI chase test at
  `0x4296F6`. A retail quirk to compare with the PS1's `arenaLoadHolland`.
- **Section data changed during play.** `0x472B74` writes the ground byte of sections 1 and 3 when `0x45C338`
  returns 2 or 4; `0x4554BE` writes six sections' box corners. Neither was decoded.

## Not found / open

- **King of the Hill spots:** none in the game. OpenTM2 chose its own from each arena's route points
  (`src/vplus/hill_spots.c:1-5`), so there is nothing to find in the exe. `terrain_dump.py` lists the route points
  to choose from.
- **The teleporter height:** 544 on the PC against 520 in `clone_arena.py:24`. The PS1 value needs the decomp or a
  PS1 memory read. Either the port changed it or OpenTM2's script has a slip.
- **The start count:** the PC sets the count byte per arena (8 to 15). OpenTM2's mod loader writes 15 "as every
  arena's" (`mod_arena.c:253`). Compare with the PS1 loaders.
- **Run-time checks:** no check of the route point, section or link counts was found in the loaders, `worldSectionAt`
  or the route walk. Other readers of the route points (43 references to `0x4FE1E4`) were not all read.
- **Not decoded:** the GRP header (never read), the `follow` byte (`0x427902`), the `ground` byte's values, the
  link table's use beyond `0x433678`, the RMP heights (`0x42C098`), the RMP "extra" value (Hong Kong's 2), and what
  each of the six other file-name builders of F4 is for.
- **The string at `0x4E2284`:** it now reads `LAB1` followed by nine zero bytes: 14 bytes, the size of
  "UNKNOWN LEVEL". Lead: the mod overwrote the retail default there. Check on a stock exe.
- **The PC files themselves:** whether the PC's `TERRAIN` files equal the PS1's byte for byte was not checked (no
  game files were used). `terrain_dump.py` has not been run on real files.
- **The stock exe:** everything here was found in the x97n test-kit exe. The original code keeps its layout there,
  but each address should be rechecked on a stock 1997 exe.

## What this means for the roadmap

- **N17, prototype test levels.**
  - The TM2 PC mod already has the level swap that H04 asked for: level 9 (`LAB1`) and levels 13-20 (`LAB2`-`LAB9`)
    load their own `TERRAIN\LABn.*` and `LEVELDB\LABn.*` files and play with Holland's rules (F13).
  - The counts are immediates in the mod's code: 58 route points (`0xE1A0AE`), 7 sections (`0xE1A080`) and 8
    surfaces (`0xE1A04A`). A prototype must match them, or the mod must take them from a file, as OpenTM2's
    `arena.ini` does. The start list is Holland's (points 0-47), so a lab route needs at least 48 points, with those
    numbers in safe places.
  - Pad every file to its full size (3360, 6036 and 6300 bytes). The loaders always copy the full size out of a
    shared scratch buffer; unless the reader clears that buffer (not checked), a short file leaves old bytes in the
    tail. OpenTM2 clears the buffers first for this reason (`mod_arena.c:255-256`).
  - A lab level gets no teleporters (F9), the default health spot at (10800, 2000) (F10), the fall heights -8000 and
    80 (F11) and Holland's chase byte (F12). The AI formulas that grow with the level number are pilot 02's subject;
    OpenTM2 passes Holland's number to them for this reason (`src/mods/mod_arena.c:8-10`).
  - OpenTM2's route generators (`tools/routes/cyburbia.py`, `roof_tops.py`) write exactly the PTS and GRP layout the
    PC reads (F8). The walk they simulate is the PC's walk (F6), so their trip check carries over.
- **N18, the level structure study.** The table in F1 gives every arena's counts, starts, sky and chase byte, and F9
  to F11 the teleporters, health squares and fall heights. Run `terrain_dump.py` on the owner's PC `TERRAIN`
  folder, with `--points` and `--surfaces` from F1, to list each arena's sections, route graph and tables (keep the
  output local). The in-game reads below confirm the loaded copies.
- **D1, the tunnel road seam.** Nothing in this pilot draws: the GRP and RMP data drive the physics and the computer
  cars, not the renderer. So a seam fix needs no TERRAIN change. If a fix must be limited to tunnels, the section
  lookup `0x42CBA8` and the per-wheel ground byte (`GRP+0x125E`) can tell where a car or camera is (lead).
- **F5, TM1 and other content.** Suicide Swamp, Cyburbia and Roof Tops load through the same switch, with 8, 10 and
  9 route points and 2, 2 and 14 sections (F1). OpenTM2's replacement routes for Cyburbia and Roof Tops could ship
  as PC `TERRAIN` files of the same layout. Their point and section counts and start lists are code constants, so a
  patch must change those too (the loaders at `0x43CB48` and `0x43CCC0` and their GRP and RMP loaders). The chase
  byte is not set on these arenas (F12), and they have no teleporters (F9).

## Next steps

- [ ] In game, with the scripted kit (read only): on each arena, read the level byte `0x624EC7`, the counts
  `0x4FE1B0`, `0x4FE1AC`, `0x4FB174` and `0x4FB178`, the start list `0x4FE1B4` (15 x s16), the used bytes `0x4FE1D2`
  (15 bytes) and the count `0x4FE1E1`. Compare them with the table in F1.
- [ ] Read the sky `0xA03B64`, `0xA03B68`, `0xA03B6C` and the chase byte `0x50C2C4` on each arena. Then play Suicide
  Swamp right after Los Angeles, and again right after Holland: the chase byte should be 0, then 1 (F12).
- [ ] On Holland, read the teleporter records `0x502EA0` (120 bytes). Expect 544 at `+0x1C` of records 0 and 1 (F9).
  If a PS1 memory read is possible, settle 544 against 520.
- [ ] Read the loaded route points `0x4FE1E4` (count x 24 bytes), the GRP `0x4FCA18` (6036 bytes) and the RMP
  `0x4FB17C` (6300 bytes) into local files, and compare them with the owner's `TERRAIN` files byte for byte. Keep
  the dumps local; never commit them.
- [ ] Run `terrain_dump.py` on the owner's PC `TERRAIN` folder, all 11 stems, with the counts from F1. Record only
  the counts and the problems it reports. Fix the reader if anything disagrees with the in-game reads.
- [ ] For each computer car (AI records `0x880` bytes apart from `0xE2110C`, pilot 02), read `+0x456`, `+0x458` and
  `+0x45A` (previous, current and next route point), `+0x464` (repeat count) and `+0x470` (lane) over a few seconds.
  The next point should always be one of the current point's links.
- [ ] For human car 0 (`0x5030A8`), read x `+0x6E4`, y `+0x6E8`, z `+0x6EC`, health `+0x1D8` and the flag `+0x139`
  while stopping inside Holland's square (x -1168..-1104, y -6200..-6136): health should return to the armor value
  once (F10).
- [ ] On New York, read z `+0x6EC` and the falling flag `+0xB9` while driving off a roof (limit 6000, death height
  80) (F11).
- [ ] Recheck the addresses on a stock 1997 exe: the strings at `0x4E0440`-`0x4E0661`, the loaders, `arenaSetup`, the
  name builders and the 14 bytes at `0x4E2284` (F4, Not found).
- [ ] N17: write a generator for a flat test route on Holland's ground in the layout of F8 (58 points, 7 sections, 8
  surfaces, or with the mod's counts made data-driven). Check it with `terrain_dump.py`, then load it as `LAB1`.
- [ ] Add F1-F13 to the address map in the [Rosetta README](README.md).
