import struct

# 1. Inspect func[34041], func[49160..49175], and any function referencing parseBankExpense (63758)
# Also decode the RegExp table in index.android.bundle to see exact regexes used by parseBankExpense!!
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
            if 1 <= val < len(strings): hits.append((pos, "S32", val, strings[val]))
        elif op == 0x90 and bc[pos+1] < 64:
            val = struct.unpack_from("<H", bc, pos+2)[0]
            if 1 <= val < len(strings): hits.append((pos, "S16", val, strings[val]))
        elif op == 0x45 and pos + 5 < len(bc) and bc[pos+1] < 64 and bc[pos+2] < 64:
            val = struct.unpack_from("<H", bc, pos+4)[0]
            if 1 <= val < len(strings): hits.append((pos, "G16", val, strings[val]))
    print(f"\n--- func[{fid}] '{strings.get(fsid, '?')}' (sz={sz}) ---")
    print("  hex:", bc.hex()[:240])
    for pos, kind, val, s in hits:
        print(f"  @{pos:4d} {kind} [{val}] {s[:140]!r}")

for fid in [34041, 49159, 49160, 49161, 49162, 49163, 49166, 49169, 49170, 49171, 60158, 60159, 60160, 60161, 60162, 60163, 60164]:
    scan_func(fid)

# Search ALL strings referencing currency symbols/keywords or bank regex patterns near parseBankExpense
# Also search strings for QaltaBankNotifications methods (e.g. getInstalledApps, getSelectedPackages, setSelectedPackages, isListenerEnabled, getNotifications, etc.)
print("\n=== CANDIDATE NATIVE MODULE METHODS FOR QaltaBankNotifications ===")
for sid, s in strings.items():
    if any(k in s for k in ["Listener", "NotificationAccess", "InstalledApps", "SelectedPackages", "PendingNotifications", "BankNotifications"]):
        if len(s) < 100:
            print(f"  [{sid}] {s!r}")
