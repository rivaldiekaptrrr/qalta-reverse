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
        return (w0 & 0x1FFFFFF, w1 & 0x7FFF, (w1 >> 15) & 0x1FFFF, w0 >> 25)

# 1. Print funcs around parseDocument (32899), getScanFileKind (34033), useSharedFileScan (36843), captureReceiptPhoto (37671)
for label, start, end in [
    ('Around parseDocument (32885..32920)', 32885, 32920),
    ('Around prepareScanFile/parseBankExpense (33990..34055)', 33990, 34055),
    ('Around captureReceiptPhoto (37655..37695)', 37655, 37695),
    ('Around AiCaptureQueue / edge? Search for functions/v1 (67756) & edge-function (68818)', 0, 0),
]:
    if end > start:
        print(f'\n=== {label} ===')
        for i in range(start, end):
            off, sz, fn, p = get_func(i)
            print(f'  [{i}] off={off} sz={sz} p={p} {get_str(fn)}')

# 2. Find which functions' bytecode contains 32-bit LE or 16-bit LE of functions/v1 (67756), functionsUrl (37889), PDFTextExtractor (93204), Prepared image exceeds (87072)
target_sids = {
    'functions/v1': 67756,
    'functionsUrl': 37889,
    'PDFTextExtractor': 93204,
    'PreparedImageExceeds': 87072,
    'supabaseUrl': None,
}
# find sid for supabaseUrl or SUPABASE
for sid in range(stringCount):
    s = get_str(sid)
    if 'vxlheojdtnvspecwxkbx' in s:
        target_sids['supabaseUrl'] = sid
        break

print('\n=== Bytecode references to key SIDs ===')
# Build map of bytecode ranges for all funcs that have sz > 0
func_ranges = []
for i in range(functionCount):
    off, sz, fn, p = get_func(i)
    if sz > 0 and 4438398 <= off < 13547020:
        func_ranges.append((off, off + sz, i, get_str(fn)))

for name, sid in target_sids.items():
    if sid is None: continue
    pat32 = struct.pack('<I', sid)
    pat16 = struct.pack('<H', sid) if sid < 65536 else None
    hits = []
    for off, end, fid, fname in func_ranges:
        chunk = data[off:end]
        if pat32 in chunk or (pat16 and pat16 in chunk):
            # Prefer 32-bit match if sid >= 65536
            if sid >= 65536 and pat32 not in chunk:
                continue
            hits.append((fid, fname, end - off, off))
    print(f'[{name} sid={sid}] in {len(hits)} funcs:')
    for fid, fname, sz, off in hits[:25]:
        print(f'  func[{fid}] sz={sz} off={off} {fname}')
