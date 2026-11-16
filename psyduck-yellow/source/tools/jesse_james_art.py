"""Jesse / James art (owner 2026-11-18, zips in private/sprites-zip, git-ignored): overworld models and battle pictures.
 - Overworld: the owner's 144 x 32 sheets (nine 16 x 32 frames: down, up, left stand; down A/B; up A/B; left A/B; magenta background) become the engine's 16-texture
   32 x 32 models (rows up, down, left, right; each row stand, A, stand, B; right = mirrored left). The models are the existing sprite ids 91 (Jesse) and 92 (James)
   (files 1861 / 1862, built by mtmoon_art.py); nothing else in the game uses those two ids. Scale SCALE (nearest) so the figure matches HeartGold people.
 - Battle: the owner's 64 x 64 indexed pictures (index 0 = transparent) are centred in the 80 x 80 area of a class picture and written with the native Rocket class file layout
   (the same fragments, palette slot and scrambled static file as mtmoon_art.py's class 129).
"""
import struct
from pathlib import Path
from PIL import Image
import ndspy.texture
from intro_polish import tiled, replace_ncgr
from mtmoon_art import indexed, linear

ZIPS = Path(__file__).resolve().parents[2] / 'private/sprites-zip'
OW = ZIPS / 'overworld/Overworld Sprites/Trainer'
BT = ZIPS / 'trainer/Trainer Sprites'
BG = (160, 72, 160)
SCALE = 1.25
FRAMES_UP, FRAMES_DOWN, FRAMES_LEFT = (1, 5, 1, 6), (0, 3, 0, 4), (2, 7, 2, 8)


def frames(name):
    im = Image.open(OW / f'{name}.png').convert('RGBA')
    out = []
    for i in range(9):
        f = im.crop((16 * i, 0, 16 * i + 16, 32))
        px = f.load()
        for y in range(32):
            for x in range(16):
                if px[x, y][:3] == BG:
                    px[x, y] = (0, 0, 0, 0)
        out.append(f)
    return out


def place(frame, mirror=False):
    """16 x 32 RGBA frame -> 32 x 32 RGBA: content scaled by SCALE, centred, bottom on row 30."""
    if mirror:
        frame = frame.transpose(Image.FLIP_LEFT_RIGHT)
    box = frame.getbbox()
    c = frame.crop(box)
    c = c.resize((round(c.width * SCALE), round(c.height * SCALE)), Image.NEAREST)
    out = Image.new('RGBA', (32, 32))
    out.alpha_composite(c, (16 - c.width // 2, 31 - c.height))
    return out


def overworld_sheet(name):
    f = frames(name)
    # the shared bottom line: feet of every frame sit on the same row (frames A/B step one row lower in the source)
    sheet = Image.new('RGBA', (128, 128))
    rows = [[place(f[i]) for i in FRAMES_UP], [place(f[i]) for i in FRAMES_DOWN], [place(f[i]) for i in FRAMES_LEFT],
            [place(f[i], True) for i in FRAMES_LEFT]]
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            sheet.alpha_composite(im, (c * 32, r * 32))
    return sheet


def model_bytes(template, sheet):
    tex = ndspy.texture.NSBTX(template)
    pixels, words = indexed(sheet)
    tex.palettes[0][1].colors = [ndspy.color.unpack(v) for v in words]
    for label, texture in tex.textures:
        n = int(label.split('.')[-1]) - 1
        x, y = n % 4 * 32, n // 4 * 32
        frame = b''.join(pixels[(y + z) * 128 + x:(y + z) * 128 + x + 32] for z in range(32))
        texture.data1 = linear(frame)
        texture.isColor0Transparent = True
    return tex.save()


def battle_picture(name, template):
    """template = the five files of a native-layout class picture (class 129). -> five new files."""
    im = Image.open(BT / f'{name}.png')
    assert im.mode == 'P' and im.size == (64, 64)
    pal = im.getpalette()[:48]
    words = [0] + [(pal[3 * i] // 8) | ((pal[3 * i + 1] // 8) << 5) | ((pal[3 * i + 2] // 8) << 10) for i in range(1, 16)]
    pix = [0] * (80 * 80)
    src = list(im.getdata())
    for y in range(64):
        for x in range(64):
            pix[(y + 8) * 80 + x + 8] = src[y * 64 + x]
    fragments = ((0, 0, 64, 64), (64, 0, 16, 32), (64, 32, 16, 32), (0, 64, 32, 16), (32, 64, 32, 16), (64, 64, 16, 16))
    raw = b''.join(tiled(bytes(b''.join(bytes(pix[(y + dy) * 80 + x:(y + dy) * 80 + x + w]) for dy in range(h))), w, h) for x, y, w, h in fragments)
    palette = bytearray(template[1])
    palette[40:72] = struct.pack('<16H', *words)
    ncbr = linear(bytes(b''.join(bytes(pix[y * 80:y * 80 + 80]) * 2 for y in range(80))))
    values = list(struct.unpack('<3200H', ncbr))
    seed = 0x1234
    for n in range(3200):
        values[n] ^= seed & 65535
        seed = (seed * 1103515245 + 24691) & 0xFFFFFFFF
    return [replace_ncgr(template[0], raw), bytes(palette), template[2], template[3], replace_ncgr(template[4], struct.pack('<3200H', *values))]


if __name__ == '__main__':
    import sys
    out = Image.new('RGBA', (2 * 128 + 10, 128), (110, 110, 120, 255))
    for k, n in enumerate(('Jessie', 'James')):
        out.alpha_composite(overworld_sheet(n), (k * 138, 0))
    out.resize((out.width * 3, out.height * 3), Image.NEAREST).save(sys.argv[1])
