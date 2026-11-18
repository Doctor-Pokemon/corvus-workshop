"""ROM 0347 (owner 2026-11-17): bag icons for the sandwich ingredients (#1888-1946) and the special crystals (#776-836, #921-942) from pictures fetched with serebii_fetch.py (Serebii.net Item Dex; credit Serebii.net).
A folder of '<item id>_<slug>.png' pictures is converted like herba_icons.py: crop to the drawing, scale down to fit 28 pixels (pictures that are already 30 pixels or smaller keep their pixels), edge colours cleaned,
14 colours + a dark outline, written into a/0/1/8 files 2*id+2 / +3. A picture must be RGBA with transparency; items whose picture is missing are skipped (they keep the '?').
Usage (from yellow-heartgold, PYTHONPATH=tools): item_icon_import.py <in.nds> <out.nds> <picture dir> [work dir] [max size in pixels, default 28] [bottom margin in pixels, 0 = centred]"""
import re
import sys
from pathlib import Path
import ndspy.narc
import ndspy.rom
from PIL import Image
from key_item_icons import encode, TEMPLATE
from pkhex_item_icons import to_icon


def prepare(path, out, size=28):
    im = Image.open(path).convert('RGBA')
    box = im.getchannel('A').point(lambda v: 255 if v >= 128 else 0).getbbox()
    im = im.crop(box)
    if max(im.size) > size:
        scale = size / max(im.size)
        big = im.resize((max(1, round(im.width * scale * 2)), max(1, round(im.height * scale * 2))), Image.LANCZOS)
        im = big.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.BOX)
    im.save(out)
    return out


def patch(rom, pictures, work, size=28, bottom=0):
    items = ndspy.narc.NARC(rom.getFileByName('a/0/1/8'))
    tn, tc = bytes(items.files[TEMPLATE * 2 + 2]), bytes(items.files[TEMPLATE * 2 + 3])
    Path(work).mkdir(parents=True, exist_ok=True)
    done = []
    for path in sorted(Path(pictures).glob('*.png'), key=lambda p: int(p.stem.split('_')[0])):
        item = int(path.stem.split('_')[0])
        small = prepare(path, Path(work) / path.name, size)
        im, pal = to_icon(small, colors=14, outline=(30, 24, 36), bottom=bottom)
        items.files[item * 2 + 2], items.files[item * 2 + 3] = encode(im, pal, tn, tc)
        done.append(item)
    rom.setFileByName('a/0/1/8', items.save())
    return done


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    work = sys.argv[4] if len(sys.argv) > 4 else str(Path(sys.argv[2]).parent / 'work')
    done = patch(rom, sys.argv[3], work, int(sys.argv[5]) if len(sys.argv) > 5 else 28, int(sys.argv[6]) if len(sys.argv) > 6 else 0)
    print(len(done), 'icons written')
    rom.saveToFile(sys.argv[2])
