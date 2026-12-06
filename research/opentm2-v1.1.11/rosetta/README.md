# The PS1-to-PC "Rosetta stone"

**OpenTM2 and the TM2-Decomp document the PlayStation version of Twisted Metal 2 in great detail. The TM2 PC mod
patches the 1997 Windows version. This folder records how that PlayStation knowledge is found again in the PC exe,
one verified fact at a time.**

Nine pilots tested it on the mod's own exe, by static disassembly only. The result is clear: **the 1997 PC exe is the
PlayStation game's code, recompiled.** The car stats, the computer drivers and the difficulty, the weapons, the level
and route files, the radar, the draw order, the car slots, the match rules and the sound code all sit in the PC exe
with the PlayStation's data layouts and constants. Code addresses never carry over, and whole records are laid out
differently, so every fact still has to be found again in the PC exe. The pilots show how.

## Pilots

| # | Topic | Status | Main result |
|---|---|---|---|
| 01 | [Car stats](01-car-stats.md) | done (firsthand, 2026-12-05) | Same stats-block layout, values and car type codes as the PS1: 23 of 24 documented fields; acceleration is at `+0xA8` instead of `+0xAC`. Every car's computer-driver personality fields located. |
| 02 | [AI and difficulty](02-ai-and-difficulty.md) | done, verified (16 findings: 11 confirmed, 5 corrected) | The difficulty setting, the level getter, the fire-interval and fire-chance formulas, the mood roll and the AI update gate. A speed and handling percentage per difficulty (75/120/140) that OpenTM2 does not document. The mod's OPPONENT AI rows. |
| 03 | [Weapons and specials](03-weapons-and-specials.md) | done, verified (18 findings: 12 confirmed, 6 corrected) | The weapon block, damage per shot, special recharges and the projectile pool match the PS1. PC timers count 60 Hz ticks, 3 per PS1 frame. Three of four retail bugs are present. |
| 04 | [Levels and routes](04-levels-and-routes.md) | done, verified (15 findings: 12 confirmed, 3 corrected) | The same `TERRAIN` route, section and surface files, loaders, limits and route walk; Holland matches value for value. The mod's lab levels already load their own `TERRAIN` files. A reader script for the files. |
| 05 | [Radar, camera views and HUD text](05-radar-views-hud.md) | done, verified (19 findings: 17 confirmed, 2 corrected) | The radar's plot rule, records and per-car colour switch (N5). The stock camera code skips the far view's update in a network game (F4, to test). The HUD text-colour function is empty. |
| 06 | [Car slots and car files](06-car-slots-and-car-files.md) | done, verified (25 findings: 18 confirmed, 7 corrected) | The same 15 car numbers, `CARSDB` loading and model install as the PS1. The mod already adds cars on a base car (car numbers 15-63). A true 16th car type would touch 15 or more tables and switches. |
| 07 | [Draw order, flicker and depth](07-draw-order-and-depth.md) | done, verified (17 findings: 13 confirmed, 4 corrected) | The PS1's ordering tables and slot formula, so car flicker (D11) has the same cause. Near polygons are clipped in 3D, not cut (D1). Every Direct3D vertex already carries depth, but no Z-buffer is made. |
| 08 | [Players, cars and match rules](08-players-cars-and-match-rules.md) | done, verified (16 findings: 12 confirmed, 4 corrected) | 8 player records and separate computer-car records; 15 car slots; the PS1's round rules; DirectPlay opened for 8 players with host migration on. New match types look practical; 16 cars and 4-player split screen are hard. |
| 09 | [Audio and music](09-audio-and-music.md) | done, verified (18 findings: 15 confirmed, 3 corrected) | Music is CD audio chosen by the PS1's rules; effects come from one sound bank through the PS1's sound calls. Music from files and separate volumes look practical. |

Each pilot doc has the same shape: a verdict; what was examined; the findings, each with an address, a disassembly
excerpt and a confidence; what was not found; what it means for the roadmap; next steps. An independent agent
re-derived every finding of pilots 02-09 from the exe; none was refuted, and 34 were corrected in detail.

## What carries over, and what does not

- **Data layouts inside blocks carry over.** The car stats block, the weapon block, the radar records, the route
  points, the section tables, the start list and the teleporter records have the PlayStation's field offsets
  (pilots 01-05, 08).
- **Whole records do not.** A PS1 human car record is `0x814` bytes with its stats block at `+0x14C`; the PC's
  player car object is `0x898` bytes with it at `+0x138`. A PS1 computer car record is `0x854` bytes with the stats
  at `+0x4FC`; the PC's is `0x880` bytes with them at `+0x4EC` (pilots 01, 02, 06, 08).
- **Constants carry over; check each timer's unit.** Damage, ranges, limits and formulas keep their numbers. Timer
  units are mixed. The special recharge counts 60 Hz ticks on the PC, three per PlayStation step, so it is 3 times
  OpenTM2's number (pilot 03). The AI mood times and the freeze already count ticks and keep their numbers, and shot
  and bullet lives count frames ([GAME_KNOWLEDGE](../GAME_KNOWLEDGE.md), section 2). The fire interval's base is the
  one open exception: 300 on the PC against OpenTM2's 80 (pilot 02, to settle with the decomp).
- **Per-car numbers are immediates in code.** The car stats and the specials are written by per-car compare trees,
  not read from tables, so every value has a known patch point (pilots 01, 03).
- **Some PlayStation machinery is gone.** The PC clips near polygons in 3D instead of cutting them, has no 280-entry
  render cap and no 4800 far value, and has no camera-view table; its AI gate has no "can't be seen" test
  (pilots 02, 05, 07).
- **The x97n exe is not stock.** The mod moved arrays (computer cars to `0xE2110C`, models to `.tm2dpc`) and
  rewrote about 1,045 operands in place. Every "stock" value read from it must be rechecked on a stock 1997 exe.

## Method

1. **Read what OpenTM2 knows.** Collect field offsets, constants, formulas, strings and table shapes from the source
   (`src/mods/`, `src/vplus/`, `docs/`, `tools/routes/`). OpenTM2 quotes PS1 addresses (`0x800xxxxx`) and decomp files
   (`D/<file>.c`); the decomp itself has to be attached separately ([H01](../handoffs/H01-decomp-and-psyz-survey.md)).
2. **Find anchors in the PC exe.**
   - Strings, such as the `TERRAIN\...` and `CARSDB\...` file names.
   - Immediates and runs of known values, such as the car stats or the radar box colour.
   - Arithmetic shapes, such as `(base - 4*level) >> difficulty`.
   - Struct offsets, such as reads of car `+0x138 + field`.
   - Import thunks, such as every call through `mciSendCommandA`.
   - Addresses the mod's test kit already knows (below).
3. **Prove each match** with the exact instructions. Watcom passes arguments in `EAX`, `EDX`, `EBX` and `ECX`, emits a
   `switch` as a tree of compares or a jump table, and reuses registers that hold a known constant.
4. **Mind the mod's patches.** The x97n exe has added sections (`.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code`
   `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000`) and hooks that jump into them, such as
   `0x438547 -> 0xE11700`. A hooked site's original instructions are in the mod's code.
5. **Have the claim re-derived independently,** then confirm it in game with the scripted test kit: read memory at
   the located addresses. Never write, except the documented debug bytes.
6. **Record the result** in the address map below. Note which exe it was found in, and recheck it on a stock 1997
   exe.

The scripts are in [`tools/`](tools/). They are static helpers that never run the exe.

## Address map

These are PC exe addresses in the x97n test-kit exe (`TM2_V148x97n_windowed.exe`, MD5
`c4128b3ae5cd3172788f9174036a1f13`), found by static disassembly and not yet checked in game. The original code
layout is kept in that exe, so code addresses should hold for the stock exe; data the mod moved is marked. The pilot
docs hold the evidence for every row.

### Car stats (pilot 01)

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| Car stats function | Car stats block filled per car type (decomp `CAR_STATS.md`, cited in `src/mods/mods.c:137`) | `0x43846C` (type code in `BX`, block in `EDX`/`ECX`); callers `0x437F22`, `0x43B2E1` | high | [01](01-car-stats.md) |
| Car type codes | `0x10` Sweet Tooth ... `0xE0` Minion (`src/mods/mods.c:229-230`) | The same codes; `0x20` Hammerhead, `0x60` Grasshopper, `0xA0` Twister, `0xC0` Mr. Slam, `0xF0` Dark Tooth | high | [01](01-car-stats.md) |
| Per-car stats | 13 car-stat fields and 10 AI fields with offsets (`src/mods/mods.c:140-189`) | The same offsets except acceleration (`+0xA8`); cases per car from `0x4385E7` (Sweet Tooth) to `0x43925A` (Dark Tooth); Roadkill and the default use `0x439FA8` | high | [01](01-car-stats.md) |
| Stats block in the car | "A player gets 20 more" HP (`src/mods/mods.c:147`) | Player car object: stats block at `+0x138`, armor at `+0x172`, `+20` added at `0x437F27`; computer car record: stats block at `+0x4EC` | high | [01](01-car-stats.md), [06](06-car-slots-and-car-files.md) |
| Car object layout | OpenTM2 puts the stats block of a PS1 human car record at `+0x14C` and of a computer car record at `+0x4FC` (`src/vplus/fixes.c:3628`, `:3760`, which copies `0xE8` bytes of stats from human `+0x14C` to computer-car `+0x4FC`) | The PC player car object has it at `+0x138` and the computer car record at `+0x4EC`: the block's inside matches, but whole-record offsets differ and must be found again | high | [01](01-car-stats.md), [06](06-car-slots-and-car-files.md) |
| Rollover threshold | Track width; Mr. Grimm 159, Sweet Tooth 44 (`src/mods/mods.c:156-157`) | `+0x3E` = track width, `x3` for Mr. Grimm, `x2/3` for Sweet Tooth | high | [01](01-car-stats.md) |

### AI and difficulty (pilot 02)

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| Difficulty and level | Settings `0x8016475C`: difficulty `+36` (0-2), level `+0x18`, mode `+0` (`src/profile/profile_hooks.c:8-10`) | Settings `0x624EA8`: difficulty `0x624ED0` (`+0x28`), level `0x624EC7` (`+0x1F`), mode `+0`; level getter `0x474508`, mode getter `0x474500` | high | [02](02-ai-and-difficulty.md) F1, F2 |
| Difficulty performance (N13, F2) | No PS1 table documented (`src/ui/options.c:538`) | setDifficulty `0x45B370` stores `0x502F98` and writes 75/120/140 % to every computer car's stats `+0x76`/`+0x78` via `0x43A93C`; players get 100 | high (new; not in OpenTM2) | [02](02-ai-and-difficulty.md) F3 |
| Fire interval | `(80 - 4*level) >> diff` (`docs/ARENA_LOADING.md:82`) | `0x447B70` stores `(300 - 4*level) >> min(diff, 2)` in `0x4FFED8`; same shape, different base (open until the decomp is read) | medium | [02](02-ai-and-difficulty.md) F4 |
| Fire chance | Weapons block `+0x0A`; "AI strength `3*level`" (`docs/MODDING.md:51-53`) | `0x4102F4` writes record `+0x83E`: `17 + 3*level + 12*difficulty` for eight of the 15 cars (the other seven have other bases) | high | [02](02-ai-and-difficulty.md) F5 |
| Fire decision | `aiWeaponFireDecide` `0x80103CA0` (`src/vplus/fixes.c:5806-5823`) | Fire roll in weaponTick `0x43E6E0` (`0x43E7AE`-`0x43E8BF`) | high | [02](02-ai-and-difficulty.md) F6 |
| Fire timers | `(8 - level) * 60 + 180` and `+ 120` (`src/mods/mod_arena.c:272-276`) | `0x423A11` (`+0xB4`) and `0x423CCC` (`+0x78`), counter record `+0x86A` | high | [02](02-ai-and-difficulty.md) F7 |
| AI movement update | `aiMovementUpdate` `0x800E8F38` (`src/vplus/secret_routes.c:118-139`) | `0x422E08`, called per car from the AI loop `0x458470` (call at `0x4591B2`, now through the mod's wrapper) | high | [02](02-ai-and-difficulty.md) F8 |
| Mood roll | `aiUpdateMood` `0x800E8A84`: mood `+0x01`, clock `+0x10`, time `+0x12` (`src/vplus/fixes.c:5437-5459`) | Inline at `0x42332D`-`0x4234A7` in `0x422E08`, same offsets | high | [02](02-ai-and-difficulty.md) F9 |
| Retaliate, pass, patience | `src/mods/mods.c:186-188` | Retaliation budget stats `+0x8C` = armor x retaliate / 100 (`0x4385AE`); pass roll `0x424E22`; patience test `0x424FCA` | high (retaliate), medium (pass, patience) | [02](02-ai-and-difficulty.md) F10, F11 |
| Level rules | New York chase rule, the 480 section-edge rule (`src/vplus/secret_routes.c:69-71`) | `0x4295FC`, `0x42CE2C`, `0x427838` | high (levels 5, 6), medium (3, 8) | [02](02-ai-and-difficulty.md) F12 |
| Computer car record | AI records `0x854` bytes: stats `+0x4FC`, weapons `+0x808`, position `+0x73C` (`src/vplus/cars.h:23-38`) | `0x880` bytes from `0xE2110C`: stats `+0x4EC`, weapons `+0x834`, position `+0x728`; targets `0xE200F4`; `aiGetTargetCar` `0x45AFC8` | high | [02](02-ai-and-difficulty.md) F14 |
| OPPONENT AI rows (N4) | (the mod's own feature) | Flags `0x12923B1`-`0x12923BB`, `0x12923F8`; 24 wrappers `0xE178B9`-`0xE17AF4`; predicate `0xE1769A` | high (code) | [02](02-ai-and-difficulty.md) F15 |

### Weapons and specials (pilot 03)

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| Time base | The game logic steps at 20 frames a second (`docs/RUNTIME.md:78`) | Tick function `0x4931D4` returns `[0x4E8300]`, the 60 Hz ticks per frame (60 / frame rate); some timers count these ticks, others count frames | high | [03](03-weapons-and-specials.md) F1 |
| Weapon block | `+0` infinite, `+0x0B` most specials, `+0x0D` selected, `+0x0E` ammo, `+0x2C` frames per special (`src/vplus/fixes.c:1559`) | Block init `0x43807C`; player block at car `+0x848`, computer at record `+0x834` | high | [03](03-weapons-and-specials.md) F2 |
| Special recharge and most held | 360 (Sweet Tooth) to 1600 (Thumper) frames (`assets/mods/characters/_TEMPLATE/GUIDE.txt:106-107`) | Per-car compare tree `0x438119`-`0x43831B`: recharge in ticks (3 x OpenTM2's frames) | high | [03](03-weapons-and-specials.md) F3 |
| Pickup weapon damage | Fire missile 7, homing 10, freeze 7 (`docs/VANILLA_PLUS.md:56`) | Pickup fire `0x444004` | high | [03](03-weapons-and-specials.md) F5 |
| Projectiles | 16 records; type `+0x02`, damage `+0x0A`, shooter `+0x42` (`src/profile/feat_hooks.c:24-27`) | Pool of 16 x `0x4BC` bytes at `0x4F11DC`; 13 spawn functions `0x413F4C`-`0x4146F8` | high | [03](03-weapons-and-specials.md) F6 |
| Specials damage | Most damage on one car per driver (`src/profile/battle.h:92-93`) | Special-fire cases in weaponFireSelected `0x4401FC` | high | [03](03-weapons-and-specials.md) F7 |
| Machine guns | 50 % chance of full damage per bullet; a player's bullet lives 12 frames (`docs/VANILLA_PLUS.md:61-62`) | Bullet spawn `0x412DC4` (40 x `0x38` at `0x4F0910`); gun fire `0x443C9C`; a player's bullet lives 15 frames on the PC (`0x413169`) | high | [03](03-weapons-and-specials.md) F12 |
| Retail bugs | Slope splash, LA quake finale, ricochet hitting its owner (`docs/VANILLA_PLUS.md`, `BALANCE_CHANGES.md`) | Splash `0x449F10`; quake finale bug `0x41190D`-`0x41194B`; ricochet owner checks `0x44AF7B`, `0x44B9A9` | high (quake), medium (splash, ricochet) | [03](03-weapons-and-specials.md) F13-F15 |
| Weapon hit and car damage | `sub_800DC65C` and `sub_800E5628` (`src/profile/feat_hooks.c:138,193`) | Weapon hit `0x415D1C`; car damage `0x4210E4` | high | [03](03-weapons-and-specials.md) F16 |
| Gun muzzle offsets | (pilot 01's unknown stats fields) | Stats `+0xD4`, `+0xD6`, `+0xD8` = machine-gun muzzle x, y, z (gun fire `0x443E1E`-`0x443E68`) | medium | [03](03-weapons-and-specials.md) F18 |

### Levels, routes and TERRAIN files (pilot 04)

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| Route/section/surface files | `TERRAIN\X.PTS`, `X.GRP` (6036 bytes), `X.RMP` (6300 bytes) per arena (`docs/ARENA_LOADING.md:48-53`) | The strings `TERRAIN\<stem>.RMP/.GRP/.PTS` for 11 stems (FWY, DISH, ICE, LAVA, PARIS, HKONG, ROOF, DEN, SWAMP, CYB, SROOF) at file offsets `0xC2240`-`0xC2470` | high (strings) | [04](04-levels-and-routes.md) |
| TERRAIN loaders | Each arena loads `TERRAIN\X.PTS`, `X.GRP` (6036 bytes) and `X.RMP` (6300 bytes); counts held in code (`docs/ARENA_LOADING.md:49-53`) | 33 loaders `0x43B4C0`-`0x43CCC0` (11 stems x 3); buffers PTS `0x4FE1E4`, GRP `0x4FCA18`, RMP `0x4FB17C`; counts `0x4FE1B0`, `0x4FE1AC`, `0x4FB174` | high | [04](04-levels-and-routes.md) F1 |
| Level switch | `arenaSetup` switches to per-arena loaders, default Holland (`docs/ARENA_LOADING.md`) | `0x4576A8` (`AL` = level; table `0x457678`); Holland's case `0x45795C` is the default; sky colour via `viewSetBgColor` `0x494D80` | high | [04](04-levels-and-routes.md) F2 |
| Start list | 15 route points, 15 used bytes, then the count (`src/mods/mod_arena.c:31`) | `0x4FE1B4` (s16[15]), `0x4FE1D2` (u8[15]), count `0x4FE1E1` | high | [04](04-levels-and-routes.md) F3, [08](08-players-cars-and-match-rules.md) F13 |
| Level file names | PS1 `TMS\<stem>.TMS` = PC `LEVELDB\<stem>.TPC` (`tools/asset_check/hd_audit.c`) | `.DPC` name builder `0x47454C`, `.TPC` builder `0x47460C`; level names `0x474B8C`, `0x474C1C` | high | [04](04-levels-and-routes.md) F4 |
| Section lookup | `worldSectionAt`, replicated by OpenTM2 (`tools/routes/roof_tops_grp.py:22-56`) | `0x42CBA8` (`EAX` x, `EDX` y, `EBX` z), the same arithmetic line for line | high | [04](04-levels-and-routes.md) F5 |
| Route walk | `aiFollowRouteTarget` with `aiPickLinkNode` (`tools/routes/cyburbia.py:258-291`) | `0x4334C8` (10 callers) contains the walk OpenTM2 simulates | high | [04](04-levels-and-routes.md) F6 |
| Limits | 140 route points, 35 sections, 225 surfaces, 15 starts, 3 teleporters, 4 links (`src/mods/mod_arena.c:12-14,29-38`) | The same sizes in the PC copies and layouts (no run-time checks found) | high (sizes) | [04](04-levels-and-routes.md) F7 |
| File formats | PTS, GRP and RMP fields (`tools/routes/roof_tops_grp.py:5-19,57-70`) | A read site in the PC exe for each field; reader script `tools/terrain_dump.py` (untested on real files) | high (PTS, GRP), medium (RMP) | [04](04-levels-and-routes.md) F8 |
| Teleporters | `worldWarpsSetup(level)`: 3 records of 40 bytes (`src/mods/mod_arena.c:11,38,334-356`) | `0x453FAC`, records `0x502EA0`; `worldWarpStart` `0x4543F8`; AI exits in the teleporter tick `0x45450C` | high | [04](04-levels-and-routes.md) F9, F10 |
| Hidden health spot, fall heights, chase range | (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:61-66`; `src/mods/mod_arena.c:14,37,296-309`) | Health spot in the human car tick `0x4167E1`-`0x4168E1` (table `0x415ED0`); fall heights `0x45C248`, `0x45C2A0`; short chase range byte `0x50C2C4` | high | [04](04-levels-and-routes.md) F11-F13 |
| The mod's lab levels (N17) | A mod arena plays as a spare level number with Holland's rules (`src/mods/mod_arena.c:1-11`) | Lab levels (level 9 and 13-20) at `0xE1A700`, loader `0xE1A000`: they load `TERRAIN\LABn.*` through a copy of Holland's loader, so a lab route must have exactly 58 route points and 8 surfaces (fixed in the mod's code) | high (code) | [04](04-levels-and-routes.md) F14 |

### Radar, camera views and HUD text (pilot 05)

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| Radar plot rule | A car within 400 of the radar owner's height shows every frame, otherwise when `rand() % 5 == 0` (`decomp/files/src/port/port_radar.c:5-8,25-33`) | In the world update `0x458470`: `0x4587BD`-`0x4588E3` (players), `0x4593DB`-`0x4594E9` (computer cars) | high | [05](05-radar-views-hud.md) F2, F3 |
| Radar plotter | `hudRadarPlotCar` `0x800FC928`, a 2x2 blip from two lines (`src/vplus/fixes.c:6494`) | `0x436A40`; the mod hooks `0x436AD1` and `0x436BCC` | high | [05](05-radar-views-hud.md) F4 |
| Radar colours (N5) | The blip colour depends on the car type (`src/vplus/fixes.c:6494-6496`) | Per-type switch of RGB immediates `0x436CB1`-`0x436F4A` | high (PC table) | [05](05-radar-views-hud.md) F5 |
| Radar records | `hudRadars` `0x801837C8`, 2 records of `0x370` (`src/runtime/rebase_table.h:33,64`) | `0x4FAA3C + radar * 0x370` | high | [05](05-radar-views-hud.md) F6 |
| Radar box and frame colours | Box (17, 38, 5), frame (37, 150, 36) (`src/ui/options.c:7310-7311`) | Set at radar init `0x4367F4`; box (17, 38, 5), frame (36, 150, 36), but the stock draw `0x4361D4` never sends the frame | high (box), medium (frame) | [05](05-radar-views-hud.md) F7, F8 |
| Camera update and the far view online (F4) | `viewCarCameraUpdate` `0x80102BE8` switches on the view (`decomp/patches/0001-port-hooks.patch:40-61`) | `0x43CDC0`, view jump table `0x43CDA0`; the view-4 case `0x43CDF8` calls the network-game test and skips the update in a network game | high (code); the freeze cause is a hypothesis to test on two PCs | [05](05-radar-views-hud.md) F13 |
| Network-game flag | (no PS1 counterpart) | `0x4632B0` returns `[0x50F9A8 + 0x18]`, set after `DirectPlayCreate` | high | [05](05-radar-views-hud.md) F14 |
| Set a car's view | `carSetViewMode` `0x800E7380` (`src/vplus/fixes.c:2706`) | `0x4225A0` (car in `EAX`, view in `DL`) | high | [05](05-radar-views-hud.md) F10 |
| Random numbers | The game's `rand()` `0x80138888` (`src/vplus/four.c:830`) | `rand` `0x4899C2`, `srand` `0x4899E6`, seeded from the clock at `0x457574`, `0x457780`, `0x457C99`; 418 call sites | high | [05](05-radar-views-hud.md) F1 |
| HUD text colour (D2) | `fontSetColor(font, r, g, b)` `0x80114284` tints HUD text (`src/vplus/fixes.c:6039`) | `0x452D28` is an empty `ret` | high | [05](05-radar-views-hud.md) F18 |
| AI update gate | `aiCarShouldUpdate` `0x8011B7D8` has a "can't be seen" throttle (`src/vplus/fixes.c:4656-4662`) | Inline gate `0x45916F`-`0x45918C` in the AI loop, with no camera test | high | [05](05-radar-views-hud.md) F16, [02](02-ai-and-difficulty.md) |

### Car slots and car files (pilot 06)

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| Car file names | One `CARSDB\<code>.TPC` per car (`tools/asset_check/hd_audit.c:100-104`) | Code strings `0x4E22BB`-`0x4E22E5`; names built as `CARSDB\<code>.DPC/.TPC` | high | [06](06-car-slots-and-car-files.md) F1 |
| Car number to type | `carIndexToType` `0x8012B044` (`src/vplus/fixes.c:1170`) | Switch `0x474E70` (table `0x474E34`), inlined at `0x475B9D` and `0x475C4C` | high | [06](06-car-slots-and-car-files.md) F2 |
| Car-number switches | (PC layout) | 11 switches stop at `cmp 0xE` (15 car numbers), for example `0x474938` (DPC name) and `0x474D68` (display name) | high | [06](06-car-slots-and-car-files.md) F3 |
| Session loader | `sessionLoadArenaAndCars` `0x8012BAFC` (`src/vplus/fixes.c:1249-1252`) | `0x4753A4` (`EAX` = settings block `0x624EA8`) | high | [06](06-car-slots-and-car-files.md) F4 |
| Model buffer | The PS1 area is 737,300 bytes from `0x80019C40` (`src/vplus/fixes.c:1250-1251`) | Stock very likely `0x626018` (1,200,000 bytes); the mod moved it to its 8 MB `.tm2dpc` at `0x12D0000` (hook `0x4753B5`) | medium-high (stock), high (x97n) | [06](06-car-slots-and-car-files.md) F5 |
| Model and texture install | `assetInstallImage` `0x80120EF4` checks "DXSP" (`src/vplus/fixes.c:1337-1345`) | Model install `0x4502B0` ("DCPM", version `0x43`, relocated in place); texture install `0x496FD8` ("TCPM") | high | [06](06-car-slots-and-car-files.md) F6, F7 |
| Loaded-model table | (PC layout) | Type words `0x503028`, objects `0x503048`, count `[0x503084]`, at most 15 | high | [06](06-car-slots-and-car-files.md) F8 |
| Settings block | PS1 settings: humans `+4`, opponents `+5`, cars from `+8`, level `+24` (`src/ui/options.c:6810`) | `0x624EA8`: mode `+0`, humans `+1`, opponents `+2`, player cars from `+5`, computer cars from `+0xD`, level `+0x1F` (`0x624EC7`), Dark Tooth flag `+0x21` | high (`+1`, `+2`, `+5`, `+0xD`, `+0x1F`) | [06](06-car-slots-and-car-files.md) F10, [08](08-players-cars-and-match-rules.md) F10 |
| Car select checks | `carIsSelectable` `0x8012CC10` (`src/ui/options.c:6803-6806`) | `0x47766C` (entry hooked by the mod) | high | [06](06-car-slots-and-car-files.md) F11 |
| CAR INFO pictures and endings | `carBioPictureFiles` `0x80164868`; winner movies `0x801648C4` (`src/vplus/mod_cars.c:240,248`) | Picture table `0x4E8024` (14 pointers); movie table `0x4E81D0` (14 entries of 12 bytes) | high | [06](06-car-slots-and-car-files.md) F14, F15 |
| HUD car names | (PC layout) | `0x4E6870`: 15 pointers by type index | high | [06](06-car-slots-and-car-files.md) F18 |
| The mod's extra cars (D9, F6) | OpenTM2 hangs each new car on a base car (`src/vplus/mod_cars.c:1-4`) | The mod's 64-byte records at `0xE1B000 + 64 * car` for car numbers 15-63 (16 filled in), remapped to a base type; extra model loader `0x12A3500` | high | [06](06-car-slots-and-car-files.md) F22, F23 |

### Draw order, flicker and depth (pilot 07)

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| Ordering tables | 4096 slots, drawn from the last (`src/vplus/interp.c:473,655`) | Table structs `0x510E70` and `0x518E80` (a battle uses only the first); ClearOTagR `0x496718`; addPrim `0x4966CC` (last added is drawn first); DrawOTag `0x49681C` | high | [07](07-draw-order-and-depth.md) F4-F6 |
| Model emitter and slot (D11) | Emitter `0x800CDC54`; the slot is the deepest SZ >> the entry's shift (`src/vplus/precise.c:17-19`) | Emitter `0x48E9B8`; depth key `0x9F7D58`; slot function `0x48F798`, the same piecewise formula | high | [07](07-draw-order-and-depth.md) F7-F10 |
| Near polygons (D1) | Cut at screen-space midpoints when otz < 70 (`docs/RENDER_PLAN.md:61-63`) | Not carried over: the clipper `0x48F59C` clips in 3D floats against a near plane at z = 0.1 | high | [07](07-draw-order-and-depth.md) F11 |
| Per-vertex depth | OpenTM2 adds a depth buffer (`docs/RENDER_PLAN.md:298-303`) | Direct3D vertex fill `0x4914FA`-`0x49162F` writes `sz` = view z and `rhw` = 1/z; no Z-buffer surface is created; Z states `0xC84F94`-`0xC84F9C` are off | high | [07](07-draw-order-and-depth.md) F2, F3, F13 |
| Far clip | 4800 world units (`docs/RENDER_PLAN.md:42-44`) | Not carried over: the PC far value `0x4E82B4` is set by the graphics options (300, 500 or 65536) | medium | [07](07-draw-order-and-depth.md) F16 |

### Players, cars and match rules (pilot 08)

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| Player car objects | Human records `0x80187B10`, 2 x `0x814` (`src/runtime/rebase_table.h:16,47`) | 8 records of `0x898` bytes at `0x5030A8` (record n: `0x45AFBC`), count `0x5075E0`; stats block at `+0x138` | high | [08](08-players-cars-and-match-rules.md) F1 |
| Computer car records | AI records `0x80188B5C`, 9 x `0x854` (`src/vplus/cars.h:1-38`) | `0x880`-byte records, moved by the mod to `0xE2110C` (its range check allows 16), count `0x50C2B0`; stats block at `+0x4EC`; stock very likely 9 | high (x97n), medium (stock 9) | [08](08-players-cars-and-match-rules.md) F2 |
| Car slots | A 15-slot car list (`src/main.c:308-311`) | Slot objects `0x503048[15]`, kind `0x502FDC[15]`, record index `0x502FEC[15]` | high | [08](08-players-cars-and-match-rules.md) F3 |
| Car destroyed and round end | `carDestroyed` = `sub_8011BE10(record, human)` (`src/profile/feat_hooks.c:474`); a player's death schedules event 1 after 420 (`src/vplus/fixes.c:1869-1871,2426`) | `0x45A39C`; round-end events queued through `0x46CA68` after 420 ticks (210 after Dark Tooth) | high | [08](08-players-cars-and-match-rules.md) F6, F7 |
| Round won | `roundIsWon` when no computer car is left (`src/vplus/fixes.c:8142-8145`) | Recount into `0x50C2B4`; won test `0x45979F`-`0x459804`; won flag `0x502F94` | high | [08](08-players-cars-and-match-rules.md) F8 |
| Start points | 15 start ids then 15 taken flags (`src/vplus/fixes.c:391-392`) | `0x4FE1B4` and `0x4FE1D2`; random free start `0x43289C` | high | [08](08-players-cars-and-match-rules.md) F13 |
| DirectPlay session | (no PS1 counterpart) | Host `Open` `0x4AA690`-`0x4AA735`: 8 players, host migration flag set; system messages `0x464088` | high | [08](08-players-cars-and-match-rules.md) F14, F15 |
| Views | Two cameras, `viewCameraObjects` `0x80181110`; OpenTM2 moves 29 per-player arrays to make room for 4 (`src/runtime/rebase_table.h:25,46-77`) | The renderer's view functions `0x494610`-`0x494E9B` refuse view indexes above 1 in 13 places | high | [08](08-players-cars-and-match-rules.md) F16 |

### Audio and music (pilot 09)

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| CD music | `roundStartMusic(level)`: "the music mode is level + 1"; the secret arenas play another arena's track (`src/mods/mod_arena.c:287`, `src/music/music.c:51`) | CD class `0xC850BC` (all 25 `mciSendCommandA` calls); track choice `0x473F60` at match start | high | [09](09-audio-and-music.md) F1, F3 |
| Music volume | (the PS1-style volume setters exist in the PC exe but nothing calls them) | CD volume `0xC85098`, applied with `auxSetVolume` through `0x4B8F48` | high | [09](09-audio-and-music.md) F6 |
| Sound bank | `UACORE.VAB` from boot plus the arena's bank; a sound is a program number (`src/vplus/mod_sounds.c:3`, `src/vplus/fixes.c:37-38`) | One bank `GRY\UA2C.GRY`, loader `0x4BB1F0` (70 waves, 2,500,000 bytes at most) | medium-high | [09](09-audio-and-music.md) F10 |
| Sound playback | `soundPlay(code, port, pan, volume)` `0x800D3334`, `soundStop` `0x800D3464` (`src/vplus/fixes.c:609,657`) | `soundPlay` `0x46F8B0` (code, distance, pan, volume); `soundStop` `0x46F918` | high | [09](09-audio-and-music.md) F11 |
| DirectSound | (no PS1 counterpart) | DirectSound object `0xC850EC`, set-up `0x4B94F4`; distance cut-off 2250 (`0xC85040`) | high | [09](09-audio-and-music.md) F9, F16 |

### Addresses the test kit already used

The test kit's `lib.ps1` reads these. The pilots found what several of them are:

| Address | What it is | Source |
|---|---|---|
| `0x510DC4`, `0x510DB0`, `0x510DAC` | Menu and game-state words (`0x510DC4` gates the world update in the mod's wrapper `0xE12E30`) | [05](05-radar-views-hud.md) |
| `0x5030A8` (`$CAR`) | The 8 player car objects, `0x898` bytes each | [08](08-players-cars-and-match-rules.md) F1 |
| `0x50378C` | Player car 0's position | [05](05-radar-views-hud.md) |
| `0x503088` | The players' model object pointers, 8 dwords ending at `0x5030A8` | [06](06-car-slots-and-car-files.md), [08](08-players-cars-and-match-rules.md) |
| `0x50C2B0` | The computer-car count | [02](02-ai-and-difficulty.md) F14, [08](08-players-cars-and-match-rules.md) F2 |
| `0xE2110C` | The computer car records (moved by the mod) | [08](08-players-cars-and-match-rules.md) F2 |
| `0xC85008` | The renderer flag | [07](07-draw-order-and-depth.md) F1 |
| `0x9F7800` | Projection globals (the x scale is `0x9F7818`) | [07](07-draw-order-and-depth.md) F12 |
| `0x520E94`, `0x58A944` | The in-match flag, and the match clock that adds each frame's ticks (set by the match loop `0x46C6FC`) | [08](08-players-cars-and-match-rules.md) F9 |

The mod's own variables are at `0x12xxxxx`.

### Spot checks by the session lead

The session lead re-disassembled these headline findings independently and confirmed them: the level getter
`0x474508`, the fire interval `0x447B70`, the difficulty setter `0x45B370` (75/120/140), the camera-view jump table
`0x43CDA0` with the network-game skip at `0x43CDF8`, and the stats hook's two ranges at `0xE11700` (player car
`ECX - 0x138`, computer car `ECX - 0x4EC`).

## Rules

- **Record facts only:** addresses, offsets, values and short instruction excerpts. Never commit the exe, game files
  or memory dumps.
- **Credit OpenTM2** ("from OpenTM2 by Tokatta007, MIT") when its decoded formats or code are quoted or ported.
- **Mark every entry** with the exe it was found in. Mark an entry "verified in game" only after a scripted-kit check.
