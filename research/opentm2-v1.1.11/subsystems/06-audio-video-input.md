# Audio, video and input: CD, CD music, movies, custom music, controls, mod sounds (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 reads the disc image, plays and replaces TM2's CD music, plays the STR movies and mod ending
> videos, adds mod car sounds, and turns keyboards and SDL gamepads into PS1 pads (rebinding, analog, rumble).
> Files (all read fully): `src/runtime/{cd.c,cd_audio.c,mdec.c,mdec.h,movie.c,input.c}`,
> `src/music/{music.c,music.h,decoders.c,decoders.h}`, `src/mods/{mod_video.c,mod_wav.c}`,
> `src/controls/{bindings.c,bindings.h}`, `tools/audio/render_spu_sounds.py`, `src/vplus/{rumble.c,mod_sounds.c}`.
> Context: `src/runtime/hle.c:22-183, 317-513`, `docs/RUNTIME.md:80-91`, `docs/OPTIONS.md:52-135`, cited lines
> elsewhere. Skimmed: PSY-Z patch headers 01, 06, 17, 22.

## Summary

This slice covers everything OpenTM2 does with sound, video and controllers outside the recompiled game code:

- **CD and music.** libcd calls are answered from a `.cue`/`.bin` image. TM2's music, Red Book audio started with
  `CdlPlay` at absolute disc positions, is streamed into the SPU's CD input. Any of 19 music slots can instead play a
  file, a random file or a folder in order (WAV, MP3, FLAC, Ogg Vorbis), loudness-levelled and decoded off the game
  thread.
- **Movies.** The PS1 movie routine is replaced by about 390 lines of STR demuxing, MDEC decoding (frame versions
  1-2) and XA ADPCM decoding.
- **Mods.** Mod characters get MPEG-1 ending videos (pl_mpeg) and their own engine, special and scream sounds (WAV
  encoded to SPU ADPCM, played from a host-side voice bank).
- **Input.** SDL3 with up to 8 gamepads and 4 players. Every driving action is rebindable per player, with analog
  steering and throttle, and rumble and light bars that only read car state.

The code is shipped and mature, with narrow weak spots. None of it drops into the 1997 PC exe, which per rosetta
pilot 09 (in progress) plays music as CD tracks through MCI and effects through DirectSound; its input path is
unmapped. For the TM2 PC mod it offers:

- a proven design, with public-domain and MIT code, for features the mod lacks entirely: music without the CD,
  custom music, rumble and per-car sounds;
- the game knowledge needed to wire them;
- test techniques for N12 and N14.

## Files

| File | Lines | Role |
|---|---|---|
| `src/runtime/cd.c` | 240 | Disc image: `.cue` parser (per-track or whole-disc `.bin`), sector reads, ISO 9660 lookup |
| `src/runtime/cd_audio.c` | 709 | CD-DA streaming into PSY-Z's CD input, custom-music playback, fades, XA ring, host volumes, song skipping |
| `src/runtime/mdec.c` / `mdec.h` | 200 / 9 | STR frame decoder (DecDCTvlc + MDEC equivalent) |
| `src/runtime/movie.c` | 191 | `moviecdPlayMovie` replacement: STR demux, XA ADPCM, VRAM upload, pacing |
| `src/runtime/input.c` | 801 | SDL3 keyboard and gamepads as PS1 digital pads; analog amounts; Controls-page helpers |
| `src/controls/bindings.c` / `.h` | 715 / 132 | Per-player bindings over the game's four layouts; INI/profile format; layout hook |
| `src/music/music.c` / `music.h` | 575 / 59 | Custom-music slots, settings, file picking, history, levelling, conversion to 44.1 kHz |
| `src/music/decoders.c` / `.h` | 90 / 9 | MP3/FLAC/Ogg decoding by content sniffing |
| `src/mods/mod_video.c` | 155 | Mod ending video check and playback (pl_mpeg) |
| `src/mods/mod_wav.c` | 120 | WAV reader and SPU ADPCM encoder |
| `src/vplus/mod_sounds.c` | 271 | Mod character sounds from port-side voice banks; scream substitution; self-test |
| `src/vplus/rumble.c` | 172 | Gamepad vibration and light bar from read-only car state |
| `tools/audio/render_spu_sounds.py` | 211 | SPU RAM dump to WAVs (ADPCM decode, ADSR envelope) plus an HTML index |

## How it works

### 1. Disc and libcd

- **The image.** `cd_open` parses `FILE`/`TRACK`/`INDEX`. Each track gets its `.bin`, its place in the file, its
  INDEX 00 and INDEX 01, its length and an audio flag (`src/runtime/cd.c:83-155`). If the `.cue` names a missing
  `.bin`, the `.bin` named like the `.cue` is used, or on Windows the folder's only `.bin` (`:37-81`). Only raw
  2352-byte images work (`:13`).
- **Sector reads.** Data comes from track 1 at `lba*2352+24`, Mode 2 Form 1 (`:157-162`). `cd_read_raw` serves whole
  sectors of any track, for the movies (`:165-181`). The ISO 9660 lookup starts at the primary volume descriptor
  (sector 16) and compares names case-insensitively up to `;` (`:183-240`).
- **libcd at API level** (`src/runtime/hle.c:317-513`; note 02): `CdControl` covers Setloc, Play, ReadN/ReadS, Stop,
  Pause, Mute/Demute, Setmode, GetlocP, GetTN and GetTD (`:377-440`). With Setmode Report on, the CdReadyCallback gets
  a position report every 8 VBlanks (`:444-468`).

### 2. CD music (`cd_audio.c`)

`cd_audio_play(lba)` (`src/runtime/cd_audio.c:177-264`):

- A start up to 150 sectors before an audio track's INDEX 01 belongs to that track, so images without pregaps work
  (`:182-191`).
- `music_remap` handles mod arenas (`:201`) and `music_slot` picks the custom slot (`:203`).
- For a file slot, a start later than the playing file's start is a resume (`:207-216`). Otherwise the old song stops
  at once (`:219-232`).
- The file is decoded on a detached thread (`:92-111`) and swapped in at a VBlank (`:149-174`). A generation counter
  drops stale jobs. If decoding fails, the disc track plays (`:167-170, 260-263`).

PSY-Z's audio thread pulls `Psyz_CdPullSamples` (`:541-584`):

- XA wins while a movie runs.
- Pause gives silence and keeps the place; the port's menus only mute the music, which runs on (`:553-561`).
- A 4,410-frame fade-out precedes movies (`:562-571`); each new start fades in over 256 frames (`:572-576`).
- `music_pull` loops a file, or reads 588-frame raw sectors and loops to the game's start point (`:586-639`).

`cd_audio_position` (`:321-334`) reports the sector being played. For a file it reports
`custom_start + min(sectors played, 75)` (at most one second in), always inside the game's own track, so the game's
loop and resume logic never restarts it.

Host volumes (`:450-536`): music, effects and videos (0-100) use the gain `p²·32768/10000` (`:461`). Voices whose
start-address register is `0xEF4C` (the menu loop) count as music. All other voices are effects, trimmed to 841/1000,
or -1.5 dB (`:477-516`).

### 3. Custom music (`music.c`, `decoders.c`)

There are 19 slots (`src/music/music.c:42-71`): the disc's 11 `.DA` names plus 8 rows of the port's own (secret
arenas, mod arenas, podium, menu loop, Minion, showdown). A disc row is resolved through `\NAME.DA;1` and the audio
track that holds its LBA (`:194-207`). The grammar (`:7-13`; writer `:175-192`):

```ini
[music]
folder = music            ; next to the executable unless a full path
FRWYSUB = default         ; the disc track
TMLOGO = title.wav        ; a file (in the folder unless a full path)
PARIS = random            ; a random file from the folder, each time
HONG = random:hk          ; a random file from another folder
LAVA = order              ; the folder's files in name order, one per start
```

There is also `order:FOLDER`, plus `at_end = next|repeat` and `include_original = on|off`. Every arena has a folder
`music/<Arena name>/` (`:92-116`).

- **Special rules** in `music_slot` (`:247-287`):
  - the secret arenas (levels 10-12) have their own rows;
  - mod arenas use their row or their own `music.*` file;
  - while the Dark Tooth flag is set, both TMLOGO and TMLEVELS map to the Dark Tooth slot (`:251-253, 276-277`);
  - the Minion fight and the final "showdown" have rows of their own.
- **Picking** (`:307-385`): `*.wav|mp3|flac|ogg`, case-insensitive, sorted by name. Random avoids repeating the song.
  Order keeps a shared position per folder. A 32-song history drives Previous.
- **Decoding** goes by content (`src/music/decoders.c:40-87`):
  - `RIFF..WAVE` goes to SDL_LoadWAV (PCM, float, ADPCM);
  - `fLaC` to dr_flac, `OggS` to stb_vorbis, `.mp3` to dr_mp3, and a `.ogg` without `OggS` is tried as MP3;
  - M4A and WebM are refused with an explanation;
  - everything becomes 44.1 kHz stereo S16 (`src/music/music.c:555-560`).
- **Levelling** (`:497-535`, `[audio] level_songs`, on by default). The 90th-percentile RMS of 0.4 s windows is brought
  to 9,500 (the disc tracks measure 5,400-8,100). The gain stays between 0.3 and 3, and peaks above 28,000 are
  soft-clipped with `tanh`.

### 4. Movies and mod videos

- **Entry.** `hle_moviecdPlayMovie` replaces `0x801384C4` (`src/overrides.json:18`, `src/runtime/movie.c:82-191`).
  It reads the arguments (`:84-91`), fades the music out, starts the XA ring, and turns libsnd's serial (CD) input on
  at full volume (`:108-112`).
- **Per raw sector** (`:126-181`):
  - Subheader submode bit `0x04` marks XA audio, which is decoded and pushed (mono duplicated).
  - Sectors whose data starts `60 01` are gathered into a 64×2016-byte frame.
  - A whole frame is decoded, converted to 15-bit (or kept 24-bit) and uploaded via GP0 `0xA0` (`:66-73`).
  - The frame waits for its VBlank at 150 sectors/s (`:165-166`), is shown with the game's `PutDispEnv` and
    `SetDispMask`, and then the game's skip callback runs (`:167-179`).
- **`mdec.c`** has a 64K-entry lookup for the MPEG-1 AC codes plus EOB (`10`) and escape (`000001`) (`:63-92`). The DC
  term is 10 bits. AC values are dequantized as `(level·q[k]·scale+4)/8` and clamped to ±1024. A float IDCT and JFIF
  YCbCr-to-RGB conversion follow (`:118-200`).
- **`mod_video.c`** refuses MPEG-2 (it finds a `000001B5` extension), anything over 854×480 or 120 s, undecodable
  pictures and non-MP2 sound (`src/mods/mod_video.c:21-65`). Playback decodes one VBlank of time per loop and shows
  an RGB24 picture (`Psyz_VideoSetDisplayRGB24`). Its sound goes into the XA ring at the file's rate, 0.25 s ahead
  (`:92-155`).

### 5. Mod sounds

- **Reading and encoding.** `mod_wav_read` accepts PCM 8/16-bit, mono or stereo (mixed down), 8-48 kHz, at least 28
  frames, up to 64 MB (`src/mods/mod_wav.c:12-68`). `mod_adpcm_encode` tries 5 filters × 13 shifts per 28-sample
  block against the decoder's own history and keeps the least squared error. Flags: 4 loop start, 1 end, 3 end plus
  repeat (`:71-120`).
- **Playback.** `mod_sounds.c` keeps 16 banks of 512 KB, reusing the least recently used; each holds a mod's engine
  and special, or its scream, once and looped (`src/vplus/mod_sounds.c:23-99`). At each key-on (`src/runtime/hw.c:102-124`) it picks the sound
  from one of three sources:
  - the decomp's `portVoiceCar`/`portVoiceKind`/`portCarGroups` (`:149-159`);
  - a forced sound (car select);
  - a scream: sample `0x508C` (male) or `0x5574` (female) keyed within a VBlank of the scream (`:131-140`).

  The voice plays from the bank (PSY-Z patch 22) at pitch scale `rate/44100 × 4096/pitch` (`:164-199`).

### 6. Input (`input.c`, `bindings.c`)

- **Devices.** Every SDL gamepad is opened (up to 8) and the list is rescanned every 60 VBlanks. Product id 0 is
  skipped as a virtual device (`src/runtime/input.c:115-143`). Four players are assigned by name or automatically
  (`:91-113`). Each pad shows its player number and a light-bar colour: red, blue, green, yellow (`:64-75`).
- **Building the pads.** `input_poll` runs per VBlank (`:309-335`) and builds the active-low PS1 halfwords from:
  - the gamepad, mapped by button position (`:187-211`; triggers past 8,000, sticks past ±12,000);
  - the action keys (`:265-273`) and player 1's fixed menu keys (`:40-46`);
  - in a match, the Start/Select bindings (`:355-368`);
  - `one_direction`: of Left and Right the newer press wins, and Up plus Down cancel (`:275-295`).

  `update_pads` writes status `0x00`, type `0x41` (digital pad) and the two button bytes
  (`src/runtime/hle.c:156-183`).
- **Bindings.**
  - Each player's `chosen[]` overrides a layout button or is `BIND_NONE` (`src/controls/bindings.c:176, 316-322`).
  - An Alt column defaults to the left stick (`:205-209`).
  - A button belongs to one action, swapping on conflict (`:347-358`); a key serves one use (`:250-262`).
  - `bind_LayoutApply` wraps the game's layout function and binds the changed actions plus weapon cycling again
    (`:698-715`).
  - In battle, `vplus/humans.c` converts all input to the Standard layout, so one table exists online
    (`docs/OPTIONS.md:105-113`).
- **Analog.**
  - Steering: 0..4096 of full lock, minimum 400 (`src/runtime/input.c:403-413`).
  - Trigger throttle: 1024..4096 (`:418-438`).
  - The amounts go through decomp port symbols (`src/vplus/humans.c:51-55`); each PC sends amounts, not buttons
    (`:241-244`).
- **Also:** energy attacks on buttons (`src/runtime/input.c:460-511`), retail cheats kept working (`:337-343`), extra
  controls (`:556-595`), Controls-page helpers (`:605-801`).

### 7. Rumble and light bar (`rumble.c`)

Per VBlank, for each local human's car record (`src/vplus/rumble.c:100-156`):

| Event | Detection | Motors low/high, length |
|---|---|---|
| Wreck | alive, then not alive | 1.0/1.0, 600 ms |
| Hit | health fell by d | `k=min(1,0.3+d/30)`: `k`/`0.8k`, `100+12·min(d,25)` ms |
| Weapon fired | summed ammo fell | 0.45/0.6, 110 ms |
| Machine guns | the gun-side byte toggled | 0/0.22, 90 ms |
| Held by the Slam claw or a tornado | flag set | 0.5/0.3, 80 ms |

Each motor takes the strongest active effect, scaled by the player's chosen strength. Motors get 120 ms pulses
renewed within 60 ms, so a stalled game stops them (`:69-90`). The light bar shows the player's or team's colour,
health (green from 41%, yellow from 13%, flashing red below) or nothing (`:157-170`). Nothing is written to the game.
Rumble is off in menus, pause, kill-cam replays, replays and while spectating (`:1-14, 109`).

### 8. `render_spu_sounds.py`

From a full SPU RAM dump (`TM2PC_SPU_DUMP`, `src/ui/options.c:9656`) it finds samples by end flags
(`tools/audio/render_spu_sounds.py:144-155`), decodes ADPCM (`:30-51`), simulates PSY-Z's ADSR envelope (`:54-107`)
and renders every sample plus menu-sound candidates with an HTML player (`:158-207`).

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Disc reader + libcd | `.cue`/raw `.bin`, file search, reads, CD-DA commands, reports, TOC | `src/runtime/cd.c`, `src/runtime/hle.c:317-513` | shipped |
| CD-DA music | Streaming, looping, pause/mute, pregap fix | `src/runtime/cd_audio.c:113-264, 586-639` | shipped |
| Custom music | default/file/random/order (+ folder) for 19 slots; arena folders | `src/music/music.c:42-71, 449-492` | shipped |
| Song skipping | PgDn/PgUp (optional buttons), history, next at end | `src/runtime/cd_audio.c:645-709` | shipped |
| Levelling | Percentile RMS, gain 0.3-3, soft knee | `src/music/music.c:497-535` | shipped |
| Async decode, fades | Thread decode, VBlank swap, fade in/out | `src/runtime/cd_audio.c:50-174, 290-305` | shipped |
| Host volumes | Music/effects/videos, square law, effects trim | `src/runtime/cd_audio.c:450-536` | shipped |
| STR movies | Demux, MDEC v1/v2, XA, double buffer, pacing; logo skippable at once | `src/runtime/movie.c`, `mdec.c` | shipped |
| Mod ending video | MPEG-1/MP2, validated, through the XA ring | `src/mods/mod_video.c` | shipped |
| Mod car sounds | engine/special/scream WAV to ADPCM banks | `src/mods/mod_wav.c`, `src/vplus/mod_sounds.c` | shipped |
| Gamepads | SDL3, hot-plug, 4 players, LEDs, `--list-controllers` | `src/runtime/input.c:52-176` | shipped |
| Rebinding | 12 actions, Alt column, L3/R3, sticks, keys, NONE; newest Left/Right wins | `src/controls/bindings.c`; `input.c:275-295` | shipped |
| Analog steer/throttle | Stick 400-4096, trigger 1024-4096 | `src/runtime/input.c:403-459` | shipped (hybrid build's port symbols) |
| Energy attacks, jump | Per-attack button/key; L1+R1 jump with a 50-250 ms safety delay | `input.c:460-511`, `bindings.c:97-124` | shipped |
| Extra controls | Songs, push-to-talk, scoreboard, quit, text chat | `src/controls/bindings.c:81-88` | shipped |
| Rumble, light bar | Effects from read-only car state | `src/vplus/rumble.c` | shipped (added 2026-12-05, least tested) |
| SPU renderer | Dump to WAV + HTML | `tools/audio/render_spu_sounds.py` | experimental tool |
| Test hooks | Pad scripts, `--tape`, `TM2PC_TEST_*` and debug logs | `src/runtime/hle.c:92-152` | shipped (dev) |

## Game knowledge harvested

All addresses are PS1 addresses and none carries over to the PC exe as is.

**Disc and music**

- The `.DA` files are ISO entries that point into audio tracks 2-11 (`docs/RUNTIME.md:84`):
  - FRWYSUB: Los Angeles; DISH: Moscow; PARIS: Paris; LAVA: Amazonia;
  - RFNEW: New York; GLACIER: Antarctica; DNMSWP: Holland; HONG: Hong Kong;
  - TMLEVELS: Dark Tooth; TMLOGO: title and menus; BLANK: silence, use unknown (`src/music/music.c:42-61`).
- **Starting, looping and resuming.**
  - The game starts a track inside its 150-sector pregap (`src/runtime/cd_audio.c:182-191`).
  - It loops and resumes from absolute position reports; the CdReadyCallback pointer is at `0x80176B9C`
    (`src/runtime/hle.c:444-449`).
  - The pause menu sends no Pause command: it mutes the CD and later replays from the saved second
    (`docs/RUNTIME.md:84`), so a start past the first second is a resume.
  - CdGetToc must report whole seconds, or every report is rejected and the song restarts
    (`src/runtime/hle.c:499-503`, `docs/RUNTIME.md:84`).
- **Dark Tooth fight.** `audioDarkToothMusicFlag` (`0x80180A05`) alternates music modes 11 and 10 as each song ends:
  TMLOGO, then TMLEVELS (`src/music/music.c:251-253`).
- **Levels.** The secret arenas are levels 10-12 (Suicide Swamp, Cyburbia, Roof Tops) and play other arenas' tracks.
  The current level is the byte at `0x8016475C+0x18` (`src/music/music.c:51-58, 261`). OpenTM2 treats levels 1-8 as
  the slot order; level 7 is Holland (`src/mods/mod_arena.h:7`).
- **Loudness.** The disc tracks measure 5,400-8,100 (90th-percentile RMS) (`src/music/music.c:497-501`).

**Movies**

- `moviecdPlayMovie(name, skip, loop, rgb24, end_frame, x0, y0, x1, y1, w, h, DISPENV[2], *shown)` is at
  `0x801384C4` (`src/runtime/movie.c:1-9`). PutDispEnv is at `0x80141BA0`, SetDispMask `0x80141430`,
  SsSetSerialAttr `0x80145EF8` and SsSetSerialVol `0x80145F8C` (`:22-25`).
- The movies run at 15 frames/s at 2x speed (`:14-16`): 320×240, in 24-bit mode, with XA in one sector of 8, stereo,
  37.8 kHz (`docs/RUNTIME.md:86-87`).
- A video sector starts `60 01`. The sector number is at +4, the frame's sector count at +6, the frame number at +8,
  width at +16 and height at +18; 2016 payload bytes follow from +32 (`src/runtime/movie.c:140-148`).
- **Frame format.**
  - Header: halfword count, `0x3800`, quantizer scale, version 1 or 2.
  - Macroblocks run in columns as Cr, Cb, Y1-Y4.
  - AC codes follow MPEG-1 table B.14; an escape is a 6-bit run plus a 10-bit level.
  - The quantization table is libpress's (`src/runtime/mdec.c:4-11, 25-29`).
- XA: 18 groups of 128 bytes per sector, 8 units of 28 samples, K0 `{0,60,115,98}`, K1 `{0,0,-52,-55}`
  (`src/runtime/movie.c:33-62`).
- Skip callbacks: the logo's `0x8012B82C` waits 35 frames; `movieSkipCheck` is at `0x8012D024` (`:100-103`).
- **Endings.**
  - `0x8012B898` plays a movie with (settings, file, last frame, wide, skip).
  - INTRO.STR is `0x4E5` frames long.
  - The winner-movie table at `0x801648C4` has 12 bytes per car: name pointer, frames, wide (`src/ui/options.c:9406-9411`).
  - `0x80136D98` plays the winners' endings, then YOUWON.STR (`src/profile/profile_hooks.c:5-11`).

**Controls and settings**

- The settings block at `0x8016475C` (`src/ui/options.c:130-145`, `src/profile/profile_hooks.c:5-11`):

  | Offset | Field |
  |---|---|
  | +0 | mode (1 = tournament) |
  | +4 | number of humans |
  | +8+i | player i's car-select index |
  | +36 | difficulty (0-2) |
  | +37 | world map |
  | +38, +39 | the two keypad layouts |

- `sub_801206F4(layout, port)` binds the 43-row table `D_80162F64` with `sub_80150F70(action, button, port)` and
  commits with `sub_80150FC0(port)`. The car reads the actions in `sub_800DE5F8` (`src/controls/bindings.c:3-13, 32-34`).
- **Action codes:** 0x16 steer right, 0x17 steer left, 0x18 accelerate, 0x19 brake, 0x1A forward, 0x1B reverse,
  0x1C tight turn, 0x1D turbo, 0x1E machine gun, 0x1F special, 0x20/0x21 weapon cycle. The buttons for each of the
  four layouts are in `src/controls/bindings.c:36-57`. The two cycle rows there are OpenTM2's swap: the game itself
  puts 0x21 on R1 (`docs/OPTIONS.md:94-97`).
- The button numbers 1-14 (`src/controls/bindings.c:65-69`) and the PS1 pad bits (`src/runtime/input.c:24-29`). The
  decoded pad word from `0x8014A31C` is the raw word inverted and byte-swapped (`src/main.c:164-166`).
- **Cheats and energy attacks.** The retail cheats are typed on the D-pad with L1+L2+R1+R2 held
  (`src/runtime/input.c:337-339`). The energy attacks: freeze, rear fire, mines, shield, invisibility, jump, napalm,
  Minion's volley, rear freeze, weapons for health (`src/controls/bindings.c:97-98`). Retail steering is reversed when
  driving backwards (`:521-522`).

**Car state and sound**

- The human car record is `0x814` bytes at `0x80187B10` (`src/vplus/cars.h:23-25`, `src/runtime/rebase_table.h:16`).
  The human count is at `0x80181014` (`src/vplus/rumble.c:110`). Fields read (`src/vplus/rumble.c:124-150`,
  `src/runtime/hle.c:56, 63`):

  | Offset | Field |
  |---|---|
  | `+0x1F0` | health (s32) |
  | `+0x186` | maximum health (s16) |
  | `+0x7D6` | ten ammo counts (s16) |
  | `+0x9C` | wreck flag |
  | `+0x7CF` | gun side (toggles each shot) |
  | `+0xB9`, `+0xB2` | held by the Slam claw; caught in a tornado (`src/vplus/fixes.c:1631`) |
  | `+0x6FC` | x, y, z position |

- Damage: a machine-gun bullet is 1-2 health and a power missile 25 (`src/vplus/rumble.c:135`). The HUD health bar
  turns yellow below 41% and red below 13% (`:162-168`).
- **Sound calls.** SPU RAM holds UACORE.VAB (from boot) and the arena's bank, and is full (`src/vplus/mod_sounds.c:3-4`).
  `soundPlay(code, port, pan, volume)` is at `0x800D3334` and `soundStop` at `0x800D3464`. Codes: 25 and 26 the
  male and female screams, 27 the menu loop, 57 the Slam lift, 13 Minion's special
  (`src/vplus/fixes.c:609-645, 1115-1122`).
- **Menu samples.**
  - The cursor sound is `0x1A70` (pitch `0x050A`, volume `0x1932`) and select is `0x1264` (volume `0x274E`)
    (`tools/audio/render_spu_sounds.py:159-160`).
  - The menu loop is `0xEF4C`, keyed on two voices at volume `0x3468` (`src/runtime/cd_audio.c:455, 487-500`).
- **SPU ADPCM.** 16-byte blocks of 28 samples, filters `{0,60,115,98,122}`/`{0,0,-52,-55,-60}`. Pitch `0x1000` is
  44.1 kHz (`src/mods/mod_wav.c:71-74`, `tools/audio/render_spu_sounds.py:110-113`).
- **Not parsed.** VAB, VAG and SEQ files are never parsed: the recompiled libsnd loads them, and the port knows
  samples only by SPU address. The music is CD-DA, and XA appears only inside movies.

## Quality, maturity and risks

- **Mature and defensive.** Stale decodes are dropped, failed files fall back to the disc track, fades avoid pops,
  rumble is read-only and mod files are validated. No unit tests for this slice ship (only the `--test-mod-sound`
  self-test); pad scripts drive the build-comparison tests (`tools/test/compare_builds.py:64-156`,
  `tools/test/net_lockstep.py:54`).
- **Narrow scope.** The reader takes raw 2352-byte images only (`src/runtime/cd.c:13, 157-162`). Movie XA ignores the
  file and channel numbers and the rate and depth bits (`src/runtime/movie.c:130-138`). Only frame versions 1-2 decode
  (`src/runtime/mdec.c:176-177`). That is fine for TM2, but it matters for reuse on other discs (F5).
- **Robustness.**
  - `lookup` can read past its 2048-byte buffer on a malformed directory record (`src/runtime/cd.c:200-211`). The
    risk is low: the image is the player's own.
  - Server-downloaded mod videos are decoded by pl_mpeg, which is not hardened (`src/mods/mod_video.c:1-8`).
  - Whole songs are decoded into memory: a 10-minute song is about 100 MB (`src/music/music.c:537-575`).
- **Possible online divergence (unverified).** `pick_random` uses `SDL_rand` (`src/music/music.c:334-345`). Online
  code seeds `SDL_rand` for picks that must match on every machine (`src/ui/options.c:3807, 1525-1528`), so a machine
  with random music may draw extra numbers. The author avoided `SDL_rand` for mod-arena music for this reason
  (`src/music/music.c:229`).
- **Small defects.**
  - `bind_player1_defaults` resets neither the text-chat binding nor the Start/Select keys, so one profile's choice
    can carry into the next (`src/controls/bindings.c:532-560`).
  - The tool maps the reserved ADPCM shifts 13-15 to ×512. `movie.c` uses shift 9 (×8), as psx-spx documents
    (`tools/audio/render_spu_sounds.py:37-38`, `src/runtime/movie.c:46`).
  - `docs/RUNTIME.md:89` still calls TMLEVELS unconfirmed and the music page "planned".
- **Dependencies.** Analog input and mod sounds need the hybrid build's port symbols (`src/vplus/humans.c:51-55`,
  `src/vplus/mod_sounds.c:149-150`).

## Relevance to the TM2 PC mod

**Features the mod lacks entirely** (no roadmap ID yet; see H15 and rosetta pilot 09):

- **Music without the CD, and custom music** (technique-port + code-reuse, L). Intercept the PC exe's MCI CD calls,
  through a proxy `winmm.dll` or an import redirect into `.tm2code` (an owner decision), and play files instead.
  - Port the slot model, the grammar, the threaded decode with a VBlank swap, the fades, the levelling and the
    decoders. dr_mp3, dr_flac and stb_vorbis are public domain; `music.c` is MIT.
  - Port the three rules that made it work:
    1. A start past the first second is a resume (`src/runtime/cd_audio.c:197-216`).
    2. Report positions inside the game's track (`:321-334`).
    3. Stop the old song at once (`:219-232`); otherwise the last arena's song is heard as the next battle starts.
  - Map the Dark Tooth fight (two alternating tracks) and the secret arenas.
- **Rumble and light bar** (technique-port, M). `rumble.c` writes nothing, so the PC version can be an external helper
  that reads process memory, as the test kit already does, and drives XInput or SDL. It needs the PC offsets of the
  car-record fields above.
- **Gamepads and rebinding** (knowledge/technique, M-L). Map buttons by position, with deadzone 12,000, trigger
  threshold 8,000, the analog curves, virtual-device filtering and the opposite-direction rule. This needs the PC
  input API first.
- **Per-car sounds** (knowledge, M; D9, F6). Imported cars need engine, special and scream sounds: reuse the WAV
  limits (4/6/4 s, 8-48 kHz), the pitch-scale formula and the sound codes. Any new volume slider can use the square
  law and the -1.5 dB effects trim (S).

**By roadmap ID**

- **N14** (knowledge + technique, M):
  - The car-record fields above are the bot's damage, death, ammo and position inputs. Treat them as hypotheses for
    the PC record, as rosetta 01 found the stats block nearly identical (23 of 24 fields).
  - The pad-script timeline (`src/runtime/hle.c:92-152`) and the stuck recovery (`:25-90`) port directly. The stuck
    rule: under 120 units in 45 VBlanks, back out turning for 90 VBlanks, drive forward for 40, and switch sides after
    4 tries.
  - The action codes and the 43-row table are anchors for injecting actions instead of keys.
- **N12** (technique, S-M): per-instance pad scripts drive two linked instances (`tools/test/net_lockstep.py:54`).
- **N13, F2** (knowledge, S): the difficulty byte (settings +36, 0-2) and the level byte (+0x18) are anchors for
  finding the PC settings block.
- **N17** (technique, S): a new level on a stock slot needs music. Remap a stock track and keep the reported position
  consistent (`src/music/music.c:218-245`, `src/runtime/cd_audio.c:81-84`).
- **F5, D10, D9** (tooling, M): `mdec.c` with the XA decoder is a 400-line base for a STR to PNG/WAV extractor. It could
  handle TM1, Jet Moto or Warhawk FMV, and car-select pictures only if a source game keeps them as movies (all
  unverified). The SPU ADPCM tools cover PS1 sound sources (TM1, Rogue Trip).
- **H11, H12**: adopting OpenTM2 brings all of this for free. If collaborating, the small defects above make good first
  upstream reports.
- No relevance to N1, N4-N10, N15, N16, N18, D1-D8, D11, F1, F3, F4 or F9.

## Open questions

1. Which MCI commands does the PC exe use (time format, play from/to, status polling, notify)? Does it loop and
   resume from polled positions as the PS1 does?
2. Does the PC CD keep the PS1 track order (2-11) and the Dark Tooth alternation?
3. Which input API does the PC exe use (DirectInput, the winmm joystick API, keyboard polling), and does it read
   analog axes?
4. Does the PC exe have an equivalent of `D_80162F64` and the four layouts?
5. Does PC keyboard steering cancel when Left and Right are both held?
6. What formats are the PC's own movies and sound files?
7. Is a helper DLL acceptable in release kits, or must all code live in the exe's added sections?
8. Do the PC car records match the PS1 offsets?
9. Does the owner want custom music, rumble or rebinding on the roadmap, and at what priority?

## Task checklist for a future session

- [ ] Read rosetta pilot 09 when done; add the PC exe's winmm, DirectSound and input imports and call sites to the
      address map.
- [ ] Log every MCI call in a scripted run; tabulate which track plays where (arenas, menus, Dark Tooth, Minion,
      secret arenas) against `src/music/music.c:42-71`.
- [ ] Find how the PC exe loops and resumes music. Write the emulation contract from
      `src/runtime/cd_audio.c:197-216, 321-334` and `src/runtime/hle.c:444-468`.
- [ ] Get the owner's choice of host mechanism (QUESTIONS.md): proxy DLL or in-exe code.
- [ ] Prototype music without the CD: track-to-file mapping, `default/file/random/order`, `at_end`, levelling, fades,
      threaded decode and the game's own music volume. Credit the sources.
- [ ] Test it in the kit: every arena, pause and resume, tournament transitions, the Dark Tooth fight, Alt-Tab.
- [ ] Locate the PC car-record fields from the PS1 offsets above. Confirm them by in-game memory reads, then add
      them to the N14 bot's reader.
- [ ] Port the stuck recovery (`src/runtime/hle.c:25-90`) and a VBlank-timed input script to the N14 bot and the N12
      test.
- [ ] Find the PC action-binding table, using the layout values in `src/controls/bindings.c:36-57` as a byte pattern
      (swap the two weapon-cycle rows back to the game's: 0x21 on R1).
- [ ] Test PC keyboard Left+Right. If it cancels, port `one_direction` (`src/runtime/input.c:275-295`).
- [ ] Prototype an external rumble helper, reading memory only (`src/vplus/rumble.c:56-156`).
- [ ] Build a credited STR to PNG/WAV extractor from `mdec.c`/`movie.c`; test it on TM2, then on TM1 or Rogue Trip
      if owned, noting format differences.
- [ ] Feed the results into H15 and rosetta 09. With owner approval (H12), report the small defects upstream.
