# Linear disassembly of a VA range to a text file (static; never runs the target).
# Unlike dis.py it does not stop at data bytes (capstone skipdata), so a whole code
# section can be dumped once and searched with grep/awk.
# Usage: python -I draw_lindis.py EXE VA_LO VA_HI OUTFILE      (VAs in hex)
# Output lines: "<va 8 hex>  <bytes hex>  <mnemonic> <operands>"
import sys, pefile, capstone
pe = pefile.PE(sys.argv[1], fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
off = pe.get_offset_from_rva(lo - ib)
data = bytes(pe.__data__[off:off + (hi - lo)])
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.skipdata = True
with open(sys.argv[4], 'w') as f:
    for i in md.disasm(data, lo):
        f.write('%08x  %-20s %s %s\n' % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
