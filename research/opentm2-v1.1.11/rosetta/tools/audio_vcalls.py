"""List virtual calls made through a global object pointer, with the register arguments set before each call.

Usage: python -I audio_vcalls.py LISTING OBJPTR VTOFF SLOT [WINDOW]

LISTING is a linear disassembly text file ('address mnemonic operands' per line, as weap_lindis.py or
ai_lindis.py write it). OBJPTR is the hex address of the global that holds the object pointer (for example 626010),
VTOFF the hex offset of the vtable pointer inside the object (for example 1c), SLOT the hex byte offset of the vtable
slot to report (0 = first slot). WINDOW is how many lines to look back (default 24).

A call is reported when, inside the window and without crossing another call, a ret or a jmp, the code loads
reg <- [obj + VTOFF] and obj <- [OBJPTR], then calls 'dword ptr [reg + SLOT]'. For each call the last values loaded
into EDX, EBX and ECX (Watcom's 2nd to 4th arguments; EAX is the object) and the pushes (stack arguments, last pushed
first) are printed. Static text analysis only: check odd hits with dis.py.
"""
import re
import sys

CALL = re.compile(r'dword ptr \[(e[a-z]{2})(?: \+ (0x[0-9a-f]+|\d+))?\]$')
LOADVT = re.compile(r'(e[a-z]{2}), dword ptr \[(e[a-z]{2})(?: \+ (0x[0-9a-f]+|\d+))?\]$')
REGSET = re.compile(r'(e[abcd]x|e[sd]i|ebp), (.*)$')


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    lines = [l.rstrip('\n').split(' ', 2) for l in open(sys.argv[1])]
    objptr = 'dword ptr [0x%x]' % int(sys.argv[2], 16)
    vtoff = int(sys.argv[3], 16)
    slot = int(sys.argv[4], 16)
    win = int(sys.argv[5]) if len(sys.argv) > 5 else 24
    for k, p in enumerate(lines):
        if len(p) < 3 or p[1] != 'call':
            continue
        m = CALL.match(p[2])
        if not m or (int(m.group(2), 0) if m.group(2) else 0) != slot:
            continue
        reg, found, regs, pushes = m.group(1), False, {}, []
        for j in range(k - 1, max(0, k - win) - 1, -1):
            q = lines[j]
            if len(q) < 3:
                if len(q) == 2 and q[1].startswith('ret'):
                    break
                continue
            if q[1] in ('call', 'ret', 'jmp'):
                break
            mv = LOADVT.match(q[2])
            if q[1] == 'mov' and reg and mv and mv.group(1) == reg and \
                    (int(mv.group(3), 0) if mv.group(3) else 0) == vtoff:
                obj = mv.group(2)
                for i in range(j - 1, max(0, j - win) - 1, -1):
                    r = lines[i]
                    if len(r) == 3 and r[1] in ('call', 'ret', 'jmp'):
                        break
                    if len(r) == 3 and r[1] == 'mov' and r[2] == '%s, %s' % (obj, objptr):
                        found = True
                        break
                reg = None
            if q[1] == 'push':
                pushes.append(q[2])
            mr = REGSET.match(q[2])
            if q[1] in ('mov', 'xor') and mr and mr.group(1) not in regs:
                regs[mr.group(1)] = '0' if q[1] == 'xor' and mr.group(2) == mr.group(1) else mr.group(2)
        if found:
            print('%s edx=%s ebx=%s ecx=%s push(last->first)=%s' % (
                p[0], regs.get('edx', '?'), regs.get('ebx', '?'), regs.get('ecx', '?'), ','.join(pushes)))


if __name__ == '__main__':
    main()
