import struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
fh_start = 128
se_start = fh_start + functionCount*12 + stringKindCount*4 + identifierCount*4
ov_start = se_start + stringCount*4
storage_start = ov_start + overflowStringCount*8

def get_str(sid):
    if sid >= stringCount: return f'<OOB:{sid}>'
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

# Instead of guessing every opcode length in HBC 99, let's check what 0x90 (LoadConstString), 0x91 (LoadConstStringLong),
# 0x8d (LoadConstDouble), 0x8c (LoadConstInt), 0x8b (LoadConstUInt8), and all function names/strings appear in:
# func[59090] (?anon_0_generate, 4485B), func[57436] (extractDocumentText, 1364B), func[57437] (prepareScanFile, 2651B),
# func[57442] (prepareImageForVision, 355B), func[57443] (tryPrepareImageForVision, 531B), func[57441] (renderPagesAsync, 438B),
# func[57439] (processSharedText, 525B), func[58060] (captureReceiptPhoto, 566B), func[61955] (prepareAttempt, 709B),
# func[61960] (processRow, 2496B), func[36843] (useSharedFileScan, 395B), func[36852] (useShareIntent, 586B),
# func[36863] (parseShareIntent, 558B), func[33582] (GeneratedTransactions, 3007B), func[56746] (applyCategoryHistory, 405B),
# func[60152] (persistGeneratedTransactions, 1534B)

# Notice! In Hermes bytecode:
# 0x90 <reg8> <u16_sid> -> LoadConstString! (always 4 bytes, only valid if sid < stringCount)
# 0x91 <reg8> <u32_sid> -> LoadConstStringLongIndex! (6 bytes, sid < stringCount)
# 0x8d <reg8> <double64> -> LoadConstDouble!
# Wait: we can ALSO check 0x44/0x45/0x46 (GetByIdShort/GetById/GetByIdLong) and 0x4c..0x52 (PutById/PutNewOwnById)!
# Let's dump ALL occurrences of:
# - 0x90 <r<32> <sid>
# - 0x91 <r<32> <sid>
# - 0x44 <r<32> <r<32> <cache> <u8_sid>
# - 0x45 <r<32> <r<32> <cache> <u16_sid>
# - 0x46 <r<32> <r<32> <cache> <u32_sid>
# - 0x4c..0x55 <r<32> <r<32> ...
# Let's first inspect the EXACT bytes of func[57442] (prepareImageForVision, 355B) and func[59090] (first 300B) and check all 0x90/0x91/0x44/0x45 hits!

target_funcs = [
    59090, 59088, 59089, 59091, 59092,
    61955, 61957, 61960,
    57434, 57435, 57436, 57437, 57438, 57439, 57440, 57441, 57442, 57443, 57444,
    58060, 37669, 37672, 37674, 37678, 37680,
    36843, 36852, 36863,
    34033, 34040, 34041,
    56746, 60152,
]

for fid in target_funcs:
    off, sz, fn, p = get_func(fid)
    b = data[off:off+sz]
    strs = []
    # Find 0x90 <reg<64> <u16> and 0x91 <reg<64> <u32> and 0x45 <r<64> <r<64> <c> <u16>
    for j in range(len(b) - 4):
        op = b[j]
        if op == 0x90 and b[j+1] < 64:
            sid = struct.unpack_from('<H', b, j+2)[0]
            s = get_str(sid)
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s):
                strs.append(f'STR16@{j}:{s!r}')
        elif op == 0x91 and j + 6 <= len(b) and b[j+1] < 64:
            sid = struct.unpack_from('<I', b, j+2)[0]
            if sid < stringCount:
                s = get_str(sid)
                if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s):
                    strs.append(f'STR32@{j}:{s!r}')
        elif op == 0x45 and j + 6 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            sid = struct.unpack_from('<H', b, j+4)[0]
            s = get_str(sid)
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s):
                strs.append(f'GET16@{j}:{s!r}')
        elif op == 0x44 and j + 5 <= len(b) and b[j+1] < 64 and b[j+2] < 64:
            sid = b[j+4]
            s = get_str(sid)
            if len(s) >= 2 and all(32 <= ord(c) < 127 for c in s):
                strs.append(f'GET8@{j}:{s!r}')
    print(f'\n=== func[{fid}] {get_str(fn)} (sz={sz}, p={p}) ===')
    for item in strs[:60]:
        print(' ', item)
