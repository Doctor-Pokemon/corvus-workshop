"""Prototype 0292: evolution fixes for the lines that leave the Embedded Tower pool (owner 2026-11-18).
 - Cosmoem (dex 790, species id 840): HeartGold's expanded data evolves it by LEVEL 53 in the day (method 27 -> Solgaleo) or at night (method 28 -> Lunala), which this engine does not support the Alola way ("we don't have the function they used in Alola"):
   the owner's rule is Sun Stone (item 80) -> Solgaleo and Moon Stone (item 81) -> Lunala (method 7 = item use, the same rows Eevee's stones use).
 - Meltan (dex 808, id 858) had NO evolution row: Melmetal (dex 809, id 859) could not be obtained from anywhere. Added: level 40 (method 4, param 40) -> Melmetal. The method is MY choice (the owner only said "Melmetal evolves from Meltan"): one row to change.
 Unchanged (checked): Cosmog -> Cosmoem level 43, Poipole -> Naganadel on learning Dragon Pulse (method 20, move 406), Kubfu -> Urshifu with the Scroll of Darkness 1857 / Waters 1858 (the League shop sells the scrolls, plan item 35).
Usage (from yellow-heartgold, PYTHONPATH=tools): evolution_fix.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.narc
import ndspy.rom

COSMOEM, SOLGALEO, LUNALA, MELTAN, MELMETAL = 840, 841, 842, 858, 859
SUN_STONE, MOON_STONE = 80, 81


def rows(b):
    return [struct.unpack_from('<3H', b, 6 * k) for k in range(len(b) // 6)]


def patch(rom):
    narc = ndspy.narc.NARC(rom.getFileByName('a/0/3/4'))
    cos = bytearray(narc.files[COSMOEM])
    assert rows(cos)[:2] == [(27, 53, SOLGALEO), (28, 53, LUNALA)], rows(cos)[:2]
    struct.pack_into('<3H', cos, 0, 7, SUN_STONE, SOLGALEO)
    struct.pack_into('<3H', cos, 6, 7, MOON_STONE, LUNALA)
    narc.files[COSMOEM] = bytes(cos)
    mel = bytearray(narc.files[MELTAN])
    assert all(r == (0, 0, 0) for r in rows(mel)), rows(mel)[:2]
    struct.pack_into('<3H', mel, 0, 4, 40, MELMETAL)
    narc.files[MELTAN] = bytes(mel)
    rom.setFileByName('a/0/3/4', narc.save())
    return dict(cosmoem=rows(cos)[:2], meltan=rows(mel)[:1])


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
