# Rosetta tools: static helpers for locating PS1 knowledge in the 1997 PC exe

Small Python scripts used by the [car stats pilot](../01-car-stats.md). They read an exe from disk and print what
they find. They never run the exe and never write to it.

Set up a virtual environment with `pefile` and `capstone`. Run each script with `python -I`, from a folder that does
not contain the exe.

| Script | What it does |
|---|---|
| `dis.py EXE VA LEN` | Disassembles `LEN` bytes from virtual address `VA` (hex) |
| `xref.py EXE VA...` | Lists direct `call`/`jmp` (rel32) references to the given addresses in every code section |
| `dataref.py EXE VA...` | Lists 32-bit little-endian copies of the given addresses in every section (pointer tables) |
| `carstats.py EXE OUT.json` | Follows the car stats function's compare tree for each type code `0x00`-`0xF0` and collects every `mov [reg+offset], value`. Assumes the x97n layout: compare tree at `0x438502`, shared tail at `0x438547` |
| `scanfuncs.py EXE` | Finds per-car stats setter functions by their prologue (`push edx; mov word ptr [eax+0x5c], imm`) |
| `modjumps.py EXE LO HI` | Lists calls and jumps from a code range into the mod's added sections (`>= 0xE10000`) |
| `weap_lindis.py EXE OUT [SECTION]` | Writes a linear disassembly of one code section (default: the first executable one) to a text listing, one `address mnemonic operands` line per instruction. The `weap_*` listing tools below read it. Used by the [weapons pilot](../03-weapons-and-specials.md) |
| `weap_around.py LISTING BEFORE AFTER VA...` | Prints the listing lines around each address |
| `weap_funcof.py LISTING VA... [--callers N]` | Names the function holding each address (the nearest direct `call` target at or below it) and lists the calls to it. Misses functions reached only through pointers, jump tables or hooks |
| `weap_casepush.py LISTING STOP [NAME=]VA... [--max N]` | Walks `switch` cases from each start until `jmp STOP` or `ret`, and prints the pushes, calls and immediate `mov`s: the arguments of each call, such as a pushed damage value |
| `weap_immscan.py LISTING LO HI NUM...` | Lists the instructions in an address window that use any of the given numbers, such as a radius or a time |
| `weap_relocrefs.py EXE RANGE...` | Lists every absolute reference into the given address ranges (`LO-HI` hex), from the exe's relocation table: operands and pointer tables, with no false hits |
| `weap_ptrtab.py EXE VA N` | Dumps `N` dwords from `VA` (a jump table or a message table) and shows the string each points to, if any |
| `ai_relocrefs.py EXE LO [HI]` | Lists every place that stores an address in `[LO, HI)`, from the exe's base relocations (an exact index of the references to a global), with the instruction that holds it. Used by the [AI and difficulty pilot](../02-ai-and-difficulty.md) |
| `ai_lindis.py EXE SECTION OUT.txt` or `ai_lindis.py EXE LO HI OUT.txt` | Writes a linear disassembly of a section or an address range to a text file (`VA mnemonic operands` per line), the input of the next two scripts |
| `ai_fieldscan.py LIN.txt NAME=OFF...` | Finds reads and writes of struct fields in a linear disassembly, including Watcom's `mov r32, dword [base+F-2]; sar r32, 0x10` load of the 16-bit field at `F` |
| `ai_funcs.py LIN.txt VA...` | Names the function that contains each address and lists its direct callers (approximate function starts) |
| `ai_callgraph.py EXE ROOT... [--gated WRAP=ORIG,...] [--depth N]` | Recursive-descent call graph from root functions. With `--gated`, lists the direct calls to a hooked function that bypass the mod's wrapper (calls a debug flag cannot stop) |
| `hud_callmod.py EXE FUNC_VA [--window N] [--divisor D]` | For every direct call to a function, shows the constant divisors (`idiv`/`div`) and `and eax` masks applied to its result in the next `N` instructions: finds `rand() % D` sites. With `--divisor 5` and rand() at `0x4899C2` it lists the radar's four `rand() % 5` tests. Used by the [radar, views and HUD pilot](../05-radar-views-hud.md) |
| `draw_lindis.py EXE LO HI OUT.txt` | Writes a linear disassembly of an address range (hex) to a text file, one `VA bytes mnemonic operands` line per instruction; it skips data bytes instead of stopping (capstone `skipdata`), so a whole code section can be dumped and searched with `grep`. Used by the [draw order and depth pilot](../07-draw-order-and-depth.md) |
| `draw_callgraph.py LISTING LO HI` | From a `draw_lindis.py` listing, lists every direct `call` target inside `[LO, HI)` with its callers (the first 12, then the count) |
| `draw_dxguids.py EXE` | Finds the DirectDraw and Direct3D (DirectX 5) interface IDs in the file, and the code that references each one (a 4-byte immediate equal to the ID's address): shows which interfaces and devices (HAL, RGB, ramp, MMX) the exe asks for |
| `draw_vtcalls.py EXE LO HI [OFF...]` | Lists COM vtable calls `call [reg + OFF]` in a range with the values pushed before each (the method's arguments after `this`). Names the state id of `IDirect3DDevice2::SetRenderState` (`OFF` = `5c`); other offsets: `74` DrawPrimitive, `28`/`2c` BeginScene/EndScene, `18` CreateSurface on a DirectDraw object |
| `match_loopbounds.py LISTING STRIDE [WINDOW]` | For every `add reg, STRIDE` and `imul reg, reg, STRIDE` in a linear listing, prints the next `cmp`: the fixed bounds (count x stride, or a count) and the count-driven loops over a record array. Misses Watcom's shift-and-add multiplies. Used by the [players, cars and match rules pilot](../08-players-cars-and-match-rules.md) |
| `match_refgaps.py EXE LO HI [MINGAP]` | From the base relocations, lists the referenced addresses in `[LO, HI)` and the unreferenced gaps between them: finds arrays a patch moved away (compare the gap's size with the moved array's) and the bounds of packed arrays |
| `match_dpcalls.py LISTING LO HI` | Lists `call [reg + OFF]` sites in a range with the IDirectPlay2/3A method at that vtable offset (`60` Open, `64` Receive, `68` Send, `74` SetPlayerData...); its docstring gives the DPSESSIONDESC2 offsets. A lead finder: confirm the object is the DirectPlay interface |
| `match_offva.py EXE OFFSET...` | Converts file offsets (as `strings -t x` prints them) to virtual addresses, with the string found there; skips Watcom's `.bss`, which has no file data |
| `audio_iatcalls.py EXE NAME...` | For imported functions (`mciSendCommandA` or `WINMM.dll!auxSetVolume`), prints the import slot and every `call [slot]` (with or without Watcom's CS prefix), every thunk `jmp [slot]`, and every rel32 call to such a thunk, in all code sections. Used by the [audio and music pilot](../09-audio-and-music.md) |
| `audio_vcalls.py LISTING OBJPTR VTOFF SLOT [WINDOW]` | Lists virtual calls through a global object pointer (`obj <- [OBJPTR]`, `vt <- [obj+VTOFF]`, `call [vt+SLOT]`) with the `EDX`/`EBX`/`ECX` values and pushes set before each: for example the music object's play slot and its track numbers |
| `audio_callargs.py LISTING N TARGET...` | For every direct call to the given functions, prints the last values loaded into `EAX`, `EDX`, `EBX`, `ECX` and the pushes in the `N` lines before it: for example every `soundPlay` call with its sound code |
| `audio_grydump.py BANK.GRY [--waves]` | Describes a PC sound bank (`.GRY`): header counts, each program's instances and voices (wave, volume, loop flag, semitone), the wave formats, and the loader's limits (70 waves, `0x2625A0` bytes of wave data). Written from the loader's disassembly; not yet run on a real bank |
| `cars_swscan.py EXE N[,N2...]` | Finds small switches by byte pattern: a `cmp reg, N` shortly before `jmp cs:[reg*4 + TABLE]`, with the first table targets. Works where a linear disassembly loses sync on Watcom's jump tables. `0xe` lists the eleven switches on car numbers 0-14. Used by the [car slots pilot](../06-car-slots-and-car-files.md) |
| `cars_jtmap.py EXE TABLE_VA COUNT [INSNS]` | Prints each case of a jump table: index, target, and the first instruction(s) there, with the C string an immediate points to. Shows what a switch returns per car number or type |
| `cars_sdis.py EXE VA LEN` | Disassembles `LEN` bytes from `VA` (an instruction boundary) and annotates every immediate or displacement that points at a printable C string |
| `cars_relocs.py EXE LO [HI]` | Lists the base-relocation entries in an address window with the dword each holds now, and says when a position sits inside a hook's `call`/`jmp` or in nops. A relocation entry marks an absolute operand of the original code, so this shows which instruction form a hook displaced |
| `cars_cleanrefs.py EXE LO HI [MINGAP] [--hooks LO2]` | Like `match_refgaps.py`, but drops relocation entries whose position a hook's `call`/`jmp` (target at or above `LO2`, default `0xE10000`) or nops now cover, and lists them apart. In this exe those entries hold jump displacements such as `0x0099C566`, which a plain scan reports as references. Prints the true unreferenced gaps, such as the 1,200,000-byte model buffer at `0x626018` |

Never commit the exe or other game files next to these scripts. Record the facts the scripts find (addresses,
offsets, values) in the research notes instead.
