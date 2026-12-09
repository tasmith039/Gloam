"""
Step light - concept model.

A small round light set into each riser of a deck stair. Each one is a printed face in a 35 mm (1-3/8 in) hole, with
an opal lens and a visor that keeps the light down on the tread below. Behind the lens is the step board
(board/index.tsx): a WS2811 with six warm-white LEDs and four amber ones, so each step is one pixel on a chain. Warm
white lights the way; amber is a dim glow for the dark. The lights chain from the top step down: each board passes
12 V, ground and data on to the next.

A PIR sensor in a printed pod on the newel post at the foot of the stair, and another on the post at the top, tell
the controller someone's coming. The steps light one after another in the direction they're walking, stay on while
anyone's there, and go out the same way. The controller is the V2 board in the eave lights' box, under the deck on
the rim joist, on the yard's 12 V run. Home Assistant sees the steps as one light with a Stairs effect, the two
sensors, and the settings, through ESPHome over Thread.

Printed (ASA; PLA first to check the fits):
  face        - the flange, the lens's seat and the tube that goes into the riser. Print it face down.
  visor       - an eyelid over the top half of the flange. The face's two screws go through it. Print it base down.
  carrier     - a ring behind the lens that the board screws to. Print it flat.
  back cap    - closes the tube, an O-ring round it, the two cables through it. Print it flat.
  gauge       - a drilling template: hold it up under the nosing, drill the pilots. Print one, in anything.
  sensor pod  - holds a PIR on a post. Print it back down.
  box and lid - the eave lights' own.
Bought: the step board (made from board/), a 30 mm opal acrylic disc, an O-ring, screws, 3-core cable, two AM312
PIR sensors, the V2 board and the eave lights' box parts. See bom.csv.

Parametric: the stair.
    ../../.venv/bin/python step_light.py                       # five steps, 180 mm rises, 280 mm runs
    ../../.venv/bin/python step_light.py --steps 7 --rise 170  # a taller stair
    ../../.venv/bin/python step_light.py --quick               # checks only

Frames: "world": Z up, the ground at z = 0. The stair climbs along +Y; X is across it, its middle at x = 0. Riser i's
face is at y = i * RUN; i = 0 is the bottom. The top riser is the deck's fascia, on the rim joist. "light" i: one step
light's own frame, its origin on the riser's face at the hole's centre, +Z out of the riser, +Y up; light_to_world()
places it. "box": the eave lights' box frame; box_to_world() puts it on the rim joist's back, under the deck. "pod":
a sensor pod's frame, its back on the post at z = 0, +Z out.

Run:   ../../.venv/bin/python step_light.py  ->  out/step_light_viewer.html, out/stair_planner.html,
       out/step_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
The board comes first: cd board && npm run build (the model reads board/out/placement.json and circuit.json).
"""
import json
import math
import os
import sys

import numpy as np
from manifold3d import CrossSection, Manifold, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BOARD_OUT = os.path.join(HERE, "board", "out")
V1_DIR = os.path.normpath(os.path.join(HERE, "..", "spotlight-v1"))
V2_DIR = os.path.normpath(os.path.join(HERE, "..", "spotlight-v2"))
EAVE_DIR = os.path.normpath(os.path.join(HERE, "..", "eave-lights"))
sys.path[:0] = [V1_DIR, V2_DIR, EAVE_DIR]
import spotlight as v1  # noqa: E402  shapes, the viewer payload and the print-file writer
import eave_lights as eave  # noqa: E402  the controller box, its lid, the board's place in it, the glands
from spotlight import box, poly, wire  # noqa: E402

SEG = 64


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the stair (world frame)
STEPS = _arg("--steps", 5)        # risers, each with a light; the top one is the deck's fascia
RISE = _arg("--rise", 180.0)      # 7 in
RUN = _arg("--run", 280.0)        # 11 in, nosing to nosing
NOSE = 25.0                       # the treads' overhang
RISER_T = 25.0                    # 5/4 riser boards and fascia
TREAD_T = 25.0
WIDTH = 900.0                     # the stair, between the stringers' outer faces
STR_T, THROAT = 38.0, 130.0       # 2x12 stringers: their thickness, and the wood left under the notches
JOIST_T, JOIST_H = 38.0, 235.0    # the deck's rim joist, a 2x10, behind the fascia
DECK_D = 2400.0
DECK_W = 2900.0
POST = 90.0                       # 4x4 newel posts
DECK_Z = STEPS * RISE
JOIST_Y0 = (STEPS - 1) * RUN + RISER_T          # the rim joist's face, behind the fascia
JOIST_Y1 = JOIST_Y0 + JOIST_T
JOIST_Z = (DECK_Z - TREAD_T - JOIST_H, DECK_Z - TREAD_T)

# ================================================================= one step light (light frame)
LIGHT_X = 0.0                     # across the stair: the middle
LIGHT_Z = 80.0                    # the hole's centre, above the riser's bottom edge
HOLE_D = 35.0                     # a 1-3/8 in (34.9 mm) Forstner bit
FL_R, FL_T = 28.0, 3.5            # the flange on the riser's face
WIN_R = 13.0                      # the window in it
TUBE_R = 17.2                     # the tube in the hole: 0.25 mm clear each side
TUBE_RI = 15.5
BODY_L = RISER_T + 10.0           # the tube's length behind the face: through the riser, and 10 mm past it
LENS_R, LENS_T = 15.0, 2.0        # a 30 × 2 mm opal acrylic disc, against the flange's back
BOARD_R, BOARD_T = 14.0, 1.6      # the step board, 28 mm across
BOARD_Z = -(LENS_T + 7.0)         # its front (the LEDs' side): 7 mm behind the lens, so the LEDs blur together
CAR_RI = 13.6                     # the carrier ring, lens to board
CAR_FIT = 0.15
BOSS_R = 2.3
BOSS_PILOT = 1.7                  # M2 self-tapping screws
KEY_W = 1.6                       # the carrier's key, in a slot at the top of the bore, so the board sits upright
CAP_L, CAP_LIP = 7.0, 2.0         # the back cap's plug, and its lip on the tube's end
ORING_CS = 2.0                    # a 2 mm cord O-ring on the cap
CAP_GROOVE_Z = -BODY_L + 3.5
CABLE_D = 4.6                     # 3-core 22 AWG cable: measure yours
CABLE_HOLES = [(-5.5, 5.0), (5.5, 5.0)]   # IN on the left (from the back, the right), OUT on the right
SCREW_R = 22.5                    # #4 × 3/4 in countersunk screws, through the visor and flange
SCREW_ANG = (30.0, 150.0)         # 2 and 10 o'clock, under the visor
SCREW_D, SCREW_HEAD_D = 3.0, 5.6
HOOD_RI, HOOD_RO, HOOD_L = 15.5, 17.5, 14.0   # the visor's hood: its radii and how far it reaches at the top
VISOR_T = 2.0
GAUGE = (90.0, 3.0)               # the drilling gauge: its width, its thickness

# ================================================================= the sensor pods (pod frame)
POD = (34.0, 52.0, 24.0)          # width, height, depth
POD_WALL = 2.5
PIR_AT = (0.0, 8.0)               # the PIR's dome, on the pod's face
PIR_DOME_R = 4.75                 # an AM312: a 9.5 mm dome on a 10 × 23 mm board. Measure yours
PIR_HOLE_R = 5.2
POD_EAR = (16.0, 11.0, 4.0)       # top and bottom ears: width, reach, thickness; one #8 screw each
POD_Z = 700.0                     # its centre, above whatever the post stands on
BOTTOM_POST = (-WIDTH / 2 - 50.0, 30.0)
TOP_POST = (-WIDTH / 2 - 50.0, (STEPS - 1) * RUN + 60.0)

# ================================================================= the box (box frame: the eave lights' box)
BOX_X, BOX_Z = -WIDTH / 2 - 220.0, (JOIST_Z[0] + JOIST_Z[1]) / 2 + 5.0
ENTRIES = ["Vent", "12 V in", "Steps (3-core)", "Bottom sensor", "Top sensor", "Spare", "Spare"]
ENTRY = {"supply": 1, "steps": 2, "bottom": 3, "top": 4}

# ================================================================= the electrics (the planner re-does these)
SUPPLY_V = 12.0
BRIDGE_V = 0.9                    # the V2 board's bridge: two Schottky drops between J1 and J2
D1_V = 0.35                       # each step board's SS14
CH_MA = 18.5                      # a WS2811 output sinks this, steady
IDLE_MA = 3.5                     # each step board dark: R1 into the WS2811's regulator, and the chip
STRINGS = {"white": {"n": 3, "vf": 2.9, "r": 47.0, "count": 2, "lmw": 110.0},
           "amber": {"n": 4, "vf": 2.05, "r": 68.0, "count": 1, "lmw": 45.0}}
OUT_MIN_V = 0.8                   # a WS2811 output needs this much across it to hold its current
AWG_OHM_M = {"18": 0.021, "20": 0.033, "22": 0.053, "24": 0.084}   # one core
CABLE_AWG = "22"
F1_HOLD_A = 0.75                  # the V2 board's polyfuse (MF-R075) carries the steps' current too
BOARD_W = 1.0                     # the V2 board and the XIAO, on Thread
FEED_MAX_M = 5.0                  # data from the box to the first step: keep it short
ON_TREAD = 0.6                    # the share of a step's light that lands on the tread below
PATCH_W = 0.6                     # how wide a patch it lights, metres
WALK = 0.6                        # the warm white while someone's on the stair
GLOW = 0.15                       # the amber glow after dark
STEP_MS = 150.0                   # each step lights this long after the one before
FADE_MS = 400.0
STAY_S = 20.0                     # on for this long after the last movement
PINS = {"data": "D0", "bottom": "D8", "top": "D9"}


# ================================================================= helpers
def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if len(ms) > 1 else (ms[0] if ms else Manifold())


def along_x(cs, x0, x1):
    """A (y, z) cross-section run along X from x0 to x1."""
    return cs.extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))


def ring(r_out, r_in, z0, z1, seg=SEG):
    return cyl(r_out, z0, z1, seg=seg) - cyl(r_in, z0 - 1, z1 + 1, seg=seg)


def torus(r, cs_r, z, seg=SEG):
    pts = [(r + cs_r * math.cos(a), z + cs_r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
    return poly(pts).revolve(seg)


def light_z(i):
    return i * RISE + LIGHT_Z


def light_to_world(m, i):
    return m.rotate((90, 0, 0)).translate((LIGHT_X, i * RUN, light_z(i)))


def light_pt(p, i):
    x, y, z = p
    return (LIGHT_X + x, i * RUN - z, light_z(i) + y)


def box_to_world(m):
    return m.rotate(eave.BOX_TO_WORLD_ROT).translate((BOX_X, JOIST_Y1, BOX_Z))


def box_pt(p):
    x, y, z = p
    return (BOX_X - x, JOIST_Y1 + z, BOX_Z + y)


def pod_to_world(m, which):
    if which == "bottom":
        x, y = BOTTOM_POST
        return m.rotate((90, 0, 0)).translate((x, y - POST / 2, POD_Z))
    x, y = TOP_POST
    return m.rotate((90, 0, 180)).translate((x, y + POST / 2, DECK_Z + POD_Z))


def pod_pt(p, which):
    x, y, z = p
    if which == "bottom":
        px, py = BOTTOM_POST
        return (px + x, py - POST / 2 - z, POD_Z + y)
    px, py = TOP_POST
    return (px - x, py + POST / 2 + z, DECK_Z + POD_Z + y)


# ================================================================= the step board, from its build
def board_data():
    """The board's parts (board/out/placement.json) and its holes and pads (board/out/circuit.json)."""
    place = json.load(open(os.path.join(BOARD_OUT, "placement.json")))
    circ = json.load(open(os.path.join(BOARD_OUT, "circuit.json")))
    holes = [(e["x"], e["y"], e["hole_diameter"]) for e in circ if e["type"] == "pcb_hole"]
    pads = [(e["x"], e["y"]) for e in circ if e["type"] == "pcb_plated_hole"]
    return place, holes, pads


PLACE, BOARD_HOLES, BOARD_PADS = board_data()
AMBER_LEDS = {"LED4", "LED5", "LED6", "LED7"}
PART_H = {"U1": 1.75, "D1": 2.2, "LED": 0.8}


# ================================================================= one step light, in its own frame
def face():
    """The flange, the window, and the tube that goes into the riser. Prints face down."""
    fl = poly([(0, 0), (FL_R, 0), (FL_R, FL_T - 1.0), (FL_R - 1.0, FL_T), (0, FL_T)]).revolve(SEG)
    body = fl + cyl(TUBE_R, -BODY_L, 0.0)
    body -= cyl(WIN_R, -1.0, FL_T + 1.0)
    body -= cyl(TUBE_RI, -BODY_L - 1.0, 0.0)
    # the slot for the carrier's key, at the top of the bore
    body -= box(-KEY_W / 2 - CAR_FIT, TUBE_RI - 0.5, -BODY_L - 1.0, KEY_W / 2 + CAR_FIT, TUBE_RI + 0.9, -LENS_T)
    for a in SCREW_ANG:
        x, y = SCREW_R * math.cos(math.radians(a)), SCREW_R * math.sin(math.radians(a))
        body -= cyl(SCREW_D / 2 + 0.2, -1.0, FL_T + 1.0, x, y, 24)
    return body


def visor():
    """An eyelid over the flange's top half: a half-ring plate with the hood rising from it, its reach cut back to
    nothing at the sides. The face's screws go through it. Prints base down."""
    plate = ring(FL_R, HOOD_RI, FL_T, FL_T + VISOR_T) ^ box(-FL_R - 1, 0.0, FL_T - 1, FL_R + 1, FL_R + 1, FL_T + VISOR_T + 1)
    hood = ring(HOOD_RO, HOOD_RI, FL_T, FL_T + VISOR_T + HOOD_L + 1.0)
    # keep the top half, and cut the reach back to the plate at the sides: a wedge in (y, z), run across
    top = HOOD_RO + 1.0
    wedge = along_x(poly([(0.0, FL_T - 1.0), (top, FL_T - 1.0), (top, FL_T + VISOR_T + HOOD_L * top / HOOD_RO),
                          (0.0, FL_T + VISOR_T)]), -FL_R - 1, FL_R + 1)
    body = plate + (hood ^ wedge)
    for a in SCREW_ANG:
        x, y = SCREW_R * math.cos(math.radians(a)), SCREW_R * math.sin(math.radians(a))
        body -= cyl(SCREW_D / 2 + 0.2, FL_T - 1, FL_T + VISOR_T + 1, x, y, 24)
        body -= Manifold.cylinder(SCREW_HEAD_D / 2 - SCREW_D / 2, SCREW_D / 2 + 0.2, SCREW_HEAD_D / 2 + 0.2,
                                  circular_segments=24).translate((x, y, FL_T + VISOR_T - (SCREW_HEAD_D / 2 - SCREW_D / 2)))
    return body


def carrier():
    """The ring between the lens and the board, with the two bosses the board's screws go into."""
    z0, z1 = BOARD_Z, -LENS_T
    body = ring(TUBE_RI - CAR_FIT, CAR_RI, z0, z1)
    for x, y, _ in BOARD_HOLES:
        body += cyl(BOSS_R, z0, z1 - 0.6, x, y, 24)
        body += box(x - BOSS_R if x < 0 else x, y - BOSS_R, z0, x if x < 0 else x + BOSS_R, y + BOSS_R, z1 - 0.6) ^ \
            cyl(TUBE_RI - CAR_FIT, z0, z1)
    for x, y, _ in BOARD_HOLES:
        body -= cyl(BOSS_PILOT / 2, z0 - 1, z0 + 5.0, x, y, 16)
    body += box(-KEY_W / 2, TUBE_RI - 1.0, z0, KEY_W / 2, TUBE_RI + 0.7, z1)
    return body


def back_cap():
    """Closes the tube: a plug with an O-ring groove, a lip on the tube's end, and the two cables through it."""
    z0 = -BODY_L
    body = cyl(TUBE_R, z0 - CAP_LIP, z0) + cyl(TUBE_RI - CAR_FIT, z0, z0 + CAP_L)
    body -= ring(TUBE_RI, TUBE_RI - CAR_FIT - 1.5, CAP_GROOVE_Z - 1.1, CAP_GROOVE_Z + 1.1)
    for x, y in CABLE_HOLES:
        body -= cyl(CABLE_D / 2 + 0.2, z0 - CAP_LIP - 1, z0 + CAP_L + 1, x, y, 24)
    return body


def o_ring():
    return torus(TUBE_RI - CAR_FIT - 1.5 + ORING_CS / 2 - 0.25, ORING_CS / 2, CAP_GROOVE_Z, 48)


def lens():
    return cyl(LENS_R, -LENS_T, 0.0)


def pcb():
    b = cyl(BOARD_R, BOARD_Z - BOARD_T, BOARD_Z)
    for x, y, d in BOARD_HOLES:
        b -= cyl(d / 2, BOARD_Z - BOARD_T - 1, BOARD_Z + 1, x, y, 24)
    return b


def board_part(p, z_front):
    """One part from placement.json as a block, on the board's front (top) or back."""
    h = PART_H.get(p["name"], PART_H["LED"] if p["name"].startswith("LED") else 0.6)
    x, y, w, d = p["x"], p["y"], p["width"], p["height"]
    if p["layer"] == "bottom":
        return box(x - w / 2, y - d / 2, BOARD_Z - BOARD_T - h, x + w / 2, y + d / 2, BOARD_Z - BOARD_T)
    return box(x - w / 2, y - d / 2, BOARD_Z, x + w / 2, y + d / 2, BOARD_Z + h)


def leds(kind):
    names = AMBER_LEDS if kind == "amber" else {p["name"] for p in PLACE if p["name"].startswith("LED")} - AMBER_LEDS
    return union([board_part(p, BOARD_Z) for p in PLACE if p["name"] in names])


def back_parts():
    return union([board_part(p, BOARD_Z) for p in PLACE if p["layer"] == "bottom"])


def pads():
    return union([cyl(0.9, BOARD_Z - BOARD_T - 0.6, BOARD_Z + 0.2, x, y, 16) for x, y in BOARD_PADS])


def board_screws():
    out = []
    for x, y, _ in BOARD_HOLES:
        z = BOARD_Z - BOARD_T
        out += [cyl(1.8, z - 1.4, z, x, y, 16), cyl(1.0, z, z + 6.0, x, y, 12)]
    return union(out)


def face_screws():
    out = []
    for a in SCREW_ANG:
        x, y = SCREW_R * math.cos(math.radians(a)), SCREW_R * math.sin(math.radians(a))
        top = FL_T + VISOR_T
        out += [Manifold.cylinder(SCREW_HEAD_D / 2 - SCREW_D / 2, SCREW_D / 2, SCREW_HEAD_D / 2, circular_segments=24)
                .translate((x, y, top - (SCREW_HEAD_D / 2 - SCREW_D / 2))),
                cyl(SCREW_D / 2 - 0.2, top - 19.0, top, x, y, 16)]
    return union(out)


def tails():
    """The two cables, out of the cap: drawn a little way, then the leads take over."""
    z0 = -BODY_L - CAP_LIP
    return union([wire([(x, y, -BODY_L + CAP_L - 2), (x, y, z0 - 8.0)], CABLE_D / 2, 14) for x, y in CABLE_HOLES])


def gauge():
    """A drilling template. Its lip goes up under the nosing, so its top edge is against the nosing's underside, and its
    notches go on a pencil line at the stair's middle; then drill the 3 mm pilot for the Forstner bit's spur and the two screw pilots. Light frame, on
    the riser's face."""
    w, t = GAUGE
    top = RISE - TREAD_T - LIGHT_Z
    plate = box(-w / 2, -FL_R - 10.0, 0.0, w / 2, top, t)
    plate += box(-w / 2, top - 3.0, t, w / 2, top, t + 18.0)       # a lip that goes up under the nosing
    plate -= cyl(1.6, -1, t + 1, seg=24)
    plate -= ring(HOLE_D / 2 + 0.4, HOLE_D / 2 - 0.4, t - 0.6, t + 1, seg=SEG)       # the hole's outline, scored
    for a in SCREW_ANG:
        x, y = SCREW_R * math.cos(math.radians(a)), SCREW_R * math.sin(math.radians(a))
        plate -= cyl(1.1, -1, t + 1, x, y, 16)
    for yy in (top, -FL_R - 10.0):
        plate -= poly([(-2.5, 0), (2.5, 0), (0, -3.0)]).extrude(t + 2).translate((0, 0, -1)).rotate((0, 0, 0 if yy > 0 else 180)) \
            .translate((0, yy, 0))
    return plate


# ================================================================= the stair (world frame)
def stringer_cs():
    s = RISE / RUN
    m = STEPS - 1                                  # riser boards on the stringers; the top riser is the fascia
    pts = [(RISER_T, 0.0)]
    for i in range(m):
        pts += [(i * RUN + RISER_T, (i + 1) * RISE - TREAD_T), ((i + 1) * RUN + RISER_T, (i + 1) * RISE - TREAD_T)]
    drop = THROAT / math.cos(math.atan(s))

    def zb(y):
        return s * (y - RISER_T) - TREAD_T - drop
    y_end = m * RUN + RISER_T
    pts += [(y_end, max(zb(y_end), 0.0)), (RISER_T + (TREAD_T + drop) / s, 0.0)]
    return poly(pts)


def stringers():
    cs = stringer_cs()
    return union([along_x(cs, x0, x0 + STR_T) for x0 in (-WIDTH / 2, WIDTH / 2 - STR_T)])


def riser_hole(i):
    return Manifold.cylinder(200, HOLE_D / 2, circular_segments=SEG).rotate((-90, 0, 0)) \
        .translate((LIGHT_X, i * RUN - 50, light_z(i)))


def risers():
    out = []
    for i in range(STEPS - 1):
        r = box(-WIDTH / 2, i * RUN, i * RISE, WIDTH / 2, i * RUN + RISER_T, (i + 1) * RISE - TREAD_T)
        out.append(r - riser_hole(i))
    return union(out)


def fascia():
    i = STEPS - 1
    f = box(-DECK_W / 2, i * RUN, i * RISE, DECK_W / 2, i * RUN + RISER_T, DECK_Z - TREAD_T)
    return f - riser_hole(i)


def treads():
    out = []
    for i in range(STEPS - 1):
        y0, y1 = i * RUN - NOSE, (i + 1) * RUN + RISER_T
        half = (y1 - y0 - 6.0) / 2
        for y in (y0, y0 + half + 6.0):
            out.append(box(-WIDTH / 2 - 20, y, (i + 1) * RISE - TREAD_T, WIDTH / 2 + 20, y + half, (i + 1) * RISE))
    return union(out)


def deck():
    y0 = (STEPS - 1) * RUN - NOSE
    n = int(DECK_D // 146)
    return union([box(-DECK_W / 2, y0 + k * 146, DECK_Z - TREAD_T, DECK_W / 2, y0 + k * 146 + 140, DECK_Z) for k in range(n)])


def joists():
    z0, z1 = JOIST_Z
    rim = box(-DECK_W / 2, JOIST_Y0, z0, DECK_W / 2, JOIST_Y1, z1)
    rim -= riser_hole(STEPS - 1)
    # the cables' holes: one low under the top tread for the chain and the bottom sensor
    rim -= Manifold.cylinder(100, 6.0, circular_segments=24).rotate((-90, 0, 0)).translate((40.0, JOIST_Y0 - 20, z0 + 25))
    sides = union([box(x, JOIST_Y1, z0, x + JOIST_T, (STEPS - 1) * RUN + DECK_D - 60, z1)
                   for x in (-DECK_W / 2, DECK_W / 2 - JOIST_T)])
    return rim + sides


def deck_posts():
    z1 = JOIST_Z[0]
    return union([box(x - POST / 2, JOIST_Y1, 0.0, x + POST / 2, JOIST_Y1 + POST, z1)
                  for x in (-DECK_W / 2 + POST / 2 + 40, DECK_W / 2 - POST / 2 - 40)])


def newel_posts():
    (bx, by), (tx, ty) = BOTTOM_POST, TOP_POST
    return box(bx - POST / 2, by - POST / 2, 0.0, bx + POST / 2, by + POST / 2, 1000.0) + \
        box(tx - POST / 2, ty - POST / 2, DECK_Z, tx + POST / 2, ty + POST / 2, DECK_Z + 1000.0)


def handrail():
    (bx, by), (tx, ty) = BOTTOM_POST, TOP_POST
    return wire([(bx, by, 920.0), (tx, ty, DECK_Z + 920.0)], 22.0, 20)


def ground():
    lawn = box(-3000, -2500, -40, 3000, (STEPS - 1) * RUN + DECK_D + 200, -4)
    return lawn


def landing():
    out = []
    for ix in range(-2, 2):
        for iy in range(3):
            out.append(box(ix * 450 + 4, -NOSE - 20 - (iy + 1) * 450 + 4, -40, (ix + 1) * 450 - 4, -NOSE - 20 - iy * 450 - 4, 0))
    return union(out)


# ================================================================= the lights in the stair
def each(fn):
    return lambda: union([light_to_world(fn(), i) for i in range(STEPS)])


def chain_order():
    """The steps from the box: the top one first, then down the stair."""
    return list(range(STEPS - 1, -1, -1))


def back_pt(i, dz=0.0):
    """Where a light's cables leave its back cap, in the world."""
    return light_pt((0.0, 5.0, -BODY_L - CAP_LIP - 8.0 - dz), i)


def gland_out(entry):
    return box_pt((eave.ENTRY_X[entry], -eave.BOX_HI / 2 - eave.BOX_WALL - 22.0, eave.ENTRY_Z))


def feed_path():
    """The box to the top step: along the joist's back and into the fascia's hole from behind."""
    gx, gy, gz = gland_out(ENTRY["steps"])
    top = STEPS - 1
    bx, by, bz = back_pt(top)
    return [(gx, gy, gz), (gx, gy, gz - 30), (gx + 40, JOIST_Y1 + 25, JOIST_Z[0] + 30),
            (bx - 60, JOIST_Y1 + 25, bz - 20), (bx, JOIST_Y1 + 25, bz), (bx, by, bz)]


def jumper_path(i):
    """From step i's back down to step i - 1's: back past the next riser, down, and forward. The top step's goes
    out through the joist, then back through the hole low in it."""
    ax, ay, az = back_pt(i)
    bx, by, bz = back_pt(i - 1)
    if i == STEPS - 1:
        hz = JOIST_Z[0] + 25
        return [(ax + 6, ay, az), (ax + 25, JOIST_Y1 + 20, az - 20), (40.0, JOIST_Y1 + 20, hz), (40.0, JOIST_Y0 - 20, hz),
                (bx + 20, by + 40, bz + 10), (bx + 6, by, bz)]
    mid_y = (i - 1) * RUN + RISER_T + 70
    return [(ax + 6, ay, az), (ax + 25, ay + 30, az - 25), (bx + 25, mid_y + RUN - 40, bz + 30), (bx + 20, mid_y, bz + 10),
            (bx + 6, by, bz)]


def sensor_path(which):
    gx, gy, gz = gland_out(ENTRY[which])
    if which == "top":
        x, y, z = pod_pt((0.0, -POD[1] / 2 - 2.0, 3.0), "top")
        tx, ty = TOP_POST
        return [(x, y, z), (x, y, DECK_Z + 80), (tx + 30, ty + POST / 2 + 20, DECK_Z), (tx + 30, ty + POST / 2 + 20, DECK_Z - 40),
                (gx - 30, gy + 10, gz - 120), (gx, gy, gz - 30), (gx, gy, gz)]
    x, y, z = pod_pt((0.0, -POD[1] / 2 - 2.0, 3.0), "bottom")
    bx, by = BOTTOM_POST
    hz = JOIST_Z[0] + 25
    return [(x, y, z), (x, y, 300.0), (bx + POST / 2 + 8, by + POST / 2 + 15, 250.0), (-WIDTH / 2 + STR_T + 15, 300.0, 120.0),
            (-WIDTH / 2 + STR_T + 15, JOIST_Y0 - 30, hz - 10), (40.0 - 14, JOIST_Y0 - 20, hz - 2), (40.0 - 14, JOIST_Y1 + 20, hz - 2),
            (gx - 20, gy + 10, gz - 150), (gx, gy, gz - 30), (gx, gy, gz)]


def supply_path():
    gx, gy, gz = gland_out(ENTRY["supply"])
    return [(gx, gy, gz), (gx, gy, gz - 60), (gx - 60, gy + 60, 300.0), (gx - 120, gy + 120, -40.0)]


def path_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def cut_m(pts, spare=0.3):
    """A cable to cut: its path, and spare for the ends."""
    return path_len(pts) / 1000 + spare


def feed_m():
    return cut_m(feed_path())


def jumper_m():
    """The longest jumper between steps: cut them all this long."""
    return max(cut_m(jumper_path(i)) for i in range(1, STEPS))


def cables():
    ps = [feed_path()] + [jumper_path(i) for i in range(1, STEPS)]
    return union([wire(p, CABLE_D / 2, 14) for p in ps])


def sensor_cables():
    return union([wire(sensor_path(w), CABLE_D / 2, 14) for w in ("bottom", "top")])


def supply_cable():
    return wire(supply_path(), 3.0, 14)


# ================================================================= the sensor pods (pod frame)
def pod_body():
    """Holds a PIR on a post: a hood over its dome, open at the back, an ear top and bottom. Prints back down."""
    w, h, d = POD
    outer = slab(CrossSection.square((w, h), center=True).offset(0.0), 0.0, d)
    outer = outer - box(-w / 2 - 1, -h / 2 - 1, d - 4, w / 2 + 1, h / 2 + 1, d + 1) + \
        slab(CrossSection.square((w - 4, h - 4), center=True), d - 4.0, d)
    inner = box(-w / 2 + POD_WALL, -h / 2 + POD_WALL, -1.0, w / 2 - POD_WALL, h / 2 - POD_WALL, d - POD_WALL)
    body = outer - inner
    px, py = PIR_AT
    body -= cyl(PIR_HOLE_R, d - POD_WALL - 1, d + 1, px, py, 32)
    # a little brow over the dome
    brow = ring(PIR_HOLE_R + 3.0, PIR_HOLE_R + 1.0, d, d + 6.0, seg=32).translate((px, py, 0)) ^ \
        box(px - 10, py + 2.0, d - 1, px + 10, py + 10, d + 7)
    body += brow
    ew, er, et = POD_EAR
    for s in (-1, 1):
        ear = box(-ew / 2, s * h / 2 - (0 if s > 0 else er), 0.0, ew / 2, s * h / 2 + (er if s > 0 else 0), et)
        ear -= cyl(2.2, -1, et + 1, 0.0, s * (h / 2 + er / 2), 24)
        body += ear
    body -= box(-3.0, -h / 2 - 1, -1.0, 3.0, -h / 2 + POD_WALL + 1, 5.0)       # the cable's notch, at the back
    return body


def pir():
    px, py = PIR_AT
    d = POD[2]
    dome = cyl(PIR_DOME_R, d - POD_WALL, d + 2.5, px, py, 32) + \
        Manifold.sphere(PIR_DOME_R, 32).scale((1, 1, 0.8)).translate((px, py, d + 2.5))
    board = box(px - 5.0, py - 19.0, d - POD_WALL - 9.0, px + 5.0, py + 4.0, d - POD_WALL - 0.5)
    return dome + board


def each_pod(fn):
    return lambda: union([pod_to_world(fn(), w) for w in ("bottom", "top")])


def pod_screws():
    out = []
    h, er = POD[1], POD_EAR[1]
    for s in (-1, 1):
        y = s * (h / 2 + er / 2)
        out += [cyl(3.8, POD_EAR[2], POD_EAR[2] + 2.0, 0.0, y, 24), cyl(2.0, -30, POD_EAR[2], 0.0, y, 16)]
    return union(out)


# ================================================================= the sums (the planner re-does these in JavaScript)
def ramp(dt, fade):
    """0 before the start, 1 once the fade is over."""
    if dt <= 0:
        return 0.0
    if fade <= 0 or dt >= fade:
        return 1.0
    return dt / fade


def step_level(t, t_on, up, t_last, i, n, step_ms=STEP_MS, fade_ms=FADE_MS, stay_ms=STAY_S * 1000):
    """Step i's warm white, 0 to 1, at time t (ms): on in turn from t_on, the way the walker's going, and off in the
    same order from stay_ms after the last movement. firmware/packages/stairs.h's level() is the same."""
    k = i if up else n - 1 - i
    on = ramp(t - t_on - k * step_ms, fade_ms)
    off = ramp(t - t_last - stay_ms - k * step_ms, fade_ms)
    return min(on, 1.0 - off)


def sweep_done(t_last, n, step_ms=STEP_MS, fade_ms=FADE_MS, stay_ms=STAY_S * 1000):
    return t_last + stay_ms + (n - 1) * step_ms + fade_ms


def motion(state, t, from_bottom, n, step_ms=STEP_MS, fade_ms=FADE_MS, stay_ms=STAY_S * 1000):
    """A sensor saw someone. If the stair is dark, a new sweep starts from that end; either way the stay restarts."""
    if t >= sweep_done(state["t_last"], n, step_ms, fade_ms, stay_ms):
        state["t_on"], state["up"] = t, from_bottom
    state["t_last"] = t
    return state


def to_byte(x):
    x = min(max(x, 0.0), 1.0)
    return int(math.floor(x * 255.0 + 0.5))


def stair_frame(t, state, n, walk=WALK, glow=GLOW, dark=True, step_ms=STEP_MS, fade_ms=FADE_MS, stay_ms=STAY_S * 1000):
    """Each step's (red, green, blue) bytes: red drives the amber string, green and blue the two warm-white ones."""
    out = []
    for i in range(n):
        w = to_byte(walk * step_level(t, state["t_on"], state["up"], state["t_last"], i, n, step_ms, fade_ms, stay_ms))
        a = to_byte(glow) if dark else 0
        out.append((a, w, w))
    return out


def string_v(kind):
    s = STRINGS[kind]
    return s["n"] * s["vf"] + s["r"] * CH_MA / 1000


def chain_plan(n=STEPS, feed=None, jump=None, awg=CABLE_AWG, walk=WALK, glow=GLOW, white_vf=None, amber_vf=None, run=RUN,
               step_ms=STEP_MS, fade_ms=FADE_MS):
    """The volts at each step, down the chain from the box, with every step at full; the current, the power, the
    light."""
    feed = feed_m() if feed is None else feed
    jump = jump_m_default() if jump is None else jump
    wvf = STRINGS["white"]["vf"] if white_vf is None else white_vf
    avf = STRINGS["amber"]["vf"] if amber_vf is None else amber_vf
    sw = STRINGS["white"]["n"] * wvf + STRINGS["white"]["r"] * CH_MA / 1000
    sa = STRINGS["amber"]["n"] * avf + STRINGS["amber"]["r"] * CH_MA / 1000
    step_a = (3 * CH_MA + IDLE_MA) / 1000
    ohm = AWG_OHM_M[awg]
    v = SUPPLY_V - BRIDGE_V
    volts, heads = [], []
    for c in range(n):
        length = feed if c == 0 else jump
        v -= 2 * ohm * length * (n - c) * step_a
        volts.append(v)
        heads.append(min(v - D1_V - sw, v - D1_V - sa))
    amps = n * step_a
    led_w = {"white": STRINGS["white"]["n"] * wvf * CH_MA / 1000, "amber": STRINGS["amber"]["n"] * avf * CH_MA / 1000}
    lm_white = STRINGS["white"]["count"] * led_w["white"] * STRINGS["white"]["lmw"]
    lm_amber = led_w["amber"] * STRINGS["amber"]["lmw"]
    patch = PATCH_W * run / 1000
    return {
        "volts": volts, "heads": heads, "v_last": volts[-1], "head_min": min(heads), "ok": min(heads) >= OUT_MIN_V,
        "step_a": step_a, "amps": amps, "f1_ok": amps + BOARD_W / SUPPLY_V <= F1_HOLD_A,
        "full_w": SUPPLY_V * amps + BOARD_W,
        "walk_w": SUPPLY_V * n * (2 * CH_MA * walk + CH_MA * glow + IDLE_MA) / 1000 + BOARD_W,
        "glow_w": SUPPLY_V * n * (CH_MA * glow + IDLE_MA) / 1000 + BOARD_W,
        "idle_w": SUPPLY_V * n * IDLE_MA / 1000 + BOARD_W,
        "lm_white": lm_white, "lm_amber": lm_amber,
        "lux_walk": lm_white * walk * ON_TREAD / patch, "lux_glow": lm_amber * glow * ON_TREAD / patch,
        "sweep_s": ((n - 1) * step_ms + fade_ms) / 1000, "feed_ok": feed <= FEED_MAX_M,
    }


def jump_m_default():
    return jumper_m()


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    fa, vi, ca, cp = face(), visor(), carrier(), back_cap()
    b, lw, la, bp, bs = pcb(), leds("white"), leds("amber"), back_parts(), board_screws()
    # the board's holes against the carrier's bosses, and the board in the bore
    for x, y, d in BOARD_HOLES:
        if math.hypot(x, y) + d / 2 + 0.5 > BOARD_R:
            bad.append(f"board: the hole at ({x:.1f}, {y:.1f}) is too near the edge")
    if BOARD_R > TUBE_RI - CAR_FIT - 0.3:
        bad.append("board: it doesn't clear the bore")
    for name, m in (("board", b), ("white LEDs", lw), ("amber LEDs", la), ("back parts", bp), ("lens", lens())):
        for pn, p in (("face", fa), ("carrier", ca), ("back cap", cp)):
            v = vol(p ^ m)
            if v > 0.02:
                bad.append(f"{pn}: the {name} runs into it ({v:.2f} mm³)")
    v = vol(bp ^ bs)
    if v > 0.02:
        bad.append(f"board: a screw head lands on a part ({v:.2f} mm³)")
    if vol(ca ^ fa) > 0.05:
        bad.append(f"carrier: it runs into the face ({vol(ca ^ fa):.2f} mm³)")
    if vol(cp ^ fa) > 0.05:
        bad.append(f"back cap: it runs into the face ({vol(cp ^ fa):.2f} mm³)")
    if vol(vi ^ fa) > 0.05:
        bad.append(f"visor: it runs into the face ({vol(vi ^ fa):.2f} mm³)")
    if BOARD_Z - BOARD_T - max(PART_H.values()) - 1.4 < -BODY_L + CAP_L:
        bad.append("back cap: no room behind the board for the wires")
    # every LED in the window, so the lens shows them all
    for p in PLACE:
        if p["name"].startswith("LED"):
            r = max(math.hypot(p["x"] + sx * p["width"] / 2, p["y"] + sy * p["height"] / 2) for sx in (-1, 1) for sy in (-1, 1))
            if r > WIN_R - 0.3:
                bad.append(f"window: {p['name']} is partly behind the flange ({r:.1f} mm out)")
    # the light in the riser
    if 2 * TUBE_R > HOLE_D - 0.4:
        bad.append(f"face: the tube ({2 * TUBE_R:.1f} mm) is tight in a {HOLE_D:g} mm hole")
    if BODY_L < RISER_T + 3:
        bad.append("face: the tube doesn't reach through the riser")
    top_room = RISE - TREAD_T - LIGHT_Z
    if FL_R > top_room - 3 or FL_R > LIGHT_Z - 3:
        bad.append(f"riser: the flange doesn't fit between the riser's edges ({top_room:.0f} mm above the hole)")
    for a in SCREW_ANG:
        y = SCREW_R * math.sin(math.radians(a))
        if LIGHT_Z + y > RISE - TREAD_T - 6:
            bad.append("riser: a face screw is too near its top edge")
    if HOOD_L + FL_T + VISOR_T > NOSE + 40:
        bad.append("visor: it reaches out past the nosing")
    # the lights' backs clear the stair's wood (the top one sits in the rim joist's hole)
    wood = stringers() + treads()
    for i in range(STEPS):
        lm = light_to_world(fa + cp, i)
        v = vol(lm ^ wood)
        if v > 0.1:
            bad.append(f"step {i + 1}: the light runs into the stair's wood ({v:.1f} mm³)")
    v = vol(light_to_world(fa, STEPS - 1) ^ joists())
    if v > 0.1:
        bad.append(f"top step: the light runs into the rim joist ({v:.1f} mm³)")
    # the box on the joist
    bz0, bz1 = BOX_Z - eave.BOX_HI / 2 - eave.BOX_WALL, BOX_Z + eave.BOX_HI / 2 + eave.BOX_WALL
    if bz0 < JOIST_Z[0] - 20 or bz1 > JOIST_Z[1]:
        bad.append(f"box: it doesn't sit on the rim joist ({bz0:.0f} to {bz1:.0f} mm, the joist {JOIST_Z[0]:.0f} to {JOIST_Z[1]:.0f})")
    # the pod and its PIR
    pb, pr = pod_body(), pir()
    v = vol(pb ^ pr)
    if v > 0.5:
        bad.append(f"sensor pod: the PIR runs into it ({v:.1f} mm³)")
    # the electrics
    pl = chain_plan()
    if not pl["ok"]:
        bad.append(f"chain: the last step's strings have {pl['head_min']:.2f} V to spare, under the WS2811's {OUT_MIN_V} V")
    if not pl["f1_ok"]:
        bad.append(f"chain: {pl['amps']:.2f} A through the V2 board, over its {F1_HOLD_A} A polyfuse")
    if not pl["feed_ok"]:
        bad.append(f"chain: the data feed is {feed_m():.1f} m, over {FEED_MAX_M:g} m")
    return bad


# ================================================================= the parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, step=None):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["step"] = step
    return p


def B(fn):
    return lambda: box_to_world(fn())


EX_OUT = (0, -60, 0)
EX_BACK = (0, 60, 0)
EX_BOX, EX_LID = (0, 110, 0), (0, 220, 0)


def build_parts():
    pl = chain_plan()
    P = [
        part("lawn", "Lawn", ground, "lawn", (0, 0, 0), "context", "Lawn."),
        part("landing", "Landing", landing, "paver", (0, 0, 0), "context", "Paving slabs at the foot of the stair."),
        part("stringers", "Stringers", stringers, "wood_dark", (0, 0, 0), "context",
             f"Two 2x12s, {STEPS - 1} notches: {RISE:.0f} mm rises, {RUN:.0f} mm runs."),
        part("risers", "Riser boards", risers, "wood", (0, 0, 0), "context",
             f"{RISER_T:.0f} mm boards, a {HOLE_D:g} mm (1-3/8 in) hole in each for its light."),
        part("treads", "Treads", treads, "wood", (0, 0, 0), "context", "Two deck boards each."),
        part("deck", "Deck", deck, "wood", (0, 0, 0), "context", f"At {DECK_Z:.0f} mm."),
        part("fascia", "Fascia (the top riser)", fascia, "wood", (0, 0, 0), "context",
             "The top step's light goes through it and into the rim joist behind."),
        part("joists", "Rim and side joists", joists, "wood_dark", (0, 0, 0), "context",
             "2x10s. The rim joist has the top light's hole through it, and a 12 mm hole low down for the cables."),
        part("deck_posts", "Deck posts", deck_posts, "wood_dark", (0, 0, 0), "context", "4x4s."),
        part("newels", "Newel posts", newel_posts, "wood_dark", (0, 0, 0), "context", "4x4s at the foot and the head."),
        part("handrail", "Handrail", handrail, "wood", (0, 0, 0), "context", "Round, 45 mm."),
    ]
    for i in range(STEPS):
        P += [
            part(f"lens_{i}", "Lens", lambda i=i: light_to_world(lens(), i), "diffuser", EX_OUT, "bought",
                 "A 30 × 2 mm opal acrylic disc, bedded in silicone against the flange.", "lens", glow=1.0, step=i),
            part(f"white_{i}", "Warm-white LEDs", lambda i=i: light_to_world(leds("white"), i), "led", EX_BACK, "bought",
                 f"Six 2835s, 2700 K, in two strings: ≈{pl['lm_white']:.0f} lm at full.", "board", glow=2.0, step=i),
            part(f"amber_{i}", "Amber LEDs", lambda i=i: light_to_world(leds("amber"), i), "led_amber", EX_BACK, "bought",
                 f"Four 2835s, 590 nm: the night glow, ≈{pl['lm_amber']:.0f} lm at full.", "board", glow=2.0, step=i),
        ]
    P += [
        part("faces", "Faces", each(face), "printed", EX_OUT, "printed",
             f"{STEPS} of them. The flange, the lens's seat and the tube into the riser. Print face down.", "face"),
        part("visors", "Visors", each(visor), "printed", (0, -90, 0), "printed",
             "An eyelid over each, so the light goes down on the tread and not into your eyes. Print base down.", "face"),
        part("face_screws", "#4 × 3/4 in screws", each(face_screws), "steel", (0, -90, 0), "bought",
             "Two a light, stainless, countersunk, through the visor and flange.", "face"),
        part("carriers", "Carriers", each(carrier), "printed", EX_BACK, "printed",
             "A ring between the lens and the board, with its two bosses. Print flat.", "board"),
        part("boards", "Step boards", each(pcb), "pcb", EX_BACK, "made",
             "28 mm, a WS2811 and ten LEDs: one pixel a step. Made from board/ (Gerbers, BOM and CPL for an assembled "
             "order).", "board"),
        part("board_back", "Board parts", each(back_parts), "module", EX_BACK, "made",
             "The WS2811, the SS14, the resistors and the capacitor, on the back.", "board"),
        part("pads", "Wire pads", each(pads), "solder", EX_BACK, "made", "IN and OUT, each + D −.", "board"),
        part("board_screws", "M2 × 6 screws", each(board_screws), "steel", EX_BACK, "bought", "Self-tapping, two a board.", "board"),
        part("caps", "Back caps", each(back_cap), "printed", (0, 120, 0), "printed",
             "Close each tube; the two cables through them, sealed with silicone. Print flat.", "cap"),
        part("orings", "O-rings", each(o_ring), "rubber", (0, 120, 0), "bought", "2 mm cord, on each cap.", "cap"),
        part("tails", "Cable ends", each(tails), "cable", (0, 120, 0), "bought", "IN and OUT.", "cap"),
        part("cables", "Feed and jumpers", cables, "cable", (0, 0, 0), "bought",
             f"3-core {CABLE_AWG} AWG: a {feed_m():.1f} m feed from the box to the top step, and {STEPS - 1} jumpers of "
             f"{jumper_m():.1f} m down the stair.", "cables"),
        part("sensor_cables", "Sensor leads", sensor_cables, "cable", (0, 0, 0), "bought",
             f"3-core: {cut_m(sensor_path('bottom')):.1f} m from the foot, {cut_m(sensor_path('top')):.1f} m from the head.",
             "sensors"),
        part("pods", "Sensor pods", each_pod(pod_body), "printed", (0, -60, 0), "printed",
             "One on the newel post at the foot, one on the post at the head, facing away from the stair. Print back down.",
             "sensors"),
        part("pirs", "AM312 PIR sensors", each_pod(pir), "pir", (0, -60, 0), "bought",
             "3.3 V, so they run off the board's 3V3. About 3 m and 100°.", "sensors"),
        part("pod_screws", "#8 × 1-1/4 in screws", each_pod(pod_screws), "steel", (0, -60, 0), "bought", "Two a pod.", "sensors"),
        part("box", "Controller box", B(eave.box_body), "printed_white", (0, 0, 0), "printed",
             "The eave lights' box, on the rim joist's back under the deck. Print back down.", "box"),
        part("gasket", "Rim seal, 2 mm cord", B(eave.gasket), "rubber", EX_BOX, "bought",
             f"{eave.groove_len():.0f} mm of 2 mm silicone cord.", "lid"),
        part("lid", "Box lid", B(eave.lid), "printed_white", EX_LID, "printed", "The eave lights' lid. Print face down.", "lid"),
        part("lid_screws", "M3 × 10 screws", B(eave.box_screws), "steel", EX_LID, "bought", "Stainless.", "lid"),
        part("board", "V2 control board", B(eave.board), "pcb", EX_BOX, "made",
             "Fitted for bullets (JP1 on 1-2, 12 V to J2): J2 drives the chain; the sensors on J4's D8 and D9.", "board_v2"),
        part("board_parts", "Board parts", B(eave.board_parts), "module", EX_BOX, "made", "The V2 board's parts.", "board_v2"),
        part("xiao", "XIAO ESP32-C6", B(eave.board_xiao), "pcb_black", EX_BOX, "bought",
             "Runs the sweep itself, so the stair works with Home Assistant down.", "board_v2"),
        part("box_inserts", "M3 heat-set inserts", B(eave.box_inserts), "brass", (0, 0, 0), "bought", "In the rim.", "box"),
        part("wagos", "WAGO 221-415 × 2", B(eave.wagos), "wago", EX_BOX, "bought", "12 V and GND.", "box"),
        part("fuses", "ATM inline fuse holders", B(eave.fuses), "fuse", EX_BOX, "bought", "1 A for the board and the stair.", "box"),
        part("glands", "Cable glands and plugs", B(eave.glands), "nylon", (0, 0, 0), "bought",
             "1/4 in NPT: 12 V in, the steps, two sensors; plugs in the spares.", "box"),
        part("vent", "M12 × 1.5 breather vent", B(eave.vent), "nylon", (0, 0, 0), "bought", "Lets the box breathe.", "box"),
        part("supply_cable", "12 V in", supply_cable, "cable_feed", (0, 0, 0), "bought",
             "From the yard's 12 V run, or a small 12 V supply.", "power"),
    ]
    return P


PARTS = build_parts()


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "stair_planner.html", "guide": "step_build_guide.html", "viewer": "step_light_viewer.html"}
PRINTED = {"face": face, "visor": visor, "carrier": carrier, "back cap": back_cap, "sensor pod": pod_body,
           "box": eave.box_body, "lid": eave.lid, "gauge": gauge}


def printed_count():
    return {"face": STEPS, "visor": STEPS, "carrier": STEPS, "back cap": STEPS, "sensor pod": 2, "box": 1, "lid": 1, "gauge": 1}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = chain_plan()
    n = printed_count()
    total_g = sum(grams(f()) * n[k] for k, f in PRINTED.items() if k != "gauge")
    return [
        ("Stair", f"{STEPS} risers of {RISE:.0f} mm, {RUN:.0f} mm runs, {WIDTH:.0f} mm wide · a light in each, the top one "
                  "in the deck's fascia"),
        ("Light", f"A 28 mm board in each: six 2700 K LEDs (≈{pl['lm_white']:.0f} lm) and four amber (≈{pl['lm_amber']:.0f} lm) · "
                  f"≈{pl['lux_walk']:.0f} lux on the tread at {WALK * 100:.0f} %"),
        ("Fitting", f"A {HOLE_D:g} mm (1-3/8 in) hole, two screws · a printed gauge for the pilots"),
        ("Chain", f"From the top step down: a {feed_m():.1f} m feed, {jumper_m():.1f} m jumpers, 3-core {CABLE_AWG} AWG · "
                  f"{pl['v_last']:.2f} V at the last step, {pl['head_min']:.2f} V to spare"),
        ("Sensors", "Two AM312 PIRs in printed pods, on the newel posts at the foot and the head · D8 and D9"),
        ("Power", f"{pl['full_w']:.1f} W with every step full on · ≈{pl['walk_w']:.1f} W on a walk · ≈{pl['glow_w']:.1f} W "
                  f"glowing · {pl['idle_w']:.1f} W dark"),
        ("Control", "V2 board in the eave lights' box, on the rim joist · ESPHome over Thread · the sweep runs on the board"),
        ("Print", f"≈{total_g:.0f} g ASA solid · no supports"),
    ]


def write_viewer(parts, path):
    pl = chain_plan()
    steps = []
    for i in range(STEPS):
        c = light_pt((0.0, 0.0, 2.0), i)
        steps.append({"c": [round(v, 1) for v in c], "tread_y": round(i * RUN - NOSE - (RUN - NOSE) / 2, 1),
                      "tread_z": round(i * RISE, 1)})
    model = {
        "steps": steps, "rise": RISE, "run": RUN, "nose": NOSE, "width": WIDTH, "deck_z": DECK_Z,
        "walk": WALK, "glow": GLOW, "step_ms": STEP_MS, "fade_ms": FADE_MS, "stay_s": STAY_S,
        "bottom_pod": [round(v, 1) for v in pod_pt((0, PIR_AT[1], POD[2]), "bottom")],
        "top_pod": [round(v, 1) for v in pod_pt((0, PIR_AT[1], POD[2]), "top")],
        "views": {"stair": [[1700, -2600, 1500], [0, 400, 420]],
                  "step": [[320, -520, light_z(1) + 260], [0, RUN, light_z(1)]],
                  "light": [[90, -150, light_z(1) + 40], [0, RUN, light_z(1)]],
                  "under": [[700, JOIST_Y1 + 900, 380], [BOX_X + 100, JOIST_Y1, BOX_Z]],
                  "deck": [[-1200, JOIST_Y1 + 2200, DECK_Z + 1300], [0, (STEPS - 2) * RUN, 400]]},
        "specs": specs(), "check": {"head_min": round(pl["head_min"], 3)}, "parts": []}
    for p in PARTS:
        key = p["key"]
        g = None
        if p["kind"] == "printed":
            g = round(parts[key].volume() / 1000 * ASA_DENSITY, 1)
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
          "steel": "#9aa0a6", "cable": "#26282a", "cable_feed": "#3b3f44", "rubber": "#151515", "pcb": "#1f5a40",
          "pcb_black": "#1d1f1e", "module": "#2d4a6b", "solder": "#c9ccd0", "brass": "#c9a24a", "wago": "#e9ecef",
          "fuse": "#c2352b", "nylon": "#202020", "pir": "#f2f2ee", "lawn": "#6f8f4e", "paver": "#cfc8bb",
          "wood": "#a7835e", "wood_dark": "#86684a"}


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

    skip = ("box_inserts", "lid_screws", "board_screws")
    scene = [(parts[p["key"]], p["mat"], 1) for p in PARTS if p["key"] not in skip]
    shot("stair", scene, [(1700, -2600, 1500), (0, 400, 420), (0, 0, 1)], size=(1400, 1050))
    z1 = light_z(1)
    near = [(parts[p["key"]], p["mat"], 1) for p in PARTS
            if p["key"] in ("risers", "treads", "stringers", "faces", "visors", "face_screws", "lens_1", "lens_0", "landing")]
    shot("step", near, [(320, -520, z1 + 260), (0, RUN, z1), (0, 0, 1)], size=(1200, 900))
    # one light, cut down its middle
    cut = box(0, -80, -80, 80, 80, 80)
    one = [(face() - cut, "printed", 1), (visor() - cut, "printed", 1), (carrier() - cut, "printed", 1),
           (back_cap() - cut, "printed", 1), (lens() - cut, "diffuser", 1), (pcb() - cut, "pcb", 1),
           (leds("white") - cut, "led", 1), (leds("amber") - cut, "led_amber", 1), (back_parts() - cut, "module", 1),
           (o_ring() - cut, "rubber", 1), (face_screws(), "steel", 1), (board_screws(), "steel", 1), (tails(), "cable", 1),
           (box(-40, -40, -RISER_T, 0, 40, 0) - cyl(HOLE_D / 2, -RISER_T - 1, 1), "wood", 1)]
    shot("section", one, [(150, 60, 40), (0, 0, -12), (0, 1, 0)], size=(1200, 900))
    exploded = []
    for m, mat, dz in ((visor(), "printed", 30), (face_screws(), "steel", 45), (face(), "printed", 0), (lens(), "diffuser", -20),
                       (carrier(), "printed", -40), (pcb(), "pcb", -60), (leds("white"), "led", -60),
                       (leds("amber"), "led_amber", -60), (back_parts(), "module", -60), (board_screws(), "steel", -70),
                       (back_cap(), "printed", -95), (o_ring(), "rubber", -95)):
        exploded.append((m.translate((0, 0, dz)), mat, 1))
    shot("parts", exploded, [(260, 90, 10), (0, 0, -30), (0, 1, 0)], size=(1300, 800))
    under = [(parts[k], m, 1) for k, m in (("joists", "wood_dark"), ("deck", "wood"), ("box", "printed_white"),
                                           ("lid", "printed_white"), ("glands", "nylon"), ("vent", "nylon"),
                                           ("cables", "cable"), ("sensor_cables", "cable"), ("supply_cable", "cable_feed"),
                                           ("caps", "printed"), ("tails", "cable"), ("deck_posts", "wood_dark"),
                                           ("stringers", "wood_dark"))]
    shot("under", under, [(700, JOIST_Y1 + 900, 380), (BOX_X + 100, JOIST_Y1, BOX_Z), (0, 0, 1)], size=(1300, 950))
    pod = [(pod_body(), "printed", 1), (pir(), "pir", 1), (pod_screws(), "steel", 1),
           (box(-POST / 2, -POST / 2, -POST, POST / 2, 80, 0), "wood_dark", 1)]
    shot("pod", pod, [(110, 40, 160), (0, 0, 12), (0, 1, 0)], size=(900, 900))
    g = gauge()
    shot("gauge", [(g, "printed_white", 1)], [(60, -40, 220), (0, 20, 0), (0, 1, 0)], size=(900, 900))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def face_down(m):
    return flat(m.rotate((180, 0, 0)))


def fit_plates():
    """PLA, before the set: one light (the tube in a test hole, the lens's seat, the carrier's key, the board's screws,
    the cap's O-ring and cables) and the gauge, which stays PLA."""
    return [("1 Fit check - one light and the gauge",
             [("Face", face_down(face())), ("Visor", flat(visor())), ("Carrier", flat(carrier())),
              ("Back cap", flat(back_cap())), ("Gauge", flat(gauge())), ("Sensor pod", flat(pod_body()))])]


def asa_plates():
    faces, rest = [], []
    for k in range(STEPS):
        faces += [(f"Face {k + 1}", face_down(face())), (f"Visor {k + 1}", flat(visor()))]
        rest += [(f"Carrier {k + 1}", flat(carrier())), (f"Back cap {k + 1}", flat(back_cap()))]
    rest += [(f"Sensor pod {k + 1}", flat(pod_body())) for k in range(2)]
    return [("1 Step light - box", [("Box", flat(eave.box_body()))]),
            ("2 Step light - lid", [("Lid", flat(eave.lid().rotate((180, 0, 0))))]),
            ("3 Step light - faces and visors", faces),
            ("4 Step light - carriers, caps and pods", rest)]


# ================================================================= planner
LEDS_W = [
    {"key": "ww", "label": "2835, 2700 K, CRI 90 (2.9 V)", "vf": 2.9, "lmw": 110.0},
    {"key": "ww_lo", "label": "2835, low forward voltage (2.8 V)", "vf": 2.8, "lmw": 115.0},
    {"key": "ww_hi", "label": "2835, high forward voltage (3.1 V)", "vf": 3.1, "lmw": 105.0},
]
LEDS_A = [
    {"key": "amber", "label": "2835 amber, 590 nm (2.05 V)", "vf": 2.05, "lmw": 45.0},
    {"key": "amber_hi", "label": "2835 amber, 2.2 V", "vf": 2.2, "lmw": 45.0},
]


def write_planner(path):
    pl = chain_plan()
    plan = {"supply_v": SUPPLY_V, "bridge_v": BRIDGE_V, "d1_v": D1_V, "ch_ma": CH_MA, "idle_ma": IDLE_MA,
            "strings": STRINGS, "out_min_v": OUT_MIN_V, "awg": AWG_OHM_M, "cable_awg": CABLE_AWG, "f1_hold_a": F1_HOLD_A,
            "board_w": BOARD_W, "feed_max_m": FEED_MAX_M, "on_tread": ON_TREAD, "patch_w": PATCH_W,
            "walk": WALK, "glow": GLOW, "step_ms": STEP_MS, "fade_ms": FADE_MS, "stay_s": STAY_S,
            "steps": STEPS, "rise": RISE, "run": RUN, "feed_m": round(feed_m(), 1), "jump_m": round(jumper_m(), 1),
            "sensor_m": [round(cut_m(sensor_path("bottom")), 1), round(cut_m(sensor_path("top")), 1)],
            "leds_w": LEDS_W, "leds_a": LEDS_A, "pins": PINS,
            "check": {"head_min": round(pl["head_min"], 4), "full_w": round(pl["full_w"], 3)}}
    tpl = open(os.path.join(HERE, "stair_planner_template.html")).read()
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


BOM_SECTIONS = (("light", "Each step light"), ("board", "Each step board"), ("stair", "The stair"),
                ("control", "The controller"))


def write_bom():
    rows = bom_rows()
    n = printed_count()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Step light: bill of materials", "",
          f"Generated by `step_light.py` from `bom.csv` and the model, for a stair of {STEPS} steps.",
          "Prices are rough (US dollars, 2026-12-08). \"Each\" rows are per step light: multiply by the steps.", "",
          "## Printed (ASA; the gauge in anything)", "", "| Part | Qty | ASA each |", "| --- | ---: | ---: |"]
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
    pl = chain_plan()
    vs = ", ".join(f"{v:.2f}" for v in pl["volts"])
    print(f"  {STEPS} steps: feed {feed_m():.2f} m, jumpers {jumper_m():.2f} m; volts down the chain {vs}; "
          f"{pl['head_min']:.2f} V to spare at the worst string", file=sys.stderr)
    print(f"  {pl['amps']:.3f} A, {pl['full_w']:.1f} W full, {pl['walk_w']:.1f} W walking, {pl['glow_w']:.1f} W glowing, "
          f"{pl['idle_w']:.2f} W dark; {pl['lm_white']:.0f} lm white, {pl['lm_amber']:.1f} lm amber a step; "
          f"{pl['lux_walk']:.0f} lux walking, {pl['lux_glow']:.1f} lux glowing; sensors "
          f"{cut_m(sensor_path('bottom')):.1f} m and {cut_m(sensor_path('top')):.1f} m", file=sys.stderr)


if __name__ == "__main__":
    summary()
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "step_light_viewer.html"))
    write_planner(os.path.join(OUT, "stair_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "step_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "step_light_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    sys.path.insert(0, HERE)            # this folder's build_guide, not the eave lights'
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "step_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "step_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
