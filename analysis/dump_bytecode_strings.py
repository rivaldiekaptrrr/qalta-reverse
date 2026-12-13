import struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
idx = data.find(b'Arraysr-Cyrl-XK')
ov_start = idx - 1010 * 8
se_start = ov_start - 118097 * 4

def get_str(sid):
    if sid >= 118097: return None
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF:
        if off >= 1010: return None
        off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    if off + (ln*2 if u16 else ln) > 3060000: return None
    raw = data[idx+off : idx+off+(ln*2 if u16 else ln)]
    return raw.decode('utf-16-le' if u16 else 'ascii', errors='ignore')

# Also check entries around vxlheojdtnvspecwxkbx (rel=581810) and functionsUrl (abs=1611691)
print('Checking bytes 1611600..1611750:', data[1611600:1611750])

# Scan bytecode region (4688154 .. 13547020) for 16-bit LE occurrences of key String IDs!
targets = {
    'prepareScanFile': 20031,
    'AiCaptureQueue': 12605,
    'handleAiServerLimit': 19454,
    'startScanGeneration': 20899,
    'dismissToHomeForSharedScan': 52194,
    'setSharedFileScanActive': 9439,
    'shouldSplitReceiptIntoItems': 4182,
}

bc_start, bc_end = 4688154, 13547020
for name, sid in targets.items():
    pat = struct.pack('<H', sid)
    pos = bc_start
    hits = []
    while len(hits) < 6:
        p = data.find(pat, pos, bc_end)
        if p == -1: break
        hits.append(p)
        pos = p + 2
    print(f'\n=== {name} (sid={sid}) hits: {hits} ===')
    for h in hits[:3]:
        # Print readable strings whose 16-bit ID appears within [h-120, h+120]
        # Filter to strings of len >= 4 that look like JS identifiers/URLs/paths/messages
        found_strs = []
        for o in range(max(bc_start, h-120), min(bc_end-2, h+120), 1):
            cand = struct.unpack_from('<H', data, o)[0]
            if cand > 100:
                s = get_str(cand)
                if s and 3 <= len(s) <= 80 and all(32 <= ord(c) < 127 for c in s):
                    if not any(b in s for b in ['Latn', 'Cyrl', 'Arab', 'Deva', 'simple_']):
                        found_strs.append((o - h, cand, s))
        # Deduplicate keeping first occurrence
        seen = set()
        clean = []
        for delta, cid, s in found_strs:
            if s not in seen and any(c.isalpha() for c in s):
                seen.add(s)
                clean.append(f'{delta:+d}:{s}')
        print(f'  @{h}:', ' | '.join(clean[:30]))
