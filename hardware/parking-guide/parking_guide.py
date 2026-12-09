"""
Garage parking guide - concept model.

A light bar on the garage's front wall that tells the driver how far is left. As the car comes in, the bar's two ends
close in toward the middle: green while there's room, amber as it nears the stop, red when it's there, and flashing
red if it's gone too far. An ultrasonic sensor in a small pod at bumper height measures the distance; the bar sits at
the driver's eye height, where it shows over the bonnet. Once the car has been still for half a minute the bar goes
dark. Home Assistant sees the distance and whether the car is in, through ESPHome over Thread.

The control board is the V2 board (hardware/board-v2) in its rings build: its 5 V regulator and its data line (the
74HCT125, the 680 R and the clamp) drive a short WS2812B strip from J2. The sensor and a button come in through J4.

Printed (PETG; PLA first to check the fits):
  box        - floor against the wall. The V2 board on four standoffs; the DC jack, the button and the sensor's lead
               come in through the bottom wall; the channel goes into a socket in the right-hand wall.
  lid        - faces the room, four M3 screws into heat-set inserts in the corner bosses.
  far clip   - holds the channel's far end to the wall, as the closet light's.
  pod        - holds the ultrasonic sensor at bumper height, its two transducers through the front. Two screws
               through its ears into the wall.
Bought: the V2 board's parts (rings build), a 12 V plug-in supply, a DC jack, a push button, 60/m WS2812B strip,
17 x 7 mm channel with an opal diffuser, an HC-SR04-type ultrasonic sensor that runs at 3.3 V, 4-core cable. See
bom.csv.

Parametric: the bar's pixels and the heights.
    ../../.venv/bin/python parking_guide.py                      # 30 pixels (500 mm), bar at 1200 mm
    ../../.venv/bin/python parking_guide.py --pixels 20          # a 333 mm bar
    ../../.venv/bin/python parking_guide.py --bar-height 1400    # for a taller car
    ../../.venv/bin/python parking_guide.py --quick              # checks only

Frames: "box" and "pod": the print poses' own frames. The floor (the face against the wall) at z = 0, X along the
wall to the right as you face it, Y up the wall. "car": X across (the driver on the left), Y = s, how far behind the
front bumper, Z up. "world": Z up, the front wall's face at y = 0, the garage toward -Y, X to the right as you face the
wall; the car's centre line at x = 0. to_world() stands a box-frame part on the wall.

Run:   ../../.venv/bin/python parking_guide.py  ->  out/parking_guide_viewer.html, out/parking_planner.html,
       out/parking_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
import spotlight_v2 as v2  # noqa: E402  the control board's 3D parts and the heat-set insert's hole
from spotlight import box, poly  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the bar
PIXELS = _arg("--pixels", 30)          # WS2812B on the strip
PER_M = 60                             # pixels a metre
PITCH = 1000.0 / PER_M
STRIP_L = PIXELS * PITCH
CH_L = STRIP_L + 8.0                   # the channel out of the box: 2 mm at the box, 6 mm for the end cap
CH_W, CH_H, CH_T = 17.0, 7.0, 1.2      # 17 x 7 mm aluminium U channel, as the closet light's and the grow shelf's
CH_FIT = 0.15
STRIP_W, STRIP_T = 10.0, 0.3           # 10 mm WS2812B strip
LED = (5.0, 5.0, 1.6)                  # each 5050 package
DIFF_T = 1.0
PX_MA = 20.0                           # one colour of one WS2812B at full, at 5 V (the usual figure)
MAX_W = 6.0                            # the board's 5 V budget left for the strip: U1 gives 2 A, the README caps rings at 1.2 A
BRIGHT = 0.5                           # the guide's brightness: a garage is dim, and WS2812B are bright

# ================================================================= the box (box frame)
WALL, FLOOR = 2.4, 2.4
IX0, IX1 = -48.0, 48.0                 # inside, the board's centre at x = 0
IY0, IY1 = -46.0, 42.0                 # a bay under the board for the jack and the button
BOARD_Z0 = 25.0                        # the board's back face: J1's plug hangs 20 mm under it
DZ = BOARD_Z0 - v2.PCB_Z0              # the board's own frame (v2) into the box's
RIM_Z = BOARD_Z0 + v2.PCB_T + 17.4     # 2 mm over the XIAO's USB-C, the tallest part
LID_T, LID_PLUG = 2.4, 2.0
TOP_Z = RIM_Z + LID_T
R_OUT = 6.0
X0, X1 = IX0 - WALL, IX1 + WALL
Y0, Y1 = IY0 - WALL, IY1 + WALL
INSERT_D = v2.INSERT_D                 # M3 heat-set inserts, as V2's
INSERT_DEPTH = 6.5
STANDOFF_R = 4.0
BOSS_R = 4.5
BOSSES = [(IX0 + 4.5, IY1 - 4.5), (IX1 - 4.5, IY1 - 4.5), (IX0 + 4.5, IY0 + 4.5), (IX1 - 4.5, IY0 + 4.5)]
WALL_SCREWS = [(-27.0, 4.0), (27.0, 4.0)]   # #6 wood screws through the floor, before the board goes in
SCREW_D, CSK_D = 3.8, 7.6
JACK = {"x": 30.0, "z": 13.0, "hole": 11.2, "body_d": 10.5, "body_l": 19.0, "nut": 14.0}   # DC-022B, M11 thread
BUTTON = {"x": -29.0, "z": 13.0, "hole": 12.2, "body_d": 12.0, "body_l": 18.0, "nut": 15.0, "cap_d": 9.0}
LEAD_HOLE = (-12.0, 8.0, 5.6)          # x, z, diameter: the sensor's 4-core lead
SOCKET = 12.0                          # the channel goes this far into the box
SOCK_X0 = IX1 - SOCKET                 # the socket block, inside the right-hand wall
CHAN_Z = 0.0                           # the channel's back on the wall

# J4 on the board (hardware/board-v2/lib/breakout.tsx): 8 columns 2.54 mm apart, centred on x = 0, the GPIO row
# 5.08 mm under its centre at y = 28.46
J4_Y = 28.46
J4 = {"D8": (3.81, J4_Y - 5.08), "D9": (6.35, J4_Y - 5.08), "D10": (8.89, J4_Y - 5.08),
      "3V3": (-1.27, J4_Y - 2.54), "GND": (-1.27, J4_Y + 2.54)}

# ================================================================= the sensor pod (pod frame)
SR = (45.0, 20.0, 1.6)                 # an HC-SR04-type board
SR_CAN_R, SR_CAN_H, SR_CAN_X = 8.0, 12.0, 13.0
SR_Z0 = 6.0                            # the board's back: its chips and the wires pass behind it
SR_FRONT = SR_Z0 + SR[2]
POD_WALL, POD_FACE = 2.0, 2.0
POD_IX, POD_IY0, POD_IY1 = 24.5, -22.0, 12.0
POD_Z1 = SR_FRONT + SR_CAN_H           # the face's outside: flush with the transducers' tops
POD_EAR = 9.0                          # an ear each side, full depth, a screw through it
POD_HOLE_R = 8.35                      # the transducers' holes

# ================================================================= the garage and the car (world)
GARAGE_D, GARAGE_W, GARAGE_H = 6000.0, 5800.0, 2500.0
WALL_T = 150.0
BAR_Z = _arg("--bar-height", 1200.0)   # the bar's centre line
POD_Z = _arg("--sensor-height", 450.0) # the sensor's centre: the middle of the bumper
GAP = _arg("--gap", 600.0)             # the front bumper to the wall, parked
OUTLET = (-700.0, 450.0)               # the wall socket the supply plugs into: x, z

# the model's car: the planner's family saloon. s is how far behind the front bumper, h the height.
CAR = {"key": "saloon", "label": "Family saloon", "length": 4700.0, "width": 1830.0, "bumper": (280.0, 580.0),
       "bonnet": (120.0, 780.0), "eye": (2350.0, 1150.0), "header": (1850.0, 1360.0), "eye_x": -370.0}
CAR_PROFILE = [(0, 250), (0, 560), (30, 690), (120, 780), (1150, 950), (1850, 1360), (2050, 1420), (3350, 1410),
               (3900, 1150), (4100, 1060), (4600, 1020), (4700, 900), (4700, 330), (4620, 230), (4300, 200),
               (400, 200), (60, 230)]
BELT = 1000.0
AXLES = (950.0, 3750.0)
WHEEL_R, WHEEL_W = 325.0, 215.0

# ================================================================= the guide (the firmware's numbers)
RANGE_CM = 250.0        # the guide starts this far before the stop
AMBER_CM = 60.0         # amber over the last of it
OK_CM = 5.0             # red, "stop", from this close
OVER_CM = 10.0          # flashing red, "back up", this far past the stop
IDLE_S = 30             # dark after the car has been still this long
MOVE_CM = 4.0           # a change of more than this is movement
SENSOR_MAX_CM = 400.0   # an HC-SR04's own limit; 300 is a safer working figure
SENSOR_DEG = 15.0       # half the beam's width, as HC-SR04 datasheets give it
PINS = {"data": "D0", "trigger": "D8", "echo": "D9", "button": "D10"}


# ================================================================= helpers
def rrect(L, W, r):
    return CrossSection.square((L - 2 * r, W - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def rr(x0, y0, x1, y1, r):
    """A rounded rectangle from (x0, y0) to (x1, y1)."""
    return rrect(x1 - x0, y1 - y0, r).translate(((x0 + x1) / 2, (y0 + y1) / 2))


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG, r1=None):
    return Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, circular_segments=seg).translate((x, y, z0))


def xcyl(r, x0, x1, y, z, seg=32):
    return Manifold.cylinder(x1 - x0, r, circular_segments=seg).rotate((0, 90, 0)).translate((x0, y, z))


def ycyl(r, y0, y1, x, z, seg=32):
    """A cylinder along +Y from y0 to y1."""
    return Manifold.cylinder(y1 - y0, r, circular_segments=seg).rotate((-90, 0, 0)).translate((x, y0, z))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if ms else Manifold()


def compose(ms):
    """Pieces that only touch or overlap a little, for the scene: no boolean, just one mesh."""
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.compose(ms) if ms else Manifold()


def yz_prism(cs, x0, x1):
    """A prism along X from a (y, z) cross-section."""
    return cs.extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))


def rect(y0, z0, y1, z1):
    return CrossSection.square((y1 - y0, z1 - z0)).translate((y0, z0))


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


def countersink(x, y, top, bottom=-1.0):
    """A #6 wood screw's hole with its countersink, from a face at z = top."""
    return cyl(SCREW_D / 2, bottom, top + 1, x, y, 32) + \
        cyl(SCREW_D / 2, top - (CSK_D - SCREW_D) / 2, top + 0.01, x, y, 32, CSK_D / 2)


# ================================================================= the box
def box_body():
    """Print it floor down. The bottom wall takes the jack, the button and the sensor's lead; the channel's socket
    opens through the right-hand wall at the floor (the wall closes it)."""
    m = slab(rr(X0, Y0, X1, Y1, R_OUT), 0, RIM_Z)
    m = m - slab(rr(IX0, IY0, IX1, IY1, R_OUT - WALL), FLOOR, RIM_Z + 1)
    keep = [cyl(STANDOFF_R, FLOOR - 0.01, BOARD_Z0, x, y, 32) for x, y in v2.RODS]
    keep += [cyl(BOSS_R, FLOOR - 0.01, RIM_Z, x, y, 32) + bx(x, y - BOSS_R, FLOOR - 0.01, x + math.copysign(5, x), y + BOSS_R, RIM_Z)
             + bx(x - BOSS_R, y, FLOOR - 0.01, x + BOSS_R, y + math.copysign(5, y), RIM_Z) for x, y in BOSSES]
    w = CH_W / 2 + CH_FIT
    keep.append(box(SOCK_X0 - 2.0, -w - 2.4, FLOOR - 0.01, IX1 + 0.01, w + 2.4, CH_H + CH_FIT + 2.4))   # the socket
    m = m + union(keep)
    cuts = [cyl(INSERT_D / 2, BOARD_Z0 - INSERT_DEPTH, BOARD_Z0 + 1, x, y, 32) for x, y in v2.RODS]
    cuts += [cyl(INSERT_D / 2, RIM_Z - INSERT_DEPTH, RIM_Z + 1, x, y, 32) for x, y in BOSSES]
    cuts += [countersink(x, y, FLOOR) for x, y in WALL_SCREWS]
    cuts.append(ycyl(JACK["hole"] / 2, Y0 - 1, IY0 + 0.5, JACK["x"], JACK["z"], 48))
    cuts.append(ycyl(BUTTON["hole"] / 2, Y0 - 1, IY0 + 0.5, BUTTON["x"], BUTTON["z"], 48))
    cuts.append(ycyl(LEAD_HOLE[2] / 2, Y0 - 1, IY0 + 0.5, LEAD_HOLE[0], LEAD_HOLE[1], 24))
    cuts.append(box(SOCK_X0, -w, -1, X1 + 1, w, CH_H + CH_FIT))                       # the channel's socket
    cuts.append(xcyl(2.4, SOCK_X0 - 3, SOCK_X0 + 0.5, 0, FLOOR + 2.4, 24))            # the strip's lead
    return m - union(cuts)


def lid():
    """Print it face down. A ring plug locates it; four M3 screws hold it."""
    plate = slab(rr(X0, Y0, X1, Y1, R_OUT), RIM_Z, TOP_Z)
    ring = slab(rr(IX0 + 0.4, IY0 + 0.4, IX1 - 0.4, IY1 - 0.4, R_OUT - WALL - 0.4), RIM_Z - LID_PLUG, RIM_Z + 0.01) - \
        slab(rr(IX0 + 2.4, IY0 + 2.4, IX1 - 2.4, IY1 - 2.4, 1.0), RIM_Z - LID_PLUG - 1, RIM_Z + 0.02)
    ring = ring - union([cyl(BOSS_R + 0.5, RIM_Z - 5, RIM_Z + 0.02, x, y, 32) +
                         bx(x, y - BOSS_R - 0.5, RIM_Z - 5, x + math.copysign(6, x), y + BOSS_R + 0.5, RIM_Z + 0.02) +
                         bx(x - BOSS_R - 0.5, y, RIM_Z - 5, x + BOSS_R + 0.5, y + math.copysign(6, y), RIM_Z + 0.02)
                         for x, y in BOSSES])
    holes = [cyl(1.7, RIM_Z - 4, TOP_Z + 1, x, y, 24) for x, y in BOSSES]
    heads = [cyl(3.0, TOP_Z - 1.2, TOP_Z + 1, x, y, 32) for x, y in BOSSES]     # the button heads sit a little in
    return plate + ring - union(holes + heads)


def far_clip():
    """Holds the channel's far end to the wall: a sleeve, open at both ends and at the wall, with two ears."""
    w = CH_W / 2 + CH_FIT
    W = 2 * (w + 2.2)
    m = slab(rr(0, -W / 2, 12, W / 2, 2.0), 0, CH_H + CH_FIT + 2.2) + slab(rr(0, -W / 2 - 8, 12, W / 2 + 8, 4.0), 0, 3.0)
    m = m - box(-1, -w, -1, 13, w, CH_H + CH_FIT)
    return m - union([countersink(6.0, s * (W / 2 + 4), 3.0) for s in (-1, 1)])


def ch_x():
    """The channel's ends, box frame."""
    return SOCK_X0, X1 + CH_L


FAR_CLIP_X = X1 + CH_L - 20.0


def far_clip_holes():
    W = 2 * (CH_W / 2 + CH_FIT + 2.2)
    return [(FAR_CLIP_X + 6.0, s * (W / 2 + 4)) for s in (-1, 1)]


# ================================================================= the bar (box frame: the channel's back at z = 0)
def channel():
    x0, x1 = ch_x()
    w, t = CH_W / 2, CH_T
    cs = rect(-w, 0, w, CH_H) - rect(-w + t, t, w - t, CH_H + 1)
    return yz_prism(cs, x0, x1)


def strip():
    x0 = X1 + 2.0
    return box(x0 - 14.0, -STRIP_W / 2, CH_T, x0 + STRIP_L, STRIP_W / 2, CH_T + STRIP_T)


def pixel_xs():
    return [X1 + 2.0 + PITCH * (i + 0.5) for i in range(PIXELS)]


def leds():
    z = CH_T + STRIP_T
    return union([box(x - LED[0] / 2, -LED[1] / 2, z, x + LED[0] / 2, LED[1] / 2, z + LED[2]) for x in pixel_xs()])


def diffuser():
    _, x1 = ch_x()
    return box(X1 + 0.3, -CH_W / 2 + CH_T + 0.1, CH_H - 1.6, x1 - 0.2, CH_W / 2 - CH_T - 0.1, CH_H - 1.6 + DIFF_T)


def end_cap():
    _, x1 = ch_x()
    return box(x1, -CH_W / 2, 0, x1 + 2.0, CH_W / 2, CH_H)


# ================================================================= inside the box (box frame)
def bd(m):
    """V2's board frame into the box: the same X and Y (J4 up), lifted onto the standoffs."""
    return m.translate((0, 0, DZ))


def board():
    return bd(v2.pcb())


def board_parts():
    return bd(union([v2.tb_in(), v2.power_parts(), v2.logic_parts(), v2.xiao_socket(), v2.tb_led()]))


def board_xiao():
    return bd(v2.xiao_board() + v2.xiao_metal())


def jack():
    """A DC-022B panel jack: its flange and nut on the bottom wall, its body up into the bay."""
    x, z = JACK["x"], JACK["z"]
    body = ycyl(JACK["body_d"] / 2, IY0, IY0 + JACK["body_l"] - 5, x, z, 32)
    lugs = box(x - 3, IY0 + JACK["body_l"] - 5, z - 3, x + 3, IY0 + JACK["body_l"], z + 3)
    nut = ycyl(JACK["nut"] / 2, IY0, IY0 + 2.0, x, z, 6)
    flange = ycyl(JACK["hole"] / 2 + 1.5, Y0 - 2.0, Y0, x, z, 32)
    return union([body, lugs, nut, flange])


def button():
    x, z = BUTTON["x"], BUTTON["z"]
    body = ycyl(BUTTON["body_d"] / 2, IY0, IY0 + BUTTON["body_l"] - 5, x, z, 32)
    lugs = box(x - 4, IY0 + BUTTON["body_l"] - 5, z - 2, x + 4, IY0 + BUTTON["body_l"], z + 2)
    nut = ycyl(BUTTON["nut"] / 2, IY0, IY0 + 2.0, x, z, 6)
    bezel = ycyl(BUTTON["hole"] / 2 + 1.5, Y0 - 1.5, Y0, x, z, 32)
    return union([body, lugs, nut, bezel])


def button_cap():
    return ycyl(BUTTON["cap_d"] / 2, Y0 - 4.5, Y0 - 1.5, BUTTON["x"], BUTTON["z"], 32)


def wires_inside():
    """The supply from the jack to J1's plug, the strip's lead to J2, the sensor's lead and the button's pair to J4."""
    zf = DZ + v2.PCB_Z1                       # the board's front face
    jx, jz = JACK["x"], JACK["z"]
    supply = [(jx, IY0 + JACK["body_l"], jz), (jx - 6, -26.0, 10.0), (6.5, -22.0, BOARD_Z0 - 18.0)]
    strip_lead = [(SOCK_X0 - 2, 0.0, FLOOR + 2.4), (IX1 - 3.5, -6.0, FLOOR + 5.0), (IX1 - 3.5, -6.0, RIM_Z - 5.0),
                  (20.0, -16.0, RIM_Z - 4.0), (-2.5, -21.0, zf + 9.0), (-2.5, -25.0, zf + 6.0)]
    lx, lz, _ = LEAD_HOLE
    sensor = [(lx, Y0, lz), (lx, IY0 + 6, lz), (IX0 + 3.0, IY0 + 6, lz + 2), (IX0 + 3.0, IY1 - 9.0, lz + 4),
              (IX0 + 3.0, IY1 - 5.0, RIM_Z - 6.0), (2.0, IY1 - 6.0, RIM_Z - 5.0)]
    ends = [[(2.0, IY1 - 6.0, RIM_Z - 5.0), (x, y + 1.5, zf + 4.0), (x, y, zf + 0.3)]
            for x, y in (J4["D8"], J4["D9"], J4["3V3"], J4["GND"])]
    bx_, bz = BUTTON["x"], BUTTON["z"]
    but = [(bx_, IY0 + BUTTON["body_l"], bz), (IX0 + 6.0, IY0 + 22, bz + 3), (IX0 + 6.0, IY1 - 8.0, bz + 5),
           (IX0 + 7.0, IY1 - 4.0, RIM_Z - 7.0), (8.9, IY1 - 7.0, RIM_Z - 6.0), (J4["D10"][0], J4["D10"][1] + 1.5, zf + 4.0),
           (J4["D10"][0], J4["D10"][1], zf + 0.3)]
    return compose([path(supply, 1.3), path(strip_lead, 1.2), path(sensor, 2.2)] + [path(e, 0.5) for e in ends] +
                   [path(but, 0.8)])


def lid_screws():
    return union([cyl(2.75, TOP_Z - 1.2, TOP_Z + 0.45, x, y, 24) + cyl(1.5, RIM_Z - 5.5, TOP_Z, x, y, 16) for x, y in BOSSES])


def board_screws():
    z = BOARD_Z0 + v2.PCB_T
    return union([cyl(2.75, z, z + 1.65, x, y, 24) for x, y in v2.RODS])


def inserts():
    pts = [(x, y, BOARD_Z0) for x, y in v2.RODS] + [(x, y, RIM_Z) for x, y in BOSSES]
    return union([cyl(INSERT_D / 2 + 0.3, z - 5.7, z, x, y, 24) - cyl(1.5, z - 6, z + 1, x, y, 16) for x, y, z in pts])


# ================================================================= the sensor pod (pod frame)
def pod_ears():
    return [(s * (POD_IX + POD_WALL + POD_EAR / 2), (POD_IY0 + POD_IY1) / 2) for s in (-1, 1)]


def pod():
    """Print it face down. The sensor's board goes in from the back, its transducers through the face, and sits on
    four posts; the ears are full depth so the face prints flat on the bed. The lead leaves through a notch in the
    top wall, at the wall."""
    ox, oy0, oy1 = POD_IX + POD_WALL, POD_IY0 - POD_WALL, POD_IY1 + POD_WALL
    m = slab(rr(-ox, oy0, ox, oy1, 4.0), 0, POD_Z1)
    m = m + slab(rr(-ox - POD_EAR, oy0 + 6, ox + POD_EAR, oy1 - 6, 4.0), 0, POD_Z1)
    m = m - slab(rr(-POD_IX, POD_IY0, POD_IX, POD_IY1, 2.0), -1, POD_Z1 - POD_FACE)
    m = m - union([cyl(POD_HOLE_R, POD_Z1 - POD_FACE - 1, POD_Z1 + 1, s * SR_CAN_X, 0, 64) for s in (-1, 1)])
    m = m - box(-4.0, POD_IY1 - 0.5, -1, 4.0, oy1 + 1, 5.0)                       # the lead's notch
    for x, y in pod_ears():                                                    # screws from the front, heads at z = 4
        m = m - cyl(SCREW_D / 2, -1, POD_Z1 + 1, x, y, 32) - cyl(CSK_D / 2 + 0.2, 4.0, POD_Z1 + 1, x, y, 32)
    posts = [cyl(1.8, SR_FRONT, POD_Z1 - POD_FACE + 0.01, sx * 20.0, sy * 7.5, 24) for sx in (-1, 1) for sy in (-1, 1)]
    return m + union(posts)


def sensor():
    """An HC-SR04-type board: the two transducers on its front, its chips behind, the pins down from its bottom edge."""
    w, h, t = SR
    pcb = box(-w / 2, -h / 2, SR_Z0, w / 2, h / 2, SR_FRONT)
    cans = union([cyl(SR_CAN_R, SR_FRONT, SR_FRONT + SR_CAN_H, s * SR_CAN_X, 0, 48) for s in (-1, 1)])
    xtal = box(-5.5, 4.5, SR_FRONT, 5.5, 8.5, SR_FRONT + 3.5)
    chips = union([box(-12, -6, SR_Z0 - 1.6, -3, 0, SR_Z0), box(3, -6, SR_Z0 - 1.6, 12, 0, SR_Z0)])
    return pcb + xtal + chips, cans


def sensor_pins():
    w, h, t = SR
    hdr = box(-5.1, -h / 2 - 2.5, SR_Z0, 5.1, -h / 2, SR_FRONT + 2.5)
    pins = union([box(x - 0.32, -h / 2 - 8.0, SR_Z0 + 2.9, x + 0.32, -h / 2 - 2.5, SR_Z0 + 3.54)
                  for x in (-3.81, -1.27, 1.27, 3.81)])
    return hdr + pins


def pod_wires():
    """The four wires from the pins, round behind the board and out through the notch."""
    out = []
    for k, x in enumerate((-3.81, -1.27, 1.27, 3.81)):
        out.append(path([(x, -SR[1] / 2 - 7.0, SR_Z0 + 3.2), (x, -SR[1] / 2 - 9.0, SR_Z0 + 2.0), (x * 0.6, -SR[1] / 2 - 9.0, 2.0),
                         (x * 0.5, 0.0, 2.0), (x * 0.4, POD_IY1 + 1.0, 2.2)], 0.55))
    return compose(out)


def pod_screws():
    return union([cyl(CSK_D / 2 - 0.2, 4.0 - 0.01, 6.0, x, y, 24) for x, y in pod_ears()])


# ================================================================= the world
BOX_WX = -(X1 + CH_L / 2)     # the box frame's origin, so the bar's middle is on the car's centre line


def to_world(m, z0=None):
    """A box-frame part onto the wall: its floor on the wall, +Z out into the garage, Y up."""
    return m.rotate((90, 0, 0)).translate((BOX_WX, 0, BAR_Z if z0 is None else z0))


def box_pt(p):
    x, y, z = p
    return (BOX_WX + x, -z, BAR_Z + y)


def pod_to_world(m):
    return m.rotate((90, 0, 0)).translate((0, 0, POD_Z))


def pod_pt(p):
    x, y, z = p
    return (x, -z, POD_Z + y)


def garage():
    hw = GARAGE_W / 2
    return compose([box(-hw, -GARAGE_D, -20, hw, 0, 0),                                  # the floor
                    box(-hw - WALL_T, -GARAGE_D, 0, -hw, WALL_T, GARAGE_H)])              # the left-hand wall


def front_wall():
    hw = GARAGE_W / 2
    return box(-hw, 0, 0, hw, WALL_T, GARAGE_H)


def shelves():
    """A steel shelving unit against the left-hand wall, with boxes on it."""
    hw = GARAGE_W / 2
    x0, x1, y0, y1 = -hw + 20, -hw + 470, -2400, -600
    out = [rod((x, y, 0), (x, y, 1800), 18, 4) for x in (x0 + 20, x1 - 20) for y in (y0 + 20, y1 - 20)]
    out += [box(x0, y0, z, x1, y1, z + 25) for z in (150, 600, 1050, 1500)]
    return compose(out)


def storage():
    hw = GARAGE_W / 2
    out = [box(-hw + 40, -2300, 175, -hw + 440, -1800, 480), box(-hw + 60, -1700, 175, -hw + 420, -1250, 380),
           box(-hw + 40, -2250, 625, -hw + 430, -1500, 930), box(-hw + 50, -1300, 1075, -hw + 440, -700, 1300),
           box(1500, -900, 0, 2050, -350, 620), box(2150, -900, 0, 2600, -400, 480)]
    return compose(out)


def outlet():
    x, z = OUTLET
    return box(x - 40, -12, z - 60, x + 40, 0, z + 60)


def supply():
    """A plug-in 12 V supply in the socket."""
    x, z = OUTLET
    return box(x - 32, -62, z - 40, x + 32, -12, z + 30)


def supply_lead():
    x, z = OUTLET
    jx, jy, jz = box_pt((JACK["x"], Y0 - 4.0, JACK["z"]))
    return path([(x, -50, z - 40), (x, -40, z - 80), (x + 40, -6, z - 70), (jx, -6, z - 70), (jx, -6, jz - 60),
                 (jx, jy, jz - 20), (jx, jy, jz)], 2.0)


def sensor_lead():
    """From the pod's notch up the wall in clips, and along under the box to its lead hole."""
    top = pod_pt((0, POD_IY1 + POD_WALL, 2.5))
    hx, hy, hz = box_pt((LEAD_HOLE[0], Y0, LEAD_HOLE[1]))
    y = -3.0
    return path([top, (0, y, top[2] + 30), (0, y, hz - 160), (hx, y, hz - 160), (hx, y, hz - 30), (hx, hy, hz - 20),
                 (hx, hy, hz)], 2.2)


def clips():
    """Adhesive cable clips on the wall, along the sensor's lead."""
    hx = box_pt((LEAD_HOLE[0], 0, 0))[0]
    pts = [(0, z) for z in np.linspace(POD_Z + 120, BAR_Z - 220, 3)] + [(x, BAR_Z - 160) for x in np.linspace(-120, hx + 60, 3)]
    return union([box(x - 8, -7, z - 6, x + 8, 0, z + 6) for x, z in pts])


# ----------------------------------------------------------------- the car (car frame, then into the world, parked)
def car_frame(m):
    """The car frame (s behind the bumper along +Y) into the world, parked: the bumper GAP from the wall."""
    return m.mirror((0, 1, 0)).translate((0, -GAP, 0))


def prof(cs_pts, x0, x1):
    return yz_prism(poly(cs_pts), x0, x1)


def car_body():
    hw = CAR["width"] / 2
    lower = yz_prism(poly(CAR_PROFILE) ^ rect(-10, 0, 5000, BELT), -hw, hw)
    lower = lower ^ slab(rr(-hw, -1, hw, CAR["length"] + 1, 330), -1, 3000)      # rounded corners, seen from above
    arches = union([xcyl(WHEEL_R + 45, -hw - 1, hw + 1, s, WHEEL_R, 64) for s in AXLES])
    lower = lower - arches
    upper_pts = poly(CAR_PROFILE) ^ rect(-10, BELT, 5000, 2000)
    top = yz_prism(upper_pts ^ (rect(0, 1370, 5000, 2000) + rect(3880, 0, 5000, 2000)), -hw + 135, hw - 135)
    pillars = [rod((s * (hw - 140), 1160, BELT - 20), (s * (hw - 140), 1860, 1370), 32, 12) for s in (-1, 1)]
    pillars += [box(s * (hw - 150) - 30, 2580, BELT - 20, s * (hw - 150) + 30, 2680, 1400) for s in (-1, 1)]
    mirrors = [box(min(s * (hw - 60), s * (hw + 140)), 1450, 980, max(s * (hw - 60), s * (hw + 140)), 1590, 1090) for s in (-1, 1)]
    return car_frame(union([lower, top] + pillars + mirrors))


def car_glass():
    hw = CAR["width"] / 2
    g = poly(CAR_PROFILE) ^ rect(1140, BELT - 5, 3890, 1372)
    return car_frame(yz_prism(g, -hw + 140, hw - 140))


def car_wheels():
    hw = CAR["width"] / 2
    out = []
    for s in AXLES:
        for sx in (-1, 1):
            x0 = sx * (hw - 20) - (WHEEL_W if sx > 0 else 0)
            out.append(xcyl(WHEEL_R, x0, x0 + WHEEL_W, s, WHEEL_R, 48))
    return car_frame(union(out))


def car_rims():
    hw = CAR["width"] / 2
    return car_frame(union([xcyl(190, sx * (hw - 20) - 6, sx * (hw - 20) + 6, s, WHEEL_R, 32)
                            for s in AXLES for sx in (-1, 1)]))


def car_lamps():
    hw = CAR["width"] / 2
    return car_frame(union([bx(s * 540, 25, 640, s * (hw - 260), 150, 730) for s in (-1, 1)]))


def car_rear_lamps():
    hw = CAR["width"] / 2
    return car_frame(union([bx(s * 480, CAR["length"] - 70, 860, s * (hw - 230), CAR["length"] + 3, 960) for s in (-1, 1)]))


def car_plate():
    return car_frame(bx(-260, -6, 380, 260, 30, 490))


def car_trim():
    """The grille, the bumpers' lower lips and the tyres' black sills."""
    hw = CAR["width"] / 2
    grille = bx(-420, -2, 560, 420, 60, 650)
    lip = bx(-hw + 250, -4, 220, hw - 250, 80, 290)
    sills = [bx(s * (hw - 30), AXLES[0] + 380, 200, s * (hw + 4), AXLES[1] - 380, 300) for s in (-1, 1)]
    return car_frame(union([grille, lip] + sills))


def car_pt(s, h, x=0.0):
    return (x, -GAP - s, h)


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, slide=False):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["slide"] = slide
    return p


def W(fn):
    return lambda: to_world(fn())


def P(fn):
    return lambda: pod_to_world(fn())


def build_parts():
    pl = plan()
    out = [
        part("garage", "Garage", garage, "floor", (0, 0, 0), "context", "Floor and walls."),
        part("front", "Front wall", front_wall, "wall", (0, 0, 0), "context", "The wall the car pulls up to."),
        part("shelves", "Shelving", shelves, "steel_dark", (0, 0, 0), "context", "Shelving."),
        part("storage", "Boxes", storage, "storage", (0, 0, 0), "context", "Boxes."),
        part("outlet", "Wall socket", outlet, "printed_white", (0, 0, 0), "context", "A wall socket."),
        part("car_body", "Car", car_body, "paint", (0, 0, 0), "context", "A family saloon.", slide=True),
        part("car_glass", "Car glass", car_glass, "glass", (0, 0, 0), "context", "Glass.", slide=True),
        part("car_wheels", "Tyres", car_wheels, "tyre", (0, 0, 0), "context", "Tyres.", slide=True),
        part("car_rims", "Wheels", car_rims, "alu", (0, 0, 0), "context", "Wheels.", slide=True),
        part("car_trim", "Trim", car_trim, "tyre", (0, 0, 0), "context", "Trim.", slide=True),
        part("car_lamps", "Headlamps", car_lamps, "lamp", (0, 0, 0), "context", "Headlamps.", slide=True),
        part("car_rear", "Rear lamps", car_rear_lamps, "rear_lamp", (0, 0, 0), "context", "Rear lamps.", slide=True),
        part("car_plate", "Number plate", car_plate, "plate", (0, 0, 0), "context", "Number plate.", slide=True),

        part("box", "Box", W(box_body), "printed_white", (0, 0, 0), "printed",
             "On the wall at the bar's left end: two screws through its floor. The V2 board on four standoffs; the "
             "jack, the button and the sensor's lead through the bottom wall; the channel in a socket in the "
             "right-hand wall. Print floor down; eight heat-set inserts.", "box"),
        part("lid", "Lid", W(lid), "printed_white", (0, -70, 0), "printed",
             "Faces the room. A ring plug locates it; four M3 × 8 screws into the corner bosses. Print face down.",
             "lid"),
        part("far_clip", "Far clip", W(lambda: far_clip().translate((FAR_CLIP_X, 0, 0))), "printed_white",
             (0, -12, 0), "printed", "A sleeve the channel's far end slides through, screwed to the wall by two ears.",
             "far_clip"),
        part("pod", "Sensor pod", P(pod), "printed_white", (0, -60, 0), "printed",
             "At bumper height on the car's centre line. The sensor goes in from the back, its transducers through "
             "the face; two screws through the ears into the wall. Print face down.", "pod"),
        part("lid_screws", "M3 × 8 screws", W(lid_screws), "steel", (0, -70, 0), "bought", "Stainless, button head.",
             "lid"),
        part("inserts", "M3 heat-set inserts", W(inserts), "brass", (0, 0, 0), "bought",
             "Four in the standoffs, four in the corner bosses.", "box"),
        part("board_screws", "M3 × 6 screws", W(board_screws), "steel", (0, -35, 0), "bought",
             "The board onto its standoffs.", "board"),
        part("board", "V2 control board", W(board), "pcb_green", (0, -35, 0), "made",
             "hardware/board-v2 in its rings build: the 2 A TSR 2-2450N, JP1 linked 2-3 for 5 V, C3, R1 and D7. J2 "
             "feeds the strip; the sensor and the button are soldered into J4.", "board"),
        part("board_parts", "Board parts", W(board_parts), "parts_dark", (0, -35, 0), "bought",
             "J1 and its plug for 12 V in, the bridge, F1, U1, the 74HCT125, J2 and the rest of the rings build.",
             "board"),
        part("xiao", "XIAO ESP32-C6", W(board_xiao), "pcb_black", (0, -35, 0), "bought",
             "On its socket. Reads the sensor, runs the guide, and talks to Home Assistant over Thread.", "board"),
        part("jack", "DC jack", W(jack), "nylon", (0, 0, 0), "bought",
             "5.5 × 2.1 mm panel jack in the bottom wall, for a 12 V plug-in supply. Its leads go to J1's plug.", "box"),
        part("button", "Button", W(lambda: button() + button_cap()), "nylon", (0, 0, 0), "bought",
             "12 mm momentary push button in the bottom wall, to D10 and GND on J4. Hold it 2 s with the car parked "
             "where you want it, and that becomes the stop.", "box"),
        part("wires", "Wires inside", W(wires_inside), "cable", (0, -35, 0), "bought",
             "The jack to J1's plug, the strip's lead to J2, the sensor's lead and the button's pair into J4.",
             "board"),
        part("wood_screws", "Wood screws", lambda: to_world(wood_screws_box()) + pod_to_world(pod_screws()), "steel",
             (0, 0, 0), "bought", "#6 × 1 in (3.5 × 25 mm) countersunk, in wall plugs: two in the box, two in the far "
             "clip, two in the pod.", "box"),
        part("channel", "Aluminium channel", W(channel), "alu", (0, 0, 0), "bought",
             f"{CH_L:.0f} mm of 17 × 7 mm U channel out of the box, {SOCKET:.0f} mm more in its socket.", "bar"),
        part("strip", "WS2812B strip", W(strip), "pcb_white", (0, 0, 0), "bought",
             f"{PIXELS} pixels of 5 V WS2812B at {PER_M}/m, {STRIP_L:.0f} mm, stuck to the channel's floor.", "bar"),
        part("leds", "Pixels", W(leds), "led", (0, 0, 0), "bought", "The strip's 5050 LEDs.", "bar", glow=2.0),
        part("diffuser", "Diffuser", W(diffuser), "diffuser", (0, -25, 0), "bought",
             "The channel's opal cover: each pixel becomes a soft patch instead of a dot.", "bar"),
        part("end_cap", "End cap", W(end_cap), "nylon", (0, 0, 0), "bought", "The channel's end cap.", "bar"),
        part("sensor", "Ultrasonic sensor", P(lambda: sensor()[0] + sensor_pins()), "pcb_blue", (0, -40, 0), "bought",
             "HC-SR04 pattern, one that runs at 3.3 V (RCWL-1601 or HC-SR04P), so its echo is safe for the XIAO. "
             f"Trigger on {PINS['trigger']}, echo on {PINS['echo']}.", "sensor"),
        part("sensor_cans", "Transducers", P(lambda: sensor()[1]), "can", (0, -40, 0), "bought",
             "One sends a 40 kHz click; the other hears it come back off the bumper.", "sensor"),
        part("pod_wires", "Pod wiring", P(pod_wires), "cable", (0, -40, 0), "bought",
             "The pins to the 4-core lead, behind the board.", "sensor"),
        part("sensor_lead", "Sensor lead", sensor_lead, "cable_white", (0, 0, 0), "bought",
             f"4-core alarm cable, about {lead_length():.1f} m, up the wall in clips to the box.", "sensor"),
        part("clips", "Cable clips", clips, "printed_white", (0, 0, 0), "bought", "Adhesive cable clips.", "sensor"),
        part("supply", "12 V supply", supply, "supply", (0, 0, 0), "bought",
             "A 12 V 1 A plug-in supply with a 5.5 × 2.1 mm plug.", "power"),
        part("supply_lead", "Supply lead", supply_lead, "cable", (0, 0, 0), "bought", "The supply's own lead.", "power"),
    ]
    return out


def wood_screws_box():
    pts = [(x, y, FLOOR) for x, y in WALL_SCREWS]
    pts += [(x, y, 3.0) for x, y in far_clip_holes()]
    return union([cyl(SCREW_D / 2 - 0.2, z - 1.8, z, x, y, 24, CSK_D / 2 - 0.2) for x, y, z in pts])


def lead_length():
    """The sensor's lead, in metres, rounded up to the next half metre with a little spare."""
    hx = box_pt((LEAD_HOLE[0], 0, 0))[0]
    run = (BAR_Z - 160 - POD_Z) + abs(hx) + 160 + 150     # up, along, into the box, and its ends
    return math.ceil((run / 1000 + 0.3) * 2) / 2


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= the plan (the planner's sums, in Python)
CARS = [
    {"key": "hatch", "label": "Small hatchback", "length": 4050, "bumper": [300, 600], "bonnet": [100, 760],
     "eye": [1950, 1150], "header": [1450, 1330]},
    {"key": "saloon", "label": "Family saloon or estate", "length": 4700, "bumper": [280, 580], "bonnet": [120, 780],
     "eye": [2350, 1150], "header": [1850, 1360]},
    {"key": "suv", "label": "SUV or minivan", "length": 4800, "bumper": [400, 750], "bonnet": [130, 1050],
     "eye": [2250, 1480], "header": [1750, 1680]},
    {"key": "pickup", "label": "Full-size pickup", "length": 5900, "bumper": [450, 800], "bonnet": [150, 1250],
     "eye": [2500, 1650], "header": [2000, 1850]},
]
DOOR_MIN = 300.0        # clear behind the car for the garage door
POD_DEPTH = POD_Z1      # the sensor's face, out from the wall


def sight(car, gap):
    """The band of the wall the driver sees at the stop: over the bonnet's front edge and under the windscreen's top.
    The car nearer the wall is the worst case for both, so the stop is the one to check."""
    es, eh = car["eye"]
    bs, bh = car["bonnet"]
    hs, hh = car["header"]
    lo = eh + (bh - eh) * (gap + es) / (es - bs)
    hi = eh + (hh - eh) * (gap + es) / (es - hs)
    return lo, hi


def suggest_bar(car, gap):
    lo, hi = sight(car, gap)
    z = min(max(car["eye"][1], lo + 150), hi - 150)
    return round(z / 50) * 50


def plan(car=None, gap=GAP, bar_z=BAR_Z, pod_z=POD_Z, garage_d=GARAGE_D, rng=RANGE_CM):
    car = car or CARS[1]
    lo, hi = sight(car, gap)
    stop = (gap - POD_DEPTH) / 10
    behind = garage_d - gap - car["length"]
    watts_ch = PIXELS * PX_MA / 1000 * 5.0
    return {"lo": lo, "hi": hi, "bar_ok": lo + 50 <= bar_z <= hi - 50, "suggest": suggest_bar(car, gap),
            "stop_cm": stop, "start_cm": stop + rng, "behind": behind,
            "pod_ok": car["bumper"][0] + 40 <= pod_z <= car["bumper"][1] - 40,
            "channel_watts": watts_ch, "max_watts": min(MAX_W, 3 * watts_ch),
            "guide_watts": watts_ch * 2 * BRIGHT ** 2.8}


def guide_frame(d_cm, stop_cm=None, rng=RANGE_CM, amber=AMBER_CM, ok=OK_CM, over=OVER_CM, n=PIXELS, flash_on=True):
    """What the bar shows with the bumper d_cm from the sensor, moving: (colour name, lit pixels from each end).
    The firmware (firmware/packages/parking.yaml), the viewer and the planner all draw it this way."""
    stop = (GAP - POD_DEPTH) / 10 if stop_cm is None else stop_cm
    if d_cm > SENSOR_MAX_CM or d_cm > stop + rng:    # past the sensor's reach it reads nothing
        return "off", 0
    f = min(1.0, max(0.0, (d_cm - stop) / rng))
    half = (n + 1) // 2
    lit = max(1, math.ceil(half * (1 - f)))
    if d_cm < stop - over:
        return ("red" if flash_on else "off"), half
    if d_cm <= stop + ok:
        return "red", half
    if d_cm <= stop + amber:
        return "amber", lit
    return "green", lit


PARTS = build_parts()


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    b = box_body()
    sensor_board, cans = sensor()
    inside = {"board": board(), "board's parts": board_parts(), "XIAO": board_xiao(), "jack": jack(),
              "button": button(), "channel": channel(), "board screws": board_screws()}
    for k, m in inside.items():
        v = vol(b ^ m)
        if v > 0.5:
            bad.append(f"box: the {k} runs into it ({v:.1f} mm³)")
    li = lid()
    for k, m in inside.items():
        v = vol(li ^ m)
        if v > 0.05:
            bad.append(f"lid: the {k} runs into it ({v:.2f} mm³)")
    if vol(li ^ b) > 0.5:
        bad.append(f"lid: overlaps the box ({vol(li ^ b):.1f} mm³)")
    for k, m in (("jack", jack()), ("button", button())):
        for k2, m2 in (("board", board()), ("board's parts", board_parts())):
            if vol(m ^ m2) > 0.05:
                bad.append(f"the {k} runs into the {k2}")
    top = max(board_xiao().bounding_box()[5], board_parts().bounding_box()[5])
    plug = board_parts().bounding_box()[2]
    print(f"  box: {X1 - X0:.1f} × {Y1 - Y0:.1f} × {TOP_Z:.1f} mm with the lid; {RIM_Z - top:.1f} mm over the tallest "
          f"part; J1's plug {plug - FLOOR:.1f} mm off the floor", file=sys.stderr)
    # the pod
    p = pod()
    for k, m in (("sensor's board", sensor_board), ("transducers", cans), ("pins", sensor_pins())):
        v = vol(p ^ m)
        if v > 0.05:
            bad.append(f"pod: the {k} run into it ({v:.2f} mm³)")
    # the bar
    if vol(channel() ^ far_clip().translate((FAR_CLIP_X, 0, 0))) > 0.01:
        bad.append("far clip: the channel doesn't fit its sleeve")
    # the bed
    for name, m in (("box", box_body()), ("lid", lid_print()), ("far clip", far_clip()), ("pod", pod_print())):
        bb = m.bounding_box()
        if max(bb[3] - bb[0], bb[4] - bb[1]) > 250:
            bad.append(f"{name}: too big for the P2S bed")
    # the garage
    pl = plan()
    if not pl["bar_ok"]:
        bad.append(f"the bar at {BAR_Z:.0f} mm is outside what the driver sees at the stop "
                   f"({pl['lo']:.0f} to {pl['hi']:.0f} mm): try {pl['suggest']} mm")
    if not pl["pod_ok"]:
        bad.append(f"the sensor at {POD_Z:.0f} mm misses the bumper ({CARS[1]['bumper'][0]} to {CARS[1]['bumper'][1]} mm)")
    if pl["start_cm"] > SENSOR_MAX_CM:
        bad.append(f"the guide starts {pl['start_cm']:.0f} cm out, past the sensor's {SENSOR_MAX_CM:.0f} cm")
    if pl["behind"] < DOOR_MIN:
        bad.append(f"only {pl['behind']:.0f} mm behind the car for the garage door")
    if abs(BOX_WX) + X1 - X0 > GARAGE_W / 2:
        bad.append("the bar is wider than the wall")
    car_front = car_body().bounding_box()[4]
    if car_front > -POD_DEPTH - 1:
        bad.append("the parked car runs into the sensor pod")
    print(f"  bar: {PIXELS} pixels, {STRIP_L:.0f} mm, at {BAR_Z:.0f} mm; the driver sees {pl['lo']:.0f} to "
          f"{pl['hi']:.0f} mm of the wall at the stop", file=sys.stderr)
    print(f"  guide: stop {pl['stop_cm']:.0f} cm from the sensor, starts at {pl['start_cm']:.0f} cm; "
          f"{pl['behind']:.0f} mm behind the car; strip {pl['channel_watts']:.1f} W a colour at full, capped at "
          f"{pl['max_watts']:.1f} W", file=sys.stderr)
    return bad


# ================================================================= specs, viewer
PETG_DENSITY = 1.27
LINKS = {"planner": "parking_planner.html", "guide": "parking_build_guide.html", "viewer": "parking_guide_viewer.html"}


def grams(m):
    return m.volume() / 1000 * PETG_DENSITY


def printed():
    return {"box": box_body, "lid": lid, "far_clip": far_clip, "pod": pod}


def specs():
    pl = plan()
    return [
        ("Bar", f"{PIXELS} WS2812B pixels, {STRIP_L:.0f} mm, in aluminium channel with an opal diffuser · at "
                f"{BAR_Z:.0f} mm, eye height"),
        ("Sensor", f"Ultrasonic, HC-SR04 pattern at 3.3 V · at {POD_Z:.0f} mm, bumper height · reads to about 4 m"),
        ("The guide", f"Starts {RANGE_CM / 100:g} m out · green, amber for the last {AMBER_CM:.0f} cm, red at the "
                      f"stop, flashing red {OVER_CM:.0f} cm past it · dark after {IDLE_S} s still"),
        ("Setting it", "Park where you want it and hold the button 2 s, or set the stop in Home Assistant"),
        ("Control", "V2 board, rings build · XIAO ESP32-C6 · ESPHome over Thread, a full Thread device"),
        ("Power", f"12 V plug-in supply · the strip capped at {pl['max_watts']:.1f} W · about "
                  f"{pl['guide_watts'] + 0.5:.1f} W while guiding, under 1 W dark"),
        ("Size", f"Box {X1 - X0:.0f} × {Y1 - Y0:.0f} × {TOP_Z:.0f} mm · {X1 - X0 + CH_L + 2:.0f} mm long in all · pod "
                 f"{2 * (POD_IX + POD_WALL + POD_EAR):.0f} × {POD_IY1 - POD_IY0 + 2 * POD_WALL:.0f} mm"),
        ("Print", f"≈{sum(grams(f()) for f in printed().values()):.0f} g PETG solid · no supports"),
    ]


def write_viewer(parts, path):
    pl = plan()
    xs = pixel_xs()
    z = CH_T + STRIP_T + LED[2] / 2
    model = {
        "pixels": [box_pt((x, 0, z)) for x in xs], "pitch": PITCH, "led": LED[0],
        "bar": {"c": box_pt(((xs[0] + xs[-1]) / 2, 0, CH_H)), "w": STRIP_L, "h": CH_W},
        "guide": {"stop": round(pl["stop_cm"], 1), "range": RANGE_CM, "amber": AMBER_CM, "ok": OK_CM, "over": OVER_CM,
                  "idle": IDLE_S, "move": MOVE_CM, "bright": BRIGHT, "pod_depth": POD_DEPTH, "gap": GAP,
                  "max_cm": SENSOR_MAX_CM},
        "eye": car_pt(CAR["eye"][0], CAR["eye"][1], CAR["eye_x"]),
        "views": {"garage": [[4300, -10400, 3900], [-300, -1900, 700]],
                  "driver": [list(car_pt(CAR["eye"][0], CAR["eye"][1], CAR["eye_x"])), [0, 0, BAR_Z]],
                  "bar": [[330, -820, BAR_Z + 90], [-130, 0, BAR_Z - 10]],
                  "inside": [[BOX_WX + 30, -330, BAR_Z + 40], [BOX_WX, 0, BAR_Z]],
                  "sensor": [[190, -360, POD_Z + 150], [0, 0, POD_Z + 10]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(grams(printed()[key]()), 1) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "slide")}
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
COLORS = {"printed_white": "#ebe8e1", "alu": "#c9ced3", "pcb_white": "#f2f2ef", "led": "#f4f1e8", "diffuser": "#f4f4f2",
          "nylon": "#2a2a2a", "cable": "#26282a", "cable_white": "#e6e6e2", "steel": "#9aa0a6", "brass": "#c9a24a",
          "pcb_green": "#2f6b45", "pcb_black": "#1d1f1e", "pcb_blue": "#2c5d9b", "parts_dark": "#3a3d40",
          "can": "#c4c7cb", "supply": "#1f2022", "wall": "#e6e3dc", "floor": "#b9b6ae", "steel_dark": "#6c7177",
          "storage": "#c8b38e", "paint": "#5b6f86", "glass": "#1d2833", "tyre": "#1b1b1c", "lamp": "#e9eef2",
          "rear_lamp": "#8e1d1d", "plate": "#f3f1e7"}
LIT = {"red": "#ff3b2f", "amber": "#ffab1f", "green": "#38e06a"}


def render_previews(parts):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    def shot(name, items, cam, size=(1400, 1050), bg="#f1ede6", angle=None):
        pl = pv.Plotter(window_size=size)
        pl.set_background(bg)
        for m, mat, op in items:
            if m.is_empty():
                continue
            color = LIT[mat[4:]] if mat.startswith("lit_") else COLORS[mat]
            if mat.startswith("lit_"):
                pl.add_mesh(to_pv(m), color=color, opacity=op, lighting=False)
            else:
                pl.add_mesh(to_pv(m), color=color, opacity=op, smooth_shading=True, split_sharp_edges=True, specular=0.25)
        pl.camera_position = cam
        if angle:
            pl.camera.view_angle = angle
        pl.screenshot(os.path.join(OUT, f"preview_{name}.png"))
        pl.close()
        print(f"  wrote out/preview_{name}.png", file=sys.stderr)

    def lit_bar(colour, lit, back=0.0):
        """The pixels as the guide shows them, lit ones in colour; and the car moved back by `back` mm."""
        z = CH_T + STRIP_T
        n = PIXELS
        on, off = [], []
        for i, x in enumerate(pixel_xs()):
            k = min(i, n - 1 - i)
            m = box(x - PITCH / 2 + 0.6, -STRIP_W / 2 + 0.5, z, x + PITCH / 2 - 0.6, STRIP_W / 2 - 0.5, CH_H - 1.6)
            (on if k < lit and colour != "off" else off).append(m)
        out = [(to_world(union(off)), "led", 1)] if off else []
        return out + ([(to_world(union(on)), f"lit_{colour}", 1)] if on else [])

    def scene(back=0.0, skip=()):
        out = []
        for p in PARTS:
            if p["key"] in skip or p["key"] in ("leds", "diffuser"):
                continue
            m = parts[p["key"]]
            if p["slide"] and back:
                m = m.translate((0, -back, 0))
            out.append((m, p["mat"], 0.45 if p["mat"] == "glass" else 1))
        out.append((parts["diffuser"], "diffuser", 0.2))
        return out

    stop = plan()["stop_cm"]
    c, n = guide_frame(stop)
    shot("garage", scene() + lit_bar(c, n), [(3300, -8200, 3200), (-250, -1900, 800), (0, 0, 1)], size=(1400, 950))
    back = 1200.0
    c2, n2 = guide_frame(stop + back / 10)
    shot("coming_in", scene(back) + lit_bar(c2, n2),
         [(2900, -5600, 1900), (-250, -500, 900), (0, 0, 1)], size=(1400, 950))
    ex, ey, ez = car_pt(CAR["eye"][0], CAR["eye"][1], CAR["eye_x"])
    shot("driver", scene() + lit_bar(c, n), [(ex, ey, ez), (0, 0, BAR_Z - 250), (0, 0, 1)], size=(1400, 850), angle=62)
    c3, n3 = guide_frame(stop + 35)
    near = [(parts[k], m, 1) for k, m in (("front", "wall"), ("box", "printed_white"), ("lid", "printed_white"),
                                          ("channel", "alu"), ("end_cap", "nylon"), ("far_clip", "printed_white"),
                                          ("lid_screws", "steel"), ("wood_screws", "steel"), ("button", "nylon"),
                                          ("jack", "nylon"), ("sensor_lead", "cable_white"), ("supply_lead", "cable"))]
    near += lit_bar(c3, n3) + [(parts["diffuser"], "diffuser", 0.35)]
    shot("bar", near, [(260, -1050, 1330), (-150, 0, BAR_Z - 30), (0, 0, 1)], size=(1500, 700))
    inside = [(box_body(), "printed_white", 1), (board(), "pcb_green", 1), (board_parts(), "parts_dark", 1),
              (board_xiao(), "pcb_black", 1), (jack(), "nylon", 1), (button() + button_cap(), "nylon", 1),
              (wires_inside(), "cable", 1), (inserts(), "brass", 1), (board_screws(), "steel", 1),
              (channel() ^ box(-100, -30, -1, X1 + 70, 30, 30), "alu", 1),
              (strip() ^ box(-100, -30, -1, X1 + 70, 30, 30), "pcb_white", 1)]
    shot("inside", inside, [(30, -95, 230), (5, -2, 15), (0, 1, 0)], size=(1200, 1000))
    shot("bottom", inside, [(40, -190, -40), (5, -30, 15), (0, 0, 1)], size=(1200, 800))
    shot("closed", [(box_body(), "printed_white", 1), (lid(), "printed_white", 1), (lid_screws(), "steel", 1),
                    (button_cap() + button(), "nylon", 1), (jack(), "nylon", 1),
                    (channel() ^ box(0, -30, -1, X1 + 90, 30, 30), "alu", 1),
                    (diffuser() ^ box(0, -30, -1, X1 + 90, 30, 30), "diffuser", 0.7)],
         [(150, -170, 210), (20, -5, 10), (0, 0, 1)], size=(1300, 900))
    sb, cans = sensor()
    shot("pod", [(pod(), "printed_white", 1), (sb + sensor_pins(), "pcb_blue", 1), (cans, "can", 1),
                 (pod_wires(), "cable", 1)], [(70, -90, -60), (0, -3, 8), (0, 1, 0)], size=(1100, 900))
    shot("pod_front", [(parts["front"], "wall", 1), (parts["pod"], "printed_white", 1), (parts["sensor_cans"], "can", 1),
                       (parts["sensor_lead"], "cable_white", 1), (parts["clips"], "printed_white", 1),
                       (parts["wood_screws"], "steel", 1)],
         [(240, -420, POD_Z + 200), (0, 0, POD_Z + 40), (0, 0, 1)], size=(1000, 900))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG


def petg_config():
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    return M.BAMBU_CONFIG                       # P2S, Bambu PETG, 0.20 mm Standard


def lid_print():
    m = lid().rotate((180, 0, 0))
    return m.translate((0, 0, -m.bounding_box()[2]))


def pod_print():
    m = pod().rotate((180, 0, 0))
    return m.translate((0, 0, -m.bounding_box()[2]))


def fit_plates():
    """PLA, before the set: the box's bottom wall (the jack, the button and the lead against yours), its socket
    corner (your channel), and the pod (your sensor)."""
    bottom = box_body() ^ box(X0 - 1, Y0 - 1, -1, X1 + 1, IY0 + 9.0, RIM_Z + 1)
    corner = box_body() ^ box(SOCK_X0 - 6, -20, -1, X1 + 1, 20, RIM_Z + 1)
    return [("1 Fit check - bottom wall, socket, pod, far clip",
             [("Bottom wall", bottom), ("Socket", corner), ("Pod", pod_print()), ("Far clip", far_clip())])]


def petg_plates():
    return [("1 Parking guide - box, lid, pod, far clip",
             [("Box", box_body()), ("Lid", lid_print()), ("Pod", pod_print()), ("Far clip", far_clip())])]


# ================================================================= planner
def write_planner(path):
    pl = plan()
    data = {"cars": CARS, "car": CARS[1]["key"], "gap": GAP, "garage_d": GARAGE_D, "door_min": DOOR_MIN,
            "bar_z": BAR_Z, "pod_z": POD_Z, "pod_depth": POD_DEPTH, "range": RANGE_CM, "amber": AMBER_CM,
            "ok": OK_CM, "over": OVER_CM, "idle": IDLE_S, "pixels": PIXELS, "per_m": PER_M, "px_ma": PX_MA,
            "max_w": MAX_W, "bright": BRIGHT, "sensor_max": SENSOR_MAX_CM, "sensor_deg": SENSOR_DEG,
            "check": {"lo": round(pl["lo"]), "hi": round(pl["hi"]), "stop": round(pl["stop_cm"], 1),
                      "suggest": pl["suggest"]}}
    tpl = open(os.path.join(HERE, "parking_planner_template.html")).read()
    assert "/*PLANNER_JSON*/null" in tpl
    html = tpl.replace("/*PLANNER_JSON*/null", json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__VIEWER_URL__", LINKS["viewer"]).replace("__GUIDE_URL__", LINKS["guide"])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)}", file=sys.stderr)


# ================================================================= BOM
def bom_rows():
    import csv
    return list(csv.DictReader(open(os.path.join(HERE, "bom.csv"), encoding="utf-8")))


BOM_SECTIONS = (("bar", "The bar"), ("board", "The control board"), ("box", "The box"), ("sensor", "The sensor"),
                ("fixing", "Fixing"))


def write_bom():
    rows = bom_rows()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Garage parking guide: bill of materials", "",
          f"Generated by `parking_guide.py` from `bom.csv` and the model, for one guide with a {PIXELS}-pixel bar.",
          "Prices are rough (US dollars, 2026-12-07).", "",
          "## Printed (PETG)", "", "| Part | PETG |", "| --- | ---: |",
          f"| Box | {grams(box_body()):.0f} g |", f"| Lid | {grams(lid()):.0f} g |", f"| Pod | {grams(pod()):.0f} g |",
          f"| Far clip | {grams(far_clip()):.1f} g |",
          "", "Weights are for solid parts; the README has the sliced time and weight.", ""]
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
    write_viewer(parts, os.path.join(OUT, "parking_guide_viewer.html"))
    write_planner(os.path.join(OUT, "parking_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "parking_guide_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(petg_plates(), os.path.join(OUT, "parking_guide_petg_set.3mf"), petg_config())
    render_previews(parts)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "parking_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "parking_guide_viewer.html"))   # last: it lists the print files and BOM this run wrote
