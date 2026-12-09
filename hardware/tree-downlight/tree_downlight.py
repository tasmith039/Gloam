"""
Tree downlight ("moonlight") - concept model.

Spotlight V2 as it is, hung high in a tree and pointed down through the branches, so the lawn under it gets a soft
pool of light with the leaves' shadows in it, as moonlight would. The head is V2's, with its five rings, on V1's fork
and knob turned upside down at the end of a printed arm. The arm stands off a saddle that's strapped to the trunk with
two webbing straps over a rubber pad: nothing is screwed into the tree, and the straps can be let out as it grows. A
printed snoot on V2's bezel hides the glass from anyone standing a few metres away. The cable runs from the gland in
a drip loop, along the arm and down the trunk to a tee pod on the run.

The firmware is V2's board and rings with a dusk schedule of its own and a Breeze effect: the rings dim a little on
one side and the other as gusts come and go, so the pool moves the way light through leaves does.

Printed (ASA; PLA first to check the fits):
  bracket - the saddle, the arm, a gusset under it, and V1's fork, upside down, at the arm's end. Two tunnels through
            the saddle take the straps. Print it arm side down: no supports.
  snoot   - a black sleeve on V2's bezel, held by the bezel's own six screws (longer ones).
  knob    - V1's tilt knob.
Bought: the V2 head and board (see hardware/spotlight-v2), two 25 mm straps with cam buckles, a rubber pad, an M6 bolt,
cable ties, 2-core cable and a tee pod. See bom.csv.

Parametric: the tree and how high the light goes.
    ../../.venv/bin/python tree_downlight.py                              # a 300 mm trunk, the pivot 4.5 m up
    ../../.venv/bin/python tree_downlight.py --trunk 450 --height 6000    # a bigger tree, higher
    ../../.venv/bin/python tree_downlight.py --tilt -90                   # straight down (-75: 15 deg out from the trunk)
    ../../.venv/bin/python tree_downlight.py --quick                      # checks only

Frames: "mount": V1's stake frame, as V2 uses it: the tilt axis is X through the pivot at the origin, Z up. The arm
runs to -Y, toward the trunk; the head hangs on the +Y side. "head": V2's own frame (its axis +Z). "world": Z up, the
lawn at z = 0, the trunk's axis on x = y = 0; the mount frame is moved so the pivot is MOUNT_H up on the +Y side.

Run:   ../../.venv/bin/python tree_downlight.py  ->  out/tree_downlight_viewer.html, out/moon_planner.html,
       out/downlight_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
import spotlight as v1  # noqa: E402  the fork, knob and bolt, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the head, its rings and its frame
from spotlight import box  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the tree and the aim
TRUNK_D = _arg("--trunk", 300.0)     # the trunk's diameter where the saddle goes
MOUNT_H = _arg("--height", 4500.0)   # the pivot, above the lawn
TILT = _arg("--tilt", -75.0)         # V2's tilt: -90 points straight down, -75 is 15 deg out from the trunk
DETENT = 360.0 / v1.CROWN_N          # the fork's teeth: 15 deg steps

# ================================================================= the bracket (mount frame)
XO = v1.GAP_HALF + v1.CHEEK_T        # 11.6: the fork's cheeks' outer faces
FORK_Y = 11.0                        # V1's fork block is 22 mm across, y = -11 .. 11
FORK_TOP = 44.0                      # its block's far face, once the fork is upside down
ARM_W = 2 * XO                       # the arm is the fork's width
ARM_Z0, ARM_Z1 = FORK_TOP, FORK_TOP + 20.0   # the arm's underside and top; the top is the print bed
ARM_L = _arg("--arm", 200.0)         # the pivot to the saddle's back face
SADDLE_W, SADDLE_H = 90.0, 170.0     # across the trunk, and down it from the arm's top
SADDLE_T = 14.0                      # thick at its middle, where it's thinnest
PAD_T = 3.0                          # EPDM sheet between the saddle and the bark
STRAP_W, STRAP_T = 25.0, 1.5         # 25 mm polyester webbing
TUNNEL = (STRAP_W + 2.0, 4.0)        # each strap's tunnel through the saddle: tall, deep
STRAPS_Z = (ARM_Z1 - 28.0, ARM_Z1 - SADDLE_H + 28.0)   # the two straps' middles
GUSSET_L, GUSSET_T = 110.0, 10.0     # along the arm, and thick (X)
TIE_SLOTS_Y = (-40.0, -150.0)        # cable-tie tunnels across the arm, under its top
CORNER_R = 6.0


def saddle_back():
    return -ARM_L


def trunk_y():
    """The trunk's axis, in the mount frame."""
    return saddle_back() - SADDLE_T - PAD_T - TRUNK_D / 2


# ================================================================= the snoot (head frame, on V2's bezel)
SNOOT_BASE = 4.0                     # its hex flange, on the bezel
SNOOT_L = _arg("--snoot", 45.0)      # out from the bezel's face
SNOOT_RI = v2.BEZ_AP_R + 2.5         # just outside the bezel's aperture
SNOOT_WALL = 2.4
SCREW_L = 20.0                       # M3 x 20 in place of V2's x 16: the flange is 4 mm


# ================================================================= helpers
def rrect(w, h, r):
    return CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG, r1=None):
    return Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, circular_segments=seg).translate((x, y, z0))


def xcyl(r, x0, x1, y, z, seg=32):
    return Manifold.cylinder(x1 - x0, r, circular_segments=seg).rotate((0, 90, 0)).translate((x0, y, z))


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


def rod(a, b, r, seg=8, r1=None):
    """A round bar from a to b (tapered to r1 at b)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    m = Manifold.cylinder(L, r, r if r1 is None else r1, circular_segments=seg)
    yaw = math.degrees(math.atan2(d[1], d[0]))
    pitch = math.degrees(math.acos(max(-1.0, min(1.0, d[2] / L))))
    return m.rotate((0, pitch, 0)).rotate((0, 0, yaw)).translate(tuple(a))


def path(pts, r=3.0, seg=10):
    return compose([rod(a, b, r, seg) for a, b in zip(pts, pts[1:])] + [Manifold.sphere(r, seg).translate(p) for p in pts[1:-1]])


def poly(pts):
    """A polygon, either way round."""
    pts = [(float(a), float(b)) for a, b in pts]
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return CrossSection([pts if area > 0 else pts[::-1]])


# ================================================================= the bracket
def fork():
    """V1's stake's fork and its block, cut off the spike and turned upside down (about X, so the teeth still mesh
    with V2's tab at every 15 deg)."""
    f = v1.stake() ^ box(-40, -30, -44.0, 40, 30, 20)
    return f.rotate((180, 0, 0))


def saddle():
    """The curved plate against the trunk, its top flush with the arm's, with the straps' two tunnels."""
    rc = TRUNK_D / 2 + PAD_T
    yt = trunk_y()
    half = SADDLE_W / 2
    y_edge = yt + math.sqrt(rc * rc - half * half)           # the curve, at the saddle's edges
    blank = xz_prism(rrect(SADDLE_W, SADDLE_H, CORNER_R).translate((0, ARM_Z1 - SADDLE_H / 2)), y_edge - 1.0, saddle_back())
    trunk = cyl(rc, ARM_Z1 - SADDLE_H - 1, ARM_Z1 + 1, 0, yt, 192)
    ty = saddle_back() - SADDLE_T / 2
    tunnels = [box(-half - 1, ty - TUNNEL[1] / 2, z - TUNNEL[0] / 2, half + 1, ty + TUNNEL[1] / 2, z + TUNNEL[0] / 2)
               for z in STRAPS_Z]
    return blank - trunk - union(tunnels)


def arm():
    a = box(-ARM_W / 2, saddle_back() - 0.5, ARM_Z0, ARM_W / 2, FORK_Y, ARM_Z1)
    gus = poly([(saddle_back() - 0.5, ARM_Z0 + 0.5), (saddle_back() + GUSSET_L, ARM_Z0 + 0.5),
                (saddle_back() - 0.5, ARM_Z1 - SADDLE_H + 12.0)])
    g = yz_prism(gus, -GUSSET_T / 2, GUSSET_T / 2)
    # lighten the gusset with a round hole, and the cable ties' tunnels across the arm under its top
    hole = xcyl(18.0, -GUSSET_T, GUSSET_T, saddle_back() + 32.0, ARM_Z0 - 34.0, 48)
    ties = [box(-ARM_W, y - 1.5, ARM_Z1 - 8.0, ARM_W, y + 1.5, ARM_Z1 - 3.5) for y in TIE_SLOTS_Y]
    return (a + g) - hole - union(ties)


def bracket():
    """One piece: print it arm-top down, on the arm and the saddle's top edge."""
    f = fork()
    pivot = Manifold.cylinder(60, v1.BOLT_HOLE_D / 2, circular_segments=48, center=True).rotate((0, 90, 0))
    return (union([f, arm(), saddle()]) - pivot)


def snoot():
    """Black ASA, on the bezel: a hex flange the bezel's six screws go through, and a round sleeve. Head frame."""
    z0 = v2.BEZ_Z1
    flange = v2.prism(v2.FLANGE, z0, z0 + SNOOT_BASE)
    sleeve = cyl(SNOOT_RI + SNOOT_WALL, z0, z0 + SNOOT_L, seg=128)
    m = flange + sleeve
    cuts = [cyl(SNOOT_RI, z0 - 1, z0 + SNOOT_L + 1, seg=128)]
    for x, y in v2.corners(v2.INSERT_R):
        cuts += [cyl(v2.SCREW_D / 2, z0 - 1, z0 + SNOOT_BASE + 1, x, y, 32),
                 cyl(v2.CBORE_D / 2, z0 + SNOOT_BASE - v2.CBORE_T, z0 + SNOOT_BASE + 1, x, y, 32)]
    return m - union(cuts)


def snoot_screws():
    """M3 x 20 socket heads, in the snoot's counterbores (head frame)."""
    z = v2.BEZ_Z1 + SNOOT_BASE - v2.CBORE_T
    return union([cyl(v2.SCREW_HEAD[0] / 2, z, z + v2.SCREW_HEAD[1], x, y, 24) + cyl(1.5, z - SCREW_L, z, x, y, 16)
                  for x, y in v2.corners(v2.INSERT_R)])


def pad():
    """The rubber pad, a curved sheet under the saddle (mount frame)."""
    r = TRUNK_D / 2
    yt = trunk_y()
    sheet = cyl(r + PAD_T, ARM_Z1 - SADDLE_H - 4, ARM_Z1 + 4, 0, yt, 192) - cyl(r, ARM_Z1 - SADDLE_H - 5, ARM_Z1 + 5, 0, yt, 192)
    a = math.asin(min(1.0, (SADDLE_W / 2 + 8) / r))
    wedge = poly([(0, 0), (900 * math.sin(a), 900 * math.cos(a)), (-900 * math.sin(a), 900 * math.cos(a))])
    return sheet ^ wedge.extrude(SADDLE_H + 20).translate((0, yt, ARM_Z1 - SADDLE_H - 10))


def straps():
    """Two webbing bands round the trunk, through the tunnels, each with its cam buckle on the far side (mount)."""
    r = TRUNK_D / 2 + STRAP_T / 2 + 0.2
    yt = trunk_y()
    out = []
    ty = saddle_back() - SADDLE_T / 2
    for z in STRAPS_Z:
        band = cyl(r + STRAP_T / 2, z - STRAP_W / 2, z + STRAP_W / 2, 0, yt, 160) - \
            cyl(r - STRAP_T / 2, z - STRAP_W / 2 - 1, z + STRAP_W / 2 + 1, 0, yt, 160)
        a = math.asin(min(1.0, (SADDLE_W / 2 + 4) / r))
        keep = poly([(0, 0), (900 * math.sin(a), -900 * math.cos(a)), (900, -900), (900, 900), (-900, 900), (-900, -900),
                     (-900 * math.sin(a), -900 * math.cos(a))])
        band = band ^ keep.extrude(STRAP_W + 4).translate((0, yt, z - STRAP_W / 2 - 2)).mirror((0, 1, 0)).translate((0, 2 * yt, 0))
        # through the tunnel, and its ends turned in to the band either side
        thru = box(-SADDLE_W / 2 - 6, ty - STRAP_T / 2, z - STRAP_W / 2, SADDLE_W / 2 + 6, ty + STRAP_T / 2, z + STRAP_W / 2)
        buckle = box(-22, yt - r - 9, z - 17, 22, yt - r + 1, z + 17)
        out += [band, thru, buckle]
    return compose(out)


# ================================================================= frames
def mount_to_world(m):
    return m.translate((0, -trunk_y(), MOUNT_H))


def mount_pt(p):
    return (p[0], p[1] - trunk_y(), p[2] + MOUNT_H)


def head_to_mount(m, tilt=None):
    return v2.head_to_world(m, TILT if tilt is None else tilt)


def head_pt(p, tilt=None):
    """A head-frame point in the mount frame."""
    t = math.radians(TILT if tilt is None else tilt)
    x, y, z = p
    X, Y, Z = -x, z - v2.PIV_Z, y - v2.PIV_Y
    return (X, Y * math.cos(t) - Z * math.sin(t), Y * math.sin(t) + Z * math.cos(t))


def head_dir(d, tilt=None):
    t = math.radians(TILT if tilt is None else tilt)
    x, y, z = d
    X, Y, Z = -x, z, y
    return (X, Y * math.cos(t) - Z * math.sin(t), Y * math.sin(t) + Z * math.cos(t))


# ================================================================= the light (the planner's sums, in Python)
LED_W_CAP = 6.0         # the rings' power cap (packages/moonlight.yaml's max_watts): 1.2 A at 5 V
LM_PER_W = 25.0         # WS2812B rings mixed to a cool white: a fair figure for RGB white. Check yours
GLASS_T = 0.85          # V2's frosted glass lets this much through
BRIGHT = 0.6            # the evening brightness
EYE_Z = 1600.0          # a standing eye
GRID_STEP = 0.25        # m: the ground grid the pool is measured on
GRID_HALF = 8.0         # m, either side of the trunk
POOL_LUX = 0.5          # the pool: where the lawn gets this much
MOON_LUX = 0.25         # a full moon, high, on a clear night
SOURCE_R = v2.BEZ_AP_R  # the glass, as the snoot sees it: the bezel's aperture
BREEZE_S = 7.0          # the Breeze effect's period, s
BREEZE_DEPTH = 0.35     # and how far it dims the covered side
RING_R = [(n, (ri + ro) / 2) for n, ri, ro in v2.RINGS]      # the rings, in chain order: centre out
# the strap
MU_BARK = 0.5           # rubber on bark
HAND_N = 150.0          # a firm pull on a cam buckle's strap, N
SAFETY = 3.0
GROWTH = 6.0            # mm a year onto the trunk's diameter: a middling tree; fast ones manage 10 to 20


def light_origin(height=MOUNT_H, tilt=TILT, arm_l=ARM_L, trunk_d=TRUNK_D):
    """The bezel's aperture's centre in the world, in mm, and the light's axis there."""
    d = arm_l + SADDLE_T + PAD_T + trunk_d / 2               # the pivot from the trunk's axis
    x, y, z = head_pt((0.0, 0.0, v2.BEZ_Z1), tilt)
    return (x, y + d, z + height), head_dir((0, 0, 1), tilt)


def overlap(a, b, s):
    """Area of two circles' overlap, radii a and b, centres s apart."""
    if s >= a + b:
        return 0.0
    if s <= abs(a - b):
        return math.pi * min(a, b) ** 2
    ca = (s * s + a * a - b * b) / (2 * s * a)
    cb = (s * s + b * b - a * a) / (2 * s * b)
    ca, cb = max(-1.0, min(1.0, ca)), max(-1.0, min(1.0, cb))
    return (a * a * math.acos(ca) + b * b * math.acos(cb)
            - 0.5 * math.sqrt(max(0.0, (-s + a + b) * (s + a - b) * (s - a + b) * (s + a + b))))


def seen(cos_t, snoot_l):
    """How much of the glass shows from cos_t off the axis, through the snoot (0 to 1)."""
    if cos_t <= 0:
        return 0.0
    if snoot_l <= 0:
        return 1.0
    tan_t = math.sqrt(max(0.0, 1 - cos_t * cos_t)) / cos_t
    return overlap(SOURCE_R, SNOOT_RI, snoot_l * tan_t) / (math.pi * SOURCE_R ** 2)


def lux_at(px, py, o, ax, i0, snoot_l):
    """Lux on the lawn at (px, py), m, from a Lambertian source at o (mm) on axis ax, peak i0 cd."""
    vx, vy, vz = px - o[0] / 1000, py - o[1] / 1000, -o[2] / 1000
    d = math.sqrt(vx * vx + vy * vy + vz * vz)
    c = (vx * ax[0] + vy * ax[1] + vz * ax[2]) / d
    if c <= 0:
        return 0.0
    return i0 * c * seen(c, snoot_l) * (-vz / d) / (d * d)


def eye_hidden(o, ax, snoot_l, side):
    """How far out (m from under the light, toward +Y for side 1, -Y for side -1) a standing eye has to be before
    the snoot hides the glass. 60 halvings between 0 and 30 m."""
    if snoot_l <= 0:
        return None
    lo, hi = 0.0, 30.0
    for _ in range(60):
        mid = (lo + hi) / 2
        vx, vy, vz = 0.0, side * mid, (EYE_Z - o[2]) / 1000
        d = math.sqrt(vx * vx + vy * vy + vz * vz)
        c = (vx * ax[0] + vy * ax[1] + vz * ax[2]) / d
        if seen(c, snoot_l) > 0:
            lo = mid
        else:
            hi = mid
    return hi


def moon_plan(height=MOUNT_H, tilt=TILT, bright=BRIGHT, lm_per_w=LM_PER_W, snoot_l=SNOOT_L, trunk_d=TRUNK_D,
              arm_l=ARM_L, mu=MU_BARK, hand_n=HAND_N, growth=GROWTH, head_g=None):
    o, ax = light_origin(height, tilt, arm_l, trunk_d)
    lumens = LED_W_CAP * bright * lm_per_w * GLASS_T
    i0 = lumens / math.pi
    # the lawn: a grid round the trunk
    n = int(round(2 * GRID_HALF / GRID_STEP)) + 1
    e_max, area, y_near, y_far = 0.0, 0.0, None, None
    total = 0.0
    for i in range(n):
        px = -GRID_HALF + i * GRID_STEP
        for j in range(n):
            py = -GRID_HALF + j * GRID_STEP
            e = lux_at(px, py, o, ax, i0, snoot_l)
            total += e
            if e > e_max:
                e_max = e
            if e >= POOL_LUX:
                area += GRID_STEP * GRID_STEP
                if abs(px - o[0] / 1000) < GRID_STEP / 2 + 1e-9:
                    y_near = py if y_near is None else min(y_near, py)
                    y_far = py if y_far is None else max(y_far, py)
    under = lux_at(o[0] / 1000, o[1] / 1000, o, ax, i0, snoot_l)
    if ax[2] < 0:
        k = -o[2] / ax[2]
        aim = (o[0] + k * ax[0], o[1] + k * ax[1])
        e_aim = lux_at(aim[0] / 1000, aim[1] / 1000, o, ax, i0, snoot_l)
    else:
        aim, e_aim = None, 0.0
    # the strap: friction round both straps carries the weight; the top one holds the moment
    g = HEAD_G if head_g is None else head_g
    w_n = g / 1000 * 9.81
    cg = head_pt((0.0, 0.0, HEAD_CG_Z), tilt)
    lever = (cg[1] + arm_l + SADDLE_T + PAD_T) / 1000           # from the bark, m
    moment = w_n * lever
    t_slip = SAFETY * w_n / (mu * 2 * math.pi * 2)
    t_moment = SAFETY * moment / ((STRAPS_Z[0] - (ARM_Z1 - SADDLE_H)) / 1000)
    need = max(t_slip, t_moment)
    girth = math.pi * (trunk_d + 2 * STRAP_T)
    return {"origin": [o[0], o[1], o[2]], "axis": [ax[0], ax[1], ax[2]], "lumens": lumens, "i0": i0,
            "e_max": e_max, "e_under": under, "e_aim": e_aim, "aim": None if aim is None else [aim[0], aim[1]],
            "area": area, "y_near": y_near, "y_far": y_far, "flux_ground": total * GRID_STEP * GRID_STEP,
            "moons": e_max / MOON_LUX,
            "hide_out": eye_hidden(o, ax, snoot_l, 1), "hide_in": eye_hidden(o, ax, snoot_l, -1),
            "weight_n": w_n, "lever_m": lever, "moment": moment, "t_slip": t_slip, "t_moment": t_moment,
            "t_need": need, "margin": hand_n / need, "strap_mm": girth + 2 * SADDLE_W + 250.0,
            "tighter_mm_year": math.pi * growth, "cable_m": (height + arm_l + 600.0) / 1000 + 0.5}


def breeze(t, period=BREEZE_S, depth=BREEZE_DEPTH):
    """The firmware's Breeze effect (packages/moonlight.h) at t s: each LED's brightness, in chain order. A gust's
    strength comes and goes; where it covers the rings (an angle that swings to and fro) they dim, more toward the
    outside, so the pool shifts a little and dims and brightens, as light through moving leaves does."""
    w = 2 * math.pi / period
    gust = 0.5 + 0.3 * math.sin(w * t) + 0.2 * math.sin(2.7 * w * t + 1.3)
    phi = 0.6 * math.sin(0.43 * w * t)
    rmax = RING_R[-1][1]
    out = []
    for n, r in RING_R:
        rho = r / rmax
        for k in range(n):
            a = 2 * math.pi * k / n + math.pi / 2
            out.append(1 - depth * gust * 0.5 * (1 + rho * math.cos(a - phi)))
    return out


# ================================================================= the head's weight
def _head_grams():
    """V2's head with its rings, from its parts' volumes: ASA, glass, aluminium, the board, the steel."""
    dens = {"body": 1.07, "seat_plate": 1.07, "bezel": 1.07, "tray": 1.07, "divider": 1.07, "collar": 1.07,
            "spacers": 1.07, "lens": 2.5, "cup_rings": 2.7, "pcb": 1.85, "screws": 7.9, "inserts": 8.4, "rods": 7.9}
    fns = {p["key"]: p["fn"] for p in v2.PARTS}
    return sum(fns[k]().volume() / 1000 * d for k, d in dens.items()) + 40.0   # gland, vent, rings, XIAO, wires, silica


HEAD_G = round(_head_grams())
HEAD_CG_Z = 60.0                # V2's balance point along its axis, near enough: its middle, a little to the front


# ================================================================= the tree and the garden (world)
BRANCHES = [  # from (z on the trunk, angle round it), out to a tip: (length, rise), radius at the trunk
    (2600, 200, 2400, 900, 70), (3100, 20, 2600, 1100, 60), (3700, 120, 2300, 1300, 55), (4200, 300, 2100, 900, 50),
    (5000, 60, 1800, 900, 45), (5400, 230, 1700, 700, 40), (5900, 330, 1200, 700, 35)]
LEAF_SEED = 7


def trunk():
    r = TRUNK_D / 2
    return cyl(r * 1.25, 0, 300, 0, 0, 96, r) + cyl(r, 300, 6800, 0, 0, 96, r * 0.55)


def _branch_tips():
    out = []
    for z, a, L, rise, r in BRANCHES:
        t = math.radians(a)
        base = (TRUNK_D / 2 * 0.8 * math.cos(t), TRUNK_D / 2 * 0.8 * math.sin(t), z)
        tip = (base[0] + L * math.cos(t), base[1] + L * math.sin(t), z + rise)
        out.append((base, tip, r))
    return out


def branches():
    out = []
    for base, tip, r in _branch_tips():
        mid = ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2, (base[2] + tip[2]) / 2 + 120)
        out += [rod(base, mid, r, 12, r * 0.65), rod(mid, tip, r * 0.65, 10, r * 0.25)]
        # twigs off each branch
        for k, f in enumerate((0.45, 0.7, 0.9)):
            p = (base[0] + f * (tip[0] - base[0]), base[1] + f * (tip[1] - base[1]), base[2] + f * (tip[2] - base[2]) + 80)
            ang = math.atan2(tip[1] - base[1], tip[0] - base[0]) + (0.9 if k % 2 else -0.9)
            q = (p[0] + 600 * math.cos(ang), p[1] + 600 * math.sin(ang), p[2] + 250)
            out.append(rod(p, q, r * 0.25, 8, 6))
    return compose(out)


def leaves(k):
    """Leaf clusters round the branch tips: lumpy balls, every second one in each of two greens."""
    rng = np.random.default_rng(LEAF_SEED)
    out = []
    i = 0
    for base, tip, _r in _branch_tips():
        for f in (0.55, 0.8, 1.0):
            c = np.array(base) + f * (np.array(tip) - np.array(base)) + np.array([0, 0, 180])
            for _ in range(3):
                p = c + rng.normal(0, 260, 3) * np.array([1, 1, 0.5])
                rad = float(rng.uniform(260, 430))
                clear = np.linalg.norm(p - np.array(mount_pt((0, 0, 0)))) > rad + 350    # none round the light
                if i % 2 == k and clear:
                    out.append(Manifold.sphere(rad, 10).scale((1.0, 1.0, 0.7)).translate(tuple(p)))
                i += 1
    # a crown over the top
    for j in range(8):
        a = 2 * math.pi * j / 8
        p = (900 * math.cos(a), 900 * math.sin(a), 6600 + 200 * math.sin(3 * a))
        if j % 2 == k:
            out.append(Manifold.sphere(700, 12).scale((1, 1, 0.6)).translate(p))
    return compose(out)


def lawn():
    return cyl(9000, -40, 0, 0, 0, 96)


def path_stones():
    out = []
    for k in range(9):
        y = -6000 + k * 1150
        x = 2600 + 300 * math.sin(k * 0.7)
        out.append(cyl(330, 0, 25, x, y, 32))
    return compose(out)


def bench():
    """A garden bench in the pool, side on to the trunk."""
    x0, y0 = -900.0, 1700.0
    seat = box(x0, y0, 430, x0 + 1500, y0 + 420, 470)
    back = box(x0, y0 + 400, 470, x0 + 1500, y0 + 440, 860)
    legs = [box(x, y, 0, x + 60, y + 60, 430) for x in (x0 + 40, x0 + 1400) for y in (y0 + 20, y0 + 340)]
    return union([seat, back] + legs)


def tee_pod():
    """The run's tee pod at the trunk's foot (V1's, as a stand-in shape: a short drum)."""
    return cyl(40, 0, 70, 0, -TRUNK_D / 2 - 260, 48)


def cable():
    """From V2's gland in a drip loop under it, up to the arm's top, along it to the saddle, then down the trunk's
    side to the tee pod."""
    g = head_pt((v2.GLAND_XY[0], v2.GLAND_XY[1], -15.0))
    pts_m = [g, (g[0], g[1], g[2] + 25), (g[0], g[1] + 25, g[2] - 70), (g[0], FORK_Y + 30, g[2] - 70),
             (0.0, FORK_Y + 18, ARM_Z1 + 4), (0.0, TIE_SLOTS_Y[0], ARM_Z1 + 4), (0.0, saddle_back() + 6, ARM_Z1 + 4),
             (0.0, saddle_back() + 6, ARM_Z1 - SADDLE_H - 40)]
    pts = [mount_pt(p) for p in pts_m]
    x, y, z = pts[-1]
    rr = TRUNK_D / 2 + 6
    a0 = math.atan2(y, x)
    spiral = []
    for k in range(1, 13):
        zz = z - k * (z - 600) / 12
        a = a0 - 0.12 * k
        spiral.append((rr * math.cos(a) * (1 + 0.25 * (zz < 300)), rr * math.sin(a), zz))
    spiral += [(0, -TRUNK_D / 2 - 220, 120), (0, -TRUNK_D / 2 - 260, 70)]
    return path(pts + spiral, 3.2, 10)


def wire_ties():
    """Cable ties: each through a tunnel across the arm and over the cable on its top."""
    out = []
    for y in TIE_SLOTS_Y:
        outer = box(-ARM_W / 2 - 1.2, y - 1.2, ARM_Z1 - 7.4, ARM_W / 2 + 1.2, y + 1.2, ARM_Z1 + 8.6)
        inner = box(-ARM_W / 2, y - 2, ARM_Z1 - 4.1, ARM_W / 2, y + 2, ARM_Z1 + 7.4)
        out.append(outer - inner)
    return compose(out)


# ================================================================= V2's head, as it hangs
HEAD_KEYS = {  # V2's parts that show outside, grouped for the list
    "head_body": ("body",), "head_front": ("seat_plate", "bezel"), "head_glass": ("lens",),
    "head_metal": ("screws", "inserts"), "head_back": ("gland", "vent", "cable", "cable_red", "cable_black", "gasket", "oring"),
    "head_rings": ("ring_emitters",),
}


def v2_parts():
    return {p["key"]: p for p in v2.PARTS}


def head_piece(key, tilt=None):
    ps = v2_parts()
    ms = [ps[k]["fn"]() for k in HEAD_KEYS[key]]
    if key == "head_metal":                          # the snoot takes the bezel's screws, in longer
        ms = [m for k, m in zip(HEAD_KEYS[key], ms) if k != "screws"]
    return mount_to_world(head_to_mount(compose(ms), tilt))


def Wm(fn):
    return lambda: mount_to_world(fn())


def Wh(fn):
    return lambda: mount_to_world(head_to_mount(fn()))


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, swing=False):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["swing"] = swing                       # turns with the tilt about the pivot
    return p


def build_parts():
    pl = moon_plan()
    ex_out = (0, 120, 0)
    return [
        part("lawn", "Lawn", lawn, "lawn", (0, 0, 0), "context", "The lawn."),
        part("stones", "Stepping stones", path_stones, "stone", (0, 0, 0), "context", "A path."),
        part("bench", "Bench", bench, "wood", (0, 0, 0), "context", "A bench in the pool."),
        part("trunk", "Trunk", trunk, "bark", (0, 0, 0), "context", f"A {TRUNK_D:.0f} mm trunk at the saddle."),
        part("branches", "Branches", branches, "bark", (0, 0, 0), "context", "Branches."),
        part("leaves_a", "Leaves", lambda: leaves(0), "leaf_a", (0, 0, 0), "context", "Leaves: they cast the shadows."),
        part("leaves_b", "Leaves", lambda: leaves(1), "leaf_b", (0, 0, 0), "context", "Leaves."),
        part("tee", "Tee pod", tee_pod, "printed_dark", (0, 0, 0), "context", "The run's tee pod at the trunk's foot."),

        part("bracket", "Bracket", Wm(bracket), "printed_dark", (0, 0, 0), "printed",
             "The saddle, the arm with a gusset under it, and V1's fork upside down at the end. The straps go through "
             "two tunnels in the saddle. Print it arm-top down: no supports.", "bracket"),
        part("pad", "Rubber pad", Wm(pad), "rubber", (0, -40, 0), "bought",
             f"{PAD_T:g} mm EPDM sheet between the saddle and the bark: it grips, and keeps the plastic off the bark.", "strap"),
        part("straps", "Straps × 2", Wm(straps), "webbing", (0, -60, 0), "bought",
             f"25 mm polyester webbing with cam buckles, about {pl['strap_mm'] / 1000:.1f} m each. Let them out a "
             "notch every spring: the trunk grows.", "strap"),
        part("knob", "Tilt knob (V1)", Wm(v1.knob), "printed_accent", (-40, 0, 0), "printed",
             "V1's knob, captive M6 nut. Loosen, set the tilt a tooth at a time (15°), tighten.", "knob"),
        part("bolt", "M6 × 35 bolt + nut", Wm(v1.bolt), "steel", (-40, 0, 0), "bought", None, "knob"),
        part("ties", "Cable ties", lambda: mount_to_world(wire_ties()), "nylon", (0, 0, 30), "bought",
             "UV-stable ties through the arm's tunnels hold the cable on its top.", "cable"),
        part("cable", "2-core cable", cable, "cable", (0, 0, 0), "bought",
             f"From V2's gland in a drip loop, along the arm and down the trunk to the tee pod: about "
             f"{pl['cable_m']:.1f} m. Rain runs to the loop's bottom and drips off, not into the gland.", "cable"),

        part("head_body", "V2 head", lambda: head_piece("head_body"), "printed_dark", ex_out, "bought",
             f"Spotlight V2 as it is, with its five rings, about {HEAD_G} g. Its own README has the build.", "head",
             swing=True),
        part("head_front", "V2 head", lambda: head_piece("head_front"), "printed_dark", ex_out, "bought", None, "head",
             swing=True),
        part("head_back", "V2 head", lambda: head_piece("head_back"), "nylon", ex_out, "bought", None, "head", swing=True),
        part("head_metal", "V2 head", lambda: head_piece("head_metal"), "steel", ex_out, "bought", None, "head", swing=True),
        part("head_glass", "Frosted glass", lambda: head_piece("head_glass"), "glass_frost", ex_out, "bought",
             "V2's frosted glass: the rings read as one glow.", "head", glow=0.8, swing=True),
        part("head_rings", "Rings", lambda: head_piece("head_rings"), "led", ex_out, "bought",
             "V2's five WS2812B rings, 61 LEDs, mixed to a cool white.", "head", glow=1.0, swing=True),
        part("snoot", "Snoot", Wh(snoot), "printed_black", (0, 120, -60), "printed",
             f"A {SNOOT_L:.0f} mm sleeve on V2's bezel, held by its six screws, M3 × {SCREW_L:.0f} in place of × 16. "
             "It hides the glass from anyone standing a few metres off. Print in black.", "snoot", swing=True),
        part("snoot_screws", "M3 × 20 screws", Wh(snoot_screws), "steel", (0, 120, -90), "bought",
             "Six, stainless, in place of V2's bezel screws.", "snoot", swing=True),
    ]


PARTS = build_parts()


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def head_solid(tilt):
    ps = v2_parts()
    keys = ("body", "seat_plate", "bezel", "gland", "vent", "cable")
    return head_to_mount(union([ps[k]["fn"]() for k in keys] + [snoot()]), tilt)


def clear_tilts():
    """The fork's detents where the head and its snoot clear the bracket."""
    b = bracket() - box(-XO - 1, -FORK_Y - 1, -25, XO + 1, FORK_Y + 1, FORK_TOP + 0.5)   # the fork itself holds the tab
    out = []
    for k in range(-7, 1):
        t = k * DETENT
        if vol(b ^ head_solid(t)) < 0.5:
            out.append(t)
    return out


def checks():
    bad = []
    b = bracket()
    if b.status().name != "NoError" or b.is_empty():
        bad.append(f"bracket: not a solid ({b.status().name})")
    tilts = clear_tilts()
    if TILT not in tilts:
        bad.append(f"tilt: the head hits the bracket at {TILT:g}°; it clears at {', '.join(f'{t:g}' for t in tilts)}°")
    if abs(TILT / DETENT - round(TILT / DETENT)) > 1e-6:
        bad.append(f"tilt: {TILT:g}° isn't on one of the fork's {DETENT:g}° teeth")
    # the knob and bolt clear the arm and the head
    for name, m in (("knob", v1.knob()), ("bolt", v1.bolt())):
        v = vol(arm() ^ m) + vol(saddle() ^ m)
        if v > 0.5:
            bad.append(f"{name}: runs into the arm ({v:.1f} mm³)")
    # the strap tunnels inside the saddle, with wall either side
    ty = saddle_back() - SADDLE_T / 2
    wall = SADDLE_T / 2 - TUNNEL[1] / 2
    if wall < 3.0:
        bad.append(f"saddle: only {wall:.1f} mm either side of the strap tunnels")
    if TRUNK_D < 150 or TRUNK_D / 2 + PAD_T < SADDLE_W / 2 + 5:
        bad.append(f"saddle: a {TRUNK_D:.0f} mm trunk is too thin for a {SADDLE_W:.0f} mm saddle")
    # the bed
    bp = bracket_print()
    bb = bp.bounding_box()
    if max(bb[3] - bb[0], bb[4] - bb[1]) > 250 or bb[5] - bb[2] > 250:
        bad.append(f"bracket: {bb[3] - bb[0]:.0f} × {bb[4] - bb[1]:.0f} × {bb[5] - bb[2]:.0f} mm is too big for the P2S")
    # the snoot doesn't foul V2's bezel screws' heads; the glass is clear of the snoot's bore
    if SNOOT_RI < v2.BEZ_AP_R:
        bad.append("snoot: narrower than the bezel's aperture")
    pl = moon_plan()
    o = pl["origin"]
    if o[2] < EYE_Z + 1000:
        bad.append(f"height: the light's only {o[2] / 1000:.1f} m up")
    if pl["e_max"] < 0.3:
        bad.append(f"light: only {pl['e_max']:.2f} lux at best on the lawn")
    if pl["margin"] < 2:
        bad.append(f"strap: a firm pull is only {pl['margin']:.1f}× what it needs")
    print(f"  bracket: {bb[3] - bb[0]:.0f} × {bb[4] - bb[1]:.0f} × {bb[5] - bb[2]:.0f} mm as printed, "
          f"{grams(bracket()):.0f} g; the head clears at {', '.join(f'{t:g}' for t in tilts)}°", file=sys.stderr)
    print(f"  light: {pl['lumens']:.0f} lm from {o[2] / 1000:.2f} m, {pl['e_under']:.2f} lux under it, {pl['e_max']:.2f} at "
          f"best, {pl['area']:.1f} m² over {POOL_LUX} lux; the glass is hidden {pl['hide_out']:.1f} m out and "
          f"{pl['hide_in']:.1f} m in", file=sys.stderr)
    print(f"  strap: the head {HEAD_G} g, {pl['moment']:.2f} N·m on the saddle; it needs {pl['t_need']:.0f} N a strap, "
          f"a firm pull is {pl['margin']:.0f}× that", file=sys.stderr)
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "moon_planner.html", "guide": "downlight_build_guide.html", "viewer": "tree_downlight_viewer.html",
         "v2": "../../spotlight-v2/out/spotlight_v2_viewer.html"}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = moon_plan()
    o = pl["origin"]
    return [
        ("Light", f"Spotlight V2's five rings, cool white, capped at {LED_W_CAP:g} W · ≈{pl['lumens']:.0f} lm at "
                  f"{100 * BRIGHT:.0f} % through the frosted glass"),
        ("On the lawn", f"{pl['e_under']:.1f} lux under it, {pl['e_max']:.1f} at best · {pl['area']:.0f} m² over "
                        f"{POOL_LUX:g} lux · a full moon is about {MOON_LUX:g}"),
        ("Height", f"The glass {o[2] / 1000:.1f} m up, {TILT + 90:+.0f}° from straight down · the snoot hides it "
                   f"{pl['hide_out']:.1f} m out"),
        ("Tree", f"A {TRUNK_D:.0f} mm trunk · two 25 mm straps over a rubber pad · nothing in the bark"),
        ("Weight", f"The head ≈{HEAD_G} g, {pl['moment']:.1f} N·m on the saddle · a strap needs {pl['t_need']:.0f} N"),
        ("Evening", "On at dusk, off at a set time, on the board's own clock · a Breeze effect"),
        ("Print", f"≈{grams(bracket()) + grams(snoot()) + grams(v1.knob_local()):.0f} g ASA · no supports"),
    ]


def write_viewer(parts, path):
    pl = moon_plan()
    o, ax = pl["origin"], pl["axis"]
    piv = mount_pt((0, 0, 0))
    leds = []
    for n, r in RING_R:
        for k in range(n):
            a = 2 * math.pi * k / n + math.pi / 2
            leds.append([r * math.cos(a), r * math.sin(a)])
    model = {
        "light": {"o": o, "axis": ax, "lumens": round(pl["lumens"], 1), "snoot_l": SNOOT_L, "source_r": SOURCE_R,
                  "snoot_r": SNOOT_RI, "cut_deg": math.degrees(math.atan((SOURCE_R + SNOOT_RI) / SNOOT_L)),
                  "half_deg": math.degrees(math.atan((SNOOT_RI - SOURCE_R) / SNOOT_L)) if SNOOT_RI > SOURCE_R else 0},
        "pivot": piv, "tilt": TILT, "tilts": clear_tilts(),
        "breeze": {"period": BREEZE_S, "depth": BREEZE_DEPTH, "rings": RING_R, "leds": leds},
        "views": {"garden": [[-9000, 9500, 5200], [0, 1500, 2200]],
                  "light": [[-1300, 1900, 4700], [0, 500, 4450]],
                  "bracket": [[-700, -350, 4750], [0, 200, 4500]],
                  "lawn": [[-5200, 6800, 1600], [0, 2000, 0]]},
        "specs": specs(), "parts": []}
    printed = {"bracket": bracket, "snoot": snoot, "knob": v1.knob_local}
    for p in PARTS:
        key = p["key"]
        g = round(grams(printed[key]())) if key in printed else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "swing")}
                              | {"explode": p["ex"], "grams": g, "mesh": v1.mesh_payload(parts[key])})
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*MODEL_JSON*/null" in tpl
    html = tpl.replace("/*MODEL_JSON*/null", json.dumps(model, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__PLANNER_URL__", LINKS["planner"]).replace("__GUIDE_URL__", LINKS["guide"]) \
        .replace("__V2_URL__", LINKS["v2"])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= previews
COLORS = {"printed_dark": "#3a3d38", "printed_black": "#1b1b1b", "printed_accent": "#b8742d", "rubber": "#151515",
          "webbing": "#4a5a3c", "steel": "#9aa0a6", "nylon": "#202020", "cable": "#26282a", "glass_frost": "#e8eeee",
          "led": "#eef4ff", "lawn": "#4f6b3a", "stone": "#a8a397", "wood": "#9b7a52", "bark": "#5e4a3a",
          "leaf_a": "#3f5f34", "leaf_b": "#56733f"}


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
    shot("garden", scene, [(-6200, 9400, 3600), (0, 900, 2500), (0, 0, 1)], size=(1200, 1300))
    near = [(parts[p["key"]], p["mat"], 1) for p in PARTS
            if p["kind"] != "context" or p["key"] in ("trunk", "branches")]
    near = [(m ^ box(-3000, -3000, 3800, 3000, 3000, 5200), mat, op) for m, mat, op in near]
    shot("light", near, [(-1300, 1900, 4750), (0, 450, 4450), (0, 0, 1)], size=(1400, 1000))
    br = [(bracket(), "printed_dark", 1), (pad(), "rubber", 1), (straps(), "webbing", 1), (v1.knob(), "printed_accent", 1),
          (v1.bolt(), "steel", 1), (wire_ties(), "nylon", 1)]
    br.append((cyl(TRUNK_D / 2, ARM_Z1 - 260, ARM_Z1 + 80, 0, trunk_y(), 96), "bark", 1))
    shot("bracket", br, [(-520, 260, 230), (0, -110, -20), (0, 0, 1)], size=(1400, 1000))
    shot("bracket_print", [(bracket_print(), "printed_dark", 1)], [(-330, -260, 380), (45, 116, 75), (0, 0, 1)], size=(1100, 900))
    sn = head_to_mount(compose([v2_parts()[k]["fn"]() for k in ("body", "seat_plate", "bezel")]), -90)
    shot("snoot", [(sn, "printed_dark", 1), (head_to_mount(snoot(), -90), "printed_black", 1),
                   (head_to_mount(snoot_screws(), -90), "steel", 1),
                   (head_to_mount(v2_parts()["lens"]["fn"](), -90), "glass_frost", 0.7)],
         [(260, 360, -330), (0, 56, -80), (0, 0, 1)], size=(1100, 1000))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")
BRACKET_PRINT = {"wall_loops": "5", "sparse_infill_density": "40%", "top_shell_layers": "6", "bottom_shell_layers": "6"}


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def bracket_print():
    """Arm-top down: the arm's top and the saddle's top edge on the bed."""
    return flat(bracket().rotate((180, 0, 0)))


def snoot_print():
    return flat(snoot())


def fit_plates():
    """PLA, before the set: the fork end (V2's tab and V1's knob in it) and a slice of the saddle with a strap's
    tunnel (the strap through it, and the curve against the trunk)."""
    b = bracket()
    fork_end = b ^ box(-40, -30, -40, 40, 30, ARM_Z1 + 1)
    slice_ = b ^ box(-60, saddle_back() - 60, STRAPS_Z[0] - TUNNEL[0] / 2 - 6, 60, saddle_back() + 1, ARM_Z1 + 1)
    return [("1 Fit check - fork end, saddle slice, knob",
             [("Fork end", flat(fork_end.rotate((180, 0, 0)))), ("Saddle slice", flat(slice_.rotate((180, 0, 0)))),
              ("Tilt knob", flat(v1.knob_local()))])]


def asa_plates():
    return [("1 Tree downlight - bracket, snoot, knob",
             [("Bracket", bracket_print(), BRACKET_PRINT), ("Snoot", snoot_print()), ("Tilt knob", flat(v1.knob_local()))])]


# ================================================================= planner
def write_planner(path):
    pl = moon_plan()
    plan = {"led_w_cap": LED_W_CAP, "lm_per_w": LM_PER_W, "glass_t": GLASS_T, "bright": BRIGHT, "height": MOUNT_H,
            "tilt": TILT, "tilts": clear_tilts(), "detent": DETENT, "trunk_d": TRUNK_D, "arm_l": ARM_L,
            "arm_l_model": ARM_L, "snoot_l": SNOOT_L, "snoot_ri": SNOOT_RI, "source_r": SOURCE_R, "eye_z": EYE_Z,
            "grid_step": GRID_STEP, "grid_half": GRID_HALF, "pool_lux": POOL_LUX, "moon_lux": MOON_LUX,
            "mu": MU_BARK, "hand_n": HAND_N, "safety": SAFETY, "growth": GROWTH, "head_g": HEAD_G,
            "head_cg_z": HEAD_CG_Z, "bez_z1": v2.BEZ_Z1, "piv_y": v2.PIV_Y, "piv_z": v2.PIV_Z,
            "saddle_t": SADDLE_T, "pad_t": PAD_T, "saddle_w": SADDLE_W, "saddle_h": SADDLE_H, "arm_z1": ARM_Z1,
            "straps_z": list(STRAPS_Z), "strap_t": STRAP_T,
            "check": {"e_max": round(pl["e_max"], 3), "area": round(pl["area"], 2)}}
    tpl = open(os.path.join(HERE, "moon_planner_template.html")).read()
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


SECTIONS = (("head", "The head (Spotlight V2)"), ("mount", "The mount"), ("cable", "The cable"))


def write_bom():
    rows = bom_rows()

    def c(s):
        return s.replace("|", "\\|")
    md = ["# Tree downlight: bill of materials", "",
          f"Generated by `tree_downlight.py` from `bom.csv` and the model, for one light on a {TRUNK_D:.0f} mm trunk.",
          "Prices are rough (US dollars, 2026-12-08). The head is Spotlight V2 with its rings: its own BOM is in",
          "`hardware/spotlight-v2` and the board's in `hardware/board-v2`.", "",
          "## Printed (ASA)", "", "| Part | ASA |", "| --- | ---: |",
          f"| Bracket | {grams(bracket()):.0f} g |", f"| Snoot | {grams(snoot()):.0f} g |",
          f"| Tilt knob (V1's) | {grams(v1.knob_local()):.0f} g |",
          "", "Weights are for solid parts; the README has the sliced time and weight.", ""]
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
    write_viewer(parts, os.path.join(OUT, "tree_downlight_viewer.html"))
    write_planner(os.path.join(OUT, "moon_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "tree_downlight_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "tree_downlight_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "downlight_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "tree_downlight_viewer.html"))   # last: it lists the print files and BOM this run wrote
