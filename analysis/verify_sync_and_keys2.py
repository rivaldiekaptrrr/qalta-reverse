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

def decode_slp_full(pos, max_elems=80):
    p = pos
    out = []
    while len(out) < max_elems:
        tag = data[p]; p += 1
        typ = (tag >> 4) & 7
        if tag & 0x80:
            n = ((tag & 0x0f) << 8) | data[p]; p += 1
        else:
            n = tag & 0x0f
        if n == 0: break
        for _ in range(n):
            if len(out) >= max_elems: break
            if typ == 0: out.append(None)
            elif typ == 1: out.append(True)
            elif typ == 2: out.append(False)
            elif typ == 3: out.append(struct.unpack_from("<d", data, p)[0]); p += 8
            elif typ == 4:
                sid = struct.unpack_from("<I", data, p)[0]; p += 4
                out.append(strings.get(sid, f"?{sid}"))
            elif typ == 5:
                sid = struct.unpack_from("<H", data, p)[0]; p += 2
                out.append(strings.get(sid, f"?{sid}"))
            elif typ == 6:
                sid = data[p]; p += 1
                out.append(strings.get(sid, f"?{sid}"))
            elif typ == 7: out.append(struct.unpack_from("<i", data, p)[0]); p += 4
    return out, p

# Check exact relation: 5006595 (keys for 30973 createSpaceInviteRemote: valOff = 0x06d6eb?)
# Wait: 5006595 - 0x06d6eb = 4558360! Wait earlier arr_start=4648968? No!
# In 30972..30978:
# 30972: 02 01 9f 11 00 00 e5 d6 06 00
# 30973: 02 01 a0 11 00 00 eb d6 06 00
# 30974: 02 01 a1 11 00 00 f1 d6 06 00
# 30975: 02 01 a0 11 00 00 f7 d6 06 00
# 30976: 02 01 a0 11 00 00 29 6d 06 00
# 30978: 02 01 a2 11 00 00 fb d6 06 00
# Look! 5006595 - 0x06d6eb = 4558360! Wait: what is at 4558360 + 0x06d6e5, 0x06d6eb, 0x06d6f1, 0x06d6f7, 0x066d29, 0x06d6fb?!
base = 5006595 - 0x06d6eb
print("If key_buf base =", base)
for name, off in [
    ("30972 promote", 0x06d6e5),
    ("30973 create_invite", 0x06d6eb),
    ("30974 accept_invite", 0x06d6f1),
    ("30975 leave", 0x06d6f7),
    ("30976 delete", 0x066d29),
    ("30978 remove_member", 0x06d6fb),
]:
    print(f"  {name} keys (@{base+off}):", decode_slp_full(base + off, 5)[0])

# And check val_buf base: 4886631 (`promote`) - 0x119f (`4511`)! Wait: 4886631 - 4511 = 4882120?
# Wait why did 30972 have 0x119f, 30973 0x11a0, 30974 0x11a1, 30975 0x11a0, 30976 0x11a0, 30978 0x11a2?
# Because 0x119f is NOT an offset in bytes, notice 0x11a0 is REPEATED for 30973, 30975, 30976?!
# Wait! Look! 30973 ('create_invite'), 30975 ('leave'), 30976 ('delete') ALL have DIFFERENT strings if it were valOff, OR 0x119f = 4511, 0x11a0 = 4512, 0x11a1 = 4513, 0x11a2 = 4514?!
# Wait: 0x11a0 is 2 bytes, 0x06d6eb is 4 bytes — NO! Look at sizes:
# 30973: ('action', 'spaceId') -> 2 keys -> len=6 bytes (`52 f3 7e d5 bc`)
# 30974: ('action', 'token') -> 2 keys -> len=6 bytes (`52 f3 7e 04 b0`)
# 30975: ('action', 'spaceId') -> 2 keys -> SAME 2 keys, DIFFERENT offset `0x06d6f7` (`0x06d6f7` is 4 bytes after `0x06d6f1`? Wait `f1 + 6 = f7`!)
# 30976: ('action', 'spaceId') -> DIFFERENT offset `0x066d29`!
# 30972: ('action', 'spaceId', 'payload') -> `0x06d6e5` + 6 = `0x06d6eb`? Wait let's inspect base + 0x06d6e0 .. base + 0x06d720 AND base + 0x066d20!
print("\nKey buffer slice 5006585..5006665:")
for off in [5006587, 5006589, 5006595, 5006601, 5006607, 5006611, 5006613, 5006620, 5006635]:
    print(f"  @{off}:", decode_slp_full(off, 8)[0])

print("Key @0x066d29:", decode_slp_full(base + 0x066d29, 8)[0])
print("Around 4886624..4886670 (vals!):")
print("  @4886631:", data[4886630:4886670].hex())
# Check if 'delete_space' or 'deleteSpace' or 'delete' appears near 4886650 or 4895580!
for k in ["delete_space", "deleteSpace", "leave_space", "leaveSpace", "push_batch", "delete"]:
    sids = [sid for sid, v in strings.items() if v == k]
    print(f"  SID '{k}': {sids}")
