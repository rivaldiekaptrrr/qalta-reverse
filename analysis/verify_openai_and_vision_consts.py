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

def get_func(i):
    w0, w1, w2 = struct.unpack_from('<3I', data, fh_start + i*12)
    is_ov = bool(w2 & 0x20000000)
    if is_ov:
        ov_off = w0 & 0x1FFFFFF
        o = struct.unpack_from('<9I', data, ov_off)
        return (o[0], o[3], o[4], o[1])
    else:
        return (w0 & 0x1FFFFFF, w1 & 0x3FFF, (w1 >> 15) & 0x1FFFF, w0 >> 25)

def inspect_func(fid):
    off, sz, fn, p = get_func(fid)
    b = data[off:off+sz]
    print(f'\n=== func[{fid}] {get_str(fn)} (sz={sz}, p={p}) ===')
    for j in range(len(b) - 2):
        op = b[j]
        if op == 0x90 and j+4 <= len(b) and b[j+1] < 64:
            s = get_str(struct.unpack_from('<H', b, j+2)[0])
            if all(32 <= ord(c) < 127 for c in s): print(f'  STR16@{j}: r{b[j+1]} = {s!r}')
        elif op == 0x91 and j+6 <= len(b) and b[j+1] < 64:
            sid = struct.unpack_from('<I', b, j+2)[0]
            if sid < stringCount:
                s = get_str(sid)
                if all(32 <= ord(c) < 127 for c in s): print(f'  STR32@{j}: r{b[j+1]} = {s!r}')
        elif op in (0x45, 0x4b, 0x4d, 0x4f, 0x51, 0x53) and j+6 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(struct.unpack_from('<H', b, j+4)[0])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): print(f'  ID16(0x{op:02x})@{j}: .{s}')
        elif op in (0x44, 0x4a, 0x4c, 0x4e, 0x50, 0x52) and j+5 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(b[j+4])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): print(f'  ID8(0x{op:02x})@{j}: .{s}')
        elif op == 0x8b and j+3 <= len(b) and b[j+1] < 64:
            print(f'  U8@{j}: r{b[j+1]} = {b[j+2]}')
        elif op == 0x8c and j+6 <= len(b) and b[j+1] < 64:
            val = struct.unpack_from('<i', b, j+2)[0]
            print(f'  I32@{j}: r{b[j+1]} = {val}')
        elif op == 0x8d and j+10 <= len(b) and b[j+1] < 64:
            val = struct.unpack_from('<d', b, j+2)[0]
            if str(val) != 'nan': print(f'  DBL@{j}: r{b[j+1]} = {val}')

for fid in [3890, 4281, 61588, 61589, 61591]:
    inspect_func(fid)

# Also check what obj_key_buf / obj_val_buf offsets are in func[55044] @2171 & @2181 & func[57442] @180 & func[61955] @448
# Wait: in func[61590] @177: ID16(0x4d) -> look at raw hex of func[61590] around 140..270!
off61590, sz61590, _, _ = get_func(61590)
print('\nfunc[61590] hex 130..270:', data[off61590+130:off61590+270].hex(' '))

# Search obj_key_buf for 'Authorization' or 'body' or 'headers' or 'image' + 'mode'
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
            elif t == 3: vals.append(struct.unpack_from('<d', data, p)[0]); p += 8
            elif t == 4: vals.append(get_str(struct.unpack_from('<I', data, p)[0])); p += 4
            elif t == 5: vals.append(get_str(struct.unpack_from('<H', data, p)[0])); p += 2
            elif t == 6: vals.append(get_str(data[p])); p += 1
            elif t == 7: vals.append(struct.unpack_from('<i', data, p)[0]); p += 4
        chunks.append((start_off, vals))
    return chunks

print('\n=== obj_key_buf entries with body/headers/Authorization/audio/image/mode/accounts ===')
for off, vals in decode_all_slp(obj_key_buf, objKeyBufferSize):
    j = ', '.join(str(v) for v in vals)
    if any(k in j.lower() for k in ['authorization', 'body', 'image', 'audio', 'accounts', 'categories', 'maxside', 'compress', 'pages', 'scale']):
        if len(j) < 250 and not any(b in j.lower() for b in ['sentry', 'stripe', 'rcb', 'revenuecat', 'skia', 'reanimated', 'dynamodb']):
            print(f'  key@{off}: [{j}]')

# Also check obj_val_buf ALL entries! (only 8 KB!)
print('\n=== obj_val_buf entries matching numbers/strings ===')
for off, vals in decode_all_slp(obj_val_buf, objValueBufferSize):
    j = ', '.join(str(v) for v in vals)
    if any(isinstance(v, (int, float)) and (100 <= v <= 10000000 or 0.1 <= v <= 0.99) for v in vals) or 'jpeg' in j.lower() or 'openai' in j.lower() or 'bearer' in j.lower():
        if len(j) < 200:
            print(f'  val@{off}: [{j}]')
