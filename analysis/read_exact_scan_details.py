import struct, re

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

# 1. Show all URLs and endpoint-like paths
print('=== Exact URLs / Endpoints / Function Paths ===')
for i, s in enumerate(strings):
    if ('https://' in s or 'http://' in s or '/functions/' in s or 'functions/v1' in s) and len(s) < 180:
        if not any(x in s for x in ['w3.org', 'reactjs', 'react.dev', 'mozilla', 'unicode', 'json-schema', 'apache', 'opensource', 'eslint', 'radix-ui', 'reactnavigation', 'expo.dev', 'github.com/', 'sentry.io/platforms', 'sentry.dev', 'revenuecat.com/docs', 'apple.com', 'android.com', 'svelte.dev', 'spotlightjs', 'stripe.com', 'swmansion', 'shopify.github', 'posthog.com/docs', 'dev.to']):
            print(f'  [{i}] {s}')

# 2. Show all strings containing 'parse', 'extract', 'vision', 'scan', 'shareIntent', 'sharedFile', 'receipt', 'ai_', 'coins' (short app strings)
print('\n=== App-specific Scan/Share/Parse/AI Strings ===')
for i, s in enumerate(strings):
    sl = s.lower()
    if 3 <= len(s) <= 140 and any(k in sl for k in ['functionsurl', 'edge-function', 'parse-receipt', 'parse_receipt', 'scan_mode', 'scanmode', 'scanfile', 'sharedscan', 'sharedfile', 'shareintent', 'prepareimage', 'splitreceipt', 'capturereceipt', 'normalizedocument', 'aicapture', 'aiqueue', 'ailimit', 'parsedocument', 'parsebank', 'generatedtransaction', 'coin_cost', 'coins_cost', 'credit', 'quota']):
        if not any(b in sl for b in ['sentry', 'revenuecat', 'rcbilling', 'simulatedstore', 'dynamodb', 'skia', 'reanimated', 'worklet']):
            print(f'  [{i}] {s}')

# 3. Search for English copy of camera/scan/receipt/share strings!
print('\n=== English UI Copy around Scan/Receipt/Share/AI ===')
for i, s in enumerate(strings):
    if 15 <= len(s) <= 220 and any(p in s for p in ['receipt', 'Receipt', 'statement', 'Scan ', 'scan ', 'Shared ', 'shared ', 'PDF', 'image', 'photo', 'split ', 'Split ', 'coin', 'Coin', 'too long', 'extract text', 'unreadable']):
        if not any(b in s for b in ['Sentry', 'RevenueCat', 'Stripe', 'Google', 'Apple', 'DynamoDB', 'React', 'Expo', 'worklet', 'Worklet', 'Hermes', 'Browser', 'DOM', 'CSS', 'WebGL', 'Shader', 'Skia', 'Invalid', 'Unsupported', 'deprecated', 'must be', 'cannot be', 'Failed to construct']):
            if s.isascii():
                print(f'  [{i}] {s}')
