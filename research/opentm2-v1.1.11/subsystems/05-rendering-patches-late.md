# Renderer patches, late: PSY-Z 17-33 and the SDL D3D12 patches (OpenTM2 v1.1.11 subsystem notes)

> Scope: OpenTM2's later fixes to PSY-Z (its SDL3 renderer, window and SPU) and to SDL's Direct3D 12 backend: 48 SPU
> voices and host voice banks, the depth buffer and its near-plane fix, texture-bank numbers, 208 HD slots and the packed
> HD block, line and flipped-UV fixes, buffer and pipeline efficiency, Vulkan under Wine/Proton, present scaling, the
> blended and dimmed overlay, Escape and debug keys. Files: `third_party/patches/psyz-17..33-*.patch`,
> `sdl-01-d3d12-descriptor-heaps.patch`, `sdl-02-d3d12-uniform-buffers.patch`; context only: `src/runtime/gpu_psyz.c`,
> `src/runtime/gpu.c`, `docs/RENDER_PLAN.md`.
> - Every logic hunk was read in full. Patches 19, 20, 24, 30 and 32 are mostly compiled shader arrays (DXIL, SPIR-V,
>   MSL). Only their headers and diffstats were read, but the Metal (MSL) arrays are hex-encoded **text**. They were
>   decoded with a script that reads the patch as data, to check the shaders as built: the `psx_frag_msl.h` hunks of
>   psyz-32 (lines 2015-4113), the `psx_vert_msl.h` hunk of psyz-24 (lines 272-601) and the overlay shaders of psyz-30.
> - The PSY-Z and SDL submodules are empty in this archive. Base code that the patches only touch as context (the blend
>   table, `SET_TC_ALL`, `MAX_VERTEX_COUNT`) is not visible. Statements about it are marked *inferred*.
> - Patches 01-16 and the `gpu.c` side of depth are in note 04. "psyz-NN:L" means line L of that `.patch` file.

## Summary

These 17 PSY-Z patches and 2 SDL patches finish the renderer that note 04 describes.
- The biggest is a **depth buffer**: reversed 1/w, D32 float, chosen per polygon. It works inside the PS1's
  painter-ordered GP0 stream instead of replacing it. Opaque polygons test and write, see-through ones only test, HUD
  and sky skip it, ties go to the later command, and a per-slot bias keeps the order table's intent.
- **psyz-24** fixes near-plane clipping of corners behind the eye.
- **Audio:** 48 SPU voices (an extra register block) and host voice banks for mod sounds.
- **Textures:** up to 128 texture-bank numbers on up to 39 GPU layers, and 208 HD texture slots with a
  "colours only" mode, packed under Vulkan's 4 KiB uniform limit.
- **Hardening:** a vertex ring, fewer pipeline binds, automatic Vulkan under Wine/Proton, and D3D12 fallbacks for
  descriptor-heap and uniform-buffer exhaustion. These follow player reports from Intel and Proton systems.
- **Present and overlay:** smooth scaling to any window size, and a blended overlay (black is the colour key) plus a
  "dim by half" mode.

The work is mature and cautious: comments name the arena and the issue, there are fault-injection switches, and
debug views are kept from players. None of it drops into the 1997 PC exe. Its value to the TM2 PC mod is a worked
recipe for adding depth to painter's order (D11), the decoded PS1 blend equations (N7, N8) and text and overlay
techniques (N1).

## Files

| File | Lines | Role |
|---|---|---|
| `psyz-17-spu-voices.patch` | 181 | Voices 24-47 with their own register block (`spu.h`, `psyz_spu.c`) |
| `psyz-18-line-range.patch` | 74 | Drop line segments past 11 bits or larger than 1023x511 (GL and GPU) |
| `psyz-19-texture-hd-many.patch` | 6,399 | 208 HD slots, 4096 atlas, colours-only replacement, page mask |
| `psyz-20-depth-buffer.patch` | 6,190 | Depth buffer: API, per-blend x depth pipelines, D32F target, shaders |
| `psyz-21-bank-numbers.patch` | 120 | Bank numbers 1-127 mapped to layers in first-use order (max 40) |
| `psyz-22-voice-banks.patch` | 105 | A voice decodes from a host ADPCM bank, with pitch scale |
| `psyz-23-flip-uv-edges.patch` | 39 | Flipped-texture test needs both screen and UV change |
| `psyz-24-depth-behind-eye.patch` | 1,486 | z = 1/64 for corners with w <= 0 (vertex shader) |
| `psyz-25-flip-uv-flat-only.patch` | 29 | Flip offset for flat (non-precise) polygons only |
| `psyz-26-vertex-ring.patch` | 98 | 32-slot vertex/index ring, cycle only at slot 0 |
| `psyz-27-descriptors-vulkan-proton.patch` | 143 | DXIL+SPIR-V on Windows, Vulkan under Wine, skip repeated binds |
| `psyz-28-escape-quits.patch` | 35 | `Psyz_EscapeQuits(0)` lets the game handle Escape |
| `psyz-29-smooth-present-scale.patch` | 113 | Integer nearest, sharp bilinear, or 2:1 halving to the window |
| `psyz-30-overlay-blend.patch` | 1,281 | Blended overlay rectangles, pure black see-through, new shaders |
| `psyz-31-overlay-dim.patch` | 78 | Overlay rectangles whose black halves the frame |
| `psyz-32-hd-block-vulkan.patch` | 7,490 | HD uniform block packed from 10,000 to 3,344 bytes |
| `psyz-33-no-vram-key.patch` | 12 | F6 VRAM view only with `PSYZ_VRAM_KEY` |
| `sdl-01-d3d12-descriptor-heaps.patch` | 80 | SDL D3D12: heap refusal and overflow fixes |
| `sdl-02-d3d12-uniform-buffers.patch` | 170 | SDL D3D12: uniform-buffer refusal, skipped draws, test hook |
| `src/runtime/gpu_psyz.c` (context) | 557 | Calls: depth, Escape, renderer check, banks |
| `docs/RENDER_PLAN.md` (context) | 552 | Depth design notes (`:298-324`) |

## How it works

### Patch stack
- **Patch order:** CMake resets the PSY-Z submodule at every configure and applies `psyz-*.patch` in sorted order. It
  first deletes the untracked shader files that psyz-30 adds, then applies `sdl-*.patch` to
  `third_party/psyz/external/SDL` (`CMakeLists.txt:20-63`).
- **Dependencies:** later patches rewrite earlier hunks (27 edits 20's draw loop; 31 needs 30; 32 needs 19).
- **GL backend:** it gets stubs only: no depth, banks, blended overlay or dim (psyz-20:59-60, psyz-30:254,
  psyz-31:75). psyz-19's colours-only call falls back to a whole replacement there (psyz-19:37-40).

### Depth buffer inside painter's order (psyz-20, psyz-24)
**API.** `Psyz_GpuPushPreciseDepth(xyw, n, depth, bias)` queues one entry per polygon in GP0 order (psyz-20:9-23,
:158-178):
- depth 0 = untested, drawn in command order as on the PS1;
- 1 = test and write;
- 2 = test only, for a see-through polygon.

`Psyz_GpuPushPrecise` is the depth-0 wrapper. `Psyz_GpuClearDepth` drains the GP0 queue, flushes the batch, then marks
the next depth pass to start empty (psyz-20:179-184). OpenTM2 calls it before each view's order-table walk
(`gpu_psyz.c:208-212`). Each view therefore tests only against itself: split screen and mirror views are separate.

**Vertex data.** `PreciseApply` copies the entry's floats and stamps every vertex with `depth` and `zbias`
(psyz-20:192-198). `depth` is CPU-only: it picks the pipeline (psyz-20:37). A device without D32F depth support gets
depth 0 everywhere, which falls back to PS1 order (psyz-20:127-132, :173).

**Depth value.** The vertex shader writes reversed, perspective-correct depth. After psyz-24
(psyz-24:10-15):

```glsl
// z/w = (1/64)/(w + bias), nearer is greater (w is the GTE's depth, at least 1/64)
// A corner behind the eye (w <= 0) takes z = 1/64 ... the clipper then cuts the
// polygon only near the eye (z <= w: w at least 1/64).
float depthZ = w > 0.0 ? w / max(w + zbias, 1.0 / 64.0) / 64.0 : 1.0 / 64.0;
gl_Position = vec4(x * w, -y * w, depthZ, w);
```

- After the divide, z = 1/(64(w+bias)). With no bias this is 1/w, which is linear in screen space, so it interpolates
  exactly.
- **Pipeline state:** compare `GREATER_OR_EQUAL`, clear value 0.0 ("infinitely far"), D32 float (psyz-20:77,
  :105-111, :284). This is the reversed-Z float layout, with even relative precision near and far.
- **Ties:** `>=` means that equal depth draws the later command, which is exactly the PS1's painter's rule.
- **Behind-eye corners (psyz-24):** before the fix, a corner with w <= 0 got z = w (negative). The clipper's z >= 0 plane
  then cut the polygon just past the corner in front, so ground tiles reaching under the camera vanished (New York's
  roof, dark triangles under the car; psyz-24:10-13). With a constant clip z = 1/64, the z <= w plane cuts exactly at
  w = 1/64, the true near plane. Behind-eye corners lose their bias (a small inconsistency, *inferred* harmless).

**Bias.** The bias is in w units, and `gpu.c` passes `slot * 0.25 + push`. Slots run from near 0 to far 4089, so a
nearer slot (drawn later) is a quarter unit nearer per slot (`gpu.c:388-392`). Two surfaces closer together than that
keep their order-table order; real overlaps (a slot is 8-256 w units) are unaffected. `push` restores the order
table's deliberate offsets (lava under paths, shadows, decals; `gpu.c:340-362`, detail in note 04).

**Seams.** psyz-16 moves corners 0.3 px outward. With depth, each moved corner takes the 1/w of the polygon's screen
plane at its new place, so decals do not sink (psyz-20:206-230).

**See-through texels.** Texels with 0x0000, or HD alpha below 0.02, are now `discard`ed, not drawn at alpha 0. Nothing
is written, depth included (psyz-20:345, :355).

**Pipelines and passes.** There are `pipe_tri[blend]`, with no depth target, and `pipe_tri_depth[blend][0..2]`, with
the depth target attached and none, test plus write, or test only (psyz-20:72-73, :105-118).
- A batch with any depth polygon opens its render pass with the depth texture. The texture is VRAM-sized at the
  internal resolution (1024x512 x scale) and lazily re-created (psyz-20:252-293).
- The draw loop splits runs where subtract mode or depth mode changes (psyz-20:298-334). psyz-27 then folds depth 3+
  into 0 and skips re-binding the same pipeline (psyz-27:93-140).

**Overflow fix.** Depth exposed an old overrun: a gouraud quad's `writePacket` writes one vertex past its own, so
`Draw_PushPrim` now reserves 5 vertices (psyz-20:240-243).

**How the two orders coexist.** The GPU still draws in OT order (slot 4095 down to 0) inside one pass. Depth only
changes the outcome where it is enabled:
1. Opaque against opaque: depth decides; exact ties and near-ties (within 0.25 per slot) follow slot order.
2. See-through against opaque: see-through polygons test, so nearer opaque geometry hides them. They do not write, so
   they never hide anything; among themselves they blend in painter's order.
3. Sky slots 4090-4095, HUD and 2D, and polygons without floats use depth mode 0. They are painted in order, untested,
   in the same pass (`gpu.c:323-325`).
4. Residual (*inferred*): an opaque polygon sorted later but behind a see-through one still paints over it, as on the PS1.

### PS1 blending as PSY-Z draws it (decoded `psx_frag_msl.h`, psyz-32:3470-4113)
A pixel blends only when the polygon is semi-transparent and the texel's STP bit is set. A semi-transparent polygon
reaches the shader with vertex alpha below 0.75; `is_subtract_abr` tests the vertex byte `a == 0x80` (psyz-23:38-39).
An untextured polygon counts as STP-set (its texColor alpha is 2.0). The mode is tpage bits 5-6. The default pipeline
is `BLEND_ADD`; its factors are *inferred* to be ONE / ONE_MINUS_SRC_ALPHA, from psyz-20:347-348 and the outputs below:

| PS1 mode (abr) | Shader output | Result |
|---|---|---|
| opaque or STP clear | (F, 1) | F |
| 0: B/2+F/2 | (F*0.5, 0.5) | B/2 + F/2 |
| 1: B+F | (F, 0) | B + F (additive) |
| 2: B-F | (F, 0) via `BLEND_SUB` (reverse subtract) | B - F; opaque texels redrawn by `BLEND_SUB_OPAQUE` (psyz-27:115-129; comment psyz-20:99) |
| 3: B+F/4 | (F*0.25, 0) | B + F/4 |

**Texture modulation.** The texel's 5-bit colour is multiplied by the 8-bit vertex colour and divided by 16, so 0x80
is neutral and 0xFF nearly doubles. The vertex shader doubles the colour for textured modes (decoded psyz-24:272-601).

**Overlay (psyz-30).** It is drawn after the game blit. It has its own pipeline: SRC_ALPHA / ONE_MINUS_SRC_ALPHA, a
linear clamp sampler, and a 4-vertex strip without a vertex buffer (psyz-30:82-139, :295-310).
- `Psyz_VideoSetOverlayBlend` keeps up to 16 rectangles. Each pixel's alpha becomes 255, or 0 where the RGB is pure
  black (psyz-30:76, :169-188), drawn per rectangle (psyz-30:216-242).
- **psyz-31's dim** sets black to alpha 128, so the frame times 127/255 shows through: the frame at about half
  brightness (psyz-31:48-66).
- **Screenshots:** `CaptureOverlay` applies the same rules (psyz-30:144-164, psyz-31:31-37).
- **Callers:** the online menu over a running match (`src/ui/options.c:18310`) and the winner screen without a box
  (`:18531`). Words straight on the game get `dark_edge`, a dilation of lit pixels painted (14,14,16): near-black,
  because pure black is the colour key (`options.c:17636-17670`, `:18525`).

### HD slots, packed block, banks
- **Atlas (psyz-19):** 4096x4096 (psyz-19:55-63, :85-101). Slots 0-15 are 512-pixel cells (top-left quarter); 16-79
  are 256-pixel cells in an 8x8 grid (top right); 80-207 are 256-pixel cells in a 16x8 grid (bottom half).
- **Page mask:** `hdCount.y` is a 32-bit mask of texture pages (x/64 + y/256*16) that have a slot, so the shader skips
  its loop elsewhere (psyz-19:71-77, :179-180).
- **Colours only (key bit 1):** the texel keeps its PS1 see-through state, STP and edges, and takes only the HD
  colour. Pure-black HD over an opaque texel becomes (0,0,0.25/31), so it is not read as transparent
  (psyz-19:190-204). OpenTM2 feeds the PC version's arena textures this way (`hd_textures.c:107`).
- **Packed block (psyz-32):** SDL's Vulkan backend binds only the first 4 KiB of a uniform block. The 10,000-byte block
  read as zeros past that, so colours-only pictures drew black (Cyburbia's sky) and whole ones see-through.
  - Now each slot is one `uvec4` (psyz-32:9-22, :30-43, :96-118): page | indexed<<5 | colours<<6 | in-use<<7 |
    clut<<16; the texel rectangle as bytes; the cell x | y<<16; the size w | h<<16.
  - The block is 16 + 208 x 16 = 3,344 bytes.
- **Banks (psyz-21):** `BANK_NUMBERS` is 128 (tpage bits 9-15 of the game's word); `BANK_MAX` is 40 layers.
  - Layers are handed out in first-use order: matches use 1 and up, car select 124-127 (psyz-21:13-24).
  - `Draw_PushPrim` rewrites the bank to its layer (psyz-21:53-58).
  - A bank past the layers is not shown (psyz-21:93-96).

### Smaller render fixes
- **psyz-18:** lines keep their raw 16-bit points. A segment is dropped when a point does not survive 11-bit sign
  extension, or when it spans more than 1023x511. A taser arc's end just in front of the camera had wrapped into a
  line across the screen (psyz-18:29-34, :66-71).
- **psyz-23 and psyz-25:** PSY-Z's "flipped texture" +1 texel shift now needs both screen and UV change along an edge
  (Hong Kong's temple wall). It is applied only when no precise entry is queued, that is to flat 2D, HUD and sprites;
  Los Angeles' skyline panels had slid a texel. `TM2PC_FLIP_3D=1` restores it, read once: a `getenv` per polygon had
  cost 50 ms per 4K frame (psyz-23:9-35, psyz-25:7-26).

### Performance and driver robustness
- **psyz-26:** vertex, index and transfer buffers are 32 slots. SDL "cycles" only at slot 0. Cycling every flush grew
  SDL's buffer containers and cost a third of the main thread at the farthest draw distance (psyz-26:7-11, :49-95).
- **psyz-27:**
  - Windows carries DXIL and SPIR-V (psyz-27:7-33).
  - With no `SDL_GPU_DRIVER` hint, finding `wine_get_version` in `ntdll.dll` selects Vulkan, because vkd3d's descriptor
    heaps ran out mid-battle (issue 15). It falls back to D3D12 (psyz-27:54-76).
  - Re-binding the same pipeline is skipped; each D3D12 bind rewrote every descriptor (psyz-27:93-98).
  - OpenTM2 also offers `[video] renderer = direct3d12|vulkan` (`src/settings.c:91-92`, `:225-227`;
    `gpu_psyz.c:152-158`).
- **sdl-01:** if the driver refuses a new descriptor heap, the bound heaps are reused from their start, logged once
  (sdl-01:9-33).
  - The overflow check counts all handles of a write, not only the first (sdl-01:44-47).
  - A bind reserves room for all its tables before writing any, and flags them all for rewrite on a heap switch
    (sdl-01:58-77).
- **sdl-02:** a refused uniform buffer reuses the current one from offset 0 (sdl-02:57-81).
  - Draws whose uniform buffers are missing are skipped (`BindGraphicsResources` returns bool; sdl-02:90-170).
  - `TM2PC_TEST_UNIFORM_FAIL=N` simulates issue 43's Intel driver (sdl-02:9-20).

### Present and keys
- **psyz-29:**
  - A whole multiple stays nearest.
  - A larger, uneven factor scales nearest by the largest whole multiple, then linear ("sharp bilinear").
  - A smaller target is halved 2:1 linearly while it is over twice the size, then scaled linearly.
  - There are up to 6 cached scratch textures. Movies and the VRAM view are excluded (psyz-29:7-111; issue 44).
- **psyz-28:** with `Psyz_EscapeQuits(0)`, Escape only reaches the game. OpenTM2 then asks before quitting: rebindable
  key, controller button, 250 ms guard after name entry (`gpu_psyz.c:105-142`, `:178`).
- **psyz-33:** F6's VRAM view needs `PSYZ_VRAM_KEY` (psyz-33:8-11).

### SPU: 48 voices and host banks
- **Extra voices (psyz-17):** voices 24-47 keep registers in a private copy of the SPU's first 0x200 bytes: voice
  registers from 0x000, key on 0x188/0x18A, key off 0x18C/0x18E, reverb 0x198/0x19A, ENDX 0x19C/0x19E. Volumes and
  reverb settings stay the main SPU's (psyz-17:9-17, :50-56, :99-127).
  - They mix into the same output and reverb input, with psyz-01's end+mute release rule (psyz-17:130-181).
  - OpenTM2 maps the block to 0x1F802C00-0x1F802DFF, the PS1's unused expansion region 2 (`src/runtime/hw.c:280-284`).
- **Host banks (psyz-22):** `Psyz_SpuSetVoiceBank(voice, ram, start, pitch_scale)` makes the next key-on decode a
  512 KiB host ADPCM bank. The start is 16-aligned; the pitch is scaled by n/4096, capped at 0x3FFF; NULL returns the
  voice to SPU RAM (psyz-22:9-31, :44-102).
  - `src/vplus/mod_sounds.c:260` plays mods' engine and special WAVs through it.

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Hidden surfaces = depth | Per-polygon reversed-1/w test, ties to later command | psyz-20:9-23, :105-118 | shipped (default) |
| Near-plane clip | Behind-eye corners keep their polygon | psyz-24:10-15 | shipped |
| See-through discard | Cut-out texels write no colour or depth | psyz-20:345, :355 | shipped |
| 48 voices | 24 extra voices, own key/ENDX/reverb bits | psyz-17:9-17 | shipped |
| Voice banks | Mod sounds from host ADPCM banks, pitch scale | psyz-22:9-31 | shipped |
| Bank numbers | 128 numbers on up to 39 layers | psyz-21:8-24 | shipped |
| 208 HD slots, colours only | PC arena textures keep PS1 alpha/STP | psyz-19:9-24 | shipped |
| Packed HD block | Fits Vulkan's 4 KiB uniform window | psyz-32:9-22 | shipped |
| Line guard | No wrapped or oversize lines | psyz-18:29-34 | shipped |
| Flip-UV rule | Texel shift only on flat 2D | psyz-25:17-26 | shipped |
| Vertex ring | Fewer SDL buffer cycles | psyz-26:7-11 | shipped |
| Wine/Proton Vulkan, bind skip | Auto-driver, fewer descriptor writes | psyz-27:54-98 | shipped |
| Escape switch | Game owns Escape (quit question) | psyz-28:6-10 | shipped |
| Smooth present | Nearest, sharp bilinear or 2:1 halving | psyz-29:7-13 | shipped |
| Blended overlay | Black-keyed, linear, 16 rectangles | psyz-30:9-20 | shipped |
| Overlay dim | Black halves the frame | psyz-31:8-18 | shipped |
| VRAM key | F6 view only for developers | psyz-33:8-11 | shipped |
| D3D12 fallbacks | Survive heap and uniform refusals | sdl-01, sdl-02 | shipped (mitigation) |

## Game knowledge harvested
- **PS1 GPU limits:** coordinates are signed 11-bit, and no primitive wider than 1023 or taller than 511 is drawn
  (psyz-18:29-34). TM2's taser arcs are line primitives that can hit this (psyz-18:29-31).
- **Semi-transparency:** the four modes and their exact equations, as tabulated above (decoded psyz-32:3470-4113;
  psyz-20:99). Blending needs the polygon's flag and the texel's STP bit. A 0x0000 texel is always see-through.
- **Texture page word:**
  - The page is (x/64) + (y/256)x16, for 32 pages in 1024x512 VRAM; abr is bits 5-6.
  - tpage & 0x180 >= 0x100 selects 15-bit direct; otherwise bit 7 picks 8-bit and its absence 4-bit.
  - The CLUT is at (clut%64)x16, clut/64 (decoded psyz-24:272-601, psyz-32:2015-4113).
- **Modulation:** 0x80 is neutral, and up to about 2x brightens (decoded psyz-32 fragment hunk).
- **SPU:**
  - 24 voices, 44,100 Hz, 512 KiB RAM; register offsets as listed above (psyz-17:5-18).
  - An end+mute ADPCM block sets ENDX and forces release at level 0. libsnd voice allocation polls this
    (psyz-17:143-148).
  - After a battle every voice is keyed off: the lava burn and engine had looped under the scoreboard
    (`hw.c:185-194`).
- **TM2 sounds and textures:**
  - With more than 11 cars or a duplicated type, each car's engine gets its own voice, and far engines drop first
    (`src/vplus/four.c:191-193`).
  - Each car can have its own texture bank when the arena VRAM cannot hold the types, a type appears twice, Dark Tooth
    is present, or a mod car is used (`four.c:163-187`). At most 16 cars (`src/vplus/cars.h:11`). Car select uses
    banks 124-127 (psyz-21:13).
- **Order table:** the slot is the deepest SZ >> shift, with shift 3 = 8 depth units per slot. A car spans about 25
  slots, so a small part and the body share a slot and swap as the car turns: the car-select flicker
  (`src/vplus/precise.c:17-21`). Sky and backdrops are slots 4090-4095. w = 8 units per world unit
  (`gpu.c:322-337`).
- **Deliberate OT offsets:** Amazonia's lava is +10/+31 slots under the stone path, Antarctica's ice +20..+31, and
  car shadows -2..-7 entries (`gpu.c:348-362`).
- **Sprites and depth:** point sprites (pickup names, smoke, sparks) need testing half their size nearer, at least 96
  units for sprites of 24 px or less, or turning models cut through them (`gpu.c:201-213`).
- **Arena cases:**
  - New York's roof tiles under the camera (psyz-24:13).
  - Hong Kong's temple-wall beam (psyz-23:11) and Los Angeles' mirrored skyline panels (psyz-25:19-20).
  - Cyburbia's sky as an HD target (psyz-32:11).
  - Places the PS1 hides because painter's order would show them: Paris's church inside, the tunnel at any distance.
    With depth they are drawn under `portVisual` bit 6 (`docs/RENDER_PLAN.md:323-324`).

## Quality, maturity and risks
- **Strengths:**
  - Every hunk explains why, with the arena and the issue number.
  - Fallbacks degrade to PS1 behaviour (no D32F means depth 0).
  - Test switches exist: `TM2PC_FLIP_3D`, `TM2PC_TEST_UNIFORM_FAIL`, `PSYZ_VRAM_KEY`; in `gpu.c`, `TM2PC_DEPTH`,
    `TM2PC_DEPTH_LOG` and `TM2PC_OLD_BIAS`.
  - Performance lessons are recorded (psyz-25:21, psyz-26:7-10).
- **Latent bank-layer overflow (*inferred*):** psyz-21 allows layers up to 39, but the vertex shader reads only 5 bank
  bits ((tex >> 9) & 31) and treats bit 14 as dither (decoded psyz-24:272-601). A 32nd or later distinct bank would
  sample the wrong layer, with dither on. This is reachable only with more than 31 distinct bank numbers in a session
  (16 cars plus 4 car-select banks normally stay below).
- **D3D12 fallbacks:** sdl-01 and sdl-02 restart descriptors and uniforms "from their start", so earlier draws in that
  command buffer may show the newer data (sdl-01:19-20, sdl-02:57-58). This means glitches instead of crashes.
- **Memory:** the depth texture is VRAM-sized at internal scale: 32 MiB at 4x and 128 MiB at 8x, D32 (*inferred* from
  psyz-20:258-272).
- **Overlay:** pure black cannot be drawn in blended rectangles (`options.c:17636-17637`). Linear filtering with
  straight alpha can leave dark fringes (*inferred*); for words this helps legibility.
- **Patch fragility:** the stack depends on order, and the shader blobs must be regenerated with external tools (only
  `glslangValidator` is visible; psyz-30:267-272). There is no sign yet that the patches went upstream.
- **Gaps:** no CRT or scanline look anywhere in the source. The GL backend lacks most features.

## Relevance to the TM2 PC mod
- **D11 car flicker (technique-port; knowledge):**
  - The cause is shown above: deepest-corner slots about 25 per car.
  - Three portable fixes, cheapest first:
    1. Finer slots for car meshes. OpenTM2 lowers the per-entry shift by 2 in car select (`precise.c:17-22`). Find the
       PC exe's emitter shift and clamp to the OT size.
    2. A car-only z-buffer: z test and write enabled only while car polygons are submitted, cleared per view. This is
       OpenTM2's per-polygon depth modes (0/1/2) in one painter-ordered pass, applied narrowly. D3D render states can
       change between draw calls. This is *suggested*, not done by OpenTM2.
    3. Full depth with OpenTM2's recipe:
       - reversed 1/w with ties to the later polygon;
       - opaque test and write, see-through test only;
       - no depth for HUD and sky;
       - a slot bias of 0.25 per slot plus the push rules;
       - re-planed 1/w after any vertex nudge;
       - near-plane z at 1/64.
  - Effort M (1), M (2), L-XL (3).
- **N8 smoke:** PSY-Z shows that B-F needs reverse-subtract blending and a second pass for opaque texels. Fixed-function
  D3D of 1997 may lack reverse subtract. A plausible "darker, see-through" stand-in is multiplicative B x (1-F)
  (SRC ZERO, DEST INVSRCCOLOR) or B/2+F/2 with dark texels. First establish which abr the PS1 smoke uses; it is not
  recorded in OpenTM2 (open question). Knowledge plus technique.
- **N7/N9/N10 glow, trails, car fire:**
  - Additive modes (abr 1, abr 3) must never write depth if the mod adds depth.
  - Bigger glow sprites should be tested half their size nearer (`gpu.c:201-213`), or they clip into walls.
  - The equations give exact parity targets for the PC renderer. Knowledge.
- **N1 TEXT:** for a letter edge, `dark_edge`'s near-black dilation is the reference. On the game's own font path, draw
  the text 4 or 8 times offset by 1 px in near-black before the coloured pass.
  - Dim by half: a full-screen black tile with abr 0 gives exactly B/2, which is psyz-31's effect with the game's own
    primitives.
  - CRT: OpenTM2 has nothing to reuse.
- **D2 and N6 colour:** PS1 modulation semantics (0x80 neutral, up to 2x) tell the PC 2D path what "honouring vertex
  colour" must mean. The same applies to tinting walls and road with lamp colours (knowledge).
- **D1 seam:** a +-1-texel UV offset applied by orientation, and missing UV clamping (note 04's patch 12 `uvBounds`),
  are two causes to test for the tunnel-road line (knowledge, low confidence).
- **F4 and F3 freezes (hypothesis):** OpenTM2 hit driver resource exhaustion specifically at the farthest draw distance
  and in long battles (psyz-26:7-10, psyz-27:54-55, sdl-01, sdl-02). For the far-camera freeze online, measure draw
  calls and state changes against frame time before suspecting DirectPlay (knowledge, low confidence).
- **D3 and the built DESKTOP modes:** psyz-29's rules fit the mod's widescreen and letterbox scaling: integer nearest,
  sharp bilinear, and 2:1 pre-halving (technique, S-M).
- **D9/F6/N16 car slots:** TM2's VRAM cannot hold many car types or two copies of a type. OpenTM2 needed per-car
  texture banks. Expect the same budget question in the PC exe's texture memory when adding car slots (knowledge).
- **Test kits (tooling):** fault injection and timed input by environment switch (`TM2PC_TEST_UNIFORM_FAIL`,
  `TM2PC_TEST_ESCAPE_AT`, `TM2PC_TEST_QUIT_AT`; `gpu_psyz.c:123-137`) fits the PowerShell game tests.
- **Adopt or contribute:** sdl-01 and sdl-02 are generic SDL fixes, worth upstreaming by OpenTM2. They do not bear on
  the PC mod.

## Open questions
1. Which abr mode does PS1 TM2 use for smoke, fire, napalm and missile trails, and what did the 1997 PC exe map each to?
   This can be traced with OpenTM2's `TM2PC_POLY_TRACE` and `TM2PC_OT_LOG` (`gpu.c:247-251`, `:722`) on an owned disc.
2. Does the PC exe keep the 4096-entry OT, deepest-corner slots and the per-mesh shift? Where is its model emitter?
3. Does the PC exe create a Direct3D z-buffer, or fill TLVERTEX `sz`/`rhw`, so that depth (or a car-only depth) is
   possible?
4. Does the PC 2D path bypass vertex colour in the way PS1's "raw texture" bit does (D2)?
5. Will a session ever hand out more than 31 bank layers (Gun Game spares)? This is an OpenTM2-internal risk.
6. Will OpenTM2 upstream these patches to PSY-Z or SDL?

## Task checklist for a future session
- [ ] Rosetta: find the PC exe's model emitter and OT. Confirm the slot rule (deepest SZ >> shift) and the OT size
  (4096?).
- [ ] Record the car-flicker cases in the PC mod (car select and in match) and classify them as same-slot swaps.
- [ ] Prototype fix 1: lower the car meshes' shift by 2 with an OT clamp, behind a DEBUG menu switch. Test with the
  PowerShell kit (screens per frame).
- [ ] Check whether the PC exe's D3D path creates a z-buffer and what it writes to `sz`/`rhw`. Write up the feasibility
  of fix 2 (car-only z) and fix 3.
- [ ] If fix 2 is feasible, implement it: z on for car polygons only (test and write if opaque, test only if
  semi-transparent), clear per view, ties to later (LESSEQUAL or GREATEREQUAL by convention).
- [ ] N8: identify the PS1 smoke abr (decomp or traces). Read how the PC exe sets blend states for smoke. Try
  multiplicative darkening and B/2+F/2 with dark texels side by side.
- [ ] N7: if depth lands, never write depth for additive effects. Apply the half-size-nearer rule to glow sprites.
- [ ] N1: implement a near-black 1 px letter edge (offset passes) for HUD text. Use a black abr-0 tile for "dim by half"
  under menus.
- [ ] D2/N6: check the PC 2D text path against PS1 modulation (0x80 neutral). Patch it to multiply by vertex colour.
- [ ] F4: log draw calls, state changes and frame time at the far camera online, and compare them with the freeze.
- [ ] Display modes: apply psyz-29's scaling rules to the DESKTOP and letterbox window modes; check text sharpness.
- [ ] Add environment or INI fault-injection and timed-key switches to the test kit, after OpenTM2's `TM2PC_TEST_*`.
