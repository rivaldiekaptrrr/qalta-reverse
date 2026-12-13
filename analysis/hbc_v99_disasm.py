import struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
fh_start = 128
se_start = fh_start + functionCount*12 + stringKindCount*4 + identifierCount*4
ov_start = se_start + stringCount*4
storage_start = ov_start + overflowStringCount*8

def get_str(sid):
    if sid >= stringCount: return f'<OOB:{sid}>'
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF:
        off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    raw = data[storage_start + off : storage_start + off + (ln*2 if u16 else ln)]
    return raw.decode('utf-16-le' if u16 else 'ascii', errors='ignore')

def get_func(i):
    w0, w1, w2 = struct.unpack_from('<3I', data, fh_start + i*12)
    is_ov = bool(w2 & 0x20000000)
    if is_ov:
        ov_off = w0 & 0x1FFFFFF
        o = struct.unpack_from('<9I', data, ov_off)
        return (o[0], o[3], o[4], o[1])
    else:
        return (w0 & 0x1FFFFFF, w1 & 0x3FFF, (w1 >> 15) & 0x1FFFF, w0 >> 25)

# Let's inspect what bytes occur in func[34010] (getResizeAction, 122B), func[57442] (prepareImageForVision, 355B),
# func[57443] (tryPrepareImageForVision, 531B), and func[59090] (?anon_0_generate, 4485B)
# Actually let's check our earlier test_opcodes.py on func[34010]:
# 89 01 01 | 89 04 02 | 44 02 01 00 fc | 44 01 01 01 93 | b3 06 02 | b1 19 01 01 03 | b9 0e 24 80 01 05 ...
# Wait: look at:
# b3 06 02 -> JmpEqual? No, 3 bytes! (0xb3 Reg8, Addr8) -> 0xb3 Reg8, offset? Wait: 0xb3 06 02 = 3 bytes (opcode, offset, reg? Wait in Hermes: CondJmp is opcode, Addr8, Reg8!)
# Let's check:
# 0x89: LoadParam (Reg8, UInt8) = 3B
# 0x44: GetByIdShort (Reg8, Reg8, UInt8, UInt8) = 5B
# 0xb3: JmpFalse (Addr8, Reg8) = 3B -> offset=+6, reg=r2! Let's check +6 from 0x10 (16): 16 + 6 = 22 -> lands at 0x01 (`b1 19 01`? No! 16+3=19 -> `b1 19 01`... wait 16+6=22 is `01`!)
# Wait: look at `b3 06 02` (`16+3=19`): +6 from `16` = `22` (`0x16`), which is `01 03 b9 0e`? NO! If `b3` is at `16`, and `b1 19 01 01 03` is at `19..24`:
# Wait: 0xb1 is `JLess`? (`Addr8, Reg8, Reg8` = 4B? No, `b1 19 01 01` = 4B -> lands at `03`? Wait: `03` + `b9 0e`? Let's print hex of full 122B of func[34010] and func[34034]!)
for fid in [34010, 34034, 34036, 34041]:
    off, sz, fn, p = get_func(fid)
    print(f'func[{fid}] {get_str(fn)} (sz={sz}):')
    b = data[off:off+sz]
    for j in range(0, len(b), 32):
        print(f'  {j:03d}:', b[j:j+32].hex(' '))
