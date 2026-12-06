"""For every direct call to the given functions, print the register and stack arguments set just before it.

Usage: python -I audio_callargs.py LISTING N TARGET [TARGET ...]

LISTING is a linear disassembly text file ('address mnemonic operands' per line, as weap_lindis.py or ai_lindis.py
write it). N is how many lines to look back (stopping early at a call, ret or jump). Each TARGET is a hex address.
For each 'call TARGET' the script prints the last value loaded into EAX, EDX, EBX and ECX (Watcom's register
arguments, in that order) and the pushes (stack arguments, last pushed first). Byte registers count for their
32-bit register. A '.' means no load was seen in the window (the value comes from earlier code).
Static text analysis only: read doubtful sites with dis.py.
"""
import re
import sys

REG = re.compile(r'(eax|edx|ebx|ecx|al|dl|bl|cl), (.*)$')
WIDE = {'al': 'eax', 'dl': 'edx', 'bl': 'ebx', 'cl': 'ecx'}


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    lines = [l.rstrip('\n').split(' ', 2) for l in open(sys.argv[1])]
    n = int(sys.argv[2])
    targets = {int(t, 16) for t in sys.argv[3:]}
    for k, p in enumerate(lines):
        if len(p) != 3 or p[1] != 'call' or not p[2].startswith('0x') or int(p[2], 16) not in targets:
            continue
        regs, pushes = {}, []
        for j in range(k - 1, max(0, k - n) - 1, -1):
            q = lines[j]
            if len(q) < 3:
                if len(q) == 2 and q[1].startswith('ret'):
                    break
                continue
            if q[1] in ('call', 'ret', 'jmp') or q[1].startswith('j'):
                break
            if q[1] == 'push':
                pushes.append(q[2])
            m = REG.match(q[2])
            if m and q[1] in ('mov', 'xor', 'movsx', 'movzx', 'lea'):
                r = WIDE.get(m.group(1), m.group(1))
                if r not in regs:
                    regs[r] = '0' if q[1] == 'xor' and m.group(2) == m.group(1) else m.group(2)
        print('%s call %s eax=%s edx=%s ebx=%s ecx=%s push=%s' % (
            p[0], p[2], regs.get('eax', '.'), regs.get('edx', '.'), regs.get('ebx', '.'), regs.get('ecx', '.'),
            ','.join(pushes)))


if __name__ == '__main__':
    main()
