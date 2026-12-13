import struct

BUNDLE = r"c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle"
STRINGS_FILE = r"c:\Rivaldi\qalta-reverse\analysis\hbc_strings_exact.txt"
with open(BUNDLE, "rb") as f: data = f.read()
strings = {}
with open(STRINGS_FILE, "rb") as f:
    for raw in f:
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        idx = line.find(": ")
        if idx > 0 and line[:idx].isdigit(): strings[int(line[:idx])] = line[idx + 2:]

FUNC_COUNT = 62447
funcs = []
for fid in range(FUNC_COUNT):
    base = 128 + fid * 12
    w0, w1, w2 = struct.unpack_from("<III", data, base)
    if (w2 >> 29) & 1:
        o = struct.unpack_from("<9I", data, w0 & 0x1FFFFFF)
        funcs.append((fid, o[0], o[3], o[4]))
    else:
        funcs.append((fid, w0 & 0x1FFFFFF, w1 & 0x7FFF, (w1 >> 15) & 0x1FFFF))

def scan_func(fid):
    _, off, sz, fsid = funcs[fid]
    bc = data[off:off+sz]
    hits = []
    for pos in range(len(bc) - 3):
        op = bc[pos]
        if op == 0x91 and pos + 5 < len(bc) and bc[pos+1] < 64:
            val = struct.unpack_from("<I", bc, pos+2)[0]
            if 10 <= val < len(strings): hits.append((pos, "S32", val, strings[val]))
        elif op == 0x90 and bc[pos+1] < 64:
            val = struct.unpack_from("<H", bc, pos+2)[0]
            if 10 <= val < len(strings): hits.append((pos, "S16", val, strings[val]))
        elif op == 0x45 and pos + 5 < len(bc) and bc[pos+1] < 64 and bc[pos+2] < 64:
            val = struct.unpack_from("<H", bc, pos+4)[0]
            if 10 <= val < len(strings): hits.append((pos, "G16", val, strings[val]))
    print(f"\n--- func[{fid}] '{strings.get(fsid, '?')}' (sz={sz}) ---")
    for pos, kind, val, s in hits:
        print(f"  @{pos:4d} {kind} [{val}] {s[:140]!r}")

# Check module definitions for SPEECH_METERING_THRESHOLD (52427) & CLOUD_SPEECH_LOCALE (55694)
for sid, label in [(52427, "SPEECH_METERING_THRESHOLD"), (55694, "CLOUD_SPEECH_LOCALE"), (41248, "SPEECH_ONSET_DEBOUNCE_MS")]:
    pat = struct.pack("<H", sid)
    hits = [fid for fid, off, sz, _ in funcs if sz < 4000 and pat in data[off:off+sz]]
    print(f"SID {sid} ({label}): {hits}")
    for fid in hits:
        if fid not in (33564, 33865):
            scan_func(fid)

# Also inspect func[48940..48956], func[57315..57342], func[33505..33512], func[33572..33578], func[30678], func[33846..33868]
for fid in [48943, 48946, 48947, 48948, 48950, 48951, 48952, 57328, 57329, 57330, 57331, 57332, 57333, 57335, 57336, 57337, 30678, 33850, 33867]:
    scan_func(fid)
