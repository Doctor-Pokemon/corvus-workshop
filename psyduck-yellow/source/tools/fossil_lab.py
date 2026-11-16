"""Prototype 0284: FOSSIL REVIVAL in the rebuilt Cinnabar Lab (owner 2026-11-14: Omanyte, Kabuto, Aerodactyl (+ their evolutions) must come from fossil revival; the revival was never built in the new Cinnabar).
HeartGold's own fossil scientist is script 2 of script bank 755 (vanilla map 471, text bank 464, scientist sprite 338): it uses the engine's CountFossils / GetFossilMinimumAmount / GetFossilPokemon commands, so it handles every fossil
(Old Amber, Helix, Dome, Root, Claw, Armor, Skull ...), asks which one, takes it, and GiveMon's the Pokemon at Lv 20 with a nickname prompt. No map uses bank 755 any more, so this tool ports it:
  - script 2 and everything it reaches is one self-contained run of code from its start (offset 346) to the end of the bank (all jumps stay inside it: checked), so that run is appended to the Cinnabar Lab's script bank as ONE new script;
  - its NPCMsg operands (1..9) index the old text bank 464; the 30 rows of that bank are appended to the Lab's text bank (map 406, bank 1037) and every operand is shifted by the Lab's old row count;
  - a scientist actor (sprite 338) is added to the Lab (map 406) on the new script. Variables/flags are the vanilla ones (0x407F = the revived species waiting, flag 1 = the 'wait' flag, 0x4000-0x4007 scratch): none is used by any other script bank (checked).
Usage (from yellow-heartgold, PYTHONPATH=tools): fossil_lab.py <in 0283.nds> <out.nds>       env FOSSIL_XZ=x,z overrides the scientist's tile"""
import os
import struct
import sys
import ndspy.narc
import ndspy.rom
import hg_dis
from map_edit import MapEdit
from opening import actor
from prototype import decode_messages

LAB, SRC_BANK, SRC_TEXT, SRC_SCRIPT, SPRITE = 406, 755, 464, 2, 338
WAIT_SET, WAIT_CHECK = 0xAC8, 0xAC9                      # unused (checked in every script bank and event file)
SCRIPT_INC = os.environ.get('SCRIPT_INC', '/tmp/claude-1000/-home-thatanarchydude-code-corvus-workshop/3489ee22-26b5-4abc-99aa-c427002fe683/scratchpad/pret/script.inc')


def patch(rom):
    table = hg_dis.load_table(SCRIPT_INC)
    scripts = ndspy.narc.NARC(rom.getFileByName('a/0/1/2'))
    texts = ndspy.narc.NARC(rom.getFileByName('a/0/2/7'))
    bank = bytes(scripts.files[SRC_BANK])
    count = next(i for i in range(400) if struct.unpack_from('<H', bank, 4 * i)[0] == 0xFD13)
    starts = [struct.unpack_from('<I', bank, 4 * i)[0] + 4 * i + 4 for i in range(count)]
    start = starts[SRC_SCRIPT - 1]
    cmds = hg_dis.dis(bank, starts, table, SRC_SCRIPT)
    assert cmds[0][0] == start and min(c[0] for c in cmds) == start, 'the revival script reaches code before its own start'
    chunk = bytearray(bank[start:])
    msgs = [c for c in cmds if c[1] == 'NPCMsg']
    assert msgs and all(1 <= c[2][0] <= 9 for c in msgs), [c[2] for c in msgs]
    _, src_rows = decode_messages(texts.files[SRC_TEXT])
    assert len(src_rows) == 30, len(src_rows)
    e = MapEdit(rom, LAB)
    shift = len(e.rows)
    assert shift + len(src_rows) < 255, shift
    for at, name, args in msgs:
        o = at - start + 2
        assert chunk[o] == args[0], (at, chunk[o], args)
        chunk[o] = args[0] + shift
    # Yellow's revival is immediate: HeartGold's 'wait' flag 1 (set when the fossil is taken, cleared by the engine over time) is replaced by two unused DAILY flags,
    # so the scientist says 'Come back after a while!' once and hands the Pokemon over the next time you talk to them (flag 0xAC8 is set instead of flag 1, the check reads 0xAC9 which is never set)
    flags = [c for c in cmds if c[1] in ('SetFlag', 'CheckFlag')]
    assert sorted((c[1], c[2][0]) for c in flags) == [('CheckFlag', 1), ('SetFlag', 1)], flags
    for at, name, args in flags:
        struct.pack_into('<H', chunk, at - start + 2, WAIT_SET if name == 'SetFlag' else WAIT_CHECK)
    e.rows.extend(src_rows)
    new_id = e.script(lambda add: bytes(chunk))
    obj = max(struct.unpack_from('<H', a, 0)[0] for a in e.groups[1]) + 1
    x, z = (int(v) for v in os.environ.get('FOSSIL_XZ', '6,10').split(','))
    e.groups[1].append(actor(obj, SPRITE, new_id, x, z))
    e.save()
    return dict(map=LAB, script=new_id, actor=obj, tile=(x, z), text_shift=shift, chunk=len(chunk), npcmsgs=len(msgs))


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
