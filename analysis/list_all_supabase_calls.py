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

# 1. Inspect func[56725..56745] (Space Cloud Sync module) and func[57600..57620] and func[54580..54710] (OAuth/MCP/User)
# Also search ALL functions containing 'invokeSpaceCloud' string or function name ending in 'Remote'
print('=== Functions ending in Remote / Supabase / Cloud ===')
for i in range(functionCount):
    off, sz, fn, p = get_func(i)
    name = get_str(fn)
    if (name.endswith('Remote') or 'SpaceCloud' in name or 'OAuth' in name or 'Mcp' in name or 'MCP' in name) and sz > 20:
        b = data[off:off+sz]
        strs = []
        for j in range(len(b)-2):
            if b[j] == 0x90 and j+4 <= len(b) and b[j+1] < 64:
                s = get_str(struct.unpack_from('<H', b, j+2)[0])
                if 2 <= len(s) <= 60 and all(32 <= ord(c) < 127 for c in s): strs.append(s)
            elif b[j] == 0x91 and j+6 <= len(b) and b[j+1] < 64:
                sid = struct.unpack_from('<I', b, j+2)[0]
                if sid < stringCount:
                    s = get_str(sid)
                    if 2 <= len(s) <= 60 and all(32 <= ord(c) < 127 for c in s): strs.append(s)
        print(f'  func[{i}] {name} (sz={sz}): strs={strs[:15]}')

# 2. Check all functions calling supabase.from(...) or supabase.rpc(...)
print('\n=== Functions calling .from() with supabase ===')
supa_sids = [sid for sid in range(stringCount) if get_str(sid) in ('supabase', 'supabasePublic')]
from_sids = [sid for sid in range(stringCount) if get_str(sid) == 'from']
rpc_sids = [sid for sid in range(stringCount) if get_str(sid) == 'rpc']

for i in range(functionCount):
    off, sz, fn, p = get_func(i)
    if 20 < sz < 6000 and 4438398 <= off < 13547020:
        b = data[off:off+sz]
        if any(struct.pack('<H', s) in b for s in supa_sids) and any(struct.pack('<H', f) in b for f in from_sids):
            strs = []
            for j in range(len(b)-2):
                if b[j] == 0x90 and j+4 <= len(b) and b[j+1] < 64:
                    s = get_str(struct.unpack_from('<H', b, j+2)[0])
                    if 2 <= len(s) <= 60 and all(32 <= ord(c) < 127 for c in s): strs.append(s)
                elif b[j] == 0x91 and j+6 <= len(b) and b[j+1] < 64:
                    sid = struct.unpack_from('<I', b, j+2)[0]
                    if sid < stringCount:
                        s = get_str(sid)
                        if 2 <= len(s) <= 60 and all(32 <= ord(c) < 127 for c in s): strs.append(s)
            print(f'  from() in func[{i}] {get_str(fn)} (sz={sz}): strs={strs[:12]}')
        if any(struct.pack('<H', s) in b for s in supa_sids) and any(struct.pack('<H', r) in b for r in rpc_sids):
            print(f'  rpc() in func[{i}] {get_str(fn)} (sz={sz})')

# 3. Also inspect func[56730] (pushBatchOnce) and func[56735] (pullSpace) for ALL STR16/STR32!
for fid in [56730, 56735, 56736, 56741, 56742]:
    off, sz, fn, p = get_func(fid)
    b = data[off:off+sz]
    strs = []
    for j in range(len(b)-2):
        if b[j] == 0x90 and j+4 <= len(b) and b[j+1] < 64:
            s = get_str(struct.unpack_from('<H', b, j+2)[0])
            if 2 <= len(s) <= 60 and all(32 <= ord(c) < 127 for c in s): strs.append(s)
        elif b[j] == 0x91 and j+6 <= len(b) and b[j+1] < 64:
            sid = struct.unpack_from('<I', b, j+2)[0]
            if sid < stringCount:
                s = get_str(sid)
                if 2 <= len(s) <= 60 and all(32 <= ord(c) < 127 for c in s): strs.append(s)
    print(f'\nfunc[{fid}] {get_str(fn)} strs:', strs[:20])
