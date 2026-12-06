"""List every place that calls an imported function, through its import slot (static; never runs the exe).

Usage: python -I audio_iatcalls.py EXE NAME [NAME ...]

NAME is an imported function name (for example mciSendCommandA) or DLL!NAME (for example WINMM.dll!auxSetVolume);
the match ignores case. For each function the script prints:
  - its import slot (IAT) address;
  - every direct indirect call or jump through that slot: 'call dword ptr [slot]' (FF 15), with or without the CS
    prefix that Watcom emits (2E FF 15), and 'jmp dword ptr [slot]' (FF 25), which is usually an import thunk;
  - every rel32 call or jump (E8 / E9) to such a thunk, in every executable section, so calls that go through a
    thunk are found too.
Slots are found from the import table, so the scan has no false hits from data that only looks like an address.
A slot that a program patches at run time (an IAT hook) is not seen by this static scan.
"""
import struct
import sys

import pefile


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    pe = pefile.PE(sys.argv[1])
    base = pe.OPTIONAL_HEADER.ImageBase
    want = [a.lower() for a in sys.argv[2:]]
    slots = {}
    for entry in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', []):
        dll = entry.dll.decode(errors='replace')
        for imp in entry.imports:
            name = imp.name.decode(errors='replace') if imp.name else 'ord%d' % imp.ordinal
            for w in want:
                if w == name.lower() or w == ('%s!%s' % (dll, name)).lower():
                    slots[imp.address] = '%s!%s' % (dll, name)
    if not slots:
        sys.exit('no such import')
    code = [s for s in pe.sections if s.Characteristics & 0x20000000 and s.SizeOfRawData]
    hits = {a: [] for a in slots}
    thunks = {}
    for s in code:
        data = bytes(s.get_data())
        sbase = base + s.VirtualAddress
        for i in range(len(data) - 6):
            if data[i] == 0xFF and data[i + 1] in (0x15, 0x25):
                slot = struct.unpack_from('<I', data, i + 2)[0]
                if slot in slots:
                    va = sbase + i
                    pre = va - 1 if i > 0 and data[i - 1] == 0x2E else va
                    kind = 'call [slot]' if data[i + 1] == 0x15 else 'jmp [slot] (thunk)'
                    hits[slot].append((pre, kind, s.Name.rstrip(b'\0').decode()))
                    if data[i + 1] == 0x25:
                        thunks[va] = slot
    for s in code:
        data = bytes(s.get_data())
        sbase = base + s.VirtualAddress
        for i in range(len(data) - 5):
            if data[i] in (0xE8, 0xE9):
                tgt = (sbase + i + 5 + struct.unpack_from('<i', data, i + 1)[0]) & 0xFFFFFFFF
                if tgt in thunks:
                    kind = 'call thunk %08x' % tgt if data[i] == 0xE8 else 'jmp thunk %08x' % tgt
                    hits[thunks[tgt]].append((sbase + i, kind, s.Name.rstrip(b'\0').decode()))
    for slot in sorted(slots):
        print('%s  slot %08x  %d site(s)' % (slots[slot], slot, len(hits[slot])))
        for va, kind, sec in sorted(hits[slot]):
            print('    %08x  %-28s %s' % (va, kind, sec))


if __name__ == '__main__':
    main()
