# Audio, video and input: CD, CD music, movies, custom music, controls, mod sounds (OpenTM2 v1.1.11 subsystem notes)

> Scope: how OpenTM2 reads the disc image, plays and replaces TM2's CD music, plays the STR movies and mod ending
> videos, adds mod car sounds, and turns keyboards and SDL gamepads into PS1 pads (rebinding, analog, rumble).
> Files (all read fully): `src/runtime/{cd.c,cd_audio.c,mdec.c,mdec.h,movie.c,input.c}`,
> `src/music/{music.c,music.h,decoders.c,decoders.h}`, `src/mods/{mod_video.c,mod_wav.c}`,
> `src/controls/{bindings.c,bindings.h}`, `tools/audio/render_spu_sounds.py`, `src/vplus/{rumble.c,mod_sounds.c}`.
> Read for context: `src/runtime/hle.c:22-183, 317-513` (pads, pad scripts, libcd), `tools/disc/extract_music.py`,
> `docs/RUNTIME.md:80-91`, `docs/OPTIONS.md:52-135`, `docs/MODDING.md` 4.1 and 6, the `[audio]` keys of
> `src/settings.c`, the cited lines of `src/vplus/fixes.c` and `src/ui/options.c`. Skimmed: the headers of the PSY-Z
> patches 01, 06, 17 and 22.

## Summary

This slice is everything OpenTM2 does with sound, video and controllers outside the recompiled game code. The game's
libcd calls are answered from a `.cue`/`.bin` image. TM2's music is Red Book audio started with `CdlPlay` at absolute
disc positions; it is streamed from the image into the SPU's CD input. Any of 19 music slots can instead play a file,
a random file, or a folder in order (WAV, MP3, FLAC, Ogg Vorbis), loudness-levelled and decoded off the game thread.
The PS1 movie routine is replaced by about 390 lines of STR demuxing, MDEC decoding (frame versions 1-2) and XA ADPCM
decoding. Mod characters get MPEG-1 ending videos (pl_mpeg) and their own engine, special and scream sounds (WAV
encoded to SPU ADPCM, played from a host-side voice bank). Input is SDL3: up to 8 gamepads, 4 players, every driving
action rebindable per player (buttons, L3/R3, stick directions, keys), analog steering and throttle, and, new in this
release, rumble and light bars driven only by reading car state. The code is shipped and mature, with comments that
name the bug behind each rule; its weak spots are narrow. Nothing here drops into the 1997 PC exe: per the
in-progress rosetta pilot 09 it plays music as CD tracks through MCI and effects through DirectSound, and its input
path is not yet mapped. The value for the TM2 PC mod is a proven design plus public-domain/MIT code for features the
mod lacks entirely (music without the CD, custom music, gamepad rumble, per-car sounds). It also holds the game
knowledge needed to wire them (track roles, loop and resume rules, action codes, car-record fields) and test
techniques (pad scripts, stuck recovery) for N12 and N14.

## Files

| File | Lines | Role |
|---|---|---|
| `src/runtime/cd.c` | 240 | Disc image: `.cue` parser (per-track or whole-disc `.bin`), raw/data sector reads, ISO 9660 lookup |
| `src/runtime/cd_audio.c` | 709 | CD-DA streaming into PSY-Z's CD input, custom-music playback, fades, XA ring, host volumes, next/previous song |
| `src/runtime/mdec.c` / `mdec.h` | 200 / 9 | STR frame decoder (DecDCTvlc + MDEC equivalent) |
| `src/runtime/movie.c` | 191 | `moviecdPlayMovie` replacement: STR demux, XA ADPCM decode, VRAM upload, pacing |
| `src/runtime/input.c` | 801 | SDL3 keyboard and gamepads as PS1 digital pads; analog amounts; helpers for the Controls pages |
| `src/controls/bindings.c` / `.h` | 715 / 132 | Per-player bindings over the game's four layouts; INI/profile format; layout hook |
| `src/music/music.c` / `music.h` | 575 / 59 | Custom music slots, settings, file picking, history, levelling, decoding to 44.1 kHz |
| `src/music/decoders.c` / `.h` | 90 / 9 | MP3/FLAC/Ogg decoding by content sniffing (dr_mp3, dr_flac, stb_vorbis) |
| `src/mods/mod_video.c` | 155 | Mod ending video check and playback (pl_mpeg MPEG-1 + MP2) |
| `src/mods/mod_wav.c` | 120 | WAV reader and SPU ADPCM encoder |
| `src/vplus/mod_sounds.c` | 271 | Mod character sounds from port-side voice banks; scream substitution; self-test |
| `src/vplus/rumble.c` | 172 | Gamepad vibration and light bar from read-only car state |
| `tools/audio/render_spu_sounds.py` | 211 | SPU RAM dump to WAVs (ADPCM decode, ADSR envelope) with an HTML index |

## How it works

### 1. Disc and libcd

- `cd_open` parses `FILE`/`TRACK`/`INDEX` lines. Each track records its `.bin`, its place in the file, its INDEX 00
  (`file_start`), its INDEX 01 (`start`), its length and an audio flag (`src/runtime/cd.c:83-155`). If the `.cue` names
  a `.bin` that is missing, the `.bin` named like the `.cue` is used, or on Windows the only `.bin` in the folder
  (`src/runtime/cd.c:37-81`). A lone raw `.bin` also works. ISO (2048-byte) images are not accepted (`RAW 2352`,
  `src/runtime/cd.c:13`).
- Data comes from track 1 at `lba*2352+24`, Mode 2 Form 1 (`src/runtime/cd.c:157-162`). `cd_read_raw` gives whole
  2352-byte sectors of any track, for the movies (`src/runtime/cd.c:165-181`). The ISO 9660 lookup reads the primary
  volume descriptor at sector 16 and compares names case-insensitively up to `;` (`src/runtime/cd.c:183-240`).
- libcd is replaced at API level (`src/runtime/hle.c:317-513`; more in note 02). `CdControl` handles Setloc 0x02,
  Play 0x03, ReadN/ReadS 0x06/0x1B, Stop 0x08, Pause 0x09, Mute/Demute 0x0B/0x0C, Setmode 0x0E, GetlocP 0x11,
  GetTN 0x13 and GetTD 0x14 (`src/runtime/hle.c:377-440`). `CdRead` copies at once, passing data through
  `vp_disc_sector` fixes (`src/runtime/hle.c:470-494`). With Setmode Report set, a position report goes to the
  CdReadyCallback every 8 VBlanks (`src/runtime/hle.c:444-468`).

### 2. CD music (`cd_audio.c`)

- `cd_audio_play(lba)` (`src/runtime/cd_audio.c:177-264`):
  - A start up to 150 sectors before an audio track's INDEX 01 belongs to that track, so images without pregaps
    still play (`:182-191`). A start outside any audio track stops the music and is logged (`:192-196`).
  - `music_remap` swaps the disc track for a mod arena (`:201`) and `music_slot` picks the custom slot (`:203`).
  - For a file slot, a start later than the playing file's start is a resume: the file continues (`:207-216`).
    Otherwise the old song stops at once (`:219-232`). The file is decoded on a detached thread (`:92-111`) and
    swapped in at a VBlank (`:149-174`). A newer start bumps a generation counter that drops the stale job. If
    decoding fails, the disc track plays (`:167-170, 260-263`).
- PSY-Z's audio thread pulls frames through `Psyz_CdPullSamples` (`:541-584`):
  - XA wins while a movie runs (Videos volume applied).
  - Pause and the port's menus give silence but keep the place (`:553-561`).
  - Before a movie the music fades out over 4,410 frames (`:53, 562-571`); every new start fades in over 256 frames
    (`:50, 572-576`).
  - `music_pull` loops a file or reads 588-frame raw sectors, looping to where the game started the track
    (`:586-639`).
- `cd_audio_position` (`:321-334`) reports the sector being played. For a file it reports
  `custom_start + min(seconds played, 75)` sectors, a place always inside the game's own track, so the game's loop
  and resume logic never restarts it.
- Host volumes (`:450-536`): music, effects and videos (0-100) use the gain `p²·32768/10000` (`:461`). Every voice
  whose start-address register is `0xEF4C` (the menus' music loop) counts as music. All others are effects, trimmed by
  841/1000 (-1.5 dB) (`:477-516`). The loop's second voice is given the first voice's volume (`:487-508`).

### 3. Custom music (`music.c`, `decoders.c`)

The 19 slots are keyed by the disc's `.DA` names (`src/music/music.c:42-71`). Each track is found by looking up
`\NAME.DA;1` and the audio track holding its LBA (`:194-207`). The settings file grammar (`:7-13`; writer `:175-192`):

```ini
[music]
folder = music            ; next to the executable unless a full path
FRWYSUB = default         ; the disc track
TMLOGO = title.wav        ; a file (in the folder unless a full path)
PARIS = random            ; a random file from the folder, each time
HONG = random:hk          ; a random file from another folder
LAVA = order              ; the folder's files in name order, one per start
```

There are also `order:FOLDER`, `at_end = next|repeat` and `include_original = on|off` (the arena's disc song as one
of its random/order songs). Each arena has its own folder, `music/<Arena name>/` (`:92-116`).

- `music_slot` (`:247-287`) applies the special rules. The secret arenas (levels 10-12) get their own rows
  (`:260-270`). A mod arena uses its row or its `music.*` file (`:271-275`). While the Dark Tooth flag is set, both
  TMLOGO and TMLEVELS map to the Dark Tooth slot (`:251-253, 276-277`). There are rows for the Minion fight and the
  final "showdown" too.
- Picking (`:307-370`): `*.wav|mp3|flac|ogg`, case-insensitive, sorted by name. Random avoids repeating the current
  song. Order keeps one shared position per folder. A 32-entry history drives Previous (`:373-385`).
- Decoding goes by content, not extension (`src/music/decoders.c:40-87`): `RIFF..WAVE` goes to SDL_LoadWAV (PCM,
  float, ADPCM; `src/music/music.c:555`), `fLaC` to dr_flac, `OggS` to stb_vorbis, `.mp3` to dr_mp3. A `.ogg` without
  `OggS` is tried as MP3. M4A (`ftyp`) and WebM are recognised and refused with an explanation. Everything becomes
  44.1 kHz stereo S16 (`src/music/music.c:559-560`).
- Levelling (`:497-535`, `[audio] level_songs`, on by default): the 90th-percentile RMS of 0.4 s windows is brought
  to 9,500 (the disc tracks measure 5,400-8,100). The gain is clamped to 0.3-3 and skipped within ±5%; peaks above
  28,000 are soft-clipped with `tanh`.

### 4. Movies and mod videos

- `hle_moviecdPlayMovie` replaces `0x801384C4` (`src/overrides.json:18`, `src/runtime/movie.c:82-191`). It reads the
  arguments: name, skip callback, loop, rgb24, end frame, two VRAM buffers, `DISPENV[2]`, the shown-buffer pointer
  (`:84-91`). It fades the music out, starts the XA stream and opens libsnd's serial (CD) input (`:108-112`).
- Per raw sector (`:126-181`): subheader submode bit `0x04` marks XA audio, decoded and pushed (mono duplicated to
  stereo). Otherwise a sector whose data starts `60 01` is a video sector, gathered into a 64×2016-byte frame buffer.
  A complete frame is decoded, converted to 15-bit (or left 24-bit), uploaded with GP0 `0xA0` (`:66-73`), held until
  its VBlank at 150 sectors/s (`:165-166`), shown with the game's own `PutDispEnv`/`SetDispMask`, and then the
  game's skip callback runs (`:167-179`).
- `mdec.c`: a 64K-entry lookup for the MPEG-1 AC codes plus EOB `10` and escape `000001` (`src/runtime/mdec.c:63-92`).
  DC is a 10-bit value; AC dequantizes as `(level·q[k]·scale+4)/8`, clamped to ±1024. A float IDCT and JFIF YCbCr→RGB
  follow (`:118-200`).
- `mod_video.c`: the check refuses MPEG-2 (by finding a `000001B5` sequence extension), more than 854×480, more than
  120 s, an undecodable picture, or non-MP2 sound (`src/mods/mod_video.c:21-65`). Playback decodes one VBlank of time
  per loop and puts an RGB24 picture over the display (`Psyz_VideoSetDisplayRGB24`). Its sound is pushed into the XA
  ring at the file's rate, 0.25 s ahead (`:92-155`).

### 5. Mod sounds

- `mod_wav_read` takes PCM 8/16-bit WAV, mono or stereo (mixed down), 8-48 kHz, at least 28 frames, within the length
  limit, at most 64 MB (`src/mods/mod_wav.c:12-68`). `mod_adpcm_encode` tries 5 filters × 13 shifts on every
  28-sample block against the decoder's own history and keeps the least squared error. Flags: 4 loop start, 1 end,
  3 end + repeat (`:71-120`).
- `mod_sounds.c` keeps 16 banks of 512 KB, least recently used first; each holds a mod's sounds once and looped
  (`src/vplus/mod_sounds.c:23-99`). At each key-on (`src/runtime/hw.c:102-124`) it decides whose sound the voice plays.
  The sources are the decomp's `portVoiceCar`/`portVoiceKind`/`portCarGroups` (`:149-159`), a forced sound (car
  select), or a scream: a voice keyed on with sample `0x508C` (male) or `0x5574` (female) within one VBlank of the
  scream (`:131-140`). The voice then plays from the bank (PSY-Z patch 22) with the pitch scale
  `rate/44100 × 4096/pitch` (`:164-199`). `--test-mod-sound` renders 3 s through the SPU to a WAV (`:204-271`).

### 6. Input (`input.c`, `bindings.c`)

- Devices: every SDL gamepad is opened, up to 8, re-enumerated every 60 frames. Devices with product id 0 are skipped
  (virtual devices) (`src/runtime/input.c:115-143`). Four players are assigned by name or automatically
  (`:91-113`). Pads show their player number and a light-bar colour: red, blue, green, yellow (`:64-75`).
- `input_poll`, once per VBlank (`:309-335`), builds the active-low PS1 halfwords `M.pad_buttons[0..1]`:
  - the player's gamepad, mapped by position (`:187-211`; triggers past 8,000, sticks past ±12,000);
  - the action keys (`:265-273`) and player 1's fixed menu keys (`:40-46`);
  - in a match, the Start/Select bindings (`:355-368`);
  - `one_direction`: of Left and Right, the newer press wins; Up and Down together cancel (`:275-295`).

  `update_pads` writes status `0x00`, type `0x41` (digital pad) and the two bytes into the game's pad buffer
  (`src/runtime/hle.c:156-183`).
- Bindings: each player's `chosen[]` overrides the layout's button, or is `BIND_NONE`
  (`src/controls/bindings.c:176, 316-322`). An Alt column defaults to the left stick's directions (`:205-209`). Giving
  a button to one action swaps it away from another (`:347-358`); a key serves one use only (`:250-262`).
  `bind_LayoutApply` wraps the game's layout function and binds the changed actions plus weapon cycling again
  (`:698-715`). In battle, `vplus/humans.c` turns every player's input into the Standard layout's buttons, so only
  one table exists online (`docs/OPTIONS.md:105-113`).
- Analog: steering 0..4096 of full lock, at least 400, from the left stick (`src/runtime/input.c:403-413`); a
  trigger throttle 1024..4096 (`:418-438`). The amounts reach the game through decomp port symbols
  (`src/vplus/humans.c:51-55`), and each PC sends amounts, not buttons (`docs/OPTIONS.md:114-118`).
- Also: easy energy attacks on the D-pad (`src/runtime/input.c:460-491`), retail cheat codes kept working
  (`:337-343`), extra controls (`:556-595`), and Controls-page capture helpers (`:605-801`).

### 7. Rumble and light bar (`rumble.c`)

Each VBlank, for each local human's car record (`src/vplus/rumble.c:100-156`):

| Event | Detection | Motors (low/high) and length |
|---|---|---|
| Wreck | alive to not alive | 1.0/1.0, 600 ms |
| Hit | health dropped by d | `k=min(1, 0.3+d/30)`; `k`/`0.8k`; `100+12·min(d,25)` ms |
| Weapon fired | summed ammo dropped | 0.45/0.6, 110 ms |
| Machine guns | the gun-side byte toggled | 0/0.22, 90 ms |
| Held by the Slam claw or a tornado | either flag set | 0.5/0.3, 80 ms |

The strongest effect wins and the player's strength scales it. Motors are sent as 120 ms pulses renewed within
60 ms, so a stalled game or a lost window stops them (`:69-90`). The light bar shows the player's colour, the team's,
health (≥41% green, ≥13% yellow, else flashing red) or nothing (`:157-170`). Nothing is written to the game. It is
off in menus, in pause, in kill-cam replays, in replays and while spectating (`:1-14, 109`).

### 8. `render_spu_sounds.py`

It works from a full SPU RAM dump (`TM2PC_SPU_DUMP`, `src/ui/options.c:9656`). It finds sample runs from `0x1000`
by their end flags (`tools/audio/render_spu_sounds.py:144-155`), decodes ADPCM (`:30-51`) and simulates PSY-Z's ADSR
envelope (`:54-107`). It then renders candidate "locked" menu sounds and every sample at 22,050 Hz and at the menus'
pitch, with an HTML player page (`:158-207`). It was a design tool for choosing a sound.

## Features and behaviour

| Feature | What it does | Where | Maturity |
|---|---|---|---|
| Disc image reader | `.cue` per-track or whole-disc raw `.bin`, name fallback | `src/runtime/cd.c:37-155` | shipped |
| libcd HLE | File search, reads, CD-DA commands, reports, TOC | `src/runtime/hle.c:317-513` | shipped |
| CD-DA music | Streams tracks, loops, pause/mute, pregap fix | `src/runtime/cd_audio.c:113-264, 586-639` | shipped |
| Custom music slots | default / file / random / order (+ folder) for 19 slots | `src/music/music.c:42-71, 449-492` | shipped |
| Next/previous song | Keys PgDn/PgUp, optional buttons, history, next at end | `src/runtime/cd_audio.c:645-709` | shipped |
| Loudness levelling | Percentile RMS, gain 0.3-3, soft knee | `src/music/music.c:497-535` | shipped |
| Async decode + fades | Thread decode, VBlank swap, 256-frame fade-in, 0.1 s fade-out | `src/runtime/cd_audio.c:50-174, 290-305` | shipped |
| Host volumes | Music / effects / videos, square law, effects trim | `src/runtime/cd_audio.c:450-536` | shipped |
| STR movies | Demux, MDEC v1/v2, XA, double buffer, pacing | `src/runtime/movie.c`, `src/runtime/mdec.c` | shipped |
| Logo skip | SingleTrac logo skippable from frame 1 | `src/runtime/movie.c:100-103` | shipped |
| Mod ending video | MPEG-1/MP2, validated, XA path | `src/mods/mod_video.c` | shipped |
| Mod car sounds | engine/special/scream WAV to ADPCM banks | `src/mods/mod_wav.c`, `src/vplus/mod_sounds.c` | shipped |
| Gamepads | SDL3, hot-plug, 4 players, LEDs, `--list-controllers` | `src/runtime/input.c:52-176` | shipped |
| Rebinding | 12 actions, Alt column, L3/R3, sticks, keys, NONE | `src/controls/bindings.c` | shipped |
| Analog steer/throttle | Stick 400-4096, trigger 1024-4096 | `src/runtime/input.c:403-459` | shipped (needs the hybrid build's port symbols) |
| Energy attacks on buttons | D-pad or any button/key per attack; L1+R1 jump with a 50-250 ms safety | `src/runtime/input.c:460-511`, `src/controls/bindings.c:97-124` | shipped |
| Extra controls | Songs, push-to-talk, scoreboard, quit, text chat | `src/controls/bindings.c:81-88` | shipped |
| Opposite-direction rule | Newest Left/Right wins | `src/runtime/input.c:275-295` | shipped |
| Rumble and light bar | Effects from read-only car state | `src/vplus/rumble.c` | shipped (added 2026-12-05, least tested) |
| SPU sound renderer | Dump to WAV + HTML | `tools/audio/render_spu_sounds.py` | experimental tool |
| Test hooks | `TM2PC_PAD1..4_SCRIPT`, `--tape`, `TM2PC_TEST_*`, `TM2PC_MUSIC_DEBUG`, `TM2PC_RUMBLE_LOG` | `src/runtime/hle.c:92-152`, `src/runtime/input.c:462-473` | shipped (dev) |

## Game knowledge harvested

PS1 addresses throughout; none carries over to the PC exe as is.

**Disc and music**

- The `.DA` files are ISO entries that point into audio tracks 2-11 (`docs/RUNTIME.md:84`). Their roles: FRWYSUB Los
  Angeles, DISH Moscow, PARIS Paris, LAVA Amazonia, RFNEW New York, GLACIER Antarctica, DNMSWP Holland, HONG Hong
  Kong, TMLEVELS Dark Tooth, TMLOGO title and menus, BLANK silence of unknown use (`src/music/music.c:42-61`).
- The game starts a track a little before INDEX 01, inside the 150-sector pregap (`src/runtime/cd_audio.c:182-191`).
  It loops and resumes from the position reports, which carry absolute MSF. The CdReadyCallback pointer is at
  `0x80176B9C` (`src/runtime/hle.c:444-449`).
- The pause menu sends no Pause: it mutes the CD volume and later plays from the saved second (`docs/RUNTIME.md:84`).
  A start past the track's first second is therefore a resume (`src/runtime/cd_audio.c:197-216`).
- CdGetToc must give whole seconds; with frames, the game's range check rejected every report and restarted the
  song (`src/runtime/hle.c:499-503`).
- The Dark Tooth fight uses `audioDarkToothMusicFlag` at `0x80180A05`. The music modes 11 and 10 alternate as each
  song ends: TMLOGO, then TMLEVELS (`src/music/music.c:251-253`).
- The secret arenas are levels 10-12 (Suicide Swamp, Cyburbia, Roof Tops) and play other arenas' tracks. The current
  level is the byte at `0x8016475C+0x18` (`src/music/music.c:51-58, 261`). Levels 1-8 follow the slot order; level 7
  is Holland, confirmed by `MOD_ARENA_PLAYS_AS` (`src/mods/mod_arena.h:7`, `src/music/music.c:228`).
- The disc tracks' loudness is 5,400-8,100 (90th-percentile RMS) (`src/music/music.c:497-501`).

**Movies**

- `moviecdPlayMovie(name, skip, loop, rgb24, end_frame, x0, y0, x1, y1, w, h, DISPENV[2], *shown)` is at
  `0x801384C4` (`src/runtime/movie.c:1-9`). The helpers: PutDispEnv `0x80141BA0`, SetDispMask `0x80141430`,
  SsSetSerialAttr `0x80145EF8`, SsSetSerialVol `0x80145F8C` (`:22-25`).
- The movies run at 15 frames/s at 2x speed (150 sectors/s) (`:14-16`). They are 320×240 shown in 24-bit mode, with
  XA in one sector of 8, stereo, 37.8 kHz (`docs/RUNTIME.md:86-87`).
- STR video sector: `60 01`, sector number at +4, sectors per frame at +6, frame number at +8, width at +16, height
  at +18, 2016 payload bytes from +32 (`src/runtime/movie.c:140-148`).
- Frame header: the halfword count, `0x3800`, the quantizer scale, version 1 or 2. Macroblocks run in columns, top to
  bottom, as Cr, Cb, Y1-Y4. AC codes follow MPEG-1 table B.14; an escape is a 6-bit run plus a 10-bit level. The
  quantization table is libpress's (`src/runtime/mdec.c:4-11, 25-29`).
- XA ADPCM: 18 groups of 128 bytes per sector, 8 units of 28 samples, K0 `{0,60,115,98}`, K1 `{0,0,-52,-55}`
  (`src/runtime/movie.c:33-62`).
- Skip callbacks: the logo's `0x8012B82C` waits 35 frames; the title movie's `movieSkipCheck` is `0x8012D024`
  (`:100-103`).
- `moviePlayEnding` is at `0x8012B898`. INTRO.STR runs `0x4E5` frames. The winner-movie table at `0x801648C4` has 12
  bytes per car: name pointer, frames, wide flag (`src/ui/options.c:9406-9411`). `0x80136D98` plays the winners'
  endings and then YOUWON.STR (`src/profile/profile_hooks.c:5-11`).

**Controls and settings**

- The settings block is at `0x8016475C`: +0 mode (1 tournament), +4 humans, +8+i car-select index, +36 difficulty
  (0-2), +37 world map, +38/+39 the two keypad layouts (`src/ui/options.c:130-145`,
  `src/profile/profile_hooks.c:5-11`).
- `sub_801206F4(layout, port)` binds the 43-row table `D_80162F64` with `sub_80150F70(action, button, port)` and
  commits with `sub_80150FC0(port)`. The car reads the actions in `sub_800DE5F8` (`src/controls/bindings.c:3-13, 32-34`).
- The action codes: 0x16 steer right, 0x17 steer left, 0x18 accelerate, 0x19 brake, 0x1A forward, 0x1B reverse,
  0x1C tight turn, 0x1D turbo, 0x1E machine gun, 0x1F special, 0x21 and 0x20 weapon cycle. The buttons per layout
  (Standard, Run 'N Gun, Control Freak, Deadly Force) are in `src/controls/bindings.c:36-57`. The two cycle rows are
  OpenTM2's swap; the game puts 0x21 on R1 (`docs/OPTIONS.md:96-99`).
- The button numbers 1-14 (`src/controls/bindings.c:65-69`) and the PS1 pad bits (`src/runtime/input.c:24-29`).
  The decoded pad word made by `0x8014A31C` is the raw word inverted and byte-swapped (`src/main.c:166-169`).
- The retail cheats are typed on the D-pad with L1+L2+R1+R2 held (`src/runtime/input.c:337-339`). The energy
  attacks: freeze, rear fire, mines, shield, invisibility, jump, napalm, Minion's volley, rear freeze, weapons for
  health (`src/controls/bindings.c:97-98`). Retail steering is inverted in reverse (`:521-522`).

**Car state and sound**

- The human car record is `0x814` bytes at `0x80187B10` (`src/vplus/cars.h:23-25`, `src/runtime/rebase_table.h:16`).
  The human count is at `0x80181014` (`src/vplus/rumble.c:110`). The fields read (`src/vplus/rumble.c:124-150`,
  `src/runtime/hle.c:56, 63`):

  | Offset | Field |
  |---|---|
  | `+0x1F0` | health (s32) |
  | `+0x186` | maximum health (s16) |
  | `+0x7D6` | ten ammo counts (s16 each) |
  | `+0x9C` | wreck flag |
  | `+0x7CF` | gun side, toggled per shot |
  | `+0xB2`, `+0xB9` | held by the Slam claw, caught in a tornado |
  | `+0x6FC` | x, y, z position |

- A machine-gun bullet does 1-2 health points and a power missile 25 (`src/vplus/rumble.c:135`). The HUD health
  bar turns yellow below 41% and red below 13% (`:162-168`).
- UACORE.VAB, loaded at boot, is the one shared sound bank (`src/vplus/mod_sounds.c:3-4`). `soundPlay(code, port,
  pan, volume)` is at `0x800D3334` and `soundStop` at `0x800D3464`. Sound codes: 25 male scream, 26 female scream, 27
  the menu loop, 57 the Slam lift, 13 Minion's special (`src/vplus/fixes.c:609-645, 1115-1122`).
- Menu sounds: the cursor is sample `0x1A70` (pitch `0x050A`, volume `0x1932`) and select is `0x1264` (volume
  `0x274E`) (`tools/audio/render_spu_sounds.py:159-160`). The menu loop is sample `0xEF4C`, keyed on two voices at
  the game's volume `0x3468` (`src/runtime/cd_audio.c:455, 487-500`).
- SPU ADPCM: 16-byte blocks of 28 samples; filters `{0,60,115,98,122}` and `{0,0,-52,-55,-60}`; pitch `0x1000` is
  44.1 kHz (`src/mods/mod_wav.c:71-74`, `tools/audio/render_spu_sounds.py:110-113`).
- Not understood by the port: VAB, VAG and SEQ files are never parsed. The recompiled libsnd loads them, and the
  port knows samples only by SPU address. TM2's music is CD-DA, and XA appears only inside movies.

## Quality, maturity and risks

- Mature and defensive: generation counters for stale decodes, a fallback to the disc track, pop-free fades,
  read-only rumble, validation of every mod file. Debug switches cover each path (`TM2PC_MUSIC_DEBUG`,
  `TM2PC_SOUND_TRACE`, `TM2PC_RUMBLE_LOG`, `TM2PC_VIDEO_SHOT`). There are no unit tests in the archive; the pad
  scripts feed the build-comparison tests (`tools/test/compare_builds.py:64-156`, `tools/test/net_lockstep.py:54`).
- Narrow scope: raw 2352-byte images only, Mode 2 Form 1 at offset 24 (`src/runtime/cd.c:13, 157-162`). Movie XA
  ignores file/channel numbers and the rate/depth bits (`src/runtime/movie.c:130-138`). The decoder handles frame
  versions 1-2 only (`src/runtime/mdec.c:176-177`). That is fine for TM2 but matters if the code is reused on other
  discs (F5).
- Robustness: `lookup` can read past its 2048-byte buffer on a malformed directory record (`src/runtime/cd.c:200-211`);
  the risk is low because the image is the player's own dump. Mod videos may come from servers and are decoded by
  pl_mpeg, which is not a hardened decoder (`src/mods/mod_video.c:1-8`). Whole songs are decoded into memory: a
  10-minute song is about 100 MB of PCM (`src/music/music.c:537-575`).
- Possible online divergence (unverified): `pick_random` draws from `SDL_rand` (`src/music/music.c:334-345`), and
  online code seeds `SDL_rand` for picks meant to match on every machine (`src/ui/options.c:3807, 1525-1528`). A
  machine with random music may draw extra numbers. The author avoided `SDL_rand` for mod-arena music for this very
  reason (`src/music/music.c:229`).
- Small defects: `bind_player1_defaults` resets neither the text-chat binding nor the Start/Select keys, so one
  profile's choice can carry into the next (`src/controls/bindings.c:532-560`). The tool maps reserved ADPCM shifts
  13-15 to ×512, while `movie.c` maps them to shift 9 (×8), which matches psx-spx (`render_spu_sounds.py:37-38` vs
  `src/runtime/movie.c:46`).
- Docs drift: `docs/RUNTIME.md:89` still calls TMLEVELS unconfirmed and the music page planned; the code settled both.
- Dependencies: analog steering and throttle and mod sounds need the hybrid build's decomp port symbols
  (`src/vplus/humans.c:51-55`, `src/vplus/mod_sounds.c:149-150`).

## Relevance to the TM2 PC mod

**Features the mod lacks entirely (no roadmap ID yet; see handoff H15 and rosetta pilot 09)**

- **Music without the CD and custom music** (technique-port + code-reuse, L). Intercept the PC exe's MCI CD calls,
  through a proxy `winmm.dll` or an import redirect into `.tm2code` (an owner decision), and play files instead.
  - Port OpenTM2's slot model and settings grammar, the decode thread with a VBlank swap, the fades, the levelling,
    and the decoders (dr_mp3, dr_flac and stb_vorbis are public domain; `music.c` is MIT).
  - Port the three rules that made it work: a start past the track's first second is a resume
    (`src/runtime/cd_audio.c:197-216`); report positions inside the game's own track (`:321-334`); stop the old song
    at once when another is asked for, or the last arena's song is heard as the next battle starts (`:219-232`).
  - Map the slots for the Dark Tooth fight (two alternating tracks) and the secret arenas.
- **Gamepad rumble and light bar** (technique-port, M). `rumble.c` writes nothing, so the PC version can live outside
  the exe: a helper that reads process memory, as the scripted test kit already does, and drives XInput or SDL. It
  needs the PC offsets of the car-record fields above. Use the effect table and the 120 ms renewed pulses.
- **Gamepad support and rebinding** (knowledge/technique, M-L). SDL position mapping, deadzone 12,000, trigger 8,000,
  analog curves, virtual-device filtering, opposite-direction handling. This first needs the PC exe's input API, which
  is unknown.
- **Per-car sounds** (knowledge, M; D9, F6). Imported cars need an engine, special and scream sound. Reuse the WAV
  limits (4/6/4 s, 8-48 kHz), the pitch-scale formula, the sound codes and the scream codes 25/26.
- **Square-law volume sliders and the -1.5 dB effects trim** (technique, S), for any new audio option.

**By roadmap ID**

- **N14** (knowledge + technique, M): the car-record fields (health, maximum health, ammo, wreck flag, position) are
  the bot's damage, death and ammo metrics; treat them as hypotheses for the PC record, since rosetta 01 found the
  stats block identical. The pad-script timeline format (`src/runtime/hle.c:92-152`) and the stuck recovery
  (`:25-90`; under 120 units in 45 VBlanks, back out turning for 90, forward for 40, switch sides after 4 tries) port
  directly to the PowerShell bot. The action codes 0x16-0x21 and the 43-row table are anchors for injecting actions
  instead of keys.
- **N12** (technique, S-M): per-instance pad scripts drive two linked instances in `tools/test/net_lockstep.py:54`. The
  same pattern fits the two-PC test.
- **N13/F2** (knowledge, S): the difficulty byte (settings `+36`, 0-2, default medium, `src/settings.c:290`) and the
  level byte (`+0x18`) are anchors for finding the PC's settings block.
- **N17** (technique, S): a new level reusing a stock level slot needs music. Remap a stock track (random or fixed)
  and keep the reported position consistent (`src/music/music.c:218-245`, `src/runtime/cd_audio.c:81-84`).
- **F5, D10** (tooling, M): `mdec.c` with `movie.c`'s XA decoder is a 400-line base for a standalone STR to PNG/WAV
  extractor: car-select pictures, and TM1, Jet Moto or Warhawk FMV (their formats unverified). The SPU ADPCM
  decoder/encoder and the envelope tool handle PS1 sound sources (F5, and D9's PS1 game Rogue Trip).
- **Adopting or contributing (H11, H12)**: if the owner adopts OpenTM2, all of this comes free on the PS1 base. If
  collaborating, the small defects above make good first upstream reports.
- No relevance to N1, N4-N10, N15, N16, N18, D1-D8, D11, F1, F3, F4 or F9.

## Open questions

1. Which MCI commands does the PC exe use (time format, play from/to, status polling, notify), and does it loop and
   resume from polled positions as the PS1 does from CD reports?
2. Does the PC CD keep the PS1 track order (2-11) and the Dark Tooth two-track alternation?
3. Which input API does the PC exe use (DirectInput, the winmm joystick API, keyboard polling), and does it read
   analog axes?
4. Does the PC exe have an equivalent of `D_80162F64` and the four layouts?
5. Does PC keyboard steering cancel when Left and Right are both held?
6. What format do the PC's own movies and sound files use?
7. Is a helper DLL acceptable in the release kits, or must everything live in the exe's added sections?
8. Do the PC car records match the PS1 offsets listed above?
9. Does the owner want custom music, rumble or controller rebinding on the roadmap, and with what priority?

## Task checklist for a future session

- [ ] Read rosetta pilot 09 when it is done. List the PC exe's winmm, DirectSound and input imports and their call
      sites, and add them to the rosetta address map.
- [ ] Log every MCI call in a scripted run (track, flags, time format). Build a table of which track plays where:
      arenas, menus, Dark Tooth, Minion, secret arenas. Compare it with `src/music/music.c:42-71`.
- [ ] Find how the PC exe loops and resumes music. Write the emulation contract from
      `src/runtime/cd_audio.c:197-216, 321-334` and `src/runtime/hle.c:444-468`.
- [ ] Get the owner's decision on the host mechanism (QUESTIONS.md): proxy DLL or in-exe code.
- [ ] Prototype "music without the CD": track to file, `default/file/random/order`, `at_end`, levelling, fades,
      threaded decode, with the attribution noted. Apply the game's own music volume.
- [ ] Test it in the kit: every arena, pause and resume, tournament transitions, the Dark Tooth fight, Alt-Tab.
- [ ] Locate the PC car-record fields (health, maximum health, ammo, wreck flag, position) from the PS1 offsets above.
      Confirm them by reading memory in game, then add them to the N14 bot's reader.
- [ ] Port the stuck recovery (`src/runtime/hle.c:25-90`) and a VBlank-timed input script format to the N14 bot and
      the N12 two-PC test.
- [ ] Find the PC action-binding table using the layout values in `src/controls/bindings.c:36-57` as a byte pattern.
- [ ] Test PC keyboard Left+Right; if it cancels, propose porting `one_direction` (`src/runtime/input.c:275-295`).
- [ ] Prototype an external rumble helper (memory reads only), using `src/vplus/rumble.c:56-90, 100-156`.
- [ ] Tooling: a standalone STR to PNG/WAV extractor from `mdec.c` and `movie.c` (MIT, credited). Test it on the TM2
      PS1 disc, and on TM1 or Rogue Trip if owned. Write down any frame version or XA layout differences.
- [ ] Feed the results into H15 and rosetta 09. With the owner's approval (H12), report the small defects upstream.
