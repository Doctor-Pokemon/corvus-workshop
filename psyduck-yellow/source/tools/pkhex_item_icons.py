"""ROM 0343 (owner 2026-11-17): bag icons from PKHeX's own item artwork for the later-game items that still showed the '?' placeholder.
Owner's account: the icons for items that are not native to HeartGold were found in PKHeX (aitem_<id>.png, the 'Artwork Items' set of kwsch/PKHeX, GPLv3), and were put into the game for the Sandwich ingredients
and the items the owner keeps in the bag; today they were missing again. The earlier work is not recorded anywhere (probably lost in a compaction); the ROM's other real Gen 9 icons are downsized PKHeX artwork too
(checked: Auspicious Armor, Fairy Feather). 65 ids have PKHeX artwork and a placeholder in ROM 0342: Tera Shards 1862-1879, Stellar Tera Shard 2549, the Hyper berries 2651-2683, Canari Bread 2684, 1785, 1842-1843,
2411-2416, 2479, 2558, 2618. The five Herba Mystica (1904-1908) have NO PKHeX artwork (the PKHeX set ends their range at 1886 and resumes at 2344): they stay '?' until the owner supplies art.
Each PNG (about 27x28, RGBA) is centred on the 32x32 icon canvas (scaled down if bigger), alpha >= 128 is opaque, colours are reduced to 15 (index 0 = transparent) and written in the engine's own icon containers
(a/0/1/8 files 2*id+2 = NCGR, 2*id+3 = NCLR) as in key_item_icons.py. The Stellar Tera Shard also gets a bag description (bank 850 row 720).
Usage (from yellow-heartgold, PYTHONPATH=tools): pkhex_item_icons.py <in.nds> <out.nds> <dir with aitem_<id>.png files> [preview.png]"""
import re
import sys
from pathlib import Path
import ndspy.narc
import ndspy.rom
from PIL import Image
from key_item_icons import encode, TEMPLATE
from opening import encode_text
from parcel_quest import PH
from prototype import decode_messages, encode_messages

STELLAR_SHARD = 2549
SHARD_DESCRIPTION = "A shard that glitters in every\ncolor. It is an ingredient for\nthe STELLAR SANDWICH."


def to_icon(png, colors=15, outline=None, bottom=0):
    """-> (32x32 'P' image with index 0 transparent, 16-entry palette list)."""
    src = Image.open(png).convert('RGBA')
    if max(src.size) > 30:
        scale = 30 / max(src.size)
        src = src.resize((max(1, round(src.width * scale)), max(1, round(src.height * scale))), Image.LANCZOS)
    canvas = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    canvas.alpha_composite(src, ((32 - src.width) // 2, 32 - src.height - bottom if bottom else (32 - src.height) // 2))   # bottom = margin in pixels above the canvas bottom (0 = centred): sits the drawing low so it clears the item name in the bag slot, without touching the slot's lower edge
    px = canvas.load()
    solid = [(x, y) for y in range(32) for x in range(32) if px[x, y][3] == 255]
    for y in range(32):                                  # anti-aliased edge pixels carry blended colours: borrow the nearest solid neighbour's colour (fewer stray palette entries)
        for x in range(32):
            if 128 <= px[x, y][3] < 255 and solid:
                near = min(solid, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
                px[x, y] = px[near] [:3] + (255,)
    opaque = [(x, y) for y in range(32) for x in range(32) if px[x, y][3] >= 128]
    avg = tuple(sum(px[x, y][c] for x, y in opaque) // len(opaque) for c in range(3))
    flat = Image.new('RGB', (32, 32), avg)
    fp = flat.load()
    for x, y in opaque:
        fp[x, y] = px[x, y][:3]
    quant = flat.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE)
    qp, pal = quant.load(), quant.getpalette()
    out = Image.new('P', (32, 32), 0)
    op = out.load()
    for x, y in opaque:
        op[x, y] = qp[x, y] + 1
    palette = [None] + [tuple(pal[3 * i:3 * i + 3]) for i in range(colors)]
    if outline:                                           # a one-pixel outline in palette entry 15, like the engine's own icons (needs colors <= 14)
        keep = [[op[x, y] for x in range(32)] for y in range(32)]
        for y in range(32):
            for x in range(32):
                if keep[y][x] == 0 and any(0 <= x + dx < 32 and 0 <= y + dy < 32 and keep[y + dy][x + dx] != 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    op[x, y] = 15
        palette += [None] * (15 - len(palette)) + [outline]
    return out, palette


def patch(rom, art_dir):
    items = ndspy.narc.NARC(rom.getFileByName('a/0/1/8'))
    tn, tc = bytes(items.files[TEMPLATE * 2 + 2]), bytes(items.files[TEMPLATE * 2 + 3])
    done, previews = [], []
    for path in sorted(Path(art_dir).glob('aitem_*.png'), key=lambda p: int(re.search(r'(\d+)', p.stem).group(1))):
        item = int(re.search(r'(\d+)', path.stem).group(1))
        im, pal = to_icon(path)
        items.files[item * 2 + 2], items.files[item * 2 + 3] = encode(im, pal, tn, tc)
        done.append(item)
        previews.append((im, pal))
    rom.setFileByName('a/0/1/8', items.save())
    texts = ndspy.narc.NARC(rom.getFileByName('a/0/2/7'))
    key, rows = decode_messages(texts.files[850])
    row = STELLAR_SHARD - 1829
    assert rows[row] == [65535], 'the Shard description row is not blank'
    rows[row] = decode_messages(encode_text([SHARD_DESCRIPTION], PH))[1][0]
    texts.files[850] = encode_messages(key, rows)
    rom.setFileByName('a/0/2/7', texts.save())
    return dict(icons=done), previews


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    report, previews = patch(rom, sys.argv[3])
    print(len(report['icons']), 'icons written')
    rom.saveToFile(sys.argv[2])
