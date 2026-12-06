# List the relocated operands of the original code and data that a patch rewrote IN PLACE to point into the patch's
# own sections. Static read only: never runs or writes the exe.
# Why: the .reloc table still lists every absolute operand of the original exe. Most still hold their stock value.
# A hook's call/jmp (or nops) covers some positions (cars_relocs.py, cars_cleanrefs.py show those). The rest that now
# point at or above the patch threshold were rewritten in place, e.g. `mov esi, 0xe2110c`: an array the patch moved
# into its own section. Their stock values are not in the file any more, so a gap scan of the stock data cannot see
# them, and a stock exe is needed to tell where each one pointed before.
# Usage: python -I cars_inplace.py EXE [--mod LO] [--to LO2-HI2] [--list N]
#   --mod LO: the patch's sections start at LO (hex, default e10000); sites below LO are "original".
#   --to LO2-HI2: only count targets in [LO2, HI2) (hex), e.g. e20000-12a0000 for one section.
#   --list N: print up to N sites per target section (default 10; 0 = counts only; -1 = all), with the instruction.
import sys, bisect, struct, collections, pefile, capstone
args = sys.argv[1:]

def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default

mod_lo = int(opt('--mod', 'e10000'), 16)
to = opt('--to', None)
nlist = int(opt('--list', '10'), 0)
pe = pefile.PE(args[0], fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])
secs = [(s.Name.rstrip(b'\0').decode(), IB + s.VirtualAddress, IB + s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData), s)
        for s in pe.sections]
to_lo, to_hi = (int(x, 16) for x in to.split('-')) if to else (mod_lo, 1 << 32)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def sec(v):
    for n, a, b, s in secs:
        if a <= v < b:
            return n, s
    return None, None

def raw(va, n):
    # file bytes only; a section with PointerToRawData 0 (Watcom .bss) has none
    name, s = sec(va)
    if s is None or not s.PointerToRawData or va - IB - s.VirtualAddress >= s.SizeOfRawData:
        return b''
    off = s.PointerToRawData + va - IB - s.VirtualAddress
    return bytes(pe.__data__[off:off + n])

def covered(va):
    for p in range(va - 4, va):
        b = raw(p, 5)
        if len(b) == 5 and b[0] in (0xE8, 0xE9):
            t = (p + 5 + struct.unpack_from('<i', b, 1)[0]) & 0xFFFFFFFF
            if t >= mod_lo and sec(t)[0]:
                return True
    return b'\x90\x90' in raw(va, 4)

md.skipdata = True
linear = {}  # section name -> (sorted starts, instructions), built on first use

def insn(va):
    # the instruction holding the operand, from a linear disassembly of its code section (x86 decoding resyncs
    # quickly in compiled code; pointer tables inside code show as '?' or as junk: check doubtful lines with dis.py)
    name, s = sec(va)
    if name not in linear:
        lo = IB + s.VirtualAddress
        ins = [(i.address, i.size, '%s %s' % (i.mnemonic, i.op_str)) for i in md.disasm(raw(lo, s.SizeOfRawData), lo)]
        linear[name] = ([a for a, _, _ in ins], ins)
    starts, ins = linear[name]
    k = bisect.bisect_right(starts, va) - 1
    if k >= 0:
        a, size, txt = ins[k]
        if a < va and va + 4 <= a + size and not txt.startswith('.byte'):
            return txt
    return '?'

count, sites, hooked = collections.Counter(), collections.defaultdict(list), 0
for blk in getattr(pe, 'DIRECTORY_ENTRY_BASERELOC', []):
    for e in blk.entries:
        if not e.type:
            continue
        va = IB + e.rva
        if va >= mod_lo:
            continue
        d = raw(va, 4)
        if len(d) < 4:
            continue
        if covered(va):
            hooked += 1
            continue
        v = struct.unpack('<I', d)[0]
        tname = sec(v)[0]
        if tname and to_lo <= v < to_hi and v >= mod_lo:
            key = (sec(va)[0], tname)
            count[key] += 1
            sites[tname].append((va, v))
print('relocation positions covered by a hook call/jmp or nops (skipped): %d' % hooked)
for (sname, tname), n in sorted(count.items()):
    print('%-8s -> %-9s %d' % (sname, tname, n))
print('total patched in place: %d' % sum(count.values()))
if nlist:
    for tname, lst in sorted(sites.items()):
        print('-- into %s:' % tname)
        for va, v in sorted(lst)[:None if nlist < 0 else nlist]:
            print('  %08x holds %08x  %s' % (va, v, insn(va) if sec(va)[1].Characteristics & 0x20000000 else '(data)'))
