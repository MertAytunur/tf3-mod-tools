"""Scan files (and nested EHP members) for long runs of u16 valid card IDs."""
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cards, ehp
C = cards.load()
valid = set(C)
MIN = 20
def scan(buf, label):
    hits = []
    for par in (0, 1):
        n = (len(buf) - par) // 2
        vals = struct.unpack_from(f'<{n}H', buf, par)
        i = 0
        while i < n:
            if vals[i] in valid:
                j = i
                while j < n and vals[j] in valid: j += 1
                if j - i >= MIN and len(set(vals[i:j])) >= 8:
                    hits.append((par + i * 2, j - i, vals[i:j]))
                i = j
            else: i += 1
    for off, ln, v in hits:
        print(f'{label} @0x{off:x} len={ln}: ' + ', '.join(C[x] for x in v[:4]))
    return len(hits)
def handle(buf, label, depth=0):
    if buf[:4] == b'EHP\x03' and depth < 3:
        try:
            for n, d, s in ehp.parse(buf): handle(buf[d:d+s], label + '!' + n, depth + 1)
            return
        except Exception as e: pass
    scan(buf, label)
root = sys.argv[1]
for dp, dn, fn in os.walk(root):
    if 'unpacked' in dp: continue
    for f in fn:
        p = os.path.join(dp, f)
        if os.path.getsize(p) > 30_000_000: continue
        handle(open(p, 'rb').read(), os.path.relpath(p, root))
