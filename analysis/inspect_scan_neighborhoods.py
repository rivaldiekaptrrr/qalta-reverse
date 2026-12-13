import struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
se_start = 128 + functionCount*12 + stringKindCount*4 + identifierCount*4
ov_start = se_start + stringCount*4
storage_start = ov_start + overflowStringCount*8

strings = []
for sid in range(stringCount):
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF:
        off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    raw = data[storage_start + off : storage_start + off + (ln*2 if u16 else ln)]
    strings.append(raw.decode('utf-16-le' if u16 else 'ascii', errors='ignore'))

# 1. Print steps/250 middle
txt = open(r'C:\Users\user\.gemini\antigravity\brain\e65b088c-f37d-4e49-b36d-3de3973bcd01\.system_generated\steps\250\output.txt', 'r', encoding='utf-8', errors='replace').read()
lines = txt.splitlines()
print(f'=== steps/250 lines 80..250 (total {len(lines)}) ===')
for i, l in enumerate(lines[79:250], 80):
    print(f'{i}: {l}')

# 2. Search ALL strings for PDF, Edge Function names, Scan, Receipt, Share, AI usage, Resize/Max
print('\n=== ALL strings with parse/scan/receipt/pdf/vision/image/share/edge/limit/usage/ai ===')
for i, s in enumerate(strings):
    sl = s.lower()
    if any(k in sl for k in ['functions/v1', 'pdftextextractor', 'scan_mode', 'receipt', 'shared_file', 'sharedfile', 'sharedscan', 'shareintent', 'usage_image', 'image_requests', 'payload size', 'split', 'vision', 'extract_text', 'parse_document', 'parse-document', 'parse_receipt', 'parse-receipt', 'scan-', 'ai-']):
        if len(s) < 160 and not any(b in sl for b in ['sentry', 'revenuecat', 'rcbilling', 'simulatedstore', 'dynamodb', 'skia', 'reanimated', 'worklet']):
            print(f'  [{i}] {s}')
