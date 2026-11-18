"""ROM 0343 (owner 2026-11-17): real bag icons for the Stellar Sandwich ingredients, and a description for the Stellar Tera Shard.
The five Herba Mystica (ids 1904-1908), Canari Bread (2684) and the Stellar Tera Shard (2549) showed the engine's '?' placeholder icon in every ROM still on disk (0039 .. 0342); the owner remembers having seen icons on them
in an earlier build (not recoverable here). Same recipe as key_item_icons.py: 32x32, 4 bits per pixel icons in the item graphics archive (a/0/1/8 files 2*id+2 = NCGR, 2*id+3 = NCLR) written into copies of the engine's own icon containers.
Colours (MY choice, easy to change in FLAVOURS): Sweet pink, Salty gold, Sour green, Bitter blue-violet, Spicy red; Canari Bread = a yellow bun with a Canari face; the Shard = a faceted crystal with every colour.
The Shard's bag description (bank 850, row id - 1829, blank before) is a placeholder written from the recipe: three lines of at most 36 characters (the bag window shows 3 lines)
Usage (from yellow-heartgold, PYTHONPATH=tools): ingredient_icons.py <in.nds> <out.nds> [preview.png]"""
import sys
import ndspy.narc
import ndspy.rom
from PIL import Image, ImageDraw
from key_item_icons import canvas, outline, encode, preview, TEMPLATE
from opening import encode_text
from parcel_quest import PH
from prototype import decode_messages, encode_messages

HERBA = {1904: 'Sweet', 1905: 'Salty', 1906: 'Sour', 1907: 'Bitter', 1908: 'Spicy'}
CANARI_BREAD, STELLAR_SHARD = 2684, 2549
# flavour -> (leaf, leaf highlight, leaf shadow)
FLAVOURS = {'Sweet': ((255, 122, 170), (255, 206, 226), (196, 64, 118)),
            'Salty': ((240, 200, 60), (255, 244, 170), (186, 140, 24)),
            'Sour': ((118, 208, 78), (200, 246, 150), (60, 142, 40)),
            'Bitter': ((112, 126, 232), (186, 196, 255), (62, 70, 168)),
            'Spicy': ((236, 78, 48), (255, 160, 120), (170, 36, 28))}
STEM, STEM_LIGHT = (70, 140, 60), (130, 196, 96)


def herba_palette(flavour):
    leaf, light, shade = FLAVOURS[flavour]
    return [None, (34, 30, 44), leaf, light, shade, STEM, STEM_LIGHT, (255, 255, 255), (252, 232, 120), None, None, None, None, None, None, None]


def herba():
    """A small sprig: a curved stem, a big leaf on each side and a bud on top, with a sparkle."""
    im, d = canvas()
    d.line([(16, 28), (15, 22), (16, 16), (16, 10)], fill=5, width=2)                                        # the stem
    d.line([(16, 27), (15, 22)], fill=6)
    d.polygon([(15, 22), (6, 21), (3, 15), (4, 11), (9, 12), (13, 16)], fill=2)                               # left leaf
    d.polygon([(4, 12), (9, 12), (13, 16), (8, 14)], fill=3)                                                  # its highlight
    d.polygon([(15, 22), (14, 20), (13, 16), (9, 18), (8, 21)], fill=4)                                       # its shadow
    d.polygon([(17, 20), (26, 19), (29, 13), (28, 9), (23, 10), (19, 14)], fill=2)                            # right leaf
    d.polygon([(28, 10), (23, 10), (19, 14), (24, 12)], fill=3)
    d.polygon([(17, 20), (18, 18), (19, 14), (23, 16), (24, 19)], fill=4)
    d.polygon([(16, 4), (19, 8), (18, 12), (16, 14), (14, 12), (13, 8)], fill=2)                              # the bud
    d.polygon([(16, 4), (14, 7), (15, 11), (16, 7)], fill=3)
    d.line([(17, 8), (17, 12)], fill=4)
    for x, y in ((26, 3), (4, 5)):                                                                            # sparkles
        d.point((x, y), fill=7)
        d.line([(x - 1, y), (x + 1, y)], fill=8)
        d.line([(x, y - 1), (x, y + 1)], fill=8)
    outline(im)
    return im


BREAD_PALETTE = [None, (60, 32, 20), (248, 200, 80), (255, 232, 150), (214, 150, 48), (150, 90, 30), (40, 30, 40), (255, 255, 255), (244, 120, 40), (250, 150, 160), None, None, None, None, None, None]


def bread():
    """A round bun made to look like Canari's face: golden crust, two eyes with glints, an orange beak, pink cheeks."""
    im, d = canvas()
    d.ellipse((3, 5, 28, 28), fill=4)                                                                         # the crust ring
    d.ellipse((4, 6, 27, 26), fill=2)                                                                         # the golden bun
    d.ellipse((6, 7, 15, 13), fill=3)                                                                         # top-left shine
    d.arc((4, 6, 27, 26), 40, 140, fill=4)                                                                    # lower shade
    d.arc((5, 7, 26, 25), 50, 130, fill=5)
    d.ellipse((9, 13, 12, 17), fill=6)                                                                        # eyes
    d.ellipse((19, 13, 22, 17), fill=6)
    d.point((10, 14), fill=7)
    d.point((20, 14), fill=7)
    d.polygon([(14, 17), (18, 17), (16, 20)], fill=8)                                                         # the beak
    d.ellipse((6, 18, 9, 20), fill=9)                                                                         # cheeks
    d.ellipse((23, 18, 26, 20), fill=9)
    d.line([(13, 4), (15, 3), (17, 4)], fill=8)                                                               # a little crest on top
    outline(im)
    return im


SHARD_PALETTE = [None, (30, 24, 56), (150, 226, 255), (255, 255, 255), (255, 140, 200), (255, 226, 110), (130, 240, 150), (150, 140, 255), (100, 170, 235), (214, 120, 255), None, None, None, None, None, None]


def shard():
    """A tall faceted crystal shard: every facet a different colour (the Stellar type is all of them), a white glint and two sparkles."""
    im, d = canvas()
    d.polygon([(16, 2), (23, 10), (21, 26), (16, 30), (11, 26), (9, 10)], fill=2)                             # the body
    d.polygon([(16, 2), (9, 10), (13, 12), (16, 8)], fill=3)                                                  # top-left facet (white)
    d.polygon([(16, 2), (23, 10), (19, 12), (16, 8)], fill=4)                                                 # top-right facet (pink)
    d.polygon([(9, 10), (13, 12), (14, 22), (11, 26)], fill=7)                                                # left (violet)
    d.polygon([(13, 12), (19, 12), (18, 22), (14, 22)], fill=5)                                               # middle (gold)
    d.polygon([(19, 12), (23, 10), (21, 26), (18, 22)], fill=6)                                               # right (green)
    d.polygon([(14, 22), (18, 22), (21, 26), (16, 30), (11, 26)], fill=9)                                     # bottom (magenta)
    d.line([(15, 11), (14, 17)], fill=3)                                                                      # glint
    for x, y in ((27, 5), (5, 22)):
        d.point((x, y), fill=3)
        d.line([(x - 1, y), (x + 1, y)], fill=3)
        d.line([(x, y - 1), (x, y + 1)], fill=3)
    outline(im)
    return im


def icons():
    out = {item: (herba(), herba_palette(flavour)) for item, flavour in HERBA.items()}
    out[CANARI_BREAD] = (bread(), BREAD_PALETTE)
    out[STELLAR_SHARD] = (shard(), SHARD_PALETTE)
    return out


SHARD_DESCRIPTION = "A shard that glitters in every\ncolor. It is an ingredient for\nthe STELLAR SANDWICH."


def patch(rom):
    items = ndspy.narc.NARC(rom.getFileByName('a/0/1/8'))
    tn, tc = bytes(items.files[TEMPLATE * 2 + 2]), bytes(items.files[TEMPLATE * 2 + 3])
    done = []
    for item, (im, pal) in icons().items():
        items.files[item * 2 + 2], items.files[item * 2 + 3] = encode(im, pal, tn, tc)
        done.append(item)
    rom.setFileByName('a/0/1/8', items.save())
    texts = ndspy.narc.NARC(rom.getFileByName('a/0/2/7'))
    key, rows = decode_messages(texts.files[850])
    row = STELLAR_SHARD - 1829
    assert rows[row] == [65535], 'the Shard description row is not blank'
    rows[row] = decode_messages(encode_text([SHARD_DESCRIPTION], PH))[1][0]
    texts.files[850] = encode_messages(key, rows)
    rom.setFileByName('a/0/2/7', texts.save())
    return dict(icons=done, shard_description_row=row)


if __name__ == '__main__':
    if len(sys.argv) > 3:
        ic = icons()
        preview([ic[i] for i in (1904, 1905, 1906, 1907, 1908, 2684, 2549)], sys.argv[3])
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
