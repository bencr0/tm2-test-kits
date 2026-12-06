"""Convert file offsets (as 'strings -t x' prints them) to virtual addresses, with the string there (static).

Usage: python -I match_offva.py EXE OFFSET...

Each OFFSET is hex. Sections without file data (Watcom's .bss reports raw size but no raw pointer) are skipped.
Feed the printed VA to weap_relocrefs.py or ai_relocrefs.py to find the code that uses the string.
"""
import sys

import pefile


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    pe = pefile.PE(sys.argv[1], fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    for a in sys.argv[2:]:
        off = int(a, 16)
        for s in pe.sections:
            if not s.PointerToRawData or not (s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData):
                continue
            va = base + s.VirtualAddress + off - s.PointerToRawData
            text = pe.__data__[off:off + 64].split(b'\0')[0]
            print('%x -> %08x (%s) %r' % (off, va, s.Name.rstrip(b'\0').decode(), text))


if __name__ == '__main__':
    main()
