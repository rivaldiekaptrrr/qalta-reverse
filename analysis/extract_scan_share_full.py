import struct, re

# --- 1. Decode AndroidManifest.xml (AXML) ---
def decode_axml(path):
    data = open(path, 'rb').read()
    # Header: 0x0003 (2), headerSize (2), fileSize (4)
    pos = 8
    strings = []
    res_ids = []
    out_lines = []
    indent = 0
    while pos < len(data):
        ctype, hlen, clen = struct.unpack_from('<HHI', data, pos)
        if ctype == 0x0001:  # RES_STRING_POOL_TYPE
            scount, stcount, flags, soff, st_off = struct.unpack_from('<5I', data, pos + 8)
            is_utf8 = bool(flags & (1 << 8))
            offsets = struct.unpack_from(f'<{scount}I', data, pos + 28)
            pool_start = pos + soff
            for o in offsets:
                p = pool_start + o
                if is_utf8:
                    # skip char len, read byte len
                    b1 = data[p]; p += 2 if (b1 & 0x80) else 1
                    b2 = data[p]; ln = ((b2 & 0x7F) << 8 | data[p+1]) if (b2 & 0x80) else b2
                    p += 2 if (b2 & 0x80) else 1
                    strings.append(data[p:p+ln].decode('utf-8', 'replace'))
                else:
                    ln = struct.unpack_from('<H', data, p)[0]; p += 2
                    if ln & 0x8000:
                        ln = ((ln & 0x7FFF) << 16) | struct.unpack_from('<H', data, p)[0]; p += 2
                    strings.append(data[p:p+ln*2].decode('utf-16-le', 'replace'))
        elif ctype == 0x0102:  # START_ELEMENT
            ns_idx, name_idx, attr_start, attr_size, attr_count = struct.unpack_from('<IIHHH', data, pos + 16)
            name = strings[name_idx]
            attrs = []
            ap = pos + 16 + attr_start
            for _ in range(attr_count):
                a_ns, a_name, a_raw, a_sz, a_res0, a_type, a_data = struct.unpack_from('<IIIHBBI', data, ap)
                aname = strings[a_name]
                if a_raw != 0xFFFFFFFF:
                    aval = strings[a_raw]
                elif a_type == 0x03:
                    aval = strings[a_data]
                elif a_type == 0x10 or a_type == 0x11:
                    aval = hex(a_data) if a_type == 0x11 else str(a_data)
                elif a_type == 0x12:
                    aval = 'true' if a_data else 'false'
                elif a_type == 0x01:
                    aval = f'@0x{a_data:08x}'
                else:
                    aval = f'(type={a_type}:0x{a_data:x})'
                attrs.append(f'{aname}="{aval}"')
                ap += attr_size
            out_lines.append('  ' * indent + f'<{name} ' + ' '.join(attrs) + '>')
            indent += 1
        elif ctype == 0x0103:  # END_ELEMENT
            ns_idx, name_idx = struct.unpack_from('<II', data, pos + 16)
            indent = max(0, indent - 1)
            out_lines.append('  ' * indent + f'</{strings[name_idx]}>')
        pos += clen
    return '\n'.join(out_lines)

xml_str = decode_axml(r'c:\Rivaldi\qalta-reverse\Qalta_extracted\AndroidManifest.xml')
with open(r'c:\Rivaldi\qalta-reverse\analysis\AndroidManifest_decoded.xml', 'w', encoding='utf-8') as f:
    f.write(xml_str)
print('Decoded AndroidManifest.xml lines:', len(xml_str.splitlines()))

# Print <activity>, <activity-alias>, and <service> blocks
lines = xml_str.splitlines()
in_block = False
for line in lines:
    if any(k in line for k in ['<activity ', '<activity-alias ', '<service ']):
        in_block = True
    if in_block:
        print(line)
    if any(k in line for k in ['</activity>', '</activity-alias>', '</service>']):
        in_block = False
