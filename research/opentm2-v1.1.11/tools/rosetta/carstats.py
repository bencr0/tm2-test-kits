# Walk the PC exe's car-stats switch for each car type code and collect the stats written (static, read-only).
import sys, pefile, capstone
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_OP_REG
pe = pefile.PE(sys.argv[1], fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
blob = pe.__data__
def read(va, n):
    off = pe.get_offset_from_rva(va - IB); return bytes(blob[off:off+n])
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); md.detail = True
def insn_at(va):
    for i in md.disasm(read(va, 16), va): return i
TAIL = {0x438547}
def walk(t, start=0x438502, limit=400):
    va = start; flags = None; writes = {}; trace = []; steps = 0
    while steps < limit:
        steps += 1
        i = insn_at(va)
        if i is None: trace.append('decode fail %x' % va); break
        m = i.mnemonic
        if m == 'cmp' and i.operands[0].type == X86_OP_REG and i.reg_name(i.operands[0].reg) in ('bx','ax','ebx','eax') and i.operands[1].type == X86_OP_IMM:
            flags = (t, i.operands[1].imm & 0xffff)
        elif m in ('jb','jbe','je','jne','ja','jae','jl','jle','jg','jge') and flags:
            a, b = flags
            take = {'jb': a < b, 'jbe': a <= b, 'je': a == b, 'jne': a != b, 'ja': a > b, 'jae': a >= b,
                    'jl': a < b, 'jle': a <= b, 'jg': a > b, 'jge': a >= b}[m]
            if take: va = i.operands[0].imm; continue
        elif m == 'jmp':
            op = i.operands[0]
            if op.type == X86_OP_IMM:
                tgt = op.imm
                if tgt in TAIL: trace.append('->tail'); break
                va = tgt; continue
            trace.append('indirect jmp at %x: %s' % (i.address, i.op_str)); break
        elif m == 'ret': trace.append('ret'); break
        elif m == 'mov' and len(i.operands) == 2 and i.operands[0].type == X86_OP_MEM and i.operands[1].type == X86_OP_IMM:
            mem = i.operands[0].mem
            if mem.base and i.reg_name(mem.base) in ('ecx','edx') and not mem.index:
                v = i.operands[1].imm; size = i.operands[0].size
                if size == 2 and v & 0x8000: v -= 0x10000
                if size == 4 and v & 0x80000000: v -= 1 << 32
                if size == 1 and v & 0x80: v -= 0x100
                writes.setdefault(mem.disp, (size, v))
        elif m == 'mov' and len(i.operands) == 2 and i.operands[0].type == X86_OP_MEM and i.operands[1].type == X86_OP_REG:
            mem = i.operands[0].mem
            if mem.base and i.reg_name(mem.base) in ('ecx','edx'):
                writes.setdefault(mem.disp, ('reg', i.reg_name(i.operands[1].reg)))
        elif m in ('call',):
            trace.append('call %s at %x' % (i.op_str, i.address))
        va = i.address + i.size
    return writes, trace
names = {}
import json
res = {}
for t in range(0x00, 0x100, 0x10):
    w, tr = walk(t)
    res[t] = (w, tr)
    print('type %#04x: %d fields; %s' % (t, len(w), '; '.join(tr)[:200]))
FIELDS = {0x52:'top_speed',0xAC:'accel',0x5C:'brakes',0x4C:'turning',0x6C:'steering',0x56:'slide',0x3A:'armor',0x7A:'mass',
          0x48:'track',0x4E:'front_axle',0x50:'rear_axle',0x42:'ride_h',0x46:'roof_h',0x3E:'roll',0x7C:'hunt',0x7E:'hunt_hurt',
          0x80:'attack',0x82:'attack_hurt',0x86:'hunt_time',0x88:'attack_time',0x8A:'flee_time',0x8E:'retaliate',0x90:'pass',0x24:'patience'}
print()
hdr = ['type'] + [FIELDS[k] for k in sorted(FIELDS)]
print('\t'.join(hdr))
for t, (w, tr) in res.items():
    row = ['%#04x' % t]
    for k in sorted(FIELDS):
        v = w.get(k)
        row.append('' if v is None else (str(v[1]) if v[0] != 'reg' else v[1]))
    print('\t'.join(row))
json.dump({('%#04x' % t): {('%#x' % k): v for k, v in w.items()} for t, (w, tr) in res.items()}, open(sys.argv[2], 'w'), indent=1)
