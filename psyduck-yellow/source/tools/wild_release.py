"""Prototype 0291: the species that are NOT legendary-class go back into the postgame wild spread (owner 2026-11-18, after the Embedded Tower session).
tools/postgame_spread.py EVENT = number RANGES of held-back 'legendary-class' species; the ranges caught 13 ordinary Pokemon, which therefore appeared nowhere:
  Phione 489, Kubfu 891 ('a DLC starter, not a Legendary'), Frigibax 996, Arctibax 997, Baxcalibur 998, Gimmighoul 999, Gholdengo 1000, Dipplin 1011, Poltchageist 1012, Sinistcha 1013, Archaludon 1018, Hydrapple 1019.
Enamorus 905 is the opposite case: the owner's Legendary list has it (Embedded Tower, Legendary table) but it was not in the ranges, so the spread placed it in the wild: it is added to the held-back set.
The spread is deterministic and reproduces the postgame tables of ROM 0289 byte for byte when run unchanged (checked 2026-11-18: 0 differing members), so the tool simply re-runs it with the new held-back set.
Urshifu / Naganadel / Melmetal / Cosmoem / Solgaleo / Lunala stay held back: they come from evolution (Kubfu scrolls, Poipole, Meltan, Cosmog).
Usage (from yellow-heartgold, PYTHONPATH=tools): wild_release.py <in.nds> <out.nds> [report.json]"""
import sys
import ndspy.narc
import ndspy.rom
import postgame_spread as p

RELEASE = {489, 891, 996, 997, 998, 999, 1000, 1011, 1012, 1013, 1018, 1019}
HOLD = {905}


def spread_last(d, a, new):
    """postgame_spread.spread with the released species placed LAST, so every earlier placement is exactly the old one."""
    tabs = p.tables(d)
    free = {b: {'land': list(t['land']), 'water': list(t['water'])} for b, t in tabs.items()}
    placed = p.collections.defaultdict(list)
    leftovers = []
    count = p.collections.Counter()
    hold = {s for s in a['place'] if p.dexnum(s) in HOLD}
    order = sorted(a['place'], key=lambda x: (x in new, -p.floor_level(d, x), x))
    for s in order:
        ty = p.types(d, s)
        water = p.WATER in ty
        night = bool(ty & {p.GHOST, p.DARK}) and not water
        home_kanto = p.dexnum(s) <= 151
        home_johto = 152 <= p.dexnum(s) <= 251
        want = p.floor_level(d, s)
        for n in range(p.PLACES):
            best = None
            for need_level in [level for _, level in p.FLOORS if level <= want][::-1]:
                best = p.best_slot(d, s, tabs, free, placed, count, ty, water, night, home_kanto, home_johto, n, need_level)
                if best:
                    break
            if best is None:
                break
            _, b, unit = best
            pool = free[b]['water' if water else 'land']
            pool.remove(unit)
            if not water and not night:
                pool.remove(('n', unit[1], unit[2]))
            count[b] += 1
            placed[s].append((b, 'water', unit[0], unit[1]) if water else (b, 'land', 'n' if night else 'dn', unit[1]))
        if not placed[s]:
            leftovers.append(s)
        if s == [x for x in order if x not in new][-1]:                             # end of the old pass: give back the slots of the species that left the wild (Enamorus), so nothing else moves
            for h in hold:
                for b, kind, part, k in placed.pop(h, []):
                    pool = free[b]['water' if kind == 'water' else 'land']
                    if kind == 'water':
                        pool.append(next(u for u in tabs[b]['water'] if u[0] == part and u[1] == k))
                    else:
                        lvl = next(u[2] for u in tabs[b]['land'] if u[1] == k)
                        pool.append(('n', k, lvl)) if part == 'n' else (pool.append(('d', k, lvl)), pool.append(('n', k, lvl)))
                    count[b] -= 1
    return placed, leftovers


def patch(rom, report=None):
    narc = ndspy.narc.NARC(rom.getFileByName('a/0/3/7'))
    before = [bytes(f) for f in narc.files]
    p.EVENT = set(p.EVENT) - RELEASE                                          # Enamorus (HOLD) stays a wild species in the analysis so every placement before the released ones is the old one; its slots are handed back afterwards
    d = p.load(rom)
    a = p.analyse(d)
    old_place = set(a['place']) - {s for s in a['place'] if p.dexnum(s) in RELEASE}
    placed, left = spread_last(d, a, {s for s in a['place'] if p.dexnum(s) in RELEASE})
    files = p.write(d, placed)
    members = list(before)
    for b, f in files.items():
        members[p.POSTGAME + b] = bytes(f)
    narc.files = members
    rom.setFileByName('a/0/3/7', narc.save())
    names = {p.dexnum(s): d['name'][s] for s in a['place'] if p.dexnum(s) in RELEASE}
    summary = dict(to_place=len(a['place']), placed=len(placed), leftovers=[d['name'][s] for s in left],
                   members_changed=sum(1 for x, y in zip(before, members) if x != y),
                   released={names[k]: len(placed[next(s for s in placed if p.dexnum(s) == k)]) for k in sorted(names)})
    return summary


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom, sys.argv[3] if len(sys.argv) > 3 else None))
    rom.saveToFile(sys.argv[2])
