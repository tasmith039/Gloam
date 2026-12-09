"""
Solar path stake - concept model.

A path light with no cable to bury. A small 6 V panel on its lid charges one 18650 cell through a CN3791 solar
charger module. At dusk the XIAO turns the light on and goes back to deep sleep with the light's pin held on, so the
light glows for hours while the XIAO draws microamps. Six warm-white LEDs on a ring of 5 V strip face out under a
hood, which hides them and throws the light down onto the path. Home Assistant sees the battery, the panel and the
light through ESPHome over Thread, each time the stake wakes to report.

The light runs straight from the cell, without a boost converter, through one resistor that sets how bright it
glows. That keeps it simple and cheap on power, but the glow dims a little as the cell runs down.

Printed (ASA; PLA first to check the fits):
  tub        - the head's box, floor down. Holds the cell's holder, the charger module and the stripboard. Four
               corner posts take the lid's screws in heat-set inserts.
  lid        - flat, with a lip the panel is bedded in on silicone. The lip is open at the corners so rain runs off,
               and the lid's four screws sit there. Prints plate down.
  hood       - screws up under the tub's floor. Its skirt hides the LEDs; its core carries the strip and takes the post.
               Prints upside down, its plate on the bed.
  post       - a 25 mm tube.
  spike      - a cross of fins with a socket for the post; pushed into the ground. Prints socket down.
Bought: a 6 V panel, a CN3791 charger module, a protected 18650 and its holder, the XIAO, one IRLB8721 MOSFET, a few
resistors, stripboard, 5 V 2835 LED strip. See bom.csv.

Parametric: the panel and the post.
    ../../.venv/bin/python solar_stake.py                  # a 1 W panel, a 240 mm post
    ../../.venv/bin/python solar_stake.py --panel 2        # a 2 W panel: a bigger head, more winter margin
    ../../.venv/bin/python solar_stake.py --post 180       # a shorter stake
    ../../.venv/bin/python solar_stake.py --quick          # checks only

Frames: "head": the tub's floor underside at z = 0, X along the head's long side, Y across it, the post's axis at
x = y = 0. The lid is above, the hood below. "world": Z up, the ground at z = 0, the stake at the origin, a path along
X at +Y. The head goes up at head_to_world(), which only lifts it.

Run:   ../../.venv/bin/python solar_stake.py  ->  out/solar_stake_viewer.html, out/solar_planner.html,
       out/solar_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
import spotlight_v2 as v2  # noqa: E402  the heat-set insert's hole
from spotlight import box, poly  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the panel
# 6 V epoxy panels: the CN3791 module sold "for 6 V panels" tracks about 6 V, so the panel must be a 6 V one.
PANELS = {
    "1": {"w": 1.0, "size": (110.0, 60.0, 2.5), "label": "6 V 1 W, 110 × 60 mm"},
    "2": {"w": 2.0, "size": (136.0, 110.0, 2.8), "label": "6 V 2 W, 136 × 110 mm"},
}
PANEL_KEY = _arg("--panel", "1")
PANEL = PANELS[PANEL_KEY]
PL, PW, PT = PANEL["size"]
PANEL_W = PANEL["w"]
PANEL_VOC = 7.2                    # a 6 V panel's open-circuit voltage, near enough

# ================================================================= the head (head frame)
FRAME = 7.5                        # the lid past the panel, all round
HL, HW = PL + 2 * FRAME, PW + 2 * FRAME
R_OUT = 6.0
WALL, FLOOR = 2.6, 3.0
IX, IY = HL / 2 - WALL, HW / 2 - WALL           # the cavity's half sizes
IH = 24.0
RIM_Z = FLOOR + IH
LID_T = 3.0
TOP_Z = RIM_Z + LID_T
PANEL_FIT = 0.4                    # each side, the panel in its lip
LIP_W, LIP_H = 2.2, 2.0
BED_T = 1.0                        # the panel's silicone bed
CORNER_IN = 4.0
CORNERS = [(sx * (HL / 2 - CORNER_IN), sy * (HW / 2 - CORNER_IN)) for sx in (-1, 1) for sy in (-1, 1)]
CORNER_R = 5.0
INSERT_D = v2.INSERT_D             # M3 heat-set inserts, as V2's
INSERT_DEPTH = 7.0
PANEL_HOLE = (PL / 2 - 14.0, 0.0, 6.0)          # x, y, diameter: the panel's lead, under the panel
LEAD_HOLE_D = 7.0                  # the strip's lead, up through the floor at the centre

# the hood, under the floor
PLATE_T = 2.5
SKIRT_T, SKIRT_H = 2.4, 30.0
CORE_R, CORE_L = 16.0, 36.0
BAND = (6.0, 14.0)                 # the strip's groove, this far under the plate
GROOVE = 0.5
BORE_R = 3.2
HOOD_SCREWS = [(-11.0, 0.0), (11.0, 0.0)]       # M3 from inside the tub, down into inserts in the core

# the post and the spike (world)
POST_D, POST_T = 25.0, 2.4
POST_L = _arg("--post", 240.0)
SOCKET_FIT = 0.2                   # each side
SOCKET_D = 20.0                    # the post goes this far into the core and into the spike
COLLAR_R = 17.0
COLLAR_Z = (-5.0, 23.0)            # the spike's collar, set 5 mm into the ground
SPIKE_L = 150.0                    # fins below the collar
FIN_T = 3.0

# heights (world)
POST_Z0 = COLLAR_Z[1] - SOCKET_D
POST_Z1 = POST_Z0 + POST_L
CORE_Z0 = POST_Z1 - SOCKET_D        # the core's bottom
HEAD_Z0 = CORE_Z0 + CORE_L + PLATE_T   # the tub's floor underside
LED_Z = HEAD_Z0 - PLATE_T - sum(BAND) / 2

# what's inside, in the head frame
BOARD = (46.0, 20.0, 1.6)          # stripboard, 18 x 8 holes
BOARD_XY = (-IX + 7.5, -IY + 2.5)  # its -x, -y corner
BOARD_Z0 = FLOOR + 4.0
BOARD_POSTS = [(BOARD_XY[0] + 4.0, BOARD_XY[1] + 16.0), (BOARD_XY[0] + 26.0, BOARD_XY[1] + 4.0)]
XIAO = (21.0, 17.8, 1.0)
XIAO_X1 = BOARD_XY[0] + BOARD[0] - 0.8     # the XIAO at the board's +x end, its USB-C facing +x
XIAO_Z0 = BOARD_Z0 + BOARD[2] + 2.5
USB = (7.4, 8.94, 3.2)
USB_OVER = 1.2
CHARGER = (40.0, 26.0, 1.6)        # a CN3791 module for 6 V panels: measure yours
CHARGER_XY = (IX - 7.5 - CHARGER[0], -IY + 2.5)
CHARGER_Z0 = FLOOR + 1.0           # on foam tape
HOLDER = (77.5, 21.0)              # a one-cell 18650 holder with wire leads
HOLDER_XY = (-HOLDER[0] / 2, IY - 1.5 - HOLDER[1])
CELL_L, CELL_D = 69.0, 18.6
CELL_Z = FLOOR + 2.0 + CELL_D / 2 + 0.3

# the light
LEDS = 6                           # 2835s on 5 V strip, 60 a metre: six go once round the core
LED_PITCH = 1000.0 / 60
STRIP_W, STRIP_T = 8.0, 1.6

# ================================================================= the garden (world)
PATH_Y = (140.0, 1040.0)           # the path's edges
STAKES_X = [-1700.0, 0.0, 1700.0]  # three along the path; the one at 0 is the detailed one


# ================================================================= helpers
def rrect(L, W, r):
    return CrossSection.square((L - 2 * r, W - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG, r1=None):
    return Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, circular_segments=seg).translate((x, y, z0))


def xcyl(r, x0, x1, y, z, seg=32):
    return Manifold.cylinder(x1 - x0, r, circular_segments=seg).rotate((0, 90, 0)).translate((x0, y, z))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if ms else Manifold()


def compose(ms):
    """Pieces that only touch or overlap a little, for the scene: no boolean, just one mesh."""
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.compose(ms) if ms else Manifold()


def bx(x0, y0, z0, x1, y1, z1):
    """A box from two opposite corners, either way round."""
    return box(min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1))


def rod(a, b, r, seg=8):
    """A round bar from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    m = Manifold.cylinder(L, r, circular_segments=seg)
    yaw = math.degrees(math.atan2(d[1], d[0]))
    pitch = math.degrees(math.acos(max(-1.0, min(1.0, d[2] / L))))
    return m.rotate((0, pitch, 0)).rotate((0, 0, yaw)).translate(tuple(a))


def path(pts, r=1.4, seg=10):
    return compose([rod(a, b, r, seg) for a, b in zip(pts, pts[1:])] + [Manifold.sphere(r, seg).translate(p) for p in pts[1:-1]])


# ================================================================= the head
def outline(inset=0.0):
    return rrect(HL - 2 * inset, HW - 2 * inset, max(0.5, R_OUT - inset))


def tub():
    """Print it floor down. Four corner posts take the lid's inserts; the floor has the strip lead's hole at the centre
    and the hood's two screw holes beside it."""
    m = slab(outline(), 0, RIM_Z) - slab(outline(WALL), FLOOR, RIM_Z + 1)
    posts = [cyl(CORNER_R, FLOOR - 0.01, RIM_Z, x, y, 32) for x, y in CORNERS]
    standoffs = [cyl(2.5, FLOOR - 0.01, BOARD_Z0, x, y, 32) for x, y in BOARD_POSTS]
    stops = [box(HOLDER_XY[0] + x - 1.5, HOLDER_XY[1] - 1.5, FLOOR - 0.01, HOLDER_XY[0] + x + 1.5, HOLDER_XY[1] + 0.01,
                 FLOOR + 3.0) for x in (8.0, HOLDER[0] - 8.0)]
    m = m + union(posts + standoffs + stops)
    m = m ^ slab(outline(), -1, RIM_Z)                  # the posts stay inside the walls' rounded corners
    cuts = [cyl(INSERT_D / 2, RIM_Z - INSERT_DEPTH, RIM_Z + 1, x, y, 32) for x, y in CORNERS]
    cuts += [cyl(0.8, FLOOR + 0.6, BOARD_Z0 + 1, x, y, 16) for x, y in BOARD_POSTS]
    cuts.append(cyl(LEAD_HOLE_D / 2, -1, FLOOR + 1, 0, 0, 32))
    cuts += [cyl(1.7, -1, FLOOR + 1, x, y, 24) for x, y in HOOD_SCREWS]
    return m - union(cuts)


def lid():
    """Print it plate down. The panel sits in the lip on a bed of silicone; the lip is open at the corners, where the
    lid's screws go, so water runs off."""
    m = slab(outline(), RIM_Z, TOP_Z)
    a = PANEL_FIT
    lip = slab(rrect(PL + 2 * (a + LIP_W), PW + 2 * (a + LIP_W), 2.0) - rrect(PL + 2 * a, PW + 2 * a, 0.8),
               TOP_Z - 0.01, TOP_Z + LIP_H)
    gaps = [bx(sx * (PL / 2 - 6.0), sy * (PW / 2 - 6.0), TOP_Z - 1, sx * HL, sy * HW, TOP_Z + LIP_H + 1)
            for sx in (-1, 1) for sy in (-1, 1)]
    m = m + (lip - union(gaps))
    holes = [cyl(1.7, RIM_Z - 1, TOP_Z + 1, x, y, 24) for x, y in CORNERS]
    holes.append(cyl(PANEL_HOLE[2] / 2, RIM_Z - 1, TOP_Z + 1, PANEL_HOLE[0], PANEL_HOLE[1], 24))
    return m - union(holes)


def hood():
    """Print it upside down, its plate on the bed. The skirt hides the LEDs; the strip goes round the core's groove,
    its lead in through a hole at the groove and up the core's bore into the tub. The post goes into the socket in the
    core's foot."""
    z_p = -PLATE_T
    z_c = z_p - CORE_L
    m = slab(outline(), z_p, 0) + slab(outline() - outline(SKIRT_T), z_p - SKIRT_H, z_p + 0.01)
    m = m + cyl(CORE_R, z_c, z_p + 0.01, seg=64)
    band = cyl(CORE_R + 1, z_p - BAND[1], z_p - BAND[0], seg=64) - cyl(CORE_R - GROOVE, z_p - BAND[1] - 1, z_p - BAND[0] + 1, seg=64)
    cuts = [band, cyl(BORE_R, z_p - BAND[1], 1, seg=24)]
    cuts.append(xcyl(2.0, 0, CORE_R + 1, 0, z_p - sum(BAND) / 2, 16))          # the strip's lead into the bore
    sock_r = POST_D / 2 + SOCKET_FIT
    cuts.append(cyl(sock_r, z_c - 1, z_c + SOCKET_D, seg=64))
    cuts.append(cyl(sock_r + 1.0, z_c - 0.01, z_c + 1.0, seg=64, r1=sock_r))    # a lead-in chamfer
    cuts += [cyl(INSERT_D / 2, -INSERT_DEPTH, 1, x, y, 32) for x, y in HOOD_SCREWS]
    cuts.append(xcyl(1.25, -CORE_R - 1, -sock_r + 0.5, 0, z_c + SOCKET_D / 2, 16))   # the locking screw's pilot
    return m - union(cuts)


# ================================================================= the post and the spike (world)
def post():
    return cyl(POST_D / 2, POST_Z0, POST_Z1, seg=64) - cyl(POST_D / 2 - POST_T, POST_Z0 - 1, POST_Z1 + 1, seg=64)


def spike():
    """Pushed into the ground. A cross of fins under a collar with the post's socket; the socket's floor is a cone, so
    it prints socket down with no bridge, and a drain lets rain that runs down the post out between the fins."""
    z0 = COLLAR_Z[0]
    tip = z0 - SPIKE_L
    m = cyl(COLLAR_R, z0, COLLAR_Z[1], seg=64)
    fin = poly([(-COLLAR_R + 1, z0 + 1), (COLLAR_R - 1, z0 + 1), (COLLAR_R - 3, z0 - 25), (2.0, tip + 6), (0, tip),
                (-2.0, tip + 6), (-COLLAR_R + 3, z0 - 25)])
    fin = fin.extrude(FIN_T).translate((0, 0, -FIN_T / 2)).rotate((90, 0, 0))
    m = m + fin + fin.rotate((0, 0, 90)) + cyl(0.8, tip + 8, z0 + 1, r1=5.0)     # the spine
    r = POST_D / 2 + SOCKET_FIT
    z1 = COLLAR_Z[1]
    zs = z1 - SOCKET_D
    m = m - cyl(r, zs, z1 + 1, seg=64) - cyl(0.01, zs - r, zs + 0.01, seg=64, r1=r)
    m = m - cyl(r + 1.0, z1 - 1.0, z1 + 0.01, seg=64, r1=r)
    drain = cyl(1.5, z0 - 14, zs, seg=16) + xcyl(1.5, 0, 9, 0, z0 - 12.5, 16).rotate((0, 0, 45))
    return m - drain


# ================================================================= inside (head frame)
def stripboard():
    x0, y0 = BOARD_XY
    return box(x0, y0, BOARD_Z0, x0 + BOARD[0], y0 + BOARD[1], BOARD_Z0 + BOARD[2]) - \
        union([cyl(1.1, BOARD_Z0 - 1, BOARD_Z0 + 3, x, y, 16) for x, y in BOARD_POSTS])


def board_cy():
    return BOARD_XY[1] + BOARD[1] / 2


def xiao():
    z, yc = XIAO_Z0, board_cy()
    x1 = XIAO_X1
    pcb = box(x1 - XIAO[0], yc - XIAO[1] / 2, z, x1, yc + XIAO[1] / 2, z + XIAO[2])
    can = box(x1 - 19.0, yc - 6.5, z + XIAO[2], x1 - 8.5, yc + 6.5, z + XIAO[2] + 2.2)
    return pcb + can


def xiao_usb():
    x1 = XIAO_X1 + USB_OVER
    zc = XIAO_Z0 + XIAO[2] + USB[2] / 2
    yc = board_cy()
    return box(x1 - USB[0], yc - USB[1] / 2, zc - USB[2] / 2, x1, yc + USB[1] / 2, zc + USB[2] / 2)


def xiao_headers():
    z, yc = BOARD_Z0 + BOARD[2], board_cy()
    return union([box(XIAO_X1 - 19.8, yc + s * 7.62 - 1.25, z, XIAO_X1 - 2.0, yc + s * 7.62 + 1.25, XIAO_Z0) for s in (-1, 1)])


FET_X = BOARD_XY[0] + 3.0           # the TO-220's legs end, lying flat, its tab toward +x


def fet():
    z, yc = BOARD_Z0 + BOARD[2], board_cy()
    x = FET_X + 3.0
    out = [box(x, yc - 5.1, z, x + 9.2, yc + 5.1, z + 4.5), box(x + 9.2, yc - 5.1, z, x + 15.6, yc + 5.1, z + 1.3)]
    out += [box(x - 3.0, yc - 3.2 + 2.54 * k, z, x + 0.01, yc - 2.6 + 2.54 * k, z + 0.6) for k in range(3)]
    return union(out)


def small_parts():
    """The resistors standing up, and the two capacitors, along the board's long edges."""
    z = BOARD_Z0 + BOARD[2]
    y0, y1 = BOARD_XY[1] + 1.4, BOARD_XY[1] + BOARD[1] - 1.4
    x0 = BOARD_XY[0]
    res = [(x0 + 2.5, y1), (x0 + 5.1, y1), (x0 + 7.7, y1), (x0 + 10.3, y1), (x0 + 12.9, y1), (x0 + 2.5, y0),
           (x0 + 5.1, y0), (x0 + 7.7, y0)]
    out = [box(x - 1.0, y - 1.0, z, x + 1.0, y + 1.0, z + 5.5) for x, y in res]
    out += [box(x - 1.3, y - 0.8, z, x + 1.3, y + 0.8, z + 4.0) for x, y in ((x0 + 16.0, y1), (x0 + 11.0, y0))]
    return union(out)


def charger():
    x0, y0 = CHARGER_XY
    z = CHARGER_Z0
    L, W, T = CHARGER
    pcb = box(x0, y0, z, x0 + L, y0 + W, z + T)
    zt = z + T
    parts = [box(x0 + 14, y0 + 8, zt, x0 + 22, y0 + 16, zt + 4.5),           # the inductor
             box(x0 + 24, y0 + 9, zt, x0 + 29, y0 + 14, zt + 1.3),           # the CN3791
             box(x0 + 31, y0 + 4, zt, x0 + 35, y0 + 12, zt + 2.0),           # the sense resistor and diode
             box(x0 + 4, y0 + 4, zt, x0 + 11, y0 + 10, zt + 5.0),            # capacitors
             box(x0 + 4, y0 + 15, zt, x0 + 11, y0 + 22, zt + 5.0)]
    return pcb + union(parts)


def holder():
    x0, y0 = HOLDER_XY
    x1, w, yc = x0 + HOLDER[0], HOLDER[1] / 2, HOLDER_XY[1] + HOLDER[1] / 2
    z = FLOOR
    base = box(x0, yc - w, z, x1, yc + w, z + 2.0)
    sides = union([bx(x0, yc + s * w, z, x1, yc + s * (w - 1.2), z + 12.0) for s in (-1, 1)])
    ends = union([box(x, yc - w, z, x + 2.2, yc + w, z + 19.0) for x in (x0, x1 - 2.2)])
    cradle = xcyl(CELL_D / 2 + 0.4, x0 + 2.2, x1 - 2.2, yc, CELL_Z, 48)
    return (base + sides + ends) - cradle


def cell():
    x0 = HOLDER_XY[0] + (HOLDER[0] - CELL_L) / 2
    return xcyl(CELL_D / 2, x0, x0 + CELL_L, HOLDER_XY[1] + HOLDER[1] / 2, CELL_Z, 48)


def wires_inside():
    """The cell's leads to the charger and the board, the panel's lead down from the lid, the strip's lead up from the
    hood."""
    zb = BOARD_Z0 + BOARD[2] + 0.8
    hx0, hy = HOLDER_XY[0], HOLDER_XY[1] + HOLDER[1] / 2
    cx0, cy0 = CHARGER_XY
    zc = CHARGER_Z0 + CHARGER[2] + 0.5
    cell_lead = [(hx0 + 1, hy, FLOOR + 3.0), (hx0 - 4, hy - 4, FLOOR + 3.0), (hx0 - 4, 2.0, FLOOR + 3.0),
                 (cx0 + 2.0, 2.0, FLOOR + 3.0), (cx0 + 2.0, cy0 + 20.0, zc)]
    batt = [(cx0 + 2.0, 2.0, FLOOR + 3.0), (BOARD_XY[0] + 10.0, 2.0, FLOOR + 3.0),
            (BOARD_XY[0] + 10.0, BOARD_XY[1] + BOARD[1] - 2.0, zb)]
    px, py, _ = PANEL_HOLE
    panel_lead = [(px, py, RIM_Z + 0.5), (px, py, RIM_Z - 6), (px, -3.0, FLOOR + 8.0), (cx0 + L_IN(), cy0 + 22.0, zc)]
    strip_lead = [(0.0, 0.0, FLOOR - 0.5), (0.0, 0.0, FLOOR + 3.0), (-4.0, -4.0, FLOOR + 4.0),
                  (BOARD_XY[0] + 22.0, BOARD_XY[1] + BOARD[1] - 3.0, zb)]
    return compose([path(p, 0.7) for p in (cell_lead, batt, panel_lead, strip_lead)])


def L_IN():
    return CHARGER[0] - 4.0


def lid_screws():
    return union([cyl(2.85, TOP_Z, TOP_Z + 1.65, x, y, 24) + cyl(1.5, RIM_Z - 7, TOP_Z, x, y, 16) for x, y in CORNERS])


def lid_inserts():
    return union([cyl(INSERT_D / 2 + 0.3, RIM_Z - 5.7, RIM_Z, x, y, 24) - cyl(1.5, RIM_Z - 6, RIM_Z + 1, x, y, 16)
                  for x, y in CORNERS])


def hood_inserts():
    return union([cyl(INSERT_D / 2 + 0.3, -5.7, 0, x, y, 24) - cyl(1.5, -6, 1, x, y, 16) for x, y in HOOD_SCREWS])


def hood_screws():
    """M3 x 10 from inside the tub, through the floor, into the core's inserts."""
    return union([cyl(2.85, FLOOR, FLOOR + 1.65, x, y, 24) + cyl(1.5, -7, FLOOR, x, y, 16) for x, y in HOOD_SCREWS])


def board_screws():
    z = BOARD_Z0 + BOARD[2]
    return union([cyl(1.9, z, z + 1.3, x, y, 16) for x, y in BOARD_POSTS])


# ================================================================= the light and the panel (head frame)
def strip_ring():
    z_p = -PLATE_T
    r0 = CORE_R - GROOVE
    return cyl(r0 + 0.3, z_p - BAND[0] - 1 - STRIP_W, z_p - BAND[0] - 1, seg=64) - \
        cyl(r0 - 0.01, z_p - BAND[1] - 1, z_p + 1, seg=64)


def leds():
    """The six 2835s' lit faces, facing out."""
    z = -PLATE_T - sum(BAND) / 2
    r = CORE_R - GROOVE + 0.3
    out = []
    for k in range(LEDS):
        a = 360.0 * (k + 0.5) / LEDS
        out.append(box(r, -1.75, z - 1.4, r + 0.8, 1.75, z + 1.4).rotate((0, 0, a)))
    return union(out)


def panel():
    z = TOP_Z + BED_T
    body = box(-PL / 2, -PW / 2, z, PL / 2, PW / 2, z + PT)
    return body


def panel_cells():
    """The cells' grid lines on the panel's face, for the look of it."""
    z = TOP_Z + BED_T + PT
    n = max(2, round(PL / 18))
    out = [box(-PL / 2 + 3 + k * (PL - 6) / n - 0.4, -PW / 2 + 3, z - 0.05, -PL / 2 + 3 + k * (PL - 6) / n + 0.4, PW / 2 - 3, z + 0.1)
           for k in range(1, n)]
    out.append(box(-PL / 2 + 3, -0.4, z - 0.05, PL / 2 - 3, 0.4, z + 0.1))
    return union(out)


def bedding():
    """The silicone the panel sits in."""
    return box(-PL / 2 + 1, -PW / 2 + 1, TOP_Z, PL / 2 - 1, PW / 2 - 1, TOP_Z + BED_T)


def lock_screw():
    """An M3 self-tapper through the core's side into the post, so the head can't be lifted off by accident."""
    z = -PLATE_T - CORE_L + SOCKET_D / 2
    return xcyl(1.5, -CORE_R, -POST_D / 2 + POST_T + 0.5, 0, z, 16) + xcyl(2.85, -CORE_R - 1.65, -CORE_R, 0, z, 24)


# ================================================================= the garden (world)
def head_to_world(m):
    return m.translate((0, 0, HEAD_Z0))


def ground():
    lawn = [box(-3200, -2400, -40, 3200, -700, 0), box(-3200, PATH_Y[1] + 20, -40, 3200, 2400, 0)]
    return compose(lawn)


def bed():
    """Mulch between the lawn and the path, where the stakes go."""
    return box(-3200, -700, -40, 3200, PATH_Y[0] - 20, -4)


def pavers():
    out = []
    w, d, gap = 590.0, 440.0, 12.0
    y = PATH_Y[0]
    row = 0
    while y + d <= PATH_Y[1] + 1:
        x = -3200.0 + (row % 2) * w / 2
        while x < 3200:
            out.append(box(max(x, -3200), y, -40, min(x + w - gap, 3200), y + d - gap, 18))
            x += w
        y += d + gap / 2
        row += 1
    return compose(out)


def edging():
    out = []
    x = -3200.0
    while x < 3200:
        out.append(box(x, PATH_Y[0] - 20, -60, min(x + 215, 3200), PATH_Y[0] - 2, 30))
        x += 220
    return compose(out)


PLANTS = [(-2400, -420, 230, 200), (-900, -470, 260, 230), (-450, -330, 160, 150), (850, -450, 240, 210),
          (1250, -300, 150, 140), (2500, -430, 250, 220), (-3000, -500, 200, 180)]


def plants():
    out = []
    for x, y, r, h in PLANTS:
        out.append(Manifold.sphere(1.0, 32).scale((r, r * 0.9, h)).translate((x, y, h * 0.55)))
    return compose(out)


def exterior():
    """A whole stake, outside only: the other stakes along the path."""
    head = head_to_world(compose([tub(), lid(), hood(), panel(), strip_ring()]))
    return compose([head, post(), spike()])


def other_stakes():
    one = exterior()
    return compose([one.translate((x, 0, 0)) for x in STAKES_X if x != 0])


def other_leds():
    one = head_to_world(leds())
    return compose([one.translate((x, 0, 0)) for x in STAKES_X if x != 0])


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0):
    return v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)


def H(fn):
    return lambda: head_to_world(fn())


def build_parts():
    pl = power_plan()
    P = [
        part("ground", "Lawn", ground, "lawn", (0, 0, 0), "context", "Lawn."),
        part("bed", "Bed", bed, "mulch", (0, 0, 0), "context", "A bed of mulch beside the path."),
        part("pavers", "Path", pavers, "paver", (0, 0, 0), "context", "The path."),
        part("edging", "Edging", edging, "brick", (0, 0, 0), "context", "Brick edging."),
        part("plants", "Plants", plants, "foliage", (0, 0, 0), "context", "Low shrubs."),
        part("others", "More stakes", other_stakes, "printed", (0, 0, 0), "context", "The next stakes along the path."),
        part("others_leds", "Their LEDs", other_leds, "led", (0, 0, 0), "context", "Their LEDs.", glow=2.0),

        part("tub", "Tub", H(tub), "printed", (0, 0, 0), "printed",
             "The head's box. Holds the cell's holder, the charger module and the stripboard; four corner posts take "
             "the lid's inserts. Print floor down.", "tub"),
        part("lid", "Lid", H(lid), "printed", (0, 0, 70), "printed",
             "The panel sits in its lip on silicone; the lip is open at the corners so rain runs off. Four M3 screws "
             "into the tub's corner posts, over a foam gasket. Print plate down.", "lid"),
        part("hood", "Hood", H(hood), "printed", (0, 0, -45), "printed",
             "Screws up under the tub. Its skirt hides the LEDs and its white inside throws their light down; its core "
             "carries the strip and takes the post. Print it upside down.", "hood"),
        part("post", "Post", post, "printed", (0, 0, -90), "printed",
             f"A {POST_D:.0f} mm tube, {POST_L:.0f} mm long, {SOCKET_D:.0f} mm into the hood and the spike. Print upright, "
             "with a brim.", "post"),
        part("spike", "Spike", spike, "printed", (0, 0, -140), "printed",
             "A cross of fins under a collar with the post's socket. Push it in; in hard ground, open a hole with a "
             "screwdriver first. Print socket down.", "spike"),
        part("panel", "Solar panel", H(panel), "panel", (0, 0, 110), "bought",
             f"{PANEL['label']}, bedded in silicone in the lid's lip. ≈{pl['harvest']:.0f} mAh into the cell on a "
             f"day of {SUN_H:g} sun hours.", "panel"),
        part("panel_lines", "Panel cells", H(panel_cells), "panel_line", (0, 0, 110), "bought", "The panel's cells.", "panel"),
        part("bedding", "Silicone bed", H(bedding), "silicone", (0, 0, 90), "bought",
             "Neutral-cure silicone under the panel and round its edge. It seals the lead's hole.", "panel"),
        part("lid_screws", "M3 × 10 screws", H(lid_screws), "steel", (0, 0, 70), "bought",
             "Stainless button heads, at the lid's corners.", "lid"),
        part("inserts", "M3 heat-set inserts", H(lambda: lid_inserts() + hood_inserts()), "brass", (0, 0, 0), "bought",
             "Four in the tub's corner posts, two in the hood's core.", "tub"),
        part("hood_screws", "Hood screws", H(hood_screws), "steel", (0, 0, 25), "bought",
             "Two M3 × 10, from inside the tub down into the hood's core.", "hood"),
        part("lock_screw", "Locking screw", H(lock_screw), "steel", (0, 0, -45), "bought",
             "An M3 × 8 self-tapper through the core's side into the post.", "hood"),
        part("strip", "LED strip", H(strip_ring), "strip", (0, 0, -45), "bought",
             f"{LEDS} LEDs of 5 V 2835 strip, 60 a metre, once round the core's groove.", "light"),
        part("leds", "LEDs", H(leds), "led", (0, 0, -45), "bought",
             f"Warm white. They glow at ≈{pl['glow_ma']:.0f} mA from the cell, ≈{pl['lumens']:.0f} lm, set by one "
             f"{R_SET:g} Ω resistor.", "light", glow=2.0),
        part("stripboard", "Stripboard", H(stripboard), "pcb_strip", (0, 0, 25), "made",
             f"{BOARD[0]:.0f} × {BOARD[1]:.0f} mm: the XIAO on its pins, the light's MOSFET, its resistor, and the two "
             "dividers for the cell and the panel. Two M2 screws to the posts.", "board"),
        part("xiao", "XIAO ESP32-C6", H(lambda: xiao() + xiao_usb()), "pcb_black", (0, 0, 25), "bought",
             "Asleep nearly all the time: wakes every 15 minutes in the day to look for dusk.", "board"),
        part("headers", "Header pins", H(xiao_headers), "nylon", (0, 0, 25), "bought", "The XIAO's pins.", "board"),
        part("fet", "IRLB8721", H(fet), "fet", (0, 0, 25), "bought",
             "Switches the strip's ground. Its gate pin stays held on through deep sleep while the light glows.",
             "board"),
        part("small_parts", "Resistors and capacitors", H(small_parts), "resistor", (0, 0, 25), "bought",
             f"100 Ω gate resistor, 100 k pull-down, the {R_SET:g} Ω light resistor, 1 M + 1 M for the cell, 1 M + "
             "220 k for the panel, two 100 nF.", "board"),
        part("board_screws", "M2 × 6 screws", H(board_screws), "steel", (0, 0, 25), "bought", "Self-tapping.", "board"),
        part("charger", "CN3791 solar charger", H(charger), "module", (0, 0, 25), "bought",
             "A charger module for 6 V panels: it holds the panel near its best voltage and charges the cell to "
             "4.2 V. On foam tape.", "charger"),
        part("holder", "18650 holder", H(holder), "holder", (0, 0, 25), "bought",
             "One cell, wire leads. On foam tape, between two stops.", "cell"),
        part("cell", "18650 cell, protected", H(cell), "cell", (0, 0, 40), "bought",
             f"{CELL_MAH:.0f} mAh with its own protection board. ≈{pl['nights']:.0f} nights of glow on a full "
             "charge with no sun at all.", "cell"),
        part("wires", "Wires inside", H(wires_inside), "cable", (0, 0, 25), "bought",
             "The cell's leads, the panel's lead from the lid, the strip's lead up from the hood.", "board"),
    ]
    return P


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= the power budget (the planner's sums, in Python)
CELL_MAH = 3000.0       # a protected 18650
USABLE = 0.85           # down to the protection's cut-off, and the cell ageing
CELL_V = 3.7            # its voltage through most of a night, and while it charges
HARVEST_EFF = 0.65      # of the panel's rating, into the cell: its heat, dirt and angle, and the charger
SUN_H = 1.5             # sun hours on a flat panel: a winter day around 40 to 45° N. The planner takes yours
NIGHT_H = 15.0          # a winter night, dusk to dawn
GLOW_H = 5.0            # it glows this long from dusk
R_LED = 150.0           # the strip's own resistor beside each LED (marked 151)
R_SET = 10.0            # the resistor on the board that sets the glow
LED_VF = 2.7            # a warm-white 2835 at a few mA
LM_PER_W = 130.0        # a warm-white 2835 at a few mA: check the datasheet
CHECK_MIN = 15.0        # in the day it wakes this often to look for dusk
CHECK_S = 0.8           # and is awake this long, without the radio
CHECK_MA = 35.0         # booting, no radio: an estimate
NIGHT_CHECK_H = 1.0     # after the glow, it wakes this often to look for the morning
REPORT_H = 6.0          # in the day it reports this often; it also reports at dusk, when the glow ends, and at dawn
REPORT_S = 15.0         # joining Thread and reporting
AWAKE_MA = 70.0         # the XIAO awake with Thread's radio on: an estimate, measure yours
SLEEP_UA = [            # asleep, all day
    ("XIAO ESP32-C6 in deep sleep (Seeed's figure)", 15.0),
    ("the cell's divider, 1 MΩ + 1 MΩ", 1.9),
    ("the cell's protection board", 3.0),
    ("the charger module, from the cell in the dark (a guess)", 8.0),
]
DUSK_V = 1.5            # the panel under this, twice running, is dusk
DAWN_V = 3.0            # and over this is morning
LOW_V = 3.45            # the cell under this at dusk: no glow tonight
PANEL_DIV = (1.0e6, 220e3)
PINS = {"battery": "D0", "panel": "D1", "light": "D2"}


def glow_ma(v=CELL_V, r_set=R_SET, r_led=R_LED, n=LEDS, vf=LED_VF):
    """Each LED and its own resistor share R_SET with the others: I = (V - Vf) / (R_led + n R_set) each."""
    return n * max(0.0, v - vf) / (r_led + n * r_set) * 1000


def power_plan(sun_h=SUN_H, glow_h=GLOW_H, panel_w=PANEL_W, night_h=NIGHT_H):
    g = glow_ma()
    day_h = 24 - night_h
    wake = CHECK_S * CHECK_MA / 3600
    sleep_ua = sum(v for _, v in SLEEP_UA)
    day = {
        "glow": glow_h * g,
        "checks": day_h * 60 / CHECK_MIN * wake + max(0.0, night_h - glow_h) / NIGHT_CHECK_H * wake,
        "reports": (3 + day_h / REPORT_H) * REPORT_S * AWAKE_MA / 3600,
        "sleep": sleep_ua / 1000 * 24,
    }
    total = sum(day.values())
    harvest = panel_w * sun_h * HARVEST_EFF / CELL_V * 1000
    store = CELL_MAH * USABLE
    return {"glow_ma": g, "glow_lo": glow_ma(3.4), "glow_hi": glow_ma(4.15), "lumens": g / 1000 * LED_VF * LM_PER_W,
            "sleep_ua": sleep_ua, "day": day, "mah_day": total, "harvest": harvest, "balance": harvest - total,
            "nights": store / total, "pays_h": max(0.0, harvest - (total - day["glow"])) / g,
            "charge_ma": panel_w * HARVEST_EFF / CELL_V * 1000, "refill_days": store / max(harvest - total, 1e-9)}


# ================================================================= the firmware's day (packages/solar_stake.h, in Python)
DAY, GLOW, NIGHT = 0, 1, 2
PHASES = {DAY: "day", GLOW: "glowing", NIGHT: "night"}


def settings(glow_h=GLOW_H, enabled=True):
    return {"dusk_v": DUSK_V, "dawn_v": DAWN_V, "low_v": LOW_V, "glow_s": round(glow_h * 3600),
            "day_check_s": round(CHECK_MIN * 60), "night_check_s": round(NIGHT_CHECK_H * 3600),
            "report_every": round(REPORT_H * 60 / CHECK_MIN), "glow_enabled": enabled}


def stake_step(state, panel_v, cell_v, k):
    """One wake-up: (phase, dark, since_report) and what it reads -> (the next state, glow on, report, sleep seconds).
    The same as stake::step() in firmware/packages/solar_stake.h; tools/check_parity.py runs the two side by side."""
    phase, dark, since = state
    if phase == GLOW:                                   # woken at the end of the glow
        return (NIGHT, 0, 0), False, True, k["night_check_s"]
    if phase == NIGHT:
        if panel_v > k["dawn_v"]:
            return (DAY, 0, 0), False, True, k["day_check_s"]
        return (NIGHT, 0, 0), False, False, k["night_check_s"]
    dark = min(dark + 1, 255) if panel_v < k["dusk_v"] else 0
    if dark >= 2:
        glow = k["glow_enabled"] and cell_v >= k["low_v"] and k["glow_s"] > 0
        return (GLOW if glow else NIGHT, 0, 0), glow, True, k["glow_s"] if glow else k["night_check_s"]
    since = min(since + 1, 65535)
    report = since >= k["report_every"]
    return (DAY, dark, 0 if report else since), False, report, k["day_check_s"]


SUNRISE, SUNSET = 12 - (24 - NIGHT_H) / 2, 12 + (24 - NIGHT_H) / 2     # a winter day, about noon
ELEV_MAX = 22.0         # the sun at noon in winter, around 45° N


def sun_elev(t):
    """Degrees: a sine through the day, and on below the horizon through the night."""
    t = t % 24
    day = SUNSET - SUNRISE
    if SUNRISE <= t <= SUNSET:
        return ELEV_MAX * math.sin(math.pi * (t - SUNRISE) / day)
    u = (t - SUNSET) % 24
    return -40.0 * math.sin(math.pi * u / (24 - day))


def panel_v(t):
    """The panel's voltage as the firmware reads it: full from a little after sunrise, gone a little after sunset."""
    u = min(1.0, max(0.0, (sun_elev(t) + 5.0) / 7.0))
    return PANEL_VOC * u * u * (3 - 2 * u)


def day_timeline(glow_h=GLOW_H):
    """The firmware's wake-ups through a winter day, from midnight: run two days and keep the second, so the state at
    midnight is the one it really has."""
    k = settings(glow_h)
    state, t, events = (NIGHT, 0, 0), 0.0, []
    while t < 48:
        before = state
        state, glow, report, sleep_s = stake_step(state, panel_v(t), 3.8, k)
        if t >= 24:
            events.append({"t": round(t - 24, 4), "phase": PHASES[state[0]], "from": PHASES[before[0]], "glow": glow,
                           "report": report, "panel": round(panel_v(t), 2)})
        else:
            start = state
        t += sleep_s / 3600 + (REPORT_S if report else CHECK_S) / 3600
    return {"start": PHASES[start[0]], "events": events}


PARTS = build_parts()


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    t, li, h = tub(), lid(), hood()
    inside = {"stripboard": stripboard(), "XIAO": xiao(), "USB-C": xiao_usb(), "headers": xiao_headers(),
              "MOSFET": fet(), "small parts": small_parts(), "charger": charger(), "cell holder": holder(),
              "cell": cell(), "board screws": board_screws(), "hood screws": hood_screws()}
    for k, m in inside.items():
        v = vol(t ^ m)
        if v > (2.0 if k == "hood screws" else 0.5):        # the screws go through the floor's holes
            bad.append(f"tub: the {k} runs into it ({v:.1f} mm³)")
        v = vol(li ^ m)
        if v > 0.05:
            bad.append(f"lid: the {k} runs into it ({v:.2f} mm³)")
    names = list(inside)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if {a, b} <= {"stripboard", "XIAO", "USB-C", "headers", "MOSFET", "small parts", "board screws"}:
                continue
            if {a, b} == {"cell", "cell holder"}:
                continue
            v = vol(inside[a] ^ inside[b])
            if v > 0.05:
                bad.append(f"inside: the {a} and the {b} overlap ({v:.2f} mm³)")
    for k in ("lid", "hood"):
        v = vol((li if k == "lid" else h) ^ t)
        if v > 0.5:
            bad.append(f"{k}: overlaps the tub ({v:.1f} mm³)")
    top = cell().bounding_box()[5]
    print(f"  head: {HL:.0f} × {HW:.0f} × {TOP_Z + BED_T + PT + PLATE_T + SKIRT_H:.0f} mm with the hood; the cell's top "
          f"is {RIM_Z - top:.1f} mm under the lid; the stake stands {HEAD_Z0 + TOP_Z + BED_T + PT:.0f} mm tall, the "
          f"LEDs {LED_Z:.0f} mm up", file=sys.stderr)
    # the post in its sockets
    if vol(post() ^ head_to_world(h)) > 0.01:
        bad.append("hood: the post doesn't fit its socket")
    if vol(post() ^ spike()) > 0.01:
        bad.append("spike: the post doesn't fit its socket")
    if vol(post() ^ head_to_world(lock_screw())) < 0.5:
        bad.append("the locking screw misses the post")
    # the skirt hides the LEDs from the side
    if SKIRT_H < BAND[1] + 6:
        bad.append("hood: the skirt is too short to hide the LEDs")
    # the bed
    for name, m in (("tub", t), ("lid", li), ("hood", h), ("post", post()), ("spike", spike())):
        bb = m.bounding_box()
        if max(bb[3] - bb[0], bb[4] - bb[1]) > 250 or bb[5] - bb[2] > 250:
            bad.append(f"{name}: too big for the P2S")
    # power
    pl = power_plan()
    if pl["balance"] < 0:
        bad.append(f"power: on a day of {SUN_H:g} sun hours the panel puts in {pl['harvest']:.0f} mAh and a night "
                   f"takes {pl['mah_day']:.0f}: it runs down")
    if pl["nights"] < 7:
        bad.append(f"battery: only {pl['nights']:.0f} nights with no sun")
    tl = day_timeline()
    glows = [e for e in tl["events"] if e["glow"]]
    if len(glows) != 1:
        bad.append(f"firmware: the day has {len(glows)} glows, not one")
    print(f"  light: {LEDS} LEDs at ≈{pl['glow_ma']:.0f} mA ({pl['glow_lo']:.0f} to {pl['glow_hi']:.0f} as the cell "
          f"runs down), ≈{pl['lumens']:.0f} lm, {GLOW_H:g} h from dusk; asleep ≈{pl['sleep_ua']:.0f} µA", file=sys.stderr)
    print(f"  power: {pl['mah_day']:.1f} mAh a day (glow {pl['day']['glow']:.1f}, checks {pl['day']['checks']:.2f}, "
          f"reports {pl['day']['reports']:.2f}, asleep {pl['day']['sleep']:.2f}); the {PANEL_W:g} W panel puts in "
          f"≈{pl['harvest']:.0f} at {SUN_H:g} sun hours; {pl['nights']:.0f} nights with no sun", file=sys.stderr)
    if glows:
        g = glows[0]["t"]
        end = next((e["t"] for e in tl["events"] if e["from"] == "glowing"), None)
        print(f"  firmware: sunset {fmt_t(SUNSET)}, the glow from {fmt_t(g)} to {fmt_t(end) if end else '?'}, "
              f"{len(tl['events'])} wake-ups a day", file=sys.stderr)
    return bad


def fmt_t(h):
    h = h % 24
    return f"{int(h):02d}:{int(round((h - int(h)) * 60)) % 60:02d}"


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "solar_planner.html", "guide": "solar_build_guide.html", "viewer": "solar_stake_viewer.html"}
PRINTED = {"tub": tub, "lid": lid, "hood": hood, "post": post, "spike": spike}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = power_plan()
    total_g = sum(grams(f()) for f in PRINTED.values())
    return [
        ("Light", f"{LEDS} warm-white LEDs under a hood · ≈{pl['lumens']:.0f} lm at ≈{pl['glow_ma']:.0f} mA · "
                  f"{GLOW_H:g} h from dusk"),
        ("Panel", f"{PANEL['label']} · ≈{pl['harvest']:.0f} mAh a day at {SUN_H:g} sun hours, a winter day"),
        ("Battery", f"One protected 18650, {CELL_MAH:.0f} mAh · a night takes ≈{pl['mah_day']:.0f} mAh · "
                    f"≈{pl['nights']:.0f} nights with no sun · estimated, not measured"),
        ("Asleep", f"≈{pl['sleep_ua']:.0f} µA · wakes every {CHECK_MIN:g} min in the day to look for dusk, "
                   f"reports every {REPORT_H:g} h"),
        ("Control", "XIAO ESP32-C6 · ESPHome over Thread as an end device · deep sleep, the light's pin held on"),
        ("Size", f"Head {HL:.0f} × {HW:.0f} mm · {HEAD_Z0 + TOP_Z + BED_T + PT:.0f} mm tall above the ground · "
                 f"{SPIKE_L:.0f} mm spike"),
        ("Print", f"≈{total_g:.0f} g ASA solid · no supports"),
    ]


def write_viewer(parts, path):
    pl = power_plan()
    model = {
        "light": {"c": [0, 0, LED_Z], "r": CORE_R, "others": [[x, 0, LED_Z] for x in STAKES_X if x != 0],
                  "skirt": HEAD_Z0 - PLATE_T - SKIRT_H},
        "behaviour": {"glow_ma": round(pl["glow_ma"], 1), "lumens": round(pl["lumens"]), "sleep_ua": round(pl["sleep_ua"]),
                      "glow_h": GLOW_H, "charge_ma": round(pl["charge_ma"]), "check_min": CHECK_MIN,
                      "sunrise": round(SUNRISE, 3), "sunset": round(SUNSET, 3), "elev_max": ELEV_MAX},
        "timeline": day_timeline(),
        "views": {"path": [[-2100, 3000, 1150], [0, 200, 150]],
                  "stake": [[-430, 620, 420], [0, 0, 200]],
                  "inside": [[-70, -150, HEAD_Z0 + 220], [0, 0, HEAD_Z0 + 8]],
                  "under": [[-90, -250, 110], [0, 0, LED_Z - 8]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(grams(PRINTED[key]()), 1) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow")}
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
COLORS = {"printed": "#e4e0d8", "panel": "#1f2c44", "panel_line": "#8d9bb0", "silicone": "#d9d9d6", "strip": "#f3e6c4",
          "led": "#ffe6b0", "nylon": "#2a2a2a", "cable": "#26282a", "steel": "#9aa0a6", "brass": "#c9a24a",
          "pcb_strip": "#c08a4a", "pcb_black": "#1d1f1e", "module": "#2d4a6b", "fet": "#202224", "resistor": "#cbb98a",
          "holder": "#1c1c1c", "cell": "#2f6db5", "lawn": "#6f8f4e", "mulch": "#6b4f3a", "paver": "#bdb6aa",
          "brick": "#9c5b44", "foliage": "#4f7341"}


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

    scene = [(parts[p["key"]], p["mat"], 1) for p in PARTS if p["key"] not in ("inserts", "hood_screws", "lock_screw")]
    shot("path", scene, [(-2100, 3000, 1150), (0, 200, 120), (0, 0, 1)], size=(1400, 900))
    stake = [(parts[k], m, 1) for k, m in (("tub", "printed"), ("lid", "printed"), ("hood", "printed"), ("post", "printed"),
                                           ("spike", "printed"), ("panel", "panel"), ("panel_lines", "panel_line"),
                                           ("lid_screws", "steel"), ("strip", "strip"), ("leds", "led"), ("bed", "mulch"))]
    shot("stake", stake, [(-430, 620, 420), (0, 0, 170), (0, 0, 1)], size=(900, 1100))
    head = [(tub(), "printed", 1), (lid(), "printed", 1), (hood(), "printed", 1), (panel(), "panel", 1),
            (panel_cells(), "panel_line", 1), (lid_screws(), "steel", 1)]
    shot("head", head, [(-190, -230, 150), (0, 0, 0), (0, 0, 1)], size=(1300, 900))
    inside = [(tub(), "printed", 1), (stripboard(), "pcb_strip", 1), (xiao() + xiao_usb(), "pcb_black", 1),
              (xiao_headers(), "nylon", 1), (fet(), "fet", 1), (small_parts(), "resistor", 1), (charger(), "module", 1),
              (holder(), "holder", 1), (cell(), "cell", 1), (wires_inside(), "cable", 1), (lid_inserts(), "brass", 1),
              (hood_screws(), "steel", 1), (board_screws(), "steel", 1)]
    shot("inside", inside, [(-60, -120, 200), (0, -2, 6), (0, 0, 1)], size=(1400, 950))
    under = [(hood(), "printed", 1), (tub(), "printed", 1), (strip_ring(), "strip", 1), (leds(), "led", 1),
             (lock_screw(), "steel", 1), (post().translate((0, 0, -HEAD_Z0)) ^ box(-50, -50, -120, 50, 50, 0), "printed", 1)]
    shot("under", under, [(-110, -170, -150), (0, 0, -20), (0, 0, 1)], size=(1200, 950))
    shot("spike", [(spike(), "printed", 1), (post() ^ box(-50, -50, -10, 50, 50, 60), "printed", 1)],
         [(-260, -330, 40), (0, 0, -55), (0, 0, 1)], size=(800, 1000))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")


def flip(m):
    m = m.rotate((180, 0, 0))
    return m.translate((0, 0, -m.bounding_box()[2]))


def fit_plates():
    """PLA, before the set: the hood's socket, the spike's collar and a post end (the post's fit in both), and the
    lid's frame (the panel's fit in its lip)."""
    z_c = -PLATE_T - CORE_L
    socket = hood() ^ box(-30, -30, z_c - 1, 30, 30, z_c + SOCKET_D - 2)
    collar = spike() ^ box(-30, -30, COLLAR_Z[1] - SOCKET_D + 2, 30, 30, COLLAR_Z[1] + 1)
    end = post() ^ box(-30, -30, POST_Z0 - 1, 30, 30, POST_Z0 + 30)
    frame = lid() - slab(rrect(PL - 16, PW - 16, 3.0), RIM_Z - 1, TOP_Z + LIP_H + 1)
    return [("1 Fit check - panel frame, hood socket, spike collar, post end",
             [("Panel frame", frame), ("Hood socket", flip(socket)), ("Spike collar", flip(collar)), ("Post end", end)])]


def asa_plates():
    head = [("Tub", tub()), ("Lid", lid()), ("Hood", flip(hood()))]
    stake = [("Post", post()), ("Spike", flip(spike()))]
    if HL + HW + 8 <= 248 and 2 * HW + 8 <= 248:
        return [("1 Solar stake head - tub, lid, hood", head), ("2 Solar stake - post and spike", stake)]
    return [(f"{k + 1} Solar stake - {n.lower()}", [(n, m)]) for k, (n, m) in enumerate(head)] + \
        [("4 Solar stake - post and spike", stake)]


# ================================================================= planner
SUN_PRESETS = [
    {"key": "w55", "label": "Winter, far north (55° N)", "h": 0.4},
    {"key": "w50", "label": "Winter, 50° N", "h": 0.7},
    {"key": "w45", "label": "Winter, 40 to 45° N", "h": 1.5},
    {"key": "w35", "label": "Winter, 30 to 35° N", "h": 2.8},
    {"key": "eq", "label": "Spring or autumn", "h": 3.5},
    {"key": "su", "label": "Summer", "h": 5.5},
    {"key": "custom", "label": "Yours", "h": 1.5},
]


def write_planner(path):
    pl = power_plan()
    plan = {"cell_mah": CELL_MAH, "usable": USABLE, "cell_v": CELL_V, "harvest_eff": HARVEST_EFF, "sun_h": SUN_H,
            "night_h": NIGHT_H, "glow_h": GLOW_H, "r_led": R_LED, "r_set": R_SET, "leds": LEDS, "led_vf": LED_VF,
            "lmw": LM_PER_W, "check_min": CHECK_MIN, "check_s": CHECK_S, "check_ma": CHECK_MA,
            "night_check_h": NIGHT_CHECK_H, "report_h": REPORT_H, "report_s": REPORT_S, "awake_ma": AWAKE_MA,
            "sleep": [{"what": k, "ua": v} for k, v in SLEEP_UA], "panels": [{"key": k, "label": p["label"], "w": p["w"]}
                                                                           for k, p in PANELS.items()],
            "panel": PANEL_KEY, "suns": SUN_PRESETS, "dusk_v": DUSK_V, "dawn_v": DAWN_V, "low_v": LOW_V,
            "check": {"nights": round(pl["nights"], 1), "balance": round(pl["balance"], 2)}}
    tpl = open(os.path.join(HERE, "solar_planner_template.html")).read()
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


BOM_SECTIONS = (("light", "The light"), ("power", "Power"), ("board", "The stripboard"), ("fixing", "Fixing"))


def write_bom():
    rows = bom_rows()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Solar path stake: bill of materials", "",
          f"Generated by `solar_stake.py` from `bom.csv` and the model, for one stake with a {PANEL['label']} panel "
          f"and a {POST_L:.0f} mm post.", "Prices are rough (US dollars, 2026-12-07).", "",
          "## Printed (ASA)", "", "| Part | ASA |", "| --- | ---: |"]
    md += [f"| {k.capitalize()} | {grams(f()):.0f} g |" for k, f in PRINTED.items()]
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


if __name__ == "__main__":
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "solar_stake_viewer.html"))
    write_planner(os.path.join(OUT, "solar_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "solar_stake_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "solar_stake_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "solar_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "solar_stake_viewer.html"))   # last: it lists the print files and BOM this run wrote
