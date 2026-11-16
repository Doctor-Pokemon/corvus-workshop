"""PROTOTYPE 0332 (owner 2026-11-16: "revert Cinnabar back to its stock Heart Gold state, except BLUE shouldn't be there. It should be Giovanni there making those contemplation, and only AFTER the 1st Hall of Fame entry"; answered 'Stock island the whole game'):
Cinnabar Island (map 57) is HeartGold's own ruined island again for the whole game. The rebuilt Yellow island (cinnabar_terrain / _town / _events / _interiors / _polish, ROMs 0194-0201) was non-destructive, so this undoes exactly its four footprints:
 1. header 57: area byte 152 -> 18 (area 18 and its texture bank were copied, never changed), script bank 0x053B -> 815, text bank 0x040F -> 519, event file 829 -> 605 (stock Blue, Blaine, the unknown sprite-87 actor, the two signs and the Center door; all four stock files are byte-identical to the 0040 base);
 2. the matrix-0 cell (32, 15) land file back to 205 (the stock chunk; the rebuilt chunk stays in the NARC unused);
 3. Blaine's Seafoam stand-in gym doors (map 146 warps 4 and 5, both to map 457 anchor 0) come back, and the gym's own exit warp (map 457) leads to Seafoam again (map 146 anchor 4), as in the base ROM. The Secret Key trigger rows stay removed (blaine_guard.py: the Route 20 six-badge guard stands in for them);
 4. GIOVANNI replaces Blue as the actor at (1036, 494): sprite 385 (the Rocket boss sprite of the Hideout), his OWN hide flag (daily flag 0xAAB: Blue's 0x25A is toggled by five other script banks), shown only while HOFN (0x413E, Hall of Fame entries) >= 1. FIRST ATTEMPT (ON_LOAD row only) FAILED in the emulator: a warp into the map runs only the ON_TRANSITION script (pret field_warp_tasks.c; ON_LOAD runs when the field map is initialised, e.g. loading a save). So the flag code runs in BOTH: the level script file gets an ON_TRANSITION row = my flag code + a copy of the stock script 4 (it is self-contained: relative jumps, no messages) and an ON_LOAD row = my flag code.
Giovanni's talk script is Blue's own contemplation text with the name swapped (PLACEHOLDER: the battle-invitation sentence is dropped because there is no battle). The Mansion, Lab, Mart and Gym of the rebuilt island are unreachable (deferred: Yellow's Mansion items / Secret Key puzzle).
Usage (from yellow-heartgold, PYTHONPATH=tools): cinnabar_stock.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.narc
import ndspy.rom
import cinnabar_terrain as ct
import flag_safety
from league_farewell import page
from map_edit import MapEdit
from opening import Script, end
from viridian_guide_fix import script_extent
from viridian_tutorial import TABLE

MAP, CAVE, GYM = 57, 146, 457
STOCK = dict(area=18, scripts=815, texts=519, events=605)
STOCK_LAND = 205
HOFN = 0x413E
HIDE = 0xAAB
GIOVANNI = 385
BLUE_SPRITE, BLUE_HIDE = 375, 0x25A
GYM_WARPS = (bytes.fromhex('37001800c901000000000000'), bytes.fromhex('37001700c901000000000000'))      # Seafoam (55,24) / (55,23) -> map 457 anchor 0 (base ROM)
GYM_EXIT_NOW, GYM_EXIT_STOCK = bytes.fromhex('0e0019003900030000000000'), bytes.fromhex('0e0019009200040000000000')
LINES = [
    "Giovanni: A volcano erupts, and just like that, a whole town disappears.",
    "We can go on winning and losing in Pokémon, but if nature so much as twitches, we can be overwhelmed in a second...",
    "That's the way it is... But, anyway, I'm still a Trainer.",
]


def revert_island(rom):
    main = rom.loadArm9()
    d = main.sections[0].data = bytearray(main.sections[0].data)
    rec = TABLE + MAP * 24
    assert d[rec + 1] != STOCK['area'], 'the island is already stock'
    scripts = ndspy.narc.NARC(rom.getFileByName('a/0/1/2'))
    mats = ndspy.narc.NARC(rom.getFileByName('a/0/4/1'))
    events = ndspy.narc.NARC(rom.getFileByName('a/0/3/2'))
    old = struct.unpack_from('<H', d, rec + 1)[0] & 0xFF, struct.unpack_from('<H', d, rec + 6)[0], struct.unpack_from('<H', d, rec + 10)[0], struct.unpack_from('<H', d, rec + 16)[0]
    assert len(scripts.files[STOCK['scripts']]) == 1228 and bytes(scripts.files[STOCK['scripts']][:6]).hex() == '040100009804', 'stock Cinnabar script bank 815 has changed'
    assert struct.unpack_from('<2H', events.files[STOCK['events']], 0)[0] == 5, 'stock Cinnabar event file 605 has changed'
    m0 = bytearray(mats.files[0])
    w, h, hd, ht, n = m0[:5]
    at = 5 + n + w * h * (2 * hd + ht) + 2 * (ct.CELL[1] * w + ct.CELL[0])
    cell = struct.unpack_from('<H', m0, at)[0]
    assert cell != STOCK_LAND, 'the land cell is already stock'
    struct.pack_into('<H', m0, at, STOCK_LAND)
    mats.files[0] = bytes(m0)
    rom.setFileByName('a/0/4/1', mats.save())
    d[rec + 1] = STOCK['area']
    struct.pack_into('<H', d, rec + 6, STOCK['scripts'])
    struct.pack_into('<H', d, rec + 10, STOCK['texts'])
    struct.pack_into('<H', d, rec + 16, STOCK['events'])
    rom.arm9 = main.save(compress=True)
    return dict(was_area_scripts_texts_events=old, was_land=cell)


def restore_gym_doors(rom):
    cave = MapEdit(rom, CAVE)
    warps = [bytes(w) for w in cave.groups[2]]
    assert len(warps) == 4 and not any(w in warps for w in GYM_WARPS), [w.hex() for w in warps]
    cave.groups[2] = warps + list(GYM_WARPS)
    cave.save()
    gym = MapEdit(rom, GYM)
    assert [bytes(w) for w in gym.groups[2]] == [GYM_EXIT_NOW], [w.hex() for w in gym.groups[2]]
    gym.groups[2] = [GYM_EXIT_STOCK]
    gym.save()


def giovanni(rom):
    assert flag_safety.is_free(rom, HIDE) and HIDE not in flag_safety.RESERVED, hex(HIDE)
    e = MapEdit(rom, MAP)
    row = bytearray(e.groups[1][0])
    assert struct.unpack_from('<2H', row, 0) == (0, BLUE_SPRITE) and struct.unpack_from('<H', row, 8)[0] == BLUE_HIDE, 'actor 0 is not stock Blue'
    msgs = [e.message(page(t)) for t in LINES]

    def talk(add):
        s = Script().emit(96).emit(104)
        for m in msgs:
            s.msg(m)
        return end(s).finish()

    def flags():
        s = Script()
        s.compare(HOFN, 1).jump('show', 4)
        s.emit(30, HIDE).jump('go')
        s.label('show').emit(31, HIDE)
        s.label('go')
        return s.finish()
    stock4, _ = script_extent(bytes(e.bank), 4)                 # the stock ON_TRANSITION script (Blue / Blaine visibility); self-contained (relative jumps only, no messages)
    stock4 = stock4[:242]                                        # 242 bytes in the 0040 base ROM (anything after is alignment)
    assert len(stock4) == 242 and stock4[:6].hex() == '200089011c00' and stock4.hex().endswith('1e007d020200'), (len(stock4), stock4[:8].hex())
    talk_id = e.script(talk)
    transition_id = e.script(lambda add: flags() + stock4)       # ON_TRANSITION (warps): my flag first, then the stock script
    load_id = e.script(lambda add: flags() + b'\x02\x00')        # ON_LOAD (loading a save / returning from a menu or battle on this map)
    struct.pack_into('<H', row, 2, GIOVANNI)
    struct.pack_into('<H', row, 8, HIDE)
    struct.pack_into('<H', row, 10, talk_id)
    e.groups[1][0] = bytes(row)
    lvl = struct.unpack_from('<H', e.d, e.at + 8)[0]
    stock = bytes(e.scripts.files[lvl])
    assert stock[:5] == bytes.fromhex('0204000000') and stock[5] == 0, stock.hex()
    e.scripts.files.append(b'\x02' + struct.pack('<I', transition_id) + b'\x04' + struct.pack('<I', load_id) + b'\0\0\0\0')
    struct.pack_into('<H', e.d, e.at + 8, len(e.scripts.files) - 1)
    e.save()
    return dict(talk=talk_id, on_transition=transition_id, on_load=load_id, hide_flag=hex(HIDE))


def patch(rom, source=None):
    report = revert_island(rom)
    restore_gym_doors(rom)
    report.update(giovanni(rom))
    return report


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
