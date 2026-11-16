"""Prototype 0315 (owner 2026-11-19: "build the Jesse/James/Meowth plan", plan items 130d-130i): JESSE and JAMES as TWO trainers in REAL double battles.
 - Classes 131 (Jesse) and 132 (James), both labelled "Rocket" (text banks 730 / 731); trainer names "Jesse" / "James" (bank 729). Their battle pictures are the owner's Jessie / James
   64 x 64 pictures (jesse_james_art.py) written in class 129's native layout; the intro hook (ARM9 0x1FFF088, the table lookup that gives a class its transition and Rocket music) is rewritten
   so classes 129-132 all get Rocket's transition and music (same 48 bytes, the table pointer is kept). Prize money for these classes falls back to the table's default row (class 2).
 - Ten new records, taken from the unused filler ids (one Magikarp, level 2) that trainer_alloc.py left: Jesse / James for Mt. Moon (Lv 14), Celadon Rocket Hideout (25), Pokemon Tower (27), Silph Co. (31), Viridian Gym (50).
   Teams are the owner's (plan 130g); moves are Yellow's where Yellow gives them, level-up defaults otherwise.
 - The three existing scenes (Mt. Moon B2F, Pokemon Tower 7F, Rocket Hideout B4F) run `TrainerBattle <Jesse>, <James>` instead of `TrainerBattle <old>, 0` (command 213 with a second opponent =
   a TAG double battle, one trainer per side); their actors (and the unused sprite ids 91 / 92) use the owner's overworld art. Meowth never battles.
 - Not here: Silph Co. 11F (silph_jj.py) and Viridian Gym (viridian_jj.py) use the ids this tool allocates (find_ids).
Usage (from yellow-heartgold, PYTHONPATH=tools): jesse_james.py <in.nds> <out.nds>"""
import json
import struct
import sys
import ndspy.narc
import ndspy.rom
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
from opening import events_decode, events_encode, encode_text
from parcel_quest import PH
from prototype import decode_messages, encode_messages
import flag_safety
import jesse_james_art as art
import tower_scenes as ts

JESSE, JAMES = 131, 132
CLASS_TEMPLATE = 129                     # a class picture in the native layout (mtmoon_art.py)
SPRITE_JESSE, SPRITE_JAMES = 91, 92      # actor sprite ids (files 1861 / 1862)
MODEL_JESSE, MODEL_JAMES = 1861, 1862
HOOK, HOOK_LEN = 0x1FFF088, 48
OLD_TRAINERS = {'mtmoon': 777, 'tower': 860, 'hideout': 871}
SCENES = {'mtmoon': (1250, 777, 557), 'tower': (1179, 860, 546), 'hideout': (1259, 871, 563)}     # script bank, old trainer id, map
EVENT_ACTORS = {694: {0: SPRITE_JESSE, 1: SPRITE_JAMES}, 752: {2: SPRITE_JESSE, 3: SPRITE_JAMES}}   # Tower 7F, Hideout B4F: actor id -> sprite (Mt. Moon already uses 91 / 92)

# species ids: Ekans 23, Arbok 24, Koffing 109, Weezing 110, Lickitung 108, Weepinbell 70, Victreebel 71
# moves (Gen 4 ids): Tackle 33, Wrap 35, Leer 43, Poison Sting 40, Smog 123, Sludge 124, Bite 44, Glare 137, Supersonic 48, Stomp 23, Disable 50, Vine Whip 22,
#   Sleep Powder 79, Poison Powder 77, Razor Leaf 75, Acid 51, Sludge Bomb 188, Screech 103, Slam 21, Selfdestruct 120
TEAMS = {
    'mtmoon': {'jesse': [(14, 23, (35, 43, 40, 0))], 'james': [(14, 109, (33, 123, 0, 0))]},
    'hideout': {'jesse': [(25, 24, (44, 43, 40, 137)), (25, 108, (35, 48, 23, 50))], 'james': [(25, 110, (33, 123, 124, 0)), (25, 70, (22, 35, 79, 77))]},
    'tower': {'jesse': [(27, 24, (44, 43, 40, 137)), (27, 108, (35, 48, 23, 50))], 'james': [(27, 110, (33, 123, 124, 0)), (27, 71, (22, 79, 77, 75))]},
    'silph': {'jesse': [(31, 24, (44, 43, 40, 137)), (31, 108, (35, 48, 23, 50))], 'james': [(31, 110, (33, 123, 124, 0)), (31, 71, (22, 79, 77, 75))]},
    'viridian': {'jesse': [(50, 24, (44, 137, 51, 188)), (50, 108, (21, 23, 103, 50))], 'james': [(50, 110, (123, 188, 120, 33)), (50, 71, (75, 79, 77, 51))]},
}
# battle texts: the three kinds (before the battle, when the trainer loses, after) of the old record; Viridian Gym has placeholders (the owner owns the wording)
VIRIDIAN_TEXT = ['Prepare for trouble!\rAnd make it double!', 'Looks like we lost...\rAgain!', 'The Earth Badge is yours,\rtwerp! Now scram!']


def party(team):
    return b''.join(struct.pack('<BBHH4HH', 128, 0, level, species, *moves, 0) for level, species, moves in team)


def assemble_hook(old_literal):
    source = f'''
movs r1, #0x81
subs r1, r0, r1
cmp r1, #3
bls rocket
ldr r3, lit
movs r2, #0
loop:
ldrh r1, [r3]
lsls r1, r1, #22
lsrs r1, r1, #22
cmp r0, r1
bne next
ldrh r0, [r3]
lsls r0, r0, #16
lsrs r0, r0, #26
bx lr
next:
adds r2, #1
adds r3, #2
cmp r2, #0x22
blo loop
movs r0, #0x29
bx lr
rocket:
movs r0, #0x1d
bx lr
.align 2
lit: .word {old_literal}
'''
    raw, _ = Ks(KS_ARCH_ARM, KS_MODE_THUMB).asm(source, addr=HOOK)
    code = bytes(raw)
    assert len(code) == HOOK_LEN + 4, len(code)
    for i in Cs(CS_ARCH_ARM, CS_MODE_THUMB).disasm(code[:HOOK_LEN], HOOK):
        assert not i.mnemonic.endswith('.w'), i
    return code


def patch_hook(rom):
    main = rom.loadArm9()
    itcm = main.sections[1]
    assert itcm.ramAddress == 0x01FF8000
    at = HOOK - itcm.ramAddress
    old = bytes(itcm.data[at:at + HOOK_LEN + 4])
    assert old[:HOOK_LEN] == bytes.fromhex(
        '812801d11d207047094b002219888905890d884205d106485100405a0004800e704701320233222af0d32920704700bf'), old.hex()
    literal = struct.unpack_from('<I', old, HOOK_LEN)[0]
    new = assemble_hook(literal)
    itcm.data[at:at + HOOK_LEN + 4] = new
    rom.arm9 = main.save(compress=True)
    return dict(hook=hex(HOOK), table=hex(literal))


def patch_classes(rom):
    resources = ndspy.narc.NARC(rom.getFileByName('a/0/5/8'))
    template = [bytes(resources.files[CLASS_TEMPLATE * 5 + k]) for k in range(5)]
    for cls, name in ((JESSE, 'Jessie'), (JAMES, 'James')):
        for k, data in enumerate(art.battle_picture(name, template)):
            resources.files[cls * 5 + k] = data
    rom.setFileByName('a/0/5/8', resources.save())
    texts = ndspy.narc.NARC(rom.getFileByName('a/0/2/7'))
    for bank in (730, 731):
        key, rows = decode_messages(texts.files[bank])
        for cls in (JESSE, JAMES):
            rows[cls] = decode_messages(encode_text(['Rocket'], PH))[1][0]
        texts.files[bank] = encode_messages(key, rows)
    rom.setFileByName('a/0/2/7', texts.save())


def patch_sprites(rom):
    models = ndspy.narc.NARC(rom.getFileByName('a/0/8/1'))
    for model, name in ((MODEL_JESSE, 'Jessie'), (MODEL_JAMES, 'James')):
        models.files[model] = art.model_bytes(bytes(models.files[model]), art.overworld_sheet(name))
    rom.setFileByName('a/0/8/1', models.save())
    events = ndspy.narc.NARC(rom.getFileByName('a/0/3/2'))
    changed = {}
    for eid, actors in EVENT_ACTORS.items():
        g = events_decode(bytes(events.files[eid]))
        for n, row in enumerate(g[1]):
            aid = struct.unpack_from('<H', row, 0)[0]
            if aid in actors:
                row = bytearray(row)
                assert struct.unpack_from('<H', row, 2)[0] in (221, 222), (eid, aid)
                struct.pack_into('<H', row, 2, actors[aid])
                g[1][n] = bytes(row)
                changed[(eid, aid)] = actors[aid]
        events.files[eid] = events_encode(g)
    assert len(changed) == 4, changed
    rom.setFileByName('a/0/3/2', events.save())
    return changed


def free_ids(book, count, rom=None):
    filler = struct.pack('<BB3H4H', 128, 0, 2, 129, 0, 33, 0, 0, 0)
    free = [t for t in range(738, len(book.trainers.files)) if book.parties.files[t] == filler]
    events = [a for raw in book.events.files for g in events_decode(raw) for a in g]
    free = [t for t in free
            if not any(b'\xd5\x00' + struct.pack('<H', t) in raw for raw in book.scripts.files)
            and not any(struct.pack('<H', 3000 + t - 1) in a or struct.pack('<H', 5000 + t - 1) in a for a in events)]
    if rom is not None:                              # defeat flag 0x550 + id must not be a flag HeartGold's own code reads (flag_safety.py)
        free = [t for t in free if flag_safety.is_free(rom, 0x550 + t) and 0x550 + t not in flag_safety.RESERVED]
    assert len(free) >= count, len(free)
    return free[:count]


def old_texts(book, tid):
    at = struct.unpack_from('<H', book.ofs, tid * 2)[0]
    return [book.lines[at // 4 + k] for k in range(3)]


def patch_trainers(rom):
    book = ts.TrainerBook(rom)
    keys = [(place, who) for place in TEAMS for who in ('jesse', 'james')]
    ids = dict(zip(keys, free_ids(book, len(keys), rom)))
    base = bytes(book.trainers.files[777])
    for (place, who), tid in ids.items():
        team = TEAMS[place][who]
        row = bytearray(base)
        row[0], row[1], row[3], row[4:12], row[16] = 1, JESSE if who == 'jesse' else JAMES, len(team), bytes(8), 0
        struct.pack_into('<I', row, 12, 1)
        book.trainers.files[tid], book.parties.files[tid] = bytes(row), party(team)
        book.names[tid] = decode_messages(encode_text([who.capitalize()], PH))[1][0]
        at = struct.unpack_from('<H', book.ofs, tid * 2)[0]
        assert struct.unpack_from('<2H', book.table, at) == (tid, 0), (tid, at)
        if place == 'viridian':
            texts = [decode_messages(encode_text([t], PH))[1][0] for t in VIRIDIAN_TEXT]
        elif place == 'silph':
            texts = old_texts(book, OLD_TRAINERS['tower'])
        else:
            texts = old_texts(book, OLD_TRAINERS[place])
        for k in range(3):
            book.lines[at // 4 + k] = texts[k]
    book.save()
    return {f'{p}:{w}': t for (p, w), t in ids.items()}


def find_ids(rom):
    """-> {place: (jesse id, james id)} read back from the ROM (classes 131 / 132 and the level of the first Pokemon)."""
    trainers = ndspy.narc.NARC(rom.getFileByName('a/0/5/5'))
    parties = ndspy.narc.NARC(rom.getFileByName('a/0/5/6'))
    level_place = {14: 'mtmoon', 25: 'hideout', 27: 'tower', 31: 'silph', 50: 'viridian'}
    out = {}
    for tid, row in enumerate(trainers.files):
        if len(row) > 1 and row[1] in (JESSE, JAMES):
            place = level_place[struct.unpack_from('<H', parties.files[tid], 2)[0]]
            out.setdefault(place, [None, None])[0 if row[1] == JESSE else 1] = tid
    return {p: tuple(v) for p, v in out.items()}


def rewire(rom, ids):
    scripts = ndspy.narc.NARC(rom.getFileByName('a/0/1/2'))
    report = {}
    for place, (bank, old, _) in SCENES.items():
        data = bytearray(scripts.files[bank])
        pattern = struct.pack('<HHH', 213, old, 0)
        sites = [i for i in range(len(data) - 5) if bytes(data[i:i + 6]) == pattern]
        assert len(sites) == 1, (place, sites)
        struct.pack_into('<HH', data, sites[0] + 2, *ids[place])
        scripts.files[bank] = bytes(data)
        report[place] = dict(bank=bank, offset=sites[0], jesse=ids[place][0], james=ids[place][1])
    rom.setFileByName('a/0/1/2', scripts.save())
    return report


def patch(rom):
    report = {}
    patch_classes(rom)
    report['hook'] = patch_hook(rom)
    report['sprites'] = {f'{e}:{a}': s for (e, a), s in patch_sprites(rom).items()}
    report['ids'] = patch_trainers(rom)
    report['rewired'] = rewire(rom, find_ids(rom))
    return report


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(json.dumps(patch(rom), indent=1))
    rom.saveToFile(sys.argv[2])
