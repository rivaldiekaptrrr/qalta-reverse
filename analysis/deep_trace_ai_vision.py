import re, struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
sbuf = data[1600000:4700000]

# 1. Search for ALL occurrences of 'Vision', 'Queue', 'Scan', 'Receipt', 'Pdf', 'Share', 'Coins', 'Limit', 'Ai', 'Edge' in sbuf with broad context
terms = [
    b'prepareImageForVision',
    b'AiCaptureQueue',
    b'AiQueue',
    b'handleAiServerLimit',
    b'getScanFileKind',
    b'ensureReadableScanFileUri',
    b'getReadableScanFileUri',
    b'isSharedFileScanActive',
    b'setSharedFileScanActive',
    b'dismissToHomeForSharedScan',
    b'shouldSplitReceiptIntoItems',
    b'captureReceiptPhoto',
    b'startScanGeneration',
    b'GeneratedTransactions',
    b'ScannedTransactions',
    b'ReceiptTransactions',
    b'ScanResult',
    b'scanResult',
    b'scanError',
    b'PdfRenderer',
    b'image/jpeg',
    b'image/png',
    b'image/webp',
    b'application/pdf',
    b'functions/v1',
    b'functions',
]

for t in terms:
    matches = [m.start() for m in re.finditer(re.escape(t), sbuf)]
    if matches:
        print(f'\n=== {t.decode()} ({len(matches)} hits) ===')
        for pos in matches[:5]:
            print(' ', sbuf[max(0, pos-100):min(len(sbuf), pos+160)].decode('ascii', 'ignore').replace('\n', ' '))

# 2. Search for all camelCase / snake_case identifiers containing 'vision', 'scan', 'receipt', 'share', 'queue', 'coin', 'ai', 'parse', 'split'
print('\n=== Interesting App Identifiers in sbuf ===')
all_ids = set(m.decode('ascii','ignore') for m in re.findall(rb'[a-zA-Z_][a-zA-Z0-9_]{5,50}', sbuf))
interesting = sorted(x for x in all_ids if any(k in x.lower() for k in ['vision', 'scanfile', 'scanmode', 'scangen', 'sharedfile', 'sharedscan', 'shareintent', 'splitreceipt', 'capturereceipt', 'aiqueue', 'aicapture', 'ailimit', 'aiserver', 'parsedoc', 'parsebank', 'receiptphoto', 'receiptitem', 'lineitem', 'pdfpage', 'maxpages', 'maxwidth', 'maxheight', 'resize']))
for x in interesting:
    if not any(bad in x.lower() for bad in ['sentry', 'reanimated', 'skia', 'facebook', 'worklet', 'reactnative', 'gesture', 'navigation']):
        print(' ', x)
