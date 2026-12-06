# Twisted Metal 2 game knowledge in OpenTM2 v1.1.11

**In short: OpenTM2 holds an address-exact map of the PlayStation game, and nine desk pilots found most of the facts
they checked in the 1997 PC exe as well.** The map covers the executable and its named functions, the car and weapon
records, the AI's personality fields and level rules, the level file formats, the draw order, the HUD and radar, the
sound and music calls, and the 1997 PC version's data files. In the PC exe the pilots found the same data layouts
(usually at the same offsets inside each block), the same numbers and the same rules. The addresses differ, and so do
the sizes of whole records. A few PlayStation features are missing on the PC, and a few things exist only on the PC.
Use OpenTM2 as documentation of the PC game's data, and locate each fact again in the PC exe before a patch relies on
it.

Why it transfers: OpenTM2 (by Tokatta007; MIT for its own code) runs the PlayStation code. That code is MIPS at
addresses `0x800xxxxx`, either recompiled to C or rebuilt from the TM2-Decomp. A **decomp** is a C reconstruction of
the game that compiles back to the original bytes. The TM2 PC mod patches the 1997 Windows exe instead: x86 code from
the Watcom compiler, with its own renderer (DirectDraw and Direct3D) and its own file formats. The PC version was ported
from the same game code, so data structures, constants and rules carry over. Addresses and code do not.

## How to read this document

- **Each row** gives the fact with its PlayStation (PS1) address or symbol, the OpenTM2 source (`path:line` in the
  v1.1.11 source release), and what the pilots found in the PC exe.
- **The PC column:**
  - **Found** `0x...`: found in the PC exe. A pilot located the fact in the x97n test-kit exe
    (`TM2_V148x97n_windowed.exe`), and the address is the PC one.
  - **Differs**: found, but at another offset or with another value.
  - **Not found**: a pilot looked for it and did not find it, or found that the PC lacks it.
  - **—**: no pilot has looked yet.
- **Status of the PC findings.** They come from static disassembly of one patched exe. None has been checked in game
  yet. Each must also be rechecked on a stock 1997 exe. The method, the tools and the address map are in
  [rosetta/README.md](rosetta/README.md).
- **The pilots** (cited as Pnn and their finding numbers Fn):
  - P01 [car stats](rosetta/01-car-stats.md), P02 [AI and difficulty](rosetta/02-ai-and-difficulty.md),
    P03 [weapons and specials](rosetta/03-weapons-and-specials.md);
  - P04 [levels and routes](rosetta/04-levels-and-routes.md),
    P05 [radar, camera views and HUD text](rosetta/05-radar-views-hud.md),
    P06 [car slots and car files](rosetta/06-car-slots-and-car-files.md);
  - P07 [draw order, flicker and depth](rosetta/07-draw-order-and-depth.md),
    P08 [players, cars and match rules](rosetta/08-players-cars-and-match-rules.md),
    P09 [audio and music](rosetta/09-audio-and-music.md).
- **Units.**
  - A **step** is one game-logic update. OpenTM2 often says "frame". The PS1 runs 20 steps a second.
  - A **tick** is the game clock's unit. On the PS1 the clock is root counter 2, about 64.6 interrupts a second
    (section 2), but the frame limiter converts it to 60 Hz fields and a normal step adds 3 ticks. So timers that scale
    by the step's ticks run at about 60 ticks a second (`docs/RUNTIME.md:78`; `src/vplus/port_config.c:54-56`). On the
    PC a tick is 1/60 second (nominally: ticks per frame = 60 / fps, rounded down; P03 F1). So PS1 and PC tick counts
    compare directly.
  - A **VBlank** is one NTSC field (59.826 Hz).
- **More detail** is in the subsystem notes, for example [subsystems/10-vplus-fixes-balance-ai.md](subsystems/10-vplus-fixes-balance-ai.md).

## 1. Executable layout and symbol map

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| The only accepted exe is `SCUS_943.06` (USA disc, 737,280 bytes). It loads at `0x800CDC54` (735,232 bytes, to `0x80181454`), entry `0x8013878C`, `gp` `0x801809D4`, BSS cleared to `0x801FAD48`, stack `0x801FFFF0`. It is one executable: no code is loaded from disc at run time. | `src/main.c:482-485`; `docs/RECOMP_INVENTORY.md:20-33` | A Watcom x86 exe at image base `0x400000`: code `BEGTEXT` `0x410000`, data `DGROUP` `0x4E0000`, `.bss` `0x4F0000`, built 1997-10-31 (P01). Its DirectX imports are `DirectDrawCreate` (Direct3D is reached through `QueryInterface`), `DirectSoundCreate`, `DirectInputCreateA` and `DPLAYX` (P07) |
| 1,775 functions plus one that IDA missed (`0x8015FCA0`); the decomp counts 1,948. Game code is 1,351 functions (488,744 bytes). The rest is Sony's SDK: libsnd 103, libgpu 74, libcd 62, libspu 61 functions, and smaller libraries. Only 462 of the 1,775 IDA names are real. | `docs/RECOMP_INVENTORY.md:34-35,54-64`; `docs/recomp_inventory.json`; `docs/HYBRID.md:54` (the decomp's 1,948) | — (OpenTM2 has no symbol map of the PC exe; the rosetta address map is the start) |
| Plain control flow: 7,587 direct calls, 50 `switch` jump tables (631 entries), 163 indirect calls, 111 functions whose address is taken. The 3D model renderers `0x8014EA60` and `0x801526CC` jump through tables built at run time. | `docs/RECOMP_INVENTORY.md:36-41` | Watcom passes arguments in `EAX`, `EDX`, `EBX`, `ECX` and turns a `switch` into a tree of compares. The exe's 24,184 base relocations index every reference to a global (P02) |
| The **GTE** (the PS1's geometry coprocessor, which does 3D transforms and perspective in fixed point) is used by 28 functions, through 8 commands. | `docs/RECOMP_INVENTORY.md:42` | The PC does this maths in x87 floating point (P07 F12) |

Three OpenTM2 files make up its symbol map of the PS1 exe:

- **`src/overrides.json`: 155 functions listed by address.** Each entry gives the host function that takes the
  address over, such as `wrap:vp_AiMovementUpdate`, `wrap:feat_Damage` or `wrap:vp_RadarPlotCar`. 144 are wrapped
  (the original survives as `F_<address>_orig`; `tools/recomp/recompile.py:23,355`). 11 are replaced by host code:
  VSync, nine CD functions and the movie player. The PS1 names below come from OpenTM2's comments (`src/vplus`,
  `src/profile`, `src/mods`) and its patch to the decomp. The entries cover:
  - AI: `aiMovementUpdate` `0x800E8F38`, `aiUpdateMood` `0x800E8A84`, `aiFollowRouteTarget` `0x800F7D54`,
    `aiCarShouldUpdate` `0x8011B7D8`, `aiWeaponFireDecide` `0x80103CA0`;
  - weapons and damage: `carApplyDamage` `0x800E5628`, weapon hit `0x800DC65C`, launch `0x801052BC`, car specials
    `0x80105A7C`, splash `0x8010B5C4`, `carDestroyed` `0x8011BE10`;
  - HUD: `HudDraw` `0x800F8370`, `hudRadarPlotCar` `0x800FC928`;
  - levels: `arenaLoadHolland` `0x80119EFC`, `worldWarpsSetup` `0x80115310`, `gameGetLevel` `0x80129AF8`;
  - menus: title `0x8012DF84`, car select `0x801307EC`;
  - drawing: the model emitter `0x800CDC54`, `DrawOTag` `0x80141A30`, `renderScene` `0x80152284`.

  See [subsystems/02-recompiler-runtime.md](subsystems/02-recompiler-runtime.md).
- **`src/rebase.json`: the PS1's per-player storage.** `tools/recomp/rebase.py` generates it from
  `tools/recomp/rebase_arrays.tsv`. It moves 29 arrays to make room for four local players. 28 are per-player or
  per-view arrays, and OpenTM2 doubles them. Examples: `humanCars` `0x80187B10` (4,136 bytes for two, 8,272 for four),
  `hudPlayerRecords` `0x801828F0`, `hudRadars` `0x801837C8`, plus the camera, pad and radar-arrow arrays. The 29th is
  the view-mode table `viewModeTable` `0x8017EC44`, which grows from 9 to 16 rows of `0x60` bytes (864 to 1,536
  bytes) to hold quarter views. The list is not complete: `hudOrderTables` is not moved yet
  (`tools/recomp/rebase_arrays.tsv:4,7,29`). The file also holds 569 address fix-ups and the 3 immediates that set
  the two-player limit, in `uaInit` `0x8011975C`, `carTablesClear` `0x801198AC` and `viewCreate` `0x801558A4`
  (`tools/recomp/rebase.py:28-33`). A four-player PC patch would need the PC's version of this list. OpenTM2's list
  is a checklist of the kinds of arrays to find, not a map.
- **`docs/recomp_inventory.json`: the function table.** It gives the address, size, library and GTE use of all 1,775
  functions. It also lists the jump tables, callbacks, BIOS wrappers, hardware accesses and the sources of time and
  randomness.

## 2. Game loop and timing

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| The game steps 20 times a second and shows each step for 3 VBlanks. The co-op tournament (mode 2) ran 15 steps a second: `rtFrameTime` `0x801809E8` is 20, or 15 in mode 2. | `docs/RUNTIME.md:78`; `docs/RENDER_PLAN.md:70-79`; `src/vplus/port_config.c:54-56` | Ticks per frame = 60 / frame rate (at least 1). The tick function `0x4931D4` returns the word `[0x4E8300]`. **Found** (P03 F1) |
| Main loop `rtMainLoop` `0x800D1318`-`0x800D1A08`. The frame limiter `0x800D1628` waits with `VSync(0)` until 3 fields have passed. Each step is drawn into one buffer and shown one step late. | `docs/RENDER_PLAN.md:70-79,387`; `docs/RUNTIME.md:78` | Match loop `0x46C6FC`. It sets the in-match flag `0x520E94` and adds each frame's ticks to `0x58A944`; the test kit already reads both. **Found** (P08 F9) |
| The clock is root counter 2, not VSync. `GetCurTics` `0x801551E8` counts about 64.6 interrupts a second (1.080 per VBlank). The u16 at `0x8017EBF8` holds the ticks measured for the current step (normally 3). | `docs/RECOMP_INVENTORY.md:93-98`; `src/runtime/runtime.h:20-21`; `src/main.c:285-287` | Clock `0x493038` reads `QueryPerformanceCounter` or `timeGetTime`. **Found** (P05 F1) |
| Round events go through `rtScheduleEvent` `0x800D181C`. A player's death queues event 1 after 420 ticks (events 3 or 4 in mode 4). A won level queues event 3 after 420 ticks, or 210 after Dark Tooth. The session runner `0x8012BE5C` returns 3 for a win and 1 for a loss. | `src/vplus/fixes.c:1869-1871,3210-3219`; `src/overrides.json`; `src/ui/options.c:15897` | Scheduler `0x46CA68` (a 4-entry queue at `0x58A91C`), with the same events and delays. Network modes 5 and 6 add event 8. **Found** (P08 F7-F9) |
| Mixed units: the AI mood times and the freeze count ticks; OpenTM2's special recharge, shot life and bullet life count steps. About 34 game source files scale by the ticks per step and much per-step logic does not, so a different step rate changes the gameplay. | `src/mods/mods.c:175-177`; `assets/mods/characters/_TEMPLATE/GUIDE.txt:106-116`; `docs/RENDER_PLAN.md:77-79` | Check each timer. Special recharge counts 60 Hz ticks, 3 times OpenTM2's number (Sweet Tooth 360 becomes 1080, Thumper 1600 becomes 4800). The mood times and the 300-tick freeze, already ticks in OpenTM2, keep their numbers. Projectile life (OpenTM2's 50 and 200), bullet life, the gun cooldown and the LA quake time drop by 1 per frame, so they count PC frames. The PC frame rate varies (ticks per frame = 60 / fps, rounded down; fps 12-60), so these last as long as on the PS1 only at 20 fps: at 60 fps a missile lives a third as long. How the TM2 PC mod's own 60/120/240 fps pacing (x97j) affects them is not checked. **Found** (P01, P03 F1, F3, F6, F11, F12) |

## 3. Random numbers and determinism

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| `rand()` is the BIOS generator. The seed word is `0x80009010`; `seed = seed * 0x41C64E6D + 0x3039`, and the result is `(seed >> 16) & 0x7FFF`. The game's `rand()` is at `0x80138888`. It has 298 call sites in 85 game functions and none in the SDK. | `src/runtime/bios.c:103-116`; `docs/RECOMP_INVENTORY.md:107-113`; `src/vplus/four.c:830` | The same generator (`* 0x41C64E6D + 0x3039`, bits 16-30): `rand` `0x4899C2`, `srand` `0x4899E6`, 418 direct calls (one of them in the mod). **Found** (P05 F1) |
| `srand(GetCurTics())` runs at boot (`0x801197D4`), at level setup (`0x80119C78`) and at round reset (`0x8011A03C`). | `docs/RECOMP_INVENTORY.md:107-113` | Seeded from the clock at `0x457574`, `0x457780` and `0x457C99`. **Found** (P05 F1). No seed sent between network players was found (P05) |
| One random stream and a fixed step mean a battle replays identically from the same inputs. | `docs/CUSTOM_BATTLE.md:128-141`; `src/vplus/killcam.c:3-31` | **Not found**: each battle reseeds `srand` from the PC's clock (P05 F1), and the step length follows the frame rate (P03 F1), so the same inputs need not replay the same battle (inferred from the code, not tested) |
| Drawing changes the battle. Animations call `rand()` as they are drawn (`animStepRandom` `0x80151BC4`, `animStepWeightedRandom` `0x80151CB8`, `animPickPeriod` `0x80151DF4`). Radar blips call `rand() % 5`. The AI throttle follows the local cameras. `streaksDraw` `0x800D8230` ticks mines, flames and lightning damage once per drawn view. The draw distance (`0x80180DA8`) is game memory. | `docs/HYBRID.md:220-223`; `docs/HARDENING.md:47-49`; `src/vplus/interp.c:734-759`; `src/vplus/four.c:485-495`; `src/vplus/fixes.c:1450-1460` | The battle's scene walk `0x4A0E20` culls by camera depth and steps random animations (`rand()` at `0x4A0B2B`, `0x4A0BBF`). A catch-up loop steps the skipped ones, so the number of random draws is probably the same on every PC, but their order is not. The radar draws `rand()` whenever a car is 400 or more above or below another, even with the radar hidden. The AI gate reads no camera. **Found** (P05 F2, F3, F16; F17 medium) |
| OpenTM2's cures: a visual-only random stream for animations, the Farthest draw distance forced online, the AI throttle switched off online, and a state hash sent and compared every 8th step. The hash is FNV-1a over all the hashed state rows (each human record less its camera and view bytes), the port's random numbers and the loaded models' nodes. | `src/vplus/interp.c:735-759`; `src/vplus/fixes.c:1450-1460`; `docs/HARDENING.md:48`; `src/net/rb_state.c:387-425`; `src/net/session.h:17`; `src/vplus/cars.h:28-37` | — |

## 4. Cars, stats and specials

**Car identity**

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Car numbers (car select) 0-14: Hammerhead, Outlaw 2, Warthog, Mr. Grimm, Grasshopper, Thumper, Spectre, Roadkill, Twister, Axel, Mr. Slam, Shadow, Sweet Tooth, Minion, Dark Tooth. In retail the car-select carousel steps through numbers 0-13 in order, so the two secret cars sit between Shadow and Hammerhead; OpenTM2's "Secret cars last" option moves them to the end (its carousel starts at Roadkill). | `src/mods/mods.c:19-22`; `docs/VANILLA_PLUS.md:37`; `tools/art/portrait_sheet.py:35` | The same numbers. In x97n the mod renames cars 0 and 7 (Darkside, Crimson Fury). **Found** (P06 F1, F17, F21) |
| Type code = type index << 4: `0x10` Sweet Tooth, `0x20` Hammerhead ... `0xD0` Shadow, `0xE0` Minion, `0xF0` Dark Tooth. `carIndexToType` `0x8012B044` maps car numbers to type codes. | `src/profile/feat_hooks.c:41`; `src/vplus/fixes.c:1170`; `src/mods/mods.c:229-230` | The same codes and mapping (switch `0x474E70`). All 15 codes from `0x10` to `0xF0` are taken. **Found** (P01, P06 F2) |
| File codes HH, OT, WH, MG, PV, TH, SP, RK, IR, AX, FL, HS, ST, MN, BB: `DMD\<code>.DMD` (model) and `TMS\<code>.TMS` (textures). | `assets/mods/characters/_TEMPLATE/GUIDE.txt:65-66`; `tools/asset_check/hd_audit.c:100-104` | `CARSDB\<code>.DPC` and `.TPC` (code table `0x4748FC`). **Found** (P06 F1) |
| Unlock flags: Sweet Tooth `0x80180D04`, Minion `0x80180D05`, set only by cheat codes. | `src/profile/profile_hooks.c:30-39` | `[0x9F6C1C]` and `[0x9F6C1D]`, tested by `carIsSelectable` `0x47766C`. **Found** (P06 F11) |
| OpenTM2's added cars: car number `0x20` + m, built on a base car (its stats, special, sounds and hit box) with its own model and textures. | `src/vplus/mod_cars.c:1-4` | The TM2 PC mod already adds cars the same way: car numbers 15-63 as 64-byte records at `0xE1B000` (16 filled in), with model ids `0x14xx`-`0x1Dxx` remapped to a base type when the model is installed. A new type code beyond `0xF0` would touch every switch on the type code. (P06 F22) |

**The stats block**

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Each car type has one stats block: 13 car stats, 10 computer-driver fields and a rollover threshold. OpenTM2 gives each field's offset and stock range with the cars at the extremes, taken from the decomp's `CAR_STATS.md` (not included in the release). It lists per-car values only for track width and rollover. The block sits at human record `+0x14C` and computer record `+0x4FC`. | `src/mods/mods.c:137-189`; `assets/mods/characters/_TEMPLATE/GUIDE.txt:76-163`; `src/vplus/podium.c:204` | 23 of 24 fields sit at OpenTM2's offsets. Every value OpenTM2 gives matches: each field's stock extremes (with their cars) and the per-car track-width and rollover tables. OpenTM2 lists no other per-car values, so P01's per-car tables are PC data. The stats function `0x43846C` (type code in `BX`) writes most values as immediates, one case per car (Thumper's at `0x438B21`). Roadkill has no case: it falls to the default, which calls `0x439FA8`. Mr. Grimm's pass and Sweet Tooth's `+0x34` are written from `BX`. The block is at player `+0x138` and computer `+0x4EC`. **Found** (P01, P02 F14) |
| Acceleration `+0xAC` (4 bytes, 4-11). | `src/mods/mods.c:142` | `+0xA8`. **Differs** (P01) |
| Armor (maximum HP) `+0x3A`: 65 (Mr. Grimm) to 300 (Dark Tooth). A player gets 20 more. | `src/mods/mods.c:147` | 20 is added at `0x437F27`. **Found** (P01) |
| Track width `+0x48` sets the hit box. Rollover `+0x3E` equals the track width, except Mr. Grimm (159) and Sweet Tooth (44). | `src/mods/mods.c:149,156-157` | The same rule (track width x 3 for Mr. Grimm, x 2/3 for Sweet Tooth). **Found** (P01) |
| HP is an s32 at stats `+0xA4` (human `+0x1F0`, computer `+0x5A0`). The killer's slot is an s8 at stats `+7`; retail never clears it. | `src/vplus/interp.c:873`; `src/profile/feat_hooks.c:491-493,538` | HP at stats `+0xA0` (player `+0x1D8`, computer `+0x58C`): **Differs** (P02 F9, P05 F2). Killer at stats `+7`: **Found** (P08 F5) |
| A mass of 100 doubles the damage of every special a player fires (Dark Tooth's rule). | `assets/mods/characters/_TEMPLATE/GUIDE.txt:123-124` | — |

The PC pilots also identified two fields OpenTM2 does not name: stats `+0x44` (launch-height offset) and
`+0xD4`/`+0xD6`/`+0xD8` (machine-gun muzzle x, y, z) (P03 F18). `+0x02`, `+0x0E`, `+0x2A`, `+0x34`, `+0x5E`, `+0x6A`,
`+0x6E` and `+0xDA`-`+0xE0` are still unknown (P01, P03).

**Car records and slots**

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Human records `humanCars` `0x80187B10`: 2 records of `0x814` bytes; count `0x80181014`. | `src/vplus/cars.h:23`; `src/main.c:303` | 8 records of `0x898` bytes at `0x5030A8` (the test kit's `$CAR`); count `0x5075E0`. **Differs** (P08 F1) |
| Computer records `aiCars` `0x80188B5C`: 9 records of `0x854` bytes; count `0x8018101C`. Targets in `aiCarTargets` `0x801879FC` (-1 = the nearest player). | `src/vplus/cars.h:24,38`; `src/vplus/fixes.c:2872` | Records of `0x880` bytes, separate from the 8 player objects. x97n moved them to `0xE2110C` (room for 16), with targets at `0xE200F4`; count `0x50C2B0`. The stock count is unsettled: 9 by an unreferenced gap (P08 F2), or 11 by the reset loop (P06 F9). **Differs** (P02 F14, P06 F9, P08 F2) |
| Fields (human / computer): type `+0x90` / `+0x30`; state block `+0x9C` / `+0x6C`; stats `+0x14C` / `+0x4FC`; position `+0x6FC` / `+0x73C`; yaw `+0x710` / `+0x750`; weapons `+0x7C8` / `+0x808`. The computer car's wreck state is at `+0x501` (4 = blown apart). | `src/vplus/cars.h:23-38`; `src/vplus/fixes.c:2863-2885` | Type `+0x90` / `+0x30`; state `+0x9A` / `+0x68`; stats `+0x138` / `+0x4EC`; position `+0x6E4` / `+0x728` (so the kit's `0x50378C` is car 0's x); player yaw `+0x6F8`; weapons `+0x848` / `+0x834`; wreck state `+0x4F1`. **Differs** (P02, P03, P05, P08) |
| Car ids: player h is h + 1 (9 for h = 7, h + 3 above), computer car k is 50 + k, and pedestrians and targets are 6000 and up. | `src/vplus/fixes.c:3009,3059`; `src/profile/feat_hooks.c:55` | Index + 1 or index + 50, at object `+0x158`. **Found** (P08 F5) |
| 15 car slots (`carSlotObjects` `0x80187AD4`) and five 15 x 15 car-pair tables at `0x8018D674`-`0x8018F458`, with entries of 12, 4, 12, 2 and 4 bytes. | `src/vplus/cars.h:14`; `src/main.c:308-317` | Slot objects `0x503048[15]`; the add-slot function `0x457428` stops at 15; the same five tables at `0x50C2C8`-`0x50E0AB`. **Found**; the table contents are not traced (P08 F3, F4) |

**Specials**

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Special recharge runs from 360 (Sweet Tooth) to 1600 (Thumper) steps. A car holds 3 to 5 specials, and every car's weapon bay holds 24. | `assets/mods/characters/_TEMPLATE/GUIDE.txt:106-107`; `src/vplus/mod_cars.c:173` | A per-car compare tree `0x438119`-`0x43831B` inside the weapon-block init `0x43807C`; the values are in ticks (3 times); capacity 24. **Found** (P03 F3) |
| Special templates by type code (`0x10` ... `0xE0`); pickup weapons are `0x100` + weapon id, the freeze missile `0x164`. Mask `0x6BBA` marks the specials any car can fire; `0x2B22` marks those that need their car's file loaded. | `src/mods/mods.c:228-232`; `src/profile/battle.h:86-90` | The template codes match the PC ids (P03). The masks were not searched for (P06) |
| 13 special fields: damage; life (most 50, the spiral and the boomerang 200); speed (at most 150); turn rate; range (taser 80, Axel 800); height (Axel 200); taser arc 40; freeze 300; burn 100; Shadow's blast 25 with radius 75; the boomerang's turn-back distance 300. | `src/mods/mods.c:243-248`; `assets/mods/characters/_TEMPLATE/GUIDE.txt:108-120` | None is a record field: each is an immediate in a spawn function or a car's case. 12 of 13 are located, including the turn-back 300 (`0x4152F1`); the burn time 100 is **not found** (P03) |
| Most damage of one special on one car: Thumper 47, Mr. Grimm 40, Roadkill 40, Minion 37, Shadow 25, Outlaw 2 20, Warthog 18, Sweet Tooth 15, Axel 15, Spectre 12. | `src/profile/battle.h:92-93` | All 8 checked match in `weaponFireSelected` `0x4401FC`: Roadkill's boomerang does 10 on the way out and 10 x 4 = 40 on the way back. Thumper's case was not read (P03 F7, F8) |
| Dark Tooth is type `0xF0` on level 8. When the last enemy is down he returns as stage 2: the head on the car, 110 HP. | `decomp/patches/0001-port-hooks.patch:248-266`; `docs/CUSTOM_BATTLE.md:380-382` | Stage-2 flag `[0x50C2C0]`; it shortens the win delay to 210. **Found** (P08 F8) |

## 5. Weapons and damage

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Weapon ids: 1 fire, 2 homing, 3 remote bomb, 4 power, 5 napalm, 6 ricochet, 7 lightning; "selected" 8 means none. The weapon block: `+0` infinite, `+5` rear fire, `+0x0A` fire chance, `+0x0B` most specials, `+0x0C` energy kind, `+0x0D` selected, `+0x0E` ammo (s16 per id, 0 = specials), `+0x2C` recharge. | `src/vplus/fixes.c:1356-1359,1717-1749` | The same ids and offsets, plus held `+0x22` and capacity `+0x24`; init `0x43807C`. **Found** (P03 F2) |
| Damage per shot: fire missile 7, homing 10, freeze 7. Projectile types: 10 fire, 11 homing, 12 power, 14 freeze, 15 napalm. | `BALANCE_CHANGES.md:106-107`; `src/profile/feat_hooks.c:165-169` | `push 7` and `push 0xA` in the pickup fire `0x444004`, and the same type codes. Power pushes 15 and napalm 10 (OpenTM2 gives no number for these). **Found** (P03 F5) |
| Projectiles: 16 records of 980 bytes at `0x801A5B08`, with type `+2`, life `+4`, damage `+0x0A`, owner `+0x42`. | `src/profile/feat_hooks.c:24-27`; `src/net/rb_state.c:724-755` | 16 records of `0x4BC` bytes at `0x4F11DC`, with the same field offsets. **Found** (P03 F6) |
| Machine guns: a 50% chance of full damage per hit; 40 bullet records; bullets live 12 steps for a player and 15 for a computer car; the PC version's fly 25% farther. | `BALANCE_CHANGES.md:88,108`; `docs/VANILLA_PLUS.md:61-62` | A `rand` coin flip per hit; 40 records of `0x38` bytes at `0x4F0910`; life 15 (player) and 20 (computer car). **Found** (P03 F12) |
| Energy attacks, kinds 100-106: freeze, mines, napalm, shield, jump, invisibility, Minion's volley. The weapons-for-health trade gives 3 HP per weapon, at most 30. | `src/vplus/fixes.c:1593-1667,4997-5180` | Dispatch `0x443C75`; kind 107 = none; energy up to 3000; costs 360 (jump, mines), 1200, and 2700 (volley). **Found** (P03 F9, F10) |
| A freeze missile freezes for 300 ticks; Twister's tornado and Mr. Slam's claw hold a car for 60. | `assets/mods/characters/_TEMPLATE/GUIDE.txt:116`; `src/vplus/fixes.c:1563-1575,1631-1632` | The same timers. **Found** (P03 F11) |
| `carApplyDamage` `0x800E5628`(victim id, amount, direction, type, attacker) and weapon hit `0x800DC65C`(hit, kind, sub, amount, direction, shooter); a hit id of 6000 or more is a pedestrian. | `src/profile/feat_hooks.c:138,261` | Car damage `0x4210E4` and weapon hit `0x415D1C`, with the same argument shapes. **Found** (P03 F16) |
| AI-on-AI damage is divided by 4, and a computer car is hurt only while in range of its own target (record `+0x034`). | `src/profile/feat_hooks.c:282`; `src/vplus/fixes.c:3248-3259,3613` | Not searched for (P02) |
| Damage outside `carApplyDamage`: lava takes 3 HP every 61 ticks (`carGroundEffects` `0x800ED128`); burning takes 1 HP every 4 steps, down to 5 HP (`groundFiresUpdate` `0x8010C160`); a computer car's burning wreck stays only while its target is within 4320 (`carWreckUpdate` `0x800E75F4`). | `src/vplus/fixes.c:5640,8418-8422`; `src/profile/feat_hooks.c:733-738` | — |
| Retail bugs: Shadow's special and the remote bomb do extra damage on slanted surfaces; the LA quake keeps its finale's end time in a signed byte; the ricochet bomb can hit its own car; lightning credits the last taser user. | `BALANCE_CHANGES.md:22,112-113`; `docs/VANILLA_PLUS.md:36`; `src/profile/feat_hooks.c:271` | The splash `0x449F10` doubles its 25-point base when the target's wheel rests on a polygon surface (medium). The quake code is identical (`0x41190D`). The ricochet spares its owner only for a time window (medium). Lightning: not searched. (P03 F13-F15) |
| Pickups: 50 slots of 16 bytes at `0x80183F7C`. One respawn timer (`pickupRespawnTick` `0x8010AED0`, period 200). Ids: 401 fire ... 419 lightning, 417 full health, 418 a third of it, 430 turbo; adding 40 makes a pickup that stays on the map. Each pickup gives 2 ammo (remote bomb 1; table `0x8018429C`). | `src/vplus/fixes.c:1352-1360,4812-4824`; `docs/CUSTOM_BATTLE.md:93-96` | — |

## 6. AI

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Personality fields in the stats block: hunt `+0x7C`, hunt_hurt `+0x7E`, attack `+0x80`, attack_hurt `+0x82`, hunt_time `+0x86`, attack_time `+0x88`, flee_time `+0x8A`, retaliate `+0x8E`, pass `+0x90`, patience `+0x24`. | `src/mods/mods.c:175-189` | The same offsets; every car's values are located. **Found** (P01) |
| `aiUpdateMood` `0x800E8A84`. When the mood's time (`+0x12`) runs out on its clock (`+0x10`), the car rolls `rand() % 100` against hunt, then attack, else flee. The chances blend from the full-health to the hurt values. The mood is the byte at `+0x01`. | `src/vplus/fixes.c:5437-5459`; `src/mods/mods.c:175-177` | Inline in `0x422E08` (`0x42332D`-`0x4234A7`): the hunt roll sets 1, the attack roll 2, the flee roll 3. Mood 0 becomes 2 when the target comes within 1200. **Found** (P02 F9) |
| Retaliation budget = armor x retaliate / 100. A hunting car whose budget goes negative attacks. | `src/mods/mods.c:186`; `docs/MODDING.md:50-51` | Stats `+0x8C`, set at `0x4385AE` and lowered by hits at `0x4214D3`. **Found** (P02 F10) |
| Pass (chance to pass a car in the way) and patience (how long a target may pull away before a new plan). | `src/mods/mods.c:187-188` | Pass roll `0x424E22`; patience test `0x424FCA`. **Found** (P02 F11, medium) |
| `aiMovementUpdate` `0x800E8F38` holds two fire timers: (8 - level) x 60 + 180, and + 120. Both are 0 or less on levels 11 and 12, so on Roof Tops a lined-up car fires every frame. | `src/mods/mod_arena.c:272-285`; `src/vplus/secret_routes.c:118-139` | `0x422E08`, with the same timers (`0x423A11`, `0x423CCC`). **Found** (P02 F7, F8) |
| Fire interval `(80 - 4*level) >> difficulty`. | `docs/ARENA_LOADING.md:82` | `(300 - 4*level) >> min(difficulty, 2)` at `0x447B70`. **Differs** (P02 F4, medium confidence: the PS1 base still needs the decomp) |
| Fire chance at weapon block `+0x0A`: "AI strength `3*level`". The first computer car in a Challenge Match gets 100. Stock cars measured 35. | `docs/MODDING.md:49-54`; `docs/ARENA_LOADING.md:83` | A per-car base `+ 3*level + 12*difficulty`. The base is 17 for eight cars, 20 for Mr. Slam, 22 for Warthog and 30 for Roadkill and Shadow; Sweet Tooth, Minion and Dark Tooth get a fixed 80. Then 45 more on levels 5-6 and 15 in mode 2, 100 for the first car in mode 3, at most 100 (`0x4102F4`). **Found** (P02 F5) |
| `aiWeaponFireDecide` `0x80103CA0`. | `src/vplus/fixes.c:5806-5826` | The car fires when its fire chance > `rand() / 328` (a 0-99 roll) inside an aim window (`0x43E6E0`). **Found** (P02 F6) |
| Difficulty: settings `+36`; 0 Easy, 1 Medium, 2 Hard. | `src/ui/options.c:130,538` | `0x624ED0` (settings `+0x28`), copied to `0x502F98` when a match starts. **Found** (P02 F1) |
| (Not in OpenTM2.) | — | Possibly PC-only (OpenTM2 does not describe it; checking needs the decomp): a difficulty percent of 75, 120 or 140 scales every computer car's acceleration, steering and route speed; players get 100 (P02 F3) |
| `aiCarShouldUpdate` `0x8011B7D8`: outside the attract demo a wreck (state 4) never updates; then a "can't be seen" throttle skips cars. | `decomp/patches/0001-port-hooks.patch:113-123`; `docs/HARDENING.md:48` | Inline gate `0x45916F` with the wreck test only. The throttle is **not found**: every live computer car updates every frame (P02 F13, P05 F16) |
| Aimed shots, `weaponFindTargetAhead` / `Behind` `0x80109F94` / `0x8010A2AC`. A target ahead needs y >= 12, y >= abs(x) and y < 8001 (for computer cars also z < 401). Retail AI shots aim at player 1. | `src/vplus/fixes.c:4656-4697` | **Not found** (P02) |
| A "pack director" keeps about three cars hunting and sends the rest away or roaming. | `src/vplus/fixes.c:3469-3470` | **Not found** (P02) |
| Level rules. On New York a car chases straight only with a melee special (`aiShouldChaseDirect` `0x800EBB74`). On New York and Antarctica it brakes within 480 of a section edge (`aiNearSectionEdge` `0x800F02D0`). Other rules key on levels 3 and 8. | `src/vplus/secret_routes.c:69-85`; `docs/ARENA_LOADING.md:88` | `0x4295FC`, `0x42CE2C` and the re-plan `0x427838`: Hong Kong always, New York by difficulty (1/16, 1/8, 1/4), Paris on high ground. **Found** (P02 F12) |
| Route following. `aiFollowRouteTarget` `0x800F7D54` aims at `next[mine][theirs]`, then into `next_section`. `aiPickLinkNode` `0x800F7B00` takes the nearest link (the previous point costs +80 and wins at most 3 times). | `tools/routes/cyburbia.py:258-291`; `tools/routes/roof_tops.py:167-187` | `0x4334C8`, line for line, including Dark Tooth's teleport at point 0. **Found** (P04 F6) |
| Each tick, `weaponTick` refills a computer car's ammo to 1. | `docs/CUSTOM_BATTLE.md:597-598` | The refill loop in `weaponTick` `0x43E6E0`. **Found** (P03 F4) |

OpenTM2 also describes the moods by what the car does: 0 the start (the route ahead of the target), 1 hunt (the only
mood that drives straight at the target), 2 away (the route node farthest from the target, dropping mines), 3 a random
route node (`src/vplus/fixes.c:3468-3473`). The mod's own OPPONENT AI rows act only in settings mode 1 with the mod's
mode byte at 3, and NO ATTACKING and NO DRIVING leave paths open that still fire and steer (P02 F15).

## 7. Levels and arenas

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Level numbers (settings `+0x18`): 1 Los Angeles, 2 Moscow, 3 Paris, 4 Amazonia, 5 New York, 6 Antarctica, 7 Holland, 8 Hong Kong, 9 none, 10 Suicide Swamp, 11 Cyburbia, 12 Roof Tops. Getter `gameGetLevel` `0x80129AF8`. | `src/ui/options.c:494-496`; `docs/ARENA_LOADING.md:40-44` | The same numbers. Level byte `0x624EC7` (settings `+0x1F`); getter `0x474508` (89 callers). **Found** (P02 F1, F2) |
| Load path. `sessionLoadArenaAndCars` `0x8012BAFC` loads the arena's and then the cars' textures, loads the arena model (DMD) to `0x80019C40`, and walks its objects. `arenaSetup` `0x8011995C` is a level switch whose default is Holland. Each case sets the sky colour and the short chase range, then loads the TERRAIN files. | `docs/ARENA_LOADING.md:45-53` | Session loader `0x4753A4` (the arena first, then each player's car, then each computer car's); `arenaSetup` `0x4576A8`, default Holland. **Found** (P04 F2, P06 F4) |
| TERRAIN files: `.PTS` route points (24 bytes each, at most 140), `.GRP` sections (6,036 bytes, at most 35), `.RMP` surfaces (6,300 bytes = 225 x 28). The counts are held in code, not in the files. | `src/mods/mod_arena.c:28-44`; `docs/ARENA_LOADING.md:48-53` | The same file kinds for the same 11 arenas (the PS1 and PC files themselves have not been compared byte for byte). 33 loaders `0x43B4C0`-`0x43CCC0` copy exactly `0xD20`, `0x1794` and `0x189C` bytes. **Found** (P04 F1, F7) |
| Route point: x, y (s32), z (s16), 4 links (s16), 4 lane bytes (-2 quarter speed ... 2 full speed), link count, section. GRP: 35 sections; next point `[35][35]` at `+0x354`, next section at `+0x81D`, links `+0xCE6`, speed table `+0x1281`, section count `+0x1790`; bytes 0-11 undecoded. RMP: 28-byte surfaces (type, size, rotation, four corner heights, origin). | `tools/routes/cyburbia.py:15-16`; `tools/routes/roof_tops_grp.py:5-19,65-70` | Every PTS field, every named GRP field and the RMP fields are read at OpenTM2's offsets; GRP bytes 0-11 are never read directly. **Found** (P04 F8) |
| `worldSectionAt` `0x800EFF34` tests the sections in order at z + 80, with 4.12 fixed-point rotation and three shapes; the first box whose floor is below wins, else the last section. | `tools/routes/roof_tops_grp.py:22-56` | `0x42CBA8`, line for line. **Found** (P04 F5) |
| Start points: 15 route-point ids (s16) at `0x801B2B28`, 15 taken flags at `0x801B2B46`, count at `+0x2D`. Per arena: LA 10, Moscow 10, Paris 11, Amazonia 11, New York 10, Antarctica 15, Holland 15, Hong Kong 14. | `src/vplus/fixes.c:391-392`; `src/mods/mod_arena.c:31`; `docs/CUSTOM_BATTLE.md:82-83` | `0x4FE1B4`, `0x4FE1D2`, count `0x4FE1E1`; Holland's 15 match. Random free start: `0x43289C`. **Found** (P04 F3, P08 F13) |
| Per-level constants live in code: the sky colour (`viewSetBgColor` `0x8015659C`), the short chase range, the fall limit (typically -8000) and death height (80), up to 3 teleporters (`worldWarpsSetup` `0x80115310`, 40-byte records), and a hidden 64 x 64 health spot that works once a match. For each teleporter, the route points a computer car comes out at and heads for (`aiWarpSetExitNode`). | `assets/mods/arenas/_TEMPLATE/GUIDE.txt:53-66,119-132`; `src/mods/mod_arena.c:11,53,296-309,334-356`; `docs/ARENA_LOADING.md:16-17` | All found: sky `0x494D80`; chase byte `0x50C2C4`; fall limits `0x45C248` and `0x45C2A0`; teleporters `0x453FAC` (records `0x502EA0`); the health spot in the player tick `0x4167E1`; the computer cars' teleporter exits in the teleporter tick `0x45450C`. **Found** (P04 F2, F9-F13) |
| Holland reference: 58 route points, 7 sections, 8 surfaces, sky (143, 111, 80), two teleporters landing at height 520, computer-car exits 46 to 9 and 47 to 38, health spot at (-1168, -6200). | `tools/mods/clone_arena.py:17-26` | All equal, including the exits (P04 F10), except the teleporters' landing height: 544. **Differs** (P04 F9) |
| The retail secret-arena routes are unfinished: every point's section byte is 6. Suicide Swamp has 8 points; Cyburbia and Roof Tops have only their start points. | `src/vplus/secret_routes.c:1-6`; `docs/SECRET_ROUTES.md:12-16` | Point counts 8, 10 and 9, as OpenTM2 says. **Found** (P04) |
| Level objects (DMD ids): pickups 401-430, breakables 500-520, effects 650-691, teleporter pads 693-697, HUD icons 1260, radar arrows 1290-1293. Destroying target 510 (Holland's barn) switches off Holland's sections in any arena. | `assets/mods/arenas/_TEMPLATE/GUIDE.txt:36-38`; `docs/ARENA_LOADING.md:93-94` | The model install's object callback `0x44F20C` switches on object ids (P06 F8); whether these level ids pass through it is not traced |
| Arena events are code, not level data: the LA quakes, the Moscow collapse, the Eiffel tower, the Hong Kong trains, the New York and Holland targets. | `assets/mods/arenas/_TEMPLATE/GUIDE.txt:148-150` | A level-event switch (`0x46C87E`) calls event functions, each through a mod wrapper, on LA (`0x4116B0`, the quakes, P03 F14), Moscow, Paris (`0x411FCC`, whose route rewrites `0x4325A8`/`0x4325C8` probably follow the tower's fall), New York and Holland only (P04 F15). Leads: section floors dropped during play, probably Antarctica's collapsing ice (`0x45548E`-`0x455535`); a Hong Kong route patch when Dark Tooth is the first computer car (`0x4325F8`) (P04 F15) |
| King of the Hill spots are OpenTM2's own choice. | `src/vplus/hill_spots.c:1-5` | The game has none (P04) |
| The level model loads at `0x80019C40` with absolute pointers and shares 737,300 bytes with the car models, with no bounds check. | `docs/ARENA_LOADING.md:91`; `src/vplus/fixes.c:1249-1252` | Model buffer very likely 1,200,000 bytes at `0x626018` in the stock exe (x97n uses its 8 MB `.tm2dpc`); texture buffer at `0x74AF98`, very likely 2,800,000 bytes. Both sizes rest on one gap inference, which cannot see the 1,045 operands the mod rewrote. **Found** (P06 F5; medium-high for the sizes) |

The TM2 PC mod already loads its own levels this way (P04 F14). Level 9 and levels 13-20 load `TERRAIN\LAB1.*` to
`LAB9.*` and `LEVELDB\LABn.*` with Holland's sky, chase byte, start list and counts (58, 7, 8), through the mod's
loader (`0xE1A000`, `0xE1A700`). Paris loads `TERRAIN4\PARIS.*` when the mod's mode byte `0xE127C4` is 3 and the
settings mode is 1. This loader is the existing base for prototype levels (N17).

## 8. Rendering

The PS1 GPU draws from an **ordering table** (OT): a list of 4096 depth slots. Each polygon is linked into the slot for
its depth, and the table is drawn from the far end, so near polygons cover far ones ("painter's order"). There is no
depth buffer. The PC draws through Direct3D (HAL device, `IDirect3D2`; layer `0x4B3000`-`0x4B7FFF`; renderer flag
`0xC85008`) or through a software renderer (P07 F1, F6).

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| An OT of 4096 slots, cleared with `ClearOTagR` and drawn with `DrawOTag` from slot 4095 down; slots 4090-4095 hold the sky and backdrops. | `src/vplus/interp.c:473,655`; `src/runtime/gpu.c:322-324` | Two tables of 4096 slots (A `0x510E70`, B `0x518E80`), but a battle uses only A. Direct3D draws slot 4095 to 0, and inside a slot the last primitive added first. The software renderer walks slot 0 up to 4094, each slot in the order added (medium confidence). **Found** (P07 F4-F6) |
| A polygon's slot = its deepest screen z (SZ) >> its mesh entry's shift (`+0x10` of a 32-byte entry). A car spans about 25 slots, so its parts swap order as it turns: the car flicker. | `src/vplus/precise.c:17-21` | Depth key = the polygon's largest z (`0x9F7D58`), with the same entries and shift (emitter `0x48E9B8`). **Found** (P07 F7, F8) |
| Slot mapping: z below 1024 as it is; then `(z-1024)>>2 + 1024`, `(z-4096)>>3 + 1792`, `(z-16384)>>5 + 3328`; at most 4094, which reaches about 40,959 units. | `src/vplus/hud_styles.c:653-656` (the formula); `src/runtime/gpu.c:336-337` (its inverse); `docs/RENDER_PLAN.md:50-51` (the reach) | Slot function `0x48F798`, constant for constant. **Found** (P07 F9) |
| Polygons nearer than 70 (20 in split screen) are cut at screen-space midpoints by `renderNearPolys` `0x80154690`. | `src/vplus/precise.c:1-14`; `docs/RENDER_PLAN.md:61-63` | **Not found**: the PC clips in 3D floating point against z = 0.1 (`0x48F59C`) and drops a polygon whose largest z is 1.0 or less (`0x48F0FF`) (P07 F11) |
| Caps: 280 meshes per view (a full queue drops the player's own car first), 198/200 matrix slots, a `0x17CF0`-byte packet buffer per frame. | `docs/RENDER_PLAN.md:49-51`; `src/vplus/port_config.c:45-53` | The 280 and 198/200 caps: **not found** (P07). The stock packet buffers are two of about `0x30CF0` bytes (inferred from the mod's fallback), and the emitters never check their end (P07 F17) |
| Far clip 4800 world units (`0x80180DAC`); the mirror uses 500; objects have no far test; there is no fog. | `docs/RENDER_PLAN.md:42-54` | 4800 is **not found**. The PC far plane is 300, 500 or 65536 by graphics option (`0x4E82B4`), with a texture distance of 5000, 7500 or 10000 (P07 F16) |
| View-mode table `0x8017EC44`: 9 rows of `0x60` bytes (H at `+0x08`, axis scales {4096, 3690, 3690} at `+0x28`, cull planes at `+0x30` and `+0x48`). Mode 1 has H 228 and side planes at +-35 degrees; mode 4 is the 101 x 30 rear mirror. | `docs/RENDER_PLAN.md:27-31` | The table's words are **not found** (P05 F15) |
| The GTE writes integer screen coordinates; SZ saturates at 65535 (8191 world units). | `docs/RENDER_PLAN.md:52-59` | Floating-point projection `0x48C890`: 1/z per vertex, `sx = x * [0x9F7818] / z + [0x9F7810]`, inside the kit's `0x9F7800` block. **Found** (P07 F12) |
| The PS1 has no depth buffer; OpenTM2 adds a 32-bit 1/w buffer. | `docs/RENDER_PLAN.md:298-303` | Direct3D vertices already carry `sz` = the scaled view z (not mapped to 0-1) and `rhw` = 1/z, but no Z-buffer surface is created and the Z states are off. **Found** (P07 F2, F3, F13) |
| Object pool `csObjectPool` `0x8019A950`: 128 objects of `0x128` bytes (`+0x08` drawn, `+0x80` matrix, `+0xA0` angles, `+0xA8` position); count `0x801810DC`. | `src/vplus/interp.c:19,55-57,176-190` | Not looked for (P08) |
| Effect pools: sprites, 150 of 48 bytes at `0x80185144` (explosions, smoke, sparks, flames; drawn by `0x80110BE4`); impacts 20 x 36; bullets 40; bursts 4 x `0x228`; arcs 5 x 20; a screen flash. When the sprite pool is full, new explosions are skipped. | `src/vplus/interp.c:81-128`; `src/vplus/killcam.c:692-696` | Only the bullets are found (P03 F12); the rest: — |
| Car textures: an arena's VRAM fits 8 (Paris) to 14 (Moscow, Holland) car types, and Dark Tooth's 31 images take about 7 cars' room. `vramUploadClut` writes a whole 256-wide palette row, over other cars' textures. | `docs/CUSTOM_BATTLE.md:121-123,394`; `src/vplus/cars.c:67`; `src/vplus/fixes.c:7153-7159` | — |

## 9. HUD and radar

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Radar records `hudRadars` `0x801837C8`: 2 records of `0x370` bytes (`0x70` + 12 blips x `0x40`); lines from `+0x30`, count `+0x360`, buffer index `+0x36C`. | `src/runtime/rebase_table.h:33`; `src/vplus/fixes.c:6496-6498` | `0x4FAA3C` + radar x `0x370`; count `+0x360`, range `+0x364` = 8000, scale `+0x368`; the buffer index is always 0. **Found** (P05 F6) |
| Blip rule: a car within 400 of the radar owner's height shows every frame, otherwise on 1 frame in 5 (`rand() % 5`). Player 2 is plotted on radar 1 and player 1 on radar 2; computer cars are on radar 1, and on radar 2 only in co-op. | `decomp/files/src/port/port_radar.c:5-8,25-33,50` | The same rule at `0x4587BD` (players) and `0x4593DB` (computer cars). **Found** (P05 F2, F3) |
| `hudRadarPlotCar` `0x800FC928`(type, delta, yaw, radar) draws a 2 x 2 blip from two `LINE_F2` primitives, coloured by car type. | `src/vplus/fixes.c:6494` | Plotter `0x436A40`; colour switch `0x436CB1` (Mr. Slam yellow, Shadow purple, Dark Tooth black). **Found** (P05 F4, F5). OpenTM2 has no PS1 colour table |
| Radar box (17, 38, 5), 73 x 47; frame (37, 150, 36), 79 x 53 at half opacity (from OpenTM2's settings preview). | `src/ui/options.c:7310-7311` | Box (17, 38, 5) exactly. The frame (36, 150, 36) is set up but never sent by the stock draw. **Found** (P05 F7, F8) |
| Visibility bytes: radar `0x80180A6C`, weapon list `0x80180A70`; toggled by keys at car `+0xDA` and `+0xDB`. | `src/vplus/four.c:657,698-702` | `0x4E685E` and `0x4E6860` + player; keys at `+0xD6` and `+0xD7`. **Found** (P05 F9) |
| HUD records `hudPlayerRecords` `0x801828F0` (2 x 1,900 bytes); `HudDraw` `0x800F8370`; `hudMessagePost` `0x800FBBC4`. Messages: "Enemies: 1" to "12", then "Missiles Loaded" (13) and "Homers Loaded" (14). | `src/rebase.json`; `src/overrides.json`; `src/vplus/fixes.c:3386-3387` | Message table `0x4E68AC`, with the same numbers. **Found** (P03 F9) |
| `fontSetColor` `0x80114284`(font, r, g, b) tints text: (36, 150, 36) is the HUD's green, 128 means the font's own colour, and the menus use (255, 161, 0). | `src/vplus/fixes.c:259-261,6039`; `src/vplus/hud_styles.c:208,622` | `0x452D28` is a lone `ret`, so it does nothing. Its 15 callers pass the same colours. **Found** (P05 F18) |
| Fonts: `fontPrint` `0x80113724`. Glyph tables of 77 glyphs x 6 bytes (u, v, w, h, y offset) at `0x8016297C` (fonts 0, 1, 5), `0x80162B4C` (font 6) and `0x80162D58` (shell font 2). Colour = texel x colour / 128. | `src/ui/gamefont.c:3-9`; `src/assets/uibuild.c:448-453` | Per-font colour bytes `0x502818` and a font palette `0x5025F8` (a lead, P05 F19) |
| Health bar: green at 41% or more, yellow at 13% or more, else flashing red. | `src/vplus/rumble.c:162-168` | — |
| Names: car names are 16 letter sprites; target-panel names are 15 letters (A-Z, 0-9, space). | `src/vplus/mod_cars.c:160-167,225-233` | HUD name table `0x4E6870`: 15 pointers by type index. **Found** (P06 F18) |
| Cameras: `viewCarCameraUpdate` `0x80102BE8`; 2 cameras (`viewCameraObjects` `0x80181110`). Views 1-4 and 7 chase the car (7 follows the watched computer car), 5-6 are fixed track cameras. | `decomp/patches/0001-port-hooks.patch:39-68`; `src/vplus/fixes.c:3626-3628`; `docs/CUSTOM_BATTLE.md:128-141` | Camera update `0x43CDC0`; set view `0x4225A0` (view byte `+0x106`); the camera setters ignore an index of 2 or more. In a network game view 4 (the far view) is skipped at `0x43CDF8`. That is stock code by its layout; the freeze is still to be confirmed in game. **Found** (P05 F10-F14) |
| Split screen `viewSplitScreenMode` `0x801809E4`: 0 one view, 1 side by side, 2 top and bottom. It also picks the chase-camera offsets. | `decomp/patches/0001-port-hooks.patch:46-53`; `src/vplus/four.c:369` | `[0x520E90]`; its setter is never called in the stock code (P05 F15) |

## 10. Audio

Terms: the **SPU** is the PS1's sound chip (24 voices, 512 KiB of sound RAM). A **VAB** is Sony's sound-bank file.
**XA** is compressed audio stored in CD sectors, which the PS1 movies use.

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Music is CD audio, played with `CdlPlay` at absolute disc positions. The music mode is level + 1. The secret arenas play another arena's track. The title and menus play TMLOGO (mode 11). The Dark Tooth fight alternates modes 11 and 10 (TMLEVELS) as each song ends; flag `0x80180A05`. The arena tracks are FRWYSUB, DISH, PARIS, LAVA, RFNEW, GLACIER, DNMSWP and HONG. | `src/runtime/cd_audio.c:1-11`; `src/mods/mod_arena.c:287-290`; `src/music/music.c:42-61,251-253` | An MCI CD class at `0xC850BC` makes all 25 `mciSendCommandA` calls. `roundStartMusic` `0x473F60`: track = level + 1, and levels 10, 11, 12 play tracks 8, 2, 6. The title plays 11; the Dark Tooth fight alternates 11 and 10 (flag `0x621181`). **Found** (P09 F1-F5). OpenTM2 does not say which track each secret arena plays on the PS1, so 8, 2, 6 is known only for the PC |
| CD volume bug: the upper clamp is overwritten by the lower one. | `src/ui/options.c:10816-10831` | The same lost clamp in `0x46F9A8` and nine inline copies; volume goes through the Windows mixer. **Found** (P09 F6, F17) |
| SPU RAM holds `UACORE.VAB` (loaded at boot) and the arena's bank, with no room for more. A sound is a program number in a bank. | `src/vplus/mod_sounds.c:3-4`; `src/vplus/fixes.c:37-38` | One bank, `GRY\UA2C.GRY`: at most 70 waves and 2,500,000 bytes of wave data (medium-high confidence). A per-arena bank is **not found** so far (P09 F10) |
| `soundPlay(code, port, pan, volume)` `0x800D3334`; `soundStop` `0x800D3464`; update `0x800D34C0`; flush `0x800D34E8`. | `src/vplus/fixes.c:609,657,1148-1149` | `soundPlay` `0x46F8B0` (code, distance, pan, volume in `EAX`, `EDX`, `EBX`, `ECX`); stop `0x46F918`, update `0x46F94C`, flush `0x46F958`. **Found** (P09 F11) |
| Sound codes: 25 and 26 the male and female death screams, 27 the menus' music loop, 28 cursor, 29 confirm, 57 Mr. Slam's lift, 13 Minion's special. | `src/vplus/fixes.c:609-645`; `src/ui/options.c:323-378,15728` | 25 and 26 by car type (both at volume 99), 27 after the title, 57 in Mr. Slam's claw routine. **Found** (P09 F4, F12, F13) |
| A car's engine is a looping sample whose pitch follows the revs; with more than 11 cars, each engine needs its own voice. Each car type has its own special-weapon sound: `0x3D`, `0x25`, `0x27` ... `0x3B`, 13 for types `0x10`-`0xE0`. | `src/vplus/mod_sounds.c:6-10`; `src/vplus/four.c:191-193`; `src/vplus/fixes.c:1115-1123` | All 14 special-weapon sound codes equal OpenTM2's table. From Hammerhead to Shadow, the special sound is `2*(type>>4) + 33` and the engine `2*(type>>4) + 32`; Sweet Tooth, Minion and Dark Tooth are exceptions. **Found** (P09 F13, F14; the engine at medium confidence) |
| SPU: 24 voices at 44.1 kHz; ADPCM blocks of 16 bytes hold 28 samples. | `third_party/patches/psyz-17-spu-voices.patch:5-18`; `src/mods/mod_wav.c:71-120` | DirectSound with an 11,025 Hz, 16-bit stereo primary buffer; positional volume falls to 0 at distance 2250. **Found** (P09 F9, F16) |
| Movies are STR files (MDEC video plus XA audio): 15 frames a second at double CD speed, 320 x 240, shown in 24-bit mode. Winner movies by car, then `YOUWON.STR`. | `src/runtime/movie.c:14-16`; `docs/RUNTIME.md:86-87`; `src/ui/options.c:9406-9411` | `Movies\*.AVI` through MCI command strings (27 of them); winner table `0x4E81D0`. **Found** (P06 F15, P09 F8) |

The TM2 PC mod is not blank on audio. Its x97n exe already has a WAV loader with its own DirectSound buffer (the WALL
SOUND option), an MCI log, a crash guard in `soundStop`, and a patch around movies (P09 F18).

## 11. CD and files

- **The PS1 disc** needs `.cue` + `.bin`: its movies and music are Mode 2 XA sectors and CD audio tracks, which an
  `.iso` cannot hold (`docs/FIRST_RUN_SETUP.md:9-10`). Each `.DA` music file is an ISO entry that points into an audio
  track (`src/music/music.c:42-61`, `docs/RUNTIME.md:84`).
- **The PC disc** is data only, so an `.iso` holds everything; the installed folder is the one with `TM2.EXE`. The ISO
  names use `_` where the installed files use `-`. OpenTM2 targets PC version 1.0.3 (`docs/FIRST_RUN_SETUP.md:11,22`;
  `src/assets/discfs.c:236`).

| Content | PS1 file | PC file | OpenTM2 source | PC exe |
|---|---|---|---|---|
| Level model and objects | `DMD\<stem>.DMD` | `LEVELDB\<stem>.DPC` | `docs/ARENA_LOADING.md:45-53`; `src/assets/uibuild.c:2010` | Name builder `0x47454C` (P04 F4) |
| Level textures | `TMS\<stem>.TMS` (plus `GLACIER2`, `PARIS2`, `ROOF2`) | `LEVELDB\<stem>.TPC` | `tools/asset_check/hd_audit.c:93-97` | Builder `0x47460C` (P04 F4) |
| Routes, sections, surfaces | `TERRAIN\<stem>.PTS/.GRP/.RMP` | the same | `docs/ARENA_LOADING.md:48-53` | 33 loaders (P04 F1) |
| Car model and textures | `DMD\<code>.DMD`, `TMS\<code>.TMS` | `CARSDB\<code>.DPC`, `.TPC` | `tools/asset_check/hd_audit.c:100-104` | P06 F1 |
| Driver info screens | (in `SCREEN\`) | `BIOS\<code>INFO.TIM`, 640 x 480 | `src/assets/uibuild.c:233-236` | Table `0x4E8024` (P06 F14) |
| Menus | `SCREEN\*.TIM`, 320 x 240 | `SHELLDB1`, `SHELLDB2` (`.TIM`, `.TPC`), `SHELLDB3` (`.PCX`), 640 x 480 | `src/assets/uibuild.c:499-505` | — |
| Sound effects | `UACORE.VAB` and the arena's bank | `GRY\UA2C.GRY` | `src/vplus/mod_sounds.c:3` | P09 F10 |
| Music | CD audio tracks | CD audio tracks | `src/music/music.c:42-61` | P09 F1 |
| Movies | `.STR` | `Movies\*.AVI` | `src/runtime/movie.c` | P06 F15, P09 F8 |

The level stems are FREEWAY, DISH, PARIS, ISLANDS, ROOF, GLACIER, DEN, HKONG, SWAMP, BURB and SROOF (P04 F4). In the
PC exe the TERRAIN stems differ for four arenas: FWY, LAVA, ICE and CYB (P04 F1). OpenTM2 names the PS1's TERRAIN
stems only for Holland (DEN, `tools/mods/clone_arena.py:18`), Cyburbia (CYB, `tools/routes/cyburbia.py:385`) and
Roof Tops (SROOF, `tools/routes/roof_tops.py:312`).

## 12. UI and menus

| Fact (PS1) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| Settings block `0x8016475C`: `+0` mode, `+4` players, `+5` opponents, `+8 + i` player cars, `+0x18` level, `+36` difficulty, `+37` world map, `+38`/`+39` keypad layouts. It holds the game's values only once the title screen has run. | `src/ui/options.c:126-148`; `src/profile/profile_hooks.c:5-12`; `src/vplus/four.c:64-68,106` | `0x624EA8`: `+0` mode, `+1` players, `+2` opponents, `+5`-`+0xC` player cars, `+0xD` opponents' cars, `+0x17` player 1's lives, `+0x1F` level, `+0x21` Dark Tooth flag, `+0x28` difficulty. **Differs** (P02 F1, P06 F10, P08 F10) |
| Modes: 0 attract demo, 1 tournament, 2 co-op tournament, 3 Challenge Match, 4 two players against each other with no computer cars (the game's Deathmatch). | `src/profile/profile_hooks.c:9`; `src/vplus/fixes.c:1869-1871,3366` | The same 0-4 (mode word `0x502FA4`), plus network modes 5 Tournament, 6 Challenge and 7 Endurance. Mode 4's rules survive (death events, result switch, a sound rule), but the stock PC sets up only one local view. **Found** (P08 F7, F11, F16) |
| Shell screens: title `0x8012DF84`, 1 Player `0x8012E908`, 2 Player `0x8012F5F8`, Options `0x80133C08`, car select `0x801307EC`, opponent select `0x80131EEC`, level select `0x8012FD30`, next level `0x801334C0`, pause `0x80129528`, session runner `0x8012BE5C`. | `src/overrides.json`; `src/ui/options.c:10810-10813,13463-13486` | Front-end scene loop `0x46A5FC` (P07 F15); match result switch on settings `+0` at `0x475F25` (P08 F9) |
| The title goes to the attract demo after 2020 idle VBlanks. | `src/ui/options.c:10806-10807` | The demo is mode 0 with 1 player and 4 computer cars (P08 F11) |
| Passwords: six base-5 symbols. Level = `((code>>1)&7)+1`, car = `((code>>4)&15)-4` (cars 0-11 only), bit 9 is the Dark Tooth flag, and bits 10-13 are a check, `(car+1)*(level-1) % 13`. | `src/ui/options.c:1431-1449` | Encoder `0x4777A0`, the exact inverse. **Found** (P06 F20) |
| Difficulty rules: Easy ends the tournament after level 4; a password for level 5 or later on Easy plays Medium; the endings are earned on Medium and Hard. | `docs/OPTIONS.md:41-49`; `src/ui/options.c:13005-13008` | A message box says OK changes Easy to Medium (`0x46EDF4`), but no write to the byte follows it. Level 4 on Easy loads `STOP.TIM`. (P02 F1) |
| Tournament: the 8 arenas in order, Minion after Amazonia, Dark Tooth last; 3 lives (one fewer per player past 2), 1 for computer cars. `tournamentOpponentCount` `0x8012AFE8` takes the players off a level's cars (Moscow: 5 alone, 4 in co-op). | `src/profile/battle.c:309`; `src/profile/battle.h:173-176`; `src/vplus/four.c:55-67` | `0x474E0C`. In x97n every level reports 12 cars; the stock values were among 6, 7, 8, 9 and 12. Lives at settings `+0x17`. **Found** (P06 F13, P08 F10, F12) |
| Controls: the 43-row table `0x80162F64` binds actions per layout (applied by `0x801206F4`). Actions: `0x16` steer right, `0x17` left, `0x18` accelerate, `0x19` brake, `0x1A`/`0x1B` forward/reverse, `0x1C` tight turn, `0x1D` turbo, `0x1E` machine gun, `0x1F` special, `0x20`/`0x21` weapon cycle. Four layouts. | `src/controls/bindings.c:3-58` | The strings "InputKeyboardMap" and "InputJoystickMap", one map each (P08 F16) |
| End screens: the winner-movie table `0x801648C4` (12 bytes per car: name, frames, wide) and the CAR INFO pictures `0x80164868`; co-op shows `COWIN.TIM`. | `src/vplus/mod_cars.c:240-248`; `src/profile/profile_hooks.c:5-11` | `0x4E81D0` (`Movies\MONSTERT.AVI` ...) and `0x4E8024` (`BIOS\HHINFO.TIM` ...). **Found** (P06 F14, F15) |
| `carIsSelectable` `0x8012CC10`: the car is unlocked, allowed by the game type, and not already taken. | `src/ui/options.c:6803-6806` | `0x47766C`. **Found** (P06 F11) |

## 13. Multiplayer

**Rollback** netcode lets each machine run ahead with a guess of the other players' inputs, then re-run the last
steps when a guess was wrong.

| Fact | OpenTM2 source | 1997 PC exe |
|---|---|---|
| The PS1 game: two local players in split screen, 2 human records, at most 11 cars (2 + 9), 9 opponent cards. | `docs/CUSTOM_BATTLE.md:82-84`; `src/vplus/cars.h:23-24` | 8 player records, one per DirectPlay player; one local view in the stock exe. **Found** (P08 F1, F16) |
| OpenTM2's 4 local players: 28 of the 29 arrays of `rebase.json` are doubled, the view-mode table grows from 9 to 16 rows, and the 3 limit immediates are raised. `hudOrderTables` is not moved yet. | `src/rebase.json`; `tools/recomp/rebase.py:28-33`; `tools/recomp/rebase_arrays.tsv:4,7,29` | 13 view-index guards (`cmp reg, 2`), a per-view draw loop up to `[0xA0413C]`, two cameras, and room for two in every per-view array: 4-player split screen is hard. The TM2 PC mod already has a local two-player mode that uses view 1 and the second slot of every per-view array, with its own player-2 keys (`0xE19800`) (P08 F16) |
| OpenTM2's 16 cars (decomp build): car-pair table rows of 64, larger effect pools (400 sprites, 16 arcs), texture banks for more car types. | `src/main.c:308-311`; `src/runtime/runtime.h:146`; `src/vplus/interp.c:81-108`; `src/vplus/four.c:163-187` | 15 car slots (`0x457428`); the 8 car objects hold only the players; x97n has room for 16 computer records. "Hard but bounded" (P06 F9, P08) |
| OpenTM2 online: rollback on a UDP star. The host relays inputs for up to 16 machines and 16 players at 20 steps a second, and a state hash is compared every 8th step. | `src/net/session.h:6-26`; `src/net/rollback.c:183-246`; [subsystems/12-netcode.md](subsystems/12-netcode.md) | DirectPlay: a session for 8 players with the host-migration (`DPSESSION_MIGRATEHOST`) and keep-alive flags. Network matches have no computer cars; a leaving player's car gets HP -1. On `DPSYS_HOST` the new host sets its host flag and resets the per-player tables: a stock starting point for host migration (roadmap item F1), though whether a stock match survives a host change is untested. The TM2 PC mod hooks this path and `DPSYS_SESSIONLOST` for its HOST LEFT handling. **Found** (P08 F14, F15) |
| Online rules: no pause; Minion's volley and invisibility are never allowed; one draw distance (Farthest) for everyone. | `src/net/game_tm2.c:241`; `docs/ONLINE_PLAN.md:140-142`; `src/vplus/fixes.c:1450-1460` | — |
| OpenTM2's match types: kinds Challenge, Co-op Tournament, Survival and Versus; modes Last Car Standing, Deathmatch (respawns; most kills wins), Juggernaut, Gun Game, Hunted and King of the Hill. Retail has only mode 4. | `src/net/ranked.h:18-19`; `src/profile/battle.h:10`; `src/vplus/fixes.c:5182-5191` | Kills are credited from the victim's stats `+7`, as on the PS1. The TM2 PC mod already has a respawn option (hook `0x458758` -> `0xE16DC0`), a kill feed and per-player lives. Respawn modes, Juggernaut, King of the Hill and teams look practical (P08) |

## 14. The 1997 PC version as OpenTM2 understands it

OpenTM2 reads the 1997 PC version only for art: its first-run builder makes menu pictures and a table of sharper arena
textures from it. It never reads the PC exe. See [subsystems/07-assets-disc-uibuild.md](subsystems/07-assets-disc-uibuild.md)
and [subsystems/17-windows-release-binary.md](subsystems/17-windows-release-binary.md).

| Fact (PC files) | OpenTM2 source | 1997 PC exe |
|---|---|---|
| `.TPC` (texture pack): a 16-byte header, which OpenTM2 does not decode, then back-to-back {u32 size; TIM} entries from offset `0x10`. There is no key table (the PS1 `TXSP` pack has one). | `tools/art/santa.py:31-43`; `src/assets/uibuild.c:2024-2027` | The loader checks the magic "TCPM" and version `0x43`, and reads a texture count at `+0xC` (`0x496FD8`). **Found** (P06 F7) |
| `.TPC` colours are `0RRRRRGGGGGBBBBB` (red high), the reverse of the PS1's `SBBBBBGGGGGRRRRR`. The PC's stand-alone `.TIM` files keep the PS1 order. Many TPC images set TIM flag bit 4 (meaning unknown). | `tools/disc/tim.py:3-14`; `tools/art/santa.py:46-47` | — |
| `.DPC` (model): PS1-style model nodes whose pointers are absolute for base `0x80019C40` and are relocated at install. Mesh nodes are 44 bytes, with the primitive pointer at `+0x0C`. | `src/assets/uibuild.c:2008-2014,2044-2068`; `tools/art/santa.py:75-101` | Magic "DCPM", version `0x43`, the PS1 "DXSP" header layout; the install `0x4502B0` rebases each pointer in place from the header's base. **Found** (P06 F6) |
| Texture sizes: most PC arena textures equal the PS1's; 108 are the same picture at twice the size (HKONG 39, PARIS 31, FREEWAY 11, ROOF 7, SWAMP 7, GLACIER 6, DEN 3, ISLANDS 2, DISH 1, BURB 1). No car texture is sharper. The pack orders differ, so match images by content. | `docs/FIRST_RUN_SETUP.md:76-84`; `src/assets/hd_picks.h` | — |
| PC-only content: the Santa pedestrian in Antarctica (object 516, instance 2; `GLACIER.TPC` images 296-298), `CARCARDS`, and `HONGKONG.TPC` (388 images, no PS1 twin by name). | `tools/art/santa.py:1-10`; `src/profile/feat_hooks.c:608`; `docs/FIRST_RUN_SETUP.md:48-50` | — |
| Screens: the menus are 640 x 480, and most share one glass background (`SHELLDB2\GLASS2.TIM` is the clean glass). Level-select cards are `SHELLDB3\SC-*.PCX`, 344 x 260, 24-bit; `NETMAIN.PCX` is the network screen. `CARSEL.TPC` holds 64 x 128 portraits and `LEVELSEL.TPC` 512 x 256 arena pictures. | `src/assets/uibuild.c:229-230,274-282,499-505`; `tools/art/ui_assets.py:399-404`; `tools/art/net_background.py:39-47` | — |
| OpenTM2 never reads `TM2.EXE` (a folder marker only), `SINTAB.DAT`, the PC audio and movies, or the car `.DPC` files. | `src/assets/uibuild.c:216-2089`; `tools/asset_check/hd_audit.c:93-105` | The pilots read the exe directly instead |

## 15. Doubtful or conflicting facts

| Topic | What the sources say | Best reading |
|---|---|---|
| Pickup respawn | "200 frames: about 7 seconds" (`src/ui/options.c:1561`, `docs/CUSTOM_BATTLE.md:47`) against a period of 200 divided by 20 steps a second (`src/vplus/fixes.c:1424-1430`) and "every 10 s" (`BALANCE_CHANGES.md`, retail baseline) | 200 steps = 10 seconds |
| Mood 3 | "a random route node" (`src/vplus/fixes.c:3468-3473`) against "flee (state 3)" (`src/vplus/fixes.c:5437-5440`) | It is rolled as flee (P02 F9); "random node" describes how the car then drives |
| Frame pacing | "frames alternated 3 and 2 VBlanks, about 22 a second" (`docs/RECOMP_INVENTORY.md:100-102`) against "3 VBlanks, 20 a second; the earlier note was a measurement error" (`docs/RUNTIME.md:78`) | 20 steps a second |
| Fire-interval base | 80 (`docs/ARENA_LOADING.md:82`) against 300 in the PC exe (P02 F4, medium confidence) | Open: needs the decomp's `D/round_reset.c:74` |
| Holland teleporter landing height | 520 (`tools/mods/clone_arena.py:24`) against 544 in the PC exe (P04 F9) | Open: needs a PS1 memory read |
| Start-point count | 15 for every arena in OpenTM2's mod loader (`src/mods/mod_arena.c:254`) against 10-15 per arena (`docs/CUSTOM_BATTLE.md:82-83`; PC count bytes 8-15, P04 F3) | Per arena |
| Radar frame colour | (37, 150, 36) in the settings preview (`src/ui/options.c:7310`) against (36, 150, 36) in the PC exe and in OpenTM2's HUD green (`src/vplus/fixes.c:6039`) | (36, 150, 36) |
| Human HP width | a 16-bit write in a network test poke (`src/net/rb_state.c:135`) against 32-bit signed reads (`src/vplus/rumble.c:124`) | s32; the PC mood code also reads the health as a dword (P02 F9) |

## 16. Cross-referencing to the 1997 PC exe

**Method, in short.** Collect what OpenTM2 knows: offsets, constants, formulas, strings and table shapes. Find anchors
in the PC exe: strings, runs of known immediates, arithmetic shapes, struct offsets, the test kit's known addresses,
and the base-relocation table as an exact index of references. Prove each match from the instructions. Account for the
mod's hooks, which move original instructions into its own sections. Then confirm in game with read-only memory reads.
The details, the tools and the address map are in [rosetta/README.md](rosetta/README.md).

**What the pilots proved.** Nine pilots (2026-12-05 and 06) made about 140 numbered findings in pilots 02-09, plus pilot
01's 24-field table. All are static and all come from the x97n exe. One caveat applies throughout: the mod rewrote
1,045 absolute operands in place to point into its own sections, so the stock addresses and sizes of the tables it
moved can only be read from a stock exe (P06).

- **Data inside a block transfers.** The stats block (23 of 24 fields), the weapon block, the projectile fields, the
  radar record, the AI record's mood fields, the TERRAIN formats and limits, the start list, the car-pair table layout,
  the slot formula and the password code all match. A few fields move by 4 bytes (acceleration, health).
- **Whole records and global blocks do not.** The player record is `0x898` bytes against `0x814`, the computer record
  `0x880` against `0x854`. The stats block sits at `+0x138` / `+0x4EC` against `+0x14C` / `+0x4FC`. The settings block
  has another layout (difficulty at `+0x28` against `+36`).
- **Identities and numbers transfer.** Type codes, car numbers, level numbers, weapon ids, energy kinds, projectile
  types, sound codes, event numbers and delays, car ids and the random generator are the same.
- **Rules transfer, mostly line for line:** the mood roll, the level rules, the route walk, the section lookup, the
  radar blip rule, the round end and three retail bugs.
- **Units and constants need a check.** Special recharge counts 60 Hz ticks (3 times OpenTM2's number). Projectile
  life, bullet life and the gun cooldown count PC frames, whose length follows the frame rate. The fire-interval base
  reads 300, not 80 (medium confidence). The Holland teleporter height is 544, not 520.
- **Some PS1 code is absent or replaced on the PC:** the AI's "can't be seen" throttle, near-polygon subdivision, the
  render caps, the view-mode table, the font colour call, the STR movies and, in stock, split screen. No per-arena
  sound bank has been found either, but that search is still open (P09 F10).
- **Some things are PC-only:** network modes 5-7, DirectPlay, Direct3D, the far-plane options, MCI music and
  DirectSound mixing. The difficulty percent may be PC-only too: OpenTM2 does not describe it, and checking needs the
  decomp (P02 F3).
- **The test kit's addresses are now mostly explained:**
  - `0x5030A8`: the player records; `0x50378C`: car 0's x position; `0x503088`: the per-slot model object pointers;
  - `0x50C2B0`: the computer-car count; `0xE2110C`: the computer records (x97n);
  - `0x520E94`: the in-match flag; `0x58A944`: the tick total;
  - `0xC85008`: the Direct3D flag; `0x9F7800`: the projection block;
  - `0x510DC4`: a game-state word that must be 0 for the mod's world update to run.
  - `0x510DB0` and `0x510DAC` are not yet tied to a game structure.

**Next high-value targets that no pilot has covered**, ranked by value to the roadmap:

| # | Target | Why it matters | Start from (OpenTM2, PS1) | Start from (PC exe) |
|---|---|---|---|---|
| 1 | Effect sprites: fire, smoke, explosions, screen flash | N6-N10 (fire glow, SMOKE rows, trails, car fire) and the explosion colours in unknown slots | `fxSprites`: 150 x 48 bytes at `0x80185144` (frame `+10`, below 0 = free; position `+20`; follow `+1`) (`src/vplus/interp.c:81-95`). Drawer `0x80110BE4`: 8-byte frames (u, v, w, h, tpage, clut), half size `w*scale*h1/z >> 3` clamped to 512, textured quads (`decomp/patches/0001-port-hooks.patch:392-436`). Impacts 20 x 36 at `0x80184E74`, bursts 4 x `0x228` at `0x801A3E70`, screen flash at `0x80181DF8` with timer `0x80180A60`. A full pool skips new explosions (`src/vplus/killcam.c:692-696`) | A 48-byte stride (`0x30`) with a bound of 150 (`cmp reg, 0x96`) or an end offset of `0x1C20`; `sar 3` and a 512 (`0x200`) clamp. These are weak anchors: the PC's record sizes often differ from the PS1's (projectiles `0x4BC` against 980 bytes, bullets `0x38` against 60), and the PC projects in floating point (P07 F12). Also: textured-quad packets in the dispatcher `0x4B67D0` (P07 F14); `.bss` neighbours such as the bullet pool `0x4F0910` and projectile pool `0x4F11DC` (P03); the mod's own FIRE SPRITES colour hooks |
| 2 | Damage rules beyond the per-shot numbers | N13 and F2 (difficulty), N14 metrics, N16, computer cars fighting each other | AI-on-AI ÷ 4 in `carApplyDamage` `0x800E5628` (`src/profile/feat_hooks.c:282`); hurt only in range of its own target, record `+0x034` (`src/vplus/fixes.c:3248-3259,3613`); lava 3 HP per 61 ticks in `0x800ED128` (`fixes.c:5640`); burning in `0x8010C160` (`feat_hooks.c:733-738`); wreck range 4320 in `0x800E75F4` (`fixes.c:8418-8422`) | Car damage `0x4210E4` and its budget write `0x4214D3` (P02 F10, P03 F16); a `sar 2` on an AI-to-AI path; immediates 61 (`0x3D`) beside 3, 4320 (`0x10E0`), 5; try computer record `+0x34` (the record's first fields kept their PS1 offsets in P02 F9) |
| 3 | The game object pool | N14 (the scripted driver reads positions every frame) and name tags | `csObjectPool` `0x8019A950`, 128 x `0x128` (`+0x08` drawn, `+0x10` camera parent, `+0x80` matrix, `+0xA0` angles, `+0xA8` position), count `0x801810DC` (`src/vplus/interp.c:19,55-57,176-190`); `csSphereVisible` `0x80149344` sets a visible flag at `+292` (`docs/RENDER_PLAN.md:45-46,124`) | The per-slot object pointers `0x503088` (a kit address, P06 F9) and slot objects `0x503048` (P08 F3); the scene walk `0x4A0E20` and its depth cull `0x4A043C` (P05 F17); a `0x128` stride with a bound of 128 (`0x80`) or `0x9400` (a weak anchor: the PC's records often changed size, e.g. car records `0x898`/`0x880` against `0x814`/`0x854`) |
| 4 | Pickups and their respawn | N14, N17 (prototype levels need pickups), Deathmatch-style match types | 50 slots x 16 bytes at `0x80183F7C`, objects `0x8018F6BC`, `pickupRespawnTick` `0x8010AED0`, period word `0x80180AE8` (200), `pickupApply` `0x8010AFC8`, ammo table `0x8018429C` (`src/vplus/fixes.c:1352-1360,4812-4824`; `docs/CUSTOM_BATTLE.md:93-96`) | The model install's object callback `0x44F20C` and its id switch `0x44F86D` (P06 F8), a likely place for ids 401-430 (`0x191`-`0x1AE`); the pickup fire `0x444004` and the bay of 24 at weapon block `+0x24` (P03); a period of 200 (or 600 in ticks) |
| 5 | Field of view and projection | Widescreen inside the game for 32:9 play, instead of wrapper scaling | The view-mode rows (H 228, axis scales {4096, 3690, 3690}, side planes +-35 degrees) and the Hor+ rule α = atan(k x halfW / H): 16:9 mode-1 planes (-+2991, 2799) (`docs/RENDER_PLAN.md:27-31,176-182`); objects are culled against the side, top and bottom planes, with no far test (`:45-46`) | The scale `[0x9F7818]`/`[0x9F781C]` and centre `[0x9F7810]`/`[0x9F7814]` of the projection `0x48C890` (P07 F12), inside the kit's `0x9F7800` block, and their writers; the clipper's side planes in `0x48F59C` (P07 F11); the viewport set-up `0x4B5E50` (P07 F3) |
| 6 | Level events and destructibles | N14 (the bot on LA), N15 level guides, N18 level study | `eiffelTowerStartFall` `0x800D6710`, `worldWarpStart` `0x8011566C` (`src/vplus/fixes.c:2806-2813`); target state `0x80124384`(kind, instance, 2 = killed) (`src/profile/feat_hooks.c:597-601`); LA quake records `0x801AB438` and the Eiffel flag `0x801AB810` (`feat_hooks.c:671-703`); breakables 500-520 and the barn 510 (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:36-38`) | The level-event switch `0x46C87E` (P04 F15); LA events `0x4116B0` with records at `0x4F0420` (P03 F14); the leads of P04 F15: Paris route rewrites `0x4325A8`/`0x4325C8`, Antarctica's ice (the section floors dropped at `0x45548E`-`0x455535`), Dark Tooth's Hong Kong route patch `0x4325F8`, Hong Kong's section rules `0x42C3E0`, `0x45C2B4`, `0x45C300`, the Holland flag `0x502F7C`; the object callback `0x44F20C` |
| 7 | HUD layout and fonts | D2 (HUD text colour on the menus), N1 (TEXT bundle) | Glyph tables (77 x 6 bytes) at `0x8016297C`, `0x80162B4C`, `0x80162D58` (`src/assets/uibuild.c:448-453`); `fontPrint` `0x80113724` (`src/ui/gamefont.c:3-9`); health-bar thresholds 41% and 13% (`src/vplus/rumble.c:162-168`); `hudPlayerRecords` 2 x 1,900 bytes (`src/rebase.json`) | The empty `fontSetColor` `0x452D28` and its 15 callers (P05 F18); per-font colour bytes `0x502818` and palette `0x5025F8` (P05 F19); the message table `0x4E68AC` (P03 F9); HUD names `0x4E6870` (P06 F18); compares with 41 and 13 |
| 8 | Controls and input mapping | N14's scripted driver; the mod's local two-player keys | The 43-row binding table `0x80162F64`, layout apply `0x801206F4`, bind `0x80150F70`, commit `0x80150FC0`, actions `0x16`-`0x21` (`src/controls/bindings.c:3-58`) | The strings "InputKeyboardMap" and "InputJoystickMap" (P08 F16); `DirectInputCreateA` (P07); the car's key bytes (radar `+0xD6`, list `+0xD7`, view `+0xD3`/`+0xD4`; P05 F9, F12); the mod's player-2 key table `0xE19800` (P08) |
| 9 | Car texture budget | D9, D10 and F6 (new cars) | VRAM car-type room per arena (`docs/CUSTOM_BATTLE.md:121-123`; `src/vplus/cars.c:67`); `vramUploadClut` and `vramTexSlots` `0x80181034` (`src/vplus/fixes.c:7153-7159`); the "Relocatable..." message (`src/runtime/bios.c:21-35`) | The texture install `0x496FD8` and its running count (P06 F7); the mod's extra loader's cap of `0x7F0` textures (P06 F23) |

**Open leads from the pilots** (looked for, not yet settled):

| Lead | Pilot | Where to start |
|---|---|---|
| Recheck every finding on a stock 1997 exe | all | Run each pilot's scripts on a stock exe and diff ([rosetta/README.md](rosetta/README.md)) |
| AI aimed shots (the homing cone) | P02 | The readers of the target table `0xE200F4`: `0x45AFD5`, `0x45B00F`, `0x45C66B` |
| The pack director | P02 | Writes to mood byte `+0x01` (a noisy search) |
| Raising Easy to Medium on the PC | P02 | The message at `0x46EDF4`; the settings copies `0x477B90` and `0x477E48` |
| How many computer cars fit (the stock record count; per-car tables the mod did not move) | P06, P08 | Loops bounded by `[0x50C2B0]` or `[0x624EAA]`; a memory read in a match |
| What the car-pair tables hold | P08 | The 35 references in `0x459BEE`-`0x45C21D` |
| The respawn reset in Endurance (mode 7) | P08 | The host's start-point re-deal after a death (F7) |
| Whether network players share a seed | P05 | The three `srand` sites and the stock netcode |
| The GRP header, RMP heights and the "extra" value | P04 | `0x42C098` |
| Stats fields `+0x02`, `+0x0E`, `+0x2A`, `+0x34`, `+0x5E`, `+0x6A`, `+0x6E`, `+0xDA`-`+0xE0` | P01, P03 | The decomp's `CAR_STATS.md` ([handoffs](handoffs/README.md), H01) |
| The power missile's 15, the burn time, the unread special cases (Grasshopper, Thumper, Twister, Mr. Slam) | P03 | `0x415D1C` and `0x4210E4` (the power missile); the burning flag set at `0x4128BE`; the cases `0x44111A`, `0x4418B2`, `0x441CD1`, `0x4421A6` |
| Where the HUD is drawn in a match | P07 | `0x41321C`, `0x45052C`, `0x489D20` |
| A per-arena sound bank | P09 | `audio_grydump.py` on a real `GRY\UA2C.GRY` |

Credit: the facts in the OpenTM2 columns are from OpenTM2 v1.1.11 by Tokatta007 (MIT). No game files or game-derived
data dumps are reproduced here; values are quoted only where a patch or a check needs them.
