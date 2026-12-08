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
DP_SHIFT = 1                             # duel DP reward is multiplied by 2**DP_SHIFT (1 = x2, 2 = x4, 3 = x8) in both builds; 0 = off
TEST_FEATURES = set()                    # experiments built into the test ISO only (available: 'maxdeck', 'tournament_small' = old 3-4 line-up rotation)
FEATURE = lambda name: TEST and name in TEST_FEATURES
EBOOT_LBA, EBOOT_SIZE = 144, 1288480
BOOT_LBA, BOOT_SIZE = 54048, 1288140
EHP_OFF = export_decks.EHP_OFF
ENABLE_TOURNAMENT = True       # rotation v3 confirmed in play by the owner; the test ISO adds generated extra line-ups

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
    half = True                       # half-price packs: promoted to the stable build on the owner's request
    out, added, left = packmod.apply(bytes(boot), 'BOOT.BIN', plan, half); boot = bytearray(out)
    if half: print('packs: all prices halved')
    print(f'packs: {added} cards added to normal packs; {left} bytes of list space left')
    if True:                            # forbidden-card allowance after one story: confirmed in play, in both builds since 2026-12-09
        # BOOT 0x51AB4 = "is one forbidden card allowed" (bit 0 of the unlock byte at save+0x20000-16151). The game only
        # re-evaluates that bit at the moment a story is cleared, so an existing save would not benefit from the rel_story
        # patch below. The getter now also accepts bit 4 ("at least one story finished") and returns 0/1.
        # The jal stays in its slot (index 2) because the loader relocates that word; ra is kept in t9 (0x31DC4 is a leaf
        # that only touches v0/v1).
        o = 0x51ab4 + 0x54; old = struct.unpack_from('<11I', boot, o)
        assert old == (0x27bdfff0, 0xafbf000c, 0x0c00c771, 0, 0x3c030002, 0x00431821, 0x9062c0e9, 0x8fbf000c, 0x30420001, 0x03e00008, 0x27bd0010), [hex(x) for x in old]
        struct.pack_into('<11I', boot, o, 0x03e0c821,      # move t9, ra
                                         0,
                                         old[2],          # jal  0x31DC4 (save base)
                                         0,
                                         old[4], old[5], old[6],   # v0 = unlock byte
                                         0x30420011,      # andi v0, v0, 0x11
                                         0x03200008,      # jr   t9
                                         0x0002102b,      # sltu v0, zero, v0
                                         0)
        print('forbidden-card allowance: also granted by the "one story finished" flag')
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    mods = {}
    for name in ('rel_shop.prx', 'rel_story.prx'):
        src = open(os.path.join(ROOT, 'extracted', 'PSP_GAME', 'USRDIR', 'gmodule', name), 'rb').read()
        mods[name] = packmod.apply(src, name, plan, half)[0]
        if name == 'rel_story.prx' and FEATURE('maxdeck'):
            # rel_story 0x3178 = deckLevel(char): the level stored in the character's field record (+36), which the
            # game then passes to recipe(char, level). Rewritten to return deckCount(char) - 1, the top level.
            # The two jal slots are kept as jal instructions because the module loader relocates those words.
            m = bytearray(mods[name]); o = 0x3178 + 0x54
            old = struct.unpack_from('<11I', m, o)
            assert old == (0x27bdfff0, 0xafbf000c, 0x0c000ae5, 0xafb00008, 0x0c0029f9, 0x00408021, 0x50400008, 0x8e020024, 0x96020042, 0x3403fde8, 0x10430003), [hex(x) for x in old]
            struct.pack_into('<11I', m, o, 0x27bdfff0,     # addiu sp, sp, -16
                                          0xafbf000c,     # sw   ra, 12(sp)
                                          0x0c0059bf,     # jal  deckCount(char)      (import stub 0x166FC)
                                          0xafb00008,     # sw   s0, 8(sp)
                                          0x0c0029f9,     # jal  0xA7E4               (kept; result unused)
                                          0x00408021,     # move s0, v0               s0 = deck count
                                          0x2602ffff,     # addiu v0, s0, -1          top deck level
                                          0x8fbf000c,     # lw   ra, 12(sp)
                                          0x8fb00008,     # lw   s0, 8(sp)
                                          0x03e00008,     # jr   ra
                                          0x27bd0010)     # addiu sp, sp, 16
            mods[name] = bytes(m); print('decks: every duelist is at their top deck level')
        if name == 'rel_story.prx':
            # rel_story 0xF.. counts finished stories in s0; at 0x1080 "slti v0, s0, 6" gates the call that sets the
            # "one forbidden card allowed" save flag (BOOT 0x51A70). 6 -> 1: one finished story is enough.
            m = bytearray(mods[name]); o = 0x1080 + 0x54
            assert struct.unpack_from('<I', m, o)[0] == 0x2a020006
            struct.pack_into('<I', m, o, 0x2a020001); mods[name] = bytes(m); print('forbidden-card allowance: unlocked after 1 finished story')
        assert len(mods[name]) == len(src)
    name = 'rel_duel_mgr.prx'           # always written, so switching the feature off restores the original module
    m = bytearray(open(os.path.join(ROOT, 'extracted', 'PSP_GAME', 'USRDIR', 'gmodule', name), 'rb').read()); mods[name] = bytes(m)
    if DP_SHIFT:                        # x2 duel DP: confirmed in play and promoted to stable on 2026-12-09
        # rel_duel_mgr 0x852C builds the duel result; the final amount is in s4 and both paths hand it to addDP (BOOT 0x50BA0)
        # with "move a0, s4" (0x894C in a beql delay slot, 0x89DC). Those become "sll a0, s4, DP_SHIFT".
        # The result screen still shows the unmultiplied figure; only the amount credited changes.
        for va in (0x894c, 0x89dc):
            assert struct.unpack_from('<I', m, va + 0x54)[0] == 0x02802021
            struct.pack_into('<I', m, va + 0x54, 0x00142000 | DP_SHIFT << 6)
        mods[name] = bytes(m); print(f'duel rewards: DP credited x{1 << DP_SHIFT}')
        open(os.path.join(ROOT, 'build', name), 'wb').write(mods[name])
    open(os.path.join(ROOT, 'build', 'BOOT.BIN'), 'wb').write(boot)
    # Sunday tournament rotation: rebuilt story script (bigger than the original, relocated inside the ISO below)
    story = None
    if ENABLE_TOURNAMENT:
        # Line-ups per tournament. 50 made the script 480 KB bigger and the game ran out of heap when saving after a duel
        # (2026-12-09), so stable stays small; the test build carries more to find out how far it can go.
        rot = 8 if TEST else 0              # 0 = the first, small rotation (3-4 line-ups, one-hot flags): the only one proven over many saves
        story, trep, tinfo = tournament.build(test=rot > 0, rotations=rot or None)
        open(os.path.join(ROOT, 'changes', f'tournament_lineups_{"test" if TEST else "stable"}.md'), 'w', encoding='utf-8').write(
            f'# Sunday tournament line-ups ({"test" if TEST else "stable"} build, {rot} per tournament)\n\nThe original line-up comes first, then these in order, then it starts again.\n' + '\n'.join(trep) + '\n')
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
