# Pilot 05: the radar, the camera views and the HUD text in the 1997 PC exe

**Verdict: the PlayStation radar carries over to the PC exe almost unchanged, the camera view code is mapped, and the
"view 4 freezes online" report has a likely simple cause in the 1997 code.** The PC plots radar blips with the PS1's
rule: a car 400 or more higher or lower than the radar's owner shows on 1 frame in 5 (`rand() % 5`). The blips go
into the same 0x370-byte radar records, with the count at `+0x360`, two lines per blip, and are coloured by car type
from a table of immediates at `0x436CB1`. The radar box colour (17, 38, 5) is exactly OpenTM2's. The frame colour is
(36, 150, 36), but the stock draw never sends the frame. In a network game the camera code skips view 4's update
(`0x43CDF8: call 0x4632B0; test al, al; jne 0x43DA61`), so the far view most likely stops following the car. This is
the TM2 PC mod's lead at `0x43CDF8`. By its layout it is stock code (no stock exe was available to prove it), and the
freeze is a hypothesis for the in-game test. The computer-car update gate does not read the camera. The battle frame's
3D scene walk does: it culls by camera depth and steps the scene's animations, and their random modes call `rand()`,
like the PS1's `animStepWeightedRandom`. A catch-up loop steps the animations the walk skipped, so the number of
random draws per frame is probably the same on every PC, but their order depends on what is visible. `rand()` is one
generator shared by about 400 call sites. It is seeded from the clock when a battle starts, and the radar draws from
it every frame a car is far above or below another. The HUD's text-colour call, the PS1's `fontSetColor`, is an empty
function on the PC.

This was a desk check made on 2026-12-06, the fifth Rosetta pilot. The exe was disassembled, never run, and nothing
was patched. The in-game checks are listed under [Next steps](#next-steps).

## What was examined

| Item | Value |
|---|---|
| File | the x97n test-kit exe, `TM2_V148x97n_windowed.exe` (MD5 `c4128b3ae5cd3172788f9174036a1f13`) |
| Build | PE timestamp 1997-10-31 19:57:44 UTC; Watcom sections `BEGTEXT` (code, `0x410000`), `DGROUP` (data, `0x4E0000`), `.bss` (`0x4F0000`); the mod's sections `.tm2mod` `0xE10000`, `.tm2bss` `0xE20000`, `.tm2code` `0x12A0000`, `.tm2ext` `0x12B0000`, `.tm2dpc` `0x12D0000` |
| Method | Static only, with Python, `pefile` and `capstone`: a linear disassembly of `BEGTEXT` and of the mod's code sections, direct-call cross-references, and the exe's base relocations as an exact index of the references to stock globals (with pilot 02's `ai_relocrefs.py`). `rand() % N` sites were listed with [`tools/hud_callmod.py`](tools/hud_callmod.py) |
| OpenTM2 v1.1.11 (MIT licence), read as data | `decomp/files/src/port/port_radar.c:5-8,25-33,45-54` (the radar rule); `src/vplus/four.c:365-380` (view shapes), `:629-648` (camera update), `:657,696-716` (radar and list keys), `:761` (record size), `:826-850` (radar plot); `src/vplus/fixes.c:6494-6505,6665-6680,6736-6746` (radar colours and lines), `:4641` (view hotkeys), `:2670,2706` (view mode, `carSetViewMode`), `:3622-3628` (view 7), `:4656-4662` (AI throttle), `:6039` (HUD text colour), `:259-264` (font colours, the menus' orange); `src/vplus/interp.c:794,822,831,852` (radar draw); `src/vplus/hud_styles.c:208,622` (`fontSetColor`); `src/ui/options.c:7273,7309-7317` (radar preview colours); `src/runtime/rebase_table.h:25,33,56,64` and `src/runtime/runtime.h:143` (record sizes); `decomp/patches/0001-port-hooks.patch:38-61,113-123,127-129` (camera update, AI gate, view-mode table); `docs/HYBRID.md:160-168,220-223` (simulation tied to drawing); `docs/HARDENING.md:48` (the retail AI throttle) |
| Searched for | `cmp eax, 0x190` next to `rand() % 5`; the record stride `0x370` and its end `0x6E0`; the preview colours (17, 38, 5) and (37, 150, 36) as immediates; the `fontSetColor` arguments (2, 36, 150, 36); the words of the retail view-mode rows `0x092DF2E5`, `0x092D0D1B`, `0x05960000`, `0x0000F102`, `0x00000EFE`; the camera setters; DirectPlay; every reader of the radar's visibility byte and buffer index; `rand()` reachable from the draw code (first through the 2D submit functions only; the 3D scene walk was found on a re-check, F17) |

## Findings

| Id | PS1 fact (OpenTM2 source) | PC exe location | Evidence summary | Confidence |
|---|---|---|---|---|
| F1 | The game's `rand()` at `0x80138888` decides the faint blips (`src/vplus/four.c:830`); one more random number made the hybrid drift (`docs/HYBRID.md:160-168`) | `rand()` `0x4899C2`, `srand()` `0x4899E6`; seeded with the clock `0x493038` at `0x457574`, `0x457780`, `0x457C99` | C library generator (`* 0x41C64E6D + 0x3039`, bits 16-30); 418 callers (417 stock, 1 in the mod); the clock reads `QueryPerformanceCounter` or `timeGetTime` | high |
| F2 | Players 1 and 2 see each other by the rule "within 400 of the owner's height every frame, else `rand() % 5 == 0`" (`decomp/files/src/port/port_radar.c:5-8,25-33`); type `+0x90`, health `+0x1F0`, position `+0x6FC`, angle `+0x710` (`src/vplus/four.c:826-833,845`) | `0x4587BD`-`0x4588E3`, in the world update `0x458470` | `cmp eax, 0x190; jge` then `call 0x4899C2; mov ebx, 5; idiv ebx; test edx, edx; jne skip`; then `call 0x436A40` with type `+0x90`. PC health `+0x1D8`, position `+0x6E4`, angle `+0x6F8` | high |
| F3 | The computer cars are on player 1's radar, and on player 2's in co-op (`gameMode == 2`) (`port_radar.c:50`; `four.c:839,847-850`: type `+0x30`, health `+0x5A0`, position `+0x73C`) | `0x4593DB`-`0x4594E9` | The same 0x190 / `rand() % 5` test; radar 0 always; radar 1 only after `cmp dword ptr [0x502FA4], 2; jne`. AI type `+0x30`, health `+0x58C`, position `+0x728` | high |
| F4 | `hudRadarPlotCar(type, delta, angle, radar)` at `0x800FC928`: a 2x2 blip from two `LINE_F2`s (`src/vplus/fixes.c:6494`); OpenTM2's own redraw hides a blip outside `nx + 36` in [0, 72), `ny + 22` in [0, 44) (`src/vplus/interp.c:831`, port code); 12 blips (`src/runtime/runtime.h:143`) | `0x436A40`; the mod's range hook `0x436AD1 -> 0xE1F900`; the mod's origin hook `0x436BCC -> 0xE1D900` | Rotates by the owner's angle, divides by the scale at record `+0x368`; 2 lines per blip at record `+0x30 + 16*count`. The range check is the mod's (the stock one was overwritten): x in -35..35 (the stock arrow code uses the same x window), y in -22..21, at most 0x18 lines (12 blips) | high (plotter); the y window and blip limit are the mod's |
| F5 | The blip colour depends on the car type (`fixes.c:6494-6496`). OpenTM2's settings preview calls Mr. Slam's blip purple (170, 60, 220) (`src/ui/options.c:7273,7314`) | Colour switch `0x436CB1`-`0x436F4A`, one case per type from `0x436CF2` | Each case writes RGB as `mov byte ptr [edx/ebx + 4..6], imm8` into both lines. Mr. Slam is (200, 200, 0) yellow; (160, 5, 200) purple is Shadow; Dark Tooth is black | high (PC table); PS1 values open |
| F6 | `hudRadars` at `0x801837C8`, `0x6E0` bytes = 2 records of 0x370 (`src/runtime/rebase_table.h:33,64`); lines at `+0x30`, count `+0x360`, buffer index `+0x36C`, lines at `buf + 2n` (`fixes.c:6497`) | Records at `0x4FAA3C + radar*0x370`, two of them | Init loop ends at `cmp ebx, 0x6E0`; count `+0x360`; range `+0x364` = 8000; scale `+0x368`; buffer index `+0x36C` is only ever set to 0, so there is no double buffering | high |
| F7 | The settings preview draws the radar as a frame (37, 150, 36) 79x53 at half opacity and a box (17, 38, 5) 73x47 (`src/ui/options.c:7310-7311`) | Radar init `0x4367F4` | `mov cl, 0x26` / `dh, 0x11` / `ch, 5` into box `+4..+6`; `mov al, 0x24` / `ah, 0x96` into frame `+0x1C..+0x1E`; both code `0x28`; frame 79x51 from `(x-3, y-3)` | high (box); medium (frame) |
| F8 | `hudDisplayRadar(ot, view)` at `0x800FBE68` (`src/vplus/interp.c:794`); blips around the radar centre (`interp.c:822`) | Draw `0x4361D4`, reached only through the mod's wrapper `0xE1FA00`; radar position `[0x4E670C]`, `[0x4E6710]` | Box 73x45 at the radar position (`add ecx, 0x49`, `add ecx, 0x2D`); `or bl, 2` (semi-transparent) on the renderer-object path; the frame quad at `+0x18` is never sent | high (code); medium (no frame on screen) |
| F9 | `hudRadarVisible` `0x80180A6C` and `hudWeaponListVisible` `0x80180A70`, toggled by the keys at car `+0xDA` and `+0xDB` (`src/vplus/four.c:657,698-702`) | Bytes `0x4E685E + player` and `0x4E6860 + player`; toggles `0x436F60`, `0x436F80`; keys car `+0xD6`, `+0xD7` | `mov al, 1; sub al, [visible]`; the HUD skips the radar when the byte is 0 (`0x4347E3`) and moves 7 items up by `0x35` = 53 | high |
| F10 | `carSetViewMode` at `0x800E7380` (`src/vplus/fixes.c:2706`); view mode at record `+0x10C`; view 7 follows the watched computer car through `aiGetWatchedCar` `0x8011D128` (`fixes.c:2670,3626-3628`) | Set view `0x4225A0` (car in `EAX`, view in `DL`) | View byte `+0x106`, last view of 4 or less at `+0x107`; cases at `0x422588`; view 7 reads the position `+0x728` of the record from `0x45B0A0` | high |
| F11 | `viewCameraObjects` at `0x80181110`, 8 bytes = 2 cameras (`src/runtime/rebase_table.h:25,56`); "viewSetRotation has no guard" (`src/vplus/four.c:643`, `decomp/patches/0001-port-hooks.patch:43`) | Camera setters `0x494CDC` (rotation) and `0x494D34` (position); camera objects `0xA03AD4` | Both start `cmp edx, 2; jge` (the camera index), so a third or fourth camera is ignored | high |
| F12 | `carViewHotkeys` (`0x8011C530`) is the player's view key (`src/vplus/fixes.c:4641`) | Human-car loop `0x458527`-`0x45861C`; the mod's view tables `0xE102C0`, `0xE102D0` | Key `+0xD3` = 2 next view, 1 previous; key `+0xD4` picks 2, 3 or 4; the mod's tables give the cycle 2, 3, 4, 1, 6, 7 | medium |
| F13 | `viewCarCameraUpdate(car, i)` at `0x80102BE8`: `GetCurTics()`, `switch (c->view)`, `viewSetPosition(c->cam_pos, c->player)`, `GetCurTics()` (`decomp/patches/0001-port-hooks.patch:40-61`) | `0x43CDC0`; view jump table `0x43CDA0`; view 4 at `0x43CDF8`; tail `0x43DA61` | Same shape (clock call `0x493038` first and last). View 4: `call 0x4632B0; test al, al; jne 0x43DA61`, and the tail only re-sends the stored camera position and rotation | high |
| F14 | No PS1 counterpart (the PS1 game has no network play) | Network-game test `0x4632B0` = `[0x50F9A8 + 0x18]` | Set to 1 at `0x4AA599` after `DirectPlayCreate` (`DPLAYX.dll` ordinal 1, `0x4D1908`), cleared at `0x4AA5EF`; 39 callers | high |
| F15 | Each view's chase offsets go by its shape (one view, side by side, top and bottom) through `viewSplitScreenMode` `0x801809E4` (`src/vplus/four.c:365-369,380`); `mathEase(cur, target, p)` (`decomp/patches/0001-port-hooks.patch:38`); a 0x60-byte view-mode table (`patch:127-129`) | Offsets set at `0x43A844`, chosen at `0x43CF5E`-`0x43D04F`; split mode `[0x520E90]` read by `0x46CC54`; easing `0x43D1BA` | Views 1 and 4 use car `+0x5C` = (0, -1200, 800), the farthest; view 4 alone fixes the ease at 5 (`0x43D1A4`). The split-mode setter `0x46CC5C` is never called. The PS1 view-mode table words are absent | high |
| F16 | `aiCarShouldUpdate` (`0x8011B7D8`) begins `r = 1`, skips wrecks (state 4) outside the attract demo, then has a "can't be seen" throttle (`decomp/patches/0001-port-hooks.patch:113-123`; `src/vplus/fixes.c:4656-4662`; `docs/HARDENING.md:48`) | Inline gate `0x45916F`-`0x45918C` in the AI loop | Reads only the demo flag `0x502F9C` and the wreck byte `+0x4F1`: no camera, view or draw input. Agrees with pilot 02's F13 | high |
| F17 | The PS1's animations draw `rand()` as they are drawn (`animStepWeightedRandom`), so the same battle with another draw distance plays out differently (`docs/HYBRID.md:220-223`) | Battle scene walk `0x4A0E20` / `0x49F59C` (every frame at `0x46C8E8`, through the mod's wrapper `0x12BDF00`); random animation steps `0x4A0B08`, `0x4A0B7C`; catch-up loop `0x4A104B`; radar `rand()` in the world update (F2, F3); the shell's animation step `0x46AB34` | The walk culls nodes by camera-space depth (`0x4A043C`) and steps the animation nodes it reaches (`0x49FEA3`); modes 2 and 3 call `rand()` (`0x4A0B2B`, `0x4A0BBF`). In battle the catch-up loop steps every animation the walk skipped, once per frame, so the count of draws is probably the same on every PC, but the order is not. The radar's `rand()` runs whether or not the radar is shown | medium |
| F18 | `fontSetColor(font, r, g, b)` at `0x80114284` tints text: (2, 36, 150, 36) is "the HUD's green", 128 means the font's own colour, and the menus use (255, 161, 0) (`src/vplus/fixes.c:259-261,6039`; `src/vplus/hud_styles.c:208,622`) | `0x452D28` | A lone `ret` (`c3`). Its 15 callers pass `EAX` = font, `EDX`/`EBX`/`ECX` = R, G, B: (2, 0x24, 0x96, 0x24) from the HUD at `0x434891`, and R 255, G 161 from six menu screens | high |
| F19 | The PS1 keeps each font's colour as RGB in its sprite template: 7 templates of 20 bytes at retail `0x80187238`, RGB at `+4` (`src/vplus/fixes.c:259-264`) | Per-font colour index bytes `0x502818 + font`; 16-bit font palette `0x5025F8` | The index bytes are written at font load and by `0x452D48` after HUD text; no direct read was found. The palette's entries 230-255 are set from RGB at `0x452A9F`-`0x452D16` | low (lead) |

### F1. The random number generator and its seed

```
004899c2  push edx                           ; rand()
004899c3  call 0x4899b8                      ; the C runtime's per-thread data (via [0x4E89C4])
004899cc  imul edx, dword ptr [eax], 0x41c64e6d
004899d2  add edx, 0x3039
004899d8  mov dword ptr [eax], edx           ; the seed
004899dc  shr eax, 0x10
004899df  and eax, 0x7fff                    ; 0..32767
...
0045756f  call 0x493038                      ; the clock: QueryPerformanceCounter, or timeGetTime
00457574  call 0x4899e6                      ; srand(clock)  (also at 0x457780 and 0x457C99)
```

- **Why it matches.** This is the classic C library generator. The radar calls it exactly where the PS1 calls its
  `rand()` (F2, F3), and pilots 02 and 03 found the AI and the weapons drawing from it too.
- **Callers.** 418 direct calls: 417 in the stock code and one in the mod (`0x12A315A`).
- **The seed.** `srand()` at `0x4899E6` stores its argument in the same per-thread block. Its three callers each pass
  the value of `0x493038`, which reads `QueryPerformanceCounter` (`0x493050`) or `timeGetTime` (`0x49308E`). So every
  battle start reseeds from the clock, and two PCs draw different numbers unless something shares the seed.
- **Where the seed lives.** The block comes from the function pointer at `0x4E89C4`. In the file it points to
  `0x4BC7DA: mov eax, [0xC85BC0]; ret`, so the main thread's seed should be at `[0xC85BC0] + 0xC` (to confirm in game).

### F2. The radar rule for players 1 and 2

```
004587bd  mov edx, dword ptr [0x50402c]      ; car 1 height (car 1 = 0x5030A8 + 0x898, +0x6EC)
004587c3  mov eax, dword ptr [0x503794]      ; car 0 height (+0x6EC)
004587c8  sub eax, edx                       ; dz
004587d2  cmp dword ptr [esi + 0x503280], 0  ; health (car +0x1D8 = stats +0xA0) > 0 ?
...                                          ; delta = position - owner's position, on the stack
00458815  cdq
00458816  xor eax, edx
00458818  sub eax, edx                       ; |dz|
0045881a  cmp eax, 0x190                     ; 400
0045881f  jge 0x45883b
...
0045883b  call 0x4899c2                      ; rand()
00458842  mov ebx, 5
0045884a  idiv ebx
0045884c  test edx, edx                      ; rand() % 5 != 0: no blip this frame
0045884e  jne 0x4588e8
00458854  mov ecx, 1                         ; radar 1 (player 2's)
00458859  lea edx, [esp + 0xc]               ; delta
0045885d  mov eax, dword ptr [esi + 0x503136]
00458863  mov ebx, dword ptr [0x504038]      ; car 1 angle (+0x6F8)
004588e0  sar eax, 0x10                      ; type = word at car +0x90
004588e3  call 0x436a40                      ; hudRadarPlotCar(type, delta, angle, radar)
```

- **Why it matches.** The constant 400, the `% 5` and the argument order (type, delta, angle, radar) are OpenTM2's
  `plot()` (`port_radar.c:25-33`; `four.c:828-833`).
- **The pairing.** Car 0 goes on radar 1, measured from car 1. Car 1 goes on radar 0, measured from car 0
  (`0x45886E`-`0x4588DE`: `mov ebx, [0x5037A0]`, car 0's angle; `xor ecx, ecx`).
- **Offsets.** The car records are `0x898` bytes apart from `0x5030A8` (the test kit's `$CAR`). Type `+0x90` is the
  PS1's offset. Health `+0x1D8` is stats block `+0xA0`, where the PS1 has `+0xA4`: the same 4-byte shift pilot 01
  found for acceleration. Position `+0x6E4` (PS1 `+0x6FC`; the test kit's `0x50378C` is car 0's x) and angle `+0x6F8`
  (PS1 `+0x710`) differ by `0x18`.
- **Where it runs.** In the world update `0x458470`. The battle frame `0x46C6FC` calls it once at `0x46C738`, before
  its frame loop. In the loop it calls it at `0x46C8FF`, after the frame's scene walk (`0x46C8E8`, F17) and before
  its draw section, when `[0x510DC4]` is 0 (`0x46BE2C`) or in a network game (`0x4632B0`, F14). That call goes
  through the mod's wrapper `0xE12E30`, which goes on only when `[0x510DC4]` is 0: to `0x12A0A00`, which clears both
  radars (F6) and jumps to `0x458470`.

### F3. The computer cars on the radar

```
004593db  cmp dword ptr [esi + 0xe21698], 0  ; AI health (record +0x58C = stats +0xA0)
004593ee  mov eax, dword ptr [esi + 0xe21834] ; AI position (+0x728) minus car 0's
...
0045942d  cmp eax, 0x190
00459432  jl 0x459449
00459434  call 0x4899c2
0045943b  mov ebx, 5
00459443  idiv ebx
00459445  test edx, edx
00459447  jne 0x459463
00459453  mov eax, dword ptr [esi + 0xe2113a] ; type = word at +0x30
00459459  xor ecx, ecx                        ; radar 0
0045945e  call 0x436a40
00459463  cmp dword ptr [0x502fa4], 2         ; co-op?
0045946a  jne 0x4594ee
...                                           ; the same test against car 1
004594d1  mov ecx, 1                          ; radar 1
004594e9  call 0x436a40
```

- **Why it matches.** `port_radar.c:50` (`if (j == 0 || (j == 1 && gameMode == 2)) continue;`) says exactly this:
  the computer cars on player 1's radar, and on player 2's in co-op, are the game's own.
- **Records.** The loop steps `0x880` bytes from `0xE2110C` (the test kit's address; the mod moved the array into
  `.tm2bss`), with the count at `0x50C2B0`. Pilot 02 found the same stride and stats block (`+0x4EC`).
- **Game mode.** `0x502FA4` is the game mode; pilot 02 shows `0x45C328` writing it.

### F4. The blip plotter `0x436A40`

```
00436a40  push esi
00436a46  mov esi, eax                        ; type
00436a48  mov ebp, ecx                        ; radar
...                                           ; rotate delta by the angle (0x48B690, 0x48B624)
00436ac2  mov edi, dword ptr [ebx + 0x4fada4] ; scale (record +0x368)
00436acd  idiv edi
00436ad1  jmp 0xe1f900                        ; mod: range check (NOPs to 0x436AF6)

00e1f900  cmp ecx, -0x23 / jl out             ; x in -35..35
00e1f905  cmp ecx, 0x23  / jg out
...                                           ; normal mode:
00e1f948  cmp eax, -0x16 / jl out             ; y in -22..21
00e1f94d  cmp eax, 0x15  / jg out
00e1f952  mov eax, dword ptr [ebx + 0x4fad9c] ; count (record +0x360)
00e1f958  add eax, 2
00e1f95b  cmp eax, 0x18                       ; at most 24 lines = 12 blips
00e1f95e  jle 0x436bc3                        ; plot
00e1f964  jmp 0x436af7                        ; out of range: set an arrow flag (+0x35C..+0x35F)

00436bcc  call 0xe1d900                       ; mod: blip origin; its fallback is the original code:
00e1d935  mov eax, dword ptr [0x4e670c] / add eax, 0x25 / add ecx, eax   ; x += radar x + 37
00e1d93f  mov eax, dword ptr [0x4e6710] / add eax, 0x17 / add edi, eax   ; y += radar y + 23
```

- **Why it matches.** The mod's range check matches OpenTM2. Its y window -22..21 is exactly the area OpenTM2's own
  redraw keeps (`ny + 22` in [0, 44), `interp.c:831`; that line is OpenTM2's port code, not a retail fact). Its x
  window is -35..35 against OpenTM2's -36..35. Its limit of 12 blips is the PS1 record's (`runtime.h:143`).
- **What is stock.** The rotation, the scale and the two lines per blip are original code: the only jumps into the
  mod between `0x436A40` and `0x436F60` are the two hooks above. The range check is not: the mod overwrote the stock
  bytes `0x436AD1`-`0x436AF6` with its `jmp` and NOPs, so the PC's stock y window and blip limit are unknown. The
  stock arrow code at `0x436AF7` (`cmp ecx, -0x23; jl; cmp ecx, 0x24; jge`) uses the same x window, -35..35.
- **The mod's extended mode.** With the mod's flags (`0x129C001`, `0x129E900`, `0x129C050`), y may reach -35..35 and
  the count 0x30 lines (24 blips). That uses the second half of the 48 line slots (F6).
- **The lines.** Each blip takes the next two 16-byte line slots at record `+0x30 + 16*count`, and the count rises by
  2. With the renderer flag clear (F8) the two lines cross in a 2x2 square; with it set they are two 3-pixel rows
  (`0x436C31`-`0x436CAD`). The callers are the three plots in F2 and F3 only.

### F5. The blip colour of each car type

```
00436cb1  mov eax, esi
00436cb3  cmp esi, 0x70                       ; compare tree on the type code
...
00436cf2  mov byte ptr [edx + 5], 0xf0        ; default (and Minion 0xE0): (255, 240, 120)
00436cf6  mov byte ptr [edx + 6], 0x78
00436cfa  mov byte ptr [edx + 4], 0xff
00436cfe  mov byte ptr [ebx + 4], 0xff        ; the second line gets the same colour
...
00436e66  mov byte ptr [edx + 5], 0xc8        ; 0xC0 Mr. Slam: (200, 200, 0)
00436e6a  mov byte ptr [edx + 6], 0
00436e6e  mov byte ptr [edx + 4], 0xc8
```

| Type | Car | RGB | Case |
|---|---|---|---|
| `0x10` | Sweet Tooth | (255, 144, 186) | `0x436D11` |
| `0x20` | Hammerhead | (255, 0, 0) | `0x436D30` |
| `0x30` | Outlaw | (100, 100, 255) | `0x436D4F` |
| `0x40` | Warthog | (130, 202, 54) | `0x436D6E` |
| `0x50` | Mr. Grimm | (200, 0, 0) | `0x436D8D` |
| `0x60` | Grasshopper | (0, 255, 0) | `0x436DAC` |
| `0x70` | Thumper | (255, 0, 255) | `0x436DCB` |
| `0x80` | Spectre | (255, 255, 255) | `0x436DEA` |
| `0x90` | Roadkill | (220, 100, 0) | `0x436E09` |
| `0xA0` | Twister | (200, 200, 250) | `0x436E28` |
| `0xB0` | Axel | (125, 125, 125) | `0x436E47` |
| `0xC0` | Mr. Slam | (200, 200, 0) | `0x436E66` |
| `0xD0` | Shadow | (160, 5, 200) | `0x436E85` |
| `0xE0` and others | Minion, default | (255, 240, 120) | `0x436CF2` |
| `0xF0` | Dark Tooth | (0, 0, 0) | `0x436EA4` |

- **Why it matches.** OpenTM2 says the blip colour goes "by car type" and reads the colour back from the two lines'
  `+4..+6` bytes (`fixes.c:6718,6738-6745`). The PC writes exactly those bytes, per type. The car names follow pilot 01.
- **Each case is six `c6 42/43 xx imm8` moves.** Each colour can be patched in place. Unlike the stats switch in pilot
  01, Roadkill has its own case here.
- **A difference to check.** OpenTM2's preview calls Mr. Slam's blip purple (170, 60, 220) (`options.c:7273`). In the
  PC table Mr. Slam is yellow, and the purple one is Shadow. OpenTM2 holds no PS1 table to compare with.
- **Dark Tooth is black** on the dark green box (17, 38, 5), so his blip is close to invisible.
- **The mod's own radar.** It redraws each blip as a filled quad with the line's colour
  (`0xE1FC7B: mov eax, [ebx+4]; and eax, 0xFFFFFF; or eax, 0x28000000`), so it inherits this table.

### F6. The radar records

```
004367fc  mov edi, 0x300                      ; end of the 48 line slots (0x30 + 0x300)
...
00436858  mov esi, 0x1f40                     ; 8000
0043685f  mov dword ptr [ebx + 0x4fada0], esi ; range, record +0x364
00436865  shl edx, 0xc
00436868  mov esi, 0x18
00436872  idiv esi
00436874  mov dword ptr [ebx + 0x4fada4], eax ; scale = (8000 << 12) / 24, record +0x368
00436889  add ebx, 0x370                      ; next record
00436891  mov dword ptr [ebx + 0x4faa38], edx ; buffer index (+0x36C) = 0
0043689d  mov dword ptr [ebx + 0x4faa2c], edx ; count (+0x360) = 0
004368a3  cmp ebx, 0x6e0                      ; two records
```

| Offset | Content |
|---|---|
| `+0x00` | the box, a 24-byte flat quad (code `0x28`) |
| `+0x18` | the frame, a second quad |
| `+0x30`-`+0x32F` | 48 line slots of 16 bytes (code `0x40`) |
| `+0x330`, `+0x340` | the centre mark, two lines |
| `+0x35C`-`+0x35F` | the arrow flags, one per edge |
| `+0x360` | blip line count |
| `+0x364` | range, 8000 |
| `+0x368` | scale |
| `+0x36C` | buffer index |

- **Why it matches.** The size 0x370, the two records ending at 0x6E0, the count at `+0x360` and the buffer index at
  `+0x36C` are OpenTM2's (`rebase_table.h:64`; `fixes.c:6497`).
- **No double buffering.** The PS1 interleaves each view's lines at `buf + 2n`. The PC writes lines in a row from
  `+0x30`, and the buffer index is only ever set to 0. The stock writes are the init (`0x436891`), a reset
  (`0x4361AA`) and the end of the draw (`0x4367C5`). The relocation index lists no other writer.
- **The mod's patch.** The mod turned that end-of-draw reset into `jmp 0x4367EB` (`eb 24` over the first two bytes of
  `mov [eax+0x4FADA8], edx`). It clears both radars' buffer index, count and arrow flags itself, at `0x12A0A00`
  (before the world update `0x458470`) and `0xE1D85F`-`0xE1D89B`: `0x4FADA8`, `0x4FAD9C`, `0x4FAD98` for radar 0 and
  `0x4FB118`, `0x4FB10C`, `0x4FB108` for radar 1 (base `0x4FADAC`, `+0x36C`/`+0x360`/`+0x35C`). The stock reset at
  `0x4361AA` is in `0x436198` (reset the radar in `EAX`, stride 0x370), which has no direct or pointer callers in this
  exe.

### F7. The radar's colours and sizes

```
004368af  mov ah, 0x28
004368b1  mov cl, 0x26                        ; box G = 38
004368b3  mov byte ptr [ebx + 0x4faa5b], ah   ; frame code (+0x1F) = 0x28
004368b9  mov byte ptr [ebx + 0x4faa41], cl   ; box +5
004368bf  mov dh, 0x11                        ; box R = 17
004368c1  mov byte ptr [ebx + 0x4faa43], ah   ; box code (+7) = 0x28
004368c7  mov byte ptr [ebx + 0x4faa40], dh   ; box +4
004368cd  mov ch, 5                           ; box B = 5
004368cf  mov al, 0x24                        ; frame R = B = 36
004368d1  mov byte ptr [ebx + 0x4faa42], ch   ; box +6
004368d7  mov byte ptr [ebx + 0x4faa58], al   ; frame +0x1C
004368dd  mov ah, 0x96                        ; frame G = 150
004368e1  mov byte ptr [ebx + 0x4faa59], ah   ; frame +0x1D
004368e9  mov byte ptr [ebx + 0x4faa5a], al   ; frame +0x1E
...
0043690c  mov ah, 0x24 / 0043692c mov cl, 0x96 ; the centre mark lines: (36, 150, 36)
0043693a  call 0x46cc54                       ; split mode
00436941  jne 0x436858                        ; frame corners only in mode 0:
00436947  mov ax, word ptr [0x4e670c] ...     ; (x - 3, y - 3) to (x + 0x4C, y + 0x30)
```

- **Why it matches.** The box colour (17, 38, 5) is the preview's exactly (`options.c:7311`). The frame is
  (36, 150, 36) against the preview's (37, 150, 36). The widths, 79 and 73, are the preview's. The heights are 51 and
  45 on the PC against 53 and 47 in the preview.
- **The same green elsewhere.** The HUD's other panels are tinted (36, 150, 36) too (`0x435A61`-`0x435B5C`), and it
  is the colour the HUD passes to the font colour call (F18).
- **The mod's pre-init.** `0xE1E980` (called from `0x4576CB`) copies `[0x4E6704]` to `[0x4E670C]` and `[0x4E6708]` to
  `[0x4E6710]`, then jumps to `0x4367F4`. A colour change could be made at the same point, after the init.

### F8. Drawing the radar, and where it sits

```
004347e3  cmp byte ptr [eax + 0x4e685e], 0    ; radar shown? (F9)
004347ea  je 0x4347f9
004347f4  call 0xe1fa00                       ; mod wrapper:
00e1fa00  cmp byte ptr [0x129c181], 0
00e1fa07  jne 0xe1fa0e                        ;   the mod's own radar
00e1fa09  jmp 0x4361d4                        ;   else the stock draw (view in EDX)

004361db  call 0x4958ac                       ; renderer flag: [0xC85008] != 0
004361ea  je 0x436349                         ; clear: software path
...                                           ; box corners: (x, y), (x + 0x49, y), (x, y + 0x2D), (x + 0x49, y + 0x2D)
004362fd  mov bl, byte ptr [eax + edx*8 + 0x4faa43]
00436304  or bl, 2                            ; semi-transparent box
00436307  mov byte ptr [eax + edx*8 + 0x4faa43], bl ; kept in the record's code byte
0043632e  call 0x4967f4                       ; send the box
00436339  call 0x4967f4                       ; centre line +0x330
00436344  call 0x4967f4                       ; centre line +0x340
...
00436670  lea eax, [esi + 0x30]               ; blip loop: one line per pass
00436676  call 0x4967f4
0043668b  cmp ebx, eax                        ; until the count (+0x360)
```

- **Why it matches.** This is `hudDisplayRadar`'s job: box, centre mark, edge arrows, then the blip lines. The box
  sits at the radar position and the blips at position + (37, 23) (F4), a little like the PS1's centre
  (`interp.c:822`: 43 or 44, 41 or 43 on screen).
- **Two paths.** The renderer flag is `[0xC85008]`, read through `0x4958AC`. When it is set, the frame code drives the
  renderer object at `0xC84840` (`0x46C990`), most likely the Direct3D path. That path sends the box first and
  semi-transparent. With the flag clear, the box is sent last and opaque (`0x436697`-`0x4367B0`).
- **The frame is never sent.** The quad at `+0x18` is set up at init (F7). But both quad sends address record + 24 x
  buffer index (`0x43630E`-`0x43632E`, and `0x436799`-`0x4367AD` on the other path), and the index is always 0 (F6),
  so only the box at `+0` goes out. The lines are addressed on their own: the centre mark at `+0x330` and `+0x340`,
  the blips at `+0x30 + 16n`. The record base is loaded only at `0x436324` (box and centre mark), `0x43667E` (centre
  mark, blip lines and the other path's box) and `0x436C10` (the plotter's line writes). Whether the mod's own radar
  (`0xE1FA0E`, size `[0x129C06C]`) draws a frame is open.
- **The position.** The HUD fills a table of 12 screen positions, `0x18` bytes apart, from fractions of the screen size
  (`0x43478B`-`0x4347C6`, with the mod's adjustments `0xE1E7E0`, `0xE19B00`). The radar is entry 0: x `[0x4E670C]`,
  y `[0x4E6710]`. The HUD function is `0x434710` (view in `EAX`), and only the mod calls it (`0xE1D616`-`0xE1D82A`,
  `0xE19A89`-`0xE19AC1`).

### F9. Showing and hiding the radar

```
00436f60  push edx                            ; toggle the radar of player EAX
00436f63  mov al, 1
00436f65  mov ah, byte ptr [edx + 0x4e685e]
00436f6b  sub al, ah
00436f6d  mov byte ptr [edx + 0x4e685e], al
...
00458621  cmp byte ptr [ebp + 0xd6], 0        ; car +0xD6: the radar key
0045862a  cmp dword ptr [eax + 0x4e7420], 0   ; key released since the last press?
0045863b  call 0x436f60
00458642  cmp byte ptr [ebp + 0xd7], 0        ; car +0xD7: the weapon-list key
0045865c  call 0x436f80
...
00434a31  mov dl, byte ptr [eax + 0x4e685e]
00434a3c  test dl, dl
00434a3e  sete al                             ; 1 when the radar is hidden
00434a46  imul eax, eax, 0x35                 ; 53
00434a5a  sub ebx, eax                        ; that HUD item moves up 53
```

- **Why it matches.** OpenTM2 toggles `hudRadarVisible` from the key at car `+0xDA` and `hudWeaponListVisible` from
  `+0xDB` (`four.c:657,698-702`). The PC keys are 4 bytes earlier, `+0xD6` and `+0xD7`. The toggles are also called
  from `0x45A9FB`, `0x45AA1C`, `0x45AC4C` and `0x45AC73`, and `0x436F58`/`0x436F78` force each byte on.
- **Readers.** By the relocation index, the visibility byte is read only by the HUD function and the toggles (and by
  the mod's HUD code). The world update never reads it.
- **The 53.** Seven places in the HUD multiply "radar hidden" by `0x35` = 53, the preview's frame height, and move an
  item up by that much. `0x4E685C` is also tested before the radar (`0x4347D6`); its meaning is open.

### F10. Setting a view

```
004225a7  mov byte ptr [esp + 0x14], dl       ; new view
004225ab  cmp dl, 4
004225ae  jg 0x4225b6
004225b0  mov byte ptr [eax + 0x107], dl      ; remembered when 4 or less
...
004225f5  sub dl, 2
004225f8  cmp dl, 5
004225fb  ja 0x422620                         ; views 1, 5, 6: camera on the car
00422603  jmp dword ptr cs:[edx*4 + 0x422588] ; 2 0x42260B, 3 0x422657, 4 0x4226B5, 7 0x422689
00422689  call 0x45b0a0                       ; view 7: the watched computer car
0042268e  mov eax, dword ptr [eax + 0x728]    ; its position
...
004226e3  call 0x494d34                       ; set camera position (car +0x14, camera = word at car +0)
004226ee  call 0x494cdc                       ; set camera rotation (car +0xC)
004226f7  mov byte ptr [ecx + 0x106], al      ; the current view
```

- **Why it matches.** OpenTM2's view 7 is the chase camera on the watched computer car, read through
  `aiGetWatchedCar` "in the computer cars' layout" (`fixes.c:3626-3628`). The PC's view 7 reads the position at
  `+0x728` of the record that `0x45B0A0` returns, and `+0x728` is the PC computer car's position (F3). So `0x45B0A0` is
  `aiGetWatchedCar`, and `0x4225A0` plays the part of `carSetViewMode`.
- **The view field.** The PC keeps the view in a byte at `+0x106`, against the PS1's record `+0x10C`
  (`fixes.c:2670`). The exact mapping of that field is open.

### F11. Only two cameras

```
00494d34  push ebx                            ; set camera position (EAX = vector, EDX = camera)
00494d37  cmp edx, 2
00494d3a  jge 0x494d56                        ; camera 2 or more: nothing
00494d3c  shl edx, 2
00494d3f  mov ebx, dword ptr [edx + 0xa03ad4] ; camera object
```

- **Why it matches.** The PS1 has two camera objects (`0x80181110`, 8 bytes: `rebase_table.h:56`). OpenTM2 had to
  add a guard for views 3 and 4 because `viewSetRotation` has none (`four.c:643`). The PC's two setters (`0x494CDC`,
  `0x494D34`) both have it.
- **What it means.** On the PC a third or fourth camera is silently ignored instead of writing past the array.

### F12. The view keys

```
00458527  mov al, byte ptr [ebp + 0xd3]       ; view key: 2 = next, 1 = previous
0045853c  cmp ebx, 2
00458541  cmp dword ptr [eax + 0x4e7420], 0   ; released since the last press?
00458556  mov al, byte ptr [esp + 0x9c]       ; current view
0045855d  call 0xe100b9                       ; mod: al = [0xE102C0 + view]
0045856c  call 0x4225a0                       ; set view (F10)
...
004585b0  cmp byte ptr [ebp + 0xd4], 0        ; direct key: view 2, 3 or 4
004585d8  cmp ebx, edx                        ; the view already shown?
004585da  je 0x458611                         ; yes: no change
004585ec  cmp eax, 2 ... cmp eax, 3 ... cmp eax, 4
0045860c  call 0x4225a0
```

- **The cycle.** The mod's tables are `0xE102C0` = `02 06 03 04 01 02 07 02` (next) and `0xE102D0` =
  `04 04 07 02 03 04 01 06` (previous). Indexed by the current view, they give 2, 3, 4, 1, 6, 7, then 2 again. View 5
  is skipped.
- **No key re-selects view 4.** Neither table maps a view to itself, and the direct key is ignored when its value
  equals the view shown (`0x4585D8`). That comparison comes before the mapping, though: a key value other than 2, 3
  or 4 maps to view 2 (`0x458603`), so it could re-select view 2. View 4 comes only from the value 4, which the
  comparison rejects while view 4 is shown. This matters for F13.
- **PS1 link.** OpenTM2 names the PS1 handler `carViewHotkeys` (`fixes.c:4641`) but does not give its key offsets.
  So this match rests on the call to the set-view function, and the confidence is medium.

### F13. The camera update and the view 4 network test

```
0043cdc0  push ebx ...                        ; viewCarCameraUpdate (car in EAX)
0043cdcd  call 0x493038                       ; the clock (PS1: GetCurTics())
0043cdd2  call 0xe19640                       ; mod: ...; mov al, [edi+0x106]; dec al
0043cde3  jmp 0x12a2c00                       ; mod cameras; back at 0x43CDEB when they are off
0043cdeb  and eax, 0xff
0043cdf0  jmp dword ptr cs:[eax*4 + 0x43cda0] ; views 1, 2, 3, 7 0x43CE05; 4 0x43CDF8; 5, 6 0x43D7A7
0043cdf8  call 0x4632b0                       ; network game?
0043cdfd  test al, al
0043cdff  jne 0x43da61                        ; yes: skip view 4's camera (bytes 0f 85 5c 0c 00 00)
0043ce05  mov ebx, 0x4fef10                   ; the chase camera
...
0043da61  mov edx, dword ptr [esp + 0xd8]     ; tail: camera index
0043da68  lea eax, [edi + 0xc]
0043da6b  call 0x494cdc                       ; re-send the stored rotation
0043da77  lea eax, [edi + 0x14]
0043da7a  call 0x494d34                       ; re-send the stored position
0043da7f  call 0x493038                       ; the clock again
```

- **Why it matches.** The PS1 function calls `GetCurTics()`, switches on the view, ends with
  `viewSetPosition(c->cam_pos, c->player)`, and calls `GetCurTics()` again (`patch:55-61`). The PC function calls the
  clock first and last, jumps on the view, and ends by setting the camera from the car's stored position.
- **What view 4 does online.** In a network game (F14), view 4 never reaches the chase-camera code. Every frame the
  tail re-sends the position and rotation stored in the car. If nothing else updates them, the picture stays where
  the camera was when the view changed, while the car drives on. That last step is inferred: no exhaustive search was
  made for writers of car `+0xC` and `+0x14`, so the freeze cause is a hypothesis to test (Next steps). If view 4 is
  chosen again while active, the set-view code moves the camera onto the car (`0x4226B9`-`0x4226DA`), but the view
  keys never re-select view 4 (F12).
- **It looks like stock code.** No stock exe was available to prove it (see Not found). The test sits between the
  mod's hooks. The mod's camera entry (`0x12A2C00` and `0xE15E00`) checks its own per-player modes (`0x129E000`,
  `0x129CA00`). When they are off, it returns to `0x43CDEB` after a bound check (`cmp al, 7; ja 0x43DA61`).
- **The mod's displaced code** also sets the camera index used by the tail: 1 for the car whose player word (`+0`) is
  1, the second player, when the mod flag `0x129C001` is set, and 0 otherwise (`0xE19640`-`0xE19656`).

### F14. The network-game test

```
004632b0  mov eax, 0x50f9a8
004632b5  jmp 0x4aaa58
004aaa58  mov eax, dword ptr [eax + 0x18]     ; session open?
004aaa5b  ret
...
004aa574  call 0x4d1908                       ; jmp [0xC907D8]: DPLAYX.dll ordinal 1 (DirectPlayCreate)
004aa597  call dword ptr [esi]                ; QueryInterface (IID at 0x4E51F4)
004aa599  mov dword ptr [ebx + 0x18], 1
...
004aa5ef  mov dword ptr [ebx + 0x18], 0       ; in the close function 0x4AA5B8
```

- **What it is.** `[0x50F9A8 + 0x18]` (address `0x50F9C0`) is 1 while a DirectPlay session object exists. The module
  around it shows the message "Twisted Metal 2 - Network Error" (`0x4651EF`).
- **Callers.** 39 places ask it, including the battle frame (`0x46C8F6`) and the view-4 camera (F13).

### F15. The chase offsets and the far view

```
0043a85a  mov dword ptr [eax + 0x44], 0       ; views 2 and 7: (0, -280, 112)
0043a861  mov dword ptr [eax + 0x48], 0xfffffee8
0043a868  mov dword ptr [eax + 0x4c], 0x70
0043a86f  ...                                 ; view 3: +0x50 = (0, -480, 168)
0043a884  mov dword ptr [eax + 0x5c], 0       ; views 1 and 4: (0, -1200, 800)
0043a88b  mov dword ptr [eax + 0x60], 0xfffffb50
0043a892  mov dword ptr [eax + 0x64], 0x320
0043a899  ...                                 ; split modes: +0x68 = (0, -176, 80), +0x74 = (0, -240, 80)
...
0043cf5e  call 0x46cc54                       ; split mode = [0x520E90]
0043cf63  cmp eax, 1                          ; 0: by view; 1: +0x68; 2: +0x74
0043cf80  mov dl, byte ptr [esi + 0x106]      ; mode 0: by view
0043cf86  cmp dl, 2 / je / cmp dl, 7 / jne    ; 2 and 7: +0x44 (7 adds the watched car's size)
0043d012  cmp dl, 3 / jne                     ; 3: +0x50
0043d029  lea edx, [esi + 0x5c]               ; others (1, 4): +0x5C
...
0043d0fd  cmp byte ptr [esi + 0x106], 4
0043d104  je 0x43d1a4
0043d1a4  mov word ptr [esi + 4], 5           ; view 4: fixed ease 5 (other views compute it)
0043d1ba  mov edx, 0x64 / sub edx, eax / imul edx, ebx / imul eax, cam / add / idiv 100
```

- **Why it matches.** OpenTM2 says a camera's chase offsets go by its view's shape: one view, side by side, or top
  and bottom (`four.c:365-369,380`). The PC picks one of three offset sets the same way, from a split mode. The ease,
  `cam = ((100 - k) x target + k x cam) / 100`, matches the PS1's `mathEase(cur, target, p)` (`patch:38`).
- **The far view.** Views 1 and 4 share the farthest offset (0, -1200, 800). View 4 alone pins the ease at 5, so its
  camera trails the target by only 5% a frame.
- **Split mode is always 0.** The setter `0x46CC5C` has no callers and no pointer to it, and the relocation index shows
  only the getter and the setter touching `0x520E90`. So the PC always uses the one-view offsets.
- **Per-car values.** The split-mode offsets differ for Axel and Minion, and for Grasshopper, Hammerhead and Mr. Slam
  (the type compares after `0x43A8AE`). The same split values are also written at `0x4379C8`.
- **No PS1 view-mode table.** The PS1's 0x60-byte view-mode rows (`patch:127-129`) are absent from the file: none of
  the retail row words `0x092DF2E5`, `0x092D0D1B`, `0x05960000`, `0x0000F102`, `0x00000EFE` occurs. The projection
  globals the test kit knows (`0x9F7800`, `0x9F7804`, `0x9F7808`) are written only at `0x48BB29`-`0x48BBD7`.

### F16. The computer-car update gate

```
0045916f  mov al, 1
00459171  cmp byte ptr [0x502f9c], 0          ; attract demo?
00459178  jne 0x45918a
0045917a  mov edx, dword ptr [esi + 0xe215fa]
00459180  sar edx, 0x18                       ; wreck state, byte +0x4F1 (stats +5)
00459183  cmp edx, 4
00459186  jne 0x45918a
00459188  xor al, al
0045918a  test al, al
0045918c  je 0x459226                         ; skipped: counts frames in +0xC
00459192  mov dword ptr [esi + 0xe21694], 1   ; updated (+0x588 = 1)
...
0045962a  add esi, 0x880
0045963d  jl 0x45916f
```

- **Why it matches.** The PS1 C begins the same way (`patch:113-123`). Pilot 02 (F13) found the same code and an unused
  out-of-line copy at `0x459F3C`.
- **What it means here.** Nothing between `0x45916F` and `0x45918C` reads a camera, a view, the split mode or a draw
  result. The PS1's "unseen" throttle, which OpenTM2 lists as depending on the local cameras (`HARDENING.md:48`), is
  not in the PC gate. The far view cannot change which computer cars update.

### F17. Random numbers and drawing

- **The radar's draws.** The four radar `rand()` calls (F2, F3) run in the world update's car loops. They run whether
  the radar is shown or not: the visibility byte is read only by the HUD and the toggles (F9). They draw one number
  per frame for each pair of cars 400 or more apart in height. That depends on positions only, not on the view.
- **The battle scene walk.** The battle frame's scene walk `0x4A0E20`/`0x49F59C` is called every frame at `0x46C8E8`
  through the mod's wrapper `0x12BDF00`, and again in the mod's second-view passes (`0xE195A1`, `0xE19D0B`), which
  redraw the scene for camera 1 when the mod's flag `0x129C001` is set. It culls by camera depth and steps random
  animations (`0x4A0B08` and `0x4A0B7C` call `rand()`), like the PS1's `animStepWeightedRandom`. In battle, the
  catch-up loop `0x4A104B` steps the animations the walk skipped, so the count of draws per frame is probably the same
  on every PC, but their order depends on what is visible.

```
0046c8dc  call 0xe12e00                       ; mod: calls the animation clock 0x4A0DD4
0046c8e3  mov eax, dword ptr [0x4e7c68]
0046c8e8  call 0x12bdf00                      ; mod: updates its counters, then jmp 0x4a0e20 (the scene walk)
004a0e20  jmp 0x12bf840                       ; mod hook: its own bookkeeping, then always back to 0x4A0E25
...
004a0e6a  mov dword ptr [0x4e8440], eax       ; the walk's draw-distance limit, from [0x4E8444]
004a0e6f  call 0x492c44                       ; the scene's root object, [0x9F7E38]
004a0eba  call 0x49f59c                       ; walk its scene tree (+0x15C)
...
004a0434  jmp dword ptr cs:[eax*4 + 0x49f55c] ; (in the walk) switch on the node type
0049f71c  call 0x4a043c                       ; type 0 (type 1 at 0x49F800): is the node in view?
0049f744  mov dword ptr [eax + 0xa658c8], esi ; yes: add it to the visible list
...
004a047e  call 0x48cc14                       ; (in 0x4A043C) rotate the node's position into camera space
004a0489  jmp 0x4a0492                        ; side tests: short jmps in this exe, so they never cull
004a04e9  jmp 0xe105a0                        ; mod: skip the depth test if [0x510A84] = 3, else
00e105ad  mov eax, dword ptr [0x4e8440]       ;   load the draw-distance limit
004a04f8  cmp eax, ecx                        ; depth test
004a04fa  jle 0x4a0507                        ; in view: return 1
...
0049feae  mov eax, dword ptr [0x4e844c]       ; type 3 (0x49FEA3), an animation: last frame's parity
0049feb3  mov byte ptr [ecx + eax + 0x10], 0  ; clear its "stepped" flag
0049feb8  mov eax, dword ptr [0xa81c38]       ; this frame's parity
0049febd  cmp byte ptr [ecx + eax + 0x10], 0  ; stepped this frame already?
0049feeb  call 0x4a0b08                       ; no: mode 2
0049fef9  call 0x4a0b7c                       ;     mode 3
0049ff03  mov byte ptr [edx + eax + 0x10], 1  ; stepped
...
004a0b2b  call 0x4899c2                       ; mode 2, once its timer passes the period: rand()
004a0b36  idiv ecx                            ; frame = rand() % (frame count - 1)
004a0bbf  call 0x4899c2                       ; mode 3: rand() % (1 + 2 + ... + (count - 1)), a weighted pick
...
004a1046  call 0x48e9a8                       ; emit the visible list (pilot 07's mesh emitter)
004a104b  cmp dword ptr [0xa81e30], 0         ; in a battle?
004a1070  mov edx, dword ptr [ebx + 0xa81c9c] ; then each registered animation
004a1081  cmp byte ptr [edx + esi + 0x10], 0  ; not stepped by the walk this frame?
004a10c9  call 0x4a0b08                       ; step it now (0x4A09F8, 0x4A0A78, 0x4A0B7C for the other modes)
```

- **The cull.** The walk starts from the scene's root object (`[0x9F7E38]`, its tree at `+0x15C`), whose matrices the
  frame sets from camera 0 just before (`0x492ED4` at `0x46C86A`, from the camera data at `0xA03AEC` and `0xA03B04`;
  the mod's second pass passes camera 1). In `0x4A043C` each node's position is rotated into camera space
  (`0x48CC14`, a 3x3 fixed-point matrix times a vector) and its depth compared with the draw-distance limit
  `[0x4E8440]`. In this exe the side tests end in short `jmp`s, so only the depth test culls, and it goes through the
  mod's `0xE105A0`, which skips it when `[0x510A84]` is 3. The visible nodes go into a list at `0xA658C8` (at most
  0x3E8, count `[0xA81C0C]`), which `0x48E9A8` emits (`0x4A1026`-`0x4A1046`).
- **The animations.** Node type 3 (`0x49FEA3`) is an animation. Two flags at node `+0x10` and `+0x11`, picked by the
  frame parity `[0xA81C38]`, mark it as stepped this frame. The animation clock `0x4A0DD4` sets that parity from the
  frame counter `[0xA0364C]`, whose increment in the frame clock (`0x4931AE`) the mod moved into `0xE12DC0`. A stepper
  adds the frame time `[0xA81C48]` to its timer (`+0xE`) and acts only when the timer passes its period (`+6`). Mode 2
  (`0x4A0B08`) picks a random frame and mode 3 (`0x4A0B7C`) a weighted random one. Modes 0-2 then reset the timer;
  mode 3 does not (its only write to `+0xE` is the add at `0x4A0B97`), so once its period has passed it draws on
  every step until the 16-bit timer wraps. The period helper `0x4A0C1C`, which modes 0-2 call, also draws `rand()`
  for a random period when its range is wider than 1 (`0x4A0C3A`, `0x4A0C6F`).
- **Why the count is probably the same on every PC.** During a battle `[0xA81E30]` is 1 (set by `0x4A1494` at
  `0x46C73D`, cleared by `0x4A1488` at `0x46CA4E`). After each walk, the loop at `0x4A104B`-`0x4A10F0` steps every
  registered animation (`0xA81C9C`, count `[0xA81E2C]`) that the walk did not reach, with the same flags. So each
  animation is stepped once per frame, seen or not, and a second walk in the same frame (the mod's second view) steps
  none of them again.
- **What still depends on the view.** The order: animations in view are stepped in walk order, the rest after them.
  When a stepper's frame reaches a trigger value (`+5`), it calls `0x4A0CCC` on a linked node (`+0x1C`, action
  `+0x13`; `0x4A0B5B`-`0x4A0B6B`). For a linked animation, action 1 forces its step at once (`0x4A0CF4`-`0x4A0D29`,
  random modes included), outside the "stepped" flags, and in modes 0-2 that step resets its timer. So the order can
  feed back into the count. The links were not traced further.
- **Where it sits in the frame.** The walk (`0x46C8E8`) runs before the frame's world update (`0x46C8FF`, F2). A
  difference in its draws would shift every `rand()` value the world update draws in that frame (AI, weapons, radar).
- **A front-end draw-driven `rand()`.** The front-end scene loop `0x46A5FC` sets a camera (`0x494D34`, `0x494CDC`),
  runs object callbacks and draws. Its callers include the title screen (`0x4780FC`, which loads
  `SHELLDB1\TITLE.TIM`). One of its animation callbacks, `0x46AB34`, has a random mode:

```
0046abe1  mov dl, byte ptr [esi + 7]          ; frame
0046abe4  call 0x4899c2                       ; rand()
0046abe9  add edx, eax
0046abeb  movzx edi, byte ptr [esi + 6]       ; frame count
0046abf4  idiv edi
0046abf6  mov byte ptr [esi + 7], dl          ; frame = (frame + rand()) % count
```

  It is reached only through the callback table at `0x4E5790`, which only the front-end screens use
  (`0x47869F`-`0x485ABA`).
- **Limits.** The first draw search, which missed the scene walk, counted as drawing only code that reaches the 2D
  submits `0x4967F4`, `0x4961B8`, `0x4963B4` or `0x4AD874`, and built its call edges from `BEGTEXT` calls only. So it
  could not see the 3D scene path (`0x4A0E20`, then `0x48E9A8`), or any stock call the mod redirects through a
  wrapper, such as `0x46C8DC call 0xE12E00` (which calls the animation clock `0x4A0DD4`) and `0x46C8E8 call 0x12BDF00`
  (which jumps to `0x4A0E20`). Calls through pointers (such as `0x46A5FC`'s object callbacks) and the rest of the
  mod's own draw code are still not covered.

### F18. The HUD text-colour call does nothing

```
00434880  mov ecx, 0x24                       ; B = 36
00434885  mov ebx, 0x96                       ; G = 150
0043488a  mov eax, 2                          ; font 2
0043488f  mov edx, ecx                        ; R = 36
00434891  call 0x452d28                       ; fontSetColor(2, 36, 150, 36)
...
00452d16  mov word ptr [0x5027f6], ax         ; (end of the font set-up function)
00452d1c  add esp, 0x44
00452d1f  pop ebp ... pop ebx
00452d25  lea eax, [eax]                      ; padding
00452d28  ret                                 ; <- the colour call: one byte
00452d29  lea eax, [eax]
00452d2c  dd 0x452d55, 0x452d5d, ...          ; the jump table of the next function, 0x452D48
```

- **Why it matches.** OpenTM2 calls the PS1's `fontSetColor` at `0x80114284` with exactly these arguments: font 2 and
  (36, 150, 36), "the HUD's green" (`fixes.c:6039`; `hud_styles.c:208`, where the font is a variable set to 2 at
  `:203`). The PC's HUD function calls `0x452D28` with the same arguments in Watcom's argument registers (`0x434891`,
  `0x434A0F`, `0x434C0B`; font 4 at `0x435830`, `0x435E2F`).
- **The other ten callers** are outside the HUD. Six ask for orange, R 255 and G 161 (`0x47A81D`, `0x47C288`,
  `0x47E281`, `0x47EE37`, `0x480FCF`, `0x4855EE`; B 0 where it is visible). That is the PS1 menus' colour: OpenTM2
  notes that `menuTextInit` sets (255, 161, 0) (`fixes.c:259-261`), a second independent match. Three ask for
  (115, 25, 8) with fonts 6, 2 and 0 (`0x475EF1`, `0x475F0A`, `0x475F20`). `0x46CD03` asks for the HUD green with
  font 6.
- **It looks stock.** This is an inference from the layout (no stock exe was compared): there is no room for a body,
  because the next function's jump table starts 4 bytes later. The function before it falls into the same `ret`, so
  patching `0x452D28` itself would also break that function.

### F19. The font palette and the per-font colour index (lead)

```
00452a8c  add eax, 2
00452a91  mov word ptr [eax + 0x5025f6], dx   ; clear 256 16-bit entries at 0x5025F8
...
00452a9f  mov ebx, 0xb8                       ; (252, 144, 184): B
00452aa4  mov edx, 0x90                       ; G
00452aa9  mov eax, 0xfc                       ; R
00452aae  call 0x496590                       ; RGB -> RGB555 if [0xA2DBA5] = 0, RGB565 if 1, else 0
00452ab8  mov word ptr [0x5027c4], ax         ; entry 230
...                                           ; entries 230-255: 231 (255, 255, 0), 232 and 255 black,
                                              ; 233 (0, 252, 0), 234 (0, 0, 252), 250 (100, 255, 100), the rest pink
00452d48  cmp eax, 6                          ; 0x452D48(font): reset that font's colour index
00452d4d  jmp dword ptr cs:[eax*4 + 0x452d2c]
00452d55  mov byte ptr [eax + 0x502818], 0xed ; font 0: 237; 1: 246; 2: 240; 3, 4: 245; 5: 249; 6: 238
```

- **What is known.** Font set-up gives each font image the palette pointer `0x5025F8` (`0x452A41`, stored by the mod's
  hook `0xE1A648` into the image record at `+0xC`). It also sets one colour-index byte per font at `0x502818`. The HUD
  calls `0x452D48(font)` right after drawing text (`0x434A6B`, after the text call at `0x434A61`), which puts that
  font's index back to its default. `0x452D48` handles fonts 0-6 (`cmp eax, 6`).
- **The PS1 side.** OpenTM2 reads a PS1 font's colour as RGB from its sprite template (`fontSpriteTemplates`, retail
  `0x80187238`, 7 templates of 20 bytes, RGB at `+4`: `fixes.c:259-264`). The PC's per-font byte is a palette index
  instead, so the two do not line up directly.
- **The defaults point at placeholders.** Every default index (237, 238, 240, 245, 246, 249) falls on a palette entry
  that set-up fills with the same pink (252, 144, 184), the filler of entries 235-249 and 251-254.
- **Why it is only a lead.** The relocation index lists 13 references to `0x502818`-`0x50281F`, and all 13 are writes
  (the set-up and `0x452D48`). The mod's code does not touch it. So no direct read of the per-font colour index was
  found (a read through a computed address is not excluded), and the palette entries 230-255 are the only colour data
  found for text.
- **Where text is drawn.** The text functions at `0x4519F0`-`0x452850` read each font through a pointer table at
  `0x5027F8` (font x 4, 40 references). The HUD's print call is `0x45222C` (font in `EAX`, x in `EDX`, y in `EBX`).

## Not found / open

- **The PS1 blip colours.** OpenTM2 contains no per-type colour table for the PS1, only the preview's purple for Mr.
  Slam (`options.c:7273`). Searched: the source for type-indexed RGB tables, and the radar comments in `fixes.c`.
- **Whether a radar frame shows on screen.** The stock draw never sends the `+0x18` quad (F8). The mod's own radar
  (`0xE1FA0E`) was not traced far enough to say whether it draws one.
- **The PS1 view-key offsets.** By the 4-byte shift of the radar keys they would be PS1 `+0xD7` and `+0xD8`, but
  OpenTM2 does not name them (searched `src/vplus/` for `+0xD7`, `+0xD8` and the view hotkeys).
- **The view field.** PS1 record `+0x10C` against PC byte `+0x106`: the 4-byte shift does not explain the 6-byte
  difference.
- **`0x4E685C`.** It is tested before the radar and before the weapon list (`0x4347D6`, `0x434F43`); its meaning is
  unknown.
- **`rand()` in drawing reached through pointers or the mod.** The first draw-path search used direct `BEGTEXT` calls
  and counted only the 2D submit functions (`0x4967F4`, `0x4961B8`, `0x4963B4`, `0x4AD874`) as drawing. It missed
  the 3D scene walk, which the battle frame reaches only through the mod's wrapper (`0x46C8E8 call 0x12BDF00`, then
  `jmp 0x4A0E20`), and which steps random animations (F17). Other calls through pointers and the rest of the mod's
  draw code were not searched.
- **Whether animation triggers change the per-frame count.** A stepper can force a linked animation's step through
  `0x4A0CCC` (F17), so the walk's order could change how many `rand()` values a frame draws. The registered list
  (`0xA81C9C`, count `[0xA81E2C]`) and its links (`+0x1C`) were not traced.
- **Whether the network game shares the seed.** The three `srand()` calls take the clock with no network test nearby
  (`0x457574`, `0x457780`, `0x457C99`). Nothing was found that sends a seed. The stock netcode was not traced.
- **Text colour on the PC.** No direct reader was found for the per-font colour index (F19). How the HUD's text gets
  its colour (the font image's own colours through the palette?) needs a screenshot.
- **Other writers of the car's camera fields.** F13's "nothing else updates them" is inferred: no exhaustive search
  was made for writers of car `+0xC` and `+0x14`.
- **The world update and `[0x510DC4]` online (a lead).** In a network game the stock battle frame calls the world
  update even when `[0x510DC4]` is not 0 (`0x46C8ED`-`0x46C8FF`), but the mod's wrapper `0xE12E30` skips it then
  (F2). Whether that can matter online depends on what `[0x510DC4]`, the test kit's game-state word, holds during a
  battle. Not traced.
- **A stock 1997 exe was not available.** Every "stock" claim rests on the code layout (compiler-shaped code, no
  jumps into the mod's sections in the range). It must be rechecked on a stock exe. The stock range check of the
  blip plotter (`0x436AD1`-`0x436AF6`, F4) cannot be read at all in the x97n exe, because the mod overwrote it.

## What this means for the roadmap

- **N5, radar colours.**
  - **Blip colours by type.** Patch the immediates of each case (F5), or replace the switch at `0x436CB1` with a mod
    table. The mod's own radar copies the line colour (`0xE1FC7B`), so one change covers both radars.
  - **Box and frame colours.** Patch the immediate bytes at `0x4368B2` (box G), `0x4368C0` (box R), `0x4368CE`
    (box B), `0x4368D0` (frame R and B) and `0x4368DE` (frame G): each is the second byte of the two-byte `mov r8, imm8`
    that starts one byte earlier (`b1 26`, `b6 11`, `b5 05`, `b0 24`, `b4 96`). Or write record `+4..+6` and
    `+0x1C..+0x1E` after the init, from the mod's pre-init wrapper `0xE1E980`, which already runs first.
  - **A frame.** Showing one needs a submit of record `+0x18` (F8). Its corners are set only in split mode 0, which is
    always the case.
  - **Dark Tooth's blip** is black on a dark box: give it a visible colour.
  - **Settings preview.** Reuse OpenTM2's preview colours (box (17, 38, 5), frame green) as the defaults.
- **F4, view 4 online.**
  - **The likely cause.** If "freeze" means the picture stops following the car, the most likely cause is the test at
    `0x43CDF8` (stock by its layout). It stays a hypothesis until the two-PC check in Next steps.
  - **The fix.** Remove the 6-byte `jne` at `0x43CDFF` (`0F 85 5C 0C 00 00`), or let the mod's camera entry send
    view 4 to the chase-camera code online.
  - **Workarounds.** Map view 4 to view 1 in the mod's cycle tables (`0xE102C0`, `0xE102D0`) during network games:
    view 1 has the same far offset.
  - **Testing.** The 1997 developers' reason for the test is unknown, so test any change on two PCs.
  - **If the whole game hangs** instead, this test is still the first thing to rule out, then the sync and driver
    hypotheses in the subsystem notes.
- **N12, online stability.**
  - **The draw coupling exists in the code, but probably not in the count.** The "far camera draws more, so it draws
    different random numbers" idea has a real path on the PC: the battle scene walk culls by camera depth and steps
    random animations before the world update (F17). The catch-up loop `0x4A104B` steps the animations the walk
    skipped, so the number of draws per frame is probably the same on every PC; their order is not, and chained
    animation triggers could feed the order back into the count. The other half of the idea does not hold: the AI gate
    ignores the camera, so the view cannot change which computer cars update (F16).
  - **The real exposure is the shared generator.** `rand()` is one generator for about 400 call sites, reseeded from
    the clock at each battle start (F1). The radar alone draws a position-dependent number of values each frame (F2,
    F3). Any lockstep design needs one seed for both PCs and identical car positions.
  - **What to log.** For state hashes, log the seed at `[0xC85BC0] + 0xC` (to confirm) and the radar count `+0x360`.
    A debug build that counts the `rand()` calls made inside the scene walk each frame would show directly whether
    view 1 and view 4 draw different numbers of values.
  - **If they do,** give the animations a random stream of their own, as OpenTM2 did in its port
    (`docs/HYBRID.md:220-223`: "the animators draw from a stream of their own"), or step them all in registration
    order, outside the walk.
- **D2, HUD and menu text.**
  - **Text is never tinted per call on the PC** (F18). To colour text, point the 15 five-byte `call 0x452D28`
    instructions at a mod function that stores the colour, and apply it where the font is drawn (`0x45222C` and the
    font functions at `0x4519F0`-`0x452850`). Or change the font palette entries 230-255 that set-up writes
    (`0x452A9F`-`0x452D16`).
  - **Do not patch `0x452D28` itself**, because the font set-up function shares its `ret`.
  - **Menu colours.** The menu callers ask for orange (255, 161, 0), so a working `fontSetColor` would also change the
    menus.

## Next steps

- [ ] In game (read only): read the box bytes `0x4FAA40`-`0x4FAA43`; expect `11 26 05 2A` when the renderer flag
  `0xC85008` is set (that path writes the semi-transparent bit back into the code byte at `0x436307`) and
  `11 26 05 28` when it is clear.
- [ ] In game (read only): read the frame bytes `0x4FAA58`-`0x4FAA5B`; expect `24 96 24 28`. Take a screenshot: is a
  green frame visible around the radar?
- [ ] In game (read only): with a Mr. Slam, a Shadow and a Dark Tooth in the arena, read radar 0's count `0x4FAD9C`
  and, for each line k below it, the RGB bytes `0x4FAA70 + 16*k` to `0x4FAA72 + 16*k` (bytes `+4..+6` of the line).
  Read several times, since the mod clears the count each frame. Compare them with the F5 table and with a screenshot
  (Mr. Slam yellow or purple? Dark Tooth visible?).
- [ ] In game (read only): press the radar key and watch `0x4E685E` (player 1) flip between 1 and 0; the target panel
  should move up 53 pixels.
- [ ] In game (read only): cycle the views and read car 0's view bytes `0x5031AE` (`+0x106`) and `0x5031AF`
  (`+0x107`); expect 2, 3, 4, 1, 6, 7.
- [ ] In game (read only): confirm the split mode `0x520E90` stays 0, and the renderer flag `0xC85008` matches the
  renderer chosen.
- [ ] On two PCs (read only): in a DirectPlay game, confirm `0x50F9C0` = 1 (0 offline). Switch to view 4 and log car
  0's camera position `0x5030BC`-`0x5030C4` (`+0x14`) and its position `0x50378C`-`0x503794`. If the camera stops
  while the car moves, F13 is the freeze.
- [ ] On two PCs (read only): at a battle start, read the pointer at `0xC85BC0`, then the dword at that address + `0xC`
  (the `rand()` seed), and check the function pointer `0x4E89C4` still holds `0x4BC7DA`. Expect different seeds.
- [ ] In game (read only): read the font colour bytes `0x502818`-`0x50281F` (expect `ED F6 F0 F5 F5 F9 EE`, then font
  7's) and take a screenshot of the HUD numbers: are they green, or the font's own colour?
- [ ] In game (read only), with one local player: in a battle, read the scene walk's visible-node count `0xA81C0C` in
  view 1 and in view 4, and at two draw-distance settings; it should change with the view (F17's cull). Also read
  `0xA81E30` (expect 1 in a battle, 0 in the menus) and the registered animation count `0xA81E2C`.
- [ ] On a stock 1997 exe: recheck `0x43CDF8`-`0x43CE04`, `0x45916F`-`0x45918C`, `0x452D28`, and the radar's
  end-of-draw reset (`0x4367C5` should read `89 90 A8 AD 4F 00` there). Also read the stock range check at
  `0x436AD1`-`0x436AF6` (the stock y window and blip limit, F4) and the side tests in `0x4A043C` (F17).
- [ ] Desk: trace the mod's own radar (`0xE1FA0E`) for a frame submit, and the stock netcode for a shared seed.
- [ ] Desk: follow the animation links (`+0x1C`, `0x4A0CCC`) over the registered list (`0xA81C9C`, count
  `[0xA81E2C]`) to see whether the walk's order can change a frame's `rand()` count (F17).
- [ ] Desk: add the verified rows (F2, F4-F8, F13, F14, F18) to the address map in the [README](README.md).
