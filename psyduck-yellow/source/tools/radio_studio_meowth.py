"""PROTOTYPE 0319 (owner 2026-11-19, plan 129b-129d, 130q): the MEOWTH in the Goldenrod Radio Tower studio (native map 188 = "4F Studio 1": Mary at (21, 11), her Meowth, actor 5, sprite 1008, script 6 at (21, 12)) gets his confession dialogue once the second Hall of Fame is done.
Before the second Hall of Fame (HOFN 0x413E < 2) his own script runs unchanged ("MEOWTH: Meowth..." with the cry; plan 129d: he acts like an ordinary cat while undercover).
From HOFN >= 2 (the first Johto-league win) script 6 starts with a hook: FacePlayer, his cry, then the confession (placeholder lines by Claude, the owner decides): he was undercover for the Team Rocket takeover, he quit with Jesse and James,
the Radio Tower Director now has him host POKeMON TALK because he can translate every POKeMON, and he begs the player to keep his Team Rocket past a secret. The first talk plays the whole confession and sets a flag; later talks play one short reminder.
Meowth STAYS in the studio (owner: "Meowth will STAY at the Radio Tower Studio"): nothing moves him. Pokemon Talk itself (plan 128: Meowth as host of the radio programme) is NOT built here.
The flag is the defeat flag of unused filler trainer 1085 (0x98D): persistent flags are exhausted (see silph_jj.py / league_farewell.py).
Usage (from yellow-heartgold, PYTHONPATH=tools): radio_studio_meowth.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.rom
import flag_safety
import meowth_art
import tower_scenes as ts
from johto_step1b import script_ranges
from johto_step4 import hook
from league_farewell import FILLER, page
from map_edit import MapEdit
from opening import Script
from silph_jj import assert_flag_unused

MAP, SCRIPT, MEOWTH_ACTOR = 188, 6, 5
HOFN = 0x413E
SEEN = 0x550 + 1085                                   # 0x98D (flag_safety.RESERVED; 0x972 is an ENGINE flag): "Meowth has told the player his secret"
MEOWTH = 52                                           # species id (PlayCry)
SITE_BYTES = bytes.fromhex('4900dc056000')            # SetVar-like op 73 (1500), LockAll: the first 6 bytes of his script
CONFESSION = [
    "MEOWTH: ...Heh. Don't look so surprised, kid. Yeah. Meowth talks.",
    "MEOWTH: Remember when I was hanging around this studio, acting like an ordinary cat? That was me, undercover, helping TEAM ROCKET take over the tower.",
    "MEOWTH: But that's all behind me now. Jesse and James quit, and Meowth quit with them.",
    "MEOWTH: Then one day I let it slip to the DIRECTOR: Meowth can understand every POKéMON and tell people what they say.",
    "MEOWTH: And next thing I know, the DIRECTOR says: You, cat! You're the new host of POKéMON TALK! A microphone! A captive audience! Meowth, that's right!",
    "MEOWTH: ...But there's one little problem. The DIRECTOR doesn't know about the TEAM ROCKET part.",
    "MEOWTH: So please, kid. Keep it a secret. Meowth really, really likes this job.",
]
REMINDER = "MEOWTH: Remember, kid. Not a word about TEAM ROCKET. Meowth's got a good thing going here."


def patch(rom):
    book = ts.TrainerBook(rom)
    tid = SEEN - 0x550
    assert_flag_unused(rom, SEEN)
    assert flag_safety.is_clean(rom, SEEN) and SEEN in flag_safety.RESERVED, hex(SEEN)
    assert book.parties.files[tid] == FILLER and not any(b'\xd5\x00' + struct.pack('<H', tid) in raw for raw in book.scripts.files), tid
    e = MapEdit(rom, MAP)
    bank = bytearray(e.bank)
    starts, _ = script_ranges(bytes(bank))
    site = starts[SCRIPT - 1]
    assert bytes(bank[site:site + 6]) == SITE_BYTES, bytes(bank[site:site + 6]).hex()
    assert bytes(bank[site + 6:site + 8]) == bytes.fromhex('6800'), 'FacePlayer expected after the lock'
    meowth = next(n for n, a in enumerate(e.groups[1]) if struct.unpack_from('<H', a, 0)[0] == MEOWTH_ACTOR)
    row = bytearray(e.groups[1][meowth])
    assert struct.unpack_from('<H', row, 2)[0] in (1008, meowth_art.SPRITE) and struct.unpack_from('<H', row, 12)[0] in (1, 3), 'unexpected studio Meowth actor'
    struct.pack_into('<H', row, 2, meowth_art.install(rom))   # the owner's upright Meowth (sheet by xxalexsmashxx) replaces the stock sprite of this ONE actor (maps 280 / 376 keep the stock Meowth), owner 2026-11-16 option 2
    struct.pack_into('<H', row, 12, 1)                      # facing down = the front-facing pose
    e.groups[1][meowth] = bytes(row)
    first = [e.message(page(line)) for line in CONFESSION]
    again = e.message(page(REMINDER))

    def block(s):
        s.emit(73, 1500).emit(96)                           # the two commands the hook replaced
        s.compare(HOFN, 2).jump('old', 0)                   # before the second Hall of Fame: his own script
        s.emit(104)                                         # FacePlayer
        s.emit(32, SEEN).jump('again', 1)
        s.emit(76, MEOWTH, 0)                               # PlayCry
        for i in first:
            s.msg(i)
        s.emit(77)                                          # WaitCry
        s.emit(30, SEEN).jump('close')
        s.label('again')
        s.msg(again)
        s.label('close')
        s.emit(97).emit(2)                                  # ReleaseAll, End
        s.label('old')
        s.jump('exit_back')
    hook(bank, site, 6, block, {'back': site + 6})
    e.bank = bytes(bank)
    e.save()
    return dict(map=MAP, script_at=hex(site), flag=hex(SEEN), lines=len(first) + 1)


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
