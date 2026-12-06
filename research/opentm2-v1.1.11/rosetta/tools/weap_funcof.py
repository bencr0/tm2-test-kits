"""Name the function that holds each address, and list the direct calls to it (static helper over a listing).

Usage: python -I weap_funcof.py LISTING VA... [--callers N]

LISTING is a weap_lindis.py output. A function start is taken to be the nearest direct 'call' target at or below VA.
Only targets inside the listing count. A function reached only through a pointer, a jump table or a hook in another
section is missed this way. Check those with weap_relocrefs.py, xref.py or dataref.py.
For each VA it prints the start, the offset of VA in it, and up to N call sites (default 12).
"""
import bisect
import sys
from collections import defaultdict


def main():
    args = sys.argv[1:]
    ncallers = 12
    if '--callers' in args:
        k = args.index('--callers')
        ncallers = int(args[k + 1])
        del args[k:k + 2]
    if len(args) < 2:
        sys.exit(__doc__)
    lines = open(args[0]).read().splitlines()
    lo = int(lines[0].split(' ', 1)[0], 16)
    hi = int(lines[-1].split(' ', 1)[0], 16)
    callers = defaultdict(list)
    for l in lines:
        parts = l.split(' ', 2)
        if len(parts) == 3 and parts[1] == 'call' and parts[2].startswith('0x'):
            try:
                t = int(parts[2], 16)
            except ValueError:
                continue
            if lo <= t <= hi:
                callers[t].append(int(parts[0], 16))
    starts = sorted(callers)
    for v in args[1:]:
        va = int(v, 16)
        i = bisect.bisect_right(starts, va) - 1
        if i < 0:
            print('%08x: no direct call target at or below it' % va)
            continue
        s = starts[i]
        sites = callers[s]
        more = ' ...' if len(sites) > ncallers else ''
        print('%08x in function %08x (+0x%x); %d direct calls: %s%s' % (
            va, s, va - s, len(sites), ' '.join('%08x' % c for c in sites[:ncallers]), more))


if __name__ == '__main__':
    main()
