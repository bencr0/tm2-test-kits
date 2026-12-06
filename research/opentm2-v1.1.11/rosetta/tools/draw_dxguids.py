# Find DirectDraw/Direct3D (DirectX 5) interface IDs in a PE file and the code that
# references them (a 4-byte immediate equal to the GUID's VA in an executable section).
# Static; never runs the target. Sections with no file data (.bss) are skipped.
# Usage: python -I draw_dxguids.py EXE
import sys, uuid, struct, pefile
pe = pefile.PE(sys.argv[1], fast_load=True)
data = bytes(pe.__data__)
ib = pe.OPTIONAL_HEADER.ImageBase
G = {
    'IID_IDirectDraw': '6C14DB80-A733-11CE-A521-0020AF0BE560',
    'IID_IDirectDraw2': 'B3A6F3E0-2B43-11CF-A2DE-00AA00B93356',
    'IID_IDirectDrawSurface': '6C14DB81-A733-11CE-A521-0020AF0BE560',
    'IID_IDirectDrawSurface2': '57805885-6EEC-11CF-9441-A82303C10E27',
    'IID_IDirectDrawSurface3': 'DA044E00-69B2-11D0-A1D5-00AA00B8DFBB',
    'IID_IDirectDrawPalette': '6C14DB84-A733-11CE-A521-0020AF0BE560',
    'IID_IDirectDrawClipper': '6C14DB85-A733-11CE-A521-0020AF0BE560',
    'IID_IDirect3D': '3BBA0080-2421-11CF-A31A-00AA00B93356',
    'IID_IDirect3D2': '6AAE1EC1-662A-11D0-889D-00AA00BBB76A',
    'IID_IDirect3DRampDevice': 'F2086B20-259F-11CF-A31A-00AA00B93356',
    'IID_IDirect3DRGBDevice': 'A4665C60-2673-11CF-A31A-00AA00B93356',
    'IID_IDirect3DHALDevice': '84E63DE0-46AA-11CF-816F-0000C020156E',
    'IID_IDirect3DMMXDevice': '881949A1-D6F3-11D0-89AB-00A0C9054129',
    'IID_IDirect3DTexture': '2CDCD9E0-25A0-11CF-A31A-00AA00B93356',
    'IID_IDirect3DTexture2': '93281502-8CF8-11D0-89AB-00A0C9054129',
    'IID_IDirect3DDevice': '64108800-957D-11D0-89AB-00A0C9054129',
    'IID_IDirect3DDevice2': '93281501-8CF8-11D0-89AB-00A0C9054129',
}
secs = [s for s in pe.sections if s.PointerToRawData and s.SizeOfRawData]
def off2va(o):
    for s in secs:
        if s.PointerToRawData <= o < s.PointerToRawData + s.SizeOfRawData:
            return ib + s.VirtualAddress + o - s.PointerToRawData
    return None
code = [s for s in secs if s.Characteristics & 0x20000000]  # IMAGE_SCN_MEM_EXECUTE
def code_refs(va):
    pat, out = struct.pack('<I', va), []
    for s in code:
        a, b = s.PointerToRawData, s.PointerToRawData + s.SizeOfRawData
        i = data.find(pat, a, b)
        while i >= 0:
            out.append(off2va(i))
            i = data.find(pat, i + 1, b)
    return out
for name, g in G.items():
    b = uuid.UUID(g).bytes_le
    i = data.find(b)
    hits = []
    while i >= 0:
        hits.append(i)
        i = data.find(b, i + 1)
    if not hits:
        print('%-26s -' % name)
        continue
    for h in hits:
        va = off2va(h)
        refs = code_refs(va) if va else []
        print('%-26s file 0x%x  va %s  code refs (immediate ends 1-6 bytes before): %s' % (
            name, h, ('0x%08x' % va) if va else '?', ' '.join('0x%08x' % r for r in refs) or '-'))
