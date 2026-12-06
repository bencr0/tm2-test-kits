# List COM vtable calls "call dword ptr [reg + OFF]" in a VA range with the values pushed
# just before each call (static; never runs the target). Direct3D methods take
# (this, arg1, arg2, ...): the last push is "this", the one before it arg1, and so on.
# Usage: python -I draw_vtcalls.py EXE VA_LO VA_HI [OFF_HEX ...]
#   e.g. OFF 5c = IDirect3DDevice2::SetRenderState (arg1 = state id, arg2 = value),
#        74 = DrawPrimitive, 28 = BeginScene, 2c = EndScene, 18 = IDirectDraw::CreateSurface
import sys, re, pefile, capstone
RS = {1: 'TEXTUREHANDLE', 2: 'ANTIALIAS', 3: 'TEXTUREADDRESS', 4: 'TEXTUREPERSPECTIVE', 5: 'WRAPU',
      6: 'WRAPV', 7: 'ZENABLE', 8: 'FILLMODE', 9: 'SHADEMODE', 10: 'LINEPATTERN', 11: 'MONOENABLE',
      12: 'ROP2', 13: 'PLANEMASK', 14: 'ZWRITEENABLE', 15: 'ALPHATESTENABLE', 16: 'LASTPIXEL',
      17: 'TEXTUREMAG', 18: 'TEXTUREMIN', 19: 'SRCBLEND', 20: 'DESTBLEND', 21: 'TEXTUREMAPBLEND',
      22: 'CULLMODE', 23: 'ZFUNC', 24: 'ALPHAREF', 25: 'ALPHAFUNC', 26: 'DITHERENABLE',
      27: 'BLENDENABLE', 28: 'FOGENABLE', 29: 'SPECULARENABLE', 30: 'ZVISIBLE', 31: 'SUBPIXEL',
      32: 'SUBPIXELX', 33: 'STIPPLEDALPHA', 34: 'FOGCOLOR', 35: 'FOGTABLEMODE', 36: 'FOGTABLESTART',
      37: 'FOGTABLEEND', 38: 'FOGTABLEDENSITY', 39: 'STIPPLEENABLE', 40: 'EDGEANTIALIAS',
      41: 'COLORKEYENABLE', 42: 'BORDERCOLOR', 43: 'TEXTUREADDRESSU', 44: 'TEXTUREADDRESSV',
      45: 'MIPMAPLODBIAS', 46: 'ZBIAS', 47: 'RANGEFOGENABLE', 48: 'ANISOTROPY'}
pe = pefile.PE(sys.argv[1], fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
want = set(int(x, 16) for x in sys.argv[4:])
off = pe.get_offset_from_rva(lo - ib)
data = bytes(pe.__data__[off:off + (hi - lo)])
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.skipdata = True
recent = []
pat = re.compile(r'^dword ptr \[e[a-z]{2} \+ (0x[0-9a-f]+)\]$')
for i in md.disasm(data, lo):
    if i.mnemonic == 'push':
        recent.append(i.op_str)
        recent = recent[-6:]
    elif i.mnemonic == 'call':
        m = pat.match(i.op_str)
        if m and (not want or int(m.group(1), 16) in want):
            args = list(reversed(recent))[1:4]   # arg1, arg2, arg3 (after "this")
            note = ''
            if int(m.group(1), 16) == 0x5c and args and re.match(r'^(0x[0-9a-f]+|\d+)$', args[0]):
                note = '  ; ' + RS.get(int(args[0], 0), '?')
            print('%08x  call [.. + %s]  args: %s%s' % (i.address, m.group(1), ', '.join(args), note))
        recent = []
    elif i.mnemonic in ('ret', 'jmp'):
        recent = []
