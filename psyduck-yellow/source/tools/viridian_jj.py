"""Prototype 0315 (owner 2026-11-19, plan 130g-130i): Viridian Gym (extension map 579): the Earth Badge is won in a REAL double battle against JESSE and JAMES (Lv 50: Arbok + Lickitung / Weezing + Victreebel) INSTEAD of Giovanni.
 - The native leader script (script 1 of the gym's bank: badge, trainer flags, Rock Climb line, the TM) and its rematch copy are kept; only `TrainerBattle <leader>, 0` becomes `TrainerBattle <Jesse>, <James>`
   and the reward TM changes from TM092 (Trick Room, HeartGold's own Blue reward) to TM046 THIEF (owner: "Reward a different TM. Pay Day; if that is not available, Thief": Pay Day is in no TM slot, Thief is TM46).
 - Giovanni is gone: the leader's actor (sprite 385) becomes Jesse (sprite 91) and a second actor, James (sprite 92), stands next to him with the same talk script and the same hide flag (the gym's own leader-away flag).
 - The leader's six lines (text rows 0-5 of the gym's bank: challenge, defeat, badge, Rock Climb, the TM, after) are PLACEHOLDERS in Jesse and James's voice (the owner owns the wording).
Usage (from yellow-heartgold, PYTHONPATH=tools): viridian_jj.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.narc
import ndspy.rom
import jesse_james as jj
from ext_edit import ExtEdit
from opening import encode_text
from parcel_quest import PH
from prototype import decode_messages

MAP = 579
LEADER_ACTOR, LEADER_SPRITE = 5, 385
OLD_TM, THIEF = 0x1A3, 0x175
BATTLE = struct.pack('<HHH', 213, 261, 0)
LINES = [
    "Prepare for trouble!\rAnd make it double!\rThe BOSS is away, so this gym\ris TEAM ROCKET's now!\rYou want the EARTH BADGE?\rBeat both of us first, twerp!",
    "We lost?! In our own gym?!\rFine! Take the EARTH BADGE,\rtwerp!",
    "{PLAYER} received the EARTH BADGE\rfrom JESSE and JAMES!",
    "That badge lets your POKéMON\ruse ROCK CLIMB.\rAnd take this, too!",
    "That's THIEF.\rIt lets a POKéMON steal a\rfoe's held item!",
    "Don't think this is over, twerp!\rTEAM ROCKET will be back!",
]


def patch(rom):
    ids = jj.find_ids(rom)['viridian']
    e = ExtEdit(rom, MAP)
    bank = bytearray(e.bank)
    battles = [i for i in range(len(bank) - 5) if bytes(bank[i:i + 6]) == BATTLE]
    assert len(battles) == 2, battles
    for i in battles:
        struct.pack_into('<HH', bank, i + 2, *ids)
    gives = [i for i in range(len(bank) - 7) if bytes(bank[i:i + 2]) == struct.pack('<H', 41) and struct.unpack_from('<HH', bank, i + 2) == (0x8004, OLD_TM)]
    assert len(gives) == 2, gives
    for i in gives:
        struct.pack_into('<H', bank, i + 4, THIEF)
    e.bank = bytes(bank)
    assert len(e.rows) >= 6
    for i, line in enumerate(LINES):
        e.rows[i] = decode_messages(encode_text([line], PH))[1][0]
    leader = next(n for n, a in enumerate(e.groups[1]) if struct.unpack_from('<H', a, 0)[0] == LEADER_ACTOR)
    row = bytearray(e.groups[1][leader])
    assert struct.unpack_from('<H', row, 2)[0] == LEADER_SPRITE and struct.unpack_from('<H', row, 10)[0] == 1
    james = bytearray(row)
    struct.pack_into('<H', row, 2, jj.SPRITE_JESSE)
    struct.pack_into('<H', james, 2, jj.SPRITE_JAMES)
    struct.pack_into('<H', james, 0, 1 + max(struct.unpack_from('<H', a, 0)[0] for a in e.groups[1]))
    x, z = struct.unpack_from('<hh', row, 24)
    struct.pack_into('<hh', james, 24, x + 1, z)
    e.groups[1][leader] = bytes(row)
    e.groups[1].append(bytes(james))
    e.save()
    return dict(map=MAP, trainers=ids, battles=battles, tm_sites=gives, james_at=(x + 1, z))


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
