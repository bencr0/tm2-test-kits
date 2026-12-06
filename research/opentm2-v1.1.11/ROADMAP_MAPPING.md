# Roadmap mapping: what OpenTM2 v1.1.11 offers each item of the TM2 PC mod

> Written 2026-12-06 from the OpenTM2 v1.1.11 source (MIT, `github.com/Tokatta007/OpenTM2`), the
> [subsystem notes](README.md#subsystem-notes) and the [rosetta pilots](rosetta/README.md). OpenTM2 sources are cited
> as `path:line`. PC addresses come from the TM2 PC mod's x97n test-kit exe. They were found by static disassembly
> and are not yet checked in game.

**Verdict: OpenTM2 bears on 26 of the 38 roadmap items (rated Med or High below), almost always as documentation of
the game's code, not as code to copy.** OpenTM2 runs the PlayStation game, but the 1997 PC exe turned out to be the
same game underneath. Nine desk checks of the mod's own exe (the "rosetta pilots") found OpenTM2's PlayStation facts
again in the PC exe, field by field.

- **The biggest change: 13 items rate High, and most of them now start from a located patch point instead of a
  search.** The clearest cases are N4 (OPPONENT AI fix), N5 (radar colours), N13 and F2 (difficulty), N16 (enemy
  prototypes), N17 and N18 (levels), D2 (front-end text colour), D9 and F6 (imported cars) and D11 (car flicker). N12
  and N14 gain ready designs for tests and metrics. D8 (gun positions) and F4 (far view online) also start from
  located code, but that comes from the pilots' own disassembly more than from OpenTM2, so they rate Med.
- **Where OpenTM2 does not help:** the mod's lighting and colour work (OpenTM2 has no lighting, no colour options and
  no fog), project chores (N2, N11, F7), and items that are the mod's own design (N7, D5).
- **What does not carry over:** OpenTM2's online code (rollback netcode, which rewinds and replays the game when a
  late input arrives), the PlayStation's near-polygon cutting, its render limits and its camera-view table. The pilots
  checked each of these in the PC exe; see [What does not carry over](#what-does-not-carry-over).
- **Effort:** the desk research for N4, N5 and N13 is largely done, and F4's suspect code is located. What remains
  is reading memory in game with the scripted test kit (two PCs for F4), then small patches. D2's hook points are
  located, but where front-end letters get their colour is still open. The large items (F1, F6, F9, new arena shapes)
  stay large, with fewer unknowns.

**Six corrections from the pilots.** Earlier project notes assumed otherwise. This document uses the corrected facts:

1. **Audio is not blank.** The x97n exe already has a WAV loader with its own DirectSound buffer (the WALL SOUND
   option), a log of its MCI calls (MCI is the Windows multimedia interface the game plays CD music and movies
   through), a crash guard in `soundStop` and a patch around movies
   ([rosetta/09](rosetta/09-audio-and-music.md) F18).
2. **The far view's network skip is stock 1997 code, by its layout** (no stock exe was compared). In a network game
   the camera update skips view 4 (`0x43CDF8`). That this is the reported freeze still needs the two-PC check
   ([rosetta/05](rosetta/05-radar-views-hud.md) F13).
3. **The original game already has a two-player Deathmatch** (settings mode 4; OpenTM2 calls it Deathmatch at
   `src/vplus/fixes.c:1869-1871`). OpenTM2 adds a respawning most-kills Deathmatch and other match types
   ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F7, F11).
4. **The mod already uses OpenTM2's base-car idea:** car numbers 15-63, 64-byte records at `0xE1B000`, and model
   ids remapped to a base type ([rosetta/06](rosetta/06-car-slots-and-car-files.md) F22). OpenTM2's mod cars go
   further (each loads its own group; see D9).
5. **The PC exe's Direct3D vertices already carry depth** (`sz` = view z, `rhw` = 1/z), but no Z-buffer (a depth
   value kept per pixel) is created and the Z states are off
   ([rosetta/07](rosetta/07-draw-order-and-depth.md) F2, F3, F13).
6. **The PC exe updates every computer car each frame.** It has no "can't be seen" AI throttle
   ([rosetta/02](rosetta/02-ai-and-difficulty.md) F13, [rosetta/05](rosetta/05-radar-views-hud.md) F16).

## Summary

**Relevance** says how much OpenTM2, and the pilots that found its facts in the PC exe, change the item. B1-B10 are
this document's labels for feature areas the mod has already built. The terms are explained under
[How to read this document](#how-to-read-this-document).

| ID | Item | Relevance | Best reuse | One-line action |
|---|---|---|---|---|
| N1 | x96p TEXT bundle | Med | technique to port | Draw a light letter edge the way OpenTM2's `dark_edge` does; reach results and shell text through the located font calls |
| N2 | x96p rows on the two-PC checklist | Low | tooling | Add optional rows: same exe hash, far-view camera log, host flag after the host quits |
| N3 | Decide chain 7 | Med | knowledge | Keep the planned order: N4 and N5 now start from located code |
| N4 | OPPONENT AI fix | High | knowledge | Read the computer-car count in the rows' mode first; fix the mode test and the open code paths that rosetta/02 lists; check that positions stay still |
| N5 | RADAR colour rows | High | knowledge | Patch the located box, frame and dot colours; add the frame the stock code never draws |
| N6 | COLOUR FEATURES | Low | tooling | Catalogue the PC textures with OpenTM2's image extractor to find lamp, road and fire art |
| N7 | Fire glow reach | Low | none | The mod's own lighting; OpenTM2 has none |
| N8 | SMOKE rows | Med | technique to port | Offer a multiply or half blend for darker see-through smoke |
| N9 | Napalm and missile trails | Low | knowledge | Find each trail from the projectile type codes in rosetta/03 |
| N10 | Car fire, Dark Tooth's head fire | Med | tooling | Scan the car texture packs with the extractor; add a keep-burning test row |
| N11 | Resume Session B coordination | None | none | Nothing to take from OpenTM2 |
| N12 | Two-PC online test | High | tooling | Gate on the exe hash; log car records on both PCs; read the far view and the host flag |
| N13 | The game's difficulty system | High | knowledge | Confirm rosetta/02's map in game; the research is mostly done |
| N14 | Scripted driver against the CPU | High | technique to port | Port the stuck rule and the match schema; log kills from the mod's kill-feed hooks |
| N15 | Level guides, a harder AI | Med | knowledge | Build each guide from rosetta/04's facts, OpenTM2's hill spots and its route lessons |
| N16 | Enemy prototype vehicles | High | technique to port | Extend the mod's stats tail hook to copy every stat from a table |
| N17 | Prototype test levels | High | knowledge + tooling | Generate route files the OpenTM2 way and load them as the mod's LAB levels; make the AI read the lab levels as Holland's 7 |
| N18 | Level structure study | High | tooling | Run the `TERRAIN` reader on all 11 arenas; confirm with memory reads |
| D1 | Tunnel road seam | Med | knowledge | Test the near-polygon drop and texture filtering; near cutting is ruled out |
| D2 | HUD TEXT colour on front-end menus | High | knowledge | The PC's text-colour call is empty (not the whole cause): use its 15 calls as hook points or recolour the font palette |
| D3 | Fullscreen checks | Low | tooling | Repeat the TEXT and HUD screenshot set in the fullscreen exe |
| D4 | Online rows need two PCs | Med | tooling | Use N12's hash, logs and reads on the two-PC run |
| D5 | Random names | Low | knowledge | Keep names within the game's 16-letter limit |
| D6 | Hide 200% TEXT SIZE | Low | knowledge | Hide or lock the row; OpenTM2 also stops at 150% |
| D7 | Turning wheels (now F9) | Low | knowledge | Fold into F9: decode the model node kinds |
| D8 | Head-On Thumper gun positions | Med | knowledge | Gun positions are three stats fields: set them through the stats hook and a side table |
| D9 | How imported cars enter the game | High | technique to port | Keep the base-car records; close the gaps rosetta/06 lists |
| D10 | Rogue Trip car details | Med | knowledge + tooling | Fill see-through texel colours; use the record's picture field |
| D11 | Car flicker exact sort | High | technique to port | Insert sorted inside each slot at `0x491677` (no new table), with a tie rule |
| F1 | Host migration | Med | knowledge | The exe asks DirectPlay to migrate the host (untested in a match); test a host quit, then design for keeping the match state |
| F2 | AI DIFFICULTY 1-10 | High | knowledge + technique | Map 1-10 onto rosetta/02's lever table; scale the fire-timer constants, not the level |
| F3 | Fullscreen Alt-Tab online | Low | knowledge | Play online in a borderless window (DESKTOP FILL); never block the loop |
| F4 | Far view online | Med | knowledge | Test the stock network skip at `0x43CDF8` on two PCs; patch it or remap view 4 |
| F5 | TM1, Jet Moto, Warhawk content | Med | tooling + knowledge | Reuse the secret-arena route method and OpenTM2's disc, movie and sound readers |
| F6 | More imported cars as real cars | High | technique to port | The D9 route; one car per base per match; watch the texture limits |
| F7 | Housekeeping | None | none | Nothing to take from OpenTM2 |
| F8 | Keep the test rules | Low | tooling | Add negative controls and too-few-frames checks |
| F9 | Blender vehicle templates | Med | knowledge + code reuse | PC model files are the PlayStation layout with a new magic; port a reader |
| B1 | COLORS options | Low | knowledge | A separate sky tint may be the far-slot sky meshes (a lead) |
| B2 | GLOW FX | Low | knowledge | Split-screen wall glow: the mod's own second-view pass knows which view it draws |
| B3 | TEXT SIZE | Low | technique to port | Optional: OpenTM2's group-and-scale HUD relayout |
| B4 | Name tags | Low | technique to port | The mod leads; optional health bar and smooth movement at 120/240 fps |
| B5 | Online Esc menu, HOST LEFT page | Low | knowledge | Hold the local car with neutral input while the menu is open |
| B6 | Frame pacing, window and DESKTOP modes | Med | knowledge | Regression-test the mod's 120/240 fps pacing; Hor+ can build on the mod's x-squeeze hook `0xE10D00` |
| B7 | Shadows | Low | knowledge | OpenTM2's steady-shadow and shadow-bias rules, if problems come back |
| B8 | Bigger model data block (BIGDPC) | Med | knowledge | The texture limits are next; read the totals in a full match |
| B9 | DEBUG menu, GOD MODE | Med | knowledge | Falls bypass the damage function; add OpenTM2's test cheats as rows |
| B10 | DirectPlay-over-VPN install kits | Med | tooling | Print the exe hash and SHA-256 sums; validate the original exe |

## How to read this document

**Relevance:** *High* changes the plan or removes most of the research. *Med* gives useful facts or tools, but the
work stays mostly the mod's own. *Low* gives small hints. *None* means nothing to take.

**Reuse modes:**

| Mode | Meaning |
|---|---|
| knowledge | Facts about the game to check in the PC exe; no code moves |
| technique to port | A method re-implemented in the x86 patch |
| tooling | Tests, file readers and kit scripts outside the exe |
| code reuse | MIT code copied into a tool, credited "from OpenTM2 by Tokatta007, MIT" |
| adopt OpenTM2 | Play the PlayStation game through OpenTM2 instead; see [STRATEGY.md](STRATEGY.md) |

**Effort** uses the scale of [FEATURE_GAPS.md](FEATURE_GAPS.md): *S* is one or two builds, *M* a few builds, *L* a
build chain of a week or more, *XL* open-ended. A build takes about 2-2.5 hours when it passes first time; builds
average 1.8 fix rounds.

**Confidence** is how sure the mapping is. Every PC fact here is static: it still needs a read-only check in game.

**Terms used below:**

- **Decomp:** TM2-Decomp, the OpenTM2 author's C rewrite of the PlayStation game. OpenTM2's release build compiles
  it. It is not in the archives ([03](subsystems/03-hybrid-decomp.md)).
- **Ordering table:** the game's list of 4096 depth slots. Each polygon goes into a slot by its depth, and the slots
  are drawn far to near ("painter's order").
- **Depth buffer (Z-buffer):** a depth value kept per pixel, so nearer surfaces hide farther ones whatever the draw
  order.
- **Rollback:** each PC runs ahead on guessed inputs and rewinds when a late input differs. It needs a game state that
  can be saved and replayed exactly.
- **Lockstep, desync, state hash:** lockstep PCs step only with every input in hand; a desync is game states drifting
  apart; a state hash is a checksum of the game state, compared between runs or PCs.
- **Hook, code cave, immediate:** a hook redirects a call into the mod's code; a code cave is spare space for that
  code; an immediate is a number written inside an instruction.
- **Base car:** a stock car whose stats, special and sounds an added car borrows.
- **Hor+:** a wider view to the sides at the same height, instead of a stretched picture.
- **GTE:** the PlayStation's geometry coprocessor, which does the 3D maths. "GTE saturation" means its results are
  clamped at fixed limits (for example, depth stops at 65535).
- **VBlank:** one screen refresh, 60 a second. The PlayStation game counts time in them.

## Next (N1-N18)

### N1. Finish the x96p TEXT bundle

- **OpenTM2:**
  - A letter edge. `dark_edge` paints a ring of near-black (14, 14, 16) around lit text, so words read over anything
    (`src/ui/options.c:17636-17638`; the colour at `:17663`). `text.c` outlines at max(1, size/14) pixels
    (`src/ui/text.c:279`). N1 wants the opposite colours, a light ring around dark text: the same dilation with the
    colours swapped ([05](subsystems/05-rendering-patches-late.md), [08](subsystems/08-ui-options.md)).
  - Text on results and shell screens. `gamefont.c` draws the battle font from the game's glyph tables and tints it
    texel x colour / 128, with 128 neutral (`src/ui/gamefont.c:127`; [09](subsystems/09-ui-modes-local-play.md)).
  - LIGHT CRT: nothing. OpenTM2 has no CRT filter.
- **In the PC exe:** the game's text-colour call (the PS1's `fontSetColor`) is an empty function at `0x452D28`. Its
  15 callers pass a font and an RGB colour ([rosetta/05](rosetta/05-radar-views-hud.md) F18). The front end's font
  colours come from palette entries 230-255, written at `0x452A9F`-`0x452D16` (F19, a low-confidence lead).
- **Reuse:** technique to port (the edge); knowledge (where text gets its colour).
- **Next steps:**
  - [ ] Light edge: on the game's own font path, draw each HUD string 4 or 8 times, offset by 1 pixel, in the edge
    colour, then the coloured pass. This is the cheap form of `dark_edge`.
  - [ ] Results and shell screens: find which font functions in `0x4519F0`-`0x452850` they call, and whether the
    mod's HUD TEXT hook reaches them. This shares work with D2.
  - [ ] Keep LIGHT CRT in the mod's own CRT code.
- **Effort:** the edge is unchanged (S). Results and shell text get cheaper, because the call sites are listed (S-M
  instead of a search).
- **Confidence:** medium.

### N2. Add the x96p rows to the two-PC checklist page

- **OpenTM2:** nothing for the rows themselves.
- **From the pilots,** three optional diagnostic rows:
  1. The same exe on both PCs, checked by a hash. The kits already record the MD5.
  2. The far view: log car 0's camera position (`0x5030BC`-`0x5030C4`) in view 4 while the car moves
     ([rosetta/05](rosetta/05-radar-views-hud.md), Next steps).
  3. After the host quits, the other PC's host flag (dword `0x50F9A8 + 0x0C`) becomes 1
     ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F15).
- **Reuse:** tooling (indirect).
- **Next steps:**
  - [ ] Add the x96p rows as planned.
  - [ ] Add the three rows above, marked optional.
- **Effort:** no change.
- **Confidence:** high for the rows; the memory reads are static findings.

### N3. Decide chain 7

- **What changed:** two of the three candidates now start from located code. N4's cause and fix points are listed
  ([rosetta/02](rosetta/02-ai-and-difficulty.md) F15). N5's colour bytes are located
  ([rosetta/05](rosetta/05-radar-views-hud.md) F5-F8). N6 gets the least from OpenTM2.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Keep the planned order (OPPONENT AI fix, RADAR rows, COLOUR FEATURES). It is also the order of how well each
    item is prepared.
  - [ ] Put each pilot's in-game reads into the chain's test plan.
- **Effort:** the first two items are likely S each, instead of research plus build.
- **Confidence:** medium.

### N4. OPPONENT AI fix: DEBUG freeze and no-driving rows really stop the AI

- **OpenTM2:** the PS1 gates each computer car's whole update through one predicate, `aiCarShouldUpdate`. OpenTM2
  overrides it to force updates in AI-versus-AI matches (`src/vplus/fixes.c:4804-4809`)
  ([03](subsystems/03-hybrid-decomp.md), [10](subsystems/10-vplus-fixes-balance-ai.md)). Its menu hold
  (`src/net/game_tm2.c:1714`) feeds neutral input to a human car only, so it is no model for the AI
  ([08](subsystems/08-ui-options.md)).
- **In the PC exe ([rosetta/02](rosetta/02-ai-and-difficulty.md) F13-F15):** the cause is found, in three parts.
  1. Every OPPONENT AI row except INFIGHTING acts only when the mod's mode byte `[0xE127C4]` is 3 and the settings
     mode `[0x624EA8]` is 1 (the predicate at `0xE1769A`). In a Challenge Match (settings mode 3) the rows do nothing.
  2. FREEZE ALL is the only row that skips the whole AI update (the call at `0x4591B2`).
  3. NO ATTACKING and NO DRIVING block only the calls the mod rerouted. The fire timers set the fire byte
     themselves, and direct calls to the driving routine `0x418CF0` remain.
- **A catch in that mode:** in exactly that configuration (mode byte 3, settings mode 1), the mod's opponent-cap tail
  `0xE12E5A` writes 0 to the computer-car count `[0x624EAA]` ([rosetta/06](rosetta/06-car-slots-and-car-files.md)
  F13, [rosetta/08](rosetta/08-players-cars-and-match-rules.md) F12), and choosing mode byte 3 also sets the level to
  lab level 9 (`0xE12A8C`-`0xE12A95`). Apart from a path that writes the count itself (a one-opponent set-up at
  `0x4761BB`, after the mod's `0xE13E32`), the rows may never meet a computer car. So the predicate's sense may be the
  main bug.
- **Reuse:** knowledge. The pilot has done the mapping.
- **Next steps:**
  - [ ] Before building, read the computer-car count `[0x50C2B0]` with the mod's mode at 3 in a tournament (settings
    mode 1). A 0 there makes the predicate's sense the main bug.
  - [ ] The predicate at `0xE1769A` is exactly 17 bytes (`cmp; jne; cmp; ret`), so the researched 17-byte in-place
    fix very likely rewrites this mode test (an inference). What remains are the open paths: for NO ATTACKING the
    fire-byte writes `0x423A3C`, `0x423D7B`, `0x424C90` and `0x428205` and the fire-roll call `0x424C94`; for NO
    DRIVING the calls at `0x4221A7` and `0x4277E2`. A fix at one site misses the others.
  - [ ] Fix the predicate so the rows also act in Challenge Matches, or make the mode test explicit.
  - [ ] NO ATTACKING: clear the fire bytes `rec+0x5B` and `rec+0x5D` right after the update at `0x4591B2`.
    NO DRIVING: gate every path to `0x418CF0`, or clear the computer car's control block after the update (its PC
    offset is still to find; by the PS1 layout it starts near `rec+0x41`).
  - [ ] Check with the kit: for 300 frames, positions `rec+0x728`-`rec+0x730` and the fire bytes stay constant
    (records `0x880` bytes apart from `0xE2110C`).
- **Effort:** most of the research is done: one build (S) plus the scripted check, once the count is read and the NO
  DRIVING control block is located (or every path to `0x418CF0` is gated instead).
- **Confidence:** high for the code; the behaviour still needs the in-game check.

### N5. RADAR colour rows: frame, box, dots

- **OpenTM2:** the radar rule and record shape (two `0x370`-byte records, 12 dots of two lines each) were the search
  keys that located the PC radar. Its settings preview gives defaults: frame (37, 150, 36) at half opacity, box
  (17, 38, 5), Mr. Slam's dot purple (`src/ui/options.c:7273`, `:7310-7311`). Mod characters carry a `radar_color`
  (`assets/mods/characters/_TEMPLATE/GUIDE.txt:127`); team colours are at `src/ui/options.c:1677`
  ([09](subsystems/09-ui-modes-local-play.md), [08](subsystems/08-ui-options.md)).
- **In the PC exe ([rosetta/05](rosetta/05-radar-views-hud.md) F4-F8):** the known problem "radar colours untraced"
  is solved.
  - Dots: one colour case per car type in the switch `0x436CB1`-`0x436F4A`, with RGB as byte immediates. The mod's
    own radar copies the line colour (`0xE1FC7B`), so one change covers both radars.
  - Box and frame: immediates at `0x4368B2`, `0x4368C0` and `0x4368CE` (box) and `0x4368D0` and `0x4368DE` (frame),
    in the radar set-up `0x4367F4`. The box is (17, 38, 5), exactly OpenTM2's.
  - The frame is set up but never drawn by the stock code (record `+0x18`), so a FRAME row needs a new draw call.
  - Dark Tooth's dot is black on a dark box.
  - Do not copy OpenTM2's dot colours blindly: its preview calls Mr. Slam's dot purple, but on the PC Mr. Slam's is
    yellow (200, 200, 0) and the purple (160, 5, 200) is Shadow's (F5). OpenTM2 has no PS1 colour table.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Read the box, frame and dot bytes in game and take screenshots; the pilot's Next steps list the addresses.
  - [ ] BOX row: write record `+4..+6` after the init, from the mod's pre-set-up wrapper `0xE1E980` (it jumps to
    the init at its end), or patch the immediates.
  - [ ] DOTS row: the plotter writes each dot's colour every frame from its type's case, so patch those immediates
    or replace the switch at `0x436CB1` with a mod table (F5).
  - [ ] FRAME row: add a draw of record `+0x18`. ORIGINAL keeps the stock look: no frame.
  - [ ] Give Dark Tooth a visible default.
- **Effort:** from "trace first" to S for box and dots, plus S for the frame.
- **Confidence:** high for the code; the colours on screen are still to confirm.

### N6. COLOUR FEATURES: tunnel lamp on walls and road; scenery fire; LA explosion column and ledge flames

- **OpenTM2:** no colour features. Useful knowledge and tools:
  - `tools/disc/extract_images.py --pc <folder> --all` writes every image of an installed PC game as PNG, with a
    gallery of pack index, size and texture-memory place (`tools/disc/extract_images.py:1-13`, `:58-60`; MIT). It is
    the fastest way to find the lamp, road, scenery-fire and explosion textures
    ([07](subsystems/07-assets-disc-uibuild.md)).
  - The PS1 colour rule: a vertex colour multiplies the texel, 128 neutral, up to twice as bright
    ([05](subsystems/05-rendering-patches-late.md)). The same rule fits tinting walls and road with a lamp colour.
  - A palette recolour that stays safe for see-through pixels writes `0x0421` instead of `0x0000`, because `0x0000`
    means see-through ([07](subsystems/07-assets-disc-uibuild.md)).
- **In the PC exe:** Los Angeles' events (its quake) run in `0x4116B0` on records at `0x4F0420`
  ([rosetta/03](rosetta/03-weapons-and-specials.md) F14). A lead for the explosion column, not confirmed.
- **Reuse:** tooling.
- **Next steps:**
  - [ ] Review `extract_images.py` and its three helpers, copy them into the mod's tools, and run them with
    `python -I` on the owner's PC. Keep the output local.
  - [ ] Tag the textures of the tunnel lamps, the road, scenery fire and LA's column.
  - [ ] Check whether scenery fire uses the older-format graphics that HUE SWAP skips.
- **Effort:** a small saving on finding textures. The drawing changes are the mod's own work.
- **Confidence:** medium for the tool; low for the LA lead.

### N7. Fire F2: fire glow reach

- **OpenTM2:** no dynamic lights and no glow ([FEATURE_GAPS.md](FEATURE_GAPS.md) section 2). The only related fact:
  the PS1 effect-sprite pool holds 150 sprites of 48 bytes (`src/vplus/interp.c:83-84`), and new explosions are
  skipped while it is full (`src/vplus/killcam.c:693-696`). The PC pool is not located.
- **Reuse:** none.
- **Next steps:**
  - [ ] Nothing from OpenTM2. If longer reach means more emitters, locate the PC effect pool first.
- **Effort:** no change.
- **Confidence:** high that OpenTM2 does not help.

### N8. Fire F3: SMOKE rows (darker, see-through)

- **OpenTM2:** PSY-Z's blend facts ([05](subsystems/05-rendering-patches-late.md)). If the PS1 smoke uses the
  subtract blend (back minus front), a copy needs reverse-subtract blending, which 1997 fixed-function Direct3D may
  lack. Stand-ins for "darker and see-through":
  - multiply: source factor ZERO, destination factor INVSRCCOLOR, which gives back x (1 - front);
  - half blend: back/2 + front/2, with dark texels.

  OpenTM2 does not record which blend the PS1 smoke uses. Its polygon trace switch (`TM2PC_POLY_TRACE`,
  `src/runtime/gpu.c:247`) could read it on the PS1 build.
- **In the PC exe:** the Direct3D dispatcher draws each primitive code with its own draw call
  ([rosetta/07](rosetta/07-draw-order-and-depth.md) F14). The smoke's blend state is not located.
- **Reuse:** technique to port.
- **Next steps:**
  - [ ] Find the render states set before smoke is drawn: watch the `SetRenderState` calls around the dispatcher
    `0x4B67D0`.
  - [ ] Add SMOKE rows: ORIGINAL (additive), DARK (multiply), HALF (half blend with dark texels).
  - [ ] Optional, with the owner's approval to run OpenTM2: trace the PS1 smoke blend.
- **Effort:** unchanged (S-M), with fewer blind attempts at the blend.
- **Confidence:** medium.

### N9. Fire F4: napalm and missile trails

- **OpenTM2:** where the PS1 draws trails: `streaksDraw` (streaks, arcs, flames), `fxSpritesDraw`, and the napalm and
  missile code ([09](subsystems/09-ui-modes-local-play.md), [02](subsystems/02-recompiler-runtime.md)). No PC
  addresses.
- **In the PC exe:** the projectile pool, 16 records of `0x4BC` bytes at `0x4F11DC`, uses the PS1 type codes: 10 fire,
  11 homing, 12 power, 14 freeze, 15 napalm ([rosetta/03](rosetta/03-weapons-and-specials.md) F5, F6). The trails are
  probably spawned from these records' update code (not traced).
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Follow the projectile update from the 13 spawn functions (`0x413F4C`-`0x4146F8`) to its effect spawns, by
    type code.
  - [ ] Recolour through the FIRE SPRITES path.
- **Effort:** a small saving.
- **Confidence:** low to medium.

### N10. Fire F5: car fire and Dark Tooth's head fire

- **OpenTM2:**
  - The image extractor (N6) reads the car texture packs with `--all`, which fits the planned scan of about 20 car
    files. The mod's `RC_` textures use the same "TCPM" container
    ([rosetta/06](rosetta/06-car-slots-and-car-files.md) F23), so the reader should take them too (untested).
  - A burning car has a burning flag and a burn timer. OpenTM2's test switch holds them on every car and logs the
    health (`TM2PC_TEST_BURN`, `src/profile/feat_hooks.c:743-756`); the same hold would give a steadily burning car
    for visual tuning ([14](subsystems/14-profiles-feats.md)).
  - Burning wrecks: the PS1 keeps a computer car's burning wreck only while its target is within 4320 of it
    (`src/vplus/fixes.c:8418-8422`). When OpenTM2 pointed computer cars at each other, their wrecks vanished at once.
- **In the PC exe:** the projectile hit code sets a player's burning flag (car `+0xB4`) at `0x4128BE`; the burn
  countdown was not traced. The napalm spawns' projectile `+0x46` = 100 is not a burn time: its only reader moves the
  shot along its third coordinate ([rosetta/03](rosetta/03-weapons-and-specials.md) F6, Not found / open).
- **Reuse:** tooling.
- **Next steps:**
  - [ ] Run the extractor on the `CARSDB` packs and the `RC_` files; tag the fire textures per car.
  - [ ] Add a DEBUG keep-burning row for tuning: hold the burning flag.
  - [ ] Test whether the mod's INFIGHTING row makes burning wrecks vanish early (the 4320 rule). That would also cut
    the CAR BURNING glow short.
- **Effort:** a small saving on the scan.
- **Confidence:** medium.

### N11. Resume Session B coordination

- **OpenTM2:** nothing; this is project process.
- **Reuse:** none.
- **Next steps:**
  - [ ] Optional: point Session B at [rosetta/06](rosetta/06-car-slots-and-car-files.md) and F9 below, which concern
    its converters.
- **Effort:** no change.
- **Confidence:** high.

### N12. Two-PC online test

- **OpenTM2 (tooling ideas):**
  - A build gate: an FNV-1a hash of the whole exe, refused by the lobby on a mismatch (`src/net/lobby.c:93-114`,
    `:721-723`).
  - Per-frame hashes of the car records, reporting the first differing frame and field; negative controls, where one
    deliberate difference proves the check works; a lag, jitter and loss test matrix
    ([12](subsystems/12-netcode.md), [16](subsystems/16-tests-qa-perf.md)).
  - Two copies on one PC, compared from the battle start (`tools/test/net_lockstep.py`).
- **In the PC exe:**
  - The DirectPlay session allows 8 players and sets host migration and keepalive. The mod puts its tag in
    `dwUser3` and checks it when joining ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F14).
  - A network match has only the DirectPlay players, no computer cars. Each player record holds its DirectPlay id at
    `+0x894` (F15).
  - `rand()` is reseeded from each PC's clock at every battle start, and no seed exchange was found
    ([rosetta/05](rosetta/05-radar-views-hud.md) F1). So the stock netcode probably sends state, not only inputs. A
    record hash then means something only for the fields the netcode keeps equal.
  - The far view most likely stops in network games because of a test that looks stock (F4 below).
- **Reuse:** tooling.
- **Next steps:**
  - [ ] Before the test, both PCs print the exe hash and a game-data fingerprint; do not start on a mismatch.
  - [ ] On both PCs, log each player record's position and health with the match clock `0x58A944`; compare offline
    for drift.
  - [ ] Add the far-view and host-flag reads (N2) and one run with traffic shaping.
  - [ ] Read the seed (`[0xC85BC0] + 0xC`) on both PCs at a battle start (rosetta/05, Next steps).
- **Effort:** S more for the logging; it shortens the diagnosis of any failure.
- **Confidence:** high for the tools; medium for the reading of the netcode.

### N13. Research the game's own difficulty system

- **OpenTM2:** the difficulty byte (settings `+36`, 0-2; `src/ui/options.c:130`). The level formulas: fire interval
  `(80 - 4*level) >> diff`, AI strength `3*level`, waits `(8 - level)*60` (`docs/ARENA_LOADING.md:81-84`). The
  computer drivers' personality fields (`src/mods/mods.c:175-189`) ([10](subsystems/10-vplus-fixes-balance-ai.md),
  [15](subsystems/15-mods-system.md)).
- **In the PC exe ([rosetta/02](rosetta/02-ai-and-difficulty.md)):** the system is mapped.
  - The difficulty byte is `0x624ED0` (settings `0x624EA8` `+0x28`; 0 Easy, 1 Medium, 2 Hard). setDifficulty
    `0x45B370` copies it to `0x502F98` at match start. Its getter `0x45B3DC` is called from 22 places.
  - A performance percent of 75, 120 or 140 scales every computer car's acceleration, steering and route speed.
    OpenTM2 does not document this one.
  - Fire interval `(300 - 4L) >> min(D, 2)`: the PS1's shape, where OpenTM2 gives `(80 - 4*level) >> diff`. Which
    base the PS1 really uses is open (rosetta/02 F4 rates this medium).
  - Fire chance `17 + 3L + 12D` for the eight default cars. Roadkill and Shadow start at 30, Warthog at 22 and
    Mr. Slam at 20; Sweet Tooth, Minion and Dark Tooth get a fixed 80. Level and mode bonuses come on top, capped at
    100 (F5).
  - Fire timers `(8 - L)*60 + 180` and `+ 120`. They depend on the level, not the difficulty.
  - Other difficulty branches (F16): the braking estimate (/8 on Easy, /2 on Medium), an action only on Medium and
    Hard, New York's straight-chase chance 1/16, 1/8 or 1/4, and Easy-only code for Mr. Slam. On Easy the tournament
    also stops after Amazonia (F1).
  - The personality fields of every car ([rosetta/01](rosetta/01-car-stats.md)).
- **Reuse:** knowledge. The research is largely done.
- **Next steps:**
  - [ ] Run the pilot's in-game reads: the difficulty byte in the menu and in a match, the percent at
    `rec+0x4EC+0x76`, the fire interval `0x4FFED8`, the fire chance `rec+0x83E` and the mood fields.
  - [ ] Settle 300 against 80, and whether the PS1 has the percent table, in the decomp (planned handoff H01; see
    the [handoff list](README.md#handoffs)), if the owner approves access.
  - [ ] Write up the system as the input to F2.
- **Effort:** from an open research task (L) to one kit session plus a write-up (S).
- **Confidence:** high for the code; the in-game reads are pending.

### N14. Scripted driver plays matches against the CPU, with metrics

- **OpenTM2:** no bot that plays like a human ([16](subsystems/16-tests-qa-perf.md)), but ready parts:
  - A stuck rule: a car that moved under 120 units in 45 VBlanks backs out turning for 90, drives forward turning for
    40, and tries the other side after 4 tries (`src/runtime/hle.c:25-33`, `:68-80`).
  - Input scripts timed by frame, not by wall clock (`src/runtime/hle.c:92-93`).
  - A match schema: per car kills, deaths, place, damage and lives; per kill the victim, killer, attack and seconds
    (`src/profile/feats.h:105-113`, `:122-125`), with kill-credit rules and attack codes 0-13
    ([14](subsystems/14-profiles-feats.md)).
  - A rating ladder to compare AI settings, OpenSkill's `rate()` (`tools/master/ranked_stats.c:177-218`;
    [13](subsystems/13-master-server-ranked.md)).
- **In the PC exe:**
  - Deaths: `carDestroyed` (`0x45A39C`) reads the killer at stats `+7`. The mod's kill feed already hooks the death
    paths next to its calls (`0x458A67`, `0x45A103`, `0x4595E7`, `0x45A365`) and reads the same field
    ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F6 and the mod's changes).
  - Damage: `0x4210E4` takes the victim id, amount, direction, type and attacker
    ([rosetta/03](rosetta/03-weapons-and-specials.md) F16).
  - Round end: the won flag `0x502F94`, the event queue `0x58A91C` and the match clock `0x58A944` in ticks
    ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F7-F9).
  - Records: players are `0x898` bytes from `0x5030A8` (health `+0x1D8`, position `+0x6E4`); computer cars are `0x880`
    bytes from `0xE2110C` (health `+0x58C`, position `+0x728`) ([rosetta/02](rosetta/02-ai-and-difficulty.md) F14).
  - Repeat runs: `rand()` (`0x4899C2`) is seeded from the clock at `0x457574`, `0x457780` and `0x457C99`
    ([rosetta/05](rosetta/05-radar-views-hud.md) F1). LA's quake finale can be skipped by a retail bug, present on
    the PC too ([rosetta/03](rosetta/03-weapons-and-specials.md) F14).
- **Reuse:** technique to port, plus tooling.
- **Next steps:**
  - [ ] Log kills from the existing kill-feed hooks into a ring buffer the kit reads (victim, killer, frame).
  - [ ] Port the stuck rule into the PowerShell driver; navigate by the level's route points (N18).
  - [ ] Output OpenTM2's per-car and per-kill fields, plus damage taken and time alive.
  - [ ] For repeatable runs, a test-mode patch with a fixed seed at the three seeding sites (planned handoff H08; see
    the [handoff list](README.md#handoffs)).
- **Effort:** M-L overall. The schema, the stuck logic and the kill credit are ready designs, which saves about S.
- **Confidence:** medium.

### N15. Level guides, tactics and AI notes per level; a harder AI

- **OpenTM2:**
  - Route lessons from its secret-arena work: walled chutes, little run-out at edges, chasing off roofs, and the
    cascade after one car falls; fixed with hold points and lane caps (`docs/SECRET_ROUTES.md`;
    [11](subsystems/11-vplus-features-routes-hud.md)).
  - 5-8 "hill spots" per arena, one in each main area (`src/vplus/hill_spots.c:1-12`).
  - AI changes that could make a harder AI: computer cars unjam (`src/vplus/vplus.c:143-145`) and burn in lava like
    players (`:139-140`); more in [10](subsystems/10-vplus-fixes-balance-ai.md).
- **In the PC exe:** the AI's level rules on Paris, New York, Antarctica and Hong Kong
  ([rosetta/02](rosetta/02-ai-and-difficulty.md) F12). Each arena's counts, start points, teleporters, hidden health
  spot, fall heights and chase setting ([rosetta/04](rosetta/04-levels-and-routes.md) F1-F13).
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Use one guide template per arena: rosetta/04's facts, OpenTM2's hill spots as the areas, and the level rules.
  - [ ] Once N14 measures a baseline, try F2's levers arena by arena.
- **Effort:** a small saving on research for each level.
- **Confidence:** medium.

### N16. Enemy prototype vehicles

- **OpenTM2:** stat keys with offsets and safe ranges around the 15 stock cars (`src/mods/mods.c:137-153`: "a mass of
  100 doubles a human's damage; above it spin-outs turn around"), the AI keys (`:175-189`), and a character's own
  numbers laid over its base car's after set-up (`portCarProfile`, `src/vplus/mod_cars.c:13-16`)
  ([15](subsystems/15-mods-system.md), [17](subsystems/17-windows-release-binary.md)).
- **In the PC exe:**
  - Every stat is an immediate in the stats switch `0x43846C`. 23 of 24 fields sit at OpenTM2's offsets;
    acceleration sits at `+0xA8` ([rosetta/01](rosetta/01-car-stats.md)).
  - The mod already hooks the switch's shared tail (`0x438547`). For an extended car whose record has flag bit 0 set,
    the hook already copies the record's armor and top speed into the stats block
    ([rosetta/06](rosetta/06-car-slots-and-car-files.md) F22).
  - Specials: recharge and the most specials sit in the weapon-block set-up, with a shared tail at `0x4381BC`; each
    shot's damage is pushed as an argument ([rosetta/03](rosetta/03-weapons-and-specials.md) F3, F5-F7).
  - AI: a fire-chance base per type in `0x4102F4`, and the melee set `0x45B3FC` (rosetta/02).
  - Limits: at most 9 opponents on most paths; one car per type in a match; two cars on the same base never meet on
    the local selection paths (network car picks were not checked)
    ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F3, F12; rosetta/06 F22).
- **Reuse:** technique to port: override after set-up.
- **Next steps:**
  - [ ] Extend the tail hook to copy every stats field from the record or a mod table, within OpenTM2's ranges.
  - [ ] Add a DEBUG page or an INI file to change a test enemy between matches.
  - [ ] Check with the kit: player cars at `0x5030A8 + 0x138 + offset`, computer cars at `rec+0x4EC + offset`.
- **Effort:** the mechanism is one build (S), partly built already; after that, data changes need no rebuild.
- **Confidence:** high for the stats; medium for the specials.

### N17. Prototype test levels

- **OpenTM2:** the route files (`TERRAIN\<stem>.PTS`, `.GRP`, `.RMP`) and their limits: 140 route points, 35
  sections, 225 surfaces, 15 start points. Readers and a replica of the section lookup
  (`tools/routes/roof_tops_grp.py:1-25`). Route generators with a trip simulator (`tools/routes/cyburbia.py`,
  `tools/routes/roof_tops.py`). A mod-arena design that plays a spare level number with Holland's rules
  (`src/mods/mod_arena.c:1-14`) ([11](subsystems/11-vplus-features-routes-hud.md),
  [15](subsystems/15-mods-system.md)). It has no writer for new arena shapes.
- **In the PC exe ([rosetta/04](rosetta/04-levels-and-routes.md)):**
  - The same files and layouts. The route walk and the section lookup match OpenTM2's replicas line for line.
  - The mod already has lab levels: level 9 and levels 13-20 load `TERRAIN\LABn.*` and `LEVELDB\LABn.*` with
    Holland's sky, chase byte and start list (F14). Their counts are fixed in code: 58 route points, 7 sections, 8
    surfaces. The 7 is never read (the GRP's own count byte is), so only 58 and 8 bind a lab route.
  - Unlike OpenTM2's mod arena, the mod does not wrap the level getter `0x474508`, so every per-level rule sees 9 or
    13-20, not Holland's 7. For the AI this matters: on levels 13-20 both fire timers fall below 0, so a lined-up car
    fires every frame, and the fire chance rises by 3 per level (17 + 3L = 56-77 for the default cars before
    difficulty, capped at 100).
    OpenTM2 makes its mod arena answer 7 for exactly this reason (`src/mods/mod_arena.c:8-10`, `:280-285`).
  - The loaders always copy the full file size, so short files must be padded.
  - A reader, `terrain_dump.py`, is ready but untested on real files.
- **Reuse:** knowledge plus tooling.
- **Next steps:**
  - [ ] Write a flat test route with OpenTM2's generator method: Holland's counts, or the lab counts read from a file.
  - [ ] Pad the files to 3360, 6036 and 6300 bytes; check them with `terrain_dump.py`; load them as `LAB1`.
  - [ ] Before any AI test on a lab level, add a hook on the level getter `0x474508` that answers 7 for lab levels
    (OpenTM2's mod-arena trick; first check which callers must still see the real number, such as the mod's lab
    loader and name hooks), or at least the fire-timer clamp (F2).
  - [ ] For new shapes, start from Holland's model files; a model writer is F9 work.
- **Effort:** routes M (they were L, with the format research); new geometry stays L-XL.
- **Confidence:** high for the formats; medium for moving the generators over.

### N18. Level structure study

- **OpenTM2:** the readers above; per-level sprite lists from `extract_images.py` run without `--all`
  ([07](subsystems/07-assets-disc-uibuild.md)); probes worth copying: route dumps, arena extents, a ground-height grid
  ([16](subsystems/16-tests-qa-perf.md)).
- **In the PC exe ([rosetta/04](rosetta/04-levels-and-routes.md) F1-F13):** all 11 arenas' counts, start points, sky,
  chase setting, teleporters, health squares and fall heights.
- **TM1 coverage:** only the TM1 arenas TM2 carries (Cyburbia, Roof Tops) and the Jet Moto course (Suicide Swamp,
  `src/vplus/secret_routes.c:9`). Other TM1 levels need TM1's own files.
- **Reuse:** tooling.
- **Next steps:**
  - [ ] Run `terrain_dump.py` on the PC `TERRAIN` folder (11 stems). Keep the output local; fix the reader against
    the in-game reads.
  - [ ] Combine it with the mod's offline level renderer for heights and angles: the geometry is in the level model
    files, not in `TERRAIN`.
  - [ ] Read the loaded tables in game and compare them byte for byte with the files.
- **Effort:** from L to M.
- **Confidence:** high.

## Not done (D1-D11)

### D1. Tunnel road seam

- **OpenTM2:** four seam causes it met and fixed ([04](subsystems/04-rendering-core.md),
  [05](subsystems/05-rendering-patches-late.md); patches in `third_party/patches/`):
  - texels from outside the polygon: clamp the texture coordinates, and inset texture cells by half a texel
    (`psyz-12-precise-vertices.patch`, `psyz-10-texture-hd.patch`);
  - hairline gaps between meshes: grow opaque polygons 0.3 pixel along their edges
    (`psyz-16-seam-edges-cutouts.patch`);
  - near-polygon cutting (`src/vplus/precise.c:1-9`);
  - T-junction cracks, hidden by a clear colour that matches the surface (`src/vplus/fixes.c:8348-8361`).
- **In the PC exe:**
  - Ruled out: the PS1's near cutting does not exist on the PC; it clips in 3D with floats instead
    ([rosetta/07](rosetta/07-draw-order-and-depth.md) F11). The `TERRAIN` data does not draw anything
    ([rosetta/04](rosetta/04-levels-and-routes.md)).
  - Still possible: a polygon whose largest depth is 1.0 scaled unit or less is dropped before clipping (`0x48F0FF`).
    Bilinear filtering is chosen per texture (flag `+0x2C` in the texture records at `0xE40000`; state `0xC84FAC`), so
    colour bleeding is possible. Gaps between meshes drawn separately, and T-junctions in the level data, remain
    possible too.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Read the filter state while the seam is on screen. In a test build, force point filtering on the tunnel
    textures: does the line go?
  - [ ] Set the clear colour to magenta in a test build: a crack then shows magenta.
  - [ ] If it is bleeding, inset the road's texture coordinates by half a texel.
- **Effort:** each test is S; two of the suspected causes are gone.
- **Confidence:** medium.

### D2. HUD TEXT colour on front-end menus

- **OpenTM2:** the PS1 tints text through the font's sprite template, RGB at `+4` (`src/vplus/fixes.c:259-271`), as
  texel x colour / 128 (`src/ui/gamefont.c:127`). The menus ask for orange (255, 161, 0)
  ([08](subsystems/08-ui-options.md), [09](subsystems/09-ui-modes-local-play.md)).
- **In the PC exe ([rosetta/05](rosetta/05-radar-views-hud.md) F18, F19):** `fontSetColor` (`0x452D28`) is an empty
  function: its 15 callers pass a font and a colour, and nothing applies it. So the stock PC font code has no
  per-call tint to reuse. This alone does not explain D2: 5 of the 15 calls come from the in-match HUD, where the
  mod's HUD TEXT colour works. D2's blocker is still the front end's 2D letter path. Two routes:
  - Point the 15 five-byte calls at a mod function that stores the colour, and apply it where the font is drawn
    (`0x45222C`; font functions `0x4519F0`-`0x452850`). The calls also tell which colour each screen wanted. Do not
    patch `0x452D28` itself: the font set-up shares its `ret`.
  - Or rewrite the font palette entries 230-255, set at `0x452A9F`-`0x452D16`. Whether front-end letters take their
    colour from there is a low-confidence lead.
  - A working tint would also apply the menus' requested orange, so ORIGINAL must keep today's look.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Take screenshots of a front-end menu and of the HUD: which colours do the letters show? Reading
    `0x502818`-`0x50281F` cannot answer this: those per-font bytes are written but never read directly (F19).
  - [ ] Prototype the palette route on one menu, then the call-site route.
  - [ ] Check ORIGINAL: front-end screenshots unchanged with the row off.
- **Effort:** from blocked to S-M if one of the two routes works; the palette route rests on a low-confidence lead.
- **Confidence:** high for the empty function; low for where front-end letters get their colour.

### D3. Fullscreen checks of x96n-x96p

- **OpenTM2:** scripted window changes for tests (`TM2PC_TEST_RESIZE`, `src/runtime/gpu_psyz.c:433-437`;
  [16](subsystems/16-tests-qa-perf.md)); borderless as the default window kind (`src/settings.c:68`, where
  `window_mode = 1` is borderless by the names at `:222`).
- **Reuse:** tooling.
- **Next steps:**
  - [ ] Run the TEXT and HUD screenshot set in the fullscreen exe.
  - [ ] Add a scripted mode switch to the kit if the checks repeat.
- **Effort:** no change.
- **Confidence:** high.

### D4. Online rows of x96d-x96p need two PCs

- **OpenTM2:** the same tools as N12. `tools/test/net_lockstep.py` compares two copies' logs from the battle start;
  x96d-x96g already passed one-PC two-window tests.
- **Reuse:** tooling.
- **Next steps:**
  - [ ] Use N12's hash check, logs and reads on the two-PC run.
  - [ ] Add record logs to the one-PC two-window runs before each online build.
- **Effort:** no change to the test itself; faster diagnosis.
- **Confidence:** medium.

### D5. Random names from the owner's list

- **OpenTM2:** the game's own screens fit the first 16 letters of a name, the target panel 15
  (`docs/MODDING.md:119-121`). Nothing on name lists.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Check each name on the list against those limits where the game's font draws it.
- **Effort:** no change.
- **Confidence:** medium.

### D6. Hide the 200% TEXT SIZE option

- **OpenTM2:** its HUD size stops at 150% (`src/settings.c:132-134`). Unavailable rows show as locked, with a
  one-line reason (an example at `src/ui/options.c:5671-5672`).
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Hide 200%, or lock it with a reason; keep AUTO.
- **Effort:** no change.
- **Confidence:** high.

### D7. Head-On Thumper wheels that turn (replaced by F9)

- **OpenTM2:** wheels, guns and special objects are found by node number in the base model, so an imported model
  must keep the base car's node numbers ([15](subsystems/15-mods-system.md)). Wheel placement comes from stats
  `+0x42`, `+0x48`, `+0x4E` and `+0x50`.
- **In the PC exe:** the model node walker `0x49EEE0` has 16 node kinds, not decoded
  ([rosetta/06](rosetta/06-car-slots-and-car-files.md) F6).
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Fold into F9: decode the node kinds and map Thumper's wheel nodes.
- **Effort:** no change now.
- **Confidence:** medium.

### D8. Head-On Thumper gun positions

- **OpenTM2:** it does not document these fields. The pilot found them in the PC's gun code, inside the stats block
  that OpenTM2 mapped.
- **In the PC exe ([rosetta/03](rosetta/03-weapons-and-specials.md) F18):** the machine guns fire from a per-car
  offset in the stats block, not from a model node: x, y and z at `+0xD4`, `+0xD6` and `+0xD8`, with x mirrored on
  alternate shots. The stats switch writes these per car (Sweet Tooth (-36, 75, 9), Minion (-18, 105, 27), Thumper
  (-27, 60, 8)). Pickup missiles launch at the car's z + stats `+0x44` + 8, and `+0x44` is per car too (0 for Axel
  to 66 for Minion; Thumper 18), so an imported car may need it set as well. The mod's stats tail hook runs after
  these writes, so it can override them. Today it copies only armor and top speed, and the 64-byte record has no free
  field ([rosetta/06](rosetta/06-car-slots-and-car-files.md) F22), so the new values need a side table.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Set the test car's three offsets (and `+0x44` if needed) through the stats tail hook (as for N16), from a
    side table, instead of a T0-only code cave.
  - [ ] Confirm in game that the shots leave from the new place.
  - [ ] Special-weapon launch points are not covered; find them per special.
- **Effort:** likely S, instead of a dedicated cave.
- **Confidence:** medium (the pilot rates F18 medium).

### D9. How Head-On, Harbor City and Rogue Trip cars enter the real game

- **OpenTM2:** a mod car is built on a base car, taking its stats, special, sounds and hit box, with its own model and
  textures (`src/vplus/mod_cars.c:1-19`). True new car slots took decomp-scale work: car groups, texture banks and
  per-car tables ([03](subsystems/03-hybrid-decomp.md), [10](subsystems/10-vplus-fixes-balance-ai.md),
  [15](subsystems/15-mods-system.md)). Its lesson: a second car of one type without its own tables breaks (it is
  invisible, takes no pickups and drives through walls). OpenTM2's mod cars also go further than a base car: each
  loads through its own load group (`src/vplus/mod_cars.c:18-19`, `:344-347`), characters carry their own stats,
  hit box, special recharge and radar colour (`:13-17`), and with the decomp's car groups in the build two cars of
  one type can play (`src/vplus/cars.c:71-78`). Those extras rest on decomp work and do not port as code.
- **In the PC exe ([rosetta/06](rosetta/06-car-slots-and-car-files.md)):**
  - The mod already uses the base-car idea: car numbers 15-63, 64-byte records at `0xE1B000`, model ids
    `0x14xx`-`0x1Dxx` remapped to the base type when the model is installed (F22). 16 records are filled in. The
    stats tail hook `0xE11700` copies only a record's armor and top speed (when its flag bit 0 is set).
  - A new car also needs its bit in the roster masks at `0xE12BEC` for each mode where it should appear (F11).
  - Not yet driven by the record: the winner movie (a 14-entry table), the HUD name (by type), the password (cars
    0-11 only) and the line-up and car-select cards (F15-F20).
  - Two cars on the same base never meet in one match on the local selection paths: carIsSelectable's same-car test
    `0xE117C0` compares base types and rejects the second (with model ids remapped to the base type, both would share
    one type's tables). Network car picks were not checked.
  - A true 16th type touches every list in the pilot's roadmap section.
- **Reuse:** technique to port. The base-car method is already in use.
- **Next steps:**
  - [ ] Decide: base-car extended cars (recommended) over replacing stock cars or a true new type.
  - [ ] Per car: the record, a `.DPC` with that model id, a `.TPC`, the picture and the roster bits; then the four
    gaps above.
  - [ ] Read the model and texture totals (`[0x9F6918]`, `[0x9F691C]`) in a match with the most cars.
- **Effort:** M per car on the base-car route; XL for a true new type.
- **Confidence:** high.

### D10. Rogue Trip cars: car-select picture, see-through rotor and fan cards, one-sided fins

- **OpenTM2:** see-through texels are colour 0 (`0x0000`). Before export, give them their neighbours' average colour,
  so filtered edges do not turn dark (`src/assets/uibuild.c:2280-2299`). Smooth cut-out edges
  (`psyz-16-seam-edges-cutouts.patch`); the texture file layout and colour order
  ([07](subsystems/07-assets-disc-uibuild.md), [04](subsystems/04-rendering-core.md)). One-sided fins: not covered.
- **In the PC exe:** the CAR INFO picture comes from the extended record's picture field (`+0x30`) through the hook
  `0xE11DC0` ([rosetta/06](rosetta/06-car-slots-and-car-files.md) F14, F22). The car-select cards are scene objects
  not yet traced (F19). Filtering is chosen per texture (see D1).
- **Reuse:** knowledge plus tooling.
- **Next steps:**
  - [ ] Add the edge-colour fill to the converter for rotor and fan cards.
  - [ ] Set the picture through the record field.
  - [ ] Trace the car-select scenes (`SHELLDB1\CARSDS`, `AICARSDS`, `CARCARDS`) for the card.
  - [ ] One-sided fins: test whether the PC culls back faces for these polygons.
- **Effort:** small savings.
- **Confidence:** medium.

### D11. Car flicker exact-sort fix

- **OpenTM2:** it names the cause. A polygon's slot is its deepest depth shifted by its mesh's shift, so a car spans
  only about 25 slots, and parts that share a slot swap as the car turns (`src/vplus/precise.c:17-22`). It has two
  fixes, for different scenes: 4x finer slots for the car-select car (`precise.c:66-74`; `src/ui/options.c:15372`,
  `:15479`), and a depth buffer for each view's 3D table (`src/runtime/gpu.c:97-101`, `:720`). The depth buffer
  pushes each slot a quarter depth unit farther, so near-ties go to the nearer slot (`gpu.c:387-392`;
  `docs/RENDER_PLAN.md:306-309`). Only the podium scene sends ties inside a slot to the later polygon
  (`gpu.c:378-386`, switched on by `src/vplus/podium.c:507-512`), a rule added because Outlaw 2's side guns and the
  door under them swapped every frame.
- **In the PC exe ([rosetta/07](rosetta/07-draw-order-and-depth.md) F4-F10):** the same cause, constant for constant.
  The slot function `0x48F798` is OpenTM2's formula; Direct3D draws slot 4095 first; inside a slot the newest
  primitive is drawn first. Two fix options:
  - **Option A, finer slots:** several dozen constants, some in the mod's own code. Two tables of 16384 slots need
    128 KB of slot heads, which matches the estimate's 128 KB (the pilot's reading of the estimate, unverified). The
    per-slot tails would need another 128 KB, or a new clear routine.
  - **Option B, an exact sort inside each slot:** replace the insert at `0x491677` with one that keeps each slot's
    list in depth order. Every packet already holds its vertices' depth, so it needs no new table. The insert must
    stop at the slot's end marker (`&heads[slot-1]`, or 0 for slot 0). An exact sort can also flip near-coplanar
    parts (decals, guns over doors) that today's order keeps steady, so it needs a tie rule: an epsilon, or
    insertion order for near-equal depths.
  - Avoid OpenTM2's shift trick on the PC: lowering a mesh's shift there also moves the near and far planes.
- **Reuse:** technique to port.
- **Next steps:**
  - [ ] Confirm that packet `+0x10` is unused in code-`0x80` packets, then prototype Option B as a mod change, with a
    tie rule for near-equal depths.
  - [ ] Keep the mod's walk hook (`0x4B6780`) and insert hook (`0x49167C`) working, and trace its slot code
    `0x12A8822` first.
  - [ ] Give other packet codes, and meshes with a fixed depth key (rosetta/07 F8), a rule, such as keeping their
    insertion order.
- **Effort:** Option B is S-M with no new data, against the "200 bytes of code + 128 KB of data" estimate.
- **Confidence:** high for the cause; medium for Option B's result.

## Future (F1-F9)

### F1. Host migration

- **OpenTM2:** a working recipe on its own netcode: every machine holds the whole match; the player who joined first
  among those left becomes the host; everyone agrees on the last confirmed step and re-sends later inputs
  (`docs/ONLINE_PLAN.md:210-216`; [12](subsystems/12-netcode.md)). Its notices: "HOST DROPPED", then "NEW HOST: NAME"
  (`docs/NETWORK_MENUS.md:12`; [09](subsystems/09-ui-modes-local-play.md)). The code is rollback-based and does not
  port to DirectPlay.
- **In the PC exe ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F14, F15):** the exe (stock by its
  layout) opens its DirectPlay session for 8 players with the host-migration and keepalive flags (`dwFlags` 0x44). On
  the host-change message, the new host sets its host flag through `0x4AAA60` (dword `0x50F9A8 + 0x0C` = 1), sends a
  type-0x11 message and resets 20 network entries, marking them as its own (20 is more than the 8 players, so they
  are probably not per player). So DirectPlay probably already moves the session, and F1 is likely about keeping the
  match state. An earlier two-PC run, where the joiner played on alone after the host left, fits this. Whether a
  match really continues with its state intact after the host quits is untested. A leaver's car is wrecked (health
  -1). The mod hooks the host-change and session-lost messages for its HOST LEFT page.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] First, on two PCs, quit the host with the HOST LEFT row off and record what the stock game does.
  - [ ] List the host-only duties: the readers of the host flag (dword `0x50F9A8 + 0x0C`), pickups, the round end,
    time sync.
  - [ ] Write design r1: keep the match state consistent after the change, with OpenTM2's successor rule and notices.
- **Effort:** still L-XL. The session part probably exists, so F1 is likely about the match state.
- **Confidence:** medium.

### F2. AI DIFFICULTY 1-10

- **OpenTM2:** only Easy, Medium and Hard, plus a "CPU logic" choice (`src/settings.c:292`,
  `src/profile/battle.h:25`). It also fixes a retail bug: inside the computer cars' movement update, levels past 8
  read as 7, because the two fire timers reach 0 or below there and computer cars fired every frame on Roof Tops
  (`src/mods/mod_arena.c:272-285`, `src/vplus/secret_routes.c:126-132`; [10](subsystems/10-vplus-fixes-balance-ai.md),
  [11](subsystems/11-vplus-features-routes-hud.md)). That clamp is a bug fix, not a difficulty lever.
- **In the PC exe ([rosetta/02](rosetta/02-ai-and-difficulty.md), "What this means for the roadmap"):** a lever table
  with Easy, Medium and Hard values: the performance percent, the braking estimate, the fire interval, the fire chance,
  the fire timers and New York's chase chance. On top come the personality fields per car (rosetta/01). Three cautions:
  - The route-speed code tests exactly 75, 120 and 140; a new percent needs that code changed too.
  - The mood roll is inline at `0x42332D`, with no function entry to hook.
  - The PC has the same fire timers: `(8 - L)*60 + 180` at `0x423A11`, `+ 120` at `0x423CCC`, and a copy of the
    `+ 120` timer at `0x428156`. They reach 0 at level 10 (`+ 120`) and 11 (`+ 180`), so on arenas numbered 10 or
    more computer cars fire every frame or nearly so: the secret arenas 10-12, and the mod's lab levels 13-20 (N17).
    OpenTM2's fix ports as a technique: make the level getter `0x474508` answer 7 for levels past 8 while
    `0x422E08` runs, or patch the three timer sites. A difficulty scale should not raise the level: that clamp would
    undo it, and the level also picks the arena and feeds the fire interval and the fire chance. Scale the timer
    constants (8, 180, 120) instead, with a floor above 0.
- **Reuse:** knowledge, plus a technique to port (the level clamp, as a bug fix).
- **Next steps:**
  - [ ] Write the 1-10 specification on the lever table (planned handoff H02; see the
    [handoff list](README.md#handoffs)).
  - [ ] Implement it in stages: percent and fire chance first, then the personality scaling.
  - [ ] Measure each step with N14's bot and rate the settings with OpenSkill.
- **Effort:** M. The levers are located, so the work is design, a few builds and measurement.
- **Confidence:** high for the levers; medium for how a scale will feel.

### F3. Fullscreen Alt-Tab still freezes online

- **OpenTM2:** its loop never blocks: online menus run beside the match (`src/ui/menu_fiber.c:1-5`), a PC forgives
  the others' silence after its own stall, and borderless is the default window kind, with one fullscreen kind changed
  to another through a window ([04](subsystems/04-rendering-core.md), [12](subsystems/12-netcode.md)). The code itself
  (SDL, UDP) does not port.
- **In the PC exe:** the session sets DirectPlay's keepalive flag, so DirectPlay drops a silent player. A PC whose
  loop stops (fullscreen Alt-Tab) can be dropped by the others, and its car is then wrecked
  ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F14, F15).
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Recommend the window build's DESKTOP FILL for online play: it looks fullscreen but is a window, the case x96d
    already fixed.
  - [ ] If true fullscreen must work online, keep the loop and DirectPlay's receive running while minimised.
- **Effort:** S for the recommendation; the real fix is unchanged.
- **Confidence:** medium.

### F4. Camera view 4 (far view) may freeze online

- **OpenTM2:** the shape of the camera update (`decomp/patches/0001-port-hooks.patch:40-61`), which helped the pilot
  find the PC's. Its other freeze ideas (drawing changes the simulation, silent render limits) were checked by the
  pilots and look unlikely on the PC (below).
- **In the PC exe:**
  - In a network game the camera code skips view 4's update: `0x43CDF8: call 0x4632B0; test al, al; jne 0x43DA61`,
    where `0x4632B0` is the DirectPlay session test. So the far view most likely stops following the car. By its
    layout this is stock code ([rosetta/05](rosetta/05-radar-views-hud.md) F13, F14). The project's own earlier
    research had already pointed at `0x43CDF8`; the pilots add the session test and the stock layout.
  - The AI update does not read the camera (rosetta/05 F16). The PS1 caps OpenTM2 lists (280 mesh entries, a
    `0x17CF0`-byte packet buffer, far 4800) were not found in the PC exe, which makes those freeze ideas unlikely
    ([rosetta/07](rosetta/07-draw-order-and-depth.md)). They are not fully ruled out: the emitter callers' list sizes
    were not traced, the stock packet buffers (about `0x30CF0` bytes, inferred) had no end check, and a loop in a
    slot list remains a possible hang.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] On two PCs, in view 4, log car 0's camera position (`0x5030BC`-`0x5030C4`) and its position
    (`0x50378C`-`0x503794`). If the camera stops while the car moves, this is the freeze.
  - [ ] Fix: remove the 6-byte `jne` at `0x43CDFF`, or map view 4 to view 1 (the same far offset) in the mod's view
    cycle tables (`0xE102C0`, `0xE102D0`) during network games.
  - [ ] Test any change on two PCs; the 1997 developers' reason for the test is unknown.
- **Effort:** S plus one two-PC check. The suspect was already known, so OpenTM2 saves little here.
- **Confidence:** medium. The code is clear; that it is "the freeze" is a hypothesis.

### F5. TM1, Jet Moto and Warhawk content

- **OpenTM2:**
  - TM1 drivers missing from TM2 (Crimson Fury, Darkside, Yellow Jacket) are planned as characters on a base car
    (`docs/MODDING.md:213-218`). The mod already shows Darkside and Crimson Fury as cars 0 and 7
    ([rosetta/06](rosetta/06-car-slots-and-car-files.md) F21).
  - Routes for the secret arenas (Suicide Swamp, Cyburbia, Roof Tops), which the game shipped unfinished
    (`src/vplus/secret_routes.c:1-17`, `docs/SECRET_ROUTES.md`). The PC loads the same route files for them
    ([rosetta/04](rosetta/04-levels-and-routes.md) F1).
  - Readers for PS1 discs, movies and sounds, usable on other PS1 games' discs if their formats match (unverified)
    ([06](subsystems/06-audio-video-input.md), [07](subsystems/07-assets-disc-uibuild.md)).
- **Reuse:** tooling plus knowledge.
- **Next steps:**
  - [ ] Secret arenas with computer cars: rebuild routes with OpenTM2's method as PC files; patch the loaders' fixed
    counts; add the levels-past-8 fire-timer clamp (F2). Check the licence before shipping any route data.
  - [ ] TM1 cars: treat them as base-car extended cars (D9).
  - [ ] Jet Moto and Warhawk: only the generic disc tools apply.
- **Effort:** multi-day per item, as estimated; the secret arenas drop to M.
- **Confidence:** medium.

### F6. More Head-On, Harbor City and Rogue Trip cars as real cars

- **OpenTM2:** as D9. OpenTM2 holds 128 mod cars (`src/vplus/mod_cars.c:33`), but only on the PS1 base, with decomp
  work ([15](subsystems/15-mods-system.md)).
- **In the PC exe ([rosetta/06](rosetta/06-car-slots-and-car-files.md),
  [rosetta/08](rosetta/08-players-cars-and-match-rules.md)):**
  - Each extra car needs its own base type to meet the others in one match (`0xE117C0`; slots bind by type).
  - Records can go up to car number 63.
  - The session loader still reads car textures into the stock texture buffer (`0x74AF98`, very likely 2,800,000
    bytes). The mod also has its own texture paths with a count check (`0x7F0`). Which limit bites first is open.
- **Reuse:** technique to port.
- **Next steps:**
  - [ ] Follow D9 per car.
  - [ ] In a full match, read the texture total and count before adding more cars.
  - [ ] Plan the roster around one car per base per match, or lift that rule (per-type state: special, sounds, radar
    colour).
- **Effort:** M per car; lifting the one-per-base rule is L-XL.
- **Confidence:** high for the route; medium for the limits.

### F7. Housekeeping

- **OpenTM2:** nothing.
- **Reuse:** none.
- **Next steps:**
  - [ ] None.
- **Effort:** no change.
- **Confidence:** high.

### F8. Keep the test rules

- **OpenTM2:** guards that strengthen the rules ([16](subsystems/16-tests-qa-perf.md)): a negative control in every
  comparison, fixed save and config files restored before each run, test switches read once at start, and a run that
  ends with too few frames counted as a failure.
- **Reuse:** tooling.
- **Next steps:**
  - [ ] Add the four guards to the kit's rules, next to "build twice" and "at most 2 matches in a row".
- **Effort:** S, once.
- **Confidence:** high.

### F9. Prototype vehicle templates in Blender, back into `T0.DPC` and `T0.TPC`

- **OpenTM2:** a worked example of rebuilding a model file with re-based pointers, `santa()`
  (`src/assets/uibuild.c:2002-2081`; MIT; one billboard pedestrian, not a full car). The texture file layout,
  red-high 15-bit colours and colour 0 as see-through. Export rules: keep the base car's node tree and numbers, the
  body texture as image 0, team-paint palette ranges and size limits ([07](subsystems/07-assets-disc-uibuild.md),
  [15](subsystems/15-mods-system.md), [17](subsystems/17-windows-release-binary.md)). OpenTM2 has no general model
  writer.
- **In the PC exe ([rosetta/06](rosetta/06-car-slots-and-car-files.md) F6, F7):** the PC model file is the PS1's
  model layout with a new magic: "DCPM", version `0x43`. The loader re-bases its pointers from the base address in the
  header (`+0xC`), so any base works. Textures are "TCPM", version `0x43`. The node walker `0x49EEE0` has 16 node
  kinds, not decoded.
- **Reuse:** knowledge plus code reuse (a reader).
- **Next steps:**
  - [ ] Port the `santa()` reading logic into a read-only tool; test it on a stock car file, then on `T0.DPC`.
  - [ ] Decode the 16 node kinds; use them as the Blender template's marker list (wheels, guns, launch points).
  - [ ] Cross-check Session B's converters against these facts.
- **Effort:** still L, but the relocation rule removes one risk.
- **Confidence:** medium.

## Built feature areas (B1-B10)

### B1. COLORS options

- **OpenTM2:** no colour options except team colours ([FEATURE_GAPS.md](FEATURE_GAPS.md) section 2). Two facts bear on
  the known problem "sky tint cannot be separated from world tint":
  - On the PS1 the sky and backdrops sit in the farthest ordering-table slots and are drawn first
    (`src/runtime/gpu.c:323`).
  - The clear colour is only a background; "no fog uses it" (`src/vplus/fixes.c:8348-8352`).
- **In the PC exe:** each arena's set-up passes its background colour to `0x494D80`
  ([rosetta/04](rosetta/04-levels-and-routes.md) F2). Some meshes get a fixed depth key at draw time (flag `0x9F7D48`;
  [rosetta/07](rosetta/07-draw-order-and-depth.md) F8): candidates for the sky meshes, unconfirmed.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Test whether the sky meshes are the fixed-key ones; if so, a SKY-only tint can follow that flag.
  - [ ] Radar rows: see N5.
- **Effort:** a lead only.
- **Confidence:** low.

### B2. GLOW FX

- **OpenTM2:** no glow or lighting. If the mod adds depth, additive effects must never write depth
  ([05](subsystems/05-rendering-patches-late.md)). The PS1 effect pool skips new explosions when full (N7).
- **In the PC exe:** the known limit "wall glow is off in split screen, because the code cannot tell which view is
  drawn" has a lead. The mod's two-player mode sets up view 1 itself (`0xE1E100`) and draws it in its own second pass
  ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F16, [rosetta/07](rosetta/07-draw-order-and-depth.md)
  F15). That pass can set a "view being drawn" byte for the wall glow.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Add a current-view byte in the mod's second pass; let the wall glow use it.
- **Effort:** S for that lead.
- **Confidence:** low to medium.

### B3. TEXT SIZE

- **OpenTM2:** an adaptive HUD: it copies each HUD primitive, groups them by screen corner, and scales each group
  50-150%, rounding letters from the bottom (`src/vplus/hud_layout.c:47-180`;
  [11](subsystems/11-vplus-features-routes-hud.md)). Its cap of 150% supports D6.
- **In the PC exe:** where the HUD is drawn in a match is not traced ([rosetta/07](rosetta/07-draw-order-and-depth.md)
  F15).
- **Reuse:** technique to port, optional.
- **Next steps:**
  - [ ] Only if TEXT SIZE needs a relayout: trace the HUD's draw path first.
- **Effort:** no change.
- **Confidence:** medium.

### B4. Name tags

- **OpenTM2:** markers with health and names, off by default and with no test for being hidden behind scenery
  (`src/vplus/world_marks.c:1-8`, `src/settings.c:277-284`). The mod leads. Worth borrowing: a health bar, a size
  that scales with distance, and smooth movement between game steps at 120/240 fps, snapping when a car jumps more
  than 400 units (`src/vplus/interp.c:319`).
- **Reuse:** technique to port, optional.
- **Next steps:**
  - [ ] Optional polish rows: health bar, distance-scaled size.
- **Effort:** no change.
- **Confidence:** high.

### B5. Online Esc menu and HOST LEFT page

- **OpenTM2:** the online menu has RESUME, OPTIONS, PLAYERS, TEXT CHAT and QUIT, and the match never stops
  (`src/ui/options.c:17694-17697`). While a player is in it, that player's car gets neutral input
  (`src/net/game_tm2.c:1714`). On QUIT, a computer driver takes the car.
- **In the PC exe:** a leaver's car is wrecked (health -1); the new host's handling and the mod's HOST LEFT hooks are
  located ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F15). A computer driver taking over is impractical
  here, because player and computer-car records differ.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Check what the local car does while the ONLINE MENU is open. If it keeps the last input, feed neutral input,
    as OpenTM2 does.
  - [ ] Keep the two-item menu, by the owner's decision.
- **Effort:** S if a hold is needed.
- **Confidence:** medium.

### B6. Frame pacing, window and DESKTOP modes

- **OpenTM2:** its game still steps 20 times a second, and in-between frames are drawn from blended poses
  (`src/vplus/interp.c:1-8`). After a stall over 0.25 s the frame clock restarts instead of catching up
  (`src/main.c:442-443`). Hor+ widescreen squeezes the cameras' x axis by k, opens the side cull planes and shows the
  frame stretched by k; it does this by patching the camera-view table's rows (`src/vplus/wide.c:1-12`). Scaling
  rules for the picture (integer nearest, sharp bilinear) are in `psyz-29-smooth-present-scale.patch`
  ([04](subsystems/04-rendering-core.md), [05](subsystems/05-rendering-patches-late.md)).
- **In the PC exe:**
  - Timers count 60 Hz ticks. The frame function sets the ticks to 60 / fps (integer division, with fps held to 12 ..
    the cap `[0xA0365C]`, at most 60), at least 1, and the getter `0x4931D4` returns them; a few counters run per frame
    ([rosetta/03](rosetta/03-weapons-and-specials.md) F1). So a world update on every drawn frame above 60 fps would
    run the game fast. The mod's own frame-rate code is meant to handle this (still to confirm at 120 and 240 fps): its
    GAME SPEED options include NORMAL 120 and 240 FPS, and it writes the tick word `[0x4E8300]` and the fps
    `[0x4E8304]` itself (for example at `0x12C7D55`-`0x12C7D5F`).
  - The PS1 camera-view table is not in the PC exe ([rosetta/05](rosetta/05-radar-views-hud.md) F15), so OpenTM2's
    table patch does not port. Its method maps onto a hook the mod already has: both exits of the vertex transform
    (`0x48C6B3`, `0x48C73F`) go to `0xE10D00`, which multiplies view-space x by k = `[0x9F780C]` x 4/3 /
    `[0x9F7808]` when k is below 1, before the clipper's side planes ([rosetta/07](rosetta/07-draw-order-and-depth.md)
    F7). A squeeze there narrows both the projection and the side-plane test. With k taken from the DESKTOP mode's
    aspect, it should give Hor+ on a stretched 640x480 frame with no separate change to `0x9F7818` or the clipper
    (to confirm).
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Regression-test the mod's pacing: at 60, 120 and 240 fps, read the tick word `[0x4E8300]` and the fps
    `[0x4E8304]` and time a known event. The game speed must not change.
  - [ ] Compare the frame-rate code with OpenTM2's rules: snap above 400 units (cameras 512), restart the clock after
    a stall.
  - [ ] For Hor+ in the DESKTOP modes, start from the hook `0xE10D00`: read what `[0x9F7808]` and `[0x9F780C]` hold
    in each mode, then check the other emitters and the 2D and billboard paths. See
    [FEATURE_GAPS.md](FEATURE_GAPS.md) rank 18.
- **Effort:** S for the checks. Hor+ was rated L; it may be less, because the squeeze hook exists (to confirm).
- **Confidence:** medium.

### B7. Shadows (x97k, x97l fixes)

- **OpenTM2:** a "steady car shadows" fix: shadows follow the car's tilt without rocking with its suspension
  (`src/vplus/vplus.c:146-147`; the code is in the absent decomp). Shadow ordering rules: each car's shadow is a
  see-through polygon placed a few slots in front of the ground under it, and with a depth buffer it needs a small
  pull toward the eye (`src/runtime/gpu.c:350-370`, `src/vplus/fixes.c:168-172`); a 3-unit lift in its podium scene
  (`src/vplus/podium.c:266-268`).
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] If shadows flicker against the road or rock again, compare with these rules.
  - [ ] Keep the pull rule for any depth-buffer work.
- **Effort:** no change.
- **Confidence:** medium.

### B8. Bigger model data block (BIGDPC, x97m)

- **OpenTM2:** the same move on the PS1: car models go above 2 MB, because the stock load area (737,300 bytes) holds
  only 6-10 cars; each model is re-based where it is installed (`src/vplus/fixes.c:1249-1256`). More cars then needed
  texture banks ([05](subsystems/05-rendering-patches-late.md)).
- **In the PC exe ([rosetta/06](rosetta/06-car-slots-and-car-files.md) F5, F23):** the stock model buffer was very
  likely 1,200,000 bytes at `0x626018`; the mod's 8 MB section replaces it in the session loader. The front end still
  loads models into the stock buffer. Car textures still go to the stock texture buffer at `0x74AF98`. The mod's extra
  loader refuses models past the end of its section.
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] In a match with the most cars, read the totals `[0x9F6918]` (models) and `[0x9F691C]` (textures).
  - [ ] Check the texture limits before the next car batch (F6).
- **Effort:** no change. The candidates for the next limit are known (the stock texture buffer, the mod's texture
  count check `0x7F0`, the moved texture table); which bites first is open.
- **Confidence:** medium-high.

### B9. DEBUG menu and GOD MODE

- **OpenTM2:** no debug pages; tests use about 480 switches read at start. Its test cheats are candidates for DEBUG
  rows: kill car N at frame F, freeze a computer car, set health, win every N frames
  ([16](subsystems/16-tests-qa-perf.md)). The game's own cheat codes still work (`src/runtime/input.c:335-342`).
- **In the PC exe:**
  - OPPONENT AI rows: see N4 ([rosetta/02](rosetta/02-ai-and-difficulty.md) F15).
  - Damage goes through `0x4210E4` and `0x415D1C` ([rosetta/03](rosetta/03-weapons-and-specials.md) F16). But a fall
    sets health to -1 directly ([rosetta/04](rosetta/04-levels-and-routes.md) F12), as does a leaver's car
    ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F15). On the PS1, burning drains health outside the
    damage function too, but stops at 5 (`src/profile/feat_hooks.c:733-737`).
- **Reuse:** knowledge.
- **Next steps:**
  - [ ] Test GOD MODE against a fall (New York's roofs).
  - [ ] Add "win now" and "kill car N" rows to reach results screens fast in scripted tests.
- **Effort:** S each.
- **Confidence:** medium.

### B10. DirectPlay-over-VPN install kits

- **OpenTM2:** no DirectPlay, but release habits ([01](subsystems/01-build-release-updater.md),
  [13](subsystems/13-master-server-ranked.md), [16](subsystems/16-tests-qa-perf.md)): a whole-exe hash checked on
  joining (`src/net/lobby.c:93-114`, `:721-723`); a check of the player's own game files before use; safe file
  replacement with rollback; a router port helper (`src/net/upnp.c`), though DirectPlay may still need the VPN; a
  log-required bug form. Its self-updater checks no hash or signature, so do not copy that part
  ([17](subsystems/17-windows-release-binary.md)).
- **In the PC exe ([rosetta/08](rosetta/08-players-cars-and-match-rules.md) F14):** the session's flags, its 8-player
  limit and the mod's tag check on joining are located.
- **Reuse:** tooling.
- **Next steps:**
  - [ ] CHECK.bat prints the exe hash; release pages carry SHA-256 sums.
  - [ ] Validate the original `TM2.EXE` before patching (planned handoff H13; see the
    [handoff list](README.md#handoffs)).
- **Effort:** S.
- **Confidence:** high.

## Not on the roadmap: audio

The roadmap has no audio item, but the pilots found the whole audio path
([rosetta/09](rosetta/09-audio-and-music.md)). Music is CD audio through 25 MCI calls in one class; effects go through
DirectSound from one sound bank (at most 70 waves). The mod already plays a WAV file through the game's DirectSound
object (WALL SOUND). OpenTM2's rules for replacing CD tracks with files carry over as a design: a start past the first
second is a resume; report positions inside the game's own track; stop the old song at once
(`src/runtime/cd_audio.c:197-232`, `:321-334`). Music from files is rank 5 in
[FEATURE_GAPS.md](FEATURE_GAPS.md#4-priorities-value-x-effort); see planned handoff H15 in the
[handoff list](README.md#handoffs).

## What does not carry over

The pilots checked these OpenTM2 facts and techniques in the PC exe and found that they do not apply as they are.

| OpenTM2 fact or technique | What the PC exe has instead | Affects | Source |
|---|---|---|---|
| Near polygons cut at screen-space midpoints (70, or 20 in split screen) | 3D float clipping; polygons with a largest depth of 1.0 or less dropped | D1 | [rosetta/07](rosetta/07-draw-order-and-depth.md) F11 |
| Render limits: 280 mesh entries, a `0x17CF0`-byte packet buffer, far 4800, GTE saturation | None found (the emitter callers' list sizes were not traced); far plane 300, 500 or 65536 by the detail option | F4 | rosetta/07 F16, F17 |
| Hor+ through the camera-view table's rows (`src/vplus/wide.c`) | The table's words are absent; the method maps onto the mod's x-squeeze hook `0xE10D00` | B6 | [rosetta/05](rosetta/05-radar-views-hud.md) F15, rosetta/07 F7 |
| A "can't be seen" AI throttle | No throttle: every live computer car updates each frame | F4, N14 | [rosetta/02](rosetta/02-ai-and-difficulty.md) F13 |
| Text tinted through the font template (`fontSetColor`) | An empty function | D2, N1 | rosetta/05 F18 |
| Finer slots by lowering a mesh's shift | The shift also scales the PC's near and far planes; scale the key instead | D11 | rosetta/07 |
| Fire interval base 80 | Base 300, same shape (medium confidence: the PS1's base still needs the decomp to settle) | N13, F2 | rosetta/02 F4 |
| Acceleration at stats `+0xAC` | `+0xA8` | N16 | [rosetta/01](rosetta/01-car-stats.md) |
| Record sizes `0x814` and `0x854`, settings block layout | `0x898` and `0x880`; difficulty at settings `+0x28` | N12, N14 | rosetta/02 F1, F14; [rosetta/08](rosetta/08-players-cars-and-match-rules.md) F1 |
| A core sound bank plus one per arena | One bank, `GRY\UA2C.GRY` (a merge is inferred) | audio | [rosetta/09](rosetta/09-audio-and-music.md) F10 |
| A leaver's car handed to a computer driver | Player and computer-car records differ; the car is wrecked | F1, B5 | [rosetta/08](rosetta/08-players-cars-and-match-rules.md) F15 |
| Rollback, resync, host migration on its own UDP netcode | DirectPlay; adopting OpenTM2 is the realistic path for these | F1, F3, N12 | [12](subsystems/12-netcode.md), [STRATEGY.md](STRATEGY.md) |

The pilots also found PC-only facts that OpenTM2 does not document: the difficulty's performance percent (75, 120,
140), the gun muzzle offsets in the stats block, the network skip of view 4 (stock by its layout), and 60 Hz timers
(three ticks per PS1 frame).

## Sources

- **OpenTM2 v1.1.11 source**, read as data and never built or run, cited as `path:line`.
- **Subsystem notes** [01](subsystems/01-build-release-updater.md)-[17](subsystems/17-windows-release-binary.md), and
  the per-subsystem findings behind them.
- **Rosetta pilots** [01](rosetta/01-car-stats.md) (firsthand), [02](rosetta/02-ai-and-difficulty.md),
  [03](rosetta/03-weapons-and-specials.md), [04](rosetta/04-levels-and-routes.md),
  [05](rosetta/05-radar-views-hud.md), [06](rosetta/06-car-slots-and-car-files.md),
  [07](rosetta/07-draw-order-and-depth.md), [08](rosetta/08-players-cars-and-match-rules.md),
  [09](rosetta/09-audio-and-music.md).
- **The TM2 PC mod's roadmap and release notes**, summarized without private details.
- **Companion documents:** [FEATURE_GAPS.md](FEATURE_GAPS.md) (features neither or only one side has),
  [STRATEGY.md](STRATEGY.md) (keep patching, adopt or collaborate).
