"""List every absolute reference into given address ranges, using the exe's relocation table (static).

Usage: python -I weap_relocrefs.py EXE RANGE...

Each RANGE is a hex address (one byte) or LO-HI (hex, HI excluded), for example 4f0910-4f1190 for a whole table.
The .reloc section lists every place that holds an absolute address, so this finds instruction operands such as
'mov eax, 0x4f004c' and pointer tables, with no false hits from data that only looks like an address.
It does not find relative calls and jumps (use xref.py) or addresses built at run time.
Output: the site, its section, and the address it holds.
"""
import sys

import pefile


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    pe = pefile.PE(sys.argv[1], fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])
    base = pe.OPTIONAL_HEADER.ImageBase
    ranges = []
    for a in sys.argv[2:]:
        if '-' in a:
            lo, hi = a.split('-', 1)
            ranges.append((int(lo, 16), int(hi, 16)))
        else:
            v = int(a, 16)
            ranges.append((v, v + 1))

    def section_of(rva):
        for s in pe.sections:
            if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
                return s.Name.rstrip(b'\0').decode()
        return '?'

    for blk in getattr(pe, 'DIRECTORY_ENTRY_BASERELOC', []):
        for e in blk.entries:
            if e.type != 3:  # IMAGE_REL_BASED_HIGHLOW
                continue
            val = pe.get_dword_at_rva(e.rva)
            if val is None:
                continue
            for lo, hi in ranges:
                if lo <= val < hi:
                    print('%08x (%s) -> %08x' % (base + e.rva, section_of(e.rva), val))
                    break


if __name__ == '__main__':
    main()
