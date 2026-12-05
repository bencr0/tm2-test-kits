# Find 32-bit little-endian occurrences of given VAs anywhere in the file's sections (pointer tables).
import sys, pefile, struct
pe = pefile.PE(sys.argv[1], fast_load=True); IB = pe.OPTIONAL_HEADER.ImageBase
targets = {int(a, 16) for a in sys.argv[2:]}
for s in pe.sections:
    d = bytes(s.get_data()); base = IB + s.VirtualAddress
    for i in range(0, len(d) - 3):
        v = struct.unpack_from('<I', d, i)[0]
        if v in targets:
            print('%08x (%s) holds %08x' % (base + i, s.Name.rstrip(b'\0').decode(), v))
