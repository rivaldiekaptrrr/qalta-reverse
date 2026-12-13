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

# Find all SIDs matching bank notification keywords
kw_sids = {}
for sid, s in strings.items():
    sl = s.lower()
    if any(k in sl for k in ["banknotif", "bank_push", "qaltabank", "notificationlistener", "pending_bank", "pendingbank", "detected_notif", "parsed_notif"]):
        kw_sids[sid] = s
        print(f"SID [{sid}]: {s!r}")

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

print("\n=== FUNCTIONS REFERENCING TARGET SIDS ===")
for sid, label in kw_sids.items():
    pat = struct.pack("<I", sid) if sid >= 65536 else struct.pack("<H", sid)
    hits = []
    for fid, off, sz, fsid in funcs:
        if sz < 20000 and pat in data[off:off+sz]:
            hits.append((fid, strings.get(fsid, "?"), sz))
    print(f"  [{sid}] {label}: {hits}")
