"""PROTOTYPE 0320 (owner 2026-11-19): "Add Trick Room to Celadon Department Store's TM stock? Also, take HMs out of the shop(s), if they're still there."
Celadon's TM clerk (map 372, shop call with mart id 20 = native mart table entry 20 at ARM9 0x0210FA3C + 4 * 20) sells the list at ITCM 0x01FFF1B4: HM02 FLY (price 0; a leftover of the TEMPORARY testing_travel.py of prototype 0020, now obsolete:
Surge gives Fly, hm_gym_gifts.py) followed by twelve TMs. This patch takes every HM item (420-427 = HM01-HM08) out of every native mart list (only entry 20 had one) and appends TM092 TRICK ROOM (item 419, price 12000 like the other special TMs) to Celadon's list.
The list keeps its length (13 items + 0xFFFF): the HM slot is the one Trick Room takes. The Mart clerks, the shared Kanto stock, the League shop and the Mega shop were scanned too: no other shop sells an HM.
Usage (from yellow-heartgold, PYTHONPATH=tools): celadon_tm_stock.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.rom

overlay131 = None
TABLE, CELADON_TM_ENTRY = 0x0210FA3C, 20
HMS = range(420, 428)
TRICK_ROOM = 419                                      # TM092


def locate(rom, main, address):
    for section in main.sections:
        if section.ramAddress <= address < section.ramAddress + len(section.data):
            return section, address - section.ramAddress
    ov = overlay131
    if ov.ramAddress <= address < ov.ramAddress + len(ov.data):
        return ov, address - ov.ramAddress
    raise ValueError(hex(address))


def read_list(data, at):
    items = []
    while True:
        v = struct.unpack_from('<H', data, at + 2 * len(items))[0]
        if v == 0xFFFF:
            return items
        items.append(v)


def patch(rom):
    global overlay131
    main = rom.loadArm9()
    overlay131 = rom.loadArm9Overlays()[131]
    section0, base = locate(rom, main, TABLE)
    report = {'removed': {}}
    changed_overlay = False
    for entry in range(30):
        pointer = struct.unpack_from('<I', section0.data, base + 4 * entry)[0]
        owner, at = locate(rom, main, pointer)
        items = read_list(owner.data, at)
        hms = [i for i in items if i in HMS]
        if entry == CELADON_TM_ENTRY:
            assert len(items) == 13 and items[0] == 421 and TRICK_ROOM not in items, items
            new = [i for i in items if i not in HMS] + [TRICK_ROOM]
        elif hms:
            new = [i for i in items if i not in HMS]
        else:
            continue
        struct.pack_into('<%dH' % (len(new) + 1), owner.data, at, *new, 0xFFFF)
        report['removed'][entry] = hms
        if owner is not main.sections[1] and owner is not main.sections[0]:
            changed_overlay = True
            rom.files[owner.fileID] = owner.save(compress=owner.compressed)
    rom.arm9 = main.save(compress=True)
    assert not changed_overlay, 'a mart list lives in an overlay: save the overlay table too'
    report['celadon'] = new
    return report


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
