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
    u16 = val & 1; off = (val >> 1) & 0x7FFFFF; ln = (val >> 24) & 0xFF
    if ln == 0xFF: off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    return data[storage_start + off : storage_start + off + (ln*2 if u16 else ln)].decode('utf-16-le' if u16 else 'ascii', errors='ignore')

def get_func(i):
    w0, w1, w2 = struct.unpack_from('<3I', data, fh_start + i*12)
    if w2 & 0x20000000:
        o = struct.unpack_from('<9I', data, w0 & 0x1FFFFFF)
        return (o[0], o[3], o[4], o[1])
    return (w0 & 0x1FFFFFF, w1 & 0x3FFF, (w1 >> 15) & 0x1FFFF, w0 >> 25)

def dump_func_calls(fid):
    off, sz, fn, p = get_func(fid)
    b = data[off:off+sz]
    out = []
    for j in range(len(b) - 2):
        op = b[j]
        if op == 0x90 and j+4 <= len(b) and b[j+1] < 64:
            s = get_str(struct.unpack_from('<H', b, j+2)[0])
            if all(32 <= ord(c) < 127 for c in s): out.append(f'STR16@{j}:{s!r}')
        elif op == 0x91 and j+6 <= len(b) and b[j+1] < 64:
            sid = struct.unpack_from('<I', b, j+2)[0]
            if sid < stringCount:
                s = get_str(sid)
                if all(32 <= ord(c) < 127 for c in s): out.append(f'STR32@{j}:{s!r}')
        elif op in (0x45, 0x4b, 0x4d, 0x4f, 0x51, 0x53) and j+6 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(struct.unpack_from('<H', b, j+4)[0])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): out.append(f'ID16@{j}:.{s}')
        elif op in (0x44, 0x4a, 0x4c, 0x4e, 0x50, 0x52) and j+5 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(b[j+4])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): out.append(f'ID8@{j}:.{s}')
    return out

# 1. Inspect func[57602] around @1080..1350 (supabase.functions.invoke) and func[56739] (invokeSpaceCloud) + callers of invokeSpaceCloud!
print('=== func[57602] @1050..1350 ===')
print([x for x in dump_func_calls(57602) if int(x.split('@')[1].split(':')[0]) >= 1050])

print('\n=== Callers of invokeSpaceCloud & all functions referencing "functions" or "rpc" ===')
for kw in ['invokeSpaceCloud', 'functions', 'rpc']:
    sids = [sid for sid in range(stringCount) if get_str(sid) == kw]
    for sid in sids:
        pat = struct.pack('<I', sid) if sid >= 65536 else struct.pack('<H', sid)
        hits = []
        for i in range(functionCount):
            off, sz, fn, p = get_func(i)
            if 20 < sz < 8000 and 4438398 <= off < 13547020 and pat in data[off:off+sz]:
                fname = get_str(fn)
                if not any(b in fname.lower() for b in ['sentry', 'reanimated', 'skia', 'posthog', 'supabase', 'stripe', 'revenuecat']):
                    hits.append((i, fname, sz))
        if hits:
            print(f'[{kw} sid={sid}]: {len(hits)} hits -> {hits[:30]}')

# 2. Check all functions in space cloud sync / auth / mcp / push / currency modules!
# Search all function names containing Cloud, Space, Mcp, OAuth, Push, Currency, Backup, Auth, DeleteUser
print('\n=== App Backend-related Function Names ===')
for i in range(functionCount):
    off, sz, fn, p = get_func(i)
    name = get_str(fn)
    nl = name.lower()
    if any(k in nl for k in ['cloud', 'mcp', 'oauth', 'push', 'supabase', 'deleteaccount', 'deleteuser', 'currency', 'rate', 'space']) and sz > 40:
        if not any(b in nl for b in ['sentry', 'reanimated', 'skia', 'worklet', 'revenuecat', 'rcb', 'style', 'tsx']):
            print(f'  [{i}] sz={sz} {name}')
