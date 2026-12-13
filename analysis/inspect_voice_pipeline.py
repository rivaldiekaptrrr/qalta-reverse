import struct

BUNDLE = r"c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle"
STRINGS_FILE = r"c:\Rivaldi\qalta-reverse\analysis\hbc_strings_exact.txt"

with open(BUNDLE, "rb") as f:
    data = f.read()

strings = {}
with open(STRINGS_FILE, "rb") as f:
    for raw in f:
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        idx = line.find(": ")
        if idx > 0 and line[:idx].isdigit():
            strings[int(line[:idx])] = line[idx + 2:]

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

fids = [
    33465, 33489, 33490, 33492, 33564, 33575, 33576, 33577,
    33858, 33859, 33865, 35371, 36427,
    48942, 48944, 48945, 49005,
    57324, 57325, 57326, 57327, 57334, 57338, 57340,
    60139, 60143, 60144, 60145, 60146, 60157
]
for fid in fids:
    scan_func(fid)
