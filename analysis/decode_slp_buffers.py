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
    if sid >= stringCount: return f'<OOB:{sid}>'
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF: off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    return data[storage_start + off : storage_start + off + (ln*2 if u16 else ln)].decode('utf-16-le' if u16 else 'ascii', errors='ignore')

def parse_slp(buf_start, offset, count_items=25):
    p = buf_start + offset
    res = []
    while len(res) < count_items and p < len(data):
        tag = data[p]; p += 1
        t = (tag >> 4) & 0x7
        if tag & 0x80:
            ln = ((tag & 0xF) << 8) | data[p]; p += 1
        else:
            ln = tag & 0xF
        for _ in range(ln):
            if t == 0: res.append(None)
            elif t == 1: res.append(True)
            elif t == 2: res.append(False)
            elif t == 3:
                res.append(struct.unpack_from('<d', data, p)[0]); p += 8
            elif t == 4:
                res.append(get_str(struct.unpack_from('<I', data, p)[0])); p += 4
            elif t == 5:
                res.append(get_str(struct.unpack_from('<H', data, p)[0])); p += 2
            elif t == 6:
                res.append(get_str(data[p])); p += 1
            elif t == 7:
                res.append(struct.unpack_from('<i', data, p)[0]); p += 4
    return res

# 1. Check prepareImageForVision (func[57442] @180: 42 08 07 04 00 00 00 -> array_buf or 42=NewArrayWithBuffer? Wait!)
# Check SLP at func[57442] (@180: 0x0407? or 4?) and func[61955] (@448: 0x0409?)
for label, buf, off in [
    ('array_buf @ 0', array_buf, 0),
    ('obj_key_buf @ 0x0d9f', obj_key_buf, 0x0d9f),
    ('array_buf @ 0x66b75', array_buf, 0x66b75),
    ('array_buf @ 0x0407', array_buf, 0x0407),
    ('array_buf @ 4', array_buf, 4),
]:
    print(f'{label}:', parse_slp(buf, off, 12))

# 2. Search ALL NewObjectWithBuffer / obj_key_buf for keys: 'shouldSplitReceiptIntoItems', 'imageBase64', 'image', 'maxSide', 'compress'
# Scan obj_key_buf for 2-byte/4-byte SIDs of 'maxSide', 'compress', 'shouldSplitReceiptIntoItems', 'accounts', 'categories'
for target in ['maxSide', 'compress', 'shouldSplitReceiptIntoItems', 'imageBase64', 'accounts', 'categories', 'speechTranscript']:
    sids = [sid for sid in range(stringCount) if get_str(sid) == target]
    for sid in sids:
        pat16 = struct.pack('<H', sid)
        p = obj_key_buf
        hits = []
        while len(hits) < 3:
            f = data.find(pat16, p, obj_key_buf + objKeyBufferSize)
            if f == -1: break
            hits.append(f - obj_key_buf)
            p = f + 2
        if hits:
            print(f'obj_key_buf [{target} sid={sid}] at offsets:', hits)
            for h in hits:
                print('  around:', parse_slp(obj_key_buf, max(0, h-10), 10))
