"""List the constants that each case of a jump-table switch sets (static, read-only).

    python -I terrain_cases.py EXE TABLE_VA COUNT [--first N] [--base VA --stride N] [--set REG=VALUE ...]

For each of the COUNT dword entries at TABLE_VA (the table of a Watcom `jmp dword ptr cs:[reg*4 + TABLE]`) the
script walks the case's code in a straight line from its entry. It tracks constant register values (`mov`,
`xor`/`sub` of a register with itself, `add`/`sub`/`or`/`and`/`shl`/`shr` with known values, `inc`/`dec`, on 32-,
16- and 8-bit registers), lists every `mov` store to a fixed address with its value, and stops at `ret`, at any
`jmp` (the end of the case), or where the walk runs into another case's entry or the place where other cases
jump to when they end (a shared tail). For a case that ends in a `jmp` or runs into such a place, it then prints
the registers the case set to constants: the values the shared tail goes on to use. For a case that ends in
`ret`, it prints EAX (the return value) when the case set it to a constant. Conditional jumps are not
followed (the walk falls through and says so).

--first N numbers the cases from N (a level switch indexed by level - 1: --first 1). With --base and --stride
(hex base, decimal stride), a store at base + k*stride + off is also shown as record k, +off (for example a table
of 40-byte records). --set REG=VALUE (repeatable; 32-bit register, hex with 0x or decimal) gives a register's
value at the dispatch, when the code before the switch leaves a known constant in it (such as `xor ebx, ebx`).

The exe is read from disk, never executed or modified. No game data is stored in this script.
"""
import struct
import sys

import capstone
from capstone import x86
import pefile

R32 = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']
SUB = {'al': ('eax', 0, 1), 'ah': ('eax', 1, 1), 'ax': ('eax', 0, 2),
       'bl': ('ebx', 0, 1), 'bh': ('ebx', 1, 1), 'bx': ('ebx', 0, 2),
       'cl': ('ecx', 0, 1), 'ch': ('ecx', 1, 1), 'cx': ('ecx', 0, 2),
       'dl': ('edx', 0, 1), 'dh': ('edx', 1, 1), 'dx': ('edx', 0, 2),
       'si': ('esi', 0, 2), 'di': ('edi', 0, 2), 'bp': ('ebp', 0, 2), 'sp': ('esp', 0, 2)}
for _r in R32:
    SUB[_r] = (_r, 0, 4)


def arg(name, default=None):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


def signed(v, size):
    bits = 8 * size
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def fmt(v, size=4):
    if v is None:
        return 'unknown'
    s = signed(v, size)
    return '%d (0x%x)' % (s, v) if s < 0 or v > 9 else '%d' % v


class Exe:
    def __init__(self, path):
        self.pe = pefile.PE(path, fast_load=True)
        self.ib = self.pe.OPTIONAL_HEADER.ImageBase
        self.md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        self.md.detail = True

    def read(self, va, n):
        sec = self.pe.get_section_by_rva(va - self.ib)
        if sec is None or not sec.PointerToRawData:     # no file data (such as Watcom's .bss)
            return b''
        try:
            return self.pe.get_data(va - self.ib, n)
        except Exception:
            return b''

    def insn(self, va):
        return next(self.md.disasm(bytes(self.read(va, 16)), va), None)


class Regs:
    def __init__(self):
        self.b = {r: [None] * 4 for r in R32}
        self.written = set()

    def get(self, name):
        r, lo, cnt = SUB[name]
        bs = self.b[r][lo:lo + cnt]
        return None if any(x is None for x in bs) else sum(x << (8 * i) for i, x in enumerate(bs))

    def set(self, name, val):
        r, lo, cnt = SUB[name]
        self.written.add(r)
        for i in range(cnt):
            self.b[r][lo + i] = None if val is None else (val >> (8 * i)) & 0xFF


def walk(exe, start, stops, seed=None, max_steps=200):
    """Returns (stores, end_text, notes, regs, jmp_target). stores: [(insn VA, address, size, value or None)]."""
    regs = Regs()
    for r, v in (seed or {}).items():
        regs.set(r, v)
    regs.written = set()
    stores, notes = [], []
    va = start
    end, target = 'step limit', None
    for _ in range(max_steps):
        if va != start and va in stops:
            end = 'runs into %08x (another case or a shared tail)' % va
            break
        i = exe.insn(va)
        if i is None:
            end = 'undecodable at %08x' % va
            break
        m, ops = i.mnemonic, i.operands
        if m == 'ret':
            end = 'ret at %08x' % va
            break
        if m == 'jmp':
            end = 'jmp at %08x -> %s' % (va, i.op_str)
            if ops and ops[0].type == x86.X86_OP_IMM:
                target = ops[0].imm & 0xFFFFFFFF
            break
        if m.startswith('j') or m in ('loop', 'jecxz'):
            notes.append('conditional %s %s at %08x (not followed)' % (m, i.op_str, va))
        elif m == 'call':
            notes.append('call %s at %08x' % (i.op_str, va))
            regs.set('eax', None)
        elif len(ops) == 2:
            d, s = ops
            sval = None
            if s.type == x86.X86_OP_IMM:
                sval = s.imm & ((1 << (8 * s.size)) - 1) if s.size else s.imm & 0xFFFFFFFF
            elif s.type == x86.X86_OP_REG and i.reg_name(s.reg) in SUB:
                sval = regs.get(i.reg_name(s.reg))
            if d.type == x86.X86_OP_MEM:
                if m == 'mov' and d.mem.base == 0 and d.mem.index == 0:
                    stores.append((va, d.mem.disp & 0xFFFFFFFF, d.size, sval))
            elif d.type == x86.X86_OP_REG and i.reg_name(d.reg) in SUB:
                dn = i.reg_name(d.reg)
                cur = regs.get(dn)
                mask = (1 << (8 * SUB[dn][2])) - 1
                if m == 'mov':
                    regs.set(dn, None if s.type == x86.X86_OP_MEM else sval)
                elif m in ('xor', 'sub') and s.type == x86.X86_OP_REG and s.reg == d.reg:
                    regs.set(dn, 0)
                elif m in ('add', 'sub', 'xor', 'or', 'and', 'shl', 'shr') and cur is not None and sval is not None:
                    v = {'add': cur + sval, 'sub': cur - sval, 'xor': cur ^ sval, 'or': cur | sval,
                         'and': cur & sval, 'shl': cur << sval, 'shr': cur >> sval}[m]
                    regs.set(dn, v & mask)
                elif m not in ('cmp', 'test'):
                    regs.set(dn, None)
        elif len(ops) == 1 and ops[0].type == x86.X86_OP_REG and i.reg_name(ops[0].reg) in SUB:
            dn = i.reg_name(ops[0].reg)
            cur = regs.get(dn)
            mask = (1 << (8 * SUB[dn][2])) - 1
            if m == 'inc':
                regs.set(dn, None if cur is None else (cur + 1) & mask)
            elif m == 'dec':
                regs.set(dn, None if cur is None else (cur - 1) & mask)
            elif m not in ('push',):
                regs.set(dn, None)
        va += i.size
    return stores, end, notes, regs, target


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    exe = Exe(sys.argv[1])
    table, count = int(sys.argv[2], 16), int(sys.argv[3])
    first = int(arg('--first', '0'))
    base = int(arg('--base'), 16) if arg('--base') else None
    stride = int(arg('--stride', '0'))
    seed = {}
    for k, a in enumerate(sys.argv):
        if a == '--set':
            r, v = sys.argv[k + 1].split('=')
            seed[r] = int(v, 0) & 0xFFFFFFFF
    entries = [struct.unpack('<I', exe.read(table + 4 * k, 4))[0] for k in range(count)]
    # first pass: where the cases jump to when they end (shared tails); the walk stops there too
    joins = set()
    for ent in set(entries):
        t = walk(exe, ent, set(entries), seed)[4]
        if t is not None:
            joins.add(t)
    stops = set(entries) | joins
    seen = {}
    for k, ent in enumerate(entries):
        num = first + k
        if ent in seen:
            print('case %2d: %08x  (same code as case %d)' % (num, ent, seen[ent]))
            continue
        seen[ent] = num
        stores, end, notes, regs, _ = walk(exe, ent, stops, seed)
        print('case %2d: %08x  %s' % (num, ent, end))
        for (a, addr, size, v) in stores:
            lab = ''
            if base is not None and stride and base <= addr < base + 64 * stride:
                lab = '  record %d +0x%x' % ((addr - base) // stride, (addr - base) % stride)
            print('    %08x  [%08x] (%d) = %s%s' % (a, addr, size, fmt(v, size), lab))
        for n in notes:
            print('    note: %s' % n)
        known = ['%s=%s' % (r, fmt(regs.get(r))) for r in R32 if r in regs.written and regs.get(r) is not None]
        if end.startswith('ret'):
            if 'eax' in regs.written and regs.get('eax') is not None:
                print('    returns eax=%s' % fmt(regs.get('eax')))
        elif known:
            print('    registers at the end: %s' % ', '.join(known))


if __name__ == '__main__':
    main()
