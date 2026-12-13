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

hdr = struct.unpack_from("<Q I 20s 24I", data, 0)
vals = hdr[3:]
FUNC_COUNT = vals[2]
def align4(x): return (x + 3) & ~3
pos = 128 + FUNC_COUNT * 12
for cnt, sz in [(vals[3], 4), (vals[4], 4), (vals[5], 4), (vals[6], 8), (vals[7], 1),
                (vals[8], 8), (vals[9], 1), (vals[10], 8), (vals[11], 1)]:
    pos = align4(pos) + cnt * sz

b0 = align4(pos)          # size = vals[12] = 458373
b1 = align4(b0 + vals[12]) # size = vals[13] = 140683
b2 = align4(b1 + vals[13]) # size = vals[14] = 8098

def decode_slp(buf, offset, count=12):
    p = offset
    out = []
    while len(out) < count and p < len(buf):
        tag = buf[p]; p += 1
        typ = (tag >> 4) & 7
        if tag & 0x80:
            n = ((tag & 0x0f) << 8) | buf[p]; p += 1
        else:
            n = tag & 0x0f
        if n == 0: break
        for _ in range(n):
            if len(out) >= count: break
            if typ == 0: out.append(None)
            elif typ == 1: out.append(True)
            elif typ == 2: out.append(False)
            elif typ == 3: out.append(struct.unpack_from("<d", buf, p)[0]); p += 8
            elif typ == 4:
                sid = struct.unpack_from("<I", buf, p)[0]; p += 4
                out.append(strings.get(sid, f"?{sid}"))
            elif typ == 5:
                sid = struct.unpack_from("<H", buf, p)[0]; p += 2
                out.append(strings.get(sid, f"?{sid}"))
            elif typ == 6:
                sid = buf[p]; p += 1
                out.append(strings.get(sid, f"?{sid}"))
            elif typ == 7: out.append(struct.unpack_from("<i", buf, p)[0]); p += 4
    return out

# Check which buffer (b0, b1, b2) holds the keys vs vals!
print("Test b0 @ 0x06d6e5:", decode_slp(data[b0:b0+vals[12]], 0x06d6e5, 6))
print("Test b1 @ 0x119f:", decode_slp(data[b1:b1+vals[13]], 0x119f, 6))
print("Test b2 @ 0x119f:", decode_slp(data[b2:b2+vals[14]], 0x119f, 6))

# Check raw bytes at b0+0x06d6e5 and b1+0x119f and b2+0x119f
print("raw b0@0x06d6e5:", data[b0+0x06d6e5:b0+0x06d6e5+24].hex())
print("raw b1@0x119f:", data[b1+0x119f:b1+0x119f+24].hex())
print("raw b2@0x119f:", data[b2+0x119f:b2+0x119f+24].hex())

# Actually let's check strings for space_cloud action candidates!
print("\n=== CANDIDATE space_cloud ACTIONS IN STRINGS ===")
for sid, s in strings.items():
    if any(k in s for k in ["invite", "member", "promote", "space_", "_space", "sync", "push", "pull"]):
        if len(s) < 60 and " " not in s and "." not in s and "/" not in s and not s.startswith("use"):
            if any(w in s for w in ["invite", "promote", "leave", "delete", "remove", "list", "push", "pull", "space"]):
                print(f"  [{sid}] {s}")
