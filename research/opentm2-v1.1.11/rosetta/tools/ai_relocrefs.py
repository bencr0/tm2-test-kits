# List the places that hold an address inside [LO, HI), found through the PE base relocations (HIGHLOW).
# Static and read-only: it never runs the exe. Every absolute address the linker stored (an instruction
# operand or a pointer in data) has a relocation, so this is an exact index of the references to a global.
#
# Usage: python -I ai_relocrefs.py EXE LO [HI]
#
# For a site in a code section it also prints the instruction that contains the stored address, taken
# from a linear disassembly of that section (x86 decoding resynchronises quickly, so this is reliable in
# compiled code; check any doubtful line with dis.py).
import bisect
import struct
import sys

import capstone
import pefile

if len(sys.argv) < 3:
    sys.exit('usage: ai_relocrefs.py EXE LO [HI]')
pe = pefile.PE(sys.argv[1], fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])
IB = pe.OPTIONAL_HEADER.ImageBase
blob = pe.__data__
lo = int(sys.argv[2], 16)
hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else lo + 1
code = [s for s in pe.sections if s.Characteristics & 0x20000000 and s.SizeOfRawData]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.skipdata = True
linear = {}   # section name -> (starts, instructions)


def section_of(va):
    for s in code:
        if IB + s.VirtualAddress <= va < IB + s.VirtualAddress + s.SizeOfRawData:
            return s
    return None


def insn_containing(site):
    s = section_of(site)
    if s is None:
        return None
    if s.Name not in linear:
        ins = [(i.address, i.size, '%s %s' % (i.mnemonic, i.op_str))
               for i in md.disasm(bytes(s.get_data()), IB + s.VirtualAddress)]
        linear[s.Name] = ([a for a, _, _ in ins], ins)
    starts, ins = linear[s.Name]
    k = bisect.bisect_right(starts, site) - 1
    if k >= 0 and ins[k][0] <= site and site + 4 <= ins[k][0] + ins[k][1]:
        return ins[k]
    return None


sites = {}
for blk in getattr(pe, 'DIRECTORY_ENTRY_BASERELOC', []):
    for e in blk.entries:
        if e.type == 3:                                  # IMAGE_REL_BASED_HIGHLOW
            sites[IB + e.rva] = struct.unpack_from('<I', blob, pe.get_offset_from_rva(e.rva))[0]
print('%d HIGHLOW relocations' % len(sites))
for s in sorted(sites):
    v = sites[s]
    if not (lo <= v < hi):
        continue
    if section_of(s) is not None:
        i = insn_containing(s)
        print('%08x -> %08x  %s' % (s, v, ('%08x: %s' % (i[0], i[2])) if i else '(inside code, no instruction)'))
    else:
        print('%08x -> %08x  (data)' % (s, v))
