import struct, re

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
idx = data.find(b'Arraysr-Cyrl-XK')
ov_start = idx - overflowStringCount * 8
se_start = ov_start - stringCount * 4
id_start = se_start - identifierCount * 4
sk_start = id_start - stringKindCount * 4
fh_start = sk_start - functionCount * 16

print(f'fh_start={fh_start} (header size={fh_start})')

def get_str(sid):
    if sid >= stringCount:
        return f'<invalid:{sid}>'
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF:
        off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    raw = data[idx+off : idx+off+(ln*2 if u16 else ln)]
    return raw.decode('utf-16-le' if u16 else 'ascii', errors='ignore')

# In HBC v99 SmallFuncHeader (16 bytes):
# word0: offset (25 bits) | paramCount (7 bits)
# word1: bytecodeSizeInBytes (15 bits) | functionName (17 bits)
# word2: infoOffset (25 bits) | highestReadCacheIndex (7 bits)
# word3: frameSize (7 bits) | envSize (8 bits) | highestWriteCacheIndex (7 bits) | flags (10 bits)
# Wait: let's check first 10 function headers to verify bitfields!
for i in range(10):
    w0, w1, w2, w3 = struct.unpack_from('<4I', data, fh_start + i*16)
    off = w0 & 0x1FFFFFF
    params = (w0 >> 25) & 0x7F
    bsize = w1 & 0x7FFF
    fname_id = (w1 >> 15) & 0x1FFFF
    print(f'func[{i}] off={off} params={params} size={bsize} fname_id={fname_id} name={get_str(fname_id)!r}')
