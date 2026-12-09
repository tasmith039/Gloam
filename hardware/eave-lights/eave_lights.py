"""
Permanent eave lights - concept model.

An open alternative to Govee's Permanent Outdoor Lights: a run of addressable light points fixed for good under the
soffit, just behind the fascia, aimed straight down, run by Home Assistant through ESPHome.

Printed (ASA for the house, PLA first to check the fits):
  puck base       - screws to the soffit. A dovetail shoe that either cap slides onto and clicks home on.
  bullet cap      - holds one 12 mm WS2811 bullet (12 V) dome down, with the string's cable out of both ends.
  RGBW cap        - LATER: a low cap for a custom RGBW puck board. Modelled to prove the base takes it; not printed yet.
  cable clip      - holds the string's cable to the soffit between pucks.
  spacing gauge   - slides onto an installed base and gives the next base's two screw holes, PITCH along.
  controller box  - on the wall below the eave, by the supply. Sealed (2 mm cord in the rim, eight M3 screws), six
                    glands and a breather vent in its floor. Inside: the V2 control board (bullets build), a +12 V and
                    a GND WAGO bus (five ports each), and four fuses: the board, the run start and two feeds.
Bought: 12 V WS2811 12 mm bullet strings, #6 stainless screws, 1/4 in NPT glands, an M12 vent, 2 mm cord, a 12 V IP67
supply (Mean Well LPV or HLG), ATM fuse holders, WAGO 221-415s. See bom.csv.

Parametric: PITCH, the distance between light points centre to centre. It sets the spacing gauge, the cable clips per
span and the scene. The strings' leads must be at least PITCH + LEAD_SLACK long.
    ../../.venv/bin/python eave_lights.py               # PITCH 280 mm: strings with 12 in (305 mm) leads
    ../../.venv/bin/python eave_lights.py --pitch 150   # out/ files for a 150 mm pitch
    ../../.venv/bin/python eave_lights.py --quick       # checks only

Frames: "world": Z up, the soffit's underside at z = 0, X along the eave, +Y toward the fascia (the street), the first
puck at the origin. The controller box is drawn in its print pose (back on the bed at z = 0, +Y up the wall, +Z out
from the wall) and placed on the wall with BOX_TO_WORLD.

Run:   ../../.venv/bin/python eave_lights.py  ->  out/eave_lights_viewer.html, out/preview_*.png, out/*.3mf, out/bom.md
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
sys.path[:0] = [V1_DIR, V2_DIR]
import spotlight as v1  # noqa: E402  shapes, the gland, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the control board and its parts
from spotlight import box, poly, revolve, wire  # noqa: E402

SEG = 64
SQ2 = math.sqrt(2)


def _arg(name, default):
    if name in sys.argv:
        return float(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the run
PITCH = _arg("--pitch", 280.0)     # light points, centre to centre, along the eave
LEAD_SLACK = 20.0                  # the string's lead between two bullets must be this much longer than PITCH: the
                                   # cable climbs out of one cap and into the next, and the clips want a little give
CABLE_D = 5.0                      # the string's 3-core cable (about 20 AWG). Measure yours: the notches and clips follow it
CLIP_MAX_GAP = 200.0               # no more than this much unsupported cable between caps and clips

# ================================================================= puck base (world frame: top on the soffit at z = 0)
BASE_L, BASE_T = 36.0, 4.0
BASE_W0 = 14.0                     # across its top, on the soffit
BASE_W1 = BASE_W0 + 2 * BASE_T     # 22 across its bottom: 45 deg flanks, the dovetail the caps slide on
SCREW_X = 11.5                     # two screws on the centre line, so both sit the same distance from the fascia
SCREW_D, SCREW_HEAD_D = 3.8, 7.4   # #6 (3.5 mm) stainless flat-head wood screw, 82 deg head
DETENT_X = BASE_L / 2 - 5.0        # a bump on each flank near the leading end, so the cap clicks home
DETENT_R, DETENT_H = 1.2, 0.6     # 0.35 mm proud of the cap's channel: the click
SHOE_CLR, SHOE_DEEP = 0.25, 0.2    # flank clearance (normal to the flank), and extra depth under the base

# ================================================================= caps
CAP_WALL = 2.0
CAP_TOP = (46.0, 28.0, 6.0)        # length (X), width (Y), corner radius at the soffit
CAP_FOOT_C = 1.0                   # 45 deg chamfer round the bottom edge
STOP_GAP = 0.3                     # between the base's trailing end and the cap's stop
NOTCH_W = CABLE_D + 0.8            # cable notches in both end walls, under the base
CABLE_Z = -(BASE_T + SHOE_DEEP + CABLE_D / 2 + 0.3)   # the cable's centre where it leaves a cap

# bullet cap. The bullet clips into a 12 mm hole in 1.5 mm of plastic from below, so the dome hangs under the cap and
# the body stands up inside it; its cable leaves the tail straight up and bends over to run out of both ends.
BUL_HOLE_D = v1.PX_HOLE_D          # 12.0: what a P2S printed right in the spotlight's fit tests
BUL_BODY_R, BUL_BODY_L = v1.PX_BODY_R, v1.PX_BODY_L        # 5.5, 30
BUL_FLANGE_R, BUL_FLANGE_T = v1.PX_FLANGE_R, v1.PX_FLANGE_T  # 7.25, 1.5
BUL_DOME_R = v1.PX_DOME_R          # 5.5; the dome is 7 mm with its flange
PANEL_T = v1.PX_PANEL_T            # 1.5 where the bullet clips
CAP_FLOOR = 2.5                    # the floor, counterbored to PANEL_T round the hole for the bullet's spring clips
CLIP_CB_R = v2.MOUNT_CB_R          # 7.75
BEND_R = 8.0                       # the cable's bend from the tail, centre line
CAP_H = 46.0                       # soffit to the cap's floor: the bullet's tail plus the bend
CAP_BOT = (40.0, 22.0, 4.0)        # its footprint at the floor
TAIL_Z = -CAP_H + BUL_BODY_L       # -16
WEEP = (13.0, 0.0, 1.0)            # a 2 mm weep hole in the floor, clear of the bullet's flange

# RGBW cap (later): a low cap for a custom board, LED down behind a printed diffuser
RCAP_H = 14.0
RCAP_BOT = (42.0, 24.0, 5.0)
RB_L, RB_W, RB_T = 30.0, 16.0, 1.6     # the board, along the run
RB_Z0 = -RCAP_H + 2.0 + 3.2            # its underside: 3.2 over the floor for the LED (1.6) and the lens recess
RB_WINDOW_R, RB_LENS_R, RB_LENS_T = 5.5, 8.0, 1.2

# ================================================================= cable clip
CLIP_W = 8.0                       # along the run
CLIP_PLATE_T = 2.0
CLIP_JAW_T = 1.6
CLIP_MOUTH = 0.72 * CABLE_D        # the opening the cable snaps through
CLIP_SCREW_Y = 9.0
CLIP_CABLE_Z = -CLIP_PLATE_T - CABLE_D / 2 - 0.1      # the cable's centre between caps: held just off the soffit

# ================================================================= spacing gauge
GAUGE_W, GAUGE_T = 30.0, 6.0
GAUGE_X0 = -(BASE_L / 2 + 4.0)     # its shoe end
GAUGE_X1 = PITCH + SCREW_X + 8.0   # past the next base's far screw
GAUGE_PIECE_MAX = 215.0            # pieces this long or less, joined with a dovetail
GAUGE_GUIDE_D = 3.2                # pilot holes for the next base's screws
DOVE = (10.0, 15.0, 9.0, 0.15)     # dovetail neck width, head width, length, clearance

# ================================================================= controller box (box frame)
BOX_WI, BOX_HI, BOX_DI = 176.0, 104.0, 60.0    # inside: width, height, depth (back to rim)
BOX_BACK, BOX_WALL = 3.0, 3.0
BOX_FLOOR = v1.GLAND_WALL                      # 2.0: the glands' wall, so each locknut gets its thread
BOX_RI = 3.0                                   # inside corner radius
RIM_Z = BOX_BACK + BOX_DI                      # 63
RIM_W = 12.0                                   # the rim's face, out from the inside edge
FLANGE_T = 9.0                                 # the rim's flange, then a 45 deg chamfer down to the wall
GROOVE_W, GROOVE_D, GROOVE_OFF = v2.GROOVE_W, v2.GROOVE_D, 3.3    # 2 mm cord, 25 % squeeze (as V2)
CORD_D = 2.0
INSERT_OFF, INSERT_D, INSERT_DEPTH = 8.3, v2.INSERT_D, 7.0       # M3 heat-set inserts
INSERTS = [(x, s * (BOX_HI / 2 + INSERT_OFF)) for x in (-70.0, 0.0, 70.0) for s in (-1, 1)] + \
          [(s * (BOX_WI / 2 + INSERT_OFF), 0.0) for s in (-1, 1)]
LID_T, LID_PLUG = 4.0, 2.0
EAR = (24.0, 20.0, 5.0, 4.5)                   # ears beyond the flange: length out, height, thickness, hole
EAR_Y = BOX_HI / 2 - 12.0
STANDOFF_H, STANDOFF_R = 34.0, 4.0             # J1's plug hangs 20 mm under the board; its wires need room to turn
BOARD_C = (-BOX_WI / 2 + 44.5, 2.0)            # the board's centre; turned 180 deg so J2's wires point down
BOARD_Z0 = BOX_BACK + STANDOFF_H               # its back face
ENTRY_X = [-72.0 + 24.0 * k for k in range(7)]  # floor entries, left to right
ENTRIES = ["Vent", "12 V in from the supply", "Run start (3-core)", "Feed 1", "Feed 2", "Spare", "Spare"]
ENTRY_Z = BOX_BACK + 26.0                      # the entries' centre line, out from the wall
VENT_D, VENT_NUT_AF, VENT_NUT_T = v2.VENT_HOLE_D, v2.VENT_NUT_AF, v2.VENT_NUT_T
WAGO = (30.2, 18.6, 8.4)                       # WAGO 221-415 lying flat: 5 ports wide (x), deep (y), thick (z)
WAGO_Y0 = 12.0                                 # their wire entries face down, at this height
WAGO_X = (19.0, 55.0)                          # left edges: + bus, GND bus
WAGO_Z0 = BOX_BACK + 18.0
FUSE = (11.0, 30.0, 9.0)                       # ATM inline fuse holder with its cap: x, y, z
FUSE_X = [22.0, 38.0, 54.0, 70.0]
FUSE_Y0, FUSE_Z0 = -36.0, BOX_BACK + 2.0
RACK_H = 8.0

# ================================================================= the house, for the scene (world frame)
FASCIA_IN = 40.0                   # the fascia's inside face, from the pucks' centre line
FASCIA_T, FASCIA_DROP, FASCIA_TOP = 25.0, 20.0, 190.0
SOFFIT_T, OVERHANG = 12.0, 420.0   # the wall's face is this far in from the fascia
WALL_Y = FASCIA_IN - OVERHANG
WALL_BOTTOM = -1300.0
N_SCENE = 4                        # pucks drawn
BOX_AT = (-330.0, -420.0)          # the box's centre on the wall: x, z
PSU = (220.0, 68.0, 38.8)          # Mean Well LPV-150-12: length, width, height
PSU_AT = (-330.0, -700.0)          # its centre on the wall, lying along X


# ================================================================= helpers
def rrect(L, W, r):
    """Rounded rectangle centred on the origin."""
    return CrossSection.square((L - 2 * r, W - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def loft(cs0, z0, cs1, z1):
    """Hull of two outlines at two heights (both convex)."""
    e = 0.01
    return Manifold.batch_hull([slab(cs0, z0, z0 + e), slab(cs1, z1 - e, z1)])


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if ms else Manifold()


def yz_prism(pts, x0, x1):
    """A prism along X from a (y, z) outline."""
    return poly(pts).extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))


def frustum_cs(L0, W0, r0, L1, W1, r1, z0, z1):
    return loft(rrect(L0, W0, r0), z0, rrect(L1, W1, r1), z1)


def cap_outline_at(z, top=CAP_TOP, bot=CAP_BOT, h=CAP_H):
    """The cap's outside (L, W, r) at height z (0 at the soffit, -h at the floor)."""
    t = -z / h
    return tuple(a + (b - a) * t for a, b in zip(top, bot))


# ================================================================= puck base
def dovetail_yz(w0, h, grow=0.0, deep=0.0, above=0.0):
    """The base's cross-section (y, z): w0 wide at z = 0, 45 deg flanks out to w0 + 2h at z = -h. grow moves the
    flanks out (normal distance), deep carries the bottom down, above carries the top up past z = 0."""
    a = w0 / 2 + grow * SQ2
    b, z1 = a + h + deep, -h - deep
    if above > 0:
        return [(-a, above), (a, above), (a, 0.0), (b, z1), (-b, z1), (-a, 0.0)]
    return [(-a, 0.0), (a, 0.0), (b, z1), (-b, z1)]


def _detent_centres():
    n = np.array([0.0, 1.0, 1.0]) / SQ2                       # the +Y flank's outward normal
    p = np.array([DETENT_X, BASE_W0 / 2 + BASE_T / 2, -BASE_T / 2])
    c = p - n * (DETENT_R - DETENT_H)
    return [tuple(c), (c[0], -c[1], c[2])]


def puck_base():
    """Screws to the soffit. Print it upside down, the soffit face on the bed: the flanks lean out at 45 deg."""
    m = yz_prism(dovetail_yz(BASE_W0, BASE_T), -BASE_L / 2, BASE_L / 2)
    bumps = [Manifold.sphere(DETENT_R, 24).translate(c) for c in _detent_centres()]
    m = (m + union(bumps)) ^ box(-BASE_L / 2, -20, -BASE_T, BASE_L / 2, 20, 0)
    cuts = []
    for x in (-SCREW_X, SCREW_X):
        cuts.append(cyl(SCREW_D / 2, -BASE_T - 1, 1, x, 0))
        h = (SCREW_HEAD_D - SCREW_D) / 2 / math.tan(math.radians(41))         # 82 deg countersink, from below
        cuts.append(revolve([(0, -BASE_T - 0.01), (SCREW_HEAD_D / 2 + 0.01, -BASE_T - 0.01),
                             (SCREW_D / 2, -BASE_T + h), (0, -BASE_T + h)], 48).translate((x, 0, 0)))
    return m - union(cuts)


def base_screws():
    out = []
    h = (SCREW_HEAD_D - SCREW_D) / 2 / math.tan(math.radians(41))
    for x in (-SCREW_X, SCREW_X):
        head = revolve([(0, -BASE_T), (SCREW_HEAD_D / 2, -BASE_T), (SCREW_D / 2 - 0.3, -BASE_T + h), (0, -BASE_T + h)], 32)
        shank = cyl(1.75, -BASE_T + h - 0.1, 25.0, 0, 0, 16)
        out.append((head + shank).translate((x, 0, 0)))
    return union(out)


# ================================================================= caps
def shoe_cut(x_stop, x_open):
    """The channel a base slides into, from its open end to its stop, in a cap or the gauge."""
    lo, hi = min(x_stop, x_open), max(x_stop, x_open)
    ch = yz_prism(dovetail_yz(BASE_W0, BASE_T, SHOE_CLR, SHOE_DEEP, 1.0), lo, hi)
    dimples = [Manifold.sphere(DETENT_R + 0.15, 24).translate(c) for c in _detent_centres()]
    return ch + union(dimples)


def cap_shell(h, bot):
    """Outside of a cap: tapered rounded rectangle from the soffit down to its floor, chamfered round the bottom."""
    L1, W1, r1 = bot
    c = CAP_FOOT_C
    return Manifold.batch_hull([slab(rrect(*CAP_TOP), -0.01, 0),
                                slab(rrect(L1, W1, r1), -h + c, -h + c + 0.01),
                                slab(rrect(L1 - 2 * c, W1 - 2 * c, max(r1 - c, 0.5)), -h, -h + 0.01)])


def cap_cavity(h, bot, floor):
    """Inside of a cap below the base: the shell's outline less the wall."""
    L0, W0, r0 = CAP_TOP
    L1, W1, r1 = bot
    w = CAP_WALL
    return loft(rrect(L0 - 2 * w, W0 - 2 * w, r0 - w), -BASE_T - SHOE_DEEP + 0.01,
                rrect(L1 - 2 * w, W1 - 2 * w, max(r1 - w, 0.5)), -h + floor)


def notches(h_extra=0.0):
    """Cable notches through both end walls, under the base: a slot with a round bottom."""
    z_top = -BASE_T - SHOE_DEEP
    zc = CABLE_Z - h_extra
    out = []
    for s in (-1, 1):
        x0, x1 = (CAP_TOP[0] / 2 - 6, CAP_TOP[0] / 2 + 2) if s > 0 else (-CAP_TOP[0] / 2 - 2, -CAP_TOP[0] / 2 + 6)
        out.append(box(x0, -NOTCH_W / 2, zc, x1, NOTCH_W / 2, z_top + 0.01))
        out.append(Manifold.cylinder(x1 - x0, NOTCH_W / 2, circular_segments=32).rotate((0, 90, 0)).translate((x0, 0, zc)))
    return union(out)


def cap_common(h, bot, floor):
    m = cap_shell(h, bot)
    x_stop = -BASE_L / 2 - STOP_GAP
    cuts = [cap_cavity(h, bot, floor), shoe_cut(x_stop, CAP_TOP[0] / 2 + 2), notches()]
    return m - union(cuts)


def bullet_cap():
    """Print it floor down: the lips at the top lean in at 45 deg and the stop bridges the channel."""
    m = cap_common(CAP_H, CAP_BOT, CAP_FLOOR)
    cuts = [cyl(BUL_HOLE_D / 2, -CAP_H - 1, -CAP_H + CAP_FLOOR + 1),
            cyl(CLIP_CB_R, -CAP_H + PANEL_T, -CAP_H + CAP_FLOOR + 1),
            cyl(WEEP[2], -CAP_H - 1, -CAP_H + CAP_FLOOR + 1, WEEP[0], WEEP[1], 24)]
    return m - union(cuts)


def rgbw_cap():
    """LATER. The same shoe and notches, 14 mm deep: the board lies on two ledges with its LED down over a window, and
    a printed diffuser sits in a recess under it. Pot it with silicone once the cable's soldered on."""
    m = cap_common(RCAP_H, RCAP_BOT, 2.0)
    z_floor = -RCAP_H + 2.0
    ledges = [box(RB_L / 2 - 3, -RB_W / 2 - 1, z_floor - 0.01, RB_L / 2 + 4, RB_W / 2 + 1, RB_Z0)]
    ledges.append(ledges[0].mirror((1, 0, 0)))
    m = m + (union(ledges) ^ cap_shell(RCAP_H, RCAP_BOT))
    cuts = [cyl(RB_WINDOW_R, -RCAP_H - 1, z_floor + 1), cyl(RB_LENS_R, z_floor - RB_LENS_T, z_floor + 1)]
    return m - union(cuts)


def rgbw_board():
    return box(-RB_L / 2, -RB_W / 2, RB_Z0, RB_L / 2, RB_W / 2, RB_Z0 + RB_T)


def rgbw_led():
    """SK6812 RGBW (5050) or a WS2814 with its LED, on the board's underside."""
    return box(-2.5, -2.5, RB_Z0 - 1.6, 2.5, 2.5, RB_Z0)


def rgbw_lens():
    z = -RCAP_H + 2.0
    return cyl(RB_LENS_R - 0.15, z - RB_LENS_T, z - 0.05)


# ================================================================= the bullet and its cable
def bullet():
    z = -CAP_H
    flange = cyl(BUL_FLANGE_R, z - BUL_FLANGE_T, z)
    body = cyl(BUL_BODY_R, z, TAIL_Z)
    return flange + body


def bullet_dome():
    z = -CAP_H - BUL_FLANGE_T
    return Manifold.sphere(BUL_DOME_R, 48).scale((1, 1, 5.5 / BUL_DOME_R)).translate((0, 0, z)) ^ \
        box(-8, -8, z - 8, 8, 8, z)


def _arc(cx, cz, r, a0, a1, y, n=10):
    return [(cx + r * math.cos(math.radians(a)), y, cz + r * math.sin(math.radians(a)))
            for a in np.linspace(a0, a1, n)]


def tail_cable(s, x_cap=0.0, z_tail=TAIL_Z, z_run=CABLE_Z):
    """One of the bullet's two leads, s = +1 out toward +X, -1 toward -X: up out of the tail, over on BEND_R, along
    under the base and out through the end notch."""
    y = 0.55 * CABLE_D / 2 * s
    pts = [(0, y, z_tail - 2.0), (0, y, z_tail)]
    if z_run - z_tail >= BEND_R:
        pts.append((0, y, z_run - BEND_R))
        pts += [(s * (BEND_R + BEND_R * math.cos(math.radians(a))), y, z_run - BEND_R + BEND_R * math.sin(math.radians(a)))
                for a in np.linspace(180, 90, 9)] if s > 0 else \
            [(-BEND_R - BEND_R * math.cos(math.radians(a)), y, z_run - BEND_R + BEND_R * math.sin(math.radians(a)))
             for a in np.linspace(180, 90, 9)]
    pts += [(s * (BEND_R + 6), 0.0, z_run), (s * (CAP_TOP[0] / 2 + 3), 0.0, z_run)]
    return [(x + x_cap, y, z) for x, y, z in pts]


def cable_run(x_a, x_b):
    """The string's cable from one cap's end notch to the next's, up against the soffit."""
    za = CLIP_CABLE_Z
    e = CAP_TOP[0] / 2
    return [(x_a + e + 3, 0.0, CABLE_Z), (x_a + e + 12, 0.0, za), (x_b - e - 12, 0.0, za), (x_b - e - 3, 0.0, CABLE_Z)]


def clips_per_span():
    gap = PITCH - CAP_TOP[0]
    return max(0, math.ceil(gap / CLIP_MAX_GAP) - 1)


def clip_xs(x_a):
    n = clips_per_span()
    e = CAP_TOP[0] / 2
    return [x_a + e + (PITCH - 2 * e) * (k + 1) / (n + 1) for k in range(n)]


# ================================================================= cable clip
def cable_clip():
    """Screws to the soffit beside the cable; the cable snaps up into its jaw. Print it on its side (an end face on the
    bed), so the jaw flexes along the layers."""
    zc = -CLIP_PLATE_T - CABLE_D / 2 - 0.1
    ri = CABLE_D / 2 + 0.15
    ro = ri + CLIP_JAW_T
    plate = [(-ro, 0), (CLIP_SCREW_Y + 5, 0), (CLIP_SCREW_Y + 5, -CLIP_PLATE_T), (-ro, -CLIP_PLATE_T)]
    ring = CrossSection.circle(ro, 48).translate((0, zc)) - CrossSection.circle(ri, 48).translate((0, zc))
    mouth = CrossSection.square((CLIP_MOUTH, ro + 1)).translate((-CLIP_MOUTH / 2, zc - ro - 1))
    lead = poly([(-CLIP_MOUTH / 2, zc - ri + 0.2), (CLIP_MOUTH / 2, zc - ri + 0.2),
                 (CLIP_MOUTH / 2 + 1.6, zc - ro - 0.5), (-CLIP_MOUTH / 2 - 1.6, zc - ro - 0.5)])
    web = poly([(-ro, -CLIP_PLATE_T + 0.01), (ro, -CLIP_PLATE_T + 0.01), (0.6 * ro, zc), (-0.6 * ro, zc)])
    cs = (poly(plate) + ring + web) - mouth - lead - CrossSection.circle(ri, 48).translate((0, zc))
    m = cs.extrude(CLIP_W).rotate((90, 0, 90)).translate((-CLIP_W / 2, 0, 0))
    hole = cyl(SCREW_D / 2, -CLIP_PLATE_T - 1, 1, 0, CLIP_SCREW_Y)
    h = (SCREW_HEAD_D - SCREW_D) / 2 / math.tan(math.radians(41))
    csk = revolve([(0, -CLIP_PLATE_T - 0.01), (SCREW_HEAD_D / 2, -CLIP_PLATE_T - 0.01), (SCREW_D / 2, -CLIP_PLATE_T + h),
                   (0, -CLIP_PLATE_T + h)], 32).translate((0, CLIP_SCREW_Y, 0))
    return m - hole - csk


def clip_screw():
    h = (SCREW_HEAD_D - SCREW_D) / 2 / math.tan(math.radians(41))
    head = revolve([(0, -CLIP_PLATE_T), (SCREW_HEAD_D / 2 - 0.2, -CLIP_PLATE_T), (SCREW_D / 2 - 0.3, -CLIP_PLATE_T + h),
                    (0, -CLIP_PLATE_T + h)], 32)
    return (head + cyl(1.75, -CLIP_PLATE_T + h - 0.1, 20, 0, 0, 16)).translate((0, CLIP_SCREW_Y, 0))


# ================================================================= spacing gauge
def gauge_cuts_at():
    """Where the gauge is cut into pieces: evenly, clear of the shoe and the guides."""
    n = math.ceil((GAUGE_X1 - GAUGE_X0) / GAUGE_PIECE_MAX)
    return [GAUGE_X0 + (GAUGE_X1 - GAUGE_X0) * k / n for k in range(1, n)]


def _dove(x, grow=0.0):
    """A dovetail tail from x back toward -X (into the piece before), grown by grow for its socket."""
    neck, head, length, _ = DOVE
    return poly([(x + 0.01, -neck / 2 - grow), (x - 2.0, -neck / 2 - grow), (x - length - grow, -head / 2 - grow),
                 (x - length - grow, head / 2 + grow), (x - 2.0, neck / 2 + grow), (x + 0.01, neck / 2 + grow)])


def spacing_gauge():
    """[pieces]. Its shoe slides onto the last base you fitted; the next base's screw holes are the two guides at the
    far end, PITCH along. Print it flat, bottom down; push the pieces' dovetails together (a drop of glue if loose)."""
    bar = slab(rrect(GAUGE_X1 - GAUGE_X0, GAUGE_W, 3.0).translate(((GAUGE_X0 + GAUGE_X1) / 2, 0)), -GAUGE_T, 0)
    x_stop = BASE_L / 2 + STOP_GAP
    cuts = [shoe_cut(x_stop, GAUGE_X0 - 2)]
    for x in (PITCH - SCREW_X, PITCH + SCREW_X):
        cuts.append(cyl(GAUGE_GUIDE_D / 2, -GAUGE_T - 1, 1, x, 0, 24))
    for s in (-1, 1):                                                       # V notches at the next puck's centre
        v = poly([(PITCH - 2.5, 0.01), (PITCH + 2.5, 0.01), (PITCH, -3.5)]).extrude(GAUGE_T + 2).translate((0, GAUGE_W / 2, -GAUGE_T - 1))
        cuts.append(v if s > 0 else v.mirror((0, 1, 0)))
    joints = gauge_cuts_at()
    # lightening slots between the shoe, the joints and the guides
    keep = [(GAUGE_X0, x_stop + 8)] + [(x - 6, x + DOVE[2] + 6) for x in joints] + [(PITCH - SCREW_X - 10, GAUGE_X1)]
    keep.sort()
    for (a0, a1), (b0, b1) in zip(keep, keep[1:]):
        if b0 - a1 > 30:
            cuts.append(slab(rrect(b0 - a1, 14.0, 3.0).translate(((a1 + b0) / 2, 0)), -GAUGE_T - 1, 1))
    m = bar - union(cuts)
    edges = [GAUGE_X0 - 1] + joints + [GAUGE_X1 + 1]
    clr = DOVE[3]
    pieces = []
    for k, (x0, x1) in enumerate(zip(edges, edges[1:])):
        region = CrossSection.square((x1 - x0, GAUGE_W + 2)).translate((x0, -GAUGE_W / 2 - 1))
        if k > 0:                       # the tail sticking out of this piece's start into the last piece
            region = region + _dove(x0)
        if k < len(edges) - 2:          # the socket the next piece's tail goes into
            region = region - _dove(x1, clr)
        pieces.append(m ^ slab(region, -GAUGE_T - 1, 1))
    return pieces


# ================================================================= controller box (box frame)
def inner_cs(grow=0.0):
    return rrect(BOX_WI + 2 * grow, BOX_HI + 2 * grow, BOX_RI + grow)


def box_body():
    """Print it back down. The rim's flange stands on a 45 deg chamfer, the floor's gland holes print sideways (clean
    the top of each hole if it sags), and the ears lie on the bed."""
    out_w = inner_cs(BOX_WALL)
    shell = slab(out_w, 0, RIM_Z)
    flange = Manifold.batch_hull([slab(out_w, RIM_Z - FLANGE_T - (RIM_W - BOX_WALL), RIM_Z - FLANGE_T - (RIM_W - BOX_WALL) + 0.01),
                                  slab(inner_cs(RIM_W), RIM_Z - FLANGE_T, RIM_Z)])
    ears = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0 = BOX_WI / 2 + BOX_WALL - 2
            e = slab(rrect(EAR[0] + 2, EAR[1], 4.0).translate((x0 + (EAR[0] + 2) / 2, 0)), 0, EAR[2])
            e = e - cyl(EAR[3] / 2, -1, EAR[2] + 1, x0 + 2 + EAR[0] - 9.0, 0)
            ears.append((e if sx > 0 else e.mirror((1, 0, 0))).translate((0, sy * EAR_Y, 0)))
    m = union([shell, flange] + ears)
    cavity = slab(rrect(BOX_WI, BOX_HI, BOX_RI), BOX_BACK, RIM_Z + 1)
    # the floor is thinner than the walls: the glands' wall
    floor_thin = box(-BOX_WI / 2 + BOX_RI, -BOX_HI / 2 - BOX_WALL + BOX_FLOOR, BOX_BACK, BOX_WI / 2 - BOX_RI, -BOX_HI / 2 + 0.01,
                     RIM_Z - FLANGE_T - (RIM_W - BOX_WALL) - 1)
    cuts = [cavity, floor_thin, groove()]
    for x, y in INSERTS:
        cuts.append(cyl(INSERT_D / 2, RIM_Z - INSERT_DEPTH, RIM_Z + 1, x, y, 32))
    for k, x in enumerate(ENTRY_X):
        d = VENT_D if k == 0 else v1.GLAND_HOLE_D
        cuts.append(Manifold.cylinder(20, d / 2, circular_segments=48).rotate((90, 0, 0))
                    .translate((x, -BOX_HI / 2 + 5, ENTRY_Z)))
    m = m - union(cuts)
    return m + union(standoffs() + [wago_holder(), fuse_rack()])


def groove():
    c = inner_cs(GROOVE_OFF + GROOVE_W / 2) - inner_cs(GROOVE_OFF - GROOVE_W / 2)
    return slab(c, RIM_Z - GROOVE_D, RIM_Z + 1)


def groove_len():
    r = BOX_RI + GROOVE_OFF
    return 2 * (BOX_WI + BOX_HI) - 8 * BOX_RI + 2 * math.pi * r


def gasket():
    c = inner_cs(GROOVE_OFF + CORD_D / 2) - inner_cs(GROOVE_OFF - CORD_D / 2)
    return slab(c, RIM_Z - GROOVE_D, RIM_Z - GROOVE_D + CORD_D)


def rod_holes():
    """The board's four rod holes, as placed in the box (turned 180 deg: the same four points)."""
    cx, cy = BOARD_C
    return [(cx + x, cy + y) for x, y in v2.RODS]


def standoffs():
    out = []
    for x, y in rod_holes():
        out.append(cyl(STANDOFF_R, BOX_BACK - 0.01, BOARD_Z0, x, y, 32) - cyl(INSERT_D / 2, BOARD_Z0 - 6, BOARD_Z0 + 1, x, y, 32))
    return out


def wago_holder():
    """A block on the back wall with two pockets: the WAGOs lie in them levers out, wire entries down."""
    x0, x1 = WAGO_X[0] - 3, WAGO_X[1] + WAGO[0] + 3
    y0, y1 = WAGO_Y0, WAGO_Y0 + WAGO[1] + 3
    blk = box(x0, y0, BOX_BACK - 0.01, x1, y1, WAGO_Z0 + 5.0)
    pockets = [box(x - 0.2, y0 - 1, WAGO_Z0, x + WAGO[0] + 0.2, WAGO_Y0 + WAGO[1] + 0.2, WAGO_Z0 + 10) for x in WAGO_X]
    return blk - union(pockets)


def fuse_rack():
    """Ribs between the fuse holders; a zip tie round each holder and its rib holds it."""
    ribs = []
    xs = [FUSE_X[0] - FUSE[0] / 2 - 3.2] + [x + FUSE[0] / 2 + 0.2 for x in FUSE_X]
    for x in xs:
        ribs.append(box(x, FUSE_Y0, BOX_BACK - 0.01, x + 3.0, FUSE_Y0 + FUSE[1], BOX_BACK + RACK_H))
    base = box(xs[0], FUSE_Y0, BOX_BACK - 0.01, xs[-1] + 3.0, FUSE_Y0 + FUSE[1], FUSE_Z0)
    return union(ribs + [base])


def lid():
    """Print it face down. A shallow plug locates it in the opening; the cord in the rim seals against its face."""
    plate = slab(inner_cs(RIM_W), RIM_Z, RIM_Z + LID_T)
    plug = slab(inner_cs(-0.5), RIM_Z - LID_PLUG, RIM_Z + 0.01)
    holes = [cyl(1.7, RIM_Z - 1, RIM_Z + LID_T + 1, x, y, 24) for x, y in INSERTS]
    return (plate + plug) - union(holes)


def box_screws():
    out = []
    for x, y in INSERTS:
        out.append(cyl(2.75, RIM_Z + LID_T, RIM_Z + LID_T + 2.4, x, y, 24) + cyl(1.5, RIM_Z - 6, RIM_Z + LID_T, x, y, 16))
    return union(out)


def box_inserts():
    return union([cyl(INSERT_D / 2 + 0.3, RIM_Z - 5.7, RIM_Z, x, y, 24) - cyl(1.5, RIM_Z - 6, RIM_Z + 1, x, y, 16)
                  for x, y in INSERTS] + [cyl(INSERT_D / 2 + 0.3, BOARD_Z0 - 5.7, BOARD_Z0, x, y, 24) -
                                          cyl(1.5, BOARD_Z0 - 6, BOARD_Z0 + 1, x, y, 16) for x, y in rod_holes()])


def _board_place(m):
    """V2's board frame (front face +Z, board at z = PCB_Z0) into the box, turned 180 deg."""
    return m.translate((0, 0, BOARD_Z0 - v2.PCB_Z0)).rotate((0, 0, 180)).translate((*BOARD_C, 0))


def board():
    return _board_place(v2.pcb())


def board_parts():
    return _board_place(union([v2.tb_led(), v2.tb_in(), v2.power_parts(), v2.logic_parts(), v2.xiao_socket()]))


def board_xiao():
    return _board_place(v2.xiao_board() + v2.xiao_metal())


def board_screws():
    return union([cyl(2.75, BOARD_Z0 + v2.PCB_T, BOARD_Z0 + v2.PCB_T + 2.4, x, y, 24) for x, y in rod_holes()])


def _entry(m, x):
    """A part made on V1's gland frame (wall at z 0..wall, outside at z < 0) into the floor at x."""
    return m.rotate((-90, 0, 0)).translate((x, -BOX_HI / 2 - BOX_WALL, ENTRY_Z))


def glands():
    return union([_entry(v1.gland(), x) for x in ENTRY_X[1:]])


def vent():
    cap = revolve([(0, -7.0), (6.5, -7.0), (7.5, -6.0), (7.5, -3.0), (0, -3.0)], 48)
    hx = v1.hexagon(14.0, 3.0).translate((0, 0, -3.0))
    thread = cyl(6.0, 0, BOX_FLOOR + VENT_NUT_T + 1.0)
    nut = v1.hexagon(VENT_NUT_AF, VENT_NUT_T).translate((0, 0, BOX_FLOOR))
    return _entry(union([cap, hx, thread, nut]), ENTRY_X[0])


def wagos():
    out = []
    for x in WAGO_X:
        body = box(x, WAGO_Y0, WAGO_Z0, x + WAGO[0], WAGO_Y0 + WAGO[1], WAGO_Z0 + WAGO[2])
        ports = [cyl(1.6, WAGO_Y0 - 1, WAGO_Y0 + 4, x + 3.0 + 6.05 * k, 0, 16).rotate((0, 0, 0)) for k in range(5)]
        levers = [box(x + 0.8 + 6.05 * k, WAGO_Y0 + 3, WAGO_Z0 + WAGO[2], x + 5.2 + 6.05 * k, WAGO_Y0 + WAGO[1] - 1,
                      WAGO_Z0 + WAGO[2] + 1.2) for k in range(5)]
        out.append(body + union(levers))
        del ports
    return union(out)


def fuses():
    out = []
    for x in FUSE_X:
        out.append(box(x - FUSE[0] / 2, FUSE_Y0, FUSE_Z0, x + FUSE[0] / 2, FUSE_Y0 + FUSE[1], FUSE_Z0 + FUSE[2]))
    return union(out)


BOX_TO_WORLD_ROT = (90, 0, 180)      # box (x, y, z) -> world (-x, z, y)


def box_to_world(m):
    return m.rotate(BOX_TO_WORLD_ROT).translate((BOX_AT[0], WALL_Y, BOX_AT[1]))


def box_pt(p):
    x, y, z = p
    return (BOX_AT[0] - x, WALL_Y + z, BOX_AT[1] + y)


# ================================================================= the house and the scene (world frame)
def puck_x(k):
    return k * PITCH


SCENE_X0, SCENE_X1 = -650.0, N_SCENE * PITCH + 60.0


def soffit():
    return box(SCENE_X0, WALL_Y, 0, SCENE_X1, FASCIA_IN, SOFFIT_T)


def fascia():
    return box(SCENE_X0, FASCIA_IN, -FASCIA_DROP, SCENE_X1, FASCIA_IN + FASCIA_T, FASCIA_TOP)


def house_wall():
    return box(SCENE_X0, WALL_Y - 20, WALL_BOTTOM, SCENE_X1, WALL_Y, 0)


def psu():
    """Lying on the wall, long side along X, its height out from the wall."""
    L, W, H = PSU
    m = box(-L / 2, -W / 2, 0, L / 2, W / 2, H)
    tab = box(L / 2 - 0.01, -W / 2 + 8, 0, L / 2 + 10, W / 2 - 8, 3)
    m = m + tab + tab.mirror((1, 0, 0))
    return m.rotate((-90, 0, 0)).translate((PSU_AT[0], WALL_Y, PSU_AT[1]))


def scene_cables():
    """[string cable, run-start cable, feed, supply lead] as wire paths in the world frame."""
    r = CABLE_D / 2
    string = []
    for k in range(N_SCENE):
        x = puck_x(k)
        string.append(wire(tail_cable(+1, x), r))
        string.append(wire(tail_cable(-1, x), r))
        if k + 1 < N_SCENE:
            string.append(wire(cable_run(x, puck_x(k + 1)), r))
    string.append(wire([(puck_x(N_SCENE - 1) + CAP_TOP[0] / 2 + 3, 0, CABLE_Z), (puck_x(N_SCENE - 1) + 35, 0, CLIP_CABLE_Z),
                        (SCENE_X1 - 5, 0, CLIP_CABLE_Z)], r))
    # the run start: out of entry 2, down in a drip loop, up the wall, across the soffit and into the first cap
    g = box_pt((ENTRY_X[2], -BOX_HI / 2 - 16, ENTRY_Z))
    x0 = -CAP_TOP[0] / 2 - 3
    start = wire([g, (g[0], g[1], g[2] - 40), (g[0] - 25, g[1] + 10, g[2] - 70), (g[0] - 55, g[1] + 6, g[2] - 40),
                  (g[0] - 60, WALL_Y + r + 0.5, -200), (g[0] - 60, WALL_Y + r + 0.5, -r - 0.1),
                  (g[0] - 60, WALL_Y + 40, -r - 0.1), (g[0] - 30, -60, -r - 0.1), (x0 - 40, 0, CLIP_CABLE_Z),
                  (x0 - 10, 0, CABLE_Z), (x0 + 3, 0, CABLE_Z)], r)
    # feed 1: 2-core landscape wire, out of entry 3 and along the soffit toward the next injection point
    f = box_pt((ENTRY_X[3], -BOX_HI / 2 - 16, ENTRY_Z))
    feed = wire([f, (f[0], f[1], f[2] - 45), (f[0] - 25, f[1] + 8, f[2] - 75), (f[0] - 70, f[1] + 4, f[2] - 40),
                 (f[0] - 78, WALL_Y + 4.5, -200), (f[0] - 78, WALL_Y + 4.5, -4.6),
                 (SCENE_X1 - 5, WALL_Y + 4.5, -4.6)], 4.0)
    # the supply's DC lead up into entry 1
    s = box_pt((ENTRY_X[1], -BOX_HI / 2 - 16, ENTRY_Z))
    p_end = (PSU_AT[0] + PSU[0] / 2 + 10, WALL_Y + 20, PSU_AT[1])
    lead = wire([p_end, (p_end[0] + 30, WALL_Y + 20, PSU_AT[1]), (s[0], s[1], PSU_AT[1] + 60), s], 3.0)
    return union(string), start, feed, lead


def scene_bases():
    return union([puck_base().translate((puck_x(k), 0, 0)) for k in range(N_SCENE)])


def scene_screws():
    return union([base_screws().translate((puck_x(k), 0, 0)) for k in range(N_SCENE)])


def scene_caps(fn):
    return union([fn().translate((puck_x(k), 0, 0)) for k in range(N_SCENE)])


def scene_clips():
    return union([cable_clip().translate((x, 0, 0)) for k in range(N_SCENE - 1) for x in clip_xs(puck_x(k))])


def scene_clip_screws():
    return union([clip_screw().translate((x, 0, 0)) for k in range(N_SCENE - 1) for x in clip_xs(puck_x(k))])


def scene_gauge():
    """The gauge on the last base, showing where the next one goes."""
    return union(spacing_gauge()).translate((puck_x(N_SCENE - 1), 0, 0))


# ================================================================= parts
def part(key, label, fn, frame, mat, ex, kind, note, variant=None, group=None, glow=0.0):
    return v1.part(key, label, fn, frame, mat, ex, kind, note, variant, group, glow)


VARIANTS = [("bullets", "12 V bullets"), ("rgbw", "RGBW board (later)")]
BULLETS, RGBW = ("bullets",), ("rgbw",)
EX_CAP = (0, 0, -70)
EX_BOX = (0, 120, 0)
EX_LID = (0, 230, 0)


def build_parts():
    return [
        part("soffit", "Soffit", soffit, "world", "house_soffit", (0, 0, 0), "context", "The eave's underside."),
        part("fascia", "Fascia", fascia, "world", "house_trim", (0, 0, 0), "context", "The board along the eave's edge."),
        part("wall", "Wall", house_wall, "world", "house_wall", (0, 0, 0), "context", "The house wall under the eave."),
        part("bases", "Puck base", scene_bases, "world", "printed_white", (0, 0, 0), "printed",
             f"Screws to the soffit {FASCIA_IN:.0f} mm in from the fascia, on two #6 stainless screws into wood (the "
             "soffit's nailer or a batten, not bare vinyl). Its 45 degree flanks are the dovetail the caps slide onto, "
             "with a bump on each that the cap clicks over. Print it upside down, soffit face on the bed.", group="bases"),
        part("base_screws", "#6 stainless flat-head screws", scene_screws, "world", "steel", (0, 0, 0), "bought",
             "Two per base, 25 mm or longer into wood. The heads sit flush in the base's countersinks.", group="bases"),
        part("bullet_caps", "Bullet cap", lambda: scene_caps(bullet_cap), "world", "printed_white", EX_CAP, "printed",
             f"Holds one 12 mm bullet dome down. {CAP_H:.0f} mm deep: the bullet's 30 mm body stands up inside, its "
             "cable bends over and leaves through notches in both ends. Slides onto the base toward its closed end "
             "and clicks home. Print floor down; no supports.", BULLETS, "caps"),
        part("bullets", "12 mm WS2811 bullet pixels (12 V)", lambda: scene_caps(bullet), "world", "led_body", EX_CAP,
             "bought", f"Strings of 50 with leads of at least {PITCH + LEAD_SLACK:.0f} mm between bullets. Push each up "
             "through its cap's 12 mm hole until the spring clips catch.", BULLETS, "bullets"),
        part("domes", "Bullet domes", lambda: scene_caps(bullet_dome), "world", "led", EX_CAP, "bought",
             "The lit part, 7 mm under the cap.", BULLETS, "bullets", glow=2.4),
        part("rgbw_caps", "RGBW cap (later)", lambda: scene_caps(rgbw_cap), "world", "printed_white", EX_CAP, "printed",
             f"LATER, not in the print file yet. The same shoe, {RCAP_H:.0f} mm deep: a custom RGBW board lies on two "
             "ledges with its LED down over a window, behind a printed diffuser, potted in silicone.", RGBW, "caps"),
        part("rgbw_boards", "RGBW puck board (later)", lambda: scene_caps(rgbw_board), "world", "pcb", EX_CAP, "made",
             f"LATER: {RB_L:.0f} x {RB_W:.0f} mm, one RGBW LED (SK6812 at 5 V or WS2814 at 12/24 V), its capacitor, "
             "and three pads at each end for the cable in and out.", RGBW, "rgbw_board"),
        part("rgbw_leds", "RGBW LEDs (later)", lambda: scene_caps(rgbw_led), "world", "led", EX_CAP, "bought",
             "One 5050 RGBW LED per puck, facing down.", RGBW, "rgbw_board", glow=2.4),
        part("rgbw_lenses", "Diffusers (later)", lambda: scene_caps(rgbw_lens), "world", "glass_frost", EX_CAP, "printed",
             "Printed in translucent PETG, 1.2 mm.", RGBW, "rgbw_board"),
        part("clips", "Cable clip", scene_clips, "world", "printed_white", (0, 0, -25), "printed",
             f"{clips_per_span()} per span at this pitch, so no more than {CLIP_MAX_GAP:.0f} mm of cable hangs free. The "
             "cable snaps up into the jaw. Print on its side.", group="clips"),
        part("clip_screws", "Clip screws", scene_clip_screws, "world", "steel", (0, 0, -25), "bought",
             "One #6 stainless screw per clip.", group="clips"),
        part("gauge", "Spacing gauge", scene_gauge, "world", "printed_accent", (0, 0, -40), "printed",
             f"Set to {PITCH:.0f} mm. Slide its shoe onto the last base you fitted, square it to the fascia, and drill "
             "the next base's pilot holes through its two guides. Prints in pieces that dovetail together.",
             group="gauge"),
        part("string", "String cable", lambda: scene_cables()[0], "world", "cable", (0, 0, 0), "bought",
             "The string's own 3-core cable: 12 V, data, ground.", group="cables"),
        part("start_cable", "Run start cable", lambda: scene_cables()[1], "world", "cable", (0, 0, 0), "bought",
             "3-core from the box to the first bullet, ending in the string's mating connector. Keep it under 2 m with "
             "the board's 680 ohm R1, or fit a 220 ohm R1 for up to 8 m. A drip loop under the box.", group="cables"),
        part("feed_cable", "Power feed", lambda: scene_cables()[2], "world", "cable_feed", (0, 0, 0), "bought",
             "2-core 14 AWG (or 12/2 landscape wire) from a fuse in the box to an injection point at a string joint. "
             "The run planner says where and how many.", group="cables"),
        part("psu_lead", "Supply lead", lambda: scene_cables()[3], "world", "cable", (0, 0, 0), "bought",
             "The supply's 12 V DC lead into the box.", group="cables"),
        part("psu", "12 V supply, IP67", psu, "world", "psu", (0, 0, 0), "bought",
             "Mean Well LPV-150-12 (120 W) or as the planner sizes it; HLG-240H-12 for more. Its mains side stays out "
             "of the printed box: plugged into a covered outdoor outlet through a listed cord connection, or indoors "
             "with the 12 V brought out.", group="psu"),
        part("box", "Controller box", lambda: box_to_world(box_body()), "world", "printed_white", (0, 0, 0), "printed",
             "On the wall below the eave, floor down. Inside: the V2 board on four standoffs, a WAGO holder and a fuse "
             "rack. Six 1/4 in NPT glands and an M12 vent in its floor. Print back down; 8 heat-set inserts in the rim.",
             group="box"),
        part("gasket", "Rim seal, 2 mm cord", lambda: box_to_world(gasket()), "world", "rubber", EX_BOX, "bought",
             f"2 mm silicone cord in the rim's groove, about {groove_len() + 10:.0f} mm, ends butted and glued.",
             group="lid"),
        part("lid", "Box lid", lambda: box_to_world(lid()), "world", "printed_white", EX_LID, "printed",
             "Eight M3 x 10 screws into the rim's inserts. Print face down.", group="lid"),
        part("lid_screws", "M3 x 10 screws", lambda: box_to_world(box_screws()), "world", "steel", EX_LID, "bought",
             "Stainless, pan or socket head.", group="lid"),
        part("inserts", "M3 heat-set inserts", lambda: box_to_world(box_inserts()), "world", "brass", (0, 0, 0), "bought",
             "Eight in the rim, four in the standoffs.", group="box"),
        part("board", "V2 control board (bullets build)", lambda: box_to_world(board()), "world", "pcb", EX_BOX, "made",
             "hardware/board-v2, built as for bullets (JP1 1-2, R-78E). J1 takes 12 V from its fuse. Only J2's "
             "DATA goes to the run: the run's 12 V and GND come from the fuse and bus, not through the board.",
             group="board"),
        part("board_parts", "Board parts", lambda: box_to_world(board_parts()), "world", "module", EX_BOX, "made",
             "As the board's build guide; fit R1 at 220 ohm if the first bullet is more than 2 m away.", group="board"),
        part("xiao", "XIAO ESP32-C6", lambda: box_to_world(board_xiao()), "world", "pcb_black", EX_BOX, "bought",
             "ESPHome over Thread, as the landscape lights; or Wi-Fi.", group="board"),
        part("board_screws", "M3 x 6 screws", lambda: box_to_world(board_screws()), "world", "steel", EX_BOX, "bought",
             "Board to standoffs.", group="board"),
        part("wagos", "WAGO 221-415 x 2", lambda: box_to_world(wagos()), "world", "wago", EX_BOX, "bought",
             "+12 V bus and GND bus: the supply in, then the board's fuse, the run start's fuse and the feeds' fuses.",
             group="power"),
        part("fuses", "ATM inline fuse holders x 4", lambda: box_to_world(fuses()), "world", "fuse", EX_BOX, "bought",
             "One per output: the board (1 A), the run start and each feed (as the planner says). Zip-tied to the rack.",
             group="power"),
        part("glands", "1/4 in NPT cable glands x 6", lambda: box_to_world(glands()), "world", "nylon", (0, 0, 0),
             "bought", "In the floor, facing down: supply in, run start, two feeds and two spares. Blank the unused ones.",
             group="box_entries"),
        part("vent", "M12 x 1.5 breather vent", lambda: box_to_world(vent()), "world", "nylon", (0, 0, 0), "bought",
             "Lets the box breathe without letting water in.", group="box_entries"),
    ]


PARTS = build_parts()


def in_variant(p, v):
    return p["variant"] is None or v in p["variant"]


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= checks
def checks(parts=None):
    bad = []
    say = lambda s: print("  " + s, file=sys.stderr)   # noqa: E731
    base, cap, rcap = puck_base(), bullet_cap(), rgbw_cap()
    bul = bullet()
    # the base in the cap: no overlap, and the bumps sit in their dimples
    for name, c in (("bullet cap", cap), ("RGBW cap", rcap)):
        v = (c ^ base).volume()
        if v > 0.01:
            bad.append(f"{name} and base overlap {v:.2f} mm3")
        # slid back 5 mm, the bumps ride on the lips: that's the click
        v5 = (c.translate((-5, 0, 0)) ^ base).volume()
        if v5 < 0.05:
            bad.append(f"{name}: no detent: nothing to click over 5 mm out")
    # the bullet in its cap
    v = (cap ^ bul).volume()
    if v > 0.01:
        bad.append(f"bullet and cap overlap {v:.2f} mm3")
    tail_room = CABLE_Z - TAIL_Z
    say(f"bullet cap: {CAP_H:.0f} mm under the soffit, {CAP_H + BUL_FLANGE_T + 5.5:.0f} with the dome; "
        f"tail to cable run {tail_room:.1f} mm for a {BEND_R:.0f} mm bend")
    if tail_room < BEND_R:
        bad.append(f"the cable's bend needs {BEND_R} mm over the tail, has {tail_room:.1f}")
    for s in (-1, 1):
        c = wire(tail_cable(s), CABLE_D / 2 - 0.2)
        v = (c ^ cap).volume()
        if v > 0.5:
            bad.append(f"bullet cap: the {'+X' if s > 0 else '-X'} lead runs into the cap ({v:.1f} mm3)")
        v = (c ^ base).volume()
        if v > 0.5:
            bad.append(f"bullet cap: the {'+X' if s > 0 else '-X'} lead runs into the base ({v:.1f} mm3)")
    # the RGBW board in its cap
    for name, m in (("board", rgbw_board()), ("LED", rgbw_led()), ("diffuser", rgbw_lens())):
        v = (rcap ^ m).volume()
        if v > 0.01:
            bad.append(f"RGBW cap: the {name} overlaps the cap ({v:.2f} mm3)")
    # countersinks
    h = (SCREW_HEAD_D - SCREW_D) / 2 / math.tan(math.radians(41))
    if h > BASE_T - 1.0:
        bad.append(f"base: the countersink ({h:.1f}) leaves under 1 mm")
    # pitch
    if PITCH < CAP_TOP[0] + 10:
        bad.append(f"PITCH {PITCH} is too short: caps are {CAP_TOP[0]} mm long")
    clip = cable_clip()
    for k, x in enumerate(clip_xs(0.0)):
        if abs(x - CAP_TOP[0] / 2) < CLIP_W or abs(x - (PITCH - CAP_TOP[0] / 2)) < CLIP_W:
            bad.append(f"clip {k} sits on a cap")
    run = wire(cable_run(0.0, PITCH), CABLE_D / 2)
    v = union([clip.translate((x, 0, 0)) for x in clip_xs(0.0)]) ^ run
    if clips_per_span() and v.volume() > 1.0:
        bad.append(f"clips: the cable runs into a jaw ({v.volume():.1f} mm3)")
    say(f"pitch {PITCH:.0f} mm: leads of {PITCH + LEAD_SLACK:.0f} mm or more, {clips_per_span()} clip(s) per span")
    # gauge
    pieces = spacing_gauge()
    lens = [p.bounding_box()[3] - p.bounding_box()[0] for p in pieces]
    say(f"gauge: {len(pieces)} piece(s), {', '.join(f'{l:.0f}' for l in lens)} mm")
    if max(lens) > v1.BED - 2 * v1.PART_GAP:
        bad.append(f"gauge: a piece is {max(lens):.0f} mm long")
    g = union(pieces)
    v = (g ^ base).volume()
    if v > 0.01:
        bad.append(f"gauge and base overlap {v:.2f} mm3")
    nxt = puck_base().translate((PITCH, 0, 0))
    holes = [(x, 0) for x in (PITCH - SCREW_X, PITCH + SCREW_X)]
    for x, y in holes:
        probe = cyl(0.5, -BASE_T - 1, 0.5, x, y, 12)
        if (probe ^ g).volume() > 0.01 or (probe ^ nxt).volume() > 0.01:
            bad.append(f"gauge: the guide at x={x:.1f} doesn't line up with the next base's screw hole")
    # joints hold together and come apart only one way
    for a, b in zip(pieces, pieces[1:]):
        if (a ^ b).volume() > 0.01:
            bad.append("gauge: two pieces overlap")
    # controller box
    bx = box_body()
    for name, m in (("board", board()), ("board parts", board_parts()), ("XIAO", board_xiao()), ("WAGOs", wagos()),
                    ("fuse holders", fuses()), ("glands", glands()), ("vent", vent()), ("lid", lid()),
                    ("cord", gasket())):
        v = (bx ^ m).volume()
        if v > 0.05:
            bad.append(f"box: the {name} overlaps the box ({v:.2f} mm3)")
    inside = [board(), board_parts(), board_xiao(), wagos(), fuses()]
    for i, a in enumerate(inside):
        for b in inside[i + 1:]:
            v = (a ^ b).volume()
            if v > 0.05:
                bad.append(f"box: parts inside overlap ({v:.2f} mm3)")
    for name, m in (("glands", glands()), ("vent", vent())):
        for other in inside:
            v = (m ^ other).volume()
            if v > 0.05:
                bad.append(f"box: the {name} hit a part inside ({v:.2f} mm3)")
    top = max(m.bounding_box()[5] for m in inside)
    say(f"box: {top:.1f} is the highest part, the lid's plug is at {RIM_Z - LID_PLUG:.1f} "
        f"({RIM_Z - LID_PLUG - top:.1f} mm clear); J1's wires have {BOARD_Z0 - 20 - BOX_BACK:.0f} mm to turn")
    if RIM_Z - LID_PLUG - top < 3:
        bad.append("box: the lid's plug is close to the parts")
    gl = [_entry(v1.hexagon(v1.GLAND_AF, v1.GLAND_NUT_T).translate((0, 0, BOX_FLOOR)), x) for x in ENTRY_X[1:]]
    gl.append(_entry(v1.hexagon(VENT_NUT_AF, VENT_NUT_T).translate((0, 0, BOX_FLOOR)), ENTRY_X[0]))
    for i, a in enumerate(gl):
        for b in gl[i + 1:]:
            if (a ^ b).volume() > 0.01:
                bad.append("box: two locknuts collide")
        v = (a ^ bx).volume()
        if v > 0.05:
            bad.append(f"box: a locknut hits the box ({v:.2f} mm3)")
    lb = lid()
    if (bx ^ lb.translate((0, 0, -0.3))).volume() < 0.05:
        bad.append("box: the lid doesn't stop on the rim")
    sq = 1 - GROOVE_D / CORD_D
    say(f"box: {BOX_WI + 2 * RIM_W:.0f} x {BOX_HI + 2 * RIM_W:.0f} x {RIM_Z + LID_T:.0f} mm with the lid, cord "
        f"{groove_len():.0f} mm at {100 * sq:.0f} % squeeze")
    for x, y in INSERTS:
        d = min(abs(abs(y) - BOX_HI / 2), abs(abs(x) - BOX_WI / 2))
        if d - INSERT_D / 2 < GROOVE_OFF + GROOVE_W / 2 + 1.0:
            bad.append(f"box: insert at ({x}, {y}) crowds the groove")
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "run_planner.html",      # the published pages; out/ has the same
         "guide": "eave_build_guide.html",
         "viewer": "eave_lights_viewer.html"}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs(variant):
    per = {"base": grams(puck_base()), "cap": grams(bullet_cap()), "rcap": grams(rgbw_cap()), "clip": grams(cable_clip())}
    common = [
        ("Pitch", f"{PITCH:.0f} mm between points · {1000 / PITCH:.1f} per metre · set with the printed gauge"),
        ("Mount", f"Under the soffit, {FASCIA_IN:.0f} mm in from the fascia · 2 × #6 screws per base, into wood"),
        ("Control", "V2 board · XIAO ESP32-C6 · ESPHome over Thread (or Wi-Fi) · segments in Home Assistant"),
        ("Power", "12 V IP67 supply by the box · fused feeds into string joints, as the run planner works out"),
    ]
    if variant == "bullets":
        light = [("Light", "12 mm WS2811 bullets · RGB · 12 V · about 0.6 W each at full white"),
                 ("Puck", f"{CAP_TOP[0]:.0f} × {CAP_TOP[1]:.0f} mm · {CAP_H:.0f} mm deep + 7 mm dome · aimed straight down"),
                 ("Print", f"≈{per['base'] + per['cap'] + clips_per_span() * per['clip']:.0f} g ASA per point "
                           f"(base, cap, {clips_per_span()} clip) · no supports")]
    else:
        light = [("Light", "LATER: one RGBW LED per puck on a custom board · warm white + colour"),
                 ("Puck", f"{CAP_TOP[0]:.0f} × {CAP_TOP[1]:.0f} mm · {RCAP_H:.0f} mm deep · same base"),
                 ("Print", f"≈{per['base'] + per['rcap'] + clips_per_span() * per['clip']:.0f} g ASA per point")]
    return light + common


def write_viewer(parts, path):
    model = {"pitch": PITCH, "n": N_SCENE, "cap_h": CAP_H, "dome_z": -CAP_H - BUL_FLANGE_T - 3.0,
             "rgbw_z": -RCAP_H - 1.0, "box_at": [BOX_AT[0], WALL_Y, BOX_AT[1]],
             "views": {"eave": [[-900, 1900, -1350], [N_SCENE * PITCH / 2 - 250, -150, -330]],
                       "puck": [[PITCH - 120, 170, -140], [PITCH, 0, -25]],
                       "box": [[BOX_AT[0] - 260, WALL_Y + 620, BOX_AT[1] - 160], [BOX_AT[0], WALL_Y + 40, BOX_AT[1]]],
                       "gauge": [[PITCH * (N_SCENE - 1) - 60, 330, -300], [PITCH * (N_SCENE - 0.6), 0, -10]]},
             "variants": [{"key": v, "label": label, "specs": specs(v)} for v, label in VARIANTS],
             "parts": []}
    for p in PARTS:
        key = p["key"]
        g = None
        if p["kind"] == "printed":
            one = {"bases": puck_base, "bullet_caps": bullet_cap, "rgbw_caps": rgbw_cap, "clips": cable_clip,
                   "rgbw_lenses": rgbw_lens}.get(key)
            g = round(grams(one()) if one else grams(parts[key]))
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "variant", "group", "glow")}
                              | {"explode": p["ex"], "grams": g, "mesh": v1.mesh_payload(parts[key])})
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*MODEL_JSON*/null" in tpl
    html = tpl.replace("/*MODEL_JSON*/null", json.dumps(model, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__PLANNER_URL__", LINKS["planner"]).replace("__GUIDE_URL__", LINKS["guide"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= previews
COLORS = {"printed_white": "#ebe8e1", "printed_base": "#cfc6b2", "soffit_cut": "#b9c0c6", "printed_accent": "#c98a3a", "house_soffit": "#f3f1ec", "house_trim": "#f7f6f2",
          "house_wall": "#9aa3a0", "steel": "#9aa0a6", "led_body": "#d8d8d2", "led": "#fff6dc", "pcb": "#1f5a40",
          "pcb_black": "#1d1f1e", "module": "#2d4a6b", "glass_frost": "#eef3f3", "cable": "#26282a",
          "cable_feed": "#3b3f44", "psu": "#8c9095", "rubber": "#151515", "brass": "#c9a24a", "wago": "#e9ecef",
          "fuse": "#c2352b", "nylon": "#202020"}


def render_previews(parts):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    def shot(name, items, cam, size=(1400, 1050), bg="#eef0ea"):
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

    local_soffit = box(-60, -60, 0, 60, FASCIA_IN, 8)
    local_fascia = box(-60, FASCIA_IN, -FASCIA_DROP, 60, FASCIA_IN + 20, 40)
    cab = wire(tail_cable(1), CABLE_D / 2) + wire(tail_cable(-1), CABLE_D / 2)
    puck = [(puck_base(), "printed_base", 1), (base_screws(), "steel", 1), (bullet(), "led_body", 1),
            (bullet_dome(), "led", 1), (cab, "cable", 1)]
    shot("puck", [(local_soffit, "house_soffit", 1), (local_fascia, "house_trim", 1),
                  (bullet_cap(), "printed_white", 1)] + puck,
         [(-110, -150, -120), (0, 0, -24), (0, 0, 1)])
    shot("puck_exploded", [(local_soffit, "house_soffit", 1), (puck_base(), "printed_base", 1),
                           (base_screws(), "steel", 1),
                           (bullet_cap().translate((-40, 0, -60)), "printed_white", 1),
                           (bullet().translate((-40, 0, -100)), "led_body", 1),
                           (bullet_dome().translate((-40, 0, -100)), "led", 1)],
         [(-170, -260, -170), (-15, 0, -60), (0, 0, 1)])
    cut = lambda m: m.trim_by_plane((0, 1, 0), 0.0)   # noqa: E731  keep y > 0, look from -Y
    thin = box(-40, -20, 0, 40, 20, 6)
    shot("puck_section", [(cut(thin), "soffit_cut", 1), (cut(bullet_cap()), "printed_white", 1)] +
         [(cut(m), mat, o) for m, mat, o in puck],
         [(0, -200, -25), (0, 0, -25), (0, 0, 1)])
    rcab = union([wire([(s * (CAP_TOP[0] / 2 + 3), 0, CABLE_Z), (s * (RB_L / 2 - 2), 0, CABLE_Z),
                        (s * (RB_L / 2 - 2), 0, RB_Z0 + RB_T + 0.6)], 1.0) for s in (-1, 1)])
    shot("rgbw_puck_section", [(cut(thin), "soffit_cut", 1), (cut(rgbw_cap()), "printed_white", 1),
                               (cut(puck_base()), "printed_base", 1), (cut(rgbw_board()), "pcb", 1),
                               (cut(rgbw_led()), "led", 1), (cut(rgbw_lens()), "glass_frost", 1), (cut(rcab), "cable", 1)],
         [(0, -150, -8), (0, 0, -8), (0, 0, 1)])
    shot("gauge", [(box(-60, -60, 0, PITCH + 60, FASCIA_IN, 8), "house_soffit", 1),
                   (puck_base(), "printed_base", 1), (union(spacing_gauge()), "printed_accent", 1),
                   (puck_base().translate((PITCH, 0, -40)), "printed_base", 0.6),
                   (base_screws().translate((PITCH, 0, -40)), "steel", 0.6)],
         [(PITCH / 2 - 40, -PITCH * 0.75 - 60, -PITCH * 0.65 - 60), (PITCH / 2, 0, -12), (0, 0, 1)], size=(1600, 900))
    shot("clip", [(box(-40, -30, 0, 40, 30, 6), "house_soffit", 1), (cable_clip(), "printed_white", 1),
                  (clip_screw(), "steel", 1), (wire([(-40, 0, -CLIP_PLATE_T - CABLE_D / 2 - 0.1),
                                                     (40, 0, -CLIP_PLATE_T - CABLE_D / 2 - 0.1)], CABLE_D / 2), "cable", 1)],
         [(-60, -90, -60), (0, 4, -4), (0, 0, 1)], size=(900, 700))
    inside = [(box_body(), "printed_white", 1), (board(), "pcb", 1), (board_parts(), "module", 1),
              (board_xiao(), "pcb_black", 1), (wagos(), "wago", 1), (fuses(), "fuse", 1), (glands(), "nylon", 1),
              (vent(), "nylon", 1), (gasket(), "rubber", 1), (box_inserts(), "brass", 1), (board_screws(), "steel", 1)]
    shot("box_open", inside, [(-60, -260, 420), (0, -6, 30), (0, 1, 0)])
    shot("box_closed", [(box_body(), "printed_white", 1), (lid(), "printed_white", 1), (box_screws(), "steel", 1),
                        (glands(), "nylon", 1), (vent(), "nylon", 1)],
         [(220, -260, 330), (0, -6, 30), (0, 1, 0)])
    skip = {"gauge"}
    scene = [(parts[p["key"]], p["mat"], 1) for p in PARTS if in_variant(p, "bullets") and p["key"] not in skip
             and p["key"] not in ("lid", "lid_screws", "gasket")] + \
            [(parts["lid"], "printed_white", 1), (parts["lid_screws"], "steel", 1)]
    shot("eave", scene, [(-900, 1900, -1350), (N_SCENE * PITCH / 2 - 250, -150, -330), (0, 0, 1)], size=(1600, 1000))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG                         # PLA Basic (filament 1) + PETG Translucent (filament 2)
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")


def write_asa_config():
    """Bambu's ASA profile laid over the P2S project settings, as V1's make_bambu_config.py does."""
    if os.path.exists(ASA_CONFIG):
        return
    import make_bambu_config as mbc
    by_name = mbc.load_profiles()
    cfg, keys = mbc.single("asa", by_name)
    with open(ASA_CONFIG, "w") as fh:
        json.dump(mbc.combine([cfg], keys), fh, indent=4)
    print(f"  wrote {os.path.basename(ASA_CONFIG)}", file=sys.stderr)


def base_print():
    return puck_base().rotate((180, 0, 0)).translate((0, 0, 0))     # soffit face on the bed


def cap_print(fn=bullet_cap):
    m = fn()
    return m.translate((0, 0, -m.bounding_box()[2]))               # floor on the bed


def clip_print():
    return cable_clip().rotate((0, 90, 0)).translate((0, 0, CLIP_W / 2))   # an end face on the bed


def gauge_print():
    return [p.translate((0, 0, GAUGE_T)) for p in spacing_gauge()]        # bottom on the bed


def box_print():
    return box_body()


def lid_print():
    m = lid().rotate((180, 0, 0))
    return m.translate((0, 0, -m.bounding_box()[2]))


def fit_plates():
    """PLA, to try the fits before printing a run in ASA. Plate 1: two pucks, two clips and the gauge (a bullet
    clicks into a cap, a cap slides onto a base and clicks, the gauge slides on and its guides land on a base's screw
    holes). Plates 2 and 3: the box and its lid."""
    g = gauge_print()
    return [
        (f"1 Pucks, clips and the {PITCH:.0f} mm gauge", [
            ("Puck base A", base_print()), ("Puck base B", base_print()),
            ("Bullet cap A", cap_print()), ("Bullet cap B", cap_print()),
            ("Cable clip A", clip_print()), ("Cable clip B", clip_print()),
        ] + [(f"Gauge piece {k + 1}", p) for k, p in enumerate(g)]),
        ("2 Controller box", [("Controller box", box_print())]),
        ("3 Box lid", [("Box lid", lid_print())]),
    ]


def batch_count():
    """How many base + cap (+ clips) sets fill one plate."""
    return batch_for(clips_per_span())


def asa_plates():
    n = batch_count()
    b, c, k = base_print(), cap_print(), clip_print()
    objs = []
    for i in range(n):
        objs += [(f"Base {i + 1}", b), (f"Cap {i + 1}", c)]
        objs += [(f"Clip {i + 1}{'abc'[j] if clips_per_span() > 1 else ''}", k) for j in range(clips_per_span())]
    return [(f"1 Batch of {n} pucks (base, cap, clips)", objs), ("2 Controller box", [("Controller box", box_print())]),
            ("3 Box lid", [("Box lid", lid_print())])], n


# ================================================================= run planner
LIGHT_TYPES = [
    {"key": "bullet12", "label": "12 V WS2811 bullets (RGB)", "volts": 12, "watts": 0.6},
    {"key": "rgbw12", "label": "12 V RGBW puck board (later, estimate)", "volts": 12, "watts": 1.0},
    {"key": "rgbw24", "label": "24 V RGBW puck board, WS2814 (later, estimate)", "volts": 24, "watts": 1.0},
    {"key": "custom", "label": "Something else", "volts": 12, "watts": 0.5},
]
SUPPLIES = [  # Mean Well constant-voltage, IP67. Ratings from Mean Well's datasheets: check before buying
    {"model": "LPV-60-12", "volts": 12, "watts": 60}, {"model": "LPV-100-12", "volts": 12, "watts": 102},
    {"model": "LPV-150-12", "volts": 12, "watts": 120}, {"model": "HLG-240H-12", "volts": 12, "watts": 192},
    {"model": "HLG-320H-12", "volts": 12, "watts": 264},
    {"model": "LPV-60-24", "volts": 24, "watts": 60}, {"model": "LPV-100-24", "volts": 24, "watts": 100.8},
    {"model": "LPV-150-24", "volts": 24, "watts": 151.2}, {"model": "HLG-240H-24", "volts": 24, "watts": 240},
    {"model": "HLG-320H-24", "volts": 24, "watts": 320},
]


def batch_for(clips):
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    one = []
    for m in [base_print(), cap_print()] + [clip_print()] * clips:
        b = m.bounding_box()
        one.append((b[3] - b[0], b[4] - b[1]))
    n = 1
    while M._pack(one * (n + 1), M.BED, v1.PART_GAP)[1] == 1:
        n += 1
    return n


def write_planner(path):
    plan = {"pitch": PITCH, "cap_len": CAP_TOP[0], "clip_gap": CLIP_MAX_GAP, "batch": [batch_for(k) for k in range(3)],
            "grams": {"base": round(grams(puck_base()), 2), "cap": round(grams(bullet_cap()), 2),
                      "clip": round(grams(cable_clip()), 2)},
            "types": LIGHT_TYPES, "supplies": SUPPLIES}
    tpl = open(os.path.join(HERE, "run_planner_template.html")).read()
    assert "/*PLANNER_JSON*/null" in tpl
    js = json.dumps(plan, separators=(",", ":")) + ";\nPLAN.clipsPerSpan = (pitch) => Math.max(0, Math.ceil((pitch - PLAN.cap_len) / PLAN.clip_gap) - 1)"
    html = tpl.replace("/*PLANNER_JSON*/null", js)
    html = html.replace("__VIEWER_URL__", LINKS["viewer"]).replace("__GUIDE_URL__", LINKS["guide"])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)}", file=sys.stderr)


# ================================================================= BOM
def bom_rows():
    import csv
    return list(csv.DictReader(open(os.path.join(HERE, "bom.csv"), encoding="utf-8")))


def write_bom():
    rows = bom_rows()

    def cell(s):
        return s.replace("|", "\\|")
    per = {"base": grams(puck_base()), "cap": grams(bullet_cap()), "clip": grams(cable_clip())}
    md = ["# Eave lights: bill of materials", "",
          "Generated by `eave_lights.py` from `bom.csv` and the model. The run planner works out the counts for your "
          f"eaves; the quantities here are per light point, per controller and per feed. Pitch {PITCH:.0f} mm.",
          "Prices are rough (US dollars, 2026-12-07).", "",
          "## Printed (ASA)", "", "| Part | Per | ASA |", "| --- | --- | ---: |",
          f"| Puck base | light point | {per['base']:.1f} g |", f"| Bullet cap | light point | {per['cap']:.1f} g |",
          f"| Cable clip | {clips_per_span()} per span | {per['clip']:.1f} g |",
          f"| Controller box | controller | {grams(box_body()):.0f} g |", f"| Box lid | controller | {grams(lid()):.0f} g |",
          f"| Spacing gauge (PLA is fine) | install | {sum(grams(p) for p in spacing_gauge()):.0f} g |", ""]
    for section, title in (("point", "Per light point"), ("controller", "Per controller"), ("feed", "Per power feed"),
                           ("run", "Per run")):
        sub = [r for r in rows if r["per"] == section]
        if not sub:
            continue
        md += [f"## {title}", "", "| Item | Qty | What to get | Where | ≈ each | Notes |",
               "| --- | ---: | --- | --- | ---: | --- |"]
        md += [f"| {cell(r['item'])} | {r['qty']} | {cell(r['spec'])} | {cell(r['where'])} | "
               f"{'$' + r['approx_usd'] if r['approx_usd'] else ''} | {cell(r['notes'])} |" for r in sub]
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
    parts = build()
    write_viewer(parts, os.path.join(OUT, "eave_lights_viewer.html"))
    write_planner(os.path.join(OUT, "run_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "eave_lights_pla_fit_check.3mf"), PLA_CONFIG)
    write_asa_config()
    plates, n = asa_plates()
    v1.write_3mf(plates, os.path.join(OUT, "eave_lights_asa_batch.3mf"), ASA_CONFIG)
    render_previews(parts)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "eave_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "eave_lights_viewer.html"))   # last: it lists the print files and BOM this run wrote
