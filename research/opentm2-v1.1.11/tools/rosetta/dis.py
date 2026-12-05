# Static disassembly helper (never executes the target). Usage: python -I dis.py EXE VA_START LEN
import sys, pefile, capstone
pe = pefile.PE(sys.argv[1], fast_load=True)
start = int(sys.argv[2], 16); n = int(sys.argv[3], 0)
off = pe.get_offset_from_rva(start - pe.OPTIONAL_HEADER.ImageBase)
data = pe.__data__[off:off+n]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for i in md.disasm(bytes(data), start):
    print("%08x  %-24s %s %s" % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
