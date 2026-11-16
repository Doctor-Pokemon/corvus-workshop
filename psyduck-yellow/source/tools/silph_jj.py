"""Prototype 0315 (owner 2026-11-19, plan 130g): Silph Co. 11F, Yellow's Jessie / James guard: they stand in the corridor in front of Giovanni's rooms (Yellow objects (3, 8) James-side / (2, 8), facing up) and stop the player
with Yellow's own lines ("Hold it right there, brat!" ... "TEAM ROCKET, blast off at the speed of light! Again..."), then a REAL double battle: Jesse (Arbok, Lickitung) and James (Weezing, Victreebel), Lv 31, Meowth never battles.
 - Same structure as Rocket Hideout B4F (rocket_hideout.ts_floor4): two visible actors with sprites 91 / 92 (the owner's art), a trigger over the corridor in front of them (no state variable: none is free, so it is a constant-0 trigger like Giovanni's and the scene's first command is CheckFlag on the hide flag),
   the scene (lines, battle, lines, both removed, variable = 1, defeat flag set) and a talk script (the first line). A lost battle heals the party and ends the scene (the same lost branch the other scenes use).
 - The hide flag of both actors: 0x96E, the defeat flag of unused filler trainer 1054 (persistent flags are exhausted; no script or actor uses it, checked below).
Usage (from yellow-heartgold, PYTHONPATH=tools): silph_jj.py <in.nds> <out.nds> [pokeyellow-ref dir]"""
import struct
import sys
from pathlib import Path
import ndspy.narc
import ndspy.rom
import flag_safety
import jesse_james as jj
import tower_scenes as ts
import yellow_text
from ext_edit import ExtEdit
from opening import Script, actor, end
from parcel_quest import PH

MAP = 574
OX, OZ = 30, 14                                      # global tile of Silph 11F's step (0, 0) (cave_floor.place: OX + 2 * step + 1)
JESSE_STEP, JAMES_STEP = (3, 8), (2, 8)             # Yellow's SPRITE_JESSIE / SPRITE_JAMES objects (steps)
TRIGGER = (34, 25, 6, 5)                             # tile rectangle in front of them (x, z, w, h)
FACE_UP = 0
SOURCE = Path(__file__).resolve().parents[1] / 'build/pokeyellow-ref'


def tile(step):
    return OX + 2 * step[0] + 1, OZ + 2 * step[1] + 1


def assert_flag_unused(rom, flag):
    from opening import events_decode
    pack = struct.pack('<H', flag)
    for raw in ndspy.narc.NARC(rom.getFileByName('a/0/1/2')).files:
        b = bytes(raw)
        for at in range(len(b) - 3):
            op, v = struct.unpack_from('<HH', b, at)
            assert not (op in (30, 31, 32) and v == flag), hex(flag)
    for raw in ndspy.narc.NARC(rom.getFileByName('a/0/3/2')).files:
        try:
            g = events_decode(bytes(raw))
        except ValueError:
            continue
        assert not any(row[8:10] == pack for row in g[1]), hex(flag)


def patch(rom, source=SOURCE):
    ids = jj.find_ids(rom)['silph']
    flag = 0x550 + ids[0]                            # the hide flag is Jesse's own trainer defeat flag (flag_safety.is_free: no engine or script use); it is set by the win anyway
    assert flag_safety.is_free(rom, flag), hex(flag)
    t = lambda label: yellow_text.message(source, 'SilphCo10F', label)
    lines = [t('_SilphCoJessieJamesText1').rstrip('@'), t('_SilphCoJessieJamesText2'), t('_SilphCoJessieJamesText3'), t('_SilphCoJessieJamesText4').rstrip('@')]
    e = ExtEdit(rom, MAP)
    first = [e.message(line) for line in lines]
    objs = sorted(struct.unpack_from('<H', a, 0)[0] for a in e.groups[1])
    jesse_obj, james_obj = objs[-1] + 1, objs[-1] + 2
    scene = Script().emit(32, flag).jump('done', 1)       # the trigger has no state variable (none is free): it fires on every step in the area, the hide flag says the scene is over
    scene.emit(96)
    ts.music(scene, 1112).msg(first[0]).msg(first[1])
    scene.emit(213, ids[0], ids[1])
    scene.data.extend(bytes(2))
    scene.emit(220, 0x800C).compare(0x800C, 1).jump('lost', 5)
    ts.music(scene, 1112).msg(first[2]).msg(first[3])
    scene.emit(30, flag).emit(101, jesse_obj).emit(101, james_obj).emit(81, 0).emit(82)
    end(scene)
    scene.label('done').emit(2)
    scene.label('lost').emit(219)
    end(scene)
    entry = e.script(lambda add: scene.finish())
    stand = e.script(lambda add: Script().emit(96).emit(104).msg(first[0]).emit(97).emit(2).finish())
    jx, jz = tile(JESSE_STEP)
    kx, kz = tile(JAMES_STEP)
    e.groups[1].append(actor(jesse_obj, jj.SPRITE_JESSE, stand, jx, jz, flag, FACE_UP))
    e.groups[1].append(actor(james_obj, jj.SPRITE_JAMES, stand, kx, kz, flag, FACE_UP))
    e.groups[3].append(struct.pack('<Hhh5H', entry, *TRIGGER[:2], TRIGGER[2], TRIGGER[3], 0, 0, 0))
    e.save()
    return dict(map=MAP, entry=entry, flag=hex(flag), jesse=(jx, jz), james=(kx, kz), trainers=ids, trigger=TRIGGER)


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom, sys.argv[3] if len(sys.argv) > 3 else SOURCE))
    rom.saveToFile(sys.argv[2])
