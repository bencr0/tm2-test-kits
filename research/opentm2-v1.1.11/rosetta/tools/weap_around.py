"""Print the listing lines around given addresses (static helper over a weap_lindis.py listing).

Usage: python -I weap_around.py LISTING BEFORE AFTER VA...

BEFORE and AFTER are line counts. Each VA is hex. The first line after the context
is the instruction at VA, or the next one if VA falls inside an instruction.
"""
import bisect
import sys


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    lines = open(sys.argv[1]).read().splitlines()
    addrs = [int(l.split(' ', 1)[0], 16) for l in lines]
    before, after = int(sys.argv[2]), int(sys.argv[3])
    for v in sys.argv[4:]:
        va = int(v, 16)
        i = bisect.bisect_left(addrs, va)
        print('== %08x' % va)
        for l in lines[max(0, i - before): i + after]:
            print(l)


if __name__ == '__main__':
    main()
