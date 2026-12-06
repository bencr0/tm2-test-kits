"""List the instructions in an address window that use any of the given numbers (static helper over a listing).

Usage: python -I weap_immscan.py LISTING LO HI NUM...

LO and HI are hex addresses (HI excluded). Each NUM is decimal or 0x-hex. A number matches a whole operand token
in capstone's spelling, so 800 matches '0x320' and 5 matches '5'. Displacements inside brackets match too,
which also finds field offsets: read each hit before trusting it.
"""
import re
import sys

TOKEN = re.compile(r'(?<![\w.])(0x[0-9a-fA-F]+|\d+)(?![\w.])')


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
    want = {int(x, 0) for x in sys.argv[4:]}
    for l in open(sys.argv[1]):
        parts = l.rstrip('\n').split(' ', 2)
        if len(parts) < 3:
            continue
        a = int(parts[0], 16)
        if not lo <= a < hi:
            continue
        for tok in TOKEN.findall(parts[2]):
            if int(tok, 0) in want:
                print(l.rstrip('\n'))
                break


if __name__ == '__main__':
    main()
