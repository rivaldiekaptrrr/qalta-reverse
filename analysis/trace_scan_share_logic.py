import re, struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()

# 1. Find all strings in stringStorage (from 1634024 to 4688154) matching key patterns!
storage_start = data.find(b'Arraysr-Cyrl-XK')
storage_end = storage_start + 3054130
buf = data[storage_start:storage_end]

def show_matches(title, pattern, max_hits=60, ctx_before=40, ctx_after=80):
    print(f'\n=== {title} ===')
    hits = list(re.finditer(pattern, buf))
    print(f'Total hits: {len(hits)}')
    seen = set()
    shown = 0
    for m in hits:
        s = buf[max(0, m.start()-ctx_before):min(len(buf), m.end()+ctx_after)]
        txt = s.decode('ascii', 'ignore').replace('\n', ' ')
        key = m.group(0).decode('ascii', 'ignore')
        if key in seen:
            continue
        seen.add(key)
        print(f'  [{key}] -> {txt}')
        shown += 1
        if shown >= max_hits:
            break

# Search i18n keys for camera, receipt, scan, share, import, bank, ai
show_matches('camera.* i18n keys', rb'camera\.[a-z0-9_.]+', 60, 10, 60)
show_matches('receipt* i18n/keys', rb'[a-z0-9_.]*receipt[a-z0-9_.]*', 60, 15, 60)
show_matches('scan* keys', rb'[a-z0-9_.]*scan_[a-z0-9_.]+', 60, 15, 60)
show_matches('share* / ShareIntent keys', rb'[a-zA-Z0-9_.]*[Ss]hare[Ii]ntent[a-zA-Z0-9_.]*', 40, 20, 60)
show_matches('parse* / extract* / analyze* / edge* functions', rb'(?:parse|extract|analyze|scan|process|detect|split)[A-Z][a-zA-Z0-9_]{3,40}', 80, 10, 50)
show_matches('Supabase / API endpoints', rb'(?:functions/v1/|/api/|vxlheojdtnvspecwxkbx|invoke\(|ai-|parse-|scan-|receipt-)[a-zA-Z0-9_./:-]{0,60}', 60, 20, 60)
show_matches('VisionCamera / ImagePicker / ImageManipulator / Cropper / FileSystem', rb'(?:useCameraDevice|useCameraPermission|takePhoto|launchImageLibrary|launchCamera|manipulateAsync|ImageManipulator|readAsStringAsync|base64|multipart/form-data|FormData)[a-zA-Z0-9_.]*', 40, 20, 60)
