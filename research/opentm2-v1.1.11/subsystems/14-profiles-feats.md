# Profiles, unlocks, feats and combat-event hooks (OpenTM2 v1.1.11 subsystem notes)

> Scope: OpenTM2's player profiles (save format, sign-in, tamper checks, backups), the unlock rules and how they reach the game, the feats and stats layer, the twelve combat-event wraps that tell kills, damage, pickups and specials apart, the per-match tally and kill list, and the Challenge Match rule sets kept in the profile. Files: `src/profile/profile.c`, `src/profile/profile.h`, `src/profile/profile_hooks.c`, `src/profile/feats.c`, `src/profile/feats.h`, `src/profile/feat_hooks.c`, `src/profile/battle.c`, `src/profile/battle.h`, `docs/PROFILES.md`. Supporting reads are listed under Files.

## Summary

`src/profile/` is OpenTM2's persistence and game-event layer. It adds what the PS1 game never had: per-player INI profiles that keep each driver's ending, an achievement-like "feat" system with 38 portrait goals, local and online stats, five tournament save slots and the Challenge Match rule sets.

For the TM2 PC mod the key file is `feat_hooks.c`. It wraps twelve game functions (damage, weapon hit, car destroyed, splash, launch, special, lightning, hit test, pickup, pedestrian, ground fires, Eiffel Tower). It tells their call sites apart by return address, so it knows what dealt each hit and who gets each kill. On top it keeps a per-match tally (kills, deaths, place, damage dealt, lives) and an ordered kill list (victim, killer, attack, seconds): close to the metrics N14 needs.

The code also records many PS1 facts: record sizes and field offsets (HP, killer byte, freeze and burn timers, speed, turbo, position), object-id ranges, projectile types, pickup ids, damage that bypasses the damage function, and retail bugs (a stale killer byte; lightning credited to the last taser user).

The subsystem is mature, shipped and used online. Its attribution depends on PS1 return addresses and registers, so treat it as a model to port, not code to reuse. Every offset must be found again in the PC exe. One lead: most fields that matter sit at fixed offsets inside the car's stats block, and rosetta pilot 01 has already matched the PC car object's stats block (`+0x138`) to the PS1 layout.

## Files

| File | Lines | Role |
|---|---|---|
| `src/profile/profile.c` | 1,391 | Profile files: reading, writing, sign-in, players 2-4, backups, SipHash checks, unlock rules, portrait goals, tournament saves, online id |
| `src/profile/profile.h` | 157 | API, limits, `ProfileSave` |
| `src/profile/profile_hooks.c` | 85 | Wrap of the winner-movie routine (endings); the per-frame unlock flags |
| `src/profile/feats.h` | 140 | `FeatCounter`, `FeatFlag`, `StatCounter`, `Feats`, `MatchCar`, `MatchKill` |
| `src/profile/feats.c` | 286 | Counters, flags, local and online stats, `[feats]`/`[stats]` I/O and checks, rollback registration |
| `src/profile/feat_hooks.c` | 797 | The 12 combat-event wraps, kill attribution, the match tally and kill list, per-frame feats, test hooks |
| `src/profile/battle.h` | 206 | `GameType`, `MatchSetup`, `CustomTour`, `BattlePlaylist`, the rule enums |
| `src/profile/battle.c` | 726 | Built-in game types, rule defaults, INI read/write of `[battle]`, `[game_typeN]`, tournaments, playlist |
| `docs/PROFILES.md` | 125 | Profile format, unlock rules, win detection, unlock flags, to-do list |
| Supporting (read in the cited ranges only) | — | `src/overrides.json:20-88` (hook wiring); `src/runtime/hle.c:281-313` (frame hook); `src/runtime/runtime.h:128-149`; `src/runtime/rebase_table.h:16`; `src/vplus/cars.h:11-38`; `src/ui/options.c:494-496, 1462-1464, 15897-16058, 19880-19884`; `src/vplus/fixes.c:1298-1335, 1349-1407, 1428, 2879, 5582-5652`; `tools/test/changed_sites.py:1-15`; `tools/art/santa.py:1-17`; `docs/STATS_FORMAT.md`; `docs/PORTRAIT_UNLOCKS.md:1-30` |

All nine slice files were read in full.

## How it works

### Profiles and sign-in

- **Files.** Each profile is `profiles/<name>.ini` (`src/profile/profile.c:352-355`). The settings INI remembers the profile signed in last as `[profile] name =` (`profile.c:327-337`). The docs call that file `tm2pc.ini`, the code comments call it `OpenTM2.ini` (`docs/PROFILES.md:11`, `profile.c:3`).
- **Names.** 1-16 characters from letters, digits, space, `-`, `_` and `.`. At least one character must be something other than a space or dot, and the name may not start or end with a space (`profile.c:341-350`). The list shows up to 32 profiles (`src/profile/profile.h:10`).
- **Sections** (written by `profile_save`, `profile.c:735-824`):
  - `[profile]` (name, picture), `[controls]`, `[hud]`;
  - `[endings]` (14 drivers, yes or no, plus `check`), `[mod_endings]`;
  - `[save1]`..`[save5]`, `[feats]`, `[stats]`;
  - `[battle]`, `[custom_tournament]`, `[versus_tournament]`, `[game_type1..24]`, `[playlist*]`;
  - `[online]` (`id`, `secret`, `stats_name`).
- **Crash safety.**
  - Each save first rotates `profiles/backup/<name>.1..5.ini` (`profile.c:742-755`).
  - The file is written to `<name>.ini.new` and then renamed over the old one (`profile.c:756-823`).
  - A truncated file (one with no `[profile]` line) is replaced by the newest whole backup (`profile.c:708-733`).
  - Other players' files are patched one section at a time through a `.tmp` file (`rewrite_sections`, `profile.c:960-1004`).
- **Tamper checks.** Each check is a SipHash-2-4 of a canonical string, with keys compiled into the program:
  - progress: `"tm2pc progress 1:"` followed by 14 `0`/`1` digits (`profile.c:404-410`);
  - saves: `"tm2pc save 2/3/4:..."` (`profile.c:419-436`);
  - feats: `"tm2pc feats 1:<flags>:<counts>"` (`src/profile/feats.c:142-149`);
  - stats: `"tm2pc stats 1..."` (`feats.c:152-161`).
- **When a check fails:**
  - progress is taken from the newest backup that passes, or cleared (`profile.c:619-638`);
  - a bad save is dropped (`profile.c:541-555`);
  - feats and stats are cleared (`feats.c:176-189`, `feats.c:211-226`).
- **Seats.** Player 1 is the signed-in profile. Players 2-4 sign in for the session, and only their `[controls]`, `[feats]`, `[stats]` and `[hud]` are read (`profile.c:888-955`). Guests count nothing (`feats.c:44`).

### Unlocks

- **Endings.** A tournament won on Medium or Hard records that driver's ending (`profile.c:1294-1323`). A win on Easy only adds to `tournament_wins`. Dark Tooth (car 14) has no ending.
- **How a win is detected.** `profile_WinnerMovies` wraps the PS1 winner-movie routine `80136D98`. Before the movies play it reads the settings struct at `8016475C`: `+0` mode, `+4` human players, `+8+i` each player's car-select index, `+36` difficulty (`src/profile/profile_hooks.c:5-28`).
- **Thresholds** (`profile.c:100-110`): Sweet Tooth at 1 ending, Minion at 7, Dark Tooth at all 14. The secret arenas open one at a time at 2, 3 and 4 endings.
  - The count includes everyone signed in together (`profile.c:80-98`, `1066-1110`).
  - In Network Play the count is always 14.
  - For tests, `TM2PC_UNLOCK_ALL` unlocks everything.
- **Into the game.** Every frame (`src/runtime/hle.c:310`), `profile_apply_unlocks` keeps the game's own car-select flags set: `D_80180D04` (Sweet Tooth) and `D_80180D05` (Minion).
  - While the same profile stays signed in, it only ever sets them, so the original codes still work. When the profile changes, it writes the new profile's exact values (`profile_hooks.c:61-85`).
  - It does nothing during an online match, because the flags are part of the synchronised state (`profile_hooks.c:51-60`).
- **Portraits.** Each driver has three portraits, plus stills from the movies.
  - Portrait 1 is free. Portrait 2 needs 10 kills with that driver's special, or the ending. Portrait 3 needs the ending (`profile.c:261-275`).
  - Each of the 38 movie stills has a goal: a counter, a flag or a stat (`profile.c:189-229`). Goals with a count show their progress as "n / N".

### Feats and stats

`Feats` holds 12 counters, a 64-bit flag word (35 flags used) and two sets of 49 stats, one for local and one for online play (`src/profile/feats.h:11-85`).
- `feat_add` adds to a counter and to the stat that mirrors it (`feats.c:63-72`).
- Nothing counts while the kill cam or a replay plays (`feats.c:62`).
- Online, only this PC's players count (`feats.c:45-48`).
- `feats_flush` writes the profiles that changed at match end, on pause and on exit (`feats.c:130-136`; `docs/PORTRAIT_UNLOCKS.md:26-27`).
- Rollback restores the stats together with each re-simulated step, except the real-time counters (`feats.c:277-286`, `feat_hooks.c:793-797`).

### The combat-event hooks

Each hook is a `wrap:` entry in `src/overrides.json`, so the original function stays callable as `F_<addr>_orig`. Events count only while the session runner is playing a match (`feats_battle`, `src/ui/options.c:16045-16050`). In the table, "sp+16" and "sp+20" are stack arguments; the rest are passed in registers.

| PS1 function (retail) | Wrap (`feat_hooks.c` line) | Arguments | What it yields |
|---|---|---|---|
| `801052BC` launch (missiles, napalm, freeze) | `feat_Launch` :114 | car, weapon | new projectile records tagged as fired backwards |
| `80105A7C` weaponFireSpecial | `feat_Special` :124 | car, human | new projectile records tagged as a special |
| `800DC65C` weapon hit | `feat_WeaponHit` :138 | hit id, kind, sub, amount, dir (sp+16), shooter (sp+20) | the attack in progress, from the caller; who hit a pedestrian |
| `8010B5C4` areaDamage (splash) | `feat_Splash` :202 | pos, owner slot, big | remote bomb or Shadow's special; Eiffel credit |
| `800D6710` Eiffel fall start | `feat_EiffelStart` :222 | — | flag `801AB810` goes from 0 to set |
| `80107B00` lightning | `feat_Lightning` :234 | caster record, human | caster slot, 180-VBlank window |
| `800E5628` carApplyDamage | `feat_Damage` :261 | victim id, amount, dir, type, attacker slot (sp+16) | attack by caller; HP before and after; the killing blow |
| `8011BE10` carDestroyed | `feat_Destroyed` :474 | record, human | killer byte; kills, deaths, falls, self-kills, death while burning |
| `800D6FD8` hit test | `feat_HitTest` :548 | pos, owner id, radius, type | freezes (type 14) |
| `8010AFC8` pickupApply | `feat_Pickup` :570 | car, human, id, map slot | turbo and health pickups |
| `80124384` target state | `feat_Target` :598 | kind, instance, state | pedestrian kills (state 2), Santa |
| `8010C160` groundFiresUpdate | `feat_GroundFires` :739 | — | burn damage credited to whoever set the fire |

**Telling call sites apart.** Three helpers identify a caller (`src/runtime/runtime.h:131-149`):
- `gr(ra)` maps a return address back to its retail address;
- `gr_function(ra)` gives the retail start of the calling function;
- `port_function_of(ra)` names a port-only function.

Every retail constant is tagged `retail-address`, and `tools/test/changed_sites.py` checks them after each build. Its header records an incident where a changed function turned every projectile kill into "DESTROYED" (`tools/test/changed_sites.py:1-4`).

**Attack codes** (`feat_hooks.c:30-31`). The online stats use the same numbers (`docs/STATS_FORMAT.md`, "Attack numbers"):

| Code | Attack | Code | Attack |
|---|---|---|---|
| 0 | none | 7 | remote bomb |
| 1 | machine gun | 8 | mine |
| 2 | fire missile | 9 | ricochet |
| 3 | homing missile | 10 | lightning |
| 4 | power missile | 11 | ram |
| 5 | napalm | 12 | special |
| 6 | freeze | 13 | other |

**The kill pipeline:**

1. **Weapon hit.** `feat_WeaponHit` sets `cur_attack` from its caller (`feat_hooks.c:156-192`):

   | Return address | Calling function | Attack |
   |---|---|---|
   | `800D81EC` | bulletsMove `800D7E30` | machine gun |
   | `800DC018` | weaponProjectileUpdate `800DB110..800DC308` | by the projectile's type |
   | `80109BF4` | weaponDropCheckHit `80109A9C` | mine |
   | `8010D45C`, `8010D770` | weaponRicochetUpdate `8010CC54` | ricochet |
   | `8010AA08` | weaponFlameUpdate `8010A7A0` | special (Thumper's flame) |
   | `8010E424`, `8010E7E4` | weaponTornadoUpdate `8010E040` | special (Twister's tornado) |

2. **Damage.** `feat_Damage` takes the attack from its own caller (`feat_hooks.c:285-318`):

   | Return address | Calling function | Attack |
   |---|---|---|
   | `800DC7AC` | the weapon hit | `cur_attack` |
   | `800E3A20` | carContactRespond `800E3800` | ram |
   | `800E7340` | carCrashStart `800E6D14` (crush) | special if the attacker is Hammerhead, else ram |
   | `8010B7E4`, `8010BA00` | areaDamage (splash) | the splash's attack |
   | `80108B50`, `80108BA0` | weaponArcsDraw `801084D8` (taser and lightning arcs) | lightning inside a caster's window, else special |
   | `8010F8D0`, `801069E8`, `800F4C18`, `8010FC98`, `80110638` | specials | special (Grasshopper, Axel, Mr. Slam, Shadow, Dark Tooth, in the comment's order) |
   | `800E7C04`, `8011C1A0` | wreck blasts | none: not a hit |

3. **Killing blow.** When HP goes from above 0 to 0 or below, `blow[victim]` records the attacker, the attack and the rear flag (`feat_hooks.c:347`).
4. **Car destroyed.** `feat_Destroyed` reads the victim's killer byte: a signed byte at human `+0x153` or computer car `+0x503`, where 0xFF means none.
   - If there is no killer, or the car killed itself, a car that hurt it within 360 VBlanks (6 s) gets the kill, with that hit's attack (`feat_hooks.c:244-249`, `494-500`).
   - The attack recorded is the blow's when the blow's attacker is the killer, otherwise 13 (`feat_hooks.c:503-505`).
   - The byte is then reset to 0xFF (`feat_hooks.c:541`).
5. **Burns.** A napalm hit, or a hit by Thumper's special, records who set the car on fire (`feat_hooks.c:336-339`). HP lost in groundFiresUpdate is then credited as damage dealt by that car (`feat_hooks.c:759-775`).

### The match tally and kill list

- **Start.** `match_begin` runs at each round start from the `rtMainLoop` wrap. Its lives argument is the match's lives, or 99 in Deathmatch (`src/ui/options.c:19880-19884`). It creates one `MatchCar` for each human and each computer car, counted from `humanCarTotal` (`80181014`) and `aiCarTotal` (`8018101C`) (`feat_hooks.c:358-381`).
- **Damage.** `match_damage` adds the HP lost (before minus after, never below 0) to the attacker's total (`feat_hooks.c:407-415`).
- **Deaths.** `match_destroyed` adds the death and the kill (`feat_hooks.c:428-454`).
  - In Deathmatch, a suicide or a teamkill costs a kill.
  - A car that runs out of lives gets place `malive--`, so the first car out takes the last place.
- **Kill list.** `match_kill_log` appends `{victim, killer (0xFF none), attack, secs}`, up to 512 entries (`feat_hooks.c:417-427`, `feats.h:121-126`). The seconds are the gameplay clock (VBlanks) since the round started, divided by 60 (`feat_hooks.c:357`).
- **Shared state.** The tally is registered with the kill cam's and rollback's saved state, so every machine has the same one (`feat_hooks.c:781-788`).

### Per-frame checks (`feats_frame`, `feat_hooks.c:618-731`)

- **Top speed:** `abs(s16 +0x6E6) >= s32 +0x204`.
- **Turbo emptied:** s16 `+0x7FA` drops from 999 or more to 0 or less.
- **Match time:** real-time seconds, skipping gaps longer than 0.5 s.
- **Test hooks** (environment variables; `feat_hooks.c:622-709`, `743-758`):
  - `TM2PC_TEST_TELEPORT=x,y,z,yaw@frame`;
  - `TM2PC_TEST_SCAN`: sweeps player 1 over a grid, 3 frames a spot, held alive at 300 HP;
  - `TM2PC_TEST_VIEW`;
  - `TM2PC_CAM_TRACE`: logs frame, view, camera xyz, look-at xyz, car xyz and yaw;
  - `TM2PC_LA_DEBUG`: dumps the LA quake records, and maps the arena's sections by calling the game's own section lookup `800EFF34` on a 200-unit grid from -16000 to +16000;
  - `TM2PC_FEAT_DEBUG=2`: holds the computer cars at 1 HP;
  - `TM2PC_TEST_BURN`: keeps every car burning.

### battle.c: rule sets kept in the profile

Despite its name, this file holds no battle statistics.
- **Game types** (`GameType`, `src/profile/battle.h:27-73`) are Challenge Match rule sets. Their fields cover:
  - mode and respawn;
  - masks of allowed drivers, weapons and energy attacks;
  - ammo and auto-refill per weapon, and weapon roulette;
  - health and turbo pickups, and pickup respawn;
  - special recharge and AI targeting;
  - hazards, destructibles and the fall-off rule;
  - spawn shield, how long mines last and sudden death;
  - Juggernaut, Gun Game, Hunted and King of the Hill options.
- **Match setup** (`MatchSetup`, `battle.h:97-116`): arena, up to 15 opponents, difficulty, lives, kill/point/time goals and teams.
- **What the file holds:** seven built-in types (`battle.c:161-176`), up to 24 of the player's own, the Custom and Versus Tournament stage lists (`battle.h:158-183`) and a 16-match host playlist (`battle.h:200-202`). Everything is stored as INI with clamped values (`battle.c:413-726`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Profiles | Per-player INI; create, rename, delete, list | `profile.c:1134-1292` | shipped |
| Crash-safe saves | 5 rotating backups; write to `.new`/`.tmp` and rename; a broken file is restored | `profile.c:708-824`, `960-1004` | shipped |
| Tamper checks | SipHash-2-4 over progress, saves, feats and stats | `profile.c:378-436`; `feats.c:142-161` | shipped (deters casual editing only) |
| Endings and unlocks | Medium or Hard tournament wins; Sweet Tooth 1, Minion 7, Dark Tooth 14, secret arenas at 2/3/4 | `profile.c:100-110`, `1294-1323` | shipped |
| Shared unlocks | Count everyone signed in together; everything in Network Play | `profile.c:80-98`, `1066-1110` | shipped |
| Unlock flags into the game | Keeps `D_80180D04`/`D_80180D05` set each frame | `profile_hooks.c:51-85` | shipped |
| Portrait goals (achievements) | 38 goals over feats and stats, shown with "n / N" progress | `profile.c:189-305` | shipped |
| Feats | 12 counters, 35 flags | `feats.h:11-51` | shipped |
| Stats | 49 stats in two sets (local, online) | `feats.h:55-79`; `feats.c:15-25` | shipped |
| Combat-event hooks | 12 wraps, attribution by return address | `feat_hooks.c:113-776` | shipped |
| Kill credit | Killing-blow attack; 6-s last-hit credit; burn credit to whoever set the fire | `feat_hooks.c:244-349`, `474-544` | shipped |
| Match tally and kill list | Per car: kills, deaths, place, damage, lives, points; up to 512 kills with attack and second | `feat_hooks.c:351-454` | shipped |
| Tournament saves | 5 slots: level, drivers, players, difficulty, who played | `profile.c:414-555` | shipped |
| Mod-character endings | Each mod character's own ending, by its uid | `profile.c:1327-1345` | shipped |
| Co-op duel ending | The duel winner's ending goes to every seat's profile | `profile.c:1356-1391`; `options.c:15990-16023` | shipped (the doc still calls it a proposal) |
| Challenge Match rule sets | 7 built-in game types plus up to 24 of the player's own | `battle.c:161-176`, `413-564` | shipped |
| Custom and Versus Tournament setups | 6 or 8 stages, bosses, roster, lives, sudden death | `battle.h:158-183` | shipped |
| Host playlist | Up to 16 matches with full rules | `battle.c:652-726` | shipped (newest) |
| Online identity | 5-byte friend code, 16-byte secret, opt-in to show the name in stats | `profile.c:640-674` | shipped |
| Test hooks | Teleport, grid scan, camera trace, LA section map, burn, 1-HP computer cars | `feat_hooks.c:622-758` | experimental (environment variables only) |
| Movies menu with locked entries | Video player under Options > Movies | `docs/PROFILES.md:107-108` | unknown (not checked) |

## Game knowledge harvested

All addresses here are PS1 RAM (USA retail). The PC exe uses other addresses; see the relevance section.

### Settings struct, globals, functions

| Item | Meaning | Source |
|---|---|---|
| `8016475C +0` | Game mode: 1 tournament, 2 co-op tournament, 3 Challenge Match, 4 two-player head-to-head (no computer cars) | `profile_hooks.c:9`; `options.c:16040-16056` |
| `+4` / `+8+i` | Human players; player i's car-select index (s8) | `profile_hooks.c:18-24` |
| `+24` | Level: 1-8, or 10-12 for the secret arenas | `feat_hooks.c:608`; `options.c:494-496` |
| `+36` | Difficulty: 0 Easy, 1 Medium, 2 Hard. A Survival run writes 2 | `profile_hooks.c:10`; `options.c:16038` |
| `801648C4` | Ending table: 12-byte entries (movie, last frame, flag), indexed by car-select index | `docs/PROFILES.md:81-84` |
| `80180D04` / `80180D05` | Sweet Tooth / Minion offered at car select; set only by their codes; lost at power-off | `profile_hooks.c:30-39` |
| `80180FB0` | roundWonFlag | `feat_hooks.c:464` |
| `80181014` / `8018101C` | humanCarTotal / aiCarTotal | `feat_hooks.c:34`, `363` |
| `80187B10` | Human car records, 0x814 bytes each, 2 in retail | `rebase_table.h:16`; `cars.h:23` |
| `80188B5C` | Computer car records, 0x854 bytes each, 9 in retail | `feat_hooks.c:20`; `runtime.h:147` |
| `801A5B08` | Projectile records, 980 bytes each, 16 in retail | `feat_hooks.c:24-27`; `runtime.h:143` |
| `801AB810` | Eiffel Tower falling (u8) | `feat_hooks.c:28`, `226` |
| `801AB438` | LA quake event records, 196 bytes each | `feat_hooks.c:671-682` |
| `8012BE5C` session runner | Returns 3 for a win, 1 for a loss | `options.c:15897-15898` |
| `80155214` SetFrameStart | Frame boundary where OpenTM2 runs its per-frame work | `hle.c:281-313` |

### Car record fields

The block-relative column is the part that may carry over to the PC exe. The human stats block is at `+0x14C` (`feat_hooks.c:746`) and the computer car's at `+0x4FC` (`fixes.c:2879`). The state block starts at human `+0x9C`; the computer car's `+0x6C` is inferred.

| Field | Human | Computer car | Block-relative | Source (`feat_hooks.c` unless named) |
|---|---|---|---|---|
| Index (key) | `+0x000` s16 | `+0x004` s16 | — | :491 |
| Car slot | `+0x004` s16 | `+0x006` s16 | — | :52, :65 |
| Car type (0x10-0xF0) | `+0x090` s32 | `+0x030` s32 | — | :71, :73 |
| Alive or destroyed | `+0x09C` u8 (test code writes 0 for alive) | ? | state +0x00 | :644 |
| Burning | `+0x0B6` u8 | `+0x086` u8 | state +0x1A | :508, :746-753 |
| Fall marker | `+0x0BB` u8 | ? | state +0x1F | :509 |
| Sinking in water | `+0x0C0` u8 | `+0x090` u8 | state +0x24 | :509; `fixes.c:5648` |
| Killer slot (s8, 0xFF none) | `+0x153` | `+0x503` | stats +0x07 | :492, :541 |
| Frozen | `+0x168` s16 | `+0x518` s16 | stats +0x1C | :553-554 |
| Burn time | `+0x16E` s16 | `+0x51E` s16 | stats +0x22 | :748, :754 |
| Health | `+0x1F0` s32 | `+0x5A0` s32 | stats +0xA4 | :325; `fixes.c:5648` |
| Speed cap | `+0x204` s32 | ? | stats +0xB8 | :722 |
| Speed | `+0x6E6` s16 | ? | — | :722 |
| Position x, y, z | `+0x6FC`/`+0x700`/`+0x704` s32 | ? | — | :628-630 |
| Yaw (rot[2], 4096 a full turn) | `+0x710` | ? | — | :627, :631 |
| Fired-backwards flag (cleared by the launch) | `+0x7CD` | `+0x80D` | weapons +5 | :107-111 |
| Turbo (999 is full) | `+0x7FA` s16 | ? | weapons +0x32 (inferred) | :727-729 |
| View; camera xyz; look-at xyz | `+0x10C`; `+0x14..0x1C`; `+0x38..0x40` | — | — | :648-653 |

### Ids, types and kinds

- **Object ids:** humans are 1-7, 9 and 11-18 (8 and 10 belong to other objects); computer cars are 50+i; targets and pedestrians are 6000 and up (`feat_hooks.c:55-66`, `193`).
- **Car types.** The type code divided by 16 (`type >> 4`) gives the driver. The car-select index is in brackets (`feat_hooks.c:41-45`; `battle.c:61-62`):

  | type >> 4 | Driver (car-select index) |
  |---|---|
  | 1 | Sweet Tooth (12) |
  | 2-13 | Hammerhead (0), Outlaw 2 (1), Warthog (2), Mr. Grimm (3), Grasshopper (4), Thumper (5), Spectre (6), Roadkill (7), Twister (8), Axel (9), Mr. Slam (10), Shadow (11) |
  | 14 | Minion (13) |
  | 15 | Dark Tooth (14) |

- **Projectiles** (`feat_hooks.c:153`, `164-173`):
  - record fields: `+2` type, `+4` life, `+0x0A` amount, `+0x0C` target, `+0x42` owner;
  - types: 10 fire, 11 homing, 12 power, 15 napalm;
  - 14 freeze: counted as Minion's special when tagged as a special;
  - 41: a special when fired by Warthog or Minion;
  - 43, 49, 51, 61: always specials.
- **Pickup ids** (`src/vplus/fixes.c:1359-1361`, `1389`; `feat_hooks.c:572-585`):

  | Id | Pickup |
  |---|---|
  | 401 / 403 / 404 / 406 | fire / homing / power / remote bomb |
  | 411 / 413 / 419 | napalm / ricochet / lightning |
  | 417, 418 | health |
  | 430 | turbo |
  | 402 | does nothing |
  | 441-480 | the same pickups +40, which stay on the map |
  | 400 / 440 | OpenTM2's own special pickup (not a retail id) |

- **Weapon ids:** fire 1, homing 2, remote 3, power 4, napalm 5, ricochet 6, lightning 7. Ammo per pickup is in pickupAmmoTable `8018429C`: 2, or 1 for remote bombs (`fixes.c:1356-1358`; `battle.c:31`).
- **Pedestrians.** Kinds 514, 516 and 517; state 2 means killed (`feat_hooks.c:598-612`).
  - A run-over is reported from `80126C80` in targetActorsUpdate `80126464`, with the human's index in register s2.
  - A weapon kill is reported from `80127344`.
- **Santa** is kind 516, instance 2, on level 6 (Antarctica) (`feat_hooks.c:608`). He exists only in the PC version. OpenTM2 rebuilds him from the PC's `LEVELDB\GLACIER.DPC/.TPC` (PC textures 296-298) (`fixes.c:1298-1304`; `tools/art/santa.py:1-17`).

### Damage, timing and quirks

- **Hits between computer cars are divided by 4** in carApplyDamage (decomp `AI_VS_AI.md` 3) (`feat_hooks.c:282-283`).
- **Ground fires** take 1 HP every 4 frames from a burning car and stop at 5 HP, so they cannot kill. The damage has no owner and does not pass through carApplyDamage (`feat_hooks.c:733-737`).
- **Lava** takes 3 HP every 61 ticks, written straight to the record (`fixes.c:5640-5642`). Sinking in deep water also drains HP (`fixes.c:5642-5643`).
- **Wreck blasts** call the damage function but are not hits (`feat_hooks.c:296`, `308`).
- **Retail bug:** lightning damage is credited to the last car that used a taser (decomp `RETAIL_BUGS.md` 7) (`feat_hooks.c:271-279`).
- **Retail quirk: the killer byte.** It is written only when a car with an attacker brings the car down. The game never reads it, and it survives into the car's next life (`feat_hooks.c:538-541`).
- **Timing:** the gameplay clock counts VBlanks, 60 a second (`feat_hooks.c:239`, `357`). The game logic runs at 20 steps a second (`fixes.c:1428`). A pickup comes back after 200 steps, 10 s (`fixes.c:1353`, `1414`).

### Tournament, specials and modes

- **Arenas** (`options.c:494-496`): 1 Los Angeles, 2 Moscow, 3 Paris, 4 Amazonia, 5 New York, 6 Antarctica, 7 Holland, 8 Hong Kong; secret: 10 Suicide Swamp, 11 Cyburbia, 12 Roof Tops.
- **Tournament structure.** The eight arenas are played in order. Minion arrives in stage 4 (Amazonia) once its enemies are out, and Dark Tooth in stage 8 (`battle.c:309-321`).
- **Lives** (`battle.h:173-176`). Players get 3 lives, one less for each player past 2. Computer cars get 1.
- **Ending movies**, by car-select index (`docs/PROFILES.md:72-92`):
  - MONSTERT, COPCAR, HUMVEE, MRGRIM, DUNE, IMPALLA, VETTE, ROADKILL, INDY, AXEL, FRONTL, HEARSE, SWEET, MINION;
  - `YOUWON.STR` plays after each, except Grasshopper's;
  - a co-op tournament shows `SHELLDB2\COWIN.TIM` instead.
- **Specials any car can fire** (Gun Game; `battle.h:86-90`):
  - mask `0x6BBA` (bit per `type >> 4`): every special except Hammerhead's, Grasshopper's, Twister's, Mr. Slam's and Dark Tooth's;
  - mask `0x2B22`: the specials whose car file must be loaded even when that car is not in the match (Sweet Tooth, Mr. Grimm, Spectre, Roadkill, Axel, Shadow).
- **Most damage one special does to one car** (decomp `CAR_STATS.md` 6; `battle.h:92-93`): Thumper 47, Mr. Grimm 40, Roadkill 40, Minion 37, Shadow 25, Outlaw 2 20, Warthog 18, Sweet Tooth 15, Axel 15, Spectre 12.
- **Energy attacks** (`battle.h:15-17`): freeze, mines, napalm, shield, invisibility, Minion's volley, and trading weapons for health (Down, Up, Right, Left, Up, Up, Down, Down).

## Quality, maturity and risks

- **Mature.** The subsystem is shipped, has been iterated many times with dated design decisions, and its tallies feed the ranked online stats. The comments are dense and precise.
- **Fragile by design.** Attribution keys on retail return addresses, on registers (s1 holds the projectile, s2 the human) and on stack slots. `gr`/`gr_function`/`port_function_of` and `changed_sites.py` limit the damage, but a past build still broke every projectile kill. None of this is portable to the x86 exe.
- **Heuristic attribution:**
  - The weapon is guessed from the projectile type, and specials from type plus car.
  - Sweet Tooth's special fires napalm-type projectiles (`fixes.c:5592-5593`), and type 15 always counts as napalm (`feat_hooks.c:168`). His special kills may therefore be booked as napalm kills, which would leave his portrait 2 reachable only through the ending. Unverified.
- **Small gaps:**
  - Freeze kills have no feat or stat of their own (`feat_hooks.c:516-534`).
  - Pickups count only for players 1-2 (`feat_hooks.c:583`).
  - The frozen check assumes object id = index + 1 (`feat_hooks.c:561`).
  - `cur_attacker_override` is never used (`feat_hooks.c:134`).
  - A win on Easy does not set `FEAT_TOURNAMENT_WON` (`profile.c:1303-1308`), although the goal text just says "Win a tournament." (`profile.c:213`).
- **Checks:**
  - The keys are in the public source, so the checks only deter casual editing (`docs/PROFILES.md:52-56`).
  - The feats/stats hash loads host-endian words with `memcpy` (`feats.c:262-266`), while the progress hash builds little-endian words (`profile.c:390-393`). The feats check would differ on a big-endian host.
  - Feats that fail their check are cleared, not restored from a backup.
- **Backups and names:**
  - Backups rotate on every save, and a match can save several times, so the five backups may cover only the last few minutes.
  - Windows reserved names such as `CON` pass `profile_name_ok`.
- **Documentation drift:**
  - `docs/PROFILES.md` still lists the secret levels as to-do, but the arena list already uses the unlock count (`options.c:1462-1464`).
  - `docs/PORTRAIT_UNLOCKS.md:28-29` says Santa is not restored yet, but `fixes.c:1298` restores him (VP_SANTA).
  - The settings file is called both `tm2pc.ini` and `OpenTM2.ini`.
  - Two comments are merged at `profile.h:103-104`.
- **Second-hand claims.** The decomp documents the code cites (`GAME_EVENTS.md`, `RETAIL_BUGS.md`, `AI_VS_AI.md`, `CAR_STATS.md`) are in an empty submodule, so those claims are unverified here.

## Relevance to the TM2 PC mod

- **N14 (scripted bot driver metrics). High; technique to port, plus knowledge.**
  - `MatchCar` (kills, deaths, place, damage dealt, lives) and `MatchKill` (victim, killer, attack, seconds) are a ready schema for kills/min, deaths and win rate. Damage taken is the sum of HP drops.
  - The attribution rules can be copied as written: killer byte at death; 6-s last-hit credit for falls and self-kills; burn damage credited to whoever set the fire; a Deathmatch suicide or teamkill costs a kill.
  - The pitfalls carry over as checks for the harness:
    - the retail killer byte goes stale;
    - burn, lava and sinking drains bypass the damage function;
    - wreck blasts are not hits;
    - hits between computer cars are quartered;
    - replays must not count twice.
  - Use attack codes 0-13 so the results compare with OpenTM2's online stats.
- **N13 / F2 (difficulty).** Medium; knowledge. The game's difficulty is a 3-value byte (settings `+36`); endings need Medium or Hard; Survival forces Hard. Other numbers: tournament lives (3 for players, 1 for computer cars), the max-special-damage list, quartered AI-on-AI hits. The AI formulas themselves are in subsystem 10.
- **N4 (debug freeze stops the AI). Low; a technique to try.** Each frame, write the computer cars' frozen field (stats +0x1C); they may stop like after a freeze missile. `TM2PC_FEAT_DEBUG=2` (computer cars held at 1 HP) is a cheap way to test kills.
- **N7-N10 (fire). Medium; knowledge and tooling.** The burning flag (state +0x1A) and burn timer (stats +0x22) are the car-on-fire state that car fire effects key on. Holding them, as `TM2PC_TEST_BURN` does, gives a steady burning car for visual tuning.
- **N15 / N17 / N18 (levels). Medium; tooling to port.**
  - The level ids, hazards and destructibles; the Eiffel flag; the LA quake records.
  - The section-grid technique: sample the game's own section lookup on a 200-unit grid.
  - The teleport and grid-scan probes; Santa as PC-only content on Antarctica.
- **N16 / F9 (prototype enemies). Medium; knowledge.** Car type codes; which specials any car can fire (`0x6BBA`) and which need their car file loaded (`0x2B22`); the special damage ranking.
- **D9 / F6 / D10 (imported cars and car slots). Low to medium; knowledge.**
  - Car-select order and type-code order differ.
  - The ending table is indexed by car-select index; Dark Tooth (14) has no ending.
  - OpenTM2 gives mod characters endings by uid instead of adding car slots.
- **N12 / F1 (online). Low; knowledge.**
  - Online results count only when two machines report the same result.
  - The counters are rollback-safe.
  - The unlock flags are kept out of the synchronised state, which is a lesson for any per-PC option the mod adds online.
- **F4 (far camera view). Low; tooling.** The `TM2PC_CAM_TRACE` columns (view, camera, look-at, car, yaw).
- **Features the PC mod lacks entirely:**
  - profiles and persistent unlocks (Sweet Tooth and Minion would need the PC's equivalent of `D_80180D04/05`);
  - achievements and a stats screen;
  - a kill feed;
  - Deathmatch, Juggernaut, Gun Game, Hunted, King of the Hill, teams and sudden death;
  - tournament saves.

  An external stats tracker in the test kit is cheap. A kill feed could reuse the mod's HUD text and name tags. The game modes are XL.
- **Adopting or contributing.** OpenTM2 already uses PC-version data (Santa). The TM2 PC mod's PC-layout findings could be offered back.
- **What does not carry over.** Code reuse is limited to generic, MIT-licensed parts, such as the crash-safe INI save and the SipHash check pattern for kit outputs.

## Open questions

1. Does the PC car object keep these stats-block fields: killer +0x07, frozen +0x1C, burn time +0x22, HP +0xA4, speed cap +0xB8? Pilot 01 found acceleration 4 bytes off (`+0xA8` against `+0xAC`), right next to HP.
2. Does the PC use one car object type for humans and computer cars (`$CAR` `0x5030A8`)? Where are its state and weapons blocks?
3. Does the PC carDestroyed leave the killer byte stale, as the PS1 does?
4. Does the PC version also quarter hits between computer cars, credit lightning to the last taser user, and stop ground fires at 5 HP?
5. Does the stock PC game keep any progress (files, registry)? Are there PC equivalents of the Sweet Tooth and Minion flags?
6. Is Santa (516 #2) placed and killable in the stock PC Antarctica?
7. Does the PC damage function have the same callers (ram, crush, weapon hit, splash, arcs, specials, wreck blasts)?
8. What is settings `+20`? OpenTM2 writes 0 there after a scripted loss (`options.c:16035`).
9. Which cars fire projectile types 43, 49, 51 and 61? Is Sweet Tooth's special booked as napalm?

## Task checklist for a future session

- [ ] 1. From the "Car record fields" table, list the PC candidates at car `+0x138` plus 0x07 (killer, s8), 0x1C (frozen, s16), 0x22 (burn time, s16), 0xA4 (HP, s32; also try 0xA0, because of pilot 01's 4-byte shift) and 0xB8 (speed cap). Add them to `rosetta/README.md` as "lead".
- [ ] 2. With the scripted kit (read-only), read those fields for every car object each frame in a 1-player match. Confirm that HP drops on hits, the killer byte equals the killer's slot at death, frozen goes non-zero after a freeze missile, and burn time changes after napalm. Record each with its confidence.
- [ ] 3. Find the PC car-slot field, the human/computer index and the object-id scheme (humans, computer cars, pedestrians at 6000 and up).
- [ ] 4. Statically find the PC carApplyDamage: the function that subtracts from HP and writes the killer byte. Confirm its five parameters (Watcom: EAX, EDX, EBX, ECX, then the stack).
- [ ] 5. List its PC callers and match each to the PS1 caller set in this note. Write a table of PC call site against attack code.
- [ ] 6. Find the PC carDestroyed, pickupApply (ids 401-430 and 441-470), weapon hit and groundFiresUpdate (minus 1 HP, floor of 5).
- [ ] 7. Build N14 metrics v1 in the kit:
  - [ ] a `MatchCar`-like tally and a `MatchKill`-like list (attack 13 where unknown);
  - [ ] death-edge detection and killer attribution with the 6-s last-hit rule;
  - [ ] damage taken from HP drops, with respawn refills excluded;
  - [ ] time in game frames; output as JSON.
- [ ] 8. Guard the pitfalls:
  - [ ] accept a killer byte only if it changed since that car's last death or matches its last hitter;
  - [ ] clamp wreck HP at 0;
  - [ ] tag burn and lava drains;
  - [ ] note the quartered damage between computer cars.
- [ ] 9. Optional N14 v2: a code-cave event ring buffer at the PC carApplyDamage and carDestroyed entries (victim, amount, attacker, return address, frame), read by the kit, for exact attacks.
- [ ] 10. N10: once the offsets are verified, hold a car's burning flag and timer through the documented debug path, for car-fire visual tests.
- [ ] 11. N4: in a debug build, set the computer cars' frozen field each frame. Check whether they stop driving and firing.
- [ ] 12. N18: find the PC section lookup (pilot 04's `.GRP` loader) and sample it on a 200-unit grid, as `TM2PC_LA_DEBUG` does.
- [ ] 13. Check Santa in the stock PC Antarctica: find the target-state function and kinds 514, 516 and 517.
- [ ] 14. Find the PC difficulty, mode, level and human-count fields (settings `+36`, `+0`, `+24`, `+4`). Cross-check with pilot 02 and the kit's `0x510DC4`, `0x510DB0` and `0x510DAC`.
- [ ] 15. Once the decomp is attached (H01), confirm `GAME_EVENTS.md`, `RETAIL_BUGS.md` 7, `AI_VS_AI.md` 3 and `CAR_STATS.md` 6 against the claims here.
