import struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize, bigIntCount, bigIntStorageSize, regExpCount, regExpStorageSize, arrayBufferSize, objKeyBufferSize, objValueBufferSize = struct.unpack_from('<15I', data, 32)
def align4(x): return (x + 3) & ~3
fh_start = 128
se_start = fh_start + functionCount*12 + stringKindCount*4 + identifierCount*4
ov_start = se_start + stringCount*4
storage_start = ov_start + overflowStringCount*8
pos = align4(storage_start + stringStorageSize)
bigint_storage = align4(pos + bigIntCount*8)
regexp_table = align4(bigint_storage + bigIntStorageSize)
regexp_storage = align4(regexp_table + regExpCount*8)
array_buf = align4(regexp_storage + regExpStorageSize)
obj_key_buf = align4(array_buf + arrayBufferSize)
obj_val_buf = align4(obj_key_buf + objKeyBufferSize)

def get_str(sid):
    if sid >= stringCount: return ''
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF: off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    return data[storage_start + off : storage_start + off + (ln*2 if u16 else ln)].decode('utf-16-le' if u16 else 'ascii', errors='ignore')

def decode_all_slp(buf_start, buf_len):
    p = buf_start; end = buf_start + buf_len; chunks = []
    while p < end:
        start_off = p - buf_start; tag = data[p]; p += 1
        t = (tag >> 4) & 0x7
        if tag & 0x80:
            if p >= end: break
            ln = ((tag & 0xF) << 8) | data[p]; p += 1
        else: ln = tag & 0xF
        vals = []
        for _ in range(ln):
            if t == 0: vals.append(None)
            elif t == 1: vals.append(True)
            elif t == 2: vals.append(False)
            elif t == 3:
                if p+8 > end: break
                vals.append(struct.unpack_from('<d', data, p)[0]); p += 8
            elif t == 4:
                if p+4 > end: break
                vals.append(get_str(struct.unpack_from('<I', data, p)[0])); p += 4
            elif t == 5:
                if p+2 > end: break
                vals.append(get_str(struct.unpack_from('<H', data, p)[0])); p += 2
            elif t == 6:
                if p+1 > end: break
                vals.append(get_str(data[p])); p += 1
            elif t == 7:
                if p+4 > end: break
                vals.append(struct.unpack_from('<i', data, p)[0]); p += 4
        chunks.append((start_off, vals))
    return chunks

# Print obj_key_buf entries around 8500..9500 (where [body, headers, signal] and [audio, languages] and [base64, compress, format] live!)
print('=== obj_key_buf 8450..9600 ===')
for off, vals in decode_all_slp(obj_key_buf, objKeyBufferSize):
    if 8400 <= off <= 9800:
        print(f'  key@{off}: {vals}')

# Also search obj_key_buf for 'prompt' or 'today' or 'dateFormat' or 'debtAccounts' or 'maxPages'
print('\n=== obj_key_buf matching prompt/today/weekday/debtAccounts/maxPages ===')
for off, vals in decode_all_slp(obj_key_buf, objKeyBufferSize):
    j = ', '.join(str(v) for v in vals)
    if any(k in j.lower() for k in ['prompt', 'today', 'weekday', 'dateformat', 'debtaccounts', 'maxpages', 'dpi', 'quality', 'maxwidth']):
        if len(j) < 250:
            print(f'  key@{off}: [{j}]')

# Print ALL obj_val_buf chunks after offset 6000 (matching keys 8400..9800)
print('\n=== obj_val_buf chunks 5500..8098 ===')
for off, vals in decode_all_slp(obj_val_buf, objValueBufferSize):
    if off >= 5500:
        print(f'  val@{off}: {vals}')

# Also search which module initializes 'Prepared image exceeds maximum payload size' / prepareImageForVision!
# Remember func[5987] was index.ts of share/scan? Wait: what are func[5980..6010] and func[61950..61965]?
def get_func(i):
    w0, w1, w2 = struct.unpack_from('<3I', data, fh_start + i*12)
    is_ov = bool(w2 & 0x20000000)
    if is_ov:
        ov_off = w0 & 0x1FFFFFF
        o = struct.unpack_from('<9I', data, ov_off)
        return (o[0], o[3], o[4], o[1])
    else:
        return (w0 & 0x1FFFFFF, w1 & 0x3FFF, (w1 >> 15) & 0x1FFFF, w0 >> 25)

# Find what function contains NewObjectWithBuffer or constants near 1536/1600/2048/0.7/0.8/2000000/4000000
print('\n=== Searching module init funcs near 5987 (5970..6010) and 5228 (5225..5245) ===')
for fid in list(range(5975, 6005)) + list(range(5225, 5245)):
    off, sz, fn, p = get_func(fid)
    b = data[off:off+sz]
    if sz > 30:
        u8s = [b[j+2] for j in range(len(b)-3) if b[j]==0x8b and b[j+1]<64]
        i32s = [struct.unpack_from('<i', b, j+2)[0] for j in range(len(b)-6) if b[j]==0x8c and b[j+1]<64]
        dbls = [struct.unpack_from('<d', b, j+2)[0] for j in range(len(b)-10) if b[j]==0x8d and b[j+1]<64]
        strs = [get_str(struct.unpack_from('<H', b, j+2)[0]) for j in range(len(b)-4) if b[j]==0x90 and b[j+1]<64]
        strs = [s for s in strs if 2 <= len(s) <= 45 and all(32 <= ord(c) < 127 for c in s)]
        if any(k in str(strs).lower() for k in ['scan', 'vision', 'receipt', 'share', 'pdf', 'bank', 'image', 'max', 'limit', 'openai', 'generate']):
            print(f'  func[{fid}] sz={sz} strs={strs[:15]} i32={i32s[:10]} u8={u8s[:10]} dbl={[round(x,3) for x in dbls if 0.01<abs(x)<1e6][:10]}')
