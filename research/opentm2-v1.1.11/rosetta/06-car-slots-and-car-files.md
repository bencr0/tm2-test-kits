# Pilot 06: car slots, car files and every car-indexed table in the 1997 PC exe

**Verdict: the PC exe keeps the PlayStation's car pipeline almost unchanged, so OpenTM2's car facts carry over, and
the TM2 PC mod already uses OpenTM2's "base car" method. For D9 and F6, keep that method. A true 16th car type is a
large job.** The PC uses the same 15 car numbers in car-select order (0 Hammerhead to 14 Dark Tooth) and the same 15
type codes (`0x10`-`0xF0`), with the same mapping between them. The session loader works like the PlayStation's
`sessionLoadArenaAndCars`: the arena first, then each human's car, then each computer car. Each car's
`CARSDB\<code>.TPC` and `.DPC` load into packed buffers, with load groups 0 (arena), 1, 2, ... (cars). The PC model
container is "DCPM", version `0x43`, with the PlayStation "DXSP" header layout. The loader relocates each model in
place, using the base address in the file header. The textures are "TCPM", version `0x43`. Every car-number table
has 14 or 15 entries. Eleven switches stop at `cmp 0xE`. The loaded-model table holds 15 models (`cmp 0xF`). The 8
car objects (`0x898` bytes each) hold only the humans' cars. Computer cars use separate `0x880`-byte records: the stock
reset covers 11 of them, and in x97n they sit in the mod's `.tm2bss` section, where the mod walks up to 14. The stock
model buffer was very likely 1,200,000 bytes at `0x626018`. The mod replaced it with its 8 MB `.tm2dpc` section. The
mod adds car numbers 15-63, each a 64-byte record at `0xE1B000`, and 16 of them are filled in. Their model ids
`0x14xx`-`0x1Dxx` are remapped to a base type when the model is installed. The mod also rewrote 1,045 absolute
operands in place to point into its own sections, so the stock addresses and sizes of those tables (the computer-car
records among them) need a stock exe. A new type code beyond `0xF0` would need changes in every place listed under
"What this means for the roadmap".

## What was examined

| Item | Value |
|---|---|
| File | the x97n test-kit exe, `TM2_V148x97n_windowed.exe` (MD5 `c4128b3ae5cd3172788f9174036a1f13`) |
| Build | Watcom sections `BEGTEXT` (code, `0x410000`), `DGROUP` (data, `0x4E0000`), `.bss` (`0x4F0000`); the mod's sections `.tm2mod` `0xE10000`, `.tm2bss` `0xE20000` (`0x480000` bytes), `.tm2code` `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000` (`0x800000` bytes, no file data) |
| Code read | The session loader `0x4753A4`-`0x475A7C` and the car setup `0x475AF8`; the model install `0x4502B0`, its node walker `0x49EEE0` (start only) and object callback `0x44F20C`; the texture install `0x496FD8`; the model table `0x457428`; the car-object code `0x457468`-`0x45832A`; the computer-car setup `0x458340`-`0x458468`, the resets `0x4575C0`, the human count `0x475D34` and the computer-car stats call in `0x43B0CC`; car select and line-up code `0x47766C`-`0x4777EB`, `0x47DEB8`-`0x47DF36`, `0x481A23`-`0x481AE3`; the ending code `0x485290` and the movie player `0x4751DC`; the shell scene loader `0x4740A8`; the mod's car hooks in `.tm2mod` and `.tm2code`, including its hooks on the texture install (`0x496FE0`), on sprintf (`0x4B27E6`), on the stats tail (`0xE11700`), on carIsSelectable (`0xE1AA70`, `0xE12BA1`) and the opponent caps (`0xE12E5A`) |
| Method | Static only, with Python, `pefile` and `capstone`: linear and string-annotated disassembly, a byte-pattern scan for switches, jump-table dumps, direct-call cross-references, and the exe's base-relocation table. The `.reloc` table still lists every absolute operand of the original code, including operands the mod's hooks have overwritten. This shows what each hook displaced. It also shows 1,045 operands in `BEGTEXT` and `DGROUP` that the mod rewrote in place to point into its own sections, 982 of them into `.tm2bss` (`cars_inplace.py`). Their stock values are not in the file any more |
| OpenTM2 v1.1.11 (MIT licence), read as data | `src/mods/mods.c:19-22` (car numbers 0-14); `tools/asset_check/hd_audit.c:100-104` (the PC disc's `CARSDB` files); `src/vplus/fixes.c:1170` (carIndexToType), `:1249-1259` (session load, 737,300 bytes from `0x80019C40`), `:1337-1345` (assetInstallImage, "DXSP" check, exit(-1)); `tools/art/santa.py:24,64-74` and `src/assets/uibuild.c:2010-2047` (DXSP and TXSP headers); `src/vplus/mod_cars.c:1-19,240,248,289-299,344-346,393-394,417-423` (mod cars, picture and movie tables, settings bytes, load groups, special templates); `src/vplus/four.c:55-60` (tournamentOpponentCount); `src/ui/options.c:1431-1449` (password decoder), `:6799-6816` (carIsSelectable), `:9407-9412` (movie player, winner movies). Short quotes in this note are from OpenTM2 (MIT licence) |
| Searched for | The two-letter car codes and `CARSDB\`, `BIOS\`, `Movies\` strings; `cmp reg, 0xE` / `0xF` before a jump table; the magics "DCPM", "TCPM", "DXSP", "TXSP" and the version `0x43`; the strides `0x898` and `0x880` with their loop bounds; references to the settings block `0x624EA8`; `rand()` (`0x4899C2`) callers near the line-up code; references into `0x626018`-`0x9F6918` |

Name used below: the **car number** is the car-select index 0-14 (OpenTM2's "car-select numbers"). The **type code**
is `0x10`-`0xF0`. The **human slot** i is one of the 8 car objects (0-7), which hold the humans' cars. The
**computer index** j numbers the computer cars, which have their own records (F9). The **model index** is an entry in
the loaded-model table (0-14).

## Findings

| Id | PS1 fact (OpenTM2 source) | PC exe location | Evidence summary | Confidence |
|---|---|---|---|---|
| F1 | The PC disc has one `CARSDB\<code>.TPC` per car: AX, BB, FL, HH, HS, IR, MG, MN, OT, PV, RK, SP, ST, TH, WH (`tools/asset_check/hd_audit.c:100-104`); car numbers 0-14 run Hammerhead ... Dark Tooth (`src/mods/mods.c:19-22`) | Code strings `0x4E22BB`-`0x4E22E5`; name built as `sprintf(0x9F6920, "%s%s.%s", "CARSDB\", code, "DPC"/"TPC")` | Jump table `0x4748FC` gives car numbers 0-14 the codes DS, OT, WH, MG, PV, TH, SP, CF, IR, AX, FL, HS, ST, MN, BB. That is the OpenTM2 order, with car 0 and car 7 renamed by the mod (F21). In this uncalled helper any other value gives "UNKNOWN CAR"; the loader's inlined copies call the mod's `0xE11C20` instead (F3) | high |
| F2 | carIndexToType `0x8012B044`(settings, car) (`src/vplus/fixes.c:1170`) | Switch `0x474E70` (table `0x474E34`); the same switch inlined in the car setup at `0x475B9D` and `0x475C4C` | Car 0-11 return `0x20`, `0x30`, ... `0xD0`; car 12 (Sweet Tooth) `0x10`; 13 (Minion) `0xE0`; 14 (Dark Tooth) `0xF0`; anything else -1. This matches OpenTM2's types: the special-template mask `0x2B22` names Sweet Tooth, Mr. Grimm, Spectre, Roadkill, Axel and Shadow for types `0x10`, `0x50`, `0x80`, `0x90`, `0xB0`, `0xD0` (`src/vplus/mod_cars.c:417-423`) | high |
| F3 | (PC layout) | 11 switches with `cmp 0xE` before a jump table: `0x474938` (DPC name), `0x474A20` (TPC name), `0x474CB8` (code string), `0x474D68` (display name), `0x474E70` (type), and inlined copies `0x475687`, `0x475732`, `0x4758BF`, `0x47596A` (loader), `0x475BA6`, `0x475C55` (car setup) | Found by byte pattern (`cars_swscan.py`). The four helpers `0x474938`, `0x474A20`, `0x474CB8` and `0x474E70` have no direct callers: the loader uses its own inlined copies. `0x474D68` is called from `0x437747`, `0x477B5B`, `0x47B9D6`. Seven of the eleven default cases now go into the mod (F22): the display name (`0x474DD3: jmp 0xE11C60`), the four loader copies (`call 0xE11C20`) and the two car-setup copies (`call 0xE11C40`). The four uncalled helpers keep their stock defaults: "UNKNOWN CAR" (`0x474938`, `0x474A20`, `0x474CB8`) and -1 (`0x474E70`) | high |
| F4 | `sessionLoadArenaAndCars` `0x8012BAFC` packs the arena's model, then each car's (`src/vplus/fixes.c:1249-1252`); load groups: human h is group h+1, opponent i is group humans+i+1 (`src/vplus/mod_cars.c:344-346`) | Session loader `0x4753A4`, `EAX` = settings block `0x624EA8` | Order: level TPC (group 0), level DPC, then for i < settings`+1` the car `settings+5+i`, then for j < settings`+2` the car `settings+0xD+j`. Per car: TPC read at `ESI`, install `0x496FD8(ESI, group)`, then DPC read at `ECX`, install `0x4502B0(ECX, TPC result)`, `ECX += size`. The group counter starts at 1 (`0x475602: mov edi, 1`) and goes up by one per car | high |
| F5 | The PS1 area is 737,300 bytes from `0x80019C40` (`src/vplus/fixes.c:1250-1251`) | DPC buffer: stock very likely `0x626018` (1,200,000 bytes); x97n: `0x12D0000` (`.tm2dpc`, set by hook `0x4753B5: call 0xE11920`). TPC buffer `0x74AF98` (very likely 2,800,000 bytes). Totals: DPC bytes `[0x9F6918]`, TPC bytes `[0x9F691C]`; file name buffer `0x9F6920` | The relocation entry at `0x4753B6` proves the overwritten 5-byte instruction had an absolute operand, which fits `mov ecx, imm32`. The hook returns `ECX = 0x12D0000`. The shell scene loader `0x4740A8` still reads models to `0x626018` and hands that address to `0x49EE90`, the same call the session loader makes with `ECX`. No relocated operand that still holds its stock value points inside `0x626019`-`0x74AF97` or `0x74AF99`-`0x9F6917`. Both sizes are round decimal numbers, as for C arrays. Both sizes rest on this one gap inference, which cannot see the 1,045 operands the mod rewrote in place | high for the TPC buffer address `0x74AF98` (read at `0x4753C7`), the totals and the x97n buffer; medium-high for `0x626018` and for both buffer sizes |
| F6 | assetInstallImage `0x80120EF4`(buf, group) checks "DXSP" and calls exit(-1) on failure (`src/vplus/fixes.c:1337-1345`); header magic, version `0x43`, stamp, base, `3`, table pointer at `+0x14`, table = count + object pointers (`tools/art/santa.py:74`; `src/assets/uibuild.c:2047`) | Model install `0x4502B0` | `cmp ebx, 0x4d504344` ("DCPM"), `cmp [edx+4], 0x43`; on failure `mov eax, -1; call 0x4A1EE1` (it looks like the runtime's exit). Base = `[+0xC]`; table = `buf + ([+0x14] - base)`; count = first dword; each entry is rewritten in place to `buf + (entry - base)`, then walked by `0x49EEE0` and registered through `0x4A15D4` with the callback `0x44F20C`. The same layout as DXSP, with only the magic changed | high (the exit: medium) |
| F7 | Texture container "TXSP", version `0x43`, stamp, count at `+0xC` (`src/assets/uibuild.c:2019`) | Texture install `0x496FD8` | `cmp dword ptr [edi], 0x4d504354` ("TCPM"), `cmp dword ptr [ecx], 0x43`; on a bad header it returns -1, with no exit. Reads `[+8]` and adds `[+0xC]` to a running count | high |
| F8 | (PC layout; OpenTM2's mod cars give each car its own model, hung on its base car: `src/vplus/mod_cars.c:1-4`) | Object callback `0x44F20C`: ids >= `0x2328` go to the UI path, the rest go to the binary-search switch at `0x44F86D`. Loaded-model table: type words `0x503028`, object pointers `0x503048`, count `[0x503084]`, at most 15 (`0x457432: cmp ecx, 0xf`) | Each type `0x10`-`0xF0` has its own case, for example `0x45025F: cmp eax, 0x10; je 0x44F273` and `0x44F2AC: mov edx, 0x20; call 0x457428`. The three model arrays are packed back to back: `0x503028` + 15 words (to `0x503046`, then a 2-byte pad), then `0x503048` + 15 dwords, then `0x503084` | high |
| F9 | (PC layout; OpenTM2: 10 opponent slots in the settings, and an arena has room for "8-11" cars, `src/vplus/four.c:59-60`) | Human cars: 8 car objects of `0x898` bytes at `0x5030A8` (accessor `0x45AFBC`), count `[0x5075E0]` = settings`+1` (humans, stored at `0x475DA7`-`0x475DAF`). Per-slot tables: bytes `0x502F80`, model object pointers `0x503088`, bytes `0x507568`, model indexes `0x507570`, type words `0x5075B0`. Computer cars: separate `0x880`-byte records, in x97n at `0xE2110C + 0x880 × j` (`.tm2bss`), count `[0x50C2B0]`, tables `0xE20094` (model index) and `0xE20040` (model object). Per model, `0x502FEC` holds the human slot or the computer index | Human objects: the reset loop stops at `cmp ebx, 8` (`0x4574A9`) and `cmp eax, 0x44c0` (`0x457609`, 8 × `0x898`); the byte table `0x507568` starts right where an 8th object ends. Computer cars: the car setup passes j to `0x458340`, which counts the car and builds the record in `0x4583C8` (`j × 0x880`, `mov esi, 0xe2110c`); the stock reset covers 11 records (`0x45761F: cmp eax, 0x5d80`). The mod's walk takes up to 8 human objects (`0x12A0CF6: cmp edx, 8`) and up to 14 records (`0x12A0D1D: cmp edx, 0xe`). So 8 limits the humans, not the cars in a match | high (8 human objects; separate computer records); medium (what each per-slot table means; the stock record count and address, which the mod's in-place patches hide) |
| F10 | PS1 settings block: humans `+4`, opponents `+5`, human cars from `+8`, level `+24` (`src/ui/options.c:6810`; `src/vplus/mod_cars.c:295`; `src/vplus/fixes.c:4481`) | PC settings block `0x624EA8`: mode `+0`, humans `+1`, opponents `+2`, human cars from `+5`, computer cars from `+0xD` (12 bytes are reset at `0x477CBD`), level `+0x1F` (`0x624EC7`), Dark Tooth flag `+0x21` (`0x624EC9`) | The loader's two loops read these bytes and compare with `+1` and `+2`. The line-up code writes `[0x624EAA] = count(level) - [0x624EA9]` (`0x47B8B2`-`0x47B8BF`). The PC layout differs from the PS1 layout | high for `+1`, `+2`, `+5`, `+0xD`, `+0x1F`; medium for `+0` and `+0x21` |
| F11 | carIsSelectable `0x8012CC10`: locked cars, the game type's drivers, and not a car already in the settings block (`src/ui/options.c:6803-6806`) | `0x47766C` (entry hooked: `jmp 0xE1AA70`); a lock-only twin at `0x47770C` | Car 12 (Sweet Tooth) needs flag `[0x9F6C1C]`, car 13 (Minion) needs flag `[0x9F6C1D]`. The car must not be among the humans' cars (`0x624EAD + i`, i < `[0x624EA9]`) or the opponents' (`0x624EB5 + j`, j < `[0x624EAA]`). In x97n both Sweet Tooth tests end in an unconditional `jmp` (`0x477681`, `0x477718`) where the shape needs a conditional one. The mod's hook first does its own unlock test for cars 12, 13 and 30 (only when its mode value is 1), then rejects every car whose bit is clear in a per-mode roster mask (`0xE12BA1`: `bt` with the masks at `0xE12BEC`) | high (checks); medium (stock jump bytes) |
| F12 | Random computer cars: "the 13 cars to draw from" (`src/vplus/four.c:60`); OpenTM2's own random player car is never Minion or Dark Tooth (`src/ui/options.c:6803`) | Opponent fill `0x477738` | If `[0x624EC9]` is set, opponent 0 = 14 (Dark Tooth) and stop. Otherwise it sets `[0x9F6C1C] = 1` for the duration, then for each opponent draws `rand() % 31` (`0x477751: mov ecx, 0x1f`) until `0x47766C` accepts the car. 31 = car numbers 0-30, the x97n roster, so the divisor is probably a mod patch. Two quick-start setups (`0x477C99`, `0x477F4E`) also draw `rand() % 31`, for human 0's car; the mod's `0xE13F40` then swaps the bosses (13, 14 and extended cars 23, 25) for another car before storing `[0x624EAD]` | high (logic); low (stock divisor) |
| F13 | tournamentOpponentCount `0x8012AFE8`(settings, level) is a level's cars with the humans included (`src/vplus/four.c:55-58`) | `0x474E0C` (level in `DL`, table `0x474DDC`) | In x97n all 12 level entries point at `mov al, 0xc`. Unused case bodies return 7, 6, 8 and 9, so the stock per-level values were probably among 6, 7, 8, 9 and 12. The callers subtract the humans. Three of the four stock callers then cap the computer cars at 9 (`0xE11500`, `0xE11520`), and the caps' shared tail `0xE12E5A` sets 0 when the mod's mode byte `[0xE127C4]` is 3 and `[0x624EA8]` is 1. The fourth caller, `0x47B8B2`-`0x47B8BF`, stores the difference with no cap (up to 11). Computer cars have their own records (F9), so 9 to 11 of them do not overrun the 8 human car objects | high (the x97n table and callers); medium (the stock per-level values) |
| F14 | carBioPictureFiles `0x80164868`, 4 bytes per car, cars 0-13 (`src/vplus/mod_cars.c:240`) | CAR INFO picture table `0x4E8024`: 14 pointers, `BIOS\HHINFO.TIM` ... `BIOS\MNINFO.TIM`, by car number | The reader at `0x47DF24` is now `call 0xE11DC0; nop; nop`. The relocation entry at `0x47DF27` (offset +3 in 7 bytes) fits the original `mov eax, [eax*4 + 0x4e8024]`, and the hook does exactly that for car < 14 | high |
| F15 | Winner movies table `0x801648C4`: 12 bytes per car (name, frames, wide), cars 0-13 (`src/vplus/mod_cars.c:248`; `src/ui/options.c:9407-9412`) | Table `0x4E81D0`: 14 entries of 12 bytes, `Movies\MONSTERT.AVI` (car 0) ... `Movies\MINION.AVI` (car 13) | Entry = name pointer, frame count, wide flag. Nothing in the exe points into `0x4E81D0`-`0x4E8277` any more. The ending block `0x4852AC`-`0x4852DB` was replaced by `call 0xE127D0`, nops and `jmp 0xE1C540`. Its relocation entries `0x4852AE`, `0x4852B9`, `0x4852BF`, `0x4852C5`, `0x4852CB`, `0x4852D8` show six absolute operands. A reconstruction that reads the car byte, multiplies by 12, loads wide, frames and name from the table and calls the movie player fits all six positions and the 48 bytes exactly | high (table); medium (original reader) |
| F16 | The movie player `8012B898`(settings, file, last frame, wide, skip check) (`src/ui/options.c:9407-9408`) | `0x4751DC` | `0x4852E4`: `push 0x4777f4; mov ecx, 1; mov ebx, 0x76; mov edx, "Movies\YOUWON.AVI"; mov eax, edi (0x624EA8); call 0x4751dc`. The same argument order, and the body's `ret 4` fits one stack argument. But in x97n the body uses only `EDX` (the file): it overwrites `EAX`, `EBX` and `ECX` before reading them, never reads the stack argument, and has two 5-byte nop runs (`0x4751F8`, `0x47521F`). So only the call sites show the argument roles | medium |
| F17 | (PC layout) | Display names: switch `0x474D68` (table `0x474D2C`) | Car number to name: "Darkside" (car 0, mod data `0xE1AB00`), "Outlaw 2", "Warthog", ..., "Crimson Fury" (car 7, `0xE1AB1A`), ..., "Sweet Tooth", "Minion", "Dark Tooth"; default `jmp 0xE11C60` | high |
| F18 | (PC layout) | HUD names `0x4E6870`: 15 pointers by type index ("SWEET TOOTH", "DARKSIDE", ... "DARK TOOTH"); type to index `0x45BB20` over the word list `0x4E7428`; index to type `0x45BB44` | `0x435E68: cwde; call 0x45bb20; mov eax, [eax*4 + 0x4e6870]`. `0x45BB20` searches only 14 words (`cmp eax, 0x1c`) of a 15-word list `0x10`-`0xF0`, and returns 14 when nothing matches. So `0xF0` still maps to 14, by luck. The per-type records `0x50F8F4` (15 × 12 bytes, accessor `0x464FB8`) use the same index | high |
| F19 | (PC layout) | Line-up card ids of the computer cars: `0x2329 + car number` | `0x481AB7`, in a loop over j < `[0x624EAA]` only: `mov al, [ecx + 0x624eb5]; movsx dx, al; add edx, 0x2329; mov word ptr [eax], dx`, into the first word of a descriptor built on the stack. These ids are >= `0x2328`, the UI branch of F8. Not shown: that car select uses the same ids, or that they name objects in the scene files `SHELLDB1\CARSDS`, `AICARSDS`, `CARCARDS`. `0x2329` is also loaded as a base in many other shell routines | medium (line-up id); medium-low (car-select cards) |
| F20 | Password decoder `8012CE7C`: level `((code >> 1) & 7) + 1`, car `((code >> 4) & 15) - 4`, flag `(code >> 9) & 1`, check `(code >> 10) & 15 == (car + 1) * (level - 1) % 13`, car 0-11 only (`src/ui/options.c:1431-1449`) | Encoder `0x4777A0` (called from `0x47426A`) | Builds `((level-1)*(car+1) % 13) << 10 + flag << 9 + (car << 4) + 0x40 + 2*level - 2`: the exact inverse. The 4-bit car field holds car + 4, so only cars 0-11 have passwords | high |
| F21 | (TM2 PC mod change) | Car 0 and car 7 | The code strings read DS and CF where the PC disc has HH and RK. The names are "Darkside" and "Crimson Fury", and the HUD names "DARKSIDE" and "CRIMSON FURY" (`0xE1AB0D`, `0xE1AB2B`). The picture and movie tables still name Hammerhead's and Roadkill's files, and the stock display names "Hammerhead" (`0x4E249F`) and "Roadkill" (`0x4E24E1`) are still in `DGROUP`, now unreferenced. Hammerhead and Roadkill come back as extended cars 26 and 28 (F22); record 29 ("H1") is a second "Hammerhead", on base `0xB0` | high (x97n); medium (stock strings HH, RK) |
| F22 | OpenTM2's mod cars: number `0x20 + m`, built on a base car's stats, special, sounds and hit box, with their own model and textures (`src/vplus/mod_cars.c:1-4`) | The mod's extended cars: 64-byte records at `0xE1B000 + 64 × car` for car numbers 15-63; 16 filled in (15-30) | Record: `+0` code (for `CARSDB\<code>`), `+4` model id word (`0x14xx`/`0x15xx`, low byte = base type), `+6` base type byte, `+7` flags, `+8` armor, `+0xA` top speed, `+0xC` name, `+0x30` picture file. The stats tail hook `0xE11700` finds a car's record by its full model id and, when bit 0 of `+7` is set, copies `+8` and `+0xA` to stats `+0x3A` (armor) and `+0x52` (top speed). Default-case hooks: code `0xE11C20`, type `0xE11C40`, name `0xE11C60`, picture `0xE11DC0` (also car 14). The model id hook `0xE11B60` rewrites ids `0x1400`-`0x1DFF` to their base type and remembers the full id (`0xE20400`); `0xE11AE0` keeps full ids beside the model table (`0xE20300`); `0xE119A0` matches cars against the full ids; `0xE117C0` counts two cars with the same base type as the same car | high |
| F23 | (TM2 PC mod addition) | Extra model loader `0x12A3500`, reached from the session loader's end (`0x475A6F: call 0x12A3100`, which calls it at `0x12A3188`) | Files `CARSDB\RC_xx.DPC` and `.TTX` (names 64 bytes apart at `0x12A7000`). Each DPC goes 16-byte aligned after the session's models: `[0x9F6918] + 0x12D0000`, refused past `0x1AD0000`, with a "DCPM" check. Each TTX goes into a `VirtualAlloc` block (at most 4 MB), with a "TCPM" check, at most `0x7F0` textures, then the game's `0x496FD8` | high (checks); medium (purpose) |

### F1. The `CARSDB` codes and file names

`cars_jtmap.py` on the jump table of `0x474938` gives, per car number:

```
  0 DS   1 OT   2 WH   3 MG   4 PV   5 TH   6 SP   7 CF
  8 IR   9 AX  10 FL  11 HS  12 ST  13 MN  14 BB
```

The strings sit in a row at `0x4E22BB`-`0x4E22E5`, followed by "UNKNOWN CAR". OpenTM2's file list is alphabetical, but
the code table follows the car numbers of `src/mods/mods.c:19-22` (Hammerhead, Outlaw 2, Warthog, Mr. Grimm,
Grasshopper, Thumper, Spectre, Roadkill, Twister, Axel, Mr. Slam, Shadow, Sweet Tooth, Minion, Dark Tooth). The
loader's inlined copy builds the name like this:

```
004757b8  push eax                 ; the code, e.g. "OT"
004757b9  push 0x4e22ab            ; "CARSDB\"
004757be  push 0x4e22b3            ; "%s%s.%s"
004757c3  push 0x9f6920            ; name buffer
004757c8  mov ebx, 2
004757cd  call 0x4b27e6            ; sprintf; the "DPC" or "TPC" was pushed before the switch
```

In x97n, sprintf starts with a mod filter (`0x4B27E6: jmp 0xE16000`). It only swaps `LEVELDB\` for `LEVELT4\` when
the name is PARIS, the mod's mode byte `[0xE127C4]` is 3 and `[0x624EA8]` is 1. `CARSDB` names pass through unchanged.

### F2. Car number to type code

```
00474e70  cmp dl, 0xe
00474e73  ja 0x474edb              ; mov eax, -1
00474e79  jmp dword ptr cs:[eax*4 + 0x474e34]
          cases 0-11: mov eax, 0x20 ... 0xd0;  12: 0x10;  13: 0xe0;  14: 0xf0
```

The car setup `0x475AF8` repeats this switch inline for the humans (`0x475B9D`, car = `settings+5+i`) and the
computer cars (`0x475C4C`, car = `settings+0xD+j`). It passes the type to `0x45803C` with the human slot i, or to
`0x458340` with the computer index j (`EBX` restarts at 0 at `0x475BCA`; F9). In x97n the default case calls
`0xE11C40`, which returns the extended car's model id.

### F3. The eleven switches on the car number

`cars_swscan.py EXE 0xe` lists exactly these eleven sites:

| Switch at | Table | Returns | Default case in x97n |
|---|---|---|---|
| `0x47494A` | `0x4748FC` | DPC file name (helper, no callers) | stock: "UNKNOWN CAR" (`0x4749C1`) |
| `0x474A32` | `0x4749E4` | TPC file name (helper, no callers) | stock: "UNKNOWN CAR" (`0x474AA9`) |
| `0x474CC1` | `0x474C7C` | code string (helper, no callers) | stock: "UNKNOWN CAR" (`0x474D23`) |
| `0x474D71` | `0x474D2C` | display name (3 callers) | mod: `0x474DD3: jmp 0xE11C60` |
| `0x474E79` | `0x474E34` | type code (helper, no callers) | stock: -1 (`0x474EDB`) |
| `0x475687`, `0x4758BF` | `0x4752F0`, `0x475368` | DPC name, humans and computer cars (loader) | mod: `call 0xE11C20` (`0x4757B3`, `0x4759EB`) |
| `0x475732`, `0x47596A` | `0x4752B4`, `0x47532C` | TPC name, humans and computer cars (loader) | mod: `call 0xE11C20` (`0x47573A`, `0x475972`) |
| `0x475BA6`, `0x475C55` | `0x475A80`, `0x475ABC` | type code, humans and computer cars (car setup) | mod: `call 0xE11C40` (`0x475BAE`, `0x475C5D`) |

All eleven use 15 cases. A 16th car number needs all eleven tables to grow, or the default case to handle it. The
mod takes the second route for car numbers 15-63 (F22) in the seven copies the game calls. The four uncalled helpers
keep their stock defaults.

### F4. The session loader

```
004753b2  mov [ebp-0x14], eax      ; settings block (0x624EA8)
004753b5  call 0xe11920            ; was mov ecx, <model buffer> (F5)
004753c4  mov al, [eax+0x1f]       ; level
004753c7  mov esi, 0x74af98        ; texture buffer
...                                ; LEVELDB\<level>.TPC -> ESI, install group 0
00475544  mov eax, ecx
00475546  call 0x498d18            ; LEVELDB\<level>.DPC -> ECX
00475552  mov [0x9f6918], eax      ; model bytes so far
00475602  mov edi, 1               ; first car load group
00475661  mov edx, edi
00475663  call 0x496fd8            ; car TPC install (ESI, group)
00475668  mov [ebp-0x24], eax
0047566b  mov eax, [ebp-0xc]       ; settings + i
0047566e  mov eax, [eax+2]
00475676  sar eax, 0x18            ; byte settings+5+i: human i's car
004757eb  mov eax, ecx
004757ed  call 0x498d18            ; read CARSDB\<code>.DPC at ECX
004757f4  mov eax, [0x9f6918]      ; += size
00475805  call 0x4502b0            ; install (ECX, TPC result)
0047580a  add ecx, ebx
0047582b  mov al, [edx+1]          ; humans
0047582e  cmp eax, [ebp-8]
00475831  jg 0x47571b              ; next human
004758a6  mov eax, [eax+0xa]
004758aa  sar eax, 0x18            ; byte settings+0xD+j: computer car j
00475a63  mov al, [edx+2]          ; opponents
00475a69  jg 0x475953              ; next computer car
00475a6f  call 0x12a3100           ; the mod's extra loads (F23)
```

This is the PS1 order: arena, humans, computer cars. The groups are the PS1's too: the level is group 0 (the level
TPC install gets `xor edx, edx`), and each car gets the next group from 1.

### F5. The buffers, and where the stock model buffer was

The mod's hook replaced a 5-byte instruction at `0x4753B5`:

```
004753b5  call 0xe11920
00e11920  push edi / push ecx / push eax
00e11923  xor eax, eax
00e11925  mov edi, 0xe20400
00e1192a  mov ecx, 0x80
00e11930  rep stosd                ; clears the model-id memo (F22)
00e11932  pop eax / pop ecx / pop edi
00e11935  mov ecx, 0x12d0000       ; the model buffer is now .tm2dpc
```

`cars_relocs.py EXE 4753b5` reports a relocation entry at `0x4753B6`, inside the call. So the original instruction had
a 32-bit absolute operand at offset +1, which fits `mov ecx, imm32` (`B9 xx xx xx xx`). The shell scene loader still
uses the stock buffers:

```
004740e5  mov eax, 0x626018
004740ea  mov edx, 1
004740ef  call 0x49ee90            ; sets the current model buffer [0xA5EB60]
00474113  mov eax, 0x74af98
00474118  call 0x498d18            ; scene TPC
00474124  call 0x496fd8
00474132  mov eax, 0x626018
00474137  call 0x498d18            ; scene DPC
```

The session loader makes the same `0x49EE90` call with `ECX` (`0x4753BC`, `0x4755FA`). Across the relocated operands
that still hold their stock values (ignoring those inside the mod's hooks), the next address used after `0x626018` is
`0x74AF98` (1,200,000 bytes), and the next after `0x74AF98` is `0x9F6918` (2,800,000 bytes). So the stock layout was
very likely a 1,200,000-byte model buffer at `0x626018` and a 2,800,000-byte texture buffer at `0x74AF98`, shared by
the shell scenes and the match. Both sizes rest on this one gap inference, so both are medium-high, like
`0x626018`. Only the address `0x74AF98` (read at `0x4753C7`) is certain. The scan cannot see the 1,045 operands
that the mod rewrote in place to point into its own sections (`cars_inplace.py`; 982 into `.tm2bss`, for example
`0x4583F6: mov esi, 0xe2110c`). Their stock values are lost, and any of them could have pointed into a gap.

In the match the model buffer holds the arena and the cars, as on the PS1 (737,300 bytes there). The mod moved the
match's models to `.tm2dpc` (8 MB, up to `0x1AD0000`). The session loader still hands `0x74AF98` to the texture
install, but the install's entry now detours through the mod (F7).

### F6. The model install and its relocation

```
004502bd  mov ebx, [eax]
004502c3  cmp ebx, 0x4d504344      ; "DCPM"
004502cb  mov eax, -1
004502d0  call 0x4a1ee1            ; exit(-1), if the magic is wrong
004502d5  cmp dword ptr [edx+4], 0x43
004502e5  mov eax, [edx+0x10]      ; kept for 0x4A15D4
004502e8  mov edi, [edx+0xc]       ; base the pointers were built for
004502f4  mov edx, [edx+0x14]
004502f7  sub edx, edi             ; table offset = [+0x14] - base
0045030d  add esi, eax             ; table = buf + offset
00450311  mov eax, [esi]           ; object count, then jump to 0x45034B
0045032a  call 0x49eee0            ; per object: walk its nodes (EAX object, EDX base, BX tag)
0045032f  mov ebx, 0x44f20c        ; per-object callback
0045033b  call 0x4a15d4
0045034b  mov edx, [esi]           ; next table entry
0045034d  sub edx, edi             ; entry - base
00450363  add edx, eax             ; + buf
00450367  mov [esi], edx           ; written back in place
00450369  jne 0x450320             ; non-zero: process this object
```

This is OpenTM2's header word for word: magic, version `0x43`, stamp, base at `+0xC`, a word at `+0x10` (`3` in
OpenTM2's built images), the table pointer at `+0x14`, then the table (count, object pointers). Only the magic
differs ("DCPM" instead of "DXSP"). The base comes from each file, so a converter may build a model for any base, as
long as `+0xC` holds that base. The node walker `0x49EEE0` switches on a node kind byte 0-15 (jump table
`0x49EEA0`). Its node formats were not decoded here.

### F7. The texture install

```
00497031  cmp dword ptr [edi], 0x4d504354   ; "TCPM"
00497039  mov edx, -1                       ; bad magic: return -1
00497046  cmp dword ptr [ecx], 0x43         ; version
0049705b  mov eax, [ecx+4]                  ; [+8]
00497068  mov eax, [ecx+8]                  ; [+0xC], added to the running count [0xA36C48]
```

In x97n the entry is hooked, and the hook runs before these checks:

```
00496fe0  jmp 0xe109e0                      ; -> jmp 0xe110a0
00e110a0  cmp eax, 0xc90000
00e110a7  cmp eax, 0xe11000                 ; a buffer in [0xC90000, 0xE11000):
00e110af  mov ecx, 0xe10880                 ;   look it up in the (old, new) pairs up to 0xE10900
00e110c6  mov eax, dword ptr [ecx + 4]      ;   and use its partner
00e110cc  cmp dword ptr [eax], 0x52494452   ; else an "RDIR" header:
00e110d4  mov eax, dword ptr [eax + 4]      ;   use the address it holds
00e110d7  mov edi, eax                      ; the displaced instructions
00e110d9  mov dword ptr [esp], edx
00e110dc  jmp 0x496fe5
00496ffa  mov ecx, 0xe40000                 ; the loaded-texture table (0x30 bytes each), patched in place into .tm2bss
```

The pair table is empty in the file, so it is filled at run time.

### F8. Model ids, the object callback and the model table

The mod hooks the callback right after its prologue. Its tail shows the displaced instruction:

```
0044f215  jmp 0xe11b60
00e11c0e  cmp eax, 0x2328          ; the original instruction
00e11c13  jl 0x44f86d              ; ids below 0x2328: the object switch
                                   ; (0x2328 and up: UI objects, 0x44F220)
```

There is no relocation entry inside the hooked bytes, as expected for a plain number. In the switch, each car type has
its own case:

```
0045025f  cmp eax, 0x10
00450262  je 0x44f273              ; register the model with EDX = id
004501e7  cmp eax, 0x20 ... jbe 0x44f299
0044f2ac  mov edx, 0x20
0044f2b3  call 0x457428            ; register the model with EDX = 0x20
```

Types `0x10`, `0x50`, `0x70`, `0x80`, `0x90`, `0xB0` and `0xE0` share `0x44F273`. Types `0x20`, `0x30`, `0x40`,
`0x60`, `0xA0`, `0xC0`, `0xD0` and `0xF0` have their own stubs. The model table:

```
0045742c  mov ecx, [0x503084]      ; models so far
00457432  cmp ecx, 0xf
00457435  jge 0x45745f             ; full: 15 models
00457437  call 0xe11ae0            ; was mov word ptr [ecx*2 + 0x503028], dx (relocation entry at 0x45743B)
00457441  mov [ecx*4 + 0x503048], eax
```

The human car setup `0x45803C` finds its model by searching `0x503028` for the type. In x97n that compare is
`call 0xE119A0` (`mov di, [edx + 0xe20300]; cmp di, bx`), with the relocation entry `0x458073` inside it.

### F9. The human car objects and the computer-car records

```
004574a2  inc ebx
004574a3  add esi, 0x898
004574a9  cmp ebx, 8
004574ac  jge 0x45750a
004574ae  mov byte ptr [ebx + 0x502f80], 1
004574b5  imul eax, ebx, 0x898
004574f3  mov byte ptr [ebx + 0x507568], dl
...
00457609  cmp eax, 0x44c0          ; 8 * 0x898
0045afbc  imul eax, eax, 0x898
0045afc2  add eax, 0x5030a8        ; car object of a slot
```

The human car setup `0x45803C` stores, per slot: the type word at `0x5075B0 + 2 × slot`, the model index at
`0x507570 + 4 × slot` and the model's object pointer at `0x503088 + 4 × slot`. Per model it stores the slot at
`0x502FEC + 4 × model`. `0x503088` + 8 dwords ends exactly at `0x5030A8`, and `0x502FEC` + 15 dwords ends exactly at
`0x503028`. These tables cannot grow in place.

These 8 objects hold only the humans' cars. Their count `[0x5075E0]` is the settings block's humans byte:

```
00475da7  mov edx, [ebp-0x4c]      ; settings block (EAX of 0x475D34)
00475daa  xor eax, eax
00475dac  mov al, [edx+1]          ; humans
00475daf  call 0x458034            ; mov [0x5075e0], eax
```

Computer cars take another path. The car setup calls `0x458340` with the computer index j (F2). It finds the model,
counts the car and builds a separate `0x880`-byte record:

```
0045838a  cmp byte ptr [edi + 0x502fdc], 2        ; model not yet used by a computer car?
004583a4  mov ecx, [0x50c2b0]
004583ae  inc ecx
004583b2  mov [0x50c2b0], ecx                     ; the computer-car count
004583b8  call 0x4583c8
004583d9  mov dword ptr [eax*4 + 0xe20094], edi   ; j -> model index
004583e0  mov dword ptr [edi*4 + 0x502fec], eax   ; model -> j
004583e7  mov dword ptr [eax*4 + 0xe20040], edx   ; j -> model object
004583ee  shl eax, 4
004583f1  add eax, ecx
004583f3  shl eax, 7                              ; j * 0x880
004583f6  mov esi, 0xe2110c                       ; record 0 (x97n: in .tm2bss)
00458402  mov word ptr [eax + 0xe21112], di       ; record +6: model index
0045841e  mov word ptr [eax + 0xe21110], cx       ; record +4: j
00458439  mov byte ptr [edi + 0x502fdc], 1        ; model now used
```

The reset `0x4575C0` sets the per-model byte `0x502FDC` to 2 for all 15 models, sets 11 entries of `0xE20094` to -1
and zeroes one field of 11 records:

```
004575ec  add eax, 4
004575ef  mov dword ptr [eax + 0xe20090], ecx     ; 0xE20094 + 4j = -1
004575f5  cmp eax, 0x2c                           ; 11 entries
00457612  add eax, 0x880
00457619  mov dword ptr [eax + 0xe21108], edi     ; record +0x87C = 0
0045761f  cmp eax, 0x5d80                         ; 11 records
0045762b  mov dword ptr [0x50c2b0], edi           ; count = 0
```

So `[0x50C2B0]` counts the computer cars with distinct models, which carIsSelectable ensures (F11). The computer
record keeps its stats block at `+0x4EC`, where the human object has it at `+0x138`: `0x43B2B5: lea esi, [ecx + 0x4ec]`
comes before the stats call at `0x43B2E1`, and the mod's stats hook tests `ECX - 0x4EC` against `0xE2110C`-`0xE2990C`
(`0xE1171B`). A note for pilot 01: in that hook's second range the record is `ECX - 0x4EC`, not `ECX - 0x138`. The
mod's walk over all cars shows the same split:

```
012a0cee  cmp edx, dword ptr [0x5075e0]   ; humans
012a0cf6  cmp edx, 8
012a0cfb  imul eax, edx, 0x898
012a0d01  add eax, 0x5030a8
012a0d15  cmp edx, dword ptr [0x50c2b0]   ; computer cars
012a0d1d  cmp edx, 0xe                    ; at most 14
012a0d22  imul eax, edx, 0x880
012a0d28  add eax, 0xe2110c
```

The operands `0xE2110C`, `0xE20094`, `0xE20040` and `0xE21108` are relocated operands that the mod rewrote in place
(`cars_inplace.py`). So the stock addresses of these tables, and whether the stock game had room for more than 11
records, need a stock exe. The 11 records fit the largest level in x97n: 12 cars less one human (F13). The
`0x502FEC` table holds a human slot or a computer index, whichever wrote last (`0x4580C3`, `0x4583E0`).

### F10. The settings block

| Offset | Address | Meaning | Evidence |
|---|---|---|---|
| `+0` | `0x624EA8` | game mode | the mod tests `[0x624ea8] == 1` next to its tournament checks (`0xE1AA87`, `0xE12E63`) |
| `+1` | `0x624EA9` | humans | the loader's human loop bound (`0x47582B`); the ending loop (`0x48529E`) |
| `+2` | `0x624EAA` | computer cars | the loader's second loop bound (`0x475A63`); written at `0x47B8BF` |
| `+5` | `0x624EAD` | human cars, one byte each | read at `0x47566E`; written at `0x46ED6D` |
| `+0xD` | `0x624EB5` | computer cars, one byte each (12) | read at `0x4758A6`; written by the opponent fill (`0x47776C`); 12 bytes set to `0xFF` at `0x477CBD` |
| `+0x1F` | `0x624EC7` | level 1-12 | read by the loader (`0x4753C4`); written before `0x474E0C` |
| `+0x21` | `0x624EC9` | Dark Tooth match | the opponent fill puts car 14 in the first computer-car byte when it is set (`0x477744`) |

### F11. Which cars may be chosen

```
00477675  cmp ebx, 0xc             ; Sweet Tooth?
0047767a  cmp byte ptr [0x9f6c1c], 0
00477681  jmp 0x47768a             ; (x97n: always on)
0047768e  cmp ebx, 0xd             ; Minion?
00477693  cmp byte ptr [0x9f6c1d], 0
0047769a  jne 0x4776a4
004776aa  mov bl, [0x624ea9]       ; humans
004776b8  mov bl, [ebx + 0x624ead]
004776be  call 0xe117c0            ; same car? (x97n: same base type)
004776d7  mov bl, [0x624eaa]       ; computer cars
004776e5  mov bl, [ebx + 0x624eb5]
004776fe  mov ebx, 1               ; selectable
```

Callers: the opponent fill `0x47778B` and car-select code `0x477D15`, `0x477FCB`, `0x47A13B`, `0x480C58`.

In x97n the entry is `jmp 0xE1AA70`, and the mod adds two tests before the stock ones:

```
00e1aa70  cmp eax, 0xc / 0xd / 0x1e        ; cars 12, 13 and 30 only:
00e1aa80  movzx ecx, byte ptr [0xe127c4]   ;   the mod's mode byte
00e1aa87  cmp byte ptr [0x624ea8], 1
00e1aa90  mov ecx, 4                       ;   (mode 4 when [0x624EA8] != 1)
00e1aa98  cmp ecx, 1                       ;   unlock test only in mode 1:
00e1aaac  cmp byte ptr [ecx + 0x12924a0], 0   ;   flag min(car - 12, 2); 0 = locked
00e12bba  mov ecx, dword ptr [ecx*4 + 0xe12bec]   ; every car: the roster mask of the mode (& 7)
00e12bc1  bt ecx, eax                      ; bit clear: not selectable
00e12bce  jmp 0x477673                     ; bit set: on to the stock tests
```

When `[0x624EA8]` is not 1 the mode is 4, whose mask `0x7D7FBFFF` allows every car 0-30 except 14 (Dark Tooth), 23
("Minion", M0) and 25 ("Slayer"). So whether a car can be chosen, or drawn at random, also depends on the mask of the
current mode.

### F12. The random computer cars

```
0047773b  mov al, [0x624ec9]
00477744  mov byte ptr [0x624eb5], 0xe   ; Dark Tooth match: opponent 0 = car 14
00477751  mov ecx, 0x1f
0047775c  mov [0x9f6c1c], ah             ; Sweet Tooth allowed while drawing
0047776c  mov [eax + 0x624eb5], dl       ; store an accepted car
00477772  mov al, [0x624eaa]             ; until all computer cars are set
0047777b  call 0x4899c2                  ; rand()
00477785  idiv ecx                       ; % 31
0047778b  call 0x47766c                  ; carIsSelectable
00477796  mov [0x9f6c1c], bh             ; restored
```

The quick-start setups pick human 0's car the same way and reset the computer-car bytes:

```
00477c89  mov al, [0x4e8020]             ; the menu's level
00477c94  mov [0x624ec7], al             ; settings +0x1F
00477c99  call 0x4899c2                  ; rand()
00477ca0  mov ebx, 0x1f
00477ca8  idiv ebx                       ; % 31
00477cac  call 0xe13f40                  ; relocation entry 0x477CAE: was mov [0x624ead], dl
00477cbd  mov byte ptr [eax + 0x624eb4], bh   ; 0xFF into 0x624EB5 ... 0x624EC0
00477cc3  cmp eax, 0xd                   ; 12 computer-car bytes
00e13f40  cmp dl, 0xd / jb / cmp dl, 0xe / ja / mov dl, 0xf   ; no Minion or Dark Tooth
00e13f5e  mov byte ptr [0x624ead], dl
```

OpenTM2's own random-car option follows the same rule: "never Minion or Dark Tooth (the bosses)"
(`src/ui/options.c:6803`). That is a port design choice, not a PS1 fact.

### F13. Cars per level

```
00474e0c  mov al, dl
00474e0e  dec al
00474e10  cmp al, 0xb
00474e19  jmp dword ptr cs:[eax*4 + 0x474ddc]   ; x97n: all 12 entries -> 0x474E2D
00474e21  mov al, 7 / 00474e24  mov al, 6 / 00474e27  mov al, 8 / 00474e2a  mov al, 9   ; now unused
00474e2d  mov al, 0xc
0047b8b2  call 0x474e0c
0047b8b7  mov ah, [0x624ea9]
0047b8bd  sub al, ah
0047b8bf  mov [0x624eaa], al                    ; computer cars = level's cars - humans, no cap (up to 11)
0048519a  sub al, ah
0048519c  call 0xe11520                         ; the other callers cap: 0x46ED9C (0xE11520), 0x47A000 (0xE11500)
00e11520  cmp al, 9 / jbe / mov al, 9           ; the mod's cap
00e12e5a  cmp byte ptr [0xe127c4], 3            ; the caps' shared tail
00e12e63  cmp byte ptr [0x624ea8], 1
00e12e6c  mov al, 0                             ; mod mode 3 with [0x624EA8] = 1: no computer cars
00e12e6e  mov byte ptr [0x624eaa], al
```

So x97n allows up to 9 computer cars on three paths and up to 11 on the path at `0x47B8B2`. They use the
computer-car records, not the 8 human car objects (F9).

### F14. CAR INFO pictures

```
0047df1b  and eax, 0xff            ; highlighted car number
0047df24  call 0xe11dc0            ; relocation entry 0x47DF27: was mov eax, [eax*4 + 0x4e8024]
0047df29  nop / nop
0047df2d  call 0x46f784            ; show the picture
00e11dc0  cmp eax, 0xe
00e11dc3  jb 0xe11dd3              ; car 0-13: mov eax, [eax*4 + 0x4e8024]
00e11dc5  cmp eax, 0x40
00e11dc8  jae 0xe11ddb             ; "BIOS\HHINFO.TIM"
00e11dca  shl eax, 6
00e11dcd  add eax, 0xe1b030        ; car 14-63: the record's picture name
```

The table has 14 entries (cars 0-13), like OpenTM2's `mod->base < 14`. Dark Tooth has no stock CAR INFO picture.
The x97n record 14 supplies `BIOS\BBINFO.TIM`.

### F15. Winner movies

| Car | Entry at | File | Frames | Wide |
|---|---|---|---|---|
| 0 | `0x4E81D0` | `Movies\MONSTERT.AVI` | `0x47E` | 1 |
| 2 | `0x4E81E8` | `Movies\HUMVEE.AVI` | `0x248` | 0 |
| 13 | `0x4E826C` | `Movies\MINION.AVI` | `0x24A` | 1 |

The table stops after car 13 (the next word is `0x64`), like OpenTM2's `mod->base < 14`.

The stock reader is gone. The block `0x4852AC`-`0x4852DB` (48 bytes) is now `call 0xE127D0`, nops and
`jmp 0xE1C540`. `cars_relocs.py EXE 4852ac 4852e0` lists six relocation entries in it, so the stock block had six
absolute operands, at offsets `+2`, `+0xD`, `+0x13`, `+0x19`, `+0x1F` and `+0x2C`. One sequence in the game's own
style fits all six positions and the 48 bytes exactly. It is a reconstruction, not bytes read from the file:

| Offset | Size | Instruction (reconstructed) | Relocation entry |
|---|---|---|---|
| `+0x00` | 6 | `mov al, [esi + 0x624ead]` (human i's car) | `0x4852AE` |
| `+0x06` | 3 | `movsx eax, al` | |
| `+0x09` | 3 | `imul eax, eax, 0xc` | |
| `+0x0C` | 5 | `push <skip check>` | `0x4852B9` |
| `+0x11` | 6 | `mov ecx, [eax + 0x4e81d8]` (wide) | `0x4852BF` |
| `+0x17` | 6 | `mov ebx, [eax + 0x4e81d4]` (frames) | `0x4852C5` |
| `+0x1D` | 6 | `mov edx, [eax + 0x4e81d0]` (name) | `0x4852CB` |
| `+0x23` | 2 | `mov eax, edi` (settings block) | |
| `+0x25` | 5 | `call 0x4751dc` (movie player, F16) | |
| `+0x2A` | 6 | `mov al, [esi + 0x624ead]` | `0x4852D8` |

The kept code at `0x4852DC` (`movsx eax, al; cmp eax, 4`) follows on directly. The mod's `0xE1C540` ends with the
same `mov al, [esi + 0x624ead]` before it jumps back to `0x4852DC`. The order of the three loads is a guess; their
6-byte spacing is not.

### F16. The movie player

```
004852e4  push 0x4777f4            ; skip check
004852e9  mov ecx, 1               ; wide
004852ee  mov ebx, 0x76            ; last frame
004852f3  mov edx, 0x4e2ae0        ; "Movies\YOUWON.AVI"
004852f8  mov eax, edi             ; settings block
004852fa  call 0x4751dc
```

Other callers: `0x484FEB`, and the mod's `0xE127EB` and `0xE13C39`. The conditional jump after `cmp eax, 4` just
before this call site (`0x4852E2`) is nopped in x97n.

The body does not use the other arguments in x97n:

```
004751dc  sub esp, 0x12c
004751e2  mov ebx, 6               ; EBX overwritten before any read
004751e7  mov eax, esp             ; EAX overwritten
004751e9  call 0x499408            ; reads EDX, the file name
004751f3  mov ecx, 0xffffffff      ; ECX overwritten
004751f8  nop (5 bytes)            ; probably a removed call
0047521f  nop (5 bytes)            ; another, after mov edx, "GRY\UA2C.GRY"
00475246  mov eax, ecx
00475248  add esp, 0x12c
0047524e  ret 4                    ; one stack argument, never read
```

So `0x4751DC` is the movie player by its call sites. Its body does not confirm the roles of the other arguments.

### F17. Display names

```
00474d68  cmp dl, 0xe
00474d6b  ja 0x474dd3              ; jmp 0xe11c60 (the mod: record name for cars 15-63)
00474d71  jmp dword ptr cs:[eax*4 + 0x474d2c]
00474d79  mov eax, 0xe1ab00        ; "Darkside"
00474d7f  mov eax, 0x4e24aa        ; "Outlaw 2"
00474da3  mov eax, 0xe1ab1a        ; "Crimson Fury"
00474dc7  mov eax, 0x4e250e        ; "Sweet Tooth" (case 12)
```

### F18. HUD names and the type index

```
00435e68  cwde
00435e69  call 0x45bb20            ; type -> index
00435e6e  mov eax, [eax*4 + 0x4e6870]
0045bb28  cmp bx, word ptr [eax + 0x4e7428]
0045bb36  add eax, 2
0045bb39  inc edx
0045bb3a  cmp eax, 0x1c            ; 14 words searched
0045bb44  mov ax, word ptr [eax*2 + 0x4e7428]   ; index -> type
```

The word list is `0x10, 0x20, ... 0xF0, 0`. Index 0 is Sweet Tooth (`0x10`), so this index differs from the car
number. Callers of `0x45BB20`: `0x434A21`, `0x434C1D`, `0x435E69`, `0x43781E`, `0x464FBA`, and the mod's
`0x12A9BE7`. The mod also reads `0x4E6870` at `0xE11D00`, `0xE11D40` and `0x12A9BEC` (operand at `0x12A9BEF`, right
after its call of `0x45BB20`).

### F19. Line-up card ids

```
00481ab7  mov al, [ecx + 0x624eb5] ; computer car j
00481ac0  movsx dx, al
00481ac4  mov eax, [esp + ebx + 0x694]   ; a descriptor built on the stack
00481acb  add edx, 0x2329          ; card object id
00481ad2  mov word ptr [eax], dx
00481ad5  mov dl, [0x624eaa]
00481adf  cmp ecx, eax             ; while j < computer cars
```

This loop covers the computer cars only. The same descriptors get positions from a table at `0x4E808C` and angles
from `rand() % 10 - 5` (`0x481A27`-`0x481A9A`). Nothing here shows that car select uses the same ids, or which objects
of `CARSDS`, `AICARSDS` and `CARCARDS` they name: `0x2329` is loaded as a base in many other shell routines too (for
example `mov esi, 0x2329` at `0x47811B`, `0x47BBE7` and `0x4824E1`).

The car-select screen also keeps a cursor byte at `0x4E8021`, set to `(car + 13) % 14` at `0x47DEF3`-`0x47DF04`, a
ring of 14 cars (lead). In x97n the `+ 13` sits in the bytes that the hook `0x47DEF3: call 0xE11D90` replays
(`mov dl, al; add edx, 0xd`), after it saves the car at `0xE11DF0`.

### F20. Tournament passwords

```
004777b1  lea edx, [ebx - 1]       ; level - 1
004777b4  lea esi, [ecx + 1]       ; car + 1
004777b7  imul edx, esi
004777ba  mov esi, 0xd
004777c4  idiv esi                 ; check = (level-1)*(car+1) % 13
004777c6  shl ecx, 4               ; car << 4
004777d2  shl esi, 0xa             ; check << 10
004777d5  shl edx, 9               ; flag << 9
004777d8  add ecx, 0x40            ; (car + 4) << 4
004777dd  sub ebx, 2               ; 2*level - 2 = (level - 1) << 1
```

### F21. The renamed cars in x97n

The code strings at `0x4E22BB` and `0x4E22D0` read "DS" and "CF". OpenTM2's PC file list has `CARSDB/HH.TPC` and
`CARSDB/RK.TPC` (`tools/asset_check/hd_audit.c:101`, `:103`). The car-to-type switch still gives car 0 type
`0x20` and car 7 type `0x90` (F2). So everything keyed by type (stats, special, sounds, radar colour) is Hammerhead's
and Roadkill's, unless a mod hook changes it. The HUD names of those two types were changed in place. The stock
display names "Hammerhead" (`0x4E249F`) and "Roadkill" (`0x4E24E1`) are still in `DGROUP`, but no operand or
pointer refers to them any more: direct evidence that cars 0 and 7 were Hammerhead and Roadkill. Records 26 ("H2",
id `0x1420`, picture `BIOS\HHINFO.TIM`) and 28 ("R2", id `0x1590`, picture `BIOS\RKINFO.TIM`) bring Hammerhead and
Roadkill back as extended cars. Record 29 ("H1", id `0x15B0`, base `0xB0`) is a second "Hammerhead".

### F22. The mod's extended cars

Defaults for car numbers 15-63, as the four default cases call them:

```
00e11c20  cmp al, 0xf / jb / cmp al, 0x40 / jae
00e11c28  movzx eax, al
00e11c2b  shl eax, 6
00e11c2e  add eax, 0xe1b000        ; code string (record +0)
00e11c4e  movzx eax, word ptr [eax + 0xe1b004]   ; model id (record +4)
00e11c70  add eax, 0xe1b00c        ; name (record +0xC)
```

Model ids at install (`0xE11B60`):

```
00e11b60  cmp eax, 0x1400
00e11b67  cmp eax, 0x1e00          ; 0x1400-0x1DFF: an extended model
00e11b72  test al, 0xf             ; a car model (low nibble 0)?
00e11b76  cmp word ptr [esi + 2], ax
00e11b7d  mov ecx, 0xe20400        ; memo of (object, full id), 64 pairs
00e11b9f  and eax, 0xff
00e11ba4  mov word ptr [esi + 2], ax   ; the object now says "base type"
00e11ba9  jmp 0x44f273             ; registered like a stock car model
```

Same-car test (`0xE117C0`), used by carIsSelectable:

```
00e117d6  movzx ecx, byte ptr [ecx + 0xe1b006]   ; base type of car A
00e117dd  movzx ebx, byte ptr [ebx + 0xe1b006]   ; base type of car B
00e117e4  cmp ecx, ebx
```

So in x97n, two cars that share a base type never meet in one match. Records 0-14 hold only the base type byte
(`+6` = `0x20`, `0x30`, ... `0x10`, `0xE0`, `0xF0`), plus record 14's picture. Records 15-30 are complete. Example:
record 15 = code "N0", id `0x1430`, base `0x30`, picture `BIOS\N0INFO.TIM`.

Bytes `+7`-`+0xB` are read by the mod's stats tail hook (pilot 01's `0x438547: jmp 0xE11700`):

```
00e11701  lea eax, [ecx - 0x138]            ; a human car object? (0x5030A8-0x5097C8)
00e11715  movzx edx, word ptr [eax + 2]     ;   its model index
00e1171b  lea eax, [ecx - 0x4ec]            ; or a computer record? (0xE2110C-0xE2990C, F9)
00e1172f  movzx edx, word ptr [eax + 6]     ;   its model index
00e1173b  movzx edx, word ptr [edx*2 + 0xe20300]   ; the model's full id
00e11743  mov esi, 0xe1b3c0                 ; record 15, up to 0xE1C000 (record 63)
00e11748  cmp word ptr [esi + 4], dx        ; the record with this model id
00e1174e  test byte ptr [esi + 7], 1        ; flag bit 0
00e11754  mov ax, word ptr [esi + 8]
00e11758  mov word ptr [ecx + 0x3a], ax     ; armor
00e1175c  mov ax, word ptr [esi + 0xa]
00e11760  mov word ptr [ecx + 0x52], ax     ; top speed
```

Nine records set the flag. For example record 15 ("Outlaw") gives armor 110 and top speed 115, and record 23
("Minion", M0) gives 250 and 115. For the other records this hook leaves the base car's stats as they are.

### F23. The mod's extra model loader

```
012a350d  imul edx, ebp, 0x40
012a3510  add edx, 0x12a7000       ; "CARSDB\RC_AX.DPC", ...
012a3536  mov ecx, [0x9f6918]      ; models loaded so far
012a353c  add ecx, 0x12d000f
012a3542  and ecx, 0xfffffff0
012a3554  cmp ecx, 0x1ad0000       ; end of .tm2dpc
012a3585  cmp dword ptr [esi], 0x4d504344   ; "DCPM"
012a362d  cmp eax, 0x400000        ; TTX size limit
012a3671  call [VirtualAlloc]
012a36aa  cmp dword ptr [ecx], 0x4d504354   ; "TCPM"
012a36e1  cmp eax, 0x7f0           ; texture count limit
012a36fa  call 0x496fd8            ; the game's texture install
```

## Not found / open

- **The stock bytes of the patched sites.** This exe is already patched. The stock model buffer (`0x4753B5`), the
  opponent divisor (`0x477751`), the per-level table (`0x474DDC`), the Sweet Tooth jumps (`0x477681`, `0x477718`) and
  the code strings (`0x4E22BB`, `0x4E22D0`) are inferred. So are the stock targets of the operands the mod rewrote in
  place (next bullet). One look at a stock exe settles them.
- **Operands patched in place.** 1,045 relocated operands in `BEGTEXT` and `DGROUP` now point into the mod's
  sections, 982 of them into `.tm2bss` (`cars_inplace.py`). `cars_relocs.py` labels such entries "looks intact",
  because they hold valid addresses, but they are the mod's moves of stock arrays. Examples: `0x4583F6: mov esi,
  0xe2110c` (the computer-car records), `0x4583D9` (`0xE20094`), `0x457619` (`0xE21108`) and `0x496FFA` (`0xE40000`,
  the texture table). These moved tables are where the mod raised car-count limits. Their stock addresses and sizes
  need a stock exe, and the F5 gap scan cannot see them.
- **How many computer cars fit.** The 8 car objects hold only the humans (F9), so the 9 to 11 computer cars that x97n
  allows (F13) do not overrun them. Computer cars use `0x880`-byte records: the stock reset covers 11 records and 11
  model-index entries, the mod's walk stops at 14, and the stats hook accepts records up to `0xE2990C` (16). Other
  per-computer-car tables that the mod did not move may still have a stock size; this pilot did not search for them
  (a lead: loops bounded by `[0x50C2B0]` or `[0x624EAA]`). A memory read in a match settles what is used (Next
  steps).
- **The header word `+0x10`** of a DPC (passed to `0x4A15D4`) and the node formats under `0x49EEE0` were not decoded.
  Whether the PC `CARSDB` files use base `0x80019C40` needs the game files: the loader accepts any base.
- **The car-select scenes.** `SHELLDB1\CARSDS`, `AICARSDS` and `CARCARDS` are loaded at `0x47DCDC`, `0x480945` and
  `0x482496`. The child objects and how many cars each scene holds were not traced, apart from the line-up card ids
  (F19).
- **Radar colours, special weapons and sounds** switch on the type code too. They belong to other pilots: the blip
  colour switch is pilot 05's F5 (`0x436CB1`-`0x436F4A`), and the special-weapon cases are in pilot 03. The PS1 sound
  table by `type >> 4` (`src/vplus/fixes.c:1171`) and the special-template bits (`0x2B22`) were not searched for in the PC exe.
- **Leads:** `0x4E8020` is the menu's level (copied to `+0x1F` at `0x477C94`) and `0x4E8021` a car-select cursor (F19); the per-type records at
  `0x50F8F4` (F18) have no direct callers of their accessor.
- **The `.bss` "raw data" is an alias, not data.** The `.bss` header has a raw-data pointer of 0 and a raw size of
  `0x79C400`, more than the whole file (`0x277200` bytes). So `pefile` maps `.bss` address `0x4F0000 + x` onto file
  offset `x`: the bytes seen there are the file's own headers and sections under a shifted address, not runtime data.
  For example `0x7295B0` shows `.tm2mod`'s `BIOS\BBINFO.TIM` (`0xE123B0`), `0x73E200` the `RC_` names
  (`0x12A7000`) and `0x728FD6` the operand at `0xE11DD6`. Raw-value scans built on `pefile`'s section data (such as
  `dataref.py`) report these alias hits; ignore them. This pilot used relocated operands instead.
- **Hook artifacts in relocation scans.** A plain relocation scan of `0x626000`-`0x9F7000` (`match_refgaps.py`) also
  reports "references" at `0x9700B2`-`0x9E6D2F`. They are the mod's `call`/`jmp` displacements sitting on relocated
  positions (for example `0x0099C566` at `0x4753B6`), not addresses. `cars_cleanrefs.py` drops and lists them.

## What this means for the roadmap

- **D9 and F6, new car slots: keep the base-car method.**
  - Option (a), a car built on a base slot, is what OpenTM2 does (`src/vplus/mod_cars.c:1-19`). The TM2 PC mod
    already has the machinery: a record at `0xE1B000 + 64 × car`, a model id `0x14xx` whose low byte is the base type,
    remapped at install (F22).
  - A new car of this kind needs: its record (code, id, base type, name, picture); `CARSDB\<code>.DPC` whose car
    object has that id, with header base `+0xC` matching its pointers; `CARSDB\<code>.TPC`; and the base car's stats,
    special, sounds and radar colour. Per-car stats can come from the stats tail hook (pilot 01): the mod's hook
    already applies a record's armor and top speed when its flag bit 0 is set (F22).
  - The record number also needs its bit in the roster masks at `0xE12BEC` for each mode where the car should appear
    (F11).
  - Things that do not follow the record yet: the winner movie (14-entry table, F15; the mod has its own ending
    code), the HUD name (indexed by type, so the base's name unless the mod's `0xE11D00` hook covers it), the password
    (cars 0-11 only, F20), and the line-up and car-select cards (the line-up uses id `0x2329 + car`, F19; how car
    select picks its cards was not traced).
  - Two cars on the same base cannot be in one match (`0xE117C0`). The likely reason is per-type state (special,
    sounds, radar colour, the type word in the model table) that two such cars would share. Choose bases with this
    in mind.
- **A true 16th type (option b) is large.** Each item below must grow or learn a new code:
  - the loaded-model limit 15 (`0x457432`) and its three packed arrays `0x503028`, `0x503048`, `0x503084`, which
    would have to move to `.tm2bss`;
  - the object switch's cases (`0x44F86D`), the type list `0x4E7428` (14 searched), the HUD names `0x4E6870` (15), the
    per-type records `0x50F8F4`;
  - the stats compare tree (pilot 01), the special-weapon switches (pilot 03), the radar colour switch (pilot 05);
  - the eleven car-number switches (F3), the picture table (14), the movie table (14), the car-select ring of 14, the
    scene cards, carIsSelectable, the opponent divisor and the passwords;
  - a new value range for the code. The tables seen here hold types as 16-bit words (`0x503028`, `0x5075B0`,
    `0x4E7428`), but the mod already uses ids `0x1400`-`0x1DFF` and the UI uses ids from `0x2328`, so a new range must
    avoid both, and every use of the type would need checking.
- **The `.tm2dpc` section** replaces the stock model buffer (very likely 1,200,000 bytes) with 8 MB for the arena, the
  cars and the mod's extra models (F5, F23). The relocation reads the base from each file, so converted models can use
  any base. The session loader still reads car TPC files into the stock texture buffer at `0x74AF98` (very likely
  2,800,000 bytes). Which texture limit bigger or more car textures hit first is open. The mod already has its own
  texture paths: F23 loads TTX files into `VirtualAlloc` blocks, and the install entry swaps buffers and follows
  "RDIR" headers (F7). Other limits to check: the texture count check `0x7F0` against `[0xA36C54]` (`0x12A36E1`,
  F23) and the loaded-texture table that the mod moved to `0xE40000` (F7).
- **F9, the model node formats.** The PC install is the DXSP install with a new magic (F6). The next target for the F9
  node documentation is the node walker `0x49EEE0` and its 16 node kinds.
- **D10, car files and textures.** The load order, the groups and the per-car TPC install (`0x496FD8`, group = load
  order) are known. The car's TPC result is passed to its model install as a 16-bit tag (F4, F6).
- **N16, enemy prototype vehicles.** A prototype is cheapest as an extended car on a base (option a), drawn as a
  computer car. The opponent fill draws car numbers below 31 (`0x477751`) through carIsSelectable, so the record
  number, the unlock rules and the current mode's roster mask (`0xE12BEC`, F11) decide whether it appears at random.
  Computer cars live in the mod's `0x880`-byte records (finding F9), with the stats block at record `+0x4EC`, so a
  test enemy's stats can be read there.

## Next steps

- [ ] Compare a stock exe at `0x4753B5` (expect `B9 18 60 62 00`), `0x477751`, `0x474DDC`-`0x474E0B`, `0x477681`,
  `0x477718`, `0x4E22BB` and `0x4E22D0`, and record the stock values. Also read the stock values of the operands the
  mod rewrote in place (`cars_inplace.py`), at least `0x4583F7`, `0x4583DC`, `0x4583EA`, `0x45761B` and `0x496FFB`:
  they give the stock computer-car tables, the texture table and, with the gaps between them, their sizes.
- [ ] In-game check (scripted kit, read memory only): in a match, read the settings bytes `0x624EA8`-`0x624ECA`, the
  model count `[0x503084]`, the type words `0x503028` (15) and the full ids `0xE20300`, the human slot type words
  `0x5075B0` (8), the human count `[0x5075E0]` (expect settings `+1`), the computer-car count `[0x50C2B0]` (expect
  settings `+2`), and the totals `[0x9F6918]` and `[0x9F691C]`. Expect the totals to stay below 8 MB and the
  inferred 2,800,000 bytes.
- [ ] In-game check: start a level with 1 human and the most computer cars (up to 11 on the uncapped path, F13).
  Read `[0x624EAA]`, `[0x50C2B0]`, the tables `0xE20094` and `0xE20040` (one dword per computer car) and the records
  at `0xE2110C + 0x880 × j` (word `+4` = j, word `+6` = model index, stats block at `+0x4EC`). This settles how many
  computer cars a match really holds.
- [ ] In-game check: on the car-select screen, read `0x4E8021` while moving the cursor, the unlock flags
  `0x9F6C1C` and `0x9F6C1D`, and the mod's mode byte `[0xE127C4]` (which picks the roster mask, F11).
- [ ] Read the first `0x20` bytes of one stock `CARSDB` DPC and TPC. Confirm "DCPM"/"TCPM", version `0x43`, the base
  at `+0xC`, the word at `+0x10` and the table pointer at `+0x14`.
- [ ] Decode `0x49EEE0`'s 16 node kinds for F9 and for the converter.
- [ ] Trace the `CARSDS`, `AICARSDS` and `CARCARDS` scenes: count the card objects (`0x2329` and up), check whether
  car select uses the same `0x2329 + car` ids as the line-up (F19), and find where car select limits the list.
- [ ] For D9: write down, per extended record field, which code reads it (`0xE11C20`, `0xE11C40`, `0xE11C60`,
  `0xE11DC0`, `0xE117C0`, the stats hook `0xE11700`). In game, check that a record with flag bit 0 set gives its car
  the record's values: for record 15 ("Outlaw") read stats `+0x3A` (expect 110) and `+0x52` (expect 115) of its car
  (human object `+0x138`, or computer record `+0x4EC`).
- [ ] Search BEGTEXT for per-computer-car tables the mod did not move (loops bounded by `[0x50C2B0]` or
  `[0x624EAA]`) and note their sizes.

## Reproduce

Use a Python virtual environment with `pefile` and `capstone`. Run the scripts with `python -I`, from a folder that
does not contain the exe. They read the exe named on the command line and never execute or change it.

| Command | Shows |
|---|---|
| `cars_jtmap.py EXE 4748fc 15` | F1: code per car number |
| `cars_jtmap.py EXE 474e34 15` | F2: type per car number |
| `cars_swscan.py EXE 0xe` | F3: the eleven switches |
| `cars_sdis.py EXE 4753a4 0x6e0` | F4: the session loader, with strings |
| `cars_relocs.py EXE 4753b5` | F5: the overwritten operand in the model-buffer hook |
| `cars_cleanrefs.py EXE 626000 9f7000 0x10000` | F5: the two buffer gaps, 1,200,000 and 2,800,000 bytes |
| `cars_inplace.py EXE --to e20000-12a0000` (add `--list -1` for every site) | Method, F5, F9: the 982 operands the mod rewrote in place to point into `.tm2bss` |
| `cars_sdis.py EXE 4502b0 0xc0` | F6: the model install |
| `cars_sdis.py EXE 496fd8 0x98`; `cars_sdis.py EXE e110a0 0x41` | F7: the texture install and its entry hook |
| `cars_sdis.py EXE e11b60 0xb8`; `cars_sdis.py EXE 457428 0x20` | F8: the model-id hook (ends with the displaced `cmp eax, 0x2328`) and the model table |
| `cars_sdis.py EXE 4575c0 0x90`; `cars_sdis.py EXE 458340 0x128`; `cars_sdis.py EXE 475d34 0x80`; `cars_sdis.py EXE 12a0cec 0x49` | F9: the resets, the computer-car setup and record, the human count, the mod's walk over both arrays |
| `ai_relocrefs.py EXE 624ea8 624ecb` | F10: every reference to the settings block |
| `cars_sdis.py EXE 47766c 0xa0`; `cars_sdis.py EXE e1aa70 0x4f`; `cars_sdis.py EXE e12ba1 0x35`; `weap_ptrtab.py EXE e12bec 8` | F11: carIsSelectable, the mod's unlock test and roster masks |
| `cars_sdis.py EXE 477738 0x68`; `cars_sdis.py EXE 477c89 0x44`; `cars_sdis.py EXE e13f40 0x24` | F12: the opponent fill, a quick-start setup and the boss swap |
| `cars_sdis.py EXE 474e0c 0x24`; `cars_jtmap.py EXE 474ddc 12`; `cars_sdis.py EXE 47b8aa 0x1a`; `cars_sdis.py EXE e11500 0xd`; `cars_sdis.py EXE e11520 0xb`; `cars_sdis.py EXE e12e5a 0x1a` | F13: cars per level, the uncapped caller, the caps and their tail |
| `cars_relocs.py EXE 4852ac 4852e0` | F15: the six operands of the replaced ending block |
| `weap_ptrtab.py EXE 4e8024 14` | F14: the CAR INFO picture table |
| `cars_sdis.py EXE 4852d6 0x29`; `cars_sdis.py EXE 4751dc 0x75` | F16: the call site and the movie player's body |
| `cars_jtmap.py EXE 474d2c 15` | F17: display name per car number |
| `weap_ptrtab.py EXE 4e6870 16`; `cars_sdis.py EXE 45bb20 0x2d`; `dataref.py EXE 4e6870` | F18: the HUD names, the type index and the code that reads the table (`.bss` hits are aliases) |
| `cars_sdis.py EXE 481a23 0xc5` | F19: the line-up loop over the computer cars |
| `cars_sdis.py EXE 4777a0 0x48` | F20: the password encoder |
| `dataref.py EXE 4e249f 4e24e1` (no output: unreferenced) | F21: the stock names "Hammerhead" and "Roadkill" |
| `cars_records.py EXE e1b000 31`; `cars_sdis.py EXE e11c20 0x5c`; `cars_sdis.py EXE e11700 0x7d`; `cars_sdis.py EXE e117c0 0x27` | F21, F22: the extended records, the default-case hooks, the stats hook and the same-car test |
| `cars_sdis.py EXE 12a3500 0x27e` | F23: the extra model loader |
