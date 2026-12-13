import struct
import glob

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
            if 10 <= val < len(strings):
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
        print(f"  @{pos:4d} {kind} [{val}] {s[:140]!r}")

for fid in [2513, 4643, 4887, 4888, 4889, 5237, 33970, 40115, 49523, 62338]:
    scan_func(fid)

# Scan DEX files for expo/modules/qaltabanknotifications classes
print("\n=== SCANNING DEX FILES FOR qaltabanknotifications ===")
for dex_path in sorted(glob.glob(r"c:\Rivaldi\qalta-reverse\Qalta_extracted\classes*.dex")):
    with open(dex_path, "rb") as df:
        d = df.read()
    if b"qaltabanknotifications" in d:
        print("FOUND in:", dex_path, "size:", len(d))
        # Parse DEX string_ids and class_defs
        string_ids_size, string_ids_off = struct.unpack_from("<II", d, 56)
        type_ids_size, type_ids_off = struct.unpack_from("<II", d, 64)
        proto_ids_size, proto_ids_off = struct.unpack_from("<II", d, 72)
        field_ids_size, field_ids_off = struct.unpack_from("<II", d, 80)
        method_ids_size, method_ids_off = struct.unpack_from("<II", d, 88)
        class_defs_size, class_defs_off = struct.unpack_from("<II", d, 96)

        def read_uleb128(buf, p):
            res = 0
            shift = 0
            while True:
                b = buf[p]; p += 1
                res |= (b & 0x7f) << shift
                if not (b & 0x80):
                    return res, p
                shift += 7

        def get_str(idx):
            off = struct.unpack_from("<I", d, string_ids_off + idx * 4)[0]
            _, p = read_uleb128(d, off)
            end = d.find(b"\x00", p)
            return d[p:end].decode("utf-8", errors="replace")

        def get_type(idx):
            sidx = struct.unpack_from("<I", d, type_ids_off + idx * 4)[0]
            return get_str(sidx)

        for i in range(class_defs_size):
            c = struct.unpack_from("<8I", d, class_defs_off + i * 32)
            cname = get_type(c[0])
            if "qaltabanknotifications" in cname or "BankNotification" in cname:
                super_name = get_type(c[2]) if c[2] != 0xFFFFFFFF else ""
                print(f"  CLASS {cname} extends {super_name} (class_data_off={c[6]})")
                if c[6] != 0:
                    p = c[6]
                    sf, p = read_uleb128(d, p)
                    inf, p = read_uleb128(d, p)
                    dm, p = read_uleb128(d, p)
                    vm, p = read_uleb128(d, p)
                    fidx = 0
                    for label, cnt in [("static_field", sf), ("inst_field", inf)]:
                        fidx = 0
                        for _ in range(cnt):
                            diff, p = read_uleb128(d, p)
                            acc, p = read_uleb128(d, p)
                            fidx += diff
                            fc_idx, ft_idx, fn_idx = struct.unpack_from("<HHI", d, field_ids_off + fidx * 8)
                            print(f"    {label}: {get_str(fn_idx)} : {get_type(ft_idx)}")
                    for label, cnt in [("direct_method", dm), ("virtual_method", vm)]:
                        midx = 0
                        for _ in range(cnt):
                            diff, p = read_uleb128(d, p)
                            acc, p = read_uleb128(d, p)
                            coff, p = read_uleb128(d, p)
                            midx += diff
                            mc_idx, mp_idx, mn_idx = struct.unpack_from("<HHI", d, method_ids_off + midx * 8)
                            print(f"    {label}: {get_str(mn_idx)} (code_off={coff})")
