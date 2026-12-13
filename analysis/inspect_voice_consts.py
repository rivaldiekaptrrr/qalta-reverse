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

def get_bc(fid):
    base = 128 + fid * 12
    w0, w1, w2 = struct.unpack_from("<III", data, base)
    o = struct.unpack_from("<9I", data, w0 & 0x1FFFFFF) if (w2>>29)&1 else (w0&0x1FFFFFF,0,0,w1&0x7FFF,(w1>>15)&0x1FFFF)
    return data[o[0]:o[0]+o[3]], strings.get(o[4], "?")

for fid in [5044, 33490, 33577, 48942, 48944, 57332, 57337]:
    bc, fn = get_bc(fid)
    print(f"\nfunc[{fid}] '{fn}' sz={len(bc)} hex={bc.hex()}")
    for p in range(len(bc)-3):
        op = bc[p]
        if op == 0x91 and p+5<len(bc) and bc[p+1]<48:
            v = struct.unpack_from("<I", bc, p+2)[0]
            if 10 <= v < len(strings): print(f"  @{p} S32 [{v}] {strings[v]!r}")
        elif op == 0x90 and bc[p+1]<48:
            v = struct.unpack_from("<H", bc, p+2)[0]
            if 10 <= v < len(strings): print(f"  @{p} S16 [{v}] {strings[v]!r}")
        elif op == 0x45 and p+5<len(bc) and bc[p+1]<48 and bc[p+2]<48:
            v = struct.unpack_from("<H", bc, p+4)[0]
            if 10 <= v < len(strings): print(f"  @{p} G16 [{v}] {strings[v]!r}")
        elif op == 0x94 and bc[p+1]<48 and p+2<len(bc): # LoadConstUInt8
            print(f"  @{p} U8={bc[p+2]}")
        elif op == 0x95 and bc[p+1]<48 and p+5<len(bc): # LoadConstInt
            print(f"  @{p} I32={struct.unpack_from('<i', bc, p+2)[0]}")
        elif op == 0x96 and bc[p+1]<48 and p+9<len(bc): # LoadConstDouble
            print(f"  @{p} F64={struct.unpack_from('<d', bc, p+2)[0]}")
