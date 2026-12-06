"""Print what a Twisted Metal 2 TERRAIN folder holds: the route points (.PTS), the sections and their tables (.GRP)
and the surfaces (.RMP), as text or JSON. Formats as decoded by OpenTM2, MIT (see the field list below).

    python -I terrain_dump.py FOLDER [STEM ...] [--json OUT.json] [--points N] [--surfaces N] [--tables]

FOLDER holds <STEM>.PTS, <STEM>.GRP and <STEM>.RMP (any letter case; a missing file is skipped). Without STEM,
every stem found in the folder is dumped. The game keeps the counts in code, not in the files (the route point and
surface counts are set by each level's loader; the section count is a byte in the GRP), so the script guesses
them: route points and surfaces up to the last record that is not all zero. --points and --surfaces give the
game's numbers instead (they then apply to every stem given). --tables also prints the four 35 x 35 section tables.

Checks it makes: links to points that do not exist, more than 4 links, one-way links, points that point 0 cannot
reach, counts over the game's limits (140 points, 35 sections, 225 surfaces), section surface ranges outside the
RMP, and each point's section byte against the section the game's own section lookup finds for the point (the
PC exe's worldSectionAt, re-implemented here from its code; OpenTM2 has the same logic).

UNTESTED ON REAL GAME FILES: it was checked only on synthetic files made by terrain_mkfixture.py. The files are
read, never changed. No game data is stored in this script.

Field list (offsets in bytes; s = signed, u = unsigned):
  PTS: 24-byte records: +0 x s32, +4 y s32, +8 z s16, +0x0A links[4] s16, +0x12 lanes[4] s8 (the link's speed
       class), +0x16 link count u8, +0x17 section u8. The PC copies 0xD20 bytes (140 records).
  GRP: 6036 bytes. +0x00 12 bytes not used by the code read so far; +0x0C box corner x, y and floor z, s32 x 3
       per section; +0x1B0 width s32[35]; +0x23C length s32[35]; +0x2C8 sin s16[35]; +0x30E cos s16[35] (4096 =
       1.0); +0x354 next-node table s8[35][35] ([from section][to section]: the exit point to drive to, -1 none);
       +0x81D next-section table s8[35][35]; +0xCE6 link table s8[35][35]; +0x11AF follow u8[35]; +0x11D2 rotated
       u8[35]; +0x11F5 has-floor u8[35]; +0x1218 has-drop u8[35]; +0x123B shape u8[35] (0 box, 1 cut-corner box,
       2 triangle); +0x125E ground u8[35]; +0x1281 speed table u8[35][35]; +0x174A first surface u8[35]; +0x176D
       last surface u8[35]; +0x1790 section count u8.
  RMP: 28-byte records (225 = 6300 bytes): +0 type u8, +1 f1 u8, +2 sc s16, +4 w s16, +6 l s16, +8 sn s16,
       +0x0A cs s16, +0x0C h[4] s16, +0x14 x s32, +0x18 y s32.
"""
import json
import os
import struct
import sys

PTS_REC, RMP_REC = 24, 28
MAX_POINTS, MAX_SECTIONS, MAX_SURFACES = 140, 35, 225
GRP_SIZE, RMP_SIZE, PTS_COPY = 6036, 6300, 0xD20
N = 35


def arg(name, default=None):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


def find_files(folder):
    """{stem: {'PTS': path, 'GRP': path, 'RMP': path}} for the files in folder, any letter case."""
    out = {}
    for name in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(name)
        ext = ext[1:].upper()
        if ext in ('PTS', 'GRP', 'RMP') and os.path.isfile(os.path.join(folder, name)):
            out.setdefault(stem.upper(), {})[ext] = os.path.join(folder, name)
    return out


def last_nonzero(data, size):
    n = len(data) // size
    while n and not any(data[(n - 1) * size:n * size]):
        n -= 1
    return n


def parse_pts(data, count=None):
    records = len(data) // PTS_REC
    if count is None:
        count = last_nonzero(data, PTS_REC)
    points = []
    for i in range(min(count, records)):
        x, y, z = struct.unpack_from('<iih', data, PTS_REC * i)
        links = struct.unpack_from('<4h', data, PTS_REC * i + 0x0A)
        lanes = struct.unpack_from('<4b', data, PTS_REC * i + 0x12)
        n, sec = data[PTS_REC * i + 0x16], data[PTS_REC * i + 0x17]
        used = min(n, 4)
        points.append(dict(id=i, x=x, y=y, z=z, section=sec, link_count=n,
                           links=[[links[k], lanes[k]] for k in range(used)]))
    return points, records


def parse_grp(data):
    def arr(fmt, off, n=N):
        return list(struct.unpack_from('<%d%s' % (n, fmt), data, off))

    def table(off, signed):
        return [list(struct.unpack_from('<%d%s' % (N, 'b' if signed else 'B'), data, off + N * a)) for a in range(N)]

    count = data[0x1790]
    pos = [struct.unpack_from('<3i', data, 0x0C + 12 * i) for i in range(N)]
    w, ln = arr('i', 0x1B0), arr('i', 0x23C)
    sn, cs = arr('h', 0x2C8), arr('h', 0x30E)
    byte_fields = dict(follow=0x11AF, rotated=0x11D2, has_floor=0x11F5, has_drop=0x1218, shape=0x123B,
                       ground=0x125E, first_surface=0x174A, last_surface=0x176D)
    sections = []
    for i in range(N):
        s = dict(id=i, x=pos[i][0], y=pos[i][1], floor=pos[i][2], width=w[i], length=ln[i], sin=sn[i], cos=cs[i])
        for k, off in byte_fields.items():
            s[k] = data[off + i]
        sections.append(s)
    tables = dict(next_node=table(0x354, True), next_section=table(0x81D, True), link=table(0xCE6, True),
                  speed=table(0x1281, False))
    return dict(count=count, header=data[:12].hex(), sections=sections, tables=tables)


def parse_rmp(data, count=None):
    records = len(data) // RMP_REC
    if count is None:
        count = last_nonzero(data, RMP_REC)
    out = []
    for k in range(min(count, records)):
        t, f1, sc, w, ln, sn, cs, h0, h1, h2, h3, x, y = struct.unpack_from('<BBhhhhh4hii', data, RMP_REC * k)
        out.append(dict(id=k, type=t, f1=f1, sc=sc, w=w, l=ln, sn=sn, cs=cs, h=[h0, h1, h2, h3], x=x, y=y))
    return out, records


def s32(v):
    """The value as a signed 32-bit register holds it (products and differences wrap as on the x86)."""
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v & 0x80000000 else v


def tdiv(a, b):
    """C integer division (rounds toward zero), as x86 idiv."""
    a, b = s32(a), s32(b)
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def section_at(grp, x, y, z):
    """The section the game finds for a point: (section, matched). Re-implemented from the PC exe's worldSectionAt
    (0x42CBA8 in the x97n exe): the first box (in order) that holds (x, y) and whose floor is below z + 80 wins;
    a box that holds the point but whose floor is not below it is remembered and the search goes on; with no box
    at all, the answer is the last section (count - 1)."""
    secs, count = grp['sections'], grp['count']
    r, matched = count - 1, False
    z += 80
    for i in range(min(count, N)):
        s = secs[i]
        dx, dy = s32(x - s['x']), s32(y - s['y'])
        if s['rotated']:
            dx, dy = (tdiv(dx * s['cos'] - dy * s['sin'], 4096), tdiv(dy * s['cos'] + dx * s['sin'], 4096))
        w, ln = s['width'], s['length']
        inside = False
        try:
            if 0 <= dx <= w and 0 <= dy <= ln:
                if s['shape'] == 0:
                    inside = True
                elif s['shape'] == 2:
                    inside = dy <= tdiv(dx * ln, w)
                elif s['shape'] == 1:
                    hw, hl = tdiv(w, 4), tdiv(ln, 2)
                    if dx < hw:
                        inside = dx > tdiv(((dy - hl) if dy > hl else (hl - dy)) * hw, hl)
                    elif dx < w - hw:
                        inside = True
                    else:
                        ex = dx - tdiv(w * 3, 4)
                        t = s32(dy * hw if dy < hl else (hl - (dy - hl)) * hw)
                        inside = ex < tdiv(t, hl)
        except ZeroDivisionError:      # the game would fault (idiv by 0): a zero-sized box
            inside = False
        if inside:
            r, matched = i, True
            if s['floor'] < z:
                break
    return r, matched


def check(stem, pts, grp, rmp, out):
    probs = out['problems']
    if pts is not None:
        n = len(pts)
        if n > MAX_POINTS:
            probs.append('%d route points: the game copies only %d' % (n, MAX_POINTS))
        succ = {p['id']: [lk[0] for lk in p['links']] for p in pts}
        for p in pts:
            if p['link_count'] > 4:
                probs.append('point %d: link count %d (4 at most)' % (p['id'], p['link_count']))
            for t in succ[p['id']]:
                if not 0 <= t < n:
                    out['missing'].append([p['id'], t])
                elif p['id'] not in succ[t]:
                    out['one_way'].append([p['id'], t])
        for a, b in out['missing']:
            probs.append('point %d links to point %d, which does not exist' % (a, b))
        if n:
            seen, todo = {0}, [0]
            while todo:
                u = todo.pop()
                for t in succ.get(u, []):
                    if 0 <= t < n and t not in seen:
                        seen.add(t)
                        todo.append(t)
            out['unreachable_from_0'] = sorted(set(range(n)) - seen)
    if grp is not None:
        if grp['count'] > MAX_SECTIONS:
            probs.append('section count %d (35 at most)' % grp['count'])
        if rmp is not None:
            for s in grp['sections'][:grp['count']]:
                if s['last_surface'] >= len(rmp) or s['first_surface'] > s['last_surface']:
                    probs.append('section %d: surfaces %d..%d, but %d surfaces were read' % (
                        s['id'], s['first_surface'], s['last_surface'], len(rmp)))
        if pts is not None:
            for p in pts:
                sec, matched = section_at(grp, p['x'], p['y'], p['z'])
                out['point_sections'].append(dict(id=p['id'], byte=p['section'], section_at=sec, matched=matched))
                if not matched:
                    probs.append('point %d: in no section box (the lookup falls back to section %d); byte %d' % (
                        p['id'], sec, p['section']))
                elif sec != p['section']:
                    probs.append('point %d: section byte %d, but the lookup finds section %d' % (
                        p['id'], p['section'], sec))
                if p['section'] >= grp['count']:
                    probs.append('point %d: section byte %d >= section count %d' % (p['id'], p['section'],
                                                                                    grp['count']))
    if rmp is not None and len(rmp) > MAX_SURFACES:
        probs.append('%d surfaces (225 at most)' % len(rmp))


def dump(folder, stem, files, npoints, nsurf):
    out = dict(stem=stem, files={}, problems=[], one_way=[], missing=[], point_sections=[])
    data = {}
    for ext in ('PTS', 'GRP', 'RMP'):
        if ext in files:
            data[ext] = open(files[ext], 'rb').read()
            out['files'][ext] = dict(name=os.path.basename(files[ext]), bytes=len(data[ext]))
    pts = grp = rmp = None
    if 'PTS' in data:
        pts, recs = parse_pts(data['PTS'], npoints)
        out['points'], out['point_records'] = pts, recs
        if len(data['PTS']) % PTS_REC:
            out['problems'].append('PTS size %d is not a multiple of 24' % len(data['PTS']))
    if 'GRP' in data:
        if len(data['GRP']) < GRP_SIZE:
            out['problems'].append('GRP is %d bytes, %d expected: not read' % (len(data['GRP']), GRP_SIZE))
        else:
            if len(data['GRP']) != GRP_SIZE:
                out['problems'].append('GRP is %d bytes, %d expected' % (len(data['GRP']), GRP_SIZE))
            grp = parse_grp(data['GRP'])
            out['section_count'] = grp['count']
            out['header'] = grp['header']
            c = min(grp['count'], N)
            out['sections'] = grp['sections'][:c]
            out['tables'] = {k: [row[:c] for row in v[:c]] for k, v in grp['tables'].items()}
    if 'RMP' in data:
        rmp, recs = parse_rmp(data['RMP'], nsurf)
        out['surfaces'], out['surface_records'] = rmp, recs
        if len(data['RMP']) != RMP_SIZE:
            out['problems'].append('RMP is %d bytes, %d expected' % (len(data['RMP']), RMP_SIZE))
    check(stem, pts, grp, rmp, out)
    return out


def show(o, tables):
    files = ', '.join('%s %d bytes' % (f['name'], f['bytes']) for f in o['files'].values())
    print('== %s  (%s)' % (o['stem'], files or 'no files'))
    if 'points' in o:
        print('route points: %d  (records in the file: %d)' % (len(o['points']), o['point_records']))
        print('  %4s %7s %7s %6s %4s  links (point:lane)' % ('id', 'x', 'y', 'z', 'sec'))
        for p in o['points']:
            print('  %4d %7d %7d %6d %4d  %s' % (p['id'], p['x'], p['y'], p['z'], p['section'],
                                              ' '.join('%d:%d' % (t, ln) for t, ln in p['links'])))
    if 'sections' in o:
        print('sections: %d  (the count byte at GRP+0x1790)' % o['section_count'])
        print('  %3s %7s %7s %6s %6s %6s %3s %6s %6s %5s %3s %5s %4s %4s %6s  surfaces' % (
            'id', 'x', 'y', 'floor', 'width', 'length', 'rot', 'sin', 'cos', 'shape', 'fol', 'floor', 'drop',
            'grnd', ''))
        for s in o['sections']:
            print('  %3d %7d %7d %6d %6d %6d %3d %6d %6d %5d %3d %5d %4d %4d %6s  %d..%d' % (
                s['id'], s['x'], s['y'], s['floor'], s['width'], s['length'], s['rotated'], s['sin'], s['cos'],
                s['shape'], s['follow'], s['has_floor'], s['has_drop'], s['ground'], '', s['first_surface'],
                s['last_surface']))
        if int(o['header'], 16):
            print('  header bytes (not zero): %s' % o['header'])
        if tables:
            for name, t in o['tables'].items():
                print('  table %s [from section][to section]:' % name)
                for a, row in enumerate(t):
                    print('    %2d: %s' % (a, ' '.join('%4d' % v for v in row)))
    if 'surfaces' in o:
        print('surfaces: %d  (records in the file: %d)' % (len(o['surfaces']), o['surface_records']))
        print('  %3s %4s %3s %6s %6s %6s %6s %6s %27s %7s %7s' % ('id', 'type', 'f1', 'sc', 'w', 'l', 'sn', 'cs',
                                                                 'h0..h3', 'x', 'y'))
        for r in o['surfaces']:
            print('  %3d %4d %3d %6d %6d %6d %6d %6d %27s %7d %7d' % (
                r['id'], r['type'], r['f1'], r['sc'], r['w'], r['l'], r['sn'], r['cs'],
                ' '.join('%6d' % v for v in r['h']), r['x'], r['y']))
    if o['one_way']:
        print('one-way links: %s' % ', '.join('%d->%d' % tuple(x) for x in o['one_way']))
    if o.get('unreachable_from_0'):
        print('points point 0 cannot reach: %s' % ', '.join(str(x) for x in o['unreachable_from_0']))
    print('problems: %d' % len(o['problems']))
    for p in o['problems']:
        print('  - %s' % p)
    print()


def main():
    args = [a for a in sys.argv[1:]]
    if not args or args[0].startswith('-'):
        sys.exit(__doc__)
    folder = args[0]
    skip = set()
    for k, a in enumerate(args):
        if a in ('--json', '--points', '--surfaces'):
            skip.update((k, k + 1))
    stems = [a.upper() for k, a in enumerate(args[1:], 1) if k not in skip and not a.startswith('--')]
    npoints = int(arg('--points')) if arg('--points') else None
    nsurf = int(arg('--surfaces')) if arg('--surfaces') else None
    found = find_files(folder)
    result = {}
    for stem in (stems or sorted(found)):
        o = dump(folder, stem, found.get(stem, {}), npoints, nsurf)
        result[stem] = o
        show(o, '--tables' in sys.argv)
    if arg('--json'):
        with open(arg('--json'), 'w') as f:
            json.dump(dict(stems=result, note='terrain_dump.py; formats as decoded by OpenTM2, MIT'), f, indent=1)


if __name__ == '__main__':
    main()
