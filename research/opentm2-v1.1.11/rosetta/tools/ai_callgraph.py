# Recursive-descent call graph from root functions in a PE file. Static and read-only: it never runs the exe.
#
# Usage: python -I ai_callgraph.py EXE ROOT_VA [ROOT_VA ...] [--gated WRAP=ORIG,...] [--depth N]
#
# From each root it follows direct call/jmp/jcc targets and jump tables of the form jmp [reg*4 + table]
# (table entries are read while they point back into the function). A jmp that leaves start..start+0x8000
# is treated as a tail call to another function. It prints every function reached, with its depth.
# For each --gated WRAP=ORIG pair (a hook that wraps function ORIG), it also lists the direct calls to ORIG
# in the reached code that do not go through WRAP: the calls a flag in WRAP cannot stop.
import sys, struct
import pefile, capstone
from capstone.x86 import X86_OP_IMM, X86_OP_MEM

args = sys.argv[1:]
if not args:
    sys.exit(__doc__ or 'usage: ai_callgraph.py EXE ROOT_VA [ROOT_VA ...] [--gated WRAP=ORIG,...] [--depth N]')
exe = args.pop(0)
gated = {}
maxdepth = 99
roots = []
while args:
    a = args.pop(0)
    if a == '--gated':
        for p in args.pop(0).split(','):
            w, o = p.split('=')
            gated[int(o, 16)] = int(w, 16)
    elif a == '--depth':
        maxdepth = int(args.pop(0))
    else:
        roots.append(int(a, 16))

pe = pefile.PE(exe, fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
blob = pe.__data__
code = [(IB + s.VirtualAddress, IB + s.VirtualAddress + max(s.SizeOfRawData, s.Misc_VirtualSize))
        for s in pe.sections if s.Characteristics & 0x20000000 and s.SizeOfRawData]


def incode(v):
    return any(lo <= v < hi for lo, hi in code)


def read(va, n):
    off = pe.get_offset_from_rva(va - IB)
    return bytes(blob[off:off + n])


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True


def walk(start):
    """Return the call sites [(site, target)] of the function at start."""
    seen = set()
    todo = [start]
    calls = []
    while todo:
        va = todo.pop()
        while va not in seen and incode(va):
            try:
                i = next(md.disasm(read(va, 16), va))
            except StopIteration:
                break
            seen.add(va)
            m = i.mnemonic
            if m == 'call':
                op = i.operands[0]
                if op.type == X86_OP_IMM:
                    calls.append((i.address, op.imm))
            elif m == 'jmp':
                op = i.operands[0]
                if op.type == X86_OP_IMM:
                    t = op.imm
                    if t < start or t > start + 0x8000:   # tail jump to another function
                        calls.append((i.address, t))
                        break
                    va = t
                    continue
                if op.type == X86_OP_MEM and op.mem.index and op.mem.scale == 4 and op.mem.disp:
                    for k in range(64):                   # jump table
                        try:
                            e = struct.unpack('<I', read(op.mem.disp + 4 * k, 4))[0]
                        except Exception:
                            break
                        if not (start <= e < start + 0x8000):
                            break
                        todo.append(e)
                break
            elif m.startswith('j') and i.operands and i.operands[0].type == X86_OP_IMM:
                todo.append(i.operands[0].imm)
            elif m in ('ret', 'retf', 'iret', 'hlt', 'int3'):
                break
            va = i.address + i.size
    return calls


funcs = {}
depth = {}
order = []
queue = [(r, 0) for r in roots]
while queue:
    f, d = queue.pop(0)
    if f in funcs or d > maxdepth:
        continue
    funcs[f] = walk(f)
    depth[f] = d
    order.append(f)
    for site, t in funcs[f]:
        queue.append((t, d + 1))

for f in order:
    print('%08x depth %d, %d calls' % (f, depth[f], len(funcs[f])))
for orig, wrap in gated.items():
    direct = [(f, s) for f in order for s, t in funcs[f] if t == orig and not (wrap <= f < wrap + 0x20)]
    print('ORIG %08x (wrapper %08x): %d direct call(s) from reached code: %s' %
          (orig, wrap, len(direct), ' '.join('%08x(in %08x)' % (s, f) for f, s in direct)))
