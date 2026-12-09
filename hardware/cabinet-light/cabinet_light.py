"""
Under-cabinet light - concept model.

Tunable white light on a kitchen worktop from under the wall cabinets. 12 V CCT COB strip (a warm and a cool white
on one strip) in a 17 x 7 mm aluminium channel runs the length of the cabinets, just behind the doors' bottom edge.
Printed clips screw up into the cabinets' bottom panels and hold the channel tilted back toward the wall, so the
light falls on the worktop and the backsplash and the doors' 20 mm drop hides the strip from a standing height.

A small printed box under the end cabinet holds the V2 board (power and logic only) and two MOSFET modules, one for
each white. A 12 V plug-in supply sits in the cabinet; its lead comes down through the cabinet's bottom into the box.
A printed pod under the cabinet holds a push button: press for on and off, hold to dim, press twice to step the
colour. Home Assistant sees one tunable-white light through ESPHome over Thread.

Printed (PETG; PLA first to check the fits):
  clip         - screws up into a cabinet's bottom; the channel snaps up into its tilted cradle. Print on its side.
  box          - the controller box. Prints mounting face down.
  lid          - vented, four M3 screws. Prints flat.
  button pod   - a 12 mm push button, pointing down. Prints mounting face down.
Bought: 12 V CCT COB strip, aluminium channel with a diffuser and end caps, two MOSFET modules, a 12 V plug-in
supply, a 12 mm push button, screws. See bom.csv.

Parametric: the run, the gap and the tilt.
    ../../.venv/bin/python cabinet_light.py                          # 1200 mm of cabinets, 500 mm over the worktop
    ../../.venv/bin/python cabinet_light.py --run 2400 --gap 450     # four cabinets, a little lower
    ../../.venv/bin/python cabinet_light.py --quick                  # checks only

Frames: "world": Z up, the floor at z = 0. The cabinets run along +X from x = 0, the wall's face at y = 0, the room
toward -Y. "clip": a clip's (y, z) profile, z = 0 at the cabinet's underside, made along X. "box": the box in its
print pose, its mounting face on the bed at z = 0, the open side up; box_to_world() hangs it under the end cabinet.

Run:   ../../.venv/bin/python cabinet_light.py  ->  out/cabinet_light_viewer.html, out/worktop_planner.html,
       out/cabinet_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
import spotlight_v2 as v2  # noqa: E402  the control board and its parts, the heat-set insert's hole
from spotlight import box, poly, wire  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the kitchen (world frame)
RUN_L = _arg("--run", 1200.0)      # the wall cabinets' run
GAP = _arg("--gap", 500.0)         # the worktop to the cabinets' underside
TILT = _arg("--tilt", 20.0)        # the channel, tilted back toward the wall from straight down
MAX_TILT = 45.0
TOP_Z, TOP_T, TOP_D = 900.0, 30.0, 600.0     # the worktop: its top, its thickness, its depth from the wall
CAB_Z = TOP_Z + GAP                # the wall cabinets' underside
CAB_H, CAB_D = 720.0, 320.0        # their height and depth (carcass), from the wall
PANEL = 18.0                       # the carcass's board
DOOR_T, DOOR_DROP = 18.0, 20.0     # the doors, and how far they hang below the carcass: the lip that hides the strip
N_CAB = max(1, math.ceil(RUN_L / 600.0 - 1e-9))
CAB_W = RUN_L / N_CAB
EYE_STAND, EYE_SIT = 1600.0, 1150.0          # eyes, standing and on a stool, 300 mm back from the worktop's edge
EYE_BACK = 300.0

# ================================================================= the channel and its clips (world, and the clip profile)
CH_W, CH_H, CH_T = 17.0, 7.0, 1.2  # a 17 x 7 mm aluminium channel (a "1707"), lens down
CH_YC = -CAB_D + 52.0              # its centre, back from the carcass's front
CH_DROP = 14.0                     # its centre below the underside
END_GAP = 30.0                     # the channel stops this far from each end of the run
END_CAP_T = 2.0
CH_X = (END_GAP, RUN_L - END_GAP)
CH_PAST = 6.0                      # the channel past each end of the strip
STRIP_X = (CH_X[0] + CH_PAST, CH_X[1] - CH_PAST)
STRIP_W = 10.0
CLIP_W = 12.0                      # each clip, along the run
CLIP_PITCH = 400.0                 # clips no further apart than this
FIT = 0.2                          # each side, the channel in the cradle
CR_WALL = 1.6                      # the cradle's walls
LIP, LIP_T = 1.0, 1.4              # the cradle's lips under the channel's edges
PLATE_T = 3.0
PLATE_Y = (CH_YC - 27.0, CH_YC + 13.0)       # the plate on the underside, front and back
SCREW_Y = CH_YC - 21.0             # one screw, in front of the cradle
SCREW_D, SCREW_HEAD_D = 3.8, 7.6   # a 3.5 x 12 mm countersunk wood screw

# ================================================================= the box (box frame: the print pose)
BOX_WALL, BOX_FLOOR = 2.4, 3.0
BOX_IX, BOX_IY = 172.0, 96.0       # inside
BOX_DI = 50.0                      # inside, the floor to the rim
BOX_R = 4.0
RIM_Z = BOX_FLOOR + BOX_DI
LID_T, LID_PLUG = 2.4, 3.0         # the lid, and the plug that locates it in the rim
BOX_X, BOX_Y = 60.0 + BOX_IX / 2 + BOX_WALL, -138.0          # the box's centre under the end cabinet (world x, y)
BOSS_R = 4.6
BOSSES = [(sx * (BOX_IX / 2 - BOSS_R + 0.6), sy * (BOX_IY / 2 - BOSS_R + 0.6)) for sx in (-1, 1) for sy in (-1, 1)]
BOARD_C = (-BOX_IX / 2 + 46.0, 0.0)          # the V2 board's centre, J1 toward the entries
STANDOFF_H = 28.0                  # J1's plug hangs 20 mm under the V2 board; its wires need room to turn
BOARD_Z0 = BOX_FLOOR + STANDOFF_H
MOD = (34.0, 17.0, 1.6)            # a MOSFET module (AOD4184 or D4184): measure yours
MOD_X0 = 22.0                      # both modules' left edges (box x)
MOD_Y0 = [18.0, -35.0]             # warm, cool
MOD_Z0 = BOX_FLOOR + 1.0           # on foam tape
WAGO = (20.2, 18.6, 8.4)           # a WAGO 221-413 lying flat
WAGO_AT = [(60.0, -9.3)]           # its corner: the 12 V bus
ENTRY_Z = BOX_FLOOR + 14.0
ENTRIES = [("jack", 8.0, 28.0), ("strip", 7.0, 0.0), ("button", 5.0, -28.0)]   # on the -X wall: name, hole, y
MOUNT_HOLES = [(68.0, 34.0), (68.0, -34.0)]  # two screws up into the cabinet, through the floor
VENT_SLOT = (50.0, 3.0)
VENT_ROWS = 6

# ================================================================= the button pod and the supply
POD_R, POD_H = 15.0, 16.0
BUTTON_HOLE = 12.2                 # a 12 mm momentary push button
POD_AT = (RUN_L - 70.0, CH_YC + 62.0)
PSU = (100.0, 50.0, 31.0)          # a Mean Well GST25A12 desktop supply, lying in the end cabinet
PSU_AT = (150.0, -170.0)
CORD_HOLE = (70.0, -150.0)         # a 12 mm hole through the cabinet's bottom for its lead


# ================================================================= helpers
def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if len(ms) > 1 else (ms[0] if ms else Manifold())


def rect(y0, z0, y1, z1):
    return CrossSection.square((y1 - y0, z1 - z0)).translate((y0, z0))


def _rrect(lx, ly, r):
    return CrossSection.square((lx - 2 * r, ly - 2 * r), center=True).offset(r, JoinType.Round, circular_segments=32)


def along_x(cs, x0, x1):
    """A (y, z) cross-section run along X from x0 to x1."""
    return cs.extrude(x1 - x0).rotate((90, 0, 90)).translate((x0, 0, 0))


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


# ================================================================= the kitchen
def cab_xs():
    return [k * CAB_W for k in range(N_CAB)]


def carcasses():
    """Each wall cabinet's carcass: sides, top, bottom and back, open at the front behind its door."""
    out = []
    for x in cab_xs():
        y0, z0, z1 = -CAB_D, CAB_Z, CAB_Z + CAB_H
        out += [box(x, y0, z0, x + PANEL, 0, z1), box(x + CAB_W - PANEL, y0, z0, x + CAB_W, 0, z1),
                box(x + PANEL, y0, z0, x + CAB_W - PANEL, 0, z0 + PANEL),
                box(x + PANEL, y0, z1 - PANEL, x + CAB_W - PANEL, 0, z1),
                box(x + PANEL, -8.0, z0 + PANEL, x + CAB_W - PANEL, 0, z1 - PANEL),
                box(x + PANEL, y0 + 20, z0 + CAB_H / 2 - 9, x + CAB_W - PANEL, -8.0, z0 + CAB_H / 2 + 9)]
    return union(out)


def doors():
    return union([box(x + 1.5, -CAB_D - DOOR_T, CAB_Z - DOOR_DROP, x + CAB_W - 1.5, -CAB_D, CAB_Z + CAB_H)
                  for x in cab_xs()])


def handles():
    return union([box(x + CAB_W / 2 - 80, -CAB_D - DOOR_T - 28, CAB_Z + 25, x + CAB_W / 2 + 80, -CAB_D - DOOR_T - 18,
                      CAB_Z + 37) for x in cab_xs()])


def worktop():
    return box(-200, -TOP_D, TOP_Z - TOP_T, RUN_L + 400, 0, TOP_Z)


def base_units():
    out = [box(-200, -TOP_D + 40, 100, RUN_L + 400, 0, TOP_Z - TOP_T)]
    x = -200.0
    while x < RUN_L + 399:
        out.append(box(x + 2, -TOP_D + 20, 110, min(RUN_L + 400, x + 600) - 2, -TOP_D + 40, TOP_Z - TOP_T - 3))
        x += 600
    return union(out)


def plinth():
    return box(-200, -TOP_D + 70, 0, RUN_L + 400, 0, 100)


def wall():
    return box(-600, 0, 0, RUN_L + 800, 120, 2500)


def tiles():
    out = []
    for r in range(int((CAB_Z - TOP_Z) // 75)):
        z = TOP_Z + r * 75
        x = -200.0 + (37.5 if r % 2 else 0.0)
        while x < RUN_L + 400:
            out.append(box(max(-200, x) + 1, -6, z + 1, min(RUN_L + 400, x + 150) - 1, 0, z + 74))
            x += 150
    return union(out)


def floor_():
    return box(-600, -2600, -20, RUN_L + 800, 0, 0)


def things():
    """A chopping board and a kettle on the worktop, for scale."""
    board = box(RUN_L * 0.55, -460, TOP_Z, RUN_L * 0.55 + 380, -200, TOP_Z + 18)
    kettle = cyl(85, TOP_Z, TOP_Z + 230, RUN_L * 0.2, -170, 48)
    return board + kettle


# ================================================================= the channel
def _tilt(m):
    """A part made with the channel straight down (its centre at y = CH_YC, z = CAB_Z - CH_DROP) tilted back."""
    zc = CAB_Z - CH_DROP
    return m.translate((0, -CH_YC, -zc)).rotate((TILT, 0, 0)).translate((0, CH_YC, zc))


def channel():
    a, b = CH_X
    zc = CAB_Z - CH_DROP
    outer = box(a, CH_YC - CH_W / 2, zc - CH_H / 2, b, CH_YC + CH_W / 2, zc + CH_H / 2)
    inner = box(a - 1, CH_YC - CH_W / 2 + CH_T, zc - CH_H / 2 - 1, b + 1, CH_YC + CH_W / 2 - CH_T, zc + CH_H / 2 - CH_T)
    return _tilt(outer - inner)


def diffuser():
    a, b = CH_X
    zc = CAB_Z - CH_DROP
    return _tilt(box(a, CH_YC - CH_W / 2 + CH_T, zc - CH_H / 2 + 0.3, b, CH_YC + CH_W / 2 - CH_T, zc - CH_H / 2 + 1.5))


def end_caps():
    a, b = CH_X
    zc = CAB_Z - CH_DROP
    out = [box(x0, CH_YC - CH_W / 2 - 0.4, zc - CH_H / 2 - 0.4, x1, CH_YC + CH_W / 2 + 0.4, zc + CH_H / 2 + 0.4)
           for x0, x1 in ((a - END_CAP_T, a), (b, b + END_CAP_T))]
    return _tilt(union(out))


def strip():
    a, b = STRIP_X
    z = CAB_Z - CH_DROP + CH_H / 2 - CH_T
    return _tilt(box(a, CH_YC - STRIP_W / 2, z - 0.4, b, CH_YC + STRIP_W / 2, z))


def strip_leds():
    a, b = STRIP_X
    z = CAB_Z - CH_DROP + CH_H / 2 - CH_T - 0.4
    return _tilt(box(a, CH_YC - 3.0, z - 0.6, b, CH_YC + 3.0, z))


def lens_point():
    """The middle of the diffuser's face, (y, z), in the world's section."""
    zc = CAB_Z - CH_DROP
    t = math.radians(TILT)
    return CH_YC + math.sin(t) * CH_H / 2, zc - math.cos(t) * CH_H / 2


# ================================================================= the clips
def clip_cs():
    """The clip's (y, z) profile, z = 0 at the underside: a plate up against it and a cradle hanging from it, tilted
    with the channel. The channel snaps up into the cradle past its lips."""
    zc = -CH_DROP
    y0, y1 = CH_YC - CH_W / 2 - FIT, CH_YC + CH_W / 2 + FIT
    zb, zt = zc - CH_H / 2 - FIT, zc + CH_H / 2 + FIT
    outer = rect(y0 - CR_WALL, zb - LIP_T, y1 + CR_WALL, zt + CR_WALL)
    cavity = rect(y0, zb, y1, zt)
    slot = rect(y0 + LIP, zb - LIP_T - 8.0, y1 - LIP, zb + 0.01)
    lead_in = poly([(y0 - CR_WALL - 0.01, zb - LIP_T - 0.01), (y0 + LIP + 0.01, zb - LIP_T - 0.01),
                    (y0 + LIP + 0.01, zb - LIP_T + 0.8), (y0 - CR_WALL - 0.01, zb - LIP_T + 0.01)])

    def tilt(cs):
        return cs.translate((-CH_YC, -zc)).rotate(TILT).translate((CH_YC, zc))
    plate = rect(PLATE_Y[0], -PLATE_T, PLATE_Y[1], 0.0)
    body = (plate + tilt(outer)).hull()
    return body - tilt(cavity) - tilt(slot) - tilt(lead_in)


def clip(x=0.0):
    """One clip at x along the run, in the world. One screw up through its plate into the cabinet's bottom; a
    counterbore from below reaches the screw past the cradle. Print it on its side, an end face on the bed."""
    m = along_x(clip_cs(), x - CLIP_W / 2, x + CLIP_W / 2).translate((0, 0, CAB_Z))
    h = (SCREW_HEAD_D - SCREW_D) / 2
    csk = v1.revolve([(0, -0.01), (SCREW_HEAD_D / 2, -0.01), (SCREW_D / 2, h), (0, h)], 32)
    hole = cyl(SCREW_D / 2, -1, PLATE_T + 1, 0, 0, 24) + csk + cyl(SCREW_HEAD_D / 2 + 0.6, -60, 0.01, 0, 0, 32)
    return m - hole.rotate((180, 0, 0)).translate((x, SCREW_Y, CAB_Z))


def clip_screw(x=0.0):
    h = (SCREW_HEAD_D - SCREW_D) / 2
    head = v1.revolve([(0, 0.2), (SCREW_HEAD_D / 2 - 0.3, 0.2), (SCREW_D / 2 - 0.4, h), (0, h)], 24)
    s = head + cyl(1.75, h - 0.1, 12.0, 0, 0, 16)
    return s.rotate((180, 0, 0)).translate((x, SCREW_Y, CAB_Z))


def clip_xs():
    a, b = CH_X
    n = math.ceil((b - a - 50) / CLIP_PITCH) + 1
    xs = [float(x) for x in np.linspace(a + 25, b - 25, n)]
    joins = [k * CAB_W for k in range(1, N_CAB)]
    out = []
    for x in xs:                     # keep each screw on one cabinet's bottom, clear of the sides between them
        for j in joins:
            if abs(x - j) < PANEL + CLIP_W:
                x = j - PANEL - CLIP_W if x < j else j + PANEL + CLIP_W
        out.append(x)
    return out


def clips():
    return union([clip(x) for x in clip_xs()])


def clip_screws():
    return union([clip_screw(x) for x in clip_xs()])


# ================================================================= the box (print pose)
def box_outline(grow=0.0):
    return _rrect(BOX_IX + 2 * BOX_WALL + 2 * grow, BOX_IY + 2 * BOX_WALL + 2 * grow, BOX_R + grow)


def inner_cs():
    return _rrect(BOX_IX, BOX_IY, max(0.5, BOX_R - BOX_WALL))


def rod_holes():
    """The V2 board's four holes, in the box frame."""
    return [(BOARD_C[0] - x, BOARD_C[1] - y) for x, y in v2.RODS]


def box_body():
    """The controller box, mounting face on the bed. The board on four standoffs, the modules and a WAGO on the floor,
    three holes in the -X wall: the supply's jack, the strip's lead and the button's lead."""
    m = slab(box_outline(), 0, RIM_Z) - slab(inner_cs(), BOX_FLOOR, RIM_Z + 1)
    m = m + union([cyl(BOSS_R, BOX_FLOOR - 0.01, RIM_Z, x, y, 32) for x, y in BOSSES])
    m = m + union([cyl(3.6, BOX_FLOOR - 0.01, BOARD_Z0, x, y, 32) for x, y in rod_holes()])
    holes = [cyl(v2.INSERT_D / 2, RIM_Z - 7, RIM_Z + 1, x, y, 24) for x, y in BOSSES]
    holes += [cyl(v2.INSERT_D / 2, BOARD_Z0 - 6, BOARD_Z0 + 1, x, y, 24) for x, y in rod_holes()]
    for x, y in MOUNT_HOLES:
        h = (SCREW_HEAD_D - SCREW_D) / 2
        holes += [cyl(SCREW_D / 2, -1, BOX_FLOOR + 1, x, y, 24),
                  v1.revolve([(0, BOX_FLOOR - h), (SCREW_D / 2, BOX_FLOOR - h), (SCREW_HEAD_D / 2, BOX_FLOOR + 0.01),
                              (0, BOX_FLOOR + 0.01)], 32).translate((x, y, 0))]
    xw = -BOX_IX / 2 - BOX_WALL / 2
    for _, d, y in ENTRIES:
        holes.append(Manifold.cylinder(BOX_WALL + 2, d / 2, circular_segments=32).rotate((0, 90, 0))
                     .translate((xw - BOX_WALL / 2 - 1, y, ENTRY_Z)))
    return m - union(holes)


def lid():
    """Vented, in the box frame on the rim: a plug locates it in the box; four M3 screws into the bosses."""
    plate = slab(box_outline(), RIM_Z, RIM_Z + LID_T)
    plug = slab(inner_cs().offset(-0.3, JoinType.Round, circular_segments=32), RIM_Z - LID_PLUG, RIM_Z + 0.01) \
        - slab(inner_cs().offset(-2.1, JoinType.Round, circular_segments=32), RIM_Z - LID_PLUG - 1, RIM_Z + 0.02)
    m = plate + plug
    cut = [cyl(BOSS_R + 0.6, RIM_Z - LID_PLUG - 1, RIM_Z + 0.02, x, y, 32) for x, y in BOSSES]
    cut += [cyl(1.7, RIM_Z - 1, RIM_Z + LID_T + 1, x, y, 24) for x, y in BOSSES]
    cut += [cyl(3.0, RIM_Z + LID_T - 1.6, RIM_Z + LID_T + 1, x, y, 24) for x, y in BOSSES]
    w, t = VENT_SLOT
    for k in range(VENT_ROWS):
        y = (k - (VENT_ROWS - 1) / 2) * 11.0
        for x in (-30.0, 30.0):
            cut.append(box(x - w / 2, y - t / 2, RIM_Z - 1, x + w / 2, y + t / 2, RIM_Z + LID_T + 1))
    return m - union(cut)


def lid_screws():
    return union([cyl(2.75, RIM_Z + LID_T - 1.6, RIM_Z + LID_T, x, y, 24) + cyl(1.5, RIM_Z - 6, RIM_Z + LID_T - 1.6, x, y, 16)
                  for x, y in BOSSES])


def box_inserts():
    out = [cyl(v2.INSERT_D / 2 + 0.3, RIM_Z - 5.7, RIM_Z, x, y, 24) - cyl(1.5, RIM_Z - 6, RIM_Z + 1, x, y, 16) for x, y in BOSSES]
    out += [cyl(v2.INSERT_D / 2 + 0.3, BOARD_Z0 - 5.7, BOARD_Z0, x, y, 24) - cyl(1.5, BOARD_Z0 - 6, BOARD_Z0 + 1, x, y, 16)
            for x, y in rod_holes()]
    return union(out)


def _board_place(m):
    """V2's board frame (front face +Z, back face at z = PCB_Z0) onto its standoffs, J1 toward the entries."""
    return m.translate((0, 0, BOARD_Z0 - v2.PCB_Z0)).rotate((0, 0, 180)).translate((*BOARD_C, 0))


def board():
    return _board_place(v2.pcb())


def board_parts():
    return _board_place(union([v2.tb_in(), v2.power_parts(), v2.logic_parts(), v2.xiao_socket()]))


def board_xiao():
    return _board_place(v2.xiao_board() + v2.xiao_metal())


def board_screws():
    z = BOARD_Z0 + v2.PCB_T
    return union([cyl(2.75, z, z + 2.4, x, y, 24) for x, y in rod_holes()])


def mod_pcbs():
    return union([box(MOD_X0, y, MOD_Z0, MOD_X0 + MOD[0], y + MOD[1], MOD_Z0 + MOD[2]) for y in MOD_Y0])


def mod_terminals():
    z = MOD_Z0 + MOD[2]
    return union([box(MOD_X0 + 2.0, y, z, MOD_X0 + 22.0, y + 7.5, z + 10.0) for y in MOD_Y0])


def mod_parts():
    z = MOD_Z0 + MOD[2]
    out = []
    for y in MOD_Y0:
        out.append(box(MOD_X0 + 24.0, y + 4.0, z, MOD_X0 + 30.5, y + 10.0, z + 2.3))
        out.append(box(MOD_X0 + 25.0, y + 13.0, z, MOD_X0 + 32.0, y + 15.6, z + 8.5))
    return union(out)


def wagos():
    return union([box(x, y, BOX_FLOOR, x + WAGO[0], y + WAGO[1], BOX_FLOOR + WAGO[2]) for x, y in WAGO_AT])


def entry_parts():
    """The supply's panel jack, a grommet for the strip's lead and one for the button's."""
    xw = -BOX_IX / 2 - BOX_WALL / 2
    out = []
    for name, d, y in ENTRIES:
        if name == "jack":
            body = cyl(d / 2 + 1.5, -BOX_WALL / 2 - 2.5, -BOX_WALL / 2, 0, 0, 24) + cyl(d / 2 - 0.2, -BOX_WALL / 2, BOX_WALL / 2 + 14, 0, 0, 24)
        else:
            body = cyl(d / 2 + 1.6, -BOX_WALL / 2 - 1.6, -BOX_WALL / 2, 0, 0, 24) + cyl(d / 2 - 0.1, -BOX_WALL / 2, BOX_WALL / 2 + 1.6, 0, 0, 24) \
                + cyl(d / 2 + 1.6, BOX_WALL / 2, BOX_WALL / 2 + 1.6, 0, 0, 24) - cyl(d / 2 - 1.6, -5, 20, 0, 0, 16)
        out.append(body.rotate((0, 90, 0)).translate((xw, y, ENTRY_Z)))
    return union(out)


def box_wires():
    """The cores inside: drawn, not checked."""
    out = []
    xe = -BOX_IX / 2 + 4
    for y, z in ((0.0, ENTRY_Z),):
        for dy, ty in ((-1.5, MOD_Y0[0] + 3), (0.0, MOD_Y0[1] + 3), (1.5, WAGO_AT[0][1] + 9)):
            tx = MOD_X0 + 10 if ty != WAGO_AT[0][1] + 9 else WAGO_AT[0][0] + 4
            out.append(wire([(xe, y + dy, z), (xe + 12, y + dy, z + 6), (tx, ty, RIM_Z - 6), (tx, ty, MOD_Z0 + 12)], 0.8, 10))
    return union(out)


def box_to_world(m):
    """Print pose to the world: the mounting face up against the end cabinet's underside, the lid down."""
    return m.rotate((180, 0, 0)).translate((BOX_X, BOX_Y, CAB_Z))


def box_pt(p):
    x, y, z = p
    return (BOX_X + x, BOX_Y - y, CAB_Z - z)


# ================================================================= the button pod and the leads
def button_pod():
    """A 12 mm push button pointing down, in a cup under the cabinet; two screws up through its ears. Its own frame:
    the mounting face at z = 0, the cup's face at z = POD_H. Print mounting face down."""
    m = cyl(POD_R, 0, POD_H, 0, 0, 64) - cyl(POD_R - 2.0, -1, POD_H - 2.0, 0, 0, 64)
    m = m - cyl(BUTTON_HOLE / 2, POD_H - 3, POD_H + 1, 0, 0, 48)
    ears = union([cyl(5.0, 0, 3.0, sx * (POD_R + 4.0), 0, 32) for sx in (-1, 1)] +
                 [box(POD_R - 1.5, -5.0, 0, POD_R + 4.0, 5.0, 3.0), box(-POD_R - 4.0, -5.0, 0, -POD_R + 1.5, 5.0, 3.0)])
    m = m + ears
    slot = box(-3.0, POD_R - 3.0, -1, 3.0, POD_R + 1, 4.0)                 # the lead out, at the mounting face
    h = (SCREW_HEAD_D - SCREW_D) / 2
    holes = []
    for sx in (-1, 1):
        x = sx * (POD_R + 4.0)
        holes += [cyl(SCREW_D / 2, -1, 4, x, 0, 24),
                  v1.revolve([(0, 3.0 - h), (SCREW_D / 2, 3.0 - h), (SCREW_HEAD_D / 2, 3.01), (0, 3.01)], 32).translate((x, 0, 0))]
    return m - slot - union(holes)


def button():
    """The push button: its bezel and cap under the pod, its body and terminals inside."""
    return cyl(7.5, POD_H, POD_H + 2.0, 0, 0, 32) + cyl(4.5, POD_H + 2.0, POD_H + 4.5, 0, 0, 32) + \
        cyl(5.9, POD_H - 13.0, POD_H, 0, 0, 32)


def pod_to_world(m):
    return m.rotate((180, 0, 0)).translate((POD_AT[0], POD_AT[1], CAB_Z))


def lead_path():
    """The strip's lead from the channel's end cap to the box's grommet."""
    a = CH_X[0] - END_CAP_T
    zc = CAB_Z - CH_DROP
    gx, gy, gz = box_pt((-BOX_IX / 2 - BOX_WALL - 6.0, 0.0, ENTRY_Z))
    return [(a, CH_YC, zc), (a - 8, CH_YC, zc), (a - 12, CH_YC + 20, CAB_Z - 4), (a - 12, gy - 30, CAB_Z - 4),
            (gx - 16, gy, gz), (gx + 4, gy, gz)]


def button_path():
    gx, gy, gz = box_pt((-BOX_IX / 2 - BOX_WALL - 6.0, -28.0, ENTRY_Z))
    px, py = POD_AT
    return [(px, py + POD_R - 1, CAB_Z - 2), (px - 30, py + POD_R + 10, CAB_Z - 3), (BOX_X + BOX_IX / 2 + 30, gy, CAB_Z - 3),
            (BOX_X - BOX_IX / 2, BOX_Y - BOX_IY / 2 - BOX_WALL - 6, CAB_Z - 3), (gx - 16, gy, CAB_Z - 4), (gx - 14, gy, gz), (gx + 4, gy, gz)]


def supply_path():
    gx, gy, gz = box_pt((-BOX_IX / 2 - BOX_WALL - 6.0, 28.0, ENTRY_Z))
    hx, hy = CORD_HOLE
    px, py = PSU_AT
    return [(px - PSU[0] / 2, py, CAB_Z + PANEL + PSU[2] / 2), (hx + 10, hy, CAB_Z + PANEL + 12), (hx, hy, CAB_Z + PANEL),
            (hx, hy, CAB_Z - 10), (gx - 14, gy, gz), (gx + 4, gy, gz)]


def path_len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def leads():
    return wire(lead_path(), 2.6, 14) + wire(button_path(), 1.8, 12)


def supply():
    px, py = PSU_AT
    L, W, T = PSU
    return box(px - L / 2, py - W / 2, CAB_Z + PANEL, px + L / 2, py + W / 2, CAB_Z + PANEL + T)


def supply_leads():
    px, py = PSU_AT
    dc = wire(supply_path(), 1.9, 12)
    ac = wire([(px + PSU[0] / 2, py, CAB_Z + PANEL + 15), (px + PSU[0] / 2 + 60, py, CAB_Z + PANEL + 8),
               (CAB_W - PANEL - 20, -40, CAB_Z + PANEL + 8), (CAB_W - PANEL - 20, -20, CAB_Z + 300)], 2.6, 12)
    return dc, ac


def plug_socket():
    """A socket inside the cabinet for the supply, as in many kitchens; otherwise one above the worktop."""
    return box(CAB_W - PANEL - 60, -12, CAB_Z + 290, CAB_W - PANEL + 0, -8.0, CAB_Z + 376)


# ================================================================= the sums (the planner re-does these in JavaScript)
STRIP_V = 12.0
WPM = 8.0               # 12 V CCT COB, each white's watts a metre at full; with constant brightness the strip draws this
LM_PER_W = 95.0         # warm and cool whites, about the same; check the datasheet
CUT_DEG = 60.0          # the channel's walls cut the strip's light off past this from its axis
WARM_K, COOL_K = 2700.0, 6500.0
CCT = 3500.0            # the default colour
BRIGHT = 0.8            # and brightness
BOARD_W = 1.5
SUPPLIES = [("GST25A12", 25.0), ("GST40A12", 40.0), ("GST60A12", 60.0), ("GST90A12", 90.0)]
SUPPLY_LOAD = 0.8
MODULE_A = 5.0
TASK_LUX = 300.0        # the least for a worktop
N_SEG = 240             # the strip, in this many pieces, for the sums
RAIL_OHM_M = 0.12       # the strip's rails, there and back, a metre
PINS = {"warm": "D3", "cool": "D8", "button": "D9"}


def mix(cct):
    """The two whites' shares for a colour, with constant brightness: they always add up to 1. Linear in mireds, as
    ESPHome's cwww light does it."""
    m, mw, mc = 1e6 / cct, 1e6 / WARM_K, 1e6 / COOL_K
    w = max(0.0, min(1.0, (m - mc) / (mw - mc)))
    return w, 1.0 - w


def lux_at(py, pz, wall, x, length, xa, sy, sz, tilt, lm_m, cut=CUT_DEG, n=N_SEG):
    """The light at a point: on the worktop (wall False, the point at (x, py, pz), facing up) or on the wall (wall True,
    facing the room). The strip is a line from xa along X for length metres, at (sy, sz), its axis tilted back from
    straight down. Each piece of it is a Lambertian emitter, cut off past cut degrees by the channel. Metres."""
    t = math.radians(tilt)
    ny, nz = math.sin(t), -math.cos(t)
    i0 = lm_m / math.pi                            # a Lambertian line's peak, cd a metre
    cc = math.cos(math.radians(cut))
    dl = length / n
    e = 0.0
    for k in range(n):
        sx = xa + (k + 0.5) * dl
        vx, vy, vz = x - sx, py - sy, pz - sz
        r2 = vx * vx + vy * vy + vz * vz
        r = math.sqrt(r2)
        c = (ny * vy + nz * vz) / r
        if c < cc:
            continue
        inc = vy / r if wall else -vz / r
        if inc <= 0:
            continue
        e += i0 * c * inc * dl / r2
    return e


def sightline(eye_z, ly, lz, tilt, top_d=TOP_D / 1000, cab_d=CAB_D / 1000, door_t=DOOR_T / 1000,
              drop=DOOR_DROP / 1000, cab_z=CAB_Z / 1000, back=EYE_BACK / 1000):
    """Whether an eye eye_z m up, back from the worktop's edge, sees the diffuser's face at (ly, lz): the doors' lip
    hides it if the line to it passes above the lip's bottom edge; and it's lit only if it faces the eye."""
    ey = -top_d - back
    fy, fz = -cab_d - door_t, cab_z - drop
    z_at = eye_z + (lz - eye_z) * (fy - ey) / (ly - ey)
    hidden = z_at >= fz
    t = math.radians(tilt)
    faces = math.sin(t) * (ey - ly) - math.cos(t) * (eye_z - lz) > 0
    return {"hidden": hidden, "faces": faces, "glare": faces and not hidden}


def cabinet_plan(run=RUN_L / 1000, gap=GAP / 1000, tilt=TILT, wpm=WPM, lmw=LM_PER_W, bright=BRIGHT, cct=CCT,
                 top_d=TOP_D / 1000, ch_y=CH_YC / 1000, drop=CH_DROP / 1000, cut=CUT_DEG):
    """The light on the worktop and the wall at full and at the set brightness, the watts and the supply, and whether
    the strip shows. Metres."""
    length = run - 2 * (END_GAP + CH_PAST) / 1000
    xa = (END_GAP + CH_PAST) / 1000
    w = wpm * length
    lm_m = wpm * lmw
    t = math.radians(tilt)
    sy, sz = ch_y + math.sin(t) * CH_H / 2000, gap - drop - math.cos(t) * CH_H / 2000
    mid = run / 2

    def top(y, x=mid):
        return lux_at(y, 0.0, False, x, length, xa, sy, sz, tilt, lm_m, cut)
    e_front, e_mid, e_back = top(-top_d + 0.1), top(-top_d / 2), top(-0.1)
    e_end = top(-top_d / 2, 0.05)
    e_wall = lux_at(0.0, 0.15, True, mid, length, xa, sy, sz, tilt, lm_m, cut)
    lo, hi = min(e_front, e_mid, e_back), max(e_front, e_mid, e_back)
    amps = w / STRIP_V
    total = w + BOARD_W
    pick = next(((n, sw) for n, sw in SUPPLIES if total <= sw * SUPPLY_LOAD), None)
    name, sw = pick if pick else (SUPPLIES[-1][0] + " (too small)", SUPPLIES[-1][1])
    stand = sightline((EYE_STAND - TOP_Z) / 1000, sy, sz, tilt, top_d=top_d, cab_z=gap)    # heights from the worktop
    sit = sightline((EYE_SIT - TOP_Z) / 1000, sy, sz, tilt, top_d=top_d, cab_z=gap)
    warm, cool = mix(cct)
    v_far = STRIP_V - amps * RAIL_OHM_M * length / 2
    return {"length": length, "w": w, "amps": amps, "lumens": w * lmw, "e_front": e_front, "e_mid": e_mid,
            "e_back": e_back, "e_end": e_end, "e_wall": e_wall, "even": lo / hi if hi > 0 else 0.0,
            "e_set": e_mid * bright, "task_ok": lo * bright >= TASK_LUX or lo >= TASK_LUX,
            "total_w": total, "supply": name, "supply_w": sw, "load": total / sw, "fits": pick is not None,
            "module_ok": amps <= MODULE_A, "stand_glare": stand["glare"], "sit_glare": sit["glare"],
            "stand_hidden": stand["hidden"], "sit_hidden": sit["hidden"], "warm": warm, "cool": cool,
            "v_far": v_far, "set_w": w * bright + BOARD_W}


# ================================================================= the parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0):
    return v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)


def B(fn):
    return lambda: box_to_world(fn())


EX_DOWN = (0, 0, -90)
EX_BOX, EX_LID = (0, 0, -60), (0, 0, -150)


def build_parts():
    pl = cabinet_plan()
    n = len(clip_xs())
    return [
        part("floor", "Floor", floor_, "floor", (0, 0, 0), "context", "Floor."),
        part("wall", "Wall", wall, "wallpaint", (0, 0, 0), "context", "The kitchen wall."),
        part("tiles", "Backsplash", tiles, "tile", (0, 0, 0), "context", "Tiles."),
        part("worktop", "Worktop", worktop, "worktop", (0, 0, 0), "context",
             f"{TOP_D:.0f} mm deep, its top {TOP_Z:.0f} mm up."),
        part("base", "Base units", base_units, "door", (0, 0, 0), "context", "Base units."),
        part("plinth", "Plinth", plinth, "plinth", (0, 0, 0), "context", "Plinth."),
        part("carcass", "Wall cabinets", carcasses, "carcass", (0, 0, 0), "context",
             f"{N_CAB} of them, {CAB_W:.0f} mm wide, {CAB_D:.0f} mm deep, {GAP:.0f} mm over the worktop."),
        part("doors", "Doors", doors, "door", (0, 0, 0), "context",
             f"They hang {DOOR_DROP:.0f} mm below the cabinets: the lip that hides the strip."),
        part("handles", "Handles", handles, "steel", (0, 0, 0), "context", "Handles."),
        part("things", "Things", things, "thing", (0, 0, 0), "context", "A kettle and a chopping board."),
        part("clips", "Clips", clips, "printed_white", (0, 0, -40), "printed",
             f"{n} of them, no more than {CLIP_PITCH:.0f} mm apart, tilting the channel {TILT:g}° back. One screw each "
             "up into the cabinet's bottom. Print on its side.", "clips"),
        part("clip_screws", "3.5 × 12 mm screws", clip_screws, "steel", (0, 0, -40), "bought", "Countersunk wood screws.",
             "clips"),
        part("channel", "Aluminium channel", channel, "alu", EX_DOWN, "bought",
             f"17 × 7 mm, {CH_X[1] - CH_X[0]:.0f} mm, lens down and tilted back.", "channel"),
        part("diffuser", "Diffuser", diffuser, "diffuser", EX_DOWN, "bought", "Opal: no dots on a shiny worktop.", "channel"),
        part("end_caps", "End caps", end_caps, "endcap", EX_DOWN, "bought", "The channel's own, one drilled for the lead.",
             "channel"),
        part("strip", "CCT COB strip", strip, "strip", (0, 0, -120), "bought",
             f"{pl['length'] * 1000:.0f} mm of 12 V CCT COB, {WPM:g} W/m: {pl['w']:.1f} W and ≈{pl['lumens']:.0f} lm at full.",
             "light"),
        part("leds", "LEDs", strip_leds, "led", (0, 0, -120), "bought",
             f"Warm {WARM_K:.0f} K and cool {COOL_K:.0f} K, CRI 90+.", "light", glow=2.0),
        part("leads", "Leads", leads, "cable", (0, 0, 0), "bought",
             f"The strip's 3-core lead, {path_len(lead_path()) / 1000 + 0.2:.1f} m, and the button's 2-core, "
             f"{path_len(button_path()) / 1000 + 0.2:.1f} m, in adhesive cable clips.", "leads"),
        part("box", "Controller box", B(box_body), "printed_white", (0, 0, 0), "printed",
             "Two screws up into the end cabinet's bottom. Three holes in its end: the supply's jack, the strip and the "
             "button. Print mounting face down.", "box"),
        part("lid", "Box lid", B(lid), "printed_white", EX_LID, "printed", "Vented. Four M3 screws into heat-set inserts.",
             "lid"),
        part("lid_screws", "M3 × 8 screws", B(lid_screws), "steel", EX_LID, "bought", "Into the box's bosses.", "lid"),
        part("inserts", "M3 heat-set inserts", B(box_inserts), "brass", (0, 0, 0), "bought", "Four in the bosses, four in "
             "the standoffs.", "box"),
        part("board", "V2 control board (power and logic)", B(board), "pcb", EX_BOX, "made",
             "Fitted with its power and logic only. D3 and D8 on J4 drive the modules; D9 reads the button.", "board"),
        part("board_parts", "Board parts", B(board_parts), "module", EX_BOX, "made", "The V2 board's parts.", "board"),
        part("xiao", "XIAO ESP32-C6", B(board_xiao), "pcb_black", EX_BOX, "bought", "Runs ESPHome over Thread.", "board"),
        part("board_screws", "M3 × 6 screws", B(board_screws), "steel", EX_BOX, "bought", "Into the standoffs.", "board"),
        part("mod_pcbs", "MOSFET modules", B(mod_pcbs), "module", EX_BOX, "bought",
             "Two AOD4184 modules on foam tape: the warm white on D3, the cool on D8.", "modules"),
        part("mod_terminals", "Their terminals", B(mod_terminals), "terminal", EX_BOX, "bought",
             "VIN from the 12 V bus; OUT− to the strip's warm or cool core.", "modules"),
        part("mod_parts", "Their parts", B(mod_parts), "fet", EX_BOX, "bought", "The MOSFET and the signal pins.", "modules"),
        part("wago", "WAGO 221-413", B(wagos), "wago", EX_BOX, "bought", "The 12 V bus: the jack, the board, the strip's +.",
             "modules"),
        part("entries", "Jack and grommets", B(entry_parts), "nylon", (0, 0, 0), "bought",
             "A 5.5 × 2.1 mm panel jack for the supply; grommets for the strip's and the button's leads.", "box"),
        part("box_wires", "Wires inside", B(box_wires), "cable", EX_BOX, "bought", "Drawn, not checked.", "modules"),
        part("pod", "Button pod", lambda: pod_to_world(button_pod()), "printed_white", (0, 0, -40), "printed",
             "Two screws up into the cabinet. Print mounting face down.", "button"),
        part("button", "12 mm push button", lambda: pod_to_world(button()), "steel", (0, 0, -60), "bought",
             "Momentary, normally open. Press: on and off. Hold: dim. Press twice: warmer or cooler.", "button"),
        part("psu", "12 V plug-in supply", supply, "psu", (0, 0, 60), "bought",
             f"A Mean Well {pl['supply']}: {pl['total_w']:.0f} W of {pl['supply_w']:.0f} W ({pl['load'] * 100:.0f} %).",
             "power"),
        part("psu_dc", "Its 12 V lead", lambda: supply_leads()[0], "cable", (0, 0, 0), "bought",
             "Down through a 12 mm hole in the cabinet's bottom to the box's jack.", "power"),
        part("psu_ac", "Its mains lead", lambda: supply_leads()[1], "cable_feed", (0, 0, 0), "bought",
             "To a socket in the cabinet, or one above the worktop.", "power"),
        part("socket", "Socket", plug_socket, "socket", (0, 0, 0), "context", "A socket in the cabinet."),
    ]


PARTS = build_parts()


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    pl = cabinet_plan()
    bx, ld = box_body(), lid()
    inside = {"board": board(), "board parts": board_parts(), "XIAO": board_xiao(), "module PCBs": mod_pcbs(),
              "module terminals": mod_terminals(), "module parts": mod_parts(), "WAGO": wagos(), "board screws": board_screws()}
    for k, m in inside.items():
        v = vol(bx ^ m)
        if v > (1.5 if k == "board screws" else 0.3):
            bad.append(f"box: the {k} runs into it ({v:.1f} mm³)")
        v = vol(ld ^ m)
        if v > 0.05:
            bad.append(f"lid: the {k} runs into it ({v:.2f} mm³)")
    names = [n for n in inside if n != "board screws"]
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if {a, b} <= {"board", "board parts", "XIAO"} or {a, b} <= {"module PCBs", "module terminals", "module parts"}:
                continue
            v = vol(inside[a] ^ inside[b])
            if v > 0.05:
                bad.append(f"inside the box: the {a} and the {b} overlap ({v:.2f} mm³)")
    v = vol(bx ^ ld)
    if v > 0.05:
        bad.append(f"lid: it runs into the box ({v:.2f} mm³)")
    v = vol(entry_parts() ^ union(list(inside.values())))
    if v > 0.05:
        bad.append(f"box: the jack or a grommet runs into the parts inside ({v:.2f} mm³)")
    # the light under the cabinets
    cab, dr = carcasses(), doors()
    ch, cl = channel(), clips()
    for name, m in (("channel", ch), ("clips", cl), ("end caps", end_caps())):
        for what, s in (("cabinets", cab), ("doors", dr)):
            v = vol(m ^ s)
            if v > 0.05:
                bad.append(f"the {name} run into the {what} ({v:.1f} mm³)")
    v = vol(ch ^ cl)
    if v > 0.05:
        bad.append(f"the channel runs into its clips ({v:.2f} mm³)")
    v = vol(box_to_world(bx) ^ union([ch, cl]))
    if v > 0.05:
        bad.append(f"the box runs into the channel or a clip ({v:.1f} mm³)")
    pod = pod_to_world(button_pod())
    for what, s in (("channel", ch), ("clips", cl), ("box", box_to_world(bx)), ("doors", dr)):
        if vol(pod ^ s) > 0.05:
            bad.append(f"the button pod runs into the {what}")
    lo = ch.bounding_box()[2]
    if lo < CAB_Z - DOOR_DROP - 12.0:
        bad.append(f"the channel hangs {CAB_Z - lo:.0f} mm below the cabinets, well past the doors' {DOOR_DROP:g} mm lip")
    if not 0 <= TILT <= MAX_TILT:
        bad.append(f"tilt: {TILT:g}° is past the 0 to {MAX_TILT:g}° the clip is drawn for")
    for x in clip_xs():
        if any(abs(x - k * CAB_W) < PANEL + CLIP_W / 2 for k in range(1, N_CAB)):
            bad.append(f"a clip at {x:.0f} mm lands on the sides between two cabinets")
    if pl["stand_glare"]:
        bad.append("glare: the lit diffuser shows from a standing height; tilt it further back or lower the doors")
    if not pl["task_ok"]:
        bad.append(f"light: {min(pl['e_front'], pl['e_mid'], pl['e_back']):.0f} lux at the least on the worktop, under "
                   f"{TASK_LUX:g}: tilt it less, or a brighter strip")
    if not pl["module_ok"]:
        bad.append(f"power: {pl['amps']:.1f} A is over a module's {MODULE_A:g} A")
    if not pl["fits"]:
        bad.append(f"supply: {pl['total_w']:.0f} W is more than a GST90A12 should carry; split the run")
    return bad


# ================================================================= specs, viewer
PETG_DENSITY = 1.27
LINKS = {"planner": "worktop_planner.html", "guide": "cabinet_build_guide.html", "viewer": "cabinet_light_viewer.html"}
PRINTED = {"clip": lambda: clip(0.0), "box": box_body, "lid": lid, "button pod": button_pod}


def printed_count():
    return {"clip": len(clip_xs()), "box": 1, "lid": 1, "button pod": 1}


def grams(m):
    return m.volume() / 1000 * PETG_DENSITY


def specs():
    pl = cabinet_plan()
    n = printed_count()
    total_g = sum(grams(f()) * n[k] for k, f in PRINTED.items())
    return [
        ("Light", f"12 V CCT COB, {WARM_K:.0f} to {COOL_K:.0f} K, CRI 90+, {WPM:g} W/m · {pl['length'] * 1000:.0f} mm · "
                  f"≈{pl['lumens']:.0f} lm at full"),
        ("Worktop", f"{GAP:.0f} mm under the cabinets · ≈{pl['e_front']:.0f} lux at the front, {pl['e_mid']:.0f} in the "
                    f"middle, {pl['e_back']:.0f} at the back, at full · {pl['e_wall']:.0f} on the wall"),
        ("Aim", f"{TILT:g}° back from straight down, {CH_YC + CAB_D:.0f} mm behind the doors · hidden standing" + ("; seen from a stool" if pl["sit_glare"] else "")),
        ("Power", f"A Mean Well {pl['supply']} · {pl['total_w']:.1f} W at full, {pl['amps']:.2f} A"),
        ("Control", "V2 board, power and logic · two MOSFET modules on D3 and D8 · a push button on D9 · ESPHome over "
                    "Thread"),
        ("Fixing", f"{n['clip']} clips, one screw each · the box and the pod, two each"),
        ("Print", f"≈{total_g:.0f} g PETG solid · no supports"),
    ]


def write_viewer(parts, path):
    pl = cabinet_plan()
    ly, lz = lens_point()
    model = {
        "strip": {"c": [round((STRIP_X[0] + STRIP_X[1]) / 2, 1), round(ly, 1), round(lz, 1)],
                  "len": STRIP_X[1] - STRIP_X[0], "tilt": TILT},
        "bright": BRIGHT, "cct": CCT, "warm_k": WARM_K, "cool_k": COOL_K, "w": round(pl["w"], 2),
        "lumens": round(pl["lumens"]), "lux": [round(pl["e_front"]), round(pl["e_mid"]), round(pl["e_back"])],
        "views": {"kitchen": [[-900, -2600, 1750], [RUN_L * 0.5, -250, 1050]],
                  "under": [[RUN_L * 0.5, -1250, TOP_Z + 60], [RUN_L * 0.5, -200, CAB_Z - 30]],
                  "clip": [[clip_xs()[1] + 140, -420, CAB_Z - 120], [clip_xs()[1], CH_YC, CAB_Z - 12]],
                  "box": [[BOX_X + 40, BOX_Y - 160, CAB_Z - 420], [BOX_X, BOX_Y, CAB_Z - 20]],
                  "worktop": [[RUN_L * 0.5, -1500, 1500], [RUN_L * 0.5, -300, TOP_Z]]},
        "specs": specs(), "parts": []}
    for p in PARTS:
        key = p["key"]
        g = round(grams(parts[key]), 1) if p["kind"] == "printed" else None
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
COLORS = {"printed_white": "#ebe8e1", "alu": "#c9ced3", "diffuser": "#f4f3ef", "endcap": "#d8d8d4", "strip": "#f3e6c4",
          "led": "#ffe6b0", "steel": "#9aa0a6", "cable": "#ededed", "cable_feed": "#d9d9d9", "pcb": "#1f5a40",
          "pcb_black": "#1d1f1e", "module": "#2d4a6b", "terminal": "#2f8f4f", "fet": "#202224", "brass": "#c9a24a",
          "wago": "#e9ecef", "nylon": "#202020", "psu": "#2a2c2e", "floor": "#b49a7c", "wallpaint": "#e9e5dd",
          "tile": "#f2f0ea", "worktop": "#6b6560", "door": "#c9d3cf", "plinth": "#a9b2ae", "carcass": "#f1efe9",
          "thing": "#b7a98f", "socket": "#f4f4f1"}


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

    skip = ("inserts", "lid_screws", "board_screws", "box_wires", "floor")
    scene = [(parts[p["key"]], p["mat"], 1) for p in PARTS if p["key"] not in skip]
    shot("kitchen", scene, [(-900, -2600, 1750), (RUN_L * 0.5, -250, 1050), (0, 0, 1)], size=(1500, 1000))
    under = [(parts[p["key"]], p["mat"], 1) for p in PARTS if p["key"] not in skip + ("doors", "handles")]
    shot("under", under, [(RUN_L * 0.5, -1250, TOP_Z + 60), (RUN_L * 0.5, -200, CAB_Z - 30), (0, 0, 1)], size=(1500, 800))
    xc = clip_xs()[1]
    cut = box(xc - 40, -CAB_D - 40, CAB_Z - 60, xc + 40, 0, CAB_Z + 40)
    shot("clip", [(clip(xc), "printed_white", 1), (channel() ^ cut, "alu", 1), (clip_screw(xc), "steel", 1),
                  (strip() ^ cut, "strip", 1), (diffuser() ^ cut, "diffuser", 1), (carcasses() ^ cut, "carcass", 1),
                  (doors() ^ cut, "door", 1)],
         [(xc + 150, -420, CAB_Z - 110), (xc, CH_YC + 10, CAB_Z - 12), (0, 0, 1)], size=(1100, 900))
    inside = [(box_body(), "printed_white", 1), (board(), "pcb", 1), (board_parts(), "module", 1),
              (board_xiao(), "pcb_black", 1), (mod_pcbs(), "module", 1), (mod_terminals(), "terminal", 1),
              (mod_parts(), "fet", 1), (wagos(), "wago", 1), (entry_parts(), "nylon", 1), (box_wires(), "cable", 1),
              (box_inserts(), "brass", 1), (board_screws(), "steel", 1)]
    shot("box", inside, [(0, -60, 330), (0, 0, 10), (0, 1, 0)], size=(1300, 900))
    pod = [(button_pod(), "printed_white", 1), (button(), "steel", 1)]
    shot("pod", pod, [(70, -60, -50), (0, 0, 8), (0, 0, 1)], size=(800, 700))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG


def petg_config():
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    return M.BAMBU_CONFIG


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def clip_print():
    """On its side, an end face on the bed: the lips flex along the layers."""
    return flat(clip(0.0).rotate((0, 90, 0)))


def lid_print():
    return flat(lid().rotate((180, 0, 0)))


def fit_plates():
    """PLA, before the set: a clip (the channel's fit, the screw's head), the button pod (the button's hole) and the
    lid (its plug in the box's rim, when the box is printed)."""
    return [("1 Fit check - clip, pod and lid", [("Clip", clip_print()), ("Button pod", flat(button_pod())),
                                                ("Lid", lid_print())])]


def petg_plates():
    n = printed_count()
    small = [(f"Clip {k + 1}", clip_print()) for k in range(n["clip"])] + [("Button pod", flat(button_pod()))]
    return [("1 Cabinet light - box and lid", [("Box", flat(box_body())), ("Lid", lid_print())]),
            ("2 Cabinet light - clips and pod", small)]


# ================================================================= planner
STRIPS = [
    {"key": "cct8", "label": "12 V CCT COB, 8 W/m a white", "wpm": 8.0, "lmw": 95.0},
    {"key": "cct5", "label": "12 V CCT COB, 5 W/m a white", "wpm": 5.0, "lmw": 95.0},
    {"key": "cct12", "label": "12 V CCT COB, 12 W/m a white", "wpm": 12.0, "lmw": 95.0},
    {"key": "smd", "label": "12 V CCT 2835, 120 a metre, 9.6 W/m", "wpm": 9.6, "lmw": 100.0},
    {"key": "custom", "label": "Yours", "wpm": 8.0, "lmw": 95.0},
]


def write_planner(path):
    pl = cabinet_plan()
    plan = {"strip_v": STRIP_V, "wpm": WPM, "lmw": LM_PER_W, "cut": CUT_DEG, "warm_k": WARM_K, "cool_k": COOL_K,
            "board_w": BOARD_W, "supplies": [{"name": n, "w": w} for n, w in SUPPLIES], "supply_load": SUPPLY_LOAD,
            "module_a": MODULE_A, "task_lux": TASK_LUX, "n_seg": N_SEG, "rail": RAIL_OHM_M, "pins": PINS,
            "end_gap": END_GAP, "ch_past": CH_PAST, "ch_h": CH_H, "cab_d": CAB_D, "door_t": DOOR_T, "door_drop": DOOR_DROP,
            "eye_stand": EYE_STAND, "eye_sit": EYE_SIT, "eye_back": EYE_BACK, "top_z": TOP_Z, "strips": STRIPS,
            "max_tilt": MAX_TILT,
            "defaults": {"run": RUN_L / 1000, "gap": GAP / 1000, "tilt": TILT, "strip": "cct8", "wpm": WPM, "lmw": LM_PER_W,
                         "bright": BRIGHT, "cct": CCT, "top_d": TOP_D / 1000, "ch_y": CH_YC / 1000, "drop": CH_DROP / 1000},
            "check": {"e_mid": round(pl["e_mid"], 2), "supply": pl["supply"]}}
    tpl = open(os.path.join(HERE, "worktop_planner_template.html")).read()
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


BOM_SECTIONS = (("light", "The light"), ("control", "Control"), ("power", "Power"), ("fixing", "Fixing"))


def write_bom():
    rows = bom_rows()
    n = printed_count()

    def cell_(s):
        return s.replace("|", "\\|")
    md = ["# Under-cabinet light: bill of materials", "",
          f"Generated by `cabinet_light.py` from `bom.csv` and the model, for {RUN_L / 1000:.2f} m of wall cabinets.",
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
    pl = cabinet_plan()
    print(f"  {RUN_L:.0f} mm of cabinets {GAP:.0f} mm up, the channel {TILT:g}° back: {pl['length'] * 1000:.0f} mm of strip, "
          f"{pl['w']:.1f} W, ≈{pl['lumens']:.0f} lm; {len(clip_xs())} clips", file=sys.stderr)
    print(f"  worktop at full: {pl['e_front']:.0f} lux at the front, {pl['e_mid']:.0f} in the middle, {pl['e_back']:.0f} at "
          f"the back, {pl['e_end']:.0f} near an end; {pl['e_wall']:.0f} on the wall; even {pl['even'] * 100:.0f} %; "
          f"standing {'sees' if pl['stand_glare'] else 'does not see'} it, sitting {'sees' if pl['sit_glare'] else 'does not see'} it",
          file=sys.stderr)
    print(f"  {pl['supply']}, {pl['total_w']:.1f} W ({pl['load'] * 100:.0f} %)", file=sys.stderr)


if __name__ == "__main__":
    summary()
    problems = checks()
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit(1 if problems else 0)
    os.makedirs(OUT, exist_ok=True)
    parts = build()
    write_viewer(parts, os.path.join(OUT, "cabinet_light_viewer.html"))
    write_planner(os.path.join(OUT, "worktop_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "cabinet_light_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(petg_plates(), os.path.join(OUT, "cabinet_light_petg_set.3mf"), petg_config())
    render_previews(parts)
    sys.path.insert(0, HERE)            # this folder's build_guide
    sys.modules.pop("build_guide", None)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "cabinet_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "cabinet_light_viewer.html"))   # last: it lists the print files and BOM this run wrote
