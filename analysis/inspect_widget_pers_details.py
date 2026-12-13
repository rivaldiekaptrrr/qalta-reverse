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
    print(f"\n--- func[{fid}] '{strings.get(fsid, '?')}' (sz={sz}) ---")
    for pos in range(len(bc) - 3):
        op = bc[pos]
        if op == 0x91 and pos + 5 < len(bc) and bc[pos+1] < 48:
            val = struct.unpack_from("<I", bc, pos+2)[0]
            if 10 <= val < len(strings): print(f"  @{pos:4d} S32 [{val}] {strings[val][:140]!r}")
        elif op == 0x90 and bc[pos+1] < 48:
            val = struct.unpack_from("<H", bc, pos+2)[0]
            if 10 <= val < len(strings): print(f"  @{pos:4d} S16 [{val}] {strings[val][:140]!r}")
        elif op == 0x45 and pos + 5 < len(bc) and bc[pos+1] < 48 and bc[pos+2] < 48:
            val = struct.unpack_from("<H", bc, pos+4)[0]
            if 10 <= val < len(strings): print(f"  @{pos:4d} G16 [{val}] {strings[val][:140]!r}")

for fid in [1395, 5869, 36826, 39506, 52616, 52665, 21614, 21615, 32285]:
    scan_func(fid)

# Also check functions around 36723..36778 (chart PNG generation for SpendingComparisonWidget) and ThemeField / HomeButtonsField
for sid, lbl in [(49748, "HomeButtonsField"), (47849, "ThemeField"), (47603, "CurrencySymbolEditor")]:
    pat = struct.pack("<H", sid)
    hits = [fid for fid, off, sz, _ in funcs if sz < 3000 and pat in data[off:off+sz] and fid != 35217]
    print(f"\n[{sid}] {lbl} -> {hits}")
    for fid in hits[:4]:
        scan_func(fid)

# Check chart PNG filenames / Skia chart renderer near 36722..36778
for fid in range(36723, 36779):
    _, off, sz, fsid = funcs[fid]
    if sz > 100:
        print(f"  widget helper func[{fid}] '{strings.get(fsid, '?')}' sz={sz}")
