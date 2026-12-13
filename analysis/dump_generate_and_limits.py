import struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
fh_start = 128
se_start = fh_start + functionCount*12 + stringKindCount*4 + identifierCount*4
ov_start = se_start + stringCount*4
storage_start = ov_start + overflowStringCount*8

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

def dump_all_consts(fid):
    off, sz, fn, p = get_func(fid)
    b = data[off:off+sz]
    items = []
    for j in range(len(b) - 4):
        op = b[j]
        if op == 0x90 and b[j+1] < 64:
            s = get_str(struct.unpack_from('<H', b, j+2)[0])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): items.append(f'STR16@{j}:{s!r}')
        elif op == 0x91 and j+6 <= len(b) and b[j+1] < 64:
            sid = struct.unpack_from('<I', b, j+2)[0]
            if sid < stringCount:
                s = get_str(sid)
                if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): items.append(f'STR32@{j}:{s!r}')
        elif op == 0x45 and j+6 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(struct.unpack_from('<H', b, j+4)[0])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): items.append(f'GET16@{j}:{s!r}')
        elif op == 0x44 and j+5 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(b[j+4])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): items.append(f'GET8@{j}:{s!r}')
        elif op == 0x8c and j+6 <= len(b) and b[j+1] < 64:
            val = struct.unpack_from('<i', b, j+2)[0]
            if 10 < abs(val) < 100000000: items.append(f'INT32@{j}:{val}')
        elif op == 0x8d and j+10 <= len(b) and b[j+1] < 64:
            val = struct.unpack_from('<d', b, j+2)[0]
            if 0.0001 < abs(val) < 100000000 and str(val) != 'nan': items.append(f'DBL@{j}:{val:.6g}')
    print(f'\n=== func[{fid}] {get_str(fn)} (sz={sz}) ===')
    for it in items:
        print(' ', it)

for fid in [59090, 61955, 57442, 57441, 57437, 57436, 34010]:
    dump_all_consts(fid)

# Also find ALL functions referencing 'shouldSplitReceiptIntoItems' (40442) or 'speechTranscript' or 'serverLimit' or 'functions/v1'
print('\n=== Searching functions referencing AI backend call ===')
# Look up sid for 'shouldSplitReceiptIntoItems', 'image_split', 'shared_text', 'ai_generation_started'
for kw in ['shouldSplitReceiptIntoItems', 'image_split', 'shared_text', 'parse-receipt', 'generate-transactions', 'ai-generate', 'generate', 'receipt']:
    sids = [sid for sid in range(stringCount) if get_str(sid) == kw]
    for sid in sids:
        pat = struct.pack('<H', sid) if sid < 65536 else struct.pack('<I', sid)
        hits = []
        for i in range(functionCount):
            off, sz, fn, p = get_func(i)
            if 20 < sz < 10000 and 4438398 <= off < 13547020 and pat in data[off:off+sz]:
                hits.append((i, get_str(fn), sz))
        if hits and len(hits) < 30:
            print(f'[{kw} sid={sid}]:', hits[:15])
