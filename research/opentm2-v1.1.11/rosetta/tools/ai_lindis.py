# Linear disassembly of a PE section or address range to a text file, one "VA mnemonic operands" line per
# instruction. Static and read-only: it never runs the exe. Bytes that do not decode are skipped as data.
#
# Usage: python -I ai_lindis.py EXE SECTION_NAME OUT.txt
#        python -I ai_lindis.py EXE LO HI OUT.txt
#
# Start a range on a known instruction boundary (a function start): linear disassembly from the middle
# of an instruction can stay misaligned for a few instructions.
import sys
import pefile, capstone

if len(sys.argv) not in (4, 5):
    sys.exit('usage: ai_lindis.py EXE SECTION_NAME OUT.txt | ai_lindis.py EXE LO HI OUT.txt')
pe = pefile.PE(sys.argv[1], fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
if len(sys.argv) == 4:
    name = sys.argv[2].encode()
    s = [s for s in pe.sections if s.Name.rstrip(b'\0') == name][0]
    data, base, out = bytes(s.get_data()), IB + s.VirtualAddress, sys.argv[3]
else:
    lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
    off = pe.get_offset_from_rva(lo - IB)
    data, base, out = bytes(pe.__data__[off:off + (hi - lo)]), lo, sys.argv[4]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.skipdata = True
with open(out, 'w') as f:
    for i in md.disasm(data, base):
        f.write('%08x %s %s\n' % (i.address, i.mnemonic, i.op_str))
