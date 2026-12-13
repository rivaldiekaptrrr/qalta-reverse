import struct

# Inspect ALL methods and string/method/field references in BankNotificationListener and exact QaltaBankNotifications DEX classes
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

# Find exact const-string references (instruction-aligned!) to 25292 ('QaltaBankNotifications') and 43693 ('qalta_bank_notifications')
# Or inspect BankNotificationListener directly and follow every method/field it calls!
def dump_class(target_cn):
    for i in range(c_cnt):
        c = struct.unpack_from("<8I", d, c_off + i * 32)
        cn = get_type(c[0])
        if cn != target_cn: continue
        sup = get_type(c[2]) if c[2] != 0xFFFFFFFF else ""
        src = get_str(c[5]) if c[5] != 0xFFFFFFFF else ""
        print(f"\n=== CLASS {cn} extends {sup} (source={src}) ===")
        cd_off = c[6]
        if cd_off == 0: return
        p = cd_off
        sf, p = read_uleb128(d, p)
        inf, p = read_uleb128(d, p)
        dm, p = read_uleb128(d, p)
        vm, p = read_uleb128(d, p)
        for label, cnt in [("static_field", sf), ("inst_field", inf)]:
            fidx = 0
            for _ in range(cnt):
                diff, p = read_uleb128(d, p); acc, p = read_uleb128(d, p)
                fidx += diff
                print(f"  {label}: {get_field(fidx)}")
        for label, cnt in [("direct_method", dm), ("virtual_method", vm)]:
            midx = 0
            for _ in range(cnt):
                diff, p = read_uleb128(d, p); acc, p = read_uleb128(d, p); coff, p = read_uleb128(d, p)
                midx += diff
                mname = get_method(midx)
                print(f"  {label}: {mname} (code_off={coff})")
                if coff != 0:
                    insns_sz = struct.unpack_from("<I", d, coff + 12)[0]
                    # Disassemble basic Dalvik string/field/method refs by 16-bit code unit stepping
                    # For quick inspection, let's scan code units accurately using Dalvik format sizes?
                    # Even simpler: print strings/methods referenced at 0x1a (21c: op+reg, u16), 0x1b (31c: op+reg, u32), 0x52..0x6d (22c/21c field), 0x6e..0x78 (35c/3rc invoke)
                    u16s = struct.unpack_from(f"<{insns_sz}H", d, coff + 16)
                    # Accurate Dalvik opcode length table for common opcodes (all 0x00..0xff):
                    #Wait: 2-word (1+1) vs 3-word vs 1-word! Let's just print opcode table walk:
                    pos = 0
                    refs = []
                    # Standard Dalvik instruction width in 16-bit code units (0x00..0xff)
                    while pos < len(u16s):
                        op = u16s[pos] & 0xFF
                        if op in (0x00, 0x01, 0x04, 0x07, 0x0a, 0x0b, 0x0c, 0x0d, 0x0e, 0x0f, 0x10, 0x11, 0x12, 0x1d, 0x1e, 0x21, 0x27, 0x28) or (0x7b <= op <= 0x8f) or (0xb0 <= op <= 0xcf):
                            w = 1
                        elif op in (0x02, 0x05, 0x08, 0x13, 0x15, 0x16, 0x19, 0x1a, 0x1c, 0x1f, 0x20, 0x22, 0x23, 0x29, 0x2d, 0x2e, 0x2f, 0x30, 0x31) or (0x32 <= op <= 0x3d) or (0x44 <= op <= 0x6d) or (0x90 <= op <= 0xaf) or (0xd0 <= op <= 0xe2):
                            w = 2
                            if op == 0x1a: refs.append((pos, "STR", get_str(u16s[pos+1])))
                            elif op == 0x1c: refs.append((pos, "TYPE", get_type(u16s[pos+1])))
                            elif op == 0x1f: refs.append((pos, "CAST", get_type(u16s[pos+1])))
                            elif op == 0x22: refs.append((pos, "NEW", get_type(u16s[pos+1])))
                            elif 0x52 <= op <= 0x6d: refs.append((pos, "FLD", get_field(u16s[pos+1])))
                        elif op in (0x03, 0x06, 0x09, 0x14, 0x17, 0x1b, 0x24, 0x25, 0x26, 0x2a, 0x2b, 0x2c) or (0x6e <= op <= 0x72) or (0x74 <= op <= 0x78) or (0xfa <= op <= 0xff):
                            w = 3
                            if op == 0x1b:
                                idx32 = u16s[pos+1] | (u16s[pos+2] << 16)
                                refs.append((pos, "STR32", get_str(idx32)))
                            elif (0x6e <= op <= 0x72) or (0x74 <= op <= 0x78):
                                refs.append((pos, "CALL", get_method(u16s[pos+1])))
                        elif op == 0x18:
                            w = 5
                        else:
                            w = 1
                        pos += w
                    for rp, rk, rv in refs:
                        print(f"    @{rp:3d} {rk:5s} {rv}")

dump_class("Lexpo/modules/qaltabanknotifications/BankNotificationListener;")
dump_class("Lnc8;")
dump_class("Loc8;")
dump_class("Lth5;")
dump_class("Lam0;")
dump_class("Lyl0;")
dump_class("Lzl0;")
