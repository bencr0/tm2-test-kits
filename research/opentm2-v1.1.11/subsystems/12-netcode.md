# Netcode: UDP transport, sessions, rollback, lobby, friends and voice (OpenTM2 v1.1.11 subsystem notes)

> Scope: OpenTM2's online play from the socket up: packet formats, reliable channel, star relay, rollback engine and game state, desync checks, host migration, game-loop hooks, lobby handshake, NAT traversal, friends, Discord, Opus voice and the network tests. Files: `src/net/{net_udp,session,rollback,rb_state,game_tm2,lobby,friends,upnp,discord,voice,voice_io}.c/.h`, `docs/ONLINE_PLAN.md`, `tools/net_sim/**`, `tools/test/net_lobby.py`, `tools/test/net_lockstep.py`.

## Summary

OpenTM2 ships a finished, well-tested rollback netcode built around the PS1 game's fixed 20 steps a second (`src/net/session.h:16`).
- **Topology.** One machine hosts and relays every machine's inputs: a star of up to 16 machines and 16 players over one UDP socket with its own reliable channel (`src/net/session.h:6-26`).
- **Rollback.** Each machine schedules its own inputs 1 step (50 ms) ahead and guesses a missing remote input as "the last one again". It re-runs up to 8 steps (400 ms) when a guess was wrong, or up to 16 for other non-host machines' players under Play On's slack (`src/net/game_tm2.c:907-911,997-1003`, `src/net/rollback.c:183-226,241-246`, `src/net/rb_state.c:34`).
- **State and desyncs.** A state is the PS1 RAM spans that a generated region table marks, plus the port's own blocks. Every 8th confirmed step the clients send a hash, and the host resyncs a machine that differs with its own state, whole or as a delta (`src/net/rb_state.c:1-15`, `src/net/session.c:1094-1155`).
- **Around it:** host migration, mid-match joining (watch, then play from the next match or Versus stage) and rejoin, moderation, LAN discovery, hole punching with a relay fallback, UPnP, friends, Discord presence and Opus voice. A toy-game network simulator (11 scenarios) and multi-copy Python harnesses test it all.

None of the code can go into the 1997 PC exe: rollback needs a simulation that can be saved and re-run without drawing, which OpenTM2 gets from decomp-built hooks. For the TM2 PC mod the value is design knowledge (host migration for F1, stall handling for F3, render-dependent simulation as an F4 lead) and test technique for N12/D4, plus a clear benchmark of what modern online would mean if the project adopted OpenTM2.

## Files

| File | Lines | Role |
|---|---|---|
| `src/net/net_udp.c` / `.h` | 249 / 37 | UDP socket, node addresses, LAN broadcast, relay wrapping |
| `src/net/session.c` / `.h` | 1,382 / 171 | The network match: packets, reliable channel, relay, hashes, joins, state transfer, migration, fills, chat/votes/kicks, voice relay |
| `src/net/rollback.c` / `.h` | 309 / 91 | Game-agnostic input-delay and rollback engine |
| `src/net/rb_state.c` / `.h` | 985 / 36 | TM2 state: save/load, masked hash, re-runs, desync diagnostics |
| `src/net/game_tm2.c` | 2,057 | Game-loop glue: input seam, state packing and deltas, High Ping Assist, notices, lag simulator, mid-match join/rejoin |
| `src/net/lobby.c` / `.h` | 1,417 / 215 | Handshake, lobby, LAN/master browser, relay fallback, migration, kick/ban/password |
| `src/net/friends.c` / `.h` | 212 / 36 | Friend codes, presence, results via the masters |
| `src/net/upnp.c` / `.h` | 307 / 12 | UPnP IGD port mapping |
| `src/net/discord.c` / `.h` | 357 / 12 | Discord Rich Presence and Ask to Join over local IPC |
| `src/net/voice.c` / `.h`, `voice_io.c` / `.h` | 117 / 35, 214 / 18 | Opus codec, jitter buffer; SDL3 mic/speakers, push-to-talk, auto gain |
| `docs/ONLINE_PLAN.md` | 299 | Plan and build log with measurements (partly stale) |
| `tools/net_sim/net_sim.c`, `lobby_test.c`, `master_friends_test.c`, `CMakeLists.txt` | 532, 318, 192, 47 | Simulated-network scenarios; loopback lobby checks; friends against a local master (Windows) |
| `tools/test/net_lockstep.py`, `net_lobby.py` | 79, 263 | Two copies compared frame by frame; N copies through the menus |
| Supporting reads | various | `src/net/master.h` (92), `src/runtime/hle.c:185-200,280-310`, `src/runtime/bios.c:102-115`, `src/vplus/killcam.c:350-362`, `src/vplus/cars.h:12-38`, `src/ui/options.c:15802-15803`, `tools/recomp/recompile.py:469-474,577-584` |
| Not read (other slices) | - | `src/net/lobby_mods.c/.h`, `src/net/ranked.h`, `tools/master/**` |

Nothing was built or run. The TM2-Decomp and Opus submodules are empty in this archive. So the decomp's `ONLINE_ROLLBACK.md`, the per-build `rollback_regions.tsv` and Opus could not be checked. The `HARDENING.md` that `ONLINE_PLAN.md` cites is OpenTM2's own `docs/HARDENING.md`, which is present (another slice).

## How it works

### Transport and packets

- **Ports.** UDP 27520 for game and lobby, 27521 for LAN discovery (`src/net/net_udp.h:8`) and 27522 for the master (`src/net/master.h:54-74`).
- **Relay wrapping.** A relayed packet goes to a master as `0x53, 9, 16-byte dotted IP, port, payload`. The master returns it as `0x53, 10` with the sender's address. Wrapped packets are accepted only from known relays (`src/net/net_udp.c:52-66`, `src/net/net_udp.c:222-239`).
- **Windows lesson.** `SIO_UDP_CONNRESET` is switched off and repeated `WSAECONNRESET` errors are skipped. An ICMP "port unreachable" from a departed machine had made reads fail, and the relay fell behind (`src/net/net_udp.c:89-97`, `src/net/net_udp.c:216-219`).
- **Header and tag.** After the lobby's 1-byte channel ('H' hello, 'L' lobby, 'M' match; `src/net/lobby.c:18,129-140`), every session packet starts with magic (2 bytes), type and sender node (`src/net/session.c:150-155`). The magic is `0x4E54 ^ tag`, with the tag taken from the match seed, so the last match's late packets drop (`src/net/session.c:1309`, `src/net/game_tm2.c:1983-2028`).

| Type | Content | Where |
|---|---|---|
| P_INPUT (1) | Step, clock and echoed clock (gives RTT), away reasons, fills, `known[16]` per slot, up to 128 acks, runs of 8-byte inputs | `src/net/session.c:677-772,1011-1035` |
| P_REL (2) | Reliable message: 16-bit id, length, payload; 16 kinds (slots, state chunks, join, chat, votes, kicks, bases, fills, handover) | `src/net/session.c:9-11,211-246` |
| P_HASH (3) | Step, state hash, the step of the last host state it loaded (-1: none) | `src/net/session.c:1094-1155` |
| P_VOICE (4) | Speaker, sequence, Opus frame; host relays at most 8 talkers | `src/net/session.c:758-772` |
| P_BYE (5) | Leaving now; sent 3 times so nobody waits 5 s | `src/net/session.c:601-608,689` |

**Reliable channel.** It behaves like a small TCP (`src/net/session.c:16-28,178-197,1037-1092`):
- in-order delivery with a 256-message hold buffer, and acks carried on input packets;
- SRTT as a 7/8 average, and RTO = 1.5 x SRTT + 30 ms, clamped to 150-1500 ms;
- a congestion window: 64 at the start, slow start, halved on repeated loss, never under 32;
- byte pacing per peer.

The window was added after six states (7.5 MB) sent at once starved one machine for 40 s (`src/net/session.c:20-26`).

### Rollback engine

- **Interface.** 16 slots, an 8-byte input per slot per step, and callbacks `save`, `load`, `advance`, `checksum` (`src/net/rollback.h:16-32`).
- **Inputs.** A local input is stored for `now + delay + extra` (`src/net/rollback.c:156-170`). A remote input that differs from the one used marks a rollback (`src/net/rollback.c:119-133`). The host may override a late slot's input; this is the "fill" (`src/net/rollback.c:137-152`).
- **Prediction** is the slot's latest known input (`src/net/rollback.c:183-192`).
- **A step** is save, checksum every Nth step, inputs, advance (`src/net/rollback.c:194-209`). A catch-up reloads the bad step and re-runs to now (`src/net/rollback.c:211-226`).
- **Stall rule.** A machine waits when it is more than `window` steps past the least-known slot (`src/net/rollback.c:238-256`). Window 0 is lockstep (`src/net/session.c:1301-1305`).
- **Limits.** A 1,024-step input ring, 51 s; 128 ran out over the relay (`src/net/rollback.h:19`). A host-filled slot may run 8 more steps on prediction (`src/net/rollback.h:64-71`).

### Game state

- **When.** With the decomp's `STEP_SPLIT` (`portRollbackOptions` bit 0x100), the loop runs a whole step, then draws. The state is taken at `pauseMenu`, after the frame went to the GPU (`src/net/rb_state.c:1-15`, `docs/ONLINE_PLAN.md:88-98`, `src/ui/options.c:15802-15803`).
- **Contents** (`src/net/rb_state.c:34-37,69-86,228-255`):
  - guest RAM spans from the build's `rollback_regions.tsv`, compiled in by `tools/recomp/recompile.py:577-584` (not in this archive);
  - the BIOS and port random seeds;
  - every human's input;
  - model node fields;
  - the kill cam's kept port blocks (up to 128) plus up to 48 of rollback's own (`src/vplus/killcam.c:62`, `src/net/rb_state.c:105-111`).

  There are 20 state slots.
- **Kept live, never rolled back:** the rear-view flags and `timerTicsAccum` (0x801FA3B8). Restoring the latter broke the loop's pacing and the machines' clocks drifted apart (`src/net/rb_state.c:102-103,431`, `docs/ONLINE_PLAN.md:95-97`).
- **Re-run.** `portRunStep` with `portResimulating` set: nothing drawn or heard; sounds reconciled and palettes uploaded once after (`src/net/rb_state.c:434-458`).
- **Hash.** FNV-1a over the hash spans, minus 42 masked ranges (per-machine cameras, view table, task-loop words) and the human records' camera bytes (`src/net/rb_state.c:297-326,387-425`, `src/vplus/cars.h:27-36`). It takes under 1 ms (`docs/ONLINE_PLAN.md:126`). The kill cam's hash is mixed in: `rbs_hash() ^ kc * 0x9E3779B1u` (`src/net/game_tm2.c:332`).

### Game-loop integration

- **Hooks.** `netplay_poll` runs every VBlank (`src/runtime/hle.c:198`). `rbs_live_step` and `netplay_frame` run at SetFrameStart; a re-run there skips them: it re-hashes the kill cam, runs the feats frame and calls the game's own SetFrameStart (`src/runtime/hle.c:292-303`). Inputs pass through the kill cam's seam, `netplay_input(kind, player, live)` (`src/vplus/killcam.c:356-359`).
- **Inputs.** Four 16-bit words per player (`src/net/game_tm2.c:136-146,230-249`):
  - buttons, active-low (neutral 0xFFFF; Start, 0x0008, forced off online);
  - steering (neutral 4096);
  - the easy-energy word (neutral 0);
  - throttle (neutral 4096).

  The host's back-to-lobby flag is bit 0x8000 of the throttle word. Its earlier place, bit 0x0008 of the easy word, collided with a weapon-switch safety and ended matches at their start.
- **Timing.** A step is 3 VBlanks (`src/net/game_tm2.c:196-217`). The input delay is 1 step with rollback, 2 with lockstep (`src/net/game_tm2.c:907-911`). The window has been 8 since v1.1.7; with 4, a 200 ms Wi-Fi spike froze every machine. The change cut host-decided steps in a 5-machine spike test from 994 to 6 (`src/net/game_tm2.c:997-1003`).
- **High Ping Assist.** Above 190 ms, a machine sends its own inputs ceil((ping - 190)/50) steps early, at most 4. A step is added if the host still decided over 1% of its steps (`src/net/game_tm2.c:912-972`). Measured: 189 ms, 0% decided; 217 ms, 4%; 285 ms, 11%; 290 ms and up, nearly all (`src/net/game_tm2.c:915`).
- **Waiting.** Named notices: "WAITING FOR PLAYERS", "HOST DROPPED / Finding a new host...", "Transferring host to NAME...", "YOUR CONNECTION IS LAGGING" (`src/net/game_tm2.c:1437-1499,1674`). While it waits, the game keeps sending and calls `SDL_PumpEvents()` (`src/net/game_tm2.c:1519-1579`).
- **Giving up.** 60 s of silence while loading. In battle, 10 s of silence or 60 s of waiting, and then the match goes on alone (`src/net/game_tm2.c:1571-1575`).
- **Telemetry.** Every 600 steps a line logs hashes, desyncs, stalls, rollbacks, catch-ups, the longest gap between steps, host-decided steps, and each machine's ping and relay use (`src/net/game_tm2.c:1677-1690`).
- **Lag simulator.** `TM2PC_NET_LAG_MS`, `_JITTER_MS`, `_LOSS`, `_SPIKE=ms,every_s,for_s` and `_LAG_NODES` (`src/net/game_tm2.c:1072-1133`).

### State transfer and desync recovery

- **Whole state ('Z').** Guest RAM, port blocks, VRAM, texture banks and SPU RAM, packed with zero-run RLE plus deflate: 50.9 MB down to 3.6 MB (`src/net/game_tm2.c:353-476,632-676`, `docs/ONLINE_PLAN.md:294`).
- **Delta ('D').** Each machine loads the battle itself. The joiner sends FNV-1a-64 hashes of its own 4 KB blocks; the host sends only the blocks that differ, deflated. Screen buffers and the 3.9 MB drawing packet buffers are per-machine and left out. Measured (with 16 KB blocks then): 65 of 3,105 blocks differed, about 300 KB against 3.5 MB (`src/net/game_tm2.c:477-630`, `src/net/game_tm2.c:599-605`).
- **Delivery.** 1000-byte chunks; once complete, the state is loaded and `rb_restart_at(step)` called (`src/net/session.c:273-340,357-529`, `src/net/rollback.c:273-300`).
- **Detection and resync.** Clients hash every 8th final step. The host counts desyncs and resyncs that machine at most once a second, holding the match until the state is acked (`src/net/session.c:786-799,1104-1155`).
- **Diagnostics:**
  - 4 KB piece dumps (`src/net/rb_state.c:362-394`);
  - field-grouped resync diffs (`src/net/rb_state.c:757-985`);
  - a per-step history of BIOS `rand()` callers (`src/runtime/bios.c:102-107`, `src/net/rb_state.c:502-536`);
  - negative controls: a bad hash, and `TM2PC_NET_TEST_POKE` lowering player 1's health on one machine (`src/net/session.c:1147-1149`, `src/net/rb_state.c:131-138`);
  - an offline re-run check (`src/net/rb_state.c:474-654`).

### Host migration (`docs/ONLINE_PLAN.md` section 9)

- **Addresses.** The lobby state carries every machine's address, so any machine can reach any other (`src/net/lobby.c:181-257`).
- **Successor rule.** Every machine applies the same rule (`src/net/session.c:645-656`):

```c
int want = s->next_host; /* (a handover: the machine the host chose, if it is still here) */
if (want >= 0 && want < SES_MAX_NODES && want != n && (want == s->node || s->peer[want].present)) next = want;
for (int pass = 0; pass < 2 && next < 0; pass++)
    for (int o = 0; o < SES_MAX_NODES; o++)
        if (o != n && (o == s->node || s->peer[o].present) && (pass || !((s->watchers >> o) & 1))) { next = o; break; }
if (next < 0) next = s->node;
```

- **Taking over.** The new host gathers inputs for 400 ms and winds every peer's known step back by 16, then ends the old host's slots (`src/net/session.c:657-666,923-925`). The others send every slot to it for 800 ms (`src/net/session.c:667-673,1058`). In the lobby (not during a match), the host's "Make host" names a successor and then rejoins it as a player (`src/net/lobby.c:649-657`, `src/net/session.c:1164-1170`, `src/ui/options.c:4421-4424`).
- **Cut-off rule.** A new host that has heard nobody since the old host went quiet decides that it was the one cut off, and leaves (`src/net/session.c:897-921`).
- **Timeouts.** 5 s of silence means gone; 2 s had dropped a PC that stalled. The limit is 20 s while loading, awaiting a state or watching a kill cam (`src/net/session.h:18-24`, `src/net/session.c:884-893`).
- **Forgiveness.** After its own stall of over 1 s, a machine forgives the others' silence (`src/net/game_tm2.c:1411`, `src/net/session.c:1321-1325`). While not stepping, it keeps sending with an away reason (`src/net/game_tm2.c:1955`).
- **Leavers.** A leaver who held a CPU/OPEN spot has the car taken over by a computer driver (`portHumanHandOver`), returned if the player rejoins; not in Survival or a co-op tournament, nor for a car that is down, and other leavers' cars leave the match (`src/net/game_tm2.c:1201-1253`, `src/ui/options.c:3743-3746`, `src/vplus/fixes.c:7800-7809`, `docs/ONLINE_PLAN.md:230-245`).
- **Caveat.** The playlist and bans stay with the old host (`docs/ONLINE_PLAN.md:225-226`).

### Lobby, NAT traversal, friends, Discord, voice

- **HELLO.** It carries "TM2L", a build id (an FNV-1a hash of the exe file), the player count, a machine id and a 24-byte password, unencrypted. Refusal codes: 1 build, 2 full, 3 banned, 4 password (`src/net/lobby.c:24,93-114,681-761`).
- **Relay fallback.** Hellos repeat every 500 ms; after 3 s with no answer the joiner goes through the relay (`src/net/lobby.c:20-23,1073-1081`).
- **Masters.** Machines register every 4 s; INTRO then 3 PROBEs each way punch the NAT. The master relays at most 1 MB/s per sender, and the game splits 600 KB/s among its relayed machines (`src/net/lobby.c:857-921`, `src/net/master.h:1-74`, `src/net/game_tm2.c:39-40`).
- **LAN and region.** LAN search uses "TM2Q"/"TM2A" broadcasts (`src/net/lobby.c:951-1039`). The region comes from Windows' `GetUserGeoID` (`src/net/lobby.c:258-310`).
- **Moderation.** A kick no longer keeps anyone out; a ban blocks the address, machine and online ids for 3 hours (`src/net/lobby.c:692-706,1371-1387`). Vote kick and back-to-lobby votes need a majority within 30 s (`src/net/session.c:954-973`, `src/net/lobby.c:326-418`).
- **UPnP.** SSDP out of every adapter (a VPN adapter had been picked), a UDP mapping renewed every 50 minutes, a CGNAT warning and a `--upnp-check` diagnostic (`src/net/upnp.c:1-11,107-299`).
- **Friends.** A 5-byte id is shown as a Crockford base-32 code "XXXX-XXXX"; presence is polled every 4 s (`src/net/friends.c:101-115,160-212`).
- **Discord.** [opcode, length, JSON] frames on `\\.\pipe\discord-ipc-N`, with SET_ACTIVITY and ACTIVITY_JOIN (`src/net/discord.c:1-12,61,222-223,262,291`); `src/net/discord.c:134-155` registers the game's launch command for Ask to Join.
- **Voice.** Opus at 48 kHz mono, 20 ms frames and 16 kbit/s, with FEC tuned for 5% loss and a jitter buffer. Push-to-talk or open mic, and auto level to -20 dBFS (`src/net/voice.h:10-13`, `src/net/voice.c:30-31`, `src/net/voice_io.c:15-60`).

### Test tools

- **`net_sim`** runs 11 scenarios: four, sixteen, split, desync, join, migrate, bad_net (150 ± 60 ms, 15% loss), voice, voice_cap, lobby, laggy (+600 ms) (`tools/net_sim/net_sim.c:198-208`). It passes when:
  - every 8th-step hash matches the majority;
  - every machine reaches 80% of the expected steps;
  - for voice, 90% of frames play at the right pitch (`tools/net_sim/net_sim.c:409-430,448,479`).
- **`lobby_test`** runs over loopback (`tools/net_sim/lobby_test.c:28,228-233`).
- **Python harnesses.** One compares two copies, including a joiner with another seed (`tools/test/net_lockstep.py:54-55`). The other drives N copies with `--late`, `--dropin`, `--rejoin`, `--quit-host`, `--playlist` and `--split` (`tools/test/net_lobby.py:95-108`).

## Features and behaviour

| Feature | What | Where | Maturity |
|---|---|---|---|
| Star listen-server | Host relays inputs; 16 machines, 1-4 local players each | `src/net/session.h:6-26`, `src/net/game_tm2.c:38` | shipped |
| Reliable UDP channel | Ordered, acked, congestion window, pacing | `src/net/session.c:16-28` | shipped |
| Input-delay rollback | Delay 1, window 8, last-input prediction | `src/net/rollback.c:156-256` | shipped (needs decomp pieces) |
| Lockstep fallback | Window 0, delay 2 | `src/net/game_tm2.c:907-911` | shipped |
| Time sync | Ahead: wait; 2+ steps behind: one extra unseen step per loop iteration (rollback only) | `src/net/session.c:979-984`, `src/net/game_tm2.c:192-217,1539` | shipped |
| Desync detection and resync | Hash every 8th step; host's state sent | `src/net/session.c:1094-1155` | shipped |
| Delta state transfer | Block hashes; differing blocks only | `src/net/game_tm2.c:477-630` | shipped |
| Mid-match join, rejoin | Watch a running match and play from the next one (Versus Tournament: the next stage); come back as the same player | `src/net/game_tm2.c:1797-1896`, `src/ui/options.c:3736-3740,12121-12124` | shipped (the older drop-in in a CPU car's place is no longer reached) |
| Host fill, High Ping Assist | Host decides late steps; early own inputs above 190 ms | `src/net/session.c:807-858`, `src/net/game_tm2.c:912-972` | shipped |
| Host migration and handover | Successor rule, gather window, cut-off rule | `src/net/session.c:634-674` | shipped |
| Leaver's car to CPU | `portHumanHandOver` / `portHumanReturn`, for a leaver from a CPU/OPEN spot | `src/net/game_tm2.c:1201-1253` | shipped |
| Build/password check | Exe hash in HELLO; refusal codes | `src/net/lobby.c:681-761` | shipped |
| Chat, votes, kick, ban | Social controls | `src/net/session.c:1191-1249` | shipped (skimmed) |
| LAN discovery | Broadcast | `src/net/lobby.c:951-1039` | shipped |
| Hole punching and relay | Master introductions; relay after 3 s | `src/net/lobby.c:857-921` | shipped (needs project masters) |
| UPnP | IGD UDP mapping | `src/net/upnp.c:200-279` | shipped |
| Friends and presence | Friend codes, results | `src/net/friends.c:160-212` | shipped (needs masters) |
| Discord presence | Rich Presence, Ask to Join | `src/net/discord.c:1-12` | shipped |
| Voice chat | Opus, FEC, auto gain | `src/net/voice.c:30-31` | shipped (Opus absent here) |
| Lag simulator | Lag, jitter, loss, spikes | `src/net/game_tm2.c:1072-1133` | shipped (tests) |
| Desync diagnostics | Dumps, field diffs, rand history | `src/net/rb_state.c:757-985` | shipped (tests) |
| Network simulator | 11 scenarios | `tools/net_sim/net_sim.c:198-208` | shipped (tests) |
| Dedicated server | Headless host with playlists | `docs/ONLINE_PLAN.md:21-30` | plan-only |

## Game knowledge harvested

These are PS1 (USA) addresses. Their PC equivalents need the H03 rosetta work.
- **Clock.** 20 steps a second, 3 VBlanks each (`src/net/game_tm2.c:211`). `timerFrameCount` is at 0x8017EBFC and `timerTicsAccum` at 0x801FA3B8 (`src/net/rb_state.c:431,757-985`).
- **Input words.** Buttons are active-low with Start = 0x0008; steering is centred on 4096; throttle runs 0-4096 (`src/net/game_tm2.c:230-249`).
- **Records.** A human record is 0x814 bytes from `RB_humanCars`; an AI record is 0x854 bytes from 0x80188B5C (`src/vplus/cars.h:23-38`). Human health is a u16 at +0x1F0 (`src/net/rb_state.c:135`). Human-record bytes +0x006-0x007, +0x00C-0x08F and +0x10C-0x113 are per-machine camera data (`src/vplus/cars.h:27-36`).
- **Objects.** Object pointer tables: humans at 0x80180FEC, AI at 0x80188B38. The position is at object +0xA8. The pose check compares it with the record's own copy, at human +0x6FC and AI +0x73C, per the check's comment (`src/net/rb_state.c:721-755`).
- **Projectiles.** The pool is at 0x801A5B08: 16 records of 0x3D4 bytes, with type at +2, life +4, object +0x34 and target +0x38 (`src/net/rb_state.c:724-755`).
- **Flags and calls.** The rear-view flags are at 0x801809DC/E0, the level file header at 0x80019C40, and the pause menu's Quit is a call to 0x800D181C with argument 2 (`src/net/rb_state.c:102-103,145`, `src/net/game_tm2.c:1282`).
- **BIOS `rand()`.** seed x 0x41C64E6D + 0x3039, returning (seed >> 16) & 0x7FFF (`src/runtime/bios.c:102-115`).
- **Determinism breakers in the game:** the retail AI's "unseen" update throttle (it depends on the local cameras: split mode, widescreen, draw distance, mirror) and mine, flame and lightning updates that run per drawn view. Kill-cam camera picks, HUD writes and floating-point distance tests are the port's own code (`docs/ONLINE_PLAN.md:84-87`, `docs/HARDENING.md:48-50,53,55`).
- **Online rules.** No pause online (`src/net/game_tm2.c:241`). Minion's volley and invisibility are never allowed online (`docs/ONLINE_PLAN.md:140-142`).

## Quality, maturity and risks

- **Measured.** 1,000 re-run checks, all equal; 598 hashes over 2,400 steps with no desync; 0 desyncs in 150 lockstep checks (`docs/ONLINE_PLAN.md:99-136,294`). Negative controls exist. The code comments keep the field lessons (timeouts, window size, ICMP resets, relay sharing), which are the most transferable part.
- **Dependencies.** Rollback needs the decomp's `STEP_SPLIT` and region table, otherwise it falls back to lockstep. Voice needs Opus. All are absent here. Friends and the relay need masters that the OpenTM2 project runs.
- **Security.** No encryption or authentication: only the magic and a 16-bit tag. The password and friend secret travel unencrypted. The host is trusted for fills, kicks and whole states. State decoding was not audited.
- **Stale docs.** `docs/ONLINE_PLAN.md` disagrees with the code:

  | Topic | Doc says | Code says |
  |---|---|---|
  | Host silence before migration | 2 s (`:220`) | 5 s (`src/net/session.h:18`) |
  | Hashes sent | every 10th (`:146`) | every 8th |
  | Rollback window | 4 (`:97`) | 8 |
  | Joining a running match | drop in at once in a CPU car's place (`:246-257`) | watch, then play from the next match (Versus Tournament: next stage) |
  | `net_sim` scenarios | 10 (`:291`) | 11 |

  `FILL_MS = 150` is defined but never used. The host fills a late machine's step at once under the default "Laggy players: PLAY ON", and never under WAIT (`src/net/session.c:12-14,801-835`, `src/net/game_tm2.c:1527`).
- **Likely stale test.** `lobby_test` expects a kicked machine to be refused as banned (`tools/net_sim/lobby_test.c:233`), but kicks no longer ban (`src/net/lobby.c:1371-1375`). Inferred, not run.
- **Bandwidth.** A relayed match uses about 95 KB/s; a state transfer about 370 KB/s for a few seconds (`docs/ONLINE_PLAN.md:61-63`).
- **Skimmed:** the spectator, chat and vote state machines, and most of the resync diff code.

## Relevance to the TM2 PC mod

| Aspect | OpenTM2 v1.1.11 | TM2 PC mod (1997 exe) |
|---|---|---|
| Transport, sync | Own UDP; input delay plus rollback | The game's DirectPlay over a VPN; model undocumented |
| Desyncs | Hashed every 8th step; host resync | None known |
| Host leaves | Migration; a CPU drives a leaver's CPU/OPEN-spot car | HOST LEFT page (x96f); F1 at design r0 |
| Alt-Tab | Loop never blocks; keepalives | Window mode fixed (x96d); fullscreen freezes (F3) |
| Far view | Cameras per machine, masked from the hash | View 4 may freeze online (F4) |
| Reachability | LAN, hole punching, relay, UPnP | VPN required |
| Build match | Exe hash refused in HELLO | Kit results carry the exe MD5 |

- **F1 (knowledge, technique-port; high).** OpenTM2's working recipe:
  1. Every machine learns every address.
  2. One successor rule: the handover target, else the lowest node, spectators last.
  3. A 400 ms gather window, while clients send every slot to the new host for 800 ms.
  4. P_BYE x3 for an instant leave.
  5. The cut-off rule.
  6. Clear notices.

  First check whether the PC game's DirectPlay session sets DirectPlay's host-migration flag (`DPSESSION_MIGRATEHOST`; general DirectPlay knowledge, unverified in the exe). If it does, F1 may mostly mean surviving DirectPlay's host-change message.
- **F3 (technique; medium).** Waits pump events, pauses keep sending with a reason, silence during one's own stall is forgiven, and loads get 20 s. Hypothesis: a minimised exclusive-fullscreen PC game stops its loop and DirectPlay receive, so peers block. The window-mode fix (x96d) fits that.
- **F4 (knowledge; lead).** OpenTM2 lists game code whose simulation depends on what is drawn, and keeps drawing buffers out of game state. If the PC far view changes AI updates or `rand()` draws, the PCs diverge. The "freeze" may then be a sync wait (hypothesis). Per-frame car-record hashes on both PCs tell the cases apart.
- **N12/D4 (tooling; high value, small effort).**
  - Refuse a test on an exe MD5 mismatch.
  - Shape traffic like the lag simulator (`src/net/game_tm2.c:1072-1133`).
  - Hash car records with the frame counter on both PCs, and diff the first difference by field.
  - Log who is being waited for.
  - Add a negative control.

  Explicit leave messages, join timeouts (`src/net/lobby.c:23`) and deriving shared state from the step clock answer the mod's ghost-player and day-length drift issues.
- **N14 and H03 (knowledge).** The input layout, the input seam and the addresses above are starting hypotheses for the bot and the memory maps.
- **N13/F2/N16 (knowledge, low).** `portHumanHandOver` shows the AI can take over a human car mid-match (decomp request 50; the code is absent).
- **F8/H08 (technique).** The offline re-run check is a model for fast determinism tests.
- **Lacking entirely:** rollback, resync, mid-match joining and rejoin, a lobby with chat, votes, kick and ban, playlists, play without a VPN, friends, Discord presence, voice, build refusal and ping assist. Porting them into the 1997 exe is XL, and rollback is impractical there. Adopting OpenTM2 for online is the realistic path (STRATEGY, H09/H11/H12).
- **Reusable code (MIT, credit OpenTM2):**
  - `discord.c`'s IPC framing, for a presence sidecar (M);
  - `upnp.c`, for a port helper. DirectPlay's embedded addresses may defeat NAT help (low confidence).

## Open questions

1. Does the PC game's DirectPlay session allow host migration? Is it host-relayed or peer-to-peer?
2. Does the PC game send inputs (lockstep) or positions and events? Does it check sync?
3. Is the fullscreen Alt-Tab freeze the loop stopping or a DirectPlay timeout? Which PC stalls?
4. Does the PC far view (view 4) reach simulation code, such as the AI gate or `rand()`, from drawing?
5. Which ports does the game's DirectPlay use? (47624 plus a dynamic range, unverified.)
6. Would the owner accept OpenTM2 online as the long-term path for modern features?
7. What do the decomp's rollback document and a `rollback_regions.tsv` list? (H01)
8. Is `lobby_test`'s kick expectation stale?
9. What do `lobby_mods.c` and `ranked.h` add? Not read here.

## Task checklist for a future session

- [ ] 1. (N12/D4) Compare the exe MD5 of both PCs at test start, and stop on a mismatch (model: `src/net/lobby.c:93-114,721-723`).
- [ ] 2. (H03) Find the PC car records (health, position) and the frame counter, starting from the PS1 layout above.
- [ ] 3. (N12) Write a read-only sampler for both PCs that hashes car records every N frames into a CSV. Write a comparer that reports the first differing frame and field (model: `src/net/rb_state.c:724-985`).
- [ ] 4. (N12) Prove the comparer with a deliberate one-PC difference (model: `src/net/rb_state.c:131-138`).
- [ ] 5. (N12/D4) Repeat a match under shaped traffic: 100 and 200 ms, ±60 ms jitter, 5% and 15% loss, a 600 ms spike. Log freezes, ghosts and divergences.
- [ ] 6. (F3) Reproduce the fullscreen Alt-Tab freeze with timestamped logs on both PCs, and find which loop stops.
- [ ] 7. (F3) Prototype keeping DirectPlay serviced while minimised, or a shared pause with a notice. Add stall forgiveness (`src/net/session.c:1321-1325`).
- [ ] 8. (F4) Run one PC in view 4, sampling both PCs, and find the first divergence. Check the exe for simulation writes or `rand()` under draw code (rosetta 05).
- [ ] 9. (F1) Disassemble the DirectPlay session setup and host-left path. Write design r1 with the successor, gather and cut-off rules.
- [ ] 10. (F1) If DirectPlay migration exists, test host-leaves on three PCs. If not, scope a better "results, then exit" path.
- [ ] 11. (N12) Add "waiting for X since T" and a periodic summary to the online logs (`src/net/game_tm2.c:1437-1499,1677-1690`).
- [ ] 12. (H09) Play OpenTM2 online between two PCs. Capture the 600-step lines and note NAT and relay use against the VPN setup.
- [ ] 13. (H01) Read the decomp's rollback document and OpenTM2's `docs/HARDENING.md` sections 3-4, and finish the list of determinism hazards.
- [ ] 14. (Optional) Prototype a Discord presence sidecar for the PC mod (`src/net/discord.c`, credited).
