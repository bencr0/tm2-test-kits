# Find the instructions that read or write given struct fields in a linear disassembly text file (from
# ai_lindis.py). It also catches Watcom's "mov r32, dword [base + F-2]; sar r32, 0x10" idiom, which loads
# the signed 16-bit field at F (a plain search for F misses those, and a search for F-2 mislabels them).
#
# Usage: python -I ai_fieldscan.py LIN.txt NAME=HEXOFF [NAME=HEXOFF ...]
#
# Matches any base register except esp; check each hit's base register by reading the code around it.
import re
import sys

if len(sys.argv) < 3:
    sys.exit('usage: ai_fieldscan.py LIN.txt NAME=HEXOFF [NAME=HEXOFF ...]')
lines = open(sys.argv[1]).read().splitlines()
fields = {}
for a in sys.argv[2:]:
    n, o = a.split('=')
    fields[int(o, 16)] = n
pat = re.compile(r'\[(e[a-z]{2})(?: \+ (e[a-z]{2})(?:\*\d)?)? \+ 0x([0-9a-f]+)\]')
for k, line in enumerate(lines):
    va, ins = line.split(' ', 1)
    m = pat.search(ins)
    if not m or m.group(1) == 'esp':
        continue
    off = int(m.group(3), 16)
    hit = None
    if re.match(r'mov e[a-z]{2}, dword ptr', ins):
        reg = ins.split()[1].rstrip(',')
        sar = any(re.search(r' sar %s, 0x10$' % reg, lines[j]) for j in range(k + 1, min(k + 6, len(lines))))
        if sar and off + 2 in fields:
            hit = fields[off + 2] + ' (dword at -2, sar 16)'
        elif not sar and off in fields:
            hit = fields[off] + ' (dword)'
    elif off in fields:
        hit = fields[off]
    if hit:
        print(va, hit.ljust(32), ins)
