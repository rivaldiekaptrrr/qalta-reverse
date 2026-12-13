import struct

# 1. Inspect DEX classes under Lexpo/modules/ in classes2.dex & classes.dex
for dp in [r"c:\Rivaldi\qalta-reverse\Qalta_extracted\classes.dex", r"c:\Rivaldi\qalta-reverse\Qalta_extracted\classes2.dex"]:
    with open(dp, "rb") as f:
        d = f.read()
    s_cnt, s_off = struct.unpack_from("<II", d, 56)
    t_cnt, t_off = struct.unpack_from("<II", d, 64)
    c_cnt, c_off = struct.unpack_from("<II", d, 96)
    def get_str(idx):
        off = struct.unpack_from("<I", d, s_off + idx * 4)[0]
        p = off + 1
        while d[p - 1] & 0x80: p += 1
        return d[p:d.find(b"\x00", p)].decode("utf-8", errors="replace")
    expo_pkgs = set()
    for i in range(c_cnt):
        tidx = struct.unpack_from("<I", d, c_off + i * 32)[0]
        sidx = struct.unpack_from("<I", d, t_off + tidx * 4)[0]
        cn = get_str(sidx)
        if cn.startswith("Lexpo/modules/") and not cn.startswith("Lexpo/modules/kotlin") and not cn.startswith("Lexpo/modules/core") and not cn.startswith("Lexpo/modules/interfaces"):
            parts = cn.split("/")
            pkg = "/".join(parts[:4])
            if any(k in cn.lower() for k in ["qalta", "bank", "notif", "shortcut", "widget"]):
                expo_pkgs.add(cn)
    print(f"=== {dp} ===")
    for x in sorted(expo_pkgs):
        print(" ", x)

# 2. Inspect Hermes JS functions referencing bankNotifications (42572) and func[62335..62348] and AndroidBankNotifications
BUNDLE = r"c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle"
STRINGS_FILE = r"c:\Rivaldi\qalta-reverse\analysis\hbc_strings_exact.txt"
with open(BUNDLE, "rb") as f: data = f.read()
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

pat_bn = struct.pack("<H", 42572)
print("\n=== ALL SMALL FUNCS WITH 'bankNotifications' (42572) ===")
bn_fids = []
for fid, off, sz, fsid in funcs:
    if sz < 16000 and pat_bn in data[off:off+sz]:
        bn_fids.append(fid)
        print(f"  func[{fid}] '{strings.get(fsid, '?')}' sz={sz}")

for fid in bn_fids:
    scan_func(fid)
