"""Sunday tournaments: every tournament cycles through 8 line-ups (state 0 = the original).

The story script has no random or calendar test, so the rotation is a 3-bit counter kept in unused script flags
(three per tournament); it advances every time the tournament is entered. Dispatch is a small tree of events
(if bit set -> jump). Each new line-up has its own six duel events and its own win handler; the six 'beaten' flags
are shared by all new line-ups because only one line-up is in the arena at a time.

Dorm tournaments mix students from the other dorms into each line-up; the Championship mixes story and side
characters. Line-ups are generated with a fixed seed, so every build produces the same ones.
Returns the rebuilt story_scr_b.ehp (bigger than the original)."""
import struct, os, sys, collections, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ehp
SRC = os.path.join(HERE, '..', 'extracted', 'PSP_GAME', 'USRDIR', 'script', 'story_scr_b.ehp')
G = 301
SEED = 20261207
NSTATE = 8
SLIFER, RA, OBELISK = list(range(61, 79)), list(range(79, 91)), list(range(91, 116))
OTHER = list(range(54, 61)) + list(range(116, 121))            # further students
STUDENTS = SLIFER + RA + OBELISK + OTHER
MAIN = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20]     # story characters (19 is the host)
SIDE = [21, 22, 23, 25, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 41, 42, 43, 44, 45, 47, 48, 50, 52, 53]
FIXED_PAIRS = [(34, 35), (22, 23)]                              # two natural duos among the side characters
TOURN = collections.OrderedDict([    # template event (301.3.n): name, counter flags, home pool
    (2, ('Slifer Red', (9, 10, 11), SLIFER)),
    (3, ('Ra Yellow', (12, 13, 14), RA)),
    (4, ('Obelisk Blue', (15, 16, 17), OBELISK)),
    (5, ('Championship', (18, 19, 20), None)),
])
PAIR_FLAGS = [136, 137, 138, 139, 140, 141]
DUEL_SLOTS = [(3, n) for n in range(43, 100)] + [(4, n) for n in range(40, 100)] + [(5, n) for n in range(40, 100)]
MISC_SLOTS = [(6, n) for n in range(10, 100)]
CHAR_OPS = {0xc3f8, 0xc3f9, 0xc3fa, 0xc3fb, 0xc3f6, 0xc375, 0xc3c3}

def load():
    b = open(SRC, 'rb').read()
    files = [(n, b[d:d+s]) for n, d, s in ehp.parse(b)]
    fd = dict(files)
    B = fd['EveB.bin']; idx = list(struct.unpack(f'<{len(fd["EveBI.bin"])//4}I', fd['EveBI.bin']))
    recs = [list(struct.unpack_from('<5H', B, i * 10)) for i in range(len(B) // 10)]
    events = [recs[idx[i]:(idx[i + 1] if i + 1 < len(idx) else len(recs))] for i in range(len(idx))]
    return files, events

def make_lineups(rng, home, seen):
    """7 new line-ups of six pairs."""
    out = []
    while len(out) < NSTATE - 1:
        if home is not None:                                    # dorm tournament: 6 home students + 6 guests
            a = rng.sample(home, 6); b = rng.sample([c for c in STUDENTS if c not in home], 6)
            chars = a + b; rng.shuffle(chars)
            pairs = [(chars[i], chars[i + 1]) for i in range(0, 12, 2)]
        else:                                                   # championship: 3 side pairs + 3 story pairs
            pairs = []
            side = list(SIDE)
            for fp in FIXED_PAIRS:
                if len(pairs) < 3 and rng.random() < 0.5: pairs.append(fp); side = [c for c in side if c not in fp]
            rng.shuffle(side)
            while len(pairs) < 3: pairs.append((side.pop(), side.pop()))
            m = rng.sample(MAIN, 6)
            pairs += [(m[0], m[1]), (m[2], m[3]), (m[4], m[5])]
            rng.shuffle(pairs)
        key = frozenset(frozenset(p) for p in pairs)
        if any(len(key & s) >= 2 for s in seen): continue       # no two line-ups share more than one pair
        seen.append(key); out.append(pairs)
    return out

def build():
    files, events = load()
    pos = {tuple(e[0][1:4]): i for i, e in enumerate(events) if e[0][0] == 1}
    ev = lambda sub, n: [list(r) for r in events[pos[(G, sub, n)]]]
    used = set(pos)
    duel_slots = [s for s in DUEL_SLOTS if (G,) + s not in used]; misc_slots = [s for s in MISC_SLOTS if (G,) + s not in used]
    new_events = []; report = []; rng = random.Random(SEED)
    handler = ev(3, 41); k0 = next(i for i, r in enumerate(handler) if r[0] == 0xc367)
    h_head, h_tail = handler[1:k0], handler[-3:]
    assert [r[0] for r in h_tail] == [0xc3c0, 0xc3e4, 0]

    def header(slot): return [1, G, slot[0], slot[1], 0]
    def goto(slot): return [0xc3da, G, slot[0], slot[1], 0]
    def set_state(flags, s):                                    # write the counter bits for state s
        return [[0xc3aa, f, 1 if s >> i & 1 else 2, 0, 0] for i, f in enumerate(flags)]

    menu_patch = None
    for n, (name, flags, home) in TOURN.items():
        orig = ev(3, n)
        talk = collections.OrderedDict()
        for r in orig:
            if r[0] == 0xc3fb and r[1] != 19: talk.setdefault(r[3], []).append(r[1])
        assert len(talk) == 6 and all(len(v) == 2 for v in talk.values()), (n, talk)
        duel_tpl = ev(3, list(talk)[0] - 300)
        assert [r[0] for r in duel_tpl] == [1, 0xc3aa, 0xc358, 0xc3c8, 0xc3c9, 0xc3ca, 0xc3d1, 0xc3d2, 0xc3d3, 0xc3d4, 0xc3d5, 0]
        seen = [frozenset(frozenset(p) for p in talk.values())]
        lineups = make_lineups(rng, home, seen)
        report.append(f'\n### {name}\n- 1 (original): ' + ', '.join(f'{a}+{b}' for a, b in talk.values()))
        lineup_slot = [misc_slots.pop(0) for _ in range(NSTATE)]
        nxt = lambda s: set_state(flags, (s + 1) % NSTATE)
        # state 0: the original line-up (for the Championship: the original partner-dependent choice of 3.5/3.6/3.7)
        if home is not None:
            new_events.append([header(lineup_slot[0])] + nxt(0) + orig[1:])
        else:
            new_events.append([header(lineup_slot[0])] + nxt(0) + [[0xc375, 7, 1, 0, 0], goto((3, 6)), [0xc396, 0, 0, 0, 0],
                                                                  [0xc375, 10, 1, 0, 0], goto((3, 7)), [0xc396, 0, 0, 0, 0], goto((3, 5)), [0, 0, 0, 0, 0]])
        for s, pairs in enumerate(lineups, 1):
            assert len({c for p in pairs for c in p}) == 12
            hslot = misc_slots.pop(0); cmap = {}; tmap = {}; hblocks = []
            for (t, (oa, ob)), (na, nb), flag in zip(talk.items(), pairs, PAIR_FLAGS):
                cmap[oa] = na; cmap[ob] = nb
                dslot = duel_slots.pop(0)
                d = [list(r) for r in duel_tpl]
                d[0] = header(dslot); d[1][1] = flag; d[3][1] = na; d[4][1] = nb
                d[8] = [0xc3d3, G, hslot[0], hslot[1], 0]                       # win -> this line-up's own handler
                new_events.append(d); tmap[t] = dslot[0] * 100 + dslot[1]
                hblocks += [[0xc367, flag, 1, 0, 0], [0xc3aa, flag, 2, 0, 0], [0xc3c3, na, 0, 0, 0], [0xc3c3, nb, 0, 0, 0], [0xc388, 0, 0, 0, 0]]
            new_events.append([header(hslot)] + [list(r) for r in h_head] + hblocks + [list(r) for r in h_tail])
            e = [list(r) for r in orig[1:]]
            for r in e:
                if r[0] in CHAR_OPS and r[1] in cmap: r[1] = cmap[r[1]]
                if r[0] in (0xc3fb, 0xc3f6) and r[3] in tmap: r[3] = tmap[r[3]]
            new_events.append([header(lineup_slot[s])] + nxt(s) + e)
            report.append(f'- {s + 1}: ' + ', '.join(f'{a}+{b}' for a, b in pairs))
        # dispatcher tree on the three counter bits (most significant first)
        def node(prefix, depth):
            if depth == 3: return lineup_slot[prefix]
            hi, lo = node(prefix * 2 + 1, depth + 1), node(prefix * 2, depth + 1)
            body = [[0xc367, flags[2 - depth], 1, 0, 0], goto(hi), [0xc388, 0, 0, 0, 0], goto(lo), [0, 0, 0, 0, 0]]
            if depth == 0: return body
            slot = misc_slots.pop(0); new_events.append([header(slot)] + body); return slot
        root = node(0, 0)
        if home is not None:
            events[pos[(G, 3, n)]] = [orig[0]] + root                           # 301.3.n is now only the dispatcher
        else:
            rslot = misc_slots.pop(0); new_events.append([header(rslot)] + root); menu_patch = rslot
    # tournament menu: Championship choice -> dispatcher; clear the shared 'beaten' flags with the original ones
    m = ev(3, 1)
    k = next(i for i, r in enumerate(m) if r[0] == 0xc375 and r[1] == 7); assert m[k + 1][:4] == [0xc3da, G, 3, 6]
    m = m[:k] + [goto(menu_patch)] + m[k:]
    k = max(i for i, r in enumerate(m) if r[0] == 0xc3aa and r[2] == 2 and r[1] == 53)
    events[pos[(G, 3, 1)]] = m[:k + 1] + [[0xc3aa, f, 2, 0, 0] for f in PAIR_FLAGS] + m[k + 1:]
    at = pos[(G, 3, 42)] + 1
    new_events.sort(key=lambda e: (e[0][2], e[0][3]))
    events[at:at] = new_events
    keys = [tuple(e[0][1:4]) for e in events]; assert len(set(keys)) == len(keys)
    kset = set(keys)
    for e in new_events + [events[i] for i in range(len(events)) if keys[i] in {(G, 3, n) for n in (1, 2, 3, 4)}]:   # every reference must resolve
        for r in e:
            if r[0] in (0xc3da, 0xc3d3, 0xc3d4, 0xc3d5): assert (r[1], r[2], r[3]) in kset, r
            if r[0] in (0xc3fb, 0xc3f6): assert (r[2], r[3] // 100, r[3] % 100) in kset, r
        assert e[-1][0] == 0, e[0]
    out_B = bytearray(); idx = []; n = 0
    for e in events:
        idx.append(n)
        for r in e: out_B += struct.pack('<5H', *r)
        n += len(e)
    new = {'EveB.bin': bytes(out_B), 'EveBI.bin': struct.pack(f'<{len(idx)}I', *idx)}
    packed = ehp.pack([(nm, new.get(nm, data)) for nm, data in files])
    return packed, report, dict(events=len(events), added_events=len(new_events), records=n, duel_slots_left=len(duel_slots), misc_slots_left=len(misc_slots))

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    packed, report, info = build()
    print(info, '| file', os.path.getsize(SRC), '->', len(packed), 'bytes')
    print('\n'.join(report))
    files, _ = load(); assert ehp.pack(files) == open(SRC, 'rb').read()
    open(os.path.join(HERE, '..', 'changes', '2026-12-07_tournament_lineups.md'), 'w', encoding='utf-8').write(
        '# Sunday tournament line-ups\n\nEach tournament cycles through these eight line-ups, advancing every time it is entered. '
        'Numbers are field character ids (61–78 Slifer, 79–90 Ra, 91–115 Obelisk students; 54–60 and 116–120 other students; '
        '2–20 story characters; 21–53 side characters and professors).\n' + '\n'.join(report) + '\n')
