import struct

data = open(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle', 'rb').read()
print('749492..749560 ints:', struct.unpack_from('<16I', data, 749492))
print('903800..903864 ints:', struct.unpack_from('<16I', data, 903800))
# Check 10 non-zero func entries around 1000..1010 in 12-byte table
for i in range(1000, 1015):
    w0, w1, w2 = struct.unpack_from('<3I', data, 128 + i*12)
    print(f'12B[{i}]: w0={w0} ({hex(w0)}) w1={w1} ({hex(w1)}) w2={w2} ({hex(w2)})')

# Check 16-byte entries around 903800? Wait: check where 4688154..13547020 offsets appear!
for i in range(0, 62447, 5000):
    w0, w1, w2 = struct.unpack_from('<3I', data, 128 + i*12)
    print(f'sample[{i}]: w0={w0} w1={w1} w2={hex(w2)}')
