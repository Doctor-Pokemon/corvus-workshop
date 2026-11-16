"""Prototype 0286 (part 2): the Cinnabar Lab's SECOND SCIENTIST revives the fossils HeartGold's engine does not know (owner 2026-11-14: all fossils obtainable, "What about the Gen 8 Fossils?").
Found 2026-11-14: HeartGold's CountFossils / GetFossilPokemon / GetFossilMinimumAmount commands (overlay 21, 352 bytes, a 7-entry item -> species table) only know Old Amber, Helix, Dome, Root, Claw, Armor and Skull (tools/fossil_lab.py's scientist).
The Gen 5/6 fossils (Cover, Plume, Jaw, Sail) and the Gen 8 parts (Fossilized Bird / Fish / Drake / Dino) therefore need their own script, written here with plain script commands (no engine change):
  Cover 572 -> Tirtouga, Plume 573 -> Archen, Jaw 710 -> Tyrunt, Sail 711 -> Amaura (one item each);
  Bird 1105 + Drake 1107 -> Dracozolt, Bird + Dino 1108 -> Arctozolt, Fish 1106 + Drake -> Dracovish, Fish + Dino -> Arctovish (two parts each).
The script tries the eight revivals in order; for the first one the player can pay for it asks yes/no, checks for a free party slot, takes the item(s), GiveMon at Lv 20 (no nickname prompt), fanfare + 'received' line. No wait (Yellow's revival is immediate).
Texts are PLACEHOLDERS (not from the owner's lists). No flag, no variable. The scientist (sprite 338) is a new actor of the Lab (map 406); env FOSSIL2_XZ=x,z overrides the tile.
Usage (from yellow-heartgold, PYTHONPATH=tools): fossil_revive.py <in.nds> <out.nds>"""
import json
import os
import struct
import sys
import ndspy.narc
import ndspy.rom
from map_edit import MapEdit
from opening import PROJECT, Script, actor, encode_text
from parcel_quest import PH
from prototype import decode_messages

LAB, SPRITE, LEVEL = 406, 338, 20
COVER, PLUME, JAW, SAIL, BIRD, FISH, DRAKE, DINO = 572, 573, 710, 711, 1105, 1106, 1107, 1108
REVIVALS = (                                                            # (species id, items); species id = dex + 50 above dex 493
    (564 + 50, (COVER,)), (566 + 50, (PLUME,)), (696 + 50, (JAW,)), (698 + 50, (SAIL,)),
    (880 + 50, (BIRD, DRAKE)), (881 + 50, (BIRD, DINO)), (882 + 50, (FISH, DRAKE)), (883 + 50, (FISH, DINO)),
)
NAMES = {614: 'Tirtouga', 616: 'Archen', 746: 'Tyrunt', 748: 'Amaura', 930: 'Dracozolt', 931: 'Arctozolt', 932: 'Dracovish', 933: 'Arctovish'}
SPECIES_TAG = [0xFFFE, 0x100, 2, 1, 0]                                  # species name, buffer slot 1
PLAYER_TAG = [0xFFFE, 0x103, 2, 0, 0]
ITEM0, ITEM2 = [0xFFFE, 0x108, 2, 0, 0], [0xFFFE, 0x108, 2, 2, 0]


def words(*parts):
    mapping = json.loads((PROJECT / 'tools/text-map.json').read_text())
    mapping["'"] = 0x1B3
    out = []
    for p in parts:
        if isinstance(p, list):
            out += p
        elif p == 'NL':
            out.append(mapping['\\n'])
        elif p == 'SCROLL':
            out.append(0x25BD)
        else:
            out += [mapping[c] for c in p]
    return out + [0xFFFF]


def check_names(rom):
    texts = ndspy.narc.NARC(rom.getFileByName('a/0/2/7'))
    _, rows = decode_messages(texts.files[237])
    def ch(c):
        if 0x121 <= c <= 0x12A:
            return chr(48 + c - 0x121)
        if 0x12B <= c <= 0x144:
            return chr(65 + c - 0x12B)
        if 0x145 <= c <= 0x15E:
            return chr(97 + c - 0x145)
        return {0x1AE: '-', 0xE2: 'e'}.get(c, '')
    for sid, name in NAMES.items():
        got = ''.join(ch(c) for c in rows[sid] if c != 65535)
        assert got.replace('-', '').lower() == name.lower(), (sid, got)


def script(msg):
    s = Script()
    s.emit(73, 0x5DC).emit(96).emit(104)
    for i, (species, items) in enumerate(REVIVALS):
        s.label(f'r{i}')
        for item in items:
            s.emit(128, item, 1, 0x800C).compare(0x800C, 0).jump(f'r{i + 1}', 1)      # missing: try the next revival
        s.data.extend(struct.pack('<HBHHB', 202, 1, species, 0, 0))                    # BufferSpeciesName 1
        s.data.extend(struct.pack('<HBH', 194, 0, items[0]))                           # BufferItemName 0
        if len(items) == 2:
            s.data.extend(struct.pack('<HBH', 194, 2, items[1]))                       # BufferItemName 2
        s.emit(45)
        s.data.append(msg['ask2' if len(items) == 2 else 'ask1'])
        s.emit(50).emit(53)
        s.emit(63, 0x800C).compare(0x800C, 0).jump('end', 5)                           # YesNo: 0 = Yes
        s.emit(332, 0x800C).compare(0x800C, 6).jump('full', 1)                         # party full
        for item in items:
            s.emit(126, item, 1, 0x800C)
        s.emit(137, species, LEVEL, 0, 0, 0, 0x800C)                                   # GiveMon
        s.emit(78, 0x4A1)
        s.data.extend(struct.pack('<HB', 190, 0))                                      # BufferPlayersName 0
        s.data.extend(struct.pack('<HBHHB', 202, 1, species, 0, 0))
        s.emit(45)
        s.data.append(msg['got'])
        s.emit(50).emit(53).emit(79)
        s.jump('end')
    s.label(f'r{len(REVIVALS)}')
    s.emit(45)
    s.data.append(msg['none'])
    s.emit(50).emit(53)
    s.jump('end')
    s.label('full')
    s.emit(45)
    s.data.append(msg['full'])
    s.emit(50).emit(53)
    s.label('end')
    s.emit(97).emit(2)
    return s.finish()


def patch(rom):
    check_names(rom)
    e = MapEdit(rom, LAB)
    lines = dict(
        ask1=words('Shall I revive ', SPECIES_TAG, 'NL', 'from the ', ITEM0, '?'),
        ask2=words('Shall I revive ', SPECIES_TAG, 'NL', 'from the ', ITEM0, 'SCROLL', 'and the ', ITEM2, '?'),
        got=words(PLAYER_TAG, ' received the ', SPECIES_TAG, '!'),
        none=list(decode_messages(encode_text(['I can revive the newer fossils too. Bring me a COVER, PLUME, JAW or SAIL FOSSIL, or two FOSSILIZED parts.'], PH))[1][0]),
        full=list(decode_messages(encode_text(['Oops! Your party seems full. Make room first.'], PH))[1][0]),
    )
    msg = {}
    for key, row in lines.items():
        e.rows.append(row)
        msg[key] = len(e.rows) - 1
    assert len(e.rows) < 255
    code = script(msg)
    new_id = e.script(lambda add: code)
    obj = max(struct.unpack_from('<H', a, 0)[0] for a in e.groups[1]) + 1
    x, z = (int(v) for v in os.environ.get('FOSSIL2_XZ', '8,11').split(','))
    e.groups[1].append(actor(obj, SPRITE, new_id, x, z))
    e.save()
    return dict(map=LAB, script=new_id, actor=obj, tile=(x, z), messages=msg, code=len(code))


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
