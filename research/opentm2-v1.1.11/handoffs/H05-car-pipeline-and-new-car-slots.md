# H05: Car models, new car slots and the prototype vehicle pipeline

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: D9, F6, F9, D10, D7, D8, N16 | Effort: 16-24 hours of desk work and specs; each car added afterwards is its own build work | Needs: Session B's converters and their notes (through the owner); the x97n test-kit exe (this repository's `x97n-test` release) and Python with `pefile` and `capstone`; the owner's own `CARSDB` files for the format checks, kept local; a stock 1997 exe for stock values ([H03](H03-ps1-pc-rosetta-stone.md)); owner decisions (the slot route, the roster, a base car per new car)

## Goal

1. **A PC car file spec.** The model (`.DPC`) and texture (`.TPC`) formats, confirmed on the owner's files, compared
   with the PlayStation's DMD and TMS and with what Session B's converters write. It must include the model node kinds
   that matter for wheels, moving parts and special-weapon objects (D7, F9); the machine guns fire from stats fields,
   not nodes (D8, [rosetta/03](../rosetta/03-weapons-and-specials.md) F18).
2. **A car-slot design for the TM2 PC mod.** Keep and complete the mod's existing "base car" method (extended car
   numbers 15-63); list every gap with a plan; cost out a true 16th car type for comparison (D9, F6).
3. **A prototype vehicle pipeline.** From a Blender template to `.DPC`/`.TPC`, an extended record or the test slot, and
   per-car numbers applied through the mod's stats hook, with a table of every stat a prototype needs (F9, N16, D10).
4. **An answer to "could the converters target OpenTM2 too?"**: what an OpenTM2 character mod needs, and how far the
   PC files are from it.

A **base car** is a stock car whose stats, special weapon, sounds and per-type code an added car borrows. A **car
slot** is a place for one car in the game's tables.

## Why this matters (what OpenTM2 gives us)

- **Context.** OpenTM2 is a PC port of the PlayStation Twisted Metal 2 (by Tokatta007; MIT for its own code). The
  TM2 PC mod patches the 1997 Windows version's exe instead. The two share the game's code lineage but not its
  addresses, so every PlayStation fact must be found again in the PC exe before a patch relies on it
  ([rosetta/README](../rosetta/README.md)).
- **OpenTM2's character mods are a worked design for adding cars on a base car.** A character is a folder with
  `car.dmd` and `car.tms` (PlayStation formats), portraits, a `mod.ini` with about 30 stat keys and their allowed
  ranges, 10 AI personality keys plus a fire chance, team paint, sounds and an ending (`assets/mods/characters/_TEMPLATE/GUIDE.txt:28-217`;
  `src/mods/mods.c:137-285`). The engine applies a character's numbers as a patch list over the base car's stats block
  (`portCarProfile`, 0xA0 bytes of `{offset, width, value}` entries, `src/vplus/mod_cars.c:145-183`) and its special
  through `portSpecialProfile` (`:185-208`).
- **OpenTM2 does not add real slots.** A mod car's game settings byte stays the base car's number (0-14); the mod number
  lives beside it, and the base's special behaviour, sounds and code paths run ([subsystems/15](../subsystems/15-mods-system.md),
  "Characters and skins become mod cars"; `src/vplus/mod_cars.c:1-4`). Two cars of one type in one match took the
  decomp's car groups and texture banks (decomp requests 32 and 33, `docs/CUSTOM_BATTLE.md:504-545`). Without them, a
  second car of one type shares the first one's tables: it was invisible, took no pickups and drove through walls
  (`docs/VANILLA_PLUS.md:41`). OpenTM2's 3D-format converter is only planned
  (`assets/mods/characters/_TEMPLATE/GUIDE.txt:64`).
- **The PC exe keeps the PlayStation's car pipeline, and the mod already uses the base-car method.**
  [Rosetta pilot 06](../rosetta/06-car-slots-and-car-files.md) found the same 15 car numbers and type codes, the same
  session loader, the PlayStation model header under a new magic ("DCPM", version `0x43`), a loader that relocates each
  model from the base address in its header, and the mod's extended cars: 64-byte records at `0xE1B000 + 64 * car` for
  car numbers 15-63 (16 filled in), with model ids `0x14xx`-`0x1Dxx` remapped to a base type at install.
- **The car's numbers are code, not a table.** The stats are immediates per type code in the switch at `0x43846C`
  ([rosetta/01](../rosetta/01-car-stats.md)); the specials' recharge, maximum and damage are immediates too
  ([rosetta/03](../rosetta/03-weapons-and-specials.md) F3, F5-F7). All 15 type codes (`0x10`-`0xF0`) are taken, so a
  true new type needs a new code or index scheme, and every per-type switch and table must learn it.
- **OpenTM2 shows the one PC-to-PlayStation model conversion that exists.** Its first-run builder reads the PC files
  `LEVELDB\GLACIER.DPC` and `.TPC`, copies a pedestrian's nodes, rebuilds the pointers for base `0x80019C40` and turns
  the PC's red-high colours into the PlayStation's order (`src/assets/uibuild.c:2002-2081`; `tools/art/santa.py:31-48`).
  It treats that PC model's pointers as built for the PlayStation base, which is good evidence that the PC files keep
  it, and it shows the steps a converter would need.

## Inputs to read first

1. [rosetta/06-car-slots-and-car-files.md](../rosetta/06-car-slots-and-car-files.md), all of it: the car numbers and
   type codes (F1-F3), the session loader (F4), the buffers (F5), the model and texture installs (F6, F7), the
   loaded-model table (F8), the car records (F9), car select (F11), the per-car tables (F13-F20), the mod's extended
   cars (F21-F23), "What this means for the roadmap" (piggyback against true slots) and "Next steps".
2. [rosetta/01-car-stats.md](../rosetta/01-car-stats.md): the stats switch `0x43846C`, its compare tree and the mod's
   tail hook `0x438547 -> 0xE11700`.
3. [rosetta/03-weapons-and-specials.md](../rosetta/03-weapons-and-specials.md) F3 (the specials' recharge tree and its
   shared tail `0x4381BC`) and F18 (gun muzzle offsets `stats+0xD4`-`+0xD8`, launch height `stats+0x44`).
4. [rosetta/08-players-cars-and-match-rules.md](../rosetta/08-players-cars-and-match-rules.md) F3 (15 slots, one car per
   type) and its 16-car row; [rosetta/05](../rosetta/05-radar-views-hud.md) F5 (radar colour by type);
   [rosetta/09](../rosetta/09-audio-and-music.md) F12-F14 (sounds by type).
5. [subsystems/15-mods-system.md](../subsystems/15-mods-system.md) (OpenTM2's mod cars, limits and checks) and
   [subsystems/07-assets-disc-uibuild.md](../subsystems/07-assets-disc-uibuild.md) (the PC files as OpenTM2 reads them).
6. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) section 4 (cars) and section 14 (the PC version's files).
7. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md) items D7, D8, D9, D10, F6, F9, N16 and B8.
8. OpenTM2 v1.1.11 (MIT), read as data:
   - `assets/mods/characters/_TEMPLATE/GUIDE.txt:28-217`: files, model rules (keep the base car's node tree and
     numbers, `:56-62`), every stat and AI key with ranges, team paint (`:132-141`), sounds (`:166-182`), endings;
   - `src/mods/mods.c:137-285`: the key tables with offsets, widths and ranges;
   - `src/vplus/mod_cars.c:1-60,145-258`: the mod-car table, `portCarProfile`, `portSpecialProfile`, names, pictures,
     endings;
   - `src/vplus/fixes.c:1249-1256`: the PlayStation also relocates each car model where it is installed;
   - `docs/CUSTOM_BATTLE.md:504-545` and `src/vplus/cars.c:41,65-78`: what 16 cars and two cars of one type took;
   - `tools/recomp/rebase_arrays.tsv:1-7`: OpenTM2's enlarged arrays there are per player and per view (room for four
     players), not per car type;
   - `src/assets/uibuild.c:2002-2081` (the model rebuild; base at `:2010`, a mesh's primitive pointer less the base at
     `:2067`), `src/assets/uibuild.c:2280-2299` (filling see-through texels with their neighbours' colour),
     `tools/art/santa.py:31-48` (the `.TPC` layout and the colour swap), `tools/disc/tim.py:1-14` (TIM flags, colour
     order), `src/mods/mod_files.c:69-70` (PlayStation magics "DXSP" and "TXSP").

### Facts to start from (from pilot 06, x97n exe, static)

| Item | PC exe |
|---|---|
| Car numbers and types | Car numbers 0-14 in car-select order; types `0x10`-`0xF0`; car-to-type switch `0x474E70` (inlined at `0x475B9D`, `0x475C4C`); eleven switches stop at `cmp 0xE` |
| Files | `CARSDB\<code>.DPC` and `.TPC`, codes from the table `0x4748FC` |
| Install | Model install `0x4502B0`: "DCPM", version `0x43`, base at `+0xC`, table pointer at `+0x14`, each pointer rebased in place; node walker `0x49EEE0` (16 node kinds, not decoded); object callback `0x44F20C`. Texture install `0x496FD8`: "TCPM", version `0x43`, count at `+0xC` |
| Limits | Loaded-model table holds 15 (`0x457432`); model buffer moved to the mod's 8 MB `.tm2dpc`; car textures still go to the stock buffer `0x74AF98` (very likely 2,800,000 bytes); the mod's extra loader caps textures at `0x7F0` |
| The mod's extended cars | Record at `0xE1B000 + 64 * car`: `+0` code, `+4` model id, `+6` base type, `+7` flags, `+8` armor, `+0xA` top speed, `+0xC` name, `+0x30` picture. Readers: default-case hooks `0xE11C20` (code), `0xE11C40` (type), `0xE11C60` (name), `0xE11DC0` (picture); model-id hook `0xE11B60`; same-car test `0xE117C0`; stats hook `0xE11700` (armor and top speed when flag bit 0 is set); roster masks `0xE12BEC` |
| Not yet driven by the record | Winner movie (14-entry table `0x4E81D0`), HUD name (by type, `0x4E6870`), passwords (cars 0-11 only), line-up and car-select cards (`0x2329 + car`) |
| Hard limit of the method | Two cars on the same base never meet in one match (`0xE117C0`), likely because per-type state (special, sounds, radar colour, the type word in the model table) would be shared |

## Prerequisites and setup

- **Session B's converters.** The converters that write `.DPC`/`.TPC` for Head-On, Harbor City and Rogue Trip vehicles,
  and the test slot's files `T0.DPC` and `T0.TPC`, live in the owner's workspace, not in this repository. Ask the owner
  for their format notes (or read-only access) through Session B's coordination board. Without them, Phase A item 6 is
  blocked; the rest can proceed.
- **The owner's game files.** The stock `CARSDB\*.DPC/.TPC` (15 cars), used on the owner's PC or in a private scratch
  folder; record headers, sizes and node statistics only, never file contents.
- **The exe.** Download `TM2_x97n_test_kit.zip` from this repository's `x97n-test` release into an empty scratch folder
  (`gh release download x97n-test -p TM2_x97n_test_kit.zip -D <folder>`; in a cloud session that is refused, so use the
  REST API as [H02](H02-ai-difficulty-system.md) describes: the asset id from `repos/{owner}/{repo}/releases/tags/x97n-test`,
  then the asset with `Accept: application/octet-stream`); check MD5
  `c4128b3ae5cd3172788f9174036a1f13`; never commit it. A stock exe from H03 settles the stock values the mod's patches
  hide.
- **Python** with `pefile` and `capstone` for the static work; the [rosetta tools](../rosetta/tools/README.md), run with
  `python -I` from a folder that holds neither the exe nor game files.
- **In-game reads** (the totals in Phase B) need the owner's PC and the scripted kit, read-only, under the kit's rules
  (test lock while the owner plays, at most two matches in a row, build twice).
- **Blender** work for F9 is done by Session B or the owner; this handoff writes the template's specification.

## Checklist

### Phase A: the car file formats

- [ ] 1. Claim the handoff (`Status: in progress (<session or date>)`).
- [ ] 2. On the owner's files, read the first `0x20` bytes of each stock `CARSDB` `.DPC` and `.TPC`: magic, version,
  base (`+0xC`), the word at `+0x10`, the table pointer (`+0x14`); the texture count (`+0xC`). Record a small table per
  car (base, sizes, counts). Expect base `0x80019C40`, as OpenTM2 found for `GLACIER.DPC` (`src/assets/uibuild.c:2010,2067`);
  the PC loader accepts any base ([rosetta/06](../rosetta/06-car-slots-and-car-files.md) F6).
- [ ] 3. Decode the node walker `0x49EEE0` and its 16 node kinds, statically: for each kind, its size, its fields, which
  code reads them, and what it is for (mesh, transform, select, animation...). Cross-check with what OpenTM2 knows of the
  PlayStation nodes: mesh nodes of 44 bytes with the primitive pointer at `+0x0C`, select and group nodes in the Santa
  rebuild (`src/assets/uibuild.c:2044-2075`; [GAME_KNOWLEDGE](../GAME_KNOWLEDGE.md) section 14), and the decomp's
  `FILE_FORMATS.md` if [H01](H01-decomp-and-psyz-survey.md) found it. Check with the object callback `0x44F20C`, which
  switches on object ids.
- [ ] 4. Write down the `.TPC` layout: a 16-byte header, then `{u32 size; TIM}` entries from `0x10`
  (`tools/art/santa.py:31-43`); colours `0RRRRRGGGGGBBBBB` (red high), the reverse of the PlayStation order; colour 0 is
  see-through; many images set TIM flag bit 4, meaning unknown (`tools/disc/tim.py:1-14`).
- [ ] 5. Compare with the PlayStation files in one table: magics ("DXSP"/"TXSP" against "DCPM"/"TCPM",
  `src/mods/mod_files.c:69-70`), the header fields, the texture container's key table (the PlayStation's has one; the
  `.TPC` has none, [GAME_KNOWLEDGE](../GAME_KNOWLEDGE.md) section 14), the colour order, and how each platform relocates
  car models (`src/vplus/fixes.c:1249-1256`; pilot 06 F6).
- [ ] 6. Compare with Session B's converters: header fields, base, node kinds used, texture count and format. List every
  mismatch with the facts above, and every risk (for example node numbers the game looks up).
- [ ] 7. List the node numbers the game uses in each stock car model: special-weapon objects, moving parts (such as
  Axel's wheels or Mr. Slam's arm) and damage looks, and check whether the ordinary wheels are found by number too.
  OpenTM2 says those parts are found by number, so an imported model must keep its base car's node tree and numbers
  (`assets/mods/characters/_TEMPLATE/GUIDE.txt:56-59`). The machine guns are not nodes: they fire from stats
  `+0xD4`-`+0xD8` (item 14). Do Thumper first (D7, D8: the Head-On Thumper).
- [ ] 8. Write `rosetta/tools/dpc_dump.py`, a read-only reader for `.DPC` and `.TPC` (header, object table, node walk with
  the decoded kinds, texture list), written in our own code after OpenTM2's reading logic and credited. Test it on
  synthetic files committed as fixtures (made-up content), then run it locally on the stock files and on `T0`.

### Phase B: car slots (D9, F6)

- [ ] 9. Write the base-car route as a spec. Recommended, as pilot 06 says, because the mod already has the machinery.
  For each field of the 64-byte record, list the code that reads it (table above), and what an author must supply: the
  record (code, model id with the base type in its low byte, base type, flags, name, picture), `CARSDB\<code>.DPC` whose
  car object carries that id and whose header base matches its pointers, `CARSDB\<code>.TPC`, the CAR INFO picture, and
  the record's bit in the roster masks `0xE12BEC` for each mode where the car should appear. Find which record uses the
  code `T0` (`cars_records.py EXE e1b000 64 --all`).
- [ ] 10. Plan each gap: the winner movie (the mod's ending code `0xE127D0`/`0xE1C540` already replaced the stock
  reader), the HUD name (by type; check the mod's hook `0xE11D00`), the password (cars 0-11), the line-up and car-select
  cards (trace the scenes `SHELLDB1\CARSDS`, `AICARSDS` and `CARCARDS`, pilot 06 F19), and the per-type behaviour a new
  car inherits from its base: special (pilot 03), sounds (pilot 09 F12-F14), radar colour (`0x436CB1`), fire-chance base
  and weapon weights (`0x4102F4`), the melee set (`0x45B3FC`) ([rosetta/02](../rosetta/02-ai-and-difficulty.md) F5, F12).
- [ ] 11. Specify per-car numbers beyond armor and top speed: a side table applied in the stats tail hook, after
  OpenTM2's patch-list design (`{offset, width, value}`, clamped to OpenTM2's ranges, `src/mods/mods.c:140-157`). Cover
  every stat field (with acceleration at `+0xA8` on the PC, not `+0xAC`), the hit box (`+0x42`, `+0x46`, `+0x48`, `+0x4E`,
  `+0x50`, and the rollover `+0x3E` scaled with the track width as `src/mods/mods.c:218` does), the gun muzzle
  (`+0xD4`-`+0xD8`) and launch height (`+0x44`) for D8, and the AI fields ([H02](H02-ai-difficulty-system.md)). For the
  specials, a new hook at the weapon-block init's shared tail `0x4381BC`, keyed on the car, can set recharge and maximum
  (pilot 03, "What this means"). The 64-byte record has no free field, so the side table is separate.
- [ ] 12. Cost out a true 16th car type (option b) from pilot 06's list and pilot 08's 16-car row: the loaded-model limit
  of 15 and its packed arrays, the object switch, the type list (14 searched), the HUD names, the per-type records, the
  stats tree, the special switches, the radar switch, the eleven car-number switches, the 14-entry picture and movie
  tables, car select, the opponent draw, passwords, and a new code range that avoids the mod's ids `0x1400`-`0x1DFF`
  and the interface's ids from `0x2328`. Compare with what OpenTM2's decomp side changed (car groups, 16 computer-car
  records, the car swap, texture banks, per-car palettes, specials and sounds; `docs/CUSTOM_BATTLE.md:504-545`).
  Recommend, with reasons.
- [ ] 13. Check the limits in game (kit, read-only): in a match with the most cars, read the model total `[0x9F6918]`,
  the texture total `[0x9F691C]`, the model count `[0x503084]`, the type words at `0x503028` and the mod's full ids at
  `0xE20300`. Expect the totals under 8 MB and under the stock texture buffer's likely 2,800,000 bytes. This tells which
  limit a bigger roster hits first (B8).

### Phase C: the prototype vehicle pipeline (F9, N16, D10)

- [ ] 14. Write the pipeline: Blender template, export, converter, `.DPC`/`.TPC`, an extended record (or `T0`), numbers in
  the side table, then an in-game check. Map every marker of the owner's F9 template to the game: wheels (node numbers,
  plus `stats+0x42`, `+0x48`, `+0x4E`, `+0x50`), machine guns (`stats+0xD4`-`+0xD8`; not model nodes), weapon launch
  points (`stats+0x44` for pickup missiles; per-special launch points not yet found), turbo, billboards and animated
  parts (node kinds from item 3).
- [ ] 15. Write the N16 table: every number a prototype enemy may change, with its PC location, the stock range across
  the 15 cars ([rosetta/01](../rosetta/01-car-stats.md)) and OpenTM2's allowed range. Note the traps: Roadkill has no
  case of its own (the default `0x439FA8`), Mr. Grimm's pass and Sweet Tooth's `+0x34` are written from the register
  `BX`, and special timers count 60 Hz ticks (3 x OpenTM2's frames).
- [ ] 16. D10 (Rogue Trip details): add the see-through edge fill to the converter's texture step
  (`src/assets/uibuild.c:2280-2299`), set the car-select picture through record `+0x30`, and plan a test for one-sided
  fins (does the PC cull back faces for those polygons?). Filtering is chosen per texture (flag `+0x2C` of the texture
  records the mod moved to `0xE40000`, [rosetta/07](../rosetta/07-draw-order-and-depth.md)).

### Phase D: could the converters target OpenTM2?

- [ ] 17. Assess an OpenTM2 export: the files a character needs (`assets/mods/characters/_TEMPLATE/GUIDE.txt:28-48`),
  "DXSP"/"TXSP" containers, the colour swap, the base car's node tree, the size limits (car files up to 16 MB locally
  and 4 MB online, `src/mods/mods.c:107`, `src/mods/mod_files.c:57-58`; about 1.6 MB of room for all mod cars in a
  match, [subsystems/15](../subsystems/15-mods-system.md)), and a mapping from the PC record and side table to
  `[character]` and `[ai]` keys. State what would be shared: only the owner's own converted vehicles, never game files.
  Whether to do it is the owner's call ([QUESTIONS](../QUESTIONS.md) C1).

### Phase E: hand back

- [ ] 18. Add dated results to [rosetta/06](../rosetta/06-car-slots-and-car-files.md)'s next steps, and new facts (node
  kinds, readers) to the [address map](../rosetta/README.md#address-map) with exe and confidence.
- [ ] 19. Run the public-safety check: no game files, model or texture contents, or personal details; fixtures are
  synthetic.
- [ ] 20. Set `Status:`, write the progress log, and update the status in the research [README](../README.md#handoffs).

## Deliverables

All under `research/opentm2-v1.1.11/cars/`:

- `README.md`: an overview, the decisions taken and the owner's open choices.
- `DPC_TPC_FORMAT.md`: the PC car file spec (headers, node kinds, texture container), the comparison with the
  PlayStation formats and with Session B's converters, and the node numbers per stock car.
- `SLOTS.md`: the base-car route spec, every gap with its plan, the side table for per-car numbers, and the 16th-type
  cost with a recommendation.
- `PIPELINE.md`: the Blender-to-game pipeline, the marker mapping, the N16 table and the D10 notes.
- `OPENTM2_EXPORT.md`: the OpenTM2 export assessment.

Plus `rosetta/tools/dpc_dump.py` with synthetic fixtures and a row in [rosetta/tools/README.md](../rosetta/tools/README.md),
and dated updates to pilot 06's next steps.

## Acceptance criteria

- The header facts are recorded for all 15 stock cars (and `T0`), from a local run.
- The node-kind table covers all 16 kinds, each with its PC reader address, or marked unknown with what was tried.
- Every field of the extended record lists the code that reads it, and every gap has a plan.
- The pipeline maps every F9 marker to a node number or a stats field (or "not found yet").
- The converter comparison is done with Session B's notes, or the handoff records that it waits for them.
- The `dpc_dump.py` tests pass on synthetic fixtures. No game file, model, texture or dump is committed.

## Pitfalls

- **One car per base per match.** The same-car test `0xE117C0` compares base types, so two extended cars on one base
  never meet. Choose bases with the roster in mind; lifting this rule means per-type state for each car (L-XL).
- **The model id says "base".** At install the mod's hook `0xE11B60` rewrites ids `0x1400`-`0x1DFF` to the base type,
  so code keyed on the model's type sees the base car.
- **The x97n exe is patched.** The mod rewrote 1,045 operands in place (the texture table now at `0xE40000`, the
  computer-car records at `0xE2110C`); confirm stock addresses and sizes on a stock exe (H03).
- **The PC's offsets differ in places.** Acceleration is at `stats+0xA8` (OpenTM2: `+0xAC`), health at `+0xA0`
  (OpenTM2: `+0xA4`); the stats block sits at `+0x138` in a player car and `+0x4EC` in a computer car's record.
- **The hit box is not the mesh.** It comes from the size fields; a bigger model needs bigger numbers
  (`assets/mods/characters/_TEMPLATE/GUIDE.txt:61-62`).
- **Keep the base car's node tree.** Special-weapon objects, moving parts and damage looks are found by node number
  (`assets/mods/characters/_TEMPLATE/GUIDE.txt:56-59`). The machine guns are not: they fire from stats `+0xD4`-`+0xD8`.
- **Texture room is unmeasured.** Car textures still load into the stock texture buffer; the mod's own loader caps
  textures at `0x7F0` and TTX files at 4 MB; the `.tm2dpc` section ends at `0x1AD0000`. Read the totals before adding
  cars.
- **Colours and transparency.** `.TPC` colours are red high; colour 0 is see-through; filtered edges darken unless the
  see-through texels get their neighbours' colour.
- **OpenTM2's converter does not exist,** and its one PC-to-PlayStation rebuild is a single three-frame sprite. Its value
  here is the steps, not the code.
- **Online needs identical files.** Different car files on two PCs are a desync risk; add every new car file to the
  file checks the install kits run.

## Progress log
