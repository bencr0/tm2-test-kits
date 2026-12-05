# Rendering core: GPU/GTE path, render plan, render-quality features, PSY-Z patches 01-16 (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 turns the PS1 game's GTE math and GP0 ordering tables into PSY-Z/SDL3 GPU draws, and the
> render-quality features built on that path. Files: `src/runtime/gpu.c`, `gpu_backend.h`, `gpu_null.c`, `gpu_psyz.c`,
> `gte.c`; `docs/RENDER_PLAN.md`; `src/vplus/precise.c`, `interp.c`, `wide.c`, `hd_textures.c`, `render_stats.c`;
> `third_party/patches/psyz-01` to `psyz-16`. All read in full, except patches 10, 12, 15 and 16: there the header, file
> list and every logic hunk were read and the embedded DXIL/MSL/SPIR-V byte arrays skipped. Patches 19 and 20 were
> skimmed only for the APIs this slice calls; 17-33 belong to another slice.

## Summary

OpenTM2 leaves the PS1 renderer's logic alone. The game still builds 320x240 frames from GTE projections, ordering
tables (OTs) and GP0 packets. Only the "hardware" is replaced: `gte.c` is a register-exact GTE, `gpu.c` is a synchronous
GP0/GP1/DMA front end, and PSY-Z (an SDL3 GPU renderer that draws into an upscaled copy of VRAM) does the rasterising.
The quality features sit on top of that path and do not change game state:
- subpixel "no wobble" vertices and perspective-correct textures (a PGXP-like float shadow of each GTE projection,
  matched to packet words by guest address);
- a depth buffer that replaces the PS1's painter's order for 3D polygons;
- anamorphic Hor+ widescreen;
- 60 fps and uncapped in-between frames drawn from blended poses, while the 20 Hz simulation stays bit-identical;
- the PC version's sharper arena textures;
- capacity counters.

It is mature and heavily instrumented: dozens of `TM2PC_*` trace variables, "ps1" modes that draw byte-identical frames,
and replay/`rand()` determinism checks. Most fixes came from playtest reports. None of the code drops into the TM2 PC
mod, because OpenTM2 never touches the 1997 PC exe. It is still the best map we have of how this game's renderer works:
the OT slot mapping, the caps, the view-mode table, the effect-record layouts, why car parts flicker, why seams open at
subpixel precision, and how to add a depth buffer to this exact painter's-order design. It also carries a PS1-to-PC
texture index table (108 pairs). And it holds a warning for our frame-rate and online work: in this game, **drawing a
view consumes the shared `rand()`**.

## Files

| File | Lines | Role |
|---|---|---|
| `src/runtime/gpu.c` | 783 | GP0/GP1 front end, DMA OT walk, PS1 size limit, precise-vertex lookup, depth-test and bias decisions |
| `src/runtime/gpu_backend.h` | 45 | Backend interface: commands, VRAM transfers, polygon with floats, texture banks, depth |
| `src/runtime/gpu_null.c` | 46 | Headless backend: VRAM in RAM, draws only counted |
| `src/runtime/gpu_psyz.c` | 557 | PSY-Z backend: GP0 queue, VRAM ops, 24-bit movies, resolution/dither, vsync, window modes, Escape, capture, banks |
| `src/runtime/gte.c` | 800 | Register-exact GTE plus the float projection, TR fraction, car-select TR smoothing, NCLIP near fix |
| `docs/RENDER_PLAN.md` | 552 | Research and status: draw distance, Hor+, no wobble, depth buffer, 60 fps, decomp requests R1-R3 |
| `src/vplus/precise.c` | 80 | Wrap of the model emitter 800CDC54: near threshold 0, finer sort, damaged-mesh guard |
| `src/vplus/interp.c` | 1155 | In-between frames (60/uncapped), visual RNG stream, per-step HUD/radar logic, shell scenes |
| `src/vplus/wide.c` | 153 | Anamorphic Hor+: view-mode rows, cull planes, present aspect, widened captures |
| `src/vplus/hd_textures.c` | 207 | The PC version's 2x arena textures, matched by CRC and drawn colours-only |
| `src/vplus/render_stats.c` | 116 | Capacity counters (matrix slots, meshes, packet bytes) and an F3 HUD line |
| `third_party/patches/psyz-01..16` | 14-7,759 each | PSY-Z fixes and features (table below) |

## How it works

### Data flow (frame of a battle)
1. Game code (recompiled C) runs GTE ops through `gte_command` / `gte_read_*` / `gte_write_*`
   (`src/runtime/gte.c:190-366`, `:617-800`). The recompiler emits every `swc2` as `gte_store_data`
   (`tools/recomp/recompile.py:82`), which stores the word and, for SXY0-2/SXYP, records the float projection by guest
   address (`src/runtime/gte.c:483-495`).
2. `DrawOTag` reaches DMA channel 2 in linked-list mode: `gpu_dma_inner` (`src/runtime/gpu.c:706-775`) walks the OT in
   guest RAM, passes each word's address along (`gpu.c:763-766`), tags packets with their OT slot (`port_ot_slot`), and
   decides "view's 3D" versus HUD (`port_ot_is_world`, `src/vplus/port_config.c:188-203`; the game's 4 OTs at retail
   0x801E5A8C, 0x4000 bytes each).
3. `gpu_write_gp0` frames commands (`gpu.c:48-65`, `:578-658`). Polygons go through `polygon()` and `send_polygon()`
   (`gpu.c:254-521`): floats are looked up for every vertex, the PS1 size limit is applied when needed, then
   `backend->polygon` or `backend->polygon_depth` is called.
4. `gpu_psyz.c` pushes the floats (`Psyz_GpuPushPrecise[Depth]`), then the GP0 words (`gpu_psyz.c:187-212`). PSY-Z takes
   one float entry per polygon in GP0 order (patch 12) and draws in VRAM space at `internal_res` times scale. The display
   area is blitted to the window at VBlank (`gpu_psyz.c:474-500`).

Execution is synchronous (`gpu.c:1-7`): the frame is drawn once `DrawOTag` returns, so buffers can be reused at once and
the host can redraw at will. `interp.c` is built on that.

### GPU front end (`gpu.c`)
- **PS1 size limit:** a triangle with vertices more than 1023 px apart in x, or 511 in y, is skipped. A quad is two
  triangles (v0v1v2, v1v2v3), and the surviving half is re-emitted as a triangle (`gpu.c:67-84`, `:495-520`). Retail
  relies on this to drop half-clipped ground and sky polygons near the camera. Depth-tested polygons skip the limit (the
  graphics card clips them), but effect quads keep it, or a sprite at the eye covers the view (`gpu.c:294-308`,
  `:473-474`).
- **Effect quads** (sprites and beams from emitter 800CDC54, built as projected centre +- size): each corner takes its
  midpoint's subpixel offset, found "by value" (`gpu.c:169-223`). Point sprites are depth-tested half their size nearer
  (at least 96 units for sprites of 24 px or less), so a pickup's label does not flicker behind its turning model
  (`gpu.c:201-213`, `:227-245`).
- **Depth decisions** (`gpu.c:322-394`). The depth test applies only in a view's 3D OT, with wobble none, and to slots
  below 4090. Slots 4090-4095 are the sky and backdrops: drawn first, untested. Opaque polygons test and write depth;
  semi-transparent ones (GP0 bit 1) only test. Bias = slot x 0.25 + push. The push rules:
  - A far mesh scaled down by the decomp's GTE range pass is detected from its slot distance against its deepest corner
    (ratio of 1.6 or more), and its depths are multiplied by 2, 4 or 8.
  - A slot farther than the polygon (an OT bias, such as lava under a path) pushes it farther, by up to 32 slot widths
    (opaque polygons only).
  - A nearer slot (decals, shadows) pulls it nearer, by up to 8 widths. Shadows get a fixed 2 widths (`shadow_pull`,
    `gpu.c:113-122`).
  - The podium scene breaks ties inside a slot in favour of the later polygon (`gpu.c:378-386`).
- **OT slot to world distance** (`gpu.c:336-337`): below 1024, s; below 1792, (s-1024)x4+1024; below 3328,
  (s-1792)x8+4096; above that, (s-3328)x32+16384. The depth w is 8 units per world unit.
- **OT walk safety:** Brent cycle detection ends a looping list (`gpu.c:726-740`); unknown opcodes 05-1E and E7-FF are
  reported (`gpu.c:630-637`); the end marker is 0xFFFFFF (`gpu.c:768`). A freeze watchdog reads `gpu_walking`
  (`gpu.c:697`).
- **Texture banks:** CPU transfers read `portVramUploadBank` and go to a bank (`gpu.c:26-35`, `:536-541`, `:585-586`).
  `gpu_banks_clear` empties 31 banks of 1 MB at each match load, so every online machine starts with the same banks
  (`gpu.c:123-159`).
- Every VRAM write (upload, fill, copy) notifies the HD-texture checker (`gpu.c:554`, `:559`, `:595`).

### PSY-Z backend (`gpu_psyz.c`) and the null backend
- The GP0 queue is flushed at 0x3000 of PSY-Z's 0x4000 words, and before any VRAM operation (`gpu_psyz.c:187-194`,
  `:214-251`).
- **24-bit movies:** GP1 0x08 is tracked (widths 256/320/368/512/640; 480 lines need interlace). In 24-bit mode the
  display area is read back each VBlank, repacked as RGB888 and shown through patch 02 (`gpu_psyz.c:253-316`).
- **Resolution:** auto is the window height / 240, capped at `PSYZ_INTERNAL_RES_MAX`; F9 cycles it. Dithering turns off
  when upscaled (`gpu_psyz.c:320-333`, `:361-367`).
- **Vsync:** the driver's vsync is on for Uncapped, and on displays of 59 Hz or more (otherwise 59.83 Hz against 60 Hz
  tears) (`gpu_psyz.c:339-356`). Wobble and depth settings are latched between frames (`gpu_psyz.c:368-372`).
- **Window:** `[video] window = window|borderless|exclusive` (default borderless, `src/settings.c:68`) and
  `display_mode = WxH@Hz` (`settings.c:93-99`). F4's choice is saved; runs with any `TM2PC_` variable stay windowed
  (`gpu_psyz.c:41-57`, `:380-384`).
- Direct3D 12 or Vulkan is required, with Vulkan selectable (`gpu_psyz.c:147-173`). The device and driver are logged
  (`gpu_psyz.c:90-103`). The mouse pointer hides after 180 VBlanks without movement (`gpu_psyz.c:420-432`).
- **Uncapped guard:** after two VBlanks with nothing presented, the frame is presented anyway. Without this, commands
  piled up until SDL's D3D12 backend ran out of memory (`gpu_psyz.c:488-496`).
- `gpu_null.c` keeps VRAM in host memory and counts draws (tests, headless runs) (`gpu_null.c:1-46`).

### GTE and precise vertices (`gte.c`, `precise.c`)
- **Integer path:** psx-spx rules on MAME's structure, with the UNR-table Newton-Raphson divide, saturation and FLAG
  bits. It is checked against retail through fixtures (`gte.c:1-12`, `:73-187`).
- **Float path** in `rtp` (`gte.c:562-605`): the products are recomputed exactly in double, including the TR fraction;
  fx = OFX/65536 + px x H / z. A projection is accepted when sf is 12, it is not saturated (or wobble is none), and it
  lies within 4 px + 1/64 of its distance from the centre of the integer result. "None" also accepts corners near or
  behind the eye (the card clips at w = 0).
- **Lookup** (`gte.c:515-531`): by address first (same word, stored at most 10 VBlanks ago). Otherwise by value, in a
  2^18-entry hash used only in 3D OTs (`gte.c:449-469`, `:506-514`). The shadow table holds one 24-byte entry per guest
  word of the 16 MB RAM (`src/runtime/psx_cpu.h:66`), so about 96 MiB, allocated on first use (`gte.c:421-422`, `:492`).
  RENDER_PLAN's "20 bytes, 8 MB" is out of date.
- **NCLIP fix:** a triangle with a corner near or behind the eye takes its facing from the homogeneous determinant of
  its float corners. This brought back ground tiles that were culled at the bottom of the screen (`gte.c:638-658`).
- **TR fraction:** the fraction of an MVMVA (sf 12, no translation) is kept for a TR write that follows it at once
  (`gte.c:251-258`, `:345`, `:713-717`). Car select and podium cars get per-node quadratic least-squares smoothing over
  12 frames (`gte.c:260-341`).
- **Near pass:** in "none", the emitter wrap sets the near threshold at scratchpad `0x1F800040` (70, or 20 in split
  screen) to 0, so `renderNearPolys` never cuts polygons into integer pieces (`precise.c:1-14`, `:75-79`). The same wrap
  drops draw entries whose mesh pointers lie outside memory or whose primitives are not at +0x2C/+0x58: such meshes froze
  machines and crashed a graphics driver (`precise.c:28-65`). `vp_emit_fine` lowers each entry's shift (+0x10) by 2 for
  car-select cars, so slots are 4x finer (`precise.c:17-22`, `:66-74`).

### In-between frames (`interp.c`)
- The simulation is untouched. In the VBlanks the main loop waits through (`hle_VSync(0)` calls `interp_vsync`,
  `src/runtime/hle.c:255-256`), host code draws the world again at t = 1/3 and 2/3 between steps j-2 and j-1. The game
  shows each step one step late (`interp.c:1-29`, `:1067-1087`).
- **Pose capture:** at view 1's `renderScene` each step, pool objects (+0x80 matrix, +0xA0 angles, +0xA8 position) and
  the cameras with their parents go into a 4-entry ring. Other views are captured at their first `renderScene`
  (`interp.c:176-279`).
- **Blending:** positions are lerped, angles take the shortest arc (4096 per turn), and matrices are lerped then made
  orthonormal (Gram-Schmidt). Anything not drawn in both steps, or moved more than 400 (cameras 512), snaps
  (`interp.c:290-328`). Effects are blended too: sprites, impacts, bullet streaks, car bodies and debris bursts; sprites
  that follow a car are re-pointed at its blended object (`interp.c:343-448`).
- **Redraw** (`interp.c:532-681`). It saves the pool, cameras, eyes, matrices, scratchpad, effect regions and GTE. It
  gives each frame record the redraw's own OT at 0x80C00000 and its twin record's packet buffer. Then it runs ClearOTagR,
  viewProc, streaksDraw (drawing only), fxSpritesDraw, debrisDraw and renderScene, presents with DrawSync, PutDrawEnv,
  PutDispEnv, DrawOTag and the HUD, and restores everything.
- **Once per step:** animation steps do nothing on a redraw. The model animators' `rand()` is moved to a private seed
  (`interp.c:733-759`). The HUD message timer, marker blink, radar swap, taser arcs and target car are also handled
  (`interp.c:783-926`).
- **Uncapped:** frames are drawn and presented from the pacing wait on the display's clock (`interp_extra`,
  `interp.c:1106-1155`; `src/main.c:445-447`). Shell scenes are redrawn through a `screenCarEnding` wrap
  (`interp.c:928-1052`). Kill-cam frames copy the whole 16 MB RAM in and out each frame (`interp.c:688-723`).

### Hor+ widescreen (`wide.c`)
- k = the window's aspect / (4/3); it is used above 1.01 and capped at 3 (`wide.c:30-38`).
- Before a level's views are made (`src/vplus/four.c:448-451`), each view-mode row is patched (16 rows in the moved
  table, 9 in retail's; rows 7, 8 and 13 are skipped). The X axis at +0x28 becomes X/k, and the side planes
  (+0x30/+0x32, +0x38/+0x3A) open to atan(k x tan a) (`wide.c:52-79`).
- `Psyz_VideoSetGameAspect(4/3 x k)` stretches the picture while a round runs (`wide.c:84-89`).
- A resize mid-round re-applies the rows and each live camera's plane copy at +0x40/+0x42/+0x46/+0x48
  (`wide.c:94-111`).
- Captured frames are widened for the pause screen, results and photo mode (`wide.c:120-153`). The HUD squeeze lives in
  `hud_layout.c` (another slice).

### Sharper textures (`hd_textures.c`)
- **Setup** (`src/assets/uibuild.c:2257-2300`) writes `ui/hd_arena.bin`: "TM2H", version 1, a count, then per entry
  the CRC-32 of the PS1 TIM's bytes, the PC picture's width and height, and its RGBA. See-through pixels get their
  neighbours' colour (4 passes), so filtering does not darken edges.
- **At arena load** (`bitmapParseContainer(0x80019C40, 0)`, `src/vplus/fixes.c:7347-7348`) the "TXSP" pack is walked
  and every TIM CRC'd. A match must be an indexed (4/8-bit) texture with the PC picture exactly 2x its size. The page,
  CLUT and UV rectangle are computed, VRAM's pixel and CLUT CRCs are checked, and a colours-only replacement is
  registered (`Psyz_VideoSetTextureColorsHD`, slots 16-207) (`hd_textures.c:122-173`). The PS1 texel still decides
  transparency, semi-transparency and edges.
- Any later VRAM write over a slot re-checks the CRCs and drops the slot if they changed (`hd_textures.c:181-194`).
- An optional heart health-pickup picture is matched by pixel CRC 0x1BCE21ED (`hd_textures.c:46-69`, `:151-152`).

### Capacity counters (`render_stats.c`)
The decomp variant's `portRenderStats` holds 5 rows of 0x40 bytes (views 1-4 and the mirror): matrix slots, meshes and
packet bytes, with caps and maxima (`render_stats.c:13-27`). A summary prints each round (`TM2PC_RENDER_STATS=1`: also
every 10 s), and F3 shows a HUD line (`render_stats.c:47-82`). The node limit is 398 in the port's build against
retail's 198 (`render_stats.c:14-16`). Without the hybrid build's symbols it does nothing.

### PSY-Z patches 01-16
Applied in name order to a freshly reset submodule at every CMake configure; PSY-Z's core is MPL-2.0
(`CMakeLists.txt:20-45`).

| # | Purpose | Mechanism (files) | Risks / notes |
|---|---|---|---|
| 01 spu-voice-end | Voices are freed when a sample ends | Key-on clears ENDX; an "end+mute" block sets ENDX and zeroes the envelope and VOLUMEX (`psyz_spu.c`; patch :9, :17-28) | Audio, low risk |
| 02 display-rgb24 | Show the 24-bit (MDEC movie) display | `Psyz_VideoSetDisplayRGB24`: an RGBA texture blitted instead of the display area; capture returns it (`video.h`, `sdl3_gpu.c`, GL stub) (:52-143) | Readback each VBlank; GL unsupported |
| 03 capture-scaled | Screenshots at internal resolution | Downloads the display rectangle of `scaled_vram_render` (:8-54) | Stalls on `SubmitCmdAndWait` |
| 04 video-filter | Smooth video, sharp VRAM | LINEAR blit for the 24-bit picture, NEAREST otherwise (:8-11) | None |
| 05 display-fill | Port pictures at their own aspect | `Psyz_VideoSetDisplayRGB24Fill` (:41-56) | None |
| 06 host-audio | Host volume controls | `Psyz_SpuSetVoiceGain` (0..32768 per voice), `Psyz_SpuCdFlush` (:38-57) | None |
| 07 overlay | Port HUD and menus at window resolution | Up to 64 opaque RGB rectangles blitted over each present; composited into captures (:53-216) | Opaque only (a later patch, 30, adds blending) |
| 08 load-image-hd | A sharper picture over a VRAM rectangle | Blits into the upscaled VRAM after LoadImage; does nothing at 1x (:54-135) | Lost on the next VRAM sync |
| 09 game-aspect | The present half of anamorphic widescreen | `Psyz_VideoSetGameAspect` overrides the present aspect (:38-56) | None |
| 10 texture-hd | HD texture replacement | `Psyz_VideoSetTextureHD`: 16 slots of 512 px cells in a 2048x2048 atlas; HDBlock UBO keyed by page base, CLUT (or 16-bit) and texel rectangle; shader loop; alpha < 0.02 is see-through; premultiplied blend; vertex colour modulates (:63-291) | Per-fragment loop; about 3.5k lines of shader blobs to keep in step |
| 11 window-mode | Window / borderless / exclusive | `Psyz_VideoSetWindowMode` (0/1/2); F4 toggles window and the last fullscreen kind; one fullscreen kind to another goes through a window; applied before first show (`sdl3_common.h`; :38-134) | None |
| 12 precise-vertices | Subpixel and perspective-correct polygons | `Psyz_GpuPushPrecise` FIFO of 16,384 entries taken in order by `PreciseApply`. `Vertex.x/y` become float, plus `w` and `uvb[4]`. The vertex shader outputs `(x*w, -y*w, 0, w)`; the fragment shader clamps each texel to the polygon's own UV rectangle (:24-60, :97-155, :187-223, :3141-3156) | FIFO order must match GP0 order exactly; the GL path only changes its attribute type |
| 13 precise-seams | Close hairline gaps | Opaque precise polygons pushed 0.3 px out from the centroid (:9-45) | Replaced by 16 (thin polygons stayed open) |
| 14 fullscreen-mode | Exclusive fullscreen's mode | `Psyz_VideoSetFullscreenMode(w,h,hz)` (closest mode; 0 = desktop), re-applied through a window (:31-72) | None |
| 15 texture-banks | More VRAM for textures | Banks 1-31 are layers of a 1024x512 RGBA 2D array (grown 8 at a time, at most 32), each with a CPU copy for StoreImage. Tpage bits 9-13 select the bank; `fetchVram` picks VRAM or the bank; HD replacement applies to bank 0 only (:39-338) | Reuses tpage bits that real hardware ignores; 2 MB per layer; growing stalls |
| 16 seam-edges-cutouts | Seams and smooth cut-outs | (a) Outline offset: every edge 0.3 px out along its normal, mitre capped at 2x, quad ring {0,1,3,2} (:5-55). (b) Magnified precise polygons decide see-through from the bilinear coverage of 4 texels (0.5 or more kept), with the colour of the nearest kept texel (:61-128) | Opaque only; with depth, 1/w is re-derived from the polygon's plane (RENDER_PLAN.md:308-311) |

Patches 17-33 (spu-voices, line-range, texture-hd-many, depth-buffer, bank-numbers, voice-banks, flip-uv-*,
depth-behind-eye, vertex-ring, descriptors-vulkan-proton, escape-quits, smooth-present-scale, overlay-blend/dim,
hd-block-vulkan, no-vram-key) and sdl-01/02 are another slice's. This slice depends on 19 (`Psyz_VideoSetTextureColorsHD`,
208 slots) and 20 (`Psyz_GpuPushPreciseDepth` / `Psyz_GpuClearDepth`: depth 1/w, bias in w units).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| `wobble = ps1 / smooth / none` (default none) | Subpixel vertices; "none" adds perspective-correct UV/colour and skips near-polygon cutting | `gte.c:412-607`, `gpu.c:254-431`, `precise.c:75-79`, psyz-12 | shipped |
| `hidden_surfaces = depth / ps1` (default depth) | Depth buffer for 3D polygons with precise depth, with the bias rules | `gpu.c:97-109`, `:322-394`, psyz-20 | shipped |
| Seam closing | Opaque precise polygons grown 0.3 PS1 px | psyz-16:5-55 (replaces psyz-13) | shipped |
| Smooth cut-out edges | Alpha from 4-texel coverage when magnified | psyz-16:61-128 | shipped |
| UV clamp | Precise polygons never sample outside their own texels | psyz-12:3141-3156 | shipped |
| `frame_rate = original / 60 / uncapped` (default 60) | In-between frames from blended poses | `interp.c` | shipped (gaps: RENDER_PLAN.md:424-426) |
| `widescreen = on / off` (default on) | Anamorphic Hor+, k up to 3 | `wide.c`, psyz-09 | shipped |
| `draw_distance` (default farthest) | Far value 4800/6000/8000, or 16000/32000 with the decomp's far distance; online always farthest | `src/vplus/fixes.c:1453-1522` (outside slice) | shipped |
| `resolution = auto / 1-8` (F9), `dithering` | Internal scale; dithering off when upscaled | `gpu_psyz.c:320-367` | shipped |
| `textures = sharpest / playstation` | The PC version's 2x arena textures, colours only | `hd_textures.c`, psyz-10/19 | shipped |
| Texture banks | Extra texture VRAM for car textures (duplicate types, mod cars) | psyz-15, `gpu.c:26-35`, `:123-159` | shipped (hybrid build) |
| `window`, `display_mode`, F4 | Window / borderless / exclusive | psyz-11/14, `gpu_psyz.c:53-80` | shipped |
| 24-bit movies | MDEC frames shown from readback | `gpu_psyz.c:253-316`, psyz-02/04/05 | shipped |
| Overlay, HD image over VRAM | Port art at window resolution | psyz-07/08 | shipped |
| Render stats (F3) | Capacity readout | `render_stats.c` | shipped (hybrid only) |
| Debug traces | `TM2PC_PRECISE_TRACE`/`SHOW`, `OT_LOG`, `DROP_LOG`, `DEPTH_LOG`, `POLY_TRACE`, `HIDE_SLOT`, `TEST_FLIP_CULL` | `gpu.c`, `gte.c` | dev tooling |

## Game knowledge harvested

PS1 retail addresses unless noted. Whether the PC exe matches any of them is unverified.
- **View-mode table** 0x8017EC44: 9 rows of 96 bytes. H at +0x08; view w/h at +0x18/+0x1C; axis {X,Y,Z} = {+-4096, 3690,
  3690} at +0x28; cull planes at +0x30 (right, left, near) and +0x48 (top, bottom, far). Modes: 1 = one player (H 228,
  side planes +-35 degrees), 2/3 = horizontal split, 4 = rear mirror (101x30 at 211,20; X axis -4096), 5/6 = vertical
  split, 7 = shell scenes (`docs/RENDER_PLAN.md:27-31`, `:92-93`; `wide.c:10-12`). Hor+ plane values: 16:9 mode 1
  (-+2991, 2799); 21:9 (-+2586, 3176) (`RENDER_PLAN.md:179-181`).
- viewProc 0x80155E80 sets H and OFX/OFY every frame; viewLoadMode 0x80155B30 copies the planes at view creation;
  viewCreate 0x80155888; the two frame buffers sit at x = 0 and x = 320 (`RENDER_PLAN.md:25-34`).
- **Far clip:** `D_80180DAC` = 4800, copied to `D_80180DA8` each pass by renderScene 0x80152284. The mirror uses an
  immediate 500 (0x801522CC). Objects have no far test: csSphereVisible 0x80149344 checks only the side, top and bottom
  planes and sets the visible flag at +292 (`RENDER_PLAN.md:41-45`, `:124`).
- **Caps:** 280 mesh entries per view (`slti` at 0x801528EC, array 0x801AC810); 198/200 matrix slots; a 0x17CF0-byte
  packet buffer per frame (0x801B600C / 0x801CDD4C). The OT reaches about 40,959 units. Meshes past a cap are dropped
  silently (holes) (`RENDER_PLAN.md:49-50`, `:127-133`).
- **GTE limits:** SZ saturates at 65535, which is 8191 world units at world shift 3; IR1/IR2 at +-32767. **No fog**:
  DQA/DQB are only set by InitGeom, and DPCS is never used (`RENDER_PLAN.md:51-54`).
- **Model emitter** 0x800CDC54: RTPT/RTPS + NCLIP, with SXY written into packets by `swc2`. OT slot = deepest SZ >> the
  draw entry's shift (+0x10 of each 32-byte entry; world shift 3 gives 8 depth units per slot). A car spans about 25
  slots, so a small part and the body next to it share one and swap as the car turns (`RENDER_PLAN.md:57-59`;
  `precise.c:17-21`). Mesh: +4 vertex pointer, +0xC primitive pointer; primitives follow the header at +0x2C (+0x58 for
  the long form) (`precise.c:36-45`).
- **Near polygons:** otz < 70 (20 in split screen) go to renderNearPolys 0x80154690, which cuts them at screen-space
  midpoints. The threshold lives at scratchpad 0x1F800040 (`RENDER_PLAN.md:61-63`; `precise.c:3-14`).
- **OT:** 4096 entries, cleared with ClearOTagR and drawn from entry 4095 down. Slots 4090-4095 are the sky and backdrops
  (`interp.c:473`, `:655`; `gpu.c:323`).
- **Timing:** rtMainLoop runs 0x800D1318-0x800D1A08; rtFrameTime `D_801809E8` = 20 tics (15 in mode 2);
  timerGetFrameTicks 0x8015531C returns 3, so the simulation runs at **20 Hz**. About 34 source files scale by frame
  ticks (`RENDER_PLAN.md:70-77`; `four.c:501`). Each step is drawn into one buffer and shown from the other, one step
  late (`interp.c:10-16`).
- **Rendering consumes `rand()`:** animStepRandom 0x80151BC4, animStepWeightedRandom 0x80151CB8 and animPickPeriod
  0x80151DF4 call the game's `rand()` once per drawn view. The BIOS seed is at 0x80009010. So the camera, the draw
  distance or an extra view changes the battle (`interp.c:734-759`; `RENDER_PLAN.md:403-410`).
- **Object pool** csObjectPool 0x8019A950 (retail 128 objects of 0x128 bytes): +0x08 drawn, +0x10 camera parent, +0x80
  rotation (3x3 s16, 4.12), +0xA0 angles (s16[3]), +0xA8 position (s32[3]). csPoolCount is at 0x801810DC
  (`interp.c:55-65`, `:176-190`).
- **Views:** camera objects 0x80181110, modes 0x80181120, eye positions 0x801A51A8, matrices 0x801A51C0. View 1's frame
  records are at 0x8018118C (pairs of 0x80 bytes: +0 OT, +4 packet start, +8 cursor, +0xC end, +0x10 DRAWENV, +0x6C
  DISPENV). Split flag 0x801809E4, rear-view flag 0x801809DC, human count 0x80181014 (`interp.c:66-73`, `:458-466`,
  `:651-655`; `src/runtime/rebase_table.h:25-36`).
- **Car records:** humans at 0x80187B10, stride 0x814; computer cars at 0x80188B5C, stride 0x854 (9 in retail)
  (`src/vplus/cars.h:23-38`).
  - Human motion block at +0x6DC: position +0x6FC, yaw +0x710, rotation +0x72C. A computer car's motion position is at
    +0x73C.
  - Slot: human +0x04, computer +0x06. Type: human +0x90, computer +0x30.
  - Stats block: human +0x14C, computer +0x4FC; max HP at block +0x3A, HP at block +0xA4. The offsets are inferred from
    the field copy in `interp.c:873-886` (also `:130-133`, `:196-201`, `:329-340`).
- **Effect pools:**
  - fxSprites 0x80185144: 150 records of 48 bytes (+1 follow, +10 frame (negative = free), +20 position, +44 source
    pointer). They are smoke, fire, explosions and flames on burning cars, drawn by fxSpritesDraw 0x80110BE4.
  - Impacts 0x80184E74: 20 x 36. Bullets 0x80181498: 40 x 60 (position +0, previous +0x0C, life +0x28), drawn by
    streaksDraw 0x800D8230. Debris bursts 0x801A3E70: 4 x 0x228. Arcs 0x801847B4: 5 x 20, drawn by weaponArcsDraw
    0x801084D8. Screen flash: 2 POLY_F4 at 0x80181DF8, timer 0x80180A60. Car bodies: 0x801873D0 (matrix +4, position
    +24) (`interp.c:83-128`, `:491-494`).
- **Draw sequence per view:** ClearOTagR 0x80141938, viewProc, streaksDraw, fxSpritesDraw, debrisDraw 0x8014B484,
  renderScene. Present: DrawSync 0x801414CC, PutDrawEnv 0x80141AA4, PutDispEnv 0x80141BA0, DrawOTag 0x80141A30, then
  hudDrawSingleView 0x800F8370 (`interp.c:470-484`, `:651-660`).
- **Radar:** per-view records at 0x801837C8. Blips are 16-byte primitives at +0x30 + 16 x (buf + 2i); the count is at
  end-0x10 and the buffer index at end-4. Line blips (code 0x40) have two points; hills are squares. The centre is
  (43,41), or (44,43) in split mode 1; the visible box is 72x44. hudDisplayRadar 0x800FBE68, swap 0x800FBDFC
  (`interp.c:783-864`; `rebase_table.h:34`).
- **PS1 GPU:** the size limit (1023/511 per triangle); fill rectangles step x by 16 px; polygon bit 1 means
  semi-transparent (`gpu.c:67-84`, `:549-551`, `:324`). Quad corners are in Z order, so the perimeter is {0,1,3,2}
  (psyz-16:21-22).
- **PC files (outside the slice; check against the assets slice):**
  - PS1 arena packs are `TMS/*.TMS`; the PC's are `LEVELDB/*.TPC`. 108 PC textures are the PS1's at exactly 2x: BURB 1,
    DEN 3, DISH 1, FREEWAY 11, GLACIER 6, HKONG 39, ISLANDS 2, PARIS 31, ROOF 7, SWAMP 7. Most other arena textures are
    the same size, and no car texture is sharper (`docs/FIRST_RUN_SETUP.md:76-80`; `src/assets/hd_picks.h`).
  - TPC colours are 0RRRRRGGGGGBBBBB; PS1 TIM colours are SBBBBBGGGGGRRRRR. PC TIM flags often have bit 4 set
    (`uibuild.c:2032-2035`; `src/assets/tim.c:10-14`, `:81-92`).
  - GLACIER.DPC's internal pointers are PS1 addresses relative to 0x80019C40 (`uibuild.c:2010`, `:2064`).
- AI route nodes 0x801B1DE8 (24 bytes each, x y z s32 first) with the count at 0x80180AD8; worldGroundHeightAt is
  0x800EF340 (`fixes.c:1525-1545`, outside the slice).

## Quality, maturity and risks
- **Mature:** everything ships, on by default (`settings.c:68`). The A/B discipline is strong: "ps1" draws byte-identical
  frames (`RENDER_PLAN.md:282`); 60 fps and off give equal states (`:383-386`); visual randomness is separated (`:403-410`).
- **Docs lag the code:** RENDER_PLAN gives 8 MB / 20-byte shadow entries and a 59.94 Hz pace; the code has 16 MB,
  24 bytes and 59.83 Hz (`interp.c:77`). `settings.h:52` says far/farthest = 6000/8000, while the INI comment says
  16000/32000; both are true, for different builds (`fixes.c:1477-1488`).
- **Costs:** the 96 MiB shadow table; 32 MB of memcpy per kill-cam frame; a per-fragment HD loop; RGB24 readback each
  VBlank; bank growth stalls.
- **Thresholds tuned to playtest cases** (4 px acceptance, 96-unit sprite pull, 2-slot shadow pull, 1.6 range ratio,
  300/400/512 snaps) may need retuning for mods or new content.
- Many features depend on the decomp variant's symbols (`port_sym`) and silently do nothing in the recompile-only build.
- The GL backend only has stubs: Direct3D 12 or Vulkan is required.
- **Known gaps:** model nodes written directly (spinners, arms) and sprites that follow a car still move at 20 Hz; the
  HUD can run a step ahead (`RENDER_PLAN.md:424-426`).

## Relevance to the TM2 PC mod
- **D1 tunnel road seam:** *knowledge + technique-port.* At subpixel precision OpenTM2 met three seam causes; each is a
  cheap test on the PC build. (a) Texture bleed under filtering: OpenTM2 clamps texels to the polygon's own rectangle and
  insets HD cells by half a texel (psyz-12:3141-3156; psyz-10 atlas). (b) Hairline gaps between separate meshes: grow
  opaque polygons about 0.3 PS1 px along their edge normals, keeping the UVs (psyz-16:5-55; `RENDER_PLAN.md:284-287`).
  (c) T-junctions from near-polygon cutting: OpenTM2 sets the near threshold to 0 (`precise.c:75-79`).
- **D11 car flicker:** *knowledge + technique.* The PC build draws in painter's order, as the PS1 does. OpenTM2's
  diagnosis: car parts share OT slots. Its fixes: 4x finer slots for car meshes (`precise.c:66-74`) and a depth buffer.
- **Depth buffer** (on the PC mod's wish list; helps D11 and N6-N10): `gpu.c:322-394` is a complete bias recipe for this
  game. Sky slots go untested, semi-transparent polygons only test, the slot bias gives x 0.25 per slot, OT-bias
  push/pull, and shadows and decals get fixed pulls. Porting it needs a usable per-vertex depth in the PC exe's D3D
  vertices.
- **Frame-rate code (built), N12, F1:** *knowledge, high value.* Drawing a view consumes `rand()`
  (`interp.c:734-759`). If the PC exe's animators do the same and the 60/120/240 fps code draws extra views per step,
  machines can desync online. Fix pattern: swap in a visual seed around the animators.
- **F4 far camera freeze online:** looping OTs, damaged meshes and silent caps are OpenTM2's known freeze and hole
  sources (`gpu.c:726-740`; `precise.c:28-65`; `RENDER_PLAN.md:127-128`). Counting capacity per view
  (`render_stats.c`) is the diagnostic idea.
- **F3 / D3 fullscreen:** borderless is the default; one fullscreen kind to another goes through a window; frames keep
  being presented (psyz-11/14; `gpu_psyz.c:488-496`).
- **DESKTOP 16:9 mode (built), in-game widescreen:** Hor+ = X axis / k plus planes at atan(k tan a). If the PC exe kept
  the view-mode table, true Hor+ replaces stretching.
- **N5 radar colours:** the blip primitive layout (colour in bytes +4..+6, code at +7) gives a pattern to search for.
- **N14 bot:** car-record strides and offsets as search hints for the memory-reading harness.
- **N7-N10 fire:** the fxSprites record layout and drawer, to find the PC's smoke and fire records.
- **N17 / N18 levels:** the caps, the OT mapping, LOD/region opcodes held in the level data, the mesh header, route nodes,
  and DPC's 0x80019C40 base.
- **D9 / D10 / F9 imported cars:** TPC colour order; bleed colour into see-through texels before filtering
  (`uibuild.c:2280-2299`); texture banks as the model for extra car texture space.
- **HD texture loader (wish list):** CRC match at load, VRAM verification, colours-only replacement, and dropping a
  slot when it is written over (`hd_textures.c`).
- **N13:** nothing in this slice.

## Open questions
1. Does the PC exe keep the PS1 view-mode table (96-byte rows, 4096/3690/3690 at +0x28, H 228 at +0x08)?
2. Does the PC exe keep renderNearPolys-style cutting (otz < 70/20)? Is that the D1 source?
3. Does the PC renderer write a usable z/rhw per vertex (needed for any depth-buffer port)?
4. Do the PC exe's animators call the shared `rand()` per drawn view, and does the 60/120/240 fps code draw extra views
   per step?
5. Are the PC far value (4800), mirror far (500) and caps (280 meshes, packet buffer) the same as the PS1's?
6. Do the PC record layouts match (strides 0x814/0x854, 48-byte fx records)?
7. Which PC textures "changed effects and details" (excluded from the 108 picks)? Do they include fire or smoke?
8. Which semi-transparency mode does PS1 smoke use, and how does the PC version map it?

## Task checklist for a future session
- [ ] 1. Search the PC exe's data for the view-mode table: int16 4096 (or -4096), 3690, 3690 at row +0x28, H = 228 at
      +0x08, 96-byte stride. Record the hits in the Rosetta notes.
- [ ] 2. Search for 4800 (0x12C0) in the render setup and 500 in the mirror path; confirm with a scripted memory edit
      (pop-in distance moves).
- [ ] 3. D1, one-variable tests with screenshots at the tunnel mouths: (a) the wrapper's point versus bilinear filtering;
      (b) a magenta clear colour (does the line turn magenta?); (c) does the line change at the near-cutting distance?
- [ ] 4. Then prototype the matching fix: (a) half-texel UV inset or point filtering for road textures; (b) psyz-16's
      outline growth (about 0.6 px at 640x480) in the vertex-submit hook; (c) near threshold to 0, valid only if the PC
      rasteriser is perspective-correct.
- [ ] 5. D11: identify the PC bucket sort; test 4x finer buckets for car meshes on the car-select carousel and count
      flicker frames with the scripted kit.
- [ ] 6. N12 / F1: find the PC equivalents of 0x80151BC4/0x80151CB8/0x80151DF4. Count `rand()` calls per simulation
      step at 30 and at 240 fps; if they differ, add a visual seed swap (`interp.c:744-756`).
- [ ] 7. N14: probe the PS1 record offsets on the PC process and record the confirmed PC offsets.
- [ ] 8. N5: find the PC radar's blip records (16-byte lines, colour at +4..+6) and test recolouring them.
- [ ] 9. N7-N10: map fxSprites (150 x 48 bytes) to PC memory to find the smoke and fire type, size and blend fields.
- [ ] 10. D10 / F9: add the 4-pass colour bleed into see-through texels to the TPC export, and write colours as
      0RRRRRGGGGGBBBBB.
- [ ] 11. N18: use `src/assets/hd_picks.h` as the PS1 TMS to PC TPC index table for 10 arenas; extend it by content
      matching to the same-size textures.
- [ ] 12. Optional, with the owner's approval: run OpenTM2 on a separate PC with `TM2PC_RENDER_STATS=1` (F3) and
      `TM2PC_ARENA_EXTENT=all` per arena to collect caps and route points (N17/N18).
- [ ] 13. Read psyz-17..33 (another slice): 24 depth-behind-eye, 26 vertex-ring, 29 smooth-present-scale, 30 overlay-blend.
