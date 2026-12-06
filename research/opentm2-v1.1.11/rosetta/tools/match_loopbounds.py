"""Find the loop bounds of a record array: the compare that follows each use of its stride (static helper).

Usage: python -I match_loopbounds.py LISTING STRIDE [WINDOW]

LISTING is a linear disassembly ('address mnemonic operands' per line, as weap_lindis.py or ai_lindis.py write).
STRIDE is the record size (hex or decimal), for example 0x898. For every 'add REG, STRIDE' and every
'imul REG, REG, STRIDE' it prints the first 'cmp' in the next WINDOW lines (default 6). A compare with an
immediate is a fixed bound (a record count times the stride, or a count); a compare with a register is a loop
over a count variable, whose load is usually a few lines before. Read each hit in context with dis.py.
Watcom also multiplies by shifts and adds (0x880 = (x << 4) + x, then << 7); those sites are not found here.
"""
import re
import sys


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    lines = open(sys.argv[1]).read().splitlines()
    stride = int(sys.argv[2], 0)
    window = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    pat = re.compile(r'^(\w+) (add|imul) (e\w\w), (?:e\w\w, )?(0x[0-9a-f]+|\d+)$')
    for k, line in enumerate(lines):
        m = pat.match(line)
        if not m or int(m.group(4), 0) != stride:
            continue
        hit = None
        for j in range(k + 1, min(k + 1 + window, len(lines))):
            parts = lines[j].split(' ', 2)
            if len(parts) > 1 and parts[1] == 'cmp':
                hit = lines[j]
                break
        print('%s  |  %s' % (line, hit if hit else '(no cmp within %d lines)' % window))


if __name__ == '__main__':
    main()
