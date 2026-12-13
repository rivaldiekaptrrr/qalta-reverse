import re, struct

bundle_path = r'c:\Rivaldi\qalta-reverse\Qalta_extracted\assets\index.android.bundle'
data = open(bundle_path, 'rb').read()

# Search for key identifiers in raw bundle
patterns = [
    rb'functions\.invoke',
    rb'ShareIntent[a-zA-Z0-9_]*',
    rb'shareIntent[a-zA-Z0-9_]*',
    rb'ScanShare[a-zA-Z0-9_]*',
    rb'Receipt[a-zA-Z0-9_]*',
    rb'receipt[a-zA-Z0-9_]*',
    rb'splitReceipt[a-zA-Z0-9_]*',
    rb'SplitReceipt[a-zA-Z0-9_]*',
    rb'scan[A-Z][a-zA-Z0-9_]*',
    rb'Scan[A-Z][a-zA-Z0-9_]*',
    rb'parse[A-Z][a-zA-Z0-9_]*',
    rb'qris|QRIS',
]

for p in patterns:
    hits = sorted(set(m.decode('ascii', 'ignore') for m in re.findall(p, data)))
    print(f'=== {p.decode("ascii", "ignore")} ({len(hits)}) ===')
    for h in hits[:45]:
        print(' ', h)

# Also inspect all function names in Hermes bytecode!
# Let's parse the exact string table first by finding the exact storage offset
fileLength, globalCodeIndex, functionCount, stringKindCount, identifierCount, stringCount, overflowStringCount, stringStorageSize = struct.unpack_from('<8I', data, 32)
print(f'\nHBC: funcs={functionCount}, strKinds={stringKindCount}, ids={identifierCount}, strs={stringCount}, overflow={overflowStringCount}, storageSize={stringStorageSize}')
