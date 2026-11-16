"""Prototype 0283: DIANCIE joins the daily legendary pool of the Embedded Tower (owner order 2026-11-13: "Go ahead" after the gate check, plan item 103).
Diancie (dex 719) was listed in legend_hub.HAVE ("has another avenue") from a first scan, but no script, gift or wild table gives it, so it was unobtainable.
legend_hub.patch cannot be run twice (it appends actors and scripts), so this tool rebuilds ONLY the orb's talk script in the three chambers (maps 524, 525, 526):
  1. find the orb actor (ball sprite 87 at ORB_TILE) and its script in each chamber's script bank;
  2. read the pool (species, badge tier) rows and the sprite table out of the old script bytes, and the four message ids by regenerating the old script with placeholder ids
     (the regenerated script must equal the old one byte for byte except for those four bytes: that is the self-check);
  3. regenerate the script with Diancie (tier 6, BST 600) added in dex order, append it as a NEW script and point the orb at it (the old script stays as dead bytes).
Usage (from yellow-heartgold, PYTHONPATH=tools): diancie_hub.py <in 0282.nds> <out.nds>      (env DIANCIE_TEST_ONLY=1: pool of Diancie alone, a test switch never set in a real build)"""
import os
import struct
import sys
import ndspy.narc
import ndspy.rom
import legend_hub as hub
from legend_spots import script_start
from map_edit import MapEdit

DIANCIE, TIER = 719, 6
PLACE = {'glow': 250, 'hof': 251, 'none': 252, 'done': 253}


def parse_old(code, n):
    """-> (rows, sprites) read from the dispatch and sprite tables at the end of a talk script of n rows."""
    d_blocks, t_blocks = [], []
    need_pat = struct.pack('<HH', 41, hub.NEED)
    pos = code.find(need_pat)
    while pos != -1:
        if struct.unpack_from('<H', code, pos + 6)[0] == 27:                    # Return right after: a table block
            before = code[pos - 6:pos]
            if before[:4] == struct.pack('<HH', 41, hub.SPECIES):                # preceded by the SPECIES assignment: a dispatch block
                d_blocks.append((struct.unpack_from('<H', code, pos - 2)[0], struct.unpack_from('<H', code, pos + 4)[0]))
            else:
                t_blocks.append(struct.unpack_from('<H', code, pos + 4)[0])
        pos = code.find(need_pat, pos + 1)
    assert len(d_blocks) == n and len(t_blocks) == n, (len(d_blocks), len(t_blocks), n)
    return d_blocks, t_blocks


def find_orb(e):
    actors = e.groups[1]
    for i, a in enumerate(actors):
        obj, sprite = struct.unpack_from('<2H', a, 0)
        x, z = struct.unpack_from('<2H', a, 24)
        if sprite == hub.ORB_SPRITE and (x, z) == hub.ORB_TILE:
            visitor = next(struct.unpack_from('<H', b, 0)[0] for b in actors if struct.unpack_from('<H', b, 8)[0] == hub.HIDE_FLAG)
            return i, struct.unpack_from('<H', a, 10)[0], visitor
    raise AssertionError('orb actor not found')


def patch(rom):
    personal = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/2')])
    sid = hub.species_id(DIANCIE)
    bst = sum(bytes(personal.files[sid])[:6])
    assert hub.tier(bst) == TIER, (bst, hub.tier(bst))
    sprites_new, big = hub.follower_info(rom, [(sid, TIER)])
    assert not big and sprites_new[0] == hub.FOLLOWER_BASE + sid, 'Diancie needs an icon model (64 x 64 follower): not handled'
    report = []
    for mp in hub.MAPS:
        e = MapEdit(rom, mp)
        idx, script_id, visitor = find_orb(e)
        starts = sorted(script_start(e.bank, k) for k in range(1, next(i for i in range(400) if struct.unpack_from('<H', e.bank, 4 * i)[0] == 0xFD13) + 1))
        start = script_start(e.bank, script_id)
        end = next((s for s in starts if s > start), len(e.bank))
        old = bytes(e.bank[start:end])
        # the old pool has 110 rows (108 species + Mew + Arceus); parse it from the dispatch table
        rows_old = None
        for guess in (110,):
            d_blocks, t_blocks = parse_old(old, guess)
            rows_old, sprites_old = d_blocks, t_blocks
        regen = hub.talk_script(rows_old, PLACE, visitor, sprites_old).finish()
        assert len(regen) <= len(old), (len(regen), len(old))
        old = old[:len(regen)]
        diff = [i for i in range(len(regen)) if regen[i] != old[i]]
        keys = {PLACE[k]: k for k in PLACE}
        assert len(diff) == 4 and all(regen[i] in keys for i in diff), diff
        msg = {keys[regen[i]]: old[i] for i in diff}
        assert sorted(msg) == sorted(PLACE), msg
        assert hub.talk_script(rows_old, msg, visitor, sprites_old).finish() == old, 'old script not reproduced'
        rows = list(rows_old[:-2])
        spr = list(sprites_old[:-2])
        if os.environ.get('DIANCIE_TEST_ONLY') == '1':
            rows, spr, tail_r, tail_s = [(sid, TIER)], [sprites_new[0]], [], []
        else:
            at_ = next((k for k, (s, _) in enumerate(rows) if s > sid), len(rows))
            rows.insert(at_, (sid, TIER))
            spr.insert(at_, sprites_new[0])
            tail_r, tail_s = list(rows_old[-2:]), list(sprites_old[-2:])
        rows += tail_r
        spr += tail_s
        code = hub.talk_script(rows, msg, visitor, spr).finish()
        new_id = e.script(lambda add: code)
        orb = bytearray(e.groups[1][idx])
        struct.pack_into('<H', orb, 10, new_id)
        e.groups[1][idx] = bytes(orb)
        e.save()
        report.append(dict(map=mp, old_script=script_id, new_script=new_id, rows=len(rows), msg=msg))
    return report


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    for r in patch(rom):
        print(r)
    rom.saveToFile(sys.argv[2])
