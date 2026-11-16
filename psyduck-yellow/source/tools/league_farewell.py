"""PROTOTYPE 0319 (owner 2026-11-19, plans 129 / 130k-130q): the TEAM ROCKET FAREWELL at the Indigo Plateau lobby (native map 300). Owner verdict on 0318: loved it; changes in 0319:
 - the PLAYER NEVER SPEAKS: "May I?" simply goes on to the next text (the character reacts to the suggestion without any line from the player);
 - MEOWTH stands with Jesse and James with the new upright Meowth from the owner's sprite sheet by xxalexsmashxx (tools/meowth_art.py; 0327 briefly used the stock sprite 1008);
 - they WALK OUT of the front door one by one: each stops beside the player (the player first steps one tile aside), says a short goodbye that fits the character, then walks into the door and is gone.
Owner's placement: Jesse, James and Meowth stand INSIDE the lobby, on the bottom floor, in the centre of the carpet (the upward path) when the player walks in through the front door, and the scene STARTS AS SOON AS THE PLAYER ENTERS.
When: all 16 badges (MODE 0x413D = 1, set by the lobby's own map-load script) and exactly one league won (HOFN 0x413E = 1), i.e. after badge 16 and before the second Hall of Fame; once only.
The scene (every line is a PLACEHOLDER in the three characters' voices; the owner decides):
 1. Jesse and James challenge the player ("Prepare for trouble..."), then "Just kidding!" (no battle);
 2. they explain why they quit (bored, the boss never returned, they never wanted to take over, they will not answer to the new leadership);
 3. one by one they must choose a new path (Jesse, James, Meowth). Each time the player gets a two-entry menu: "May I?" (the suggestion is made without a word on screen: Pokeathlon coach / Professor Elm's aide / radio host in Goldenrod)
    or "Don't interrupt" (the character works it out alone; the same career in the end);
 4. the player steps aside, then Jesse, James and Meowth each walk to the tile beside the player, say goodbye, and walk out through the door.
Technical: persistent flags are exhausted, so the hide flag is the defeat flag of unused filler trainer 1055 (see flag_safety.py): HIDE (set = the three actors are hidden; the lobby's map-load script sets it unless the scene is due)
and the variable state 2 = the scene played (no second flag: engine flags hide in the filler-trainer flag range, see flag_safety.py). The scene is a FRAME ROW (variable 0x411A == 1 -> the scene; the same mechanism that fired HeartGold's Oak scene on arrival at Olivine, so it starts the moment the player is placed in the room, no step needed): the lobby's map-load script sets 0x411A = 1 when the scene is due,
the scene resets it first and re-checks MODE and HOFN. The map-load script runs before the map's actors are created (tested), so HIDE alone shows or hides them; the scene only removes them at the end.
Geometry (probed in the emulator): the player arrives at (11, 24) facing the carpet; the row z = 24 is open from x = 8 to 15; the door is the tile (11, 25) below the arrival tile.
Usage (from yellow-heartgold, PYTHONPATH=tools): league_farewell.py <in.nds> <out.nds>"""
import struct
import sys
import textwrap
import ndspy.rom
import flag_safety
import meowth_art
import jesse_james as jj
import tower_scenes as ts
from johto_step1b import script_ranges, add_frame_row
from johto_step4 import hook
from map_edit import MapEdit
from opening import Script, actor, end
from silph_jj import assert_flag_unused

MAP = 300
MODE, HOFN = 0x413D, 0x413E
FRAME_VAR = 0x411A                                    # HeartGold's Oak-scene variable (read by nothing since aqua_gate_oak.py): the map-load script sets it to 1 when the scene is due, the frame row runs the scene
HIDE = 0x550 + 1055                                    # defeat flag of filler trainer 1055 = 0x96F (flag_safety.RESERVED; 0x971 / 0x972 are ENGINE flags: 0x971 switched the field menu to the Safari layout)
DONE = 2                                               # FRAME_VAR: 0 idle, 1 scene due (frame row), 2 scene played
JESSE_AT, JAMES_AT, MEOWTH_AT = (10, 20), (12, 20), (11, 19)   # centre of the carpet, bottom floor (the player arrives at (11, 24))
FACE_UP, FACE_DOWN, FACE_LEFT, FACE_RIGHT = 0, 1, 2, 3
WALK_UP, WALK_DOWN, WALK_LEFT, WALK_RIGHT = 12, 13, 14, 15
ONLOAD_SITE = 0x2E                                    # script 6 (map load), after the first 8 bytes the Johto-league hook already replaced: SetFlag 0x20D, SetFlag 0x20E (8 bytes, re-emitted)
LEGACY_ENGINE_FLAGS = (0x971, 0x972)                  # set by the 0319 build's scenes on saves already played: ENGINE flags (0x971 = Safari / Bug-Contest menu layout); the lobby's map-load script clears them (nothing legitimate sets them at the Indigo lobby)
MEOWTH_SPRITE = meowth_art.SPRITE                      # the owner's new Meowth sheet (xxalexsmashxx) on the unused person sprite 132 (tools/meowth_art.py), owner 2026-11-16 'option 2': Farewell AND studio
FILLER = struct.pack('<BB3H4H', 128, 0, 2, 129, 0, 33, 0, 0, 0)

# --- the conversation (placeholders) -------------------------------------------------------------------------------------------------------------------------
SCENE = dict(
    challenge=[
        "JESSE: Prepare for trouble, twerp! This is the end of the road! We challenge you to a battle!",
        "JAMES: And make it double! The ROCKET trio, here to fight you one last time!",
        "MEOWTH: Meowth, that's right! Don't keep us waiting!",
        "JESSE: ... ... ...Just kidding!",
        "JAMES: We didn't come here to fight. We came to say goodbye.",
        "MEOWTH: Dat's right. Hear us out, kid.",
    ],
    why=[
        "JESSE: Face it. TEAM ROCKET isn't what it used to be.",
        "JAMES: The BOSS never came back. Not a call. Not a letter.",
        "JESSE: We never wanted to run the place anyway! We wanted the glory, not the paperwork!",
        "JAMES: And whoever is in charge now? We'd rather not answer to them.",
        "MEOWTH: Meowth's been saying so for years. Did anyone listen? Nope.",
        "JESSE: ...Fine. The cat had a point.",
        "JESSE: So we're done. We're moving on with our lives.",
        "JAMES: The trouble is, none of us knows where to go from here.",
    ],
)
MENU = ("May I?", "Don't interrupt")
PATHS = {
    'jesse': dict(
        ask=["JESSE: Me? I'm talented, beautiful and better than everyone. But at what, exactly?"],
        may=["JESSE: Hmm? The twerp wants to say something? Fine. Go on.",
             "JESSE: ...You think I should COACH? At the POKéATHLON DOME?!",
             "JESSE: You expect ME to stand there watching OTHER people win?!",
             "JAMES: Jesse, you did push our POKéMON harder than anyone.",
             "JESSE: ...I DID practically make them champions."],
        dont=["JESSE: ...Why is everyone staring at me?! I'm thinking!",
              "JESSE: What do I love? Costumes. Contests. Telling POKéMON exactly how to win...",
              "JESSE: ...Wait. That last one is a job, isn't it?",
              "JAMES: She got there all by herself."],
        end=["JESSE: That's it! I'll coach at the POKéATHLON DOME!",
             "JESSE: I'll turn ordinary POKéMON into champions! And they'll thank ME for it!"]),
    'james': dict(
        ask=["JAMES: I suppose I should decide, too. I only ever really cared about one thing: POKéMON.",
             "JAMES: But I'm not sure that counts as a career..."],
        may=["JAMES: You have an idea?",
             "JAMES: PROFESSOR ELM could use an AIDE...? Someone like me?",
             "JAMES: An AIDE at ELM's lab...! Oh. Oh, I would like that very much.",
             "JESSE: He did spend years fussing over his POKéMON. About time it had a use."],
        dont=["JAMES: Hmm... what did I always do while you two were arguing? I looked after the POKéMON.",
              "JAMES: I fed them, studied them, worried about them... PROFESSOR ELM must need someone like that.",
              "JESSE: Well, look at that. He did it all by himself."],
        end=["JAMES: I'll ask PROFESSOR ELM if I can be his AIDE!",
             "JAMES: A proper job! A proper lab coat! I'll need a whole new look."]),
    'meowth': dict(
        ask=["MEOWTH: And what about Meowth? Nobody ever asks the cat.",
             "MEOWTH: Meowth talks. Meowth's got opinions. Meowth understands every POKéMON out there, too.",
             "MEOWTH: But who ever listens?"],
        may=["MEOWTH: ...Huh? You're listening to the cat? Go ahead, kid.",
             "MEOWTH: A radio show?! In GOLDENROD? Meowth, translating for POKéMON, with a microphone and a captive audience?!",
             "MEOWTH: ...Dat's PURRFECT!"],
        dont=["MEOWTH: Hmm... if only there were a way to make everybody listen at once...",
              "MEOWTH: Hey. GOLDENROD has a RADIO TOWER. And radios have... microphones!"],
        end=["MEOWTH: Meowth's gonna be on the radio! Meowth's got a show to plan!"]),
}
GOODBYE = {                                            # each stops beside the player, then walks out of the door
    'jesse': ["JESSE: Don't get cocky, twerp. Next time we meet, I'll be the best coach in all of Johto.",
              "JESSE: ...And... thanks. Don't you DARE tell anyone I said that.",
              "JESSE: Now then. TEAM ROCKET is blasting off...!"],
    'james': ["JAMES: Thank you. Truly. Take good care of your POKéMON. They're lucky to have you.",
              "JAMES: I'll send you a rose, for old times' sake. ...Oh! And I'll be on my way.",
              "JAMES: ...blasting off on our own two feet this time."],
    'meowth': ["MEOWTH: Come visit, kid. 4F of the RADIO TOWER in GOLDENROD. Meowth will be there.",
               "MEOWTH: ...And hey. Keep the cat's secrets, huh? Dat's right.",
               "MEOWTH: No catapult! Meowth, that's right!"],
}
LEFT = "They left the POKéMON LEAGUE together, heading for a new future."
STAND = "JESSE: ...Just kidding!"
WALK_TO_PLAYER = {'jesse': [(WALK_RIGHT, 1), (WALK_DOWN, 4)], 'james': [(WALK_LEFT, 1), (WALK_DOWN, 4)], 'meowth': [(WALK_DOWN, 5)]}   # ends on (11, 24), beside the player at (12, 24)


def page(text, width=30):
    """The text box shows two lines of about 30 characters; opening.encode_text wraps every \\r paragraph at 30 characters, so the author's text is reflowed (author \\r = a space) into boxes of two wrapped lines.
    The wrap width is lowered (30 down to 22) until the last box is full too (no one-word box)."""
    plain = ' '.join(text.split('\r'))
    for w in range(width, 21, -1):
        rows = textwrap.wrap(plain, width=w, break_long_words=False, break_on_hyphens=False)
        if len(rows) % 2 == 0 or len(rows) <= 2:
            break
    return '\r'.join(' '.join(rows[i:i + 2]) for i in range(0, len(rows), 2))


def pick_free(rom):
    """Both flags must be unreferenced by any script or actor and both trainers must be untouched filler records."""
    book = ts.TrainerBook(rom)
    for flag in (HIDE,):
        assert flag_safety.is_free(rom, flag) and flag in flag_safety.RESERVED, hex(flag)
        tid = flag - 0x550
        assert book.parties.files[tid] == FILLER and not any(b'\xd5\x00' + struct.pack('<H', tid) in raw for raw in book.scripts.files), tid


def build_scene(e, objs):
    m = lambda line: e.message(page(line))
    rows = lambda lines: [m(line) for line in lines]
    menu = [e.message(MENU[0]), e.message(MENU[1])]
    s = Script().emit(41, FRAME_VAR, 0)                     # a frame-row script must reset its own variable first
    s.compare(MODE, 1).jump('done', 5)
    s.compare(HOFN, 1).jump('done', 5)
    s.emit(96)                                              # LockAll
    s.movement(255, 'face_up').emit(95)
    ts.music(s, 1112)
    for i in rows(SCENE['challenge']):
        s.msg(i)
    for i in rows(SCENE['why']):
        s.msg(i)
    for who, data in PATHS.items():
        for i in rows(data['ask']):
            s.msg(i)
        s.emit(746).emit(750)
        s.data.extend(bytes((1, 1, 0, 1)) + struct.pack('<H', 0x800C))        # MenuInit x, y, 0, 1 (B = the last entry), result var
        s.emit(751, menu[0], 255, 0).emit(751, menu[1], 255, 1).emit(752).emit(747)
        s.compare(0x800C, 0).jump(f'{who}_may', 1)
        for i in rows(data['dont']):
            s.msg(i)
        s.jump(f'{who}_end')
        s.label(f'{who}_may')
        for i in rows(data['may']):
            s.msg(i)
        s.label(f'{who}_end')
        for i in rows(data['end']):
            s.msg(i)
    s.movement(255, 'player_aside').emit(95)                # one tile right: the door column is free
    s.movement(255, 'player_face').emit(95)
    for who in ('jesse', 'james', 'meowth'):
        s.movement(objs[who], f'{who}_to_player').emit(95)
        s.movement(objs[who], 'face_front' if who == 'meowth' else 'face_player').emit(95)      # the stock Meowth sprite looks like a lying cat in profile: he faces the viewer (upright) while he talks
        for i in rows(GOODBYE[who]):
            s.msg(i)
        s.movement(objs[who], 'out_door').emit(95)
        s.emit(101, objs[who])
    s.emit(41, FRAME_VAR, DONE).emit(30, HIDE)
    s.emit(81, 0).emit(82)
    s.msg(m(LEFT))
    end(s)
    s.label('done').emit(2)
    s.moves('face_up', [(FACE_UP, 1)])
    s.moves('player_aside', [(WALK_RIGHT, 1)])
    s.moves('player_face', [(FACE_LEFT, 1)])
    s.moves('face_player', [(FACE_RIGHT, 1)])
    s.moves('face_front', [(FACE_DOWN, 1)])
    s.moves('out_door', [(WALK_DOWN, 1)])
    for who, steps in WALK_TO_PLAYER.items():
        s.moves(f'{who}_to_player', steps)
    return s


def patch(rom):
    pick_free(rom)
    meowth_sprite = meowth_art.install(rom)
    e = MapEdit(rom, MAP)
    bank = bytearray(e.bank)
    starts, _ = script_ranges(bank)
    assert starts[5] == 0x26 and bytes(bank[0x26:0x28]) == b'\x16\x00', 'the lobby map-load script is not the expected one'
    assert bytes(bank[ONLOAD_SITE:ONLOAD_SITE + 8]) == bytes.fromhex('1e000d021e000e02'), bytes(bank[ONLOAD_SITE:ONLOAD_SITE + 8]).hex()

    def due(s):
        s.emit(30, 0x20D).emit(30, 0x20E)                   # the two commands the hook replaced
        for flag in LEGACY_ENGINE_FLAGS:
            s.emit(31, flag)
        s.compare(FRAME_VAR, DONE).jump('hide', 1)
        s.compare(MODE, 1).jump('hide', 5)
        s.compare(HOFN, 1).jump('hide', 5)
        s.emit(31, HIDE).emit(41, FRAME_VAR, 1).jump('exit_back')
        s.label('hide').emit(30, HIDE).jump('exit_back')
    hook(bank, ONLOAD_SITE, 8, due, {'back': ONLOAD_SITE + 8})
    e.bank = bytes(bank)
    top = max(struct.unpack_from('<H', a, 0)[0] for a in e.groups[1])
    objs = {'jesse': top + 1, 'james': top + 2, 'meowth': top + 3}
    entry = e.script(lambda add: build_scene(e, objs).finish())
    stand = e.script(lambda add: Script().emit(96).emit(104).msg(e.message(STAND)).emit(97).emit(2).finish())
    e.groups[1].append(actor(objs['jesse'], jj.SPRITE_JESSE, stand, *JESSE_AT, HIDE, FACE_DOWN))
    e.groups[1].append(actor(objs['james'], jj.SPRITE_JAMES, stand, *JAMES_AT, HIDE, FACE_DOWN))
    e.groups[1].append(actor(objs['meowth'], meowth_sprite, stand, *MEOWTH_AT, HIDE, FACE_DOWN))
    add_frame_row(e, FRAME_VAR, 1, entry)
    e.save()
    return dict(map=MAP, entry=entry, hide=hex(HIDE), done_value=DONE, actors=objs, meowth_sprite=meowth_sprite, frame_var=hex(FRAME_VAR))


if __name__ == '__main__':
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    print(patch(rom))
    rom.saveToFile(sys.argv[2])
