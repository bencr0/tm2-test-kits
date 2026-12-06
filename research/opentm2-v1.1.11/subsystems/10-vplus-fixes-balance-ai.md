# Vanilla Plus: fixes, balance and computer-car AI hooks (OpenTM2 v1.1.11 subsystem notes)

> Scope: every switchable Vanilla Plus change, the always-on host fixes, the balance bit words passed to the decomp-built game C, car capacity and stat knowledge, and every computer-car (AI) hook. Files: `src/vplus/fixes.c`, `src/vplus/vplus.c`, `src/vplus/vplus.h`, `src/vplus/port_config.c`, `src/vplus/cars.c`, `src/vplus/cars.h`, `src/vplus/mod_cars.c`, `docs/VANILLA_PLUS.md`, `BALANCE_CHANGES.md` (supporting reads are listed under Files).

## Summary

Vanilla Plus is OpenTM2's registry of 52 changes to the PS1 game (USA SCUS-94306), 51 of them switchable: `VP_CAMERA_WALLS` is retired, never on and not in the options (`src/vplus/vplus.h:15-82`, `src/vplus/vplus.c:42-153`, `:170`). There are two presets: Vanilla Plus, the default, which turns on all but three changes, and Original, which turns them all off. Online play forces every balance rule on (`src/vplus/vplus.c:175-189`, `src/vplus/vplus.c:305-307`). The work is split between two layers:
- host wraps of game functions (56 of the 85 `vp_` hooks are in `fixes.c`);
- rules inside the decomp-built game C, which the host only switches through three bit words (`src/vplus/four.c:205-219`).

The code behind most balance bits is in the decomp sources, an empty submodule here, so those rules are visible only as descriptions and retail numbers. For the TM2 PC mod the main value is AI knowledge:
- a per-car AI personality in the stats block;
- a fire chance per car;
- a 3-step difficulty byte;
- fire cooldowns that scale with the level: (8 − level)·60 + 180 and + 120 frames.

The code also documents hidden retail behaviour:
- computer cars take damage only while in range of their own target;
- their ammo is refilled every tick;
- hits between computer cars are quartered;
- their aimed shots steer at player 1;
- about three cars hunt at once.

All addresses are PS1 RAM: the knowledge carries over to the TM2 PC mod, the code does not.

## Files

| File | Lines | Role |
|---|---|---|
| `src/vplus/fixes.c` | 8,523 | Host wraps: bug fixes, car select, battle modes, lives, teams, AI moods/targets/respawn, pickups, radar, recolours, test traces |
| `src/vplus/vplus.c` | 367 | Change table, presets, INI, online override, the three bit words |
| `src/vplus/vplus.h` | 131 | Categories, 52 change ids, `VpChange`, API |
| `src/vplus/port_config.c` | 202 | `portConfig` and capacity symbols for the decomp variant (mesh/packet caps, rollback, stack guard) |
| `src/vplus/cars.c` / `cars.h` | 84 / 38 | 16 slots, AI max 9 (12), room and VRAM car types per level, record sizes |
| `src/vplus/mod_cars.c` | 577 | Mod cars: memory, car/special profiles, load groups, car select models |
| `docs/VANILLA_PLUS.md` | 93 | Presets, hook notes per change, bit table (partly stale) |
| `BALANCE_CHANGES.md` | 176 | Balance log with retail before/after numbers |
| Supporting, outside the slice | various | `src/vplus/secret_routes.c`, `src/overrides.json`, `src/mods/mods.c:140-203`, `src/mods/mod_arena.c:272-285`, `src/profile/feat_hooks.c:261-283`, `decomp/files/src/port/port_ai.c`, `docs/MODDING.md:49-54`, `assets/mods/characters/_TEMPLATE/GUIDE.txt:81-163`, `src/ui/options.c` |

## How it works

**Hooks.** `src/overrides.json` lists 155 replaced functions by retail address. An entry `"wrap:vp_X"` keeps the original as `F_xxxxxxxx_orig`. Each hook runs the game's code and adds its change only when the switch is on (`src/vplus/fixes.c:1-3`). Arguments arrive in `c->r[4..7]`, with a fifth read from the stack (`src/profile/feat_hooks.c:264`). Hooks access guest RAM with `mem_r*`/`mem_w*`, map retail addresses through `GA()`, and call game functions with `guest_call()`. Of the 85 `vp_` hooks, 56 are in `fixes.c`, 6 in `secret_routes.c`, 20 in `four.c` and 3 elsewhere.

**Two layers.** Rules too invasive to wrap live in the decomp C (the hybrid build with `-DTM2_PORT_HOOKS`). The host builds three bit words:
- `vp_balance_word` (`src/vplus/vplus.c:290-314`), written to `portBalance`;
- `vp_balance_word2` (`src/vplus/vplus.c:317-340`), written to `portBalance2`;
- `vp_visual_word` (`src/vplus/vplus.c:355-367`), written to `portVisual`.

They are written at match load, and only if `port_sym()` finds the symbol (`src/vplus/four.c:205-219`). The C latches the balance words at round start and reads `portVisual` live (`src/vplus/vplus.c:289`, `src/vplus/vplus.c:343`). From that guard, a build without the symbols would leave the balance switches inert; I inferred this and did not test it. This archive's overlay (`decomp/patches/0001-port-hooks.patch`, 486 lines) mentions `portBalance` only once, for bit 30. The code that reads the other bits is absent.

**Registry.** `vp_on(id)` is checked at every use (`src/vplus/vplus.c:180-189`).
- Online, `vp_on` itself only makes the kill cam follow the host (`src/vplus/vplus.c:184`). The forced rule set comes from callers that also test `vp_online_rules()`: the balance words and hooks such as `bal_held_shield` and `glacier_fire` (`src/vplus/vplus.c:306-308`, `src/vplus/fixes.c:361`, `src/vplus/fixes.c:1574`). `vp_online_rules()` is true in a netplay match or an online replay (`src/vplus/vplus.c:175-179`).
- `duplicate_cars` needs a build with car groups (`src/vplus/cars.c:74-79`).
- Settings live in `tm2pc.ini [vanilla_plus]`: on/1/true and off/0/false; an old on/off for a multi-value key maps to its Vanilla Plus value (`src/vplus/vplus.c:207-285`).
- Command-line options: `--preset original|vanilla_plus`, `--settings FILE`.
- Off in the Vanilla Plus preset: `health_heart`, `photo_rewind` and the retired `camera_walls` (`src/vplus/vplus.c:81`, `src/vplus/vplus.c:90`, `src/vplus/vplus.c:128`, `src/vplus/vplus.c:170`).

**Determinism.** The game runs 20 steps a second. Hooks never use the host's `rand()`. The mood override and the give-up rule use only positions, HP and counters (`src/vplus/fixes.c:2112-2117`, `src/vplus/fixes.c:5437-5442`). Port state is registered with the kill cam and rollback (`src/vplus/fixes.c:8317-8351`). The C's precise (subpixel) path is off online, because peers with different Wobble settings went out of sync (`src/vplus/port_config.c:115-123`).

**Balance bits** (`src/vplus/vplus.c:290-340`). pB = `portBalance`, pB2 = `portBalance2`. pB bit 25 is unused.

| Bits | Rule | Key |
|---|---|---|
| pB 0 / 1 / 2 | missile swap / no wasted shield / permanent mines | bal_missiles / bal_shield / bal_mines |
| pB 3, 11, 24 | Hammerhead: main rule; borrowing fix (11); brakes 2 and grip 60 (24) | bal_hammerhead |
| pB 4 / 5 | Axel / Minion | bal_axel / bal_minion |
| pB 6, 12, 15 | Twister: main rule; last-hit throw (12); weapons locked (15) | bal_twister |
| pB 7, 13, 19, 31 | Grasshopper: main rule; landing (13); free jump (19); leap pushes 300 (31) | bal_grasshopper |
| pB 8, 16 | Outlaw 2: recharge (8); taser second chance (16) | bal_outlaw2 |
| pB 9 / 10 | gun range +25% / Shadow slope cap | bal_gun_range / bal_shadow |
| pB 14, 22 | Thumper: flame (14); recharge (22) | bal_thumper |
| pB 17 / 18 / 20 / 21 | freeze returns / ricochet / guns / Grimm | bal_freeze / bal_ricochet / bal_guns / bal_grimm |
| pB 23 / 26 / 28 | pickup respawn never wasted / Slam swing / boomerang caught | bal_pickups / bal_slam / bal_roadkill |
| pB 27, 29 | unjam; Roof Tops route following | ai_unjam |
| pB 30 | far explosions heard inside the cooldown | always on |
| pB2 0-1 | shots pass pickups (bit 1 also Dark Tooth's swoop) | bal_pickup_pass |
| pB2 2 / 3 | mine removed 15 s after it is laid / after its owner dies (default) | game type |
| pB2 4 / 5 | AI burns in lava outside tournaments / ricochet refused free when slots are full | bal_ai_lava / bal_ricochet |

`portVisual` (`src/vplus/vplus.c:355-367`):
- Always on: bit 0, taser and lightning depth-sorted; bit 2, each view draws its own car first; bit 3, each car's shadow sorts behind that car; bit 4, bullet streaks start at the muzzle.
- Switched: bit 1 taser_low, bit 5 camera_walls, bit 7 steady_shadow.
- `fixes.c` sets bits 6 and 8-11 at runtime (`src/vplus/fixes.c:150-185`).

**Capacity.**
- 16 car slots; 9 AI records in retail, 12 with `TM2_PORT_CARS=16` (`src/vplus/cars.c:26-29`).
- Retail cars per level 0-8, players included (0 = random): {8,11,11,8,11,11,10,11,9}.
- Car types that fit in VRAM per level: {8,12,14,8,12,12,10,14,9} (`src/vplus/cars.c:41`, `src/vplus/cars.c:67`).
- The mesh list goes from 280 meshes a view to 2048, and the packet buffers from 97,520 to 390,320 bytes (`src/vplus/port_config.c:49-53`).

## Features and behaviour

The switchable changes (`src/vplus/vplus.c:42-153`; I found where each is used by searching for `vp_on(VP_…)`):

| Feature (key) | What it does | Where | Maturity |
|---|---|---|---|
| pause_quit_boom | Pause Resume/Quit play the menu explosion | wraps 80160428 when called from 801298D4; `src/vplus/fixes.c:36-112` | shipped |
| axel_eyes | Axel's eyes white/brown, not red | patches the AX.TMS disc sector; `src/vplus/fixes.c:700-838` | shipped |
| warthog_trim | Side trim painted as on PC | WH.TMS rows 84-87; `src/vplus/fixes.c:839-927` | shipped |
| paris_sign | Password sign arrows corrected | texture patch, FNV-1a check; `src/vplus/fixes.c:928-995` | shipped |
| la_quake_finale | Every LA quake ends with its full burst | wraps 800D5AF0; `src/vplus/fixes.c:669-698` | partial: never seen running |
| secret_cars_last | Secret drivers listed last | 8012305C, 8012CC10, 80122078 | shipped |
| carsel_portraits | New portrait bar | 80123E1C, 80123AC8 | shipped |
| carsel_multi | original/split/shared multiplayer car select | 80122124, 80155E80, 801372C4 | shipped |
| duplicate_cars | Players may pick the same car | `src/vplus/fixes.c:252-298`; needs `portCarGroups` | experimental (greyed out without groups) |
| carsel_sounds | Highlighted driver plays the special's sound (as in TM1) | `src/vplus/fixes.c:1122-1123` | shipped |
| kill_message / kill_streaks | YOU KILLED; streak calls | `src/vplus/fixes.c:6275-6283` | shipped |
| no_menu_timeout | Menus never time out | `src/ui/options.c:15180` | shipped |
| lives_per_level | +2 lives per level (3 players +1, 4 players 0) | wraps 801334C0; `src/vplus/fixes.c:311-334` | shipped |
| no_round_restarts | A lost life respawns instead of restarting the match | event filter 800D181C; `src/vplus/fixes.c:2414-2472` | shipped |
| hide_locked_drivers | Locked drivers hidden | `src/ui/options.c:13732` | shipped |
| carinfo_stats | CAR INFO pictures with measured ratings | `src/ui/options.c:14668-14688` | shipped (the doc names another key) |
| santa | The PC version's Santa pedestrian in Antarctica | 801215EC, 80121A2C, 80120EF4; `src/vplus/fixes.c:1298-1345` | shipped (the doc says planned) |
| health_heart | Heart on health pickups | `src/vplus/hd_textures.c:106` | shipped, off by default |
| final_kill_cam | off/1/2/3 replays of the last kill | `src/vplus/killcam.c:431` | shipped |
| spawn_spacing | Spawn at the clearest start point (700 clearance) | wraps 800F636C; `src/vplus/fixes.c:380-609` | shipped |
| coop_spectate | Game over only when all players are out | `src/vplus/fixes.c:3789` | shipped |
| photo_rewind | 30 s photo-mode rewind (about 150 MB) | `src/vplus/killcam.c:519` | shipped, off by default |
| taser_low / steady_shadow | Taser from the light bar; steady shadows | portVisual bits 1 and 7 | shipped |
| camera_walls | Chase camera kept inside walls | portVisual bit 5 | retired |
| carsel_borders | Borders in player colours | `src/ui/options.c:14762` | shipped |
| glacier_fire | Antarctica floe fire missile collectible | node 80051B40 moved; `src/vplus/fixes.c:336-371` | shipped, forced on online |
| passwords_off | Password menu removed | 8012E908 | shipped |
| bal_held_shield | Shoot, shield and use energy while grabbed (no mines or jump) | wraps 8010388C, 801046FC; `src/vplus/fixes.c:1562-1667` | shipped |
| 22 balance-word keys (20 in portBalance; `bal_pickup_pass` and `bal_ai_lava` only in portBalance2) | See the bit table and the baseline below | decomp C | shipped; code not in the archive |

The always-on host changes:

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Mood override | In custom matches and Survival only: with no human alive a flee becomes a hunt; never two flees in a row | wraps aiUpdateMood 800E8A84; `src/vplus/fixes.c:5437-5459` | shipped |
| Challenge/Survival pack | Every car hunts, backing off only below 30% HP | `src/vplus/fixes.c:3463-3550` | shipped |
| Give-up rule | After 8 route points without a 10% gain or damage, the target is skipped for 600 VBlanks unless within 1,500 | `src/vplus/fixes.c:2112-2160` | shipped |
| AI lives | Respawn after 7 s at the farthest start point, with 2 s of shield | `src/vplus/fixes.c:3248-3458` | shipped |
| AI vs AI | Only when computer cars fight each other (teams, spectating, Everyone equal, Juggernaut, Hunted, Gun Game; not Survival): shots aim at the car's own target, no off-screen throttle, full damage | 80109F94, 8010A2AC, 8011B7D8; `src/vplus/fixes.c:4663-4668`; `src/profile/feat_hooks.c:282-283`; `decomp/files/src/port/port_ai.c:14-66` | shipped |
| Burning wrecks | A dead AI's wreck is judged by the nearest player | wraps 800E75F4; `src/vplus/fixes.c:8418-8440` | shipped |
| Secret-arena AI | New routes; New York roof rules on Roof Tops | `src/vplus/secret_routes.c:1-146` | shipped |
| Fire-timer clamp | Levels above 8 read as 7 in aiMovementUpdate | `src/mods/mod_arena.c:272-285`; `src/vplus/secret_routes.c:119-139` | shipped |
| Enemies HUD | Count capped at 12 | wraps 8011E16C; `src/vplus/fixes.c:3360-3396` | shipped |
| Amazonia clear colour | Lava red replaces (60,45,20) to hide T-junction cracks | wraps 8015659C; `src/vplus/fixes.c:8354-8366` | shipped |
| Battle modes | Last Car, Deathmatch, Juggernaut, Gun Game, Hunted, King of the Hill, Survival, teams, Versus | `src/vplus/fixes.c:1347-1440`, `src/vplus/fixes.c:5357-5967`, `src/vplus/fixes.c:6751-8100` | shipped (skimmed) |

## Game knowledge harvested

### Computer cars (AI)

**Globals.**
- AI records: `GA(0x80188B5C)`, 0x854 bytes each. Human records: 0x814 bytes (`src/vplus/cars.h`).
- `aiCarTotal` 0x8018101C; `humanCarTotal` 0x80181014; `aiCarsRemaining` 0x80181020.
- AI objects 0x80188B38; car slot objects 0x80187AD4 (position at +0xA8).
- `aiCarTargets` 0x801879FC: one s32 per car, −1 for the nearest human.

**Record map (human / AI)**

| Block | Human | AI | Contents |
|---|---|---|---|
| Type word | +0x90 | +0x30 | type<<4 (types 1-15, `src/vplus/fixes.c:5970-5971`) |
| State | +0x9C | +0x6C | +0 dead, +0xD frozen, +0xE shield, +0x16 tornado, +0x1D claw, +0x1F falling, +0x24 sinking, +0x2C route group |
| Control | +0xD0 | +0x44 | +0x1A fire, +0x1C special/energy; aiClearControls 800EC938 (`src/vplus/fixes.c:2729`) |
| Stats | +0x14C | +0x4FC | schema below; HP s32 at +0xA4, damageable flag at +0xA8 |
| Motion | +0x6FC | +0x73C | x, y, z (s32); heading at +0x14 |
| Weapons | +0x7C8 | +0x808 | layout below |

Fields in the AI record only:

| Offset | Field |
|---|---|
| +0x01 | mood |
| +0x10 / +0x12 | mood clock / mood duration |
| +0x034 | in range of its target |
| +0x3B | straight-chase flag |
| +0x448 | drive block |
| +0x458 | follow-through after a special |
| +0x462 / +0x464 / +0x466 | route nodes |
| +0x46A | section |
| +0x500 / +0x501 | damage model / wreck state (4 = broken up, not updated) |
| +0x82E | weapon cooldown |

Sources: `src/vplus/fixes.c:2863-2885`, `src/vplus/fixes.c:3607-3622`, `src/vplus/secret_routes.c:100-139`. The offsets inside each block are derived from the absolute offsets the code uses (medium confidence).

**Moods.** The mood byte at AI +0x01 takes four values (`src/vplus/fixes.c:3466-3469`):

| Value | Mood |
|---|---|
| 0 | start: the route ahead of the target |
| 1 | hunt: the only mood that drives straight at the target |
| 2 | away: the route node farthest from the target, dropping mines |
| 3 | a random route node |

`src/vplus/fixes.c:5437-5438` calls state 3 "flee", which conflicts with this table. A mood is re-rolled when its clock reaches the duration. A hunt lasts the value at +0x582, which is stats +0x86 (`src/vplus/fixes.c:5456-5458`). The retail pack director keeps about three cars hunting and sends the rest away or roaming (`src/vplus/fixes.c:3469-3470`). Its mechanism is not visible in this archive.

**Personality** (`src/mods/mods.c:175-189`, `assets/mods/characters/_TEMPLATE/GUIDE.txt:144-163`):

| Field | Offset | Meaning | Stock range |
|---|---|---|---|
| hunt / hunt_hurt | 0x7C / 0x7E | % chance to hunt at full / no health | 20 (Outlaw 2) to 100 (Hammerhead, Mr. Slam, Minion) |
| attack / attack_hurt | 0x80 / 0x82 | % chance to attack; the rest of 100 is flee | 0 to 80 (Outlaw 2) |
| hunt_time / attack_time / flee_time | 0x86 / 0x88 / 0x8A | ticks (most cars 600) | 300-3600 / 300-1800 / 300-600 |
| retaliate | 0x8E | share of its health one car may take before it attacks that car | 7-100 |
| pass | 0x90 | chance to try passing | 0-90 |
| patience | 0x24 | how long a target may pull away before re-planning | 12-180 |

**Firing.**
- **fire_chance** is at weapons block +0x0A. Stock cars have 35 (a test mod character set to 80 read 80). The first computer car in a Challenge Match always gets 100, whatever its car (`docs/MODDING.md:49-54`).
- **Fire timers.** aiMovementUpdate (800E8F38) uses (8 − level)·60 + 180 and + 120 frames, which is 240/180 on Holland (level 7). At level 11 and above both are 0 or less: on Roof Tops (12) a car lined up on a target fired every frame, on Cyburbia (11) now and then. OpenTM2 reads levels above 8 as 7 during that call (`src/mods/mod_arena.c:272-285`, `src/vplus/secret_routes.c:119-139`). The cooldown is AI +0x82E.
- **Fire decision.** aiWeaponFireDecide (80103CA0) decides. Retail refills every AI car's ammo each tick and fires the special when no weapon is selected (`src/vplus/fixes.c:5806-5808`). Twister, Thumper and Mr. Slam fire their specials up close, outside it (`src/vplus/fixes.c:5828-5829`).
- **Bullet life.** AI machine-gun bullets live 15 frames against a player's 12; bal_gun_range makes these 19 and 15 (`docs/VANILLA_PLUS.md:62`).

**Targeting and damage.**
- **Targets and damage gate.** In retail every AI car targets the nearest human. **An AI car is hurt only while in range of its own target** (+0x034) (`src/vplus/fixes.c:3248-3259`). Clearing +0x034 also silences its engine (`src/vplus/fixes.c:3613`).
- **carApplyDamage 800E5628** takes (victim id, amount, dir, type, attacker slot).
  - Human h's id is h+1 for h < 7, 9 for h = 7, else h+3. AI car k's id is 50+k.
  - Type 1 is a weapon death with an explosion; type 0 is a quiet wreck (`src/vplus/fixes.c:3009`, `src/vplus/fixes.c:3053-3059`).
  - AI-on-AI hits are divided by 4. OpenTM2 multiplies the amount by 4 first when computer cars fight each other (`src/profile/feat_hooks.c:282-283`).
- **Aimed shots.** Retail AI aimed shots steer at player 1. The target search (80109F94 ahead, 8010A2AC behind) works in the owner's matrix (+0x80, 4.12 fixed point). "Ahead" means y ≥ 12, y ≥ |x| and y < 8001, plus z < 401 for computer cars. The nearest wins, and computer cars are checked first (`src/vplus/fixes.c:4694-4697`). When computer cars fight each other, OpenTM2 aims at the car's own target instead (`src/vplus/fixes.c:4656-4693`, `decomp/files/src/port/port_ai.c:14-66`).
- **Update throttle.** aiCarShouldUpdate (8011B7D8) skips unseen cars. When computer cars fight each other, OpenTM2 updates every car that is not broken up (`src/vplus/fixes.c:4656-4662`, `src/vplus/fixes.c:4804-4809`).
- **Wrecks.** An AI wreck burns only while its target is within 4320; otherwise it explodes at once (`src/vplus/fixes.c:8418-8422`).
- **Lava.** 3 HP every 61 ticks, written straight to the record and bypassing carApplyDamage (`src/vplus/fixes.c:5640-5655`). In retail an AI car burned only near its target, and Minion never (`BALANCE_CHANGES.md:62-70`).
- **Difficulty.** The byte at settings 0x8016475C +36: 0 Easy, 1 Medium, 2 Hard (`src/ui/options.c:130`, `src/ui/options.c:538`). Its effect on the AI is not documented here.

**Routes.**
- **Nodes.** At 0x801B1DE8, 24 bytes each: x/y s32, z s16 at +8, next links s16[6] at +0x0A, count at +0x16, section at +0x17 (`src/vplus/fixes.c:384`). The node count is at 0x80180AD8.
- **Group tables.** From 0x801A9848: next node [35][35] at +0x354, next section [35][35] at +0x81D (`src/vplus/secret_routes.c:24-29`).
- **Start points.** Ids at 0x801B2B28 (s16[15]), taken flags at 0x801B2B46, count at 0x801B2B55 (`src/vplus/fixes.c:380-609`, `src/vplus/fixes.c:2476-2477`). aiPlaceOnRouteNode is 800F6518 (`src/vplus/fixes.c:1824-1835`).
- **Secret arenas.** Their retail routes are unfinished: every section is 6. OpenTM2's fixes (`src/vplus/secret_routes.c:1-53`):
  - Suicide Swamp: joins sections 0 and 1.
  - Cyburbia: a new route with 127 points, 35 sections and 15 starts.
  - Roof Tops: 51 points.
- **New York rules.** aiShouldChaseDirect (800EBB74) allows a straight chase only for a melee special in the target's section. aiNearSectionEdge (800F02D0) brakes within 480 of a section edge on New York and Antarctica. On Roof Tops the level reads as 5 during these calls (`src/vplus/secret_routes.c:69-80`).

### Cars and stats

Stats-block fields (`src/mods/mods.c:140-157`):

| Key | Offset | Stock range |
|---|---|---|
| top_speed | 0x52 | 92 (Sweet Tooth, Mr. Slam) to 141 (Twister) |
| acceleration (4 bytes) | 0xAC | 4 (Mr. Slam) to 11 (Mr. Grimm) |
| brakes | 0x5C | 1 (Hammerhead) to 4 (Thumper) |
| turning / steering | 0x4C / 0x6C | 65-105 / 3-8 |
| slide_speed | 0x56 | 25 (Hammerhead) to 150 (Minion) |
| armor (max HP) | 0x3A | 65 (Mr. Grimm) to 300 (Dark Tooth); players get +20 |
| mass | 0x7A | 5 (Mr. Grimm) to 60 (Minion); Dark Tooth's 100 doubles a player's damage |
| track_width (hit box) | 0x48 | 50 (Shadow) to 173 (Dark Tooth) |
| front / rear axle | 0x4E / 0x50 | 41-216 / 33-269 (stored negative) |
| ride / roof height | 0x42 / 0x46 | 12-116 / 32-106 |

From `assets/mods/characters/_TEMPLATE/GUIDE.txt:81-140`: step_height 40-160, a special recharge of 360 to 1600 frames (Thumper's 1600 frames is 80 s), and 3-5 specials. The rollover threshold is at +0x3E (`src/mods/mods.c:156-157`).

The car numbers:
- **Car select (0-14):** Hammerhead, Outlaw 2, Warthog, Mr. Grimm, Grasshopper, Thumper, Spectre, Roadkill, Twister, Axel, Mr. Slam, Shadow, Sweet Tooth, Minion, Dark Tooth.
- **Types (1-15):** Sweet Tooth, Hammerhead, Outlaw 2, Warthog, Mr. Grimm, Grasshopper, Thumper, Spectre, Roadkill, Twister, Axel, Mr. Slam, Shadow, Minion, Dark Tooth.

In the documented car-select stat bars (a design whose code is not in `src/`), a full bar is 175 HP of armour, 47 damage per special (Thumper) or speed 141 (Twister) (`docs/VANILLA_PLUS.md:40`).

**Mod cars** (`src/vplus/mod_cars.c`):
- Numbers are 0x20+m, each on a base car, 128 at most; the data sits at 0x80E60000-0x81000000 (`src/vplus/mod_cars.c:27-33`).
- `portCarProfile` (0xA0 bytes): recharge, pickup capacity, maximum specials, radar RGB, and {offset, width, value} patches to the stats block (`src/vplus/mod_cars.c:148-183`).
- `portSpecialProfile` (0x48 bytes): type, AI ahead/behind, AI fire chance, fields (`src/vplus/mod_cars.c:187-208`).
- Projectile models inside car files: types 1, 5, 8, 9, 11 and 13 (`src/vplus/mod_cars.c:363-425`).
- Retail packs the arena and then each car from 0x80019C40 up to the EXE, 6-10 cars (`src/vplus/fixes.c:1249-1296`).
- A same-type second car without its own group shares the first car's tables. It was invisible, took no pickups and drove through walls (`docs/VANILLA_PLUS.md:41`).

### Weapons, pickups, energy

**Weapons block** (`src/vplus/fixes.c:1717-1749`):

| Offset | Field |
|---|---|
| +0x00 | infinite |
| +0x0A | fire_chance |
| +0x0B | maximum specials |
| +0x0C | energy kind |
| +0x0D | selected weapon (8 = none) |
| +0x0E | ammo per kind, s16 (kind 0 = specials) |
| +0x2C | recharge period, frames per special (0x7FFF = never) |

**Kinds:**
- Weapons: 1 fire, 2 homing, 3 remote, 4 power, 5 napalm, 6 ricochet, 7 lightning.
- Energy (100-106): freeze, mines, napalm, shield, jump, invisibility, volley (`src/vplus/fixes.c:1593-1667`).

**Pickups** (`src/vplus/fixes.c:4811-4995`, `src/vplus/fixes.c:1347-1440`):
- 50 slots at 0x80183F7C.
- Respawn period 200 steps (10 s), stored at 0x80180AE8.
- Ids: 401 fire, 403 homing, 404 power, 406 remote, 411 napalm, 413 ricochet, 419 lightning, 417/418 health.

**Pools:**
- Ricochet: 0x80184860, 32 in retail (`BALANCE_CHANGES.md:46`, `src/vplus/fixes.c:2922`).
- Shield: 0x80184A68, 4 in retail (`src/vplus/fixes.c:2518`).

### Retail balance baseline (before Vanilla Plus)

From `BALANCE_CHANGES.md:10-22` and `BALANCE_CHANGES.md:106-176`.

**Weapons and pickups:**
- Fire missile 7, homing 10.
- Machine gun: a 50% chance of full damage per bullet.
- A shield cast while one is up wastes the energy.
- Mines expire on a countdown. (The 5 per driver was Vanilla Plus's first cap for permanent mines, now 3: `BALANCE_CHANGES.md:16`, `BALANCE_CHANGES.md:110`.)
- The ricochet could hit its owner.
- The pickup draw could pick one still on the map.
- Weapons respawned on a flat 10 s. In v1.1.11 it is 9 s for 2-3 players, 1 s less per 2 more players, minimum 3 s.

**Characters:**
- Hammerhead: rams 100%, crush 15, recharge 60 s, brakes 1, grip 25.
- Axel and Minion: a free 15 per ram.
- Minion and Twister: recharge 18 s.
- Grasshopper: damage 15, jump cost 120.
- Outlaw 2 55 s, Mr. Grimm 70 s, Thumper 80 s.
- Shadow: 25, more on slopes.

### Other

- **Radar:** `hudRadars` 0x801837C8 + view·0x370; 16-byte blip lines from +0x30, with the count at +0x360. Each blip is two LINE_F2 primitives with RGB at +4..+6 (`src/vplus/fixes.c:6494-6505`).
- **Settings block 0x8016475C:**
  - +0 mode (1 tournament, 2 co-op tournament, 3 challenge, 4 two players);
  - +4 humans, +5 opponents, +8/+9 human cars, +10 opponent cars;
  - +20..23 lives, +0x18 level, +36 difficulty.
- **Font colour templates:** 0x80187238, 7 × 20 bytes, RGB at +4 (`src/vplus/fixes.c:258-270`).
- **Levels:**
  - Paris 3, Amazonia 4, New York 5, Antarctica 6, Holland 7.
  - Hong Kong 8, Dark Tooth's level (`src/vplus/fixes.c:3312`).
  - Suicide Swamp 10, Cyburbia 11, Roof Tops 12.
  - Los Angeles 1, Moscow 2; level 9 has no arena (`src/ui/options.c:494-496`).

## Quality, maturity and risks

**Maturity.** The code is mature and instrumented. Test switches include `TM2PC_TEST_PRE42`, `TM2PC_BAL_OFF`, `TM2PC_BAL2_OFF`, `TM2PC_RETAIL_MOODS`, `TM2PC_TEST_AI_FIRE`, `TM2PC_AI_TRACE`, `TM2PC_MINE_DEBUG` and `TM2PC_TEST_VISUAL_MASK` (the slice's code reads over 100 `TM2PC_` variables). Comments cite decomp documents that are not in the archive (AI_VS_AI.md, AI_LIVES.md, BALANCE.md, CAR_STATS.md, SURVIVAL.md).

**Documentation drift.**
- `docs/VANILLA_PLUS.md:79` calls bits 9 and 14 reserved, but `src/vplus/vplus.c:287`, `src/vplus/vplus.c:296` and `src/vplus/vplus.c:299` use them.
- The doc's `carsel_stats` key (`docs/VANILLA_PLUS.md:40`) is not in `src/`.
- Santa is listed as planned (`docs/VANILLA_PLUS.md:86-93`).
- `vplus.h` comments say 5 mines, Grasshopper 18 and Shadow 28. The v1.1.11 log says 3, 20 and 25.

**Conflicts and unverified items.**
- The mood numbering in `src/vplus/fixes.c:3466-3469` disagrees with `src/vplus/fixes.c:5437-5438`.
- `la_quake_finale` has not been verified.

**Risks.**
- Most balance code is in decomp C that is not available here, and is inert in builds without the symbols.
- `fixes.c` is an 8,500-line monolith.
- For the TM2 PC mod, every offset is PS1 RAM and must be re-found in the PC executable.

**Coverage.**
- Read closely: `vplus.c`, `vplus.h`, `cars.c`, `cars.h`, `port_config.c`, both docs, `secret_routes.c`, `port_ai.c`, and the AI, lives, targeting, wreck, mood, fire, pickup, weapon, controls and radar parts of `fixes.c`.
- Skimmed: the battle modes, team recolour, Versus and drop-in (`src/vplus/fixes.c:5357-5967`, `src/vplus/fixes.c:6751-8100`), HUD customisation, and most of `mod_cars.c`.
- Not read: the decomp sources, `killcam.c`, and most of `four.c`.

## Relevance to the TM2 PC mod

- **N13 / F2 (AI difficulty 1-10): knowledge, plus a technique to port.** The retail difficulty knobs are:
  - the 3-step difficulty byte;
  - the per-level fire timers;
  - fire_chance;
  - the personality chances and times;
  - the number of hunters;
  - HP and speed stats;
  - the in-range damage gate and the ammo refill.

  A 1-10 scale can map onto these. OpenTM2 makes a "level" read differently only inside aiMovementUpdate, which changes the fire cadence without rewriting code. OpenTM2 itself has only Easy/Medium/Hard, so a 1-10 scale would also be a candidate to contribute upstream.
- **N4 (AI freeze): technique to port.** Options:
  - return 0 from the aiCarShouldUpdate equivalent;
  - clear the control block each tick;
  - copy OpenTM2's "out of play" state (+0x501 = 4, +0x034 = 0).
- **N14 (bot metrics): knowledge.** The carApplyDamage signature and id map give a single damage-logging point. The AI trace (`src/vplus/fixes.c:2863-2885`) and fire counter (`src/vplus/secret_routes.c:126-137`) show what to log.
- **N15 / N17 / N18 (stronger AI, levels, AI nodes): knowledge, plus a technique.** The route node and section-table formats, the start-point tables, the unfinished retail secret-arena routes, and the New York, unjam and give-up rules.
- **N16 / F9 (per-car stats, vehicle templates): knowledge, plus a technique.** The stats schema with safe ranges, the geometry fields, and `portCarProfile`'s patch list as a data-driven car format.
- **D9-D10 / F6 (imported cars): knowledge.**
  - Car groups prevent the shared-table failure.
  - VRAM limits the car types per arena.
  - Retail fits only 6-10 cars, which is relevant to the TM2 PC mod's bigger model block.
- **N5 / N6 (radar, colours): knowledge.**
  - The radar blip RGB location.
  - The shield colour comes only from the primitive colour word (asset 2217, cloned per team, `src/vplus/fixes.c:6506-6608`).
  - Team recolours use an HSV shift in VRAM (`src/vplus/fixes.c:7082-7370`).
- **N7-N10 (fire F2-F5: glow, smoke, trails, car fire): knowledge, mostly for N10.** The 4320 wreck rule, the lava rule, and the GroundFires hook (8010C160, `src/profile/feat_hooks.c:734-761`).
- **D11 (car flicker): technique.** Drawing each view's own car first keeps queue or buffer overflow from dropping the player's car. This helps only if the flicker comes from overflow; untested.
- **D1 (tunnel seam): technique, low confidence.** A clear colour that matches the surroundings hides T-junction cracks.
- **D2 (front-end text colour): knowledge, low confidence.** The font templates at 0x80187238.
- **N12 / F1 / F4 (online): technique.** The host forces one rule set, hooks use no host random numbers, and settings that change the simulation are disabled online.

## Open questions

1. What does the difficulty byte (settings +36) change in the AI?
2. Is mood 3 "flee" or "random route node", and which value is "attack"?
3. How does the pack director choose its roughly three hunters? Does the number scale with level or difficulty?
4. Where does the first computer car's fire_chance of 100 come from, and does it apply in tournaments?
5. Does the PC version keep the in-range damage gate, the per-tick ammo refill and the divide-by-4 rule?
6. Does the PC aiMovementUpdate use the same (8 − level) timers?
7. Does anything use level 9 (an empty slot in OpenTM2's arena table)?
8. Can the decomp documents cited in the comments (AI_VS_AI.md, CAR_STATS.md, BALANCE.md) be obtained?
9. Has `la_quake_finale` ever been verified in play?
10. Does clearing the control block stop driving, or does the drive block (+0x448) refill it each tick?

## Task checklist for a future session

- [ ] 1. Get the TM2-Decomp sources (URL in `.gitmodules`; the archive has no git metadata). Read the `portBalance` readers, ai_steps.c near lines 526 and 1451, and the readers of settings +36.
- [ ] 2. In the TM2 PC mod's executable, find aiMovementUpdate, aiUpdateMood, aiWeaponFireDecide, carApplyDamage and aiCarShouldUpdate. Use the 0x854/0x814 strides and the (8 − level)·60 constants as signatures.
- [ ] 3. Map the PC AI record and check it live: mood, in-range flag, HP, weapons.
- [ ] 4. Prototype N4: make the existing DEBUG freeze rows skip AI updates (fallback: zero the control block each tick).
- [ ] 5. Prototype N13/F2: map 1-10 onto the fire-timer offset, fire_chance, hunt/attack chances, hunter count and AI HP, starting with the timers.
- [ ] 6. N14: log damage at carApplyDamage and a per-step AI trace (position, route node, mood, HP).
- [ ] 7. N16/F9: write a per-car stats INI with OpenTM2's offsets and safe ranges, and check each field on PC.
- [ ] 8. N17/N18: dump one arena's route nodes and group tables on PC and compare them with the 24-byte format.
- [ ] 9. N5: find the PC radar blip colour write.
- [ ] 10. D11: test whether car flicker tracks queue or buffer overflow; if so, port own-car-first drawing.
- [ ] 11. D1: check whether the tunnel seam shows the clear colour.
- [ ] 12. Record the retail balance baseline in the TM2 PC mod docs, and decide which Vanilla Plus rules to offer as host-synced options.
