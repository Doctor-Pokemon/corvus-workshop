"""Owner report 2026-11-17: 'the game does not add a TM if you are already holding it' (a second copy found elsewhere cannot be picked up until the first is gone).
Cause: hg-engine's Bag_GetItemSlotForAdd wrapper (overlay 129 0x023D8200) gives the item ranges it treats as single-stack (TMs/HMs, here all reusable) a stack limit of 1 (`subs r3,#2` turns the pocket id 3 into 1; the others get +0x62 = 99);
the add function then answers 'no room' when quantity + held > limit, so the pickup/gift fails and the ball stays on the map.
Fix: one instruction, the limit for those items becomes 0x63 = 99 as well (`subs r3,#2` -> `adds r3,#0x60`): a second copy is accepted (the stack just counts 2; TMs are reusable, nothing consumes them).
Works on the 3DS ROM and the PC chain alike (overlay 129 only). Usage (from yellow-heartgold, PYTHONPATH=tools): tm_duplicates.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.code
import ndspy.rom

ADDR = 0x023D821E
OLD, NEW = 0x3B02, 0x3360                 # subs r3,#2 / adds r3,#0x60


def patch(rom):
    ovs = rom.loadArm9Overlays()
    o = ovs[129]
    o.data = bytearray(o.data)
    at = ADDR - o.ramAddress
    assert struct.unpack_from('<H', o.data, at)[0] == OLD, hex(struct.unpack_from('<H', o.data, at)[0])
    struct.pack_into('<H', o.data, at, NEW)
    rom.files[o.fileID] = o.save(compress=False)
    rom.arm9OverlayTable = ndspy.code.saveOverlayTable(ovs)
    return dict(addr=hex(ADDR))


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
