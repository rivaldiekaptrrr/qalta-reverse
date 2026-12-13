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

def inspect(fid):
    off, sz, fn, p = get_func(fid)
    b = data[off:off+sz]
    out = []
    for j in range(len(b) - 2):
        op = b[j]
        if op == 0x90 and j+4 <= len(b) and b[j+1] < 64:
            s = get_str(struct.unpack_from('<H', b, j+2)[0])
            if 2 <= len(s) <= 80 and all(32 <= ord(c) < 127 for c in s): out.append(f'STR16@{j}:{s!r}')
        elif op == 0x91 and j+6 <= len(b) and b[j+1] < 64:
            sid = struct.unpack_from('<I', b, j+2)[0]
            if sid < stringCount:
                s = get_str(sid)
                if 2 <= len(s) <= 80 and all(32 <= ord(c) < 127 for c in s): out.append(f'STR32@{j}:{s!r}')
        elif op in (0x45, 0x4b, 0x4d, 0x4f, 0x51, 0x53) and j+6 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(struct.unpack_from('<H', b, j+4)[0])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s) and 'FALLBACK_BLUR' not in s: out.append(f'ID16@{j}:.{s}')
        elif op in (0x44, 0x4a, 0x4c, 0x4e, 0x50, 0x52) and j+5 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(b[j+4])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s) and s not in ('displayName', 'alpha', 'defaultColor', 'child', 'hasOwnProperty'): out.append(f'ID8@{j}:.{s}')
    print(f'\n=== func[{fid}] {get_str(fn)} (sz={sz}) ===')
    for x in out[:80]:
        print(' ', x)

# Also check func[57602] @1080..1160 raw hex! Notice earlier STR32 wasn't printed at @1109 because reg or opcode differed!
off57602, sz57602, _, _ = get_func(57602)
print('func[57602] @1060..1180:', data[off57602+1060:off57602+1180].hex(' '))
off56739, sz56739, _, _ = get_func(56739)
print('func[56739] @910..1020:', data[off56739+910:off56739+1020].hex(' '))

for fid in [54432, 54433, 54434, 56730, 56735, 56736, 56740, 56741, 57608, 57610, 57611, 57612, 57740, 40027, 46861]:
    inspect(fid)
