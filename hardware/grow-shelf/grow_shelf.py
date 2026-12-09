"""
Grow light shelf - concept model.

A seed-starting rack: an ordinary chrome wire shelving unit with dimmable full-spectrum LED bars hung under each
shelf, lighting the trays on the shelf below. Home Assistant runs it through ESPHome: each level is a light of its
own, the controller keeps the day length on its own clock with a sunrise and sunset fade, and it reports each level's
light hours and daily light integral (DLI).

Printed (PETG, since the bars run warm; PLA first to check the fits):
  bar clip        - snaps onto one of the shelf's wires and holds an aluminium LED channel below it, LEDs down.
  junction clip   - snaps onto two of the shelf's wires and holds two WAGO 221-415s: the level's + and - bus, where
                    the bars' leads and the feed from the box meet.
  post clip       - holds a level's feed cable to a 1 in (25.4 mm) shelf post.
  tray riser      - a stackable 25 mm foot, four under a tray, to bring the seedlings up to the light.
  controller box  - sits on the top shelf, tied to its wires. Inside: the V2 control board, a four-channel MOSFET
                    driver on stripboard, three WAGO buses and the fuses. Eight 1/4 in NPT glands as strain reliefs.
  box lid         - vented, four M3 screws into heat-set inserts.
Bought: 12 V white LED strip (CRI 90+), aluminium channel, 12 V plug-in supplies (Mean Well GST), WAGO 221-415s, ATM
fuse holders, the driver's parts. See bom.csv.

Parametric: the shelf, the bars and the wire. Measure your shelf first: WIRE_D and MESH_PITCH set the clips' jaws.
    ../../.venv/bin/python grow_shelf.py                    # 48 x 24 in shelf, six 1000 mm bars a level
    ../../.venv/bin/python grow_shelf.py --bars 5           # five bars a level
    ../../.venv/bin/python grow_shelf.py --quick            # checks only

Frames: "world": Z up, the floor at z = 0, X along the shelf's length, -Y the front, the rack centred on the origin.
A clip is drawn in its own frame (its wire's centre on the X axis) and placed with place(). The controller box is
drawn in its print pose (floor on the bed, the gland wall at -Y) and turned onto the top shelf with box_to_world().

Run:   ../../.venv/bin/python grow_shelf.py  ->  out/grow_shelf_viewer.html, out/shelf_planner.html,
       out/grow_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
import spotlight as v1  # noqa: E402  shapes, the gland, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the control board and its parts
from spotlight import box, poly, wire  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the shelf (measure yours)
SHELF_L, SHELF_D = 1219.2, 609.6   # 48 x 24 in: four 1020 trays across it
POST_D = 25.4                      # 1 in posts
POST_IN = 12.7                     # post centres in from the shelf's corners
WIRE_D = 4.0                       # the mesh wires the clips snap onto. Measure yours with calipers
MESH_PITCH = 25.4                  # between the mesh wires, centre to centre; they run along the shelf (X)
FRAME_D = 28.0                     # the perimeter frame's depth under the mesh
TRUSS_D = 30.0                     # the trusses under the mesh, front to back, bottom below the wires' centres
TRUSS_X = (-SHELF_L / 4, SHELF_L / 4)
N_SHELVES = 4
SHELF_Z0 = 150.0                   # the bottom shelf's wires above the floor
SHELF_GAP = _arg("--gap", 304.8)   # 12 in between shelves: wire shelving moves in 1 in steps
SHELF_Z = [SHELF_Z0 + k * SHELF_GAP for k in range(N_SHELVES)]
LEVELS = N_SHELVES - 1             # the top shelf holds the box and the supplies; each one under it is lit
POST_H = SHELF_Z[-1] + 160.0

# ================================================================= the bars
BARS = _arg("--bars", 6)           # bars under each lit shelf
BAR_L = _arg("--bar-length", 1000.0)   # a 1 m length of channel as it comes; the strip is cut to fit at its marks
CH_W, CH_H, CH_T = 17.0, 7.0, 1.2  # aluminium U channel for 10 mm strip: outside width, height, wall
STRIP_W, STRIP_T = 10.0, 1.6       # the strip and its LEDs, on the channel's floor
STRIP_W_PER_M = 14.4               # 12 V, 120 LEDs/m 2835: the strip's own rating. The planner takes yours
CLIP_IN = 100.0                    # bar clips this far in from each end of a bar
CLIP_MAX_SPAN = 900.0              # a clip at least this often along a bar

# ================================================================= bar clip (clip frame: the wire on the X axis)
CLIP_T = 12.0                      # along the wire
JAW_FIT = 0.15                     # radial clearance round the wire
JAW_WALL = 2.0
JAW_MOUTH = 0.75 * WIRE_D          # the opening the wire snaps through; it faces sideways (+Y), away from the load
STEM_W = 4.0
DROP = TRUSS_D + 6.0               # the wire's centre to the channel's top: the bars pass under the trusses
CH_FIT = 0.15                      # each side, channel in the cradle
CRADLE_WALL, CRADLE_TOP = 1.6, 2.0
LIP, LIP_T = 0.6, 1.2              # the lips under the channel's edges; the walls flex 0.6 mm to snap it in

# ================================================================= junction clip
WAGO = (30.2, 18.6, 8.4)           # WAGO 221-415 lying flat: 5 ports wide, deep (entry to back), thick
J_WALL = 2.0
J_DROP = 16.0                      # the wires' centres to the holder's top
J_X = SHELF_L / 2 - 55.0           # its centre, past the bars' ends

# ================================================================= post clip
POST_FIT = 0.3
PCLIP_T, PCLIP_WALL = 10.0, 2.4
FEED_D = 7.5                       # a 2-core 14 AWG feed cable: measure yours
PCLIP_MOUTH = 0.8 * POST_D

# ================================================================= tray riser
TRAY = (275.0, 535.0, 60.0)        # a 1020 tray: 10-3/4 x 21 in, 2-3/8 in deep
TRAYS_PER_SHELF = 4
CELLS = (6, 12)                    # a 72-cell insert
SEEDLING_H = 40.0
RISER = (56.0, 56.0, 25.0)         # one step: length, width, height
RISER_WALL = 2.4
RISER_RING = (1.6, 6.0)            # the stacking ring on top: wall, height
RISER_FIT = 0.3                    # each side, the ring inside the next riser
RISER_STEPS_SCENE = (1, 0, 1)      # risers under each lit level's trays in the scene
PLANT_GAP = 150.0                  # LEDs to the plants' tops: the planner's default, and the sums below

# ================================================================= controller box (box frame: floor on the bed)
BOX_WI, BOX_HI, BOX_DI = 224.0, 146.0, 58.0    # inside: X, Y, floor to rim
BOX_WALL, BOX_FLOOR, BOX_RI = 3.0, 3.0, 3.0
RIM_Z = BOX_FLOOR + BOX_DI
LID_T, LID_PLUG = 3.0, 2.0
BOSS_R = 5.5
INSERT_D, INSERT_DEPTH = v2.INSERT_D, 7.0      # M3 heat-set inserts, as V2 and the eave box
BOSSES = [(sx * (BOX_WI / 2 - BOSS_R + 0.5), sy * (BOX_HI / 2 - BOSS_R + 0.5)) for sx in (-1, 1) for sy in (-1, 1)]
GLAND_WALL = v1.GLAND_WALL                     # 2.0 where a gland goes through, so its locknut gets its thread
ENTRY_X = [-84.0 + 24.0 * k for k in range(8)]
ENTRY_Z = BOX_FLOOR + 21.0
ENTRIES = ["Supply 1 in", "Supply 2 in", "Supply 3 in", "Level 1", "Level 2", "Level 3", "Supply 4 (spare)",
           "Level 4 (spare)"]
TIE_SLOTS = [(sx * 80.0, sy * 50.0) for sx in (-1, 1) for sy in (-1, 1)]   # zip ties through the floor round a wire
TIE_SLOT = (4.0, 2.5, 12.0)                    # each slot: length, width; the two of a pair this far apart (Y)

STANDOFF_H, STANDOFF_R = 32.0, 4.0             # J1's plug hangs 20 mm under the V2 board
BOARD_C = (-BOX_WI / 2 + 47.0, 22.0)
BOARD_Z0 = BOX_FLOOR + STANDOFF_H
DRV = (80.0, 56.0, 1.6)                        # the driver's stripboard
DRV_C = (54.0, 34.0)
DRV_Z0 = BOX_FLOOR + 10.0
DRV_HOLES = [(sx * (DRV[0] / 2 - 4.0), sy * (DRV[1] / 2 - 4.0)) for sx in (-1, 1) for sy in (-1, 1)]
WAGO_X = (-100.0, -64.0)                       # left edges: supply 1's + bus, the GND bus
WAGO_Y0 = -BOX_HI / 2 + 14.0                   # their wire entries face the glands
WAGO_Z0 = BOX_FLOOR + 6.0
FUSE = (11.0, 30.0, 9.0)                       # ATM inline fuse holder with its cap: x, y, z
FUSE_X = [16.0, 32.0, 48.0, 64.0, 80.0]
FUSE_Y0, FUSE_Z0 = -BOX_HI / 2 + 13.0, BOX_FLOOR + 2.0
RACK_H = 8.0
VENT_SLOT = (60.0, 3.0)
VENT_ROWS = 7

# ================================================================= the room, for the scene
BOX_AT = (-260.0, 40.0)            # the box's centre on the top shelf, x and y
PSU = (175.0, 72.0, 35.0)          # Mean Well GST160A12: length, width, height
PSU_AT = [(40.0 + 110.0 * k, 0.0) for k in range(3)]   # one a level, lying front to back


# ================================================================= helpers
def rrect(L, W, r):
    return CrossSection.square((L - 2 * r, W - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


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


def circle(r, y=0.0, z=0.0, seg=SEG):
    return CrossSection.circle(r, seg).translate((y, z))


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


# ================================================================= where things go (world)
def mesh_ys():
    """The mesh wires across the shelf (they run along X)."""
    n = int(round((SHELF_D - 2 * MESH_PITCH / 2) / MESH_PITCH)) + 1
    y0 = -(n - 1) * MESH_PITCH / 2
    return [y0 + k * MESH_PITCH for k in range(n)]


def snap_y(y):
    """The nearest wire. Half-way between two (as an even spread often is), take the outer one, so the bars stay
    symmetric about the centre and the tray edges get the most."""
    return min(mesh_ys(), key=lambda w: (round(abs(w - y), 6), -abs(w)))


def bar_ys():
    """Bars spread evenly across the shelf's depth, each on its nearest wire."""
    return [snap_y(-SHELF_D / 2 + SHELF_D * (i + 0.5) / BARS) for i in range(BARS)]


def clip_xs():
    n = max(2, math.ceil((BAR_L - 2 * CLIP_IN) / CLIP_MAX_SPAN) + 1)
    xs = [-(BAR_L / 2 - CLIP_IN) + k * (BAR_L - 2 * CLIP_IN) / (n - 1) for k in range(n)]
    out = []
    for x in xs:                    # off the trusses: they're in the way of the jaw
        for t in TRUSS_X:
            if abs(x - t) < CLIP_T / 2 + 8:
                x = t + math.copysign(CLIP_T / 2 + 8, x - t if x != t else 1)
        out.append(x)
    return out


def junction_ys():
    ys = mesh_ys()
    return ys[-3], ys[-2]           # the second and third wires in from the back


def wire_z(shelf):
    return SHELF_Z[shelf]


def place(m, x, y, z):
    """A clip-frame part onto the wire at (y, z), at x along it."""
    return m.translate((x, y, z))


def tray_xs():
    return [-(TRAYS_PER_SHELF - 1) * TRAY[0] / 2 + k * TRAY[0] for k in range(TRAYS_PER_SHELF)]


# ================================================================= bar clip
def jaw_cs(y=0.0):
    """The C round a wire at (y, 0), its mouth facing +Y with a lead-in."""
    r_in, r_out = WIRE_D / 2 + JAW_FIT, WIRE_D / 2 + JAW_FIT + JAW_WALL
    ring = circle(r_out, y) - circle(r_in, y)
    mouth = poly([(y + 0.3, -JAW_MOUTH / 2), (y + r_out + 0.6, -JAW_MOUTH / 2 - 1.2),
                  (y + r_out + 0.6, JAW_MOUTH / 2 + 1.2), (y + 0.3, JAW_MOUTH / 2)])
    return ring - mouth


def cradle_cs():
    """The U the channel snaps up into, its top at -DROP."""
    wi = CH_W / 2 + CH_FIT
    wo = wi + CRADLE_WALL
    zb = -DROP - CH_H
    outer = rect(-wo, zb - LIP_T, wo, -DROP + CRADLE_TOP)
    slot = rect(-wi, zb - 0.05, wi, -DROP)
    mouth = rect(-(wi - LIP), zb - LIP_T - 1, wi - LIP, zb)
    leads = [poly([(s * (wi - LIP), zb - LIP_T - 0.01), (s * (wi + 0.01), zb - LIP_T - 0.01), (s * (wi - LIP), zb - LIP_T + LIP + 0.3)])
             for s in (-1, 1)]
    out = outer - slot - mouth
    for c in leads:
        out = out - c
    return out


def bar_clip():
    r_out = WIRE_D / 2 + JAW_FIT + JAW_WALL
    stem = rect(-STEM_W / 2, -DROP + CRADLE_TOP - 0.5, STEM_W / 2, -(WIRE_D / 2 + JAW_FIT) - 0.2)
    cs = jaw_cs() + stem + cradle_cs()
    # a fillet's worth where the stem meets the jaw, so it doesn't snap there
    cs = cs + (circle(r_out) ^ rect(-r_out, -r_out, r_out, -(WIRE_D / 2 + JAW_FIT)))
    return yz_prism(cs, -CLIP_T / 2, CLIP_T / 2)


def channel():
    """A length of the aluminium channel, open side down, its top at -DROP (clip frame), from -BAR_L/2 to BAR_L/2."""
    w, h, t = CH_W / 2, CH_H, CH_T
    cs = rect(-w, -DROP - h, w, -DROP) - rect(-w + t, -DROP - h - 1, w - t, -DROP - t)
    return yz_prism(cs, -BAR_L / 2, BAR_L / 2)


def strip():
    z = -DROP - CH_T
    return yz_prism(rect(-STRIP_W / 2, z - STRIP_T, STRIP_W / 2, z), -BAR_L / 2 + 6, BAR_L / 2 - 6)


def strip_leds():
    """The LEDs' faces, the part that glows."""
    z = -DROP - CH_T - STRIP_T
    return yz_prism(rect(-1.6, z - 0.3, 1.6, z), -BAR_L / 2 + 8, BAR_L / 2 - 8)


def end_caps():
    w, h = CH_W / 2, CH_H
    caps = [box(s * (BAR_L / 2) - (0 if s > 0 else 2.0), -w, -DROP - h, s * (BAR_L / 2) + (2.0 if s > 0 else 0), w, -DROP)
            for s in (-1, 1)]
    return union(caps)


# ================================================================= junction clip
def junction_clip():
    """Two jaws on neighbouring wires (so it can't turn on one), a holder under them with two pockets: the WAGOs push
    up into them, entries toward the bars (-X), levers down. A zip tie through the slot keeps them in."""
    ya, yb = junction_ys()
    yc = (ya + yb) / 2
    jaws = union([yz_prism(jaw_cs(y - yc), -CLIP_T / 2, CLIP_T / 2) for y in (ya, yb)])
    w = 2 * WAGO[0] + 3 * J_WALL
    d = WAGO[1] + J_WALL
    h = WAGO[2] + J_WALL
    z1 = -J_DROP
    holder = box(-d / 2, -w / 2, z1 - h, d / 2, w / 2, z1)
    stems = union([box(-CLIP_T / 2, y - yc - STEM_W / 2, z1 - 0.5, CLIP_T / 2, y - yc + STEM_W / 2, -(WIRE_D / 2 + JAW_FIT) - 0.2)
                   for y in (ya, yb)])
    pockets = []
    for k in range(2):
        y0 = -w / 2 + J_WALL + k * (WAGO[0] + J_WALL)
        pockets.append(box(-d / 2 - 1, y0, z1 - h - 1, -d / 2 + WAGO[1] + 0.2, y0 + WAGO[0] + 0.2, z1 - J_WALL))
    tie = box(-3.0, -w / 2 - 1, z1 - J_WALL - 0.01, 3.0, w / 2 + 1, z1 - J_WALL + 1.2)   # a channel across the top
    tie_holes = [box(-3.0, s * (w / 2 - J_WALL / 2) - 0.9, z1 - h - 1, 3.0, s * (w / 2 - J_WALL / 2) + 0.9, z1 + 1)
                 for s in (-1, 1)]
    return (union([jaws, stems, holder]) - union(pockets + [tie] + tie_holes)).translate((0, yc, 0))


def junction_wagos():
    ya, yb = junction_ys()
    yc = (ya + yb) / 2
    w = 2 * WAGO[0] + 3 * J_WALL
    d = WAGO[1] + J_WALL
    out = []
    for k in range(2):
        y0 = -w / 2 + J_WALL + k * (WAGO[0] + J_WALL) + 0.1
        out.append(box(-d / 2 - 0.3, y0, -J_DROP - J_WALL - WAGO[2] - 0.6, -d / 2 - 0.3 + WAGO[1], y0 + WAGO[0],
                       -J_DROP - J_WALL - 0.1))
    return union(out).translate((0, yc, 0))


# ================================================================= post clip (post frame: the post on the Z axis)
def post_clip():
    """A C round the post, and a smaller C for the feed, facing out from the shelf's corner."""
    r_in = POST_D / 2 + POST_FIT
    r_out = r_in + PCLIP_WALL
    ring = CrossSection.circle(r_out, 96) - CrossSection.circle(r_in, 96)
    ring = ring - poly([(0, -PCLIP_MOUTH / 2), (r_out + 3, -PCLIP_MOUTH / 2 - 2.5), (r_out + 3, PCLIP_MOUTH / 2 + 2.5),
                        (0, PCLIP_MOUTH / 2)])
    fc = r_out + FEED_D / 2 + 0.4
    f_in, f_out = FEED_D / 2 + 0.2, FEED_D / 2 + 0.2 + 1.8
    feed = CrossSection.circle(f_out, 48).translate((-fc, 0)) - CrossSection.circle(f_in, 48).translate((-fc, 0))
    feed = feed - poly([(-fc, 0.2), (-fc - 0.8 * FEED_D / 2, f_out + 1), (-fc + 0.8 * FEED_D / 2, f_out + 1)])
    web = CrossSection.square((fc - f_in - r_in + 1.0, 4.0)).translate((-fc + f_in - 0.5, -2.0))
    web = web - CrossSection.circle(r_in, 96) - CrossSection.circle(f_in, 48).translate((-fc, 0))
    return (ring + feed + web).extrude(PCLIP_T)


# ================================================================= tray riser
def tray_riser():
    """A hollow square tube with a roof and a cross inside. A ring on the roof fits up inside the next one's open
    bottom, so they stack; the cross stops short of the bottom to leave room for it."""
    L, W, H = RISER
    t, roof = RISER_WALL, 2.0
    inner = rrect(L - 2 * t, W - 2 * t, 1.6)
    tube = slab(rrect(L, W, 4.0), 0, H) - slab(inner, -1, H - roof)
    web = union([box(-L / 2 + 1, -0.8, RISER_RING[1] + 0.6, L / 2 - 1, 0.8, H - roof + 0.01),
                 box(-0.8, -W / 2 + 1, RISER_RING[1] + 0.6, 0.8, W / 2 - 1, H - roof + 0.01)]) ^ slab(inner, 0, H)
    ro = rrect(L - 2 * t - 2 * RISER_FIT, W - 2 * t - 2 * RISER_FIT, 1.3)
    ring = slab(ro, H - 0.01, H + RISER_RING[1]) - slab(ro.offset(-RISER_RING[0], JoinType.Round), H, H + RISER_RING[1] + 1)
    return tube + web + ring


# ================================================================= the driver board (box frame)
def driver_board():
    x, y = DRV_C
    b = box(x - DRV[0] / 2, y - DRV[1] / 2, DRV_Z0, x + DRV[0] / 2, y + DRV[1] / 2, DRV_Z0 + DRV[2])
    holes = [cyl(1.6, DRV_Z0 - 1, DRV_Z0 + DRV[2] + 1, x + hx, y + hy, 16) for hx, hy in DRV_HOLES]
    return b - union(holes)


def driver_parts():
    """U1 74HCT125 in a socket, four IRLB8721 standing in a row, OUT1-4 in a 4-pole screw block at the edge toward
    the glands, the six-wire input from J4, and the source bus with its lead to the GND WAGO."""
    x, y = DRV_C
    z = DRV_Z0 + DRV[2]
    parts = [box(x - 30.0, y + 10.0 - 4.5, z, x - 30.0 + 19.0, y + 10.0 + 4.5, z + 8.5)]          # U1 and socket
    for k in range(4):
        cx = x - 8.0 + 13.0 * k
        parts.append(box(cx - 5.1, y + 8.0, z + 3.0, cx + 5.1, y + 12.5, z + 18.3))               # TO-220 body
        parts.append(box(cx - 5.1, y + 8.0, z + 18.3, cx + 5.1, y + 9.3, z + 24.5))               # its tab
        parts.append(box(cx - 5.2, y + 9.3, z + 6.0, cx + 5.2, y + 22.0, z + 25.0))               # clip-on heat sink
    parts.append(box(x - 10.16, y - DRV[1] / 2 + 1.0, z, x + 10.16, y - DRV[1] / 2 + 9.0, z + 10.0))   # OUT1-4
    parts.append(box(x + 18.0, y - DRV[1] / 2 + 1.0, z, x + 28.16, y - DRV[1] / 2 + 9.0, z + 10.0))   # GND, 2-pole
    parts.append(box(x - 36.0, y - 12.0, z, x - 33.4, y + 3.24, z + 8.5))                         # input header
    return union(parts)


# ================================================================= controller box
def inner_cs(grow=0.0):
    return rrect(BOX_WI + 2 * grow, BOX_HI + 2 * grow, BOX_RI + grow)


def box_body():
    """Print it floor down. The gland holes print sideways in the -Y wall: clean the top of each if it sags."""
    outer = slab(inner_cs(BOX_WALL), 0, RIM_Z)
    cavity = slab(inner_cs(), BOX_FLOOR, RIM_Z + 1)
    m = outer - cavity
    # the gland wall is thinned from outside where the glands go through, so each locknut gets its thread
    m = m - box(-BOX_WI / 2 + 6, -BOX_HI / 2 - BOX_WALL - 1, BOX_FLOOR + 6, BOX_WI / 2 - 6, -BOX_HI / 2 - GLAND_WALL, RIM_Z - 8)
    cuts = []
    for x in ENTRY_X:
        cuts.append(Manifold.cylinder(20, v1.GLAND_HOLE_D / 2, circular_segments=48).rotate((90, 0, 0))
                    .translate((x, -BOX_HI / 2 + 5, ENTRY_Z)))
    for x, y in TIE_SLOTS:
        for s in (-1, 1):
            cuts.append(box(x - TIE_SLOT[0] / 2, y + s * TIE_SLOT[2] / 2 - TIE_SLOT[1] / 2, -1,
                            x + TIE_SLOT[0] / 2, y + s * TIE_SLOT[2] / 2 + TIE_SLOT[1] / 2, BOX_FLOOR + 1))
    m = m - union(cuts)
    bosses = [cyl(BOSS_R, BOX_FLOOR - 0.01, RIM_Z, x, y, 32) - cyl(INSERT_D / 2, RIM_Z - INSERT_DEPTH, RIM_Z + 1, x, y, 32)
              for x, y in BOSSES]
    return m + union(bosses + standoffs() + drv_standoffs() + [wago_holder(), fuse_rack()])


def rod_holes():
    cx, cy = BOARD_C
    return [(cx + x, cy + y) for x, y in v2.RODS]


def standoffs():
    return [cyl(STANDOFF_R, BOX_FLOOR - 0.01, BOARD_Z0, x, y, 32) - cyl(INSERT_D / 2, BOARD_Z0 - 6, BOARD_Z0 + 1, x, y, 32)
            for x, y in rod_holes()]


def drv_holes():
    return [(DRV_C[0] + x, DRV_C[1] + y) for x, y in DRV_HOLES]


def drv_standoffs():
    return [cyl(3.5, BOX_FLOOR - 0.01, DRV_Z0, x, y, 32) - cyl(INSERT_D / 2, DRV_Z0 - 6, DRV_Z0 + 1, x, y, 32)
            for x, y in drv_holes()]


def wago_holder():
    """A block on the floor with three pockets: the WAGOs lie in them levers up, wire entries toward the glands."""
    x0, x1 = WAGO_X[0] - 3, WAGO_X[-1] + WAGO[0] + 3
    y0, y1 = WAGO_Y0, WAGO_Y0 + WAGO[1] + 3
    blk = box(x0, y0, BOX_FLOOR - 0.01, x1, y1, WAGO_Z0 + 5.0)
    pockets = [box(x - 0.2, y0 - 1, WAGO_Z0, x + WAGO[0] + 0.2, WAGO_Y0 + WAGO[1] + 0.2, WAGO_Z0 + 10) for x in WAGO_X]
    return blk - union(pockets)


def fuse_rack():
    """Ribs between the fuse holders; a zip tie round each holder and its rib holds it."""
    xs = [FUSE_X[0] - FUSE[0] / 2 - 3.2] + [x + FUSE[0] / 2 + 0.2 for x in FUSE_X]
    ribs = [box(x, FUSE_Y0, BOX_FLOOR - 0.01, x + 3.0, FUSE_Y0 + FUSE[1], BOX_FLOOR + RACK_H) for x in xs]
    base = box(xs[0], FUSE_Y0, BOX_FLOOR - 0.01, xs[-1] + 3.0, FUSE_Y0 + FUSE[1], FUSE_Z0)
    return union(ribs + [base])


def lid():
    """Print it face down. A shallow plug locates it in the opening; slots over the driver and the board let the
    warm air out."""
    plate = slab(inner_cs(BOX_WALL), RIM_Z, RIM_Z + LID_T)
    plug = slab(inner_cs(-0.4), RIM_Z - LID_PLUG, RIM_Z + 0.01)
    plug = plug - slab(inner_cs(-0.4 - 2.0), RIM_Z - LID_PLUG - 1, RIM_Z - 0.6)
    holes = [cyl(1.7, RIM_Z - 3, RIM_Z + LID_T + 1, x, y, 24) for x, y in BOSSES]
    cb = [cyl(BOSS_R + 0.4, RIM_Z - LID_PLUG - 1, RIM_Z + 0.01, x, y, 32) for x, y in BOSSES]   # clear of the bosses
    slots = []
    for cx in (BOARD_C[0], DRV_C[0]):
        for k in range(VENT_ROWS):
            y = 8.0 + (k - (VENT_ROWS - 1) / 2) * 9.0 + 22.0
            slots.append(box(cx - VENT_SLOT[0] / 2, y - VENT_SLOT[1] / 2, RIM_Z - 3, cx + VENT_SLOT[0] / 2,
                             y + VENT_SLOT[1] / 2, RIM_Z + LID_T + 1))
    return (plate + plug) - union(holes + cb + slots)


def box_screws():
    return union([cyl(2.75, RIM_Z + LID_T, RIM_Z + LID_T + 2.4, x, y, 24) + cyl(1.5, RIM_Z - 6, RIM_Z + LID_T, x, y, 16)
                  for x, y in BOSSES])


def box_inserts():
    pts = [(x, y, RIM_Z) for x, y in BOSSES] + [(x, y, BOARD_Z0) for x, y in rod_holes()] + \
          [(x, y, DRV_Z0) for x, y in drv_holes()]
    return union([cyl(INSERT_D / 2 + 0.3, z - 5.7, z, x, y, 24) - cyl(1.5, z - 6, z + 1, x, y, 16) for x, y, z in pts])


def _board_place(m):
    """V2's board frame (front face +Z, back face at z = PCB_Z0) onto its standoffs, J1 toward the glands."""
    return m.translate((0, 0, BOARD_Z0 - v2.PCB_Z0)).rotate((0, 0, 180)).translate((*BOARD_C, 0))


def board():
    return _board_place(v2.pcb())


def board_parts():
    return _board_place(union([v2.tb_in(), v2.power_parts(), v2.logic_parts(), v2.xiao_socket()]))


def board_xiao():
    return _board_place(v2.xiao_board() + v2.xiao_metal())


def board_screws():
    pts = [(x, y, BOARD_Z0 + v2.PCB_T) for x, y in rod_holes()] + [(x, y, DRV_Z0 + DRV[2]) for x, y in drv_holes()]
    return union([cyl(2.75, z, z + 2.4, x, y, 24) for x, y, z in pts])


def _entry(m, x):
    """A part made on V1's gland frame (wall at z 0..wall, outside at z < 0) into the -Y wall at x."""
    return m.rotate((-90, 0, 0)).translate((x, -BOX_HI / 2 - GLAND_WALL, ENTRY_Z))


def glands():
    return union([_entry(v1.gland(), x) for x in ENTRY_X])


def wagos():
    out = []
    for x in WAGO_X:
        body = box(x, WAGO_Y0, WAGO_Z0, x + WAGO[0], WAGO_Y0 + WAGO[1], WAGO_Z0 + WAGO[2])
        levers = [box(x + 0.8 + 6.05 * k, WAGO_Y0 + 3, WAGO_Z0 + WAGO[2], x + 5.2 + 6.05 * k, WAGO_Y0 + WAGO[1] - 1,
                      WAGO_Z0 + WAGO[2] + 1.2) for k in range(5)]
        out.append(body + union(levers))
    return union(out)


def fuses():
    return union([box(x - FUSE[0] / 2, FUSE_Y0, FUSE_Z0, x + FUSE[0] / 2, FUSE_Y0 + FUSE[1], FUSE_Z0 + FUSE[2])
                  for x in FUSE_X])


def box_to_world(m):
    """The box sits on the top shelf, its glands toward the back (+Y), where the feeds go down the post."""
    return m.rotate((0, 0, 180)).translate((BOX_AT[0], BOX_AT[1], SHELF_Z[-1] + WIRE_D / 2))


def box_pt(p):
    x, y, z = p
    return (BOX_AT[0] - x, BOX_AT[1] - y, SHELF_Z[-1] + WIRE_D / 2 + z)


# ================================================================= the rack and the scene (world)
def posts():
    return compose([cyl(POST_D / 2, 0, POST_H, sx * (SHELF_L / 2 - POST_IN), sy * (SHELF_D / 2 - POST_IN), 32)
                    for sx in (-1, 1) for sy in (-1, 1)])


def feet():
    return compose([cyl(POST_D / 2 + 2, 0, 12, sx * (SHELF_L / 2 - POST_IN), sy * (SHELF_D / 2 - POST_IN), 32)
                    for sx in (-1, 1) for sy in (-1, 1)])


def shelf(z):
    """A wire shelf with its mesh wires' centres at z: the mesh along X, a perimeter frame, two trusses."""
    L, D = SHELF_L, SHELF_D
    r = WIRE_D / 2
    m = []
    xa, xb = -L / 2 + 6, L / 2 - 6
    for y in mesh_ys():
        m.append(rod((xa, y, z), (xb, y, z), r))
    for zz in (z + 0.5, z - FRAME_D):
        for (a, b) in [((-L / 2, -D / 2), (L / 2, -D / 2)), ((L / 2, -D / 2), (L / 2, D / 2)),
                       ((L / 2, D / 2), (-L / 2, D / 2)), ((-L / 2, D / 2), (-L / 2, -D / 2))]:
            m.append(rod((*a, zz), (*b, zz), 2.6))
    for y in (-D / 2, D / 2):           # the frame's zigzag, front and back
        n = int(L / 60)
        for k in range(n):
            x0 = -L / 2 + k * L / n
            m.append(rod((x0, y, z - FRAME_D), (x0 + L / n / 2, y, z), r, 6))
            m.append(rod((x0 + L / n / 2, y, z), (x0 + L / n, y, z - FRAME_D), r, 6))
    for x in (-L / 2, L / 2):
        n = int(D / 60)
        for k in range(n):
            y0 = -D / 2 + k * D / n
            m.append(rod((x, y0, z - FRAME_D), (x, y0 + D / n / 2, z), r, 6))
            m.append(rod((x, y0 + D / n / 2, z), (x, y0 + D / n, z - FRAME_D), r, 6))
    for x in TRUSS_X:                   # trusses front to back under the mesh
        m.append(rod((x, -D / 2, z - TRUSS_D + r), (x, D / 2, z - TRUSS_D + r), r))
        n = int(D / 50)
        for k in range(n):
            y0 = -D / 2 + k * D / n
            m.append(rod((x, y0, z - TRUSS_D + r), (x, y0 + D / n / 2, z), r, 6))
            m.append(rod((x, y0 + D / n / 2, z), (x, y0 + D / n, z - TRUSS_D + r), r, 6))
    for sx in (-1, 1):                  # the corner collars round the posts
        for sy in (-1, 1):
            c = Manifold.cylinder(44, POST_D / 2 + 3.0, POST_D / 2 + 1.6, circular_segments=32)
            m.append(c.translate((sx * (L / 2 - POST_IN), sy * (D / 2 - POST_IN), z - 40)))
    return compose(m)


def rack():
    return compose([shelf(z) for z in SHELF_Z])


def level_bars(fn, level):
    """fn's part (clip frame, spanning the bar) under shelf level + 1, once per bar."""
    z = wire_z(level + 1)
    return compose([fn().translate((0, y, z)) for y in bar_ys()])


def level_clips(level):
    z = wire_z(level + 1)
    c = bar_clip()
    return compose([c.translate((x, y, z)) for y in bar_ys() for x in clip_xs()])


def level_junction(level):
    return junction_clip().translate((J_X, 0, wire_z(level + 1)))


def level_junction_wagos(level):
    return junction_wagos().translate((J_X, 0, wire_z(level + 1)))


def bar_pairs():
    """Bars go in pairs: one lead from each pair to the junction, a short jumper to its partner at the same end."""
    ys = bar_ys()
    return [ys[k:k + 2] for k in range(0, len(ys), 2)]


def bar_leads(level):
    """Each pair's lead from its back bar's +X end cap to the junction's WAGOs, tucked up along the wires, and the
    jumper across to its front bar."""
    z = wire_z(level + 1)
    ya, yb = junction_ys()
    yc = (ya + yb) / 2
    out = []
    zt = z - J_DROP - J_WALL - WAGO[2] / 2
    zc = z - DROP - CH_H / 2
    x0 = BAR_L / 2 + 2
    pairs = bar_pairs()
    for k, pair in enumerate(pairs):
        y = pair[-1]
        yy = yc + (k - (len(pairs) - 1) / 2) * 7.0
        out.append(wire([(x0, y, zc), (x0 + 6, y, z - DROP + 2), (J_X - 40, y, z - DROP + 2),
                         (J_X - 30, yy, zt), (J_X - (WAGO[1] + J_WALL) / 2, yy, zt)], 2.2, 10))
        if len(pair) == 2:
            out.append(wire([(x0, pair[0], zc), (x0 + 5, pair[0], zc - 2), (x0 + 5, pair[1], zc - 2), (x0, pair[1], zc)],
                            2.0, 10))
    return compose(out)


def post_xy():
    return SHELF_L / 2 - POST_IN, SHELF_D / 2 - POST_IN


def feed_path(level):
    """A level's feed: out of its gland, along the top shelf to the back right post, down it in the post clips, and
    under the shelf to the junction."""
    px, py = post_xy()
    gx, gy, gz = box_pt((ENTRY_X[3 + level], -BOX_HI / 2 - 20.0, ENTRY_Z))
    top = SHELF_Z[-1] + WIRE_D / 2 + FEED_D / 2 + 1
    off = POST_D / 2 + PCLIP_WALL + FEED_D / 2 + 0.4 + 0.2
    cx, cy = px - off / math.sqrt(2), py - off / math.sqrt(2)
    z = wire_z(level + 1)
    ya, yb = junction_ys()
    zt = z - J_DROP - J_WALL - WAGO[2] / 2
    jx = J_X + (WAGO[1] + J_WALL) / 2
    return [(gx, gy, gz), (gx, gy + 12, top), (gx, cy - 20, top), (cx - 20, cy, top), (cx, cy, top - 30),
            (cx, cy, z - 50), (jx + 18, (ya + yb) / 2 + 10, zt), (jx, (ya + yb) / 2, zt)]


def post_clip_spots():
    px, py = post_xy()
    out = []
    for level in range(LEVELS):
        z = (wire_z(level + 1) + SHELF_Z[-1]) / 2 if level < LEVELS - 1 else wire_z(level + 1) + SHELF_GAP / 2
        out.append((level, z))
    return [(px, py, z) for _, z in out]


def scene_post_clips():
    c = post_clip()
    return compose([c.rotate((0, 0, 225)).translate((x, y, z - PCLIP_T / 2)) for x, y, z in post_clip_spots()])


def feeds():
    return compose([wire(feed_path(level), FEED_D / 2, 10) for level in range(LEVELS)])


def supply_leads():
    """Each supply's DC lead leaves its back end (+Y) and goes round into its gland."""
    out = []
    z = SHELF_Z[-1] + WIRE_D / 2 + 4
    for k, (x, y) in enumerate(PSU_AT):
        gx, gy, gz = box_pt((ENTRY_X[k], -BOX_HI / 2 - 20.0, ENTRY_Z))
        y1 = y + PSU[0] / 2
        lane = SHELF_D / 2 - 40 - 7 * k
        pts = [(x, y1 - 2, z + PSU[2] / 2), (x, y1 + 12, z), (x, lane, z), (gx, lane, z), (gx, gy + 14, z + 6), (gx, gy, gz)]
        out.append(wire(pts, 2.6, 10))
    return compose(out)


def mains_leads():
    out = []
    z = SHELF_Z[-1] + WIRE_D / 2 + 4
    for x, y in PSU_AT:
        y0 = y - PSU[0] / 2
        out.append(wire([(x, y0 + 2, z + PSU[2] / 2), (x, y0 - 14, z), (x, -SHELF_D / 2 + 30, z),
                         (x + 20, -SHELF_D / 2 - 20, z - 60)], 3.0, 10))
    return compose(out)


def supplies():
    z = SHELF_Z[-1] + WIRE_D / 2
    return union([slab(rrect(PSU[1], PSU[0], 6.0), z, z + PSU[2]).translate((x, y, 0)) for x, y in PSU_AT])


def trays():
    out = []
    for level in range(LEVELS):
        z0 = wire_z(level) + WIRE_D / 2 + RISER_STEPS_SCENE[level] * RISER[2]
        for x in tray_xs():
            t = slab(rrect(TRAY[0] - 4, TRAY[1] - 4, 8.0), z0, z0 + TRAY[2]) - slab(rrect(TRAY[0] - 7, TRAY[1] - 7, 6.5), z0 + 2, z0 + TRAY[2] + 1)
            out.append(t.translate((x, 0, 0)))
    return compose(out)


def soil():
    out = []
    for level in range(LEVELS):
        z0 = wire_z(level) + WIRE_D / 2 + RISER_STEPS_SCENE[level] * RISER[2]
        for x in tray_xs():
            out.append(slab(rrect(TRAY[0] - 8, TRAY[1] - 8, 5.0), z0 + 2, z0 + TRAY[2] - 6).translate((x, 0, 0)))
    return compose(out)


def seedlings():
    out = []
    cw, cl = (TRAY[0] - 12) / CELLS[0], (TRAY[1] - 12) / CELLS[1]
    sprout = (Manifold.cylinder(SEEDLING_H * 0.6, 1.2, 1.0, circular_segments=6) +
              Manifold.sphere(8.0, 10).scale((1.0, 0.55, 0.35)).translate((0, 0, SEEDLING_H * 0.62)))
    for level in range(LEVELS):
        z0 = wire_z(level) + WIRE_D / 2 + RISER_STEPS_SCENE[level] * RISER[2] + TRAY[2] - 6
        h = (0.7, 1.0, 0.45)[level]
        s = sprout.scale((h, h, h))
        for x in tray_xs():
            for i in range(CELLS[0]):
                for j in range(CELLS[1]):
                    a = (i * 37 + j * 61) % 180
                    out.append(s.rotate((0, 0, a)).translate((x - TRAY[0] / 2 + 6 + cw * (i + 0.5), -TRAY[1] / 2 + 6 + cl * (j + 0.5), z0)))
    return compose(out)


def risers():
    r = tray_riser()
    out = []
    for level in range(LEVELS):
        n = RISER_STEPS_SCENE[level]
        z0 = wire_z(level) + WIRE_D / 2
        for x in tray_xs():
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for k in range(n):
                        out.append(r.translate((x + sx * (TRAY[0] / 2 - RISER[0] / 2 - 8), sy * (TRAY[1] / 2 - RISER[1] / 2 - 8), z0 + k * RISER[2])))
    return compose(out)


def canopy_gap(level):
    """From the LEDs' faces down to the tops of the seedlings at full height in the scene's tray, at no risers."""
    led = wire_z(level + 1) - DROP - CH_T - STRIP_T
    soil_top = wire_z(level) + WIRE_D / 2 + TRAY[2] - 6
    return led - soil_top


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, level=None):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["level"] = level
    return p


def build_parts():
    P = []
    P += [
        part("posts", "Shelf posts", lambda: compose([posts(), feet()]), "chrome", (0, 0, 0), "context",
             "1 in (25.4 mm) posts."),
        part("rack", "Wire shelves", rack, "chrome", (0, 0, 0), "context", "48 × 24 in wire shelves."),
        part("trays", "1020 trays", trays, "tray", (0, 0, 0), "context", "Four 1020 trays a shelf."),
        part("soil", "Seed compost", soil, "soil", (0, 0, 0), "context", "In 72-cell inserts."),
        part("seedlings", "Seedlings", seedlings, "leaf", (0, 0, 0), "context", "Seedlings."),
    ]
    for lv in range(LEVELS):
        g = f"bars{lv}"
        P += [
            part(f"channel{lv}", f"Level {lv + 1}: aluminium channels", lambda lv=lv: level_bars(channel, lv),
                 "alu", (0, 0, -40), "bought",
                 f"{BARS} bars, each {BAR_L:.0f} mm of 17 × 7 mm aluminium U channel, open side down. The channel is "
                 "the heat sink: leave the diffuser off for the most light.", "bars", level=lv),
            part(f"strip{lv}", f"Level {lv + 1}: LED strip", lambda lv=lv: level_bars(strip, lv), "strip", (0, 0, -40),
                 "bought", f"12 V white strip, CRI 90+, about {STRIP_W_PER_M:g} W/m, cut at its marks to fit inside "
                 "the channel and stuck to its floor.", "bars", level=lv),
            part(f"leds{lv}", f"Level {lv + 1}: LEDs", lambda lv=lv: level_bars(strip_leds, lv), "led", (0, 0, -40),
                 "bought", "The lit faces.", "bars", glow=2.0, level=lv),
            part(f"endcaps{lv}", f"Level {lv + 1}: end caps", lambda lv=lv: level_bars(end_caps, lv), "nylon",
                 (0, 0, -40), "bought", "The channel's own end caps; one has a hole for the lead.", "bars", level=lv),
            part(f"clips{lv}", f"Level {lv + 1}: bar clips", lambda lv=lv: level_clips(lv), "printed_white",
                 (0, 0, -20), "printed",
                 f"{len(clip_xs())} per bar. Each snaps sideways onto a shelf wire and the channel snaps up into it. "
                 f"It hangs the bar {DROP:.0f} mm under the wire, below the trusses. Print on its side.", "clips",
                 level=lv),
            part(f"leads{lv}", f"Level {lv + 1}: bar leads", lambda lv=lv: bar_leads(lv), "cable", (0, 0, -20),
                 "bought", "2-core 18 AWG. Bars go in pairs: one lead a pair to the junction, and a short jumper "
                 "between partners at the same end.", "leads", level=lv),
            part(f"junction{lv}", f"Level {lv + 1}: junction clip", lambda lv=lv: level_junction(lv),
                 "printed_accent", (0, 0, -20), "printed",
                 "Snaps onto two shelf wires at the end of the bars. Holds two WAGO 221-415s: the level's + bus and "
                 "− bus, each taking the feed and up to four pairs of bars. A zip tie across holds them in.", "junction",
                 level=lv),
            part(f"jwagos{lv}", f"Level {lv + 1}: WAGO 221-415 × 2", lambda lv=lv: level_junction_wagos(lv), "wago",
                 (0, 0, -20), "bought", "+ bus and − bus.", "junction", level=lv),
        ]
    P += [
        part("feeds", "Level feeds", feeds, "cable_feed", (0, 0, 0), "bought",
             "2-core 14 AWG from the box to each level's junction, down the back right post. + comes from the level's "
             "fuse, − goes back to its MOSFET.", "feeds"),
        part("post_clips", "Post clip", scene_post_clips, "printed_white", (0, 0, 0), "printed",
             "Snaps onto a 1 in post and holds the feeds against it. Print flat.", "post_clips"),
        part("risers", "Tray riser", risers, "printed_accent", (0, 0, 0), "printed",
             f"{RISER[2]:.0f} mm a step, four under a tray; they stack. Raise the trays to bring small seedlings up to "
             "the light, then take steps out as they grow.", "risers"),
        part("psus", "12 V supplies", supplies, "psu", (0, 0, 0), "bought",
             f"A Mean Well GST plug-in supply for each level, as the planner picks: here a {light_plan()['supply']['model']}. "
             "No mains wiring: each plugs into the wall.", "psu"),
        part("psu_leads", "Supply leads", supply_leads, "cable", (0, 0, 0), "bought",
             "Each supply's DC lead, its plug cut off, through its own gland: + to its level's fuse, − to the GND "
             "bus. Supply 1 also feeds the board.", "psu"),
        part("mains", "Mains cords", mains_leads, "cable", (0, 0, 0), "bought", "To a wall socket.", "psu"),
        part("box", "Controller box", lambda: box_to_world(box_body()), "printed_white", (0, 0, 0), "printed",
             "Sits on the top shelf, tied to its wires through four pairs of slots. Inside: the V2 board on four "
             "standoffs, the driver on four more, a WAGO holder and a fuse rack. Eight 1/4 in NPT glands in the back "
             "wall as strain reliefs. Print floor down; 12 heat-set inserts.", "box"),
        part("lid", "Box lid", lambda: box_to_world(lid()), "printed_white", (0, 0, 110), "printed",
             "Four M3 × 10 screws into the corner bosses. Slots over the board and the driver let the warm air "
             "out. Print face down.", "lid"),
        part("lid_screws", "M3 × 10 screws", lambda: box_to_world(box_screws()), "steel", (0, 0, 110), "bought",
             "Stainless, button head.", "lid"),
        part("inserts", "M3 heat-set inserts", lambda: box_to_world(box_inserts()), "brass", (0, 0, 0), "bought",
             "Four in the bosses, four in the board's standoffs, four in the driver's.", "box"),
        part("board", "V2 control board (shelf build)", lambda: box_to_world(board()), "pcb", (0, 0, 55), "made",
             "hardware/board-v2 with its power and logic only: no J2, no R1, no Q1. Four wires from J4 (D3, D8, D9, "
             "D10) and its 5 V and GND go to the driver.", "board"),
        part("board_parts", "Board parts", lambda: box_to_world(board_parts()), "module", (0, 0, 55), "made",
             "As the board's build guide, MR16 column, less Q1, R3, R5 and J2.", "board"),
        part("xiao", "XIAO ESP32-C6", lambda: box_to_world(board_xiao()), "pcb_black", (0, 0, 55), "bought",
             "ESPHome over Thread. It keeps the day length on its own clock.", "board"),
        part("driver", "MOSFET driver (stripboard)", lambda: box_to_world(driver_board()), "pcb_strip", (0, 0, 35),
             "made", "80 × 56 mm of stripboard: a 74HCT125 lifts the XIAO's 3.3 V PWM to 5 V for four IRLB8721 "
             "logic-level MOSFETs, one per level, each switching its level's − side.", "driver"),
        part("driver_parts", "Driver parts", lambda: box_to_world(driver_parts()), "module", (0, 0, 35), "made",
             "U1 74HCT125, Q1–Q4 IRLB8721PBF each on a clip-on heat sink, gate and pull-down resistors, a 4-pole "
             "screw block for OUT1–4 and a 2-pole one for the source bus's lead to GND.", "driver"),
        part("board_screws", "M3 × 6 screws", lambda: box_to_world(board_screws()), "steel", (0, 0, 45), "bought",
             "Boards to standoffs.", "board"),
        part("wagos", "WAGO 221-415 × 2", lambda: box_to_world(wagos()), "wago", (0, 0, 25), "bought",
             "Supply 1's + bus (supply 1, level 1's fuse and the board's fuse) and the GND bus (every supply's −, "
             "the driver's source lead and J1's −).", "power"),
        part("fuses", "ATM inline fuse holders × 5", lambda: box_to_world(fuses()), "fuse", (0, 0, 25), "bought",
             "The board (1 A) and one a level, as the planner says, room for a fourth. Zip-tied to the rack.", "power"),
        part("glands", "1/4 in NPT cable glands × 8", lambda: box_to_world(glands()), "nylon", (0, 0, 0), "bought",
             "In the back wall: three supplies in, three level feeds, and a supply and a feed for a fourth level. "
             "Indoors they're strain reliefs.", "box_entries"),
    ]
    return P


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= light (the planner's sums, in Python for the
# README, the viewer and the firmware's defaults; shelf_planner_template.html does the same in JavaScript)
EFFICACY = 1.8          # µmol/J of a good 12 V white strip; measure yours or take its datasheet
OPTICS = 0.95           # what the bare channel loses
PHOTOPERIOD = 16.0      # hours of light a day
CAP = 0.8               # the most of a supply's rating a level may draw
SUPPLIES = [  # Mean Well GST desktop supplies, 12 V. From Mean Well's datasheets: check before buying
    {"model": "GST60A12", "watts": 60.0}, {"model": "GST90A12", "watts": 80.0},
    {"model": "GST120A12", "watts": 102.0}, {"model": "GST160A12", "watts": 138.0},
    {"model": "GST220A12", "watts": 180.0},
]
LEVEL_MAX_A = 8.0       # the driver's MOSFETs on their heat sinks, and a 14 AWG feed
PINS = ["D3", "D8", "D9", "D10"]


def bar_watts():
    return STRIP_W_PER_M * (BAR_L - 12) / 1000


def level_watts():
    return BARS * bar_watts()


def ppfd_grid(watts_per_bar=None, h=None, n=(44, 22), walls=0.0):
    """PPFD (µmol/m²/s) over the trays' area, h mm under the LEDs, all bars at full. Each bar is a Lambertian line
    source; walls > 0 adds one reflection off each side (white panels about 0.7, Mylar about 0.9)."""
    w = bar_watts() if watts_per_bar is None else watts_per_bar
    h = PLANT_GAP if h is None else h
    phi = w * EFFICACY * OPTICS                           # µmol/s per bar
    seg = 40
    xs = np.linspace(-BAR_L / 2, BAR_L / 2, seg + 1)
    xs = (xs[:-1] + xs[1:]) / 2
    d_phi = phi / seg
    ax = TRAYS_PER_SHELF * TRAY[0]
    gx = np.linspace(-ax / 2, ax / 2, n[0])
    gy = np.linspace(-TRAY[1] / 2, TRAY[1] / 2, n[1])
    GX, GY = np.meshgrid(gx, gy)
    E = np.zeros_like(GX)
    srcs = [(x, y, 1.0) for y in bar_ys() for x in xs]
    if walls > 0:
        L, D = SHELF_L, SHELF_D
        more = []
        for x, y, f in srcs:
            more += [(L - x, y, walls), (-L - x, y, walls), (x, D - y, walls), (x, -D - y, walls)]
        srcs += more
    for x, y, f in srcs:
        r2 = ((GX - x) ** 2 + (GY - y) ** 2 + h ** 2) / 1e6   # m²
        cos = (h / 1000) / np.sqrt(r2)
        E += f * d_phi * cos ** 2 / (math.pi * r2)
    return E


def light_plan():
    E = ppfd_grid()
    avg = float(E.mean())
    watts = level_watts()
    # a supply a level: the smallest whose rating, times the cap, covers the level; else the biggest, and the level
    # is dimmed to fit in the firmware
    pick = next((s for s in SUPPLIES if s["watts"] * CAP >= watts), SUPPLIES[-1])
    max_power = min(1.0, pick["watts"] * CAP / watts)
    amps = watts * max_power / 12.0
    fuse = next(f for f in (1, 2, 3, 5, 7.5, 10, 15, 20) if f >= 1.25 * amps)
    return {"ppfd": avg * max_power, "min": float(E.min()) * max_power, "max": float(E.max()) * max_power,
            "dli": avg * max_power * PHOTOPERIOD * 0.0036, "watts": watts, "amps": amps, "fuse": fuse,
            "supply": pick, "max_power": max_power, "gap": PLANT_GAP}


PARTS = build_parts()


# ================================================================= checks
def checks():
    bad = []
    say = lambda s: print("  " + s, file=sys.stderr)   # noqa: E731
    clip = bar_clip()
    w = rod((-CLIP_T, 0, 0), (CLIP_T, 0, 0), WIRE_D / 2, 32)
    ch = channel()
    if (clip ^ w).volume() > 0.01:
        bad.append(f"bar clip: the wire overlaps the jaw ({(clip ^ w).volume():.2f} mm3)")
    if (clip ^ ch).volume() > 0.01:
        bad.append(f"bar clip: the channel overlaps the cradle ({(clip ^ ch).volume():.2f} mm3)")
    if (clip ^ ch.translate((0, 0, -0.5))).volume() < 0.5:
        bad.append("bar clip: nothing holds the channel up")
    if (clip ^ w.translate((0, 0, -0.6))).volume() < 0.5:
        bad.append("bar clip: the wire can drop out of the jaw")
    if (clip ^ w.translate((0, WIRE_D / 2, 0))).volume() < 0.05:
        bad.append("bar clip: the mouth doesn't grip: the wire walks out sideways")
    # the bars pass under the trusses and the frame
    clear = DROP - (TRUSS_D - WIRE_D / 2) + 0.0
    say(f"bar clip: hangs the channel {DROP:.0f} mm under the wire, {clear:.1f} mm under the trusses; "
        f"{len(clip_xs())} clips a bar at x = {', '.join(f'{x:.0f}' for x in clip_xs())}")
    if clear < 3:
        bad.append(f"bars: only {clear:.1f} mm under the trusses")
    for x in clip_xs():
        for t in TRUSS_X:
            if abs(x - t) < CLIP_T / 2 + 3:
                bad.append(f"bar clip at x={x:.0f} is on a truss")
    px, py = post_xy()
    if BAR_L / 2 + 4 > px - POST_D / 2 - 4:
        bad.append(f"bars: {BAR_L:.0f} mm is too long between the posts")
    ys = bar_ys()
    if len(set(ys)) < len(ys):
        bad.append("bars: two bars on one wire")
    if min(b - a for a, b in zip(ys, ys[1:])) < CH_W + 2 * CRADLE_WALL + 4 if len(ys) > 1 else False:
        bad.append("bars: two bars too close")
    # junction
    j = junction_clip()
    ya, yb = junction_ys()
    for y in (ya, yb):
        wr = rod((-CLIP_T, y, 0), (CLIP_T, y, 0), WIRE_D / 2, 32)
        if (j ^ wr).volume() > 0.01:
            bad.append("junction clip: a wire overlaps a jaw")
    if (j ^ junction_wagos()).volume() > 0.01:
        bad.append(f"junction clip: the WAGOs overlap it ({(j ^ junction_wagos()).volume():.2f} mm3)")
    jb = j.bounding_box()
    if jb[1] < max(ys) + CH_W / 2 + 3 and BAR_L / 2 + 4 > J_X - (WAGO[1] + J_WALL) / 2:
        bad.append("junction clip: in the way of the back bar's end")
    if J_X + (WAGO[1] + J_WALL) / 2 + 2 > px - POST_D / 2:
        bad.append("junction clip: runs into the post")
    jtop = -(J_DROP)
    if jtop > -(WIRE_D / 2 + JAW_FIT + JAW_WALL):
        bad.append("junction clip: its holder is up in the jaws")
    # post clip
    pc = post_clip()
    post = cyl(POST_D / 2, -1, PCLIP_T + 1, 0, 0, 96)
    if (pc ^ post).volume() > 0.01:
        bad.append("post clip: the post overlaps it")
    # riser stacking
    r = tray_riser()
    if (r ^ r.translate((0, 0, RISER[2]))).volume() > 0.01:
        bad.append("tray risers don't stack: the peg and socket overlap")
    # trays fit
    if TRAYS_PER_SHELF * TRAY[0] > SHELF_L - 2 * POST_D or TRAY[1] > SHELF_D - 2 * POST_IN:
        bad.append("trays: they don't fit between the posts")
    for lv in range(LEVELS):
        g = canopy_gap(lv)
        if g < 80:
            bad.append(f"level {lv + 1}: only {g:.0f} mm from the LEDs to the tray's top")
    say(f"shelves {SHELF_GAP:.0f} mm apart: {canopy_gap(0):.0f} mm from the LEDs to a tray's soil, "
        f"{canopy_gap(0) - SEEDLING_H:.0f} mm to {SEEDLING_H:.0f} mm seedlings; each riser step takes {RISER[2]:.0f} off")
    # controller box
    bx = box_body()
    inside = [("board", board()), ("board parts", board_parts()), ("XIAO", board_xiao()), ("driver", driver_board()),
              ("driver parts", driver_parts()), ("WAGOs", wagos()), ("fuse holders", fuses())]
    for name, m in inside + [("glands", glands()), ("lid", lid())]:
        v = (bx ^ m).volume()
        if v > 0.05:
            bad.append(f"box: the {name} overlaps the box ({v:.2f} mm3)")
    for i, (na, a) in enumerate(inside):
        for nb, b in inside[i + 1:]:
            v = (a ^ b).volume()
            if v > 0.05:
                bad.append(f"box: the {na} and the {nb} overlap ({v:.2f} mm3)")
    gl = glands()
    for name, m in inside:
        v = (gl ^ m).volume()
        if v > 0.05:
            bad.append(f"box: a gland hits the {name} ({v:.2f} mm3)")
    nuts = [_entry(v1.hexagon(v1.GLAND_AF, v1.GLAND_NUT_T).translate((0, 0, GLAND_WALL)), x) for x in ENTRY_X]
    for i, a in enumerate(nuts):
        for b in nuts[i + 1:]:
            if (a ^ b).volume() > 0.01:
                bad.append("box: two locknuts collide")
        v = (a ^ bx).volume()
        if v > 0.05:
            bad.append(f"box: a locknut hits the box ({v:.2f} mm3)")
    top = max(m.bounding_box()[5] for _, m in inside)
    say(f"box: {top:.1f} is the highest part, the lid's plug is at {RIM_Z - LID_PLUG:.1f} "
        f"({RIM_Z - LID_PLUG - top:.1f} mm clear); J1's plug has {BOARD_Z0 - 20 - BOX_FLOOR:.0f} mm under it")
    if RIM_Z - LID_PLUG - top < 3:
        bad.append("box: the lid's plug is close to the parts")
    lb = lid()
    if (bx ^ lb.translate((0, 0, -0.3))).volume() < 0.05:
        bad.append("box: the lid doesn't stop on the rim")
    bb = bx.bounding_box()
    if max(bb[3] - bb[0], bb[4] - bb[1]) > v1.BED - 6:
        bad.append(f"box: {bb[3] - bb[0]:.0f} × {bb[4] - bb[1]:.0f} mm is too big for the bed")
    # the box and the supplies fit on the top shelf
    wb = box_to_world(bx).bounding_box()
    if wb[0] < -SHELF_L / 2 + POST_D or wb[4] > SHELF_D / 2:
        bad.append("box: off the top shelf")
    sb = supplies().bounding_box()
    if (box_to_world(bx) ^ supplies()).volume() > 0.01:
        bad.append("box: on top of a supply")
    if sb[3] > SHELF_L / 2 - POST_D:
        bad.append("supplies: off the top shelf")
    # power
    pl = light_plan()
    say(f"light: {BARS} bars of {BAR_L:.0f} mm, {pl['watts']:.0f} W a level ({pl['amps']:.1f} A, {pl['fuse']:g} A fuse); "
        f"{pl['ppfd']:.0f} µmol/m²/s on average ({pl['min']:.0f}–{pl['max']:.0f}), DLI {pl['dli']:.1f} at "
        f"{PHOTOPERIOD:g} h, {PLANT_GAP:.0f} mm down; a {pl['supply']['model']} a level, at {100 * pl['max_power']:.0f} %")
    if pl["amps"] > LEVEL_MAX_A:
        bad.append(f"a level draws {pl['amps']:.1f} A: over the driver's {LEVEL_MAX_A:g} A")
    return bad


# ================================================================= specs, viewer
PETG_DENSITY = 1.27
LINKS = {"planner": "shelf_planner.html", "guide": "grow_build_guide.html", "viewer": "grow_shelf_viewer.html"}


def grams(m):
    return m.volume() / 1000 * PETG_DENSITY


# The box and lid as Bambu Studio slices them (15 % infill), from the PETG set on 2026-12-07: much less than solid.
# Slice again and update this when the box or lid changes.
BOX_SLICED_G = 203 + 83


def per_level_grams():
    return len(clip_xs()) * BARS * grams(bar_clip()) + grams(junction_clip()) + grams(post_clip())


def specs():
    pl = light_plan()
    return [
        ("Shelf", f"{SHELF_L / 25.4:.0f} × {SHELF_D / 25.4:.0f} in wire shelving · {N_SHELVES} shelves "
                  f"{SHELF_GAP / 25.4:.0f} in apart · {LEVELS} lit levels, four 1020 trays each"),
        ("Light", f"{BARS} bars a level · {BAR_L:.0f} mm of 12 V white strip in aluminium channel · "
                  f"{pl['watts']:.0f} W a level at full"),
        ("At the plants", f"≈{pl['ppfd']:.0f} µmol/m²/s at full, {pl['gap']:.0f} mm down · DLI ≈{pl['dli']:.1f} "
                          f"mol/m²/day at {PHOTOPERIOD:g} h · estimated, not measured"),
        ("Height", f"Shelf steps of 1 in, then {RISER[2]:.0f} mm riser steps under the trays"),
        ("Control", "V2 board · XIAO ESP32-C6 · ESPHome over Thread · a dimmable light a level · "
                    "day length, sunrise fade and DLI on the controller"),
        ("Power", f"A 12 V plug-in supply a level ({pl['supply']['model']}) · a {pl['fuse']:g} A fuse a level · "
                  "no mains wiring"),
        ("Print", f"≈{per_level_grams():.0f} g PETG a level (clips, junction, post clip) · box and lid "
                  f"≈{BOX_SLICED_G} g as sliced · no supports"),
    ]


def write_viewer(parts, path):
    pl = light_plan()
    px, py = post_xy()
    model = {
        "levels": LEVELS,
        "level_lights": [{"z": wire_z(lv + 1) - DROP - CH_H - 2, "w": BAR_L, "d": (max(bar_ys()) - min(bar_ys())) + 60}
                         for lv in range(LEVELS)],
        "schedule": {"on": 6.0, "hours": PHOTOPERIOD, "ramp": 15},
        "views": {"rack": [[-2100, -2700, 1700], [0, 0, 650]],
                  "level": [[-500, -900, 760], [300, 60, 500]],
                  "clip": [[-(BAR_L / 2 - CLIP_IN) - 170, bar_ys()[0] - 230, SHELF_Z[1] - 110],
                           [-(BAR_L / 2 - CLIP_IN), bar_ys()[0], SHELF_Z[1] - 25]],
                  "junction": [[J_X - 260, 60, SHELF_Z[1] - 130], [J_X, sum(junction_ys()) / 2, SHELF_Z[1] - 20]],
                  "box": [[BOX_AT[0] + 150, BOX_AT[1] - 560, SHELF_Z[-1] + 520], [BOX_AT[0], BOX_AT[1], SHELF_Z[-1] + 30]]},
        "specs": specs(), "plan": {"ppfd": round(pl["ppfd"]), "dli": round(pl["dli"], 1)}, "cut_y": BOX_AT[1],
        "parts": []}
    single = {"post_clips": post_clip, "risers": tray_riser}
    for p in PARTS:
        key = p["key"]
        g = None
        if p["kind"] == "printed":
            if key.startswith("clips"):
                g = round(grams(bar_clip()), 1)
            elif key.startswith("junction"):
                g = round(grams(junction_clip()), 1)
            elif key in single:
                g = round(grams(single[key]()), 1)
            else:
                g = round(grams(parts[key]))
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "level")}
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
COLORS = {"printed_white": "#ebe8e1", "printed_accent": "#5f9e6e", "chrome": "#b7bcc2", "alu": "#c9ced3",
          "strip": "#f2f0ea", "led": "#fff8e6", "nylon": "#2a2a2a", "cable": "#26282a", "cable_feed": "#3b3f44",
          "wago": "#e9ecef", "tray": "#2b2d2e", "soil": "#4a3829", "leaf": "#6fae4a", "psu": "#3a3d40",
          "steel": "#9aa0a6", "brass": "#c9a24a", "pcb": "#1f5a40", "pcb_black": "#1d1f1e", "module": "#2d4a6b",
          "pcb_strip": "#c08a4a", "fuse": "#c2352b", "wall": "#e4e1da"}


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

    scene = [(parts[p["key"]], p["mat"], 1) for p in PARTS]
    shot("rack", scene, [(-1700, -2200, 1500), (0, 0, 700), (0, 0, 1)], size=(1200, 1400))
    # one clip on a wire with its channel
    w = rod((-40, 0, 0), (40, 0, 0), WIRE_D / 2, 24)
    ch = channel() ^ box(-60, -20, -60, 60, 20, 0)
    st = strip() ^ box(-60, -20, -60, 60, 20, 0)
    shot("clip", [(w, "chrome", 1), (bar_clip(), "printed_white", 1), (ch, "alu", 1), (st, "strip", 1)],
         [(-70, -110, 30), (0, 0, -22), (0, 0, 1)], size=(900, 800))
    shot("clip_end", [(w, "chrome", 1), (bar_clip(), "printed_white", 1), (ch, "alu", 1), (st, "strip", 1)],
         [(-160, 0, -22), (0, 0, -22), (0, 0, 1)], size=(800, 900))
    ya, yb = junction_ys()
    wj = compose([rod((-50, y, 0), (50, y, 0), WIRE_D / 2, 24) for y in (ya, yb)])
    shot("junction", [(wj, "chrome", 1), (junction_clip(), "printed_accent", 1), (junction_wagos(), "wago", 1)],
         [(-150, sum(junction_ys()) / 2 - 130, -90), (0, sum(junction_ys()) / 2, -20), (0, 0, 1)], size=(900, 800))
    lv = 1
    z = wire_z(lv + 1)
    close = [(parts[k], m, 1) for k, m in (("rack", "chrome"), ("posts", "chrome"), (f"channel{lv}", "alu"),
                                           (f"strip{lv}", "strip"), (f"clips{lv}", "printed_white"),
                                           (f"junction{lv}", "printed_accent"), (f"jwagos{lv}", "wago"),
                                           (f"leads{lv}", "cable"), ("feeds", "cable_feed"), ("post_clips", "printed_white"))]
    shot("level", close, [(SHELF_L / 2 - 420, -520, z - 420), (SHELF_L / 2 - 200, 60, z - 30), (0, 0, 1)], size=(1400, 900))
    inside = [(box_body(), "printed_white", 1), (board(), "pcb", 1), (board_parts(), "module", 1),
              (board_xiao(), "pcb_black", 1), (driver_board(), "pcb_strip", 1), (driver_parts(), "module", 1),
              (wagos(), "wago", 1), (fuses(), "fuse", 1), (glands(), "nylon", 1), (box_inserts(), "brass", 1),
              (board_screws(), "steel", 1)]
    shot("box_open", inside, [(-40, -300, 400), (0, -4, 25), (0, 0, 1)])
    shot("box_closed", [(box_body(), "printed_white", 1), (lid(), "printed_white", 1), (box_screws(), "steel", 1),
                        (glands(), "nylon", 1)], [(240, -330, 300), (0, -4, 30), (0, 0, 1)])
    r = tray_riser()
    shot("riser", [(r, "printed_accent", 1), (r.translate((0, 0, RISER[2])), "printed_accent", 1),
                   (r.translate((80, 0, 0)), "printed_accent", 1)], [(-120, -200, 140), (40, 0, 22), (0, 0, 1)],
         size=(900, 700))
    pc = post_clip()
    shot("post_clip", [(cyl(POST_D / 2, -40, 50, 0, 0, 48), "chrome", 1), (pc, "printed_white", 1),
                       (cyl(FEED_D / 2, -40, 50, -(POST_D / 2 + POST_FIT + PCLIP_WALL + FEED_D / 2 + 0.4), 0, 24), "cable_feed", 1)],
         [(-90, -120, 90), (-10, 0, 5), (0, 0, 1)], size=(800, 700))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG                    # PLA Basic (filament 1) + PETG Translucent (filament 2)


def petg_config():
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    return M.BAMBU_CONFIG                       # P2S, Bambu PETG, 0.20 mm Standard


def clip_print():
    return bar_clip().rotate((0, 90, 0)).translate((0, 0, CLIP_T / 2))      # profile on the bed


def junction_print():
    m = junction_clip().rotate((0, 90, 0))
    return m.translate((0, 0, -m.bounding_box()[2]))                       # a side on the bed


def post_clip_print():
    return post_clip()


def riser_print():
    return tray_riser()


def box_print():
    return box_body()


def lid_print():
    m = lid().rotate((180, 0, 0))
    return m.translate((0, 0, -m.bounding_box()[2]))


def fit_plates():
    """PLA, to try the fits on your own shelf before printing the set: two bar clips (a wire snaps in, the channel
    snaps in), a junction clip (two wires, two WAGOs), a post clip and two risers (they stack)."""
    return [("1 Fit check - clips, junction, post clip, risers", [
        ("Bar clip A", clip_print()), ("Bar clip B", clip_print()), ("Junction clip", junction_print()),
        ("Post clip", post_clip_print()), ("Tray riser A", riser_print()), ("Tray riser B", riser_print())])]


def petg_plates():
    """PETG, for the planner's default rack: every clip for three levels, a plate of risers (print it as often as
    the trays need), the box and its lid."""
    clips = [(f"Bar clip {k + 1}", clip_print()) for k in range(LEVELS * BARS * len(clip_xs()))] + \
            [(f"Junction clip {k + 1}", junction_print()) for k in range(LEVELS)] + \
            [(f"Post clip {k + 1}", post_clip_print()) for k in range(LEVELS)]
    risers = [(f"Riser {k + 1}", riser_print()) for k in range(4 * TRAYS_PER_SHELF)]
    plates = []
    for title, objs in ((f"Clips for {LEVELS} levels", clips), ("Tray risers - print as often as needed", risers)):
        groups = _split(objs)
        if title.startswith("Tray"):
            groups = groups[:1]                  # one plate's worth; four go under each tray, per step
        for k, g in enumerate(groups):
            plates.append((f"{len(plates) + 1} {title}{f' {k + 1} of {len(groups)}' if len(groups) > 1 else ''}", g))
    plates += [(f"{len(plates) + 1} Controller box", [("Controller box", box_print())]),
               (f"{len(plates) + 2} Box lid", [("Box lid", lid_print())])]
    return plates


def _split(objs):
    """objs into as few plates as the P2S bed takes, in order."""
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    size = lambda m: (m.bounding_box()[3] - m.bounding_box()[0], m.bounding_box()[4] - m.bounding_box()[1])  # noqa: E731
    out, cur = [], []
    for o in objs:
        if cur and M._pack([size(m) for _, m in cur + [o]], M.BED, v1.PART_GAP)[1] > 1:
            out.append(cur)
            cur = []
        cur.append(o)
    out.append(cur)
    return out


# ================================================================= planner
STRIPS = [
    {"key": "w144", "label": "12 V white strip, 14.4 W/m", "wpm": 14.4, "eff": 1.8},
    {"key": "w192", "label": "12 V white strip, 19.2 W/m", "wpm": 19.2, "eff": 1.7},
    {"key": "w96", "label": "12 V white strip, 9.6 W/m", "wpm": 9.6, "eff": 1.9},
    {"key": "custom", "label": "Something else", "wpm": 12.0, "eff": 1.6},
]
CROPS = [  # target DLI, mol/m²/day: a starting point for seedlings under lights
    {"key": "micro", "label": "Microgreens", "dli": 8, "hours": 16},
    {"key": "seedlings", "label": "Vegetable seedlings", "dli": 10, "hours": 16},
    {"key": "lettuce", "label": "Lettuce and leafy greens", "dli": 14, "hours": 16},
    {"key": "herbs", "label": "Herbs", "dli": 12, "hours": 16},
    {"key": "fruiting", "label": "Tomato and pepper starts", "dli": 16, "hours": 16},
    {"key": "custom", "label": "Something else", "dli": 12, "hours": 16},
]


def write_planner(path):
    pl = light_plan()
    plan = {"shelf": {"l": SHELF_L, "d": SHELF_D, "gap": SHELF_GAP, "levels": LEVELS, "mesh": MESH_PITCH,
                      "post_in": POST_IN, "post_d": POST_D},
            "bar": {"n": BARS, "l": BAR_L, "clip_in": CLIP_IN, "clip_span": CLIP_MAX_SPAN, "trim": 12},
            "tray": {"l": TRAY[0], "d": TRAY[1], "h": TRAY[2], "per": TRAYS_PER_SHELF},
            "riser": RISER[2], "seedling": SEEDLING_H,
            "gap0": canopy_gap(0), "optics": OPTICS, "cap": CAP, "level_max_a": LEVEL_MAX_A, "pins": PINS,
            "strips": STRIPS, "crops": CROPS, "supplies": SUPPLIES,
            "grams": {"clip": round(grams(bar_clip()), 2), "junction": round(grams(junction_clip()), 2),
                      "post": round(grams(post_clip()), 2), "riser": round(grams(tray_riser()), 2),
                      "box": round(grams(box_body()) + grams(lid()), 1)},
            "check": {"ppfd": round(pl["ppfd"], 1), "min": round(pl["min"], 1), "max": round(pl["max"], 1)}}
    tpl = open(os.path.join(HERE, "shelf_planner_template.html")).read()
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

    def cell(s):
        return s.replace("|", "\\|")
    md = ["# Grow light shelf: bill of materials", "",
          "Generated by `grow_shelf.py` from `bom.csv` and the model. The shelf planner works out the counts for your "
          f"rack; the quantities here are per bar, per level and per controller. {BARS} bars of {BAR_L:.0f} mm a level.",
          "Prices are rough (US dollars, 2026-12-07).", "",
          "## Printed (PETG)", "", "| Part | Per | PETG |", "| --- | --- | ---: |",
          f"| Bar clip | {len(clip_xs())} per bar | {grams(bar_clip()):.1f} g |",
          f"| Junction clip | level | {grams(junction_clip()):.1f} g |",
          f"| Post clip | level | {grams(post_clip()):.1f} g |",
          f"| Tray riser | 4 per tray per step | {grams(tray_riser()):.1f} g |",
          f"| Controller box | controller | {grams(box_body()):.0f} g |", f"| Box lid | controller | {grams(lid()):.0f} g |", "",
          f"Weights are for solid parts. At 15 % infill the box and lid slice to about {BOX_SLICED_G} g together; the "
          "README has each plate's sliced time and weight.", ""]
    for section, title in (("bar", "Per bar"), ("level", "Per lit level"), ("controller", "Per controller"),
                           ("driver", "The driver board (one per controller)"), ("supply", "Per supply")):
        sub = [r for r in rows if r["per"] == section]
        if not sub:
            continue
        md += [f"## {title}", "", "| Item | Qty | What to get | Where | ≈ each | Notes |",
               "| --- | ---: | --- | --- | ---: | --- |"]
        md += [f"| {cell(r['item'])} | {r['qty']} | {cell(r['spec'])} | {cell(r['where'])} | "
               f"{'$' + r['approx_usd'] if r['approx_usd'] else ''} | {cell(r['notes'])} |" for r in sub]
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
    write_viewer(parts, os.path.join(OUT, "grow_shelf_viewer.html"))
    write_planner(os.path.join(OUT, "shelf_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "grow_shelf_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(petg_plates(), os.path.join(OUT, "grow_shelf_petg_set.3mf"), petg_config())
    render_previews(parts)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "grow_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "grow_shelf_viewer.html"))   # last: it lists the print files and BOM this run wrote
