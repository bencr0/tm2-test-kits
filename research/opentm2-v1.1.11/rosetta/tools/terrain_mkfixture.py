"""Make small synthetic TERRAIN files (made-up numbers, no game data) to test terrain_dump.py, and check its output.

    python -I terrain_mkfixture.py OUTDIR                 writes OUTDIR/TEST.PTS, TEST.GRP and TEST.RMP
    python -I terrain_mkfixture.py OUTDIR --check DUMP.json
                                                          compares terrain_dump.py's JSON for OUTDIR with them

The files follow the field list in terrain_dump.py (formats as decoded by OpenTM2, MIT) and the game's sizes:
the PTS is 0xD20 bytes (140 records, 7 used), the GRP 6036 bytes, the RMP 6300 bytes (225 records, 3 used).
They hold 7 route points and 4 sections, one of each shape (a box, a triangle, a rotated box and a cut-corner
box), with errors put in on purpose: a one-way link, a link to a point that does not exist and two points whose
section byte does not match their place. Nothing here comes from the game.
"""
import json
import os
import struct
import sys

STEM = 'TEST'

# route points: (x, y, z, section byte, [(link, lane), ...])
POINTS = [
    (500, 500, 0, 0, [(1, 2), (2, 0), (6, -1)]),
    (2800, 100, 0, 1, [(0, 2), (3, 1)]),
    (500, 2700, 200, 2, [(0, 0), (4, 2)]),            # 2 -> 4 is one-way
    (5100, 500, 0, 3, [(1, 1), (4, -2), (5, 0), (6, 2)]),
    (5050, 900, 0, 3, [(3, -2)]),                     # in the cut corner of section 3: in no box
    (2100, 900, 0, 1, [(3, 0), (9, 1)]),              # outside the triangle; links to a point that does not exist
    (900, 100, 0, 0, [(0, -1), (3, 2)]),
]
# sections: (x, y, floor, width, length, rotated, sin, cos, shape, first surface, last surface)
SECTIONS = [
    (0, 0, 0, 1000, 1000, 0, 0, 4096, 0, 0, 1),
    (2000, 0, 0, 1000, 1000, 0, 0, 4096, 2, 2, 2),
    (0, 3000, 200, 1000, 500, 1, 2896, 2896, 0, 2, 2),
    (5000, 0, 0, 1000, 1000, 0, 0, 4096, 1, 0, 0),
]
NEXT = {(0, 1): 0, (0, 3): 0, (1, 3): 1, (3, 0): 3}  # next-node table entries (others -1)
NSEC = {(0, 1): 1, (0, 3): 1, (1, 3): 3, (3, 0): 1}
SPEED = {(1, 3): 30, (3, 1): 40}
# surfaces: (type, f1, sc, w, l, sn, cs, h0, h1, h2, h3, x, y)
SURFACES = [
    (0, 0, 0, 400, 800, 0, 4096, 0, 0, 100, 100, 100, 100),
    (0, 1, 0, 300, 300, 0, 4096, 50, 50, 50, 50, 600, 100),
    (2, 0, 200, 600, 0, 1024, 0, 0, 0, 0, 0, 2500, 500),
]
# what terrain_dump.py should find: point -> (section, matched)
EXPECT_SECTION = {0: (0, True), 1: (1, True), 2: (2, True), 3: (3, True), 4: (3, False), 5: (3, False),
                  6: (0, True)}
EXPECT_ONE_WAY = [[2, 4]]
EXPECT_MISSING = [[5, 9]]


def build():
    pts = bytearray(0xD20)
    for i, (x, y, z, sec, links) in enumerate(POINTS):
        o = 24 * i
        struct.pack_into('<iih', pts, o, x, y, z)
        for k, (t, lane) in enumerate(links):
            struct.pack_into('<h', pts, o + 0x0A + 2 * k, t)
            struct.pack_into('<b', pts, o + 0x12 + k, lane)
        pts[o + 0x16], pts[o + 0x17] = len(links), sec
    grp = bytearray(6036)
    for i, (x, y, fl, w, ln, rot, sn, cs, shape, first, last) in enumerate(SECTIONS):
        struct.pack_into('<3i', grp, 0x0C + 12 * i, x, y, fl)
        struct.pack_into('<i', grp, 0x1B0 + 4 * i, w)
        struct.pack_into('<i', grp, 0x23C + 4 * i, ln)
        struct.pack_into('<h', grp, 0x2C8 + 2 * i, sn)
        struct.pack_into('<h', grp, 0x30E + 2 * i, cs)
        grp[0x11D2 + i], grp[0x11F5 + i], grp[0x123B + i] = rot, 1, shape
        grp[0x174A + i], grp[0x176D + i] = first, last
    for a in range(35):
        for b in range(35):
            struct.pack_into('<b', grp, 0x354 + 35 * a + b, NEXT.get((a, b), -1))
            struct.pack_into('<b', grp, 0x81D + 35 * a + b, NSEC.get((a, b), a))
            grp[0x1281 + 35 * a + b] = SPEED.get((a, b), 0)
    grp[0x1790] = len(SECTIONS)
    rmp = bytearray(6300)
    for k, r in enumerate(SURFACES):
        struct.pack_into('<BBhhhhh4hii', rmp, 28 * k, *r)
    return pts, grp, rmp


def check(dump_path):
    d = json.load(open(dump_path))['stems'][STEM]
    fails, n = [], 0

    def eq(what, got, want):
        nonlocal n
        n += 1
        if got != want:
            fails.append('%s: got %r, want %r' % (what, got, want))

    eq('point count', len(d['points']), len(POINTS))
    for i, (x, y, z, sec, links) in enumerate(POINTS):
        p = d['points'][i]
        eq('point %d place' % i, (p['x'], p['y'], p['z'], p['section']), (x, y, z, sec))
        eq('point %d links' % i, [tuple(lk) for lk in p['links']], links)
    eq('section count', d['section_count'], len(SECTIONS))
    for i, (x, y, fl, w, ln, rot, sn, cs, shape, first, last) in enumerate(SECTIONS):
        s = d['sections'][i]
        eq('section %d' % i, (s['x'], s['y'], s['floor'], s['width'], s['length'], s['rotated'], s['sin'],
                              s['cos'], s['shape'], s['first_surface'], s['last_surface']),
           (x, y, fl, w, ln, rot, sn, cs, shape, first, last))
    for (a, b), v in NEXT.items():
        eq('next-node %d,%d' % (a, b), d['tables']['next_node'][a][b], v)
    for (a, b), v in NSEC.items():
        eq('next-section %d,%d' % (a, b), d['tables']['next_section'][a][b], v)
    for (a, b), v in SPEED.items():
        eq('speed %d,%d' % (a, b), d['tables']['speed'][a][b], v)
    eq('surface count', len(d['surfaces']), len(SURFACES))
    for k, r in enumerate(SURFACES):
        s = d['surfaces'][k]
        eq('surface %d' % k, (s['type'], s['f1'], s['sc'], s['w'], s['l'], s['sn'], s['cs'], *s['h'], s['x'],
                              s['y']), r)
    got = {e['id']: (e['section_at'], e['matched']) for e in d['point_sections']}
    for i, want in EXPECT_SECTION.items():
        eq('section lookup for point %d' % i, got.get(i), want)
    eq('one-way links', d['one_way'], EXPECT_ONE_WAY)
    eq('missing link targets', d['missing'], EXPECT_MISSING)
    eq('unreachable from point 0', d.get('unreachable_from_0'), [])
    for f in fails:
        print('FAIL ' + f)
    print('%d of %d checks passed' % (n - len(fails), n))
    return not fails


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = sys.argv[1]
    if '--check' in sys.argv:
        sys.exit(0 if check(sys.argv[sys.argv.index('--check') + 1]) else 1)
    os.makedirs(out, exist_ok=True)
    for ext, data in zip(('PTS', 'GRP', 'RMP'), build()):
        with open(os.path.join(out, '%s.%s' % (STEM, ext)), 'wb') as f:
            f.write(data)
    print('wrote %s.PTS, %s.GRP, %s.RMP in %s' % (STEM, STEM, STEM, out))


if __name__ == '__main__':
    main()
