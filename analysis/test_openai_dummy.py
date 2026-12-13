import json
import struct
import urllib.request
import urllib.error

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

def get_func_bc(fid):
    base = 128 + fid * 12
    w0, w1, w2 = struct.unpack_from("<III", data, base)
    if (w2 >> 29) & 1:
        o = struct.unpack_from("<9I", data, w0 & 0x1FFFFFF)
        return data[o[0]:o[0]+o[3]], strings.get(o[4], "?")
    return data[(w0 & 0x1FFFFFF):(w0 & 0x1FFFFFF)+(w1 & 0x7FFF)], strings.get((w1 >> 15) & 0x1FFFF, "?")

# Check func[55044] strings
bc, fname = get_func_bc(55044)
print(f"=== func[55044] '{fname}' (sz={len(bc)}) key strings ===")
for pos in range(len(bc) - 3):
    op = bc[pos]
    if op == 0x91 and pos + 5 < len(bc) and bc[pos+1] < 64:
        val = struct.unpack_from("<I", bc, pos+2)[0]
        if 10 <= val < len(strings):
            print(f"  @{pos:4d} S32 [{val}] {strings[val]!r}")
    elif op == 0x90 and bc[pos+1] < 64:
        val = struct.unpack_from("<H", bc, pos+2)[0]
        if 10 <= val < len(strings):
            print(f"  @{pos:4d} S16 [{val}] {strings[val]!r}")
    elif op == 0x45 and pos + 5 < len(bc) and bc[pos+1] < 64 and bc[pos+2] < 64:
        val = struct.unpack_from("<H", bc, pos+4)[0]
        if 10 <= val < len(strings):
            print(f"  @{pos:4d} G16 [{val}] {strings[val]!r}")

# Send dummy POST request to Supabase Edge Function 'openai'
URL = "https://vxlheojdtnvspecwxkbx.supabase.co/functions/v1/openai"
PUB_KEY = "sb_publishable_FyDFcqezHSINMbOC1KGhVw_0hFD3VVc"

# 1x1 transparent/white JPEG tiny base64 dummy
DUMMY_JPEG_B64 = "/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA="

payload = {
    "mode": "image",
    "image": {
        "base64": DUMMY_JPEG_B64,
        "mediaType": "image/jpeg",
        "width": 1,
        "height": 1,
    },
    "prompt": "",
    "now": "2026-12-13T11:20:00.000Z",
    "dateFormat": "DD/MM/YYYY",
    "weekday": "Sunday",
    "selectedAccount": {"id": "acc_dummy_1", "name": "BCA", "currencyCode": "IDR", "kind": "card"},
    "accounts": [{"id": "acc_dummy_1", "name": "BCA", "currencyCode": "IDR", "kind": "card"}],
    "categories": [{"id": "cat_dummy_1", "name": "Makanan & Minuman", "type": "expense"}],
}

req = urllib.request.Request(
    URL,
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Content-Type": "application/json",
        "apikey": PUB_KEY,
        "Authorization": "Bearer dummy_invalid_token",
    },
    method="POST",
)

print(f"\n=== DUMMY POST {URL} ===")
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        print("Status:", resp.status)
        print("Headers:", dict(resp.headers))
        print("Body:", resp.read().decode("utf-8", errors="replace"))
except urllib.error.HTTPError as e:
    print("HTTP Error Status:", e.code)
    print("Headers:", dict(e.headers))
    print("Body:", e.read().decode("utf-8", errors="replace"))
except Exception as e:
    print("Request Error:", repr(e))
