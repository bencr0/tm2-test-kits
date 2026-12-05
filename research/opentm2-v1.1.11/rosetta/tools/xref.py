# Find direct call/jmp references (E8/E9 rel32) to given VAs in every executable section (static scan).
import sys, pefile, struct
pe = pefile.PE(sys.argv[1], fast_load=True); IB = pe.OPTIONAL_HEADER.ImageBase
targets = [int(a, 16) for a in sys.argv[2:]]
for s in pe.sections:
    if not (s.Characteristics & 0x20000000): continue
    d = bytes(s.get_data()); base = IB + s.VirtualAddress
    for i in range(len(d) - 5):
        if d[i] in (0xE8, 0xE9):
            tgt = (base + i + 5 + struct.unpack_from('<i', d, i + 1)[0]) & 0xffffffff
            if tgt in targets:
                print('%s %08x -> %08x (%s)' % ('call' if d[i] == 0xE8 else 'jmp ', base + i, tgt, s.Name.rstrip(b'\0').decode()))
