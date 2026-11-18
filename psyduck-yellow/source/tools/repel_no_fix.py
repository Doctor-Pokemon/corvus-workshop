"""ROM 0352 (owner 2026-11-17, Pal Park freeze): the Repel-reuse script (std script bank a/0/1/2 #3, script 73, 'The repellent's effect wore off! Would you like to use another one?') answered NO by jumping to the
last two bytes of its own code (offset 6054 = padding 00 00, the end of the bank in ROM 0235). Every script appended to that bank afterwards (bedroom PC, Center PC, ...) sits right behind it, so 'No' ran straight into
unrelated script code and never reached CloseMsg / ReleaseAll: the player stayed locked, input dead (seen in the Pal Park, same on any map).
Fix: the GoToIf offset (script bytes 6022-6025, 0x1C) now lands on the script's own 'CloseMsg, ReleaseAll, End' tail (6048 = offset 0x16).
Usage (from yellow-heartgold, PYTHONPATH=tools): repel_no_fix.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.narc
import ndspy.rom

START, GOTO_OFF, OLD, NEW = 6000, 6022, 0x1C, 0x16


def patch(rom):
    narc = ndspy.narc.NARC(rom.getFileByName('a/0/1/2'))
    b = bytearray(narc.files[3])
    assert bytes(b[6006:6009]) == bytes([45, 0, 118]), 'not the Repel reuse script'          # NPCMsg 118
    assert bytes(b[6019:6022]) == bytes([0x1C, 0, 1]), "GoToIf 1 expected"                    # GoToIf (opcode 28) condition 1
    assert struct.unpack_from('<I', b, GOTO_OFF)[0] == OLD, 'already patched or different'
    assert bytes(b[6048:6054]) == bytes([0x35, 0, 0x61, 0, 2, 0]), 'CloseMsg/ReleaseAll/End tail missing'
    struct.pack_into('<I', b, GOTO_OFF, NEW)
    narc.files[3] = bytes(b)
    rom.setFileByName('a/0/1/2', narc.save())


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    patch(rom)
    rom.saveToFile(sys.argv[2])
    print('Repel No branch fixed')
