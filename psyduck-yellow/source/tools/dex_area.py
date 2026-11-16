"""Prototype 0314 (owner 2026-11-18: the Pokedex AREA page shows "Area Unknown" for every species whose wild spots we added or changed): regenerate the Area page's data from OUR wild tables.
How the page works (pret/pokeheartgold src/application/pokedex/ov18_021E5C40.c, checked against the retail ROM with this tool's own validation, 193 of 204 overworld lists and 69 of 75 dungeon lists reproduced exactly):
 - NARC a/1/3/3 (zukan_enc): member 0 = gDungeons, member 1 = gOverworlds, then member (method * STRIDE + 2 + species) = u32 list of AREA indices ending in 0 ([0] = none). STRIDE is 1075 in this ROM (retail 495; hg-engine widened it).
 - Overworld areas 1..68 (gOverworlds) and dungeon areas 1..25 (gDungeons) are the places drawn on the Dex map; sOverworldMapIDs / sDungeonMapIDs (copied below from the decomp) give each index a retail map id.
 - Methods: 3 / 4 / 5 = overworld morning / day / night (that time's land list + surf + rock smash + old / good / super rod species of the area's maps), 0 / 1 / 2 = the same for dungeon areas, 7 = overworld radio + Headbutt species, 6 = dungeon radio + Headbutt species (7 and 6 are NOT touched).
 - An area is every map that shares the representative map's map section (header byte 18); its species are the union of those maps' wild tables (member b = before the first Hall of Fame, 256 + b = the postgame copy), maps from the extension table (ids >= 540) included.
Usage (from yellow-heartgold, PYTHONPATH=tools): dex_area.py <in.nds> <out.nds> [report.json]   (--report: only print what would be written)"""
import collections
import json
import struct
import sys
import ndspy.narc
import ndspy.rom
import map_header_extension as ext

STRIDE = 1075
EXTRA = {('ow', 52): (70,),        # POKEMON TOWER (extension maps 542-545): the Dex map has no Lavender Town, so Route 10 (the Lavender side)
         ('ow', 67): (202,),       # SAFARI ZONE (map 357): the retail page shows it on the Safari Zone Gate
         ('ow', 36): (213,)}       # TEAM ROCKET HQ (extension maps 575-586, the Kanto hideout under the Game Corner): Celadon City
SPECIES = 1075
POSTGAME = 256
OVERWORLD = [65535, 60, 33, 67, 34, 35, 73, 36, 37, 38, 39, 40, 41, 78, 42, 43, 77, 94, 95, 75, 44, 45, 88, 46, 89, 47, 48, 151, 90, 20, 91, 92, 49, 50, 52, 54, 55, 56, 57, 152, 30, 31, 32, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 422, 25, 26, 93, 27, 28, 29, 414, 51, 74, 174, 24, 65535]                         # sOverworldMapIDs (decomp), index = area number
DUNGEON = [65535, 155, 113, 99, 177, 117, 96, 7, 332, 121, 119, 120, 253, 176, 449, 146, 462, 279, 342, 240, 108, 124, 126, 106, 147, 145]                              # sDungeonMapIDs


def tables(rom):
    """-> {map id: (wild bank, map section)} for the native and the extension maps."""
    d = rom.loadArm9().sections[0].data
    out = {m: (d[0xF6BE0 + 24 * m], d[0xF6BE0 + 24 * m + 18]) for m in range(540)}
    for k, rec in enumerate(ext.records(rom)):
        out[540 + k] = (rec[0], rec[18])
    return out


def kinds(f):
    """species sets of one wild table (196 bytes): land lists (morning, day, night) and the water / rock smash species"""
    def u(at, n, step, off):
        return {struct.unpack_from('<H', f, at + step * i + off)[0] & 0x7FF for i in range(n)} - {0}
    land = [u(20 + 24 * t, 12, 2, 0) if f[0] else set() for t in range(3)]
    water = set()
    for rate, at, n in ((f[1], 100, 5), (f[2], 120, 2), (f[3], 128, 5), (f[4], 148, 5), (f[5], 168, 5)):
        if rate:
            water |= u(at, n, 4, 2)
    return land, water


def areas(rom, enc_files, table):
    """-> {('ow' | 'dg', index): (maps, [morning, day, night species sets])}"""
    out = {}
    for kind, lst in (('ow', OVERWORLD), ('dg', DUNGEON)):
        for i in range(1, len(lst)):
            rep = lst[i]
            if rep == 0xFFFF:
                continue
            sec = table[rep][1]
            maps = [m for m, (b, s) in table.items() if s == sec or s in EXTRA.get((kind, i), ())]
            sets = [set(), set(), set()]
            for m in maps:
                b = table[m][0]
                if b == 255:
                    continue
                for member in (b, POSTGAME + b):
                    if member < len(enc_files) and len(enc_files[member]) >= 196:
                        land, water = kinds(bytes(enc_files[member]))
                        for t in range(3):
                            sets[t] |= land[t] | water
            out[(kind, i)] = (maps, sets)
    return out


def patch(rom, report=None):
    zid = rom.filenames.idOf('a/1/3/3')
    z = ndspy.narc.NARC(rom.files[zid])
    enc = ndspy.narc.NARC(rom.getFileByName('a/0/3/7')).files
    table = tables(rom)
    ar = areas(rom, enc, table)
    lists = collections.defaultdict(lambda: collections.defaultdict(list))        # method -> species -> [area indices]
    for (kind, i), (maps, sets) in ar.items():
        for t in range(3):
            method = (3 if kind == 'ow' else 0) + t
            for sp in sets[t]:
                if 0 < sp < SPECIES:
                    lists[method][sp].append(i)
    changed = 0
    for method in range(6):
        for sp in range(1, SPECIES):
            new = struct.pack('<%dI' % (len(lists[method][sp]) + 1), *sorted(lists[method][sp]), 0)
            if bytes(z.files[method * STRIDE + 2 + sp]) != new:
                changed += 1
                z.files[method * STRIDE + 2 + sp] = new
    rom.files[zid] = z.save()
    if report:
        json.dump({'%s%d' % k: dict(maps=v[0], sizes=[len(s) for s in v[1]]) for k, v in ar.items()}, open(report, 'w'), indent=1)
    return changed


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print('members changed:', patch(rom, sys.argv[3] if len(sys.argv) > 3 else None))
    rom.saveToFile(sys.argv[2])
