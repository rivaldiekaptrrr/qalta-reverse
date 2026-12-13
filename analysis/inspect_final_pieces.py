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
array_buf = align4(regexp_storage + regExpCount*0 + regExpStorageSize)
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

def inspect_func(fid):
    off, sz, fn, p = get_func(fid)
    b = data[off:off+sz]
    print(f'\n=== func[{fid}] {get_str(fn)} (sz={sz}, p={p}) ===')
    for j in range(len(b) - 2):
        op = b[j]
        if op == 0x90 and j+4 <= len(b) and b[j+1] < 64:
            s = get_str(struct.unpack_from('<H', b, j+2)[0])
            if all(32 <= ord(c) < 127 for c in s): print(f'  STR16@{j}: r{b[j+1]} = {s!r}')
        elif op == 0x91 and j+6 <= len(b) and b[j+1] < 64:
            sid = struct.unpack_from('<I', b, j+2)[0]
            if sid < stringCount:
                s = get_str(sid)
                if all(32 <= ord(c) < 127 for c in s): print(f'  STR32@{j}: r{b[j+1]} = {s!r}')
        elif op in (0x45, 0x4b, 0x4d, 0x4f, 0x51, 0x53) and j+6 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(struct.unpack_from('<H', b, j+4)[0])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): print(f'  ID16(0x{op:02x})@{j}: .{s}')
        elif op in (0x44, 0x4a, 0x4c, 0x4e, 0x50, 0x52) and j+5 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            s = get_str(b[j+4])
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s): print(f'  ID8(0x{op:02x})@{j}: .{s}')
        elif op == 0x8b and j+3 <= len(b) and b[j+1] < 64:
            print(f'  U8@{j}: r{b[j+1]} = {b[j+2]}')
        elif op == 0x8c and j+6 <= len(b) and b[j+1] < 64:
            val = struct.unpack_from('<i', b, j+2)[0]
            print(f'  I32@{j}: r{b[j+1]} = {val}')
        elif op == 0x8d and j+10 <= len(b) and b[j+1] < 64:
            val = struct.unpack_from('<d', b, j+2)[0]
            if str(val) != 'nan': print(f'  DBL@{j}: r{b[j+1]} = {val}')

for fid in [5228, 5813, 56009, 55042, 57437]:
    inspect_func(fid)

# Also find what function calls supabase.functions.invoke (look for 'invoke' string ID in all funcs < 6000B)
invoke_sids = [sid for sid in range(stringCount) if get_str(sid) == 'invoke']
print('\ninvoke sids:', invoke_sids)
for sid in invoke_sids:
    pat = struct.pack('<H', sid)
    for i in range(functionCount):
        off, sz, fn, p = get_func(i)
        if 20 < sz < 6000 and 4438398 <= off < 13547020 and pat in data[off:off+sz]:
            # Check if 'functions' is also in same func
            fn_sids = [s for s in range(stringCount) if get_str(s) == 'functions']
            if any(struct.pack('<H', fs) in data[off:off+sz] for fs in fn_sids):
                print(f'Func with both functions & invoke: func[{i}] {get_str(fn)} (sz={sz})')

# Also check what numbers are in func[61955] (?anon_0_prepareAttempt) using raw uint32 / float64 around @120..180 and @440..515
off61955, sz61955, _, _ = get_func(61955)
b61 = data[off61955:off61955+sz61955]
print('\nfunc[61955] all U8/I32/DBL:')
inspect_func(61955)
