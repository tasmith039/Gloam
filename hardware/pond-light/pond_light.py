"""
Pond light - concept model.

A small light that sits under water on a pond's shelf and shines up through it: at a fountain's jet, a stone or a
plant. Each is the step light's board (a WS2811, six warm-white LEDs and four amber, one pixel) potted in clear epoxy in
a printed cup, so there's no seal to fail: the board is cast solid, the cables' cores sealed in the resin. The cup
tilts on a knuckle (an M5 bolt and a wing nut) on a printed base, and the base carries a stack of stainless washers to
hold it down. The lights chain along the shelf, and the chain runs out of the water, under the coping, to the eave
lights' box on a post on the bank.

Only 12 V goes in the water. The 12 V supply plugs into an outdoor socket with an RCD (a GFCI): see the README.

Home Assistant sees two lights, White and Amber, through ESPHome over Thread, and the box keeps a schedule on its own
clock: white from dusk until lights-off, then an amber glow until dawn. A Ripple switch moves the light over the
lights the way water moves it.

Printed (ASA, solid: an air pocket in a part under water floats it; PLA first to check the fits):
  cup      - holds the board and the resin; a tab under it hangs on the knuckle. Print it rim up.
  base     - a dish with a pocket for the washers, flooded through holes in its floor. Print it flat.
  fork     - the knuckle's two cheeks on a plate that closes the pocket. Print it plate down.
  box, lid - the eave lights' own.
Bought: the step boards (made from ../step-light/board), clear epoxy, washers, the bolt and wing nut, rubber cable,
the V2 board and the eave lights' box parts. See bom.csv.

Parametric: the pond.
    ../../.venv/bin/python pond_light.py                          # four lights 0.6 m apart, 300 mm down, tilted 35°
    ../../.venv/bin/python pond_light.py --lights 3 --tilt 20     # fewer, more upright
    ../../.venv/bin/python pond_light.py --quick                  # checks only

Frames: "world": Z up, the water's surface at z = 0, the pond's middle at x = y = 0. The lights stand on a shelf along
the +Y side and lean toward the middle (-Y), where the fountain's jet is. "light": one light's own frame, its origin
at the middle of the base's underside, the knuckle's axis along X; light_to_world() places it. "box": the eave lights'
box frame; box_to_world() puts it on its post on the bank.

Run:   ../../.venv/bin/python pond_light.py  ->  out/pond_light_viewer.html, out/pond_planner.html,
       out/pond_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
The step board comes first: cd ../step-light/board && npm run build (the step light's model reads its outline).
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
STEP_DIR = os.path.normpath(os.path.join(HERE, "..", "step-light"))
sys.path[:0] = [V1_DIR, V2_DIR, EAVE_DIR, STEP_DIR]
import spotlight as v1  # noqa: E402  shapes, the viewer payload and the print-file writer
import eave_lights as eave  # noqa: E402  the controller box, its lid, the board's place in it, the glands
import step_light as step  # noqa: E402  the step board, and the chain's sums
from spotlight import box, poly, wire  # noqa: E402

SEG = 96


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the pond (world frame, mm)
LIGHTS = _arg("--lights", 4)
SPACING = _arg("--spacing", 0.6) * 1000     # along the shelf
DEPTH = _arg("--depth", 300.0)              # the shelf under the water's surface
MAX_TILT = 60.0
TILT = _arg("--tilt", 35.0)                 # from straight up, toward the pond's middle
POND = (3000.0, 2000.0, 650.0)              # the pond's length, width and depth to its floor
POND_R = 450.0                              # its corners' radius
SHELF_W = 320.0                             # the shelf round its edge
COPING = (60.0, 300.0, 10.0, 60.0)          # the stones: over the water, back from the edge, from z, to z
LAWN_Z = 40.0
LIGHT_Y = POND[1] / 2 - SHELF_W / 2         # the lights stand on the middle of the +Y shelf
JET_H = 650.0                               # the fountain's jet over the water, in the pond's middle
POST = (70.0, 900.0)                        # the box's post: square, its top
POST_Y = POND[1] / 2 + COPING[1] + 500.0    # its middle, on the bank behind the lights
BOX_Z = 620.0                               # the box's middle on the post


def light_xs(n=LIGHTS, spacing=SPACING):
    return [(k - (n - 1) / 2) * spacing for k in range(n)]


LIGHT_XS = light_xs()

# ================================================================= one light (light frame, mm)
BASE_R, BASE_T = 56.0, 4.0                  # the base's flange: wide, so it sits steady on a liner
POCKET_R, POCKET_RO, POCKET_H = 26.0, 28.5, 22.0   # the washers' pocket: its bore, its outside, its height
FLOOR_T = 3.0
POST_R = 6.6                                # a boss up the pocket's middle keeps the washers centred
DRAIN_R, DRAIN_N = 3.0, 4                   # holes in the pocket's floor and the fork's plate: it floods, no air
RIB_N, RIB_T = 6, 3.0
FORK_R, FORK_T = 40.0, 4.0                  # the fork's plate, over the pocket and the rim
FORK_SCREW_R, FORK_SCREWS = 34.5, 3         # M4 screws into inserts in the rim's bosses
TAB_T = 10.0                                # the cup's tab, in X
CHEEK_T, CHEEK_GAP = 5.0, 0.3
CHEEK_X = TAB_T / 2 + CHEEK_GAP + CHEEK_T / 2
KNUCKLE_R = 9.0
PIVOT_Z = POCKET_H + FORK_T + 30.0          # the knuckle's axis, above the base's underside
BOLT_D = 5.4
CUP_RO, CUP_RI, CUP_H = 24.0, 17.0, 34.0
CUP_Z0 = PIVOT_Z + 14.0                     # the cup's back
CUP_FLOOR = 3.0
RIM_Z = CUP_Z0 + CUP_H
RESIN_TOP = RIM_Z - 1.0                     # clear epoxy, poured to a millimetre under the rim
RESIN_OVER = 10.0                           # over the LEDs: their light blurs a little, and the resin is thick enough
BOARD_FRONT = RESIN_TOP - RESIN_OVER
BOARD_DZ = BOARD_FRONT - step.BOARD_Z       # the step light's board frame to this one
CABLE_HOLES = [(-9.0, 9.0), (9.0, 9.0)]     # IN, OUT: through the cup's floor, beside the tab
CABLE_D = 6.6                               # H05RN-F 3G0.75: rubber, for under water
CABLE_AWG = "18"
WASHER = (50.0, 14.0, 3.0)                  # M12 penny washers: OD, ID, thickness, A2 stainless
WASHER_MAX = int((POCKET_H - FLOOR_T - 0.5) // WASHER[2])

# ================================================================= the box (the eave lights')
ENTRIES = ["Vent", "12 V in", "The chain", "Spare", "Spare", "Spare", "Spare"]
ENTRY = {"supply": 1, "chain": 2}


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


def yz_hull(pts_r, x0, x1):
    """A plate in YZ from x0 to x1: the hull of circles (y, z, r)."""
    cs = CrossSection.batch_hull([CrossSection.circle(r, 48).translate((y, z)) for y, z, r in pts_r])
    return cs.extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))


def tilt(m, deg=None):
    """Lean a part of the cup toward -Y about the knuckle's axis."""
    a = TILT if deg is None else deg
    return m.translate((0, 0, -PIVOT_Z)).rotate((a, 0, 0)).translate((0, 0, PIVOT_Z))


def tilt_pt(p, deg=None):
    a = math.radians(TILT if deg is None else deg)
    x, y, z = p[0], p[1], p[2] - PIVOT_Z
    return (x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a) + PIVOT_Z)


def light_to_world(m, k):
    return m.translate((LIGHT_XS[k], LIGHT_Y, -DEPTH))


def light_pt(p, k):
    return (p[0] + LIGHT_XS[k], p[1] + LIGHT_Y, p[2] - DEPTH)


def box_to_world(m):
    """The eave box on the post's pond side, its back on the post, glands down: box (x, y, z) -> world (x, -z, y)."""
    return m.rotate((90, 0, 0)).translate((0.0, POST_Y - POST[0] / 2, BOX_Z))


def box_pt(p):
    x, y, z = p
    return (x, POST_Y - POST[0] / 2 - z, BOX_Z + y)


def each(fn):
    return lambda: union([light_to_world(fn(), k) for k in range(LIGHTS)])


# ================================================================= the light
def base():
    """A flange to stand on, the washers' pocket in its middle, six ribs between them, three bosses for the fork's
    screws. Holes through the pocket's floor and the flange let it flood: nothing under water may hold air."""
    parts = [cyl(BASE_R, 0, BASE_T), cyl(POCKET_RO, 0, POCKET_H)]
    for k in range(RIB_N):
        a = 30.0 + k * 60.0
        parts.append(box(POCKET_RO - 1, -RIB_T / 2, 0, BASE_R - 4, RIB_T / 2, BASE_T + 10).rotate((0, 0, a)))
    bosses = [polar(FORK_SCREW_R, 90.0 + k * 120.0) for k in range(FORK_SCREWS)]
    for x, y in bosses:
        parts.append(cyl(4.6, 0, POCKET_H, x, y, 32) + box(-3, -3, 0, 3, 3, POCKET_H).translate((x * 0.85, y * 0.85, 0)))
    b = union(parts)
    cuts = [cyl(POCKET_R, FLOOR_T, POCKET_H + 1)]
    for x, y in bosses:
        cuts.append(cyl(2.8, POCKET_H - 8.5, POCKET_H + 1, x, y, 24))           # M4 heat-set inserts
    for k in range(DRAIN_N):
        cuts.append(cyl(DRAIN_R, -1, FLOOR_T + 1, *polar(17.0, 45.0 + k * 90.0), 24))
        cuts.append(cyl(DRAIN_R, -1, BASE_T + 1, *polar(46.0, 45.0 + k * 90.0), 24))
    return b - union(cuts) + cyl(POST_R, FLOOR_T - 0.01, POCKET_H - 1.0, seg=32)


def washers(n=None):
    n = washers_needed() if n is None else n
    od, idd, t = WASHER
    return union([ring(od / 2, idd / 2, FLOOR_T + k * t, FLOOR_T + (k + 1) * t - 0.05) for k in range(n)])


def fork():
    """The plate that closes the pocket, and the knuckle's two cheeks on it. Print it plate down."""
    z0, z1 = POCKET_H, POCKET_H + FORK_T
    plate = cyl(FORK_R, z0, z1)
    cheeks = [yz_hull([(-10.0, z1, 0.5), (10.0, z1, 0.5), (0.0, PIVOT_Z, KNUCKLE_R)], s * CHEEK_X - CHEEK_T / 2,
                      s * CHEEK_X + CHEEK_T / 2) for s in (-1, 1)]
    f = union([plate] + cheeks)
    cuts = [Manifold.cylinder(60, BOLT_D / 2, circular_segments=32, center=True).rotate((0, 90, 0)).translate((0, 0, PIVOT_Z))]
    for k in range(FORK_SCREWS):
        x, y = polar(FORK_SCREW_R, 90.0 + k * 120.0)
        cuts += [cyl(2.2, z0 - 1, z1 + 1, x, y, 24), cyl(4.0, z1 - 1.5, z1 + 1, x, y, 24)]
    for k in range(DRAIN_N):
        cuts.append(cyl(DRAIN_R, z0 - 1, z1 + 1, *polar(20.0, 45.0 + k * 90.0), 24))
    return f - union(cuts)


def fork_screws():
    out = []
    for k in range(FORK_SCREWS):
        x, y = polar(FORK_SCREW_R, 90.0 + k * 120.0)
        top = POCKET_H + FORK_T - 1.5
        out += [cyl(3.5, top, top + 2.2, x, y, 24), cyl(1.9, top - 10.0, top, x, y, 16)]
    return union(out)


def inserts():
    out = []
    for k in range(FORK_SCREWS):
        x, y = polar(FORK_SCREW_R, 90.0 + k * 120.0)
        out.append(ring(2.9, 2.0, POCKET_H - 8.1, POCKET_H - 0.1, seg=24).translate((x, y, 0)))
    return union(out)


def _cup():
    """The cup, upright: a bore for the board and the resin, a floor with the cables' holes, the tab under it down to
    the knuckle. Print it rim up."""
    c = cyl(CUP_RO, CUP_Z0, RIM_Z) - cyl(CUP_RI, CUP_Z0 + CUP_FLOOR, RIM_Z + 1)
    c += yz_hull([(-9.0, CUP_Z0 + 0.5, 0.5), (9.0, CUP_Z0 + 0.5, 0.5), (0.0, PIVOT_Z, KNUCKLE_R)], -TAB_T / 2, TAB_T / 2)
    for x, y, _ in step.BOARD_HOLES:
        c += cyl(2.3, CUP_Z0 + 1, BOARD_FRONT - step.BOARD_T, x, y, 24)
    cuts = [Manifold.cylinder(60, BOLT_D / 2, circular_segments=32, center=True).rotate((0, 90, 0)).translate((0, 0, PIVOT_Z))]
    for x, y, _ in step.BOARD_HOLES:
        cuts.append(cyl(0.85, BOARD_FRONT - step.BOARD_T - 6, BOARD_FRONT, x, y, 16))
    for x, y in CABLE_HOLES:
        cuts.append(cyl(CABLE_D / 2 + 0.3, CUP_Z0 - 1, CUP_Z0 + CUP_FLOOR + 1, x, y, 32))
    cuts.append(ring(CUP_RI + 0.6, CUP_RI - 0.01, RIM_Z - 4, RIM_Z - 2.5))    # a key ring: the resin can't push out
    return c - union(cuts)


def _resin():
    """The clear epoxy: the bore from the floor to a millimetre under the rim, round everything in it."""
    r = cyl(CUP_RI, CUP_Z0 + CUP_FLOOR, RESIN_TOP) + ring(CUP_RI + 0.6, CUP_RI - 0.5, RIM_Z - 4, RIM_Z - 2.5)
    return r - union([_cup(), _pcb(), _leds("white"), _leds("amber"), _back(), _pads(), _board_screws(), _tails()])


def _b(m):
    return m.translate((0, 0, BOARD_DZ))


def _pcb():
    return _b(step.pcb())


def _leds(kind):
    return _b(step.leds(kind))


def _back():
    return _b(step.back_parts())


def _pads():
    return _b(step.pads())


def _board_screws():
    return _b(step.board_screws())


def _tails():
    """IN and OUT: in through the floor, the jacket stripped back inside so the resin seals round the cores, up the
    bore's side to the pads."""
    out = []
    pad_z = BOARD_FRONT + 0.3
    for (hx, hy), px in zip(CABLE_HOLES, (-3.75, 3.75)):
        out.append(wire([(hx, hy, CUP_Z0 - 25.0), (hx, hy, CUP_Z0 + CUP_FLOOR + 3.0)], CABLE_D / 2, 16))
        for dx in (-2.5, 0.0, 2.5):
            out.append(wire([(hx, hy, CUP_Z0 + CUP_FLOOR + 2.0), (hx * 1.35 + dx * 0.4, 14.0, BOARD_FRONT - 6.0),
                             (px * 1.6 + dx, 12.5, pad_z + 1.5), (px + dx, 10.5, pad_z)], 0.55, 8))
    return union(out)


def _bolt():
    shank = Manifold.cylinder(2 * CHEEK_X + CHEEK_T + 6.0, 2.5, circular_segments=24).rotate((0, 90, 0))
    head = v1.hexagon(8.0, 3.5).rotate((0, 90, 0)).translate((-3.5, 0, 0))
    x0 = -CHEEK_X - CHEEK_T / 2
    wing = (box(0, -12, -3, 4, 12, 3) + Manifold.cylinder(5, 5, circular_segments=24).rotate((0, 90, 0)))
    return (shank.translate((x0, 0, 0)) + head.translate((x0, 0, 0)) +
            wing.translate((CHEEK_X + CHEEK_T / 2, 0, 0))).translate((0, 0, PIVOT_Z))


def cup():
    return tilt(_cup())


def resin():
    return tilt(_resin())


def pcb():
    return tilt(_pcb())


def leds(kind):
    return tilt(_leds(kind))


def back_parts():
    return tilt(_back())


def pads():
    return tilt(_pads())


def board_screws():
    return tilt(_board_screws())


def tails():
    return tilt(_tails())


def bolt():
    return _bolt()


# ================================================================= the pond and the bank
def _rrect(w, h, r, z0, z1):
    r = min(r, w / 2 - 0.1, h / 2 - 0.1)
    cs = CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, CrossSection.JoinType.Round, circular_segments=48) \
        if hasattr(CrossSection, "JoinType") else CrossSection.batch_hull(
            [CrossSection.circle(r, 48).translate((sx * (w / 2 - r), sy * (h / 2 - r))) for sx in (-1, 1) for sy in (-1, 1)])
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def water_volume(grow=0.0, top_z=0.0):
    """The water, or grown by grow all round and run up to top_z, the liner's outside or a cutter."""
    L, W, D = POND
    top = _rrect(L + 2 * grow, W + 2 * grow, POND_R + grow, -DEPTH - grow, top_z)
    deep = _rrect(L - 2 * SHELF_W + 2 * grow, W - 2 * SHELF_W + 2 * grow, POND_R - SHELF_W * 0.6 + grow, -D - grow, -DEPTH + 1)
    return top + deep


def water():
    """The water's top 4 mm, drawn as its surface."""
    return water_volume() ^ box(-5000, -5000, -4.0, 5000, 5000, 0.0)


def liner():
    return water_volume(4.0, COPING[2]) - water_volume(0.0, COPING[2] + 1)


def ground():
    L, W, _ = POND
    return box(-L / 2 - 1400, -W / 2 - 1400, -900, L / 2 + 1400, POST_Y + 900, LAWN_Z) - water_volume(4.0, LAWN_Z + 1) - \
        _rrect(L + 2 * COPING[1], W + 2 * COPING[1], POND_R + COPING[1], COPING[2] - 0.01, LAWN_Z + 1)


def coping():
    L, W, _ = POND
    o, i = COPING[1], -COPING[0]
    return _rrect(L + 2 * o, W + 2 * o, POND_R + o, COPING[2], COPING[3]) - _rrect(L + 2 * i, W + 2 * i, POND_R + i,
                                                                                COPING[2] - 1, COPING[3] + 1)


def jet():
    """The fountain: a pump on the floor, its pipe, and the jet."""
    D = POND[2]
    pump = box(-70, -60, -D, 70, 60, -D + 110)
    pipe = cyl(10, -D + 110, 20.0, seg=24)
    col = Manifold.cylinder(JET_H, 9.0, 4.0, circular_segments=24).translate((0, 0, 0))
    crown = Manifold.cylinder(80, 4.0, 60.0, circular_segments=32).translate((0, 0, JET_H - 40)) - \
        Manifold.cylinder(80, 2.0, 57.0, circular_segments=32).translate((0, 0, JET_H - 39))
    return pump, pipe, col + crown


def pump():
    return jet()[0] + jet()[1]


def spray():
    return jet()[2]


def post():
    s = POST[0] / 2
    return box(-s, POST_Y - s, -500, s, POST_Y + s, POST[1])


# ================================================================= the chain
BURY_Z = LAWN_Z - 200.0                     # the cable's trench across the bank


def gland_out(entry):
    return box_pt((eave.ENTRY_X[entry], -eave.BOX_HI / 2 - eave.BOX_WALL - 22.0, eave.ENTRY_Z))


def under(k, i, deg=None):
    """Where light k's cable i (0 IN, 1 OUT) leaves its cup, in the world."""
    hx, hy = CABLE_HOLES[i]
    return light_pt(tilt_pt((hx, hy, CUP_Z0 - 25.0), deg), k)


def feed_path():
    """The box down the post, across the bank in a trench, under the coping, down the liner and along the shelf to
    the first light's IN."""
    gx, gy, gz = gland_out(ENTRY["chain"])
    ix, iy, iz = under(0, 0)
    edge = POND[1] / 2
    return [(gx, gy, gz), (gx, gy, gz - 60), (gx, POST_Y - POST[0] / 2 - 12, LAWN_Z + 60), (gx, POST_Y - 300, BURY_Z),
            (ix, edge + COPING[1] + 60, BURY_Z), (ix, edge + 40, COPING[2] - 30), (ix, edge + 6, -40),
            (ix, edge + 6, -DEPTH + 30), (ix, edge - 40, -DEPTH + 8), (ix, iy + 70, -DEPTH + 8), (ix, iy, iz)]


def jumper_path(k):
    ax, ay, az = under(k, 1)
    bx, by, bz = under(k + 1, 0)
    return [(ax, ay, az), (ax + 30, ay + 70, -DEPTH + 8), (bx - 30, by + 70, -DEPTH + 8), (bx, by, bz)]


def supply_path():
    gx, gy, gz = gland_out(ENTRY["supply"])
    return [(gx, gy, gz), (gx, gy, gz - 60), (gx, POST_Y - POST[0] / 2 - 12, LAWN_Z + 60), (gx - 200, POST_Y + 400, BURY_Z)]


def path_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def cut_m(pts, spare=0.5):
    """A cable to cut: its path, and 250 mm spare at each end, so a light can be lifted out to clean it."""
    return path_len(pts) / 1000 + spare


def feed_m():
    return cut_m(feed_path())


def jumper_m():
    return max(cut_m(jumper_path(k)) for k in range(LIGHTS - 1)) if LIGHTS > 1 else 0.0


def cables():
    return union([wire(feed_path(), CABLE_D / 2, 14)] + [wire(jumper_path(k), CABLE_D / 2, 14) for k in range(LIGHTS - 1)])


def supply_cable():
    return wire(supply_path(), 3.2, 14)


# ================================================================= the sums (the planner re-does these in JavaScript)
WHITE = 0.6                 # the evening's warm white
AMBER = 0.15                # the night's amber glow
RIPPLE_MS = 7000.0          # the ripple's period, and its depth: glow_chain.yaml's substitutions
RIPPLE_DEPTH = 0.3
WATERS = [
    {"key": "clear", "label": "Clear (a filtered pond)", "k": 0.5},
    {"key": "green", "label": "Green (some algae)", "k": 2.0},
    {"key": "murky", "label": "Murky (silt, no filter)", "k": 5.0},
]
WATER_K = WATERS[0]["k"]
WATER_KEY = WATERS[0]["key"]
EPOXY_DENSITY = 1.15        # g/ml: a clear casting epoxy
STEEL_DENSITY = 7.9         # A2 stainless
HOLD_G = 150.0              # the least it should weigh under water, g: a fountain's current, a fish, a net won't shift it
PCB_G = 4.0                 # a step board with its parts, g, and its share of the screws
CABLE_G_M = 70.0            # H05RN-F 3G0.75, g a metre in air; about half that under water, which helps (not counted)
PINS = {"data": "D0"}
DROP_M = 0.64               # a jumper is the spacing, the spare at each end, and the drop to the shelf and back


def ripple(t_ms, i, period_ms=RIPPLE_MS, depth=RIPPLE_DEPTH):
    """How bright light i is just now under the ripple: between 1 - depth and 1. firmware/packages/glow.h has the same
    sums."""
    if period_ms <= 0 or depth <= 0:
        return 1.0
    ph = t_ms / period_ms + 0.37 * i
    s = 0.5 * math.sin(2 * math.pi * ph) + 0.3 * math.sin(2 * math.pi * (2.7 * ph + 0.21 * i))
    return 1.0 - depth * (0.5 + 0.5 * s / 0.8)


def path_m(depth=DEPTH, tilt_deg=TILT):
    """The light's path through the water from the resin's face to the surface, along the cup's axis, m."""
    face = tilt_pt((0, 0, RESIN_TOP), tilt_deg)[2] - DEPTH          # the face's height in the world, at this depth
    under = max(0.0, depth - (face + DEPTH))
    return under / 1000 / max(math.cos(math.radians(tilt_deg)), 0.05)


def volumes():
    """The parts' volumes, ml."""
    return {"cup": _cup().volume() / 1000, "base": base().volume() / 1000, "fork": fork().volume() / 1000,
            "resin": _resin().volume() / 1000, "washer": washers(1).volume() / 1000}


VOL = None


def vols():
    global VOL
    if VOL is None:
        VOL = volumes()
    return VOL


def ballast(n_washers=None, hold=HOLD_G, v=None):
    """What a light weighs under water, g, without washers and with them; how many it needs."""
    v = vols() if v is None else v
    asa = v1.ASA_DENSITY
    dry = (v["cup"] + v["base"] + v["fork"]) * (asa - 1) + v["resin"] * (EPOXY_DENSITY - 1) + PCB_G * 0.6
    each_w = v["washer"] * (STEEL_DENSITY - 1)
    need = max(0, math.ceil((hold - dry) / each_w))
    n = need if n_washers is None else n_washers
    return {"bare_g": dry, "washer_g": each_w, "need": need, "n": n, "wet_g": dry + n * each_w,
            "air_g": (v["cup"] + v["base"] + v["fork"]) * asa + v["resin"] * EPOXY_DENSITY + PCB_G +
            n * v["washer"] * STEEL_DENSITY, "ok": n <= WASHER_MAX and dry + n * each_w >= hold}


def washers_needed():
    return ballast()["need"]


def pond_plan(n=LIGHTS, spacing=SPACING / 1000, feed=None, awg=CABLE_AWG, white=WHITE, amber=AMBER, depth=DEPTH,
              tilt_deg=TILT, k=WATER_K, v=None):
    """The chain's volts (the step light's chain_plan()), the watts, the light that reaches the surface, the resin and
    the ballast."""
    feed = feed_m() if feed is None else feed
    jump = spacing + DROP_M
    c = step.chain_plan(n=n, feed=feed, jump=jump, awg=awg, walk=white, glow=amber)
    pm = path_m(depth, tilt_deg)
    t = math.exp(-k * pm)
    b = ballast(v=v)
    v = vols() if v is None else v
    return {"volts": c["volts"], "v_last": c["v_last"], "head_min": c["head_min"], "ok": c["ok"], "amps": c["amps"],
            "f1_ok": c["f1_ok"], "full_w": c["full_w"], "white_w": c["walk_w"], "amber_w": c["glow_w"],
            "idle_w": c["idle_w"], "lm_white": c["lm_white"], "lm_amber": c["lm_amber"], "jump": jump, "feed": feed,
            "path": pm, "through": t, "lm_out": c["lm_white"] * t, "resin_ml": v["resin"], "resin_all": v["resin"] * n,
            "washers": b["need"], "wet_g": b["wet_g"], "bare_g": b["bare_g"], "ballast_ok": b["ok"],
            "feed_ok": c["feed_ok"], "tilt_ok": 0 <= tilt_deg <= MAX_TILT}


# ================================================================= the parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, light=None, tilts=False):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["light"], p["tilts"] = light, tilts
    return p


def B(fn):
    return lambda: box_to_world(fn())


EX_UP = (0, 0, 90)
EX_BOX, EX_LID = (0, -110, 0), (0, -220, 0)


def build_parts():
    pl = pond_plan()
    b = ballast()
    P = [
        part("ground", "Bank", ground, "soil", (0, 0, 0), "context", "The ground round the pond."),
        part("lawn", "Lawn", lambda: box(-POND[0] / 2 - 1400, -POND[1] / 2 - 1400, LAWN_Z - 1, POND[0] / 2 + 1400,
                                         POST_Y + 900, LAWN_Z) - _rrect(POND[0] + 2 * COPING[1], POND[1] + 2 * COPING[1],
                                                                        POND_R + COPING[1], LAWN_Z - 5, LAWN_Z + 5),
             "lawn", (0, 0, 0), "context", "Lawn."),
        part("liner", "Liner", liner, "liner", (0, 0, 0), "context", "EPDM pond liner, on a shelf round the edge."),
        part("coping", "Coping", coping, "stone", (0, 0, 0), "context", "Coping stones, over the liner's edge."),
        part("water", "Water", water, "water", (0, 0, 0), "context", "The surface."),
        part("pump", "Fountain pump", pump, "pump", (0, 0, 0), "context", "A fountain pump on the floor."),
        part("spray", "The jet", spray, "spray", (0, 0, 0), "context", f"A jet {JET_H / 1000:.2f} m high."),
        part("post", "Post", post, "wood", (0, 0, 0), "context", "A 70 mm post on the bank, for the box."),
    ]
    for k in range(LIGHTS):
        P += [
            part(f"white_{k}", "Warm-white LEDs", lambda k=k: light_to_world(leds("white"), k), "led", EX_UP, "bought",
                 f"Six 2835s, 2700 K: ≈{pl['lm_white']:.0f} lm at full.", "board", glow=2.0, light=k, tilts=True),
            part(f"amber_{k}", "Amber LEDs", lambda k=k: light_to_world(leds("amber"), k), "led_amber", EX_UP, "bought",
                 f"Four 2835s, 590 nm: the night glow, ≈{pl['lm_amber']:.0f} lm at full.", "board", glow=2.0, light=k,
                 tilts=True),
            part(f"resin_{k}", "Clear epoxy", lambda k=k: light_to_world(resin(), k), "resin", (0, 0, 0), "bought",
                 f"≈{pl['resin_ml']:.0f} ml a light, {RESIN_OVER:.0f} mm over the LEDs: the board cast solid.", "resin",
                 glow=0.6, light=k, tilts=True),
            part(f"cup_{k}", "Cup", lambda k=k: light_to_world(cup(), k), "printed", (0, 0, 0), "printed",
                 "Holds the board and the resin; its tab hangs on the knuckle. Print rim up, solid.", "cup", light=k,
                 tilts=True),
            part(f"boards_{k}", "Step board", lambda k=k: light_to_world(pcb(), k), "pcb", EX_UP, "made",
                 "The step light's 28 mm board: a WS2811 and ten LEDs, one pixel a light. Made from ../step-light/board.",
                 "board", light=k, tilts=True),
            part(f"board_back_{k}", "Board parts", lambda k=k: light_to_world(back_parts() + pads() + board_screws(), k),
                 "module", EX_UP, "made", "The WS2811, the SS14, the resistors and the capacitor, on the back.", "board",
                 light=k, tilts=True),
            part(f"tails_{k}", "Cable ends", lambda k=k: light_to_world(tails(), k), "cable", EX_UP, "bought",
                 "IN and OUT: the jacket stripped back inside, so the resin seals round the cores.", "board", light=k,
                 tilts=True),
        ]
    P += [
        part("forks", "Forks", each(fork), "printed", (0, 0, 40), "printed",
             f"The knuckle's cheeks on a plate that closes the washers' pocket; tilts 0 to {MAX_TILT:.0f}°. "
             "Print plate down, solid.", "fork"),
        part("bolts", "M5 × 30 bolts and wing nuts", each(bolt), "steel", (0, 0, 40), "bought",
             f"Stainless: the knuckle. Set the tilt, then tighten by hand. {TILT:.0f}° here.", "fork"),
        part("fork_screws", "M4 × 10 screws", each(fork_screws), "steel", (0, 0, 40), "bought",
             "Stainless, three a fork, into the base's inserts.", "fork"),
        part("bases", "Bases", each(base), "printed", (0, 0, 0), "printed",
             "A wide flange, the washers' pocket and six ribs; holes let it flood. Print flat, solid.", "base"),
        part("inserts", "M4 heat-set inserts", each(inserts), "brass", (0, 0, 0), "bought", "Three in each base's bosses.",
             "base"),
        part("washers", "Penny washers", each(washers), "steel", (0, 0, 20), "bought",
             f"M12 × 50 mm A2 stainless, {b['need']} a light: it weighs ≈{b['wet_g']:.0f} g under water.", "base"),
        part("cables", "Feed and jumpers", cables, "cable", (0, 0, 0), "bought",
             f"H05RN-F 3G0.75 rubber cable: a {feed_m():.1f} m feed from the box, {LIGHTS - 1} jumpers of "
             f"{jumper_m():.1f} m.", "cables"),
        part("box", "Controller box", B(eave.box_body), "printed_white", (0, 0, 0), "printed",
             "The eave lights' box, on a post on the bank. Print back down.", "box"),
        part("gasket", "Rim seal, 2 mm cord", B(eave.gasket), "rubber", EX_BOX, "bought",
             f"{eave.groove_len():.0f} mm of 2 mm silicone cord.", "lid"),
        part("lid", "Box lid", B(eave.lid), "printed_white", EX_LID, "printed", "The eave lights' lid. Print face down.", "lid"),
        part("lid_screws", "M3 × 10 screws", B(eave.box_screws), "steel", EX_LID, "bought", "Stainless.", "lid"),
        part("board", "V2 control board", B(eave.board), "pcb", EX_BOX, "made",
             "Fitted for bullets (JP1 on 1-2, 12 V to J2): J2 drives the chain.", "board_v2"),
        part("board_parts", "Board parts", B(eave.board_parts), "module", EX_BOX, "made", "The V2 board's parts.", "board_v2"),
        part("xiao", "XIAO ESP32-C6", B(eave.board_xiao), "pcb_black", EX_BOX, "bought",
             "Runs the schedule and the ripple itself, on its own clock.", "board_v2"),
        part("box_inserts", "M3 heat-set inserts", B(eave.box_inserts), "brass", (0, 0, 0), "bought", "In the rim.", "box"),
        part("wagos", "WAGO 221-415 × 2", B(eave.wagos), "wago", EX_BOX, "bought", "12 V and GND.", "box"),
        part("fuses", "ATM inline fuse holder", B(eave.fuses), "fuse", EX_BOX, "bought", "1 A for the board and the chain.", "box"),
        part("box_glands", "Cable glands and plugs", B(eave.glands), "nylon", (0, 0, 0), "bought",
             "1/4 in NPT: 12 V in and the chain; plugs in the spares.", "box"),
        part("vent", "M12 × 1.5 breather vent", B(eave.vent), "nylon", (0, 0, 0), "bought", "Lets the box breathe.", "box"),
        part("supply_cable", "12 V in", supply_cable, "cable_feed", (0, 0, 0), "bought",
             "From a 12 V supply on an RCD (GFCI) socket, or the yard's 12 V run.", "power"),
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
    pl = pond_plan()
    b = ballast()
    cp, bs, fk = _cup(), base(), fork()
    inside = {"board": _pcb(), "LEDs": _leds("white") + _leds("amber"), "back parts": _back(), "pads": _pads()}
    for name, m in inside.items():
        v = vol(cp ^ m)
        if v > 0.05:
            bad.append(f"cup: the {name} runs into it ({v:.2f} mm³)")
    top = (_leds("white") + _leds("amber")).bounding_box()[5]
    if RESIN_TOP - top < 6.0:
        bad.append(f"resin: only {RESIN_TOP - top:.1f} mm over the LEDs")
    for x, y in CABLE_HOLES:
        if abs(x) - CABLE_D / 2 - 0.3 < TAB_T / 2 + 0.4:
            bad.append("cup: a cable's hole runs into the tab")
        if math.hypot(x, y) + CABLE_D / 2 + 0.3 > CUP_RI - 0.3:
            bad.append("cup: a cable's hole isn't inside the bore")
    if vol(bs ^ fk) > 0.05:
        bad.append(f"fork: it runs into the base ({vol(bs ^ fk):.2f} mm³)")
    if vol(bs ^ washers(WASHER_MAX)) > 0.05:
        bad.append(f"base: {WASHER_MAX} washers don't fit its pocket")
    if vol(fk ^ washers(WASHER_MAX)) > 0.05:
        bad.append(f"fork: it sits on the top washer ({vol(fk ^ washers(WASHER_MAX)):.2f} mm³)")
    bl = _bolt()
    for deg in (0.0, MAX_TILT / 2, MAX_TILT, -10.0):
        c = tilt(cp, deg)
        for name, m in (("fork", fk), ("base", bs), ("fork screws", fork_screws())):
            v = vol(c ^ m)
            if v > 0.5:
                bad.append(f"tilt {deg:.0f}°: the cup runs into the {name} ({v:.1f} mm³)")
        v = vol((c - Manifold.cylinder(60, BOLT_D / 2, circular_segments=32, center=True).rotate((0, 90, 0))
                 .translate((0, 0, PIVOT_Z))) ^ bl)
        if v > 0.5:
            bad.append(f"tilt {deg:.0f}°: the cup runs into the bolt or wing nut ({v:.1f} mm³)")
    if not 0 <= TILT <= MAX_TILT:
        bad.append(f"tilt: {TILT:.0f}° is outside 0 to {MAX_TILT:.0f}°")
    if not b["ok"]:
        bad.append(f"ballast: it needs {b['need']} washers, and the pocket takes {WASHER_MAX}")
    # the shelf: each light on it, clear of the wall and of the next
    edge = POND[1] / 2
    for k in range(LIGHTS):
        lo = light_to_world(bs, k).bounding_box()
        if lo[4] > edge - 10 or lo[1] < edge - SHELF_W + 10:
            bad.append(f"light {k + 1}: its base isn't on the shelf")
            break
        if abs(LIGHT_XS[k]) + BASE_R > POND[0] / 2 - POND_R * 0.3:
            bad.append(f"light {k + 1}: it's past the shelf's straight, into the corner")
    if SPACING < 2 * BASE_R + 20:
        bad.append(f"spacing: {SPACING:.0f} mm is closer than the bases allow")
    face = tilt_pt((0, 0, RESIN_TOP))[2] - DEPTH
    if face > -40:
        bad.append(f"depth: the lights' faces are only {-face:.0f} mm under the surface")
    if not pl["ok"]:
        bad.append(f"chain: the last light gets {pl['v_last']:.2f} V; its LEDs run out of headroom ({pl['head_min']:.2f} V)")
    if not pl["f1_ok"]:
        bad.append(f"chain: {pl['amps']:.2f} A is more than the V2 board's polyfuse holds")
    if not pl["feed_ok"]:
        bad.append(f"feed: {feed_m():.1f} m from the box to the first light is long for the data line")
    v = vol(light_to_world(union([cp, bs, fk]), 0) ^ liner())
    if v > 1.0:
        bad.append(f"light 1: it runs into the liner ({v:.0f} mm³)")
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "pond_planner.html", "guide": "pond_build_guide.html", "viewer": "pond_light_viewer.html"}
PRINTED = {"cup": _cup, "base": base, "fork": fork, "box": eave.box_body, "lid": eave.lid}


def printed_count():
    return {"cup": LIGHTS, "base": LIGHTS, "fork": LIGHTS, "box": 1, "lid": 1}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = pond_plan()
    n = printed_count()
    total_g = sum(grams(f()) * n[k] for k, f in PRINTED.items())
    return [
        ("Pond", f"{LIGHTS} lights on a shelf {DEPTH:.0f} mm down, {SPACING / 1000:g} m apart, tilted {TILT:g}° at the "
                 "jet · a 3 × 2 m pond"),
        ("Light", f"The step board cast in clear epoxy: six 2700 K LEDs (≈{pl['lm_white']:.0f} lm) and four amber "
                  f"(≈{pl['lm_amber']:.0f} lm) a light · ≈{pl['through'] * 100:.0f} % reaches the surface in clear water"),
        ("Ballast", f"{pl['washers']} stainless penny washers a light · ≈{pl['wet_g']:.0f} g under water"),
        ("Chain", f"A {feed_m():.1f} m feed, {jumper_m():.1f} m jumpers, rubber 3G0.75 · {pl['v_last']:.2f} V at the last "
                  "light"),
        ("Power", f"{pl['full_w']:.1f} W all full · ≈{pl['white_w']:.1f} W of an evening · ≈{pl['amber_w']:.1f} W glowing "
                  "at night · 12 V only in the water"),
        ("Control", "V2 board in the eave lights' box on a post · ESPHome over Thread · White and Amber lights · dusk, "
                    "lights-off and dawn on its own clock · Ripple"),
        ("Print", f"≈{total_g / 1000:.2f} kg ASA, solid · ≈{pl['resin_all']:.0f} ml of epoxy in all · no supports"),
    ]


def write_viewer(parts, path):
    face = [tilt_pt((0, 0, RESIN_TOP), 0.0)]
    model = {
        "lights": [{"pivot": light_pt((0, 0, PIVOT_Z), k), "face": light_pt((0, 0, RESIN_TOP + 2), k)} for k in range(LIGHTS)],
        "tilt": TILT, "max_tilt": MAX_TILT, "white": WHITE, "amber": AMBER, "ripple_ms": RIPPLE_MS,
        "ripple_depth": RIPPLE_DEPTH, "jet": [0, 0, JET_H], "face0": face[0],
        "views": {"pond": [[-1700, -2300, 1250], [0, 600, -280]],
                  "light": [[LIGHT_XS[0] + 330, LIGHT_Y - 520, -DEPTH + 200], [LIGHT_XS[0], LIGHT_Y, -DEPTH + 60]],
                  "section": [[LIGHT_XS[0] + 420, LIGHT_Y - 150, -DEPTH + 110], [LIGHT_XS[0], LIGHT_Y - 10, -DEPTH + 55]],
                  "box": [[-500, POST_Y - 1100, 1000], [0, POST_Y, BOX_Z - 150]],
                  "night": [[0, -POND[1] / 2 - 2600, 900], [0, 300, 150]]},
        "cut_x": LIGHT_XS[0], "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(parts[key].volume() / 1000 * ASA_DENSITY, 1) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "light", "tilts")}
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
COLORS = {"printed": "#3b3e40", "printed_white": "#ebe8e1", "resin": "#dfeef0", "led": "#ffe6b0", "led_amber": "#ffb347",
          "steel": "#9aa0a6", "cable": "#26282a", "cable_feed": "#3b3f44", "rubber": "#151515", "pcb": "#1f5a40",
          "pcb_black": "#1d1f1e", "module": "#2d4a6b", "brass": "#c9a24a", "wago": "#e9ecef", "fuse": "#c2352b",
          "nylon": "#202020", "lawn": "#6f8f4e", "soil": "#7a6a55", "liner": "#4a4d45", "stone": "#b9b2a5",
          "water": "#5f8fa0", "pump": "#2b2d2e", "spray": "#e8f2f6", "wood": "#a7835e"}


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

    skip = ("inserts", "lid_screws", "box_inserts", "ground")
    scene = [(parts[p["key"]], p["mat"], 0.35 if p["mat"] in ("water", "resin") else (0.6 if p["mat"] == "spray" else 1))
             for p in PARTS if p["key"] not in skip]
    shot("pond", scene, [(-1700, -2300, 1250), (0, 600, -280), (0, 0, 1)], size=(1500, 1000))
    # a section through the first light, across the shelf
    x0 = LIGHT_XS[0]
    cut = box(x0, -3000, -2000, x0 + 3000, 3000, 2000)        # the half nearer the camera goes
    sec = []
    for key, mat in (("liner", "liner"), ("coping", "stone"), ("cup_0", "printed"), ("resin_0", "resin"), ("boards_0", "pcb"),
                     ("board_back_0", "module"), ("white_0", "led"), ("amber_0", "led_amber"), ("tails_0", "cable"),
                     ("forks", "printed"), ("bases", "printed"), ("washers", "steel"), ("bolts", "steel"),
                     ("cables", "cable")):
        sec.append((parts[key] - cut, mat, 0.55 if mat == "resin" else 1))
    sec.append((parts["water"] - cut, "water", 0.3))
    sec.append((ground() - cut - box(-5000, -5000, -2000, 5000, POND[1] / 2 - 200, 2000), "soil", 1))
    shot("section", sec, [(x0 + 420, LIGHT_Y - 150, -DEPTH + 110), (x0, LIGHT_Y - 10, -DEPTH + 55), (0, 0, 1)], size=(1300, 950))
    one = [(cup(), "printed", 1), (resin(), "resin", 0.45), (pcb(), "pcb", 1), (leds("white"), "led", 1),
           (leds("amber"), "led_amber", 1), (back_parts(), "module", 1), (tails(), "cable", 1), (fork(), "printed", 1),
           (base(), "printed", 1), (bolt(), "steel", 1), (fork_screws(), "steel", 1)]
    shot("light", one, [(260, -330, 210), (0, -20, 55), (0, 0, 1)], size=(1100, 1000))
    ex = []
    for m, mat, dz in ((_cup(), "printed", 90), (_resin(), "resin", 160), (_pcb(), "pcb", 120), (_leds("white"), "led", 120),
                       (_leds("amber"), "led_amber", 120), (_back(), "module", 120), (_bolt(), "steel", 30),
                       (fork(), "printed", 30), (fork_screws(), "steel", 45), (washers(), "steel", 12), (base(), "printed", 0)):
        ex.append((m.translate((0, 0, dz)), mat, 0.5 if mat == "resin" else 1))
    shot("parts", ex, [(300, -360, 230), (0, 0, 90), (0, 0, 1)], size=(1100, 1150))
    bank = [(parts[k], m, 1) for k, m in (("post", "wood"), ("box", "printed_white"), ("lid", "printed_white"),
                                          ("box_glands", "nylon"), ("vent", "nylon"), ("cables", "cable"),
                                          ("supply_cable", "cable_feed"), ("coping", "stone"), ("lawn", "lawn"),
                                          ("liner", "liner"))]
    bank.append((parts["water"], "water", 0.5))
    shot("box", bank, [(-500, POST_Y - 1100, 1000), (0, POST_Y, BOX_Z - 150), (0, 0, 1)], size=(1100, 1000))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")
SOLID = {"sparse_infill_density": "100%"}      # no air inside a part that goes under water


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def fit_plates():
    """PLA, before the set: one light's cup, base and fork. Try the bolt, the board, the washers and the tilt."""
    return [("1 Fit check - cup, base and fork",
             [("Cup", flat(_cup()), SOLID), ("Base", flat(base()), SOLID),
              ("Fork", flat(fork()), SOLID)])]


def asa_plates():
    plates = [("1 Pond light - box", [("Box", flat(eave.box_body()))]),
              ("2 Pond light - lid", [("Lid", flat(eave.lid().rotate((180, 0, 0))))])]
    for k in range(0, LIGHTS, 4):                 # four bases fill a plate; four forks and cups another
        ks = range(k, min(k + 4, LIGHTS))
        name = f"{ks[0] + 1} to {ks[-1] + 1}" if len(ks) > 1 else f"{ks[0] + 1}"
        plates.append((f"{len(plates) + 1} Pond light - bases {name}", [(f"Base {j + 1}", flat(base()), SOLID) for j in ks]))
        plates.append((f"{len(plates) + 1} Pond light - forks and cups {name}",
                       [(f"Fork {j + 1}", flat(fork()), SOLID) for j in ks] + [(f"Cup {j + 1}", flat(_cup()), SOLID) for j in ks]))
    return plates


# ================================================================= planner
def write_planner(path):
    pl = pond_plan()
    v = vols()
    b = ballast()
    plan = {"supply_v": step.SUPPLY_V, "bridge_v": step.BRIDGE_V, "d1_v": step.D1_V, "ch_ma": step.CH_MA,
            "idle_ma": step.IDLE_MA, "strings": step.STRINGS, "out_min_v": step.OUT_MIN_V, "awg": step.AWG_OHM_M,
            "f1_hold_a": step.F1_HOLD_A, "board_w": step.BOARD_W, "feed_max_m": step.FEED_MAX_M, "waters": WATERS,
            "vols": v, "asa": ASA_DENSITY, "epoxy": EPOXY_DENSITY, "steel": STEEL_DENSITY, "hold_g": HOLD_G,
            "pcb_g": PCB_G, "washer_max": WASHER_MAX, "max_tilt": MAX_TILT, "pivot_z": PIVOT_Z, "resin_top": RESIN_TOP,
            "drop": DROP_M, "ripple_ms": RIPPLE_MS, "ripple_depth": RIPPLE_DEPTH, "pins": PINS,
            "defaults": {"n": LIGHTS, "spacing": SPACING / 1000, "feed": round(feed_m(), 1), "awg": CABLE_AWG,
                         "white": WHITE, "amber": AMBER, "depth": DEPTH, "tilt": TILT, "water": WATER_KEY},
            "check": {"v_last": round(pl["v_last"], 4), "lm_out": round(pl["lm_out"], 3), "washers": b["need"]}}
    tpl = open(os.path.join(HERE, "pond_planner_template.html")).read()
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


BOM_SECTIONS = (("light", "Each pond light"), ("board", "Each step board"), ("pond", "The pond"), ("control", "The controller"))


def write_bom():
    rows = bom_rows()
    n = printed_count()
    pl = pond_plan()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Pond light: bill of materials", "",
          f"Generated by `pond_light.py` from `bom.csv` and the model, for {LIGHTS} lights.",
          "Prices are rough (US dollars, 2026-12-08). \"Each\" rows are per pond light: multiply by the lights.", "",
          "## Printed (ASA, solid)", "", "| Part | Qty | ASA each |", "| --- | ---: | ---: |"]
    md += [f"| {k.capitalize()} | {n[k]} | {grams(f()):.0f} g |" for k, f in PRINTED.items()]
    md += ["", f"Clear epoxy: ≈{pl['resin_ml']:.0f} ml a light, {pl['resin_all']:.0f} ml in all; mix 20 % more. "
           f"Washers: {pl['washers']} a light.", "", "Weights are for solid parts; the README has the sliced time and weight.", ""]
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
    pl = pond_plan()
    b = ballast()
    v = vols()
    vs = ", ".join(f"{x:.2f}" for x in pl["volts"])
    print(f"  {LIGHTS} lights at x {', '.join(f'{x:.0f}' for x in LIGHT_XS)}; feed {feed_m():.2f} m, jumpers {jumper_m():.2f} m "
          f"(the sums use {pl['jump']:.2f}); volts {vs}; {pl['head_min']:.2f} V to spare", file=sys.stderr)
    print(f"  {pl['full_w']:.1f} W full, {pl['white_w']:.1f} W white, {pl['amber_w']:.1f} W amber; {pl['path'] * 1000:.0f} mm "
          f"of water to the surface, {pl['through'] * 100:.0f} % through, {pl['lm_out']:.0f} lm out", file=sys.stderr)
    print(f"  cup {v['cup']:.1f} ml, base {v['base']:.1f}, fork {v['fork']:.1f}, resin {v['resin']:.1f}, washer "
          f"{v['washer']:.2f}; bare {b['bare_g']:.1f} g wet, {b['washer_g']:.1f} g a washer, {b['need']} washers -> "
          f"{b['wet_g']:.0f} g wet, {b['air_g']:.0f} g in air", file=sys.stderr)


if __name__ == "__main__":
    summary()
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "pond_light_viewer.html"))
    write_planner(os.path.join(OUT, "pond_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "pond_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "pond_light_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    sys.path.insert(0, HERE)            # this folder's build_guide, not the eave lights'
    sys.modules.pop("build_guide", None)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "pond_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "pond_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
