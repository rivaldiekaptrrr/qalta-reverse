import struct, re

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
idx = data.find(b'Arraysr-Cyrl-XK')
ov_start = idx - 1010 * 8
se_start = ov_start - 118097 * 4

# Find exact byte offset of key strings in stringStorage
# Note: we know SmallStringTableEntry encodes offset ~ (abs_pos - idx)
# Let's check for each target string, which sid in se_start..ov_start has offset closest to (abs_pos - idx)
targets = [
    b'prepareImageForVision',
    b'prepareScanFile',
    b'getScanFileKind',
    b'ensureReadableScanFileUri',
    b'getReadableScanFileUri',
    b'captureReceiptPhoto',
    b'shouldSplitReceiptIntoItems',
    b'AiCaptureQueue',
    b'AiQueue',
    b'functionsUrl',
    b'handleAiServerLimit',
    b'startScanGeneration',
    b'dismissToHomeForSharedScan',
    b'isSharedFileScanActive',
    b'setSharedFileScanActive',
    b'getSharedFileRedirectPath',
    b'useSharedFileScanListener',
    b'setIncomingSharedScanPath',
    b'vxlheojdtnvspecwxkbx',
    b'edge-function',
]

# Build index of (off, sid, ln, u16)
entries = []
for sid in range(118097):
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF:
        off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    entries.append((off, sid, ln, u16))

for t in targets:
    p = data.find(t, 1600000)
    if p == -1: continue
    rel = p - idx
    # Find entries whose [off, off+ln] covers rel or is within +-10 bytes
    matches = [(sid, off, ln, data[idx+off:idx+off+ln]) for (off, sid, ln, u16) in entries if not u16 and off <= rel + 10 and off + ln >= rel + len(t) - 10]
    print(f'{t.decode()} (abs={p}, rel={rel}): matches={[(m[0], m[1], m[2]) for m in matches[:3]]}')
    if matches:
        sid = matches[0][0]
        # Search for 32-bit LE sid or 16-bit LE sid in 4.7M..13.5M? Wait let's check both!
        b16 = struct.pack('<H', sid) if sid < 65536 else None
        b32 = struct.pack('<I', sid)
        c32 = data.count(b32, 4688154, 15426840)
        c16 = data.count(b16, 4688154, 15426840) if b16 else 0
        print(f'   sid={sid} bytecode hits: 32bit={c32}, 16bit={c16}')
