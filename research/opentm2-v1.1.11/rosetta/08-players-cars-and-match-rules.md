# Pilot 08: players, cars and match rules in the 1997 PC exe

**Verdict: the PC exe keeps the PlayStation game's car bookkeeping and round rules, sized for 8 players and 15 cars,
with one local view.** A match binds up to 15 car slots (the PS1's 15-slot car list and its five 15 x 15 car-pair
tables, which the PC has with the same entry sizes). Players fill 8 player-car records of `0x898` bytes at
`0x5030A8`, one per DirectPlay player (the session is opened for 8 players with DirectPlay's host-migration flag
set). Computer cars fill separate `0x880`-byte records. The stock layout most likely held 9 of them, as on the PS1
(inferred from an unreferenced gap of exactly that size). In the x97n test-kit exe the TM2 PC mod has moved them to
its own section, `0xE2110C`, where its range check allows 16; its loops clear 11, and it caps the opponents at 9 on
three of the four paths that set their number (the level-select page in mode 3 keeps the stock, uncapped count). A
round ends exactly as OpenTM2 describes the PlayStation game: a player's death queues event 1 after 420 ticks (events
4 and 3 in two-player mode 4), and the last computer car's death queues event 3 after 420 ticks (210 after Dark
Tooth), but only while player 1 is alive. Kills are credited from the victim's stats `+7`, the same field as on the
PS1. Against OpenTM2's multiplayer features, deathmatch-style respawns, Gun Game, Juggernaut, King of the Hill and
teams look practical: they hook a few known sites. 16-car matches are hard but bounded: eight groups of fixed limits.
The slot and car-pair references are almost all in the car module, but the radar's 12 blips, the opponent screen's 9
icons and the shared weapon pools sit elsewhere. Four-player split screen is hard: the renderer's view API refuses any view index above
1 in 13 places, its per-view draw loop stops at the highest view set up, and every per-view array has room for two.

This was a desk check made on 2026-12-06, the eighth Rosetta pilot. The exe was disassembled, never run, and nothing
was patched. The in-game checks are listed under [Next steps](#next-steps).

## What was examined

| Item | Value |
|---|---|
| File | the x97n test-kit exe, `TM2_V148x97n_windowed.exe` (MD5 `c4128b3ae5cd3172788f9174036a1f13`) |
| Build | PE timestamp 1997-10-31 19:57:44 UTC; Watcom sections `BEGTEXT` (code, `0x410000`), `DGROUP` (data, `0x4E0000`), `.bss` (`0x4F0000`); the mod's sections `.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code` `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000` |
| Method | Static only, with Python, `pefile` and `capstone`: linear disassemblies of `BEGTEXT` and the mod's code sections; the base relocations as an exact index of the references to stock globals (`ai_relocrefs.py`, `weap_relocrefs.py`); direct-call cross-references (`xref.py`); the stride and gap scripts written for this pilot ([`tools/match_*.py`](tools/README.md)) |
| Built on | [Pilot 01](01-car-stats.md) (stats block at car `+0x138`); [pilot 02](02-ai-and-difficulty.md) F1 and F14 (settings block `0x624EA8`; computer-car records, count and targets); [pilot 03](03-weapons-and-specials.md) (weapon blocks, pools); [pilot 05](05-radar-views-hud.md) F6, F9, F11 and F15 (radar records, HUD bytes, two cameras, split mode); [pilot 06](06-car-slots-and-car-files.md) F8-F10, F13 and F22 (the model table, the session loader, the mod's added cars and its cap of 9 opponents) |
| OpenTM2 v1.1.11 (MIT licence), read as data | `src/vplus/cars.h:11-12,14,23-24,38`; `src/vplus/cars.c:28,37-41`; `src/runtime/rebase_table.h:16-36,46-77`; `src/runtime/runtime.h:146`; `src/main.c:308-311`; `tools/recomp/recompile.py:541,549`; `src/vplus/fixes.c:391-393,1723,1869-1878,1888,1923,1973,1975-1986,2305,2426,2455,2949,3059,3202-3221,3582,4032,4465,7797`; `src/vplus/cars.c:71-73`; `src/profile/feat_hooks.c:281,474,491-493,509`; `src/profile/profile_hooks.c:5-10`; `src/profile/battle.h:54-55,82-92`; `src/vplus/hill_spots.c:1-12`; `src/ui/options.c:130,10722,13917,19856`; `src/vplus/secret_routes.c:72`; `src/vplus/four.c:55-67,369-395`; `docs/CUSTOM_BATTLE.md:10,33-38,106,172-195,504-545`; `docs/ONLINE_PLAN.md:213-215` |
| Searched for | The record strides `0x898`, `0x880` and their loop bounds (`0x44C0`, `0x5D80`); the 15-slot bound `cmp reg, 0xF`; row strides `0x3C`, `0xB4` and `0x1E`; the delays 420 (`0x1A4`) and 210 (`0xD2`); every reference to the game-mode word `0x502FA4` and the settings bytes `0x624EA8`-`0x624EAA`; the strings "Endurance Match", "Max Num Players", "Lives:"; the DirectPlay import thunks and the `DPSESSIONDESC2` fields; the system-message types `0x101` (host) and `0x31` (session lost); every `cmp reg, 2` in the renderer's view functions and every reference to its highest-view global `0xA0413C` |

## Findings

Addresses are virtual addresses in the x97n test-kit exe. "Player" means a human player's car record and "computer
car" a computer-driven car's record; the PC uses two different record layouts, as the PS1 does.

| Id | PS1 fact (OpenTM2 source) | PC exe location | Evidence summary | Confidence |
|---|---|---|---|---|
| F1 | Player records `humanCars`: 2 x `0x814` bytes at `0x80187B10`; OpenTM2 moves them to make room for 4 (`src/runtime/rebase_table.h:16,47`; `src/vplus/cars.h:23`). Count `0x80181014` (`src/vplus/fixes.c:1723`) | 8 records of `0x898` bytes at `0x5030A8`; record `n` = `0x45AFBC`; count `0x5075E0` (set `0x458034`, read `0x45AFB4`) | Init loop `imul eax, ebx, 0x898` ... `cmp ebx, 8` (`0x4574A9`); a clear loop ends `cmp eax, 0x44C0` = 8 x 0x898 (`0x457609`); 8-entry arrays sit right before (`0x503088`) and right after (`0x507568`-`0x5075DF`) the records | high |
| F2 | Computer-car records `aiCars[9]` at `0x80188B5C`, `0x854` bytes (`src/vplus/cars.h:24,38`; `src/vplus/cars.c:28`); count `0x8018101C` (`fixes.c:1723`) | x97n: `0x880`-byte records at `0xE2110C` in the mod's `.tm2bss` (the mod's range check allows 16), count `0x50C2B0` (raised at `0x4583A4` when the slot is still free). Stock: 9 records in the unreferenced space before `0x50C2B0` (inferred) | Three clear loops end `cmp eax, 0x5D80` = 11 records; the record getter `0x45B080` clamps to 0-11; the mod caps the opponents at 9 on three of four paths (F12). Nothing references `0x5075E8`-`0x50C2AF`: 0x4CC8 bytes = 9 x 0x880 + two 9-entry pointer arrays. The opponent screen's table has positions for 1 to 9 opponents (`0x4E808C`) | high (x97n); medium (stock 9) |
| F3 | Car slots: `carSlotObjects` `0x80187AD4`, "a car slot's world object" (`src/vplus/cars.h:14`): 15 pointers just before `humanCars`; 15-slot pair tables (`src/main.c:308`) | Slot objects `0x503048[15]`, count `0x503084`; kind `0x502FDC[15]` (2 free, 0 player, 1 computer car), record index `0x502FEC[15]`, car type `0x503028[15]`; slot -> record `0x45B028` | Add-slot `0x457428`: `cmp ecx, 0xF; jge` returns without a slot; init loop `cmp eax, 0xF` (`0x4575E0`); the level's car objects call add-slot (`0x44F28A`-`0x44F3DB`) | high |
| F4 | Five car-pair tables `0x8018D674`-`0x8018F458`, 15 x 15 slots, with entries of 12, 4, 12, 2 and 4 bytes; the row is 15 in retail and 64 in OpenTM2's 16-car variant (`src/main.c:308-311`; `src/runtime/runtime.h:146`; `tools/recomp/recompile.py:541`) | Five tables back to back: `0x50C2C8` (12-byte entries), `0x50CD54` (dwords), `0x50D0D8` (12-byte), `0x50DB64` (words), `0x50DD28` (dwords, to `0x50E0AB`) | The same five entry sizes in the same order, packed the same way; rows by `imul 0xB4` (15 x 12) and `imul 0x3C` (15 x 4), row loops adding `0xB4`, `0x3C` and `0x1E` (15 x 2): 12 stride immediates in `0x459C7E`-`0x459D1B` and `0x45BFB1`-`0x45C00E`; 35 references, all in `0x459BEE`-`0x45C21D` | high (layout); contents not traced |
| F5 | Car ids: 1-16 players, 50 + k computer car k (`src/vplus/fixes.c:2949,3059`). Headers: player index `+0`, slot `+4`; computer index `+4`, slot `+6`; killer `+0x153` / `+0x503` (`src/profile/feat_hooks.c:491-493`) | Object `+0x158` = index + 1 (`0x458192`) or index + 50 (`0x45844A`); player index `+0`, slot `+2`; computer index `+4`, slot `+6`; killer at stats `+7` | Same id scheme, same computer-car header, killer at the same stats offset (`0x153 - 0x14C = 7`); only the player's slot moved, from `+4` to `+2` | high |
| F6 | `carDestroyed` = `sub_8011BE10(record, human)` (`src/profile/feat_hooks.c:474`) | `0x45A39C` (`EAX` record, `DL` player flag); called at `0x458A81`, `0x45A11B` (players) and `0x4595FB`, `0x45A379` (computer cars) | Every caller first sets the dead byte (player `+0x9A`, computer `+0x68`); the body picks motion `+0x6C4`/`+0x708` and stats `+0x138`/`+0x4EC` by `DL`, then reads the killer at stats `+7` | high |
| F7 | A player's death ends the round: `rtScheduleEvent(1, 420)`, or events 3/4 in mode 4 (`src/vplus/fixes.c:1869-1871,2426`) | `0x458A44`-`0x458B85`; the scheduler `0x46CA68` (`AL` event, `EDX` delay; a 4-entry queue of 8-byte entries at `0x58A91C`-`0x58A93B`, count `0x58A93C`) | `mov edx, 0x1A4` (420) or `0xD2` (210); mode `[0x502FA4]` 4: player 1 -> event 4, player 2 -> event 3; other modes -> event 1; network modes 5 and 6: fewer than 2 players alive -> event 8; mode 7: no event | high |
| F8 | The level is won when `aiCarsRemaining` `0x80181020` <= 0 and `humanCars[0]` is alive: `ROUND_WON_FLAG` `0x80180FB0`, event 3 after 420, 210 after Dark Tooth (`src/vplus/fixes.c:1923,3210-3215,3582,4032`) | Recount `0x459643`-`0x459677` into `0x50C2B4`; won test `0x45979F`-`0x459804`; won flag `0x502F94`; round-over flag `0x502F78` | Counts computer cars with HP `+0x58C` > 0; `cmp byte ptr [0x503142], 0` (player 1's dead byte); `mov edx, 0x1A4`, or `0xD2` once `[0x50C2C0]` (Dark Tooth's second stage) is set; `mov eax, 3; call 0x46CA68` | high |
| F9 | The round ends when its event fires; a tournament's lost round costs a life; the HUD shows the lives less one (`src/vplus/fixes.c:1870-1878`) | Match loop `0x46C6FC` (mod hooks at `0x46C77F` and `0x46CA0D`) returns the event; result switch on settings `+0` at `0x475F25` (table `0x475D14`) | The loop sets the in-match flag `0x520E94`, counts the queue down, adds the frame's ticks to `0x58A944`; modes 1-2 -> `0x47689A` (event 1: settings `+0x17` minus 1, 0 = game over), 3 -> `0x476A18`, 4 -> `0x477015`, shared with the default (the two-player events 2, 3 and 4), 5-7 -> `0x476EB6`, hooked by the mod (event 8: WINS, LOSSES, KILLS) | high (loop, switch); medium (cases) |
| F10 | Settings `0x8016475C`: `+0` mode, `+4` players, `+5` opponents, `+8+i` cars, `+20..` lives of players 1-4, `+0x18` level (`src/profile/profile_hooks.c:5-10`; `src/ui/options.c:13917,19856`; `src/vplus/fixes.c:2305,3202-3205`; `src/vplus/secret_routes.c:72`); 10 opponent slots (`src/vplus/four.c:59-60`) | Settings `0x624EA8`: `+0` mode, `+1` players, `+2` opponents, `+5`-`+0xC` player cars (8), `+0xD`.. opponent cars, `+0x17` player 1's lives, `+0x1F` level, `+0x28` difficulty (pilot 02) | Match setup `0x475AF8`: one loop to `[esi+1]` adds players from `[ecx+5]` (`0x45803C`), one to `[esi+2]` adds computer cars from `[ecx+0xD]` (`0x458340`); the lost-round code decrements `[settings+0x17]` | high (layout); medium (lives array) |
| F11 | Modes: 1 tournament, 2 co-op tournament, 3 Challenge Match, 4 two players (`src/profile/profile_hooks.c:9`; `src/vplus/fixes.c:2426,4465`) | `0x45C328` copies settings `+0` to `[0x502FA4]` and sets the demo flag `[0x502F9C]` (mode 0); network modes 5, 6, 7 | Radio-button handlers `0x468774`, `0x468724`, `0x4686D4` write 5, 6, 7; the session list prints 7 "Endurance Match", 6 "Challenge Mode", 5 "Tournament Mode" (`0x4695A7`-`0x46964C`); the demo is mode 0 with 1 player and 4 computer cars (`0x477C7B`-`0x477CB4`) | high (5-7); medium (2, 4) |
| F12 | `tournamentOpponentCount(settings, level)`: a level's cars, players included; "Moscow 5 alone, 4 in co-op" (`src/vplus/four.c:55-56,67`); room per arena 8-11 (`src/vplus/cars.c:41`) | `0x474E0C` (`EAX` settings, `DL` level 1-12, jump table `0x474DDC`); its four callers (`0x46ED86`, `0x479FF5`, `0x47B8B2`, `0x48518F`) subtract the players | Cases return 7, 6, 8, 9 and 12; in the x97n exe all 12 table entries point at the 12 case and nothing points at the other four; the mod caps the opponents at 9 after three of the four calls (`0xE11500`, `0xE11520`), not after `0x47B8B2` (mode 3) | medium (function: a strong lead); medium (the mod rewrote the table) |
| F13 | Start points: `START_IDS` `0x801B2B28` (`s16[15]`), directly followed by `START_TAKEN` `0x801B2B46` (`u8[15]`) (`src/vplus/fixes.c:391-392`); an arena's room comes from "its start points and memory" (`src/vplus/cars.c:37-41`) | 15 start ids (words) at `0x4FE1B4`, directly followed by 15 used flags at `0x4FE1D2`, then the count byte `0x4FE1E1`; 19 setters from `0x43BDD4`; random free start `0x43289C` | The same two arrays, sizes and order; `mov dh, 8/9/0xA/0xB/0xE/0xF` before each `mov byte ptr [0x4FE1E1], dh`; the flags are cleared with `cmp eax, 0xF`; the picker takes `rand() % count`, then the first free flag | high (arrays, picker); which level uses which list: not traced |
| F14 | The PS1 game has no network play. OpenTM2's online keeps 16 player records (`src/vplus/cars.h:12`) and migrates the host (`docs/ONLINE_PLAN.md:213-215`) | Host `Open` `0x4AA690`-`0x4AA735`; join `0x4AA7DC`-`0x4AA86B` | `DPSESSIONDESC2`: `dwSize` 0x50, `dwFlags` 0x44 (`DPSESSION_MIGRATEHOST` 0x04 + `DPSESSION_KEEPALIVE` 0x40), `dwMaxPlayers` 8, `dwUser1` = mode; `push 2` (create) or `push 1` (join) before `call [vtbl+0x60]`; the session page prints 8 as "Max Num Players" (`0x466B15`) | high |
| F15 | OpenTM2 gives a leaver's car to a computer driver (`src/vplus/fixes.c:1888,7797`) | DirectPlay system messages `0x464088`; DirectPlay id at player record `+0x894` (`0x45B978`, `0x45B988`); kills `0x50E0B4[8]`, deaths `0x50E0D4[8]` | Network matches: players = DirectPlay player count, no computer cars (`0x46622D`, `0x46624E`); player leaves -> its car's HP = -1 (`0x4641F5`); host change (`0x101`) -> is-host flag set (`0x4AAA60`), a type `0x11` message, 20 network entries reset (more than the 8 players, so probably not per player); session lost (`0x31`) -> the mod's code | high |
| F16 | Two cameras, `viewCameraObjects` `0x80181110`; split mode `viewSplitScreenMode` `0x801809E4`; OpenTM2 moves 29 per-player arrays to make room for 4 (`src/runtime/rebase_table.h:25,46-77`; `src/vplus/four.c:369`) | Renderer view functions `0x494610`-`0x494E9B`; camera parent objects `0x50C2B8[2]`; split mode `0x520E90` (pilot 05 F15) | 13 view-index guards `cmp reg, 2; jge`; the per-view draw loop runs to the highest view set up (`0xA0413C`); the stock level start makes view 0 only (`0x45770A`-`0x45773F`); one keyboard map and one joystick map; mode 4 survives in the death code (F7), the result switch (F9) and the sound code (`0x45B69E`) | high |

### F1. Eight player-car records

```
004574a2  inc ebx                             ; next player record
004574a3  add esi, 0x898
004574a9  cmp ebx, 8                          ; 8 records
004574ac  jge 0x45750a
004574ae  mov byte ptr [ebx + 0x502f80], 1
004574b5  imul eax, ebx, 0x898
004574cd  mov dword ptr [eax + 0x50393c], ebx ; record +0x894 = n (later the DirectPlay id, F15)
...
004575fc  add eax, 0x898
00457603  mov dword ptr [eax + 0x5030a0], esi ; record +0x890 = 0
00457609  cmp eax, 0x44c0                     ; 8 x 0x898
...
00458034  mov dword ptr [0x5075e0], eax       ; set the player count (from settings +1 at 0x475DAF)
0045afb4  mov eax, dword ptr [0x5075e0]       ; get the player count
0045afbc  imul eax, eax, 0x898                ; player record n
0045afc2  add eax, 0x5030a8
```

- **Why it matches.** The PS1 keeps one record per player (`humanCars`) and a player count (`0x80181014`), and its
  loops run to the count (`src/vplus/fixes.c:1723`). The PC does the same: every loop over player records found in the
  car module (`0x457000`-`0x45EFFF`) is bounded by `[0x5075E0]`; only the start-up loops use the constant 8.
- **The size is fixed at 8 by the layout.** The players' world-object pointers `0x503088[8]` end exactly at
  `0x5030A8`. The records end at `0x507568`, where 8-entry arrays follow: `0x507568` (bytes), `0x507570` (slot),
  `0x507590`, `0x5075B0` (car type words), `0x5075C0` (engine sound), then the count `0x5075E0`.
- **Player record fields** used below: index `+0`, slot `+2`, type `+0x90` (pilot 03), state block `+0x9A` (dead byte
  `+0x9A`), stats `+0x138` (pilot 01), HP `+0x1D8`, motion `+0x6C4` with the position at `+0x6E4`, weapons `+0x848`
  (pilot 03), DirectPlay id `+0x894`. The PS1 record is `0x84` bytes smaller and its state block starts at `+0x9C`.
- The TM2 PC mod's stats hook accepts player pointers from `0x5030A8` to `0x5097C8`, the size of 12 records. That is
  wider than the array but harmless (pilot 02 noted the same).

### F2. Computer-car records: probably 9 in the stock layout, 16 places in the x97n exe

```
004583a4  mov ecx, dword ptr [0x50c2b0]       ; computer-car count
004583ae  inc ecx
004583b2  mov dword ptr [0x50c2b0], ecx
004583b8  call 0x4583c8                       ; set up computer car EAX in slot EDX
...
004583d9  mov dword ptr [eax*4 + 0xe20094], edi ; car -> slot     (the mod's .tm2bss)
004583e0  mov dword ptr [edi*4 + 0x502fec], eax ; slot -> car
004583e7  mov dword ptr [eax*4 + 0xe20040], edx ; car -> world object (the mod's .tm2bss)
004583ee  shl eax, 4
004583f1  add eax, ecx
004583f3  shl eax, 7                          ; n * 0x880
004583f6  mov esi, 0xe2110c                   ; the records, moved by the mod
...
00457612  add eax, 0x880
00457619  mov dword ptr [eax + 0xe21108], edi ; record +0x87C = 0
0045761f  cmp eax, 0x5d80                     ; 11 x 0x880
...
0045b080  push edx                            ; computer-car record n
0045b085  cmp eax, 0xb                        ; n in 0..11, else 0
0045b088  jle 0x45b08c
0045b08a  xor eax, eax
```

- **Why it matches.** OpenTM2's computer-car records have their own layout (`0x854` bytes, `src/vplus/cars.h:24`) and
  their own count (`aiCarTotal`). The PC record has the same header (index `+4`, slot `+6`, type `+0x30`) and the
  stats block 16 bytes earlier (`+0x4EC` against `+0x4FC`). Pilot 02 (F14) matched the targets and fields.
- **Where the stock array was.** No code in the x97n exe addresses `0x5075E8`-`0x50C2AF`
  ([`match_refgaps.py`](tools/match_refgaps.py)). The gap is 0x4CC8 bytes, exactly 9 records of 0x880 plus two
  9-entry dword arrays: the per-car slot and object arrays that the mod also moved (`0xE20094`, `0xE20040`). The
  computer-car count `0x50C2B0` comes right after the gap. A second gap, `0x502FB4`-`0x502FD7` (9 dwords), fits the
  target array that the mod moved to `0xE200F4`. So the stock exe most likely held 9 computer cars, as the PS1 does.
- **The opponent screen agrees.** Its table (the loop at `0x481A23`, rows of 36 bytes from `0x4E808C`, indexed by the
  opponent count minus 1) has icon positions for 1 to 9 opponents: a 3 x 3 grid for 9, nothing for 10 or more.
- **The x97n capacity.** The mod's range check accepts 16 records (`0xE2110C`-`0xE2990C`), the three start-up loops
  clear 11 (`0x45761F`, `0x4581F7`, `0x458218`), and the getter accepts indexes 0 to 11. The test kit's scripts read
  at most 12 computer cars. The mod caps the opponents at 9 (`0xE11500`, `0xE11520`: `cmp al, 9; jbe; mov al, 9`;
  pilot 06 F13), but only on three of the four paths that take the count from the level (`0x46ED9C`, `0x47A000`,
  `0x48519C`). The level-select page in mode 3 (`0x47B8B2`-`0x47B8BF`) still stores 12 minus the players, with no cap
  (F12).
- **Players and computer cars do not share records.** Pilot 06 (F9 and "Not found / open") reads the 8 records of F1
  as the car objects of every car, and asks what makes room for a 9th or 10th car. The computer cars never use them:
  the add-computer-car path writes only the `0x880`-byte records (above), `carDestroyed` switches layouts by a flag
  (F6), and a slot's kind byte says which array its index points into (F3). So 9 computer cars plus up to 6 players
  fit, within the 15 slots.

### F3. Fifteen car slots

```
0045742c  mov ecx, dword ptr [0x503084]       ; slots in use
00457432  cmp ecx, 0xf
00457435  jge 0x45745f                        ; 15 already: no 16th car
00457437  call 0xe11ae0                       ; the mod (it stores the slot's car type at 0x503028 + 2n)
00457441  mov dword ptr [ecx*4 + 0x503048], eax ; the slot's world object
0045744d  mov eax, dword ptr [0x503084]
00457452  inc eax
00457453  mov byte ptr [eax + 0x502fdb], 2    ; kind = 2 (not bound yet)
0045745a  mov dword ptr [0x503084], eax
...
004575ce  mov byte ptr [eax + 0x502fdc], bl   ; kind = 2
004575da  mov dword ptr [edx + 0x502fe8], ebx ; record index = -1
004575e0  cmp eax, 0xf                        ; 15 slots
...
0045b039  cmp byte ptr [eax + 0x502fdc], 0    ; slot -> record: 0 = a player's car
0045b042  imul edx, ecx, 0x898
0045b056  cmp byte ptr [eax + 0x502fdc], 1    ; 1 = a computer car (record 0xE2110C + n * 0x880)
```

- **Why it matches.** The PS1's `carSlotObjects` at `0x80187AD4` ends exactly where `humanCars` begins (`0x80187B10`):
  0x3C bytes, 15 pointers. OpenTM2's pair tables are "15 x 15 slots" (`src/main.c:308`). The PC's slot arrays are
  packed in the same way: kind `0x502FDC`, index `0x502FEC`, type `0x503028`, object `0x503048`, each with 15 entries,
  then the count `0x503084` and the player objects `0x503088`.
- **How a match fills them.** The loader installs one model per car of the match, and the model's object callback adds
  one slot per car type (`0x44F28A`-`0x44F3DB`, each `call 0x457428` with the type; pilot 06 calls these arrays the
  loaded-model table). The players and computer cars are then bound to the first slot whose type matches (`0x45803C`
  and `0x458340`), and the kind byte becomes 0 or 1. So, as on the PS1, a car type can play only once per match
  ("Without it a type plays once per match", `src/vplus/cars.c:71-73`). Neither bind loop looks for a free slot (in
  the x97n exe their type compare is the mod's `0xE119A0`/`0xE119D0`): a second car of the same type would land on
  the first one's slot. The player path never tests the kind byte, and the computer-car path then skips the count
  increment (`0x45838A`: `cmp byte ptr [edi + 0x502fdc], 2`).

### F4. The five car-pair tables

```
0045bfb1  add esi, 0x3c                       ; row loop: 15 x 4 bytes
0045bfb4  add edi, 0x1e                       ;           15 x 2 bytes
0045bfb7  add ebp, 0xb4                       ;           15 x 12 bytes
0045bfbd  add eax, 0xb4
0045c008  imul esi, ecx, 0xb4                 ; one slot's row: 15 x 12 bytes
0045c00e  imul eax, ecx, 0x3c                 ; one slot's row: 15 x 4 bytes
...
0045c0b6  mov dword ptr [esi + 0x50c2c8], edx ; table 1: 15 x 15 vectors (12 bytes)
0045c0e3  mov edx, dword ptr [esi + 0x50d0dc] ; table 3: 12-byte entries
0045c101  mov word ptr [ebp + 0x50db64], ax   ; table 4: 2-byte entries
0045c10a  mov dword ptr [edx + 0x50cd54], eax ; table 2: dwords
0045c162  mov dword ptr [edx + 0x50dd28], eax ; table 5: dwords
...
0045c201  mov ax, word ptr [edx + ebx*2 + 0x50db64]
0045c21d  mov eax, dword ptr [edx + ebx*4 + 0x50dd28]
```

| Table | PS1 (`src/main.c:310-311`) | PC | Entry | Size (15 x 15 entries) |
|---|---|---|---|---|
| 1 | `0x8018D674` | `0x50C2C8` | 12 bytes | `0xA8C` |
| 2 | `0x8018E100` | `0x50CD54` | 4 bytes | `0x384` |
| 3 | `0x8018E484` | `0x50D0D8` | 12 bytes | `0xA8C` |
| 4 | `0x8018EF10` | `0x50DB64` | 2 bytes | `0x1C2`, padded to a 4-byte boundary |
| 5 | `0x8018F0D4` | `0x50DD28` | 4 bytes | `0x384` (PC to `0x50E0AB`, PS1 to `0x8018F457`) |

- **Why it matches.** OpenTM2 hashes the PS1 tables (`carPairVectors` in its build script,
  `tools/recomp/recompile.py:549`) "pair by pair, 15 x 15 slots" as five tables with entries of 12, 4, 12, 2 and 4
  bytes (`src/main.c:308-311`); its 16-car variant widens the row to 64 (`src/runtime/runtime.h:146`).
  The PC has five tables with exactly those entry sizes, in the same order and packed the same way: each starts where
  the one before ends, and the 2-byte table is padded to a 4-byte boundary on both machines. The rows are indexed by
  slot. What each table holds was not traced.
- **Small and contained.** The relocations show 35 references into `0x50C2C8`-`0x50E0AB`, all in `0x459BEE`-`0x45C21D`
  in the car module. The row strides appear as immediates in at least 12 instructions: six `0xB4`, four `0x3C` and two
  `0x1E` (`0x459C7E`-`0x459C8A`, `0x459CE9`, `0x459D1B`, `0x45BFB1`-`0x45BFBD`, `0x45C008`, `0x45C00E`).

### F5. Car ids and record headers

```
0045818f  lea ebx, [ecx + 1]
00458192  mov dword ptr [edx + 0x158], ebx    ; player n: id n + 1
...
00458447  add ecx, 0x32
0045844a  mov dword ptr [eax + 0x158], ecx    ; computer car n: id n + 50
...
004580d8  mov word ptr [edi + 0x5030aa], ax   ; player record +2 = slot
004580ed  mov word ptr [edi + 0x5030a8], si   ; player record +0 = index
00458402  mov word ptr [eax + 0xe21112], di   ; computer record +6 = slot
0045841e  mov word ptr [eax + 0xe21110], cx   ; computer record +4 = index
```

- **Why it matches.** OpenTM2 numbers cars "1-16 a player, 50+k computer car k" (`src/vplus/fixes.c:2949`); pilot 03
  found the same split in the bullets' owner ids. The world object of every slot carries the id at `+0x158`.
- **Kill credit uses the PS1 field.** OpenTM2 reads a dead car's killer at player `+0x153` or computer `+0x503`, which
  is stats `+7` in both records (`src/profile/feat_hooks.c:492`). The PC reads stats `+7` too (F6).

### F6. `carDestroyed`

```
00458a73  mov byte ptr [esi + 0x503142], al   ; player record +0x9A = 1 (dead)
00458a7f  mov eax, ebp
00458a81  call 0x45a39c                       ; EDX = 1: a player
...
004595f5  mov byte ptr [esi + 0xe21174], bl   ; computer record +0x68 = 1 (out)
004595fb  call 0x45a39c                       ; EDX = 0: a computer car
...
0045a3aa  test dl, dl
0045a3ae  lea edi, [eax + 0x6c4]              ; player: motion block
0045a3b4  lea ebp, [esi + 0x9a]               ;         state block
0045a3ba  add eax, 0x138                      ;         stats block
0045a401  lea edi, [eax + 0x708]              ; computer car: motion block
0045a407  add eax, 0x4ec                      ;               stats block
...
0045a48b  movsx ax, byte ptr [esi + 0x13f]    ; stats +7: the killer's slot
0045a497  movsx ax, byte ptr [esi + 0x140]    ; if negative, stats +8
0045a4b0  call 0x4735b4                       ; network message 3: "killed by"
```

- **Why it matches.** The PS1 function takes the record and a player flag (`src/profile/feat_hooks.c:474`) and is
  called once per death. The PC one has the same two arguments in Watcom's registers, is called only right after the
  dead byte is set, and branches on the flag to the player or computer-car layout.
- **Dead bytes.** Player `+0x9A` and computer `+0x68` are the PS1's `+0x9C` and `+0x6C` (`src/vplus/fixes.c:1973`):
  each state block sits 2 or 4 bytes earlier on the PC (pilot 03 found the same for the frozen byte).
- The kill-credit read at `0x45A48B` runs in network modes; the stock code sends it as message 3 (F15). The mod's kill
  feed reads the same byte at `0xE1EF68`.
- **A mod hook sits just before the read.** In the x97n exe `0x45A482` is `jmp 0xE15C80`. It displaced `mov edx, dword
  ptr [esi + 0x13c]; sar edx, 0x18`, the signed load of the same stats `+7` byte that `test edx, edx` at `0x45A493`
  uses. For a computer car (`DL` = 0, saved at `[esp + 0x1C]`) the hook runs the displaced code and returns to
  `0x45A48B`. For a player it runs its own copy of the read (stats `+7`, else `+8`) and of the send (`0x4735B4`), then
  rejoins at `0x45A4B5`, so the stock read and send shown above now run only for computer cars.

### F7. A player's death and the round's end

```
00458a44  cmp dword ptr [esi + 0x503280], 0   ; player HP (+0x1D8) > 0: alive
00458a51  cmp byte ptr [esi + 0x503142], 0    ; already dead
...
00458a81  call 0x45a39c                       ; carDestroyed (F6)
00458a86  jmp 0xe1c300                        ; the mod; its first instruction is the
                                              ; displaced mov ebx, dword ptr [0x502fa4] (game mode)
00458a8c  cmp ebx, 5
00458a8f  jge 0x458b18                        ; network modes 5-7
00458a95  mov ebx, 1
00458aa0  mov dword ptr [0x502f78], ebx       ; round over
00458aa6  cmp ecx, 4                          ; mode 4 (two players)?
00458aab  test edi, edi                       ; ... player 1 died:
00458ab8  mov edx, 0xd2                       ;     event 4 after 210 if player +0xBE is set,
00458ac4  mov edx, 0x1a4                      ;     else after 420
00458ae8  mov edx, 0x1a4                      ; ... player 2 died: event 3 after 420 (or 210)
00458b0c  mov edx, 0x1a4                      ; other modes: event 1 after 420 (or 210)
00458b18  cmp ebx, 7                          ; mode 7: the host re-deals start points (0x4327FC)
00458b38  ...                                 ; modes 5-6: count the players alive into 0x50E0B0
00458b75  mov eax, 8                          ; fewer than 2 alive: event 8 after 420
00458b85  call 0x46ca68                       ; schedule (AL = event, EDX = delay)
...
0046ca6a  mov ecx, dword ptr [0x58a93c]       ; the scheduler: events queued
0046ca72  cmp ecx, 4
0046ca75  jge 0x46ca86                        ; at most 4
0046ca77  inc ecx                             ; entries count from 1, so entry k (0-3) is
0046ca78  mov byte ptr [ecx*8 + 0x58a918], al ;   the event byte at 0x58A920 + 8k
0046ca7f  mov dword ptr [ecx*8 + 0x58a914], edx ; and the delay in ticks at 0x58A91C + 8k
```

- **Why it matches.** OpenTM2: "A human's death schedules the round's end (rtScheduleEvent(1, 420), or 3/4 in
  Deathmatch)" (`src/vplus/fixes.c:1870-1871`), and its lives rule treats "mode == 4 && (value == 3 || value == 4)" as
  a player's death (`:2426`). The PC has the same values, the same delay, and the same split by player in mode 4. The
  delay counts 60 Hz ticks; OpenTM2 calls it "the game's delay (60 a second)" (`src/vplus/fixes.c:2455`).
- **Not in the PS1 game.** Mode 7 does not end the round: the host gives every player a new random start point
  (`0x4327FC`, `0x43289C`) and sends them (`0x432838`). So "Endurance Match" works like a deathmatch with respawns.
  This reading is medium confidence. Modes 5 and 6 end when fewer than 2 players are alive.
- `0x458A86` and `0x458B67` are hooks of the TM2 PC mod (its local two-player mode and its network rules). The stock
  instructions they displaced are visible in the mod's code (`0xE1C300`, `0xE12E86`).

### F8. The level won

```
00459643  xor ebx, ebx
0045964b  mov dword ptr [0x50c2b4], ebx       ; computer cars remaining = 0
00459661  cmp dword ptr [eax + 0xe21698], 0   ; record +0x58C: HP
00459668  jle 0x459670
0045966a  inc dword ptr [0x50c2b4]            ; one more alive
00459675  cmp eax, edx                        ; to the computer-car count
...
0045979f  jmp 0xe12f00                        ; the mod; stock: cmp dword ptr [0x50c2b4], 0; jg (not won)
004597a8  jmp 0xe1c100                        ; the mod; stock: cmp dword ptr [0x502fa4], 4; jge (modes 4+)
004597b1  cmp byte ptr [0x503142], 0          ; player 1 dead: not won
004597ba  mov ebp, dword ptr [0x502f94]       ; won already
004597ce  mov dword ptr [0x502f94], eax       ; won flag = 1
004597d8  call 0x46f898                       ; cue 9 on the object [0x626010] (by its use, the win sound)
004597dd  cmp dword ptr [0x50c2c0], 0         ; after Dark Tooth's second stage:
004597eb  mov edx, 0xd2                       ;   210
004597f5  mov edx, 0x1a4                      ; else 420
004597fa  mov eax, 3                          ; event 3
004597ff  call 0x46ca68
00459804  mov dword ptr [0x502f78], 1         ; round over
```

- **Why it matches.** OpenTM2 replicates the PS1 test: `aiCarsRemaining` (`0x80181020`) at or below 0, "worldUpdate's
  test needs humanCars[0] alive", the won flag `0x80180FB0`, then "event 3 after 420 ticks; Dark Tooth's 210"
  (`src/vplus/fixes.c:1923,3210-3215,4032`). The PC has the same counter, the same player-1 condition, the same flag
  and the same two delays. The globals are spaced as on the PS1: the round-over and won flags are `0x1C` apart on both
  machines (`0x80180F94` and `0x80180FB0`, `src/vplus/fixes.c:3221,3582`; `0x502F78` and `0x502F94`), and the
  computer-car total and remaining counts are 4 apart on both (`0x8018101C` and `0x80181020`, `:1723,1923`;
  `0x50C2B0` and `0x50C2B4`). `[0x50C2C0]` is set by the Dark Tooth code at `0x4596CF`, which runs when the count
  reaches 0 on level 8 with a type `0xF0` car (computer record 0's type, `0xE2113C`). In the x97n exe its level test
  at `0x459686` is a call to the mod's wrapper `0xE1C4A0` of the level getter `0x474508`.
- **The two hooks** (`0x45979F`, `0x4597A8`) are the mod's. The stock compares can be read back from the mod's code
  (`0xE12F12`, `0xE1C12D`) and from the leftover `jge 0x45980E` at `0x4597AF`. In stock modes 4 to 7 the level is never
  won this way: those matches end by deaths only.

### F9. The match loop and what each result does

```
0046c701  mov edx, 1
0046c70b  mov dword ptr [0x520e94], edx       ; in a match
...
0046c77f  call 0xe17000                       ; the mod's per-frame hook
...
0046c799  call 0x4931d4                       ; ticks this frame
0046c79f  sub dword ptr [edx + 0x58a91c], eax ; count each queued event down
...
0046ca0d  call 0xe13200                       ; the mod: the stock tick call 0x4931d4, but 0 ticks
                                              ; while [0x510DC4] is set
0046ca12  mov ebx, dword ptr [0x58a944]
0046ca19  add ebx, eax
0046ca1b  mov dword ptr [0x58a944], ebx       ; the game clock (the kit's GAMECLK)
...
0046ca48  mov dword ptr [0x520e94], ecx       ; ecx = 0: the match is over
0046ca53  mov al, byte ptr [0x58a940]         ; return the event that fired
...
00475e46  call 0x12ac400                      ; (the mod's wrapper) the match loop
00475e4b  mov byte ptr [ebp - 8], al
00475f28  mov al, byte ptr [eax]              ; settings +0: the mode
00475f2a  cmp al, 7
00475f37  jmp dword ptr cs:[eax*4 + 0x475d14] ; 0 demo, 1-2 tournament, 3 challenge,
                                              ; 4 two players (the default's code), 5-7 network
...
00475f98  mov ch, byte ptr [eax + 0x17]       ; tournament, event 1: settings +0x17
00475f9b  sub ch, bh                          ;   minus 1 (bh = the event, 1)
00475fa0  mov byte ptr [eax + 0x17], ch
00475fa8  test eax, eax                       ;   0: the game-over message
```

| Mode (settings `+0`) | Handler | Event 1 | Event 2 | Event 3 | Other events |
|---|---|---|---|---|---|
| 0, demo | `0x475F3F` | | | | |
| 1, 2 (tournament, co-op) | `0x47689A` | a life less (settings `+0x17`), game over at 0 (`0x475F95`) | restart (`0x475F72`) | the level's end (`0x4768B3`: tests of the level byte, such as a text shown once after level 8) | 0 and 4 and above also go to `0x4768B3` |
| 3, Challenge Match | `0x476A18` | `0x4768DD` | restart (`0x4766E0`) | `0x476979` | 4 and above through the mod (`0x476A37`: `jmp 0xE1C400`) |
| 4, two players (the same code is the switch's default, above 7) | `0x477015` | | restart (`0x476ED6`) | one more on a tally at `[ebp-0x10]`, a 2-second wait, restart (`0x476F83`) | 4: a 2-second wait, restart (`0x476EF9`) |
| 5, 6, 7 (network) | `0x476EB6` (its first instruction is the mod's `call 0x12AC7BC`) | | restart (`0x476E93`) | | 8: the WINS / LOSSES / KILLS page (`0x476A52`), which adds the round to three dword totals at `0x624DB8` (wins: rounds without a death), `0x624DBC` (deaths) and `0x624DC0` (kills); then mode 5 moves to the next level (level mod 12 + 1, skipping 9; `0x476E20`-`0x476E4B`) and mode 6 replays the level (`0x476E65`) |

- **Why it matches.** OpenTM2 hooks the same chain on the PS1: the scheduled event ends the round, the runner restarts
  the cars or ends the match, and in a tournament a lost round costs one of the lives in the settings
  (`src/vplus/fixes.c:1870-1878`). The HUD rule matches too: the PC draws the "Lives:" digit as lives + `0x2F`, that is
  the lives less one (`0x434E55`), as OpenTM2 says of the PS1 HUD (`:1878`). In the x97n exe the lives come from the
  mod's wrapper `0xE1C520` (called at `0x434E50`), which ends in the lives getter `0x474510` (F10).
- **Mode 4 has its own result code.** Its table entry points at `0x477015`, which is also the switch's default (modes
  above 7). That code handles the two-player events of F7: event 3 (player 2's death) adds one to a tally at
  `[ebp-0x10]`, waits 2 seconds and restarts; event 4 (player 1's death) waits and restarts; event 2 restarts at once.
  The wait is `cmp ebx, 0x1E8480` on the clock `0x493038`, which counts microseconds (`QueryPerformanceCounter`, or
  `timeGetTime` x 1000), so 2,000,000 is 2 seconds. So the PS1's two-player mode survives in the PC's match code as
  well as in its death code (F7, F16). Which stock menu, if any, selects mode 4 was not traced.
- **Mod hooks in this chain.** Besides the wrapper of the loop itself (`0x475E46`), the TM2 PC mod hooks the loop at
  `0x46C77F` (`call 0xE17000`, a per-frame hook) and `0x46CA0D` (`call 0xE13200`: the stock tick count, but 0 while
  `[0x510DC4]` is set, so the game clock stops then). It also hooks the network results at `0x476EB6` (`call
  0x12AC7BC`, which displaced `mov dl, byte ptr [ebp-8]; cmp dl, 2` and can turn the result into event 2), mode 3's
  events 4 and above (`0x476A37`) and the HUD's lives (`0x434E50`).

### F10. The settings block's players and cars

```
00475b8d  mov eax, ebx                        ; player n
00475b8f  call 0x45afbc
00475b94  mov dword ptr [eax + 0x894], ebx    ; record +0x894 = n
00475b9a  mov al, byte ptr [ecx + 5]          ; settings +5 + n: the car-select index
00475ba6  jmp dword ptr cs:[eax*4 + 0x475a80] ; index 0..14 -> type 0x20 ... 0xF0 (the mod above 14)
00475bb9  call 0x45803c                       ; add the player's car
00475bc1  mov al, byte ptr [esi + 1]          ; settings +1: players
00475bc4  cmp ebx, eax
...
00475c49  mov al, byte ptr [ecx + 0xd]        ; settings +0xD + n: an opponent's car
00475c68  call 0x458340                       ; add a computer car
00475c70  mov al, byte ptr [esi + 2]          ; settings +2: opponents
00475c73  cmp ebx, eax
```

- **Why it matches.** The PS1 block keeps the mode, the players, the opponents, a car index per player and per
  opponent, lives and the level, in that order (`src/profile/profile_hooks.c:5-10`; `src/ui/options.c:13917,19856`;
  `src/vplus/fixes.c:3202-3205`). The PC block has the same fields in the same order, with 8 player-car bytes instead
  of 2. Pilot 02 found `+0x1F` (level) and `+0x28` (difficulty).
- **The opponent list.** It starts at `+0xD`. Lives at `+0x17` leave 10 opponent bytes (`+0xD`-`+0x16`), the PS1's "10
  opponent slots" (`src/vplus/four.c:59-60`). The demo and network setups clear 13 bytes from `+0xD` (`0x477CBC`,
  `0x46623C`), so this boundary is a lead.
- **Lives.** A tournament starts with 3 lives, a Challenge Match with 1, and each network player with 5 (`0x47A007`,
  `0x47A01B`, `0x466248`). In the x97n exe those writes and the HUD's lives getter (`0x474510`: `mov al, byte ptr
  [eax + 0xe20201]`) use `0xE20201 + i` in the mod's section, with `i` the player index counted from 0 (some sites
  write it as `0xE20200 + n`, with `n` counted from 1). The lost-round code still decrements settings `+0x17`. The
  stock location of the per-player lives must be read from a stock exe.
- **Lead: the stock lives were probably settings `+0x17 + i`.** The ten operands that now hold `0xE20200` or
  `0xE20201` are relocation entries inside instructions of unchanged length (such as the 7-byte `mov byte ptr
  [0xe20201], 3` at `0x47A007`), so the mod rewrote them in place. Player 1's lives are settings `+0x17` in the
  lost-round code, which addresses the block through a register and was left alone. With 8 players that gives `+0x17`
  to `+0x1E`, right before the level at `+0x1F`, as the PS1 keeps its 4 players' lives right before its level byte
  (`+20`-`+23`, that is `+0x14`-`+0x17`, then the level at `+0x18`; `src/vplus/fixes.c:2305,3202-3205`;
  `src/vplus/secret_routes.c:72`). It also fits the 10 opponent bytes above.

### F11. The game modes

```
0045c328  mov dword ptr [0x502fa4], eax       ; the game mode (from settings +0, at 0x475D84)
0045c32d  test eax, eax
0045c32f  sete al
0045c332  mov byte ptr [0x502f9c], al         ; mode 0: the attract demo
...
00468788  mov byte ptr [0x624ea8], 5          ; network page, button 3
00468738  mov byte ptr [0x624ea8], 6          ; button 2
004686f2  mov byte ptr [0x624ea8], ah         ; ah = 7, button 1
...
004695a7  cmp eax, 7                          ; session list: 7 -> "Endurance Match"
004695e5  cmp eax, 6                          ;               6 -> "Challenge Mode"
0046961c  cmp eax, 5                          ;               5 -> "Tournament Mode"
```

- **Why it matches.** Modes 1 to 4 behave as OpenTM2 describes the PS1's: 1 and 2 share the tournament handler (F9),
  3 is the Challenge Match (pilot 02 F5), 4 is the two-player mode of F7, and only in mode 2 do the computer cars show
  on radar 2 (pilot 05 F3; OpenTM2's co-op rule). Modes 5 to 7 are the PC's network game types.
- **The demo** is mode 0 with 1 player, 4 opponents with random cars and a level from `0x4E8020`
  (`0x477C7B`-`0x477D32`), started through the same match function as a real game.

### F12. How many computer cars a level gets

```
00474e0c  mov al, dl                          ; level
00474e0e  dec al
00474e10  cmp al, 0xb
00474e12  ja 0x474e30                         ; not 1..12: 0
00474e14  and eax, 0xff
00474e19  jmp dword ptr cs:[eax*4 + 0x474ddc]
00474e21  mov al, 7      ; ret
00474e24  mov al, 6      ; ret
00474e27  mov al, 8      ; ret
00474e2a  mov al, 9      ; ret
00474e2d  mov al, 0xc    ; ret
...
0047b89f  mov ah, byte ptr [0x624ea8]         ; the level-select page: the mode
0047b8a5  cmp ah, 3
0047b8a8  jne 0x47b90c                        ; mode 3 only
0047b8b2  call 0x474e0c
0047b8b7  mov ah, byte ptr [0x624ea9]         ; players
0047b8bd  sub al, ah
0047b8bf  mov byte ptr [0x624eaa], al         ; opponents = the level's cars - players (no cap)
...
00479ff5  call 0x474e0c                       ; another caller
00479ffa  mov ah, byte ptr [0x624ea9]
0047a000  call 0xe11500                       ; the mod: sub al, ah; cmp al, 9; jbe; mov al, 9
```

- **Why it matches.** OpenTM2: "tournamentOpponentCount(settings, level) is a level's cars, the humans included (the
  menus take the settings' humans off for the opponents)", with "Moscow 5 alone, 4 in co-op" (`src/vplus/four.c:55-56,
  67`). The PC function has the same arguments and each of its four callers subtracts the players. Case 6 would give
  Moscow's 5. Which level returns which count cannot be read from the x97n exe (below), so this stays a strong lead.
- **The x97n table is uniform.** All 12 entries of the table at `0x474DDC` point at the 12 case
  (`weap_ptrtab.py`). No pointer or jump reaches the cases returning 7, 6, 8 and 9. Compiled switch cases are not
  emitted for nothing, so the table was most likely rewritten by the TM2 PC mod. Pilot 06 (F13) reached the same
  reading. The stock per-level values need a stock exe.
- **The mod's cap of 9 covers three of the four callers.** After the calls at `0x46ED86`, `0x479FF5` and `0x48518F`
  the count goes through `0xE11520` (`0x46ED9C`, `0x48519C`) or `0xE11500` (`0x47A000`, which also does the
  subtraction): `cmp al, 9; jbe; mov al, 9`, then `0xE12E5A` stores it at `0x624EAA` (0 instead when the mod's byte
  `0xE127C4` is 3 in mode 1). The mod's own calls (`0xE12AA0`, `0x12AF0C5`) are capped the same way. The caller in
  the excerpt, `0x47B8B2`-`0x47B8BF`, runs on the level-select page only in mode 3 (`cmp ah, 3` at `0x47B8A5`) and
  keeps the stock `sub al, ah; mov byte ptr [0x624eaa], al`: there the count is 12 minus the players, with no cap.
  What a match does with 10 or 11 opponents was not tested.

### F13. Start points per level

```
0043bdd9  xor eax, eax
0043bddb  inc eax
0043bdde  mov byte ptr [eax + 0x4fe1d1], dl   ; used flag = 0
0043bde4  cmp eax, 0xf                        ; 15 flags
0043bde9  mov dh, 0xa
0043be04  mov byte ptr [0x4fe1e1], dh         ; this variant has 10 start points
0043be0a  mov word ptr [0x4fe1b6], bx         ; their ids from 0x4FE1B4
...
004328a3  call 0x4899c2                       ; the picker: rand()
004328ad  idiv edi                            ; % count
004328cb  cmp byte ptr [eax + 0x4fe1d2], 0    ; the first free flag from there
004328d4  mov ecx, dword ptr [edx + 0x4fe1b2] ; its id (the word at 0x4FE1B4 + 2i)
004328df  mov byte ptr [eax + 0x4fe1d2], bl   ; taken
```

- **Why it matches.** OpenTM2's PS1 layout is a list of 15 start ids (`s16`) at `0x801B2B28`, directly followed by 15
  taken flags (`u8`) at `0x801B2B46` (`src/vplus/fixes.c:391-392`). The PC has the same pair: 15 word ids from
  `0x4FE1B4`, directly followed by 15 used flags at `0x4FE1D2` (`0x4FE1B4 + 30`), then the count byte `0x4FE1E1`.
  OpenTM2 also says an arena's room for cars is set by "its start points and memory" (`src/vplus/cars.c:37`). The PC
  sets a start-point list per level variant, with 8 to 15 entries (19 setters from `0x43BDD4` to `0x43CD01`), and
  deals them out at random (`0x43289C`: `rand() % count`, then the first free flag). The picker is called by the
  Endurance re-deal (`0x432823`, F7), the player setup (`0x437B5B`, and `0x437C12`, which picks again when another
  player's car is closer than 400), the computer-car setup (`0x43B097`) and the TM2 PC mod's own respawn
  (`0xE16DF3`, see "Not found / open").
- **The limit.** There are 15 used flags and at most 15 start points, the same number as the car slots (F3). Which
  variant goes with which level was not traced.

### F14. The DirectPlay session: 8 players, host migration on

```
004aa6ab  mov ebx, 0x50
004aa6c0  mov dword ptr [esp], 0x50           ; DPSESSIONDESC2.dwSize
004aa6c7  lea edi, [esp + 0x18]               ; .guidApplication
004aa6d2  mov ecx, 8
004aa6d7  mov esi, 0x44
004aa6dc  mov dword ptr [esp + 0x28], ecx     ; .dwMaxPlayers = 8
004aa6e0  mov dword ptr [esp + 4], esi        ; .dwFlags = MIGRATEHOST | KEEPALIVE
004aa6ec  mov dword ptr [esp + 0x30], eax     ; .lpszSessionNameA
004aa704  mov dword ptr [esp + 0x40], eax     ; .dwUser1 = the game mode
004aa70b  call 0xe16740                       ; the mod: its tag in .dwUser3
004aa715  mov dword ptr [esp + 0x44], eax     ; .dwUser2
004aa71d  call dword ptr cs:[0xc90640]        ; timeGetTime -> .dwUser4
004aa724  push 2                              ; DPOPEN_CREATE
004aa735  call dword ptr [edx + 0x60]         ; IDirectPlay3A::Open
...
004aa85e  push 1                              ; DPOPEN_JOIN
004aa86b  call dword ptr [ebx + 0x60]         ; Open
...
00466b0e  mov ebx, 0xa
00466b15  mov eax, 8                          ; "Max Num Players": itoa(8)
```

- **The structure.** The offsets are those of DirectX 5's `DPSESSIONDESC2` (general DirectPlay knowledge, not from
  OpenTM2): `dwSize` 0, `dwFlags` 4, `guidApplication` 0x18, `dwMaxPlayers` 0x28, the name 0x30, the password 0x34,
  `dwUser1`-`dwUser4` 0x40-0x4C. The interface comes from `DirectPlayCreate` (`DPLAYX.dll` ordinal 1, called at
  `0x4AA574`) and `QueryInterface`. [`match_dpcalls.py`](tools/match_dpcalls.py) lists the vtable calls.
- **What it answers.** The netcode notes asked whether the PC sets `DPSESSION_MIGRATEHOST`
  ([subsystem 12](../subsystems/12-netcode.md)). It does: `dwFlags` is 0x44 in the x97n exe. The value is an
  immediate in stock code, but a stock exe should confirm it. The player limit of 8 matches the 8 player records (F1).

### F15. Network players, leavers and the host change

```
0046622d  mov byte ptr [0x624ea9], al         ; players = DirectPlay players
0046624e  mov byte ptr [0x624eaa], bh         ; opponents = 0
...
0045b978  imul eax, eax, 0x898
0045b97e  mov dword ptr [eax + 0x50393c], edx ; player n's DirectPlay id (+0x894)
...
00464096  mov eax, dword ptr [eax]            ; system message: dwType
00464098  cmp eax, 0x21 ...
004640a7  cmp eax, 0x101                      ; DPSYS_HOST
00464371  cmp eax, 0x31                       ; DPSYS_SESSIONLOST -> the mod (0x12ABC2A)
...
004641d7  call 0x12ac4d0                      ; the mod: a host-left check, then the displaced stock call 0x498820
004641dc  call 0x46ca60                       ; DPSYS_DESTROYPLAYERORGROUP: in a match?
004641f0  call 0x45afbc                       ; the leaver's record
004641f5  mov dword ptr [eax + 0x1d8], 0xffffffff ; HP = -1: the car is destroyed next frame
...
00464227  call 0x12abc20                      ; DPSYS_HOST: the mod, then the stock call 0x4AAA60:
                                              ;   [0x50F9A8 + 0x0C] = 1 (this machine is the host)
00464239  call 0x463e38                       ; a 0x20-byte message of type 0x11 (second byte 0x17)
00464262  call dword ptr [ebx + 0x74]         ; SetPlayerData(own id, 0x138 bytes, DPSET_GUARANTEED)
00464292  cmp ebx, 0x14                       ; reset 20 network entries (0x20 bytes each from 0x50F64C)
```

- **Players and records.** A network match has as many players as DirectPlay reports and no computer cars. Each
  player record carries its DirectPlay id at `+0x894`, and the record is found by id (`0x45B988`). Record 0 is the
  local player: a kill message naming the local id adds to entry 0 of the kill counts (`0x473B86`-`0x473B90`).
- **Kills and deaths.** The victim's machine sends message 3 with the killer (F6). The killer's machine adds one to
  its own count `0x50E0B4[0]` and broadcasts it (message 4); deaths go out as message 5 into `0x50E0D4[]`. Both
  arrays have 8 entries and are cleared at each level start (`0x4576B7`: `cmp eax, 0x20`).
- **A leaver's car is wrecked.** In a match, the stock code sets the leaver's HP to -1, so the normal death path
  destroys the car (and in modes 5 and 6 may end the match, F7). In the x97n exe the leaver path first runs the mod's
  hook at `0x4641D7` (`call 0x12AC4D0`), which checks whether the leaver was the host. OpenTM2 instead hands the car
  to a computer driver (`src/vplus/fixes.c:7797`).
- **The host change is handled.** On `DPSYS_HOST` the new host sets its own host flag (the same flag the create path
  sets at `0x4AA6B0`), announces itself and resets the per-player tables. This is DirectPlay's host migration
  reaching the game. The TM2 PC mod hooks this message and `DPSYS_SESSIONLOST` for its HOST LEFT page.

### F16. One local player, two-view limits

```
00494610  push ebx ...                        ; set up view EAX
00494618  cmp eax, 2
0049461b  jge 0x4948ab                        ; view 2 or more: nothing
00494621  cmp eax, dword ptr [0xa0413c]       ; raise the highest view index so far
00494627  jle 0x49462e
00494629  mov dword ptr [0xa0413c], eax
...
0049431b  mov ecx, dword ptr [0xa0413c]       ; the per-view draw loop: views 0 to [0xA0413C]
00494321  inc edi
00494322  add esi, 0x94                       ; next view record
00494328  cmp edi, ecx
0049432a  jle 0x494215
...
00494bfc  push ebx                            ; attach object EAX to camera EDX
00494bff  cmp edx, 2
00494c02  jge 0x494c35
00494c0f  mov ecx, dword ptr [ebx + 0xa03ad4] ; the camera (pilot 05 F11)
00494c19  mov dword ptr [ecx + 0x10], eax     ; its parent object
...
0045771e  call 0x494610                       ; stock level start: view 0 ...
0045773a  mov dword ptr [0x50c2b8], eax       ; ... and its camera parent, 0x50C2B8[0]
0045773f  call 0x494bfc
...
00e1e184  call 0x494610                       ; the mod's two-player mode: view 1 (EAX = 1)
00e1e197  mov dword ptr [0x50c2bc], eax       ; camera parent 0x50C2B8[1]
00e1e1a6  call 0x494bfc
```

- **The renderer refuses a third view.** Thirteen view-index guards `cmp reg, 2; jge` sit at `0x494618`, `0x4948C2`,
  `0x494BE8`, `0x494BFF`, `0x494C48`, `0x494C60`, `0x494CA6`, `0x494CC2`, `0x494CDF`, `0x494D37`, `0x494D6F`,
  `0x494E65` and `0x494E85`. Pilot 05 (F11) found two of them. Behind them are 2-entry arrays: cameras `0xA03AD4`, view
  records of `0x94` bytes from `0xA03B70` (indexed by view x `0x94`, fields `+0` to `+0x90`; the globals just
  before, `0xA03B64`-`0xA03B6C`, are the sky colour, pilot 04), camera parents `0x50C2B8`. Two radar records follow
  the same pattern (`0x4FAA3C`, pilot 05 F6), and so do the HUD's per-player bytes. These bytes are packed: radar
  `0x4E685E` and `0x4E685F`, then the weapon list `0x4E6860` (pilot 05 F9).
- **The per-view draw loop has its own limit.** The view setup raises the highest view index `[0xA0413C]` to its
  argument (`0x494621`-`0x494629`; it starts at 0, `0x493ACB`), and the renderer's per-view loop (`0x494215`-`0x49432A`,
  one `0x94`-byte view record per pass) runs from view 0 to `[0xA0413C]`. A four-view patch must handle this loop as
  well as the 13 guards.
- **Stock: one local player.** The level start makes view 0 only. The split mode `0x520E90`, the PC's
  `viewSplitScreenMode`, is never set (pilot 05 F15). The stock data has one keyboard map and one joystick map
  ("InputKeyboardMap", "InputJoystickMap") and no "PLAYER 2" text. Mode 4 survives in the death code (F7), in the
  result switch (F9) and in a car sound routine, where it replaces two listener-based values (`0x46F988`, `0x46F990`) with 0
  (`0x45B69E: cmp dword ptr [0x502fa4], 4`), as a game with two listeners would.
- **The TM2 PC mod's two-player mode** already uses the second slot of every one of these arrays: flag `0x129C001`,
  set at match start by `0xE19400` when settings `+1` is 2 and the game is not networked; view 1 at `0xE1E100`; its
  own player-2 key table (the kit notes `0xE19800`). Its option `0x129C000` = 1 removes the computer cars
  (`0xE1C1C0`), and 2 turns the match into mode 2, co-op (`0xE1C180`).

### The TM2 PC mod's changes in this area

These sites differ from what a stock exe would hold. Check them against a stock exe before patching nearby.

| Area | x97n site | What the mod does |
|---|---|---|
| Computer-car arrays | Operands in `BEGTEXT` pointing at `0xE2110C` (records), `0xE20040` (objects), `0xE20094` (slots), `0xE200F4` (targets) | Moves them to `.tm2bss`, where its range check allows 16 records; start-up loops clear 11 (`0x5D80`, `cmp eax, 0x2C`); getter clamps to 0-11 |
| Per-level car count | Table `0x474DDC`; `0x47A000 -> 0xE11500`; `0x46ED9C`, `0x48519C -> 0xE11520` | Every level reports 12 cars (F12); the opponents are then capped at 9 after three of the four calls (pilot 06 F13), but not on the level-select page in mode 3 (`0x47B8B2`, stock code) |
| Slot car types | `0x457437 -> 0xE11AE0`, `0x458070 -> 0xE119A0`, `0x458377 -> 0xE119D0` | A full type id per slot at `0xE20300` (ids `0x14xx` for added cars, pilot 06's subject) |
| Lives | Ten operands, such as `0x474510`, `0x47A007`, `0x47A01F`, `0x466257`, `0x46EDAF` | Per-player lives at `0xE20201 + i`, with `i` counted from 0 (F10); the stock ones were probably settings `+0x17 + i` (a lead) |
| Round end | `0x458A86 -> 0xE1C300`, `0x458B67 -> 0xE12E74`, `0x45979F -> 0xE12F00`, `0x4597A8 -> 0xE1C100`, `0x459686 -> 0xE1C4A0` | Two-player and network rules around the stock tests, and Dark Tooth's level test (F7, F8) |
| Kill credit | `0x45A482 -> 0xE15C80` | For players, its own read of the killer (stats `+7`) and its own send; computer cars run the displaced stock load (F6) |
| Kill feed | `0x458A67`, `0x45A103 -> 0xE1EF60` (players), `0x4595E7 -> 0xE1EFC0`, `0x45A365 -> 0xE1F020` | Reads the killer at stats `+7`; texts "FRAGGED", "SCOOPED", "is on a KILLING SPREE" |
| Match loop | `0x475E46 -> 0x12AC400`, `0x46C77F -> 0xE17000`, `0x46CA0D -> 0xE13200` | A wrapper of the loop, a per-frame hook, and the frame's ticks, 0 while `[0x510DC4]` is set (F9) |
| Match results | `0x476EB6 -> 0x12AC7BC`, `0x476A37 -> 0xE1C400` | The network result handler's entry (it can turn the result into event 2) and mode 3's events 4 and above (F9) |
| HUD lives | `0x434E50 -> 0xE1C520` | The "Lives:" digit's source; it ends in the getter `0x474510` (F9) |
| Respawn | `0x458758 -> 0xE16DC0` | With its option byte `0x129CA41` set, re-places a dead local player 0 or 1 (a start point from `0x43289C`, then the player-car setup `0x437850` with the mode set to 7); it displaced the stock Endurance test `cmp dword ptr [0x502fa4], 7` ("Not found / open") |
| Local two players | `0x457744 -> 0xE19400`, `0x475D84 -> 0xE1C180` | F16 |
| Session | `0x4AA70B -> 0xE16740`, `0x4AA850 -> 0xE16780` | A mod tag in `dwUser3`, checked when joining |
| Host left | `0x464227 -> 0x12ABC20`, `0x464374 -> 0x12ABC2A`, `0x4641D7 -> 0x12AC4D0` | HOST LEFT handling on `DPSYS_HOST`, on `DPSYS_SESSIONLOST` and when a leaving player was the host (F15) |

## Not found / open

- **The stock values behind the mod's relocations.** The stock computer-car array (expected: 9 records in
  `0x5075E8`-`0x50C2AF`), the stock target array (expected at `0x502FB4`), the stock tournament table and the stock
  lives array (expected: settings `+0x17 + i`, F10) cannot be read from the x97n exe. They need a stock 1997 exe.
- **What the car-pair tables hold** (F4) and which start-point variant belongs to which level (F13) were not traced.
- **The meaning of player `+0xBE`**, the flag that shortens the death delay to 210 (F7). By the 2-byte shift of the
  state block it is OpenTM2's `+0xC0`. OpenTM2 reads `+0xC0` only in its "falls" feat (`src/profile/feat_hooks.c:509`)
  and does not name it.
- **Endurance (mode 7) respawns.** The host re-deals start points on a death (F7). Lead, not traced further: the
  reset is probably the player-car setup `0x437850`. It places the car at a start point: a random one in modes below
  5 (`0x437B5B`), the dealt one at record `+0x208` in modes 5 to 7 (`0x437B49`-`0x437B68`). In mode 7 the stock
  per-player update calls it at `0x458798` for a player record with an index above 0 whose dead byte is set while its
  HP is above 0 again; the mode test there, `cmp dword ptr [0x502fa4], 7`, is now displaced into the mod's
  `0xE16E50` by the hook at `0x458758`. The mod's own respawn in that hook (`0xE16DC0`-`0xE16E46`) calls `0x437850`
  for local players 0 and 1 after a new start point, with the mode set to 7 for the call. How the local player's own
  car comes back in a stock Endurance match was not traced.
- **Who handles `DPSYS_HOST` before the mod.** The mod's hook replaced the first call of the handler. The stock call is
  visible (`0x4AAA60`), but whether the match itself survives a host change in the stock exe is untested.
- **Other 15-slot or 2-view limits outside the car module and the renderer.** Searched: the relocations of the slot
  arrays (all references in `0x457000`-`0x45EFFF`), `cmp reg, 0xF` in the car module, `cmp reg, 2` in the view
  functions and the uses of the highest-view global `0xA0413C` (F16). Not searched: HUD target lists, AI target choice
  by slot, and sound channels per car.
- **The object pool size** (OpenTM2's 128 objects of `0x128` bytes at `0x8019A950`) and the shield pool (4) were not
  looked for. The projectile, bullet and bomb pools are in pilot 03.

## What this means for the roadmap

### Feature gaps: what each OpenTM2 feature would take

| Feature | What has to change in the PC exe | OpenTM2's PS1 analogue | Rating |
|---|---|---|---|
| **Deathmatch with respawns** (offline, against computer cars) | At the player-death site the mod already hooks (`0x458A86`), skip the event and bring the car back. A start point comes from `0x43289C`; the likely reset is the player-car setup `0x437850`, which stock Endurance code and the mod's own respawn already call (a lead, see "Not found / open"). Kills come from stats `+7` in `carDestroyed` (F6); offline kill counts need a new table (the stock `0x50E0B4[8]` is per player). Computer cars would need the same respawn at `0x4595FB` | Lives without a round restart: the car alone comes back at the start point farthest from the others, with full health and 2 s of shield (`src/vplus/fixes.c:1869-1878`) | practical |
| **Gun Game** | Per kill (F6), reset the killer's weapon block (player `+0x848`, computer `+0x834`, pilot 03 F2) to the next weapon | `src/profile/battle.h:54-55,82-92` (the weapon order) | practical |
| **Juggernaut, Hunted** | A per-car role, a damage scale in the damage path (pilot 03), scoring from kill credit (F6), a marker on the HUD | `docs/CUSTOM_BATTLE.md:33-38,172-195` | practical to hard (the marker) |
| **King of the Hill** | Hill spots per arena (positions from the route points), a per-frame test on the car positions (`+0x6E4`, `+0x728`), a score and a marker | `src/vplus/hill_spots.c:1-12` (5-8 spots per arena from the PTS route points) | practical (rules); hard (drawing the hill) |
| **Teams** | The target table (`0xE200F4`, -1 = nearest player) picks only enemies; a friendly-fire filter in the damage path; the won test (F8) counts only enemies | `src/vplus/fixes.c:1975-1986` (teams), `src/profile/feat_hooks.c:281` (friendly fire) | medium |
| **Survival** (waves) | Add computer cars mid-match. Slots are created at level load (F3) and computer cars only at match setup (`0x475C49`); a wave would reuse dead records instead | `docs/CUSTOM_BATTLE.md:106` (Survival) | hard |
| **16-car matches** | (1) The 15-slot list: 5 arrays of 15 entries and the guard at `0x457432` (F3). (2) The 5 car-pair tables and at least 12 stride immediates (F4). (3) The computer-car clears (`0x5D80`), the getter's 0-11 clamp and the mod's cap of 9 (on three of four paths, F12); the mod's range check already allows 16 (F2). (4) Start points: at most 15 per level, with the count byte right after the 15 flags (F13). (5) The radar's 12 blips per record (pilot 05 F4). (6) The opponent screen's 9-icon table (F2). (7) Shared pools: 16 projectiles, 40 bullets, 10 bombs (pilot 03). (8) One car per type: binding by type (F3) must give each car its own slot and model, or 16 different types are needed (pilot 06). Almost every slot and pair reference is in the car module, and its loops follow the counts | Decomp request 32 steps 1-3: car groups, 16 computer-car records, the car swap; a radar record of `0x430` bytes with 15 blips, more shields and projectiles, a car-pair row of 64 (`docs/CUSTOM_BATTLE.md:504-545`); per-car looks need request 33 and texture banks | hard (bounded) |
| **4-player split screen** | (1) The 13 view-index guards and the per-view loop's highest view index `0xA0413C` (F16), and every 2-entry array behind them: cameras, view records, camera parents, radar records, HUD bytes (packed, so they must move). (2) Two more views drawn each frame (render cost, Direct3D path: pilot 07). (3) A split mode for quarters (the PC has only the two-view shapes, pilot 05 F15). (4) Input for players 3 and 4 (the stock exe reads one keyboard map and one joystick). (5) Player records: 8 exist, so the cars are not the problem | 29 per-player arrays moved to room for 4 (`src/runtime/rebase_table.h:46-77`); views 3-4 with their own frame records, order tables and 4x packet buffers (`src/vplus/four.c:369-378`); quarter rows in the view-mode table (`:384-395`) | hard (the mod's view 1 shows the path) |
| **More than 8 online players** | Every 8-entry player array (F1), the settings' 8 car bytes (F10), the kill and death counts (F15) and `dwMaxPlayers` (F14) | 16 player records (`src/vplus/cars.h:12`) | impractical for now (8 is already the PC's design) |

### Roadmap items

- **F1, host migration.** The groundwork is in the stock exe: sessions are opened with `DPSESSION_MIGRATEHOST` (F14),
  and `DPSYS_HOST` is handled: the new host raises its host flag, announces itself and resets the per-player network
  state (F15). F1 is therefore less about migrating the session than about keeping the match state consistent after
  the change, which the mod's HOST LEFT page now ends instead. A leaver's car is wrecked (HP -1). A computer driver
  taking it over, as in OpenTM2, is hard and unverified: stock network matches create no computer cars, so one
  machine would have to drive the car and send its state over DirectPlay. The different record sizes (F1, F2) are not
  the blocker by themselves: OpenTM2 bridges the PlayStation's own different layouts by copying the place, health and
  weapons into a free computer record (`src/vplus/fixes.c:7796-7830`).
- **F3, stalls.** `DPSESSION_KEEPALIVE` is set (F14), so DirectPlay itself detects a lost connection and drops that
  player, whose car is then wrecked (F15). Whether a machine whose game loop stalls (fullscreen Alt-Tab) is dropped
  too is a hypothesis to test: nothing in the exe shows it, and DirectPlay sends its keepalive itself, not from the
  game loop, so it detects dead connections rather than a stalled game (general DirectPlay knowledge).
- **N16, enemy prototypes and more opponents.** In the x97n exe every level reports 12 cars, and the mod caps the
  opponents at 9 on three of the four paths that set them (F12). The fourth, the level-select page in mode 3
  (`0x47B8B2`), stores 12 minus the players with no cap; whether a match then runs with 10 or 11 computer cars is
  untested. The mod's range check already allows 16 records. Raising the cap runs next into the 11-record clears and
  the 0-11 clamp (F2), then the 15 slots (F3) and the 15 start points (F13). The opponent screen lays out at most 9
  icons (F2), the same as the cap. Each prototype also needs a car type of its own, because a type plays once per
  match (F3; pilot 06).
- **N12, network sync checks.** The record layouts here (8 x `0x898` from `0x5030A8`, `0x880` records from `0xE2110C`,
  the slot arrays, the DirectPlay id at `+0x894`) are what a car-record hash sampler needs. Leave camera fields out, as
  OpenTM2 does for its state hash (`src/vplus/cars.h:28-35`).
- **Handoff H14** (new match types and more players) can start from the feasibility table above.

## Next steps

- [ ] On a stock 1997 exe: confirm the computer-car array (9 records in `0x5075E8`-`0x50C2AF`), the target array at
      `0x502FB4`, the tournament table at `0x474DDC` (pointers to the 7, 6, 8, 9 and 12 cases), the lives array (the
      ten operands that now hold `0xE20200`/`0xE20201`; expected settings `+0x17 + i`, `0x624EBF + i`) and `dwFlags`
      0x44 (`match_refgaps.py`, `weap_ptrtab.py`, `dis.py`, `ai_relocrefs.py`).
- [ ] In game (the kit, read-only), in a one-player Challenge Match with N enemies: read `0x5075E0` (expect 1),
      `0x50C2B0` (N), `0x503084` (N + 1) and the kind bytes `0x502FDC` + slot (one 0, then 1s, then 2s).
- [ ] In game (read-only): set up a one-player Challenge Match through the level-select page (mode 3, the uncapped
      path at `0x47B8B2`) and read the opponents byte `0x624EAA` and the count `0x50C2B0`. 11 would mean that no cap
      applies on that path; note what the opponent screen shows.
- [ ] Read each slot object's id: the dword at `[0x503048 + 4*slot] + 0x158`. Expect 1 for the player and 50, 51, ...
      for the computer cars.
- [ ] Watch `0x50C2B4` fall with each kill. At the last one, expect `0x502F94` = 1, `0x502F78` = 1, `0x58A93C` = 1,
      event byte `0x58A920` = 3 and the delay dword `0x58A91C` counting down from 420 (210 after Dark Tooth).
- [ ] Lose a tournament round: expect event 1 queued, then settings `+0x17` (`0x624EBF`) one lower. Compare with the
      mod's lives byte `0xE20201` and with the HUD's "Lives:" digit.
- [ ] On two PCs in a network match: read the host flag (the dword at `0x50F9A8 + 0x0C`) on both, quit the host, and
      check that the other PC's flag becomes 1. Read each player record's `+0x894` and the kill counts `0x50E0B4`
      before and after a kill. This fits the F1 tests of the mod's HOST LEFT page.
- [ ] In the mod's two-player mode: read `0x520E90` (expect 0), and `0xA03AD8` and `0x50C2BC` (non-zero only in that
      mode). Read the highest view index `0xA0413C`: expect 0 in a one-player match and 1 in that mode.
- [ ] Static: before any 16-slot patch, list every `cmp reg, 0xF` and every 15-entry array indexed by a slot outside
      the car module (HUD target lists, AI target choice), and check the opponent screen at `0x481A23` with 10 or more
      opponents in the x97n exe.
- [ ] Static: confirm the car reset that a respawn would reuse. Start from the player-car setup `0x437850`: its
      stock Endurance call at `0x458798` and the mod's respawn call at `0xE16E28`. Then find how the local player's
      car comes back in a stock Endurance match (the re-deal at `0x45A1DE`, `0x4327FC`, is a starting point).
- [ ] Add the high-confidence rows to the [address map](README.md#address-map) when the lead merges the pilots.

## Reproduce

Run the scripts with `python -I` from a folder that does not contain the exe. `begtext.txt` is a listing made with
`weap_lindis.py EXE begtext.txt BEGTEXT`.

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/match_loopbounds.py begtext.txt 0x898
python -I research/opentm2-v1.1.11/rosetta/tools/match_loopbounds.py begtext.txt 0x880
python -I research/opentm2-v1.1.11/rosetta/tools/match_refgaps.py TM2_V148x97n_windowed.exe 0x5075E0 0x50C2C0 0x100
python -I research/opentm2-v1.1.11/rosetta/tools/ai_relocrefs.py TM2_V148x97n_windowed.exe 0x502FA4 0x502FA8
python -I research/opentm2-v1.1.11/rosetta/tools/ai_relocrefs.py TM2_V148x97n_windowed.exe 0x50C2C8 0x50E0AC
python -I research/opentm2-v1.1.11/rosetta/tools/ai_relocrefs.py TM2_V148x97n_windowed.exe 0xA0413C 0xA04140
python -I research/opentm2-v1.1.11/rosetta/tools/ai_relocrefs.py TM2_V148x97n_windowed.exe 0xE20200 0xE20202
python -I research/opentm2-v1.1.11/rosetta/tools/xref.py TM2_V148x97n_windowed.exe 0x474E0C 0xE11500 0xE11520 0x43289C
python -I research/opentm2-v1.1.11/rosetta/tools/match_dpcalls.py begtext.txt 0x4AA000 0x4AB000
python -I research/opentm2-v1.1.11/rosetta/tools/weap_ptrtab.py TM2_V148x97n_windowed.exe 0x474DDC 12
python -I research/opentm2-v1.1.11/rosetta/tools/dis.py TM2_V148x97n_windowed.exe 0x458A44 0x150
```
