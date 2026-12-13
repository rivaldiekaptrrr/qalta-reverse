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

# Check those 4 SIDs from abs=4798202:
for s in [81821, 95935, 69700, 86958]:
    print(f"SID {s}: {strings.get(s)!r}")

# Check ALL SIDs containing 'space' or 'invite' or 'member' or 'leave' or 'delete_space'
print("\n=== ALL EXACT SINGLE-WORD / SNAKE_CASE SPACE_CLOUD ACTION CANDIDATES ===")
for sid, s in strings.items():
    if re_ok := (len(s) <= 32 and all(c.islower() or c.isdigit() or c == "_" for c in s) and "_" in s):
        if any(k in s for k in ["space", "invite", "member", "promote", "sync", "leave", "pull", "push", "delete"]):
            if not s.startswith(("spaces_", "00", "sync_outbox", "custom_icons", "repeating_", "account_", "budgets_", "goals_", "transactions_", "categories_", "transfers_", "pre_spaces", "cloud_space", "history_", "shortcut_", "qalta_", "error_", "last_space", "all_spaces", "new_", "other_", "join_", "create_cloud", "delete_account")):
                print(f"  [{sid}] {s}")

# Inspect func[2525] (SYNC_LEDGER_TABLES, SYNC_PUSH_ORDER, SYNC_FOREIGN_KEYS)
# Print ALL 16-bit and 32-bit SIDs referenced in func[2525] and its SLP array buffers!
base = 128 + 2525 * 12
w0, w1, w2 = struct.unpack_from("<III", data, base)
if (w2 >> 29) & 1:
    o = struct.unpack_from("<9I", data, w0 & 0x1FFFFFF)
    off, sz = o[0], o[3]
else:
    off, sz = w0 & 0x1FFFFFF, w1 & 0x7FFF
bc = data[off:off+sz]
print(f"\nfunc[2525] off={off} sz={sz} hex={bc[:120].hex()}")
# Check SLP region 4569868..5177026 for table names and action strings
# Wait: in SLP, LongString is tag=0x40..0x4f (4 bytes per SID), ShortString is 0x50..0x5f (2 bytes per SID)
# Let's search 4569868..5177026 for 32-bit LE SIDs of 'promote' (73387), 'create_invite' (95916), 'accept_invite' (95108), 'list_members' (85549)
for label, sid, is32 in [
    ("promote", 73387, True),
    ("create_invite", 95916, True),
    ("accept_invite", 95108, True),
    ("list_members", 85549, True),
    ("remove_member", 40368, False),
    ("leave_space", 0, False),
    ("transactions", 31939, False),
    ("accounts", 36685, False),
    ("custom_icons", 53634, False),
]:
    if sid == 0: continue
    pat = struct.pack("<I" if is32 else "<H", sid)
    pos = data.find(pat, 4569868, 5177026)
    hits = []
    while pos != -1 and len(hits) < 5:
        hits.append((pos, data[max(4569868, pos-8):pos+16].hex()))
        pos = data.find(pat, pos + 2, 5177026)
    print(f"SLP search '{label}' ({sid}): {hits}")
