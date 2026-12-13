import struct, re

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
print('Header 0..128 ints:', struct.unpack_from('<32I', data, 0))

# Check where non-12-byte records start after 128!
pos = 128
for i in range(functionCount):
    w0, w1, w2 = struct.unpack_from('<3I', data, pos + i*12)
    if i < 5 or (w2 != 0x20000000 and i < 20):
        print(f'12B[{i}] @{pos+i*12}: w0={w0} w1={w1} w2={hex(w2)}')

# Check what is at 749492 (128 + 62447*12) and 999248 (se_start - id*4 - sk*4)
print('Around 749492:', struct.unpack_from('<8I', data, 749492-16))
print('Around 999248:', struct.unpack_from('<8I', data, 999248-16))

# Also search sbuf for all strings near 'functionsUrl', 'AiCaptureQueue', 'prepareImageForVision', 'prepareScanFile', 'IncomingSharedScanPath'
sbuf = data[1600000:4700000]
for kw in [b'functionsUrl', b'AiCaptureQueue', b'IncomingSharedScanPath', b'SharedFileRedirectPath', b'SharedFileScanListener', b'prepareScanFile']:
    p = sbuf.find(kw)
    if p != -1:
        print(f'\n[{kw.decode()}] @{1600000+p}:', sbuf[max(0,p-100):p+150])
