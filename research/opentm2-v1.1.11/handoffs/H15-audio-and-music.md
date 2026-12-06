# H15: Audio: music without the CD, sound options and sound replacement

Status: open | Created: 2026-12-06 | Source: OpenTM2 v1.1.11 evaluation
Roadmap links: feature gaps (audio): FEATURE_GAPS section 1.5 and rank 5; not on the owner's roadmap (an offer,
QUESTIONS E1) | Effort: 8-14 h to confirm, design and plan the tests; prototypes add 15-40 h | Needs: the audio pilot
(rosetta/09); the owner's go-ahead (QUESTIONS E1); the owner's Windows PC with the owner's own game files and CD

## Goal

The owner has recorded no audio feature or wish, so this is an offer. Audio is not a blank area in the exe, though: the
x97n exe already has a WAV player with its own DirectSound buffer (the WALL SOUND option), an MCI log, a guard in
`soundStop` and a patch around movies ([pilot 09](../rosetta/09-audio-and-music.md) F18). Turn the audio pilot into a
design the owner can say yes or no to:

1. **How music and sound work in the PC exe now,** confirmed in game.
2. **Music from files instead of CD tracks:** patching the exe's calls versus a separate `winmm` wrapper DLL, compared
   neutrally, with the owner choosing.
3. **Separate music and effects volumes.**
4. **Sound replacement:** a sound pack for every car, and sounds for single cars, such as the mod's added cars.
5. **A scripted-kit test plan.**
6. **The legal hygiene:** the game's music and sounds are copyrighted, so no rips are ever committed or shipped; the
   owner uses files from their own copy.

Terms used below:

- **MCI** is the Windows multimedia command interface (in `winmm.dll`); the exe plays CD audio tracks through it.
- **A `winmm` wrapper DLL** is a file named `winmm.dll` placed next to the exe. Windows loads it instead of the system
  copy; it handles some calls itself (here, the CD commands) and passes every other call to the real system DLL.
- **DirectSound** is the 1997 sound API the exe uses for effects. Its **primary buffer** sets the output format.
- **A sound bank** is the file that holds the game's effect samples (`GRY\UA2C.GRY`).

## Why this matters (what OpenTM2 gives us)

- **No CD, no music.** In the x97n exe the game folder stands in for the CD drive, so the CD class opens the default
  `cdaudio` device. Without an audio disc in the default drive, playing fails without an error and the game stays
  silent ([pilot 09](../rosetta/09-audio-and-music.md) F7). Many PCs today have no CD drive.
- **The whole audio path is located** (pilot 09):
  - **music:** one CD class makes all 25 `mciSendCommandA` calls (object `0xC850BC`; F1). The music object's vtable
    `0x4E62AC` has play `0x4B92E0`, pause `0x4B931C` and resume `0x4B9334` (F2). The track rule `0x473F60` plays
    track level + 1, tracks 8, 2 and 6 on the secret arenas, and track 10 in the attract demo (F3); the title screen
    plays track 11 (F4). The Dark Tooth fight alternates tracks 11 and 10 through an end-of-track callback `0x46FCC0`
    (flag `0x621181`; F5);
  - **volumes:** the CD volume `0xC85098` goes to `auxSetVolume` through `0x4B8F48`; the music volume `0x4E7CC0`
    (127) and the effects volume `0xC8508C` have setters that nothing calls (F6); the audio dialog drives the Windows
    mixer instead (F17);
  - **effects:** DirectSound object `0xC850EC`, primary buffer 11025 Hz, 16-bit stereo (F9); one bank `GRY\UA2C.GRY`
    of at most 70 waves and 2,500,000 bytes (F10); `soundPlay(code, distance, pan, volume)` at `0x46F8B0` (F11); per
    car, the engine sound `2 x (type >> 4) + 32` and the special-weapon sound `+ 33`, with Sweet Tooth, Minion and
    Dark Tooth apart (F13, F14); death screams by car type (F12).
- **The mod already has audio code to build on** (pilot 09 F18): WALL SOUND reads a WAV file and plays it looping
  through its own buffer on the game's DirectSound object (`0x12AC800`); an MCI log (`0xE13100`, `TM2MCI.LOG`); a NULL
  guard in `soundStop` (`0xE10800`); a patch around movies.
- **OpenTM2 has a proven design for music from files** (`src/music/music.c`, `src/runtime/cd_audio.c`): 19 slots, each
  set to the disc track, a file, a random file or a folder in order (`src/music/music.c:1-23`, `:40-72`); WAV, MP3,
  FLAC and Ogg Vorbis; loudness levelling (`:497-535`); fades; separate music, effects and video volumes
  (`src/runtime/cd_audio.c:450-536`); and per-character sounds (`src/vplus/mod_sounds.c:1-15`). The decoders are
  free to reuse with their notices: `dr_mp3` and `dr_flac` are public domain or MIT-0, `stb_vorbis` public domain or
  MIT; `music.c` is MIT.

## Inputs to read first

1. [Pilot 09](../rosetta/09-audio-and-music.md), all of it: findings F1-F18, "Not found / open", the roadmap table and
   the next steps.
2. [Subsystem 06](../subsystems/06-audio-video-input.md): sections 2-3 (CD music, custom music), 5 (mod sounds),
   "Relevance to the TM2 PC mod" and the task checklist.
3. [FEATURE_GAPS.md](../FEATURE_GAPS.md): section 1.5, "Sound replacement packs" in section 3, and rank 5 in section 4.
4. [GAME_KNOWLEDGE.md](../GAME_KNOWLEDGE.md), section 10 (audio).
5. [ROADMAP_MAPPING.md](../ROADMAP_MAPPING.md), "Not on the roadmap: audio".
6. [Pilot 06](../rosetta/06-car-slots-and-car-files.md) F22, F23: the mod's added cars (car numbers 15-63 on a base car
   type), which share their base car's sounds today.
7. OpenTM2: `src/music/music.c:1-72`, `:218-287` (special rules: secret arenas, Dark Tooth), `:497-535` (levelling);
   `src/runtime/cd_audio.c:177-264` (a start, a resume, stopping the old song), `:321-334` (positions), `:450-536`
   (volumes); `src/music/decoders.c:25-90`; `src/vplus/mod_sounds.c:1-15`; `docs/MODDING.md:37-48`, `:169-170`,
   `:192-194` (per-character sound files and their limits).
8. [The rosetta tools](../rosetta/tools/README.md): `audio_iatcalls.py`, `audio_vcalls.py`, `audio_callargs.py` and
   `audio_grydump.py`.
9. QUESTIONS [E1](../QUESTIONS.md#e1-is-audio-or-music-work-wanted).

## Prerequisites and setup

- **The owner's go-ahead** on QUESTIONS E1. Without it, do only the static parts of Phase 1 and the written design.
- **The owner's Windows PC** with a test copy of the game, the owner's own game CD (to see the stock behaviour) and
  their own game files; the scripted kit (it reads memory, sends keys, and writes only documented DEBUG bytes); the
  test lock while the owner plays.
- **A copy of the x97n exe** for static work (this repository's x97n test-kit release), in a new empty folder, never
  committed. Python with `pefile` and `capstone`; run scripts with `python -I`.
- **For a route A prototype:** a C compiler that builds 32-bit Windows DLLs (the game is a 32-bit program), on the
  owner's PC or Session A's build PC.
- **Music files** stay on the owner's PC: the owner's own rips of their own game CD, or other music they own. Never in
  git, never in a kit.

## Checklist

### Phase 1: confirm how audio works now

- [ ] **Static: the import list.** List every import from `WINMM.dll` with its call count (`pefile`,
      `audio_iatcalls.py`). Expect the MCI calls, `aux*`, `mixer*` and `timeGetTime` (the DirectPlay session code calls
      it, [pilot 08](../rosetta/08-players-cars-and-match-rules.md) F14). This is the list a wrapper must forward.
- [ ] **Static: the CD contract.** Write down every MCI command and flag the CD class sends (pilot 09 F1): open by
      `"cdaudio"` or by drive letter; set the time format to tracks (TMSF) and the door state; status items 3, 4 and 5
      (number of tracks, mode, media present); play from track N to N + 1; pause; stop; seek; close. Add the monitor
      thread's rule: every 3000 ms it asks for the mode, replays a stopped track or calls the end callback, and resumes
      a paused one. Search for any position query (status item 2); pilot 09 found none.
- [ ] **In game (read-only): the track rule.** Read `[0x626014] + 4` (the current track): 11 on the title; level + 1 on
      arenas 1-8; 8, 2 and 6 on levels 10, 11 and 12; in the Dark Tooth fight 11, then 10 after the first song, with
      `0x621181` = 1; in the attract demo, track 10 with the mode byte `0x624EA8` = 0.
- [ ] **In game (read-only): the devices.** Read `0xC850D4` (CD opened) and `0xC850BC` (MCI device id) with and without
      a disc; `0xC850E0` (expect 3), `0xC85040` (2250), `0x4E7CC0` (127) and `0xC85098` (the CD volume).
- [ ] **The sound bank.** Run `audio_grydump.py --waves` on the owner's `GRY\UA2C.GRY`, on the owner's PC. Record only
      counts: programs, waves, sample rates, total bytes, and whether the layout ends exactly at the file's end. Commit
      no wave data.
- [ ] **Movies.** Play a movie and read the mod's `TM2MCI.LOG` (its MCI strings and results; pilot 09 F8).
- [ ] **Stock comparison.** Compare the five CD search loops (pilot 09 F7) and the movie wrapper `0x4751DC` (F18) with
      a stock 1997 exe, to settle whether those changes are the mod's.

### Phase 2: music from files, the design and the decision

- [ ] Write the neutral comparison of the two routes (below), add what Phase 1 found, and record the owner's choice.

| | Route A: a `winmm` wrapper DLL | Route B: hooks in the exe |
|---|---|---|
| Exe change | None | Hooks on the music object's play, pause and resume, the CD volume and the end callback |
| Where the code lives | A separate 32-bit DLL, written in C | The mod's code sections |
| Decoders (Ogg, MP3, FLAC) | Easy to link (`dr_mp3`, `dr_flac`, `stb_vorbis`) | WAV first; other formats are heavy in code caves |
| What it sees | The MCI commands and track numbers only | The game's own calls, with the level and the Dark Tooth flag |
| Sound quality | Plays through its own output, so files are not limited by the game's 11025 Hz primary buffer | Plays through the game's DirectSound, so the primary format limits it unless raised (F9) |
| Movies | Must pass the movie commands through untouched: movies use `mciSendStringA` with the `avivideo` device (F8) | Not affected |
| Volume | Must apply the CD volume the game sets with `auxSetVolume`, or offer its own | Direct: `0x4E7CC0` and `0x4B8F48` |
| ORIGINAL setting | Pass every call to the real `winmm.dll` | Hooks off |
| Testing | Can be tested outside the game, by replaying the logged MCI commands | In game only |
| Distribution | One more file in the kit: the mod's own code, so it fits H13's patch-based kits | Nothing extra |
| Risks | DLL search order (a DLL next to the exe is found first unless Windows lists the name as a KnownDLL: check on the target Windows versions); every import must be forwarded, and `timeGetTime` without delay, because the game's clock can fall back to it ([pilot 08](../rosetta/08-players-cars-and-match-rules.md) F9); security tools sometimes flag proxy DLLs; other wrapper DLLs in the same folder (dgVoodoo2, ReShade) | Code-cave size; thread safety with the game loop; streaming without gaps |
| Prior work | Open-source `winmm` wrappers that play Ogg files for old CD-audio games exist; check their licences before reusing any code | The mod's own WALL SOUND code |

- [ ] Write the track map (track to arena or screen, from pilot 09 F3) and the music folder's file names, with
      OpenTM2-style choices per track: the CD (ORIGINAL), a file, a random file, or a folder in order.
- [ ] Write the emulation rules:
  - when a file ends, report "stopped" (`MCI_MODE_STOP`), so that the game's monitor thread replays the track, or the
    Dark Tooth callback switches between tracks 11 and 10;
  - keep the position on pause, and resume from it;
  - on a new play, stop the old song at once (OpenTM2's rule, `src/runtime/cd_audio.c:219-232`);
  - OpenTM2's position rules (`:197-216`, `:321-334`) need a twin only if Phase 1 finds a position query.
- [ ] Keep every stock behaviour: title 11, arenas level + 1, secret arenas 8, 2 and 6, the Dark Tooth alternation, the
      audio dialog's preview of track 5 (F17), the attract demo's track 10.

### Phase 3: prototype music from files (owner's PC)

- [ ] **Route A:** a 32-bit `winmm.dll` next to the exe. It loads the system `winmm.dll` by its full path, forwards every
      import from Phase 1, and answers the CD commands with a file player (WAV first, then Ogg). It logs every MCI
      command and its answer to `results\winmm_cd.log`.
- [ ] **Or route B:** hooks on the music object (vtable `0x4E62AC`) and the CD volume (`0x4B8F48`), and a streaming
      buffer on the game's DirectSound object, starting from WALL SOUND's code (`0x12AC800`). WAV first.
- [ ] Either way, add the row MUSIC SOURCE = ORIGINAL (the CD, as today) or FILES, following the owner's rule that every
      change sits behind a row with an ORIGINAL setting.

### Phase 4: separate volumes

- [ ] **MUSIC VOLUME:** ORIGINAL (today: the Windows mixer's CD line, F17) or 0-100. Route B writes `0x4E7CC0` and
      applies it through `0x4B8F48`, as every track start already does (F6). Route A applies the volume to its own
      stream; `auxSetVolume` is a `winmm` export, so the wrapper sees the game's value.
- [ ] **EFFECTS VOLUME:** ORIGINAL or 0-100. Scale the volume in the live per-voice code: the flag-4 branch of
      `0x4BBAF8` (`0x4BBB2C`-`0x4BBC27`), which runs for every sound as it starts (F16). Not `0x4BA68C`, `0x4BAAF8`
      or `0x4BB804`: they hold the same curve, but nothing calls them. Include the WALL SOUND buffer.
- [ ] Use OpenTM2's square law so the steps sound even: gain = p x p x 32768 / 10000 (`src/runtime/cd_audio.c:461`);
      credit OpenTM2.

### Phase 5: sound replacement

- [ ] **A sound pack for every car.** Design a tool the player runs on their own `UA2C.GRY` and their own WAV files. It
      writes a new bank within the limits: at most 70 waves, and at most 2,500,000 bytes from the first wave header to
      the end of the file (F10). Alternative: a hook at the buffer creation `0x4BA4EC` that loads a WAV file per wave
      index, as WALL SOUND loads its file.
- [ ] **Sounds for single cars,** such as the mod's added cars. List every place that picks a sound by car type: the
      engine tree `0x45B7EC`, the special-weapon switch `0x4401FC` and its copy `0x44499D`-`0x44689B`, Hammerhead's
      sound at `0x41A456`, Mr. Slam's at `0x430BB4` and `0x4316B4`, the screams at `0x45A51D` (F12-F14). Design a remap
      to new sound codes added to the bank (within the 70-wave limit), or a buffer swap when that car plays. Rate it:
      pilot 09 rates it hard.
- [ ] **Optional:** raise the primary format to 22050 or 44100 Hz (`0x4B95A4`, `0x4B95BE`); it helps only if the waves
      have a higher rate. A car-select sound for the highlighted car, as OpenTM2's `carsel_sounds` does
      (`src/vplus/vplus.h:34`).

### Phase 6: the test plan and the legal note

- [ ] Write the scripted-kit test plan from this table, with the expected value of every read:

| Test | Steps | Read or record | Pass |
|---|---|---|---|
| A1 music without the CD | No disc; FILES; title, then Los Angeles | The wrapper log or `[0x626014] + 4` | Track 11's file on the title, track 2's in Los Angeles |
| A2 every arena | Arenas 1-8 and levels 10-12 | The current track | Level + 1; 8, 2 and 6 |
| A3 Dark Tooth | His fight, with short test files | The track sequence; `0x621181` | 11, then 10, then 11 |
| A4 pause and resume | The Esc menu in a match, then resume | The log | The song pauses and resumes at the same place |
| A5 Alt-Tab (window build) | Switch away and back | The log | No hang; the music behaves as designed |
| A6 movies | The intro and one ending | `TM2MCI.LOG` | Each movie plays with sound; the music stops before and comes back after |
| A7 audio dialog | Open and close the audio options | The log | Track 5's file plays as the preview and pauses on closing |
| A8 ORIGINAL | MUSIC SOURCE = ORIGINAL, the owner's CD in the drive | The log | The real CD plays, as stock |
| V1 music volume | 0, 50, 100 | `0x4E7CC0`; the wrapper's gain | The level changes in even steps |
| V2 effects volume | 0, 50, 100 | The level of a known sound (the machine gun) | It changes; the music does not |
| S1 sound pack | A rebuilt bank | `audio_grydump.py` counts | The game loads it; the replaced sound plays |
| R1 regression | A full kit run | Frame pacing at 60, 120 and 240 fps | Unchanged |

- [ ] Optional tool for the kit: an "audio probe" like `ddprobe`, which records the PC's sound output (Windows loopback
      capture) for a few seconds and writes the loudness per second. It lets a scripted test check that music plays and
      that the volume rows work, without a person listening.
- [ ] Write the legal hygiene (below) into the design document and into the kit's README.

## Deliverables

- `research/opentm2-v1.1.11/audio/AUDIO_DESIGN.md`: how audio works now (each fact marked as confirmed in game or
  static, with its address), the route comparison and the owner's choice, the track map and music folder layout, the
  volume rows, the sound replacement design, and the legal hygiene.
- `research/opentm2-v1.1.11/audio/AUDIO_TEST_PLAN.md`: the scripted-kit tests, with reads and pass criteria.
- Prototype source, if built: the wrapper DLL or the hook code, as the mod's own code. Never any audio file.
- Updates: [pilot 09](../rosetta/09-audio-and-music.md)'s next steps ticked, confirmed addresses passed to the session
  lead for the address map, and the answer to E1 in the QUESTIONS answers log.

## Acceptance criteria

- Every statement about the exe's audio is marked confirmed in game or static, with its address.
- The route comparison is neutral (criteria and evidence, no foregone choice) and records the owner's decision.
- The design keeps every stock music behaviour (title, arenas, secret arenas, the Dark Tooth alternation, the dialog
  preview, the demo) and has an ORIGINAL setting for every new row.
- The test plan names the reads and the pass criteria of every test and follows the kit's rules.
- No audio file, rip, sound bank or wave data is in git or in a kit.

## Pitfalls

- **Legal hygiene.** The game's music (the CD audio tracks) and sounds (`UA2C.GRY`, the movies' audio) belong to their
  owners. Never commit, attach to a release or ship rips, converted files or dumps. The kit ships only the music
  player code (the DLL, or the hooks inside the exe patch), an empty `music\` folder with a README that names the
  expected files, and, if wanted, a tool that rips the player's own CD on the player's own PC. A sound-pack tool reads the player's own bank and writes the new
  one on their PC. Keep `audio_grydump.py` output local; commit counts only. Keep the decoders' notices, and credit
  OpenTM2 (MIT) for any design or code taken from `music.c` and `cd_audio.c`.
- **Looping inside the wrapper breaks Dark Tooth.** If the wrapper loops a file itself, the game's monitor thread never
  sees "stopped", so the end callback `0x46FCC0` never runs and the 11/10 alternation is lost. Report "stopped" at a
  file's end and let the game replay.
- **The game's CD volume clamp is broken.** Its upper clamp is lost, and `auxSetVolume` always gets the unclamped value
  (F6). Do not rely on it.
- **Running sounds never change.** The setters that would change a playing sound have no callers (F11), so a new effects
  volume reaches each sound when it starts.
- **The bank loader trusts the file.** A 71st wave overwrites the loader's own memory, and wave data past 2,500,000
  bytes overflows its buffer (F10). Check any rebuilt bank before the game loads it.
- **The audio dialog sets the Windows mixer** (the CD line and the wave line; F17). With files, the CD slider no longer
  controls the music unless the wrapper follows it; say so in the row's help text.
- **The no-CD change may not be the mod's.** A stock exe looks for a real CD drive (F7); test against the exe the kit
  ships.
- **Never block the game thread.** Decode and stream on a separate thread; DirectPlay timing and the mod's 60/120/240
  fps pacing depend on a steady loop, and `timeGetTime` must be forwarded with no added work.
- **Memory.** OpenTM2 decodes whole songs into memory, about 100 MB for a 10-minute song (`src/music/music.c:537-575`).
  Stream instead.
- **Two setups to test:** the plain game folder and the FX Studio folders with dgVoodoo2 and ReShade files next to the
  exe.

## Progress log

