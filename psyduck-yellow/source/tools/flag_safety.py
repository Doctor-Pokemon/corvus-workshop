"""Engine-flag safety (found 2026-11-19, the 'Rocket Farewell menu bug'): a trainer's defeat flag is 0x550 + trainer id, so the filler trainer ids 1024-1112 land on flags 0x950-0x9A2, a region full of HeartGold's OWN engine flags.
Setting flag 0x971 (the farewell scene's 'seen' flag) switched the field menu to the Safari / Bug-Contest layout (RETIRE, BALL x6, no Save / Bag) for good. The engine reads such flags through literals in ARM9 and the overlays
(named Set / Clear / Check wrappers, overlay 49, ...), not through scripts, so script scans (assert_flag_unused) cannot see them.
RULE: a flag borrowed from a filler trainer must have NO 32-bit literal reference in any code (ARM9 sections, ITCM, every overlay). is_clean() checks that; use it next to assert_flag_unused for every new flag."""
import struct
import ndspy.narc
from opening import events_decode

LOW, HIGH = 0x950, 0xB5F


def engine_flags(rom):
    main = rom.loadArm9()
    blobs = [bytes(s.data) for s in main.sections] + [bytes(o.data) for o in rom.loadArm9Overlays().values()]
    found = set()
    for b in blobs:
        for value in struct.unpack_from('<%dI' % (len(b) // 4), b, 0):
            if LOW <= value <= HIGH:
                found.add(value)
    return found


def is_clean(rom, flag, cache={}):
    key = id(rom)
    if key not in cache:
        cache.clear()
        cache[key] = engine_flags(rom)
    return flag not in cache[key]


# Flags borrowed from filler trainers by the scene tools (defeat flag = 0x550 + id). Allocators of trainer ids must skip these ids.
RESERVED = {0x96F: 'league_farewell.py hide flag (Indigo lobby actors)',
            0x98D: 'radio_studio_meowth.py told flag (studio Meowth confession)'}


def script_flags(rom, cache={}):
    """Every flag a script bank touches (SetFlag 30 / ClearFlag 31 / CheckFlag 32 with the flag as the next word, tested at every 2-byte offset: a few false positives are fine) plus every actor hide flag."""
    key = id(rom)
    if key not in cache:
        cache.clear()
        used = set()
        for raw in ndspy.narc.NARC(rom.getFileByName('a/0/1/2')).files:
            b = bytes(raw)
            for at in range(0, len(b) - 3, 2):
                op, v = struct.unpack_from('<HH', b, at)
                if op in (30, 31, 32):
                    used.add(v)
        for raw in ndspy.narc.NARC(rom.getFileByName('a/0/3/2')).files:
            try:
                groups = events_decode(bytes(raw))
            except ValueError:
                continue
            for row in groups[1]:
                used.add(struct.unpack_from('<H', row, 8)[0])
        cache[key] = used
    return cache[key]


def is_free(rom, flag):
    """Not read by the engine AND not used by any script or actor: safe to borrow."""
    return is_clean(rom, flag) and flag not in script_flags(rom)
