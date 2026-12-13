import struct, re

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)

fh_start = 128
sk_start = fh_start + functionCount * 12
id_start = sk_start + stringKindCount * 4
se_start = id_start + identifierCount * 4
ov_start = se_start + stringCount * 4
storage_start = ov_start + overflowStringCount * 8

print(f'Exact offsets: fh={fh_start} sk={sk_start} id={id_start} se={se_start} ov={ov_start} storage={storage_start}')

def get_str(sid):
    if sid >= stringCount: return None
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF:
        off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    raw = data[storage_start + off : storage_start + off + (ln*2 if u16 else ln)]
    return raw.decode('utf-16-le' if u16 else 'ascii', errors='ignore')

strings = [get_str(i) for i in range(stringCount)]
print('First 15 clean strings:', strings[:15])

# Save 100% exact clean strings!
with open(r'c:\Rivaldi\qalta-reverse\analysis\hbc_strings_exact.txt', 'w', encoding='utf-8') as f:
    for i, s in enumerate(strings):
        f.write(f'{i}: ' + s.replace('\n', '\\n') + '\n')

# 1. Print ALL non-library URLs & Edge Function paths!
print('\n=== ALL Exact URLs & Paths (filtered) ===')
for s in sorted(set(strings)):
    if ('http://' in s or 'https://' in s or '/functions/' in s or 'supabase' in s.lower() or 'qalta.app' in s.lower()):
        if not any(x in s for x in ['w3.org', 'reactjs', 'react.dev', 'mozilla', 'unicode', 'json-schema', 'apache', 'opensource', 'eslint', 'radix-ui', 'reactnavigation', 'expo.dev', 'github.com/', 'sentry.io/platforms', 'sentry.dev', 'revenuecat.com/docs', 'apple.com', 'android.com', 'svelte.dev', 'spotlightjs', 'stripe.com', 'swmansion', 'shopify.github']):
            print(' ', s)

# 2. Print ALL exact strings matching receipt, scan, share, vision, parse, queue, ai, split, crop, coin
print('\n=== Exact Strings for Receipt / Scan / Share / Vision / AI / Queue ===')
kws = ['receipt', 'scan', 'shareintent', 'sharedfile', 'sharedscan', 'vision', 'split', 'aicapture', 'aiqueue', 'ailimit', 'functionsurl', 'edge', 'parsedoc', 'parsebank', 'generatedtrans', 'banknotification', 'qris', 'document_too_long', 'extract_text']
for s in sorted(set(strings)):
    sl = s.lower()
    if any(k in sl for k in kws) and len(s) < 220:
        if not any(b in sl for b in ['sentry', 'revenuecat', 'rcbilling', 'simulatedstore', 'dynamodb', 'skia', 'reanimated', 'worklet']):
            print(' ', s)
