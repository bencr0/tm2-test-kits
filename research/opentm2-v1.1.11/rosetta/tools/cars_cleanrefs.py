# Map the referenced addresses of a data range from the exe's base relocations, skipping relocation entries that a
# patch has overwritten, and print the unreferenced gaps between them.
# Static read only: never runs or writes the exe.
# Why: in a patched exe the .reloc table still lists the ORIGINAL absolute operands. Where a hook's call/jmp (or nops)
# now covers such a position, the dword there is a jump displacement, not an address, and a plain scan reports it as a
# reference (e.g. a call from 0x47xxxx into 0xE1xxxx holds about 0x0099xxxx). This script drops those entries and
# lists them separately, so a gap shows the true extent of an array (for example a buffer only one routine addresses).
# Usage: python -I cars_cleanrefs.py EXE LO HI [MINGAP] [--hooks LO2]
#   LO, HI: the data range (hex). MINGAP: smallest gap to print (default 0x10).
#   --hooks LO2: a call/jmp counts as a hook if its target is at or above LO2 (hex, default e10000, the mod's sections).
import sys, struct, pefile
args = [a for a in sys.argv[1:]]
hook_lo = 0xE10000
if '--hooks' in args:
    i = args.index('--hooks'); hook_lo = int(args[i + 1], 16); del args[i:i + 2]
exe, lo, hi = args[0], int(args[1], 16), int(args[2], 16)
mingap = int(args[3], 0) if len(args) > 3 else 0x10
pe = pefile.PE(exe, fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])
img_end = IB + pe.OPTIONAL_HEADER.SizeOfImage

def raw(va, n):
    try:
        return bytes(pe.__data__[pe.get_offset_from_rva(va - IB):][:n])
    except Exception:
        return b''

def overwritten(va):
    """True if the relocated dword at va now sits inside a hook's call/jmp rel32 or in nops."""
    for p in range(va - 4, va):
        b = raw(p, 5)
        if len(b) == 5 and b[0] in (0xE8, 0xE9):
            tgt = (p + 5 + struct.unpack_from('<i', b, 1)[0]) & 0xFFFFFFFF
            if hook_lo <= tgt < img_end:
                return True
    return b'\x90\x90' in raw(va, 4)

refs, dropped = {}, []
for blk in getattr(pe, 'DIRECTORY_ENTRY_BASERELOC', []):
    for e in blk.entries:
        if not e.type:
            continue
        va = IB + e.rva
        d = raw(va, 4)
        if len(d) < 4:
            continue
        v = struct.unpack('<I', d)[0]
        if not (lo <= v < hi):
            continue
        if overwritten(va):
            dropped.append((va, v))
        else:
            refs.setdefault(v, []).append(va)
vals = sorted(refs)
for a, b in zip(vals, vals[1:]):
    if b - a >= mingap:
        print('gap %08x..%08x (%d bytes, 0x%x)' % (a, b, b - a, b - a))
print('referenced: ' + ' '.join('%x:%d' % (v, len(refs[v])) for v in vals))
if dropped:
    print('dropped (relocation position now inside a hook or nops; the stored value is not an address):')
    print('  ' + ' '.join('%08x->%08x' % x for x in sorted(dropped)))
