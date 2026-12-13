import re

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
# Search whole bundle for readable strings around key terms (not just assuming 1634024)
# Let's find where stringStorage actually starts/ends by finding 'vxlheojdtnvspecwxkbx'
vpos = data.find(b'vxlheojdtnvspecwxkbx')
print('vxlheojdtnvspecwxkbx at:', vpos)
print('context:', data[vpos-120:vpos+160])

# Search for all occurrences of b'functions' in string area (1600000..4700000)
sbuf = data[1600000:4700000]
print('\n=== "functions" in stringStorage ===')
for m in re.finditer(rb'[a-zA-Z0-9_./:-]{0,30}functions[a-zA-Z0-9_./:-]{0,40}', sbuf):
    txt = m.group(0).decode('ascii', 'ignore')
    if any(k in txt.lower() for k in ['supabase', 'invoke', 'v1', 'parse', 'scan', 'receipt', 'edge', 'ai', 'doc', 'voice', 'bank', 'qalta', 'http']):
        print(' ', txt)

print('\n=== "invoke" in stringStorage ===')
for m in re.finditer(rb'[a-zA-Z0-9_./:-]{0,30}invoke[a-zA-Z0-9_./:-]{0,40}', sbuf):
    txt = m.group(0).decode('ascii', 'ignore')
    if not any(x in txt for x in ['Siri', 'Shortcut', 'Method', 'Callback', 'Command', 'Turbo', 'Native', 'Handler']):
        print(' ', txt)

print('\n=== English UI strings related to receipt / scan / share / photo / pdf / split / qris / bank ===')
for pat in [
    rb'Scan receipts[^"\x00]{0,120}',
    rb'Split[^"\x00]{0,80}receipt[^"\x00]{0,80}',
    rb'[Ss]ingle transaction[^"\x00]{0,80}',
    rb'[Ll]ine items[^"\x00]{0,80}',
    rb'Could not extract[^"\x00]{0,100}',
    rb'Could not read[^"\x00]{0,100}',
    rb'Document too long[^"\x00]{0,100}',
    rb'Try another photo[^"\x00]{0,100}',
    rb'Enter manually[^"\x00]{0,100}',
    rb'Preparing[^"\x00]{0,80}',
    rb'Unsupported[^"\x00]{0,80}',
    rb'Scan with Qalta[^"\x00]{0,80}',
    rb'receipt, bill or document[^"\x00]{0,120}',
    rb'photo of a receipt[^"\x00]{0,120}',
    rb'Scan a receipt[^"\x00]{0,120}',
]:
    hits = sorted(set(m.decode('ascii', 'ignore') for m in re.findall(pat, sbuf)))
    if hits:
        print(f'Pattern {pat.decode("ascii","ignore")}:')
        for h in hits[:10]:
            print('  ->', h)

# Search for all API/edge-function-like strings near 'edge-function' or 'parse' or 'analyze' or 'extract' or 'transcribe'
print('\n=== Kebab-case API/function names ===')
for m in re.finditer(rb'[a-z][a-z0-9]+-[a-z0-9-]+', sbuf):
    s = m.group(0).decode('ascii', 'ignore')
    if any(s.startswith(p) for p in ['parse-', 'scan-', 'extract-', 'analyze-', 'process-', 'split-', 'ocr-', 'ai-', 'voice-', 'transcribe-', 'receipt-', 'document-', 'bank-', 'import-', 'qalta-']):
        print(' ', s)
