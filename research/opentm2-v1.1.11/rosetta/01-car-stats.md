# Pilot: OpenTM2's PlayStation knowledge, found in the 1997 PC exe (car stats)

**Verdict: the knowledge transfers. The 1997 PC exe stores each car's stats in the same structure as the PlayStation
game.** OpenTM2 documents 24 fields of the PlayStation stats block: 13 car stats, 10 computer-driver fields and the
rollover threshold. In the PC exe, 23 of them sit at the same offsets and hold the values OpenTM2 gives for the
PlayStation cars. Every documented best and worst value matches its car
(Twister's top speed of 141, Mr. Grimm's armor of 65 and mass of 5, Dark Tooth's 300 armor and 173 track width,
Hammerhead's 3600-tick hunt time, and so on). Acceleration is the one exception: it sits 4 bytes earlier in the PC exe.
The car type codes are also the same. So the TM2-Decomp's documentation of these fields, which OpenTM2 cites as the
decomp's `CAR_STATS.md`, can be read as documentation of the PC exe, after a check of each field.

This was a desk check made on 2026-12-05 to test the main assumption of this evaluation: that facts about the
PlayStation code (`SCUS_943.06`, MIPS) help a mod of the PC exe (x86). The exe was disassembled, not run, and nothing
was patched.

## What was examined

| Item | Value |
|---|---|
| File | `TM2_V148x97n_windowed.exe` from this repository's x97n test kit |
| MD5 / SHA-256 | `c4128b3ae5cd3172788f9174036a1f13` / `5e27c415c2060b47558c5ab6551c8df73f6ff1fa84afb4000bd9511d922d0e9d` |
| Build | PE timestamp 1997-10-31 19:57:44 UTC; image base `0x400000`; Watcom-style sections `BEGTEXT` (code, `0x410000`), `DGROUP` (data, `0x4E0000`), `.bss` (`0x4F0000`) |
| The mod's own sections | `.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code` `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000` |
| Starting point | Roadmap item N16 says Thumper's stats are in the exe's "stats switch" at `0x438B21` |
| OpenTM2 reference | The character-mod stat keys with offsets, widths and the stock cars' extremes: `src/mods/mods.c:137-189`, and the same numbers in `assets/mods/characters/_TEMPLATE/GUIDE.txt:76-122` |

Method: static disassembly with Python, `pefile` and `capstone`. The scripts are in [`tools/`](tools/).
They read the exe named on the command line and never execute it.

## The stats function

- **`0x43846C`**: the car stats function. It takes the car type code in `BX` and the stats block in `EDX`/`ECX`.
  - It clears some fields, then picks a case through a tree of compares at `0x438502`-`0x439535`.
  - Each case is a run of `mov word ptr [ecx+offset], value` instructions, so every stat is an immediate operand in the
    code.
  - Each case ends by jumping to the shared tail at `0x438547`.
- **Callers**: `0x437F22` and `0x43B2E1`.
  - After the call at `0x437F22`, the code adds 20 to car `+0x172`, which is stats `+0x3A`, the armor. OpenTM2 says
    the same about the PlayStation game: "a player gets 20 more" (`src/mods/mods.c:147`).
- **The mod's hook**: the TM2 PC mod already hooks the tail (`0x438547: jmp 0xE11700`). The hook first treats
  `ECX - 0x138` as a player car in the test kit's `$CAR` array (`0x5030A8`-`0x5097C8`, model index at `+2`). If that
  fails, it treats `ECX - 0x4EC` as a computer car's record in the mod's range `0xE2110C`-`0xE2990C` (model index at
  `+6`; `0xE1171B`). So a player car's stats block is at `+0x138`, which agrees with the `+0x172` armor write above,
  and a computer car's is at record `+0x4EC` (see [pilot 06](06-car-slots-and-car-files.md) F9 and
  [pilot 08](08-players-cars-and-match-rules.md)). The block's inside is the same in both.
- **Car type codes**: the same as the PlayStation game's. OpenTM2's special-weapon templates use `0x10` Sweet Tooth,
  `0x30` Outlaw, `0x40` Warthog, `0x50` Mr. Grimm, `0x70` Thumper, `0x80` Spectre, `0x90` Roadkill, `0xB0` Axel,
  `0xD0` Shadow and `0xE0` Minion (`src/mods/mods.c:229-230`).
  - In the PC exe, each case's values identify the remaining codes: `0x20` Hammerhead, `0x60` Grasshopper, `0xA0`
    Twister, `0xC0` Mr. Slam and `0xF0` Dark Tooth.
- **Roadkill has no case of its own.** The compiler merged it with the default: there is a `cmp bx, 0x90` at `0x4394AD`
  with no branch after it. Roadkill (and any unknown type) calls the function at `0x439FA8`.
- **Standalone setter functions**: 13 functions at `0x439888`-`0x43A5CC` hold the same numbers as the cases. They cover
  every car except Sweet Tooth and Mr. Grimm, whose prologues differ.
  - Only `0x439FA8` (Roadkill and the default) has callers.
  - No direct call, jump or pointer table was found for the others, so they are probably dead code.
  - A stats patch should change the switch case (and `0x439FA8` for Roadkill), then be checked in game.
- **Compiler register reuse**: in two places the compiler reuses `BX`, which holds the type code, as a constant.
  - Mr. Grimm's `+0x90` "pass" is written from `BX` = `0x50` = 80.
  - Sweet Tooth's `+0x34` is written from `BX` = `0x10` = 16, the value Warthog, Mr. Slam, Shadow and Minion also
    have.
  - A patch to those fields must replace the register move, not an immediate.
- **Rollover threshold `+0x3E`**: the track width for most cars, three times it for Mr. Grimm (`imul eax, eax, 3`) and
  two thirds of it for Sweet Tooth. OpenTM2's base table gives exactly those values: 159 and 44
  (`src/mods/mods.c:156-157`).

## Field-by-field comparison

The OpenTM2 column gives OpenTM2's offset and the stock extremes it documents for the PlayStation cars. The PC column
gives what the PC exe's switch writes.

| Field (OpenTM2 key) | OpenTM2 offset | OpenTM2 stock extremes (PS1) | PC exe offset | PC exe extremes | Match |
|---|---|---|---|---|---|
| armor | `+0x3A` | 65 Mr. Grimm .. 300 Dark Tooth | `+0x3A` | 65 Mr. Grimm .. 300 Dark Tooth | yes |
| top_speed | `+0x52` | 92 Sweet Tooth, Mr. Slam .. 141 Twister | `+0x52` | 92 Sweet Tooth, Mr. Slam .. 141 Twister | yes |
| acceleration (4 bytes) | `+0xAC` | 4 Mr. Slam .. 11 Mr. Grimm | **`+0xA8`** | 4 Mr. Slam .. 11 Mr. Grimm | values yes, offset **differs by 4** |
| brakes | `+0x5C` | 1 Hammerhead .. 4 Thumper | `+0x5C` | 1 Hammerhead .. 4 Thumper | yes |
| turning | `+0x4C` | 65 .. 105 | `+0x4C` | 65 Mr. Grimm, Grasshopper .. 105 Shadow | yes |
| steering | `+0x6C` | 3 .. 8 | `+0x6C` | 3 .. 8 Thumper | yes |
| slide_speed | `+0x56` | 25 Hammerhead .. 150 Minion | `+0x56` | 25 Hammerhead .. 150 Minion | yes |
| mass | `+0x7A` | 5 Mr. Grimm .. 60 Minion; Dark Tooth 100 | `+0x7A` | 5 Mr. Grimm .. 60 Minion; Dark Tooth 100 | yes |
| track_width | `+0x48` | 50 Shadow .. 173 Dark Tooth; per-car table | `+0x48` | all 15 cars equal OpenTM2's table | yes |
| rollover | `+0x3E` | track width; Mr. Grimm 159, Sweet Tooth 44 | `+0x3E` | the same rule and values | yes |
| front_axle | `+0x4E` | 41 .. 216 | `+0x4E` | 41 Grasshopper .. 216 Dark Tooth | yes |
| rear_axle (negative) | `+0x50` | 33 .. 269 | `+0x50` | -33 Sweet Tooth .. -269 Dark Tooth | yes |
| ride_height | `+0x42` | 12 .. 116 | `+0x42` | 12 Twister .. 116 Dark Tooth | yes |
| roof_height | `+0x46` | 32 .. 106 | `+0x46` | 32 .. 106 Dark Tooth | yes |
| AI hunt (full health) | `+0x7C` | 20 Outlaw .. 100 Hammerhead, Mr. Slam, Minion | `+0x7C` | 20 Outlaw 2 .. 100 Hammerhead, Mr. Slam, Minion (and Dark Tooth) | yes |
| AI hunt_hurt | `+0x7E` | 0 .. 100 | `+0x7E` | 0 .. 100 | yes |
| AI attack | `+0x80` | 0 .. 80 Outlaw | `+0x80` | 0 .. 80 Outlaw 2 | yes |
| AI attack_hurt | `+0x82` | 0 .. 100 | `+0x82` | 0 .. 100 | yes |
| AI hunt_time | `+0x86` | 300 .. 3600 Hammerhead; most 600 | `+0x86` | 300 .. 3600 Hammerhead; most 600 | yes |
| AI attack_time | `+0x88` | 300 .. 1800 Mr. Grimm | `+0x88` | 300 .. 1800 Mr. Grimm | yes |
| AI flee_time | `+0x8A` | 300 .. 600 | `+0x8A` | 300 .. 600 | yes |
| AI retaliate | `+0x8E` | 7 .. 100 | `+0x8E` | 7 Mr. Grimm .. 100 | yes |
| AI pass | `+0x90` | 0 .. 90 | `+0x90` | 0 Dark Tooth .. 90 Twister | yes |
| AI patience | `+0x24` | 12 .. 180 | `+0x24` | 12 Twister .. 180 Mr. Slam | yes |

Fields the PC exe writes that this pilot has not identified: `+0x02` (byte; 1 for Hammerhead, Axel, Minion and Dark
Tooth), `+0x0E` (byte, 0-3), `+0x2A` (440-880), `+0x34`, `+0x44`, `+0x5E` (always 2), `+0x6A` (-70 to 75), `+0x6E`,
and `+0xD4`-`+0xE0`. Their meanings should come from the decomp's `CAR_STATS.md` (see
[handoff H01](../handoffs/H01-decomp-and-psyz-survey.md)) and then be checked in game.

## The values, per car

These are the values as found in the x97n test-kit exe. Between `0x43846C` and `0x43A6D0`, the only jump into the
mod's sections is the tail hook. A changed immediate would not show up that way, though, so check the values against
a stock exe before relying on them. "Case" is the address of the car's first stat write: Thumper's is
the `0x438B21` the roadmap already knew.

Physical stats (accel. is at `+0xA8` in the PC exe):

| Car (type) | Case | armor `+3A` | top speed `+52` | accel. `+A8` | brakes `+5C` | turning `+4C` | steering `+6C` | slide speed `+56` | mass `+7A` | track `+48` | front axle `+4E` | rear axle `+50` | ride h. `+42` | roof h. `+46` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hammerhead (`0x20`) | `0x4386FD` | 110 | 96 | 8 | 1 | 100 | 4 | 25 | 35 | 86 | 64 | -76 | 66 | 33 |
| Outlaw 2 (`0x30`) | `0x43880F` | 100 | 127 | 6 | 3 | 75 | 6 | 103 | 25 | 52 | 58 | -62 | 16 | 32 |
| Warthog (`0x40`) | `0x438A13` | 130 | 101 | 6 | 2 | 90 | 3 | 110 | 30 | 56 | 64 | -61 | 26 | 32 |
| Mr. Grimm (`0x50`) | `0x438C23` | 65 | 125 | 11 | 3 | 65 | 5 | 110 | 5 | 53 | 50 | -41 | 17 | 32 |
| Grasshopper (`0x60`) | `0x438911` | 90 | 121 | 5 | 3 | 65 | 5 | 90 | 15 | 73 | 41 | -54 | 17 | 32 |
| Thumper (`0x70`) | `0x438B21` | 100 | 111 | 5 | 4 | 85 | 8 | 85 | 25 | 52 | 59 | -75 | 14 | 32 |
| Spectre (`0x80`) | `0x438D26` | 90 | 131 | 10 | 2 | 70 | 3 | 110 | 13 | 52 | 48 | -62 | 16 | 32 |
| Roadkill (`0x90`) | `0x439FA8` (default) | 100 | 119 | 6 | 3 | 80 | 7 | 75 | 28 | 52 | 52 | -64 | 16 | 32 |
| Twister (`0xA0`) | `0x438E28` | 75 | 141 | 9 | 2 | 70 | 5 | 140 | 14 | 72 | 56 | -70 | 12 | 32 |
| Axel (`0xB0`) | `0x438F2A` | 110 | 103 | 6 | 3 | 100 | 6 | 75 | 30 | 116 | 56 | -56 | 15 | 60 |
| Mr. Slam (`0xC0`) | `0x439030` | 120 | 92 | 4 | 3 | 90 | 7 | 80 | 35 | 74 | 61 | -79 | 32 | 75 |
| Shadow (`0xD0`) | `0x439152` | 100 | 113 | 6 | 3 | 105 | 7 | 75 | 25 | 50 | 60 | -105 | 20 | 32 |
| Sweet Tooth (`0x10`) | `0x4385E7` | 120 | 92 | 5 | 2 | 80 | 3 | 70 | 30 | 66 | 56 | -33 | 32 | 44 |
| Minion (`0xE0`) | `0x439366` | 210 | 127 | 6 | 3 | 75 | 6 | 150 | 60 | 108 | 126 | -126 | 27 | 66 |
| Dark Tooth (`0xF0`) | `0x43925A` | 300 | 127 | 6 | 3 | 80 | 7 | 75 | 100 | 173 | 216 | -269 | 116 | 106 |

Computer-driver personality. OpenTM2 explains these fields (`src/mods/mods.c:175-189`):

- **The mood.** A computer car re-rolls its mood whenever the current mood's time runs out. It hunts (chases its
  target), attacks, or else flees.
- **Health blending.** The chances move from the full-health values toward the "hurt" values as the car loses health.
- **Units.** Times are in game ticks.

| Car (type) | hunt `+7C` | hunt hurt `+7E` | attack `+80` | attack hurt `+82` | hunt time `+86` | attack time `+88` | flee time `+8A` | retaliate `+8E` | pass `+90` | patience `+24` |
|---|---|---|---|---|---|---|---|---|---|---|
| Hammerhead (`0x20`) | 100 | 0 | 0 | 10 | 3600 | 300 | 600 | 80 | 10 | 90 |
| Outlaw 2 (`0x30`) | 20 | 0 | 80 | 100 | 900 | 900 | 300 | 20 | 70 | 40 |
| Warthog (`0x40`) | 60 | 0 | 40 | 100 | 300 | 300 | 300 | 100 | 30 | 60 |
| Mr. Grimm (`0x50`) | 90 | 60 | 10 | 30 | 300 | 1800 | 300 | 7 | 80 (from `BX`) | 75 |
| Grasshopper (`0x60`) | 50 | 50 | 50 | 50 | 600 | 600 | 600 | 80 | 80 | 60 |
| Thumper (`0x70`) | 50 | 10 | 20 | 40 | 600 | 1200 | 600 | 80 | 70 | 110 |
| Spectre (`0x80`) | 30 | 30 | 60 | 60 | 900 | 900 | 300 | 20 | 70 | 15 |
| Roadkill (`0x90`) | 75 | 30 | 15 | 70 | 600 | 600 | 600 | 80 | 50 | 25 |
| Twister (`0xA0`) | 50 | 50 | 50 | 50 | 600 | 600 | 600 | 20 | 90 | 12 |
| Axel (`0xB0`) | 65 | 35 | 65 | 35 | 600 | 600 | 600 | 50 | 10 | 25 |
| Mr. Slam (`0xC0`) | 100 | 100 | 0 | 0 | 600 | 600 | 600 | 100 | 10 | 180 |
| Shadow (`0xD0`) | 50 | 50 | 45 | 45 | 600 | 600 | 600 | 40 | 80 | 40 |
| Sweet Tooth (`0x10`) | 75 | 75 | 25 | 25 | 600 | 600 | 600 | 100 | 80 | 90 |
| Minion (`0xE0`) | 100 | 100 | 0 | 0 | 600 | 600 | 600 | 90 | 10 | 40 |
| Dark Tooth (`0xF0`) | 100 | 100 | 0 | 0 | 600 | 600 | 600 | 100 | 0 | 25 |

## What this means for the roadmap

- **N16, enemy prototype vehicles.**
  - Every stat a prototype needs (speed, acceleration, brakes, steering, sliding, armor, mass, hit box) is an
    immediate in the switch case, at a known offset with a known meaning.
  - A patch can change the immediates in place: same instruction length, no code cave needed.
  - A better route is a hook at the tail, which the mod already hooks at `0x438547`. The hook could copy values from a
    mod table into the stats block, so a DEBUG page could change a test enemy between matches without a rebuild.
  - OpenTM2's limits (`src/mods/mods.c:137-153`) keep a mod's values near the stock range, so that a car cannot
    become unbeatable or broken by accident. For example, "a mass of 100 doubles a human's damage; above it spin-outs
    turn around".
- **N13 and F2, AI difficulty.** Each car's computer-driver personality is now located and explained:
  - the mood chances at full and no health, and the mood times;
  - when it retaliates, when it tries to pass, and how long it keeps a target.

  Together with the game's difficulty setting, these are the first knobs for an AI DIFFICULTY 1-10 scale. On the
  PlayStation, the difficulty setting is byte `+36` of the settings block (`src/ui/options.c:130`); it still has to be
  found in the PC exe, and so do the level- and difficulty-based formulas that handoff
  [H02](../handoffs/H02-ai-difficulty-system.md) collects.
- **D9 and F6, new car slots.** Type codes run in steps of `0x10` from `0x10` to `0xF0`, so all 15 values are taken.
  New car slots will need either a code beyond `0xF0` or a different index, and every switch on the type code must
  learn it. That includes this one, the special-weapon code and the car-select tables. This is the same problem
  OpenTM2 solves for character mods (they add cars after the stock roster); see handoff
  [H05](../handoffs/H05-car-pipeline-and-new-car-slots.md).
- **Method.** Locating PS1 facts through data shapes and documented values worked on the first target. This is the
  method of handoff [H03](../handoffs/H03-ps1-pc-rosetta-stone.md). The acceleration offset shows why each field still
  needs its own check.

## Reproduce

Use a Python virtual environment with `pefile` and `capstone`. Run the scripts with `-I`, from a folder other than the
exe's:

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/carstats.py TM2_V148x97n_windowed.exe carstats.json
```

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/dis.py TM2_V148x97n_windowed.exe 0x438B21 0x100
```

```bash
python -I research/opentm2-v1.1.11/rosetta/tools/xref.py TM2_V148x97n_windowed.exe 0x43846C 0x439FA8
```

`carstats.py` assumes this exe's layout: the compare tree starts at `0x438502` and the shared tail is at `0x438547`.
On a different build, find the function again from Thumper's case (search for its byte pattern) first.

## Next steps

- [ ] Run `carstats.py` on a stock 1997 exe and on the newest mod exe, and diff the results. This confirms the values
      are stock and that no build patched the switch.
- [ ] Find the meanings of `+0x02`, `+0x0E`, `+0x2A`, `+0x34`, `+0x44`, `+0x5E`, `+0x6A`, `+0x6E` and `+0xD4`-`+0xE0` in
      the decomp's `CAR_STATS.md` (H01), and settle the acceleration offset (`+0xA8` PC versus `+0xAC` in OpenTM2).
- [ ] Find where the PC exe reads the AI fields (`+0x7C`-`+0x90`, `+0x24`), and compare with the decomp's AI code (H02,
      H03).
- [x] Find the PC exe's difficulty byte. Done by [pilot 02](02-ai-and-difficulty.md): settings block `0x624EA8`
      `+0x28`, that is `0x624ED0` (0 Easy, 1 Medium, 2 Hard).
- [ ] Do an in-game check with the scripted kit: give a test enemy Dark Tooth's armor or Twister's speed through the
      tail hook, and read `$CAR + 0x138 + offset` (a player car) or the computer car's record `+ 0x4EC + offset` with
      the kit's memory reads.
- [ ] Record each located field in the H03 address map (PS1 symbol or field, PC address, confidence, evidence).
