"""Map which addresses of a data range the code references, and the gaps between them (static helper).

Usage: python -I match_refgaps.py EXE LO HI [MINGAP]

Reads the exe's base relocations (every stored absolute address) and keeps the values in [LO, HI). It prints each
gap of at least MINGAP bytes (default 0x10) between referenced addresses, then every referenced address with its
number of references. A large unreferenced gap inside a block of game globals is space nothing addresses directly:
an array reached only through a base held in a register, padding, or an array a patch moved elsewhere (compare
the gap size with the moved array's size). Values held in registers or computed at run time are not seen.
Never runs or writes the exe.
"""
import sys

import pefile


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    pe = pefile.PE(sys.argv[1], fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])
    lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
    mingap = int(sys.argv[4], 0) if len(sys.argv) > 4 else 0x10
    refs = {}
    for blk in getattr(pe, 'DIRECTORY_ENTRY_BASERELOC', []):
        for e in blk.entries:
            if e.type != 3:  # IMAGE_REL_BASED_HIGHLOW
                continue
            v = pe.get_dword_at_rva(e.rva)
            if v is not None and lo <= v < hi:
                refs[v] = refs.get(v, 0) + 1
    prev = lo
    for v in sorted(refs):
        if v - prev >= mingap:
            print('gap %08x..%08x (0x%x bytes)' % (prev, v, v - prev))
        prev = v
    if hi - prev >= mingap:
        print('gap %08x..%08x (0x%x bytes, to the end of the range)' % (prev, hi, hi - prev))
    print('referenced:', ' '.join('%x:%d' % (v, refs[v]) for v in sorted(refs)))


if __name__ == '__main__':
    main()
