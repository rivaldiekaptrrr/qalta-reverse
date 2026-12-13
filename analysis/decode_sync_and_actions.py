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

def decode_slp(buf, offset, count=40):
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

ARR_START = 4569868

print("1) Array @ 0x01727f (func 2525, 25 elems):")
print(" ", decode_slp(data, ARR_START + 0x01727f, 25))

print("2) Array @ 0x0183bc (func 2525, 28 elems):")
print(" ", decode_slp(data, ARR_START + 0x0183bc, 28))

print("3) Sequence around 4886625:")
print(" ", decode_slp(data, 4886624, 25))
print("   4886631:", decode_slp(data, 4886631, 20))

print("4) Sequence around 4895580:")
print(" ", decode_slp(data, 4895580, 20))
print("   4895586:", decode_slp(data, 4895586, 20))

print("5) Also check 4665044 (accounts/transactions?) and 4743800:")
print("  4665044:", decode_slp(data, 4665044, 20))
print("  4743810:", decode_slp(data, 4743810, 25))

# Also check ALL URLs / paths in strings that start with '/' or contain 'v1' or 'supabase' or 'qalta' or 'oauth' or 'mcp'
print("\n=== OTHER ENDPOINT-LIKE STRINGS (API paths / RPC / Edge) ===")
for sid, s in strings.items():
    if 3 <= len(s) <= 80:
        if s.startswith(("/v1", "/v2", "/v3", "/functions", "/rest", "/auth", "/oauth", "/mcp", "/api", "/storage", "/realtime")):
            print(f"  [{sid}] {s}")
