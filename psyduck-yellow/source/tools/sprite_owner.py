"""Prototype 0296 (owner 2026-11-18): battle art for species the build only had a Bulbasaur placeholder for (plan item 119). The owner supplies the picture; this tool converts it.
Owner art lives in private/sprites/ (git-ignored, never published). Two kinds: (a) an animated GIF, 5x pixel scale (480 x 480 = 96 x 96 pixels), colour 0 transparent; (b) a still image (JPEG) zoomed by a non-integer factor on a dark backdrop: the block grid is given per picture (columns, rows), every block is read as the median of its centre, the backdrop (flood-filled from the borders, tinted dark blue) becomes transparent, the near-black outline stays black, the other colours are quantised to 14. NACLSTACK (dex 933, slot 983): first the GIF, then (owner 2026-11-18 "Use this picture for Naclstack instead") the 564 x 443 JPEG = a 50 x 39 pixel sprite placed at (15, 39) of the 80 x 80 frame, both frames the same.
GIF conversion: frame 0 is the first battle frame; the second battle frame is the GIF frame that differs most from it (the idle bob). Each 96 x 96 frame is sampled at the scale centre and cropped to 80 x 80 (8 px off every side: the picture sits well inside); the two frames are placed side by side (160 x 80 two-frame bitmap, pokegra layout), indices come from ONE shared 16-colour palette (index 0 = transparent), the first four pixels are index 0.
Files written for the slot: male FRONT (file 3), male BACK (file 1: the same picture, the owner has not supplied a back view), normal palette (file 4) and shiny palette (file 5: the same colours, no shiny art yet). Female files get the same picture as the male ones (found in the 0298 test: an EMPTY female file makes a female Pokemon show a dark Bulbasaur; genderless species never read them). Cipher/palette recipe verified in the plan item 119 scan (Quaquaval round trip).
Usage (from yellow-heartgold, PYTHONPATH=tools): sprite_owner.py <in.nds> <out.nds>"""
import os
import struct
import sys
import ndspy.narc
import ndspy.rom
from PIL import Image, ImageChops
from card_art import scramble, unscramble

ART = {983: ('naclstack.jpg', (50, 39)),                          # pokegra slot -> (file in private/sprites, block grid of a pixel-art still, 'smooth' for a smooth drawing, None for a GIF)
       996: ('bramblin.jpg', ('smooth', 60)),
       997: ('brambleghast.jpg', ('smooth', 68)),
       1065: ('munkidori2.jpg', (33, 64, (24, 14), 'dist', (8, 0, 195, 362))),                   # the clean image (light grey backdrop); the first one (munkidori.jpg, checkerboard) needed (34, 62, (23, 16), (17, 20, 25), (40, 41, 45))
       1073: ('iron_crown.png', 'pair'),
       1074: ('terapagos.jpg', ('smooth', 62, 'flood')),
       1391: ('terapagos_terastal.jpg', ('smooth', 74, 'flood')),               # Terapagos (Terastal Form): form picture slot 1391
       1392: ('terapagos_stellar.jpg', ('smooth', 70, 'flood')),               # Terapagos (Stellar Form): form picture slot 1392 (hg-engine pokegra.mk; 1391 = Terastal Form)
       1042: ('iron_hands.jpg', ('smooth', 70, 'flood')),
       1060: ('iron_leaves.jpg', ('smooth', 70, 'flood')),
       1039: ('sandy_shocks_front.jpg', (40, 44, (20, 34), 'dist'))}                  # the 5-tuple: block grid, position in the 80 x 80 frame, backdrop by colour distance
DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'private', 'sprites')
BACK_RAISE = 7                                                     # rows: a front picture used as the back view is lifted by this much
FEET = 77                                                          # lowest picture row of a front picture: the placeholder slots use Bulbasaur's picture offset, and 70 looked like levitating (owner 2026-11-18); typical species end around rows 60-75
BACK = {1039: ('sandy_shocks_back.jpg', (38, 42, (21, 29), 'dist'))}     # back views (a picture of the same kind), by slot; without one the front picture is used
SCALE, CROP = 5, 8


def frames(path):
    im = Image.open(path)
    out = []
    for i in range(im.n_frames):
        im.seek(i)
        out.append(im.convert('RGBA').copy())
    return out


def logical(fr):
    """96 x 96 RGBA of a 5x scaled frame (the centre pixel of every block) cropped to 80 x 80."""
    small = Image.new('RGBA', (fr.width // SCALE, fr.height // SCALE))
    for y in range(small.height):
        for x in range(small.width):
            small.putpixel((x, y), fr.getpixel((x * SCALE + SCALE // 2, y * SCALE + SCALE // 2)))
    return small.crop((CROP, CROP, small.width - CROP, small.height - CROP))


def still(path, grid, at=(15, 39), dist=False, tones=None, crop=None):
    """Still image -> (the two identical 80 x 80 RGBA pictures)."""
    im = Image.open(path).convert('RGB')
    if crop:                                                            # (x0, y0, x1, y1): the part of the image that holds the sprite blocks
        im = im.crop(crop)
    w, h = grid
    bw, bh = im.width / w, im.height / h
    cells = []
    for j in range(h):
        for i in range(w):
            box = im.crop((int((i + .25) * bw), int((j + .25) * bh), int((i + .75) * bw), int((j + .75) * bh)))
            px = sorted(box.getdata(), key=sum)
            cells.append(px[len(px) // 2])
    bg = cells[0]
    if tones:                                                           # a checkerboard backdrop with squares of 5 x 5 blocks (28 px in the Munkidori image): fit its phase and tone order on the whole image (numpy), then a block is backdrop when most of its pixels match the tone predicted for their place (the sprite's own dark greys are only a few units from the tones, so colour alone would eat the body)
        import numpy as np
        arr = np.asarray(im).astype(int)
        ys, xs = np.mgrid[0:im.height, 0:im.width]
        tn = [np.array(tone) for tone in tones]
        best = None
        lo, hi = np.minimum(tn[0], tn[1]) - 4, np.maximum(tn[0], tn[1]) + 4
        between = ((arr >= lo) & (arr <= hi)).all(axis=2)             # colours on the way from one tone to the other (the blurred edge of a square)
        S, SY = 5 * bw, 5 * bh
        for px in np.arange(0, S, 1.0):
            for py in np.arange(0, SY, 1.0):
                fx, fy = (xs - px) % S, (ys - py) % SY
                near_edge = (np.minimum(fx, S - fx) < 3) | (np.minimum(fy, SY - fy) < 3)
                par = (np.floor((xs - px) / S) + np.floor((ys - py) / SY)).astype(int) % 2
                for flip in (0, 1):
                    pred = np.where((par ^ flip)[..., None] == 0, tn[0], tn[1])
                    ok = (np.abs(arr - pred).sum(axis=2) <= 10) | (near_edge & between)
                    score = ok.sum()
                    if best is None or score > best[0]:
                        best = (score, ok)
        print('checker fit', round(best[0] / (im.width * im.height), 3), file=sys.stderr)
        ok = best[1]
        match = {}
        for j in range(h):
            for i in range(w):
                x0, x1, y0, y1 = int((i + .1) * bw), int((i + .9) * bw), int((j + .1) * bh), int((j + .9) * bh)
                match[(i, j)] = ok[y0:y1, x0:x1].mean() >= 0.75
    def backdrop(c, i=None, j=None):                                                    # dark blue-tinted backdrop (the outline is pure black); dist mode: any block within 30 of the corner block's colour (a black backdrop, the outline is dark grey)
        if tones:
            return match[(i, j)]
        if dist:
            return sum(abs(a - b) for a, b in zip(c, bg)) <= 30
        return sum(c) < 90 and max(c) > 4
    seen, queue = set(), [(i, j) for i in range(w) for j in range(h) if i in (0, w - 1) or j in (0, h - 1)]
    while queue:
        i, j = queue.pop()
        if (i, j) in seen or not (0 <= i < w and 0 <= j < h) or not backdrop(cells[j * w + i], i, j):
            continue
        seen.add((i, j))
        queue += [(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)]
    if tones:                                                           # drop specks left where the checkerboard and the pixel grid disagree: cells with fewer than two solid neighbours, twice, then every loose piece of fewer than 8 cells
        for _ in range(2):
            solid_now = {(i, j) for j in range(h) for i in range(w) if (i, j) not in seen}
            for i, j in solid_now:
                if sum((i + di, j + dj) in solid_now for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))) < 2:
                    seen.add((i, j))
    if tones:
        solid_now = {(i, j) for j in range(h) for i in range(w) if (i, j) not in seen}
        pieces, left = [], set(solid_now)
        while left:
            piece, stack = set(), [next(iter(left))]
            while stack:
                c = stack.pop()
                if c in piece or c not in left:
                    continue
                piece.add(c)
                stack += [(c[0] + di, c[1] + dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            left -= piece
            pieces.append(piece)
        for piece in pieces:
            if len(piece) < 8:
                seen |= piece
    solid = [cells[j * w + i] for j in range(h) for i in range(w) if (i, j) not in seen]
    strip = Image.new('RGB', (len(solid), 1))
    strip.putdata(solid)
    q = strip.quantize(colors=15, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    snapped = iter(q.getdata())
    pic = Image.new('RGBA', (80, 80), (0, 0, 0, 0))
    for j in range(h):
        for i in range(w):
            if (i, j) not in seen:
                pic.putpixel((at[0] + i, at[1] + j), next(snapped) + (255,))
    return [pic, pic.copy()]


def smooth(path, side=60, flood=False):
    """A smooth (not pixel-art) drawing on a plain light backdrop -> two identical 80 x 80 pictures: the backdrop (flood-filled from the borders) is cut away, the drawing is shrunk to `side` pixels on its longer side, quantised to 15 colours and set bottom-centre (feet at row 70)."""
    im = Image.open(path).convert('RGB')
    while im.height > 8 and sum(sum(im.getpixel((x, im.height - 1))) for x in range(0, im.width, 4)) / (im.width / 4) < 120:      # a black screenshot bar along the bottom edge
        im = im.crop((0, 0, im.width, im.height - 1))
    w, h = im.size
    bg = im.getpixel((2, 2))
    near = lambda c: sum(abs(a - b) for a, b in zip(c, bg)) < 60
    px = im.load()
    if flood:                                                           # only the backdrop connected to the border (the drawing has light grey parts of its own)
        seen, queue = set(), [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
        while queue:
            x, y = queue.pop()
            if (x, y) in seen or not (0 <= x < w and 0 <= y < h) or not near(px[x, y]):
                continue
            seen.add((x, y))
            queue += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    else:
        seen = {(x, y) for y in range(h) for x in range(w) if near(px[x, y])}      # every backdrop-coloured pixel, also the gaps inside the drawing (no wood or leaf colour is that light and grey)
    mask = Image.new('L', (w, h), 255)
    mask.putdata([0 if (i % w, i // w) in seen else 255 for i in range(w * h)])
    ink = (40, 26, 14)                                                  # backdrop pixels take the outline colour so the shrunk edge blends into the outline, not into grey
    flat = Image.composite(im, Image.new('RGB', (w, h), ink), mask)
    box = mask.getbbox()
    flat, mask = flat.crop(box), mask.crop(box)
    scale = side / max(flat.size)
    size = (max(1, round(flat.width * scale)), max(1, round(flat.height * scale)))
    flat, mask = flat.resize(size, Image.LANCZOS), mask.resize(size, Image.BILINEAR).point(lambda v: 255 if v > 127 else 0)
    q = flat.quantize(colors=15, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    pic = Image.new('RGBA', (80, 80), (0, 0, 0, 0))
    pic.paste(q.convert('RGBA'), ((80 - size[0]) // 2, FEET + 1 - size[1]), mask)
    return [pic, pic.copy()]


def pair(path, side=72, swap=True):
    """One PNG (10 x 10 px blocks) with two sprites side by side (with swap=True the RIGHT one is the normal sprite and the LEFT the shiny one), on a dark (52,52,52) panel with a white sticker outline round each sprite: -> ([picture, picture], {normal colour: shiny colour}). The panel colour and every white cell become transparent (so the outline goes), the sprite is shrunk to `side` rows (LANCZOS, then every pixel snapped to the nearest of the sprite's own colours) and set with its feet at row FEET."""
    im = Image.open(path).convert('RGB')
    w, h = im.width // 10, im.height // 10
    cells = {(i, j): im.getpixel((i * 10 + 5, j * 10 + 5)) for j in range(h) for i in range(w)}
    solid = {c for c, v in cells.items() if v not in ((52, 52, 52), (255, 255, 255))}
    left = {c for c in solid if c[0] < w // 2}                                # (the names say left / right of the image; `swap`: the RIGHT sprite is the normal one, the left the shiny: owner 2026-11-18 \"you have the regular and shiny versions swapped\")
    right = solid - left
    shift = min(i for i, j in right) - min(i for i, j in left)
    if swap:
        left, shift = right, -shift
    x0, x1 = min(i for i, j in left), max(i for i, j in left)
    y0, y1 = min(j for i, j in left), max(j for i, j in left)
    shiny = {}
    votes = {}
    for i, j in left:
        votes.setdefault(cells[(i, j)], {}).setdefault(cells[(i + shift, j)], 0)
        votes[cells[(i, j)]][cells[(i + shift, j)]] += 1
    for colour, v in votes.items():
        shiny[colour] = max(v, key=v.get)
    sw, sh = x1 - x0 + 1, y1 - y0 + 1
    rgb, mask = Image.new('RGB', (sw, sh), (0, 0, 0)), Image.new('L', (sw, sh), 0)
    for (i, j) in left:
        rgb.putpixel((i - x0, j - y0), cells[(i, j)])
        mask.putpixel((i - x0, j - y0), 255)
    scale = side / sh
    size = (max(1, round(sw * scale)), side)
    rgb, mask = rgb.resize(size, Image.LANCZOS), mask.resize(size, Image.BILINEAR).point(lambda v: 255 if v > 127 else 0)
    colours = list(votes)
    snap = lambda c: min(colours, key=lambda k: sum((a - b) ** 2 for a, b in zip(k, c)))
    rgb.putdata([snap(c) for c in rgb.getdata()])
    pic = Image.new('RGBA', (80, 80), (0, 0, 0, 0))
    pic.paste(rgb.convert('RGBA'), ((80 - size[0]) // 2, FEET + 1 - side), mask)
    return [pic, pic.copy()], shiny


def pictures(path, grid=None):
    """-> ([picture 1, picture 2] as 80 x 80 RGBA, number of the GIF frame used as picture 2)."""
    if grid == 'pair':
        return pair(path)[0], 0
    if isinstance(grid, tuple) and grid[0] == 'smooth':
        return smooth(path, grid[1], 'flood' in grid[2:]), 0
    if grid:
        tones = [g for g in grid[3:] if isinstance(g, tuple) and len(g) == 3]
        crop = next((g for g in grid[3:] if isinstance(g, tuple) and len(g) == 4), None)
        return still(path, grid[:2], grid[2] if len(grid) > 2 else (15, 39), 'dist' in grid[3:], tones or None, crop), 0
    fs = frames(path)
    base = fs[0]
    second = max(range(1, len(fs)), key=lambda i: sum(ImageChops.difference(base.convert('RGB'), fs[i].convert('RGB')).convert('L').getdata()))
    return [logical(base), logical(fs[second])], second


def encode(pics, pal):
    index = {c: i for i, c in enumerate(pal) if i}
    raw = bytearray()
    for y in range(80):
        row = []
        for p in pics:
            row += [index[p.getpixel((x, y))[:3]] if p.getpixel((x, y))[3] else 0 for x in range(80)]
        for x in range(0, 160, 2):
            raw.append(row[x] | (row[x + 1] << 4))
    assert raw[0] == 0 and raw[1] == 0
    return bytes(raw)


def shared_palette(*groups):
    """One palette (index 0 transparent) for the front and the back picture (the game draws both with palette file 4): the colours in order of appearance; when there are more than 15, the rarest are merged into their nearest."""
    count = {}
    for pics in groups:
        for p in pics:
            for px in p.getdata():
                if px[3]:
                    count[px[:3]] = count.get(px[:3], 0) + 1
    merge = {c: c for c in count}
    while len(set(merge.values())) > 15:
        live = {c: sum(n for k, n in count.items() if merge[k] == c) for c in set(merge.values())}
        rare = min(live, key=live.get)
        near = min((c for c in live if c != rare), key=lambda c: sum((a - b) ** 2 for a, b in zip(c, rare)))
        for k in merge:
            if merge[k] == rare:
                merge[k] = near
    for pics in groups:
        for p in pics:
            p.putdata([merge[px[:3]] + (255,) if px[3] else px for px in p.getdata()])
    colours = list(dict.fromkeys(merge.values()))
    return [(0, 0, 0)] + colours + [(0, 0, 0)] * (15 - len(colours))


def palette_file(template, pal):
    assert template[:4] == b'RLCN' and len(template) == 72
    cols = [sum((c >> 3) << sh for c, sh in zip(rgb, (0, 5, 10))) for rgb in pal]
    return template[:0x28] + struct.pack('<16H', *cols)


def patch(rom):
    narc_id = rom.filenames.idOf('a/0/0/4')
    narc = ndspy.narc.NARC(rom.files[narc_id])
    bulb = [bytes(narc.files[6 + k]) for k in range(6)]
    report = {}
    for slot, (name, grid) in ART.items():
        front, second = pictures(os.path.join(DIR, name), grid)
        if slot in BACK:
            back = pictures(os.path.join(DIR, BACK[slot][0]), BACK[slot][1])[0]
        else:                                                                                   # no back view sent: the front picture, set BACK_RAISE rows higher (the player's Pokemon stands lower on its platform and the text box hides the bottom rows)
            back = []
            for pic in front:
                raised = Image.new('RGBA', pic.size, (0, 0, 0, 0))
                raised.paste(pic, (0, -BACK_RAISE))
                back.append(raised)
        pal = shared_palette(front, back)
        data = {}
        for k, pics in ((0, back), (1, back), (2, front), (3, front)):         # female files too: an empty female file makes female Pokemon show Bulbasaur (found 0298)
            raw = encode(pics, pal)
            data[k] = scramble(raw)
            assert unscramble(data[k]) == raw
            narc.files[6 * slot + k] = bulb[3][:48] + data[k]
        shiny_pal = pal
        if grid == 'pair':                                                                  # the owner's picture holds the shiny colours too: file 5 gets them
            shiny = pair(os.path.join(DIR, name))[1]
            shiny_pal = [shiny.get(c, c) for c in pal]
        narc.files[6 * slot + 4] = palette_file(bulb[4], pal)
        narc.files[6 * slot + 5] = palette_file(bulb[5], shiny_pal)
        report[name] = dict(slot=slot, second_frame=second, colours=len(set(pal)), back=slot in BACK)
    rom.files[narc_id] = narc.save()
    return report


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
