import re

# 1. Print middle of steps/190/output.txt
txt = open(r'C:\Users\user\.gemini\antigravity\brain\e65b088c-f37d-4e49-b36d-3de3973bcd01\.system_generated\steps\190\output.txt', 'r', encoding='utf-8', errors='replace').read()
lines = txt.splitlines()
print(f'steps/190 total lines: {len(lines)}')
for i, l in enumerate(lines[105:260], 106):
    print(f'{i}: {l}')

# 2. Search for specific backend / AI / Receipt / Share strings in stringStorage
data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
storage_start = data.find(b'Arraysr-Cyrl-XK')
storage_end = storage_start + 3054130
buf = data[storage_start:storage_end]

print('\n=== Context around key terms in stringStorage ===')
for kw in [b'edge-function', b'functions/v1', b'parse-document', b'parse-receipt', b'scan-receipt', b'parseDocument', b'parseBankExpense', b'ScanGeneration', b'ScanFile', b'ShareExtension', b'ScanShare', b'SplitReceipt', b'line_items', b'single_transaction', b'receipt_enter_manually', b'share_preparing', b'share_unsupported', b'document_too_long', b'extract_text_error', b'vxlheojdtnvspecwxkbx']:
    pos = 0
    hits = []
    while len(hits) < 3:
        idx = buf.find(kw, pos)
        if idx == -1:
            break
        sn = buf[max(0, idx-60):min(len(buf), idx+100)].decode('ascii', 'ignore').replace('\n', ' ')
        hits.append(sn)
        pos = idx + len(kw)
    if hits:
        print(f'[{kw.decode()}]:')
        for h in hits:
            print(' ', h)
