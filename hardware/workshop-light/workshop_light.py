"""
Portable workshop light - concept model.

A battery work light for the bench, the car or the loft. A head of high-CRI 24 V COB strip on a finned aluminium heat
sink tilts between two arms on a base that holds three 18650 cells in series. One button turns it on and off, holds
to dim and double-presses to show the battery, so it works with no network at all. The XIAO adds Home Assistant
control, the battery level and the heat sink's temperature when it's in reach of Thread, and sleeps when it isn't
wanted. It charges from USB-C, through a 3S charger module. Four magnets and a 1/4-20 tripod nut are in its floor,
and a printed hook screws into the nut to hang it.

Printed (PETG; PLA first to check the fits):
  base       - holds the cell holder, the charger module (its USB-C through the end wall), the BMS, the boost module,
               the 5 V buck module and the stripboard. The button goes through the front wall. Magnets and the tripod
               nut in the floor.
  lid        - a plate with a locating plug. The arms' feet clamp it down: four M4 screws into heat-set inserts.
  arms (2)   - stand on the lid at each end; the head turns between them on two M5 knobs.
  shell      - the head's frame. The heat sink goes in from the back, its fins out, held by four M3 screws into its
               base plate. M5 heat-set inserts in its end bosses take the knobs.
  bezel      - holds the diffuser to the front of the shell with four M3 screws.
  knobs (2)  - each holds an M5 bolt's head; tighten to hold the tilt.
  hook       - holds a 1/4-20 bolt; screws into the tripod nut to hang the light.
Bought: three 18650 cells and a holder, a 3S BMS, a USB-C 3S charger module, an XL6009 boost module, an MP1584 buck
module, two IRLB8721 MOSFETs, a 12 mm push button, a 10k NTC, 24 V COB strip, a finned heat sink, an opal diffuser,
magnets, a 1/4-20 nut and fixings. See bom.csv.

Parametric: the strip's rows.
    ../../.venv/bin/python workshop_light.py                 # five rows of 140 mm
    ../../.venv/bin/python workshop_light.py --rows 4        # four rows, a dimmer, cooler light
    ../../.venv/bin/python workshop_light.py --quick         # checks only

Frames: "body": the base's print pose. The floor is on the bed at z = 0, X along the base from the charger's end wall
(the cavity starts at x = 0), -Y is the front, where the button is and the head faces at no tilt. "head": the head on
its own, the pivot's axis along X through the origin, the light shining toward -Y. The head turns about X by the
tilt: positive tilts it down. "world": a workbench, Z up, the bench top at z = BENCH_Z; the base is turned by YAW and
put on the bench at LIGHT_AT.

Run:   ../../.venv/bin/python workshop_light.py  ->  out/workshop_light_viewer.html, out/runtime_planner.html,
       out/workshop_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
import spotlight as v1  # noqa: E402  shapes, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the M3 heat-set insert's hole
from spotlight import box, hexagon  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the head (head frame: the pivot along X at the origin)
ROWS = _arg("--rows", 5)            # rows of COB strip across the heat sink's face
ROW_L = 140.0                       # each row: 24 V COB cuts every 10 mm or so; leaves 5 mm at each end for the links
ROW_PITCH = 11.2
STRIP_W, STRIP_T = 10.0, 1.8        # 10 mm 24 V COB strip
HS_L, HS_H = 150.0, 60.0            # the heat sink: length (X), height (Z)
HS_BASE, HS_FIN = 5.0, 20.0         # its base plate and fins, back from its face
HS_FACE = -4.0                      # the face the strip is on, from the pivot. The pivot is near the head's balance
FIN_N, FIN_T, FIN_H = 24, 1.6, 56.0
HS_FIT = 0.3                        # each side, in the shell's pocket
SH_END, SH_SIDE = 6.0, 4.0          # the shell's end and side walls
SH_X = HS_L / 2 + HS_FIT + SH_END   # 81.3: the shell's ends
SH_Z = HS_H / 2 + HS_FIT + SH_SIDE  # 34.3
SH_Y0, SH_Y1 = -10.0, 2.0           # the shell, front to back; the fins stand out behind it
LEDGE = 2.3                         # top and bottom ledges in front of the heat sink, which stop it and the diffuser
DIFF_T = 2.0                        # opal acrylic or polycarbonate, cut to the heat sink's size
BZ_Y0 = SH_Y0 - DIFF_T - 1.5        # the bezel's front face
BZ_WIN = (72.0, 27.0)               # half the bezel's window: 3 mm over the diffuser's edges
BOSS_R, BOSS_X = 10.0, 85.0         # the pivot bosses, out to x = +-BOSS_X
M5_INSERT_D, M5_INSERT_L = 6.4, 7.5   # M5 heat-set insert's hole
HS_SCREWS = [(s, z) for s in (-1, 1) for z in (-18.0, 18.0)]    # M3 into tapped holes in the plate's ends, at y = -1.5
HS_SCREW_Y = HS_FACE + HS_BASE / 2
BZ_SCREWS = [(s * 78.3, z) for s in (-1, 1) for z in (-22.0, 22.0)]  # M3, front to back into the shell's end walls
INSERT_D = v2.INSERT_D              # M3 heat-set inserts, as V2's
CABLE_X, CABLE_Y = -55.0, -7.0      # the head's lead leaves through the shell's floor here
NTC_AT = (-52.0, 5.0, -16.0)        # glued between two fins

# ================================================================= the base (body frame)
WALL, FLOOR = 2.4, 4.0
IL, IW, IH = 186.0, 68.0, 40.0
RIM_Z = FLOOR + IH
LID_T, LID_PLUG = 3.0, 2.0
TOP_Z = RIM_Z + LID_T
OW = IW + 2 * WALL
R_OUT = 5.0
XC = IL / 2                         # the base's middle, under the pivot
ARM_T = 8.0                         # each arm, along X; flush with the base's ends
ARM_X = [(-WALL, -WALL + ARM_T), (IL + WALL - ARM_T, IL + WALL)]
PIV_Z = TOP_Z + 42.0                # the head turns clear of the lid
ARM_R = 13.0                        # round the pivot
ARM_FOOT = (50.0, 5.0)              # the foot's width (Y) and thickness
WASHER_T = 1.5                      # an M5 nylon washer between each boss and arm
M4_INSERT_D, M4_INSERT_L = 5.6, 8.0
FOOT_SCREWS = [(x, y) for x in (2.6, IL - 2.6) for y in (-19.0, 19.0)]   # M4 x 16 through the foot and lid
KNOB_R, KNOB_T, KNOB_HUB = 15.0, 12.0, 1.5
KNOB_H = KNOB_T + KNOB_HUB          # out from the arm
BOLT_POCKET = 5.5                   # the M5 bolt's head sits this far into the knob: an M5 x 25 then fills the insert
BOLT_L = 25.0
BOLT_HEAD_AF = 8.0                  # M5 hex head

USB = (7.4, 8.94, 3.2)              # the charger's USB-C receptacle: length, width, height
CHG = (30.0, 18.0, 1.6)             # the USB-C 3S charger module
CHG_X0, CHG_Z0 = 0.6, FLOOR + 3.0   # on a pad
USB_Z = CHG_Z0 + CHG[2] + USB[2] / 2
USB_HOLE = (12.5, 7.0)
CHG_LED = (20.0, 5.0)               # its charge LED, seen through the lid
BMS = (50.0, 22.0, 3.5)             # 3S BMS board
BMS_AT = (9.0, 11.0)
BOOST = (43.0, 21.0, 1.6)           # XL6009 boost module
BOOST_AT = (32.0, -33.0)
BUCK = (22.0, 17.0, 1.2)            # MP1584 buck module
BUCK_AT = (77.0, -33.0)
BOARD = (46.0, 20.0, 1.6)           # stripboard, 18 x 8 holes
BOARD_X0 = 32.0
BOARD_Z0 = FLOOR + 4.0
POSTS = [(47.5, 7.8), (54.5, -7.8)]
XIAO = (21.0, 17.8, 1.0)
XIAO_X0 = 57.0
XIAO_Z0 = BOARD_Z0 + BOARD[2] + 2.5
FET_X = [34.5, 41.5]                # TO-220s standing, tabs toward +X
BUTTON = (XC, 30.0)                 # x, z on the front wall
BUTTON_D, BUTTON_L = 12.0, 20.0     # a 12 mm momentary push button, its body inside
TRIPOD = (88.0, 0.0)
NUT_AF, NUT_T = 11.4, 5.8           # a 1/4-20 hex nut (7/16 in across flats), pressed in from below and epoxied
MAGNETS = [(x, y) for x in (16.0, IL - 16.0) for y in (-21.5, 21.5)]
MAG_D, MAG_T = 20.4, 3.2            # 20 x 3 mm neodymium discs, flush with the floor
HOLDER = (77.5, 60.5, 21.0)         # a three-cell 18650 holder, wired in series
HOLDER_X0 = 100.0
CELL_L, CELL_D = 65.0, 18.6         # flat-top cells, no protection board: the BMS protects the pack
CELL_PITCH = 20.2
CELL_Z = FLOOR + 2.0 + CELL_D / 2 + 0.3
LID_CABLE = (XC + CABLE_X, CABLE_Y)  # the head's lead into the lid, under where it leaves the head

# ================================================================= the workshop (world)
BENCH_Z = 900.0
BENCH = (1800.0, 650.0, 40.0)       # x, y, thickness: the front edge at y = 0, the wall behind at y = BENCH[1]
LIGHT_AT = (260.0, 230.0)
VISE_AT = (-430.0, 120.0)
TARGET = (-380.0, 320.0, BENCH_Z + 120.0)   # what the light is aimed at
TILT = 16.0                          # degrees down, in the scene
HOOK_AT = (-40.0, -30.0, 0.0)        # the hook lies on the bench by the charger end (body frame)


def _yaw():
    dx, dy = TARGET[0] - LIGHT_AT[0], TARGET[1] - LIGHT_AT[1]
    return math.degrees(math.atan2(dx, -dy))   # turns the base's -Y onto the target


YAW = _yaw()


# ================================================================= helpers
def rrect(L, W, r):
    return CrossSection.square((L - 2 * r, W - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def foot(x0, x1, w, r):
    return rrect(x1 - x0, w, r).translate(((x0 + x1) / 2, 0))


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG, r1=None):
    return Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, circular_segments=seg).translate((x, y, z0))


def xcyl(r, x0, x1, y, z, seg=32):
    return Manifold.cylinder(x1 - x0, r, circular_segments=seg).rotate((0, 90, 0)).translate((x0, y, z))


def ycyl(r, y0, y1, x, z, seg=32):
    return Manifold.cylinder(y1 - y0, r, circular_segments=seg).rotate((-90, 0, 0)).translate((x, y0, z))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if ms else Manifold()


def compose(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.compose(ms) if ms else Manifold()


def yz_prism(cs, x0, x1):
    """A prism along X from a (y, z) cross-section."""
    return cs.extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))


def xz_prism(cs, y0, y1):
    """A prism along Y from an (x, z) cross-section."""
    return cs.extrude(y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))


def rod(a, b, r, seg=8):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    m = Manifold.cylinder(L, r, circular_segments=seg)
    yaw = math.degrees(math.atan2(d[1], d[0]))
    pitch = math.degrees(math.acos(max(-1.0, min(1.0, d[2] / L))))
    return m.rotate((0, pitch, 0)).rotate((0, 0, yaw)).translate(tuple(a))


def path(pts, r=1.4, seg=10):
    return compose([rod(a, b, r, seg) for a, b in zip(pts, pts[1:])] + [Manifold.sphere(r, seg).translate(p) for p in pts[1:-1]])


def bx(x0, y0, z0, x1, y1, z1):
    return box(min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1))


def head_rows():
    """Each row's centre, in Z."""
    return [(k - (ROWS - 1) / 2) * ROW_PITCH for k in range(ROWS)]


# ================================================================= the head
def heat_sink():
    plate = box(-HS_L / 2, HS_FACE, -HS_H / 2, HS_L / 2, HS_FACE + HS_BASE, HS_H / 2)
    pitch = (HS_L - FIN_T) / (FIN_N - 1)
    fins = [box(-HS_L / 2 + k * pitch, HS_FACE + HS_BASE - 0.01, -FIN_H / 2, -HS_L / 2 + k * pitch + FIN_T,
                HS_FACE + HS_BASE + HS_FIN, FIN_H / 2) for k in range(FIN_N)]
    holes = [xcyl(1.25, HS_L / 2 - 6, HS_L / 2 + 1, HS_SCREW_Y, z, 16) if s > 0 else
             xcyl(1.25, -HS_L / 2 - 1, -HS_L / 2 + 6, HS_SCREW_Y, z, 16) for s, z in HS_SCREWS]       # drilled, tapped M3
    return union([plate] + fins) - union(holes)


def strips():
    return union([box(-ROW_L / 2, HS_FACE - STRIP_T, z - STRIP_W / 2, ROW_L / 2, HS_FACE, z + STRIP_W / 2) for z in head_rows()])


def strip_leds():
    return union([box(-ROW_L / 2 + 1, HS_FACE - STRIP_T - 0.3, z - STRIP_W / 2 + 1.2, ROW_L / 2 - 1, HS_FACE - STRIP_T,
                      z + STRIP_W / 2 - 1.2) for z in head_rows()])


def row_links():
    """The short wires that join the rows' pads at their ends, in front of the heat sink's face."""
    out = []
    zs = head_rows()
    for a, b in zip(zs, zs[1:]):
        for s in (-1, 1):
            x = s * (ROW_L / 2 + 2.0)
            out.append(path([(x - s * 2, HS_FACE - 2.4, a), (x, HS_FACE - 2.4, a + 1), (x, HS_FACE - 2.4, b - 1),
                             (x - s * 2, HS_FACE - 2.4, b)], 0.5, 8))
    lead = [(CABLE_X, HS_FACE - 2.4, zs[0] - 1), (CABLE_X, HS_FACE - 3.0, -SH_Z + SH_SIDE + 0.5),
            (CABLE_X, CABLE_Y, -SH_Z + 1)]
    return compose(out + [path(lead, 0.8, 8)])


def diffuser():
    return box(-HS_L / 2, SH_Y0 - DIFF_T, -HS_H / 2, HS_L / 2, SH_Y0, HS_H / 2)


def shell():
    """Print it front face down. The heat sink goes in from the back; the ledges in front stop it, and hold the
    diffuser out against the bezel."""
    hx, hz = HS_L / 2 + HS_FIT, HS_H / 2 + HS_FIT
    m = xz_prism(rrect(2 * SH_X, 2 * SH_Z, 4.0), SH_Y0, SH_Y1)
    m = m + xcyl(BOSS_R, SH_X - 0.5, BOSS_X, 0, 0, 48) + xcyl(BOSS_R, -BOSS_X, -SH_X + 0.5, 0, 0, 48)
    cuts = [box(-hx, HS_FACE, -hz, hx, SH_Y1 + 1, hz),                         # the heat sink's pocket
            box(-hx, SH_Y0 - 1, -hz + LEDGE, hx, HS_FACE + 0.01, hz - LEDGE),    # the light's way out, wires at the ends
            cyl(3.2, -SH_Z - 1, -hz + LEDGE + 0.5, CABLE_X, CABLE_Y, 24)]       # the lead's way out
    # the M5 inserts, and 1 mm more for the bolt's tip
    cuts += [xcyl(M5_INSERT_D / 2, BOSS_X - M5_INSERT_L, BOSS_X + 1, 0, 0, 32),
             xcyl(2.8, BOSS_X - M5_INSERT_L - 1, BOSS_X, 0, 0, 24),
             xcyl(M5_INSERT_D / 2, -BOSS_X - 1, -BOSS_X + M5_INSERT_L, 0, 0, 32),
             xcyl(2.8, -BOSS_X, -BOSS_X + M5_INSERT_L + 1, 0, 0, 24)]
    for s, z in HS_SCREWS:
        x0, x1 = (HS_L / 2 - 1, SH_X + 1) if s > 0 else (-SH_X - 1, -HS_L / 2 + 1)
        cuts.append(xcyl(1.7, x0, x1, HS_SCREW_Y, z, 16))
    for x, z in BZ_SCREWS:
        cuts.append(ycyl(INSERT_D / 2, SH_Y0 - 1, SH_Y0 + 6.0, x, z, 24))
    return m - union(cuts)


def bezel():
    """Print it front face down. Holds the diffuser against the shell's ledges."""
    hx, hz = HS_L / 2 + HS_FIT, HS_H / 2 + HS_FIT
    m = xz_prism(rrect(2 * SH_X, 2 * SH_Z, 4.0), BZ_Y0, SH_Y0)
    cuts = [box(-hx, SH_Y0 - DIFF_T - 0.2, -hz, hx, SH_Y0 + 1, hz),
            xz_prism(rrect(2 * BZ_WIN[0], 2 * BZ_WIN[1], 3.0), BZ_Y0 - 1, SH_Y0)]
    for x, z in BZ_SCREWS:
        cuts.append(ycyl(1.7, BZ_Y0 - 1, SH_Y0 + 1, x, z, 16))
        cuts.append(ycyl(2.9, BZ_Y0 - 1, BZ_Y0 + 1.6, x, z, 24))
    return m - union(cuts)


def ntc():
    x, y, z = NTC_AT
    bead = Manifold.sphere(1.6, 12).translate((x, y, z))
    lead = path([(x, y, z), (x, y, -FIN_H / 2 - 1), (x - 1, y - 3, -SH_Z - 3), (CABLE_X + 1.2, CABLE_Y, -SH_Z - 6)], 0.5, 8)
    return compose([bead, lead])


def head_screws():
    """The heat sink's four M3 x 10 screws, and the bezel's four M3 x 10 into heat-set inserts."""
    out = []
    for s, z in HS_SCREWS:
        x = s * SH_X
        out.append(xcyl(2.75, min(x, x + s * 1.8), max(x, x + s * 1.8), HS_SCREW_Y, z, 24))
        out.append(xcyl(1.5, min(x, x - s * 9), max(x, x - s * 9), HS_SCREW_Y, z, 12))
    for x, z in BZ_SCREWS:
        out.append(ycyl(2.75, BZ_Y0, BZ_Y0 + 1.6, x, z, 24))
        out.append(ycyl(1.5, BZ_Y0 + 1.6, BZ_Y0 + 10, x, z, 12))
    return union(out)


def head_inserts():
    out = []
    for x, z in BZ_SCREWS:
        out.append(ycyl(INSERT_D / 2 + 0.3, SH_Y0, SH_Y0 + 5.7, x, z, 24) - ycyl(1.5, SH_Y0 - 1, SH_Y0 + 7, x, z, 12))
    for s in (-1, 1):
        x0, x1 = (BOSS_X - M5_INSERT_L + 0.5, BOSS_X) if s > 0 else (-BOSS_X, -BOSS_X + M5_INSERT_L - 0.5)
        out.append(xcyl(M5_INSERT_D / 2 + 0.35, x0, x1, 0, 0, 24) - xcyl(2.5, x0 - 1, x1 + 1, 0, 0, 16))
    return union(out)


# ================================================================= the base
def column_holes():
    return [cyl(M4_INSERT_D / 2, RIM_Z - M4_INSERT_L, RIM_Z + 1, x, y, 32) for x, y in FOOT_SCREWS]


def base():
    """Print it floor down. The USB-C port goes through the charger's end wall, the button through the front wall.
    The magnets and the tripod nut go into the floor from below."""
    m = slab(foot(-WALL, IL + WALL, OW, R_OUT), 0, RIM_Z)
    m = m - slab(foot(0, IL, IW, 2.0), FLOOR, RIM_Z + 1)
    cols = [cyl(5.0, FLOOR - 0.01, RIM_Z, x, y, 32) for x, y in FOOT_SCREWS]
    pad = box(CHG_X0 + 1.5, -CHG[1] / 2 + 1, FLOOR - 0.01, CHG_X0 + CHG[0] - 1.5, CHG[1] / 2 - 1, CHG_Z0)
    posts = [cyl(2.5, FLOOR - 0.01, BOARD_Z0, x, y, 32) - cyl(0.8, FLOOR + 0.6, BOARD_Z0 + 1, x, y, 16) for x, y in POSTS]
    boss = cyl(9.0, FLOOR - 0.01, FLOOR + 7.0, *TRIPOD, 48)
    stops = [box(x0, -8, FLOOR - 0.01, x0 + 2.0, 8, FLOOR + 6) for x0 in (HOLDER_X0 - 2.2, HOLDER_X0 + HOLDER[0] + 0.2)]
    rails = [bx(BOOST_AT[0] - 0.5, BOOST_AT[1] + BOOST[1] + 0.3, FLOOR - 0.01, BOOST_AT[0] + BOOST[0] + 0.5,
                BOOST_AT[1] + BOOST[1] + 2.3, FLOOR + 3)]
    m = m + union(cols + [pad, boss] + posts + stops + rails)
    cuts = column_holes()
    cuts.append(yz_prism(rrect(*USB_HOLE, 3.0).translate((0, USB_Z)), -WALL - 1, 0.5))
    cuts.append(ycyl(BUTTON_D / 2 + 0.15, -IW / 2 - WALL - 1, -IW / 2 + 0.5, BUTTON[0], BUTTON[1], 48))
    cuts.append(hexagon(NUT_AF, NUT_T + 1).translate((*TRIPOD, -1)))
    cuts.append(cyl(3.4, -1, FLOOR + 7.5, *TRIPOD, 32))
    cuts += [cyl(MAG_D / 2, -1, MAG_T, x, y, 48) for x, y in MAGNETS]
    return m - union(cuts)


def lid():
    """Print it top face down. The plug locates it; pads hold the cells in their holder."""
    plate = slab(foot(-WALL, IL + WALL, OW, R_OUT), RIM_Z, TOP_Z)
    ring = slab(foot(0.4, IL - 0.4, IW - 0.8, 1.6), RIM_Z - LID_PLUG, RIM_Z + 0.01) - \
        slab(foot(2.4, IL - 2.4, IW - 4.8, 1.0), RIM_Z - LID_PLUG - 1, RIM_Z - 0.6)
    ring = ring - union([cyl(6.0, RIM_Z - 5, RIM_Z + 0.02, x, y, 32) for x, y in FOOT_SCREWS])
    top = CELL_Z + CELL_D / 2 + 0.4
    pads = [box(HOLDER_X0 + 18, y - 3, top, HOLDER_X0 + HOLDER[0] - 18, y + 3, RIM_Z + 0.01)
            for y in (-CELL_PITCH, 0.0, CELL_PITCH)]
    holes = [cyl(2.25, RIM_Z - 3, TOP_Z + 1, x, y, 24) for x, y in FOOT_SCREWS]
    holes.append(cyl(3.5, RIM_Z - 3, TOP_Z + 1, *LID_CABLE, 32))
    holes.append(cyl(1.0, RIM_Z - 3, TOP_Z + 1, *CHG_LED, 16))
    return plate + ring + union(pads) - union(holes)


def arm(k):
    """Print it on its outer face. Its foot clamps the lid with two M4 screws; the head's knob goes through the top."""
    x0, x1 = ARM_X[k]
    cs = CrossSection.batch_hull([CrossSection.square((30.0, 1.0)).translate((-15.0, TOP_Z)),
                                  CrossSection.circle(ARM_R, 64).translate((0, PIV_Z))])
    plate = yz_prism(cs, x0, x1)
    ft = box(x0, -ARM_FOOT[0] / 2, TOP_Z, x1, ARM_FOOT[0] / 2, TOP_Z + ARM_FOOT[1])
    gus = yz_prism(CrossSection.batch_hull([CrossSection.square((ARM_FOOT[0], 0.5)).translate((-ARM_FOOT[0] / 2, TOP_Z)),
                                            CrossSection.square((30.0, 0.5)).translate((-15.0, TOP_Z + 14.0))]), x0, x1)
    m = plate + ft + gus
    cuts = [xcyl(2.8, x0 - 1, x1 + 1, 0, PIV_Z, 32)]
    for x, y in FOOT_SCREWS:
        if x0 - 1 < x < x1 + 1:
            cuts.append(cyl(2.25, TOP_Z - 1, TOP_Z + ARM_FOOT[1] + 30, x, y, 24))
            cuts.append(cyl(4.2, TOP_Z + ARM_FOOT[1] - 0.01, TOP_Z + 40, x, y, 32))
    return m - union(cuts)


def knob():
    """In its own frame: the bolt's axis along Z, the face that meets the arm at z = 0. Print it on that face; the
    bolt's head goes into the hex pocket from the top."""
    disc = cyl(KNOB_R, KNOB_HUB - 0.01, KNOB_H, seg=64)
    scallops = [cyl(3.2, -1, KNOB_H + 1, (KNOB_R + 1.2) * math.cos(a), (KNOB_R + 1.2) * math.sin(a), 24)
                for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
    hub = cyl(7.0, 0, KNOB_HUB, seg=48)
    m = disc + hub - union(scallops)
    return m - cyl(2.75, -1, KNOB_H + 1, seg=32) - hexagon(BOLT_HEAD_AF + 0.3, BOLT_POCKET + 1).translate((0, 0, KNOB_H - BOLT_POCKET))


def knob_at(k):
    """Knob k on its arm's outer face, in the body frame."""
    x0, x1 = ARM_X[k]
    if k == 0:
        return knob().rotate((0, -90, 0)).translate((x0, 0, PIV_Z))
    return knob().rotate((0, 90, 0)).translate((x1, 0, PIV_Z))


def bolts():
    """The M5 x 25 hex bolts, heads in the knobs, in the body frame."""
    r_head = BOLT_HEAD_AF / 2 / math.cos(math.pi / 6)
    seat = KNOB_H - BOLT_POCKET          # the head's underside, out from the arm's face
    a = ARM_X[0][0] - seat
    b = ARM_X[1][1] + seat
    return union([xcyl(r_head, a - 3.5, a, 0, PIV_Z, 6), xcyl(2.5, a, a + BOLT_L, 0, PIV_Z, 16),
                  xcyl(r_head, b, b + 3.5, 0, PIV_Z, 6), xcyl(2.5, b - BOLT_L, b, 0, PIV_Z, 16)])


def washers():
    out = []
    for k in (0, 1):
        x = ARM_X[k][1] if k == 0 else ARM_X[k][0] - WASHER_T
        out.append(xcyl(5.0, x, x + WASHER_T, 0, PIV_Z, 32) - xcyl(2.6, x - 1, x + WASHER_T + 1, 0, PIV_Z, 16))
    return union(out)


def hook():
    """In its own frame: the disc on the bed at z 0..6, the bolt up its axis. Print it flat. The stem runs along +Y,
    so hung from it the light's back is up and the head tilts down to the work."""
    t = 6.0
    disc = CrossSection.circle(14.0, 48)
    stem = CrossSection.square((12.0, 52.0)).translate((-6.0, 8.0))
    ring = CrossSection.circle(15.0, 48).translate((0, 72.0)) - CrossSection.circle(9.0, 48).translate((0, 72.0))
    gap = CrossSection.square((16.0, 9.0)).translate((-17.0, 70.0))
    cs = disc + stem + ring - gap
    m = slab(cs, 0, t)
    return m - cyl(3.35, -1, t + 1, seg=32) - hexagon(NUT_AF, 4.0).translate((0, 0, -0.01))


def hook_bolt():
    """A 1/4-20 x 1/2 in hex bolt, its head in the hook's pocket."""
    return hexagon(NUT_AF - 0.3, 4.0) + cyl(3.17, 4.0, 4.0 + 12.7, seg=24)


# ================================================================= inside the base (body frame)
def charger():
    pcb = box(CHG_X0, -CHG[1] / 2, CHG_Z0, CHG_X0 + CHG[0], CHG[1] / 2, CHG_Z0 + CHG[2])
    zt = CHG_Z0 + CHG[2]
    usb = box(CHG_X0 - 1.0, -USB[1] / 2, zt, CHG_X0 - 1.0 + USB[0], USB[1] / 2, zt + USB[2])
    parts = [box(CHG_X0 + 10, -5, zt, CHG_X0 + 16, 3, zt + 3.5), box(CHG_X0 + 18, -6, zt, CHG_X0 + 24, 0, zt + 1.2),
             box(CHG_LED[0] - 1, CHG_LED[1] - 0.7, zt, CHG_LED[0] + 1, CHG_LED[1] + 0.7, zt + 0.8),
             box(CHG_X0 + 25, -7, zt, CHG_X0 + 29, 7, zt + 2.0)]
    return pcb + usb + union(parts)


def bms():
    x, y = BMS_AT
    return box(x, y, FLOOR + 1.0, x + BMS[0], y + BMS[1], FLOOR + 1.0 + 1.6) + \
        union([box(x + 4 + 9 * k, y + 4, FLOOR + 2.6, x + 9 + 9 * k, y + 10, FLOOR + 1.0 + BMS[2]) for k in range(4)])


def boost():
    x0, y0 = BOOST_AT
    z = FLOOR + 1.0
    pcb = box(x0, y0, z, x0 + BOOST[0], y0 + BOOST[1], z + BOOST[2])
    zt = z + BOOST[2]
    parts = [cyl(6.0, zt, zt + 8.0, x0 + 14, y0 + 10.5, 24),                     # the inductor
             cyl(4.0, zt, zt + 11.0, x0 + 28, y0 + 6, 24), cyl(4.0, zt, zt + 11.0, x0 + 28, y0 + 15, 24),
             box(x0 + 34, y0 + 4, zt, x0 + 41, y0 + 13, zt + 7.0),                # the trimmer
             box(x0 + 4, y0 + 7, zt, x0 + 8, y0 + 14, zt + 2.0)]
    return pcb + union(parts)


def buck():
    x0, y0 = BUCK_AT
    z = FLOOR + 1.0
    return box(x0, y0, z, x0 + BUCK[0], y0 + BUCK[1], z + BUCK[2]) + \
        box(x0 + 6, y0 + 4, z + BUCK[2], x0 + 12, y0 + 10, z + BUCK[2] + 3.2) + \
        box(x0 + 14, y0 + 11, z + BUCK[2], x0 + 20, y0 + 16, z + BUCK[2] + 4.0)


def stripboard():
    return box(BOARD_X0, -BOARD[1] / 2, BOARD_Z0, BOARD_X0 + BOARD[0], BOARD[1] / 2, BOARD_Z0 + BOARD[2]) - \
        union([cyl(1.1, BOARD_Z0 - 1, BOARD_Z0 + 3, x, y, 16) for x, y in POSTS])


def xiao():
    z = XIAO_Z0
    pcb = box(XIAO_X0, -XIAO[1] / 2, z, XIAO_X0 + XIAO[0], XIAO[1] / 2, z + XIAO[2])
    can = box(XIAO_X0 + 2.0, -6.5, z + XIAO[2], XIAO_X0 + 12.5, 6.5, z + XIAO[2] + 2.2)
    x1 = XIAO_X0 + XIAO[0] + 1.2
    usb = box(x1 - USB[0], -USB[1] / 2, z + XIAO[2], x1, USB[1] / 2, z + XIAO[2] + USB[2])
    return pcb + can + usb


def xiao_headers():
    z = BOARD_Z0 + BOARD[2]
    return union([box(XIAO_X0 + 1.2, s * 7.62 - 1.25, z, XIAO_X0 + 19.0, s * 7.62 + 1.25, XIAO_Z0) for s in (-1, 1)])


def fets():
    z = BOARD_Z0 + BOARD[2] + 3.0
    out = []
    for x in FET_X:
        out.append(box(x, -5.1, z, x + 4.5, 5.1, z + 9.2))                 # the body
        out.append(box(x + 3.2, -5.1, z + 9.2, x + 4.5, 5.1, z + 15.6))    # the tab, above it
        out += [box(x + 1.8, -2.84 + 2.54 * k - 0.4, z - 3.0, x + 2.6, -2.84 + 2.54 * k + 0.4, z) for k in range(3)]
    return union(out)


def small_parts():
    z = BOARD_Z0 + BOARD[2]
    spots = [(47.5, 3.0), (47.5, -3.0), (50.0, 3.0), (50.0, -3.0), (52.5, 3.0), (52.5, -3.0), (55.0, 3.0), (55.0, -3.0)]
    out = [box(x - 1.0, y - 1.0, z, x + 1.0, y + 1.0, z + 5.5) for x, y in spots]
    out += [box(x - 1.3, y - 0.8, z, x + 1.3, y + 0.8, z + 4.0) for x, y in ((51.5, 8.6), (55.5, 8.6))]
    return union(out)


def button():
    """A 12 mm momentary push button: its bezel outside the front wall, its body and nut inside."""
    x, z = BUTTON
    y0 = -IW / 2 - WALL
    bez = ycyl(BUTTON_D / 2 + 1.5, y0 - 2.0, y0, x, z, 48)
    cap = ycyl(BUTTON_D / 2 - 2.0, y0 - 3.0, y0 - 2.0, x, z, 48)
    body = ycyl(BUTTON_D / 2, y0, y0 + WALL + BUTTON_L, x, z, 48)
    nut = ycyl(BUTTON_D / 2 + 2.5, -IW / 2 + 0.01, -IW / 2 + 2.5, x, z, 6)
    return bez + cap + body + nut


def holder():
    x0, x1 = HOLDER_X0, HOLDER_X0 + HOLDER[0]
    w = HOLDER[1] / 2
    z = FLOOR
    base_ = box(x0, -w, z, x1, w, z + 2.0)
    ends = union([box(x, -w, z, x + 2.2, w, z + HOLDER[2]) for x in (x0, x1 - 2.2)])
    ribs = union([box(x0, y - 1.0, z, x1, y + 1.0, z + 9.0) for y in (-w + 1.0, -CELL_PITCH / 2, CELL_PITCH / 2, w - 1.0)])
    cradles = union([xcyl(CELL_D / 2 + 0.4, x0 + 2.2, x1 - 2.2, y, CELL_Z, 48) for y in (-CELL_PITCH, 0.0, CELL_PITCH)])
    return (base_ + ends + ribs) - cradles


def cells():
    x0 = HOLDER_X0 + (HOLDER[0] - CELL_L) / 2
    return union([xcyl(CELL_D / 2, x0, x0 + CELL_L, y, CELL_Z, 48) for y in (-CELL_PITCH, 0.0, CELL_PITCH)])


def magnets():
    return union([cyl(MAG_D / 2 - 0.2, 0.0, MAG_T, x, y, 48) for x, y in MAGNETS])


def tripod_nut():
    return hexagon(NUT_AF - 0.3, NUT_T - 0.2).translate((*TRIPOD, 0.0)) - cyl(3.17, -1, NUT_T + 1, *TRIPOD, 24)


def base_inserts():
    return union([cyl(M4_INSERT_D / 2 + 0.3, RIM_Z - M4_INSERT_L + 0.5, RIM_Z, x, y, 24) - cyl(2.0, RIM_Z - 9, RIM_Z + 1, x, y, 16)
                  for x, y in FOOT_SCREWS])


def foot_screws():
    return union([cyl(3.8, TOP_Z + ARM_FOOT[1], TOP_Z + ARM_FOOT[1] + 2.2, x, y, 24) +
                  cyl(2.0, RIM_Z - 8, TOP_Z + ARM_FOOT[1], x, y, 16) for x, y in FOOT_SCREWS])


def board_screws():
    z = BOARD_Z0 + BOARD[2]
    return union([cyl(1.9, z, z + 1.3, x, y, 16) for x, y in POSTS])


def wires_inside():
    """The pack's leads, the charger's, the boost module's, the buck's and the button's, and the head's lead."""
    zb = BOARD_Z0 + BOARD[2] + 0.8
    pack = [(HOLDER_X0 + 2, 12.0, FLOOR + 22.5), (HOLDER_X0 - 6, 12.0, FLOOR + 22.0), (BMS_AT[0] + BMS[0] + 2, 22.0, FLOOR + 6.0),
            (BMS_AT[0] + BMS[0] - 3, 22.0, FLOOR + 4.0)]
    bms_out = [(BMS_AT[0] + 3, 15.0, FLOOR + 4.0), (CHG_X0 + CHG[0] - 2, 6.0, CHG_Z0 + 3), (BOARD_X0 + 2, 6.0, zb)]
    to_boost = [(BOARD_X0 + 3, -6.0, zb), (BOOST_AT[0] + 3, -15.0, FLOOR + 5.0)]
    to_buck = [(BOARD_X0 + 8, -8.0, zb), (BUCK_AT[0] + 3, -20.0, FLOOR + 4.0)]
    boost_out = [(BOOST_AT[0] + BOOST[0] - 3, -16.0, FLOOR + 5.0), (FET_X[1] + 2, -7.5, zb)]
    btn = [(BUTTON[0], -IW / 2 + BUTTON_L - 2, BUTTON[1]), (BUTTON[0] - 8, -6.0, 24.0), (XIAO_X0 + 4, -3.0, zb + 2)]
    head = [(LID_CABLE[0], LID_CABLE[1], RIM_Z), (LID_CABLE[0], LID_CABLE[1], 26.0), (FET_X[0] + 1, -3.0, zb + 14),
            (FET_X[0] - 1, 2.0, zb)]
    return compose([path(p, 0.7) for p in (pack, bms_out, to_boost, to_buck, boost_out, btn)] + [path(head, 1.2)])


def head_cable(tilt=TILT):
    """From under the head down to the lid's hole, in the body frame, at a tilt."""
    exit_ = head_pt((CABLE_X, CABLE_Y, -SH_Z - 6), tilt)
    lid_pt = (LID_CABLE[0], LID_CABLE[1], TOP_Z)
    mid = ((exit_[0] + lid_pt[0]) / 2 - 6, min(exit_[1], lid_pt[1]) - 16, (exit_[2] + lid_pt[2]) / 2)
    return path([exit_, mid, (lid_pt[0], lid_pt[1], TOP_Z + 6), (lid_pt[0], lid_pt[1], TOP_Z - 1)], 2.5, 12)


# ================================================================= frames
def head_to_body(m, tilt=TILT):
    return m.rotate((tilt, 0, 0)).translate((XC, 0, PIV_Z))


def head_pt(p, tilt=TILT):
    t = math.radians(tilt)
    x, y, z = p
    return (XC + x, y * math.cos(t) - z * math.sin(t), PIV_Z + y * math.sin(t) + z * math.cos(t))


def body_to_world(m):
    return m.translate((-XC, 0, 0)).rotate((0, 0, YAW)).translate((LIGHT_AT[0], LIGHT_AT[1], BENCH_Z))


def body_pt(p):
    x, y, z = p
    a = math.radians(YAW)
    x -= XC
    return (LIGHT_AT[0] + x * math.cos(a) - y * math.sin(a), LIGHT_AT[1] + x * math.sin(a) + y * math.cos(a), BENCH_Z + z)


def pivot_world():
    return body_pt((XC, 0, PIV_Z))


# ================================================================= the workshop (world)
def room():
    bx_, by, _ = BENCH
    return compose([box(-1800, -1400, -20, 1800, by + 300, 0),                    # the floor
                    box(-1800, by, 0, 1800, by + 20, 2400)])                      # the wall behind


def bench():
    bx_, by, bt = BENCH
    top = box(-bx_ / 2, 0, BENCH_Z - bt, bx_ / 2, by, BENCH_Z)
    legs = [box(x - 35, y - 35, 0, x + 35, y + 35, BENCH_Z - bt) for x in (-bx_ / 2 + 70, bx_ / 2 - 70) for y in (70, by - 70)]
    shelf = box(-bx_ / 2 + 40, 40, 160, bx_ / 2 - 40, by - 40, 185)
    rails = [box(-bx_ / 2 + 40, y - 20, BENCH_Z - bt - 90, bx_ / 2 - 40, y + 20, BENCH_Z - bt) for y in (40, by - 40)]
    return compose([top, shelf] + legs + rails)


def pegboard():
    _, by, _ = BENCH
    board = box(-bx_half(), by - 16, BENCH_Z + 60, bx_half(), by, BENCH_Z + 900)
    holes = union([ycyl(2.5, by - 17, by + 1, x, z, 8) for x in np.arange(-bx_half() + 25, bx_half(), 50)
                   for z in np.arange(BENCH_Z + 85, BENCH_Z + 900, 50)])
    return board - holes


def bx_half():
    return BENCH[0] / 2 - 60


def tools():
    """A few shapes on the pegboard: a saw, a square, spanners, a coil of cable."""
    _, by, _ = BENCH
    y = by - 16
    out = [box(-700, y - 25, BENCH_Z + 420, -380, y - 22, BENCH_Z + 560),                         # a saw blade
           box(-380, y - 40, BENCH_Z + 470, -330, y - 18, BENCH_Z + 510),                         # its handle
           box(-250, y - 8, BENCH_Z + 300, -230, y - 4, BENCH_Z + 600) + box(-250, y - 8, BENCH_Z + 300, -100, y - 4, BENCH_Z + 320)]
    out += [box(40 + 34 * k, y - 10, BENCH_Z + 480 - 18 * k, 52 + 34 * k, y - 5, BENCH_Z + 700) for k in range(6)]
    coil = Manifold.cylinder(30, 110, circular_segments=48) - Manifold.cylinder(32, 80, circular_segments=48).translate((0, 0, -1))
    out.append(coil.rotate((90, 0, 0)).translate((480, y - 4, BENCH_Z + 520)))
    return compose(out)


def vise():
    x, y = VISE_AT
    base_ = box(x - 90, y - 60, BENCH_Z, x + 90, y + 90, BENCH_Z + 40)
    body = box(x - 70, y - 40, BENCH_Z + 40, x + 70, y + 80, BENCH_Z + 110)
    jaw = box(x - 75, y - 70, BENCH_Z + 60, x + 75, y - 40, BENCH_Z + 140) + box(x - 75, y + 80, BENCH_Z + 60, x + 75, y + 110, BENCH_Z + 140)
    screw = ycyl(10, y - 200, y - 70, x, BENCH_Z + 90, 24) + ycyl(5, y - 215, y - 200, x - 80, BENCH_Z + 90, 12).rotate((0, 0, 0))
    bar = rod((x - 90, y - 205, BENCH_Z + 90), (x + 90, y - 205, BENCH_Z + 90), 6, 16)
    return compose([base_, body, jaw, screw, bar])


def work():
    """A board in the vise and a box beside it."""
    x, y = VISE_AT
    return compose([box(x - 220, y - 39, BENCH_Z + 100, x + 260, y + 79, BENCH_Z + 125).rotate((0, 0, 0)),
                    box(x + 330, y + 150, BENCH_Z, x + 560, y + 330, BENCH_Z + 140)])


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, frame="world"):
    p = v1.part(key, label, fn, frame, mat, ex, kind, note, None, group, glow)
    return p


def Wb(fn):
    return lambda: body_to_world(fn())


def build_parts():
    pl = run_plan()
    hk = lambda: hook().rotate((0, 0, 70)).translate(HOOK_AT)  # noqa: E731  lying on the bench beside it
    P = [
        part("room", "Workshop", room, "wall", (0, 0, 0), "context", "Floor and wall."),
        part("bench", "Bench", bench, "wood", (0, 0, 0), "context", "A workbench."),
        part("pegboard", "Pegboard", pegboard, "board", (0, 0, 0), "context", "Pegboard."),
        part("tools", "Tools", tools, "tool", (0, 0, 0), "context", "Tools on the pegboard."),
        part("vise", "Vise", vise, "steel_dark", (0, 0, 0), "context", "A bench vise."),
        part("work", "Work", work, "wood_light", (0, 0, 0), "context", "A board in the vise, a box."),

        part("base", "Base", Wb(base), "printed_dark", (0, 0, 0), "printed",
             "Holds the cells, the charger module (its USB-C through the end wall), the BMS, the boost and buck "
             "modules and the stripboard. The button goes through the front. Four magnets and the tripod nut are in "
             "its floor. Print floor down.", "base"),
        part("lid", "Lid", Wb(lid), "printed_dark", (0, 0, 40), "printed",
             "Located by a plug, clamped by the arms' feet. Pads hold the cells in. Print top face down.", "lid"),
        part("arm_a", "Arm, charger end", Wb(lambda: arm(0)), "printed_dark", (0, 0, 70), "printed",
             "Two M4 × 16 screws through its foot and the lid into heat-set inserts. Print on its outer face.", "arms"),
        part("arm_b", "Arm, far end", Wb(lambda: arm(1)), "printed_dark", (0, 0, 70), "printed",
             "The same, mirrored.", "arms"),
        part("knob_a", "Knob", Wb(lambda: knob_at(0)), "printed_orange", (0, 0, 70), "printed",
             "Holds an M5 × 25 bolt's head. Tighten to hold the tilt.", "knobs"),
        part("knob_b", "Knob", Wb(lambda: knob_at(1)), "printed_orange", (0, 0, 70), "printed",
             "The other one.", "knobs"),
        part("hook", "Hook", Wb(hk), "printed_orange", (0, 0, 0), "printed",
             "Screws into the tripod nut to hang the light by its back, head down. A 1/4-20 × 1/2 in bolt's head "
             "goes in its pocket.", "hook"),
        part("shell", "Head shell", shell, "printed_dark", (0, 0, 0), "printed",
             "The head's frame. The heat sink goes in from the back, fins out, held by four M3 screws into its "
             "plate's ends. M5 heat-set inserts in its bosses take the knobs' bolts. Print front face down.",
             "shell", frame="head"),
        part("bezel", "Bezel", bezel, "printed_orange", (0, -45, 0), "printed",
             "Holds the diffuser against the shell with four M3 × 10 screws into heat-set inserts. Print front face "
             "down.", "bezel", frame="head"),

        part("heat_sink", "Heat sink", heat_sink, "alu", (0, 45, 0), "bought",
             f"Finned aluminium extrusion, {HS_L:.0f} × {HS_H:.0f} × {HS_BASE + HS_FIN:.0f} mm. The strip's heat "
             f"goes out of its fins: about {RTH:g} K/W standing in still air.", "heat", frame="head"),
        part("ntc", "NTC", ntc, "cable", (0, 45, 0), "bought",
             "A 10k NTC glued between two fins with thermal epoxy. The firmware dims the light if the heat sink gets "
             "too hot.", "heat", frame="head"),
        part("strips", "COB strip", strips, "strip", (0, -15, 0), "bought",
             f"{ROWS} rows of {ROW_L:.0f} mm of 24 V COB strip, CRI 90+, stuck to the heat sink's face. "
             f"{strip_watts():.1f} W at full.", "light", frame="head"),
        part("leds", "LEDs", strip_leds, "led", (0, -15, 0), "bought", "The COB's lit face.", "light", glow=2.0,
             frame="head"),
        part("links", "Row links", row_links, "cable", (0, -15, 0), "bought",
             "Short wires join the rows' + and − pads at alternate ends; the lead leaves through the shell's floor.",
             "light", frame="head"),
        part("diffuser", "Diffuser", diffuser, "diffuser", (0, -30, 0), "bought",
             f"Opal acrylic or polycarbonate, {DIFF_T:g} mm, cut to {HS_L:.0f} × {HS_H:.0f} mm.", "bezel", frame="head"),
        part("head_screws", "M3 screws", head_screws, "steel", (0, 0, 0), "bought",
             "M3 × 10: four into the heat sink, four for the bezel.", "shell", frame="head"),
        part("head_inserts", "Heat-set inserts", head_inserts, "brass", (0, 0, 0), "bought",
             "Four M3 for the bezel, two M5 for the knobs.", "shell", frame="head"),

        part("bolts", "M5 bolts", Wb(bolts), "steel", (0, 0, 70), "bought", "M5 × 25 hex bolts, one per knob.", "knobs"),
        part("washers", "Washers", Wb(washers), "nylon", (0, 0, 70), "bought", "M5 nylon, between each arm and boss.",
             "knobs"),
        part("foot_screws", "M4 screws", Wb(foot_screws), "steel", (0, 0, 70), "bought",
             "M4 × 16 button head, two per arm.", "arms"),
        part("base_inserts", "M4 heat-set inserts", Wb(base_inserts), "brass", (0, 0, 0), "bought",
             "In the base's four corner columns.", "base"),
        part("head_cable", "Head lead", Wb(head_cable), "cable", (0, 0, 0), "bought",
             "4-core, about 250 mm: the strip's + and −, the NTC's two. A loop lets the head tilt.", "light"),
        part("holder", "Cell holder", Wb(holder), "holder", (0, 0, 20), "bought",
             "Three 18650s in series, wire leads. On foam tape between the stops.", "cells"),
        part("cells", "18650 cells", Wb(cells), "cell", (0, 0, 30), "bought",
             f"Three matched {CELL_MAH:.0f} mAh flat-top cells, 3S: {pl['pack_wh']:.0f} Wh to use. "
             f"≈{pl['run_h']:.1f} h at full.", "cells"),
        part("bms", "3S BMS", Wb(bms), "module", (0, 0, 20), "bought",
             "Balances the cells and cuts off a short, an over-charge or a flat pack.", "power"),
        part("charger", "USB-C 3S charger", Wb(charger), "module", (0, 0, 20), "bought",
             "Charges the pack to 12.6 V from a USB-C supply. Its LED shows through the lid.", "power"),
        part("boost", "XL6009 boost", Wb(boost), "module", (0, 0, 20), "bought",
             "Lifts the pack's 9 to 12.6 V to the strip's 24 V. Set it before it's wired to the strip.", "power"),
        part("buck", "MP1584 buck", Wb(buck), "module", (0, 0, 20), "bought", "Feeds the XIAO 5 V from the pack.", "power"),
        part("stripboard", "Stripboard", Wb(stripboard), "pcb_strip", (0, 0, 20), "made",
             "46 × 20 mm: the XIAO, two MOSFETs standing, their gate resistors and pull-downs, the dividers and the "
             "button's pull-up. Two M2 screws to the posts.", "board"),
        part("xiao", "XIAO ESP32-C6", Wb(xiao), "pcb_black", (0, 0, 20), "bought",
             "Runs the button, the dimming, the heat and battery checks, and Thread.", "board"),
        part("headers", "Header pins", Wb(xiao_headers), "nylon", (0, 0, 20), "bought", "The XIAO's pins.", "board"),
        part("fets", "IRLB8721 × 2", Wb(fets), "fet", (0, 0, 20), "bought",
             "Q1 switches the boost module's ground, so it draws nothing while the light is off. Q2 dims the strip.",
             "board"),
        part("small_parts", "Resistors and capacitors", Wb(small_parts), "resistor", (0, 0, 20), "bought",
             "100 Ω gate resistors, 100 k pull-downs, the 1 M + 220 k battery divider, the NTC's 10 k, the "
             "button's 1 M pull-up, two 100 nF.", "board"),
        part("board_screws", "M2 × 6 screws", Wb(board_screws), "steel", (0, 0, 20), "bought", "Self-tapping.", "board"),
        part("button", "Push button", Wb(button), "steel", (0, -20, 0), "bought",
             "12 mm momentary, panel mount. Press: on or off. Hold: dim. Double press: the battery.", "button"),
        part("wires", "Wires inside", Wb(wires_inside), "cable", (0, 0, 20), "bought", "The pack, modules and button.",
             "board"),
        part("magnets", "Magnets", Wb(magnets), "steel", (0, 0, -20), "bought",
             "Four 20 × 3 mm neodymium discs, epoxied flush into the floor.", "base"),
        part("tripod_nut", "Tripod nut", Wb(tripod_nut), "steel", (0, 0, -20), "bought",
             "A 1/4-20 hex nut, epoxied into its pocket from below: fits a camera tripod or light stand.", "base"),
        part("hook_bolt", "Hook bolt", Wb(lambda: hook_bolt().rotate((0, 0, 70)).translate(HOOK_AT)), "steel",
             (0, 0, 0), "bought", "1/4-20 × 1/2 in hex bolt.", "hook"),
    ]
    return P


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= the battery and the heat (the planner's sums, in Python)
CELLS = 3               # in series
CELL_MAH = 3000.0       # each
USABLE = 0.90           # down to the firmware's cut-off, and the cells ageing
CELL_V = 3.6            # each cell through most of its discharge
STRIP_W_PER_M = 14.0    # 24 V COB, CRI 90+: its own rating. The planner takes yours
LM_PER_W = 95.0         # a fair figure for high-CRI COB: check the datasheet
BOOST_EFF = 0.90        # XL6009 from 3S to 24 V
BOOST_MAX_W = 15.0      # the most to ask of an XL6009 module from 9 V
BRIGHT = 1.0            # the brightness the planner starts at
RTH = 3.0               # the heat sink to the air, K/W, standing in still air with the fins upright: an estimate
HEAT_FRAC = 0.70        # of the strip's watts, the share that's heat
AMBIENT = 25.0          # °C
HOT_C, CUT_C, HOT_FLOOR = 60.0, 75.0, 0.25   # the firmware dims from HOT_C, down to HOT_FLOOR at CUT_C and above
LOW_V, LOW_CAP, EMPTY_V = 3.30, 0.25, 3.05   # per cell: dim to LOW_CAP under LOW_V, off under EMPTY_V
XIAO_MA = 30.0          # the XIAO awake with Thread's radio on, at 5 V: an estimate, measure yours
BUCK_EFF = 0.85         # MP1584 from the pack to 5 V, at that light load
CHARGE_MA = 1000.0      # the charger module into the pack
CHECK_H = 12.0          # asleep, it wakes this often to report the battery
CHECK_S = 20.0          # and stays up this long
IDLE_MIN = 10           # off this long, it goes to sleep (unless Stay reachable is on)
SLEEP_UA = [            # asleep, from the pack
    ("MP1584 buck, no load (an estimate)", 250.0),
    ("XIAO ESP32-C6 asleep, through its 5 V pin (an estimate)", 50.0),
    ("the charger module, no USB in (a guess)", 30.0),
    ("3S BMS board", 15.0),
    ("battery divider, 1 MΩ + 220 kΩ", 10.3),
]
BATT_DIV = (1000.0, 220.0)   # kΩ: top, bottom
PINS = {"battery": "D0", "ntc": "D1", "button": "D2", "light": "D3", "boost": "D4", "ntc_power": "D5"}


def strip_len():
    return ROWS * ROW_L


def strip_watts(wpm=STRIP_W_PER_M, length=None):
    return wpm * (strip_len() if length is None else length) / 1000


def heat_cap(temp_c, hot=HOT_C, cut=CUT_C, floor=HOT_FLOOR):
    """The firmware's limit from the heat sink's temperature: 1 up to hot, falling in a line to floor at cut."""
    if temp_c <= hot:
        return 1.0
    u = (temp_c - hot) / (cut - hot)
    return floor if u >= 1 else 1 - u * (1 - floor)


def brightness_cap(temp_c, cell_v, k=None):
    """The most the light may be. The same as workshop::cap() in firmware/packages/workshop.h."""
    k = k or settings()
    c = 1.0
    if temp_c is not None and not math.isnan(temp_c) and temp_c > k["hot_c"]:
        u = (temp_c - k["hot_c"]) / (k["cut_c"] - k["hot_c"])
        c = k["hot_floor"] if u >= 1 else 1 - u * (1 - k["hot_floor"])
    if cell_v is not None and not math.isnan(cell_v):
        if cell_v < k["empty_v"]:
            return 0.0
        if cell_v < k["low_v"]:
            c = min(c, k["low_cap"])
    return c


def settings(**kw):
    k = {"hot_c": HOT_C, "cut_c": CUT_C, "hot_floor": HOT_FLOOR, "low_v": LOW_V, "low_cap": LOW_CAP, "empty_v": EMPTY_V}
    k.update(kw)
    return k


def steady(b, w_full, ambient, rth, heat):
    """Where the brightness settles once the heat sink is warm: b, or lower if the heat cap pulls it down."""
    T = lambda x: ambient + w_full * x * heat * rth  # noqa: E731
    if heat_cap(T(b)) >= b:
        return b
    lo, hi = 0.0, b
    for _ in range(50):
        mid = (lo + hi) / 2
        if heat_cap(T(mid)) >= mid:
            lo = mid
        else:
            hi = mid
    return lo


def run_plan(bright=BRIGHT, ambient=AMBIENT, wpm=STRIP_W_PER_M, cell_mah=CELL_MAH, rth=RTH):
    w_full = strip_watts(wpm)
    max_power = min(1.0, BOOST_MAX_W / w_full)
    b = min(bright, max_power)
    b_eff = steady(b, w_full, ambient, rth, HEAT_FRAC)
    light_w = w_full * b_eff
    pack_v = CELLS * CELL_V
    xiao_w = XIAO_MA * 5.0 / 1000 / BUCK_EFF
    pack_w = light_w / BOOST_EFF + xiao_w
    pack_wh = CELLS * cell_mah / 1000 * CELL_V * USABLE
    sleep_ua = sum(v for _, v in SLEEP_UA)
    awake_ma = xiao_w / pack_v * 1000
    standby = sleep_ua / 1000 * 24 + 24 / CHECK_H * CHECK_S / 3600 * awake_ma
    return {"w_full": w_full, "max_power": max_power, "b": b, "b_eff": b_eff, "light_w": light_w,
            "lumens": light_w * LM_PER_W, "lux_1m": light_w * LM_PER_W / math.pi,
            "pack_w": pack_w, "pack_wh": pack_wh, "run_h": pack_wh / pack_w,
            "temp": ambient + light_w * HEAT_FRAC * rth, "temp_raw": ambient + w_full * b * HEAT_FRAC * rth,
            "peak_a": w_full * max_power / BOOST_EFF / (CELLS * 3.0),
            "sleep_ua": sleep_ua, "standby_mah": standby, "standby_days": cell_mah * USABLE / standby,
            "reach_mah": awake_ma * 24, "reach_days": cell_mah * USABLE / (awake_ma * 24),
            "charge_h": cell_mah / CHARGE_MA * 1.15}


def table():
    """The viewer's brightness slider reads this: every 5 %."""
    out = []
    for k in range(0, 21):
        p = run_plan(k / 20)
        out.append([k * 5, round(p["b_eff"], 3), round(p["light_w"], 2), round(p["lumens"]), round(p["run_h"], 2),
                    round(p["temp"], 1)])
    return out


PARTS = build_parts()


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def head_parts():
    return {"heat sink": heat_sink(), "strip": strips(), "diffuser": diffuser(), "screws": head_screws()}


def checks():
    bad = []
    b = base()
    inside = {"charger": charger(), "BMS": bms(), "boost module": boost(), "buck module": buck(),
              "stripboard": stripboard(), "XIAO": xiao(), "headers": xiao_headers(), "MOSFETs": fets(),
              "small parts": small_parts(), "button": button(), "cell holder": holder(), "cells": cells(),
              "board screws": board_screws()}
    for k, m in inside.items():
        v = vol(b ^ m)
        if v > 0.5:
            bad.append(f"base: the {k} runs into it ({v:.1f} mm³)")
    names = list(inside)
    for i, a in enumerate(names):
        for c in names[i + 1:]:
            if {a, c} <= {"stripboard", "XIAO", "headers", "MOSFETs", "small parts", "board screws"} or {a, c} == {"cell holder", "cells"}:
                continue
            v = vol(inside[a] ^ inside[c])
            if v > 0.5:
                bad.append(f"inside: the {a} and the {c} overlap ({v:.1f} mm³)")
    if vol(holder() ^ cells()) > 0.5:
        bad.append("the cells don't sit in their holder")
    li = lid()
    for k, m in inside.items():
        v = vol(li ^ m)
        if v > 0.05:
            bad.append(f"lid: the {k} runs into it ({v:.2f} mm³)")
    if vol(li ^ b) > 0.5:
        bad.append(f"lid: overlaps the base ({vol(li ^ b):.1f} mm³)")
    arms = arm(0) + arm(1)
    if vol(arms ^ (b + li)) > 0.5:
        bad.append(f"arms: run into the base or the lid ({vol(arms ^ (b + li)):.1f} mm³)")
    # the head in its shell, and the shell and bezel together
    sh, bz = shell(), bezel()
    for k, m in head_parts().items():
        for nm, p in (("shell", sh), ("bezel", bz)):
            v = vol(p ^ m)
            if v > 0.3 and not (k == "screws"):
                bad.append(f"{nm}: the {k} runs into it ({v:.1f} mm³)")
    if vol(sh ^ bz) > 0.3:
        bad.append(f"head: the bezel overlaps the shell ({vol(sh ^ bz):.1f} mm³)")
    if vol(heat_sink() ^ strips()) > 0.01 or vol(strips() ^ diffuser()) > 0.01:
        bad.append("head: the strip doesn't sit between the heat sink and the diffuser")
    hx = max(abs(v) for v in (sh + bz).bounding_box()[0::3])
    gap = ARM_X[1][0] - XC - hx
    if gap < WASHER_T:
        bad.append(f"head: only {gap:.1f} mm between its bosses and the arms, for a {WASHER_T:g} mm washer")
    # the head turns from straight up to straight down without hitting the base, the lid or the arms
    head = sh + bz + heat_sink()
    still = b + li + arm(0) + arm(1)
    hit = []
    for t in range(-90, 91, 15):
        if vol(head_to_body(head, t) ^ still) > 0.05:
            hit.append(t)
    if hit:
        bad.append(f"head: hits the base or arms at a tilt of {', '.join(f'{t}°' for t in hit)}")
    # the knobs on the arms
    for k in (0, 1):
        if vol(knob_at(k) ^ arm(k)) > 0.5:
            bad.append(f"knob {k + 1}: runs into its arm")
    # the bed
    for name, m in (("base", base()), ("lid", lid_print()), ("arm", arm_print(0)), ("shell", shell_print()),
                    ("bezel", bezel_print()), ("knob", knob()), ("hook", hook())):
        bb = m.bounding_box()
        if max(bb[3] - bb[0], bb[4] - bb[1]) > 250:
            bad.append(f"{name}: too long for the P2S bed")
    # power and heat
    pl = run_plan()
    if pl["max_power"] < 1:
        bad.append(f"power: the strip's {pl['w_full']:.1f} W is more than the boost module's {BOOST_MAX_W:g} W; the "
                   f"firmware caps it at {100 * pl['max_power']:.0f} %")
    if pl["b_eff"] < pl["b"] - 1e-6:
        bad.append(f"heat: at {AMBIENT:g} °C the heat sink settles at {HOT_C:g} °C or more and the light dims to "
                   f"{100 * pl['b_eff']:.0f} %")
    if pl["peak_a"] > 4.0:
        bad.append(f"power: {pl['peak_a']:.1f} A from a flat pack at full is more than the XL6009's 4 A switch")
    print(f"  base: {IL + 2 * WALL:.0f} × {OW:.0f} × {TOP_Z:.0f} mm; pivot {PIV_Z:.0f} mm up; head "
          f"{2 * SH_X:.0f} × {2 * SH_Z:.0f} × {SH_Y1 - BZ_Y0 + HS_FIN:.0f} mm; {gap:.1f} mm each side for the washers",
          file=sys.stderr)
    print(f"  light: {ROWS} × {ROW_L:.0f} mm of {STRIP_W_PER_M:g} W/m strip, {pl['w_full']:.1f} W at full "
          f"(≈{pl['lumens']:.0f} lm, ≈{pl['lux_1m']:.0f} lux at 1 m); heat sink ≈{pl['temp']:.0f} °C at {AMBIENT:g} °C",
          file=sys.stderr)
    print(f"  battery: {pl['pack_wh']:.0f} Wh to use; ≈{pl['run_h']:.1f} h at full, "
          f"≈{run_plan(0.5)['run_h']:.1f} h at 50 %; asleep ≈{pl['sleep_ua']:.0f} µA, ≈{pl['standby_days']:.0f} days; "
          f"kept reachable ≈{pl['reach_days']:.0f} days", file=sys.stderr)
    return bad


# ================================================================= specs, viewer
PETG_DENSITY = 1.27
LINKS = {"planner": "runtime_planner.html", "guide": "workshop_build_guide.html", "viewer": "workshop_light_viewer.html"}
PRINTED = {"base": base, "lid": lid, "arm_a": lambda: arm(0), "arm_b": lambda: arm(1), "knob_a": knob, "knob_b": knob,
           "hook": hook, "shell": shell, "bezel": bezel}


def grams(m):
    return m.volume() / 1000 * PETG_DENSITY


def specs():
    pl = run_plan()
    half = run_plan(0.5)
    total = sum(grams(f()) for f in PRINTED.values())
    return [
        ("Light", f"{ROWS} rows of 24 V COB strip, CRI 90+ · {pl['w_full']:.1f} W · ≈{pl['lumens']:.0f} lm, "
                  f"≈{pl['lux_1m']:.0f} lux at 1 m"),
        ("Battery", f"Three 18650s in series, {CELL_MAH:.0f} mAh · ≈{pl['run_h']:.1f} h at full, ≈{half['run_h']:.1f} h "
                    f"at 50 % · USB-C, ≈{pl['charge_h']:.1f} h from flat"),
        ("Heat", f"Finned heat sink ≈{pl['temp']:.0f} °C at full in a {AMBIENT:g} °C room · dims from {HOT_C:g} °C"),
        ("Button", "Press: on or off · hold: dim · double press: the battery in flashes"),
        ("Control", "XIAO ESP32-C6 · ESPHome over Thread when in reach · asleep when off"),
        ("Mounts", "Four magnets and a 1/4-20 tripod nut in the floor · a hook that screws into the nut"),
        ("Size", f"{IL + 2 * WALL:.0f} × {OW:.0f} mm base · {PIV_Z + ARM_R:.0f} mm tall · head tilts 90° up and down"),
        ("Print", f"≈{total:.0f} g PETG solid · no supports"),
    ]


def write_viewer(parts, path):
    pl = run_plan()
    pw = pivot_world()
    model = {
        "hinge": {"at": [round(v, 2) for v in pw], "yaw": math.radians(YAW), "tilt": TILT},
        "light": {"y": round(BZ_Y0 - 0.5, 2), "w": BZ_WIN[0] * 2, "h": BZ_WIN[1] * 2},
        "table": table(), "hot_c": HOT_C, "ambient": AMBIENT, "lux": round(pl["lux_1m"]),
        "views": {"bench": [[1300, -1500, 1900], [-60, 260, 990]],
                  "light": [[620, -260, 1180], [270, 230, 980]],
                  "inside": [[410, 20, 1230], [270, 230, 920]],
                  "head": [[180, -60, 1020], [260, 235, 990]],
                  "under": [[470, 120, 760], [265, 230, 900]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(grams(PRINTED[key]()), 1) if key in PRINTED else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "frame")}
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
COLORS = {"printed_dark": "#3a3d40", "printed_orange": "#e0782a", "alu": "#c9ced3", "strip": "#f3e6c4", "led": "#fff1d6",
          "diffuser": "#f4f4f2", "nylon": "#2a2a2a", "cable": "#26282a", "steel": "#9aa0a6", "steel_dark": "#4a5058",
          "brass": "#c9a24a", "pcb_strip": "#c08a4a", "pcb_black": "#1d1f1e", "module": "#2d4a6b", "fet": "#202224",
          "resistor": "#cbb98a", "holder": "#1c1c1c", "cell": "#3a8f5c", "wall": "#e4e1da", "wood": "#c9a878",
          "wood_light": "#e2c99a", "board": "#b8946a", "tool": "#5d6b78"}


def render_previews(parts):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    def shot(name, items, cam, size=(1400, 1050), bg="#f1ede6"):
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

    def head_world(m):
        return body_to_world(head_to_body(m, TILT))

    scene = []
    for p in PARTS:
        m = parts[p["key"]]
        if p["frame"] == "head":
            m = head_world(m)
        scene.append((m, p["mat"], 0.6 if p["mat"] == "diffuser" else 1))
    shot("bench", scene, [(1300, -1500, 1900), (-60, 260, 990), (0, 0, 1)], size=(1400, 1000))

    def light_items(tilt, lid_on=True):
        items = [(base(), "printed_dark", 1), (arm(0), "printed_dark", 1), (arm(1), "printed_dark", 1),
                 (knob_at(0), "printed_orange", 1), (knob_at(1), "printed_orange", 1), (foot_screws(), "steel", 1),
                 (button(), "steel", 1), (head_cable(tilt), "cable", 1)]
        if lid_on:
            items.append((lid(), "printed_dark", 1))
        for f, mat, op in ((shell, "printed_dark", 1), (bezel, "printed_orange", 1), (heat_sink, "alu", 1),
                           (diffuser, "diffuser", 0.75), (head_screws, "steel", 1)):
            items.append((head_to_body(f(), tilt), mat, op))
        return items

    shot("light", light_items(25), [(310, -330, 230), (93, 0, 60), (0, 0, 1)], size=(1300, 1000))
    shot("back", light_items(-10), [(-140, 330, 210), (93, 0, 60), (0, 0, 1)], size=(1300, 1000))
    inside = [(base(), "printed_dark", 1), (charger(), "module", 1), (bms(), "module", 1), (boost(), "module", 1),
              (buck(), "module", 1), (stripboard(), "pcb_strip", 1), (xiao(), "pcb_black", 1), (xiao_headers(), "nylon", 1),
              (fets(), "fet", 1), (small_parts(), "resistor", 1), (button(), "steel", 1), (holder(), "holder", 1),
              (cells(), "cell", 1), (wires_inside(), "cable", 1), (base_inserts(), "brass", 1), (board_screws(), "steel", 1)]
    shot("inside", inside, [(93, -150, 330), (93, 0, 10), (0, 1, 0)], size=(1500, 800))
    shot("charger_end", inside, [(-70, -120, 230), (45, 0, 12), (0, 0, 1)], size=(1000, 800))
    under = [(base(), "printed_dark", 1), (magnets(), "steel", 1), (tripod_nut(), "steel", 1)]
    shot("under", under, [(93, -60, -320), (93, 0, 0), (0, 1, 0)], size=(1300, 700))
    hd = [(shell(), "printed_dark", 1), (bezel().translate((0, -40, 0)), "printed_orange", 1),
          (diffuser().translate((0, -28, 0)), "diffuser", 0.7), (strips(), "strip", 1), (strip_leds(), "led", 1),
          (row_links(), "cable", 1), (heat_sink().translate((0, 40, 0)), "alu", 1), (ntc().translate((0, 40, 0)), "cable", 1),
          (head_inserts(), "brass", 1)]
    shot("head", hd, [(-190, -260, 150), (0, 0, 0), (0, 0, 1)], size=(1400, 950))
    shot("hook", [(hook(), "printed_orange", 1), (hook_bolt(), "steel", 1)], [(60, -70, 140), (0, 40, 3), (0, 0, 1)],
         size=(800, 800))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG


def petg_config():
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    return M.BAMBU_CONFIG                       # P2S, Bambu PETG, 0.20 mm Standard


def flat(m):
    return m.translate((0, 0, -m.bounding_box()[2]))


def lid_print():
    return flat(lid().rotate((180, 0, 0)))


def arm_print(k):
    return flat(arm(k).rotate((0, -90, 0) if k == 0 else (0, 90, 0)))    # outer face down


def shell_print():
    return flat(shell().rotate((90, 0, 0)))          # front face down


def bezel_print():
    return flat(bezel().rotate((90, 0, 0)))


def fit_plates():
    """PLA, before the set: the base's charger end (the USB-C port and the charger's pad), a corner of the floor with
    a magnet pocket and the tripod nut, one arm, one knob, and a short piece of the shell's end with its boss."""
    near = base() ^ box(-WALL - 1, -40, -1, 36.0, 40, RIM_Z + 1)
    floor_ = base() ^ box(70.0, -20, -1, 104.0, 20, FLOOR + 8)
    end = flat((shell() ^ box(60.0, -40, -40, 90, 40, 40)).rotate((90, 0, 0)))
    return [("1 Fit check - charger end, tripod nut, arm, knob, shell end",
             [("Charger end", near), ("Tripod nut", floor_), ("Arm", arm_print(0)), ("Knob", knob()), ("Shell end", end)])]


def petg_plates():
    return [("1 Workshop light - base and lid", [("Base", base()), ("Lid", lid_print())]),
            ("2 Workshop light - head, arms, knobs, hook",
             [("Shell", shell_print()), ("Bezel", bezel_print()), ("Arm charger end", arm_print(0)),
              ("Arm far end", arm_print(1)), ("Knob 1", knob()), ("Knob 2", knob()), ("Hook", hook())])]


# ================================================================= planner
STRIPS = [
    {"key": "cob14", "label": "24 V COB, 14 W/m, CRI 90+", "wpm": 14.0, "lmw": 95},
    {"key": "cob10", "label": "24 V COB, 10 W/m, CRI 90+", "wpm": 10.0, "lmw": 100},
    {"key": "cob20", "label": "24 V COB, 20 W/m", "wpm": 20.0, "lmw": 90},
    {"key": "custom", "label": "Something else", "wpm": 14.0, "lmw": 90},
]


def write_planner(path):
    pl = run_plan()
    plan = {"cells": CELLS, "cell_mah": CELL_MAH, "usable": USABLE, "cell_v": CELL_V, "boost_eff": BOOST_EFF,
            "boost_max_w": BOOST_MAX_W, "rows": ROWS, "row_l": ROW_L, "bright": BRIGHT, "rth": RTH, "heat": HEAT_FRAC,
            "ambient": AMBIENT, "hot_c": HOT_C, "cut_c": CUT_C, "hot_floor": HOT_FLOOR, "low_v": LOW_V,
            "low_cap": LOW_CAP, "empty_v": EMPTY_V, "xiao_ma": XIAO_MA, "buck_eff": BUCK_EFF, "charge_ma": CHARGE_MA,
            "check_h": CHECK_H, "check_s": CHECK_S, "idle_min": IDLE_MIN, "batt_div": list(BATT_DIV),
            "sleep": [{"what": k, "ua": v} for k, v in SLEEP_UA], "strips": STRIPS,
            "check": {"run_h": round(pl["run_h"], 2), "temp": round(pl["temp"], 1)}}
    tpl = open(os.path.join(HERE, "runtime_planner_template.html")).read()
    assert "/*PLANNER_JSON*/null" in tpl
    html = tpl.replace("/*PLANNER_JSON*/null", json.dumps(plan, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__VIEWER_URL__", LINKS["viewer"]).replace("__GUIDE_URL__", LINKS["guide"])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)}", file=sys.stderr)


# ================================================================= BOM
BOM_SECTIONS = (("light", "The head"), ("power", "Power"), ("board", "The stripboard"), ("mount", "Mounts"),
                ("fixing", "Fixing"))


def bom_rows():
    import csv
    return list(csv.DictReader(open(os.path.join(HERE, "bom.csv"), encoding="utf-8")))


def write_bom():
    rows = bom_rows()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Portable workshop light: bill of materials", "",
          f"Generated by `workshop_light.py` from `bom.csv` and the model, for one light with {ROWS} rows of strip.",
          "Prices are rough (US dollars, 2026-12-07).", "",
          "## Printed (PETG)", "", "| Part | PETG |", "| --- | ---: |"]
    for key, label in (("base", "Base"), ("lid", "Lid"), ("arm_a", "Arms, two"), ("shell", "Head shell"),
                       ("bezel", "Bezel"), ("knob_a", "Knobs, two"), ("hook", "Hook")):
        g = grams(PRINTED[key]()) * (2 if key in ("arm_a", "knob_a") else 1)
        md.append(f"| {label} | {g:.0f} g |")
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


if __name__ == "__main__":
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "workshop_light_viewer.html"))
    write_planner(os.path.join(OUT, "runtime_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "workshop_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(petg_plates(), os.path.join(OUT, "workshop_light_petg_set.3mf"), petg_config())
    render_previews(parts)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "workshop_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "workshop_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
