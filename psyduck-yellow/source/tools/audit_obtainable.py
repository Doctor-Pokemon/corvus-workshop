"""READ-ONLY audit (owner 2026-11-18: "run it"): which of the 1,025 National Dex species can a player obtain in ROM <rom>, and by what kind of route?
Sources read from the ROM and the build tools (no gameplay is simulated):
  wild-pre / wild-post : species in the encounter tables (a/0/3/7) of every map that uses one (members b = before the first Hall of Fame, 256 + b = after), all slot kinds (land, surf, rods, rock smash, swarm not read).
  script               : literal species in script commands GiveMon (137), GiveEgg (138) and WildBattle (589) in every script bank (a/0/1/2). Byte-pattern scan: possible false positives, so species whose ONLY source is a script are printed separately.
  script-var           : WildBattle whose species is a variable, filled by a SetVar (41) within the 400 bytes before it (HeartGold's own static battles do this).
  tower / static       : the Embedded Tower tables (tools/tower_tables.TABLES), legend_spots.SPOTS and legend_spots2.SPOTS2 (the pending Cresselia / Shaymin spots are NOT counted: they do not show in play).
  given / fossil       : the starter / gift names of postgame_spread.GIVEN and the fossil revival species.
  evolution            : every species an obtainable species evolves into, by ANY method (item evolutions: the League shop sells the items; trade ones: the Linking Cord; both postgame, see the plan).
  egg                  : the base species of an obtainable evolution line, when its egg group is not 'Undiscovered' (needs a Ditto or a compatible pair at the shared Day Care).
Not read: Headbutt trees, Bug-Catching Contest, Safari Zone tables if they live elsewhere, swarms, roamers (CreateRoamer), shop stock, Game Corner prizes, Mystery Gift, Poke Walker. Species sold or given there would show up as 'unobtainable' here although they are not.
Usage (from yellow-heartgold, PYTHONPATH=tools): audit_obtainable.py <rom.nds> [report.json]"""
import collections
import json
import struct
import sys
import ndspy.narc
import ndspy.rom
import postgame_spread as ps
import tower_tables
import legend_spots
import legend_spots2

KNOWN = {                                                  # avenues the scan cannot read (HeartGold's own scripts / owner confirmation), so a species here is NOT reported as missing
    144: 'Articuno: native script, bank 14 (legendary audit 2026-11-12; Seafoam Islands); gates unchecked',
    145: 'Zapdos: native script, bank 191 (audit 2026-11-12; HG Power Plant, NOT rebuilt in the Yellow style); gates unchecked',
    146: 'Moltres: Victory Road static battle (built, owner Hall of Fame 2026-11-09)',
    150: 'Mewtwo: native script, bank 11 (Cerulean Cave, untouched; owner 2026-11-18)',
    243: 'Raikou: roamer 0, active in the owner save (owner 2026-11-18)', 244: 'Entei: roamer 1, active in the owner save (owner 2026-11-18)',
    245: 'Suicune: static encounter in a questline (banks 24 / 216); owner has not finished the questline',
    249: 'Lugia: bank 104 script 1 (map 244); the owner is playing the questline to verify',
    250: 'Ho-Oh: bank 21 script 1 (maps 340 / 633 / 849); the owner is playing the questline to verify',
    380: 'Latias: static scene bank 750 script 11 + roamers (audit 2026-11-12), not verified in play',
    381: 'Latios: static scene bank 750 script 11 + roamers (audit 2026-11-12), not verified in play',
    382: 'Kyogre: Embedded Tower chamber when the Red Orb is held (owner 2026-11-18)', 384: 'Rayquaza: Embedded Tower (audit 2026-11-12)',
    483: 'Dialga: Sinjoh Ruins egg (owner 2026-11-18; bank 131)', 484: 'Palkia: Sinjoh Ruins egg', 487: 'Giratina: Sinjoh Ruins egg',
    490: 'Manaphy: Mom\'s final gift (ROM 0295), also a Mystery Gift egg',
}
FOSSILS = {138, 140, 142, 345, 347, 408, 410, 614, 616, 746, 748, 930, 931, 932, 933}        # Omanyte Kabuto Aerodactyl Lileep Anorith Cranidos Shieldon Tirtouga Archen Tyrunt Amaura + the four Gen 8 pairs


def sid(dex):
    return dex if dex <= 493 else dex + 50


def main(path, report=None):
    rom = ndspy.rom.NintendoDSRom.fromFile(path)
    d = ps.load(rom)
    src = collections.defaultdict(set)
    for b in d['used']:
        for tab, label in ((b, 'wild-pre'), (256 + b, 'wild-post')):
            if tab < len(d['files']):
                for s in ps.species_of(d['files'][tab]):
                    src[s].add(label)
    banks = ndspy.narc.NARC(rom.getFileByName('a/0/1/2')).files
    for bank in banks:
        raw = bytes(bank)
        for i in range(0, len(raw) - 12):                                                                # every byte offset: instructions are not 2-byte aligned (the first run stepped by 2 and missed odd ones)
            op = struct.unpack_from('<H', raw, i)[0]
            if op in (137, 589):
                sp, lv = struct.unpack_from('<2H', raw, i + 2)
                if 1 <= sp <= 1075 and (1 <= lv <= 100 or 0x4000 <= lv <= 0x8020):                     # the level may be a variable
                    src[sp].add('script')
                elif op == 589 and 0x4000 <= sp <= 0x8020 and 1 <= lv <= 0x8020:                      # the species is a variable: look back for the SetVar that filled it
                    for j in range(i - 2, max(-1, i - 400), -2):
                        o2, a2, v2 = struct.unpack_from('<3H', raw, j) if j + 6 <= len(raw) else (0, 0, 0)
                        if o2 == 41 and a2 == sp and 1 <= v2 <= 1075:
                            src[v2].add('script-var')
            elif op == 138:
                sp, loc = struct.unpack_from('<2H', raw, i + 2)
                if 1 <= sp <= 1075 and loc < 64:
                    src[sp].add('script')
    for table in tower_tables.TABLES:
        for dex in table:
            src[sid(dex)].add('tower')
    for spots in (legend_spots.SPOTS, legend_spots2.SPOTS2, legend_spots2.SECOND):
        for spot in spots.values():
            src[spot['species']].add('static')
    for s in FOSSILS:
        src[s].add('fossil')
    names = {s: n for s, n in d['name'].items()}
    for n in ps.GIVEN:
        for s in range(1, 1076):
            if d['name'].get(s) == n and ps.dexnum(s):
                src[s].add('given')
                break
    succ, pre = collections.defaultdict(set), collections.defaultdict(set)
    for s in range(1, 1076):
        for k in range(9):
            m, p, t = struct.unpack_from('<3H', d['evo'][s], 6 * k)
            if m and t and 0 < (t & 0x7FF) < 1076:
                succ[s].add(t & 0x7FF)
                pre[t & 0x7FF].add(s)
    have = {s for s in src if ps.dexnum(s)}
    stack = list(have)
    evolved = set()
    while stack:
        s = stack.pop()
        for t in succ[s]:
            if t not in have:
                have.add(t)
                evolved.add(t)
                src[t].add('evolution')
                stack.append(t)
    eggs = set()
    for s in list(have):
        base = s
        while pre[base]:
            base = min(pre[base])
        if base not in have and d['pers'][base][22] != 15 and d['pers'][base][23] != 15:
            eggs.add(base)
    for s in eggs:
        have.add(s)
        src[s].add('egg')
    dex = [s for s in range(1, 1076) if ps.dexnum(s)]
    missing = [s for s in dex if s not in have]
    unknown = []
    script_only = [s for s in dex if src.get(s) in ({'script'}, {'script-var'}, {'script', 'script-var'})]
    print('species', len(dex), 'obtainable', len([s for s in dex if s in have]), 'unobtainable', len(missing))
    print('by kind:', {k: len([s for s in dex if k in src.get(s, ())]) for k in ('wild-pre', 'wild-post', 'script', 'script-var', 'tower', 'static', 'fossil', 'given', 'evolution', 'egg')})
    unknown = [s for s in missing if ps.dexnum(s) not in KNOWN]
    print('Not found by the scan but with a known avenue (KNOWN):', [(ps.dexnum(s), d['name'][s]) for s in missing if ps.dexnum(s) in KNOWN])
    print('NO ROUTE AT ALL (dex, name):', [(ps.dexnum(s), d['name'][s]) for s in unknown])
    print('ONLY a script literal (check by hand):', [(ps.dexnum(s), d['name'][s]) for s in script_only])
    if report:
        json.dump(dict(missing=[(ps.dexnum(s), d['name'][s]) for s in missing], no_route=[(ps.dexnum(s), d['name'][s]) for s in unknown], script_only=[(ps.dexnum(s), d['name'][s]) for s in script_only],
                       sources={str(ps.dexnum(s)): sorted(src.get(s, ())) for s in dex}), open(report, 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
