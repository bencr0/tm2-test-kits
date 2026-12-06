# The PS1-to-PC "Rosetta stone"

**OpenTM2 and the TM2-Decomp document the PlayStation version of Twisted Metal 2 in great detail. The TM2 PC mod
patches the 1997 Windows version. This folder records how that PlayStation knowledge is found again in the PC exe,
one verified fact at a time.**

Most game logic should carry over, because the PC version was ported from the same game code. Code and addresses do
not carry over: the PC exe was compiled by a different compiler (Watcom, x86) for a different machine. The first pilot
found the car stats laid out exactly as on the PlayStation; the others look for the AI, weapons, levels and routes, the radar
and the camera views, the car slots, the draw order, the player and car limits, and the audio.

## Pilots

| # | Topic | Status | Main result |
|---|---|---|---|
| 01 | [Car stats](01-car-stats.md) | done (firsthand, 2026-12-05) | Same stats-block layout, values and car type codes as the PS1: 23 of 24 documented fields. Acceleration is at `+0xA8` instead of `+0xAC`. The computer-driver personality fields are located for every car. |
| 02 | [AI and difficulty](02-ai-and-difficulty.md) | in progress (verified workflow) | Where the PC exe reads the AI fields, the difficulty setting, the level and difficulty formulas, and the AI update gate |
| 03 | [Weapons and specials](03-weapons-and-specials.md) | in progress (verified workflow) | Weapon and special damage, life, speed and recharge numbers; the retail bugs OpenTM2 fixes |
| 04 | [Levels and routes](04-levels-and-routes.md) | in progress (verified workflow) | The PC exe loads the same `TERRAIN\<stem>.PTS/.GRP/.RMP` route, section and surface files as the PS1; their loaders, limits and formats |
| 05 | [Radar, camera views and HUD text](05-radar-views-hud.md) | in progress (verified workflow) | The radar plot and its colours (N5), the camera view table and the far view (F4), whether AI updates depend on what is drawn, and the HUD and menu text drawing (D2) |
| 06 | [Car slots and car files](06-car-slots-and-car-files.md) | in progress (verified workflow) | The `CARSDB` loader and `.DPC` pointer relocation, every car-indexed table and loop bound, and what a new car slot (D9, F6) would take compared with OpenTM2's base-car approach |
| 07 | [Draw order, flicker and depth](07-draw-order-and-depth.md) | in progress (verified workflow) | The ordering table and slot arithmetic behind car flicker (D11), near-polygon cutting and the tunnel seam (D1), and whether the Direct3D path has per-vertex depth for a depth buffer |
| 08 | [Players, cars and match rules](08-players-cars-and-match-rules.md) | in progress (verified workflow) | The car object pool and its limits, local and network player counts, how a match ends, and what 4-player split screen, 16 cars or new match types would take |
| 09 | [Audio and music](09-audio-and-music.md) | in progress (verified workflow) | How the PC exe plays music (CD tracks through the Windows MCI interface) and sound effects (DirectSound), its sound tables, and which audio features could be added |

Each pilot doc has the same shape:

- a verdict;
- what was examined;
- the findings, each with an address, a disassembly excerpt and a confidence;
- what was not found;
- what it means for the roadmap;
- next steps.

## Method

1. **Read what OpenTM2 knows.** Collect field offsets, constants, formulas, strings and table shapes from the source
   (`src/mods/`, `src/vplus/`, `docs/`, `tools/routes/`). OpenTM2 quotes PS1 addresses (`0x800xxxxx`) and decomp files
   (`D/<file>.c`); the decomp itself has to be attached separately ([H01](../handoffs/H01-decomp-and-psyz-survey.md)).
2. **Find anchors in the PC exe.**
   - Strings, such as the `TERRAIN\...` file names.
   - Immediates and runs of known values, such as the car stats.
   - Arithmetic shapes, such as `(80 - 4*level) >> difficulty`.
   - Struct offsets, such as reads of car `+0x138 + field`.
   - Addresses the mod's test kit already knows (below).
3. **Prove each match** with the exact instructions. Watcom passes arguments in `EAX`, `EDX`, `EBX` and `ECX`, emits a
   `switch` as a tree of compares, and reuses registers that hold a known constant.
4. **Mind the mod's patches.** The x97n exe has added sections (`.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code`
   `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000`) and hooks that jump into them, such as
   `0x438547 -> 0xE11700`. A hooked site's original instructions are in the mod's code.
5. **Confirm in game** with the scripted test kit: read memory at the located addresses. Never write, except the
   documented debug bytes.
6. **Record the result** in the address map below. Note which exe it was found in, and recheck it on a stock 1997
   exe.

The scripts are in [`tools/`](tools/). They are static helpers that never run the exe.

## Address map

These are PC exe addresses in the x97n test-kit exe (`TM2_V148x97n_windowed.exe`, MD5
`c4128b3ae5cd3172788f9174036a1f13`). The original code layout is kept in that exe, so the addresses should hold for
the stock exe and for other builds of the mod. Pilots 02-05 add their verified findings here when they finish.

| Topic | PlayStation fact (OpenTM2 source) | PC exe | Confidence | Evidence |
|---|---|---|---|---|
| Car stats function | Car stats block filled per car type (decomp `CAR_STATS.md`, cited in `src/mods/mods.c:137`) | `0x43846C` (type code in `BX`, block in `EDX`/`ECX`); callers `0x437F22`, `0x43B2E1` | high | [01](01-car-stats.md) |
| Car type codes | `0x10` Sweet Tooth ... `0xE0` Minion (`src/mods/mods.c:229-230`) | The same codes; `0x20` Hammerhead, `0x60` Grasshopper, `0xA0` Twister, `0xC0` Mr. Slam, `0xF0` Dark Tooth | high | [01](01-car-stats.md) |
| Per-car stats | 13 car-stat fields and 10 AI fields with offsets (`src/mods/mods.c:140-189`) | The same offsets except acceleration (`+0xA8`); cases per car from `0x4385E7` (Sweet Tooth) to `0x43925A` (Dark Tooth); Roadkill and the default use `0x439FA8` | high | [01](01-car-stats.md) |
| Stats block in the car | "A player gets 20 more" HP (`src/mods/mods.c:147`) | Player car object: stats block at `+0x138`, armor at `+0x172`, `+20` added at `0x437F27`; computer car record: stats block at `+0x4EC` | high | [01](01-car-stats.md), [06](06-car-slots-and-car-files.md) |
| Car object layout | OpenTM2 puts the stats block of a PS1 human car record at `+0x14C` and of a computer car record at `+0x4FC` (`src/vplus/fixes.c:3628`, `:3760`, which copies `0xE8` bytes of stats from human `+0x14C` to computer-car `+0x4FC`) | The PC player car object has it at `+0x138` and the computer car record at `+0x4EC`: the block's inside matches, but whole-record offsets differ and must be found again | high | [01](01-car-stats.md), [06](06-car-slots-and-car-files.md) |
| Rollover threshold | Track width; Mr. Grimm 159, Sweet Tooth 44 (`src/mods/mods.c:156-157`) | `+0x3E` = track width, `x3` for Mr. Grimm, `x2/3` for Sweet Tooth | high | [01](01-car-stats.md) |
| Route/section/surface files | `TERRAIN\X.PTS`, `X.GRP` (6036 bytes), `X.RMP` (6300 bytes) per arena (`docs/ARENA_LOADING.md:48-53`) | The strings `TERRAIN\<stem>.RMP/.GRP/.PTS` for 11 stems (FWY, DISH, ICE, LAVA, PARIS, HKONG, ROOF, DEN, SWAMP, CYB, SROOF) at file offsets `0xC2240`-`0xC2470` | high (strings) | [04](04-levels-and-routes.md) |

The test kit already uses these PC addresses (from its `lib.ps1`):

- **Menu and game state:** `0x510DC4`, `0x510DB0`, `0x510DAC`.
- **Car objects (`$CAR`):** `0x5030A8`.
- **Projection globals:** `0x9F7800`.
- **Others:** `0x520E94`, `0x50C2B0`, `0x503088`, `0x50378C`, `0x58A944`, `0xE2110C`, `0xC85008`.

The mod's own variables are at `0x12xxxxx`.

## Rules

- **Record facts only:** addresses, offsets, values and short instruction excerpts. Never commit the exe, game files
  or memory dumps.
- **Credit OpenTM2** ("from OpenTM2 by Tokatta007, MIT") when its decoded formats or code are quoted or ported.
- **Mark every entry** with the exe it was found in. Mark an entry "verified in game" only after a scripted-kit check.
