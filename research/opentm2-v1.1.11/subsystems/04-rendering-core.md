# Rendering core: GPU/GTE path, render plan, render-quality features, PSY-Z patches 01-16 (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 turns the PS1 game's GTE math and GP0 ordering tables into PSY-Z/SDL3 GPU draws, and the
> render-quality features built on that path. Files: `src/runtime/gpu.c`, `gpu_backend.h`, `gpu_null.c`, `gpu_psyz.c`,
> `gte.c`; `docs/RENDER_PLAN.md`; `src/vplus/precise.c`, `interp.c`, `wide.c`, `hd_textures.c`, `render_stats.c`;
> `third_party/patches/psyz-01..16`.
> - Read in full, with these exceptions. In patches 10, 12, 15 and 16, the headers and logic hunks were read; the
>   embedded DXIL/MSL/SPIR-V byte arrays were skipped.
> - Patches 19, 20 and 29 were skimmed only for the APIs this slice calls; 17-33 belong to another slice.
> - Callers in `fixes.c`, `four.c`, `options.c` and `uibuild.c` were read only at the lines cited.
> - Patch line numbers below are lines within each `.patch` file.

## Summary

OpenTM2 keeps the PS1 renderer's logic and replaces only the "hardware". `gte.c` is a register-exact GTE. `gpu.c` is a
synchronous GP0/GP1/DMA front end. PSY-Z (SDL3 GPU, Direct3D 12 or Vulkan) rasterises into an upscaled VRAM.

The quality features ride on that path without touching game state:
- Subpixel, perspective-correct "no wobble" vertices. A PGXP-like float shadow of each GTE projection is matched to
  packet words by guest address.
- A depth buffer that replaces painter's order for 3D polygons. Its bias recipe is tuned to this game's ordering
  tables.
- Anamorphic Hor+ widescreen.
- 60 fps and uncapped in-between frames, drawn from blended poses while the 20 Hz simulation stays bit-identical.
- The PC version's 108 sharper arena textures.
- Capacity counters.

The work is mature and well instrumented: dozens of `TM2PC_*` traces, "ps1" modes that draw byte-identical frames, and
replay checks. Most fixes trace back to playtest reports.

None of the code drops into the TM2 PC mod, because OpenTM2 never touches the 1997 PC exe. It is still the best map we
have of this renderer: the OT slot mapping, the caps, the view-mode table, the effect-record layouts, why car parts
flicker and seams open, and how to add depth to painter's order. It also carries a warning for our frame-rate and online
work: **drawing a view consumes the game's shared `rand()`**.

## Files

| File | Lines | Role |
|---|---|---|
| `src/runtime/gpu.c` | 783 | GP0/GP1 front end, DMA OT walk, PS1 size limit, float lookup, depth and bias rules |
| `src/runtime/gpu_backend.h` | 45 | Backend interface: commands, VRAM transfers, float polygons, banks, depth |
| `src/runtime/gpu_null.c` | 46 | Headless backend: VRAM in RAM, draws counted |
| `src/runtime/gpu_psyz.c` | 557 | PSY-Z backend: queue, VRAM ops, 24-bit movies, resolution, vsync, window modes, capture, banks |
| `src/runtime/gte.c` | 800 | Register-exact GTE, float projection, TR fraction, car-select TR smoothing, NCLIP near fix |
| `docs/RENDER_PLAN.md` | 552 | Research and status: draw distance, Hor+, no wobble, depth, 60 fps, decomp requests R1-R3 |
| `src/vplus/precise.c` | 80 | Wrap of emitter 800CDC54: near threshold 0, finer sort, damaged-mesh guard |
| `src/vplus/interp.c` | 1155 | In-between frames, visual RNG stream, per-step HUD/radar, shell scenes |
| `src/vplus/wide.c` | 153 | Hor+: view-mode rows, cull planes, present aspect, widened captures |
| `src/vplus/hd_textures.c` | 207 | PC 2x arena textures matched by CRC, drawn colours-only |
| `src/vplus/render_stats.c` | 116 | Matrix-slot/mesh/packet counters and an F3 HUD line |
| `third_party/patches/psyz-01..16` | 14-7,759 each | PSY-Z fixes and features (table below) |

## How it works

### Frame path
1. Game code calls `gte_command`, `gte_read_*` and `gte_write_*` (`src/runtime/gte.c:190-366`, `:617-800`). Every
   `swc2` is emitted as `gte_store_data` (`tools/recomp/recompile.py:82`). That stores the word and records the float
   projection by guest address (`gte.c:483-495`).
2. `DrawOTag` reaches DMA channel 2. `gpu_dma_inner` walks the OT in guest RAM and passes along each word's address and
   OT slot (`src/runtime/gpu.c:706-775`, `:763-766`). `port_ot_is_world` decides 3D versus HUD
   (`src/vplus/port_config.c:197-202`; OT base at retail 0x801E5A8C, `:185`).
3. `gpu_write_gp0` frames the commands (`gpu.c:48-65`, `:578-658`). `polygon()` and `send_polygon()`
   (`gpu.c:254-521`) look up the floats, apply the size limit when needed, and call `backend->polygon` or
   `polygon_depth`.
4. `gpu_psyz.c` pushes the floats, then the words (`gpu_psyz.c:187-212`). PSY-Z takes one float entry per polygon, in
   GP0 order (patch 12), and presents the display area at VBlank (`gpu_psyz.c:474-500`).

Drawing is synchronous (`gpu.c:1-7`): the frame is finished when `DrawOTag` returns. That is what lets `interp.c`
redraw at will.

### GPU front end (`gpu.c`)
- **Size limit.** A triangle spanning more than 1023 px in x or 511 in y is dropped. A quad is two triangles, and a
  surviving half is re-emitted (`gpu.c:67-84`, `:495-520`). Retail relies on this to drop near ground and sky polygons.
  Depth-tested polygons skip the limit, because the graphics card clips them. Effect quads keep it, or a sprite at the
  eye covers the view (`gpu.c:294-308`, `:473-474`).
- **Effect quads** (sprites and beams built as centre +- size) take subpixel offsets from their midpoints' floats.
  Point sprites are depth-tested half their size nearer (at least 96 units for sprites of 24 px or less), so pickup
  names no longer flicker behind their models (`gpu.c:169-223`, `:201-213`).
- **Depth rules** (`gpu.c:322-394`). They apply only in a view's 3D OT, with wobble none, for slots below 4090
  (`gpu.c:323-324`):

```c
if (ok && depth_active() && gpu_ot_slot >= 0 && gpu_ot_slot < 4090) /* (4090..4095: the sky and backdrops, drawn first) */
    depth = (w[0] >> 24) & 2 ? 2 : 1; /* a see-through polygon is tested, not written */
```
  The bias is slot x 0.25 + push (`gpu.c:392`). The push rules:
  - A mesh scaled down by the decomp's GTE range pass is detected from its slot distance against its deepest corner
    (ratio of 1.6 or more) and rescaled x2/4/8 (`:340-342`).
  - A slot farther than the polygon (lava under a path) pushes opaque polygons farther, by up to 32 slot widths
    (`:349-352`).
  - A nearer slot (decals, shadows) pulls a polygon nearer, by up to 8 widths; shadows get a fixed `shadow_pull`
    (`:353-362`, `:113-122`).
  - The podium scene breaks ties inside a slot in favour of the later polygon (`:378-386`).
- **Slot to distance** (w is 8 depth units per world unit) (`gpu.c:336-337`):

```c
float zs = s < 1024 ? (float)s : s < 1792 ? (float)((s - 1024) * 4 + 1024) : s < 3328 ? (float)((s - 1792) * 8 + 4096)
                                                                                  : (float)((s - 3328) * 32 + 16384);
```
- **OT walk safety:** Brent cycle detection ends a looping list (`gpu.c:726-740`). Unknown opcodes 05-1E and E7-FF are
  reported (`:630-637`). The end marker is 0xFFFFFF (`:768`). A freeze watchdog reads `gpu_walking` (`:697`).
- **Banks:** CPU transfers go to the bank named in `portVramUploadBank` (`gpu.c:26-35`, `:536-541`, `:585-586`).
  `gpu_banks_clear` empties banks 1-31 at each match load, so every online machine starts with the same banks
  (`:123-159`). Every VRAM write notifies the HD-texture checker (`:554`, `:559`, `:595`).

### PSY-Z backend (`gpu_psyz.c`) and the null backend
- The GP0 queue is flushed at 0x3000 of PSY-Z's 0x4000 words, and before any VRAM operation (`gpu_psyz.c:187-194`,
  `:214-251`).
- **24-bit movies:** GP1 0x08 is tracked. In 24-bit mode the display area is read back each VBlank and shown through
  patch 02 (`:253-316`).
- **Resolution:** auto is the window height / 240; F9 cycles it. Dithering turns off when upscaled (`:320-333`,
  `:361-367`).
- **Vsync:** on for Uncapped, and on displays of 59 Hz or more, because the port paces at 59.83 Hz and tore against
  60 Hz (`:339-356`). Wobble and depth settings are latched between frames (`:368-372`).
- **Window:** `window = window|borderless|exclusive`, default borderless (`src/settings.c:68`, `:93-99`). F4's choice is
  saved (`:380-384`). Direct3D 12 or Vulkan is required; Vulkan can be selected (`:147-173`).
- **Uncapped guard:** with nothing presented for 33 ms, the frame is presented anyway. Without this, the command buffer
  grew until SDL's D3D12 backend ran out of memory (8 GB in 30 s, 4 players at Farthest) (`:488-496`).
- `gpu_null.c` keeps VRAM in RAM and counts draws, for tests.

### GTE and precise vertices (`gte.c`, `precise.c`)
- **Integer path:** psx-spx rules on a MAME-style structure, with the UNR Newton-Raphson divide, saturation and FLAG
  bits, checked against retail fixtures (`gte.c:1-12`, `:73-187`).
- **Float path** (`gte.c:562-605`): the products are recomputed in double, with the TR fraction; fx = OFX/65536 +
  px x H / z. A projection is accepted when sf is 12, it is not saturated (or wobble is none), and it lies within about
  4 px of the integer result. "None" also accepts corners near or behind the eye (the card clips at w = 0). Clamped
  words stay out of the by-value table (`:602`).
- **Lookup** (`gte.c:515-531`): by address first (same word, at most 10 VBlanks old). Otherwise by value, in a 2^18
  hash used only in 3D OTs, so HUD letters are not bent (`:449-469`, `:506-514`). The shadow table holds one 24-byte
  entry per word of the 16 MB guest RAM (`src/runtime/psx_cpu.h:66`), about 96 MiB, allocated on first use
  (`gte.c:421-422`, `:492`).
- **NCLIP fix:** when a corner is near or behind the eye, the facing comes from the homogeneous determinant of the float
  corners. This brought back New York's roof tiles (`gte.c:638-658`).
- **TR fraction:** the 12 bits an MVMVA drops are kept for a TR written next (`gte.c:345`, `:713-717`). Car-select and
  podium cars get per-node quadratic least-squares TR smoothing over 12 frames (`:260-341`).
- **Emitter wrap** (`precise.c`):
  - In "none", the near threshold at scratchpad 0x1F800040 (70; 20 in split screen) is set to 0, so renderNearPolys
    never cuts polygons into integer pieces (`precise.c:1-14`, `:75-79`).
  - Draw entries whose meshes lie outside memory, or whose primitives are not at +0x2C/+0x58, are dropped and logged.
    Such meshes froze machines and took down a graphics driver (`:28-65`).
  - `vp_emit_fine` lowers each entry's shift by 2 for car-select cars, so slots are 4x finer (`:17-22`, `:66-74`).

### In-between frames (`interp.c`)
- The simulation is untouched. `hle_VSync(0)` calls `interp_vsync` (`src/runtime/hle.c:255-256`). In VBlanks 1 and 2 of
  a step's wait, the host redraws at t = 1/3 and 2/3 between steps j-2 and j-1, because the game shows each step one
  step late (`interp.c:1-29`, `:1066-1087`).
- **Capture** at view 1's renderScene (`src/vplus/four.c:501`): pool objects (+0x80 matrix, +0xA0 angles, +0xA8
  position, +0x08 drawn) and the cameras with their parents go into a 4-step ring (`interp.c:176-201`).
- **Blend:** positions are lerped, angles take the shortest arc (4096 per turn), and matrices are lerped then made
  orthonormal (Gram-Schmidt). Anything not drawn in both steps, or moved more than 400 (cameras 512), snaps
  (`:290-328`). Effects are blended too, and followers are re-pointed at their blended car (`:343-448`).
- **Redraw** (`:451-681`):
  - Save the pool, cameras, eyes, matrices, scratchpad, effect regions (including the BIOS rand seed 0x80009010,
    `:491-494`) and the GTE.
  - Give each frame record a private OT at 0x80C00000 and its twin record's packet buffer (`:454-469`).
  - Run ClearOTagR, viewProc, streaksDraw (drawing only), fxSpritesDraw, debrisDraw and renderScene (`:470-484`).
  - Present through DrawSync, PutDrawEnv, PutDispEnv and DrawOTag, plus the HUD (`:651-665`), then restore everything.
- **Once per step:** animation updates are skipped in redraws, and the model animators' `rand()` moves to a private
  seed (`:733-759`). HUD timers, marker blink, radar, taser and lightning arcs, and the target car are also handled
  (`:783-926`).
- **Uncapped:** frames are drawn from the pacing wait on the display's clock (`:1054-1155`; `src/main.c:445-447`).
  Shell scenes are redrawn through a `screenCarEnding` wrap (`:928-1052`). Kill-cam frames copy the 16 MB RAM in and
  out (`:688-723`).

### Hor+ widescreen (`wide.c`)
- k = the window's aspect / (4/3); it is used above 1.01 and capped at 3 (`wide.c:30-38`).
- Before a level's views are made (`four.c:448-451`), every view-mode row except 7 (shell scenes), 8 and 13 (the split
  mirror) is patched. The X axis at +0x28 becomes X/k, and the side planes open to atan(k x tan a) (`wide.c:1-12`,
  `:28`, `:52-79`).
- `Psyz_VideoSetGameAspect(4/3 x k)` stretches the present (`:84-89`).
- A resize re-patches the live cameras' plane copies at +0x40..+0x48 (`:94-111`). Captures are widened for the menus and
  photo mode (`:120-153`).

### Sharper textures (`hd_textures.c`)
- **Setup** writes `ui/hd_arena.bin` (`src/assets/uibuild.c:2257-2300`): "TM2H", version 1, a count, then per entry the
  PS1 TIM's CRC-32 and the PC picture's size and RGBA. See-through pixels take their neighbours' colour over 4 passes.
- **Matching:** when the arena pack is parsed (`bitmapParseContainer(0x80019C40, 0)`, `src/vplus/fixes.c:7347-7348`),
  each TIM is CRC'd. A match must be 4- or 8-bit, exactly 2x its size, with VRAM's pixel and CLUT CRCs agreeing. It is
  then registered colours-only (`Psyz_VideoSetTextureColorsHD`, slots 16-207) (`hd_textures.c:122-173`). The PS1 texel
  keeps see-through, semi-transparency and edges (`:1-14`).
- **Invalidation:** any later overlapping VRAM write re-checks the CRCs and drops the slot if they changed (`:181-194`).
- An optional heart pickup picture is matched by pixel CRC 0x1BCE21ED (`:46`, `:151-152`).

### Capacity counters (`render_stats.c`)
- The hybrid build's `portRenderStats` has 5 rows of 0x40 bytes (views 1-4 and the mirror). Each row holds matrix
  slots, meshes and packet bytes against their caps, with maxima (`render_stats.c:1-27`).
- A summary prints each round (also every 10 s with `TM2PC_RENDER_STATS=1`), and F3 shows a HUD line (`:47-82`).
- The node limit is 398, against retail's 198 (`:14-16`). Without the hybrid build's symbols it does nothing.

### PSY-Z patches 01-16
Applied in name order to a freshly reset submodule at every CMake configure. PSY-Z's core is MPL-2.0
(`CMakeLists.txt:20-45`).

| # | Purpose | Mechanism | Risks / notes |
|---|---|---|---|
| 01 spu-voice-end | Free voices at sample end | Key-on clears ENDX; an "end+mute" block sets ENDX and zeroes the envelope (`psyz_spu.c`; :5-31) | Audio only |
| 02 display-rgb24 | Show the 24-bit (MDEC) display | `Psyz_VideoSetDisplayRGB24`: a texture blitted instead of the display area; captures return it (:44-189) | Readback each VBlank; GL stub |
| 03 capture-scaled | Screenshots at internal resolution | Download from `scaled_vram_render` (:4-57) | Submit-and-wait stall |
| 04 video-filter | Smooth movies, sharp VRAM | LINEAR for the 24-bit blit, NEAREST otherwise (:4-14) | None |
| 05 display-fill | Port pictures at their own aspect | `Psyz_VideoSetDisplayRGB24Fill` (:4-59) | None |
| 06 host-audio | Volume and seek | `Psyz_SpuSetVoiceGain`, `Psyz_SpuCdFlush` (:4-71) | None |
| 07 overlay | Port HUD/menus at window resolution | Up to 64 opaque RGB rectangles blitted over each present and into captures (:49-237) | Opaque only (patch 30 adds blending) |
| 08 load-image-hd | Sharper picture over a VRAM rectangle | Blit into the upscaled VRAM after LoadImage; native VRAM keeps the game's image; no-op at 1x (:9-21, :54-139) | Inferred: a later native-to-scaled sync of that rectangle would undo it |
| 09 game-aspect | Present side of anamorphic wide | `Psyz_VideoSetGameAspect` (:38-56) | None |
| 10 texture-hd | HD texture replacement | 16 slots of 512 px in a 2048 px atlas, cells inset half a texel (:208-210). A UBO keyed by page, CLUT or 16-bit, and texel rectangle; a shader loop; alpha < 0.02 is see-through; premultiplied; vertex colour modulates (:5-296) | Per-fragment loop; about 3.5k lines of shader blobs |
| 11 window-mode | Window / borderless / exclusive | `Psyz_VideoSetWindowMode`. F4 toggles the window and the last fullscreen kind; one fullscreen kind to another goes through a window (:20-145) | None |
| 12 precise-vertices | Subpixel, perspective-correct polygons | A 16,384-entry FIFO (`Psyz_GpuPushPrecise`) taken in GP0 order. Float `Vertex` plus `w`; the vertex shader outputs `(x*w, -y*w, 0, w)`; the fragment shader clamps texels to the polygon's UV rectangle (:4-247, :3138-3160) | Order must match exactly; GL only changes the attribute type |
| 13 precise-seams | Close hairline gaps | Opaque precise polygons pushed 0.3 px from the centroid (:14-39) | Left thin polygons open; replaced by 16 (`RENDER_PLAN.md:284-287`) |
| 14 fullscreen-mode | Exclusive mode's resolution | `Psyz_VideoSetFullscreenMode(w,h,hz)`: closest mode, 0 = desktop (:4-83) | None |
| 15 texture-banks | More texture VRAM | Banks 1-31 are layers of a 1024x512 RGBA array (grown 8 at a time, at most 32), with CPU copies. Tpage bits 9-13 select the bank; HD applies to bank 0 only (:1-343) | Repurposes tpage bits; 2 MiB a layer; growing stalls |
| 16 seam-edges-cutouts | Seams and smooth cut-outs | (a) Every edge 0.3 px out along its normal, mitre capped at 2x, quad ring {0,1,3,2} (:5-56). (b) Magnified precise polygons: see-through from the coverage of 4 texels (0.5 or more kept), colour of the nearest kept texel (:57-133) | Opaque only; with depth, 1/w re-derived from the polygon's plane (`RENDER_PLAN.md:310-311`) |

This slice also calls two later patches:
- 19: `Psyz_VideoSetTextureColorsHD`, 208 slots.
- 20: `Psyz_GpuPushPreciseDepth` / `Psyz_GpuClearDepth`, a D32 buffer of 1/w where nearer is greater
  (`RENDER_PLAN.md:298-312`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| `wobble = ps1 / smooth / none` (default none) | Subpixel vertices; "none" adds perspective-correct UV/colour and no near cutting | `gte.c:412-607`, `gpu.c:254-431`, `precise.c:75-79`, psyz-12 | shipped |
| `hidden_surfaces = depth / ps1` (default depth) | Depth buffer for 3D polygons, with the bias rules | `gpu.c:97-109`, `:322-394`, psyz-20 | shipped |
| Seam closing | Opaque precise polygons grown 0.3 PS1 px | psyz-16:5-56 | shipped |
| Smooth cut-outs | Alpha from 4-texel coverage when magnified | psyz-16:57-133 | shipped |
| `frame_rate = original / 60 / uncapped` (default 60) | In-between frames from blended poses | `interp.c` | shipped (gaps: `RENDER_PLAN.md:424-426`) |
| `widescreen` (default on) | Anamorphic Hor+, k up to 3 | `wide.c`, psyz-09 | shipped |
| `draw_distance` (default farthest) | Far 4800/6000/8000, or 16000/32000 with the decomp's far distance; online always farthest | `fixes.c:1453-1489` (outside slice) | shipped |
| `resolution` (F9), `dithering` | Internal scale; dithering off when upscaled | `gpu_psyz.c:320-367` | shipped |
| `textures = sharpest / playstation` | PC 2x arena textures, colours only | `hd_textures.c`, psyz-10/19 | shipped |
| Texture banks | Extra texture VRAM for car textures | psyz-15, `gpu.c:26-35`, `:123-159` | shipped (hybrid build) |
| `window`, `display_mode`, F4 | Window / borderless / exclusive | psyz-11/14, `gpu_psyz.c:41-80` | shipped |
| 24-bit movies | MDEC frames shown from readback | `gpu_psyz.c:253-316`, psyz-02/04/05 | shipped |
| Render stats (F3) | Capacity readout | `render_stats.c` | shipped (hybrid only) |
| Debug traces | `TM2PC_PRECISE_TRACE`, `_SHOW`, `POLY_TRACE`, `DEPTH_LOG`, `DROP_LOG`, `OT_LOG`, `HIDE_SLOT`, `TEST_FLIP_CULL` | `gpu.c`, `gte.c` | dev tooling |

## Game knowledge harvested

PS1 retail addresses unless noted. Whether the PC exe matches any of them is unverified.

**Views and projection**
- **View-mode table** 0x8017EC44: 9 rows of 96 bytes (`RENDER_PLAN.md:27-31`; `rebase_table.h:36`).
  - Layout: H at +0x08; w/h at +0x18/+0x1C; axis {+-4096, 3690, 3690} at +0x28; planes at +0x30 (right, left, near)
    and +0x48 (top, bottom, far).
  - Modes: 1 = one player (H 228, +-35 degrees); 2/3 = horizontal split; 4 = rear mirror (101x30 at 211,20; X -4096);
    5/6 = vertical split; 7 = shell scenes (`RENDER_PLAN.md:92-93`).
  - Hor+ planes for 16:9: mode 1 (-+2991, 2799), modes 5/6 (-+3241, 2505). For 21:9, mode 1: (-+2586, 3176)
    (`RENDER_PLAN.md:179-181`).
- viewProc 0x80155E80 sets H and OFX/OFY every frame. viewLoadMode 0x80155B30 copies the planes at view creation.
  viewCreate 0x80155888 places the buffers at x = 0 and x = 320 (`RENDER_PLAN.md:25-34`).
- Views: camera objects 0x80181110, modes 0x80181120, eyes 0x801A51A8, matrices 0x801A51C0 (`rebase_table.h:25-29`).
  - View 1's frame records are at 0x8018118C: pairs of 0x80-byte records (+0 OT, +4 packet start, +8 cursor, +0xC end,
    +0x10 DRAWENV, +0x6C DISPENV) (`interp.c:66`, `:454-466`, `:651-655`).
  - Split flag 0x801809E4; rear-view flag 0x801809DC; human count 0x80181014 (`interp.c:70-71`, `:602`).

**Culling and capacity**
- **Far clip:** `D_80180DAC` = 4800, copied to `D_80180DA8` each pass by renderScene 0x80152284. The mirror uses an
  immediate 500 (0x801522CC). Objects (csSphereVisible 0x80149344) have no far test. Their side/top/bottom test sets
  the visible flag +292, which only renderScene reads in decomp C (`RENDER_PLAN.md:42-46`, `:123-124`, `:225`).
- **Caps:** 280 mesh entries per view (`slti` 0x801528EC, array 0x801AC810); 198/200 matrix slots; 0x17CF0-byte packet
  buffers at 0x801B600C/0x801CDD4C. Excess meshes are dropped silently, which shows as holes (`RENDER_PLAN.md:49-51`,
  `:127-133`).
- **GTE limits:** SZ saturates at 65535, which is 8191 world units at shift 3. **No fog:** DQA/DQB are set only by
  InitGeom, and DPCS is never used (`RENDER_PLAN.md:52-54`).

**Model emission and the ordering table**
- **Emitter** 0x800CDC54: RTPT/RTPS + NCLIP, with SXY written by `swc2`. The slot is the deepest SZ >> the entry's shift
  (+0x10 of each 32-byte entry; shift 3 gives 8 depth units per slot). A car spans about 25 slots
  (`precise.c:17-21`; `RENDER_PLAN.md:57-59`). A mesh has +4 vertex pointer and +0xC primitive pointer; its primitives
  sit at +0x2C or +0x58 (`precise.c:38-45`).
- **Near polygons:** otz < 70 (20 in split screen) go to renderNearPolys 0x80154690, which cuts them at screen
  midpoints. The threshold is at 0x1F800040 (`precise.c:1-14`; `RENDER_PLAN.md:61-63`).
- **OT:** 4096 entries, cleared with ClearOTagR and drawn from entry 4095 down. Slots 4090-4095 are the sky and
  backdrops (`interp.c:473`, `:655`; `gpu.c:323`).

**Timing and randomness**
- **Timing:** rtMainLoop spans 0x800D1318-0x800D1A08 (`four.c:501`). rtFrameTime `D_801809E8` is 20 tics (15 in mode
  2). timerGetFrameTicks 0x8015531C returns 3, so the simulation runs at **20 Hz**. About 34 source files scale by it
  (`RENDER_PLAN.md:70-79`).
- **Rendering consumes `rand()`:** animStepRandom 0x80151BC4, animStepWeightedRandom 0x80151CB8 and animPickPeriod
  0x80151DF4 call `rand()` once per drawn view. The BIOS seed is at 0x80009010 (`interp.c:734-759`;
  `RENDER_PLAN.md:403-410`).

**Objects, cars and effects**
- **Object pool** 0x8019A950: retail 128 objects of 0x128 bytes (+0x08 drawn, +0x10 camera parent, +0x80 3x3 s16
  matrix, +0xA0 s16 angles, +0xA8 s32 position). The count is at 0x801810DC (`interp.c:19`, `:55-57`, `:176-190`).
- **Car records** (`cars.h:23-38`; `interp.c:130`, `:329-340`, `:869-884`):
  - Humans at 0x80187B10, stride 0x814; computer cars at 0x80188B5C, stride 0x854.
  - Human motion block +0x6DC: position +0x20, yaw +0x34, rotation +0x50. A computer car's motion position is at
    +0x73C.
  - Slot: human +0x04, computer +0x06. Type: human +0x90, computer +0x30.
  - Stats block: human +0x14C, computer +0x4FC; max HP at block +0x3A, HP at block +0xA4.
  - Camera bytes kept out of the state hashes: +0x006-0x007, +0x00C-0x08F, +0x10C-0x113 (`cars.h:28-35`).
- **Effect pools** (`interp.c:81-128`):
  - fxSprites 0x80185144: 150 records of 48 bytes (frame +10, negative = free; position +20; follow +1). They hold
    explosions, smoke, sparks and flames, drawn by fxSpritesDraw 0x80110BE4.
  - Impacts 0x80184E74: 20 x 36. Bullets 0x80181498: 40 x 60, drawn by streaksDraw 0x800D8230. Bursts 0x801A3E70:
    4 x 0x228.
  - Taser and lightning arcs 0x801847B4: 5 x 20, drawn by weaponArcsDraw 0x801084D8.
  - Screen flash 0x80181DF8, timer 0x80180A60. Car bodies 0x801873D0.
- **Radar:** records at 0x801837C8 (`rebase_table.h:33`). Blips are 16-byte primitives at +0x30 + 16 x (buf + 2i). The
  count is at end-0x10 and the buffer index at end-4. Code byte +7 (0x40 = a two-point line, otherwise a square);
  points at +8/+10. The box is 72x44; the centre is (43,41), or (44,43) in split mode 1. hudDisplayRadar is 0x800FBE68
  (`interp.c:780-846`).
- **PS1 GPU:** the 1023/511 size limit; fill rectangles step x by 16; GP0 bit 1 = semi-transparent; quad corners in Z
  order, so the ring is {0,1,3,2} (`gpu.c:67-84`, `:549-551`; psyz-16:29).

**PC files and level data**
- PS1 `TMS/*.TMS` packs pair with the PC's `LEVELDB/*.TPC` (`src/assets/hd_picks.h`, 108 entries;
  `FIRST_RUN_SETUP.md:76-84`):
  - 108 PC textures are exactly 2x the PS1's: BURB 1, DEN 3, DISH 1, FREEWAY 11, GLACIER 6, HKONG 39, ISLANDS 2,
    PARIS 31, ROOF 7, SWAMP 7.
  - No car texture is sharper.
  - TPC colours are 0RRRRRGGGGGBBBBB, against the PS1's SBBBBBGGGGGRRRRR (`uibuild.c:2036`).
  - PC TIM flags often have bit 4 set (`tim.c:10-14`).
  - GLACIER.DPC's pointers are built for 0x80019C40 (`uibuild.c:2010`).
- AI route nodes 0x801B1DE8 (24 bytes, x y z s32), count at 0x80180AD8 (`fixes.c:1525-1537`).

## Quality, maturity and risks
- **Mature:** everything ships and is on by default (`settings.c:68`). The A/B checks are strong: "ps1" draws
  byte-identical frames (`RENDER_PLAN.md:282-283`); 60 fps keeps states equal (`:383-386`); visual randomness is
  separated (`:403-410`).
- **Docs lag the code:**
  - RENDER_PLAN gives the shadow table as 8 MB of 20-byte entries; the code uses 24 bytes per word over 16 MB.
  - RENDER_PLAN gives 59.94 Hz with vsync off for Original/60 (`:76`, `:418`); the code paces at 59.83 Hz with vsync on
    at 59 Hz or more (`interp.c:77`; `gpu_psyz.c:339-352`).
  - `settings.h:52` says 6000/8000 and the INI says 16000/32000. Both are right, for different builds
    (`fixes.c:1478-1489`).
- **Costs:** the 96 MiB shadow table; 32 MB of copying per kill-cam frame; a per-fragment HD loop; RGB24 readback;
  stalls when banks grow.
- **Tuned thresholds** (4 px acceptance, 96-unit sprite pull, shadow pull, 1.6 range ratio, 400/512 snaps) came from
  playtest cases and may need retuning for new content.
- Many features rely on the decomp variant's symbols (`port_sym`) and silently do nothing in the recompile-only build.
  The GL backend only has stubs.
- **Not yet interpolated:** model nodes written directly (spinners, Mr. Slam's arm) and car-following sprites still move
  at 20 Hz (`RENDER_PLAN.md:424-426`).
- **Licensing:** PSY-Z changes are MPL-2.0 modifications (`CMakeLists.txt:20`). Ports should be technique
  reimplementations; see the licensing slice for OpenTM2's own code.

## Relevance to the TM2 PC mod
- **D1, tunnel road seam:** *knowledge + technique-port.* At subpixel precision OpenTM2 met three seam causes, each a
  cheap test on the PC build:
  - Texture bleed under filtering: clamp to the polygon's own texels and inset cells half a texel (psyz-12:3138-3160;
    psyz-10:208-210).
  - Hairline gaps between meshes: grow opaque polygons about 0.3 PS1 px along their edge normals, keeping the UVs
    (psyz-16:5-56).
  - T-junctions from near-polygon cutting: OpenTM2 sets the near threshold to 0 (`precise.c:75-79`).
- **D11, car flicker:** *knowledge + technique.* Car parts share OT slots (about 25 per car). The fixes were 4x finer
  slots for car meshes (`precise.c:66-74`), then the depth buffer.
- **Depth buffer** (on the PC mod's wish list; helps D11 and N6-N10): `gpu.c:322-394` is a complete bias recipe for this
  game. The sky goes untested, see-through polygons only test, each slot adds a quarter unit, OT-bias slots push or
  pull, and shadows and decals get fixed pulls. It needs a usable per-vertex depth in the PC exe's D3D vertices.
- **Frame-rate code (built), N12, F1:** *knowledge, high value.* Drawing a view consumes `rand()`
  (`interp.c:734-759`). If the PC exe's animators do the same, and the 60/120/240 fps code draws extra views per step,
  online machines can desync. Fix pattern: swap in a visual seed around the animators.
- **F4, far camera freeze online:** looping OTs, damaged meshes and silent caps are OpenTM2's known freeze and hole
  sources (`gpu.c:726-740`; `precise.c:28-65`; `RENDER_PLAN.md:127-128`). Counting capacity per view
  (`render_stats.c`) is the diagnostic idea.
- **F3 / D3, fullscreen:** borderless is the default; one fullscreen kind to another goes through a window; frames keep
  being presented (psyz-11/14; `gpu_psyz.c:488-496`).
- **DESKTOP widescreen modes (built):** Hor+ = X axis / k plus planes at atan(k tan a). If the PC exe kept the
  view-mode table, true Hor+ could replace stretching.
- **N5 radar colours:** the blip layout (16-byte primitives, code at +7, and by standard PS1 layout colour at +4..+6) is
  a pattern to search for.
- **N14 bot:** car-record strides and offsets as search hints for the memory reader.
- **N7-N10 fire and smoke:** the fxSprites layout and its drawer, to find the PC's smoke and fire records. Depth rule:
  see-through polygons test only.
- **N17 / N18 levels:** the caps, the OT mapping, LOD/region opcodes held in the level data, the mesh header, route nodes
  and the DPC base.
- **D9 / D10 / F9 imported cars:** the TPC colour order; bleed colour into see-through texels before filtering
  (`uibuild.c:2280-2299`); texture banks as the model for extra car texture space; smooth cut-outs for rotor and fin
  cards (psyz-16).
- **HD textures (wish list):** CRC match at load, VRAM verification, colours-only replacement, dropping a slot when it
  is written over.
- **N1, N13, D2, D5, D6:** nothing in this slice.

## Open questions
1. Does the PC exe keep the PS1 view-mode table (96-byte rows, 4096/3690/3690 at +0x28, H 228 at +0x08)?
2. Does the PC exe keep renderNearPolys-style cutting (otz < 70/20)? Is it a source of D1?
3. Does the PC renderer write a usable z/rhw per vertex, as any depth-buffer port needs?
4. Do the PC exe's animators call the shared `rand()` per drawn view, and does the 60/120/240 fps code draw extra views
   per step?
5. Are the PC far value (4800), mirror far (500) and caps (280 meshes, packet buffer) the same as the PS1's?
6. Do the PC record layouts match (strides 0x814/0x854, 48-byte fx records)?
7. Which "changed effects and details" PC textures were left out of the 108 picks? Do they include fire or smoke?
8. Which semi-transparency mode does PS1 smoke use, and how does the PC version map it?

## Task checklist for a future session
- [ ] 1. Search the PC exe's data for the view-mode table: int16 4096 (or -4096), 3690, 3690 at +0x28, H = 228 at
      +0x08, 96-byte stride. Record the hits in the Rosetta notes.
- [ ] 2. Search for 4800 (0x12C0) in the render setup and 500 in the mirror path. Confirm with a scripted memory edit:
      the pop-in distance should move.
- [ ] 3. D1: run one-variable tests with screenshots at the tunnel mouths:
      (a) the wrapper's point filtering against bilinear;
      (b) a magenta clear colour: does the line turn magenta?
      (c) does the line change at the near-cutting distance?
- [ ] 4. Prototype the matching fix: a half-texel UV inset or point filtering for road textures; psyz-16-style outline
      growth (about 0.6 px at 640x480) in the vertex-submit hook; or a near threshold of 0, valid only if the PC
      rasteriser is perspective-correct.
- [ ] 5. D11: identify the PC bucket sort. Test 4x finer buckets for car meshes on the car-select carousel, and count
      flicker frames with the scripted kit.
- [ ] 6. N12 / F1: find the PC equivalents of 0x80151BC4, 0x80151CB8 and 0x80151DF4. Count `rand()` calls per step at
      30 and 240 fps; if they differ, add a visual seed swap (`interp.c:744-756`).
- [ ] 7. N14: probe the PS1 record offsets in the PC process and record the confirmed PC offsets.
- [ ] 8. N5: find the PC radar's blip primitives (16 bytes, code at +7) and test recolouring them.
- [ ] 9. N7-N10: map fxSprites (150 x 48 bytes) to PC memory to find the smoke and fire type, size and blend fields.
- [ ] 10. D10 / F9: add the 4-pass colour bleed into see-through texels to the TPC export, and write colours as
      0RRRRRGGGGGBBBBB.
- [ ] 11. N18: use `src/assets/hd_picks.h` as a PS1 TMS to PC TPC index for 10 arenas, then extend it to the same-size
      textures by content matching.
- [ ] 12. Optional, with the owner's approval, on a separate PC: run OpenTM2 with `TM2PC_RENDER_STATS=1` (and F3) and
      `TM2PC_ARENA_EXTENT=all` per arena, to collect caps and route points (N17/N18).
- [ ] 13. Read psyz-17..33 (another slice): especially 24 depth-behind-eye, 26 vertex-ring, 29 smooth-present-scale and
      30 overlay-blend.
