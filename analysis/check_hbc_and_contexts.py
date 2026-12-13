import re, struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
idx = data.find(b'Arraysr-Cyrl-XK')
ov_start = idx - 1010 * 8
se_start = ov_start - 118097 * 4
for i in range(20822, 20832):
    val = struct.unpack_from('<I', data, se_start + i*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    print(f'sid={i}: u16={u16} off={hex(off)} ln={ln} text={data[idx+off:idx+off+ln]!r}')

# Now dump all strings/context around our key scan & share functions in the bundle!
sbuf = data[1600000:4700000]
print('\n=== Context around prepareImageForVision, startScanGeneration, handleAiServerLimit, dismissToHomeForSharedScan ===')
for kw in [b'prepareImageForVision', b'startScanGeneration', b'handleAiServerLimit', b'dismissToHomeForSharedScan', b'isSharedFileScanActive', b'setSharedFileScanActive', b'ensureReadableScanFileUri', b'getReadableScanFileUri', b'getScanFileKind', b'useShareIntent', b'ScanModeButton', b'shouldSplitReceiptIntoItems', b'captureReceiptPhoto', b'parseDocument', b'parseBankExpense', b'AiCaptureQueue', b'AiQueue']:
    pos = sbuf.find(kw)
    if pos != -1:
        print(f'\n[{kw.decode()}]:')
        print(' ', sbuf[max(0, pos-150):min(len(sbuf), pos+250)].decode('ascii', 'ignore').replace('\n', ' '))
