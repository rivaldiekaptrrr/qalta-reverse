import struct
import re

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

print(f"Loaded {len(strings)} strings.")

def get_func_info(fid):
    base = 128 + fid * 12
    w0, w1, w2 = struct.unpack_from("<III", data, base)
    overflow = bool((w2 >> 29) & 1)
    if overflow:
        ov_off = w0 & 0x1FFFFFF
        o = struct.unpack_from("<9I", data, ov_off)
        return o[0], o[1], o[3], o[4], True
    else:
        # SmallFuncHeader in HBC v99:
        # word0: offset(25), paramCount(7)
        # word1: bytecodeSizeInBytes(15), functionName(17)
        off = w0 & 0x1FFFFFF
        params = (w0 >> 25) & 0x7F
        sz = w1 & 0x7FFF
        fname_sid = (w1 >> 15) & 0x1FFFF
        return off, params, sz, fname_sid, False

# 1. Print exact SIDs for key strings
targets = [
    "openai", "delete_account", "sync_server_now", "mcp_is_premium", "space_cloud", "promote_space",
    "currency_rate_snapshots", "spaces", "space_members", "categories", "functions", "invoke", "rpc", "from",
    "push", "pull", "create_invite", "accept_invite", "leave_space", "delete_space", "list_members", "remove_member",
    "get_space", "space", "profiles", "transactions", "accounts", "budgets", "subscriptions", "debts", "goals"
]
sid_map = {}
for sid, s in strings.items():
    if s in targets:
        sid_map.setdefault(s, []).append(sid)
for t in targets:
    if t in sid_map:
        print(f"SID '{t}': {sid_map[t]}")

# 2. Search ALL strings for URLs, endpoints, edge function / RPC patterns
print("\n=== ALL URLS / PATHS IN STRINGS ===")
url_hits = []
for sid, s in strings.items():
    if ("http://" in s or "https://" in s or "functions/v1" in s or "rest/v1" in s or "auth/v1" in s or
        "qalta" in s.lower() or "supabase" in s.lower() or "revenuecat" in s.lower() or
        "googleapis" in s.lower() or "exp.host" in s.lower() or "floatrates" in s.lower() or "er-api" in s.lower()):
        url_hits.append((sid, s))
for sid, s in url_hits:
    if len(s) < 300:
        print(f"  [{sid}] {s}")
    else:
        print(f"  [{sid}] {s[:200]} ... (len={len(s)})")

# 3. Inspect raw bytes of func[60001] and func[60006] and func[30972..30978]
for fid in [60001, 60006, 30972, 30973, 30974, 30975, 30976, 30977, 30978]:
    off, params, sz, fname_sid, ov = get_func_info(fid)
    bc = data[off:off+sz]
    print(f"\nfunc[{fid}] name='{strings.get(fname_sid, '?')}' ({fname_sid}) off={off} sz={sz} ov={ov}")
    print("  hex:", bc.hex())
