import struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize, bigIntCount, bigIntStorageSize, regExpCount, regExpStorageSize, arrayBufferSize, objKeyBufferSize, objValueBufferSize = struct.unpack_from('<15I', data, 32)
def align4(x): return (x + 3) & ~3

fh_start = 128
se_start = fh_start + functionCount*12 + stringKindCount*4 + identifierCount*4
ov_start = se_start + stringCount*4
storage_start = ov_start + overflowStringCount*8
pos = align4(storage_start + stringStorageSize)
# bigInt table (bigIntCount * 8) + bigIntStorageSize
bigint_storage = align4(pos + bigIntCount*8)
regexp_table = align4(bigint_storage + bigIntStorageSize)
regexp_storage = align4(regexp_table + regExpCount*8)
array_buf = align4(regexp_storage + regExpStorageSize)
obj_key_buf = align4(array_buf + arrayBufferSize)
obj_val_buf = align4(obj_key_buf + objKeyBufferSize)
print(f'array_buf={array_buf} obj_key_buf={obj_key_buf} obj_val_buf={obj_val_buf} end={obj_val_buf+objValueBufferSize}')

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

# 1. Decode obj_val_buf / array_buf around prepareImageForVision (@180: 42 08 07 04 00 00 00 -> idx=0x407? or 0x00000407?)
# Let's check Hermes SerializedLiteralParser around array_buf!
# Actually, let's check ALL strings in bundle matching Edge Function URLs / endpoints / Bearer / functions!
print('\n=== Searching ALL strings for endpoint paths or Edge Function names ===')
for sid in range(stringCount):
    s = get_str(sid)
    sl = s.lower()
    if any(k in sl for k in ['functions/v1', 'generate-transactions', 'parse-receipt', 'parse_receipt', 'scan-receipt', 'ai-', 'bearer ', 'splititems', 'split_items', 'shouldsplit', 'imagebase64', 'image_base64', 'maxpayload', 'max_payload', 'pdf-text-extractor']):
        if len(s) < 120:
            print(f'  [{sid}] {s!r}')

# 2. Check which functions reference 'functions/v1' (67756) or 'Bearer ' or 'Authorization' or 'shouldSplitReceiptIntoItems' or 'generateTransactions'
# Wait: earlier func[55044] is '?anon_2_generateTransactions'! Where is '?anon_2_generateTransactions' called or what does it call at @2000..2350?
off55044, sz55044, _, _ = get_func(55044)
b = data[off55044:off55044+sz55044]
print('\n=== func[55044] hex around @1950..2400 (the API call!) ===')
for k in range(1950, 2400, 32):
    print(f'  {k:04d}:', b[k:k+32].hex(' '))

# Also decode ALL GetById/PutById/LoadConstString in func[55044] from 2400..4277!
print('\n=== func[55044] constants from 2400..4277 ===')
for j in range(2400, len(b)-4):
    op = b[j]
    if op == 0x90 and b[j+1] < 64:
        s = get_str(struct.unpack_from('<H', b, j+2)[0])
        if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): print(f'  STR16@{j}: {s!r}')
    elif op == 0x91 and j+6 <= len(b) and b[j+1] < 64:
        sid = struct.unpack_from('<I', b, j+2)[0]
        if sid < stringCount:
            s = get_str(sid)
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): print(f'  STR32@{j}: {s!r}')
    elif op in (0x45, 0x4b, 0x4d, 0x4f, 0x51, 0x53) and j+6 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
        s = get_str(struct.unpack_from('<H', b, j+4)[0])
        if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): print(f'  ID16(0x{op:02x})@{j}: {s!r}')
    elif op in (0x44, 0x4a, 0x4c, 0x4e, 0x50, 0x52) and j+5 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
        s = get_str(b[j+4])
        if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): print(f'  ID8(0x{op:02x})@{j}: {s!r}')
