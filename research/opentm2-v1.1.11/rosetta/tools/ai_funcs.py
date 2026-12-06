# Name the function that contains each given address, and list that function's direct callers, from a
# linear disassembly text file (from ai_lindis.py). Function starts are approximated by direct call
# targets plus the first push after a ret (Watcom pads between functions with nop, "mov eax, eax" and
# similar). Static text analysis only.
#
# Usage: python -I ai_funcs.py LIN.txt VA [VA ...]
#
# "0 direct callers" does not prove dead code: also check jump tables, pointers (ai_relocrefs.py,
# dataref.py) and calls from the mod's sections (xref.py).
import bisect
import re
import sys

if len(sys.argv) < 3:
    sys.exit('usage: ai_funcs.py LIN.txt VA [VA ...]')
PAD = ('nop', 'mov eax, eax', 'lea eax, [eax]', 'lea eax, [eax + eax]', 'lea esi, [esi]')
L = [l.rstrip('\n').split(' ', 1) for l in open(sys.argv[1])]
L = [(a, b.strip()) for a, b in L]
VA = [int(a, 16) for a, _ in L]
calls = {}
starts = set()
for k, (a, ins) in enumerate(L):
    m = re.match(r'call 0x([0-9a-f]+)$', ins)
    if m:
        t = int(m.group(1), 16)
        starts.add(t)
        calls.setdefault(t, []).append(int(a, 16))
    if ins.startswith('ret'):
        j = k + 1
        while j < len(L) and L[j][1] in PAD:
            j += 1
        if j < len(L) and L[j][1].startswith('push'):
            starts.add(VA[j])
S = sorted(starts)


def fstart(v):
    k = bisect.bisect_right(S, v) - 1
    return S[k] if k >= 0 else 0


for a in sys.argv[2:]:
    v = int(a, 16)
    f = fstart(v)
    c = calls.get(f, [])
    print('%08x: function %08x, %d direct callers: %s' %
          (v, f, len(c), ' '.join('%08x(%08x)' % (x, fstart(x)) for x in c[:12])))
