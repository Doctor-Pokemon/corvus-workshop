"""Prototype 0289 (part 1): THE TICKET CLERK of the Pewter Museum gives out EVERY fossil that is not already obtainable in the ROM, a PAIR every Sunday
(owner 2026-11-14: "I wanted that clerk to be the one who gives out all of the fossils that are not already obtainable in the ROM. So generations 3 through 8", then: "every gen has a PAIR of fossils, we COULD have him give out one generation's pair together each week,
and gen8's could be paired up as Bird + Drake / Fish + Dino, OR Bird + Dino / Fish + Drake"). Steven is NOT used (0285/0286 had given him a gift: removed, his script stays vanilla).
 - THE CLERK (museum map 471, script bank 1431, actor 0: sprite 338, (26, 9), behind the desk at the east wall; his talk script 2 sells the P50 ticket): the tail 'WaitButton, CloseMsg, ReleaseAll, End' after his last line (NPCMsg 4) becomes a GoTo into a new helper that, on the gift day with the
   DAILY flag 0xACB clear, Random(5) picks a generation and gives its PAIR: Gen 3 Root 99 + Claw 100, Gen 4 Armor 104 + Skull 105, Gen 5 Cover 572 + Plume 573, Gen 6 Jaw 710 + Sail 711, or Gen 8: it ALTERNATES Bird 1105 + Drake 1107 and Fish 1106 + Dino 1108 (variable 0x40D6, owner 2026-11-14: "Two weeks, you'd have all four. And you could revive one right away"), so two Gen 8 weeks give all four parts and the first pair already revives one Pokemon;
   the revival also takes Bird + Dino and Fish + Drake from crossed weeks). Each item has its own fanfare and 'received' line. Helix, Dome and Old Amber (Gen 1) are not given: Mt. Moon and the museum already do.
   The daily flag is set after the FIRST item (a full bag after it only loses the second). The Cinnabar Lab scientists revive them (tools/fossil_lab.py: Root, Claw, Armor, Skull; tools/fossil_revive.py: Cover, Plume, Jaw, Sail and the four Gen 8 pairs).
 - 'Weekly' = once on the gift day (scripts have no calendar date): env FOSSIL_GIFT_DAY=0..6 (0 = Sunday, confirmed against the host clock), 7 = every day (a TEST switch, never set in a real build).
 - GiveItem takes a CONSTANT item id (a work variable is not resolved there); BufferPlayersName / BufferItemName take a ONE-BYTE slot, so they are packed by hand (opening.Script.emit packs every argument as 16 bits).
 - New text (PLACEHOLDER lines, not from the owner's lists): the offer and the 'received' line. Flag 0xACB is an unused daily flag; the Gen 8 alternation uses variable 0x40D6 (checked: it appears in no script bank and no code blob).
Usage (from yellow-heartgold, PYTHONPATH=tools): fossil_gift.py <in 0284.nds> <out.nds>"""
import json
import os
import struct
import sys
import ndspy.rom
from legend_spots import script_start
from map_edit import MapEdit
from opening import PROJECT, Script, encode_text
from parcel_quest import PH
from prototype import decode_messages

MUSEUM = 471
CLERK_SPRITE, CLERK_TALK = 338, 2
DAY = int(os.environ.get('FOSSIL_GIFT_DAY', '0'))                      # 0 = Sunday ... 6 = Saturday, 7 = every day (test)
GEN_PAIRS = ((99, 100), (104, 105), (572, 573), (710, 711))                          # Gen 3 Root + Claw, Gen 4 Armor + Skull, Gen 5 Cover + Plume, Gen 6 Jaw + Sail
GEN8_PAIRS = ((1105, 1107), (1106, 1108))                                            # Bird + Drake, then Fish + Dino (the owner's first pairing); the revival also accepts Bird + Dino and Fish + Drake
GEN8_STAGE = 0x40D6                                                                  # persistent variable: 0 = Bird + Drake next, 1 = Fish + Dino next (appears in no script bank and no code blob)
CLERK_FLAG_DAILY = 0xACB
CLERK_OFFER = 'These odd fossils keep turning up around here. Please, take this pair!'
ITEM_TAG = [0xFFFE, 0x108, 2, 1, 0]                                    # item name, buffer slot 1
PLAYER_TAG = [0xFFFE, 0x103, 2, 0, 0]                                  # player name, buffer slot 0
TAIL = struct.pack('<4H', 50, 53, 97, 2)                               # WaitButton, CloseMsg, ReleaseAll, End


def text_words(text):
    mapping = json.loads((PROJECT / 'tools/text-map.json').read_text())
    mapping["'"] = 0x1B3
    return [mapping[c] for c in text]


def give_pair(s, pair, flag, done, stage=None):
    """GiveItem x2 with the 'received' line after each; the daily flag is set after the FIRST item (a full bag after it only loses the second)."""
    for k, item in enumerate(pair):
        s.emit(125, item, 1, 0x800C).compare(0x800C, 0).jump(done, 1)              # bag full: stop quietly
        if k == 0:
            s.emit(30, flag)
            if stage:
                s.emit(41, *stage)                                                 # SetVar: the other Gen 8 pair next time
        s.data.extend(struct.pack('<HB', 190, 0))                                  # BufferPlayersName 0
        s.data.extend(struct.pack('<HBH', 194, 1, item))                           # BufferItemName 1, item
        s.emit(78, 0x4A1)
        s.emit(45)
        s.data.append(GOT_ROW[0])
        s.emit(50).emit(53).emit(79)


def gift_script(prefix, flag, m_offer, m_got):
    GOT_ROW[0] = m_got
    s = Script()
    s.data.extend(prefix)
    if DAY < 7:
        s.emit(484, 0x8004).compare(0x8004, DAY).jump('done', 5)                # not the gift day
    s.emit(32, flag).jump('done', 1)                                            # already given today
    s.emit(45)
    s.data.append(m_offer)
    s.emit(50).emit(53)
    if os.environ.get('FOSSIL_TEST_GEN'):                                       # TEST switch (never set in a real build): force one generation index (4 = Gen 8)
        s.emit(41, 0x8004, int(os.environ['FOSSIL_TEST_GEN']))
    else:
        s.emit(380, 0x8004, len(GEN_PAIRS) + 1)                                 # Random: one generation (Gen 3, 4, 5, 6, 8)
    for i in range(len(GEN_PAIRS)):
        s.compare(0x8004, i).jump(f'p{i}', 1)
    s.compare(GEN8_STAGE, 0).jump('q0', 1)                                      # Gen 8: alternate Bird + Drake / Fish + Dino, so two Gen 8 weeks give all four parts
    s.jump('q1')
    for i, pair in enumerate(GEN_PAIRS):
        s.label(f'p{i}')
        give_pair(s, pair, flag, 'done')
        s.jump('done')
    for i, pair in enumerate(GEN8_PAIRS):
        s.label(f'q{i}')
        give_pair(s, pair, flag, 'done', stage=(GEN8_STAGE, 1 - i))
        s.jump('done')
    s.label('done')
    s.emit(97).emit(2)
    return s.finish()


GOT_ROW = [0]


def two_messages(e, offer):
    e.rows.append(list(decode_messages(encode_text([offer], PH))[1][0]))
    m_offer = len(e.rows) - 1
    e.rows.append(PLAYER_TAG + text_words(' received the ') + ITEM_TAG + text_words('!') + [0xFFFF])
    m_got = len(e.rows) - 1
    assert m_got < 255
    return m_offer, m_got


def patch_clerk(e):
    idx = next(i for i, a in enumerate(e.groups[1]) if struct.unpack_from('<H', a, 2)[0] == CLERK_SPRITE and struct.unpack_from('<H', a, 10)[0] == CLERK_TALK and struct.unpack_from('<2H', a, 24) == (26, 9))
    m_offer, m_got = two_messages(e, CLERK_OFFER)
    helper = gift_script(struct.pack('<2H', 50, 53), CLERK_FLAG_DAILY, m_offer, m_got)
    helper_id = e.script(lambda add: helper)                                   # the header may grow: find everything AFTER installing
    bank = bytearray(e.bank)
    begin = script_start(bank, CLERK_TALK)
    count = next(i for i in range(400) if struct.unpack_from('<H', bank, 4 * i)[0] == 0xFD13)
    end = min([script_start(bank, k) for k in range(1, count + 1) if script_start(bank, k) > begin] + [len(bank)])
    sites = [p for p in range(begin, end - 8) if bytes(bank[p:p + 8]) == TAIL and bytes(bank[p - 3:p]) == struct.pack('<HB', 45, 4)]
    assert len(sites) == 1, sites
    p = sites[0]
    target = script_start(bank, helper_id)
    bank[p:p + 8] = struct.pack('<Hi', 22, target - (p + 6)) + struct.pack('<H', 0)      # GoTo helper, Noop
    e.bank = bytes(bank)
    return dict(clerk_actor=idx, clerk_helper=helper_id, tail=p, messages=(m_offer, m_got))


def patch(rom):
    e = MapEdit(rom, MUSEUM)
    report = dict(day=DAY)
    report.update(patch_clerk(e))
    e.save()
    return report


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
