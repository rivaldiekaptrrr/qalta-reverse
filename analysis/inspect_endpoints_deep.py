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

# 1. Clean URL list
print("=== CLEAN URLS (excluding localhost / w3.org / react-native docs) ===")
for sid, s in strings.items():
    if ("http://" in s or "https://" in s) and len(s) < 250:
        if any(x in s for x in ["docs.expo.dev", "docs.swmansion.com", "w3.org", "localhost:8081", "spotlightjs.com", "github.com/orgs/supabase", "reactjs.org", "react.dev", "reactnavigation", "zod.dev", "zustand", "tanstack", "mozilla.org", "wikipedia.org", "ecma-international", "ietf.org", "apple.com/108380", "icloud.com/shortcuts"]):
            continue
        print(f"  [{sid}] {s}")

# 2. Check key strings around space_cloud / RPCs / edge functions / paths
print("\n=== ALL STRINGS MATCHING supabase / functions / v1 / space_cloud / oauth / mcp / rest ===")
for sid, s in strings.items():
    sl = s.lower()
    if len(s) < 160 and any(k in sl for k in ["functions/v1", "rest/v1", "auth/v1", "space_cloud", "promote_space", "delete_account", "sync_server_now", "mcp_is_premium", "vxlheojdtnvspecwxkbx", "qalta.app", "currency_rate_snapshots"]):
        print(f"  [{sid}] {s}")

# 3. Search bytecode of ALL functions for 32-bit LE target SIDs (since SIDs >= 65536 MUST use 32-bit LE!)
# Wait: what about < 65536 like 'functions'=59498, 'invoke'=45432, 'rpc'=62948?
# Those can be 16-bit LE OR 32-bit LE. Let's search specific 32-bit SIDs across all functions first!
target_32 = {
    72141: "space_cloud",
    84426: "openai",
    84305: "delete_account",
    84333: "sync_server_now",
    97203: "mcp_is_premium",
    84636: "promote_space",
    95916: "create_invite",
    95108: "accept_invite",
    85549: "list_members",
    95939: "currency_rate_snapshots",
    86631: "space_members",
    80166: "https://vxlheojdtnvspecwxkbx.supabase.co",
    71885: "https://qalta.app",
    71886: "https://qalta.app/mcp",
    91306: "https://qalta.app/oauth/consent/",
    82570: "https://exp.host/--/api/v2/",
    82571: "https://exp.host/--/api/v2/push/updateDeviceToken",
    83238: "https://www.googleapis.com/drive/v3",
    87100: "https://www.googleapis.com/upload/drive/v3",
    74406: "https://www.googleapis.com/auth/drive.appdata",
    84249: "https://www.floatrates.com/daily/usd.json",
    67415: "https://open.er-api.com/v6/latest/USD",
}

print("\n=== FUNCTIONS REFERENCING TARGET 32-BIT SIDS ===")
for sid, label in target_32.items():
    pat = struct.pack("<I", sid)
    hits = []
    for fid, off, sz, fsid in funcs:
        bc = data[off:off+sz]
        if pat in bc:
            hits.append((fid, strings.get(fsid, "?"), sz))
    print(f"  SID {sid} ({label}): {hits[:20]}" + (f" ... (+{len(hits)-20})" if len(hits) > 20 else ""))

# 4. Also inspect ALL 0x90 (LoadConstString 16-bit) and 0x91 (LoadConstStringLongIndex 32-bit) in key functions!
#Wait: let's verify opcode numbers in func[56739] and others by checking bytes before known strings!
def scan_strings_in_func(fid):
    _, off, sz, fsid = funcs[fid]
    bc = data[off:off+sz]
    found = []
    # Check 0x91 <reg> <u32> and 0x90 <reg> <u16> — wait, let's check both aligned and unaligned 0x90/0x91 or 0x45 <r><r><u8><u16>
    # Actually let's check what opcodes contain 0x91 followed by valid sid in 60001:
    # In 60001: ... 91 00 6d 49 01 00 ... -> opcode 0x91, reg 0x00, u32 sid!
    i = 0
    # Let's just scan for ANY 0x91 (reg < 64) + u32 in [0..118097) OR 0x45 (r1<64, r2<64) + u8 + u16
    # Better: let's check exact opcode lengths? Without full table, heuristic scan of 0x91/0x90/0x45:
    hits_91 = []
    for pos in range(len(bc) - 5):
        if bc[pos] == 0x91 and bc[pos+1] < 48:
            val = struct.unpack_from("<I", bc, pos+2)[0]
            if 1 <= val < len(strings):
                hits_91.append((pos, "S32", val, strings[val]))
        elif bc[pos] == 0x90 and bc[pos+1] < 48:
            val = struct.unpack_from("<H", bc, pos+2)[0]
            if 100 <= val < len(strings):
                hits_91.append((pos, "S16", val, strings[val]))
        elif bc[pos] == 0x45 and bc[pos+1] < 48 and bc[pos+2] < 48:
            val = struct.unpack_from("<H", bc, pos+4)[0]
            if 100 <= val < len(strings):
                hits_91.append((pos, "G16", val, strings[val]))
    print(f"\n--- func[{fid}] '{strings.get(fsid, '?')}' (sz={sz}) ---")
    for pos, kind, val, s in hits_91:
        print(f"  @{pos:4d} {kind} [{val}] {s[:120]}")

for fid in [56730, 56735, 56737, 56739, 56740, 56741, 56742, 57506, 57602, 57608, 57610, 57611, 57612, 57740, 61590, 62384]:
    scan_strings_in_func(fid)
