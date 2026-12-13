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

# Find SIDs for action, leave, delete, SYNC_LEDGER_TABLES, etc.
for k in ["action", "leave", "leave_space", "delete", "delete_space", "SYNC_LEDGER_TABLES", "table", "items",
          "push", "pull", "promote", "create_invite", "accept_invite", "list_members", "remove_member",
          "custom_icons", "transactions", "accounts", "account_groups", "budgets", "budget_categories",
          "goals", "debts", "subscriptions", "repeating_transactions", "transfers", "tags", "settings", "profiles"]:
    hits = [sid for sid, v in strings.items() if v == k]
    if hits:
        print(f"SID '{k}': {hits}")

# Search SLP buffer area (bytes ~4,500,000 to 5,200,000) for 'action' (32499 = 0x7ef3 -> f3 7e)
pat_action = struct.pack("<H", 32499)
region_start = 4500000
region_end = 5200000
region = data[region_start:region_end]
idx = 0
print("\n=== OCCURRENCES OF 'action' (0x7ef3) IN SLP REGION ===")
cnt = 0
while True:
    pos = region.find(pat_action, idx)
    if pos == -1:
        break
    abs_pos = region_start + pos
    # Check nearby 2-byte/4-byte strings around it
    ctx = region[max(0, pos-4):min(len(region), pos+20)]
    print(f"  abs={abs_pos} hex={ctx.hex()}")
    idx = pos + 2
    cnt += 1
    if cnt >= 25:
        break

# Find functions defining SYNC_LEDGER_TABLES (sid=51381 -> 0xc8b5)
pat_slt = struct.pack("<H", 51381)
FUNC_COUNT = 62447
print("\n=== FUNCTIONS REFERENCING SYNC_LEDGER_TABLES (51381) ===")
for fid in range(FUNC_COUNT):
    base = 128 + fid * 12
    w0, w1, w2 = struct.unpack_from("<III", data, base)
    if (w2 >> 29) & 1:
        o = struct.unpack_from("<9I", data, w0 & 0x1FFFFFF)
        off, sz, fsid = o[0], o[3], o[4]
    else:
        off, sz, fsid = w0 & 0x1FFFFFF, w1 & 0x7FFF, (w1 >> 15) & 0x1FFFF
    if sz < 20000 and pat_slt in data[off:off+sz]:
        print(f"  func[{fid}] '{strings.get(fsid, '?')}' sz={sz}")
        bc = data[off:off+sz]
        for p in range(len(bc) - 3):
            if bc[p] == 0x90 and bc[p+1] < 48:
                v = struct.unpack_from("<H", bc, p+2)[0]
                if 10 <= v < len(strings):
                    print(f"    @{p:4d} S16 [{v}] {strings[v]!r}")
            elif bc[p] == 0x91 and p+5 < len(bc) and bc[p+1] < 48:
                v = struct.unpack_from("<I", bc, p+2)[0]
                if 10 <= v < len(strings):
                    print(f"    @{p:4d} S32 [{v}] {strings[v]!r}")
