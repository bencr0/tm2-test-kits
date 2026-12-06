# Pilot 09: audio and music in the 1997 PC exe

**Verdict: the PC exe's audio is the PlayStation game's sound and music code, re-hosted on Windows. The music is
still Red Book CD audio: one small CD class makes all 25 `mciSendCommandA` calls, and the track choice follows the
PlayStation rules OpenTM2 documents. Each arena plays track "level + 1", the secret arenas borrow Holland's, Los
Angeles' and New York's tracks, the title plays track 11, and the Dark Tooth fight alternates tracks 11 and 10. The
menus after the title play sound 27 from the sound bank, as on the PlayStation. The sound effects go through
DirectSound. Their sound codes are program numbers in one bank file, `GRY\UA2C.GRY`, and they are played through
the PlayStation's own sound API with the same argument order: `soundPlay(code, distance, pan, volume)`. Several codes
OpenTM2 names are found at work with the same numbers: the death screams 25/26, the menu loop 27, Mr. Slam's lift
57 and every car's special-weapon sound. From Hammerhead to Shadow, each car's engine and special sounds follow one
arithmetic rule from the car type code; Sweet Tooth, Minion and Dark Tooth are exceptions. In the x97n test-kit exe
the CD search is patched to accept the game folder, so music plays only from a real disc in the default CD drive;
otherwise the game stays silent and shows no error. The PlayStation-style music and effects volume setters are in the
exe but nothing calls them; volume goes through the Windows mixer. The TM2 PC mod is not blank on audio: it already
has a WAV loader with its own DirectSound buffer (the WALL SOUND option), an MCI log, a crash guard in `soundStop`, and
a patch around movies. Playing the music from files is practical, in two ways (hooks in the exe, or a separate
`winmm` wrapper DLL). Independent music and effects volumes are practical. A sound pack is practical within the
bank's limits (70 waves, 2,500,000 bytes). Per-character sounds like OpenTM2's are hard.**

This was a desk check made on 2026-12-06. The exe was disassembled, not run, and nothing was patched.

## What was examined

| Item | Value |
|---|---|
| File | `TM2_V148x97n_windowed.exe`, the x97n test-kit exe of the TM2 PC mod (MD5 `c4128b3ae5cd3172788f9174036a1f13`) |
| Imports used | `WINMM`: `mciSendCommandA`, `mciSendStringA`, `mciGetErrorStringA`, `aux*`, `mixer*`; `DSOUND`: `DirectSoundCreate`; `KERNEL32`: `GetDriveTypeA`; `ADVAPI32` (registry) |
| OpenTM2 v1.1.11 (MIT), read as data | Music and CD audio: `src/runtime/cd_audio.c:1-11,450-457`, `src/music/music.c:1-23,43-61,251-253`, `src/mods/mod_arena.c:287-290`, `docs/ARENA_LOADING.md:42-44`; title and menu music, the music object and the volumes: `src/ui/options.c:10796-10833,10877-10879,13405-13438`; the sound API and the special-weapon sounds: `src/vplus/fixes.c:37-38,609-657,1115-1123,1148-1149,1171-1179,5033`, `src/vplus/four.c:332-353`, `src/ui/options.c:7606-7612,15782`; character sounds: `src/vplus/mod_sounds.c:1-15`, `src/mods/mod_wav.c`, `src/mods/mods.h:81`, `docs/MODDING.md:37-48,169-170,192-194`; settings block: `src/profile/profile_hooks.c:8-10` |
| Earlier pilots used | [01](01-car-stats.md) (stats block at car `+0x138`, type codes), [02](02-ai-and-difficulty.md) (settings block `0x624EA8`, level byte `0x624EC7`, mode byte `0x624EA8`), [03](03-weapons-and-specials.md) (gun fire `0x443C9C`, special-fire switch `0x4401FC` and its car tree from `0x440621`), [06](06-car-slots-and-car-files.md) (computer-car count `0x624EAA`) |

Method: static disassembly with Python, `pefile` and `capstone`, from import slots, strings, relocations, vtables and
argument shapes. New scripts: `audio_iatcalls.py`, `audio_vcalls.py`, `audio_callargs.py` and `audio_grydump.py` in
[`tools/`](tools/), with the existing `dis.py`, `xref.py`, `ai_relocrefs.py`, `weap_lindis.py`, `weap_around.py`,
`weap_funcof.py`, `weap_ptrtab.py` and `modjumps.py`. The re-checks after an independent verification also used
`draw_lindis.py`, `ai_funcs.py` and `dataref.py`.

## Findings

| id | PS1 fact (OpenTM2 source) | PC exe location | Evidence summary | Confidence |
|---|---|---|---|---|
| F1 | Music is CD-DA from the disc's audio tracks, and the game loops a track itself (`src/runtime/cd_audio.c:1-11`) | CD class, static object `0xC850BC`: open `0x4B858C`, close `0x4B8694`, play `0x4B86DC`, operation dispatcher `0x4B8B40`, monitor thread `0x4B902C` | All 25 `mciSendCommandA` calls sit in `0x4B8604`-`0x4B9067`: `MCI_OPEN` of `"cdaudio"` or of the drive letter alone (`"%c"`) as device type `0x204` (CD audio), time format 10 (TMSF), `MCI_PLAY` from track N to N+1; every 3000 ms the thread replays a stopped track | high |
| F2 | The music object `D_80180BCC` keeps its vtable at object `+8`; slot 2 with 11 starts the title music, slot 3 stops it (`src/ui/options.c:10815,10823,13408,13433`) | Music object: vtable `0x4E62AC` stored at `+8` by `0x4B92B0`; pointer in `0x626014` | Slots: `+0` empty, `+4` play(track) `0x4B92E0`, `+8` pause `0x4B931C`, `+0xC` resume `0x4B9334`; current track at `+4` | high |
| F3 | `roundStartMusic(level)`: "the music mode is level + 1"; levels 1-8 are the arenas, 10-12 the secret ones, which "play another arena's track" (`src/mods/mod_arena.c:287`, `docs/ARENA_LOADING.md:42-44`, `src/music/music.c:51`) | `0x473F60`, called once at match start (`0x475E17`) with the level byte `0x624EC7` | Track = level + 1; level 10 -> 8, 11 -> 2, 12 -> 6 (Holland's, Los Angeles' and New York's tracks); mode byte 0 -> 10; boss flag -> 11 | high |
| F4 | The title starts music slot 2 with 11; choosing an item stops it (slot 3, 11) and starts the submenus' loop, sound 27, with `soundPlay(27, 0, 0, 99)`, update and flush; left alone, it goes to the attract demo and first calls `800D3A44` with `VOL_SERIAL`, then slot 3 with 11 (`src/ui/options.c:10801-10807,10877-10879,13405-13438`) | Title screen (`0x4780FC`), music at `0x478D6D`-`0x478E4B` | Play track 11; then, on menu exit code 3 (the attract demo `0x477B90` is next), a fade of the CD volume (`0x46FDF8`), else `soundPlay(0x1B, 0, 0, 99)` + update + flush; then pause track 11 | high (the demo reading: medium) |
| F5 | Dark Tooth fight: flag `audioDarkToothMusicFlag` (`80180A05`), "music modes 11 then 10, alternating as each song ends" (`src/music/music.c:251-253`) | Flag byte `0x621181` (get `0x46FC04`, set `0x46FC0C`, clear `0x46FC14`); end callback `0x46FCC0`, installed at `0x459E65` | `0x473F60` picks 11 when the flag is set; the callback toggles `0x4E7CC4` (starts at 11) between 10 and 11 and plays it | high |
| F6 | The CD volume `VOL_SERIAL` (`80180E0C`) is clamped, and "the upper clamp is overwritten by the lower one" (`src/ui/options.c:10816-10831`) | CD volume `0xC85098`, limits `0xC8507C` (low) and `0xC85080` (high); applied with `auxSetVolume` through `0x4B8F48` | The same lost upper clamp (`cmp` with no branch) in the setter `0x46F9A8`, in the uncalled CD-volume setter `0x485E10` and in nine inline copies; `auxSetVolume` always gets the unclamped value; the music volume `0x4E7CC0` (starts at 127) and the effects volume `0xC8508C` have setters with no callers | high |
| F7 | (PC only) The PC game looks for its CD with `GetDriveTypeA` | Five drive-search loops `0x498F7D`-`0x4998D3`; drive letter `0xA3A5D0` | In x97n every loop starts at `0x2E` (`'.'`), and the CD-ROM test is NOPed: the game folder is the "CD". A non-letter makes the CD class open the default `cdaudio` device | high (code); origin open |
| F8 | (PC only) Movies | Movie player `0x4B9BF8`-`0x4BA357` | 27 `mciSendStringA` commands (`open %s alias mov ...`, `setaudio mov volume to %i`); in x97n each calls the mod's logger `0xE13100` (`TM2MCI.LOG`), which forwards to `mciSendStringA` | high |
| F9 | (PC only) The PlayStation mixes on its SPU | DirectSound object `0xC850EC`; set-up `0x4B94F4` | `DirectSoundCreate`, `SetCooperativeLevel(2)` (priority), primary buffer flags `0xC1`, format 11025 Hz, 16 bits, stereo, played looping; the "could not be initialized" message (index 21) is never shown | high |
| F10 | Samples are kept in sound RAM: `UACORE.VAB` from boot plus the arena's bank; a sound is a program ("program 0x1B" = sound 27) (`src/vplus/mod_sounds.c:3`, `src/vplus/fixes.c:37-38`) | One bank, `GRY\UA2C.GRY` (folder slot 5, from the registry value `Sounds`); loader `0x4BB1F0` | Magic `0x03067027`; programs (instances, one tone, voices), then waves with a PCM format header; one DirectSound buffer per voice; at most 70 waves and `0x2625A0` bytes of wave data | medium-high |
| F11 | `soundPlay(code, port, pan, volume)` `800D3334`, `soundStop` `800D3464`, `soundUpdate` `800D34C0`, `soundFlush` `800D34E8`, player loops `800D3244`/`800D328C` (`src/vplus/fixes.c:609,657,1148-1149`, `src/vplus/four.c:332,349`) | `soundPlay` `0x46F8B0` (EAX code, EDX distance, EBX pan, ECX volume); `soundStop` `0x46F918`; update `0x46F94C`; flush `0x46F958`; player loops `0x46F840`/`0x46F860`; instance loops `0x46F878`/`0x46F898` | The same argument order in Watcom's registers; OpenTM2's `soundPlay(0x18, 0, 0, 99)` has a PC twin with the same arguments (`0x45EEFC`-`0x45EF33`, inlined, with an instance counter); the code indexes the program table (`code * 12` at `0x4BB9C4`) | high |
| F12 | `carDestroyed`: sound 25 (male) at distance / 3 and volume 47, sound 26 (female) at distance / 2 and volume 99, by car type; the female cars are Grasshopper, Outlaw 2 and Twister (`src/vplus/fixes.c:634-647`, `docs/MODDING.md:192-194`) | `0x45A51D`-`0x45A572` | Types `0x30`, `0x60`, `0xA0` (Outlaw 2, Grasshopper, Twister) get `0x1A` at distance / 2; the others get `0x19` at distance / 3. Both use volume 99, not 47 | high |
| F13 | Each car type's special-weapon sound: `0x3D`, `0x25`, `0x27` ... `0x3B`, 13 for types `0x10`-`0xE0`, Hammerhead's from the crash code and Mr. Slam's from the arm code; Mr. Slam's lift is sound 57, started by `weaponSlamSwingUpdate` each frame the claw closes (`src/vplus/fixes.c:620,1115-1123,1171`) | Special sounds in the fire switch `0x4401FC`; Hammerhead's in `0x41A3F4`-`0x41A456`; Mr. Slam's code `0x39` (57) in the per-frame routine `0x430BB4` (and `0x4316B4`) | All 14 PC codes equal OpenTM2's table, including Sweet Tooth's `0x3D` and Minion's `0x0D`, which break the rule `2 * (type >> 4) + 33` that the other twelve follow. Hammerhead's and Mr. Slam's are played outside the fire switch, as OpenTM2 says; Mr. Slam's fire case arms the state block that gates `0x430BB4` | high |
| F14 | A car's engine is a looping sample whose pitch follows the engine's revs (`src/vplus/mod_sounds.c:6-10`) | Per-car sound update `0x45B5F0`; code tree `0x45B7EC`-`0x45B923` | Engine code = `2 * (type >> 4) + 32` (Sweet Tooth `0x3C`, Minion `0x41`, Dark Tooth none); pitch = speed x 100 / stats `+0xB4`, at most 99, passed in the volume slot; the play routine uses it as pitch for exactly these codes | medium |
| F15 | Player loops 0 (turbo) and 32 (exhaust flame, burn and lava loop) (`src/vplus/four.c:336`) | Turbo loop type 0 in `0x4168E4`; machine-gun loop type 9 in gun fire (`0x443D80`); code `0x20` as a plain `soundPlay` in `0x45B5F0` | For side 0, `0x472F8C` sets a flag byte for types 0, 9 and `0x20` (`0x621184`, `0x621186`, `0x621182`, through setters) and plays the type; for other sides it plays only type 9, as code `0x11` (flag `0x621188`). No caller starts type `0x20` as a player loop | medium |
| F16 | (PC only; OpenTM2 calls the battle path "placed by the listener", `src/ui/options.c:7609`) | Listener `0x4B8010`; distance cut-off `0xC85040` = 2250; positional play `0x4B9168`; voice volume applied in `0x4BBAF8` | Volume = v x 127 / 99 x (2250 - d) / 2250; pan = asin(x / d) x 255 / pi; DirectSound volume = 2000 x ln(v / 127); piecewise-linear pan | high (code) |
| F17 | (PC only) OpenTM2 has its own music, effects and movie volumes (`src/runtime/cd_audio.c:450-457`) | Audio dialog (`shelldb3\audio_bg.pcx`); mixer code `0x485FD4`-`0x4897F0`; registry `UserVolume`, `SoundCardID`, `GameVolume` | Sets the Windows mixer's speakers volume, bass and treble, the CD-audio line (`0x1005`) and the wave-out line (`0x1008`); plays CD track 5 as a preview | medium |
| F18 | (PC only) The TM2 PC mod's audio code | `0x4B9240` -> `0xE10800`/`0xE10820`; `0x12AC800`; `0x475E46`; NOPs at `0x4751F8`, `0x47521F`; `0xE13100`, `0x4BA15C` | A NULL guard in `soundStop`; WALL SOUND: `LEVELDB\DISH.WAV` read, parsed and played looping through a buffer made on the game's DirectSound object; DirectSound no longer shut down around one movie wrapper | high |

### F1. The CD class and its MCI commands

- **One class makes every `mciSendCommandA` call.** `audio_iatcalls.py` lists 25 direct `call cs:[0xC90614]` sites, all in
  `0x4B8604`-`0x4B9067`, plus an unused thunk at `0x4D14A0`. The static object is `0xC850BC`. Its constructor runs at
  `0x4B855B`, and a destructor record `{3, 0x4B8694, 0xC850BC}` at `0x4E628C` closes it at exit.
- **Fields:** `+0` MCI device id, `+4` from-track, `+8` to-track, `+0xC` the saved CD volume, `+0x10`/`+0x14` the
  thread handle and id, `+0x18` "opened", `+0x1C` volume control on, `+0x20` the end-of-track callback.
- **Open (`0x4B858C`).** With a drive letter `A`-`Z` it opens the letter alone as an element (format `"%c"` at
  `0x4E36F4`, bytes `25 63 00`, so `"X"`, not `"X:"`) of type id `0x204` (`MCI_DEVTYPE_CD_AUDIO`), shareable, with
  flags `0x3302`. Otherwise it opens the device type `"cdaudio"` by name.
  It then saves the CD's aux volume and sets the time format:

```
004b85ea  push 0x2000                    ; MCI_OPEN_TYPE
004b85ef  push 0x803                     ; MCI_OPEN
004b85f6  mov ebx, 0x4e36f8              ; "cdaudio"
004b8604  call dword ptr cs:[0xc90614]   ; mciSendCommandA
...
004b8662  mov edx, 0xa                   ; MCI_FORMAT_TMSF
004b866e  push 0x400                     ; MCI_SET_TIME_FORMAT
004b8677  push 0x80d                     ; MCI_SET
004b867f  call dword ptr cs:[0xc90614]
```

- **The other commands.** `MCI_PLAY` from the start track to the end track, when the end is within
  `MCI_STATUS_NUMBER_OF_TRACKS` (`0x4B86DC`). Also `MCI_PAUSE` after a mode check, `MCI_STOP`, `MCI_SEEK` to the start
  track, the door open/closed (`MCI_SET` `0x100`/`0x200`) and `MCI_STATUS` items 3, 4 and 5 (tracks, mode, media
  present). `0x4B8B40` dispatches these as operations 0-8 through the jump table `0x4B8B1C`.
- **The loop.** After a successful play, the class starts the thread `0x4B902C`. Every 3 seconds the thread asks for
  the mode. A stopped track calls the end callback if one is set, or else plays the track again; a paused one resumes.
  OpenTM2 says the PlayStation game also loops its tracks itself (`src/runtime/cd_audio.c:9`).

```
004b9086  cmp eax, 0x20d                 ; MCI_MODE_STOP
004b9095  call dword ptr [0xc850dc]      ; the end callback, if set
004b909d  mov edx, 1                     ; else operation 1: play again
004b90a4  cmp eax, 0x211                 ; MCI_MODE_PAUSE: operation 2, resume
004b90b7  push 0xbb8                     ; Sleep(3000)
```

- **The CD volume** goes through the aux device. `0x4B8EAC` picks the first aux device with technology 1
  (`AUXCAPS_CDAUDIO`), else 2 (`AUXCAPS_AUXIN`). `0x4B8F48` and `0x4B8F8C` set and read its volume, and the close
  routine restores the saved value.

### F2. The music object

The start-up function (`0x477124`) builds two objects on its own stack. It stores their addresses in `0x626010` (the
sound manager) and `0x626014` (the music object). Both stay alive for the whole run.

```
0047715c  call 0x4b92b0                  ; music object constructor
0047716a  mov dword ptr [0x626014], eax
004b92b0  call 0x4c9f04                  ; base: [obj+4] = -1, [obj+8] = 0x4e632c
004b92b5  mov dword ptr [eax + 8], 0x4e62ac   ; vtable at +8, as on the PS1
004b92f1  lea ebx, [edx + 1]             ; play(track): from N to N + 1
004b92f4  call 0x4b8a28                  ; set the range on the CD object
004b9303  call 0x4b8b40                  ; operation 1: MCI_PLAY
```

The vtable at `0x4E62AC` holds `0x4B9380` (an empty function), `0x4B92E0` (play), `0x4B931C` (pause) and `0x4B9334`
(resume). OpenTM2 calls the PlayStation's slots 2 and 3 to start and stop the title music
(`src/ui/options.c:13408,13433`). The PC calls `+4` and `+8` with the same track, 11 (F4). So the PC's slot index is
one less, as expected if the PS1's vtable has one more entry at its head; that is an inference. `audio_vcalls.py`
lists the calls through slots `+4` to `+0xC`: play at `0x46FCEC`, `0x46FD88`, `0x473FE5`, `0x478D7A` (11) and
`0x486F61` (5); pause at `0x474374`, `0x474F34`, `0x475E5D`, `0x478E4B` (11) and `0x4877C5`; resume at `0x474452`.
Its list misses two more calls, to slot 0, the empty function: `call dword ptr [edx]` at `0x473E4F` and `0x47725E`,
each right after the sound set-up `0x472EC0`.

### F3. Each level's track: `roundStartMusic`

```
00473f6d  mov al, byte ptr [0x624ea8]    ; settings mode byte (+0)
00473f74  jne 0x473f85
00473f7e  mov edx, 0xa                   ; mode 0: track 10
00473f85  call 0x46fc04                  ; Dark Tooth music flag
00473f96  mov edx, 0xb                   ; set: track 11
00473f9d  cmp dl, 0xa                    ; level 10 (Suicide Swamp)
00473faa  mov edx, 8                     ;   Holland's track
00473fb1  cmp dl, 0xb                    ; level 11 (Cyburbia)
00473fbe  mov edx, 2                     ;   Los Angeles' track
00473fc5  cmp dl, 0xc                    ; level 12 (Roof Tops)
00473fd2  mov edx, 6                     ;   New York's track
00473fde  movsx edx, dl
00473fe4  inc edx                        ; otherwise: level + 1
00473fe5  call dword ptr [ebx + 4]       ; music object: play(track)
```

The caller (`0x475E0E`-`0x475E17`, in the match start `0x475D34`, which pilot 02 found) passes the byte at settings
block `+0x1F` = `0x624EC7`, the level. The PC's level numbers are the PlayStation's: the stem jump table at `0x47451C`
and the name table at `0x474B5C` map 1-12 to Los Angeles, Moscow, Paris, Amazonia, New York, Antarctica, Holland,
Hong Kong, (9: a mod hook), Suicide Swamp, Cyburbia and Roof Tops. There is no data table of tracks: the rule is code.

| Level | Arena | PC CD track | OpenTM2's name for that music (`src/music/music.c:43-61,95-98`) |
|---|---|---|---|
| 1 | Los Angeles | 2 | `FRWYSUB` |
| 2 | Moscow | 3 | `DISH` |
| 3 | Paris | 4 | `PARIS` |
| 4 | Amazonia | 5 (also the audio dialog's preview) | `LAVA` |
| 5 | New York | 6 | `RFNEW` |
| 6 | Antarctica | 7 | `GLACIER` |
| 7 | Holland | 8 | `DNMSWP` |
| 8 | Hong Kong | 9 | `HONG` |
| 9 | none on the PS1; the TM2 PC mod hooks this level's cases | 10 (by the rule) | (`TMLEVELS`, Dark Tooth's) |
| 10 | Suicide Swamp | 8 | plays Holland's: `DNMSWP` reads as "den" (Holland's stem `DEN`) + "swamp" |
| 11 | Cyburbia | 2 | plays Los Angeles': `FRWYSUB` reads as "freeway" + "suburbs" |
| 12 | Roof Tops | 6 | plays New York's: `RFNEW` reads as "roof" + "New York" |
| Dark Tooth fight | | 11, then 10, alternating (F5) | `TMLOGO`, then `TMLEVELS` |
| Title | | 11 (F4) | `TMLOGO` |
| Menus after the title | | sound 27 from the bank (F4) | sound 27 |

The reading of the three secret-arena names is an inference; the mapping itself is the code above. OpenTM2's own rule
is "level + 1" with level 13 having no music, and OpenTM2 gives each secret arena its own settings row because they
play other arenas' tracks (`src/mods/mod_arena.c:287`, `src/music/music.c:51`). The track-10 case for mode 0 is a
lead: OpenTM2 names settings mode 1 the tournament (`src/profile/profile_hooks.c:9`) but not mode 0. On the PC, the
attract demo (F4) stores 0 in the mode byte and then runs the match start (`0x477C7B` `xor ah, ah`, `0x477C83`
`mov [0x624ea8], ah`, `0x477D32` `call 0x475d34`; a twin at `0x477F38`-`0x477FE8`). So the demo plays track 10 by
this rule (medium: static path only). The other writers of the mode byte store 7, 6, 5, 1 or a register's value;
whether any of them stores 0 was not traced.

### F4. Title music and the menu loop

```
00478d75  mov edx, 0xb
00478d7a  call dword ptr [ebx + 4]       ; play track 11
00478d7d  call 0x46f9dc                  ; music volume: clamped copy -> 0xC85098, unclamped -> auxSetVolume (F6)
...
00478e11  cmp al, 3                      ; menu exit code [0x50FB1C] == 3: the attract demo is next
00478e1a  call 0x46fdf8                  ; fade the CD volume down
00478e21  mov ecx, 0x63                  ; else: soundPlay(0x1B, 0, 0, 99)
00478e26  mov eax, 0x1b                  ;   sound 27, the menus' loop
00478e2f  call 0x46f8b0
00478e34  call 0x46f94c                  ; soundUpdate
00478e39  call 0x46f958                  ; soundFlush
00478e46  mov edx, 0xb
00478e4b  call dword ptr [ebx + 8]       ; pause track 11
```

The PlayStation title does the same: it plays slot 2 with 11 at the CD volume. Left alone, it goes to the attract
demo: it calls `800D3A44` with `VOL_SERIAL` and then slot 3 with 11. On a choice it calls slot 3 with 11 and starts
sound 27, the submenus' loop, with `soundPlay(27, 0, 0, 99)`, `soundUpdate` and `soundFlush`, as the PC does
(`src/ui/options.c:10801-10807,10877-10879,13405-13438`). OpenTM2 does not say what `800D3A44` does. On the PC,
`0x46FDF8` is a fade: it lowers the CD volume one step at a time from `0xC85098` to 0 through `auxSetVolume`, with a
busy loop of 800 calls after each step, not a timer. That `800D3A44` is also a fade is an inference from the PC.

- **Exit code 3 leads to the attract demo.** `[0x50FB1C]` is the exit code of the menu object `0x50FAD8` (`+0x44`).
  Code 3 sends the menu to the screen in its field `+0xF88` (`0x46ACD3`). The title's menu set-up passes the title
  screen `0x4780FC` and, for code 3, `0x477B90` (`0x478F20`-`0x478F3B`; stored at `0x46A0C2`). `0x477B90` saves the
  settings block, sets the mode byte to 0, picks random computer cars with `rand()` (`0x4899C2`), runs the match start
  `0x475D34` and then restores the block (`0x477B98`-`0x477D5E`). That is an attract demo, which fits OpenTM2's "left
  alone: the attract demo" (`src/ui/options.c:13431`). What sets exit code 3 (presumably an idle timer) was not
  traced, so the "left alone" reading is medium.
- **Sound 27 elsewhere.** It is also started at `0x481324`, `0x4824E6`, `0x485029` and `0x485060`, and stopped at
  `0x478120` and `0x484FCD`.

### F5. The Dark Tooth fight's two songs

```
0046fcc7  cmp dword ptr [0x4e7cc4], 0xa  ; 0x4E7CC4 starts at 11 (data)
0046fcce  sete al
0046fcd6  add eax, 0xa                   ; 10 -> 11, anything else -> 10
0046fcd9  mov dword ptr [0x4e7cc4], eax
0046fcec  call dword ptr [ebx + 4]       ; play it
...
00459e65  call 0x46fc04                  ; Dark Tooth flag (byte 0x621181)
00459e6e  mov eax, 0x46fcc0              ; set: the toggle is the end callback
00459e75  xor eax, eax                   ; clear: no callback (the thread replays)
00459e77  call 0x46fcb0                  ; CD object +0x20 = callback
```

The fight starts on track 11 (F3), and each song's end then plays 10, 11, 10 and so on. That is OpenTM2's "music modes
11 then 10, alternating as each song ends: TMLOGO, the menus' track, then TMLEVELS" (`src/music/music.c:251-253`).
The flag is set at `0x4764DA`, in a match set-up that has just written 1 to the computer-car count `0x624EAA`
(`0x4764AD` `mov dh, 1`, `0x4764B1` `mov [0x624eaa], dh`; pilot 06): a one-on-one match, as the Dark Tooth fight is.
`0x46FD5C` is a second copy of the toggle, with no references. The toggle variable is never reset, so a second fight
in the same session may start its alternation on the other song (not checked).

### F6. The volume variables and the lost upper clamp

```
00473fe8  call 0x46f9dc                  ; music volume (0x4E7CC0)
00473fed  mov edx, dword ptr [0xc85080]  ; upper limit ...
00473ff6  cmp eax, edx                   ; ... compared, but no branch follows
00473ffb  mov ebx, dword ptr [0xc8507c]  ; lower limit
00474001  cmp eax, ebx
00474003  jge 0x474007
00474007  mov edx, dword ptr [esp]       ; the unclamped value again
0047400a  mov dword ptr [0xc85098], eax  ; CD volume (clamped from below only)
0047400f  mov eax, edx                   ; auxSetVolume is computed from the unclamped value
00474011  shl eax, 0x10 ; sub eax, edx   ; x 0xFFFF
00474020  idiv ebx                       ; / 100 (ebx = 0x64), capped at 0xFFFF
00474039  shl eax, 0x10 ; add edi, eax   ; the same value for left and right
00474048  call 0x4b8f48                  ; auxSetVolume on the CD aux device
```

- **The same bug in both games.** OpenTM2 writes the PlayStation's clamp out with the same flaw: "as the game: the
  upper clamp is overwritten by the lower one" (`src/ui/options.c:10831`). The PC's `0x46F9A8` (it stores into
  `0xC8508C`) has it too, as do nine inline copies (`0x46FCF4`, `0x46FD90`, `0x46FE0F`, `0x473FED`, `0x474377`,
  `0x47445A`, `0x474F39`, `0x478D82`, `0x478E50`) and a standalone CD-volume setter, `0x485E10`, that nothing calls
  (it stores `0xC85098` and calls `0x4B8F48`). At `0x475E60`, where the value is the constant 0, the compiler kept
  both stores: `0xC85098` first gets the upper-clamped value, then the lower-clamped original overwrites it
  (`0x475E79`, `0x475E87`), which is OpenTM2's wording exactly. A bug that survives in two compilers' output points to
  one C source.
- **The clamp only reaches the stored copy.** Every copy reloads the unclamped input before it scales it for
  `auxSetVolume` (`0x474007` `mov edx, [esp]`; `0x478DA4` reloads `[esp+0x5A0]`; `0x485E2E` `mov edx, [esp]`). So
  only `0xC85098` (the fade's start and the saved setting) is clamped, and only from below. The CD gets the input x
  `0xFFFF` / 100, capped at `0xFFFF`, in both channels.
- **Which PS1 variable is which.** `0xC85098` plays the role of `VOL_SERIAL`: it feeds the fade, as `VOL_SERIAL`
  feeds the PlayStation's `800D3A44` in F4. The settings block saves `0xC85098` at `+0x32` (`0x624EDA`) and
  `0xC8508C` at `+0x33` (`0x624EDB`) (`0x47474D`-`0x474760`, `0x4772D4`-`0x4772EF`). So `0xC8508C` is probably the
  effects volume (`VOL_SFX`). The block layout differs from the PlayStation's, as pilot 02 found for the level and
  difficulty.
- **Nothing calls the setters.** No call, jump or pointer reaches the effects-volume setter `0x46F9A8`, the
  music-volume setter `0x46F9D4` or the CD-volume setter `0x485E10`. The same holds for DirectSound's master-volume
  functions `0x4B9A4C`, `0x4B9A90` and `0x4B9B34`. So the music volume `0x4E7CC0` keeps its initial 127 (more than
  100, so the CD gets full scale), and `0xC8508C` reaches no sound.

### F7. With no game CD: the patched CD search and the MCI error paths

```
00498f7d  mov ebx, 0x2e                  ; first "drive letter": '.' (the folder)
00498f83  push 0x4e2fef                  ; "%c\"
00498fa2  call dword ptr cs:[0xc902c8]   ; GetDriveTypeA
00498fa9  cmp eax, 5                     ; DRIVE_CDROM ...
00498fb4  cmp eax, 1
00498fb7  nop                            ; ... the branch is gone
00498fb8  nop
...
0049900f  cmp esi, -1                    ; file found? ...
00499012  nop                            ; ... six NOPs: no branch
0049902c  mov dword ptr [0xa3a5d0], ebx  ; the CD drive letter
```

- **All five loops have the change.** They start at `0x2E`, and their CD-ROM tests are NOPed (`0x498F7D`,
  `0x499445`, `0x4995B9`, `0x49971A`, `0x499892`). A real loop would count `A`-`Z` (`cmp ebx, 0x5a`), so this is a
  no-CD patch in the x97n exe. A stock exe has to show whether it came from the TM2 PC mod or from an older patch.
  A sixth `GetDriveTypeA` call (`0x499869`) sits in a small helper, `0x49984C`, that tests one letter for
  `DRIVE_CDROM` (`cmp eax, 5; sete al`). It is not patched, and no call, jump or pointer reaches it.
- **Error paths.** With the patch, the search succeeds on its first try, so the "CDROM Error: The game disk is not in
  the CDROM drive" box (message index 22, retry or cancel; table `0x4E8840`, function `0x4BC660`) is not reached from
  the search at `0x499036`. The title's check at `0x478EF7` goes through the patched search `0x499884` as well.
- **Music without a disc.** The drive letter `0xA3A5D0` (getter `0x499958`) is `'.'`, so the CD class opens the default
  `cdaudio` device. If no audio disc is there, `MCI_PLAY` fails and the error goes back unseen. Only
  `MCIERR_MUST_USE_SHAREABLE` (`0x123`) shows message 0, "Another program has the CDAUDIO device locked ... click
  CANCEL to play without music", and offers a retry (`0x4B8E7C`-`0x4B8E98`). Message 1 ("There is a problem with your
  CDAUDIO device") is never used.

### F8. Movies use the string interface

The movie player uses the MCI device type `avivideo` with the alias `mov`. Its strings are at `0x4E3770`-`0x4E38D4`:
`open %s alias mov style child parent %d`, `setaudio mov volume to %i`, `play mov window notify`, `status mov mode`,
and so on. It also has an ActiveMovie path with its own error texts. In x97n each of its 27 MCI calls is
`call 0xE13100` followed by two NOPs, the size of the original `call cs:[0xC90618]`. The mod's code there forwards the
four arguments to `mciSendStringA` and appends the command and the result to `TM2MCI.LOG`. The movie entry
`0x4BA15C` is also hooked (`jmp 0xE13300`). So `mciSendStringA` is never used for music.

```
004b9bf8  push 0x4e3770                  ; "open avivideo"
004b9bfd  call 0xe13100                  ; the mod's logger
00e13110  call dword ptr [0xc90618]      ; mciSendStringA
00e1312f  push 0xe131d0                  ; "TM2MCI.LOG"
```

### F9. DirectSound set-up

```
004b9502  push 0
004b9504  call 0x4d18e4                  ; DirectSoundCreate(NULL, &obj, NULL)
004b9517  push 2                         ; DSSCL_PRIORITY
004b9522  call dword ptr [ebx + 0x18]    ; SetCooperativeLevel
004b954b  mov ebp, 0xc1                  ; PRIMARYBUFFER | CTRLPAN | CTRLVOLUME
004b9574  call dword ptr [ebx + 0xc]     ; CreateSoundBuffer
004b95a4  mov eax, 0x2b11                ; 11025 Hz
004b95be  mov edi, 0xac44                ; 44100 bytes/s = 11025 x 4 (16 bits, stereo)
004b95e6  call dword ptr [eax + 0x38]    ; SetFormat
004b95ff  push 1                         ; DSBPLAY_LOOPING
004b9608  call dword ptr [edx + 0x30]    ; Play on the primary buffer
```

The object is `0xC850EC`, with a destructor record `{3, 0x4B93CC, 0xC850EC}` at `0x4E62BC`. `0x472EC0` sets the
distance cut-off (F16) and jumps to `0x4B90D0`, which runs the set-up and then stores 3 in the sound level
`0xC850E0` whatever the result. Every sound call checks that level (`0x4B9150`). The message "DirectSound could not be
initialized. The game will continue without sound effects." (index 21) has no caller. The range `0x4B9780`-`0x4B9A44`
holds the wrappers for the `IDirectSound` calls (`DirectSoundCreate` `0x4B9780`, `SetCooperativeLevel` `0x4B9790`,
`CreateSoundBuffer` `0x4B97B0`, `DuplicateSoundBuffer` `0x4B990C`) and for each `IDirectSoundBuffer` method.
`SetPan` (`0x4B99F8`) negates the pan when the object's `+0x1C` flag (`0xC85108`) is set, so a swapped-stereo option
exists, but no original code sets it (only the constructor `0x4B93B4` clears it; the mod's WALL SOUND code reads it
at `0x12ACC8D`).

### F10. The sound bank `GRY\UA2C.GRY`

- **Where it is loaded.** At start-up (`0x477265`-`0x477284`), again in `0x473E60`, and after the movie wrappers
  (`0x47750E`, `0x475232`). The path comes from `0x499408` with folder slot 5: `"%s\%s"` from the seven 300-byte
  folder strings at `0xA39C68`. Slot 5 (`0xA3A244`) is filled from the installer's registry value `Sounds`
  (`0x499273`-`0x4992B1`), which picks one of two base folders. No other bank name exists in the exe. The PlayStation
  has two banks, `UACORE.VAB` from boot and one per arena (`src/vplus/mod_sounds.c:3`).
- **The loader (`0x4BB1F0`, with `0x4BB03C`, `0x4BAC7C`, `0x4BA95C` and `0x4BA4EC`) reads this layout:**

| Part | Layout |
|---|---|
| Header | `u32` magic `0x03067027`; `u32` programs, tone slots, voice slots, waves (the slot counts are memory sizes) |
| Each program (the program index is the sound code) | `u32` instances (the polyphony: the one tone is copied once per instance); a tone of 5 `u32`, the 5th being the voice count; then 8 `u32` per voice, stored at voice `+0`, `+4`, `+8`, `+0x10`, `+0x14`, `+0xC`, `+0x18`, `+0x1C` |
| Voice fields known | `+0` wave index; `+4` volume (0-127); `+0xC` loop flag (1 = `DSBPLAY_LOOPING`, `0x4BA65C`); `+0x10` semitones up (0-24; frequency = rate x 130.81 / table `0x4E86D0`[24 - n], a table of the notes C1 to C3); `+0x18` and `+0x1C` the low and high semitone offsets that a sound's pitch value (0-99) moves between (`+0x20` = their difference, computed at `0x4BAA1D`; used by `0x4BA890`) |
| Gap | 1 byte, skipped with `lseek(fd, 1, SEEK_CUR)` (`0x4BB4EB`) |
| Each wave | A 0x1C-byte header with the `PCMWAVEFORMAT` at `+4` (channels `+6`, rate `+8`, bytes/s `+0xC`, block align `+0x10`, bits `+0x12`) and the data size at `+0x18`; then the data |

```
004bb251  cmp dword ptr [esp + 0x238], 0x3067027   ; magic
004bb4f1  mov eax, 0x2625a0              ; one fixed 2,500,000-byte buffer ...
004bb530  sub ebx, ecx                   ; ... read with (file size - position): no check
004bb54b  mov dword ptr [esp + eax], ebp            ; wave header pointers: [esp] ...
004bb554  mov dword ptr [esp + eax + 0x118], ebp    ; ... and data pointers: 70 entries each
004bb5f7  call 0x4b990c                  ; DuplicateSoundBuffer when a voice reuses a wave
004ba532  push 0xea                      ; else CreateSoundBuffer: STATIC | LOCSOFTWARE | CTRLFREQUENCY | CTRLPAN | CTRLVOLUME
```

- **Limits for any rebuilt bank.** At most 70 waves; a 71st overwrites the loader's own locals. At most `0x2625A0`
  bytes from the first wave header to the end of the file, because the read does not check the buffer size. Codes up
  to `0x42` are played (F11), so the bank has at least 67 programs. Each voice gets a DirectSound buffer, and the
  wave data is freed after loading. `audio_grydump.py` describes a bank in this layout. It was written from the
  loader and has not been run on a real file.

### F11. The sound API is the PlayStation's

```
0046f8b0  push esi ; push edi
0046f8b2  mov esi, eax                   ; code
0046f8b4  push 0                         ; third stack argument: pitch 0
0046f8b6  mov eax, dword ptr [0x626010]  ; the sound manager
0046f8bb  push -1                        ; instance: any
0046f8bd  mov edi, dword ptr [eax + 0x1c]
0046f8c0  push ecx                       ; volume (0-99)
0046f8c1  mov ecx, ebx                   ; pan
0046f8c3  mov ebx, edx                   ; distance ("port")
0046f8c5  mov edx, esi
0046f8c7  call dword ptr [edi]           ; vtable 0x4E5700 slot 0: 0x472ED0
```

- **Same names, same order.** The C functions in `0x46F840`-`0x46F968` take the PlayStation's arguments in the
  PlayStation's order: Watcom's `EAX`, `EDX`, `EBX`, `ECX` stand for MIPS `a0`-`a3`. `soundPlay(code, port, pan,
  volume)` is `0x46F8B0`; `0x46F8CC` adds an instance id. `soundStartPlayerLoop(type, vol, pan, level, side)` is
  `0x46F840` (one stack argument, the side), and `soundStopPlayerLoop(type, side)` is `0x46F860`. The instance loops
  `0x46F878`/`0x46F898` match OpenTM2's calls to `800D32BC`/`800D3304` with instance 20 + side
  (`src/vplus/four.c:332-353`).
- **A PS1 call found with the same arguments.** OpenTM2 calls `soundPlay(0x18, 0, 0, 99)`
  (`src/vplus/fixes.c:5033`). The PC plays code `0x18` with distance 0, pan 0 and volume `0x63` at
  `0x45EEFC`-`0x45EF33`, in an inlined call that passes an instance counter (`[0x4E7554]`, incremented each time)
  instead of -1. It then calls `0x47314C` (update) and vtable slot 1 (flush, an empty function on the PC). OpenTM2
  follows some other calls with `soundUpdate` and `soundFlush` the same way, for example `soundPlay(27, 0, 0, 99)` and
  `soundPlay(29, 0, 0, 99)` (`src/ui/options.c:10877-10879,15782`), but not the call at `fixes.c:5033`.
- **The PS1's "port" argument is a distance.** OpenTM2 scales it by 2/3 or 3/2 when it swaps the screams. On the PC
  it feeds the distance attenuation (F16).
- **Codes are program numbers.** The request routine `0x4BB9C4` takes `program = manager[+4] + code * 12` and queues a
  request in `0xC85124` with flags `0x1D` (start, volume, pan, pitch). OpenTM2 calls PlayStation sounds by program
  ("program 0x1B" is sound 27, `src/vplus/fixes.c:37-38`). `audio_callargs.py` finds 175 `soundPlay` calls with codes
  1-`0x42`. Requests are never changed after the start: the update setters `0x4BBD80`-`0x4BBDB8` have no callers.
  `soundUpdate` (`0x4BC4E4`) runs the queue.

### F12. The death screams

```
0045a524  cmp eax, 0x60                  ; car type (Grasshopper)
0045a529  cmp eax, 0x30                  ; Outlaw 2
0045a52e  cmp eax, 0xa0                  ; Twister
0045a541  call 0x46f988                  ; listener distance
0045a548  mov eax, 0x1a                  ; sound 26, the female scream
0045a54d  shr edx, 1                     ;   at distance / 2
0045a556  mov ecx, 3
0045a564  div ecx                        ; others: distance / 3
0045a566  mov ecx, 0x63                  ;   volume 99
0045a56d  mov eax, 0x19                  ;   sound 25, the male scream
0045a572  call 0x46f8b0                  ; soundPlay
```

The codes and the distance divisors are OpenTM2's for `carDestroyed` (`src/vplus/fixes.c:634-647`). The male volume
differs: 99 here against OpenTM2's 47. OpenTM2's modding guide names the cars that get the female scream:
Grasshopper, Outlaw 2 and Twister (`docs/MODDING.md:192-194`). Those are exactly the PC's type codes `0x60`, `0x30`
and `0xA0`, a further independent match. Three more calls play `0x19` at volume 50 and double distance
(`0x471EC7`, `0x472190`, `0x472466`). For code `0x19` at a volume other than 99, the play routine `0x472ED0` swaps in
volume 75 and pitch 99 (`0x472F43`-`0x472F55`). OpenTM2 says the pedestrians use the male scream's sample
(`docs/MODDING.md:192-194`); these three calls are probably theirs (not traced).

### F13. Special-weapon sounds and Mr. Slam's lift (57)

OpenTM2 gives the PlayStation's special-weapon sound for each car type, as the game plays it for a player:
`special_sounds[type >> 4]` = `0, 0x3D, 0x25, 0x27, 0x29, 0x2B, 0x2D, 0x2F, 0x31, 0x33, 0x35, 0x37, 0x39, 0x3B, 13,
0`. It adds that Hammerhead's comes from the crash code and Mr. Slam's from the arm code (`src/vplus/fixes.c:1115-1123`,
indexed at `:1171`). In the PC's special-fire function `0x4401FC`, most cars' cases end by playing one code: at
distance 0 and volume 99 for your own car, positionally for the others (through one call or two). The car tree at
`0x440621` (pilot 03) gives each car's case:

| Car (type) | Case (tree at `0x440621`) | Sound calls | PC code | OpenTM2's PS1 code | `2 * (type >> 4) + 33` |
|---|---|---|---|---|---|
| Sweet Tooth (`0x10`) | `0x4406DE` | `0x4407B9`, `0x440805` | `0x3D` (61) | `0x3D` | 35: no |
| Hammerhead (`0x20`) | `0x440817` (plays nothing) | `0x41A456`, in another routine (below) | `0x25` (37) | `0x25` (the crush) | 37 |
| Outlaw 2 (`0x30`) | `0x440820` | `0x440D0D` | `0x27` (39) | `0x27` | 39 |
| Warthog (`0x40`) | `0x440D49` | `0x440F60`, `0x440FAB` | `0x29` (41) | `0x29` | 41 |
| Mr. Grimm (`0x50`) | `0x440FBD` | `0x4410BD`, `0x441108` | `0x2B` (43) | `0x2B` | 43 |
| Grasshopper (`0x60`) | `0x44111A` | `0x441855`, `0x4418A0` | `0x2D` (45) | `0x2D` | 45 |
| Thumper (`0x70`) | `0x4418B2` | `0x4419E4` | `0x2F` (47) | `0x2F` | 47 |
| Spectre (`0x80`) | `0x441A05` | `0x441B0A`, `0x441B55` | `0x31` (49) | `0x31` | 49 |
| Roadkill (`0x90`) | `0x441B67` | `0x441C74`, `0x441CBF` | `0x33` (51) | `0x33` | 51 |
| Twister (`0xA0`) | `0x441CD1` | `0x441DC5` | `0x35` (53) | `0x35` | 53 |
| Axel (`0xB0`) | `0x441E1D` | `0x442149`, `0x442194` | `0x37` (55) | `0x37` | 55 |
| Mr. Slam (`0xC0`) | `0x4421A6` (arms the claw) | `0x430CA8`, `0x431770` | `0x39` (57) | `0x39` (the arm) | 57 |
| Shadow (`0xD0`) | `0x442226` | `0x4423AA`, `0x4423F5` | `0x3B` (59) | `0x3B` | 59 |
| Minion (`0xE0`) | `0x442407` | `0x44263E`, `0x4426AC` | `0x0D` (13) | 13 | 61: no |
| Dark Tooth (`0xF0`) | none (the tree's default) | none | none | 0 (none) | |

- **All 14 codes match OpenTM2's table**, including the two that break the arithmetic rule. The rule
  `2 * (type >> 4) + 33` holds for the twelve cars from Hammerhead to Shadow. Sweet Tooth's `0x3D` is the rule's
  value for `0xE0`; with its engine `0x3C` (F14), Sweet Tooth has the rule's pair for `0xE0`, as if it came after
  Shadow in the bank. Minion plays `0x0D`.
- **Where Hammerhead's sound is played.** Its fire case only does `inc word ptr [ecx + 0xe]` (`0x440817`). Its `0x25`
  is played by a routine that tests the car type (`cmp eax, 0x20` at `0x41A3F4`, call at `0x41A456`; three more
  `0x25` calls at `0x41C8AE`, `0x41E3D8` and `0x42235C`). That fits OpenTM2's note that the PlayStation plays it from
  the crash code (`car_crash.c`, `src/vplus/fixes.c:1118`); the PC routine itself was not traced further. OpenTM2
  also says Thumper's comes from `weaponFlameStart`. On the PC, Thumper's call (`0x4419E4`) lies inside its fire
  case; whether that is an inlined flame start was not checked.
- **A second copy** of the whole set, in the same order, is at `0x44499D`-`0x44689B` (Sweet Tooth's `0x3D` first,
  Minion's `0x0D` last).
- **Mr. Slam.** OpenTM2 says "Mr. Slam's lift (sound 57): weaponSlamSwingUpdate starts it each frame the claw closes"
  (`src/vplus/fixes.c:620`). On the PC, Mr. Slam's fire case writes a state block: `+0` and `+1` and `+3` set, `+2`
  and `+7` cleared (`0x4421C3`-`0x442203`). The car update tests the same bytes before it calls `0x430BB4`
  (`0x4164E7`-`0x4164F9`), and `0x430BB4` plays code `0x39`. Independent matches: the number 57, OpenTM2's
  per-car table (where Mr. Slam's sound is the arm's), the arithmetic rule, and the state block.

```
00430c63  mov ecx, 0x63                  ; own car: volume 99 ...
00430c68  mov eax, 0x39                  ; ... sound 57
00430c6d  xor edx, edx                   ; ... distance 0
00430ca3  mov eax, 0x39                  ; others: positional
00430ca8  call 0x46f8b0                  ; soundPlay
```

### F14. Engine sounds

```
0045b787  mov eax, dword ptr [esp + 0x10]
0045b78b  mov eax, dword ptr [eax + 8]   ; speed (16.16)
0045b791  cdq ; xor eax, edx ; sub eax, edx    ; |speed|
0045b7a5  shl edx, 2                     ; x 100
0045b7a8  mov ebx, dword ptr [ecx + 0xb4]     ; stats block +0xB4
0045b7b3  idiv ebx
0045b7de  call 0x46f830                  ; min(value, 99)
0045b7e3  mov ecx, eax                   ; into the volume slot
0045b7ec  cmp si, 0x70                   ; car type tree: 0x10 -> 0x3c, 0x20 -> 0x24,
...                                      ;   0x30 -> 0x26 ... 0xd0 -> 0x3a, 0xe0 -> 0x41
0045b93a  call 0x46f8b0                  ; soundPlay(engine code, distance, pan, pitch)
```

- **The routine.** `0x45B5F0` is the per-car sound routine (called from `0x4588F9` and `0x459264`; human or computer
  car by `BL`). For a human it uses the stats block at car `+0x138`, as pilot 01 found.
- **The codes.** Engine code = `2 * (type >> 4) + 32`, one below the special, from Hammerhead `0x24` to Shadow
  `0x3A`. Sweet Tooth uses `0x3C`, one below its special `0x3D` (F13): both are the rule's values for type `0xE0`.
  Minion uses `0x41`, and Dark Tooth (`0xF0`) has none (-1).
- **Pitch, not volume.** The play routine `0x472ED0` treats exactly these codes (`0x24`-`0x3C` even, and `0x41`) in a
  special way: volume 99, with the caller's "volume" passed on as the pitch (`0x472EEA`-`0x472F3C`). The pitch is
  applied when the sound starts (request flag `0x10`, `0x4BA890`); no running sound is changed (F11).
- **What is not traced.** How often the engine is restarted to follow the revs. OpenTM2's engine for the PlayStation
  is a looping sample whose pitch follows the revs (`src/vplus/mod_sounds.c:6-10`), but OpenTM2 gives no engine code
  numbers, so the PS1 link is only the behaviour (medium).
- **Other sounds in the same routine.** Codes 1 and 7 on event flags, `0x15` while a human's flag `+0xE` is set, and
  `0x20` on flags `+0x1A`/`+0x22`.

### F15. The player loops

`0x472F8C` (behind `soundStartPlayerLoop`) reads the side from its second stack argument (`0x472F92`).

- **Side 0.** For types 9, 0 and `0x20` it first sets a flag byte through a setter: `0x46FC78` (byte `0x621186`),
  `0x46FC68` (`0x621184`) and `0x46FC58` (`0x621182`). Then it plays the type itself as the code, through the
  positional play `0x4B9168`.
- **Any other side.** Only type 9 plays: it sets `0x621188` (`0x46FC88`) and plays code `0x11`. Types 0 and `0x20`
  return silently (`0x472FF1`-`0x472FF4`).

```
00472f92  mov ebp, dword ptr [esp + 0x20]   ; the side
00472fa5  test ebp, ebp
00472fa7  je 0x472fcf                    ; side 0
00472fcf  cmp edx, 9                     ; side 0: type 9 -> 0x46FC78, 0 -> 0x46FC68, 0x20 -> 0x46FC58
00472fe1  push 0xd                       ;   then play the type itself
00472ff1  cmp edx, 9                     ; other sides: type 9 only
00472ff4  jne 0x473040                   ;   types 0 and 0x20: return
00473019  call 0x46fc88                  ;   flag byte 0x621188
00473022  mov edi, 0x11                  ;   code 0x11
0047303b  call 0x4b9168                  ; positional play
```

Each type was placed by its callers:

- **Type 9: the machine guns.** It is started inside the gun-fire function pilot 03 found (`0x443C9C`): at full volume
  for player 1, positional otherwise (`0x443D6D`-`0x443DA0`), plus an instance loop (`0x443DD8`). It is stopped at
  `0x43F4E2`-`0x43F51D`, `0x44DFDD`, `0x4597D8`, `0x459EAF` and `0x45A581`.
- **Type 0: the turbo.** It is started in `0x4168E4`, which counts a word at `+0x32` down while boosting
  (`0x416FB8`, `0x416FE5`), and stopped at `0x4170A9`-`0x41714D`.
- **Code `0x20` (32): the burn loop.** No caller starts type `0x20` as a player loop. Code `0x20` is a plain
  `soundPlay` in the per-car routine (F14): played at `0x45B773` while flag `+0x1A` or `+0x22` is set and `+0xE` is
  clear, and stopped at `0x45B782` otherwise. OpenTM2 names PlayStation loops 0 and 32 "a player's own turbo loops (0,
  and 32: its exhaust's flame, the burn / lava loop)" (`src/vplus/four.c:336`). The player-loop routine still singles
  out type `0x20`, which fits. The names "turbo" and "burn loop" rest on matching OpenTM2's numbers 0 and 32
  (medium).

### F16. Distance, pan and the volume curves

```
00472ec0  mov dword ptr [0xc85040], 0x8ca     ; distance cut-off 2250, then DirectSound set-up
004b9192  mov eax, edx ; shl eax, 7 ; sub eax, edx   ; volume x 127
004b919b  mov ecx, 0x63 ; idiv ecx       ; / 99
004b91a8  sub edx, dword ptr [esp + 0x1c]     ; (2250 - d) ...
004b91b7  idiv ecx                       ; ... / 2250: linear fall-off to silence
004b920a  call 0x4c9eca                  ; asin(x / d)
004b920f  fmul qword ptr [0x4e3700]      ; x 255
004b9215  fmul qword ptr [0x4e3708]      ; x 1/pi: pan -127..127 (x / 5 if |x| > d)
```

- **The listener.** `0x4B8010` turns an object's position into the camera's frame (camera `0x494E64`, matrix
  `0x494E84`, multiply `0x48CB80`), scales it by `0xC85034` and clamps it. The lateral offset goes to `0xC85058`
  (view 2: `0xC8505C`) and an integer square-root distance to `0xC8500C`. With two views it keeps the nearer one.
  `0x46F988` and `0x46F990` read the distance and the offset for the callers. (`0xC85000`-`0xC85008` belong to the
  renderer; pilots 05 and 07 call `0xC85008` the Direct3D flag.)
- **The curves.** The voice volume is `2000 x ln(v / 127)` hundredths of a decibel, with `ln` the natural log
  (`0x4C9F14`: `fldln2; fyl2x`), capped at 0 and floored at -10000. That is steeper than amplitude: half volume is
  -13.9 dB. Pan is piecewise linear: `|p|` up to 64 gives `15.625 x p`, up to 96 gives `31.25 x p - 1000`, above
  that `250 x p - 22000`, clamped to +-10000 (`0x4BA76C`, constants at `0x4E38F4`-`0x4E392C`).
- **Where the volume curve runs.** The live code is inline in `0x4BBAF8`, in its flag-4 (volume) branch
  (`0x4BBB2C`-`0x4BBC27`, constants 1/127, 2000 and -10000 at `0x4E396C`-`0x4E397C`). `soundUpdate`'s queue walk calls
  `0x4BBAF8` for each request (`0x4BC0FD`). The branch takes v from the request's volume and each voice's volume (`+4`)
  and calls the `SetVolume` wrapper `0x4B99B4`. The same curve also sits in `0x4BA68C`, `0x4BAAF8` and `0x4BB804`, but
  no call, jump or pointer reaches those three, so a hook placed there would do nothing.

### F17. The audio dialog and the Windows mixer

The audio options dialog loads `shelldb3\audio_bg.pcx` and uses trackbar controls (`msctls_trackbar32`).

- **It drives the Windows mixer, not the game.** `0x489340` sets three mixer lines: speakers (component type 4), CD
  audio (`0x1005`) and wave out (`0x1008`) (`0x486C56`-`0x486C8A`). Other routines read and set volume
  (`0x50030001`), bass (`0x50030002`) and treble (`0x50030003`) controls through `mixerGetLineInfoA`,
  `mixerGetLineControlsA` and `mixerSetControlDetails`.
- **Registry.** It reads `SoundCardID` (the mixer device), `UserVolume` and `GameVolume` (strings at
  `0x4E2CF8`-`0x4E2D26`, used at `0x486899`-`0x486BA0`). The names suggest that the user's own mixer settings are
  saved and the game's are applied during play; that was not traced.
- **The preview.** On opening, the dialog stops sound 27 and plays CD track 5 so the sliders can be heard
  (`0x486F4F`-`0x486F61`). On closing, it pauses the CD and restarts sound 27 (`0x4877BB`-`0x4877CD`).

### F18. Audio code the TM2 PC mod already has

- **A guard in `soundStop`.** `0x4B9240` now goes to `0xE10800`/`0xE10820`, which test the program pointer from
  `0x4BB738` before they continue to the original stop routines `0x4BAFDC`/`0x4BAF9C`. `0x4BB738` returns NULL when
  the code is beyond the loaded bank, for example with no bank loaded. A NULL guard is what the code adds; the crash
  it prevents is inferred.

```
004b9245  call 0x4bb738                  ; program record or NULL
004b924a  jmp 0xe10800                   ; mod: test eax, eax / je ret / jmp 0x4bafdc
```

- **WALL SOUND, a WAV file through DirectSound.** `0x12AC800` builds `LEVELDB\DISH.WAV` with the game's path builder
  `0x499408` (folder 2). It takes the file size (`0x2C` bytes to 16 MB), allocates with `VirtualAlloc`, checks
  `RIFF`/`WAVE`, and creates a secondary buffer through the game's `IDirectSound` (`call [eax+0xC]` on the object
  read from `0xC850EC`). It then fills it with `Lock`/`Unlock`. `0x12AC10E` plays it looping
  (`SetCurrentPosition`, then `Play` with flag 1) and follows `GetCurrentPosition`. The buffer is `0x129FC24`, and it
  is released at match end: `0x475E46` -> `0x12AC400` -> `0x12AC440`. The option strings are `WALL SOUND` and
  `WallSoundOff`. This is the pattern every file-based audio feature below needs.
- **The MCI log.** It covers the 27 movie calls (F8), and `0x4774A9` calls `0xE13373` before the intro movie.
- **The movie wrapper `0x4751DC`.** It no longer shuts DirectSound down and starts it again. Its two calls are now five
  NOPs each, after `mov eax, 0xc850ec`:

```
004751ee  mov eax, 0xc850ec
004751f8  nop (x5)                       ; was: call 0x4b9674 (DirectSound shut-down), as at 0x4774C9
00475215  mov eax, 0xc850ec
0047521f  nop (x5)                       ; was: call 0x4b94f4 (DirectSound set-up), as at 0x4774F1
00475232  call 0x4b9140                  ; the bank is still reloaded
```

The unpatched twin sequence at `0x4774BF`-`0x47750E` shows the original calls.

## Not found / open

- **No per-arena sound bank.** Searched: strings (`.GRY`, `.VAB`, `.WAV`, `SND`, `SFX`, `Sounds`), every caller of
  the bank loader (`0x4B9140`; all four load `GRY\UA2C.GRY`), and the resources (bitmaps, two dialogs, an icon, the
  version, and one custom resource: type id 121, a single named entry of 6,911 bytes that is not RIFF; no WAVE). The
  PC seems to merge the PlayStation's core and arena banks into one file. That is an inference; check it with
  `audio_grydump.py` on a real bank.
- **No track table.** The per-level choice is the compare chain in F3; no array of track numbers was found.
- **No way to change a running sound.** The request setters for volume, pan and pitch (`0x4BBD80`-`0x4BBDB8`) have no
  callers. How often the engine sound is restarted, and so how smoothly its pitch follows the revs, was not traced.
- **Unresolved values.** Whether settings mode 0 (track 10) is used by anything besides the attract demo (F3, F4),
  and what sets the title menu's exit code 3; the roles of `UserVolume` and `GameVolume`; the stats-block field
  `+0xB4` (the engine divisor); the GRY voice fields `+8` and `+0x14` and the first four tone fields.
- **Not run on real files.** `audio_grydump.py` has not met a real bank, and no PC CD's track list was read.
- **Not traced.** Code `0x1C` (28, the PlayStation's cursor sound) is played at `0x474FDD` and `0x47511B`; codes 1,
  3, 7, `0x15` and `0x18`/`0x3F` (with HUD messages) have no proven meaning. The PlayStation's distance cut-off is not
  given by OpenTM2, so 2250 has nothing to compare with.
- **The origin of the patches.** Whether the no-CD change (F7) and the movie NOPs (F18) come from the TM2 PC mod or
  from an earlier patch needs a stock exe.

## What this means for the roadmap

Audio was a blank area. Its whole path is now located: the CD class and the music object, `roundStartMusic`, the
volume variables, the C sound API, the bank format and its limits, the per-car codes, and the mod's own audio pieces.
That gives each OpenTM2 audio feature the TM2 PC mod lacks a concrete hook:

| Feature (OpenTM2) | How the TM2 PC mod could add it | Rating |
|---|---|---|
| Music from files instead of CD tracks (`src/music/music.c`, `src/runtime/cd_audio.c`) | **Route A, a separate `winmm` wrapper DLL.** It answers the CD-audio MCI commands the exe uses (F1: open `cdaudio`, which x97n's `'.'` drive letter already selects; set TMSF and the door; status tracks, mode and media; play from/to; pause; stop; seek; close) by playing files. It passes the movie strings (F8) through, and handles the CD aux device's volume. No exe change is needed. The audio dialog's CD mixer line would not control it unless emulated | practical |
| (the same) | **Route B, hooks in the exe.** Redirect the music object's play, pause and resume slots (vtable `0x4E62AC`, or `0x4B92E0`/`0x4B931C`/`0x4B9334`), the CD volume (`0x4B8F48`) and the end callback (F5) to a streaming DirectSound buffer. WALL SOUND's buffer code (F18) is the starting point; it needs streaming instead of one static buffer, and a decoder beyond WAV for OGG or MP3 | practical (more work) |
| Per-track choices (file, random, in order; next and previous song; the Dark Tooth row) | Route B sees every track start as `play(track)` with the CD track number (F3-F5), so OpenTM2's per-track settings map onto tracks 2-11 one to one | practical once route B exists |
| Separate music volume | Write the music volume `0x4E7CC0` (0-100) and apply it with `0x4B8F48`, as every track start already does (F6); the setter `0x46F9D4` is unused | practical |
| Separate effects volume | Scale the volume in the live per-voice code: the flag-4 branch of `0x4BBAF8` (`0x4BBB2C`-`0x4BBC27`), which `soundUpdate` runs for every request (F16), so when each sound starts (F11). Not `0x4BA68C`: it holds the same curve, but nothing calls it. Or call the unused primary-buffer setter `0x4B9A90` (its effect depends on the sound driver) | practical |
| A sound pack (replace any sound for every car) | Rebuild `UA2C.GRY` with new waves within 70 waves and 2,500,000 bytes (F10); or hook the buffer creation `0x4BA4EC` to load a WAV file per wave index, as WALL SOUND does | practical |
| Better sound quality | Raise the primary format from 11025 Hz (`0x4B95A4`: `0x2B11`; `0x4B95BE`: `0xAC44`) to 22050 or 44100 Hz. It helps only if the bank's waves have a higher rate | practical (check in game) |
| Per-character sounds (`engine.wav`, `special.wav`, `scream.wav`; `src/vplus/mod_sounds.c`, `docs/MODDING.md:37-48,169-170`) | Sounds are chosen by car type: the engine `2t + 32` and the special `2t + 33` for Hammerhead to Shadow, with Sweet Tooth, Minion and Dark Tooth apart (F13, F14; the specials equal OpenTM2's per-type table), and the scream by type (F12). A mod character needs either a remap at each place that plays them (the engine tree `0x45B7EC`, the fire switch `0x4401FC` and its copy, Hammerhead's and Mr. Slam's own routines, the scream at `0x45A51D`) to new program numbers (bank room: the 70-wave limit), or a mod hook that swaps in its own buffer when that car plays. It ties in with the new car slots (roadmap items D9 and F6; see pilot [06](06-car-slots-and-car-files.md)) | hard |
| The highlighted car's special sound in car select (`src/vplus/fixes.c:1115-1123,1171-1179`) | Play the car's special code from F13's table with `soundPlay(code, 0, 0, 99)`, then update and flush, as the title starts sound 27 (F4). The bank is loaded at start-up (F10), so the codes are ready in the menus. It needs a hook where the car-select highlight changes | practical |
| Music for a mod level 9 | The mod already hooks level 9's stem and name cases (`0x4745B6`, `0x474BE3`). By the rule it would get track 10, Dark Tooth's (F3); a mod arena needs a choice in `0x473F60` | practical |

## Next steps

- [ ] Run `audio_grydump.py --waves` on the owner's `GRY\UA2C.GRY`, on the owner's PC, without committing the file.
      Check the magic, at least 67 programs, at most 70 waves, the wave rates, and that the layout ends exactly at the
      file's end.
- [ ] In game, read only: `[0x626014] + 4` (the current CD track). Expect 11 on the title, level + 1 on arenas 1-8,
      and 8, 2 and 6 on levels 10, 11 and 12. In the Dark Tooth fight expect 11, then 10 after the first song ends,
      with `0x621181` = 1. Leave the title alone until the attract demo starts: expect the mode byte `0x624EA8` = 0
      and track 10 (F3, F4).
- [ ] In game, read only: `0xC850D4` (CD opened) and `0xC850BC` (MCI device id), with and without a TM2 disc in the
      default CD drive; `0xC850E0` (expect 3), `0xC85040` (expect 2250), `0x4E7CC0` (expect 127) and `0xC85098` (the
      CD volume).
- [ ] After a movie plays, read the mod's `TM2MCI.LOG` (the movie MCI strings and their results).
- [ ] Compare the five CD search loops (F7) and the movie wrapper `0x4751DC` (F18) with a stock 1997 exe.
- [ ] Prototype music from files, route A or B, starting with WAV and looping; keep the Dark Tooth alternation.
- [ ] Add DEBUG rows for MUSIC VOLUME (write `0x4E7CC0`, apply with `0x4B8F48`) and EFFECTS VOLUME (a factor in the
      live voice-volume code, the flag-4 branch of `0x4BBAF8` at `0x4BBB2C`-`0x4BBC27`; not in `0x4BA68C`, which nothing
      calls).
- [ ] Try the primary format at 22050 Hz and 44100 Hz (`0x4B95A4`, `0x4B95BE`), and listen.
- [ ] Record F1-F6 and F10-F16 in the README's address map (the session lead merges results).
