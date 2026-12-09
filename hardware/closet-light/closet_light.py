"""
Closet light - concept model.

A battery light for a closet or a cabinet. A bar of warm-white LED strip in aluminium channel runs from a printed
body under a shelf. Inside the body: one protected 18650 cell, a XIAO ESP32-C6 on a small stripboard with two
MOSFETs, and a 5 V boost module for the strip. A wired magnetic door contact (MC-38) wakes the XIAO from deep sleep
when the door opens: the light fades on at once, the XIAO joins Thread and tells Home Assistant, and when the door
shuts the light fades out and the XIAO goes back to sleep. It charges through the XIAO's own USB-C.

Printed (PETG; PLA first to check the fits):
  body       - floor against the shelf. Holds the stripboard on two posts, the boost module between rails, the cell's
               holder, and the channel in a socket at its far end. A screw tab at the USB end and two ears by the
               socket hold it up. The USB-C port and the door lead come out of the near end.
  lid        - faces the room. A tongue at the USB end hooks under the end wall; two M3 screws into heat-set inserts.
  far clip   - holds the channel's far end to the shelf: a sleeve with two screw ears.
Bought: a protected 18650, its holder, the XIAO, an MT3608 boost module, two IRLB8721 MOSFETs, a few resistors,
stripboard, 5 V warm-white COB strip, 17 x 7 mm channel with a diffuser, an MC-38 door contact. See bom.csv.

Parametric: the bar's length.
    ../../.venv/bin/python closet_light.py                    # a 300 mm bar
    ../../.venv/bin/python closet_light.py --length 200       # a 200 mm bar for a cabinet
    ../../.venv/bin/python closet_light.py --quick            # checks only

Frames: "body": the print pose. The floor (the face against the shelf) is on the bed at z = 0, X along the light from
the USB end (the cavity starts at x = 0), Y across it. The light hangs under a shelf, so light_to_world() turns it
over. "world": Z up, the floor at z = 0, X across the closet, -Y out into the room, the closet's inside from y = 0
(the front wall's inside face) to the back wall. The door is drawn about its hinge (DOOR_PIVOT), so the viewer can
swing it.

Run:   ../../.venv/bin/python closet_light.py  ->  out/closet_light_viewer.html, out/battery_planner.html,
       out/closet_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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


# ================================================================= the bar
CH_L = _arg("--length", 300.0)     # the channel's length, out of the body
CH_W, CH_H, CH_T = 17.0, 7.0, 1.2  # 17 x 7 mm aluminium U channel, as the grow shelf's
CH_FIT = 0.15                      # each side, channel in the socket and the far clip
STRIP_W, STRIP_T = 8.0, 1.6        # 5 V COB strip on the channel's floor
DIFF_T = 1.0                       # the channel's clip-in diffuser
STRIP_W_PER_M = 8.0                # 5 V warm-white COB strip: its own rating. The planner takes yours
LM_PER_W = 100.0                   # a fair figure for warm-white COB at CRI 90: check the datasheet

# ================================================================= the body (body frame)
WALL, FLOOR = 2.4, 2.4
IW, IH = 24.0, 23.0                # inside: width, floor to rim
RIM_Z = FLOOR + IH
LID_T, LID_PLUG = 2.4, 2.0
TOP_Z = RIM_Z + LID_T
OW = IW + 2 * WALL
R_OUT = 3.0
IL = 184.0                         # the cavity, x = 0 at the USB end
NOSE_L = 16.0                      # solid, holding the channel
X1 = IL + NOSE_L                   # the body's far end
SOCKET = 12.0                      # the channel goes this far into the nose
TAB_L, TAB_W, TAB_T = 10.0, 16.0, 3.0   # the screw tab past the USB end
EAR_W = 8.0                        # the screw ears either side of the nose
EAR_X = (IL + 2.0, X1 - 2.0)
SCREW_D, CSK_D = 3.8, 7.6          # #6 or 3.5 mm wood screws, countersunk
INSERT_D = v2.INSERT_D             # M3 heat-set inserts, as V2's
INSERT_DEPTH = 7.0
LID_SCREWS = [(100.0, 0.0), (192.0, 0.0)]   # in the bulkhead and the nose

# what's inside, along X from the USB end
BOARD = (58.0, 20.0, 1.6)          # stripboard, 23 x 8 holes
BOARD_X0 = 0.5
BOARD_Z0 = FLOOR + 4.0             # on two posts, clear of the solder joints
POSTS = [(33.0, 7.8), (50.0, -7.8)]  # M2 x 6 self-tappers into the posts, beside the MOSFETs
XIAO = (21.0, 17.8, 1.0)
XIAO_X0 = 0.8
XIAO_Z0 = BOARD_Z0 + BOARD[2] + 2.5      # on its header pins
USB = (7.4, 8.94, 3.2)             # the USB-C receptacle: length, width, height
USB_OVER = 1.2                     # past the XIAO's edge
USB_Z = XIAO_Z0 + XIAO[2] + USB[2] / 2
USB_HOLE = (12.5, 7.0)             # a USB-C plug's moulding goes in this far
REED_HOLE = (9.0, 18.0, 3.6)       # y, z, diameter: the door lead's hole in the end wall
BOOST = (36.0, 17.0, 1.6)          # MT3608 boost module
BOOST_X0 = 60.0
BOOST_Z0 = FLOOR + 1.0             # on foam tape
BULK_X = (97.0, 103.0)             # the bulkhead: stiffens the body, takes a lid screw
HOLDER = (77.5, 21.0)              # a one-cell 18650 holder with wire leads
HOLDER_X0 = 104.0
CELL_L, CELL_D = 69.0, 18.6        # a protected 18650 is about 69 mm long
CELL_Z = FLOOR + 2.0 + CELL_D / 2 + 0.3

# ================================================================= the closet (world)
CLOSET_W, CLOSET_D, CLOSET_H = 1200.0, 610.0, 2400.0
FRONT_T = 100.0                    # the front wall, y = -FRONT_T .. 0
OPENING = (800.0, 2040.0)          # the door opening
DOOR = (790.0, 35.0, 2015.0)       # width, thickness, height
DOOR_Y = (-40.0, -5.0)             # closed, between the jambs
DOOR_PIVOT = (DOOR[0] / 2, DOOR_Y[0], 0.0)   # hinged on the right as you face it, swinging out into the room
SHELF_Z, SHELF_T, SHELF_Y0 = 1700.0, 19.0, 300.0
SHELF_UNDER = SHELF_Z - SHELF_T
ROD = (400.0, 1600.0, 16.0)        # the hanging rod: y, z, radius
LX0, LY = -250.0, 330.0            # the body's USB end (x = 0) and its centre line, under the shelf's front edge
SENSOR_Z = 1850.0
REED = (14.0, 8.0, 27.0)           # MC-38's switch half: x, y, z as it's fixed to the wall
MAGNET = (10.0, 8.0, 27.0)         # its magnet half, on the door
REED_X0 = -OPENING[0] / 2 - REED[0]  # on the wall's inside face, beside the opening on the latch side


# ================================================================= helpers
def rrect(L, W, r):
    return CrossSection.square((L - 2 * r, W - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def foot(x0, x1, w, r):
    """A rounded rectangle from x0 to x1, w wide about the X axis."""
    return rrect(x1 - x0, w, r).translate(((x0 + x1) / 2, 0))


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


def yz_prism(cs, x0, x1):
    """A prism along X from a (y, z) cross-section."""
    return cs.extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))


def rect(y0, z0, y1, z1):
    return CrossSection.square((y1 - y0, z1 - z0)).translate((y0, z0))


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


def bx(x0, y0, z0, x1, y1, z1):
    """A box from two opposite corners, either way round."""
    return box(min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1))


def countersink(x, y, top):
    """A #6 wood screw's hole with its countersink, from a face at z = top."""
    return cyl(SCREW_D / 2, -1, top + 1, x, y, 32) + cyl(SCREW_D / 2, top - (CSK_D - SCREW_D) / 2, top + 0.01, x, y, 32, CSK_D / 2)


# ================================================================= the body
def ear_holes():
    return [(-WALL - TAB_L / 2, 0.0)] + [((EAR_X[0] + EAR_X[1]) / 2, s * (OW / 2 + EAR_W / 2)) for s in (-1, 1)]


def body():
    """Print it floor down. The USB port and the door lead's hole go through the near end wall; the channel's socket
    opens through the far end and the floor (the shelf closes it)."""
    m = slab(foot(-WALL, X1, OW, R_OUT), 0, RIM_Z)
    m = m + slab(foot(-WALL - TAB_L, -WALL + 2.0, TAB_W, 5.0), 0, TAB_T)
    m = m + slab(foot(*EAR_X, OW + 2 * EAR_W, 4.0), 0, TAB_T)
    m = m - slab(foot(0, IL, IW, 1.0), FLOOR, RIM_Z + 1)
    cuts = [countersink(x, y, TAB_T) for x, y in ear_holes()]
    cuts.append(yz_prism(rrect(*USB_HOLE, 3.0).translate((0, USB_Z)), -WALL - 1, 0.5))
    cuts.append(xcyl(REED_HOLE[2] / 2, -WALL - 1, 0.5, REED_HOLE[0], REED_HOLE[1], 24))
    cuts.append(box(-1.3, -7.4, RIM_Z - 3.3, 0.01, 7.4, RIM_Z - 1.6))            # the lid's tongue goes in here
    w = CH_W / 2 + CH_FIT
    cuts.append(box(X1 - SOCKET, -w, -1, X1 + 1, w, CH_H + CH_FIT))              # the channel's socket
    cuts.append(xcyl(2.2, IL - 2, X1 - SOCKET + 0.5, 0, FLOOR + 2.2, 24))        # the strip's lead
    cuts.append(cyl(INSERT_D / 2, RIM_Z - INSERT_DEPTH, RIM_Z + 1, *LID_SCREWS[1], 32))
    m = m - union(cuts)
    posts = [cyl(2.5, FLOOR - 0.01, BOARD_Z0, x, y, 32) - cyl(0.8, FLOOR + 0.6, BOARD_Z0 + 1, x, y, 16) for x, y in POSTS]
    rails = [bx(BOOST_X0 - 0.5, s * (BOOST[1] / 2 + 0.25), FLOOR - 0.01, BOOST_X0 + BOOST[0] + 0.5,
                s * (IW / 2 + 0.01), FLOOR + 2.5) for s in (-1, 1)]
    bulk = box(BULK_X[0], -IW / 2 - 0.1, FLOOR - 0.01, BULK_X[1], IW / 2 + 0.1, RIM_Z)
    bulk = bulk - box(BULK_X[0] - 1, -5, FLOOR - 1, BULK_X[1] + 1, 5, FLOOR + 6) - \
        cyl(INSERT_D / 2, RIM_Z - INSERT_DEPTH, RIM_Z + 1, *LID_SCREWS[0], 32)
    stops = [bx(HOLDER_X0 - 0.01, s * (HOLDER[1] / 2 + 0.2), FLOOR - 0.01, HOLDER_X0 + 6, s * (IW / 2 + 0.01), FLOOR + 3)
             for s in (-1, 1)]
    return m + union(posts + rails + [bulk] + stops)


def lid():
    """Print it face down. The tongue at the USB end hooks under the end wall: put it in first, then lower the lid
    and screw it down. A ring plug locates it; a pad over the cell keeps it in its holder."""
    plate = slab(foot(-WALL, X1, OW, R_OUT), RIM_Z, TOP_Z)
    ring = slab(foot(0.4, IL - 0.4, IW - 0.8, 0.6), RIM_Z - LID_PLUG, RIM_Z + 0.01) - \
        slab(foot(2.4, IL - 2.4, IW - 4.8, 0.5), RIM_Z - LID_PLUG - 1, RIM_Z - 0.6)
    ring = ring - box(BULK_X[0] - 0.4, -IW, RIM_Z - LID_PLUG - 1, BULK_X[1] + 0.4, IW, RIM_Z + 0.005)
    tongue = box(0.4, -7.0, RIM_Z - 3.2, 4.4, 7.0, RIM_Z + 0.01) + box(-1.0, -7.0, RIM_Z - 3.0, 0.41, 7.0, RIM_Z - 1.8)
    pad = box(HOLDER_X0 + 8, -2.0, CELL_Z + CELL_D / 2 + 0.3, HOLDER_X0 + HOLDER[0] - 8, 2.0, RIM_Z + 0.01)
    holes = [cyl(1.7, RIM_Z - 4, TOP_Z + 1, x, y, 24) for x, y in LID_SCREWS]
    peep = cyl(0.9, RIM_Z - 1, TOP_Z + 1, 6.0, -5.5, 16)      # over the XIAO's charge LED
    return plate + ring + tongue + pad - union(holes + [peep])


def far_clip():
    """Holds the channel's far end to the shelf: a sleeve, open at both ends and at the shelf, with two ears."""
    w = CH_W / 2 + CH_FIT
    W = 2 * (w + 2.2)
    m = slab(foot(0, 12, W, 2.0), 0, CH_H + CH_FIT + 2.2) + slab(foot(0, 12, W + 2 * EAR_W, 4.0), 0, TAB_T)
    m = m - box(-1, -w, -1, 13, w, CH_H + CH_FIT)
    return m - union([countersink(6.0, s * (W / 2 + EAR_W / 2), TAB_T) for s in (-1, 1)])


FAR_CLIP_X = X1 - SOCKET + CH_L - 14.0     # body frame: 2 mm short of the channel's end cap


def far_clip_holes():
    W = 2 * (CH_W / 2 + CH_FIT + 2.2)
    return [(FAR_CLIP_X + 6.0, s * (W / 2 + EAR_W / 2)) for s in (-1, 1)]


# ================================================================= the bar (body frame: the channel's back at z = 0)
def ch_x():
    return X1 - SOCKET, X1 - SOCKET + CH_L


def channel():
    x0, x1 = ch_x()
    w, t = CH_W / 2, CH_T
    cs = rect(-w, 0, w, CH_H) - rect(-w + t, t, w - t, CH_H + 1)
    return yz_prism(cs, x0, x1)


def strip():
    x0, x1 = ch_x()
    return box(x0 + 2, -STRIP_W / 2, CH_T, x1 - 4, STRIP_W / 2, CH_T + STRIP_T)


def strip_leds():
    """The COB's lit face, the part that glows."""
    x0, x1 = ch_x()
    return box(x0 + 3, -STRIP_W / 2 + 1, CH_T + STRIP_T, x1 - 5, STRIP_W / 2 - 1, CH_T + STRIP_T + 0.3)


def diffuser():
    x0, x1 = ch_x()
    return box(X1 + 0.3, -CH_W / 2 + CH_T + 0.1, CH_H - 1.6, x1 - 0.2, CH_W / 2 - CH_T - 0.1, CH_H - 1.6 + DIFF_T)


def end_cap():
    _, x1 = ch_x()
    return box(x1, -CH_W / 2, 0, x1 + 2.0, CH_W / 2, CH_H)


# ================================================================= inside (body frame)
def stripboard():
    return box(BOARD_X0, -BOARD[1] / 2, BOARD_Z0, BOARD_X0 + BOARD[0], BOARD[1] / 2, BOARD_Z0 + BOARD[2]) - \
        union([cyl(1.1, BOARD_Z0 - 1, BOARD_Z0 + 3, x, y, 16) for x, y in POSTS])


def xiao():
    z = XIAO_Z0
    pcb = box(XIAO_X0, -XIAO[1] / 2, z, XIAO_X0 + XIAO[0], XIAO[1] / 2, z + XIAO[2])
    can = box(XIAO_X0 + 8.5, -6.5, z + XIAO[2], XIAO_X0 + 19.0, 6.5, z + XIAO[2] + 2.2)
    return pcb + can


def xiao_usb():
    x0 = XIAO_X0 - USB_OVER
    return box(x0, -USB[1] / 2, USB_Z - USB[2] / 2, x0 + USB[0], USB[1] / 2, USB_Z + USB[2] / 2)


def xiao_headers():
    z = BOARD_Z0 + BOARD[2]
    return union([box(XIAO_X0 + 2.0, s * 7.62 - 1.25, z, XIAO_X0 + 19.8, s * 7.62 + 1.25, XIAO_Z0) for s in (-1, 1)])


MOSFETS = [25.0, 41.5]              # each TO-220's tab end, lying flat, legs toward -X


def fets():
    z = BOARD_Z0 + BOARD[2]
    out = []
    for x in MOSFETS:
        out.append(box(x, -5.1, z, x + 6.4, 5.1, z + 1.3))                 # the tab
        out.append(box(x + 6.4, -5.1, z, x + 15.6, 5.1, z + 4.5))          # the body
        out += [box(x - 3.0, -3.2 + 2.54 * k, z, x + 0.01, -2.6 + 2.54 * k, z + 0.6) for k in range(3)]
    return union(out)


def small_parts():
    """The resistors standing up, and the two capacitors."""
    z = BOARD_Z0 + BOARD[2]
    spots = [(23.0, 8.3), (23.0, -8.3), (25.6, 8.3), (25.6, -8.3), (28.2, -8.3), (38.0, 8.3), (40.6, -8.3)]
    out = [box(x - 1.0, y - 1.0, z, x + 1.0, y + 1.0, z + 5.5) for x, y in spots]
    out += [box(x - 1.3, y - 0.8, z, x + 1.3, y + 0.8, z + 4.0) for x, y in ((56.0, 8.3), (56.0, -8.3))]
    return union(out)


def boost():
    x0, z = BOOST_X0, BOOST_Z0
    pcb = box(x0, -BOOST[1] / 2, z, x0 + BOOST[0], BOOST[1] / 2, z + BOOST[2])
    zt = z + BOOST[2]
    parts = [box(x0 + 10, -3.5, zt, x0 + 17, 3.5, zt + 4.0),             # the inductor
             box(x0 + 19, -2.0, zt, x0 + 22, 2.0, zt + 1.2),              # the MT3608
             box(x0 + 24, 1.0, zt, x0 + 33, 7.8, zt + 6.0),               # the trimmer pot
             box(x0 + 2, -7.0, zt, x0 + 7, -2.0, zt + 2.5), box(x0 + 26, -7.0, zt, x0 + 32, -2.0, zt + 2.5)]
    return pcb + union(parts)


def holder():
    x0, x1 = HOLDER_X0, HOLDER_X0 + HOLDER[0]
    w = HOLDER[1] / 2
    z = FLOOR
    base = box(x0, -w, z, x1, w, z + 2.0)
    sides = union([bx(x0, s * w, z, x1, s * (w - 1.2), z + 12.0) for s in (-1, 1)])
    ends = union([box(x, -w, z, x + 2.2, w, z + 19.0) for x in (x0, x1 - 2.2)])
    cradle = xcyl(CELL_D / 2 + 0.4, x0 + 2.2, x1 - 2.2, 0, CELL_Z, 48)
    return (base + sides + ends) - cradle


def cell():
    x0 = HOLDER_X0 + (HOLDER[0] - CELL_L) / 2
    return xcyl(CELL_D / 2, x0, x0 + CELL_L, 0, CELL_Z, 48)


def wires_inside():
    """The cell's leads through the bulkhead, the strip's lead from the nose, the door lead in from the end wall."""
    zb = BOARD_Z0 + BOARD[2] + 0.8
    cell_lead = [(HOLDER_X0 + 2, 3.0, FLOOR + 3.0), (BULK_X[1] + 1, 3.0, FLOOR + 3.0), (BOOST_X0 + BOOST[0] + 0.5, 3.0, FLOOR + 3.0),
                 (BOOST_X0 + BOOST[0] + 0.5, 9.0, FLOOR + 5.0), (BOARD_X0 + BOARD[0] - 2, 9.0, zb)]
    strip_lead = [(IL + 1, 0.0, FLOOR + 2.2), (HOLDER_X0 + HOLDER[0] + 1.2, 0.0, FLOOR + 2.2),
                  (HOLDER_X0 + HOLDER[0] + 1.2, -10.5, FLOOR + 3.0), (BULK_X[0] - 1, -3.5, FLOOR + 3.0),
                  (BOOST_X0 + BOOST[0] - 2, -6.0, BOOST_Z0 + BOOST[2] + 0.5)]
    boost_out = [(BOOST_X0 + 2, -5.0, BOOST_Z0 + BOOST[2] + 0.5), (BOARD_X0 + BOARD[0] - 3, -5.0, zb)]
    door = [(-WALL, REED_HOLE[0], REED_HOLE[1]), (2.0, REED_HOLE[0], REED_HOLE[1]), (6.0, 9.6, zb + 4), (22.5, 9.6, zb)]
    return compose([path(p, 0.7) for p in (cell_lead, strip_lead, boost_out, door)])


def lid_screws():
    return union([cyl(2.75, TOP_Z, TOP_Z + 1.65, x, y, 24) + cyl(1.5, RIM_Z - 6, TOP_Z, x, y, 16) for x, y in LID_SCREWS])


def inserts():
    return union([cyl(INSERT_D / 2 + 0.3, RIM_Z - 5.7, RIM_Z, x, y, 24) - cyl(1.5, RIM_Z - 6, RIM_Z + 1, x, y, 16)
                  for x, y in LID_SCREWS])


def wood_screws():
    """Their countersunk heads, flush with the tab, the ears and the far clip's ears."""
    pts = ear_holes() + far_clip_holes()
    return union([cyl(SCREW_D / 2 - 0.2, TAB_T - 1.8, TAB_T, x, y, 24, CSK_D / 2 - 0.2) for x, y in pts])


def board_screws():
    z = BOARD_Z0 + BOARD[2]
    return union([cyl(1.9, z, z + 1.3, x, y, 16) for x, y in POSTS])


# ================================================================= the closet (world)
def light_to_world(m):
    """The body frame, turned over and screwed up under the shelf's front edge."""
    return m.rotate((180, 0, 0)).translate((LX0, LY, SHELF_UNDER))


def light_pt(p):
    x, y, z = p
    return (LX0 + x, LY - y, SHELF_UNDER - z)


def room():
    hw = CLOSET_W / 2
    ow, oh = OPENING
    parts = [box(-1600, -1500, -20, 1600, CLOSET_D + 20, 0),                       # the floor
             box(-hw - 20, CLOSET_D, 0, hw + 20, CLOSET_D + 20, CLOSET_H),          # back wall
             box(-hw - 20, 0, 0, -hw, CLOSET_D, CLOSET_H), box(hw, 0, 0, hw + 20, CLOSET_D, CLOSET_H)]
    return compose(parts)


def front_wall():
    ow, oh = OPENING
    parts = [box(-1600, -FRONT_T, 0, -ow / 2, 0, CLOSET_H), box(ow / 2, -FRONT_T, 0, 1600, 0, CLOSET_H),
             box(-ow / 2, -FRONT_T, oh, ow / 2, 0, CLOSET_H)]
    return compose(parts)


def casing():
    """The door's trim on the room side."""
    ow, oh = OPENING
    y0, y1 = -FRONT_T - 12, -FRONT_T
    return compose([box(-ow / 2 - 70, y0, 0, -ow / 2, y1, oh + 70), box(ow / 2, y0, 0, ow / 2 + 70, y1, oh + 70),
                    box(-ow / 2 - 70, y0, oh, ow / 2 + 70, y1, oh + 70)])


def door():
    """In the door's own frame: the hinge at the origin, the door running to -X, its inside face at +Y."""
    w, t, h = DOOR
    slab_ = box(-w, 0, 10, 0, t, 10 + h)
    knob = Manifold.cylinder(50, 26, circular_segments=32).rotate((90, 0, 0)).translate((-w + 60, 0, 1000))
    return slab_ + knob


def magnet():
    """MC-38's magnet half on the door's inside face, at its latch edge, in the door's frame."""
    x0 = -DOOR[0] + 1.0
    return box(x0, DOOR[1], SENSOR_Z - MAGNET[2] / 2, x0 + MAGNET[0], DOOR[1] + MAGNET[1], SENSOR_Z + MAGNET[2] / 2)


def reed():
    return box(REED_X0, 0, SENSOR_Z - REED[2] / 2, REED_X0 + REED[0], REED[1], SENSOR_Z + REED[2] / 2)


def door_lead():
    """From the reed up and along the front wall, back along the side wall, and under the shelf to the body."""
    sx = -CLOSET_W / 2 + 6
    a = light_pt((-WALL, REED_HOLE[0], REED_HOLE[1]))
    zt = SENSOR_Z + REED[2] / 2
    pts = [(REED_X0 + REED[0] / 2, REED[1] / 2, zt), (REED_X0 + REED[0] / 2, 4.0, zt + 30), (sx, 4.0, zt + 30),
           (sx, 4.0, SHELF_UNDER - 6), (sx, a[1], SHELF_UNDER - 6), (a[0] - 30, a[1], SHELF_UNDER - 6), (a[0] - 8, a[1], a[2]), a]
    return path(pts, 1.6)


def shelf():
    hw = CLOSET_W / 2
    board = box(-hw, SHELF_Y0, SHELF_UNDER, hw, CLOSET_D, SHELF_Z)
    cleats = [box(-hw, CLOSET_D - 19, SHELF_UNDER - 70, hw, CLOSET_D, SHELF_UNDER),
              box(-hw, SHELF_Y0 + 20, SHELF_UNDER - 70, -hw + 19, CLOSET_D - 19, SHELF_UNDER),
              box(hw - 19, SHELF_Y0 + 20, SHELF_UNDER - 70, hw, CLOSET_D - 19, SHELF_UNDER)]
    return compose([board] + cleats)


def hanging_rod():
    hw = CLOSET_W / 2
    y, z, r = ROD
    rod_ = yz_prism(CrossSection.circle(r, 32).translate((y, z)), -hw, hw)
    cups = [xcyl(r + 8, x0, x0 + 12, y, z, 32) for x0 in (-hw, hw - 12)]
    return rod_ + union(cups)


CLOTHES_X = [-505, -420, -350, -255, -170, -60, 40, 150, 230, 330, 430, 510]


def clothes(k):
    """Every fourth garment from k, with its hanger: a coat, a shirt, a dress."""
    y, z, r = ROD
    out = []
    for i, x in enumerate(CLOTHES_X):
        if i % 4 != k:
            continue
        drop = (380, 560, 760, 470)[i % 4] + (i * 37 % 90)
        th = (34, 22, 28, 40)[(i + k) % 4]
        top = z - r - 55
        out.append(box(x - th / 2, y - 185, top - drop, x + th / 2, y + 185, top))
        out.append(box(x - th / 2 - 4, y - 150, top - 30, x + th / 2 + 4, y + 150, top))   # the shoulders
    return compose(out)


def hangers():
    y, z, r = ROD
    out = []
    for x in CLOTHES_X:
        top = z - r - 55
        out += [rod((x, y - 175, top + 2), (x, y, top + 40), 2.2), rod((x, y, top + 40), (x, y + 175, top + 2), 2.2),
                rod((x, y - 175, top + 2), (x, y + 175, top + 2), 2.2), rod((x, y, top + 40), (x, y, z + r + 4), 1.8)]
    return compose(out)


def storage():
    return compose([box(-560, SHELF_Y0 + 30, SHELF_Z, -250, CLOSET_D - 20, SHELF_Z + 220),
                    box(-200, SHELF_Y0 + 60, SHELF_Z, 60, CLOSET_D - 30, SHELF_Z + 150),
                    box(180, SHELF_Y0 + 40, SHELF_Z, 470, CLOSET_D - 20, SHELF_Z + 260)])


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, pivot=None):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["pivot"] = pivot
    return p


def W(fn):
    return lambda: light_to_world(fn())


def build_parts():
    pl = battery_plan()
    P = [
        part("room", "Closet", room, "wall", (0, 0, 0), "context", "Walls and floor."),
        part("front", "Front wall", front_wall, "wall", (0, 0, 0), "context", "The closet's front wall."),
        part("casing", "Door casing", casing, "door", (0, 0, 0), "context", "Trim."),
        part("door", "Door", door, "door", (0, 0, 0), "context", "Swings out into the room.", pivot=list(DOOR_PIVOT)),
        part("shelf", "Shelf", shelf, "wood", (0, 0, 0), "context", "A 300 mm closet shelf on cleats."),
        part("rod", "Hanging rod", hanging_rod, "chrome", (0, 0, 0), "context", "Hanging rod."),
        part("hangers", "Hangers", hangers, "chrome", (0, 0, 0), "context", "Hangers."),
        part("clothes_a", "Clothes", lambda: clothes(0), "cloth_a", (0, 0, 0), "context", "Clothes."),
        part("clothes_b", "Clothes", lambda: clothes(1), "cloth_b", (0, 0, 0), "context", "Clothes."),
        part("clothes_c", "Clothes", lambda: clothes(2), "cloth_c", (0, 0, 0), "context", "Clothes."),
        part("clothes_d", "Clothes", lambda: clothes(3), "cloth_d", (0, 0, 0), "context", "Clothes."),
        part("storage", "Boxes", storage, "storage", (0, 0, 0), "context", "Boxes on the shelf."),

        part("body", "Body", W(body), "printed_white", (0, 0, 0), "printed",
             "Screwed up under the shelf through a tab at the USB end and two ears by the socket. Holds the "
             "stripboard on two posts, the boost module between rails and the cell's holder; the channel goes into "
             "its socket. Print floor down; two heat-set inserts.", "body"),
        part("lid", "Lid", W(lid), "printed_white", (0, 0, -70), "printed",
             "Faces the room. Hook its tongue under the USB end's wall, lower it and fit two M3 × 8 screws. A pad "
             "keeps the cell in its holder. Print face down.", "lid"),
        part("far_clip", "Far clip", W(lambda: far_clip().translate((FAR_CLIP_X, 0, 0))), "printed_white",
             (0, 0, -12), "printed", "A sleeve the channel's far end slides through, screwed to the shelf by two ears.",
             "far_clip"),
        part("lid_screws", "M3 × 8 screws", W(lid_screws), "steel", (0, 0, -70), "bought", "Stainless, button head.",
             "lid"),
        part("inserts", "M3 heat-set inserts", W(inserts), "brass", (0, 0, 0), "bought",
             "In the bulkhead and the nose.", "body"),
        part("wood_screws", "Wood screws", W(wood_screws), "steel", (0, 0, 0), "bought",
             "#6 × 1/2 in (3.5 × 13 mm) countersunk: one in the tab, two in the ears, two in the far clip.", "body"),
        part("channel", "Aluminium channel", W(channel), "alu", (0, 0, 0), "bought",
             f"{CH_L:.0f} mm of 17 × 7 mm U channel out of the body, {SOCKET:.0f} mm more in its socket. The channel "
             "is the strip's heat sink.", "bar"),
        part("strip", "LED strip", W(strip), "strip", (0, 0, 0), "bought",
             f"5 V warm-white COB strip, CRI 90+, about {STRIP_W_PER_M:g} W/m, stuck to the channel's floor. "
             f"{strip_watts():.1f} W at full.", "bar"),
        part("leds", "LEDs", W(strip_leds), "led", (0, 0, 0), "bought", "The COB's lit face.", "bar", glow=2.0),
        part("diffuser", "Diffuser", W(diffuser), "diffuser", (0, 0, -25), "bought",
             "The channel's own clip-in opal cover. It hides the dots and softens the light.", "bar"),
        part("end_cap", "End cap", W(end_cap), "nylon", (0, 0, 0), "bought", "The channel's end cap.", "bar"),
        part("stripboard", "Stripboard", W(stripboard), "pcb_strip", (0, 0, -35), "made",
             "58 × 20 mm: the XIAO on its pins, two MOSFETs lying flat, the gate resistors and pull-downs, the door "
             "pull-up and the battery divider. Two M2 screws to the posts.", "board"),
        part("xiao", "XIAO ESP32-C6", W(lambda: xiao() + xiao_usb()), "pcb_black", (0, 0, -35), "bought",
             "Sleeps until the door opens. Its USB-C, at the body's end, charges the cell.", "board"),
        part("headers", "Header pins", W(xiao_headers), "nylon", (0, 0, -35), "bought", "The XIAO's pins.", "board"),
        part("fets", "IRLB8721 × 2", W(fets), "fet", (0, 0, -35), "bought",
             "Q1 switches the boost module's ground, so it draws nothing asleep. Q2 dims the strip.", "board"),
        part("small_parts", "Resistors and capacitors", W(small_parts), "resistor", (0, 0, -35), "bought",
             "100 Ω gate resistors, 100 k pull-downs, the 1 M door pull-up, the 1 M + 1 M battery divider, two 100 nF.",
             "board"),
        part("board_screws", "M2 × 6 screws", W(board_screws), "steel", (0, 0, -35), "bought", "Self-tapping.", "board"),
        part("boost", "MT3608 boost module", W(boost), "module", (0, 0, -35), "bought",
             "Set to 5.0 V before it's wired to the strip. On foam tape between the rails.", "boost"),
        part("holder", "18650 holder", W(holder), "holder", (0, 0, -35), "bought",
             "One cell, wire leads. On foam tape against the bulkhead.", "cell"),
        part("cell", "18650 cell, protected", W(cell), "cell", (0, 0, -50), "bought",
             f"{pl['cell_mah']:.0f} mAh with its own protection board, about 69 mm long. "
             f"≈{pl['days']:.0f} days a charge at {OPENS} openings a day.", "cell"),
        part("wires", "Wires inside", W(wires_inside), "cable", (0, 0, -35), "bought",
             "The cell's leads through the bulkhead, the strip's lead from the nose, the door lead.", "board"),
        part("reed", "Door contact (switch)", reed, "sensor", (0, 0, 0), "bought",
             "MC-38 wired magnetic contact, on the frame beside the door's latch edge. Closed while the door is shut.",
             "sensor"),
        part("magnet", "Door contact (magnet)", magnet, "sensor", (0, 0, 0), "bought",
             "MC-38's magnet, on the door's inside face, within 15 mm of the switch when the door is shut.", "sensor",
             pivot=list(DOOR_PIVOT)),
        part("door_lead", "Door lead", door_lead, "cable_white", (0, 0, 0), "bought",
             "MC-38's lead, lengthened with 2-core wire, along the walls to the body.", "sensor"),
    ]
    return P


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= the battery (the planner's sums, in Python)
CELL_MAH = 3000.0       # a protected 18650
USABLE = 0.85           # down to the firmware's cut-off, and the cell ageing
CELL_V = 3.6            # its voltage through most of its discharge
BOOST_EFF = 0.85        # MT3608 from one cell to 5 V
BOOST_MAX_W = 3.0       # the most to ask of an MT3608 module from one cell
BRIGHT = 0.7            # the light's brightness when the door opens
OPENS = 6               # openings a day
OPEN_S = 30.0           # seconds the door is open each time
WAKE_S = 6.0            # each opening: booting, and staying up after the door shuts to report it
AWAKE_MA = 70.0         # the XIAO awake with Thread's radio on: an estimate, measure yours
CHECK_H = 12.0          # it wakes this often to report the battery
CHECK_S = 10.0          # and stays up this long to do it
MAX_ON_MIN = 5          # a door left open: the light goes off after this long
SLEEP_UA = [            # asleep, door shut
    ("XIAO ESP32-C6 in deep sleep (Seeed's figure)", 15.0),
    ("battery divider, 1 MΩ + 1 MΩ", 1.9),
    ("door pull-up, 1 MΩ, through the shut contact", 3.3),
    ("the cell's protection board", 3.0),
]
PINS = {"battery": "D0", "door": "D1", "boost": "D2", "light": "D3"}


def strip_len():
    return CH_L - 8.0


def strip_watts():
    return STRIP_W_PER_M * strip_len() / 1000


def battery_plan(opens=OPENS, open_s=OPEN_S, bright=BRIGHT):
    w = strip_watts()
    max_power = min(1.0, BOOST_MAX_W / w)
    b = min(bright, max_power)
    led_ma = w * b / BOOST_EFF / CELL_V * 1000
    sleep_ua = sum(v for _, v in SLEEP_UA)
    day = {
        "light": opens * open_s / 3600 * led_ma,
        "awake": opens * (open_s + WAKE_S) / 3600 * AWAKE_MA,
        "checks": 24 / CHECK_H * CHECK_S / 3600 * AWAKE_MA,
        "sleep": sleep_ua / 1000 * 24,
    }
    total = sum(day.values())
    return {"cell_mah": CELL_MAH, "watts": w, "bright": b, "max_power": max_power, "led_ma": led_ma,
            "lumens": w * b * LM_PER_W, "sleep_ua": sleep_ua, "day": day, "mah_day": total,
            "days": CELL_MAH * USABLE / total, "peak_a": w * max_power / BOOST_EFF / 3.0}


PARTS = build_parts()


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    b = body()
    inside = {"stripboard": stripboard(), "XIAO": xiao(), "USB-C": xiao_usb(), "headers": xiao_headers(),
              "MOSFETs": fets(), "small parts": small_parts(), "boost module": boost(), "cell holder": holder(),
              "cell": cell(), "channel": channel(), "board screws": board_screws(), "inserts": inserts()}
    for k, m in inside.items():
        if k == "inserts":          # pressed into undersized holes, as they should be
            continue
        v = vol(b ^ m)
        if v > 0.5:
            bad.append(f"body: the {k} runs into it ({v:.1f} mm³)")
    li = lid()
    for k, m in inside.items():
        if k in ("inserts",):
            continue
        v = vol(li ^ m)
        if v > 0.05:
            bad.append(f"lid: the {k} runs into it ({v:.2f} mm³)")
    if vol(li ^ b) > 0.5:
        bad.append(f"lid: overlaps the body ({vol(li ^ b):.1f} mm³)")
    if vol(holder() ^ cell()) > 0.5:
        bad.append("the cell doesn't sit in its holder")
    top = cell().bounding_box()[5]
    gap = (CELL_Z + CELL_D / 2 + 0.3) - top
    print(f"  body: {X1 + WALL + TAB_L:.0f} × {OW:.1f} × {TOP_Z:.1f} mm with the lid; the cell's top is {gap:.1f} mm "
          f"under the lid's pad; the USB-C's centre is {USB_Z:.1f} mm up, in a {USB_HOLE[0]} × {USB_HOLE[1]} mm port",
          file=sys.stderr)
    # the channel in its socket and its clip: clearance all round
    if vol(channel() ^ far_clip().translate((FAR_CLIP_X, 0, 0))) > 0.01:
        bad.append("far clip: the channel doesn't fit its sleeve")
    # the bed
    for name, m in (("body", body_print()), ("lid", lid_print()), ("far clip", far_clip())):
        bb = m.bounding_box()
        if max(bb[3] - bb[0], bb[4] - bb[1]) > 250:
            bad.append(f"{name}: too long for the P2S bed")
    # the closet
    lx = light_to_world(body()).bounding_box()
    if lx[0] < -CLOSET_W / 2 or light_to_world(end_cap()).bounding_box()[3] > CLOSET_W / 2:
        bad.append("the light is longer than the closet is wide")
    if light_to_world(far_clip().translate((FAR_CLIP_X, 0, 0))).bounding_box()[5] > SHELF_UNDER + 0.01:
        bad.append("the far clip isn't under the shelf")
    gap_s = REED_X0 + REED[0] - (-DOOR[0] / 2 + 1.0)
    if abs(gap_s) > 15:
        bad.append(f"door contact: the magnet is {abs(gap_s):.0f} mm from the switch")
    # power
    pl = battery_plan()
    if pl["max_power"] < 1:
        bad.append(f"power: the strip's {pl['watts']:.1f} W is more than the boost module's {BOOST_MAX_W:g} W; "
                   f"the firmware caps it at {100 * pl['max_power']:.0f} %")
    if pl["days"] < 30:
        bad.append(f"battery: only {pl['days']:.0f} days a charge")
    print(f"  light: {CH_L:.0f} mm bar, {pl['watts']:.1f} W at full, {100 * pl['bright']:.0f} % when the door opens "
          f"(≈{pl['lumens']:.0f} lm, {pl['led_ma']:.0f} mA from the cell); asleep ≈{pl['sleep_ua']:.0f} µA", file=sys.stderr)
    print(f"  battery: {pl['mah_day']:.1f} mAh a day at {OPENS} openings of {OPEN_S:.0f} s "
          f"(light {pl['day']['light']:.1f}, awake {pl['day']['awake']:.1f}, check-ins {pl['day']['checks']:.1f}, "
          f"asleep {pl['day']['sleep']:.1f}); ≈{pl['days']:.0f} days on {CELL_MAH:.0f} mAh", file=sys.stderr)
    return bad


# ================================================================= specs, viewer
PETG_DENSITY = 1.27
LINKS = {"planner": "battery_planner.html", "guide": "closet_build_guide.html", "viewer": "closet_light_viewer.html"}


def grams(m):
    return m.volume() / 1000 * PETG_DENSITY


def specs():
    pl = battery_plan()
    return [
        ("Light", f"{CH_L:.0f} mm of 5 V warm-white COB strip in aluminium channel · {pl['watts']:.1f} W at full · "
                  f"≈{pl['lumens']:.0f} lm at {100 * pl['bright']:.0f} %"),
        ("Battery", f"One protected 18650, {CELL_MAH:.0f} mAh · charges through the XIAO's USB-C · "
                    f"≈{pl['days']:.0f} days a charge at {OPENS} openings a day · estimated, not measured"),
        ("Door", f"MC-38 magnetic contact · on as the door opens, off as it shuts, and after {MAX_ON_MIN} min if it's "
                 "left open"),
        ("Asleep", f"≈{pl['sleep_ua']:.0f} µA with the door shut · wakes every {CHECK_H:g} h to report the battery"),
        ("Control", "XIAO ESP32-C6 · ESPHome over Thread as an end device · deep sleep between openings"),
        ("Size", f"Body {X1 + WALL + TAB_L:.0f} × {OW:.0f} × {TOP_Z:.0f} mm · {X1 + WALL + TAB_L + CH_L - SOCKET + 2:.0f} mm "
                 "long in all"),
        ("Print", f"≈{grams(body()) + grams(lid()) + grams(far_clip()):.0f} g PETG solid · no supports"),
    ]


def write_viewer(parts, path):
    pl = battery_plan()
    x0, x1 = ch_x()
    model = {
        "light": {"c": light_pt(((x0 + x1) / 2, 0, CH_H + 0.6)), "w": CH_L - 8, "d": 12.0},
        "behaviour": {"bright": round(pl["bright"], 2), "fade_in": 0.4, "fade_out": 1.0, "boot": 0.25,
                      "max_on": MAX_ON_MIN, "sleep_ua": round(pl["sleep_ua"]), "watts": round(pl["watts"] * pl["bright"], 2)},
        "views": {"closet": [[-900, -3300, 1750], [-80, 250, 1350]],
                  "light": [[-520, -260, 1290], [-60, 330, 1655]],
                  "inside": [[-90, 170, 1320], [-145, 330, 1686]],
                  "sensor": [[-230, 330, 1790], [-400, 0, 1850]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = None
        if p["kind"] == "printed":
            g = round(grams({"body": body, "lid": lid, "far_clip": far_clip}[key]()), 1)
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "pivot")}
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
COLORS = {"printed_white": "#ebe8e1", "alu": "#c9ced3", "strip": "#f3e6c4", "led": "#ffe6b0", "diffuser": "#f4f4f2",
          "nylon": "#2a2a2a", "cable": "#26282a", "cable_white": "#e6e6e2", "steel": "#9aa0a6", "brass": "#c9a24a",
          "pcb_strip": "#c08a4a", "pcb_black": "#1d1f1e", "module": "#2d4a6b", "fet": "#202224", "resistor": "#cbb98a",
          "holder": "#1c1c1c", "cell": "#2f6db5", "sensor": "#f2f2ef", "wall": "#ecebe6", "door": "#f6f4ef",
          "wood": "#c9a878", "chrome": "#b7bcc2", "cloth_a": "#4f5d75", "cloth_b": "#b65c48", "cloth_c": "#d9cbb0",
          "cloth_d": "#2e3b33", "storage": "#cfc4b2"}


def render_previews(parts):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    def shot(name, items, cam, size=(1400, 1050), bg="#f1ede6"):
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

    def swung(m, deg):
        px, py, pz = DOOR_PIVOT
        return m.rotate((0, 0, deg)).translate((px, py, pz))

    scene = []
    for p in PARTS:
        m = parts[p["key"]]
        if p["pivot"]:
            m = swung(m, 75)
        if p["key"] in ("front", "casing"):
            m = m ^ box(-2000, -500, 0, 2000, 500, 1100)        # cut the wall away above the knees, to see in
        scene.append((m, p["mat"], 0.55 if p["mat"] == "diffuser" else 1))
    shot("closet", scene, [(-1200, -2300, 1600), (0, 250, 1350), (0, 0, 1)], size=(1200, 1300))
    near = [(parts[k], m, 1) for k, m in (("shelf", "wood"), ("body", "printed_white"), ("lid", "printed_white"),
                                          ("channel", "alu"), ("strip", "strip"), ("end_cap", "nylon"),
                                          ("far_clip", "printed_white"), ("lid_screws", "steel"),
                                          ("wood_screws", "steel"), ("door_lead", "cable_white"))]
    near.append((parts["diffuser"], "diffuser", 0.6))
    shot("light", near, [(-480, -150, 1420), (-40, 330, 1670), (0, 0, 1)], size=(1400, 800))
    inside = [(body(), "printed_white", 1), (stripboard(), "pcb_strip", 1), (xiao() + xiao_usb(), "pcb_black", 1),
              (xiao_headers(), "nylon", 1), (fets(), "fet", 1), (small_parts(), "resistor", 1), (boost(), "module", 1),
              (holder(), "holder", 1), (cell(), "cell", 1), (wires_inside(), "cable", 1), (inserts(), "brass", 1),
              (board_screws(), "steel", 1)]
    shot("inside", inside, [(60, -150, 170), (95, 0, 8), (0, 0, 1)], size=(1500, 700))
    shot("usb_end", inside, [(-90, -70, 60), (20, 0, 12), (0, 0, 1)], size=(900, 700))
    shot("closed", [(body(), "printed_white", 1), (lid(), "printed_white", 1), (lid_screws(), "steel", 1),
                    (channel() ^ box(0, -20, -1, X1 + 60, 20, 20), "alu", 1),
                    (diffuser() ^ box(0, -20, -1, X1 + 60, 20, 20), "diffuser", 0.7)],
         [(-110, -170, 120), (90, 0, 10), (0, 0, 1)], size=(1400, 800))
    shot("sensor", [(parts["front"], "wall", 1), (parts["reed"], "sensor", 1), (swung(parts["door"], 0), "door", 1),
                    (swung(parts["magnet"], 0), "sensor", 1), (parts["door_lead"], "cable_white", 1)],
         [(-250, 330, 1780), (-400, 0, 1850), (0, 0, 1)], size=(900, 800))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG


def petg_config():
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    return M.BAMBU_CONFIG                       # P2S, Bambu PETG, 0.20 mm Standard


def body_print():
    return body().translate((WALL + TAB_L, 0, 0))


def lid_print():
    m = lid().rotate((180, 0, 0))
    return m.translate((0, 0, -m.bounding_box()[2]))


def fit_plates():
    """PLA, before the set: the body's two ends (the USB-C port against the XIAO, and the channel's socket against
    your channel) and the far clip."""
    near = body() ^ box(-WALL - TAB_L - 1, -40, -1, 30.0, 40, RIM_Z + 1)
    far = body() ^ box(IL - 6, -40, -1, X1 + 1, 40, RIM_Z + 1)
    return [("1 Fit check - USB end, socket end, far clip", [("USB end", near), ("Socket end", far), ("Far clip", far_clip())])]


def petg_plates():
    return [("1 Closet light - body, lid, far clip", [("Body", body_print()), ("Lid", lid_print()), ("Far clip", far_clip())])]


# ================================================================= planner
STRIPS = [
    {"key": "cob8", "label": "5 V COB, 8 W/m", "wpm": 8.0, "lmw": 100},
    {"key": "cob10", "label": "5 V COB, 10 W/m", "wpm": 10.0, "lmw": 100},
    {"key": "smd6", "label": "5 V 2835, 60/m, 6 W/m", "wpm": 6.0, "lmw": 110},
    {"key": "custom", "label": "Something else", "wpm": 8.0, "lmw": 90},
]


def write_planner(path):
    pl = battery_plan()
    plan = {"cell_mah": CELL_MAH, "usable": USABLE, "cell_v": CELL_V, "boost_eff": BOOST_EFF, "boost_max_w": BOOST_MAX_W,
            "length": CH_L, "trim": CH_L - strip_len(), "bright": BRIGHT, "opens": OPENS, "open_s": OPEN_S,
            "wake_s": WAKE_S, "awake_ma": AWAKE_MA, "check_h": CHECK_H, "check_s": CHECK_S, "max_on": MAX_ON_MIN,
            "sleep": [{"what": k, "ua": v} for k, v in SLEEP_UA], "strips": STRIPS, "max_length": CLOSET_W - 2 * 200,
            "check": {"days": round(pl["days"], 1), "mah_day": round(pl["mah_day"], 2)}}
    tpl = open(os.path.join(HERE, "battery_planner_template.html")).read()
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


def write_bom():
    rows = bom_rows()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Closet light: bill of materials", "",
          f"Generated by `closet_light.py` from `bom.csv` and the model, for one light with a {CH_L:.0f} mm bar.",
          "Prices are rough (US dollars, 2026-12-07).", "",
          "## Printed (PETG)", "", "| Part | PETG |", "| --- | ---: |",
          f"| Body | {grams(body()):.0f} g |", f"| Lid | {grams(lid()):.0f} g |", f"| Far clip | {grams(far_clip()):.1f} g |",
          "", "Weights are for solid parts; the README has the sliced time and weight.", ""]
    for section, title in (("light", "The light"), ("power", "Power"), ("board", "The stripboard"),
                           ("door", "The door contact"), ("fixing", "Fixing")):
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
    write_viewer(parts, os.path.join(OUT, "closet_light_viewer.html"))
    write_planner(os.path.join(OUT, "battery_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "closet_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(petg_plates(), os.path.join(OUT, "closet_light_petg_set.3mf"), petg_config())
    render_previews(parts)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "closet_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "closet_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
