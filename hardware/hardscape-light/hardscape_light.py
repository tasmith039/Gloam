"""
Hardscape light - concept model.

A line of warm-white light under the cap of a garden seat wall. 12 V COB strip in a 17 × 7 mm aluminium channel sits
just under the cap's overhang, lens down, so it washes the wall's face and the paving in front without being seen
from a standing height. Printed clips hold the channel, one plug and screw each into the wall's face. Each wall is a
zone: the model has a seat wall and a return wall at a right angle, two zones, each dimmed on its own.

The control is the eave lights' box on the back of the wall: the V2 board (power and logic only) and the two zones'
MOSFET modules on a printed bridge over the fuses. A 12 V IP67 supply beside it feeds it. A lead runs from each
channel's end down the wall's end and along its back to the box. Home Assistant sees each zone as a dimmable light
through ESPHome over Thread, and the box keeps an evening schedule on its own clock.

Printed (ASA; PLA first to check the fits):
  cap clip     - screws to the wall's face under the cap; the channel snaps up into its cradle. Print it on its side.
  lead clip    - holds a zone's lead to the wall's end and back. Print it on its side.
  box          - the eave lights' box, with two bosses added for the bridge. Prints back down.
  lid          - the eave lights' lid.
  bridge       - a plate on the two bosses, over the fuses, that carries the two MOSFET modules.
Bought: 12 V COB strip, aluminium channel with diffusers and end caps, two MOSFET modules, a 12 V IP67 supply, cable,
glands, WAGOs and fuse holders, plugs and screws. See bom.csv.

Parametric: each zone's strip.
    ../../.venv/bin/python hardscape_light.py                          # 2000 mm and 1200 mm of strip
    ../../.venv/bin/python hardscape_light.py --zone1 3000 --zone2 600  # a longer seat wall, a short return
    ../../.venv/bin/python hardscape_light.py --quick                  # checks only

Frames: "world": Z up, the ground at z = 0. The seat wall runs along +X from x = 0 with its face at y = 0, its body
behind (+Y) and the patio in front (-Y). The return wall's face is at x = XB, facing -X, and it runs along -Y from the
seat wall. "run" k: one wall's own frame, X along it from its end (the corner for the return wall), its face at y = 0,
the wall behind; run_to_world() places it. "box": the eave lights' box frame; box_to_world() puts it on the seat wall's
back.

Run:   ../../.venv/bin/python hardscape_light.py  ->  out/hardscape_light_viewer.html, out/wall_planner.html,
       out/hardscape_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
import spotlight as v1  # noqa: E402  shapes, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the heat-set insert's hole
import eave_lights as eave  # noqa: E402  the controller box, its lid, the board's place in it, the glands
from spotlight import box, poly, wire  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the walls (world frame)
Z1_L = _arg("--zone1", 2000.0)     # zone 1's strip, along the seat wall
Z2_L = _arg("--zone2", 1200.0)     # zone 2's, along the return wall
END_GAP = 40.0                     # each strip stops this far from its wall's end or the corner
WALL_T, WALL_H = 300.0, 600.0      # a seat wall of 400 × 200 × 300 blocks, three courses
BLOCK_L, COURSE = 400.0, 200.0
JOINT = 4.0                        # the joints between blocks, drawn as a gap this wide
CAP_T, CAP_OVER = 50.0, 30.0       # the cap: 50 mm thick, 30 mm over every face
CAP_PIECE = 600.0
WALL_A = Z1_L + WALL_T + 2 * END_GAP          # the seat wall's length, x 0..WALL_A
XB = WALL_A - WALL_T                           # the return wall's face
WALL_B = Z2_L + 2 * END_GAP                    # the return wall's length, from the seat wall's face
RUNS = [(Z1_L, WALL_A), (Z2_L, WALL_B)]        # each zone: its strip and its wall's length along the run

# ================================================================= the channel and its clips (run frame)
CH_W, CH_H, CH_T = 17.0, 7.0, 1.2  # a 17 × 7 mm aluminium channel (a "1707"), lens down
CH_Y = (-25.5, -8.5)               # its back 8.5 mm off the wall's face, its front 4.5 mm in from the cap's edge
CH_Z0 = WALL_H - 2.0 - CH_H        # its lens; its top is 2 mm under the cap
CH_PAST = 5.0                      # the channel goes this far past each end of the strip
END_CAP_T = 2.0
STRIP_W = 10.0
CLIP_W = 14.0                      # each clip, along the run
CLIP_PITCH = 450.0                 # clips no further apart than this
FIT = 0.2                          # each side, the channel in the cradle
LIP = 1.0                          # the cradle's lips under the channel's edges
LIP_T = 1.4
PLATE_T = 3.0                      # the clip's plate on the wall
PLATE_Z0 = 562.0
SCREW_Z = 572.0                    # a 4 mm screw in a 5 mm wall plug, under the cradle
SCREW_D, SCREW_HEAD_D = 4.4, 8.4
LEAD_D = 6.0                       # each zone's lead: 2-core 18 AWG (0.75 mm²) outdoor cable. Measure yours
LEAD_OFF = 2.0 + LEAD_D / 2 + 0.1  # the lead's centre off the wall, in a lead clip
LEAD_Z = 40.0                      # the leads along the wall's back, this far up
LEAD_CLIP_W = 8.0

# ================================================================= the box (box frame: the eave lights' box)
BOX_X, BOX_Z = 600.0, 330.0        # the box's centre on the seat wall's back
BR_Z0, BR_T = 34.0, 2.5            # the bridge: a plate on two bosses, over the fuses
BR_X, BR_Y = (4.0, 87.5), (-40.0, -2.0)
BOSSES = [(8.0, -36.0), (84.0, -36.0)]
BOSS_R = 4.5
MOD = (34.0, 17.0, 1.6)            # a MOSFET module (AOD4184 or D4184): measure yours
MOD_X = [50.0, 12.0]               # zone 1, zone 2: zone 1 nearer its gland
MOD_Y0 = -27.0
MOD_Z0 = BR_Z0 + BR_T + 1.0        # on foam tape
ENTRIES = ["Vent", "12 V in from the supply", "Zone 2", "Zone 1", "Spare", "Spare", "Spare"]
ENTRY = {"supply": 1, "zone2": 2, "zone1": 3}

# ================================================================= the supply (world frame)
PSU = (162.5, 42.5, 32.0)          # a Mean Well LPV-60-12, lying along X on the wall's back
PSU_AT = (840.0, 330.0)            # its centre: x, z


# ================================================================= helpers
def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if len(ms) > 1 else (ms[0] if ms else Manifold())


def rect(y0, z0, y1, z1):
    return CrossSection.square((y1 - y0, z1 - z0)).translate((y0, z0))


def along_x(cs, x0, x1):
    """A (y, z) cross-section run along X from x0 to x1."""
    return cs.extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))


def run_to_world(m, k):
    return m if k == 0 else m.rotate((0, 0, -90)).translate((XB, 0, 0))


def run_pt(p, k):
    x, y, z = p
    return (x, y, z) if k == 0 else (XB + y, -x, z)


def box_to_world(m):
    return m.rotate(eave.BOX_TO_WORLD_ROT).translate((BOX_X, WALL_T, BOX_Z))


def box_pt(p):
    x, y, z = p
    return (BOX_X - x, WALL_T + z, BOX_Z + y)


# ================================================================= the walls
def wall_blocks(length):
    """One wall in its run frame: blocks in stretcher bond with drawn joints, on a mortar core."""
    out = [box(JOINT, JOINT, 0, length - JOINT, WALL_T - JOINT, WALL_H - 0.5)]
    for c in range(int(WALL_H // COURSE)):
        z0 = c * COURSE
        x = -BLOCK_L / 2 if c % 2 else 0.0
        while x < length:
            a, b = max(0.0, x), min(length, x + BLOCK_L)
            if b - a > 20:
                out.append(box(a + (JOINT / 2 if a > 0 else 0), 0, z0 + (JOINT / 2 if c else 0),
                               b - (JOINT / 2 if b < length else 0), WALL_T, z0 + COURSE - JOINT / 2))
            x += BLOCK_L
    return union(out)


def wall_caps(x0, length):
    """The cap stones in a run frame: CAP_PIECE long, from x0, over the wall by CAP_OVER."""
    out = []
    x = x0
    while x < length + CAP_OVER - 1:
        b = min(length + CAP_OVER, x + CAP_PIECE)
        out.append(box(x + 1.5, -CAP_OVER, WALL_H, b - 1.5, WALL_T + CAP_OVER, WALL_H + CAP_T))
        x = b
    return union(out)


def walls():
    return wall_blocks(WALL_A) + run_to_world(wall_blocks(WALL_B), 1)


def caps():
    a = wall_caps(-CAP_OVER, WALL_A)
    b = run_to_world(wall_caps(CAP_OVER, WALL_B), 1)
    return a + b


# ================================================================= the ground
PATIO = (-900.0, -WALL_B - 600.0, XB - 6.0, -6.0)     # x0, y0, x1, y1


def lawn():
    return box(-1600, -WALL_B - 1800, -40, WALL_A + 1600, WALL_T + 1600, -1.0)


def patio():
    x0, y0, x1, y1 = PATIO
    out = []
    p = 600.0
    x = x1
    while x > x0 + 1:
        y = y1
        while y > y0 + 1:
            out.append(box(max(x0, x - p) + 3, max(y0, y - p) + 3, -40, x - 3, y - 3, 0.0))
            y -= p
        x -= p
    return union(out)


def gravel():
    x0, y0, x1, y1 = PATIO
    return box(x0, y0, -40, x1, y1, -6.0)


def planters():
    return union([cyl(170, 0, 380, x, y, 48) - cyl(150, 340, 400, x, y, 48) for x, y in [(-500, -500), (XB - 420, -WALL_B - 300)]])


def foliage():
    return union([Manifold.sphere(1, 24).scale((210, 210, 160)).translate((x, y, 470)) for x, y in [(-500, -500), (XB - 420, -WALL_B - 300)]])


# ================================================================= the light, in a run frame
def strip_x(k):
    return END_GAP, END_GAP + RUNS[k][0]


def channel(k):
    a, b = strip_x(k)
    y0, y1 = CH_Y
    outer = box(a - CH_PAST, y0, CH_Z0, b + CH_PAST, y1, CH_Z0 + CH_H)
    inner = box(a - CH_PAST - 1, y0 + CH_T, CH_Z0 - 1, b + CH_PAST + 1, y1 - CH_T, CH_Z0 + CH_H - CH_T)
    return outer - inner


def diffuser(k):
    a, b = strip_x(k)
    return box(a - CH_PAST, CH_Y[0] + CH_T, CH_Z0 + 0.3, b + CH_PAST, CH_Y[1] - CH_T, CH_Z0 + 1.5)


def end_caps(k):
    a, b = strip_x(k)
    y0, y1 = CH_Y
    out = []
    for x0, x1 in ((a - CH_PAST - END_CAP_T, a - CH_PAST), (b + CH_PAST, b + CH_PAST + END_CAP_T)):
        out.append(box(x0, y0 - 0.4, CH_Z0 - 0.4, x1, y1 + 0.4, CH_Z0 + CH_H + 0.4))
    return union(out)


def strip_y():
    return (CH_Y[0] + CH_Y[1]) / 2


def strip(k):
    a, b = strip_x(k)
    z = CH_Z0 + CH_H - CH_T
    return box(a, strip_y() - STRIP_W / 2, z - 0.4, b, strip_y() + STRIP_W / 2, z)


def strip_leds(k):
    a, b = strip_x(k)
    z = CH_Z0 + CH_H - CH_T - 0.4
    return box(a, strip_y() - 2.5, z - 0.6, b, strip_y() + 2.5, z)


def clip_xs(k):
    a, b = strip_x(k)
    n = math.ceil((b - a - 40) / CLIP_PITCH) + 1
    return [float(x) for x in np.linspace(a + 20, b - 20, n)]


def clip_cs():
    y0, y1 = CH_Y[0] - FIT, CH_Y[1] + FIT
    zb = CH_Z0 - FIT
    top = CH_Z0 + CH_H
    plate = rect(-PLATE_T, PLATE_Z0, 0, top)
    body = rect(y0 - 1.6, zb - LIP_T, -PLATE_T + 0.01, top)
    gusset = poly([(-PLATE_T + 0.01, zb - LIP_T + 0.01), (-12.0, zb - LIP_T + 0.01), (-PLATE_T + 0.01, SCREW_Z + 6.0)])
    cavity = rect(y0, zb, y1, top + 1)
    slot = rect(y0 + LIP, zb - LIP_T - 1, y1 - LIP, zb + 0.01)
    lead_in = poly([(y0 - 1.6 - 0.01, zb - LIP_T - 0.01), (y0 + LIP + 0.01, zb - LIP_T - 0.01), (y0 + LIP + 0.01, zb - LIP_T + 0.8),
                    (y0 - 1.6 - 0.01, zb - LIP_T + 0.01)])
    return (plate + body + gusset) - cavity - slot - lead_in


def _screw_axis(m, x):
    """A part made on Z (z = 0 at the plate's front face, +Z into the wall) onto the clip's screw axis at x."""
    return m.rotate((-90, 0, 0)).translate((x, -PLATE_T, SCREW_Z))


def cap_clip(x=0.0):
    """Screws to the wall's face under the cap; the channel snaps up into its cradle, past the front lip. Print it on
    its side, an end face on the bed, so the lips flex along the layers."""
    m = along_x(clip_cs(), x - CLIP_W / 2, x + CLIP_W / 2)
    h = (SCREW_HEAD_D - SCREW_D) / 2
    csk = v1.revolve([(0, -0.01), (SCREW_HEAD_D / 2, -0.01), (SCREW_D / 2, h), (0, h)], 32)
    return m - _screw_axis(cyl(SCREW_D / 2, -1, PLATE_T + 1, 0, 0, 24) + csk, x)


def clip_screw(x=0.0):
    h = (SCREW_HEAD_D - SCREW_D) / 2
    head = v1.revolve([(0, 0.2), (SCREW_HEAD_D / 2 - 0.3, 0.2), (SCREW_D / 2 - 0.4, h), (0, h)], 24)
    return _screw_axis(head + cyl(2.0, h - 0.1, 34.0, 0, 0, 16), x)


def run_clips(k):
    return union([cap_clip(x) for x in clip_xs(k)])


def run_clip_screws(k):
    return union([clip_screw(x) for x in clip_xs(k)])


# ================================================================= the leads
def lead_clip():
    """A clip for a lead, in its own frame: the wall is the plane z = 0 and the clip is in front of it, its plate at
    z -2..0, the lead along X at z = -LEAD_OFF, the screw at y = 9. The lead snaps in through the mouth. Print it on
    its side."""
    zc = -LEAD_OFF
    ri = LEAD_D / 2 + 0.15
    ro = ri + 1.6
    mouth_w = 0.72 * LEAD_D
    plate = rect(-ro, -2.0, 14.0, 0.0)
    ring = CrossSection.circle(ro, 48).translate((0, zc)) - CrossSection.circle(ri, 48).translate((0, zc))
    mouth = CrossSection.square((mouth_w, ro + 1)).translate((-mouth_w / 2, zc - ro - 1))
    lead_in = poly([(-mouth_w / 2, zc - ri + 0.2), (mouth_w / 2, zc - ri + 0.2), (mouth_w / 2 + 1.6, zc - ro - 0.5),
                    (-mouth_w / 2 - 1.6, zc - ro - 0.5)])
    web = poly([(-ro, -1.99), (ro, -1.99), (0.6 * ro, zc), (-0.6 * ro, zc)])
    cs = (plate + ring + web) - mouth - lead_in - CrossSection.circle(ri, 48).translate((0, zc))
    m = cs.extrude(LEAD_CLIP_W).rotate((90, 0, 90)).translate((-LEAD_CLIP_W / 2, 0, 0))
    hole = cyl(SCREW_D / 2, -3, 1, 0, 9.0, 24)
    h = (SCREW_HEAD_D - SCREW_D) / 2
    csk = v1.revolve([(0, -2.01), (SCREW_HEAD_D / 2, -2.01), (SCREW_D / 2, -2.0 + h), (0, -2.0 + h)], 32).translate((0, 9.0, 0))
    return m - hole - csk


def lead_clip_screw():
    h = (SCREW_HEAD_D - SCREW_D) / 2
    head = v1.revolve([(0, -2.0), (SCREW_HEAD_D / 2 - 0.3, -2.0), (SCREW_D / 2 - 0.4, -2.0 + h), (0, -2.0 + h)], 24)
    return (head + cyl(2.0, -2.0 + h - 0.1, 30.0, 0, 0, 16)).translate((0, 9.0, 0))


# where the lead clips go: (run, face, along, height). face "end": the wall's far end (outward +X in the run frame,
# the lead vertical); "start": the seat wall's own end at x = 0 (outward -X); "back": the wall's back (outward +Y,
# the lead along X at LEAD_Z).
def lead_clip_spots():
    spots = [(0, "start", 20.0, z) for z in (220.0, 460.0)]
    spots += [(0, "back", x, LEAD_Z) for x in (150.0, 420.0)]
    spots += [(1, "end", 20.0, z) for z in (220.0, 460.0)]
    n = max(1, round((WALL_B - 200) / CLIP_PITCH))
    spots += [(1, "back", float(x), LEAD_Z) for x in np.linspace(150, WALL_B - 150, n)]
    xs = np.linspace(WALL_A - 200, BOX_X + 180, max(2, math.ceil((WALL_A - BOX_X - 380) / CLIP_PITCH) + 1))
    spots += [(0, "back", float(x), LEAD_Z) for x in xs]
    return spots


def _clip_place(m, spot):
    k, face, a, z = spot
    length = WALL_A if k == 0 else WALL_B
    if face == "start":
        m = m.rotate((0, 90, 0)).translate((0, a, z))
    elif face == "end":
        m = m.rotate((0, -90, 0)).translate((length, a, z))
    else:
        m = m.rotate((90, 0, 0)).translate((a, WALL_T, z))
    return run_to_world(m, k)


def lead_clips():
    c = lead_clip()
    return union([_clip_place(c, s) for s in lead_clip_spots()])


def lead_clip_screws():
    s_ = lead_clip_screw()
    return union([_clip_place(s_, s) for s in lead_clip_spots()])


def gland_out(entry):
    """Where a lead leaves a gland under the box, in the world: the gland's outer end."""
    return box_pt((eave.ENTRY_X[entry], -eave.BOX_HI / 2 - eave.BOX_WALL - 22.0, eave.ENTRY_Z))


def lead_path(k):
    """A zone's lead from its channel's end cap to its gland, in the world."""
    yc, zc = strip_y(), CH_Z0 + CH_H / 2
    gx, gy, gz = gland_out(ENTRY[f"zone{k + 1}"])
    if k == 0:
        a, _ = strip_x(0)
        o = -LEAD_OFF
        pts = [(a - CH_PAST - END_CAP_T, yc, zc), (o - 6, yc, zc), (o, 20.0, zc - 20), (o, 20.0, LEAD_Z + 30),
               (o, 30.0, LEAD_Z), (o, WALL_T + LEAD_OFF, LEAD_Z),
               (gx - 30, WALL_T + LEAD_OFF, LEAD_Z), (gx, WALL_T + LEAD_OFF + 6, LEAD_Z + 30), (gx, gy, gz - 40), (gx, gy, gz)]
        return pts
    _, b = strip_x(1)
    e = WALL_B + LEAD_OFF
    local = [(b + CH_PAST + END_CAP_T, yc, zc), (e + 6, yc, zc), (e, 20.0, zc - 20), (e, 20.0, LEAD_Z + 30),
             (e, 30.0, LEAD_Z), (e, WALL_T + LEAD_OFF, LEAD_Z), (0.0, WALL_T + LEAD_OFF, LEAD_Z)]
    pts = [run_pt(p, 1) for p in local]
    pts += [(WALL_A + LEAD_OFF, WALL_T + LEAD_OFF, LEAD_Z),
            (gx + 30, WALL_T + LEAD_OFF, LEAD_Z), (gx, WALL_T + LEAD_OFF + 6, LEAD_Z + 30), (gx, gy, gz - 40), (gx, gy, gz)]
    return pts


def path_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def feed_m(k):
    """A zone's lead, to cut: its path, 300 mm inside the box and 300 mm spare."""
    return (path_len(lead_path(k)) + 600) / 1000


def leads():
    return union([wire(lead_path(k), LEAD_D / 2, 16) for k in (0, 1)])


# ================================================================= the box
def bosses():
    return union([cyl(BOSS_R, eave.BOX_BACK - 0.01, BR_Z0, x, y, 32) for x, y in BOSSES])


def boss_holes():
    return union([cyl(v2.INSERT_D / 2, BR_Z0 - 6, BR_Z0 + 1, x, y, 32) for x, y in BOSSES])


def hs_box():
    """The eave lights' box, with two bosses for the bridge. Print it back down, as the eave lights' box."""
    return (eave.box_body() + bosses()) - boss_holes()


def bridge():
    """A plate on the two bosses, over the fuses. The modules sit on it on foam tape, a zip tie through the slots
    round each. Print it plate down, the ribs up."""
    x0, x1 = BR_X
    y0, y1 = BR_Y
    plate = box(x0, y0, BR_Z0, x1, y1, BR_Z0 + BR_T)
    ribs = [box(14.0, y, BR_Z0 - 4.0, 78.0, y + 2.0, BR_Z0 + 0.01) for y in (y0, y1 - 2.0)]
    holes = [cyl(1.7, BR_Z0 - 1, BR_Z0 + BR_T + 1, x, y, 24) for x, y in BOSSES]
    slots = [box(x + 15.0, MOD_Y0 + s, BR_Z0 - 1, x + 19.0, MOD_Y0 + s + 2.2, BR_Z0 + BR_T + 1)
             for x in MOD_X for s in (-3.0, MOD[1] + 0.8)]
    return union([plate] + ribs) - union(holes + slots)


def bridge_screws():
    return union([cyl(2.75, BR_Z0 + BR_T, BR_Z0 + BR_T + 2.4, x, y, 24) + cyl(1.5, BR_Z0 - 5.5, BR_Z0 + BR_T, x, y, 16)
                  for x, y in BOSSES])


def bridge_inserts():
    return union([cyl(v2.INSERT_D / 2 + 0.3, BR_Z0 - 5.7, BR_Z0, x, y, 24) - cyl(1.5, BR_Z0 - 6, BR_Z0 + 1, x, y, 16)
                  for x, y in BOSSES])


def mod_pcbs():
    return union([box(x, MOD_Y0, MOD_Z0, x + MOD[0], MOD_Y0 + MOD[1], MOD_Z0 + MOD[2]) for x in MOD_X])


def mod_terminals():
    z = MOD_Z0 + MOD[2]
    return union([box(x + 2.0, MOD_Y0, z, x + 22.0, MOD_Y0 + 7.5, z + 10.0) for x in MOD_X])


def mod_parts():
    z = MOD_Z0 + MOD[2]
    out = []
    for x in MOD_X:
        out.append(box(x + 24.0, MOD_Y0 + 4.0, z, x + 30.5, MOD_Y0 + 10.0, z + 2.3))          # the MOSFET
        out.append(box(x + 25.0, MOD_Y0 + 13.0, z, x + 32.0, MOD_Y0 + 15.6, z + 8.5))         # the signal pins
        out.append(box(x + 18.0, MOD_Y0 + 12.0, z, x + 20.0, MOD_Y0 + 14.0, z + 1.0))        # its LED
    return union(out)


def box_wires():
    """The cores inside: each zone's lead from its gland up past the bridge to its module's output, and the PWM wires
    from the board's J4. Drawn, not checked."""
    out = []
    for k, x0 in enumerate(MOD_X):
        ex = eave.ENTRY_X[ENTRY[f"zone{k + 1}"]]
        gy = -eave.BOX_HI / 2 + 6.0
        for dx, r in ((-1.5, 0.9), (1.5, 0.9)):
            out.append(wire([(ex + dx, gy, eave.ENTRY_Z), (ex + dx, -43.0, BR_Z0 + 16), (x0 + 12 + dx * 2, MOD_Y0 - 2, BR_Z0 + 16),
                             (x0 + 12 + dx * 2, MOD_Y0 + 3.5, MOD_Z0 + MOD[2] + 10.5)], r, 10))
        out.append(wire([(x0 + 28.5, MOD_Y0 + 14.3, MOD_Z0 + 11), (x0 + 28.5, MOD_Y0 + 24, MOD_Z0 + 16),
                         (-14.0 + 6 * k, 24.0, MOD_Z0 + 16), (-14.0 + 6 * k, 30.0, eave.BOARD_Z0 + 4)], 0.6, 8))
    return union(out)


def supply():
    x, z = PSU_AT
    L, W, T = PSU
    body = box(x - L / 2, WALL_T, z - W / 2, x + L / 2, WALL_T + T, z + W / 2)
    tabs = union([box(x + s * (L / 2) - (0 if s > 0 else 10), WALL_T, z - W / 2 + 6, x + s * (L / 2) + (10 if s > 0 else 0),
                      WALL_T + 3, z + W / 2 - 6) for s in (-1, 1)])
    return body + tabs


def supply_leads():
    x, z = PSU_AT
    L = PSU[0]
    gx, gy, gz = gland_out(ENTRY["supply"])
    dc = wire([(x - L / 2, WALL_T + 18, z), (x - L / 2 - 40, WALL_T + 22, z - 10), (gx + 20, gy, gz - 70), (gx, gy, gz - 30), (gx, gy, gz)],
              3.0, 14)
    ac = wire([(x + L / 2, WALL_T + 18, z), (x + L / 2 + 60, WALL_T + 22, z - 20), (x + L / 2 + 90, WALL_T + 30, 60),
               (WALL_A + 900, WALL_T + 220, 0)], 3.5, 14)
    return dc, ac


# ================================================================= the parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, zone=None):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["zone"] = zone
    return p


def B(fn):
    return lambda: box_to_world(fn())


def R(fn, k):
    return lambda: run_to_world(fn(k), k)


EX_FRONT = [(0, -90, 0), (-90, 0, 0)]      # out from each wall's face
EX_DOWN = (0, 0, -70)
EX_BOX, EX_LID = (0, 110, 0), (0, 220, 0)


def build_parts():
    pl = run_plan()
    P = [
        part("lawn", "Lawn", lawn, "lawn", (0, 0, 0), "context", "Lawn."),
        part("gravel", "Joints", gravel, "gravel", (0, 0, 0), "context", "Gravel joints."),
        part("patio", "Patio", patio, "paver", (0, 0, 0), "context", "Paving slabs."),
        part("walls", "Walls", walls, "block", (0, 0, 0), "context",
             f"A seat wall {WALL_A / 1000:.2f} m long and a return wall {WALL_B / 1000:.2f} m long, "
             f"{WALL_H:.0f} mm tall, of {BLOCK_L:.0f} × {COURSE:.0f} × {WALL_T:.0f} mm blocks."),
        part("caps", "Cap stones", caps, "capstone", (0, 0, 0), "context",
             f"{CAP_T:.0f} mm thick, {CAP_OVER:.0f} mm over each face."),
        part("planters", "Planters", planters, "pot", (0, 0, 0), "context", "Planters."),
        part("foliage", "Plants", foliage, "foliage", (0, 0, 0), "context", "Plants."),
    ]
    for k in (0, 1):
        z = pl["zones"][k]
        n = len(clip_xs(k))
        P += [
            part(f"clips_{k + 1}", "Cap clips", R(run_clips, k), "printed", EX_FRONT[k], "printed",
                 f"{n} on zone {k + 1}, no more than {CLIP_PITCH:.0f} mm apart. Each screws to the wall's face with one "
                 "4 mm screw in a plug; the channel snaps up into its cradle. Print on its side.", "clips"),
            part(f"clip_screws_{k + 1}", "4 × 40 mm screws", R(run_clip_screws, k), "steel", EX_FRONT[k], "bought",
                 "Stainless, countersunk, in 5 mm wall plugs.", "clips"),
            part(f"channel_{k + 1}", f"Channel, zone {k + 1}", R(channel, k), "alu", EX_DOWN, "bought",
                 f"17 × 7 mm aluminium, {RUNS[k][0] + 2 * CH_PAST:.0f} mm, lens down.", "channel"),
            part(f"diffuser_{k + 1}", "Diffuser", R(diffuser, k), "diffuser", EX_DOWN, "bought",
                 "Opal: it hides the COB's dots on the wet paving.", "channel"),
            part(f"end_caps_{k + 1}", "End caps", R(end_caps, k), "endcap", EX_DOWN, "bought",
                 "The channel's own, one drilled for the lead, sealed with silicone.", "channel"),
            part(f"strip_{k + 1}", f"COB strip, zone {k + 1}", R(strip, k), "strip", (0, 0, -100), "bought",
                 f"{RUNS[k][0]:.0f} mm of 12 V COB, {STRIP_W_PER_M:g} W/m: {z['w']:.0f} W, {z['amps']:.1f} A at full. "
                 f"The far end at ≈{z['even'] * 100:.0f} % of the near end's brightness.", "light", zone=k + 1),
            part(f"leds_{k + 1}", "LEDs", R(strip_leds, k), "led", (0, 0, -100), "bought",
                 f"≈{z['lm_m']:.0f} lm a metre at {BRIGHT * 100:.0f} %.", "light", glow=2.0, zone=k + 1),
        ]
    P += [
        part("leads", "Zone leads", leads, "cable", (0, 0, 0), "bought",
             f"2-core 18 AWG (0.75 mm²) outdoor cable: {feed_m(0):.1f} m for zone 1, {feed_m(1):.1f} m for zone 2. "
             "Down each wall's end and along its back.", "leads"),
        part("lead_clips", "Lead clips", lead_clips, "printed", (0, 0, 0), "printed",
             f"{len(lead_clip_spots())} of them, one 4 mm screw in a plug each. The lead snaps in. Print on its side.", "leads"),
        part("lead_clip_screws", "4 × 30 mm screws", lead_clip_screws, "steel", (0, 0, 0), "bought", "In 5 mm plugs.", "leads"),
        part("box", "Controller box", B(hs_box), "printed_white", (0, 0, 0), "printed",
             "The eave lights' box with two bosses for the bridge. Seven 1/4 in NPT entries in its floor. Four screws "
             "through its ears into plugs in the wall. Print back down.", "box"),
        part("gasket", "Rim seal, 2 mm cord", B(eave.gasket), "rubber", EX_BOX, "bought",
             f"{eave.groove_len():.0f} mm of 2 mm silicone cord, in the rim's groove.", "lid"),
        part("lid", "Box lid", B(eave.lid), "printed_white", EX_LID, "printed",
             "The eave lights' lid. Eight M3 screws into heat-set inserts. Print face down.", "lid"),
        part("lid_screws", "M3 × 10 screws", B(eave.box_screws), "steel", EX_LID, "bought", "Stainless.", "lid"),
        part("board", "V2 control board (power and logic)", B(eave.board), "pcb", EX_BOX, "made",
             "Fitted with its power and logic only, as the grow shelf's. D3 and D8 on J4 drive the two modules.", "board"),
        part("board_parts", "Board parts", B(eave.board_parts), "module", EX_BOX, "made", "The V2 board's parts.", "board"),
        part("xiao", "XIAO ESP32-C6", B(eave.board_xiao), "pcb_black", EX_BOX, "bought",
             "Runs ESPHome over Thread, and the evening schedule on its own clock.", "board"),
        part("board_screws", "M3 × 6 screws", B(eave.board_screws), "steel", EX_BOX, "bought", "Into the standoffs.", "board"),
        part("inserts", "M3 heat-set inserts", B(lambda: eave.box_inserts() + bridge_inserts()), "brass", (0, 0, 0), "bought",
             "Eight in the rim, four in the standoffs, two in the bridge's bosses.", "box"),
        part("bridge", "Module bridge", B(bridge), "printed_white", EX_BOX, "printed",
             "A plate over the fuses on two bosses, two M3 screws. Carries the two MOSFET modules. Print plate down.", "modules"),
        part("bridge_screws", "M3 × 8 screws", B(bridge_screws), "steel", EX_BOX, "bought", "Into the bosses.", "modules"),
        part("mod_pcbs", "MOSFET modules", B(mod_pcbs), "module", EX_BOX, "bought",
             f"One a zone: an AOD4184 module, its input from D3 or D8. Kept under {MODULE_A:g} A each.", "modules"),
        part("mod_terminals", "Their terminals", B(mod_terminals), "terminal", EX_BOX, "bought",
             "VIN+ and VIN− from the fuse and the GND bus; OUT+ and OUT− to the zone's lead.", "modules"),
        part("mod_parts", "Their parts", B(mod_parts), "fet", EX_BOX, "bought", "The MOSFET, its LED and the signal pins.", "modules"),
        part("box_wires", "Wires inside", B(box_wires), "cable", EX_BOX, "bought", "The zones' cores and the PWM wires.", "modules"),
        part("wagos", "WAGO 221-415 × 2", B(eave.wagos), "wago", EX_BOX, "bought", "The 12 V and GND buses.", "box"),
        part("fuses", "ATM inline fuse holders × 4", B(eave.fuses), "fuse", EX_BOX, "bought",
             f"1 A for the board; {pl['zones'][0]['fuse']:g} A and {pl['zones'][1]['fuse']:g} A for the zones; one spare.", "box"),
        part("glands", "Cable glands and plugs", B(eave.glands), "nylon", (0, 0, 0), "bought",
             "1/4 in NPT: the supply and the two zones in glands, three blanking plugs.", "box"),
        part("vent", "M12 × 1.5 breather vent", B(eave.vent), "nylon", (0, 0, 0), "bought", "Lets the box breathe.", "box"),
        part("psu", "12 V supply, IP67", supply, "psu", (0, 60, 0), "bought",
             f"A Mean Well {pl['supply']}: {pl['total_w']:.0f} W of {pl['supply_w']:.0f} W ({pl['load'] * 100:.0f} %).", "power"),
        part("psu_dc", "Supply's 12 V lead", lambda: supply_leads()[0], "cable", (0, 0, 0), "bought", "Into the box's first gland.", "power"),
        part("psu_ac", "Supply's mains lead", lambda: supply_leads()[1], "cable_feed", (0, 0, 0), "bought",
             "To an outdoor socket, or wired by an electrician.", "power"),
    ]
    return P


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= the sums (the planner re-does these in JavaScript)
STRIP_V = 12.0          # the supply, and the strip's rating
KNEE_V = 9.0            # a 12 V strip's LEDs and resistors: under about this it barely lights
STRIP_W_PER_M = 10.0    # 12 V COB, 2700 K: its own rating. The planner takes yours
LM_PER_W = 100.0        # warm-white COB: check the datasheet
RAIL_OHM_M = 0.12       # the strip's two copper rails, there and back, per metre
AWG_OHM_M = {"20": 0.0333, "18": 0.0210, "16": 0.0132, "14": 0.0083, "12": 0.0052}   # each core, per metre
FEED_AWG = "18"
BOARD_W = 1.5           # the V2 board and the XIAO
SUPPLIES = [("LPV-35-12", 35.0), ("LPV-60-12", 60.0), ("LPV-100-12", 100.0), ("LPV-150-12", 150.0)]
SUPPLY_LOAD = 0.8       # load a supply to this at most
FUSES = [1.0, 2.0, 3.0, 5.0, 7.5, 10.0, 15.0, 20.0]
FUSE_MARGIN = 1.25
MODULE_A = 5.0          # the most to ask of an AOD4184 module, driven at 3.3 V, without a heat sink
EVEN_MIN = 0.85         # the far end under this share of the near end's brightness is a warning
BRIGHT = 0.6            # the evening brightness
PINS = {"zone1": "D3", "zone2": "D8"}


def zone_plan(length_m, feed_len, both=False, wpm=STRIP_W_PER_M, awg=FEED_AWG, rail=RAIL_OHM_M, lmw=LM_PER_W, bright=BRIGHT):
    """One zone at full brightness: its watts and amps, the voltage at its near end and at its dimmest point, how even
    it is, its lumens and its fuse. Fed at one end, the dimmest point is the far end; fed at both (a second pair of
    the feed's cable along the run to the far end), it's near the middle."""
    w = wpm * length_m
    amps = w / STRIP_V
    rf = 2 * AWG_OHM_M[awg]
    v_near = STRIP_V - amps * rf * feed_len
    if both:
        v_far = v_near - amps / 2 * rf * length_m
        v_min = min(v_near, v_far) - amps * rail * length_m / 8
    else:
        v_min = v_near - amps * rail * length_m / 2
    head = max(v_near - KNEE_V, 1e-6)
    even = max(0.0, min(1.0, (v_min - KNEE_V) / head))
    out = max(0.0, min(1.0, ((v_near + v_min) / 2 - KNEE_V) / (STRIP_V - KNEE_V)))
    lumens = w * lmw * out
    fuse = next((f for f in FUSES if f >= amps * FUSE_MARGIN), FUSES[-1])
    max_power = 1.0 if amps <= MODULE_A else MODULE_A / amps
    return {"w": w, "amps": amps, "v_near": v_near, "v_min": v_min, "even": even, "out": out, "lumens": lumens,
            "lm_m": lumens * bright / max(length_m, 1e-6), "fuse": fuse, "max_power": max_power}


def run_plan(zones=None, wpm=STRIP_W_PER_M, awg=FEED_AWG, rail=RAIL_OHM_M, lmw=LM_PER_W, bright=BRIGHT):
    """Every zone, and the supply for all of them. zones: [(length m, feed m, both ends)]."""
    if zones is None:
        zones = [(RUNS[k][0] / 1000, feed_m(k), False) for k in (0, 1)]
    zs = [zone_plan(L, f, b, wpm, awg, rail, lmw, bright) for L, f, b in zones]
    total = sum(z["w"] for z in zs) + BOARD_W
    pick = next(((n, w) for n, w in SUPPLIES if total <= w * SUPPLY_LOAD), None)
    name, sw = pick if pick else (SUPPLIES[-1][0] + " (too small)", SUPPLIES[-1][1])
    return {"zones": zs, "total_w": total, "supply": name, "supply_w": sw, "load": total / sw, "fits": pick is not None,
            "evening_w": sum(z["w"] for z in zs) * bright + BOARD_W}


PARTS = build_parts()


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    pl = run_plan()
    hb, li, br = hs_box(), eave.lid(), bridge()
    inside = {"board": eave.board(), "board parts": eave.board_parts(), "XIAO": eave.board_xiao(), "WAGOs": eave.wagos(),
              "fuses": eave.fuses(), "glands": eave.glands(), "vent": eave.vent(), "module PCBs": mod_pcbs(),
              "module terminals": mod_terminals(), "module parts": mod_parts(), "bridge screws": bridge_screws()}
    for k, m in inside.items():
        if k in ("glands", "vent"):
            continue
        v = vol(hb ^ m)
        if v > (1.5 if k == "bridge screws" else 0.5):
            bad.append(f"box: the {k} runs into it ({v:.1f} mm³)")
        v = vol(li ^ m)
        if v > 0.05:
            bad.append(f"lid: the {k} runs into it ({v:.2f} mm³)")
        if k != "bridge screws":
            v = vol(br ^ m)
            if v > 0.05:
                bad.append(f"bridge: the {k} runs into it ({v:.2f} mm³)")
    v = vol(br ^ hb)
    if v > 0.5:
        bad.append(f"bridge: it runs into the box ({v:.1f} mm³)")
    names = [n for n in inside if n != "bridge screws"]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if {a, b} <= {"board", "board parts", "XIAO"} or {a, b} <= {"module PCBs", "module terminals", "module parts"}:
                continue
            v = vol(inside[a] ^ inside[b])
            if v > 0.05:
                bad.append(f"inside the box: the {a} and the {b} overlap ({v:.2f} mm³)")
    # the light against the walls and the caps
    wall, cap = walls(), caps()
    for k in (0, 1):
        ch, cl = run_to_world(channel(k), k), run_to_world(run_clips(k), k)
        for name, m in (("channel", ch), ("clips", cl), ("end caps", run_to_world(end_caps(k), k))):
            for what, s in (("wall", wall), ("cap", cap)):
                v = vol(m ^ s)
                if v > 0.05:
                    bad.append(f"zone {k + 1}: the {name} run into the {what} ({v:.1f} mm³)")
        v = vol(ch ^ cl)
        if v > 0.05:
            bad.append(f"zone {k + 1}: the channel runs into its clips ({v:.2f} mm³)")
        a, b = strip_x(k)
        if b + CH_PAST + END_CAP_T > RUNS[k][1] - 5:
            bad.append(f"zone {k + 1}: the channel runs past its wall's end")
    ld, lc = leads(), lead_clips()
    for what, s in (("walls", wall), ("caps", cap), ("box", box_to_world(hb)), ("supply", supply())):
        v = vol(ld ^ s)
        if v > 1.0:
            bad.append(f"leads: they run into the {what} ({v:.1f} mm³)")
        v = vol(lc ^ s)
        if v > 0.5 and what != "walls":
            bad.append(f"lead clips: they run into the {what} ({v:.1f} mm³)")
    v = vol(lc ^ wall)
    if v > 0.5:
        bad.append(f"lead clips: they run into the walls ({v:.1f} mm³)")
    v = vol(box_to_world(hb) ^ supply())
    if v > 0.05:
        bad.append(f"the box and the supply overlap ({v:.1f} mm³)")
    for k, z in enumerate(pl["zones"]):
        if z["even"] < EVEN_MIN:
            bad.append(f"zone {k + 1}: the far end is at {z['even'] * 100:.0f} % of the near end: feed it at both ends "
                       "or use a heavier lead")
        if z["amps"] > MODULE_A:
            bad.append(f"zone {k + 1}: {z['amps']:.1f} A is over the module's {MODULE_A:g} A; the firmware caps it at "
                       f"{z['max_power'] * 100:.0f} %")
    if not pl["fits"]:
        bad.append(f"supply: {pl['total_w']:.0f} W is more than an LPV-150-12 should carry; split the zones over two")
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "wall_planner.html", "guide": "hardscape_build_guide.html", "viewer": "hardscape_light_viewer.html"}
PRINTED = {"cap clip": cap_clip, "lead clip": lead_clip, "box": hs_box, "lid": eave.lid, "bridge": bridge}


def printed_count():
    return {"cap clip": sum(len(clip_xs(k)) for k in (0, 1)), "lead clip": len(lead_clip_spots()), "box": 1, "lid": 1,
            "bridge": 1}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = run_plan()
    z1, z2 = pl["zones"]
    n = printed_count()
    total_g = sum(grams(f()) * n[k] for k, f in PRINTED.items())
    return [
        ("Light", f"12 V COB, {STRIP_W_PER_M:g} W/m, warm white, in 17 × 7 mm channel under the cap · ≈{z1['lm_m']:.0f} lm "
                  f"a metre at {BRIGHT * 100:.0f} %"),
        ("Zone 1", f"{Z1_L / 1000:.2f} m along the seat wall · {z1['w']:.0f} W, {z1['amps']:.1f} A at full · a "
                   f"{feed_m(0):.1f} m lead · far end ≈{z1['even'] * 100:.0f} %"),
        ("Zone 2", f"{Z2_L / 1000:.2f} m along the return wall · {z2['w']:.0f} W, {z2['amps']:.1f} A at full · a "
                   f"{feed_m(1):.1f} m lead · far end ≈{z2['even'] * 100:.0f} %"),
        ("Power", f"A Mean Well {pl['supply']}, IP67 · {pl['total_w']:.0f} W at full ({pl['load'] * 100:.0f} %) · "
                  f"≈{pl['evening_w']:.0f} W of an evening"),
        ("Control", "V2 board, power and logic, in the eave lights' box · two MOSFET modules on D3 and D8 · ESPHome over "
                    "Thread · dusk to a set time on its own clock"),
        ("Fixing", f"{n['cap clip']} cap clips and {n['lead clip']} lead clips, one plug and screw each · the box on four"),
        ("Print", f"≈{total_g:.0f} g ASA solid · no supports"),
    ]


def write_viewer(parts, path):
    pl = run_plan()
    zones = []
    for k in (0, 1):
        a, b = strip_x(k)
        c = run_pt(((a + b) / 2, strip_y(), CH_Z0), k)
        zones.append({"c": [round(v, 1) for v in c], "len": RUNS[k][0], "axis": "x" if k == 0 else "y",
                      "w": round(pl["zones"][k]["w"], 1), "lumens": round(pl["zones"][k]["lumens"]),
                      "even": round(pl["zones"][k]["even"], 3)})
    corner = (XB, 0.0)
    model = {
        "zones": zones, "bright": BRIGHT,
        "views": {"patio": [[-1500, -3900, 1700], [corner[0] * 0.55, -300, 300]],
                  "cap": [[700, -650, 230], [900, -20, 560]],
                  "clip": [[clip_xs(0)[1] - 220, -260, 520], [clip_xs(0)[1], -15, 585]],
                  "box": [[BOX_X + 200, WALL_T + 900, 800], [BOX_X + 120, WALL_T, BOX_Z]],
                  "corner": [[XB - 1300, -2100, 900], [XB, -200, 400]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = None
        if p["kind"] == "printed":
            g = round(parts[key].volume() / 1000 * ASA_DENSITY, 1)
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "zone")}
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
COLORS = {"printed": "#3b3e40", "printed_white": "#ebe8e1", "alu": "#c9ced3", "diffuser": "#f4f3ef", "endcap": "#d8d8d4",
          "strip": "#f3e6c4", "led": "#ffe6b0", "steel": "#9aa0a6", "cable": "#26282a", "cable_feed": "#3b3f44",
          "rubber": "#151515", "pcb": "#1f5a40", "pcb_black": "#1d1f1e", "module": "#2d4a6b", "terminal": "#2f8f4f",
          "fet": "#202224", "brass": "#c9a24a", "wago": "#e9ecef", "fuse": "#c2352b", "nylon": "#202020", "psu": "#8c9095",
          "lawn": "#6f8f4e", "gravel": "#a59d90", "paver": "#cfc8bb", "block": "#b9b2a6", "capstone": "#d8d1c4",
          "pot": "#8a5a44", "foliage": "#4f7341"}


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

    skip = ("inserts", "lid_screws", "board_screws", "bridge_screws", "box_wires")
    scene = [(parts[p["key"]], p["mat"], 1) for p in PARTS if p["key"] not in skip]
    shot("patio", scene, [(-1500, -3900, 1700), (XB * 0.55, -300, 300), (0, 0, 1)], size=(1500, 950))
    x1 = clip_xs(0)[1]
    near = [(parts[k], m, 1) for k, m in (("walls", "block"), ("caps", "capstone"), ("clips_1", "printed"),
                                          ("clip_screws_1", "steel"), ("channel_1", "alu"), ("end_caps_1", "endcap"),
                                          ("strip_1", "strip"), ("leds_1", "led"), ("leads", "cable"), ("patio", "paver"))]
    near.append((parts["diffuser_1"], "diffuser", 0.6))
    shot("cap", near, [(x1 - 420, -700, 260), (x1 + 50, -20, 560), (0, 0, 1)], size=(1300, 900))
    xc = clip_xs(0)[0]
    cut = box(xc - 45, -60, 0, xc + 45, 60, 700)
    shot("clip", [(cap_clip(xc), "printed", 1), (channel(0) ^ cut, "alu", 1), (clip_screw(xc), "steel", 1),
                  (strip(0) ^ cut, "strip", 1), (diffuser(0) ^ cut, "diffuser", 1),
                  (box(xc - 70, 0, 520, xc + 70, 60, WALL_H), "block", 1),
                  (box(xc - 70, -CAP_OVER, WALL_H, xc + 70, 60, WALL_H + CAP_T), "capstone", 1)],
         [(xc - 150, -190, 500), (xc, -12, 585), (0, 0, 1)], size=(1000, 900))
    inside = [(hs_box(), "printed_white", 1), (eave.board(), "pcb", 1), (eave.board_parts(), "module", 1),
              (eave.board_xiao(), "pcb_black", 1), (eave.wagos(), "wago", 1), (eave.fuses(), "fuse", 1),
              (eave.glands(), "nylon", 1), (eave.vent(), "nylon", 1), (bridge(), "printed_white", 1),
              (bridge_screws(), "steel", 1), (mod_pcbs(), "module", 1), (mod_terminals(), "terminal", 1),
              (mod_parts(), "fet", 1), (box_wires(), "cable", 1), (eave.box_inserts() + bridge_inserts(), "brass", 1)]
    shot("box", inside, [(0, -60, 330), (0, 0, 30), (0, 1, 0)], size=(1300, 950))
    back = [(parts[k], m, 1) for k, m in (("walls", "block"), ("caps", "capstone"), ("box", "printed_white"),
                                          ("lid", "printed_white"), ("lid_screws", "steel"), ("glands", "nylon"),
                                          ("vent", "nylon"), ("psu", "psu"), ("psu_dc", "cable"), ("psu_ac", "cable_feed"),
                                          ("leads", "cable"), ("lead_clips", "printed"), ("lawn", "lawn"))]
    shot("back", back, [(BOX_X + 900, WALL_T + 1700, 1100), (BOX_X + 200, WALL_T, 300), (0, 0, 1)], size=(1300, 900))
    end = [(parts[k], m, 1) for k, m in (("walls", "block"), ("caps", "capstone"), ("leads", "cable"),
                                         ("lead_clips", "printed"), ("lead_clip_screws", "steel"), ("clips_1", "printed"),
                                         ("channel_1", "alu"), ("end_caps_1", "endcap"), ("patio", "paver"), ("lawn", "lawn"))]
    shot("end", end, [(-900, -700, 700), (0, 120, 350), (0, 0, 1)], size=(1100, 1000))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")


def on_side(m):
    """A clip made along X, turned so an end face is on the bed."""
    m = m.rotate((0, 90, 0))
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def fit_plates():
    """PLA, before the set: a cap clip (the channel's fit in its cradle, the screw's head), a lead clip (the lead's
    fit), and the bridge (the bosses' holes and the modules on it)."""
    return [("1 Fit check - cap clip, lead clip, bridge",
             [("Cap clip", on_side(cap_clip(0))), ("Lead clip", on_side(lead_clip())), ("Bridge", flat(bridge().rotate((180, 0, 0))))])]


def asa_plates():
    n = printed_count()
    small = [(f"Cap clip {k + 1}", on_side(cap_clip(0))) for k in range(n["cap clip"])]
    small += [(f"Lead clip {k + 1}", on_side(lead_clip())) for k in range(n["lead clip"])]
    small.append(("Bridge", flat(bridge().rotate((180, 0, 0)))))
    return [("1 Hardscape light - box", [("Box", flat(hs_box()))]),
            ("2 Hardscape light - lid", [("Lid", flat(eave.lid().rotate((180, 0, 0))))]),
            ("3 Hardscape light - clips and bridge", small)]


# ================================================================= planner
STRIPS = [
    {"key": "cob10", "label": "12 V COB, 10 W/m, warm white", "wpm": 10.0, "lmw": 100.0},
    {"key": "cob14", "label": "12 V COB, 14 W/m", "wpm": 14.0, "lmw": 100.0},
    {"key": "smd2835", "label": "12 V 2835, 120 a metre, 9.6 W/m", "wpm": 9.6, "lmw": 110.0},
    {"key": "cob6", "label": "12 V COB, 6 W/m, dim", "wpm": 6.0, "lmw": 95.0},
    {"key": "custom", "label": "Yours", "wpm": 10.0, "lmw": 100.0},
]


def write_planner(path):
    pl = run_plan()
    plan = {"strip_v": STRIP_V, "knee_v": KNEE_V, "wpm": STRIP_W_PER_M, "lmw": LM_PER_W, "rail": RAIL_OHM_M,
            "awg": AWG_OHM_M, "feed_awg": FEED_AWG, "board_w": BOARD_W, "supplies": [{"name": n, "w": w} for n, w in SUPPLIES],
            "supply_load": SUPPLY_LOAD, "fuses": FUSES, "fuse_margin": FUSE_MARGIN, "module_a": MODULE_A,
            "even_min": EVEN_MIN, "bright": BRIGHT, "strips": STRIPS, "pins": PINS,
            "zones": [{"name": "Zone 1", "length": RUNS[0][0] / 1000, "feed": round(feed_m(0), 1), "both": False},
                      {"name": "Zone 2", "length": RUNS[1][0] / 1000, "feed": round(feed_m(1), 1), "both": False}],
            "check": {"total_w": round(pl["total_w"], 2), "supply": pl["supply"]}}
    tpl = open(os.path.join(HERE, "wall_planner_template.html")).read()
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


BOM_SECTIONS = (("light", "The light"), ("power", "Power and the box"), ("control", "Control"), ("fixing", "Fixing"))


def write_bom():
    rows = bom_rows()
    n = printed_count()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Hardscape light: bill of materials", "",
          f"Generated by `hardscape_light.py` from `bom.csv` and the model, for {Z1_L / 1000:.2f} m and {Z2_L / 1000:.2f} m "
          "of strip in two zones.", "Prices are rough (US dollars, 2026-12-08).", "",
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
    pl = run_plan()
    for k, z in enumerate(pl["zones"]):
        print(f"  zone {k + 1}: {RUNS[k][0]:.0f} mm, {z['w']:.1f} W, {z['amps']:.2f} A, a {feed_m(k):.1f} m lead; "
              f"{z['v_near']:.2f} V at the near end, {z['v_min']:.2f} V at the dimmest, far end {z['even'] * 100:.0f} %; "
              f"≈{z['lumens']:.0f} lm at full; {len(clip_xs(k))} clips; a {z['fuse']:g} A fuse", file=sys.stderr)
    print(f"  supply: {pl['supply']}, {pl['total_w']:.1f} W at full ({pl['load'] * 100:.0f} %); "
          f"{len(lead_clip_spots())} lead clips", file=sys.stderr)


if __name__ == "__main__":
    summary()
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "hardscape_light_viewer.html"))
    write_planner(os.path.join(OUT, "wall_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "hardscape_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "hardscape_light_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    sys.path.insert(0, HERE)            # this folder's build_guide, not the eave lights'
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "hardscape_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "hardscape_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
