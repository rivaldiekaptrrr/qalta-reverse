import re, struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
storage_start = data.find(b'Arraysr-Cyrl-XK')
storage_end = storage_start + 3054130
buf = data[storage_start:storage_end]

# 1. Print lines 80-180 of steps/183/output.txt
txt = open(r'C:\Users\user\.gemini\antigravity\brain\e65b088c-f37d-4e49-b36d-3de3973bcd01\.system_generated\steps\183\output.txt', 'r', encoding='utf-8', errors='replace').read()
print('=== steps/183 lines 80..180 ===')
for i, l in enumerate(txt.splitlines()[79:180], 80):
    print(f'{i}: {l[:160]}')

# 2. Search kebab-case / snake_case endpoint-like strings in stringStorage
print('\n=== Endpoint-like kebab/snake strings ===')
pats = re.findall(rb'[a-z]{2,15}(?:-[a-z]{2,15}){1,4}', buf)
kws = ('parse', 'scan', 'receipt', 'doc', 'extract', 'ai', 'voice', 'bank', 'ocr', 'transact', 'edge', 'func', 'split', 'photo', 'image', 'pdf', 'csv', 'quota', 'coin', 'credit', 'usage', 'sync', 'space')
cands = sorted(set(m.decode('ascii', 'ignore') for m in pats if any(k in m.decode('ascii', 'ignore') for k in kws)))
for c in cands:
    if not any(bad in c for bad in ['react-', 'expo-', 'sentry-', 'tailwind', 'border-', 'text-', 'bg-', 'flex-', 'font-', 'lucide-', 'simple-', 'android-', 'ios-', 'latn-', 'arab-', 'cyrl-', 'deva-', 'scroll-', 'pointer-', 'align-', 'justify-', 'margin-', 'padding-', 'gap-', 'rounded-', 'shadow-', 'opacity-', 'transition-', 'duration-', 'animate-', 'scale-', 'rotate-', 'translate-']):
        print(' ', c)

# 3. Search resources.arsc for ScanShareAlias label or Qalta strings
arsc = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\resources.arsc', 'rb').read()
u8 = sorted(set(m.decode('utf-8', 'ignore') for m in re.findall(rb'[A-Za-z0-9 .,!?\'/-]{4,60}', arsc) if any(k in m.lower() for k in [b'qalta', b'scan', b'receipt', b'share', b'budget', b'widget'])))
print('\n=== resources.arsc relevant strings ===')
for s in u8[:60]:
    print(' ', s)
