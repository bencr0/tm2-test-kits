# H06: Rendering: seams, draw order and depth, blending, HD textures, resolution

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: D1, D11, N6-N10, graphics wishes (depth buffer, HD texture loader, rendering beyond 640x480, HUD separate from the world, menus presented as frames) | Effort: 40-80 h (desk 12-20 h, in-game reads 6-10 h, 4-6 prototype builds through the build chain, write-up 4-6 h); a full-world depth buffer after the prototype is a build chain of its own (L-XL) | Needs: [H03](H03-ps1-pc-rosetta-stone.md) and [pilot 07](../rosetta/07-draw-order-and-depth.md); a copy of the newest mod exe; Python with `pefile` and `capstone`; the owner's Windows PC and a test copy of the game for every in-game check; Session A for the test builds; an owner decision per item before anything ships

## Goal

**Decide, for each rendering technique OpenTM2 uses, how the TM2 PC mod can get it, and prove the decision with a
test.** There are four possible answers:

| Answer | Meaning |
|---|---|
| **Port** | Re-implement the technique as a patch in the PC exe's own DirectDraw/Direct3D path (DirectX 5). |
| **Wrapper** | It needs something outside the exe: dgVoodoo2 (the DirectX wrapper the mod already uses), or the staged Direct3D 9 renderer through dxwrapper that the owner has planned with Session A. |
| **Adopt** | Only available by playing OpenTM2 itself. |
| **Not needed** | The PC exe already does it, or does not have the problem. |

Then run the cheapest one-variable tests for the tunnel road seam (D1) and car flicker (D11), and prototype the two
highest-value ports behind DEBUG rows: an exact sort inside each ordering-table slot (D11) and a depth buffer, cars
first.

The output is a decision table with evidence, test-build specs for Session A, and new rows for the address map.

## Why this matters (what OpenTM2 gives us)

**The PC exe draws the same way as the PlayStation game, so OpenTM2's rendering lessons apply almost directly.** Pilot
07 found the PlayStation's ordering table in the PC exe constant for constant. Some terms first:

- **Ordering table:** a list of 4096 depth "slots". Each polygon is linked into the slot for its depth, and the slots
  are drawn far to near. This is **painter's order**: nearer polygons are painted over farther ones.
- **Depth buffer (Z-buffer):** a depth value stored per pixel, so the nearer surface wins whatever the draw order.
- **`D3DTLVERTEX`:** the DirectX 5 vertex the PC exe sends. It has screen x and y, a depth `sz`, and `rhw` (1 divided
  by the view depth), plus colour and texture coordinates (`tu`, `tv`).
- **Render state:** a Direct3D switch set before drawing, such as "depth test on" or the blend factors.
- **ReShade:** a tool that adds screen effects on top of a game's finished picture. The owner runs it on top of
  dgVoodoo2, which turns the game's DirectX 5 calls into Direct3D 11.
- **Texel:** one pixel of a texture. **Bilinear filtering** blends the four nearest texels, so a texture edge can pick
  up colour from outside the intended area unless the coordinates are pulled in by half a texel (a **half-texel
  inset**).

**What OpenTM2 did, and what the PC exe has today:**

| Item | OpenTM2 technique (source) | PC exe today (x97n, static) | First guess |
|---|---|---|---|
| Depth buffer | Per polygon: opaque polygons test and write depth, see-through ones only test, the sky slots (4090-4095) and 2D are drawn in order without a test; a bias of a quarter depth unit per slot keeps decals on walls; extra push and pull rules for deliberate slot offsets (lava, ice, shadows); emptied before each view's table walk (`src/runtime/gpu.c:97-109`, `:322-394`; `third_party/patches/psyz-20-depth-buffer.patch:9-23`, `:105-118`; `docs/RENDER_PLAN.md:298-324`) | Every 3D vertex already carries `sz` = scaled view z and `rhw` = 1/z (`0x4914FA`-`0x49162F`). No Z surface is created (surface wrapper `0x4B4828`), and the Z states are off (`0xC84F94`-`0xC84F9C`, sent at `0x4B6015`-`0x4B6048`). The 2D codes write a constant `sz` 0.1 and `rhw` 10 (dispatcher `0x4B67D0`) ([pilot 07](../rosetta/07-draw-order-and-depth.md) F2, F3, F13, F14) | Port |
| Corners behind the eye | Clip z = 1/64 for corners with w <= 0, so ground under the camera does not vanish (`psyz-24-depth-behind-eye.patch:10-15`) | The PC clips in 3D floats against z = 0.1 before projecting ([pilot 07](../rosetta/07-draw-order-and-depth.md) F11), so no vertex behind the eye reaches Direct3D | Not needed (confirm) |
| Car flicker (D11) | The cause: a car spans about 25 slots, so parts that share a slot swap as it turns (`src/vplus/precise.c:17-22`). Fixes: 4x finer slots in car select (`precise.c:66-74`), depth, and "ties to the later polygon" in the podium scene (`gpu.c:378-386`) | The same slot formula (`0x48F798`); inside a slot the newest primitive is drawn first (insert `0x491677`, head insert `0x4966CC`) | Port (exact sort inside a slot; no new table) |
| Seams (D1) | Four causes met: texels from outside the polygon (clamp to its own texels, `psyz-12-precise-vertices.patch:3138-3160`; atlas cells inset half a texel, `psyz-10-texture-hd.patch:206-212`), hairline gaps between meshes (grow opaque polygons 0.3 px, `psyz-16-seam-edges-cutouts.patch:5-56`), near-polygon cutting (`precise.c:1-9`), T-junction cracks hidden by a matching clear colour (`src/vplus/fixes.c:8348-8361`) | No near cutting: 3D clipping, and a polygon whose largest z is 1.0 or less is dropped (`0x48F0FF`). Filtering is chosen per texture (toggle `0x4B611C`, state `0xC84FAC`, flag `+0x2C` of the records at `0xE40000` + `0x30` x id). New lead from this handoff's preparation, below: linear-filtered textures already get a half-texel inset | Port (tests are one build each) |
| Blending (N7-N10) | The PS1's four blend modes decoded: half, add, subtract (needs reverse-subtract blending plus a second pass), quarter add ([note 05](../subsystems/05-rendering-patches-late.md), psyz-32's decoded shader) | Each primitive's blend mode sits at packet `+0xC`; the smoke's blend state is not located ([pilot 07](../rosetta/07-draw-order-and-depth.md) F13; [ROADMAP_MAPPING](../ROADMAP_MAPPING.md) N8) | Port for multiply and half blends; reverse subtract needs a wrapper (Direct3D 9 has `BLENDOP`) |
| Texture banks | Extra texture memory as GPU array layers (`psyz-15-texture-banks.patch`, `psyz-21-bank-numbers.patch:13-24`) | Textures are DirectDraw surfaces, one per texture (loader `0x4C01BC`, `0x4C01FD`; the mod's own `0x12A851C`; handle table `0xE30000`). The limits are the stock texture buffer `0x74AF98` and the mod's count check `0x7F0` ([ROADMAP_MAPPING](../ROADMAP_MAPPING.md) B8, F6) | Not needed as such; the budget question belongs to [H05](H05-car-pipeline-and-new-car-slots.md) |
| HD textures | OpenTM2's "sharper textures" are the 1997 PC version's own 108 arena textures at 2x, matched by CRC-32, drawn colours-only, re-checked when memory is overwritten, see-through texels given their neighbours' colour (`src/vplus/hd_textures.c:1-14`, `:122-173`; `src/assets/uibuild.c:2255-2300`; `docs/FIRST_RUN_SETUP.md:76-84`) | The mod already runs those PC textures natively. The wish is a loader for upscaled textures beyond the game's own sizes. New lead below: `tu`/`tv` are normalized from each texture's recorded size | Port (a hook at texture creation) |
| Overlay blend and dim | Black-keyed blended rectangles, and a "dim by half" mode for menus over a running match (`psyz-30-overlay-blend.patch:9-20`; `psyz-31-overlay-dim.patch:8-18`); a near-black letter edge, `dark_edge` (`src/ui/options.c:17636-17670`) | HUD primitives go through DrawPrim `0x4967F4`, which in Direct3D mode draws at once (`0x4963B4` -> `0x4B67D0`), outside the ordering table | Port (a black half-blend tile; offset passes for a letter edge, N1) |
| Smooth scaling | Integer nearest, "sharp bilinear", or 2:1 halving to the window size (`psyz-29-smooth-present-scale.patch:7-111`) | The mod's DESKTOP modes stretch the render to the window | Port in the mod's present code, or wrapper |
| Resolution | Internal scale = window height / 240 (`src/runtime/gpu_psyz.c:318-335`) | The NORMAL window draws 640x480. The x97n DESKTOP modes already render above it, up to a 2048 x 2048 cap that the kit's `ddprobe` checks; the front-end menus are 640x480 2D screens | Port (raise the cap where `ddprobe` allows); menus need a 2D rescale or a wrapper |
| Hor+ widescreen | Squeeze the camera's x axis by k and open the side cull planes in the view-mode table (`src/vplus/wide.c:1-12`, `:28-111`) | No view-mode table ([pilot 05](../rosetta/05-radar-views-hud.md) F15). Both exits of the vertex transform go to the mod's x-squeeze hook `0xE10D00` ([pilot 07](../rosetta/07-draw-order-and-depth.md) F7) | Port ([ROADMAP_MAPPING](../ROADMAP_MAPPING.md) B6) |
| HUD separate from the world | Each view has its own 3D table and the HUD its own (`src/vplus/port_config.c:178-180`); interpolated frames draw the HUD after the world (`src/vplus/interp.c:651-665`) | The HUD function `0x434710` is called only by the mod. New lead below | Port (a hook between the world and the HUD) |
| Menus presented as frames | No menu-specific fix. Related: in Uncapped mode, if nothing was presented for 33 ms, a frame is presented anyway (a pacing fix, `src/runtime/gpu_psyz.c:484-496`; [note 04](../subsystems/04-rendering-core.md)); also in Uncapped mode, shell scenes are redrawn on the display's clock (`src/vplus/interp.c:928-940`); menus are drawn at window resolution as overlays (`psyz-07-overlay.patch`) | ONE PLAYER and the full-width menus are not presented as frames, so ReShade effects freeze there (a known problem). The front-end scene loop `0x46A5FC` has BeginScene and EndScene per frame | Port (re-present the last frame at a steady rate) |
| Vulkan or Direct3D 12 output | PSY-Z on SDL3 | Direct3D 5 HAL device | Wrapper (dgVoodoo2 already outputs Direct3D 11) |

**Three leads found while preparing this handoff** (static, in the x97n exe, not yet checked in game):

1. **The HUD is drawn immediately, outside the ordering table.** DrawPrim `0x4967F4` calls the dispatcher directly in
   Direct3D mode. The HUD function `0x434710` has callers only in the mod ([pilot 05](../rosetta/05-radar-views-hud.md)
   F8): the two-player wrapper `0xE19A80`-`0xE19AC6` and `0xE1D600`-`0xE1D82A`. `0xE1D600` is reached from the software branch of the battle loop (`0x46C96D`, before
   that branch's table walk) and from `0x12C6600`, which `0xE18D16` calls. A BeginScene comes just before that call on
   one path only (`0xE18D10: call 0x4B5F94`): the routine from `0xE18C20` first checks mod flags (`[0x129C001]`,
   `[0x129CA41]` and more); when they are set it ends the scene (`0x4B5FB8`), locks the render target, unlocks it and
   opens a new scene; otherwise it jumps straight to `0xE18D15`, with no new scene. So in Direct3D mode the mod may
   already draw the HUD after the world, in a scene of its own on that path. If so, a hook there can separate the HUD
   from the world.
2. **Texture coordinates come from each texture's recorded size, and linear-filtered textures get a half-texel
   inset.** In the vertex emit, point-filtered textures get `tu` = u x 1/(width x 4096) (`0x491391`-`0x4913DF`; the
   width and height are read from `0x1270004` and `0x1270008` + `0x30` x id). Linear-filtered ones get a scale of
   (width - 1)/width^2/4096 plus an offset of 0.5/width (`0x4913E8`-`0x49145A`, constants 4096.0, -1.0 and 0.5 at
   `0x4E2DDC`-`0x4E2DE4`; the arithmetic was checked by simulating the FPU steps). That maps texel coordinates into
   [0.5, size - 0.5]: a half-texel inset. For D1 this has two sides. Bleeding past a texture's own edge is unlikely, but
   two different textures meeting at a seam are each pulled in by half a texel, which could leave a faint line. For HD
   textures it means a larger replacement surface keeps the same normalized coordinates if the recorded size stays
   the same.
3. **The mod's second-view pass sets the menu flag while it re-emits.** `0xE19CB0`-`0xE19D10` pushes `[0x510DC4]`, sets
   it to 1, emits the scene for view 1, then restores it. Any per-view change (a depth clear, a HUD hook) must keep
   this.

**What does not carry over** ([ROADMAP_MAPPING, What does not carry over](../ROADMAP_MAPPING.md#what-does-not-carry-over)):
the near-polygon cutting, the PS1 render caps, the camera-view table, and OpenTM2's "lower a mesh's shift" trick for
finer slots. On the PC the shift also scales the near and far planes, so scale the depth key instead.

## Inputs to read first

1. [rosetta/07-draw-order-and-depth.md](../rosetta/07-draw-order-and-depth.md): the whole pilot. The ordering tables
   and slot arithmetic (F4-F10), the near clipping (F11), the vertex depth and the Z states (F2, F3, F13), the 2D
   primitives (F14), who draws the table (F15), and its "What this means for the roadmap" section.
2. [subsystems/04-rendering-core.md](../subsystems/04-rendering-core.md): why car parts flicker (about 25 shared slots
   per car), the seam causes, the HD texture design, Hor+.
3. [subsystems/05-rendering-patches-late.md](../subsystems/05-rendering-patches-late.md): the depth buffer inside
   painter's order, the decoded blend modes, the overlay, smooth scaling.
4. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md): D1, D11, N6-N10, B1, B2, B6.
5. [FEATURE_GAPS.md](../FEATURE_GAPS.md) section 1.4 and rank 8 (depth buffer) and rank 18 (Hor+).
6. [rosetta/05-radar-views-hud.md](../rosetta/05-radar-views-hud.md) F8 (where the HUD sits), F15 (no view-mode table),
   F17 (the scene walk draws random numbers in visibility order).
7. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md) section 8 (rendering).
8. [rosetta/README.md](../rosetta/README.md) (method, transfer rules, address map) and
   [rosetta/tools/README.md](../rosetta/tools/README.md) (the `draw_*.py` scripts).
9. OpenTM2, read as data: `docs/RENDER_PLAN.md:298-324`, `src/runtime/gpu.c:97-109` and `:318-394`,
   `third_party/patches/psyz-20-depth-buffer.patch:9-23` and `:105-118`, `psyz-24-depth-behind-eye.patch:10-15`,
   `psyz-16-seam-edges-cutouts.patch:5-56`, `src/vplus/precise.c:1-22,66-79`, `src/vplus/hd_textures.c:1-14`.

## Prerequisites and setup

- **The exe.** A copy of the newest mod exe (x97n or later; the x97n kit is this repository's `x97n-test` release,
  `TM2_x97n_test_kit.zip`, with download steps in [H03](H03-ps1-pc-rosetta-stone.md)). Record its MD5. All
  addresses here are from the x97n test-kit exe (MD5 `c4128b3ae5cd3172788f9174036a1f13`). The mod's sections move between builds, so re-find the mod's
  addresses (`0xE1xxxx`, `0x12Axxxx`-`0x12Cxxxx`) in the newer exe first.
- **Static tools.** Python 3 with `pefile` and `capstone`. Use the scripts in
  [`rosetta/tools/`](../rosetta/tools/README.md) and run them with `python -I` from a folder that does not hold the
  exe.
- **OpenTM2 source.** The v1.1.11 source archive, extracted into its own empty folder and read as data. Never build or
  run anything from it.
- **In-game work.** Only on the owner's Windows PC, on a test copy of the game, through the scripted test kit: read
  memory, write only documented DEBUG bytes. Every visual change ships as a test build with a DEBUG row whose ORIGINAL
  setting keeps today's look exactly.
- **Wrapper path.** The owner normally plays through dgVoodoo2 and ReShade. Test every prototype twice: with the plain
  Direct3D path and through dgVoodoo2.
- **Owner decisions.** Which items to pursue after the decision table (for example a full depth buffer, or an HD
  texture loader); the Direct3D 9 renderer path is the owner's and Session A's plan.

## Checklist

**Phase 1: confirm the starting facts (static, any machine)**

- [ ] 1. Claim the handoff (protocol step 1). Note the exe and its MD5 in the progress log.
- [ ] 2. Re-run pilot 07's checks on the newest exe: the Z states (`0xC84F94`-`0xC84F9C`), the surface wrapper's caps
      (`0x4B4828`), the vertex fill (`0x4914FA`-`0x49162F`), the 2D codes' constant depth (`0x4B67D0`). Record any
      address that moved.
- [ ] 3. Trace the HUD path (lead 1): from `0x434710`'s callers to the frame's draw order in Direct3D mode. Answer:
      is the HUD drawn after the world's table walk, in a separate BeginScene? Where exactly is the boundary between
      "world done" and "HUD starts"?
- [ ] 4. Trace the texture-coordinate setup (lead 2): confirm both branches (`0x491391`-`0x4913DF`,
      `0x4913E8`-`0x49145A`), find who fills the size records at `0x1270000` and the filter flags at `0xE40000`, and
      list every other reader of the size fields.
- [ ] 5. List every `SetRenderState` call in the dispatcher `0x4B67D0` and its helpers with the values pushed
      (`draw_vtcalls.py`). Map the packet's blend mode (`+0xC`) to the source and destination blend factors.
- [ ] 6. Find where texture surfaces are created and the handle table `0xE30000` is filled (`0x4C01BC`, `0x4C01FD`,
      `0x12A851C`). This is the hook point for an HD loader.
- [ ] 7. Trace the mod's slot code `0x12A8822` and its walk hook `0x12C2000` before any change to the slot lists.

**Phase 2: one-variable tests in game (the owner's PC, test copy, scripted kit)**

- [ ] 8. Read the renderer flag `0xC85008` (expect 1 with Direct3D) and the Z states (expect 0, 0, 4).
- [ ] 9. D1, test A: a test build whose DEBUG row forces point filtering on every texture. Take a screenshot pair at
      the tunnel seam with the row off and on.
- [ ] 10. D1, test B: switch off the half-texel inset (use the point branch's scale with linear filtering). Does the
      faint line change?
- [ ] 11. D1, test C: set the level's clear colour to magenta through the background-colour call `0x494D80`. A crack
      in the geometry then shows magenta.
- [ ] 12. D1, test D: lower the near-drop threshold at `0x48F0FF` (1.0) to the near plane, 0.1. Does a hole close to
      the camera close?
- [ ] 13. Write down which test changed the seam. If none did, the cause is most likely in the level geometry (a gap
      or T-junction between separately drawn meshes); record that for [H04](H04-level-formats-and-structure-study.md).
- [ ] 14. D11: snapshot table A's heads (`0x58291C`, 16 KB) with a car filling the screen and count its slots (expect
      about 25). Record flicker on the car-select car and in a match, with a fixed camera and a screenshot sequence.

**Phase 3: prototypes (test builds by Session A, each behind a DEBUG row with ORIGINAL)**

- [ ] 15. D11 exact sort: replace the head insert at `0x491677` with an insert that keeps each slot's list in
      descending depth (the packet holds every vertex's `sz` at `+0x14 + 0x20*i + 8`). Stop at the slot's end marker.
      Add a tie rule (an epsilon, or insertion order for near-equal depths), and keep other packet codes in their
      insertion order. Row: CAR SORT ORIGINAL / EXACT. Measure flicker frames and check decals and guns over doors.
- [ ] 16. Depth step 1 (control): create a Z surface (`DDSCAPS_ZBUFFER`, `DDSD_ZBUFFERBITDEPTH`, the deepest format the
      device lists) and attach it to the render target before `CreateDevice` (`0x4B5E1C`). Keep `ZENABLE` off. Expect
      no visible change and no lost frame rate.
- [ ] 17. Depth step 2, cars only: remap `sz` at `0x491511` into 0..1 (for example 1 - 0.1 x `rhw`, from the near plane
      of 0.1), clear Z at each BeginScene (`0x4B5F94`) and per view (also in the mod's second pass,
      `0xE19C97`-`0xE19D38`), and switch `ZENABLE` and `ZWRITEENABLE` on only for car meshes' code-`0x80` packets. The
      dispatcher cannot tell a car's packet from another, so tag car packets when they are emitted (for example in
      packet `+0x10`, once pilot 07's check that it is unused is done). Row: DEPTH OFF / CARS.
- [ ] 18. Depth step 3, world: OpenTM2's rules on the PC. Opaque code-`0x80` packets test and write; see-through ones
      (packet `+7` has bit `0x02` set) test only; every other code, the sky and the HUD draw without a test; additive
      effects never write; a small bias per slot keeps decals and shadows on their surfaces. Row value: WORLD.
- [ ] 19. Through dgVoodoo2: does the Z surface work, and can ReShade read the depth buffer for real depth effects?
      Record the frame time at 60, 120 and 240 fps for each row value.

**Phase 4: the other items (decide; prototype only where cheap)**

- [ ] 20. Blending (N8): with the render states from item 5, prototype SMOKE rows: ORIGINAL, DARK (multiply: source
      factor ZERO, destination INVSRCCOLOR), HALF (half blend with dark texels). Coordinate with the N8 build.
- [ ] 21. HD textures: a test build that replaces one known texture with a 2x surface and keeps its recorded size.
      Does it draw in the right place and sharper? Record the largest texture size the device accepts (a
      `ddprobe`-style query) and how the half-texel inset behaves at 2x and 4x.
- [ ] 22. Menus presented as frames: in the mod's present code, re-present the last front-end frame every 16 ms when
      nothing else was presented, on the pattern of OpenTM2's 33 ms present guard (an Uncapped pacing fix there).
      Check that ReShade effects animate on ONE PLAYER and the full-width menus.
- [ ] 23. HUD separate: at the boundary found in item 3, add a hook that signals the watcher (or copies the
      world-only frame) before the HUD is drawn. With depth on, make sure the HUD draws with the Z test off.
- [ ] 24. Resolution and Hor+: read `0x9F7808`, `0x9F780C` and `0x9F7818` in each WINDOW mode; decide whether to
      raise the 2048 cap (the kit's `ddprobe` lists what the device accepts); apply psyz-29's scaling rules to the
      DESKTOP modes where the picture is stretched.

**Phase 5: write up and hand back**

- [ ] 25. Fill the decision table (see Deliverables) for every row above, with evidence, effort and the owner decision
      each needs.
- [ ] 26. Add verified addresses to the [address map](../rosetta/README.md#address-map), marked with the exe they were
      found in.
- [ ] 27. Update the progress log and the status (protocol step 5). Add new handoffs for items that grow (for example
      "full depth buffer").

## Deliverables

- `research/opentm2-v1.1.11/results/H06-rendering-decisions.md` (create the folder if needed): one row per technique
  with the route (port, wrapper, adopt, not needed), the evidence (addresses with short disassembly, in-game reads,
  test results), the effort and the decision the owner must make.
- Test-build specs for Session A, one per prototype: CAR SORT, DEPTH (steps 1-3), SMOKE, HD texture test, menu present,
  HUD hook. Each names its DEBUG row, its ORIGINAL setting and its pass criteria.
- New static scripts in [`rosetta/tools/`](../rosetta/tools/README.md) (prefix `render_`), listed in that folder's
  README.
- Rows for the address map.
- Screenshots and frame captures stay on the owner's PC. The public notes describe results in words and numbers.

## Acceptance criteria

- Every row of the starting table has a route backed by evidence, not by inference alone, and a confidence.
- D1: tests A-D were run (or each skip is explained), and the cause is named or narrowed to one candidate.
- D11: the exact-sort build shows no part swaps on the car-select car across a full turn, introduces no new swaps of
  decals or guns, and with the row on ORIGINAL its screenshots are pixel-identical to the unpatched build.
- Depth: at least the CARS value works with the Z test on, with ORIGINAL pixel-identical, and the frame-time cost is
  measured at 60, 120 and 240 fps, both plain and through dgVoodoo2.
- Nothing public contains game files, screenshots of game art, personal details or local paths.

## Pitfalls

- **The x97n exe is not stock.** The mod hooks many sites on these paths ([pilot 07](../rosetta/07-draw-order-and-depth.md),
  "Not found / open" lists 41). Keep the walk hook's displaced instructions (`0x12C2007`-`0x12C2011`), the insert
  hook at `0x49167C` and the slot code `0x12A8822` working.
- **`sz` is not 0..1.** It is the scaled view z, from the near plane 0.1 to a far plane of 300, 500 or 65536 depending
  on the detail option ([pilot 07](../rosetta/07-draw-order-and-depth.md) F16). Map it through `rhw`. A 16-bit depth
  buffer is coarse at the far end: prefer the deepest format the device lists. OpenTM2's reversed depth helps only with
  a floating-point buffer.
- **2D primitives carry a fake depth** (`sz` 0.1, `rhw` 10). Draw them with the Z test off, or they hide the world.
- **Do not lower a mesh's shift** to get finer slots: on the PC it moves the near and far planes too. Scale the depth
  key instead.
- **Depth rules from OpenTM2's experience:** see-through polygons test but never write; additive glow and fire never
  write; decals and shadows need a pull toward the eye; point sprites (pickup names, smoke, sparks) are tested half
  their size nearer, at least 96 units for small ones (`src/runtime/gpu.c:201-213`), or a turning model cuts through
  them.
- **The mod's second-view pass** sets `[0x510DC4]` to 1 while it re-emits (lead 3). Clear depth per view, and do not
  disturb that flag.
- **Render-only means render-only.** The battle's scene walk culls by camera depth and draws random numbers in
  visibility order ([pilot 05](../rosetta/05-radar-views-hud.md) F17). A depth test does not change the walk, but a
  change to culling or draw distance can change game state online.
- **The software renderer** has no Z path. Every row must leave it unchanged.
- **Owner rules:** every change behind a DEBUG row with an ORIGINAL setting; visuals stay local online; scripted tests
  on test copies only; nothing typed into a game window while the owner plays.
- **Licences:** PSY-Z's changes are MPL-2.0, so re-implement techniques instead of copying code. Credit OpenTM2
  ("from OpenTM2 by Tokatta007, MIT") when quoting its code.

## Progress log
