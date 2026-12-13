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

def scan_func(fid):
    _, off, sz, fsid = funcs[fid]
    bc = data[off:off+sz]
    hits = []
    for pos in range(len(bc) - 3):
        op = bc[pos]
        if op == 0x91 and pos + 5 < len(bc) and bc[pos+1] < 48:
            val = struct.unpack_from("<I", bc, pos+2)[0]
            if 10 <= val < len(strings): hits.append((pos, "S32", val, strings[val]))
        elif op == 0x90 and bc[pos+1] < 48:
            val = struct.unpack_from("<H", bc, pos+2)[0]
            if 10 <= val < len(strings): hits.append((pos, "S16", val, strings[val]))
        elif op == 0x45 and pos + 5 < len(bc) and bc[pos+1] < 48 and bc[pos+2] < 48:
            val = struct.unpack_from("<H", bc, pos+4)[0]
            if 10 <= val < len(strings): hits.append((pos, "G16", val, strings[val]))
    print(f"\n--- func[{fid}] '{strings.get(fsid, '?')}' (sz={sz}) ---")
    for pos, kind, val, s in hits:
        print(f"  @{pos:4d} {kind} [{val}] {s[:140]!r}")

# Inspect personalization functions:
# SettingsScreen (35217), home-buttons.tsx (36434), CustomIcon*, CurrencySymbolEditor, coinMetal, accentColor
pers_fids = []
for fid, off, sz, fsid in funcs:
    fn = strings.get(fsid, "")
    fl = fn.lower()
    if sz > 30 and sz < 6000 and any(k in fl for k in [
        "accent", "coinmetal", "profileavatar", "currencysymbol", "homebuttons", "homeaddbutton",
        "customicon", "appearance", "theme", "colorscheme", "settingsscreen"
    ]):
        pers_fids.append(fid)

print(f"Found {len(pers_fids)} personalization functions:")
for fid in pers_fids[:40]:
    print(f"  func[{fid}] '{strings.get(funcs[fid][3], '?')}' sz={funcs[fid][2]}")

# Find callers of home-buttons.tsx (36434) and homeAddButtons (46829) and accentColor (47148)
for sid, lbl in [(36434, "home-buttons.tsx"), (46829, "homeAddButtons"), (47148, "accentColor"), (37724, "customCurrencySymbols"), (41250, "nextCoinMetal")]:
    pat = struct.pack("<H", sid)
    hits = [(fid, strings.get(fsid,"?"), sz) for fid, off, sz, fsid in funcs if sz < 5000 and pat in data[off:off+sz]]
    print(f"\n[{sid}] {lbl} -> {hits}")

# Inspect key functions directly
for fid in [35217, 36721, 31284, 37793, 37841, 36827]:
    scan_func(fid)
