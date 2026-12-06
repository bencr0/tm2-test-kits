#!/usr/bin/env python3
"""Read-only checks of a Twisted Metal 2 PC game folder, for the tm2-research session.

Run it from a folder OUTSIDE the game folder, with -I:

    python -I owner_files_check.py GAME_FOLDER [--out REPORT.md] [--terrain-dump TERRAIN_DUMP_PY]

It only reads files. It never runs, changes, moves or deletes anything in GAME_FOLDER, and it needs only Python 3.7
or newer. It prints a Markdown report with paths relative to GAME_FOLDER and no game data: only sizes, hashes,
header bytes, a few instruction bytes and counts. --out also writes the report to a file, which must be outside
GAME_FOLDER. Read the report before you share it.

The checks (bencr0/tm2-research, research/opentm2-v1.1.11/, handoffs H03 and H04):
  1. Every .exe, plus exe backups such as TM2.EXE.BAK: size, MD5, SHA-256, PE timestamp and sections. An exe with
     the TM2 PC mod's sections (.tm2mod, .tm2bss, .tm2code, .tm2ext, .tm2dpc) is modded; one without them is a
     stock candidate.
  2. In every 32-bit PE exe based at 0x400000: the bytes at 0x4753B5, 0x43CDF8, 0x438547, 0x45B370 and 0x4367C5,
     with a short disassembly (capstone if it can be imported, otherwise a small built-in decoder), compared with
     the stock expectations.
  3. Every .PTS, .GRP and .RMP: its size against 3360, 6036 and 6300 bytes, and which expected files are missing.
  4. Every .DPC, .TPC and .TTX: the first 16 bytes and the header fields (magic, version 0x43, a .DPC's base).
  5. With --terrain-dump (the research repository's rosetta/tools/terrain_dump.py): runs it with python -I on each
     folder of route files, once as it is and once per stem with pilot 04's counts, and summarizes its output.
     Its full output goes to a temporary folder outside GAME_FOLDER, deleted at the end.
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
import re
import struct
import subprocess
import sys
import tempfile

VERSION = '1'
MOD_SECTIONS = ('.tm2mod', '.tm2bss', '.tm2code', '.tm2ext', '.tm2dpc')
X97N_MD5 = 'c4128b3ae5cd3172788f9174036a1f13'
X97N_STAMP = '1997-10-31 19:57:44'
IMAGE_BASE = 0x400000
STOCK_LAYOUT = (('BEGTEXT', 0x410000), ('DGROUP', 0x4E0000), ('.bss', 0x4F0000))
SKIP_DIRS = {'.git', '.svn', '.hg', '__pycache__', 'node_modules'}
BACKUP_EXTS = {'.bak', '.old', '.orig', '.ori', '.org', '.sav', '.ex_', '.bk', '.backup'}

# (address, length, expected bytes or None, what is expected, what it is)
BYTE_CHECKS = (
    (0x4753B5, 5, bytes.fromhex('B918606200'), 'B9 18 60 62 00 = mov ecx, 0x626018',
     'stock model buffer (the mod moved it)'),
    (0x43CDF8, 13, bytes.fromhex('E8B364020084C00F855C0C0000'),
     'E8 B3 64 02 00 84 C0 0F 85 5C 0C 00 00 = call 0x4632b0; test al, al; jne 0x43da61',
     'far camera view skipped in network games'),
    (0x438547, 8, None, 'no stock expectation; the mod has jmp 0xe11700 (E9 B4 91 9D 00) here',
     'car stats tail, hooked by the mod'),
    (0x45B370, 16, None, 'mov dword ptr [0x502f98], eax near the start (x97n: A3 98 2F 50 00 at 0x45B375)',
     'setDifficulty'),
    (0x4367C5, 6, bytes.fromhex('8990A8AD4F00'), '89 90 A8 AD 4F 00 = mov dword ptr [eax + 0x4fada8], edx',
     'radar end-of-draw reset'),
)

ROUTE_SIZES = {'PTS': 3360, 'GRP': 6036, 'RMP': 6300}
ROUTE_STEMS = ('FWY', 'DISH', 'ICE', 'LAVA', 'PARIS', 'HKONG', 'ROOF', 'DEN', 'SWAMP', 'CYB', 'SROOF')
# Route points and surfaces per stem as the level loaders set them (rosetta/04 F1; the lab levels: F14).
PILOT04_COUNTS = {'FWY': (79, 128), 'DISH': (33, 56), 'PARIS': (118, 67), 'LAVA': (94, 206), 'ROOF': (101, 26),
                  'ICE': (79, 141), 'DEN': (58, 8), 'HKONG': (140, 200), 'SWAMP': (8, 50), 'CYB': (10, 46),
                  'SROOF': (9, 10)}
LAB_COUNTS = (58, 8)
MODEL_EXTS = {'.DPC': b'DCPM', '.TPC': b'TCPM', '.TTX': b'TCPM'}
PS1_BASE = 0x80019C40


# ---------------------------------------------------------------- small helpers

def inside(path, root):
    p = os.path.normcase(os.path.realpath(path))
    r = os.path.normcase(os.path.realpath(root))
    return p == r or p.startswith(r.rstrip(os.sep) + os.sep)


def hexs(data):
    return ' '.join('%02X' % b for b in data)


def md5_obj():
    try:
        return hashlib.md5(usedforsecurity=False)
    except TypeError:
        return hashlib.md5()


def stamp_text(ts):
    try:
        return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
    except (OverflowError, OSError, ValueError):
        return 'invalid (0x%08X)' % ts


def scrub(text, paths, names=()):
    """Replace absolute paths and, in text from outside this script, user and computer names."""
    for p in sorted({p.rstrip('\\/') for p in paths if p and len(p.rstrip('\\/')) > 3}, key=len, reverse=True):
        for v in {p, p.replace('\\', '/'), p.replace('/', '\\')}:
            text = re.sub(re.escape(v), '<folder>', text, flags=re.IGNORECASE)
    for n in {n for n in names if n and len(n) >= 3}:
        text = re.sub(r'(?<![A-Za-z0-9])%s(?![A-Za-z0-9])' % re.escape(n), '<name>', text, flags=re.IGNORECASE)
    return text


# ---------------------------------------------------------------- PE files

def parse_pe(f):
    """The PE header facts of an open file, or (None, reason)."""
    f.seek(0)
    dos = f.read(64)
    if len(dos) < 64 or dos[:2] != b'MZ':
        return None, 'no MZ header'
    lfanew = struct.unpack_from('<I', dos, 0x3C)[0]
    f.seek(lfanew)
    hdr = f.read(24)
    if len(hdr) < 24 or hdr[:4] != b'PE\0\0':
        return None, 'MZ header but no PE header'
    machine, nsec, stamp, _, _, opt_size, chars = struct.unpack_from('<HHIIIHH', hdr, 4)
    opt = f.read(opt_size)
    magic = struct.unpack_from('<H', opt, 0)[0] if len(opt) >= 2 else 0
    image_base = None
    if magic == 0x10B and len(opt) >= 32:
        image_base = struct.unpack_from('<I', opt, 28)[0]
    elif magic == 0x20B and len(opt) >= 32:
        image_base = struct.unpack_from('<Q', opt, 24)[0]
    f.seek(lfanew + 24 + opt_size)
    sections = []
    for _ in range(min(nsec, 96)):
        s = f.read(40)
        if len(s) < 40:
            break
        vsize, va, rsize, rptr = struct.unpack_from('<IIII', s, 8)
        sections.append(dict(name=s[:8].split(b'\0', 1)[0].decode('latin-1'), va=va, vsize=vsize, rsize=rsize,
                             rptr=rptr))
    mod = [s['name'] for s in sections if s['name'].lower() in MOD_SECTIONS]
    covers = image_base is not None and all(
        any(s['va'] <= va - image_base < s['va'] + s['rsize'] for s in sections) for va, *_ in BYTE_CHECKS)
    return dict(machine=machine, stamp=stamp, stamp_text=stamp_text(stamp), magic=magic, image_base=image_base,
                dll=bool(chars & 0x2000), sections=sections, mod=mod, covers=covers), None


def read_va(f, pe, va, n):
    """Up to n file bytes at virtual address va: (bytes, section name), or (None, None) if no section holds va."""
    rva = va - pe['image_base']
    for s in pe['sections']:
        if s['va'] <= rva < s['va'] + max(s['vsize'], s['rsize']):
            delta = rva - s['va']
            f.seek(s['rptr'] + delta)
            return f.read(max(0, min(n, s['rsize'] - delta))), s['name']
    return None, None


def game_like(pe):
    """A 32-bit exe based at 0x400000 whose sections hold all the checked addresses."""
    return pe['magic'] == 0x10B and pe['image_base'] == IMAGE_BASE and not pe['dll'] and pe['covers']


# ---------------------------------------------------------------- disassembly

R32 = ('eax', 'ecx', 'edx', 'ebx', 'esp', 'ebp', 'esi', 'edi')
R8 = ('al', 'cl', 'dl', 'bl', 'ah', 'ch', 'dh', 'bh')
CC = ('o', 'no', 'b', 'ae', 'e', 'ne', 'be', 'a', 's', 'ns', 'p', 'np', 'l', 'ge', 'le', 'g')
ALU = ('add', 'or', 'adc', 'sbb', 'and', 'sub', 'xor', 'cmp')


def _num(v):
    if v < 0:
        return '-' + _num(-v)
    return '%d' % v if v < 10 else '0x%x' % v


def _take(c, i, n, signed=False):
    if i + n > len(c):
        raise IndexError
    return int.from_bytes(c[i:i + n], 'little', signed=signed), i + n


def _modrm(c, i, size):
    """A ModRM operand (with SIB and displacement): (text, reg field, next index)."""
    m, i = _take(c, i, 1)
    mod, reg, rm = m >> 6, (m >> 3) & 7, m & 7
    if mod == 3:
        return (R8 if size == 'byte' else R32)[rm], reg, i
    base = index = None
    scale = 1
    disp = 0
    if rm == 4:
        sib, i = _take(c, i, 1)
        scale, idx, b = 1 << (sib >> 6), (sib >> 3) & 7, sib & 7
        if idx != 4:
            index = R32[idx]
        if b == 5 and mod == 0:
            disp, i = _take(c, i, 4, index is not None)
        else:
            base = R32[b]
    elif rm == 5 and mod == 0:
        disp, i = _take(c, i, 4)
    else:
        base = R32[rm]
    if mod == 1:
        disp, i = _take(c, i, 1, True)
    elif mod == 2:
        disp, i = _take(c, i, 4, True)
    parts = [p for p in (base, index and (index + ('*%d' % scale if scale > 1 else ''))) if p]
    if not parts:
        addr = '0x%x' % disp
    else:
        addr = ' + '.join(parts)
        if disp:
            addr += (' - ' if disp < 0 else ' + ') + _num(abs(disp))
    return ('%s ptr [%s]' % (size, addr) if size else '[%s]' % addr), reg, i


def _one(c, i, va):
    """One instruction of a small x86-32 subset at c[i]: (text or None if not in the subset, next index)."""
    op, i = _take(c, i, 1)

    def target(n):
        d, j = _take(c, i, n, True)
        return '0x%x' % ((va + j + d) & 0xFFFFFFFF), j

    if op == 0x0F:
        op2, i = _take(c, i, 1)
        if 0x80 <= op2 <= 0x8F:
            t, i = target(4)
            return 'j%s %s' % (CC[op2 - 0x80], t), i
        return None, i
    if op < 0x40 and (op & 7) < 6:
        name, form = ALU[op >> 3], op & 7
        if form == 4:
            v, i = _take(c, i, 1)
            return '%s al, %s' % (name, _num(v)), i
        if form == 5:
            v, i = _take(c, i, 4)
            return '%s eax, %s' % (name, _num(v)), i
        size = 'byte' if form in (0, 2) else 'dword'
        rmt, reg, i = _modrm(c, i, size)
        r = (R8 if size == 'byte' else R32)[reg]
        return ('%s %s, %s' % (name, rmt, r) if form < 2 else '%s %s, %s' % (name, r, rmt)), i
    if 0x50 <= op <= 0x57:
        return 'push ' + R32[op - 0x50], i
    if 0x58 <= op <= 0x5F:
        return 'pop ' + R32[op - 0x58], i
    if op == 0x68:
        v, i = _take(c, i, 4)
        return 'push ' + _num(v), i
    if op == 0x6A:
        v, i = _take(c, i, 1, True)
        return 'push ' + _num(v), i
    if 0x70 <= op <= 0x7F:
        t, i = target(1)
        return 'j%s %s' % (CC[op - 0x70], t), i
    if op in (0x80, 0x81, 0x83):
        size = 'byte' if op == 0x80 else 'dword'
        rmt, reg, i = _modrm(c, i, size)
        if op == 0x81:
            v, i = _take(c, i, 4)
        elif op == 0x83:
            v, i = _take(c, i, 1, True)
            if ALU[reg] in ('or', 'and', 'xor'):
                v &= 0xFFFFFFFF          # capstone prints these unsigned, the others signed
        else:
            v, i = _take(c, i, 1)
        return '%s %s, %s' % (ALU[reg], rmt, _num(v)), i
    if op in (0x84, 0x85, 0x88, 0x89):
        size = 'byte' if op in (0x84, 0x88) else 'dword'
        rmt, reg, i = _modrm(c, i, size)
        return '%s %s, %s' % ('test' if op < 0x88 else 'mov', rmt, (R8 if size == 'byte' else R32)[reg]), i
    if op in (0x8A, 0x8B):
        size = 'byte' if op == 0x8A else 'dword'
        rmt, reg, i = _modrm(c, i, size)
        return 'mov %s, %s' % ((R8 if size == 'byte' else R32)[reg], rmt), i
    if op == 0x8D:
        m, _ = _take(c, i, 1)
        if m >> 6 == 3:
            return None, i
        rmt, reg, i = _modrm(c, i, None)
        return 'lea %s, %s' % (R32[reg], rmt), i
    if op == 0x90:
        return 'nop', i
    if op in (0xA0, 0xA1, 0xA2, 0xA3):
        a, i = _take(c, i, 4)
        size, reg = ('byte', 'al') if op in (0xA0, 0xA2) else ('dword', 'eax')
        mem = '%s ptr [0x%x]' % (size, a)
        return ('mov %s, %s' % (reg, mem) if op in (0xA0, 0xA1) else 'mov %s, %s' % (mem, reg)), i
    if op == 0xA8:
        v, i = _take(c, i, 1)
        return 'test al, ' + _num(v), i
    if op == 0xA9:
        v, i = _take(c, i, 4)
        return 'test eax, ' + _num(v), i
    if 0xB0 <= op <= 0xB7:
        v, i = _take(c, i, 1)
        return 'mov %s, %s' % (R8[op - 0xB0], _num(v)), i
    if 0xB8 <= op <= 0xBF:
        v, i = _take(c, i, 4)
        return 'mov %s, %s' % (R32[op - 0xB8], _num(v)), i
    if op == 0xC2:
        v, i = _take(c, i, 2)
        return 'ret ' + _num(v), i
    if op == 0xC3:
        return 'ret', i
    if op in (0xC6, 0xC7):
        m, _ = _take(c, i, 1)
        if (m >> 3) & 7:
            return None, i
        size = 'byte' if op == 0xC6 else 'dword'
        rmt, _, i = _modrm(c, i, size)
        v, i = _take(c, i, 1 if op == 0xC6 else 4)
        return 'mov %s, %s' % (rmt, _num(v)), i
    if op == 0xCC:
        return 'int3', i
    if op in (0xE8, 0xE9):
        t, i = target(4)
        return ('call ' if op == 0xE8 else 'jmp ') + t, i
    if op == 0xEB:
        t, i = target(1)
        return 'jmp ' + t, i
    return None, i


def mini_decode(code, va):
    out, i = [], 0
    while i < len(code):
        try:
            text, j = _one(code, i, va)
        except IndexError:
            break
        if text is None:
            break
        out.append((va + i, j - i, text))
        i = j
    return out, i


def disassembler():
    try:
        import capstone
        md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

        def cs(code, va):
            ins = [(x.address, x.size, ('%s %s' % (x.mnemonic, x.op_str)).strip()) for x in md.disasm(code, va)]
            return ins, sum(n for _, n, _ in ins)
        return cs, 'capstone %s' % capstone.__version__
    except Exception:
        return mini_decode, 'the built-in decoder (a small x86 subset; capstone was not available)'


def disasm_text(dis, code, va):
    ins, used = dis(code, va)
    text = '; '.join(t for _, _, t in ins)
    if used < len(code):
        text += ('; ' if text else '') + '(%d byte%s not decoded)' % (len(code) - used, 's' * (len(code) - used > 1))
    return text


def judge(va, data, expected, dis):
    """The verdict for one address against the stock expectation."""
    if expected is not None:
        return 'matches' if data == expected else 'differs'
    if va == 0x438547:
        ins, _ = dis(data, va)
        first = ins[0][2] if ins else ''
        if first == 'jmp 0xe11700':
            return 'hooked like x97n (jmp 0xe11700)'
        m = re.match(r'(jmp|call) 0x([0-9a-f]+)$', first)
        if m and int(m.group(2), 16) >= 0xE10000:
            return 'hooked: %s into the mod\'s range' % m.group(1)
        return 'not hooked'
    if va == 0x45B370:
        for pat in (bytes.fromhex('A3982F5000'), bytes.fromhex('8905982F5000')):
            k = data.find(pat)
            if k >= 0:
                return 'matches: mov dword ptr [0x502f98], eax at 0x%X' % (va + k)
        k = data.find(bytes.fromhex('982F5000'))
        if k >= 0:
            return 'differs: 0x502F98 is used at 0x%X, but not by mov [0x502f98], eax' % (va + k)
        return 'differs: no mov dword ptr [0x502f98], eax in these 16 bytes'
    return ''


# ---------------------------------------------------------------- the checks

def check_exes(root, files, rel, dis, out):
    exes, backups = [], []
    for p in files:
        name = os.path.basename(p).lower()
        if name.endswith('.exe'):
            exes.append(p)
        elif '.exe' in name or os.path.splitext(name)[1] in BACKUP_EXTS:
            backups.append(p)
    rows = []
    for p in exes + backups:
        facts = dict(path=p, backup=p in backups)
        try:
            facts['size'] = os.path.getsize(p)
            md5, sha = md5_obj(), hashlib.sha256()
            with open(p, 'rb') as f:
                for chunk in iter(lambda: f.read(1 << 20), b''):
                    md5.update(chunk)
                    sha.update(chunk)
                facts['pe'], facts['pe_error'] = parse_pe(f)
            facts['md5'], facts['sha256'] = md5.hexdigest(), sha.hexdigest()
        except OSError as e:
            facts['error'] = '%s: %s' % (type(e).__name__, e.strerror or e)
        if facts['backup'] and not facts.get('pe'):
            continue        # a backup of something other than an exe
        rows.append(facts)

    out.append('## 1. Executables')
    out.append('')
    if not rows:
        out.append('No .exe file (and no exe backup) was found.')
        out.append('')
        return rows
    out.append('Every `.exe`, and any exe backup (such as `TM2.EXE.BAK`) that is a PE file. The x97n test-kit exe '
               'has MD5 `%s` and PE timestamp %s UTC.' % (X97N_MD5, X97N_STAMP))
    out.append('')
    out.append('| File | Size (bytes) | MD5 | PE timestamp (UTC) | TM2 mod sections | Verdict |')
    out.append('|---|---|---|---|---|---|')
    for r in rows:
        if 'error' in r:
            out.append('| `%s` | | | | | could not be read (%s) |' % (rel(r['path']), r['error']))
            continue
        pe = r['pe']
        if not pe:
            out.append('| `%s` | %s | `%s` | | | not a PE file (%s) |' % (rel(r['path']), '{:,}'.format(r['size']),
                                                                         r['md5'], r['pe_error']))
            continue
        notes = []
        if pe['mod']:
            notes.append('**modded**')
        elif game_like(pe):
            notes.append('**stock candidate** (no .tm2 sections; its sections hold the checked addresses)')
        else:
            notes.append('no .tm2 sections; not the game exe (image base %s%s)' % (
                '0x%X' % pe['image_base'] if pe['image_base'] is not None else 'unknown',
                '' if pe['covers'] else ', the checked addresses are not in its sections'))
        if pe['dll']:
            notes.append('a DLL')
        notes.append('MD5 %s x97n\'s' % ('equals' if r['md5'] == X97N_MD5 else 'differs from'))
        if game_like(pe):
            notes.append('timestamp %s x97n\'s' % ('equals' if pe['stamp_text'] == X97N_STAMP else 'differs from'))
        out.append('| `%s` | %s | `%s` | %s | %s | %s |' % (
            rel(r['path']), '{:,}'.format(r['size']), r['md5'], pe['stamp_text'],
            ', '.join('`%s`' % m for m in pe['mod']) or 'none', '; '.join(notes)))
    out.append('')
    out.append('SHA-256:')
    out.append('')
    for r in rows:
        if 'sha256' in r:
            out.append('- `%s`: `%s`' % (rel(r['path']), r['sha256']))
    out.append('')
    game = [r for r in rows if r.get('pe') and game_like(r['pe'])]
    if game:
        out.append('Section tables of the game exes (name, virtual address, virtual size, raw size):')
        out.append('')
        for r in game:
            pe = r['pe']
            secs = ', '.join('`%s` 0x%X +0x%X (raw 0x%X)' % (s['name'], s['va'] + pe['image_base'], s['vsize'],
                                                           s['rsize']) for s in pe['sections'])
            out.append('- `%s`: %s' % (rel(r['path']), secs))
            if not pe['mod']:
                have = {(s['name'], s['va'] + pe['image_base']) for s in pe['sections']}
                miss = ['%s 0x%X' % (n, va) for n, va in STOCK_LAYOUT if (n, va) not in have]
                out.append('  - Stock layout check (H03 step 4: `BEGTEXT` 0x410000, `DGROUP` 0x4E0000, `.bss` '
                           '0x4F0000, no mod sections): %s.' % ('as expected' if not miss else
                                                                'missing ' + ', '.join(miss)))
        out.append('')
    return rows


def check_bytes(rows, rel, dis, dis_name, out):
    out.append('## 2. Stock bytes')
    out.append('')
    game = [r for r in rows if r.get('pe') and game_like(r['pe'])]
    stock = [r for r in game if not r['pe']['mod']]
    modded = [r for r in game if r['pe']['mod']]
    if not stock:
        out.append('**No stock exe was found** (no game exe without the `.tm2*` sections), so the stock bytes could '
                   'not be read.')
        out.append('')
    reads = {}
    for r in game:
        res = []
        try:
            with open(r['path'], 'rb') as f:
                for va, n, expected, want, what in BYTE_CHECKS:
                    data, sec = read_va(f, r['pe'], va, n)
                    res.append((va, n, expected, want, what, data, sec))
        except OSError as e:
            res = '%s: %s' % (type(e).__name__, e.strerror or e)
        reads[r['path']] = res
    for r in stock:
        out.append('### `%s` (stock candidate)' % rel(r['path']))
        out.append('')
        res = reads[r['path']]
        if isinstance(res, str):
            out.append('Could not be read: %s' % res)
            out.append('')
            continue
        out.append('Disassembly by %s. Virtual addresses are converted to file offsets through the section table.'
                   % dis_name)
        out.append('')
        out.append('| Address | What | Bytes | Disassembly | Expected | Result |')
        out.append('|---|---|---|---|---|---|')
        for va, n, expected, want, what, data, sec in res:
            if data is None or not data:
                out.append('| `0x%X` | %s | | | %s | %s |' % (va, what, want, 'not in any section' if data is None
                                                              else 'not in the file (uninitialized data)'))
                continue
            short = '' if len(data) == n else ' (only %d of %d bytes are in the file)' % (len(data), n)
            out.append('| `0x%X` | %s | `%s` | `%s` | %s | %s%s |' % (
                va, what, hexs(data), disasm_text(dis, data, va), want, judge(va, data, expected, dis), short))
        out.append('')
    if modded:
        out.append('### For reference: the same addresses in the modded exes')
        out.append('')
        out.append('Differences from the stock expectations are expected here wherever the mod hooks or rewrites '
                   'code.')
        out.append('')
        out.append('| File | Address | Bytes | Disassembly | Against the stock expectation |')
        out.append('|---|---|---|---|---|')
        for r in modded:
            res = reads[r['path']]
            if isinstance(res, str):
                out.append('| `%s` | | | | could not be read: %s |' % (rel(r['path']), res))
                continue
            for va, n, expected, want, what, data, sec in res:
                if data is None or not data:
                    out.append('| `%s` | `0x%X` | | | %s |' % (rel(r['path']), va, 'not in any section' if data is None
                                                             else 'not in the file (uninitialized data)'))
                    continue
                out.append('| `%s` | `0x%X` | `%s` | `%s` | %s |' % (rel(r['path']), va, hexs(data),
                                                                    disasm_text(dis, data, va),
                                                                    judge(va, data, expected, dis)))
        out.append('')


def check_routes(root, files, rel, out):
    out.append('## 3. Route files')
    out.append('')
    found = []
    for p in files:
        stem, ext = os.path.splitext(os.path.basename(p))
        ext = ext[1:].upper()
        if ext in ROUTE_SIZES:
            size, err = None, None
            try:
                size = os.path.getsize(p)
            except OSError as e:
                err = e.strerror or str(e)
            found.append(dict(path=p, stem=stem.upper(), ext=ext, size=size, err=err))
    if not found:
        out.append('**No `.PTS`, `.GRP` or `.RMP` file was found.**')
        out.append('')
        return []
    out.append('Expected (pilot 04): PTS 3360, GRP 6036 and RMP 6300 bytes for FWY, DISH, ICE, LAVA, PARIS, HKONG, '
               'ROOF, DEN, SWAMP, CYB and SROOF, and for the mod\'s lab levels (`LAB*`). H04 also allows a PTS of a '
               'multiple of 24 bytes up to 3360.')
    out.append('')
    out.append('| File | Size (bytes) | Expected | Result |')
    out.append('|---|---|---|---|')
    differs = []
    for r in found:
        want = ROUTE_SIZES[r['ext']]
        known = r['stem'] in ROUTE_STEMS or r['stem'].startswith('LAB')
        if r['size'] is None:
            result = 'could not be read (%s)' % r['err']
        elif r['size'] == want:
            result = 'ok'
        else:
            result = 'differs'
            if r['ext'] == 'PTS' and r['size'] % 24 == 0 and r['size'] <= 3360:
                result += ' (a multiple of 24 up to 3360: %d records)' % (r['size'] // 24)
        if not known:
            result += '; not one of the expected stems'
        if result != 'ok':
            differs.append((r, result))
        out.append('| `%s` | %s | %d | %s |' % (rel(r['path']), '' if r['size'] is None else '{:,}'.format(r['size']),
                                               want, result))
    out.append('')
    folders = sorted({os.path.dirname(r['path']) for r in found})
    for d in folders:
        if os.path.basename(d).upper() != 'TERRAIN':
            continue
        have = {(r['stem'], r['ext']) for r in found if os.path.dirname(r['path']) == d}
        miss = ['%s.%s' % (s, e) for s in ROUTE_STEMS for e in ('PTS', 'GRP', 'RMP') if (s, e) not in have]
        labs = sorted({s for s, _ in have if s.startswith('LAB')})
        out.append('- `%s`: %s; lab levels: %s.' % (
            rel(d), 'all 33 expected files present' if not miss else 'missing ' + ', '.join(miss),
            ', '.join(labs) if labs else 'none'))
    if not any(os.path.basename(d).upper() == 'TERRAIN' for d in folders):
        out.append('- No folder named `TERRAIN` holds route files.')
    out.append('- Files that differ from the expectation: %s' % ('none.' if not differs else '%d:' % len(differs)))
    for r, result in differs:
        out.append('  - `%s`: %s bytes, %s' % (rel(r['path']), '?' if r['size'] is None else '{:,}'.format(r['size']),
                                             result))
    out.append('')
    return found


def check_models(root, files, rel, out):
    out.append('## 4. Car and level files')
    out.append('')
    found = [p for p in files if os.path.splitext(p)[1].upper() in MODEL_EXTS]
    if not found:
        out.append('**No `.DPC`, `.TPC` or `.TTX` file was found.**')
        out.append('')
        return
    out.append('Expected: a `.DPC` starts with `DCPM` (`44 43 50 4D`), a `.TPC` (and the mod\'s `.TTX`) with `TCPM` '
               '(`54 43 50 4D`); the version dword at `+4` is `0x43`. A `.DPC` holds the base its pointers were built '
               'for at `+0xC` (the PlayStation files used `0x%08X`), a word at `+0x10` and the table pointer at '
               '`+0x14`; a `.TPC` holds its texture count at `+0xC` (rosetta/06 F6, F7).' % PS1_BASE)
    out.append('')
    out.append('| File | Size (bytes) | First 16 bytes | Magic | Version | Header fields | Result |')
    out.append('|---|---|---|---|---|---|---|')
    summary = {}
    for p in found:
        ext = os.path.splitext(p)[1].upper()
        try:
            size = os.path.getsize(p)
            with open(p, 'rb') as f:
                data = f.read(0x20)
        except OSError as e:
            out.append('| `%s` | | | | | | could not be read (%s) |' % (rel(p), e.strerror or e))
            continue
        magic = data[:4]
        words = [struct.unpack_from('<I', data, k)[0] if len(data) >= k + 4 else None for k in range(0, 0x20, 4)]
        problems = [] if len(data) >= 0x18 else ['only %d bytes: too short for the header' % len(data)]
        if magic != MODEL_EXTS[ext]:
            problems.append('magic is not %s' % MODEL_EXTS[ext].decode())
        if words[1] != 0x43:
            problems.append('version is not 0x43')
        if ext == '.DPC':
            base, w10, table = words[3], words[4], words[5]
            fields = 'base `%s`, `+0x10` = %s, table `%s`' % (
                '0x%08X' % base if base is not None else '-', '0x%X' % w10 if w10 is not None else '-',
                '0x%08X' % table if table is not None else '-')
            if base is not None and table is not None and table >= base:
                fields += ' (offset 0x%X)' % (table - base)
            key = 'base 0x%08X%s' % (base, ' (the PlayStation base)' if base == PS1_BASE else '') \
                if base is not None else 'no base'
        else:
            fields = '`+8` = %s, textures (`+0xC`) = %s' % (
                '0x%X' % words[2] if words[2] is not None else '-', words[3] if words[3] is not None else '-')
            key = None
        group = summary.setdefault((rel(os.path.dirname(p)), ext), dict(n=0, bad=[], bases={}))
        group['n'] += 1
        if problems:
            group['bad'].append(os.path.basename(p))
        if key:
            group['bases'][key] = group['bases'].get(key, 0) + 1
        out.append('| `%s` | %s | `%s` | `%s` | %s | %s | %s |' % (
            rel(p), '{:,}'.format(size), hexs(data[:16]), ''.join(chr(b) if 48 <= b < 123 and chr(b).isalnum() else '.'
                                                                 for b in magic),
            '0x%X' % words[1] if words[1] is not None else '-', fields, 'ok' if not problems else
            '; '.join(problems)))
    out.append('')
    out.append('Summary by folder:')
    out.append('')
    for (folder, ext), g in sorted(summary.items()):
        line = '- `%s` `%s`: %d file%s, %s' % (folder, ext, g['n'], 's' * (g['n'] > 1),
                                              'all headers as expected' if not g['bad'] else
                                              'header not as expected in %s' % ', '.join(g['bad']))
        if g['bases']:
            line += '; ' + ', '.join('%s: %d' % (k, v) for k, v in sorted(g['bases'].items()))
        out.append(line)
    out.append('')


def summarize_dump(result, counts_note):
    rows = []
    for stem, o in sorted(result.get('stems', {}).items()):
        files = ', '.join('%s %s' % (f['name'], '{:,}'.format(f['bytes'])) for f in o.get('files', {}).values())
        rows.append(dict(stem=stem, files=files or 'no files', points=len(o.get('points', [])),
                         point_records=o.get('point_records', '-'), sections=o.get('section_count', '-'),
                         surfaces=len(o.get('surfaces', [])), surface_records=o.get('surface_records', '-'),
                         one_way=len(o.get('one_way', [])), missing=len(o.get('missing', [])),
                         unreachable=len(o.get('unreachable_from_0', [])), problems=o.get('problems', []),
                         note=counts_note))
    return rows


def run_terrain_dump(td, root, folders, rel, names, scrub_paths, out):
    out.append('## 5. The route reader (`terrain_dump.py`)')
    out.append('')
    if not td:
        out.append('Not run (no `--terrain-dump` given).')
        out.append('')
        return
    if not folders:
        out.append('Not run: no folder holds route files.')
        out.append('')
        return
    out.append('Run as `python -I terrain_dump.py FOLDER --json TEMP.json`, then once per stem with pilot 04\'s '
               'counts (`--points N --surfaces N`, from rosetta/04 F1; lab levels 58 and 8). Only counts and the '
               'problems it reports are copied here; its full output stayed in a temporary folder, now deleted.')
    out.append('')
    with tempfile.TemporaryDirectory(prefix='tm2check_') as tmp:
        if inside(tmp, root):
            out.append('Not run: the temporary folder is inside the game folder.')
            out.append('')
            return

        def run(folder, extra, tag):
            jpath = os.path.join(tmp, 'dump_%s.json' % tag)
            cmd = [sys.executable, '-I', td, folder] + extra + ['--json', jpath]
            try:
                p = subprocess.run(cmd, cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)
            except (OSError, subprocess.SubprocessError) as e:
                return None, '%s: %s' % (type(e).__name__, e)
            err = p.stderr.decode('utf-8', 'replace').strip()
            if p.returncode != 0 or not os.path.isfile(jpath):
                return None, 'exit code %d. %s' % (p.returncode, err[-1500:])
            with open(jpath, encoding='utf-8') as f:
                return json.load(f), err[-500:]

        tag = 0
        for folder in folders:
            tag += 1
            out.append('### `%s`' % rel(folder))
            out.append('')
            result, err = run(folder, [], 'a%d' % tag)
            if result is None:
                out += ['**terrain_dump.py failed:**', '', '```text', scrub(err, scrub_paths, names), '```', '']
                continue
            rows = summarize_dump(result, 'guessed')
            stems = [r['stem'] for r in rows]
            for stem in stems:
                counts = PILOT04_COUNTS.get(stem) or (LAB_COUNTS if stem.startswith('LAB') else None)
                if not counts:
                    continue
                tag += 1
                res2, err2 = run(folder, [stem, '--points', str(counts[0]), '--surfaces', str(counts[1])],
                                 'b%d' % tag)
                if res2 is None:
                    rows.append(dict(stem=stem, error=scrub(err2, scrub_paths, names).splitlines()[-1:] or ['?'],
                                     note='pilot 04'))
                else:
                    rows += summarize_dump(res2, 'pilot 04')
            out.append('| Stem | Counts | Files (bytes) | Route points / records | Sections | Surfaces / records | '
                       'One-way links | Links to missing points | Unreachable from point 0 | Problems |')
            out.append('|---|---|---|---|---|---|---|---|---|---|')
            for r in sorted(rows, key=lambda r: (r['stem'], r['note'] != 'guessed')):
                if 'error' in r:
                    out.append('| %s | %s | | | | | | | | **failed:** %s |' % (r['stem'], r['note'],
                                                                             r['error'][0].replace('|', '/')))
                    continue
                out.append('| %s | %s | %s | %s / %s | %s | %s / %s | %d | %d | %d | %d |' % (
                    r['stem'], r['note'], r['files'], r['points'], r['point_records'], r['sections'], r['surfaces'],
                    r['surface_records'], r['one_way'], r['missing'], r['unreachable'], len(r['problems'])))
            out.append('')
            by_stem = {}
            for r in rows:
                if 'error' not in r:
                    by_stem.setdefault(r['stem'], {})[r['note']] = r['problems']
            lines = []
            for stem, runs in sorted(by_stem.items()):
                if runs.get('guessed') == runs.get('pilot 04'):
                    runs = {'guessed and pilot 04': runs['guessed']}
                for note, probs in runs.items():
                    if probs:
                        lines.append('- %s (%s counts): %s%s' % (
                            stem, note, '; '.join(probs[:40]),
                            '; and %d more' % (len(probs) - 40) if len(probs) > 40 else ''))
            if lines:
                out.append('Problems it reports (at most 40 per stem and run):')
                out.append('')
                out += lines
                out.append('')
            if err:
                out += ['Its error output:', '', '```text', scrub(err, scrub_paths, names), '```', '']


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('game_folder', help='the game folder (read only)')
    ap.add_argument('--out', help='also write the report to this file (outside the game folder)')
    ap.add_argument('--terrain-dump', metavar='TERRAIN_DUMP_PY', help='path of rosetta/tools/terrain_dump.py')
    args = ap.parse_args()

    if not sys.flags.isolated:
        sys.exit('Run it with -I, for example: python -I owner_files_check.py GAME_FOLDER')
    if sys.version_info < (3, 7):
        sys.exit('Python 3.7 or newer is needed.')
    root = os.path.realpath(args.game_folder)
    if not os.path.isdir(root):
        sys.exit('Not a folder: %s' % args.game_folder)
    if inside(os.path.abspath(__file__), root):
        sys.exit('Keep this script outside the game folder.')
    if inside(os.getcwd(), root):
        sys.exit('Run it from a folder outside the game folder.')
    if args.out and inside(os.path.abspath(args.out), root):
        sys.exit('--out must name a file outside the game folder.')
    td = None
    if args.terrain_dump:
        td = os.path.realpath(args.terrain_dump)
        if not os.path.isfile(td):
            sys.exit('Not a file: %s' % args.terrain_dump)
        if inside(td, root):
            sys.exit('terrain_dump.py must not be in the game folder.')

    files, errors = [], []
    for d, dirs, names in os.walk(root, onerror=errors.append):
        dirs[:] = sorted(x for x in dirs if x.lower() not in SKIP_DIRS)
        files += [os.path.join(d, n) for n in sorted(names)]

    def rel(p):
        r = os.path.relpath(p, root)
        return '.' if r == '.' else r.replace(os.sep, '\\')

    dis, dis_name = disassembler()
    names = [os.environ.get('USERNAME'), os.environ.get('USER'), os.environ.get('COMPUTERNAME'), platform.node()]
    scrub_paths = [root, os.path.abspath(args.game_folder), os.path.expanduser('~'),
                   os.path.dirname(td) if td else None, os.path.dirname(os.path.abspath(__file__)), os.getcwd(),
                   tempfile.gettempdir()]

    out = ['# Owner files check (read-only), %s' % datetime.date.today().isoformat(), '',
           'Made by `owner_files_check.py` v%s with Python %s; paths are relative to the game folder. Nothing in '
           'the game folder was run or changed. %d files were listed.' % (
               VERSION, platform.python_version(), len(files)), '']
    if errors:
        out.append('Folders that could not be listed: %d.' % len(errors))
        out.append('')
    rows = check_exes(root, files, rel, dis, out)
    check_bytes(rows, rel, dis, dis_name, out)
    routes = check_routes(root, files, rel, out)
    check_models(root, files, rel, out)
    run_terrain_dump(td, root, sorted({os.path.dirname(r['path']) for r in routes}), rel, names, scrub_paths, out)

    text = scrub('\n'.join(out) + '\n', scrub_paths)
    if args.out:
        with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    try:
        sys.stdout.write(text)
    except UnicodeEncodeError:
        sys.stdout.write(text.encode('ascii', 'replace').decode('ascii'))


if __name__ == '__main__':
    main()
