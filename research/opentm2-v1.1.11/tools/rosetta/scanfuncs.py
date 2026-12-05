# Find functions shaped like 'push edx; mov word ptr [eax+0x5c], imm' (per-car stats setters) and dump their key fields.
import sys, pefile, capstone, re
from capstone.x86 import X86_OP_IMM, X86_OP_MEM
pe = pefile.PE(sys.argv[1], fast_load=True); IB = pe.OPTIONAL_HEADER.ImageBase
text = [s for s in pe.sections if s.Name.startswith(b'BEGTEXT')][0]
data = bytes(text.get_data()); base = IB + text.VirtualAddress
pat = re.compile(rb'\x52\x66\xc7\x40\x5c', re.S)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); md.detail = True
KEY = {0x52:'spd',0x3a:'armor',0x48:'track',0x7a:'mass',0x5c:'brk',0x56:'slide',0xa8:'acc',0x7c:'hunt',0x80:'atk',0x24:'pat'}
for m in pat.finditer(data):
    va = base + m.start(); w = {}
    for i in md.disasm(data[m.start():m.start()+0x200], va):
        if i.mnemonic == 'ret': break
        if i.mnemonic == 'mov' and i.operands[0].type == X86_OP_MEM and i.operands[1].type == X86_OP_IMM:
            d = i.operands[0].mem.disp; v = i.operands[1].imm
            if i.operands[0].size == 2 and v & 0x8000: v -= 0x10000
            w.setdefault(d, v)
    print('%08x ' % va + ' '.join('%s=%s' % (KEY[k], w.get(k)) for k in KEY))
