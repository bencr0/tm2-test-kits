# Pilot 07: draw order, car flicker, near polygons and depth in the 1997 PC exe

**Verdict: the PC exe keeps the PlayStation's draw order almost unchanged, so the car-flicker cause carries over
exactly. The near-polygon cutting does not carry over, and the Direct3D path already has real per-vertex depth that
is never used.** The PC sorts every polygon into one of 4096 ordering-table slots. There are two tables, but a
battle uses only the first; only the front-end scene loop alternates between them. The slot comes from the polygon's
deepest view-space z, after the mesh entry's shift (`+0x10` of a 32-byte entry), through the same piecewise slot
formula that OpenTM2 documents, constant for constant (`0x48F798`). The Direct3D path draws the table from slot 4095
down to slot 0 (painter's order). Inside one slot, the last primitive added is drawn first. So two car parts whose
deepest corners fall into the same slot swap order as the car turns, which is the PS1's car flicker (D11). The PC
does not cut near polygons at screen-space midpoints. It drops a polygon whose largest z is 1.0 or less, and clips
the rest in 3D, in floating point, against a near plane at z = 0.1, four side planes and an optional far plane
(`0x48F59C`). So the tunnel seam (D1) is not a T-junction made by near cutting, but near holes are still possible.
Each Direct3D vertex gets `sz` = view z and `rhw` = 1/z (`0x491511`, `0x49156A`), but no Z-buffer surface is ever
created, and the Z render states are set to off (`ZENABLE` 0, `ZWRITEENABLE` 0, `ZFUNC` 4). The PS1 caps were not
found in the PC exe: no 280-entry limit, no 0x17CF0-byte buffer and no 4800 far value. The PC has its own far plane,
set by the graphics options to 300, 500 or 65536, and a texture distance of 5000, 7500 or 10000.

This was a desk check made on 2026-12-06, the seventh Rosetta pilot. The exe was disassembled, never run, and nothing
was patched. The in-game checks are listed under [Next steps](#next-steps).

## What was examined

| Item | Value |
|---|---|
| File | the x97n test-kit exe, `TM2_V148x97n_windowed.exe` (MD5 `c4128b3ae5cd3172788f9174036a1f13`) |
| Build | Watcom sections `BEGTEXT` (code, `0x410000`), `DGROUP` (data, `0x4E0000`), `.bss` (`0x4F0000`); the mod's sections `.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code` `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000`. The only DirectDraw or Direct3D import is `DDRAW.dll!DirectDrawCreate` (the other DirectX imports are `DSOUND.dll!DirectSoundCreate`, `DINPUT.dll!DirectInputCreateA` and `DPLAYX.dll` ordinals 1 and 2); Direct3D is reached through `QueryInterface` |
| Code read | The renderer layer `0x4B3000`-`0x4B7FFF` (DirectDraw, Direct3D, render states, the table walk and the primitive dispatcher); the libgpu-like wrappers `0x496300`-`0x4968FF`; the model emitter `0x48E9B8`-`0x48F59B` with its helpers `0x48C62C`, `0x48C890`, `0x48F59C`, `0x48F798` and the Direct3D emit `0x491018`; the front-end scene loop `0x46A5FC` and its view draw `0x46A4F8`; the match loop's draw (`0x46C6FC`) and the mod's draw routines it calls (`0x12A6400`, `0xE13A20`, `0xE19C60`, `0xE19500`); the table set-up `0x46CBFC`; the graphics-option handlers from `0x46B9A2` |
| Method | Static only, with Python, `pefile` and `capstone`: a linear disassembly of `BEGTEXT` and of the mod's code sections, direct-call cross-references, the DirectX interface IDs and their code references, and a list of every COM call `call [reg + offset]` with the values pushed before it. The scripts are in [`tools/`](tools/) (`draw_*.py`) |
| OpenTM2 v1.1.11 (MIT licence), read as data | `src/vplus/precise.c:1-9,14,17-21,66-79` (near pass, slot of a polygon, finer slots); `src/runtime/gpu.c:322-324,336-337,392` (depth test, slot-to-distance, slot bias); `src/vplus/interp.c:473,655` (ClearOTagR, DrawOTag); `src/vplus/hud_styles.c:645-657` (OpenTM2's own depth-to-slot helper for the hill); `src/vplus/port_config.c:178-186` (the game's four tables); `docs/RENDER_PLAN.md:42-54` (far, caps, GTE limits, fog), `:61-63` (near polygons), `:118,143` (far steps, mapping range), `:298-315` (the depth buffer). The TM2-Decomp itself was not attached |
| Searched for | `cmp` against 70 (`0x46`) and 20 (`0x14`) and the floats 70.0 and 20.0 in `0x488000`-`0x4967FF`; the caps 280 (`0x118`), 198/200 (`0xC6`/`0xC8`) and `0x17CF0`; 4800 (`0x12C0`) and 500 (`0x1F4`) as far values; `DDSCAPS_ZBUFFER` (`0x20000`) and `DDSD_ZBUFFERBITDEPTH` (`0x40`); every reader and writer of the Z-state globals; every `SetRenderState` state id in the stock and mod code; the callers and stored pointers of the quad `0x4B64D0` and of the table setter `0x46CBAC`; every `call`/`jmp` into the mod's sections in `0x488000`-`0x4968FF` and `0x4B3000`-`0x4B7FFF` |

## Findings

| Id | PS1 fact (OpenTM2 source) | PC exe location | Evidence summary | Confidence |
|---|---|---|---|---|
| F1 | The PS1 draws through the GPU's ordering table: ClearOTagR of 4096 slots, DrawOTag from the last slot (`src/vplus/interp.c:473,655`) | Direct3D layer `0x4B3000`-`0x4B7FFF`; renderer flag `0xC85008` | HAL device IID `0x4E5594` copied at `0x4B3F4E`; `IDirect3D2` from `QueryInterface` at `0x4B5C8F`; `CreateDevice` at `0x4B5E1C`; the flag is set to 1 at `0x4B3F8D` and read by `0x4B5F60` and `0x4958AC` | high |
| F2 | The PS1 has no depth buffer; OpenTM2 adds a D32 1/w buffer (`docs/RENDER_PLAN.md:298-303`) | Z states `0xC84F94` (`ZENABLE`), `0xC84F98` (`ZWRITEENABLE`), `0xC84F9C` (`ZFUNC`) | Set once at `0x4B5C34`-`0x4B5C40` to 0, 0 and 4, and sent at `0x4B6015`-`0x4B6048` (`push 7`/`0xe`/`0x17; call [edx+0x5c]`); no other reference in stock or mod code | high |
| F3 | (as F2) | Surface wrapper `0x4B4828`; viewport set-up `0x4B5E50`-`0x4B5ECA` | The wrapper sets `dwFlags` 1 or 7 (plus `0x20`), never `0x40`; its 9 callers ask for caps `0x800`, `0x4218`, `0x218`, `0x200` and the mod's `0x800`/`0x2800`/`0x6000`, never `0x20000`. The viewport has `dvMinZ` 0, `dvMaxZ` 1.0 | high |
| F4 | The game's four ordering tables of `0x4000` bytes at `0x801E5A8C` (`src/vplus/port_config.c:178-186`); 4096 slots (`interp.c:473`) | Table structs A `0x510E70` and B `0x518E80` (`0x8010` bytes each); heads `0x58291C` and `0x58691C`; current table `0x4E7C68` | `+0` heads pointer (4096 x 4 bytes), `+0x4004` tails (inline), `+0x8004` packet start, `+0x8008` cursor, `+0x800C` end (`0x46CBFC`). A battle always uses A: the match loop sets `[0x4E7C68]` = A at `0x46C722` and on every pass at `0x46C831`, and the setter that could pick B (`0x46CBAC`) has no caller. The per-frame A/B swap (`0x46A66D`-`0x46A69A`) is only in the front-end scene loop | high (layout; a battle uses only A) |
| F5 | ClearOTagR links each slot to the one below and ends at 0 (`interp.c:473`) | ClearOTagR `0x496718`; forward ClearOTag `0x496774`; chooser `0x4966D8`; addPrim `0x4966CC` (LIFO), `0x496680` (by mode) | `mov [edx+esi], edi` (slot i points to slot i-1), slot 0 = 0, and tails written for every slot; addPrim `mov ebx,[eax]; mov [edx],ebx; mov [eax],edx` puts the new primitive at the head | high |
| F6 | DrawOTag starts at `OT + 4095*4` (`interp.c:655`): far slots first | DrawOTag `0x49681C`; Direct3D walk `0x4B6780` (entry hooked by the mod: `jmp 0x12C2000`) | `mov esi, 0xfff; lea ecx, [edx+0x3ff8]` and the displaced `lea ebx, [edx+0x3ffc]`: slot 4095 down to 0, each slot's list from its head (last added first). The software walk goes slot 0 up to 4094 | high (Direct3D); medium (software) |
| F7 | The emitter `800CDC54` takes 32-byte mesh entries with the shift at `+0x10` (`src/vplus/precise.c:17-19`); `a1` = entries, `a2` = count (`precise.c:66-72`) | Emitter `0x48E9B8` (wrapper `0x48E9A8`; callers `0x4A1046`, `0x4A118B`) | `EAX` = table, `EDX` = entries, `EBX` = count, `ECX` = matrices; `add edi, 0x20` per entry (`0x48F571`); `mov eax, [eax+0x10]` then `1 << shift` and `fld1; fdivrp` give 2^-shift (`0x48EB46`); x, y and z are multiplied by it (`0x48F059`) | high |
| F8 | The slot is the polygon's deepest SZ >> its entry's shift (`precise.c:18`) | Depth key `0x9F7D58`, written at `0x48F2DE`-`0x48F2EA` | The largest z of the clipped polygon (`fld [edx+8]; fcomp [0x9f7d1c]`), stored with `fistp` (current x87 rounding). Overrides: a fixed key per mesh (mesh header word `+0x1A` & `0x7FF8`; key from bits 19-30 of its dword `+0x18`) and a per-object depth `[[entry+0x14]]`; both set `0x9F7D48` = 1 | high |
| F9 | Slot = z below 1024; then `(z-1024)>>2 + 1024`, `(z-4096)>>3 + 1792`, `(z-16384)>>5 + 3328`; at most 4094; good to about 40,959 units (`docs/RENDER_PLAN.md:50-51`; the inverse in `src/runtime/gpu.c:336-337`; the same formula in OpenTM2's own hill helper, `src/vplus/hud_styles.c:653-656`) | Slot function `0x48F798` | The same bands and offsets (`0x400`, `0x1000`, `0x4000`; `sar 2`/`3`/`5`; `+0x400`, `+0x700`, `+0xD00`), clamp `0xFFE`. Keys below 1024 get a per-primitive bias `[0x9F7D50]`; fixed keys are clamped to 1..4094 | high |
| F10 | (as F8 and F9) | Direct3D slot insert `0x491656`-`0x491677`; 6 callers of `0x48F798` | `mov eax, [0x9f7d58]; call 0x48f798; lea edx, [eax*4]; ... add eax, edx; call 0x4966cc` | high |
| F11 | Polygons nearer than 70 (20 in split screen) go to `renderNearPolys`, which cuts them at screen-space midpoints from integer coordinates (`src/vplus/precise.c:3-5`, `docs/RENDER_PLAN.md:61-63`) | Clipper `0x48F59C`, called at `0x48F12C`-`0x48F21B` | Sutherland-Hodgman in 3D floats: near z >= 0.1 (vertex `+0x28` = `0x3dcccccd`), x and y within z, far z <= `[0x4E82B4]` when `[0x9F7CFC]` is set; a polygon whose largest z is 1.0 or less is dropped (`0x48F0FF`) | high |
| F12 | The GTE writes integer screen coordinates; SZ saturates at 65535 (`docs/RENDER_PLAN.md:52-53,57-59`) | Projection `0x48C890` | `fld [eax+8]; fld1; fdivrp` = 1/z stored at `+0x30`; sx = x * `[0x9F7818]` * (1/z) + `[0x9F7810]`, sy likewise with `0x9F781C`/`0x9F7814`; z = 0 is replaced by 1.0 | high |
| F13 | OpenTM2 keeps float depth per vertex for its depth buffer (`docs/RENDER_PLAN.md:298-303`) | Direct3D vertex fill `0x4914FA`-`0x49162F`; DrawPrimitive `0x4B6968` | 32-byte D3DTLVERTEX: `sx`, `sy`, `sz` = the vertex's scaled view z (`fld [edi+8]; fstp [ecx+8]`), `rhw` = 1/z (`mov ebp,[edi+0x30]; mov [ecx+0xc],ebp`), colour, `tu`, `tv`; drawn as `D3DPT_TRIANGLEFAN` (6) of `D3DVT_TLVERTEX` (3) | high |
| F14 | The sky and backdrops (slots 4090-4095) and polygons without float depth are drawn in order, without the depth test (`src/runtime/gpu.c:322-324`, `docs/RENDER_PLAN.md:300-302`) | Dispatcher `0x4B67D0`: code `0x20` and the other 2D codes | Code `0x20` (flat triangle) writes `sz` 0.1 (`mov esi, 0x3dcccccd`) and `rhw` 10.0 (`mov edx, 0x41200000`) for every vertex; codes `0x24`, `0x28`, `0x2C`, `0x40`, `0x50`, `0x74`, `0x7C` and `0xC0` use the same two values; each code has its own DrawPrimitive call. (The quad `0x4B64D0` is unreferenced and draws outside the table.) | high |
| F15 | Each view has its own 3D table; "the HUDs have their own" (`src/vplus/port_config.c:178-180`) | Front-end view draw `0x46A4F8` (only caller `0x46A6C8`, in the front-end scene loop `0x46A5FC`); the match loop's draw `0x46C92A`-`0x46C9B1` | Front end: one BeginScene (`0x49632C`) and EndScene (`0x49635C`); the table is cleared (`edx = 0x1000`), two renderable lists are emitted into it, then one DrawOTag (`0x46A5DC`); if `[view+0xF8C]` is set, the first list is drawn and the table cleared before the second. Match: the loop does not use `0x46A4F8`; it draws table A through the mod (`0x46C9B1` -> `0x12A6400` -> `0xE13A20` -> `0xE19C60` -> DrawOTag; software `0x46C980` -> `0xE19500`), and the mod adds a second clear-emit-draw pass for its second view | medium (where the HUD goes is open) |
| F16 | Far = 4800 world units, the mirror's far = 500; there is no fog (`docs/RENDER_PLAN.md:42-44,54`) | Far `0x4E82B4` (set by `0x48E97C`); texture flag `0x4E82B8` and distance `0x4E82BC` | The graphics options set far 300, 500 or 65536 with texture distance 5000, 7500 or 10000 (flag 1, 1, 0); the far value goes into every vertex (`+0x2C`) for the far plane; DGROUP holds 5000.0 before any option is chosen | medium |
| F17 | One 0x17CF0-byte packet buffer per frame; 280 mesh entries per view; 198/200 matrix slots (`docs/RENDER_PLAN.md:49-50`) | Mod hooks in `0x46CBFC` (`0x46CC01` -> `0xE11200` and three more) | The mod allocates 32 MB, 16 MB per table; its fallback restores `0x520E9C` and `0x551BDC` with `0x30CF0` bytes each (the stock buffers, inferred). The emitters never read the end pointer `+0x800C` | medium |

### F1. The Direct3D renderer and its flag

```
004b3f4e  mov esi, 0x4e5594        ; IID_IDirect3DHALDevice
004b3f53  lea edi, [ebp + 0x34]    ; the device GUID in the renderer context
004b3f60  movsd ...                ; (copy of 16 bytes)
004b3f83  cmp ebx, 1
004b3f8d  mov dword ptr [0xc85008], ebx ; "Direct3D in use" = 1
004b5c8f  push 0x4e5564            ; IID_IDirect3D2
004b5c9d  call dword ptr [edx]     ; IDirectDraw2::QueryInterface
004b5e1c  call dword ptr [ebx + 0x20]   ; IDirect3D2::CreateDevice(&guid, surface, &device)
004b5f60  mov eax, dword ptr [0xc85008] ; the getter
```

- **Why it matters.** Every draw decision below branches on this flag. `0x4958AC` returns it as a bool, and
  DrawOTag, DrawPrim, ClearOTag and addPrim test it. Other writers: `0x4B42E1`, `0x4B42EE`, `0x4B5F68`, `0x4B5F84`;
  the mod saves it, clears it and restores it around one call (`0xE13EA5`, `0xE13EAB`, `0xE13ECC`) and tests it in
  16 places.
- **Only the HAL device.** The interface-ID scan (`tools/draw_dxguids.py`) finds code references only to
  `IDirectDraw2`, `IDirectDrawSurface2`, `IDirect3D2`, `IDirect3DHALDevice` and the two texture IDs. The RGB, ramp
  and MMX software devices are never asked for. The software renderer is the game's own (F6).
- **The context.** The renderer object is at `0xC84840`. The device pointer is at context `+0x28`, the viewport at
  `+0x2C`.

### F2. The Z states are set to off

```
004b5c03  mov ebp, 4
004b5c10  xor esi, esi
004b5c34  mov dword ptr [0xc84f94], esi    ; ZENABLE default = 0
004b5c3a  mov dword ptr [0xc84f98], esi    ; ZWRITEENABLE default = 0
004b5c40  mov dword ptr [0xc84f9c], ebp    ; ZFUNC default = 4 (D3DCMP_LESSEQUAL)
...
004b6015  mov edi, dword ptr [0xc84f94]
004b601b  push edi
004b601f  push 7                            ; D3DRENDERSTATE_ZENABLE
004b6024  call dword ptr [edx + 0x5c]       ; IDirect3DDevice2::SetRenderState
004b6027  mov ebp, dword ptr [0xc84f98]
004b6031  push 0xe                          ; D3DRENDERSTATE_ZWRITEENABLE
004b6036  call dword ptr [edx + 0x5c]
004b6039  mov ecx, dword ptr [0xc84f9c]
004b6043  push 0x17                         ; D3DRENDERSTATE_ZFUNC
004b6048  call dword ptr [edx + 0x5c]
```

- **Why it matches.** The state ids are the DirectX 5 enum values (`ZENABLE` 7, `ZWRITEENABLE` 14, `ZFUNC` 23). The
  defaults come from the init `0x4B5BF0`, which first clears the `0x6C`-byte block at `0xC84F74`.
- **Nothing turns them on.** The three writes in the init and the three reads in the sender are the only references
  to `0xC84F94`, `0xC84F98` and `0xC84F9C`: a raw byte search of the whole file finds each address exactly twice, with
  no hit in the mod's sections. (The block's first dword, `[0xC84F74]`, is the `SHADEMODE` value, sent with state 9 at
  `0x4B5FF1`-`0x4B6000`, and has 29 direct accesses; only its address immediate, `0x4B5BFC` for the clear, is unique.)
- **The other states** sent by the same function `0x4B5FC8`: `SHADEMODE`, `TEXTUREPERSPECTIVE`, `FILLMODE`,
  `DITHERENABLE`, `SPECULARENABLE`, `ANTIALIAS`, `CULLMODE` = 1 (none), `TEXTUREMAG`/`TEXTUREMIN`,
  `TEXTUREMAPBLEND`, `BLENDENABLE` and `COLORKEYENABLE` (the last one patched by the mod at `0x4B60E8`).
  `FOGENABLE` is never set anywhere, in the stock or the mod code (`tools/draw_vtcalls.py`).

### F3. No Z-buffer surface is created

```
004b4828  ...sub esp, 0x6c                  ; a DDSURFACEDESC on the stack
004b4865  mov dword ptr [esp + 4], 1        ; dwFlags = DDSD_CAPS
004b486f  mov ebx, 7                        ;   or DDSD_CAPS | DDSD_HEIGHT | DDSD_WIDTH
004b4880  call 0xe1a330                     ; the mod's hook
004b488a  or byte ptr [esp + 4], 0x20       ;   plus DDSD_BACKBUFFERCOUNT
004b489d  call dword ptr [esi + 0x18]       ; IDirectDraw2::CreateSurface
...
004b491f  or ax, 0x4218                     ; caller: PRIMARY | FLIP | COMPLEX | VIDEOMEMORY (3DDEVICE 0x2000
                                            ;   is already in AX when [0xC85008] is set, 0x4B4916)
004b5e7a  mov eax, 0xbf800000               ; viewport dvClipX = -1.0
004b5ea1  mov ecx, 0x3f800000
004b5ea7  mov dword ptr [esp + 0x28], edi   ; dvMinZ = 0
004b5eab  mov dword ptr [esp + 0x2c], ecx   ; dvMaxZ = 1.0
004b5eb9  call dword ptr [ebx + 0x44]       ; IDirect3DViewport2::SetViewport2
```

- **Why it matters.** A depth test needs a Z surface attached to the render target. The render-target surfaces are
  made by this wrapper. It never sets `DDSD_ZBUFFERBITDEPTH` (`0x40`), and its 9 callers pass the caps `0x800` (system
  memory, 4 sites), `0x4218`/`0x218` (the flipping primary), `0x200` (the windowed primary), each primary with
  `0x2000` (`3DDEVICE`) added when the Direct3D flag `0xC85008` is set, and, for the windowed back buffer, a value
  from the mod's `0xE1A500`: `0x800`, `0x2800` or `0x6000`. None has `DDSCAPS_ZBUFFER` (`0x20000`).
- **Other surfaces.** The mod's hook in the wrapper (`0xE1A330`, called at `0x4B4880`) only adds, for 16-bit surfaces
  other than the primary, an RGB565 pixel format (`DDSD_PIXELFORMAT` `0x1000`) and the off-screen caps `0x40`. The
  texture loader calls `CreateSurface` itself (`0x4C01BC` with caps `0x1800`, `0x4C01FD` with caps `0x4005000`), and
  the mod's own `CreateSurface` (`0x12A851C`) makes textures (flags `0x1007`, caps `0x1800`). None has a Z cap.
- **Searched.** The only `0x20000` immediate in the stock code is an unrelated compare in the emitter
  (`0x48EC21`). The only one in the mod's code is the size of a 128 KB colour table (`0x12C9EA6`, a 65536-entry
  16-bit colour lookup). The two `+0x18` calls after `CreateDevice` (`0x4B5E37`, `0x4B5E4B`) are `CreateViewport`
  and `AddViewport`.

### F4. Two ordering tables of 4096 slots; a battle uses only table A

```
0046cc0b  mov ecx, 0x58291c                 ; heads of table A (16 KB)
0046cc10  mov esi, 0x58691c                 ; heads of table B (16 KB)
0046cc1a  mov dword ptr [0x518e74], edx     ; A +0x8004 = packet start (from the mod's 0xE11200)
0046cc20  mov dword ptr [0x520e84], ebx     ; B +0x8004
0046cc26  mov dword ptr [0x510e70], ecx     ; A +0 = heads
0046cc32  mov dword ptr [0x518e80], esi     ; B +0 = heads
0046cc38  mov dword ptr [0x518e7c], eax     ; A +0x800C = packet end
0046cc43  mov dword ptr [0x4e7c68], edi     ; current table = A (edi = 0x510E70)
...
0046c706  mov ebx, 0x510e70                 ; the match loop 0x46C6FC:
0046c722  mov dword ptr [0x4e7c68], ebx     ;   current table = A
0046c77a  mov ebp, 0x510e70                 ;   (set once; the loop jumps back to 0x46C77F)
0046c820  mov eax, dword ptr [0x518e74]     ;   every pass: A's packet start ...
0046c82a  mov dword ptr [0x518e78], eax     ;   ... becomes A's cursor
0046c831  mov dword ptr [0x4e7c68], ebp     ;   current table = A again
0046c837  call 0x4966d8                     ;   clear it (edx = 0x1000)
...
0046cbac  test eax, eax                     ; the only code that could select B: no caller, no pointer
0046cbb0  mov eax, 0x518e80
0046cbbc  mov dword ptr [0x4e7c68], eax
...
0046a668  mov eax, dword ptr [ecx + 4]      ; the front-end scene loop 0x46A5FC (ecx = object 0x50FAD8)
0046a66b  mov edx, dword ptr [ecx]          ;   [obj+0] = A
0046a66d  cmp eax, edx                      ;   is [obj+4] A?
0046a671  lea eax, [edx + 0x8010]           ;     then B
0046a679  mov eax, edx                      ;     else A
0046a67b  mov dword ptr [ecx + 4], eax      ;   (the same for [obj+0xC] at 0x46A67E-0x46A69A)
```

- **Why it matches.** OpenTM2's PS1 tables are `0x4000` bytes, 4096 slots of 4 bytes (`port_config.c:178-186`,
  `interp.c:473`). The PC heads arrays are the same size. The PS1 game has four such tables; the PC has two.
- **A battle uses only table A.** The match loop `0x46C6FC` sets `[0x4E7C68]` to A at `0x46C722` and again on every
  pass at `0x46C831`. Nothing ever points `[0x4E7C68]` at B: its only other writers are the table set-up (`0x46CC43`,
  A) and the setter `0x46CBAC`, which has no caller and no stored pointer in this build (nor have the two tests of
  the current table against A, `0x46CBC4` and `0x46CBD8`). The mod only reads `[0x4E7C68]`.
- **The swap is in the front end.** The front-end scene loop `0x46A5FC` (ten callers, all with `mov eax, 0x50fad8`)
  toggles its scene object's `[obj+4]` and `[obj+0xC]` between A and B each frame. The object is set to A at
  `0x469F17`-`0x469F73` (through the getter `0x46CB9C`, `mov eax, 0x510e70`), and `[obj+4]` goes to the view draw
  (`0x46A6C5`, `0x46A6C8`, F15).
- **The struct.** `+0` heads pointer; `+0x4004` the tails array (4096 x 4 bytes, inside the struct, used by the
  software path); `+0x8004` packet start; `+0x8008` packet cursor; `+0x800C` packet end. Total `0x8010` bytes.
- **What follows the heads.** Other data starts right after table B's heads (`0x58A91C`, and `0x58A944` is one of
  the test kit's addresses), so the heads arrays cannot grow in place.

### F5. ClearOTagR and the two addPrim versions

```
00496718  ...                               ; ClearOTagR(table, n)   (n = 0x1000)
0049673c  lea edi, [esi + ecx]              ; &heads[i-1]
0049673f  mov dword ptr [edx + esi], edi    ; heads[i] = &heads[i-1]
0049674b  mov dword ptr [edx + ebx + 0x4004], esi   ; tails[i] = &heads[i]
00496759  mov dword ptr [edx], 0            ; heads[0] = 0
...
004966cc  push ebx                          ; addPrim(slot, packet), Direct3D
004966cd  mov ebx, dword ptr [eax]
004966cf  mov dword ptr [edx], ebx          ; packet->next = slot's old head
004966d1  mov dword ptr [eax], edx          ; slot's head = packet
```

- **Why it matches.** This is the PS1 library's reverse clear: each slot points to the slot below, and slot 0 ends
  the chain. OpenTM2 calls ClearOTagR with 4096 (`interp.c:473`).
- **Which clear.** `0x4966D8` and `0x4966F8` call `0x496718` in Direct3D mode and the forward `0x496774` (slot i
  points to slot i+1) in software mode. Every clear passes `EDX = 0x1000`: through the chooser `0x4966D8` from
  `0x46A547`, `0x46A595` (-> `0x46A5A1`) and `0x46C825`; with ClearOTagR directly on table A from `0x473EE8` ->
  `0x473EF2` and `0x47554B` -> `0x475584`; and in the mod from `0xE1953C` -> `0xE19541` and `0xE19CA6` -> `0xE19CAB`.
- **Which insert.** The Direct3D emit calls the head insert `0x4966CC` directly. `0x496680` picks by mode: head
  insert in Direct3D, tail append through the tails array in software mode.
- **What this means for D11.** With a head insert, the primitives of one slot are drawn in the reverse of the order
  they were added.

### F6. DrawOTag: Direct3D draws slot 4095 first

```
0049681c  ...                               ; DrawOTag(heads)
00496822  call 0x4958ac                     ; Direct3D in use?
0049686f  call 0x496380                     ;   yes: 0x496380 -> 0x4B6780
0049682b  call 0x4961b8                     ;   no: lock, walk slot 0 .. 0xFFE, rasterize 0x4AD874, unlock
00496852  cmp ecx, 0xfff
...
004b6780  jmp 0x12c2000                     ; the mod's hook: pushal; call 0x12C2020; popal; then the
                                            ; displaced push ebx/ecx/esi/ebp; lea ebx, [edx + 0x3ffc]
004b678a  mov esi, 0xfff                    ; 4095 slots to go
004b678f  lea ecx, [edx + 0x3ff8]           ; &heads[4094]: the end marker of slot 4095's list
004b67a3  mov edx, dword ptr [ebx]
004b67a5  cmp ecx, edx                      ; reached the next slot's head? then the slot is done
004b67a9  cmp ebp, edx                      ; reached 0? (ebp = 0) also done
004b67b7  mov ebx, edx                      ; the next packet
004b67bd  mov eax, 0xc84840
004b67c2  call 0x4b67d0                     ; draw it (the primitive dispatcher)
004b6799  mov ebx, ecx                      ; next slot down
004b679b  dec esi
004b679c  sub ecx, 4
```

- **Why it matches.** OpenTM2 starts DrawOTag at `OT + 4095*4` (`interp.c:655`). The PC walk starts at the same
  entry and goes down, so the farthest slot is drawn first and slot 0 (nearest) last.
- **Callers.** DrawOTag `0x49681C` is called by the front-end view draw (`0x46A59A`, `0x46A5DC`, F15), by `0x4963AD`
  (the software branch of the Direct3D wrapper `0x496380`), and in the mod by `0xE19500`, `0xE195BD`, `0xE19C69`
  (`jmp`), `0xE19C77` and `0x12A8C43` (`jmp`). The match loop reaches it only through the mod (Direct3D: `0x46C9B1`
  -> `0x12A6400` -> `0xE13A20` -> `0xE19C60`; software: `0x46C980` -> `0xE19500`), including a second
  clear-emit-draw pass (F15).
- **The software path** walks the forward table from slot 0 (near) up to slot 4094 (far), drawing each slot's list
  in the order the primitives were added. Near-to-far drawing only works if the software rasterizer `0x4AD874` skips
  pixels it has already covered. That was not checked (lead).
- **The mod's hook** at the walk's entry (`0x12C2020`) runs before every Direct3D walk. A change to the walk must keep
  the displaced instructions at `0x12C2007`-`0x12C2011`.

### F7. The model emitter and the entry shift

```
0048e9b8  ...                               ; emitter(EAX = table, EDX = entries, EBX = count, ECX = matrices)
0048eb46  mov eax, dword ptr [eax + 0x10]   ; the entry's shift
0048eb49  mov dword ptr [0x9f7cc0], eax
0048eb4e  mov eax, 1
0048eb53  mov cl, byte ptr [0x9f7cc0]
0048eb59  shl eax, cl                       ; 1 << shift
0048eb5f  fild dword ptr [esp + 0x64]
0048eb63  fld1
0048eb65  fdivrp st(1)                      ; 1 / (1 << shift)
0048eb6d  fstp dword ptr [0x9f7d14]
...
0048f04e  call 0x48c62c                     ; transform a vertex (float 3x3 matrix + offset)
0048f059  fld dword ptr [0x9f7d14]
0048f061  fmul dword ptr [eax]              ; x *= 2^-shift
0048f06d  fmul dword ptr [eax + 4]          ; y *= 2^-shift
0048f079  fmul dword ptr [eax + 8]          ; z *= 2^-shift
...
0048f571  add edi, 0x20                     ; next 32-byte entry
0048f58e  mov dword ptr [edx + 0x8008], eax ; store the packet cursor back in the table
```

- **Why it matches.** OpenTM2 describes the PS1 emitter's entries as 32 bytes with the shift at `+0x10`
  (`precise.c:17-19`), and reads the entries and the count from `a1` and `a2` (`precise.c:66-72`). The PC emitter has
  the same entry size, the same shift field, and takes the entries and the count as its second and third arguments.
- **One difference that matters.** The PS1 shifts only the depth (SZ >> shift). The PC multiplies x, y and z by
  2^-shift before clipping and projecting. The screen position does not change (x/z is the same), but the near plane,
  the far plane, the drop test (F11) and the vertex depth (F13) are all in these scaled units. So lowering an entry's
  shift on the PC, as OpenTM2 does for the car select (`precise.c:66-74`), would also move the clip planes.
- **Other entry fields.** `+0` mesh (vertices `[mesh+4]`, primitives `[mesh+0xC]`), `+0x14` object, `+0x18` matrix
  index (`imul eax, edx, 0x30` at `0x48EB02`).
- **The mod's transform hook.** The mod hooks both exits of the transform `0x48C62C` (`0x48C6B3` -> `0xE10D60`,
  `0x48C73F` -> `0xE10D70`). Both reach `0xE10D00`, which multiplies x by k = `[0x9F780C]` * `[0xE10704]` /
  `[0x9F7808]` when k < 1. This happens before the 2^-shift scale and does not change it, but x is changed before
  the side planes (F11) are applied.

### F8. The depth key is the polygon's deepest z

```
0048f237  mov eax, dword ptr [esp + 0x54]      ; the entry's mesh ([entry+0], stored only at 0x48EADB)
0048f23b  test word ptr [eax + 0x1a], 0x7ff8   ; a fixed depth for the whole mesh?
0048f243  mov eax, dword ptr [eax + 0x18]
0048f246  add eax, eax
0048f248  shr eax, 0x14                        ;   key = bits 19-30 of the mesh's +0x18
0048f250  mov dword ptr [0x9f7d48], 1          ;   "fixed" flag
0048f25f  mov ebx, dword ptr [0x9f7d4c]        ; else the entry ...
0048f265  mov ebx, dword ptr [ebx + 0x14]      ;   ... its object ...
0048f268  mov edx, dword ptr [ebx]             ;   ... its depth: if not 0, that is the key (flag 1)
0048f281  ...max = 0, min = 32768.0
0048f29c  fld dword ptr [edx + 8]              ; each vertex of the clipped polygon
0048f29f  fcomp dword ptr [0x9f7d1c]
0048f2ad  mov dword ptr [0x9f7d1c], eax        ;   keep the largest z
0048f2de  push 0x9f7d58
0048f2e3  fld dword ptr [0x9f7d1c]
0048f2e9  pop eax
0048f2ea  fistp dword ptr [eax]                ; key = largest z, rounded by the current x87 mode
```

- **Why it matches.** OpenTM2: "the emitter's slot is the polygon's deepest SZ >> its mesh entry's shift"
  (`precise.c:18`). The PC key is the largest scaled z, which is z >> shift in floating point.
- **The fixed key is per mesh, not per primitive.** `[esp+0x54]` is the entry's mesh pointer, the one that also
  gives the vertices (`+4`) and the primitives (`+0xC`, `0x48EB0E`-`0x48EB3C`); the primitive pointer is
  `[0x9F7CF4]`. So the test reads the mesh header, and a fixed key applies to every polygon of that mesh. The two
  other emitters make the same test on their mesh pointer (`0x489ED6`, `0x48B24F`).
- **Rounding.** The main emitter rounds with the current FPU mode. The two other emitters (`0x489E9F`-`0x489EC2`,
  `0x48B218`-`0x48B23B`) truncate (helper `0x4979A2` sets the rounding bits) and then `sar eax, cl` by the shift.
- **The flag `0x9F7D48`** is cleared for each primitive (`0x48ECF9`) and makes the slot function treat the key as a
  plain slot number (F9).

### F9. The slot function is OpenTM2's piecewise mapping

```
0048f798  push ebx
0048f799  mov ebx, dword ptr [0x9f7d48]   ; fixed key?
0048f7a5  cmp eax, 0xfff                  ;   then clamp to 1..0xFFE
0048f7c0  cmp eax, 0x400                  ; key < 1024:
0048f7cb  test byte ptr [0xc846d9], 0x20
0048f7d4  mov edx, dword ptr [0x9f7d50]   ;   slot = key + bias (at least 1)
0048f7da  add edx, eax
0048f7e8  cmp eax, 0x1000                 ; key < 4096:
0048f7ef  sub eax, 0x400
0048f7f4  sar eax, 2
0048f7f7  lea edx, [eax + 0x400]          ;   slot = (key - 1024) / 4 + 1024
0048f7ff  cmp eax, 0x4000                 ; key < 16384:
0048f806  sub eax, 0x1000
0048f80b  sar eax, 3
0048f80e  lea edx, [eax + 0x700]          ;   slot = (key - 4096) / 8 + 1792
0048f816  sub eax, 0x4000
0048f81b  sar eax, 5
0048f81e  lea edx, [eax + 0xd00]          ; else slot = (key - 16384) / 32 + 3328
0048f824  cmp edx, 0xfff
0048f830  mov eax, 0xffe                  ; at most 4094
```

- **Why it matches.** OpenTM2's slot-to-distance inverse (`gpu.c:336-337`) uses exactly these constants: 1024,
  4096, 16384; shifts 2, 3, 5; offsets 1024, 1792, 3328. Slot 4094 starts at a key of 40,896, and 40,959 is the end
  of the slot-4095 band, which matches OpenTM2's "the OT mapping in the emitter `800CDC54` reaches about 40,959
  units" (`RENDER_PLAN.md:50-51,143`).
- **One nuance.** OpenTM2's own hill helper repeats the forward formula with the limit 4094 (`hud_styles.c:653-656`),
  but it applies the bands only when OpenTM2's far-distance option is on (`hud_styles.c:654`; line 647 says it works
  "as portFarDistanceFxOtz"). So that helper alone is not evidence of the retail emitter's mapping; `gpu.c:336-337`
  and `RENDER_PLAN.md:50-51` are. The PC applies the bands always.
- **The bias.** For keys below 1024, a signed 6-bit value from the primitive word (`shl edx, 0x13; sar edx, 0x1a` at
  `0x48ED73`) is added, unless bit `0x20` of `0xC846D9` is set. It works like OpenTM2's note that near slots "hold a
  decal's bias of up to 32 slots" (`gpu.c:333`).
- **Slot size.** Below 1024 a slot is one key unit. OpenTM2 says a slot is 8 depth units at the world shift 3, and
  a car takes only about 25 slots (`precise.c:18-19`).

### F10. The slot insert

```
00491656  mov eax, dword ptr [0x9f7d58]   ; the key
00491661  call 0x48f798                   ; -> slot
00491666  lea edx, [eax*4]
0049166d  mov eax, dword ptr [esp + 0x24] ; the table struct
00491671  mov eax, dword ptr [eax]        ; its heads
00491673  add eax, edx                    ; &heads[slot]
00491675  mov edx, ebx                    ; the packet
00491677  call 0x4966cc                   ; head insert (F5)
0049167c  jmp 0x12ab800                   ; the mod's hook (level 8: extra packets)
```

- **Why it matters.** This is the one place where a Direct3D polygon gets its slot. A fix for D11 goes here or into
  `0x4966CC`.
- **The other callers** of `0x48F798` are the software emit paths (`0x48FE48`, `0x49017A`, `0x490224`) and two more
  sites in `0x491018` (`0x491101`, `0x491271`) for line packets (codes `0x40` and `0x50`, inserted at `0x491113` and
  `0x491287`). The mod also hooks `0x4912EF` (-> `0x12AF800`) and `0x4912FB` (-> `0x12A1F94`) in the same function.
- **The mod's hook** at `0x49167C` adds code-`0x82` packets for a list of primitives when the level id
  `[0x624EC7]` is 8. Its purpose was not traced.

### F11. 3D clipping replaces near-polygon cutting

```
0048f0ff  cmp dword ptr [0x9f7d1c], 0x3f800000  ; largest z <= 1.0?
0048f109  jle 0x48f539                          ;   then drop the polygon
0048f12c  push 1
0048f12e  mov ebx, 2                            ; coordinate 2 = z
0048f133  mov ecx, 0xa                          ; coordinate 10 = vertex +0x28 = 0.1
0048f14b  call 0x48f59c                         ; keep z - 0.1 >= 0
0048f16f  xor ecx, ecx                          ; then z - x >= 0 and z + x >= 0,
0048f1ab  mov ecx, 1                            ;      z - y >= 0 and z + y >= 0
0048f1fb  cmp dword ptr [0x9f7cfc], 0           ; far plane on for this object?
0048f206  mov ecx, 2
0048f20b  mov ebx, 0xb                          ;   keep (vertex +0x2C = far) - z >= 0
...
0048f5d4  fld dword ptr [esi]                   ; distance = v[ebx] - v[ecx]  (or + for push -1)
0048f5d6  fsub dword ptr [ebp]
0048f6f0  mov dword ptr [edx + 0x28], 0x3dcccccd ; a new vertex gets near = 0.1
0048f6f7  mov eax, dword ptr [0x4e82b4]          ;   and far = [0x4E82B4]
```

- **Why it is different.** On the PS1, polygons nearer than 70 (20 in split screen) are cut at screen-space midpoints
  from integer coordinates (`precise.c:3-5`, `RENDER_PLAN.md:61-63`). The PC has no such pass. It clips each polygon
  against planes in view space, in floats, before the projection.
- **No cracks from clipping.** The clipper computes a new vertex from the inside vertex of the cut edge (branches
  `0x48F680` and `0x48F6B6`). Two neighbouring polygons share the edge's two vertices, so they get the same new vertex.
  A near clip cannot open a seam between them.
- **Units.** All planes are in the scaled units of F7. The near plane is z = 0.1 scaled units, and every vertex gets
  0.1 at `+0x28` (`0x48EDC0`, `0x48EF67`).

### F12. The projection keeps float depth

```
0048c890  test dword ptr [eax + 8], 0x7fffffff  ; z == 0?
0048c899  mov dword ptr [eax + 8], 0x3f800000   ;   then use 1.0
0048c8a0  fld dword ptr [eax + 8]
0048c8a3  fld1
0048c8a5  fdivrp st(1)                          ; 1/z
0048c8a9  fmul dword ptr [0x9f7818]             ; x * scale x
0048c8b2  fmul dword ptr [0x9f781c]             ; y * scale y
0048c8ba  fstp dword ptr [eax + 0x30]           ; 1/z kept at +0x30
0048c8d7  fstp dword ptr [eax + 0x14]           ; sx = x * sx_scale / z + [0x9F7810]
0048c8da  fstp dword ptr [eax + 0x18]           ; sy = y * sy_scale / z + [0x9F7814]
```

- **Why it matters.** The PS1 GTE produces integer screen coordinates and saturates SZ at 65535
  (`RENDER_PLAN.md:52-53,57-59`). The PC computes screen positions and 1/z in floats, with no saturation, so it has
  neither the wobble nor the GTE's range limit.
- **The centre.** The test kit's desk test already knows `0x9F7800`/`0x9F7804` as half the render size; the
  projection adds `0x9F7810`/`0x9F7814`.

### F13. The Direct3D vertex already carries depth

```
004914fa  mov edx, dword ptr [edi + 0x14]
004914fd  mov dword ptr [ecx], edx               ; sx
00491502  mov edx, dword ptr [edi + 0x18]
00491505  mov dword ptr [ecx + 4], edx           ; sy
00491511  fld dword ptr [edi + 8]
00491514  fstp dword ptr [ecx + 8]               ; sz = scaled view z (0.1 .. far), not 0..1
00491530  fstp dword ptr [ecx + 0x18]            ; tu
0049155a  fstp dword ptr [ecx + 0x1c]            ; tv
0049156a  mov ebp, dword ptr [edi + 0x30]
0049156d  mov dword ptr [ecx + 0xc], ebp         ; rhw = 1/z
00491579  mov dword ptr [ecx + 0x10], 0x3c000000 ; colour for flag-2 polygons; else rgb | 0xFF000000 (or 0x80000000)
0049162f  add ecx, 0x20                          ; next 32-byte D3DTLVERTEX
...
004b6952  ...push 0; push count; push edi+0x14; push 3; push 6
004b6968  call dword ptr [ebx + 0x74]            ; DrawPrimitive(TRIANGLEFAN, TLVERTEX, vertices, n, 0)
```

- **Why it matters.** The layout is the DirectX 5 `D3DTLVERTEX` (sx, sy, sz, rhw, colour, specular, tu, tv). `rhw`
  is a true 1/z, so textures are perspective-correct. `sz` holds the same scaled z that the slot key uses, not a 0..1
  value. With the Z states off (F2), Direct3D ignores it.
- **The packet.** The polygon packet is built at the cursor `[0x9F7D78]`: `+6` vertex count, `+7` code `0x80`
  (`mov byte ptr [eax+7], 0x80` at `0x491313`), `+8` texture id, `+0xC` blend mode, vertices from `+0x14`.
  See-through polygons get `or byte ptr [eax+7], 2`.
- **The dispatcher.** Code `0x80` sets the texture handle from the mod's table (`[eax*8 + 0xE30000]`) and calls
  DrawPrimitive. All DrawPrimitive calls in the renderer layer use vertex type 3, and all use type 6 except three line
  strips (type 3, `D3DPT_LINESTRIP`): `0x4B78EF`, `0x4B79E8` and `0x4B7B17`, for codes `0x40`, `0xC0` and `0x50`. The
  mod's code has one more call of this shape, `call [eax+0x74]` with 4 and 3 pushed at `0x12A9461` (a triangle list,
  if the object is the device); it was not traced.
- **Same units for every mesh.** The key and `sz` are the same value, and the painter's order across meshes only
  works if that value is in common units. So `sz` is as consistent across meshes as the draw order is. OpenTM2 had to
  undo a PS1 "range pass" that leaves far meshes' depths 2^k too near (`RENDER_PLAN.md:313-315`). On the PC the
  2^-shift scale is applied before the divide, so that problem should not arise (inference, to check in game).

### F14. The table's 2D primitives carry a constant depth

```
004b6a05  mov esi, 0x3dcccccd     ; code 0x20 (flat triangle): sz = 0.1 for all 3 vertices
004b6a25  mov edx, 0x41200000     ;                            rhw = 10.0
004b6a79  call dword ptr [edx + 0x74]   ; its own DrawPrimitive(6, 3, vertices, 3, 0)
...
004b64d0  push esi                ; the quad 0x4B64D0: no caller and no stored pointer in this build
004b65ad  call 0x4bf830           ;   memset(vertices, 0, 0x80)
004b65df  mov dword ptr [esp + 0xc], edi   ;   rhw = 1.0 (edi = 0x3f800000; also +0x2C, +0x4C, +0x6C)
004b66c4  fstp dword ptr [esp + 8]         ;   sz = ECX + 0.1
004b66dd  fstp dword ptr [esp + 0x48]      ;   sz = ECX + 0.6 (copied to +0x68 at 0x4B66ED)
004b66e9  fstp dword ptr [esp + 0x28]      ;   sz = ECX + 0.9
004b676d  call dword ptr [ebx + 0x74]      ;   its own DrawPrimitive(6, 3, vertices, 4, 0)
```

- **Why it matters.** Code `0x20` and the other 2D codes of the dispatcher (`0x24`, `0x28`, `0x2C`, `0x40`, `0x50`,
  `0x74`, `0x7C`, `0xC0`) go through the same table as the 3D polygons and write the same `sz` 0.1 and `rhw` 10.0;
  each code has its own DrawPrimitive call (code `0x20` at `0x4B6A79`, code `0x80` at `0x4B6968`). With a depth
  buffer on, they would write wrong depths. OpenTM2 draws its sky, backdrops and polygons without float depth in
  order, without the test (`gpu.c:322-324`, `RENDER_PLAN.md:300-302`). A PC depth buffer needs the same rule: no
  depth test or write for codes other than `0x80`.
- **The quad `0x4B64D0` is not part of this.** It has no direct caller and no pointer to it anywhere in the file
  (raw search), and it draws by itself, outside the table (its own `SetRenderState` calls and DrawPrimitive at
  `0x4B676D`). Traced through the FPU stack, it writes `rhw` 1.0 and `sz` = ECX + 0.1, + 0.9, + 0.6 and + 0.6 (the
  doubles at `0x4E36C9`, `0x4E36D9`, `0x4E36E1`), not 0, for a quad from (EDX + 10, EBX + 10) to (EDX + 310,
  EBX + 310). It does not belong in the depth-buffer rule.

### F15. Who draws the table: the front-end view draw and the match loop

```
0046a53c  call 0x49632c                   ; front-end view draw 0x46A4F8: BeginScene (Direct3D: 0x4B5F94)
0046a541  mov eax, dword ptr [esi + 0x8004]
0046a547  mov edx, 0x1000
0046a54c  mov dword ptr [esi + 0x8008], eax   ; reset the packet cursor
0046a554  call 0x4966d8                   ; clear the table
0046a57d  call dword ptr [ebp + 4]        ; each renderable in list [view+0x74] adds its primitives
0046a58a  cmp dword ptr [edi + 0xf8c], 0  ; split flag:
0046a59a  call 0x49681c                   ;   DrawOTag, then clear again (0x46A5A1)
0046a5ca  call dword ptr [ebp + 4]        ; each renderable in list [view+0xB8]
0046a5dc  call 0x49681c                   ; DrawOTag
0046a5e1  call 0x49635c                   ; EndScene
...
0046c86f  mov eax, dword ptr [0x4e7c68]   ; match loop 0x46C6FC: emit into table A
0046c874  call 0x41321c                   ;   (also 0x45052C, 0x489D20 and the mod's 0x12BDF00 -> 0x4A0E20)
0046c92a  call 0x49632c                   ; BeginScene
0046c979  mov eax, dword ptr [0x4e7c68]   ; software: A ...
0046c980  call 0xe19500                   ;   ... drawn by the mod (DrawOTag at 0xE19500)
0046c9a3  mov eax, dword ptr [0x4e7c68]   ; Direct3D: A ...
0046c9b1  call 0x12a6400                  ;   ... drawn by the mod: 0xE13A20 -> 0xE19C60 -> DrawOTag
...
00e19c7d  cmp dword ptr [0xa03ad8], 0     ; the mod's second pass, if view 1's camera
00e19c8a  cmp dword ptr [0x50c2bc], 0     ;   and its parent object are set:
00e19c9c  mov dword ptr [0x518e78], eax   ;   reset A's cursor
00e19cab  call 0x4966d8                   ;   clear A (edx = 0x1000)
00e19ce7  call 0x41321c                   ;   emit again (also 0x45052C, 0x489D20, 0x4A0E20)
00e19d38  call 0x12a8755                  ;   draw again (-> 0x12A8C17 -> jmp DrawOTag at 0x12A8C43)
```

- **The front end.** `0x46A4F8` has one caller, `0x46A6C8`, in the front-end scene loop `0x46A5FC`, with the scene
  object `0x50FAD8` (F4). Unless the split flag `[view+0xF8C]` is set, both lists are sorted together in one table
  and drawn in one walk.
- **The match.** The match loop `0x46C6FC` does not use `0x46A4F8`. It emits into table A (`0x46C86F`-`0x46C8E8`,
  each call with `EAX = [0x4E7C68]`), opens the scene at `0x46C92A`, and reaches DrawOTag only through the mod. The
  mod then clears table A, emits again and draws again when view 1's camera `[0xA03AD8]` and its parent object
  `[0x50C2BC]` are set. The [players and match rules pilot](08-players-cars-and-match-rules.md) (its F16) ties those
  two to the mod's two-player mode, and before emitting, the pass calls `0x49456C`, `0x4948B4` and `0x492ED4` with
  `EAX = 1` where the first pass uses 0 (`0x46C85F`-`0x46C86A` in the match loop, `0xE13A21`-`0xE13A33` in the
  mod). So it is probably player 2's view (lead). The software path does the same in `0xE19500` (clear at
  `0xE1953C`, second DrawOTag at `0xE195BD`).
- **Why it matters.** On the PS1 the HUDs have their own tables (`port_config.c:178-180`). Which list or emit call
  holds the HUD, and where the PC draws its HUD in a match, was not traced. So this finding shows who draws the table,
  not where the HUD goes.

### F16. The far plane and the texture distance

```
0048e97c  sub esp, 4                      ; set far (EAX = integer)
0048e982  fild dword ptr [esp]
0048e985  fstp dword ptr [0x4e82b4]
...
0046b9de  mov eax, 0x12c                  ; graphics option, first value: far = 300
0046b9e3  call 0x48e97c
0046b9f7  call 0x48e918                   ;   texture flag [0x4E82B8] = 1
0046b9fc  push 0x459c4000                 ;   texture distance [0x4E82BC] = 5000.0
0046ba57  mov eax, 0x1f4                  ; second value: far = 500, flag 1, 7500.0
0046bad8  mov eax, 0x10000                ; third value: far = 65536, flag 0, 10000.0
...
0048ef74  mov edx, dword ptr [0x4e82b4]
0048ef7a  mov dword ptr [eax + 0x2c], edx ; every vertex gets the far value (the far plane, F11)
0048f30c  fld dword ptr [0x9f7d2c]        ; nearest z of the polygon
0048f312  fcomp dword ptr [0x4e82bc]      ; nearer than the texture distance (or flag 0)?
0048f31d  or byte ptr [0xc846d8], 1       ;   then set polygon flag bit 0
```

- **What it is.** The graphics options (menu `0xF` in the test kit) set three values at once. The same three
  value sets appear in five copies of the handler code (`0x46B9DE` to `0x46C645`). DGROUP holds far = 5000.0 before
  any option is chosen.
- **The far plane.** It is applied per object: `0x48EBBD` turns it off (and the colour fade `0x9F7D28`) for one
  special object (possibly the sky; lead); `0x48EBD9` turns it on for the rest.
- **Units are open.** The far value is compared with scaled z (F7). 300 x 16 = 4800 (the PS1 retail far) and
  500 x 16 = 8000 (OpenTM2's far step, `RENDER_PLAN.md:118`); this would fit if scaled z were 1/16 of a PS1 world
  unit, but it is only a coincidence until checked in game (lead).
- **Bit 0 of `0xC846D8` means "textured", in both renderers.** The software emit paths read it (`0x48F9A4`,
  `0x4900A3`), and so does the Direct3D emit (`0x4912A9`: `mov eax, [0xc846d8]; and eax, 1`), which also copies the
  flags word to packet `+4` (`0x491340`-`0x49134D`). The dispatcher binds the texture only when bit 0 is set
  (`0x4B6812`) and otherwise sets `TEXTUREHANDLE` (state 1) to 0 (`0x4B688E`-`0x4B68A2`). So with Direct3D too,
  polygons beyond the texture distance are drawn untextured.

### F17. The packet buffers

```
00e11212  push 0x2000000                  ; the mod: VirtualAlloc 32 MB
00e11219  call dword ptr [0xc90790]
00e11223  mov eax, 0x520e9c               ; on failure: buffer A
00e1122d  mov dword ptr [0xe11fe4], 0x551bdc   ;            buffer B
00e11237  mov dword ptr [0xe11fe8], 0x30cf0    ;            size of each
00e11248  add eax, 0x1000000              ; on success: 16 MB apart,
00e11252  mov dword ptr [0xe11fe8], 0xff0000   ;            0xFF0000 bytes each
```

- **Why it matters.** The fallback keeps the original layout: two static buffers at `0x520E9C` and `0x551BDC`,
  `0x30D40` bytes (200,000) apart, each with its end pointer `0x30CF0` bytes (about 195 KB) after its start, `0x50`
  bytes short of the next. That is about 2.05 times the PS1's `0x17CF0` (`RENDER_PLAN.md:49-50`), which fits the PC's
  32-byte vertices. This is inferred from the mod's fallback (and the stock getter `0x46CBEC`, `mov eax, 0x520e9c`);
  the stock instructions were replaced by the hooks.
- **No end check in the emitters.** No instruction in `0x488000`-`0x4967FF` reads the end pointer `+0x800C`. In the
  stock code only `0x451968` checks it before taking `0x60` bytes (it skips the primitive when full). The mod's
  level-8 code checks it too (`0x12AB89F`: `mov eax, [eax+0x800c]; sub eax, 0x800; cmp [0x9f7cd4], eax`). In the
  stock exe an overflow would write past the buffer. With the mod's 16 MB buffers this is not a practical limit.

## Not found / open

- **No 70/20 near pass.** There is no compare with 70 or 20 and no 70.0 or 20.0 float in the draw code
  (`0x488000`-`0x4967FF`), and no subdivision function was found. The 3D clipper (F11) is the only near handling.
- **No PS1 caps.** No `cmp` with 280 (`0x118`) or 198/200 (`0xC6`/`0xC8`) in the emitter or near its callers
  (`0x4A0000`-`0x4A1FFF`); no `0x17CF0`; no 4800 far value (the `0x12C0` immediates at `0x42979A`, `0x4326E2`,
  `0x4381E2`, `0x454356`, `0x455AE7` are unrelated). 500 occurs too often to identify a mirror far value. The entry
  count comes from the caller in `EBX`; the callers' list sizes were not traced.
- **The units of scaled z.** It depends on the matrices and shifts the walker hands to the emitter. The in-game
  reads below settle it.
- **The software renderer's coverage rule.** It walks near to far (F6). Whether `0x4AD874` skips covered pixels was
  not checked.
- **Table B in a match.** In this build only the front-end scene loop uses table B (F4). The match loop always uses
  A, and the setter `0x46CBAC` that could select B has no caller. Whether a stock 1997 exe calls it was not checked.
- **The HUD's path.** The match loop emits into table A through `0x41321C`, `0x45052C`, `0x489D20` and `0x4A0E20`
  (the last through the mod's `0x12BDF00`) before the mod draws it (F15). Which of them, if any, draws the HUD, and
  whether the HUD is drawn after the table, was not traced.
- **The mod's level-8 packets** (`0x12AB800`) and its walk hook (`0x12C2020`) were not traced beyond their entry.
- **The mod's slot code `0x12A8822`.** It is reached from `0x12A8C3A`, just before the mod's DrawOTag jump at
  `0x12A8C43`. It has its own copy of the slot formula and the `0xFFE` clamp (`0x12A88FC`-`0x12A894C`), reads that
  slot's list from the heads at `[0x4E7C68]` (`0x12A8951`-`0x12A895C`), and tests code-`0x80` packets against a
  screen box. Its purpose was not traced (lead).
- **Packet `+0x10`.** It looks unused in code-`0x80` packets (vertices start at `+0x14`), but this was not proven.
- **A stock 1997 exe was not available.** The mod hooks many sites on the paths this note uses, and each must be
  rechecked there. A scan of a linear disassembly (data bytes skipped) for `call`/`jmp` into the mod's sections finds:
  - 28 in `0x488000`-`0x4968FF`: `0x489B4C`, `0x489EF1`, `0x48A6A0`, `0x48B26A`, `0x48C6B3` and `0x48C73F` (the
    transform, F7), `0x48D39F`, `0x48DBAC`, `0x48EAE9`, `0x48ED41`, `0x48EFBD`, `0x48F2F6`, `0x48F33F`, `0x4912EF`,
    `0x4912FB`, `0x491594`, `0x491621`, `0x491632`, `0x49167C`, `0x491D14`, `0x491D4C`, `0x4931AE`, `0x4936E9`,
    `0x493704`, `0x493C0A`, `0x49437C`, `0x494DC0` (called by the emitter at `0x48EA87`) and `0x495B19`;
  - 13 in `0x4B3000`-`0x4B7FFF`: `0x4B3288`, `0x4B32C8`, `0x4B3FA1`, `0x4B4558`, `0x4B467A`, `0x4B4784`, `0x4B4880`
    and `0x4B4B66` (the surface hooks of F3), `0x4B4E6E`, `0x4B5936`, `0x4B593C`, `0x4B6780` (the walk) and
    `0x4B67D0` (the dispatcher);
  - and also the patched compare at `0x4B60E8` (it reads the mod's `[0xE30004]` for `COLORKEYENABLE`), the table
    set-up hooks `0x46CC01`-`0x46CC3D`, and the match loop's draw calls into the mod (`0x46C980`, `0x46C9B1`).

## What this means for the roadmap

- **D11, car flicker (the exact-sort fix, estimated at about 200 bytes of code and 128 KB of data).**
  - **The cause is confirmed on the PC.** The key is the deepest scaled z (F8), one key unit per slot below 1024
    (F9), and a slot's primitives are drawn newest first (F5, F6). Two car parts whose deepest corners round to the
    same slot swap order as the car turns, as OpenTM2 describes for the PS1 (`precise.c:17-20`).
  - **Option A, finer slots.** A table with 4 times the slots needs: the key times 4 before `fistp` at `0x48F2DE`
    (and in the two other emitters at `0x489EC2` and `0x48B23B`); new bands and clamps in `0x48F798`; `0x4000`
    instead of `0x1000` at every clear site (`0x46A547`, `0x46A595`, `0x46C825`, `0x473EE8`, `0x47554B`, and the
    mod's `0xE1953C` and `0xE19CA6`, F5); the walk's `0xFFF`, `0x3FF8` (`0x4B678A`, `0x4B678F`) and the displaced
    `0x3FFC` in the mod's `0x12C200B`; the software walk's `0xFFF` (`0x496852`); and the mod's own copy of the bands
    and its `0xFFE` clamp (`0x12A88FC`-`0x12A894C`), which indexes the heads it reads from `[0x4E7C68]`. That is
    several dozen constants, some of them in the mod's code, plus the key scaling in three emitters. Most are
    in-place edits, so the new code still fits the 200-byte estimate, but the change touches the mod.
  - **The 128 KB check.** Two tables of 16384 slots need 2 x 64 KB = 128 KB of heads, which matches the estimate.
    But ClearOTagR also writes a tail for every slot inside the struct (`+0x4004`, F5). So either drop the tails in
    Direct3D mode (new clear routine), or add 128 KB more for them. The heads cannot grow in place (F4); they must
    move to new memory, as the mod already did for the packet buffers (F17).
  - **Option B, an exact sort within a slot.** Replace the head insert at `0x491677` with an insert that keeps each
    slot's list in descending depth. The packet already holds every vertex's `sz` (`+0x14 + 0x20*i + 8`), so the
    routine can compute the largest one with no new storage. This needs no new table at all (0 KB). Slot lists are
    short, so the cost is small. It also fixes ties between any two polygons, not only car parts. Packets of other
    codes (lines, code `0x20`, F14) have other layouts and need a rule, such as keeping their insertion order.
  - **Avoid OpenTM2's shift trick on the PC.** Lowering an entry's shift (`precise.c:66-74`) moves the PC's near
    and far planes too (F7). Scale the key instead.
  - **Chain with the mod.** The mod hooks the walk (`0x4B6780`) and the instruction after the insert (`0x49167C`).
    In a match it also clears, re-emits and draws table A itself (F15), and its slot code `0x12A8822` reads slot lists
    with its own copy of the bands ("Not found / open").
- **D1, the tunnel road seam.**
  - **Not a near-cut T-junction on the PC.** The PS1's midpoint cutting does not exist here (F11). The 3D clipper
    gives shared edges identical new vertices.
  - **Near polygons are still dropped, in a smaller zone.** OpenTM2 notes that the PS1 dropped some near polygons,
    which left holes in the tunnel's walls (`RENDER_PLAN.md:304-305`). Before clipping, the PC emitter drops every
    polygon whose largest z is 1.0 scaled unit or less (2^shift unscaled units, F7): `0x48F0FF`
    (`cmp dword ptr [0x9f7d1c], 0x3f800000; jle 0x48f539`), instead of clipping it at the 0.1 near plane. It also
    drops what is left with fewer than 3 vertices after a plane (the `cmp ..., 3; jl` after each plane). So holes
    close to the camera remain a D1 candidate.
  - **Candidates to test.**
    - The near drop above (a polygon right at the camera vanishes instead of being clipped).
    - Texture bleeding from bilinear filtering. The filter is chosen per texture: when the dispatcher binds a texture,
      it calls the toggle `0x4B611C` (at `0x4B6873` and four more sites) with `EDX` = 1 (linear), or 0 (point) when
      the texture record's flag `+0x2C` is set. The record table is the one the mod moved to `0xE40000` (`0x30` bytes
      per texture; `mov ecx, [eax+0xe4002c]; ... sete al` at `0x4B6862`), and the loader sets that flag from bit
      `0x80` of the texture's flags (`0x497138`). The toggle keeps its state in `0xC84FAC` (1 = linear, 0 = point;
      `mov [0xc84fac], edx` at `0x4B612D`) and sends `TEXTUREMAG`/`TEXTUREMIN` (states `0x11`/`0x12`) = 2 or 1
      directly. `0xC84FA4` is only the start-up default (2, written once at `0x4B5C7A`, read only by the state
      sender), so it stays 2 whatever the filter.
    - Gaps between meshes that are transformed separately; T-junctions in the level data itself; or the mod's
      level-8 extra packets (`0x12AB800`), if the tunnel is in level 8.
- **Depth-buffer graphics wishes ("no depth buffer (painter's order); ReShade receives alpha 1.0 everywhere; world
  and HUD are drawn in one go").**
  - **Confirmed: no depth buffer.** Z states off (F2) and no Z surface (F3). So a post-processing injector has no
    depth to read.
  - **The depth is already in the vertices** (F13): `rhw` = 1/z and `sz` = z. A Z buffer needs: a Z surface
    (`DDSCAPS_ZBUFFER`, `DDSD_ZBUFFERBITDEPTH`) attached to the render target before `CreateDevice` (`0x4B5E1C`);
    `ZENABLE` and `ZWRITEENABLE` = 1 (the defaults at `0x4B5C34` and `0x4B5C3A`; `ZFUNC` is already `LESSEQUAL`);
    `sz` remapped into 0..1 at `0x491511` (for example 1 - 0.1 * `rhw`, which uses the near plane of F11); and a Z
    clear at each BeginScene (`0x4B5F94`).
  - **What OpenTM2 learned** (`RENDER_PLAN.md:298-315`): see-through polygons test but do not write; the sky,
    backdrops and polygons without depth are drawn in order (on the PC: codes other than `0x80`, F14); a small depth
    push per slot keeps decals on their walls (`gpu.c:392`: 0.25 depth units per slot). OpenTM2 empties its buffer at
    each view's table walk (`RENDER_PLAN.md:303`); on the PC that includes the mod's second pass (F15).
  - **World and HUD in one go.** The front-end view draw sorts its renderables into one table unless the split flag
    is set (F15). In a match, the loop emits into table A and the mod draws it; where the HUD is drawn was not traced
    (F15). A depth effect needs the HUD drawn after the 3D, or without depth writes.
  - **Alpha.** The vertex colour alpha is `0xFF` for most polygons (F13), so a back buffer with alpha would mostly
    hold 1.0. This agrees with the owner's observation, but the back buffer's format was not checked.
- **F4, draw-path caps that could stall a far view.**
  - **The PS1 caps were not found in the PC exe** (no 280 entries, no `0x17CF0` buffer, no GTE saturation). Freezes
    from caps look unlikely, but they are not ruled out: the callers' list sizes were not traced.
  - **The far plane** `[0x4E82B4]` (300, 500 or 65536 by the detail option) is the PC's draw-distance limit (F16).
    It culls; it does not stall.
  - **The table's range** ends at slot 4094 (about 40,896 key units, F9). Farther polygons all land in slot 4094,
    drawn first in reverse order. Wrong order is possible; a stall is not.
  - **The packet buffers** are 16 MB each with the mod (F17). The stock size would overflow silently.
  - **The only possible hang** is a loop in a slot list: the walk (`0x4B6780`) has no guard against a packet linked
    twice. No cause for that was found (lead).

## Next steps

- [ ] In game (read only): read the renderer flag `0xC85008` (expect 1 with Direct3D) and the Z states `0xC84F94`,
  `0xC84F98`, `0xC84F9C` (expect 0, 0, 4).
- [ ] In game (read only): in the graphics options (menu `0xF`), pick each detail value and read the far value
  `0x4E82B4`, the texture flag `0x4E82B8` and the texture distance `0x4E82BC`; expect (300.0, 1, 5000.0),
  (500.0, 1, 7500.0) and (65536.0, 0, 10000.0). Note which menu row `0x510DB0` gives which.
- [ ] In game (read only): during a battle, read the current table `0x4E7C68` on several frames (expect always
  `0x510E70`), and the heads pointers `0x510E70` and `0x518E80` (expect `0x58291C` and `0x58691C`). On a front-end
  screen, read the scene object's `[0x50FAD8 + 4]` on several frames: expect it to alternate between `0x510E70` and
  `0x518E80` (the only A/B swap, F4).
- [ ] In game (read only): with a car filling the screen, read the last key `0x9F7D58`, the last scale `0x9F7D14`
  (2^-shift) and the polygon's largest z `0x9F7D1C`. This gives the units of scaled z and the car's shift.
- [ ] In game (read only): snapshot table A's heads (`0x58291C`, 16 KB) and count the slots whose head is not
  `&heads[i-1]`. Compare a car's slot count with OpenTM2's "about 25" (`precise.c:19`).
- [ ] In game (read only): for D1, read the filter state `0xC84FAC` while the tunnel seam is on screen (1 = linear,
  0 = point; it holds the filter of the last texture bound). `0xC84FA4` stays 2 whatever the filter. Then read the
  filter flag `+0x2C` of the tunnel textures' records (record = `0xE40000` + `0x30` x texture id, the id being
  packet `+8` & `0xFFF`; 0 = linear, so bleeding is possible). The filter is chosen per texture by the dispatcher, so
  no graphics option is known to switch it.
- [ ] Static: trace the callers `0x4A1046` and `0x4A118B` back to the entry lists, so the entries' `+0x10` shifts can
  be read in game for cars and for the arena.
- [ ] Static: confirm that packet `+0x10` is unused in code-`0x80` packets, then prototype Option B (the sorted
  insert at `0x491677`) as a mod change. Keep the walk hook `0x12C2000` and the insert hook `0x49167C` working.
- [ ] Static: check whether the software rasterizer `0x4AD874` skips covered pixels (near-to-far walk, F6).
- [ ] Static: find where the HUD is drawn in a match: which of the match loop's emit calls (`0x41321C`, `0x45052C`,
  `0x489D20`, `0x4A0E20`) or which part of the mod's draw code draws it, and whether it goes through table A (F15).
- [ ] Static: trace the mod's slot code `0x12A8822` before any change to the slot count or the slot lists.
- [ ] On a stock 1997 exe: recheck the hooked sites listed under "Not found / open", the original packet-buffer
  instructions at `0x46CC01`-`0x46CC3D`, and whether anything calls the table-B setter `0x46CBAC`.
- [ ] Add the verified addresses to the address map in [`README.md`](README.md) (session lead).
