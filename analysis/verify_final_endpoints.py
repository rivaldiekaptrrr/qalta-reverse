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

# Decode exact SLP stream from offset (Hermes SerializedLiteralGenerator):
# tag & 0x80: length is ((tag & 0x0f) << 8) | next_byte; typ = (tag >> 4) & 7
# else: length is tag & 0x0f; typ = (tag >> 4) & 7
def decode_slp_full(pos, max_elems=60):
    p = pos
    out = []
    while len(out) < max_elems:
        tag = data[p]; p += 1
        typ = (tag >> 4) & 7
        if tag & 0x80:
            n = ((tag & 0x0f) << 8) | data[p]; p += 1
        else:
            n = tag & 0x0f
        if n == 0:
            break
        for _ in range(n):
            if len(out) >= max_elems: break
            if typ == 0: out.append(None)
            elif typ == 1: out.append(True)
            elif typ == 2: out.append(False)
            elif typ == 3: out.append(struct.unpack_from("<d", data, p)[0]); p += 8
            elif typ == 4:
                sid = struct.unpack_from("<I", data, p)[0]; p += 4
                out.append(strings.get(sid, f"?{sid}"))
            elif typ == 5:
                sid = struct.unpack_from("<H", data, p)[0]; p += 2
                out.append(strings.get(sid, f"?{sid}"))
            elif typ == 6:
                sid = data[p]; p += 1
                out.append(strings.get(sid, f"?{sid}"))
            elif typ == 7: out.append(struct.unpack_from("<i", data, p)[0]); p += 4
    return out, p

# Note: 0x01727f in func 2525! If 4743822 is SYNC_LEDGER_TABLES (or SYNC_PUSH_ORDER), what is 4743822 - 0x01727f?
# Wait: 4743822 - 94847 = 4648975! Let's check 4743817 (`41 b4 7b 01 00`?) and 4665044 and 4743822!
print("=== SYNC TABLES AT 4743822 ===")
res, endp = decode_slp_full(4743822, 30)
print("  4743822:", res)
print("  Wait what starts before 4743822? At 4743817:", decode_slp_full(4743817, 30)[0])

# Also check func[56736] and func[56738] and func[3829] and func[57136..57138] and func[57498] and func[57517..57518]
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
            if 1 <= val < len(strings):
                hits.append((pos, "S32", val, strings[val]))
        elif op == 0x90 and bc[pos+1] < 64:
            val = struct.unpack_from("<H", bc, pos+2)[0]
            if 10 <= val < len(strings):
                hits.append((pos, "S16", val, strings[val]))
        elif op == 0x45 and pos + 5 < len(bc) and bc[pos+1] < 64 and bc[pos+2] < 64:
            val = struct.unpack_from("<H", bc, pos+4)[0]
            if 10 <= val < len(strings):
                hits.append((pos, "G16", val, strings[val]))
    print(f"\n--- func[{fid}] '{strings.get(fsid, '?')}' (sz={sz}) ---")
    for pos, kind, val, s in hits:
        print(f"  @{pos:4d} {kind} [{val}] {s[:120]!r}")

for fid in [3829, 56736, 56738, 57136, 57137, 57498, 57517, 57518, 58157, 56731, 56732, 56733, 56734]:
    scan_func(fid)

# Also check where 'openai' (84426) or '/functions/v1' or 'space_cloud' (72141) appear in ALL functions >= 30000
# Wait: earlier we found 'functions' + 'invoke' ONLY in 56739, 57602, 61590!
# What about 'delete_space' or 'leave_space' in SLP? Check 'action' in objValBuffer (near 4886630 and 4895586)
print("\n=== SCANNING AROUND 4886624..4886720 & 4895580..4895660 FOR EXACT STRINGS ===")
for start in [4886624, 4895580]:
    # try scanning every offset +0..+8
    for d in range(8):
        seq, _ = decode_slp_full(start + d, 20)
        if any(isinstance(x, str) for x in seq):
            print(f"  @{start+d}: {seq}")
            break
