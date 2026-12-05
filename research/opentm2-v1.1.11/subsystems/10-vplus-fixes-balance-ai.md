# Vanilla Plus: fixes, balance and computer-car AI hooks (OpenTM2 v1.1.11 subsystem notes)

> Scope: every switchable Vanilla Plus change, the always-on host fixes, the balance bit words handed to the decomp-built game C, car capacity and stat knowledge, and every computer-car (AI) hook. Files: `src/vplus/fixes.c`, `src/vplus/vplus.c`, `src/vplus/vplus.h`, `src/vplus/port_config.c`, `src/vplus/cars.c`, `src/vplus/cars.h`, `src/vplus/mod_cars.c`, `docs/VANILLA_PLUS.md`, `BALANCE_CHANGES.md` (supporting reads are listed in the Files table).

## Summary

Vanilla Plus is OpenTM2's registry of 52 switchable changes to the PS1 game (USA SCUS-94306), in six menu categories (`src/vplus/vplus.h:15-82`, `src/vplus/vplus.c:42-153`). There are two presets. Vanilla Plus, the default, turns on every change except three. Original turns every change off. Online play forces every balance rule on, whatever the local settings (`src/vplus/vplus.c:175-189`, `src/vplus/vplus.c:305-307`). The work is split between host wraps of game functions (56 of the 85 `vp_` hooks in `src/overrides.json` are in the 8,523-line `fixes.c`) and rules that run inside the decomp-built game C. The host only switches those rules, through three bit words written when a match loads (`src/vplus/four.c:205-212`). The C behind most balance bits lives in the decomp project's sources (the empty `references/TM2-Decomp` submodule), so here those rules can be read only as descriptions and retail before/after numbers. For the TM2 PC mod the most valuable content is AI knowledge:
- the stats block holds a per-car AI personality;
- the weapons block holds a fire chance;
- the game has a 3-step difficulty byte;
- the AI fire cooldowns scale with the tournament level as (8 − level)·60 + 180 and + 120 frames.

The code also records retail AI behaviour that players never see directly:
- a computer car takes damage only while it is in range of its own target;
- its ammo is refilled every tick;
- hits between computer cars are divided by 4;
- its aimed shots steer at player 1;
- a pack director keeps about three cars hunting.

Everything is in PS1 RAM terms: the knowledge carries over to the TM2 PC mod, but the code and addresses do not.

## Files

| File | Lines | Role |
|---|---|---|
| `src/vplus/fixes.c` | 8,523 | Host wraps: bug fixes, car select, battle modes, lives, teams, spectating, AI moods/targets/respawn, pickups, radar, recolours, test traces |
| `src/vplus/vplus.c` | 367 | Change table, presets, INI read/write, online override, builders of the three bit words |
| `src/vplus/vplus.h` | 131 | Categories, 52 change ids, `VpChange` struct, API, controller masks |
| `src/vplus/port_config.c` | 202 | Fills `portConfig` and capacity symbols for the decomp variant (mesh and packet caps, rollback options, stack scrub and guard, precise-emit ring) |
| `src/vplus/cars.c` / `cars.h` | 84 / 38 | 16 car slots, AI maximum 9 (12), cars and VRAM car types per level, record sizes |
| `src/vplus/mod_cars.c` | 577 | Mod (character) cars: memory layout, car and special profiles, load groups, car select models |
| `docs/VANILLA_PLUS.md` | 93 | Presets, per-change hook notes, balance bit table (partly stale) |
| `BALANCE_CHANGES.md` | 176 | Release-by-release balance log with retail before/after numbers |
| Supporting, outside the slice | various | `src/vplus/secret_routes.c` (146), `src/overrides.json` (158), `src/mods/mods.c:140-203`, `src/mods/mod_arena.c:272-285`, `src/profile/feat_hooks.c:261-283`, `decomp/files/src/port/port_ai.c` (67), `decomp/README.md`, `docs/MODDING.md:49-54`, `assets/mods/characters/_TEMPLATE/GUIDE.txt:81-163`, `src/ui/options.c` (difficulty, car info) |

## How it works

**Hooks.** `src/overrides.json` lists 155 replaced functions by retail address. An entry `"wrap:vp_X"` keeps the original callable as `F_xxxxxxxx_orig`, so a hook runs the game's own code and adds its change only when the switch is on (`src/vplus/fixes.c:1-3`). Arguments arrive in `c->r[4..7]`, and a fifth is read from the stack (`src/profile/feat_hooks.c:264`). The return value goes in `c->r[2]`. Guest RAM is accessed with `mem_r*`/`mem_w*`, retail addresses are mapped through `GA()`, and game functions are called with `guest_call()`. Of the 85 `vp_` hooks, 56 are defined in `fixes.c`, 6 in `secret_routes.c`, 20 in `four.c` and 3 elsewhere.

**Two layers.** Rules too invasive for a wrap were moved into the decomp's C (the hybrid build with `-DTM2_PORT_HOOKS`). The host builds three words: `vp_balance_word` (`src/vplus/vplus.c:290-314`), `vp_balance_word2` (`src/vplus/vplus.c:317-340`) and `vp_visual_word` (`src/vplus/vplus.c:355-367`). It writes them to `portBalance`, `portBalance2` and `portVisual` at match load, and the C latches them when the round starts. Each write happens only if `port_sym()` finds the symbol (`src/vplus/four.c:205-212`). In a build without these symbols, the balance switches therefore do nothing; this is inferred from that guard and was not tested. The overlay in this archive (`decomp/patches/0001-port-hooks.patch`, 486 lines, plus three port units) mentions `portBalance` only once (bit 30, the explosion sound). The code that reads the other bits is not in the archive.

**Registry.** `vp_on(id)` is checked at every use (`src/vplus/vplus.c:180-189`).
- Online, `vp_on` returns the forced rule set, and the final kill cam follows the host's setting. `vp_online_rules()` means "in a netplay match or watching an online replay" (`src/vplus/vplus.c:175-179`).
- `duplicate_cars` can only be true when the build has car groups (`src/vplus/cars.c:74-79`).
- Presets are set by `vp_preset` (`src/vplus/vplus.c:207-217`).
- The INI section is `[vanilla_plus]` in `tm2pc.ini`. Values are on/1/true and off/0/false. An old on/off value for a multi-value key maps to its Vanilla Plus value (`src/vplus/vplus.c:222-285`).
- The command line takes `--preset original|vanilla_plus` and `--settings FILE`.
- Off in the Vanilla Plus preset: `health_heart`, `photo_rewind` and `camera_walls`, which is retired (`src/vplus/vplus.c:170`).

**Determinism.** The game runs 20 steps a second (3 VBlanks a step). Hooks never call the host's `rand()`. The mood override and the give-up rule work only from positions, HP and counters (`src/vplus/fixes.c:2112-2117`, `src/vplus/fixes.c:5437-5442`). Port state is registered with the kill cam and rollback machinery (`src/vplus/fixes.c:8317-8351`). Precise emit is off online, because players with different Wobble settings went out of sync (`src/vplus/port_config.c:102-123`).

**Balance bits** (`src/vplus/vplus.c:290-340`). pB = `portBalance`, pB2 = `portBalance2`. Bit 25 of pB is unused in this version.

| Bits | Rule | Key |
|---|---|---|
| pB 0 / 1 / 2 | missile damage swap / no wasted shield / permanent mines | bal_missiles / bal_shield / bal_mines |
| pB 3, 11, 24 | Hammerhead: rams, a borrowing fix, brakes 2 and grip 60 | bal_hammerhead |
| pB 4 / 5 | Axel / Minion | bal_axel / bal_minion |
| pB 6, 12, 15 | Twister: recharge, last-hit throw, weapons locked | bal_twister |
| pB 7, 13, 19, 31 | Grasshopper: damage, landing, free jump, the leap pushes (300) | bal_grasshopper |
| pB 8, 16 | Outlaw 2: recharge, taser second chance | bal_outlaw2 |
| pB 9 / 10 | gun range +25% / Shadow slope cap | bal_gun_range / bal_shadow |
| pB 14, 22 | Thumper: flame, recharge | bal_thumper |
| pB 17 / 18 / 20 / 21 | freeze returns / ricochet / guns / Grimm recharge | bal_freeze / bal_ricochet / bal_guns / bal_grimm |
| pB 23 / 26 / 28 | pickup respawn never wasted / Slam arm swing / boomerang caught within 20 | bal_pickups / bal_slam / bal_roadkill |
| pB 27, 29 | unjam; Roof Tops route following | ai_unjam |
| pB 30 | far explosions heard inside the arena-wide cooldown | always on |
| pB2 0-1 | shots pass pickups (bit 1 adds Dark Tooth's swoop) | bal_pickup_pass |
| pB2 2 / 3 | mine removed 15 s after it was laid / 15 s after its owner dies (default) | game type |
| pB2 4 / 5 | computer cars burn in lava (not in tournaments) / ricochet refused at no cost when every slot is full | bal_ai_lava / bal_ricochet |

`portVisual` (`src/vplus/vplus.c:355-367`):
- Always on: bit 0 (taser and lightning sorted by depth), bit 2 (each view draws its own car first), bit 3 (each shadow behind its own car) and bit 4 (a bullet streak starts at the muzzle).
- Switched: bit 1 = taser_low, bit 5 = camera_walls, bit 7 = steady_shadow.
- `fixes.c` also sets bits 6 and 8-11 at runtime (`src/vplus/fixes.c:150-185`).

**Capacity.**
- `CARS_MAX` is 16. There are 9 AI records in retail and 12 with `TM2_PORT_CARS=16` (`src/vplus/cars.c:26-29`).
- Retail room per level 0-8 (players included; 0 = random) is {8,11,11,8,11,11,10,11,9} cars (`src/vplus/cars.c:41`).
- The number of car types whose textures fit in VRAM per level is {8,12,14,8,12,12,10,14,9} (`src/vplus/cars.c:67`).
- `port_config_sync` raises the mesh list to 2048 (retail: 280 meshes a view) and the packet buffers to 390,320 bytes (retail: 97,520 a frame) (`src/vplus/port_config.c:49-53`).

## Features and behaviour

Switchable changes (`src/vplus/vplus.c:42-153`; consumers found by searching for `vp_on(VP_…)`):

| Feature (key) | What it does | Where | Maturity |
|---|---|---|---|
| pause_quit_boom | Pause Resume/Quit play the menus' deep explosion | wraps sound commit 80160428 when called from 801298D4; `fixes.c:36-112` | shipped |
| axel_eyes | Axel's eyes white with a brown centre, not solid red | patches the AX.TMS disc sector, plus an HD eye; `fixes.c:700-838` | shipped |
| warthog_trim | Side trim painted as in the PC version | WH.TMS rows 84-87 and car select TMS files; `fixes.c:839-927` | shipped |
| paris_sign | Arrows on the hidden password sign in the right order | texture patch checked by FNV-1a hash; `fixes.c:928-995` | shipped |
| la_quake_finale | Every Los Angeles quake ends with its full burst | wraps 800D5AF0 (signed-byte timer bug at frame 107); `fixes.c:669-698` | partial: the doc says it has not been seen running |
| secret_cars_last | Secret drivers listed last | 8012305C, 8012CC10, 80122078 | shipped |
| carsel_portraits | New portrait bar | 80123E1C, 80123AC8 (object 9005 +10) | shipped |
| carsel_multi (original/split/shared) | Multiplayer car select style | 80122124, 80155E80, 801372C4 | shipped |
| duplicate_cars | Several players may pick the same car | `fixes.c:252-298`; needs `portCarGroups` | experimental (greyed out without car groups) |
| carsel_sounds | Highlighting a driver plays their special's sound, as in TM1 | table `fixes.c:1122-1123` | shipped |
| kill_message / kill_streaks | YOU KILLED message; streak announcements | `fixes.c:6275-6283` | shipped |
| no_menu_timeout | Menus never time out to the title | `ui/options.c:15180` | shipped |
| lives_per_level | +2 lives each level (3 players: +1, 4 players: 0) | wraps 801334C0; settings +20..23; `fixes.c:311-334` | shipped |
| no_round_restarts | A lost life respawns the player instead of restarting the match | 800D181C event filter; `fixes.c:2414-2472` | shipped |
| hide_locked_drivers | Locked secret drivers stay hidden | `ui/options.c:13732` | shipped |
| carinfo_stats | CAR INFO pictures with measured ratings | `ui/options.c:14668-14688` | shipped (the doc names a different key) |
| santa | The PC version's Santa pedestrian in Antarctica | 801215EC, 80121A2C, 80120EF4; `fixes.c:1298-1345` | shipped (the doc still lists it as planned) |
| health_heart | Heart in place of the red cross on health pickups | `hd_textures.c:106` | shipped, off by default |
| final_kill_cam (off/1/2/3) | The last kill replayed before the results | `killcam.c:431` | shipped |
| spawn_spacing | Start or respawn at the clearest start point (700 clearance) | wraps startNodePickRandom 800F636C; `fixes.c:380-609` | shipped |
| coop_spectate | Game over only when every player is out of lives | `fixes.c:3789` | shipped |
| photo_rewind | Photo mode rewinds up to 30 s (about 150 MB) | `killcam.c:519` | shipped, off by default |
| taser_low / steady_shadow | Taser starts from the light bar; shadows ignore suspension rock | portVisual bits 1 and 7 | shipped |
| camera_walls | Chase camera kept inside the walls | portVisual bit 5 | retired (off) |
| carsel_borders | P1-P4 borders in player colours | `ui/options.c:14762` | shipped |
| glacier_fire | Antarctica's ice-floe fire missile can be collected | pickup node 80051B40 moved; `fixes.c:336-371` | shipped, forced on online |
| passwords_off | Password menu removed | 8012E908 | shipped |
| bal_held_shield | Shoot, shield and energy attacks while grabbed (no mines, no jump) | wraps weaponTick 8010388C, weaponFireEnergyAttack 801046FC; `fixes.c:1562-1667` | shipped |
| 21 portBalance keys (bal_*, ai_unjam) | See the bit table and the retail numbers below | decomp C | shipped; code not in the archive |

Always-on host changes (not switchable):

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Mood override | With no human alive, a flee becomes a hunt, and a car never flees twice in a row | wraps aiUpdateMood 800E8A84; `fixes.c:5437-5459` | shipped |
| Challenge/Survival pack | Every car hunts and backs off only below 30% HP | `fixes.c:3463-3550` | shipped |
| Give-up rule | After 8 route points with no 10% gain on the target and no damage to it, the target is skipped for 600 VBlanks unless within 1,500 | `fixes.c:2112-2160` | shipped |
| AI lives | A computer car comes back after 7 s at the start point farthest from the others, with 2 s of shield | `fixes.c:3248-3458` | shipped |
| AI vs AI | Shots aim at the car's own target; no off-screen throttle; full damage between computer cars | 80109F94, 8010A2AC, 8011B7D8; `feat_hooks.c:282-283`; `port_ai.c:14-66` | shipped |
| Burning wrecks | A dead computer car's wreck is judged against the nearest player | wraps carWreckUpdate 800E75F4; `fixes.c:8418-8440` | shipped |
| Secret-arena AI | Hand-made routes; New York's roof rules on Roof Tops | `secret_routes.c:1-146` | shipped |
| Fire-timer clamp | Levels above 8 read as 7 inside aiMovementUpdate | `mod_arena.c:272-285`, `secret_routes.c:119-139` | shipped |
| Enemies HUD | Count capped at 12 (message ids 1-12) | wraps 8011E16C; `fixes.c:3360-3396` | shipped |
| Amazonia clear colour | Lava red (165,12,0) replaces (60,45,20) to hide T-junction cracks | wraps 8015659C; `fixes.c:8354-8366` | shipped |
| Battle modes | Last Car, Deathmatch, Juggernaut, Gun Game, Hunted, King of the Hill, Survival, teams, Versus | `fixes.c:1347-1440`, `fixes.c:5357-5967`, `fixes.c:6751-8100` | shipped (skimmed) |

## Game knowledge harvested

### Computer cars (AI)

**Globals.** The AI record and object tables:
- AI records start at `GA(0x80188B5C)` and are 0x854 bytes each; human records are 0x814 bytes (`src/vplus/cars.h`).
- `aiCarTotal` 0x8018101C, `humanCarTotal` 0x80181014, AI objects 0x80188B38, car slot objects 0x80187AD4 (position at +0xA8).
- `aiCarTargets` 0x801879FC (one s32 per AI car; −1 means the nearest human) and `aiCarsRemaining` 0x80181020.

**Record map (human / AI).**

| Block | Human | AI | Contents |
|---|---|---|---|
| Type word | +0x90 | +0x30 | type<<4 (1 Sweet Tooth … 15 Dark Tooth, `fixes.c:5970-5971`) |
| State | +0x9C | +0x6C | +0 dead, +0xD frozen, +0xE shield, +0x16 tornado, +0x1D claw, +0x1F falling, +0x24 sinking, +0x2C route group |
| Control | +0xD0 | +0x44 | +0x1A fire, +0x1C special/energy; cleared by aiClearControls 800EC938 (`fixes.c:2729`) |
| Stats | +0x14C | +0x4FC | the schema below; HP s32 at +0xA4, damageable flag at +0xA8 |
| Motion | +0x6FC | +0x73C | x, y, z (s32); heading at +0x14 |
| Weapons | +0x7C8 | +0x808 | the layout below |

Fields only the AI record has:
- +0x01 mood; +0x10/+0x12 mood clock and duration;
- +0x034 "in range of its target"; +0x3B straight-chase flag;
- +0x448 drive block; +0x458 follow-through after a landed special;
- +0x462/+0x464/+0x466 route nodes; +0x46A section;
- +0x500/+0x501 damage model and wreck state (4 = broken up, not updated); +0x82E weapon cooldown.

Sources: `src/vplus/fixes.c:2863-2885`, `src/vplus/fixes.c:3607-3622`, `src/vplus/secret_routes.c:100-139`. The block-relative labels are derived by subtracting block bases from the absolute offsets the code uses, so treat them as medium confidence.

**Moods.** The mood is a byte at AI +0x01:
- 0 = start (the route ahead of the target);
- 1 = hunt (the only mood that drives straight at the target);
- 2 = away (the route node farthest from the target; drops mines);
- 3 = a random route node (`src/vplus/fixes.c:3466-3469`).

But `src/vplus/fixes.c:5437-5438` calls state 3 "flee" (an open question). When the clock reaches the duration, the mood is re-rolled. A hunt's duration is copied from +0x582, which is stats +0x86 (`src/vplus/fixes.c:5456-5458`). The retail pack director keeps about three cars hunting and sends the rest away or roaming (`src/vplus/fixes.c:3467-3468`). How it does this is not visible in the archive.

**Personality** (stats block, `src/mods/mods.c:175-189`; `GUIDE.txt:144-163`):

| Field | Offset | Meaning | Stock range |
|---|---|---|---|
| hunt / hunt_hurt | 0x7C / 0x7E | % chance to hunt at full / no health | 20 (Outlaw 2) to 100 (Hammerhead, Mr. Slam, Minion) |
| attack / attack_hurt | 0x80 / 0x82 | % chance to attack; the rest of 100 is flee | 0 to 80 (Outlaw 2) |
| hunt_time / attack_time / flee_time | 0x86 / 0x88 / 0x8A | mood durations in ticks (most cars 600) | 300-3600 / 300-1800 / 300-600 |
| retaliate | 0x8E | share of its health one car may take before it attacks that car | 7-100 |
| pass | 0x90 | chance to try passing a car in its way | 0-90 |
| patience | 0x24 | how long a target may pull away before it plans a new route | 12-180 |

**Firing.**
- **fire_chance.** Weapons block +0x0A. Stock cars have 35 and the Challenge Match character driver 80. The game's first computer car in a Challenge Match always gets 100, whatever the car (`docs/MODDING.md:49-54`).
- **Cooldown timers.** aiMovementUpdate (800E8F38) uses (8 − level)·60 + 180 and (8 − level)·60 + 120 frames, which is 240/180 on Holland (level 7). At level 11 and above they reach 0, and a lined-up car fires every frame. OpenTM2 reads levels above 8 as 7 during that call (`src/mods/mod_arena.c:272-285`, `src/vplus/secret_routes.c:119-139`). The cooldown is stored at AI +0x82E.
- **Fire decision.** aiWeaponFireDecide (80103CA0) decides. Retail refills every computer car's ammo each tick, and fires the special when no weapon is selected (`src/vplus/fixes.c:5806-5808`). Twister, Thumper and Mr. Slam fire their specials up close, outside that function (`src/vplus/fixes.c:5828-5829`).
- **Bullet life.** A computer car's machine-gun bullets last 15 frames, a player's 12; with bal_gun_range these become 19 and 15 (`docs/VANILLA_PLUS.md:62`).

**Targeting and damage.**
- **Targets.** In retail every computer car targets the nearest human, and **a computer car is hurt only while it is in range of its own target** (+0x034) (`src/vplus/fixes.c:3248-3259`). Clearing +0x034 also silences the engine (`src/vplus/fixes.c:3613`).
- **carApplyDamage 800E5628** takes (victim id, amount, dir, type, attacker slot).
  - Human h has id h+1 when h < 7, 9 when h = 7, and h+3 above that; AI car k has id 50+k.
  - Type 1 is a weapon death with an explosion; type 0 is a quiet wreck (`src/vplus/fixes.c:3009`, `src/vplus/fixes.c:3053-3059`).
  - It divides hits between computer cars by 4. OpenTM2 multiplies the amount by 4 first when they fight each other (`src/profile/feat_hooks.c:282-283`).
- **Aimed shots.** A computer car's aimed shots steer at player 1. The target search (80109F94 ahead, 8010A2AC behind) works in the owner's matrix (+0x80, 4.12 fixed point). "Ahead" means y ≥ 12, y ≥ |x| and y < 8001; for computer cars, also z < 401. The nearest car wins, and computer cars are checked before players (`src/vplus/fixes.c:4694-4697`). OpenTM2 aims at the car's own target instead (`decomp/files/src/port/port_ai.c:14-66`).
- **Update throttle.** aiCarShouldUpdate (8011B7D8) skips cars that cannot be seen. OpenTM2 updates every car that is not broken up (`src/vplus/fixes.c:4656-4662`, `src/vplus/fixes.c:4804`).
- **Wrecks.** A dead computer car's wreck keeps burning only while its target is within 4320; otherwise it blows up at once (`src/vplus/fixes.c:8418-8422`).
- **Lava.** It takes 3 HP every 61 ticks, written straight to the record rather than through carApplyDamage (`src/vplus/fixes.c:5644-5655`). Retail AI burned only near its target, and Minion never burned (`BALANCE_CHANGES.md:62-70`).
- **Difficulty byte.** Settings block 0x8016475C +36: 0 Easy, 1 Medium, 2 Hard (`src/ui/options.c:130`, `src/ui/options.c:538`). The archive does not say what it changes in the AI.

**Routes.**
- **Nodes.** Route nodes are at 0x801B1DE8, 24 bytes each: x and y s32, z s16 at +8, next s16 at +0x0A, count s8 at +0x16, section at +0x17. The node count is at 0x80180AD8.
- **Group tables.** They start at 0x801A9848: next node [35][35] s8 at +0x354, next section [35][35] at +0x81D (`src/vplus/secret_routes.c:24-29`).
- **Start points.** Ids at 0x801B2B28 (s16[15]), taken flags at 0x801B2B46 and the count at 0x801B2B55 (`src/vplus/fixes.c:380-609`). Related functions: aiPlaceOnRouteNode 800F6518, worldGroundHeightAt 800EF340.
- **Secret arenas.** Their retail routes are unfinished: every node's section is 6. OpenTM2 fixes them as follows (`src/vplus/secret_routes.c:1-53`):
  - Suicide Swamp: joins sections 0 and 1.
  - Cyburbia: a new route of 127 points, 35 sections and 15 start points.
  - Roof Tops: 51 points over the 14 retail sections.
- **New York roof rules.** aiShouldChaseDirect (800EBB74) allows a straight chase only for a melee special on the target's section. aiNearSectionEdge (800F02D0) brakes within 480 of a section edge on New York and Antarctica. On Roof Tops OpenTM2 makes the level read as 5 during these calls (`src/vplus/secret_routes.c:69-80`).

### Cars and stats

The stats block, offset from its base (`src/mods/mods.c:140-157`):

| Key | Offset | Stock range |
|---|---|---|
| top_speed | 0x52 | 92 (Sweet Tooth, Mr. Slam) to 141 (Twister) |
| acceleration (4 bytes) | 0xAC | 4 (Mr. Slam) to 11 (Mr. Grimm) |
| brakes | 0x5C | 1 (Hammerhead) to 4 (Thumper) |
| turning / steering | 0x4C / 0x6C | 65-105 / 3-8 |
| slide_speed | 0x56 | 25 (Hammerhead) to 150 (Minion) |
| armor (max HP) | 0x3A | 65 (Mr. Grimm) to 300 (Dark Tooth); players get 20 more |
| mass | 0x7A | 5 (Mr. Grimm) to 60 (Minion); Dark Tooth's 100 doubles a player's damage |
| track_width (hit box) | 0x48 | 50 (Shadow) to 173 (Dark Tooth) |
| front / rear axle | 0x4E / 0x50 | 41-216 / 33-269 (stored negative) |
| ride / roof height | 0x42 / 0x46 | 12-116 / 32-106 |

Further fields from `GUIDE.txt:81-140`:
- step_height 40-160;
- special recharge 360 (Sweet Tooth) to 1600 frames (Thumper; 80 s at 20 steps a second);
- 3-5 specials at most;
- rollover threshold at +0x3E (`src/mods/mods.c:156-157`).

Two numbering schemes are used:
- **Car-select numbers 0-14:** Hammerhead, Outlaw 2, Warthog, Mr. Grimm, Grasshopper, Thumper, Spectre, Roadkill, Twister, Axel, Mr. Slam, Shadow, Sweet Tooth, Minion, Dark Tooth.
- **Type numbers 1-15:** Sweet Tooth, Hammerhead, Outlaw 2, Warthog, Mr. Grimm, Grasshopper, Thumper, Spectre, Roadkill, Twister, Axel, Mr. Slam, Shadow, Minion, Dark Tooth (`src/vplus/fixes.c:5970-5971`).

For a full CAR INFO bar the car needs 175 HP of armour, 47 damage per special (Thumper) and speed 141 (`docs/VANILLA_PLUS.md:40`).

**Mod cars** (`src/vplus/mod_cars.c`):
- Mod car numbers are 0x20+m, each built on a base car. Up to 128 mod cars; data at 0x80E60000-0x81000000 (`mod_cars.c:27-33`).
- `portCarProfile` is 0xA0 bytes: recharge, pickup capacity 24, maximum specials, radar RGB, and a list of {offset, width, value} patches to the stats block (`mod_cars.c:148-183`).
- `portSpecialProfile` is 0x48 bytes: type, AI ahead/behind, AI fire chance, special fields (`mod_cars.c:187-208`).
- Specials whose projectile model is inside the car file are types 1, 5, 8, 9, 11 and 13, mask 0x2B22 (`mod_cars.c:363-425`).
- Retail packs the arena and then each car from 0x80019C40 up to the EXE, which fits 6-10 cars. OpenTM2 loads car models at 0x80200000 instead (`src/vplus/fixes.c:1249-1296`).
- A second car of the same type without its own car group shares the first car's tables: it was invisible, took no pickups and drove through walls (`docs/VANILLA_PLUS.md:41`).

### Weapons, pickups, energy

**Weapons block** (`src/vplus/fixes.c:1717-1749`):
- +0x00 infinite flag; +0x0A fire_chance; +0x0B maximum specials; +0x0C energy kind; +0x0D selected weapon (8 = none);
- +0x0E ammo per kind (s16; kind 0 = specials); +0x2C recharge period (frames per special; 0x7FFF = never).

**Weapon kinds:** 1 fire, 2 homing, 3 remote, 4 power, 5 napalm, 6 ricochet, 7 lightning.

**Energy attacks** (`src/vplus/fixes.c:1593-1667`, `src/vplus/fixes.c:4997-5180`):
- Kinds 100-106: freeze, mines, napalm, shield, jump, invisibility, volley.
- Codes: napalm = Right, Left, Up. Weapons for health = Down, Up, Right, Left, Up, Up, Down, which gives 3 HP per weapon, 30 at most.

**Pickups** (`src/vplus/fixes.c:4811-4995`, `src/vplus/fixes.c:1347-1440`):
- 50 slots at 0x80183F7C (16 bytes each); objects at 0x8018F6BC.
- Respawn every 200 steps (10 s); period stored at 0x80180AE8; ammo table at 0x8018429C.
- Ids: 401 fire, 403 homing, 404 power, 406 remote, 411 napalm, 413 ricochet, 419 lightning, 417/418 health, 430 turbo.

**Pools:**
- Ricochet pool at 0x80184860: 32 in flight in retail, moved and grown to 64 (`BALANCE_CHANGES.md:46`, `src/vplus/fixes.c:2922`).
- Shield pool at 0x80184A68: 4 in retail (`src/vplus/fixes.c:2518`).

### Retail balance baseline (before Vanilla Plus)

From `BALANCE_CHANGES.md:106-176`, `BALANCE_CHANGES.md:10-22` and the change descriptions:

**General rules:**
- Fire missile 7, homing 10.
- Machine gun: a 50% chance of full damage per bullet.
- A shield cast while one is up wastes the energy.
- Mines expire on a retail countdown; 5 per driver.
- The ricochet could hit its owner.
- The remote-bomb slope bug.
- The pickup draw could choose a pickup still lying on the map.
- Antarctica's fire missile could not be reached.
- Weapon respawn was a flat 10 s. v1.1.11 makes it 9 s for 2-3 players, falling 1 s per 2 more players, to a minimum of 3 s.

**Per character:**
- Hammerhead: rams 100%, crush 15, recharge 60 s, brakes 1, grip 25.
- Axel and Minion: an automatic 15 on every ram.
- Minion and Twister: recharge 18 s.
- Grasshopper: damage 15, energy jump costs 120.
- Outlaw 2 recharge 55 s, Mr. Grimm 70 s, Thumper 80 s.
- Shadow: 25, more on slopes. v1.1.11 returned to 25 after 28.

### Other

**Radar** (`src/vplus/fixes.c:6494-6505`):
- `hudRadars` 0x801837C8 + view·0x370; blip lines at +0x30, 16 bytes each, with the count at +0x360.
- Each blip is two LINE_F2 primitives (code 0x40) with RGB at +4..+6; green by default.

**Settings block 0x8016475C:**
- +0 mode (1 one-player tournament, 2 co-op tournament, 3 challenge, 4 two players);
- +4 humans; +5 opponents; +8/+9 human cars; +10 opponent cars;
- +20..23 lives; +0x18 level; +36 difficulty.

**Font colour templates:** 0x80187238, 7 × 20 bytes, RGB at +4 (`src/vplus/fixes.c:258-270`).

**Level numbers:**
- Paris 3, Amazonia 4, New York 5, Antarctica 6, Holland 7, Hong Kong 8 (Dark Tooth's level, `src/vplus/fixes.c:3312`), Suicide Swamp 10, Cyburbia 11, Roof Tops 12.
- Los Angeles and Moscow are presumably 1 and 2 (not confirmed); level 9 is unknown.

## Quality, maturity and risks

**Maturity.** The subsystem is mature and heavily instrumented. Environment test switches include `TM2PC_TEST_PRE42`, `TM2PC_BAL_OFF`, `TM2PC_BAL2_OFF`, `TM2PC_RETAIL_MOODS`, `TM2PC_TEST_AI_FIRE`, `TM2PC_AI_TRACE`, `TM2PC_MINE_DEBUG` and `TM2PC_TEST_VISUAL_MASK`. Comments cite decomp documents that are not in this archive (AI_VS_AI.md, AI_LIVES.md, BALANCE.md, CAR_STATS.md, SURVIVAL.md, PLAYTEST_ANSWERS.md).

**Documentation drift:**
- `docs/VANILLA_PLUS.md:79` calls bits 9 and 14 reserved, but `src/vplus/vplus.c:286` uses them.
- The doc lists the key `carsel_stats` (`docs/VANILLA_PLUS.md:40`), which is not in `src/`.
- The doc still lists Santa as planned (`docs/VANILLA_PLUS.md:86-93`).
- `vplus.h` comments say 5 mines, Grasshopper 18 and Shadow 28. The v1.1.11 log says 3, 20 and 25.

**Conflicts and unverified items:**
- The mood numbering conflicts between `src/vplus/fixes.c:3466-3469` and `src/vplus/fixes.c:5437-5438`.
- `la_quake_finale` is unverified.

**Risks:**
- **Hidden rule code.** Most balance code runs in decomp C that is not available here, and is silently inactive in builds without the symbols.
- **Monolith.** `fixes.c` mixes UI, modes, AI and rendering fixes in one 8,500-line file.
- **Transfer to the TM2 PC mod.** All offsets are for PS1 RAM. The PC executable's record layouts, strides and constants must be confirmed before any of this is used.

**Coverage.**
- Read closely: `vplus.c`, `vplus.h`, `cars.c`, `cars.h`, `port_config.c`, `VANILLA_PLUS.md`, `BALANCE_CHANGES.md`, `secret_routes.c`, `port_ai.c`.
- `fixes.c`: the AI, lives, respawn, targeting, wreck, mood, fire, pickup, weapon-block, controls and radar sections.
- Only skimmed: the battle modes, team recolour, Versus, drop-in and sudden death (`fixes.c:5357-5967`, `fixes.c:6751-8100`), HUD customisation, and most of `mod_cars.c` outside the profile writers.
- Not read: the decomp sources, `killcam.c`, and `four.c` beyond the cited lines.

## Relevance to the TM2 PC mod

- **N13 / F2 (AI difficulty 1-10).** *Knowledge, plus a technique to port.* The retail difficulty system consists of:
  - a 3-step difficulty byte;
  - per-level fire timers;
  - fire_chance;
  - the personality chances and times;
  - pack size (about three hunters);
  - HP and speed stats;
  - the in-range damage gate and the ammo refill.

  A 1-10 scale can map onto these. OpenTM2's trick of making a "level" read differently only during aiMovementUpdate changes the fire cadence with no code rewrite. OpenTM2 has only Easy/Medium/Hard, so a 1-10 scale would also be a candidate to contribute upstream.
- **N4 (AI freeze).** *Technique to port.* Candidate approaches:
  - return 0 from the aiCarShouldUpdate equivalent;
  - clear the control block each tick (aiClearControls);
  - copy OpenTM2's "out of play" state (+0x501 = 4, +0x034 = 0).
- **N14 (scripted bot metrics).** *Knowledge.* The carApplyDamage signature and id mapping make a single damage-logging point. The AI trace fields and the fire-request counter (`secret_routes.c:126-137`) show what to log.
- **N15 / N17 / N18 (stronger AI, levels, AI nodes).** *Knowledge, plus a technique.* Useful here:
  - the 24-byte route nodes and the [35][35] next-node/next-section tables;
  - the start-point tables;
  - the evidence that the retail secret arenas shipped with unfinished routes;
  - OpenTM2's own routes for those arenas;
  - the New York roof rules, the unjam behaviour and the give-up rule.
- **N16 / F9 (prototype cars, per-car stats).** *Knowledge, plus a technique.* Useful here:
  - the stats-block schema with safe ranges, and the geometry fields (axles, track, ride and roof height);
  - the `portCarProfile` offset/width/value patch list as a data-driven car format;
  - the special-field list.
- **D7-D10 / F6 (imported cars).** *Knowledge.* Relevant facts:
  - car groups prevent the "second car shares tables" failure;
  - the VRAM limit on car types per arena;
  - the car memory packing (6-10 cars), which ties in with the TM2 PC mod's bigger model block;
  - specials that live inside car files.
- **N5 / N6 (radar and colour features).** *Knowledge.*
  - The radar blip structure and its RGB location.
  - The shield colour comes only from the primitive's colour word (asset 2217; the model is cloned per team, `fixes.c:6506-6608`).
  - Team recolours use HSV shifts in VRAM (`fixes.c:7082-7370`).
- **N7-N10 (fire everywhere).** *Knowledge.* The 4320 burning-wreck rule, the lava rule (3 HP per 61 ticks) and the GroundFires hook (8010C160).
- **D11 (car flicker).** *Technique to port.* Drawing each view's own car first stops a full mesh queue (280) or packet buffer (97,520 bytes) from dropping the player's car. This applies only if the flicker comes from overflow; untested.
- **D1 (tunnel seam).** *Technique, low confidence.* Setting the clear colour to match the surroundings hides T-junction cracks.
- **D2 (front-end text colour).** *Knowledge, low confidence.* The font colour templates at 0x80187238.
- **N12 / F1 / F3 / F4 (online).** *Technique.*
  - The host forces one rule set for every peer.
  - Gameplay hooks use no host random numbers.
  - Settings that change the simulation (such as precise emit) are disabled online.

## Open questions

1. What does the difficulty byte (settings +36) change in the AI code (timers, fire chance, HP, hunter count)?
2. Is mood 3 "flee" or "random route node", and which mood value does "attack" use?
3. How does the pack director choose its roughly three hunters, and does the number scale with level or difficulty?
4. Where is the rule that gives the first computer car fire_chance 100, and does it apply in the tournament?
5. Does the PC version keep the in-range damage gate, the per-tick ammo refill and the divide-by-4 rule between computer cars?
6. Does the PC version's aiMovementUpdate use the same (8 − level) timers?
7. Which levels are 1, 2 and 9?
8. Can the decomp documents cited in comments (AI_VS_AI.md, CAR_STATS.md, BALANCE.md) be obtained?
9. Has `la_quake_finale` ever been verified in play?
10. Does clearing the control block stop driving, or does the drive block (+0x448) refill it every tick?

## Task checklist for a future session

- [ ] 1. Get the TM2-Decomp sources (URL in `.gitmodules`; this archive has no git metadata). Read the `portBalance` consumers, ai_steps.c around lines 526 and 1451, and every reader of settings +36.
- [ ] 2. In the TM2 PC mod's executable, find equivalents of aiMovementUpdate, aiUpdateMood, aiWeaponFireDecide, carApplyDamage and aiCarShouldUpdate. Use the 0x854/0x814 record strides and the "(8 − level)·60" constants as signatures.
- [ ] 3. Build a PC AI-record map and check it live in a match: mood, in-range flag, HP, weapons block.
- [ ] 4. Prototype N4: a DEBUG-menu toggle that skips AI updates. Fallback: zero the control block each tick.
- [ ] 5. Prototype N13/F2: map 1-10 onto the fire-timer offset, fire_chance, hunt/attack chances, hunter count and AI HP. Start with the fire timers.
- [ ] 6. N14: log damage at carApplyDamage (victim, amount, type, attacker) and a per-step AI trace (position, route node, mood, HP).
- [ ] 7. N16/F9: write a per-car stats INI using OpenTM2's offsets and safe ranges, then check each field's effect on PC.
- [ ] 8. N17/N18: dump one arena's route nodes and group tables from the PC version and compare them with the 24-byte format.
- [ ] 9. N5: find the PC radar blip colour write.
- [ ] 10. D11: test whether car flicker follows mesh-queue or packet-buffer overflow; if it does, port own-car-first drawing.
- [ ] 11. D1: check whether the tunnel seam shows the clear colour.
- [ ] 12. Record the retail balance baseline in the TM2 PC mod docs. Decide which Vanilla Plus rules to offer as host-synced options.
