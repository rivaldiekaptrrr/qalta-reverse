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
        return (w0 & 0x1FFFFFF, w1 & 0x3FFF, (w1 >> 15) & 0x1FFFF, w0 >> 25)

print('=== Functions 61920..62000 (around ?anon_0_prepareAttempt) ===')
for i in range(61920, 62000):
    off, sz, fn, p = get_func(i)
    print(f'  [{i}] off={off} sz={sz} p={p} {get_str(fn)}')

print('\n=== Functions 5220..5240 (around PDFTextExtractor) ===')
for i in range(5220, 5240):
    off, sz, fn, p = get_func(i)
    print(f'  [{i}] off={off} sz={sz} p={p} {get_str(fn)}')

# Also find ALL functions referencing AiCaptureQueue (55302), AiQueue (55303), postReceipt (63913), parseDocument (31561), parseBankExpense (63758), useSharedFileScan (57506)
print('\n=== Bytecode refs to AiCaptureQueue, AiQueue, parseDocument, parseBankExpense, useSharedFileScan ===')
func_ranges = []
for i in range(functionCount):
    off, sz, fn, p = get_func(i)
    if sz > 0 and 4438398 <= off < 13547020:
        func_ranges.append((off, off+sz, i, get_str(fn)))

for label, sid in [('AiCaptureQueue', 55302), ('AiQueue', 55303), ('parseDocument', 31561), ('parseBankExpense', 63758), ('useSharedFileScan', 57506), ('handleAiServerLimit', 59253)]:
    # wait: check actual sid of handleAiServerLimit
    pass

# Look up exact SIDs
for target in ['AiCaptureQueue', 'AiQueue', 'parseDocument', 'parseBankExpense', 'useSharedFileScan', 'handleAiServerLimit', 'edge-function', 'aiLimits']:
    sids = [sid for sid in range(stringCount) if get_str(sid) == target]
    if not sids:
        sids = [sid for sid in range(stringCount) if target in get_str(sid) and len(get_str(sid)) < 40]
    for sid in sids[:2]:
        pat = struct.pack('<H', sid) if sid < 65536 else struct.pack('<I', sid)
        hits = [ (fid, fname, end-off, off) for (off, end, fid, fname) in func_ranges if pat in data[off:end] ]
        print(f'  [{target} sid={sid} ({get_str(sid)})]: {len(hits)} hits -> {[(h[0], h[1], h[2]) for h in hits[:15]]}')
