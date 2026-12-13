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

# 1. Decode ALL SLP streams sequentially in obj_key_buf from 0..objKeyBufferSize!
def decode_all_slp(buf_start, buf_len):
    p = buf_start
    end = buf_start + buf_len
    chunks = []
    while p < end:
        start_off = p - buf_start
        tag = data[p]; p += 1
        t = (tag >> 4) & 0x7
        if tag & 0x80:
            if p >= end: break
            ln = ((tag & 0xF) << 8) | data[p]; p += 1
        else:
            ln = tag & 0xF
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

key_chunks = decode_all_slp(obj_key_buf, objKeyBufferSize)
print('Total obj_key_buf chunks:', len(key_chunks))
print('=== obj_key_buf chunks matching AI / Vision / Scan / Receipt / Accounts / Categories ===')
for off, vals in key_chunks:
    joined = ', '.join(str(v) for v in vals)
    if any(k in joined.lower() for k in ['maxside', 'compress', 'imagebase64', 'imagereceipturi', 'shouldsplit', 'speechtranscript', 'accounts', 'categories', 'transactions', 'mediatype', 'base64', 'split', 'receipt', 'pdf', 'maxpages']):
        if len(joined) < 300 and not any(b in joined.lower() for b in ['sentry', 'stripe', 'rcb', 'revenuecat', 'skia', 'reanimated', 'dynamodb']):
            print(f'  key@{off}: [{joined}]')

# 2. Decode ALL array_buf chunks and look for resize attempts (numbers like 1600, 1280, 1024, 0.8, 0.7, 0.6) or payload limits!
arr_chunks = decode_all_slp(array_buf, arrayBufferSize)
print('\n=== array_buf chunks with resize/compression numbers ===')
for off, vals in arr_chunks:
    if 2 <= len(vals) <= 12 and all(isinstance(v, (int, float)) for v in vals):
        if any(v in (800, 1024, 1200, 1280, 1440, 1500, 1536, 1568, 1600, 1920, 2000, 2048, 0.5, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9) for v in vals):
            print(f'  arr@{off}: {vals}')

# 3. Search ALL functions calling 'FunctionsFetchError' or referencing 'functions' / 'invoke' or Edge Function names!
# Wait: look for strings that contain 'generate', 'receipt', 'parse', 'vision', 'extract', 'transcribe', 'ai-' of length 3..35
print('\n=== Candidate Edge Function slug strings (kebab or snake, len 4..35) ===')
for sid in range(stringCount):
    s = get_str(sid)
    if 4 <= len(s) <= 35 and ('-' in s or '_' in s) and ' ' not in s and all(c.isalnum() or c in '-_' for c in s):
        sl = s.lower()
        if any(k in sl for k in ['parse', 'scan', 'receipt', 'vision', 'extract', 'transcribe', 'generate', 'bank', 'doc', 'ai-', '-ai', 'split']):
            if not any(b in sl for b in ['latn', 'cyrl', 'arab', 'deva', 'camera.', 'lucide_', 'simple_', 'settings.', 'onboarding.', 'paywall.', 'errors.', 'import_', 'border-', 'text-', 'bg-', 'flex-', 'mask-', 'rcb-', 'rc-', 'sentry', 'aws', 'http', 'web_', 'ai_generation', 'scanned_', 'shared_']):
                print(f'  [{sid}] {s!r}')

# 4. Also check where MIN_GENERATION_PROMPT_LENGTH and MAX_DOCUMENT_PROMPT_LENGTH are initialized!
for kw in ['MIN_GENERATION_PROMPT_LENGTH', 'MAX_DOCUMENT_PROMPT_LENGTH']:
    sids = [sid for sid in range(stringCount) if get_str(sid) == kw]
    for sid in sids:
        pat = struct.pack('<H', sid) if sid < 65536 else struct.pack('<I', sid)
        for i in range(functionCount):
            off, sz, fn, p = get_func(i)
            if 10 < sz < 10000 and 4438398 <= off < 13547020 and pat in data[off:off+sz]:
                # print nearby ints
                b = data[off:off+sz]
                ints = [struct.unpack_from('<i', b, j+2)[0] for j in range(len(b)-6) if b[j]==0x8c and b[j+1]<64]
                u8s = [b[j+2] for j in range(len(b)-3) if b[j]==0x8b and b[j+1]<64]
                print(f'{kw} in func[{i}] {get_str(fn)} (sz={sz}): i32={ints[:15]} u8={u8s[:15]}')
