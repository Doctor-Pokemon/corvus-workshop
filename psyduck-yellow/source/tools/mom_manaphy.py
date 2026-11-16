"""Prototype 0295 (owner 2026-11-18): the MANAPHY EGG is MOM's final gift ("There's already a Manaphy Egg Mystery Gift. So we can just have that Manaphy Egg be Mom's final gift before the Berries begin repeating indefinitely").
HeartGold's Mom gifts (src/mom_gift.c, read from the pret decomp, table checked in this ROM at ARM9 0x02108374): nine fixed gifts at balance thresholds 900 ... 50000 and then a random berry for every 3000 of balance. The ninth (last fixed) gift is the FOCUS SASH (item 275, threshold 50000): it is the only way to ever get that queue item, so its queue entry is the marker for "final gift".
The delivery man (Pokemon Centers; script 3 of script bank 144 = pret scr_seq_0144, text bank 209) peeks the queue with command 811, checks bag space, gives the item and pops the queue with command 812.
CHANGE: the 6-byte `ScrCmd_811` at offset 499 of bank 144 becomes a GoTo to a new block appended to the bank (the old bytes stay as dead code). The block repeats the 811 and, when the queued item is the Focus Sash, replaces the item by the Egg: party full -> a line and stop (the gift stays queued; nothing is popped); otherwise pop the queue (812), GiveEgg Manaphy (Mystery Zone met location), fanfare, HeartGold's own Mystery Gift line "<PLAYER> received the MANAPHY EGG!" (text 13 of bank 209), then on to the delivery man's normal closing line. Every other gift continues in the old code unchanged.
New text (bank 209): the delivery man's lead-in and the party-full line are PLACEHOLDERS (the owner owns the wording).
Not changed: Mom's phone call still names the queued item (Focus Sash) when she announces the final gift; the table and the berry gifts stay as they are.
Usage (from yellow-heartgold, PYTHONPATH=tools): mom_manaphy.py <in.nds> <out.nds>      (env MOM_MANAPHY_TEST=1: TEST ONLY, the delivery man always sees a queued Focus Sash)"""
import os
import struct
import sys
import ndspy.narc
import ndspy.rom
from opening import Script, encode_text
from parcel_quest import PH
from prototype import decode_messages, encode_messages

BANK, TEXT = 144, 209
SITE = 499                                              # ScrCmd_811 0x8004 0x8005 in script 3 (hg_dis)
BACK = 505                                              # the instruction after it (HasSpaceForItem)
POP = 532                                               # after CallStd give-item + ScrCmd_812: UnsetPhoneCallTrigger, then the closing line
COMPARE_AT = 408                                        # CompareVarToValue 0x800c 0 (queue empty?) -> test variant compares with 99 so the empty queue passes
FOCUS_SASH, MANAPHY, MET_MYSTERY_ZONE = 275, 490, 12
LEAD = "This is your mom's final package!\rIt's an EGG. Take good care of it!"
FULL = "Your party is full.\rMake room, then speak to me again."
EGG_LINE = 13                                           # "<PLAYER> received the MANAPHY EGG!" (HeartGold's Mystery Gift line)
OLD_811 = bytes.fromhex('2b0304800580')


def build(lead, full, test):
    s = Script()
    if test:
        s.emit(41, 0x8004, FOCUS_SASH).emit(41, 0x8005, 1)
    else:
        s.emit(811, 0x8004, 0x8005)
    s.compare(0x8004, FOCUS_SASH).jump('egg', 1)
    s.jump('back')
    s.label('egg')
    s.emit(332, 0x800C).compare(0x800C, 6).jump('full', 1)    # GetPartyCount; a full party cannot take the Egg
    s.emit(812)                                               # pop the queue
    s.emit(190).data.append(0)
    s.emit(45).data.append(lead)
    s.emit(50).emit(53)                                       # WaitButton, CloseMsg
    s.emit(138, MANAPHY, MET_MYSTERY_ZONE)                    # GiveEgg
    s.emit(78, 0x4A1)                                         # PlayFanfare (the Mystery Gift Egg fanfare)
    s.emit(190).data.append(0)
    s.emit(45).data.append(EGG_LINE)
    s.emit(79)                                                # WaitFanfare
    s.emit(50).emit(53)
    s.jump('pop')
    s.label('full')
    s.emit(45).data.append(full)
    s.emit(50).emit(53).emit(97).emit(2)                      # WaitButton, CloseMsg, ReleaseAll, End
    return s


def patch(rom):
    test = bool(os.environ.get('MOM_MANAPHY_TEST'))
    scripts_id = rom.filenames.idOf('a/0/1/2')
    scripts = ndspy.narc.NARC(rom.files[scripts_id])
    bank = bytearray(scripts.files[BANK])
    assert bytes(bank[SITE:SITE + 6]) == OLD_811, bytes(bank[SITE:SITE + 6]).hex()
    texts_id = rom.filenames.idOf('a/0/2/7')
    texts = ndspy.narc.NARC(rom.files[texts_id])
    key, rows = decode_messages(texts.files[TEXT])
    assert len(rows) == 32, len(rows)
    lead = len(rows)
    rows.extend(decode_messages(encode_text([LEAD], PH))[1])
    full = len(rows)
    rows.extend(decode_messages(encode_text([FULL], PH))[1])
    s = build(lead, full, test)
    bank.extend(b'\0' * (-len(bank) % 4))
    start = len(bank)
    s.labels['back'] = BACK - start
    s.labels['pop'] = POP - start
    code = bytearray()
    s.finish()                                                # fixups resolve against start-relative labels
    code = bytes(s.data)
    bank.extend(code)
    bank[SITE:SITE + 2] = struct.pack('<H', 22)               # GoTo block
    struct.pack_into('<i', bank, SITE + 2, start - (SITE + 6))
    if test:
        struct.pack_into('<H', bank, COMPARE_AT + 4, 99)
        i = bank.find(b'\x1e\x00\xa8\x02')
        while 0 <= i < start:                                   # the on-load scripts hide the delivery man (flag 0x2A8) while the queue is empty: ClearFlag instead
            bank[i] = 31
            i = bank.find(b'\x1e\x00\xa8\x02', i + 1)
    scripts.files[BANK] = bytes(bank)
    texts.files[TEXT] = encode_messages(key, rows)
    rom.files[scripts_id] = scripts.save()
    rom.files[texts_id] = texts.save()
    return dict(block_at=start, block_len=len(code), lead=lead, full=full, test=test)


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
