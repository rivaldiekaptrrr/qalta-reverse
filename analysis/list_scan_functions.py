import struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
fh_start = 128
se_start = fh_start + functionCount*12 + stringKindCount*4 + identifierCount*4
ov_start = se_start + stringCount*4
storage_start = ov_start + overflowStringCount*8

def get_str(sid):
    if sid >= stringCount: return ''
    val = struct.unpack_from('<I', data, se_start + sid*4)[0]
    u16 = val & 1
    off = (val >> 1) & 0x7FFFFF
    ln = (val >> 24) & 0xFF
    if ln == 0xFF:
        off, ln = struct.unpack_from('<II', data, ov_start + off*8)
    raw = data[storage_start + off : storage_start + off + (ln*2 if u16 else ln)]
    return raw.decode('utf-16-le' if u16 else 'ascii', errors='ignore')

def get_func(i):
    w0, w1, w2 = struct.unpack_from('<3I', data, fh_start + i*12)
    is_ov = bool(w2 & 0x20000000)
    if is_ov:
        ov_off = w0 & 0x1FFFFFF
        o = struct.unpack_from('<9I', data, ov_off)
        return (o[0], o[3], o[4], o[1]) # off, size, fname_sid, params
    else:
        # In 12B inline: let's check w0, w1, w2!
        # Earlier sample[10000]: w0=41118672, w1=2277385, w2=0x6000001
        # w0: offset (25 bits) | paramCount (7 bits)
        # w1: bytecodeSizeInBytes (15 bits) | functionName (17 bits)
        return (w0 & 0x1FFFFFF, w1 & 0x7FFF, (w1 >> 15) & 0x1FFFF, w0 >> 25)

print('=== Functions 57360..57480 ===')
for i in range(57360, 57480):
    off, sz, fn, p = get_func(i)
    name = get_str(fn)
    if name or sz > 100:
        print(f'  [{i}] off={off} sz={sz} p={p} {name}')

print('\n=== Functions 58030..58130 ===')
for i in range(58030, 58130):
    off, sz, fn, p = get_func(i)
    name = get_str(fn)
    if name or sz > 100:
        print(f'  [{i}] off={off} sz={sz} p={p} {name}')

print('\n=== Searching ALL functions for Scan/Share/Receipt/Vision/PDF/AI names ===')
for i in range(functionCount):
    off, sz, fn, p = get_func(i)
    name = get_str(fn)
    nl = name.lower()
    if any(k in nl for k in ['scan', 'receipt', 'vision', 'shareintent', 'sharedfile', 'sharedscan', 'parsedoc', 'parsebank', 'aiqueue', 'aicapture', 'ailimit', 'generatedtrans', 'pdftext', 'postreceipt']):
        if not any(b in nl for b in ['sentry', 'reanimated', 'skia', 'revenuecat', 'rcbilling', 'worklet']):
            print(f'  [{i}] off={off} sz={sz} p={p} {name}')
