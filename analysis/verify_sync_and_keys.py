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
        if n == 0: break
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

# Wait: 4743815 had 5b, right before it 4743810 was '00 b4 7b 01 00' -> Wait: 41 b4 7b 01 00? No: 0x41 is 4743810-1?
for off in [4743809, 4743810, 4743815]:
    res, endp = decode_slp_full(off, 30)
    print(f"@{off} -> {res} (end={endp})")

# Wait: in func[2525], offset for SYNC_LEDGER_TABLES is 0x01727f (94847) and SYNC_PUSH_ORDER is 0x0183bc (99260).
# If 4743815 (or 4743810) is at 99260 or 94847 in arr_start, let's check both!
for base_guess in [4743815 - 0x01727f, 4743815 - 0x0183bc, 4743810 - 0x01727f, 4743810 - 0x0183bc]:
    print(f"\nGuess arr_start={base_guess}:")
    print("  @0x01727f:", decode_slp_full(base_guess + 0x01727f, 20)[0])
    print("  @0x0183bc:", decode_slp_full(base_guess + 0x0183bc, 20)[0])

# Also find exact base of objKeyBuffer / objValBuffer by searching where 'action' (0x7ef3) + 'spaceId' (48341 = 0xbd95 -> d5 bc? No 48341 = 0xbcd5 -> d5 bc!) appear!
pat_spaceId = struct.pack("<H", 48341)
p = 4500000
print("\nSearching 'spaceId' (48341 = d5bc) in 4500000..5300000:")
while True:
    hit = data.find(pat_spaceId, p, 5300000)
    if hit == -1: break
    # check if near 'action' (f3 7e)
    window = data[max(4500000, hit-16):hit+16]
    if b"\xf3\x7e" in window:
        print(f"  hit={hit} hex={window.hex()}")
        for start in range(hit - 6, hit - 1):
            seq, _ = decode_slp_full(start, 6)
            if "action" in seq and "spaceId" in seq:
                print(f"    KEY SEQ @{start}: {seq}")
    p = hit + 2
