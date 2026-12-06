# MIPS-to-C static recompiler and PS1 runtime core (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 turns the PlayStation executable SCUS-94306 into C, and the "machine" (CPU state, memory, BIOS,
> interrupts, time, CD, pads, hardware registers) that the generated code runs on; plus the symbol map in
> `src/overrides.json`. Files: `tools/recomp/` (`mips.py`, `recompile.py`, `inventory.py`, `rebase.py`,
> `rebase_arrays.tsv`, `fixture_io.py`, `test_fixtures.py`, `runtime/fixture_runner.c`, `runtime/runtime_stub.c`),
> `src/runtime/` (`core.c`, `psx_cpu.h`, `runtime.h`, `addrmap.c`, `rebase_table.h`, `abcheck.c`, `bios.c`, `hle.c`,
> `hw.c`, `stub_main.c`, `env_cache.c/.h`), `src/overrides.json`, `src/rebase.json`, `docs/RUNTIME.md`,
> `docs/RECOMP_PROTOTYPE.md`, `docs/RECOMP_INVENTORY.md`, `docs/recomp_inventory.json`, `tools/test/check_addresses.py`.

## Summary

OpenTM2's base layer is a small static recompiler: a 105-line MIPS I decoder and a 606-line Python
translator turn all 1,776 functions of the PS1 executable into C functions `void F_xxxxxxxx(CPU *c)` working on a
register array and guest RAM. A 619-line analyzer first writes a function inventory (`docs/recomp_inventory.json`):
boundaries, 50 jump tables, 163 indirect calls, callbacks, BIOS and GTE use, and every time and randomness source. A
thin runtime stands in for the console: BIOS calls, interrupts delivered only at safe points, emulated time that
advances one VBlank at a time inside `VSync`, the CD library on a disc image, and register-level DMA, timers and SPU.
155 functions are replaced or wrapped through `src/overrides.json`, an address-exact symbol map of the PS1 game (AI,
weapons, damage, pickups, HUD, radar, menus, sound). The work is mature: fixtures captured from the real game pass 633
of 633 completed cases (310 of 310 for GTE), and the decomp's build matched retail's state hashes frame by frame. For
the TM2 PC mod the code does not transfer (OpenTM2 never reads or patches the 1997 PC exe), but the techniques
(inventory, symbol map, per-frame state hash, A/B check with a negative control, input tapes) and the PS1 game
knowledge (addresses, record sizes, timing, AI entry points, the difficulty byte) are directly useful.

## Files

| File | Lines | Role |
|---|---:|---|
| `tools/recomp/mips.py` | 105 | MIPS R3000A decoder: fields, kinds, GTE names, delay-slot test |
| `tools/recomp/recompile.py` | 606 | Translator; writes `gen/funcs_00..15.c`, `funcs.h`, `funcs_alt.c`, `dispatch.c`, `addrmap.c`, `exe_image.c` |
| `tools/recomp/inventory.py` | 619 | Static analyzer; writes `docs/recomp_inventory.json` |
| `tools/recomp/rebase.py`, `rebase_arrays.tsv` | 116, 37 | Moves 29 arrays to larger storage; writes `src/rebase.json`, `rebase_table.h` |
| `tools/recomp/fixture_io.py` | 50 | `.fix` format: CPU, GTE, scratchpad, zlib RAM on entry and exit |
| `tools/recomp/test_fixtures.py` | 147 | Builds the fixture runner, replays fixtures |
| `tools/recomp/runtime/fixture_runner.c`, `runtime_stub.c` | 58, 102 | Minimal test runtime |
| `src/runtime/psx_cpu.h` | 171 | CPU struct, memory access, unaligned access, R3000 division |
| `src/runtime/runtime.h` | 183 | The `Machine` (interrupts, events, time, pads), prototypes |
| `src/runtime/core.c` | 200 | Dispatch, guest calls, interrupt delivery, COP0 |
| `src/runtime/bios.c` | 174 | BIOS A0/B0/C0 functions, events, syscalls |
| `src/runtime/hle.c` | 513 | VSync/time, frame-boundary hook, pads and pad scripts, libcd |
| `src/runtime/hw.c` | 447 | IRQ, DMA, root counters, SPU and sound thinning, WAV capture |
| `src/runtime/addrmap.c` | 59 | `ga()`/`gr()` address translation between build layouts |
| `src/runtime/rebase_table.h` | 77 | Generated `RB_<array>` addresses, boot copy table |
| `src/runtime/abcheck.c` | 131 | A/B check: retail vs decomp-source function on one state |
| `src/runtime/env_cache.c/.h` | 72, 11 | Cached `getenv` |
| `src/runtime/stub_main.c` | 32 | Legacy `tm2pc.exe` launcher |
| `src/overrides.json` | 158 | 155 functions replaced (11) or wrapped (144) |
| `src/rebase.json` | 784 | Generated: 29 arrays, 569 address deltas, 3 immediates |
| `docs/RUNTIME.md`, `RECOMP_PROTOTYPE.md`, `RECOMP_INVENTORY.md` | 93, 67, 138 | Design, status, tests, inventory findings |
| `docs/recomp_inventory.json` | 16,373 | Inventory data (statistics below; not read entry by entry) |
| `tools/test/check_addresses.py` | 94 | Lint for raw retail addresses that bypass `GA()` |

## How it works

**1. Inventory.** `inventory.py` reads the PS-X EXE header and the decomp's IDA lists, names as hints only
(`inventory.py:14-15`, `:150-157`). It drops IDA's 8-byte "functions" inside data (`:190-196`) and walks every
function tracking `lui`/`addiu`/`ori` constants (`:251-276`), which yields: load/store addresses (hardware, heap),
`jal` arguments including the delay slot (`:296-310`), BIOS wrappers (`jr t2`, t2 = A0/B0/C0, `:314-324`), jump tables
("constant base + index, `lw`, `jr`", `:325-380`), run-time tables (`:396-401`), function pointers in data
(`:403-426`), code in gaps and its references (`:428-442`), library membership (`:444-466`), callback registrations
(`:468-480`) and time/randomness callers (`:482-499`).

**2. Translation.** `recompile.py` loads the inventory and adds the one function IDA missed, `8015FCA0`
(`recompile.py:39`). Per function (`translate`, `:177-251`): branch targets and jump-table targets become labels; a
branch's condition is evaluated into `t` before its delay slot runs, then control moves (`:201-210`); a branch target
that is itself a delay slot gets a private entry `if (0) { L_x:; <slot> }` (`:195-199`); `jal` sets `ra`, runs the
slot, then calls `F_target(c)` directly (`:220-226`); `jr ra` is `return`; a `jr` with a jump table is a C `switch`
whose default logs `rc_bad_jump` (`:230-234`); any other `jr`/`jalr` goes through `rc_jump`/`rc_call`, a binary search
of the sorted function table that also routes A0/B0/C0 to the BIOS (`core.c:25-49`). Division follows the R3000's
results for divide-by-zero and overflow (`psx_cpu.h:147-171`); `break` (the compiler's 539 divide and overflow checks)
becomes a logged trap (`core.c:55-61`); a word that is not an R3000 instruction is emitted as a trap
(`recompile.py:124-128`). Load delay slots and add-overflow exceptions are not modelled (`recompile.py:18`,
`:109-112`). Shape of the output (hand-written from those rules, not copied from a generated file):

```c
void F_80100000(CPU *c)
{
    uint32_t *R = c->r;
    RC_ENTER(0x80100000u);
    { int t = R[4] == 0; R[2] = 0 + 0x00000001u; if (t) goto L_80100018; }  /* beq a0,zero + slot */
    R[31] = 0x80100010u; R[4] = R[16] + 0; F_80123430(c);                    /* jal + slot */
    { uint32_t t = R[3]; R[31] = 0x80100018u; (void)(0 << 0); rc_call(c, t); } /* jalr v1, nop */
L_80100018:;
    (void)(0 << 0); return;                                                  /* jr ra, nop */
}
```

Overrides (`:357-363`, `:401-410`): `"ADDR": "name"` replaces the body with a call to host `name(CPU*)`; `"wrap:name"`
keeps the original as `F_ADDR_orig` for the host to call. Callers and the dispatch table do not change. `--rebase`
adds a per-instruction delta to addresses in moved arrays and patches three loop bounds (`:51-58`, `:129-140`,
`:295-303`); `--alt-exe/--alt-funcs` translates chosen functions again from the decomp's build for the A/B check
(`:365-434`); `--addrmap/--port-json` builds from the decomp's "port variant" at a new layout, embeds its image and
writes build constants (record counts and sizes, rollback hash spans, a 12-hex layout id that gates replays) to
`gen/exe_image.c` (`:318-352`, `:440-585`). CMake runs it as a build step: overrides plus `--rebase` (retail build) or
`--addrmap` (hybrid play build) (`CMakeLists.txt:78-105`).

**3. CPU and memory.** `CPU` is 32 GPRs, `hi/lo`, 32+32 GTE registers, COP0, and pointers to RAM and scratchpad; the
PC is not tracked (`psx_cpu.h:8-16`). Guest RAM is 16 MB, not the PS1's 2 MB, and not mirrored: the extra space holds
the decomp variant's and the port's own data and the rollback node list (`psx_cpu.h:63-66`). KUSEG/KSEG0/KSEG1 views
of RAM and the 1 KB scratchpad are direct; everything else goes to `rc_io_read/write` (`psx_cpu.h:68-123`). Optional
build flags give a ring of the last 256 functions entered (`RC_TRACE_ENTRY`) and a write watch on an address range
(`RC_MEM_WATCH`, `TM2PC_WATCH=addr,len`) (`psx_cpu.h:23-42`, `docs/RUNTIME.md:31-33`).

**4. Time and interrupts.** Generated code counts no cycles (`runtime.h:9-14`). Time moves only in `rt_vblank()`
(`hle.c:194-240`): VBlank +1, network poll, pads, then root counter 2 (the game clock) advances 1.080 ticks per VBlank
through an accumulator, each whole tick raising its interrupt, then the VBlank interrupt (`hle.c:202-210`).
`hle_VSync` implements libetc's modes (`hle.c:242-264`). Pending interrupts are delivered only at safe points:
hardware reads (`hw.c:357`), mask writes, `ExitCriticalSection` (`bios.c:167-170`), DMA completion (`hw.c:22-32`).
Delivery mirrors the BIOS: fire root-counter events, acknowledge unless `ChangeClearRCnt` disabled it, enter libetc's
`trapIntr` with the stack and `gp` saved by `HookEntryInt` (resume `801454F0` mapped to `trapIntr` `80145564`;
`core.c:12-14`, `:125-167`). `ReturnFromException` just returns: a C `longjmp` through recompiled frames fails on
Win64 with `0xC00000FF` (`core.c:112-122`). `guest_call()` runs a guest function as an interrupt would
(`core.c:77-91`).

**5. BIOS.** Implemented: string and memory functions, `setjmp`, the BIOS `rand`/`srand`, `printf`/`puts` (format
string only, quiet unless tracing), `GPU_cw`, events (16 slots), pad buffer setup, exception hooks, `ChangeClearRCnt`,
the critical-section syscalls; anything else is logged (`bios.c:67-174`).

**6. CD and pads.** libcd is replaced at the API level (`hle.c:317-513`): file search on the disc image, immediate
2048/2340-byte sector reads (data passed through a fix hook), the `CdControl` commands TM2 uses, and CD-audio position
reports every 8 VBlanks (`hle.c:444-468`). Pad buffers registered by `InitPad` get status `0x00`, type `0x41`
(digital, the only kind TM2 accepts) and active-low buttons, or `0xFF` when unplugged (`hle.c:169-180`). A pad-decoder
wrap lets one VBlank pass when a screen busy-polls the pads (`hle.c:266-279`).

**7. Hardware registers.** Only what the SDK touches: IRQ status/mask, DMA 2 (GPU), 4 (SPU), 6 (OT clear), the root
counters, GPU ports, and the SPU via PSY-Z with 24 extra voices at `0x1F802C00` (`hw.c:12-72`, `:280-401`). CD-ROM and
MDEC ports are not modelled (`hw.c:1-4`). In battles, extra key-ons of one sample at one volume are muted: past two voices at
once, or past one within 12 VBlanks for the car explosion (`hw.c:197-278`).

**8. Address layer.** In a build at another layout, `ga(retail)` binary-searches the generated address map behind a
1,024-entry cache and `gr()` maps back (`addrmap.c:13-58`). `check_addresses.py` fails when the port's C uses a raw
address in `800CDC54..801FAD48` without `GA()` or a `retail-address` marker (`check_addresses.py:1-12`, `:68-90`).
`rebase.py` places 29 arrays at `0x80DE0000..` using the decomp's list of every `%lo`/`$gp` address use
(`rebase.py:1-33`, `:65-81`); their retail contents are copied there at boot (`main.c:875-877`).

**9. Verification.** (a) Fixtures: an emulator harness (not in the repository) records full state on entry to a
function and on return; `test_fixtures.py` replays the entry state and compares all 2 MB RAM, scratchpad, `v0` and
callee-saved registers strictly (`test_fixtures.py:10-14`, `:76-110`; format `fixture_io.py:1-8`). (b) A/B check
(`abcheck.c:1-16`): with `TM2PC_AB`, each call snapshots RAM, scratchpad and CPU, runs the decomp-source version with
hardware writes held back, restores, runs retail for real, and compares RAM, scratchpad, caller-visible registers and
ordered hardware writes; `TM2PC_AB_BREAK=N` corrupts every Nth result so the check proves it can fail
(`abcheck.c:85-87`). (c) Whole game: per-frame FNV-1a hash of the car records and car-pair tables, optionally all RAM
minus known run-to-run noise (`main.c:289-343`; `docs/HYBRID.md:38-43`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Function inventory | Boundaries, jump tables, indirect calls, callbacks, BIOS/HW/GTE use, time/random sources | `tools/recomp/inventory.py:142-570` | shipped |
| Static recompiler | One C function per PS1 function, delay-slot-exact, jump tables as `switch` | `tools/recomp/recompile.py:177-251` | shipped |
| Override/wrap hooks | Replace or wrap a function by address; original kept as `_orig` | `recompile.py:357-410`, `src/overrides.json` | shipped (155) |
| Indirect dispatch | Binary search of 1,776 starts, BIOS routing, unknown targets logged | `src/runtime/core.c:25-53` | shipped |
| BIOS HLE | C library, rand/srand, events, exception hooks, syscalls | `src/runtime/bios.c:67-174` | shipped |
| Safe-point interrupts | Counters, VBlank, DMA delivered at VSync, polling, critical-section exit | `src/runtime/core.c:125-180` | shipped |
| VBlank time model | 59.826 Hz VBlanks, 1.080 game-clock ticks each | `src/runtime/hle.c:194-264`, `runtime.h:20-21` | shipped |
| libcd on disc image | File search, sector reads, CD-DA control and reports | `src/runtime/hle.c:317-513` | shipped |
| Pad HLE, pad scripts | Digital pad buffers; `TM2PC_PAD1..4_SCRIPT` timelines; stuck-car auto-reverse | `src/runtime/hle.c:26-181` | shipped (scripts: test tool) |
| HW registers, SPU | IRQ, DMA 2/4/6, timers, GPU ports, 48-voice SPU, `--wav` capture | `src/runtime/hw.c` | shipped |
| Array rebasing | 29 arrays enlarged for 4 players | `tools/recomp/rebase.py`, `src/rebase.json` | shipped (retail build only) |
| Address map | Retail-address naming across build layouts | `src/runtime/addrmap.c` | shipped |
| Address lint | Flags raw addresses that bypass `GA()` | `tools/test/check_addresses.py` | shipped (manual) |
| A/B check | Per-call differential test, sandboxed I/O, negative control | `src/runtime/abcheck.c` | experimental (env-gated) |
| Fixture testing | Entry/exit state replay of single functions | `tools/recomp/test_fixtures.py` | partial (capture tools absent) |
| Debug traces | Last-256-functions ring, write watch | `src/runtime/psx_cpu.h:23-42` | shipped (debug builds) |
| Layout id | Memory-layout hash gating replays | `recompile.py:566-576` | shipped |
| Cached getenv | Environment read once into a hash table | `src/runtime/env_cache.c:14-72` | shipped |

## Game knowledge harvested

**Executable map.** Load `800CDC54`, 735,232 bytes to `80181454`; entry `8013878C`; `gp` = `801809D4`; code
`800CDC54..80162460` with a data island `800CE910..800D1318`; initialized data
`80162460..80181454`; BSS cleared by `start` to `801FAD48`; stack `801FFFF0` (`docs/RECOMP_INVENTORY.md:22-27`). One
executable, no overlays; `FlushCache` has one caller, `_patch_gte` (`RECOMP_INVENTORY.md:33`).

**Inventory statistics** (counted from `docs/recomp_inventory.json`): 1,775 functions (+1 missed), 586,256 code bytes;
19 false IDA functions in data; 122 gaps (22,012 bytes), 79 containing code, 77 of them dead, the 2 referenced ones
being `8015FCA0` and the `_patch_gte` payload `8013FF1C..80140410`; 7,587 `jal` sites, none to unknown addresses, no
cross-function branches, no branch in a delay slot; 50 jump tables, 631 entries, all found by constant tracking; 2
run-time tables (model renderers `8014EA60`, `801526CC`, each dispatching on a 1-byte primitive type to 10 targets);
163 `jalr` sites; 111 address-taken functions (77 game); 33 BIOS wrappers; 74 functions reach hardware (73 SDK plus
`8015D7F8`, SPU, presumed SDK), 73 of them through 102 address variables; GTE in 28 functions (12 game; MVMVA 21 times,
in 6 functions); COP0 only in
`InitGeom`; breaks: 292 divide-by-zero, 247 overflow, 1 after `main`. Functions per library: game 1,351 (488,744
bytes), libsnd 103, libgpu 74, libcd 62, libspu 61, libgte 36, libetc 24, libapi 22, libpress 19, libc 17, libgs 3,
sdk 2, startup 1 (81 assignments inferred). Only 462 of the 1,775 IDA names are real names (1,291 `sub_`, 22
`nullsub_`). The decomp itself counts 1,948 functions (`docs/HYBRID.md:54`).

**Callbacks** (26 registrations found statically, 16 of them with a handler computed at run time), among them `cbvsync`
`8015ECD8`, SDK VSync/DMA/CD handlers, and the game clock
`SysClkIntHandler` `801553A8` installed by `InitTimer` `8015510C` (`RECOMP_INVENTORY.md:81-91`).

**Time and randomness.** The game clock is root counter 2 (target `0xFFFF` at sysclk/8, about 64.6 interrupts per
second, 1.080 per VBlank); `GetCurTics` `801551E8` counts it (`RECOMP_INVENTORY.md:93-98`). Gameplay runs at 3 VBlanks
per frame (20 fps): the limiter at `800D1628` waits with `VSync(0)` until 3 fields have passed, cap 20 fps at `gp+20`,
base 60 at `0x801A5184`; about 212,270 counter units per frame measured on DuckStation (`docs/RUNTIME.md:78`; this
supersedes the 2/3-VBlank mix in `RECOMP_INVENTORY.md:100-102`). The timestep is 3 ticks per gameplay frame; the
per-frame tick count is the u16 at `8017EBF8` (`main.c:285-287`). BIOS `rand`: seed word at `0x80009010`, `seed = seed
* 0x41C64E6D + 0x3039`, returns `(seed >> 16) & 0x7FFF` (`bios.c:8`, `:103-116`). `rand`: 298 sites in 85 functions,
all game code (top `80125A18` 26, `8014BAD4` 17); `srand(GetCurTics())` at boot `801197D4`, level setup `80119C78`,
round reset `8011A03C`; `GetCurTics` (26 calls in 11 functions) is read by, among others, the car update `800DC88C`,
camera `80102BE8`, world update `8011A700`, `rtMainLoop` and `80151138`; `SetFrameStart` `80155214` has 2 callers
(`rtMainLoop`, call at `800D1668`; `80122B34`, call at `80122C44`) (`RECOMP_INVENTORY.md:107-113`).

**Records and constants.** Human cars `humanCars` at `80187B10`, 2 x `0x814` bytes; position x,y,z at `+0x6FC`;
`+0x9C` non-zero means wrecked (`rebase_arrays.tsv:9`, `hle.c:31`, `:56-64`). Computer cars `aiCars[9]` at `80188B5C`,
stride `0x854` (`src/vplus/cars.h:24`, `:38`, cross-slice; `recompile.py:535-538`). `sessionSettings` `8016475C`: `+0`
mode (1 = tournament), `+4` human players, `+8+i` car-select index, `+0x18` level, `+36` difficulty (0 Easy, 1 Medium,
2 Hard) (`src/profile/profile_hooks.c:9-10`, `src/vplus/secret_routes.c:72`, cross-slice). `humanCarTotal` `80181014`,
`aiCarsRemaining` `80181020` (`main.c:303`, `src/vplus/fixes.c:1923`). Retail capacities: radar record `0x370` =
`0x70` + 12 blips x `0x40`, `hudRadars` at `801837C8`; 16 projectile records of 980 bytes; 4 shield records; car-pair
tables 15 x 15; `viewModeTable` 9 rows x `0x60` at `8017EC44` (`recompile.py:460-463`, `:539-547`,
`rebase_arrays.tsv:26`, `:29`). CdReadyCallback pointer `0x80176B9C`; music is `CdlPlay` at absolute disc positions
into audio tracks 2-11 (`hle.c:444-449`, `RUNTIME.md:84`). Pad bits are the standard active-low PS1 layout
(`hle.c:125-128`). Round end: a human's death schedules `rtScheduleEvent(1, 420)` (Deathmatch: event 3 or 4); a won
level schedules event 3 after 420 ticks, 210 against Dark Tooth (`fixes.c:1869-1871`, `:3211-3219`). Car explosion
sample `0x1264` starts on several voices (`hw.c:197-206`). "Relocatable..." is printed when VRAM
has no room for a car texture (`bios.c:23`). From the AI and rules hooks (cross-slice): `aiUpdateMood` has a "flee"
state 3 (`fixes.c:5437-5438`); lava costs 3 HP every 61 ticks in `carGroundEffects`, outside `carApplyDamage` (`fixes.c:5640`); `roundIsWon` is
set when no computer car is left and stops damage through `carApplyDamage` (`fixes.c:8142-8145`); a dead computer car's
wreck burns while within 4320 units of its target, else explodes at once (`fixes.c:8420`).

**The overrides symbol map (all 155 entries).** Each entry: PS1 address; OpenTM2's host name, often without its prefix
(exact names by address in `src/overrides.json:3-157`), or the decomp's lower-camel name; `= name(args)` as quoted in
OpenTM2's comments or the inventory; `*` = replaced (the rest are wrapped); size in bytes from the inventory. Host
code: `hle_` `src/runtime/hle.c` (movie in `movie.c`), `vp_` `src/vplus/` (`fixes.c`, `four.c`, `secret_routes.c`,
`precise.c`, `hud_layout.c`, `mirrors.c`), `feat_` `src/profile/feat_hooks.c`, `interp_` `src/vplus/interp.c`, `ui_`
`src/ui/options.c`, `ma_` `src/mods/mod_arena.c`, `bind_` `src/controls/bindings.c`, `profile_`
`src/profile/profile_hooks.c`; all 153 distinct host names resolve to a definition. Prefix counts: vp 85, ui 24, hle
13, interp 13, feat 12, ma 6, profile 1, bind 1.

- **Runtime/HLE** (13): `8014510C` hle_VSync* (328); `80155214` hle_SetFrameStart (248); `8014A31C` hle_PadDecode
  (176); `8014DB74` hle_CdInit* (144); `8013CF8C` hle_CdSearchFile* (744); `8013A72C`/`8013A874`/`8013A9B0`
  hle_CdControl* = CdControl/CdControlF/CdControlB (328/316/340); `8013ABB0` hle_CdRead* (128); `8013AB90`
  hle_CdReadSync* (32); `8013A6A4` hle_CdSync* (32; IDA calls it `PadChkVsync_1`); `8015EE44` hle_CdGetToc* (36);
  `801384C4` hle_moviecdPlayMovie* (704).
- **Computer-car AI and targeting** (17): `800E8F38` AiMovementUpdate (1484); `800EBB74` AiShouldChaseDirect (768);
  `800F02D0` AiNearSectionEdge (112); `800E8A84` aiUpdateMood (888); `80103CA0` aiWeaponFireDecide(ai) (792);
  `800F7D54` AiFollowRouteTarget (1564); `800E7EDC` AiCarDrive (1832); `8011B7D8` AiCarShouldUpdate(i) (196);
  `8011BBD4` aiCarDamageUpdate(i) (572); `8011C248` aiCarsRemaining (420); `8011E16C` AiCountAlive, the HUD's
  "Enemies: N" (88); `8011D128` aiGetWatchedCar() (52); `8011C8E4` humanCarNearest(pos,exclude) (168); `800F636C`
  startNodePickRandom(count) (428); `80109F94`/`8010A2AC` FindTargetAhead/Behind (792/768); `800EC8A0`
  interp_CarNearestToHuman (152).
- **Weapons, damage, pickups, fire, FX** (24): `801052BC` feat_Launch(car,weapon,..) missiles/napalm/freeze (1984);
  `80105A7C` feat_Special(car,human), the largest function in the exe (6456); `800DC65C`
  feat_WeaponHit(hit,kind,sub,amount,dir,shooter) (560); `8010B5C4` feat_Splash(pos,owner,big) remote bombs/Shadow
  (2084); `800D6710` feat_EiffelStart (240); `80107B00` feat_Lightning(caster,human) (2520); `800E5628`
  feat_Damage(victim,amount,dir,type,attacker) (2300); `8011BE10` feat_Destroyed = carDestroyed(rec,human) (1068);
  `800D6FD8` feat_HitTest(pos,owner,radius,type) (2540); `8010AFC8` feat_Pickup(car,human,id,map slot) (1484);
  `80124384` feat_Target(kind,instance,state) pedestrians (768); `8010C160` feat_GroundFires (2804); `8010AE04`
  PickupReset (84); `8010AED0` PickupRespawnTick (248); `801046FC` weaponFireEnergyAttack(car,human) (2164);
  `8010388C` weaponTick(car,human) (892); `800FDCAC` weaponBlockInit(rec,weapons,human) (792); `80109D58`
  WeaponDropsUpdate (300); `8010A7A0` WeaponFlameUpdate (1636); `801084D8` interp_WeaponArcsDraw = draw_tasers (2072);
  `800E75F4` CarWreckUpdate (2272); `800ED128` carGroundEffects(car,human) (2040); `8014C19C` FxDebrisDraw (4556);
  `800DC590` interp_FxSheetDisplay = DisplayFXSheet (204).
- **Human car, input, camera, views** (17): `800DC88C` HumanCarTick (2680); `800DE5F8` HumanCarReadInput (1712);
  `800DD304` carThrottleSteer(car,human) (4580); `800DECA8` MoveCodes (1860); `80150CFC` PadCheckAction(action,port)
  (216); `801206F4` bind_LayoutApply(layout,port) (80); `8011A268` humanCarsSetCount(n) (12); `801378A4`
  SettingsSetHumanCar (16); `80102CC4` ChaseCamera (2168); `80102BE8` viewCarCameraUpdate(car,i) (220); `8011C530`
  carViewHotkeys(car) (948); `801563BC` viewSetFollowObjPos(pos,view) (88); `80156344` viewSetFollowObj(sky,split)
  (92); `801562B8` viewGetMode(i) (28); `800D1C24` ViewSetSplitMode (12); `8015659C` ViewSetBgColor (120); `80155E80`
  viewProc (1080).
- **HUD, radar, text** (17): `800F8370` HudDraw (3348); `800F9084`/`800F9D48` HudDrawSplitVertical/Horizontal (3268
  each); `800FD0D0` HudTargetPanel (1152); `800FC928` hudRadarPlotCar(type,pos,angle,view) (1636); `800FBE68`
  hudDisplayRadar(ot,view) (1884); `800FBDFC` interp_HudRadarSwap (108); `800FC5C4` HudRadarInit (868); `800FD00C`
  hudRadarArrowsLoad(id,src) (196); `800FB0B0` HudInitPanels (1240); `800FAA0C` UAdashInitDashboardIcons (1700);
  `800FBBC4` hudMessagePost(msg,priority) (128); `800FBC44` interp_HudMessageUpdate (192); `800FB588`
  interp_HudBlinkMarker (252); `80113A14` fontSpritePrintCenteredXY(font,x,y,mode,sprites,text,ot) (492); `801372C4`
  ui_TextDraw (196); `80141A30` DrawOTag(ot) (116).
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
- **Front end, session, results** (29): `800D1318` rtMainLoop, one round (1284); `8012DF84` TitleScreen (2436);
  `8012E908` OnePlayerMenu (3312); `8012F5F8` TwoPlayerMenu (1848); `80133C08` OptionsScreen (5248); `801307EC`
  CarSelect (5888); `8012FD30` LevelSelect, arenas (2748); `80131EEC` AiSelect, opponents (5588); `80129528` PauseMenu
  (1488); `8012BE5C` SessionRunner (2688); `8012B0EC` ChallengeResult (488); `8012B2D4` DeathmatchResult (808);
  `8012B5FC` MessageLines (560); `8012B898` moviePlayEnding(settings,name,frames,wide,skip) (612); `8012A910`
  CardScreen (48; IDA's `SsInitHot` is wrong); `80122124` SceneDraw (460); `8012201C` SceneBackground (92); `80121C8C`
  screenDisplayImage (172); `80123430` InputWatch (728); `801291CC` ScreenWait (216); `801290CC`
  padWaitConfirmOrTimeout(min,max) (256); `80136BB0` screenScrollText (488); `8012CC10` CarAccept (248); `80122078`
  ChoiceSet (56); `8012BAFC` SessionLoad (664); `8012BD94` sessionBindCars(settings) (200); `801334E8`
  screenWorldGlobe (1824); `8012AFE8` TournamentOpponentCount (92); `80136D98` profile_WinnerMovies (372).

**`src/rebase.json`.** 29 arrays doubled (`viewModeTable` 9 to 16 rows) and moved to `0x80DE0000..0x80DE5F50`:
`humanCars` `80187B10` (`0x1028`) to `80DE0000`; `hudPlayerRecords` `801828F0` (2 x `0x76C`) to `80DE21D0`;
`hudRadars` `801837C8` (`0x6E0`) to `80DE3F80`; `hudTargetNameSprites` `80182420` (`0x4B0`); `viewModeTable`
`8017EC44`; `viewEyePositions` `801A51A8`; `viewMatrices` `801A51C0`; the rest are 2-entry arrays: 13 of words (car
objects/slots/types, pad configs, speeds, view objects/envs/modes, blink counters), `hudTargetNameModes` (12-byte
entries) and 8 radar-arrow prim and sprite arrays (`rebase_table.h:16-76`). 569 instruction deltas (`humanCars` 195,
`hudPlayerRecords` 172, `hudRadars` 43) in 77 functions, led by `uadashInitRearViewMirror` `800FB8AC` (53) and `hudDisplayRadar` (38), plus 29 in dead gap code.
Three immediates raise the 2-player limit to 4: `uaInit` `8011975C`, `carTablesClear` `801198AC`, `viewCreate`
`801558A4` (`rebase.py:28-33`). Together this lists the arrays sized by the human-player count, except
`hudOrderTables`, not moved yet (`rebase_arrays.tsv:4-5`).

## Quality, maturity and risks

- **Mature core.** All 1,776 functions translate and compile in about 8 s (`RECOMP_PROTOTYPE.md:19-21`). Fixtures: 655
  captured, 633 pass, 0 fail, 18 time out on hardware waits, 4 interrupted; GTE: 310 of 310 clean fixtures pass over
  113 functions (`RECOMP_PROTOTYPE.md:32-51`). The decomp's build matched retail for 1,040 frames, and the A/B check
  on `worldGroundHeightAt` `800EF340` found no difference in 1,000 calls and caught both injected faults
  (`docs/HYBRID.md:54-61`).
- **Not runnable from this archive:** inputs (IDA lists, `retail_relocs.tsv`, the retail EXE) live in the empty
  TM2-Decomp submodule; `capture_fixtures.py`, `trace_runtime.py` and the emulator harness are absent
  (`RECOMP_PROTOTYPE.md:15-16`, `:66-67`). No CI (`.github` holds issue templates only).
- **Possible bit-rot (unverified, not built):** `test_fixtures.py` links `runtime_stub.c` with `gte.c`, which now
  calls `rt_vblanks_now()` (`src/runtime/gte.c:592`), not defined in the stub.
- **Doc drift:** 2/3-VBlank frames (`RECOMP_INVENTORY.md:100-102`) vs always 3 (`RUNTIME.md:78`); "8 MB" RAM
  (`HYBRID.md:43`, `main.c:318`) vs 16 MB (`psx_cpu.h:66`); `recompile.py:7-8` misplaces `psx_cpu.h`; `jalr` split
  82/81 (`RECOMP_INVENTORY.md:40`) vs 76/87 by the JSON's library tags.
- **Deliberate simplifications:** no cycle timing, load delay slots, overflow exceptions or RAM mirroring; CD-ROM and
  MDEC ports not modelled. Proven fine for TM2; a risk only for hand-written assembly.
- **IDA names are unreliable** (examples above); many hooks are explained only in large files outside this slice
  (`fixes.c`, `options.c`).
- **Rebasing serves the retail build only**; the play build uses the decomp variant's layout (its `viewModeTable`
  keeps 9 rows, `HYBRID.md:69-77`) and embeds its own PS-X EXE image (`recompile.py:440-448`).

## Relevance to the TM2 PC mod

OpenTM2 runs only the PS1 executable (the PC version supplies sharper art, `README.md:36-37`); nothing here reads or
patches the 1997 x86 exe, so the value is knowledge and techniques, not code.

- **N13 / F2 (difficulty, AI 1-10)**: knowledge. The PS1 difficulty is one byte, `sessionSettings+36` (0-2). The AI
  entry points above (`aiUpdateMood`, `aiWeaponFireDecide`, `aiCarDrive`, `aiFollowRouteTarget`,
  `startNodePickRandom`, `humanCarNearest`) are anchors for finding the PC counterparts and their tables.
- **N4 (AI freeze)**: knowledge. `aiCarShouldUpdate(i)` `8011B7D8` is a per-car "update this car?" predicate (OpenTM2
  returns false when AI record `+0x501 == 4` in AI-vs-AI mode, `fixes.c:4804-4809`); `aiWeaponFireDecide` is the
  firing decision: the cleanest freeze and no-fire points, if the PC exe has the same structure.
- **N14 (bot driver, metrics)**: technique-port. Reuse the pad-script idea (button timeline keyed to VBlanks) and the
  stuck-car rule: under 120 units moved in 45 VBlanks while driving, reverse with the gun on for 90 VBlanks, drive
  forward turning for 40, switch sides after 4 tries at one spot (`hle.c:26-90`). Key to the frame boundary
  (`SetFrameStart`), not wall-clock time. Metric reads: human `+0x6FC` position, `+0x9C` wreck flag,
  `aiCarsRemaining`, the tick counter.
- **N12 / F1 / F4 (online)**: technique-port. Inventory every time and random source
  (`RECOMP_INVENTORY.md:105-119`) before chasing desyncs; fingerprint exe plus patch set (as the layout id does) so
  the two-PC test refuses mismatched builds; exchange per-frame state hashes to find the first divergent frame.
- **Regression testing** (TEXT, COLORS, GLOW FX, frame-rate code): technique-port. A per-frame hash of the car records
  proves a visual patch left the simulation unchanged (exclude noisy regions, as `main.c:318-330` does).
- **N5 (radar)**: knowledge. `hudRadarPlotCar`, `hudDisplayRadar`, `hudRadarInit`, the `0x370` radar record with 12
  blips.
- **N7-N10 (fire)**: knowledge. `WeaponFlameUpdate` `8010A7A0`, ground fires `8010C160`, the burning-wreck rule (4320
  units), `FxDebrisDraw` `8014C19C`, the screen flash `DisplayFXSheet`, napalm and missiles in `801052BC`.
- **N15 / N17 / N18 (levels)**: knowledge. Arena loaders `80119EFC..80119FDC`, `.DMD`/`.TMS` level file names,
  `worldWarpsSetup`, fall-limit and fall-death Z, start nodes.
- **N1 / D2 / D5 (text)**: knowledge. `fontSpritePrintCenteredXY`, `hudMessagePost`, the target-name sprites.
- **D9 / F6 / D10 (imported cars)**: knowledge, low confidence. The PS1 has a car-texture VRAM budget ("Relocatable"
  warning); the PC exe may have an equivalent limit.
- **Adopt OpenTM2?** It already has rollback online play, 4-player split-screen and 16 cars, but needs the PS1 disc
  and replaces the PC exe entirely. That is a project decision, not a technical one (see open questions).

## Open questions

1. Was the 1997 PC exe compiled from the same C as SCUS-94306? If so, record layouts (`0x814` human, `0x854` AI, the
   `sessionSettings` offsets) and function order may carry over; a memory scan of the running PC game can test this.
2. Does the PC exe keep the PS1 timestep (root counter 2, about 64.6 ticks per second, 3 ticks per frame), and which
   `rand` does it use (the PS1 BIOS LCG `0x41C64E6D`/`0x3039` or a C runtime one)?
3. Is the TM2-Decomp repository public, so its full symbol list (1,948 functions) can be used as a naming source?
4. Would the project consider contributing to or using OpenTM2 for features the PC mod lacks (rollback, 4 players, 16
   cars), or keep strictly to the PC exe?
5. Do the PC `.DPC` models keep the PS1's 1-byte primitive-type dispatch (10 types in `8014EA60`/`801526CC`)?
6. Is running OpenTM2 with a user-owned PS1 disc acceptable for research (reference traces, state hashes)?

## Task checklist for a future session

- [ ] Build a PC-exe inventory (Ghidra headless or similar, static only): functions, call graph, jump tables, imports
      (DirectDraw/Direct3D/DirectPlay/DirectSound/WinMM), callers of `rand`/time APIs; write JSON shaped like
      `recomp_inventory.json` (`functions_table`, `jump_tables`, `callbacks`, `determinism`).
- [ ] Test the shared-source hypothesis in the scripted PowerShell test: scan process memory for arrays with stride
      `0x854` and `0x814` and an x,y,z triple at `+0x6FC` that moves with the player car; record the result.
- [ ] Create `symbols/pc-exe.tsv` (PC address, PS1 address, PS1 name, evidence, confidence); start with the AI set
      (`800E8A84`, `80103CA0`, `800E7EDC`, `8011B7D8`, `800F7D54`, `8011C8E4`, `800F636C`), using strings, call-graph
      shape and game constants (`0x854`, `0x814`, 4320, 61, 420).
- [ ] Find the PC difficulty byte (`sessionSettings+36` analog) and every reader; list the tables those readers index
      (N13 input).
- [ ] Prototype N4 via the PC analog of `aiCarShouldUpdate` (return false) and of `aiWeaponFireDecide` (no fire).
- [ ] Add a per-frame state-hash logger to the PowerShell harness; check two runs with the same input give the same
      hashes, then that a visual-only patch leaves them unchanged.
- [ ] Port the pad-script format and the stuck-car rule into the N14 bot driver; key timing to the game's frame
      counter, not wall-clock time.
- [ ] Add a raw-address lint for the mod's patch sources against a central symbol table (one per exe version).
- [ ] Add an exe-plus-patch fingerprint to release kits (beyond the online kit's existing game-file check) and to the N12
      two-PC test.
- [ ] Later: an x86 A/B harness (snapshot, run original, restore, run patched, compare) with a deliberate-fault
      negative control, for functions the mod rewrites.
