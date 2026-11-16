"""Rocket Meowth overworld model from the owner's sprite sheet (2026-11-16): meowth_sprite_sheet_by_xxalexsmashxx_dfhuuo5.png (artist: xxalexsmashxx), private/sprites-zip/overworld/Overworld Sprites/Pokemon/ (git-ignored).
A side-scrolling fighter sheet (1020 x 2053, opaque (60, 66, 84) background), so there are no top-down views: DOWN / UP = the front-facing IDLE and WALK frames, RIGHT = the RUNNING frames (the cat faces right), LEFT = the same mirrored.
The model is the engine's 16-texture 32 x 32 person layout (rows up, down, left, right; each row stand, A, stand, B), written over the unused person model 221 of sprite 132 (legend_spots.borrowable: the first unused person sprite) by jesse_james_art.model_bytes.
CREDIT (needed before any public release): the Meowth sprite sheet is by xxalexsmashxx (DeviantArt).
Usage (preview): meowth_art.py <out.png>"""
import struct
import sys
from pathlib import Path
import ndspy.narc
import ndspy.texture
from PIL import Image
import jesse_james_art as art
import legend_spots

SHEET = Path(__file__).resolve().parents[2] / 'private/sprites-zip/overworld/Overworld Sprites/Pokemon/meowth_sprite_sheet_by_xxalexsmashxx_dfhuuo5.png'
BG = (60, 66, 84)
BANDS = {'idle': (28, 66, 6), 'walk': (138, 180, 8), 'run': (196, 236, 8)}   # y range and frame count of each band in the sheet
XMAX = 340                                                            # the frames sit in x < 340; the artwork on the right is a render
HEIGHT = 22                                                           # target height of the cat in the 32 x 32 cell (people are about 28)
SPRITE, MODEL = 132, 221                                              # unused person sprite id and its model file (legend_spots.borrowable)


def band_frames(sheet, y0, y1, count):
    """Split one band of the sheet into `count` frames: runs of columns with sprite pixels are fragments (a detached tail is its own fragment), the two fragments with the smallest gap are merged until `count` remain;
    each frame is cropped to its own bounding box."""
    px = sheet.load()
    width = XMAX                                                          # the big 3D render on the right of the sheet is not a frame
    cols = [any(px[x, y][:3] != BG for y in range(y0, y1)) for x in range(width)]
    runs, x = [], 0
    while x < width:
        if cols[x]:
            start = x
            while x < width and cols[x]:
                x += 1
            runs.append([start, x])
        else:
            x += 1
    density = [sum(1 for y in range(y0, y1) if px[x, y][:3] != BG) for x in range(width)]
    while len(runs) < count:                                              # two frames whose columns touch: split the widest run at its thinnest column
        i = max(range(len(runs)), key=lambda k: runs[k][1] - runs[k][0])
        x0, x1 = runs[i]
        cut = min(range(x0 + 20, x1 - 20), key=lambda c: density[c])
        runs[i:i + 1] = [[x0, cut], [cut, x1]]
    while len(runs) > count:
        gaps = [runs[i + 1][0] - runs[i][1] for i in range(len(runs) - 1)]
        i = gaps.index(min(gaps))
        runs[i][1] = runs[i + 1][1]
        del runs[i + 1]
    frames = []
    for x0, x1 in runs:
        frame = sheet.crop((x0, y0, x1, y1))
        fp = frame.load()
        for yy in range(frame.height):
            for xx in range(frame.width):
                if fp[xx, yy][:3] == BG:
                    fp[xx, yy] = (0, 0, 0, 0)
        frames.append(frame.crop(frame.getbbox()))
    return frames


def load():
    sheet = Image.open(SHEET).convert('RGBA')
    return {name: band_frames(sheet, *v) for name, v in BANDS.items()}


def place(frame, mirror=False):
    """RGBA frame -> 32 x 32 cell: scaled to HEIGHT rows with a BOX (area-average) filter, horizontally centred, feet on row 30.
    Nearest-neighbour sampling dropped the 1 pixel wide eye pupils in most frames (owner report 2026-11-16); an area filter keeps both pupils, and the later 16-colour quantization (mtmoon_art.indexed) snaps the blended pixels to the palette."""
    if mirror:
        frame = frame.transpose(Image.FLIP_LEFT_RIGHT)
    c = frame.resize((max(1, round(frame.width * HEIGHT / frame.height)), HEIGHT), Image.BOX)
    out = Image.new('RGBA', (32, 32))
    out.alpha_composite(c, (16 - c.width // 2, 31 - HEIGHT))
    return out


def overworld_sheet():
    f = load()
    idle, walk, run = f['idle'], f['walk'], f['run']
    down = [idle[0], walk[1], idle[0], walk[5]]
    up = [idle[2], walk[2], idle[2], walk[6]]
    right = [run[0], run[2], run[0], run[5]]
    rows = [[place(x) for x in up], [place(x) for x in down], [place(x, True) for x in right], [place(x) for x in right]]
    sheet = Image.new('RGBA', (128, 128))
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            sheet.alpha_composite(im, (c * 32, r * 32))
    return sheet


def model_bytes(template):
    return art.model_bytes(template, overworld_sheet())


def install(rom):
    """Write the Rocket Meowth model over the unused person model 221 (sprite 132); safe to call twice. -> the sprite id."""
    ov = rom.loadArm9Overlays()[131]
    at = legend_spots.SPRITE_TABLE - ov.ramAddress
    row = None
    for i in range(4000):
        r = struct.unpack_from('<3H', ov.data, at + 6 * i)
        if r[0] == 0xFFFF:
            break
        if r[0] == SPRITE:
            row = r
    assert row is not None and row[1] == MODEL, row
    models = ndspy.narc.NARC(rom.getFileByName('a/0/8/1'))
    tex = ndspy.texture.NSBTX(bytes(models.files[MODEL]))
    assert len(tex.textures) == 16 and all((t.width, t.height) == (32, 32) for _, t in tex.textures), 'model 221 is not a 16-texture 32 x 32 person model'
    models.files[MODEL] = model_bytes(bytes(models.files[MODEL]))
    rom.setFileByName('a/0/8/1', models.save())
    return SPRITE


if __name__ == '__main__':
    f = load()
    print({k: len(v) for k, v in f.items()})
    sh = overworld_sheet()
    sh.resize((512, 512), Image.NEAREST).save(sys.argv[1])
