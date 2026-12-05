# MIPS-to-C static recompiler and PS1 runtime core (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 turns the PlayStation executable SCUS-94306 into C, and the "machine" (CPU state, memory, BIOS,
> interrupts, time, CD, pads, hardware registers) that the generated code runs on; plus the symbol map in
> `src/overrides.json`. Files: `tools/recomp/` (`mips.py`, `recompile.py`, `inventory.py`, `rebase.py`,
> `rebase_arrays.tsv`, `fixture_io.py`, `test_fixtures.py`, `runtime/fixture_runner.c`, `runtime/runtime_stub.c`),
> `src/runtime/` (`core.c`, `psx_cpu.h`, `runtime.h`, `addrmap.c`, `rebase_table.h`, `abcheck.c`, `bios.c`, `hle.c`,
> `hw.c`, `stub_main.c`, `env_cache.c/.h`), `src/overrides.json`, `src/rebase.json`, `docs/RUNTIME.md`,
> `docs/RECOMP_PROTOTYPE.md`, `docs/RECOMP_INVENTORY.md`, `docs/recomp_inventory.json`, `tools/test/check_addresses.py`.

## Summary

OpenTM2's base layer is a small, well-built static recompiler: a 105-line MIPS I decoder and a 606-line Python
translator turn every one of the 1,776 functions of the PS1 executable into a C function `void F_xxxxxxxx(CPU *c)`
that works on a register array and guest RAM. A 619-line analyzer first produces a function inventory
(`docs/recomp_inventory.json`): function boundaries, 50 jump tables, 163 indirect calls, callbacks, BIOS calls, GTE
use, and every source of time and randomness. A thin runtime then stands in for the console: BIOS calls, interrupts
delivered only at "safe points" (VSync, hardware polling, leaving a critical section, DMA completion), emulated time
that advances one VBlank at a time inside `VSync`, the CD library on a disc image, and register-level DMA, timers and
SPU. 155 game and SDK functions are replaced or wrapped by host C through `src/overrides.json`, which makes that file
a compact, address-exact symbol map of the PS1 game (AI, weapons, damage, pickups, HUD, radar, menus, sound). The
work is mature: function-by-function fixtures captured from the real game passed 633 of 633 completed cases (plus 310
of 310 GTE cases), and whole-game runs of two builds produce identical per-frame state hashes. For the TM2 PC mod the
code itself does not transfer (OpenTM2 never reads or patches the 1997 PC exe), but the techniques (inventory,
symbol map, per-frame state hash, A/B differential check with a negative control, deterministic input tapes) and
the PS1 game knowledge (addresses, record sizes, timing, AI entry points, the difficulty byte) are directly useful.

## Files

| File | Lines | Role |
|---|---:|---|
| `tools/recomp/mips.py` | 105 | MIPS R3000A decoder: fields, kinds, GTE command names, delay-slot test |
| `tools/recomp/recompile.py` | 606 | The translator; writes `gen/funcs_00..15.c`, `funcs.h`, `funcs_alt.c`, `dispatch.c`, `addrmap.c`, `exe_image.c` |
| `tools/recomp/inventory.py` | 619 | Static analyzer of a PS-X EXE; writes `docs/recomp_inventory.json` and a summary |
| `tools/recomp/rebase.py` | 116 | Moves 29 retail arrays to larger storage (4 players); writes `src/rebase.json`, `src/runtime/rebase_table.h` |
| `tools/recomp/rebase_arrays.tsv` | 37 | The arrays to move: retail address, size, new entry count and size |
| `tools/recomp/fixture_io.py` | 50 | `.fix` format: CPU, GTE, scratchpad and zlib RAM on entry and exit of a function |
| `tools/recomp/test_fixtures.py` | 147 | Builds a fixture runner and replays every fixture, strict compare |
| `tools/recomp/runtime/fixture_runner.c`, `runtime_stub.c` | 58, 102 | Minimal test runtime (dispatch, a few BIOS calls, everything else logged) |
| `src/runtime/psx_cpu.h` | 171 | CPU struct, guest memory access, unaligned loads/stores, R3000 division |
| `src/runtime/runtime.h` | 183 | The `Machine` (interrupts, events, time, pads) and service prototypes |
| `src/runtime/core.c` | 200 | Dispatch, guest calls, exception/interrupt delivery, COP0 |
| `src/runtime/bios.c` | 174 | BIOS A0/B0/C0 functions, events, syscalls |
| `src/runtime/hle.c` | 513 | VSync (time), frame-boundary hook, pad buffers and test pad scripts, libcd on the disc image |
| `src/runtime/hw.c` | 447 | Interrupt controller, DMA (GPU, SPU, OT clear), root counters, SPU (48 voices) and sound thinning, WAV capture |
| `src/runtime/addrmap.c` | 59 | `ga()`/`gr()`: retail address to address in a build at another layout, and back |
| `src/runtime/rebase_table.h` | 77 | Generated: `RB_<array>` addresses and the boot-time copy table |
| `src/runtime/abcheck.c` | 131 | The A/B check: retail vs decomp-source version of a function on the same state |
| `src/runtime/env_cache.c/.h` | 72, 11 | `getenv` from a hash table read once (performance) |
| `src/runtime/stub_main.c` | 32 | Legacy `tm2pc.exe` that starts `OpenTM2.exe` |
| `src/overrides.json` | 158 | 155 PS1 functions replaced (11) or wrapped (144) by host functions |
| `src/rebase.json` | 784 | Generated: 29 arrays, 569 instruction address deltas, 3 immediates |
| `docs/RUNTIME.md`, `RECOMP_PROTOTYPE.md`, `RECOMP_INVENTORY.md` | 93, 67, 138 | Design, status, test results, inventory findings |
| `docs/recomp_inventory.json` | 16,373 | Machine-readable inventory (statistics below; not read entry by entry) |
| `tools/test/check_addresses.py` | 94 | Lint: raw retail addresses in the port's C that bypass `GA()` |

## How it works

**1. Inventory.** `inventory.py` reads the PS-X EXE header (`inventory.py:150-157`) and the decomp's IDA function
and name lists, treating names as hints only (`inventory.py:14-15`). It drops IDA's 8-byte "functions" that sit in
data after the last real function (`inventory.py:190-196`), finds `gp` from the entry code (`:199-207`), and walks
every function tracking constants built by `lui`/`addiu`/`ori` chains (`:251-276`). That gives: absolute addresses
used by loads and stores (hardware blocks, heap), call arguments at `jal` sites including the delay slot
(`:296-310`), BIOS wrappers (`jr t2` with t2 = A0/B0/C0, `:314-324`), jump tables found by "constant base + index,
then `lw`, then `jr`" (`:325-380`), run-time-built tables (`:396-401`), function pointers stored in data
(`:403-426`), code hidden in gaps between IDA functions and whether anything references it (`:428-442`), library
membership (names plus address clustering, `:444-466`), callback registrations (`:468-480`) and the
time/randomness callers (`:482-499`).

**2. Translation.** `recompile.py` loads the inventory and adds the one function IDA missed, `8015FCA0`
(`recompile.py:39`). Per function (`translate`, `:177-251`): branch targets and jump-table targets become labels;
a branch's condition is evaluated into `t` before its delay slot runs, then control moves (`:201-210`); a branch
target that is itself a delay slot gets a private entry `if (0) { L_x:; <slot> }` (`:195-199`); `jal` sets `ra`,
runs the slot, then calls `F_target(c)` directly (`:220-226`); `jr ra` is `return`; a `jr` with a jump table is a C
`switch` whose default logs `rc_bad_jump` (`:230-234`); any other `jr`/`jalr` goes through `rc_jump`/`rc_call`, a
binary search of the sorted function table that also routes A0/B0/C0 to the BIOS (`core.c:25-49`). Division follows
the R3000's results for divide-by-zero and overflow (`psx_cpu.h:147-171`); `break` (the compiler's 539 divide and
overflow checks) becomes a logged trap (`core.c:55-61`); a word that is not an R3000 instruction is emitted as a
trap (`recompile.py:124-128`). Load delay slots and add-overflow exceptions are not modelled (`recompile.py:18`,
`:109-112`). Shape of the output (illustrative, hand-written from those rules, not copied from a generated file):

```c
void F_80100000(CPU *c)
{
    uint32_t *R = c->r;
    RC_ENTER(0x80100000u);
    { int t = R[4] == 0; R[2] = 0 + 0x00000001u; if (t) goto L_80100020; }  /* beq a0,zero + delay slot */
    R[31] = 0x80100010u; R[4] = R[16] + 0; F_80123430(c);                    /* jal + delay slot */
    { uint32_t t = R[3]; ; rc_call(c, t); }                                   /* jalr through the table */
L_80100020:;
    ; return;                                                                /* jr ra + nop slot */
}
```

Overrides (`:357-363`, `:401-410`): an entry `"ADDR": "name"` replaces the body with a call to host `name(CPU*)`;
`"wrap:name"` keeps the original as `F_ADDR_orig` for the host to call before/after. Callers and the dispatch table do
not change, so a hook costs nothing elsewhere. Other options: `--rebase` adds a per-instruction delta to addresses
that point into moved arrays and patches three loop bounds (`:51-58`, `:129-140`, `:295-303`); `--alt-exe/--alt-funcs`
translates chosen functions a second time from the decomp's own build for the A/B check (`:365-380`, `:411-434`);
`--addrmap/--port-json` builds from an executable at a new layout (the decomp's "port variant"), flattens its address
map, embeds that executable's whole image and its extra sections (`:318-352`, `:440-455`), and emits build constants
(AI record count, radar record size, projectile and shield counts, rollback snapshot/hash spans, a 12-hex layout id
used to decide whether a saved state or replay fits this build) into `gen/exe_image.c` (`:456-585`). CMake runs it on
every build with `--overrides src/overrides.json --files 16` plus either `--rebase` (retail build) or `--addrmap`
(the hybrid play build) (`CMakeLists.txt:78-105`).

**3. CPU and memory.** `CPU` is 32 GPRs, `hi/lo`, 32+32 GTE registers, COP0, and pointers to RAM and scratchpad; the
PC is not tracked (`psx_cpu.h:8-16`). Guest RAM is 16 MB, not the PS1's 2 MB, and not mirrored: the extra space
holds the decomp variant's and the port's own data and the rollback node list (`psx_cpu.h:63-66`). KUSEG/KSEG0/KSEG1
views of RAM and the 1 KB scratchpad are direct; everything else goes to `rc_io_read/write` (`psx_cpu.h:68-123`).
Optional build flags give a ring of the last 256 functions entered (`RC_TRACE_ENTRY`) and a write watch on an address
range (`RC_MEM_WATCH`, `TM2PC_WATCH=addr,len`) (`psx_cpu.h:23-42`, `docs/RUNTIME.md:31-33`).

**4. Time and interrupts.** Recompiled code runs at host speed and counts no cycles (`runtime.h:9-14`). Time moves
only in `rt_vblank()` (`hle.c:194-240`): VBlank count +1, network poll, pads refreshed, then root counter 2 (the game
clock) is advanced by 1.080 ticks per VBlank with an accumulator, each whole tick raising its interrupt, then the
VBlank interrupt (`hle.c:202-210`, `runtime.h:20-21`). `hle_VSync` implements libetc's modes: -1 returns the VBlank
count, 1 returns 0, 0 waits one VBlank, n waits until n VBlanks after the last call (`hle.c:242-264`). Pending
interrupts are delivered only when nothing is critical and the game is in a "looking" state: hardware reads
(`hw.c:357`), mask writes, `ExitCriticalSection` (`bios.c:167-170`), DMA completion (`hw.c:22-32`). Delivery mirrors
the BIOS: fire root-counter events, acknowledge unless `ChangeClearRCnt` said not to, then enter libetc's
`trapIntr` on the stack and `gp` saved by `HookEntryInt`, mapping the jmp_buf's resume address `801454F0` to
`trapIntr` `80145564` (`core.c:12-14`, `:125-167`). `ReturnFromException` simply returns, because a C `longjmp`
through recompiled frames fails on Win64 with `0xC00000FF` (`core.c:112-122`). `guest_call()` runs a guest function as
an interrupt would: registers saved, stack lowered by 0x400 (`core.c:77-91`).

**5. BIOS.** Implemented: string and memory functions, `setjmp`, the BIOS `rand`/`srand`, `printf`/`puts` (format
string only, quiet unless tracing), `GPU_cw`, events (16 slots, handles `0xF1000000|i`, INTR-mode handlers called
directly), pad buffer setup, exception hooks, `ChangeClearRCnt`, the critical-section syscalls; anything else is
logged (`bios.c:67-174`).

**6. CD and pads.** libcd is replaced at the API level (`hle.c:317-513`): `CdSearchFile` resolves names on the disc
image, `CdRead` copies 2048- or 2340-byte sectors at once and passes data sectors through a Vanilla Plus fix hook,
`CdControl` handles Setloc, Play (CD audio), ReadN/ReadS, Stop, Pause, Mute/Demute, Setmode, GetlocP, GetTN, GetTD.
CD-audio position reports go to the CdReadyCallback every 8 VBlanks (`hle.c:444-468`). Pads are written into the
buffers the game registered with `InitPad`: status `0x00`, type `0x41` (digital, the only kind TM2 accepts), then
the active-low buttons; `0xFF` when unplugged (`hle.c:169-180`). A pad-decoder wrap lets one VBlank pass when a
screen busy-polls the pads without calling VSync (`hle.c:266-279`).

**7. Hardware registers.** Only what the SDK touches: interrupt status/mask, DMA channels 2 (GPU), 4 (SPU) and 6
(OT clear), DPCR/DICR, the three root counters (counter 2 reads its position inside the current period from the
clock accumulator), GPU ports, and the SPU through PSY-Z with 24 extra voices mapped at `0x1F802C00` (`hw.c:12-72`,
`:280-336`, `:338-401`). CD-ROM and MDEC ports are not modelled (`hw.c:1-4`). In battles, duplicate key-ons of the
same sample at the same volume are muted, a sound-stacking fix (`hw.c:197-278`).

**8. Address layer.** In a build at another layout, `ga(retail)` binary-searches the generated address map (with a
1,024-entry cache, because the search was 5% of a 4-player match) and `gr()` maps back (`addrmap.c:13-58`).
`check_addresses.py` fails the build check when the port's C uses a raw address in `800CDC54..801FAD48` without
`GA()` and without a `retail-address` marker comment (`check_addresses.py:1-12`, `:17`, `:68-90`). `rebase.py`
places 29 arrays at `0x80DE0000..` (below the port's own area at `0x80DF0000`), using the decomp's relocation list of
every `%lo`/`$gp` address use (`rebase.py:1-33`, `:65-81`); the runtime copies each array's retail contents at boot
(`main.c:875-877`, outside this slice).

**9. Verification.** (a) Fixtures: an emulator harness (not in the repository) records the full state on entry to
a function and on its return; `test_fixtures.py` runs the recompiled function from the entry state and compares all
2 MB of RAM, the scratchpad, `v0` and the callee-saved registers strictly, other registers loosely
(`test_fixtures.py:10-14`, `:35`, `:76-110`; format `fixture_io.py:1-8`). (b) The A/B check (`abcheck.c:1-16`): with
`TM2PC_AB` set, each call of a chosen function snapshots RAM, scratchpad and CPU, runs the decomp-source version
with hardware writes held back, restores, runs the retail version for real, and compares RAM, scratchpad, the
registers a caller reads and the ordered hardware writes; `TM2PC_AB_BREAK=N` deliberately corrupts every Nth result
so the check proves it can fail (`abcheck.c:85-87`). (c) Whole-game: per-frame FNV-1a hash of the car records and
car-pair tables (optionally all RAM minus known run-to-run noise) at each frame boundary (`main.c:289-343`,
outside this slice; `docs/HYBRID.md:41-48`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Function inventory | Boundaries, gaps, jump tables, indirect calls, callbacks, BIOS/HW/GTE use, time and random sources, as JSON | `tools/recomp/inventory.py:142-570` | shipped |
| Static recompiler | One C function per PS1 function, delay-slot-exact, switch for jump tables, direct calls | `tools/recomp/recompile.py:177-251` | shipped |
| Override/wrap hooks | Replace or wrap any function by address; original kept as `_orig` | `recompile.py:357-410`, `src/overrides.json` | shipped (155) |
| Indirect dispatch | Sorted table of 1,776 starts, binary search, BIOS routing, unknown target logged | `src/runtime/core.c:25-53` | shipped |
| BIOS HLE | C library, rand/srand, events, exception hooks, syscalls | `src/runtime/bios.c:67-174` | shipped |
| Safe-point interrupts | Root counters, VBlank, DMA delivered at VSync, polling, critical-section exit | `src/runtime/core.c:125-180` | shipped |
| VBlank time model | 59.826 Hz VBlanks, game clock 1.080 ticks per VBlank | `src/runtime/hle.c:194-264`, `runtime.h:20-21` | shipped |
| libcd on disc image | File search, sector reads, CD-DA control and position reports | `src/runtime/hle.c:317-513` | shipped |
| Pad HLE, pad scripts | Digital pad buffers; `TM2PC_PAD1..4_SCRIPT` button timelines; stuck-car auto-reverse for scripted trailer takes | `src/runtime/hle.c:26-181` | shipped (scripts: test tool) |
| HW registers, SPU | IRQ, DMA 2/4/6, timers, GPU ports, 48-voice SPU, sound thinning, `--wav` capture | `src/runtime/hw.c` | shipped |
| Array rebasing | 29 arrays enlarged for 4 players without touching the game's data | `tools/recomp/rebase.py`, `src/rebase.json` | shipped (retail build only) |
| Address map | Retail-address naming across builds at different layouts | `src/runtime/addrmap.c`, `recompile.py:318-352` | shipped |
| Address lint | Flags raw addresses that would break the hybrid build | `tools/test/check_addresses.py` | shipped (manual) |
| A/B check | Per-call differential test with sandboxed I/O and a negative control | `src/runtime/abcheck.c` | experimental (env-gated) |
| Fixture testing | Entry/exit state replay of single functions | `tools/recomp/test_fixtures.py`, `fixture_io.py` | partial (capture tools absent) |
| Debug traces | Last-256-functions ring, write watch with writer function | `src/runtime/psx_cpu.h:23-42` | shipped (debug builds) |
| Layout id | Hash of the memory layout; replays/keyframes only load into the same layout | `recompile.py:566-576` | shipped |
| Cached getenv | Environment read once into a hash table | `src/runtime/env_cache.c:14-72` | shipped |

## Game knowledge harvested

**Executable map.** Load `800CDC54`, 735,232 bytes to `80181454`; entry `8013878C`; `gp` = `801809D4`; code
`800CDC54..80162460` with a data island `800CE910..800D1318` (holding a handler table at `800D1220`); initialized
data `80162460..80181454`; BSS cleared by `start` to `801FAD48`; stack `801FFFF0` (`docs/RECOMP_INVENTORY.md:22-27`).
One executable, no overlays; `FlushCache` has one caller, `_patch_gte` (`RECOMP_INVENTORY.md:33`).

**Inventory statistics** (`docs/recomp_inventory.json`, my count with a JSON reader): 1,775 functions (+1 missed),
586,256 code bytes; 19 false IDA functions in data; 122 gaps (22,012 bytes), 79 containing code, 77 of them dead,
the 2 referenced ones being `8015FCA0` and the `_patch_gte` payload `8013FF1C..80140410`; 7,587 `jal` sites, none to
unknown addresses, no cross-function branches, no branch in a delay slot; 50 jump tables, 631 entries, all found by
constant tracking; 2 run-time tables (model renderers `8014EA60`, `801526CC`, each dispatching on a 1-byte primitive
type to 10 targets); 163 `jalr` sites; 111 address-taken functions (77 game); pointer tables `8017C2D8` (15, libgpu
driver) and `8017E04C` (3, libetc); 33 BIOS wrappers; 74 functions reach hardware (73 SDK plus `8015D7F8`, SPU,
presumed SDK) through 102 address variables; GTE in 28 functions (12 game): MVMVA 21, RTPT 5, RTPS 4, SQR 4,
NCLIP 2, NCCS 2, GPF 1, OP 1; COP0 only in `InitGeom`; breaks: 292 divide-by-zero, 247 overflow, 1 after `main`.
Libraries by function (bytes): game 1,351 (488,744), libsnd 103 (26,656), libgpu 74 (13,344), libcd 62 (17,492),
libspu 61 (21,104), libgte 36 (7,652), libetc 24 (3,188), libapi 22 (508), libpress 19 (3,496), libc 17 (3,192),
libgs 3, sdk 2, startup 1; 81 assignments inferred. Only 462 of the 1,775 IDA names are real names (1,291 `sub_`,
22 `nullsub_`). The decomp itself counts 1,948 functions (`docs/HYBRID.md:54`).

**Callbacks.** 26 registrations found statically: VSync `cbvsync` `8015ECD8`; libsnd `_SsTrapIntrVSync` `8015706C`
and `_SsSeqCalledTbyT_1per2` `801570AC`; libetc `trapIntrVSync` `80145A6C`, `trapIntrDMA` `80145B90`; libgpu queue
`_exeque` `8014340C`; libcd `callback` `8013CD30`, streaming `data_ready_callback` `8013DAA8`; game clock
`SysClkIntHandler` `801553A8` via `OpenEvent` in `InitTimer` `8015510C` (`recomp_inventory.json` "callbacks";
`RECOMP_INVENTORY.md:81-91`).

**Time and randomness.** The game clock is root counter 2 (target `0xFFFF` at sysclk/8, about 64.6 interrupts per
second, 1.080 per VBlank); `GetCurTics` `801551E8` counts it (`RECOMP_INVENTORY.md:93-98`). Gameplay runs at
3 VBlanks per frame (20 fps): the limiter at `800D1628` waits with `VSync(0)` until 3 fields have passed, cap 20
fps at `gp+20`, base 60 at `0x801A5184`; about 212,270 counter units per frame measured on DuckStation
(`docs/RUNTIME.md:78`; this supersedes the 2/3-VBlank mix in `RECOMP_INVENTORY.md:100-102`). The timestep is
3 ticks per gameplay frame; the per-frame tick count is the u16 at `8017EBF8` (`main.c:285-287`). BIOS `rand`: seed
word at `0x80009010`, `seed = seed * 0x41C64E6D + 0x3039`, returns `(seed >> 16) & 0x7FFF` (`bios.c:8`, `:103-116`).
`rand` has 298 call sites in 85 functions, all game code; top callers `80125A18` (26), `8014BAD4` (17), `80116FF8`
(12), `800E75F4` (11), `800D5F94` (10); `srand(GetCurTics())` at boot `801197D4`, level setup `80119C78`, round
reset `8011A03C`; `GetCurTics` 26 sites incl. car update `800DC88C` (4), camera `80102BE8` (2), world update
`8011A700` (2), `rtMainLoop` (4); `SetFrameStart` `80155214` has 2 callers, `rtMainLoop` `800D1668` and `80122C44`
(`RECOMP_INVENTORY.md:107-113`, JSON "determinism").

**Records and constants.** Human cars `humanCars` at `80187B10`, 2 x `0x814` bytes; position x,y,z at `+0x6FC`;
`+0x9C` non-zero means wrecked (`rebase_arrays.tsv:9`, `hle.c:31`, `:56-64`). Computer cars `aiCars[9]` at
`80188B5C`, stride `0x854` (`src/vplus/cars.h:24`, `:38`, cross-slice; `recompile.py:535-538`). `sessionSettings`
`8016475C`: `+0` mode (1 = tournament), `+4` human players, `+8+i` car-select index, `+0x18` level, `+36` difficulty
(0 Easy, 1 Medium, 2 Hard) (`src/profile/profile_hooks.c:9-10`, `src/vplus/secret_routes.c:72`, cross-slice).
`humanCarTotal` `80181014`, `aiCarsRemaining` `80181020` (`main.c:303`, `src/vplus/fixes.c:1923`). Retail
capacities: radar record `0x370` = `0x70` + 12 blips x `0x40`, `hudRadars` at `801837C8`; 16 projectile records of
980 bytes; 4 shield records; car-pair tables 15 x 15; `viewModeTable` 9 rows x `0x60` at `8017EC44`
(`recompile.py:460-463`, `:539-547`, `rebase_arrays.tsv:26`, `:29`). CdReadyCallback pointer `0x80176B9C`; music is
`CdlPlay` at absolute disc positions into audio tracks 2-11 (`hle.c:444-449`, `RUNTIME.md:84`). Pad bits (active-low):
select `0x1`, start `0x8`, up `0x10`, right `0x20`, down `0x40`, left `0x80`, L2 `0x100`, R2 `0x200`, L1 `0x400`,
R1 `0x800`, triangle `0x1000`, circle `0x2000`, cross `0x4000`, square `0x8000` (`hle.c:125-128`). Car explosion
sample `0x1264` (SPU address / 8), started on several voices a few frames apart; the game keys a voice on and sets its
volume a frame later (`hw.c:197-206`). The game prints a message starting "Relocatable" when VRAM has no room for a
car texture (`bios.c:23`). From the AI and rules hooks (cross-slice): `aiUpdateMood` has a "flee" state 3
(`fixes.c:5437-5438`); lava costs 3 HP every 61 ticks in `carGroundEffects` (`fixes.c:5640`); `roundIsWon` is set
when no computer car is left and stops all damage (`fixes.c:8142-8145`); a dead car's wreck burns while within 4320
units of its target, else explodes at once (`fixes.c:8420`).

**The overrides symbol map (all 155 entries).** Format: PS1 address, OpenTM2 host function (`*` = replaced, others
wrapped), then the decomp or IDA name or argument list quoted in OpenTM2's comments or the inventory, and the
function size in bytes from the inventory. Host definitions: `hle_*` in `src/runtime/hle.c` (movie in `movie.c`),
`vp_*` in `src/vplus/` (`fixes.c`, `four.c`, `secret_routes.c`, `precise.c`, `hud_layout.c`, `mirrors.c`), `feat_*`
in `src/profile/feat_hooks.c`, `interp_*` in `src/vplus/interp.c`, `ui_*` in `src/ui/options.c`, `ma_*` in
`src/mods/mod_arena.c`, `bind_*` in `src/controls/bindings.c`, `profile_*` in `src/profile/profile_hooks.c` (all 144
names resolved to a definition). Prefix counts: vp 85, ui 24, hle 13, interp 13, feat 12, ma 6, profile 1, bind 1.

- **Runtime/HLE** (13): `8014510C` hle_VSync* = VSync (328); `80155214` hle_SetFrameStart = SetFrameStart (248);
  `8014A31C` hle_PadDecode (176); `8014DB74` hle_CdInit* = CdInit (144); `8013CF8C` hle_CdSearchFile* (744);
  `8013A72C`/`8013A874`/`8013A9B0` hle_CdControl* = CdControl/CdControlF/CdControlB (328/316/340); `8013ABB0`
  hle_CdRead* (128); `8013AB90` hle_CdReadSync* (32); `8013A6A4` hle_CdSync* (32; IDA calls it `PadChkVsync_1`);
  `8015EE44` hle_CdGetToc* (36); `801384C4` hle_moviecdPlayMovie* (704).
- **Computer-car AI and targeting** (17): `800E8F38` AiMovementUpdate (1484); `800EBB74` AiShouldChaseDirect (768);
  `800F02D0` AiNearSectionEdge (112); `800E8A84` AiUpdateMood = aiUpdateMood (888); `80103CA0` AiFireDecide =
  aiWeaponFireDecide(ai) (792); `800F7D54` AiFollowRouteTarget (1564); `800E7EDC` AiCarDrive (1832); `8011B7D8`
  AiCarShouldUpdate(i) (196); `8011BBD4` AiCarDamageUpdate = aiCarDamageUpdate(i) (572); `8011C248`
  AiCountRemaining = aiCarsRemaining (420); `8011E16C` AiCountAlive, the HUD's "Enemies: N" (88); `8011D128`
  GetWatchedCar = aiGetWatchedCar() (52); `8011C8E4` HumanCarNearest = humanCarNearest(pos,exclude) (168);
  `800F636C` StartNodePick = startNodePickRandom(count) (428); `80109F94`/`8010A2AC` FindTargetAhead/Behind
  (792/768); `800EC8A0` interp_CarNearestToHuman (152).
- **Weapons, damage, pickups, fire, FX** (24): `801052BC` feat_Launch(car,weapon,..) missiles/napalm/freeze (1984);
  `80105A7C` feat_Special(car,human), the largest function in the exe (6456); `800DC65C`
  feat_WeaponHit(hit,kind,sub,amount,dir,shooter) (560); `8010B5C4` feat_Splash(pos,owner,big) remote bombs/Shadow
  (2084); `800D6710` feat_EiffelStart (240); `80107B00` feat_Lightning(caster,human) (2520); `800E5628`
  feat_Damage(victim,amount,dir,type,attacker) (2300); `8011BE10` feat_Destroyed = carDestroyed(rec,human) (1068);
  `800D6FD8` feat_HitTest(pos,owner,radius,type) (2540); `8010AFC8` feat_Pickup(car,human,id,map slot) (1484);
  `80124384` feat_Target(kind,instance,state) pedestrians (768); `8010C160` feat_GroundFires (2804); `8010AE04`
  PickupReset (84); `8010AED0` PickupRespawnTick (248); `801046FC` EnergyAttack = weaponFireEnergyAttack(car,human)
  (2164); `8010388C` WeaponTick = weaponTick(car,human) (892); `800FDCAC` WeaponBlockInit =
  weaponBlockInit(rec,weapons,human) (792); `80109D58` WeaponDropsUpdate (300); `8010A7A0` WeaponFlameUpdate (1636);
  `801084D8` interp_WeaponArcsDraw = draw_tasers (2072); `800E75F4` CarWreckUpdate (2272); `800ED128` GroundEffects
  = carGroundEffects(car,human) (2040); `8014C19C` FxDebrisDraw (4556); `800DC590` interp_FxSheetDisplay =
  DisplayFXSheet (204).
- **Human car, input, camera, views** (17): `800DC88C` HumanCarTick (2680); `800DE5F8` HumanCarReadInput (1712);
  `800DD304` ThrottleSteer = carThrottleSteer(car,human) (4580); `800DECA8` MoveCodes (1860); `80150CFC`
  PadCheckAction(action,port) (216); `801206F4` bind_LayoutApply(layout,port) (80); `8011A268`
  humanCarsSetCount(n) (12); `801378A4` SettingsSetHumanCar (16); `80102CC4` ChaseCamera (2168); `80102BE8`
  viewCarCameraUpdate(car,i) (220); `8011C530` carViewHotkeys(car) (948); `801563BC` viewSetFollowObjPos(pos,view)
  (88); `80156344` viewSetFollowObj(sky,split) (92); `801562B8` viewGetMode(i) (28); `800D1C24` ViewSetSplitMode
  (12); `8015659C` ViewSetBgColor (120); `80155E80` ui_ViewProc = viewProc (1080).
- **HUD, radar, text** (17): `800F8370` HudDraw (3348); `800F9084`/`800F9D48` HudDrawSplitVertical/Horizontal
  (3268 each); `800FD0D0` HudTargetPanel (1152); `800FC928` RadarPlotCar = hudRadarPlotCar(type,pos,angle,view)
  (1636); `800FBE68` interp_HudDisplayRadar = hudDisplayRadar(ot,view) (1884); `800FBDFC` interp_HudRadarSwap (108);
  `800FC5C4` HudRadarInit (868); `800FD00C` hudRadarArrowsLoad(id,src) (196); `800FB0B0` HudInitPanels (1240);
  `800FAA0C` HudInitIcons = UAdashInitDashboardIcons (1700); `800FBBC4` hudMessagePost(msg,priority) (128);
  `800FBC44` interp_HudMessageUpdate (192); `800FB588` interp_HudBlinkMarker (252); `80113A14`
  fontSpritePrintCenteredXY(font,x,y,mode,sprites,text,ot) (492); `801372C4` ui_TextDraw (196); `80141A30`
  DrawOTag(ot) (116).
- **Rendering, models, animation** (9): `800CDC54` ModelEmit, the first function, GTE-heavy (3260); `80152284`
  renderScene(rec,view) (992); `800D1A84` rtDoubleBufferInit (240); `80151700`/`801518E8` interp_AnimUpdateAll/One
  (304/244); `80151BC4` AnimStepRandom (244); `80151CB8` animStepWeightedRandom (316); `80151DF4` AnimPickPeriod
  (288); `80122984` interp_SceneFrame = screenCarEnding(scene,frame) (432).
- **Arena/level loading and world rules** (23): `801334C0` LevelStart (40); `800D1C70` WorldLoadStartObjects (244);
  `8012A998`/`8012AA5C` LevelDmdFileName/LevelTmsFileName, the level's `.DMD` and `.TMS` file names (196 each);
  `80119F4C`/`80119F94`/`80119FDC` ArenaLoadSwamp/Cyburbia/RoofTops (72 each); `80119EFC` ma_ArenaLoadHolland (80);
  `80129AF8` ma_GameGetLevel (40); `80128DB4` roundStartMusic(level) (392); `8011EC0C` worldFallLimitZ(car,human)
  (184); `8011ECC4` worldFallDeathZ (48); `80115310` worldWarpsSetup(level), teleporters (860); `800D5AF0` LaEvents
  (1124); `8012305C` FourWayRun (656); `800D181C` rtScheduleEvent(value,delay) (60); `8011E214` roundIsWon (12);
  `80123E1C` ObjectPlace(object,x,y,z) (20); `80123AC8` MoveTo(action,target,x,y,z,frames) (84); `8014DA30`
  fileioLoadFileIntoRam(dest,name) (108); `80120EF4` assetInstallImage(buf,group) (248); `80121A2C`
  bitmapParseContainer(buf,group) (260); `801215EC` BitmapDisableTracking (12).
- **Sound** (6): `800D3334` soundPlay(code,port,pan,vol) (100); `800D3464` soundStop(code) (44); `800D3244`
  soundStartPlayerLoop(type,vol,pan,level,side) (72); `800D328C` soundStopPlayerLoop(type,side) (48); `80160428`
  SoundCommit (396); `80137D38` menuPlaySoundRun (176).
- **Front end, session, results** (29): `800D1318` ui_MainLoop = rtMainLoop, one round (1284); `8012DF84` TitleScreen
  (2436); `8012E908` 1 Player menu (3312); `8012F5F8` 2 Player menu (1848); `80133C08` OptionsScreen (5248);
  `801307EC` CarSelect (5888); `8012FD30` arena select (2748); `80131EEC` opponent select (5588); `80129528`
  PauseMenu (1488); `8012BE5C` SessionRunner (2688); `8012B0EC` ChallengeResult (488); `8012B2D4` DeathmatchResult
  (808); `8012B5FC` MessageLines (560); `8012B898` moviePlayEnding(settings,name,frames,wide,skip) (612); `8012A910`
  CardScreen (48; IDA's `SsInitHot` is wrong); `80122124` SceneDraw (460); `8012201C` SceneBackground (92);
  `80121C8C` screenDisplayImage (172); `80123430` InputWatch (728); `801291CC` ScreenWait (216); `801290CC`
  padWaitConfirmOrTimeout(min,max) (256); `80136BB0` screenScrollText (488); `8012CC10` CarAccept (248); `80122078`
  ChoiceSet (56); `8012BAFC` SessionLoad (664); `8012BD94` sessionBindCars(settings) (200); `801334E8`
  screenWorldGlobe (1824); `8012AFE8` TournamentOpponentCount (92); `80136D98` profile_WinnerMovies (372).

**`src/rebase.json`.** Generated by `rebase.py`; 29 arrays, each doubled (or 9 to 16 rows) and moved to
`0x80DE0000..0x80DE5F50`. Largest: `humanCars` `80187B10` `0x1028` to `80DE0000` `0x2050`; `hudPlayerRecords`
`801828F0` `0xED8` (2 x `0x76C`) to `80DE21D0`; `hudRadars` `801837C8` `0x6E0` to `80DE3F80`; `hudTargetNameSprites`
`80182420` `0x4B0` to `80DE4D70`; `viewModeTable` `8017EC44` `0x360` to `80DE56D0` (16 x `0x60`); the rest are
2-entry word arrays (car objects/slots/types, pad configs, smoothed speeds, view objects/envs/modes, blink counters,
radar arrow prims and sprites) and `viewEyePositions` `801A51A8`, `viewMatrices` `801A51C0`
(`src/runtime/rebase_table.h:16-76`). 569 instruction deltas: `humanCars` 195, `hudPlayerRecords` 172, `hudRadars`
43, `viewCameraObjects` 28, `viewModeTable` 27, others fewer; they fall in 78 functions (top: `uadashInitRearViewMirror`
`800FB8AC` 53, `hudDisplayRadar` 38, `800F8370` 28) plus 29 in dead gap code. Three immediates set the player limit
from 2 to 4: `uaInit` `8011975C`, `carTablesClear` `801198AC` (`3 x 0x814`), `viewCreate` `801558A4`
(`rebase.py:28-33`). These addresses list every array whose size depends on the number of human players.

## Quality, maturity and risks

- **Mature core.** All 1,776 functions translate with no gaps and compile in about 8 s (`RECOMP_PROTOTYPE.md:19-21`).
  Fixtures: 655 captured, 633 pass, 0 fail, 18 time out waiting for hardware, 4 interrupted; GTE set 310 of 310 clean
  fixtures pass over 113 functions (`RECOMP_PROTOTYPE.md:32-51`). The decomp's own build matched retail frame for
  frame for 1,040 frames, and the A/B check on `worldGroundHeightAt` `800EF340` found no difference in 1,000 calls
  and caught both injected faults (`docs/HYBRID.md:54-61`).
- **Not runnable from this archive.** Inputs (`ida_funcs.tsv`, `ida_names.tsv`, `retail_relocs.tsv`, the retail
  EXE) come from the empty TM2-Decomp submodule; `capture_fixtures.py`, `trace_runtime.py` and the emulator harness
  are not in the repository (`RECOMP_PROTOTYPE.md:15-16`, `:66-67`). There is no CI (only issue templates in `.github`).
- **Possible bit-rot (unverified, not built):** `test_fixtures.py` links `runtime_stub.c` with `gte.c`, but `gte.c`
  now calls `rt_vblanks_now()` (`src/runtime/gte.c:592`), which the stub does not define.
- **Doc drift:** 2/3-VBlank frames in `RECOMP_INVENTORY.md:100-102` vs always 3 in `RUNTIME.md:78`; "8 MB" RAM in
  `HYBRID.md:43` and `main.c:318` vs 16 MB in `psx_cpu.h:66`; `recompile.py:7-8` places `psx_cpu.h` under
  `tools/recomp/runtime` (it is in `src/runtime`); `jalr` split 82/81 game/SDK in `RECOMP_INVENTORY.md:40` vs 76/87
  by the JSON's library tags.
- **Deliberate simplifications:** no cycle timing, no load delay slots, no overflow exceptions, no 2 MB RAM
  mirroring, CD-ROM and MDEC ports not modelled. Fine for TM2 (proven by tests); risky only for hand-written assembly.
- **IDA names are unreliable** (wrong examples above); the readable names in the symbol map are OpenTM2's own or
  quoted from the decomp in comments. Several hooks' semantics live only in comments of very large files outside this
  slice (`fixes.c`, `options.c`).
- **Rebasing applies to the retail build only**; the play build uses the decomp variant's own layout, whose
  `viewModeTable` keeps 9 rows (`rebase_table.h:12-14`, `HYBRID.md:69-77`). The play build embeds its own PS-X EXE
  image (`recompile.py:440-448`).

## Relevance to the TM2 PC mod

OpenTM2 runs only the PS1 executable; the PC version is used elsewhere for sharper art (`README.md:41-44`). Nothing in
this slice reads or patches the 1997 x86 exe, so the value is knowledge and techniques, not code.

- **N13 / F2 (difficulty, AI 1-10)**: knowledge. The PS1 difficulty is one byte, `sessionSettings+36` (0-2). The AI
  entry points above (`aiUpdateMood`, `aiWeaponFireDecide`, `aiCarDrive`, `aiFollowRouteTarget`,
  `startNodePickRandom`, `humanCarNearest`) are named anchors for finding the PC counterparts and their per-difficulty
  tables. Technique: list every reader of the difficulty byte (the inventory's constant tracking is the static
  version; a hardware read breakpoint is the dynamic one).
- **N4 (AI freeze)**: knowledge. `aiCarShouldUpdate(i)` `8011B7D8` is a per-car "update this car?" predicate (OpenTM2
  returns false for AI records with `+0x501 == 4` in AI-vs-AI mode, `fixes.c:4804-4809`), and `aiWeaponFireDecide` is
  the firing decision: the cleanest freeze and no-fire points if the PC exe has the same structure.
- **N14 (bot driver, metrics)**: technique-port, high confidence. Reuse the pad-script idea (button timeline keyed to
  VBlanks) and the stuck-car rule: less than 120 units moved in 45 VBlanks while driving, then reverse with the gun on
  for 90 VBlanks and drive forward turning for 40, switching sides after 4 tries at one spot (`hle.c:26-90`). Hook the
  frame boundary (`SetFrameStart`) rather than wall-clock time. Human `+0x6FC` position and `+0x9C` wreck flag,
  `aiCarsRemaining` and the tick counter are the metric reads to look for in the PC exe.
- **N12 / F1 / F3 / F4 (online)**: technique-port. Inventory every time and random source (as `RECOMP_INVENTORY.md:105-119`
  does) before debugging desyncs; fingerprint the exe plus patch set (as the layout id does) so the two-PC test
  refuses mismatched builds; exchange per-frame state hashes to locate the first divergent frame.
- **Regression testing for every feature** (TEXT, COLORS, GLOW FX, frame-rate code): technique-port. A per-frame FNV-1a
  hash of the car records read by the PowerShell test proves a visual patch did not change the simulation; known
  noisy regions are excluded, as `main.c:318-330` does.
- **N5 (radar)**: knowledge. `hudRadarPlotCar`, `hudDisplayRadar`, `hudRadarInit`, the `0x370` radar record with 12
  blips.
- **N7-N10 (fire)**: knowledge. `WeaponFlameUpdate` `8010A7A0`, ground fires `8010C160`, the burning-wreck rule
  (4320 units), `FxDebrisDraw` `8014C19C`, the screen flash `DisplayFXSheet`, napalm and missiles in `801052BC`.
- **N15 / N17 / N18 (levels)**: knowledge. Arena loaders `80119EFC..80119FDC`, `.DMD`/`.TMS` level file names,
  `worldWarpsSetup`, fall-limit and fall-death Z, start nodes.
- **N1 / D2 / D5 / D6 (text)**: knowledge. `fontSpritePrintCenteredXY`, `hudMessagePost`, the target-name sprites.
- **D9 / F6 / D10 (imported cars)**: knowledge, low confidence. The PS1 has a car-texture VRAM budget ("Relocatable"
  warning); the PC exe may have an equivalent limit.
- **Tooling for all IDs**: an inventory of the PC exe, a central symbol table, and an address lint like
  `check_addresses.py`.
- **Adopt OpenTM2?** It already has rollback online play, 4-player split-screen and 16 cars, but needs the PS1 disc
  and replaces the PC exe entirely. That is a project decision, not a technical one (see open questions).

## Open questions

1. Was the 1997 PC exe compiled from the same C as SCUS-94306? If so, record layouts (`0x814` human, `0x854` AI, the
   `sessionSettings` offsets) and function order may carry over; a memory scan of the running PC game can test this.
2. Does the PC exe keep the PS1 timestep (root counter 2, about 64.6 ticks per second, 3 ticks per frame), and which
   `rand` does it use (the PS1 BIOS LCG `0x41C64E6D`/`0x3039` or a C runtime one)?
3. Is the TM2-Decomp repository public, so its full symbol list (1,948 functions) can be used as a naming source?
4. Would the project consider contributing to or using OpenTM2 for features the PC mod lacks (rollback, 4 players,
   16 cars), or keep strictly to the PC exe?
5. Do the PC `.DPC` models keep the PS1's 1-byte primitive-type dispatch (10 types in `8014EA60`/`801526CC`)?

## Task checklist for a future session

- [ ] Build a PC-exe inventory (Ghidra headless or similar, static only): functions, call graph, jump tables, imports
      (DirectDraw/Direct3D/DirectPlay/DirectSound/WinMM), callers of `rand`/time APIs; write JSON shaped like
      `recomp_inventory.json` (`functions_table`, `jump_tables`, `callbacks`, `determinism`).
- [ ] Test the shared-source hypothesis in the scripted PowerShell test: scan process memory for arrays with stride
      `0x854` and `0x814` and an x,y,z triple at `+0x6FC` that moves with the player car; record the result.
- [ ] Create `symbols/pc-exe.tsv` (PC address, PS1 address, PS1 name, evidence, confidence); start with the AI set
      (`800E8A84`, `80103CA0`, `800E7EDC`, `8011B7D8`, `800F7D54`, `8011C8E4`, `800F636C`), using strings, call-graph
      shape and constants (`0x854`, `0x814`, 4320, 120, 61, 420).
- [ ] Find the PC difficulty byte (`sessionSettings+36` analog) and every reader; list the tables those readers index
      (N13 input).
- [ ] Prototype N4 via the PC analog of `aiCarShouldUpdate` (return false) and of `aiWeaponFireDecide` (no fire).
- [ ] Add a per-frame state-hash logger to the PowerShell harness; check two runs with the same input give the same
      hashes, then that a visual-only patch leaves them unchanged.
- [ ] Port the pad-script format and the stuck-car rule into the N14 bot driver; key timing to the game's frame
      counter, not wall-clock time.
- [ ] Add a raw-address lint for the mod's patch sources against a central symbol table (one per exe version).
- [ ] Add an exe-plus-patch fingerprint to release kits and to the N12 two-PC test.
- [ ] Later: an x86 A/B harness (snapshot, run original, restore, run patched, compare) with a deliberate-fault
      negative control, for functions the mod rewrites.
