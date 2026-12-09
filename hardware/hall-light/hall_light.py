"""
Hall light - concept model.

A night path along a hallway: small round lights set low in one wall, just above the skirting, each the step light's
lamp (its face, visor, lens and step board) in a 35 mm hole in the plasterboard. Each is one pixel on a chain: warm
white while someone's walking, a dim amber glow after dark. The chain runs inside the stud wall, from light to light
through holes bored in the studs with a long flexible bit from the lights' own holes.

An LD2410C radar at each end of the hall, in a printed pod on the wall at switch height, says someone's there. Radar
sees someone standing still, as a PIR doesn't, so the lights don't go out on someone stopped at a door. Their OUT pins
go to the controller as the step light's PIRs do, and the firmware is the step light's: the lights come on one after
another from the end someone walks in at, and go out the same way after they've gone. The controller is the V2 board
in the eave lights' box, on the wall by a socket at one end, on a 12 V plug-in supply.

Printed (PETG; PLA first to check the fits):
  face, visor, carrier, back cap - the step light's own, in PETG.
  gauge       - a drilling template that stands on the skirting: drill the pilots, then the hole.
  radar pod   - holds an LD2410C behind a thin front, its cable straight into the wall behind. Print it back down.
  box and lid - the eave lights' own.
Bought: the step boards (made from ../step-light/board), 30 mm opal discs, screws and plasterboard plugs, 3-core
cable, two LD2410C radars, the V2 board, the eave lights' box parts and a 12 V plug-in supply. See bom.csv.

Parametric: the hall.
    ../../.venv/bin/python hall_light.py                          # five lights, 1.2 m apart, in a 1 m hall
    ../../.venv/bin/python hall_light.py --lights 7 --spacing 1.0 # a longer hall, the lights closer
    ../../.venv/bin/python hall_light.py --quick                  # checks only

Frames: "world": Z up, the floor at z = 0. The hall runs along +X; the light wall's face is at y = 0, the hall in
front of it toward -Y, the studs behind it. "light" i: the step light's own light frame, its origin on the wall's face
at the hole's centre, +Z out of the wall, +Y up; light_to_world() places it. "box": the eave lights' box frame;
box_to_world() puts it on the wall. "pod": a radar pod's frame, its back on the wall at z = 0, +Z out, +Y up.

Run:   ../../.venv/bin/python hall_light.py  ->  out/hall_light_viewer.html, out/hall_planner.html,
       out/hall_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
sys.path[:0] = [V1_DIR, V2_DIR, EAVE_DIR, STEP_DIR]
import spotlight as v1  # noqa: E402  shapes, the viewer payload and the print-file writer
import eave_lights as eave  # noqa: E402  the controller box, its lid, the board's place in it, the glands
import step_light as step  # noqa: E402  the lamp (face, visor, lens, carrier, cap, step board) and the chain's sums
from spotlight import box, wire  # noqa: E402

SEG = 64


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the hall (world frame)
LIGHTS = _arg("--lights", 5)
SPACING = _arg("--spacing", 1.2) * 1000     # centre to centre
HALL_W = _arg("--width", 1.0) * 1000        # wall to wall
LIGHT_Z = _arg("--height", 250.0)           # the lights' centres, above the floor
SKIRT_H = _arg("--skirting", 120.0)
SKIRT_T = 18.0
END_X = 600.0                               # the end lights, in from the hall's ends
HALL_L = 2 * END_X + (LIGHTS - 1) * SPACING
LIGHT_XS = [END_X + i * SPACING for i in range(LIGHTS)]
WALL_H = 2400.0
PB = 12.5                                   # plasterboard
STUD = (38.0, 89.0)                         # a stud's width along the wall, and its depth
STUD_PITCH = 600.0
STUD_X0 = 150.0                             # the first stud's centre: the lights land between studs
SOLE = 38.0                                 # the sole and head plates
RUN_Z = LIGHT_Z - 55.0                      # the cables' height in the wall: through 20 mm holes in the studs
CAV_Y = PB + STUD[1] / 2                    # the cavity's middle
HOLE_D = step.HOLE_D                        # 35 mm (1-3/8 in)

# ================================================================= the radar pods (pod frame)
POD = (28.0, 50.0, 14.0)                    # width, height, depth
POD_WALL, POD_FRONT = 1.6, 1.6              # the front is what the radar looks through: keep it thin
RADAR = (16.0, 35.0, 1.0)                   # an LD2410C: 16 × 35 mm, 1 mm board. Measure yours
RADAR_AIR = 0.5                             # between the antenna side and the front
POD_EAR = (14.0, 10.0, 3.0)                 # top and bottom ears: width, reach, thickness; a #6 screw each
POD_Z = 1100.0                              # its centre: switch height
POD_IN = 300.0                              # in from the hall's end
POD_HOLE_D = 10.0                           # in the plasterboard behind it, for its cable
RADAR_RANGE = 1500.0                        # set in HLK's app: gates 0 to 1, so each sees its own end only
RADAR_MA = 80.0                             # each, at 5 V

# ================================================================= the box (box frame: the eave lights' box)
BOX_X = HALL_L - 350.0
BOX_Z = 420.0
ENTRIES = ["Vent", "12 V in", "Lights (3-core)", "Far-end radar", "Near-end radar", "Spare", "Spare"]
ENTRY = {"supply": 1, "lights": 2, "far": 3, "near": 4}
SOCKET = (BOX_X + 190.0, 300.0)             # the socket the supply plugs into: x, z of its centre
SUPPLY_A = 1.0                              # a 12 V 1 A plug-in supply

# ================================================================= the light and the sweep
WALK = 0.4                                  # a hall at night wants less than a stair
GLOW = 0.1
STEP_MS = 150.0
FADE_MS = 400.0
STAY_S = 30.0
SENSORS_W = 2 * 5.0 * RADAR_MA / 1000
LUX_MIN = 1.0                               # on the floor down the middle of the hall, walking
PINS = {"data": "D0", "far": "D8", "near": "D9"}


# ================================================================= helpers
def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if len(ms) > 1 else (ms[0] if ms else Manifold())


def light_to_world(m, i):
    return m.rotate((90, 0, 0)).translate((LIGHT_XS[i], 0.0, LIGHT_Z))


def light_pt(p, i):
    x, y, z = p
    return (LIGHT_XS[i] + x, -z, LIGHT_Z + y)


def box_to_world(m):
    return m.rotate((90, 0, 0)).translate((BOX_X, 0.0, BOX_Z))


def box_pt(p):
    x, y, z = p
    return (BOX_X + x, -z, BOX_Z + y)


def pod_x(which):
    return POD_IN if which == "far" else HALL_L - POD_IN


def pod_to_world(m, which):
    return m.rotate((90, 0, 0)).translate((pod_x(which), 0.0, POD_Z))


def pod_pt(p, which):
    x, y, z = p
    return (pod_x(which) + x, -z, POD_Z + y)


def each(fn):
    return lambda: union([light_to_world(fn(), i) for i in range(LIGHTS)])


def each_pod(fn):
    return lambda: union([pod_to_world(fn(), w) for w in ("far", "near")])


def stud_xs():
    xs, x = [], STUD_X0
    while x < HALL_L:
        xs.append(x)
        x += STUD_PITCH
    return xs


# ================================================================= the radar pod (pod frame)
def pod_body():
    """A shell over the LD2410C, open at the back against the wall, a thin front it looks through, four ledges the
    board's front rests on, and an ear top and bottom. Prints back down."""
    w, h, d = POD
    outer = box(-w / 2, -h / 2, 0.0, w / 2, h / 2, d - 1.0) + box(-w / 2 + 1, -h / 2 + 1, d - 1.0, w / 2 - 1, h / 2 - 1, d)
    body = outer - box(-w / 2 + POD_WALL, -h / 2 + POD_WALL, -1.0, w / 2 - POD_WALL, h / 2 - POD_WALL, d - POD_FRONT)
    rw, rh, rt = RADAR
    zf = d - POD_FRONT - RADAR_AIR
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, y0 = sx * (rw / 2 - 2.0), sy * (rh / 2 - 2.5)
            body += box(min(x0, sx * (w / 2 - POD_WALL)), y0 - 1.5, zf, max(x0, sx * (w / 2 - POD_WALL)), y0 + 1.5,
                        d - POD_FRONT + 0.01)
    ew, er, et = POD_EAR
    for s in (-1, 1):
        y0, y1 = (h / 2 - 1, h / 2 + er) if s > 0 else (-h / 2 - er, -h / 2 + 1)
        ear = box(-ew / 2, y0, 0.0, ew / 2, y1, et)
        ear -= cyl(1.9, -1, et + 1, 0.0, s * (h / 2 + er / 2), 24)
        body += ear
    return body


def radar():
    """An LD2410C: the board, its antenna side to the front, the 5-pin header at the bottom pointing back."""
    rw, rh, rt = RADAR
    zf = POD[2] - POD_FRONT - RADAR_AIR
    b = box(-rw / 2, -rh / 2, zf - rt, rw / 2, rh / 2, zf)
    parts = box(-rw / 2 + 2, -rh / 2 + 6, zf - rt - 1.8, rw / 2 - 2, rh / 2 - 3, zf - rt)
    pins = union([cyl(0.35, 2.0, zf - rt, -5.08 + 2.54 * k, -rh / 2 + 2.0, 8) for k in range(5)])
    header = box(-6.4, -rh / 2 + 0.8, zf - rt - 2.5, 6.4, -rh / 2 + 3.2, zf - rt)
    return b + parts + pins + header


def pod_screws():
    out = []
    h, er, et = POD[1], POD_EAR[1], POD_EAR[2]
    for s in (-1, 1):
        y = s * (h / 2 + er / 2)
        out += [cyl(3.5, et, et + 1.8, 0.0, y, 24), cyl(1.75, -28.0, et, 0.0, y, 16)]
    return union(out)


# ================================================================= the gauge (light frame)
GAUGE_W, GAUGE_T = 90.0, 3.0


def gauge():
    """A drilling template: its ledge stands on the skirting's top, its back on the wall. Drill the 3 mm pilot at the
    middle for the hole saw's drill, and the two screws' pilots; the notches go on a pencil line for each light."""
    y0 = SKIRT_H - LIGHT_Z
    plate = box(-GAUGE_W / 2, y0, 0.0, GAUGE_W / 2, 40.0, GAUGE_T)
    ledge = box(-GAUGE_W / 2, y0, 0.0, GAUGE_W / 2, y0 + 3.0, SKIRT_T + GAUGE_T)
    g = plate + ledge
    g -= cyl(1.6, -1, GAUGE_T + 1, 0.0, 0.0, 24)
    g -= cyl(HOLE_D / 2, GAUGE_T - 0.6, GAUGE_T + 1, 0.0, 0.0) - cyl(HOLE_D / 2 - 0.8, GAUGE_T - 1, GAUGE_T + 2, 0.0, 0.0)
    for a in step.SCREW_ANG:
        x, y = step.SCREW_R * math.cos(math.radians(a)), step.SCREW_R * math.sin(math.radians(a))
        g -= cyl(1.1, -1, GAUGE_T + 1, x, y, 16)
    g -= box(-1.2, 32.0, -1, 1.2, 41.0, GAUGE_T + 1)        # the notch for the pencil line
    return g


# ================================================================= the hall around it (world frame)
def floor():
    return box(-200.0, -HALL_W - 200.0, -22.0, HALL_L + 200.0, PB + STUD[1] + 100.0, 0.0)


def wall_board():
    """The light wall's plasterboard, with the lights', the pods' and the box's holes."""
    b = box(0.0, 0.0, 0.0, HALL_L, PB, WALL_H)
    for i in range(LIGHTS):
        b -= Manifold.cylinder(PB + 2, HOLE_D / 2, circular_segments=SEG).rotate((-90, 0, 0)).translate((LIGHT_XS[i], -1, LIGHT_Z))
        for a in step.SCREW_ANG:
            x, y = step.SCREW_R * math.cos(math.radians(a)), step.SCREW_R * math.sin(math.radians(a))
            b -= Manifold.cylinder(PB + 2, 2.5, circular_segments=16).rotate((-90, 0, 0)).translate((LIGHT_XS[i] + x, -1, LIGHT_Z + y))
    for w in ("far", "near"):
        b -= Manifold.cylinder(PB + 2, POD_HOLE_D / 2, circular_segments=24).rotate((-90, 0, 0)).translate((pod_x(w), -1, POD_Z))
    gx, _, gz = wall_hole()
    b -= Manifold.cylinder(PB + 2, 12.0, circular_segments=32).rotate((-90, 0, 0)).translate((gx, -1, gz))
    return b


def studs():
    out = [box(0.0, PB, 0.0, HALL_L, PB + STUD[1], SOLE), box(0.0, PB, WALL_H - SOLE, HALL_L, PB + STUD[1], WALL_H)]
    for x in stud_xs():
        s = box(x - STUD[0] / 2, PB, SOLE, x + STUD[0] / 2, PB + STUD[1], WALL_H - SOLE)
        s -= Manifold.cylinder(STUD[0] + 2, 10.0, circular_segments=24).rotate((0, 90, 0)).translate((x - STUD[0] / 2 - 1, CAV_Y, RUN_Z))
        out.append(s)
    return union(out)


def skirting():
    """On the light wall, with notches nowhere: the lights are above it. And on the far wall."""
    profile = box(0.0, -SKIRT_T, 0.0, HALL_L, 0.0, SKIRT_H - 4) + box(0.0, -SKIRT_T + 4, SKIRT_H - 4, HALL_L, 0.0, SKIRT_H)
    return profile + profile.mirror((0, 1, 0)).translate((0, -HALL_W, 0))


def far_wall():
    """The far wall, cut down to the skirting's height so the hall can be seen into."""
    return box(0.0, -HALL_W - PB - 70.0, 0.0, HALL_L, -HALL_W, SKIRT_H + 60.0)


def socket():
    x, z = SOCKET
    plate = box(x - 43, -9.0, z - 43, x + 43, 0.0, z + 43)
    return plate


def plug_supply():
    x, z = SOCKET
    return box(x - 25, -9.0 - 55.0, z - 30, x + 25, -9.0, z + 38)


def plugs():
    """Plasterboard plugs for each light's two screws."""
    out = []
    for i in range(LIGHTS):
        for a in step.SCREW_ANG:
            x, y = step.SCREW_R * math.cos(math.radians(a)), step.SCREW_R * math.sin(math.radians(a))
            out.append(light_to_world(cyl(2.5, -25.0, 0.0, x, y, 16) + cyl(3.4, 0.0, 0.6, x, y, 16), i))
    return union(out)


# ================================================================= the cables (world frame)
def back_pt(i):
    return light_pt((0.0, 5.0, -step.BODY_L - step.CAP_LIP - 8.0), i)


def gland_out(entry):
    return box_pt((eave.ENTRY_X[entry], -eave.BOX_HI / 2 - eave.BOX_WALL - 22.0, eave.ENTRY_Z))


def wall_hole():
    """Where the box's cables go into the wall: through a 24 mm hole under it."""
    gx, _, gz = gland_out(ENTRY["lights"])
    return (BOX_X + (eave.ENTRY_X[ENTRY["lights"]] + eave.ENTRY_X[ENTRY["near"]]) / 2, 0.0, gz - 60.0)


def into_wall(entry):
    gx, gy, gz = gland_out(entry)
    hx, _, hz = wall_hole()
    return [(gx, gy, gz), (gx, gy, hz + 25), (hx, -6.0, hz), (hx + 8, CAV_Y, hz)]


def feed_path():
    """The box to the nearest light, the last: in through the hole under the box, down to the run, along."""
    hx, _, hz = wall_hole()
    bx, by, bz = back_pt(LIGHTS - 1)
    return into_wall(ENTRY["lights"]) + [(hx, CAV_Y, RUN_Z), (bx + 40, CAV_Y, RUN_Z), (bx + 8, by + 10, bz - 4), (bx, by, bz)]


def jumper_path(i):
    """From light i's back along the wall to light i - 1's, through the studs between."""
    ax, ay, az = back_pt(i)
    bx, by, bz = back_pt(i - 1)
    return [(ax, ay, az), (ax - 8, ay + 10, az - 4), (ax - 40, CAV_Y, RUN_Z), (bx + 40, CAV_Y, RUN_Z), (bx + 8, by + 10, bz - 4),
            (bx, by, bz)]


def sensor_path(which):
    """A pod's cable: straight back into the wall, down the cavity to the run, along to the box."""
    x, _, z = pod_pt((0.0, 0.0, 2.0), which)
    hx, _, hz = wall_hole()
    entry = ENTRY[which]
    pts = [(x, -2.0, z), (x, CAV_Y + 15, z - 10)]
    side = 1 if which == "far" else -1
    pts += [(x + side * 40, CAV_Y + 15, RUN_Z + 25), (hx - 30 if which == "far" else hx + 30, CAV_Y + 15, RUN_Z + 25)]
    pts.append((hx - side * 20, CAV_Y + 10, hz))
    return pts + list(reversed(into_wall(entry)))[1:]       # out through the hole under the box, up to its gland


def supply_path():
    gx, gy, gz = gland_out(ENTRY["supply"])
    x, z = SOCKET
    return [(gx, gy, gz), (gx, gy, gz - 25), (x - 15, -40.0, z + 60), (x - 15, -40.0, z + 38)]


def path_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def cut_m(pts, spare=0.3):
    return path_len(pts) / 1000 + spare


def feed_m():
    return cut_m(feed_path())


def jumper_m():
    return max(cut_m(jumper_path(i)) for i in range(1, LIGHTS)) if LIGHTS > 1 else 0.0


def cables():
    return union([wire(p, step.CABLE_D / 2, 14) for p in [feed_path()] + [jumper_path(i) for i in range(1, LIGHTS)]])


def sensor_cables():
    return union([wire(sensor_path(w), step.CABLE_D / 2, 14) for w in ("far", "near")])


def supply_cable():
    return wire(supply_path(), 2.0, 14)


# ================================================================= the sums (the planner re-does these in JavaScript)
def floor_lux(lm, spacing, n, hall_w, height):
    """The lux on the floor down the middle of the hall from n lights, spacing apart, each giving lm lumens, from the
    first light to the last, ten points a gap. Each light is a Lambertian source facing out of the wall: intensity
    lm / pi × cos(the angle off the wall's normal). The visor cuts its upper half, and what it cuts is lost."""
    s, w, h = spacing / 1000, hall_w / 2000, height / 1000
    pts = [k * s / 10 for k in range(10 * (n - 1) + 1)] if n > 1 else [0.0]
    out = []
    for x in pts:
        e = 0.0
        for i in range(n):
            dx = x - i * s
            d2 = dx * dx + w * w + h * h
            d = math.sqrt(d2)
            e += lm / math.pi * (w / d) * (h / d) / d2
        out.append(e)
    return out


def hall_plan(n=LIGHTS, spacing=SPACING, hall_w=HALL_W, height=LIGHT_Z, feed=None, jump=None, awg=step.CABLE_AWG,
              walk=WALK, glow=GLOW, white_vf=None, amber_vf=None, step_ms=STEP_MS, fade_ms=FADE_MS):
    """The step light's chain sums for the hall, the radars' power, and the light on the floor."""
    feed = feed_m() if feed is None else feed
    jump = (jumper_m() if LIGHTS > 1 else spacing / 1000 + 0.4) if jump is None else jump
    ch = step.chain_plan(n, feed, jump, awg, walk, glow, white_vf, amber_vf, spacing, step_ms, fade_ms)
    out = dict(ch)
    for k in ("full_w", "walk_w", "glow_w", "idle_w"):
        out[k] = ch[k] + SENSORS_W
    out["f1_ok"] = ch["amps"] + (step.BOARD_W + SENSORS_W) / step.SUPPLY_V <= step.F1_HOLD_A
    out["supply_ok"] = out["full_w"] <= 0.8 * step.SUPPLY_V * SUPPLY_A
    line = floor_lux(ch["lm_white"] * walk, spacing, n, hall_w, height)
    out["line"] = line
    out["lux_min"], out["lux_max"] = min(line), max(line)
    out["lux_mean"] = sum(line) / len(line)
    out["glow_min"] = min(floor_lux(ch["lm_amber"] * glow, spacing, n, hall_w, height))
    out["lux_ok"] = out["lux_min"] >= LUX_MIN
    del out["lux_walk"], out["lux_glow"]
    return out


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    fa, cp = step.face(), step.back_cap()
    # the lights clear the skirting, the sole plate and the studs
    if LIGHT_Z - step.FL_R < SKIRT_H + 8:
        bad.append(f"lights: the flange comes down to {LIGHT_Z - step.FL_R:.0f} mm, over the {SKIRT_H:.0f} mm skirting")
    if LIGHT_Z - HOLE_D / 2 < SOLE + 10:
        bad.append("lights: the hole is in the sole plate")
    if RUN_Z - 10 < SOLE + 10:
        bad.append("cables: the run through the studs is too near the sole plate")
    if step.BODY_L + step.CAP_LIP > PB + STUD[1] - 10:
        bad.append("lights: the tube and cap don't fit in the wall's cavity")
    wood = studs()
    for i in range(LIGHTS):
        v = vol(light_to_world(fa + cp, i) ^ wood)
        if v > 0.1:
            bad.append(f"light {i + 1}: it lands on a stud ({v:.0f} mm³): move it along, or the studs' first one")
        near = min(abs(LIGHT_XS[i] - x) for x in stud_xs())
        if near < STUD[0] / 2 + 17.2 + 40:
            bad.append(f"light {i + 1}: {near:.0f} mm from a stud's middle: too close to bore the stud from its hole")
    for w in ("far", "near"):
        near = min(abs(pod_x(w) - x) for x in stud_xs())
        if near < STUD[0] / 2 + POD_HOLE_D / 2 + 5:
            bad.append(f"{w} radar: its cable's hole lands on a stud")
    near = min(abs(wall_hole()[0] - x) for x in stud_xs())
    if near < STUD[0] / 2 + 14:
        bad.append("box: the hole under it lands on a stud")
    # the box over the skirting, the socket clear of it
    bz0 = BOX_Z - eave.BOX_HI / 2 - eave.BOX_WALL - 25.0
    if bz0 < SKIRT_H + 40 or wall_hole()[2] - 12 < SKIRT_H + 5:
        bad.append("box: its glands and the hole under it come down to the skirting")
    if SOCKET[0] - 43 < BOX_X + eave.BOX_WI / 2 + eave.BOX_WALL + 5:
        bad.append("socket: it runs into the box")
    if any(abs(x - BOX_X) < eave.BOX_WI / 2 + 40 for x in LIGHT_XS) and LIGHT_Z + step.FL_R > bz0:
        bad.append("box: it's over a light")
    # the pod and its radar
    v = vol(pod_body() ^ radar())
    if v > 0.5:
        bad.append(f"radar pod: the LD2410C runs into it ({v:.1f} mm³)")
    if RADAR[0] > POD[0] - 2 * POD_WALL - 1:
        bad.append("radar pod: the LD2410C doesn't fit between its walls")
    # the electrics and the light
    pl = hall_plan()
    if not pl["ok"]:
        bad.append(f"chain: the last light's strings have {pl['head_min']:.2f} V to spare, under the WS2811's {step.OUT_MIN_V} V")
    if not pl["f1_ok"]:
        bad.append(f"chain: {pl['amps']:.2f} A and the radars through the V2 board, over its {step.F1_HOLD_A} A polyfuse")
    if not pl["supply_ok"]:
        bad.append(f"supply: {pl['full_w']:.1f} W is over 80 % of a 12 V {SUPPLY_A:g} A supply")
    if not pl["feed_ok"]:
        bad.append(f"chain: the data feed is {feed_m():.1f} m, over {step.FEED_MAX_M:g} m")
    if not pl["lux_ok"]:
        bad.append(f"light: {pl['lux_min']:.1f} lux at the darkest point down the hall's middle, under {LUX_MIN:g}")
    return bad


# ================================================================= the parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, step_i=None):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["step"] = step_i
    return p


def B(fn):
    return lambda: box_to_world(fn())


EX_OUT = (0, -60, 0)
EX_BACK = (0, 60, 0)
EX_BOX, EX_LID = (0, -110, 0), (0, -220, 0)


def build_parts():
    pl = hall_plan()
    P = [
        part("floor", "Floor", floor, "floor", (0, 0, 0), "context", "Boards."),
        part("wall", "Plasterboard", wall_board, "plaster", (0, 0, 0), "context",
             f"{PB:g} mm, with a {HOLE_D:g} mm hole for each light, a 10 mm hole behind each radar and a 24 mm hole "
             "under the box. Its back skin is left off to show the cavity."),
        part("studs", "Studs", studs, "wood_dark", (0, 0, 0), "context",
             f"{STUD[0]:.0f} × {STUD[1]:.0f} mm at {STUD_PITCH:.0f} mm, bored 20 mm at {RUN_Z:.0f} mm for the cables."),
        part("skirting", "Skirting", skirting, "trim", (0, 0, 0), "context", f"{SKIRT_H:.0f} mm, both walls."),
        part("far_wall", "Far wall (cut away)", far_wall, "plaster", (0, 0, 0), "context", "Cut down so the hall shows."),
        part("socket", "Socket", socket, "trim", (0, 0, 0), "context", "The one by the box."),
    ]
    for i in range(LIGHTS):
        P += [
            part(f"lens_{i}", "Lens", lambda i=i: light_to_world(step.lens(), i), "diffuser", EX_OUT, "bought",
                 "A 30 × 2 mm opal acrylic disc, bedded in silicone against the flange.", "lens", glow=1.0, step_i=i),
            part(f"white_{i}", "Warm-white LEDs", lambda i=i: light_to_world(step.leds("white"), i), "led", EX_BACK, "bought",
                 f"Six 2835s, 2700 K: ≈{pl['lm_white']:.0f} lm at full.", "board", glow=2.0, step_i=i),
            part(f"amber_{i}", "Amber LEDs", lambda i=i: light_to_world(step.leds("amber"), i), "led_amber", EX_BACK, "bought",
                 f"Four 2835s, 590 nm: the night glow, ≈{pl['lm_amber']:.0f} lm at full.", "board", glow=2.0, step_i=i),
        ]
    P += [
        part("faces", "Faces", each(step.face), "printed_white", EX_OUT, "printed",
             f"{LIGHTS} of them: the step light's. The flange, the lens's seat and the tube into the wall. Print face down.",
             "face"),
        part("visors", "Visors", each(step.visor), "printed_white", (0, -90, 0), "printed",
             "Over each light's top half, so the light goes down on the floor and not into your eyes. Print base down.", "face"),
        part("face_screws", "#4 × 3/4 in screws", each(step.face_screws), "steel", (0, -90, 0), "bought",
             "Two a light, countersunk, through the visor and flange into plugs.", "face"),
        part("plugs", "Plasterboard plugs", plugs, "nylon_white", (0, -40, 0), "bought", "5 mm, two a light.", "face"),
        part("carriers", "Carriers", each(step.carrier), "printed", EX_BACK, "printed",
             "A ring between the lens and the board, with its two bosses. Print flat.", "board"),
        part("boards", "Step boards", each(step.pcb), "pcb", EX_BACK, "made",
             "The step light's 28 mm board: a WS2811 and ten LEDs, one pixel a light.", "board"),
        part("board_back", "Board parts", each(step.back_parts), "module", EX_BACK, "made",
             "The WS2811, the SS14, the resistors and the capacitor, on the back.", "board"),
        part("pads", "Wire pads", each(step.pads), "solder", EX_BACK, "made", "IN and OUT, each + D −.", "board"),
        part("board_screws", "M2 × 6 screws", each(step.board_screws), "steel", EX_BACK, "bought", "Self-tapping, two a board.",
             "board"),
        part("caps", "Back caps", each(step.back_cap), "printed", (0, 120, 0), "printed",
             "Close each tube against dust; the two cables through them. Indoors the O-ring can stay off. Print flat.", "cap"),
        part("tails", "Cable ends", each(step.tails), "cable", (0, 120, 0), "bought", "IN and OUT.", "cap"),
        part("cables", "Feed and jumpers", cables, "cable", (0, 0, 0), "bought",
             f"3-core {step.CABLE_AWG} AWG in the wall: a {feed_m():.1f} m feed from the box to the nearest light, and "
             f"{LIGHTS - 1} jumpers of {jumper_m():.1f} m along the wall.", "cables"),
        part("sensor_cables", "Radar leads", sensor_cables, "cable", (0, 0, 0), "bought",
             f"3-core: {cut_m(sensor_path('far')):.1f} m from the far end, {cut_m(sensor_path('near')):.1f} m from the near.",
             "sensors"),
        part("pods", "Radar pods", each_pod(pod_body), "printed_white", (0, -60, 0), "printed",
             f"One at each end of the hall, {POD_Z:.0f} mm up. The radar looks through the 1.6 mm front. Print back down.",
             "sensors"),
        part("radars", "LD2410C radars", each_pod(radar), "pcb_blue", (0, -60, 0), "bought",
             f"24 GHz presence: sees someone moving or standing still. On 5 V; OUT is 3.3 V. Set to {RADAR_RANGE / 1000:g} m.",
             "sensors"),
        part("pod_screws", "#6 × 1 in screws", each_pod(pod_screws), "steel", (0, -60, 0), "bought", "Two a pod, into plugs.",
             "sensors"),
        part("box", "Controller box", B(eave.box_body), "printed_white", (0, 0, 0), "printed",
             "The eave lights' box, on the wall by the socket at the near end. Print back down.", "box"),
        part("lid", "Box lid", B(eave.lid), "printed_white", EX_LID, "printed", "The eave lights' lid. Print face down.", "lid"),
        part("lid_screws", "M3 × 10 screws", B(eave.box_screws), "steel", EX_LID, "bought", "Four.", "lid"),
        part("board", "V2 control board", B(eave.board), "pcb", EX_BOX, "made",
             "Fitted for bullets (JP1 on 1-2, 12 V to J2): J2 drives the chain; the radars on J4's D8, D9 and V5.", "board_v2"),
        part("board_parts", "Board parts", B(eave.board_parts), "module", EX_BOX, "made", "The V2 board's parts.", "board_v2"),
        part("xiao", "XIAO ESP32-C6", B(eave.board_xiao), "pcb_black", EX_BOX, "bought",
             "Runs the sweep itself, so the hall works with Home Assistant down.", "board_v2"),
        part("box_inserts", "M3 heat-set inserts", B(eave.box_inserts), "brass", (0, 0, 0), "bought", "In the rim.", "box"),
        part("wagos", "WAGO 221-415 × 2", B(eave.wagos), "wago", EX_BOX, "bought", "12 V and GND.", "box"),
        part("fuses", "ATM inline fuse holders", B(eave.fuses), "fuse", EX_BOX, "bought", "1 A for the board and the lights.", "box"),
        part("glands", "Cable glands and plugs", B(eave.glands), "nylon", (0, 0, 0), "bought",
             "1/4 in NPT: 12 V in, the lights, two radars; plugs in the spares and the vent's hole.", "box"),
        part("supply", "12 V 1 A plug-in supply", plug_supply, "nylon_white", (0, -60, 0), "bought",
             "In the socket by the box, its lead cut and through the 12 V gland.", "power"),
        part("supply_cable", "12 V in", supply_cable, "cable_feed", (0, 0, 0), "bought", "The supply's own lead.", "power"),
    ]
    return P


PARTS = build_parts()


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= specs, viewer
PETG_DENSITY = 1.27
LINKS = {"planner": "hall_planner.html", "guide": "hall_build_guide.html", "viewer": "hall_light_viewer.html"}
PRINTED = {"face": step.face, "visor": step.visor, "carrier": step.carrier, "back cap": step.back_cap, "radar pod": pod_body,
           "box": eave.box_body, "lid": eave.lid, "gauge": gauge}


def printed_count():
    return {"face": LIGHTS, "visor": LIGHTS, "carrier": LIGHTS, "back cap": LIGHTS, "radar pod": 2, "box": 1, "lid": 1,
            "gauge": 1}


def grams(m):
    return m.volume() / 1000 * PETG_DENSITY


def specs():
    pl = hall_plan()
    n = printed_count()
    total_g = sum(grams(f()) * n[k] for k, f in PRINTED.items() if k != "gauge")
    return [
        ("Hall", f"{HALL_L / 1000:.1f} m long, {HALL_W / 1000:.1f} m wide · {LIGHTS} lights {SPACING / 1000:g} m apart, "
                 f"{LIGHT_Z:.0f} mm up, over a {SKIRT_H:.0f} mm skirting"),
        ("Light", f"The step light's lamp in each: six 2700 K LEDs (≈{pl['lm_white']:.0f} lm) and four amber · "
                  f"{pl['lux_min']:.1f} to {pl['lux_max']:.1f} lux down the hall's middle at {WALK * 100:.0f} %"),
        ("Fitting", f"A {HOLE_D:g} mm (1-3/8 in) hole in the plasterboard, two screws into plugs · a gauge on the skirting"),
        ("Chain", f"In the wall, through the studs: a {feed_m():.1f} m feed, {jumper_m():.1f} m jumpers, 3-core "
                  f"{step.CABLE_AWG} AWG · {pl['head_min']:.2f} V to spare at the last light"),
        ("Sensors", f"Two LD2410C radars in printed pods, {POD_Z:.0f} mm up at each end · D8 and D9 · they see someone "
                    "standing still"),
        ("Power", f"{pl['full_w']:.1f} W with every light full on · ≈{pl['walk_w']:.1f} W walking · {pl['idle_w']:.1f} W "
                  f"dark · a 12 V {SUPPLY_A:g} A plug-in supply"),
        ("Control", "V2 board in the eave lights' box, by a socket · ESPHome over Thread · the step light's firmware"),
        ("Print", f"≈{total_g:.0f} g PETG solid · no supports"),
    ]


def write_viewer(parts, path):
    pl = hall_plan()
    model = {
        "lights": [{"c": [round(v, 1) for v in light_pt((0.0, 0.0, 2.0), i)]} for i in range(LIGHTS)],
        "hall_l": HALL_L, "hall_w": HALL_W, "light_z": LIGHT_Z,
        "walk": WALK, "glow": GLOW, "step_ms": STEP_MS, "fade_ms": FADE_MS, "stay_s": STAY_S, "range": RADAR_RANGE,
        "far_pod": [round(v, 1) for v in pod_pt((0, 0, POD[2]), "far")],
        "near_pod": [round(v, 1) for v in pod_pt((0, 0, POD[2]), "near")],
        "views": {"hall": [[-1500, -HALL_W + 60, 1250], [2300, -250, 330]],
                  "above": [[-1300, -HALL_W - 2300, 1700], [HALL_L * 0.42, -HALL_W / 2 + 200, 200]],
                  "light": [[LIGHT_XS[1] + 260, -620, LIGHT_Z + 330], [LIGHT_XS[1], 0, LIGHT_Z - 40]],
                  "close": [[LIGHT_XS[1] + 90, -150, LIGHT_Z + 45], [LIGHT_XS[1], 0, LIGHT_Z]],
                  "wall": [[HALL_L - 1100, 1500, 900], [HALL_L - 900, PB, 320]],
                  "radar": [[pod_x("near") - 250, -420, POD_Z + 120], [pod_x("near"), 0, POD_Z]]},
        "specs": specs(), "check": {"lux_min": round(pl["lux_min"], 3)}, "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(parts[key].volume() / 1000 * PETG_DENSITY, 1) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "step")}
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
          "steel": "#9aa0a6", "cable": "#26282a", "cable_feed": "#3b3f44", "pcb": "#1f5a40", "pcb_black": "#1d1f1e",
          "pcb_blue": "#2a4f8a", "module": "#2d4a6b", "solder": "#c9ccd0", "brass": "#c9a24a", "wago": "#e9ecef",
          "fuse": "#c2352b", "nylon": "#202020", "nylon_white": "#f1f0ea", "floor": "#b58e62", "plaster": "#e9e6e0",
          "trim": "#f6f5f1", "wood_dark": "#b89a74"}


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

    skip = ("box_inserts", "lid_screws", "board_screws", "plugs")
    scene = [(parts[p["key"]], p["mat"], 1) for p in PARTS if p["key"] not in skip]
    shot("hall", scene, [(-1500, -HALL_W + 60, 1250), (2300, -250, 330), (0, 0, 1)])
    x1 = LIGHT_XS[1]
    near = [(parts[p["key"]], p["mat"], 1) for p in PARTS
            if p["key"] in ("floor", "wall", "skirting", "faces", "visors", "face_screws", "lens_1", "lens_0", "lens_2")]
    shot("light", near, [(x1 + 260, -620, LIGHT_Z + 330), (x1, 0, LIGHT_Z - 40), (0, 0, 1)], size=(1200, 900))
    # one light in the wall, cut down its middle
    cut = box(0, -80, -80, 80, 80, 80)
    board = box(-40, -60, -PB, 0, 60, 0) - cyl(HOLE_D / 2, -PB - 1, 1)
    one = [(step.face() - cut, "printed_white", 1), (step.visor() - cut, "printed_white", 1), (step.carrier() - cut, "printed", 1),
           (step.back_cap() - cut, "printed", 1), (step.lens() - cut, "diffuser", 1), (step.pcb() - cut, "pcb", 1),
           (step.leds("white") - cut, "led", 1), (step.leds("amber") - cut, "led_amber", 1),
           (step.back_parts() - cut, "module", 1), (step.face_screws(), "steel", 1), (step.board_screws(), "steel", 1),
           (step.tails(), "cable", 1), (board, "plaster", 1)]
    shot("section", one, [(150, 60, 40), (0, 0, -12), (0, 1, 0)], size=(1200, 900))
    wall = [(parts[k], m, 1) for k, m in (("studs", "wood_dark"), ("wall", "plaster"), ("floor", "floor"), ("cables", "cable"),
                                          ("sensor_cables", "cable"), ("caps", "printed"), ("tails", "cable"),
                                          ("box", "printed_white"), ("glands", "nylon"), ("faces", "printed_white"),
                                          ("pods", "printed_white"))]
    shot("wall", wall, [(HALL_L - 1100, 1500, 900), (HALL_L - 900, PB, 320), (0, 0, 1)], size=(1300, 950))
    cutp = box(0, -80, -10, 80, 80, 40)
    pod = [(pod_body() - cutp, "printed_white", 1), (radar(), "pcb_blue", 1), (pod_screws(), "steel", 1),
           (box(-50, -70, -PB, 50, 70, 0) - cyl(POD_HOLE_D / 2, -PB - 1, 1), "plaster", 1)]
    shot("pod", pod, [(110, -30, 120), (0, 0, 6), (0, 1, 0)], size=(900, 900))
    g = gauge()
    shot("gauge", [(g, "printed_white", 1)], [(160, -200, 330), (0, -45, 5), (0, 1, 0)], size=(900, 900))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG


def petg_config():
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    return M.BAMBU_CONFIG


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def face_down(m):
    return flat(m.rotate((180, 0, 0)))


def fit_plates():
    """PLA, before the set: one light (the tube in a test hole, the lens's seat, the carrier, the cap), a radar pod
    (the LD2410C on its ledges) and the gauge, which can stay PLA."""
    return [("1 Fit check - one light, a pod and the gauge",
             [("Face", face_down(step.face())), ("Visor", flat(step.visor())), ("Carrier", flat(step.carrier())),
              ("Back cap", flat(step.back_cap())), ("Radar pod", flat(pod_body())), ("Gauge", flat(gauge()))])]


def petg_plates():
    faces, rest = [], []
    for k in range(LIGHTS):
        faces += [(f"Face {k + 1}", face_down(step.face())), (f"Visor {k + 1}", flat(step.visor()))]
        rest += [(f"Carrier {k + 1}", flat(step.carrier())), (f"Back cap {k + 1}", flat(step.back_cap()))]
    rest += [(f"Radar pod {k + 1}", flat(pod_body())) for k in range(2)]
    return [("1 Hall light - box", [("Box", flat(eave.box_body()))]),
            ("2 Hall light - lid", [("Lid", flat(eave.lid().rotate((180, 0, 0))))]),
            ("3 Hall light - faces and visors", faces),
            ("4 Hall light - carriers, caps and pods", rest)]


# ================================================================= planner
def write_planner(path):
    pl = hall_plan()
    plan = {"supply_v": step.SUPPLY_V, "bridge_v": step.BRIDGE_V, "d1_v": step.D1_V, "ch_ma": step.CH_MA,
            "idle_ma": step.IDLE_MA, "strings": step.STRINGS, "out_min_v": step.OUT_MIN_V, "awg": step.AWG_OHM_M,
            "cable_awg": step.CABLE_AWG, "f1_hold_a": step.F1_HOLD_A, "board_w": step.BOARD_W,
            "feed_max_m": step.FEED_MAX_M, "on_tread": step.ON_TREAD, "patch_w": step.PATCH_W,
            "sensors_w": SENSORS_W, "supply_a": SUPPLY_A, "lux_min": LUX_MIN,
            "walk": WALK, "glow": GLOW, "step_ms": STEP_MS, "fade_ms": FADE_MS, "stay_s": STAY_S,
            "lights": LIGHTS, "spacing": SPACING, "hall_w": HALL_W, "height": LIGHT_Z,
            "feed_m": round(feed_m(), 1), "jump_m": round(jumper_m(), 1), "jump_slack": round(jumper_m() - SPACING / 1000, 2),
            "sensor_m": [round(cut_m(sensor_path("far")), 1), round(cut_m(sensor_path("near")), 1)],
            "leds_w": step.LEDS_W, "leds_a": step.LEDS_A, "pins": PINS,
            "check": {"lux_min": round(pl["lux_min"], 4), "full_w": round(pl["full_w"], 3)}}
    tpl = open(os.path.join(HERE, "hall_planner_template.html")).read()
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


BOM_SECTIONS = (("light", "Each light"), ("board", "Each step board"), ("hall", "The hall"), ("control", "The controller"))


def write_bom():
    rows = bom_rows()
    n = printed_count()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Hall light: bill of materials", "",
          f"Generated by `hall_light.py` from `bom.csv` and the model, for a hall of {LIGHTS} lights.",
          "Prices are rough (US dollars, 2026-12-08). \"Each\" rows are per light: multiply by the lights.", "",
          "## Printed (PETG; the gauge in anything)", "", "| Part | Qty | PETG each |", "| --- | ---: | ---: |"]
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
    pl = hall_plan()
    print(f"  {LIGHTS} lights in a {HALL_L / 1000:.1f} m hall: feed {feed_m():.2f} m, jumpers {jumper_m():.2f} m; "
          f"{pl['v_last']:.2f} V at the last, {pl['head_min']:.2f} V to spare", file=sys.stderr)
    print(f"  {pl['full_w']:.1f} W full, {pl['walk_w']:.1f} W walking, {pl['idle_w']:.2f} W dark; down the middle "
          f"{pl['lux_min']:.1f} to {pl['lux_max']:.1f} lux walking, {pl['glow_min']:.2f} lux glowing; radars' leads "
          f"{cut_m(sensor_path('far')):.1f} m and {cut_m(sensor_path('near')):.1f} m", file=sys.stderr)


if __name__ == "__main__":
    summary()
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "hall_light_viewer.html"))
    write_planner(os.path.join(OUT, "hall_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "hall_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(petg_plates(), os.path.join(OUT, "hall_light_petg_set.3mf"), petg_config())
    render_previews(parts)
    sys.path.insert(0, HERE)            # this folder's build_guide, not the eave lights' or the step light's
    sys.modules.pop("build_guide", None)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "hall_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "hall_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
