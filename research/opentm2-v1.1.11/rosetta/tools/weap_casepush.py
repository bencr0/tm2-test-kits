"""Walk switch cases and list the instructions that carry constants (static helper over a listing).

Usage: python -I weap_casepush.py LISTING STOP [NAME=]VA... [--max N]

For each case start VA (hex, optionally labelled NAME=VA), the listing is followed line by line until
'jmp STOP' (the switch's common exit, hex) or a 'ret', at most N lines (default 400).
It prints every push, call and ret, and every 'mov' with a hex immediate that does not touch the stack.
Watcom passes the first four arguments in EAX, EDX, EBX and ECX and the rest on the stack, so the pushes and
register loads just before a call are its arguments: for example a damage value pushed before a spawn call.
"""
import bisect
import sys


def main():
    args = sys.argv[1:]
    limit = 400
    if '--max' in args:
        k = args.index('--max')
        limit = int(args[k + 1])
        del args[k:k + 2]
    if len(args) < 3:
        sys.exit(__doc__)
    lines = open(args[0]).read().splitlines()
    addrs = [int(l.split(' ', 1)[0], 16) for l in lines]
    stop = 'jmp 0x%x' % int(args[1], 16)
    for v in args[2:]:
        name, va = v.split('=', 1) if '=' in v else (v, v)
        i = bisect.bisect_left(addrs, int(va, 16))
        print('== %s %s' % (name, va))
        n = 0
        while i < len(lines) and n < limit:
            l = lines[i]
            m = l.split(' ', 1)[1] if ' ' in l else ''
            keep = (m.startswith('push') or m.startswith('call') or m.startswith('ret')
                    or (m.startswith('mov') and ', 0x' in m and 'esp' not in m))
            if keep:
                print('   ', l)
            if m == stop or m.startswith('ret'):
                break
            i += 1
            n += 1


if __name__ == '__main__':
    main()
