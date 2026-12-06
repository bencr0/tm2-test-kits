# Master server, accounts, relays, ranked stats and deployment (OpenTM2 v1.1.11 subsystem notes)

> Scope: the parts of OpenTM2's online play that run off the player's PC. That is the UDP master server (server list, NAT introductions, relay), profile identities and friends, the Ranked/Unranked judge, ranked stats with OpenSkill ratings, the public JSON files, the deployment kit (systemd, Docker, Caddy, Discord) and the tests. Files: `tools/master/{master.c,accounts.c,accounts.h,ranked_stats.c,ranked_stats.h}`, `tools/master/deploy/{Dockerfile,compose.yaml,setup.sh,stats_web.sh,discord_setup.sh,discord_servers.py,relay_check.py,pack.py}`, `src/net/master.h`, `src/net/ranked.h`, `docs/STATS_FORMAT.md`, `docs/stats-samples/*.json`, `tools/test/{master_test.py,ranked_master_test.py,ranked_test.c}`.

## Summary

OpenTM2's master server (`tm2_master`) is one small C program on one UDP port, 27522. It is about 1,700 lines plus two headers it shares with the game, and it needs only libc and libm. It keeps the internet server list: hosts register every 4 s, and an entry expires after 15 s of silence. It introduces machines behind home routers to each other for hole punching, and relays their packets (at most 1 MB/s per sender) when punching fails. It stores profile identities (a random 40-bit id plus a 128-bit secret, trust on first use), friends and presence. Since v1.1.0 it also counts **Ranked** matches. Every machine sends the same report. The master counts a match only when a majority of its machines (at least 2) agree byte for byte, and only if the rules pass the same `ranked_judge()` that the game runs. Counted matches feed per-car, car-vs-car, weapon and arena tables, per-player numbers, Co-op/Survival records and an OpenSkill (Weng-Lin Plackett-Luce) rating. The results go out as public JSON files, which a static Caddy site serves, and as a server list that a Discord webhook poster shows.

The code is compact and readable. It has loopback integration tests and runs live on two masters. Its security is hobby-grade, however: secrets travel in cleartext, accounts cost nothing to create, the vote can be faked with extra accounts, listings are unauthenticated and LIST answers can be used to amplify floods.

For the TM2 PC mod (DirectPlay, no servers) none of this code drops into the 1997 exe. The value lies elsewhere:
- a ready report schema, sanity checks and a rating algorithm for N14 (bot harness) and N13/F2 (AI difficulty);
- a worked recipe, with a cost and risk model, for any future server list or relay (N12, F1);
- car, attack and arena index tables.

## Files

| File | Lines | Role |
|---|---|---|
| `tools/master/master.c` | 247 | Main loop; machine table; REGISTER/KEEP/LIST/BYE/PUNCH/RELAY; dispatch; `tm2_servers.json` |
| `tools/master/accounts.c` / `.h` | 403 / 21 | Profiles (id, secret, name, presence), friends, legacy RESULT stats, `tm2_master.db`, `tm2_stats.json` |
| `tools/master/ranked_stats.c` / `.h` | 1,023 / 10 | REPORT/RECORD intake, agreement, counting, OpenSkill, cheat flags, `tm2_ranked.db`, logs, website JSON |
| `src/net/master.h` | 92 | Protocol: packet kinds, sizes, timings, address codec |
| `src/net/ranked.h` | 164 | `RankedRules`, `ranked_judge()`, 48-byte pack/unpack, tag names (shared by game and master) |
| `tools/master/deploy/setup.sh` | 41 | Ubuntu VPS: gcc build, systemd unit `tm2-master`, ufw |
| `tools/master/deploy/Dockerfile`, `compose.yaml` | 15, 12 | Alpine multi-stage image, user `nobody`, `/data` volume, host networking (Synology) |
| `tools/master/deploy/stats_web.sh` | 38 | Caddy: HTTPS for four public JSON files only, CORS `*` |
| `tools/master/deploy/discord_setup.sh`, `discord_servers.py` | 61, 161 | Webhook secret setup; one Discord message edited with the open servers |
| `tools/master/deploy/relay_check.py` | 60 | Live probe of both masters (list, relay both ways) |
| `tools/master/deploy/pack.py` | 17 | Copies the master's files into `build/master-deploy` with LF endings |
| `docs/STATS_FORMAT.md` | 180 | Public file formats 1 and 2, field meanings, privacy rules |
| `docs/stats-samples/tm2_ranked.sample.json`, `tm2_players.sample.json` | 37,565, 14,996 | Made-up data in format 2 (structure only read) |
| `tools/test/ranked_test.c` | 66 | Table test of `ranked_judge()` (33 cases) |
| `tools/test/ranked_master_test.py` | 229 | Fake machines over loopback UDP; checks the website files, restart persistence, cheat flags |
| `tools/test/master_test.py` | 25 | Runs `lobby_test` against two local masters (list, join, host migration) |

Supporting reads outside the slice: `src/net/lobby.c` (listing, build id, master traffic, relay fallback), `src/net/friends.c`, `src/net/net_udp.c:52-66,222-239`, `src/profile/profile.c:640-673`, `src/settings.h:102-105`, `src/ui/options.c:3222-3345,19212-19427`, `src/profile/battle.c/.h`, `docs/ONLINE_PLAN.md`, `tools/net_sim/CMakeLists.txt:31-34`. Nothing was built or run. The Windows release zip contains no master binary. Its `OpenTM2.exe` embeds the same default master list as `src/settings.h:105`.

## How it works

### Process model

- `main()` opens the UDP port and loads `tm2_master.db` and `tm2_ranked.db` from one folder. If `TM2PC_NET_LOCAL` is set, the port is bound to loopback only (tests). It then loops on `udp_poll`, napping 2 ms when idle (`tools/master/master.c:118-157`). On SIGINT or SIGTERM it writes both databases and exits (`master.c:116-117,153`).
- Each turn of the loop runs the ticks: accounts save, ranked save and website files, and `tm2_servers.json` every 10 s (`master.c:154-156,70`). A packet must start with `'S'` (0x53). Its second byte selects the handler (`master.c:158-245`).
- The machine table holds 4,096 entries keyed by public address and port. Its fields are `heard`, `registered`, `listed`, the relay counters, `build` and a listing of up to 400 bytes. `find()` scans every entry on every call and expires the stale ones as it goes (`master.c:29-58`).
- Build gate: the client's `lobby_build_id()` is an FNV-1a-32 hash of its own executable file (`src/net/lobby.c:93-114`). LIST answers only servers with the same id (`master.c:183`), so different builds never see each other's servers.

### Wire protocol (`src/net/master.h:1-74`)

All little-endian. An address is 18 bytes: dotted IPv4 text (16 bytes, zero-padded), then the port (`master.h:62,76-90`).

| Kind | Name | Payload after `'S', kind` | Master side |
|---|---|---|---|
| 1 | REGISTER (host, every 4 s) | listing: `TM2A`, build u32, name 32, host 24, type 32, port u16, players, max, game, arena, mode, playing, mods, mod names 48, locked, region 2, who 240, ranked = 397 bytes (`src/net/lobby.c:82-90,780-797`) | `master.c:160-168` |
| 2 | KEEP (members) | none | `master.c:172-174` |
| 3 / 4 | LIST / ENTRY | build u32 / address + listing, one packet per server | `master.c:175-192` |
| 18 | ONLINE (v1.1.10) | players online u16, after the entries | `master.c:193-199` |
| 5 / 6 / 7 | PUNCH / INTRO / PROBE | target address / the other side's address / none (peer to peer) | `master.c:230-245`; probes `src/net/lobby.c:913-921` |
| 8 | BYE | none | `master.c:169-171` |
| 9 / 10 | RELAY / RELAYED | target address + packet / sender address + packet | `master.c:201-217` |
| 11 / 12 | ID / FRIENDS | id 8, secret 16, name 24, where, [host address], flags / part, parts, what, count, 84-byte entries | `accounts.c:263-290,246-261` |
| 13 / 14 | FRIEND_ADD / FRIEND_ANSWER | id, secret, other id [, how: 1 accept, 0 decline, 2 remove] | `accounts.c:292-322` |
| 15 | RESULT (legacy) | id, secret, key 8, vanilla, arena, mode, count, 18-byte players | `accounts.c:340-403` |
| 16 / 17 | REPORT / RECORD | id, secret, key 8, format 1, ... (below) | `ranked_stats.c:400-540` |

Timings and caps: `MASTER_REGISTER_MS = 4000`, `MASTER_EXPIRE_MS = 15000`, `MASTER_RELAY_BYTES = 1000000` per sender per second, friends at most 64 with 12 per packet (`master.h:59-67`).

### Server list, NAT introductions and relay

- Every machine talks to the master **from its game socket**. The master therefore sees the public address and port that the router gave that socket, which is the one other players must send to (`master.h:4-6`, `src/net/lobby.c:898-911`).
- A REGISTER stores the listing and marks it fresh. KEEP, PUNCH or RELAY traffic from the same address keeps the entry alive but not its listing, a fix for a crashed host's stale listing (`master.c:37-39,183`). LIST is limited to one per second per address:port (`master.c:178`).
- PUNCH works only toward a machine the master has heard from within 15 s. The master sends INTRO to both sides (`master.c:230-245`). Each side then sends 3 PROBEs (`src/net/lobby.c:919-920`).
- A joining machine that has heard nothing for `RELAY_AFTER_MS = 3000` switches to the first master's relay, and keeps sending PUNCH (`src/net/lobby.c:20,1076-1081`). Relay wrapping is transparent at the socket layer (`src/net/net_udp.c:52-66,222-239`). Hosts also map their port with UPnP (`src/net/lobby.c:889-892`).
- Clients send to every master on their list (at most 4; `src/net/friends.c:10,50-54`), and the browser removes duplicates. A master on the host's own LAN sees LAN hosts through the router's loopback, so the browser prefers the public address (`src/net/lobby.c:1014-1027`).

### Identity, accounts and friends

- The client makes the identity the first time a profile goes online: 5 random bytes as the id (padded to 8) and 16 random bytes as the secret (`rand_s` on Windows, `/dev/urandom` elsewhere). Both are stored as hex in the profile's `[online]` section (`src/profile/profile.c:640-673,808-814`). The friend code is the 40-bit id in Crockford base 32, `XXXX-XXXX` (`src/net/friends.c:160-188`).
- On the master, `who()` treats an unknown id as a new player and keeps whatever secret it brought. A known id must present the same secret (`accounts.c:224-233`). There is no password, e-mail, recovery or deletion. The secret itself is sent with every authenticated packet (`src/net/friends.c:42-49`).
- The ID packet (every 4 s on the online pages or in a server) carries the name (newlines replaced), where the player is (0 menus, 1 hosting, 2 in a server plus the host's address) and flags. Flag bit 0 is the opt-in to show the name on the website. The master answers with FRIENDS packets: the friends, then the requests (`accounts.c:263-290`). Each entry holds the friend's online flag, where, the server's address and the server's name taken from its listing (`accounts.c:234-245`, `master.c:60-65`).
- Mutual FRIEND_ADD, or an accept, makes two players friends. The target id must already exist (`accounts.c:292-322`).

### Legacy stats (RESULT, before v1.1.0)

Two identical RESULTs (same key and same player bytes) count a match into the totals, the per-car rows and the per-player-per-car rows, and `tm2_stats.json` format 1 is written (`accounts.c:150-177,340-403`). The reporter is not checked against the match's players. The v1.1.11 client no longer calls `friends_report()` (it is defined at `src/net/friends.c:198`, with no caller), so this path serves only old clients.

### The Ranked judge (`src/net/ranked.h:67-126`)

- **Never Ranked:** Gun Game, a private server, a LAN game, fewer than 3 machines, any computer car, mod cars, weapons for health, or secret energy attacks (napalm, invisibility, Minion's volley).
- **Unranked when changed:** weapon pickups not all on, ammo other than `{2,2,2,2,1,2,2}`, refill/infinite/roulette, pickup speed, and custom specials (`ranked.h:81-97`).
- **Ranked with a tag** when something is taken away from everyone: no health, turbo, freeze, mines or shields; hazards or destructibles off; no fall deaths; limited drivers; teams; a mod arena (`ranked.h:99-110`). `RT_MODE_CUSTOM` marks changed Juggernaut, Hunted or King of the Hill settings. The master adds `RT_BOSS_CARS` when a player drives car 13 or 14 (`ranked_stats.c:317-320`).
- **Tables:** `main` (Last Car Standing, Deathmatch, Versus stages), `juggernaut`, `hunted` and `koth` (`ranked.h:111-123`).
- **Co-op and Survival** go to `RANK_RECORDS`, and only when the host turned Ranked on, with 2 or more machines, no mod cars, a public server and no LAN. Computer cars are allowed there (`ranked.h:71-80`, `tools/test/ranked_test.c:61`).
- `ranked_pack()` fills a 48-byte block. It actually uses 43 bytes, although its comment says 44 (`ranked.h:129-143`).

### REPORT and RECORD intake, agreement

- **REPORT header:** key 8, format 1, part, parts.
- **Part 0** layout (`ranked_stats.c:23-24`): version text 12 at 0, rules 48 at 12, level played at 60, arena setting at 61, mod-arena fingerprint 8 at 62, arena name 24 at 70, seconds u16 at 94, winning team at 96, kill count u16 at 97, player count at 99, players from 100.
- **Player entry** (23 bytes): id 8, human, machine, car, team, rank, won, kills u16, deaths u16, damage u32, lives.
- **Kill parts:** start index u16, count, then 5-byte kills (victim human, killer human or 0xFE CPU or 0xFF none, attack, seconds u16), 200 per part, at most 512 kills (`master.h:32-40,70-71`).
- The client builds the key from the match's random seed (4 bytes) and its start counter (`src/ui/options.c:19340-19342`). It leaves out guests and spectators, and it does not report the podium round (`options.c:19328-19427`).
- A sender's report counts only when it is complete and the sender is one of the listed players. The match is counted when `need = max(2, machines/2 + 1)` complete reports are identical, compared by FNV-64 hash and by bytes (`ranked_stats.c:400-463`). Pending matches use 64 slots of 16 senders each and expire after 10 min (`ranked_stats.c:20-21,1017`).
- **RECORD:** a 96-byte body (format, what, version, rules, difficulty, level, arena name, round, won, seconds u32, players, count), then at most 4 ids. "What" 2 is a Versus Tournament's end: up to 16 ids and their cars, with the winners' mask split across the level byte and the round byte. It uses the same agreement rule (`ranked_stats.c:466-540`).

### Counting and the rating

- `apply()` runs the judge again. It refuses impossible numbers: a player over 255 kills or deaths or over 1,000,000 damage, or total kills more than total deaths + 64 (`ranked_stats.c:288-302`). It flags the same set of players reaching 15 matches within 24 h, in the log only (`ranked_stats.c:251-287`).
- It counts `car_rows[version][table][teams][standard][car]`, car-vs-car kills, kills per car and attack, matches per arena, and totals. A match is `standard` when it has no tags other than teams (`ranked_stats.c:304-381`).
- Players driving a boss car get no personal numbers, but the car's rows still count (`ranked_stats.c:339`).
- **Rating:** `rate()` is the Weng-Lin Plackett-Luce update with mu 25, sigma 25/3, beta 25/6 and kappa 0.0001 (`ranked_stats.c:177-218`). The rating shown is `mu - 3*sigma` (`:175`). Team games rank the winning team 1st and everyone else 2nd. Free-for-all uses each car's results rank (`:352-362`).
- The master keeps the last 50 `[time, rating]` points. Leaderboards need 10 matches (`MIN_RANKED`) and show the top 100, then up to 100 newer players without a rank (`:824-858`). No tau (inactivity) term is applied, so sigma only shrinks.
- The website identifies a player by `player_key`: the top 32 bits of a keyed FNV-1a-64 hash of the id, with a random 16-byte key kept in the database (`:156-164,700-706`). Unnamed players appear as `Player XXXX` (`:165-174`).

### Files on disk

| File | Content | Public |
|---|---|---|
| `tm2_master.db` | Text lines: `G` totals, `C` cars, `P id secret seen name`, `N` name opt-in, `F` friends, `R` requests, `S` player-car stats (`accounts.c:178-213`) | no |
| `tm2_ranked.db` | `K` alias key, `V`, `A`, `T`, `C`, `X`, `W`, `M`, `VW`, `RR` runs, `P/PW/PT/PH/PC/PV` players (`ranked_stats.c:549-612`) | no |
| `tm2_reports.log`, `tm2_flags.log` | Every counted report as hex, ids included (pruned after 365 days), and cheat flags (`:385-399,243-250,978-1002`) | no |
| `tm2_ranked.json`, `tm2_players.json`, `tm2_live.json` | Format 2, written every 30 s (`:742-977,1013-1023`) | yes |
| `tm2_stats.json` | Format 1 (legacy) | yes |
| `tm2_servers.json` | Server names, players and region, never addresses (`master.c:67-114`) | Discord only |

Writes go to `name.new`, then the old file is removed and the new one renamed.

### Deployment

- **VPS** (`setup.sh`): installs gcc, compiles with `gcc -O2 -I. -o /usr/local/bin/tm2_master master.c accounts.c ranked_stats.c net_udp.c -lm`, creates a system user `tm2master` and a systemd unit (`StateDirectory=tm2-master`, `Restart=always`), and opens SSH and UDP 27522 in ufw (`setup.sh:13-38`).
- **NAS** (`Dockerfile`, `compose.yaml`): Alpine 3.20, two stages, runs as `nobody` with a `/data` volume, `network_mode: host` and a router UDP forward.
- **Website** (`stats_web.sh`): Caddy with a Let's Encrypt certificate on `stats.opentm2.com` (DNS-only in Cloudflare). It serves only the four public JSON files, with `Access-Control-Allow-Origin: *` and a 20 s cache, and answers 404 for everything else (`stats_web.sh:18-30`). The website itself is not in the repo.
- **Discord** (`discord_servers.py`): one message, edited when the list changes and refreshed every 10 min. It escapes markdown and turns mentions off. It backs off on 429 and reposts if the message was deleted. The webhook URL sits in a root-owned file with mode 640 and is never logged (`discord_setup.sh:18-38`, `discord_servers.py:57-157`).
- **Endpoints.** Default masters: a DigitalOcean droplet by raw IPv4 and a Synology DDNS name, both on 27522 (`src/settings.h:102-105`, also hardcoded in `relay_check.py:7`; not reproduced here). The list can be changed with the INI key `[network] masters`, with the Options page, or with the `TM2PC_MASTER` test variable (`src/net/game_tm2.c:1733-1739`).

### Tests

- `ranked_test.c`: 33 judge cases.
- `ranked_master_test.py`: five fake profiles send real packets (`ranked_master_test.py:65-153`). It checks agreement (one reporter, 2 of 3 agreeing), the master's re-judging, boss cars, records, Versus, leaderboards, that no ids appear in the public files, restart persistence, and the cheat flags.
- `master_test.py`: runs `lobby_test` against two loopback masters.

All three are Windows-oriented (`.exe` names).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Server list | Build-filtered list, 4 s registration, 15 s expiry, 1 LIST/s | `master.c:160-200` | shipped |
| Online count | Profiles heard in 15 s, after the list | `master.c:193-199` | shipped (v1.1.10) |
| Hole punching | PUNCH, then INTRO to both, then 3 probes | `master.c:230-245` | shipped |
| Relay | Wrapped forwarding, 1 MB/s per sender, logged every 10 s | `master.c:201-217` | shipped |
| Profiles and friends | TOFU id/secret, presence, requests, 64 friends | `accounts.c:224-322` | shipped |
| Ranked judge | One rule set shared by the game and the master | `ranked.h:67-126` | shipped |
| Ranked reports | Multi-part reports, majority agreement | `ranked_stats.c:400-463` | shipped |
| Records | Survival/Co-op best 10 per table; Versus wins | `ranked_stats.c:77-111,466-540` | shipped |
| OpenSkill rating | Plackett-Luce, history of 50 | `ranked_stats.c:177-218` | shipped |
| Cheat flags | Impossible numbers refused; repeated groups flagged | `ranked_stats.c:241-302` | partial (log only) |
| Public JSON | Ranked, players, live; aliases | `ranked_stats.c:742-977` | shipped |
| Legacy stats | RESULT, format 1 | `accounts.c:340-403` | legacy (master only) |
| Deployment | systemd, Docker, Caddy, Discord, pack, live probe | `tools/master/deploy/*` | shipped |
| Multi-master | Clients send to all masters; no replication | `src/net/friends.c:50-54` | partial |

## Game knowledge harvested

- **Car indices** (car-select order): 0 Hammerhead, 1 Outlaw 2, 2 Warthog, 3 Mr. Grimm, 4 Grasshopper, 5 Thumper, 6 Spectre, 7 Roadkill, 8 Twister, 9 Axel, 10 Mr. Slam, 11 Shadow, 12 Sweet Tooth, 13 Minion, 14 Dark Tooth. Cars 13 and 14 are the bosses (`ranked_stats.c:26-27`, `docs/STATS_FORMAT.md:63-64`).
- **Attack categories:** 1 Machine gun, 2 Fire missile, 3 Homing missile, 4 Power missile, 5 Napalm, 6 Freeze, 7 Remote bomb, 8 Mine, 9 Ricochet, 10 Lightning, 11 Ram, 12 Special, 13 Other (a fall, the arena, a car's own weapon) (`ranked_stats.c:28-29`, `STATS_FORMAT.md:147-148`).
- **Arena numbers** in listings: 0 random, 1 Los Angeles, 2 Moscow, 3 Paris, 4 Amazonia, 5 New York, 6 Antarctica, 7 Holland, 8 Hong Kong, 9 Suicide Swamp, 10 Cyburbia, 11 Roof Tops, 100 and up a mod arena (`deploy/discord_servers.py:27-28,40-43`). Levels 9-11 are the secret arenas (`src/profile/battle.c:598`). Co-op levels 1-8 match arenas 1-8 in the sample (`docs/stats-samples/tm2_ranked.sample.json`).
- **Game kinds and modes:** game 0 Challenge, 1 Co-op Tournament, 2 Survival, 3 Versus. Mode 0 Last Car Standing, 1 Deathmatch, 2 Juggernaut, 3 Gun Game, 4 Hunted (`MODE_ODDBALL` internally), 5 King of the Hill (`ranked.h:18-19`, `src/profile/battle.h:10`). Modes 2-5 are OpenTM2 additions.
- **Pickup defaults:** each pickup gives 2 shots, remote bombs give 1 (`pickupAmmoTable`). Pickup order: homing, fire, power, napalm, remote, ricochet, lightning (`ranked.h:61-65`, `src/profile/battle.h:14`, `battle.c:31`).
- **Energy attack bits:** freeze 1, mines 2, napalm 4, shield 8, invisibility 16, volley 32, trade 64. Hazards mask 7, destructibles mask 31, drivers mask 0x3FFF, with 0x8000 meaning Dark Tooth off (`ranked.h:62-64`).
- **PS1 RAM:** `0x8016475C` is the game-settings block. +24 holds the level loaded (a random arena's pick), +36 the difficulty, +37 the map and +6 the players who have picked a car (`src/ui/options.c:130,10722,19357`).
- **Juggernaut defaults:** the judge expects health 200, weapon 100% and ram 100% (`ranked.h:115`). But the game's own Juggernaut type sets weapon and ram to 200% (`src/profile/battle.c:59`). So standard Juggernaut matches are probably tagged "custom mode". This is a static reading and was not verified at run time.
- **Measured relay costs** (from the maintainer's notes): a relayed match uses about 95 KB/s, and a state transfer about 370 KB/s for some seconds (`docs/ONLINE_PLAN.md:57-62`).

## Quality, maturity and risks

**Strengths**
- Small, dependency-free code with clear comments.
- Saves are crash-tolerant enough for a hobby service (temp file, then rename).
- The game and the master judge with the same header, so a modified client cannot upgrade an Unranked match.
- The public files hold no ids or addresses, and a test enforces this (`ranked_master_test.py:193-194`).
- The Discord secret is handled well.
- The deploy scripts are short and repeatable.

**Risks.** This is my own analysis of the source. None of these were exploited or tested.
1. **Cleartext secrets.** The 16-byte secret travels unencrypted in every ID, FRIEND, REPORT and RECORD packet. Anyone on the path can capture it and act as that player. There is no rotation or recovery.
2. **Free accounts.** Any new id creates an account (`accounts.c:224-230`). That allows Sybil reports, and it can fill `PLAYERS_MAX = 65536`, after which no new players can register (`accounts.c:12,57-60`).
3. **Faked agreement.** Agreement trusts the `machines` count in the report itself. Two accounts can therefore fake a 3-machine match, with a third id invented. The group flag (15 matches a day) only logs.
4. **Pending-slot exhaustion.** 64 pending slots (REPORT and RECORD together), each held for 10 minutes. Junk keys can fill them and block real counting for that time.
5. **Unauthenticated listings.** Anyone can register a fake server for any build id. 4,096 machine slots can be filled from many source addresses.
6. **Reflection.** One 6-byte LIST draws about 417 bytes per listed server back to its (possibly spoofed) source, and the 1/s limit is per address *and port*. PUNCH sends two packets for one.
7. **Saves.** `remove()` runs before `rename()`, with no fsync. A crash in that window leaves only `*.new`, which the loader does not read. On restart the master would start empty and lose the trust-on-first-use secrets (`accounts.c:208-210`, `ranked_stats.c:609-611`).
8. **Scaling.** Nemesis is computed in O(players²) every 30 s (`ranked_stats.c:942-947`). The version table caps at 32 and arenas at 64, with overflow merged into the last slot (`:221-239`).
9. **Encoding and key.** The ranked JSON writer passes bytes ≥ 0x80 through unchanged, so names can make invalid UTF-8 (`:711-721`). On Windows the alias key falls back to `rand()`.
10. **Privacy.** Logs record names and IPs. FRIENDS answers reveal a friend's server IP and port. The Discord post shows the names of players in public servers whatever their website opt-in. Reports are kept a year. Players cannot delete their data.
11. **Doc drift.** The samples use 4-hex player keys, while the code writes 8. The samples lack `ranked_min`, `versus_wins` and null-rank rows. A pack comment says 44 bytes where the code uses 43.

## Relevance to the TM2 PC mod

The TM2 PC mod lacks everything in this slice: a server list, NAT traversal, a relay, friends and presence, identities, match reporting, stats, ratings, a stats site and a Discord feed. Mode per item: knowledge, technique to port, reusable code, or a reason to adopt OpenTM2.

- **N14 (bot driver metrics):** reuse the REPORT layout (per car: car, team, rank, won, kills, deaths, damage, lives; per kill: victim, killer, attack, seconds) and the format-2 aggregate rows as the harness's output schema. Port the aggregation in `apply()` to Python, and carry over the test ideas: boss-car rule, no-id check, restart check. *Technique port and code reuse, M.*
- **N14 (validation):** use `numbers_possible()`-style bounds to reject impossible memory readings (`ranked_stats.c:288-302`). *Technique, S.*
- **N13 / F2 (AI difficulty 1-10):** port `rate()` (about 40 lines) and rate each AI configuration as a "player" in bot-vs-AI matches. The difficulty ladder then rests on measured rating gaps instead of guesses. Add a tau option for re-runs. Also borrow the judge's idea: one "standard" rule set plus tags, so results stay comparable. *Code reuse, S-M.*
- **N15 / N18 (per-level work):** the arena table counts matches only. For level guides, add an arena dimension to the car and weapon rows. The arena numbering helps map levels, but must be checked against `LEVELDB\`. *Knowledge, S.*
- **N16 / D9 / F6 (prototype and imported cars):** tag every stats row with a version (`v`), so a balance change can be compared before and after. Mark games that use new car slots as modded, the way OpenTM2 makes mod cars Unranked. *Technique, S.*
- **N12 (two-PC test):** a rendezvous probe in the style of `relay_check.py` can tell "direct reachable" from "needs relay" before a DirectPlay test. Run your own probe server; OpenTM2's masters filter by its build and speak a different protocol. The exe-hash build gate can also warn about mismatched patch versions. *Tooling, S-M.*
- **F1 (host migration):** OpenTM2's migrated peers reach the new host through PUNCH and relay (`master_test.py:1-3`). A DirectPlay migration needs every peer to reach the new host directly, unless a rendezvous service or relay exists. *Knowledge.*
- **Possible future server list (N12, F1):** the minimum is a port of REGISTER/KEEP/LIST/BYE with the 4 s/15 s timings on a $4-6/month VPS (`docs/ONLINE_PLAN.md:39-42`), plus a sidecar on the host. The sidecar would read session data from game memory, as the test kits already do, and publish the host's public IP for DirectPlay's TCP/IP join box. NAT stays the hard part. DirectPlay's TCP/IP provider uses fixed and ranged TCP/UDP ports (general DirectPlay knowledge, to verify for this exe), so UPnP mapping or the existing VPN is more practical than punching. A relay would need a Winsock shim around DirectPlay that copies the RELAY wrap format. Avoid the risks above: use an HMAC instead of sending the secret, rate-limit account creation, keep LIST answers small, and fsync before an atomic rename. *Technique port, M (list) / XL (relay).*
- **Publishing results:** the pattern "the service writes static JSON, Caddy or GitHub Pages serves it with CORS, a page renders it" fits N13/N14 dashboards with no server code. *Tooling, S.*
- **Adopting OpenTM2 instead:** OpenTM2 already has all of this, live, including relays that fix NAT. Running the PS1 game through OpenTM2 is the cheap path to modern online play. The 1997 PC exe's content would not come along. *Adopt, decision for the user.*

## Open questions

1. Does the TM2 PC mod want any online infrastructure (a presence list, a relay, stats), or does it stay VPN-only? Who would host and pay for it?
2. Does the PC exe use the same car order (0-14) and attack categories? Does PC multiplayer allow Minion or Dark Tooth?
3. Which DirectPlay version and ports does the PC exe's TCP/IP provider use? That decides whether a relay shim is feasible.
4. Should N14's output use OpenTM2's format-2 schema, so OpenTM2-style dashboards can show it?
5. Is the Juggernaut "custom mode" tag a real bug at run time? Should it, and the save-order risk, be reported upstream?
6. What player data, if any, would the TM2 PC mod be willing to store (names, IPs, history)?

## Task checklist for a future session

- [ ] Read this note and `12-netcode.md`. Ask the user question 1 before any infrastructure work.
- [ ] Write `n14-report-schema.json`: per-match header, per-car entry and per-kill event, copied from `master.h:32-40` and `ranked_stats.c:23-24`, with N14 additions (damage taken, time alive).
- [ ] Find the PC exe's memory fields for kills, deaths, damage and killer/attack attribution with the rosetta notes. Verify the car order and attack ids.
- [ ] Port `apply()` (without the networking) and `numbers_possible()` to a Python aggregator. Write unit tests that mirror `ranked_master_test.py` checks 1, 5, 6 and 9.
- [ ] Port `rate()` to Python. Check it against a hand-computed 2-player case and a 3-team case. Add an optional tau.
- [ ] Run N14 bot-vs-AI series per difficulty setting, rate each setting, and propose the 1-10 ladder for N13/F2.
- [ ] N12: write a UDP reachability probe (two sockets, own rendezvous) and a DirectPlay port check. Record direct/relay/blocked per network.
- [ ] If a server list is approved: write a spec (protocol with HMAC auth, rate limits, build-hash gate), the sidecar design, a systemd/ufw deploy script modelled on `setup.sh`, and an optional Discord poster modelled on `discord_servers.py`.
- [ ] If a relay is approved: study DirectPlay's sockets in the PC exe and prototype a Winsock shim on a LAN with a local relay.
- [ ] Optionally file the Juggernaut-tag, save-order and doc-drift findings upstream (OpenTM2 is MIT for its own code).
