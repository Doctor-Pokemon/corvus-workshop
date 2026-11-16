"""Prototype 0293: THREE MORE themed legendary spots (owner 2026-11-18, picks from my list: Groudon = A, Heatran = C, Regigigas = B). Same machinery as tools/legend_spots.py (map-entry script decides hide/show: first Hall of Fame (HOFN var 0x413E >= 1) + Johto badges + NOT caught;
talk script: cry, WildBattle at level 60 + 5 x Johto badges, caught -> gone for good, otherwise back on the next map entry; lost -> the usual white-out). Hide flags are DAILY-range flags recomputed on every map entry (0xACC-0xACE: checked at instruction level, no script / actor / event uses them).
  Groudon    map 524 (Embedded Tower, Groudon's chamber) tile (19, 12), 8 badges, HeartGold's own Groudon overworld model (sprite 1044); the chamber's native Groudon actor (16, 11, hide flag 720) is untouched.
  Heatran    map 461 (Mt. Silver Cave, dead-end room) tile (7, 6), 6 badges, its 32 x 32 follower model (2500 + species id 485).
  Regigigas  map 456 (Seafoam Islands bottom floor, beside Articuno) tile (29, 23), 8 badges, the borrowed person sprite 127 (its icon model was made for the Tower and is free now: Regigigas has a 64 x 64 follower, which crashes the scene).
Prototype 0294 (NOT built: the actors never appear on Route 25 / the National Park, see plan item 116) would add the two SECOND-Hall-of-Fame spots (HOFN var 0x413E >= 2: the Johto league win, the same test the card book uses for the Johto Elite Four):
  Cresselia  map 29 (Route 25) tile (1421, 38): the grassy hill with the wooden steps east of Bill's house (owner: "The hill east of Bill's House. The hill with steps."), 8 badges, its 32 x 32 follower model (2500 + 488).
  Shaymin    map 96 (Johto National Park) tile (62, 50): the big lawn south of the pond (owner: "Johto National Park"), 8 badges, its follower model (2500 + 492).
Darkrai (random night encounter, 1 %, one per save) and Manaphy (the Manaphy Egg as Mom's last fixed gift) are not built yet.
Usage (from yellow-heartgold, PYTHONPATH=tools): legend_spots2.py <in 0292.nds> <out.nds>      (env SPOTS2_BADGES=0 and SPOTS2_NOHOF=1: test switches, never set in a real build)"""
import os
import struct
import sys
import ndspy.narc
import ndspy.rom
import legend_spots as ls
from map_edit import MapEdit
from opening import Script

SPOTS2 = {
    'groudon':   dict(species=383, map=524, tile=(19, 12), badges=8, sprite=1044, flag=0xACC),
    'heatran':   dict(species=485, map=461, tile=(7, 6),   badges=6, sprite=2500 + 485, flag=0xACD),
    'regigigas': dict(species=486, map=456, tile=(29, 23), badges=8, sprite=127, flag=0xACE),
}
SECOND = {                                                                         # prototype 0313: the two SECOND-Hall-of-Fame spots (built with env SPOTS2_SECOND=1, on a ROM that already has the first three)
    'cresselia': dict(species=488, map=29,  tile=(1421, 38), badges=8, sprite=2500 + 488, flag=0xACF, hof=2, actor=100, fixed_level=100),
    'shaymin':   dict(species=492, map=96,  tile=(62, 50),   badges=8, sprite=2500 + 492, flag=0xAD0, hof=2, actor=100, fixed_level=100),
}
PENDING = SECOND                                                                  # (old name)
if os.environ.get('SPOTS2_SECOND'):
    SPOTS2.clear()
    SPOTS2.update(SECOND)
elif os.environ.get('SPOTS2_PENDING'):                                            # test switch: build the two as well
    SPOTS2.update(SECOND)


def entry_script(spot, flag, with_goto):
    """legend_spots.entry_script with the Hall-of-Fame level of the spot (1 = first, 2 = second)."""
    s = Script()
    if os.environ.get('SPOTS2_SIMPLE'):                                            # test switch: only show the actor
        s.emit(31, flag)
        if with_goto:
            s.emit(22)
            s.data.extend(bytes(4))
        else:
            s.emit(2)
        return s
    s.emit(41, ls.E_COUNT, 0)
    for badge in range(8):
        s.emit(294, badge, ls.E_TMP).emit(39, ls.E_COUNT, ls.E_TMP)
    s.compare(ls.HOFN, spot.get('hof', 1)).jump('hide', 0)
    s.compare(ls.E_COUNT, spot['badges']).jump('hide', 0)
    if not os.environ.get('SPOTS2_NOCAUGHT'):                                   # test switch
        s.emit(336, spot['species'], ls.E_TMP).compare(ls.E_TMP, 1).jump('hide', 1)
    s.emit(31, flag).jump('done')
    s.label('hide').emit(30, flag)
    s.label('done')
    if with_goto:
        s.emit(22)
        s.data.extend(bytes(4))
    else:
        s.emit(2)
    return s


def patch(rom):
    report = {}
    icon_spots = [spot for spot in SPOTS2.values() if spot.get('icon')]
    if icon_spots:                                                                  # a borrowed person model with the species' menu icon (Shaymin: its own follower model (sprite 2992) shows but swallows the A button, found 2026-11-18)
        pool = ls.borrowable(rom, len(icon_spots))
        models_id = rom.filenames.idOf('a/0/8/1')
        models = ndspy.narc.NARC(rom.files[models_id])
        for spot, (sprite, model) in zip(icon_spots, pool):
            data, _, _ = ls.model_bytes(bytes(models.files[model]), ls.sheet_of(ls.icon_frames(rom, spot['species'])))
            models.files[model] = data
            spot['sprite'] = sprite
        rom.files[models_id] = models.save()
    for name, spot in SPOTS2.items():
        spot = dict(spot)
        if os.environ.get('SPOTS2_SPRITE') is not None:
            spot['sprite'] = int(os.environ['SPOTS2_SPRITE'])                     # test switch
        for item in filter(None, os.environ.get('SPOTS2_TILES', '').split(';')):          # test switch: name=x,z
            k, v = item.split('=')
            if k == name:
                spot['tile'] = tuple(int(c) for c in v.split(','))
        if os.environ.get('SPOTS2_FLAG') is not None:
            spot['flag'] = int(os.environ['SPOTS2_FLAG'], 0)                      # test switch
        if os.environ.get('SPOTS2_HOF') is not None:
            spot['hof'] = int(os.environ['SPOTS2_HOF'])                           # test switch
        if os.environ.get('SPOTS2_BADGES') is not None:
            spot['badges'] = int(os.environ['SPOTS2_BADGES'])
        e = MapEdit(rom, spot['map'])
        actors = e.groups[1]
        actor_id = spot.get('actor') or max(struct.unpack_from('<H', a, 0)[0] for a in actors) + 1        # id 100 for the two Second-Hall-of-Fame spots: on Route 25 an appended actor with the next free id (10) never shows (ids 3, 9 and 100 do; 11 and 30 did not either; cause unknown), so id 100 is used on both maps
        if os.environ.get('SPOTS2_ID') and name in ('cresselia', 'shaymin'):                       # test switch: another actor id
            actor_id = int(os.environ['SPOTS2_ID'])
        talk_built = ls.talk_script(spot, spot['flag'], actor_id)
        talk = e.script(lambda add: talk_built.finish())
        if os.environ.get('SPOTS2_REPOINT') and name == 'shaymin':                      # test switch: point an existing (unused) script id at the new talk script and use that id
            n = int(os.environ['SPOTS2_REPOINT'])
            new_at = ls.script_start(e.bank, talk)
            struct.pack_into('<I', e.bank, 4 * (n - 1), new_at - (4 * (n - 1) + 4))
            talk = n
        if os.environ.get('SPOTS2_TALK') and name == 'shaymin':                        # test switch: use an existing script id as the talk script
            talk = int(os.environ['SPOTS2_TALK'])
        rec = bytearray(32)
        struct.pack_into('<7H', rec, 0, actor_id, spot['sprite'], 0, 0, spot['flag'], talk, 1)
        struct.pack_into('<HH', rec, 24, *spot['tile'])
        if os.environ.get('SPOTS2_CLONE') and name == 'cresselia':                    # test switch: clone an existing actor row
            rec = bytearray(actors[int(os.environ['SPOTS2_CLONE'])])
            struct.pack_into('<HH', rec, 0, actor_id, struct.unpack_from('<H', rec, 2)[0])
            struct.pack_into('<HH', rec, 24, *spot['tile'])
        if os.environ.get('SPOTS2_REPLACE') and name == 'cresselia':                  # test switch: put the record in an existing actor's slot (keeps its id) instead of appending
            old_id = struct.unpack_from('<H', actors[int(os.environ['SPOTS2_REPLACE'])], 0)[0]
            struct.pack_into('<H', rec, 0, old_id)
            actors[int(os.environ['SPOTS2_REPLACE'])] = bytes(rec)
        else:
            actors.append(bytes(rec))
        if os.environ.get('SPOTS2_DROP') and name == 'cresselia':                      # test switch: drop an existing actor to see whether the patched event file is the one used
            del actors[int(os.environ['SPOTS2_DROP'])]
        header_id = struct.unpack_from('<H', e.d, e.at + 8)[0]
        header = bytes(e.scripts.files[header_id])
        rows, at = [], 0
        while header[at] != 0:
            rows.append((header[at], struct.unpack_from('<I', header, at + 1)[0]))
            at += 5
        tail = header[at:]
        original = next((v for t, v in rows if t == 2), None)
        built = entry_script(spot, spot['flag'], original is not None)
        code = built.finish()
        entry = e.script(lambda add: code)
        if original is not None:
            new_start, old_start = ls.script_start(e.bank, entry), ls.script_start(e.bank, original)
            fix = new_start + len(code) - 4
            struct.pack_into('<i', e.bank, fix, old_start - (fix + 4))
            rows = [(2, entry) if t == 2 else (t, v) for t, v in rows]
        else:
            rows = sorted(rows + [(2, entry)])
        if not os.environ.get('SPOTS2_NOENTRY'):                                   # test switch
            e.scripts.files.append(b''.join(struct.pack('<BI', t, v) for t, v in rows) + tail)
            struct.pack_into('<H', e.d, e.at + 8, len(e.scripts.files) - 1)
        e.save()
        report[name] = dict(map=spot['map'], actor=actor_id, talk=talk, entry=entry, original_entry=original, flag=hex(spot['flag']))
    return report


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    for k, v in patch(rom).items():
        print(k, v)
    rom.saveToFile(sys.argv[2])
