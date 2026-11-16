"""ROM 0186: move six story-state variables into the saved work-variable range.

The save exposes 368 work variables, 0x4000-0x416F. The old ids 0x4171-0x4174,
0x4176 and 0x4177 index past that array, so writing them flips event flags
0x10-0x7F, and game flags feed back into the puzzle state. This stage rewrites
every live SetVar and every trigger row that used them; the rest of the ROM is
untouched.

Usage: state_var_range.py <in.nds> <out.nds>
"""
import hashlib
import struct
import sys
from pathlib import Path

import ndspy.narc
import ndspy.rom

from opening import events_decode, events_encode

INPUT_SHA256 = "6b4ab63eb889b8bd2db464b47017de3b9e237e68878aec2ee896654fad77afe7"
MAPPING = {
    0x4171: 0x4038,
    0x4172: 0x4039,
    0x4173: 0x403A,
    0x4174: 0x403B,
    0x4176: 0x403C,
    0x4177: 0x403D,
}
# Counts measured on build/0185-icons/s.nds with audit_state_vars.py.
EXPECTED_SETVAR = {0x4171: 2, 0x4172: 1, 0x4173: 2, 0x4174: 3, 0x4176: 4, 0x4177: 1}
EXPECTED_TRIGGER = {0x4171: 1, 0x4172: 1, 0x4173: 2, 0x4174: 3, 0x4176: 3, 0x4177: 1}


def main(src, dst):
    raw = Path(src).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == INPUT_SHA256, f"unexpected input ROM {digest}"
    rom = ndspy.rom.NintendoDSRom(raw)
    scripts = ndspy.narc.NARC(rom.getFileByName("a/0/1/2"))
    events = ndspy.narc.NARC(rom.getFileByName("a/0/3/2"))

    for old, new in MAPPING.items():
        old_set = struct.pack("<3H", 41, old, 1)
        new_set = struct.pack("<3H", 41, new, 1)
        total = 0
        for i, bank in enumerate(scripts.files):
            body = bytes(bank)
            hit = body.count(old_set)
            if hit:
                scripts.files[i] = body.replace(old_set, new_set)
                total += hit
        assert total == EXPECTED_SETVAR[old], f"SetVar {old:#06x}: {total}"
        print(f"SetVar {old:#06x} -> {new:#06x}: {total}")

        total = 0
        for i, bank in enumerate(events.files):
            try:
                groups = events_decode(bytes(bank))
            except Exception:
                continue
            changed = False
            for group in groups:
                for row_i, row in enumerate(group):
                    if len(row) >= 16 and struct.unpack_from("<H", row, 14)[0] == old:
                        row = bytearray(row)
                        struct.pack_into("<H", row, 14, new)
                        group[row_i] = bytes(row)
                        total += 1
                        changed = True
            if changed:
                events.files[i] = events_encode(groups)
        assert total == EXPECTED_TRIGGER[old], f"trigger {old:#06x}: {total}"
        print(f"trigger {old:#06x} -> {new:#06x}: {total}")

    for old in MAPPING:
        old_bytes = struct.pack("<H", old)
        left = sum(bytes(bank).count(old_bytes) for bank in scripts.files)
        assert left == 0, f"{old:#06x} still appears in scripts"
        for bank in events.files:
            try:
                groups = events_decode(bytes(bank))
            except Exception:
                continue
            for group in groups:
                for row in group:
                    if len(row) >= 16:
                        assert struct.unpack_from("<H", row, 14)[0] != old, f"{old:#06x} still in a trigger"

    rom.files[rom.filenames.idOf("a/0/1/2")] = scripts.save()
    rom.files[rom.filenames.idOf("a/0/3/2")] = events.save()
    rom.saveToFile(str(dst))
    print("wrote", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
