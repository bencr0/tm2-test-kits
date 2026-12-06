# Find "f() % N" and "f() & MASK" shapes: for every direct call to a function (for example rand()), report the
# constant divisors and masks applied to its result in the next few instructions. Static only: reads the exe from disk,
# never runs it and never writes to it.
#
# Usage: python -I hud_callmod.py EXE FUNC_VA [--window N] [--divisor D]
#   --window N   instructions to inspect after each call (default 12)
#   --divisor D  print only call sites whose result is divided by D (for example 5 for "rand() % 5")
#
# Watcom code computes "x % D" as: mov reg, D / cdq or sar edx, 0x1f / idiv reg, with the remainder in EDX.
# The constant is tracked through "mov reg, imm" inside the window, so a divisor loaded before the call is shown as '?'.
import argparse, re, struct
import pefile, capstone

ap = argparse.ArgumentParser()
ap.add_argument('exe')
ap.add_argument('func', type=lambda s: int(s, 16))
ap.add_argument('--window', type=int, default=12)
ap.add_argument('--divisor', type=int)
a = ap.parse_args()

pe = pefile.PE(a.exe, fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
MOV_IMM = re.compile(r'^(e[a-d]x|e[sd]i|ebp), (0x[0-9a-f]+|\d+)$')
total = shown = 0
for s in pe.sections:
    if not s.Characteristics & 0x20000000:  # executable sections only
        continue
    name = s.Name.rstrip(b'\0').decode(errors='replace')
    d = bytes(s.get_data())
    base = IB + s.VirtualAddress
    for i in range(len(d) - 5):
        if d[i] != 0xE8:
            continue
        if (base + i + 5 + struct.unpack_from('<i', d, i + 1)[0]) & 0xFFFFFFFF != a.func:
            continue
        total += 1
        va = base + i
        consts, uses, divs = {}, [], []
        for x in list(md.disasm(d[i + 5:i + 5 + 15 * a.window], va + 5))[:a.window]:
            if x.mnemonic in ('call', 'ret', 'jmp'):
                break
            m = MOV_IMM.match(x.op_str)
            if x.mnemonic == 'mov' and m:
                consts[m.group(1)] = int(m.group(2), 0)
            elif x.mnemonic in ('idiv', 'div'):
                v = consts.get(x.op_str.strip())
                divs.append(v)
                uses.append('%s %s (= %s) at %08x' % (x.mnemonic, x.op_str, '?' if v is None else v, x.address))
            elif x.mnemonic == 'and' and x.op_str.startswith('eax, 0x'):
                uses.append('and %s at %08x' % (x.op_str, x.address))
        if a.divisor is not None and a.divisor not in divs:
            continue
        shown += 1
        print('%08x %-8s %s' % (va, name, '; '.join(uses) if uses else '-'))
print('calls found: %d, shown: %d' % (total, shown))
