"""Rebuild decks from ../decks/*.txt into BOOT.BIN and write a patched ISO copy.
usage: python build.py [--test] [--no-iso]
  (default)  -> ../TF3_mod_stable.iso   black-and-white game icon; only changes confirmed working in play
  --test     -> ../TF3_mod_test.iso     purple/amber game icon; stable changes + the experiments in TEST_FEATURES
The original ISO is never modified. Both builds have the same game ID, so PPSSPP shares save data between them."""
import sys, os, re, struct, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cards, ehp, tfdeck, export_decks, packmod, tournament, isopatch, isoicon
ROOT = os.path.abspath(os.path.join(HERE, '..'))
ORIG_ISO = r'D:\PSP\Yu-Gi-Oh! GX - Tag Force 3 (Europe) (En,Fr,De,Es,It).iso'
TEST = '--test' in sys.argv
OUT_ISO = os.path.join(ROOT, 'TF3_mod_test.iso' if TEST else 'TF3_mod_stable.iso')
TEST_FEATURES = {'maxdeck', 'halfprice'}     # experiments built into the test ISO only (also available: 'tournament')
FEATURE = lambda name: TEST and name in TEST_FEATURES
EBOOT_LBA, EBOOT_SIZE = 144, 1288480
BOOT_LBA, BOOT_SIZE = 54048, 1288140
EHP_OFF = export_decks.EHP_OFF
ENABLE_TOURNAMENT = TEST and 'tournament' in TEST_FEATURES      # story-script edits crashed in play (2026-12-07): never in the stable ISO

def parse_txt(path, C, byname):
    secs = {'main': [], 'extra': [], 'side': []}
    cur = None
    for ln, raw in enumerate(open(path, encoding='utf-8'), 1):
        line = re.sub(r'(^|\s)#(?!\d).*$', '', raw).strip()
        if not line: continue
        m = re.match(r'\[(main|extra|side)\]', line)
        if m: cur = secs[m.group(1)]; continue
        if cur is None: raise SystemExit(f'{path}:{ln}: card before any [section]')
        cnt = 1
        m = re.match(r'(\d)\s*x\s+(.*)', line, re.I)
        if m: cnt, line = int(m.group(1)), m.group(2).strip()
        m = re.match(r'(\d{4,5})(\s|$)', line)
        if m:
            cid = int(m.group(1))
            if cid not in C: raise SystemExit(f'{path}:{ln}: unknown card id {cid}')
        else:
            cid = byname.get(line.lower())
            if cid is None: raise SystemExit(f'{path}:{ln}: unknown card name "{line}" (see card_list.tsv)')
        cur += [cid] * cnt
    return secs

def main():
    C = cards.load()
    byname = {v.lower(): k for k, v in C.items()}
    boot = bytearray(open(export_decks.BOOT, 'rb').read())
    assert len(boot) == BOOT_SIZE
    files, total = export_decks.load_archive(bytes(boot))
    changed = []
    new_files = []
    for name, data in files:
        m = re.match(r'RCP(\d+)\.ydc', name)
        if m:
            g = glob.glob(os.path.join(ROOT, 'decks', m.group(1) + ' *.txt'))
            if len(g) == 1:
                s = parse_txt(g[0], C, byname)
                hdr = tfdeck.parse_ydc(data)[0]
                nd = tfdeck.build_ydc(hdr, s['main'], s['extra'], s['side'])
                if nd != data:
                    label = os.path.basename(g[0])
                    if not 40 <= len(s['main']) <= 80: raise SystemExit(f'{label}: main deck has {len(s["main"])} cards (must be 40-80)')
                    if len(s['side']) > 15: raise SystemExit(f'{label}: side deck has {len(s["side"])} cards (max 15)')
                    from collections import Counter
                    for cid, k in Counter(s['main'] + s['extra'] + s['side']).items():
                        if k > 3: print(f'  warning: {label}: {k} copies of {C[cid]}')
                    changed.append(f'{label}  ({len(s["main"])}/{len(s["extra"])}/{len(s["side"])})')
                    data = nd
        new_files.append((name, data))
    arc = ehp.pack(new_files)
    if len(arc) > total:
        # The archive has zero spare bytes. Free ~8 KB by blanking the Japanese deck-name table
        # (unused in the European release: its languages are En/Fr/De/Es/It).
        def blank(tbl):
            cnt = struct.unpack_from('<I', tbl, 0)[0]
            return struct.pack('<III', cnt, 12, 12 + cnt * 4) + bytes(cnt * 4 + 2)
        new_files = [(n, blank(d) if n == 'recipe_name_j.bin' else d) for n, d in new_files]
        arc = ehp.pack(new_files)
        print('note: blanked recipe_name_j.bin (Japanese deck names) to make room for bigger decks')
    used = len(arc)
    if len(arc) > total:
        raise SystemExit(f'deck archive is {len(arc) - total} bytes too big for its slot in BOOT.BIN - trim some decks (each card = 2 bytes)')
    arc = bytearray(arc + b'\0' * (total - len(arc)))
    struct.pack_into('<I', arc, 4, total)
    boot[EHP_OFF:EHP_OFF + total] = arc
    print(f'{len(changed)} deck(s) changed; archive uses {used}/{total} bytes')
    for c in changed: print('  ', c)
    # pack contents (same edit in BOOT.BIN, rel_shop.prx, rel_story.prx) + shop "always on sale" patch
    plan = packmod.load_plan()
    half = FEATURE('halfprice')
    out, added, left = packmod.apply(bytes(boot), 'BOOT.BIN', plan, half); boot = bytearray(out)
    if half: print('packs: all prices halved')
    if FEATURE('maxdeck'):
        # BOOT 0x58C80 = recipe(char, deckIndex) -> first + deckIndex. Keep the range check (callers may probe for -1)
        # but return the character's LAST deck (first + count - 1) for every valid index.
        o = 0x58ccc + 0x54
        old = struct.unpack_from('<8I', boot, o)
        assert old == (0x8c430008, 0x0203182a, 0x54600004, 0x8c420004, 0x2402ffff, 0x10000002, 0x00000000, 0x00501021), [hex(x) for x in old]
        struct.pack_into('<8I', boot, o, 0x8c430008,    # lw   v1, 8(v0)     deck count
                                        0x0203202a,    # slt  a0, s0, v1    index in range?
                                        0x8c450004,    # lw   a1, 4(v0)     first recipe
                                        0x00a32821,    # addu a1, a1, v1
                                        0x24a2ffff,    # addiu v0, a1, -1   last recipe of this character
                                        0x50800002,    # beql a0, zero, +2  out of range ->
                                        0x2402ffff,    # li   v0, -1          (only when the branch is taken)
                                        0x00000000)    # nop
        print('decks: every character always uses their highest-numbered deck')
    print(f'packs: {added} cards added to normal packs; {left} bytes of list space left')
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    mods = {}
    for name in ('rel_shop.prx', 'rel_story.prx'):
        src = open(os.path.join(ROOT, 'extracted', 'PSP_GAME', 'USRDIR', 'gmodule', name), 'rb').read()
        mods[name] = packmod.apply(src, name, plan, half)[0]
        assert len(mods[name]) == len(src)
        open(os.path.join(ROOT, 'build', name), 'wb').write(mods[name])
    open(os.path.join(ROOT, 'build', 'BOOT.BIN'), 'wb').write(boot)
    # Sunday tournament rotation: rebuilt story script (bigger than the original, relocated inside the ISO below)
    story = None
    if ENABLE_TOURNAMENT:
        story, trep, tinfo = tournament.build()
        open(os.path.join(ROOT, 'build', 'story_scr_b.ehp'), 'wb').write(story)
        print(f"tournaments: {tinfo['added_events']} script events added; story_scr_b.ehp is {len(story)} bytes")
    if '--no-iso' in sys.argv: return
    if not os.path.exists(OUT_ISO):
        print(f'copying original ISO to {os.path.basename(OUT_ISO)} (one time, ~1.7 GB)...')
        shutil.copyfile(ORIG_ISO, OUT_ISO)
    with open(OUT_ISO, 'r+b') as f:
        # the game boots EBOOT.BIN; replace the encrypted one with the (plain, modded) BOOT.BIN ELF, zero padded
        f.seek(EBOOT_LBA * 2048); f.write(bytes(boot) + b'\0' * (EBOOT_SIZE - BOOT_SIZE))
        f.seek(BOOT_LBA * 2048); f.write(boot)
        for line in open(os.path.join(HERE, 'filelist.txt'), encoding='utf-8'):
            parts = line.split(None, 2)
            if len(parts) == 3 and parts[0].isdigit():
                nm = parts[2].strip().rsplit('/', 1)[-1]
                if nm in mods and '/gmodule/' in parts[2]:
                    assert int(parts[1]) == len(mods[nm])
                    f.seek(int(parts[0]) * 2048); f.write(mods[nm]); print('patched', nm, 'in ISO')
        # game icon / background recoloured so the two builds are easy to tell apart in PPSSPP
        with open(ORIG_ISO, 'rb') as o:
            for path in ('/PSP_GAME/ICON0.PNG', '/PSP_GAME/PIC1.PNG'):
                _, lba, size = isopatch.find_record(o, path); o.seek(lba * 2048); png = o.read(size)
                isopatch.replace_in_place(f, path, isoicon.duotone(png) if TEST else isoicon.black_and_white(png))
        print('icon:', 'purple/amber (test build)' if TEST else 'black and white (stable build)')
        end_of_original = os.path.getsize(ORIG_ISO) // 2048
        if story is not None:
            old = isopatch.relocate(f, '/PSP_GAME/USRDIR/script/story_scr_b.ehp', story, end_of_original)
            print(f'relocated story_scr_b.ehp to sector {end_of_original} (image now {old[2]} sectors)')
        else:
            isopatch.restore(f, open(ORIG_ISO, 'rb'), '/PSP_GAME/USRDIR/script/story_scr_b.ehp', end_of_original)
            print('story_scr_b.ehp: original script, original position (tournament edits disabled)')
    print('wrote', OUT_ISO)
if __name__ == '__main__':
    main()
