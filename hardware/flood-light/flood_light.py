"""
Motion flood - concept model.

A twin-head security flood for over a door or a drive, on the yard's 12 V run. A sealed box on the wall holds the V2
board built for the MR16 (its Q1 dims both lamps together). Each side of the box has a boss, and on each boss an arm
that turns to tilt its head down; the head turns on the arm's end to splay it out. Each head is a finned printed can
with an MR16 lamp in a cradle behind a glass window. Under the board, behind the lid, are two sensors on J4: a PIR
(an AM312) whose lens comes through the lid, and a 24 GHz radar (an LD2410C) behind a thinned window in it. The PIR
sees someone come; the radar says how far away they are and keeps the light on while they stand still at the door.

The light runs on its own: it comes on full when someone comes into range after dusk, stays on while the radar still
sees them, and goes back to a dim glow (or off) a minute after they've gone. Home Assistant sees the light, the
motion, the presence and the distance, through ESPHome over Thread.

Printed (ASA; PLA first to check the fits):
  box     - on the wall, the board inside on four standoffs; the bosses for the arms on its sides. Print it back down.
  lid     - the PIR's hole and the radar's window. Print it face down.
  arm x2  - a post on the boss and a bar over the head, left and right. Print them bar down.
  head x2 - the finned can. Print it back down.
  cradle x2, bezel x2 - hold the lamp, clamp the glass. Print them lip down and top face down.
Bought: the V2 board, two MR16 lamps and GU5.3 sockets, two glass windows, an AM312, an LD2410C, glands, cord and
gaskets, heat-set inserts and screws, cable. See bom.csv.

Parametric: how high it goes, and how the heads are aimed.
    ../../.venv/bin/python flood_light.py                          # 2.4 m up, heads 35° down, splayed 15°
    ../../.venv/bin/python flood_light.py --height 3000 --tilt 45  # higher, aimed steeper
    ../../.venv/bin/python flood_light.py --quick                  # checks only

Frames: "box": X across (right as you face it), Y up, Z out of the wall, the back on the wall at z = 0. "head": the
lamp's axis on +Z, its pivot at the origin, Y up. "world": Z up, the ground at z = 0, the wall's face at y = 0 and
the yard toward -Y; the light centred on x = 0. Box to world is a quarter turn about X, then up by BOX_Z.

Run:   ../../.venv/bin/python flood_light.py  ->  out/flood_light_viewer.html, out/flood_planner.html,
       out/flood_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
WELL_DIR = os.path.normpath(os.path.join(HERE, "..", "well-light"))
sys.path[:0] = [V1_DIR, V2_DIR, WELL_DIR]
import spotlight as v1  # noqa: E402  shapes, the MR16, the gland, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the V2 board and its parts
import well_light as wl  # noqa: E402  the heat cap and the MR16's sums
from spotlight import box, poly, wire  # noqa: E402

SEG = 96


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= where it goes and how it's aimed (world, mm)
HEIGHT = _arg("--height", 2400.0)     # the arms' pivots above the ground
TILT = _arg("--tilt", 35.0)           # the heads, down from level
SPLAY = _arg("--splay", 15.0)         # each head turned out from straight ahead
MAX_TILT = 60.0
MIN_SPLAY, MAX_SPLAY = -15.0, 30.0

# ================================================================= the box (box frame)
WALL, BOX_BACK = 3.0, 3.0
BOX_WI = 92.0                         # inside: the board is 85.2 mm across
IY0, IY1 = -70.0, 46.0                # inside: a bay under the board for the sensors and the glands
BOX_HI, BOX_YC = IY1 - IY0, (IY0 + IY1) / 2
BOX_RI = 3.0
BOARD_Z0 = 25.0                       # the board's back face: J1's plug hangs 20 mm under it
DZ = BOARD_Z0 - v2.PCB_Z0             # the V2 model's board frame into the box's
RIM_Z = 46.0                          # 2 mm over the XIAO, the tallest part, under the lid's plug
LID_T, LID_PLUG = 4.0, 2.0
TOP_Z = RIM_Z + LID_T
RIM_W = 11.0                          # the rim's face, out from the inside edge
FLANGE_T = 8.0                        # the rim's flange, then a 45° chamfer down to the wall
FLANGE_Z0 = RIM_Z - FLANGE_T - (RIM_W - WALL)
GROOVE_W, GROOVE_D, GROOVE_OFF = v2.GROOVE_W, v2.GROOVE_D, 3.3   # 2 mm cord, 25 % squeeze (as V2 and the eave box)
CORD_D = 2.0
INSERT_D, INSERT_DEPTH = v2.INSERT_D, 7.0          # M3 heat-set inserts
INSERT_OFF = 7.5
LID_INSERTS = [(x, IY1 + INSERT_OFF) for x in (-28.0, 28.0)] + [(x, IY0 - INSERT_OFF) for x in (-28.0, 28.0)] + \
              [(s * (BOX_WI / 2 + INSERT_OFF), 18.0) for s in (-1, 1)]
STANDOFF_R = 4.0
WALL_SCREWS = [(-30.0, 30.0), (30.0, 30.0), (-14.0, -56.0), (14.0, -56.0)]   # #8 screws through the back
SCREW_D, CSK_D = 4.4, 8.8
GLAND_Z = 15.0                        # three glands in the bottom wall: the supply, and a lead from each head
GLANDS_X = (-28.0, 0.0, 28.0)
GLAND_SPOT_R = 12.5                   # inside, the bottom wall is thinned to the gland's 2 mm round each one

# the sensors, in the bay, behind the lid
PIR_XY = (-18.0, -50.0)               # an AM312: its lens through a hole in the lid
PIR_LENS_R, PIR_LENS_H = 5.0, 8.5     # the lens and its collar, from the housing's face
PIR_BODY_R, PIR_BODY_H = 6.2, 6.0     # its housing, against the lid's inside
PIR_PCB = (10.5, 13.0, 1.2)
PIR_HOLE_R = 5.2
RADAR_XY = (16.0, -50.0)              # an LD2410C, 22 x 16 mm, in a pocket in the lid
RADAR = (22.0, 16.0, 1.6)
RADAR_PARTS_T = 2.5                   # its parts, on the back
WINDOW_T = 1.2                        # the lid left in front of the radar's antennas

# J4 on the board (hardware/board-v2/lib/breakout.tsx), as the parking guide's
J4_Y = 28.46
J4 = {"D8": (3.81, J4_Y - 5.08), "D9": (6.35, J4_Y - 5.08), "D10": (8.89, J4_Y - 5.08),
      "3V3": (-1.27, J4_Y - 2.54), "GND": (-1.27, J4_Y + 2.54), "5V": (-3.81, J4_Y + 5.08)}

# ================================================================= the arms (box frame, the right one; the left mirrors it)
ARM_Y, ARM_Z = -30.0, 36.0            # the tilt axis, along X, through the boss
BOSS_X0 = BOX_WI / 2 + WALL           # the side wall's outside
BOSS_X1 = BOX_WI / 2 + RIM_W + 1.5    # the boss's face: clear of the rim's flange
BOSS_HW = 12.0                        # half its height (Y)
M4_INSERT_D, M4_INSERT_L = 5.6, 8.1
POST_T, POST_HW = 10.0, 10.0          # the arm's post on the boss: thickness (X), half its width (Z)
HEAD_OUT = 36.0                       # the head's pivot, out past the post's outer face
HEAD_FWD = 40.0                       # and forward of the tilt axis, so the head's back and its gland clear the wall
BAR_T = 8.0
WASHER_T = 0.5

# ================================================================= the head (head frame: the lamp's axis on +Z)
LAMP_R = v1.BULB_D / 2                # an MR16: 50 mm across its rim
LAMP_L = v1.BULB_L                    # rim face to the pins' base
HEAD_RO, FIN_RO = 31.5, 37.0          # the body, and its fins
FINS = [22.5 + 45.0 * k for k in range(8)]          # none at the top or the bottom, where the pads are
FIN_T, FIN_Z = 2.4, (-14.0, 26.0)
HB = 30.0                             # the back face, behind the pivot
BACK_R = 20.0                         # the back face's radius, then 45° out to the body
BACK_T = 3.0
RIM_ZH = 31.0                         # the lamp's rim face
CR_RI, CR_T = LAMP_R + 0.4, 2.0       # the cradle's band, as the well light's
CR_H, CR_LIP = 12.0, 1.5
CR_LIP_RI = LAMP_R - 1.8
CLIP_ZH = RIM_ZH - 2.6                # the lamp's spring clip, just behind its rim
BORE_F = CR_RI + CR_T + 0.4           # the bore the cradle slides into
BORE_R = LAMP_R + 0.6                 # behind the cradle's shoulder
SEAT_ZH = RIM_ZH + CR_LIP + 1.5       # the window's seat: the flange's face
FL_RO, FL_T = 40.0, 8.0               # the flange, then 45° down to the body
GLASS_R, GLASS_T = 31.5, 3.0          # a 63 mm round of 3 mm toughened glass
GASKET_T, GASKET_SQ = 1.0, 0.75       # a ring of 1 mm EPDM under it, squeezed to 75 %
GASKET_RI = BORE_F + 0.3
GLASS_Z0 = SEAT_ZH + GASKET_T * GASKET_SQ
GLASS_Z1 = GLASS_Z0 + GLASS_T
BEZ_LIP_T, BEZ_RI = 2.5, 26.0
BEZ_TOP = GLASS_Z1 + BEZ_LIP_T
SKIRT_RI = GLASS_R + 0.5
BEZ_SCREW_R, BEZ_SCREWS = 36.0, 3
PAD_HW, PAD_Z1 = 8.0, 8.0             # the pad on top for the arm's screw: half its width, its front
SOCKET = v1.SOCKET                    # GU5.3 ceramic socket, 20 x 12 x 11 mm


def head_x():
    """The head's pivot (the right one), box frame X."""
    return BOSS_X1 + POST_T + HEAD_OUT


# ================================================================= the wall, the door and the ground (world)
BOX_Z = HEIGHT - ARM_Y                # box frame y = 0 in the world
DOOR_W, DOOR_H = 900.0, 2030.0
WALL_W, WALL_H, WALL_D = 3600.0, 3000.0, 200.0
PATH_W, PATH_L = 1200.0, 8000.0
CABLE_D = 6.5


# ================================================================= helpers
def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def ring(r_out, r_in, z0, z1, seg=SEG):
    return cyl(r_out, z0, z1, seg=seg) - cyl(r_in, z0 - 1, z1 + 1, seg=seg)


def xcyl(r, x0, x1, y, z, seg=32):
    return Manifold.cylinder(x1 - x0, r, circular_segments=seg).rotate((0, 90, 0)).translate((x0, y, z))


def ycyl(r, y0, y1, x, z, seg=32):
    return Manifold.cylinder(y1 - y0, r, circular_segments=seg).rotate((-90, 0, 0)).translate((x, y0, z))


def union(ms):
    ms = [m for m in ms if not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if len(ms) > 1 else (ms[0] if ms else Manifold())


def polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def torus(r, cs_r, z, seg=SEG):
    return CrossSection.circle(cs_r, 24).translate((r, 0)).revolve(seg).translate((0, 0, z))


def rrect(w, h, r, cx=0.0, cy=0.0):
    r = max(0.01, min(r, w / 2 - 0.01, h / 2 - 0.01))
    return CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 48) \
        .translate((cx, cy))


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def inner_cs(grow=0.0):
    return rrect(BOX_WI + 2 * grow, BOX_HI + 2 * grow, BOX_RI + grow, 0.0, BOX_YC)


def countersink(x, y, top):
    return cyl(SCREW_D / 2, -1, top + 1, x, y, 32) + \
        Manifold.cylinder(CSK_D / 2, SCREW_D / 2, CSK_D / 2, circular_segments=32).translate((x, y, -0.01))


def mirror_x(m):
    return m.mirror((1, 0, 0))


# ================================================================= the box
def box_body():
    """Print it back down. The rim's flange stands on a 45° chamfer; the glands' holes in the bottom wall print
    sideways (clean the top of each if it sags); the bosses for the arms run down to the bed."""
    out_w = inner_cs(WALL)
    shell = slab(out_w, 0, RIM_Z)
    flange = Manifold.batch_hull([slab(out_w, FLANGE_Z0, FLANGE_Z0 + 0.01), slab(inner_cs(RIM_W), RIM_Z - FLANGE_T, RIM_Z)])
    bosses = []
    for s in (-1, 1):
        b = box(BOSS_X0 - 1.0, ARM_Y - BOSS_HW, 0, BOSS_X1, ARM_Y + BOSS_HW, RIM_Z)
        bosses.append(b if s > 0 else mirror_x(b))
    m = union([shell, flange] + bosses)
    cuts = [slab(inner_cs(), BOX_BACK, RIM_Z + 1), groove()]
    cuts += [cyl(INSERT_D / 2, RIM_Z - INSERT_DEPTH, RIM_Z + 1, x, y, 32) for x, y in LID_INSERTS]
    cuts += [countersink(x, y, BOX_BACK) for x, y in WALL_SCREWS]
    for x in GLANDS_X:
        cuts.append(ycyl(v1.GLAND_HOLE_D / 2, IY0 - WALL - 1, IY0 + 1, x, GLAND_Z, 48))
        cuts.append(ycyl(GLAND_SPOT_R, IY0 - WALL + v1.GLAND_WALL, IY0 + 0.5, x, GLAND_Z, 48))
    bolt = xcyl(M4_INSERT_D / 2, BOSS_X1 - M4_INSERT_L - 0.5, BOSS_X1 + 1, ARM_Y, ARM_Z, 32)
    cuts += [bolt, mirror_x(bolt)]
    m = m - union(cuts)
    stand = [cyl(STANDOFF_R, BOX_BACK - 0.01, BOARD_Z0, x, y, 32) for x, y in v2.RODS]
    m = m + union(stand)
    return m - union([cyl(INSERT_D / 2, BOARD_Z0 - 6.5, BOARD_Z0 + 1, x, y, 32) for x, y in v2.RODS])


def groove():
    c = inner_cs(GROOVE_OFF + GROOVE_W / 2) - inner_cs(GROOVE_OFF - GROOVE_W / 2)
    return slab(c, RIM_Z - GROOVE_D, RIM_Z + 1)


def groove_len():
    r = BOX_RI + GROOVE_OFF
    return 2 * (BOX_WI + BOX_HI) - 8 * BOX_RI + 2 * math.pi * r


def cord():
    c = inner_cs(GROOVE_OFF + CORD_D / 2) - inner_cs(GROOVE_OFF - CORD_D / 2)
    return slab(c, RIM_Z - GROOVE_D, RIM_Z - GROOVE_D + CORD_D)


def lid():
    """Print it face down. A shallow plug locates it in the opening; the cord in the rim seals against its face. The
    PIR's lens comes through a hole; the radar sits in a pocket that leaves 1.2 mm of the lid in front of it."""
    plate = slab(inner_cs(RIM_W), RIM_Z, TOP_Z)
    plug = slab(inner_cs(-0.5), RIM_Z - LID_PLUG, RIM_Z + 0.01)
    holes = [cyl(1.7, RIM_Z - 1, TOP_Z + 1, x, y, 24) for x, y in LID_INSERTS]
    holes.append(cyl(PIR_HOLE_R, RIM_Z - LID_PLUG - 1, TOP_Z + 1, *PIR_XY, 48))
    rx, ry = RADAR_XY
    holes.append(box(rx - RADAR[0] / 2 - 0.4, ry - RADAR[1] / 2 - 0.4, RIM_Z - LID_PLUG - 1,
                     rx + RADAR[0] / 2 + 0.4, ry + RADAR[1] / 2 + 0.4, TOP_Z - WINDOW_T))
    return (plate + plug) - union(holes)


def lid_screws():
    return union([cyl(2.75, TOP_Z, TOP_Z + 2.4, x, y, 24) + cyl(1.5, RIM_Z - 6, TOP_Z, x, y, 16) for x, y in LID_INSERTS])


def box_inserts():
    pts = [(x, y, RIM_Z) for x, y in LID_INSERTS] + [(x, y, BOARD_Z0) for x, y in v2.RODS]
    return union([cyl(INSERT_D / 2 + 0.3, z - 5.7, z, x, y, 24) - cyl(1.5, z - 6, z + 1, x, y, 16) for x, y, z in pts])


def boss_inserts():
    one = xcyl(M4_INSERT_D / 2 + 0.3, BOSS_X1 - M4_INSERT_L, BOSS_X1 - 0.1, ARM_Y, ARM_Z, 24) - \
        xcyl(1.9, BOSS_X1 - 9, BOSS_X1, ARM_Y, ARM_Z, 16)
    return one + mirror_x(one)


def wall_screws():
    return union([Manifold.cylinder(CSK_D / 2 - 0.6, 2.0, CSK_D / 2 - 0.3, circular_segments=24).translate((x, y, 0.4))
                  + cyl(2.0, -40, 0.4, x, y, 16) for x, y in WALL_SCREWS])


def glands():
    g = v1.gland().rotate((-90, 0, 0))
    return union([g.translate((x, IY0 - WALL, GLAND_Z)) for x in GLANDS_X])


# ================================================================= the board (V2, built for the MR16)
def bd(m):
    return m.translate((0, 0, DZ))


def board():
    return bd(v2.pcb())


def board_parts():
    q1 = box(-7.5 - 5.2, -16.2 - 7.5, v2.PCB_Z1, -7.5 + 5.2, -16.2 + 7.5, v2.PCB_Z1 + 4.6)    # Q1, IRLZ44N laid flat
    return bd(union([v2.tb_led(), v2.tb_in(), v2.power_parts(), v2.logic_parts(), v2.xiao_socket(), q1]))


def board_xiao():
    return bd(v2.xiao_board() + v2.xiao_metal())


def board_screws():
    z = BOARD_Z0 + v2.PCB_T
    return union([cyl(2.75, z, z + 1.65, x, y, 24) for x, y in v2.RODS])


def wago():
    """A WAGO 221-413 on the floor of the bay: the two heads' lamps in parallel, to J2."""
    return box(-43.0, -40.0, BOX_BACK, -24.0, -27.0, BOX_BACK + 8.0)


# ================================================================= the sensors
def pir():
    """An AM312: its lens and collar through the lid, its housing against the plug's face, its board behind."""
    x, y = PIR_XY
    z_face = RIM_Z - LID_PLUG
    housing = cyl(PIR_BODY_R, z_face - PIR_BODY_H, z_face, x, y, 48)
    lens = cyl(PIR_LENS_R, z_face, z_face + PIR_LENS_H - PIR_LENS_R, x, y, 48) + \
        (Manifold.sphere(PIR_LENS_R, 48) ^ cyl(PIR_LENS_R, 0, PIR_LENS_R)).translate((x, y, z_face + PIR_LENS_H - PIR_LENS_R))
    pcb = box(x - PIR_PCB[0] / 2, y - PIR_PCB[1] / 2 - 3.0, z_face - PIR_BODY_H - PIR_PCB[2], x + PIR_PCB[0] / 2,
              y + PIR_PCB[1] / 2 - 3.0, z_face - PIR_BODY_H)
    return union([housing, pcb]), lens


def pir_body():
    return pir()[0]


def pir_lens():
    return pir()[1]


def radar():
    """An LD2410C in the lid's pocket, its antennas toward the window, its parts and pins behind."""
    rx, ry = RADAR_XY
    z1 = TOP_Z - WINDOW_T - 0.1
    pcb = box(rx - RADAR[0] / 2, ry - RADAR[1] / 2, z1 - RADAR[2], rx + RADAR[0] / 2, ry + RADAR[1] / 2, z1)
    parts = box(rx - 8.0, ry - 6.0, z1 - RADAR[2] - RADAR_PARTS_T, rx + 9.0, ry + 6.0, z1 - RADAR[2])
    pins = box(rx + RADAR[0] / 2 - 2.6, ry - 6.4, z1 - RADAR[2] - 8.0, rx + RADAR[0] / 2 - 0.2, ry + 6.4, z1 - RADAR[2])
    return union([pcb, parts, pins])


def wires_inside():
    """The supply from its gland to J1's plug, the lamps' leads to the WAGO and J2, the NTC's to J3, and the sensors'
    to J4. Drawn, not checked."""
    zf = DZ + v2.PCB_Z1
    out = []
    sup = [(0.0, IY0 + 7.0, GLAND_Z), (0.0, IY0 + 14.0, GLAND_Z), (2.0, -30.0, 12.0), (0.0, -24.0, BOARD_Z0 - 18.0)]
    out.append(wire(sup, 1.3, 10))
    for x in (-28.0, 28.0):
        out.append(wire([(x, IY0 + 7.0, GLAND_Z), (x, IY0 + 12.0, GLAND_Z), (-30.0 + (x > 0) * 4.0, -45.0, 10.0),
                         (-30.0, -33.5, BOX_BACK + 7.0)], 1.0, 10))
    out.append(wire([(-21.0, -33.5, BOX_BACK + 5.0), (-12.0, -36.0, 18.0), (-3.0, -36.0, zf + 6.0), (-3.0, -29.0, zf + 4.0)],
                    1.0, 10))
    out.append(wire([(28.0, IY0 + 12.0, GLAND_Z + 3.0), (40.0, -40.0, 22.0), (40.0, 20.0, zf + 8.0), (-27.0, 16.0, zf + 10.0)],
                    0.5, 8))
    x, y = PIR_XY
    pz = RIM_Z - LID_PLUG - PIR_BODY_H - PIR_PCB[2]
    for k, pin in enumerate(("3V3", "GND", "D10")):
        jx, jy = J4[pin]
        out.append(wire([(x - 2.0 + 2.0 * k, y - 6.0, pz), (x - 2.0 + 2.0 * k, y - 4.0, pz - 6.0), (-40.0 + k * 1.2, -30.0, 30.0),
                         (-40.0 + k * 1.2, 30.0, zf + 6.0), (jx, jy + 1.5, zf + 4.0), (jx, jy, zf + 0.3)], 0.45, 6))
    rx, ry = RADAR_XY
    rz = TOP_Z - WINDOW_T - RADAR[2] - 8.0
    for k, pin in enumerate(("5V", "GND", "D8", "D9")):
        jx, jy = J4[pin]
        out.append(wire([(rx + RADAR[0] / 2 - 1.4, ry - 5.0 + 3.3 * k, rz), (38.0, -38.0 + k * 1.2, 28.0),
                         (38.0, 30.0, zf + 7.0), (jx, jy + 1.5, zf + 4.0), (jx, jy, zf + 0.3)], 0.45, 6))
    return union(out)


# ================================================================= the head (head frame)
def head_profile():
    z_fl = SEAT_ZH - FL_T
    z_cone = z_fl - (FL_RO - HEAD_RO)
    return poly([(0, -HB), (BACK_R, -HB), (HEAD_RO, -HB + (HEAD_RO - BACK_R)), (HEAD_RO, z_cone), (FL_RO, z_fl),
                 (FL_RO, SEAT_ZH), (0, SEAT_ZH)])


def bez_screw_xy():
    return [polar(BEZ_SCREW_R, 90.0 + k * 360.0 / BEZ_SCREWS) for k in range(BEZ_SCREWS)]


def head():
    """The finned can. The back face takes a gland; the pad on top takes the arm's screw; the flange's face is the
    window's seat. Inside, the cradle slides in to a shoulder. Print it back down."""
    body = head_profile().revolve(SEG)
    fins = []
    for a in FINS:
        f = box(HEAD_RO - 1.0, -FIN_T / 2, FIN_Z[0], FIN_RO, FIN_T / 2, FIN_Z[1]).rotate((0, 0, a))
        fins.append(f)
    pad = box(-PAD_HW, BACK_R - 1.0, -HB, PAD_HW, FIN_RO, PAD_Z1)
    body = union([body, pad] + fins)
    shoulder_z = RIM_ZH - CR_H
    cuts = [cyl(BORE_F, shoulder_z, SEAT_ZH + 1), cyl(BORE_R, -HB + BACK_T, shoulder_z + 0.01)]
    cuts.append(cyl(v1.GLAND_HOLE_D / 2, -HB - 1, -HB + BACK_T + 1, seg=48))
    cuts.append(cyl(v1.GLAND_AF / 2 + 2.5, -HB + v1.GLAND_WALL, -HB + BACK_T + 0.01, seg=48))
    cuts.append(ycyl(M4_INSERT_D / 2, FIN_RO - M4_INSERT_L - 0.5, FIN_RO + 1, 0.0, 0.0, 32))
    for x, y in bez_screw_xy():
        cuts.append(cyl(INSERT_D / 2, SEAT_ZH - 6.5, SEAT_ZH + 1, x, y, 32))
    return body - union(cuts)


def cradle():
    """Holds the lamp by its rim, as the well light's, without the pins. Print it lip down."""
    z0 = RIM_ZH - CR_H
    band = ring(CR_RI + CR_T, CR_RI, z0, RIM_ZH) + ring(CR_RI + CR_T, CR_LIP_RI, RIM_ZH, RIM_ZH + CR_LIP)
    return band - ring(CR_RI + 1.0, CR_RI - 0.5, CLIP_ZH - 0.7, CLIP_ZH + 0.7)


def bezel():
    """Clamps the glass: a lip over its edge, a skirt down onto the flange, so the screws stop when the gasket is
    squeezed by a quarter. Print it top face down."""
    prof = poly([(BEZ_RI, BEZ_TOP), (FL_RO - 1.0, BEZ_TOP), (FL_RO, BEZ_TOP - 1.0), (FL_RO, SEAT_ZH),
                 (SKIRT_RI, SEAT_ZH), (SKIRT_RI, GLASS_Z1), (BEZ_RI, GLASS_Z1)])
    b = prof.revolve(SEG)
    for x, y in bez_screw_xy():
        b -= cyl(1.7, SEAT_ZH - 1, BEZ_TOP + 1, x, y, 24)
        b -= cyl(2.9, BEZ_TOP - 1.6, BEZ_TOP + 1, x, y, 24)
    return b


def glass():
    return cyl(GLASS_R, GLASS_Z0, GLASS_Z1)


def gasket():
    return ring(GLASS_R, GASKET_RI, SEAT_ZH, GLASS_Z0)


def lamp():
    return v1.bulb().translate((0, 0, RIM_ZH - v1.PIN_BASE_Z - LAMP_L))


def lamp_face():
    return cyl(LAMP_R - 1.6, RIM_ZH - 0.6, RIM_ZH + 0.01)


def socket():
    sx, sy, sh = SOCKET
    z1 = RIM_ZH - LAMP_L + 5.0
    return box(-sx / 2, -sy / 2, z1 - sh, sx / 2, sy / 2, z1)


def clip():
    return torus(CR_RI + 0.2, 0.55, CLIP_ZH)


def ntc():
    return Manifold.sphere(1.6, 16).translate((0, -19.5, RIM_ZH - 24.0))


def head_gland():
    return v1.gland().translate((0, 0, -HB))


def head_inserts():
    out = [ycyl(M4_INSERT_D / 2 + 0.3, FIN_RO - M4_INSERT_L, FIN_RO - 0.1, 0, 0, 24) - ycyl(1.9, FIN_RO - 9, FIN_RO, 0, 0, 16)]
    out += [cyl(INSERT_D / 2 + 0.3, SEAT_ZH - 5.7, SEAT_ZH - 0.1, x, y, 24) - cyl(1.4, SEAT_ZH - 6, SEAT_ZH, x, y, 16)
            for x, y in bez_screw_xy()]
    return union(out)


def bezel_screws():
    return union([cyl(2.75, BEZ_TOP - 1.6, BEZ_TOP + 0.4, x, y, 24) + cyl(1.4, SEAT_ZH - 6.0, BEZ_TOP - 1.6, x, y, 16)
                  for x, y in bez_screw_xy()])


# ================================================================= the arm (box frame, the right one)
def arm():
    """The post on the boss (the tilt bolt through it) and a bar over the head, out and forward to the head's pivot.
    Print it bar down: the post stands up off the bar."""
    hx, hz = head_x(), ARM_Z + HEAD_FWD
    y_bar0 = ARM_Y + FIN_RO + WASHER_T
    y_bar1 = y_bar0 + BAR_T
    post = box(BOSS_X1, ARM_Y - BOSS_HW, ARM_Z - POST_HW, BOSS_X1 + POST_T, y_bar1, ARM_Z + POST_HW)
    # the bar: a hull in X-Z from the post to the head's pivot, extruded in Y
    cs = CrossSection.batch_hull([CrossSection.square((POST_T, 2 * POST_HW)).translate((BOSS_X1, ARM_Z - POST_HW)),
                                  CrossSection.circle(10.0, 48).translate((hx, hz))])
    bar = cs.extrude(BAR_T).rotate((90, 0, 0)).translate((0, y_bar1, 0))
    m = post + bar
    m -= xcyl(2.2, BOSS_X1 - 1, BOSS_X1 + POST_T + 1, ARM_Y, ARM_Z, 32)                 # the tilt bolt
    m -= xcyl(4.6, BOSS_X1 + POST_T - 3.0, BOSS_X1 + POST_T + 1, ARM_Y, ARM_Z, 32)      # its head, set in
    m -= ycyl(2.2, y_bar0 - 1, y_bar1 + 1, hx, hz, 32)                                  # the head's screw
    m -= ycyl(4.6, y_bar1 - 2.0, y_bar1 + 1, hx, hz, 32)
    return m


def arm_screws():
    hx, hz = head_x(), ARM_Z + HEAD_FWD
    y_bar1 = ARM_Y + FIN_RO + WASHER_T + BAR_T
    tilt_bolt = xcyl(4.0, BOSS_X1 + POST_T - 2.8, BOSS_X1 + POST_T - 0.2, ARM_Y, ARM_Z, 24) + \
        xcyl(1.9, BOSS_X1 - 8.0, BOSS_X1 + POST_T - 2.8, ARM_Y, ARM_Z, 16)
    pivot = ycyl(4.0, y_bar1 - 1.8, y_bar1 + 0.4, hx, hz, 24) + ycyl(1.9, ARM_Y + FIN_RO - 8.0, y_bar1 - 1.8, hx, hz, 16)
    washer = ycyl(4.5, ARM_Y + FIN_RO, ARM_Y + FIN_RO + WASHER_T, hx, hz, 24) - ycyl(2.2, ARM_Y + FIN_RO - 1, ARM_Y + FIN_RO + 1, hx, hz, 16)
    return union([tilt_bolt, pivot, washer])


# ================================================================= posing the heads (box frame)
def head_to_box(m):
    """Head frame into the box frame, the right head, untilted and unsplayed."""
    return m.translate((head_x(), ARM_Y, ARM_Z + HEAD_FWD))


def pose(m, side, tilt=None, splay=None, splays=True):
    """A part of the right side, made in the box frame untilted and unsplayed: splayed about the head's pivot (box Y),
    tilted about the arm's bolt (box X), then mirrored for the left side."""
    t = TILT if tilt is None else tilt
    s = SPLAY if splay is None else splay
    hx, hz = head_x(), ARM_Z + HEAD_FWD
    if splays:
        m = m.translate((-hx, 0, -hz)).rotate((0, s, 0)).translate((hx, 0, hz))
    m = m.translate((0, -ARM_Y, -ARM_Z)).rotate((t, 0, 0)).translate((0, ARM_Y, ARM_Z))
    return m if side > 0 else mirror_x(m)


def pose_pt(p, side, tilt=None, splay=None):
    t = math.radians(TILT if tilt is None else tilt)
    s = math.radians(SPLAY if splay is None else splay)
    hx, hz = head_x(), ARM_Z + HEAD_FWD
    x, y, z = p[0] - hx, p[1], p[2] - hz
    x, z = x * math.cos(s) + z * math.sin(s), -x * math.sin(s) + z * math.cos(s)
    x, y, z = x + hx, y - ARM_Y, z + hz - ARM_Z
    y, z = y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)
    return (x if side > 0 else -x, y + ARM_Y, z + ARM_Z)


def to_world(m):
    return m.rotate((90, 0, 0)).translate((0, 0, BOX_Z))


def to_world_pt(p):
    return (p[0], -p[2], p[1] + BOX_Z)


# ================================================================= the scene (world)
def house_wall():
    w = box(-WALL_W / 2, 0.0, 0.0, WALL_W / 2, WALL_D, WALL_H)
    return w - box(-DOOR_W / 2, -1.0, -1.0, DOOR_W / 2, 60.0, DOOR_H)


def door():
    d = box(-DOOR_W / 2 + 20, 40.0, 0.0, DOOR_W / 2 - 20, 85.0, DOOR_H - 20)
    return d + box(-DOOR_W / 2, 30.0, DOOR_H - 20, DOOR_W / 2, 60.0, DOOR_H)


def ground():
    return box(-4500, -PATH_L - 1500, -60.0, 4500, 1200.0, 0.0) - box(-PATH_W / 2, -PATH_L, -61, PATH_W / 2, 1, 1)


def path():
    return box(-PATH_W / 2, -PATH_L, -60.0, PATH_W / 2, 0.0, -2.0)


def supply_tail():
    x, z = 0.0, BOX_Z + IY0 - WALL - 15.5
    return wire([(x, -GLAND_Z, z), (x, -GLAND_Z, z - 120.0), (x, -GLAND_Z * 0.5, z - 220.0), (x + 400.0, -10.0, z - 260.0),
                 (WALL_W / 2 - 100, -10.0, z - 260.0)], CABLE_D / 2, 16)


def head_lead(side):
    """From the head's gland, down in a drip loop and up into the box's bottom wall. Drawn at the default aim."""
    g = to_world_pt(pose_pt(head_to_box_pt((0, 0, -HB - 15.5)), side))
    bx = 28.0 * side
    b = to_world_pt((bx, IY0 - WALL - 15.5, GLAND_Z))
    low = min(g[2], b[2]) - 70.0
    return wire([g, (g[0], g[1] + 10.0, g[2] - 30.0), (g[0] * 0.7 + b[0] * 0.3, b[1], low), (b[0], b[1], low + 20.0), b],
                CABLE_D / 2, 16)


def head_to_box_pt(p):
    return (p[0] + head_x(), p[1] + ARM_Y, p[2] + ARM_Z + HEAD_FWD)


# ================================================================= the sums (the planner re-does these in JavaScript)
SUPPLY_V = wl.SUPPLY_V
BRIDGE_V = wl.BRIDGE_V
BOARD_W = wl.BOARD_W
SENSOR_W = 0.5          # the radar draws about 80 mA at 5 V, through U1; the PIR next to nothing
F1_HOLD_A = wl.F1_HOLD_A
LAMP_MIN_V = wl.LAMP_MIN_V
AWG_OHM_M = wl.AWG_OHM_M
CD_FACTOR = wl.CD_FACTOR
HOT_C, CUT_C, HOT_FLOOR, OFF_C = wl.HOT_C, wl.CUT_C, wl.HOT_FLOOR, wl.OFF_C
LAMP_W, LAMP_LM, BEAM = 3.0, 250.0, 60.0    # a 3 W, 250 lm, 60° MR16 in each head; the planner takes yours
HEADS = 2
PIR_HALF, PIR_M = 50.0, 4.0    # an AM312: a cone about 100° across, 3 to 5 m
RADAR_HALF, RADAR_MAX_M = 60.0, 6.0         # an LD2410C: ±60°, eight 0.75 m gates
RANGE_M = 4.5           # the radar's reach the light acts on
PERSON = 1.0            # the middle of someone walking, above the ground
LIT_LUX = 5.0           # enough to see a face by
LEAD_AWG = "16"
LEAD_M = 8.0            # from the tee on the yard's run
AMBIENT = 30.0          # a summer night under the eave
RTH = 12.0              # a head in still air, K a watt on the lamp's back: a guess until it's measured
HOLD_S = 60.0           # on this long after the last sighting
NEED_BOTH = True        # the PIR and the radar both, to come on
GLOW = 0.15             # the evening's glow, until lights-off; 0 for dark
FULL = 1.0
PINS = {"lamp": "D2", "ntc": "D1", "pir": "D10", "uart_tx": "D8", "uart_rx": "D9"}


def flood_step(st, t, pir, dist, dark, evening, hold=HOLD_S, rng=RANGE_M, both=NEED_BOTH, glow=GLOW, full=FULL):
    """One tick of the light's logic: st holds "on" and "last" (s). pir is the PIR's output; dist is the radar's
    nearest target in metres, or -1 for none. Daylight turns it off. After dark, the PIR brings it on (with the radar
    seeing someone in range too, if both); while it's on, either keeps it on; hold s after the last, it goes back to
    the glow (in the evening) or off. Returns the brightness. The viewer, the planner and firmware/packages/flood.h do
    the same."""
    seen = 0.0 <= dist <= rng
    if not dark:
        st["on"] = False
    elif pir and (seen or not both):
        st["on"] = True
        st["last"] = t
    elif st["on"] and (seen or pir):
        st["last"] = t
    if st["on"] and t - st["last"] >= hold:
        st["on"] = False
    if st["on"]:
        return full
    return glow if (evening and dark) else 0.0


def zone(h, person, half, rng):
    """Where a sensor facing straight out, h m up, sees someone: from where they come into its cone to where they go
    out of range, along the ground, in metres."""
    dh = h - person
    near = dh / math.tan(math.radians(half)) if dh > 0 else 0.0
    far = math.sqrt(rng * rng - dh * dh) if rng > dh else 0.0
    return {"near": near, "far": far, "ok": far > near}


def lux_at(x, d, h, tilt, splay, beam, cd, heads, hx):
    """The light on the ground at (x across, d out from the wall), from the heads h m up and hx either side, each
    tilted and splayed out. Each lamp's light falls off from its axis as 0.5 ** ((angle / half beam) ** 2): half at
    the beam's edge."""
    th, sp, half = math.radians(tilt), math.radians(splay), math.radians(beam / 2)
    e = 0.0
    sides = (1, -1) if heads > 1 else (0,)
    for s in sides:
        dx, dy, dz = s * math.sin(sp) * math.cos(th), math.cos(sp) * math.cos(th), -math.sin(th)
        vx, vy, vz = x - s * hx, d, -h
        r = math.sqrt(vx * vx + vy * vy + vz * vz)
        c = max(-1.0, min(1.0, (dx * vx + dy * vy + dz * vz) / r))
        a = math.acos(c)
        e += cd * 0.5 ** ((a / half) ** 2) * (h / r) / (r * r)
    return e


def head_steady(lamp_w, ambient, rth, bright):
    """Where a head settles: its brightness under the heat cap, and the temperature then (the well light's sums, with
    no board in the head)."""
    def temp(b):
        return ambient + rth * lamp_w * b
    if wl.heat_cap(temp(bright)) >= bright:
        return bright, temp(bright)
    lo, hi = 0.0, bright
    for _ in range(40):
        mid = (lo + hi) / 2
        if wl.heat_cap(temp(mid)) >= mid:
            lo = mid
        else:
            hi = mid
    return lo, temp(lo)


def cover_plan(h=HEIGHT / 1000, tilt=TILT, splay=SPLAY, beam=BEAM, lm=LAMP_LM, lamp_w=LAMP_W, heads=HEADS,
               pir_m=PIR_M, rng=RANGE_M, person=PERSON, both=NEED_BOTH, lead=LEAD_M, awg=LEAD_AWG, ambient=AMBIENT,
               rth=RTH, glow=GLOW, hx=None):
    """Where the light lands and how bright, where the sensors see someone, the volts and the watts, and how warm the
    heads get. Lengths in metres, angles in degrees."""
    if hx is None:
        hx = head_x() / 1000
    hx = hx if heads > 1 else 0.0
    half = math.radians(beam / 2)
    th = math.radians(tilt)
    cd = CD_FACTOR * lm / (2 * math.pi * (1 - math.cos(half)))
    d_aim = h / math.tan(th) if th > 0 else 99.0
    near = h / math.tan(min(th + half, math.radians(89.9)))
    far = h / math.tan(th - half) if th - half > math.radians(0.5) else -1.0
    ax = hx + d_aim * math.sin(math.radians(splay)) if heads > 1 else 0.0
    ay = d_aim * math.cos(math.radians(splay)) if heads > 1 else d_aim
    e_aim = lux_at(ax, ay, h, tilt, splay, beam, cd, heads, hx)
    e_door = lux_at(0.0, 0.5, h, tilt, splay, beam, cd, heads, hx)
    p = zone(h, person, PIR_HALF, pir_m)
    r = zone(h, person, RADAR_HALF, rng)
    if both:
        t_near, t_far = max(p["near"], r["near"]), min(p["far"], r["far"])
    else:
        t_near, t_far = p["near"], p["far"]
    t_ok = t_far > t_near
    e_far = lux_at(0.0, t_far, h, tilt, splay, beam, cd, heads, hx) if t_ok else 0.0
    w_lamps = heads * lamp_w
    w_full = w_lamps + BOARD_W + SENSOR_W
    amps = w_full / SUPPLY_V
    v_box = SUPPLY_V - 2 * AWG_OHM_M[awg] * lead * amps
    v_lamp = v_box - BRIDGE_V
    b_eff, temp = head_steady(lamp_w, ambient, rth, 1.0)
    return {"cd": cd, "d_aim": d_aim, "near": near, "far": far, "e_aim": e_aim, "e_door": e_door, "e_far": e_far,
            "pir_near": p["near"], "pir_far": p["far"], "radar_near": r["near"], "radar_far": r["far"],
            "t_near": t_near, "t_far": t_far, "t_ok": t_ok, "lit_ok": t_ok and e_far >= LIT_LUX,
            "w_full": w_full, "w_glow": w_lamps * glow + BOARD_W + SENSOR_W, "w_idle": BOARD_W + SENSOR_W,
            "amps": amps, "v_box": v_box, "v_lamp": v_lamp, "v_ok": v_lamp >= LAMP_MIN_V, "f1_ok": amps <= F1_HOLD_A,
            "b_eff": b_eff, "temp": temp, "tilt_ok": 0 <= tilt <= MAX_TILT, "range_ok": rng <= RADAR_MAX_M}


# ================================================================= the parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, moves=None):
    """moves: None, or "tilt" (turns with the arm) or "splay" (with the head too), for the viewer's sliders. Parts
    that move are built for the right side; the viewer mirrors them for the left."""
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["moves"] = moves
    return p


def W(fn):
    return lambda: to_world(fn())


def RIGHT_UNPOSED(fn, in_head=True):
    """A right-side part, untilted and unsplayed, in the world frame: the viewer poses it."""
    return lambda: to_world(head_to_box(fn()) if in_head else fn())


EX_FRONT = (0, -80, 0)


def build_parts():
    pl = cover_plan()
    P = [
        part("wall", "House wall", house_wall, "render", (0, 0, 0), "context", "The wall, with the door under the light."),
        part("door", "Door", door, "door", (0, 0, 0), "context", "The front door."),
        part("ground", "Ground", ground, "lawn", (0, 0, 0), "context", "The front garden."),
        part("path", "Path", path, "paving", (0, 0, 0), "context",
             f"The path to the door. The light comes on for someone {pl['t_near']:.1f} to {pl['t_far']:.1f} m out."),
        part("box", "Box", W(box_body), "printed", (0, 0, 0), "printed",
             "On the wall: the board inside on four standoffs, a 2 mm cord in the rim's groove, three glands in the "
             "bottom wall and a boss on each side for the arms. Print it back down.", "box"),
        part("lid", "Lid", W(lid), "printed", (0, -70, 0), "printed",
             "Six M3 screws into inserts in the rim. The PIR's lens comes through it; the radar sits in a pocket "
             f"behind {WINDOW_T:g} mm of it. Print it face down.", "box"),
        part("lid_screws", "M3 × 10 screws", W(lid_screws), "steel", (0, -90, 0), "bought", "Six, stainless.", "box"),
        part("cord", "Rim seal, 2 mm cord", W(cord), "rubber", (0, -40, 0), "bought",
             f"2 mm silicone cord in the rim's groove, about {groove_len() + 10:.0f} mm, ends butted and glued.", "box"),
        part("box_inserts", "M3 heat-set inserts", W(box_inserts), "brass", (0, 0, 0), "bought",
             "Six in the rim, four in the standoffs.", "box"),
        part("boss_inserts", "M4 heat-set inserts", W(boss_inserts), "brass", (0, 0, 0), "bought",
             "One in each side boss, for the arms' bolts.", "box"),
        part("glands", "Cable glands", W(glands), "nylon", (0, 0, -40), "bought",
             "Three 1/4 in NPT in the bottom wall: the supply in the middle, a lead from each head either side.", "box"),
        part("wall_screws", "#8 screws", W(wall_screws), "steel", (0, 0, 0), "bought",
             "Four through the back into the wall (plugs in masonry), before the board goes in.", "box"),
        part("board", "V2 control board", W(board), "pcb", (0, -30, 0), "made",
             "Built for the MR16: Q1, R3 and R5 fitted, JP1 on 1-2. Both lamps go across J2's LED+ and SW−.", "board"),
        part("board_parts", "Board parts", W(board_parts), "module", (0, -30, 0), "made", "The V2 board's parts.", "board"),
        part("xiao", "XIAO ESP32-C6", W(board_xiao), "pcb_black", (0, -30, 0), "bought",
             "Runs the light's logic itself, so it works with Home Assistant down.", "board"),
        part("board_screws", "M3 × 6 screws", W(board_screws), "steel", (0, -30, 0), "bought", "Into the standoffs.", "board"),
        part("wago", "WAGO 221-413", W(wago), "wago", (0, -20, 0), "bought",
             "Joins the two heads' lamp leads, to J2.", "board"),
        part("wires", "Wires inside", W(wires_inside), "cable", (0, -20, 0), "bought",
             "The supply to J1, the lamps to J2, the NTC to J3, the PIR and the radar to J4.", "board"),
        part("pir_body", "PIR (AM312)", W(pir_body), "module", (0, -55, 0), "bought",
             f"On J4: 3V3, GND and its output to {PINS['pir']}. Its lens through the lid, sealed round with neutral-cure "
             "silicone.", "sensors"),
        part("pir_lens", "Its lens", W(pir_lens), "lens", (0, -55, 0), "bought", "The PIR's Fresnel lens.", "sensors"),
        part("radar", "Radar (LD2410C)", W(radar), "module", (0, -55, 0), "bought",
             f"24 GHz, on J4: 5V, GND, its RX from {PINS['uart_tx']} and its TX to {PINS['uart_rx']}. It sees through the "
             f"lid's {WINDOW_T:g} mm window, and tells someone standing still from no one.", "sensors"),
        part("cable", "Supply cable", supply_tail, "cable_feed", (0, 0, 0), "bought",
             f"2-core {LEAD_AWG} AWG from the yard's run: {pl['v_lamp']:.1f} V at the lamps over {LEAD_M:g} m.", "power"),
    ]
    # the parts that move: built for the right side, untilted and unsplayed
    P += [
        part("arm", "Arm", lambda: to_world(arm()), "printed", (60, 0, 0), "printed",
             f"A post on the side boss, turned on an M4 bolt to tilt the head: {TILT:g}° down, up to {MAX_TILT:g}°. A bar "
             "over the head, out and forward, so the head and its gland clear the wall. A left and a right; print them "
             "bar down.", "arms", moves="tilt"),
        part("arm_screws", "M4 screws", lambda: to_world(arm_screws()), "steel", (60, 0, 0), "bought",
             "An M4 × 16 through the post into the boss (tilt), and an M4 × 16 with a washer through the bar into the "
             "head's pad (splay). Snug them once it's aimed.", "arms", moves="tilt"),
        part("head", "Head", RIGHT_UNPOSED(head), "printed", (80, 0, 0), "printed",
             f"A finned can: the lamp's cradle inside, a gland in its back, a pad on top for the arm's screw, splayed "
             f"{SPLAY:g}° out. Print it back down.", "heads", moves="splay"),
        part("head_gland", "Head gland", RIGHT_UNPOSED(head_gland), "nylon", (100, 0, 0), "bought",
             "1/4 in NPT in each head's back, for its lead.", "heads", moves="splay"),
        part("head_inserts", "Head inserts", RIGHT_UNPOSED(head_inserts), "brass", (80, 0, 0), "bought",
             "An M4 in the pad, three M3 in the flange.", "heads", moves="splay"),
        part("cradle", "Cradle", RIGHT_UNPOSED(cradle), "printed", (80, -40, 0), "printed",
             "Holds the lamp by its rim, the clip behind it, and slides into the head to a shoulder. Print lip down.",
             "heads", moves="splay"),
        part("lamp", "MR16 lamp", RIGHT_UNPOSED(lamp), "lamp", (80, -40, 0), "bought",
             f"12 V LED, GU5.3, {LAMP_W:g} W, ≈{LAMP_LM:.0f} lm, {BEAM:g}°, 4000 K. One sold as dimmable.", "heads",
             moves="splay"),
        part("lamp_face", "Its lens", RIGHT_UNPOSED(lamp_face), "led", (80, -40, 0), "bought", "The lamp's front.", "heads",
             glow=2.0, moves="splay"),
        part("socket", "GU5.3 socket", RIGHT_UNPOSED(socket), "ceramic", (80, -20, 0), "bought", "Ceramic, with its leads.",
             "heads", moves="splay"),
        part("clip", "Spring clip", RIGHT_UNPOSED(clip), "steel", (80, -40, 0), "bought",
             "An MR16 retaining clip, in the cradle's groove behind the lamp's rim.", "heads", moves="splay"),
        part("ntc", "NTC", RIGHT_UNPOSED(ntc), "module", (80, -40, 0), "bought",
             "A 10k bead on the right lamp's back, to J3: the firmware turns both lamps down if it gets hot.", "heads",
             moves="splay"),
        part("gasket", "Gasket", RIGHT_UNPOSED(gasket), "rubber", (80, -60, 0), "bought",
             f"A ring of 1 mm EPDM, {2 * GASKET_RI:.0f} to {2 * GLASS_R:.0f} mm, under the glass.", "heads", moves="splay"),
        part("glass", "Window", RIGHT_UNPOSED(glass), "glass", (80, -75, 0), "bought",
             f"{2 * GLASS_R:.0f} × {GLASS_T:g} mm toughened glass.", "heads", moves="splay"),
        part("bezel", "Bezel", RIGHT_UNPOSED(bezel), "printed", (80, -90, 0), "printed",
             "Clamps the glass on three M3 screws; its skirt stops on the flange. Print top face down.", "heads",
             moves="splay"),
        part("bezel_screws", "M3 × 10 screws", RIGHT_UNPOSED(bezel_screws), "steel", (80, -100, 0), "bought",
             "Three, stainless.", "heads", moves="splay"),
    ]
    return P


PARTS = build_parts()


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    pl = cover_plan()
    bx, ld = box_body(), lid()
    # the box, the lid and what's inside
    v = vol(bx ^ ld)
    if v > 0.01:
        bad.append(f"lid: it runs into the box ({v:.2f} mm³)")
    inside = {"board": board(), "board parts": board_parts(), "XIAO": board_xiao(), "glands": glands(), "WAGO": wago(),
              "PIR": pir_body(), "PIR lens": pir_lens(), "radar": radar(), "board screws": board_screws()}
    for name, m in inside.items():
        lim = 0.5 if name != "glands" else 1.0
        v = vol(bx ^ m)
        if v > lim and name != "glands":
            bad.append(f"box: the {name} runs into it ({v:.1f} mm³)")
        if name in ("PIR", "PIR lens"):
            continue
        v = vol(ld ^ m)
        if v > 0.05:
            bad.append(f"lid: the {name} runs into it ({v:.2f} mm³)")
    v = vol(ld ^ pir_body())
    if v > 0.05:
        bad.append(f"lid: the PIR's housing runs into it ({v:.2f} mm³)")
    v = vol(ld ^ pir_lens())
    if v > 0.05:
        bad.append(f"lid: the PIR's lens runs into it ({v:.2f} mm³)")
    if pir_lens().bounding_box()[5] < TOP_Z + 1.0:
        bad.append("PIR: its lens doesn't stand proud of the lid")
    names = list(inside)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if {a, b} <= {"board", "board parts", "XIAO", "board screws"} or {a, b} == {"PIR", "PIR lens"}:
                continue
            v = vol(inside[a] ^ inside[b])
            if v > 0.05:
                bad.append(f"inside: the {a} and the {b} overlap ({v:.2f} mm³)")
    for x, y in LID_INSERTS:
        r = math.hypot(max(abs(x) - BOX_WI / 2, 0), max(y - IY1, IY0 - y, 0))
        if r - INSERT_D / 2 < GROOVE_OFF + GROOVE_W / 2 + 0.5 or r + INSERT_D / 2 > RIM_W - 0.8:
            bad.append(f"rim: the insert at ({x:g}, {y:g}) isn't between the groove and the edge")
    for x in GLANDS_X:
        if GLAND_Z - v1.GLAND_AF / 2 / math.cos(math.radians(30)) < BOX_BACK + 0.5 or \
                GLAND_Z + v1.GLAND_AF / 2 / math.cos(math.radians(30)) > FLANGE_Z0:
            bad.append("glands: one doesn't fit between the back and the rim's chamfer")
            break
    # the heads and arms, at every aim
    hd = head_to_box(head())
    for t in (0.0, TILT, MAX_TILT):
        for s in (MIN_SPLAY, 0.0, SPLAY, MAX_SPLAY):
            moving = {"head": pose(hd, 1, t, s), "gland": pose(head_to_box(head_gland()), 1, t, s),
                      "bezel": pose(head_to_box(bezel()), 1, t, s)}
            fixed = {"box": bx, "lid": ld, "arm": pose(arm(), 1, t, s, splays=False)}
            for a, ma in moving.items():
                for b, mb in fixed.items():
                    if a == "head" and b == "arm":
                        continue
                    v = vol(ma ^ mb)
                    if v > 0.05:
                        bad.append(f"at {t:g}° down and {s:g}° out: the {a} runs into the {b} ({v:.2f} mm³)")
                lo = to_world(ma).bounding_box()
                if lo[4] > -3.0:
                    bad.append(f"at {t:g}° down and {s:g}° out: the {a} comes within 3 mm of the wall")
            v = vol(pose(hd, 1, t, s) ^ pose(arm(), 1, t, s, splays=False))
            if v > 0.05:
                bad.append(f"at {t:g}° down and {s:g}° out: the head runs into its arm ({v:.2f} mm³)")
        am = pose(arm(), 1, t, 0, splays=False)
        if vol(am ^ bx) > 0.05:
            bad.append(f"at {t:g}° down: the arm runs into the box ({vol(am ^ bx):.2f} mm³)")
        if to_world(am).bounding_box()[4] > -1.0:
            bad.append(f"at {t:g}° down: the arm comes within 1 mm of the wall")
    # the head's own parts
    h = head()
    for name, m in (("cradle", cradle()), ("lamp", lamp()), ("socket", socket()), ("glass", glass()), ("bezel", bezel()),
                    ("gland", head_gland())):
        if name == "gland":
            continue
        v = vol(h ^ m)
        if v > 0.05:
            bad.append(f"head: the {name} runs into it ({v:.2f} mm³)")
    for name, m in (("lamp", lamp()), ("socket", socket())):
        v = vol(cradle() ^ m) if name == "socket" else 0.0
        if v > 0.05:
            bad.append(f"head: the cradle and the {name} overlap ({v:.2f} mm³)")
    if socket().bounding_box()[2] < -HB + BACK_T + v1.GLAND_NUT_T + 0.5:
        bad.append("head: the socket runs into the gland's locknut")
    if GASKET_RI < BORE_F or GLASS_R + 0.4 > SKIRT_RI:
        bad.append("head: the window's seat isn't outside the bore and inside the bezel's skirt")
    for x, y in bez_screw_xy():
        if math.hypot(x, y) - 2.75 < SKIRT_RI + 0.3 or math.hypot(x, y) + 2.75 > FL_RO:
            bad.append("bezel: a screw's head isn't on the skirt")
            break
    if FIN_RO - M4_INSERT_L - 0.5 < BORE_R + 2.0:
        bad.append("head: the pad's insert breaks into the bore")
    # the sums
    if not pl["v_ok"]:
        bad.append(f"power: {pl['v_lamp']:.2f} V at the lamps is under their {LAMP_MIN_V:g} V")
    if not pl["f1_ok"]:
        bad.append(f"power: {pl['amps']:.2f} A is over the board's {F1_HOLD_A} A polyfuse")
    if not pl["t_ok"]:
        bad.append("sensors: they see no one: the light is too high for their range")
    if not pl["lit_ok"]:
        bad.append(f"aim: {pl['e_far']:.1f} lux where the sensors first see someone, under {LIT_LUX:g}")
    if not 0 <= TILT <= MAX_TILT or not MIN_SPLAY <= SPLAY <= MAX_SPLAY:
        bad.append("aim: the tilt or the splay is past what the arm and the head allow")
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "flood_planner.html", "guide": "flood_build_guide.html", "viewer": "flood_light_viewer.html"}
PRINTED = {"box": box_body, "lid": lid, "arm": arm, "head": head, "cradle": cradle, "bezel": bezel}


def printed_count():
    return {"box": 1, "lid": 1, "arm": 2, "head": 2, "cradle": 2, "bezel": 2}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = cover_plan()
    n = printed_count()
    total_g = sum(grams(f()) * n[k] for k, f in PRINTED.items())
    return [
        ("Lamps", f"Two 12 V MR16 LEDs, {LAMP_W:g} W, ≈{LAMP_LM:.0f} lm, {BEAM:g}° · {TILT:g}° down (to {MAX_TILT:g}°), "
                  f"{SPLAY:g}° out ({MIN_SPLAY:g}° to {MAX_SPLAY:g}°)"),
        ("Light", f"{HEIGHT / 1000:.1f} m up · ≈{pl['e_aim']:.0f} lux where each head aims, {pl['d_aim']:.1f} m out · "
                  f"≈{pl['e_door']:.0f} lux at the door · ≈{pl['e_far']:.0f} lux where it first sees someone"),
        ("Sensors", f"A PIR (AM312) and a 24 GHz radar (LD2410C) · on for someone {pl['t_near']:.1f} to {pl['t_far']:.1f} m "
                    f"out, the PIR and the radar both · on {HOLD_S:.0f} s after the last sighting"),
        ("Box", f"{BOX_WI + 2 * RIM_W:.0f} × {BOX_HI + 2 * RIM_W:.0f} × {TOP_Z:.0f} mm, sealed with a cord · "
                f"{2 * (head_x() + FL_RO):.0f} mm across the heads"),
        ("Power", f"{pl['w_full']:.1f} W full, {pl['w_glow']:.1f} W glowing, {pl['w_idle']:.1f} W waiting · "
                  f"{pl['v_lamp']:.1f} V at the lamps over {LEAD_M:g} m of {LEAD_AWG} AWG · ≈{pl['temp']:.0f} °C on a lamp's "
                  "back at full (a guess)"),
        ("Control", "V2 board, MR16 build · Q1 dims both lamps on D2 · the NTC on D1 · the PIR and the radar on J4 · ESPHome "
                    "over Thread · the logic runs on the board"),
        ("Print", f"≈{total_g:.0f} g ASA solid · no supports"),
    ]


def pivots():
    """The joints, in the world, for the viewer: the tilt axis (world X) and the right head's splay axis (world Z, before
    the tilt)."""
    hub = to_world_pt((0.0, ARM_Y, ARM_Z))
    head_p = to_world_pt((head_x(), ARM_Y, ARM_Z + HEAD_FWD))
    return {"hub": [0.0, hub[1], hub[2]], "head": list(head_p)}


def write_viewer(parts, path):
    pl = cover_plan()
    model = {
        "tilt": TILT, "max_tilt": MAX_TILT, "splay": SPLAY, "min_splay": MIN_SPLAY, "max_splay": MAX_SPLAY,
        "beam": BEAM, "lumens": LAMP_LM, "cd": round(pl["cd"], 1), "height": HEIGHT, "pivots": pivots(),
        "head_fwd": RIM_ZH, "hold_s": HOLD_S, "range_m": RANGE_M, "both": NEED_BOTH, "glow": GLOW, "full": FULL,
        "pir_half": PIR_HALF, "pir_m": PIR_M, "radar_half": RADAR_HALF, "person": PERSON,
        "path": [PATH_W, PATH_L],
        "views": {"front": [[-3200, -7800, 2900], [0, -1700, 900]],
                  "light": [[-420, -560, HEIGHT + 260], [0, -40, HEIGHT - 20]],
                  "inside": [[-60, -420, BOX_Z - 10], [0, 0, BOX_Z - 10]],
                  "head": [[300, -260, HEIGHT + 40], [head_x(), -80, HEIGHT - 20]],
                  "path": [[1800, -9000, 1900], [0, -1500, 600]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(grams(parts[key]), 1) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "moves")}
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
COLORS = {"printed": "#3b3e40", "glass": "#cfe3e6", "led": "#ffe6b0", "lamp": "#c9ced3", "ceramic": "#efece6",
          "steel": "#9aa0a6", "cable": "#26282a", "cable_feed": "#3b3f44", "rubber": "#151515", "pcb": "#1f5a40",
          "pcb_black": "#1d1f1e", "module": "#2d4a6b", "brass": "#c9a24a", "nylon": "#202020", "lens": "#f2f2ee",
          "wago": "#e8e8e2", "render": "#d9d3c7", "door": "#5b4636", "lawn": "#6f8f4e", "paving": "#b8b2a6"}


def posed_world(parts, key, side):
    p = next(q for q in PARTS if q["key"] == key)
    m = parts[key]
    if p["moves"] is None:
        return m
    box_m = m.translate((0, 0, -BOX_Z)).rotate((-90, 0, 0))          # back into the box frame
    return to_world(pose(box_m, side, splays=p["moves"] == "splay"))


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

    mats = {p["key"]: p["mat"] for p in PARTS}
    light = []
    for p in PARTS:
        if p["kind"] == "context" or p["key"] in ("wires", "board", "board_parts", "xiao", "board_screws", "wago",
                                                   "box_inserts", "wall_screws", "pir_body", "radar"):
            continue
        sides = (1, -1) if p["moves"] else (1,)
        light += [(posed_world(parts, p["key"], s), p["mat"], 0.35 if p["mat"] == "glass" else 1) for s in sides]
    light += [(head_lead(s), "cable_feed", 1) for s in (1, -1)]
    scene = [(parts[k], mats[k], 1) for k in ("wall", "door", "ground", "path")] + light
    shot("front", scene, [(-1700, -4300, 2400), (0, -600, 1500), (0, 0, 1)], size=(1300, 1000))
    shot("light", light + [(parts["wall"], "render", 1)],
         [(-420, -560, HEIGHT + 260), (0, -40, HEIGHT - 20), (0, 0, 1)], size=(1200, 900))
    inside = [(to_world(box_body()), "printed", 1)] + [(parts[k], mats[k], 1) for k in
                                                      ("board", "board_parts", "xiao", "board_screws", "wago", "wires",
                                                       "glands", "box_inserts", "boss_inserts", "pir_body", "pir_lens",
                                                       "radar", "cord")]
    shot("inside", inside, [(-40, -330, BOX_Z - 10), (0, 0, BOX_Z - 10), (0, 0, 1)], size=(1000, 1100))
    exploded = []
    for k in ("head", "head_gland", "head_inserts", "cradle", "lamp", "lamp_face", "socket", "clip", "gasket", "glass",
              "bezel", "bezel_screws"):
        dz = {"bezel": 90, "bezel_screws": 100, "glass": 70, "gasket": 55, "cradle": 35, "lamp": 35, "lamp_face": 35,
              "clip": 35, "socket": 10, "head": 0, "head_gland": -20, "head_inserts": 0}[k]
        m = {"head": head, "head_gland": head_gland, "head_inserts": head_inserts, "cradle": cradle, "lamp": lamp,
             "lamp_face": lamp_face, "socket": socket, "clip": clip, "gasket": gasket, "glass": glass, "bezel": bezel,
             "bezel_screws": bezel_screws}[k]()
        exploded.append((m.translate((0, 0, dz)), mats[k], 1))
    shot("head", exploded, [(330, -260, 150), (0, 0, 30), (0, 0, 1)], size=(1000, 1200))
    cut = box(0.0, -500, -200, 500, 500, 200)
    sec = [(m - cut, mat, op) for m, mat, op in exploded[:1] + [(cradle(), "printed", 1), (lamp(), "lamp", 1),
                                                               (socket(), "ceramic", 1), (glass(), "glass", 1),
                                                               (bezel(), "printed", 1), (head_gland(), "nylon", 1),
                                                               (gasket(), "rubber", 1)]]
    shot("section", sec, [(330, 60, 10), (0, 0, 5), (0, 1, 0)], size=(1100, 900))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def face_down(m):
    return flat(m.rotate((180, 0, 0)))


def arm_print(side=1):
    """The arm, bar down: box Y down onto the bed."""
    a = arm() if side > 0 else mirror_x(arm())
    return flat(a.rotate((-90, 0, 0)))


def fit_ring():
    """A short slice of the head's front: the flange, the seat, the bore and the inserts, to try the cradle, the glass,
    the gasket and the bezel before printing the whole head."""
    return head() ^ cyl(FL_RO + 1, RIM_ZH - CR_H - 2.0, SEAT_ZH + 1)


def fit_plates():
    """PLA, before the set: the head's front ring, a cradle, a bezel and an arm, then the lid. Together they try the
    lamp in the cradle, the glass's seal and the screws' stop, the arm on its bolt, the PIR's hole and the radar's
    pocket."""
    return [("1 Fit check - head front, cradle, bezel and arm",
             [("Head front", flat(fit_ring())), ("Cradle", face_down(cradle())), ("Bezel", face_down(bezel())),
              ("Arm, right", arm_print(1))]),
            ("2 Fit check - lid", [("Lid", face_down(lid()))])]


BOX_PRINT = {"wall_loops": "4", "top_shell_layers": "6", "bottom_shell_layers": "6"}    # the box is the seal
HEAD_PRINT = {"wall_loops": "3"}


def asa_plates():
    return [("1 Motion flood - box", [("Box", flat(box_body()), BOX_PRINT)]),
            ("2 Motion flood - lid and arms", [("Lid", face_down(lid())), ("Arm, right", arm_print(1)),
                                               ("Arm, left", arm_print(-1))]),
            ("3 Motion flood - heads", [("Head, right", flat(head()), HEAD_PRINT), ("Head, left", flat(head()), HEAD_PRINT),
                                        ("Cradle, right", face_down(cradle())), ("Cradle, left", face_down(cradle())),
                                        ("Bezel, right", face_down(bezel())), ("Bezel, left", face_down(bezel()))])]


# ================================================================= planner
LAMPS = [
    {"key": "w3_60", "label": "3 W, 60°, 250 lm", "w": 3.0, "lm": 250.0, "beam": 60.0},
    {"key": "w3_36", "label": "3 W, 36°, 270 lm", "w": 3.0, "lm": 270.0, "beam": 36.0},
    {"key": "w4_60", "label": "4 W, 60°, 330 lm", "w": 4.0, "lm": 330.0, "beam": 60.0},
    {"key": "w5_60", "label": "5 W, 60°, 420 lm", "w": 5.0, "lm": 420.0, "beam": 60.0},
    {"key": "w7_60", "label": "7 W, 60°, 620 lm", "w": 7.0, "lm": 620.0, "beam": 60.0},
    {"key": "custom", "label": "Yours", "w": 3.0, "lm": 250.0, "beam": 60.0},
]


def write_planner(path):
    pl = cover_plan()
    plan = {"supply_v": SUPPLY_V, "bridge_v": BRIDGE_V, "board_w": BOARD_W, "sensor_w": SENSOR_W, "f1_hold_a": F1_HOLD_A,
            "lamp_min_v": LAMP_MIN_V, "awg": AWG_OHM_M, "cd_factor": CD_FACTOR, "hot_c": HOT_C, "cut_c": CUT_C,
            "hot_floor": HOT_FLOOR, "off_c": OFF_C, "pir_half": PIR_HALF, "radar_half": RADAR_HALF,
            "radar_max_m": RADAR_MAX_M, "lit_lux": LIT_LUX, "max_tilt": MAX_TILT, "hx": head_x() / 1000,
            "lamps": LAMPS, "pins": PINS,
            "defaults": {"h": HEIGHT / 1000, "tilt": TILT, "splay": SPLAY, "lamp": LAMPS[0]["key"], "beam": BEAM,
                         "lm": LAMP_LM, "lamp_w": LAMP_W, "heads": HEADS, "pir_m": PIR_M, "rng": RANGE_M,
                         "person": PERSON, "both": NEED_BOTH, "lead": LEAD_M, "awg": LEAD_AWG, "ambient": AMBIENT,
                         "rth": RTH, "glow": GLOW, "hold": HOLD_S},
            "check": {"e_aim": round(pl["e_aim"], 3), "t_far": round(pl["t_far"], 4)}}
    tpl = open(os.path.join(HERE, "flood_planner_template.html")).read()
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


BOM_SECTIONS = (("box", "The box"), ("control", "The board"), ("sensors", "The sensors"), ("heads", "The heads"),
                ("power", "Power"))


def write_bom():
    rows = bom_rows()
    n = printed_count()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Motion flood: bill of materials", "",
          "Generated by `flood_light.py` from `bom.csv` and the model, for one light.",
          "Prices are rough (US dollars, 2026-12-08).", "",
          "## Printed (ASA)", "", "| Part | Qty | ASA each |", "| --- | ---: | ---: |"]
    md += [f"| {k.capitalize()} | {n[k]} | {grams(f()):.0f} g |" for k, f in PRINTED.items()]
    md += ["", "Weights are for solid parts; the README has the sliced time and weight.", ""]
    for section, title in BOM_SECTIONS:
        sub = [r for r in rows if r["per"] == section]
        if not sub:
            continue
        md += [f"## {title}", "", "| Item | Qty | What to get | Where | ≈ each | Notes |",
               "| --- | ---: | --- | --- | ---: | --- |"]
        md += [f"| {cell_(r['item'])} | {r['qty']} | {cell_(r['spec'])} | {cell_(r['where'])} | "
               f"{'$' + r['approx_usd'] if r['approx_usd'] else ''} | {cell_(r['notes'])} |" for r in sub]
        md.append("")
    with open(os.path.join(OUT, "bom.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print("  wrote out/bom.md", file=sys.stderr)


def summary():
    pl = cover_plan()
    far = "the horizon" if pl["far"] < 0 else f"{pl['far']:.2f}"
    print(f"  {HEIGHT / 1000:.1f} m up, {TILT:g}° down, {SPLAY:g}° out: each head aims {pl['d_aim']:.2f} m out, its pool "
          f"{pl['near']:.2f} to {far} m; ≈{pl['cd']:.0f} cd a "
          f"head; {pl['e_aim']:.1f} lux at the aim, {pl['e_door']:.1f} at the door, {pl['e_far']:.1f} where it first sees "
          "someone", file=sys.stderr)
    print(f"  PIR {pl['pir_near']:.2f} to {pl['pir_far']:.2f} m, radar {pl['radar_near']:.2f} to {pl['radar_far']:.2f} m: "
          f"on for {pl['t_near']:.2f} to {pl['t_far']:.2f} m; {pl['w_full']:.1f} W full, {pl['w_glow']:.1f} glowing, "
          f"{pl['w_idle']:.1f} waiting; {pl['amps']:.3f} A, {pl['v_lamp']:.2f} V at the lamps; a lamp's back "
          f"{pl['temp']:.0f} °C at {pl['b_eff'] * 100:.0f} %", file=sys.stderr)


if __name__ == "__main__":
    summary()
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "flood_light_viewer.html"))
    write_planner(os.path.join(OUT, "flood_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "flood_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "flood_light_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    sys.path.insert(0, HERE)            # this folder's build_guide
    sys.modules.pop("build_guide", None)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "flood_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "flood_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
