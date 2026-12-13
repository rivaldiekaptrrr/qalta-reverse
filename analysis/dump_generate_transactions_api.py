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

print('=== Functions 55030..55060 ===')
for i in range(55030, 55060):
    off, sz, fn, p = get_func(i)
    print(f'  [{i}] off={off} sz={sz} p={p} {get_str(fn)}')

print('\n=== Functions 57305..57330 ===')
for i in range(57305, 57330):
    off, sz, fn, p = get_func(i)
    print(f'  [{i}] off={off} sz={sz} p={p} {get_str(fn)}')

def dump_rich(fid):
    off, sz, fn, p = get_func(fid)
    b = data[off:off+sz]
    items = []
    for j in range(len(b) - 3):
        op = b[j]
        if op == 0x90 and b[j+1] < 64:
            s = get_str(struct.unpack_from('<H', b, j+2)[0])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): items.append(f'STR16@{j}:{s!r}')
        elif op == 0x91 and j+6 <= len(b) and b[j+1] < 64:
            sid = struct.unpack_from('<I', b, j+2)[0]
            if sid < stringCount:
                s = get_str(sid)
                if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): items.append(f'STR32@{j}:{s!r}')
        elif op in (0x45, 0x4b, 0x4d, 0x4f, 0x51, 0x53) and j+6 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(struct.unpack_from('<H', b, j+4)[0])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): items.append(f'ID16(0x{op:02x})@{j}:{s!r}')
        elif op in (0x44, 0x4a, 0x4c, 0x4e, 0x50, 0x52) and j+5 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(b[j+4])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): items.append(f'ID8(0x{op:02x})@{j}:{s!r}')
        elif op == 0x8b and j+3 <= len(b) and b[j+1] < 64:
            items.append(f'U8@{j}:{b[j+2]}')
        elif op == 0x8c and j+6 <= len(b) and b[j+1] < 64:
            val = struct.unpack_from('<i', b, j+2)[0]
            if -1000000 < val < 100000000: items.append(f'I32@{j}:{val}')
        elif op == 0x8d and j+10 <= len(b) and b[j+1] < 64:
            val = struct.unpack_from('<d', b, j+2)[0]
            if 0.0001 < abs(val) < 100000000 and str(val) != 'nan': items.append(f'DBL@{j}:{val:.6g}')
    print(f'\n=== func[{fid}] {get_str(fn)} (sz={sz}) ===')
    for it in items[:150]:
        print(' ', it)

for fid in [55044, 55043, 57316, 61955, 57442, 57443, 57437, 33631, 46423]:
    dump_rich(fid)

# Also dump raw hex of func[57442] (355B) and func[61955] (709B) header ints/doubles
for fid in [57442, 61955]:
    off, sz, fn, p = get_func(fid)
    print(f'\nRaw hex func[{fid}] {get_str(fn)}:')
    b = data[off:off+sz]
    for k in range(0, len(b), 32):
        print(f'  {k:03d}:', b[k:k+32].hex(' '))
