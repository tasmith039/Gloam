"""
Post cap light - concept model.

A lit cap for the posts of a fence, a deck's rail or a gate: a square lantern that sits on top of a 4x4 or 6x6 post,
glowing out through a translucent band, with four downlights under its overhang that throw light down the post's faces
and out onto the path. Each cap holds five 12 V WS2811 bullets, the eave lights' 12 mm pixels, clipped into 12 mm holes
as the eave caps hold them: four in the overhang's underside, dome down, and one in the middle, dome up into the
lantern. The caps chain from post to post on 3-core cable, and the eave lights' controller box (the V2 board, bullets
build) runs the chain from the 12 V run.

The bullets are IP68 and the joints between posts are waterproof plugs, so the cap isn't sealed: it sheds rain, and
whatever gets in drains out of the bottom. It does cover the post's end grain, which is what a post cap is for.

Printed (ASA; PLA first to check the fits):
  base    - a skirt over the post's top, a plate on its end grain with the four downlights' holes, and a shroud round
            the overhang that hides the domes from the side. Screws down into the post. Print it plate down.
  riser   - the chamber over the base: room for the bullets' bodies and the leads. Its deck takes the lantern's bullet
            and a groove for the lantern. Print it deck down.
  lantern - a thin square cup in white or natural ASA, closed at the top: the glow. Print it top down.
  roof    - a hipped cap with a drip groove under its eaves, hollow over the lantern. Print it upright.
  Four M3 rods from heat-set inserts in the base's corners run up through the riser's corners and the roof's, with
  acorn nuts on top: the lantern is clamped between the deck and the roof.
Bought: five 12 V WS2811 bullets a post (cut from a string of 50 with 4 in leads), a pair of 3-pin waterproof pigtails
and a 3-core link cable a post, M3 rod, inserts, acorn nuts, two #8 screws, and the eave lights' controller box. See
bom.csv.

Parametric: the post and the fence.
    ../../.venv/bin/python post_cap.py                    # a 4x4 post (89 mm, 3.5 in), 1.1 m up, posts 1.8 m apart
    ../../.venv/bin/python post_cap.py --post 140         # a 6x6 post (5.5 in)
    ../../.venv/bin/python post_cap.py --quick            # checks only

Frames: "cap": the post's top at z = 0, the post's axis on x = y = 0, +Y toward the path (the front), -Y the face the
cables come up. "world": Z up, the ground at z = 0, the fence along X, the first post at x = 0, its top POST_H up.

Run:   ../../.venv/bin/python post_cap.py  ->  out/post_cap_viewer.html, out/fence_planner.html,
       out/post_cap_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
"""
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
EAVE_DIR = os.path.normpath(os.path.join(HERE, "..", "eave-lights"))
sys.path[:0] = [V1_DIR, V2_DIR, EAVE_DIR]
import spotlight as v1  # noqa: E402  shapes, wires, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the heat-set insert's hole
import eave_lights as eave  # noqa: E402  the bullet's hole and clips, and the controller box
from spotlight import box, wire  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the post
POST = _arg("--post", 89.0)          # across the post: a 4x4 is 3.5 in (89 mm), a 6x6 5.5 in (140 mm). Measure yours
POST_CLR = 1.0                       # each side, between the post and the skirt
POST_H = _arg("--height", 1100.0)    # the post's top above the ground
SPACING = _arg("--spacing", 1800.0)  # post to post, centre to centre

# ================================================================= the base (cap frame)
SKIRT_T, SKIRT_H = 3.0, 45.0         # the skirt round the post's top: wall, and how far down it reaches
PLATE_T = 3.0                        # the plate on the post's end grain, z = 0 .. PLATE_T
OVERHANG = 26.0                      # the shroud's outside, out from the post's faces
SHROUD_T, SHROUD_DROP = 2.4, 18.0    # the shroud round the overhang: wall, and how far it hangs under the plate
W = POST + 2 * OVERHANG              # the cap's outside, square
SKIRT_O = POST / 2 + POST_CLR + SKIRT_T
SHROUD_I = W / 2 - SHROUD_T
ANNULUS = SHROUD_I - SKIRT_O         # the overhang's gap, skirt to shroud: the downlights' recess
BUL_R = SKIRT_O + ANNULUS / 2        # the downlights, out from the post's axis
SLOT_W = 14.0                        # the cables' slot in the skirt's back wall: two 5 mm cables side by side
CABLE_D = eave.CABLE_D               # 5.0: 3-core, about 20 AWG
CABLE_Y = -(POST / 2 + CABLE_D / 2)  # the cables' centre line up the post's back face
SCREW_XY = (20.0, 20.0)              # two #8 screws into the end grain, on a diagonal
SCREW_D, SCREW_HEAD_D = 4.6, 9.0     # #8 (4.2 mm) flat head, 82 deg
ROD_C = W / 2 - 7.0                  # the four rods, in the corners
BOSS_R, BOSS_H = 5.0, 12.0           # under the plate in each corner, for an M3 insert
INSERT_D, INSERT_DEPTH = v2.INSERT_D, 8.0
WEEP_D = 3.0

# the bullets: the eave caps' 12 mm hole, in 1.5 mm of plastic, a counterbore behind for the spring clips
BUL_HOLE_D = eave.BUL_HOLE_D         # 12.0
BUL_BODY_R, BUL_BODY_L = eave.BUL_BODY_R, eave.BUL_BODY_L      # 5.5, 30
BUL_FLANGE_R, BUL_FLANGE_T = eave.BUL_FLANGE_R, eave.BUL_FLANGE_T
BUL_DOME_R = eave.BUL_DOME_R         # 5.5
PANEL_T = eave.PANEL_T               # 1.5
CLIP_CB_R = eave.CLIP_CB_R           # 7.75
DOWN = [(0.0, -BUL_R), (BUL_R, 0.0), (0.0, BUL_R), (-BUL_R, 0.0)]  # chain order: back, right, front, left
DOME_Z = -(BUL_FLANGE_T + BUL_DOME_R / 2)   # a downlight's glow, where the dome is widest

# ================================================================= the riser, the lantern, the roof
RISER_WALL = 2.4
RISER_H = 44.0                       # plate top to deck top: the bullets' 30 mm bodies and their leads' bends
DECK_T = 3.0
Z_DECK = PLATE_T + RISER_H           # the deck's top
COLUMN = 14.0                        # the riser's corners are solid this far in, round the rods
LANTERN_IN = 18.0                    # the lantern stands in from the riser's sides by this
LW = W - 2 * LANTERN_IN              # the lantern, square
LANTERN_T, LANTERN_TOP = 1.2, 1.2    # three lines of a 0.4 mm nozzle: thin enough to glow evenly
LANTERN_H = 60.0
GROOVE_D, GROOVE_CLR = 1.0, 0.25     # the lantern stands in a groove in the deck, and in a pocket in the roof
Z_LANTERN0 = Z_DECK - GROOVE_D
Z_LANTERN1 = Z_LANTERN0 + LANTERN_H
ROOF_OUT = 5.0                       # the roof's eaves past the riser's sides
RW = W + 2 * ROOF_OUT
ROOF_EAVE = 6.0                      # the eaves' edge, upright
ROOF_SLOPE = 30.0                    # degrees
ROOF_Z0 = Z_LANTERN1 - 1.5           # the roof's underside: the lantern's top 1.5 mm up in its pocket
ROOF_RISE = math.tan(math.radians(ROOF_SLOPE)) * RW / 2
ROOF_SHELL = 3.0
DRIP = (3.5, 2.0, 1.5)               # a drip groove under the eaves: in from the edge, wide, deep
UP_XY = (0.0, 0.0)                   # the lantern's bullet, dome up

# the rods: M3 stainless, an insert in each of the base's corners, an acorn nut on the roof
NUT_H, WASHER = 6.0, (7.0, 0.5)      # M3 acorn nut's height; washer's diameter and thickness


def roof_z(x, y):
    """The roof's top surface over (x, y)."""
    return ROOF_Z0 + ROOF_EAVE + (RW / 2 - max(abs(x), abs(y))) * math.tan(math.radians(ROOF_SLOPE))


SPOT_Z = roof_z(ROD_C, ROD_C) - 2.0  # a flat spot face for each acorn nut
ROD_Z0 = PLATE_T - 6.0
ROD_Z1 = SPOT_Z + WASHER[1] + NUT_H - 1.0
ROD_L = math.ceil(ROD_Z1 - ROD_Z0)

# ================================================================= the light and the chain
POST_PIX = 5                         # four downlights and the lantern
LANTERN_PIX = POST_PIX - 1           # the lantern's bullet is the last of each post's five
BULLET_W = 0.6                       # a 12 V WS2811 bullet at full white: 0.2 W a colour (eave-lights)
BULLET_LM = 6.0                      # and its light, mixed from RGB: about 10 lm/W. Check yours
LANTERN_TX = 0.5                     # what 1.2 mm of white or natural ASA lets through, near enough
SUPPLY_V = 12.0
OHM_M = {18: 0.0210, 20: 0.0333, 22: 0.0530, 16: 0.0132, 14: 0.00829}   # a core's resistance, ohm/m
AMPS = {22: 3.0, 20: 5.0, 18: 7.0, 16: 10.0, 14: 15.0}                  # what a core takes, bundled
LINK_AWG = 18                        # the links between posts
FEED_AWG = 18                        # the run start, the box to the first post (the eave box's 3-core)
FAR_AWG = 14                         # a second feed to the last post, 2-core, along the fence
LINK_SLACK = 0.6                     # m: each link climbs into two caps
FEED_M = 2.0                         # m: the box to the first post's cap
POSTS = int(_arg("--posts", 8))      # the planner's default fence
CAP = 1.0                            # the firmware's power cap, as a fraction of every bullet at full white
DROP_MAX = 0.10                      # more than 10 % down the chain and the far caps look dimmer and pinker
POOL_LUX = 0.5                       # the pool on the path: where it gets this much
EYE_LUX_STEP = 0.01                  # m: the line out from the post is measured in these steps
LUX_OUT = 5.0                        # m, as far as that
SHADE_FULL = math.degrees(math.atan((ANNULUS / 2 - BUL_DOME_R) / (SHROUD_DROP + DOME_Z)))   # the shroud starts to
SHADE_CUT = math.degrees(math.atan((ANNULUS / 2 + BUL_DOME_R) / (SHROUD_DROP + DOME_Z)))    # hide the dome; hides it

# the Procession effect: a glow walks along the fence post by post
PROC_S = 1.2                         # s from one post to the next
PROC_GLOW = 0.25                     # what every post keeps while the glow is elsewhere
PROC_W = 0.7                         # the glow's width, in posts
PROC_LAG = 0.35                      # the downlights follow the lantern by this much of a post


# ================================================================= helpers
def rrect(w, h, r):
    return CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def sq(w):
    return CrossSection.square((w, w), center=True)


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if ms else Manifold()


def compose(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.compose(ms) if ms else Manifold()


def pyramid(w0, z0, w1, z1):
    """A square frustum: w0 across at z0, w1 at z1."""
    return Manifold.batch_hull([slab(sq(w0), z0, z0 + 0.01), slab(sq(max(w1, 0.02)), z1 - 0.01, z1)])


def corners(c):
    return [(sx * c, sy * c) for sx in (-1, 1) for sy in (-1, 1)]


def ring_sq(wo, wi, z0, z1):
    return slab(sq(wo), z0, z1) - slab(sq(wi), z0 - 1, z1 + 1)


# ================================================================= printed
def base():
    """Print it plate down (its top face on the bed): the skirt, the shroud and the corner bosses stand up from it."""
    plate = slab(rrect(W, W, 4.0), 0.0, PLATE_T)
    shroud = slab(rrect(W, W, 4.0) - rrect(W - 2 * SHROUD_T, W - 2 * SHROUD_T, 2.0), -SHROUD_DROP, 0.01)
    skirt = slab(sq(2 * SKIRT_O) - sq(POST + 2 * POST_CLR), -SKIRT_H, 0.01)
    bosses = [cyl(BOSS_R, -BOSS_H, 0.01, x, y, 32) for x, y in corners(ROD_C)]
    fill = [slab(sq(BOSS_R * 2).translate((x, y)), -BOSS_H, 0.01) ^ slab(rrect(W, W, 4.0), -BOSS_H, 0.01)
            for x, y in corners(ROD_C + BOSS_R)]                     # each boss runs into the shroud's corner
    m = union([plate, shroud, skirt] + bosses + fill)
    cuts = []
    for x, y in DOWN:
        cuts += [cyl(BUL_HOLE_D / 2, -1, PLATE_T + 1, x, y, 64), cyl(CLIP_CB_R, PANEL_T, PLATE_T + 1, x, y, 64)]
    cuts += [cyl(INSERT_D / 2, PLATE_T - INSERT_DEPTH, PLATE_T + 1, x, y, 32) for x, y in corners(ROD_C)]
    for s in (-1, 1):                                                # the end grain's screws, countersunk
        x, y = s * SCREW_XY[0], s * SCREW_XY[1]
        cuts += [cyl(SCREW_D / 2, -1, PLATE_T + 1, x, y, 32),
                 Manifold.cylinder(SCREW_HEAD_D / 2 / math.tan(math.radians(41)), 0.0, SCREW_HEAD_D / 2 + 0.6,
                                   circular_segments=32).translate((x, y, PLATE_T - SCREW_HEAD_D / 2 / math.tan(math.radians(41))))]
    # the cables: a slot up the skirt's back wall, and through the plate into the chamber
    cuts.append(box(-SLOT_W / 2, -SKIRT_O - 1, -SKIRT_H - 1, SLOT_W / 2, -POST / 2 - POST_CLR + 0.01, 0.01))
    cuts.append(box(-SLOT_W / 2, -SKIRT_O - 2.5, -1, SLOT_W / 2, -POST / 2 + 3.0, PLATE_T + 1))
    # weep holes: whatever water gets into the chamber drains into the overhang and out
    cuts += [cyl(WEEP_D / 2, -1, PLATE_T + 1, x, y, 16) for x, y in
             ((40.0, -BUL_R), (-40.0, BUL_R), (BUL_R, 40.0), (-BUL_R, -40.0))]
    return m - union(cuts)


def riser():
    """Print it deck down. Solid corners round the rods; the lantern's bullet in the deck's middle, its clips'
    counterbore underneath; a groove round the deck's top for the lantern."""
    walls = slab(rrect(W, W, 4.0) - rrect(W - 2 * RISER_WALL, W - 2 * RISER_WALL, 2.0), PLATE_T, Z_DECK)
    deck = slab(rrect(W, W, 4.0), Z_DECK - DECK_T, Z_DECK)
    cols = [slab(sq(COLUMN).translate((sx * (W / 2 - COLUMN / 2 - 0.5), sy * (W / 2 - COLUMN / 2 - 0.5))), PLATE_T, Z_DECK)
            for sx in (-1, 1) for sy in (-1, 1)]
    m = union([walls, deck] + cols) ^ slab(rrect(W, W, 4.0), PLATE_T - 1, Z_DECK + 1)
    x, y = UP_XY
    cuts = [cyl(BUL_HOLE_D / 2, Z_DECK - DECK_T - 1, Z_DECK + 1, x, y, 64),
            cyl(CLIP_CB_R, Z_DECK - DECK_T - 1, Z_DECK - PANEL_T, x, y, 64),
            ring_sq(LW + 2 * GROOVE_CLR, LW - 2 * LANTERN_T - 2 * GROOVE_CLR, Z_DECK - GROOVE_D, Z_DECK + 1)]
    cuts += [cyl(1.8, PLATE_T - 1, Z_DECK + 1, x, y, 24) for x, y in corners(ROD_C)]
    off = LW / 2 + 5.0                                              # weep holes outside the lantern
    cuts += [cyl(WEEP_D / 2, Z_DECK - DECK_T - 1, Z_DECK + 1, x, y, 16) for x, y in
             ((30.0, off), (-30.0, -off), (off, -30.0), (-off, 30.0))]
    return m - union(cuts)


def lantern():
    """White or natural ASA, 1.2 mm: print it top down, three lines to a wall, 100 % infill on the top."""
    outer = slab(sq(LW), Z_LANTERN0, Z_LANTERN1)
    inner = slab(sq(LW - 2 * LANTERN_T), Z_LANTERN0 - 1, Z_LANTERN1 - LANTERN_TOP)
    return outer - inner


def roof():
    """Print it upright, on its underside. The hollow over the lantern has 45 deg sides, so it needs no support."""
    eaves = slab(rrect(RW, RW, 3.0), ROOF_Z0, ROOF_Z0 + ROOF_EAVE)
    top = pyramid(RW, ROOF_Z0 + ROOF_EAVE, 0.0, ROOF_Z0 + ROOF_EAVE + ROOF_RISE) ^ slab(rrect(RW, RW, 3.0), ROOF_Z0, 999)
    m = eaves + top
    wi = LW - 2 * LANTERN_T - 2.0
    shell_in = pyramid(RW - 2 * ROOF_SHELL / math.sin(math.radians(90 - ROOF_SLOPE)), ROOF_Z0 + ROOF_EAVE - 0.01,
                       0.0, ROOF_Z0 + ROOF_EAVE + ROOF_RISE - ROOF_SHELL / math.cos(math.radians(ROOF_SLOPE)))
    hollow = pyramid(wi, ROOF_Z0 - 1, 0.0, ROOF_Z0 - 1 + wi / 2) ^ (shell_in + slab(sq(RW), ROOF_Z0 - 2, ROOF_Z0 + ROOF_EAVE))
    pocket = slab(sq(LW + 2 * GROOVE_CLR), ROOF_Z0 - 1, ROOF_Z0 + 1.5)
    drip = slab(rrect(RW - 2 * DRIP[0], RW - 2 * DRIP[0], 2.0) - rrect(RW - 2 * DRIP[0] - 2 * DRIP[1],
                                                                       RW - 2 * DRIP[0] - 2 * DRIP[1], 1.0),
                ROOF_Z0 - 1, ROOF_Z0 + DRIP[2])
    cuts = [hollow, pocket, drip]
    for x, y in corners(ROD_C):
        cuts += [cyl(1.8, ROOF_Z0 - 1, 999, x, y, 24), cyl(WASHER[0] / 2 + 1.0, SPOT_Z, 999, x, y, 32)]
    return m - union(cuts)


# ================================================================= bought
def rods():
    return union([cyl(1.5, ROD_Z0, ROD_Z1, x, y, 16) for x, y in corners(ROD_C)])


def nuts():
    out = []
    for x, y in corners(ROD_C):
        out += [cyl(WASHER[0] / 2, SPOT_Z, SPOT_Z + WASHER[1], x, y, 24),
                cyl(2.75, SPOT_Z + WASHER[1], SPOT_Z + WASHER[1] + 2.4, x, y, 6),
                Manifold.sphere(2.75, 16).translate((x, y, SPOT_Z + WASHER[1] + 2.4)).scale((1, 1, 1))]
    return union(out)


def inserts():
    return union([cyl(INSERT_D / 2 + 0.3, PLATE_T - 5.7, PLATE_T, x, y, 24) - cyl(1.5, PLATE_T - 6, PLATE_T + 1, x, y, 16)
                  for x, y in corners(ROD_C)])


def screws():
    out = []
    for s in (-1, 1):
        x, y = s * SCREW_XY[0], s * SCREW_XY[1]
        h = SCREW_HEAD_D / 2 / math.tan(math.radians(41))
        out += [Manifold.cylinder(h, 1.0, SCREW_HEAD_D / 2, circular_segments=24).translate((x, y, PLATE_T - h)),
                cyl(2.1, PLATE_T - 50.0, PLATE_T - h + 0.01, x, y, 16)]
    return union(out)


def down_bodies():
    out = []
    for x, y in DOWN:
        out += [cyl(BUL_FLANGE_R, -BUL_FLANGE_T, 0.0, x, y, 32), cyl(BUL_BODY_R, 0.0, BUL_BODY_L, x, y, 32)]
    return union(out)


def _dome(x, y, z, up):
    d = Manifold.sphere(BUL_DOME_R, 32).scale((1, 1, 5.5 / BUL_DOME_R))
    d = d ^ (box(-8, -8, 0, 8, 8, 8) if up else box(-8, -8, -8, 8, 8, 0))
    return d.translate((x, y, z))


def down_domes():
    return union([_dome(x, y, -BUL_FLANGE_T, False) for x, y in DOWN])


def up_body():
    x, y = UP_XY
    return cyl(BUL_FLANGE_R, Z_DECK, Z_DECK + BUL_FLANGE_T, x, y, 32) + cyl(BUL_BODY_R, Z_DECK - BUL_BODY_L, Z_DECK, x, y, 32)


def up_dome():
    return _dome(*UP_XY, Z_DECK + BUL_FLANGE_T, True)


PLUG_IN = (-16.0, -34.0, 9.0)        # the incoming pigtail's plug, lying in the chamber
PLUG_OUT = (16.0, -34.0, 9.0)


def plugs():
    """The two waterproof 3-pin plugs, mated: the link in, and the link out."""
    out = []
    for (x, y, z), s in ((PLUG_IN, -1), (PLUG_OUT, 1)):
        out.append(Manifold.cylinder(34.0, 6.0, circular_segments=24).rotate((0, 90, 0)).translate((x - 17.0, y, z)))
    return union(out)


def leads():
    """The bullets' own leads, in chain order: the incoming plug, the four downlights round from the back, the
    lantern, the outgoing plug."""
    t = BUL_BODY_L
    pts = [(PLUG_IN[0] + 17.0, PLUG_IN[1], PLUG_IN[2]), (6.0, -BUL_R + 8.0, t - 6.0), (0.0, -BUL_R, t + 1.5),
           (0.0, -BUL_R, t + 6.0), (BUL_R * 0.7, -BUL_R * 0.7, t + 9.0), (BUL_R, 0.0, t + 6.0), (BUL_R, 0.0, t + 1.5),
           (BUL_R, 0.0, t + 6.0), (BUL_R * 0.7, BUL_R * 0.7, t + 9.0), (0.0, BUL_R, t + 6.0), (0.0, BUL_R, t + 1.5),
           (0.0, BUL_R, t + 6.0), (-BUL_R * 0.7, BUL_R * 0.7, t + 9.0), (-BUL_R, 0.0, t + 6.0), (-BUL_R, 0.0, t + 1.5),
           (-BUL_R, 0.0, t + 6.0), (-24.0, 0.0, 12.0), (-6.0, 0.0, Z_DECK - BUL_BODY_L - 3.0),
           (0.0, 0.0, Z_DECK - BUL_BODY_L - 0.5), (6.0, 0.0, Z_DECK - BUL_BODY_L - 3.0), (20.0, -16.0, 12.0),
           (PLUG_OUT[0] - 17.0, PLUG_OUT[1], PLUG_OUT[2])]
    return wire(pts, 1.6, 10)


def cap_cables(down=120.0):
    """The two links, up the post's back face side by side, through the slot and the plate, to their plugs."""
    out = []
    for s, (px, py, pz) in ((-1, PLUG_IN), (1, PLUG_OUT)):
        x = s * CABLE_D * 0.7
        out.append(wire([(x, CABLE_Y, -down), (x, CABLE_Y, -6.0), (x, CABLE_Y + 2.0, PLATE_T + 4.0),
                         (px + s * 17.0, py, pz)], CABLE_D / 2, 12))
    return union(out)


# ================================================================= the fence and the garden (world)
N_SCENE = 4
RAIL = (38.0, 89.0)                  # a 2x4 on edge, between the posts
RAILS_Z = (250.0, POST_H - 200.0)    # the rails' bottoms
PICKET = (19.0, 70.0, 30.0)          # thick, wide, gap
PICKET_TOP = POST_H - SKIRT_H - 80.0


def post_x(k):
    return k * SPACING


def to_world(m, k):
    return m.translate((post_x(k), 0.0, POST_H))


def ground():
    x0, x1 = -2600.0, post_x(N_SCENE - 1) + 2600.0
    return box(x0, -2400, -40, x1, 2600, 0)


def path():
    x0, x1 = -2600.0, post_x(N_SCENE - 1) + 2600.0
    return box(x0, 450, -2, x1, 1350, 6)


def posts():
    return union([box(post_x(k) - POST / 2, -POST / 2, -40, post_x(k) + POST / 2, POST / 2, POST_H) for k in range(N_SCENE)])


def rails():
    out = []
    for k in range(N_SCENE - 1):
        x0, x1 = post_x(k) + POST / 2, post_x(k + 1) - POST / 2
        out += [box(x0, -RAIL[0] / 2, z, x1, RAIL[0] / 2, z + RAIL[1]) for z in RAILS_Z]
    return union(out)


def pickets():
    out = []
    y1 = -RAIL[0] / 2
    for k in range(N_SCENE - 1):
        x0, x1 = post_x(k) + POST / 2 + 8, post_x(k + 1) - POST / 2 - 8
        n = int((x1 - x0 + PICKET[2]) // (PICKET[1] + PICKET[2]))
        span = n * PICKET[1] + (n - 1) * PICKET[2]
        xs = x0 + (x1 - x0 - span) / 2
        for i in range(n):
            x = xs + i * (PICKET[1] + PICKET[2])
            out.append(box(x, y1 - PICKET[0], 120, x + PICKET[1], y1, PICKET_TOP))
    return union(out)


BOX_AT = (SPACING / 2, 520.0)        # the controller box on the back of the pickets: x, its centre's height


def box_to_world(m):
    """The eave lights' box frame (back on the wall at z = 0, +Y up, +Z out) onto the back of the pickets."""
    return m.rotate((90, 0, 0)).translate((BOX_AT[0], -RAIL[0] / 2 - PICKET[0], BOX_AT[1]))


def links():
    """The cables in the world: from the box to the first cap, then cap to cap along the top rail's top."""
    rt = RAILS_Z[1] + RAIL[1] + CABLE_D / 2
    out = []
    xs = CABLE_D * 0.7
    yb = CABLE_Y
    for k in range(N_SCENE - 1):
        a, b = post_x(k), post_x(k + 1)
        out.append(wire([(a + xs, yb, POST_H - 120.0), (a + xs, yb, rt), (a + POST / 2 + 3, yb, rt),
                         (a + POST / 2 + 3, 0.0, rt), (b - POST / 2 - 3, 0.0, rt), (b - POST / 2 - 3, yb, rt),
                         (b - xs, yb, rt), (b - xs, yb, POST_H - 120.0)], CABLE_D / 2, 10))
    # the run start: from the box's floor, down and along the pickets' back to the first post
    bx = BOX_AT[0] - eave.BOX_WI / 2 + 80.0
    by = -RAIL[0] / 2 - PICKET[0] - 30.0
    bz = BOX_AT[1] - eave.BOX_HI / 2 - eave.BOX_WALL
    out.append(wire([(bx, by, bz), (bx, by, bz - 120.0), (POST / 2 + 40.0, by, bz - 120.0), (POST / 2 + 40.0, yb - 10, rt - 40),
                     (-xs, yb, rt - 40), (-xs, yb, POST_H - 120.0)], CABLE_D / 2, 10))
    return union(out)


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, post=None):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["post"] = post                         # which post's light it is, for the effects
    return p


def every(fn):
    return lambda: compose([to_world(fn(), k) for k in range(N_SCENE)])


def build_parts():
    pl = fence_plan()
    out = [
        part("ground", "Ground", ground, "lawn", (0, 0, 0), "context", "The lawn."),
        part("path", "Path", path, "gravel", (0, 0, 0), "context", "A gravel path along the fence."),
        part("posts", "Posts", posts, "wood", (0, 0, 0), "context", f"{POST:.0f} mm posts, {POST_H / 1000:.2f} m up."),
        part("rails", "Rails", rails, "wood", (0, 0, 0), "context", "Rails."),
        part("pickets", "Pickets", pickets, "wood_light", (0, 0, 0), "context", "Pickets."),
        part("box", "Controller (eave lights' box)", lambda: box_to_world(union([eave.box_body(), eave.lid()])),
             "printed_light", (0, -120, 0), "bought",
             "The eave lights' controller box on the back of the fence: the V2 board in its bullets build, the 12 V "
             "bus and the fuses. Its own build guide has it.", "box"),
        part("box_glands", "Controller (eave lights' box)", lambda: box_to_world(union([eave.glands(), eave.vent()])),
             "nylon", (0, -120, 0), "bought", None, "box"),
        part("links", "Link cables", links, "cable", (0, 0, 0), "bought",
             f"3-core {LINK_AWG} AWG with waterproof 3-pin plugs, cap to cap along the top rail: "
             f"{SPACING / 1000 + LINK_SLACK:.1f} m each.", "cable"),
        part("cap_cables", "Link cables", every(cap_cables), "cable", (0, 0, 0), "bought", None, "cable"),
        part("base", "Base", every(base), "printed_dark", (0, 0, 0), "printed",
             "A skirt over the post's top, the plate on its end grain with the four downlights' holes, and the shroud "
             "that hides their domes from the side. Two screws into the end grain. Print it plate down.", "base"),
        part("screws", "#8 × 2 in screws", every(screws), "steel", (0, 0, 70), "bought",
             "Two, stainless, through the plate into the post's end grain.", "base"),
        part("inserts", "M3 inserts", every(inserts), "brass", (0, 0, 70), "bought", None, "rods"),
        part("down_bodies", "Downlights (bullets)", every(down_bodies), "led_body", (0, 0, 0), "bought",
             "Four 12 mm WS2811 bullets, dome down, in the overhang: the shroud round them hides the domes, so the "
             "light goes down the post and onto the path.", "down"),
        part("leads", "The bullets' leads", every(leads), "cable", (0, 0, 120), "bought", None, "down"),
        part("plugs", "Pigtail plugs", every(plugs), "nylon", (0, 0, 120), "bought",
             "A mated pair at each end of the cap's five bullets: the link in from the last post and out to the next.",
             "cable"),
        part("riser", "Riser", every(riser), "printed_dark", (0, 0, 120), "printed",
             f"The chamber over the base: room for the bullets' bodies and their leads. Its deck takes the lantern's "
             f"bullet and a groove for the lantern. Print it deck down.", "riser"),
        part("up_body", "Lantern's bullet", every(up_body), "led_body", (0, 0, 180), "bought",
             "The fifth bullet, dome up into the lantern from the deck.", "up"),
        part("rods", "M3 rods and acorn nuts", every(lambda: union([rods(), nuts()])), "steel", (0, 0, 300), "bought",
             f"Four M3 stainless rods, {ROD_L} mm, from inserts in the base's corners through the riser and the roof. "
             "Acorn nuts on top clamp the lantern.", "rods"),
        part("roof", "Roof", every(roof), "printed_dark", (0, 0, 300), "printed",
             f"A {ROOF_SLOPE:.0f}° hipped cap with a drip groove under its eaves, hollow over the lantern. Print it "
             "upright.", "roof"),
    ]
    for k in range(N_SCENE):
        first = k == 0
        out += [
            part(f"lantern_{k}", "Lantern", (lambda kk: lambda: to_world(lantern(), kk))(k), "lantern", (0, 0, 230),
                 "printed", (f"White or natural ASA, {LANTERN_T} mm: it glows from the bullet under it. Print it top "
                             "down.") if first else None, "lantern", glow=0.9, post=k),
            part(f"up_dome_{k}", "Lantern's bullet", (lambda kk: lambda: to_world(up_dome(), kk))(k), "led", (0, 0, 180),
                 "bought", None, "up", glow=1.0, post=k),
            part(f"down_domes_{k}", "Downlights (bullets)", (lambda kk: lambda: to_world(down_domes(), kk))(k), "led",
                 (0, 0, 0), "bought", None, "down", glow=1.0, post=k),
        ]
    return out


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= the light and the chain (the planner's sums)
def bul_r(post=POST):
    """The downlights, out from the post's axis: the overhang's middle."""
    return post / 2 + POST_CLR + SKIRT_T + ANNULUS / 2


def shade(theta):
    """How much of a downlight's dome shows from theta degrees off straight down, past the shroud (0 to 1)."""
    if theta <= SHADE_FULL:
        return 1.0
    if theta >= SHADE_CUT:
        return 0.0
    t, t1, t2 = (math.tan(math.radians(a)) for a in (theta, SHADE_FULL, SHADE_CUT))
    return (t2 - t) / (t2 - t1)


def ground_lux(s, post_h, post, lm):
    """Lux on the ground s m out from a post's front face, straight out, from the front downlight: a bullet's dome
    spreads its light as a flat glowing disc does (cosine), the shroud fades it out past SHADE_FULL."""
    h = (post_h + DOME_Z) / 1000.0
    dx = s + post / 2000.0 - bul_r(post) / 1000.0
    d = math.sqrt(dx * dx + h * h)
    c = h / d
    theta = math.degrees(math.acos(min(1.0, c)))
    i0 = lm / math.pi
    return i0 * c * shade(theta) * c / (d * d)


def chain_volts(n, spacing, awg, feed_m, both, amps_each, far_awg=FAR_AWG):
    """The volts at each post, the whole chain at once: every cap draws amps_each; the box feeds the first post down
    feed_m of the run-start cable and, with both, the last one too, down a 2-core alongside the fence. Both
    conductors drop, so each length counts twice. Nodal sums, solved along the chain (Thomas)."""
    g_link = 1.0 / (2 * OHM_M[awg] * (spacing + LINK_SLACK))
    g_feed = 1.0 / (2 * OHM_M[FEED_AWG] * max(feed_m, 0.1))
    g_far = 1.0 / (2 * OHM_M[far_awg] * (max(feed_m, 0.1) + (n - 1) * spacing)) if both and n > 1 else 0.0
    a, b, c, d = [], [], [], []
    for i in range(n):
        gl = g_link if i > 0 else 0.0
        gr = g_link if i < n - 1 else 0.0
        gs = (g_feed if i == 0 else 0.0) + (g_far if i == n - 1 else 0.0)
        a.append(-gl)
        b.append(gl + gr + gs)
        c.append(-gr)
        d.append(gs * SUPPLY_V - amps_each)
    for i in range(1, n):
        m = a[i] / b[i - 1]
        b[i] -= m * c[i - 1]
        d[i] -= m * d[i - 1]
    v = [0.0] * n
    v[n - 1] = d[n - 1] / b[n - 1]
    for i in range(n - 2, -1, -1):
        v[i] = (d[i] - c[i] * v[i + 1]) / b[i]
    return v


def fence_plan(posts=POSTS, spacing=SPACING / 1000, awg=LINK_AWG, feed_m=FEED_M, both=False, cap=CAP,
               post_h=POST_H, post=POST, lm=BULLET_LM):
    w_post = POST_PIX * BULLET_W * cap
    amps_each = w_post / SUPPLY_V
    volts = chain_volts(posts, spacing, awg, feed_m, both, amps_each)
    v_min = min(volts)
    i_first = amps_each * (posts - 1)                # the first link carries the rest of the chain
    if both and posts > 1:                           # with two feeds the busiest link is the one nearest either end
        i_first = max(abs(volts[0] - volts[1]), abs(volts[-1] - volts[-2])) / (2 * OHM_M[awg] * (spacing + LINK_SLACK))
    lux_foot = ground_lux(0.1, post_h, post, lm * cap)
    pool, e_max = 0.0, 0.0
    for i in range(int(round(LUX_OUT / EYE_LUX_STEP)) + 1):
        s = i * EYE_LUX_STEP
        e = ground_lux(s, post_h, post, lm * cap)
        e_max = max(e_max, e)
        if e >= POOL_LUX:
            pool = s
    lantern_lm = lm * cap * LANTERN_TX
    lantern_a = 4 * (post + LW - POST) / 1000 * LANTERN_H / 1000   # the lantern's four sides, m2
    pixels = posts * POST_PIX
    return {"volts": volts, "v_min": v_min, "drop": (SUPPLY_V - v_min) / SUPPLY_V, "ok": (SUPPLY_V - v_min) / SUPPLY_V <= DROP_MAX,
            "amps": amps_each * posts, "w_post": w_post, "watts": w_post * posts, "pixels": pixels,
            "channel_w": BULLET_W / 3 * pixels,
            "link_a": i_first, "link_ok": i_first <= AMPS[awg], "fence_m": (posts - 1) * spacing,
            "links": posts - 1, "link_m": spacing + LINK_SLACK, "lux_foot": lux_foot, "lux_max": e_max, "pool_m": pool,
            "lantern_lm": lantern_lm, "lantern_nits": lantern_lm / (math.pi * lantern_a),
            "down_lm": 4 * lm * cap, "strings": math.ceil(pixels / 50)}


def procession(t, posts, period=PROC_S, glow=PROC_GLOW):
    """The firmware's Procession effect (packages/postcap.h) at t s: each bullet's brightness, in chain order. A glow
    walks along the fence a post at a time, in from before the first and out past the last; each cap's lantern lights
    as it passes and its downlights follow a moment later. Every cap keeps `glow` while it's elsewhere."""
    span = posts + 2.0
    pos = math.fmod(t / period, span) - 1.0
    out = []
    for p in range(posts):
        for k in range(POST_PIX):
            lag = 0.0 if k == LANTERN_PIX else PROC_LAG
            dx = p - (pos - lag)
            out.append(glow + (1.0 - glow) * math.exp(-dx * dx / (2.0 * PROC_W * PROC_W)))
    return out


PARTS = build_parts()


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    parts = {"base": base(), "riser": riser(), "lantern": lantern(), "roof": roof()}
    for k, m in parts.items():
        if m.status().name != "NoError" or m.is_empty():
            bad.append(f"{k}: not a solid ({m.status().name})")
        if len(m.decompose()) > 1:
            bad.append(f"{k}: in {len(m.decompose())} pieces")
    # each downlight's flange clears the skirt and the shroud
    gap = ANNULUS / 2 - BUL_FLANGE_R
    if gap < 1.5:
        bad.append(f"base: the bullets' flanges have only {gap:.1f} mm to the skirt and shroud")
    if ANNULUS / 2 - CLIP_CB_R < 0.8:
        bad.append("base: the clips' counterbore runs into the skirt or the shroud")
    # the bullets' bodies fit the chamber, and miss each other and the corners
    if PLATE_T + BUL_BODY_L + 8.0 > Z_DECK - DECK_T:
        bad.append(f"riser: only {Z_DECK - DECK_T - PLATE_T - BUL_BODY_L:.1f} mm over the downlights' tails for their leads")
    if Z_DECK - BUL_BODY_L < PLATE_T + 8.0:
        bad.append("riser: the lantern's bullet reaches down to the plate")
    solid = {"base": parts["base"], "riser": parts["riser"], "roof": parts["roof"], "lantern": parts["lantern"]}
    for name, m in (("downlights", down_bodies()), ("lantern's bullet", up_body()), ("plugs", plugs()), ("rods", rods())):
        for k, s in solid.items():
            v = vol(m ^ s)
            if name == "rods" and k in ("base",):
                continue                               # the rods screw into the base's inserts
            if v > 1.0:
                bad.append(f"{name}: runs into the {k} ({v:.1f} mm³)")
    if vol(rods() ^ parts["lantern"]) > 0.1:
        bad.append("rods: through the lantern")
    # the printed parts don't overlap
    names = list(solid)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = vol(solid[a] ^ solid[b])
            if v > 1.0:
                bad.append(f"{a} and {b} overlap ({v:.1f} mm³)")
    # the post fits the skirt; the cables get up the slot
    post_m = box(-POST / 2, -POST / 2, -SKIRT_H - 20, POST / 2, POST / 2, 0)
    if vol(post_m ^ parts["base"]) > 0.5:
        bad.append("base: the post doesn't fit the skirt")
    if vol(cap_cables() ^ parts["base"]) > 2.0:
        bad.append(f"base: the cables don't get up the slot ({vol(cap_cables() ^ parts['base']):.1f} mm³)")
    # the bed
    for k, m in (("base", base_print()), ("riser", riser_print()), ("roof", roof_print()), ("lantern", lantern_print())):
        bb = m.bounding_box()
        if max(bb[3] - bb[0], bb[4] - bb[1]) > 250:
            bad.append(f"{k}: {bb[3] - bb[0]:.0f} mm across is too big for the P2S")
    pl = fence_plan()
    if not pl["ok"]:
        bad.append(f"chain: {100 * pl['drop']:.1f} % down at the last of {POSTS} posts")
    if pl["lux_foot"] < 0.5:
        bad.append(f"light: only {pl['lux_foot']:.2f} lux at the post's foot")
    print(f"  cap: {W:.0f} mm square, {RW:.0f} over the roof, {ROOF_Z0 + ROOF_EAVE + ROOF_RISE + SKIRT_H:.0f} mm tall; "
          f"{sum(grams(m) for m in parts.values()):.0f} g of ASA; rods {ROD_L} mm", file=sys.stderr)
    print(f"  light: {pl['lux_foot']:.2f} lux at the post's foot, {POOL_LUX} lux out to {pl['pool_m']:.2f} m; the shroud "
          f"starts to hide a dome at {SHADE_FULL:.0f}° and hides it by {SHADE_CUT:.0f}°; the lantern "
          f"{pl['lantern_nits']:.0f} cd/m²", file=sys.stderr)
    print(f"  chain: {POSTS} posts, {pl['pixels']} bullets, {pl['watts']:.1f} W; {pl['v_min']:.2f} V at the far cap "
          f"({100 * pl['drop']:.1f} % down)", file=sys.stderr)
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "fence_planner.html", "guide": "post_cap_build_guide.html", "viewer": "post_cap_viewer.html",
         "eave": "../../eave-lights/out/eave_lights_viewer.html"}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def size_name(post=POST):
    return "4×4" if abs(post - 89) < 10 else "6×6" if abs(post - 140) < 10 else f"{post:.0f} mm"


def specs():
    pl = fence_plan()
    g = sum(grams(f()) for f in (base, riser, lantern, roof))
    return [
        ("Post", f"A {size_name()} ({POST:.0f} mm) · the cap {W:.0f} mm square, {ROOF_Z0 + ROOF_EAVE + ROOF_RISE:.0f} mm "
                 f"over the post's top"),
        ("Light", f"Five 12 V WS2811 bullets: four downlights, one in the lantern · {POST_PIX * BULLET_W:.1f} W a cap "
                  f"at full white"),
        ("On the path", f"{pl['lux_foot']:.1f} lux at the post's foot · over {POOL_LUX} lux out to "
                        f"{pl['pool_m']:.1f} m · the lantern ≈{pl['lantern_nits']:.0f} cd/m²"),
        ("The chain", f"{POSTS} posts {SPACING / 1000:.1f} m apart: {pl['pixels']} bullets, {pl['watts']:.0f} W · "
                      f"{pl['v_min']:.1f} V at the far cap"),
        ("Run by", "The eave lights' box: the V2 board, bullets build · a Procession effect walks along the fence"),
        ("Print", f"≈{g:.0f} g ASA a cap, the lantern white or natural · no supports"),
    ]


def write_viewer(parts, path):
    pl = fence_plan(posts=N_SCENE)
    model = {
        "posts": N_SCENE, "post_pix": POST_PIX, "lantern_pix": LANTERN_PIX,
        "proc": {"period": PROC_S, "glow": PROC_GLOW, "width": PROC_W, "lag": PROC_LAG},
        "caps": [[post_x(k), 0.0, POST_H] for k in range(N_SCENE)],
        "light": {"down_z": DOME_Z, "bul_r": BUL_R, "lantern_z": (Z_DECK + Z_LANTERN1) / 2, "cut_deg": SHADE_CUT,
                  "full_deg": SHADE_FULL, "down_lm": BULLET_LM, "lantern_lm": pl["lantern_lm"]},
        "views": {"fence": [[-1900, 4300, 2200], [post_x(N_SCENE - 1) / 2, 0, 700]],
                  "cap": [[-330, 420, POST_H + 260], [0, 0, POST_H + 20]],
                  "path": [[-1500, 2600, 600], [SPACING, 300, 300]],
                  "back": [[2200, -2600, 1500], [SPACING / 2, 0, 700]]},
        "specs": specs(), "parts": []}
    printed = {"base": base, "riser": riser, "roof": roof, "lantern_0": lantern}
    for p in PARTS:
        key = p["key"]
        g = round(grams(printed[key]())) if key in printed else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "post")}
                              | {"explode": p["ex"], "grams": g, "mesh": v1.mesh_payload(parts[key])})
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*MODEL_JSON*/null" in tpl
    html = tpl.replace("/*MODEL_JSON*/null", json.dumps(model, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__PLANNER_URL__", LINKS["planner"]).replace("__GUIDE_URL__", LINKS["guide"]) \
        .replace("__EAVE_URL__", LINKS["eave"])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= previews
COLORS = {"printed_dark": "#33362f", "printed_light": "#d9d4c7", "lantern": "#f2efe6", "steel": "#9aa0a6",
          "brass": "#c9a24a", "led_body": "#d8d8d2", "led": "#fff6dc", "nylon": "#202020", "cable": "#26282a",
          "lawn": "#4f6b3a", "gravel": "#b3ab9c", "wood": "#8d6e4f", "wood_light": "#a88763"}


def render_previews(parts):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    def shot(name, items, cam, size=(1400, 1050), bg="#e9ece4"):
        p = pv.Plotter(window_size=size)
        p.set_background(bg)
        for m, mat, op in items:
            if m.is_empty():
                continue
            p.add_mesh(to_pv(m), color=COLORS[mat], opacity=op, smooth_shading=True, split_sharp_edges=True, specular=0.25)
        p.camera_position = cam
        p.screenshot(os.path.join(OUT, f"preview_{name}.png"))
        p.close()
        print(f"  wrote out/preview_{name}.png", file=sys.stderr)

    scene = [(parts[p["key"]], p["mat"], 1) for p in PARTS]
    shot("fence", scene, [(-1700, 4300, 2300), (post_x(N_SCENE - 1) / 2, 0, 650), (0, 0, 1)], size=(1500, 950))
    cap_items = [(base(), "printed_dark", 1), (riser(), "printed_dark", 1), (lantern(), "lantern", 1),
                 (roof(), "printed_dark", 1), (rods(), "steel", 1), (nuts(), "steel", 1), (down_domes(), "led", 1),
                 (cap_cables(), "cable", 1), (box(-POST / 2, -POST / 2, -400, POST / 2, POST / 2, 0), "wood", 1)]
    shot("cap", cap_items, [(-300, 380, 230), (0, 0, 20), (0, 0, 1)], size=(1100, 1100))
    cut = lambda m: m.trim_by_plane((0, -1, 0), 0.0)   # noqa: E731  keep y < 0, look from +Y
    inside = [(base(), "printed_dark", 1), (riser(), "printed_dark", 1), (lantern(), "lantern", 1),
              (roof(), "printed_dark", 1), (rods(), "steel", 1), (nuts(), "steel", 1), (inserts(), "brass", 1),
              (screws(), "steel", 1), (down_bodies(), "led_body", 1), (down_domes(), "led", 1), (up_body(), "led_body", 1),
              (up_dome(), "led", 1), (leads(), "cable", 1), (plugs(), "nylon", 1), (cap_cables(), "cable", 1),
              (box(-POST / 2, -POST / 2, -200, POST / 2, POST / 2, 0), "wood", 1)]
    shot("section", [(cut(m), mat, op) for m, mat, op in inside], [(60, 520, 40), (0, 0, 40), (0, 0, 1)], size=(1100, 1100))
    ex = [(base(), 0), (screws(), 0), (inserts(), 0), (down_bodies(), 0), (down_domes(), 0), (leads(), 80), (plugs(), 80),
          (riser(), 110), (up_body(), 160), (up_dome(), 160), (lantern(), 210), (roof(), 270), (rods(), 270), (nuts(), 270)]
    mats = ["printed_dark", "steel", "brass", "led_body", "led", "cable", "nylon", "printed_dark", "led_body", "led",
            "lantern", "printed_dark", "steel", "steel"]
    shot("exploded", [(m.translate((0, 0, dz)), mat, 1) for (m, dz), mat in zip(ex, mats)] +
         [(box(-POST / 2, -POST / 2, -300, POST / 2, POST / 2, 0), "wood", 1)],
         [(-480, 620, 330), (0, 0, 150), (0, 0, 1)], size=(1000, 1300))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")
LANTERN_PRINT = {"wall_loops": "3", "sparse_infill_density": "100%", "top_shell_layers": "4", "bottom_shell_layers": "4"}
ROOF_PRINT = {"wall_loops": "3", "sparse_infill_density": "15%"}


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def base_print():
    return flat(base().rotate((180, 0, 0)))


def riser_print():
    return flat(riser().rotate((180, 0, 0)))


def lantern_print():
    return flat(lantern().rotate((180, 0, 0)))


def roof_print():
    return flat(roof())


def fit_plates():
    """PLA, before the set: the base's back side (a downlight's hole, a corner's insert, the cables' slot and the skirt
    over the post's corner), a corner of the riser's deck (the lantern's groove, a rod's hole) and a corner of the
    lantern's foot, to stand in it."""
    b = base() ^ box(-20, -W / 2 - 1, -SKIRT_H - 1, W / 2 + 1, -POST / 2 + 16, PLATE_T + 1)
    c0 = LW / 2 - 40.0
    d = riser() ^ box(c0, c0, Z_DECK - 10, W / 2 + 1, W / 2 + 1, Z_DECK + 1)
    ring = lantern() ^ box(c0 + 2, c0 + 2, Z_LANTERN0 - 1, LW, LW, Z_LANTERN0 + 12)
    return [("1 Fit check - base side, deck corner, lantern corner",
             [("Base side", flat(b.rotate((180, 0, 0)))), ("Deck corner", flat(d.rotate((180, 0, 0)))),
              ("Lantern corner", flat(ring))])]


def asa_plates():
    return [("1 Post cap - base", [("Base", base_print())]),
            ("2 Post cap - riser", [("Riser", riser_print())]),
            ("3 Post cap - roof", [("Roof", roof_print(), ROOF_PRINT)]),
            ("4 Post cap - lantern (white or natural ASA)", [("Lantern", lantern_print(), LANTERN_PRINT)])]


# ================================================================= planner
def write_planner(path):
    pl = fence_plan()
    plan = {"posts": POSTS, "spacing": SPACING / 1000, "post_h": POST_H, "post": POST, "awg": LINK_AWG, "feed_m": FEED_M,
            "cap": CAP, "lm": BULLET_LM, "supply_v": SUPPLY_V, "post_pix": POST_PIX, "bullet_w": BULLET_W,
            "ohm_m": {str(k): v for k, v in OHM_M.items()}, "amps": {str(k): v for k, v in AMPS.items()},
            "feed_awg": FEED_AWG, "far_awg": FAR_AWG, "link_slack": LINK_SLACK, "drop_max": DROP_MAX,
            "pool_lux": POOL_LUX, "step": EYE_LUX_STEP, "dome_z": DOME_Z, "post_clr": POST_CLR, "skirt_t": SKIRT_T,
            "annulus": ANNULUS, "shade_full": SHADE_FULL, "shade_cut": SHADE_CUT, "lantern_tx": LANTERN_TX, "lw_in": LW - POST,
            "lantern_h": LANTERN_H, "proc_s": PROC_S, "lux_out": LUX_OUT,
            "check": {"v_min": round(pl["v_min"], 3), "lux_foot": round(pl["lux_foot"], 3)}}
    tpl = open(os.path.join(HERE, "fence_planner_template.html")).read()
    assert "/*PLANNER_JSON*/null" in tpl
    html = tpl.replace("/*PLANNER_JSON*/null", json.dumps(plan, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__VIEWER_URL__", LINKS["viewer"]).replace("__GUIDE_URL__", LINKS["guide"])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)}", file=sys.stderr)


# ================================================================= BOM
def bom_rows():
    import csv
    return list(csv.DictReader(open(os.path.join(HERE, "bom.csv"), encoding="utf-8")))


SECTIONS = (("cap", "Each cap"), ("fence", "Once for the fence"))


def write_bom():
    rows = bom_rows()
    pl = fence_plan()

    def c(s):
        return s.replace("|", "\\|")
    md = ["# Post cap light: bill of materials", "",
          f"Generated by `post_cap.py` from `bom.csv` and the model, for a {size_name()} post ({POST:.0f} mm), and "
          f"{POSTS} posts {SPACING / 1000:.1f} m apart for the fence: {pl['pixels']} bullets.",
          "Prices are rough (US dollars, 2026-12-09). The controller is the eave lights' box: its own BOM is in",
          "`hardware/eave-lights`, and the board's in `hardware/board-v2`.", "",
          "## Printed (ASA), each cap", "", "| Part | ASA |", "| --- | ---: |",
          f"| Base | {grams(base()):.0f} g |", f"| Riser | {grams(riser()):.0f} g |",
          f"| Roof | {grams(roof()):.0f} g |", f"| Lantern (white or natural) | {grams(lantern()):.0f} g |",
          "", "Weights are for solid parts; the README has the sliced times and weights.", ""]
    for section, title in SECTIONS:
        sub = [r for r in rows if r["per"] == section]
        md += [f"## {title}", "", "| Item | Qty | What to get | Where | ≈ each | Notes |",
               "| --- | ---: | --- | --- | ---: | --- |"]
        md += [f"| {c(r['item'])} | {r['qty']} | {c(r['spec'])} | {c(r['where'])} | "
               f"{'$' + r['approx_usd'] if r['approx_usd'] else ''} | {c(r['notes'])} |" for r in sub]
        md.append("")
    with open(os.path.join(OUT, "bom.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print("  wrote out/bom.md", file=sys.stderr)


if __name__ == "__main__":
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "post_cap_viewer.html"))
    write_planner(os.path.join(OUT, "fence_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "post_cap_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "post_cap_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    sys.path.insert(0, HERE)                 # the eave lights' folder is on the path too, with a build_guide of its own
    sys.modules.pop("build_guide", None)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "post_cap_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "post_cap_viewer.html"))   # last: it lists the print files and BOM this run wrote
