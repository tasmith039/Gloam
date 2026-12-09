"""
Power box - concept model.

The yard's 12 V hub: where the supply's output splits into the runs, each through its own fuse, and where the system's
Thread border router lives. A sealed ASA box on the house wall beside a Mean Well LPV supply. Mains never comes into
the printed box: the LPV is sealed and has its own mains lead to an outdoor GFCI outlet, and only its 12 V lead comes
in, through a gland.

Inside:
  - an INA226 module with a 2 mOhm shunt on the 12 V: the yard's whole current, voltage and power, and so its energy
  - a + bus and a - bus of WAGO 221 lever connectors, two linked on each
  - an inline ATM blade fuse for each of the four runs, sized to the run and to its cable
  - a sense board: an ADS1115 reading each run's fused side through a 47k / 10k divider. A run that reads under half
    the bus has a blown fuse, and Home Assistant says which
  - Spotlight V2's control board on four standoffs: its XIAO ESP32-C6 is the Thread border router (Wi-Fi and Thread),
    with an FPC antenna on the top wall. It reads the INA226 and the ADS1115 over I2C on J4, and the box's temperature
    on its NTC
Ten entries in the floor: two 1/4 in NPT glands a run (landscape cable is a figure-8 pair: split it, one conductor a
gland, as the tee pod does), one for the supply's round 12 V lead, and an M12 vent. The lid seals on a 2 mm silicone
cord in a groove, on ten M3 screws into heat-set inserts.

Printed (ASA; PLA first to check the fits):
  box - back down, ears on the bed. Posts for the board, the INA226 and the sense board, a WAGO holder and a fuse rack
        are printed in.
  lid - face down.
Bought: the LPV, the V2 board, the INA226 module, an ADS1115 module and stripboard, WAGOs, fuse holders and fuses,
glands, a vent, cord, inserts and screws. See bom.csv.

Parametric:
    ../../.venv/bin/python power_box.py                     # an LPV-100-12, four runs
    ../../.venv/bin/python power_box.py --supply 150        # an LPV-150-12
    ../../.venv/bin/python power_box.py --quick             # checks only

Frames: "box": X across the box, Y up the wall (the floor at -Y), Z out from the wall (the back's outside at z = 0).
"world": Z up, the ground at z = 0, the wall's face in the plane y = 0 and the wall at y > 0.

Run:   ../../.venv/bin/python power_box.py  ->  out/power_box_viewer.html, out/box_planner.html,
       out/power_box_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
import spotlight as v1  # noqa: E402  the glands, the viewer payload and the print-file writer
import spotlight_v2 as v2  # noqa: E402  the control board, the inserts and the vent
from spotlight import box, revolve  # noqa: E402

SEG = 48


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the system's numbers (the planner's defaults)
SUPPLIES = {60: ("Mean Well LPV-60-12", 60.0, 5.0, (162.5, 43.0, 32.0)),
            100: ("Mean Well LPV-100-12", 102.0, 8.5, (190.0, 52.0, 37.0)),
            150: ("Mean Well LPV-150-12", 120.0, 10.0, (220.0, 68.0, 38.8))}
SUPPLY = int(_arg("--supply", 100))
V_OUT = 12.0
RUNS = [("Front bed", 30.0), ("Path", 18.0), ("Back", 24.0), ("Spare", 0.0)]   # the runs and their lights' watts
CABLE_AWG = 14
AMPACITY = {18: 7.0, 16: 10.0, 14: 15.0, 12: 20.0}      # low-voltage landscape cable, A, at most
ATM = [1.0, 2.0, 3.0, 4.0, 5.0, 7.5, 10.0, 15.0, 20.0]  # ATM (mini blade) fuse ratings
FUSE_MARGIN = 1.25            # a fuse at least this much over the run's current
FUSE_MIN = 2.0                # and never less: a cold MR16 or a strip's inrush blows a 1 A
R_FUSE_K = 0.09               # a blade fuse's resistance is about this / its rating, ohm (5 A: 18 mOhm)
R_SHUNT = 0.002               # the INA226 module's shunt, ohm
INA_FS = 0.08192              # the INA226's full-scale shunt voltage, V
R_WIRING = 0.01               # the box's own wiring, WAGOs and the supply lead in it, ohm
BOARD_BR_W = 1.3              # V2's board with Wi-Fi and Thread both on, all the time: the border router
SENSE_W = 0.02                # the ADS1115, the INA226 and the dividers
R_TOP, R_BOT = 47_000.0, 10_000.0   # each run's divider into the ADS1115
ADS_FS = 4.096                # the ADS1115's range at gain 1
BLOWN_FRAC = 0.5              # a run under half the bus has a blown fuse
RTH_BOX = 1.3                 # K/W, the box to still air: about 0.13 m^2 of ASA at 6 W/m^2K
AMBIENT = 30.0                # a summer evening, C
HOT_INSIDE = 55.0             # warn over this inside: the XIAO, the WAGOs and the fuses are happy to about 70


def fuse_for(i):
    need = max(FUSE_MIN, FUSE_MARGIN * i)
    return next((f for f in ATM if f >= need - 1e-9), ATM[-1])


def box_plan(supply_w=None, supply_a=None, runs_w=None, awg=CABLE_AWG, ambient=AMBIENT):
    """The supply's load, each run's fuse, the INA226's settings, the dividers and the box's heat."""
    name, w_rated, a_rated, _ = SUPPLIES[SUPPLY]
    supply_w = w_rated if supply_w is None else supply_w
    supply_a = a_rated if supply_a is None else supply_a
    runs_w = [w for _, w in RUNS] if runs_w is None else list(runs_w)
    runs = []
    for w in runs_w:
        i = w / V_OUT
        f = fuse_for(i) if w > 0 else FUSE_MIN
        runs.append({"w": w, "i": i, "fuse": f, "fuse_w": i * i * R_FUSE_K / f, "over_cable": f > AMPACITY[awg],
                     "near_fuse": i > 0.8 * f})
    load = sum(runs_w) + BOARD_BR_W + SENSE_W
    i_tot = load / V_OUT
    max_a = math.ceil(supply_a * 1.2 * 10) / 10        # the INA226's range: a little over the supply's
    lsb = max_a / 32768
    cal = math.floor(0.00512 / (lsb * R_SHUNT))
    shunt_w = i_tot * i_tot * R_SHUNT
    heat = shunt_w + sum(r["fuse_w"] for r in runs) + i_tot * i_tot * R_WIRING + BOARD_BR_W + SENSE_W
    rise = heat * RTH_BOX
    ratio = (R_TOP + R_BOT) / R_BOT
    return {"supply_w": supply_w, "supply_a": supply_a, "load_w": load, "i_total": i_tot, "frac": load / supply_w,
            "runs": runs, "max_a": max_a, "lsb_ma": lsb * 1000, "cal": cal, "shunt_fs_a": INA_FS / R_SHUNT,
            "shunt_mv": i_tot * R_SHUNT * 1000, "shunt_w": shunt_w, "heat_w": heat, "rise": rise,
            "inside_c": ambient + rise, "ratio": ratio, "adc_v": V_OUT / ratio, "max_run_v": ADS_FS * ratio,
            "divider_ma": V_OUT / (R_TOP + R_BOT) * 1000, "blown_v": BLOWN_FRAC * V_OUT,
            "kwh_day": load * 6 / 1000, "awg": awg, "ampacity": AMPACITY[awg]}


# ================================================================= the box (box frame)
BOX_WI, BOX_HI, BOX_DI = 224.0, 150.0, 70.0    # inside: width, height, depth (back to rim)
BOX_BACK, BOX_WALL = 3.0, 3.0
BOX_FLOOR = v1.GLAND_WALL                      # 2.0 where the glands go through, so each locknut gets its thread
BOX_RI = 3.0
RIM_Z = BOX_BACK + BOX_DI                      # 73
RIM_W = 12.0
FLANGE_T = 9.0
GROOVE_W, GROOVE_D, GROOVE_OFF = v2.GROOVE_W, v2.GROOVE_D, 3.3
CORD_D = 2.0
INSERT_OFF, INSERT_D, INSERT_DEPTH = 8.3, v2.INSERT_D, 7.0
INSERTS = [(x, s * (BOX_HI / 2 + INSERT_OFF)) for x in (-90.0, -30.0, 30.0, 90.0) for s in (-1, 1)] + \
          [(s * (BOX_WI / 2 + INSERT_OFF), 0.0) for s in (-1, 1)]
LID_T, LID_PLUG = 4.0, 2.0
EAR = (20.0, 26.0, 5.0, 4.5)                   # ears above and below the box: out, wide, thick, hole
EAR_X = 70.0
ENTRY_PITCH = 21.5                             # over the locknuts' 19 mm flats
ENTRIES = ["Run 1 +", "Run 1 -", "Run 2 +", "Run 2 -", "Run 3 +", "Run 3 -", "Run 4 +", "Run 4 -", "Vent", "12 V in"]
ENTRY_X = [ENTRY_PITCH * (k - (len(ENTRIES) - 1) / 2) for k in range(len(ENTRIES))]
ENTRY_Z = BOX_BACK + 30.0
VENT_D, VENT_NUT_AF, VENT_NUT_T = v2.VENT_HOLE_D, v2.VENT_NUT_AF, v2.VENT_NUT_T

STANDOFF_H, STANDOFF_R = 30.0, 4.0
BOARD_C = (-BOX_WI / 2 + 44.5, 28.0)           # V2's board, turned 180 deg as in the eave box: J4 to the right
BOARD_Z0 = BOX_BACK + STANDOFF_H
INA = (40.0, 25.0)                             # the INA226 module (a 20 A one, with a 2 mOhm shunt and screw terminals)
INA_C = (8.0, 34.0)
INA_HOLES = [(-16.0, 0.0), (16.0, 0.0)]        # two M3 holes on its long centre line
INA_Z0 = BOX_BACK + 8.0
SENSE = (64.0, 44.0)                           # the sense board: stripboard with the ADS1115 and the dividers
SENSE_C = (72.0, 38.0)
SENSE_HOLES = [(sx * 27.0, sy * 17.0) for sx in (-1, 1) for sy in (-1, 1)]
SENSE_Z0 = BOX_BACK + 8.0
POST_R = 3.6
WAGO = (30.2, 18.6, 8.4)                       # WAGO 221-415 lying flat
WAGO_X = (-104.0, -70.0)                       # left edges: two columns
WAGO_Y = (-60.0, -36.0)                        # bottom edges: two rows, + bus above, - bus below
WAGO_Z0 = BOX_BACK + 10.0
FUSE = (11.0, 30.0, 9.0)                       # ATM inline fuse holder with its cap
FUSE_X = [-14.0, 2.0, 18.0, 34.0]
FUSE_Y0, FUSE_Z0 = -50.0, BOX_BACK + 2.0
RACK_H = 8.0
ANT = (40.0, 10.0)                             # the FPC antenna, stuck to the top wall's inside

# ================================================================= the wall (world frame)
BOX_AT = (-120.0, 1150.0)                      # the box's centre on the wall: x, z
PSU_AT = (150.0, 1100.0)                       # the LPV's centre, standing up
OUTLET_AT = (420.0, 450.0)                     # an outdoor GFCI outlet with an in-use cover
CONDUIT_XY = (BOX_AT[0] - 10.0, -40.0)         # the runs go into the ground through a sleeve


def rrect(L, W, r):
    """Rounded rectangle centred on the origin."""
    return CrossSection.square((L - 2 * r, W - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 32)


def slab(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG, r1=None):
    return Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if len(ms) > 1 else (ms[0] if ms else Manifold())


def path(pts, r, seg=10):
    """A tube through the points: a hull of spheres, pair by pair."""
    out = []
    for a, b in zip(pts, pts[1:]):
        out.append(Manifold.batch_hull([Manifold.sphere(r, seg).translate(a), Manifold.sphere(r, seg).translate(b)]))
    return union(out)


def inner_cs(grow=0.0):
    return rrect(BOX_WI + 2 * grow, BOX_HI + 2 * grow, BOX_RI + grow)


def groove():
    c = inner_cs(GROOVE_OFF + GROOVE_W / 2) - inner_cs(GROOVE_OFF - GROOVE_W / 2)
    return slab(c, RIM_Z - GROOVE_D, RIM_Z + 1)


def groove_len():
    r = BOX_RI + GROOVE_OFF
    return 2 * (BOX_WI + BOX_HI) - 8 * BOX_RI + 2 * math.pi * r


def gasket():
    c = inner_cs(GROOVE_OFF + CORD_D / 2) - inner_cs(GROOVE_OFF - CORD_D / 2)
    return slab(c, RIM_Z - GROOVE_D, RIM_Z - GROOVE_D + CORD_D)


def rod_holes():
    cx, cy = BOARD_C
    return [(cx + x, cy + y) for x, y in v2.RODS]


def _posts(c, holes, z1, r=POST_R):
    return [cyl(r, BOX_BACK - 0.01, z1, c[0] + x, c[1] + y, 32) - cyl(INSERT_D / 2, z1 - 6, z1 + 1, c[0] + x, c[1] + y, 32)
            for x, y in holes]


def standoffs():
    return _posts(BOARD_C, v2.RODS, BOARD_Z0, STANDOFF_R)


def wago_holder():
    """A block on the back wall with four pockets: the WAGOs lie in them levers out, wire entries down."""
    x0, x1 = WAGO_X[0] - 3, WAGO_X[1] + WAGO[0] + 3
    y0, y1 = WAGO_Y[0], WAGO_Y[1] + WAGO[1] + 3
    blk = box(x0, y0, BOX_BACK - 0.01, x1, y1, WAGO_Z0 + 5.0)
    pockets = [box(x - 0.2, y - 1, WAGO_Z0, x + WAGO[0] + 0.2, y + WAGO[1] + 0.2, WAGO_Z0 + 10)
               for x in WAGO_X for y in WAGO_Y]
    return blk - union(pockets)


def fuse_rack():
    """Ribs between the fuse holders; a zip tie round each holder and its rib holds it."""
    xs = [FUSE_X[0] - FUSE[0] / 2 - 3.2] + [x + FUSE[0] / 2 + 0.2 for x in FUSE_X]
    ribs = [box(x, FUSE_Y0, BOX_BACK - 0.01, x + 3.0, FUSE_Y0 + FUSE[1], BOX_BACK + RACK_H) for x in xs]
    base = box(xs[0], FUSE_Y0, BOX_BACK - 0.01, xs[-1] + 3.0, FUSE_Y0 + FUSE[1], FUSE_Z0)
    return union(ribs + [base])


def _entry(m, x):
    """A part made on V1's gland frame (wall at z 0..wall, outside at z < 0) into the floor at x."""
    return m.rotate((0, 0, 30)).rotate((-90, 0, 0)).translate((x, -BOX_HI / 2 - BOX_WALL, ENTRY_Z))   # nuts flat to flat


def box_body():
    """Print it back down. The rim's flange stands on a 45 deg chamfer, the floor's gland holes print sideways (clean
    the top of each hole if it sags), and the ears lie on the bed."""
    out_w = inner_cs(BOX_WALL)
    shell = slab(out_w, 0, RIM_Z)
    z_ch = RIM_Z - FLANGE_T - (RIM_W - BOX_WALL)
    flange = Manifold.batch_hull([slab(out_w, z_ch, z_ch + 0.01), slab(inner_cs(RIM_W), RIM_Z - FLANGE_T, RIM_Z)])
    ears = []
    for sy in (-1, 1):
        for sx in (-1, 1):
            y0 = BOX_HI / 2 + BOX_WALL - 2
            e = slab(rrect(EAR[1], EAR[0] + 2, 4.0).translate((0, y0 + (EAR[0] + 2) / 2)), 0, EAR[2])
            e = e - cyl(EAR[3] / 2, -1, EAR[2] + 1, 0, y0 + 2 + EAR[0] - 9.0)
            ears.append((e if sy > 0 else e.mirror((0, 1, 0))).translate((sx * EAR_X, 0, 0)))
    m = union([shell, flange] + ears)
    cavity = slab(rrect(BOX_WI, BOX_HI, BOX_RI), BOX_BACK, RIM_Z + 1)
    floor_thin = box(-BOX_WI / 2 + BOX_RI, -BOX_HI / 2 - BOX_WALL + BOX_FLOOR, BOX_BACK, BOX_WI / 2 - BOX_RI,
                     -BOX_HI / 2 + 0.01, z_ch - 1)
    cuts = [cavity, floor_thin, groove()]
    for x, y in INSERTS:
        cuts.append(cyl(INSERT_D / 2, RIM_Z - INSERT_DEPTH, RIM_Z + 1, x, y, 32))
    for name, x in zip(ENTRIES, ENTRY_X):
        d = VENT_D if name == "Vent" else v1.GLAND_HOLE_D
        cuts.append(Manifold.cylinder(20, d / 2, circular_segments=48).rotate((90, 0, 0))
                    .translate((x, -BOX_HI / 2 + 5, ENTRY_Z)))
    m = m - union(cuts)
    inside = standoffs() + _posts(INA_C, INA_HOLES, INA_Z0) + _posts(SENSE_C, SENSE_HOLES, SENSE_Z0)
    return m + union(inside + [wago_holder(), fuse_rack()])


def lid():
    """Print it face down. A shallow plug locates it in the opening; the cord in the rim seals against its face."""
    plate = slab(inner_cs(RIM_W), RIM_Z, RIM_Z + LID_T)
    plug = slab(inner_cs(-0.5), RIM_Z - LID_PLUG, RIM_Z + 0.01)
    holes = [cyl(1.7, RIM_Z - 1, RIM_Z + LID_T + 1, x, y, 24) for x, y in INSERTS]
    # a shallow label recess on the face: the runs' names go on a sticker here
    recess = slab(rrect(120, 40, 4), RIM_Z + LID_T - 0.6, RIM_Z + LID_T + 1).translate((0, 30, 0))
    return (plate + plug) - union(holes + [recess])


def box_screws():
    return union([cyl(2.75, RIM_Z + LID_T, RIM_Z + LID_T + 2.4, x, y, 24) + cyl(1.5, RIM_Z - 6, RIM_Z + LID_T, x, y, 16)
                  for x, y in INSERTS])


def box_inserts():
    rim = [cyl(INSERT_D / 2 + 0.3, RIM_Z - 5.7, RIM_Z, x, y, 24) - cyl(1.5, RIM_Z - 6, RIM_Z + 1, x, y, 16)
           for x, y in INSERTS]
    posts = [(BOARD_Z0, BOARD_C, v2.RODS), (INA_Z0, INA_C, INA_HOLES), (SENSE_Z0, SENSE_C, SENSE_HOLES)]
    inner = [cyl(INSERT_D / 2 + 0.3, z - 5.7, z, c[0] + x, c[1] + y, 24) - cyl(1.5, z - 6, z + 1, c[0] + x, c[1] + y, 16)
             for z, c, holes in posts for x, y in holes]
    return union(rim + inner)


# ----------------------------------------------------------------- what goes in it
def _board_place(m):
    return m.translate((0, 0, BOARD_Z0 - v2.PCB_Z0)).rotate((0, 0, 180)).translate((*BOARD_C, 0))


def board():
    return _board_place(v2.pcb())


def board_parts():
    return _board_place(union([v2.tb_led(), v2.tb_in(), v2.power_parts(), v2.logic_parts(), v2.xiao_socket()]))


def board_xiao():
    return _board_place(v2.xiao_board() + v2.xiao_metal())


def board_screws():
    return union([cyl(2.75, BOARD_Z0 + v2.PCB_T, BOARD_Z0 + v2.PCB_T + 2.4, x, y, 24) for x, y in rod_holes()])


def antenna():
    """The FPC antenna on the top wall's inside, clear of the board's copper, its lead to the XIAO's U.FL."""
    x0 = -BOX_WI / 2 + 20
    film = box(x0, BOX_HI / 2 - 0.25, RIM_Z - 20 - ANT[1], x0 + ANT[0], BOX_HI / 2, RIM_Z - 20)
    u = _board_place(Manifold.sphere(1.2, 8).translate((0, 14, v2.PCB_Z0 + 8)))
    ub = u.bounding_box()
    lead = path([(x0 + 4, BOX_HI / 2 - 1, RIM_Z - 25), (x0 + 6, BOX_HI / 2 - 12, RIM_Z - 30),
                 ((ub[0] + ub[3]) / 2, (ub[1] + ub[4]) / 2, (ub[2] + ub[5]) / 2)], 0.6, 8)
    return film, lead


def ina226():
    """The module: its board, the shunt, a 4-way screw terminal (in +, out +, and the bus's - for its own supply) and
    the chip, with its I2C header toward the board."""
    cx, cy = INA_C
    z = INA_Z0
    pcb = box(cx - INA[0] / 2, cy - INA[1] / 2, z, cx + INA[0] / 2, cy + INA[1] / 2, z + 1.6)
    pcb = pcb - union([cyl(1.6, z - 1, z + 3, cx + x, cy + y, 16) for x, y in INA_HOLES])
    shunt = box(cx - 6, cy - 9, z + 1.6, cx + 6, cy - 4, z + 4.5)
    term = box(cx - 10, cy + 3, z + 1.6, cx + 10, cy + 11, z + 11.6)
    chip = box(cx + 9, cy - 9, z + 1.6, cx + 13, cy - 5, z + 2.8)
    hdr = box(cx - 19, cy - 10, z + 1.6, cx - 16.5, cy + 0, z + 10.0)
    return pcb, union([shunt, term, chip, hdr])


def sense_board():
    cx, cy = SENSE_C
    z = SENSE_Z0
    pcb = box(cx - SENSE[0] / 2, cy - SENSE[1] / 2, z, cx + SENSE[0] / 2, cy + SENSE[1] / 2, z + 1.6)
    pcb = pcb - union([cyl(1.6, z - 1, z + 3, cx + x, cy + y, 16) for x, y in SENSE_HOLES])
    ads = box(cx - 14, cy + 2, z + 11.6, cx + 14, cy + 20, z + 13.2)          # the ADS1115 module on its header
    hdr = box(cx - 12.7, cy + 2.5, z + 1.6, cx + 12.7, cy + 5.0, z + 11.6)
    res = [cyl(0.9, 0, 6.2, 0, 0, 12).rotate((0, 90, 0)).translate((cx - 24 + 7 * k, cy - 6 + (k % 2) * 5, z + 2.6))
           for k in range(8)]
    term = box(cx - 26, cy - 20, z + 1.6, cx + 4, cy - 12, z + 11.6)            # 5-way: four run taps and GND
    return pcb, union([ads, hdr, term] + res)


def wagos():
    out = []
    for x in WAGO_X:
        for y in WAGO_Y:
            body = box(x, y, WAGO_Z0, x + WAGO[0], y + WAGO[1], WAGO_Z0 + WAGO[2])
            levers = [box(x + 0.8 + 6.05 * k, y + 3, WAGO_Z0 + WAGO[2], x + 5.2 + 6.05 * k, y + WAGO[1] - 1,
                          WAGO_Z0 + WAGO[2] + 1.2) for k in range(5)]
            out.append(body + union(levers))
    return union(out)


def fuses():
    holders, blades = [], []
    for x in FUSE_X:
        holders.append(box(x - FUSE[0] / 2, FUSE_Y0, FUSE_Z0, x + FUSE[0] / 2, FUSE_Y0 + FUSE[1], FUSE_Z0 + FUSE[2]))
        blades.append(box(x - 4.5, FUSE_Y0 + FUSE[1] - 1, FUSE_Z0 + 1, x + 4.5, FUSE_Y0 + FUSE[1] + 3, FUSE_Z0 + 8))
    return union(holders), union(blades)


def glands():
    return union([_entry(v1.gland(), x) for name, x in zip(ENTRIES, ENTRY_X) if name != "Vent"])


def vent():
    cap = revolve([(0, -7.0), (6.5, -7.0), (7.5, -6.0), (7.5, -3.0), (0, -3.0)], 48)
    hx = v1.hexagon(14.0, 3.0).translate((0, 0, -3.0))
    thread = cyl(6.0, 0, BOX_FLOOR + VENT_NUT_T + 1.0)
    nut = v1.hexagon(VENT_NUT_AF, VENT_NUT_T).translate((0, 0, BOX_FLOOR))
    return _entry(union([cap, hx, thread, nut]), ENTRY_X[ENTRIES.index("Vent")])


def wires():
    """The box's own wiring, red and black: the supply into the INA226, out to the + bus, the bus to the fuses, the
    fuses to the run glands, the runs' - to the - bus, and the board's and sense board's leads."""
    y_floor = -BOX_HI / 2 + 4
    zw = BOX_BACK + 22
    red, black = [], []
    sx = ENTRY_X[ENTRIES.index("12 V in")]
    ina_in = (INA_C[0] - 6, INA_C[1] + 7, INA_Z0 + 10)
    ina_out = (INA_C[0] + 6, INA_C[1] + 7, INA_Z0 + 10)
    plus = (WAGO_X[0] + 6, WAGO_Y[1] + 2, WAGO_Z0 + 4)
    minus = (WAGO_X[0] + 6, WAGO_Y[0] + 2, WAGO_Z0 + 4)
    red.append([(sx - 3, y_floor, ENTRY_Z), (sx - 3, -20, zw), (60, 0, zw), (ina_in[0], 8, zw), ina_in])
    black.append([(sx + 3, y_floor, ENTRY_Z), (sx + 3, -24, zw - 4), (-60, -60, zw - 4), minus])
    red.append([ina_out, (ina_out[0] + 4, 8, zw + 4), (-60, 0, zw + 4), plus])
    for k, x in enumerate(FUSE_X):
        red.append([(WAGO_X[1] + 6 + 4 * k, WAGO_Y[1] + 2, WAGO_Z0 + 4), (-30, -8, zw - 8 - k), (x, FUSE_Y0 + FUSE[1] + 6, zw - 8 - k),
                    (x, FUSE_Y0 + FUSE[1] + 2, FUSE_Z0 + 5)])
        gx_p, gx_m = ENTRY_X[2 * k], ENTRY_X[2 * k + 1]
        red.append([(x, FUSE_Y0 - 1, FUSE_Z0 + 5), (x, FUSE_Y0 - 6, FUSE_Z0 + 12), (gx_p, y_floor + 6, ENTRY_Z - 6), (gx_p, y_floor, ENTRY_Z)])
        black.append([(gx_m, y_floor, ENTRY_Z), (gx_m, y_floor + 8, ENTRY_Z + 6), (WAGO_X[0] + 8 + 5 * k, WAGO_Y[0] - 4, zw),
                      (WAGO_X[0] + 8 + 5 * k, WAGO_Y[0] + 2, WAGO_Z0 + 4)])
    b_in = _board_place(Manifold.sphere(1, 6).translate((10, -24, v2.PCB_Z0 - 6))).bounding_box()
    bp = ((b_in[0] + b_in[3]) / 2, (b_in[1] + b_in[4]) / 2, (b_in[2] + b_in[5]) / 2)
    red.append([(WAGO_X[1] + 22, WAGO_Y[1] + 4, WAGO_Z0 + 4), (WAGO_X[1] + 22, -6, zw - 4), bp])
    black.append([(WAGO_X[1] + 22, WAGO_Y[0] + 4, WAGO_Z0 + 4), (WAGO_X[1] + 26, -8, zw - 6), (bp[0] + 4, bp[1], bp[2])])
    # the I2C pair to the INA226 and the ADS1115, from J4
    j4 = _board_place(Manifold.sphere(1, 6).translate((-14, 22, v2.PCB_Z0 + 2))).bounding_box()
    jp = ((j4[0] + j4[3]) / 2, (j4[1] + j4[4]) / 2, (j4[2] + j4[5]) / 2)
    i2c = [[jp, (jp[0] + 10, jp[1] + 8, jp[2] + 10), (INA_C[0] - 18, INA_C[1] - 5, INA_Z0 + 12)],
           [(INA_C[0] - 18, INA_C[1] - 5, INA_Z0 + 12), (40, 60, INA_Z0 + 20), (SENSE_C[0] - 12, SENSE_C[1] + 4, SENSE_Z0 + 12)]]
    # each fuse's load side to its tap on the sense board
    taps = [[(x + 4, FUSE_Y0 - 2, FUSE_Z0 + 8), (x + 10, -4, zw), (SENSE_C[0] - 22 + 6 * k, SENSE_C[1] - 16, SENSE_Z0 + 12)]
            for k, x in enumerate(FUSE_X)]
    return (union([path(p, 0.9) for p in red]), union([path(p, 0.9) for p in black]),
            union([path(p, 0.5) for p in i2c]), union([path(p, 0.5) for p in taps]))


# ================================================================= the wall (world frame)
def box_to_world(m):
    return m.rotate((90, 0, 0)).translate((BOX_AT[0], 0, BOX_AT[1]))


def box_pt(p):
    x, y, z = p
    return (BOX_AT[0] + x, -z, BOX_AT[1] + y)


def wall():
    return box(-900, 0, -200, 900, 220, 2400) - box(-901, -1, 2399, 901, 221, 2401)


def ground():
    return box(-900, -1200, -200, 900, 0.5, 0)


def psu():
    """The LPV standing up, its DC end at the top and its mains end at the bottom, on two screws through its tabs."""
    L, W, H = SUPPLIES[SUPPLY][3]
    x, z = PSU_AT
    body = box(x - W / 2, -H, z - L / 2, x + W / 2, 0, z + L / 2)
    fins = union([box(x - W / 2 + 4 + 6 * k, -H - 1.2, z - L / 2 + 10, x - W / 2 + 6 + 6 * k, -H + 0.1, z + L / 2 - 10)
                  for k in range(int((W - 8) / 6))])
    tabs = union([box(x - 6, -3, z + s * (L / 2 + 0.01), x + 6, 0, z + s * (L / 2 + 12)) for s in (-1, 1)])
    return body + fins + tabs


def outlet():
    x, z = OUTLET_AT
    base = box(x - 60, -40, z - 75, x + 60, 0, z + 75)
    cover = box(x - 58, -95, z - 72, x + 58, -40, z + 72)
    return base, cover


def scene_cables():
    """The LPV's 12 V lead up into the box's supply gland; its mains lead down to the outlet; and the four runs, each
    a figure-8 pair split into its two glands, down the wall and into the ground."""
    L, W, H = SUPPLIES[SUPPLY][3]
    x, z = PSU_AT
    g = box_pt((ENTRY_X[-1], -BOX_HI / 2 - BOX_WALL - 18, ENTRY_Z))
    top = z + L / 2
    dc = path([(x, -H / 2, top), (x, -H / 2, top + 30), (x - 40, -26, top + 40), (x - 90, -26, top - 40),
               (g[0] + 60, -30, g[2] - 70), (g[0] + 10, g[1], g[2] - 90), (g[0], g[1], g[2] - 50), (g[0], g[1], g[2])], 3.0)
    ox, oz = OUTLET_AT
    mains = path([(x, -H / 2, z - L / 2), (x, -H / 2, z - L / 2 - 60), (x + 40, -70, oz + 160), (ox - 20, -70, oz + 20),
                  (ox - 20, -60, oz - 40)], 3.5)
    runs = []
    for k in range(4):
        for j in range(2):
            gx = ENTRY_X[2 * k + j]
            p = box_pt((gx, -BOX_HI / 2 - BOX_WALL - 18, ENTRY_Z))
            cx, cy = CONDUIT_XY[0] + (k - 1.5) * 9.0, CONDUIT_XY[1] + (j - 0.5) * 9.0
            runs.append(path([p, (p[0], p[1], p[2] - 60), (cx, cy, 420), (cx, cy, 30), (cx, cy - 20, -60)], 2.6))
    return dc, mains, union(runs)


def conduit():
    """A short sleeve where the runs go into the ground, against strimmers."""
    return cyl(28, -80, 280, *CONDUIT_XY, 32) - cyl(25, -81, 281, *CONDUIT_XY, 32)


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, inside=False):
    p = v1.part(key, label, fn, "world", mat, ex, kind, note, None, group, glow)
    p["inside"] = inside
    return p


def B(fn):
    return lambda: box_to_world(fn())


def build_parts():
    pl = box_plan()
    name = SUPPLIES[SUPPLY][0]
    ex_lid = (0, -160, 0)
    ex_in = (0, -70, 0)
    fuses_txt = ", ".join(f"{r['fuse']:g} A" for r in pl["runs"])
    return [
        part("wall", "House wall", wall, "wall", (0, 0, 0), "context", "A house wall."),
        part("ground", "Ground", ground, "soil", (0, 0, 0), "context", "The bed under it."),
        part("outlet", "Outdoor outlet", lambda: outlet()[0], "outlet", (0, 0, 0), "context",
             "An outdoor GFCI outlet."),
        part("outlet_cover", "In-use cover", lambda: outlet()[1], "outlet_cover", (0, 0, 0), "context",
             "Its in-use cover: it shuts with the plug in."),
        part("psu", name, psu, "psu", (0, 0, 0), "bought",
             f"{name}: sealed, {SUPPLIES[SUPPLY][1]:g} W at 12 V. Its mains lead goes to the GFCI outlet, its 12 V lead "
             "into the box. Mains never comes into the printed box.", "psu"),
        part("mains", "Mains lead", lambda: scene_cables()[1], "cable_mains", (0, 0, 0), "bought",
             "The LPV's own mains lead, with an outdoor plug.", "psu"),
        part("dc_lead", "12 V lead", lambda: scene_cables()[0], "cable", (0, 0, 0), "bought",
             "The LPV's 12 V lead, in through the box's right-hand gland.", "psu"),
        part("runs", "The runs", lambda: scene_cables()[2], "cable", (0, 0, 0), "bought",
             "Four runs of 2-core landscape cable. Each pair is split: one conductor a gland, so each gland seals "
             "round a round wire.", "runs"),
        part("conduit", "Conduit sleeve", conduit, "conduit", (0, 0, 0), "bought",
             "A short sleeve where the runs go into the ground.", "runs"),

        part("box", "Box", B(box_body), "printed_dark", (0, 0, 0), "printed",
             "Back down on the bed. Posts for the board, the INA226 and the sense board, a WAGO holder and a fuse rack "
             "are printed in. Four ears take #10 screws into the wall.", "box"),
        part("lid", "Lid", B(lid), "printed_dark", ex_lid, "printed",
             "Face down on the bed. Ten M3 screws into heat-set inserts in the rim; a label goes in the recess.", "lid"),
        part("gasket", "Silicone cord", B(gasket), "rubber", (0, -110, 0), "bought",
             f"2 mm silicone cord in the rim's groove, about {groove_len() + 20:.0f} mm, its ends butted.", "lid"),
        part("screws", "M3 screws + inserts", lambda: box_to_world(box_screws() + box_inserts()), "steel", ex_lid, "bought",
             "M3 × 10 stainless screws into heat-set inserts.", "lid"),
        part("glands", "Cable glands × 9", B(glands), "nylon", (0, 0, -50), "bought",
             "1/4 in NPT nylon glands with their locknuts: two for each run, one for the 12 V lead.", "entries"),
        part("vent", "Vent", B(vent), "nylon", (0, 0, -50), "bought",
             "An M12 breathable vent: the box breathes as it warms and cools, without drawing in water.", "entries"),

        part("board", "V2 control board", B(board), "pcb", ex_in, "bought",
             "Spotlight V2's board, as it is, on four standoffs: the Thread border router. Its 12 V in from the bus; "
             "J4 gives the I²C to the INA226 and the ADS1115; its NTC reads the box's temperature.", "board", inside=True),
        part("board_parts", "V2 control board", B(board_parts), "pcb_parts", ex_in, "bought", None, "board", inside=True),
        part("xiao", "XIAO ESP32-C6", B(board_xiao), "xiao", ex_in, "bought",
             "On Wi-Fi and Thread at once: the bridge from the yard's lights to Home Assistant.", "board", inside=True),
        part("board_screws", "Board screws", B(board_screws), "steel", ex_in, "bought", None, "board", inside=True),
        part("antenna", "FPC antenna", lambda: box_to_world(antenna()[0]), "pcb_black", (0, 0, 40), "bought",
             "The FPC antenna, stuck to the top wall's inside, on the XIAO's U.FL socket: the box is plastic, so Wi-Fi "
             "and Thread get through.", "board", inside=True),
        part("antenna_lead", "FPC antenna", lambda: box_to_world(antenna()[1]), "wire_black", (0, 0, 40), "bought", None,
             "board", inside=True),
        part("ina", "INA226 module", lambda: box_to_world(ina226()[0]), "pcb", ex_in, "bought",
             f"A 20 A INA226 module with its {R_SHUNT * 1000:g} mΩ shunt: the yard's current, voltage, power and "
             "energy, on the + side before the bus.", "sense", inside=True),
        part("ina_parts", "INA226 module", lambda: box_to_world(ina226()[1]), "pcb_parts", ex_in, "bought", None, "sense",
             inside=True),
        part("sense", "Sense board", lambda: box_to_world(sense_board()[0]), "stripboard", ex_in, "bought",
             f"Stripboard with an ADS1115 module and four {R_TOP / 1000:g}k / {R_BOT / 1000:g}k dividers: each run's "
             "voltage after its fuse. Under half the bus is a blown fuse.", "sense", inside=True),
        part("sense_parts", "Sense board", lambda: box_to_world(sense_board()[1]), "pcb_parts", ex_in, "bought", None,
             "sense", inside=True),
        part("wagos", "WAGO 221-415 × 4", B(wagos), "wago", ex_in, "bought",
             "Two linked for the + bus, two for the - bus, in the holder's pockets.", "bus", inside=True),
        part("fuses", "Fuse holders × 4", lambda: box_to_world(fuses()[0]), "fuse_holder", ex_in, "bought",
             f"Inline ATM blade fuse holders, one a run, zip-tied to the rack's ribs: {fuses_txt} at the defaults.",
             "bus", inside=True),
        part("fuse_blades", "ATM fuses", lambda: box_to_world(fuses()[1]), "fuse_blade", ex_in, "bought", None, "bus",
             inside=True),
        part("wire_red", "Wiring", lambda: box_to_world(wires()[0]), "wire_red", ex_in, "bought",
             "18 AWG for the + side, 18 AWG black for the - side; 24 AWG for the I²C and the taps.", "wiring", inside=True),
        part("wire_black", "Wiring", lambda: box_to_world(wires()[1]), "wire_black", ex_in, "bought", None, "wiring",
             inside=True),
        part("wire_i2c", "Wiring", lambda: box_to_world(wires()[2]), "wire_blue", ex_in, "bought", None, "wiring",
             inside=True),
        part("wire_taps", "Wiring", lambda: box_to_world(wires()[3]), "wire_yellow", ex_in, "bought", None, "wiring",
             inside=True),
    ]


PARTS = build_parts()


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    b = box_body()
    if b.status().name != "NoError" or b.is_empty():
        bad.append(f"box: not a solid ({b.status().name})")
    # the locknuts in the floor: clear of each other and of the walls
    nuts = [_entry(v1.hexagon(v1.GLAND_AF, v1.GLAND_NUT_T).translate((0, 0, v1.GLAND_WALL)), x) for x in ENTRY_X]
    for a, c in zip(nuts, nuts[1:]):
        if vol(a ^ c) > 0.5:
            bad.append("entries: two locknuts overlap")
            break
    g = glands() + vent()
    v = vol(g ^ b)
    if v > 2.0:
        bad.append(f"entries: the glands run into the box ({v:.0f} mm³)")
    # what's inside: clear of each other, the box and the lid
    things = {"board": board() + board_parts() + board_xiao(), "ina": ina226()[0] + ina226()[1],
              "sense": sense_board()[0] + sense_board()[1], "wagos": wagos(), "fuses": fuses()[0] + fuses()[1],
              "glands": g}
    keys = list(things)
    for i, k in enumerate(keys):
        if k != "glands":
            v = vol(things[k] ^ b)
            if v > 2.0:
                bad.append(f"{k}: runs into the box ({v:.0f} mm³)")
            v = vol(things[k] ^ lid())
            if v > 0.5:
                bad.append(f"{k}: runs into the lid ({v:.0f} mm³)")
        for k2 in keys[i + 1:]:
            v = vol(things[k] ^ things[k2])
            if v > 0.5:
                bad.append(f"{k} and {k2}: overlap ({v:.0f} mm³)")
    # the bed
    for name, m in (("box", box_body()), ("lid", lid_print())):
        bb = m.bounding_box()
        if max(bb[3] - bb[0], bb[4] - bb[1]) > 250:
            bad.append(f"{name}: {bb[3] - bb[0]:.0f} × {bb[4] - bb[1]:.0f} mm is too big for the P2S")
    pl = box_plan()
    if pl["frac"] > 0.8:
        bad.append(f"supply: the yard is {100 * pl['frac']:.0f} % of the {SUPPLIES[SUPPLY][0]}")
    for (rname, _), r in zip(RUNS, pl["runs"]):
        if r["over_cable"]:
            bad.append(f"{rname}: a {r['fuse']:g} A fuse is over {CABLE_AWG} AWG's {AMPACITY[CABLE_AWG]:g} A")
    if pl["inside_c"] > HOT_INSIDE:
        bad.append(f"heat: {pl['inside_c']:.0f} °C inside on a {AMBIENT:g} °C day")
    if pl["max_a"] > pl["shunt_fs_a"]:
        bad.append(f"INA226: {pl['max_a']:g} A is past the shunt's {pl['shunt_fs_a']:.0f} A")
    bb = b.bounding_box()
    print(f"  box: {bb[3] - bb[0]:.0f} × {bb[4] - bb[1]:.0f} × {bb[5] - bb[2]:.0f} mm, {grams(b):.0f} g; lid "
          f"{grams(lid()):.0f} g; {len(ENTRIES)} entries", file=sys.stderr)
    print(f"  supply: {pl['load_w']:.1f} W of the {SUPPLIES[SUPPLY][0]}'s {pl['supply_w']:g} W "
          f"({100 * pl['frac']:.0f} %), {pl['i_total']:.2f} A; fuses "
          f"{', '.join(f'{r['fuse']:g}' for r in pl['runs'])} A", file=sys.stderr)
    print(f"  INA226: max {pl['max_a']:g} A, {pl['lsb_ma']:.3f} mA a step, CAL {pl['cal']}; box {pl['heat_w']:.2f} W, "
          f"+{pl['rise']:.1f} K, {pl['inside_c']:.1f} °C inside", file=sys.stderr)
    return bad


# ================================================================= specs, viewer
ASA_DENSITY = v1.ASA_DENSITY
LINKS = {"planner": "box_planner.html", "guide": "power_box_build_guide.html", "viewer": "power_box_viewer.html",
         "system": "../../system/out/system_planner.html"}


def grams(m):
    return m.volume() / 1000 * ASA_DENSITY


def specs():
    pl = box_plan()
    return [
        ("Supply", f"{SUPPLIES[SUPPLY][0]}, {pl['supply_w']:g} W at 12 V, outside the box on its own mains lead"),
        ("Load", f"{pl['load_w']:.0f} W at the defaults, {100 * pl['frac']:.0f} % of the supply · {pl['i_total']:.1f} A"),
        ("Runs", f"Four, each on its own ATM fuse ({', '.join(f'{r['fuse']:g}' for r in pl['runs'])} A) · a blown "
                 "fuse shows in Home Assistant"),
        ("Metering", f"INA226 on a {R_SHUNT * 1000:g} mΩ shunt: current, voltage, power, energy a day"),
        ("Network", "V2's board as the Thread border router: Wi-Fi and Thread, an FPC antenna on the top wall"),
        ("Box", f"{BOX_WI:.0f} × {BOX_HI:.0f} × {BOX_DI:.0f} mm inside, ASA · {len(ENTRIES) - 1} glands and a vent · "
                f"silicone cord · ≈{pl['inside_c']:.0f} °C inside on a {AMBIENT:g} °C day"),
        ("Print", f"≈{grams(box_body()) + grams(lid()):.0f} g ASA · no supports"),
    ]


def write_viewer(parts, path):
    views = {"wall": [[-1500, -2600, 1900], [0, 0, 900]],
             "box": [[-500, -700, 1450], [BOX_AT[0], -40, BOX_AT[1]]],
             "inside": [[-80, -520, 1200], [BOX_AT[0], -30, BOX_AT[1]]],
             "entries": [[-200, -420, 700], [BOX_AT[0], -40, BOX_AT[1] - 70]]}
    model = {"views": views, "specs": specs(), "parts": [],
             "runs": [{"name": n, "p": box_pt(((ENTRY_X[2 * k] + ENTRY_X[2 * k + 1]) / 2, -BOX_HI / 2 - BOX_WALL - 24, ENTRY_Z))}
                      for k, (n, _) in enumerate(RUNS)]}
    printed = {"box": box_body, "lid": lid}
    for p in PARTS:
        key = p["key"]
        g = round(grams(printed[key]())) if key in printed else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "inside")}
                              | {"explode": p["ex"], "grams": g, "mesh": v1.mesh_payload(parts[key])})
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*MODEL_JSON*/null" in tpl
    html = tpl.replace("/*MODEL_JSON*/null", json.dumps(model, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__PLANNER_URL__", LINKS["planner"]).replace("__GUIDE_URL__", LINKS["guide"]) \
        .replace("__SYSTEM_URL__", LINKS["system"])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= previews
COLORS = {"printed_dark": "#3c403b", "rubber": "#c33b2c", "steel": "#9aa0a6", "nylon": "#202020", "cable": "#26282a",
          "cable_mains": "#e8e6e0", "wall": "#cfc8ba", "soil": "#5a4632", "outlet": "#d9d6cc", "outlet_cover": "#bdb9ad",
          "psu": "#8f9398", "conduit": "#6b6f73", "pcb": "#1f5e3a", "pcb_parts": "#2a2a2a", "xiao": "#2f6d9e",
          "pcb_black": "#1a1a1a", "wire_black": "#111111", "wire_red": "#c0392b", "wire_blue": "#2e6fd1",
          "wire_yellow": "#d4b72a", "stripboard": "#b78a4a", "wago": "#d8d8d2", "fuse_holder": "#1d1d1d",
          "fuse_blade": "#e0a02a"}


def render_previews(parts):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    def shot(name, items, cam, size=(1400, 1050), bg="#e9ece4"):
        p = pv.Plotter(window_size=size)
        p.set_background(bg)
        for m, mat in items:
            if m.is_empty():
                continue
            p.add_mesh(to_pv(m), color=COLORS[mat], smooth_shading=True, split_sharp_edges=True, specular=0.25)
        p.camera_position = cam
        p.screenshot(os.path.join(OUT, f"preview_{name}.png"))
        p.close()
        print(f"  wrote out/preview_{name}.png", file=sys.stderr)

    shot("wall", [(parts[p["key"]], p["mat"]) for p in PARTS],
         [(-1300, -2300, 1800), (0, 0, 900), (0, 0, 1)], size=(1200, 1300))
    inside = [(parts[p["key"]], p["mat"]) for p in PARTS if p["key"] not in ("lid", "screws", "gasket")]
    shot("inside", inside, [(-90, -560, 1230), (BOX_AT[0], -30, BOX_AT[1]), (0, 0, 1)])
    near = [(parts[p["key"]], p["mat"]) for p in PARTS if p["key"] not in ("wall", "ground")] + \
           [(wall() ^ box(-500, -1, 700, 400, 20, 1500), "wall")]
    shot("entries", near, [(-260, -520, 760), (BOX_AT[0], -40, BOX_AT[1] - 70), (0, 0, 1)])
    shot("box_print", [(box_body(), "printed_dark")], [(260, -380, 420), (0, 0, 20), (0, 0, 1)], size=(1100, 900))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG
ASA_CONFIG = os.path.join(HERE, "bambu_p2s_asa.config")


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def lid_print():
    return flat(lid().rotate((180, 0, 0)))


def fit_plates():
    """PLA, before the set: a slice of the floor with three gland holes and the vent's, and a corner of the rim with
    the lid's corner, for the glands' locknuts, the inserts and the cord."""
    b = box_body()
    floor = b ^ box(ENTRY_X[-3] - 12, -BOX_HI / 2 - 30, -1, BOX_WI / 2 + 30, -BOX_HI / 2 + 18, RIM_Z + 1)
    corner = b ^ box(BOX_WI / 2 - 50, BOX_HI / 2 - 40, RIM_Z - 16, BOX_WI / 2 + 30, BOX_HI / 2 + 30, RIM_Z + 1)
    lid_c = lid() ^ box(BOX_WI / 2 - 50, BOX_HI / 2 - 40, RIM_Z - 5, BOX_WI / 2 + 30, BOX_HI / 2 + 30, RIM_Z + 10)
    return [("1 Fit check - floor entries, rim corner, lid corner",
             [("Floor entries", flat(floor)), ("Rim corner", flat(corner)), ("Lid corner", flat(lid_c.rotate((180, 0, 0))))])]


def asa_plates():
    return [("1 Power box - box", [("Box", flat(box_body()))]),
            ("2 Power box - lid", [("Lid", lid_print())])]


# ================================================================= planner
def write_planner(path):
    pl = box_plan()
    plan = {"supplies": [[k, *v[:3]] for k, v in SUPPLIES.items()], "supply": SUPPLY, "v_out": V_OUT,
            "runs": RUNS, "awg": CABLE_AWG, "ampacity": AMPACITY, "atm": ATM, "fuse_margin": FUSE_MARGIN,
            "fuse_min": FUSE_MIN, "r_fuse_k": R_FUSE_K, "r_shunt": R_SHUNT, "ina_fs": INA_FS, "r_wiring": R_WIRING,
            "board_w": BOARD_BR_W, "sense_w": SENSE_W, "r_top": R_TOP, "r_bot": R_BOT, "ads_fs": ADS_FS,
            "blown_frac": BLOWN_FRAC, "rth": RTH_BOX, "ambient": AMBIENT, "hot": HOT_INSIDE,
            "check": {"load_w": round(pl["load_w"], 3), "inside_c": round(pl["inside_c"], 3)}}
    tpl = open(os.path.join(HERE, "box_planner_template.html")).read()
    assert "/*PLANNER_JSON*/null" in tpl
    html = tpl.replace("/*PLANNER_JSON*/null", json.dumps(plan, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__VIEWER_URL__", LINKS["viewer"]).replace("__GUIDE_URL__", LINKS["guide"]) \
        .replace("__SYSTEM_URL__", LINKS["system"])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)}", file=sys.stderr)


# ================================================================= BOM
def bom_rows():
    import csv
    return list(csv.DictReader(open(os.path.join(HERE, "bom.csv"), encoding="utf-8")))


SECTIONS = (("power", "Power"), ("box", "The box"), ("inside", "Inside"))


def write_bom():
    rows = bom_rows()

    def c(s):
        return s.replace("|", "\\|")
    md = ["# Power box: bill of materials", "",
          f"Generated by `power_box.py` from `bom.csv` and the model, for one box with an {SUPPLIES[SUPPLY][0]} and four "
          "runs.", "Prices are rough (US dollars, 2026-12-08). The control board's own BOM is in `hardware/board-v2`.", "",
          "## Printed (ASA)", "", "| Part | ASA |", "| --- | ---: |",
          f"| Box | {grams(box_body()):.0f} g |", f"| Lid | {grams(lid()):.0f} g |",
          "", "Weights are for solid parts; the README has the sliced time and weight.", ""]
    for section, title in SECTIONS:
        sub = [r for r in rows if r["per"] == section]
        if not sub:
            continue
        md += [f"## {title}", "", "| Item | Qty | What to get | Where | ≈ each | Notes |",
               "| --- | ---: | --- | --- | ---: | --- |"]
        md += [f"| {c(r['item'])} | {r['qty']} | {c(r['spec'])} | {c(r['where'])} | "
               f"{'$' + r['approx_usd'] if r['approx_usd'] else ''} | {c(r['notes'])} |" for r in sub]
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
    write_viewer(parts, os.path.join(OUT, "power_box_viewer.html"))
    write_planner(os.path.join(OUT, "box_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "power_box_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(asa_plates(), os.path.join(OUT, "power_box_asa_set.3mf"), ASA_CONFIG)
    render_previews(parts)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "power_box_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "power_box_viewer.html"))   # last: it lists the print files and BOM this run wrote
