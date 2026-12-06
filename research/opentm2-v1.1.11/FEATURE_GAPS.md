# Feature gaps: OpenTM2 v1.1.11 and the TM2 PC mod

**Verdict: OpenTM2 has more than sixty features the TM2 PC mod lacks entirely, and the mod has a whole graphics layer
that OpenTM2 lacks.**

- **OpenTM2's biggest leads:**
  - online play: rollback netcode, a server browser, NAT traversal and host migration;
  - local play for 3-4 players and up to 16 cars;
  - six match types;
  - a depth buffer and true widescreen;
  - music from files;
  - a mod system and player profiles;
  - a deterministic test harness.
- **About a third of the gaps are practical in the 1997 exe:**
  - music from files, with music and effects volumes;
  - offline Deathmatch, Gun Game and King of the Hill rules;
  - OpenTM2's retail-bug fixes;
  - a deterministic test mode and an outside stats tracker;
  - kits that ship a patch instead of a modified exe.

  The depth buffer is practical to hard: the PC's Direct3D vertices already carry depth.
- **A key group is impractical in the exe:** rollback, automatic resync, joining or rejoining a running match, the
  kill cam, replays and rewind. OpenTM2 builds them all on saving and restoring the whole state of a deterministic
  game. The 1997 exe has neither: its state is not one block, each PC steps by its own measured frame ticks, and its
  scene walk draws random numbers in the order things are visible
  ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F9, [pilot 05](rosetta/05-radar-views-hud.md) F17). This is
  an assessment. The PC mod gets them only by adopting OpenTM2.
- **The PC mod's own lead:**
  - day and night, tunnel light and fire glow;
  - the COLORS page and in-game CRT;
  - FX Studio;
  - text sizes for menus and messages, and name tags that hide behind walls;
  - DEBUG and CHEATS pages;
  - a car-import pipeline and black-box game tests.

  OpenTM2 lacks all of these in the mod's form; its source was searched for each. Its nearest features are a HUD
  size setting, sharp menus and name markers without an occlusion test. Switching would lose the in-exe features
  until they are rebuilt. FX Studio's ReShade effects would probably still run (untested), and the converters and the
  test method stay useful either way. Every player would also need a PlayStation disc image.
- **Neither project has:** an AI difficulty scale from 1 to 10, a test bot that plays like a human, a level editor, a
  converter from common 3D formats, dynamic lights (headlights, soft fire light), in-engine fog and weather, HD texture
  packs, colour-blind modes or language options.
- **Recommendation:** build the practical items in the PC mod, in the order of the
  [priority table](#4-priorities-value-x-effort). The impractical group is the main argument for adopting OpenTM2;
  weigh it in [STRATEGY.md](STRATEGY.md) after a hands-on test ([H09](handoffs/H09-hands-on-opentm2-evaluation.md)).

## How to read this document

**Ratings for the PC mod** (patches to the 1997 x86 exe):

| Rating | Meaning |
|---|---|
| practical | A few known patch points, or a separate helper program. One to a few builds. |
| hard | Bounded but large: many sites, new memory or menus, or unknowns to settle first. |
| impractical (adopt) | Needs what the 1997 exe does not have. Realistic only by adopting OpenTM2. |
| external | Done by a separate program that reads game memory, as the test kit does, not by an exe patch. |

Some rows qualify a rating:
- **A range** such as *practical to hard* means the core is practical, but a part or an unknown named in the row may
  make it hard. Pilot 08's *medium* sits here.
- **Impractical for now** means a design limit of the PC exe itself would have to change first.
- **Impractical** without "(adopt)" means the same as impractical (adopt), unless the row names another way.
- **Not applicable** means the feature has no use for the PC mod.

**Value** is for players. *High* changes whether or how people play; *Medium* is comfort and polish; *Low* is niche.
*Indirect* marks tools that help the build chains rather than players.

**Evidence:**
- **OpenTM2 facts** cite a subsystem note and `path:line` in the v1.1.11 source. The decisive ones were rechecked in
  the source for this document.
- **PC facts** come from the [rosetta pilots](rosetta/README.md). These are static disassemblies of the mod's x97n
  test-kit exe, not yet confirmed in game.
  - The [car stats pilot](rosetta/01-car-stats.md) was done firsthand. It found the PlayStation stats block in the PC
    exe: 23 of 24 fields at the same offsets, with the same values and car type codes.
  - So PlayStation knowledge transfers field by field after a check. Addresses and code never transfer.
- **The mod's features** come from the owner's roadmap, release notes and review pages, summarized without private
  details.

**Terms used below:**
- **Rollback netcode.** Each PC runs ahead on predicted inputs. When a late input differs from the guess, it rewinds and
  replays the last few steps. Controls feel immediate even at internet pings.
- **Lockstep.** Every PC waits for every input before it steps.
- **Desync.** The PCs' game states drift apart.
- **Deterministic.** The same inputs always give the same game.
- **Decomp.** TM2-Decomp, a C rewrite of the PlayStation game that compiles to the same program. OpenTM2's release
  ("hybrid") build is compiled from it.
- **Ordering table.** The game's list of 4096 depth slots that sets the draw order, back to front ("painter's order").
- **Depth buffer (Z-buffer).** Each pixel keeps its depth, so nearer surfaces always hide farther ones, whatever the
  draw order.
- **Hor+ widescreen.** A wider field of view at the same height: the picture shows more at the sides instead of a
  stretched 4:3 view.
- **NAT traversal.** Ways to connect two PCs behind home routers without a VPN:
  - hole punching (both sides send at once);
  - a relay server;
  - UPnP (asking the router to forward a port).
- **MCI.** The Windows multimedia interface, which the PC exe uses to play CD audio tracks.

## 1. Features OpenTM2 has that the TM2 PC mod lacks entirely

A feature is listed here only if neither the owner's records nor the pilots show any version of it in the PC mod.
Features both sides have in some form are in [1.11](#111-partial-overlaps-not-counted-as-gaps).

### 1.1 Online infrastructure

The PC mod plays online through the 1997 game's own DirectPlay code over a VPN, with its own fixes: no freeze on
windowed Alt-Tab, pickups that respawn on both PCs, the single-player HUD for joiners, the ONLINE MENU and the HOST
LEFT page. Builds x96d-x96p are not yet tested on two PCs. OpenTM2 replaced the whole layer with its own UDP protocol
([note 12](subsystems/12-netcode.md), [note 13](subsystems/13-master-server-ranked.md)).

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **Rollback netcode.** 16 input slots; a PC may run up to 8 steps (400 ms) ahead; 1 step of input delay. Lockstep only in builds without the decomp's rollback pieces. | [note 12](subsystems/12-netcode.md); `src/net/rollback.h:16-21`, `src/net/game_tm2.c:907-911` | High | **Impractical (adopt).** Rollback saves and reloads the whole game state many times a second. The 1997 exe has no way to do that, and its DirectPlay netcode was not built for it ([note 12](subsystems/12-netcode.md)). |
| **Desync detection and resync.** Clients send a state hash every 8th step. The host compares them and resends its state: about 3.5 MB to a joiner, or a delta of about 300 KB. | `src/net/session.h:17`, `src/net/session.c:1094-1155`, `src/net/game_tm2.c:477-480` | High | **Detection: practical (external), after a study of the sync messages.** The PC's DirectPlay sync model is undocumented ([note 12](subsystems/12-netcode.md)). Each PC steps by its own measured frame ticks and sends events such as kills and deaths ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F9, F15), so raw per-frame hashes would differ from the first frame. Compare discrete state instead (health, kills, pickups), aligned by event or time; the record layouts are known ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). **Resync: impractical (adopt).** |
| **Host migration that keeps the match going.** A fixed successor rule: the host's chosen machine, else the lowest-numbered one, spectators last. Inputs are gathered for 400 ms. A PC that was cut off notices it and leaves. | `src/net/session.c:634-674`, `:897-921` | High | **Hard.** The stock exe opens DirectPlay sessions with the host-migration flag and handles the host-change message ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F14-F15). Keeping the match state consistent is the open part (roadmap F1). Today the HOST LEFT page ends the match. |
| **Leavers and joiners.** A leaver's car (from a CPU/Open slot) passes to a computer driver and back on rejoining; a late joiner watches the running match and plays the next. | `src/net/game_tm2.c:1201-1253`, `:1797-1896` | Medium | **Hand-over: hard, unverified.** Stock network matches create no computer cars, and a leaver's car is wrecked ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F15). One machine would have to drive the car and send its state over DirectPlay. The different record sizes (`0x898` and `0x880` bytes, F1-F2) are not the blocker by themselves: OpenTM2 bridges the PlayStation's own different layouts by copying place, health and weapons into a free computer record (`src/vplus/fixes.c:7796-7830`). **Watching or rejoining a running match: impractical (adopt)**, since the joiner needs the whole game state. |
| **Up to 16 players online:** 16 machines and 16 input slots, with 1-4 local players per machine. | `src/net/session.h:15`, `src/net/rollback.h:17` | Medium | **Impractical for now.** 8 players is the PC's design: 8-entry player arrays, 8 car bytes in the settings, and the maximum of 8 players the exe sets for its DirectPlay sessions ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F14). |
| **Internet server browser.** Hosts register with a master server every 4 s; listings expire after 15 s; only servers of the same build are listed; an online player count. | `tools/master/master.c:160-200`; [note 13](subsystems/13-master-server-ranked.md) | High | **Hard.** A list server could publish DirectPlay hosts' addresses for the game's join box ([note 13](subsystems/13-master-server-ranked.md): medium effort). Players would still need open ports or the VPN. |
| **NAT traversal.** Hole punching through the master; a relay for a joiner unanswered after 3 s; UPnP port mapping. | `src/net/lobby.c:857-921`, `:1073-1081`; `src/net/upnp.c:1-11` | High | **Hard.** A relay needs a Winsock shim (XL, [note 13](subsystems/13-master-server-ranked.md)). A UPnP helper is practical (external), but whether DirectPlay's ports work through it is unverified. |
| **Lobby tools.** Vote-kick, 3-hour bans, a back-to-lobby vote, playlists of up to 16 matches with a vote. | `src/net/lobby.c:326-418`, `src/net/session.c:1191-1249`, `src/profile/battle.c:655` | Medium | **Hard.** New network messages over DirectPlay, and new pages. |
| **Friends and Discord Rich Presence.** 8-character friend codes and presence through the master; Discord status with a Join button. | `src/net/friends.c:101-212`, `src/net/discord.c:1-12` | Medium | **Discord presence: practical (external)**, a helper reading game memory. OpenTM2's code that talks to the Discord app over its local pipe (its IPC, or inter-process communication, framing) is reusable ([note 12](subsystems/12-netcode.md)). **Friends: hard** (needs a server). |
| **Voice chat.** Opus at 16 kbit/s, push-to-talk or open mic; the host relays up to 8 talkers. | `src/net/voice.h:8-13`, `src/net/session.h:130-133` | Medium | **Impractical** in the exe. Use an outside voice app. |
| **High Ping Assist.** Above 190 ms a PC sends its inputs up to 4 steps early. | `src/net/game_tm2.c:912-972` | Medium | **Impractical.** It belongs to the rollback design. |
| **Ranked play.** A match counts only when enough machines send identical reports; OpenSkill ratings (an open-source skill rating for multiplayer games, like TrueSkill); leaderboards and records; a stats website; a Discord server list. | `tools/master/ranked_stats.c:177-218`, `:400-463`; [note 13](subsystems/13-master-server-ranked.md) | Medium | **Hard** for real ranked play, which needs reports both PCs agree on. A local tracker is practical (see [1.7](#17-profiles-and-progression)). |
| **Online mod sync.** A joiner downloads the server's mods it lacks from the host, once the player agrees: up to 96 mods, within the player's download limit (50 MB by default), every file checked. | `src/net/lobby_mods.c:1-30`, `src/net/lobby_mods.h:7`, `src/settings.c:341` | Medium | **Hard.** It needs a mod system first ([1.6](#16-mods)). |

What is realistic for the PC mod's two-PC test (roadmap N12):
- **A state log on both PCs**, to find the first moment they disagree. First read how the PCs sync: the DirectPlay
  messages for kills, deaths and player data are a start ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F15).
  Then log discrete state from the known records (health, kills, pickups), aligned by event or time. Raw per-frame
  hashes would not match: each PC steps by its own measured frame ticks, remote cars lag by the ping, and there is no
  shared frame counter.
- **A refusal on mismatched builds.** The mod already tags its DirectPlay session; see [1.11](#111-partial-overlaps-not-counted-as-gaps).
- **A lag and loss simulator** as a local proxy, like OpenTM2's `src/net/game_tm2.c:1072-1133`.

The rest of the table is hard in the exe, or comes only with OpenTM2.

### 1.2 Game modes, rules and fixes

The PC exe keeps the PlayStation's mode numbers: 1 tournament, 2 co-op tournament, 3 Challenge Match and 4 two
players. But the stock game has one local player, so the two-player modes 2 and 4 survive only in its code; the mod's
two-player mode can turn a match into co-op mode 2 again ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F11,
F16). The PC adds three network types: Tournament, Challenge and Endurance (F11).

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **Deathmatch.** First to N kills, with respawns. A fall within 6 s of a hit credits the hitter; a suicide costs a kill. | `src/profile/battle.h:10`, `docs/CUSTOM_BATTLE.md:33-39`, `:183-195`; [note 09](subsystems/09-ui-modes-local-play.md) | High | **Practical offline, once the car reset is confirmed.** The mod already hooks the player-death site (`0x458A86`), and kills come from stats `+7`. The likely reset is the player-car setup `0x437850`, which stock Endurance code and a respawn hook already in the x97n exe both call. It is a lead, not yet confirmed ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). |
| **Gun Game.** Each kill moves you to the next weapon. | `src/profile/battle.h:54-55`, `:82-92` | Medium | **Practical.** Reset the killer's weapon block on each kill ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). |
| **Juggernaut and Hunted.** Only the Juggernaut scores, and its killer takes its place; the Hunted target scores by staying alive. | `docs/CUSTOM_BATTLE.md:33-39`, `:172-195` | Medium | **Practical to hard.** The rules hook known sites; the HUD marker is the hard part. |
| **King of the Hill.** 62 hand-picked hills, 6-8 per arena, radius 700. | `src/vplus/hill_spots.c:1-97` | Medium | **Practical** for the rules, from route points and car positions. **Hard** for drawing the hill. |
| **Teams.** 2-4 teams, team paint, a friendly-fire switch. | `docs/CUSTOM_BATTLE.md:299-321` | Medium | **Practical to hard.** Targets must pick only enemies; add a friendly-fire filter; the won test counts enemies. [Pilot 08](rosetta/08-players-cars-and-match-rules.md) rates it "medium", between practical and hard. |
| **Survival.** Ten rounds of computer-car waves, ending with Minion or Dark Tooth on any arena. | `src/ui/options.c:1600-1614`, `docs/CUSTOM_BATTLE.md:379-404` | Medium | **Hard.** The PC creates computer cars only at match set-up, so waves must reuse dead records ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). |
| **Custom game types.** A Challenge Match editor: weapons, pickups, energy attacks, hazards and destructibles on or off, falling rules; 24 saved types per profile. | `src/profile/battle.h:20-116`, `src/ui/options.c:1451-2470` | Medium | **Hard** as a full editor. Single DEBUG rows (pickups, hazards) are practical once each switch is found. |
| **Custom and Versus tournaments.** 6 or 8 stages, bosses, a podium scene. | `docs/CUSTOM_TOURNAMENT.md:7-69`, `src/vplus/podium.c:1-15` | Medium | **Hard.** |
| **The secret arenas with computer cars.** Hand-made AI routes for Cyburbia and Roof Tops; Suicide Swamp's sections joined; a fire-timer clamp. | `src/vplus/secret_routes.c:1-146`; [note 11](subsystems/11-vplus-features-routes-hud.md) | Medium | **Practical to hard, unverified.** The PC loads the same `TERRAIN` route files for `SWAMP`, `CYB` and `SROOF`, so such routes could ship as PC `TERRAIN` files of the same layout. But these arenas' route-point counts, surface counts and start lists are code constants, so their loaders must be patched too ([pilot 04](rosetta/04-levels-and-routes.md) F1 and its roadmap notes; [note 11](subsystems/11-vplus-features-routes-hud.md)). The PC needs the "levels past 8 read as 7" fix too ([pilot 02](rosetta/02-ai-and-difficulty.md)). Not yet checked: whether the PC allows computer cars there. |
| **Dark Tooth's boss fight on any arena.** | `decomp/patches/0001-port-hooks.patch:244-263` | Low | **Hard** (texture room). |
| **Vanilla Plus.** 51 switchable fixes and balance changes (52 are defined; one is retired, `src/vplus/vplus.c:170`), with an "Original" preset. Examples: the full Los Angeles quake, the slope splash bug, a safe ricochet launch, spawn spacing. | `src/vplus/vplus.h:15-82`, `src/vplus/fixes.c:380-609`; [note 10](subsystems/10-vplus-fixes-balance-ai.md) | Medium | **Practical**, one change at a time. All three retail bugs [pilot 03](rosetta/03-weapons-and-specials.md) looked for (the Los Angeles quake's end time, the slope splash, the ricochet launch) have their mechanism in the PC exe; its table gives patch points for them and for several balance changes, and the rest are not yet located. Spawn spacing would hook the start-point picker `0x43289C` ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). |
| **AI rules for custom matches.** Computer cars with lives and respawns; a give-up rule; no fleeing twice in a row; aimed shots between computer cars. | `src/vplus/fixes.c:2112-2160`, `:3248-3458`, `:5437-5459`; `decomp/files/src/port/port_ai.c:14-67` | Medium | **Practical to hard.** The PC already updates every live computer car each frame, so OpenTM2's throttle removal is not needed ([pilot 02](rosetta/02-ai-and-difficulty.md) F13). |

### 1.3 Local multiplayer

The stock PC game has one local player. The mod added a two-player mode with a second view and its own player-2 key
table ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F16). So per-player controls are a partial overlap, in
[1.11](#111-partial-overlaps-not-counted-as-gaps).

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **3-4 player split screen.** Quarters; with three players, one half and two quarters. | `src/vplus/four.c:356-853`, `src/runtime/rebase_table.h:46-77`; [note 09](subsystems/09-ui-modes-local-play.md) | High | **Hard.** Thirteen view-index guards refuse a third view, and every per-view array has room for two. Input for players 3 and 4 is also missing ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F16). |
| **Up to 16 cars in a match:** one player against up to 15 computer cars, or four players against 12 (Survival: at most 12 computer cars). | `docs/CUSTOM_BATTLE.md:504-512`, `src/profile/battle.h:11`, `src/ui/options.c:1545`, `:1606`, `src/vplus/four.c:154`; `README.md:19` | Medium | **Hard but bounded.** Eight groups of fixed limits ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). The slot and car-pair references are almost all in the car module, but the radar's 12 blips, the opponent screen's 9 icons and the shared weapon pools sit elsewhere ([pilot 05](rosetta/05-radar-views-hud.md) F4, [pilot 08](rosetta/08-players-cars-and-match-rules.md) F2, [pilot 03](rosetta/03-weapons-and-specials.md)). The mod's computer-car array already has room for 16 ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). |
| **A rear-view mirror for each split-screen player.** | `src/vplus/mirrors.c:1-231` | Low | **Hard.** It needs another view, behind the same two-view limit. |
| **Duplicate cars** (experimental): several players pick the same car. | `src/vplus/fixes.c:252-298` | Medium | **Hard.** A car type plays once per match ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F3, [pilot 06](rosetta/06-car-slots-and-car-files.md)). |
| **Co-op tournaments for up to 4,** with extra lives, no round restarts and spectating until all are out. | `src/vplus/fixes.c:311-334`, `:2414-2472` | Medium | **Hard.** It depends on 3-4 player play. The mod's two-player mode can already turn a match into co-op mode 2 for two ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F16). |

### 1.4 Rendering and display

The PC exe draws with Direct3D in painter's order, with no depth test. The windowed build always draws 640x480. The
mod adds even 60/120/240 fps, window modes, and an outside dgVoodoo2 and ReShade stack for HD rendering and effects.

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **Depth buffer**, on by default. See-through polygons are tested but not written; the sky and backdrops are untested; a small push per ordering-table slot keeps decals on their walls. | `src/runtime/gpu.c:97-109`, `:320-394`; `src/settings.c:68`; patch `psyz-20`; [note 04](subsystems/04-rendering-core.md), [note 05](subsystems/05-rendering-patches-late.md) | High | **Practical to hard.** The Direct3D vertices already carry z and 1/z, but no Z surface is created and the Z states are off ([pilot 07](rosetta/07-draw-order-and-depth.md) F2, F3, F13). It needs a Z surface, the Z states on, z mapped to 0..1, a clear per frame, and the HUD and the constant-depth 2D primitives drawn without the depth test (F14). It would fix sorting glitches such as car flicker (D11), and is the precondition for real depth effects. |
| **Hor+ widescreen.** The field of view widens with the window, up to 3 times 4:3. OpenTM2 keeps drawing its 320x240 frame with the x axis squeezed by k (the window's aspect over 4:3) and the side cull planes opened, then shows the frame stretched by k (an "anamorphic" method). | `src/vplus/wide.c:1-12`, `:28-111`; [note 04](subsystems/04-rendering-core.md) | High | **Hard.** OpenTM2's patch site, the PlayStation view-mode table, does not exist in the PC exe ([pilot 05](rosetta/05-radar-views-hud.md) F15). But the method maps onto a hook the mod already has: both exits of the vertex transform go to the mod's `0xE10D00`, which squeezes view-space x by a factor k before the clipper's side planes; with k taken from the window's aspect it should give Hor+ (to confirm; [ROADMAP_MAPPING](ROADMAP_MAPPING.md) B6). The underlying levers are the projection's x scale (`0x9F7818`) and the clipper's side planes ([pilot 07](rosetta/07-draw-order-and-depth.md) F11-F12). The mod's DESKTOP 16:9 and FILL modes or dgVoodoo2 can then stretch the 640x480 frame, as OpenTM2 does. A render target wider than 640x480 would only add sharpness. The extra work: squeeze the HUD and other 2D back, and check for other side culls. |
| **Sharp menus, presented like any frame.** The Options pages, the pause menu and the battle overlays are drawn at window resolution. | `src/ui/options.c:391-475`, `:15636-15883`; [note 08](subsystems/08-ui-options.md) | Medium | **Hard.** The PC front end draws 640x480 2D screens. ONE PLAYER and full-width menus are not presented as frames, so ReShade effects freeze there. This is a known problem that needs an exe change. |
| **Photo mode and spectator cameras.** A free camera over a frozen battle, 30 s of rewind, and cinematic camera flights while spectating. | `src/ui/photo.c:101-493`, `src/vplus/killcam.c:865-1052`; [note 09](subsystems/09-ui-modes-local-play.md) | Medium | **Free camera over a paused game: hard.** The camera code is mapped ([pilot 05](rosetta/05-radar-views-hud.md) F10-F15). **Rewind: impractical (adopt).** |
| **Final kill cam and replays.** Every match is recorded; replays play at 50-400% speed, with any camera. | `src/vplus/killcam.c:1-17`, `src/vplus/replay.c:1-17`; [note 11](subsystems/11-vplus-features-routes-hud.md) | Medium | **Impractical (adopt).** Both re-run the game from whole-machine snapshots of a deterministic runtime. Porting that design to the PC exe is impractical (an assessment); [note 11](subsystems/11-vplus-features-routes-hud.md) sees only a death or spectator camera, without replay, as realistic there. |
| **Seam and edge fixes.** Polygons grown 0.3 px along their edges, texels clamped to their own polygon, smooth cut-out edges. | patches `psyz-13` (the 0.3 px growth), refined in `psyz-16`; [note 04](subsystems/04-rendering-core.md) | Low | **Hard, partly relevant.** The PC's tunnel seam (D1) is not the PlayStation's near-cut crack: the PC clips near polygons in 3D instead of cutting them at screen-space midpoints ([pilot 07](rosetta/07-draw-order-and-depth.md) F11). Its cause is still open, so only the texel and mesh-gap tests apply. |

### 1.5 Audio and video

The PC plays music as CD audio tracks through MCI, and sound effects through DirectSound from one bank file. With no
game CD in the drive, the x97n exe plays no music ([pilot 09](rosetta/09-audio-and-music.md)). The mod already has
some audio code: a WAV player for its WALL SOUND option, a guard in the sound-stop routine and an MCI log
([pilot 09](rosetta/09-audio-and-music.md) F18).

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **Music from files, per arena.** 18 slots on its Custom Music page: each arena, the secret arenas, Dark Tooth, the menus, mod arenas, the podium, the menu loop, Minion and a battle's final moments (plus a hidden 19th for the disc's blank track). Each slot takes a file, a folder, random or in order. | `src/music/music.c:42-71`, `:218-287`; [note 06](subsystems/06-audio-video-input.md) | High | **Practical, two ways** ([pilot 09](rosetta/09-audio-and-music.md)). Route A: a `winmm` wrapper DLL answers the exe's CD commands with files, with no exe change. Route B: hooks on the music object. Either way, music no longer needs the CD. |
| **Formats and comfort.** WAV, MP3, FLAC and Ogg Vorbis; loudness levelling; fades; next and previous song keys. | `src/music/decoders.c:25-90`, `src/music/music.c:497-535`, `src/runtime/cd_audio.c:645-709` | Medium | **Practical** with route A or B. The decoders are public domain and `music.c` is MIT. |
| **Separate music, effects and video volumes.** | `src/runtime/cd_audio.c:450-536` | Medium | **Practical.** The music volume is `0x4E7CC0`, applied by `0x4B8F48`; effects can be scaled in the live per-voice code, the flag-4 branch of `0x4BBAF8` (not in `0x4BA68C`, which nothing calls) ([pilot 09](rosetta/09-audio-and-music.md)). |
| **Per-character sounds:** engine and special sounds from WAV files, and a male or female death scream. | `src/vplus/mod_sounds.c:47-271`, `src/mods/mods.c:360-385` | Low | **Hard.** Sounds are picked by arithmetic on the car type, from a bank limited to 70 waves ([pilot 09](rosetta/09-audio-and-music.md)). |
| **Ending videos for mod characters** (MPEG-1). | `src/mods/mod_video.c:21-155` | Low | **Hard.** |

### 1.6 Mods

OpenTM2 calls a new car on a base car a "character". The PC mod already uses the same base-car method inside: it adds
car numbers 15-63 (16 of them filled), whose models are remapped to a base car type when installed
([pilot 06](rosetta/06-car-slots-and-car-files.md)). What it lacks is the mod system around it. Arena mods are not
listed here: the mod's lab levels are a PC form of them, so they are in
[1.11](#111-partial-overlaps-not-counted-as-gaps).

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **A mod folder system.** Each `mods/<kind>/<folder>/mod.ini` is checked at start, and a mod with a problem is shown greyed with its reason. Mods are switched on and off by id on an Options page. Two command-line tools: `--check-mod` and `--new-mod`. | `src/mods/mods.c:504-541`, `src/main.c:691-709`, `src/ui/options.c:5239-5292`; [note 15](subsystems/15-mods-system.md) | High | **Hard** in the exe. The checker is practical as an outside tool. |
| **Character mods.** New cars, each on a base car, in a table of 128 mod cars that characters share with skins. Each has its own name, pictures, model and textures; 13 stat overrides; a special template; an AI personality; radar colour, team paint, sounds and an ending. | `src/vplus/mod_cars.c:1-35`, `src/mods/mods.c:140-264` | High | **Hard.** The head start: the mod's extended car table and model loader ([pilot 06](rosetta/06-car-slots-and-car-files.md) F22-F23), and the stats hook at `0x438547` ([pilot 01](rosetta/01-car-stats.md)). Names, pictures and car select are the work. |
| **Skins.** Other looks for a stock car, cycled with Select in car select. | `src/vplus/mod_cars.c:1-12` | Medium | **Hard.** It needs a per-car file choice and car-select changes. |

### 1.7 Profiles and progression

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **Player profiles.** One file per player: name, picture, controls, HUD, endings, feats, stats and saves. Five rotating backups and a keyed tamper check. | `src/profile/profile.c:370-385`, `:735-750`; [note 14](subsystems/14-profiles-feats.md) | Medium | **Hard** in the exe. **Practical (external)** as a file kept by a memory-reading helper. |
| **Unlocks earned by endings.** Sweet Tooth at 1 ending, Minion at 7, Dark Tooth at 14; the secret arenas at 2-4. | `src/profile/profile.c:96-110` | Medium | **Practical to hard.** The PC's unlock flags must be found first. The owner's records show only unlock codes. |
| **Feats, portrait achievements and a stats page.** 12 counters, 35 flags, 49 stats, including kills per weapon. | `src/profile/feats.h:11-60`, `src/ui/options.c:1359-1429` | Medium | **Practical (external)**, using the watcher's memory reads. **Hard** as an in-game page. |
| **Match tally and kill list.** Per car: kills, deaths, place and damage. Up to 512 kills, with attack codes. | `src/profile/feat_hooks.c:358-417` | Indirect | **Practical**, from the death site and the kill credit ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F6). It is a ready schema for the bot metrics (N14). |
| **Tournament save slots** (5 per profile). | `src/profile/profile.c:447` | Low | **Hard.** The game's passwords exist already. |

### 1.8 QA and tooling

The mod's test kit drives the real game from outside: it sends keys, reads memory, writes only documented DEBUG bytes,
and takes screenshots. A build takes about 2-2.5 hours when it passes first time, and builds average 1.8 fix rounds.
OpenTM2 drives and observes the game from inside ([note 16](subsystems/16-tests-qa-perf.md)).

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **Input tapes and fixed seeds.** Inputs keyed to game frames; headless runs at 1,200 frames in 0.8 s. | `src/main.c:158-470`, `src/runtime/hle.c:92-152`; `docs/RUNTIME.md:74` | Indirect (high) | **Practical to hard.** A test-mode patch would feed inputs at the game's input read, fix the seed and fix each frame's ticks. `rand()` (`0x4899C2`) is seeded from the clock at battle start ([pilot 02](rosetta/02-ai-and-difficulty.md), [pilot 05](rosetta/05-radar-views-hud.md)), and the game steps by measured frame ticks ([pilot 03](rosetta/03-weapons-and-specials.md) F1, [pilot 08](rosetta/08-players-cars-and-match-rules.md) F9). Runs must also keep the same camera view and draw distance: the scene walk draws `rand()` in the order things are visible ([pilot 05](rosetta/05-radar-views-hud.md) F17), the draw-dependent randomness OpenTM2 had to take out (`docs/HYBRID.md:220-223`). Unlike sent keys, it would not depend on window focus ([H08](handoffs/H08-deterministic-testing.md)). |
| **Per-frame state hash and baselines.** A hash of the car records each frame; about 114 scripted scenarios, 29 of them in the baseline set. | `src/main.c:286-336`, `tools/test/compare_builds.py:63`, `:394` | Indirect (high) | **Practical** on one PC with the test mode above, since the record layouts are known ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). A failing run then names its first differing frame. |
| **Network fault injection:** lag, jitter, loss, spikes and cuts. | `src/net/game_tm2.c:1072-1133` | Indirect | **Practical** as a local proxy. |
| **Crash report and freeze watchdog.** Return addresses in the log; a "FROZEN" line after 10 s without a frame; a frame-time split. | `src/main.c:42-59`, `:623-644` | Indirect | **Practical.** The watchdog can be outside; the crash filter goes in the exe. The kit's HANG_REPORT tool covers part of this. |
| **AI trace and fire counter.** | `src/vplus/fixes.c:2863-2886`, `src/vplus/secret_routes.c:127-140` | Indirect | **Practical.** [Pilot 02](rosetta/02-ai-and-difficulty.md) lists the record fields to log. |
| **Test cheats.** Inject kills, wins, warps and damage at set frames. | `src/vplus/fixes.c:2796-2975` | Indirect | **Practical** as DEBUG rows. |
| **Sampling profiler.** | `tools/perf/sampler.py:44-68` | Indirect | **Practical**, with changes for the 32-bit game exe under WOW64, the layer that runs 32-bit programs on 64-bit Windows ([note 16](subsystems/16-tests-qa-perf.md)). |
| **A/B checks against the decomp's C, and function fixtures.** | `src/runtime/abcheck.c:1-131` | Indirect | **Impractical.** They need the decomp's source build. |

### 1.9 Distribution and updater

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **No game files shipped.** A first-run setup builds the menus and art from the player's own discs. | `README.md:14`, `src/runtime/setup.c:274-397`, `src/assets/uibuild.c:2325-2379`; [note 01](subsystems/01-build-release-updater.md), [note 07](subsystems/07-assets-disc-uibuild.md) | High (safety) | **Practical.** Ship a patch applied to the player's own exe, with checksums before and after ([H13](handoffs/H13-distribution-without-game-files.md); [QUESTIONS](QUESTIONS.md) D2). Today the kits include a patched game exe. |
| **An automatic update check at start.** Download, swap with rollback; user files are protected. | `src/runtime/update.c:45-64`, `:152-365` | Medium | **Practical** as a launcher. Add the hash check OpenTM2 lacks: its updater installs the first `.zip` of the newest release unchecked (`src/runtime/update.c:150-170`; [note 17](subsystems/17-windows-release-binary.md)). |
| **A RecompLauncher listing.** | `recomplauncher.json:1-42` | Low | Not applicable. |

### 1.10 Accessibility and UX

| Feature | Where in OpenTM2 | Value | In the PC mod |
|---|---|---|---|
| **Easy Energy Attacks.** Each energy attack on one button or key, so no input codes to learn; L1+R1 jumps, with a safety delay. | `src/runtime/input.c:337-511` | Medium | **Practical as an input macro, unverified.** The PC's input path and code timing must be checked first. |
| **Modern controller support.** Any SDL3 gamepad, hot-plug, per-player rebinding in three columns, analog steering and throttle, an opposite-direction rule. | `src/runtime/input.c:52-176`, `:275-295`, `:403-459`; `src/controls/bindings.c:36-715` | Medium | **Hard.** The PC input path must be mapped first. Analog amounts also need game-side support, which OpenTM2 got from the decomp. |
| **Rumble and light bar** for hits, wrecks and weapon fire. | `src/vplus/rumble.c:56-172` | Low | **Practical (external).** `rumble.c` only reads the game, so a helper can do the same ([note 06](subsystems/06-audio-video-input.md)). |
| **HUD styles and an adaptive layout.** Four styles; parts moved and scaled per view; 50-150% size per profile; a 1-4 player preview. | `src/vplus/hud_layout.c:47-280`, `src/vplus/hud_styles.c:1-57`, `src/ui/options.c:1023-1150` | Medium | **Hard.** The mod already scales HUD text. Moving and restyling the HUD's parts is more work. |
| **Help on every option.** A two-line description under each row, a button legend that matches the controller, and saving only the settings that changed. | `src/ui/options.c:391-475`, `:530-532`; [note 08](subsystems/08-ui-options.md) | Low | **Practical** for the DEBUG pages. This is a pattern, not code. |

### 1.11 Partial overlaps (not counted as gaps)

These look like gaps but are not, because the PC version or the mod already has a form of them.

| Area | OpenTM2 | The PC mod or the PC version already | What is left |
|---|---|---|---|
| Render resolution | 1-8 times the PlayStation's, set in game (`src/runtime/gpu_psyz.c:320-367`) | dgVoodoo renders at the screen's resolution with 8x AA. The fullscreen copy reaches a true 3x render size. The windowed exe draws 640x480. | Resolution inside the exe and its menus |
| Frame rate | 60 fps of in-between frames, or uncapped (`src/vplus/interp.c:1-29`) | Even 60/120/240 fps (x97j) | Nothing |
| Split screen | 1-4 players | 2 players, mod-added ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F16) | Players 3-4 ([1.3](#13-local-multiplayer)) |
| Per-player controls | Up to 8 gamepads open, 4 players, each with its own bindings and HUD (`src/runtime/input.c:52-176`, `src/settings.c:151-193`) | The mod's two-player mode has its own player-2 key table; the stock exe reads one keyboard map and one joystick map ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F16) | Gamepads per player, players 3-4 and per-player HUD settings ([1.10](#110-accessibility-and-ux)) |
| Kill feed | Pictures, streak messages, YOU KILLED (`src/vplus/hud_styles.c:295-385`) | A text kill feed with "FRAGGED", "SCOOPED" and "is on a KILLING SPREE" ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). [Note 14](subsystems/14-profiles-feats.md) calls it missing, but the x97n disassembly shows it. | Pictures |
| Name tags | Markers with health and names: off by default, with no occlusion test (`src/settings.c:277-284`) | Health-coloured tags over the targeted car within missile range, which hide behind scenery and turn white when the player is away | None: the mod leads on occlusion and the away state. OpenTM2 marks every other car, the mod only its target |
| HUD size | 50-150% per profile | TEXT SIZE for menus and messages; HUD TEXT size | Layout and styles |
| Online menu | RESUME, OPTIONS, PLAYERS, TEXT CHAT, QUIT; the match keeps running (`src/ui/options.c:17679-17800`) | ONLINE MENU with RESUME and LEAVE MATCH, kept short by decision; the match keeps running (x96e) | Owner's choice |
| Build check online | A hash of the whole exe, refused in the lobby handshake (`src/net/lobby.c:93-114`) | A mod tag in the DirectPlay session, checked on joining ([pilot 08](rosetta/08-players-cars-and-match-rules.md)). Kit results carry the exe MD5. | A whole-exe hash |
| Host change | Migration (above) | The stock exe sets DirectPlay's host-migration flag; the mod's HOST LEFT page ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F14) | Keeping the match going |
| Respawn matches | Deathmatch | Endurance, a stock PC network mode, appears to respawn cars online (a medium-confidence reading, [pilot 08](rosetta/08-players-cars-and-match-rules.md) F7). The x97n exe also has a mod respawn hook for local players, behind an option byte (pilot 08) | Offline rules: a kill goal and computer-car respawns |
| New cars on a base car | Characters `0x20`+m (`src/vplus/mod_cars.c:1-35`) | Extended car numbers 15-63 on base types ([pilot 06](rosetta/06-car-slots-and-car-files.md)) | A data-driven mod system |
| Arena mods | A new arena plays as level 13 through Holland's loader, with its own route files and music; its counts, starts, sky and teleporters come from `arena.ini`, and the level getter answers Holland's number (`src/mods/mod_arena.c:1-15`) | The mod's lab levels: level 9 and levels 13-20 load their own `TERRAIN\LABn.*` and `LEVELDB\LABn.*` files with Holland's sky, chase setting, start list and counts, fixed in the mod's code ([pilot 04](rosetta/04-levels-and-routes.md) F14) | Counts and starts from a file, Holland's number from the level getter, music, and new geometry, which needs a model writer neither project has ([section 3](#3-features-neither-has-opportunities)) |
| Two copies on one PC | `tools/test/net_lockstep.py` | One-PC two-window online tests passed for x96d-x96g | Comparing the two copies' state (health, kills, pickups) by event or time; per-frame hashes would differ ([1.1](#11-online-infrastructure)) |
| Updates | In-game updater | The kit's UPDATE and CHECK tools | An automatic check |
| Sharper textures | The PC version's 2x arena textures, borrowed (`src/vplus/hd_textures.c:1-13`) | The PC version has them natively. The mod has AI-upscaled banks within the game's limits. | A loader beyond the limits ([section 3](#3-features-neither-has-opportunities)) |
| No wobble | Float vertices, to fix the PlayStation's whole-pixel rounding | The PC projects in floats and gives Direct3D 1/z per vertex ([pilot 07](rosetta/07-draw-order-and-depth.md) F12-F13) | Nothing |
| AI updates out of sight | Throttle removed for AI-versus-AI matches | The PC has no such throttle ([pilot 02](rosetta/02-ai-and-difficulty.md) F13) | Nothing |
| Santa, longer gun range | Copied from the PC version | Native in the PC version ([pilot 03](rosetta/03-weapons-and-specials.md)) | Nothing |

## 2. Features the TM2 PC mod has that OpenTM2 lacks

Each absence below was checked in the OpenTM2 source:
- no day/night, time-of-day, CRT, scanline, bloom, glow, HDR or tunnel-lighting code;
- no colour options for players: only fixed team colours (`src/ui/options.c:1676-1677`; `src/profile/battle.h:106`,
  `:117-118`) and the controller light-bar setting (`src/ui/options.c:1012`, `:5982`). Mod files can set a mod arena's
  sky colour and a character's radar colour (`src/mods/mod_arena.c:12`, `:103`; `src/mods/mods.c:256-262`), but those
  are keys for modders, not player options;
- no fog: "There is no fog" (`docs/RENDER_PLAN.md:54`).

| Feature (PC mod builds) | In OpenTM2 | If the owner switched to OpenTM2 |
|---|---|---|
| **Day and night.** A per-level time of day; the TIME page (DAY/NIGHT, TIME, FREEZE TIME, DAY LENGTH, SUN SHADE); SUNSET TINT. | None | **Lost.** The technique and the per-level choices could be rebuilt in OpenTM2's renderer (medium to large). |
| **Tunnel light.** TUNNEL SHADE, TUNNEL ALWAYS LIT, LAMP OUTAGES; per-tunnel car tints and dark tunnel walls so far only as previews. | None | **Lost.** The zone data may carry over if the PlayStation and PC levels share coordinates (unverified). |
| **Fire light.** HEAT GLOW lights nearby cars, walls and ground; glowing fire sprites; FIRE FLICKER; the GLOW FX page. | None | **Lost.** OpenTM2's depth buffer would make soft light pools easier there. |
| **The COLORS page.** Six-digit colour codes per level for sky, glows, lamps, lava, fire, frozen and burning cars, CRT and HUD text. TINT or HUE SWAP; presets; copy to all levels; ORIGINAL on every row. Colours stay local online. | None | **Lost.** A natural contribution (medium). |
| **In-game screen filters:** CRT FILTER, CRT STYLE and B&W FILTER. | None. The only full-screen effect is a dimmed backdrop behind the online menu (patch `psyz-31`). | **Lost.** Likely simple to rebuild there as a shader pass (an assessment). |
| **FX Studio** (dgVoodoo2 and ReShade): 116 effects in 17 groups, 19 themes, reactive effects driven by a read-only memory watcher, 13 dgVoodoo profiles, FP16 HDR output. | None | **Partly portable.** ReShade also hooks Direct3D 12 and Vulkan (general knowledge, untested with OpenTM2). But the watcher's memory map, the HUD guard and the dgVoodoo profiles are tied to the PC exe. |
| **AI-upscaled texture banks** (Real-ESRGAN, reduced to the game's limits). | A CRC-matched HD texture mechanism, fed only the PC version's 2x textures and a few pictures (`src/vplus/hd_textures.c:1-13`; 208 slots, [note 05](subsystems/05-rendering-patches-late.md)) | **The pipeline is portable; the banks are not.** The banks are made from TM2's own textures, so they cannot be shipped: OpenTM2 includes no game files (`README.md:14`), and neither may this repository. The Real-ESRGAN pipeline could be offered, for each player to run on their own files. OpenTM2's atlas has 16 cells of 512 pixels and 192 of 256 ([note 05](subsystems/05-rendering-patches-late.md)); the PC arena textures it uses today are at most 256x256 ([note 07](subsystems/07-assets-disc-uibuild.md)). |
| **Readable text.** TEXT SIZE for menus and messages (to 200% or AUTO); HUD TEXT size and colour. | A HUD size of 50-150%; menus drawn sharp at window resolution; no text colour option | **Partly moot.** OpenTM2's menus are already sharp. HUD text colour is lost. |
| **Name tags.** Over the targeted car within missile range, in health colour; hidden after the car is fully behind scenery; white while the player is away; player names; 32-character kill lines. | Markers with health and names, off by default, with no occlusion test (`src/vplus/world_marks.c:1-30`) | **A small, clear contribution** (occlusion and the away state). |
| **DEBUG and CHEATS pages.** TIME, CAMERA, GRAPHICS, ONLINE, CAR FX and OPPONENT AI pages; INFINITE HEALTH, AMMO and TURBO; GOD MODE; RC CAR TEST; FLY MODE. | No such pages. Tests use nearly 500 `TM2PC_*` environment switches (484 are read in `src/`, [note 16](subsystems/16-tests-qa-perf.md)); the game's own cheat codes still work (`src/runtime/input.c:337-341`). | **Lost** as pages. |
| **The 1997 PC version itself.** It needs no PlayStation disc. It keeps the PC's own content and tuning: Santa, the 2x arena art, 60 Hz timers, the longer machine-gun range. | Needs the player's own PlayStation USA disc image. It refuses any disc whose executable is not the retail size (737,280 bytes) and reads the game's data from it; the release build then runs its own executable image. The PC version is optional, used for sharper art and Santa (`README.md:14`, `:33-37`; `src/main.c:482-564`; `src/vplus/vplus.c:78-79`). | **Every player needs a PlayStation USA disc image.** |
| **Car import pipeline.** The converters written in the mod's model build chain turn Head-On, Harbor City and Rogue Trip vehicles into PC car files for a test slot (the Rogue Trip converter builds all 16); extended car numbers 15-63; a bigger, 8 MB block for the match's car models (the x97m "BIGDPC" build; DPC is the PC model file type). | No model converter; it is "planned" (`assets/mods/skins/_TEMPLATE/GUIDE.txt:82`). Characters need PlayStation model files. | **The converter code is portable in principle; its output is not.** The PC model files keep the PlayStation's model header layout ([pilot 06](rosetta/06-car-slots-and-car-files.md)). The vehicles come from other commercial games, so only the converters can be offered, for each player to run on their own files. |
| **Black-box game tests.** SendInput keys, read-only memory reads, screenshots, launchers that restore the registry, identity-checked stock cars, a test lock while the owner plays. Also offline level renders with per-face light, zone sheets and pixel-diff checks. | An in-process harness driven by environment switches. Its route tools write data but draw no maps. | **Keep either way.** The level renderer would help OpenTM2's arena modders. |
| **Release kit tools:** INSTALL, UPDATE, CHECK (313 game files), FIREWALL, DIAGNOSTIC, HANG_REPORT. | An in-game updater, disc validation, logs, UPnP | **Mostly superseded.** |
| **Fixes for DirectPlay play:** NET PAUSE FIX, NET PICKUP FIX, ONLINE HUD, cheats off online, ONLINE MENU, HOST LEFT. Not yet tested on two PCs. | Its own design covers these: nothing pauses online, the rules are forced online, the host migrates. | **Moot** under OpenTM2. The knowledge stays useful for the PC exe. |

**What switching would cost:**
- **Discs.** The owner and every online partner need the PlayStation USA disc image.
- **Graphics.** The mod's in-exe graphics layer is lost until it is rebuilt: lighting, colours, the in-game CRT and
  B&W filters, and HUD text colour. So are FX Studio's watcher, dgVoodoo profiles and HUD guard. Its ReShade effects
  would probably still run (untested).
- **PC knowledge.** The mod's PC-exe addresses and patching know-how no longer apply.

**What switching would bring:**
- Every "impractical (adopt)" item above.
- An open renderer: there, a CRT pass or a colour tint is ordinary shader code instead of an x86 patch. This is an
  assessment, not a measured cost.

**What the owner could bring to OpenTM2** ([H11](handoffs/H11-port-pc-mod-features-to-opentm2.md),
[H12](handoffs/H12-collaboration-and-upstream.md)):
- the lighting and colour features as switchable options;
- name-tag occlusion;
- the car converters and the texture-upscaling pipeline, as code each player runs on their own files (never the
  converted cars or the upscaled banks, which are made from commercial games' files);
- the PC file-format and PC-exe knowledge;
- the black-box testing method.

## 3. Features neither has (opportunities)

Each "OpenTM2 lacks it" below was checked in its source: no matches, or the feature is marked as planned.

| Opportunity | Why it matters | Closest pieces today | Best home and effort |
|---|---|---|---|
| **AI difficulty 1-10** (roadmap N13, F2) | The owner's first pick; three steps are coarse. | OpenTM2: Easy, Medium, Hard and a "CPU logic" choice (`src/settings.c:292`, `src/profile/battle.h:25`). PC: the levers are mapped. Difficulty sets a performance percent (75, 120 or 140), the fire interval and the fire chance ([pilot 02](rosetta/02-ai-and-difficulty.md)). | PC mod, then offer it upstream ([note 10](subsystems/10-vplus-fixes-balance-ai.md)). Medium ([H02](handoffs/H02-ai-difficulty-system.md)). |
| **A test bot that plays like a human** (N14, N15) | Measures AI strength and level difficulty. | OpenTM2 has pad scripts, a stuck-car rule, an AI trace and a match schema, but no bot that plays like a human ([note 16](subsystems/16-tests-qa-perf.md)). The PC mod has the scripted kit and the watcher. | PC mod. Medium to large ([H10](handoffs/H10-ai-playtest-bot-on-opentm2.md)). |
| **A rating ladder for AI settings** | Turns "harder" into numbers. | OpenTM2's OpenSkill `rate()` (`tools/master/ranked_stats.c:177-218`) | Either. Small to medium. |
| **A training mode:** hit boxes, damage numbers, frozen enemies | Practice. | PC: GOD MODE and the OPPONENT AI rows. OpenTM2: infinite-ammo game types, photo mode. | PC mod. Small to medium. |
| **A level editor and new arena geometry** (N17) | New arenas, not just copies of Holland. | OpenTM2: route generators (`tools/routes/`) and the level-13 loader, but no model writer. PC: the same `TERRAIN` route files; the mod's lab levels already load their own files ([1.11](#111-partial-overlaps-not-counted-as-gaps)), and [pilot 04](rosetta/04-levels-and-routes.md) maps the formats, limits and loaders, with a reader script. | Both; route tools first. XL ([H04](handoffs/H04-level-formats-and-structure-study.md)). |
| **A level survey tool** (N18) | Measured path widths, heights and sightlines. | OpenTM2: route readers. PC mod: the offline level renderer. [Pilot 04](rosetta/04-levels-and-routes.md): every arena's counts, starts and fall heights, and `terrain_dump.py` (not yet run on real files). | PC mod. Medium. |
| **Blender vehicle templates and a 3D-format converter** (F9) | New cars without hand-made model files. | OpenTM2: planned only. PC mod: converters for other games' vehicles. | Both. Large ([H05](handoffs/H05-car-pipeline-and-new-car-slots.md)). |
| **Dynamic lights:** headlights and tail lights at night, soft circular fire light | Wanted by the owner. | PC: fire light on whole level faces, with hard edges; three circle-glow side builds. OpenTM2: none, but it has a depth buffer. | PC mod, after the depth buffer. Large ([H06](handoffs/H06-rendering-fixes-transfer.md)). |
| **In-engine fog and weather** | Atmosphere. | The game never uses fog (`docs/RENDER_PLAN.md:54`). FX Studio's fog and rain are screen effects only. | Either. Medium to large. |
| **HD texture packs beyond the game's limits** | Sharper art. | OpenTM2: CRC-matched slots, fed only PC textures. PC: texture banks reduced to the game's limits. | Easier in OpenTM2 (medium). Large in the PC mod. |
| **Sound replacement packs** | New sounds for every car. | OpenTM2: per-character sounds only. PC: a bank of at most 70 waves and 2,500,000 bytes, plus the WALL SOUND WAV path ([pilot 09](rosetta/09-audio-and-music.md)). | PC mod. Small to medium ([H15](handoffs/H15-audio-and-music.md)). |
| **Tournament packs** (community campaigns) | Ready-made campaigns. | OpenTM2 checks them but does not load them yet (`assets/mods/README.txt:12`, `src/mods/mods.c:407-418`). | OpenTM2. Medium. |
| **Dedicated servers** | Always-on games. | OpenTM2: planned (`docs/ONLINE_PLAN.md:21-30`). | OpenTM2. Medium. |
| **Accessibility:** colour-blind palettes, a high-contrast HUD, language options | A wider audience. | Neither has them. The mod's COLORS page gives raw colour control. | Both. Small to medium. |
| **More TM1 content** (Crimson Fury, Darkside, Yellow Jacket) | Nostalgia. | OpenTM2 plans them as characters (`docs/MODDING.md:213-218`). PC mod: the x97n exe already puts Darkside and Crimson Fury in car slots 0 and 7, with their own `DS` and `CF` car files on Hammerhead's and Roadkill's stats ([pilot 06](rosetta/06-car-slots-and-car-files.md) F21); more is roadmap F5. | Either. Large each. |
| **Ray tracing** | A modern look. | PC: RTX Remix runs the game but without ray tracing. OpenTM2: none. | Neither soon. XL. |

## 4. Priorities: value x effort

Effort is for the PC mod. *S* is one or two builds, *M* a few builds, *L* a build chain of a week or more, *XL*
open-ended. *Adopt* means only by adopting OpenTM2. A build takes about 2-2.5 hours when it passes first time. The
order follows the owner's stated priorities first, then value against effort.

| Rank | Item | Section | Value | Effort | First step |
|---|---|---|---|---|---|
| 1 | AI difficulty 1-10 (roadmap N13, F2) | [3](#3-features-neither-has-opportunities) | High | M | Turn [pilot 02](rosetta/02-ai-and-difficulty.md)'s levers into a spec ([H02](handoffs/H02-ai-difficulty-system.md)) |
| 2 | A level survey tool (roadmap N18) | [3](#3-features-neither-has-opportunities) | Indirect (high) | M | Run [pilot 04](rosetta/04-levels-and-routes.md)'s `terrain_dump.py` on the owner's PC `TERRAIN` files (output kept local); add the measurements to the offline level renderer |
| 3 | A two-PC state log and a build check, before the two-PC test (N12) | [1.1](#11-online-infrastructure) | High | S-M | Read how the PCs sync ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F15); log health, kills and pickups on both PCs by event and time; compare the logs |
| 4 | Deterministic test mode: input tape, fixed seed and frame ticks, hash log | [1.8](#18-qa-and-tooling) | Indirect (high) | M | Fix the seed and each frame's ticks, feed inputs at the input read, keep the view and draw distance ([H08](handoffs/H08-deterministic-testing.md)) |
| 5 | Music from files, with music and effects volumes | [1.5](#15-audio-and-video) | High | S-M | Ask the owner first (no audio wish is recorded); then prototype route A (a `winmm` wrapper) with looping WAV, keeping the Dark Tooth alternation ([pilot 09](rosetta/09-audio-and-music.md)) |
| 6 | Offline Deathmatch with respawns | [1.2](#12-game-modes-rules-and-fixes) | High | M | Confirm the car reset (`0x437850`, [pilot 08](rosetta/08-players-cars-and-match-rules.md)); add a DEBUG row |
| 7 | Retail-bug fixes as switchable rows with ORIGINAL | [1.2](#12-game-modes-rules-and-fixes) | Medium | S each | Take [pilot 03](rosetta/03-weapons-and-specials.md)'s Vanilla Plus table one row at a time |
| 8 | Depth buffer | [1.4](#14-rendering-and-display) | High | M (cars only), L-XL (full) | A car-only depth test for car flicker (D11), then full depth ([pilot 07](rosetta/07-draw-order-and-depth.md), [note 05](subsystems/05-rendering-patches-late.md)) |
| 9 | Gun Game, King of the Hill, Juggernaut, teams | [1.2](#12-game-modes-rules-and-fixes) | Medium | M each | After Deathmatch; [H14](handoffs/H14-match-modes-and-local-multiplayer.md) |
| 10 | Kits that ship a patch, and a hash-checked update | [1.9](#19-distribution-and-updater) | Medium | S-M | [H13](handoffs/H13-distribution-without-game-files.md) |
| 11 | The secret arenas with computer cars | [1.2](#12-game-modes-rules-and-fixes) | Medium | M | Run [pilot 04](rosetta/04-levels-and-routes.md)'s `terrain_dump.py` on the three arenas' `TERRAIN` files, then patch their loaders' counts and start lists ([H04](handoffs/H04-level-formats-and-structure-study.md)) |
| 12 | An outside stats tracker with feats | [1.7](#17-profiles-and-progression) | Medium | S-M | Reuse OpenTM2's match tally schema with the watcher's reads |
| 13 | A human-like test bot and an AI rating ladder | [3](#3-features-neither-has-opportunities) | Indirect (high) | M-L | Bot metrics from the death and damage sites |
| 14 | Easy Energy Attacks | [1.10](#110-accessibility-and-ux) | Medium | S-M | Check how the PC reads the energy-attack codes |
| 15 | Discord presence helper | [1.1](#11-online-infrastructure) | Low | S | Port the IPC framing (see 1.1; MIT, credit OpenTM2) |
| 16 | Host migration that keeps the match going | [1.1](#11-online-infrastructure) | High | L | After the two-PC test and a study of how the PCs sync; [H07](handoffs/H07-online-architecture.md) |
| 17 | 16-car matches | [1.3](#13-local-multiplayer) | Medium | L | Lift the limits in [pilot 08](rosetta/08-players-cars-and-match-rules.md)'s list, in order |
| 18 | Hor+ widescreen in the exe | [1.4](#14-rendering-and-display) | High | L | Start from the mod's x-squeeze hook `0xE10D00` with k from the window's aspect; stretch the frame and squeeze the HUD back |
| 19 | Data-driven character mods | [1.6](#16-mods) | High | L | Build on the extended car table ([H05](handoffs/H05-car-pipeline-and-new-car-slots.md)) |
| 20 | 3-4 player split screen | [1.3](#13-local-multiplayer) | High | L | Only if couch play becomes a goal; start from the 13 view guards ([pilot 08](rosetta/08-players-cars-and-match-rules.md) F16) |
| 21 | Rollback, resync, joining a running match, more than 8 online players, kill cam, replays | [1.1](#11-online-infrastructure), [1.4](#14-rendering-and-display) | High | Adopt | A hands-on test first ([H09](handoffs/H09-hands-on-opentm2-evaluation.md)); [STRATEGY.md](STRATEGY.md) |

How to read the table:
- **Ranks 1-2 follow the owner's order.** The roadmap marks N13 (the AI difficulty research) "do first" and N18 (the
  level study) "first task".
- **Ranks 3-12 are mostly small or medium,** and nearly all start from patch points or helpers the pilots already found.
  Rank 3 serves the two-PC test (N12) and rank 4 the build chains (F8). Music (rank 5) ranks on value and effort
  alone: the owner has recorded no audio wish, so it is an offer, not a roadmap item.
- **Ranks 16-20 are large,** with clear first steps.
- **Rank 21 is the line** between patching the PC exe and adopting OpenTM2.

## Sources

- **Subsystem notes 01-17** ([index](README.md#subsystem-notes)), and the OpenTM2 v1.1.11 source as cited.
- **Rosetta pilots:**
  - [01 car stats](rosetta/01-car-stats.md) (done firsthand);
  - [02 AI and difficulty](rosetta/02-ai-and-difficulty.md);
  - [03 weapons](rosetta/03-weapons-and-specials.md);
  - [04 levels and routes](rosetta/04-levels-and-routes.md);
  - [05 radar, views and HUD](rosetta/05-radar-views-hud.md);
  - [06 car slots](rosetta/06-car-slots-and-car-files.md);
  - [07 draw order and depth](rosetta/07-draw-order-and-depth.md);
  - [08 players and match rules](rosetta/08-players-cars-and-match-rules.md);
  - [09 audio](rosetta/09-audio-and-music.md).
- **The owner's roadmap, release notes, FX Studio and review pages,** summarized without private details.
- **Related documents:** [EVALUATION.md](EVALUATION.md), [ROADMAP_MAPPING.md](ROADMAP_MAPPING.md),
  [STRATEGY.md](STRATEGY.md), [QUESTIONS.md](QUESTIONS.md).
