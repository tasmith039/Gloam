"""
Lit house numbers - concept model.

House numbers that read from the street at night, run by Home Assistant through ESPHome. The digits are monoline (one
even stroke, round ends), drawn from centre lines, so the 12 V WS2811 bullets sit on the centre line and the stroke
stays the same width all the way round.

Layouts (--layout):
  row      a plaque on the wall: the digits side by side, the controller box at its left-hand end.
             --street "BIRCH LANE"   a rule and a street name under the number: cut through the plaque as a stencil
                                     and lit from behind by a strip (--street-style stencil), or raised letters pinned
                                     to its face, unlit (--street-style raised)
             --backlight             a strip round the plaque's back edge, under a lip, washes the wall round it
  column   the digits stacked, the box at the bottom: on the wall, or on a 4x4 post (--mount post). --backlight too.
  loose    no plaque: each digit is a halo channel on studs, its bullets facing the wall. They stand on a bar that
           carries the wiring, with an optional street name in raised letters under it. The box stands apart.

Digits on a plaque (--style):
  face     a hollow white channel with a 1 mm face: the face glows.
  halo     the same channel standing 12 mm off the plaque on posts, with a dark cap: the light spills round it.

Printed (ASA for the house, PLA first to check the fits): the plaque's tiles (cut to fit the bed, keyed together from
the back), digits and caps, end caps, bowtie keys, the controller box and lid; for a street name, its diffusers and
backers or its letters; for loose digits, their channels, the bar and the spacers. Bought: bullets, a 12 V WS2811
strip, a 12 V supply and fuse, screws, glands, a vent, cord. See bom.csv.

    ../../.venv/bin/python house_numbers.py                                   # "2468", 6 in digits, face-lit
    ../../.venv/bin/python house_numbers.py --number 1407 --style halo
    ../../.venv/bin/python house_numbers.py --street "BIRCH LANE" --backlight
    ../../.venv/bin/python house_numbers.py --layout column --mount post
    ../../.venv/bin/python house_numbers.py --layout loose --street "BIRCH LANE"
    ../../.venv/bin/python house_numbers.py --quick                           # checks only
    ../../.venv/bin/python house_numbers.py --gallery                         # every style: viewer, guide, previews

Frames: "sign": X along the plaque (left to right as you face it), Y up, Z out of the wall, the wall at z = 0 and the
sign's bottom-left corner at the origin. "world" (the viewer): Z up, -Y toward the street, the wall's face at y = 0.
"""
import heapq
import json
import math
import os
import sys

import numpy as np
from manifold3d import CrossSection, JoinType, Manifold, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
V1_DIR = os.path.normpath(os.path.join(HERE, "..", "spotlight-v1"))
V2_DIR = os.path.normpath(os.path.join(HERE, "..", "spotlight-v2"))
sys.path[:0] = [V1_DIR, V2_DIR]
import spotlight as v1  # noqa: E402  shapes, the gland, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the control board and its parts
from spotlight import box, poly, revolve, wire  # noqa: E402

SEG = 48


def _arg(name, default, kind=float):
    if name in sys.argv:
        return kind(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the sign
NUMBER = _arg("--number", "2468", str)
STYLE = _arg("--style", "face", str)              # face | halo: the plaque's digits (loose digits are halo)
LAYOUT = _arg("--layout", "row", str)             # row | column | loose
MOUNT = _arg("--mount", "wall", str)              # wall | post (a column on a 4x4 post)
STREET = " ".join(_arg("--street", "", str).upper().split())
STREET_STYLE = _arg("--street-style", "stencil", str)   # stencil (lit) | raised (unlit letters)
BACKLIGHT = "--backlight" in sys.argv             # a strip round the plaque's back edge washes the wall
H = _arg("--height", 152.4)                       # a digit's height, outside: 6 in. Codes usually ask 4 in (102) or more
S = _arg("--stroke", 24.0)                        # the stroke's width, outside
PIX_PITCH = _arg("--pitch", 38.0)                 # bullets along the centre line, about this far apart
LEAD = _arg("--lead", 80.0)                       # the string's lead between bullets (3 in strings are about 75-80 mm)
assert NUMBER.isdigit(), f"--number takes digits only, not {NUMBER!r}"
assert STYLE in ("face", "halo"), "--style is face or halo"
assert LAYOUT in ("row", "column", "loose"), "--layout is row, column or loose"
assert MOUNT in ("wall", "post") and (MOUNT == "wall" or LAYOUT == "column"), "--mount post is for --layout column"
assert STREET_STYLE in ("stencil", "raised"), "--street-style is stencil or raised"
assert not (STREET and LAYOUT == "column"), "a street name goes under a row of digits, not a column"
assert not (BACKLIGHT and LAYOUT == "loose"), "loose digits light the wall themselves: no --backlight"
if LAYOUT == "loose":
    STYLE, STREET_STYLE = "halo", "raised"
LIT_TEXT = bool(STREET) and STREET_STYLE == "stencil"
RAISED_TEXT = bool(STREET) and STREET_STYLE == "raised"
CONFIG = "-".join([LAYOUT] + ([STYLE] if LAYOUT != "loose" else []) + (["post"] if MOUNT == "post" else []) +
                  ([f"street-{STREET_STYLE}"] if STREET else []) + (["backlight"] if BACKLIGHT else []))

# ================================================================= proportions
WIDTH_RATIO = 0.6                                 # a digit's outside width over its height
GAP_RATIO = 0.14                                  # row: the space between two digits over the height
GAP_V = 0.25                                      # column: between two digits, room for a screw on the centre line
LOOSE_GAP = 0.18                                  # loose: between two digits
LIP = 12.0 if BACKLIGHT else 0.0                  # the face overhangs the walls this much: the strip hides under it
MARGIN = max(0.2 * H, 28.0) + 0.7 * LIP           # plaque round the digits: room for the screws and keys
W_C, H_C = WIDTH_RATIO * H - S, H - S             # the centre lines' box
ADVANCE = (WIDTH_RATIO + GAP_RATIO) * H           # row: a digit's cell
N_DIG = len(NUMBER)
PACK_BED, PART_GAP = 250.0, v1.PART_GAP           # the packer's usable bed (the common module's BED) and gap
TMAX = PACK_BED - 2 * PART_GAP - 1.0              # 233: a tile's longest side that still fits a plate

# street name
TEXT_H = 0.34 * H                                 # cap height, outside: 2 in under 6 in digits
TEXT_S = max(6.0, 0.13 * TEXT_H)
TEXT_HC = TEXT_H - TEXT_S                         # the centre lines' height
TEXT_GAP = 0.16 * TEXT_H                          # between two letters' outlines
SPACE_W = 0.42 * TEXT_H
RULE_T = 1.25 * TEXT_S                            # the rule between the number and the street
G_TEXT = 0.12 * H                                 # the text's top to the rule
G_RULE = 0.16 * H                                 # the rule to the digits
TEXT_PAD = 0.1 * H                                # the text's ends to the plaque's
BRIDGE_W = max(1.6, 0.25 * TEXT_S)                # stencil bridges across a letter's counters
RAISE_T, RAISE_T_WALL = 4.0, 6.0                  # raised letters: on the plaque, on the wall
PIN_D, PIN_L, PIN_HOLE_D = 2.8, 5.0, 3.2          # their pins, into holes through the plaque's face
WALL_PIN_D, WALL_PIN_L = 3.0, 10.0                # into holes in the wall, set in adhesive

# light box (stencil street) and strips
DIFF_T, BACKER_T = 1.2, 1.6                       # white diffuser behind the stencil; white backer on the wall
STRIP_W, STRIP_T = 10.0, 3.0                      # 12 V WS2811 strip, 60 LEDs/m, silicone-coated
STRIP_PX = 50.0                                   # an IC every three LEDs: a pixel every 50 mm
W_STRIP_PX = 0.72                                 # 14.4 W/m at full white
STRIP_ZB = 9.0                                    # the backlight strip's centre, off the wall
LB_DIV = 8.0                                      # the light box's divider, under the text

# ================================================================= tiles (sign frame)
TRAY_D = 44.0                                     # wall to the plaque's face: a bullet's 30 mm body and its lead's bend
SKIN_T = 3.0                                      # the plaque's face
TILE_WALL = 2.4
EDGE_C = 1.0                                      # 45 deg chamfer round each tile's face: the seams read as grooves
JB = (16.0, 22.0)                                 # a joint block each side of a key: across the seam, along it
KEY = (10.0, 16.0, 8.0, 20.0, 0.15)               # bowtie key: neck, head, half length, depth into the plaque, clearance
PORT = (28.0, 30.0)                               # cable ports through seam walls: long, out from the wall
WEEP = (6.0, 3.0)
WS_HOLE_D, WS_HEAD_D, WS_BOSS_R = 4.6, 8.6, 6.5   # #8 stainless flat-head screws to the wall, 82 deg head

# ================================================================= digits
DIGIT_WALL = 2.4
FACE_T = 1.0                                      # white ASA or PLA this thin glows; the 2.4 mm sides much less
STEP = 0.4                                        # the face's first layers stepped in: hides the elephant's foot
DD = 32.0                                         # a face-lit digit's depth
FRONT = TRAY_D + DD                               # 76: the digits' and the box's front, wall to face
HALO_GAP = 12.0                                   # a halo digit's back edge off the plaque: the light's way out
CAP_T = 2.0
BOSS_R, BOSS_H, PILOT_D = 3.2, 10.0, 2.4          # screw bosses inside a digit; #4 sheet-metal screws from behind
SKIN_SCREW_D = 3.3
N_BOSS = 3
PIN_R, PIN_HL = 1.4, 2.5                          # the halo cap's pins

# ================================================================= bullets (as the eave lights and V1)
BUL_HOLE_D = v1.PX_HOLE_D                         # 12.0: what a P2S printed right in the fit tests
BUL_BODY_R, BUL_BODY_L = v1.PX_BODY_R, v1.PX_BODY_L        # 5.5, 30
BUL_FLANGE_R, BUL_FLANGE_T = v1.PX_FLANGE_R, v1.PX_FLANGE_T  # 7.25, 1.5
BUL_DOME_R = v1.PX_DOME_R
PANEL_T = v1.PX_PANEL_T                           # 1.5 where the bullet clips
CB_R = v2.MOUNT_CB_R                              # 7.75 counterbore behind each hole for the spring clips
MIN_PIX_D = 2 * CB_R + 3.0                        # bullets no closer than this, centre to centre
TAIL_Z = TRAY_D - BUL_BODY_L                      # 14
CABLE_D = 5.0
BEND_R = 8.0
CABLE_Z = TAIL_Z - BEND_R                         # 6: the leads run here, behind the bullets
LEAD_SLACK = 20.0
BOSS_PIX_CLR = BUL_FLANGE_R + BOSS_R + 0.8        # a boss's centre from a bullet's

# ================================================================= loose digits
L_GAP = 20.0                                      # a loose digit's back edge off the wall: the halo's spread
L_FACE = 3.0
L_CLIP_Z = L_GAP + 7.0                            # 27: the bullets' clip ribs; their domes face the wall
L_CABLE_Z = L_CLIP_Z + BUL_BODY_L + BEND_R        # 65: the leads, behind the face
L_FRONT = L_CABLE_Z + CABLE_D / 2 + 2.5 + L_FACE  # 73
L_BOSS_R, L_BOSS_L = 3.8, 14.0                    # stud bosses under the face, an M3 insert in each
L_BOSS_CLR = BUL_FLANGE_R + L_BOSS_R + 0.8
STUD_R, SPACER_R = 1.5, 3.4                       # M3 stainless threaded rod; a printed spacer over it
STUD_IN = 30.0                                    # into the wall
BAR_H = 26.0                                      # the bar the digits stand on: it carries the wiring
BAR_OVER = 0.1 * H
L_TEXT_GAP = 0.06 * H                             # the bar to the street's letters
BOX_GAP = 60.0                                    # loose: the box beside the bar's left end

# ================================================================= controller box (core frame, then placed)
BOX_CORE_W = 106.0
BOX_R = 8.0                                       # its exterior corners
BOX_BACK, BOX_WALL = 3.0, 3.0
LID_T, LID_PLUG = 4.0, 2.0
RIM_Z = FRONT - LID_T                             # 72
RIM_W = 14.0                                      # the rim's face, in from the outside: the cord inside the screws
LEDGE_T = 9.0                                     # the rim's ledge, then 45 deg down to the wall
GROOVE_W, GROOVE_D = v2.GROOVE_W, v2.GROOVE_D     # 2 mm cord, 25 % squeeze
GROOVE_IN = RIM_W - 3.3                           # the groove's centre, in from the outside
CORD_D = 2.0
INSERT_D, INSERT_DEPTH = v2.INSERT_D, 7.0
INSERT_IN = 5.0
STANDOFF_H, STANDOFF_R = 34.0, 4.0                # J1's plug hangs 20 mm behind the board
BOARD_Z0 = BOX_BACK + STANDOFF_H
BOARD_ROT = 90.0                                  # flats to the sides, so it passes the rim
WAGO = (18.4, 18.6, 8.4)                          # WAGO 221-413 lying flat: 3 ports (about)
WAGO_Y0 = 46.0                                    # their wire entries face down, at this height
WAGO_Z0 = BOX_BACK + 14.0
WAGO_TOP = WAGO_Y0 + WAGO[1] + 3.0
ENTRY_Z = BOX_BACK + 24.0
GLAND_Z = 17.0                                    # the string's gland, off the wall
GLAND_SIDE_Y = 56.0                               # a side gland beside the WAGOs (core frame)
VENT_D, VENT_NUT_AF, VENT_NUT_T = v2.VENT_HOLE_D, v2.VENT_NUT_AF, v2.VENT_NUT_T
BOARD_Y_MIN = WAGO_TOP + 14.0 + 42.7              # its lower corner clear of the WAGOs, with a screw between
END_W0, END_R = 16.0, 8.0

# ================================================================= the house, for the scene
WALL_T = 20.0
POST_W = 89.0                                     # a 4x4
POST_SIGN_Y = 420.0                               # the sign's bottom off the ground, on a post
MOUNT_Z = POST_SIGN_Y if MOUNT == "post" else 0.0  # the sign's bottom, world z


# ================================================================= helpers
def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if ms else Manifold()


def cs_union(cs):
    cs = [c for c in cs if c is not None and not c.is_empty()]
    return CrossSection.batch_boolean(cs, OpType.Add) if cs else CrossSection()


def to_world(m):
    """sign (x, y, z) -> world (x, -z, y + MOUNT_Z)"""
    return m.rotate((90, 0, 0)).translate((0, 0, MOUNT_Z))


def w_pt(p):
    x, y, z = p
    return (x, -z, y + MOUNT_Z)


def rounded_rect(x0, x1, y0, y1, r=0.0, corners=()):
    """A rectangle with the named corners (bl, br, tl, tr) rounded. It's convex, so a hull."""
    pts = []
    e = 0.01
    for cx, cy, name in ((x0, y0, "bl"), (x1, y0, "br"), (x0, y1, "tl"), (x1, y1, "tr")):
        if name in corners and r > 0.05:
            pts.append(CrossSection.circle(r, 40).translate((cx + r if cx == x0 else cx - r, cy + r if cy == y0 else cy - r)))
        else:
            pts.append(CrossSection.square((e, e)).translate((cx - (e if cx == x1 else 0), cy - (e if cy == y1 else 0))))
    return CrossSection.batch_hull(pts)


def _chamfered(cs_fn, z0, z1, c=EDGE_C):
    """A prism from z0 to z1 whose front edge (at z1) has a 45 deg chamfer: cs_fn(inset) gives the (convex) outline."""
    return Manifold.batch_hull([slab(cs_fn(0.0), z0, z1 - c), slab(cs_fn(c), z1 - c, z1)])


def _face_slab(O, z0, z1):
    """A face printed face down: its first STEP of layers stepped in."""
    return slab(O, z0, z1 - STEP) + slab(O.offset(-STEP, JoinType.Round), z1 - STEP, z1)


def face_down(m):
    return m.rotate((0, 180, 0))


# ================================================================= glyphs (centre lines)
def _arc(cu, cv, ru, rv, a0, a1, step=3.0):
    n = max(2, int(abs(a1 - a0) / step) + 1)
    return [(cu + ru * math.cos(math.radians(a)), cv + rv * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


def _glyphs():
    """digit -> [(points in the unit box, closed)]. Strokes run in chain order: the bullets follow them."""
    g = {}
    g["0"] = [(_arc(.5, .5, .5, .5, 180, 540)[:-1], True)]
    g["1"] = [([(.22, .78), (.62, 1.0), (.62, 0.0)], False)]
    g["2"] = [(_arc(.5, .74, .5, .26, 165, -32) + [(0.0, 0.0), (1.0, 0.0)], False)]
    g["3"] = [(_arc(.5, .75, .46, .25, 155, -90) + [(.34, .5)], False), (_arc(.5, .27, .5, .27, 90, -155), False)]
    g["4"] = [([(.72, 0.0), (.72, 1.0), (0.0, .3), (1.0, .3)], False)]
    a = math.radians(140)
    g["5"] = [([(.95, 1.0), (.12, 1.0), (.5 + .5 * math.cos(a), .33 + .33 * math.sin(a))] +
               _arc(.5, .33, .5, .33, 140, -150), False)]
    six = _arc(1.0, .3, 1.0, .7, 100, 180) + _arc(.5, .3, .5, .3, 180, 540)[1:]
    g["6"] = [(six, False)]
    g["9"] = [([(1 - u, 1 - v) for u, v in six], False)]
    g["7"] = [([(0.0, 1.0), (1.0, 1.0), (.32, 0.0)], False)]
    g["8"] = [(_arc(.5, .765, .42, .235, 270, 630)[:-1], True), (_arc(.5, .27, .5, .27, 90, 450)[:-1], True)]
    return g


GLYPHS = _glyphs()


def _letters():
    """character -> (width, [(points, closed)]) for street names: capitals, digits and a little punctuation, in units of
    the centre lines' height. A geometric monoline, like the digits. (The designer page draws from this table.)"""
    L = {}
    L["A"] = (.8, [([(0, 0), (.4, 1), (.8, 0)], False), ([(.14, .35), (.66, .35)], False)])
    L["B"] = (.64, [([(0, 0), (0, 1)], False), ([(0, 1), (.36, 1)] + _arc(.36, .75, .25, .25, 90, -90) + [(0, .5)], False),
                    ([(0, .5), (.39, .5)] + _arc(.39, .25, .25, .25, 90, -90) + [(0, 0)], False)])
    L["C"] = (.76, [(_arc(.42, .5, .42, .5, 45, 315), False)])
    L["D"] = (.74, [([(0, 0), (0, 1), (.3, 1)] + _arc(.3, .5, .44, .5, 90, -90), True)])
    L["E"] = (.6, [([(.6, 1), (0, 1), (0, 0), (.6, 0)], False), ([(0, .5), (.5, .5)], False)])
    L["F"] = (.58, [([(.58, 1), (0, 1), (0, 0)], False), ([(0, .5), (.48, .5)], False)])
    L["G"] = (.84, [(_arc(.42, .5, .42, .5, 40, 360) + [(.5, .5)], False)])
    L["H"] = (.7, [([(0, 0), (0, 1)], False), ([(.7, 0), (.7, 1)], False), ([(0, .5), (.7, .5)], False)])
    L["I"] = (0.0, [([(0, 0), (0, 1)], False)])
    L["J"] = (.5, [([(.5, 1), (.5, .25)] + _arc(.25, .25, .25, .25, 0, -180), False)])
    L["K"] = (.64, [([(0, 0), (0, 1)], False), ([(.64, 1), (0, .36)], False), ([(.21, .57), (.64, 0)], False)])
    L["L"] = (.52, [([(0, 1), (0, 0), (.52, 0)], False)])
    L["M"] = (.84, [([(0, 0), (0, 1), (.42, .3), (.84, 1), (.84, 0)], False)])
    L["N"] = (.7, [([(0, 0), (0, 1), (.7, 0), (.7, 1)], False)])
    L["O"] = (.9, [(_arc(.45, .5, .45, .5, 90, 450)[:-1], True)])
    L["P"] = (.6, [([(0, 0), (0, 1), (.34, 1)] + _arc(.34, .74, .26, .26, 90, -90) + [(0, .48)], False)])
    L["Q"] = (.9, [(_arc(.45, .5, .45, .5, 90, 450)[:-1], True), ([(.55, .28), (.9, 0)], False)])
    L["R"] = (.62, [([(0, 0), (0, 1), (.34, 1)] + _arc(.34, .74, .26, .26, 90, -90) + [(0, .48)], False),
                    ([(.3, .48), (.62, 0)], False)])
    L["S"] = (.62, [(_arc(.31, .75, .31, .25, 15, 270) + _arc(.31, .25, .31, .25, 90, -165)[1:], False)])
    L["T"] = (.7, [([(0, 1), (.7, 1)], False), ([(.35, 1), (.35, 0)], False)])
    L["U"] = (.7, [([(0, 1), (0, .35)] + _arc(.35, .35, .35, .35, 180, 360) + [(.7, 1)], False)])
    L["V"] = (.76, [([(0, 1), (.38, 0), (.76, 1)], False)])
    L["W"] = (1.1, [([(0, 1), (.24, 0), (.55, .72), (.86, 0), (1.1, 1)], False)])
    L["X"] = (.7, [([(0, 0), (.7, 1)], False), ([(0, 1), (.7, 0)], False)])
    L["Y"] = (.74, [([(0, 1), (.37, .48), (.74, 1)], False), ([(.37, .48), (.37, 0)], False)])
    L["Z"] = (.66, [([(0, 1), (.66, 1), (0, 0), (.66, 0)], False)])
    L["-"] = (.34, [([(0, .45), (.34, .45)], False)])
    L["."] = (0.0, [([(0, 0), (0, 0.001)], False)])
    L["'"] = (0.0, [([(0, 1), (0, .78)], False)])
    for d, strk in GLYPHS.items():
        L[d] = (.55, [([(u * .55, v) for u, v in pts], closed) for pts, closed in strk])
    return L


LETTERS = _letters()
assert all(c == " " or c in LETTERS for c in STREET), f"--street takes A-Z, 0-9, space, '.', '-' and \"'\", not {STREET!r}"


# ================================================================= centre lines: bullets, bosses, outlines
def _path(pts, closed):
    p = np.asarray(list(pts) + [pts[0]] if closed else pts, dtype=float)
    cum = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    return p, cum


def _at(p, cum, s):
    i = int(np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(p) - 2))
    seg = cum[i + 1] - cum[i]
    t = 0.0 if seg <= 0 else (s - cum[i]) / seg
    d = p[i + 1] - p[i]
    n = np.linalg.norm(d)
    return p[i] + t * d, (d / n if n > 0 else np.array([1.0, 0.0]))


def place_pixels(strk):
    """Bullets along each stroke, evenly, about PIX_PITCH apart; one too close to an earlier one is dropped.
    (The designer page does the same in JavaScript: keep the two in step.)"""
    out = []
    for pts, closed in strk:
        p, cum = _path(pts, closed)
        L = cum[-1]
        n = max(1, math.floor(L / PIX_PITCH + 0.5))
        for i in range(n):
            q, _ = _at(p, cum, (i + 0.5) * L / n)
            if all(math.dist(q, r) >= MIN_PIX_D for r in out):
                out.append((float(q[0]), float(q[1])))
    return out


def _seg_dist(c, strk):
    best = 1e9
    c = np.asarray(c)
    for pts, closed in strk:
        p, _ = _path(pts, closed)
        a, b = p[:-1], p[1:]
        ab = b - a
        t = np.clip(np.einsum("ij,ij->i", c - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-9), 0, 1)
        best = min(best, float(np.min(np.linalg.norm(a + t[:, None] * ab - c, axis=1))))
    return best


def boss_points(strk, pix, n=N_BOSS, r=BOSS_R, clr=BOSS_PIX_CLR, avoid=()):
    """Bosses inside a stroke, each against a wall and clear of the bullets (and the avoid points), spread as far
    apart as they go."""
    off = S / 2 - DIGIT_WALL - r + 0.6
    cands = []
    for pts, closed in strk:
        p, cum = _path(pts, closed)
        for s in np.arange(3.0, cum[-1] - 3.0, 4.0):
            q, t = _at(p, cum, s)
            nrm = np.array([-t[1], t[0]])
            for sg in (1, -1):
                c = q + sg * off * nrm
                if pix and min(math.dist(c, q2) for q2 in pix) < clr:
                    continue
                if any(math.dist(c, a) < d for a, d in avoid):
                    continue
                if _seg_dist(c, strk) < off - 0.5:          # inside another stroke, not against a wall
                    continue
                cands.append((float(c[0]), float(c[1])))
    if not cands:
        return []
    cen = np.mean(np.asarray(pix), axis=0) if pix else np.mean(np.asarray(cands), axis=0)
    chosen = [max(cands, key=lambda c: math.dist(c, cen))]
    while len(chosen) < n:
        chosen.append(max(cands, key=lambda c: min(math.dist(c, q) for q in chosen)))
    return chosen


def capsules(strk, r):
    circ = CrossSection.circle(r, 40)
    parts = []
    for pts, closed in strk:
        p, _ = _path(pts, closed)
        for a, b in zip(p, p[1:]):
            parts.append(CrossSection.batch_hull([circ.translate(tuple(a)), circ.translate(tuple(b))]))
    return cs_union(parts)


def _samples(strk, step=1.0):
    pts = []
    for p_, closed in strk:
        p, cum = _path(p_, closed)
        for s in np.arange(0.0, cum[-1] + 1e-6, step):
            q, _ = _at(p, cum, s)
            pts.append((float(q[0]), float(q[1])))
        pts.append(tuple(map(float, p[-1])))
    return pts


def far_pair(strk, n=2):
    """n points on the centre lines as far apart as they go: pins for a letter."""
    pts = _samples(strk, 2.0)
    if n == 1 or len(pts) < 2:
        return [pts[len(pts) // 2]]
    cen = np.mean(np.asarray(pts), axis=0)
    a = max(pts, key=lambda q: math.dist(q, cen))
    b = max(pts, key=lambda q: math.dist(q, a))
    return [a, b] if math.dist(a, b) > 8.0 else [a]


def _cs_polys(cs):
    return [np.asarray(p, dtype=float) for p in cs.to_polygons()]


def _area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def stencil(outer):
    """A letter's outline with bridges left across each counter, so the middles of A, B, O... stay in the plaque."""
    bridges = []
    b = outer.bounds()
    for p in _cs_polys(outer):
        if _area(p) < 0:                                    # a hole: the counter
            xc = float(np.mean(p[:, 0]))
            bridges.append(CrossSection.square((BRIDGE_W, b[3] - b[1] + 2)).translate((xc - BRIDGE_W / 2, b[1] - 1)))
    return outer - cs_union(bridges) if bridges else outer


# ================================================================= the street name
def text_width(s):
    w = 0.0
    for ch in s:
        w += SPACE_W if ch == " " else LETTERS[ch][0] * TEXT_HC + TEXT_S + TEXT_GAP
    return max(0.0, w - TEXT_GAP)


class Glyph:
    def __init__(self, ch, x, y):
        """x: the outline's left; y: its bottom."""
        w, strk = LETTERS[ch]
        x0, y0 = x + TEXT_S / 2, y + TEXT_S / 2
        self.ch = ch
        self.strokes = [([(x0 + u * TEXT_HC, y0 + v * TEXT_HC) for u, v in pts], closed) for pts, closed in strk]
        self.outer = capsules(self.strokes, TEXT_S / 2)
        self.x0, self.x1 = x, x + w * TEXT_HC + TEXT_S
        self.cut = stencil(self.outer)
        self.pins = far_pair(self.strokes, 1 if ch in ".'-I" else 2)


def layout_text(xc, y):
    out, x = [], xc - text_width(STREET) / 2
    for ch in STREET:
        if ch == " ":
            x += SPACE_W
            continue
        g = Glyph(ch, x, y)
        out.append(g)
        x = g.x1 + TEXT_GAP
    return out


# ================================================================= layout
class Rect:
    """A tile, the box or an end cap: its outline, which sides face out (l r b t) and which corners are rounded."""
    def __init__(self, x0, x1, y0, y1, ext="", rnd=(), r=0.0, kind="tile", name=""):
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.ext, self.rnd, self.r, self.kind, self.name = set(ext), tuple(rnd), r, kind, name

    def cs(self, inset=0.0):
        return rounded_rect(self.x0 + inset, self.x1 - inset, self.y0 + inset, self.y1 - inset,
                            max(self.r - inset, 0.4), self.rnd)

    def wall_box(self):
        e = self.ext
        return (self.x0 + LIP * ("l" in e), self.x1 - LIP * ("r" in e), self.y0 + LIP * ("b" in e), self.y1 - LIP * ("t" in e))

    def wall_cs(self, inset=0.0):
        x0, x1, y0, y1 = self.wall_box()
        return rounded_rect(x0 + inset, x1 - inset, y0 + inset, y1 - inset, max(self.r - LIP - inset, 0.4), self.rnd)

    def has(self, x, y, m=0.0):
        return self.x0 + m <= x <= self.x1 - m and self.y0 + m <= y <= self.y1 - m

    def bbox3(self, z0=-2.0, z1=FRONT + 2):
        return box(self.x0 - 0.01, self.y0 - 0.01, z0, self.x1 + 0.01, self.y1 + 0.01, z1)

    def size(self):
        return self.x1 - self.x0, self.y1 - self.y0

    def __repr__(self):
        return f"{self.name or self.kind}({self.x0:.0f}..{self.x1:.0f} x {self.y0:.0f}..{self.y1:.0f})"


def _free_cuts(lo, hi, blocked, tmax=TMAX, min_w=60.0):
    """Cut [lo, hi] into as few pieces as it takes, none longer than tmax, cutting only outside the blocked intervals,
    each cut as near as it can be to an even split of what's left."""
    free, cur = [], lo
    for a, b in sorted(blocked):
        if a > cur:
            free.append((cur, a))
        cur = max(cur, b)
    if cur < hi:
        free.append((cur, hi))
    cuts = [lo]
    while hi - cuts[-1] > tmax:
        x0 = cuts[-1]
        n = math.ceil((hi - x0) / tmax)
        target = x0 + (hi - x0) / n
        best = None
        for a, b in free:
            a2, b2 = max(a, x0 + min_w, hi - (n - 1) * tmax), min(b, x0 + tmax)
            if a2 > b2:
                a2, b2 = max(a, x0 + min_w), min(b, x0 + tmax)
                if a2 > b2:
                    continue
            m = min(max(target, a2), b2)
            if best is None or abs(m - target) < abs(best - target):
                best = m
        if best is None:
            raise SystemExit(f"no room to cut the plaque between {x0:.0f} and {x0 + tmax:.0f}: pick smaller digits")
        cuts.append(best)
    cuts.append(hi)
    return cuts


class BoxPlan:
    """Where the controller box goes and how its inside is laid out. The core is the box less its lip; the inside's
    numbers are in the core's frame, its bottom-left corner at (0, 0)."""
    def __init__(self, x0, y0, W, H_, ext, rnd, gland_side):
        self.x0, self.y0, self.W, self.H = x0, y0, W, H_
        self.ext, self.rnd = ext, rnd
        e = set(ext)
        self.cx0 = x0 + LIP * ("l" in e)
        self.cy0 = y0 + LIP * ("b" in e)
        self.cw = W - LIP * ("l" in e) - LIP * ("r" in e)
        self.ch = H_ - LIP * ("b" in e) - LIP * ("t" in e)
        self.gland = (gland_side, None)                     # ("r", y) through the right wall, ("t", x) the top
        self.board_y = max(BOARD_Y_MIN, min(self.ch - BOX_WALL - 52.0, 158.0))
        self.board = (self.cw / 2, self.board_y)
        self.screws = [(self.cw / 2, 26.0), (self.cw / 2, (WAGO_TOP + self.board_y - 42.7) / 2)]
        self.rect = Rect(x0, x0 + W, y0, y0 + H_, ext, rnd, BOX_R + LIP, "box", "Controller box")

    def place(self, m):
        return m.translate((self.cx0, self.cy0, 0))

    def pt(self, x, y):
        return (self.cx0 + x, self.cy0 + y)


# ---- digits, text, plaque extents
Y_SPLIT = None
if LAYOUT == "row":
    BOX_W = BOX_CORE_W + LIP
    END_W = END_W0 + LIP
    DW = N_DIG * ADVANCE
    TW = text_width(STREET) if STREET else 0.0
    CW = max(DW, TW + 2 * TEXT_PAD)
    X_TILES = BOX_W
    X_END = X_TILES + CW
    X_TOTAL = X_END + END_W
    if STREET:
        Y_TEXT0 = max(MARGIN + 10.0, LIP + 2 * TILE_WALL + JB[1] + LB_DIV + 6.0) if LIT_TEXT else MARGIN
        Y_TEXT1 = Y_TEXT0 + TEXT_H
        Y_RULE0 = Y_TEXT1 + G_TEXT
        Y_RULE1 = Y_RULE0 + RULE_T
        Y_DIG = Y_RULE1 + G_RULE
    else:
        Y_DIG = MARGIN
    PH = Y_DIG + H + MARGIN
    Y_TOTAL = PH
    X_DIG0 = X_TILES + (CW - DW) / 2
    if STREET and PH > TMAX:
        Y_SPLIT = Y_RULE1 + G_RULE / 2
elif LAYOUT == "column":
    PW = max(WIDTH_RATIO * H + 2 * MARGIN, BOX_CORE_W + 2 * LIP)
    ADV_V = (1 + GAP_V) * H
    BOX_HC = LIP + 175.0
    Y_TILES = BOX_HC
    END_W = END_W0 + LIP
    Y_END = Y_TILES + N_DIG * ADV_V
    Y_TOTAL = Y_END + END_W
    X_TOTAL = PW
    PH = PW
else:
    ADV_L = (WIDTH_RATIO + LOOSE_GAP) * H
    TW = text_width(STREET) if STREET else 0.0
    DW = N_DIG * ADV_L - LOOSE_GAP * H                # outline to outline
    BOX_W = BOX_CORE_W
    BOX_LH = 180.0
    BAR_X0 = BOX_W + BOX_GAP
    BAR_X1 = BAR_X0 + max(DW, TW) + 2 * BAR_OVER
    Y_TEXT0 = 0.0
    Y_TEXT1 = TEXT_H
    BAR_Y0 = max(Y_TEXT1 + L_TEXT_GAP if STREET else 0.0, GLAND_SIDE_Y - BAR_H / 2)
    BAR_Y1 = BAR_Y0 + BAR_H
    BAR_YC = (BAR_Y0 + BAR_Y1) / 2
    Y_DIG = BAR_Y1
    X_DIG0 = (BAR_X0 + BAR_X1) / 2 - N_DIG * ADV_L / 2
    X_TOTAL = BAR_X1
    Y_TOTAL = max(Y_DIG + H, BAR_YC - GLAND_SIDE_Y + BOX_LH)
    PH = Y_TOTAL


def digit_centre(k):
    if LAYOUT == "row":
        return (X_DIG0 + (k + 0.5) * ADVANCE, Y_DIG + H / 2)
    if LAYOUT == "column":
        return (PW / 2, Y_END - (k + 0.5) * ADV_V)
    return (X_DIG0 + (k + 0.5) * ADV_L, Y_DIG + H / 2)


def strokes(k, d=None):
    """Digit k's strokes in the sign frame, in mm: [(points, closed)]."""
    d = d or NUMBER[k]
    cx, cy = digit_centre(k)
    x0, y0 = cx - W_C / 2, cy - H_C / 2
    return [([(x0 + u * W_C, y0 + v * H_C) for u, v in pts], closed) for pts, closed in GLYPHS[d]]


def _low_point(strk, pix):
    """Where a loose digit's leads go down into the bar: its lowest part, as far from its bullets as it can be."""
    pts = _samples(strk, 1.0)
    ymin = min(y for _, y in pts)
    low = [q for q in pts if q[1] <= ymin + 8.0]
    return max(low, key=lambda q: min(math.dist(q, b) for b in pix) - 0.5 * (q[1] - ymin))


class Digit:
    def __init__(self, k, d=None):
        self.k, self.d = k, d or NUMBER[k]
        self.strokes = strokes(k, self.d)
        self.pixels = place_pixels(self.strokes)
        if LAYOUT == "loose":
            self.notch = _low_point(self.strokes, self.pixels)
            self.bosses = boss_points(self.strokes, self.pixels, N_BOSS, L_BOSS_R, L_BOSS_CLR, [(self.notch, 22.0)])
        else:
            self.bosses = boss_points(self.strokes, self.pixels)
        self.outer = capsules(self.strokes, S / 2)
        self.inner = capsules(self.strokes, S / 2 - DIGIT_WALL)
        b = self.outer.bounds()
        self.bx = (b[0], b[2])
        self.by = (b[1], b[3])

    def length(self):
        return sum(_path(p, c)[1][-1] for p, c in self.strokes)


DIGITS = [Digit(k) for k in range(N_DIG)]
ORDER = list(range(N_DIG))[::-1] if LAYOUT == "column" else list(range(N_DIG))   # data order: from the box
CHAIN_DIGITS = [DIGITS[k] for k in ORDER]
BULLETS = [p for d in CHAIN_DIGITS for p in d.pixels]
N_BUL = len(BULLETS)

# ---- the street: letters, rule
TEXT = []
RULE = None                                              # (x0, x1, y): the rule's ends (outline) and centre line
if STREET and LAYOUT == "row":
    TEXT = layout_text((X_TILES + X_END) / 2, Y_TEXT0)
    xs = [g.x0 for g in TEXT] + [DIGITS[0].bx[0]]
    xe = [g.x1 for g in TEXT] + [DIGITS[-1].bx[1]]
    RULE = (min(xs), max(xe), (Y_RULE0 + Y_RULE1) / 2)
elif STREET:
    TEXT = layout_text((BAR_X0 + BAR_X1) / 2, Y_TEXT0)


def rule_cs(grow=0.0):
    if RULE is None:
        return CrossSection()
    x0, x1, y = RULE
    r = RULE_T / 2
    return capsules([([(x0 + r, y), (x1 - r, y)], False)], r + grow)


# ---- the box, tiles, end caps
TOP_CAP = None                                           # a two-band row: the piece over the box
if LAYOUT == "row":
    if Y_SPLIT:
        BOX_H2 = max(BOARD_Y_MIN + 42.6 + BOX_WALL + 5.0 + LIP, min(TMAX - 3.0, PH - 70.0))
        BOX = BoxPlan(0.0, 0.0, BOX_W, BOX_H2, "lb", ("bl",), "r")
        TOP_CAP = Rect(0.0, BOX_W, BOX_H2, PH, "lt", ("tl",), BOX_R + LIP, "end", "Top cap")
        ENDS = [Rect(X_END, X_TOTAL, 0.0, Y_SPLIT, "rb", ("br",), END_R + LIP, "end", "Lower end cap"),
                Rect(X_END, X_TOTAL, Y_SPLIT, PH, "rt", ("tr",), END_R + LIP, "end", "Upper end cap")]
        BOX.gland = ("r", Y_SPLIT + 30.0 - BOX.cy0)
    else:
        BOX = BoxPlan(0.0, 0.0, BOX_W, PH, "ltb", ("bl", "tl"), "r")
        ENDS = [Rect(X_END, X_TOTAL, 0.0, PH, "rtb", ("br", "tr"), END_R + LIP, "end", "End cap")]
        BOX.gland = ("r", GLAND_SIDE_Y)
elif LAYOUT == "column":
    BOX = BoxPlan(0.0, 0.0, PW, BOX_HC, "lrb", ("bl", "br"), "t")
    ENDS = [Rect(0.0, PW, Y_END, Y_TOTAL, "lrt", ("tl", "tr"), END_R + LIP, "end", "End cap")]
    BOX.gland = ("t", BOX.cw / 2 + 28.0)
else:
    BOX = BoxPlan(0.0, BAR_YC - GLAND_SIDE_Y, BOX_W, BOX_LH, "lrtb", ("bl", "br", "tl", "tr"), "r")
    ENDS = []
    BOX.gland = ("r", GLAND_SIDE_Y)


def gland_point():
    """The string's gland in the sign frame: its axis' point on the box's outside face, and the way it points."""
    side, v = BOX.gland
    if side == "r":
        return (BOX.cx0 + BOX.cw, BOX.cy0 + v), (1.0, 0.0)
    return (BOX.cx0 + v, BOX.cy0 + BOX.ch), (0.0, 1.0)


TILES = []
BANDS = []
if LAYOUT == "row":
    BANDS = [(0.0, Y_SPLIT), (Y_SPLIT, PH)] if Y_SPLIT else [(0.0, PH)]
    for (y0, y1) in BANDS:
        blocked = [(dg.bx[0] - 5, dg.bx[1] + 5) for dg in DIGITS if dg.by[1] > y0 and dg.by[0] < y1]
        if y0 == 0:
            m = TILE_WALL + 2.0 if LIT_TEXT else 2.0
            blocked += [(g.x0 - m, g.x1 + m) for g in TEXT]
        cuts = _free_cuts(X_TILES, X_END, blocked)
        ext = ("b" if y0 == 0 else "") + ("t" if y1 == PH else "")
        for a, b in zip(cuts, cuts[1:]):
            TILES.append(Rect(a, b, y0, y1, ext, (), 0.0, "tile"))
elif LAYOUT == "column":
    blocked = [(dg.by[0] - 5, dg.by[1] + 5) for dg in DIGITS]
    cuts = _free_cuts(Y_TILES, Y_END, blocked)
    for a, b in zip(cuts, cuts[1:]):
        TILES.append(Rect(0.0, PW, a, b, "lr", (), 0.0, "tile"))
    BANDS = [(Y_TILES, Y_END)]
for i, t in enumerate(TILES):
    t.name = f"Tile {i + 1}"
RECTS = ([BOX.rect] if LAYOUT != "loose" else []) + ([TOP_CAP] if TOP_CAP else []) + TILES + ENDS


def _seams():
    """[(o, c, a, b, A, B)]: o 'v' is x = c from y = a to b, 'h' is y = c from x = a to b; A is left of or below B."""
    out = []
    for A in RECTS:
        for B in RECTS:
            if A is B:
                continue
            if abs(A.x1 - B.x0) < 1e-6:
                a, b = max(A.y0, B.y0), min(A.y1, B.y1)
                if b - a > 1.0:
                    out.append(("v", A.x1, a, b, A, B))
            if abs(A.y1 - B.y0) < 1e-6:
                a, b = max(A.x0, B.x0), min(A.x1, B.x1)
                if b - a > 1.0:
                    out.append(("h", A.y1, a, b, A, B))
    return out


SEAMS = _seams()


def tile_at(x, y):
    for r in RECTS:
        if r.has(x, y):
            return r
    return None


# ---- light box extents (stencil)
if LIT_TEXT:
    Y_LB0 = Y_TEXT0 - LB_DIV                              # the divider's top face
    Y_LB1 = Y_SPLIT if Y_SPLIT else Y_RULE1 + G_RULE / 2   # the seam, or a second divider's bottom face
    Y_STRIP = (Y_LB0 + Y_LB1) / 2


# ================================================================= keep-outs (2D, for placing ports, keys and screws)
class Keep:
    """Circles and rectangles that ports, keys and screws keep clear of; cables are sampled into circles."""
    def __init__(self):
        self.c, self.ct, self.r, self.rt = [], [], [], []

    def circle(self, x, y, r, tag=""):
        self.c.append((x, y, r))
        self.ct.append(tag)

    def rect(self, x0, y0, x1, y1, tag=""):
        self.r.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
        self.rt.append(tag)

    def path(self, pts, r, tag=""):
        for a, b in zip(pts, pts[1:]):
            n = max(2, int(math.dist(a[:2], b[:2]) / 2.0) + 1)
            for t in np.linspace(0, 1, n):
                self.circle(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), r, tag)

    def ext_tags(self):
        return tuple({t for t in self.rt if t.startswith("ext ")})

    def _arrays(self, skip):
        C = np.asarray(self.c, dtype=float).reshape(-1, 3)
        R = np.asarray(self.r, dtype=float).reshape(-1, 4)
        if skip:
            C = C[~np.isin(np.asarray(self.ct, dtype=object), list(skip))] if len(C) else C
            R = R[~np.isin(np.asarray(self.rt, dtype=object), list(skip))] if len(R) else R
        return C, R

    def hits_rect(self, x0, y0, x1, y1, skip=()):
        C, R = self._arrays(skip)
        if len(C):
            dx = np.maximum.reduce([x0 - C[:, 0], np.zeros(len(C)), C[:, 0] - x1])
            dy = np.maximum.reduce([y0 - C[:, 1], np.zeros(len(C)), C[:, 1] - y1])
            if np.any(dx * dx + dy * dy < C[:, 2] ** 2):
                return True
        if len(R) and np.any((R[:, 0] < x1) & (R[:, 2] > x0) & (R[:, 1] < y1) & (R[:, 3] > y0)):
            return True
        return False

    def free_points(self, P, rr, skip=()):
        """Which of the points P (N x 2) have a circle of radius rr clear of everything."""
        P = np.asarray(P, dtype=float).reshape(-1, 2)
        C, R = self._arrays(skip)
        ok = np.ones(len(P), bool)
        if len(C):
            d = np.linalg.norm(P[:, None, :] - C[None, :, :2], axis=2)
            ok &= ~np.any(d < C[None, :, 2] + rr, axis=1)
        if len(R):
            dx = np.maximum(np.maximum(R[None, :, 0] - P[:, None, 0], 0), P[:, None, 0] - R[None, :, 2])
            dy = np.maximum(np.maximum(R[None, :, 1] - P[:, None, 1], 0), P[:, None, 1] - R[None, :, 3])
            ok &= ~np.any(dx * dx + dy * dy < rr * rr, axis=1)
        return ok


def _base_keep():
    """What a key, a port or a screw has to stay clear of, before any of them is placed."""
    K = Keep()
    for dg in DIGITS:
        for x, y in dg.pixels:
            K.circle(x, y, CB_R + 1.0, "bullet")
        for x, y in dg.bosses:
            K.circle(x, y, 5.0, "boss")
    for g in TEXT:
        for x, y in g.pins:
            K.circle(x, y, 3.0, "pin")
    m = TILE_WALL + 0.6
    for r in RECTS:                                       # the exterior walls, lip and all
        x0, x1, y0, y1 = r.wall_box()
        if "l" in r.ext:
            K.rect(r.x0, r.y0, x0 + m, r.y1, f"ext {r.name} l")
        if "r" in r.ext:
            K.rect(x1 - m, r.y0, r.x1, r.y1, f"ext {r.name} r")
        if "b" in r.ext:
            K.rect(r.x0, r.y0, r.x1, y0 + m, f"ext {r.name} b")
        if "t" in r.ext:
            K.rect(r.x0, y1 - m, r.x1, r.y1, f"ext {r.name} t")
    for i, s in enumerate(SEAMS):
        o, c, a, b = s[:4]
        if o == "v":
            K.rect(c - m, a, c + m, b, f"seam{i}")
        else:
            K.rect(a, c - m, b, c + m, f"seam{i}")
    if LIT_TEXT:
        K.rect(X_TILES, Y_LB0 - TILE_WALL - 1.0, X_END, Y_LB1 + (0 if Y_SPLIT else TILE_WALL + 1.0), "lightbox")
    return K


# ================================================================= the chain: bullets, strips, leads, ports
PORTS = []                                                # (seam index, t along it)
DIV_PORTS = []                                            # (x, "top" | "low"): notches in the light box's dividers
STRIP_NOTCHES = []                                        # (x, y): the text strip through a seam wall
BL_HOLE = None                                            # (x, y, side): the jumper out to the backlight strip


def _neighbours(r):
    out = []
    for i, s in enumerate(SEAMS):
        if s[4] is r:
            out.append((s[5], i))
        elif s[5] is r:
            out.append((s[4], i))
    return out


def _port_on(i, near, keep):
    """A point on seam i for a cable port: near the given point, clear of the seam's ends and other ports."""
    o, c, a, b = SEAMS[i][:4]
    lo, hi = a + PORT[0] / 2 + TILE_WALL + LIP + 2, b - PORT[0] / 2 - TILE_WALL - LIP - 2
    t0 = near[1] if o == "v" else near[0]
    best = None
    for t in sorted(np.arange(lo, hi + 0.01, 2.0), key=lambda t: abs(t - t0)):
        if any(j == i and abs(t - u) < PORT[0] + 4 for j, u in PORTS):
            continue
        x0, x1 = (c - 4, c + 4) if o == "v" else (t - PORT[0] / 2, t + PORT[0] / 2)
        y0, y1 = (t - PORT[0] / 2, t + PORT[0] / 2) if o == "v" else (c - 4, c + 4)
        if keep.hits_rect(x0, y0, x1, y1, skip=(f"seam{i}", "lightbox", "lead") + keep.ext_tags()):
            continue
        best = t
        break
    if best is None:
        best = min(max(t0, lo), hi)
    PORTS.append((i, float(best)))
    return (c, float(best)) if o == "v" else (float(best), c)


def _route(p, q, keep):
    """Cable waypoints (x, y) from p to q through the tiles, a port at each seam it crosses."""
    A, B = tile_at(*p), tile_at(*q)
    if A is None or B is None or A is B:
        return [p, q]
    prev, queue = {A: None}, [A]
    while queue:
        r = queue.pop(0)
        if r is B:
            break
        for n, i in _neighbours(r):
            if n not in prev and n.kind == "tile" or n is B and n not in prev:
                prev[n] = (r, i)
                queue.append(n)
    steps, r = [], B
    while prev.get(r):
        r0, i = prev[r]
        steps.append(i)
        r = r0
    pts, cur = [p], p
    for i in reversed(steps):
        mid = ((cur[0] + q[0]) / 2, (cur[1] + q[1]) / 2)
        cur = _port_on(i, mid, keep)
        pts.append(cur)
    pts.append(q)
    return pts


def _lead(a, b):
    """A lead from bullet a's tail to bullet b's: back off the tail, along behind the skin, into the next tail."""
    (ax, ay), (bx, by) = a, b
    d = np.array([bx - ax, by - ay])
    n = np.linalg.norm(d)
    u = d / n if n > 0 else np.array([1.0, 0.0])
    zr = CABLE_Z
    return [(ax, ay, TAIL_Z - 0.5), (ax, ay, zr + 3.0), (ax + 3 * u[0], ay + 3 * u[1], zr),
            (bx - 3 * u[0], by - 3 * u[1], zr), (bx, by, zr + 3.0), (bx, by, TAIL_Z - 0.5)]


# ---- loose digits: leads follow the centre lines inside the channel
def _graph(dg, step=4.0):
    nodes, edges = [], {}
    for pts, closed in dg.strokes:
        p, cum = _path(pts, closed)
        idx = []
        for s in np.arange(0.0, cum[-1] + 1e-6, step):
            q, _ = _at(p, cum, s)
            nodes.append((float(q[0]), float(q[1])))
            idx.append(len(nodes) - 1)
        nodes.append(tuple(map(float, p[-1])))
        idx.append(len(nodes) - 1)
        if closed:
            idx.append(idx[0])
        for i, j in zip(idx, idx[1:]):
            w = math.dist(nodes[i], nodes[j])
            edges.setdefault(i, []).append((j, w))
            edges.setdefault(j, []).append((i, w))
    N = np.asarray(nodes)
    for i in range(len(nodes)):                         # junctions between strokes
        close = np.nonzero(np.linalg.norm(N - N[i], axis=1) < 3.0)[0]
        for j in close:
            if j != i:
                edges.setdefault(i, []).append((int(j), 0.0))
    return nodes, edges


def _centre_path(dg, p, q):
    nodes, edges = _graph(dg)
    s = min(range(len(nodes)), key=lambda i: math.dist(nodes[i], p))
    t = min(range(len(nodes)), key=lambda i: math.dist(nodes[i], q))
    dist, prev, hq = {s: 0.0}, {}, [(0.0, s)]
    while hq:
        d, i = heapq.heappop(hq)
        if i == t:
            break
        if d > dist.get(i, 1e18):
            continue
        for j, w in edges.get(i, []):
            nd = d + w
            if nd < dist.get(j, 1e18):
                dist[j], prev[j] = nd, i
                heapq.heappush(hq, (nd, j))
    out, i = [nodes[t]], t
    while i != s and i in prev:
        i = prev[i]
        out.append(nodes[i])
    return [p] + out[::-1] + [q]


def _notch(dg):
    return dg.notch


L_TAIL_Z = L_CLIP_Z + BUL_BODY_L + 0.5                    # a loose bullet's tail
L_RUN_Z = L_GAP + 6.0                                     # the leads' run along the bar, and down through the notches


def _loose_lead(dg, a, b):
    path = _centre_path(dg, a, b)
    return [(a[0], a[1], L_TAIL_Z)] + [(x, y, L_CABLE_Z) for x, y in path] + [(b[0], b[1], L_TAIL_Z)]


def _strip_loop():
    """The backlight strip's centre line round the plaque, clockwise from the front, from its start near BL_HOLE."""
    out_cs = cs_union([r.cs() for r in RECTS]).offset(-LIP, JoinType.Round, 2.0, 32).offset(STRIP_T / 2 + 0.6, JoinType.Round, 2.0, 32)
    poly_ = max(_cs_polys(out_cs), key=lambda p: abs(_area(p)))
    if _area(poly_) > 0:
        poly_ = poly_[::-1]                               # clockwise from the front
    hx, hy, _ = BL_HOLE
    k = int(np.argmin(np.linalg.norm(poly_ - np.array([hx, hy]), axis=1)))
    return np.r_[poly_[k:], poly_[:k], poly_[k:k + 1]]


def chain():
    """[(from, to, kind, points)] in data order, sign frame. kinds: start, lead, jumper, strip (a run of strip)."""
    global BL_HOLE
    PORTS.clear()
    DIV_PORTS.clear()
    STRIP_NOTCHES.clear()
    keep = _base_keep()
    out = []
    n = 1
    if LAYOUT == "loose":
        gx, gy = BOX.pt(BOX.cw, BOX.gland[1])
        first = CHAIN_DIGITS[0]
        nx, ny = _notch(first)
        yr = BAR_YC + 3.0
        pts = [(gx + 16.0, gy, GLAND_Z), (BAR_X0 - 8.0, BAR_YC, GLAND_Z), (BAR_X0 + 6.0, yr, L_RUN_Z),
               (nx, yr, L_RUN_Z), (nx, ny, L_RUN_Z), (nx, ny, L_CABLE_Z)]
        pts += [(x, y, L_CABLE_Z) for x, y in _centre_path(first, (nx, ny), first.pixels[0])[1:]]
        pts.append((first.pixels[0][0], first.pixels[0][1], L_TAIL_Z))
        out.append(("box", "1", "start", pts))
        for k, dg in enumerate(CHAIN_DIGITS):
            for a, b in zip(dg.pixels, dg.pixels[1:]):
                out.append((str(n), str(n + 1), "lead", _loose_lead(dg, a, b)))
                n += 1
            n += 0
            if k + 1 < len(CHAIN_DIGITS):
                nxt = CHAIN_DIGITS[k + 1]
                a, b = dg.pixels[-1], nxt.pixels[0]
                (n1, y1), (n2, y2) = _notch(dg), _notch(nxt)
                p1 = [(a[0], a[1], L_TAIL_Z)] + [(x, y, L_CABLE_Z) for x, y in _centre_path(dg, a, (n1, y1))[:-1]]
                p2 = [(n1, y1, L_CABLE_Z), (n1, y1, L_RUN_Z), (n1, yr, L_RUN_Z), (n2, yr, L_RUN_Z),
                      (n2, y2, L_RUN_Z), (n2, y2, L_CABLE_Z)]
                p3 = [(x, y, L_CABLE_Z) for x, y in _centre_path(nxt, (n2, y2), b)[1:]] + [(b[0], b[1], L_TAIL_Z)]
                out.append((str(n), str(n + 1), "jumper", p1 + p2 + p3))
                n += 1
        return out
    # plaques: the run start from the box's gland
    (gx, gy), (dx, dy) = gland_point()
    first = CHAIN_DIGITS[0].pixels[0]
    inside = (gx + 18 * dx, gy + 18 * dy)
    for i, s in enumerate(SEAMS):                         # the gland's dome sits in a port in the next tile
        o, c, a, b, A, B = s
        if A is BOX.rect and ((o == "v" and dx) or (o == "h" and dy)) and a <= (gy if o == "v" else gx) <= b:
            PORTS.append((i, gy if o == "v" else gx))
    way = _route(inside, first, keep)
    pts = [(gx + 2 * dx, gy + 2 * dy, GLAND_Z), (inside[0], inside[1], CABLE_Z + 2)]
    pts += [(x, y, CABLE_Z) for x, y in way[1:-1]] + [(first[0], first[1], CABLE_Z), (first[0], first[1], TAIL_Z - 0.5)]
    out.append(("box", "1", "start", pts))
    keep.path(way, 4.0, "lead")
    for k, dg in enumerate(CHAIN_DIGITS):
        for a, b in zip(dg.pixels, dg.pixels[1:]):
            out.append((str(n), str(n + 1), "lead", _lead(a, b)))
            keep.path([a, b], 4.0, "lead")
            n += 1
        if k + 1 < len(CHAIN_DIGITS):
            a, b = dg.pixels[-1], CHAIN_DIGITS[k + 1].pixels[0]
            way = _route(a, b, keep)
            pts = [(a[0], a[1], TAIL_Z - 0.5)] + [(x, y, CABLE_Z) for x, y in way] + [(b[0], b[1], TAIL_Z - 0.5)]
            keep.path(way, 4.0, "lead")
            out.append((str(n), str(n + 1), "jumper", pts))
            n += 1
    last, last_z, last_id = CHAIN_DIGITS[-1].pixels[-1], TAIL_Z - 0.5, str(n)
    zs = BACKER_T + STRIP_T / 2
    if LIT_TEXT:
        lb = [t for t in TILES if t.y0 == 0]
        x0, x1 = lb[0].x0 + TILE_WALL + 12.0, lb[-1].x1 - TILE_WALL - 12.0
        start = (x1, Y_STRIP)
        if Y_SPLIT:
            way = _route(last, (x1, Y_LB1 - 20.0), keep)
        else:
            px = min(max(last[0], X_TILES + 20), X_END - 20)
            DIV_PORTS.append((px, "top"))
            way = [last, (px, Y_LB1 + TILE_WALL + 6), (px, Y_LB1 - 6)]
        pts = [(last[0], last[1], last_z)] + [(x, y, CABLE_Z) for x, y in way] + [(start[0], start[1], zs)]
        out.append((last_id, "street", "jumper", pts))
        out.append(("street", "street end", "strip", [(x1, Y_STRIP, zs), (x0, Y_STRIP, zs)]))
        for t in lb[1:]:
            STRIP_NOTCHES.append((t.x0, Y_STRIP))
        last, last_z, last_id = (x0, Y_STRIP), zs, "street end"
    if BACKLIGHT:
        if LAYOUT == "row":
            hx = min(max(last[0], X_TILES + 50), X_END - 50)
            BL_HOLE = (hx, LIP + TILE_WALL / 2, "b")
            way = [last]
            if LIT_TEXT:
                DIV_PORTS.append((hx, "low"))
                way += [(hx, Y_LB0 + 6), (hx, Y_LB0 - TILE_WALL - 6)]
            pts = [(last[0], last[1], last_z)] + [(x, y, CABLE_Z) for x, y in way]
            pts += [(hx, LIP + TILE_WALL + 6, CABLE_Z), (hx, LIP + TILE_WALL + 4, STRIP_ZB), (hx, LIP - STRIP_T / 2, STRIP_ZB)]
        else:
            top = TILES[-1]
            hy = min(max(last[1], top.y0 + 30), top.y1 - 30)
            xw = PW - LIP - TILE_WALL
            BL_HOLE = (xw + TILE_WALL / 2, hy, "r")
            pts = [(last[0], last[1], last_z), (last[0], last[1], CABLE_Z), (xw - 6, hy, CABLE_Z),
                   (xw - 4, hy, STRIP_ZB), (PW - LIP + STRIP_T / 2, hy, STRIP_ZB)]
        out.append((last_id, "backlight", "jumper", pts))
        out.append(("backlight", "backlight end", "strip", [(x, y, STRIP_ZB) for x, y in _strip_loop()]))
    return out


CHAIN = chain()


def strip_pixels(kind):
    """The strip's pixels: every STRIP_PX along it, the first half a pixel in; the loop stops short of its start."""
    for a, b, k, pts in CHAIN:
        if k == "strip" and a == kind:
            p = np.asarray([(x, y) for x, y, _ in pts])
            cum = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            L = cum[-1] - (40.0 if kind == "backlight" else 0.0)
            return [tuple(map(float, _at(p, cum, (i + 0.5) * STRIP_PX)[0])) for i in range(int(L // STRIP_PX))]
    return []


TEXT_PX = strip_pixels("street")
BACK_PX = strip_pixels("backlight")
N_PIX = N_BUL + len(TEXT_PX) + len(BACK_PX)


def path_len(pts):
    return float(sum(math.dist(a, b) for a, b in zip(pts, pts[1:])))


def links():
    """Each link's length and whether the string's own lead reaches or it needs a spliced jumper."""
    out = []
    for a, b, kind, pts in CHAIN:
        L = path_len(pts)
        if kind == "strip":
            out.append({"from": a, "to": b, "kind": kind, "mm": L, "cut": None})
            continue
        need = kind != "lead" or L + LEAD_SLACK > LEAD
        out.append({"from": a, "to": b, "kind": kind if not need or kind != "lead" else "splice",
                    "mm": L, "cut": round(L + 40.0, -1) if need else None})
    return out


# ================================================================= keys and wall screws
def _key_fp(o, x, y):
    """A key's footprint, with its two joint blocks: (x0, y0, x1, y1)."""
    a, b = JB[0] + 0.5, JB[1] / 2 + 0.5
    return (x - a, y - b, x + a, y + b) if o == "v" else (x - b, y - a, x + b, y + a)


def floor_entries():
    return [("12 V in", BOX.cw / 2 - 24.0), ("Vent", BOX.cw / 2 + 24.0)]


def _keep_all():
    K = _base_keep()
    for a, b, kind, pts in CHAIN:
        if kind in ("lead", "jumper", "start"):
            K.path(pts, 4.0, "lead")
    for i, t in PORTS:
        o, c = SEAMS[i][:2]
        if o == "v":
            K.rect(c - 5, t - PORT[0] / 2 - 2, c + 5, t + PORT[0] / 2 + 2, "port")
        else:
            K.rect(t - PORT[0] / 2 - 2, c - 5, t + PORT[0] / 2 + 2, c + 5, "port")
    for x, side in DIV_PORTS:
        y = Y_LB1 if side == "top" else Y_LB0 - TILE_WALL
        K.rect(x - PORT[0] / 2 - 2, y - 4, x + PORT[0] / 2 + 2, y + TILE_WALL + 4, "port")
    if LAYOUT != "loose":
        (gx, gy), _ = gland_point()
        K.circle(gx, gy, 14.0, "gland")
        for name, x in floor_entries():
            px, py = BOX.pt(x, 0)
            K.circle(px, py, 11.5, "entry")
        wx = (BOX.cw / 2 - 25.0, BOX.cw / 2 + 25.4)       # the WAGOs' holder
        K.rect(*BOX.pt(wx[0], WAGO_Y0), *BOX.pt(wx[1], WAGO_TOP), "wago")
        for x, y in BOX.screws:
            K.circle(*BOX.pt(x, y), 6.0, "boxscrew")
    if BL_HOLE:
        K.circle(BL_HOLE[0], BL_HOLE[1], 10.0, "blhole")
    return K


def place_keys():
    """Two keys at each seam (one on a short one), as far apart as they go, clear of the bullets, leads, ports and
    walls; the seams with the fewest places for one go first."""
    K = _keep_all()

    def cands(i):
        o, c, a, b, A, B = SEAMS[i]
        box_seam = BOX.rect in (A, B)
        skip = [f"seam{i}"]                               # a narrow end cap: its key's block fills it to the far wall
        if B.kind == "end":
            skip.append(f"ext {B.name} {'r' if o == 'v' else 't'}")
        if A.kind == "end":
            skip.append(f"ext {A.name} {'l' if o == 'v' else 'b'}")
        out = []
        for t in np.arange(a + 12.0, b - 12.0 + 0.01, 2.0):
            if box_seam and min(t - a, b - t) > 40.0:
                continue                                  # inside the box: only near its corners
            if not K.hits_rect(*_key_fp(o, *((c, t) if o == "v" else (t, c))), skip=skip):
                out.append(float(t))
        return out

    keys = []
    for i in sorted(range(len(SEAMS)), key=lambda i: len(cands(i))):
        o, c = SEAMS[i][:2]
        cs = cands(i)
        if not cs:
            continue
        ts = [cs[0], cs[-1]] if cs[-1] - cs[0] >= 50.0 else [cs[len(cs) // 2]]
        for t in ts:
            keys.append((o, c, t, i))
            K.rect(*_key_fp(o, *((c, t) if o == "v" else (t, c))), "key")
    return keys


KEYS = place_keys()


def _key_xy(k):
    o, c, t, _ = k
    return (c, t) if o == "v" else (t, c)


def _outline_all(grow):
    cs = [dg.outer.offset(grow, JoinType.Round) for dg in DIGITS]
    cs += [g.outer.offset(grow, JoinType.Round) for g in TEXT]
    if RULE:
        cs.append(rule_cs(grow))
    return cs_union(cs)


def place_screws():
    """Two #8 screws to the wall per tile (one if it's small), far apart, clear of everything in the plaque and of the
    digits' and letters' outlines, so they never show through or behind them."""
    K = _keep_all()
    for k in KEYS:
        K.rect(*_key_fp(k[0], *_key_xy(k)), "key")
    outline = _outline_all(5.0 + WS_HEAD_D / 2)
    out = {}
    rr = WS_BOSS_R + 0.5
    for r in TILES:
        x0, x1, y0, y1 = r.wall_box()
        m = TILE_WALL + WS_BOSS_R + 0.5
        xs, ys = np.arange(x0 + m, x1 - m + 0.01, 3.0), np.arange(y0 + m, y1 - m + 0.01, 3.0)
        P = np.array([(x, y) for x in xs for y in ys]).reshape(-1, 2)
        if MOUNT == "post":
            P = P[np.abs(P[:, 0] - PW / 2) <= 22.0]
        P = P[K.free_points(P, rr)]
        cands = []
        for x, y in P:
            probe = CrossSection.circle(0.5, 8).translate((float(x), float(y)))
            if (probe ^ outline).area() < 0.01:
                cands.append((float(x), float(y)))
        if not cands:
            out[r.name] = []
            continue
        cen = ((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
        a = max(cands, key=lambda q: math.dist(q, cen))
        b = max(cands, key=lambda q: math.dist(q, a))
        out[r.name] = [a, b] if math.dist(a, b) > 60.0 else [a]
    return out


SCREWS = place_screws() if LAYOUT != "loose" else {}
WS_POINTS = [p for v in SCREWS.values() for p in v]


# ================================================================= plaque digits (sign frame)
def digit_face_lit(dg):
    """Print it face down in white. It sits on the plaque over its bullets; three #4 screws from behind."""
    z0, z1 = TRAY_D, FRONT
    m = slab(dg.outer - dg.inner, z0, z1 - FACE_T) + _face_slab(dg.outer, z1 - FACE_T, z1)
    bosses = union([cyl(BOSS_R, z0, z0 + BOSS_H, x, y) for x, y in dg.bosses]) ^ slab(dg.outer, z0, z1)
    pilots = union([cyl(PILOT_D / 2, z0 - 1, z0 + BOSS_H - 1.5, x, y, 24) for x, y in dg.bosses])
    return (m + bosses) - pilots


def digit_halo(dg):
    """Print it face down in white: its inside throws the light back. It stands HALO_GAP off the plaque on three
    posts, and a dark cap pins onto its face."""
    z0, z1 = TRAY_D + HALO_GAP, FRONT - CAP_T
    m = slab(dg.outer - dg.inner, z0, z1 - FACE_T) + slab(dg.outer, z1 - FACE_T, z1)
    posts = union([cyl(BOSS_R, TRAY_D, z1, x, y) for x, y in dg.bosses]) ^ slab(dg.outer, TRAY_D, z1)
    cuts = [cyl(PILOT_D / 2, TRAY_D - 1, TRAY_D + HALO_GAP + 8, x, y, 24) for x, y in dg.bosses]
    cuts += [cyl(PIN_R + 0.15, z1 - PIN_HL - 0.5, z1 + 1, x, y, 24) for x, y in dg.bosses]
    return (m + posts) - union(cuts)


def halo_cap(dg):
    """Print it face down in a dark colour. Its pins push into the digit's face; a dab of glue if they're loose."""
    z0 = FRONT - CAP_T
    m = _face_slab(dg.outer, z0, FRONT)
    pins = union([cyl(PIN_R, z0 - PIN_HL, z0 + 0.01, x, y, 24) for x, y in dg.bosses])
    return m + pins


def digit_part(dg):
    if LAYOUT == "loose":
        return loose_digit(dg)
    return digit_face_lit(dg) if STYLE == "face" else digit_halo(dg)


def bullets(dg):
    if LAYOUT == "loose":
        z = L_CLIP_Z
        return union([cyl(BUL_FLANGE_R, z - BUL_FLANGE_T, z, x, y, 32) + cyl(BUL_BODY_R, z, z + BUL_BODY_L, x, y, 32)
                      for x, y in dg.pixels])
    return union([cyl(BUL_FLANGE_R, TRAY_D, TRAY_D + BUL_FLANGE_T, x, y, 32) + cyl(BUL_BODY_R, TAIL_Z, TRAY_D, x, y, 32)
                  for x, y in dg.pixels])


def domes(dg):
    if LAYOUT == "loose":
        z = L_CLIP_Z - BUL_FLANGE_T
        return union([Manifold.sphere(BUL_DOME_R, 32).scale((1, 1, 5.5 / BUL_DOME_R)).translate((x, y, z)) ^
                      box(x - 8, y - 8, z - 8, x + 8, y + 8, z) for x, y in dg.pixels])
    z = TRAY_D + BUL_FLANGE_T
    return union([Manifold.sphere(BUL_DOME_R, 32).scale((1, 1, 5.5 / BUL_DOME_R)).translate((x, y, z)) ^
                  box(x - 8, y - 8, z, x + 8, y + 8, z + 8) for x, y in dg.pixels])


def digit_screws(dg):
    L = 12.7 if STYLE == "face" else 19.0
    z_head = TRAY_D - SKIN_T
    return union([cyl(2.75, z_head - 2.0, z_head, x, y, 24) + cyl(1.4, z_head, z_head + L - 0.5, x, y, 16)
                  for x, y in dg.bosses])


# ================================================================= loose digits and their bar (sign frame)
def loose_digit(dg):
    """Print it face down in a dark colour. A channel with its back open to the wall: the bullets clip into ribs near
    the back, domes toward the wall; three bosses under the face take M3 inserts for the studs."""
    z0, z1 = L_GAP, L_FRONT
    m = slab(dg.outer - dg.inner, z0, z1 - L_FACE) + _face_slab(dg.outer, z1 - L_FACE, z1)
    rib_cs = cs_union([CrossSection.circle(CB_R + 2.6, 40).translate(p) for p in dg.pixels]) ^ dg.inner.offset(0.4, JoinType.Round)
    rib_cs = rib_cs - CrossSection.circle(CABLE_D / 2 + 1.0, 32).translate(dg.notch)     # the leads' drop
    ribs = slab(rib_cs, L_CLIP_Z, L_CLIP_Z + 3.0)
    bz = z1 - L_FACE - L_BOSS_L
    bosses = union([cyl(L_BOSS_R, bz, z1 - L_FACE + 0.01, x, y) for x, y in dg.bosses]) ^ slab(dg.outer, z0, z1)
    cuts = []
    for x, y in dg.pixels:
        cuts.append(cyl(BUL_HOLE_D / 2, L_CLIP_Z - 1, L_CLIP_Z + 4, x, y))
        cuts.append(cyl(CB_R, L_CLIP_Z + PANEL_T, L_CLIP_Z + 4, x, y))
    for x, y in dg.bosses:
        cuts.append(cyl(INSERT_D / 2, bz - 1, bz + INSERT_DEPTH, x, y, 24))
    nx, ny = _notch(dg)
    cuts.append(box(nx - 7, dg.by[0] - 1, z0 - 1, nx + 7, ny, L_RUN_Z + CABLE_D / 2 + 3.0))
    return (m + ribs + bosses) - union(cuts)


def _bar_cuts():
    """Where the bar is cut into segments: clear of the digits' notches, each no longer than the bed allows."""
    blocked = [(_notch(dg)[0] - 14, _notch(dg)[0] + 14) for dg in DIGITS]
    return _free_cuts(BAR_X0, BAR_X1, blocked, TMAX, 50.0)


def bar_outline():
    r = BAR_H / 2
    return capsules([([(BAR_X0 + r, BAR_YC), (BAR_X1 - r, BAR_YC)], False)], r)


def bar_studs():
    """Two studs per segment, low in the bar, clear of the notches."""
    out = []
    cuts = _bar_cuts()
    notch = [_notch(dg)[0] for dg in DIGITS]
    y = BAR_YC - (BAR_H / 2 - DIGIT_WALL - L_BOSS_R + 0.6)
    for a, b in zip(cuts, cuts[1:]):
        for f in (0.22, 0.78):
            x = a + f * (b - a)
            for _ in range(30):
                if all(abs(x - n) > 16 for n in notch) and BAR_X0 + 14 < x < BAR_X1 - 14 and a + 8 < x < b - 8:
                    break
                x += 3.0 if f < 0.5 else -3.0
            out.append((x, y))
    return out


def bar_segment(i):
    """Print it face down, dark. A channel like the digits', open at the back and at its cut ends; notches in its top
    where the digits' leads come down, and at its left end for the run start."""
    cuts = _bar_cuts()
    a, b = cuts[i], cuts[i + 1]
    clip = CrossSection.square((b - a - 0.3, 400)).translate((a + 0.15, -100))
    outer = bar_outline() ^ clip
    inner = bar_outline().offset(-DIGIT_WALL, JoinType.Round) ^ CrossSection.square((b - a + 10, 400)).translate((a - 5, -100))
    z0, z1 = L_GAP, L_FRONT
    m = slab(outer - inner, z0, z1 - L_FACE) + _face_slab(outer, z1 - L_FACE, z1)
    bz = z1 - L_FACE - L_BOSS_L
    studs = [p for p in bar_studs() if a < p[0] < b]
    m = m + (union([cyl(L_BOSS_R, bz, z1 - L_FACE + 0.01, x, y) for x, y in studs]) ^ slab(outer, z0, z1))
    cs = [cyl(INSERT_D / 2, bz - 1, bz + INSERT_DEPTH, x, y, 24) for x, y in studs]
    for dg in DIGITS:
        nx = _notch(dg)[0]
        if a < nx < b:
            cs.append(box(nx - 7, BAR_Y1 - DIGIT_WALL - 3, z0 - 1, nx + 7, BAR_Y1 + 1, L_RUN_Z + CABLE_D / 2 + 3.0))
    if i == 0:
        cs.append(box(BAR_X0 - 1, BAR_YC - 7, z0 - 1, BAR_X0 + DIGIT_WALL + 4, BAR_YC + 9, L_RUN_Z + CABLE_D / 2 + 3.0))
    return m - union(cs)


def bar():
    return union([bar_segment(i) for i in range(len(_bar_cuts()) - 1)])


def loose_stud_points():
    return [p for dg in DIGITS for p in dg.bosses] + bar_studs()


def loose_studs():
    """M3 rods from the inserts into the wall, and the printed spacers that set the gap."""
    bz = L_FRONT - L_FACE - L_BOSS_L
    pts = loose_stud_points()
    rods = union([cyl(STUD_R, -STUD_IN, bz + INSERT_DEPTH - 1, x, y, 16) for x, y in pts])
    spacers = union([cyl(SPACER_R, 0.0, bz, x, y, 24) - cyl(STUD_R + 0.2, -1, bz + 1, x, y, 16) for x, y in pts])
    return rods, spacers


def loose_spacer_print():
    bz = L_FRONT - L_FACE - L_BOSS_L
    return cyl(SPACER_R, 0.0, bz, 0, 0, 24) - cyl(STUD_R + 0.2, -1, bz + 1, 0, 0, 16)


# ================================================================= the street's parts
def raised_letter(g):
    """Print it face down. On the plaque: 4 mm proud of its face, pins into holes through it. On the wall (loose):
    6 mm, pins into holes drilled in the wall, set in adhesive."""
    if LAYOUT == "loose":
        return slab(g.outer, 0.0, RAISE_T_WALL) + union([cyl(WALL_PIN_D / 2, -WALL_PIN_L, 0.01, x, y, 16) for x, y in g.pins])
    return slab(g.outer, TRAY_D, TRAY_D + RAISE_T) + union([cyl(PIN_D / 2, TRAY_D - PIN_L, TRAY_D + 0.01, x, y, 16) for x, y in g.pins])


def raised_letters():
    return union([raised_letter(g) for g in TEXT])


def rule_segments():
    """The raised rule, cut where the plaque's tiles are, each piece with its own pins."""
    if RULE is None:
        return []
    x0, x1, y = RULE
    cuts = sorted({t.x0 for t in TILES if t.y0 == 0 and x0 < t.x0 < x1})
    xs = [x0] + cuts + [x1]
    out = []
    for a, b in zip(xs, xs[1:]):
        cs = rule_cs() ^ CrossSection.square((b - a - 0.6, 3 * RULE_T)).translate((a + 0.3, y - 1.5 * RULE_T))
        pins = [(a + 0.25 * (b - a), y), (a + 0.75 * (b - a), y)] if b - a > 40 else [((a + b) / 2, y)]
        out.append((cs, pins))
    return out


def raised_rule_piece(cs, pins):
    return slab(cs, TRAY_D, TRAY_D + RAISE_T) + union([cyl(PIN_D / 2, TRAY_D - PIN_L, TRAY_D + 0.01, x, y, 16) for x, y in pins])


def raised_rule():
    return union([raised_rule_piece(cs, p) for cs, p in rule_segments()])


def rule_pins():
    return [p for _, ps in rule_segments() for p in ps]


def stencil_cs():
    """Everything the street's stencil cuts through the plaque: the letters, bridged, and the rule, bridged where it
    crosses a seam (the tiles' walls would show through)."""
    rule = rule_cs()
    seams = [t.x0 for t in TILES if t.y0 == 0][1:]
    if seams:
        w = 2 * TILE_WALL + 3.0
        rule = rule - cs_union([CrossSection.square((w, 3 * RULE_T)).translate((x - w / 2, RULE[2] - 1.5 * RULE_T)) for x in seams])
    return cs_union([g.cut for g in TEXT] + [rule])


def lightbox_tiles():
    return [t for t in TILES if t.y0 == 0] if LIT_TEXT else []


def _lb_inner(t, inset=0.3):
    x0, x1, _, _ = t.wall_box()
    top = Y_LB1 - (TILE_WALL if Y_SPLIT else 0.0)
    return CrossSection.square((x1 - x0 - 2 * TILE_WALL - 2 * inset, top - Y_LB0 - 2 * inset)).translate(
        (x0 + TILE_WALL + inset, Y_LB0 + inset))


def diffuser(t):
    """White, 1.2 mm: glued to the back of the plaque's face behind the stencil."""
    return slab(_lb_inner(t), TRAY_D - SKIN_T - DIFF_T, TRAY_D - SKIN_T)


def backer(t):
    """White, 1.6 mm: lies on the wall inside the light box; the strip sticks to it."""
    return slab(_lb_inner(t), 0.0, BACKER_T)


def strip_mesh(kind):
    for a, b, k, pts in CHAIN:
        if k == "strip" and a == kind:
            if kind == "street":
                (xa, ya, _), (xb, yb, _) = pts
                return box(min(xa, xb), ya - STRIP_W / 2, BACKER_T, max(xa, xb), ya + STRIP_W / 2, BACKER_T + STRIP_T)
            p = np.asarray([(x, y) for x, y, _ in pts])
            cum = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            q = [tuple(_at(p, cum, s)[0]) for s in np.arange(0.0, cum[-1] - 40.0, 1.5)]
            band = capsules([(q, False)], STRIP_T / 2)
            return slab(band, STRIP_ZB - STRIP_W / 2, STRIP_ZB + STRIP_W / 2)
    return Manifold()


def strip_leds(kind):
    """The strip's LEDs, for the viewer's glow: three to a pixel, facing the face (street) or out to the wall."""
    out = []
    if kind == "street":
        for x, y in TEXT_PX:
            for dx in (-16.7, 0.0, 16.7):
                out.append(box(x + dx - 2.5, y - 2.5, BACKER_T + STRIP_T, x + dx + 2.5, y + 2.5, BACKER_T + STRIP_T + 0.8))
    return union(out)


# ================================================================= tiles (sign frame)
def _key_cs(grow=0.0):
    """A bowtie (both halves) centred on a vertical seam at x = 0: narrow at the seam, wide at its ends."""
    neck, head, half, _, _ = KEY
    return poly([(0, -neck / 2 - grow), (half + grow, -head / 2 - grow), (half + grow, head / 2 + grow),
                 (0, neck / 2 + grow), (-half - grow, head / 2 + grow), (-half - grow, -head / 2 - grow)])


def _key_at(o, x, y, grow=0.0):
    cs = _key_cs(grow)
    if o == "h":
        cs = cs.rotate(90)
    return cs.translate((x, y))


def key_sockets():
    return union([slab(_key_at(k[0], *_key_xy(k), KEY[4]), -1, KEY[3] + 0.4) for k in KEYS])


def keys():
    return union([slab(_key_at(k[0], *_key_xy(k)), 0.2, KEY[3]) for k in KEYS])


def key_print():
    return slab(_key_cs(), 0, KEY[3] - 0.2)


def joint_blocks(r):
    """Blocks either side of each key on r's seams, on r's side: as deep as the keys, with a 45 deg slope back to the
    seam wall underneath, so they print face down without supports."""
    out = []
    z1 = KEY[3] + 3.5
    h = JB[1] / 2
    for o, c, t, i in KEYS:
        A, B = SEAMS[i][4], SEAMS[i][5]
        if r is not A and r is not B:
            continue
        lo = r is A                                       # r is left of / below the seam
        a, b = (c - JB[0], c) if lo else (c, c + JB[0])
        e0, e1 = (c - 0.01, c) if lo else (c, c + 0.01)
        if o == "v":
            out.append(Manifold.batch_hull([box(a, t - h, 0, b, t + h, z1), box(e0, t - h, 0, e1, t + h, z1 + JB[0])]))
        else:
            out.append(Manifold.batch_hull([box(t - h, a, 0, t + h, b, z1), box(t - h, e0, 0, t + h, e1, z1 + JB[0])]))
    return out


def _ws_cut(x, y):
    h = (WS_HEAD_D - WS_HOLE_D) / 2 / math.tan(math.radians(41))
    return cyl(WS_HOLE_D / 2, -1, TRAY_D + 1, x, y, 32) + \
        revolve([(0, TRAY_D - h), (WS_HOLE_D / 2, TRAY_D - h), (WS_HEAD_D / 2 + 0.01, TRAY_D + 0.01),
                 (0, TRAY_D + 0.01)], 48).translate((x, y, 0))


def shell(r):
    """The face (its whole outline, the front edge chamfered) and the walls (in from the outline by the lip on the
    sides that face out)."""
    skin = _chamfered(lambda c: r.cs(c), TRAY_D - SKIN_T, TRAY_D)
    wall = r.wall_cs()
    walls = slab(wall - wall.offset(-TILE_WALL, JoinType.Round), 0, TRAY_D - SKIN_T + 0.01)
    return skin + walls


_CUTS = []


def skin_cuts():
    """Everything cut through the plaque's tiles, in one piece: bullet holes, screw holes, the stencil, pin holes,
    ports, key sockets, strip notches."""
    if _CUTS:
        return _CUTS[0]
    cuts = [key_sockets()]
    for dg in DIGITS:
        for x, y in dg.pixels:
            cuts.append(cyl(BUL_HOLE_D / 2, TRAY_D - SKIN_T - 1, TRAY_D + 1, x, y))
            cuts.append(cyl(CB_R, TRAY_D - SKIN_T - 1, TRAY_D - PANEL_T, x, y))
        for x, y in dg.bosses:
            cuts.append(cyl(SKIN_SCREW_D / 2, TRAY_D - SKIN_T - 1, TRAY_D + 1, x, y, 24))
    cuts += [_ws_cut(x, y) for x, y in WS_POINTS]
    if LIT_TEXT:
        cuts.append(slab(stencil_cs(), TRAY_D - SKIN_T - 1, TRAY_D + 1))
        for x, y in STRIP_NOTCHES:
            cuts.append(box(x - TILE_WALL - 1, y - STRIP_W / 2 - 2, -1, x + TILE_WALL + 1, y + STRIP_W / 2 + 2, BACKER_T + STRIP_T + 3))
    if RAISED_TEXT:
        pins = [p for g in TEXT for p in g.pins] + rule_pins()
        cuts += [cyl(PIN_HOLE_D / 2, TRAY_D - SKIN_T - 1, TRAY_D + 1, x, y, 16) for x, y in pins]
    w = TILE_WALL + 1.0
    for i, t in PORTS:
        o, c = SEAMS[i][:2]
        if o == "v":
            cuts.append(box(c - w, t - PORT[0] / 2, -1, c + w, t + PORT[0] / 2, PORT[1]))
        else:
            cuts.append(box(t - PORT[0] / 2, c - w, -1, t + PORT[0] / 2, c + w, PORT[1]))
    for x, side in DIV_PORTS:
        y0 = Y_LB1 if side == "top" else Y_LB0 - TILE_WALL
        cuts.append(box(x - PORT[0] / 2, y0 - 1, -1, x + PORT[0] / 2, y0 + TILE_WALL + 1, PORT[1]))
    if BL_HOLE:
        x, y, side = BL_HOLE
        hole = Manifold.cylinder(TILE_WALL + 4, 4.0, circular_segments=24)
        if side == "b":
            cuts.append(hole.rotate((-90, 0, 0)).translate((x, y - TILE_WALL / 2 - 2, STRIP_ZB)))
        else:
            cuts.append(hole.rotate((0, 90, 0)).translate((x - TILE_WALL / 2 - 2, y, STRIP_ZB)))
    _CUTS.append(union(cuts))
    return _CUTS[0]


def _weeps(r):
    cuts = []
    x0, x1, y0, y1 = r.wall_box()
    if LAYOUT == "row" and "b" in r.ext:
        for x in (x0 + (x1 - x0) / 4, x0 + 3 * (x1 - x0) / 4):
            cuts.append(box(x - WEEP[0] / 2, y0 - 1, -1, x + WEEP[0] / 2, y0 + TILE_WALL + 1, WEEP[1]))
    if LAYOUT == "column" and r.kind == "tile":
        for x in (x0, x1):
            cuts.append(box(x - TILE_WALL - 1, y0 + TILE_WALL, -1, x + TILE_WALL + 1, y0 + TILE_WALL + WEEP[0], WEEP[1]))
    return cuts


def _dividers(r):
    """The light box's walls across the tile: under the text (and over the rule, on a one-band plaque)."""
    if not LIT_TEXT or r.y0 != 0 or r.kind != "tile":
        return Manifold(), []
    x0, x1, _, _ = r.wall_box()
    walls = [box(x0, Y_LB0 - TILE_WALL, 0, x1, Y_LB0, TRAY_D - SKIN_T + 0.01)]
    xm = (x0 + x1) / 2
    cuts = [box(xm - 4, Y_LB0 - TILE_WALL - 1, -1, xm + 4, Y_LB0 + 1, 3.0)]      # a weep
    if not Y_SPLIT:
        walls.append(box(x0, Y_LB1, 0, x1, Y_LB1 + TILE_WALL, TRAY_D - SKIN_T + 0.01))
    return union(walls), cuts


def tile_rect(r):
    """Any piece of the plaque but the box: shell, joint blocks, screw bosses, dividers, less the cuts."""
    m = shell(r) + union(joint_blocks(r))
    pts = SCREWS.get(r.name, []) if r.kind == "tile" else []
    m = m + union([cyl(WS_BOSS_R, 0, TRAY_D - SKIN_T + 0.01, x, y) for x, y in pts])
    div, dcuts = _dividers(r)
    m = m + div
    return m - union(_weeps(r) + dcuts + [skin_cuts() ^ r.bbox3()])


def tile(i):
    """Print it face down. Open at the back: the leads run behind the face, and screws hold it to the wall."""
    return tile_rect(TILES[i])


def all_tiles():
    return union([tile(i) for i in range(len(TILES))])


def end_caps():
    return union([tile_rect(r) for r in ENDS + ([TOP_CAP] if TOP_CAP else [])])


def wall_screws():
    out = []
    h = (WS_HEAD_D - WS_HOLE_D) / 2 / math.tan(math.radians(41))
    for x, y in WS_POINTS:
        head = revolve([(0, TRAY_D - h), (2.0, TRAY_D - h), (WS_HEAD_D / 2 - 0.2, TRAY_D - 0.05), (0, TRAY_D - 0.05)], 32)
        out.append(head.translate((x, y, 0)) + cyl(2.05, -40, TRAY_D - h + 0.1, x, y, 16))
    return union(out)


# ================================================================= controller box (core frame, then placed)
def box_cs(inset=0.0):
    return rounded_rect(inset, BOX.cw - inset, inset, BOX.ch - inset, max(BOX_R - inset, 1.0), BOX.rnd)


def _full_cs(inset=0.0):
    """The box's whole outline, lip and all, in the core frame."""
    e = set(BOX.ext)
    return rounded_rect(-LIP * ("l" in e) + inset, BOX.cw + LIP * ("r" in e) - inset, -LIP * ("b" in e) + inset,
                        BOX.ch + LIP * ("t" in e) - inset, max(BOX_R + LIP - inset, 1.0), BOX.rnd)


def inserts_xy():
    i, w, h = INSERT_IN, BOX.cw, BOX.ch
    return [(w / 2 - 28, i), (w / 2 + 28, i), (w / 2 - 28, h - i), (w / 2 + 28, h - i), (i, h / 2), (w - i, h / 2 + 34)]


def rod_holes():
    a = math.radians(BOARD_ROT)
    bx, by = BOX.board
    return [(bx + x * math.cos(a) - y * math.sin(a), by + x * math.sin(a) + y * math.cos(a)) for x, y in v2.RODS]


def _board_place(m):
    """V2's board frame (front face +Z, board at z = PCB_Z0) into the box, turned BOARD_ROT."""
    return m.translate((0, 0, BOARD_Z0 - v2.PCB_Z0)).rotate((0, 0, BOARD_ROT)).translate((*BOX.board, 0))


def _standoffs():
    return [cyl(STANDOFF_R, BOX_BACK - 0.01, BOARD_Z0, x, y, 32) - cyl(INSERT_D / 2, BOARD_Z0 - 6, BOARD_Z0 + 1, x, y, 32)
            for x, y in rod_holes()]


def _wago_x():
    return (BOX.cw / 2 - 22.0, BOX.cw / 2 + 4.0)


def _wago_holder():
    wx = _wago_x()
    x0, x1 = wx[0] - 3, wx[1] + WAGO[0] + 3
    y0, y1 = WAGO_Y0, WAGO_Y0 + WAGO[1] + 3
    blk = box(x0, y0, BOX_BACK - 0.01, x1, y1, WAGO_Z0 + 5.0)
    pockets = [box(x - 0.3, y0 - 1, WAGO_Z0, x + WAGO[0] + 0.3, WAGO_Y0 + WAGO[1] + 0.3, WAGO_Z0 + 10) for x in wx]
    return blk - union(pockets)


def _groove():
    c = box_cs(GROOVE_IN - GROOVE_W / 2) - box_cs(GROOVE_IN + GROOVE_W / 2)
    return slab(c, RIM_Z - GROOVE_D, RIM_Z + 1)


def groove_len():
    w = BOX.cw - 2 * GROOVE_IN
    h = BOX.ch - 2 * GROOVE_IN
    return 2 * (w + h) - (4 - math.pi) * max(BOX_R - GROOVE_IN, 1.0)


def _gland_cut():
    side, v = BOX.gland
    hole = Manifold.cylinder(20, v1.GLAND_HOLE_D / 2, circular_segments=48)
    spot = Manifold.cylinder(10, v1.GLAND_SPOT_R, circular_segments=48)
    if side == "r":
        return [hole.rotate((0, 90, 0)).translate((BOX.cw - 10, v, GLAND_Z)),
                spot.rotate((0, -90, 0)).translate((BOX.cw - v1.GLAND_WALL, v, GLAND_Z))]
    return [hole.rotate((-90, 0, 0)).translate((v, BOX.ch - 10, GLAND_Z)),
            spot.rotate((90, 0, 0)).translate((v, BOX.ch - v1.GLAND_WALL, GLAND_Z))]


def box_body():
    """Print it back down. The ledge round the rim leans in at 45 deg, so nothing needs supports. With a backlight,
    its walls stand in by the lip like the tiles', and a flange flares out to the plaque's outline at the front."""
    shell_ = slab(box_cs(), 0, RIM_Z)
    z_l1 = RIM_Z - LEDGE_T
    z_l0 = z_l1 - (RIM_W - BOX_WALL)
    cavity = union([slab(box_cs(BOX_WALL), BOX_BACK, z_l0 + 0.01),
                    Manifold.batch_hull([slab(box_cs(BOX_WALL), z_l0, z_l0 + 0.01), slab(box_cs(RIM_W), z_l1, z_l1 + 0.01)]),
                    slab(box_cs(RIM_W), z_l1, RIM_Z + 1)])
    if LIP:
        z_f = z_l0 - LIP - 1.0
        flare = Manifold.batch_hull([slab(box_cs(), z_f, z_f + 0.01), slab(_full_cs(), z_f + LIP, z_f + LIP + 0.01)])
        front = _chamfered(lambda c: _full_cs(c), z_f + LIP, FRONT)
        shell_ = shell_ + ((flare + front) - slab(box_cs(-0.4), RIM_Z, FRONT + 1))
    m = shell_ - cavity
    m = m + union(_standoffs() + [_wago_holder()])
    cuts = [_groove()] + _gland_cut()
    for x, y in inserts_xy():
        cuts.append(cyl(INSERT_D / 2, RIM_Z - INSERT_DEPTH, RIM_Z + 1, x, y, 32))
    for name, x in floor_entries():     # the floor's two holes, and the floor thinned round them to the glands' wall
        d = VENT_D if name == "Vent" else v1.GLAND_HOLE_D
        cuts.append(Manifold.cylinder(20, d / 2, circular_segments=48).rotate((-90, 0, 0)).translate((x, -5, ENTRY_Z)))
        cuts.append(Manifold.cylinder(10, v1.GLAND_SPOT_R, circular_segments=48).rotate((-90, 0, 0))
                    .translate((x, v1.GLAND_WALL, ENTRY_Z)))
    for x, y in BOX.screws:
        cuts.append(cyl(WS_HOLE_D / 2, -1, BOX_BACK + 1, x, y, 32))
    m = BOX.place(m - union(cuts))
    m = m + union(joint_blocks(BOX.rect))
    return m - key_sockets() if KEYS else m


def gasket():
    c = box_cs(GROOVE_IN - CORD_D / 2) - box_cs(GROOVE_IN + CORD_D / 2)
    return BOX.place(slab(c, RIM_Z - GROOVE_D, RIM_Z - GROOVE_D + CORD_D))


def standoffs():
    return [BOX.place(m) for m in _standoffs()]


def wago_holder():
    return BOX.place(_wago_holder())


def board():
    return BOX.place(_board_place(v2.pcb()))


def board_parts():
    return BOX.place(_board_place(union([v2.tb_led(), v2.tb_in(), v2.power_parts(), v2.logic_parts(), v2.xiao_socket()])))


def board_xiao():
    return BOX.place(_board_place(v2.xiao_board() + v2.xiao_metal()))


def board_screws():
    return BOX.place(union([cyl(2.75, BOARD_Z0 + v2.PCB_T, BOARD_Z0 + v2.PCB_T + 2.4, x, y, 24) for x, y in rod_holes()]))


def wagos():
    out = []
    for x in _wago_x():
        body = box(x, WAGO_Y0, WAGO_Z0, x + WAGO[0], WAGO_Y0 + WAGO[1], WAGO_Z0 + WAGO[2])
        levers = [box(x + 0.8 + 6.05 * k, WAGO_Y0 + 3, WAGO_Z0 + WAGO[2], x + 5.2 + 6.05 * k, WAGO_Y0 + WAGO[1] - 1,
                      WAGO_Z0 + WAGO[2] + 1.2) for k in range(3)]
        out.append(body + union(levers))
    return BOX.place(union(out))


def lid():
    """Print it face down. A plug locates it in the opening; the cord in the rim seals against its back."""
    plate = _chamfered(lambda c: box_cs(c), RIM_Z, FRONT)
    plug = slab(box_cs(RIM_W + 0.5), RIM_Z - LID_PLUG, RIM_Z + 0.01)
    holes = [cyl(1.7, RIM_Z - 1, FRONT + 1, x, y, 24) for x, y in inserts_xy()]
    cbs = [cyl(3.2, FRONT - 1.0, FRONT + 1, x, y, 24) for x, y in inserts_xy()]
    return BOX.place((plate + plug) - union(holes + cbs))


def lid_screws():
    return BOX.place(union([cyl(2.75, FRONT - 1.0, FRONT + 0.6, x, y, 24) + cyl(1.5, RIM_Z - 6, FRONT - 1.0, x, y, 16)
                            for x, y in inserts_xy()]))


def box_inserts():
    return BOX.place(union([cyl(INSERT_D / 2 + 0.3, RIM_Z - 5.7, RIM_Z, x, y, 24) - cyl(1.5, RIM_Z - 6, RIM_Z + 1, x, y, 16)
                            for x, y in inserts_xy()] + [cyl(INSERT_D / 2 + 0.3, BOARD_Z0 - 5.7, BOARD_Z0, x, y, 24) -
                                                         cyl(1.5, BOARD_Z0 - 6, BOARD_Z0 + 1, x, y, 16) for x, y in rod_holes()]))


def _floor_entry(m, x):
    """A part on V1's gland frame (wall z 0..wall, outside z < 0) into the floor at x, pointing down."""
    return m.rotate((-90, 0, 0)).translate((x, 0, ENTRY_Z))


def floor_gland():
    return BOX.place(_floor_entry(v1.gland(), floor_entries()[0][1]))


def side_gland():
    """The string's gland: its body and dome stick into the next tile's port (or out toward the bar)."""
    side, v = BOX.gland
    if side == "r":
        return BOX.place(v1.gland().rotate((0, -90, 0)).translate((BOX.cw, v, GLAND_Z)))
    return BOX.place(v1.gland().rotate((90, 0, 0)).translate((v, BOX.ch, GLAND_Z)))


def vent():
    cap = revolve([(0, -7.0), (6.5, -7.0), (7.5, -6.0), (7.5, -3.0), (0, -3.0)], 48)
    hx = v1.hexagon(14.0, 3.0).translate((0, 0, -3.0))
    thread = cyl(6.0, 0, v1.GLAND_WALL + VENT_NUT_T + 1.0)
    nut = v1.hexagon(VENT_NUT_AF, VENT_NUT_T).translate((0, 0, v1.GLAND_WALL))
    return BOX.place(_floor_entry(union([cap, hx, thread, nut]), floor_entries()[1][1]))


def box_wall_screws():
    return BOX.place(union([cyl(4.0, BOX_BACK, BOX_BACK + 3.0, x, y, 24) + cyl(2.05, -40, BOX_BACK, x, y, 16)
                            for x, y in BOX.screws]))


# ================================================================= cables
def cables():
    r = CABLE_D / 2
    string = union([wire(pts, r) for _, _, kind, pts in CHAIN if kind == "lead"])
    jump = union([wire(pts, r) for _, _, kind, pts in CHAIN if kind in ("jumper", "start")])
    x, _ = BOX.pt(floor_entries()[0][1], 0)
    y0 = BOX.cy0 - 16.0
    if MOUNT == "post":
        xp = PW / 2 + POST_W / 2 + 4.0
        pts = [(x, y0, ENTRY_Z), (x, y0 - 30, ENTRY_Z), (xp, y0 - 70, -12.0), (xp, -POST_SIGN_Y - 200, -12.0)]
    else:
        pts = [(x, y0, ENTRY_Z), (x, y0 - 44.0, ENTRY_Z), (x, y0 - 400.0, ENTRY_Z + 6)]
    return string, jump, wire(pts, 3.0)


# ================================================================= glow (viewer only, world frame)
HALO_BANDS = [(0.0, 5.0, 0.9), (5.0, 12.0, 0.55), (12.0, 22.0, 0.28), (22.0, 36.0, 0.1)]
WALL_BANDS = [(0.0, 10.0, 0.75), (10.0, 24.0, 0.45), (24.0, 42.0, 0.22), (42.0, 66.0, 0.08)]


def glow_face(dg):
    return to_world(slab(dg.outer.offset(-STEP, JoinType.Round), FRONT + 0.05, FRONT + 0.3))


def glow_halo(dg, band):
    a, b, _ = HALO_BANDS[band]
    ring = capsules(dg.strokes, S / 2 + b) - capsules(dg.strokes, S / 2 + a)
    if LAYOUT == "loose":
        return to_world(slab(ring, 0.1, 0.4))
    ring = ring ^ plaque_cs().offset(-1.0, JoinType.Round)
    return to_world(slab(ring, TRAY_D + 0.1, TRAY_D + 0.4))


def glow_text():
    return to_world(slab(stencil_cs(), TRAY_D - SKIN_T - 0.6, TRAY_D - 0.3))


def plaque_cs():
    return cs_union([r.cs() for r in RECTS])


def glow_wall(band):
    a, b, _ = WALL_BANDS[band]
    P = plaque_cs().offset(-LIP, JoinType.Round)
    ring = P.offset(LIP + b, JoinType.Round) - P.offset(max(a, 0.5), JoinType.Round)
    return to_world(slab(ring, 0.1, 0.4))


# ================================================================= scene
def house_wall():
    return box(-260, 0, MOUNT_Z - 420, X_TOTAL + 260, WALL_T, MOUNT_Z + Y_TOTAL + 360)


def post():
    """A 4x4 post behind the sign, from 600 mm under the ground to just over the sign's top."""
    x0 = PW / 2 - POST_W / 2
    return box(x0, -POST_SIGN_Y - 600, -POST_W, x0 + POST_W, Y_TOTAL + 20.0, 0)


def post_cap():
    """Print it in ASA: a cap for the post's end grain."""
    x0 = PW / 2 - POST_W / 2
    top = Y_TOTAL + 20.0
    base = box(x0 - 3, top - 18, -POST_W - 3, x0 + POST_W + 3, top + 4, 3)
    roof = Manifold.batch_hull([box(x0 - 3, top + 4, -POST_W - 3, x0 + POST_W + 3, top + 4.01, 3),
                                box(PW / 2 - 1, top + 22, -POST_W / 2 - 2, PW / 2 + 1, top + 22.01, -POST_W / 2 + 2)])
    inside = box(x0 - 0.3, top - 19, -POST_W - 0.3, x0 + POST_W + 0.3, top + 0.01, 0.3)
    return (base + roof) - inside


def ground():
    return box(-700, -POST_SIGN_Y - 40, -700, PW + 700, -POST_SIGN_Y, 700)


# ================================================================= checks
def _vol(a, b):
    return (a ^ b).volume()


def checks():
    bad = []
    say = lambda s: print("  " + s, file=sys.stderr)   # noqa: E731
    say(f"{CONFIG} {NUMBER!r}{' ' + repr(STREET) if STREET else ''}: {X_TOTAL:.0f} x {Y_TOTAL:.0f} mm, digits "
        f"{H:.0f} mm, {N_BUL} bullets ({', '.join(str(len(d.pixels)) for d in DIGITS)})"
        + (f", street strip {len(TEXT_PX)} px" if TEXT_PX else "") + (f", backlight {len(BACK_PX)} px" if BACK_PX else ""))
    say("pieces: " + ", ".join(f"{r.name or r.kind} {r.size()[0]:.0f}x{r.size()[1]:.0f}" for r in RECTS))
    say(f"seams {len(SEAMS)}, keys {len(KEYS)}, ports {len(PORTS)}, wall screws "
        + ", ".join(f"{k}: {len(v)}" for k, v in SCREWS.items()))
    if S / 2 - DIGIT_WALL < BUL_FLANGE_R + 0.3:
        bad.append(f"stroke {S}: a bullet's flange ({2 * BUL_FLANGE_R}) doesn't fit inside the digit's walls")
    for r in RECTS:
        w, h = r.size()
        if min(w, h) > TMAX or max(w, h) > PACK_BED - 2 * PART_GAP:
            bad.append(f"{r.name}: {w:.0f} x {h:.0f} mm won't fit a plate")
    for i, s in enumerate(SEAMS):
        if not any(k[3] == i for k in KEYS) and s[3] - s[2] > 40 and not (LIT_TEXT and s[0] == "h" and Y_SPLIT):
            msg = f"seam {s[4].name}|{s[5].name} ({s[3] - s[2]:.0f} mm) has no key"
            if s[3] - s[2] > 90:
                bad.append(msg)
            else:
                say(msg + ": both sides are screwed to the wall")
    for r in TILES:
        if not SCREWS.get(r.name):
            bad.append(f"{r.name}: no room for a wall screw")
    plaque = all_tiles() if TILES else Manifold()
    ends = end_caps() if RECTS else Manifold()
    for dg in DIGITS:
        name = f"digit {dg.k + 1} ({dg.d})"
        for i, p in enumerate(dg.pixels):
            if _seg_dist(p, dg.strokes) > 0.5:
                bad.append(f"{name}: bullet {i + 1} is off the centre line")
            for q in dg.pixels[i + 1:]:
                if math.dist(p, q) < MIN_PIX_D - 0.01:
                    bad.append(f"{name}: two bullets {math.dist(p, q):.1f} mm apart")
        d = digit_part(dg)
        if LAYOUT == "loose":
            fl = union([cyl(BUL_FLANGE_R, L_CLIP_Z - BUL_FLANGE_T - 0.5, L_CLIP_Z, x, y, 32) for x, y in dg.pixels])
            body = union([cyl(BUL_BODY_R - 0.3, L_CLIP_Z + PANEL_T + 0.2, L_CLIP_Z + BUL_BODY_L, x, y, 32) for x, y in dg.pixels])
            for nm, m in (("flange", fl), ("dome", domes(dg)), ("body", body)):
                v = _vol(m, d)
                if v > 0.05:
                    bad.append(f"{name}: a bullet's {nm} hits the channel ({v:.2f} mm3)")
            if _vol(fl.translate((0, 0, 1.0)), d) < 1.0:
                bad.append(f"{name}: the bullets' flanges don't seat on the ribs")
        else:
            fl = union([cyl(BUL_FLANGE_R, TRAY_D, TRAY_D + BUL_FLANGE_T + 0.5, x, y, 32) for x, y in dg.pixels])
            for nm, m in (("flange", fl), ("dome", domes(dg))):
                v = _vol(m, d)
                if v > 0.05:
                    bad.append(f"{name}: a bullet's {nm} hits the digit ({v:.2f} mm3)")
            v = _vol(bullets(dg), plaque)
            if v > 0.5:
                bad.append(f"{name}: the bullets hit the plaque ({v:.2f} mm3)")
            v = _vol(d, plaque)
            if v > 0.05:
                bad.append(f"{name}: the digit overlaps the plaque ({v:.2f} mm3)")
            if STYLE == "halo":
                v = _vol(halo_cap(dg), d)
                if v > 0.05:
                    bad.append(f"{name}: the halo cap's pins don't fit ({v:.2f} mm3)")
        if LAYOUT == "loose" and min(math.dist(dg.notch, p) for p in dg.pixels) - CABLE_D / 2 - 1.0 < CB_R + 0.6:
            bad.append(f"{name}: the leads' drop cuts into a bullet's rib")
        clr = L_BOSS_CLR if LAYOUT == "loose" else BOSS_PIX_CLR
        if len(dg.bosses) < N_BOSS:
            bad.append(f"{name}: only {len(dg.bosses)} bosses")
        for x, y in dg.bosses:
            if min(math.dist((x, y), p) for p in dg.pixels) < clr - 0.01:
                bad.append(f"{name}: a boss crowds a bullet")
    ls = links()
    splices = [l for l in ls if l["kind"] == "splice"]
    jumps = [l for l in ls if l["kind"] in ("jumper", "start")]
    say(f"leads: {len(ls) - len(splices) - len(jumps)} on the string's own, {len(splices)} spliced, jumpers "
        + ", ".join(f"{l['cut']:.0f}" for l in jumps) + " mm")
    cab = union([wire(pts, CABLE_D / 2 - 0.3) for _, _, kind, pts in CHAIN if kind in ("lead", "jumper")])
    if LAYOUT == "loose":
        dig = union([loose_digit(d) for d in DIGITS]) + bar()
        v = _vol(cab, dig)
        if v > 2.0:
            bad.append(f"the leads run into the channels ({v:.1f} mm3)")
        rods, spacers = loose_studs()
        v = _vol(rods + spacers, union([bullets(d) for d in DIGITS]) + cab)
        if v > 0.5:
            bad.append(f"a stud hits a bullet or a lead ({v:.1f} mm3)")
        if TEXT:
            v = _vol(raised_letters(), bar() + spacers)
            if v > 0.05:
                bad.append(f"the street's letters hit the bar ({v:.2f} mm3)")
        if _vol(dig, box_body()) > 0.05:
            bad.append("the bar hits the box")
    else:
        v = _vol(cab, plaque + ends)
        if v > 2.0:
            bad.append(f"the leads run into the tiles ({v:.1f} mm3)")
        k = keys()
        for nm, m in (("tiles", plaque), ("end caps", ends), ("box", box_body())):
            v = _vol(k, m)
            if v > 0.05:
                bad.append(f"the keys don't fit the {nm} ({v:.2f} mm3)")
        if KEYS and _vol(k.translate((0.3, 0.3, 0)), plaque + ends + box_body()) < 0.01:
            bad.append("the keys don't lock the tiles")
        if LIT_TEXT:
            st = strip_mesh("street")
            v = _vol(st, plaque)
            if v > 0.5:
                bad.append(f"the street's strip runs into the tiles ({v:.1f} mm3)")
            for t in lightbox_tiles():
                for nm, m in (("diffuser", diffuser(t)), ("backer", backer(t))):
                    v = _vol(m, plaque)
                    if v > 0.05:
                        bad.append(f"{t.name}: the {nm} doesn't fit ({v:.2f} mm3)")
            walls = slab(stencil_cs(), 1.0, TRAY_D - SKIN_T - DIFF_T - 0.1)
            v = _vol(walls, plaque)
            if v > 0.5:
                bad.append(f"a wall shows through the stencil ({v:.1f} mm3)")
        if RAISED_TEXT:
            v = _vol(raised_letters() + raised_rule(), plaque)
            if v > 0.05:
                bad.append(f"the raised letters' pins don't fit ({v:.2f} mm3)")
        if BACKLIGHT:
            v = _vol(strip_mesh("backlight"), plaque + ends + box_body())
            if v > 2.0:                                   # not the slivers where polygon corners cross
                bad.append(f"the backlight strip runs into the plaque ({v:.1f} mm3)")
        if MOUNT == "post":
            v = _vol(post(), plaque + ends + box_body())
            if v > 0.05:
                bad.append(f"the post hits the sign ({v:.1f} mm3)")
    # the box
    bx = box_body()
    inside = [board(), board_parts(), board_xiao(), wagos()]
    for nm, m in (("board", inside[0]), ("board parts", inside[1]), ("XIAO", inside[2]), ("WAGOs", inside[3]),
                  ("floor gland", floor_gland()), ("side gland", side_gland()), ("vent", vent()), ("lid", lid()),
                  ("cord", gasket())):
        v = _vol(bx, m)
        if v > 0.05:
            bad.append(f"box: the {nm} overlaps the box ({v:.2f} mm3)")
    for i, a in enumerate(inside):
        for b in inside[i + 1:]:
            if _vol(a, b) > 0.05:
                bad.append("box: two parts inside overlap")
    for nm, m in (("floor gland", floor_gland()), ("side gland", side_gland()), ("vent", vent())):
        for other in inside:
            v = _vol(m, other)
            if v > 0.05:
                bad.append(f"box: the {nm} hits a part inside ({v:.2f} mm3)")
    sg = side_gland()
    if LAYOUT != "loose":
        v = _vol(sg, plaque)
        if v > 0.05:
            bad.append(f"box: the side gland hits the next tile ({v:.2f} mm3)")
        v = _vol(sg, union([bullets(d) for d in DIGITS]))
        if v > 0.05:
            bad.append(f"box: the side gland hits a bullet ({v:.2f} mm3)")
    top = max(m.bounding_box()[5] for m in inside)
    bw = board().bounding_box()
    say(f"box: {BOX.W:.0f} x {BOX.H:.0f} mm (core {BOX.cw:.0f} x {BOX.ch:.0f}), board at y {BOX.board_y:.0f}, parts to z "
        f"{top:.1f}, lid plug at {RIM_Z - LID_PLUG:.1f}; cord {groove_len():.0f} mm")
    if RIM_Z - LID_PLUG - top < 3:
        bad.append("box: the lid's plug is close to the parts")
    if bw[3] - bw[0] > BOX.cw - 2 * RIM_W - 1.0:
        bad.append("box: the board won't pass the rim's opening")
    if _vol(bx, lid().translate((0, 0, -0.3))) < 0.05:
        bad.append("box: the lid doesn't stop on the rim")
    shadow = cs_union([m.project() for m in inside + standoffs() + [wago_holder(), floor_gland(), side_gland(), vent()]])
    for x, y in BOX.screws:
        px, py = BOX.pt(x, y)
        probe = CrossSection.circle(5.0, 32).translate((px, py))   # the head and a driver's tip, straight in from the front
        if (probe ^ shadow).area() > 0.01:
            bad.append(f"box: the back screw at ({x:.0f}, {y:.0f}) is under a part")
        if (probe - box_cs(RIM_W).translate((BOX.cx0, BOX.cy0))).area() > 0.01:
            bad.append(f"box: the back screw at ({x:.0f}, {y:.0f}) is under the rim")
    return bad




# ================================================================= parts (world frame: the viewer and the previews)
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0):
    return v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)


EX_DIG, EX_CAP, EX_BUL, EX_KEY = (0, -70, 0), (0, -120, 0), (0, -28, 0), (0, 40, 0)
EX_LID, EX_BOARD, EX_TEXT = (0, -90, 0), (0, -45, 0), (0, -50, 0)
PLAQUE_MAT = "printed_plaque" if STYLE == "face" else "printed_plaque_light"
TEXT_MAT = "printed_white" if (LAYOUT != "loose" and STYLE == "face") else "printed_dark"
STYLE_NAMES = {"face": "Face-lit", "halo": "Halo-lit"}


def describe():
    """One line on what this style is, for the viewer and the guide."""
    if LAYOUT == "loose":
        s = (f"Loose halo digits: each one a dark channel on studs {L_GAP:.0f} mm off the wall, its bullets facing the wall, "
             "standing on a bar that carries the wiring.")
        return s + (f" {STREET!r} in raised letters on the wall under the bar." if STREET else "")
    s = {"face": "White digits on a dark plaque glow through their 1 mm faces.",
         "halo": f"Dark-capped digits stand {HALO_GAP:.0f} mm off a light plaque; the light spills out round them."}[STYLE]
    if LAYOUT == "column":
        s = "Stacked, top to bottom, the box at the foot. " + s
        s += " On a 4×4 post by the drive." if MOUNT == "post" else ""
    if STREET:
        s += (f" A rule and {STREET!r} under the number, cut through the plaque as a stencil and lit from behind by a strip."
              if LIT_TEXT else f" A rule and {STREET!r} under the number in raised letters, unlit.")
    if BACKLIGHT:
        s += " A strip round the plaque's back edge, under a 12 mm lip, washes the wall round it."
    return s


def label():
    if LAYOUT == "loose":
        return "Loose digits"
    if LAYOUT == "column":
        return "On a post" if MOUNT == "post" else "Column"
    if STREET:
        return "Street, lit" if LIT_TEXT else "Street, raised"
    return STYLE_NAMES[STYLE] + (", backlit" if BACKLIGHT else "")


def build_parts():
    P = []

    def add(*a, **k):
        P.append(part(*a, **k))
    if MOUNT == "post":
        add("ground", "Ground", lambda: to_world(ground()), "ground", (0, 0, 0), "context", "The lawn by the drive.")
        add("post", "4×4 post", lambda: to_world(post()), "wood", (0, 0, 0), "context",
            "Pressure-treated, set 600 mm deep or in a post anchor. The sign screws to its face.")
    else:
        add("wall", "Wall", house_wall, "house_wall", (0, 0, 0), "context", "The house wall by the front door.")
    if LAYOUT != "loose":
        sizes = ", ".join(f"{r.size()[0]:.0f} × {r.size()[1]:.0f}" for r in TILES)
        add("tiles", "Plaque tiles", lambda: to_world(all_tiles()), PLAQUE_MAT, (0, 0, 0), "printed",
            f"{len(TILES)} tiles ({sizes} mm), {TRAY_D:.0f} mm deep, cut where they miss the digits and letters. The "
            "bullets clip into the 3 mm face from the front; their leads run behind. Print face down.", group="tiles")
        add("ends", "End caps", lambda: to_world(end_caps()), PLAQUE_MAT, (0, 0, 0), "printed",
            "Close the plaque's ends. Print face down.", group="tiles")
        add("keys", "Bowtie keys", lambda: to_world(keys()), "printed_accent", EX_KEY, "printed",
            f"{len(KEYS)} for this sign, pushed into the seams from the back. Print flat.", group="keys")
        add("wall_screws", "#8 stainless flat-head screws", lambda: to_world(wall_screws() + box_wall_screws()), "steel",
            (0, 0, 0), "bought", f"{len(WS_POINTS)} through the tiles' faces, countersunk, and 2 through the box's back, "
            "into anchors" + (" or the post." if MOUNT == "post" else "."), group="wall_screws")
        if STYLE == "face":
            add("digits", "Face-lit digits", lambda: to_world(union([digit_face_lit(d) for d in DIGITS])), "printed_white",
                EX_DIG, "printed", f"Hollow, {DD:.0f} mm deep, with a {FACE_T:.0f} mm face that glows. Three #4 × 1/2 in "
                "screws from behind the plaque hold each one. Print in white, face down.", group="digits")
        else:
            add("digits", "Halo-lit digits", lambda: to_world(union([digit_halo(d) for d in DIGITS])), "printed_white",
                EX_DIG, "printed", f"White channels on three posts, {HALO_GAP:.0f} mm off the plaque. The light bounces "
                "round inside and spills out of the gap. Print in white, face down.", group="digits")
            add("caps", "Halo caps", lambda: to_world(union([halo_cap(d) for d in DIGITS])), "printed_dark", EX_CAP,
                "printed", "The digits' dark faces, pinned on. Print face down in black or bronze.", group="caps")
        add("digit_screws", "#4 screws", lambda: to_world(union([digit_screws(d) for d in DIGITS])), "steel", (0, 0, 0),
            "bought", f"#4 × {'1/2' if STYLE == 'face' else '3/4'} in stainless pan-head sheet-metal screws, three per "
            "digit, from behind.", group="digit_screws")
    else:
        add("digits", "Loose halo digits", lambda: to_world(union([loose_digit(d) for d in DIGITS])), "printed_dark",
            EX_DIG, "printed", f"Dark channels {L_FRONT - L_GAP:.0f} mm deep, open at the back, {L_GAP:.0f} mm off the "
            "wall. The bullets clip into ribs near the back with their domes toward the wall. Print face down.",
            group="digits")
        add("bar", "Bar", lambda: to_world(bar()), "printed_dark", EX_DIG, "printed",
            f"The digits stand on it; the jumpers run inside. {len(_bar_cuts()) - 1} pieces. Print face down.", group="bar")
        add("studs", "M3 studs", lambda: to_world(loose_studs()[0]), "steel", (0, 0, 0), "bought",
            f"{len(loose_stud_points())} lengths of M3 stainless rod into the inserts, set {STUD_IN:.0f} mm into the wall "
            "in anchors or adhesive.", group="studs")
        add("spacers", "Spacers", lambda: to_world(loose_studs()[1]), "printed_dark", (0, 0, 0), "printed",
            "Printed tubes over the studs: they set the gap to the wall.", group="studs")
        add("box_screws", "#8 screws (box)", lambda: to_world(box_wall_screws()), "steel", (0, 0, 0), "bought",
            "Two through the box's back, from inside.", group="wall_screws")
    add("bullets", "12 mm WS2811 bullets (12 V)", lambda: to_world(union([bullets(d) for d in DIGITS])), "led_body",
        EX_BUL if LAYOUT != "loose" else (0, 0, 0), "bought",
        f"{N_BUL} for this sign, about {PIX_PITCH:.0f} mm apart along the centre lines.", group="bullets")
    add("domes", "Bullet domes", lambda: to_world(union([domes(d) for d in DIGITS])), "led",
        EX_BUL if LAYOUT != "loose" else (0, 0, 0), "bought", "The lit part.", group="bullets", glow=2.0)
    add("leads", "String leads", lambda: to_world(cables()[0]), "cable", (0, 0, 0), "bought",
        f"The string's own leads, {LEAD:.0f} mm between bullets.", group="cables")
    add("jumpers", "Run start and jumpers", lambda: to_world(cables()[1]), "cable_feed", (0, 0, 0), "bought",
        "3-core: the run start from the box, and a spliced jumper between digits" +
        (" and out to the strips." if (LIT_TEXT or BACKLIGHT) else "."), group="cables")
    add("supply_lead", "12 V lead", lambda: to_world(cables()[2]), "cable", (0, 0, 0), "bought",
        "2-core from the supply, with its inline fuse, up into the box's floor" + (", up the post." if MOUNT == "post" else "."),
        group="cables")
    if LIT_TEXT:
        add("diffusers", "Diffusers", lambda: to_world(union([diffuser(t) for t in lightbox_tiles()])), "printed_white",
            EX_TEXT, "printed", f"White, {DIFF_T} mm, glued behind the stencil in each tile. Print flat.", group="lightbox")
        add("backers", "Backers", lambda: to_world(union([backer(t) for t in lightbox_tiles()])), "printed_white",
            (0, 0, 0), "printed", f"White, {BACKER_T} mm, on the wall inside the light box; the strip sticks to it.",
            group="lightbox")
        add("street_strip", "Street strip", lambda: to_world(strip_mesh("street")), "strip", (0, 0, 0), "bought",
            f"12 V WS2811 strip, 60 LEDs/m, IP65: {len(TEXT_PX)} pixels ({len(TEXT_PX) * STRIP_PX:.0f} mm) across the "
            "light box, through notches in the seams.", group="street_strip")
    if RAISED_TEXT:
        add("letters", "Street letters", lambda: to_world(raised_letters() + raised_rule()), TEXT_MAT, EX_TEXT, "printed",
            (f"{len(TEXT)} letters and the rule in {len(rule_segments())} pieces, {RAISE_T:.0f} mm proud, pinned into "
             "holes in the plaque's face." if LAYOUT != "loose" else
             f"{len(TEXT)} letters, {RAISE_T_WALL:.0f} mm thick, pinned into holes drilled in the wall and set in "
             "adhesive.") + " Print face down.", group="letters")
    if BACKLIGHT:
        add("back_strip", "Backlight strip", lambda: to_world(strip_mesh("backlight")), "strip", (0, 0, 0), "bought",
            f"12 V WS2811 strip round the plaque's walls under the lip, LEDs facing out: {len(BACK_PX)} pixels, about "
            f"{len(BACK_PX) * STRIP_PX / 1000:.1f} m.", group="back_strip")
    if MOUNT == "post":
        add("post_cap", "Post cap", lambda: to_world(post_cap()), PLAQUE_MAT, (0, 0, 0), "printed",
            "Keeps the rain off the post's end grain. Print upside down.", group="post_cap")
    add("box", "Controller box", lambda: to_world(box_body()), PLAQUE_MAT if LAYOUT != "loose" else "printed_dark",
        (0, 0, 0), "printed", f"{BOX.W:.0f} × {BOX.H:.0f} mm, as deep as the digits. The V2 board on four standoffs and "
        "two WAGOs inside; a gland and a vent in its floor, a gland in its " +
        ("top" if BOX.gland[0] == "t" else "side") + " for the run start. Print it back down; ten heat-set inserts.",
        group="box")
    add("gasket", "Rim seal, 2 mm cord", lambda: to_world(gasket()), "rubber", EX_LID, "bought",
        f"2 mm silicone cord in the rim's groove, about {groove_len() + 10:.0f} mm.", group="lid")
    add("lid", "Box lid", lambda: to_world(lid()), PLAQUE_MAT if LAYOUT != "loose" else "printed_dark", EX_LID, "printed",
        "Six M3 × 10 screws into the rim's inserts. Print face down.", group="lid")
    add("lid_screws", "M3 × 10 screws", lambda: to_world(lid_screws()), "steel", EX_LID, "bought", "Stainless button heads.",
        group="lid")
    add("inserts", "M3 heat-set inserts", lambda: to_world(box_inserts()), "brass", (0, 0, 0), "bought",
        "Six in the rim, four in the standoffs.", group="box")
    add("board", "V2 control board (bullets build)", lambda: to_world(board()), "pcb", EX_BOARD, "made",
        "hardware/board-v2, built for bullets. J1 takes 12 V from the WAGOs. Only J2's DATA goes to the "
        "string: its 12 V and GND come from the WAGOs, so the lights' current never goes through the board.", group="board")
    add("board_parts", "Board parts", lambda: to_world(board_parts()), "module", EX_BOARD, "made",
        "As the board's build guide.", group="board")
    add("xiao", "XIAO ESP32-C6", lambda: to_world(board_xiao()), "pcb_black", EX_BOARD, "bought",
        "ESPHome over Thread, as the landscape lights; or Wi-Fi.", group="board")
    add("board_screws", "M3 × 6 screws", lambda: to_world(board_screws()), "steel", EX_BOARD, "bought",
        "Board to standoffs.", group="board")
    add("wagos", "WAGO 221-413 × 2", lambda: to_world(wagos()), "wago", EX_BOARD, "bought",
        "+12 V and GND: the supply in, J1, and the run start.", group="power")
    add("glands", "1/4 in NPT cable glands × 2", lambda: to_world(floor_gland() + side_gland()), "nylon", (0, 0, 0),
        "bought", "One in the floor for the 12 V lead, one for the run start.", group="entries")
    add("vent", "M12 × 1.5 breather vent", lambda: to_world(vent()), "nylon", (0, 0, 0), "bought",
        "Lets the box breathe without letting water in.", group="entries")
    # light (shown with the lights on)
    for d in DIGITS:
        if LAYOUT != "loose" and STYLE == "face":
            add(f"glow_face_{d.k}", f"Digit {d.k + 1} glow", lambda d=d: glow_face(d), "glow", EX_DIG, "glow", "",
                group=f"glow_{d.k}")
        else:
            for b in range(len(HALO_BANDS)):
                add(f"glow_halo_{d.k}_{b}", f"Digit {d.k + 1} halo", lambda d=d, b=b: glow_halo(d, b), "glow", (0, 0, 0),
                    "glow", "", group=f"glow_{d.k}")
    if LIT_TEXT:
        add("glow_text", "Street glow", glow_text, "glow", (0, 0, 0), "glow", "", group="glow_text")
    if BACKLIGHT:
        for b in range(len(WALL_BANDS)):
            add(f"glow_wall_{b}", "Backlight", lambda b=b: glow_wall(b), "glow", (0, 0, 0), "glow", "", group="glow_wall")
    return P


PARTS = build_parts()


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= power, specs
ASA_DENSITY = v1.ASA_DENSITY
W_BULLET = 0.6                                  # a 12 V WS2811 bullet at full white, about
SUPPLIES = [  # Mean Well constant-voltage, IP67. Ratings from Mean Well's datasheets: check before buying
    {"model": "LPV-20-12", "watts": 20.0, "amps": 1.67}, {"model": "LPV-35-12", "watts": 36.0, "amps": 3.0},
    {"model": "LPV-60-12", "watts": 60.0, "amps": 5.0}, {"model": "LPV-100-12", "watts": 102.0, "amps": 8.5},
]
ATM = [1, 2, 3, 4, 5, 7.5, 10, 15]
LINKS = {"designer": "sign_designer.html", "guide": "house_numbers_build_guide.html", "viewer": "viewer/index.html"}


def link(key, page):
    """LINKS are paths in out/; this is one as seen from the page at `page`, so the pages work from disk and on any host."""
    return os.path.relpath(os.path.join(OUT, LINKS[key]), os.path.dirname(page)).replace(os.sep, "/")


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def power():
    w = N_BUL * W_BULLET + (len(TEXT_PX) + len(BACK_PX)) * W_STRIP_PX
    sup = next((s for s in SUPPLIES if 0.8 * s["watts"] >= w + 1.0), SUPPLIES[-1])
    fuse = next(f for f in ATM if f >= 1.25 * sup["amps"])
    return {"watts": w, "supply": sup, "fuse": fuse, "max_watts": math.floor(0.8 * sup["watts"] - 1.0),
            "channel_watts": round(w / 3, 1)}


def print_grams(parts=None):
    out = {}
    for p in PARTS:
        if p["kind"] == "printed":
            m = parts[p["key"]] if parts else p["fn"]()
            out[p["label"]] = grams(m)
    return out


def specs(parts=None):
    pw = power()
    g = print_grams(parts)
    inch = H / 25.4
    size = f"{X_TOTAL:.0f} × {Y_TOTAL:.0f} mm"
    out = [("Number", f"{NUMBER} · {N_DIG} digit{'s' * (N_DIG > 1)} {H:.0f} mm ({inch:.0f} in) tall · {S:.0f} mm stroke")]
    if LAYOUT == "loose":
        out.append(("Layout", f"Loose on the wall · {size} with the box · digits {L_FRONT:.0f} mm off the wall"))
    else:
        out.append(("Plaque", f"{size} · {FRONT:.0f} mm off the {'post' if MOUNT == 'post' else 'wall'} · "
                              f"{len(TILES)} tiles keyed together"))
    if STREET:
        out.append(("Street", f"{STREET} · {TEXT_H:.0f} mm capitals · " + ("stencil, lit" if LIT_TEXT else "raised, unlit")))
    light = f"{N_BUL} bullets"
    if TEXT_PX:
        light += f" · {len(TEXT_PX)} strip pixels behind the street"
    if BACK_PX:
        light += f" · {len(BACK_PX)} round the edge"
    out += [("Light", f"{light} · {pw['watts']:.0f} W at full white"),
            ("Power", f"{pw['supply']['model']} with a {pw['fuse']:g} A inline fuse · capped at {pw['max_watts']} W"),
            ("Control", "V2 board · XIAO ESP32-C6 · ESPHome over Thread · a light per digit in Home Assistant"),
            ("Print", f"≈{sum(g.values()):.0f} g ASA in {len(asa_objects())} pieces")]
    return out


# ================================================================= viewer models
def cut_height():
    """A cut through as many bullets as it can: the section view."""
    ys = [y for _, y in BULLETS]
    best = max(ys, key=lambda y: sum(abs(y - q) < 4.0 for q in ys))
    return MOUNT_Z + best + 0.3


def lamps():
    """Point lights for the viewer's night view, world frame: [x, y, z, group]."""
    out = []
    for d in DIGITS:
        cx, cy = digit_centre(d.k)
        y = -(L_GAP * 0.5) if LAYOUT == "loose" else (-(FRONT + 30) if STYLE == "face" else -(TRAY_D + 14))
        out.append([cx, y, cy + MOUNT_Z, d.k, 1.4e4 if (STYLE == "face" and LAYOUT != "loose") else 2.0e4])
    if LIT_TEXT:
        out.append([(X_TILES + X_END) / 2, -(TRAY_D + 25), (Y_TEXT0 + Y_RULE1) / 2 + MOUNT_Z, N_DIG, 1.2e4])
    if BACKLIGHT:
        k = N_DIG + (1 if LIT_TEXT else 0)
        for x, y in ((X_TOTAL / 2, -30), (X_TOTAL / 2, Y_TOTAL + 30), (-30, Y_TOTAL / 2), (X_TOTAL + 30, Y_TOTAL / 2)):
            out.append([x, -12, y + MOUNT_Z, k, 0.8e4])
    return out


def views():
    xc, zc = X_TOTAL / 2, MOUNT_Z + Y_TOTAL / 2
    big = max(X_TOTAL, Y_TOTAL)
    k = min(range(N_DIG), key=lambda i: abs(digit_centre(i)[0] - xc) + abs(digit_centre(i)[1] - Y_TOTAL / 2))
    xd, yd = digit_centre(k)
    bx, by = BOX.cx0 + BOX.cw / 2, MOUNT_Z + BOX.cy0 + BOX.ch / 2
    out = {"sign": [[xc - 0.5 * big, -1.75 * big, zc + 0.35 * big], [xc, -40, zc]],
           "front": [[xc, -2.3 * big, zc], [xc, 0, zc]],
           "digit": [[xd + 230, -380, MOUNT_Z + yd - 170], [xd, -50, MOUNT_Z + yd]],
           "back": [[xc + 0.35 * big, 1.6 * big, zc + 0.3 * big], [xc, -30, zc]],
           "box": [[bx - 280, -470, by + 250], [bx, -40, by]]}
    if MOUNT == "post":
        # the toolbars cover the stage's top: aim above the column's middle so its top digit clears them
        # and stand well back: the column is a metre tall and the stage is wider than it is high
        out["sign"] = [[xc - 1.5 * big, -2.4 * big, zc + 0.45 * big], [xc, -40, zc + 0.08 * big]]
        out["front"] = [[xc, -2.9 * big, zc + 0.08 * big], [xc, 0, zc + 0.08 * big]]
    return out


def model(parts):
    m = {"key": CONFIG, "label": label(), "about": describe(), "pitch": PIX_PITCH, "cut_z": cut_height(),
         "centre": [X_TOTAL / 2, -40, MOUNT_Z + Y_TOTAL / 2], "lamps": lamps(), "views": views(),
         "groups": N_DIG + (1 if LIT_TEXT else 0) + (1 if BACKLIGHT else 0), "specs": specs(parts), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(grams(parts[key])) if p["kind"] == "printed" else None
        entry = {k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow")} | \
            {"explode": p["ex"], "grams": g, "mesh": v1.mesh_payload(parts[key])}
        if key.startswith("glow_face_"):
            entry |= {"alpha": 0.95, "digit": int(key.split("_")[2])}
        elif key.startswith("glow_halo_"):
            _, _, k, b = key.split("_")
            entry |= {"alpha": HALO_BANDS[int(b)][2], "digit": int(k)}
        elif key == "glow_text":
            entry |= {"alpha": 0.9, "digit": N_DIG}
        elif key.startswith("glow_wall_"):
            entry |= {"alpha": WALL_BANDS[int(key.split("_")[2])][2], "digit": N_DIG + (1 if LIT_TEXT else 0)}
        m["parts"].append(entry)
    return m


def write_viewer(models, path, inline=True):
    """The viewer page. inline: the models go in the page (one file, opens from disk); else it fetches
    models/<key>.json beside it (the published gallery)."""
    gallery = {"styles": [{"key": m["key"], "label": m["label"]} for m in models],
               "inline": {m["key"]: m for m in models} if inline else None}
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*GALLERY_JSON*/null" in tpl
    html = tpl.replace("/*GALLERY_JSON*/null", json.dumps(gallery, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__DESIGNER_URL__", link("designer", path)).replace("__GUIDE_URL__", link("guide", path))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(html)
    if not inline:
        d = os.path.join(os.path.dirname(path), "models")
        os.makedirs(d, exist_ok=True)
        for m in models:
            with open(os.path.join(d, f"{m['key']}.json"), "w") as fh:
                json.dump(m, fh, separators=(",", ":"), ensure_ascii=False)
    print(f"  wrote {os.path.relpath(path, HERE)} ({os.path.getsize(path) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")


def write_asa_config():
    """Bambu's ASA profile laid over the P2S project settings: the eave lights' file, copied."""
    if not os.path.exists(ASA_CONFIG):
        import shutil
        shutil.copy(os.path.join(HERE, "..", "eave-lights", "bambu_p2s_asa.config"), ASA_CONFIG)
        print(f"  wrote {os.path.basename(ASA_CONFIG)}", file=sys.stderr)


def _fits(objs):
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    sizes = []
    for _, m, *_ in objs:
        b = m.bounding_box()
        sizes.append((b[3] - b[0], b[4] - b[1]))
    return M._pack(sizes, M.BED, PART_GAP)[1] == 1


def _fill(title, colour, objs):
    """Greedy: as many of objs on each plate as fit."""
    plates, cur, first = [], [], 1
    for i, o in enumerate(objs):
        if cur and not _fits(cur + [o]):
            plates.append((title, colour, first, i, cur))
            cur, first = [], i + 1
        cur.append(o)
    if cur:
        plates.append((title, colour, first, len(objs), cur))
    return plates


def asa_groups():
    """[(title, colour, [(name, manifold as printed)])]."""
    plaque = "dark grey" if STYLE == "face" else "light grey"
    if LAYOUT == "loose":
        plaque = "black"
    G = []
    if LAYOUT != "loose":
        G.append(("Tiles", plaque, [(r.name, face_down(tile_rect(r))) for r in TILES]))
        G.append(("End caps and keys", plaque, [(r.name, face_down(tile_rect(r))) for r in ENDS + ([TOP_CAP] if TOP_CAP else [])]
                  + [(f"Key {i + 1}", key_print()) for i in range(len(KEYS))]))
        G.append(("Digits", "white", [(f"Digit {d.k + 1} ({d.d})", face_down(digit_part(d))) for d in DIGITS]))
        if STYLE == "halo":
            G.append(("Halo caps", "black", [(f"Cap {d.k + 1} ({d.d})", face_down(halo_cap(d))) for d in DIGITS]))
    else:
        G.append(("Digits", plaque, [(f"Digit {d.k + 1} ({d.d})", face_down(loose_digit(d))) for d in DIGITS]))
        G.append(("Bar and spacers", plaque, [(f"Bar {i + 1}", face_down(bar_segment(i))) for i in range(len(_bar_cuts()) - 1)]
                  + [(f"Spacer {i + 1}", loose_spacer_print()) for i in range(len(loose_stud_points()))]))
    if LIT_TEXT:
        G.append(("Diffusers and backers", "white", [(f"Diffuser {t.name}", diffuser(t)) for t in lightbox_tiles()] +
                  [(f"Backer {t.name}", backer(t)) for t in lightbox_tiles()]))
    if RAISED_TEXT:
        tcol = "white" if TEXT_MAT == "printed_white" else "black"
        objs = [(f"Letter {i + 1} {g.ch if g.ch.isalnum() else 'mark'}", face_down(raised_letter(g))) for i, g in enumerate(TEXT)]
        objs += [(f"Rule {i + 1}", face_down(raised_rule_piece(cs, p))) for i, (cs, p) in enumerate(rule_segments())]
        G.append(("Street letters", tcol, objs))
    if MOUNT == "post":
        G.append(("Post cap", plaque, [("Post cap", face_down(post_cap()))]))
    G.append(("Controller box", plaque, [("Controller box", box_body())]))
    G.append(("Box lid", plaque, [("Box lid", face_down(lid()))]))
    return G


def asa_objects():
    return [o for _, _, objs in asa_groups() for o in objs]


def asa_plates():
    out = []
    for title, colour, objs in asa_groups():
        for t, c, a, b, cur in _fill(title, colour, objs):
            n = f"{t} {a}" + (f"-{b}" if b != a else "") if len(objs) > len(cur) else t
            out.append((f"{n} ({c} ASA)", cur))
    return [(f"{i + 1} {name}", objs) for i, (name, objs) in enumerate(out)]


def asa_path():
    return os.path.join(OUT, f"house_numbers_{NUMBER}_{CONFIG}_asa.3mf")


# ================================================================= fit samples (PLA; the default sign's settings)
SAMPLE_W, SAMPLE_H = 100.0, 84.0


class Sample:
    """A straight 70 mm stroke: two bullets, two bosses. Not part of the sign."""
    def __init__(self, cx, cy, loose=False):
        self.k, self.d = -1, "-"
        self.strokes = [([(cx - 35.0, cy), (cx + 35.0, cy)], False)]
        self.pixels = place_pixels(self.strokes)
        self.outer = capsules(self.strokes, S / 2)
        self.inner = capsules(self.strokes, S / 2 - DIGIT_WALL)
        b = self.outer.bounds()
        self.bx, self.by = (b[0], b[2]), (b[1], b[3])
        if loose:
            self.notch = (cx, cy)
            self.bosses = boss_points(self.strokes, self.pixels, 2, L_BOSS_R, L_BOSS_CLR, [(self.notch, 12.0)])
        else:
            self.bosses = boss_points(self.strokes, self.pixels, 2)


def _sample_tile(rect, pixels=(), bosses=(), key_x=None, screws=(), extra=()):
    """A small tile like the plaque's: shell, bullet holes, a key socket on the seam at key_x."""
    m = shell(rect)
    ky = SAMPLE_H - 18.0
    if key_x is not None:
        lo = abs(rect.x1 - key_x) < 1e-6
        a, b = (key_x - JB[0], key_x) if lo else (key_x, key_x + JB[0])
        e0, e1 = (key_x - 0.01, key_x) if lo else (key_x, key_x + 0.01)
        h = JB[1] / 2
        m = m + Manifold.batch_hull([box(a, ky - h, 0, b, ky + h, KEY[3] + 3.5), box(e0, ky - h, 0, e1, ky + h, KEY[3] + 3.5 + JB[0])])
    m = m + union([cyl(WS_BOSS_R, 0, TRAY_D - SKIN_T + 0.01, x, y) for x, y in screws])
    cuts = list(extra)
    if key_x is not None:
        cuts.append(slab(_key_at("v", key_x, ky, KEY[4]), -1, KEY[3] + 0.4))
    for x, y in pixels:
        cuts.append(cyl(BUL_HOLE_D / 2, TRAY_D - SKIN_T - 1, TRAY_D + 1, x, y))
        cuts.append(cyl(CB_R, TRAY_D - SKIN_T - 1, TRAY_D - PANEL_T, x, y))
    for x, y in bosses:
        cuts.append(cyl(SKIN_SCREW_D / 2, TRAY_D - SKIN_T - 1, TRAY_D + 1, x, y, 24))
    cuts += [_ws_cut(x, y) for x, y in screws]
    return m - union(cuts)


def fit_plates():
    """PLA, before printing a sign. Plate 1: two sample tiles that key together, a face-lit sample stroke over one and a
    halo sample with its cap over the other. Plate 2: the street: a stencil sample with its diffuser and backer, and a
    raised letter that pins into it. Plate 3: a loose channel with its spacers. Plates 4 and 5: the box and its lid."""
    W, Hs = SAMPLE_W, SAMPLE_H
    a, b = Sample(W / 2, 40.0), Sample(1.5 * W, 40.0)
    ta = _sample_tile(Rect(0, W, 0, Hs, "ltb", ("bl", "tl"), 4.0), a.pixels, a.bosses, W, [(W / 2, Hs - 14)])
    tb = _sample_tile(Rect(W, 2 * W, 0, Hs, "rtb", ("br", "tr"), 4.0), b.pixels, b.bosses, W, [(1.5 * W, Hs - 14)])
    # the street: "BA" at the default size, stencilled, and an "R" raised beside it on pins
    gB, gA = Glyph("B", 8.0, 14.0), Glyph("A", 0, 14.0)
    gA = Glyph("A", gB.x1 + TEXT_GAP, 14.0)
    st = cs_union([gB.cut, gA.cut])
    sw = gA.x1 + 10.0
    gR = Glyph("R", sw + 6.0, 14.0)
    tw = gR.x1 + 8.0
    rect = Rect(0, tw, 0, Hs, "lrtb", ("bl", "br", "tl", "tr"), 4.0)
    stencil_tile = _sample_tile(rect, screws=[(sw - 3.0, Hs - 12)],
                                extra=[slab(st, TRAY_D - SKIN_T - 1, TRAY_D + 1)] +
                                [cyl(PIN_HOLE_D / 2, TRAY_D - SKIN_T - 1, TRAY_D + 1, x, y, 16) for x, y in gR.pins])
    inner = CrossSection.square((sw - 2 * TILE_WALL - 1.0, Hs - 2 * TILE_WALL - 1.0)).translate((TILE_WALL + 0.5, TILE_WALL + 0.5))
    diff = slab(inner - CrossSection.circle(WS_BOSS_R + 0.6, 32).translate((sw - 3.0, Hs - 12)), 0, DIFF_T)
    letter = slab(gR.outer, TRAY_D, TRAY_D + RAISE_T) + union([cyl(PIN_D / 2, TRAY_D - PIN_L, TRAY_D + 0.01, x, y, 16) for x, y in gR.pins])
    ls = Sample(60.0, 40.0, loose=True)
    return [
        ("1 Fit samples (white PLA)", [
            ("Sample tile A", face_down(ta)), ("Sample tile B", face_down(tb)),
            ("Face-lit sample", face_down(digit_face_lit(a))), ("Halo sample", face_down(digit_halo(b))),
            ("Halo cap sample", face_down(halo_cap(b))), ("Key A", key_print()), ("Key B", key_print())]),
        ("2 Street samples (white PLA)", [
            ("Stencil tile", face_down(stencil_tile)), ("Diffuser", diff), ("Backer", slab(inner, 0, BACKER_T)),
            ("Raised letter", face_down(letter))]),
        ("3 Loose channel sample (white PLA)", [
            ("Loose channel", face_down(loose_digit(ls))), ("Spacer A", loose_spacer_print()), ("Spacer B", loose_spacer_print())]),
        ("4 Controller box", [("Controller box", box_body())]),
        ("5 Box lid", [("Box lid", face_down(lid()))]),
    ]


# ================================================================= sections (for the build guide's drawings)
def section_pixel():
    """The bullet whose stroke runs most nearly across (left to right): a cut through it shows the channel's profile."""
    best = None
    for dg in DIGITS:
        for p in dg.pixels:
            seg, d0 = None, 1e9
            for pts, closed in dg.strokes:
                pp = pts + [pts[0]] if closed else pts
                for a, b in zip(pp, pp[1:]):
                    d = _seg_dist(p, [([a, b], False)])
                    if d < d0:
                        seg, d0 = (a, b), d
            (ax, ay), (bx, by) = seg
            n = math.hypot(bx - ax, by - ay) or 1.0
            score = abs(bx - ax) / n
            if best is None or score > best[0] + 0.02:
                best = (score, dg, p)
    return best[1], best[2]


def _slice_x(parts, px):
    out = {}
    for name, m in parts:
        if m.is_empty():
            continue
        cs = m.rotate((0, -90, 0)).slice(px + 0.01)      # x becomes z, so the slice is the plane x = px
        polys = [[(-u, v) for u, v in poly] for poly in cs.to_polygons()]
        if polys:
            out[name] = polys
    return out


def section():
    """A cut across a stroke through one bullet: the plane x = px in the sign frame. Each part's polygons as (z, y) in
    mm: z out from the wall, y up."""
    dg, (px, py) = section_pixel()
    near = lambda pts: any(abs(x - px) < 60 for x, _, _ in pts)   # noqa: E731
    lead = union([wire(pts, CABLE_D / 2) for _, _, kind, pts in CHAIN if kind in ("lead", "jumper", "start") and near(pts)])
    if LAYOUT == "loose":
        rods, spacers = loose_studs()
        parts = [("wall", box(px - 10, -200, -WALL_T, px + 10, Y_TOTAL + 200, 0)), ("digit", loose_digit(dg)),
                 ("bar", bar()), ("bullet", bullets(dg)), ("dome", domes(dg)), ("lead", lead), ("stud", rods), ("spacer", spacers)]
    else:
        t = tile_at(px, py)
        parts = [("wall", post() if MOUNT == "post" else box(px - 10, -200, -WALL_T, px + 10, Y_TOTAL + 200, 0)),
                 ("tile", tile_rect(t)), ("digit", digit_part(dg)), ("bullet", bullets(dg)), ("dome", domes(dg)),
                 ("lead", lead)]
        if STYLE == "halo":
            parts.append(("cap", halo_cap(dg)))
        if BACKLIGHT:
            parts.append(("strip", strip_mesh("backlight")))
    return {"px": px, "py": py, "digit": dg.k, "parts": _slice_x(parts, px), "y_range": [dg.by[0] - 40, dg.by[1] + 40]}


def section_street():
    """A cut through the street's first letter's stem: the light box (stencil) or a raised letter's pins."""
    if not TEXT or LAYOUT == "loose":
        return None
    g = TEXT[0]
    px = (g.pins[0][0] if RAISED_TEXT else g.strokes[0][0][0][0])
    t = tile_at(px, (Y_TEXT0 + Y_TEXT1) / 2)
    parts = [("wall", box(px - 10, -200, -WALL_T, px + 10, Y_TOTAL + 200, 0)), ("tile", tile_rect(t))]
    if LIT_TEXT:
        parts += [("diffuser", diffuser(t)), ("backer", backer(t)), ("strip", strip_mesh("street"))]
    else:
        parts += [("letter", raised_letters() + raised_rule())]
    return {"px": px, "parts": _slice_x(parts, px), "y_range": [0, Y_RULE1 + G_RULE]}


# ================================================================= previews
COLORS = {"printed_white": "#f1efe9", "printed_plaque": "#3a3e42", "printed_plaque_light": "#d8d3c8",
          "printed_dark": "#2a2724", "printed_accent": "#c98a3a", "house_wall": "#b9b2a6", "steel": "#9aa0a6",
          "led_body": "#d8d8d2", "led": "#fff6dc", "pcb": "#1f5a40", "pcb_black": "#1d1f1e", "module": "#2d4a6b",
          "cable": "#26282a", "cable_feed": "#4a4f55", "rubber": "#151515", "brass": "#c9a24a", "wago": "#e9ecef",
          "nylon": "#202020", "strip": "#e8e4d8", "wood": "#8a6a48", "ground": "#7d8f62", "cut": "#c7cbd0"}


def render_previews(parts, shared=False):
    """preview_<config>_sign.png and _back.png; with shared, the box, a tile from behind and the fit samples too."""
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    def shot(name, items, cam, size=(1400, 1000), bg="#eef0ea"):
        pl = pv.Plotter(window_size=size)
        pl.set_background(bg)
        for m, mat, op in items:
            if m.is_empty():
                continue
            pl.add_mesh(to_pv(m), color=COLORS[mat], opacity=op, smooth_shading=True, split_sharp_edges=True, specular=0.25)
        pl.camera_position = cam
        pl.screenshot(os.path.join(OUT, f"preview_{name}.png"))
        pl.close()
        print(f"  wrote out/preview_{name}.png", file=sys.stderr)

    xc, zc = X_TOTAL / 2, MOUNT_Z + Y_TOTAL / 2
    big = max(X_TOTAL, Y_TOTAL)

    def scene(context=True):
        return [(parts[p["key"]], p["mat"], 1) for p in PARTS
                if p["kind"] != "glow" and (context or p["kind"] != "context")]
    if LAYOUT == "column":
        cam = [(xc - 0.75 * big, -1.25 * big, zc + 0.12 * big), (xc, -40, zc - 40), (0, 0, 1)]
        size = (1000, 1300)
    else:
        cam = [(xc - 0.5 * X_TOTAL, -1.45 * X_TOTAL, zc + 0.4 * X_TOTAL), (xc, -40, zc - 20), (0, 0, 1)]
        size = (1600, 900)
    shot(f"{CONFIG}_sign", scene(), cam, size=size)
    back = [i for i in scene(False) if i[1] not in ("printed_white",) or LAYOUT == "loose"]
    if LAYOUT == "column":
        bcam = [(xc + 0.6 * big, 1.1 * big, zc + 0.15 * big), (xc, -30, zc), (0, 0, 1)]
    else:
        bcam = [(xc + 0.45 * X_TOTAL, 1.3 * X_TOTAL, zc + 0.4 * X_TOTAL), (xc, -30, zc - 20), (0, 0, 1)]
    shot(f"{CONFIG}_back", [i for i in back if i[1] not in ("wood", "ground")], bcam, size=size)
    if not shared:
        return
    # the box (sign frame: looking at its front, +y up)
    bx, by = BOX.cx0 + BOX.cw / 2, BOX.cy0 + BOX.ch / 2
    inside = [(box_body(), PLAQUE_MAT, 1), (board(), "pcb", 1), (board_parts(), "module", 1),
              (board_xiao(), "pcb_black", 1), (wagos(), "wago", 1), (floor_gland() + side_gland(), "nylon", 1),
              (vent(), "nylon", 1), (gasket(), "rubber", 1), (box_inserts(), "brass", 1), (board_screws(), "steel", 1)]
    shot("box_open", inside, [(bx - 140, by - 160, 430), (bx, by, 30), (0, 1, 0)], size=(1000, 1200))
    shot("box_closed", [(box_body(), PLAQUE_MAT, 1), (lid(), PLAQUE_MAT, 1), (lid_screws(), "steel", 1),
                        (floor_gland() + side_gland(), "nylon", 1), (vent(), "nylon", 1)],
         [(bx + 260, by - 330, 360), (bx, by - 20, 30), (0, 1, 0)], size=(1000, 1100))
    # the first tile from behind, with its bullets and leads
    t = TILES[0]
    dgs = [d for d in DIGITS if t.has(*d.pixels[0])]
    lead = union([wire(pts, CABLE_D / 2) for _, _, kind, pts in CHAIN if kind == "lead" and
                  all(t.has(x, y) for x, y, _ in pts)])
    sk = [(tile_rect(t), PLAQUE_MAT, 1), (union([bullets(d) for d in dgs]), "led_body", 1), (lead, "cable", 1),
          (union([digit_screws(d) for d in dgs]), "steel", 1)]
    xm, ym = (t.x0 + t.x1) / 2, (t.y0 + t.y1) / 2
    shot("tile_back", sk, [(xm + 200, ym - 240, -560), (xm, ym, 20), (0, 1, 0)], size=(1300, 1100))
    # the fit samples, assembled
    fp = fit_plates()
    W, Hs = SAMPLE_W, SAMPLE_H
    a, b = Sample(W / 2, 40.0), Sample(1.5 * W, 40.0)
    objs = dict(fp[0][1])
    fs = [(face_down(objs["Sample tile A"]), PLAQUE_MAT, 1), (face_down(objs["Sample tile B"]), "printed_plaque_light", 1),
          (digit_face_lit(a), "printed_white", 1), (digit_halo(b), "printed_white", 1), (halo_cap(b), "printed_dark", 1),
          (bullets(a) + bullets(b), "led_body", 1),
          (slab(_key_at("v", W, Hs - 18.0), 0.2, KEY[3]), "printed_accent", 1)]
    shot("fit", fs, [(W - 90, Hs / 2 + 190, 330), (W, Hs / 2, 20), (0, 1, 0)], size=(1300, 900))


# ================================================================= the gallery: every style, each in its own process
GALLERY = [
    ("face", []),
    ("halo", ["--style", "halo"]),
    ("street-lit", ["--street", "BIRCH LANE", "--backlight"]),
    ("street-raised", ["--street", "BIRCH LANE", "--street-style", "raised", "--style", "halo"]),
    ("post", ["--layout", "column", "--mount", "post"]),
    ("loose", ["--layout", "loose", "--street", "BIRCH LANE"]),
]


def plan():
    """The sign from the front, for the guide's drawings: its pieces, digits, bullets, letters and the chain, in mm."""
    r1 = lambda v: round(float(v), 1)  # noqa: E731
    pts = lambda P: [[r1(p[0]), r1(p[1])] for p in P]  # noqa: E731
    strk = lambda S_: [[pts(p), c] for p, c in S_]  # noqa: E731
    rects = [BOX.rect] + ([TOP_CAP] if TOP_CAP else []) + TILES + ENDS
    chain2 = []
    for a, b, kind, P in CHAIN:
        q = [P[0]] + [p for o, p in zip(P, P[1:]) if math.dist(o[:2], p[:2]) > 0.5]
        chain2.append([a, b, kind, pts(q)])
    out = {"rects": [[r1(r.x0), r1(r.y0), r1(r.x1), r1(r.y1), r.kind, r.name] for r in rects],
           "digits": [{"k": d.k, "d": d.d, "strokes": strk(d.strokes), "pixels": pts(d.pixels)} for d in DIGITS],
           "order": ORDER, "s": S, "text": [strk(g.strokes) for g in TEXT], "text_s": TEXT_S,
           "rule": [r1(v) for v in RULE] + [r1(RULE_T)] if RULE else None, "chain": chain2,
           "text_px": pts(TEXT_PX), "back_px": pts(BACK_PX), "size": [r1(X_TOTAL), r1(Y_TOTAL)],
           "ymin": r1(min(0.0, BOX.rect.y0)), "post": MOUNT == "post", "layout": LAYOUT}
    if LAYOUT == "loose":
        out["bar"] = [r1(BAR_X0), r1(BAR_Y0), r1(BAR_X1), r1(BAR_Y1)]
        out["bar_cuts"] = [r1(x) for x in _bar_cuts()]
        out["notches"] = [pts([d.notch])[0] for d in DIGITS]
    return out


def guide_data(parts):
    """What the build guide needs from this style: counts, the chain, sections, the box's inside."""
    pw = power()
    return {
        "config": CONFIG, "label": label(), "about": describe(), "layout": LAYOUT, "style": STYLE, "mount": MOUNT,
        "street": STREET, "street_style": STREET_STYLE if STREET else None, "backlight": BACKLIGHT,
        "number": NUMBER, "h": H, "s": S, "n_bul": N_BUL, "per_digit": [len(d.pixels) for d in CHAIN_DIGITS],
        "order": ORDER, "text_px": len(TEXT_PX), "back_px": len(BACK_PX), "n_pix": N_PIX,
        "size": [X_TOTAL, Y_TOTAL], "tiles": [[r.name, r.kind] + list(r.size()) for r in RECTS],
        "n_keys": len(KEYS), "n_ws": len(WS_POINTS), "links": links(), "power": pw, "specs": specs(parts),
        "groove": groove_len(), "box": [BOX.W, BOX.H, BOX.gland[0]], "studs": len(loose_stud_points()) if LAYOUT == "loose" else 0,
        "letters": len(TEXT), "rule_pieces": len(rule_segments()), "bar_pieces": len(_bar_cuts()) - 1 if LAYOUT == "loose" else 0,
        "section": section(), "section_street": section_street(), "asa": os.path.basename(asa_path()),
        "plates": [n for n, _ in asa_plates()], "grams": print_grams(parts),
        "partitions": partitions(), "plan": plan(), "front": L_FRONT if LAYOUT == "loose" else FRONT,
        "stud_len": STUD_IN + (L_FRONT - L_FACE - L_BOSS_L) + INSERT_DEPTH - 1.0,
    }


def partitions():
    """Home Assistant lights: one per digit (named in reading order), the street and the backlight: [name, from, to]."""
    out, i = [], 0
    for k in ORDER:
        n = len(DIGITS[k].pixels)
        out.append([f"Digit {k + 1}", i, i + n - 1])
        i += n
    if TEXT_PX:
        out.append(["Street", i, i + len(TEXT_PX) - 1])
        i += len(TEXT_PX)
    if BACK_PX:
        out.append(["Backlight", i, i + len(BACK_PX) - 1])
        i += len(BACK_PX)
    return sorted(out, key=lambda r: (not r[0].startswith("Digit"), r[0]))


def run_one(dump_dir, previews=True, shared=False):
    """This process's style: the checks, its viewer model, its print file, its previews and the guide's data."""
    parts = build()
    m = model(parts)
    os.makedirs(dump_dir, exist_ok=True)
    with open(os.path.join(dump_dir, f"{CONFIG}.json"), "w") as fh:
        json.dump(m, fh, separators=(",", ":"), ensure_ascii=False)
    with open(os.path.join(dump_dir, f"{CONFIG}.guide.json"), "w") as fh:
        json.dump(guide_data(parts), fh, separators=(",", ":"), ensure_ascii=False)
    write_asa_config()
    v1.write_3mf(asa_plates(), asa_path(), ASA_CONFIG)
    if shared:
        v1.write_3mf(fit_plates(), os.path.join(OUT, "house_numbers_pla_fit_check.3mf"), PLA_CONFIG)
    if previews:
        render_previews(parts, shared)
    return parts, m


def gallery():
    import subprocess
    dump = os.path.join(OUT, "styles")
    procs = []
    for i, (key, args) in enumerate(GALLERY):
        cmd = [sys.executable, os.path.abspath(__file__), "--dump", dump] + args + \
              [a for a in sys.argv[1:] if a not in ("--gallery",)] + (["--shared"] if i == 0 else [])
        procs.append((key, subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True)))
    bad = False
    configs = []
    for key, p in procs:
        _, err = p.communicate()
        print(f"== {key}\n{err}", file=sys.stderr, end="")
        bad |= p.returncode != 0
    if bad:
        raise SystemExit("a style failed its checks")
    for key, args in GALLERY:
        configs.append(json.load(open(os.path.join(dump, f"{_config_of(args)}.json"))))
    write_viewer(configs, os.path.join(OUT, "viewer", "index.html"), inline=False)
    write_viewer(configs[:1], os.path.join(OUT, "house_numbers_viewer.html"), inline=True)
    guides = [json.load(open(os.path.join(dump, f"{_config_of(args)}.guide.json"))) for _, args in GALLERY]
    write_designer(os.path.join(OUT, "sign_designer.html"), guides)
    write_bom(guides)
    if os.path.exists(os.path.join(HERE, "build_guide.py")):
        import build_guide
        build_guide.write(sys.modules[__name__], guides, os.path.join(OUT, LINKS["guide"]))
    for viewer in ("viewer/index.html", "house_numbers_viewer.html"):   # last: they list the print files and BOM
        v1.add_downloads(os.path.join(OUT, viewer), OUT)


# ================================================================= bill of materials
STYLE_NAMES_G = {"row-face": "Face-lit", "row-halo": "Halo-lit", "row-face-street-stencil-backlight": "Street, lit",
                 "row-halo-street-raised": "Street, raised", "column-face-post": "On a post",
                 "loose-street-raised": "Loose digits"}


def bom_rows():
    import csv
    return list(csv.DictReader(open(os.path.join(HERE, "bom.csv"), encoding="utf-8")))


def style_tags(g):
    """bom.csv's styles column: which rows a style's sign needs."""
    t = {"all"}
    if g["layout"] == "loose":
        t.add("loose")
    else:
        t |= {g["style"], "post" if g["mount"] == "post" else "wall"}
    if g["street"]:
        t.add("street-lit" if g["street_style"] == "stencil" else "street-raised")
    if g["backlight"]:
        t.add("backlight")
    return t


def bom_qty(r, g):
    """A bom.csv row's quantity for one style's sign (guide_data), or None if it doesn't need it."""
    if not set(r["styles"].split()) & style_tags(g):
        return None
    n_tiles = sum(1 for _, kind, *_ in g["tiles"] if kind == "tile")
    n_strips = (1 if g["text_px"] else 0) + (1 if g["back_px"] else 0)
    key = r["key"]
    if key == "strip":
        m = (g["text_px"] + g["back_px"]) * STRIP_PX / 1000
        return f"{math.ceil((m + 0.2) * 2) / 2:g} m"
    if key == "stud":
        return f"{g['studs']} × {g['stud_len']:.0f} mm ({math.ceil(g['studs'] * g['stud_len'] / 100) / 10:g} m)"
    if key == "strip_ends":
        return str(2 * n_strips)
    if key == "jumper":
        mm = sum(l["cut"] or 0 for l in g["links"] if l["kind"] != "start")
        return f"{math.ceil(mm / 100) / 10:g} m"
    per = {"sign": 1, "digit": len(g["number"]), "bullet": g["n_bul"], "tile": n_tiles, "stud": g["studs"],
           "strip_px": g["text_px"] + g["back_px"]}[r["per"]]
    head, _, unit = r["qty"].partition(" ")
    try:
        q = float(head) * per
    except ValueError:
        return r["qty"]
    return f"{q:g}" + (f" {unit}" if unit else "")


def write_bom(guides):
    rows = bom_rows()
    cell = lambda s: str(s).replace("|", "\\|")  # noqa: E731
    names = [STYLE_NAMES_G.get(g["config"], g["config"]) for g in guides]
    md = ["# Lit house numbers: bill of materials", "",
          "Generated by `house_numbers.py` from `bom.csv` and the model, for the gallery's six styles: "
          f"{guides[0]['number']!r}, {guides[0]['h']:.0f} mm (6 in) digits, and BIRCH LANE where there's a street name. "
          "The sign designer works out the counts for your own number. Prices are rough, in US dollars.", "",
          "## Printed (ASA)", "", "| Part | " + " | ".join(names) + " |", "| --- |" + " ---: |" * len(guides)]
    parts = []
    for g in guides:
        for k in g["grams"]:
            if k not in parts:
                parts.append(k)
    for k in parts:
        md.append(f"| {k} | " + " | ".join(f"{g['grams'][k]:.0f} g" if k in g["grams"] else "—" for g in guides) + " |")
    md.append("| **Total** | " + " | ".join(f"**{sum(g['grams'].values()) / 1000:.2f} kg**" for g in guides) + " |")
    md += ["", "| Power | " + " | ".join(f"{g['power']['watts']:.0f} W, {g['power']['supply']['model']}, "
                                          f"{g['power']['fuse']:g} A fuse" for g in guides) + " |", "",
           "## Bought", "", "| Item | What to get | " + " | ".join(names) + " | ≈ each | Where | Notes |",
           "| --- | --- |" + " ---: |" * len(guides) + " ---: | --- | --- |"]
    for r in rows:
        q = [bom_qty(r, g) for g in guides]
        if not any(q):
            continue
        md.append(f"| {cell(r['item'])} | {cell(r['spec'])} | " + " | ".join(cell(x) if x else "—" for x in q) +
                  f" | {'$' + r['approx_usd'] if r['approx_usd'] else ''} | {cell(r['where'])} | {cell(r['notes'])} |")
    md.append("")
    with open(os.path.join(OUT, "bom.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print("  wrote out/bom.md", file=sys.stderr)


# ================================================================= the sign designer
STUD_LEN = STUD_IN + (L_FRONT - L_FACE - L_BOSS_L) + INSERT_DEPTH - 1.0   # a loose digit's M3 rod, wall to insert


def designer_data(guides):
    """What the designer page needs: the glyphs, the layout rules' constants, supplies, and the gallery's styles (their
    sizes and grams, which it scales to estimate a print). Keep its JavaScript in step with the layout code above."""
    per = {"face": {}, "halo": {}, "cap": {}}
    for d in "0123456789":
        dg = Digit(0, d)
        per["face"][d] = round(grams(digit_face_lit(dg)), 1)
        per["halo"][d] = round(grams(digit_halo(dg)), 1)
        per["cap"][d] = round(grams(halo_cap(dg)), 1)
    r4 = lambda v: round(v, 4)  # noqa: E731
    glyph = lambda strk: [[[[r4(u), r4(v)] for u, v in pts], closed] for pts, closed in strk]  # noqa: E731
    c = {"width_ratio": WIDTH_RATIO, "gap_ratio": GAP_RATIO, "gap_v": GAP_V, "loose_gap": LOOSE_GAP, "lip": 12.0,
         "margin_ratio": 0.2, "margin_min": 28.0, "box_core_w": BOX_CORE_W, "end_w0": END_W0, "box_r": BOX_R,
         "end_r": END_R, "tmax": TMAX, "bed": PACK_BED, "gap": PART_GAP, "min_pix_d": MIN_PIX_D, "tile_wall": TILE_WALL,
         "jb": JB[1], "lb_div": LB_DIV, "box_h2_min": BOARD_Y_MIN + 42.6 + BOX_WALL + 5.0, "box_hc": 175.0,
         "box_lh": 180.0, "box_gap": BOX_GAP, "gland_side_y": GLAND_SIDE_Y, "bar_h": BAR_H, "strip_px": STRIP_PX,
         "strip_t": STRIP_T, "w_bullet": W_BULLET, "w_strip_px": W_STRIP_PX, "digit_wall": DIGIT_WALL,
         "flange_r": BUL_FLANGE_R, "lead_slack": LEAD_SLACK, "lead_z": 2 * (TAIL_Z - 0.5 - CABLE_Z), "front": FRONT,
         "l_front": L_FRONT, "post_w": POST_W, "post_sign_y": POST_SIGN_Y, "h0": H, "s0": S, "stud_len": STUD_LEN,
         "groove": round(groove_len() + 10, -1), "text": {"h": 0.34, "s": 0.13, "s_min": 6.0, "gap": 0.16, "space": 0.42,
         "rule": 1.25, "g_text": 0.12, "g_rule": 0.16, "pad": 0.1, "l_gap": 0.06, "bar_over": 0.1}}
    styles = []
    for g in guides:
        styles.append({k: g[k] for k in ("config", "label", "layout", "style", "mount", "street", "street_style",
                                         "backlight", "number", "h", "size", "box", "grams", "letters", "studs",
                                         "bar_pieces", "n_keys")})
    return {"glyphs": {d: glyph(g) for d, g in GLYPHS.items()},
            "letters": {ch: [r4(w), glyph(strk)] for ch, (w, strk) in LETTERS.items()},
            "c": c, "grams": per, "supplies": SUPPLIES, "atm": ATM, "styles": styles,
            "gallery": [[k, a] for k, a in GALLERY]}


def write_designer(path, guides):
    tpl = open(os.path.join(HERE, "designer_template.html")).read()
    assert "/*DESIGNER_JSON*/null" in tpl
    html = tpl.replace("/*DESIGNER_JSON*/null", json.dumps(designer_data(guides), separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__VIEWER__", link("viewer", path)).replace("__GUIDE__", link("guide", path))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


def _config_of(args):
    """A style's CONFIG key, as its process will name it."""
    a = list(args)
    get = lambda n, d: a[a.index(n) + 1] if n in a else d   # noqa: E731
    lay, sty, mnt = get("--layout", "row"), get("--style", "face"), get("--mount", "wall")
    st, ss, bl = get("--street", ""), get("--street-style", "stencil"), "--backlight" in a
    if lay == "loose":
        ss = "raised"
    return "-".join([lay] + ([sty] if lay != "loose" else []) + (["post"] if mnt == "post" else []) +
                    ([f"street-{ss}"] if st else []) + (["backlight"] if bl else []))


if __name__ == "__main__":
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    if problems:
        sys.exit(1)
    if "--gallery" in sys.argv:
        gallery()
    elif "--dump" in sys.argv:
        run_one(_arg("--dump", OUT, str), "--no-previews" not in sys.argv, "--shared" in sys.argv)
    else:
        parts, m = run_one(os.path.join(OUT, "styles"), "--no-previews" not in sys.argv, True)
        write_viewer([m], os.path.join(OUT, "house_numbers_viewer.html"), inline=True)
        v1.add_downloads(os.path.join(OUT, "house_numbers_viewer.html"))
