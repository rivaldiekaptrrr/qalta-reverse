import struct

# PART 1: Detailed Dalvik bytecode dump for BankNotificationListener, Loc7, Lzl0
with open(r"c:\Rivaldi\qalta-reverse\Qalta_extracted\classes2.dex", "rb") as f:
    d = f.read()

s_cnt, s_off = struct.unpack_from("<II", d, 56)
t_cnt, t_off = struct.unpack_from("<II", d, 64)
f_cnt, f_off = struct.unpack_from("<II", d, 80)
m_cnt, m_off = struct.unpack_from("<II", d, 88)
c_cnt, c_off = struct.unpack_from("<II", d, 96)

def read_uleb128(buf, p):
    res = 0; shift = 0
    while True:
        b = buf[p]; p += 1
        res |= (b & 0x7f) << shift
        if not (b & 0x80): return res, p
        shift += 7

def get_str(idx):
    if idx >= s_cnt: return f"?s{idx}"
    off = struct.unpack_from("<I", d, s_off + idx * 4)[0]
    _, p = read_uleb128(d, off)
    return d[p:d.find(b"\x00", p)].decode("utf-8", errors="replace")

def get_type(idx):
    if idx >= t_cnt: return f"?t{idx}"
    return get_str(struct.unpack_from("<I", d, t_off + idx * 4)[0])

def get_field(idx):
    if idx >= f_cnt: return f"?f{idx}"
    c, t, n = struct.unpack_from("<HHI", d, f_off + idx * 8)
    return f"{get_type(c)}->{get_str(n)}:{get_type(t)}"

def get_method(idx):
    if idx >= m_cnt: return f"?m{idx}"
    c, p, n = struct.unpack_from("<HHI", d, m_off + idx * 8)
    return f"{get_type(c)}->{get_str(n)}"

def dump_code_detailed(label, coff):
    insns_sz = struct.unpack_from("<I", d, coff + 12)[0]
    u16s = struct.unpack_from(f"<{insns_sz}H", d, coff + 16)
    print(f"\n=== {label} (code_off={coff}, units={insns_sz}) ===")
    pos = 0
    while pos < len(u16s):
        op = u16s[pos] & 0xFF
        hi = (u16s[pos] >> 8) & 0xFF
        w = 1
        note = ""
        if op == 0x12: # const/4 vA, #+B
            vA = hi & 0xF
            val = (hi >> 4) & 0xF
            if val >= 8: val -= 16
            note = f"const/4 v{vA}, #{val}"
        elif op == 0x13: # const/16
            w = 2
            val = struct.unpack_from("<h", d, coff + 16 + (pos+1)*2)[0]
            note = f"const/16 v{hi}, #{val} ({val:#x})"
        elif op == 0x14: # const
            w = 3
            val = struct.unpack_from("<i", d, coff + 16 + (pos+1)*2)[0]
            note = f"const v{hi}, #{val} ({val:#x})"
        elif op == 0x15: # const/high16
            w = 2
            val = u16s[pos+1] << 16
            note = f"const/high16 v{hi}, #{val:#x}"
        elif op == 0x16: # const-wide/16
            w = 2
            val = struct.unpack_from("<h", d, coff + 16 + (pos+1)*2)[0]
            note = f"const-wide/16 v{hi}, #{val}"
        elif op == 0x17: # const-wide/32
            w = 3
            val = struct.unpack_from("<i", d, coff + 16 + (pos+1)*2)[0]
            note = f"const-wide/32 v{hi}, #{val}"
        elif op == 0x18: # const-wide
            w = 5
            val = struct.unpack_from("<q", d, coff + 16 + (pos+1)*2)[0]
            note = f"const-wide v{hi}, #{val}"
        elif op == 0x19: # const-wide/high16
            w = 2
            val = u16s[pos+1] << 48
            note = f"const-wide/high16 v{hi}, #{val:#x}"
        elif op == 0x1a:
            w = 2
            note = f"const-string v{hi}, {get_str(u16s[pos+1])!r}"
        elif op == 0x1b:
            w = 3
            idx32 = u16s[pos+1] | (u16s[pos+2] << 16)
            note = f"const-string/jumbo v{hi}, {get_str(idx32)!r}"
        elif op in (0x00, 0x01, 0x04, 0x07, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f, 0x10, 0x11, 0x1d, 0x1e, 0x21, 0x27, 0x28) or (0x7b <= op <= 0x8f) or (0xb0 <= op <= 0xcf):
            w = 1
        elif op in (0x02, 0x05, 0x08, 0x1c, 0x1f, 0x20, 0x22, 0x23, 0x29, 0x2d, 0x2e, 0x2f, 0x30, 0x31) or (0x32 <= op <= 0x3d) or (0x44 <= op <= 0x6d) or (0x90 <= op <= 0xaf) or (0xd0 <= op <= 0xe2):
            w = 2
            if 0x52 <= op <= 0x6d: note = f"FLD({op:#x}) {get_field(u16s[pos+1])}"
            elif 0xd8 <= op <= 0xe2:
                lit = struct.unpack_from("<b", d, coff + 16 + (pos+1)*2 + 1)[0]
                note = f"OP_LIT8({op:#x}) #{lit}"
            elif 0xd0 <= op <= 0xd7:
                lit = struct.unpack_from("<h", d, coff + 16 + (pos+1)*2)[0]
                note = f"OP_LIT16({op:#x}) #{lit}"
        elif op in (0x03, 0x06, 0x09, 0x24, 0x25, 0x26, 0x2a, 0x2b, 0x2c) or (0x6e <= op <= 0x72) or (0x74 <= op <= 0x78) or (0xfa <= op <= 0xff):
            w = 3
            if (0x6e <= op <= 0x72) or (0x74 <= op <= 0x78):
                note = f"CALL({op:#x}) {get_method(u16s[pos+1])}"
        if note:
            print(f"  @{pos:3d}: {note}")
        pos += w

# Find Loc7 class and dump O, l0; plus BankNotificationListener.onNotificationPosted (2831064) and Lzl0.invoke (6339444)
dump_code_detailed("BankNotificationListener.onNotificationPosted", 2831064)
dump_code_detailed("Lzl0.invoke", 6339444)

for i in range(c_cnt):
    c = struct.unpack_from("<8I", d, c_off + i * 32)
    if get_type(c[0]) == "Loc7;":
        p = c[6]
        sf, p = read_uleb128(d, p); inf, p = read_uleb128(d, p); dm, p = read_uleb128(d, p); vm, p = read_uleb128(d, p)
        for _ in range(sf + inf): _, p = read_uleb128(d, p); _, p = read_uleb128(d, p)
        for label, cnt in [("dm", dm), ("vm", vm)]:
            midx = 0
            for _ in range(cnt):
                diff, p = read_uleb128(d, p); acc, p = read_uleb128(d, p); coff, p = read_uleb128(d, p)
                midx += diff
                mn = get_method(midx)
                if mn.endswith("->O") or mn.endswith("->l0") or mn.endswith("->V") or "SharedPreferences" in mn or coff != 0:
                    if any(x in mn for x in ["->O", "->l0"]):
                        dump_code_detailed(mn, coff)

# PART 2: Inspect RegExp table and parseBankExpense (func[34041]) in index.android.bundle
BUNDLE = r"c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle"
STRINGS_FILE = r"c:\Rivaldi\qalta-reverse\analysis\hbc_strings_exact.txt"
with open(BUNDLE, "rb") as f: hb = f.read()
strings = {}
with open(STRINGS_FILE, "rb") as f:
    for raw in f:
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        idx = line.find(": ")
        if idx > 0 and line[:idx].isdigit(): strings[int(line[:idx])] = line[idx + 2:]

# Search hbc_strings_exact.txt for regex-like bank/currency patterns or inspect module around func[49158..49175] and func[34041]
print("\n=== HERMES STRINGS RELATED TO BANK PARSING / CURRENCIES / SYMBOLS ===")
for sid, s in strings.items():
    if any(k in s for k in ["покупк", "₸", "₽", "₴", "฿", "Rp", "IDR", "KZT", "RUB", "parseBankExpense", "bank_push", "bankNotifications"]):
        if len(s) < 200:
            print(f"  [{sid}] {s!r}")

# Inspect func[34041] full hex and match string IDs in module of parseBankExpense!
# Wait: look at func[34041] hex earlier:
# 34 02 00 89 05 01 3b 04 02 01 44 03 04 00 e6 6e 03 03 04 05 b4 83 00 00 00 03 ...
# Notice `0x44` = GetByIdShort (`u8` id index? Or `0x44` dst, obj, cache, sid_u8? No, `0x45` was 2-byte sid! In `0x44`, last byte is 1-byte sid in `ident` table!)
# AND look at `0x92 01 00 9f 86 00 00` or `b4 83 00 00` -> `0x0083b4` = `33716`? Look at `0x44`: `b4 83`? No! `03 03 04 05 b4 83` -> `0x03` is `GetEnvironment` / `Call`!
# Actually let's find ALL functions in the same module file as func[49158..49172] and func[62338] and print ALL string constants & RegExp offsets!
hdr = struct.unpack_from("<Q I 20s 24I", hb, 0)
vals = hdr[3:]
FUNC_COUNT = vals[2]
def align4(x): return (x + 3) & ~3
pos = 128 + FUNC_COUNT * 12
for cnt, sz in [(vals[3], 4), (vals[4], 4), (vals[5], 4), (vals[6], 8), (vals[7], 1), (vals[8], 8), (vals[9], 1)]:
    pos = align4(pos) + cnt * sz
re_table_start = align4(pos)
re_count = vals[10]
re_storage_size = vals[11]
re_storage_start = align4(re_table_start + re_count * 8)
print(f"\nRegExp table: start={re_table_start}, count={re_count}, storage={re_storage_start} (size={re_storage_size})")
# Look for bytecode matching re_idx or look at strings inside RegExp storage (Hermes compiles regex bytecode in storage, OR stores pattern string before/in strings!)
# Wait: in func[34041] full bytes:
base = 128 + 34041 * 12
w0, w1, w2 = struct.unpack_from("<III", hb, base)
o = struct.unpack_from("<9I", hb, w0 & 0x1FFFFFF) if (w2>>29)&1 else (w0&0x1FFFFFF,0,0,w1&0x7FFF,0)
bc34041 = hb[o[0]:o[0]+o[3]]
print("func[34041] full hex:", bc34041.hex())
# Check 16-bit SIDs referenced anywhere in func[34041]:
for p in range(len(bc34041)-1):
    v = struct.unpack_from("<H", bc34041, p)[0]
    if v in (0x6ee6, 0x83b4, 0x6fb1, 0xa6da, 0xf75c, 0x84a6, 0x9383, 0xa884, 0x90cb, 0xc3f0, 0x6fa7, 0xf4f8):
        print(f"  hex val @{p}: {v} -> {strings.get(v, '?')!r}")
for p in range(len(bc34041)-3):
    v = struct.unpack_from("<I", bc34041, p)[0]
    if 1000 < v < len(strings):
        s = strings[v]
        if any(c in s for c in ["(", "\\", "[", "$", "€", "£", "₸", "₽", "Rp", "USD", "EUR", "IDR", "amount", "parse", "match"]):
            print(f"  u32 @{p}: {v} -> {s[:100]!r}")
