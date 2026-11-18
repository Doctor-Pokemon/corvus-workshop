"""ROM 0342 (owner 2026-11-17): the eight Kanto gym leaders give the Stellar Sandwich ingredients, one each, with the badge.
The Eatathon chef (map 383) asks for 1 Sandwich (Mart), 1 Stellar Tera Shard, one of each Herba Mystica and 2 Canari Bread; nothing gave those items before.
Owner choice (2026-11-17): one per Kanto gym, and the owner's own table: Brock Canari Bread; Misty Salty Herba Mystica; Surge Canari Bread; Erika Sweet; Janine Sour; Sabrina Stellar Tera Shard; Blaine Spicy;
Jesse and James at the Viridian Gym Bitter Herba Mystica. (ROM 0341 had my first assignment; 0342 = this table, built from 0340.) The lines are PLACEHOLDERS.
Method = z_crystal_gifts.py (tail hooks), extended for the leaders that already carry a hm_gym_gifts.py hook:
- Brock / Misty / Surge / Blaine / Giovanni (map 579): the native tails were already replaced by 'GoTo <HM helper>' (the helper starts with WaitButton, CloseMsg). Those GoTos now point to the new helper,
  which does WaitButton, CloseMsg, the gift, and then jumps to the HM helper + 4 (its own first two commands are already done).
- Erika / Janine / Sabrina: the native tails 'WaitButton, CloseMsg, ReleaseAll, End' become 'GoTo helper' as in z_crystal_gifts; Erika and Janine also have a repeat-talk ending
  'CallStd 2009, CloseMsg, ReleaseAll, End' whose first 6 bytes become 'GoTo helper2' (helper2 repeats CallStd 2009 + CloseMsg first).
Each gift: badge owned and the leader's own gift flag clear -> line, GiveItem, flag set, fanfare, "received <item>!" (bag full: message, flag stays clear, the next talk retries on the hooked paths).
FLAGS: 0xA4A-0xA51 (flag_safety.is_free on ROM 0340: no engine literal, no script/actor use, above the trainer-defeat range 0x550 + 1113 ids).
Usage (from yellow-heartgold, PYTHONPATH=tools): stellar_ingredients.py <in.nds> <out.nds>"""
import struct
import sys
import ndspy.rom
import flag_safety
from johto_step3d import install
from johto_step3d import starts as bank_starts
from johto_step3e import A
from z_crystal_gifts import open_map, FULL

WAIT_CLOSE = struct.pack('<2H', 50, 53)                          # WaitButton, CloseMsg
TAIL = struct.pack('<4H', 50, 53, 97, 2)                         # WaitButton, CloseMsg, ReleaseAll, End
STD_PREFIX = struct.pack('<3H', 20, 2009, 53)                    # CallStd 2009, CloseMsg
STD_TAIL = STD_PREFIX + struct.pack('<2H', 97, 2)                # ... ReleaseAll, End
LINE = 'Take this ingredient, too.'

CANARI, SWEET, SALTY, SOUR, BITTER, SPICY, STELLAR_SHARD = 2684, 1904, 1905, 1906, 1907, 1908, 2549   # Herba Mystica ids 1904-1908 in this order
# (leader, map, badge index (Boulder 8 ... Earth 15), item, item name, gift flag, mode)
GIFTS = [
    ('Brock', 473, 8, CANARI, 'Canari Bread', 0xA4A, 'chain'),
    ('Misty', 427, 9, SALTY, 'Salty Herba Mystica', 0xA4B, 'chain'),
    ('Surge', 365, 10, CANARI, 'Canari Bread', 0xA4C, 'chain'),
    ('Erika', 395, 11, SWEET, 'Sweet Herba Mystica', 0xA4D, 'direct'),
    ('Janine', 480, 12, SOUR, 'Sour Herba Mystica', 0xA4E, 'direct'),
    ('Sabrina', 410, 13, STELLAR_SHARD, 'Stellar Tera Shard', 0xA4F, 'direct'),
    ('Blaine', 457, 14, SPICY, 'Spicy Herba Mystica', 0xA50, 'chain'),
    ('Jesse and James (Viridian Gym, map 579)', 579, 15, BITTER, 'Bitter Herba Mystica', 0xA51, 'chain'),
]


def helper(base, badge, item, flag, m_line, m_got, m_full, prefix, chain=None):
    a = A()
    a.raw(prefix)                                                # the commands the replaced ending started with
    a.op(294, badge, 0x800C).compare(0x800C, 0).jump('done', 1)
    a.check_flag(flag).jump('done', 1)
    a.msg(m_line)
    a.op(125, item, 1, 0x800C).compare(0x800C, 0).jump('full', 1)
    a.op(30, flag)
    a.raw(struct.pack('<HB', 190, 0)).op(78, 0x4A1).msg(m_got).op(79)     # BufferPlayersName 0 first: a start-of-script hook runs before the leader's own script has set the {PLAYER} buffer
    a.label('done')
    if chain is None:
        a.raw(struct.pack('<2H', 97, 2))                         # ReleaseAll, End
    else:
        a.jump(('abs', chain))
    a.label('full').msg(m_full)
    if chain is None:
        a.raw(struct.pack('<2H', 97, 2))
    else:
        a.jump(('abs', chain))
    return a.build(base)


def start_helper(base, badge, item, flag, m_line, m_got, m_full, back):
    """Direct-mode fallback hook on the leader's FIRST instruction after LockAll / FacePlayer ('CheckBadge <badge>, 0x800C'): the gift runs before the leader's own talk
    (flag-guarded, so it only fires once), then CheckBadge is repeated and the script continues right after the replaced instruction.
    Found necessary on the Janine test: her Surf-gift path ends with 'ReleaseAll, End' (no tail to hook)."""
    a = A()
    a.op(294, badge, 0x800C).compare(0x800C, 0).jump('recheck', 1)
    a.check_flag(flag).jump('recheck', 1)
    a.msg(m_line)
    a.op(125, item, 1, 0x800C).compare(0x800C, 0).jump('full', 1)
    a.op(30, flag)
    a.raw(struct.pack('<HB', 190, 0)).op(78, 0x4A1).msg(m_got).op(79)     # BufferPlayersName 0 first: a start-of-script hook runs before the leader's own script has set the {PLAYER} buffer
    a.label('recheck').op(294, badge, 0x800C).jump(('abs', back))
    a.label('full').msg(m_full).op(294, badge, 0x800C).jump(('abs', back))
    return a.build(base)


def live_ranges(bank, badge, actor_ids):
    """The leader's own LIVE scripts: CheckBadge <badge> + GiveBadge <badge> + a hookable ending, and an actor uses the script (script id = index + 1).
    Banks also hold dead copies (Janine's and Sabrina's earlier versions, Viridian's rematch copy) and appended helpers with look-alike bytes: hooking the first match patched a dead script (found on the first Sabrina test)."""
    unsorted = bank_starts(bank)
    st = sorted(unsorted)
    give, check = struct.pack('<2H', 295, badge), struct.pack('<2H', 294, badge)
    found = []
    p = bank.find(give)
    while p >= 0:
        begin = max(s for s in st if s <= p)
        end = min([s for s in st if s > begin] + [len(bank)])
        if ((begin, end) not in found and bank.find(check, begin, end) >= 0 and begin in unsorted
                and unsorted.index(begin) + 1 in actor_ids and (find_all(bank, TAIL, begin, end) or hm_gotos(bank, begin, end))):
            found.append((begin, end))
        p = bank.find(give, p + 1)
    assert found, ('no live leader script', badge)
    return found


def find_all(bank, pat, begin, end):
    out, p = [], bank.find(pat, begin, end)
    while p >= 0:
        out.append(p)
        p = bank.find(pat, p + 1, end)
    return out


def hm_gotos(bank, begin, end):
    """GoTo + two pad bytes (a hm_gym_gifts tail) whose target starts with WaitButton, CloseMsg."""
    out = []
    for p in find_all(bank, struct.pack('<H', 22), begin, end - 7):
        if bank[p + 6:p + 8] == b'\0\0':
            t = p + 6 + struct.unpack_from('<i', bank, p + 2)[0]
            if 0 <= t < len(bank) - 4 and bank[t:t + 4] == WAIT_CLOSE:
                out.append((p, t))
    return out


def start_sites(bank, ranges, badge):
    site = struct.pack('<3H', 294, badge, 0x800C)
    out = []
    for begin, end in ranges:
        p = bank.find(site, begin, min(end, begin + 24))
        if p >= 0:
            out.append(p)
    return out


def sites_in(bank, ranges, pattern=None, chain=False):
    out = []
    for begin, end in ranges:
        out += hm_gotos(bank, begin, end) if chain else find_all(bank, pattern, begin, end)
    return out


def patch_leader(rom, name, map_id, badge, item, item_name, flag, mode):
    assert flag_safety.is_free(rom, flag), ('flag not free', hex(flag))
    e = open_map(rom, map_id)
    actors = {struct.unpack_from('<H', r, 10)[0] for r in e.groups[1]}
    bank = bytes(e.bank)
    ranges = live_ranges(bank, badge, actors)
    chain = mode == 'chain'
    if chain:
        sites = sites_in(bank, ranges, chain=True)
        assert sites and len({t for _, t in sites}) == 1, (name, sites)
        helpers = 1
    else:
        assert sites_in(bank, ranges, TAIL), (name, 'no native tail')
        helpers = 1 + (1 if sites_in(bank, ranges, STD_TAIL) else 0)
    m_line, m_got, m_full = e.message(LINE), e.message('{PLAYER} received %s!' % item_name), e.message(FULL)
    sizes = [len(helper(0, badge, item, flag, m_line, m_got, m_full, WAIT_CLOSE, chain=0 if chain else None))]
    if helpers == 2:
        sizes.append(len(helper(0, badge, item, flag, m_line, m_got, m_full, STD_PREFIX)))
    n_start = len(start_sites(bank, ranges, badge)) if not chain else 0
    sizes += [len(start_helper(0, badge, item, flag, m_line, m_got, m_full, 0))] * n_start
    ids, addrs, _ = install(e, sizes)                            # install() may move script offsets: every site below is found AFTER it
    bank = bytearray(e.bank)
    ranges = live_ranges(bytes(bank), badge, actors)
    report = dict(map=map_id, helper=ids, item=item, flag=hex(flag), mode=mode, scripts=[hex(b) for b, _ in ranges])
    if chain:
        sites = sites_in(bytes(bank), ranges, chain=True)
        assert sites, (name, 'HM hook sites vanished after install')
        target = sites[0][1]
        assert len({t for _, t in sites}) == 1
        code = helper(addrs[0], badge, item, flag, m_line, m_got, m_full, WAIT_CLOSE, chain=target + 4)
        assert len(code) == sizes[0]
        bank[addrs[0]:addrs[0] + sizes[0]] = code
        for p, _ in sites:
            struct.pack_into('<i', bank, p + 2, addrs[0] - (p + 6))
        report['sites'] = [p for p, _ in sites]
        report['hm_helper'] = target
    else:
        tails = sites_in(bytes(bank), ranges, TAIL)
        stds = sites_in(bytes(bank), ranges, STD_TAIL)
        code = helper(addrs[0], badge, item, flag, m_line, m_got, m_full, WAIT_CLOSE)
        assert len(code) == sizes[0]
        bank[addrs[0]:addrs[0] + sizes[0]] = code
        for p in tails:
            bank[p:p + 8] = struct.pack('<Hi', 22, addrs[0] - (p + 6)) + b'\0\0'
        report['tails'] = tails
        if helpers == 2:
            code2 = helper(addrs[1], badge, item, flag, m_line, m_got, m_full, STD_PREFIX)
            assert len(code2) == sizes[1]
            bank[addrs[1]:addrs[1] + sizes[1]] = code2
            for p in stds:
                bank[p:p + 6] = struct.pack('<Hi', 22, addrs[1] - (p + 6))
            report['std_tails'] = stds
        firsts = start_sites(bytes(bank), ranges, badge)
        assert len(firsts) == n_start
        for k, p in enumerate(firsts):
            at = addrs[helpers + k]
            code3 = start_helper(at, badge, item, flag, m_line, m_got, m_full, p + 6)
            assert len(code3) == sizes[helpers + k]
            bank[at:at + len(code3)] = code3
            bank[p:p + 6] = struct.pack('<Hi', 22, at - (p + 6))
        report['start_sites'] = firsts
    e.bank = bytes(bank)
    e.save()
    return report


def patch(rom):
    return {g[0]: patch_leader(rom, *g) for g in GIFTS}


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
