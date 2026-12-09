"""
Paver light - concept model.

A light set flush in a path's paving: a printed brick the size of one paver, 198 × 98 × 60 mm, that takes a paver's
place in the bond. Its top is ribbed underneath like a hollow paver and stands on the same sand bed. In its middle is a
sealed cup: a 64 mm round of 6 mm toughened glass on an O-ring, held flush by a printed bezel on four screws (the well
light's seal, smaller). Under the glass is the step light's board (a WS2811, six warm-white LEDs and four amber) behind
an opal disc, so each paver light is one pixel. The lights chain along the path, IN and OUT through two glands in the
cup's floor, the cable in a conduit under the bedding.

The control is the eave lights' box on the house wall at the path's head, with the V2 board fitted for bullets: J2
drives the chain. Home Assistant sees two lights, White and Amber, through ESPHome over Thread, and the box keeps a
schedule on its own clock: white from dusk until lights-off, then an amber glow until dawn.

Printed (ASA; PLA first to check the fits):
  brick    - the paver: its top, its walls and ribs, and the cup. Print it upright, the ribs on the bed.
  bezel    - clamps the glass, flush with the top. Print it top face down.
  carrier  - a ring on three ribs in the cup: the opal disc on it, the board under it. Print it flat.
  box, lid - the eave lights' own.
Bought: the glass, an O-ring and a gasket, an opal disc, the step boards (made from ../step-light/board), glands,
cable and conduit, the V2 board and the eave lights' box parts. See bom.csv.

Parametric: the path.
    ../../.venv/bin/python paver_light.py                          # six lights, 1.0 m apart
    ../../.venv/bin/python paver_light.py --lights 8 --spacing 1.4 # a longer path
    ../../.venv/bin/python paver_light.py --quick                  # checks only

Frames: "world": Z up, the paving's top at z = 0. The path runs along +X from the house wall's face at x = 0, the
pavers in stretcher bond, their long sides along X. "light": one paver light's own frame, its origin at the middle of
its top face, X along its length; light_to_world() places it. "box": the eave lights' box frame; box_to_world() puts it
on the house wall.

Run:   ../../.venv/bin/python paver_light.py  ->  out/paver_light_viewer.html, out/path_planner.html,
       out/paver_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
The step board comes first: cd ../step-light/board && npm run build (the step light's model reads its outline).
"""
import json
import math
import os
import sys

import numpy as np
from manifold3d import Manifold, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
V1_DIR = os.path.normpath(os.path.join(HERE, "..", "spotlight-v1"))
V2_DIR = os.path.normpath(os.path.join(HERE, "..", "spotlight-v2"))
EAVE_DIR = os.path.normpath(os.path.join(HERE, "..", "eave-lights"))
STEP_DIR = os.path.normpath(os.path.join(HERE, "..", "step-light"))
WELL_DIR = os.path.normpath(os.path.join(HERE, "..", "well-light"))
sys.path[:0] = [V1_DIR, V2_DIR, EAVE_DIR, STEP_DIR, WELL_DIR]
import spotlight as v1  # noqa: E402  shapes, the gland, the viewer payload and the print-file writer
import eave_lights as eave  # noqa: E402  the controller box, its lid, the board's place in it, the glands
import step_light as step  # noqa: E402  the step board, and the chain's sums
import well_light as well  # noqa: E402  the walk-over sums (plate_stress), the glass's numbers
from spotlight import box, poly, wire  # noqa: E402

SEG = 96


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the path (world frame)
LIGHTS = _arg("--lights", 6)
SPACING = _arg("--spacing", 1.0) * 1000     # centre to centre, a whole number of pavers' lengths
PAVER = (198.0, 98.0, 60.0)                 # a 200 × 100 × 60 mm clay or concrete paver, less a 2 mm joint
PITCH = (200.0, 100.0)
PATH_W = 1200.0
FIRST_X = 600.0                             # the first light's centre, from the wall
LIGHT_ROW = 1                               # the row the lights are in: the second from the path's edge
SAND_T, BASE_T = 30.0, 100.0                # the bedding sand, and the sub-base
WALL_T = 250.0                              # the house wall


def _snap(x):
    """A paver's centre in the lights' row (stretcher bond: odd rows start half a paver in)."""
    off = PITCH[0] / 2 if LIGHT_ROW % 2 else 0.0
    return off + PITCH[0] / 2 + round((x - off - PITCH[0] / 2) / PITCH[0]) * PITCH[0]


LIGHT_Y = LIGHT_ROW * PITCH[1] + PITCH[1] / 2 - 1.0
LIGHT_XS = [_snap(FIRST_X + k * SPACING) for k in range(LIGHTS)]
PATH_L = LIGHT_XS[-1] + 800.0

# ================================================================= one paver light (light frame, mm)
TOP_T, SHELL_T, RIB_T = 5.0, 3.0, 2.5       # the brick's top, its walls, its ribs
BEVEL = 3.0                                 # the top edges' chamfer, as a paver's
RIBS_X = (66.0,)                            # cross ribs at +-66; a rib along the middle from the cup to each end
GLASS_R, GLASS_T = 32.0, 6.0                # a 64 mm round of 6 mm toughened glass
BEZ_LIP_T, GASKET_T, GASKET_SQ = 3.0, 1.0, 0.75
SEAT_Z = -(BEZ_LIP_T + GASKET_T * GASKET_SQ + GLASS_T)
BEZ_RI, BEZ_RO = 24.0, 40.2                 # the window; the bezel's outside, in a counterbore of 40.5
CB_R = BEZ_RO + 0.3
SKIRT_RI = GLASS_R + 0.5
ORING_ID, ORING_CS = 54.0, 2.0              # a 54 x 2 mm O-ring under the glass
GROOVE_RC, GROOVE_W, GROOVE_D = 28.5, 2.6, 1.5
SCREW_R, SCREW_N = 36.4, 4                  # M3 x 8 button heads into heat-set inserts
SCREW_D, SCREW_HEAD_D, SCREW_HEAD_H = 3.2, 5.7, 1.65
INSERT_D, INSERT_L = 4.0, 5.7
BOSS_R, BOSS_Z0 = 43.0, -22.0               # solid round the seat, down to here, then a 45° cone to the cup's wall
CUP_RI, CUP_RO = 25.0, 28.0
FLOOR_T = v1.GLAND_WALL            # the glands want a 2 mm wall
FLOOR_Z = -PAVER[2] + FLOOR_T               # the cup's floor, inside
GLANDS = [(-12.5, 0.0), (12.5, 0.0)]        # IN, OUT: 1/4 in NPT glands in the floor, down into the sand
OPAL_R, OPAL_T = 15.0, 2.0                  # a 30 x 2 mm opal acrylic disc, as the step light's
AIR = 3.0                                   # between the glass and the opal disc
CAR_T = 3.0
CAR_TOP = SEAT_Z - AIR                      # the carrier's top: the opal disc sits in a recess in it
CAR_RI = 13.6
BOARD_GAP = 7.0                             # the opal disc to the LEDs, so they blur together
BOARD_FRONT = CAR_TOP - OPAL_T - BOARD_GAP
BOARD_DZ = BOARD_FRONT - step.BOARD_Z       # the step light's board frame to this one
CAR_RIBS = (90.0, 210.0, 330.0)             # three ribs in the cup carry the carrier, an M2 screw each
CAR_RIB_W, CAR_RIB_R = 5.0, 23.0
CABLE_D = step.CABLE_D                      # 3-core 22 AWG, as the step light's

# ================================================================= the box (the eave lights')
BOX_Y, BOX_Z = LIGHT_Y + 150.0, 520.0       # its centre on the house wall
ENTRIES = ["Vent", "12 V in", "The chain (3-core)", "Spare", "Spare", "Spare", "Spare"]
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


def torus(r, cs_r, z, seg=SEG):
    from manifold3d import CrossSection
    return CrossSection.circle(cs_r, 24).translate((r, 0)).revolve(seg).translate((0, 0, z))


def light_to_world(m, k):
    return m.translate((LIGHT_XS[k], LIGHT_Y, 0.0))


def light_pt(p, k):
    return (p[0] + LIGHT_XS[k], p[1] + LIGHT_Y, p[2])


def box_to_world(m):
    """The eave box on the house wall's face (x = 0), its back on the wall, glands down."""
    return m.rotate((90, 0, 90)).translate((0.0, BOX_Y, BOX_Z))


def box_pt(p):
    x, y, z = p
    return (z, BOX_Y + x, BOX_Z + y)


def screw_xy():
    return [polar(SCREW_R, 45.0 + k * 90.0) for k in range(SCREW_N)]


def each(fn):
    return lambda: union([light_to_world(fn(), k) for k in range(LIGHTS)])


# ================================================================= the brick
def _shell():
    L, W, H = PAVER
    top = v1.poly([(-L / 2 + BEVEL, W / 2), (-L / 2, W / 2 - BEVEL), (-L / 2, -W / 2 + BEVEL), (-L / 2 + BEVEL, -W / 2),
                   (L / 2 - BEVEL, -W / 2), (L / 2, -W / 2 + BEVEL), (L / 2, W / 2 - BEVEL), (L / 2 - BEVEL, W / 2)])
    outer = box(-L / 2, -W / 2, -H, L / 2, W / 2, -BEVEL) + \
        Manifold.extrude(top, BEVEL + 0.01, scale_top=(1.0, 1.0)).translate((0, 0, -BEVEL - 0.01))
    inner = box(-L / 2 + SHELL_T, -W / 2 + SHELL_T, -H - 1, L / 2 - SHELL_T, W / 2 - SHELL_T, -TOP_T)
    return outer - inner


def brick():
    """The paver: a top and four walls, ribbed underneath, open at the bottom to the sand bed; the boss round the seat,
    a 45° cone to the cup, and the cup with its floor and two glands' holes. Print it upright: the ribs and walls on
    the bed, the top bridged over the cells."""
    L, W, H = PAVER
    parts = [_shell()]
    for x in RIBS_X:
        for s in (-1, 1):
            parts.append(box(s * x - RIB_T / 2, -W / 2 + 1, -H, s * x + RIB_T / 2, W / 2 - 1, -TOP_T + 0.01))
    for s in (-1, 1):
        x0, x1 = sorted((s * (CUP_RO - 1.0), s * (L / 2 - 1.0)))
        parts.append(box(x0, -RIB_T / 2, -H, x1, RIB_T / 2, -TOP_T + 0.01))
    cone = poly([(0, BOSS_Z0 - (BOSS_R - CUP_RO)), (CUP_RO, BOSS_Z0 - (BOSS_R - CUP_RO)), (BOSS_R, BOSS_Z0),
                 (BOSS_R, -TOP_T + 0.01), (0, -TOP_T + 0.01)]).revolve(SEG)
    parts += [cone, cyl(CUP_RO, -H, BOSS_Z0)]
    for a in CAR_RIBS:
        parts.append(box(CAR_RIB_R - CAR_RIB_W / 2 + 0.5, -CAR_RIB_W / 2, FLOOR_Z - 0.01, CUP_RI + 1.0, CAR_RIB_W / 2,
                         CAR_TOP - CAR_T).rotate((0, 0, a)))
    body = union(parts)
    cuts = [cyl(CB_R, SEAT_Z, 1.0), cyl(CUP_RI, FLOOR_Z, SEAT_Z + 0.01),
            ring(GROOVE_RC + GROOVE_W / 2, GROOVE_RC - GROOVE_W / 2, SEAT_Z - GROOVE_D, SEAT_Z + 0.01)]
    for x, y in screw_xy():
        cuts.append(cyl(INSERT_D / 2, SEAT_Z - INSERT_L - 0.5, SEAT_Z + 0.01, x, y, 32))
    for x, y in GLANDS:
        cuts.append(cyl(v1.GLAND_HOLE_D / 2, -H - 1, FLOOR_Z + 1, x, y, 64))
    for a in CAR_RIBS:
        cuts.append(cyl(0.85, CAR_TOP - CAR_T - 8.0, CAR_TOP, *polar(CAR_RIB_R, a), 16))
    body -= union(cuts)
    return body + union([cyl(CUP_RO, -H, FLOOR_Z)]) - union([cyl(v1.GLAND_HOLE_D / 2, -H - 1, FLOOR_Z + 1, x, y, 64)
                                                             for x, y in GLANDS])


def bezel():
    """Clamps the glass, its top flush with the paver's; its skirt stops on the counterbore's floor so the gasket is
    squeezed by a quarter. The screws' heads sit in counterbores. Print it top face down."""
    prof = poly([(BEZ_RI + 0.8, 0.0), (BEZ_RO - 0.8, 0.0), (BEZ_RO, -0.8), (BEZ_RO, SEAT_Z), (SKIRT_RI, SEAT_Z),
                 (SKIRT_RI, -BEZ_LIP_T), (BEZ_RI, -BEZ_LIP_T), (BEZ_RI, -0.8)])
    b = prof.revolve(SEG)
    for x, y in screw_xy():
        b -= cyl(SCREW_D / 2, SEAT_Z - 1, 1, x, y, 32)
        b -= cyl(SCREW_HEAD_D / 2 + 0.25, -SCREW_HEAD_H - 0.4, 1, x, y, 32)
    return b


def glass():
    return cyl(GLASS_R, SEAT_Z, SEAT_Z + GLASS_T)


def gasket():
    z = SEAT_Z + GLASS_T
    return ring(GLASS_R - 0.5, BEZ_RI + 1.0, z, z + GASKET_T * GASKET_SQ)


def o_ring():
    return torus(GROOVE_RC, ORING_CS / 2 * 0.86, SEAT_Z - GROOVE_D / 2 - 0.05)


def bezel_screws():
    out = []
    for x, y in screw_xy():
        top = -0.4
        out += [Manifold.cylinder(SCREW_HEAD_H, SCREW_HEAD_D / 2, SCREW_HEAD_D / 2 - 0.8, circular_segments=24)
                .translate((x, y, top - SCREW_HEAD_H)), cyl(1.4, top - SCREW_HEAD_H - 8.0, top - SCREW_HEAD_H, x, y, 16)]
    return union(out)


def inserts():
    return union([cyl(INSERT_D / 2 + 0.3, SEAT_Z - INSERT_L, SEAT_Z - 0.1, x, y, 24) - cyl(1.4, SEAT_Z - 6, SEAT_Z, x, y, 16)
                  for x, y in screw_xy()])


def carrier():
    """A ring on the cup's three ribs: the opal disc in a recess on top, the board on two bosses underneath. Print it
    top down."""
    z0, z1 = CAR_TOP - CAR_T, CAR_TOP
    body = ring(CUP_RI - 0.2, CAR_RI, z0, z1) - cyl(OPAL_R + 0.25, z1 - OPAL_T, z1 + 1)
    for x, y, _ in step.BOARD_HOLES:
        body += cyl(2.3, BOARD_FRONT, z0 + 0.01, x, y, 24)
    for x, y, _ in step.BOARD_HOLES:
        body -= cyl(0.85, BOARD_FRONT - 1, BOARD_FRONT + 5.0, x, y, 16)
    for a in CAR_RIBS:
        body -= cyl(1.1, z0 - 1, z1 + 1, *polar(CAR_RIB_R, a), 16)
    body -= union([cyl(2.0, z0 - 1, z1 + 1, *polar(19.0, a), 16) for a in (30.0, 150.0)])   # the wires, if they go up
    return body


def carrier_screws():
    out = []
    for a in CAR_RIBS:
        x, y = polar(CAR_RIB_R, a)
        out += [cyl(1.9, CAR_TOP, CAR_TOP + 1.2, x, y, 16), cyl(0.9, CAR_TOP - CAR_T - 6.0, CAR_TOP, x, y, 12)]
    return union(out)


def opal():
    return cyl(OPAL_R, CAR_TOP - OPAL_T, CAR_TOP)


def _b(m):
    return m.translate((0, 0, BOARD_DZ))


def pcb():
    return _b(step.pcb())


def leds(kind):
    return _b(step.leds(kind))


def back_parts():
    return _b(step.back_parts())


def pads():
    return _b(step.pads())


def board_screws():
    return _b(step.board_screws())


def glands():
    return union([v1.gland().translate((x, y, FLOOR_Z - v1.GLAND_WALL)) for x, y in GLANDS])


def tails():
    """IN and OUT: up from the glands to the board's pads, drawn, not checked."""
    out = []
    back = BOARD_FRONT - step.BOARD_T - 1.0
    for (gx, gy), px in zip(GLANDS, (-3.75, 3.75)):
        out.append(wire([(gx, gy, -PAVER[2] - 2.0), (gx, gy, FLOOR_Z + 10.0), (px * 1.5, 8.0, back - 8.0), (px, 10.5, back)], 1.0, 10))
    return union(out)


# ================================================================= the path and the house
def pavers():
    """The paving in stretcher bond, less a paver where each light goes."""
    out = []
    rows = int(PATH_W // PITCH[1])
    holes = {(round(x), LIGHT_ROW) for x in LIGHT_XS}
    for r in range(rows):
        off = PITCH[0] / 2 if r % 2 else 0.0
        x = off - PITCH[0] if off else 0.0
        while x < PATH_L:
            a, b = max(0.0, x), min(PATH_L, x + PITCH[0])
            c = x + PITCH[0] / 2
            if b - a > 20 and (round(c), r) not in holes:
                out.append(box(a + (1.0 if a > 0 else 0.0), r * PITCH[1], -PAVER[2], b - 1.0, r * PITCH[1] + PAVER[1], 0.0))
            x += PITCH[0]
    return union(out)


def edging():
    return box(0, -60, -PAVER[2] - 40, PATH_L, 0, 0) + box(0, PATH_W, -PAVER[2] - 40, PATH_L, PATH_W + 60, 0)


def sand():
    return box(0, 0, -PAVER[2] - SAND_T, PATH_L, PATH_W, -PAVER[2])


def sub_base():
    return box(0, -60, -PAVER[2] - SAND_T - BASE_T, PATH_L, PATH_W + 60, -PAVER[2] - SAND_T)


def lawn():
    return box(0, -1400, -40, PATH_L + 1200, -60, 0) + box(0, PATH_W + 60, -40, PATH_L + 1200, PATH_W + 1400, 0) + \
        box(PATH_L, -60, -40, PATH_L + 1200, PATH_W + 60, 0)


def house():
    return box(-WALL_T, -1400, -300, 0, PATH_W + 1400, 2600)


# ================================================================= the chain
CONDUIT_Z = -PAVER[2] - SAND_T - 30.0      # 20 mm conduit in the sub-base, under the sand


def gland_out(entry):
    return box_pt((eave.ENTRY_X[entry], -eave.BOX_HI / 2 - eave.BOX_WALL - 22.0, eave.ENTRY_Z))


def under(k, i):
    """The bottom of light k's gland i (0 IN, 1 OUT), in the world."""
    gx, gy = GLANDS[i]
    return light_pt((gx, gy, -PAVER[2] - 15.5), k)


def feed_path():
    """The box down the wall in a conduit, under the path to the first light's IN."""
    gx, gy, gz = gland_out(ENTRY["chain"])
    ix, iy, iz = under(0, 0)
    return [(gx, gy, gz), (gx, gy, gz - 40), (14.0, gy, 60.0), (14.0, gy, CONDUIT_Z + 20), (40.0, gy, CONDUIT_Z),
            (ix - 60, iy, CONDUIT_Z), (ix, iy, iz - 25), (ix, iy, iz)]


def jumper_path(k):
    """Light k's OUT to light k + 1's IN, in the conduit."""
    ax, ay, az = under(k, 1)
    bx, by, bz = under(k + 1, 0)
    return [(ax, ay, az), (ax, ay, az - 25), (ax + 60, ay, CONDUIT_Z), (bx - 60, by, CONDUIT_Z), (bx, by, bz - 25), (bx, by, bz)]


def supply_path():
    gx, gy, gz = gland_out(ENTRY["supply"])
    return [(gx, gy, gz), (gx, gy, gz - 60), (30.0, gy - 200, 200.0), (30.0, gy - 400, -40.0)]


def path_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def cut_m(pts, spare=0.4):
    """A cable to cut: its path, and 200 mm spare at each end to work on."""
    return path_len(pts) / 1000 + spare


def feed_m():
    return cut_m(feed_path())


def jumper_m():
    return max(cut_m(jumper_path(k)) for k in range(LIGHTS - 1)) if LIGHTS > 1 else 0.0


def cables():
    return union([wire(feed_path(), CABLE_D / 2, 14)] + [wire(jumper_path(k), CABLE_D / 2, 14) for k in range(LIGHTS - 1)])


def conduit():
    x1 = LIGHT_XS[-1]
    return wire([(10.0, LIGHT_Y + 30, CONDUIT_Z), (x1 + 60, LIGHT_Y + 30, CONDUIT_Z)], 10.0, 20) - \
        wire([(9.0, LIGHT_Y + 30, CONDUIT_Z), (x1 + 61, LIGHT_Y + 30, CONDUIT_Z)], 8.5, 20)


def supply_cable():
    return wire(supply_path(), 3.2, 14)


# ================================================================= the sums (the planner re-does these in JavaScript)
AWG_OHM_M = step.AWG_OHM_M
CABLE_AWG = step.CABLE_AWG
WHITE = 0.6                 # the evening's warm white
AMBER = 0.15                # the night's amber glow
FOOT_N = well.FOOT_N        # a heel on the glass, N, over a circle of HEEL_R
HEEL_R = well.HEEL_R
LENSES = [
    {"key": "glass6", "label": "Toughened glass, 6 mm", "t": 6.0, "allow": well.GLASS_ALLOW, "nu": well.GLASS_NU},
    {"key": "glass8", "label": "Toughened glass, 8 mm", "t": 8.0, "allow": well.GLASS_ALLOW, "nu": well.GLASS_NU},
    {"key": "pc6", "label": "Polycarbonate, 6 mm", "t": 6.0, "allow": 30.0, "nu": 0.37},
    {"key": "pc8", "label": "Polycarbonate, 8 mm", "t": 8.0, "allow": 30.0, "nu": 0.37},
    {"key": "acrylic8", "label": "Acrylic, 8 mm", "t": 8.0, "allow": 14.0, "nu": 0.37},
]
PINS = {"data": "D0"}


def lens_check(t=GLASS_T, allow=well.GLASS_ALLOW, nu=well.GLASS_NU, load=FOOT_N):
    """A heel on the glass's middle: the stress, its allowance and the span (the well light's plate_stress())."""
    a = GROOVE_RC + GROOVE_W / 2
    s = well.plate_stress(load, a, t, HEEL_R, nu)
    return {"stress": s, "allow": allow, "ok": s <= allow, "span": 2 * a}


def path_plan(n=LIGHTS, spacing=SPACING / 1000, feed=None, awg=CABLE_AWG, white=WHITE, amber=AMBER, t=GLASS_T,
              allow=well.GLASS_ALLOW, nu=well.GLASS_NU, load=FOOT_N):
    """The chain's volts from the box (the step light's chain_plan(), with a jumper a light's spacing plus its ends),
    the watts, and the lens under a heel."""
    feed = feed_m() if feed is None else feed
    jump = spacing + 0.4 + 2 * (PAVER[2] + SAND_T + 30.0) / 1000
    c = step.chain_plan(n=n, feed=feed, jump=jump, awg=awg, walk=white, glow=amber)
    lc = lens_check(t, allow, nu, load)
    return {"volts": c["volts"], "v_last": c["v_last"], "head_min": c["head_min"], "ok": c["ok"], "amps": c["amps"],
            "f1_ok": c["f1_ok"], "full_w": c["full_w"], "white_w": c["walk_w"], "amber_w": c["glow_w"], "idle_w": c["idle_w"],
            "lm_white": c["lm_white"], "lm_amber": c["lm_amber"], "jump": jump, "feed": feed, "length": (n - 1) * spacing,
            "stress": lc["stress"], "allow": lc["allow"], "lens_ok": lc["ok"], "feed_ok": c["feed_ok"]}


# ================================================================= the parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, light=None):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["light"] = light
    return p


def B(fn):
    return lambda: box_to_world(fn())


EX_UP, EX_DOWN = (0, 0, 120), (0, 0, -60)
EX_BOX, EX_LID = (110, 0, 0), (220, 0, 0)


def build_parts():
    pl = path_plan()
    lc = lens_check()
    P = [
        part("lawn", "Lawn", lawn, "lawn", (0, 0, 0), "context", "Lawn."),
        part("house", "House wall", house, "render", (0, 0, 0), "context", "The house wall at the path's head."),
        part("pavers", "Pavers", pavers, "paver", (0, 0, 0), "context",
             f"200 × 100 × 60 mm pavers in stretcher bond, {PATH_W / 1000:.1f} m wide."),
        part("edging", "Edging", edging, "edging", (0, 0, 0), "context", "Edge restraints."),
        part("sand", "Bedding sand", sand, "sand", (0, 0, 0), "context", f"{SAND_T:.0f} mm, screeded."),
        part("sub_base", "Sub-base", sub_base, "gravel", (0, 0, 0), "context", f"{BASE_T:.0f} mm of compacted crushed stone."),
    ]
    for k in range(LIGHTS):
        P += [
            part(f"white_{k}", "Warm-white LEDs", lambda k=k: light_to_world(leds("white"), k), "led", EX_DOWN, "bought",
                 f"Six 2835s, 2700 K: ≈{pl['lm_white']:.0f} lm at full.", "board", glow=2.0, light=k),
            part(f"amber_{k}", "Amber LEDs", lambda k=k: light_to_world(leds("amber"), k), "led_amber", EX_DOWN, "bought",
                 f"Four 2835s, 590 nm: the night glow, ≈{pl['lm_amber']:.0f} lm at full.", "board", glow=2.0, light=k),
            part(f"opal_{k}", "Opal disc", lambda k=k: light_to_world(opal(), k), "diffuser", (0, 0, 60), "bought",
                 "30 × 2 mm opal acrylic, in the carrier's recess: the LEDs show as one soft spot.", "carrier", glow=1.0,
                 light=k),
        ]
    P += [
        part("bricks", "Paver bricks", each(brick), "printed", (0, 0, 0), "printed",
             f"{LIGHTS} of them, each a paver's size: ribbed underneath, open to the sand bed, the sealed cup in the "
             "middle. Print upright.", "brick"),
        part("inserts", "M3 heat-set inserts", each(inserts), "brass", (0, 0, 0), "bought", "Four round each seat.", "brick"),
        part("glands", "Cable glands", each(glands), "nylon", EX_DOWN, "bought",
             "1/4 in NPT, two in each cup's floor: IN and OUT, down into the sand.", "brick"),
        part("bezels", "Bezels", each(bezel), "printed", (0, 0, 200), "printed",
             "Clamp the glass flush with the paving, four M3 screws each. Print top face down.", "top"),
        part("bezel_screws", "M3 × 8 button-head screws", each(bezel_screws), "steel", (0, 0, 220), "bought",
             "Stainless, into the inserts. Tighten in a cross until the skirt stops.", "top"),
        part("gaskets", "Gaskets", each(gasket), "rubber", (0, 0, 175), "bought", "1 mm EPDM rings under the bezels' lips.", "top"),
        part("glasses", "Glass", each(glass), "glass", (0, 0, 150), "bought",
             f"{2 * GLASS_R:.0f} × {GLASS_T:.0f} mm toughened. A heel on it: ≈{lc['stress']:.0f} MPa of {lc['allow']:.0f}.", "top"),
        part("orings", "O-rings", each(o_ring), "rubber", (0, 0, 125), "bought",
             f"{ORING_ID:.0f} × {ORING_CS:g} mm, in the seats' grooves.", "top"),
        part("carriers", "Carriers", each(carrier), "printed", (0, 0, 60), "printed",
             "Rings on the cups' three ribs: the opal disc on top, the board under. Print top down.", "carrier"),
        part("carrier_screws", "M2 × 8 screws", each(carrier_screws), "steel", (0, 0, 60), "bought",
             "Self-tapping, three a carrier, into the ribs.", "carrier"),
        part("boards", "Step boards", each(pcb), "pcb", EX_DOWN, "made",
             "The step light's 28 mm board: a WS2811 and ten LEDs, one pixel a paver. Made from ../step-light/board.",
             "board"),
        part("board_back", "Board parts", each(back_parts), "module", EX_DOWN, "made",
             "The WS2811, the SS14, the resistors and the capacitor, on the back.", "board"),
        part("pads", "Wire pads", each(pads), "solder", EX_DOWN, "made", "IN and OUT, each + D −.", "board"),
        part("board_screws", "M2 × 6 screws", each(board_screws), "steel", EX_DOWN, "bought", "Two a board, into the carrier.", "board"),
        part("tails", "Cable ends", each(tails), "cable", EX_DOWN, "bought", "IN and OUT, up from the glands.", "board"),
        part("cables", "Feed and jumpers", cables, "cable", (0, 0, 0), "bought",
             f"3-core {CABLE_AWG} AWG: a {feed_m():.1f} m feed from the box, {LIGHTS - 1} jumpers of {jumper_m():.1f} m.",
             "cables"),
        part("conduit", "Conduit", conduit, "conduit", (0, 0, 0), "bought",
             "20 mm, under the bedding sand, so a light can come up and its cables slide.", "cables"),
        part("box", "Controller box", B(eave.box_body), "printed_white", (0, 0, 0), "printed",
             "The eave lights' box, on the house wall at the path's head. Print back down.", "box"),
        part("gasket", "Rim seal, 2 mm cord", B(eave.gasket), "rubber", EX_BOX, "bought",
             f"{eave.groove_len():.0f} mm of 2 mm silicone cord.", "lid"),
        part("lid", "Box lid", B(eave.lid), "printed_white", EX_LID, "printed", "The eave lights' lid. Print face down.", "lid"),
        part("lid_screws", "M3 × 10 screws", B(eave.box_screws), "steel", EX_LID, "bought", "Stainless.", "lid"),
        part("board", "V2 control board", B(eave.board), "pcb", EX_BOX, "made",
             "Fitted for bullets (JP1 on 1-2, 12 V to J2): J2 drives the chain.", "board_v2"),
        part("board_parts", "Board parts", B(eave.board_parts), "module", EX_BOX, "made", "The V2 board's parts.", "board_v2"),
        part("xiao", "XIAO ESP32-C6", B(eave.board_xiao), "pcb_black", EX_BOX, "bought",
             "Runs the schedule itself, on its own clock.", "board_v2"),
        part("box_inserts", "M3 heat-set inserts", B(eave.box_inserts), "brass", (0, 0, 0), "bought", "In the rim.", "box"),
        part("wagos", "WAGO 221-415 × 2", B(eave.wagos), "wago", EX_BOX, "bought", "12 V and GND.", "box"),
        part("fuses", "ATM inline fuse holder", B(eave.fuses), "fuse", EX_BOX, "bought", "1 A for the board and the chain.", "box"),
        part("box_glands", "Cable glands and plugs", B(eave.glands), "nylon", (0, 0, 0), "bought",
             "1/4 in NPT: 12 V in and the chain; plugs in the spares.", "box"),
        part("vent", "M12 × 1.5 breather vent", B(eave.vent), "nylon", (0, 0, 0), "bought", "Lets the box breathe.", "box"),
        part("supply_cable", "12 V in", supply_cable, "cable_feed", (0, 0, 0), "bought",
             "From the yard's 12 V run, or a small 12 V supply indoors.", "power"),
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
    pl = path_plan()
    bk, bz, ca = brick(), bezel(), carrier()
    if GLASS_R + 0.4 > SKIRT_RI:
        bad.append("glass: it doesn't clear the bezel's skirt")
    if GROOVE_RC + GROOVE_W / 2 > GLASS_R - 1.5 or GROOVE_RC - GROOVE_W / 2 < CUP_RI + 1.5:
        bad.append("O-ring: its groove isn't on the glass's seat with a land each side")
    sq = 1 - GROOVE_D / ORING_CS
    if not 0.15 <= sq <= 0.30:
        bad.append(f"O-ring: it's squeezed {sq * 100:.0f} %, not 15 to 30 %")
    if ORING_ID / 2 > GROOVE_RC - GROOVE_W / 2:
        bad.append("O-ring: it should be a little smaller than the groove's inner wall, so it sits on it")
    for x, y in screw_xy():
        r = math.hypot(x, y)
        if r - SCREW_HEAD_D / 2 < SKIRT_RI + 0.6 or r + SCREW_HEAD_D / 2 > BEZ_RO - 0.6:
            bad.append("bezel: a screw's head isn't on the skirt")
            break
    if CB_R > PAVER[1] / 2 - 6.0:
        bad.append(f"brick: the counterbore leaves under 6 mm of top at the sides ({PAVER[1] / 2 - CB_R:.1f} mm)")
    for name, m in (("glass", glass()), ("brick", bk)):
        v = vol(bz ^ m)
        if v > 0.01:
            bad.append(f"bezel: it runs into the {name} ({v:.2f} mm³)")
    v = vol(glass() ^ bk)
    if v > 0.01:
        bad.append(f"glass: it runs into the brick ({v:.2f} mm³)")
    inside = {"carrier": ca, "opal disc": opal(), "board": pcb(), "LEDs": leds("white") + leds("amber"),
              "back parts": back_parts(), "glands": glands(), "carrier screws": carrier_screws()}
    for name, m in inside.items():
        v = vol(bk ^ m)
        if v > (0.5 if name in ("glands", "carrier screws") else 0.05):
            bad.append(f"brick: the {name} runs into it ({v:.2f} mm³)")
        if name not in ("carrier", "carrier screws"):
            v = vol(ca ^ m)
            if v > 0.05:
                bad.append(f"carrier: the {name} runs into it ({v:.2f} mm³)")
    for x, y, d in step.BOARD_HOLES:
        if math.hypot(x, y) + 2.3 > CUP_RI - 0.5:
            bad.append("carrier: a board boss is too near the cup's wall")
    gl = glands()
    for name, m in (("board", pcb()), ("back parts", back_parts())):
        v = vol(gl ^ m)
        if v > 0.05:
            bad.append(f"glands: the {name} runs into them ({v:.2f} mm³)")
    top = (leds("white") + leds("amber")).bounding_box()[5]
    if top > CAR_TOP - OPAL_T - 3.0:
        bad.append(f"the LEDs are only {CAR_TOP - OPAL_T - top:.1f} mm under the opal disc")
    # the path: each light in a paver's place
    pv = pavers()
    for k in range(LIGHTS):
        v = vol(light_to_world(bk, k) ^ pv)
        if v > 0.05:
            bad.append(f"light {k + 1}: it runs into the paving ({v:.1f} mm³); the spacing must be whole pavers")
    if SPACING % PITCH[0] > 0.5:
        bad.append(f"spacing: {SPACING:.0f} mm isn't a whole number of {PITCH[0]:.0f} mm pavers")
    if not pl["ok"]:
        bad.append(f"chain: the last light gets {pl['v_last']:.2f} V; its LEDs run out of headroom ({pl['head_min']:.2f} V)")
    if not pl["f1_ok"]:
        bad.append(f"chain: {pl['amps']:.2f} A is more than the V2 board's polyfuse holds")
    if not pl["lens_ok"]:
        bad.append(f"glass: a heel stresses it to {pl['stress']:.0f} MPa, over {pl['allow']:.0f}")
    if not pl["feed_ok"]:
        bad.append(f"feed: {feed_m():.1f} m from the box to the first light is long for the data line")
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "path_planner.html", "guide": "paver_build_guide.html", "viewer": "paver_light_viewer.html"}
PRINTED = {"brick": brick, "bezel": bezel, "carrier": carrier, "box": eave.box_body, "lid": eave.lid}


def printed_count():
    return {"brick": LIGHTS, "bezel": LIGHTS, "carrier": LIGHTS, "box": 1, "lid": 1}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = path_plan()
    n = printed_count()
    total_g = sum(grams(f()) * n[k] for k, f in PRINTED.items())
    return [
        ("Path", f"{LIGHTS} lights in a {PATH_W / 1000:.1f} m path, {SPACING / 1000:g} m apart, each in a paver's place · "
                 "200 × 100 × 60 mm pavers"),
        ("Light", f"The step board under an opal disc: six 2700 K LEDs (≈{pl['lm_white']:.0f} lm) and four amber "
                  f"(≈{pl['lm_amber']:.0f} lm) a light"),
        ("Top", f"{2 * GLASS_R:.0f} × {GLASS_T:.0f} mm toughened glass, flush, on a {ORING_ID:.0f} × {ORING_CS:g} O-ring · a "
                f"heel: ≈{pl['stress']:.0f} MPa of {pl['allow']:.0f}"),
        ("Chain", f"A {feed_m():.1f} m feed, {jumper_m():.1f} m jumpers in a conduit, 3-core {CABLE_AWG} AWG · "
                  f"{pl['v_last']:.2f} V at the last light"),
        ("Power", f"{pl['full_w']:.1f} W all full · ≈{pl['white_w']:.1f} W of an evening · ≈{pl['amber_w']:.1f} W glowing at "
                  "night"),
        ("Control", "V2 board in the eave lights' box on the house wall · ESPHome over Thread · White and Amber lights · "
                    "dusk, lights-off and dawn on its own clock"),
        ("Print", f"≈{total_g / 1000:.2f} kg ASA solid · no supports"),
    ]


def write_viewer(parts, path):
    model = {
        "lights": [[round(x, 1), round(LIGHT_Y, 1), round(CAR_TOP, 1)] for x in LIGHT_XS], "white": WHITE, "amber": AMBER,
        "views": {"path": [[PATH_L + 1800, -2600, 1900], [PATH_L * 0.5, LIGHT_Y + 300, 0]],
                  "light": [[LIGHT_XS[1] + 320, LIGHT_Y - 420, 380], [LIGHT_XS[1], LIGHT_Y, -20]],
                  "section": [[LIGHT_XS[1] + 40, LIGHT_Y - 560, 60], [LIGHT_XS[1], LIGHT_Y, -60]],
                  "box": [[900, BOX_Y - 500, 900], [0, BOX_Y, BOX_Z]],
                  "night": [[-150, LIGHT_Y + 650, 1650], [PATH_L * 0.6, LIGHT_Y, 0]]},
        "cut_y": LIGHT_Y, "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(parts[key].volume() / 1000 * ASA_DENSITY, 1) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "light")}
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
COLORS = {"printed": "#3b3e40", "printed_white": "#ebe8e1", "diffuser": "#f4f3ef", "led": "#ffe6b0", "led_amber": "#ffb347",
          "glass": "#cfe3e6", "steel": "#9aa0a6", "cable": "#26282a", "cable_feed": "#3b3f44", "rubber": "#151515",
          "pcb": "#1f5a40", "pcb_black": "#1d1f1e", "module": "#2d4a6b", "solder": "#c9ccd0", "brass": "#c9a24a",
          "wago": "#e9ecef", "fuse": "#c2352b", "nylon": "#202020", "conduit": "#7d7f80", "lawn": "#6f8f4e",
          "paver": "#b9765a", "edging": "#8d8a84", "sand": "#d8c69a", "gravel": "#a59d90", "render": "#e4dfd5"}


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

    skip = ("inserts", "lid_screws", "board_screws", "box_inserts", "sand", "sub_base", "conduit", "cables", "tails")
    scene = [(parts[p["key"]], p["mat"], 0.45 if p["mat"] == "glass" else 1) for p in PARTS if p["key"] not in skip]
    shot("path", scene, [(PATH_L + 1800, -2600, 1900), (PATH_L * 0.5, LIGHT_Y + 300, 0), (0, 0, 1)], size=(1500, 950))
    x1 = LIGHT_XS[1]
    near = [(parts[k], m, 1) for k, m in (("pavers", "paver"), ("bricks", "printed"), ("bezels", "printed"),
                                          ("bezel_screws", "steel"), ("edging", "edging"), ("lawn", "lawn"),
                                          ("opal_1", "diffuser"), ("white_1", "led"), ("amber_1", "led_amber"))]
    near.append((parts["glasses"], "glass", 0.4))
    shot("light", near, [(x1 + 320, LIGHT_Y - 420, 380), (x1, LIGHT_Y, -20), (0, 0, 1)], size=(1200, 900))
    cut = box(-200, -200, -300, 200, 2.0, 100)        # just past the middle rib, so the cells show
    one = [(brick() - cut, "printed", 1), (bezel() - cut, "printed", 1), (glass() - cut, "glass", 1), (gasket() - cut, "rubber", 1),
           (o_ring() - cut, "rubber", 1), (carrier() - cut, "printed", 1), (opal() - cut, "diffuser", 1), (pcb() - cut, "pcb", 1),
           (leds("white") - cut, "led", 1), (leds("amber") - cut, "led_amber", 1), (back_parts() - cut, "module", 1),
           (glands() - cut, "nylon", 1), (inserts() - cut, "brass", 1), (bezel_screws(), "steel", 1), (tails(), "cable", 1),
           (carrier_screws(), "steel", 1),
           (box(-250, -150, -PAVER[2] - SAND_T, 250, 150, -PAVER[2]) - cut - box(-30, -30, -200, 30, 30, 0), "sand", 1),
           (box(-250, -150, -PAVER[2] - SAND_T - BASE_T, 250, 150, -PAVER[2] - SAND_T) - cut, "gravel", 1)]
    shot("section", one, [(60, -380, 40), (0, 0, -40), (0, 0, 1)], size=(1300, 950))
    exploded = []
    for m, mat, dz in ((bezel(), "printed", 120), (bezel_screws(), "steel", 140), (gasket(), "rubber", 100), (glass(), "glass", 85),
                       (o_ring(), "rubber", 70), (opal(), "diffuser", 50), (carrier(), "printed", 40), (carrier_screws(), "steel", 40),
                       (pcb(), "pcb", 25), (leds("white"), "led", 25), (leds("amber"), "led_amber", 25),
                       (back_parts(), "module", 25), (brick(), "printed", 0), (glands(), "nylon", -30)):
        exploded.append((m.translate((0, 0, dz)), mat, 1))
    shot("parts", exploded, [(330, -360, 260), (0, 0, 10), (0, 0, 1)], size=(1200, 1100))
    under_ = [(brick(), "printed", 1), (glands(), "nylon", 1)]
    shot("under", under_, [(160, -200, -300), (0, 0, -40), (0, 0, 1)], size=(1100, 900))
    wall = [(parts[k], m, 1) for k, m in (("house", "render"), ("pavers", "paver"), ("box", "printed_white"), ("lid", "printed_white"),
                                          ("box_glands", "nylon"), ("vent", "nylon"), ("cables", "cable"),
                                          ("supply_cable", "cable_feed"), ("bricks", "printed"), ("bezels", "printed"))]
    shot("box", wall, [(900, BOX_Y - 500, 900), (0, BOX_Y, BOX_Z - 100), (0, 0, 1)], size=(1100, 1000))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")
BRICK_PRINT = {"wall_loops": "3"}           # the cup is the seal: three walls, so its wall prints solid


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def face_down(m):
    return flat(m.rotate((180, 0, 0)))


def fit_core():
    """The middle of a brick: the seat, its groove and inserts, the cup and its ribs, to try the glass, the bezel and
    the carrier before printing whole bricks."""
    return brick() ^ box(-46, -PAVER[1] / 2 - 1, -PAVER[2] - 1, 46, PAVER[1] / 2 + 1, 1)


def fit_plates():
    """PLA, before the set: the brick's middle, a bezel and a carrier."""
    return [("1 Fit check - seat, bezel and carrier",
             [("Brick middle", flat(fit_core())), ("Bezel", face_down(bezel())), ("Carrier", face_down(carrier()))])]


def asa_plates():
    plates = [("1 Paver light - box", [("Box", flat(eave.box_body()))]),
              ("2 Paver light - lid", [("Lid", flat(eave.lid().rotate((180, 0, 0))))])]
    for k in range(0, LIGHTS, 2):
        objs = [(f"Brick {j + 1}", flat(brick()), BRICK_PRINT) for j in range(k, min(k + 2, LIGHTS))]
        plates.append((f"{len(plates) + 1} Paver light - bricks {k + 1} and {k + 2}" if k + 1 < LIGHTS
                       else f"{len(plates) + 1} Paver light - brick {k + 1}", objs))
    for k in range(0, LIGHTS, 4):                 # four bezels and their carriers fill a plate
        ks = range(k, min(k + 4, LIGHTS))
        small = [(f"Bezel {j + 1}", face_down(bezel())) for j in ks] + [(f"Carrier {j + 1}", face_down(carrier())) for j in ks]
        plates.append((f"{len(plates) + 1} Paver light - bezels and carriers {ks[0] + 1} to {ks[-1] + 1}", small))
    return plates


# ================================================================= planner
def write_planner(path):
    pl = path_plan()
    plan = {"supply_v": step.SUPPLY_V, "bridge_v": step.BRIDGE_V, "d1_v": step.D1_V, "ch_ma": step.CH_MA,
            "idle_ma": step.IDLE_MA, "strings": step.STRINGS, "out_min_v": step.OUT_MIN_V, "awg": AWG_OHM_M,
            "cable_awg": CABLE_AWG, "f1_hold_a": step.F1_HOLD_A, "board_w": step.BOARD_W, "feed_max_m": step.FEED_MAX_M,
            "on_tread": step.ON_TREAD, "patch_w": step.PATCH_W, "lenses": LENSES, "heel_r": HEEL_R, "foot_n": FOOT_N,
            "seat_a": GROOVE_RC + GROOVE_W / 2, "pitch": PITCH[0] / 1000, "drop": 0.4 + 2 * (PAVER[2] + SAND_T + 30.0) / 1000,
            "pins": PINS,
            "defaults": {"n": LIGHTS, "spacing": SPACING / 1000, "feed": round(feed_m(), 1), "awg": CABLE_AWG,
                         "white": WHITE, "amber": AMBER, "lens": "glass6", "load": FOOT_N},
            "check": {"v_last": round(pl["v_last"], 4), "stress": round(pl["stress"], 3)}}
    tpl = open(os.path.join(HERE, "path_planner_template.html")).read()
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


BOM_SECTIONS = (("light", "Each paver light"), ("board", "Each step board"), ("path", "The path"), ("control", "The controller"))


def write_bom():
    rows = bom_rows()
    n = printed_count()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Paver light: bill of materials", "",
          f"Generated by `paver_light.py` from `bom.csv` and the model, for a path of {LIGHTS} lights.",
          "Prices are rough (US dollars, 2026-12-08). \"Each\" rows are per paver light: multiply by the lights.", "",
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
    pl = path_plan()
    vs = ", ".join(f"{v:.2f}" for v in pl["volts"])
    print(f"  {LIGHTS} lights at x {', '.join(f'{x:.0f}' for x in LIGHT_XS)}; feed {feed_m():.2f} m, jumpers {jumper_m():.2f} m "
          f"(the sums use {pl['jump']:.2f}); volts {vs}; {pl['head_min']:.2f} V to spare", file=sys.stderr)
    print(f"  {pl['amps']:.3f} A, {pl['full_w']:.1f} W full, {pl['white_w']:.1f} W white, {pl['amber_w']:.1f} W amber; "
          f"glass {pl['stress']:.1f} MPa of {pl['allow']:.0f}; brick {grams(brick()):.0f} g solid", file=sys.stderr)


if __name__ == "__main__":
    summary()
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "paver_light_viewer.html"))
    write_planner(os.path.join(OUT, "path_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "paver_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "paver_light_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    sys.path.insert(0, HERE)            # this folder's build_guide, not the eave lights' or the well light's
    for name in ("build_guide",):
        sys.modules.pop(name, None)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "paver_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "paver_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
