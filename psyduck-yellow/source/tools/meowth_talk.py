"""PROTOTYPE 0330/0331 (owner 2026-11-16: "Can we get to work on the Meowth-hosted Pokemon Talk radio shows?"; plan items 128, 130k, 132): MEOWTH HOSTS POKEMON TALK after the second Hall of Fame (HOFN var 0x413E >= 2).
How the show works (pret src/application/pokegear/radio/shows/pokemon_talk.c, checked against this ROM's overlay 101): text bank 414 (33 rows) holds everything: 0 title, 1 host, 2 intro, 3 outro, 4 per-segment line (species tag + place tag), 5 per-segment text
(two buffered phrases: slot 2 = row 6 + a, slot 3 = row 19 + b, a and b in 0..12), 32 swarm news. Five segments per broadcast. Show data = [radio struct + 0x1c]: segment i has (landmark, species) halfwords at +0x10 + 4i and (a, b) at +0x24 + 4i.
BUFFERED PHRASES CANNOT CONTAIN TAGS (BufferString copies the raw text), so rows 6-18 are the Pokemon's point (a generic list) and rows 19-31 Meowth's reaction (13 x 13 combinations); row 5 is "{S2}\\n{S3}".
THREE hooks (all only act when HOFN >= 2; before that nothing changes):
 1. RadioShow_PokemonTalk_Init 0x021F6F1A (`ldr r2,=414; ldr r3,[r4]`, 4 bytes) -> `bl stub1`: the stub reads HOFN (r4+4 = SaveData*, ARM9 0x020503D0 = SavVarsFlags_Get, 0x020504A4 = address of persistent variable), and returns r2 = one of THREE new banks (a new file each appended to text NARC a/0/2/7, differing only in the opener row 2, so each broadcast opens with a random opener) or 414; it also stores 'enabled' in a word of the stub region.
 2. The end of Init, 0x021F6FB8 (`blt loop; pop {r3-r7,pc}`, 4 bytes) -> `bl stub2`: while the loop counter is below 5 it jumps back into the loop; at the end, if enabled, with chance N/(2N) one random segment becomes a SPECIAL segment: its species is the special's species and its (a, b) are 27 + 2k and 15 + 2k, i.e. the rows 33 + 2k (quote) and 34 + 2k (Meowth's reaction) that only the new banks have.
Text fit: the radio box is about 36 characters wide (the original rows are at most 35); species names are up to 12 characters, place names about 16.
ALL THE LINES BELOW ARE PLACEHOLDERS (Claude's draft) except the owner's: the Psyduck opener (the first OPENERS entry), the outro, and the Alcremie segment. Edit and rebuild.
Usage (from yellow-heartgold, PYTHONPATH=tools): meowth_talk.py <in.nds> <out.nds>"""
import json
import struct
import sys
from pathlib import Path
import ndspy.code
import ndspy.narc
import ndspy.rom
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
from prototype import decode_messages, encode_messages

BANK = 414
HOFN = 0x413E
SITE1, SITE2 = 0x021F6F1A, 0x021F6FB8
LOOP = 0x021F6F92
STUB = 0x023DF8A0
ROOM_END = 0x023DF944                                          # live code starts here (see mega_trainer_bag.py: the free tail of the dead Mega-table copy)
GLOBAL = ROOM_END - 4                                          # word 'enabled' (written by stub1, read by stub2)
SAVE_VARSFLAGS, VAR_ADDRESS = 0x020503D0, 0x020504A4
LCRANDOM, DIVMOD = 0x0201FD44, 0x020F2998                      # r0 = random; (r0 / r1): quotient r0, remainder r1
TAG = {'SPECIES': [0xFFFE, 0x100, 2, 1, 0], 'PLACE': [0xFFFE, 0x104, 2, 0, 0], 'S2': [0xFFFE, 0x11C, 2, 2, 0], 'S3': [0xFFFE, 0x11C, 2, 3, 0]}
ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)

LINES = {                                                     # shared rows (no speaker labels: the header says "With Meowth", the owner's script has none)
    0: "Pokémon Talk",
    1: "With Meowth, that's right!",
    3: "We'll talk about this and more on\ntonight's Pokémon Talk!",
    4: "This {SPECIES} just brought up\nan interesting point.",
    5: "{S2}\n{S3}",
    32: "Breaking news, folks! A bunch of\n{SPECIES} are making a scene at\n{PLACE}!\nIf you want {SPECIES},\nhurry over to {PLACE}!\nDat's the news!",
}
OPENERS = [                                                   # row 2, one per bank variant, chosen at random each broadcast (the first is the owner's)
    "Folks? You won't believe what\nthis Psyduck just told me.\nWelcome to Pokémon Talk! I'm your\nhost, Meowth. That's right!",
    "Good evening, folks! Meowth here,\nand boy, do I have a show for you.\nWelcome to Pokémon Talk,\nthat's right!",
    "Hey, hey, hey! It's Meowth, your\nfavorite talking cat! On Pokémon\nTalk the Pokémon do the talking.\nI just translate!",
]
SPECIALS = [                                                  # (species id in THIS rom, quote, Meowth's reaction); rows 33 + 2k and 34 + 2k; 'a few' (owner 2026-11-16); only Alcremie is the owner's
    (919, "Humans make CAKE using its CREAM.\nYou know that's, like, their sweat\nand/or spit, right?", "Gross."),                          # Alcremie
    (79, "Slowpoke says its tail is a\ndelicacy. Humans pay good money\nto eat it.", "...Okay, now I'm hungry."),                       # Slowpoke
    (143, "Snorlax says it isn't lazy.\nIt's saving energy for something\nreally big.", "Dat's what I tell my boss."),                      # Snorlax
    (129, "Magikarp says it's secretly the\nstrongest Pokémon. It's just\nwaiting for its moment.", "Don't we all, buddy."),            # Magikarp
]
SPECIAL_ROW = 33
TRANSLATIONS = [                                              # rows 6-18: the Pokemon's point
    "It says it's always hungry.",
    "It wants a raise.",
    "It says the food stinks.",
    "It says it was here first.",
    "It swears it saw a ghost.",
    "It demands to see a manager.",
    "It says Trainers are too loud.",
    "It wants a better Trainer.",
    "It says the weather's awful.",
    "It's asking for directions.",
    "It claims it's the boss here.",
    "It says it didn't do it.",
    "It's complaining. Again.",
]
REACTIONS = [                                                 # rows 19-31: Meowth's reaction (at most 34 characters)
    "Dat's the dumbest thing I heard.",
    "Meowth knows how it feels.",
    "Tell me about it, buddy.",
    "Wait, dat actually makes sense!",
    "Nobody ever listens to me, either.",
    "Dat's a lot of syllables for that.",
    "I need an aspirin.",
    "Dat's what I've been saying!",
    "Somebody write dat down.",
    "Meowth, dat's right!",
    "...Okay, I did NOT see dat coming.",
    "I'd pay good money for dat.",
    "Typical. Just typical.",
]


def encode_row(text, mapping):
    """'a {SPECIES} b\\nc' -> code list (letters from text-map.json, newline 0xE000, tags as in the original rows), terminated by 0xFFFF."""
    out, i = [], 0
    while i < len(text):
        if text[i] == '{':
            j = text.index('}', i)
            out.extend(TAG[text[i + 1:j]])
            i = j + 1
        elif text[i] == '\n':
            out.append(0xE000)
            i += 1
        elif text[i] == "'":
            out.append(0x1B3)
            i += 1
        else:
            out.append(mapping[text[i]])
            i += 1
    return out + [0xFFFF]


def shared_rows():
    rows = dict(LINES)
    for k, t in enumerate(TRANSLATIONS):
        rows[6 + k] = t
    for k, t in enumerate(REACTIONS):
        rows[19 + k] = t
    for k, (_, quote, reaction) in enumerate(SPECIALS):
        rows[SPECIAL_ROW + 2 * k] = quote
        rows[SPECIAL_ROW + 2 * k + 1] = reaction
    return rows


def width_report():
    """Longest line of every row (and opener), with species 12 / place 16 characters substituted for their tags."""
    texts = dict(shared_rows())
    for n, t in enumerate(OPENERS):
        texts[f'2.{n}'] = t
    return {n: max(len(line.replace('{SPECIES}', 'X' * 12).replace('{PLACE}', 'X' * 16).replace('{S2}', 'X' * 34).replace('{S3}', 'X' * 34)) for line in text.split('\n')) for n, text in texts.items()}


def assemble(src, at):
    data, _ = ks.asm(src, at)
    return bytes(data)


def build_stubs(first_bank):
    nv, n = len(OPENERS), len(SPECIALS)
    src1 = f'''
push {{lr}}
ldr r0,[r4,#4]
bl {SAVE_VARSFLAGS:#x}
ldr r1,lit_var
bl {VAR_ADDRESS:#x}
ldrh r0,[r0]
cmp r0,#2
blo off
bl {LCRANDOM:#x}
movs r1,#{nv}
blx {DIVMOD:#x}
ldr r2,lit_new
adds r2,r2,r1
movs r1,#1
b done
off:
ldr r2,lit_old
movs r1,#0
done:
ldr r0,lit_g
str r1,[r0]
ldr r3,[r4]
pop {{pc}}
.align 2
lit_var: .word {HOFN}
lit_old: .word {BANK}
lit_new: .word {first_bank}
lit_g: .word {GLOBAL}
'''
    code1 = assemble(src1, STUB)
    at2 = STUB + len(code1)
    assert at2 % 4 == 0
    # stub2: the table of special species follows the code (halfwords)
    probe = assemble(stub2_src(0, n), at2)
    table_at = at2 + len(probe)
    table_at += table_at % 4
    code2 = assemble(stub2_src(table_at, n), at2)
    code2 += bytes(table_at - at2 - len(code2))
    assert len(code2) == table_at - at2, (len(code2), table_at - at2)
    table = b''.join(struct.pack('<H', sp) for sp, _, _ in SPECIALS)
    return code1, at2, code2 + table


def stub2_src(table_at, n):
    return f'''
cmp r0,#5
bge fin
ldr r1,lit_back
bx r1
fin:
ldr r0,lit_g
ldr r0,[r0]
cmp r0,#0
beq out
bl {LCRANDOM:#x}
movs r1,#{2 * n}
blx {DIVMOD:#x}
cmp r1,#{n}
bhs out
movs r6,r1
bl {LCRANDOM:#x}
movs r1,#5
blx {DIVMOD:#x}
lsls r1,r1,#2
subs r5,#20
adds r5,r5,r1
lsls r0,r6,#1
ldr r2,lit_tab
ldrh r1,[r2,r0]
strh r1,[r5,#0x12]
adds r0,#{SPECIAL_ROW + 1 - 19}
strh r0,[r5,#0x26]
adds r0,#{(SPECIAL_ROW - 6) - (SPECIAL_ROW + 1 - 19)}
strh r0,[r5,#0x24]
out:
pop {{r3,r4,r5,r6,r7,pc}}
.align 2
lit_back: .word {LOOP | 1}
lit_g: .word {GLOBAL}
lit_tab: .word {table_at}
'''


def thumb_bl(src, dst):
    off = dst - (src + 4)
    assert -(1 << 22) <= off < (1 << 22) and off % 2 == 0
    return struct.pack('<2H', 0xF000 | ((off >> 12) & 0x7FF), 0xF800 | ((off >> 1) & 0x7FF))


def patch(rom):
    mapping = json.load(open(Path(__file__).resolve().parent / 'text-map.json'))
    texts_id = rom.filenames.idOf('a/0/2/7')
    texts = ndspy.narc.NARC(rom.files[texts_id])
    key, rows = decode_messages(texts.files[BANK])
    assert len(rows) == 33, len(rows)
    first_bank = len(texts.files)
    shared = shared_rows()
    for opener in OPENERS:
        new_rows = list(rows) + [[0xFFFF]] * (SPECIAL_ROW + 2 * len(SPECIALS) - len(rows))
        for n, text in shared.items():
            new_rows[n] = encode_row(text, mapping)
        new_rows[2] = encode_row(opener, mapping)
        texts.files.append(encode_messages(key, new_rows))
    rom.files[texts_id] = texts.save()
    ovs = rom.loadArm9Overlays()
    radio, perm = ovs[101], ovs[129]
    for ov in (radio, perm):
        ov.data = bytearray(ov.data)
    # hook 1: bank choice
    at1 = SITE1 - radio.ramAddress
    before = bytes(radio.data[at1:at1 + 4])
    assert struct.unpack_from('<H', before, 0)[0] >> 11 == 0b01001 and before[2:] == bytes.fromhex('2368'), before.hex()      # ldr r2,[pc,#imm]; ldr r3,[r4]
    assert struct.unpack_from('<I', radio.data, ((SITE1 + 4) & ~3) + (before[0] * 4) - radio.ramAddress)[0] == BANK, 'the literal is not 414'
    # hook 2: end of Init
    at2 = SITE2 - radio.ramAddress
    assert bytes(radio.data[at2:at2 + 4]) == bytes.fromhex('ebdbf8bd'), bytes(radio.data[at2:at2 + 4]).hex()                 # blt loop; pop {r3-r7,pc}
    code1, stub2_at, code2 = build_stubs(first_bank)
    total = len(code1) + len(code2)
    room = GLOBAL - STUB
    assert total <= room, (total, room)
    p = STUB - perm.ramAddress
    assert bytes(perm.data[p:p + ROOM_END - STUB]) == bytes(ROOM_END - STUB), 'the stub room is not free'
    perm.data[p:p + len(code1)] = code1
    perm.data[p + len(code1):p + total] = code2
    radio.data[at1:at1 + 4] = thumb_bl(SITE1, STUB)
    radio.data[at2:at2 + 4] = thumb_bl(SITE2, stub2_at)
    for ov in (radio, perm):
        rom.files[ov.fileID] = ov.save(compress=False)
    rom.arm9OverlayTable = ndspy.code.saveOverlayTable(ovs)
    return dict(first_bank=first_bank, banks=len(OPENERS), stub_bytes=total, room=room, widest_line=max(width_report().values()))


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
