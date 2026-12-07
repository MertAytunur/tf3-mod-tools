"""Resolve PSP module imports: which BOOT.BIN function each import stub in a rel_*.prx module calls."""
import struct, os, glob
B = 0x54
def modinfo(d):
    phoff = struct.unpack_from('<I', d, 28)[0]
    pa = struct.unpack_from('<8I', d, phoff)[3] & 0x7fffffff
    name = d[pa + 4:pa + 32].split(b'\0')[0].decode()
    gp, ent_top, ent_end, stub_top, stub_end = struct.unpack_from('<5I', d, pa + 32)
    return name, ent_top, ent_end, stub_top, stub_end
def cstr(d, va): 
    o = va + B; return d[o:d.index(b'\0', o)].decode('latin1') if va else ''
def exports(d):
    name, et, ee, st, se = modinfo(d); out = {}
    o = et
    while o < ee:
        nptr, ver, attr, size, vcount, fcount, tbl = struct.unpack_from('<IHHBBHI', d, o + B)
        lib = cstr(d, nptr)
        n = fcount + vcount
        nids = struct.unpack_from(f'<{n}I', d, tbl + B); addrs = struct.unpack_from(f'<{n}I', d, tbl + B + 4 * n)
        for k in range(fcount): out[(lib, nids[k])] = addrs[k]
        o += size * 4
    return out
def imports(d):
    name, et, ee, st, se = modinfo(d); out = {}
    o = st
    while o < se:
        nptr, ver, attr, size, vcount, fcount, nidp, stubp = struct.unpack_from('<IHHBBHII', d, o + B)
        lib = cstr(d, nptr)
        nids = struct.unpack_from(f'<{fcount}I', d, nidp + B)
        for k in range(fcount): out[stubp + k * 8] = (lib, nids[k])
        o += size * 4
    return out
if __name__ == '__main__':
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'extracted', 'PSP_GAME')
    boot = open(os.path.join(root, 'SYSDIR', 'BOOT.BIN'), 'rb').read()
    ex = exports(boot); print('BOOT', modinfo(boot)[0], 'exports', len(ex), 'libs', sorted({k[0] for k in ex}))
    rev = {v: k for k, v in ex.items()}
    for t in (0x58c3c, 0x58c80, 0x58cfc, 0x58d2c): print(hex(t), 'exported as', rev.get(t))
