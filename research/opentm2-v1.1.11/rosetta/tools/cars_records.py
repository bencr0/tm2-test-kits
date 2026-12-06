# Decode the TM2 PC mod's 64-byte extended car records from an exe (static read only: never runs or writes it).
# Layout, as the mod's own code reads it (see the car slots pilot, F22):
#   +0x00 code string (CARSDB\<code>)   +0x04 model id word (low byte = base type)   +0x06 base type byte
#   +0x07 flags (bit 0: the stats hook applies +0x08 and +0x0A)   +0x08 armor word   +0x0A top speed word
#   +0x0C name string                    +0x30 CAR INFO picture file name
# Usage: python -I cars_records.py EXE VA COUNT [--all]
#   VA: address of record 0 (hex), COUNT: number of records. Empty records are skipped unless --all is given.
import sys, struct, pefile
args = [a for a in sys.argv[1:] if a != '--all']
show_all = '--all' in sys.argv
pe = pefile.PE(args[0], fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
va0, count = int(args[1], 16), int(args[2], 0)

def raw(va, n):
    for s in pe.sections:
        lo = IB + s.VirtualAddress
        if s.PointerToRawData and s.SizeOfRawData and lo <= va < lo + s.SizeOfRawData:
            off = s.PointerToRawData + va - lo
            return bytes(pe.__data__[off:off + min(n, lo + s.SizeOfRawData - va)])
    return b''

def cstr(b):
    z = b.find(b'\0')
    return b[:z if z >= 0 else len(b)].decode('latin-1')

print('rec  code id    base flags +8(armor) +A(speed) name / picture')
for k in range(count):
    r = raw(va0 + 64 * k, 64)
    if len(r) < 64:
        print('%3d  (no file data at %08x)' % (k, va0 + 64 * k))
        break
    if not show_all and not any(r):
        continue
    mid, = struct.unpack_from('<H', r, 4)
    w8, wa = struct.unpack_from('<HH', r, 8)
    print('%3d  %-4s %04x  %02x   %02x    %5d     %5d     %s / %s' % (
        k, cstr(r[0:4]), mid, r[6], r[7], w8, wa, cstr(r[0x0C:0x30]), cstr(r[0x30:0x40])))
