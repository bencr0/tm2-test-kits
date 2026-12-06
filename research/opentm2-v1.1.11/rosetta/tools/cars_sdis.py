# Disassemble a range and annotate every 32-bit immediate or displacement that points at a printable C string.
# Static read only: never runs or writes the exe. Start VA must be an instruction boundary.
# Usage: python -I cars_sdis.py EXE VA LEN      (VA hex, LEN decimal or 0x..)
import sys, re, pefile, capstone
pe = pefile.PE(sys.argv[1], fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase

def raw(va, n):
    for s in pe.sections:
        lo = IB + s.VirtualAddress
        if s.SizeOfRawData and lo <= va < lo + s.SizeOfRawData:
            off = s.PointerToRawData + va - lo
            return bytes(pe.__data__[off:off + min(n, lo + s.SizeOfRawData - va)])
    return b''

def cstr(va):
    d = raw(va, 64)
    z = d.find(b'\0')
    if z < 2 or not all(32 <= c < 127 for c in d[:z]):
        return None
    return d[:z].decode()

start, n = int(sys.argv[2], 16), int(sys.argv[3], 0)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for i in md.disasm(raw(start, n), start):
    note = ''.join('  ; "%s"' % s for s in (cstr(int(m.group(1), 16)) for m in re.finditer(r'0x([0-9a-f]{6,8})', i.op_str)) if s)
    print('%08x  %-22s %s %s%s' % (i.address, i.bytes.hex(), i.mnemonic, i.op_str, note))
