"""PROTOTYPE 0333 (owner 2026-11-16: "Move the Fossil Revival stuff back to the Pewter Museum. Use the expanded version of Fossil revival we built though"): the TWO fossil scientists of the (now unreachable) rebuilt Cinnabar Lab move to the PEWTER MUSEUM (map 471, ground floor).
It reuses the two finished tools unchanged apart from their target map and tile (their Lab copies stay in map 406, unreachable):
 - fossil_lab.patch  = HeartGold's own scientist (script 2 of bank 755: Old Amber, Helix, Dome, Root, Claw, Armor, Skull; asks which, takes it, GiveMon Lv 20 with a nickname prompt; a daily-flag 'come back after a while' wait);
 - fossil_revive.patch = the SECOND scientist for the fossils HeartGold does not know: Cover, Plume, Jaw, Sail and the four Fossilized Bird/Fish/Drake/Dino pairs (immediate, no nickname prompt).
Tiles (museum local coordinates, checked on the museum's collision map: open hall tiles in rows 12-14, away from the entrance corridor x=10 and the other actors): the HeartGold scientist at (8, 13), the second scientist at (14, 13), both facing south.
The script.inc the HeartGold scientist's disassembler needs is read from the local pret clone (build/pret-survey/pokeheartgold/asm/macros/script.inc; env SCRIPT_INC overrides).
Old Amber's scientist line in the museum still says 'take this to a Pokemon Lab' (Yellow's text; the owner's lists decide any change).
Usage (from yellow-heartgold, PYTHONPATH=tools): fossil_museum.py <in.nds> <out.nds>"""
import os
import struct
import sys
import ndspy.rom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault('SCRIPT_INC', str(ROOT / 'build/pret-survey/pokeheartgold/asm/macros/script.inc'))
import fossil_lab
import fossil_revive
from map_edit import MapEdit

MUSEUM = 471
SCIENTIST_1, SCIENTIST_2 = (8, 13), (14, 13)


def patch(rom, source=None):
    e = MapEdit(rom, MUSEUM)
    taken = {struct.unpack_from('<2H', a, 24) for a in e.groups[1]}
    assert SCIENTIST_1 not in taken and SCIENTIST_2 not in taken, taken
    fossil_lab.LAB = MUSEUM
    fossil_revive.LAB = MUSEUM
    os.environ['FOSSIL_XZ'] = '%d,%d' % SCIENTIST_1
    os.environ['FOSSIL2_XZ'] = '%d,%d' % SCIENTIST_2
    a = fossil_lab.patch(rom)
    b = fossil_revive.patch(rom)
    return dict(museum=MUSEUM, hg_scientist=a, second_scientist=b)


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
