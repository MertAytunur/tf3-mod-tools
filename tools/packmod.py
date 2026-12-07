"""Apply the pack edits to one module image (BOOT.BIN, rel_shop.prx or rel_story.prx).
- pack 34 (Checkered Flag 1) is re-pointed into pack 47's reordered arrays, freeing its four arrays
- cards from pack_plan.json are appended to their pack/rarity tier; grown lists are stored in the freed space
- rel_shop.prx only: a pack that has ever been unlocked is always on sale (state 1 -> 2 when the shop loads)"""
import struct, json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OFF = 0x54; NPACK = 48
MASTER = {'BOOT.BIN': 0xa269c, 'rel_shop.prx': 0x2031c, 'rel_story.prx': 0x1f77c}

def parse(b, master):
    out = []
    for i in range(NPACK):
        a, price, typ, ptr = struct.unpack_from('<IHHI', b, master + i * 12)
        tiers = []
        for k in range(4):
            slot = ptr + OFF + k * 8
            p, n = struct.unpack_from('<II', b, slot)
            tiers.append(dict(slot=slot, ptr=p, n=n, ids=list(struct.unpack_from(f'<{n}H', b, p + OFF)) if p and n else []))
        out.append(tiers)
    return out

def code_refs(b, lo, hi, code_end):
    """lui/addiu style references to addresses in [lo, hi) - should be none for space we reuse."""
    hits = []
    for o in range(OFF, code_end, 4):
        w = struct.unpack_from('<I', b, o)[0]
        if w >> 26 == 0xf:
            rt = w >> 16 & 31; up = (w & 0xffff) << 16
            for k in range(1, 7):
                w2 = struct.unpack_from('<I', b, o + 4 * k)[0]
                if w2 >> 26 in (9, 0x21, 0x23, 0x24, 0x25) and (w2 >> 21 & 31) == rt:
                    imm = w2 & 0xffff; imm -= 0x10000 if imm & 0x8000 else 0
                    if lo <= up + imm < hi: hits.append(o - OFF)
                    break                                   # only the first use of the register is the address
    return hits

def apply(buf, name, plan, half_price=False):
    b = bytearray(buf); master = MASTER[name]
    P0 = parse(b, master)
    # 1. merge Checkered Flag 1 into Checkered Flag 2
    free = []
    for k in range(4):
        t34, t47 = P0[34][k], P0[47][k]
        s34 = set(t34['ids']); assert len(s34) == t34['n'] and s34 <= set(t47['ids'])
        new = [c for c in t47['ids'] if c in s34] + [c for c in t47['ids'] if c not in s34]
        struct.pack_into(f'<{len(new)}H', b, t47['ptr'] + OFF, *new)
        struct.pack_into('<II', b, t34['slot'], t47['ptr'], t34['n'])
        free.append([t34['ptr'] + OFF, (t34['n'] * 2 + 3) & ~3])
    lo, hi = min(f[0] for f in free) - OFF, max(f[0] + f[1] for f in free) - OFF
    refs = code_refs(b, lo, hi, min(master, 0x99000))
    assert not refs, f'{name}: code references into the freed arrays at {refs[:5]}'
    for f in free: b[f[0]:f[0] + f[1]] = bytes(f[1])
    # 2. grow tiers
    adds = collections.defaultdict(list)
    for c, (i, t) in plan.items(): adds[(i, t)].append(int(c))
    free.sort()
    for (i, t), cs in sorted(adds.items()):
        tier = P0[i][t]; assert tier['ptr'] and tier['n'], f'pack {i} tier {t} has no list slot'
        ids = tier['ids'] + sorted(c for c in cs if c not in tier['ids'])
        need = (len(ids) * 2 + 3) & ~3
        for f in free:
            if f[1] >= need:
                struct.pack_into(f'<{len(ids)}H', b, f[0], *ids)
                struct.pack_into('<II', b, tier['slot'], f[0] - OFF, len(ids))
                f[0] += need; f[1] -= need; break
        else: raise SystemExit(f'{name}: out of space for pack lists')
    # 3. shop: once unlocked, always on sale
    if name == 'rel_shop.prx':
        o = 0xa59c + OFF
        old = struct.unpack_from('<6I', b, o)
        assert old == (0x92040000, 0x30430003, 0x2402fffc, 0x00821024, 0x00431025, 0xa2020000), [hex(x) for x in old]
        struct.pack_into('<6I', b, o, 0x30430003,   # andi v1, v0, 3      state read from the save
                                      0x0003182b,   # sltu v1, zero, v1   1 if the pack was ever unlocked
                                      0x00031840,   # sll  v1, v1, 1      -> 2 (on sale) or 0 (still hidden)
                                      0x92040000,   # lbu  a0, 0(s0)
                                      0x00831025,   # or   v0, a0, v1
                                      0xa2020000)   # sb   v0, 0(s0)
        # packs 44 (Crush On You) and 45 (Champion's Pack) are normally unlocked by UMD recognition
        # (jal 0x18e5c / 0x18e6c ; beq v0, zero, skip). Drop the two branches so both are set on sale at every visit.
        for o in (0xbda8 + OFF, 0xbdc4 + OFF):
            assert struct.unpack_from('<I', b, o)[0] == 0x10400004, hex(struct.unpack_from('<I', b, o)[0])
            struct.pack_into('<I', b, o, 0)
    if half_price:                      # pack prices are a u16 at +4 of each 12-byte entry (all three copies)
        for i in range(NPACK):
            price = struct.unpack_from('<H', b, master + i * 12 + 4)[0]
            struct.pack_into('<H', b, master + i * 12 + 4, price // 2)
    # verify
    P1 = parse(b, master); seen = collections.Counter()
    for i in range(NPACK):
        for k in range(4):
            a, z = P0[i][k]['ids'], P1[i][k]['ids']
            extra = [c for c in z if c not in a]
            assert set(a) <= set(z) and len(z) == len(a) + len(extra) and len(set(z)) == len(z), (name, i, k)
            assert sorted(extra) == sorted(adds.get((i, k), [])) or (i, k) not in adds and not extra, (name, i, k)
            seen[(i, k)] = len(extra)
    return bytes(b), sum(seen.values()), sum(f[1] for f in free)

def load_plan():
    return {int(c): tuple(v) for c, v in json.load(open(os.path.join(HERE, 'pack_plan.json'))).items()}

if __name__ == '__main__':
    root = os.path.join(HERE, '..', 'extracted', 'PSP_GAME')
    for name, rel in (('BOOT.BIN', 'SYSDIR/BOOT.BIN'), ('rel_shop.prx', 'USRDIR/gmodule/rel_shop.prx'), ('rel_story.prx', 'USRDIR/gmodule/rel_story.prx')):
        src = open(os.path.join(root, rel), 'rb').read()
        out, added, left = apply(src, name, load_plan())
        print(f'{name}: {added} cards added, {left} bytes of list space left, {sum(x != y for x, y in zip(src, out))} bytes differ, size {"same" if len(out) == len(src) else "CHANGED"}')
