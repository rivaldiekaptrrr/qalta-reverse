import re, struct

# 1. AndroidManifest.xml relevant UTF-16 strings (all strings around ScanShareAlias, intent-filter, mimeType)
am = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\AndroidManifest.xml', 'rb').read()
u16 = [s.decode('utf-16-le') for s in re.findall(rb'(?:[\x20-\x7e]\x00){3,}', am)]
print('=== AndroidManifest.xml relevant strings ===')
for i, s in enumerate(u16):
    if any(k in s.lower() for k in ['scanshare', 'intent.action', 'mimetype', 'scheme', 'host', 'qalta', 'crop', 'camera', 'notification', 'widget']):
        print(f'  [{i}] {s}')

# 2. Check classes.dex and classes2.dex for expo/modules/shareintent and qalta classes
for dex_name in ['classes.dex', 'classes2.dex']:
    dex = open(rf'c:\Rivaldi\qalta-reverse\Qalta_extracted\{dex_name}', 'rb').read()
    hits = sorted(set(m.decode('ascii','ignore') for m in re.findall(rb'Lexpo/modules/shareintent/[a-zA-Z0-9_/$]+;', dex)))
    if hits:
        print(f'\n=== {dex_name} shareintent classes ===')
        for h in hits:
            print(' ', h)

# 3. Check HBC header bytes 96..256
data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
print('\n=== HBC bytes 96..200 ===')
for off in range(96, 208, 16):
    print(f'  @{off}:', struct.unpack_from('<4I', data, off))

# 4. Search raw bundle for specific receipt/scan/share/AI context
print('\n=== Raw Bundle Context Snippets ===')
terms = [
    b'captureReceiptPhoto',
    b'shouldSplitReceiptIntoItems',
    b'ScanModeButton',
    b'useShareIntent',
    b'parseDocument',
    b'parseBankExpense',
    b'scan_mode',
    b'receipt_transactions',
    b'vxlheojdtnvspecwxkbx',
    b'supabase',
    b'edge-function',
    b'/functions/',
    b'analyzeReceipt',
    b'scanReceipt',
    b'parseReceipt',
]
for t in terms:
    pos = 0
    found = []
    while len(found) < 5:
        idx = data.find(t, pos)
        if idx == -1:
            break
        snippet = data[max(0, idx-80):min(len(data), idx+120)]
        found.append((idx, snippet.decode('ascii', 'ignore').replace('\n', ' ')))
        pos = idx + len(t)
    if found:
        print(f'\n--- Term: {t.decode()} ({len(found)}+ hits) ---')
        for idx, sn in found:
            print(f'  @{idx}: {sn}')
