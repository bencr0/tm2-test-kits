# Pilot: OpenTM2's PlayStation knowledge, found in the 1997 PC exe (weapons, specials and damage numbers)

**Verdict: the weapon code transfers almost one to one. The PC exe keeps the PlayStation weapon block at the same
offsets, uses the same weapon ids, energy-attack kinds and projectile type codes, and fires the same damage per shot
wherever OpenTM2 gives a number: fire missile 7, homing 10, Minion's freeze missile 7, Shadow's blast 25, and the
PlayStation's "most damage on one car" for all 8 specials checked (Roadkill's boomerang does 10 on the way out and 40 on
the way back). The per-car special recharge and maximum also match. Timers that move by the frame's tick count run in
60 Hz ticks, three per PlayStation frame, so their PC values are 3 times OpenTM2's number (Sweet Tooth's recharge of 360
frames is 1080 ticks, Thumper's 1600 are 4800). Counters that step once per frame count frames, like OpenTM2's numbers:
projectile life (50 and 200, as in OpenTM2), bullet life, the gun cooldown and the LA quake's time. The special numbers
are not a data table: like the car stats, each one is an immediate operand in the code, so the patch points are known.
The machine guns keep the retail coin flip per bullet, and the PC bullet lives 15 frames, which is OpenTM2's "25%
farther, as in the PC version". All three retail bugs looked for have their mechanism in the PC exe. The Los Angeles
quake keeps its end time in a signed byte, in code identical to the PlayStation's. Shadow and the remote bomb share one
splash function that doubles its 25-point base for a car standing on a polygon surface: very likely the "slanted
surfaces" bug. The ricochet bomb spares its owner only for a time window (3 seconds for a player, 5 ticks for a computer
car) and never checks that the bomb has cleared the car.**

This was a desk check made on 2026-12-06. The exe was disassembled, not run, and nothing was patched. Facts cited from
OpenTM2 are from version 1.1.11 (MIT licence). The TM2-Decomp was not available, so every PlayStation fact here comes
from OpenTM2's own source and documents.

## What was examined

| Item | Value |
|---|---|
| File | `TM2_V148x97n_windowed.exe`, the x97n test-kit exe |
| MD5 | `c4128b3ae5cd3172788f9174036a1f13` (checked) |
| Layout | Image base `0x400000`; code `BEGTEXT` `0x410000`; data `DGROUP` `0x4E0000`; `.bss` `0x4F0000`; the TM2 PC mod's sections `.tm2mod` `0xE10000`, `.tm2code` `0x12A0000` and others |
| OpenTM2 references | Special fields and templates `src/mods/mods.c:228-248`; their stock values `assets/mods/characters/_TEMPLATE/GUIDE.txt:106-120`; weapon block, energy kinds, ricochet pool and the LA quake fix in `src/vplus/fixes.c`; projectile, splash and damage hooks in `src/profile/feat_hooks.c`; balance changes in `BALANCE_CHANGES.md` and `docs/VANILLA_PLUS.md:36-71`; special damages in `src/profile/battle.h:92-93`; block offsets and the bullet pool in the port's patch to the decomp, `decomp/patches/0001-port-hooks.patch` |
| Method | Static disassembly with Python, `pefile` and `capstone`: a linear listing of `BEGTEXT`, relocation-based cross-references, and walks of the `switch` compare trees. New scripts `tools/weap_*.py` (see [tools/README.md](tools/README.md)) |

## Findings

Addresses are virtual addresses in the x97n test-kit exe. "Human" and "AI" mean a player's car record and a computer
car's record. In the PC exe a player's weapon block is car `+0x848` and a computer car's is `+0x834`; the stats block
is `+0x138` and `+0x4EC`; the state block is `+0x9A` and `+0x68`.

| id | PS1 fact (OpenTM2 source) | PC exe location | Evidence summary | Confidence |
|---|---|---|---|---|
| F1 | The game logic steps at 20 frames per second; the frame limiter counts 60 Hz fields against a frame-rate cap (`docs/RUNTIME.md:78`) | Tick function `0x4931D4` returns word `[0x4E8300]`, set at `0x49314D`-`0x4931A4` | Ticks per frame = 60 / fps, fps held to 12 .. the cap `[0xA0365C]` (at most 60), at least 1 tick. Timers that move by the tick count (recharge, energy, taser arc, freeze, ricochet life) are 3 × OpenTM2's frame count; counters that step once per frame (projectile life, bullet life, gun cooldown, LA quake time) count frames, as OpenTM2's numbers do | high |
| F2 | Weapon block: `+0` infinite, `+5` rear fire, `+0x0B` most specials, `+0x0C` energy kind, `+0x0D` selected (8 = none), `+0x0E` ammo by weapon id (0 = specials), `+0x22` held, `+0x24` capacity, `+0x2C` frames per special (`src/vplus/fixes.c:1559`, `:1673`, `:1679-1681`, `:1718-1720`, `:5000-5001`); the block is at human `+0x7C8`, computer car `+0x808` (`decomp/patches/0001-port-hooks.patch:73-74`) | Block init `0x43807C` (`EAX` car, `EDX` block, `BL` human); callers `0x43787B` (human, `+0x848`) and `0x43AF7C` (AI, `+0x834`) | Same offsets. PC start values: 2 specials, 2 fire missiles, 1 napalm, held 5, energy kind 107. OpenTM2 states only the start's fire missiles and napalm (`src/vplus/fixes.c:1689`); 107 is not an OpenTM2 energy kind, and the PC does nothing for it (F9) | high |
| F3 | Special recharge 360 (Sweet Tooth) to 1600 (Thumper) frames, most 3 to 5 (`assets/mods/characters/_TEMPLATE/GUIDE.txt:106-107`); Twister 18 s, Hammerhead 60 s, Outlaw 2 55 s, Mr. Grimm 70 s, Thumper 80 s, Minion 18 s (`BALANCE_CHANGES.md:126,148,154,159,170,176`) | Per-car compare tree `0x438119`-`0x43831B` inside `0x43807C`: `+0x2C` recharge in ticks, `+0x0B` most, `+0x24` = 24 (10 in the default case) | 8 values exact at 3 × frames (= 60 × seconds); most 3 to 5 | high |
| F4 | `weaponTick` refills a computer car's ammo to 1 every tick (`docs/CUSTOM_BATTLE.md:597`) | `0x43F3F8`-`0x43F493` in weaponTick `0x43E6E0` | Refill for computer cars or the infinite flag: every frame, ammo[0..9] (the specials too) = 1, ammo[8] = 0 and energy = 3000; recharge counter `+0x2E` += ticks; energy `+0x30` += ticks, at most 3000 | high |
| F5 | Fire missile 7, homing 10 (`BALANCE_CHANGES.md:106-107`, `docs/VANILLA_PLUS.md:56`); Minion's freeze missile 7 (`assets/mods/characters/_TEMPLATE/GUIDE.txt:115`); type codes 10 fire, 11 homing, 12 power, 14 freeze, 15 napalm (`src/profile/feat_hooks.c:165-169`) | Pickup fire `0x444004` (`EAX` car, `EDX` weapon id, `BL` human) | `push 7` before the fire spawn, `push 0xA` before the homing spawn; the energy freeze pushes 7, a match by analogy with Minion's; the spawns write the same type codes. Power 15 and napalm 10 have no OpenTM2 number | high |
| F6 | Projectiles: 16 records, type `+0x02`, damage `+0x0A`, shooter `+0x42` (`src/profile/feat_hooks.c:24-27`, `:153`, `:160`); life "most 50; the spiral and boomerang 200", speed limit 150 (`assets/mods/characters/_TEMPLATE/GUIDE.txt:109-111`) | Pool of 16 × `0x4BC` bytes at `0x4F11DC`; 13 spawn functions `0x413F4C`-`0x4146F8` | Same count and the same three offsets (records are 1212 bytes, not 980); life 50 and 200, lowered by 1 per frame as in OpenTM2; speed at most 150 | high |
| F7 | Most damage on one car: Thumper 47, Mr. Grimm 40, Roadkill 40, Minion 37, Shadow 25, Outlaw 2 20, Warthog 18, Sweet Tooth 15, Axel 15, Spectre 12 (`src/profile/battle.h:92-93`); the boomerang turns back after 300 (`assets/mods/characters/_TEMPLATE/GUIDE.txt:120`) and returns to its car (`src/vplus/vplus.c:134`) | Special-fire cases in weaponFireSelected `0x4401FC` (car tree from `0x440621`); the boomerang's turn-back in the projectile update (`0x415228`-`0x415316`) | Damage pushes: Sweet Tooth 15, Warthog 3 × 6, Mr. Grimm 40, Spectre 12, Axel 15, Minion 3 × 10 + 7; Roadkill 10 out and 40 back (`cmp eax,0x12c`, then `shl ecx,2`); Thumper's case not read | high |
| F8 | Taser reach 80 and arc 40; Axel's shockwave radius 800 and height 200 (`assets/mods/characters/_TEMPLATE/GUIDE.txt:112-114`); the retail taser hits "2 totaling 20" (`BALANCE_CHANGES.md:155`) | Outlaw 2 case `0x440820`; arc update `0x447748` (run each frame through the mod's gate `0xE128B0`, called at `0x413270`); Axel case `0x441E1D` | `cmp eax,0x50`; arc timer `0x78` = 120 ticks = 3 × 40; a hit of 10 when the arc starts and another when it ends; `cmp eax,0x320`, `cmp eax,0xC8`, damage 15 | high |
| F9 | Energy-attack kinds 100 freeze, 101 mines, 102 napalm, 103 shield, 104 jump, 105 invisibility, 106 volley (`src/vplus/fixes.c:1355`, `:5000`, `:5165`); HUD messages "Enemies: 1".."Enemies: 12", then "Missiles Loaded" 13, "Homers Loaded" 14 (`src/vplus/fixes.c:3386-3387`) | Dispatch `0x443C75` in `0x44342C`, table `0x44340C`; message table `0x4E68AC` | `lea eax,[ecx-0x64]; cmp eax,7`; 107 = none (the init value); messages 51-55, 57 and 58 name the seven energy attacks (58 is posted only by the mod's code); 13 and 14 match | high |
| F10 | The energy jump costs 120 (`BALANCE_CHANGES.md:166`) | Costs inside the energy cases; cap `0x43F48C`; the mod's volley handler `0x12AE000` | Jump and mines 360 (= 3 × 120); freeze, napalm, shield and invisibility 1200; volley 2700 on the original path, a full bar and three missiles on the mod's path; full energy 3000 | medium |
| F11 | The ice freeze lasts 300 ticks (`assets/mods/characters/_TEMPLATE/GUIDE.txt:116`); the frozen flag is "state.frozen +0xA9", an ice freeze is the word `+0x168`; the tornado (state `+0x16`, `+0xB2`) and the claw (state `+0x1D`, `+0xB9`) freeze for 60 ticks (`src/vplus/fixes.c:1563-1568`, `:1575`, `:1631-1632`) | Projectile hit `0x4127FD`-`0x412871`; countdown `0x415FAC` (human), `0x422F3A` (AI); tornado `0x44BF5B`-`0x44BFB9`; claw `0x431EC2`-`0x431EEF` | Type 14 sets a 300-tick timer at stats `+0x1A` and the ice word at stats `+0x1C` (human `+0x154` = PS1 `+0x168`); frozen flag at state `+0x0D` (human `+0xA7`); 60-tick freezes set state `+0x16` (`+0xB0`) and `+0x1D` (`+0xB7`) | high |
| F12 | Machine guns: a 50% chance of full damage per connecting bullet (`BALANCE_CHANGES.md:108`, `docs/VANILLA_PLUS.md:61`); a player's bullet lives 12 frames, a computer car's 15, and the PC version's fly 25% farther (`docs/VANILLA_PLUS.md:62`, `BALANCE_CHANGES.md:88`); 40 bullet records (`decomp/patches/0001-port-hooks.patch:284-285`) | Bullet spawn `0x412DC4` (40 × `0x38` at `0x4F0910`); move and hit `0x412FB8`; gun fire `0x443C9C` | `call rand; test al,1; je` before the damage call; life 15 for a player and 20 for a computer car (id 50 and up): 12 × 1.25 = 15; 40 records on both | high |
| F13 | Shadow's special and the remote bomb do extra damage on slanted surfaces, otherwise 25 at most (`BALANCE_CHANGES.md:22`, `:113`, `:141`); one splash function serves remote bombs and Shadow, `(pos, owner, big)` (`src/profile/feat_hooks.c:199-202`); blast 25, radius 75 (`assets/mods/characters/_TEMPLATE/GUIDE.txt:118-119`) | Splash `0x449F10`; Shadow's call `0x44229B` (`BX`=0); four calls for remote bombs and mines (`BX`=1) in four functions; a fifth direct call `0x446478` (`BX`=0) | Radius 75 or 100; damage = 25 − d/4, or 50 − d/4 when the target's state `+0x0A` is set; that flag means "a wheel rests on a polygon surface" | medium |
| F14 | The LA quake's finale end time is kept in a signed byte, so a quake whose lanes finish after frame 107 skips its finale; event `+1` alive, `+6`/`+7` lanes done, `+10` time, finale 20 frames, events 1 and 2 (`docs/VANILLA_PLUS.md:36`, `src/vplus/fixes.c:669-697`) | Level 1 events update `0x4116B0` (records 1-2 of `0xC4` bytes at `0x4F0420`); the bug at `0x41190D`-`0x41194B` | Identical code: `movsx` of byte `+2`, `add al,0x14`, byte store, compare with the time at `+0xA`, clear `+1` | high |
| F15 | The ricochet bomb hits its own car right after launch, when fired while driving fast (`BALANCE_CHANGES.md:112`, `src/vplus/vplus.c:101-103`); OpenTM2's own pool, the retail one "moved and grown" (`src/vplus/fixes.c:2922`), is "n slot pointers, then n shots of 48 bytes, life at +4" (`src/vplus/fixes.c:2933`) and holds 64 with 16 cars, where it "was 32" (`BALANCE_CHANGES.md:46`); the PlayStation's size is not stated | Fire case `0x4427B3`; owner checks `0x44AF7B`-`0x44AF9C` (computer cars) and `0x44B9A9`-`0x44B9CA` (players); pool at `0x4FF8A8` | Same table shape with 10 slots; life starts at 1200 ticks; the owner is skipped only while life > 1195 (AI owner) or > 1020 (player owner), with no distance test | medium |
| F16 | Weapon hit `sub_800DC65C(hit, kind, sub, amount, dir, shooter)`, hit 6000 and up = a pedestrian; car damage `sub_800E5628(victim id, amount, dir, type, attacker)` (`src/profile/feat_hooks.c:138`, `:193`, `:261`) | Weapon hit `0x415D1C` (`ret 8`); car damage `0x4210E4` | Same argument shapes (four registers plus two or one stack arguments); the pedestrian split at 6000 | high |
| F17 | PC only: the TM2 PC mod's hooks in this code | A selection: `0x412832`, `0x41284B`, `0x412A8A`, `0x413E90`, `0x415990`, `0x415FEA`, `0x422F65`, `0x43785C`, `0x43F4A3`, `0x44229B`, `0x442303`, `0x442849`, `0x443C7B`, `0x443424`, `0x44A041`, `0x44A1C3`, `0x44AE8F`, `0x44B130`, `0x41325E`-`0x413270`, `0x46C855`-`0x46C8BC`; the other sites are listed under F17 | Read from the patched instructions and the mod's code | high |
| F18 | PC only: pilot 01's unknown stats fields `+0x44` and `+0xD4`-`+0xD8` | Gun fire `0x443E1E`-`0x443E68`; pickup launch height in `0x444004` | Machine-gun muzzle offset x, y, z = stats `+0xD4`, `+0xD6`, `+0xD8` (x mirrored each shot); launch height = car z + stats `+0x44` + 8, with `+0x44` set per car (0 Axel to 66 Minion) | medium |

### F1. The tick: 60 Hz ticks for the timers, frames for some counters

`0x4931D4` is called from 308 places (307 in the original code, 1 in the mod's). It returns the number of 60 Hz ticks
that one frame stands for. The frame function computes it from the measured frame rate:

```
0049314d mov eax, 0xf4240          ; 1,000,000 / elapsed -> fps
00493154 div edi
00493162 cmp esi, 0xc              ; fps at least 12 ...
00493170 mov ecx, dword ptr [0xa0365c]   ; ... and at most this cap
0049318c mov eax, 0x3c             ; ticks = 60 / fps
00493193 div ebx
0049319b mov dword ptr [0x4e8300], eax
004931a4 mov dword ptr [0x4e8300], 1     ; at least 1
004931d4 mov ax, word ptr [0x4e8300]     ; the getter
```

OpenTM2 says the PlayStation game steps at 20 frames per second. It describes the PlayStation frame limiter in the
same terms as this code: 60 Hz fields, "a cap of 20 frames per second (`gp+20`) and a base of 60"
(`docs/RUNTIME.md:78`). A PlayStation frame is therefore 3 PC ticks.

That ratio holds only for timers that add or subtract the tick count each frame. Their PC values are 3 times OpenTM2's
frame numbers:

- the special recharge (F3; `0x43F42D`) and the energy with its costs (F4, F10; `0x43F482`);
- the taser's arc (F8; `0x447AAC`), the freeze (F11; `0x415FB1`) and the ricochet bomb's life (F15; `0x44B446`).

Other counters change by 1 per frame, so their values are frame counts, like OpenTM2's:

- projectile life (F6): `dec word ptr [esi + 4]` at `0x415325` and `0x4153E1`, so the PC's 50 and 200 are OpenTM2's
  frame counts one to one;
- bullet life (F12; `0x413169`: 15 frames for a player, where the PlayStation has 12), the machine-gun cooldown
  (`0x443DF1`) and the LA quake time (F14; `0x41197E`).

The projectile update mixes the two kinds. It scales the speed by 20 / fps, as the steering does with the turn (F6),
but it lowers the life and adds the speed-up of 5 once per frame:

```
0041534f add word ptr [esi + 6], 5         ; speed +5 per frame, up to 150
0041535c mov edx, dword ptr [esp + 0x28]   ; the speed
00415360 lea eax, [edx*4]
00415367 add edx, eax                      ; 5 x speed
00415369 call 0x4931dc                     ; the fps
0041536e shl edx, 2                        ; 20 x speed
00415378 idiv ebx                          ; / fps: the distance moved this frame
004153e1 dec word ptr [esi + 4]            ; life -1 per frame
```

So a missile's life is a number of frames, while its speed is per twentieth of a second. At 60 fps a missile flies for
a third of the time at the same speed, so it covers a third of its 20 fps distance. This was worked out from the code,
not tested in game.

Because `60 / fps` is an integer division, the game clock runs slow at frame rates that do not divide 60. At 45 fps a
frame is 1 tick, so a second of play is 45 ticks. This follows from the code; it has not been measured.

### F2. The weapon block has the PlayStation layout

`0x43807C` sets up a car's weapon block. It reads the car type from car `+0x90` (human) or `+0x30` (AI), then
writes the common start values:

```
004380dd mov word ptr [edx + 0xe], 2      ; specials held
004380e3 mov word ptr [edx + 0x10], 2     ; ammo[1] fire missiles
004380e9 mov word ptr [edx + 0x18], 1     ; ammo[5] napalm
00438101 mov word ptr [edx + 0x22], 5     ; held, all kinds
00438107 mov byte ptr [edx + 0xc], 0x6b   ; energy kind 107: none
0043810b mov word ptr [edx + 0x30], 0xbb8 ; energy 3000
```

OpenTM2 documents the PlayStation block as "ammo[kind] s16 at +0x0E (kind = the weapon id, 0 the specials), held at
+0x22, capacity at +0x24, selected at +0x0D (8: none)" (`src/vplus/fixes.c:1718-1720`). It also names `+0x0B` as the
most specials (`:1673`), `+0x2C` as frames per special (`:1681`), `+0` as the infinite flag (`:1559`), and the record
offsets `+0x7D4` and `+0x7CD` as the energy kind and the rear-fire flag (`:5000-5001`). On the PlayStation the human
block is at `+0x7C8`, so those are block `+0x0C` and `+0x05`. The PC uses every one of these offsets the same way:
weaponTick selects the special when `+0x0D` is 8 or more (`0x43F463`-`0x43F479`), pickup fire picks the rear launcher
from block `+5`, and the energy dispatch reads its kind from `+0x0C`. Two of the start values match OpenTM2: "the
start's 2 fire missiles and napalm (ammo[1], ammo[5])" (`src/vplus/fixes.c:1689`). OpenTM2 does not state the others:
2 specials, 1 napalm, held 5 (2 + 2 + 1) and energy kind 107. 107 is not one of OpenTM2's energy kinds (100-106);
"none" is the PC reading, because the PC's energy dispatch does nothing for it (F9).

The records around the blocks differ. OpenTM2's patch to the decomp gives the stats, state and weapon blocks as human
`+0x14C`, `+0x9C`, `+0x7C8` and computer car `+0x4FC`, `+0x6C`, `+0x808` (`decomp/patches/0001-port-hooks.patch:73-74`).
The PC's are `+0x138`, `+0x9A`, `+0x848` and `+0x4EC`, `+0x68`, `+0x834`. Every offset inside a block that this
pilot checked is the same on both.

### F3. Special recharge and maximum per car

After the common writes, a compare tree on the car type (`0x438119`-`0x43831B`) writes three fields per car:

```
00438158 mov word ptr [edx + 0x24], 0x18   ; Sweet Tooth and Minion: capacity 24
0043815e mov byte ptr [edx + 0xb], 5       ; most specials 5
00438162 mov word ptr [edx + 0x2c], 0x438  ; recharge 1080 ticks
...
004381d8 mov word ptr [edx + 0x24], 0x18   ; Thumper
004381de mov byte ptr [edx + 0xb], 5
004381e2 mov word ptr [edx + 0x2c], 0x12c0 ; 4800 ticks
```

| Car (type) | Case | Most (`+0x0B`) | Recharge (`+0x2C`, ticks) | Seconds | OpenTM2 (PlayStation) |
|---|---|---|---|---|---|
| Sweet Tooth (`0x10`) | `0x438158` | 5 | 1080 | 18 | 360 frames (`assets/mods/characters/_TEMPLATE/GUIDE.txt:106`) |
| Hammerhead (`0x20`) | `0x43816D` | 5 | 3600 | 60 | 60 s (`BALANCE_CHANGES.md:148`) |
| Outlaw 2 (`0x30`) | `0x438182` | 3 | 3300 | 55 | 55 s (`:154`) |
| Warthog (`0x40`) | `0x43816D` | 5 | 3600 | 60 | |
| Mr. Grimm (`0x50`) | `0x438197` | 3 | 4200 | 70 | 70 s (`:159`) |
| Grasshopper (`0x60`) | `0x4381AC` | 5 | 2100 | 35 | |
| Thumper (`0x70`) | `0x4381D8` | 5 | 4800 | 80 | 1600 frames (`assets/mods/characters/_TEMPLATE/GUIDE.txt:106`); 80 s (`:170`) |
| Spectre (`0x80`) | `0x4381EA` | 4 | 2100 | 35 | |
| Roadkill (`0x90`) | `0x4381AC` | 5 | 2100 | 35 | |
| Twister (`0xA0`) | `0x4381FC` | 3 | 1080 | 18 | 18 s (`:126`) |
| Axel (`0xB0`) | `0x4381AC` | 5 | 2100 | 35 | |
| Mr. Slam (`0xC0`) | `0x43820E` | 3 | 3000 | 50 | |
| Shadow (`0xD0`) | `0x438227` | 5 | 1200 | 20 | |
| Minion (`0xE0`) | `0x438158` | 5 | 1080 | 18 | 18 s (`:176`) |
| Dark Tooth (`0xF0`) | `0x4381AC` | 5 | 2100 | 35 | |
| any other code | `0x438239` | 5 (and capacity `+0x24` = 10, not 24) | (not written) | | |

Eight PlayStation values match exactly (for seven cars: Thumper's is given in frames and in seconds), and the most
specials stay in OpenTM2's "3 .. 5" (`assets/mods/characters/_TEMPLATE/GUIDE.txt:107`). Mr. Slam's case also calls `0x44C81C`.

Several cars share one case: Sweet Tooth and Minion; Hammerhead and Warthog; Grasshopper, Roadkill, Axel and Dark
Tooth. An in-place patch of one immediate changes every car in its case.

**The stats-block fields `+0x2A`, `+0x0E` and `+0x02` are not the recharge or the maximum.** The per-car recharge
and maximum live in the weapon block and are written by this code, not copied from the stats block. Pilot 01's values
for those stats fields do not follow these numbers, so their meaning stays open.

### F4. Recharge, refill and energy each frame

weaponTick (`0x43E6E0`) runs once per car per frame. For a computer car, or when the block's infinite flag is set, it
first refills every ammo count to 1:

```
0043f3f8 cmp dword ptr [ebx], 0        ; infinite flag
0043f3fb jne 0x43f404
0043f3fd cmp byte ptr [esp + 0x3c], 0  ; a player's car: no refill
0043f402 jne 0x43f428
0043f40c mov word ptr [eax + 0xc], 1   ; loop: ammo[0..9] (+0x0E..+0x20) = 1
0043f416 mov word ptr [ebx + 0x32], 0x3de   ; +0x32 = 990
0043f41c mov word ptr [ebx + 0x30], 0xbb8   ; energy = 3000, a full bar
0043f422 mov word ptr [ebx + 0x1e], 0       ; ammo[8] = 0
0043f428 call 0x4931d4                 ; recharge
0043f431 add esi, eax                  ; +0x2E += ticks
0043f43b cmp si, dx                    ; reached +0x2C?
0043f440 inc word ptr [ebx + 0xe]      ; one more special
0043f45a movsx ax, byte ptr [ebx + 0xb]; capped at the most
0043f482 add word ptr [ebx + 0x30], ax ; energy += ticks
0043f48c cmp eax, 0xbb8                ; at most 3000
```

This is OpenTM2's "the AI's ammo is refilled to 1 every tick by `weaponTick`" (`docs/CUSTOM_BATTLE.md:597`).
A full energy bar is 3000 ticks, 50 seconds.

The refill does more than OpenTM2 says. The loop includes ammo[0], the specials, and every frame the branch also sets
the energy to 3000, `+0x32` to 990 and ammo[8] to 0. So a computer car, and a player in infinite mode, never runs out
of pickup ammo, specials or energy.

### F5. Pickup weapons: the same damage per shot

`0x444004` fires the selected pickup weapon. Each case pushes the damage and calls a spawn function:

```
00444404 push 7                 ; fire missile: 7
00444418 call 0x413f4c
0044416d push 0xa               ; homing missile: 10
00444181 call 0x414458
0044432a mov ecx, 0xf           ; power missile: 15
0044433b call 0x414178
0044424e cmp byte ptr [eax + 9], 0
00444254 push 0x1e              ; napalm with block +9 set: 30
00444268 call 0x414618
0044426f push 0xa               ; napalm: 10
00444283 call 0x414530
004444e1 push 7                 ; freeze missile (energy kind 100): 7
004444f5 call 0x414114
```

The fire and homing values are the retail ones that Vanilla Plus swaps to 10 and 7 (`BALANCE_CHANGES.md:106-107`,
`docs/VANILLA_PLUS.md:56`). The energy freeze's 7 is a match by analogy: OpenTM2's 7 is "Minion's freeze missile's
damage" (`assets/mods/characters/_TEMPLATE/GUIDE.txt:115`), which the PC's Minion case also pushes (`0x442600 push 7`, F7). The spawn functions
write OpenTM2's type codes (`src/profile/feat_hooks.c:165-169`): 10 fire, 11 homing, 12 power, 14 freeze, 15
napalm. The fire missile is the homing spawn with two fields overwritten:

```
00413f52 call 0x414458                    ; homing spawn: type 11, life 50, speed 150, turn 50
00413f62 mov ebx, 0xa
00413f67 mov word ptr [edx + 0x4f11e4], bx  ; turn 10
00413f6e mov word ptr [edx + 0x4f11de], bx  ; type 10
```

OpenTM2 gives no number for the power missile or the napalm. Its Gun Game list orders the weapons by damage and puts
the power missile above "the remote bomb (25 near)" (`src/vplus/fixes.c:5391-5393`), while the PC power missile
spawn gets 15. The projectile's hit passes its `+0x0A` damage straight to the weapon hit (`0x415972`-`0x415990`,
through the mod's hook `0xE154A0`), so where a stronger power missile would get its extra damage is open. What block
`+9` means (it unlocks a 30-point napalm) is not known.

### F6. The projectile pool and the special fields 3 to 5

The pool holds 16 records of `0x4BC` bytes at `0x4F11DC` (the napalm spawn checks `cmp eax, 0x4bc0`). OpenTM2
gives the PlayStation pool as 16 records of 980 bytes, with the type at `+0x02`, the damage at `+0x0A` and the shooter
at `+0x42` (`src/profile/feat_hooks.c:24-27`, `:153`, `:160`). The PC records are larger, but those three offsets are
the same:

```
004144bb mov word ptr [ecx + 2], 0xb     ; type 11
004144c6 mov word ptr [ecx + 4], 0x32    ; life 50
004144cc mov word ptr [ecx + 6], 0x96    ; speed 150
004144d6 mov word ptr [ecx + 8], 0x32    ; turn 50
004144e3 mov word ptr [ecx + 0xa], ax    ; damage (the pushed argument)
004144ea mov word ptr [ecx + 0x42], ax   ; owner
```

| Spawn | Shot | Type | Life `+4` | Speed `+6` | Turn `+8` | Notes |
|---|---|---|---|---|---|---|
| `0x414458` | homing missile | 11 | 50 | 150 | 50 | |
| `0x413F4C` | fire missile | 10 | 50 | 150 | 10 | the homing spawn, retyped |
| `0x414178` | power missile | 12 | 50 | 150 | | damage in `ECX` |
| `0x414114` | freeze missile | 14 | | 50 | 15 player, 4 computer car | |
| `0x414530` | napalm | 15 | 150 | 30 | 15 player, 7 computer car | `+0x46` = 100 |
| `0x414618` | napalm (block `+9`) | 15 | 150 | 75 | 50 | `+0x46` = 100 |
| `0x4146F8` | Warthog's and Minion's shot | 41 | 100 | 150 | 35 | |
| `0x414000` | Mr. Grimm | 43 | | 150 | | |
| `0x414328` | Spectre | 49 | 80 | 75 | 100 | |
| `0x413F7C` | Roadkill's boomerang | 51 | 200 | 75 | 5 | |
| `0x414244` | Sweet Tooth | 61 | 200 | 37 | 15 | |
| `0x4142AC` | a type 61 variant | 61 | 250 | 37 | 99 or 20 | purpose unknown |
| `0x4143A0` | a generic shot | 10 | 50 | 150 | | purpose unknown |

The types 41, 43, 49, 51 and 61 are the special codes OpenTM2 uses for these cars' shots
(`src/profile/feat_hooks.c:170-171`). Life matches "most 50; the spiral and boomerang 200" and no speed exceeds the
limit of 150 (`assets/mods/characters/_TEMPLATE/GUIDE.txt:109-110`). The life counts frames, as in OpenTM2: the projectile update lowers it by 1 each
frame (`0x415325`, `0x4153E1`). The speed grows by 5 per frame up to 150 (`0x41534F`, `0x415356`). The projectile
steering at `0x4147C8` scales the turn by `20 / fps`, and the update scales the speed the same way (F1).

`+0x46` = 100 in the two napalm spawns is not a burn time. Its only reader in the projectile code moves the shot along
its third coordinate, 16 units a frame, until the 100 are used up:

```
00415400 mov eax, dword ptr [esi + 0x44]
00415403 sar eax, 0x10                       ; word +0x46
00415406 cmp eax, 0x10
0041540b mov eax, dword ptr [esi + 0x34]     ; the shot's object
0041540e sub dword ptr [eax + 0xf0], 0x10    ; coordinate +0xF0 -= 16
00415415 sub word ptr [esi + 0x46], 0x10     ; +0x46 -= 16
00415423 sub dword ptr [edx + 0xf0], eax     ; (the last few units)
00415429 mov word ptr [esi + 0x46], 0
```

So `+0x46` is a 100-unit offset along `+0xF0`, probably the height: the pickup launch adds the launch height to the
same third coordinate (F18). Its match with OpenTM2's burn time of 100 frames (`assets/mods/characters/_TEMPLATE/GUIDE.txt:117`) is a coincidence.

### F7. Special damage per car

weaponFireSelected (`0x4401FC`) dispatches the special (weapon id 0) through a car-type tree at `0x440621`. The cases
that fire a projectile push its damage just before the spawn call:

```
00440747 push 0xf        ; Sweet Tooth: 15
0044076a call 0x414244
00440dfc push 6          ; Warthog: 6, three times (0x440e87, 0x440f18)
00440e24 call 0x4146f8
00441071 push 0x28       ; Mr. Grimm: 40
0044108e call 0x414000
00441ab5 push 0xc        ; Spectre: 12
00441ada call 0x414328
00441c24 push 0xa        ; Roadkill: 10
00441c44 call 0x413f7c
004424bc push 0xa        ; Minion: 10, three times (0x442548, 0x4425e5) ...
004424eb call 0x4146f8
00442600 push 7          ; ... and a freeze missile of 7
00442618 call 0x414114
```

| Car | PC damage | OpenTM2 "most damage on one car" (`src/profile/battle.h:92-93`) |
|---|---|---|
| Sweet Tooth | 15 | 15 |
| Warthog | 3 × 6 = 18 | 18 |
| Mr. Grimm | 40 | 40 |
| Spectre | 12 | 12 |
| Axel | 15 (F8) | 15 |
| Minion | 3 × 10 + 7 = 37 | 37 |
| Outlaw 2 | 2 hits of 10 (F8) | 20 |
| Roadkill | 10 out, 10 × 4 = 40 back | 40 |

All eight agree. Roadkill's case pushes 10, and the projectile update multiplies that by 4 when the boomerang turns
back. A boomerang (type `0x33`) with no target measures its distance from its launch point (`+0x28`/`+0x2C`/`+0x30`)
on the longest axis, in units of 8:

```
00415216 cmp dword ptr [esi + 0x38], 0       ; a target?
0041521a je 0x415228                         ; no:
0041522d cmp eax, 0x33                       ;   a boomerang?
004152ee sar eax, 3                          ;   longest-axis distance / 8
004152f1 cmp eax, 0x12c                      ;   past 300?
004152f8 mov word ptr [esi + 8], 0x1e        ;   turn 30
004152fe mov eax, dword ptr [esi + 0x3c]     ;   the object it came from
00415305 mov word ptr [esi + 6], 0x32        ;   speed 50
0041530b add eax, 0xe8                       ;   that object's position ...
00415310 shl ecx, 2                          ;   damage x 4
00415313 mov dword ptr [esi + 0x38], eax     ;   ... becomes the target
00415316 mov word ptr [esi + 0xa], cx
```

The 300 is OpenTM2's `special_turn_back` of 300 (`assets/mods/characters/_TEMPLATE/GUIDE.txt:120`). The object at `+0x3C` is the second stack argument
of the boomerang spawn (stored at `0x413FF2`). Roadkill's case pushes it at `0x441C19` from the local that holds the
firing car's object (`0x4404C7 call 0x45AE24`, which returns `[0x503088 + 4 × index]`; computer cars use
`0x45AE2C`). So the boomerang turns back toward its own car, as in OpenTM2: it "returns to his car"
(`src/vplus/vplus.c:134`). It does 10 on the way out and 40 on the way back, OpenTM2's 40. While the boomerang has a
target, it homes on it (turn 5) and the turn-back test is skipped.

Hammerhead's case (`0x440817`) fires nothing: it only adds a special back. Shadow's case is `0x442226` (F13).
Grasshopper's (`0x44111A`), Thumper's (`0x4418B2`; 47 in OpenTM2's list), Twister's (`0x441CD1`) and Mr. Slam's
(`0x4421A6`) were not read.

### F8. The taser and Axel's shockwave

Outlaw 2's case (`0x440820`) looks for a target within the taser's reach, then starts an arc in a table of 20-byte
records at `0x4FF7F0`:

```
004409b5 sar eax, 3                         ; distance / 8
004409bc cmp eax, 0x50                      ; reach 80
00440bba mov ebx, 0x78                      ; arc time 120 ticks = 3 x 40 frames
00440bc9 mov word ptr [edx + 0x4ff7fc], bx
00440cc9 mov eax, 0x27                      ; its sound
```

The arc update deals the hit. It is `0x447748` (`sub esp, 0x124` at `0x44774D`), which the per-frame weapon-object
function `0x41321C` runs through the mod's gate `0xE128B0` (called at `0x413270`). For each arc it hits for 10 when the
arc starts (timer `0x78`) and again when the timer reaches 0 or less, then counts the timer down by ticks:

```
00447a65 cmp eax, 0x78                       ; timer 120: the arc has just started ...
00447a68 je 0x447a6e
00447a6a test eax, eax                       ; ... or it has run out
00447a6c jg 0x447aa0
00447a86 mov ecx, 2
00447a8b mov edx, 0xa                        ; damage 10
00447a9b call 0x4210e4                       ; car damage
00447aa7 call 0x4931d4
00447aac sub word ptr [edx + 0x4ff7fc], ax   ; timer -= ticks
```

That is two hits of 10, OpenTM2's retail "2 totaling 20" (`BALANCE_CHANGES.md:155`). (`0x4469BC` is not the arc
update: it cycles the selected weapon in block `+0x0D`, for weaponTick and weaponFireSelected.)

Axel's case tests every car against the shockwave's radius and height, then damages it:

```
00441e66 call 0x45c20c           ; distance between the two cars
00441e6b cmp eax, 0x320          ; radius 800
00441e8a cmp eax, 0xc8           ; height difference 200
00441eb1 call 0x421920           ; knock the car
00441ee0 mov edx, 0xf            ; damage 15
00441efa call 0x4210e4
```

These are OpenTM2's taser reach 80, arc 40, shockwave radius 800 and height 200 (`assets/mods/characters/_TEMPLATE/GUIDE.txt:112-114`).

### F9. The energy attacks

weaponFireEnergyAttack's PC version (`0x44342C`) switches on the kind in block `+0x0C`:

```
004434e6 mov ecx, dword ptr [esi + 9]   ; esi = weapon block
004434ec sar ecx, 0x18                  ; byte +0x0C: the energy kind
004434f7 cmp ecx, 0x6b                  ; 107: none
...
00443c75 lea eax, [ecx - 0x64]          ; kind - 100
00443c78 cmp eax, 7
00443c7b ja 0x12a0060                   ; the TM2 PC mod's handler for other kinds
00443c81 jmp dword ptr cs:[eax*4 + 0x44340c]
```

| Kind | Case | Energy | What it does | HUD message |
|---|---|---|---|---|
| 100 freeze | `0x443535` | 1200 | freeze missile through `0x444004` | 51 "Freeze Missile" |
| 101 mines | `0x4435D9` | 360 | `call 0x448118` with `EDX` = 101 | 52 "Mine Dropped" |
| 102 napalm | `0x443535` | 1200 | napalm through `0x444004` | 53 "Napalm Away" |
| 103 shield | `0x4436A5` | 1200 | 540 ticks in the table at `0x4FFAC8` | 54 "Shields Up" |
| 104 jump | `0x4437AD` | 360 | `call 0x421920` | 55 "Jumping Bean" |
| 105 invisibility | `0x44386E` | 1200 | `+0x34` = 360 ticks | 57 "Cloaking Activated" |
| 106 volley | `0x12AE000`, the TM2 PC mod's code, which then runs the original case `0x443903` | 2700 on the original path; a full bar and three missiles on the mod's path (F10) | Minion's volley | 58 "Minion Power!", posted only by the mod's code (`0x12AE059`); the original case posts none |
| 107 none | `0x4435B3` | | nothing | |

The kinds are OpenTM2's (`src/vplus/fixes.c:5000`, `:5165`), and 107 is the "none" value the block init writes. The
HUD message table at `0x4E68AC` has OpenTM2's layout: "Enemies: 1" to "Enemies: 12" at 1 to 12, then "Missiles Loaded"
at 13 and "Homers Loaded" at 14 (`src/vplus/fixes.c:3386-3387`). Message 56, between the jump and the cloak, is "Rear
Deployment"; what posts it was not traced.

### F10. Energy costs

Each case checks the energy, then subtracts its cost:

```
004435ef sub eax, 0x168              ; mines: 360
00443623 sub word ptr [esi + 0x30], 0x168
004437b3 sub eax, 0x168              ; jump: 360
004437ec sub word ptr [esi + 0x30], 0x168
00443766 sub word ptr [esi + 0x30], 0x4b0   ; shield: 1200
00443909 sub eax, 0xa8c              ; volley: 2700
```

OpenTM2 gives one PlayStation cost: the energy jump's 120 (`BALANCE_CHANGES.md:166`), which is 360 / 3. The other
costs have no PlayStation number in OpenTM2, so this finding is medium.

The TM2 PC mod changes the volley's cost for a player. Its handler `0x12AE000` (jump-table entry 6) takes over when the
mod's flag `[0x129C001]` or `[0x129C180]` is set, unless the attack comes through the second caller, `0x44E042`:

```
012ae023 cmp word ptr [esi + 0x30], 0xbb8    ; a full bar ...
012ae02b cmp word ptr [esi + 0x10], 0        ; ... and a fire missile,
012ae032 cmp word ptr [esi + 0x12], 0        ; a homing missile
012ae039 cmp word ptr [esi + 0x16], 0        ; and a power missile
012ae040 dec word ptr [esi + 0x10]           ; take one of each ...
012ae04c sub word ptr [esi + 0x22], 3        ; ... held -3
012ae059 mov eax, 0x3a                       ; message 58
012ae060 call 0x436040
012ae066 mov word ptr [esi + 0x30], 0xa8c    ; energy 2700 ...
012ae06c jmp 0x443903                        ; ... which the original case then takes
```

So on the mod's path the volley costs a full bar plus three missiles. 2700 is the cost of the original path: computer
cars, and players while both flags are clear.

### F11. The freeze: 300 ticks

The projectile hit code (`0x412700`-`0x412900`) freezes a car hit by type 14:

```
004127fd cmp dword ptr [esp + 0x20], 0xe       ; a freeze missile
00412832 call 0xe16c00                         ; the mod's hook: first mov byte ptr [eax + 0xa7], 1 (frozen)
00412839 mov word ptr [eax + 0x152], 0x12c     ; timer 300 (stats +0x1A)
00412842 mov word ptr [eax + 0x154], 1         ; ice freeze (stats +0x1C)
00415fac call 0x4931d4                         ; each frame:
00415fb1 sub word ptr [ecx + 0x152], ax        ;   timer -= ticks
00415fce mov byte ptr [ecx + 0xa7], 0          ;   at 0: unfreeze (state +0x0D)
00415fd5 cmp eax, 1                            ;   the word at +0x154 ...
00415ffd mov word ptr [ecx + 0x154], 0         ;   ... is cleared
```

The computer-car side is the same at AI `+0x506` (stats `+0x1A`) and `+0x75` (state `+0x0D`), set at `0x412A6F` and
counted down at `0x422F3A`. OpenTM2 gives the freeze as 300 "ticks" while most other times are "frames"
(`assets/mods/characters/_TEMPLATE/GUIDE.txt:116`), and the PC counts it in ticks too.

The offsets match OpenTM2's twice over. It names the frozen flag "state.frozen +0xA9" and tests a word at `+0x168` for
"an ice freeze" (`src/vplus/fixes.c:1568`, `:1575`, `:1631-1632`). The PlayStation's human state block is at `+0x9C`
and its stats block at `+0x14C`, so these are state `+0x0D` and stats `+0x1C`: on the PC, `+0xA7` and `+0x154`. The
two 60-tick freezes below do not write that word.

Two other places freeze a car the same way, for 60 ticks, and each sets one more flag:

```
0044bf5b mov byte ptr [esi + 0xb0], 1       ; in 0x44BD3C: state +0x16
0044bfb0 mov byte ptr [esi + 0xa7], 1       ; frozen
0044bfb9 mov word ptr [esi + 0x152], 0x3c   ; 60 ticks
00431ec2 cmp ebx, 0xa0                      ; in 0x431CE8: a car within 160
00431ed5 mov word ptr [eax + 0x152], 0x3c   ; 60 ticks
00431ee9 mov byte ptr [eax + 0xa7], cl      ; frozen (cl = 1)
00431eef mov byte ptr [eax + 0xb7], cl      ; state +0x1D
```

OpenTM2 says Twister's tornado and Mr. Slam's claw both freeze the car for 60 ticks, and it tells them apart by
"Mr. Slam's claw (state.f1D +0xB9)" and "a tornado (state.f16 +0xB2)" (`src/vplus/fixes.c:1563-1565`, `:1631-1632`).
Those are the PC's `+0xB7` and `+0xB0`. So `0x44BD3C`, a weapon-object update called from `0x459F0B`, is the
tornado. `0x431CE8` is the claw: it is reached through `0x430BB4` and `0x4316B4` from `0x415F00`, the per-frame player
car function that also counts the freeze down.

### F12. Machine guns: the coin flip and the bullet's life

The bullet move function (`0x412FB8`) steps each bullet a full velocity per frame, in 8 sub-steps, and calls the
weapon hit when a sub-step touches a car. A coin flip comes first:

```
004130cb mov dword ptr [esi + 0x28], 0   ; the bullet ends
004130d2 call 0x4899c2                   ; rand()
004130d7 test al, 1
004130d9 je 0x413119                     ; half the time: no damage
004130ec mov ecx, dword ptr [esi + 0x2c] ; damage
004130f2 call 0x415d1c                   ; weapon hit
```

`0x4899C2` is the C library's `rand()` (`seed * 0x41C64E6D + 0x3039`, bits 16-30). This is the retail "50% chance of
full damage" that Vanilla Plus replaces with half damage (`BALANCE_CHANGES.md:108`, `docs/VANILLA_PLUS.md:61`).

The PC keeps 40 bullet records of `0x38` bytes at `0x4F0910`: the spawn's search for a free one ends at
`0x412DE3 cmp eax, 0x8c0` (40 × 56). OpenTM2's patch to the decomp walks the same 40 records by their life
(`for (i = 0; i < 40; i++)`, `decomp/patches/0001-port-hooks.patch:284-285`).

The bullet spawn (`0x412DC4`) sets the life in frames from the owner id:

```
00412e72 cmp ebp, 1
00412ed6 mov dword ptr [ecx + 0x28], 0xf    ; id 1: 15
00412f49 cmp ebp, 0x32
00412f4e mov dword ptr [ecx + 0x28], 0x14   ; id 50 and up (computer cars): 20
00412f57 mov dword ptr [ecx + 0x28], 0xf    ; other players: 15
```

Ids 1 and up are players and 50 and up are computer cars, as in OpenTM2 (`src/vplus/fixes.c:2949`). The velocity is
the aim direction scaled to 200 on its longest axis, so the range is life × 200. OpenTM2 gives the PlayStation life as
12 frames for a player and 15 for a computer car, and makes them 25% longer "as in the PC version"
(`docs/VANILLA_PLUS.md:62`, `BALANCE_CHANGES.md:88`). The PC player value, 15, is exactly 12 × 1.25. The computer-car
value, 20, is 33% longer, not Vanilla Plus's 19.

Other gun details from the same code:

- The hit radius is 10 for a player's bullet and 5 for a computer car's (`0x4131F6`-`0x413207`). Both are in the
  units of the hit test `0x4126B4`, which divides the longest-axis distance by 8 (`0x4127E4 sar eax, 3`), so they
  are 80 and 40 in raw coordinates.
- The gun fires again after 2 frames for a player and 5 for a computer car (`0x443FE4`, `0x443FF3`, counted down at
  `0x443DF1`).
- The bullet's damage is 1, or 3 with block `+8` set (`0x443F04`, `0x443F19`).

### F13. The splash: one function, a doubled base on polygon surfaces

`0x449F10` is the splash (`EAX` position, `DX` owner, `BX` big). OpenTM2's matching PlayStation function is
`sub_8010B5C4(pos, owner slot, big)`, "splash (remote bombs, Shadow)" (`src/profile/feat_hooks.c:199-202`). On the PC
it serves the same two weapons:

- **Shadow:** `0x442279 xor ebx, ebx`, then `0x44229B call 0xE155E0`, the TM2 PC mod's wrapper, which jumps to
  `0x449F10`. Small radius.
- **Remote bombs and mines:** four direct calls, each with `mov ebx, 1` (big radius), in four functions:
  - `0x4483EA` in the drop function `0x448118`, which the remote-bomb case calls with the weapon id (3) and the mines
    energy attack with 101 (`0x4433D7`, `0x44361E`);
  - `0x448CD3` in `0x448B1C`, which walks the bomb and mine records from `0x4FFB5C`. The per-frame weapon-object
    function `0x41321C` runs it through the mod's gate `0xE12890` (called at `0x41325E`);
  - `0x44880F` in `0x4485E4` and `0x448AB6` in `0x448990`. No direct call or stored pointer to these two functions
    was found.
- **A fifth direct call:** `0x446478` in `0x4446B4` repeats Shadow's detonation (`0x446456 xor ebx, ebx`, the same
  object `[0x4FFED0]`) but calls `0x449F10` directly, past the mod's wrapper `0xE155E0`. If this path runs, the mod's
  per-shot tag `[0x129C931]` is not refreshed for the blast; the mod's kill record reads that tag (`0xE1DF42`). No
  direct call or stored pointer to `0x4446B4` was found either.

For each car within the radius, the damage depends on a flag in the target's state block:

```
00449f23 mov dword ptr [esp + 0x24], 0x64   ; radius 100 if big
00449f2d mov dword ptr [esp + 0x24], 0x4b   ; else 75
00449fbc sar eax, 3                         ; distance (longest axis) / 8
00449ff8 mov dl, byte ptr [esi + 0xa4]      ; target's state +0x0A (human)
00449ffe sar eax, 2
0044a003 je 0x44a014
0044a00d mov edx, 0x32                      ; flag set: 50
0044a01c mov edx, 0x19                      ; flag clear: 25
0044a021 sub edx, eax                       ; minus distance / 4
0044a041 jmp 0xe14ee0                       ; (the mod's hook, then 0x4210E4)
```

The computer-car branch is the same at `0x44A180` (AI state `+0x0A` = `+0x72`) and `0x44A192`. The 25 and 75 are
OpenTM2's "Shadow's blast at its center (25)" and "blast radius (75)" (`assets/mods/characters/_TEMPLATE/GUIDE.txt:118-119`).

What the flag means: car physics (`0x42A020`) runs a ground test for each of the four wheels (`0x42B1F0`). The test
searches the level's polygon surfaces near the wheel (28-byte records at `0x4FB17C`, each with four corner heights at
`+0x0C`-`+0x12`) and sets wheel byte `+0` while the wheel is on one. Then:

```
0042a1c8 mov cl, byte ptr [esi + 0x18]   ; wheel 1 on a polygon surface?
0042a1d8 mov byte ptr [esp + 0x28], ch   ; any of the four wheels -> 1
...
0042a361 mov byte ptr [edx + 0xa], al    ; state +0x0A
```

So the splash does double damage to a car that stands on one of these polygon surfaces rather than on the plain
ground. OpenTM2 describes the retail bug as "extra damage on slanted surfaces" for both Shadow and the remote bomb,
"25 at most" once fixed (`BALANCE_CHANGES.md:113`, `:141`, `docs/VANILLA_PLUS.md:71`). The PC has the same 25 base,
the same two weapons and a doubling condition tied to the surface under the target. That makes this very likely the
same bug. It stays medium until an in-game read shows the flag set on a ramp and clear on flat ground.

The TM2 PC mod's hooks on the damage call (`0x44A041 -> 0xE14EE0`, `0x44A1C3 -> 0xE14F10`) force the damage to 14
when its byte `[0x129D002]` is set, then call `0x4210E4` as the original code did. The mod's hooks on the knock call
just before (`0x449FEF`, `0x44A177`) set that byte for a bomb or mine record the mod has tagged, and its hooks after
the damage call (`0x44A046`, `0x44A1C8`) then freeze the car for 300 ticks (F17).

### F14. The LA quake's signed-byte end time

The main loop picks a level-events update by the level number (`0x46C87E call 0x474508`, which returns byte
`[0x624EC7]`; `jmp cs:[eax*4 + 0x46C6E0]` on level − 1). Level 1, Los Angeles in the game's numbering
(`src/ui/options.c:494`), runs `0x46C8A2 call 0xE12D70`, the TM2 PC mod's wrapper, which jumps to `0x4116B0`.
That function walks event records 1 and 2 (`0xC4` bytes each, from `0x4F0420`), the same two events OpenTM2's fix
walks (`for (int k = 1; k < 3; k++)`, `src/vplus/fixes.c:682`):

```
0041197e inc word ptr [eax + 0xa]       ; the event's time, +1 each frame
...
0041190d cmp byte ptr [eax + 6], 0      ; lane 1 done?
00411913 cmp byte ptr [eax + 7], 0      ; lane 2 done?
00411919 movsx eax, byte ptr [eax + 2]  ; end time: a SIGNED byte
0041191f jne 0x411931                   ; already set
00411925 mov al, byte ptr [eax + 0xa]   ; time ...
0041192c add al, 0x14                   ; ... + 20 frames of finale
0041192e mov byte ptr [edx + 2], al     ; stored in one byte
00411939 mov edx, dword ptr [edx + 8]
00411940 sar edx, 0x10                  ; time (word +0xA)
00411943 cmp edx, eax                   ; time >= end?
0041194b mov byte ptr [eax + 1], 0      ; the event retires
```

OpenTM2's description of the PlayStation's `laEventsUpdate` is the same in every detail: `+1` alive, `+6` and `+7`
the two debris lanes, `+10` the time, 20 frames of finale, and an end time in a signed byte, so a quake whose lanes
finish after frame 107 retires at once (`docs/VANILLA_PLUS.md:36`, `src/vplus/fixes.c:669-697`). On the PC the time
goes up by one per pass of the main loop, not by the tick count, so if the loop runs faster than 20 times a second the
107 limit comes sooner in real time.

Level 2's events update, `0x410DF4` (records 1-4 at `0x4F004C`, four lanes `+6`-`+9`), has the same signed-byte
pattern at `0x4111CD`-`0x4111EB`. OpenTM2 does not mention it. This is a lead.

### F15. The ricochet bomb: the owner is spared only for a time

The ricochet case of weaponFireSelected (`0x4427B3`) takes a free slot from 10 object pointers at `0x4FF8A8` and fills a
48-byte record at `0x4FF8D0 + 48 × slot`: the owner at `+2`, the life at `+4` = 1200 ticks (`0x4428FD`), and the object
pointer at `+0x2C`. OpenTM2's test code describes its own pool, the retail pool "moved and grown"
(`src/vplus/fixes.c:2922`), with the same layout: "n slot pointers, then n shots of 48 bytes, life at +4"
(`src/vplus/fixes.c:2933`). That pool holds 64 with 16 cars, where it "was 32" (`BALANCE_CHANGES.md:46`); neither text
says whether 32 was the PlayStation's size. The PC pool has 10. The slot pointers end where the records start
(`0x4FF8D0` − `0x4FF8A8` = 40 bytes). The setup creates 10 objects (`0x447E77`-`0x447F06`, `cmp edx, 0x28`) and clears
10 records (`0x447D36`-`0x447D46`, `cmp eax, 0x1e0`), and the update loop also stops at `0x1E0` = 10 × 48.

The update, `0x44AD14`, is one of the per-frame weapon-object updates called in a row from `0x459EF7`-`0x459F15`. It
counts each bomb's life down by ticks (`0x44B446`) and checks every car. A car whose id is the owner's is skipped only
while the bomb is young:

```
0044af7b mov eax, dword ptr [esi + 0x4ff8d0]  ; owner (word +2)
0044af81 mov ecx, dword ptr [ebx + 0x158]     ; this car's id
0044af8a cmp eax, ecx
0044af8c jne 0x44af9e                         ; not the owner: test the hit
0044af8e mov eax, dword ptr [esi + 0x4ff8d2]  ; life (word +4)
0044af97 cmp eax, 0x4ab                       ; computer car owner: spared while life > 1195
0044af9c jg 0x44aff0
...
0044b9c5 cmp eax, 0x3fc                       ; player owner: spared while life > 1020
0044b9ca jg 0x44af1b
```

So a player's bomb cannot hit its owner for 180 ticks (3 seconds), and a computer car's for 5 ticks. There is no test
that the bomb has left the car. OpenTM2 describes the retail bug as a bomb "fired while driving fast" hitting "its own
car before it gets clear", and fixes it with exactly such a test (`src/vplus/vplus.c:101-103`,
`docs/VANILLA_PLUS.md:60`). The PC has that mechanism. OpenTM2 does not give the PlayStation window lengths, so whether
the PC's 3-second window is the same is open.

The bomb's damage grows with its age: `(1200 − life) × 30 / 1200`, at least 15 (`0x44B45D`-`0x44B4A1`), so 15 for the
first 10 seconds, then up to 30. OpenTM2 describes the PlayStation ricochet as "7 up as it ages"
(`src/vplus/fixes.c:5392-5393`): the growth is the same idea, but the PC's floor of 15 is higher. A hit calls the
weapon hit through one of the mod's two hooks, `0x44AE8F` and `0x44B130` (both `call 0xE15540`, which jumps to
`0x415D1C`).

### F16. The two damage functions

- **Weapon hit `0x415D1C`** takes the hit object id in `EAX`, the damage in `ECX` and two stack arguments (`ret 8`):
  the position and the shooter. Ids of 6000 and up go to the pedestrian code (`0x4723BC`). OpenTM2's PlayStation
  function is `sub_800DC65C(hit, kind, sub, amount, dir, shooter)` with "hit >= 6000" for pedestrians
  (`src/profile/feat_hooks.c:138`, `:193`).
- **Car damage `0x4210E4`** takes the victim id in `EAX`, the amount in `EDX`, `EBX`, the type in `ECX` and the
  attacker on the stack. OpenTM2's is `sub_800E5628(victim id, amount, dir, type, attacker slot)`
  (`src/profile/feat_hooks.c:261`). Axel's call shows the shape:

```
00441ed9 mov eax, dword ptr [esp + 0x72]
00441edd sar eax, 0x10
00441ee0 mov edx, 0xf          ; amount 15
00441ee5 push eax              ; attacker
00441eed xor ebx, ebx
00441eef mov ecx, 2            ; type
00441ef4 mov eax, dword ptr [eax + 0x158]   ; victim id
00441efa call 0x4210e4
```

The linear listing has 21 direct calls to `0x4210E4`; the mod's hooks add more. Constant amounts appear at
`0x422BBC` (15), `0x441EFA` and `0x4460C2` (15, Axel), `0x447A9B` (10, the taser arc), `0x44D1CB` (20) and
`0x45A680` (15).

### F17. The TM2 PC mod's hooks in the weapon code

| Site | Original | Hook | What it does |
|---|---|---|---|
| `0x43785C` | `mov word ptr [eax + 0x90], dx`, the car-type store right after `0x437855 mov byte ptr [eax + 0x138], 1` (now padded with 2 `nop`) | `call 0xE115E0` | the same store, but a type in `0x1400`-`0x1DFF` keeps only its low byte. The player's block-init call that follows (`0x43787B call 0x43807C`) is not hooked |
| `0x43F4A3` | `call 0x4401FC` (weaponTick calls weaponFireSelected) | `call 0xE15400` | stores the firing car's weapon block (`+0x848` or `+0x834`) at `[0x129C900]` for the duration of the call |
| `0x413E90` | the first 7 bytes of the projectile record init (now a `jmp` and 2 `nop`) | `jmp 0xE15440` | for a record of the pool at `0x4F11DC`, writes block `+5` of `[0x129C900]` (0 if none) to `[0x129C910 + record index]`, then runs the displaced instructions |
| `0x415990` | `call 0x415D1C` (projectile hit) | `call 0xE154A0` | puts the projectile's byte from `0x129C910` + its index in `[0x129C931]`, then the weapon hit |
| `0x442303` | `mov dword ptr [eax + 0xc], 0` in Shadow's case (now padded with 2 `nop`) | `call 0xE155A0` | the same write, then copies block `+5` to `[0x129C930]` |
| `0x44229B` | `call 0x449F10` (Shadow's splash) | `call 0xE155E0` | copies byte `[0x129C930]` to `[0x129C931]`, then the splash |
| `0x442849` | 8 bytes: the block-pointer load `mov eax, dword ptr [esp + 0x54]` and the rear-fire test `cmp byte ptr [eax+5], 0` (now a `call` and 3 `nop`) | `call 0xE15500` | the same load and test; also stores the rear-fire flag per ricochet slot at `0x129C920` |
| `0x44AE8F`, `0x44B130` | `call 0x415D1C` (the ricochet's two hit calls) | `call 0xE15540` | puts that slot's flag in `[0x129C931]`, then the weapon hit |
| `0x412832` | `mov byte ptr [eax + 0xa7], 1` (the ice freeze's frozen flag; now padded with 2 `nop`) | `call 0xE16C00` | the same write, then, for a player frozen by another car, the mod's `0xE15605` with 24 (not read further) |
| `0x41284B`, `0x415FEA` | a 6-byte load before `call 0x470940` | `call 0x12AF4E0`, `call 0x12AF500` | pass the car's word `+2` through `0x12AF4C0`: below `[0x503084]` it becomes the word << 20, otherwise `0x1000000`, which `0x470940` skips (it takes 0 to 15) |
| `0x412A8A`, `0x422F65` | the same spot on the computer-car side: 8 bytes before `call 0x470940` (now padded with 3 `nop`) | `call 0x12AF5C0`, `call 0x12AF5E0` | the same for a computer car: its record's word `+6` through `0x12AF4C0`, with `EDX` = 1 at the freeze and 3 at the thaw |
| `0x443C7B` | (the energy switch's default) | `ja 0x12A0060` | handles kinds outside 100-107 |
| `0x443424` | jump-table entry 6 (kind 106) = `0x443903` | `0x12AE000` | for a player while `[0x129C001]` or `[0x129C180]` is set: needs a full bar and three missiles, takes them, posts message 58, then runs the original case (F10); otherwise only the original case |
| `0x44A041`, `0x44A1C3` | `call 0x4210E4` (splash damage) | `jmp 0xE14EE0`, `jmp 0xE14F10` | damage forced to 14 when `[0x129D002]` is set |
| `0x41325E`, `0x413263`, `0x413270` | three calls of weapon-object updates in `0x41321C`, which the main loop calls at `0x46C874` | `call 0xE12890`, `call 0xE128A0`, `call 0xE128B0` | each runs its update only when `[0x510DC4]` is 0: `0x448B1C` (bombs and mines, F13), `0x449424`, and `0x447748` (the taser arcs, F8) |
| `0x46C855`, `0x46C85A`; `0x46C896`-`0x46C8BC` | two updates that run on every level (`0x489AB0`, `0x4534C8`), then the per-level updates (F14) | `call 0xE12D30`-`0xE12DB0` | each runs the original only when `[0x510DC4]` is 0 |

The table is a selection. The weapon code holds more of the mod's hooks:

- **Energy-attack messages:** `0x443582`, `0x443777`, `0x4438CD` (`call 0xE1EC60`), `0x443670`, `0x443839`
  (`call 0xE1ECA0`) and `0x444665` (`call 0xE1ECE0`). The original posts these messages only for car index 0 (local
  `[esp + 0x50]`, the first player). With the mod's flag `[0x129C001]` set, the hooks also accept index 1 and store it
  in `[0x129C0F8]`.
- **The splash as a freeze blast:** `0x449FEF` and `0x44A177` (`call 0xE19920`, `call 0xE19990`) replace the knock
  call. For a bomb or mine record that the mod has tagged (`0xE14FB0`: a 28-byte record from `0x4FFB5C` with kind
  byte `0x13`, whose word `+4` matches a non-zero tag at `[0x129D004 + index]`), they skip the knock and set
  `[0x129D002]`. The damage is then 14 (`0x44A041`, `0x44A1C3`), and `0x44A046` and `0x44A1C8` (`call 0xE15320`,
  `call 0xE15398`) freeze the car for 300 ticks, as a freeze missile does (F11).
- **The same test on the explosion effects:** `0x448404`, `0x448C8E`, `0x44A06F` and `0x44A1F1` (`call 0xE14D50`,
  `0xE14D70`, `0xE14D90`) make the original effect call; for a tagged record they then rewrite fields of the effect
  it returns.
- **Not read:** `0x448541` (`jmp 0x12A0100`), `0x448C10` (`call 0x12A0140`), and twelve sites in `0x449ABB`-`0x449E99`
  (ten `call 0xE1ED20`, a `jmp 0xE10A80` and a `call 0xE1EDC0`).

### F18. Gun muzzle offsets and launch height (pilot 01's unknown fields)

The gun fire function (`0x443C9C`) toggles block `+7` each shot and builds the muzzle position from the stats block:

```
00443e14 cmp byte ptr [ebp + 7], 0     ; left or right gun this shot
00443e1e mov eax, dword ptr [eax + 0xd2]
00443e24 sar eax, 0x10                 ; x = stats +0xD4 ...
00443e2d neg edx                       ; ... mirrored on alternate shots
00443e4e mov eax, dword ptr [eax + 0xd4]   ; y = stats +0xD6
00443e5f mov eax, dword ptr [eax + 0xd6]   ; z = stats +0xD8
00443e81 call 0x48cc14                 ; rotated by the car's matrix
```

Minion fires from both sides at once. Per-car values from the stats switch include Sweet Tooth (−36, 75, 9), Minion
(−18, 105, 27) and Dark Tooth (−87, 90, 0); `+0xDC` is 0 for every car. Pickup missiles launch at the car's z + stats
`+0x44` + 8:

```
00444095 mov eax, dword ptr [eax + 0x42]   ; eax = the stats block (car +0x138 or +0x4EC)
00444098 sar eax, 0x10                     ; stats +0x44
004440a3 mov eax, dword ptr [ecx + 0x28]   ; the car object's z
004440a6 add eax, ebx
004440a8 add eax, 8
004440ab mov dword ptr [esp + 8], eax      ; the launch z
```

Each car's stats case sets its own `+0x44`, so the launch height is per car:

| Car | Sweet Tooth | Hammerhead | Outlaw 2 | Warthog | Mr. Grimm | Grasshopper | Thumper | Spectre | Roadkill | Twister | Axel | Mr. Slam | Shadow | Minion | Dark Tooth |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `+0x44` | 44 | 33 | 17 | 31 | 13 | 16 | 18 | 17 | 19 | 12 | 0 | 55 | 27 | 66 | 56 |

Roadkill's value comes from its setter `0x439FA8` (`0x439FD3 mov word ptr [eax + 0x44], 0x13`), the others from
`carstats.py`. Nothing after the switch writes `+0x44`: not the shared tail (to its `ret` at `0x4385E6`), not the
function it calls (`0x43A944`), and not the mod's tail hook `0xE11700`, which writes only `+0x3A` and `+0x52`. So
pickups launch 8 to 74 units above the car object's z. OpenTM2 does not document these fields, so this finding is
medium.

## OpenTM2's special fields 1 to 13 in the PC exe

OpenTM2's character mods can set 13 special fields (`src/mods/mods.c:243-248`); their stock values are in
`assets/mods/characters/_TEMPLATE/GUIDE.txt:108-120`. In the PC exe none of them is a field in a record: each is an immediate in the code of the
spawn function or the car's case.

| Field | Key | PlayStation stock value (GUIDE) | PC exe |
|---|---|---|---|
| 1 | `special_damage` | each shot's damage | the `push` before each spawn call (F7) |
| 2 | `special_freeze_damage` | 7 (Minion) | `0x442600 push 7`; the energy freeze `0x4444E1 push 7` |
| 3 | `special_life` | most 50; spiral and boomerang 200 | projectile `+0x04` in each spawn (F6) |
| 4 | `special_speed` | 150 at most | projectile `+0x06` (F6) |
| 5 | `special_turn` | homing turn | projectile `+0x08` (F6); lower for computer cars' freeze and napalm |
| 6 | `special_range` | taser 80, Axel 800 | `0x4409BC cmp eax,0x50`; `0x441E6B cmp eax,0x320` (F8) |
| 7 | `special_height` | Axel 200 | `0x441E8A cmp eax,0xC8` (F8) |
| 8 | `special_duration` | taser arc 40 | `0x440BBA mov ebx,0x78`, 120 ticks (F8) |
| 9 | `special_freeze_time` | 300 ticks | `0x412839` / `0x412A6F`, 300 ticks (F11) |
| 10 | `special_burn_time` | 100 frames | not found. The napalm spawns' projectile `+0x46` = 100 is not it: its only reader moves the shot along its third coordinate (`0x415400`-`0x415429`, F6) |
| 11 | `special_blast_damage` | Shadow 25 | `0x44A01C mov edx,0x19` (and the 50 at `0x44A00D`) (F13) |
| 12 | `special_blast_radius` | Shadow 75 | `0x449F2D` 75; 100 for remote bombs and mines (F13) |
| 13 | `special_turn_back` | boomerang 300 | `0x4152F1 cmp eax, 0x12c` in the projectile update: past 300 the boomerang turns back, with 4 times the damage (F7) |

The template codes also match the PC ids: a pickup weapon's template is `0x100` + its weapon id, and the freeze
missile's is `0x164` = `0x100` + 100, its energy kind (`src/mods/mods.c:228-232`).

## Not found / open

- **The power missile's strength.** The PC spawn gets 15, but OpenTM2 ranks the power missile above the remote bomb's
  25 (`src/vplus/fixes.c:5391-5393`). Not traced: the weapon hit `0x415D1C` and car damage `0x4210E4` past their
  argument shapes.
- **Grasshopper's leap damage** (15 retail, `BALANCE_CHANGES.md:163`). Her case (`0x44111A`) was read only far enough
  to see the leap state at `0x4FFE34` and a range of 400. Thumper's, Twister's and Mr. Slam's cases were not read.
- **The burn time** (OpenTM2's 100 frames, `assets/mods/characters/_TEMPLATE/GUIDE.txt:117`). The hit code sets the burning flag (human `+0xB4`) at
  `0x4128BE`; the countdown was not traced. The napalm spawns' projectile `+0x46` = 100 is not the burn time (F6).
- **The boomerang's catch.** In the retail game the returning boomerang "sometimes" vanishes next to Roadkill;
  Vanilla Plus makes it always give its charge back, "caught within 20 of its thrower" (`src/vplus/vplus.c:134`,
  `:302`). The PC's turn-back is found (F7); its catch test was not looked for.
- **The shield's 540 ticks** (table `0x4FFAC8`, set at `0x44375E`) and the invisibility's 360 have no PlayStation
  number in OpenTM2.
- **The polygon-surface flag (F13).** The reading of wheel byte `+0` comes from the code alone. Searched: the wheel
  test `0x42B1F0`-`0x42B5AF` and its follow-up `0x42B8A4`, `0x42C17C`.
- **The ricochet's PlayStation windows** (F15) are not in OpenTM2. Searched: `BALANCE_CHANGES.md`, `docs/`,
  `src/vplus/` for "rico" and the retail addresses `8010CC54`, `8010D45C`, `8010D770`.
- **Stats `+0x02`, `+0x0E`, `+0x2A`.** Not the recharge or the most specials; still unidentified.
- **Leads for computer cars**, not verified:
  - The fire cooldown is block `+0x26`, one value shared by the weapons, the specials and the energy attacks:
    weaponFireSelected stores it at `0x4433F5` and weaponFireEnergyAttack at `0x443C8D`. It is 60 for a player
    (`0x440225`, `0x443479`) and `[0x4FFED8]` for a computer car (`0x4402A0`, `0x4434D0`). Pilot 02 (F4) matched
    `[0x4FFED8]` to OpenTM2's `weaponFireInterval = (80 - 4*level) >> diff` (`docs/ARENA_LOADING.md:82`): on the PC it
    is `(300 - 4*level) >> min(difficulty, 2)`, set at `0x447B70`.
  - The fire decision at `0x43E82D` reads AI record `+0x83E` (weapon block `+0x0A`) and compares it with
    `rand() / 328` (0 to 99). OpenTM2 reads a computer car's fire chance at the same place, AI record `+0x808 + 0x0A`
    on the PlayStation (`src/vplus/fixes.c:2885`).
- **Purposes unknown:** block `+9` (the 30-point napalm; OpenTM2 has a `mega_napalm` template, `src/mods/mods.c:232`,
  which may be it), block `+8` (3-point bullets), the spawns `0x4142AC` and `0x4143A0`, and a second function
  `0x4446B4` that makes the same special spawn calls as weaponFireSelected. No direct call or stored pointer to
  `0x4446B4` was found (searched with `xref.py` and `dataref.py`), nor to `0x4485E4` and `0x448990`, which hold two of
  the splash calls (F13); they may be unused.

## What this means for the roadmap

- **N16, enemy prototype vehicles.** A prototype's special is code, not data, like its stats. Every number is now
  located: recharge and most specials in the block init tree (F3); damage as a `push` before a spawn call (F5, F7);
  life, speed and turn inside the spawn functions (F6); reach, height and arc time in the taser and Axel cases (F8);
  the boomerang's turn-back distance and return damage in the projectile update (F7).
  - Shared cases make in-place patches risky: the Sweet Tooth case is also Minion's, and four cars share
    `0x4381AC`. A hook at the init's shared tail (`0x4381BC`), keyed on the car type, can set any car's recharge and
    most specials without touching the others. This would be a new hook: the block-init calls (`0x43787B` for a
    player, `0x43AF7C` for a computer car) are not hooked. The mod's hook at `0x43785C`, just before the player's
    call, re-does the car-type store, not the block init (F17).
  - The spawn functions take the damage as an argument, so a new special can reuse a stock spawn with its own damage.
    Life, speed and turn are fixed per spawn function and need a hook after the call (the record index is returned
    in `AX`).
- **F2 and N13, AI difficulty.** Computer cars play by different weapon rules in the PC exe:
  - unlimited ammo and specials, refilled to 1 every frame, and a full energy bar (3000) every frame, so their energy
    attacks never wait for energy (F4);
  - machine guns that fire every 5 frames instead of 2, with bullets that live 20 frames but hit only within 5
    instead of 10, in the hit test's units of distance / 8 (F12);
  - weaker homing on freeze and napalm missiles: turn 4 and 7 instead of 15 (F6);
  - a ricochet that can hit its owner after 5 ticks instead of 3 seconds (F15);
  - a fire cooldown of `[0x4FFED8]` instead of 60 after any weapon, special or energy attack (block `+0x26`), and a
    fire chance in block `+0x0A` (leads).

  Each one is a single immediate or flag test, so an AI DIFFICULTY scale could scale them. The refill (with its full
  energy bar) and the cooldown are the strongest levers.
- **D8, gun positions on an imported car.** The machine guns fire from a per-car offset in the stats block,
  `+0xD4`/`+0xD6`/`+0xD8` (F18), not from a model node. An imported car needs these three values set in its stats,
  just as its stats case sets them for the stock cars.
- **Gameplay balance (Vanilla Plus on the PC).** Most Vanilla Plus changes map to one or two patch points:

| Vanilla Plus change (OpenTM2) | PC patch point |
|---|---|
| Fire 7 → 10, homing 10 → 7 (`BALANCE_CHANGES.md:106-107`) | `0x444404` `6A 07` and `0x44416D` `6A 0A`: swap the immediates |
| Machine guns: half damage instead of the coin flip (`:108`) | `0x4130D2`-`0x4130D9`, plus halving `ECX` before `0x4130F2` / `0x413114` |
| Gun range +25% (`:88`) | none for players: the PC already has 15; computer cars already have 20 |
| Shadow and remote bomb slope bug (`:113`, `:141`) | `0x44A00D` and `0x44A192`: `mov edx, 0x32` → `0x19` |
| Recharges: Hammerhead 35 s, Outlaw 2 45 s, Mr. Grimm 60 s, Thumper 75 s, Twister and Minion 30 s (`:126`-`:176`) | the `+0x2C` immediates in the init tree, best through a tail hook (above) |
| Grasshopper's free energy jump (`:166`) | `0x4437B3` and `0x4437EC` (`0x168`) |
| Ricochet safe launch (`:112`) | `0x44AF97` and `0x44B9C5`, or a distance test in the update |
| Freezing again: half as long each time (`:111`) | the 300-tick writes `0x412839` (player) and `0x412A6F` (computer car), next to the mod's hook at `0x412832`; the frozen flag, state `+0x0D`, tells whether the car is still frozen |
| LA quake finale (`docs/VANILLA_PLUS.md:36`) | `0x411919`-`0x41194B`: keep the end time in a word |

## Next steps

- [ ] **In-game memory reads by the owner's scripted kit.** Read only; never write except the documented debug bytes.
  - [ ] A player's weapon block (car `+0x848`): `+0x0E` specials, `+0x0B` most, `+0x2C` recharge, `+0x2E` counter,
        `+0x30` energy. Expect Sweet Tooth 5 and 1080, and `+0x2E` rising by 2 a frame at 30 fps.
  - [ ] The tick word `[0x4E8300]` and the fps `[0x4E8304]` at a few frame rates, to confirm 60 / fps.
  - [ ] A computer car's block (`+0x834` of its record): ammo counts stuck at 1 and the energy `+0x30` at 3000.
  - [ ] State `+0x0A` of a player's car (car `+0xA4`) on flat ground, on a ramp and on a roof: does it switch on
        polygon surfaces only? Then a remote bomb on each, watching the damage.
  - [ ] The projectile pool at `0x4F11DC` while firing a fire and a homing missile: type, life and damage at `+0x02`,
        `+0x04`, `+0x0A`.
  - [ ] A bullet record at `0x4F0910` (life at `+0x28`): 15 for a player.
  - [ ] A player's car hit by a freeze missile: car `+0x152` counting down from 300, car `+0x154` = 1 and car `+0xA7`
        = 1; then caught by Twister's tornado or Mr. Slam's claw: 60 ticks, with car `+0xB0` or `+0xB7` set.
  - [ ] Los Angeles event records 1 and 2 (`0x4F0420 + 0xC4 × k`): bytes `+1`, `+2`, `+6`, `+7` and word `+0xA`
        during a quake, to see the finale skipped when the time passes 107.
  - [ ] The ricochet pool (`0x4FF8D0`, 48 bytes a slot): owner, life and damage while a bomb rolls.
  - [ ] Roadkill's boomerang fired with no target: in its projectile record (type 51 at `+0x02`), the damage `+0x0A`
        should go from 10 to 40, the speed `+0x06` to 50 and the turn `+0x08` to 30 when it turns back.
  - [ ] Stats `+0x44` of a player's car (car `+0x17C`): 44 for Sweet Tooth, 0 for Axel; and a fired missile's start
        height against the car's.
  - [ ] A missile's range at two frame rates, if the game's own settings allow them (for example 30 and 60 fps): its
        position at launch and when its life `+0x04` runs out. The code predicts half the range at 60 fps.
- [ ] Trace Grasshopper's leap damage, the burn-time countdown and the boomerang's catch (the open items).
- [ ] Find whether `0x4446B4`, `0x4485E4` and `0x448990` are ever called. If `0x4446B4` runs, its splash call skips
      the mod's tag wrapper (F13).
- [ ] Read Thumper's, Twister's and Mr. Slam's special cases.
- [ ] Check level 2's events (`0x410DF4`) against OpenTM2 or the decomp, to see whether the signed-byte bug also cuts
      a finale there.
- [ ] Recheck the key addresses on a stock 1997 exe, and add the verified ones to the address map in
      [README.md](README.md).
