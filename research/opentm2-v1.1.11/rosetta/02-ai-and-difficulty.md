# Pilot 02: the computer drivers' AI and the difficulty system in the 1997 PC exe

**Verdict: the PlayStation knowledge of the AI carries over to the PC exe, and the PC difficulty system is now
mapped.** The PC computer-driver code reads the personality fields at the same stats-block offsets as the
PlayStation game. It rolls the mood with the same rule and keeps it at the same record offsets (`+0x01` mood, `+0x10`
clock, `+0x12` time). It applies the same rules on the same levels: Paris (3), New York (5), Antarctica (6) and Hong Kong (8).
The difficulty setting is byte `+0x28` of the settings block at `0x624EA8`, so it lives at `0x624ED0` (0 Easy, 1 Medium,
2 Hard). When a match starts, the game copies it to `0x502F98`. The owner's test kit already reads both bytes; this
pilot shows where they come from and what they drive. From `0x502F98` the difficulty drives three main things, plus a few smaller branches (F16).
First, a performance percent (75, 120 or 140) that scales every computer car's acceleration, steering and route
speed. OpenTM2 does not document this one.
Second, the fire interval: it has the PlayStation's shape `(base - 4*level) >> difficulty`, but the base is 300 instead of
OpenTM2's 80.
Third, the fire chance: `17 + 3*level + 12*difficulty` for eight of the 15 cars (the other seven have other bases).
Its `3*level` is the best candidate for OpenTM2's "AI strength `3*level`".
The PC update gate is the PlayStation's `aiCarShouldUpdate` without its "can't be seen" throttle, so every live
computer car already updates every frame.
For the N4 fix: the mod's OPPONENT AI rows work only in settings mode 1, with the mod's own mode byte at 3. Also, NO
ATTACKING and NO DRIVING leave code paths open that still fire and steer.

This was a desk check made on 2026-12-06, the second Rosetta pilot after the [car stats](01-car-stats.md). The exe was
disassembled, never run, and nothing was patched. The in-game checks are listed under [Next steps](#next-steps).

## What was examined

| Item | Value |
|---|---|
| File | `TM2_V148x97n_windowed.exe`, the x97n test-kit exe (MD5 `c4128b3ae5cd3172788f9174036a1f13`, SHA-256 `5e27c415c2060b47558c5ab6551c8df73f6ff1fa84afb4000bd9511d922d0e9d`) |
| Build | PE timestamp 1997-10-31 19:57:44 UTC; Watcom sections `BEGTEXT` (code, `0x410000`), `DGROUP` (data, `0x4E0000`), `.bss` (`0x4F0000`); the mod's sections `.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code` `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000` |
| Method | Static only, with Python, `pefile` and `capstone`. The exe's 24,184 base relocations served as an exact index of the references to each global. Other inputs: a linear disassembly of `BEGTEXT` and of the mod's sections, and a recursive-descent call graph. Scripts: [`tools/`](tools/) (`ai_*.py`, plus the pilot's `dis.py`, `xref.py`, `dataref.py`) |
| OpenTM2 v1.1.11 (MIT licence), read as data | `src/mods/mods.c:175-201` (the `[ai]` keys), `src/mods/mod_arena.c:1-14,272-285` (level formulas, fire timers), `docs/ARENA_LOADING.md:39-44,81-88` (level numbers, formulas, level rules), `docs/MODDING.md:49-54` (fire chance), `src/vplus/fixes.c` (moods `3468-3483`, `aiUpdateMood` `5437-5459`, AI vs AI and the update gate `4656-4668,4803-4809`, fire decision `5806-5826`, record offsets `2866-2885`), `src/vplus/secret_routes.c:69-146` (level rules, cooldown), `src/vplus/cars.h:23-38` (record sizes), `src/ui/options.c:130,494-496,538,13004-13039` (difficulty, level names), `src/profile/profile_hooks.c:5-12` (settings block), `decomp/patches/0001-port-hooks.patch:113-123` (`aiCarShouldUpdate`), `docs/recomp_inventory.json` (PS1 function sizes) |
| The owner's test kit | Its `start_match.ps1` and `lib.ps1`, for the addresses the kit already reads: `0x624ED0` (menu difficulty), `0x502F98` ("skill"), `0x502FA4` ("mode"), `0x624EC7` (level), `0x624EA8` (mode), `0x50C2B0` and the AI records `0xE2110C + i*0x880` (position `+0x728`/`+0x72C`/`+0x730`, health `+0x58C`, full health word `+0x526`, read as `+0x524 >> 16`) |

Conventions in this document:

- **Addresses** are virtual addresses in the x97n test-kit exe.
- **AI record fields** are written `rec+0x...`, from the start of a computer car's record.
- **Stats-block fields** are written `stats+0x...`. On the PC, the stats block of a computer car is at `rec+0x4EC`.
- **`L`** is the level number: 1 Los Angeles, 2 Moscow, 3 Paris, 4 Amazonia, 5 New York, 6 Antarctica, 7 Holland,
  8 Hong Kong, 10-12 the secret arenas (`src/ui/options.c:494-496`). **`D`** is the difficulty (0-2).

## Findings

| ID | PS1 fact (OpenTM2 source) | PC exe location | Evidence summary | Confidence |
|---|---|---|---|---|
| F1 | Settings block `0x8016475C`: `+36` difficulty 0 Easy/1 Medium/2 Hard, `+0x18` level, `+0` mode; Easy is raised to Medium from level 5 (`src/profile/profile_hooks.c:8-10`, `src/vplus/secret_routes.c:72`, `src/ui/options.c:13005-13008,13039`) | Block `0x624EA8`: difficulty `0x624ED0` (`+0x28`), level `0x624EC7` (`+0x1F`), mode `0x624EA8` (`+0`) | Game start `0x475D34` gets `0x624EA8` and passes byte `+0x28` to setDifficulty; the load path warns about Easy past level 4 with a message box; level 4 on Easy loads `STOP.TIM`; after level 8 only mode 1 takes the winner path, as on the PS1 | high |
| F2 | `gameGetLevel` (80129AF8) feeds the AI's level formulas and rules (`src/mods/mod_arena.c:8-9`) | `0x474508` (`mov al, [0x624EC7]; ret`), 89 direct calls in `BEGTEXT` plus 4 from the mod; mode getter `0x474500` | Every AI level rule below calls it; the secret-arena code writes 10, 11, 12 to the same byte. Other code (58 relocated instructions, and the mod) uses the byte directly | high |
| F3 | Three difficulty levels (`src/ui/options.c:538`); no PS1 performance table is documented | setDifficulty `0x45B370` -> `0x502F98`; percent 75/120/140 written to `stats+0x76/+0x78` of every computer car via `0x43A93C`; humans get 100 (`0x437F02`) | The percent scales acceleration force `stats+0xB0`, a steering rate `stats+0x62` and the route speed `rec+0x478` | high (PC code); new, not in OpenTM2 |
| F4 | `weaponFireInterval = (80 - 4*level) >> diff` (`docs/ARENA_LOADING.md:82`) | `0x447B70` -> `0x4FFED8` = `(300 - 4*L) >> min(D, 2)`; reloads the AI cooldown `rec+0x85A` at `0x43E8B2`, `0x43E959` | Same shape and shift; the base constant is 300 (`0x12C`), not 80 | medium |
| F5 | Fire chance at weapons block `+0x0A`; in a Challenge Match the first computer car gets 100; "AI strength `3*level`" (`src/vplus/fixes.c:2885`, `docs/MODDING.md:51-53`, `docs/ARENA_LOADING.md:83`) | `0x4102F4` writes `rec+0x83E` (= weapons block `rec+0x834` + `0x0A`) | `17 + 3L + 12D` with per-car bases, `+45` on levels 5 and 6, `+15` in mode 2, `100` for the first car in mode 3, capped at 100; the exe's only `3*level` found next to a level read | high |
| F6 | `aiWeaponFireDecide` (80103CA0): FIRE `rec+0x44+0x1A`, FIRE_SPECIAL `+0x44+0x1C`, SELECTED weapons `+0x0D` (`src/vplus/fixes.c:5806-5823`) | Fire roll in `0x43E6E0` (`0x43E7AE`-`0x43E8BF`) | Fires when `fire_chance > rand()/328` (a 0-99 roll) inside an aim window; sets `rec+0x5B` or `rec+0x5D` by the selected weapon `rec+0x841` (weapons `+0x0D`) | high |
| F7 | The two fire timers, `(8 - level) * 60 + 180` and `+ 120`, clear the cooldown to fire (`src/mods/mod_arena.c:272-276`, `src/vplus/secret_routes.c:129`) | `0x423A11` (`+0xB4`) and `0x423CCC` (`+0x78`), counter `rec+0x86A`; a copy of the second in `0x427DD8` (`0x428156`) | Same formulas; each sets the fire byte `rec+0x5B` and zeroes the cooldown `rec+0x85A` (weapons `+0x26`, as the PS1's `+0x82E`) | high |
| F8 | `aiMovementUpdate` (800E8F38, 1,484 bytes) holds the two fire timers (`src/vplus/secret_routes.c:118-139`, `src/mods/mod_arena.c:272-276`, `docs/recomp_inventory.json:6660-6662`) | `0x422E08` (about 9.8 KB), called per car from the AI loop `0x458470` (call at `0x4591B2`, now through the mod's wrapper `0xE178D1`) | Contains F7's timers and the inline mood roll; at about 9.8 KB it also holds other inlined code. PC observation: it calls the level rules `0x4295FC` and `0x42CE2C` | high |
| F9 | `aiUpdateMood` (800E8A84): mood `+0x01`, clock `+0x10`, time `+0x12`; chances blend from full health to hurt (`src/vplus/fixes.c:5437-5459`, `src/mods/mods.c:175-185`) | Inline at `0x42332D`-`0x4234A7` in `0x422E08`; an unused out-of-line copy at `0x425818` | Same record offsets, same stats fields, `rand()%100` against the health-blended chances | high |
| F10 | `retaliate` = the share of its health one car may take before it attacks; a "derived retaliation budget" in the record (`src/mods/mods.c:186`, `docs/MODDING.md:50-51`) | Budget `stats+0x8C` = armor x retaliate / 100 at `0x4385AE`; lowered by hits at `0x4214D3`; checked at `0x423338` | A negative budget turns a hunting car to attack for `attack_time x (1 + rand()&3)` | high |
| F11 | `pass` (chance to pass a car in its way) and `patience` (how long a target may pull away before a new plan) (`src/mods/mods.c:187-188`) | Pass roll `0x424E22`; patience test `0x424FCA` | `pass > rand()%100` sets `rec+0x44E`; `patience < rec+0x460` calls the re-plan `0x427838` | medium |
| F12 | Level rules: New York straight chase for melee specials, the 480 section-edge rule on New York and Antarctica; rules on levels 3/5/6/8 (`src/vplus/secret_routes.c:69-71,82-85`, `docs/ARENA_LOADING.md:88`) | `0x4295FC` (`aiShouldChaseDirect`), `0x42CE2C` (`aiNearSectionEdge`), `0x427838` | Level 5 plus the melee set `0x45B3FC`; levels 5 or 6 and `0x1E0`; Hong Kong (8) always, New York by difficulty (1/16, 1/8, 1/4), Paris (3) on high ground | high (5, 6); medium (3, 8) |
| F13 | `aiCarShouldUpdate` (8011B7D8): `r = 1`; outside the demo, wreck state 4 never updates; then a "can't be seen" throttle (`decomp/patches/0001-port-hooks.patch:113-123`, `src/vplus/fixes.c:4656-4662,4807`) | Out-of-line copy `0x459F3C` (no callers); inline copy at `0x45916F` in the AI loop | Same two tests, demo flag `0x502F9C` and wreck state `rec+0x4F1` (= `stats+5`, as the PS1's `+0x501`); nothing else: no throttle | high |
| F14 | AI records `0x854` bytes, stats `+0x4FC`, weapons `+0x808`, position `+0x73C`; `aiCarTargets` (-1 = nearest player); `aiCarCount` (`src/vplus/cars.h:23-38`, `src/vplus/fixes.c:1973,2868-2885`, `src/vplus/secret_routes.c:82-98`) | Records `0x880` bytes from `0xE2110C`; stats `+0x4EC`; weapons `+0x834`; position `+0x728`; targets `0xE200F4`; count `0x50C2B0`; `aiGetTargetCar` `0x45AFC8` | Strides, lookups and the field uses agree; the test kit already reads `0x50C2B0` and the `0xE2110C` records (position, health) | high |
| F15 | (The mod's own feature; it builds on F8, F13, F14) | OPPONENT AI rows: flags `0x12923B1`-`0x12923BB`, `0x12923F8`; 24 wrappers `0xE178B9`-`0xE17AF4`; predicate `0xE1769A` | The rows act only when `[0xE127C4] == 3` and settings mode `== 1`; NO ATTACKING and NO DRIVING leave direct paths open | high (code); behaviour to confirm in game |
| F16 | (No PS1 counterpart documented) | Difficulty branches at `0x4248FC`, `0x43324D`, `0x4250B9`, `0x416DD8`, `0x41A6F9`; dead compares at `0x42325C`, `0x427C1F`, `0x427CEF` | Braking estimate `/8` Easy, `/2` Medium; route speed `x2/3` at 75%, `x6/5` at 140%; three compares whose results are never used | medium (code); meanings are leads |

### F1. The settings block, the difficulty byte and the level byte

- **The settings block is at `0x624EA8`.** The three "start a match" paths pass it to `0x475D34`: `mov eax, 0x624ea8`
  before `call 0x475d34` at `0x477D2D`, `0x477FE3` and `0x48510F`.
- **The difficulty byte is `+0x28` = `0x624ED0`.** `0x475D34` passes it to setDifficulty (F3). The relocations list nine
  references:
  - the options menu reads and writes it (`0x4841AE`, `0x48420B`);
  - the two attract-demo starters `0x477B90` and `0x477E48`, which save it and restore it around their own call of
    `0x475D34` (`0x477C3C`/`0x477DE5`, `0x477EF1`/`0x47809B`; see [Not found / open](#not-found--open));
  - the initialisation (`0x4772D9`);
  - the two checks below.
- **The test kit already uses it.** The kit's `start_match.ps1` sets OPTIONS > DIFFICULTY and checks byte `0x624ED0`
  (0 Easy, 1 Medium, 2 Hard) after every key. Its `lib.ps1` reads `0x624EC7` as the level and `0x624EA8` as the mode.
- **The level byte is `+0x1F` = `0x624EC7`, and the mode byte is `+0` = `0x624EA8`.** These offsets differ from the
  PlayStation's (`+0x18` level, `+36` = `+0x24` difficulty), so the PC settings block is laid out differently. Some
  order survives: the options menu handles `0x624ED1`, the byte after the difficulty, right after it (`0x4841C1`), as
  the PS1's `+37` (the map setting) follows `+36`.

```
00475da7  mov edx, dword ptr [ebp - 0x4c]   ; the settings block (0x624EA8)
00475dac  mov al, byte ptr [edx + 1]
00475daf  call 0x458034
00475db4  xor eax, eax
00475db6  mov al, byte ptr [edx + 0x28]     ; difficulty
00475db9  call 0x45b370                     ; setDifficulty (F3)
```

The rule "Easy only up to level 4" matches OpenTM2's "Easy is raised to Medium from level 5"
(`src/ui/options.c:13005-13008,13039`):

```
0046edd8  mov al, byte ptr [0x624ed0]       ; difficulty
0046eddd  and eax, 0xff
0046ede2  jne 0x46ee01                      ; Medium or Hard: go on
0046ede4  mov al, byte ptr [0x624ec7]       ; level
0046ede9  cmp al, 4
0046edeb  jle 0x46ee01
0046eded  push 0x30                         ; MB_ICONEXCLAMATION
0046edef  push 0x4e208e
0046edf4  push 0x4e208f                     ; "The requested level must be played on medium or hard difficulty.
0046edf9  push esi                          ;  Select OK to change difficulty setting to medium."
0046edfa  call dword ptr cs:[0xc90524]      ; USER32 MessageBoxA
...
0048521b  mov al, byte ptr [0x624ec7]       ; level 4 ...
00485220  cmp al, 4
00485222  jne 0x485177
00485228  mov al, byte ptr [0x624ed0]       ; ... on Easy
0048522d  and eax, 0xff
00485232  jne 0x485177
...
00485242  mov edx, 0x4e2abb                 ; "SHELLDB2\STOP.TIM"
```

Why it matches: OpenTM2 raises a loaded Easy save or password to Medium from level 5, "as the game does for a
password". The PC checks the same boundary (level above 4 on Easy) when a saved game is loaded (`0x46EDD8`).
OpenTM2 does not say that a PS1 Easy tournament stops after level 4. The PC's does: at the end of level 4 on Easy, the
tournament code loads `SHELLDB2\STOP.TIM`, presumably a "stop here" screen, instead of going on to level 5 (the
`inc al` at `0x485180`). The PC message promises the change to Medium, but the message box's answer is ignored and no
write to `0x624ED0` follows it (see [Not found / open](#not-found--open)).

**The mode byte's values.** The same tournament code tells modes 1 and 2 apart after level 8, and the save loader sets
mode 1:

```
004851af  mov al, byte ptr [0x624ea8]       ; after level 8: the mode
004851b4  cmp al, 1
004851b6  jne 0x4851c6
004851b8  mov eax, 0x485290                 ; mode 1: the winner path
...
004851d0  mov edx, 0x4e2acd                 ; otherwise "SHELLDB2\COWIN.TIM"
...
0046ed51  mov ah, 1
0046ed53  mov byte ptr [0x624ea8], ah       ; the save loader 0x46ECB0: mode 1 ...
0046ed59  mov byte ptr [0x624ea9], ah       ; ... and one human player
```

OpenTM2 says the same of the PS1: the winner movies play "in mode 1 only; co-op shows COWIN.TIM instead"
(`src/profile/profile_hooks.c:5-7`). So on the PC too, mode 1 is the one-player tournament. Mode 2, which takes the
same tournament path (`0x485120`-`0x48512A`) and ends on `COWIN.TIM`, is the co-op tournament.

### F2. The level getter

```
00474500  mov al, byte ptr [0x624ea8]       ; settings mode (+0)
00474505  ret
00474508  mov al, byte ptr [0x624ec7]       ; gameGetLevel: the level (+0x1F)
0047450d  ret
```

- **89 direct calls** to `0x474508` in `BEGTEXT`, plus 4 from the mod's sections (`0xE1C4A0`, `0x12A2804`,
  `0x12A2817`, `0x12A282A`). Every level formula and level rule in this pilot calls it (F4, F5, F7, F12).
- **The secret arenas.** `0x467C32`, `0x467C4E` and `0x467C6A` write 10, 11 and 12 to `0x624EC7`. OpenTM2 numbers the
  levels the same way: 1-8 the arenas, 10-12 Swamp, Cyburbia and Roof Tops (`docs/ARENA_LOADING.md:41-44`). The PC's
  arena-file switches agree (`0x47454C`, `0x47460C`: 1 `FREEWAY` ... 8 `HKONG`, 10 `SWAMP`, 11 `BURB`, 12 `SROOF`;
  level 9 falls to the default, where the mod now calls `0xE1A742`).
- **The hook point for every AI level rule found.** OpenTM2 hooks the PS1 getter to make a mod arena play as level 7
  (`src/mods/mod_arena.c:279-285`). On the PC, `0x474508` is the hook point for every AI level rule this pilot found.
  It is not the only reader of the level, and a getter hook would not reach the others. The relocations list 58
  instructions that use `0x624EC7` directly: the getter, 24 writes and 33 other reads. Among them:
  - the in-match code at `0x435534` (in `0x434710`, which the mod calls), which skips the table `0x4E681C` on levels
    11 and 4;
  - the arena-file switches `0x47454C` and `0x47460C`;
  - `0x474440`, which passes level + 1 to the music object `0x626014` ([pilot 09](09-audio-and-music.md));
  - the shell, save and attract-demo code (for example `0x46EDE4`, `0x477C0F`, `0x485177`).

  The mod's own sections have no relocations. A scan of their disassembly finds about 39 direct reads and 3 writes
  (for example `0xE12E4E` sets 9). OpenTM2 limits its own claim the same way: on the PS1 the AI's formulas and
  per-level rules read the getter, while the level events read their own levels (`src/mods/mod_arena.c:8-10`). The PC
  differs there: its level-events switch calls the getter (`0x46C87E`, [pilot 03](03-weapons-and-specials.md)), so a
  global getter hook would change the level events too.

### F3. Difficulty becomes a performance percent for every computer car

setDifficulty stores the difficulty in `0x502F98` (getter `0x45B3DC`; the default is 1 at `0x457469`/`0x457495`; the
test kit's `start_match.ps1` already logs it as "skill"). It then writes a percent into each computer car's stats
block:

```
0045b375  mov dword ptr [0x502f98], eax     ; the match's difficulty
0045b37a  cmp eax, 1
...                                          ; Easy -> esi = 0x4B (75)
0045b386  mov esi, 0x78                     ; Medium -> 120
0045b394  mov esi, 0x8c                     ; Hard -> 140
0045b3a4  mov edx, dword ptr [0x50c2b0]     ; number of computer cars
0045b3b0  mov ebx, 0xe2110c                 ; first AI record
0045b3b5  add ebx, 0x4ec                    ; its stats block
0045b3bb  mov edx, esi
0045b3bd  mov eax, ebx
0045b3bf  call 0x43a93c                     ; stats+0x76 = stats+0x78 = percent, then rescale
0045b3c4  inc ecx
0045b3cb  add ebx, 0x880                    ; next record
```

- **Other readers of the percent.** The getter `0x45B488` returns the same 75/120/140. The computer-car set-up uses it at
  `0x43B2C0`.
- **Human cars get 100.** The human set-up writes `mov eax, 0x64` to `stats+0x76`/`+0x78` at `0x437F02`, before
  `0x43A944`.
- **What the percent scales.** `0x43A944` derives the driving values:
  - **Acceleration force.** `stats+0xB0` = acceleration (`stats+0xA8`) x 5 x percent / 100. It is halved when byte
    `stats+0` is 0.
  - **A steering rate.** `stats+0x62` = `stats+0x5E` (2 for every car) x steering (`stats+0x6C`) x percent / 100.
  - **Frame rate.** The acceleration values (`stats+0xAC`, `stats+0xB0`) are then rescaled from 60 frames per second
    to the actual rate (`0x4931DC`).
- **The route speed.** `0x43324D` (in `0x433000`) multiplies the route speed `rec+0x478` by 2/3 at 75% and by 6/5 at
  140%. Before that, `0x433000` sets `rec+0x478` to 1/2, 2/3, 1, 3/2 or 2 times `stats+0x2A` according to the car's
  state (the flag `rec+0x446` and the words `rec+0x46E`, `rec+0x470` and `rec+0x480`), raises it to at least 160
  (`0x433234`), then scales it by the percent. The entry with `DL = 0` (`0x4332B7`) sets 2 x `stats+0x2A` and skips
  both the minimum and the scaling.
  - That code compares the percent with exactly `0x4B`, `0x78` and `0x8C`. A new percent value would skip it.

```
0043321b  lea eax, [edx*4]                  ; one of the cases: |word rec+0x480| >= 0x505
00433222  sub eax, edx                      ; 3 x stats+0x2A
0043322b  sar eax, 1                        ; / 2
0043322d  mov word ptr [ebx + 0x478], ax
00433234  mov eax, dword ptr [ebx + 0x476]
0043323a  sar eax, 0x10                     ; route speed rec+0x478
0043323d  cmp eax, 0xa0
00433242  jge 0x43324d
00433244  mov word ptr [ebx + 0x478], 0xa0  ; at least 160
0043324d  call 0x45b488                     ; the percent: x2/3 at 0x4B, x6/5 at 0x8C
...
004332b7  mov ax, word ptr [eax + 0x516]    ; the entry with DL = 0:
004332be  add eax, eax                      ; 2 x stats+0x2A,
004332c0  mov word ptr [ebx + 0x478], ax    ; no minimum, no scaling
```

Why it matters: measured against its own car stats, an Easy computer car gets 75% of its acceleration force and
steering rate, a Medium one 120% and a Hard one 140%. OpenTM2 does not describe this table, so it may be PC-only.
Checking that needs the decomp (H01).

### F4. The fire interval

```
00447b75  call 0x45b3dc                     ; difficulty
00447b7a  cmp eax, 2
00447b7d  jge 0x447b88                      ; at most 2
00447b7f  call 0x45b3dc
00447b84  mov ecx, eax
00447b8d  call 0x474508                     ; level
00447b92  movsx eax, al
00447b95  mov edx, 0x12c                    ; 300
00447b9a  shl eax, 2                        ; 4 * level
00447b9d  sub edx, eax
00447b9f  mov eax, edx
00447ba3  sar eax, cl                       ; >> difficulty
00447baa  mov dword ptr [0x4ffed8], eax     ; the fire interval
```

- **Where it is used.** The computer car's fire step reloads its weapon cooldown from it when the cooldown is below 1:

```
0043e8a0  mov eax, dword ptr [ebx + 0x858]
0043e8a6  sar eax, 0x10                     ; cooldown word rec+0x85A (weapons block +0x26)
0043e8ad  cmp eax, 1
0043e8b0  jge 0x43e8bf
0043e8b2  mov ax, word ptr [0x4ffed8]
0043e8b8  mov word ptr [ebx + 0x85a], ax
```

- **How it counts down.** The weapon tick `0x4401FC` subtracts the frame's ticks from weapons block `+0x26`
  (`0x440394`); for a computer car the block is `rec+0x834` (`0x440272`). The tick also reads the interval
  (`0x4402A0`), as does `0x4434D0`. Two more reads (`0x43F6E5`, `0x43F78C`) sit in `0x43F5D8`, an unreferenced copy of
  the fire roll. The indexed writes `[eax + 0x4FFED8]` (`0x44E07D` and three others) start at `eax = 4`, past the
  variable.
- **Values.** On Medium, level 1, the interval is `(300 - 4) >> 1 = 148` ticks.
- **The difference from OpenTM2.** The shape `(base - 4*level) >> difficulty` is exactly the one OpenTM2 quotes
  (`docs/ARENA_LOADING.md:82`, decomp `D/round_reset.c:74`), but the base is `0x12C` = 300, not 80. A changed
  constant on the PC is the likelier reading. OpenTM2 adds that the formula "goes wrong at 20 or more", which is
  exactly where `80 - 4*level` reaches 0, and 300 is not a whole multiple of 80. With 300 the value reaches 0 only at
  level 75. The PS1 base still needs the decomp to settle, so the confidence is medium.

### F5. The fire chance

`0x4102F4` runs once per computer car at set-up (call at `0x458463`). It fills the car's weapons block (`rec+0x834`):
the fire chance at `+0x0A`, and two per-car table pointers at `+0x38`/`+0x3C`. The tables are in `DGROUP`,
`0x4E64DC`-`0x4E6643`, 12 bytes each.

```
004102fd  call 0x474508                     ; level
00410302  mov ch, al
00410304  call 0x45b3dc                     ; difficulty
00410309  mov dword ptr [esp], eax
0041030f  mov ah, 0xc
00410311  mul ah                            ; 12 * difficulty
00410313  mov cl, al
00410315  mov al, ch
00410317  mov ah, 3
00410319  mul ah                            ; 3 * level
0041031b  lea edx, [ebx + 0x834]            ; weapons block
00410321  mov bx, word ptr [ebx + 0x30]     ; car type code
00410325  mov ah, al
00410329  add al, 0x11                      ; 17 + 3 * level
...
004103de  mov al, ah                        ; Warthog (0x40): 22 + 3L + 12D
004103e7  add al, 0x16
004103f0  add al, cl
004103f2  mov byte ptr [edx + 0xa], al      ; fire chance
...
0041058d  call 0x474508
00410592  cmp al, 6
00410594  je 0x41059f
00410596  call 0x474508
0041059b  cmp al, 5
0041059d  jne 0x4105a3
0041059f  add byte ptr [edx + 0xa], 0x2d    ; +45 on levels 5 and 6
004105a3  call 0x45c338                     ; game mode
004105a8  cmp eax, 2
004105ab  jne 0x4105b1
004105ad  add byte ptr [edx + 0xa], 0xf     ; +15 in mode 2
004105b1  call 0x45c338
004105b6  cmp eax, 3
004105b9  jne 0x4105c9
004105bb  call 0x45b078                     ; computer cars so far
004105c0  cmp eax, 1
004105c3  jne 0x4105c9
004105c5  mov byte ptr [edx + 0xa], 0x64    ; mode 3, the first car: 100
004105c9  ...                               ; cap at 100
```

| Car (type code) | Fire chance before the level/mode bonuses |
|---|---|
| Sweet Tooth (`0x10`), Minion (`0xE0`), Dark Tooth (`0xF0`) | 80, fixed |
| Roadkill (`0x90`), Shadow (`0xD0`) | `30 + 3L + 12D` |
| Warthog (`0x40`) | `22 + 3L + 12D` |
| Mr. Slam (`0xC0`) | `20 + 3L + 12D` |
| Hammerhead, Outlaw 2, Mr. Grimm, Grasshopper, Thumper, Spectre, Twister, Axel | `17 + 3L + 12D` |

Why it matches:

- **The field.** `rec+0x83E` is weapons block `+0x0A`, OpenTM2's fire chance (`src/vplus/fixes.c:2885`).
- **The Challenge Match rule.** OpenTM2 notes that "the game's first computer car there always gets 100, any car"
  (`docs/MODDING.md:52-53`). On the PC, the car count `0x50C2B0` is raised before each new computer car is set up
  (`0x4583A4`-`0x4583B2`), so "count is 1 in mode 3" means "the first car of a Challenge Match".
- **`3*level`.** This is the exe's only `3*level` computation found next to a level read, so it is the best candidate
  for OpenTM2's "AI strength `3*level`" (`docs/ARENA_LOADING.md:83`).
- **The game modes.** Mode 3 is then the Challenge Match, and mode 2 the co-op tournament, as on the PS1
  (`src/ui/options.c:13000,13040`); F1 has the PC's own evidence for modes 1 and 2. The mode comes from settings `+0`
  through `0x45C328` (`0x502FA4`; the test kit already logs it as "mode").
- **The mod's mode hook.** In the x97n exe, the call at `0x475D84` goes to the mod's `0xE1C180`. It calls
  `0x45C328`, then forces `[0x502FA4] = 2` when the mod's byte `[0x129C000]` is 2, settings `+1` (`0x624EA9`, the
  number of human players, [pilot 06](06-car-slots-and-car-files.md) F10) is 2 and `0x4632B0()` returns 0. It leaves
  the demo flag as `0x45C328` set it. So the `+15` also applies to the games this hook moves to mode 2.

```
00475d81  movsx eax, byte ptr [eax]         ; settings +0, the mode
00475d84  call 0xe1c180                     ; the mod's hook
...
00e1c180  call 0x45c328                     ; [0x502FA4] = mode, [0x502F9C] = (mode == 0)
00e1c185  cmp byte ptr [0x129c000], 2
00e1c18c  jne 0xe1c1ac
00e1c18e  cmp byte ptr [0x624ea9], 2        ; two human players
00e1c195  jne 0xe1c1ac
00e1c198  call 0x4632b0
00e1c19d  test al, al
00e1c1a0  jne 0xe1c1ac
00e1c1a2  mov dword ptr [0x502fa4], 2       ; forced mode 2
00e1c1ac  ret
```

### F6. The fire decision

`0x410010` is the computer car's weapon step:

- It acts when the car has a target (`rec+0x32`) or is Dark Tooth.
- While the cooldown `rec+0x85A` is above 1, it calls the fire roll `0x43E6E0` with `EDX = 0`.
- Otherwise it first picks a weapon, then calls the fire roll (`0x41019C`):
  - It rolls `rand()/328` (0-99) against a per-car weight table: weapons block `+0x38` when byte `rec+0xC8` is 0,
    `+0x3C` when it is 1. These two tables plausibly mean "target ahead" and "target behind", like the
    `ai_special_ahead`/`ai_special_behind` chances of OpenTM2's special templates
    (`assets/mods/characters/_TEMPLATE/GUIDE.txt:121-122`). That reading is a lead.
  - It stores the choice in `rec+0x841` (weapons `+0x0D`), for example at `0x4100A8` and `0x41013A`.

The fire roll:

```
0043e7ae  mov ecx, 4
0043e7b3  mov dl, byte ptr [eax + 0x32]     ; has a target?
0043e7ba  je 0x43e966
0043e7c0  cmp byte ptr [eax + 0x35], 0      ; (result never used)
0043e7c4  cmp byte ptr [ebx + 0x36], 0      ; range band flags: n = 4, 3, 2, 1
...
0043e7f0  cmp eax, 0x88                     ; |word rec+0x20| < 136,
0043e7f7  cmp dword ptr [ebx + 0x28], 0xfa0 ; distance rec+0x28 < 4000
0043e800  cmp byte ptr [ebx + 0x71], 0      ; and byte rec+0x71 == 0:
0043e806  mov byte ptr [ebx + 0x5c], 1      ; a third control byte (meaning not traced)
0043e80a  mov eax, dword ptr [ebx + 0x1e]
0043e80d  sar eax, 0x10                     ; word rec+0x20, absolute value
...
0043e817  lea eax, [ecx*8]
0043e81e  sub eax, ecx
0043e820  shl eax, 4
0043e823  add eax, ecx                      ; 113 * n
0043e825  cmp esi, eax
0043e827  jge 0x43e8bf                      ; outside the aim window: no roll
0043e82d  movzx ebp, byte ptr [ebx + 0x83e] ; fire chance (F5)
0043e834  call 0x4899c2                     ; rand()
0043e83b  mov esi, 0x148
0043e843  idiv esi                          ; rand() / 328 = 0..99 (the quotient)
0043e845  cmp ebp, eax
0043e847  jle 0x43e8a0                      ; no: reload the cooldown (F4)
0043e849  mov eax, dword ptr [ebx + 0x83e]
0043e84f  sar eax, 0x18                     ; selected weapon rec+0x841 (weapons +0x0D)
0043e859  cmp eax, 8
0043e85c  jge 0x43e868
0043e85e  mov byte ptr [ebx + 0x5d], 0
0043e862  mov byte ptr [ebx + 0x5b], 1      ; fire
0043e868  mov byte ptr [ebx + 0x5d], 1      ; (weapon 8 or more) the other fire byte
0043e86c  mov byte ptr [ebx + 0x5b], 0
```

Why it matches:

- **Weapons-block offsets.** They line up with the PS1's: fire chance `+0x0A`, selected weapon `+0x0D`, cooldown `+0x26`
  (PS1 `0x82E - 0x808 = 0x26`).
- **The two fire bytes.** They are 2 apart, as OpenTM2's FIRE `+0x44+0x1A` and FIRE_SPECIAL `+0x44+0x1C`. On the PC
  they sit 3 bytes earlier (`rec+0x5B`, `rec+0x5D`).
- **Aiming.** The aim window comes from the range-band flags `rec+0x35`-`rec+0x38`, which `0x4230B7`-`0x423150` set by
  comparing the target distance `rec+0x28` with four thresholds (`rec+0x18`-`rec+0x1E`).
- **The random number generator.** `rand()` at `0x4899C2` is the classic C library generator:
  `seed * 0x41C64E6D + 0x3039`, returning bits 16-30. It is called from 417 places in `BEGTEXT`.
- **A third byte.** Before the aim window, the roll also sets byte `rec+0x5C` = 1 (`0x43E806`) when `|rec+0x20|` is
  below 136, the distance `rec+0x28` is below 4000 and byte `rec+0x71` is 0. It sits between the two fire bytes.
  OpenTM2 names no block `+0x1B`, so its meaning is open; the in-game checks should log it with the fire bytes.

### F7. The two fire timers

```
004239e2  cmp byte ptr [esi + 0x37], 0      ; range band byte rec+0x37 set?
004239e6  je 0x423a49
...
00423a0c  cmp eax, 0x38                     ; lined up (|offset| < 56)
00423a0f  jge 0x423a49
00423a11  call 0x474508                     ; level
00423a16  movsx edx, al
00423a19  mov eax, 8
00423a1e  sub eax, edx                      ; 8 - level
00423a20  mov edx, eax
00423a22  shl eax, 4
00423a25  sub eax, edx                      ; x 15
00423a27  mov edx, dword ptr [esi + 0x868]
00423a2d  shl eax, 2                        ; x 4 = x 60
00423a30  sar edx, 0x10                     ; counter word rec+0x86A
00423a33  add eax, 0xb4                     ; + 180
00423a38  cmp edx, eax
00423a3a  jle 0x423a49
00423a3c  mov byte ptr [esi + 0x5b], 1      ; fire
00423a40  mov word ptr [esi + 0x85a], 0     ; cooldown cleared
...
00423cbf  cmp dword ptr [edi + 0x28], 0xc80 ; target farther than 3200
00423cc6  jle 0x425017
00423ccc  call 0x474508                     ; (8 - level) * 60 ...
00423cee  add eax, 0x78                     ; ... + 120
00423cf1  cmp edx, eax
00423cf3  jle 0x423d8d                      ; not yet: counter += ticks (0x423D92)
00423cf9  call 0x474508
00423cfe  cmp al, 8                         ; Hong Kong or Hammerhead (0x20): pick weapon 6/5/2/1
...
00423d72  mov word ptr [edi + 0x86a], 0
00423d7b  mov byte ptr [edi + 0x5b], 1      ; fire
00423d7f  mov word ptr [edi + 0x85a], 0
```

- **Why it matches.** OpenTM2 names exactly these two timers, `(8 - level) * 60 + 180` and `+ 120`, inside
  `aiMovementUpdate` (`src/mods/mod_arena.c:272-276`). For Holland (level 7) they give 240 and 180, the values it
  quotes.
- **The first timer's other conditions.** It runs only when the range band byte `rec+0x37` is set (`0x4239E2`) and
  the car is lined up (`|offset| < 56`).
- **Levels past 8.** The PC code has the same weakness, in both timers.
  - The first threshold is 0 at Cyburbia (11). This timer never resets the counter, so there a lined-up car fires
    whenever `rec+0x86A` is above 0. Roof Tops (12) gives `-240 + 180 = -60`, so a lined-up car fires every frame.
  - The long-range threshold, `(8 - L)*60 + 120`, is already 0 at Swamp (10). After each shot the counter is reset
    and needs one frame of ticks, so a far target is fired at every other frame. From level 11 the threshold is
    negative, so a far target is fired at every frame.
  - OpenTM2 reports the same on the PS1 (Roof Tops fired every frame, Cyburbia "now and then") and fixes it by reading
    levels past 8 as 7 inside that function (`src/mods/mod_arena.c:272-276`).
- **Copies.** `0x427DD8` holds a copy of the `+120` long-range timer at `0x428156`: it follows
  `cmp dword ptr [ebx + 0x28], 0xc80` and adds `0x78` (`0x428178`). On firing it also sets `rec+0x5B` (`0x428205`) and
  clears the cooldown (`0x428209`). The update calls it directly at `0x424678`; its two other callers (`0x426BD2`,
  `0x428B70`) sit in the unreferenced functions `0x425AB0` and `0x428994`. `0x425AB0` also holds copies of both timers
  (`0x425FAC`, `+0xB4`; `0x426261`, `+0x78`).

### F8. `0x422E08` contains the PS1's `aiMovementUpdate`

- **The loop.** `0x458470` loops over the computer cars, 0x880 bytes apart from `0xE2110C`. For each car that passes
  the gate (F13), it calls `0x422E08`: originally at `0x4591B2`, now through the mod's wrapper `0xE178D1`.
- **The only call.** The one other direct call of `0x422E08` (`0x45AAC9`) is in `0x45AAC4`, which has no callers,
  pointers or relocations.
- **Its size.** `0x422E08` runs to the `ret` at `0x425477`: about 9,840 bytes, with no call target inside it.
  OpenTM2's inventory gives 1,484 bytes for the PS1's 800E8F38 and 888 bytes for the separate mood function 800E8A84
  (`docs/recomp_inventory.json:6648-6650,6660-6662`). So the PC function holds the counterpart of `aiMovementUpdate`
  plus other code the compiler inlined, the mood roll among it. Which other PS1 functions it holds is open.
- **What it holds.**
  - F7's two fire timers, at `0x423A11` and `0x423CCC`. OpenTM2 places both in `aiMovementUpdate`
    (`src/mods/mod_arena.c:272-276`, `src/vplus/secret_routes.c:118-139`).
  - The mood roll, inline (F9).
  - The New York chase rule `0x4295FC`, called through wrapper `0xE17979` at `0x423DE9` and `0x424CD4`.
  - The section-edge rule `0x42CE2C`, called through wrapper `0xE179C1` at `0x4238BA`.
  - The weapon step `0x410010`, called through the mod's throttle `0xE17863` at `0x4234A2` and `0x42350A`.
  - The car's position, `rec+0x728` (`0x424BD2`).
- **The level-rule calls are a PC observation.** OpenTM2 does not say that 800E8F38 calls `aiShouldChaseDirect` or
  `aiNearSectionEdge`; it hooks those two separately (`src/vplus/secret_routes.c:105-117,140-146`).
- **After the call.** The loop copies the position (`rec+0x728`-`rec+0x730`) and the angles (`rec+0x734`-`rec+0x73C`)
  into the car's render object (`0x4591B7`-`0x45920A`).

This makes `0x4591B2` the PC's single "update this computer car" call site, the hook point the subsystem notes asked
for (N4).

### F9. The mood roll

The live mood code is inline in `0x422E08`. An equivalent out-of-line function, `0x425818`-`0x4259EB` (the same
steps with other registers, without the weapon-step call), has no callers, pointers or relocations. It is probably
the PS1's separate `aiUpdateMood`, left in the exe after the compiler inlined it.

```
0042332d  movsx eax, byte ptr [ebp + 1]     ; mood
00423333  cmp eax, 1
00423336  jg 0x423375
00423338  mov eax, dword ptr [ebp + 0x576]
0042333e  sar eax, 0x10                     ; retaliation budget stats+0x8C (F10)
00423341  test eax, eax
00423343  jge 0x423375
00423345  mov byte ptr [ebp + 1], 2         ; hit too often: attack
...                                          ; time = attack_time * (1 + (rand() & 3))
00423375  call 0x4931d4                     ; ticks this frame
0042337a  mov di, word ptr [esi + 0x10]
0042337e  add edi, eax
00423384  mov word ptr [esi + 0x10], di     ; clock += ticks
00423388  cmp di, dx                        ; clock > time (word +0x12)?
0042338b  jle 0x4234ac
00423391  mov edx, dword ptr [esi + 0x58c]  ; health stats+0xA0
...                                          ; pct = min(100, health * 100 / armor stats+0x3A)
004233c4  mov edx, dword ptr [esi + 0x566]
004233ca  sar edx, 0x10                     ; hunt stats+0x7C
...                                          ; hunt*pct/100 + hunt_hurt(+0x7E)*(100-pct)/100
00423404  mov word ptr [esi + 0x570], ax    ; blended hunt -> stats+0x84
0042340b  call 0x4899c2
00423412  mov ecx, 0x64
0042341a  idiv ecx                          ; r = rand() % 100
...
0042342f  mov ax, word ptr [esi + 0x572]    ; hunt_time stats+0x86
00423436  mov byte ptr [esi + 1], 1         ; r < hunt: mood 1
...                                          ; attack blended from +0x80/+0x82 the same way
00423478  mov ax, word ptr [esi + 0x574]    ; attack_time stats+0x88
0042347f  mov byte ptr [esi + 1], 2         ; r < hunt + attack: mood 2
00423485  mov ax, word ptr [esi + 0x576]    ; flee_time stats+0x8A
0042348c  mov byte ptr [esi + 1], 3         ; else: mood 3
00423490  mov word ptr [esi + 0x12], ax     ; time
00423494  mov word ptr [esi + 0xe], 0
0042349a  mov word ptr [esi + 0x10], 0      ; clock = 0
004234a2  call 0xe17863                     ; weapon step (originally 0x410010)
```

Why it matches:

- **Record offsets.** They are the PS1's: mood `+0x01`, clock `+0x10`, time `+0x12`
  (`src/vplus/fixes.c:5447-5458`).
- **Hunt time.** OpenTM2 restores the hunt time from `+0x582`, which is PS1 `stats+0x86` (`0x4FC + 0x86`). The PC
  reads `stats+0x86` (`rec+0x572`).
- **The rule.** It is the one OpenTM2 describes (`src/mods/mods.c:175-177`): hunt, attack or else flee, with chances
  blended from the full-health to the hurt values.
- **The car's health.** It is `stats+0xA0` on the PC. On the PS1 it is `stats+0xA4` (`rec+0x5A0`,
  `src/vplus/fixes.c:3478`). That is 4 bytes earlier, like the acceleration in pilot 01.
- **The mood names.** OpenTM2 also describes the moods by what they do: 1 hunt, 2 "away", 3 a random route node
  (`src/vplus/fixes.c:3468-3473`).
- **Mood 0.** It is the start. It turns into mood 2 when the target comes within 1200 and inside an angle window of
  `0x21340 / distance` (`0x4234AC`-`0x423504`).

### F10. The retaliation budget

The stats function's tail (pilot 01's `0x43846C`) computes the budget after the acceleration rescale. The damage code
`0x4210E4` lowers it by the same amount as the health:

```
004385ae  mov edx, dword ptr [ecx + 0x38]
004385b1  mov eax, dword ptr [ecx + 0x8c]
004385b7  sar edx, 0x10                     ; armor stats+0x3A
004385ba  sar eax, 0x10                     ; retaliate stats+0x8E
004385bd  imul edx, eax
004385c0  mov ebx, 0x64
004385ca  idiv ebx
004385cc  mov word ptr [ecx + 0x14], 0x3c
004385d2  mov word ptr [ecx + 0x8c], ax     ; budget = armor * retaliate / 100
004385d9  mov ax, word ptr [ecx + 0x7c]
004385dd  mov word ptr [ecx + 0x84], ax     ; blended hunt starts as hunt
...
004214b7  mov eax, dword ptr [esp + 0x82]
004214be  sar eax, 0x10                     ; a stack argument, presumably the attacker's index
004214c1  test eax, eax
004214c3  jl 0x4214da                       ; below 0: neither write
004214c5  mov eax, dword ptr [esp + 0x60]
004214c9  sub dword ptr [ebp + 0xa0], eax   ; health -= damage
004214cf  mov eax, dword ptr [esp + 0x60]
004214d3  sub word ptr [ebp + 0x8c], ax     ; budget -= damage
```

- **When the budget drops.** Both writes need that stack word to be 0 or more. A second branch (`0x4214A4`-`0x4214AF`),
  which goes through the mod's code `0x12AF000`, lowers the health alone.
- **The mod's stats hook.** In the x97n exe, the budget is computed after the mod's hook on the stats tail
  (`0x438547 -> 0xE11700`, back at `0x43854D`). The hook can replace the armor and the top speed from its table
  `0xE1B3C0` (records whose flag bit 0 is set), so the budget uses the armor as the hook leaves it.

Why it matches: "the share of its health it takes from one car before attacking it" (`src/mods/mods.c:186`) is exactly
`armor x retaliate / 100`. OpenTM2 checked "the derived retaliation budget in the record" for mod characters
(`docs/MODDING.md:50-51`). The mood code turns a hunting car to attack once the budget goes negative (F9).

### F11. Pass and patience

```
00424e08  cmp byte ptr [edi + 0x44e], 0     ; only while rec+0x44E is 0
00424e0f  jne 0x424e3e
00424e11  call 0x4899c2
00424e18  mov ebx, 0x64
00424e20  idiv ebx                          ; rand() % 100
00424e22  mov eax, dword ptr [edi + 0x57a]
00424e28  sar eax, 0x10                     ; pass stats+0x90
00424e2b  cmp eax, edx
00424e2d  jle 0x424e3e
00424e38  mov byte ptr [edi + 0x44e], bl    ; try to pass
...
00424fbb  cmp byte ptr [esi + 0x33], 0      ; byte rec+0x33 set
00424fbf  je 0x425017
00424fc1  movsx eax, byte ptr [esi + 1]
00424fc5  cmp eax, 1                        ; mood 0 or 1
00424fc8  jg 0x425017
00424fca  mov cx, word ptr [esi + 0x510]    ; patience stats+0x24
00424fd1  cmp cx, word ptr [esi + 0x460]
00424fd8  jge 0x425017
00424fda  cmp byte ptr [esi + 0xc8], 1      ; byte rec+0xC8 == 1
00424fe1  jne 0x425017
00424fe3  mov eax, dword ptr [esi + 0x46c]
00424fe9  sar eax, 0x10                     ; word rec+0x46E above 0
00424fec  test eax, eax
00424fee  jle 0x425017
00424ff0  mov eax, esi
00424ff2  call 0xe17949                     ; re-plan (originally 0x427838)
```

- **Why it matches.** The fields are the documented ones (`src/mods/mods.c:187-188`): a percent chance to pass, and a
  patience compared with a growing value.
- **Other conditions.** The pass roll runs only while `rec+0x44E` is 0. The re-plan call also needs byte `rec+0x33`
  set, mood 0 or 1, byte `rec+0xC8` = 1 and word `rec+0x46E` above 0, so an in-game check must log those too.
- **Open part.** What `rec+0x460` counts (presumably the time the target has pulled away) is inferred, not proven.

### F12. The level rules

**New York straight chase** (`0x4295FC`, the PS1's `aiShouldChaseDirect`):

```
0042964c  call 0x474508
00429651  cmp al, 5                         ; New York
00429653  jne 0x429682
00429655  mov eax, dword ptr [ebx + 0x2e]
00429658  sar eax, 0x10                     ; car type
0042965b  call 0x45b3fc                     ; melee special? 0x00, 0x30, 0x70, 0xA0, 0xB0, 0xC0
00429660  test al, al
00429662  je 0x429677
00429664  mov eax, dword ptr [ebx + 0x45c]
0042966a  sar eax, 0x10                     ; own section rec+0x45E
0042966d  cmp edi, eax                      ; the target's section
0042966f  jne 0x42967a                      ; elsewhere: keep the flag as it is
00429671  mov byte ptr [ebx + 0x39], 1      ; straight chase
00429677  mov byte ptr [ebx + 0x39], al     ; not melee: cleared
```

- **The melee set.** Outlaw 2, Thumper, Twister, Axel and Mr. Slam, the short-range specials, plus code `0x00`.
- **Why it matches.** OpenTM2 says "New York: a straight chase only for a melee special on the target's point", and
  that "the New York branch never clears it" for melee cars (`src/vplus/secret_routes.c:69-70,82-85`). The PC sets
  the flag only on the target's section and never clears it for a melee car.

**Section edges on New York and Antarctica** (`0x42CE2C`, the PS1's `aiNearSectionEdge`):

```
0042ce3c  call 0x474508
0042ce41  cmp al, 5
0042ce43  je 0x42ce52
0042ce45  call 0x474508
0042ce4a  cmp al, 6
0042ce4c  jne 0x42cf05                      ; other levels: never near an edge
...                                          ; distances to the section's edges (GRP tables at 0x4FCA24...)
0042cef9  cmp ebx, 0x1e0                    ; 480
0042ceff  jge 0x42cf05
0042cf01  mov byte ptr [esp], 1
```

Why it matches: "New York and Antarctica: braking within 480 of a section's edge"
(`src/vplus/secret_routes.c:70-71`).

**The re-plan's straight-chase flag** (`rec+0x449`, in `0x427838`):

```
0042795b  cmp edx, dword ptr [ebx + 0x28]   ; a distance test on rec+0x28 ...
0042795e  jle 0x427a4e                      ; ... else rec+0x449 = 0 (0x427A4E)
00427964  test esi, esi
00427966  je 0x427a4e
0042796c  mov cl, byte ptr [ebx + 0x449]
00427972  test cl, cl
00427974  jne 0x427a1c                      ; already set: kept
0042797a  call 0x474508
0042797f  cmp al, 8
00427981  jne 0x42798a
00427983  mov cl, 1                         ; Hong Kong (8): always
...
00427990  call 0x45b3fc                     ; melee cars: not here
0042799d  call 0x474508
004279a2  cmp al, 5
004279a4  jne 0x4279e5
004279a6  call 0x45b3dc                     ; New York, by difficulty:
004279b5  and eax, 0xf                      ;   Easy   (rand() & 15) == 1   1 in 16
004279ca  and eax, 7                        ;   Medium (rand() & 7) == 1    1 in 8
004279da  and eax, 3                        ;   Hard   (rand() & 3) == 1    1 in 4
004279e5  call 0x474508
004279ea  cmp al, 3                         ; Paris:
004279ee  cmp dword ptr [ebx + 0x730], 0x190 ;  height above 400
00427a05  cmp eax, 0x190                    ;   and |word rec+0x26| < 400
00427a0c  call 0x4899c2                     ;   1 in 2
00427a16  mov byte ptr [ebx + 0x449], cl
...
00427a45  call 0x4899c2                     ; a rand() whose result is discarded
00427a4a  test al, 1
00427a4c  jmp 0x427a55
```

The block runs only when `rec+0x449` is still 0 and the tests at `0x42795B`-`0x427966` pass (a distance on
`rec+0x28`, and `ESI` not 0); otherwise the flag is kept or cleared. The `rand()` at `0x427A45` still advances the
generator, which matters for repeatable runs.

Why it matches: OpenTM2 lists AI rules on levels 3, 5, 6 and 8 (`docs/ARENA_LOADING.md:88`, decomp
`D/ai_route_helpers.c:249` and `D/ai_steps.c:747-771`). These are exactly the levels the PC keys on (F5 adds `+45` on 5
and 6). OpenTM2 does not give the details, so this part is medium.

### F13. The update gate has no visibility throttle

The PC keeps an out-of-line `aiCarShouldUpdate(i)` that nothing calls, and the same test inline in the AI loop:

```
00459f3c  push ebx                          ; aiCarShouldUpdate(i), no callers
00459f3e  mov dl, 1                         ; r = 1
00459f40  cmp byte ptr [0x502f9c], 0        ; demo?
00459f47  jne 0x459f63
00459f49  mov ebx, eax
00459f4b  shl eax, 4
00459f4e  add eax, ebx
00459f50  shl eax, 7                        ; i * 0x880
00459f53  mov eax, dword ptr [eax + 0xe215fa]
00459f59  sar eax, 0x18                     ; wreck state rec+0x4F1 (stats+5)
00459f5c  cmp eax, 4
00459f5f  jne 0x459f63
00459f61  xor dl, dl                        ; wrecked: no update
00459f63  mov al, dl
00459f67  ret
...
0045916f  mov al, 1                         ; the inline copy in the loop
00459171  cmp byte ptr [0x502f9c], 0
00459178  jne 0x45918a
0045917a  mov edx, dword ptr [esi + 0xe215fa]
00459180  sar edx, 0x18
00459183  cmp edx, 4
00459186  jne 0x45918a
00459188  xor al, al
0045918a  test al, al
0045918c  je 0x459226                       ; skipped: counts frames in rec+0xC
...
004591b2  call 0xe178d1                     ; the AI update (F8), via the mod's FREEZE ALL wrapper
```

The demo flag is set by `0x45C328`: `[0x502FA4] = mode`, `[0x502F9C] = (mode == 0)`. In the x97n exe the mod's
hook `0xE1C180` calls it and may then change the mode alone (F5).

- **Why it matches.** The PS1 C begins `u8 r = 1; ... if (gameAttractDemoMode == 0) { if (aiCars[i].wreck_state == 4)
  goto no;` (`decomp/patches/0001-port-hooks.patch:113-123`). The wreck state is `+0x501` = PS1 `stats+5`
  (`src/vplus/fixes.c:4807`). On the PC it is `rec+0x4F1` = PC `stats+5`.
- **No throttle.** The PS1 function goes on to a "can't be seen" throttle (`src/vplus/fixes.c:4661`). The PC function
  ends right after the wreck test, and the inline copy has nothing between `0x45916F` and `0x45918C`.
- **What it means.** On the PC, every live computer car updates every frame. That is what OpenTM2's AI vs AI mode has
  to force on the PS1.

### F14. Records, counts and targets

| Item | PS1 (OpenTM2) | PC exe | PC evidence |
|---|---|---|---|
| AI record size | `0x854` (`src/vplus/cars.h:24`) | `0x880` | `add ebx, 0x880` (`0x45B3CB`); `i*17*128` (`0x45AFE3`-`0x45AFED`) |
| AI records | `0x80188B5C` (`src/vplus/cars.h:38`) | `0xE2110C`, where the mod moved the array (its INFIGHTING code handles up to 16 cars) | `mov ebp, 0xe2110c` (`0x459161`); the kit's `lib.ps1` already reads these records (position `+0x728`/`+0x72C`/`+0x730`, health `+0x58C`, full health word `+0x526`, read as `+0x524 >> 16`) |
| Computer car count | `0x8018101C` (`src/vplus/fixes.c:1973`) | `0x50C2B0`, getter `0x45B078` | Loop bounds in `0x45B3A4`, `0x459151`; the kit already reads it |
| Stats block | `rec+0x4FC` (`src/vplus/fixes.c:2879`) | `rec+0x4EC` | `add ebx, 0x4ec` (`0x45B3B5`); `lea esi, [ecx + 0x4ec]` (`0x43B2B5`) |
| Weapons block | `rec+0x808` (`src/vplus/fixes.c:2885`) | `rec+0x834` | `lea edx, [ebx + 0x834]` (`0x41031B`) |
| Position x, y, z | `rec+0x73C/0x740/0x744` (`src/vplus/fixes.c:2875`) | `rec+0x728/0x72C/0x730` | passed to the nearest-human search (`0x45AFF4`); copied to the render object (`0x4591E1`-`0x45920A`) |
| Section (route group) | `rec+0x46A` (`src/vplus/secret_routes.c:91`) | word `rec+0x45E` | indexes the GRP tables in `0x42CE52`; compared with the target's in `0x429664` |
| Target table | `aiCarTargets` `0x801879FC`, -1 = nearest player (`src/vplus/secret_routes.c:90`) | `0xE200F4` | `0x45AFC8`: -1 -> nearest human car (`0x5030A8 + n*0x898`, flag 1), else that AI record (flag 0) |
| Human cars | `0x814`-byte records (`src/vplus/cars.h:23`) | `0x898`-byte records from `0x5030A8`, stats `+0x138` | `0x45AFBC`; the kit's `$CAR` range `0x5030A8`-`0x5097C8` is 12 of them |

The PC code already handles a computer car whose target is another computer car (`0x45B00C`). That is the basis of the
mod's INFIGHTING row (F15).

### F15. The mod's OPPONENT AI rows (N4)

The DEBUG page's OPPONENT AI rows toggle the bytes `0x12923B0 + table[row]`. The table is at `0xE17DC0`
(`01 02 0B 04 06 07 08 09 0A 03`) and the toggle at `0xE177A3`. Each flag gates direct calls that the mod rerouted to a
wrapper:

```
00e1769a  cmp byte ptr [0xe127c4], 3        ; the mod's own mode byte (screens SHELLDB2\MODE0-3.TIM)
00e176a1  jne 0xe176aa
00e176a3  cmp byte ptr [0x624ea8], 1        ; the settings mode byte (F1)
00e176aa  ret                               ; ZF = both hold
00e178d1  cmp byte ptr [0x12923b9], 0       ; FREEZE ALL
00e178d8  je 0xe178e4
00e178da  call 0xe1769a
00e178df  jne 0xe178e4                      ; predicate false: run the original anyway
00e178e1  xor eax, eax
00e178e3  ret
00e178e4  jmp 0x422e08                      ; the AI update (F8)
```

| Row | Flag | What it gates (wrapper -> original, call sites) | Paths left open |
|---|---|---|---|
| LESS GUNFIRE | `0x12923B1` | `0x425674` (`0x423174`), `0x42577C` (`0x4237FF`, `0x423DDA`), `0x4259EC` (`0x42462C`, `0x42469D`, `0x425009`) | `0x4259EC` from `0x427727`, `0x43299A`, `0x4329BE`, `0x432A3D`; `0x425674` from `0x427772` |
| FREEZE KEEP FIRING | `0x12923B2` | `0x427710` (5 sites), `0x427838` (`0x423304`, `0x424649`, `0x424FF2`) | none found |
| INFIGHTING | `0x12923BB` | Not a wrapper: `0xE175F5` points each computer car's target (`0xE200F4`) at the next live one, or resets it to -1 | (Not gated by the predicate) |
| NO DRIVING | `0x12923B4` | `0x418CF0` at 9 sites in `0x422E08` (`0x42373C`-`0x4245EC`) | `0x418CF0` from `0x4221A7` (in `0x4220B8`) and `0x4277E2` (in `0x427710`), both reached from the AI update (35 direct calls to it remain in the exe) |
| PACE AROUND | `0x12923B6` | `0x430414`, `0x430460`, `0x4305FC`, `0x430BB4`, `0x4316B4` | `0x430460` from `0x4291EE` |
| DRIVE IN CIRCLES | `0x12923B7` | `0x432340`, `0x432940`, `0x432BA0`, `0x432F2C`, `0x433000`, `0x4334C8` | 19 direct calls from other code reached from the AI update, for example `0x433000` from `0x427730` and `0x432D60` |
| NO GRAVITY | `0x12923B8` | `0x42C3E0`, `0x42C4D4`, `0x42CE2C` (F12), `0x42D470` | `0x42C3E0` from `0x427717`, `0x42773F`, `0x437FAF`; `0x42D470` from `0x432B93`, `0x437F8B` |
| FREEZE ALL | `0x12923B9` | The AI update `0x422E08` (`0x4591B2`) | none from the loop |
| NO ATTACKING | `0x12923BA` | The weapon step `0x410010` via the throttle `0xE17863` (`0x4234A2`, `0x42350A`) | The fire timers set the fire byte themselves (`0x423A3C`, `0x423D7B`, `0x424C90`, and `0x428205` in `0x427DD8`, which the update calls directly at `0x424678`), and `0x424C94` calls the fire roll `0x43E6E0` directly |
| BALANCED AI | `0x12923B3` | `0x4291DC` (4 sites), `0x4295FC` (F12; `0x423DE9`, `0x424CD4`) | `0x4291DC` from `0x432EE7` |
| AGGRESSION | `0x12923F8` | The same throttle: `0x410010` runs on 100%, 75%, 50%, 25% or 0% of frames (frame counter `0xA0364C`) | As NO ATTACKING |

The "paths left open" column comes from `ai_callgraph.py` started at `0x422E08`, with every wrapper pair given to
`--gated`. The mod's row names do not always describe the gated code well: NO GRAVITY gates the section-edge rule, for
example. Three facts matter for N4:

1. **Every row except INFIGHTING is ignored unless `[0xE127C4] == 3` and `[0x624EA8] == 1`.** Settings mode 1 is the
   one-player tournament: the PC's tournament code says so (F1), as OpenTM2 does for the PS1
   (`src/profile/profile_hooks.c:5-9`). A Challenge Match is mode 3 (F5) and the co-op tournament mode 2 (F1), so
   there the rows do nothing.
2. **FREEZE ALL is the only row that skips the whole update.** The update holds the position writes (F8), so it should
   really freeze the car. This is still to be confirmed in game.
3. **NO ATTACKING and NO DRIVING are partial.** Each blocks only the calls the mod rerouted. The table lists the direct
   calls and fire-byte writes that remain.

### F16. Other difficulty branches, and three dead compares

| Address (function) | What it does with the difficulty | Status |
|---|---|---|
| `0x4248FC` (`0x422E08`) | Divides the braking estimate `stats+0xC8` (= acceleration x brakes, from `0x43A986`) by 8 on Easy and by 2 on Medium | code clear; meaning a lead |
| `0x43324D` (`0x433000`) | Route speed `rec+0x478`: x2/3 at 75%, x6/5 at 140% (F3) | code clear |
| `0x4250B9` (`0x422E08`) | An action that happens only on Medium and Hard (when word `rec+0x712` exceeds `stats+0xC4`) | lead |
| `0x416DD8` (`0x4168E4`) | A value of 120 on Easy and 60 otherwise, doubled half the time (its `cmp eax, 2` is dead too); its use is not traced | lead |
| `0x41A6F9` (`0x419604`, called twice from the AI loop `0x458470`, at `0x459905` and `0x45995B`; two more calls sit in the unreferenced `0x45BB58`; copies in `0x41BEF0` and `0x41DE68`, which have no direct callers) | Code that runs only on Easy and only for Mr. Slam (`0xC0`) | lead |
| `0x4279A6` (`0x427838`) | New York straight-chase chance 1/16, 1/8, 1/4 (F12) | code clear |
| `0x42325C`, `0x427C1F`, `0x427CEF` (the last two in the unreferenced `0x427C14` and `0x427CEC`) | Picks a range flag by difficulty, then throws the result away | dead compares |

```
0042325c  call 0x45b3dc                     ; difficulty
00423265  cmp eax, 1
00423268  jge 0x423270
0042326a  cmp byte ptr [ebp + 0x35], 0      ; Easy: the nearest band
0042326e  jmp 0x42327f
00423270  cmp eax, 2
00423273  jge 0x42327b
00423275  cmp byte ptr [ebp + 0x34], 0      ; Medium
00423279  jmp 0x42327f
0042327b  cmp byte ptr [ebp + 0x36], 0      ; Hard
0042327f  call 0x474508                     ; mov al, [..]; ret: flags untouched ...
00423284  cmp al, 5                         ; ... and overwritten here: the compare above is never used
```

- **What the compares were for.** They look like a planned "how close before acting" rule per difficulty. In this exe
  only the level-5 test that follows has an effect.
- **Copies.** The same pattern appears at `0x427C1F` and `0x427CEF`, in `0x427C14` and `0x427CEC`, two functions with
  no calls, pointers or relocations. An unused `rand()` test sits at `0x427A45` (F12).
- **Open question.** Whether the PS1 code has them too needs the decomp.

## Not found / open

- **The PS1's AI aiming (`weaponFindTargetAhead`/`Behind`, 80109F94/8010A2AC, `src/vplus/fixes.c:4656-4662`).** Not
  located. The fire roll's aim window (F6) is found, but not the code that steers homing shots at the AI's target. The
  code that reads or writes the target table `0xE200F4` (`0x45AFD5`, `0x45B00F`, `0x45C66B`) is the place to start.
- **The pack director** ("keeps about three hunting", `src/vplus/fixes.c:3469-3470`). Not located. The search for
  writes of mood byte `+0x01` is noisy, because `+0x01` is a common offset. `0x42B1F0`, one candidate, turned out to be
  per-wheel code.
- **AI-on-AI damage divided by 4** (`src/vplus/fixes.c:4662`). Not searched. It matters for INFIGHTING and N16.
- **The fire interval's base, 300 against 80** (F4). A changed constant on the PC is the likelier reading: OpenTM2's
  80 fits its own remark that the formula "goes wrong at 20 or more" (`docs/ARENA_LOADING.md:82`). The decomp
  `D/round_reset.c:74` would settle it (H01).
- **The 75/120/140 percent table** (F3) and the dead difficulty compares (F16). Whether the PS1 has them is unknown.
- **Raising Easy to Medium on the PC.** The message at `0x46EDF4` says OK changes the difficulty to Medium, but no
  write to `0x624ED0` follows it. The nine references are in F1. The routines `0x477B90` and `0x477E48` are not the
  missing write: they are attract-demo starters. They save the settings (reading `0x624ED0` at `0x477C3C` and
  `0x477EF1`), write mode 0 (`0x477C83`, `0x477F38`), take the level from `0x4E8020`, roll `rand()`, call `0x475D34`
  and then restore the settings (`0x477DE5`, `0x47809B`). `0x477B90` is live: it is loaded as a pointer 9 times
  (`mov ecx, 0x477b90`, for example at `0x478111` and `0x4842A9`). Only `0x477E48` is unreferenced.
- **The meanings of some fields.** `rec+0x460` (patience counter), byte `rec+0xC8` (ahead or behind), word `rec+0x20`
  (aim offset) and word `rec+0x26` are inferred from use only. The same goes for the targets of the Medium/Hard action
  (`0x4250B9`) and of the delay at `0x416DD8`.
- **Dead code.** These functions have no direct call or jump from any section, no pointer copy and no relocation
  (`xref.py`, `dataref.py`, `ai_relocrefs.py`):
  - the out-of-line copies `0x425818` (mood), `0x459F3C` (gate) and `0x43F5D8` (the fire roll, with two more reads
    of the fire interval at `0x43F6E5` and `0x43F78C`);
  - the large function `0x425AB0` (copies of both fire timers; it calls `0x427DD8`) and `0x428994` (it calls
    `0x427DD8` and the fire roll);
  - `0x427C14` and `0x427CEC` (the dead compares `0x427C1F`, `0x427CEF`), `0x45BB58` (the other two callers of
    `0x419604`), `0x45AAC4` (the other caller of `0x422E08`) and `0x477E48` (the second demo starter);
  - `0x427A60`, `0x427D28` and `0x429A68`.

  A call through a computed address cannot be ruled out statically.
- **The settings mode values on the PC.** 0 is the attract demo (the demo flag; the demo starters write 0). 1 is the
  one-player tournament and 2 the co-op tournament, by the tournament code (F1). 3 is the Challenge Match (F5). The
  mod's hook `0xE1C180` can force mode 2 in the match's copy `0x502FA4` (F5). Other values are open.

## What this means for the roadmap

**N13 and F2, AI DIFFICULTY 1-10.** The retail levers are now located, with their Easy/Medium/Hard values:

| Lever | Where | Easy | Medium | Hard | Per level |
|---|---|---|---|---|---|
| Performance percent (`stats+0x76/+0x78`) | `0x45B370`, `0x45B488` | 75 | 120 | 140 | none |
| -> acceleration force `stats+0xB0` | `0x43A944` | x0.75 | x1.2 | x1.4 | none |
| -> steering rate `stats+0x62` | `0x43A9AE` | x0.75 | x1.2 | x1.4 | none |
| -> route speed `rec+0x478` | `0x43324D` | x2/3 | x1 | x6/5 | none |
| Braking estimate `stats+0xC8` | `0x4248FC` | /8 | /2 | x1 | none |
| Fire interval (cooldown reload) | `0x447B70` | `300 - 4L` | `(300 - 4L)/2` | `(300 - 4L)/4` | `-4` per level |
| Fire chance (the base-17 cars; see below) | `0x4102F4` | `17 + 3L` | `29 + 3L` | `41 + 3L` | `+3` per level; `+45` on levels 5 and 6 |
| Fire timers | `0x423A11`, `0x423CCC` | none | none | none | `(8 - L)*60 + 180` / `+ 120` |
| New York straight chase | `0x4279A6` | 1/16 | 1/8 | 1/4 | New York (5) only |
| Tournament stop | `0x48521B`, `0x46EDD8` | stops after Amazonia (4) | none | none | none |

- **The fire-chance row** holds for the eight base-17 cars. Sweet Tooth, Minion and Dark Tooth are fixed at 80;
  Roadkill and Shadow, Warthog and Mr. Slam start at 30, 22 and 20 (F5). On top come `+15` in mode 2, 100 for the
  first computer car of a Challenge Match, and the cap at 100.
- **The personality fields.** On top of these come the mood chances and times (F9), the retaliation budget (F10) and
  pass and patience (F11), all per car (pilot 01).
- **A 1-10 scale.** It could map onto the percent (for example 60-150), the fire-interval shift, a fire-chance
  offset, and a scale on the hunt and attack chances. The owner chooses the curve. Points to watch:
  - **The percent is checked against exact values.** The route-speed code (`0x43324D`) tests exactly 75, 120 and 140.
    A new percent needs that code changed too, and setDifficulty's and the getter's immediates must stay in step.
  - **The mood code has no function entry to hook.** The live copy is inline at `0x42332D`. A hook needs a patch
    inside `0x422E08`, or a rewrite of the personality fields at set-up (the mod already hooks the stats tail at
    `0x438547`).
  - **Levels past 8 break the fire timers on the PC too** (F7). The long-range timer already reaches 0 at Swamp
    (10). A difficulty scale that raises the level, or a new arena numbered 10 or higher, needs OpenTM2's "levels
    past 8 read as 7" fix in `0x422E08`, including the timer copy in `0x427DD8` that it calls.

**N4, OPPONENT AI that really stops the AI.** The cause and the fix points are now known:

- **The predicate.** Drop the settings-mode test from `0xE1769A`, or make it explicit, so the rows also act in
  Challenge Matches and co-op tournaments.
- **FREEZE.** Gate the single call at `0x4591B2` (FREEZE ALL already does). The scripted check: positions
  `rec+0x728`-`rec+0x730` stay constant.
- **NO DRIVING.** Either gate every path to `0x418CF0`, or clear the computer car's control block in the loop, right
  after `0x4591B2`. The evaluation's subsystem notes list the same fallback (clear the control block each tick). The
  PC control block is not identified yet: by the PS1 layout (FIRE at block `+0x1A`) it would start near `rec+0x41`.
- **NO ATTACKING.** Also clear the fire bytes `rec+0x5B` and `rec+0x5D` after the update; that covers every path. The
  alternative is to gate the four timer writes (`0x423A3C`, `0x423D7B`, `0x424C90`, `0x428205`) and the direct
  fire-roll call at `0x424C94`. Log `rec+0x5C` as well (F6).

**N14 and N15, AI playtests.** The values worth logging per computer car:

- the mood `rec+0x01`, its clock `+0x10` and time `+0x12`;
- the health `rec+0x58C`, the budget `rec+0x578` and the fire chance `rec+0x83E`;
- the cooldown `rec+0x85A`, the fire bytes `+0x5B`/`+0x5D` (and `+0x5C`, F6), the position `+0x728` and the target
  `0xE200F4 + 4*i`.

`rand()` is a plain C generator (F6), and the mood clock adds the frame's ticks (`0x4931D4`), so a fixed seed and a
fixed frame rate should make runs repeatable.

**N16, enemy prototypes.** A prototype computer car touches four places:

- its stats and personality case (pilot 01);
- its fire-chance base and weapon weight tables in `0x4102F4` (one case per type code);
- the melee set `0x45B3FC`, if its special is short-range;
- the type tests in the fire timers (Hammerhead `0x20`) and in the Easy-only Mr. Slam (`0xC0`) branch at `0x41A6F9`
  (F16; its meaning is a lead).

AI versus AI already works in the engine: there is no visibility throttle (F13), and the target table holds AI
indices (F14). The open part is the AI-on-AI damage rule.

## Next steps

In-game checks use the owner's scripted test kit. They only read memory. The OPPONENT AI rows are toggled through the
DEBUG page, never by writing their bytes.

- [ ] Read `0x624ED0` and `0x502F98` in the menu and in a match at each difficulty. Expect 0, 1 and 2, the same in both.
  Partly done: the kit's `start_match.ps1` already sets the difficulty, checks `0x624ED0` and logs `0x502F98` and
  `0x502FA4` when a Challenge Match starts. Still to do: record the values at all three difficulties, in a Challenge
  Match and in a tournament (expect mode 3 and 1).
- [ ] Read `0x624EC7` on each arena. Expect 1-8, and 10-12 on the secret arenas. The kit's `lib.ps1` already reads it
  (`Lev`).
- [ ] For each computer car `i`, read word `0xE2110C + i*0x880 + 0x4EC + 0x76`. Expect 75, 120 or 140 by difficulty;
  the human car's `0x5030A8 + 0x138 + 0x76` should read 100.
- [ ] Read dword `0x4FFED8` in a match. Expect `(300 - 4*level) >> difficulty`, for example 148 on Medium, level 1.
- [ ] On Suicide Swamp (10), log `rec+0x5B`, the counter `rec+0x86A` and the distance `rec+0x28` of one computer car
  for 300 frames. While its target is beyond 3200, expect the counter to drop to 0 and the fire byte to be set about
  every other frame (F7).
- [ ] Read byte `rec+0x83E` for each computer car. Compare with F5's table (Sweet Tooth, Minion, Dark Tooth: 80 plus
  bonuses).
- [ ] Log `rec+0x01`, `rec+0x10` and `rec+0x12` for one car for two minutes. The clock should rise by the frame's ticks,
  the mood should change when it passes the time, and the time should equal one of the car's hunt, attack or flee
  times (pilot 01).
- [ ] Hit one computer car repeatedly while logging word `rec+0x578`. It should start at armor x retaliate / 100 (the
  armor as the mod's stats hook leaves it, F10), drop by each hit, and the mood should become 2 once it goes negative.
- [ ] N4: in a tournament (settings mode 1) and in a Challenge Match, with the mod's mode at 3, read `0xE127C4` and
  `0x624EA8`. Then turn FREEZE ALL, NO DRIVING and NO ATTACKING on one at a time. Log the positions
  `rec+0x728`-`rec+0x730` and the fire bytes `rec+0x5B`/`rec+0x5D` (and `rec+0x5C`, F6) for 300 frames.
- [ ] Recheck the addresses on a stock 1997 exe; the code layout should be the same.
- [ ] Add the high-confidence rows (F1, F2, F5-F10, F13, F14) to the address map in the [rosetta README](README.md).
- [ ] H01: read decomp `D/round_reset.c:74`, `D/ai_route_nodes.c:45` and `D/ai_steps.c:526,747-771,1451`. Settle 80
  against 300, the percent table, the dead compares and the level-3 and level-8 rules.
- [ ] Locate the AI aiming (`weaponFindTargetAhead`/`Behind`), the pack director and the AI-on-AI damage rule.
- [ ] Write the AI DIFFICULTY 1-10 specification on the lever table above. It belongs to handoff H02, which is
  planned: the [research README](../README.md#handoffs) lists it as open, but its file is not written yet.

## Reproduce

Use a Python virtual environment with `pefile` and `capstone`. Run the scripts with `-I`, from a folder other than the
exe's. `path/to/` stands for wherever the exe is kept, outside this repository; never copy the exe into it:

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/ai_relocrefs.py path/to/TM2_V148x97n_windowed.exe 0x624ED0
```

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/ai_lindis.py path/to/TM2_V148x97n_windowed.exe BEGTEXT lin.txt
```

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/ai_fieldscan.py lin.txt hunt=0x568 budget=0x578 patience=0x510
```

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/ai_funcs.py lin.txt 0x42332D 0x425818 0x459F3C
```

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/ai_callgraph.py path/to/TM2_V148x97n_windowed.exe 0x422E08 \
  --gated E178B9=418CF0,E178D1=422E08,E17863=410010
```

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/dis.py path/to/TM2_V148x97n_windowed.exe 0x4102F4 0x2F0
```
