"""ROM 0345 (owner 2026-11-17): bag icons from the owner's own pictures (160x160, files named Bag_<item>_SV/ZA_Sprite.png, kept in private/herba-source, git-ignored): the five Herba Mystica (1904-1908),
the Stellar Tera Shard (2549) and Canari Bread (2684); these replace the PKHeX-based icons of 0343 for the last two. PKHeX has no Herba art.
Each picture is cropped to its drawing, scaled to fit 28 pixels, given a dark one-pixel outline and 14 colours, centred on the 32x32 icon, edge colours cleaned and reduced to 15 colours (same conversion as pkhex_item_icons.py), written into a/0/1/8 files 2*id+2 / +3.
Usage (from yellow-heartgold, PYTHONPATH=tools): herba_icons.py <in.nds> <out.nds> <picture dir> [small]   ('small' = the five 40x40 Herba pictures only)"""
import sys
from pathlib import Path
import ndspy.narc
import ndspy.rom
from PIL import Image
from key_item_icons import encode, TEMPLATE
from pkhex_item_icons import to_icon

PICTURES = {
    'Bag_Sweet_Herba_Mystica_SV_Sprite.png': (1904, 'Sweet Herba Mystica'),
    'Bag_Salty_Herba_Mystica_SV_Sprite.png': (1905, 'Salty Herba Mystica'),
    'Bag_Sour_Herba_Mystica_SV_Sprite.png': (1906, 'Sour Herba Mystica'),
    'Bag_Bitter_Herba_Mystica_SV_Sprite.png': (1907, 'Bitter Herba Mystica'),
    'Bag_Spicy_Herba_Mystica_SV_Sprite.png': (1908, 'Spicy Herba Mystica'),
    'Bag_Stellar_Tera_Shard_SV_Sprite.png': (2549, 'Stellar Tera Shard'),
    'Bag_Canari_Bread_ZA_Sprite.png': (2684, 'Canari Bread'),
}


def prepare(path, out):
    im = Image.open(path).convert('RGBA')
    im = im.crop(im.getbbox())
    scale = 28 / max(im.size)
    big = im.resize((max(1, round(im.width * scale * 2)), max(1, round(im.height * scale * 2))), Image.LANCZOS)      # two steps keep the dark outline
    small = big.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.BOX)
    small.save(out)
    return out


SMALL = {                                              # the owner's second set (40x40 pictures, 2026-11-17), same flavours in the same colour order
    'herba_small_src_14.png': (1907, 'Bitter Herba Mystica'),
    'herba_small_src_15.png': (1905, 'Salty Herba Mystica'),
    'herba_small_src_16.png': (1906, 'Sour Herba Mystica'),
    'herba_small_src_17.png': (1908, 'Spicy Herba Mystica'),
    'herba_small_src_18.png': (1904, 'Sweet Herba Mystica'),
}


def patch(rom, src_dir, work, pictures=None):
    pictures = pictures or PICTURES
    items = ndspy.narc.NARC(rom.getFileByName('a/0/1/8'))
    tn, tc = bytes(items.files[TEMPLATE * 2 + 2]), bytes(items.files[TEMPLATE * 2 + 3])
    done = {}
    Path(work).mkdir(parents=True, exist_ok=True)
    for name, (item, label) in pictures.items():
        small = prepare(Path(src_dir) / name, Path(work) / ('small_%d.png' % item))
        im, pal = to_icon(small, colors=14, outline=(30, 24, 36))
        items.files[item * 2 + 2], items.files[item * 2 + 3] = encode(im, pal, tn, tc)
        done[item] = label
    rom.setFileByName('a/0/1/8', items.save())
    return done


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom, sys.argv[3], Path(sys.argv[2]).parent / 'work', SMALL if len(sys.argv) > 4 and sys.argv[4] == 'small' else None))
    rom.saveToFile(sys.argv[2])
