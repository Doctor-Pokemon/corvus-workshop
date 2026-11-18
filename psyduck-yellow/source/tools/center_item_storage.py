"""ROM 0340 (owner 2026-11-16): the Player's PC in EVERY native Pokemon Center gets the same Item Storage menu as the bedroom PC.

Background: the Center PC is common script 2010 (index 10 of script bank a/0/1/2 #3, messages in text bank a/0/2/7 #40). Its "Player's PC" branch only offered
Mailbox (and the capsule / photo services). tools/player_pc.py was written with a service_only mode for exactly this; parcel_quest.py used it on ONE Center clone
(Viridian, map 501; the Route 3 and Pewter clones copy that). This tool applies the same wrapper to the shared script itself, so every Center that still runs the
native PC (Vermilion, Lavender, Celadon, ... and every Johto Center) gets it. The three clones keep their own copies (unchanged).

Method (as parcel_quest.center_assets, minus the Viridian-only actors):
- the service script is regenerated with the bedroom's CURRENT parameters (checked against the live bedroom script, so storage, charms and tossing rules are identical)
  and appended to bank 3, followed by a wrapper 'Call service; GoTo root menu'; the GoTo that ends the native Player's PC login is retargeted to the wrapper.
- the 41 messages the script uses are copied from the bedroom's live text bank to the end of text bank 40 (text_offset = old count); old message ids do not move.
No ARM9 / overlay change, no new flag or variable (INIT 0x4166 etc. are the bedroom's).
Usage (from yellow-heartgold, PYTHONPATH=tools): center_item_storage.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.narc
import ndspy.rom
import player_pc
from opening import command
from parcel_quest import split_bank
from prototype import decode_messages, encode_messages
from start_supplies import MAX_REPEL, RARE_CANDY, STACK
from viridian_tutorial import TABLE

BEDROOM = 506
STD_BANK, STD_TEXT = 3, 40
PC_SCRIPT, ROOT_IN_SCRIPT = 10, 0x32   # script 2010 = index 10; its Center PC root menu sits 0x32 bytes in (parcel_quest's 0xA2E on the stock bank, which has one script less in its table)
USED_MESSAGES = 41    # message ids 0..40 are the ones the service script uses
PARAMS = dict(evolution_items=True, shiny_charm=True, friendship_charm=True,
              starting_stacks=((MAX_REPEL, STACK), (RARE_CANDY, STACK)), evolution_quantity=STACK)


def patch(rom):
    main = rom.loadArm9()
    d = bytes(main.sections[0].data)
    scripts = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/1/2')])
    texts = ndspy.narc.NARC(rom.files[rom.filenames.idOf('a/0/2/7')])
    bed_sid, _, bed_tid = struct.unpack_from('<3H', d, TABLE + BEDROOM * 24 + 6)
    bed = split_bank(scripts.files[bed_sid])[1]
    regen = player_pc.script(**PARAMS)
    assert bed.rstrip(b'\0') == regen.rstrip(b'\0'), 'the bedroom PC script is not the expected regeneration'
    _, bed_msgs = decode_messages(texts.files[bed_tid])
    assert len(bed_msgs) >= USED_MESSAGES
    key, std = decode_messages(texts.files[STD_TEXT])
    count = len(std)
    assert count + USED_MESSAGES < 255, 'message ids are one byte'
    std.extend(bed_msgs[:USED_MESSAGES])
    texts.files[STD_TEXT] = encode_messages(key, std)

    native = bytearray(scripts.files[STD_BANK])
    signature = command(73, 1548) + command(190) + b'\0' + command(45) + b'\x24' + command(22)
    assert native.count(signature) == 1, 'native Player PC login not found exactly once'
    at = native.find(signature)
    goto = at + len(signature) - 2
    ROOT = struct.unpack_from('<I', native, PC_SCRIPT * 4)[0] + PC_SCRIPT * 4 + 4 + ROOT_IN_SCRIPT
    assert native[ROOT:ROOT + 3] == command(190) + b'\0', 'Center PC root menu moved'
    service = player_pc.script(**PARAMS, text_offset=count, service_only=True)
    service_at = (len(native) + 3) & ~3
    native.extend(b'\0' * (service_at - len(native)))
    native.extend(service)
    wrapper = (len(native) + 3) & ~3
    native.extend(b'\0' * (wrapper - len(native)))
    native.extend(command(26) + struct.pack('<i', service_at - wrapper - 6))
    native.extend(command(22) + struct.pack('<i', ROOT - (wrapper + 6) - 6))
    struct.pack_into('<i', native, goto + 2, wrapper - goto - 6)
    scripts.files[STD_BANK] = bytes(native)

    rom.files[rom.filenames.idOf('a/0/1/2')] = scripts.save()
    rom.files[rom.filenames.idOf('a/0/2/7')] = texts.save()
    return dict(text_offset=count, service_at=hex(service_at), wrapper=hex(wrapper), goto=hex(goto), bank_len=len(native))


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
