# Check the disassembly quoted in a markdown note against an exe (static; never runs the exe).
#
# Usage: python -I terrain_quotecheck.py EXE NOTE.md
#
# Inside fenced code blocks, every line of the form "<8 hex digits>  <mnemonic> <operands>  ; comment"
# (indented or not) is decoded again at that address with capstone and compared with the quoted
# instruction (comments after ';' and repeated spaces are ignored). Prints each mismatch with its line
# number, then the totals. Lines that are not addresses ("...", prose) are skipped.
import re
import sys

import capstone
import pefile

if len(sys.argv) != 3:
    sys.exit('usage: terrain_quotecheck.py EXE NOTE.md')
pe = pefile.PE(sys.argv[1], fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def decode(va):
    try:
        off = pe.get_offset_from_rva(va - IB)
    except Exception:
        return None
    if off is None:
        return None
    for i in md.disasm(bytes(pe.__data__[off:off + 16]), va):
        return ('%s %s' % (i.mnemonic, i.op_str)).strip()
    return None


ok = bad = 0
in_code = False
with open(sys.argv[2], encoding='utf-8') as f:
    for n, line in enumerate(f, 1):
        if line.strip().startswith('```'):
            in_code = not in_code
            continue
        if not in_code:
            continue
        m = re.match(r'\s*([0-9a-fA-F]{8})\s+(.*)$', line)
        if not m:
            continue
        va = int(m.group(1), 16)
        quoted = re.sub(r'\s+', ' ', m.group(2).split(';')[0]).strip()
        got = decode(va)
        if got == quoted:
            ok += 1
        else:
            bad += 1
            print('line %d, %08x: quoted "%s", file has "%s"' % (n, va, quoted, got))
print('matching lines: %d, mismatches: %d' % (ok, bad))
