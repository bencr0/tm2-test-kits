# Print a jump table's cases: index, target, and the first instruction at each target, with the C string an
# immediate points to (if any). Shows at a glance what a switch on a car number or type returns per case.
# Static read only: never runs or writes the exe.
# Usage: python -I cars_jtmap.py EXE TABLE_VA COUNT [INSNS]   (hex VA; INSNS = instructions per case, default 1)
import sys, re, struct, pefile, capstone
pe = pefile.PE(sys.argv[1], fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
table, count = int(sys.argv[2], 16), int(sys.argv[3], 0)
per = int(sys.argv[4], 0) if len(sys.argv) > 4 else 1
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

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
    if z < 1 or not all(32 <= c < 127 for c in d[:z]):
        return None
    return d[:z].decode()

for k in range(count):
    tgt = struct.unpack_from('<I', raw(table + 4 * k, 4))[0]
    parts = []
    for i in list(md.disasm(raw(tgt, 16 * per), tgt))[:per]:
        txt = '%s %s' % (i.mnemonic, i.op_str)
        for m in re.finditer(r'0x([0-9a-f]{6,8})', i.op_str):
            s = cstr(int(m.group(1), 16))
            if s:
                txt += ' ("%s")' % s
        parts.append(txt)
    print('%3d  %08x  %s' % (k, tgt, ' ; '.join(parts)))
