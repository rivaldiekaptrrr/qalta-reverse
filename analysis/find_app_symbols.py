import re, struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
sbuf = data[1600000:4700000]

# 1. Search all strings around AiCaptureQueue, AiQueue, parseDocument, parseBankExpense, Edge, Function, Vision, Camera, ShareIntent
print('=== Searching stringStorage for AI / Scan / Share / Edge / Camera symbols ===')
for kw in [b'AiCapture', b'AiQueue', b'Ai', b'Receipt', b'Scan', b'ShareIntent', b'Document', b'BankExpense', b'Crop', b'Vision', b'Photo', b'Pdf', b'Upload']:
    # find camelCase/snake_case identifiers containing kw
    pat = rb'[a-zA-Z0-9_]*' + kw + rb'[a-zA-Z0-9_]*'
    hits = sorted(set(m.decode('ascii', 'ignore') for m in re.findall(pat, sbuf)))
    # Filter to likely app symbols (length 6..55, exclude noisy CSS/locale)
    filtered = [h for h in hits if 6 <= len(h) <= 55 and not any(bad in h.lower() for bad in ['latn', 'arab', 'cyrl', 'deva', 'hans', 'hant', 'lucide', 'simple_', 'sentry', 'reanimated', 'worklet', 'animated', 'gesture', 'navigation', 'skia', 'tailwind', 'border', 'shadow', 'color', 'font', 'padding', 'margin', 'flex', 'align', 'justify'])]
    print(f'\n[{kw.decode()}] ({len(filtered)}):')
    for h in filtered[:50]:
        print(' ', h)

# 2. Check where SmallFuncHeader actually ends around 999248
print('\n=== Check HBC table boundaries around 750k..1634k ===')
# Find start of SmallStringTableEntry by checking where 4-byte entries transition
# Earlier we saw sid=0..9 at se_start=1153556! And se_start - id_count*4 - sk_count*4 = 999248.
# Wait: why did 128..200 have 12-byte strides? Let's print data[749000:750000] and data[999100:999350]!
for pos in [128, 128+16, 128+32, 749492, 999248, 999280]:
    print(f'@{pos}:', struct.unpack_from('<4I', data, pos))
