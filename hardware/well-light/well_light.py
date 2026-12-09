"""
Well light - concept model.

A light buried in the lawn, facing up, to light a tree from below. It's a printed can with walk-over glass on top: a
110 mm round of 6 mm toughened glass on an O-ring in the can's flange, clamped by a printed bezel on six screws. Inside,
a 12 V MR16 LED lamp sits in a cradle on a yoke, so it tilts up to 15° toward the tree. Under it, on four posts, is the
V2 board built for the MR16 (its Q1 switches the lamp, so it dims), with the XIAO, and an NTC on the lamp's back so the
firmware can turn the lamp down if the can gets hot. The cable comes in through a gland in the floor. The can stands
on a bed of gravel, so rain drains away under it.

Home Assistant sees one dimmable light and the lamp's temperature, through ESPHome over Thread. The board keeps a dusk
schedule on its own clock, like the hardscape light.

Printed (ASA; PLA first to check the fits):
  can     - the body, its flange, the posts for the board and the ribs for the yoke. Print it upright, flange up.
  bezel   - clamps the glass. Print it top face down.
  yoke    - a ring on the ribs, with the two arms the cradle pivots in. Print it ring down.
  cradle  - holds the lamp by its rim; two pins on its sides. Print it lip down.
Bought: the glass, an O-ring and a gasket, an MR16 lamp, a GU5.3 socket, the V2 board, a 1/4 in NPT gland, heat-set
inserts and screws, a desiccant pack, cable and gravel. See bom.csv.

Parametric: the tree, and how the lamp is aimed at it.
    ../../.venv/bin/python well_light.py                          # a tree 750 mm away, its canopy 2.5 to 6 m up
    ../../.venv/bin/python well_light.py --dist 1200 --tilt 14    # further out, tilted more
    ../../.venv/bin/python well_light.py --quick                  # checks only

Frames: "world": Z up, the lawn's surface at z = 0, the well's axis on x = y = 0. The tree is along +Y, and the lamp
tilts toward it about the X axis through PIVOT_Z. Everything is drawn in the world frame.

Run:   ../../.venv/bin/python well_light.py  ->  out/well_light_viewer.html, out/aim_planner.html,
       out/well_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
"""
import json
import math
import os
import sys

import numpy as np
from manifold3d import CrossSection, Manifold, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
V1_DIR = os.path.normpath(os.path.join(HERE, "..", "spotlight-v1"))
V2_DIR = os.path.normpath(os.path.join(HERE, "..", "spotlight-v2"))
sys.path[:0] = [V1_DIR, V2_DIR]
import spotlight as v1  # noqa: E402  shapes, the MR16, the gland, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the V2 board and its parts
from spotlight import box, poly, wire  # noqa: E402

SEG = 96


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the tree (world frame, mm)
DIST = _arg("--dist", 750.0)          # the well to the trunk's centre
TRUNK_R = 150.0
CANOPY_B = 2500.0                     # the canopy's underside
CANOPY_T = 6000.0                     # its top
CANOPY_R = 2000.0                     # its radius


def best_tilt(dist=DIST, hb=CANOPY_B, ht=CANOPY_T):
    """The tilt that points the lamp at the middle of the canopy, in degrees."""
    return math.degrees(math.atan2(dist, (hb + ht) / 2))


MAX_TILT = 15.0
TILT = _arg("--tilt", round(min(MAX_TILT, best_tilt()), 1))

# ================================================================= the top: glass, seal and bezel
GLASS_R, GLASS_T = 55.0, 6.0          # a 110 mm round of 6 mm toughened glass
BEZ_TOP = 3.0                         # the bezel's top, above the lawn
BEZ_LIP_T = 3.0                       # its lip over the glass
GASKET_T, GASKET_SQ = 1.0, 0.75       # a 1 mm EPDM ring between the lip and the glass, squeezed to 75 %
GLASS_TOP = BEZ_TOP - BEZ_LIP_T - GASKET_T * GASKET_SQ
SEAT_Z = GLASS_TOP - GLASS_T          # the flange's top face: the glass sits on it
BEZ_RI, BEZ_RO = 44.0, 68.0           # the window, and the bezel's outside
SKIRT_RI = GLASS_R + 0.5
BEZ_C = 2.0                           # a chamfer round the bezel's top edges, so nothing catches a foot or a mower
ORING_ID, ORING_CS = 95.0, 2.5        # a 95 x 2.5 mm O-ring in a face groove under the glass
GROOVE_RC, GROOVE_W, GROOVE_D = 49.5, 3.3, 1.9    # 24 % squeeze; the ring stretched about 0.7 % on the groove's inner wall
SCREW_R, SCREW_N = 61.5, 6            # M4 x 12 button-head screws into heat-set inserts in the flange
SCREW_D, SCREW_HEAD_D, SCREW_HEAD_H = 4.4, 8.4, 2.2
M4_INSERT_D, M4_INSERT_L = 5.6, 8.1
M3_INSERT_D = v2.INSERT_D             # 4.0, for a 5.7 mm M3 insert

# ================================================================= the can
CAN_RI, CAN_RO = 45.0, 49.0           # a 90 mm bore, 4 mm wall
FL_RO, FL_T = 68.0, 12.0              # the flange under the bezel; under it, a 45° cone back to the wall, so it prints
CAN_BOT = -172.0                      # the can's underside
FLOOR_T = 4.0
FLOOR_Z = CAN_BOT + FLOOR_T           # the floor's top, inside
GLAND_SPOT_R = 13.0                   # round the gland, the floor is thinned to the gland's 2 mm wall from inside

# ================================================================= the board (V2, built for the MR16)
BOARD_Z0 = FLOOR_Z + 24.0             # its back face: J1's plug hangs 20 mm under it
BOARD_DZ = BOARD_Z0 - v2.PCB_Z0       # the V2 model's board frame to here
POST_R = 4.5                          # four posts under the board's rod holes, an M3 insert in each
RIBS = (30.0, 150.0, 270.0)           # three ribs on the wall for the yoke, between the board's corners
RIB_W, RIB_R0 = 8.0, 40.0

# ================================================================= the lamp, its cradle and the yoke
LAMP_R = v1.BULB_D / 2                # an MR16: 50 mm across its rim
LAMP_L = v1.BULB_L                    # rim face to the pins' base
LAMP_TOP = SEAT_Z - 12.0              # the lamp's rim face, untilted
PIVOT_Z = LAMP_TOP - 6.0              # the tilt axis, along X
LAMP_W, LAMP_LM, BEAM = 5.0, 450.0, 36.0   # a 5 W, 450 lm, 36° MR16; the planner takes yours
CR_RI, CR_T = LAMP_R + 0.4, 3.0       # the cradle's band
CR_H, CR_LIP = 12.0, 1.5              # its height below the rim face; the lip over the rim
CR_LIP_RI = LAMP_R - 1.8
PIN_R, PIN_L = 3.0, 6.0               # its two pins, along X
CLIP_Z = LAMP_TOP - 2.6               # a groove for the lamp's spring clip, just behind the rim
YK_Z0, YK_T = PIVOT_Z - 30.0, 4.0     # the yoke's ring, on the ribs
YK_RI, YK_RO = 33.0, CAN_RI - 0.4
ARM_X0 = CR_RI + CR_T + 0.5           # the arms' inner faces: 0.5 mm off the band, closed up by the pins' screws
ARM_T, ARM_W = PIN_L - 0.5, 12.0
SOCKET = v1.SOCKET                    # a GU5.3 ceramic socket: 20 x 12 x 11 mm
ANT_A = 90.0                          # the FPC antenna on the wall, on the tree's side, near the top
ANT_Z = (-50.0, -15.1)

# ================================================================= the ground
GRAVEL_R, GRAVEL_Z = 160.0, -340.0    # a pit 320 mm across, 150 mm of gravel under the can
LAWN_T = 40.0
CABLE_D = 6.5                         # 2-core 16 AWG direct-burial cable: measure yours
CABLE_TO = (-700.0, 0.0, -260.0)      # where the drawn cable ends, toward the run


# ================================================================= helpers
def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def ring(r_out, r_in, z0, z1, seg=SEG):
    return cyl(r_out, z0, z1, seg=seg) - cyl(r_in, z0 - 1, z1 + 1, seg=seg)


def union(ms):
    ms = [m for m in ms if not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if len(ms) > 1 else (ms[0] if ms else Manifold())


def polar(r, a):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def torus(r, cs_r, z, seg=SEG):
    return CrossSection.circle(cs_r, 24).translate((r, 0)).revolve(seg).translate((0, 0, z))


def tilt(m, deg=None):
    """A part made untilted (the lamp's axis on Z), tilted toward the tree about the pivot."""
    d = TILT if deg is None else deg
    return m.translate((0, 0, -PIVOT_Z)).rotate((-d, 0, 0)).translate((0, 0, PIVOT_Z))


def tilt_pt(p, deg=None):
    d = math.radians(TILT if deg is None else deg)
    x, y, z = p[0], p[1], p[2] - PIVOT_Z
    return (x, y * math.cos(d) + z * math.sin(d), -y * math.sin(d) + z * math.cos(d) + PIVOT_Z)


def screw_xy():
    return [polar(SCREW_R, 30.0 + k * 360.0 / SCREW_N) for k in range(SCREW_N)]


def board_place(m):
    return m.translate((0, 0, BOARD_DZ))


# ================================================================= the can
def can():
    """The body: the bore, the flange with the O-ring's groove and the bezel's inserts, a 45° cone under the flange,
    the floor with the gland's hole, four posts for the board and three ribs for the yoke. Prints upright."""
    fl_z0 = SEAT_Z - FL_T
    cone_z0 = fl_z0 - (FL_RO - CAN_RO)
    outer = poly([(0, CAN_BOT), (CAN_RO, CAN_BOT), (CAN_RO, cone_z0), (FL_RO, fl_z0), (FL_RO, SEAT_Z),
                  (0, SEAT_Z)]).revolve(SEG)
    body = outer - cyl(CAN_RI, FLOOR_Z, SEAT_Z + 1)
    body -= cyl(GLAND_SPOT_R, CAN_BOT + v1.GLAND_WALL, FLOOR_Z + 0.01)
    body -= cyl(v1.GLAND_HOLE_D / 2, CAN_BOT - 1, FLOOR_Z, seg=64)
    body -= ring(GROOVE_RC + GROOVE_W / 2, GROOVE_RC - GROOVE_W / 2, SEAT_Z - GROOVE_D, SEAT_Z + 1)
    for x, y in screw_xy():
        body -= cyl(M4_INSERT_D / 2, SEAT_Z - M4_INSERT_L - 0.5, SEAT_Z + 1, x, y, 32)
    posts = [cyl(POST_R, FLOOR_Z - 0.01, BOARD_Z0, x, y, 32) for x, y in v2.RODS]
    ribs = []
    for a in RIBS:
        r = box(RIB_R0, -RIB_W / 2, FLOOR_Z - 0.01, CAN_RI + 1.0, RIB_W / 2, YK_Z0).rotate((0, 0, a))
        ribs.append(r)
    body = union([body] + posts + ribs)
    holes = [cyl(M3_INSERT_D / 2, BOARD_Z0 - 6.5, BOARD_Z0 + 1, x, y, 32) for x, y in v2.RODS]
    holes += [cyl(M3_INSERT_D / 2, YK_Z0 - 6.5, YK_Z0 + 1, *polar(42.0, a), 32) for a in RIBS]
    return body - union(holes)


def gravel_cut():
    return cyl(CAN_RO + 0.5, CAN_BOT, 0) + cyl(FL_RO + 0.5, SEAT_Z - FL_T - (FL_RO - CAN_RO), 0)


def bezel():
    """Clamps the glass: a lip over its edge, a skirt round it that comes down onto the flange, so the screws stop when
    the gasket is squeezed by a quarter. The screws' heads sit in counterbores, below the top. Prints top face down."""
    prof = poly([(BEZ_RI + BEZ_C * 0.5, BEZ_TOP), (BEZ_RO - BEZ_C, BEZ_TOP), (BEZ_RO, BEZ_TOP - BEZ_C),
                 (BEZ_RO, SEAT_Z), (SKIRT_RI, SEAT_Z), (SKIRT_RI, BEZ_TOP - BEZ_LIP_T),
                 (BEZ_RI, BEZ_TOP - BEZ_LIP_T), (BEZ_RI, BEZ_TOP - BEZ_C * 0.5)])
    b = prof.revolve(SEG)
    for x, y in screw_xy():
        b -= cyl(SCREW_D / 2, SEAT_Z - 1, BEZ_TOP + 1, x, y, 32)
        b -= cyl(SCREW_HEAD_D / 2 + 0.3, BEZ_TOP - SCREW_HEAD_H - 0.6, BEZ_TOP + 1, x, y, 32)
    return b


def glass():
    return cyl(GLASS_R, SEAT_Z, GLASS_TOP)


def gasket():
    return ring(GLASS_R - 0.5, BEZ_RI + 1.0, GLASS_TOP, GLASS_TOP + GASKET_T * GASKET_SQ)


def o_ring():
    return torus(GROOVE_RC, ORING_CS / 2 * 0.86, SEAT_Z - GROOVE_D / 2 - 0.05)


def bezel_screws():
    out = []
    for x, y in screw_xy():
        top = BEZ_TOP - 0.6
        out += [Manifold.cylinder(SCREW_HEAD_H, SCREW_HEAD_D / 2, SCREW_HEAD_D / 2 - 1.2, circular_segments=24)
                .translate((x, y, top - SCREW_HEAD_H)), cyl(1.9, top - SCREW_HEAD_H - 12.0, top - SCREW_HEAD_H, x, y, 16)]
    return union(out)


def m4_inserts():
    return union([cyl(M4_INSERT_D / 2 + 0.3, SEAT_Z - M4_INSERT_L, SEAT_Z - 0.2, x, y, 24) - cyl(1.9, SEAT_Z - 9, SEAT_Z, x, y, 16)
                  for x, y in screw_xy()])


def m3_inserts():
    spots = [(x, y, BOARD_Z0) for x, y in v2.RODS] + [(*polar(42.0, a), YK_Z0) for a in RIBS]
    return union([cyl(M3_INSERT_D / 2 + 0.3, z - 5.7, z - 0.1, x, y, 24) - cyl(1.4, z - 6, z, x, y, 16) for x, y, z in spots])


# ================================================================= the board
def board():
    return board_place(v2.pcb())


def board_parts():
    q1 = box(-7.5 - 5.2, -16.2 - 7.5, v2.PCB_Z1, -7.5 + 5.2, -16.2 + 7.5, v2.PCB_Z1 + 4.6)    # Q1, IRLZ44N laid flat
    return board_place(union([v2.tb_led(), v2.tb_in(), v2.power_parts(), v2.logic_parts(), v2.xiao_socket(), q1]))


def board_xiao():
    return board_place(v2.xiao_board() + v2.xiao_metal())


def board_screws():
    z = BOARD_Z0 + v2.PCB_T
    return union([cyl(2.75, z, z + 2.4, x, y, 24) + cyl(1.4, z - 6, z, x, y, 16) for x, y in v2.RODS])


def antenna():
    """The FPC antenna, stuck to the can's wall on the tree's side, near the top: the board's only way out is up."""
    t = box(CAN_RI - 0.5, -4.5, ANT_Z[0], CAN_RI - 0.25, 4.5, ANT_Z[1])
    return t.rotate((0, 0, ANT_A))


def gland():
    return v1.gland().translate((0, 0, CAN_BOT))


def desiccant():
    return box(14.0, -10.0, FLOOR_Z, 34.0, 12.0, FLOOR_Z + 6.0)


# ================================================================= the lamp, untilted, then tilted
def _lamp():
    """v1's MR16, its rim face at LAMP_TOP."""
    return v1.bulb().translate((0, 0, LAMP_TOP - v1.PIN_BASE_Z - LAMP_L))


def _lamp_face():
    return cyl(LAMP_R - 1.6, LAMP_TOP - 0.6, LAMP_TOP + 0.01)


def _socket():
    sx, sy, sh = SOCKET
    z1 = LAMP_TOP - LAMP_L + 5.0          # the pins go 5 mm into it
    return box(-sx / 2, -sy / 2, z1 - sh, sx / 2, sy / 2, z1)


def _cradle():
    z0 = LAMP_TOP - CR_H
    band = ring(CR_RI + CR_T, CR_RI, z0, LAMP_TOP) + ring(CR_RI + CR_T, CR_LIP_RI, LAMP_TOP, LAMP_TOP + CR_LIP)
    band -= ring(CR_RI + 1.0, CR_RI - 0.5, CLIP_Z - 0.7, CLIP_Z + 0.7)
    pins = [Manifold.cylinder(PIN_L + 0.5, PIN_R, circular_segments=32).rotate((0, s * 90, 0)).translate((s * (CR_RI + CR_T - 0.5), 0, PIVOT_Z))
            for s in (-1, 1)]
    holes = [Manifold.cylinder(9.0, 1.25, circular_segments=16).rotate((0, s * 90, 0)).translate((s * (ARM_X0 + ARM_T - 8.5), 0, PIVOT_Z))
             for s in (-1, 1)]
    return union([band] + pins) - union(holes)


def _clip():
    return torus(CR_RI + 0.2, 0.55, CLIP_Z)


def _ntc():
    """A 10k NTC bead taped to the lamp's back, toward -Y; its lead goes to J3."""
    return Manifold.sphere(1.6, 16).translate((0, -19.5, LAMP_TOP - 24.0))


def lamp():
    return tilt(_lamp())


def lamp_face():
    return tilt(_lamp_face())


def socket():
    return tilt(_socket())


def cradle():
    return tilt(_cradle())


def clip():
    return tilt(_clip())


def ntc():
    return tilt(_ntc())


def yoke():
    """A ring on the three ribs, and two arms the cradle's pins pivot in. Print it ring down."""
    r = ring(YK_RO, YK_RI, YK_Z0, YK_Z0 + YK_T)
    arms = []
    for s in (-1, 1):
        x0, x1 = ARM_X0, ARM_X0 + ARM_T
        a = box(x0, -ARM_W / 2, YK_Z0, x1, ARM_W / 2, PIVOT_Z)
        a += Manifold.cylinder(ARM_T, ARM_W / 2, circular_segments=48).rotate((0, 90, 0)).translate((x0, 0, PIVOT_Z))
        a += box(x0, -ARM_W / 2, YK_Z0, x1 + 6.0, ARM_W / 2, YK_Z0 + YK_T)       # a foot on the ring, outside the arm
        arms.append(a if s > 0 else a.mirror((1, 0, 0)))
    body = union([r] + arms)
    body -= union([Manifold.cylinder(ARM_T + 2, PIN_R + 0.25, circular_segments=32).rotate((0, 90, 0)).translate((x, 0, PIVOT_Z))
                   for x in (ARM_X0 - 1, -ARM_X0 - ARM_T - 1)])
    body -= union([cyl(1.7, YK_Z0 - 1, YK_Z0 + YK_T + 1, *polar(42.0, a), 24) for a in RIBS])
    return body ^ cyl(YK_RO, YK_Z0 - 1, PIVOT_Z + ARM_W)


def yoke_screws():
    """Two M3 x 8 with washers clamp the cradle's pins in the arms; three M3 x 8 hold the ring to the ribs."""
    out = []
    for s in (-1, 1):
        xo = s * (ARM_X0 + ARM_T)
        out.append(Manifold.cylinder(2.4, 2.75, circular_segments=24).rotate((0, s * 90, 0)).translate((xo, 0, PIVOT_Z)))
        out.append(Manifold.cylinder(8.0, 1.4, circular_segments=16).rotate((0, -s * 90, 0)).translate((xo, 0, PIVOT_Z)))
    for a in RIBS:
        x, y = polar(42.0, a)
        out += [cyl(2.75, YK_Z0 + YK_T, YK_Z0 + YK_T + 2.4, x, y, 24), cyl(1.4, YK_Z0 - 4.0, YK_Z0 + YK_T, x, y, 16)]
    return union(out)


def wires():
    """The lamp's two leads from its socket down to J2, and the NTC's lead to J3. Drawn, not checked."""
    sz = _socket().bounding_box()[2]
    out = []
    j2 = (-2.54 + 1.5, -29.0 + 4.0, v2.PCB_Z1 + 9.0 + BOARD_DZ)
    for dx in (-2.0, 2.0):
        a = tilt_pt((dx, 0.0, sz - 1.0))
        out.append(wire([a, (a[0], a[1] - 6.0, a[2] - 14.0), (j2[0] + dx * 1.2, -18.0, BOARD_Z0 + 30.0),
                         (j2[0] + dx * 1.2, j2[1], j2[2])], 0.8, 10))
    n = tilt_pt((0, -19.5, LAMP_TOP - 24.0))
    j3 = (-27.0, 16.0, v2.PCB_Z1 + 10.0 + BOARD_DZ)
    out.append(wire([n, (n[0] - 8, n[1] - 8, n[2] - 10), (-32.0, -10.0, BOARD_Z0 + 32.0), (j3[0], j3[1], j3[2] + 4), j3], 0.5, 8))
    return union(out)


def supply_tail():
    """The cable, out of the gland, down into the gravel and off toward the run."""
    z = CAN_BOT - 15.5
    return wire([(0, 0, z), (0, 0, z - 40.0), (-60.0, 0, z - 80.0), (-250.0, 0, -270.0), CABLE_TO], CABLE_D / 2, 16)


# ================================================================= the ground and the tree
def lawn():
    return box(-1400, -1200, -LAWN_T, 1400, DIST + CANOPY_R + 400, 0.0) - cyl(FL_RO + 0.5, -LAWN_T - 1, 1)


def gravel():
    return cyl(GRAVEL_R, GRAVEL_Z, -LAWN_T) - gravel_cut()


def trunk():
    t = Manifold.cylinder(CANOPY_B + 900, TRUNK_R, TRUNK_R * 0.7, circular_segments=48).translate((0, DIST, -LAWN_T))
    flare = Manifold.cylinder(260, TRUNK_R * 1.5, TRUNK_R, circular_segments=48).translate((0, DIST, -LAWN_T))
    limbs = [wire([(0, DIST, CANOPY_B - 300), (dx, DIST + dy, CANOPY_B + 900)], 55, 16)
             for dx, dy in ((-900, 300), (700, 500), (100, -800))]
    return union([t, flare] + limbs)


def canopy():
    hz = (CANOPY_T - CANOPY_B) / 2
    c = Manifold.sphere(1.0, 48).scale((CANOPY_R, CANOPY_R, hz)).translate((0, DIST, CANOPY_B + hz))
    lumps = [Manifold.sphere(1.0, 32).scale((CANOPY_R * 0.55, CANOPY_R * 0.55, hz * 0.55))
             .translate((dx, DIST + dy, CANOPY_B + hz + dz)) for dx, dy, dz in
             ((-1300, 400, 300), (1200, -300, 500), (200, 1300, -200), (-200, -1400, 100), (500, 300, hz * 0.6))]
    return union([c] + lumps)


# ================================================================= the sums (the planner re-does these in JavaScript)
SUPPLY_V = 12.0
BRIDGE_V = 0.9          # the V2 board's bridge: two Schottky drops between J1 and J2
BOARD_W = 1.0           # the V2 board and the XIAO, on Thread
F1_HOLD_A = 0.75        # the V2 board's polyfuse
LAMP_MIN_V = 10.0       # most 12 V MR16 LED lamps want 10 to 14 V; check yours
AWG_OHM_M = {"18": 0.021, "16": 0.0132, "14": 0.0083, "12": 0.0052}   # one core
LEAD_AWG = "16"
LEAD_M = 6.0            # from the tee on the yard's run to the well
CD_FACTOR = 0.75        # a lamp's peak candela, near enough: this share of its lumens spread over its beam's cone
HOT_C, CUT_C, HOT_FLOOR, OFF_C = 60.0, 75.0, 0.3, 85.0   # the lamp's back: dim from 60 °C to 30 % at 75 °C; off at 85
AMBIENT = 25.0          # a summer night, in the ground
RTH = 5.0               # the can in the ground, K a watt: a guess until it's measured
BRIGHT = 0.8            # the evening brightness
PINS = {"lamp": "D2", "ntc": "D1"}
GLASS_ALLOW = 50.0      # toughened glass, MPa: a working stress with a margin
GLASS_NU = 0.22
FOOT_N = 1000.0         # a heavy foot on the glass, or a heel, N
HEEL_R = 12.5           # spread over a circle this big, mm


def plate_stress(load_n, a, t, r0, nu):
    """The most stress in a round plate simply supported at radius a, under load_n spread over a circle of radius r0 at
    its centre (Roark, table 11.2, case 16): MPa for N and mm. Under 1.7 t, r0 is the equivalent radius Roark gives."""
    if r0 < 1.7 * t:
        r0 = math.sqrt(1.6 * r0 * r0 + t * t) - 0.675 * t
    return 3 * load_n / (2 * math.pi * t * t) * ((1 + nu) * math.log(a / r0) + 1)


def glass_check(t=GLASS_T):
    a = GROOVE_RC + GROOVE_W / 2
    s = plate_stress(FOOT_N, a, t, HEEL_R, GLASS_NU)
    return {"stress": s, "allow": GLASS_ALLOW, "ok": s <= GLASS_ALLOW, "span": 2 * a}


def heat_cap(temp_c, hot_c=HOT_C, cut_c=CUT_C, floor=HOT_FLOOR, off_c=OFF_C):
    """The most the lamp may be at this temperature on its back: 1 up to hot_c, falling in a line to floor at cut_c,
    floor above that, and off at off_c. firmware/packages/well.h has the same sums. None (no reading) doesn't hold it
    down."""
    if temp_c is None or temp_c != temp_c:
        return 1.0
    if temp_c >= off_c:
        return 0.0
    if temp_c <= hot_c:
        return 1.0
    u = (temp_c - hot_c) / (cut_c - hot_c)
    return floor if u >= 1.0 else 1.0 - u * (1.0 - floor)


def steady(lamp_w, ambient, rth, bright):
    """Where the lamp settles: its brightness under the cap, and the temperature then. The cap falls as the can warms,
    so it's the brightness b at which the cap at the temperature b makes is b; found by halving the range."""
    def temp(b):
        return ambient + rth * (lamp_w * b + BOARD_W)
    if heat_cap(temp(bright)) >= bright:
        return bright, temp(bright)
    lo, hi = 0.0, bright
    for _ in range(40):
        mid = (lo + hi) / 2
        if heat_cap(temp(mid)) >= mid:
            lo = mid
        else:
            hi = mid
    return lo, temp(lo)


def well_plan(dist=DIST / 1000, hb=CANOPY_B / 1000, ht=CANOPY_T / 1000, rc=CANOPY_R / 1000, rt=TRUNK_R / 1000,
              tilt=TILT, beam=BEAM, lm=LAMP_LM, lamp_w=LAMP_W, lead=LEAD_M, awg=LEAD_AWG, ambient=AMBIENT, rth=RTH,
              bright=BRIGHT):
    """Where the beam lands on the tree, how bright it is there, the volts at the lamp, and how warm the can gets.
    Lengths in metres, angles in degrees."""
    half = math.radians(beam / 2)
    th = math.radians(tilt)
    cd = CD_FACTOR * lm / (2 * math.pi * (1 - math.cos(half)))
    hc = (hb + ht) / 2
    best = math.degrees(math.atan2(dist, hc))
    hi_a = min(th + half, math.radians(89.0))
    y_lo = hc * math.tan(th - half)                 # the beam halfway up the canopy, along the aim
    y_hi = hc * math.tan(hi_a)
    across = 2 * hc / math.cos(th) * math.tan(half)
    c0, c1 = dist - rc, dist + rc
    over = max(0.0, min(y_hi, c1) - max(y_lo, c0))
    cover = over / (2 * rc)
    in_canopy = over / max(y_hi - y_lo, 1e-9)
    r_axis = hb / math.cos(th)
    lux = cd * bright / (r_axis * r_axis) * math.cos(th)
    r_top = ht / math.cos(th)
    lux_top = cd * bright / (r_top * r_top) * math.cos(th)
    face = dist - rt
    trunk_from = face / math.tan(hi_a) if face > 0 else 0.0
    amps = (lamp_w + BOARD_W) / SUPPLY_V
    v_well = SUPPLY_V - 2 * AWG_OHM_M[awg] * lead * amps
    v_lamp = v_well - BRIDGE_V
    b_eff, temp = steady(lamp_w, ambient, rth, bright)
    t_full = ambient + rth * (lamp_w + BOARD_W)
    return {"cd": cd, "best": best, "y_lo": y_lo, "y_hi": y_hi, "across": across, "cover": cover,
            "in_canopy": in_canopy, "lux": lux, "lux_top": lux_top, "trunk_from": trunk_from, "amps": amps,
            "v_well": v_well, "v_lamp": v_lamp, "v_ok": v_lamp >= LAMP_MIN_V, "f1_ok": amps <= F1_HOLD_A,
            "b_eff": b_eff, "temp": temp, "t_full": t_full, "cap_full": heat_cap(t_full),
            "w_full": lamp_w + BOARD_W, "w_evening": lamp_w * b_eff + BOARD_W, "tilt_ok": tilt <= MAX_TILT}


# ================================================================= the parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, tilts=False):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["tilts"] = tilts
    return p


EX_UP = (0, 0, 90)


def build_parts():
    pl = well_plan()
    g = glass_check()
    P = [
        part("lawn", "Lawn", lawn, "lawn", (0, 0, 0), "context", "Lawn."),
        part("gravel", "Gravel", gravel, "gravel", (0, 0, 0), "context",
             f"A pit {2 * GRAVEL_R:.0f} mm across and {-GRAVEL_Z:.0f} mm deep, filled with 10 to 20 mm gravel: water drains "
             "down and away from the can."),
        part("trunk", "Trunk", trunk, "bark", (0, 0, 0), "context", f"{DIST / 1000:.2f} m from the well."),
        part("canopy", "Canopy", canopy, "foliage", (0, 0, 0), "context",
             f"From {CANOPY_B / 1000:.1f} m to {CANOPY_T / 1000:.1f} m up, {2 * CANOPY_R / 1000:.1f} m across."),
        part("bezel", "Bezel", bezel, "printed", (0, 0, 150), "printed",
             f"Clamps the glass on six M4 screws; its skirt stops on the flange so the gasket is squeezed by a quarter. "
             f"{BEZ_TOP:.0f} mm proud of the lawn, its edges chamfered. Print top face down.", "top"),
        part("bezel_screws", "M4 × 12 button-head screws", bezel_screws, "steel", (0, 0, 170), "bought",
             "Six, stainless, into heat-set inserts in the flange. Tighten in a star.", "top"),
        part("gasket", "Gasket", gasket, "rubber", (0, 0, 130), "bought",
             f"A ring of 1 mm EPDM sheet, {2 * BEZ_RI + 2:.0f} to {2 * GLASS_R - 1:.0f} mm, between the lip and the glass.", "top"),
        part("glass", "Glass", glass, "glass", (0, 0, 110), "bought",
             f"{2 * GLASS_R:.0f} × {GLASS_T:.0f} mm toughened. A heel on it: ≈{g['stress']:.0f} MPa of {g['allow']:.0f}.", "top"),
        part("oring", "O-ring", o_ring, "rubber", (0, 0, 95), "bought",
             f"{ORING_ID:.0f} × {ORING_CS:g} mm, nitrile or EPDM, in the flange's groove under the glass.", "top"),
        part("can", "Can", can, "printed", (0, 0, 0), "printed",
             "The body: the flange, the O-ring's groove, four posts for the board and three ribs for the yoke. Print it "
             "upright; the cone under the flange is 45°.", "can"),
        part("m4_inserts", "M4 heat-set inserts", m4_inserts, "brass", (0, 0, 0), "bought", "Six in the flange.", "can"),
        part("m3_inserts", "M3 heat-set inserts", m3_inserts, "brass", (0, 0, 0), "bought",
             "Four in the posts, three in the ribs.", "can"),
        part("gland", "Cable gland", gland, "nylon", (0, 0, -40), "bought",
             "1/4 in NPT, in the floor. The cable comes up through it.", "can"),
        part("desiccant", "Desiccant pack", desiccant, "desiccant", (0, 0, 40), "bought",
             "5 g of silica gel on the floor: the can breathes a little as it warms and cools.", "can"),
        part("lamp", "MR16 lamp", lamp, "lamp", (0, 0, 60), "bought",
             f"12 V LED, GU5.3, {LAMP_W:g} W, ≈{LAMP_LM:.0f} lm, {BEAM:g}°, 2700 K. One sold as dimmable.", "lamp",
             tilts=True),
        part("lamp_face", "Its lens", lamp_face, "led", (0, 0, 60), "bought", "The lamp's front.", "lamp", glow=2.0,
             tilts=True),
        part("socket", "GU5.3 socket", socket, "ceramic", (0, 0, 20), "bought", "Ceramic, with its leads.", "lamp",
             tilts=True),
        part("clip", "Spring clip", clip, "steel", (0, 0, 60), "bought",
             "An MR16 retaining clip, in the groove behind the lamp's rim.", "lamp", tilts=True),
        part("ntc", "NTC", ntc, "module", (0, 0, 60), "bought",
             "A 10k bead, taped to the lamp's back, to J3: the firmware turns the lamp down if it gets hot.", "lamp",
             tilts=True),
        part("cradle", "Cradle", cradle, "printed", (0, 0, 45), "printed",
             f"Holds the lamp by its rim; it pivots on its two pins. Up to {MAX_TILT:.0f}° toward the tree; set at "
             f"{TILT:g}°. Print lip down.", "aim", tilts=True),
        part("yoke", "Yoke", yoke, "printed", (0, 0, 30), "printed",
             "A ring on the three ribs, with the arms the cradle pivots in. Print ring down.", "aim"),
        part("yoke_screws", "M3 × 8 screws", yoke_screws, "steel", (0, 0, 30), "bought",
             "Two clamp the cradle's pins at the angle you set; three hold the ring to the ribs.", "aim"),
        part("board", "V2 control board", board, "pcb", (0, 0, 0), "made",
             "Built for the MR16: Q1, R3 and R5 fitted, JP1 on 1-2. The lamp goes across J2's LED+ and SW−.", "board"),
        part("board_parts", "Board parts", board_parts, "module", (0, 0, 0), "made", "The V2 board's parts.", "board"),
        part("xiao", "XIAO ESP32-C6", board_xiao, "pcb_black", (0, 0, 0), "bought",
             "Runs the dusk schedule and the heat cap itself.", "board"),
        part("board_screws", "M3 × 6 screws", board_screws, "steel", (0, 0, 0), "bought", "Into the posts.", "board"),
        part("antenna", "FPC antenna", antenna, "antenna", (0, 0, 0), "bought",
             "Molex 146153-0100 on the wall at the top, toward the tree: the radio's only way out is up through the "
             "glass.", "board"),
        part("wires", "Wires inside", wires, "cable", (0, 0, 0), "bought", "The lamp's leads to J2, the NTC's to J3.", "board"),
        part("cable", "Supply cable", supply_tail, "cable_feed", (0, 0, 0), "bought",
             f"2-core {LEAD_AWG} AWG direct-burial cable from the yard's run: {pl['v_lamp']:.1f} V at the lamp over "
             f"{LEAD_M:g} m.", "power"),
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
    pl = well_plan()
    cn, bz, yk = can(), bezel(), yoke()
    # the glass, the seal and the bezel
    if GLASS_R + 0.4 > SKIRT_RI:
        bad.append("glass: it doesn't clear the bezel's skirt")
    if GROOVE_RC + GROOVE_W / 2 > GLASS_R - 2.5 or GROOVE_RC - GROOVE_W / 2 < CAN_RI + 1.5:
        bad.append("O-ring: its groove isn't on the glass's seat with a land each side")
    sq = 1 - GROOVE_D / ORING_CS
    if not 0.15 <= sq <= 0.30:
        bad.append(f"O-ring: it's squeezed {sq * 100:.0f} %, not 15 to 30 %")
    if ORING_ID / 2 > GROOVE_RC - GROOVE_W / 2:
        bad.append("O-ring: it should be a little smaller than the groove's inner wall, so it sits on it")
    for x, y in screw_xy():
        if math.hypot(x, y) - SCREW_HEAD_D / 2 < SKIRT_RI + 0.8 or math.hypot(x, y) + SCREW_HEAD_D / 2 > BEZ_RO - 1.5:
            bad.append("bezel: a screw's head isn't on the skirt")
            break
    v = vol(bz ^ glass())
    if v > 0.01:
        bad.append(f"bezel: it runs into the glass ({v:.2f} mm³)")
    v = vol(bz ^ cn)
    if v > 0.01:
        bad.append(f"bezel: it runs into the can ({v:.2f} mm³)")
    g = glass_check()
    if not g["ok"]:
        bad.append(f"glass: a {FOOT_N:.0f} N heel stresses it to {g['stress']:.0f} MPa, over {GLASS_ALLOW:.0f}")
    # inside: the board, the lamp at every tilt, the yoke
    inside = {"board": board(), "board parts": board_parts(), "XIAO": board_xiao(), "gland": gland(),
              "desiccant": desiccant(), "antenna": antenna(), "yoke": yk}
    for name, m in inside.items():
        if name == "gland":
            continue
        v = vol(cn ^ m)
        if v > (0.5 if name != "antenna" else 0.05):
            bad.append(f"can: the {name} runs into it ({v:.1f} mm³)")
    names = list(inside)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if {a, b} <= {"board", "board parts", "XIAO"}:
                continue
            v = vol(inside[a] ^ inside[b])
            if v > 0.05:
                bad.append(f"inside: the {a} and the {b} overlap ({v:.2f} mm³)")
    for t in (0.0, TILT, MAX_TILT):
        moving = {"lamp": tilt(_lamp(), t), "socket": tilt(_socket(), t), "cradle": tilt(_cradle(), t)}
        for name, m in moving.items():
            for what, s in (("glass", glass()), ("can", cn), ("board parts", board_parts()), ("XIAO", board_xiao()),
                            ("antenna", antenna()), ("bezel", bz)):
                v = vol(m ^ s)
                if v > 0.05:
                    bad.append(f"at {t:g}°: the {name} runs into the {what} ({v:.2f} mm³)")
            v = vol(m ^ yk)
            if v > 0.05:
                bad.append(f"at {t:g}°: the {name} runs into the yoke ({v:.2f} mm³)")
        top = tilt(_cradle(), t).bounding_box()[5]
        if top > SEAT_Z - 1.0:
            bad.append(f"at {t:g}°: the cradle comes within {SEAT_Z - top:.1f} mm of the glass")
    if TILT > MAX_TILT:
        bad.append(f"tilt: {TILT:g}° is more than the cradle's {MAX_TILT:g}°")
    if not pl["v_ok"]:
        bad.append(f"power: {pl['v_lamp']:.2f} V at the lamp is under its {LAMP_MIN_V:g} V")
    if not pl["f1_ok"]:
        bad.append(f"power: {pl['amps']:.2f} A is over the board's {F1_HOLD_A} A polyfuse")
    if pl["cover"] < 0.5:
        bad.append(f"aim: the beam covers only {pl['cover'] * 100:.0f} % of the canopy")
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "aim_planner.html", "guide": "well_build_guide.html", "viewer": "well_light_viewer.html"}
PRINTED = {"can": can, "bezel": bezel, "yoke": yoke, "cradle": _cradle}


def printed_count():
    return {k: 1 for k in PRINTED}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = well_plan()
    g = glass_check()
    total_g = sum(grams(f()) for f in PRINTED.values())
    return [
        ("Lamp", f"A 12 V MR16 LED, {LAMP_W:g} W, ≈{LAMP_LM:.0f} lm, {BEAM:g}° · tilts up to {MAX_TILT:g}° · set at {TILT:g}°"),
        ("The tree", f"{DIST / 1000:.2f} m away · the beam covers {pl['cover'] * 100:.0f} % of the canopy · ≈{pl['lux']:.0f} "
                     f"lux under it at {BRIGHT * 100:.0f} %"),
        ("Top", f"{2 * GLASS_R:.0f} × {GLASS_T:.0f} mm toughened glass on a {ORING_ID:.0f} × {ORING_CS:g} O-ring · a heel: "
                f"≈{g['stress']:.0f} MPa of {g['allow']:.0f} · {BEZ_TOP:.0f} mm proud"),
        ("Can", f"{2 * FL_RO:.0f} mm across the bezel, {BEZ_TOP - CAN_BOT:.0f} mm deep · on {-(GRAVEL_Z - CAN_BOT):.0f} mm of "
                "gravel · the cable through a gland in the floor"),
        ("Power", f"{pl['w_full']:.1f} W at full · {pl['v_lamp']:.1f} V at the lamp over {LEAD_M:g} m of {LEAD_AWG} AWG · "
                  f"≈{pl['t_full']:.0f} °C on the lamp's back at full (a guess)"),
        ("Control", "V2 board, MR16 build, in the can · Q1 dims the lamp on D2 · the NTC on D1 · ESPHome over Thread · dusk "
                    "to a set time on its own clock"),
        ("Print", f"≈{total_g:.0f} g ASA solid · no supports"),
    ]


def write_viewer(parts, path):
    pl = well_plan()
    hz = (CANOPY_T - CANOPY_B) / 2
    model = {
        "tilt": TILT, "max_tilt": MAX_TILT, "pivot_z": PIVOT_Z, "lamp_top": LAMP_TOP, "beam": BEAM, "lumens": LAMP_LM,
        "lamp_w": LAMP_W, "bright": BRIGHT, "cd": round(pl["cd"], 1), "dist": DIST, "canopy": [CANOPY_B, CANOPY_T, CANOPY_R],
        "trunk_r": TRUNK_R, "canopy_c": [0, DIST, CANOPY_B + hz],
        "views": {"garden": [[-7500, -8200, 3200], [0, DIST, 2600]],
                  "well": [[-260, -300, 320], [0, 0, -20]],
                  "section": [[-520, 120, 40], [0, 0, -90]],
                  "lamp": [[-170, -40, 10], [0, 0, -50]],
                  "tree": [[-1800, -1900, 400], [0, DIST, 2600]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(grams(parts[key]), 1) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "tilts")}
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
          "pcb_black": "#1d1f1e", "module": "#2d4a6b", "brass": "#c9a24a", "nylon": "#202020", "antenna": "#c58a2b",
          "desiccant": "#f1f1ec", "lawn": "#6f8f4e", "gravel": "#a59d90", "bark": "#6b5440", "foliage": "#4f7341"}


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

    scene = [(parts[k], m, 1) for k, m in (("lawn", "lawn"), ("trunk", "bark"), ("canopy", "foliage"), ("bezel", "printed"),
                                           ("glass", "glass"), ("bezel_screws", "steel"))]
    shot("garden", scene, [(-4200, -7600, 1500), (0, 300, 2300), (0, 0, 1)], size=(1300, 1000))
    top = [(parts[k], m, 1) for k, m in (("lawn", "lawn"), ("bezel", "printed"), ("bezel_screws", "steel"),
                                         ("lamp", "lamp"), ("lamp_face", "led"), ("cradle", "printed"), ("yoke", "printed"))]
    top.append((parts["glass"], "glass", 0.35))
    shot("top", top, [(-260, -300, 320), (0, 0, -20), (0, 0, 1)], size=(1100, 900))
    cut = box(-1500, -1300, -400, 0, 1300, 100)
    keys = [p["key"] for p in PARTS if p["kind"] != "context" and p["key"] not in ("cable",)]
    sec = [(parts[k] - cut, next(p["mat"] for p in PARTS if p["key"] == k), 1) for k in keys]
    sec += [(parts["gravel"] - cut, "gravel", 1), (parts["lawn"] - cut, "lawn", 1), (parts["cable"], "cable_feed", 1)]
    shot("section", sec, [(-560, 180, 40), (0, 0, -110), (0, 0, 1)], size=(1100, 1300))
    exploded = []
    for k in ("bezel", "bezel_screws", "gasket", "glass", "oring", "cradle", "lamp", "lamp_face", "socket", "clip", "yoke",
              "yoke_screws", "board", "board_parts", "xiao", "can", "gland"):
        p = next(p for p in PARTS if p["key"] == k)
        m = parts[k]
        dz = {"bezel": 205, "bezel_screws": 225, "gasket": 185, "glass": 170, "oring": 150, "cradle": 110, "lamp": 110,
              "lamp_face": 110, "socket": 110, "clip": 110, "yoke": 55, "yoke_screws": 55, "board": 0,
              "board_parts": 0, "xiao": 0, "can": 0, "gland": -30}[k]
        exploded.append((m.translate((0, 0, dz)), p["mat"], 1))
    shot("parts", exploded, [(650, -560, 330), (0, 0, 20), (0, 0, 1)], size=(1100, 1300))
    inside = [(can() - cut, "printed", 1), (board(), "pcb", 1), (board_parts(), "module", 1), (board_xiao(), "pcb_black", 1),
              (board_screws(), "steel", 1), (desiccant(), "desiccant", 1), (gland(), "nylon", 1), (m3_inserts(), "brass", 1)]
    shot("board", inside, [(0, -60, 260), (0, 0, -150), (0, 1, 0)], size=(1000, 1000))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def face_down(m):
    return flat(m.rotate((180, 0, 0)))


def fit_ring():
    """A short slice of the can's top: the flange, its groove and inserts, to try the glass, the O-ring and the bezel
    before printing the whole can."""
    return can() ^ cyl(FL_RO + 1, SEAT_Z - FL_T - (FL_RO - CAN_RO) - 2.0, SEAT_Z + 1)


def fit_plates():
    """PLA, before the set, two plates: the flange ring and the cradle, then the bezel and the yoke. Together they try
    the glass, the O-ring and the screws' stop, the lamp in the cradle, and the pins in the arms."""
    return [("1 Fit check - flange ring and cradle", [("Flange ring", flat(fit_ring())), ("Cradle", face_down(_cradle()))]),
            ("2 Fit check - bezel and yoke", [("Bezel", face_down(bezel())), ("Yoke", flat(yoke()))])]


CAN_PRINT = {"wall_loops": "4", "top_shell_layers": "6", "bottom_shell_layers": "6"}   # the can is the seal


def asa_plates():
    return [("1 Well light - can", [("Can", flat(can()), CAN_PRINT)]),
            ("2 Well light - bezel, cradle and yoke", [("Bezel", face_down(bezel())), ("Cradle", face_down(_cradle())),
                                                       ("Yoke", flat(yoke()))])]


# ================================================================= planner
LAMPS = [
    {"key": "w5_36", "label": "5 W, 36°, 450 lm", "w": 5.0, "lm": 450.0, "beam": 36.0},
    {"key": "w5_24", "label": "5 W, 24°, 400 lm", "w": 5.0, "lm": 400.0, "beam": 24.0},
    {"key": "w7_36", "label": "7 W, 36°, 600 lm", "w": 7.0, "lm": 600.0, "beam": 36.0},
    {"key": "w7_60", "label": "7 W, 60°, 620 lm", "w": 7.0, "lm": 620.0, "beam": 60.0},
    {"key": "w3_15", "label": "3 W, 15°, 250 lm", "w": 3.0, "lm": 250.0, "beam": 15.0},
    {"key": "custom", "label": "Yours", "w": 5.0, "lm": 450.0, "beam": 36.0},
]


def write_planner(path):
    pl = well_plan()
    plan = {"supply_v": SUPPLY_V, "bridge_v": BRIDGE_V, "board_w": BOARD_W, "f1_hold_a": F1_HOLD_A, "lamp_min_v": LAMP_MIN_V,
            "awg": AWG_OHM_M, "cd_factor": CD_FACTOR, "hot_c": HOT_C, "cut_c": CUT_C, "hot_floor": HOT_FLOOR, "off_c": OFF_C,
            "max_tilt": MAX_TILT, "lamps": LAMPS, "pins": PINS,
            "defaults": {"dist": DIST / 1000, "hb": CANOPY_B / 1000, "ht": CANOPY_T / 1000, "rc": CANOPY_R / 1000,
                         "rt": TRUNK_R / 1000, "tilt": TILT, "lamp": LAMPS[0]["key"], "beam": BEAM, "lm": LAMP_LM,
                         "lamp_w": LAMP_W, "lead": LEAD_M, "awg": LEAD_AWG, "ambient": AMBIENT, "rth": RTH,
                         "bright": BRIGHT},
            "check": {"cover": round(pl["cover"], 4), "lux": round(pl["lux"], 3)}}
    tpl = open(os.path.join(HERE, "aim_planner_template.html")).read()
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


BOM_SECTIONS = (("top", "The top"), ("lamp", "The lamp"), ("control", "The board"), ("ground", "In the ground"))


def write_bom():
    rows = bom_rows()
    n = printed_count()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Well light: bill of materials", "",
          "Generated by `well_light.py` from `bom.csv` and the model, for one well light.",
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
    pl = well_plan()
    g = glass_check()
    print(f"  tree {DIST / 1000:.2f} m away; tilt {TILT:g}° (best {pl['best']:.1f}°); the beam halfway up the canopy "
          f"from {pl['y_lo']:.2f} to {pl['y_hi']:.2f} m, {pl['across']:.2f} m across; covers {pl['cover'] * 100:.0f} %, "
          f"{pl['in_canopy'] * 100:.0f} % of it in the canopy; ≈{pl['cd']:.0f} cd, {pl['lux']:.0f} lux under the canopy, "
          f"{pl['lux_top']:.1f} at the top; the trunk lit from {pl['trunk_from']:.2f} m", file=sys.stderr)
    print(f"  {pl['amps']:.2f} A, {pl['v_lamp']:.2f} V at the lamp; {pl['t_full']:.0f} °C at full, cap {pl['cap_full']:.2f}; "
          f"the evening settles at {pl['b_eff'] * 100:.0f} % and {pl['temp']:.0f} °C; glass {g['stress']:.1f} MPa over "
          f"{g['span']:.0f} mm", file=sys.stderr)


if __name__ == "__main__":
    summary()
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "well_light_viewer.html"))
    write_planner(os.path.join(OUT, "aim_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "well_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "well_light_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    sys.path.insert(0, HERE)            # this folder's build_guide
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "well_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "well_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
