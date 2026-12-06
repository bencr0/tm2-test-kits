"""Describe a TM2 PC sound bank (.GRY) file: header, programs, voices and waves (static; reads the file only).

Usage: python -I audio_grydump.py BANK.GRY [--waves]

The layout follows the 1997 PC exe's bank loader (0x4BB1F0, with 0x4BB03C, 0x4BAC7C and 0x4BA95C; see
rosetta/09-audio-and-music.md). It was written from the disassembly and has NOT yet been checked on a real bank:
treat any mismatch it reports as a question about this layout, not about the file.

  u32 magic 0x03067027
  u32 programs, tone slots, voice slots, waves      (the slot counts are the loader's memory sizes)
  per program: u32 instances; tone: 5 x u32 (the 5th = voice count); voice count x (8 x u32)
  1 byte the loader skips
  per wave: 0x1C-byte header (PCMWAVEFORMAT at +4: format, channels, rate, bytes/s, block align, bits;
            data size at +0x18), then the data

Voice dwords are printed in the file's order, which the loader stores at voice +0x00, +0x04, +0x08, +0x10, +0x14,
+0x0C, +0x18, +0x1C. Known meanings: +0x00 wave index, +0x04 volume (0-127), +0x0C loop flag (1 = loops),
+0x10 semitone offset (0-24), +0x18 and +0x1C the low and high semitone offsets a sound's
pitch value (0-99) moves between. The program index is the sound code the game passes to soundPlay.

The loader's limits are checked: at most 70 waves (two 70-entry arrays on its stack) and at most 0x2625A0 bytes from
the wave headers to the end of the file (one fixed allocation, read without a size check).
"""
import struct
import sys

MAGIC = 0x03067027
MAX_WAVES = 70
MAX_WAVE_BYTES = 0x2625A0
VOICE_ORDER = (0x00, 0x04, 0x08, 0x10, 0x14, 0x0C, 0x18, 0x1C)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    data = open(sys.argv[1], 'rb').read()
    show_waves = '--waves' in sys.argv[2:]
    if len(data) < 20:
        sys.exit('too short for a header')
    magic, n_prog, n_tone, n_voice, n_wave = struct.unpack_from('<5I', data, 0)
    print('size %d bytes, magic %08x (%s)' % (len(data), magic, 'ok' if magic == MAGIC else 'NOT the expected magic'))
    print('programs %d, tone slots %d, voice slots %d, waves %d' % (n_prog, n_tone, n_voice, n_wave))
    pos, sum_tone, sum_voice = 20, 0, 0
    for p in range(n_prog):
        if pos + 24 > len(data):
            sys.exit('file ends inside program %d' % p)
        inst = struct.unpack_from('<I', data, pos)[0]
        tone = struct.unpack_from('<5I', data, pos + 4)
        pos += 24
        nv = tone[4]
        voices = []
        for v in range(nv):
            if pos + 32 > len(data):
                sys.exit('file ends inside program %d voice %d' % (p, v))
            raw = struct.unpack_from('<8i', data, pos)
            voices.append(dict(zip(VOICE_ORDER, raw)))
            pos += 32
        sum_tone += inst
        sum_voice += inst * nv
        desc = ', '.join('wave %d vol %d loop %d note %d bend %d..%d' % (v[0x00], v[0x04], v[0x0C], v[0x10], v[0x18],
                                                                   v[0x1C]) for v in voices)
        print('program %3d (0x%02x): instances %d, tone %s, %d voice(s): %s' % (p, p, inst, list(tone[:4]), nv, desc))
    print('sum of instances %d (header tone slots %d), sum of voice slots %d (header %d)' % (
        sum_tone, n_tone, sum_voice, n_voice))
    pos += 1  # the byte the loader skips
    region = len(data) - pos
    print('wave region from 0x%x: %d bytes (loader limit %d: %s)' % (
        pos, region, MAX_WAVE_BYTES, 'ok' if region <= MAX_WAVE_BYTES else 'TOO LARGE'))
    print('waves %d (loader limit %d: %s)' % (n_wave, MAX_WAVES, 'ok' if n_wave <= MAX_WAVES else 'TOO MANY'))
    for w in range(n_wave):
        if pos + 0x1C > len(data):
            print('file ends before wave %d' % w)
            break
        tag, ch, rate, bps, align, bits = struct.unpack_from('<HHIIHH', data, pos + 4)
        size = struct.unpack_from('<I', data, pos + 0x18)[0]
        if show_waves:
            secs = size / bps if bps else 0
            print('wave %2d at 0x%06x: format %d, %d ch, %d Hz, %d bit, %d bytes (%.2f s)' % (
                w, pos, tag, ch, rate, bits, size, secs))
        pos += 0x1C + size
    print('end of the last wave at 0x%x, file size 0x%x (%s)' % (
        pos, len(data), 'match' if pos == len(data) else 'MISMATCH: check the layout'))


if __name__ == '__main__':
    main()
