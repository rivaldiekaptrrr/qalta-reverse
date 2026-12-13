import struct

# 1. Check widget template strings around 105404 and all widget-related strings/functions
BUNDLE = r"c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle"
STRINGS_FILE = r"c:\Rivaldi\qalta-reverse\analysis\hbc_strings_exact.txt"
with open(BUNDLE, "rb") as f: data = f.read()
strings = {}
with open(STRINGS_FILE, "rb") as f:
    for raw in f:
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        idx = line.find(": ")
        if idx > 0 and line[:idx].isdigit(): strings[int(line[:idx])] = line[idx + 2:]

print("=== STRINGS AROUND 105400..105410 ===")
for sid in range(105398, 105412):
    if sid in strings:
        print(f"  [{sid}] {strings[sid]}")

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
        print(f"  @{pos:4d} {kind} [{val}] {s[:160]!r}")

print("\n=== WIDGET FUNCTION NAMES ===")
widget_fids = []
for fid, off, sz, fsid in funcs:
    fn = strings.get(fsid, "")
    if "widget" in fn.lower() and sz > 20 and sz < 6000:
        widget_fids.append(fid)
        print(f"  func[{fid}] '{fn}' sz={sz}")

for fid in widget_fids:
    scan_func(fid)

# 2. Check BudgetWidgetConfigurationActivity & WidgetProviders in classes.dex / classes2.dex
for dp in [r"c:\Rivaldi\qalta-reverse\Qalta_extracted\classes.dex", r"c:\Rivaldi\qalta-reverse\Qalta_extracted\classes2.dex"]:
    with open(dp, "rb") as f: d = f.read()
    s_cnt, s_off = struct.unpack_from("<II", d, 56)
    t_cnt, t_off = struct.unpack_from("<II", d, 64)
    m_cnt, m_off = struct.unpack_from("<II", d, 88)
    c_cnt, c_off = struct.unpack_from("<II", d, 96)
    def r_u(buf, p):
        res=0; sh=0
        while True:
            b=buf[p]; p+=1; res|=(b&0x7f)<<sh
            if not (b&0x80): return res,p
            sh+=7
    def gs(idx):
        off=struct.unpack_from("<I",d,s_off+idx*4)[0]
        _,p=r_u(d,off)
        return d[p:d.find(b"\x00",p)].decode("utf-8","replace")
    def gt(idx): return gs(struct.unpack_from("<I",d,t_off+idx*4)[0])
    def gm(idx):
        c,_,n = struct.unpack_from("<HHI",d,m_off+idx*8)
        return f"{gt(c)}->{gs(n)}"
    for i in range(c_cnt):
        c = struct.unpack_from("<8I", d, c_off + i * 32)
        cn = gt(c[0])
        if "Widget" in cn and "qaltaapp" in cn:
            print(f"\n=== DEX CLASS {cn} in {dp} ===")
            p = c[6]
            if p == 0: continue
            sf,p=r_u(d,p); inf,p=r_u(d,p); dm,p=r_u(d,p); vm,p=r_u(d,p)
            for _ in range(sf+inf): _,p=r_u(d,p); _,p=r_u(d,p)
            for lbl, cnt in [("dm", dm), ("vm", vm)]:
                midx=0
                for _ in range(cnt):
                    diff,p=r_u(d,p); acc,p=r_u(d,p); coff,p=r_u(d,p); midx+=diff
                    print(f"  {lbl}: {gm(midx)} (coff={coff})")
                    if coff != 0:
                        isz = struct.unpack_from("<I", d, coff+12)[0]
                        u16s = struct.unpack_from(f"<{isz}H", d, coff+16)
                        pos = 0
                        while pos < len(u16s):
                            op = u16s[pos] & 0xFF
                            if op in (0x00,0x01,0x04,0x07,0x0a,0x0b,0x0c,0x0d,0x0e,0x0f,0x10,0x11,0x12,0x1d,0x1e,0x21,0x27,0x28) or (0x7b<=op<=0x8f) or (0xb0<=op<=0xcf): w=1
                            elif op in (0x02,0x05,0x08,0x13,0x15,0x16,0x19,0x1a,0x1c,0x1f,0x20,0x22,0x23,0x29,0x2d,0x2e,0x2f,0x30,0x31) or (0x32<=op<=0x3d) or (0x44<=op<=0x6d) or (0x90<=op<=0xaf) or (0xd0<=op<=0xe2):
                                w=2
                                if op==0x1a: print(f"    @{pos} STR {gs(u16s[pos+1])!r}")
                            elif op in (0x03,0x06,0x09,0x14,0x17,0x1b,0x24,0x25,0x26,0x2a,0x2b,0x2c) or (0x6e<=op<=0x72) or (0x74<=op<=0x78) or (0xfa<=op<=0xff):
                                w=3
                                if (0x6e<=op<=0x72) or (0x74<=op<=0x78): print(f"    @{pos} CALL {gm(u16s[pos+1])}")
                            elif op==0x18: w=5
                            else: w=1
                            pos += w
