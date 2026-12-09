"""
Wall wash - concept model.

A wide, shallow light on a bracket high on a house wall, hung out from it and tipped back, so it washes the wall
below with a soft fan of light that shows the brick or render's texture. The head is Spotlight V2's front end on a new,
shallow body: V2's seat plate, glass, O-ring, gasket, bezel and screws, its aluminium cup and its five WS2812B rings,
all as V2 has them, on a body 56 mm deep where V2's is 114. It's shallow because the control board isn't in it: the
board is in the eave lights' controller box lower on the wall, in its rings build (JP1 at 5 V), and a short 3-core
cable carries the rings' 5 V, ground and data up to the head.

The bracket is the tree downlight's, with a wall plate where the saddle was: a plate on four screws, an arm 200 mm out
with a gusset under it, and V1's fork upside down at its end. The head hangs from the fork on V2's toothed tab and
tips toward the wall a tooth (15 deg) at a time.

Printed (ASA; PLA first to check the fits):
  body       - the shallow hex shell: V2's bore, flange, gasket groove and inserts at the front; four posts inside for
               the cup; the gland and the vent in the back; V2's tilt tab on the bottom flat. Prints back face down.
  bracket    - the wall plate, the arm, the gusset and V1's fork. Prints arm-top down.
  seat plate, bezel, collar - V2's, as they are.
  knob       - V1's tilt knob.
Bought or made: V2's glass, O-ring, gasket cord, screws and inserts, the aluminium cup (V2's, made the same way), the
rings, a gland and a vent, the eave lights' box with the V2 board, 3-core cable, wall plugs and screws. See bom.csv.

Parametric: where it goes.
    ../../.venv/bin/python wall_wash.py                            # the pivot 2.4 m up, the arm 200 mm
    ../../.venv/bin/python wall_wash.py --height 3000 --arm 160
    ../../.venv/bin/python wall_wash.py --tilt -120                # tipped 30 deg toward the wall
    ../../.venv/bin/python wall_wash.py --quick                    # checks only

Frames: "head": V2's own (the axis +Z, the back at z = 0), with this body's depths. "mount": V1's stake frame, as the
tree downlight's: the tilt axis is X through the pivot at the origin, Z up; the arm runs to -Y, toward the wall; the
head hangs on the +Y side. "world": Z up, the ground at z = 0, the wall's face on y = 0 with +Y out from it; the pivot
is MOUNT_H up, on x = 0. "box": the eave lights' box frame (its back on the wall at z = 0, +Y up, +Z out).

Run:   ../../.venv/bin/python wall_wash.py  ->  out/wall_wash_viewer.html, out/wash_planner.html,
       out/wall_wash_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
EAVE_DIR = os.path.normpath(os.path.join(HERE, "..", "eave-lights"))
sys.path[:0] = [V1_DIR, V2_DIR, EAVE_DIR]
import spotlight as v1  # noqa: E402  the fork, knob and bolt, the gland, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the head's front, its cup and rings
import eave_lights as eave  # noqa: E402  the controller box
from spotlight import box, wire  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= where it goes
MOUNT_H = _arg("--height", 2400.0)   # the pivot, above the ground
TILT = _arg("--tilt", -105.0)        # V2's tilt: -90 points straight down, -105 is 15 deg toward the wall
DETENT = 360.0 / v1.CROWN_N          # the fork's teeth: 15 deg steps
ARM_L = _arg("--arm", 200.0)         # the pivot to the wall plate's front face

# ================================================================= the head (head frame): V2's front on a shallow body
BACK_T = v2.BACK_T                   # 4: the back wall
PLATE_Z = BACK_T + v2.FLAP_L + 2.0   # 34: the cup plate's front face; its flaps fold back to 2 mm off the back wall
DZ = PLATE_Z - v2.PLATE_Z            # V2's front parts move back this far: -64
FRONT_Z = v2.FRONT_Z + DZ            # 49.9: the flange's face, the gasket
FLANGE_Z0 = FRONT_Z - v2.FLANGE_T
CHAMFER_Z0 = FLANGE_Z0 - v2.FLANGE_OUT
BEZ_Z1 = v2.BEZ_Z1 + DZ              # 62.2: the bezel's front face
SEAT_Z = v2.SEAT_Z + DZ
PIV_Y = v2.PIV_Y                     # -56: as V2, so V1's knob clears the bottom flat
PIV_Z = 16.0                         # the pivot along the axis: far enough back that the fork's cheeks clear the flange
POST_R = 4.0                         # the cup's four posts, at V2's rod positions
POST_SCREW_L = 6.0                   # M3 x 6 through the cup into an insert in each post
FIN_X = v2.FIN_X
CUP_SCREWS_Z = PLATE_Z               # the screws' heads sit on the cup plate, where V2's rod nuts sat

# ================================================================= the bracket (mount frame), the tree downlight's arm
XO = v1.GAP_HALF + v1.CHEEK_T        # 11.6: the fork's cheeks' outer faces
FORK_Y = 11.0
FORK_TOP = 44.0
ARM_W = 2 * XO
ARM_Z0, ARM_Z1 = FORK_TOP, FORK_TOP + 20.0
PLATE_W, PLATE_H, PLATE_T = 80.0, 160.0, 10.0      # the wall plate: across, down from the arm's top, thick
WSCREW_D, WSCREW_HEAD = 5.0, 10.0                  # No. 10 (5 mm) countersunk screws into wall plugs
WSCREWS = [(x, z) for z in (ARM_Z1 - 20.0, ARM_Z1 - PLATE_H + 20.0) for x in (-26.0, 26.0)]
SCREW_DZ = WSCREWS[0][1] - WSCREWS[2][1]           # the top pair over the bottom pair: 120
GUSSET_L, GUSSET_T = 110.0, 10.0
TIE_SLOTS_Y = (-60.0, -140.0)
CORNER_R = 6.0

# ================================================================= the wall, and the box on it (world)
WALL_W, WALL_H = 6400.0, 3300.0      # the house wall in the scene; the soffit's underside
WALL_T = 300.0
BOX_X, BOX_DZ = -420.0, 900.0              # the eave lights' box: its centre on the wall, across and under the pivot
BOX_Z = MOUNT_H - BOX_DZ
BOX_TO_WORLD_ROT = eave.BOX_TO_WORLD_ROT    # (x, y, z) -> (-x, z, y)
ENTRY = {"head": 2, "run": 5}               # which of the box floor's entries each cable takes
CABLE_D = 5.0


# ================================================================= helpers
def rrect(w, h, r):
    from manifold3d import JoinType
    return CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if ms else Manifold()


def compose(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.compose(ms) if ms else Manifold()


def yz_prism(cs, x0, x1):
    return cs.extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))


def xz_prism(cs, y0, y1):
    return cs.extrude(y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))


def poly(pts):
    pts = [(float(a), float(b)) for a, b in pts]
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return CrossSection([pts if area > 0 else pts[::-1]])


def front(m):
    """One of V2's front parts, moved back onto the shallow body."""
    return m.translate((0, 0, DZ))


# ================================================================= the head
def fins():
    """V2's axial ribs, along the shallow wall: four a flat, two on the bottom one, where the tab and the fork are."""
    y = v2.BORE_AF / 2 + v2.WALL
    z0 = BACK_T + 2.0
    cs = poly([(y - 0.5, z0), (y, z0), (y + v2.FIN_H, z0 + v2.FIN_H), (y + v2.FIN_H, CHAMFER_Z0 + v2.FIN_H),
               (y - 0.5, CHAMFER_Z0 + v2.FIN_H)])
    rib = cs.extrude(v2.FIN_T).translate((0, 0, -v2.FIN_T / 2)).transform(v1.CYCLE)
    return [rib.translate((x, 0, 0)).rotate((0, 0, a)) for a in range(0, 360, 60) for x in FIN_X
            if not (a == 180 and abs(x) < 10)]      # the bottom flat's middle two would meet the fork's cheeks


def body():
    """The shallow shell, V2's from the flange forward. Prints back face down."""
    shell = Manifold.batch_hull([v2.prism(v2.bore_off(v2.WALL - v1.FOOT_C), 0, 0.01),
                                 v2.prism(v2.OUTER, v1.FOOT_C, CHAMFER_Z0)])
    flange = Manifold.batch_hull([v2.prism(v2.OUTER, CHAMFER_Z0, CHAMFER_Z0 + 0.01), v2.prism(v2.FLANGE, FLANGE_Z0, FRONT_Z)])
    yo = -(v2.BORE_AF / 2 + v2.WALL)
    tab = v1.tilt_tab(PIV_Y, PIV_Z, yo - 5, yo + 2, 0.0, PIV_Z + 18)
    posts = [cyl(POST_R, BACK_T - 0.01, PLATE_Z - v2.CUP_T, x, y, 32) for x, y in v2.RODS]
    solid = Manifold.batch_boolean([shell, flange, tab] + fins() + posts, OpType.Add)

    cavity = v2.prism(v2.BORE, BACK_T, FRONT_Z + 1) - union(
        [cyl(POST_R, BACK_T - 1, PLATE_Z - v2.CUP_T, x, y, 32) for x, y in v2.RODS])
    gx, gy = v2.GLAND_XY
    spot = cyl(v1.GLAND_SPOT_R, v1.GLAND_WALL, BACK_T + 0.01, gx, gy, 96)
    vent = (cyl(v2.VENT_HOLE_D / 2, -1, BACK_T + 1, seg=64)
            + v1.foot_chamfer(v2.VENT_HOLE_D / 2, 0.0, inner=True)).translate((*v2.VENT_XY, 0))
    groove = v2.prism(v2.bore_off(v2.GASKET_OFF + v2.GROOVE_W / 2) - v2.bore_off(v2.GASKET_OFF - v2.GROOVE_W / 2),
                      FRONT_Z - v2.GROOVE_D, FRONT_Z + 1)
    inserts = [cyl(v2.INSERT_D / 2, FRONT_Z - v2.INSERT_DEPTH, FRONT_Z + 1, x, y, 32) for x, y in v2.corners(v2.INSERT_R)]
    post_inserts = [cyl(v2.INSERT_D / 2, PLATE_Z - v2.CUP_T - 7.0, PLATE_Z, x, y, 32) for x, y in v2.RODS]
    return Manifold.batch_boolean([solid, cavity, spot, vent, groove, v1.gland_hole(gx, gy), v1.pivot_hole(PIV_Y, PIV_Z)]
                                  + inserts + post_inserts, OpType.Subtract)


def seat_plate():
    return front(v2.seat_plate())


def bezel():
    return front(v2.bezel())


def collar():
    return front(v2.collar())


def lens():
    return front(v2.lens())


def oring():
    return front(v2.oring())


def gasket():
    return front(v2.gasket())


def bezel_screws():
    return front(v2.screws())


def flange_inserts():
    return front(v2.inserts())


def post_inserts():
    z1 = PLATE_Z - v2.CUP_T - 0.3
    return union([cyl(v2.INSERT_D / 2 - 0.01, z1 - v2.INSERT_L, z1, x, y, 32) - cyl(1.51, z1 - 7, z1 + 1, x, y, 16)
                  for x, y in v2.RODS])


def cup_screws():
    """M3 x 6 pan heads through the cup's rod holes into the posts' inserts, with a washer under each."""
    out = []
    for x, y in v2.RODS:
        out += [cyl(3.5, PLATE_Z, PLATE_Z + 0.5, x, y, 24), cyl(2.75, PLATE_Z + 0.5, PLATE_Z + 2.4, x, y, 24),
                cyl(1.5, PLATE_Z + 2.4 - POST_SCREW_L, PLATE_Z, x, y, 16)]
    return union(out)


def cup():
    return front(v2.cup("rings"))


def ring_pcbs():
    return front(v2.ring_pcbs())


def ring_leds():
    return front(v2.ring_leds())


def ring_emitters():
    return front(v2.ring_emitters())


def gland():
    return v2.gland()


def vent():
    return v2.vent()


def head_harness():
    """The 3-core cable from the gland's locknut, in under the cup and up into each ring's hole."""
    gx, gy = v2.GLAND_XY
    z = PLATE_Z - v2.CUP_T - 3.0
    holes = [(0.0, 0.0)] + [v2.polar((ri + ro) / 2, v2.RING_HOLE_A) for _, ri, ro in v2.RINGS[1:]]
    z0 = v1.GLAND_WALL + v1.GLAND_NUT_T + 0.6
    run = wire([(gx, gy, z0), (gx, gy, z - 8.0), (gx + 8, gy + 10, z), holes[-1][:2] + (z,), (0.0, 0.0, z)], 1.2, 10)
    stubs = [wire([(x, y, z), (x, y, PLATE_Z - 1.1)], 1.0, 8) for x, y in holes]
    jacket = cyl(CABLE_D / 2, -12.0, z0, gx, gy, 24)
    return union([run, jacket] + stubs)


def sachet():
    """A 5 g silica gel pack, taped to the back wall between the gland and the vent."""
    return box(12, -8, BACK_T, 30, 8, BACK_T + 6)


# ================================================================= the bracket
def fork():
    """V1's stake's fork and its block, cut off the spike and turned upside down, as the tree downlight's."""
    f = v1.stake() ^ box(-40, -30, -44.0, 40, 30, 20)
    return f.rotate((180, 0, 0))


def plate_y():
    """The wall plate's front face (the arm's root) and its back face, on the wall."""
    return -ARM_L, -ARM_L - PLATE_T


def wall_plate():
    yf, yb = plate_y()
    m = xz_prism(rrect(PLATE_W, PLATE_H, CORNER_R).translate((0, ARM_Z1 - PLATE_H / 2)), yb, yf)
    holes = []
    for x, z in WSCREWS:
        sh = Manifold.cylinder(PLATE_T + 2, WSCREW_D / 2 + 0.3, circular_segments=32)
        cs = Manifold.cylinder(WSCREW_HEAD / 2 - WSCREW_D / 2 - 0.3 + 0.01, WSCREW_D / 2 + 0.3, WSCREW_HEAD / 2 + 0.3,
                               circular_segments=32)
        hole = sh.translate((0, 0, -1)) + cs.translate((0, 0, PLATE_T - (WSCREW_HEAD / 2 - WSCREW_D / 2 - 0.3)))
        holes.append(hole.rotate((-90, 0, 0)).translate((x, yb, z)))
    return m - union(holes)


def arm():
    yf, _ = plate_y()
    a = box(-ARM_W / 2, yf - 0.5, ARM_Z0, ARM_W / 2, FORK_Y, ARM_Z1)
    gus = poly([(yf - 0.5, ARM_Z0 + 0.5), (yf + GUSSET_L, ARM_Z0 + 0.5), (yf - 0.5, ARM_Z1 - PLATE_H + 12.0)])
    g = yz_prism(gus, -GUSSET_T / 2, GUSSET_T / 2)
    hole = Manifold.cylinder(2 * GUSSET_T, 16.0, circular_segments=48).rotate((0, 90, 0)) \
        .translate((-GUSSET_T, yf + 30.0, ARM_Z0 - 32.0))
    ties = [box(-ARM_W, y - 1.5, ARM_Z1 - 8.0, ARM_W, y + 1.5, ARM_Z1 - 3.5) for y in TIE_SLOTS_Y]
    return (a + g) - hole - union(ties)


def bracket():
    pivot = Manifold.cylinder(60, v1.BOLT_HOLE_D / 2, circular_segments=48, center=True).rotate((0, 90, 0))
    return union([fork(), arm(), wall_plate()]) - pivot


def wall_screws():
    _, yb = plate_y()
    out = []
    for x, z in WSCREWS:
        head = Manifold.cylinder(WSCREW_HEAD / 2 - WSCREW_D / 2, WSCREW_D / 2, WSCREW_HEAD / 2, circular_segments=24)
        shank = Manifold.cylinder(50.0, WSCREW_D / 2 - 0.2, circular_segments=16).translate((0, 0, -50.0 + 0.01))
        s = (shank + head).translate((0, 0, PLATE_T - (WSCREW_HEAD / 2 - WSCREW_D / 2)))
        out.append(s.rotate((-90, 0, 0)).translate((x, yb, z)))
    return union(out)


def wire_ties():
    out = []
    for y in TIE_SLOTS_Y:
        outer = box(-ARM_W / 2 - 1.2, y - 1.2, ARM_Z1 - 7.4, ARM_W / 2 + 1.2, y + 1.2, ARM_Z1 + 8.6)
        inner = box(-ARM_W / 2, y - 2, ARM_Z1 - 4.1, ARM_W / 2, y + 2, ARM_Z1 + 7.4)
        out.append(outer - inner)
    return compose(out)


# ================================================================= frames
def mount_to_world(m):
    return m.translate((0, ARM_L + PLATE_T, MOUNT_H))


def mount_pt(p, height=MOUNT_H, arm_l=ARM_L):
    return (p[0], p[1] + arm_l + PLATE_T, p[2] + height)


HEAD_TO_MOUNT = [[-1, 0, 0, 0], [0, 0, 1, -PIV_Z], [0, 1, 0, -PIV_Y]]


def head_to_mount(m, tilt=None):
    return m.transform(np.array(HEAD_TO_MOUNT, dtype=float)).rotate((TILT if tilt is None else tilt, 0, 0))


def head_pt(p, tilt=None):
    """A head-frame point in the mount frame."""
    t = math.radians(TILT if tilt is None else tilt)
    x, y, z = p
    X, Y, Z = -x, z - PIV_Z, y - PIV_Y
    return (X, Y * math.cos(t) - Z * math.sin(t), Y * math.sin(t) + Z * math.cos(t))


def head_dir(d, tilt=None):
    t = math.radians(TILT if tilt is None else tilt)
    x, y, z = d
    X, Y, Z = -x, z, y
    return (X, Y * math.cos(t) - Z * math.sin(t), Y * math.sin(t) + Z * math.cos(t))


def box_to_world(m):
    return m.rotate(BOX_TO_WORLD_ROT).translate((BOX_X, 0, BOX_Z))


def box_pt(p):
    x, y, z = p
    return (BOX_X - x, z, BOX_Z + y)


# ================================================================= the light (the planner's sums, in Python)
LED_W_CAP = 6.0         # the rings' power cap (packages/wash.yaml's max_watts): 1.2 A at 5 V, the board's regulator
RING_V = 5.0
LM_PER_W = 25.0         # WS2812B rings mixed to a warm white: a fair figure for RGB white. Check yours
GLASS_T = 0.85          # V2's frosted glass lets this much through
BRIGHT = 0.8            # the evening brightness
STEP = 0.1              # m: the wall's and the ground's grids
GRID_X = 3.0            # m either side of the light
GROUND_Y = 4.0          # m out from the wall
WASH_LUX = 5.0          # the lit patch on the wall: where it gets this much
LOW_Z = 0.5             # m: the wall's foot, where a wash usually gives out
CABLE_AWG = 20
OHM_M = {18: 0.0210, 20: 0.0333, 22: 0.0530}    # ohms a metre, one conductor
DROP_MAX = 0.25         # V: the rings' 5 V can lose this much in the cable before the whites go pink
HAND_N = 100.0          # someone pulling down on the head, N: a ladder's lean, a child's swing
PULL_N = 400.0          # a No. 10 screw's hold in a plug in brick or block, N; a quarter of that in render on foam
LOOP_M = 0.6            # m of cable in the drip loops and into the box


def light_origin(height=MOUNT_H, tilt=TILT, arm_l=ARM_L):
    """The bezel's aperture's centre in the world, in mm, and the light's axis there."""
    p = head_pt((0.0, 0.0, BEZ_Z1), tilt)
    return mount_pt(p, height, arm_l), head_dir((0, 0, 1), tilt)


def wall_lux(px, pz, o, ax, i0):
    """Lux on the wall at (px, pz), m, from a Lambertian source at o (mm) on axis ax, peak i0 cd."""
    vx, vy, vz = px - o[0] / 1000, -o[1] / 1000, pz - o[2] / 1000
    d = math.sqrt(vx * vx + vy * vy + vz * vz)
    c = (vx * ax[0] + vy * ax[1] + vz * ax[2]) / d
    if c <= 0:
        return 0.0
    return i0 * c * (o[1] / 1000 / d) / (d * d)


def ground_lux(px, py, o, ax, i0):
    vx, vy, vz = px - o[0] / 1000, py - o[1] / 1000, -o[2] / 1000
    d = math.sqrt(vx * vx + vy * vy + vz * vz)
    c = (vx * ax[0] + vy * ax[1] + vz * ax[2]) / d
    if c <= 0:
        return 0.0
    return i0 * c * (o[2] / 1000 / d) / (d * d)


def cable_len(height=MOUNT_H, arm_l=ARM_L):
    """m of 3-core from the head's gland to the box: along the arm, down the wall, and the loops."""
    return (arm_l + 150.0 + abs(BOX_X) + BOX_DZ) / 1000 + LOOP_M


def wash_plan(height=MOUNT_H, tilt=TILT, arm_l=ARM_L, bright=BRIGHT, lm_per_w=LM_PER_W, wall_h=WALL_H,
              cable_m=None, awg=CABLE_AWG, hand_n=HAND_N, pull_n=PULL_N):
    o, ax = light_origin(height, tilt, arm_l)
    lumens = LED_W_CAP * bright * lm_per_w * GLASS_T
    i0 = lumens / math.pi
    nx = int(round(2 * GRID_X / STEP)) + 1
    nz = int(round(wall_h / 1000 / STEP)) + 1
    e_max, z_peak, area, flux_wall = 0.0, 0.0, 0.0, 0.0
    z_lo, z_hi = None, None
    for j in range(nz):
        pz = j * STEP
        for i in range(nx):
            px = -GRID_X + i * STEP
            e = wall_lux(px, pz, o, ax, i0)
            flux_wall += e * STEP * STEP
            if e > e_max:
                e_max, z_peak = e, pz
            if e >= WASH_LUX:
                area += STEP * STEP
                if abs(px) < STEP / 2:
                    z_lo = pz if z_lo is None else min(z_lo, pz)
                    z_hi = pz if z_hi is None else max(z_hi, pz)
    width = 0.0                                          # the patch's width at the peak's height
    for i in range(nx):
        px = -GRID_X + i * STEP
        if wall_lux(px, z_peak, o, ax, i0) >= WASH_LUX:
            width += STEP
    ny = int(round(GROUND_Y / STEP)) + 1
    g_max, flux_ground = 0.0, 0.0
    for j in range(ny):
        py = j * STEP
        for i in range(nx):
            px = -GRID_X + i * STEP
            e = ground_lux(px, py, o, ax, i0)
            flux_ground += e * STEP * STEP
            g_max = max(g_max, e)
    e_low = wall_lux(0.0, LOW_Z, o, ax, i0)
    # the cable: the rings' 5 V comes up it from the box
    L = cable_len(height, arm_l) if cable_m is None else cable_m
    amps = LED_W_CAP * bright / RING_V
    drop = 2 * L * OHM_M[awg] * amps
    # the bracket: the head and bracket's weight and a pull on the head, as a moment the top screws hold
    w_n = (HEAD_G + BRACKET_G) / 1000 * 9.81
    cg = head_pt((0.0, 0.0, HEAD_CG_Z), tilt)
    lever = (cg[1] + arm_l + PLATE_T) / 1000
    moment = (w_n + hand_n) * lever
    per_screw = moment / (SCREW_DZ / 1000) / 2
    return {"origin": [o[0], o[1], o[2]], "axis": [ax[0], ax[1], ax[2]], "lumens": lumens, "i0": i0,
            "e_max": e_max, "z_peak": z_peak, "area": area, "z_lo": z_lo, "z_hi": z_hi, "width": width,
            "e_low": e_low, "wall_share": flux_wall / lumens, "ground_share": flux_ground / lumens, "g_max": g_max,
            "cable_m": L, "amps": amps, "drop": drop, "v_rings": RING_V - drop, "drop_ok": drop <= DROP_MAX,
            "weight_n": w_n, "lever_m": lever, "moment": moment, "per_screw": per_screw, "margin": pull_n / per_screw}


# ================================================================= weights
def _head_grams():
    """The head, from its parts' volumes: ASA, glass, aluminium, the rings, the steel; and the gland, vent and wires."""
    asa = sum(f().volume() for f in (body, seat_plate, bezel, collar)) / 1000 * v1.ASA_DENSITY
    return (asa + lens().volume() / 1000 * 2.5 + cup().volume() / 1000 * 2.7 + ring_pcbs().volume() / 1000 * 1.85
            + (bezel_screws().volume() + cup_screws().volume()) / 1000 * 7.9
            + (flange_inserts().volume() + post_inserts().volume()) / 1000 * 8.4 + 30.0)


HEAD_G = round(_head_grams())
HEAD_CG_Z = 36.0                # the head's balance point along its axis: the glass and cup pull it forward
BRACKET_G = round(bracket().volume() / 1000 * v1.ASA_DENSITY * 0.7 + 25)   # printed at 40 %, plus the knob and bolt


# ================================================================= the house (world)
def wall():
    return box(-WALL_W / 2, -WALL_T, 0, WALL_W / 2, 0, WALL_H)


def courses():
    """Mortar lines: a shallow groove every 75 mm, so the wash shows texture."""
    out = []
    for k in range(1, int(WALL_H // 75)):
        z = k * 75.0
        out.append(box(-WALL_W / 2, -0.01, z - 5, WALL_W / 2, 1.2, z - 4))
    for k in range(int(WALL_H // 75)):
        z0 = k * 75.0
        off = 0.0 if k % 2 else 107.5
        for i in range(int(WALL_W // 215) + 1):
            x = -WALL_W / 2 + off + i * 215.0
            if -WALL_W / 2 < x < WALL_W / 2:
                out.append(box(x - 0.5, -0.01, z0 + 0.5, x + 0.5, 1.2, z0 + 70))
    return compose(out)


def soffit():
    return box(-WALL_W / 2 - 300, -WALL_T, WALL_H, WALL_W / 2 + 300, 450, WALL_H + 180)


def ground():
    return box(-WALL_W / 2 - 1500, -WALL_T, -40, WALL_W / 2 + 1500, 6000, 0)


def bed():
    """A gravel strip along the wall's foot, and a few low shrubs in it."""
    strip = box(-WALL_W / 2, 0, 0, WALL_W / 2, 600, 30)
    shrubs = [Manifold.sphere(r, 16).scale((1, 0.8, 0.75)).translate((x, 320, r * 0.55))
              for x, r in ((-2100, 330), (-1300, 260), (1150, 300), (2200, 360))]
    return strip, compose(shrubs)


def head_cable():
    """From the head's gland in a drip loop, along the arm's top, down the wall beside the plate, under the box and up
    into its floor gland."""
    g = head_pt((v2.GLAND_XY[0], v2.GLAND_XY[1], -15.0))
    yf, _ = plate_y()
    pts_m = [g, (g[0], g[1], g[2] + 20), (g[0], g[1] + 20, g[2] - 55), (g[0], FORK_Y + 30, g[2] - 55),
             (0.0, FORK_Y + 18, ARM_Z1 + 4), (0.0, yf + 6, ARM_Z1 + 4), (-PLATE_W / 2 - 8, yf - PLATE_T + 4, ARM_Z1 - 30)]
    pts = [mount_pt(p) for p in pts_m]
    ex = eave.ENTRY_X[ENTRY["head"]]
    gland = box_pt((ex, -eave.BOX_HI / 2 - eave.BOX_WALL - 18.0, eave.ENTRY_Z))
    x_down = -PLATE_W / 2 - 8
    pts += [(x_down, CABLE_D / 2 + 1, gland[2] - 140), (gland[0], CABLE_D / 2 + 1, gland[2] - 140),
            (gland[0], gland[1], gland[2] - 60), (gland[0], gland[1], gland[2])]
    return wire(pts, CABLE_D / 2, 10)


def run_cable():
    """The 12 V run: up from the ground into the box's other floor gland."""
    ex = eave.ENTRY_X[ENTRY["run"]]
    gland = box_pt((ex, -eave.BOX_HI / 2 - eave.BOX_WALL - 18.0, eave.ENTRY_Z))
    return wire([(gland[0], gland[1], gland[2]), (gland[0], gland[1], gland[2] - 80), (gland[0], CABLE_D, gland[2] - 160),
                 (gland[0], CABLE_D, 40), (gland[0], 300, 0)], 3.5, 10)


# ================================================================= the head in the world
HEAD_PIECES = {  # the head's parts, grouped for the list
    "head_body": (body,), "head_front": (seat_plate, bezel), "head_glass": (lens,),
    "head_metal": (bezel_screws, flange_inserts, post_inserts, cup_screws), "head_seal": (oring, gasket),
    "head_back": (gland, vent, head_harness), "head_cup": (cup,), "head_collar": (collar,), "head_rings": (ring_pcbs,),
    "head_leds": (ring_emitters,),
}


def W_head(key, tilt=None):
    return lambda: mount_to_world(head_to_mount(compose([f() for f in HEAD_PIECES[key]]), tilt))


def Wm(fn):
    return lambda: mount_to_world(fn())


def B(fn):
    return lambda: box_to_world(fn())


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, swing=False):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["swing"] = swing
    return p


def build_parts():
    pl = wash_plan()
    ex_f = (0, 60, -60)          # the head's front parts come off along its axis, near enough
    strip, shrubs = bed()
    return [
        part("ground", "Ground", ground, "lawn", (0, 0, 0), "context", "The lawn."),
        part("gravel", "Gravel", lambda: strip, "gravel", (0, 0, 0), "context", "A gravel strip along the wall."),
        part("shrubs", "Shrubs", lambda: shrubs, "leaf", (0, 0, 0), "context", "Low shrubs."),
        part("wall", "House wall", wall, "brick", (0, 0, 0), "context", "Brick."),
        part("courses", "Mortar", courses, "mortar", (0, 0, 0), "context", "Mortar lines."),
        part("soffit", "Soffit", soffit, "trim", (0, 0, 0), "context", "The eaves."),

        part("bracket", "Bracket", Wm(bracket), "printed_dark", (0, 0, 0), "printed",
             f"The wall plate, an arm {ARM_L:.0f} mm out with a gusset under it, and V1's fork upside down at the end. "
             "Print it arm-top down: no supports.", "bracket"),
        part("wall_screws", "No. 10 screws × 4", Wm(wall_screws), "steel", (0, 30, 0), "bought",
             "Stainless countersunk screws, 50 mm, into wall plugs.", "bracket"),
        part("knob", "Tilt knob (V1)", Wm(v1.knob), "printed_accent", (-40, 0, 0), "printed",
             "V1's knob, captive M6 nut. Loosen, set the tilt a tooth at a time (15°), tighten.", "knob"),
        part("bolt", "M6 × 35 bolt + nut", Wm(v1.bolt), "steel", (-40, 0, 0), "bought", None, "knob"),
        part("ties", "Cable ties", Wm(wire_ties), "nylon", (0, 0, 30), "bought",
             "UV-stable ties through the arm's tunnels hold the cable on its top.", "cable"),
        part("cable", "3-core cable", head_cable, "cable", (0, 0, 0), "bought",
             f"{CABLE_AWG} AWG, from the head's gland in a drip loop, along the arm and down the wall to the box: about "
             f"{pl['cable_m']:.1f} m. It carries the rings' 5 V, ground and data.", "cable"),
        part("run", "The 12 V run", run_cable, "cable", (0, 0, 0), "context", "The yard's run, up into the box."),

        part("box", "Controller (eave lights' box)", B(lambda: union([eave.box_body(), eave.lid()])), "printed_light",
             (0, 80, 0), "printed",
             "The eave lights' box, lower on the wall: the V2 board in its rings build (JP1 at 5 V), fed from the run. "
             "Its own guide has the build.", "box"),
        part("box_glands", "Controller (eave lights' box)", B(lambda: union([eave.glands(), eave.vent()])), "nylon",
             (0, 80, 0), "bought", None, "box"),

        part("head_body", "Body", W_head("head_body"), "printed_dark", (0, 0, 0), "printed",
             f"The shallow hex shell: V2's flange and gasket groove at the front, four posts for the cup inside, the "
             f"gland and vent in the back, V2's tilt tab underneath. {BEZ_Z1:.0f} mm deep where V2 is "
             f"{v2.BEZ_Z1:.0f}. Prints back face down.", "body", swing=True),
        part("head_front", "Seat plate and bezel (V2)", W_head("head_front"), "printed_dark", ex_f, "printed",
             "V2's own: the seat plate holds the glass on its O-ring, the bezel clamps it, on six M3 screws.", "front",
             swing=True),
        part("head_seal", "O-ring and gasket (V2)", W_head("head_seal"), "rubber", ex_f, "bought",
             "V2's 2 mm cord: the glass's O-ring and the flange's gasket.", "front", swing=True),
        part("head_glass", "Frosted glass (V2)", W_head("head_glass"), "glass_frost", ex_f, "bought",
             "V2's 3.5 in (88.9 mm) tempered glass, frosted: the rings read as one soft source.", "front", glow=0.8,
             swing=True),
        part("head_metal", "Screws and inserts", W_head("head_metal"), "steel", ex_f, "bought",
             "Six M3 × 16 for the bezel (V2's), four M3 × 6 for the cup, and ten heat-set inserts.", "front", swing=True),
        part("head_collar", "Collar (V2)", W_head("head_collar"), "printed_light", (0, 40, -40), "printed",
             "V2's white sleeve between the cup and the seat plate: it walls in the light.", "cup", swing=True),
        part("head_cup", "Aluminium cup (V2)", W_head("head_cup"), "alu", (0, 30, -30), "made",
             "V2's cup, rings build: 1 mm sheet with six flaps folded back against the walls, to carry the rings' heat "
             "out. Here it screws to four posts.", "cup", swing=True),
        part("head_rings", "Rings (V2)", W_head("head_rings"), "pcb", (0, 30, -30), "bought",
             "V2's five WS2812B rings, 61 LEDs, on the cup.", "cup", swing=True),
        part("head_leds", "Rings (V2)", W_head("head_leds"), "led", (0, 30, -30), "bought", None, "cup", glow=1.0,
             swing=True),
        part("head_back", "Gland, vent and harness", W_head("head_back"), "nylon", (0, 0, 0), "bought",
             "A 1/4 in NPT gland and an M12 breather vent in the back, as V2's; the cable's cores go to the rings.",
             "back", swing=True),
    ]


PARTS = build_parts()


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def head_solid(tilt):
    """What of the head could hit the bracket or the wall: everything but the tab, which the fork holds."""
    yo = -(v2.BORE_AF / 2 + v2.WALL)
    tab_zone = box(-v1.GAP_HALF - 0.5, yo - 30, -30, v1.GAP_HALF + 0.5, yo + 2.5, PIV_Z + 30)
    b = body() - tab_zone
    return head_to_mount(union([b, seat_plate(), bezel(), gland(), vent()]), tilt)


def clear_tilts():
    """The fork's teeth where the head clears the bracket and the wall."""
    yf, yb = plate_y()
    br = bracket() - box(-XO - 1, -FORK_Y - 1, -25, XO + 1, FORK_Y + 1, FORK_TOP + 0.5)
    wall_m = box(-500, yb - 200, -800, 500, yb, 300)
    out = []
    for k in range(-9, 1):
        t = k * DETENT
        h = head_solid(t)
        if vol(br ^ h) < 0.5 and vol(wall_m ^ h) < 0.5 and vol(fork() ^ h) < 0.5:
            out.append(t)
    return out


def checks():
    bad = []
    parts = {"body": body(), "bracket": bracket()}
    for k, m in parts.items():
        if m.status().name != "NoError" or m.is_empty():
            bad.append(f"{k}: not a solid ({m.status().name})")
        if len(m.decompose()) > 1:
            bad.append(f"{k}: in {len(m.decompose())} pieces")
    tilts = clear_tilts()
    if TILT not in tilts:
        bad.append(f"tilt: the head hits the bracket or the wall at {TILT:g}°; it clears at "
                   f"{', '.join(f'{t:g}' for t in tilts)}°")
    if abs(TILT / DETENT - round(TILT / DETENT)) > 1e-6:
        bad.append(f"tilt: {TILT:g}° isn't on one of the fork's {DETENT:g}° teeth")
    # inside the head: the cup sits on its posts, clear of the back; the flaps clear the gland's and vent's nuts
    b = parts["body"]
    for name, m in (("cup", cup()), ("collar", collar()), ("seat plate", seat_plate()), ("bezel", bezel()),
                    ("rings", ring_pcbs()), ("gland", gland()), ("vent", vent()), ("harness", head_harness())):
        v = vol(b ^ m)
        if v > 1.0:
            bad.append(f"head: the {name} runs into the body ({v:.1f} mm³)")
    for name, m in (("gland", gland()), ("vent", vent()), ("sachet", sachet())):
        v = vol(cup() ^ m)
        if v > 0.5:
            bad.append(f"head: the cup's flaps run into the {name} ({v:.1f} mm³)")
    if PLATE_Z - v2.FLAP_L < BACK_T + 1.0:
        bad.append("head: the cup's flaps reach the back wall")
    # the knob and bolt clear the arm and the wall plate
    for name, m in (("knob", v1.knob()), ("bolt", v1.bolt())):
        v = vol(arm() ^ m) + vol(wall_plate() ^ m)
        if v > 0.5:
            bad.append(f"{name}: runs into the arm ({v:.1f} mm³)")
    # the bed
    for k, m in (("bracket", bracket_print()), ("body", body_print())):
        bb = m.bounding_box()
        if max(bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]) > 250:
            bad.append(f"{k}: {bb[3] - bb[0]:.0f} × {bb[4] - bb[1]:.0f} × {bb[5] - bb[2]:.0f} mm is too big for the P2S")
    # the box is on the wall, under the light and clear of it
    bxm = box_to_world(eave.box_body())
    if vol(bxm ^ mount_to_world(bracket())) > 0.5:
        bad.append("box: it runs into the bracket")
    pl = wash_plan()
    if pl["e_max"] < 10:
        bad.append(f"light: only {pl['e_max']:.1f} lux at best on the wall")
    if not pl["drop_ok"]:
        bad.append(f"cable: {pl['drop']:.2f} V lost to the rings on {pl['cable_m']:.1f} m of {CABLE_AWG} AWG")
    if pl["margin"] < 2:
        bad.append(f"bracket: the top screws hold only {pl['margin']:.1f}× a {HAND_N:.0f} N pull on the head")
    bb = bracket_print().bounding_box()
    print(f"  head: {v2.BORE_AF + 2 * (v2.WALL + v2.FLANGE_OUT):.0f} mm across the flats, {BEZ_Z1:.0f} mm deep "
          f"(V2: {v2.BEZ_Z1:.0f}), ≈{HEAD_G} g; bracket {bb[3] - bb[0]:.0f} × {bb[4] - bb[1]:.0f} × {bb[5] - bb[2]:.0f} mm "
          f"as printed; the head clears at {', '.join(f'{t:g}' for t in tilts)}°", file=sys.stderr)
    print(f"  light: {pl['lumens']:.0f} lm from {pl['origin'][2] / 1000:.2f} m, {pl['origin'][1]:.0f} mm off the wall; "
          f"{pl['e_max']:.1f} lux at best on the wall, {pl['z_peak']:.1f} m up; over {WASH_LUX:g} lux from "
          f"{pl['z_lo']:.1f} to {pl['z_hi']:.1f} m, {pl['width']:.1f} m wide; {100 * pl['wall_share']:.0f} % of the light on the "
          f"wall, {100 * pl['ground_share']:.0f} % on the ground", file=sys.stderr)
    print(f"  cable {pl['cable_m']:.1f} m, {pl['drop']:.2f} V down; bracket {pl['moment']:.1f} N·m with a {HAND_N:.0f} N "
          f"pull, {pl['per_screw']:.0f} N a top screw ({pl['margin']:.1f}× in brick)", file=sys.stderr)
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "wash_planner.html", "guide": "wall_wash_build_guide.html", "viewer": "wall_wash_viewer.html",
         "v2": "../../spotlight-v2/out/spotlight_v2_viewer.html", "eave": "../../eave-lights/out/eave_lights_viewer.html"}
PRINTED = {"head_body": body, "bracket": bracket, "knob": v1.knob_local, "head_front": lambda: union([seat_plate(), bezel()]),
           "head_collar": collar, "box": lambda: union([eave.box_body(), eave.lid()])}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = wash_plan()
    g = sum(grams(PRINTED[k]()) for k in ("head_body", "head_front", "head_collar", "bracket", "knob"))
    return [
        ("Light", f"Spotlight V2's five rings, capped at {LED_W_CAP:g} W · ≈{pl['lumens']:.0f} lm at {100 * BRIGHT:.0f} % "
                  f"through frosted glass"),
        ("On the wall", f"{pl['e_max']:.0f} lux at best, {pl['z_peak']:.1f} m up · over {WASH_LUX:g} lux "
                        f"{pl['width']:.1f} m wide · {100 * pl['wall_share']:.0f} % of the light on the wall"),
        ("Where", f"The pivot {MOUNT_H / 1000:.1f} m up, {ARM_L + PLATE_T:.0f} mm out · tipped {-(TILT + 90):.0f}° toward "
                  f"the wall"),
        ("The head", f"V2's front, cup and rings on a {BEZ_Z1:.0f} mm body (V2's is {v2.BEZ_Z1:.0f}) · ≈{HEAD_G} g"),
        ("The board", f"In the eave lights' box lower on the wall · {pl['cable_m']:.1f} m of 3-core up to the head, "
                      f"{pl['drop']:.2f} V lost"),
        ("Print", f"≈{g:.0f} g ASA for the head and bracket · no supports"),
    ]


def write_viewer(parts, path):
    pl = wash_plan()
    tilts = clear_tilts()
    model = {
        "light": {"o": pl["origin"], "axis": pl["axis"], "lumens": round(pl["lumens"], 1), "bright": BRIGHT},
        "pivot": mount_pt((0, 0, 0)), "tilt": TILT, "tilts": tilts,
        "views": {"house": [[-3200, 6400, 2600], [0, 0, 1500]],
                  "light": [[-700, 1100, MOUNT_H + 250], [0, 200, MOUNT_H - 40]],
                  "wall": [[-1800, 3600, 900], [0, 0, 1200]],
                  "box": [[-1300, 1400, BOX_Z + 300], [BOX_X, 0, BOX_Z + 300]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(grams(PRINTED[key]())) if key in PRINTED else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "swing")}
                              | {"explode": p["ex"], "grams": g, "mesh": v1.mesh_payload(parts[key])})
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*MODEL_JSON*/null" in tpl
    html = tpl.replace("/*MODEL_JSON*/null", json.dumps(model, separators=(",", ":"), ensure_ascii=False))
    for k, v in (("__PLANNER_URL__", "planner"), ("__GUIDE_URL__", "guide"), ("__V2_URL__", "v2"), ("__EAVE_URL__", "eave")):
        html = html.replace(k, LINKS[v])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= previews
COLORS = {"printed_dark": "#3a3d38", "printed_light": "#d9d4c7", "printed_accent": "#b8742d", "rubber": "#151515",
          "steel": "#9aa0a6", "nylon": "#202020", "cable": "#26282a", "glass_frost": "#e8eeee", "led": "#fff1dc",
          "alu": "#c3c7cb", "pcb": "#1f4d2c", "lawn": "#4f6b3a", "gravel": "#b3ab9c", "leaf": "#47663a",
          "brick": "#a5654a", "mortar": "#cfc6b8", "trim": "#e9e5dc"}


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

    scene = [(parts[p["key"]], p["mat"], 0.6 if p["mat"] == "glass_frost" else 1) for p in PARTS]
    shot("house", scene, [(-3000, 6200, 2500), (0, 0, 1500), (0, 0, 1)], size=(1400, 1000))
    near = [(m ^ box(-1500, -400, MOUNT_H - 700, 1500, 1500, MOUNT_H + 400), mat, op) for m, mat, op in scene]
    shot("light", near, [(-650, 1000, MOUNT_H + 260), (0, 200, MOUNT_H - 40), (0, 0, 1)], size=(1400, 1000))
    # the head cut through its middle, upright as built
    hp = [(body(), "printed_dark"), (seat_plate(), "printed_dark"), (bezel(), "printed_dark"), (collar(), "printed_light"),
          (cup(), "alu"), (ring_pcbs(), "pcb"), (ring_leds(), "led"), (lens(), "glass_frost"), (oring(), "rubber"),
          (gasket(), "rubber"), (gland(), "nylon"), (vent(), "nylon"), (head_harness(), "cable"),
          (bezel_screws(), "steel"), (cup_screws(), "steel"), (sachet(), "printed_light")]
    cut = box(-0.01, -90, -40, 80, 90, 120)            # the far half: the camera looks at the cut face
    shot("section", [(m ^ cut, mat, 1) for m, mat in hp],
         [(-300, -40, 60), (0, 0, 30), (0, 0, 1)], size=(1200, 1000))
    ex = [(body(), "printed_dark", 0), (cup(), "alu", 55), (ring_pcbs(), "pcb", 60), (ring_leds(), "led", 60),
          (collar(), "printed_light", 95), (oring(), "rubber", 130), (gasket(), "rubber", 115),
          (seat_plate(), "printed_dark", 130), (lens(), "glass_frost", 160), (bezel(), "printed_dark", 190),
          (bezel_screws(), "steel", 225), (cup_screws(), "steel", 70), (gland(), "nylon", -30), (vent(), "nylon", -30)]
    shot("exploded", [(m.translate((0, 0, dz)), mat, 1) for m, mat, dz in ex], [(-420, -380, 300), (0, 0, 110), (0, 0, 1)],
         size=(1000, 1200))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")
BRACKET_PRINT = {"wall_loops": "5", "sparse_infill_density": "40%", "top_shell_layers": "6", "bottom_shell_layers": "6"}


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def bracket_print():
    """Arm-top down: the arm's top and the wall plate's top edge on the bed."""
    return flat(bracket().rotate((180, 0, 0)))


def body_print():
    return flat(body())


def fit_plates():
    """PLA, before the set: the fork end with V1's knob, and the body's back end (the tab, the gland's and vent's holes,
    the posts' inserts), cut off under the flange."""
    b = bracket()
    fork_end = b ^ box(-40, -30, -40, 40, 30, ARM_Z1 + 1)
    back = body() ^ box(-80, -90, -1, 80, 90, PLATE_Z - v2.CUP_T)
    return [("1 Fit check - fork end, body back, knob",
             [("Fork end", flat(fork_end.rotate((180, 0, 0)))), ("Body back", flat(back)),
              ("Tilt knob", flat(v1.knob_local()))])]


def asa_plates():
    return [("1 Wall wash - body, seat plate, bezel, collar, knob",
             [("Body", body_print()), ("Seat plate", flat(seat_plate())), ("Bezel", flat(bezel())),
              ("Collar", flat(collar())), ("Tilt knob", flat(v1.knob_local()))]),
            ("2 Wall wash - bracket", [("Bracket", bracket_print(), BRACKET_PRINT)])]


# ================================================================= planner
def write_planner(path):
    pl = wash_plan()
    plan = {"led_w_cap": LED_W_CAP, "ring_v": RING_V, "lm_per_w": LM_PER_W, "glass_t": GLASS_T, "bright": BRIGHT,
            "height": MOUNT_H, "tilt": TILT, "tilts": clear_tilts(), "detent": DETENT, "arm_l": ARM_L, "wall_h": WALL_H,
            "step": STEP, "grid_x": GRID_X, "ground_y": GROUND_Y, "wash_lux": WASH_LUX, "low_z": LOW_Z,
            "awg": CABLE_AWG, "ohm_m": {str(k): v for k, v in OHM_M.items()}, "drop_max": DROP_MAX, "hand_n": HAND_N,
            "pull_n": PULL_N, "loop_m": LOOP_M, "box_x": BOX_X, "box_dz": BOX_DZ, "head_g": HEAD_G,
            "bracket_g": BRACKET_G, "head_cg_z": HEAD_CG_Z, "bez_z1": BEZ_Z1, "piv_y": PIV_Y, "piv_z": PIV_Z,
            "plate_t": PLATE_T, "screw_dz": SCREW_DZ,
            "check": {"e_max": round(pl["e_max"], 3), "wall_share": round(pl["wall_share"], 4)}}
    tpl = open(os.path.join(HERE, "wash_planner_template.html")).read()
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


SECTIONS = (("head", "The head"), ("mount", "The bracket"), ("box", "The box and the cable"))


def write_bom():
    rows = bom_rows()

    def c(s):
        return s.replace("|", "\\|")
    md = ["# Wall wash: bill of materials", "",
          "Generated by `wall_wash.py` from `bom.csv` and the model, for one light.",
          "Prices are rough (US dollars, 2026-12-09). The head's front, cup and rings are Spotlight V2's: their details",
          "are in `hardware/spotlight-v2`, the box's in `hardware/eave-lights` and the board's in `hardware/board-v2`.", "",
          "## Printed (ASA)", "", "| Part | ASA |", "| --- | ---: |",
          f"| Body | {grams(body()):.0f} g |", f"| Seat plate (V2's) | {grams(seat_plate()):.0f} g |",
          f"| Bezel (V2's) | {grams(bezel()):.0f} g |", f"| Collar (V2's, white) | {grams(collar()):.0f} g |",
          f"| Bracket | {grams(bracket()):.0f} g |", f"| Tilt knob (V1's) | {grams(v1.knob_local()):.0f} g |",
          "", "Weights are for solid parts; the README has the sliced times and weights. The eave lights' box is printed",
          "from its own files.", ""]
    for section, title in SECTIONS:
        sub = [r for r in rows if r["per"] == section]
        if not sub:
            continue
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
    write_viewer(parts, os.path.join(OUT, "wall_wash_viewer.html"))
    write_planner(os.path.join(OUT, "wash_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "wall_wash_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "wall_wash_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    sys.path.insert(0, HERE)
    sys.modules.pop("build_guide", None)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "wall_wash_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "wall_wash_viewer.html"))   # last: it lists the print files and BOM this run wrote
