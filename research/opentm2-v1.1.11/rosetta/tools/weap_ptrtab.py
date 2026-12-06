"""Dump a table of 32-bit values, such as a switch jump table or a message table (static).

Usage: python -I weap_ptrtab.py EXE VA N

Prints N little-endian dwords from address VA (hex). When a value points into the image at a printable
zero-terminated string, the string is shown too. Watcom puts jump tables in the code section, just before
the 'jmp dword ptr cs:[reg*4 + table]' that uses them.
"""
import struct
import sys

import pefile


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    pe = pefile.PE(sys.argv[1], fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    end = base + pe.OPTIONAL_HEADER.SizeOfImage
    start, n = int(sys.argv[2], 16), int(sys.argv[3], 0)

    def read(va, k):
        try:
            return pe.get_data(va - base, k)
        except Exception:
            return None

    for i in range(n):
        va = start + 4 * i
        raw = read(va, 4)
        if raw is None or len(raw) < 4:
            print('%08x [%3d] (not in the file)' % (va, i))
            continue
        v = struct.unpack('<I', raw)[0]
        text = ''
        if base <= v < end:
            d = read(v, 64)
            if d:
                z = d.split(b'\0')[0]
                if len(z) >= 2 and all(32 <= c < 127 for c in z):
                    text = z.decode()
        print('%08x [%3d] %08x %s' % (va, i, v, text))


if __name__ == '__main__':
    main()
