"""
Desk lamp - concept model.

A tunable-white task lamp for a desk or a bench. A bar head of two rows of 24 V CCT COB strip (a warm and a cool white
on each, CRI 90+) on an aluminium flat bar, behind an opal diffuser, reaches out over the desk on two aluminium tubes.
Printed joints at the shoulder, the elbow and the head hold the tubes; each is a tongue between two cheeks with fibre
washers, clamped by a knob on an M5 bolt, so the arm stays where it's put without springs.

The base is a weighted puck: steel shot set in epoxy in a ring round the middle, and in the middle a XIAO ESP32-C6 on a
small stripboard with two logic-level MOSFETs, a buck module for 5 V, a DC jack at the back and a rotary knob on top.
Turn the knob to dim, push it for on and off, push and turn for the colour. Home Assistant sees one tunable-white light
through ESPHome over Thread. A 24 V plug-in supply runs it.

Printed (PETG; PLA first to check the fits):
  base         - the puck, printed upside down: its top on the bed. The shot ring, the electronics' bay, the knob's hole.
  floor        - closes the base; four M3 screws into heat-set inserts; felt pads under it.
  yoke         - the shoulder's two cheeks, screwed to the base's top.
  tongue lug   - two: the lower tube's shoulder end and the upper tube's elbow end.
  fork lug     - two: the lower tube's elbow end and the upper tube's head end.
  head         - the bar head's shell, with the head joint's tongue on it.
  knobs        - three, each holds an M5 bolt's head.
Bought: two 10 mm aluminium tubes, 24 V CCT COB strip, a 40 x 4 mm aluminium flat bar, an opal diffuser, a XIAO, two
IRLB8721 MOSFETs, an MP1584 buck module, an EC11 rotary encoder, steel shot, a 24 V plug-in supply, fixings.

Parametric: the arms' lengths and the pose.
    ../../.venv/bin/python desk_lamp.py                              # 330 mm arms, the head 420 mm out
    ../../.venv/bin/python desk_lamp.py --arm 280 --reach 360        # a shorter lamp
    ../../.venv/bin/python desk_lamp.py --quick                      # checks only

Frames: "world": the desk's top at z = 0, the base's centre at x = y = 0, the arm reaching forward toward -Y, over the
desk, its joints turning about X. Each arm "link" has its own frame: its back joint at the origin, the link along -Y
at no angle; link_to_world() lifts it to the pose. Angles are up from level; the head's is its light's tilt toward -Y
from straight down.

Run:   ../../.venv/bin/python desk_lamp.py  ->  out/desk_lamp_viewer.html, out/desk_planner.html,
       out/desk_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
from spotlight import box, hexagon, wire  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the arm and the pose
ARM_L = _arg("--arm", 330.0)       # each arm, joint to joint
REACH = _arg("--reach", 420.0)     # the head's joint, forward of the base's centre
HEIGHT = _arg("--height", 420.0)   # and its height over the desk
HEAD_TILT = _arg("--tilt", 10.0)   # the light, tilted toward you from straight down

# ================================================================= the base (world: the desk's top at z = 0)
BASE_R, BASE_H = 85.0, 38.0
WALL, TOP_T, FLOOR_T = 2.4, 3.0, 3.0
FELT = 1.5                         # felt pads under the floor
BASE_Z0 = FELT                     # the floor's underside
RIM_Z = BASE_Z0 + FLOOR_T          # the shell's open rim, on the floor
TOP_Z = RIM_Z + BASE_H             # the base's top face
BAY_R = 50.0                       # the electronics' bay; the shot ring is outside it
BAY_WALL = 2.0
SHOT_Z1 = TOP_Z - TOP_T - 4.0      # the shot's level in the ring, set in epoxy
SHOT_DENSITY = 4.6                 # steel shot and epoxy, g/cm³
BOSSES = [(BAY_R - 1.0) * np.array([math.cos(a), math.sin(a)]) for a in np.radians([45, 135, 225, 315])]
BOSS_R = 4.5
JACK_D, JACK_Y = 8.0, None         # a 5.5 x 2.1 mm panel jack, in a tunnel through the ring at the back
JACK_Z = RIM_Z + 12.0
TUNNEL_W = 16.0
KNOB_AT = (0.0, -32.0)             # the rotary encoder's shaft, through the top
ENC = (12.4, 13.2, 6.5)            # an EC11 with its push switch: body, and height under its bushing
ENC_KNOB = (13.0, 16.0)            # its knob: radius, height
STRIPBOARD = (46.0, 20.0, 1.6)     # 18 x 8 holes
SB_AT = (-23.0, -6.0)              # its corner
BUCK = (22.0, 17.0, 1.2)
BUCK_AT = (6.0, 14.0)
YOKE_Y = 34.0                      # the shoulder, behind the base's centre
YOKE_SCREWS = [(sx * 12.0, YOKE_Y + sy * 9.0) for sx in (-1, 1) for sy in (-1, 1)]
CABLE_HOLE = (0.0, YOKE_Y - 18.0, 6.0)       # the head's lead into the base, in front of the yoke: x, y, radius

# ================================================================= the joints
TUBE_R, TUBE_T = 5.0, 1.0          # 10 x 1 mm aluminium tube
TONGUE_T = 10.0                    # the tongue's thickness, along X
WASH_T = 1.0                       # a fibre washer each side
CHEEK_T = 5.0
JR = 11.0                          # the joints' bosses
FORK_W = TONGUE_T + 2 * (WASH_T + CHEEK_T)
SOCK_R = TUBE_R + 2.4              # the sockets round the tubes
SOCK_A, SOCK_D = JR + 4.0, 26.0    # each socket starts this far from its joint, and the tube goes this deep
SOCK_FIT = 0.15
SHOULDER_Z = TOP_Z + 24.0
SHOULDER = (0.0, YOKE_Y, SHOULDER_Z)
INSERT_D5 = 6.4                    # an M5 heat-set insert's hole
KNOB_R, KNOB_T, KNOB_HUB = 14.0, 9.0, 3.0
BOLT_HEAD_AF, BOLT_POCKET = 8.0, 5.5

# ================================================================= the head (its frame: the joint at the origin, light down)
HEAD_L, HEAD_W, HEAD_H = 250.0, 48.0, 20.0     # 250 fits the P2S's bed
HEAD_C = (0.0, -34.0, -26.0)       # the bar's centre under the head's joint, in front of it
BAR = (240.0, 40.0, 4.0)           # the aluminium flat bar: the strips' heat sink, its top open to the air
DIFF_T = 1.5
LIP = 3.0                          # the shell's lips under the diffuser's edges
ROWS = 2
ROW_PITCH = 13.0
STRIP_W = 10.0
STRIP_L = 225.0                    # each row
STEM_T = TONGUE_T

# ================================================================= the desk
DESK = (1400.0, 700.0, 30.0)       # x, y, thickness
DESK_BACK = 170.0                  # the desk's back edge behind the base's centre
DESK_LEG = 720.0


# ================================================================= helpers
def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def xcyl(r, x0, x1, y=0.0, z=0.0, seg=SEG):
    return Manifold.cylinder(x1 - x0, r, circular_segments=seg).rotate((0, 90, 0)).translate((x0, y, z))


def ycyl(r, y0, y1, x=0.0, z=0.0, seg=SEG):
    return Manifold.cylinder(y1 - y0, r, circular_segments=seg).rotate((-90, 0, 0)).translate((x, y0, z))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if len(ms) > 1 else (ms[0] if ms else Manifold())


def rrect(lx, ly, r):
    return CrossSection.square((lx - 2 * r, ly - 2 * r), center=True).offset(r, JoinType.Round, circular_segments=32)


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def vol(m):
    return 0.0 if m.is_empty() else m.volume()


# ================================================================= the pose
def ik(reach=REACH, height=HEIGHT, l1=ARM_L, l2=ARM_L, sy=SHOULDER[1], sz=SHOULDER[2]):
    """The two arms' angles, up from level, that put the head's joint at reach forward of the base's centre and height
    over the desk, elbow up. Millimetres or metres, as long as they agree. None if it's out of reach."""
    dy, dz = reach + sy, height - sz      # forward and up from the shoulder
    d = math.hypot(dy, dz)
    if d > l1 + l2 - 1e-9 or d < abs(l1 - l2) + 1e-9:
        return None
    a = math.atan2(dz, dy)
    b = math.acos(max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    a1 = a + b
    a2 = math.atan2(dz - l1 * math.sin(a1), dy - l1 * math.cos(a1))
    return math.degrees(a1), math.degrees(a2)


POSE = ik() or (60.0, 0.0)
A1, A2 = POSE


def _rx(deg):
    """A rotation about X, as manifold's rotate((deg, 0, 0)) does it, as a 3 x 3 matrix."""
    t = math.radians(deg)
    return np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])


def link_frames(a1=A1, a2=A2, tilt=HEAD_TILT, l1=ARM_L, l2=ARM_L):
    """Each link's frame in the world: (rotation, origin). Link 1 is the lower arm, 2 the upper, 3 the head. A link's
    frame has its back joint at the origin and the link along -Y; raising it by a turns it by -a about X."""
    o1 = np.array(SHOULDER)
    r1 = _rx(-a1)
    o2 = o1 + r1 @ np.array([0, -l1, 0])
    r2 = _rx(-a2)
    o3 = o2 + r2 @ np.array([0, -l2, 0])
    r3 = _rx(-tilt)
    return {1: (r1, o1), 2: (r2, o2), 3: (r3, o3)}


def link_to_world(m, link, frames=None):
    if link == 0:
        return m
    r, o = (frames or link_frames())[link]
    deg = math.degrees(math.atan2(r[2, 1], r[1, 1]))
    return m.rotate((deg, 0, 0)).translate(tuple(o))


# ================================================================= the joints' parts (link frames)
def _socket(sign):
    """A socket round the tube, from SOCK_A along sign * Y."""
    y0, y1 = sign * SOCK_A, sign * (SOCK_A + SOCK_D + 3.0)
    return ycyl(SOCK_R, min(y0, y1), max(y0, y1), 0, 0, 40)


def _tube_hole(sign):
    y0, y1 = sign * (SOCK_A + 3.0), sign * (SOCK_A + SOCK_D + 4.0)
    return ycyl(TUBE_R + SOCK_FIT, min(y0, y1), max(y0, y1), 0, 0, 32)


def _bolt_hole(insert):
    h = xcyl(2.75, -FORK_W, FORK_W, 0, 0, 24)
    if insert:
        h = h + xcyl(INSERT_D5 / 2, -FORK_W / 2 - 1, -FORK_W / 2 + CHEEK_T - 1.0, 0, 0, 24)
    return h


def tongue_lug():
    """The joint's tongue and a socket along -Y for the tube: the lower tube's shoulder end, the upper's elbow end."""
    boss = xcyl(JR, -TONGUE_T / 2, TONGUE_T / 2, 0, 0, 48)
    neck = (boss + ycyl(SOCK_R, -SOCK_A - 0.01, -SOCK_A + 0.01, 0, 0, 40).scale((TONGUE_T / 2 / SOCK_R, 1, 1))).hull()
    m = boss + neck + _socket(-1)
    return m - _tube_hole(-1) - _bolt_hole(False) - xcyl(1.6, -SOCK_R - 1, SOCK_R + 1, -SOCK_A - 14, 0, 16)


def fork_lug():
    """The joint's two cheeks and a socket along +Y: the lower tube's elbow end, the upper's head end. The far cheek
    (-X) takes an M5 heat-set insert; the knob is on +X."""
    bridge = box(-FORK_W / 2, JR - 2.0, -JR * 0.75, FORK_W / 2, SOCK_A + 0.01, JR * 0.75)
    neck = (bridge + ycyl(SOCK_R, SOCK_A - 0.01, SOCK_A + 0.01, 0, 0, 40)).hull()
    m = union([xcyl(JR, -FORK_W / 2, -TONGUE_T / 2 - WASH_T, 0, 0, 48), xcyl(JR, TONGUE_T / 2 + WASH_T, FORK_W / 2, 0, 0, 48),
               neck, _socket(1)])
    gap = box(-TONGUE_T / 2 - WASH_T, -JR - 2, -JR - 2, TONGUE_T / 2 + WASH_T, JR + 1.5, JR + 2)
    return m - gap - _tube_hole(1) - _bolt_hole(True) - xcyl(1.6, -SOCK_R - 1, SOCK_R + 1, SOCK_A + 14, 0, 16)


def yoke():
    """The shoulder's cheeks on a foot on the base's top, in the world. Four M3 screws down into the base's top."""
    sy, sz = SHOULDER[1], SHOULDER[2]
    foot = slab(rrect(FORK_W + 14.0, 34.0, 5.0), TOP_Z, TOP_Z + 4.0).translate((0, sy, 0))
    cheeks = []
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (TONGUE_T / 2 + WASH_T), sx * FORK_W / 2))
        c = xcyl(JR, x0, x1, sy, sz, 48)
        cheeks.append((c + box(x0, sy - JR, TOP_Z, x1, sy + JR, TOP_Z + 4.1)).hull())
    m = foot + union(cheeks)
    holes = [xcyl(2.75, -FORK_W, FORK_W, sy, sz, 24), xcyl(INSERT_D5 / 2, -FORK_W / 2 - 1, -FORK_W / 2 + CHEEK_T - 1.0, sy, sz, 24)]
    holes += [cyl(1.7, TOP_Z - 1, TOP_Z + 5, x, y, 16) + cyl(3.0, TOP_Z + 2.4, TOP_Z + 5, x, y, 24) for x, y in YOKE_SCREWS]
    return m - union(holes)


def knob():
    """Its own frame: the bolt along Z, the face against the cheek at z = 0. Print it on that face."""
    disc = cyl(KNOB_R, KNOB_HUB - 0.01, KNOB_HUB + KNOB_T, 0, 0, 64)
    scallops = [cyl(2.6, -1, KNOB_HUB + KNOB_T + 1, (KNOB_R + 1.0) * math.cos(a), (KNOB_R + 1.0) * math.sin(a), 20)
                for a in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
    m = disc + cyl(6.5, 0, KNOB_HUB, 0, 0, 40) - union(scallops)
    return m - cyl(2.75, -1, 30, 0, 0, 24) - hexagon(BOLT_HEAD_AF + 0.3, BOLT_POCKET + 1).translate((0, 0, KNOB_HUB + KNOB_T - BOLT_POCKET))


def knob_on_joint():
    """A knob on a joint's +X cheek, in the joint's frame (the bolt along X through the origin)."""
    return knob().rotate((0, 90, 0)).translate((FORK_W / 2, 0, 0))


def bolt_on_joint():
    r = BOLT_HEAD_AF / 2 / math.cos(math.pi / 6)
    a = FORK_W / 2 + KNOB_HUB + KNOB_T - BOLT_POCKET
    return xcyl(r, a, a + 3.5, 0, 0, 6) + xcyl(2.5, a - 25.0, a, 0, 0, 16)


def washers_on_joint():
    return union([xcyl(10.0, x0, x0 + WASH_T, 0, 0, 40) - xcyl(2.7, x0 - 1, x0 + WASH_T + 1, 0, 0, 16)
                  for x0 in (-TONGUE_T / 2 - WASH_T, TONGUE_T / 2)])


def insert_on_joint():
    x0 = -FORK_W / 2 + 0.5
    return xcyl(INSERT_D5 / 2, x0, x0 + 7.0, 0, 0, 24) - xcyl(2.5, x0 - 1, x0 + 8, 0, 0, 16)


def tube_len(l=ARM_L):
    return l - 2 * (SOCK_A + 3.0)


def tube(l=ARM_L):
    """A link's tube, in its frame, between its two sockets."""
    a, b = -(SOCK_A + 3.0), -(l - SOCK_A - 3.0)
    return ycyl(TUBE_R, b, a, 0, 0, 32) - ycyl(TUBE_R - TUBE_T, b - 1, a + 1, 0, 0, 32)


# ================================================================= the head (head frame)
def head_shell():
    """An open-topped tray along X: the diffuser rests on lips round its window, the bar on ledges above it, its top
    open to the air. The joint's tongue on a stem at the back. Four M3 screws hold the bar down into inserts."""
    cx, cy, cz = HEAD_C
    z0, z1 = cz - HEAD_H / 2, cz + HEAD_H / 2
    outer = slab(rrect(HEAD_L, HEAD_W, 6.0), z0, z1).translate((cx, cy, 0))
    inner = slab(rrect(HEAD_L - 6.0, HEAD_W - 6.0, 3.5), z0 + 1.6, z1 + 1).translate((cx, cy, 0))
    window = slab(rrect(HEAD_L - 6.0 - 2 * LIP, HEAD_W - 6.0 - 2 * LIP, 2.0), z0 - 1, z0 + 2).translate((cx, cy, 0))
    m = outer - inner - window
    bz = z1 - BAR[2]
    for sx in (-1, 1):                          # the bar's ledges at the ends, with an insert boss in each corner
        for sy in (-1, 1):
            x, y = cx + sx * (BAR[0] / 2 - 8.0), cy + sy * (BAR[1] / 2 - 5.0)
            m = m + box(x - 5, y - 4, z0 + 1, x + 5, y + 4, bz)
    stem = (box(-STEM_T / 2, cy + HEAD_W / 2 - 8, z1 - 0.01, STEM_T / 2, cy + HEAD_W / 2, z1 + 0.01)
            + xcyl(JR, -STEM_T / 2, STEM_T / 2, 0, 0, 48)).hull()
    m = m + stem
    holes = [_bolt_hole(False)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * (BAR[0] / 2 - 8.0), cy + sy * (BAR[1] / 2 - 5.0)
            holes.append(cyl(v2.INSERT_D / 2, bz - 6, bz + 1, x, y, 20))
    holes.append(ycyl(2.6, cy + HEAD_W / 2 - 10, cy + HEAD_W / 2 + 1, cx + HEAD_L / 2 - 20, z1 - 6, 16))   # the lead in
    return m - union(holes)


def head_bar():
    cx, cy, cz = HEAD_C
    z1 = cz + HEAD_H / 2
    m = box(cx - BAR[0] / 2, cy - BAR[1] / 2, z1 - BAR[2], cx + BAR[0] / 2, cy + BAR[1] / 2, z1)
    return m - union([cyl(1.7, z1 - 6, z1 + 1, cx + sx * (BAR[0] / 2 - 8.0), cy + sy * (BAR[1] / 2 - 5.0), 16)
                      for sx in (-1, 1) for sy in (-1, 1)])


def head_screws():
    cx, cy, cz = HEAD_C
    z1 = cz + HEAD_H / 2
    return union([cyl(2.75, z1, z1 + 1.8, cx + sx * (BAR[0] / 2 - 8.0), cy + sy * (BAR[1] / 2 - 5.0), 20)
                  for sx in (-1, 1) for sy in (-1, 1)])


def row_ys():
    return [HEAD_C[1] + (k - (ROWS - 1) / 2) * ROW_PITCH for k in range(ROWS)]


def head_strips():
    cx, cy, cz = HEAD_C
    z = cz + HEAD_H / 2 - BAR[2]
    return union([box(cx - STRIP_L / 2, y - STRIP_W / 2, z - 1.0, cx + STRIP_L / 2, y + STRIP_W / 2, z) for y in row_ys()])


def head_leds():
    cx, cy, cz = HEAD_C
    z = cz + HEAD_H / 2 - BAR[2] - 1.0
    return union([box(cx - STRIP_L / 2, y - 3.5, z - 0.6, cx + STRIP_L / 2, y + 3.5, z) for y in row_ys()])


def head_diffuser():
    cx, cy, cz = HEAD_C
    z0 = cz - HEAD_H / 2 + 1.6
    return slab(rrect(HEAD_L - 6.4, HEAD_W - 6.4, 3.3), z0, z0 + DIFF_T).translate((cx, cy, 0))


def lens_point():
    """The diffuser's centre and the light's axis, in the world."""
    fr = link_frames()
    r, o = fr[3]
    c = o + r @ np.array([HEAD_C[0], HEAD_C[1], HEAD_C[2] - HEAD_H / 2])
    n = r @ np.array([0, 0, -1.0])
    return c, n


# ================================================================= the base (world)
def base_shell():
    """The puck, as it sits: the top at TOP_Z, the rim down on the floor. Prints upside down."""
    m = cyl(BASE_R, RIM_Z, TOP_Z, 0, 0, 96) - cyl(BASE_R - WALL, RIM_Z - 1, TOP_Z - TOP_T, 0, 0, 96)
    m = m + (cyl(BAY_R + BAY_WALL, RIM_Z, TOP_Z - 0.01, 0, 0, 80) - cyl(BAY_R, RIM_Z - 1, TOP_Z, 0, 0, 80))
    m = m + box(-TUNNEL_W / 2 - BAY_WALL, BAY_R - 1, RIM_Z, TUNNEL_W / 2 + BAY_WALL, BASE_R - 1, TOP_Z - 0.01)
    m = m - box(-TUNNEL_W / 2, BAY_R - 2, RIM_Z - 1, TUNNEL_W / 2, BASE_R + 1, TOP_Z - TOP_T)
    m = m + union([cyl(BOSS_R, RIM_Z, TOP_Z - 0.01, x, y, 32) for x, y in BOSSES])
    holes = [cyl(v2.INSERT_D / 2, RIM_Z - 1, RIM_Z + 6, x, y, 20) for x, y in BOSSES]
    holes.append(ycyl(JACK_D / 2, BASE_R - WALL - 1, BASE_R + 1, 0, JACK_Z, 32))
    holes.append(cyl(3.6, TOP_Z - TOP_T - 1, TOP_Z + 1, *KNOB_AT, 32))           # the encoder's bushing
    holes.append(cyl(1.2, TOP_Z - TOP_T - 1, TOP_Z - 1.2, KNOB_AT[0] + 7.8, KNOB_AT[1], 12))    # its anti-turn tab
    holes.append(cyl(CABLE_HOLE[2] / 2 + 0.5, TOP_Z - TOP_T - 1, TOP_Z + 1, CABLE_HOLE[0], CABLE_HOLE[1], 24))
    holes += [cyl(v2.INSERT_D / 2, TOP_Z - 6.5, TOP_Z + 1, x, y, 20) for x, y in YOKE_SCREWS]
    m = m + union([cyl(4.6, TOP_Z - 7.0, TOP_Z - 0.01, x, y, 24) for x, y in YOKE_SCREWS])
    return m - union(holes)


def base_floor():
    m = cyl(BASE_R, BASE_Z0, RIM_Z, 0, 0, 96)
    m = m + (cyl(BASE_R - WALL - 0.3, RIM_Z - 0.01, RIM_Z + 2.0, 0, 0, 96) - cyl(BASE_R - WALL - 2.0, RIM_Z - 1, RIM_Z + 3, 0, 0, 96))
    h = 1.8
    holes = [cyl(1.7, BASE_Z0 - 1, RIM_Z + 1, x, y, 16) +
             v1.revolve([(0, BASE_Z0 - 0.01), (3.1, BASE_Z0 - 0.01), (1.7, BASE_Z0 + h), (0, BASE_Z0 + h)], 24).translate((x, y, 0))
             for x, y in BOSSES]
    return m - union(holes)


def shot():
    """The steel shot in the ring, set in epoxy, to SHOT_Z1."""
    ring = cyl(BASE_R - WALL - 0.2, RIM_Z + 2.2, SHOT_Z1, 0, 0, 96) - cyl(BAY_R + BAY_WALL + 0.2, RIM_Z, SHOT_Z1 + 1, 0, 0, 80)
    ring = ring - box(-TUNNEL_W / 2 - BAY_WALL - 0.2, BAY_R - 2, RIM_Z, TUNNEL_W / 2 + BAY_WALL + 0.2, BASE_R, SHOT_Z1 + 1)
    return ring - union([cyl(BOSS_R + 0.2, RIM_Z, SHOT_Z1 + 1, x, y, 24) for x, y in BOSSES])


def felt():
    return union([cyl(9.0, 0, BASE_Z0, (BASE_R - 16) * math.cos(a), (BASE_R - 16) * math.sin(a), 32)
                  for a in np.radians([30, 150, 270])])


def floor_screws():
    return union([cyl(2.9, BASE_Z0, BASE_Z0 + 1.6, x, y, 16) + cyl(1.5, BASE_Z0, BASE_Z0 + 8, x, y, 12) for x, y in BOSSES])


def base_inserts():
    out = [cyl(v2.INSERT_D / 2 + 0.3, RIM_Z, RIM_Z + 5.7, x, y, 20) - cyl(1.5, RIM_Z - 1, RIM_Z + 7, x, y, 12) for x, y in BOSSES]
    out += [cyl(v2.INSERT_D / 2 + 0.3, TOP_Z - 5.7, TOP_Z, x, y, 20) - cyl(1.5, TOP_Z - 7, TOP_Z + 1, x, y, 12) for x, y in YOKE_SCREWS]
    return union(out)


def yoke_screws():
    return union([cyl(2.75, TOP_Z + 2.4, TOP_Z + 4.0, x, y, 16) + cyl(1.5, TOP_Z - 5, TOP_Z + 2.4, x, y, 12) for x, y in YOKE_SCREWS])


SB_Z = RIM_Z + 2.0 + 6.0           # the stripboard on 6 mm stand-offs printed into the floor's plug: drawn, not modelled


def stripboard():
    x0, y0 = SB_AT
    return box(x0, y0, SB_Z, x0 + STRIPBOARD[0], y0 + STRIPBOARD[1], SB_Z + STRIPBOARD[2])


def xiao():
    x0, y0 = SB_AT
    z = SB_Z + STRIPBOARD[2] + 8.5
    return box(x0 + 3, y0 + 1.1, z, x0 + 24, y0 + 18.9, z + 1.0) + box(x0 + 1, y0 + 7, z + 1.0, x0 + 8, y0 + 13, z + 4.2)


def headers():
    x0, y0 = SB_AT
    z = SB_Z + STRIPBOARD[2]
    return union([box(x0 + 4, y0 + y, z, x0 + 23, y0 + y + 2.5, z + 8.5) for y in (1.4, 16.1)])


def fets():
    """Two IRLB8721s standing, tabs back."""
    x0, y0 = SB_AT
    z = SB_Z + STRIPBOARD[2]
    return union([box(x0 + 29.0, y0 + y, z + 3, x0 + 39.2, y0 + y + 4.5, z + 18.5) for y in (2.0, 14.0)])


def buck():
    x0, y0 = BUCK_AT
    z = RIM_Z + 2.0 + 1.0
    return box(x0, y0, z, x0 + BUCK[0], y0 + BUCK[1], z + BUCK[2]) + box(x0 + 7, y0 + 4, z + BUCK[2], x0 + 15, y0 + 12, z + BUCK[2] + 3.5)


def encoder():
    """The EC11 under the top, its bushing through it, its shaft and knob above."""
    x, y = KNOB_AT
    zt = TOP_Z - TOP_T
    body = box(x - ENC[0] / 2, y - ENC[1] / 2, zt - ENC[2] - 0.4, x + ENC[0] / 2, y + ENC[1] / 2, zt - 0.4)
    bush = cyl(3.5, zt - 0.4, TOP_Z + 2.0, x, y, 24)
    shaft = cyl(3.0, TOP_Z + 2.0, TOP_Z + 14.0, x, y, 20)
    pins = union([box(x + px - 0.5, y - ENC[1] / 2 - 4.0, zt - ENC[2] - 4.5, x + px + 0.5, y - ENC[1] / 2 - 3.0, zt - ENC[2])
                  for px in (-2.5, 0, 2.5)])
    return body + bush + shaft + pins


def encoder_knob():
    x, y = KNOB_AT
    z0 = TOP_Z + 1.0
    r, h = ENC_KNOB
    m = cyl(r, z0, z0 + h, x, y, 64) - union([cyl(1.4, z0 - 1, z0 + h + 1, x + (r + 0.6) * math.cos(a), y + (r + 0.6) * math.sin(a), 12)
                                               for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)])
    return m - cyl(3.05, z0 - 1, z0 + h - 2.0, x, y, 24)


def jack():
    return ycyl(JACK_D / 2 + 1.5, BASE_R, BASE_R + 2.5, 0, JACK_Z, 24) + ycyl(JACK_D / 2 - 0.2, BASE_R - 16, BASE_R, 0, JACK_Z, 24)


def base_wires():
    x0, y0 = SB_AT
    zb = SB_Z + 2.0
    return union([wire([(0, BASE_R - 16, JACK_Z), (0, BAY_R - 8, JACK_Z), (BUCK_AT[0] + 4, BUCK_AT[1] + 10, zb)], 0.7, 8),
                  wire([(BUCK_AT[0] + 2, BUCK_AT[1] + 2, zb), (x0 + 20, y0 + 10, zb + 6)], 0.6, 8),
                  wire([(x0 + 40, y0 + 4, zb + 10), (KNOB_AT[0] + 2, KNOB_AT[1] + 2, TOP_Z - TOP_T - ENC[2] - 3)], 0.6, 8),
                  wire([(x0 + 40, y0 + 16, zb + 10), (CABLE_HOLE[0], CABLE_HOLE[1] - 2, TOP_Z - TOP_T - 2)], 1.1, 8)])


# ================================================================= the arm's lead (drawn along each link)
def lead_link(link, l=ARM_L):
    """The head's 3-core lead along a link's underside, in clips: drawn per link, not across the joints."""
    if link == 3:
        cy, cz = HEAD_C[1] + HEAD_W / 2, HEAD_C[2] + HEAD_H / 2
        return wire([(HEAD_L / 2 - 20, cy + 1, cz - 6), (HEAD_L / 2 - 20, cy + 12, cz + 4), (20, cy + 12, cz + 8),
                     (8, 10, 8)], 1.6, 10)
    return wire([(8, -SOCK_A, -SOCK_R - 1.8), (8, -l + SOCK_A, -SOCK_R - 1.8)], 1.6, 8)


def lead_base():
    x, y, _ = CABLE_HOLE
    sy, sz = SHOULDER[1], SHOULDER[2]
    return wire([(x, y, TOP_Z - 2), (x, y, TOP_Z + 8), (8, sy - JR - 6, sz - 6), (8, sy - SOCK_A, sz - SOCK_R - 2)], 1.6, 10)


# ================================================================= the desk
def desk():
    lx, ly, t = DESK
    return box(-lx / 2 - 150, -ly + DESK_BACK, -t, lx / 2 - 150, DESK_BACK, 0)


def desk_legs():
    lx, ly, t = DESK
    out = []
    for x in (-lx / 2 - 150 + 40, lx / 2 - 150 - 40):
        out.append(box(x - 30, -ly + DESK_BACK + 40, -t - DESK_LEG, x + 30, -ly + DESK_BACK + 90, -t))
        out.append(box(x - 30, DESK_BACK - 90, -t - DESK_LEG, x + 30, DESK_BACK - 40, -t))
    return union(out)


def floor_():
    return box(-1600, -1500, -DESK[2] - DESK_LEG - 20, 1400, 600, -DESK[2] - DESK_LEG)


def wall():
    return box(-1600, DESK_BACK + 10, -DESK[2] - DESK_LEG - 20, 1400, DESK_BACK + 90, 900)


def things():
    """An open notebook under the light, a pen and a mug, for scale."""
    book = box(-210, -REACH - 150, 0, 210, -REACH + 150, 6)
    pen = Manifold.cylinder(140, 4, circular_segments=12).rotate((0, 90, 20)).translate((80, -REACH - 40, 10))
    mug = cyl(42, 0, 95, 330, -120, 40) - cyl(38, 5, 96, 330, -120, 40)
    return book + pen + mug


def pages():
    return box(-205, -REACH - 145, 6, 205, -REACH + 145, 7.5) - box(-1.5, -REACH - 146, 5, 1.5, -REACH + 146, 8)


# ================================================================= the sums (the planner re-does these in JavaScript)
STRIP_V = 24.0
WPM = 12.0              # 24 V CCT COB, each white's watts a metre at full; with constant brightness the strip draws this
LM_PER_W = 100.0
CUT_DEG = 70.0          # the shell's lips cut the light off past this from its axis
WARM_K, COOL_K = 2700.0, 6500.0
CCT = 4000.0
BRIGHT = 0.7
ELEC_W = 0.6            # the XIAO, the buck and the FETs' losses
SUPPLIES = [("GST18A24", 18.0), ("GST25A24", 25.0), ("GST40A24", 40.0)]
SUPPLY_LOAD = 0.8
TASK_LUX = 500.0        # reading and writing
AREA = (0.42, 0.3)      # the task area under the head, an A3 sheet: across, front to back, metres
N_SEG = 120
G = 9.81
# the joints: an M5 bolt clamped by hand through the knob, two fibre washers' faces turning
KNOB_NM = 0.8           # firm by hand on a 28 mm knob
K_NUT = 0.2             # the torque factor
MU = 0.3                # fibre on PETG
R_FACE = 0.0065         # the washers' mean radius: 20 mm across, a 5.3 mm hole
FACES = 2
HOLD_MARGIN = 2.0       # each joint should hold twice what's on it
# the heat: the bar's top in free air, its underside behind the diffuser
H_AIR = 10.0            # W/m²K, free convection
HEAT_FRAC = 0.65        # of the strip's watts that go to heat
MAX_RISE = 30.0         # the bar no more than this over the room: 55 °C in a 25 °C room
PINS = {"warm": "D8", "cool": "D9", "enc_a": "D0", "enc_b": "D1", "enc_push": "D2"}
TUBE_G_M = 2700 * math.pi * ((TUBE_R / 1000) ** 2 - ((TUBE_R - TUBE_T) / 1000) ** 2) * 1000   # g a metre
PETG_DENSITY, ALU_DENSITY, BRASS_STEEL = 1.27, 2.70, 7.8


def joint_hold():
    """What a joint holds before it slips, N·m."""
    return MU * KNOB_NM / (K_NUT * 0.005) * R_FACE * FACES


def mix(cct):
    m, mw, mc = 1e6 / cct, 1e6 / WARM_K, 1e6 / COOL_K
    w = max(0.0, min(1.0, (m - mc) / (mw - mc)))
    return w, 1.0 - w


def lux_at(px, py, cx, cy, cz, tilt, length, lm_m, cut=CUT_DEG, n=N_SEG):
    """The light on the desk (facing up) at (px, py, 0) from a line along X centred at (cx, cy, cz), its axis tilted
    toward -Y by tilt from straight down. Each piece is a Lambertian emitter, cut off past cut. Metres."""
    t = math.radians(tilt)
    ny, nz = -math.sin(t), -math.cos(t)
    i0 = lm_m / math.pi
    cc = math.cos(math.radians(cut))
    dl = length / n
    e = 0.0
    for k in range(n):
        sx = cx - length / 2 + (k + 0.5) * dl
        vx, vy, vz = px - sx, py - cy, -cz
        r2 = vx * vx + vy * vy + vz * vz
        r = math.sqrt(r2)
        c = (ny * vy + nz * vz) / r
        if c < cc:
            continue
        e += i0 * c * (-vz / r) * dl / r2
    return e


def masses():
    """The moving parts' masses, grams, from the model, and the base's."""
    def g(m, rho):
        return m.volume() / 1000 * rho
    head = g(head_shell(), PETG_DENSITY) + g(head_bar(), ALU_DENSITY) + g(head_diffuser(), 1.2) + 8.0 + 4.0  # strips, screws
    lug_t, lug_f = g(tongue_lug(), PETG_DENSITY), g(fork_lug(), PETG_DENSITY)
    joint_hw = g(knob(), PETG_DENSITY) + 6.0 + 2.0                       # the knob, the bolt and insert, washers
    base = g(base_shell(), PETG_DENSITY) + g(base_floor(), PETG_DENSITY) + g(shot(), SHOT_DENSITY) + g(yoke(), PETG_DENSITY) + 40.0
    return {"head": head, "tongue": lug_t, "fork": lug_f, "joint": joint_hw, "base": base, "lead_g_m": 12.0}


MASS = masses()


def desk_plan(reach=REACH / 1000, height=HEIGHT / 1000, arm=ARM_L / 1000, tilt=HEAD_TILT, wpm=WPM, lmw=LM_PER_W,
              rows=ROWS, bright=BRIGHT, cct=CCT, base_g=MASS["base"], head_g=MASS["head"]):
    """The pose, the light on the desk, what each joint holds, whether it tips, the heat and the supply. Metres."""
    sy, sz = SHOULDER[1] / 1000, SHOULDER[2] / 1000
    pose = ik(reach, height, arm, arm, sy, sz)
    out = {"reachable": pose is not None}
    a1, a2 = pose if pose else (90.0, 0.0)
    r1, r2 = math.radians(a1), math.radians(a2)
    # the joints, forward of the base's centre (y) and up (z)
    s = (-sy, sz)
    e = (s[0] + arm * math.cos(r1), s[1] + arm * math.sin(r1))
    h = (e[0] + arm * math.cos(r2), e[1] + arm * math.sin(r2))
    t = math.radians(tilt)
    hc_y, hc_z = -HEAD_C[1] / 1000, HEAD_C[2] / 1000 - HEAD_H / 2000          # the lens' centre from the head's joint
    lens = (h[0] + hc_y * math.cos(t) - hc_z * math.sin(t), h[1] + hc_y * math.sin(t) + hc_z * math.cos(t))
    head_cg = (h[0] + hc_y * math.cos(t) - (hc_z + HEAD_H / 4000) * math.sin(t), 0.0)
    length = STRIP_L / 1000
    lm_m = rows * wpm * lmw
    # the light: at the point under the lens' centre, and over the work area
    under = lux_at(0.0, -lens[0], 0.0, -lens[0], lens[1], tilt, length, lm_m)
    ax, ay = AREA
    grid = []
    for j in range(5):
        y = lens[0] - ay / 2 + ay * j / 4
        grid.append([lux_at(-ax / 2 + ax * i / 6, -y, 0.0, -lens[0], lens[1], tilt, length, lm_m) for i in range(7)])
    flat = [v for row in grid for v in row]
    lo, hi = min(flat), max(flat)
    # the joints' loads, N·m: what's forward of each joint, times its lever
    m = MASS
    tube_kg = TUBE_G_M * tube_len(arm * 1000) / 1e6
    lead_kg = m["lead_g_m"] * 2 * arm / 1000
    head_kg = head_g / 1000
    # the head joint: the head's centre of mass ahead of its joint
    head_arm = head_cg[0] - h[0]
    t_head = G * head_kg * abs(head_arm)
    # the elbow: the head, the upper tube and its lugs, the head joint's hardware
    up_lugs = (m["tongue"] + m["fork"] + m["joint"]) / 1000
    t_elbow = G * abs(head_kg * (head_cg[0] - e[0]) + (tube_kg + lead_kg / 2) * (h[0] - e[0]) / 2
                      + (m["fork"] + m["joint"]) / 1000 * (h[0] - e[0]))
    # the shoulder: all of that, and the lower tube, its lugs and the elbow's hardware
    t_shoulder = G * abs(head_kg * (head_cg[0] - s[0]) + (tube_kg + lead_kg / 2) * ((e[0] + h[0]) / 2 - s[0])
                         + (m["fork"] + m["joint"]) / 1000 * (h[0] - s[0]) + m["tongue"] / 1000 * (e[0] - s[0])
                         + (tube_kg + lead_kg / 2) * (e[0] - s[0]) / 2 + (m["fork"] + m["joint"]) / 1000 * (e[0] - s[0]))
    hold = joint_hold()
    # tipping: the whole lamp's centre of mass, forward of the base's centre, against the base's edge
    moving = [(head_kg, head_cg[0]), (tube_kg + lead_kg / 2, (s[0] + e[0]) / 2), (tube_kg + lead_kg / 2, (e[0] + h[0]) / 2),
              (m["tongue"] / 1000, s[0]), (up_lugs, e[0]), ((m["fork"] + m["joint"]) / 1000, h[0])]
    total = sum(k for k, _ in moving) + base_g / 1000
    cg = sum(k * y for k, y in moving) / total
    edge = BASE_R / 1000
    # power and heat
    w = rows * wpm * length
    bar_a = 2 * (BAR[0] / 1000) * (BAR[1] / 1000) * 0.75 + 2 * (BAR[0] / 1000) * (BAR[2] / 1000)
    rise = w * HEAT_FRAC / (H_AIR * bar_a)
    cap = min(1.0, MAX_RISE / rise) if rise > 0 else 1.0
    total_w = w * cap + ELEC_W
    pick = next(((nm, sw) for nm, sw in SUPPLIES if total_w <= sw * SUPPLY_LOAD), None)
    name, sw = pick if pick else (SUPPLIES[-1][0] + " (too small)", SUPPLIES[-1][1])
    warm, cool = mix(cct)
    out.update({
        "a1": a1, "a2": a2, "elbow": list(e), "head": list(h), "lens": list(lens), "under": under,
        "under_set": under * bright * cap, "grid": grid, "lo": lo, "hi": hi, "even": lo / hi if hi > 0 else 0.0,
        "task_ok": lo * cap >= TASK_LUX, "t_head": t_head, "t_elbow": t_elbow, "t_shoulder": t_shoulder, "hold": hold,
        "margin": hold / max(t_head, t_elbow, t_shoulder, 1e-9), "cg": cg, "edge": edge, "tip": cg / edge,
        "mass": total * 1000, "w": w, "lumens": w * lmw, "rise": rise, "cap": cap, "total_w": total_w, "supply": name,
        "supply_w": sw, "load": total_w / sw, "fits": pick is not None, "warm": warm, "cool": cool,
        "amps": w / STRIP_V})
    return out


# ================================================================= the parts
FRAMES = link_frames()


def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, link=0):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["link"] = link
    return p


def on_joint(fn, where):
    """A joint's hardware (built about the X axis through the origin), at a link's back joint (where = "back") or its
    front joint (where = "front", at y = -ARM_L)."""
    if where == "front":
        return lambda: fn().translate((0, -ARM_L, 0))
    if where == "shoulder":
        return lambda: fn().translate(SHOULDER)
    return fn


def build_parts():
    pl = desk_plan()
    n = printed_count()
    hold = joint_hold()
    return [
        part("floor_ctx", "Floor", floor_, "floor", (0, 0, 0), "context", "Floor."),
        part("wall", "Wall", wall, "wallpaint", (0, 0, 0), "context", "Wall."),
        part("desk", "Desk", desk, "desk", (0, 0, 0), "context", "A 1400 × 700 mm desk."),
        part("legs", "Desk legs", desk_legs, "steel_dark", (0, 0, 0), "context", "Legs."),
        part("things", "Things", things, "thing", (0, 0, 0), "context", "A notebook, a pen and a mug."),
        part("pages", "Pages", pages, "paper", (0, 0, 0), "context", "Paper."),
        part("base", "Base", base_shell, "printed", (0, 0, 0), "printed",
             f"A {2 * BASE_R:.0f} mm puck: {pl['mass']:.0f} g in all with the arm. Prints top down.", "base"),
        part("floor", "Floor plate", base_floor, "printed", (0, 0, -40), "printed", "Four M3 screws into inserts.", "base"),
        part("shot", "Steel shot in epoxy", shot, "shot", (0, 0, -20), "bought",
             f"≈{vol(shot()) / 1000 * SHOT_DENSITY:.0f} g in the ring round the bay: what stops it tipping.", "base"),
        part("felt", "Felt pads", felt, "felt", (0, 0, -60), "bought", "Three, under the floor.", "base"),
        part("floor_screws", "M3 × 8 countersunk screws", floor_screws, "steel", (0, 0, -40), "bought", "The floor.", "base"),
        part("inserts", "M3 heat-set inserts", base_inserts, "brass", (0, 0, 0), "bought", "Four in the floor's bosses, "
             "four for the yoke.", "base"),
        part("stripboard", "Stripboard", stripboard, "pcb", (0, 0, -30), "made",
             "The XIAO, two IRLB8721s and their resistors: the warm white on D8, the cool on D9.", "electronics"),
        part("xiao", "XIAO ESP32-C6", xiao, "pcb_black", (0, 0, -30), "bought", "Runs ESPHome over Thread.", "electronics"),
        part("headers", "Its headers", headers, "plastic_black", (0, 0, -30), "bought", "Socketed.", "electronics"),
        part("fets", "IRLB8721 MOSFETs", fets, "fet", (0, 0, -30), "bought", "Logic level: the XIAO's 3.3 V turns them "
             "full on. Under half an amp each, no heat sink.", "electronics"),
        part("buck", "MP1584 buck module", buck, "module", (0, 0, -30), "bought", "24 V to 5 V for the XIAO.", "electronics"),
        part("base_wires", "Wires inside", base_wires, "cable", (0, 0, -30), "bought", "Drawn, not checked.", "electronics"),
        part("jack", "DC jack", jack, "plastic_black", (0, 30, 0), "bought", "5.5 × 2.1 mm, at the back.", "electronics"),
        part("encoder", "Rotary encoder", encoder, "steel", (0, 0, 30), "bought",
             "EC11 with a push switch. Turn: brightness. Push: on and off. Push and turn: colour.", "knob"),
        part("enc_knob", "Its knob", encoder_knob, "printed_dark", (0, 0, 50), "bought", "A 26 mm knurled knob.", "knob"),
        part("yoke", "Shoulder yoke", yoke, "printed", (0, 0, 30), "printed",
             "Its two cheeks hold the lower arm's tongue. Four M3 screws into the base.", "shoulder"),
        part("yoke_screws", "M3 × 10 screws", yoke_screws, "steel", (0, 0, 30), "bought", "The yoke.", "shoulder"),
        part("sh_knob", "Knob", on_joint(knob_on_joint, "shoulder"), "printed_dark", (25, 0, 30), "printed",
             "On an M5 bolt into an insert in the far cheek. Tighten until the arm holds.", "shoulder"),
        part("sh_bolt", "M5 × 25 bolt", on_joint(bolt_on_joint, "shoulder"), "steel", (25, 0, 30), "bought", "Hex head.",
             "shoulder"),
        part("sh_wash", "Fibre washers", on_joint(washers_on_joint, "shoulder"), "fibre", (0, 0, 30), "bought",
             f"Two a joint: they set the friction. Each joint holds ≈{hold:.1f} N·m at a hand-tight knob.", "shoulder"),
        part("sh_insert", "M5 heat-set insert", on_joint(insert_on_joint, "shoulder"), "brass", (0, 0, 30), "bought",
             "In the far cheek.", "shoulder"),
        part("lead_base", "The head's lead", lead_base, "cable", (0, 0, 30), "bought", "3-core, into the base.", "lead"),
        # the lower arm (link 1)
        part("l1_tongue", "Tongue lug", tongue_lug, "printed", (0, 0, 0), "printed",
             "On the tube's end, epoxied and pinned with an M3 screw.", "lugs", link=1),
        part("l1_tube", "Lower tube", lambda: tube(), "alu", (0, 0, 0), "bought",
             f"10 × 1 mm aluminium, {tube_len():.0f} mm.", "tubes", link=1),
        part("l1_fork", "Fork lug", lambda: fork_lug().translate((0, -ARM_L, 0)), "printed", (0, 0, 0), "printed",
             "The elbow's cheeks, on the lower tube's top end.", "lugs", link=1),
        part("l1_lead", "The head's lead", lambda: lead_link(1), "cable", (0, 0, 0), "bought", "Under the arm, in clips.", "lead",
             link=1),
        part("el_knob", "Knob", on_joint(knob_on_joint, "front"), "printed_dark", (25, 0, 0), "printed", "The elbow's.",
             "elbow", link=1),
        part("el_bolt", "M5 × 25 bolt", on_joint(bolt_on_joint, "front"), "steel", (25, 0, 0), "bought", "Hex head.", "elbow",
             link=1),
        part("el_wash", "Fibre washers", on_joint(washers_on_joint, "front"), "fibre", (0, 0, 0), "bought", "Two.", "elbow",
             link=1),
        part("el_insert", "M5 heat-set insert", on_joint(insert_on_joint, "front"), "brass", (0, 0, 0), "bought",
             "In the far cheek.", "elbow", link=1),
        # the upper arm (link 2)
        part("l2_tongue", "Tongue lug", tongue_lug, "printed", (0, 0, 0), "printed", "The elbow's tongue.", "lugs", link=2),
        part("l2_tube", "Upper tube", lambda: tube(), "alu", (0, 0, 0), "bought", f"10 × 1 mm, {tube_len():.0f} mm.",
             "tubes", link=2),
        part("l2_fork", "Fork lug", lambda: fork_lug().translate((0, -ARM_L, 0)), "printed", (0, 0, 0), "printed",
             "The head joint's cheeks.", "lugs", link=2),
        part("l2_lead", "The head's lead", lambda: lead_link(2), "cable", (0, 0, 0), "bought", "Under the arm.", "lead", link=2),
        part("hd_knob", "Knob", on_joint(knob_on_joint, "front"), "printed_dark", (25, 0, 0), "printed", "The head's.",
             "headjoint", link=2),
        part("hd_bolt", "M5 × 25 bolt", on_joint(bolt_on_joint, "front"), "steel", (25, 0, 0), "bought", "Hex head.",
             "headjoint", link=2),
        part("hd_wash", "Fibre washers", on_joint(washers_on_joint, "front"), "fibre", (0, 0, 0), "bought", "Two.",
             "headjoint", link=2),
        part("hd_insert", "M5 heat-set insert", on_joint(insert_on_joint, "front"), "brass", (0, 0, 0), "bought",
             "In the far cheek.", "headjoint", link=2),
        # the head (link 3)
        part("head", "Head", head_shell, "printed", (0, 0, 0), "printed",
             f"{HEAD_L:.0f} mm, with the head joint's tongue. The bar's top stays open to the air.", "head", link=3),
        part("bar", "Aluminium bar", head_bar, "alu", (0, 0, 40), "bought",
             f"40 × 4 mm flat bar, {BAR[0]:.0f} mm: the strips' heat sink, ≈{pl['rise']:.0f} °C over the room at full.",
             "head", link=3),
        part("head_screws", "M3 × 8 screws", head_screws, "steel", (0, 0, 40), "bought", "The bar into the head's inserts.",
             "head", link=3),
        part("strips", "CCT COB strip", head_strips, "strip", (0, 0, 20), "bought",
             f"Two rows of {STRIP_L:.0f} mm, 24 V, {WPM:g} W/m a white: {pl['w']:.1f} W and ≈{pl['lumens']:.0f} lm at full.",
             "light", link=3),
        part("leds", "LEDs", head_leds, "led", (0, 0, 20), "bought", f"{WARM_K:.0f} K and {COOL_K:.0f} K, CRI 90+.", "light",
             glow=2.0, link=3),
        part("diffuser", "Diffuser", head_diffuser, "diffuser", (0, 0, -30), "bought",
             "1.5 mm opal acrylic, on the lips under the bar.", "head", link=3),
        part("l3_lead", "The head's lead", lambda: lead_link(3), "cable", (0, 0, 0), "bought", "Into the head's back.", "lead",
             link=3),
    ]


PRINTED = {"base": base_shell, "floor": base_floor, "yoke": yoke, "tongue lug": tongue_lug, "fork lug": fork_lug,
           "head": head_shell, "knob": knob}


def printed_count():
    return {"base": 1, "floor": 1, "yoke": 1, "tongue lug": 2, "fork lug": 2, "head": 1, "knob": 3}


PARTS = build_parts()


def build(frames=None):
    """Every part in the world, at the pose."""
    fr = frames or FRAMES
    return {p["key"]: link_to_world(p["fn"](), p["link"], fr) for p in PARTS}


def build_local():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= checks
def checks():
    bad = []
    pl = desk_plan()
    if not pl["reachable"]:
        bad.append(f"pose: {REACH:.0f} mm out and {HEIGHT:.0f} mm up is out of the arms' reach")
        return bad
    w = build()
    # the arm against itself, the base and the desk at the pose
    groups = {"base": ["base", "yoke"], "lower arm": ["l1_tongue", "l1_tube", "l1_fork"],
              "upper arm": ["l2_tongue", "l2_tube", "l2_fork"], "head": ["head", "bar", "diffuser"]}
    gm = {k: union([w[x] for x in v]) for k, v in groups.items()}
    names = list(gm)
    for i, a in enumerate(names):
        for b in names[i + 2:]:
            v = vol(gm[a] ^ gm[b])
            if v > 0.5:
                bad.append(f"pose: the {a} and the {b} run into each other ({v:.0f} mm³)")
    for k in ("lower arm", "upper arm", "head"):
        lo = gm[k].bounding_box()[2]
        if lo < 0:
            bad.append(f"pose: the {k} goes {-lo:.0f} mm into the desk")
    # each joint: the tongue between the cheeks, clear of them, the bolt through
    for name, tongue, fork in (("shoulder", "l1_tongue", "yoke"), ("elbow", "l2_tongue", "l1_fork"),
                               ("head joint", "head", "l2_fork")):
        v = vol(w[tongue] ^ w[fork])
        if v > 0.05:
            bad.append(f"{name}: the tongue runs into the cheeks ({v:.1f} mm³)")
    for k in ("l1_tube", "l2_tube"):
        lug_t, lug_f = (("l1_tongue", "l1_fork") if k == "l1_tube" else ("l2_tongue", "l2_fork"))
        for lug in (lug_t, lug_f):
            v = vol(w[k] ^ w[lug])
            if v > 0.05:
                bad.append(f"the {k[:2]} tube runs into its {lug[3:]} lug ({v:.1f} mm³)")
    # the base's insides
    sh = base_shell() + base_floor()
    inside = {"stripboard": stripboard(), "XIAO": xiao(), "headers": headers(), "FETs": fets(), "buck": buck(),
              "encoder": encoder(), "jack": jack(), "shot": shot()}
    for k, m in inside.items():
        v = vol(sh ^ m)
        if v > (8.0 if k == "jack" else 0.5):
            bad.append(f"base: the {k} runs into it ({v:.1f} mm³)")
    ks = list(inside)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            if {a, b} <= {"stripboard", "XIAO", "headers", "FETs"}:
                continue
            v = vol(inside[a] ^ inside[b])
            if v > 0.05:
                bad.append(f"base: the {a} and the {b} overlap ({v:.2f} mm³)")
    if vol(encoder_knob() ^ yoke()) > 0.05:
        bad.append("base: the knob runs into the yoke")
    if not pl["task_ok"]:
        bad.append(f"light: {pl['lo'] * pl['cap']:.0f} lux at the least over the work area, under {TASK_LUX:g}")
    if pl["margin"] < HOLD_MARGIN:
        bad.append(f"joints: they hold {pl['hold']:.2f} N·m, only {pl['margin']:.1f}× the {max(pl['t_head'], pl['t_elbow'], pl['t_shoulder']):.2f} N·m on the worst")
    if pl["tip"] > 0.8:
        bad.append(f"tipping: the lamp's weight is {pl['cg'] * 1000:.0f} mm forward of the base's centre, {pl['tip'] * 100:.0f} % of "
                   "the way to its edge")
    if pl["cap"] < 1.0:
        bad.append(f"heat: the bar would be {pl['rise']:.0f} °C over the room at full; the firmware caps it at "
                   f"{pl['cap'] * 100:.0f} %")
    if not pl["fits"]:
        bad.append(f"supply: {pl['total_w']:.0f} W is more than a GST40A24 should carry")
    return bad


# ================================================================= specs, viewer
LINKS = {"planner": "desk_planner.html", "guide": "desk_build_guide.html", "viewer": "desk_lamp_viewer.html"}


def grams(m):
    return m.volume() / 1000 * PETG_DENSITY


def specs():
    pl = desk_plan()
    n = printed_count()
    total_g = sum(grams(f()) * n[k] for k, f in PRINTED.items())
    return [
        ("Light", f"Two rows of 24 V CCT COB, {WARM_K:.0f} to {COOL_K:.0f} K, CRI 90+ · {pl['w']:.1f} W · "
                  f"≈{pl['lumens']:.0f} lm at full"),
        ("On the desk", f"≈{pl['under']:.0f} lux under the head at full, {pl['lo']:.0f} at the least over "
                        f"{AREA[0] * 1000:.0f} × {AREA[1] * 1000:.0f} mm"),
        ("Arm", f"Two {ARM_L:.0f} mm arms on 10 mm aluminium tube · the head {REACH:.0f} mm out, {HEIGHT:.0f} mm up · "
                f"joints hold {pl['margin']:.1f}× their load"),
        ("Base", f"{2 * BASE_R:.0f} mm across, {pl['mass']:.0f} g in all · its weight "
                 f"{pl['tip'] * 100:.0f} % of the way to the edge"),
        ("Control", "A knob on the base: turn, push, push and turn · ESPHome over Thread"),
        ("Power", f"A Mean Well {pl['supply']} · {pl['total_w']:.1f} W at full"),
        ("Print", f"≈{total_g:.0f} g PETG solid · no supports"),
    ]


def write_viewer(path):
    pl = desk_plan()
    loc = build_local()
    c, nrm = lens_point()
    model = {
        "pose": {"shoulder": list(SHOULDER), "arm": ARM_L, "a1": round(A1, 2), "a2": round(A2, 2), "tilt": HEAD_TILT},
        "head": {"c": [HEAD_C[0], HEAD_C[1], HEAD_C[2] - HEAD_H / 2 - 1], "len": STRIP_L, "w": HEAD_W - 12},
        "bright": BRIGHT, "cct": CCT, "warm_k": WARM_K, "cool_k": COOL_K, "w": round(pl["w"], 2), "under": round(pl["under"]),
        "views": {"desk": [[-1150, -1750, 950], [0, -300, 260]], "side": [[1500, -250, 350], [0, -230, 260]],
                  "head": [[300, -REACH - 420, 120], [0, -REACH - 30, HEIGHT - 40]],
                  "base": [[260, -260, 200], [0, 0, 40]], "above": [[0, -REACH + 40, 1500], [0, -REACH, 0]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(grams(loc[key]), 1) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "link")}
                              | {"explode": p["ex"], "grams": g, "mesh": v1.mesh_payload(loc[key])})
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*MODEL_JSON*/null" in tpl
    html = tpl.replace("/*MODEL_JSON*/null", json.dumps(model, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__PLANNER_URL__", LINKS["planner"]).replace("__GUIDE_URL__", LINKS["guide"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= previews
COLORS = {"printed": "#ebe8e1", "printed_dark": "#3b3d40", "alu": "#c9ced3", "diffuser": "#f4f3ef", "strip": "#f3e6c4",
          "led": "#ffe6b0", "steel": "#9aa0a6", "steel_dark": "#3a3c3f", "cable": "#2b2b2b", "pcb": "#a9864f",
          "pcb_black": "#1d1f1e", "plastic_black": "#202020", "module": "#2d4a6b", "fet": "#202224", "brass": "#c9a24a",
          "fibre": "#6b4a2f", "shot": "#55585c", "felt": "#4a4a4a", "floor": "#b49a7c", "wallpaint": "#e9e5dd",
          "desk": "#c8a97e", "thing": "#5f7f8f", "paper": "#f7f5ef"}


def render_previews(parts):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    def shot_(name, items, cam, size=(1400, 1050), bg="#eef0ea"):
        pl = pv.Plotter(window_size=size)
        pl.set_background(bg)
        for m, mat in items:
            if not m.is_empty():
                pl.add_mesh(to_pv(m), color=COLORS[mat], smooth_shading=True, split_sharp_edges=True, specular=0.25)
        pl.camera_position = cam
        pl.screenshot(os.path.join(OUT, f"preview_{name}.png"))
        pl.close()
        print(f"  wrote out/preview_{name}.png", file=sys.stderr)

    skip = ("floor_ctx", "legs", "wall")
    scene = [(parts[p["key"]], p["mat"]) for p in PARTS if p["key"] not in skip]
    shot_("desk", scene, [(-900, -1500, 700), (0, -250, 190), (0, 0, 1)], size=(1500, 1000))
    shot_("side", scene, [(1500, -230, 330), (0, -230, 250), (0, 0, 1)], size=(1400, 900))
    cut = box(-200, -200, -10, 200, 200, 200)
    base_items = [(base_shell() - box(0, -200, -10, 200, 200, 200), "printed"), (base_floor(), "printed"),
                  (shot() - box(0, -200, -10, 200, 200, 200), "shot"), (stripboard(), "pcb"), (xiao(), "pcb_black"),
                  (headers(), "plastic_black"), (fets(), "fet"), (buck(), "module"), (encoder(), "steel"),
                  (encoder_knob(), "printed_dark"), (jack(), "plastic_black"), (yoke(), "printed"), (base_wires(), "cable")]
    shot_("base", [(m ^ cut, c) for m, c in base_items], [(330, -170, 260), (0, 0, 25), (0, 0, 1)], size=(1200, 900))
    # an elbow: the fork on the lower tube (coming from +Y), the tongue on the upper tube raised 30°
    joint = [(tongue_lug().rotate((-30, 0, 0)), "printed"), (fork_lug(), "printed"), (knob_on_joint(), "printed_dark"),
             (washers_on_joint(), "fibre"), (bolt_on_joint(), "steel"), (insert_on_joint(), "brass"),
             (tube().rotate((-30, 0, 0)) ^ box(-20, -90, -60, 20, 0, 60), "alu"),
             (tube().translate((0, ARM_L, 0)) ^ box(-20, 0, -20, 20, 90, 20), "alu")]
    shot_("joint", joint, [(-110, -150, 120), (0, 0, 0), (0, 0, 1)], size=(1000, 800))
    hd = [(head_shell(), "printed"), (head_bar(), "alu"), (head_strips(), "strip"), (head_diffuser(), "diffuser"),
          (head_screws(), "steel")]
    shot_("head", hd, [(220, -260, -220), (0, -34, -26), (0, 0, 1)], size=(1300, 800))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG


def petg_config():
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    return M.BAMBU_CONFIG


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def lug_print(m):
    """On its side, a cheek's or the tongue's face on the bed."""
    return flat(m.rotate((0, 90, 0)))


def head_print():
    """The window's face on the bed, the stem standing up. The tongue's boss overhangs its stem: paint-on supports
    under it."""
    return flat(head_shell())


def knob_print():
    return flat(knob().rotate((180, 0, 0)))


def fit_plates():
    """PLA, before the set: a tongue in a fork with its washers, the knob on its bolt, the tube in both sockets."""
    return [("1 Fit check - joint", [("Tongue lug", lug_print(tongue_lug())), ("Fork lug", lug_print(fork_lug())),
                                     ("Knob", knob_print())])]


def petg_plates():
    return [("1 Desk lamp - base", [("Base", flat(base_shell().rotate((180, 0, 0))))]),
            ("2 Desk lamp - floor and joints", [("Floor", flat(base_floor())), ("Yoke", flat(yoke()))]
             + [(f"Tongue lug {k + 1}", lug_print(tongue_lug())) for k in range(2)]
             + [(f"Fork lug {k + 1}", lug_print(fork_lug())) for k in range(2)]
             + [(f"Knob {k + 1}", knob_print()) for k in range(3)]),
            ("3 Desk lamp - head", [("Head", head_print())])]


# ================================================================= planner
STRIPS = [
    {"key": "cct12", "label": "24 V CCT COB, 12 W/m a white", "wpm": 12.0, "lmw": 100.0},
    {"key": "cct8", "label": "24 V CCT COB, 8 W/m a white", "wpm": 8.0, "lmw": 100.0},
    {"key": "cct15", "label": "24 V CCT COB, 15 W/m a white", "wpm": 15.0, "lmw": 95.0},
    {"key": "custom", "label": "Yours", "wpm": 12.0, "lmw": 100.0},
]


def write_planner(path):
    pl = desk_plan()
    plan = {"shoulder": [SHOULDER[1] / 1000, SHOULDER[2] / 1000], "head_c": [HEAD_C[1] / 1000, HEAD_C[2] / 1000],
            "head_h": HEAD_H / 1000, "strip_l": STRIP_L / 1000, "strip_v": STRIP_V, "cut": CUT_DEG, "n_seg": N_SEG,
            "warm_k": WARM_K, "cool_k": COOL_K, "elec_w": ELEC_W, "task_lux": TASK_LUX, "area": list(AREA), "g": G,
            "supplies": [{"name": n, "w": w} for n, w in SUPPLIES], "supply_load": SUPPLY_LOAD,
            "hold": {"knob": KNOB_NM, "k": K_NUT, "mu": MU, "r": R_FACE, "faces": FACES}, "hold_margin": HOLD_MARGIN,
            "heat": {"h": H_AIR, "frac": HEAT_FRAC, "max_rise": MAX_RISE, "bar": [b / 1000 for b in BAR]},
            "mass": MASS, "tube_g_m": TUBE_G_M, "tube_off": 2 * (SOCK_A + 3.0), "base_r": BASE_R / 1000,
            "pins": PINS, "strips": STRIPS,
            "defaults": {"reach": REACH / 1000, "height": HEIGHT / 1000, "arm": ARM_L / 1000, "tilt": HEAD_TILT, "strip": "cct12",
                         "wpm": WPM, "lmw": LM_PER_W, "rows": ROWS, "bright": BRIGHT, "cct": CCT,
                         "base_g": round(MASS["base"]), "head_g": round(MASS["head"], 1)},
            "check": {"under": round(pl["under"], 2), "supply": pl["supply"]}}
    tpl = open(os.path.join(HERE, "desk_planner_template.html")).read()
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


BOM_SECTIONS = (("light", "The head"), ("arm", "The arm"), ("control", "The base and control"), ("power", "Power"))


def write_bom():
    rows = bom_rows()
    n = printed_count()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Desk lamp: bill of materials", "",
          f"Generated by `desk_lamp.py` from `bom.csv` and the model, for {ARM_L:.0f} mm arms.",
          "Prices are rough (US dollars, 2026-12-08).", "",
          "## Printed (PETG)", "", "| Part | Qty | PETG each |", "| --- | ---: | ---: |"]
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
    pl = desk_plan()
    if not pl["reachable"]:
        print("  out of reach", file=sys.stderr)
        return
    print(f"  {ARM_L:.0f} mm arms, the head {REACH:.0f} mm out and {HEIGHT:.0f} mm up: shoulder {pl['a1']:.1f}°, "
          f"upper arm {pl['a2']:.1f}°, the light tilted {HEAD_TILT:g}°", file=sys.stderr)
    print(f"  {pl['w']:.1f} W, ≈{pl['lumens']:.0f} lm; {pl['under']:.0f} lux under the head, {pl['lo']:.0f} to {pl['hi']:.0f} over the "
          f"work area at full; the bar {pl['rise']:.0f} °C over the room", file=sys.stderr)
    print(f"  joints: {pl['t_shoulder']:.2f}, {pl['t_elbow']:.2f}, {pl['t_head']:.3f} N·m on the shoulder, elbow and head, each "
          f"holds {pl['hold']:.2f} ({pl['margin']:.1f}×); {pl['mass']:.0f} g, its weight {pl['cg'] * 1000:.0f} mm forward "
          f"({pl['tip'] * 100:.0f} % to the edge); {pl['supply']}", file=sys.stderr)


if __name__ == "__main__":
    summary()
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    write_viewer(os.path.join(OUT, "desk_lamp_viewer.html"))
    write_planner(os.path.join(OUT, "desk_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "desk_lamp_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(petg_plates(), os.path.join(OUT, "desk_lamp_petg_set.3mf"), petg_config())
    render_previews(build())
    sys.path.insert(0, HERE)            # this folder's build_guide
    sys.modules.pop("build_guide", None)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "desk_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "desk_lamp_viewer.html"))   # last: it lists the print files and BOM this run wrote
