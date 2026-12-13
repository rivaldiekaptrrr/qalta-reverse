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

# Check 12B[10000] vs 12B[0] (overflowed)
# Wait: look at w0, w1, w2 at 12B[10000]: (41118672, 2277385, 0x6000001)
# Look at 12B[0]: w0=13547020 -> data[13547020..13547072] (52 bytes -> 13 ints!)
print('Overflow[0] ints (13547020):', struct.unpack_from('<9I', data, 13547020))
print('Overflow[1] ints (13547072):', struct.unpack_from('<9I', data, 13547072))
print('Overflow[2] ints (13547108):', struct.unpack_from('<9I', data, 13547108))

# Wait! Why is 13547072 - 13547020 = 52 and 13547108 - 13547072 = 36?
# Because OverflowFuncHeader is 36 bytes (9 uint32s), plus optional exception handlers/debug!
# Look at Overflow[0] (9 ints):
# (5243504, 1, 0, 207806, 32173, 0, 0, 22, 167774735)
# Wait: 5243504 (offset into bytecode), 1 (paramCount?), 0, 207806 (bytecodeSize? no, 207KB?! or infoOffset?), 32173 (functionName? Let's check get_str(32173)!)
print('str(32173):', repr(get_str(32173)), 'str(0):', repr(get_str(0)), 'str(1):', repr(get_str(1)))
# Also check 12B[10000]: w1 = 2277385 -> w1 >> 15 = 69? Let's check get_str(69) and get_str((2277385 >> 14))!
print('w1>>15 (69):', repr(get_str(69)), 'w1>>12:', repr(get_str(2277385>>12)))
# Search 12B table for where sid 91873 (?anon_2_prepareImageForVision), 78115 (?anon_0_captureReceiptPhoto), 87087 (?anon_0_prepareScanFile), 79825 (?anon_0_tryPrepareImageForVision) appear!
target_sids = {
    'prepareImageForVision': 91873,
    'tryPrepareImageForVision': 79825,
    'captureReceiptPhoto': 78115,
    'prepareScanFile': 87087,
    'getReadableScanFileUri': 78195,
    'ensureReadableScanFileUri': 85855,
    'GeneratedTransactionsTsx3': 85867,
    'functions/v1': 67756,
    'AiCaptureQueue': 55302,
    'functionsUrl': 37889,
    'PDFTextExtractor': 93204,
}
# Check which functions have fname_sid in target_sids (either inline or overflow)
# Wait: let's check both w1 bitfields AND OverflowFuncHeader fields!
for i in range(functionCount):
    w0, w1, w2 = struct.unpack_from('<3I', data, fh_start + i*12)
    is_ov = bool(w2 & 0x20000000)
    if is_ov:
        ov_off = w0 & 0x1FFFFFF
        if ov_off + 36 <= len(data):
            o = struct.unpack_from('<9I', data, ov_off)
            # Check which word holds a target sid
            for idx_w, val_w in enumerate(o):
                for name, tsid in target_sids.items():
                    if val_w == tsid:
                        print(f'OV func[{i}] word[{idx_w}] == {name} ({tsid}): off={o[0]} p={o[1]} bsize={o[2]} info={o[3]} fname={o[4]} rest={o[5:]}')
    else:
        # Check different bit shifts of w1 for fname_sid
        # In 12-byte SmallFuncHeader: w0 (offset:25, paramCount:7), w1 (size:15, functionName:17) -> wait 17 bits only goes up to 131071 (> 118097)!
        fn17 = (w1 >> 15) & 0x1FFFF
        for name, tsid in target_sids.items():
            if fn17 == tsid:
                print(f'SM func[{i}]: off={w0 & 0x1FFFFFF} params={w0>>25} bsize={w1 & 0x7FFF} fname={name} ({tsid}) w2={hex(w2)}')
