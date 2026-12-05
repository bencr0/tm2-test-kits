# List rel32 calls/jumps from a code range into the mod's added sections (>= 0xE10000) - static scan.
import sys, pefile, capstone
pe = pefile.PE(sys.argv[1], fast_load=True); IB = pe.OPTIONAL_HEADER.ImageBase
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
off = pe.get_offset_from_rva(lo - IB); data = bytes(pe.__data__[off:off + (hi - lo)])
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
n = 0
for i in md.disasm(data, lo):
    if i.mnemonic in ('call', 'jmp') and i.op_str.startswith('0x'):
        t = int(i.op_str, 16)
        if t >= 0xE10000:
            print('%08x %s %s' % (i.address, i.mnemonic, i.op_str)); n += 1
print('mod jumps found:', n)
