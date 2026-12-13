import struct

# 1. Inspect ALL strings and methods referencing QaltaBankNotifications / qalta_bank_notifications in classes2.dex
with open(r"c:\Rivaldi\qalta-reverse\Qalta_extracted\classes2.dex", "rb") as f:
    d = f.read()

s_cnt, s_off = struct.unpack_from("<II", d, 56)
t_cnt, t_off = struct.unpack_from("<II", d, 64)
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
    off = struct.unpack_from("<I", d, s_off + idx * 4)[0]
    _, p = read_uleb128(d, off)
    return d[p:d.find(b"\x00", p)].decode("utf-8", errors="replace")

def get_type(idx):
    return get_str(struct.unpack_from("<I", d, t_off + idx * 4)[0])

# Find ALL string indices around 25292 and 43693 and find any classes referencing 'qaltabanknotifications' in class name or method bytecode!
for i in range(c_cnt):
    c = struct.unpack_from("<8I", d, c_off + i * 32)
    cn = get_type(c[0])
    if "qaltabanknotifications" in cn or "qaltashortcuts" in cn:
        print("CLASS:", cn)

# Find which classes in classes2.dex contain const-string 25292 ('QaltaBankNotifications') or 43693 ('qalta_bank_notifications')!
# Dalvik const-string is 0x1a vAA, string@BBBB (16-bit) or 0x1b vAA, string@BBBBBBBB (32-bit)
pat_16_1 = struct.pack("<H", 25292)
pat_16_2 = struct.pack("<H", 43693)
pat_32_1 = struct.pack("<I", 25292)
pat_32_2 = struct.pack("<I", 43693)

print("\nScanning all methods in classes2.dex for string refs 25292 / 43693...")
for i in range(c_cnt):
    c = struct.unpack_from("<8I", d, c_off + i * 32)
    cd_off = c[6]
    if cd_off == 0: continue
    cn = get_type(c[0])
    p = cd_off
    sf, p = read_uleb128(d, p)
    inf, p = read_uleb128(d, p)
    dm, p = read_uleb128(d, p)
    vm, p = read_uleb128(d, p)
    for _ in range(sf + inf):
        _, p = read_uleb128(d, p); _, p = read_uleb128(d, p)
    for _ in range(dm + vm):
        diff, p = read_uleb128(d, p)
        acc, p = read_uleb128(d, p)
        coff, p = read_uleb128(d, p)
        if coff != 0:
            insns_size = struct.unpack_from("<I", d, coff + 12)[0]
            code = d[coff + 16 : coff + 16 + insns_size * 2]
            if pat_16_1 in code or pat_16_2 in code or pat_32_1 in code or pat_32_2 in code:
                print(f"  MATCH in {cn} (code_off={coff}, insns={insns_size})")

# Also print strings around 43693 and 25292!
print("\n=== DEX STRINGS AROUND 25280..25310 ===")
for idx in range(max(0, 25280), min(s_cnt, 25310)):
    print(f"  [{idx}] {get_str(idx)!r}")
print("\n=== DEX STRINGS AROUND 43680..43720 ===")
for idx in range(max(0, 43680), min(s_cnt, 43720)):
    print(f"  [{idx}] {get_str(idx)!r}")
