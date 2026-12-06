# Rendering core: GPU/GTE path, render plan, render-quality features, PSY-Z patches 01-16 (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 turns the PS1 game's GTE math and GP0 ordering tables into PSY-Z/SDL3 GPU draws, and the
> render-quality features built on that path. Files: `src/runtime/gpu.c`, `gpu_backend.h`, `gpu_null.c`, `gpu_psyz.c`,
> `gte.c`; `docs/RENDER_PLAN.md`; `src/vplus/precise.c`, `interp.c`, `wide.c`, `hd_textures.c`, `render_stats.c`;
> `third_party/patches/psyz-01..16`.
> - Read in full, with these exceptions. Patches 10, 12, 15 and 16: headers and logic hunks read, embedded
>   DXIL/MSL/SPIR-V byte arrays skipped.
> - Patches 19, 20, 28 and 29 were skimmed only for the APIs this slice calls; 17-33 belong to another slice.
> - Callers in `fixes.c`, `four.c`, `options.c` and `uibuild.c` were read only at the lines cited.
> - "psyz-NN:L" means line L of that `.patch` file.

## Summary

OpenTM2 keeps the PS1 renderer's logic and replaces only the "hardware": `gte.c` is a register-exact GTE, `gpu.c` a
synchronous GP0/GP1/DMA front end, and PSY-Z (SDL3 GPU, Direct3D 12 or Vulkan) rasterises into an upscaled VRAM.

On that path it adds the following, without touching game state:
- subpixel, perspective-correct "no wobble" vertices: a PGXP-like float shadow of each GTE projection, matched to packet
  words by guest address;
- a depth buffer, with a bias recipe tuned to this game's ordering tables;
- anamorphic Hor+ widescreen;
- 60 fps and uncapped in-between frames, over a bit-identical 20 Hz simulation;
- the PC version's 108 sharper arena textures;
- capacity counters.

The work is mature and instrumented: "ps1" modes draw byte-identical frames, replays are checked, and most fixes trace
back to playtest reports.

None of it drops into the TM2 PC mod, which patches the 1997 PC exe. It is still the best map of this renderer: the OT
slot mapping, the caps, the view-mode table, the effect records, why car parts flicker and seams open, and how to add
depth to painter's order. It also warns that **drawing a view consumes the game's shared `rand()`**.

## Files

| File | Lines | Role |
|---|---|---|
| `src/runtime/gpu.c` | 783 | GP0/GP1 front end, OT walk, size limit, float lookup, depth bias |
| `src/runtime/gpu_backend.h` | 45 | Backend interface (VRAM, float polygons, banks, depth) |
| `src/runtime/gpu_null.c` | 46 | Headless backend for tests |
| `src/runtime/gpu_psyz.c` | 557 | PSY-Z backend: queue, VRAM, movies, resolution, vsync, windows, banks |
| `src/runtime/gte.c` | 800 | GTE, float projection, TR fraction and smoothing, NCLIP fix |
| `docs/RENDER_PLAN.md` | 552 | Research, decisions and status of the render features |
| `src/vplus/precise.c` | 80 | Emitter wrap: near threshold, finer sort, damaged-mesh guard |
| `src/vplus/interp.c` | 1155 | In-between frames, visual RNG stream, per-step HUD and radar |
| `src/vplus/wide.c` | 153 | Hor+ rows, planes, present aspect |
| `src/vplus/hd_textures.c` | 207 | PC 2x textures matched by CRC, colours only |
| `src/vplus/render_stats.c` | 116 | Capacity counters, F3 line |
| `third_party/patches/psyz-01..16` | 14-7,759 | PSY-Z fixes and features |

## How it works

### Frame path
1. **GTE.** GTE ops run through `gte_command`, `gte_read_*` and `gte_write_*` (`src/runtime/gte.c:190-366`,
   `:617-800`). Every `swc2` becomes `gte_store_data` (`tools/recomp/recompile.py:82`), which also records the float
   projection by guest address (`gte.c:483-495`).
2. **OT walk.** `DrawOTag` reaches DMA channel 2. `gpu_dma_inner` walks the OT and passes on each word's address and slot
   (`src/runtime/gpu.c:706-775`). `port_ot_is_world` marks 3D versus HUD (`src/vplus/port_config.c:197-202`; the OT
   base is retail 0x801E5A8C, `:185`).
3. **Polygons.** `send_polygon()` looks up the floats, applies the size limit when needed, and calls `backend->polygon`
   or `polygon_depth` (`gpu.c:254-521`).
4. **Submission.** `gpu_psyz.c` pushes the floats, then the words (`gpu_psyz.c:187-212`). PSY-Z takes one float entry
   per polygon, in GP0 order (patch 12).

Drawing is synchronous (`gpu.c:1-7`), which is what lets `interp.c` redraw at will.

### GPU front end (`gpu.c`)
- **Size limit:** a triangle wider than 1023 px or taller than 511 px is dropped; a quad's surviving half is re-emitted
  (`gpu.c:67-84`, `:495-520`). Retail relies on this to drop near ground and sky polygons. Depth-tested polygons skip
  the limit (the card clips them). Effect quads keep it, or a sprite at the eye covers the view (`:294-308`,
  `:473-474`).
- **Effect quads** take subpixel offsets from their midpoints. Point sprites are depth-tested half their size nearer
  (at least 96 units when 24 px or less), so pickup names stop flickering behind their models (`:169-223`, `:201-213`).
- **Depth rules** (`:322-394`) apply only in a view's 3D OT, with wobble none, below slot 4090; the sky and backdrops
  stay in order. Opaque polygons test and write; see-through ones (GP0 bit 1) only test (`:323-324`). The bias is
  slot x 0.25 + push (`:392`), where push covers:
  - Meshes that the decomp's GTE range pass scaled down: detected when the slot distance is at least 1.6x the deepest
    corner, and rescaled x2/4/8 (`:340-342`).
  - A farther slot (lava under a path): opaque polygons pushed up to 32 slot widths farther (`:349-352`).
  - A nearer slot (decals, shadows): pulled up to 8 widths nearer; shadows use a fixed `shadow_pull` (`:353-362`,
    `:113-122`).
  - The podium: ties inside a slot go to the later polygon (`:378-386`).
- **Slot to distance** (w = 8 depth units per world unit; `gpu.c:336-337`):

```c
float zs = s < 1024 ? (float)s : s < 1792 ? (float)((s - 1024) * 4 + 1024) : s < 3328 ? (float)((s - 1792) * 8 + 4096)
                                                                                  : (float)((s - 3328) * 32 + 16384);
```
- **OT walk safety:** Brent cycle detection (`:726-740`); unknown opcodes 05-1E and E7-FF are reported (`:630-637`);
  the end marker is 0xFFFFFF (`:768`); a freeze watchdog reads `gpu_walking` (`:697`).
- **Banks:** transfers follow `portVramUploadBank` (`:26-35`, `:536-541`, `:585-586`). Banks 1-31 are emptied at each
  match load so online machines agree (`:123-159`). VRAM writes notify the HD-texture checker (`:554`, `:559`,
  `:595`).

### PSY-Z backend (`gpu_psyz.c`)
- **Queue:** the GP0 queue is flushed at 0x3000 of 0x4000 words, and before VRAM operations (`gpu_psyz.c:187-194`,
  `:214-251`).
- **24-bit movies:** the display area is read back each VBlank and shown through patch 02 (`:253-316`).
- **Resolution:** auto is the window height / 240; F9 cycles it; dithering turns off when upscaled (`:320-333`,
  `:361-367`).
- **Vsync:** on for Uncapped, and on displays of 59 Hz or more, because 59.83 Hz pacing tore at 60 Hz (`:339-356`).
  Wobble and depth settings latch between frames (`:368-372`).
- **Window:** `window|borderless|exclusive`, default borderless (`src/settings.c:68`, `:93-99`). F4's choice is saved
  (`gpu_psyz.c:380-384`). Direct3D 12 or Vulkan is required (`gpu_psyz.c:147-173`).
- **Uncapped guard:** if nothing has been presented for 33 ms, a frame is presented anyway. Without this, SDL's D3D12
  backend ran out of memory (8 GB in 30 s) (`:488-496`).
- `gpu_null.c` keeps VRAM in RAM and counts draws, for tests.

### GTE and precise vertices (`gte.c`, `precise.c`)
- **Integer path:** psx-spx rules on a MAME-style structure, with the UNR divide, saturation and FLAG bits, checked
  against retail fixtures (`gte.c:1-12`, `:73-187`).
- **Float path** (`:562-605`):
  - The products are recomputed in double, with the TR fraction: fx = OFX/65536 + px x H / z.
  - A projection is accepted when sf = 12, it is not saturated (or wobble is none), and it lies within about 4 px of
    the integer result.
  - "None" also accepts corners near or behind the eye.
  - Clamped words stay out of the by-value table (`:602`).
- **Lookup** (`:515-531`): by address first (same word, at most 10 VBlanks old). Otherwise by value, in a 2^18 hash used
  only in 3D OTs so HUD letters are not bent (`:449-469`, `:506-514`). The shadow table holds 24 bytes per word of the
  16 MB guest RAM (`src/runtime/psx_cpu.h:66`), about 96 MiB (`gte.c:421-422`, `:492`).
- **NCLIP fix:** corners near or behind the eye take their facing from the homogeneous determinant; this brought back
  New York's roof tiles (`:638-658`).
- **TR fraction:** the fraction an MVMVA drops is kept for the next TR write (`:345`, `:713-717`). Car-select and podium
  cars get 12-frame quadratic least-squares TR smoothing (`:260-341`).
- **Emitter wrap** (`precise.c`):
  - In "none", the near threshold at 0x1F800040 is set to 0, so renderNearPolys never cuts polygons
    (`precise.c:1-14`, `:75-79`).
  - Entries whose meshes lie outside memory, or whose primitives are not at +0x2C/+0x58, are dropped and logged. Such
    meshes froze machines and took down a graphics driver (`:28-65`).
  - `vp_emit_fine` lowers car-select entries' shift by 2, for 4x finer slots (`:17-22`, `:66-74`).

### In-between frames (`interp.c`)
- **Timing:** the simulation is untouched. `hle_VSync(0)` calls `interp_vsync` (`src/runtime/hle.c:255-256`). In
  VBlanks 1 and 2 of a step's wait, the host redraws at t = 1/3 and 2/3 between steps j-2 and j-1, because the game
  shows each step one step late (`interp.c:1-29`, `:1066-1087`).
- **Capture:** at view 1's renderScene (`src/vplus/four.c:501`), pool poses (+0x80 matrix, +0xA0 angles, +0xA8
  position, +0x08 drawn) and the cameras go into a 4-step ring (`interp.c:176-201`).
- **Blend:** positions are lerped, angles take the shortest arc (4096 per turn), and matrices are re-orthonormalised
  with Gram-Schmidt (`:290-328`).
  - Anything not drawn in both steps, or moved more than 400 units (cameras 512), snaps.
  - Effects are blended too; followers are re-pointed at their blended car (`:343-448`).
- **Redraw** (`:451-681`):
  - Save the pool, cameras, eyes, matrices, scratchpad, GTE and effect regions, including the BIOS rand seed 0x80009010
    (`:491-494`).
  - Give each frame record a private OT at 0x80C00000 and its twin's packet buffer (`:454-469`).
  - Run ClearOTagR, viewProc, streaksDraw (drawing only), fxSpritesDraw, debrisDraw and renderScene (`:470-484`).
  - Present, draw the HUD (`:651-665`), then restore everything.
- **Once per step:** animation updates are skipped in redraws, and the animators' `rand()` uses a private seed
  (`:733-759`). HUD timers, blink, radar, arcs and the target car are also handled (`:783-926`).
- **Uncapped:** frames are drawn from the pacing wait, on the display's clock (`:1054-1155`; `src/main.c:445-447`).
  Shell scenes are redrawn through a `screenCarEnding` wrap (`:928-1052`). Kill-cam frames copy the 16 MB RAM in and
  out (`:688-723`).

### Hor+ widescreen (`wide.c`)
- **Factor:** k = the window's aspect / (4/3), used above 1.01 and capped at 3 (`wide.c:30-38`).
- **Rows:** before a level's views are made (`four.c:448-451`), every view-mode row except 7 (shell scenes), 8 and 13
  (split mirror) gets its X axis at +0x28 set to X/k, and its side planes opened to atan(k x tan a) (`wide.c:1-12`,
  `:28`, `:52-79`).
- **Present:** `Psyz_VideoSetGameAspect(4/3 x k)` stretches the present (`:84-89`). A resize re-patches the live
  cameras' plane copies (+0x40..+0x48) (`:94-111`).

### Sharper textures (`hd_textures.c`)
- **Setup:** writes `ui/hd_arena.bin` (`src/assets/uibuild.c:2257-2300`): "TM2H", version, count, then per entry the
  PS1 TIM's CRC-32 and the PC picture (size, RGBA). See-through pixels take their neighbours' colour over 4 passes.
- **Matching:** when the arena pack is parsed (`bitmapParseContainer(0x80019C40, 0)`, `src/vplus/fixes.c:7347-7348`),
  each TIM is CRC'd. A match must be 4- or 8-bit and exactly 2x, with VRAM's pixel and CLUT CRCs agreeing. It is then
  drawn colours-only (`Psyz_VideoSetTextureColorsHD`, slots 16-207; `hd_textures.c:122-173`). The PS1 texel keeps
  see-through, semi-transparency and edges (`:1-14`).
- **Invalidation:** overlapping VRAM writes re-check the CRCs and drop changed slots (`:181-194`).

### Capacity counters (`render_stats.c`)
- **Data:** the hybrid build's `portRenderStats` has 5 rows of 0x40 bytes (views 1-4 and the mirror), counting matrix
  slots, meshes and packet bytes against their caps (`render_stats.c:1-27`).
- **Output:** a round summary (every 10 s with `TM2PC_RENDER_STATS=1`) and an F3 HUD line (`:47-82`).
- The node limit is 398, against retail's 198 (`:14-16`). Without the hybrid symbols this does nothing.

### PSY-Z patches 01-16
Applied in name order to a freshly reset submodule at every CMake configure; PSY-Z's core is MPL-2.0
(`CMakeLists.txt:20-45`).

| # | Purpose | Mechanism | Risks / notes |
|---|---|---|---|
| 01 spu-voice-end | Free voices at sample end | Key-on clears ENDX; "end+mute" block sets ENDX, zeroes envelope (:5-31) | Audio only |
| 02 display-rgb24 | Show the 24-bit MDEC display | `Psyz_VideoSetDisplayRGB24` texture replaces the display area; captures return it (:44-189) | Readback each VBlank; GL stub |
| 03 capture-scaled | Screenshots at internal resolution | Download from `scaled_vram_render` (:4-57) | Submit-and-wait stall |
| 04 video-filter | Smooth movies, sharp VRAM | LINEAR for the 24-bit blit, NEAREST otherwise (:4-14) | None |
| 05 display-fill | Port pictures at their own aspect | `Psyz_VideoSetDisplayRGB24Fill` (:4-59) | None |
| 06 host-audio | Volume and seek | `Psyz_SpuSetVoiceGain`, `Psyz_SpuCdFlush` (:4-71) | None |
| 07 overlay | Port HUD and menus at window resolution | Up to 64 opaque RGB rectangles over each present and capture (:49-237) | Opaque (30 adds blending) |
| 08 load-image-hd | Sharp picture over a VRAM rectangle | Blit into the upscaled VRAM after LoadImage; native VRAM unchanged; no-op at 1x (:9-21, :54-139) | Inferred: a later native-to-scaled sync would undo it |
| 09 game-aspect | Present side of anamorphic widescreen | `Psyz_VideoSetGameAspect` (:38-56) | None |
| 10 texture-hd | HD replacement | 16 slots of 512 px in a 2048 px atlas, cells inset half a texel (:208-210). UBO keyed by page, CLUT and texel rectangle; shader loop; alpha < 0.02 see-through; premultiplied (:5-296) | Per-fragment loop; ~3.5k lines of blobs |
| 11 window-mode | Window / borderless / exclusive | `Psyz_VideoSetWindowMode`; F4 toggles; one fullscreen kind to another goes through a window (:20-145) | None |
| 12 precise-vertices | Subpixel, perspective-correct | 16,384-entry FIFO in GP0 order; float `Vertex` + `w`; vertex shader `(x*w, -y*w, 0, w)`; texels clamped to the polygon's UV rectangle (:4-247, :3138-3160) | Order must match exactly |
| 13 precise-seams | Close hairline gaps | Opaque polygons pushed 0.3 px from the centroid (:14-39) | Thin polygons stayed open; replaced by 16 (`RENDER_PLAN.md:284-287`) |
| 14 fullscreen-mode | Exclusive resolution | `Psyz_VideoSetFullscreenMode(w,h,hz)`, 0 = desktop (:4-83) | None |
| 15 texture-banks | More texture VRAM | Banks 1-31 are layers of a 1024x512 RGBA array (grown 8 at a time, max 32) with CPU copies; tpage bits 9-13 select; HD on bank 0 only (:1-343) | Repurposes tpage bits; 2 MiB a layer; growth stalls |
| 16 seam-edges-cutouts | Seams, smooth cut-outs | (a) Every edge 0.3 px out along its normal, mitre capped 2x, quad ring {0,1,3,2} (:5-56). (b) Magnified polygons: see-through from 4-texel coverage (0.5 or more kept), nearest kept texel's colour (:57-133) | Opaque only; with depth, 1/w from the polygon's plane (`RENDER_PLAN.md:310-311`) |

This slice also calls three later patches: 19 (`Psyz_VideoSetTextureColorsHD`, 208 slots), 20
(`Psyz_GpuPushPreciseDepth` / `Psyz_GpuClearDepth`: D32 1/w, nearer greater; `RENDER_PLAN.md:298-312`) and 28
(`Psyz_EscapeQuits`; `gpu_psyz.c:105-107`, `:178`).

## Features and behaviour

| Feature | What | Where | Maturity |
|---|---|---|---|
| `wobble` ps1/smooth/none (default none) | Subpixel; "none" adds perspective-correct UV and no near cutting | `gte.c:412-607`, `gpu.c:254-431`, `precise.c:75-79`, psyz-12 | shipped |
| `hidden_surfaces` depth/ps1 (default depth) | Depth buffer with bias rules | `gpu.c:97-109`, `:322-394`, psyz-20 | shipped |
| Seams and cut-outs | 0.3 px edge growth; 4-texel alpha | psyz-16 | shipped |
| `frame_rate` original/60/uncapped (default 60) | Blended in-between frames | `interp.c` | shipped (gaps: `RENDER_PLAN.md:424-426`) |
| `widescreen` (default on) | Anamorphic Hor+, k up to 3 | `wide.c`, psyz-09 | shipped |
| `draw_distance` (default farthest) | 4800/6000/8000, or 16000/32000 with the decomp's far pass; online always farthest | `fixes.c:1453-1489` | shipped |
| `resolution` (F9), `dithering` | Internal scale | `gpu_psyz.c:320-367` | shipped |
| `textures` sharpest/playstation | PC 2x arena textures | `hd_textures.c`, psyz-10/19 | shipped |
| Texture banks | Extra VRAM for car textures | psyz-15, `gpu.c:123-159` | shipped (hybrid) |
| `window`, `display_mode`, F4 | Window modes | psyz-11/14, `gpu_psyz.c:41-80` | shipped |
| 24-bit movies | MDEC frames via readback | `gpu_psyz.c:253-316`, psyz-02 | shipped |
| Render stats (F3) | Capacity readout | `render_stats.c` | shipped (hybrid) |
| Debug traces | `TM2PC_PRECISE_TRACE`, `POLY_TRACE`, `DEPTH_LOG`, `HIDE_SLOT`, `TEST_FLIP_CULL`... | `gpu.c`, `gte.c` | dev tooling |

## Game knowledge harvested

PS1 retail addresses; whether the PC exe matches is unverified.

**Views and projection**
- **View-mode table** 0x8017EC44: 9 rows of 96 bytes (`RENDER_PLAN.md:27-31`; `rebase_table.h:36`).
  - Layout: H at +0x08; w/h at +0x18/+0x1C; axis {+-4096, 3690, 3690} at +0x28; planes at +0x30 (right, left, near)
    and +0x48 (top, bottom, far).
  - Modes: 1 = one player (H 228, +-35 degrees); 2/3 = horizontal split; 4 = rear mirror (101x30 at 211,20); 5/6 =
    vertical split; 7 = shell scenes (`RENDER_PLAN.md:92-93`).
  - Hor+ planes: 16:9 mode 1 (-+2991, 2799), modes 5/6 (-+3241, 2505); 21:9 mode 1 (-+2586, 3176)
    (`RENDER_PLAN.md:179-181`).
- viewProc 0x80155E80 sets H and OFX/OFY every frame. viewLoadMode 0x80155B30 copies the planes. viewCreate 0x80155888
  places the buffers at x = 0/320 (`RENDER_PLAN.md:25-34`).
- **View globals:** camera objects 0x80181110, modes 0x80181120, eyes 0x801A51A8, matrices 0x801A51C0
  (`rebase_table.h:25-29`); split flag 0x801809E4, rear-view flag 0x801809DC, human count 0x80181014
  (`interp.c:70-71`, `:602`).
- **Frame records:** view 1's are at 0x8018118C, as pairs of 0x80-byte records (+0 OT, +4 packets, +8 cursor, +0xC end,
  +0x10 DRAWENV, +0x6C DISPENV) (`interp.c:66`, `:454-466`, `:651-655`).

**Culling and capacity**
- **Far clip:** `D_80180DAC` = 4800, copied to `D_80180DA8` each pass by renderScene 0x80152284. The mirror uses an
  immediate 500 (0x801522CC). Objects (csSphereVisible 0x80149344) have no far test; their plane test sets the visible
  flag +292, which only renderScene reads in decomp C (`RENDER_PLAN.md:42-46`, `:123-124`, `:225`).
- **Caps:** 280 mesh entries per view (`slti` 0x801528EC); 198/200 matrix slots; 0x17CF0-byte packet buffers at
  0x801B600C/0x801CDD4C. Excess meshes are dropped silently, which shows as holes (`RENDER_PLAN.md:49-51`,
  `:127-133`).
- **GTE and fog:** SZ saturates at 8191 world units at shift 3. There is no fog: DPCS is never used
  (`RENDER_PLAN.md:52-54`).

**Model emission, OT and timing**
- **Emitter** 0x800CDC54: RTPT/RTPS + NCLIP + `swc2`; the slot is the deepest SZ >> the entry's shift (+0x10 of each
  32-byte entry; shift 3 = 8 depth units per slot). A car spans about 25 slots. A mesh has +4 vertices and +0xC
  primitives, with primitives at +0x2C or +0x58 (`RENDER_PLAN.md:57-58`; `precise.c:17-21`, `:38-45`).
- **Near polygons:** otz < 70 (20 in split screen) go to renderNearPolys 0x80154690, cut at screen midpoints
  (`RENDER_PLAN.md:61-63`).
- **OT:** 4096 entries, drawn from entry 4095 down. Slots 4090-4095 are the sky and backdrops (`interp.c:473`, `:655`;
  `gpu.c:323`).
- **Timing:** rtMainLoop spans 0x800D1318-0x800D1A08 (`four.c:501`). timerGetFrameTicks 0x8015531C returns 3, so the
  game runs at **20 Hz**; about 34 source files scale by it (`RENDER_PLAN.md:70-79`).
- **Rendering consumes `rand()`:** animStepRandom 0x80151BC4, animStepWeightedRandom 0x80151CB8 and animPickPeriod
  0x80151DF4 call `rand()` once per drawn view. The BIOS seed is at 0x80009010 (`interp.c:734-759`;
  `RENDER_PLAN.md:403-410`).

**Objects, cars and effects**
- **Object pool** 0x8019A950: retail 128 objects of 0x128 bytes (+0x08 drawn, +0x10 camera parent, +0x80 3x3 s16
  matrix, +0xA0 angles, +0xA8 s32 position); count at 0x801810DC (`interp.c:19`, `:55-57`, `:176-190`).
- **Car records** (`cars.h:23-38`; `interp.c:130`, `:329-340`, `:869-884`):
  - Humans at 0x80187B10 (stride 0x814); computer cars at 0x80188B5C (stride 0x854).
  - Human motion +0x6DC (position +0x20, yaw +0x34, rotation +0x50); computer motion position +0x73C.
  - Slot +0x04/+0x06; type +0x90/+0x30; stats block +0x14C/+0x4FC (max HP +0x3A, HP +0xA4).
  - Camera bytes kept out of the state hashes: +0x006-0x007, +0x00C-0x08F, +0x10C-0x113 (`cars.h:28-35`).
- **Effect pools** (`interp.c:81-128`):
  - fxSprites 0x80185144: 150 x 48 bytes (frame +10, negative = free; position +20; follow +1). Explosions, smoke,
    sparks and flames, drawn by 0x80110BE4.
  - Impacts 0x80184E74 (20 x 36); bullets 0x80181498 (40 x 60, streaksDraw 0x800D8230); bursts 0x801A3E70.
  - Taser and lightning arcs 0x801847B4 (weaponArcsDraw 0x801084D8); screen flash 0x80181DF8; car bodies 0x801873D0.
- **Radar** records 0x801837C8 (`rebase_table.h:33`; `interp.c:780-846`):
  - Blips are 16-byte primitives at +0x30 + 16 x (buf + 2i); the count is at end-0x10.
  - Code byte +7: 0x40 is a two-point line, otherwise a square. Points at +8/+10.
  - Box 72x44; centre (43,41), or (44,43) in split mode 1.
- **PS1 GPU:** fill rectangles step x by 16; quad corners are in Z order, so the ring is {0,1,3,2} (`gpu.c:549-551`;
  psyz-16:29).

**PC files and level data**
- PS1 `TMS/*.TMS` packs pair with the PC's `LEVELDB/*.TPC` (`src/assets/hd_picks.h`; `FIRST_RUN_SETUP.md:76-84`):
  - 108 PC textures are exactly 2x the PS1's: BURB 1, DEN 3, DISH 1, FREEWAY 11, GLACIER 6, HKONG 39, ISLANDS 2,
    PARIS 31, ROOF 7, SWAMP 7.
  - No car texture is sharper.
- TPC colours are 0RRRRRGGGGGBBBBB, against the PS1's SBBBBBGGGGGRRRRR (`uibuild.c:2036`). PC TIM flags often set bit 4
  (`tim.c:10-14`). GLACIER.DPC's pointers are built for 0x80019C40 (`uibuild.c:2010`).
- AI route nodes 0x801B1DE8 (24 bytes, x y z s32), count at 0x80180AD8 (`fixes.c:1525-1537`).

## Quality, maturity and risks
- **Mature:** on by default (`settings.c:68`). "ps1" is byte-identical (`RENDER_PLAN.md:282-283`); 60 fps keeps states
  equal (`:383-386`); visual randomness is separated (`:403-410`).
- **Docs lag the code:**
  - The plan's shadow table is 8 MB of 20-byte entries; the code is 24 bytes per word over 16 MB.
  - The plan says 59.94 Hz (`:76`) and vsync off for Original and 60 FPS (`:418`); the code paces at 59.83 Hz
    (`src/main.c:444`; `interp.c:77`) with vsync on for displays of 59 Hz or more (`gpu_psyz.c:339-352`).
  - `settings.h:52` says 6000/8000 where the INI says 16000/32000; both are right, for different builds
    (`fixes.c:1478-1489`).
- **Costs:** a 96 MiB shadow table; 32 MB copied per kill-cam frame; a per-fragment HD loop; RGB24 readback; bank-growth
  stalls.
- **Tuned thresholds:** 4 px acceptance, 96-unit sprite pull, 1.6 range ratio, 400/512 snaps. Some came from playtest
  reports (`gte.c:578-581`; `gpu.c:209-210`), the 1.6 ratio from reasoning (`gpu.c:331-334`); all may need retuning
  for new content.
- **Hybrid-only:** many features rely on decomp symbols (`port_sym`) and silently do nothing in the recompile-only
  build. The patches only stub their features in the GL backend.
- **Not interpolated:** directly written model nodes (spinners, Mr. Slam's arm) stay at 20 Hz
  (`RENDER_PLAN.md:424-426`). The plan also lists car-following sprites, but `interp.c:433-440` now draws them at
  their blended car.
- **Licensing:** PSY-Z changes are MPL-2.0 (`CMakeLists.txt:20`), so reimplement techniques rather than copy code.

## Relevance to the TM2 PC mod
- **D1, tunnel road seam** (*knowledge + technique-port*). OpenTM2 met four seam causes at subpixel precision, each a
  cheap test on the PC build:
  - texels from outside the polygon: precise polygons clamp to their own texels (psyz-12:3138-3160), and HD atlas cells
    are inset half a texel so the filter never reaches the next cell (psyz-10:208-210);
  - hairline gaps between meshes: grow opaque polygons about 0.3 PS1 px along their edge normals, keeping the UVs
    (psyz-16:5-56);
  - near-polygon cutting: cut pieces would lose their precise vertices, and float next to integer vertices can open
    cracks, so OpenTM2 sets the near threshold to 0 (`precise.c:1-9`, `:75-79`; `RENDER_PLAN.md:377-378`);
  - T-junctions in level meshes: Amazonia's lava tiles meet at T-junctions and the slivers showed the clear colour, so
    OpenTM2 sets the clear to the lava's colour (`src/vplus/fixes.c:8348-8361`).
- **D11, car flicker** (*knowledge + technique*). Car parts share OT slots, about 25 per car. The fixes were 4x finer
  slots in car select (`precise.c:66-74`; `src/ui/options.c:15372`, `:15479`) and then depth.
- **Depth buffer** (wish list; helps D11 and N6-N10). `gpu.c:322-394` is a complete bias recipe for this game: an
  untested sky, test-only see-through polygons, a quarter unit per slot, OT-bias push and pull, and fixed shadow pulls.
  It needs usable per-vertex depth in the PC exe's D3D vertices.
- **Frame-rate code (built), N12, F1** (*knowledge, high value*). Drawing a view consumes `rand()`
  (`interp.c:734-759`). If the PC animators do the same, and 60/120/240 fps draws extra views per step, online machines
  can desync. The fix is a visual seed swap.
- **F4, far camera freeze online.** Looping OTs and damaged meshes are OpenTM2's known freeze sources (`gpu.c:726-740`;
  `precise.c:28-65`), silent caps its hole source (`RENDER_PLAN.md:127-128`). Per-view capacity counting
  (`render_stats.c`) is the diagnostic.
- **F3 / D3, fullscreen.** Borderless is the default; one fullscreen kind to another goes through a window (psyz-11/14).
  The 33 ms present guard (`gpu_psyz.c:488-496`) is an Uncapped pacing fix, not a fullscreen one.
- **DESKTOP widescreen modes (built).** Hor+ = X axis / k plus planes at atan(k tan a). This works if the PC exe kept
  the view-mode table.
- **N5, radar colours.** The blip layout (16-byte primitives, code at +7, and by standard PS1 layout colour at +4..+6)
  is a search pattern.
- **N14, bot.** Car-record strides and offsets are search hints.
- **N7-N10, fire and smoke.** The fxSprites layout and drawer; see-through polygons test only.
- **N17 / N18, levels.** Caps, OT mapping, mesh header, route nodes, DPC base.
- **D9 / D10 / F9, imported cars.** TPC colour order; the colour bleed into see-through texels (`uibuild.c:2280-2299`);
  texture banks for extra car texture space; smooth cut-outs for rotor and fin cards.
- **HD textures (wish list).** CRC match, VRAM verification, colours-only, invalidate on overwrite.
- **N1, N13, D2, D5, D6:** nothing here.

## Open questions
1. Does the PC exe keep the PS1 view-mode table (96-byte rows, 4096/3690/3690 at +0x28, H 228 at +0x08)?
2. Does the PC exe keep renderNearPolys-style cutting (otz < 70/20)? Is it a source of D1?
3. Does the PC renderer write usable z/rhw per vertex, for a depth-buffer port?
4. Do the PC animators call the shared `rand()` per drawn view, and does 60/120/240 fps draw extra views per step?
5. Are the PC far value (4800), mirror far (500) and caps (280 meshes, packet buffer) the PS1's?
6. Do the PC record layouts match (strides 0x814/0x854, 48-byte fx records)?
7. Which "changed effects and details" PC textures were left out of the 108 picks? Fire or smoke?
8. Which semi-transparency mode does PS1 smoke use, and how does the PC map it?

## Task checklist for a future session
- [ ] 1. Search the PC exe for the view-mode table: int16 4096 (or -4096), 3690, 3690 at +0x28, H = 228 at +0x08, 96-byte
      stride. Record the hits in the Rosetta notes.
- [ ] 2. Search for 4800 (0x12C0) in the render setup and 500 in the mirror path. Confirm with a scripted memory edit (the
      pop-in distance should move).
- [ ] 3. D1: one-variable tests at the tunnel mouths, with screenshots:
      (a) point against bilinear filtering;
      (b) a magenta clear colour;
      (c) whether the line changes at the near-cutting distance.
- [ ] 4. D1: prototype the matching fix. Options: a half-texel UV inset; outline growth of about 0.6 px at 640x480 in the
      vertex-submit hook; or a near threshold of 0, only if the PC rasteriser is perspective-correct.
- [ ] 5. D11: identify the PC bucket sort. Test 4x finer buckets for car meshes on the car-select carousel and count
      flicker frames.
- [ ] 6. N12 / F1: find the PC equivalents of 0x80151BC4, 0x80151CB8 and 0x80151DF4. Count `rand()` calls per step at 30
      and 240 fps; if they differ, add a seed swap (`interp.c:744-756`).
- [ ] 7. N14: probe the PS1 record offsets in the PC process and record the confirmed PC offsets.
- [ ] 8. N5: find the PC radar's blip primitives and test recolouring them.
- [ ] 9. N7-N10: map fxSprites (150 x 48 bytes) to PC memory: type, size and blend fields.
- [ ] 10. D10 / F9: add the 4-pass see-through colour bleed to the TPC export, and write colours as 0RRRRRGGGGGBBBBB.
- [ ] 11. N18: use `src/assets/hd_picks.h` as a PS1 TMS to PC TPC index, then extend it by content matching.
- [ ] 12. Optional, with the owner's approval, on a separate PC: run OpenTM2 with `TM2PC_RENDER_STATS=1` (and F3) and
      `TM2PC_ARENA_EXTENT=all` per arena, to collect caps and route points (N17/N18).
- [ ] 13. Read psyz-17..33 (another slice): especially 24 depth-behind-eye, 26 vertex-ring, 29 smooth-present-scale and
      30 overlay-blend.
