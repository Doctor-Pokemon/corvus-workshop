"""Prototype 0290: the Embedded Tower's daily visitor comes from FOUR ORDERED TABLES (owner 2026-11-18: "pull from Table 1 until it is depleted, then Table 2 ... 1. Ultra Beast 2. Paradox 3. Legendary 4. Mythical",
after the first Embedded Tower session showed the old pool held non-legendaries: Arctibax, Gholdengo, Poltchageist, Frigibax, Sinistcha, Baxcalibur, Hydrapple ... because postgame_spread.EVENT is a set of number RANGES, not a list of legendaries).
The orb's talk script (maps 524 / 525 / 526, like tools/diancie_hub.py) is regenerated:
  - the species come from the owner's list (see TABLES below): 10 Ultra Beasts, 22 Paradox (Koraidon / Miraidon are dual-class: they sit in the first table that has them, Paradox), 38 Legendary, 17 Mythical (87 in all) (Mew and Arceus keep their Pokedex-count gate: Mew eligible with at most two species missing, Arceus with at most one);
  - the pick walks the tables IN ORDER: table 1 is used while it still holds a species the player can face (Johto badges >= the species' tier) and has NOT caught; when none is left it falls to table 2, then 3, then 4. Inside the active table the day's species is a random start (Random(table size)) walked forward, wrapping inside the table, to the first eligible one;
  - the day stamp variable 0x4031 = (weekday + 1) * 256 + global row index stays as it was (255 = one catch per day), so the same day keeps the same visitor until it is caught; the table is found again from the row index.
The old script stays as dead bytes (a NEW script is appended and the orb actor points at it, like diancie_hub.py). The messages, the visitor actor, the sprite table format and the encounter are unchanged.
Row data: (species id, badge tier) as in legend_hub.pool (tier by base-stat total: < 480 -> 2 badges, < 580 -> 4, < 640 -> 6, else 8); the follower sprite id per row is read out of the OLD script's sprite table (every species that was in it) or from the follower model table (new species: Enamorus, 32 x 32 only).
Usage (from yellow-heartgold, PYTHONPATH=tools): tower_tables.py <in 0289.nds> <out.nds>      (env TOWER_TEST_TABLES='793;984;638;385' = one species per table (dex numbers), a test switch never set in a real build)"""
import os
import struct
import sys
import ndspy.narc
import ndspy.rom
import legend_hub as hub
import diancie_hub as dh
from legend_hub import (T, LOW, K, PICK, COUNT, SPECIES, NEED, IDX, LEVEL, HIGH, MEW, ARCEUS, HOFN, HUB, BGM, HIDE_FLAG, PLAYER_TILE, STEPS, LEVEL_BASE, LEVEL_PER_BADGE, SLACK)
from legend_spots import script_start, icon_frames, sheet_of, SPRITE_TABLE
from elite_four_overworld import model_bytes
from map_edit import MapEdit
from opening import Script

UB = [793, 794, 795, 796, 797, 798, 799, 803, 805, 806]                          # Naganadel evolves from Poipole (owner 2026-11-18)
PARADOX = [984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995, 1005, 1006, 1007, 1008, 1009, 1010, 1020, 1021, 1022, 1023]       # Koraidon / Miraidon: dual-class, first table that has them
LEGENDARY = [638, 639, 640, 641, 642, 643, 644, 645, 646, 716, 717, 718, 772, 773, 785, 786, 787, 788, 789, 800,
             888, 889, 890, 894, 895, 896, 897, 898, 905, 1001, 1002, 1003, 1004, 1014, 1015, 1016, 1017, 1024]       # owner's list: Cosmog only (Cosmoem / Solgaleo / Lunala by evolution); Kubfu is a "DLC starter", not legendary; Enamorus added
MYTHICAL = [151, 385, 386, 491, 493, 494, 647, 648, 649, 719, 720, 721, 801, 802, 807, 808, 893, 1025]            # Mew + Arceus keep the Pokedex-count gate; Melmetal evolves from Meltan; Darkrai joined this table (owner 2026-11-18); Manaphy / Shaymin / Cresselia: static spawns after the second Hall of Fame
TABLES = [UB, PARADOX, LEGENDARY, MYTHICAL]
PLACE = dh.PLACE


def tables():
    if os.environ.get('TOWER_TEST_TABLES'):
        return [[int(v)] for v in os.environ['TOWER_TEST_TABLES'].split(';')]
    return TABLES


def build_script(bounds, rows, msg, visitor_id, sprites):
    n = len(rows)
    s = Script()
    s.emit(96)                                                                    # LockAll
    s.emit(128, 534, 1, 0x800C).compare(0x800C, 0).jump('nohof', 1)               # HasItem: no Red Orb in the bag
    s.compare(HOFN, 1).jump('nohof', 0)
    s.emit(41, COUNT, 0)
    for badge in range(8):
        s.emit(294, badge, 0x800C).emit(39, COUNT, 0x800C)                        # Johto badge count
    s.emit(484, T).emit(39, T, 1)                                                 # T = weekday + 1
    s.emit(42, LOW, T)                                                            # LOW = T * 256 by eight doublings of a copy of T
    for _ in range(8):
        s.emit(39, LOW, LOW)
    s.emit(18, HUB, LOW).jump('newday', 0)                                        # CompareVarToVar: HUB < LOW (a smaller / unset stamp)
    s.emit(42, HIGH, LOW).emit(39, HIGH, 256)
    s.emit(18, HUB, HIGH).jump('newday', 4)                                       # HUB >= LOW + 256
    s.emit(42, PICK, HUB).emit(40, PICK, LOW)                                     # same day: pick = HUB - LOW
    s.compare(PICK, 255).jump('donetoday', 1)
    for t, (lo, hi) in enumerate(bounds[:-1]):
        s.compare(PICK, hi).jump(f'w{t}', 0)                                      # the pick lies in table t: walk table t again
    s.jump(f'w{len(bounds) - 1}')
    s.label('newday')
    for t, (lo, hi) in enumerate(bounds):
        size = hi - lo
        s.label(f'nd{t}')
        s.emit(380, PICK, size)                                                   # Random: a start inside this table
        if lo:
            s.emit(39, PICK, lo)
        s.emit(42, HUB, LOW).emit(39, HUB, PICK)                                  # HUB = stamp * 256 + pick
        s.label(f'w{t}')
        s.emit(41, K, 0)
        s.label(f'l{t}')
        s.emit(42, IDX, PICK).emit(39, IDX, K)
        s.compare(IDX, hi).jump(f'in{t}', 0)
        s.emit(40, IDX, size)                                                     # wrap inside the table
        s.label(f'in{t}')
        s.emit(26).relative('dispatch')                                           # Call: SPECIES / NEED for IDX
        s.emit(18, NEED, COUNT).jump(f'sk{t}', 2)                                 # needs more badges than we have
        s.emit(336, SPECIES, 0x800C).compare(0x800C, 1).jump(f'sk{t}', 1)         # already caught
        s.compare(SPECIES, MEW).jump(f'mew{t}', 1)
        s.compare(SPECIES, ARCEUS).jump(f'arc{t}', 1)
        s.jump('found')
        s.label(f'mew{t}')
        s.emit(343, NEED).compare(NEED, 3 + SLACK).jump('found', 0)               # CountUncaught: at most two missing
        s.jump(f'sk{t}')
        s.label(f'arc{t}')
        s.emit(343, NEED).compare(NEED, 2 + SLACK).jump('found', 0)               # at most one missing
        s.label(f'sk{t}')
        s.emit(39, K, 1)
        s.compare(K, size).jump(f'l{t}', 0)
        s.jump(f'nd{t + 1}' if t + 1 < len(bounds) else 'none')                   # table depleted: the next table
    s.label('found')
    s.emit(45)
    s.data.append(msg['glow'])
    s.emit(50).emit(53)                                                           # NPCMsg, WaitButton, CloseMsg: the Red Orb glows
    s.emit(339, 255, PLAYER_TILE[0], 0, PLAYER_TILE[1], 0)                        # MovePersonFacing: the player to the fixed tile, facing up
    s.emit(80, BGM)                                                               # PlayBGM: the ancient-Pokemon battle theme
    s.emit(31, HIDE_FLAG)                                                         # ClearFlag
    s.emit(26).relative('spritetable')                                            # Call: NEED = the sprite id of the picked species
    s.emit(337, visitor_id, NEED)                                                 # SetPersonSprite
    s.emit(100, visitor_id)                                                       # ShowPerson: the visitor's follower sprite appears
    s.emit(76, SPECIES, 0).emit(77)                                               # PlayCry, WaitCry
    s.emit(94, visitor_id)
    s.relative('walk')                                                            # ApplyMovement: STEPS normal steps down
    s.emit(95)                                                                    # WaitMovement
    s.emit(41, LEVEL, LEVEL_BASE)
    for _ in range(LEVEL_PER_BADGE):
        s.emit(39, LEVEL, COUNT)
    s.emit(335, BGM)                                                              # SetBattleMusic
    s.emit(589, SPECIES, LEVEL).data.append(0)                                    # WildBattle: the visitor touches the player
    s.emit(335, 0)
    s.emit(220, 0x800C).compare(0x800C, 0).jump('lost', 1)
    s.emit(101, visitor_id)                                                       # HidePerson
    s.emit(82)                                                                    # ResetBGM
    s.emit(336, SPECIES, 0x800C).compare(0x800C, 1).jump('release', 5)            # caught?
    s.emit(42, HUB, LOW).emit(39, HUB, 255)                                       # one catch per day
    s.label('release')
    s.emit(97).emit(2)
    s.label('lost')
    s.emit(219).emit(97).emit(2)
    for name in ('nohof', 'none', 'donetoday'):
        s.label(name)
        s.emit(45)
        s.data.append(msg[{'nohof': 'hof', 'none': 'none', 'donetoday': 'done'}[name]])
        s.emit(50).emit(53).emit(97).emit(2)
    s.label('dispatch')
    for i in range(n):
        s.compare(IDX, i).jump(f'd{i}', 1)
    s.emit(27)
    for i, (sid, need) in enumerate(rows):
        s.label(f'd{i}')
        s.emit(41, SPECIES, sid).emit(41, NEED, need).emit(27)
    s.label('spritetable')
    for i in range(n):
        s.compare(IDX, i).jump(f't{i}', 1)
    s.emit(27)
    for i in range(n):
        s.label(f't{i}')
        s.emit(41, NEED, sprites[i]).emit(27)
    s.data.extend(b'\0' * (-len(s.data) % 4))                                     # the movement block must start on a 4-byte boundary (a misaligned one crashes the game); the script itself starts aligned
    s.label('walk')
    s.data.extend(struct.pack('<4H', 13, STEPS, 254, 0))                          # movement data: step down x STEPS, end
    return s


def patch(rom):
    personal = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/0/2')])
    tabs = tables()
    flat = [d for t in tabs for d in t]
    assert len(flat) == len(set(flat)), sorted(d for d in flat if flat.count(d) > 1)
    assert len(flat) < 254, len(flat)
    bounds, at = [], 0
    for t in tabs:
        bounds.append((at, at + len(t)))
        at += len(t)
    rows = []
    for dex in flat:
        sid = hub.species_id(dex)
        bst = sum(bytes(personal.files[sid])[:6])
        rows.append((sid, 8 if dex in (MEW, ARCEUS) else hub.tier(bst)))
    sprites_new, big = hub.follower_info(rom, rows)
    report = []
    extra = {}                                                                    # new 64 x 64 species -> a borrowed person sprite id with an icon model (like legend_hub.patch)
    for mp in hub.MAPS:
        e = MapEdit(rom, mp)
        idx, script_id, visitor = dh.find_orb(e)
        starts = sorted(script_start(e.bank, k) for k in range(1, next(i for i in range(400) if struct.unpack_from('<H', e.bank, 4 * i)[0] == 0xFD13) + 1))
        start = script_start(e.bank, script_id)
        end = next((x for x in starts if x > start), len(e.bank))
        old = bytes(e.bank[start:end])
        n_old = 111
        rows_old, sprites_old = dh.parse_old(old, n_old)
        regen = hub.talk_script(rows_old, PLACE, visitor, sprites_old).finish()
        assert len(regen) <= len(old), (len(regen), len(old))
        old = old[:len(regen)]
        diff = [i for i in range(len(regen)) if regen[i] != old[i]]
        keys = {PLACE[k]: k for k in PLACE}
        assert len(diff) == 4 and all(regen[i] in keys for i in diff), diff
        msg = {keys[regen[i]]: old[i] for i in diff}
        assert sorted(msg) == sorted(PLACE), msg
        assert hub.talk_script(rows_old, msg, visitor, sprites_old).finish() == old, 'old script not reproduced'
        by_sid = {sid: spr for (sid, _), spr in zip(rows_old, sprites_old)}
        sprites = []
        for k, (sid, _) in enumerate(rows):
            if sid in by_sid:
                sprites.append(by_sid[sid])
            elif sprites_new[k] is not None:
                sprites.append(sprites_new[k])
            else:
                if sid not in extra:
                    new_sids = {sid2 for sid2, _ in rows}
                    freed = [x for (sid2, _), x in zip(rows_old, sprites_old) if x < hub.FOLLOWER_BASE and sid2 not in new_sids and x not in extra.values()]
                    assert freed, 'no free borrowed person sprite (a cut species\' slot is needed)'
                    sp = freed[0]
                    ov = rom.loadArm9Overlays()[131]
                    table_at, model = SPRITE_TABLE - ov.ramAddress, None
                    for j in range(2000):
                        r = struct.unpack_from('<3H', ov.data, table_at + 6 * j)
                        if r[0] == 0xFFFF:
                            break
                        if r[0] == sp:
                            model = r[1]
                    assert model is not None, sp
                    models_id = rom.filenames.idOf('a/0/8/1')
                    models = ndspy.narc.NARC(rom.files[models_id])
                    data, _, _ = model_bytes(bytes(models.files[model]), sheet_of(icon_frames(rom, sid)))
                    models.files[model] = data
                    rom.files[models_id] = models.save()
                    extra[sid] = sp
                sprites.append(extra[sid])
        built = build_script(bounds, rows, msg, visitor, sprites)
        code = built.finish()
        new_id = e.script(lambda add: code)
        assert (script_start(e.bank, new_id) + built.labels['walk']) % 4 == 0, 'walk movement block is not 4-byte aligned'
        orb = bytearray(e.groups[1][idx])
        struct.pack_into('<H', orb, 10, new_id)
        e.groups[1][idx] = bytes(orb)
        e.save()
        report.append(dict(map=mp, old_script=script_id, new_script=new_id, rows=len(rows), tables=[len(t) for t in tabs], code=len(code), msg=msg))
    return report


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    for r in patch(rom):
        print(r)
    rom.saveToFile(sys.argv[2])
