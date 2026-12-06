# Find small Watcom switches by byte pattern: a `cmp reg, N` (N given) shortly before `jmp cs:[reg*4 + TABLE]`.
# Works where a linear disassembly loses sync on the jump tables Watcom puts in front of functions.
# Static read only: never runs or writes the exe.
# Usage: python -I cars_swscan.py EXE N[,N2...]      (for example 0xe for a switch on car numbers 0..14)
import sys, re, struct, pefile, capstone
pe = pefile.PE(sys.argv[1], fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
bounds = [int(x, 0) for x in sys.argv[2].split(',')]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dword(va):
    try:
        return struct.unpack_from('<I', pe.__data__, pe.get_offset_from_rva(va - IB))[0]
    except Exception:
        return None

for s in pe.sections:
    if not (s.Characteristics & 0x20000000) or not s.SizeOfRawData:  # executable sections only
        continue
    data = bytes(s.get_data())
    base = IB + s.VirtualAddress
    # ff 24 85/8d/95/9d/b5/bd = jmp dword ptr [reg*4 + disp32], optionally with a cs: prefix (2e)
    for m in re.finditer(rb'\xff\x24[\x85\x8d\x95\x9d\xb5\xbd]', data):
        j = m.start() - (1 if m.start() > 0 and data[m.start() - 1] == 0x2e else 0)
        table = struct.unpack_from('<I', data, m.end())[0]
        for back in range(4, 25):  # the cmp must decode cleanly up to the jmp
            st = j - back
            if st < 0:
                break
            ins = list(md.disasm(data[st:j + 8], base + st))
            if base + j not in [i.address for i in ins]:
                continue
            hit = None
            for i in ins:
                if i.address >= base + j or i.mnemonic != 'cmp':
                    continue
                ops = i.op_str.split(', ')
                if len(ops) == 2:
                    try:
                        if int(ops[1], 0) in bounds:
                            hit = i
                    except ValueError:
                        pass
            if hit:
                first = [dword(table + 4 * k) for k in range(4)]
                print('%08x  cmp at %08x (%s)  table %08x  first targets: %s' % (
                    base + j, hit.address, hit.op_str, table, ' '.join('%08x' % v for v in first if v is not None)))
                break
