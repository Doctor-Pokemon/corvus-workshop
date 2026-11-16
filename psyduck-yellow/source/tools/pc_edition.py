"""PC EDITION patch (owner 2026-11-16: bundle Psyduck Yellow with an emulator for the PC, "without being limited by traditional DS hardware/software limitations"; milestone B of EMULATOR-STUDY.md).
THIS ROM ONLY RUNS ON THE MODIFIED melonDS (env MELONDS_EXTRAM=1, patch EMULATOR-extram.patch): never put it on a real DS / 3DS. The hardware ROMs are unchanged.
The game's main memory pool (NitroSDK OS arena 0 = OS_ARENA_MAIN, from which Heap_InitSystem carves the four fixed heaps, see src/system.c sDefaultHeapSpec) is walled in on a real DS: arena lo starts at 0x0226EC40 (end of the static image / overlay area A) and arena hi is 0x023E0000, overlay area B (battle, permanent overlay 129) sits at 0x023C4000+.
So the whole pool moves into the emulator's extra RAM window (0x02400000-0x027FEFFF, 3.8 MB usable below the DTCM at 0x027E0000):
  1. literal at ARM9 0x020D2C5C (the OS_GetInitArenaLo case for arena 0): 0x0226EC40 -> 0x02400000;
  2. literal at ARM9 0x020D2BB0 (OS_GetInitArenaHi case 0): 0x023E0000 -> 0x027D0000;
  3. sDefaultHeapSpec (ARM9 0x020F62A4, four {size, arena} pairs): the big heap (index 3) 0x110000 -> 0x380000 (3.5 MB: 3.2 times bigger; the four heaps total 0x3BC810 of the 0x3D0000 window, the rest is the FS table, task queues and the random pre-allocation).
No code is added or moved; only three constants. The old pool area (0x0226F000-0x023BB7D8) stays unused. The ARM7 (sound) must see the extra RAM too: the emulator patch routes the ARM7 RAM accesses through the same window.
The ROM header carries the marker PSYPC1 (reserved bytes 0x15-0x1A) so the emulator enables the extra RAM automatically; env MELONDS_EXTRAM=1 still works for any ROM.
Usage (from yellow-heartgold, PYTHONPATH=tools): pc_edition.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.rom

LO_LIT, HI_LIT = 0x020D2C5C, 0x020D2BB0
OLD_LO, OLD_HI = 0x0226EC40, 0x023E0000
NEW_LO, NEW_HI = 0x02400000, 0x027D0000
SPEC = 0x020F62A4
OLD_SPEC = (0xD200, 0, 0x2F600, 0, 0x10, 0, 0x110000, 0)
BIG_HEAP = 0x380000


def patch(rom, source=None):
    main = rom.loadArm9()
    sec = main.sections[0]
    d = sec.data = bytearray(sec.data)
    base = sec.ramAddress
    assert struct.unpack_from('<I', d, LO_LIT - base)[0] == OLD_LO, 'arena lo literal moved'
    assert struct.unpack_from('<I', d, HI_LIT - base)[0] == OLD_HI, 'arena hi literal moved'
    assert struct.unpack_from('<8I', d, SPEC - base) == OLD_SPEC, 'sDefaultHeapSpec moved'
    window = NEW_HI - NEW_LO
    total = 0xD200 + 0x2F600 + 0x10 + BIG_HEAP
    assert total + 0x10000 <= window, (hex(total), hex(window))
    struct.pack_into('<I', d, LO_LIT - base, NEW_LO)
    struct.pack_into('<I', d, HI_LIT - base, NEW_HI)
    struct.pack_into('<I', d, SPEC - base + 6 * 4, BIG_HEAP)
    rom.arm9 = main.save(compress=True)
    return dict(arena=(hex(NEW_LO), hex(NEW_HI)), window=hex(window), heaps_total=hex(total), big_heap=hex(BIG_HEAP))


MARKER = b'PSYPC1'


def stamp(path):
    """Write the marker 'PSYPC1' into the reserved header bytes 0x15-0x1A (a real DS ignores them) so the modified melonDS switches its extra RAM on by itself, even when the ROM is opened directly instead of through the .bat; then refresh the header CRC16 at 0x15E."""
    with open(path, 'r+b') as f:
        f.seek(0)
        h = bytearray(f.read(0x160))
        assert h[0x15:0x1B] == bytes(6), 'reserved header bytes are not empty'
        h[0x15:0x1B] = MARKER
        crc = 0xFFFF
        for b in h[:0x15E]:
            crc ^= b
            for _ in range(8):
                crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
        struct.pack_into('<H', h, 0x15E, crc)
        f.seek(0)
        f.write(h)


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
    stamp(sys.argv[2])
