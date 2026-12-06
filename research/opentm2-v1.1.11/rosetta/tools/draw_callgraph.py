# List the direct (rel32) call targets that fall inside a VA range, with their callers.
# Reads a listing made by draw_lindis.py (static; never runs the target).
# Usage: python -I draw_callgraph.py ASMFILE VA_LO VA_HI      (VAs in hex)
# Output: "<target> <- <caller> <caller> ..." (first 12 callers, then the count)
import sys, re, collections
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
callers = collections.defaultdict(list)
for line in open(sys.argv[1]):
    p = line.split(None, 3)
    if len(p) < 4 or p[2] != 'call':
        continue
    m = re.match(r'(0x[0-9a-f]+)$', p[3].strip())
    if m:
        t = int(m.group(1), 16)
        if lo <= t < hi:
            callers[t].append(int(p[0], 16))
for t in sorted(callers):
    c = callers[t]
    more = (' ...(%d)' % len(c)) if len(c) > 12 else ''
    print('%08x <- %s%s' % (t, ' '.join('%08x' % x for x in c[:12]), more))
