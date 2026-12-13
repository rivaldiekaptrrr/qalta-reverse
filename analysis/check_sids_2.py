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
    if ln == 0xFF: off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    return data[storage_start + off : storage_start + off + (ln*2 if u16 else ln)].decode('utf-16-le' if u16 else 'ascii', errors='ignore')

for sid in [0xcb, 0xff, 0xfb, 0x103f3, 0xed, 0x12c, 0x9, 0xa7, 0xc0, 0xda, 0x86, 0x192, 0xa4, 0x04d6, 0x0225, 0x0226, 0x0227, 0x0228, 0x0229]:
    print(f'{hex(sid)} ({sid}): {get_str(sid)!r}')
