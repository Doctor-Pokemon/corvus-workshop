"""Prototype 0310 (owner 2026-11-18: "Rebuild those 9 from this pack, and use this pack for any other missing sprites"): battle pictures from the Pokemon Essentials 'Generation 9 Pack' (EeveeExpo resource 1101; credits in the pack's Credits.txt: Smogon sprite projects, KingOfThe-X-Roads, Caruban, Mak and many more artists: a credit line is owed in any public release that contains them).
Pictures are read from private/gen9-pack/pics/<Front|Front_shiny|Back|Back_shiny>/<NAME>.png (extracted from private/gen9-pack/pack.rar by a libarchive script; file names in tools/pack_map.py, which also lists which slots are covered and which are not).
Per slot (pack_map.MAP): front 192 x 192 RGBA, back 288 x 288 RGBA, plus the shiny pair (same geometry).
  - Front: the sprite's bounding box is shrunk by 0.50 (a whole pack canvas = 96 px, like a DS 80 x 80 picture with its margin; so species keep their relative sizes), capped at 74 rows / 78 columns, centred, lowest row at FEET (77: the placeholder slots keep Bulbasaur's picture offset; measured in the 0302 platform test).
  - Back: shrunk by the same 0.50 (the pack draws its backs about 1.5 times larger than its fronts, as the game does), capped at the whole 80 x 80 frame, centred, lowest row at BACK_FEET (79). The text box hides the lower part of the player's Pokemon, so a big back picture shows its upper half large (owner 2026-11-18: "you could've kept the back sprite larger since we only need maybe the top half in-battle"; 0310 had the back at the front's height).
  - Premultiplied-alpha resize (LANCZOS), alpha thresholded at 128 from the NORMAL picture (the shiny picture is cut with the same box and mask).
  - ONE 15-colour palette for front + back (the game draws both with palette file 4): median cut over the opaque pixels of both pictures; the SHINY palette (file 5) = per palette entry the mean of the shiny pixels at the same positions (front + back).
  - Files: 0 and 1 = back (female / male), 2 and 3 = front (female / male; an EMPTY female file makes females show Bulbasaur), 4 normal palette, 5 shiny palette. Cipher: Pt/HGSS pokepic scramble (card_art), first four pixels index 0.
Usage (from yellow-heartgold, PYTHONPATH=tools): sprite_pack.py <in.nds> <out.nds> [preview.png]"""
import os
import struct
import sys
import ndspy.narc
import ndspy.rom
from PIL import Image
from card_art import scramble, unscramble
import pack_map

ROOT = os.path.join(os.path.dirname(__file__), '..', '..', 'private', 'gen9-pack', 'pics')
FRONT_SCALE, FRONT_CAP, FEET = 0.50, (78, 74), 77
BACK_SCALE, BACK_CAP, BACK_FEET = 0.50, (80, 80), 79
BACK_DROP_ALL = 14                                                   # rows every back picture is pushed down past the frame (owner 2026-11-18 chose 14 on Munkidori: the bottom 14 rows fall outside the 80 x 80 picture; the text box hid them anyway)
BACK_DROP = {}                                                       # per pack name (overrides BACK_DROP_ALL): rows to push the back picture DOWN past the frame (the bottom rows are cut off; owner 2026-11-18)
import os as _os
if _os.environ.get('BACK_DROP_TEST'):                                # test switch: NAME=rows,...
    BACK_DROP = {k: int(v) for k, v in (x.split('=') for x in _os.environ['BACK_DROP_TEST'].split(','))}


def load(folder, name):
    return Image.open(os.path.join(ROOT, folder.replace(' ', '_'), name + '.png')).convert('RGBA')


def fit(normal, shiny, scale=None, height=None, cap=(78, 74)):
    """-> (normal 80 x 80 RGBA, shiny 80 x 80 RGBA, rows) both cut with the NORMAL picture's box and alpha; sprite not placed yet (returned as cropped, shrunk images)."""
    box = normal.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    n, s = normal.crop(box), shiny.crop(box)
    if scale is None:
        scale = height / n.height
    scale = min(scale, cap[0] / n.width, cap[1] / n.height)
    size = (max(1, round(n.width * scale)), max(1, round(n.height * scale)))
    mask = n.getchannel('A').resize(size, Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0)
    out = []
    for im in (n, s):
        small = im.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')
        small.putalpha(mask)
        out.append(small)
    return out[0], out[1]


def place(sprite, feet):
    pic = Image.new('RGBA', (80, 80), (0, 0, 0, 0))
    pic.paste(sprite, ((80 - sprite.width) // 2, feet + 1 - sprite.height), sprite)
    return pic


def build(name):
    fn, fs = fit(load('Front', name), load('Front shiny', name), scale=FRONT_SCALE, cap=FRONT_CAP)
    bn, bs = fit(load('Back', name), load('Back shiny', name), scale=BACK_SCALE, cap=BACK_CAP)
    drop = BACK_DROP.get(name, BACK_DROP_ALL)
    pics = [place(fn, FEET), place(fs, FEET), place(bn, BACK_FEET + drop), place(bs, BACK_FEET + drop)]       # front, front shiny, back, back shiny
    return pics


def palettes(pics):
    """-> (normal palette, shiny palette, index images for front and back): 16 entries each, entry 0 transparent."""
    fn, fs, bn, bs = pics
    pos = [(i, x, y) for i, im in ((0, fn), (2, bn)) for y in range(80) for x in range(80) if im.getpixel((x, y))[3]]
    strip = Image.new('RGB', (len(pos), 1))
    strip.putdata([pics[i].getpixel((x, y))[:3] for i, x, y in pos])
    q = strip.quantize(colors=15, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    qp = q.getpalette()
    normal = [(0, 0, 0)] + [tuple(qp[3 * k:3 * k + 3]) for k in range(15)]
    index = q.getdata()
    sums = {}
    for (i, x, y), k in zip(pos, index):
        r, g, b = pics[i + 1].getpixel((x, y))[:3]
        t = sums.setdefault(k, [0, 0, 0, 0])
        t[0] += r; t[1] += g; t[2] += b; t[3] += 1
    shiny = [(0, 0, 0)] + [tuple(round(v / sums[k][3]) for v in sums[k][:3]) if k in sums else normal[k + 1] for k in range(15)]
    idx = {}
    for (i, x, y), k in zip(pos, index):
        idx[(i, x, y)] = k + 1
    return normal, shiny, idx


def raw_of(idx, which):
    rows = []
    for y in range(80):
        row = []
        for _ in range(2):
            row += [idx.get((which, x, y), 0) for x in range(80)]
        rows.append(row)
    raw = bytearray()
    for row in rows:
        for x in range(0, 160, 2):
            raw.append(row[x] | (row[x + 1] << 4))
    assert raw[0] == 0 and raw[1] == 0, 'the first four pixels must be transparent'
    return bytes(raw)


def palette_file(template, pal):
    assert template[:4] == b'RLCN' and len(template) == 72
    cols = [sum((c >> 3) << sh for c, sh in zip(rgb, (0, 5, 10))) for rgb in pal]
    return template[:0x28] + struct.pack('<16H', *cols)


def patch(rom, preview=None):
    narc_id = rom.filenames.idOf('a/0/0/4')
    narc = ndspy.narc.NARC(rom.files[narc_id])
    head, pal_template = bytes(narc.files[6 + 3])[:48], bytes(narc.files[6 + 4])
    report, shots = {}, []
    for slot, name in sorted(pack_map.MAP.items()):
        pics = build(name)
        normal, shiny, idx = palettes(pics)
        front, back = raw_of(idx, 0), raw_of(idx, 2)
        for k, raw in ((0, back), (1, back), (2, front), (3, front)):
            data = scramble(raw)
            assert unscramble(data) == raw
            narc.files[6 * slot + k] = head + data
        narc.files[6 * slot + 4] = palette_file(pal_template, normal)
        narc.files[6 * slot + 5] = palette_file(pal_template, shiny)
        report[slot] = name
        shots.append((name, pics, normal, shiny, idx))
    rom.files[narc_id] = narc.save()
    if preview:
        cell = 80
        sheet = Image.new('RGB', (cell * 4, cell * len(shots)), (255, 0, 255))
        for row, (name, pics, normal, shiny, idx) in enumerate(shots):
            for col, (which, pal) in enumerate(((0, normal), (0, shiny), (2, normal), (2, shiny))):
                for y in range(80):
                    for x in range(80):
                        k = idx.get((which, x, y))
                        if k:
                            sheet.putpixel((col * cell + x, row * cell + y), pal[k])
        sheet.save(preview)
    return report


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    r = patch(rom, sys.argv[3] if len(sys.argv) > 3 else None)
    print(len(r), 'slots')
    rom.saveToFile(sys.argv[2])
