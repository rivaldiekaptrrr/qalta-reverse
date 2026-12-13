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
    if sid >= stringCount: return f'<OOB:{sid}>'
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

# 1. Check specific SIDs from func[55044] @1950..2400
for sid in [0x96, 0xd032, 0xb4c7, 0xe6df, 0xe1, 0x68, 0x7e55, 0x8c3f, 0xc27c, 0x4d, 0x0193, 0x014d]:
    print(f'sid {hex(sid)} ({sid}): {get_str(sid)!r}')

# 2. Check ALL 2-byte aligned & unaligned strings in func[55044] @1950..2400 via obj_key_buf/obj_val_buf and 0x5a..0x5d (PutOwnByIndex/PutById)
# Wait: what is 0x6b 2d 2d 01 88 2e 2e 2d 45 2d 2e 26 c7 b4?
# 0x6b = NewObjectWithBuffer / NewArrayWithBuffer? Wait: 0x6b = Call1? No: 0x6b = Call, 0x6c = Call1, 0x6d = Call2, 0x6e = Call3, 0x6f = Call4?
# Earlier: 6e 01 01 03 00 (Call2: dst, fn, arg0, arg1 -> 5 bytes)
# So 6c = Call1 (4 bytes), 6d = Call (or Construct), 6e = Call2 (5 bytes), 6f = Call3 (6 bytes)!
# And look at 0x5a: 5a 2f 2d 00 | 5a 2f 13 01 | 3b 2d 06 10 | 5a 2f 2d 02 | 5a 2f 12 03 | 5a 2f 11 04 | 5a 2f 11 05 | 5a 2f 25 06 | 5a 2f 10 07
# 0x5a is PutOwnByIndex (4 bytes: obj, val, idx)! Look: idx = 0, 1, 2, 3, 4, 5, 6, 7!
# Wait: what is at @2068..2086 in func[55044]: 24 0e 00 86 2e 2d 25 10 37 2e 6b 2d 2d 01 88 2e 2e 2d!
# Wait: check 0x3b (Mov), 0x37 (MovLong), 0x48 (GetByVal), 0x45 (GetById), 0x44 (GetByIdShort)!
# Look at @2145..2265:
# 2152: 44 06 2d 20 96 -> GetByIdShort r6, r45, cache=32, 'functions' (0x96 = 'functions'!)
# 2241: 45 06 06 27 32 d0 -> GetById r6, r6, cache=39, 'invoke' (0xd032 = 'invoke'!)
# 2258: 44 2c 06 28 e1 -> GetByIdShort r44, r6, cache=40, 'error' (0xe1 = 'error'!)
# AND WHAT WAS THE FIRST ARGUMENT PASSED TO supabase.functions.invoke(...) AT @2170..2220?!
# Look at @2170..2220:
# 2171: 71 1c 00 00 9f 0d 02 00 02 2d  --> wait! 0x71 or 0x72 or 0x91!
# Look at @2181: 72 1c 00 00 75 6b 06 00 -> 0x72? No! 0x2d (r45), 0x72 0x1c 0x00 0x00, 0x75 0x6b 0x06 0x00!
# Let's print NewObjectWithBuffer (0x01 / 0x02 / 0x41 / 0x42 / 0x43?) or LoadConstString around @2160..2240 AND @1060..2220!

# Better: decode Hermes SerializedLiteralParser (SLP) in obj_key_buf / obj_val_buf / array_buf!
# In Hermes SLP:
# tag byte (top 3 bits = type, bottom 5 bits = length if <= 15, else extended length byte!):
# Types: 0=NullTag, 1=TrueTag, 2=FalseTag, 3=NumberTag (double), 4=LongStringTag (u32), 5=ShortStringTag (u16), 6=ByteStringTag (u8), 7=IntegerTag (i32)!
def parse_slp(buf_start, offset, count_items=20):
    p = buf_start + offset
    res = []
    while len(res) < count_items and p < len(data):
        tag = data[p]; p += 1
        t = (tag >> 4) & 0x7
        if tag & 0x80:
            ln = ((tag & 0xF) << 8) | data[p]; p += 1
        else:
            ln = tag & 0xF
        for _ in range(ln):
            if t == 0: res.append(None)
            elif t == 1: res.append(True)
            elif t == 2: res.append(False)
            elif t == 3:
                res.append(struct.unpack_from('<d', data, p)[0]); p += 8
            elif t == 4:
                res.append(get_str(struct.unpack_from('<I', data, p)[0])); p += 4
            elif t == 5:
                res.append(get_str(struct.unpack_from('<H', data, p)[0])); p += 2
            elif t == 6:
                res.append(get_str(data[p])); p += 1
            elif t == 7:
                res.append(struct.unpack_from('<i', data, p)[0]); p += 4
    return res

# Test SLP at func[55044] @2170..2220 -> notice 0x0d9f = 3487? and 0x066b = 1643?
# Wait: look at 0x71 0x1c 0x00 0x00 0x9f 0x0d 0x02 0x00!
# In Hermes, NewObjectWithBuffer (0x71? No: 0x02? Let's check 0x70, 0x71, 0x72, 0x73!)
# Look at 0x71 <reg=0x1c?> <u16 size=0> <u16 keyIdx=0x0d9f?> <u16 valIdx=0x0002?>?
# No: 0x71 (NewObjectWithBuffer?) reg=0x1c? No, reg=0x2d is r45!
# Let's check ALL NewObjectWithBuffer / LoadConstString in func[55044] @1050..2250, AND check where the Edge Function name string is!
print('\n=== Searching ALL strings in bundle for potential Supabase Edge Function names ===')
# Edge function names in Supabase are usually kebab-case like 'parse-receipt', 'generate-transactions', 'ai-...', 'scan-...', or snake_case!
# Wait: earlier we filtered kebab-case strings and missed camelCase or single-word or strings with numbers/slashes!
# Let's check ALL strings in sid 0..stringCount that appear in func[55044] or near 'functions' (0x96)!
off55044, sz55044, _, _ = get_func(55044)
b = data[off55044:off55044+sz55044]
print('All 16-bit and 32-bit SIDs in func[55044] @1200..2260 whose string is 3..50 chars ASCII:')
seen = set()
for j in range(1200, 2260):
    for w in (2, 4):
        if j + w <= len(b):
            sid = struct.unpack_from('<H' if w==2 else '<I', b, j)[0]
            if 100 < sid < stringCount and sid not in seen:
                s = get_str(sid)
                if 3 <= len(s) <= 45 and all(32 <= ord(c) < 127 for c in s):
                    if not any(x in s for x in ['Latn', 'Cyrl', 'Arab', 'Deva', 'FALLBACK', 'COIN_']):
                        seen.add(sid)
                        print(f'  @{j} ({w}B) sid={sid}: {s!r}')
