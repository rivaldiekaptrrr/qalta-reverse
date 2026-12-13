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

for sid, label in [(54528, "resolveAIRecordingOptions"), (60571, "createRecordingOptions"), (95898, "createPlatformRecordingOptions")]:
    pat = struct.pack("<I", sid) if sid >= 65536 else struct.pack("<H", sid)
    hits = [(fid, strings.get(fsid,"?"), sz) for fid, off, sz, fsid in funcs if sz < 5000 and pat in data[off:off+sz]]
    print(f"\n=== [{sid}] {label} -> {hits} ===")
    for fid, fn, sz in hits:
        _, off, sz, _ = funcs[fid]
        bc = data[off:off+sz]
        print(f"  func[{fid}] '{fn}' hex={bc.hex()}")
        for p in range(len(bc)-3):
            op = bc[p]
            if op == 0x91 and p+5<len(bc) and bc[p+1]<48:
                v = struct.unpack_from("<I", bc, p+2)[0]
                if 10 <= v < len(strings): print(f"    @{p} S32 [{v}] {strings[v]!r}")
            elif op == 0x90 and bc[p+1]<48:
                v = struct.unpack_from("<H", bc, p+2)[0]
                if 10 <= v < len(strings): print(f"    @{p} S16 [{v}] {strings[v]!r}")
            elif op == 0x45 and p+5<len(bc) and bc[p+1]<48 and bc[p+2]<48:
                v = struct.unpack_from("<H", bc, p+4)[0]
                if 10 <= v < len(strings): print(f"    @{p} G16 [{v}] {strings[v]!r}")
            elif op == 0x94 and bc[p+1]<48 and p+2<len(bc):
                print(f"    @{p} U8={bc[p+2]}")
            elif op == 0x95 and bc[p+1]<48 and p+5<len(bc):
                print(f"    @{p} I32={struct.unpack_from('<i', bc, p+2)[0]}")

# Also check functions with 'speechLanguage' (46406) or 'trimPcmWav' (47749) under 1500 bytes
for sid, label in [(47749, "trimPcmWav"), (46406, "speechLanguage")]:
    pat = struct.pack("<H", sid)
    hits = [(fid, strings.get(fsid,"?"), sz) for fid, off, sz, fsid in funcs if sz < 1200 and pat in data[off:off+sz]]
    print(f"\n=== [{sid}] {label} (<1200b) -> {hits[:20]} (total {len(hits)}) ===")
