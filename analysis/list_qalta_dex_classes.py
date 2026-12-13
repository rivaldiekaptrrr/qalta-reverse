import glob
import struct

for dp in sorted(glob.glob(r"c:\Rivaldi\qalta-reverse\Qalta_extracted\classes*.dex")):
    with open(dp, "rb") as f:
        d = f.read()
    s_cnt, s_off = struct.unpack_from("<II", d, 56)
    t_cnt, t_off = struct.unpack_from("<II", d, 64)
    c_cnt, c_off = struct.unpack_from("<II", d, 96)

    def get_str(idx):
        off = struct.unpack_from("<I", d, s_off + idx * 4)[0]
        p = off + 1
        while d[p - 1] & 0x80:
            p += 1
        end = d.find(b"\x00", p)
        return d[p:end].decode("utf-8", errors="replace")

    hits = []
    for i in range(c_cnt):
        tidx = struct.unpack_from("<I", d, c_off + i * 32)[0]
        sidx = struct.unpack_from("<I", d, t_off + tidx * 4)[0]
        cname = get_str(sidx)
        cl = cname.lower()
        if "qalta" in cl or "bank" in cl or "notificationlistener" in cl:
            hits.append(cname)
    print(f"=== {dp} ({len(hits)} matches) ===")
    for h in sorted(hits):
        print(" ", h)
