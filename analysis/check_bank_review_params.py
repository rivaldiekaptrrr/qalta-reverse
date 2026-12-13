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

# Check func[5238], func[49166..49178]
FUNC_COUNT = 62447
for fid in [5238, 49168, 49169, 49170, 49172, 49173, 49174, 49175]:
    base = 128 + fid * 12
    w0, w1, w2 = struct.unpack_from("<III", data, base)
    o = struct.unpack_from("<9I", data, w0 & 0x1FFFFFF) if (w2>>29)&1 else (w0&0x1FFFFFF,0,0,w1&0x7FFF,(w1>>15)&0x1FFFF)
    bc = data[o[0]:o[0]+o[3]]
    print(f"\nfunc[{fid}] '{strings.get(o[4],'?')}' sz={o[3]} hex={bc.hex()}")
    for p in range(len(bc)-3):
        if bc[p] == 0x91 and p+5<len(bc) and bc[p+1]<48:
            v = struct.unpack_from("<I", bc, p+2)[0]
            if 10 <= v < len(strings): print(f"  @{p} S32 [{v}] {strings[v]!r}")
        elif bc[p] == 0x90 and bc[p+1]<48:
            v = struct.unpack_from("<H", bc, p+2)[0]
            if 10 <= v < len(strings): print(f"  @{p} S16 [{v}] {strings[v]!r}")
        elif bc[p] == 0x45 and p+5<len(bc) and bc[p+1]<48 and bc[p+2]<48:
            v = struct.unpack_from("<H", bc, p+4)[0]
            if 10 <= v < len(strings): print(f"  @{p} G16 [{v}] {strings[v]!r}")

# Search strings for 'bankNotificationKey' (38070) in SLP key buffer (around 4900000..5150000) to see Review navigation params!
pat = struct.pack("<H", 38070)
idx = 0
print("\n=== SLP OBJECT KEYS CONTAINING bankNotificationKey (38070) ===")
while True:
    pos = data.find(pat, idx, 5150000)
    if pos == -1: break
    if pos >= 4900000:
        print(f"  @{pos}: {data[pos-8:pos+24].hex()}")
    idx = pos + 2
