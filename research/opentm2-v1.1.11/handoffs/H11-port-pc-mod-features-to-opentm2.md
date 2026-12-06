# H11: If adopting: port the TM2 PC mod's unique features into OpenTM2

Status: open (decision: QUESTIONS C1) | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: built feature areas B1-B4 and B9 (COLORS, GLOW FX, TEXT SIZE, name tags, DEBUG), N1, N5-N10, D2;
strategy options B and D | Effort: 8-12 h desk mapping (any session); 20-40 h more for the one-feature pilot (owner's
PC) | Needs: the owner's decision (QUESTIONS C1: option B, or D with contributions) and the OpenTM2 author's answer
from H12; for the pilot, the owner's Windows PC, the PlayStation USA disc image and OpenTM2's build toolchain

## Goal

**Do this only if the owner decides to adopt OpenTM2 or to contribute to it.** Then map every feature that only the
TM2 PC mod has to the place where it would live in OpenTM2, rate its effort and its fit with OpenTM2's rules, and
measure one feature for real with a pilot. The output is a feature map and a pilot result. It is not a port of
everything.

The features in scope, as the mod has them today:

- **COLORS page:** six-digit colour codes per level for sky, background, fire, freeze and purple glow, wall glow,
  tunnel lamp and lamp flicker, lava glow and surface, fire sprites, frozen and burning cars, CRT phosphor and
  scanline, and HUD text. Every row has an ORIGINAL value; three rows (lava surface, fire sprites, HUD text) also
  offer TINT or HUE SWAP. The page has presets (NEON, BLOOD MOON, ICE, TOXIC and more), COPY TO ALL LEVELS and RESET
  ALL. Colours stay local online.
- **GLOW FX:** HEAT GLOW (fire lights nearby cars, walls and ground), glowing fire sprites, TUNNEL ALWAYS LIT, LAMP
  OUTAGES and FIRE FLICKER.
- **Time of day:** the TIME page (DAY/NIGHT, TIME, FREEZE TIME, DAY LENGTH, SUN SHADE), per-level default times, and
  SUNSET TINT (ORIGINAL, LESS ORANGE, NEUTRAL, COOL).
- **TUNNEL SHADE:** cars dim inside tunnel zones (LIGHT, MEDIUM, DARK, OFF), with per-level zones.
- **Screen filters:** CRT FILTER, CRT STYLE, B&W FILTER, and the planned LIGHT CRT.
- **Readable text:** TEXT SIZE for menus and messages, HUD TEXT size, and HUD TEXT colour (TINT or HUE SWAP).
- **Name tags:** a health-coloured tag over the targeted car, hidden once the car is behind scenery, white while that
  player is away, with player names and 32-character kill lines. OpenTM2 has "world marks" instead (below).
- **DEBUG and CHEATS pages,** including GOD MODE.
- **FX Studio's reactive effects:** ReShade effects driven by a read-only memory watcher (hits, kills, turbo, health).

## Why this matters (what OpenTM2 gives us)

- **OpenTM2 has none of these features.** Its source was searched for each: no time of day, tunnel light, glow, CRT or
  colour options. Its nearest features are a HUD size setting, sharp menus and car markers without an occlusion test
  ([feature gaps, section 2](../FEATURE_GAPS.md#2-features-the-tm2-pc-mod-has-that-opentm2-lacks)). Adopting OpenTM2
  loses them until they are rebuilt; the strategy rates that rebuild "XL" ([STRATEGY.md](../STRATEGY.md), option B).
  This handoff turns that one letter into a per-feature list with hours, and measures one item.
- **An open renderer.** In OpenTM2 a tint or a CRT pass is ordinary C or shader code, not an x86 code cave (an
  assessment). OpenTM2 also has a depth buffer, which the mod wants for soft fire light.
- **Only the official build reaches OpenTM2's players.** Its lobby refuses a machine whose exe hash differs
  (`src/net/lobby.c:93-114`, `:721-723`), and the master server lists only servers of the same build
  (`src/net/master.h:10`). A private fork plays only with copies of itself.
- **It tests a strategy trigger.** The strategy reconsiders adoption only if "a one-feature pilot ... takes clearly
  less chain time than the same feature took in the PC exe"
  ([STRATEGY.md, triggers](../STRATEGY.md#triggers-to-reconsider-option-b)). Phase 4 runs that pilot.

**Where a ported feature can live in OpenTM2.** These are the mechanisms OpenTM2 already uses. Every port in the
checklist picks one or more of them.

| OpenTM2 mechanism | Where | Fits |
|---|---|---|
| **Vanilla Plus registry:** each change has an id, a name, a category and values, with value 0 the original. Two presets: Vanilla Plus and Original. Code asks `vp_on()` each time it runs | `src/vplus/vplus.h:1-10`, `:15-23`, `:84-93`; `src/vplus/vplus.c:207-214` | Changes to how the game plays, with an Original setting |
| **Online rules:** every balance rule is forced on online, one rule set for all | `src/vplus/vplus.c:175-179`, `:306-308`; `README.md:25-26` | Anything that changes the game. Visual options must stay out of it |
| **Host wraps:** a `wrap:` entry in `src/overrides.json` runs the game's function and adds a change; 56 such hooks are in `fixes.c` | `src/vplus/fixes.c:1-3`; [subsystem 10](../subsystems/10-vplus-fixes-balance-ai.md) | Rules inside the game loop: cheats, GOD MODE |
| **Decomp visual bits:** a word written at match load and read live by the decompiled game's own draw code | `src/vplus/vplus.c:342-367`; `src/vplus/four.c:205-219` | Rules inside the game's draw code, such as a car-only tint. Needs a change in TM2-Decomp by its author |
| **`[video]` settings and a per-player HUD** | `src/settings.h:23-80`; `src/settings.c:66-148`, `:195-286` | Local display options; per-player text size and colour |
| **Options pages:** `PageId`, one `build()` case per page, rows with get and set callbacks, an UNRANKED tag | `src/ui/options.c:391-397`, `:422-465`, `:453` | Every new row or page |
| **Renderer submit path:** each polygon is classed (sky slots 4090-4095 drawn first, world, effect quads); a test switch already rewrites polygon colours there | `src/runtime/gpu.c:308-324` | Colour tints, time of day, a sky tint separate from the world |
| **A display-only precedent:** the PC version's sharper arena textures are drawn by the renderer over the PlayStation's, found by their pixels and checked again whenever VRAM changes; "Display only: the game is the same on every machine" | `src/vplus/hd_textures.c:1-13` | The model for every local-only colour or texture option |
| **PSY-Z patch stack:** numbered patches applied in order at configure; present scaling (psyz-29), blended overlay (psyz-30), half dim (psyz-31) | `third_party/patches/`; `CMakeLists.txt:20-63`; [subsystem 05](../subsystems/05-rendering-patches-late.md) | CRT and B&W filters as a present pass |
| **Depth buffer** (on by default) | `third_party/patches/psyz-20-depth-buffer.patch`, `psyz-24-depth-behind-eye.patch`; `src/runtime/gpu.c:322-324` | Soft light pools; an occlusion test for name tags |
| **World marks:** a triangle, health bar and name over cars, off by default, culled by distance (9000, 17000 or 33000), with no occlusion test | `src/vplus/world_marks.c:1-56`; `src/vplus/hud_styles.c:952-1114`, `:1054`; `src/settings.h:46-48` | Name tags |
| **Adaptive HUD and HUD styles;** the HUD font is tinted with `fontSetColor`, 128 neutral | `src/vplus/hud_layout.c:47-180`; `src/vplus/hud_styles.c:208`, `:622`; `src/vplus/vplus.h:116-117` | TEXT SIZE, HUD TEXT colour |
| **CLUT recolour** (a CLUT is a texture's colour table; OpenTM2 shifts the hue of selected entries for team paint) | `src/vplus/fixes.c:7082-7128` | HUE SWAP rows |
| **Read-only event source:** hits, wrecks, weapon fire and the claw or tornado, read from the cars each frame, nothing written | `src/vplus/rumble.c:1-14`, `:100-156` | Signals for FX Studio's reactive effects |

## Inputs to read first

1. [STRATEGY.md](../STRATEGY.md): options B and D, the triggers to reconsider B, and the rule that visual-only options
   fit OpenTM2's online model only if they never change game memory or use the game's random numbers.
2. [FEATURE_GAPS.md](../FEATURE_GAPS.md): section 2 (what the mod has that OpenTM2 lacks) and section 1.11 (partial
   overlaps: name tags, HUD size, sharper textures).
3. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md): built feature areas B1-B4 and B9.
4. [Subsystem 10](../subsystems/10-vplus-fixes-balance-ai.md): the registry, presets, online rules and hooks.
5. [Subsystem 08](../subsystems/08-ui-options.md): pages, rows, INI sections and save bits.
6. [Subsystem 04](../subsystems/04-rendering-core.md) and [subsystem 05](../subsystems/05-rendering-patches-late.md):
   the renderer, the depth buffer, the overlay and the PSY-Z patch stack.
7. [Subsystem 11](../subsystems/11-vplus-features-routes-hud.md): world marks, the adaptive HUD and HUD styles.
8. [Subsystem 06](../subsystems/06-audio-video-input.md), section 7: the read-only rumble events.
9. [Subsystem 16](../subsystems/16-tests-qa-perf.md): the scenario harness and baselines, which a contribution must
   pass.
10. The OpenTM2 source, in this order: `src/vplus/vplus.h`, `src/vplus/vplus.c`, `src/settings.h`,
    `src/runtime/gpu.c:290-400`, `src/vplus/hd_textures.c:1-13`, `src/vplus/world_marks.c`,
    `src/vplus/hud_styles.c:940-1114`, `src/vplus/rumble.c`, and the patches psyz-29, psyz-30 and psyz-31 in
    `third_party/patches/`.
11. The mod's own records of each feature (Session A's build notes and release notes, the owner's review pages): every
    row, its values, its default and its online behaviour. These records are private: read them, never copy personal
    details into this repository.
12. [H12](H12-collaboration-and-upstream.md) (the author's answer) and [H09](H09-hands-on-opentm2-evaluation.md) (the
    hands-on verdict, including whether ReShade runs on OpenTM2).

## Prerequisites and setup

- **The owner's decision:** QUESTIONS [C1](../QUESTIONS.md#c1-what-should-opentm2-be-for-the-tm2-pc-mod) answered B
  (adopt), or D with "contribute features". Record it in the QUESTIONS answers log. Without it, do Phase 1 and Phase 2
  only: the desk map is harmless and feeds H12's offer.
- **The author's answer (H12)** on outside contributions written with AI help, and the preferred channel. Without it,
  nothing goes upstream; work stays in a local branch.
- **For the pilot (Phase 4), on the owner's PC:**
  - Windows 10 or later (`recomplauncher.json:39-41`);
  - the PlayStation USA disc image, `.cue` with its `.bin` files (SCUS-94306; the game checks its 737,280-byte
    executable, `src/main.c:485`);
  - OpenTM2's toolchain: CMake, Ninja, Python 3 and an llvm-mingw clang (`README.md:46`);
  - for the recompiled build, the player's own `SCUS_943.06` at `references/TM2-Decomp/bin/SCUS_94306R.EXE`
    (`README.md:52-53`). A display-only pilot needs no more. The release ("hybrid") build also needs TM2-Decomp set up
    and built (`README.md:60-72`; access through [H01](H01-decomp-and-psyz-survey.md)).
- **Optional:** the 1997 PC version (OpenTM2 names v1.0.3) for sharper art. Never point OpenTM2 at the modded folder:
  its PC reader relies on fixed index tables ([STRATEGY.md](../STRATEGY.md), gate 1).
- **Freshness:** work from the newest OpenTM2 release tag and record it. These notes describe v1.1.11; upstream
  shipped 23 versions in 15 days.
- **Safety:** treat OpenTM2's code as untrusted until the owner decides to build it
  ([handoff rules](README.md#rules-for-every-handoff)). Turn the self-updater off in a modified build (`check = off`
  under `[update]`, `README.md:40`): it would replace the build with the newest release.

## Checklist

### Phase 0: gate

- [ ] Confirm the owner's decision (C1 or D) and H12's answer, and write both in the progress log. If neither exists,
      stop after Phase 2 and set Status to `paused: owner decision`.
- [ ] Record the OpenTM2 release used (tag and date). Re-check every `path:line` in this handoff against it.

### Phase 1: inventory the mod's features (desk)

- [ ] List every in-scope row from the mod's records: page, row, values, default, ORIGINAL value, online behaviour
      (local only, or locked online), split-screen behaviour. One line per row.
- [ ] For each row, describe what a port needs, without PC addresses: what it changes (vertex colours of the world,
      cars or sprites; colour tables; a full-screen pass; HUD text), what game state it reads (time, car positions,
      effect records), and what data it keeps (zone boxes per level, colour tables, presets).
- [ ] Class each row: **V** changes the picture only; **S** also reads game state but writes none; **G** changes the
      game (cheats, GOD MODE).

### Phase 2: map to OpenTM2 (desk)

- [ ] Fill the feature map for every row: the OpenTM2 place (from the mechanism table above), the mechanism, the
      online class (local display, or game state), the effort in hours, and the upstream fit (keeps the Original
      look by default; needs a decomp change by the author; needs the author's design call).
- [ ] Start from this first mapping and confirm or correct each line in the source:

| Mod feature | Where it would live in OpenTM2 | How | First estimate |
|---|---|---|---|
| COLORS rows, TINT mode | A new INI section (for example `[colors]`, with per-level keys) in `src/settings.c`; a new Options page in `src/ui/options.c`; the tint applied in the renderer's submit path by polygon class (`src/runtime/gpu.c:308-324`) | Multiply the colour per class; never write game memory | L: page M, sky and world classes M, effect classes L (fire, freeze and lava sprites must be told apart by texture page and CLUT) |
| HUE SWAP mode | A hue shift of selected CLUT entries, like team paint (`src/vplus/fixes.c:7082-7128`), but kept in the renderer (a private copy of the CLUT), not in game VRAM | A drop-in player receives the host's VRAM (`docs/FIRST_RUN_SETUP.md:70-72`), so local VRAM edits are fragile online | M |
| Presets, per-level saving, COPY TO ALL LEVELS, RESET ALL, ORIGINAL | Data in the INI. OpenTM2's own rule: value 0 is the original (`src/vplus/vplus.h:89`) | | S |
| Time of day, TIME page, SUNSET TINT, SUN SHADE | A clock kept by the port (not game memory) and a colour grade for world and sky, in `gpu.c` or as a PSY-Z shader uniform | Local only; never draws the game's random numbers | M-L |
| TUNNEL SHADE, TUNNEL ALWAYS LIT, LAMP OUTAGES | Zone boxes per arena (the mod's data, if the coordinates match: see below); car positions read from the car records; a car-only tint needs to know which polygons are cars: a decomp visual bit (author), or tagging polygons inside the view's scene draw that `four.c` already wraps | Local only | L |
| HEAT GLOW, FIRE FLICKER, fire light on walls and ground | Fire positions read from the effect-sprite pool (150 sprites of 48 bytes; `src/vplus/interp.c:83-86`; when it is full, new explosions are skipped, `src/vplus/killcam.c:692-696`); light added per polygon (L), or a screen-space pass that uses the depth buffer for soft circular pools (XL) | Local only | L-XL |
| CRT FILTER, CRT STYLE, B&W FILTER, LIGHT CRT | A new PSY-Z present pass after psyz-29/30/31, `[video]` keys and an Options > Video row | Local only | M |
| TEXT SIZE (menus, messages) | Menus are already drawn sharp at window size (moot); message text as a group of the adaptive HUD (`src/vplus/hud_layout.c:47-180`); HUD size exists at 50-150% (`src/settings.h:45`) | Per player | S-M |
| HUD TEXT colour | A per-player `[hud]` key; the tint applied where the HUD's font colour is set (`fontSetColor`, 128 the font's own colour: `src/vplus/hud_styles.c:622`; the colour saved and put back: `src/vplus/vplus.h:116-117`) | Per player | S-M |
| Name tags | Extend world marks with the mod's two lead features: an occlusion test and the away state; leave OpenTM2's markers as they are | The away state needs a small network addition | S-M (occlusion); M (away state online) |
| DEBUG pages, GOD MODE, CHEATS | Offline-only Options pages; cheats as host wraps; OpenTM2's test cheats as rows (`src/vplus/fixes.c:2796-2975`); the game's own codes already pass through (`src/runtime/input.c:337-341`) | Refused online; UNRANKED tag (`src/ui/options.c:453`) | M |
| FX Studio reactive effects | ReShade on OpenTM2 (untested; H09) fed by an event bridge built like `rumble.c` (`src/vplus/rumble.c:100-156`) | Local only; read-only | M-L |

- [ ] **Sky tint.** The mod cannot tint the sky apart from the world (a known problem). Check whether OpenTM2 can, by
      the sky slots 4090-4095 that are drawn first (`src/runtime/gpu.c:322-324`). If it works, it is an early win of
      a port.
- [ ] **Zone data.** Check whether PC and PlayStation levels share coordinates. [Pilot 04](../rosetta/04-levels-and-routes.md)
      found the same `TERRAIN` route files, with Holland matching value for value. If they do, the mod's per-level
      tunnel zones and default times carry over as data.
- [ ] **Game-changing rows (G).** Confirm each is refused online, as the mod's cheats are today. A G row that ever
      runs online must mark the match UNRANKED, as OpenTM2's game-type rows do (`src/ui/options.c:452-453`).
- [ ] **Name tags.** Write the design of the two contributions:
  - an occlusion test: reading the depth buffer back is costly, so compare a line-of-sight test on the arena's section
    and surface data, or the car's drawn state, and record the cost of each;
  - the away state: OpenTM2 already holds a local player's input neutral while that player is in the online menu
    (`src/net/game_tm2.c:1714`), but the other machines need a flag to show a white tag.
- [ ] **FX Studio.** List which effects would run on OpenTM2 through ReShade unchanged (if H09 confirms that ReShade
      works), which need the watcher's signals (map each signal to an OpenTM2 event source such as `rumble.c`), and
      which are lost (the dgVoodoo2 half: profiles, scalers, the HDR route).

### Phase 3: choose and design the pilot

- [ ] Pick one display-only pilot with the owner. The strategy suggests SUNSET TINT or the CRT filter: small, with a
      known PC build time to compare. Record the chain time the same feature took in the PC exe, from the build
      records.
- [ ] Write the pilot design: files touched; the INI key and its default (the original look); the Options row and its
      two-line help text; why it stays local online; a scenario for OpenTM2's harness (`tools/test/compare_builds.py`);
      a `TM2PC_*` test switch, following OpenTM2's pattern.

### Phase 4: build the pilot (owner's PC)

- [ ] Set up OpenTM2's build as `README.md:44-72` describes (the recompiled build is enough for a display-only
      pilot). Build it unmodified first and time the setup.
- [ ] Implement the pilot in a local branch. Never push it upstream without the owner's approval and H12's answer.
      Log the chain hours.
- [ ] Test it:
  - option off: harness screenshots identical to the unmodified build;
  - option on: matches the PC mod's look in a side-by-side capture;
  - two copies on one PC with different settings stay in sync (OpenTM2's two-instance test pattern,
    `tools/test/net_lockstep.py`).
- [ ] Compare the chain time with the PC exe's for the same feature: this is the strategy's trigger.

### Phase 5: report and hand back

- [ ] Write the feature map and the pilot result. Propose a port order: display-only rows first, then rows that read
      game state, then rows that change the game.
- [ ] Add the measured result to the strategy's triggers (one line with a link), update the status in the
      [README index](../README.md#handoffs), and fill the progress log.

## Deliverables

- `research/opentm2-v1.1.11/port-to-opentm2/FEATURE_MAP.md`: one row per in-scope feature row, with the OpenTM2 place
  (`path:line` in the release used), mechanism, online class, effort in hours and upstream fit; then a port order.
- `research/opentm2-v1.1.11/port-to-opentm2/PILOT.md`: the pilot design, test results, the measured chain time against
  the PC exe, and the verdict for the strategy's trigger.
- The pilot code stays in a local OpenTM2 branch on the owner's PC. It is OpenTM2 code: if the owner contributes it,
  it goes upstream under MIT, not into this repository.
- Updates: the progress log below, the README index status, one line in [STRATEGY.md](../STRATEGY.md).

## Acceptance criteria

- Every in-scope feature has a row with a concrete OpenTM2 place (file and line in the release used), a mechanism, an
  online class and an effort in hours.
- Each row says whether it keeps OpenTM2's Original look by default and whether it is local-only online.
- No row proposes writing game memory, or drawing the game's random numbers, for a display-only feature.
- The pilot, if run: off is identical to unmodified OpenTM2; on matches the PC mod's look; two copies with different
  settings stay in sync; the chain time is measured, not estimated.
- No personal details, game files or game-derived bulk data are committed, and OpenTM2 is credited wherever it is
  quoted ("from OpenTM2 by Tokatta007, MIT").

## Pitfalls

- **Visual options can still desync.** OpenTM2 forces one draw distance online because the far values are game memory
  in every machine's hashed state (`src/vplus/fixes.c:1450-1460`). Players with different Wobble settings drifted
  apart because that code ran inside the game step (`src/vplus/port_config.c:115-123`). Keep every display feature in
  the renderer.
- **Random numbers.** Drawing a view can consume the game's random numbers ([subsystem 04](../subsystems/04-rendering-core.md)).
  A display feature must never call the game's `rand()`. OpenTM2 even keeps a local-only pick off the shared random
  sequence: the mod-arena music is drawn from the clock, not from `SDL_rand`, whose online sequence must stay the same
  on every machine (`src/music/music.c:229`).
- **The Original preset must stay exact.** Every ported option defaults to the original look (value 0 is the original,
  `src/vplus/vplus.h:89`). Balance rules are always on online (`README.md:25-26`; `src/vplus/vplus.c:306-308`), so a
  visual option never goes into a balance category.
- **Decomp-side changes are the author's.** A car-only tint inside the game's draw code means a "decomp request" to
  TM2-Decomp (`tools/decomp/wc.py:167-196`). The decomp's licence is unknown: never copy decomp source into this
  repository.
- **Licences.** PSY-Z is MPL-2.0 (`CMakeLists.txt:20`): changed PSY-Z files are published as patch files, as OpenTM2
  does. The Flexure glyph atlas may be used only in OpenTM2 and its derivatives (`assets/fonts/Flexure-NOTICE.txt:4-14`):
  fine inside an OpenTM2 contribution, never in the PC mod. The hand-drawn community art has an unclear licence
  (`LICENSE:39` against `assets/art/CREDITS.txt:14-21`): do not reuse it.
- **Tuning does not transfer.** The mod's colour tables were tuned for the PC renderer and the PC's textures. OpenTM2
  draws the PlayStation's textures, with the PC's sharper art only for the 108 arena textures it matched
  (`docs/FIRST_RUN_SETUP.md:76-84`). Expect to retune.
- **ReShade may make some ports unnecessary.** Part of the mod's CRT look comes from FX Studio. If ReShade runs on
  OpenTM2 (untested), the CRT filter may not need a port.
- **Pace.** Rebase on the newest release before the pilot and re-check line numbers; a fork drifts within days.
- **The owner's test lock:** no automated game window while the owner plays.

## Progress log

