import sys, struct, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cards
C = cards.load()
buf = open(sys.argv[1], 'rb').read()
off = int(sys.argv[2], 16); n = int(sys.argv[3])
vals = struct.unpack_from(f'<{n}H', buf, off)
for i in range(0, n, 8):
    print(f'{off+i*2:06x}: ' + ' | '.join((C.get(v) or f'<{v:04x}>')[:22] for v in vals[i:i+8]))
