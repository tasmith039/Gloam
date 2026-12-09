"""
Flashlight - concept model. One printed light, three builds by the emitter in its head:
  white   - a Luminus SST-20, 4000 K and CRI 95, under a 20 mm TIR optic: a torch that shows colours as they are
  uv365   - a Nichia 365 nm UV LED in an aluminium reflector, behind a ZWB2 filter: a black light. Scorpions,
            pet stains, banknotes, minerals, leaks with UV dye. The filter takes out the violet, so it fluoresces
  uv405   - a 405 nm LED in a reflector behind a glass window: a UV resin cure light, with a cure timer
One 18650 in the body, charged by USB-C at the tail. The body twists off the head a quarter turn (a bayonet, sealed
by an O-ring). In the head: a XIAO ESP32-C6, three AMC7135 linear regulators (350 mA each) switched on their ground by
an IRLB8721 for PWM, a side button, and the LED on a 20 mm star on a slug of aluminium round bar, with an NTC in it.

The firmware is the workshop light's, for one cell: one button with no network (press, hold to ramp, double press
for the battery), the heat cap and the low-battery cap from packages/workshop.h, deep sleep while it's off, and Home
Assistant when it's in reach. The cure light adds a timer: a press runs it for "Cure time" and then turns it off.

Printed (PETG; PLA first to check the fits):
  body   - the battery tube: the USB-C module's bay at the tail and its port through the end, the cell, and the
           bayonet's spigot with its O-ring groove and two lugs. Tail down.
  head   - the bayonet's slots, the bay for the stripboard on two ledges, the button's hole, the slug's bore and the
           optic's, flared at the front for the bezel's inserts. Front down.
  bezel  - a ring on three M2 screws that holds the optic, or the window, on an O-ring.
  button - a plunger through the head's wall on an O-ring, onto the switch on the board.
Bought: see bom.csv.

    ../../.venv/bin/python flashlight.py                    # the white build
    ../../.venv/bin/python flashlight.py --emitter uv365    # the black light
    ../../.venv/bin/python flashlight.py --emitter uv405    # the cure light
    ../../.venv/bin/python flashlight.py --quick            # checks only

The printed parts are the same for all three. Each run writes the same viewer (with all three builds), planner and
guide, so the emitter only sets which build the pages open on.

Frames: "torch": Z along the axis, the tail's outside at z = 0, the head toward +Z, the button at +X. "world": Z up; the
light lies on a bench pointing at a wall, its axis along -X.

Run:   ../../.venv/bin/python flashlight.py  ->  out/flashlight_viewer.html, out/torch_planner.html,
       out/flashlight_build_guide.html, out/preview_*.png, out/*.3mf, out/bom.md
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
sys.path[:0] = [V1_DIR]
import spotlight as v1  # noqa: E402  shapes, the viewer payload and the print-file writer
from spotlight import box, revolve  # noqa: E402

SEG = 72


def _arg(name, default):
    if name in sys.argv:
        return type(default)(sys.argv[sys.argv.index(name) + 1])
    return default


# ================================================================= the emitters (the planner's presets)
# Forward voltage as vf0 + r_led * I; wpe is the share of the electrical power that leaves as light (the rest is
# heat); out_t is what the optic and the window pass. Typical, from the makers' sheets and testers' figures, rounded:
# measure yours.
EMITTERS = {
    "white": {"label": "White", "led": "Luminus SST-20, 4000 K, CRI 95", "vf0": 2.75, "r_led": 0.25, "chips": 3,
              "lm_per_w": 96.0, "wpe": 0.30, "half_deg": 15.0, "out_t": 0.88, "optic": "tir",
              "optic_label": "20 mm TIR optic, 30°", "window": None, "colour": "#fff4e0", "uv": False},
    "uv365": {"label": "Black light", "led": "Nichia 365 nm UV, 3535", "vf0": 3.30, "r_led": 0.40, "chips": 2,
              "lm_per_w": 0.0, "wpe": 0.30, "half_deg": 18.0, "out_t": 0.85 * 0.80, "optic": "reflector",
              "optic_label": "20 mm smooth aluminium reflector", "window": "ZWB2 filter, 20 × 2 mm",
              "colour": "#7a3cff", "uv": True},
    "uv405": {"label": "Cure light", "led": "405 nm UV, 3535", "vf0": 3.00, "r_led": 0.30, "chips": 3,
              "lm_per_w": 0.0, "wpe": 0.35, "half_deg": 18.0, "out_t": 0.85 * 0.92, "optic": "reflector",
              "optic_label": "20 mm smooth aluminium reflector", "window": "Glass window, 20 × 2 mm",
              "colour": "#6a4dff", "uv": True},
}
EMITTER = _arg("--emitter", "white")
assert EMITTER in EMITTERS, f"--emitter is one of {', '.join(EMITTERS)}"

CHIP_A = 0.35                # an AMC7135
DROPOUT = 0.12               # the AMC7135's dropout, V
R_PATH = 0.10                # the cell's own resistance, the protection's FETs, the wiring, the MOSFET, ohm
CELL_MAH = 3000.0            # a 3000 mAh 18650 (Samsung 30Q, Molicel P30B, LG HG2 and the like)
OCV = [(3.05, 0), (3.30, 5), (3.50, 12), (3.60, 22), (3.70, 40), (3.80, 58), (3.90, 72), (4.00, 84), (4.10, 95),
       (4.15, 100)]          # a cell's resting voltage against its charge, %: the firmware's battery table
EMPTY_V = 3.05               # the firmware turns it off here (workshop.h's empty_v), before the protection does
SLEEP_UA = 22.0              # asleep: the XIAO 15, the divider 2, the protection 3, the switch's pull-up 2
SELF_DIS = 0.03              # a lithium-ion cell's own self-discharge, a share of its charge a month
RTH = 18.0                   # K/W, the LED's slug and the head to still air
TAU = 240.0                  # s, how quickly it warms
HOT_C, CUT_C, HOT_FLOOR = 50.0, 60.0, 0.3   # workshop.h's heat cap, set for a light held in the hand
LOW_V, LOW_CAP = 3.30, 0.3
AMBIENT = 22.0
DIST_M = 1.0                 # the planner's spot, m
CURE_MM = 50.0               # the cure light's distance to the resin, mm
CURE_DOSE = 1000.0           # mJ/cm2 to cure a spot of standard resin through: a few seconds to a minute
EYE_LIMIT = 1.0              # mW/cm2: UV-A on the eye for more than about 1000 s (ICNIRP's guideline)
V_NOM = 3.7


def ocv_soc(v):
    if v <= OCV[0][0]:
        return 0.0
    for (v0, s0), (v1_, s1) in zip(OCV, OCV[1:]):
        if v < v1_:
            return s0 + (v - v0) / (v1_ - v0) * (s1 - s0)
    return 100.0


def steady_cap(p_heat, ambient):
    """The brightness the heat cap settles at with p_heat W at full: where the head's steady temperature and the cap
    agree (workshop.h's cap between hot_c and cut_c, linear)."""
    if ambient + p_heat * RTH <= HOT_C:
        return 1.0
    k = (1 - HOT_FLOOR) / (CUT_C - HOT_C)
    b = (1 + k * (HOT_C - ambient)) / (1 + k * p_heat * RTH)
    return max(HOT_FLOOR, min(1.0, b))


def torch_plan(emitter=None, chips=None, cell_mah=CELL_MAH, ambient=AMBIENT, dist_m=DIST_M, cure_mm=CURE_MM,
               dose=CURE_DOSE):
    """Regulation, run time, heat, the light at a distance, and for UV the dose and the eye's distance."""
    e = EMITTERS[emitter or EMITTER]
    n = e["chips"] if chips is None else chips
    i = n * CHIP_A
    vf = e["vf0"] + e["r_led"] * i
    v_need = vf + DROPOUT + i * R_PATH                  # the cell's resting voltage it stays in regulation down to
    soc_reg = ocv_soc(v_need)
    p_led = vf * i
    p_out = e["wpe"] * p_led                            # W of light (radiant)
    p_drv = max(0.0, V_NOM - vf - i * R_PATH) * i     # the regulators' share, at a half-charged cell
    p_heat = p_led - p_out + p_drv
    reg_h = cell_mah * max(0.0, 100.0 - soc_reg) / 100.0 / (i * 1000)
    total_h = cell_mah * (100.0 - ocv_soc(EMPTY_V + i * R_PATH)) / 100.0 / (i * 1000)
    steady = ambient + p_heat * RTH
    if steady > HOT_C:
        t_hot = -TAU * math.log(1 - (HOT_C - ambient) / (p_heat * RTH))
    else:
        t_hot = None
    cap = steady_cap(p_heat, ambient)
    half = math.radians(e["half_deg"])
    omega = 2 * math.pi * (1 - math.cos(half))          # the beam's solid angle, sr: as if even across it
    out = {"emitter": emitter or EMITTER, "chips": n, "i": i, "vf": vf, "v_need": v_need, "soc_reg": soc_reg,
           "p_led": p_led, "p_out": p_out, "p_drv": p_drv, "p_heat": p_heat, "reg_h": reg_h, "total_h": total_h,
           "steady_c": steady, "t_hot": t_hot, "cap": cap, "omega": omega, "sleep_days": cell_mah * 0.85 / (SLEEP_UA / 1000 * 24 + cell_mah * SELF_DIS / 30)}
    if e["uv"]:
        w = p_out * e["out_t"]                          # W out of the front
        i_rad = w / omega                               # W/sr
        mw_cm2 = lambda d: i_rad / (d * d) * 0.1  # noqa: E731  W/m2 -> mW/cm2
        out.update({"w_out": w, "i_rad": i_rad, "e_dist": mw_cm2(dist_m), "e_cure": mw_cm2(cure_mm / 1000),
                    "cure_s": dose / mw_cm2(cure_mm / 1000), "eye_m": math.sqrt(i_rad / (EYE_LIMIT * 10)),
                    "cure_s_held": dose / (mw_cm2(cure_mm / 1000) * cap), "lm": 0.0, "cd": 0.0, "lux": 0.0,
                    "throw_m": 0.0})
    else:
        lm = e["lm_per_w"] * p_led * e["out_t"]
        cd = lm / omega
        out.update({"lm": lm, "cd": cd, "lux": cd / (dist_m * dist_m), "throw_m": 2 * math.sqrt(cd),
                    "w_out": 0.0, "i_rad": 0.0, "e_dist": 0.0, "e_cure": 0.0, "cure_s": 0.0, "eye_m": 0.0,
                    "cure_s_held": 0.0})
    return out


# ================================================================= the light (torch frame)
R_OUT = 14.0                 # the body: 28 mm across
WALL = 2.0
R_BORE = R_OUT - WALL        # 12
TAIL_T = 3.0
MODULE = (28.0, 17.0, 1.6)   # the TP4056 USB-C module with its protection: long (Z), wide (Y), board
MODULE_X = -3.6              # its board's underside; the USB-C receptacle sits on top
MODULE_Z0 = TAIL_T + 1.0
USB = (9.0, 3.3)             # the receptacle: wide (Y), tall (X)
USB_SLOT = (USB[0] + 0.8, USB[1] + 0.8)
CELL_D, CELL_L = 18.6, 65.5  # an 18650 with welded tabs
CELL_Z0 = 36.0
SPIG_L = 14.0
BODY_L = CELL_Z0 + CELL_L + 3.5 + SPIG_L                    # 119
SHOULDER_Z = BODY_L - SPIG_L                                 # 105: the joint's faces
SPIG_R, SPIG_RI = 11.5, 7.0
ORING_Z, ORING_W, ORING_D = SHOULDER_Z + 3.0, 2.0, 1.1       # a 21 x 1.5 mm O-ring on the spigot
LUG_Z0, LUG_Z1, LUG_R, LUG_DEG = SHOULDER_Z + 8.0, SHOULDER_Z + 11.0, 12.6, 30.0
LUG_A = (0.0, 180.0)         # the lugs, at their locked angle
TURN = 90.0                  # a quarter turn: the lugs go in at LUG_A + TURN
CLEAR = 0.25

R_HEAD = 15.0                # the head: 30 mm across, 34 at the front
R_FRONT = 17.0
HEAD_BORE = SPIG_R + CLEAR
BAY_Z0, BAY_Z1 = BODY_L, BODY_L + 42.0                       # 119..161
SLUG_D, SLUG_L = 25.0, 15.0  # 25 mm aluminium round bar, a slice
SLUG_Z0 = BAY_Z1 + 0.0
STAR_D, STAR_T = 20.0, 1.6
OPTIC_R = 10.25
FRONT_Z = SLUG_Z0 + SLUG_L + 15.5                            # the head's front face
FLARE_Z = (SLUG_Z0 - 6.0, SLUG_Z0 + 4.0)
INS = (1.6, 5.0, 14.0)       # M2 heat-set inserts in the front: hole radius, depth, at this radius
INS_A = (90.0, 210.0, 330.0)
BEZEL_T = 4.0
BEZEL_AP = 8.6
BOARD = (38.0, 20.0, 1.6)    # the stripboard: long (Z), wide (Y), thick
BOARD_X = -3.4               # its top face
BOARD_Z0 = BAY_Z0 + 1.5
SW_Z = BOARD_Z0 + 31.0       # the switch's centre
SW = (6.2, 6.2, 5.0)         # a sealed 6 x 6 mm tact switch, its top above the board
BTN_HOLE_R = 2.6             # the button's stem through the wall
NTC_R = 1.2


def cyl(r, z0, z1, x=0.0, y=0.0, seg=SEG, r1=None):
    return Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, circular_segments=seg).translate((x, y, z0))


def union(ms):
    ms = [m for m in ms if m is not None and not m.is_empty()]
    return Manifold.batch_boolean(ms, OpType.Add) if len(ms) > 1 else (ms[0] if ms else Manifold())


def ring(ro, ri, z0, z1, seg=SEG):
    return cyl(ro, z0, z1, seg=seg) - cyl(ri, z0 - 1, z1 + 1, seg=seg)


def arc_block(r0, r1, a_mid, a_width, z0, z1):
    """A block of a ring between two radii, a_width degrees about a_mid."""
    a = np.radians(np.linspace(a_mid - a_width / 2, a_mid + a_width / 2, 16))
    pts = [(r0 * math.cos(t), r0 * math.sin(t)) for t in a] + [(r1 * math.cos(t), r1 * math.sin(t)) for t in a[::-1]]
    return CrossSection([pts]).extrude(z1 - z0).translate((0, 0, z0))


def rounded_slot(w, h, r):
    return CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, JoinType.Round, 2.0, 24)


# ----------------------------------------------------------------- printed
def lugs(angle=0.0):
    return union([arc_block(SPIG_R - 0.5, LUG_R, a + angle, LUG_DEG, LUG_Z0, LUG_Z1) for a in LUG_A])


def body():
    """Tail down. The tail is closed but for the USB-C port; the spigot's lugs have a chamfer under them."""
    shell = revolve([(0, 0), (R_OUT - 1.0, 0), (R_OUT, 1.0), (R_OUT, SHOULDER_Z), (SPIG_R, SHOULDER_Z),
                     (SPIG_R, BODY_L - 0.8), (SPIG_R - 0.8, BODY_L), (0, BODY_L)], SEG)
    bore = cyl(R_BORE, TAIL_T, SHOULDER_Z - 1.0) + cyl(R_BORE, SHOULDER_Z - 1.0, SHOULDER_Z + 0.01, r1=SPIG_RI) \
        + cyl(SPIG_RI, SHOULDER_Z, BODY_L + 1)
    groove = ring(SPIG_R + 1, SPIG_R - ORING_D, ORING_Z, ORING_Z + ORING_W)
    port = rounded_slot(USB_SLOT[1], USB_SLOT[0], 1.2).extrude(TAIL_T + 2).translate((MODULE_X + MODULE[2] + USB[1] / 2, 0, -1))
    lug = union([Manifold.batch_hull([arc_block(SPIG_R - 0.5, LUG_R, a, LUG_DEG, LUG_Z0, LUG_Z1),
                                      arc_block(SPIG_R - 0.5, SPIG_R, a, LUG_DEG, LUG_Z0 - (LUG_R - SPIG_R), LUG_Z1)])
                 for a in LUG_A])
    grip = union([arc_block(R_OUT - 0.6, R_OUT + 0.01, a, 8.0, 12.0, 30.0) for a in range(0, 360, 30)])
    return (shell + lug) - union([bore, groove, port, grip])


def head():
    """Front down. The bayonet's slots are on the inside at the rear: in axially at LUG_A + TURN, then a quarter
    turn round to LUG_A, where a ramp holds them."""
    shell = revolve([(HEAD_BORE, SHOULDER_Z), (R_HEAD - 0.8, SHOULDER_Z), (R_HEAD, SHOULDER_Z + 0.8),
                     (R_HEAD, FLARE_Z[0]), (R_FRONT, FLARE_Z[1]), (R_FRONT, FRONT_Z), (OPTIC_R, FRONT_Z),
                     (OPTIC_R, SLUG_Z0 + SLUG_L), (SLUG_D / 2, SLUG_Z0 + SLUG_L), (SLUG_D / 2, SLUG_Z0),
                     (R_BORE - 1.5, SLUG_Z0), (R_BORE - 1.5, SLUG_Z0 - 2.0), (R_BORE, SLUG_Z0 - 2.0),
                     (R_BORE, BAY_Z0), (HEAD_BORE, BAY_Z0)], SEG)
    cuts = []
    for a in LUG_A:
        cuts.append(arc_block(SPIG_R - 1, LUG_R + CLEAR, a + TURN, LUG_DEG + 4, SHOULDER_Z - 1, LUG_Z1 + CLEAR))
        cuts.append(arc_block(SPIG_R - 1, LUG_R + CLEAR, a + TURN / 2, TURN + LUG_DEG + 4, LUG_Z0 - CLEAR, LUG_Z1 + CLEAR))
    # the button's hole
    cuts.append(cyl(BTN_HOLE_R, 0, 30, 0, 0, 32).rotate((0, 90, 0)).translate((0, 0, SW_Z)))
    # the inserts in the front
    for a in INS_A:
        t = math.radians(a)
        cuts.append(cyl(INS[0], FRONT_Z - INS[1], FRONT_Z + 1, INS[2] * math.cos(t), INS[2] * math.sin(t), 24))
    # the LED's wires and the NTC's, through the lip behind the slug: a slot
    shell = shell - union(cuts)
    ledges = union([box(-R_BORE, s * 9.5 - 1.0, BAY_Z0, BOARD_X - BOARD[2], s * 9.5 + 1.0, BAY_Z1 - 2.0)
                    for s in (-1, 1)]) ^ cyl(R_BORE + 0.5, BAY_Z0, BAY_Z1)     # the board's edges rest on them
    return shell + ledges


def bezel():
    z0 = FRONT_Z
    m = ring(R_FRONT, BEZEL_AP, z0, z0 + BEZEL_T)
    m = m - revolve([(BEZEL_AP - 0.01, z0 + BEZEL_T - 1.2), (BEZEL_AP + 1.2, z0 + BEZEL_T + 0.01), (BEZEL_AP - 0.01, z0 + BEZEL_T + 0.01)], SEG)
    m = m - ring(10.4, 8.9, z0 - 0.01, z0 + 0.6)              # the O-ring's seat
    for a in INS_A:
        t = math.radians(a)
        x, y = INS[2] * math.cos(t), INS[2] * math.sin(t)
        m = m - cyl(1.15, z0 - 1, z0 + BEZEL_T + 1, x, y, 20) - cyl(2.1, z0 + BEZEL_T - 1.6, z0 + BEZEL_T + 1, x, y, 20)
    return m


BTN_X = (R_BORE - 2.0, R_HEAD + 2.6)       # the plunger's inner flange to its cap's top


def button():
    """A plunger: a cap outside, a stem through the hole with an O-ring groove, a flange inside that keeps it in."""
    cap = cyl(4.0, R_HEAD + 0.6, BTN_X[1], 0, 0, 32)
    stem = cyl(BTN_HOLE_R - CLEAR, BTN_X[0], R_HEAD + 0.7, 0, 0, 32)
    flange = cyl(BTN_HOLE_R + 1.2, BTN_X[0] - 0.8, BTN_X[0] + 0.6, 0, 0, 32)
    nub = cyl(1.2, SW[2] + BOARD_X + 0.2, BTN_X[0] - 0.8, 0, 0, 16)
    groove = ring(BTN_HOLE_R + 1, BTN_HOLE_R - 0.9, R_BORE + 0.9, R_BORE + 2.0)
    m = union([cap, stem, flange, nub]) - groove
    return m.rotate((0, 90, 0)).translate((0, 0, SW_Z))


# ----------------------------------------------------------------- bought
def cell():
    c = cyl(CELL_D / 2, CELL_Z0, CELL_Z0 + CELL_L)
    return c, cyl(3.0, CELL_Z0 + CELL_L, CELL_Z0 + CELL_L + 0.8)


def module():
    x0 = MODULE_X
    z0 = MODULE_Z0
    pcb = box(x0, -MODULE[1] / 2, z0, x0 + MODULE[2], MODULE[1] / 2, z0 + MODULE[0])
    usb = rounded_slot(USB[1], USB[0], 1.1).extrude(7.3).translate((x0 + MODULE[2] + USB[1] / 2, 0, TAIL_T + 0.2))
    chips = union([box(x0 + MODULE[2], -6, z0 + 12, x0 + MODULE[2] + 1.6, 1, z0 + 17),
                   box(x0 + MODULE[2], 3, z0 + 19, x0 + MODULE[2] + 1.2, 7, z0 + 24),
                   box(x0 + MODULE[2], -7, z0 + 20, x0 + MODULE[2] + 1.0, -3, z0 + 25)])
    return pcb, usb + chips


def board():
    x1 = BOARD_X
    z0 = BOARD_Z0
    pcb = box(x1 - BOARD[2], -BOARD[1] / 2, z0, x1, BOARD[1] / 2, z0 + BOARD[0])
    return pcb


def board_parts():
    """On top: the XIAO (its USB-C to the rear, reachable with the body off) and the switch. Under: the MOSFET lying
    flat, and the three AMC7135s on their adapters."""
    x1 = BOARD_X
    z0 = BOARD_Z0
    xiao = box(x1 + 2.5, -8.9, z0 + 1.0, x1 + 3.7, 8.9, z0 + 22.0) + box(x1 + 3.7, -6.5, z0 + 6.0, x1 + 6.2, 6.5, z0 + 17.0)
    hdr = union([box(x1, s * 7.6 - 1.3, z0 + 1.5, x1 + 2.5, s * 7.6 + 1.3, z0 + 21.0) for s in (-1, 1)])
    usb = box(x1 + 3.7, -4.5, z0 + 0.0, x1 + 6.9, 4.5, z0 + 7.0)
    sw = box(x1, -SW[1] / 2, SW_Z - SW[0] / 2, x1 + 3.5, SW[1] / 2, SW_Z + SW[0] / 2) + \
        Manifold.cylinder(SW[2] - 3.5, 1.7, circular_segments=16).rotate((0, 90, 0)).translate((x1 + 3.5, 0, SW_Z))
    fet = box(x1 - BOARD[2] - 4.5, -5.0, z0 + 4.0, x1 - BOARD[2], 5.0, z0 + 19.0) + \
        box(x1 - BOARD[2] - 1.3, -5.0, z0 + 19.0, x1 - BOARD[2], 5.0, z0 + 25.0)
    amcs = union([box(x1 - BOARD[2] - 2.6, -4.2 + 4.2 * k - 1.9, z0 + 27.0, x1 - BOARD[2], -4.2 + 4.2 * k + 1.9, z0 + 36.0)
                  for k in range(3)])
    return union([xiao, hdr, usb]), union([sw, fet, amcs])


def slug():
    m = cyl(SLUG_D / 2, SLUG_Z0, SLUG_Z0 + SLUG_L)
    holes = [cyl(1.0, SLUG_Z0 - 1, SLUG_Z0 + SLUG_L + 1, x, 0, 16) for x in (-6.5, 6.5)]
    ntc = cyl(NTC_R, SLUG_Z0 - 1, SLUG_Z0 + SLUG_L - 3, 0, 7.5, 16)
    return m - union(holes + [ntc])


def star():
    z0 = SLUG_Z0 + SLUG_L
    pcb = cyl(STAR_D / 2, z0, z0 + STAR_T)
    led = box(-1.75, -1.75, z0 + STAR_T, 1.75, 1.75, z0 + STAR_T + 0.8) + \
        Manifold.sphere(1.3, 16).scale((1, 1, 0.6)).translate((0, 0, z0 + STAR_T + 0.8))
    return pcb, led


def optic(kind):
    z0 = SLUG_Z0 + SLUG_L + STAR_T
    if kind == "tir":
        body_ = revolve([(1.6, z0 + 0.4), (2.4, z0 + 0.2), (9.2, FRONT_Z - 2.0), (OPTIC_R - 0.15, FRONT_Z - 2.0),
                         (OPTIC_R - 0.15, FRONT_Z), (0, FRONT_Z - 0.4), (0, z0 + 3.0), (1.6, z0 + 3.0)], SEG)
        return body_
    top = FRONT_Z - 2.0
    shell = revolve([(2.6, z0 + 0.2), (OPTIC_R - 0.15, top - 0.5), (OPTIC_R - 0.15, top), (OPTIC_R - 0.9, top),
                     (2.0, z0 + 1.2), (2.0, z0 + 0.2)], SEG)
    return shell


def window():
    return cyl(OPTIC_R - 0.15, FRONT_Z - 2.0, FRONT_Z, seg=SEG)


def orings():
    joint = ring(SPIG_R - ORING_D + 1.5, SPIG_R - ORING_D, ORING_Z + 0.25, ORING_Z + 1.75)
    front = ring(10.2, 9.2, FRONT_Z - 0.4, FRONT_Z + 0.6)
    return joint + front


def screws():
    out = []
    for a in INS_A:
        t = math.radians(a)
        x, y = INS[2] * math.cos(t), INS[2] * math.sin(t)
        out.append(cyl(1.9, FRONT_Z + BEZEL_T - 1.4, FRONT_Z + BEZEL_T, x, y, 20) + cyl(0.95, FRONT_Z - 4.5, FRONT_Z + BEZEL_T, x, y, 12))
        out.append(cyl(1.6, FRONT_Z - 4.2, FRONT_Z, x, y, 16) - cyl(0.95, FRONT_Z - 5, FRONT_Z + 1, x, y, 12))
    return union(out)


def wires():
    """The cell to the module, the module's out along the cell to the JST at the joint, the head's lead to the board,
    and the LED's pair through the slug."""
    def path(pts, r):
        return union([Manifold.batch_hull([Manifold.sphere(r, 8).translate(a), Manifold.sphere(r, 8).translate(b)])
                      for a, b in zip(pts, pts[1:])])
    red, black = [], []
    zc1 = CELL_Z0 + CELL_L
    red.append(path([(MODULE_X + 2.5, 6, MODULE_Z0 + MODULE[0] - 2), (4, 10.6, CELL_Z0 - 1), (2, 10.7, zc1), (0, 3, zc1 + 1.2)], 0.5))
    black.append(path([(MODULE_X + 2.5, -6, MODULE_Z0 + MODULE[0] - 2), (-3, -6, CELL_Z0 - 0.3)], 0.5))
    red.append(path([(MODULE_X + 2.5, 3, MODULE_Z0 + MODULE[0] - 1), (-6, 10.0, CELL_Z0), (-6, 10.6, zc1),
                     (-1, 4, SHOULDER_Z + 3), (-1, 1.5, BODY_L + 3)], 0.45))
    black.append(path([(MODULE_X + 2.5, -3, MODULE_Z0 + MODULE[0] - 1), (-6, -10.0, CELL_Z0), (-6, -10.6, zc1),
                       (1, -4, SHOULDER_Z + 3), (1, -1.5, BODY_L + 3)], 0.45))
    red.append(path([(-1, 1.5, BODY_L + 3), (BOARD_X + 1, 6, BOARD_Z0 + 2)], 0.45))
    black.append(path([(1, -1.5, BODY_L + 3), (BOARD_X + 1, -6, BOARD_Z0 + 2)], 0.45))
    red.append(path([(BOARD_X - 3, 4, BOARD_Z0 + BOARD[0] - 2), (-6.5, 3, SLUG_Z0 - 1), (-6.5, 0, SLUG_Z0 + SLUG_L + STAR_T + 0.4)], 0.4))
    black.append(path([(BOARD_X - 3, -4, BOARD_Z0 + BOARD[0] - 2), (6.5, -3, SLUG_Z0 - 1), (6.5, 0, SLUG_Z0 + SLUG_L + STAR_T + 0.4)], 0.4))
    jst = box(-3, -3.0, BODY_L + 0.5, 3, 3.0, BODY_L + 6.5)
    return union(red), union(black), jst


# ================================================================= world
def to_world(m):
    """The light on the bench, its axis along -X, the button up."""
    return m.rotate((0, -90, 0)).translate((BENCH[0], 0, BENCH[1]))


BENCH = (220.0, 830.0)       # the light's tail, x, and its axis's height
WALL_X = -1500.0


def bench():
    return box(-200, -300, 760, 420, 300, 790) + union([box(x, y, 0, x + 40, y + 40, 760) for x in (-180, 360)
                                                        for y in (-280, 240)])


def wall():
    return box(WALL_X - 120, -1500, 0, WALL_X, 1500, 2400)


def floor():
    return box(WALL_X - 120, -1500, -20, 900, 1500, 0)


def stand():
    """A printed cradle on the bench, so it doesn't roll."""
    z_axis = BENCH[1] - 790
    m = box(-10, -16, 0, 10, 16, z_axis) - cyl(R_OUT + 0.3, -30, 30, 0, 0, SEG).rotate((0, 90, 0)).translate((0, 0, z_axis))
    return m.translate((BENCH[0] - 60, 0, 790))


# ================================================================= parts
def part(key, label, fn, mat, ex, kind, note, group=None, glow=0.0, variant=None):
    return v1.part(key, label, fn, "world", mat, ex, kind, note, variant, group, glow)


def W(fn):
    return lambda: to_world(fn())


def build_parts():
    E = EMITTERS
    ex_body = (70, 0, 0)            # world: the body (and its insides) slide back from the head
    ex_front = (-60, 0, 0)
    out = [
        part("wall", "Wall", wall, "wall", (0, 0, 0), "context", "A wall, for the beam."),
        part("floor", "Floor", floor, "floor", (0, 0, 0), "context", "The floor."),
        part("bench", "Bench", bench, "wood", (0, 0, 0), "context", "A bench."),
        part("stand", "Cradle", stand, "printed_grey", (0, 0, 0), "context", "Something to stop it rolling."),
        part("body", "Body", W(body), "printed_body", ex_body, "printed",
             "The battery tube: the USB-C module at the tail, its port through the end; the cell; the spigot with its "
             "O-ring and two lugs. Tail down on the bed.", "body"),
        part("head", "Head", W(head), "printed_head", (0, 0, 0), "printed",
             "The bayonet's slots, the board's bay, the button's hole, the slug's bore and the optic's. Front down.",
             "head"),
        part("bezel", "Bezel", W(bezel), "printed_head", ex_front, "printed",
             "A ring on three M2 screws into inserts; it holds the optic or the window on an O-ring.", "bezel"),
        part("button", "Button", W(button), "printed_accent", (0, 0, 45), "printed",
             "A plunger through the head on an O-ring, onto the switch on the board.", "button"),
        part("cell", "18650 cell", lambda: to_world(cell()[0]), "cell", ex_body, "bought",
             f"A {CELL_MAH:.0f} mAh 18650 with welded tabs, soldered to the module: unprotected, as the module "
             "protects it.", "power"),
        part("cell_top", "18650 cell", lambda: to_world(cell()[1]), "steel", ex_body, "bought", None, "power"),
        part("module", "USB-C charger", lambda: to_world(module()[0]), "pcb_blue", ex_body, "bought",
             "A TP4056 USB-C charger with protection (DW01 and FS8205A): it charges the cell at 1 A and cuts it off "
             "over-discharged or shorted.", "power"),
        part("module_parts", "USB-C charger", lambda: to_world(module()[1]), "metal_dark", ex_body, "bought", None,
             "power"),
        part("board", "Stripboard", W(board), "stripboard", (0, 0, 0), "bought",
             "The XIAO and the switch on top; the IRLB8721 and the three AMC7135s under. It slides in on the head's "
             "ledges.", "board"),
        part("xiao", "XIAO ESP32-C6", lambda: to_world(board_parts()[0]), "xiao", (0, 0, 0), "bought",
             "Its USB-C faces the joint: twist the body off to flash it.", "board"),
        part("board_parts", "Driver", lambda: to_world(board_parts()[1]), "pcb_parts", (0, 0, 0), "bought",
             f"Three AMC7135s ({CHIP_A * 1000:.0f} mA each) for the LED's current, switched on their ground by an "
             "IRLB8721 for PWM; the side switch.", "board"),
        part("slug", "Aluminium slug", W(slug), "aluminium", ex_front, "bought",
             f"A {SLUG_L:.0f} mm slice of {SLUG_D:.0f} mm aluminium round bar, pressed into the head: the LED's heat "
             "sink, with the NTC in it.", "front"),
        part("star", "LED star", lambda: to_world(star()[0]), "star", ex_front, "bought",
             "The emitter on a 20 mm star, on thermal paste.", "front"),
    ]
    for k, e in E.items():
        out.append(part(f"led_{k}", e["label"] + " LED", lambda: to_world(star()[1]), f"led_{k}", ex_front, "bought",
                        e["led"] + ".", "front", 1.0, k))
        out.append(part(f"optic_{k}", e["optic_label"], (lambda kk=e["optic"]: to_world(optic(kk))),
                        "optic_clear" if e["optic"] == "tir" else "aluminium", ex_front, "bought",
                        e["optic_label"] + ".", "front", 0.3 if e["optic"] == "tir" else 0.0, k))
        if e["window"]:
            out.append(part(f"window_{k}", e["window"], W(window), "filter" if k == "uv365" else "glass", ex_front,
                            "bought", e["window"] + (": it passes the UV and stops the violet, so things fluoresce "
                                                     "in the dark." if k == "uv365" else ": it seals the front."),
                            "front", 0.0, k))
    out += [
        part("orings", "O-rings", W(orings), "rubber", (0, 0, 0), "bought",
             "21 × 1.5 mm on the spigot (the joint), 20 × 1 mm under the bezel, 3 × 1 mm on the button.", "seals"),
        part("screws", "M2 screws + inserts", W(screws), "steel", ex_front, "bought", "Three M2 × 8 into heat-set inserts.",
             "bezel"),
        part("wire_red", "Wiring", lambda: to_world(wires()[0]), "wire_red", (0, 0, 0), "bought",
             "26 AWG silicone wire; a 2-pin JST-PH across the joint.", "wiring"),
        part("wire_black", "Wiring", lambda: to_world(wires()[1]), "wire_black", (0, 0, 0), "bought", None, "wiring"),
        part("jst", "JST-PH", lambda: to_world(wires()[2]), "plug", (0, 0, 0), "bought", None, "wiring"),
    ]
    return out


PARTS = build_parts()


def build():
    return {p["key"]: p["fn"]() for p in PARTS}


# ================================================================= checks
def vol(m):
    return 0.0 if m.is_empty() else m.volume()


def checks():
    bad = []
    b, h = body(), head()
    for name, m in (("body", b), ("head", h), ("bezel", bezel()), ("button", button())):
        if m.status().name != "NoError" or m.is_empty():
            bad.append(f"{name}: not a solid ({m.status().name})")
    v = vol(b ^ h)
    if v > 0.5:
        bad.append(f"joint: the body and the head overlap locked ({v:.1f} mm³)")
    # the lugs go in at the entry angle, and turn through the slot
    for k in range(0, 10):
        a = TURN * k / 9
        lg = lugs(a)
        v = vol(lg ^ h)
        if v > 0.5:
            bad.append(f"bayonet: a lug hits the head {a:.0f}° into the turn ({v:.1f} mm³)")
            break
    inside_b = {"cell": cell()[0] + cell()[1], "module": module()[0] + module()[1]}
    for k, m in inside_b.items():
        v = vol(m ^ b)
        if v > 0.5:
            bad.append(f"{k}: runs into the body ({v:.1f} mm³)")
    if vol(inside_b["cell"] ^ inside_b["module"]) > 0.5:
        bad.append("cell: runs into the module")
    xiao, under = board_parts()
    inside_h = {"board": board(), "xiao": xiao, "driver": under, "slug": slug(), "star": star()[0] + star()[1],
                "button": button(), "optic": optic("tir"), "reflector": optic("reflector") + window()}
    for k, m in inside_h.items():
        v = vol(m ^ h)
        if v > 0.5:
            bad.append(f"{k}: runs into the head ({v:.1f} mm³)")
    if vol(button() ^ under) > 0.5:
        bad.append("button: runs into the switch")
    # the USB-C port lines up with the module's receptacle
    usb_hole = b ^ cyl(R_OUT - 1, -1, TAIL_T + 1)
    if vol(module()[1] ^ usb_hole) > 0.5:
        bad.append("usb: the module's receptacle doesn't line up with the port")
    for name, m in (("body", body_print()), ("head", head_print())):
        bb = m.bounding_box()
        if bb[5] - bb[2] > 250:
            bad.append(f"{name}: too tall for the P2S")
    pl = torch_plan()
    e = EMITTERS[EMITTER]
    print(f"  light: {FRONT_Z + BEZEL_T:.0f} mm long, {2 * R_FRONT:.0f} mm across the head; "
          f"body {grams(b):.0f} g, head {grams(h):.0f} g, bezel {grams(bezel()):.0f} g PETG", file=sys.stderr)
    out = f"{pl['lm']:.0f} lm, {pl['cd']:.0f} cd" if not e["uv"] else \
        f"{pl['w_out'] * 1000:.0f} mW out, {pl['e_dist']:.2f} mW/cm² at {DIST_M:g} m, eye-safe past {pl['eye_m']:.1f} m"
    hot = f"{pl['t_hot'] / 60:.1f} min" if pl["t_hot"] else "never"
    print(f"  {e['label']}: {pl['i']:.2f} A, {pl['vf']:.2f} V, {out}; in regulation to {pl['v_need']:.2f} V "
          f"({pl['reg_h']:.2f} h of {pl['total_h']:.2f} h); {pl['p_heat']:.2f} W heat, hot in "
          f"{hot}, "
          f"settles at {100 * pl['cap']:.0f} %", file=sys.stderr)
    if e["uv"]:
        print(f"  cure: {pl['e_cure']:.1f} mW/cm² at {CURE_MM:g} mm, {CURE_DOSE:g} mJ/cm² in {pl['cure_s']:.0f} s",
              file=sys.stderr)
    return bad


# ================================================================= specs, viewer
PETG_DENSITY = 1.27
LINKS = {"planner": "torch_planner.html", "guide": "flashlight_build_guide.html", "viewer": "flashlight_viewer.html"}


def grams(m):
    return m.volume() / 1000 * PETG_DENSITY


def specs(k):
    e = EMITTERS[k]
    pl = torch_plan(k)
    head_txt = f"{e['led']} · {e['optic_label']}" + (f" · {e['window']}" if e["window"] else "")
    if e["uv"]:
        light = f"≈{pl['w_out'] * 1000:.0f} mW of UV · {pl['e_dist']:.2f} mW/cm² at {DIST_M:g} m"
        extra = ("Cure", f"{CURE_DOSE:g} mJ/cm² at {CURE_MM:g} mm in ≈{pl['cure_s']:.0f} s · a cure timer") \
            if k == "uv405" else ("Eyes", f"Don't look into it: under {EYE_LIMIT:g} mW/cm² past {pl['eye_m']:.1f} m")
    else:
        light = f"≈{pl['lm']:.0f} lm · {pl['cd']:.0f} cd · {pl['throw_m']:.0f} m throw"
        extra = ("Colour", "4000 K, CRI 95: colours as they are")
    rows = [("Light", light), ("Head", head_txt),
            ("Driver", f"{pl['chips']} × AMC7135, {pl['i']:.2f} A · PWM from the XIAO · in regulation for "
                       f"{pl['reg_h'] * 60:.0f} min of {pl['total_h'] * 60:.0f}"),
            ("Heat", f"{pl['p_heat']:.1f} W at full · " + (f"steps down after {pl['t_hot'] / 60:.0f} min and settles at "
                                                         f"{100 * pl['cap']:.0f} %" if pl["t_hot"] else "never hot")),
            extra,
            ("Power", f"One 18650, USB-C at the tail · asleep for ≈{pl['sleep_days'] / 30:.0f} months"),
            ("Print", f"≈{grams(body()) + grams(head()) + grams(bezel()) + grams(button()):.0f} g PETG · no supports · "
                      f"{FRONT_Z + BEZEL_T:.0f} mm long")]
    return rows


def write_viewer(parts, path):
    beams = {}
    for k, e in EMITTERS.items():
        pl = torch_plan(k)
        beams[k] = {"label": e["label"], "colour": e["colour"], "half_deg": e["half_deg"], "uv": e["uv"],
                    "power": pl["lm"] if not e["uv"] else pl["w_out"] * 300, "specs": specs(k)}
    o = to_world(Manifold.sphere(0.1, 4).translate((0, 0, FRONT_Z + BEZEL_T))).bounding_box()
    model = {"emitter": EMITTER, "emitters": beams, "front": [(o[0] + o[3]) / 2, (o[1] + o[4]) / 2, (o[2] + o[5]) / 2],
             "wall_x": WALL_X, "parts": [],
             "views": {"bench": [[-250, -2700, 1450], [-600, 0, 850]], "light": [[200, -300, 980], [100, 0, 830]],
                       "head": [[-60, -150, 900], [10, 0, 830]], "beam": [[200, -1600, 1500], [-900, 0, 900]]},
             "axis": [0, 0, BENCH[1]]}
    printed = {"body": body, "head": head, "bezel": bezel, "button": button}
    for p in PARTS:
        key = p["key"]
        g = round(grams(printed[key]())) if key in printed else None
        model["parts"].append({k: p[k] for k in ("key", "label", "mat", "kind", "note", "group", "glow", "variant")}
                              | {"explode": p["ex"], "grams": g, "mesh": v1.mesh_payload(parts[key])})
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*MODEL_JSON*/null" in tpl
    html = tpl.replace("/*MODEL_JSON*/null", json.dumps(model, separators=(",", ":"), ensure_ascii=False))
    html = html.replace("__PLANNER_URL__", LINKS["planner"]).replace("__GUIDE_URL__", LINKS["guide"])
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= previews
COLORS = {"wall": "#d9d4c8", "floor": "#8b7d6b", "wood": "#a4825a", "printed_grey": "#9a9d9f",
          "printed_body": "#2f3640", "printed_head": "#3d4652", "printed_accent": "#e07a2e", "cell": "#3b7dd8",
          "steel": "#a7abb0", "pcb_blue": "#1f4fa0", "metal_dark": "#5b5f63", "stripboard": "#b78a4a",
          "xiao": "#2f6d9e", "pcb_parts": "#2a2a2a", "aluminium": "#c7cbd0", "star": "#e6e6e6",
          "led_white": "#fff6dd", "led_uv365": "#8a5cff", "led_uv405": "#7a62ff", "optic_clear": "#dfeef5",
          "filter": "#1f1630", "glass": "#d6ecf2", "rubber": "#111111", "wire_red": "#c0392b", "wire_black": "#111111",
          "plug": "#f2f2ee"}


def render_previews(parts):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    def shot(name, items, cam, size=(1400, 900), bg="#e9ece4"):
        p = pv.Plotter(window_size=size)
        p.set_background(bg)
        for m, mat, op in items:
            if m.is_empty():
                continue
            p.add_mesh(to_pv(m), color=COLORS[mat], opacity=op, smooth_shading=True, split_sharp_edges=True, specular=0.3)
        p.camera_position = cam
        p.screenshot(os.path.join(OUT, f"preview_{name}.png"))
        p.close()
        print(f"  wrote out/preview_{name}.png", file=sys.stderr)

    def mine(p):
        return p["variant"] is None or EMITTER in p["variant"]

    light = [(parts[p["key"]], p["mat"], 1) for p in PARTS if mine(p) and p["kind"] != "context"]
    shot("light", light, [(200, -250, 950), (110, 0, 830), (0, 0, 1)])
    # cut away: half of it, the plane through the axis
    cut = box(-400, 0.0, 700, 500, 100, 1000)                # keep the far half: the camera looks from -Y
    sect = [(m ^ cut if mat.startswith("printed") else m, mat, op) for m, mat, op in light]
    shot("section", sect, [(110, -270, 850), (110, 0, 830), (0, 0, 1)], size=(1600, 700))
    exp = [(parts[p["key"]].translate(tuple(0.9 * c for c in p["ex"])), p["mat"], 1) for p in PARTS
           if mine(p) and p["kind"] != "context" and p["group"] != "wiring"]
    shot("exploded", exp, [(120, -420, 990), (120, 0, 830), (0, 0, 1)], size=(1600, 800))
    for k in EMITTERS:
        heads = [(parts[p["key"]], p["mat"], 1) for p in PARTS
                 if p["kind"] != "context" and p["group"] in ("front", "bezel", "head") and (p["variant"] is None or k in p["variant"])]
        shot(f"front_{k}", heads, [(-110, -60, 870), (20, 0, 830), (0, 0, 1)], size=(900, 800))
    shot("print", [(body_print(), "printed_body", 1), (head_print().translate((40, 0, 0)), "printed_head", 1),
                   (bezel_print().translate((80, 0, 0)), "printed_head", 1),
                   (button_print().translate((110, 0, 0)), "printed_accent", 1)],
         [(260, -260, 220), (55, 0, 60), (0, 0, 1)], size=(1100, 900))


# ================================================================= print files
PLA_CONFIG = v1.PRINT_CONFIG


def petg_config():
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M
    return M.BAMBU_CONFIG


def flat(m):
    lo = m.bounding_box()
    return m.translate((-lo[0], -lo[1], -lo[2]))


def body_print():
    return flat(body())


def head_print():
    return flat(head().rotate((180, 0, 0)))


def bezel_print():
    return flat(bezel().rotate((180, 0, 0)))


def button_print():
    """Cap down."""
    m = button().translate((0, 0, -SW_Z)).rotate((0, -90, 0)).rotate((180, 0, 0))
    return flat(m)


def fit_plates():
    """PLA, before the set: the joint (the spigot's end of the body and the head's rear), and the head's front with
    the bezel, for the slug, the optic, the inserts and the button."""
    joint_b = body() ^ cyl(30, SHOULDER_Z - 8, BODY_L + 1)
    joint_h = head() ^ cyl(30, SHOULDER_Z - 1, BAY_Z0 + 4)
    front = head() ^ cyl(30, SW_Z - 6, FRONT_Z + 1)
    return [("1 Fit check - joint, head front, bezel, button",
             [("Joint - body", flat(joint_b)), ("Joint - head", flat(joint_h.rotate((180, 0, 0)))),
              ("Head front", flat(front.rotate((180, 0, 0)))), ("Bezel", bezel_print()), ("Button", button_print())])]


def petg_plates():
    return [("1 Flashlight - body, head, bezel, button",
             [("Body", body_print()), ("Head", head_print()), ("Bezel", bezel_print()), ("Button", button_print())])]


# ================================================================= planner
def write_planner(path):
    plan = {"emitters": EMITTERS, "emitter": EMITTER, "chip_a": CHIP_A, "dropout": DROPOUT, "r_path": R_PATH,
            "cell_mah": CELL_MAH, "ocv": OCV, "empty_v": EMPTY_V, "sleep_ua": SLEEP_UA, "self_dis": SELF_DIS, "rth": RTH, "tau": TAU,
            "hot_c": HOT_C, "cut_c": CUT_C, "hot_floor": HOT_FLOOR, "low_v": LOW_V, "low_cap": LOW_CAP,
            "ambient": AMBIENT, "dist_m": DIST_M, "cure_mm": CURE_MM, "dose": CURE_DOSE, "eye_limit": EYE_LIMIT,
            "v_nom": V_NOM}
    tpl = open(os.path.join(HERE, "torch_planner_template.html")).read()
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


SECTIONS = (("all", "Every build"), ("white", "The white build"), ("uv365", "The black light"),
            ("uv405", "The cure light"))


def write_bom():
    rows = bom_rows()

    def c(s):
        return s.replace("|", "\\|")
    md = ["# Flashlight: bill of materials", "",
          "Generated by `flashlight.py` from `bom.csv` and the model. The printed parts are the same for all three",
          "builds; only the emitter, the optic and the window differ. Prices are rough (US dollars, 2026-12-08).", "",
          "## Printed (PETG)", "", "| Part | PETG |", "| --- | ---: |",
          f"| Body | {grams(body()):.0f} g |", f"| Head | {grams(head()):.0f} g |",
          f"| Bezel | {grams(bezel()):.0f} g |", f"| Button | {grams(button()):.1f} g |",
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
    write_viewer(parts, os.path.join(OUT, "flashlight_viewer.html"))
    write_planner(os.path.join(OUT, "torch_planner.html"))
    write_bom()
    v1.write_3mf(fit_plates(), os.path.join(OUT, "flashlight_pla_fit_check.3mf"), PLA_CONFIG)
    v1.write_3mf(petg_plates(), os.path.join(OUT, "flashlight_petg_set.3mf"), petg_config())
    render_previews(parts)
    import build_guide
    build_guide.write(sys.modules[__name__], os.path.join(OUT, "flashlight_build_guide.html"))
    v1.add_downloads(os.path.join(OUT, "flashlight_viewer.html"))   # last: it lists the print files and BOM this run wrote
