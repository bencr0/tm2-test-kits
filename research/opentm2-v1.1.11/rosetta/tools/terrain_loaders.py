"""Find the per-level TERRAIN loaders of a Twisted Metal 2 PC exe and the constants they hold (static, read-only).

    python -I terrain_loaders.py EXE [--json OUT.json]

Static analysis only: the exe is read from disk, never executed or modified.

How it works:
1. Finds every string  TERRAIN<digits>\\<STEM>.PTS / .GRP / .RMP  in the exe.
2. Finds the code that loads each string's address (base relocations, plus a raw scan for `mov r32, imm32` in
   sections that have no relocations, such as code a mod added). A reference outside the first code section
   (the original code) is treated as a hook block: the script then finds the `call`/`jmp` that leads to it.
3. From the start of each loader (the `push ebx/ecx/edx/esi/edi` prologue) it tracks register values
   instruction by instruction (immediates, byte and word sub-registers, xor/inc/dec), follows unconditional
   jumps (also into a hook and back) and short local calls, and stops at `ret`. It prints every store to a
   fixed address (the counts, the start-point list) and the registers at each other call (the file name,
   the copy size in ECX, the destination in EDI).
4. Finds the callers of the loaders, the jump-table `switch` that holds those callers, and for each case the
   registers at the call made just before the route loader (on the PC: the sky colour, EAX/EDX/EBX) and any
   byte stores to fixed addresses (the chase-range byte).
No game data is stored in this script: everything it prints is read from the exe given on the command line.
"""
import json
import re
import struct
import sys

import capstone
from capstone import x86
import pefile

R32 = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']
SUB = {  # name -> (32-bit register, first byte, byte count)
    'al': ('eax', 0, 1), 'ah': ('eax', 1, 1), 'ax': ('eax', 0, 2),
    'bl': ('ebx', 0, 1), 'bh': ('ebx', 1, 1), 'bx': ('ebx', 0, 2),
    'cl': ('ecx', 0, 1), 'ch': ('ecx', 1, 1), 'cx': ('ecx', 0, 2),
    'dl': ('edx', 0, 1), 'dh': ('edx', 1, 1), 'dx': ('edx', 0, 2),
    'si': ('esi', 0, 2), 'di': ('edi', 0, 2), 'bp': ('ebp', 0, 2), 'sp': ('esp', 0, 2),
}
for _r in R32:
    SUB[_r] = (_r, 0, 4)


class Exe:
    def __init__(self, path):
        self.pe = pefile.PE(path, fast_load=True)
        self.pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])
        self.ib = self.pe.OPTIONAL_HEADER.ImageBase
        self.blob = self.pe.__data__
        self.secs = []
        for s in self.pe.sections:
            if s.SizeOfRawData and s.PointerToRawData:     # (Watcom's .bss has a raw size but no file data)
                self.secs.append((self.ib + s.VirtualAddress, s.SizeOfRawData, s.PointerToRawData,
                                  bool(s.Characteristics & 0x20000000), s.Name.rstrip(b'\0').decode('latin1')))
        self.relocs = {}
        for blk in getattr(self.pe, 'DIRECTORY_ENTRY_BASERELOC', []):
            for e in blk.entries:
                if e.type == 3:
                    self.relocs[self.ib + e.rva] = struct.unpack_from('<I', self.blob, self.off(self.ib + e.rva))[0]
        self.md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        self.md.detail = True

    def sec(self, va):
        for s in self.secs:
            if s[0] <= va < s[0] + s[1]:
                return s
        return None

    def off(self, va):
        s = self.sec(va)
        return None if s is None else s[2] + va - s[0]

    def read(self, va, n):
        o = self.off(va)
        return b'' if o is None else self.blob[o:o + n]

    def is_code(self, va):
        s = self.sec(va)
        return bool(s and s[3])

    def cstr(self, va):
        return self.read(va, 80).split(b'\0')[0].decode('latin1')

    def insn(self, va):
        return next(self.md.disasm(bytes(self.read(va, 16)), va), None)


class Regs:
    def __init__(self):
        self.b = {r: [None] * 4 for r in R32}

    def copy(self):
        n = Regs()
        n.b = {r: list(v) for r, v in self.b.items()}
        return n

    def get(self, name):
        r, lo, cnt = SUB[name]
        bs = self.b[r][lo:lo + cnt]
        if any(x is None for x in bs):
            return None
        return sum(x << (8 * i) for i, x in enumerate(bs))

    def set(self, name, val):
        r, lo, cnt = SUB[name]
        for i in range(cnt):
            self.b[r][lo + i] = None if val is None else (val >> (8 * i)) & 0xFF

    def show(self, names=('eax', 'edx', 'ebx', 'ecx', 'edi')):
        return {n: self.get(n) for n in names}


def track(exe, start, regs=None, depth=0, max_steps=600, follow_limit=0x300):
    """Walk from start; returns (stores, calls, end_regs). stores: [(insn VA, address, size, value)];
    calls: [(insn VA, target, regs snapshot)]."""
    regs = regs or Regs()
    stores, calls = [], []
    va = start
    for _ in range(max_steps):
        i = exe.insn(va)
        if i is None:
            break
        m, ops = i.mnemonic, i.operands
        nxt = va + i.size
        if m == 'ret':
            break
        if m == 'jmp' and ops and ops[0].type == x86.X86_OP_IMM:
            va = ops[0].imm & 0xFFFFFFFF
            continue
        if m == 'jmp':          # indirect: stop
            break
        if m == 'call' and ops and ops[0].type == x86.X86_OP_IMM:
            tgt = ops[0].imm & 0xFFFFFFFF
            if depth < 1 and leaf(exe, tgt, follow_limit):
                s2, c2, regs = track(exe, tgt, regs, depth + 1)
                stores += s2
                calls += c2
            else:
                calls.append((va, tgt, regs.copy()))
                regs.set('eax', None)
            va = nxt
            continue
        if m == 'call':
            calls.append((va, None, regs.copy()))
            regs.set('eax', None)
            va = nxt
            continue
        if len(ops) == 2:
            d, s = ops
            sval = None
            if s.type == x86.X86_OP_IMM:
                sval = s.imm & ((1 << (8 * s.size)) - 1) if s.size else s.imm
            elif s.type == x86.X86_OP_REG:
                sval = regs.get(i.reg_name(s.reg)) if i.reg_name(s.reg) in SUB else None
            if d.type == x86.X86_OP_MEM:
                mm = d.mem
                if m == 'mov' and mm.base == 0 and mm.index == 0:
                    stores.append((va, mm.disp & 0xFFFFFFFF, d.size, sval))
            elif d.type == x86.X86_OP_REG:
                dn = i.reg_name(d.reg)
                if dn in SUB:
                    cur = regs.get(dn)
                    bits = 8 * SUB[dn][2]
                    mask = (1 << bits) - 1
                    if m == 'mov':
                        if s.type == x86.X86_OP_MEM:
                            regs.set(dn, None)
                        else:
                            regs.set(dn, sval)
                    elif m in ('xor', 'sub') and s.type == x86.X86_OP_REG and s.reg == d.reg:
                        regs.set(dn, 0)
                    elif m in ('add', 'sub', 'xor', 'or', 'and', 'shl', 'shr') and cur is not None and sval is not None:
                        v = {'add': cur + sval, 'sub': cur - sval, 'xor': cur ^ sval, 'or': cur | sval,
                             'and': cur & sval, 'shl': cur << sval, 'shr': cur >> sval}[m]
                        regs.set(dn, v & mask)
                    elif m in ('movzx', 'movsx', 'lea', 'imul', 'sar', 'add', 'sub', 'xor', 'or', 'and', 'shl',
                               'shr', 'xchg', 'cmp', 'test', 'mul', 'idiv', 'div', 'rol', 'ror', 'sbb', 'adc'):
                        if m not in ('cmp', 'test'):
                            regs.set(dn, None)
        elif len(ops) == 1 and ops[0].type == x86.X86_OP_REG:
            dn = i.reg_name(ops[0].reg)
            if dn in SUB:
                cur = regs.get(dn)
                mask = (1 << (8 * SUB[dn][2])) - 1
                if m == 'inc':
                    regs.set(dn, None if cur is None else (cur + 1) & mask)
                elif m == 'dec':
                    regs.set(dn, None if cur is None else (cur - 1) & mask)
                elif m in ('pop', 'neg', 'not'):
                    regs.set(dn, None)
        va = nxt
    return stores, calls, regs


def leaf(exe, va, limit):
    """A short function with no calls and no indirect jumps, inside an original code section."""
    if not exe.is_code(va):
        return False
    a = va
    while a < va + limit:
        i = exe.insn(a)
        if i is None:
            return False
        if i.mnemonic == 'call' or (i.mnemonic == 'jmp' and i.operands and i.operands[0].type != x86.X86_OP_IMM):
            return False
        if i.mnemonic == 'ret':
            return True
        a += i.size
    return False


PROLOGUE = b'\x53\x51\x52\x56\x57'   # push ebx; push ecx; push edx; push esi; push edi


def func_start(exe, site, back=0x200):
    data = exe.read(site - back, back)
    k = data.rfind(PROLOGUE)
    return None if k < 0 else site - back + k


def find_strings(exe):
    out = []
    pat = re.compile(rb'TERRAIN[0-9]*\\([A-Z0-9_]+)\.(PTS|GRP|RMP)\x00')
    for (va, size, raw, code, name) in exe.secs:
        for mt in pat.finditer(exe.blob[raw:raw + size]):
            out.append(dict(va=va + mt.start(), text=mt.group()[:-1].decode('latin1'),
                            stem=mt.group(1).decode('latin1'), kind=mt.group(2).decode('latin1'), section=name))
    return out


def refs_to(exe, target):
    """Code sites holding `target` as an imm32 (relocation index, then a raw scan of `mov r32, imm32`)."""
    sites = set()
    for site, val in exe.relocs.items():
        if val == target and exe.is_code(site):
            sites.add(site - 1)                 # the instruction starts one byte before the imm32 (mov r32, imm32)
    for (va, size, raw, code, name) in exe.secs:
        if not code:
            continue
        d = exe.blob[raw:raw + size]
        for op in range(0xB8, 0xC0):
            p = bytes([op]) + struct.pack('<I', target)
            k = d.find(p)
            while k >= 0:
                sites.add(va + k)
                k = d.find(p, k + 1)
    return sorted(s for s in sites if (exe.insn(s) is not None and exe.insn(s).mnemonic == 'mov'))


def jumps_to(exe, target):
    out = []
    for (va, size, raw, code, name) in exe.secs:
        if not code:
            continue
        d = exe.blob[raw:raw + size]
        for k in range(len(d) - 5):
            if d[k] in (0xE8, 0xE9) and (va + k + 5 + struct.unpack_from('<i', d, k + 1)[0]) & 0xFFFFFFFF == target:
                out.append((va + k, 'call' if d[k] == 0xE8 else 'jmp'))
    return out


def find_switch(exe, calls, span=0x800):
    """The jump-table switch (jmp dword ptr [reg*4 + T]) within span bytes of the given call sites whose case
    entries hold the most of them; returns dict(jmp, table, entries, default, bound)."""
    best = None
    lo, hi = min(calls) - span, max(calls) + span
    for a in range(lo, hi):
        b = exe.read(a, 8)
        if len(b) < 8:
            continue
        k = 1 if b[0] == 0x2E else 0
        if b[k] == 0xFF and b[k + 1] == 0x24 and (b[k + 2] & 0xC7) == 0x85:
            t = struct.unpack_from('<I', b, k + 3)[0]
            ents = []
            for n in range(64):
                e = struct.unpack_from('<I', exe.read(t + 4 * n, 4) or b'\0\0\0\0')[0]
                if not (exe.is_code(e)):
                    break
                ents.append(e)
            if not ents:
                continue
            score = sum(1 for c in calls if any(e <= c < e + 0x60 for e in ents))
            if best is None or score > best[0]:
                best = (score, a, t, ents)
    if not best or best[0] == 0:
        return None
    _, a, t, ents = best
    # the bound test right before it: cmp al, N / ja DEFAULT (scan back a few instructions)
    default, bound = None, None
    for back in range(2, 24):
        i = exe.insn(a - back)
        if i and i.mnemonic == 'ja' and i.address + i.size <= a:
            default = i.operands[0].imm & 0xFFFFFFFF
        if i and i.mnemonic == 'cmp' and i.operands[1].type == x86.X86_OP_IMM:
            bound = i.operands[1].imm
    if bound is not None:
        ents = ents[:bound + 1]
    return dict(jmp=a, table=t, entries=ents, default=default, bound=bound)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    exe = Exe(sys.argv[1])
    first_code = min(s[0] for s in exe.secs if s[3])    # the original code section (a mod's sections come later)
    strings = find_strings(exe)
    loaders = []
    for s in strings:
        for site in refs_to(exe, s['va']):
            entry = dict(string=s['text'], stem=s['stem'], kind=s['kind'], string_va=s['va'], ref=site)
            if exe.sec(site)[0] == first_code:
                start = func_start(exe, site)
                entry['hook'] = None
            else:   # a hook block: the original code jumps to the instruction that loads the string
                j = jumps_to(exe, site)
                entry['hook'] = ['%08x %s' % (a, k) for a, k in j]
                start = func_start(exe, j[0][0]) if j else None
            entry['func'] = start
            if start is not None:
                stores, calls, _ = track(exe, start)
                entry['stores'] = [dict(insn=a, addr=ad, size=sz, value=v) for a, ad, sz, v in stores]
                entry['calls'] = [dict(insn=a, target=t, regs=r.show()) for a, t, r in calls]
            loaders.append(entry)
    # print the loaders
    print('TERRAIN strings: %d' % len(strings))
    for e in sorted(loaders, key=lambda e: (e['kind'], e['func'] or 0)):
        f = e['func']
        print('\n%s  %-22s func %s  ref %08x%s' % (e['kind'], e['string'], '%08x' % f if f else '?', e['ref'],
                                                 ('  via hook ' + ', '.join(e['hook'])) if e['hook'] else ''))
        for st in e.get('stores', []):
            v = st['value']
            print('    store %08x  [%08x] (%d bytes) = %s' % (st['insn'], st['addr'], st['size'],
                                                            'unknown' if v is None else '%d (0x%x)' % (v, v)))
        for c in e.get('calls', []):
            r = c['regs']
            fmt = lambda v: '?' if v is None else '0x%x' % v
            extra = ''
            if r['edx'] is not None and exe.sec(r['edx']) and not exe.sec(r['edx'])[3]:
                extra = '  edx -> %r' % exe.cstr(r['edx'])
            print('    call  %08x -> %s  eax=%s edx=%s ebx=%s ecx=%s edi=%s%s' % (
                c['insn'], '%08x' % c['target'] if c['target'] else 'indirect', fmt(r['eax']), fmt(r['edx']),
                fmt(r['ebx']), fmt(r['ecx']), fmt(r['edi']), extra))
    # callers and the switch
    funcs = {e['func']: e for e in loaders if e['func']}
    callers = {}
    for f, e in funcs.items():
        for a, k in jumps_to(exe, f):
            if k == 'call':
                callers.setdefault(a, e)
    cases = []
    sw = None
    pts_calls = sorted(a for a, e in callers.items() if e['kind'] == 'PTS')
    if pts_calls:
        sw = find_switch(exe, pts_calls)
    print('\nCallers of the PTS loaders: %s' % ', '.join('%08x' % a for a in pts_calls))
    if sw:
        print('switch: jmp %08x, table %08x, %d entries, bound %s, default %s' % (
            sw['jmp'], sw['table'], len(sw['entries']), sw['bound'],
            '%08x' % sw['default'] if sw['default'] else '?'))
        for idx, ent in enumerate(sw['entries']):
            # the PTS call in this case: the first PTS call at or after the entry, before the next entry
            later = sorted(x for x in sw['entries'] + [sw['jmp']] if x > ent)
            end = later[0] if later else ent + 0x80
            pc = [a for a in pts_calls if ent <= a < max(end, ent + 1) + 0x20]
            stores, calls, _ = track(exe, ent, max_steps=40)
            # the call made just before the PTS call, in execution order (the sky colour on the PC); the stores
            # made before that call
            k = next((n for n, c in enumerate(calls) if pc and c[0] == pc[0]), None)
            pre = calls[:k] if k else []
            if pre:
                stores = [st for st in stores if st[0] < pc[0] and st[0] >= ent]
            row = dict(index=idx, entry=ent, is_default=(ent == sw['default']),
                       pts_call=pc[0] if pc else None,
                       pts=callers[pc[0]]['string'] if pc else None,
                       loaders=[(('%08x' % c[0]), callers[c[0]]['string']) for c in calls if c[0] in callers],
                       pre_call=('%08x' % pre[-1][1]) if pre else None,
                       pre_regs=pre[-1][2].show(('eax', 'edx', 'ebx', 'ecx')) if pre else None,
                       byte_stores=[dict(addr=ad, size=sz, value=v) for a, ad, sz, v in stores])
            cases.append(row)
            sky = row['pre_regs']
            print('  index %2d  case %08x%s  %s' % (idx, ent, ' (default)' if row['is_default'] else '',
                                                    ', '.join('%s %s' % x for x in row['loaders']) or '-'))
            if sky:
                print('            call %s with eax=%s edx=%s ebx=%s' % (
                    row['pre_call'], *(('?' if sky[k] is None else '0x%x' % sky[k]) for k in ('eax', 'edx', 'ebx'))))
            for st in row['byte_stores']:
                print('            store [%08x] (%d) = %s' % (st['addr'], st['size'], st['value']))
    if '--json' in sys.argv:
        out = sys.argv[sys.argv.index('--json') + 1]
        json.dump(dict(loaders=loaders, switch=sw, cases=cases), open(out, 'w'), indent=1, default=str)


if __name__ == '__main__':
    main()
