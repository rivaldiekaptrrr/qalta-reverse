import struct, re

# 1. Check DEX for OCR / QR / Barcode / MLKit / PDF libraries
for dex_name in ['classes.dex', 'classes2.dex']:
    dex = open(rf'c:\Rivaldi\qalta-reverse\Qalta_extracted\{dex_name}', 'rb').read()
    hits = sorted(set(m.decode('ascii','ignore') for m in re.findall(rb'L[a-zA-Z0-9_/]*(?:mlkit|zxing|ocr|tesseract|barcode|qrcode|pdf|imagepicker|workmanager|expo/modules/image|expo/modules/filesystem)[a-zA-Z0-9_/$]*;', dex, re.I)))
    print(f'=== {dex_name} OCR/QR/PDF/FS/Image classes ({len(hits)}) ===')
    for h in hits[:60]:
        print(' ', h)

# 2. Check exact HBC tables around 128..1634024
data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
idx = data.find(b'Arraysr-Cyrl-XK')
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
ov_start = idx - overflowStringCount * 8
se_start = ov_start - stringCount * 4
print(f'\nidx={idx}, ov_start={ov_start}, se_start={se_start}')
# Wait: why did 128 + 62447*16 + 5*4 + 38572*4 = 1153588 (32 bytes > 1153556)?
# Let's check identifier_hashes alignment or if overflow table is NOT before idx, or check bytes around 128 + 62447*16!
# Wait: in HBC v99, SmallFuncHeader is 16 bytes, starting at 128? Look at data[128:192] earlier:
# @128: (13547020, 0, 536870912, 13547072) -> 0xceb60c, 0, 0x20000000, 0xceb640
# Let's check what is at 13547020!
print('Bytes at 13547020:', data[13547020:13547080])

# Also decode all strings and find exact String IDs of our target symbols!
def get_str(sid):
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF:
        off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    raw = data[idx+off : idx+off+(ln*2 if u16 else ln)]
    return raw.decode('utf-16-le' if u16 else 'ascii', errors='ignore')

targets = ['captureReceiptPhoto', 'shouldSplitReceiptIntoItems', 'getScanFileKind', 'ensureReadableScanFileUri', 'startScanGeneration', 'parseDocument', 'parseBankExpense', 'useShareIntent', 'ScanModeButton', 'edge-function', 'vxlheojdtnvspecwxkbx', 'camera.scan_mode.line_items', 'camera.scan_mode.single_transaction']
print('\n=== Exact String IDs ===')
for i in range(stringCount):
    s = get_str(i)
    for t in targets:
        if t in s and len(s) < 120:
            print(f'  sid={i}: {s!r}')
