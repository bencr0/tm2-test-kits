# List the exe's base-relocation entries in an address window, with the dword each one holds now.
# Static read only: never runs or writes the exe.
# Use it on a patched site: a relocation entry marks where the ORIGINAL code had an absolute address operand.
# If that position now sits inside a hook's call/jmp displacement, or in nops, the original instruction was
# overwritten; the entry's offset inside the patched bytes tells you which instruction form fits.
# Usage: python -I cars_relocs.py EXE LO [HI]      (hex VAs; HI defaults to LO + 0x10)
import sys, struct, pefile
pe = pefile.PE(sys.argv[1], fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])
lo = int(sys.argv[2], 16)
hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else lo + 0x10

def raw(va, n):
    return bytes(pe.__data__[pe.get_offset_from_rva(va - IB):][:n])

def section_of(v):
    for s in pe.sections:
        a = IB + s.VirtualAddress
        if a <= v < a + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.Name.rstrip(b'\0').decode()
    return None

hits = sorted(IB + e.rva for b in getattr(pe, 'DIRECTORY_ENTRY_BASERELOC', []) for e in b.entries
              if e.type and lo <= IB + e.rva <= hi)
if not hits:
    print('no relocation entries in %08x..%08x' % (lo, hi))
for va in hits:
    val = struct.unpack_from('<I', raw(va, 4))[0]
    note = None
    for p in range(va - 4, va):  # is this position now inside a call/jmp rel32?
        op = raw(p, 1)[0]
        if op in (0xE8, 0xE9) and p + 1 <= va <= p + 4:
            rel = struct.unpack_from('<i', raw(p + 1, 4))[0]
            tgt = (p + 5 + rel) & 0xFFFFFFFF
            if section_of(tgt):
                note = 'inside a %s at %08x to %08x (%s): original operand overwritten' % (
                    'call' if op == 0xE8 else 'jmp', p, tgt, section_of(tgt))
                break
    if note is None:
        if raw(va, 4) == b'\x90' * 4 or b'\x90\x90' in raw(va, 4):
            note = 'nops now: original operand overwritten'
        elif section_of(val):
            note = 'points into %s (looks intact)' % section_of(val)
        else:
            note = 'not an image address now: original operand overwritten'
    print('%08x  holds %08x  %s' % (va, val, note))
