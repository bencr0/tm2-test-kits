"""Linear disassembly of one code section into a text listing (static: never runs the exe, never writes to it).

Usage: python -I weap_lindis.py EXE OUT [SECTION]

SECTION is a section name such as BEGTEXT. Without it, the first executable section is used.
Each output line is 'address mnemonic operands', with the address as 8 hex digits.
Data inside the code (jump tables, padding) comes out as garbage or '.byte' lines. Check odd spots with dis.py.
The listing is the input of weap_around.py, weap_funcof.py, weap_casepush.py and weap_immscan.py.
"""
import sys

import capstone
import pefile


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    pe = pefile.PE(sys.argv[1], fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    want = sys.argv[3].encode() if len(sys.argv) > 3 else None
    sec = None
    for s in pe.sections:
        name = s.Name.rstrip(b'\0')
        if (want is not None and name == want) or (want is None and s.Characteristics & 0x20000000):
            sec = s
            break
    if sec is None:
        sys.exit('section not found')
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.skipdata = True
    n = 0
    with open(sys.argv[2], 'w') as f:
        for ins in md.disasm(bytes(sec.get_data()), base + sec.VirtualAddress):
            f.write(('%08x %s %s' % (ins.address, ins.mnemonic, ins.op_str)).rstrip() + '\n')
            n += 1
    print('%s: %d lines from %s at %08x' % (sys.argv[2], n, sec.Name.rstrip(b'\0').decode(), base + sec.VirtualAddress))


if __name__ == '__main__':
    main()
