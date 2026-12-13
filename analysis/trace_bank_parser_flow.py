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

def scan_all_refs(fid):
    _, off, sz, fsid = funcs[fid]
    bc = data[off:off+sz]
    print(f"\n--- func[{fid}] '{strings.get(fsid, '?')}' (sz={sz}) ---")
    for pos in range(len(bc) - 3):
        op = bc[pos]
        if op == 0x91 and pos + 5 < len(bc) and bc[pos+1] < 64:
            val = struct.unpack_from("<I", bc, pos+2)[0]
            if 1 <= val < len(strings): print(f"  @{pos:4d} S32 [{val}] {strings[val][:140]!r}")
        elif op == 0x90 and bc[pos+1] < 64:
            val = struct.unpack_from("<H", bc, pos+2)[0]
            if 1 <= val < len(strings): print(f"  @{pos:4d} S16 [{val}] {strings[val][:140]!r}")
        elif op == 0x45 and pos + 5 < len(bc) and bc[pos+1] < 64 and bc[pos+2] < 64:
            val = struct.unpack_from("<H", bc, pos+4)[0]
            if 1 <= val < len(strings): print(f"  @{pos:4d} G16 [{val}] {strings[val][:140]!r}")

# Check callers/occurrences of bankNotificationKey (38070) in smaller functions (< 8000 bytes)
pat_key = struct.pack("<H", 38070)
print("=== SMALL FUNCS WITH bankNotificationKey (38070) ===")
for fid, off, sz, fsid in funcs:
    if sz < 8000 and pat_key in data[off:off+sz]:
        scan_all_refs(fid)

# Also inspect func[49166..49172] and func[52359] and check func[34041] 32-bit SIDs (like 102973, 102974, 102975, 102976)!
print("\n=== FUNCTIONS REFERENCING 102973..102976 ===")
for sid in [102973, 102974, 102975, 102976]:
    pat = struct.pack("<I", sid)
    hits = [(fid, strings.get(fsid, "?"), sz) for fid, off, sz, fsid in funcs if pat in data[off:off+sz]]
    print(f"  [{sid}] {strings[sid][:60]!r} -> {hits}")
