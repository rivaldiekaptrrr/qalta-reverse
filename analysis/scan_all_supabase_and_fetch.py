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
    for pos in range(len(bc) - 5):
        op = bc[pos]
        if op == 0x91 and bc[pos+1] < 64:
            val = struct.unpack_from("<I", bc, pos+2)[0]
            if 1 <= val < len(strings):
                hits.append((pos, "S32", val, strings[val]))
        elif op == 0x90 and bc[pos+1] < 64:
            val = struct.unpack_from("<H", bc, pos+2)[0]
            if 10 <= val < len(strings):
                hits.append((pos, "S16", val, strings[val]))
        elif op == 0x45 and bc[pos+1] < 64 and bc[pos+2] < 64:
            val = struct.unpack_from("<H", bc, pos+4)[0]
            if 10 <= val < len(strings):
                hits.append((pos, "G16", val, strings[val]))
        elif op == 0x46 and bc[pos+1] < 64 and bc[pos+2] < 64 and pos+7 < len(bc):
            val = struct.unpack_from("<I", bc, pos+4)[0]
            if 10 <= val < len(strings):
                hits.append((pos, "G32", val, strings[val]))
        elif op in (0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59, 0x5a) and bc[pos+1] < 64 and bc[pos+2] < 64:
            # check PutById / PutNewOwnById / PutOwnByIndex variants
            pass
    # Also scan ALL 16-bit and 32-bit exact matches for 'supabase', 'functions', 'invoke', 'rpc'
    print(f"\n=== func[{fid}] '{strings.get(fsid, '?')}' (sz={sz}) ===")
    for pos, kind, val, s in hits:
        print(f"  @{pos:4d} {kind} [{val}] {s[:140]!r}")

for fid in [2507, 3830, 4329, 4822, 4836, 5626, 5633, 49039, 51865, 55864, 54432, 54433, 54434]:
    scan_func(fid)

# Find ALL functions calling supabase.functions.invoke OR supabase.rpc OR supabase.from OR supabasePublic
# Wait: 'supabase'=44261 (0xace5), 'functions'=59498 (0xe86a), 'invoke'=45432 (0xb178), 'rpc'=62948 (0xf5e4), 'from'=138 (0x008a)
pat_functions = struct.pack("<H", 59498)
pat_invoke = struct.pack("<H", 45432)
pat_rpc = struct.pack("<H", 62948)
pat_supabase = struct.pack("<H", 44261)

print("\n=== ALL FUNCS WITH 'functions' (59498) AND 'invoke' (45432) ===")
for fid, off, sz, fsid in funcs:
    bc = data[off:off+sz]
    if pat_functions in bc and pat_invoke in bc:
        print(f"  func[{fid}] '{strings.get(fsid, '?')}' sz={sz}")

print("\n=== ALL FUNCS WITH 'rpc' (62948) ===")
for fid, off, sz, fsid in funcs:
    bc = data[off:off+sz]
    if pat_rpc in bc:
        print(f"  func[{fid}] '{strings.get(fsid, '?')}' sz={sz}")

print("\n=== ALL FUNCS WITH 'supabase' (44261) ===")
sup_funcs = []
for fid, off, sz, fsid in funcs:
    bc = data[off:off+sz]
    if pat_supabase in bc:
        sup_funcs.append((fid, strings.get(fsid, "?"), sz))
print(f"Total functions referencing 'supabase' (44261): {len(sup_funcs)}")
for fid, fn, sz in sup_funcs:
    print(f"  func[{fid}] '{fn}' sz={sz}")
