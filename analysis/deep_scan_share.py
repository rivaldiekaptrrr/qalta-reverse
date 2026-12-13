import re, struct

# 1. Inspect exact clean strings from hbc_strings.txt
bundle_path = r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle'
data = open(bundle_path, 'rb').read()
idx = data.find(b'Arraysr-Cyrl-XK')
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
ov_start = idx - overflowStringCount * 8
se_start = ov_start - stringCount * 4

strings = []
for i in range(stringCount):
    val = struct.unpack_from('<I', data, se_start + i*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF:
        off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    raw = data[idx+off : idx+off+(ln*2 if u16 else ln)]
    s = raw.decode('utf-16-le' if u16 else 'ascii', errors='ignore')
    strings.append(s)

# Save truly clean strings to hbc_strings_clean.txt
with open(r'c:\Rivaldi\qalta-reverse\analysis\hbc_strings_clean.txt', 'w', encoding='utf-8') as f:
    for s in strings:
        f.write(s.replace('\n', '\\n') + '\n')

print('Total clean strings:', len(strings))

# Find all URLs & API paths
print('\n=== Clean URLs (non-library) ===')
for s in sorted(set(strings)):
    if ('http://' in s or 'https://' in s) and len(s) < 200:
        if not any(x in s for x in ['w3.org', 'reactjs', 'react.dev', 'mozilla', 'unicode', 'json-schema', 'apache', 'opensource', 'eslint', 'radix-ui', 'reactnavigation', 'expo.dev', 'github.com/facebook', 'github.com/software-mansion', 'sentry.io/platforms', 'sentry.dev', 'revenuecat.com/docs', 'apple.com/108', 'android.com', 'developer.']):
            print(' ', s)

# Find all strings mentioning receipt, scan, shareIntent, bank, ocr, parse, gemini, openai, ai, functions
keywords = ['receipt', 'shareintent', 'share_intent', 'scanshare', 'scan_mode', 'scanfile', 'parsedocument', 'parsebank', 'banknotification', 'functions/v1', 'vxlheojdtnvspecwxkbx', 'qalta.app', 'split_receipt', 'splitreceipt', 'extract', 'qris', 'pdf', 'ocr', 'vision', 'gemini', 'openai', 'claude', 'anthropic']
print('\n=== Matching Clean Strings ===')
for kw in keywords:
    matches = [s for s in strings if kw in s.lower() and len(s) < 160]
    matches = sorted(set(matches))
    if matches:
        print(f'\n[{kw}] ({len(matches)}):')
        for m in matches[:35]:
            print(' ', m)

# Check DEX for shareintent / cropper / camera / banknotification classes
for dex_name in ['classes.dex', 'classes2.dex']:
    dex = open(rf'c:\Rivaldi\qalta-reverse\Qalta_extracted\{dex_name}', 'rb').read()
    hits = sorted(set(m.decode('ascii','ignore') for m in re.findall(rb'L[a-zA-Z0-9_/]*(?:shareintent|qaltabank|cropper|camera)[a-zA-Z0-9_/$]*;', dex, re.I)))
    if hits:
        print(f'\n=== {dex_name} relevant classes ({len(hits)}) ===')
        for h in hits[:40]:
            print(' ', h)
