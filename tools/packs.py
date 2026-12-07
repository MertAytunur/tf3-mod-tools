"""Pack table reader for BOOT.BIN. 48 packs x 12 bytes at file 0xA269C: u32 a, u16 price, u16 type, u32 ptr -> 4 x (u32 list ptr, u32 count) -> u16 card ids."""
import struct, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ehp
OFF = 0x54; MASTER = 0xa269c; NPACK = 48; NAMES_EHP = 0x10d5d4
def names(b):
    arc = b[NAMES_EHP:NAMES_EHP + struct.unpack_from('<I', b, NAMES_EHP + 4)[0]]
    buf = {n: arc[d:d+s] for n, d, s in ehp.parse(arc)}['pack_name_str_e.bin']
    tb = struct.unpack_from('<I', buf, 0)[0]; out = []
    for i in range(tb // 4):
        o = struct.unpack_from('<I', buf, 4 + i * 4)[0] + tb
        e = o
        while buf[e:e+2] != b'\0\0' and e < len(buf): e += 2
        out.append(buf[o:e].decode('utf-16le', 'replace'))
    return out
def load(b):
    nm = names(b); packs = []
    for i in range(NPACK):
        a, price, typ, ptr = struct.unpack_from('<IHHI', b, MASTER + i * 12)
        tiers = []
        for k in range(4):
            p, n = struct.unpack_from('<II', b, ptr + OFF + k * 8)
            tiers.append(dict(ptr=p, off=(p + OFF) if p else 0, n=n, ids=list(struct.unpack_from(f'<{n}H', b, p + OFF)) if p and n else []))
        packs.append(dict(i=i, name=nm[i] if i < len(nm) else '', a=a, price=price, type=typ, tbl=ptr + OFF, tiers=tiers))
    return packs
