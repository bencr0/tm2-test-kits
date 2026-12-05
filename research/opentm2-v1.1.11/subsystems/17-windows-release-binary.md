# Windows x64 release: OpenTM2.exe, tm2pc.exe and the shipped files (OpenTM2 v1.1.11 subsystem notes)

> Scope: static analysis (nothing was executed) of `OpenTM2-v1.1.11-Windows-x64.zip`. It covers PE anatomy, toolchain, imports, embedded tables and data, the runtime surface, asset hashes against the source tree, security posture and cross-checks against the source. Files covered: `OpenTM2.exe`, `tm2pc.exe`, `recomplauncher.json`, `fonts/`, `art/`, and `mods/` (README plus three `_TEMPLATE` folders). Source read to interpret them: `CMakeLists.txt`, `src/runtime/stub_main.c`, `src/runtime/update.c`, `src/main.c`, `src/settings.h`, `src/settings.c`, `src/net/master.h`, `src/net/discord.c`, `src/net/lobby.c`, `src/mods/mod_files.c`, `src/assets/uibuild.c`, `tools/release/pack_release.py`, `docs/RELEASE.md`, `docs/HYBRID.md`, `docs/HARDENING.md`, `LICENSE`.

Binary locations are virtual addresses (VA, image base 0x140000000). Game addresses are PS1 retail (`SCUS_943.06`) addresses unless stated. None of them has been checked against the 1997 PC executable. The release's own text files are byte-identical to the source tree's `assets/`, so they are cited by their source paths.

## Summary

The release zip holds 21 files: the 70 MB game `OpenTM2.exe`, a 146 KB `tm2pc.exe`, the RecompLauncher manifest, two fonts, seven art files and the mod guides. Every non-executable file is byte-identical to the source archive. `tm2pc.exe` is only a launcher for the old name, built from the 32-line `src/runtime/stub_main.c`. It starts `OpenTM2.exe` from its own folder with the same arguments and returns that program's exit code. `OpenTM2.exe` is an unsigned PE32+ GUI image, built on 2026-12-05 at 19:32 UTC with llvm-mingw (clang 22.1.8, LLD, UCRT) and ThinLTO at -O3. It ships full DWARF (about 55 MB of its 70 MB) and a 29,854-entry COFF symbol table, so every function is named. It is the "hybrid" build. It embeds a 753,664-byte PS-X EXE built by the TM2 decompilation and boots that image instead of the disc's executable. It also carries a 2,253-row retail-to-new address map, 469 named port data symbols, 567 port function names, and rollback snapshot and hash span tables. Recompiled game code is about 52% of `.text`, host code 27% and SDL 3.4.16 15%. The runtime surface is:
- UDP 27520-27522;
- UPnP;
- a Discord IPC client that can write a per-user URL-protocol key;
- a WinHTTP self-updater with no hash or signature check;
- about 25 command-line flags and 482 `TM2PC_*` environment switches.

String literals cross-check at 98.1%, and every miss is explained, so the binary matches this source revision. The gameplay code, however, comes from the TM2-Decomp submodule, which is empty in the source archive. For the TM2 PC mod, the binary is not reusable code. Its value is knowledge and technique: the packaged guides (car stats, specials, AI moods, arena limits), the PC `.DPC/.TPC` notes in `uibuild.c`, and the test-harness and fault-injection design.

## Files

| File | Lines (or bytes) | Role |
|---|---:|---|
| `OpenTM2.exe` | 70,063,616 B | The game: recompiled hybrid PS1 code, host runtime, SDL3 (via PSY-Z), opus, miniz; full DWARF and COFF symbols |
| `tm2pc.exe` | 145,920 B | Launcher for the old name (`src/runtime/stub_main.c`, 32 lines) |
| `recomplauncher.json` | 42 | RecompLauncher manifest: disc check, optional PC input, prepare/start commands, saves |
| `fonts/flexure.atlas` | 406,164 B | "TM2GLYF1" signed-distance glyph atlas of the menu face (T26 permission, restricted) |
| `fonts/AveriaSerifLibre-Bold.ttf`, `-OFL.txt` | 113,916 B; 94 | Second menu font, SIL OFL 1.1 |
| `fonts/Flexure-NOTICE.txt` | 16 | Terms for the atlas |
| `art/*.png` (6), `art/CREDITS.txt` | 66,968 B; 21 | Mode symbols (game-icons.net, CC BY 3.0), kill-feed and heart pictures |
| `mods/README.txt` | 70 | Mod kinds, `mod.ini` keys, `--new-mod`/`--check-mod`, online download rules |
| `mods/characters/_TEMPLATE/GUIDE.txt`, `mod.ini` | 222; 52 | Character mods: stats, specials, AI keys, team paint |
| `mods/skins/_TEMPLATE/GUIDE.txt`, `mod.ini` | 98; 13 | Skin mods: TMS palettes, model limits |
| `mods/arenas/_TEMPLATE/GUIDE.txt`, `mod.ini` | 150; 10 | Arena mods: DMD/TMS/GRP/RMP/PTS roles, route limits, `arena.ini` |

## How it works

### Package and provenance

- **Hashes.** The zip has sha256 `8c0c186e4d3fbe7c4e2bd7b38607a5ccc75826027c914e4107705855449fbb17` (18,715,046 B; 70,837,102 B uncompressed). `OpenTM2.exe` is `732f03576c8f3c16d4b99cdd417b61783a1e193efba008880dcb12fed292c128`, and `tm2pc.exe` is `14a72230db976bac19ae645c20784af57f2c958f411ccfbcc8a843150af5b0fd`.
- **Packing.** `tools/release/pack_release.py` packs `OpenTM2.exe`, `tm2pc.exe`, `fonts` and `art` from `build/port` (`tools/release/pack_release.py:17`). It adds `recomplauncher.json` from the repository root (`:37`) and the guides from `assets/mods` (`:39-43`), all under one top folder, `OpenTM2-v1.1.11/` (`:27`).
- **Dates.** Entry dates are 2026-12-05 for `OpenTM2.exe`, fonts and art, and 2026-11-28 for `tm2pc.exe` and the manifest. The guides keep their repository dates (2026-10-25 to 2026-11-30). The PE timestamp of `tm2pc.exe` (0x6B0B5B5F, 2026-11-28 22:53:19 UTC) agrees: the launcher was not relinked for v1.1.11.
- **Identical to source.** All 18 non-executable files hash identically to `assets/fonts`, `assets/art`, `assets/mods` and the root `recomplauncher.json`. The icon resources of both executables (7 PNG images, 256 to 16 px) rebuild byte-exactly into `assets/icon/opentm2.ico` (`assets/icon/opentm2.rc:3`).
- **Stale doc.** `docs/RELEASE.md:37-39,44-46,52-53` still says a release carries only `tm2pc.exe` and that prepare runs through it. The packer and manifest use `OpenTM2.exe` (`recomplauncher.json:23,27`).

### tm2pc.exe

- **Header.** PE32+, GUI, 15 sections, LLD (linker 14.0), entry RVA 0x1000. DllCharacteristics 0x8160 means high-entropy ASLR, dynamic base, NX and terminal-server aware, with no CFG.
- **Signing and symbols.** It is unsigned, has no exports, has 231 COFF symbols, and has DWARF for a single compile unit, `src/runtime/stub_main.c`.
- **Imports.** KERNEL32 (17, including CreateProcessA, WaitForSingleObject, GetExitCodeProcess and GetModuleFileNameA), USER32 MessageBoxA, and UCRT.

The disassembly of WinMain (VA 0x140001440) follows the source step by step:

```c
strcat(exe, "OpenTM2.exe");
static char cmd[32768];
snprintf(cmd, sizeof cmd, "\"%s\" %s", exe, args ? args : "");
...
if (!CreateProcessA(exe, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
    MessageBoxA(NULL, "OpenTM2.exe was not found next to tm2pc.exe. Start OpenTM2.exe instead.", "OpenTM2", MB_OK | MB_ICONERROR);
    return 1;
}
WaitForSingleObject(pi.hProcess, INFINITE);
```

(`src/runtime/stub_main.c:15-26`). It keeps shortcuts, Steam entries and launchers that point at the pre-v1.0.25 name working (`src/runtime/stub_main.c:1-3`, `CMakeLists.txt:209-215`). Its path buffer is `MAX_PATH` (`stub_main.c:11-12`), so a very deep install path gives the error box.

### OpenTM2.exe: PE anatomy

- **Header.**
  - AMD64, GUI subsystem 6.0, entry RVA 0x1000, SizeOfImage 0x534C000, 1 MB stack reserve.
  - DllCharacteristics 0x8160, as for the launcher.
  - TimeDateStamp 0x6B1466BF = 2026-12-05 19:32:15 UTC. CheckSum 0.
  - The COFF symbol table sits at file offset 0x41C7600: 29,854 symbols plus a 551,982-byte string table. This is the 1.09 MB "overlay" after the last section.
- **Sections.**

| Section | VA | Virtual size | Entropy | Note |
|---|---|---:|---:|---|
| .text | 0x140001000 | 11,261,686 | 6.37 | code |
| .rdata | 0x140ABF000 | 2,225,652 | 6.05 | constants, recompiler tables, embedded PS-X EXE |
| .buildid | 0x140CDF000 | 53 | | CodeView record |
| .data | 0x140CE0000 | 18,482,200 | 3.86 | only 146,944 B raw; the rest is BSS (6 MB `by_value`, VRAM copies, SPU, mods) |
| .pdata / .tls / .rsrc / .reloc | | 109,044 / 16 / 50,616 / 21,616 | .rsrc 7.96 | .rsrc holds PNG icons only |
| 7 DWARF sections (`/4`..`/47`) | | 55,154,051 total | | `.debug_info` 15.9 MB, `.debug_loc` 23.0 MB, `.debug_line` 7.8 MB |

- **TLS.** Two callbacks, mingw-w64's `__dyn_tls_init` (0x140030E50) and `__dyn_tls_dtor` (0x140030ED0). Nothing unusual.
- **Debug directory.** One CodeView RSDS record with GUID-like signature `7B01C3A49E3C117A` plus "LLD PDB.", age 1, and an empty PDB name. No PDB was produced; the debug data is the embedded DWARF.
- **Load config.** GuardFlags 0x100 (some CRT objects are CFG-instrumented, but there is no function table and no GUARD_CF bit, so CFG is not enforced). SecurityCookie 0.
- **Signature, version, manifest.** No Authenticode (empty security directory), no exports, no RT_VERSION, no manifest, no Rich header. Resources are just 7 RT_ICON plus one RT_GROUP_ICON (language 1033).
- **Toolchain.** All 1,149 DWARF compile units name "clang version 22.1.8 (https://github.com/llvm/llvm-project.git ca7933e47d3a…)". 1,080 units have comp_dir `D:/Games/TM2-PC-Port/build/port`, and 69 are llvm-mingw's CRT built on its public CI. Project units include:
  - `gen/addrmap.c`, `gen/dispatch.c`, `gen/exe_image.c` and `gen/funcs_00..15.c`;
  - every source in the CMake list;
  - SDL3 (218 units), opus, PSY-Z (10) and miniz.

  Build flags match `CMakeLists.txt:220-229` (-O3, -ffp-contract=off, ThinLTO, RelWithDebInfo default). Library banners: "SDL-3.4.16-release-3.4.16" and "libopus 1.5.2".

### Imports (25 DLLs, 564 functions)

| DLL | # | What it shows |
|---|---:|---|
| WS2_32 | 22 | UDP sockets, getaddrinfo, WSAIoctl, inet_pton/ntop (net, UPnP) |
| WINHTTP | 10 | Open/Connect/OpenRequest/SendRequest/ReceiveResponse/QueryHeaders/ReadData/CrackUrl; **no WinHttpSetOption** |
| KERNEL32 | 139 | fibers (menu fibers), AddVectoredExceptionHandler, CreateProcessA/W, MoveFileExA/W, CopyFileExW, GetUserGeoID/GetGeoInfoA, DeviceIoControl, GetLogicalDrives (disc access), SetThreadExecutionState |
| USER32 / GDI32 / IMM32 | 142 / 24 / 11 | windowing, WGL, input method (SDL) |
| ADVAPI32 | 4 | RegOpenKeyExW, RegQueryValueExW, RegSetKeyValueW, RegCloseKey (Discord join key) |
| SHELL32 | 9 | ShellExecuteW, SHBrowseForFolderW, Shell_NotifyIconW, DragAcceptFiles |
| ole32 / OLEAUT32 / SETUPAPI / VERSION / WINMM | 11 / 1 / 8 / 3 / 2 | COM and device enumeration (SDL), timeBeginPeriod |
| 12 UCRT `api-ms-win-crt-*` sets | 178 | C runtime |

There are no static D3D, DXGI, Vulkan, XInput or crypto imports; SDL loads those at run time. There is no OpenProcess, ReadProcessMemory, WriteProcessMemory or VirtualAllocEx: the program does not touch other processes.

### The hybrid build inside

The recompiler (`tools/recomp/recompile.py:435-600`) emits these tables. All were decoded from `.rdata` by VA with a small read-only script.

- **`rc_functions` (0x140BBB6B0), 2,515 entries.**
  - Their COFF names `F_xxxxxxxx` split into 338 at 0x800…, 1,610 at 0x801… (1,948 in total, the decomp's function count, `docs/HYBRID.md:54-55`) and 567 at 0x80972DD0-0x80997848 (port text).
  - 144 `F_…_orig` wrappers sit at retail addresses.
  - Only 27 of the 1,948 low addresses match the retail inventory (`docs/recomp_inventory.json`, 1,775 functions). **Addresses inside this binary are not retail addresses.**
- **`rc_addrmap` (0x140BC53E0), 2,253 rows of {retail start, retail end, new start}.**
  - Example: code at 0x800CE910 moved by +0x3B4, and data from 0x80162460 moved by +0x43BC.
  - Enlarged arrays moved to high RAM, for example 0x801B2E0C-0x801B470C to 0x808A9894.
  - The host translates with `GA()`/`gr()` (`docs/HYBRID.md:29-33`).
- **`rc_exe_image` (0x140BCBD90), 753,664 B "PS-X EXE".**
  - Header: pc0 0x8013BA50 (retail 0x8013878C), t_addr 0x800CDC54, t_size 751,616 (retail 735,232; the retail file is 737,280 B, `src/main.c:485`), initial sp 0x80972DC8. Region string "Sony Computer Entertainment Inc. for North America area".
  - sha256 `eb2bb02a365a92d38827d9eae34f9564cc9983de576e64ba3f2cb746c2bdd177`.
  - It contains PSY-Q `$Id` strings and game text ("BATTLE PAUSED", "SCEAPRES.TIM", "MONSTERT.STR"…).
  - `load_boot_exe` copies it in place of the disc's executable (`src/main.c:548-563`: "boot: the build's own executable image").
- **Port sections.**
  - 0x80200000: 1,696 B of data.
  - 0x802006A0: 7,808,808 B zeroed.
  - 0x80972DD0: 150,436 B `.port_text`.
  - 0x80997980: 2,304 B `.port_rodata`.

  This is why guest RAM is a 16 MB calloc (`src/main.c:832`).
- **Names.**
  - `rc_port_symbols`, 469 entries, used at run time through `port_sym()`. Examples: `portBalance` 0x80890CB0, `portBalanceCarStats` 0x80989FDC, `portCarProfileTopSpeed` 0x8098EE1C, `portSpecialAiTables` 0x8097AFD4, `sessionPortHumanCars` 0x80208930.
  - `rc_port_functions`, 567 names. Families: `portCar*`, `portSpecial*`, `portBalance*`/`bal*` (~60), `portRollback*` (~30), `portHuman{HandOver,Leave,Return,Rejoin}`, `portDropIn*`, `portFarLod*`, `portHidden{Church,Temple,Burb,Swamp,Subway,Roof}`, `portAiAim`, `worldRadarAiAll`, `worldRadarPlotHumans`, `portViews*`.
- **Constants.**
  - `rc_layout_id` "66b5b58c44cd"; `rc_port_config` 0x8020F468; `rc_port_far_lod` 0x8020B460.
  - `rc_hud_radar_bytes` 0x430. Retail is 0x370 for 12 blips (`src/runtime/runtime.h:143`). The extra 0xC0 is three 64-byte blips (inferred).
  - `rc_shield_count` 16, against 4 in retail (`src/runtime/runtime.h:145`).
- **Rollback spans.**
  - `rc_rb_snap`: 43 spans, 3,116,472 B.
  - `rc_rb_hash`: 1,973 spans, 3,048,684 B.
  - `rc_rb_ptrs`: 13 rows.
- **Not recovered.** `rc_view_mode_rows`, `rc_ai_cars_max`, `rc_car_pair_stride` and `rc_projectile_count` were folded away by LTO; DWARF keeps only their declarations.

**Code size by symbol gaps (approximate):**

| Code | Share of `.text` |
|---|---:|
| Recompiled F_800/801 | 3.69 MB (32.7%) |
| Host and other | 3.09 MB (27.4%) |
| SDL3 | 1.64 MB (14.5%) |
| `_orig` wrappers | 1.13 MB (10.1%) |
| Port text | 1.03 MB (9.1%) |
| opus | 0.31 MB |
| stb/dr_libs/pl_mpeg | 0.19 MB |
| CRT | 0.07 MB |
| PSY-Z | ~0.06 MB |
| miniz | 0.05 MB |

**Embedded data.**
- Shaders:
  - SDL GPU blit (DXIL);
  - SDL_render D3D11, D3D12 and Vulkan (DXBC/DXIL/SPIR-V);
  - PSY-Z `psx_vert/frag`, `clear_*` and `overlay_*` as SPIR-V and DXIL in `.data`.
- The PSY-Z patch that picks Vulkan under Wine/Proton ("Wine/Proton: Vulkan") is compiled in.
- No PNG, font or WAV payloads are embedded. The PNG and RIFF signature hits in `.rdata` are format-check constants. Fonts and art are external files.
- No SHA, MD5, AES, ChaCha or BLAKE2 constants were found. CRC32 (miniz) and FNV-1a are present.

### Runtime surface

- **Network.**
  - UDP 27520 game and lobby, 27521 LAN discovery (`src/net/net_udp.h:8`, `src/net/lobby.h:16`), 27522 master and relay (`src/net/master.h:55`).
  - UPnP maps 27520 (`src/net/upnp.c:296`) through SSDP M-SEARCH to 239.255.255.250:1900, IGD:1/2 and WANIP/WANPPPConnection, using AddPortMapping, DeletePortMapping and GetExternalIPAddress.
  - The master protocol re-registers every 4 s, expires a host after 15 s, and relays at most 1,000,000 B/s per sender (`src/net/master.h:59-61`).
  - Two default master servers are hard-coded (`src/settings.h:102-105`; values deliberately not reproduced here).
  - Discord IPC runs over `\\.\pipe\discord-ipc-0..9` (`src/net/discord.c:61`). The built-in application id (`:25`) can be overridden by `TM2PC_DISCORD_APP_ID` or the `[network] discord_app_id` setting (`:47-48`).
  - HTTPS goes to the OpenTM2 GitHub "releases/latest" API (`src/settings.h:114`) with user agent "TM2PC-Updater/v1.1.11" (`src/runtime/update.c:104,111`).
  - No other hosts appear, apart from SOAP XML namespaces and SDL's PIX link.
- **Files.**
  - Settings and logs: `OpenTM2.ini` (an old `tm2pc.ini` is copied once, `src/main.c:769-775`), `OpenTM2.log` and `OpenTM2-prev.log` (`:608`), `OpenTM2-setup.log`.
  - Player data: `profiles/` and `profiles/backup/%s.%d.ini`, `music/`, `mods/*/mod.ini` with `arena.ini`, `replays/%s.tm2r` and `auto_%04d%02d%02d_%02d%02d%02d.tm2r`, `photo_*.bmp`.
  - Built assets: `ui/*.bmp`, plus `ui/setup.txt`, which holds `version %d` and `pc %d` (`src/assets/uibuild.c:2374-2375`; `UI_BUILD_VERSION` 3, `src/assets/uibuild.h:6`). Also `ui/hd_arena.bin`, `ui/gamefont.txt` and `ui/movie_portraits.txt`.
  - Updater files: `update\%s.zip`, `update\old.txt`, and `*.new`/`*.old`.
- **PC-version paths read by `--pc`.** `/SHELLDB1/{TITLE,CARSEL,LEVELSEL}.TPC`, `/SHELLDB2/*.TIM`, `/SHELLDB3/{NETMAIN,SC-*}.PCX`, `/LEVELDB/GLACIER.{DPC,TPC}`, `/LEVELDB/BURB.TPC`, `/BIOS/%sINFO.TIM`.
- **INI.**
  - Sections: game, network, update, profile, gameplay, video, audio, controls, vanilla_plus, music, mods, replays and hud (`src/settings.c:426-440`).
  - `[network]` keys: `mod_download_limit` (50), `high_ping_assist`, `discord`, `discord_join`, `discord_app_id` and `masters` (`:340-352`).
  - `[update]` keys: `check` and `url` (`:366-377`).
- **Flags** (`src/main.c:662-736`).
  - Setup: `--prepare`, `--game=`, `--pc=`, `--setup`, `--settings`, `--preset original|vanilla_plus`.
  - Test runs: `--frames`, `--vblanks`, `--tape`, `--tape-vblank`, `--trace`, `--frame-log`, `--headless`, `--wav`.
  - Screenshots: `--shots`, `--shot-dir`, `--ui-shot` (usage at `:817`).
  - Mods: `--check-mod`, `--new-mod`, `--test-mod-sound`, `--test-mod-download`.
  - Diagnostics: `--test-mic-level`, `--list-controllers`, `--upnp-check`.
- **Environment.** There are 482 distinct `TM2PC_*` names plus `RECOMPLAUNCHER`, read through a table built before `main` (`src/runtime/env_cache.c:1-3`, forced in by `CMakeLists.txt:218-219`). Families:
  - TEST (127);
  - NET (76), including `NET_LAG_MS`, `NET_JITTER_MS`, `NET_LOSS`, `NET_SPIKE`, `NET_DELAY`, `NET_FORCE_RELAY`, `NET_DESYNC_DUMP`, `NET_HASHCARS`, `NET_NO_HANDOVER` and `NET_TEST_MIGRATE_START`;
  - NO_* (18), KILLCAM (10), CARSEL (10);
  - UPDATE (6): `URL`, `WAIT`, `AUTO`, `ANSWER`, `NO_RESTART`, `SHOT`;
  - STATE (6), including `STATE_LOG`.

### Cross-checks against the source

- **Literals.** 1,675 of the 1,708 C string literals of 24 or more characters under `src/` (98.1%) appear verbatim in `.rdata`/`.data`. All 33 misses were traced:
  - trace and A/B code that is not compiled in;
  - printf calls rewritten to puts (newline dropped);
  - wide strings;
  - the launcher's message, which lives in `tm2pc.exe`;
  - unreachable "Coming:" rows (`src/ui/options.c:2174-2194`);
  - menu labels that LTO folded into unrolled `toupper` stores (`src/ui/options.c:1274-1296`, confirmed by disassembly at 0x14045C7B7);
  - one "™" encoding difference.
- **Version.** "v1.1.11" and "OpenTM2 %s (built %s)" with "Dec  5 2026" (`src/main.c:763`, `CMakeLists.txt:203`).
- **Imports.** They match the link line (`CMakeLists.txt:199-201`) and the features: Discord registry writes (`src/net/discord.c:134-153`) and the region lookup (`src/net/lobby.c:283-284`).
- **Hash constants.** The FNV-1a 64 offset basis occurs exactly three times in `.text`, matching the three call sites in `src/mods/mod_files.c:132,257,380`.
- **What the archive cannot rebuild.** `references/TM2-Decomp`, `third_party/psyz` and `third_party/opus` are empty submodules there. The decomp commit is unknown; layout id `66b5b58c44cd` is its only fingerprint. The v1.1.11 balance changes (`BALANCE_CHANGES.md`) are implemented in that decomp port code (the `portBalance*` family).

## Features and behaviour

| Feature | What | Where | Maturity |
|---|---|---|---|
| Hybrid game executable | Decomp-built PS1 executable recompiled to x64 and booted from its embedded image | `src/main.c:548-563`; `rc_exe_image` | shipped |
| Address translation | 2,253-row map; 469 port symbols looked up by name | `docs/HYBRID.md:29-33`; `rc_addrmap`, `rc_port_symbols` | shipped |
| Legacy launcher | `tm2pc.exe` starts `OpenTM2.exe`, waits, passes on the exit code | `src/runtime/stub_main.c:8-32` | shipped |
| Self-updater | GitHub latest-release check, zip download, `.new`/`.old` swap, rollback, protected user files | `src/runtime/update.c:54-64,191-262` | shipped |
| RecompLauncher install | Disc check `SCUS_943.06`, optional PC input, prepare step, saves | `recomplauncher.json:1-42` | shipped |
| First-run asset build | `--prepare` builds `ui/` from the player's discs; `ui/setup.txt` version 3 | `src/assets/uibuild.c:2374-2375` | shipped |
| Internet play | Master list, hole punching, relay, UPnP, ports 27520-27522 | `src/net/master.h:1-61` | shipped |
| Rollback | Snapshot (43 spans) and hash (1,973 spans) of guest state | `rc_rb_*`; `docs/HARDENING.md:82` | shipped (snapshots are whole 16 MB copies) |
| Host handover / drop-in | `portHuman{HandOver,Leave,Return,Rejoin}`, `portDropIn*` | `rc_port_functions` | shipped (not traced) |
| Discord presence and join | IPC pipe; HKCU URL-protocol key when join is on | `src/net/discord.c:25-61,134-153` | shipped |
| Mods | Characters, skins, arenas; tournaments checked but not loaded | `assets/mods/README.txt:7-11` | partial |
| Mod downloads | ≤50 MB, name allow-list, content checks, FNV-1a 64 fingerprint | `src/mods/mod_files.c:92-141,257` | shipped |
| Crash and freeze logs | Exception filter logs exe-relative offsets; 10 s no-frame watchdog | `src/main.c:42-61,623-669` | shipped |
| Test harness | Tapes, headless runs, frame limits, state hashes, screenshots, 482 switches | `src/main.c:271-340,662-736` | shipped (developer use) |
| Network fault injection | Lag, jitter, loss, spikes, forced relay | `TM2PC_NET_*` strings | shipped (test only) |
| Renderer | SDL_GPU D3D12 by default, Vulkan by setting or under Wine | `src/main.c:792`; PSY-Z patch | shipped |
| SDF menu text | Flexure atlas plus Averia TTF | `src/ui/text.c:5-11,91-98` | shipped |
| Region on lobby cards | Continent from the Windows region setting, no network lookup | `src/net/lobby.c:258-295` | shipped |
| "Coming:" options rows | Unreachable menu rows | `src/ui/options.c:2174-2194` | plan-only |
| 3D-format model converter | "planned" | `assets/mods/skins/_TEMPLATE/GUIDE.txt:82` | plan-only |

## Game knowledge harvested

- **Executables.**
  - Retail executable: file 737,280 B (`src/main.c:485`), entry 0x8013878C, text 735,232 B.
  - Decomp port variant: entry 0x8013BA50, text 751,616 B from 0x800CDC54, stack 0x80972DC8, and data up to about 0x80998280. It needs more than 2 MB of RAM.
- **Pad word.** Active-low; bit 0 = L2 … bit 7 = Square, bit 8 = Select … bit 15 = Left (`src/main.c:164-166`).
- **State addresses (PS1 retail).**
  - Tick counter: 16-bit at 0x8017EBF8 (`src/main.c:287`).
  - Car records: 0x80187B10..0x8018D674 (`:297`).
  - `humanCarTotal`: 0x80181014 (`:303`).
  - Five car-pair tables between 0x8018D674 and 0x8018F458; the first three entry sizes are 12, 4 and 12 (`:310`).
  - Per-view GPU packet records at `renderView0Frames` 0x8018118C, six of 0x80 bytes (`:246-254`).
  - `rand()` seed: 0x80009010 (`src/vplus/killcam.c:203`).
  - `weaponShieldPool`: 0x80184A68. It holds N objects, then N records of {timer, owner, car object, bubble}, with N = 4 in retail (`src/vplus/fixes.c:2518`).
- **Car stats** (`assets/mods/characters/_TEMPLATE/GUIDE.txt:81-97`, stock range in brackets):

  | Stat | Stock range | Notes |
  |---|---|---|
  | `top_speed` | 92 Sweet Tooth / Mr. Slam .. 141 Twister | |
  | `acceleration` | 4 .. 11 | |
  | `brakes` | 1 .. 4 | |
  | `turning` | 65 .. 105 | speed below which the car turns less |
  | `steering` | 3 .. 8 | |
  | `slide_speed` | 25 .. 150 | |
  | `armor` | 65 Mr. Grimm .. 300 Dark Tooth | a player gets +20 |
  | `mass` | 5 .. 60 | |
  | `track_width` | 50 .. 173 | also sets tip-over |
  | `front_axle` | 41 .. 216 | |
  | `rear_axle` | 33 .. 269 | |
  | `ride_height` | 12 .. 116 | |
  | `roof_height` | 32 .. 106 | |
  | `step_height` | 40 .. 160 | |

  The hit box comes from the size numbers, not the model (`:61-62`). File codes: HH, OT, WH, MG, PV, TH, SP, RK, IR, AX, FL (Mr. Slam), HS, ST, MN, BB (Dark Tooth) (`:65-66`).
- **Specials** (`:106-124`).
  - Recharge runs from 360 frames (Sweet Tooth) to 1600 (Thumper), with 3 to 5 held.
  - Most shots live 50 frames; the spiral and boomerang live 200. Shot speed is capped at 150.
  - Taser: reach 80, arc 40. Axel's shockwave: radius 800, height 200.
  - Minion's freeze: damage 7, 300 ticks. Burn: 100 frames. Shadow's blast: 25 damage, radius 75. Boomerang turns back at 300.
  - Mass 100 doubles a player's special damage (Dark Tooth's rule).
- **AI** (`:144-163`).
  - Mood model: hunt / attack / flee, with chances blending from the full-health values to the hurt values.
  - `hunt` runs from 20 (Outlaw 2) to 100 (Hammerhead, Mr. Slam). `attack` runs from 0 to 80 (Outlaw 2).
  - Timers in ticks: `hunt_time` 300..3600 (mostly 600), `attack_time` 300..1800, `flee_time` 300..600.
  - Other keys: `retaliate` 7..100%, `pass` 0..90, `patience` 12..180, per-car `fire_chance`, and `ai_special_ahead`/`ai_special_behind`.
  - Difficulty has three values, 0-2 (`src/net/master.h:43`).
  - Per-level AI strength is game code; mod arenas use Holland's (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:142-143`).
- **Arenas** (`assets/mods/arenas/_TEMPLATE/GUIDE.txt`).
  - Level files: DMD (geometry and objects), TMS (textures), GRP (sections plus AI route tables), RMP (ramps) and PTS (route points) (`:11-17`).
  - Object numbers: pickups 401-430 (at most 50), breakables 500-520, teleporters 693-697 (at most 3). Target 510 is Holland's barn (`:36-38`).
  - Memory: about 720 KB of level memory is shared with the car models, and disc levels are 300-540 KB (`:39-43`).
  - Route limits: 140 points, 35 sections, 225 RMP surfaces, 15 starts. Each point has up to 4 links with a lane byte from -2 (a quarter of top speed) to 2 (full). Sections are joined by next-node and next-section tables (`:44,88-99`). Los Angeles has 10 starts (`:82`), and Dark Tooth's warp goes to point 0 (`:109`).
  - Per-level values set in code: sky, `short_chase`, `fall_limit` -8000, `fall_death` 80, health spot, warp exits (`:119-132`).
  - Coded events: LA quakes, Moscow collapse, Eiffel tower, Hong Kong trains, NY and Holland targets (`:148-150`).
- **Models and textures.**
  - TMS is a pack of TIMs with CLUTs, and color 0 is see-through (`assets/mods/skins/_TEMPLATE/GUIDE.txt:41-47`).
  - Parts are found by node number: special objects, Axel's wheels, Mr. Slam's arm, damage looks (`:75-77`).
  - Keep a model within about 15% of the stock size, because the hit box is unchanged (`:78-79`).
  - Team colors repaint listed palette entries of the first TMS picture (`assets/mods/characters/_TEMPLATE/GUIDE.txt:132-141`).
- **1997 PC version formats** (`src/assets/uibuild.c:84,2008-2068`).
  - `.TPC` holds images from offset 0x10, each a u32 size followed by a TIM. PC CLUT colors are `0RRRRRGGGGGBBBBB`, where the PS1 uses `SBBBBBGGGGGRRRRR` (`:2036-2038`).
  - `GLACIER.DPC` holds PS1-style DMD nodes whose pointers are absolute for base 0x80019C40, relocated at install (`:2010`). It must be at least 0x03C430 B (`:2014`). Mesh records are 44 B, with the primitive pointer at +0x0C (`:2059-2068`).

## Quality, maturity and risks

- **Unsigned and anonymous.** No Authenticode, version resource or manifest. Expect SmartScreen "unknown publisher" warnings. Antivirus heuristics may dislike a 70 MB unsigned self-updating executable.
- **Updater trust.** Trust rests on TLS and the GitHub account only; there is no hash or signature check of the zip.
  - `TM2PC_UPDATE_URL` overrides both the settings and the RecompLauncher opt-out (`src/runtime/update.c:305-306`).
  - `http://` URLs work, because `WINHTTP_FLAG_SECURE` is set only for https (`:110`).
  - The release tag goes unsanitised into the download path (`:197`).
  - Zip entries are filtered (no `..`, absolute paths or drive letters; user files kept, `:54-64,225`), and a failed install rolls back (`:242-250`).
- **Master protocol.** Plaintext UDP. Every ID packet (every 4 s) carries the profile's 16-byte secret, trusted on first use (`src/net/master.h:21-24,60,64`). An on-path observer could impersonate a profile for friends and stats. Results count once most machines agree.
- **Mods.** Mods are data only (`assets/mods/README.txt:4-5`). Downloads are size-capped and allow-listed, and files starting with "MZ" are rejected (`src/mods/mod_files.c:92-93`). The FNV-1a 64 fingerprint catches corruption, not a malicious server.
- **Test switches.** Gameplay-changing `TM2PC_TEST_*` switches have no central online guard. HARDENING #46 ("disabled online") is listed under "Minor, for later" (`docs/HARDENING.md:74-83`). Only a few sites check rollback or replay state (`src/vplus/port_config.c:69`). Presumably divergence surfaces as desyncs (unverified).
- **Registry.** With `discord_join` on, the game writes `HKCU\Software\Classes\discord-<id>` with an open command for the executable (`src/net/discord.c:134-153`). Uninstalling does not remove the key.
- **Debug info.** Shipping full DWARF helps crash reports, which use exe-relative offsets (`src/main.c:42-61`). It also makes the binary 4.7 times larger than a stripped build would be. Hardening: ASLR and NX on, CFG off.
- **Licensing.**
  - `LICENSE:28-30` says the game code is recompiled "from your own copy" and that "No game files are included in this repository or its releases". Yet the release embeds a decomp-built executable image that contains game text, plus about 4.8 MB of recompiled game code. This is a legal question outside this analysis.
  - The Flexure atlas is limited to "this Twisted Metal 2 port and its derivatives" (`assets/fonts/Flexure-NOTICE.txt:11-13`).
  - The hand-drawn feed and heart art has no stated licence; `LICENSE:39` covers only the game-icons.net symbols.
- **Docs drift.** `docs/RELEASE.md` is stale (see above). The arenas template `mod.ini` says "Not loaded yet", while its GUIDE says arenas load and play (`assets/mods/arenas/_TEMPLATE/GUIDE.txt:4`).
- **Analysis limits.** SDL and opus internals, the full DWARF type data and `.text` bodies beyond targeted disassembly were only skimmed.

## Relevance to the TM2 PC mod

The binary runs PS1 code and cannot be patched into the PC game. Value per roadmap ID:

- **N13 / F2 (knowledge, high).** The AI mood model and its per-car ranges, three difficulty levels, and per-level AI strength coded per level give a concrete list of parameters to find in the PC exe. Use the stock values as search keys: hunt 20 for Outlaw 2 and 100 for Hammerhead and Mr. Slam; attack 80 for Outlaw 2.
- **N16 (knowledge plus technique-port).** Stat names, units and stock extremes; the hit box set by the size fields; +20 armor for players; the mass rule. OpenTM2 overrides stats after the game's per-type setup (`portCarApplyType`, `portBalanceCarStats`), which matches the PC mod's plan to edit the per-car stats switch.
- **N17 / N18 / N15 (knowledge, high).** Level file roles, object numbers, memory budget, route limits, lane speed bytes, the section tables, arena parameters set in code, and coded events. This is a ready checklist for the level study and for building test levels.
- **F9 / D9-F6 / D10 / D7-D8 (knowledge; code reuse under MIT).**
  - The `.TPC`/`.DPC` notes and the RGB555 swap are a starting spec for a PC model and texture writer.
  - Node-number rules, the ~15% size rule, see-through color 0 and team-paint palette ranges constrain imported cars.
  - "Character on a base car" is a slot pattern for D9.
- **N14 (technique-port / tooling).** Input tapes, headless frame-limited runs and per-frame FNV hashes of car records are the design for the scripted-driver harness. Running OpenTM2 headless as a PS1 AI lab is possible but would measure PS1 behaviour.
- **N12 (technique-port).** Use the `TM2PC_NET_*` fault set (lag, jitter, loss, spikes, forced relay) as the test matrix for DirectPlay over VPN. The crash-offset logger and 10 s freeze watchdog are cheap diagnostics.
- **F1 (adopt-opentm2 reference).** Host handover and drop-in exist in this build; see the netcode slices for the sequence.
- **F4 (knowledge, low-medium).** OpenTM2 logs per-view GPU packet-buffer peaks and has a far-LOD system. Packet-buffer overflow in the far view is a hypothesis to test on PC.
- **N1 / D2 (technique-port).** A signed-distance glyph atlas gives letter edges and color on any screen. Build one from an OFL font; the Flexure atlas is off-limits.
- **N5 (knowledge, low).** Radar color is per car (`radar_color`, characters GUIDE:127). The radar record is 0x370 B for 12 blips.
- **D11 and D3 / F3 (knowledge, low).** OpenTM2 has a fine-sort switch (`TM2PC_NO_FINE_SORT`) and runs menus on fibers, so the game loop never blocks. The principle applies to the Alt-Tab freeze.
- **N4, N6-N10, D1, D5, D6, F5.** Nothing material from this slice.
- **Already built in the TM2 PC mod.** COLORS, TEXT SIZE, name tags and the online Esc menu have OpenTM2 counterparts, for example the HUD styles "TM2 ICON / TM2 LIST / TM:BLACK / TM:2012" (`src/ui/options.c:1131`). They are comparison points only.

## Open questions

1. Which TM2-Decomp commit produced layout `66b5b58c44cd`, and can that repository be read?
2. What are the four LTO-folded constants (view-mode rows, max AI cars, car-pair stride, projectile count)?
3. Is any gameplay-changing test switch blocked online, or does only desync detection catch it?
4. What licence covers the hand-drawn feed and heart art?
5. Do all PC `.DPC` files, including the cars' `T0.DPC`, use base 0x80019C40? Does the PC version keep GRP/RMP/PTS-style terrain and route data?
6. Do the PC exe's per-car stat and AI tables hold the same stock values as the guides?
7. How does OpenTM2 square `LICENSE:28-30` with the embedded game image?
8. Will OpenTM2 publish checksums or signed releases?
9. Should the TM2 PC mod adopt OpenTM2 for online play, contribute PC knowledge to it, or stay with DirectPlay over VPN?

## Task checklist for a future session

- [ ] Record the zip and exe sha256 values above in the research index, and verify any future download against them before analysing it.
- [ ] If anyone runs OpenTM2: use a VM or a non-admin account without personal files. Set `[update] check = off` in `OpenTM2.ini` first, keep `discord_join` off, and never set `TM2PC_UPDATE_URL`.
- [ ] Export `rc_port_symbols` (469), `rc_port_functions` (567) and `rc_addrmap` (2,253 rows) to TSVs under `research/` (names and addresses only, no game bytes) for cross-slice lookups.
- [ ] Recover the four LTO-folded constants by disassembling their users with capstone, then compare with the docs (16 view-mode rows).
- [ ] N16: map each characters-guide stat key to its field in the PC exe's per-car stats switch, and confirm the stock extremes as constants.
- [ ] N13 / F2: search the PC exe for the AI mood table using the stock values above, then map the three difficulty levels.
- [ ] F9 / N17: write a read-only `.TPC`/`.DPC` parser from `src/assets/uibuild.c:2008-2068`. Test it on the PC disc's `GLACIER` files, then on `T0.DPC`/`T0.TPC`, and report whether the 0x80019C40 base holds.
- [ ] N18: check whether the PC levels carry GRP/RMP/PTS-equivalent data, and apply the guide's limits.
- [ ] N12: add a fault step to the two-PC kit. Test 50, 100 and 200 ms lag, 20 ms jitter and 1-5% loss over the VPN with a Windows network-shaping tool, and log the results.
- [ ] N14: specify the PC-mod harness on OpenTM2's model (input tape, frame limit, per-frame car-record hash, screenshots), with the PC exe's addresses.
- [ ] F1: summarise the handover and drop-in sequence from the netcode slices for the host-migration design.
- [ ] With the owner's approval, ask OpenTM2 upstream about the decomp commit, checksums and signing, and the art licence.
- [ ] Repeat this static pipeline on the next OpenTM2 release and diff symbols, the address map and port names.
