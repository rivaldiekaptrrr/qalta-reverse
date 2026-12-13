import re

# 1. Inspect DEX strings for expo/modules/shareintent and com/tokkozhin/qaltaapp
for dex_name in ['classes.dex', 'classes2.dex']:
    dex = open(rf'c:\Rivaldi\qalta-reverse\Qalta_extracted\{dex_name}', 'rb').read()
    print(f'=== {dex_name} ShareIntent / Qalta strings ===')
    for m in re.finditer(rb'(?:ExpoShareIntent|ShareIntent|ScanShare|qaltaapp|MediaType|Intent\.ACTION)[a-zA-Z0-9_./:-]{0,60}', dex):
        s = m.group(0).decode('ascii', 'ignore')
        print(' ', s)

# 2. Search index.android.bundle around key phrases
data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
sbuf = data[1600000:4700000]

phrases = [
    b'Scan receipts and statements',
    b'receipt, bill or document',
    b'Ask about your finances',
    b'functionsUrl',
    b'prepareImageForVision',
    b'Impossibile preparare',
    b'expoShareIntent',
    b'ScanShareAlias',
    b'parseBankExpense',
    b'parseDocument',
]
for ph in phrases:
    p = sbuf.find(ph)
    if p != -1:
        print(f'\n=== Around {ph.decode()} (@{1600000+p}) ===')
        print(sbuf[max(0, p-200):min(len(sbuf), p+400)].decode('ascii', 'ignore').replace('\n', ' '))

# 3. Search all identifiers ending in Url, Endpoint, Api, Function, Mode, Kind, Type, Queue related to scan/ai/share/receipt/doc/voice
print('\n=== Targeted Identifier Search ===')
ids = set(m.decode('ascii', 'ignore') for m in re.findall(rb'[a-zA-Z_][a-zA-Z0-9_]{3,60}', sbuf))
for x in sorted(ids):
    xl = x.lower()
    if any(k in xl for k in ['functionsurl', 'edgefunction', 'scanfile', 'scanmode', 'receipt', 'shareintent', 'sharedfile', 'sharedscan', 'vision', 'aicapture', 'aiqueue', 'ailimit', 'parsedoc', 'parsebank', 'generatedtrans']):
        if not any(b in xl for b in ['sentry', 'stripe', 'revenuecat', 'rcbilling', 'reanimated', 'skia', 'simulatedstore']):
            print(' ', x)
