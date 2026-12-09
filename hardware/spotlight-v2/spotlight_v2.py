"""
Waterproof 12 V landscape light, V2 - concept model.

V1 (../spotlight-v1) packed everything into one round tube.
V2 is rebuilt round the wish list: a custom PCB in a chamber of its own, terminal blocks for the input
and the LEDs, the ESP32 in a socket, an antenna away from the metal, 7 bullet pixels or five concentric
rings, and separate chambers for the desiccant, the electronics and the lights. Size didn't matter.

The body is a hexagon, about 82 mm across the flats. The inside is cut across the tube in slices, like a
sushi roll, back to front:

    desiccant tray | PCB chamber | insulating divider | light chamber in an aluminium cup | air | glass

and all of it (the "cartridge") is tied together on four M3 rods, so it slides out of the front in one piece.

How it seals: two face seals, both clamped by the same six M3 screws. The glass sits on an O-ring in the
seat plate and the bezel holds it down; the seat plate sits on a cord gasket in the body's flange. The
screws are outside both seals. Take the bezel, glass and seat plate off and the whole hex opening is free.

Heat: the lights sit on a 1 mm aluminium plate whose six flaps fold back and lie on the body's walls, so
the heat goes out through the walls and the fins round the light chamber. The divider is printed sparse,
so the PCB chamber behind it stays cool.

Reused from V1 (imported): the stake, knob, bolt, tilt tab, cable gland and the print-file writer.
Coordinates as V1: head frame (light axis +Z, back face at z = 0, +Y up, tilt tab at -Y); world frame for
the stake (Z up, tilt axis = X through the origin).

Run:   ../../.venv/bin/python spotlight_v2.py   ->  out/spotlight_v2_viewer.html, out/preview_*.png, out/*.3mf
"""
import json
import math
import os
import sys

import numpy as np
from manifold3d import CrossSection, FillRule, JoinType, Manifold, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
V1_DIR = os.path.normpath(os.path.join(HERE, "..", "spotlight-v1"))
sys.path.insert(0, V1_DIR)
import spotlight as v1  # noqa: E402  V1's helpers, stake, knob, bolt, gland and print-file writer
from spotlight import CYCLE, box, foot_chamfer, hexagon, poly, revolve, ring, wire  # noqa: E402

SEG = 128
SQ3 = math.sqrt(3)

# ================================================================= glass and seals
LENS_D, LENS_T = 88.9, 3.2          # 3.5 in round tempered glass, 1/8 in thick (was 3 in; 3.5 in glass is the common size)
LENS_PROUD = 0.3                    # the glass stands above the seat plate, so the bezel clamps the glass
ORING_ID, ORING_CS = 70.0, 2.0      # the glass's O-ring
GROOVE_W, GROOVE_D = 2.6, 1.5       # 2 mm cord: 25 % squeeze, groove about 80 % full (as V1)
GROOVE_RC = ORING_ID / 2 + ORING_CS / 2     # 36
CB_R = LENS_D / 2 + 0.3             # the glass's counterbore in the seat plate
SP_OPEN_R = 33.5                    # the seat plate's opening: 67 mm clear
GASKET_OFF = 3.3                    # the flange gasket groove's centre line, out from the bore
PLENS_D = LENS_D - 0.3              # printed sample lens

# ================================================================= body
BORE_AF, BORE_RC = 76.0, 2.0        # inside, across the flats; corner radius
WALL = 3.0
BACK_T = v1.BACK_T                  # 4: closed back
FLANGE_OUT, FLANGE_T = 11.0, 8.0    # the flange stands 11 mm out from the wall, on a 45 deg chamfer
INSERT_R = 53.0                     # six M3 heat-set inserts in the flange's corners
INSERT_D, INSERT_DEPTH, INSERT_L = 4.0, 9.0, 5.7     # hole for a 4.6 mm OD x 5.7 mm insert
SCREW_D, SCREW_L, SCREW_HEAD = 3.4, 16.0, (5.5, 3.0)  # M3 x 16 socket head
CBORE_D, CBORE_T = 6.5, 3.2
SP_T = 7.0                          # seat plate
BEZ_T, BEZ_AP_R = 5.0, 34.0         # bezel thickness and aperture (it covers the O-ring)
DRAIN_W, DRAIN_D = 4.0, 1.0         # drain grooves under the bezel
FIN_H, FIN_T = 4.5, 2.0             # axial ribs round the light chamber
FIN_X = (-16.0, -6.5, 6.5, 16.0)    # four per flat, clear of the tilt tab in the middle of the bottom one

GLAND_XY = (0.0, -22.0)             # 1/4 in NPT cable gland, low in the back
VENT_XY = (0.0, 22.0)               # M12 x 1.5 breather vent, high in the back
VENT_HOLE_D = 12.4
VENT_NUT_AF, VENT_NUT_T = 17.0, 4.0

# ================================================================= the stack, back to front (z)
TRAY_Z0, TRAY_FLOOR, TRAY_TOP = BACK_T, 2.0, 18.0     # desiccant tray, standing on the back wall
TRAY_WALL = 1.6
PCB_Z0, PCB_T = 32.0, 1.6
PCB_Z1 = PCB_Z0 + PCB_T
DIV_Z0, DIV_T = 51.0, 8.0                             # insulating divider
DIV_Z1 = DIV_Z0 + DIV_T
CUP_T, FLAP_L, FLAP_W = 1.0, 28.0, 34.0               # aluminium cup: 1 mm sheet, six flaps folded back
PLATE_Z = 98.0                                        # the cup plate's front face: the lights sit on it
LENS_GAP = 20.0                                       # plate to glass
SEAT_Z = PLATE_Z + LENS_GAP                           # 118: the glass's back face
LENS_TOP = SEAT_Z + LENS_T                            # 121.2
SP_FRONT = LENS_TOP - LENS_PROUD                      # 120.9
FRONT_Z = SP_FRONT - SP_T                             # 113.9: the body's front face, the flange gasket
BEZ_Z1 = LENS_TOP + BEZ_T                             # 126.2
FLANGE_Z0 = FRONT_Z - FLANGE_T
CHAMFER_Z0 = FLANGE_Z0 - FLANGE_OUT
FIN_Z0 = DIV_Z0                                       # the fins run along the light chamber
COLLAR_PLAY = 0.8                                     # light collar to seat plate: the stack never holds the seat plate off its gasket

ROD_R, ROD_A = 37.0, (60, 120, 240, 300)              # four M3 rods through the stack, in the corners
POST_R, ROD_HOLE_R = 3.5, 1.7
NUT_AF, NUT_T = 5.5, 2.4                              # M3 nut
ROD_Z0, ROD_Z1 = TRAY_Z0 + 0.4, PLATE_Z + NUT_T + 0.6

# stake and tilt (V1's stake, knob and bolt)
PIV_Y, PIV_Z = -56.0, 30.0          # the knob (r 14) clears the bottom flat by 1 mm, as V1's cleared its fins
GROUND_Z = v1.GROUND_Z
HEAD_TO_WORLD = [[-1, 0, 0, 0], [0, 0, 1, -PIV_Z], [0, 1, 0, -PIV_Y]]

# ================================================================= lights
BULLET_PITCH = 17.0
BULLET_A = (270, 330, 30, 90, 150, 210)               # chain order: round the outside from the bottom, then the centre
BULLETS = [(BULLET_PITCH * math.cos(math.radians(a)), BULLET_PITCH * math.sin(math.radians(a))) for a in BULLET_A] + [(0.0, 0.0)]
BUL_HOLE_D = v1.PX_HOLE_D                             # sold for a 12 mm hole
BUL_BODY_R, BUL_BODY_L = v1.PX_BODY_R, v1.PX_BODY_L
BUL_FLANGE_R, BUL_FLANGE_T = v1.PX_FLANGE_R, v1.PX_FLANGE_T
BUL_DOME_R, BUL_DOME_H = v1.PX_DOME_R, v1.PX_DOME_TOP - v1.PX_FRONT
TAIL_Z = PLATE_Z - BUL_BODY_L
LINK_Z = TAIL_Z - 4.0

# concentric WS2812B rings (LEDs, inner r, outer r): placeholders until the rings are in hand
RINGS = [(1, 0.0, 5.0), (8, 8.0, 13.0), (12, 14.0, 19.0), (16, 20.5, 25.5), (24, 26.2, 33.0)]
RING_T, LED_W, LED_H = 1.6, 5.0, 1.6
RING_HOLE_A, RING_HOLE_R = 300, 2.0                   # each ring's wires go through a hole under its pads

# ================================================================= electronics: the control board, rev A
# Positions from hardware/board-v2 (out/placement.json): x, y as the board's top view, which is the
# front face, toward the lights. Heights are the parts' datasheet heights above the board.
XIAO_C = (0.0, 8.0)                 # XIAO ESP32-C6 on female headers, USB-C toward +Y
HDR_H, HDR_MALE = 8.5, 2.5
XIAO_W, XIAO_L, XIAO_T = v1.XIAO_W, v1.XIAO_L, v1.XIAO_PCB_T
XIAO_Z0 = PCB_Z1 + HDR_H + HDR_MALE
TB_LED_C = (-2.54, -29.0)           # J2: a 3-pole 5.08 mm screw block in positions 1-3 of the board's 4, front face, wires in from +Y
TB_IN_C = (0.0, -20.0)              # J1: 2-pole pluggable terminal block for 12 V in, back face, 2 mm off the gland
IN_HDR_H, IN_PLUG_H, IN_PLUG_IN = 12.0, 15.0, 7.0   # MSTBVA header and MSTB plug heights; how deep the plug sits (est.)
IN_MATED = IN_HDR_H + IN_PLUG_H - IN_PLUG_IN        # 20: the plug's wire face, below the board
WIRE_HOLE = (0.0, -23.0, 5.0)       # in the divider, over J2's wire entries: LED wires and the NTC lead
AIR_HOLES = [(24.0, 6.0), (-24.0, 6.0), (12.0, -18.0), (-12.0, -18.0)]
ANT = (-17.45, 17.45, 18.5, 27.5)   # FPC antenna on the divider's back face: x0, x1, y0, y1. Molex 146153-0100,
                                    # 34.9 x 9 mm: below the top rods' spacers (1.1 mm clear), past the XIAO's end


# ================================================================= helpers
def rhex(af, rc=0.0):
    """Hexagon outline, flats at +-Y, af across the flats, corners rounded to rc."""
    if rc <= 0:
        return CrossSection.circle(af / SQ3, 6)
    return CrossSection.circle((af - 2 * rc) / SQ3, 6).offset(rc, JoinType.Round, 2.0, 48)


BORE = rhex(BORE_AF, BORE_RC)


def bore_off(d):
    """The bore's outline grown by d (or shrunk, d < 0): the same rounded hexagon, d further out."""
    return BORE.offset(d, JoinType.Round, 2.0, 48)


OUTER = bore_off(WALL)                      # 82 across the flats
FLANGE = bore_off(WALL + FLANGE_OUT)        # 104


def prism(cs, z0, z1):
    return cs.extrude(z1 - z0).translate((0, 0, z0))


def cyl(r, z0, z1, x=0.0, y=0.0, seg=64):
    return Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def polar(r, a):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


def corners(r):
    return [polar(r, a) for a in range(0, 360, 60)]


RODS = [polar(ROD_R, a) for a in ROD_A]


def hex_nut(af, t, x, y, z0):
    return hexagon(af, t).translate((x, y, z0))


# ================================================================= printed: housing
def fins():
    y = BORE_AF / 2 + WALL
    cs = poly([(y - 0.5, FIN_Z0), (y, FIN_Z0), (y + FIN_H, FIN_Z0 + FIN_H), (y + FIN_H, CHAMFER_Z0 + FIN_H),
               (y - 0.5, CHAMFER_Z0 + FIN_H)])      # 45 deg lead-in at the back end; the front end runs into the flange chamfer
    rib = cs.extrude(FIN_T).translate((0, 0, -FIN_T / 2)).transform(CYCLE)
    return [rib.translate((x, 0, 0)).rotate((0, 0, a)) for a in range(0, 360, 60) for x in FIN_X]


def body():
    shell = Manifold.batch_hull([prism(bore_off(WALL - v1.FOOT_C), 0, 0.01), prism(OUTER, v1.FOOT_C, CHAMFER_Z0)])
    flange = Manifold.batch_hull([prism(OUTER, CHAMFER_Z0, CHAMFER_Z0 + 0.01), prism(FLANGE, FLANGE_Z0, FRONT_Z)])
    yo = -(BORE_AF / 2 + WALL)
    tab = v1.tilt_tab(PIV_Y, PIV_Z, yo - 5, yo + 2, 0.0, PIV_Z + 18)
    solid = Manifold.batch_boolean([shell, flange, tab] + fins(), OpType.Add)

    cavity = prism(BORE, BACK_T, FRONT_Z + 1)
    gx, gy = GLAND_XY
    spot = cyl(v1.GLAND_SPOT_R, v1.GLAND_WALL, BACK_T + 0.01, gx, gy, SEG)     # thinned so the locknut gets enough thread
    vent = (cyl(VENT_HOLE_D / 2, -1, BACK_T + 1, seg=64) + foot_chamfer(VENT_HOLE_D / 2, 0.0, inner=True)).translate((*VENT_XY, 0))
    groove = prism(bore_off(GASKET_OFF + GROOVE_W / 2) - bore_off(GASKET_OFF - GROOVE_W / 2), FRONT_Z - GROOVE_D, FRONT_Z + 1)
    inserts = [cyl(INSERT_D / 2, FRONT_Z - INSERT_DEPTH, FRONT_Z + 1, x, y, 32) for x, y in corners(INSERT_R)]
    return Manifold.batch_boolean([solid, cavity, spot, vent, groove, v1.gland_hole(gx, gy), v1.pivot_hole(PIV_Y, PIV_Z)]
                                  + inserts, OpType.Subtract)


def screw_holes(z0, z1, cbore_top=None):
    out = []
    for x, y in corners(INSERT_R):
        out.append(cyl(SCREW_D / 2, z0 - 1, z1 + 1, x, y, 32))
        if cbore_top is not None:
            out.append(cyl(CBORE_D / 2, cbore_top - CBORE_T, cbore_top + 1, x, y, 32))
    return out


def seat_plate():
    """Takes the glass and its O-ring, and sits on the flange gasket. Prints back face down."""
    m = prism(FLANGE, FRONT_Z, SP_FRONT)
    cuts = [cyl(CB_R, SEAT_Z, SP_FRONT + 1, seg=SEG),
            ring(GROOVE_RC + GROOVE_W / 2, GROOVE_RC - GROOVE_W / 2, SEAT_Z - GROOVE_D, SEAT_Z + 0.01),
            cyl(SP_OPEN_R, FRONT_Z - 1, SP_FRONT + 1, seg=SEG)] + screw_holes(FRONT_Z, SP_FRONT)
    return Manifold.batch_boolean([m] + cuts, OpType.Subtract)


def bezel():
    """Clamps the glass's edge. The aperture opens out at 45 deg, and six grooves underneath let rain off the
    glass when it points up. Prints back face down."""
    m = prism(FLANGE, LENS_TOP, BEZ_Z1)
    ap = revolve([(0, LENS_TOP - 1), (BEZ_AP_R, LENS_TOP - 1), (BEZ_AP_R, LENS_TOP + 1.5),
                  (BEZ_AP_R + BEZ_T, BEZ_Z1 + 2.0), (0, BEZ_Z1 + 2.0)])
    drains = [box(BEZ_AP_R - 1, -DRAIN_W / 2, LENS_TOP - 1, 80, DRAIN_W / 2, LENS_TOP + DRAIN_D).rotate((0, 0, a))
              for a in range(30, 360, 60)]
    return Manifold.batch_boolean([m, ap] + drains + screw_holes(LENS_TOP, BEZ_Z1, BEZ_Z1), OpType.Subtract)


# ================================================================= printed: the cartridge
def tray():
    """Desiccant tray. Stands on the back wall, collars round the gland and vent locknuts, posts up to the PCB
    with the rods' bottom nuts in their feet. Prints floor down."""
    outer = bore_off(-0.5)
    m = prism(outer, TRAY_Z0, TRAY_TOP) - prism(bore_off(-0.5 - TRAY_WALL), TRAY_Z0 + TRAY_FLOOR, TRAY_TOP + 1)
    gl_ri, vt_ri = gland_collar_ri(), vent_collar_ri()
    adds = [m, ring(gl_ri + 1.6, gl_ri, TRAY_Z0, TRAY_TOP).translate((*GLAND_XY, 0)),
            ring(vt_ri + 1.6, vt_ri, TRAY_Z0, TRAY_TOP).translate((*VENT_XY, 0))]
    adds += [cyl(POST_R, TRAY_Z0, PCB_Z0, x, y) for x, y in RODS]
    cuts = [cyl(gl_ri, TRAY_Z0 - 1, TRAY_TOP + 1, *GLAND_XY), cyl(vt_ri, TRAY_Z0 - 1, TRAY_TOP + 1, *VENT_XY)]
    for x, y in RODS:
        cuts += [cyl(ROD_HOLE_R, TRAY_Z0 - 1, PCB_Z0 + 1, x, y, 24), hex_nut(NUT_AF + 0.2, NUT_T + 0.2, x, y, TRAY_Z0 - 0.01)]
    return Manifold.batch_boolean([Manifold.batch_boolean(adds, OpType.Add)] + cuts, OpType.Subtract)


def gland_collar_ri():
    return v1.GLAND_AF / SQ3 + 1.0


def vent_collar_ri():
    return VENT_NUT_AF / SQ3 + 1.0


def spacers():
    """Between the PCB and the divider, round the rods. Print upright."""
    return Manifold.batch_boolean([ring(POST_R, ROD_HOLE_R, PCB_Z1, DIV_Z0, seg=48).translate((x, y, 0)) for x, y in RODS],
                                  OpType.Add)


def divider():
    """Keeps the lights' heat out of the PCB chamber: 8 mm, printed sparse. Posts up to the cup plate. A hole for
    the LED wires and four small ones so the desiccant dries the light chamber too. Prints back face down."""
    m = prism(bore_off(-0.5), DIV_Z0, DIV_Z1)
    posts = [cyl(POST_R, DIV_Z1 - 0.5, PLATE_Z - CUP_T, x, y) for x, y in RODS]
    cuts = [cyl(ROD_HOLE_R, DIV_Z0 - 1, PLATE_Z, x, y, 24) for x, y in RODS]
    cuts += [cyl(WIRE_HOLE[2], DIV_Z0 - 1, DIV_Z1 + 1, WIRE_HOLE[0], WIRE_HOLE[1])]
    cuts += [cyl(1.5, DIV_Z0 - 1, DIV_Z1 + 1, x, y, 24) for x, y in AIR_HOLES]
    return Manifold.batch_boolean([Manifold.batch_boolean([m] + posts, OpType.Add)] + cuts, OpType.Subtract)


def collar():
    """White hex sleeve from the cup plate to just short of the seat plate: holds the cartridge back and
    walls in the light. Prints either end down."""
    return prism(bore_off(-0.4) - bore_off(-2.0), PLATE_Z, FRONT_Z - COLLAR_PLAY)


# ================================================================= made: the aluminium cup
CUP_OUT = BORE_AF / 2 - 0.3                 # flaps' outer faces, 0.3 mm off the walls before they're sprung out


def cup_holes(variant):
    holes = [(x, y, ROD_HOLE_R) for x, y in RODS]
    if variant == "bullets":
        holes += [(x, y, BUL_HOLE_D / 2) for x, y in BULLETS]
    else:
        holes += [(0.0, 0.0, RING_HOLE_R)] + [(*polar((ri + ro) / 2, RING_HOLE_A), RING_HOLE_R) for _, ri, ro in RINGS[1:]]
    return holes


def cup(variant):
    plate = prism(bore_off(-0.3), PLATE_Z - CUP_T, PLATE_Z)
    flap = box(-FLAP_W / 2, CUP_OUT - CUP_T, PLATE_Z - FLAP_L, FLAP_W / 2, CUP_OUT, PLATE_Z)
    m = Manifold.batch_boolean([plate] + [flap.rotate((0, 0, a)) for a in range(0, 360, 60)], OpType.Add)
    return Manifold.batch_boolean([m] + [cyl(r, PLATE_Z - 2, PLATE_Z + 1, x, y, 48) for x, y, r in cup_holes(variant)],
                                  OpType.Subtract)


# printed bullet mount: stands in for the aluminium cup until the metal's in hand
MOUNT_T = 3.0                               # thicker than the cup, for stiffness, but PX_PANEL_T where the bullets clip
MOUNT_CB_R = 7.75                           # a counterbore behind each bullet hole, for the bullets' spring clips
MOUNT_POCKET_R = POST_R + 0.3               # it sits on the divider's posts, at the cup's height


def bullet_mount():
    """The cup plate in plastic: same outline, rod holes and front face, so the bullets, rod nuts and collar all sit
    where they would on the aluminium. 3 mm thick, with a counterbore behind each bullet hole that leaves 1.5 mm for
    the bullets' clips, and a pocket over each divider post. No flaps, so it sheds no heat into the walls.
    Prints front face down."""
    z0 = PLATE_Z - MOUNT_T
    m = prism(bore_off(-0.3), z0, PLATE_Z)
    cuts = [cyl(ROD_HOLE_R, z0 - 1, PLATE_Z + 1, x, y, 24) for x, y in RODS]
    cuts += [cyl(MOUNT_POCKET_R, z0 - 1, PLATE_Z - CUP_T, x, y, 48) for x, y in RODS]
    cuts += [cyl(BUL_HOLE_D / 2, z0 - 1, PLATE_Z + 1, x, y, 64) for x, y in BULLETS]
    cuts += [cyl(MOUNT_CB_R, z0 - 1, PLATE_Z - v1.PX_PANEL_T, x, y, 64) for x, y in BULLETS]
    return Manifold.batch_boolean([m] + cuts, OpType.Subtract)


# cutting template: the cup's flat pattern, for 1 mm aluminium bent to an inside radius of about 1 mm
BEND_R, BEND_K = 1.0, 0.33
BEND_A = math.pi / 2 * (BEND_R + BEND_K * CUP_T)            # bend allowance
BEND_START = CUP_OUT - (BEND_R + CUP_T)                     # the plate is flat out to here
FLAT_TIP = BEND_START + BEND_A + FLAP_L - (BEND_R + CUP_T)  # centre to the flap's tip, flat
TEMPLATE_T = 2.0


RELIEF_R = 1.5                                              # a 3 mm hole at the end of each slit
TIP_R = 3.0                                                 # the flaps' tip corners, rounded


def _flap_cs(y0, y1, half_w, tip_r):
    """A flap's outline in the flat, along +Y from y0 to y1, its tip corners rounded."""
    body = poly([(-half_w, y0), (half_w, y0), (half_w, y1 - tip_r), (-half_w, y1 - tip_r)])
    tip = poly([(-half_w + tip_r, y1 - tip_r), (half_w - tip_r, y1 - tip_r), (half_w - tip_r, y1), (-half_w + tip_r, y1)])
    ends = [CrossSection.circle(tip_r, 32).translate((sx * (half_w - tip_r), y1 - tip_r)) for sx in (-1, 1)]
    return CrossSection.batch_boolean([body, tip] + ends, OpType.Add)


def cup_outline():
    """The cup's flat pattern, as cut: the plate, the six flaps with rounded tips, and beside each end of every flap
    a slit from the plate's edge into the bend, ending in a relief hole so the plate can't tear there."""
    tang = FLAP_W / 2
    cs = bore_off(-0.3)
    for a in range(0, 360, 60):
        cs = cs + _flap_cs(BEND_START - 0.5, FLAT_TIP, tang, TIP_R).rotate(a)
    cuts = []
    for a in range(0, 360, 60):
        for s in (-1, 1):
            x0, x1 = s * tang - 0.5 * (1 + s), s * tang + 0.5 * (1 - s)
            cuts.append(poly([(x0, BEND_START - 1.0), (x1, BEND_START - 1.0), (x1, CUP_OUT + 0.5), (x0, CUP_OUT + 0.5)]).rotate(a))
            cuts.append(CrossSection.circle(RELIEF_R, 24).translate((s * (tang - 0.5), BEND_START - 0.5)).rotate(a))
    return CrossSection.batch_boolean([cs] + cuts, OpType.Subtract)


def cup_template(variant):
    """Printed 1:1 flat pattern: scribe round it, punch through its holes (pilots: drill the bullet holes out to
    12 mm with a step drill), and the notches on each flap's sides mark its bend line."""
    tang = FLAP_W / 2
    m = prism(cup_outline(), 0, TEMPLATE_T)
    cuts = []
    mid = BEND_START + BEND_A / 2
    for a in range(0, 360, 60):
        for s in (-1, 1):
            cuts.append(Manifold.cube((1.6, 1.6, 4), center=True).rotate((0, 0, 45)).translate((s * tang, mid, 1)).rotate((0, 0, a)))
    pilots = [(x, y, 1.25 if r > 2.5 else r) for x, y, r in cup_holes(variant)]
    cuts += [cyl(r, -1, TEMPLATE_T + 1, x, y, 24) for x, y, r in pilots]
    return Manifold.batch_boolean([m] + cuts, OpType.Subtract)


def cup_flat(variant):
    """The cut aluminium before bending, for the bending pictures."""
    return Manifold.batch_boolean([prism(cup_outline(), 0, CUP_T)] + [cyl(r, -1, CUP_T + 1, x, y, 48) for x, y, r in cup_holes(variant)],
                                  OpType.Subtract)


# bending form: the cut plate goes back face down on the form, located and clamped by four M3 screws through its rod
# holes, and each flap folds down over the form's edge, which is rounded to the bend's inside radius, onto its side
FORM_IN = CUP_OUT - CUP_T                   # 36.7: the flaps' inside faces, where the form's sides start
FORM_H = FLAP_L + 2.0                       # 30: deeper than the flaps reach (27 mm below the plate)
FORM_DRAFT = 2.0                            # the sides lean out this many degrees, so the flaps come off flared
FORM_PAD = 6.0                              # the corners between the flaps are full to the plate's edge this deep
FLAP_CLEAR = FLAP_W / 2 + 1.0               # the corners start this far along each flat from its middle
FORM_SCREW_L = 16.0                         # M3 x 16 (the bezel's screws, borrowed), into heat-set inserts
CLAMP_T = 6.0
CLAMP_IN = BEND_START - 0.3                 # the clamp stops just short of where the bends start
PRESS = (44.0, 30.0, 14.0)                  # press block: wider than a flap
FORM_PRINT = {"wall_loops": "5", "sparse_infill_density": "25%", "top_shell_layers": "6"}


def _flap_strips(y0):
    """The six bands, one per flap, from y0 out (y measured out from the centre, square to each flat)."""
    return CrossSection.batch_boolean([poly([(-FLAP_CLEAR, y0), (FLAP_CLEAR, y0), (FLAP_CLEAR, 70), (-FLAP_CLEAR, 70)]).rotate(a)
                                       for a in range(0, 360, 60)], OpType.Add)


def bending_form():
    """The form block, top up: flat out to where the bends start, then a quarter round of the bend's inside radius
    into sides that lean out FORM_DRAFT degrees. The corners between the flaps stay full, to hold the plate's
    corners flat. Heat-set inserts take the clamp's screws."""
    slices = []
    for i in range(10):
        t = math.radians(90 * i / 9)
        d = BEND_R * (1 - math.cos(t))                      # depth below the top
        half = FORM_IN - BEND_R + BEND_R * math.sin(t)
        slices.append(prism(rhex(2 * half, 2.0), FORM_H - d - 0.01, FORM_H - d))
    bottom = FORM_IN + math.tan(math.radians(FORM_DRAFT)) * (FORM_H - BEND_R)
    slices.append(prism(rhex(2 * bottom, 2.0), 0, 0.01))
    block = Manifold.batch_hull(slices)
    corners_ = prism(bore_off(-0.3) - _flap_strips(0.0), FORM_H - FORM_PAD, FORM_H)
    holes = [cyl(INSERT_D / 2, FORM_H - (FORM_SCREW_L - CLAMP_T - CUP_T) - 3.0, FORM_H + 1, x, y, 32) for x, y in RODS]
    return Manifold.batch_boolean([block + corners_] + holes, OpType.Subtract)


def bending_clamp():
    """Presses the plate flat on the form, out to just short of the bends (and to the plate's edge in the corners)."""
    cs = bore_off(-0.3) - _flap_strips(CLAMP_IN)
    holes = [cyl(1.7, -1, CLAMP_T + 1, x, y, 32) for x, y in RODS]
    return Manifold.batch_boolean([prism(cs, 0, CLAMP_T)] + holes, OpType.Subtract)


def press_block():
    """Hold its face on a flap and push the flap down over the form's edge, then tap it flat on the side."""
    w, h, t = PRESS
    c = 1.5
    return Manifold.batch_hull([box(-w / 2 + c, -h / 2, 0, w / 2 - c, h / 2, t), box(-w / 2, -h / 2 + c, 0, w / 2, h / 2 - c, t),
                                box(-w / 2 + c, -h / 2 + c, -c, w / 2 - c, h / 2 - c, t + c)]).translate((0, 0, c))


# ================================================================= bought: front
def lens():
    return cyl(LENS_D / 2, SEAT_Z, LENS_TOP, seg=SEG)


def printed_lens():
    disc = Manifold.cylinder(LENS_T, PLENS_D / 2, circular_segments=SEG)
    return disc - foot_chamfer(PLENS_D / 2, 0.0)


def oring():
    cs = CrossSection.circle(1.0, 32).scale((GROOVE_W / 2, GROOVE_D / 2)).translate((GROOVE_RC, SEAT_Z - GROOVE_D / 2))
    return cs.revolve(SEG)


def gasket():
    return prism(bore_off(GASKET_OFF + GROOVE_W / 2 - 0.15) - bore_off(GASKET_OFF - GROOVE_W / 2 + 0.15),
                 FRONT_Z - GROOVE_D, FRONT_Z)


def _perimeter(cs):
    p = np.asarray(cs.to_polygons()[0])
    return float(np.sum(np.linalg.norm(p - np.roll(p, 1, axis=0), axis=1)))


def screws():
    head_z = BEZ_Z1 - CBORE_T
    parts = []
    for x, y in corners(INSERT_R):
        parts += [cyl(SCREW_HEAD[0] / 2, head_z, head_z + SCREW_HEAD[1], x, y, 32),
                  cyl(1.5, head_z - SCREW_L, head_z, x, y, 24)]
    return Manifold.batch_boolean(parts, OpType.Add)


def inserts():
    return Manifold.batch_boolean([ring(INSERT_D / 2 - 0.01, 1.51, FRONT_Z - INSERT_L, FRONT_Z - 0.3, seg=32).translate((x, y, 0))
                                   for x, y in corners(INSERT_R)], OpType.Add)


# ================================================================= bought: back
def gland():
    return v1.gland().translate((*GLAND_XY, 0))


def vent():
    """M12 x 1.5 breather vent: membrane cap outside, locknut inside."""
    cap = revolve([(0, -7.0), (6.5, -7.0), (7.5, -6.0), (7.5, -3.0), (0, -3.0)], 64)
    hx = hexagon(14.0, 3.0).translate((0, 0, -3.0))
    thread = cyl(6.0, 0, BACK_T + VENT_NUT_T + 1.0)
    nut = hexagon(VENT_NUT_AF, VENT_NUT_T).translate((0, 0, BACK_T))
    return Manifold.batch_boolean([cap, hx, thread, nut], OpType.Add).translate((*VENT_XY, 0))


def cable_in():
    """The 2-core cable through the gland; its jacket stops just above the locknut."""
    x, y = GLAND_XY
    return cyl(3.0, -12.0, v1.GLAND_WALL + v1.GLAND_NUT_T + 0.6, x, y, 24)


def _cable_core(side):
    gx, gy = GLAND_XY
    x, y = TB_IN_C
    z0 = v1.GLAND_WALL + v1.GLAND_NUT_T + 0.3
    return wire([(gx + side * 1.2, gy, z0), (x + side * 2.54, y, PCB_Z0 - IN_MATED - 1.4),
                 (x + side * 2.54, y, PCB_Z0 - IN_MATED - 0.8)], r=0.9)


def cable_in_red():
    return _cable_core(-1)


def cable_in_black():
    return _cable_core(1)


def rods():
    return Manifold.batch_boolean([cyl(1.5, ROD_Z0, ROD_Z1, x, y, 24) for x, y in RODS], OpType.Add)


def rod_nuts():
    parts = []
    for x, y in RODS:
        parts += [hex_nut(NUT_AF, NUT_T, x, y, TRAY_Z0 + 0.1), hex_nut(NUT_AF, NUT_T, x, y, PLATE_Z)]
    return Manifold.batch_boolean(parts, OpType.Add) - rods()


def sachets():
    """Two 5 g silica gel packs."""
    z0 = TRAY_Z0 + TRAY_FLOOR
    return box(11, -15, z0, 33, 15, z0 + 6) + box(-33, -15, z0, -11, 15, z0 + 6)


# ================================================================= electronics: the control board, rev A
def pcb():
    """The control board: a hexagon 74 mm across the flats, 1.6 mm, holes for the rods."""
    m = prism(bore_off(-1.0), PCB_Z0, PCB_Z1)
    return Manifold.batch_boolean([m] + [cyl(ROD_HOLE_R, PCB_Z0 - 1, PCB_Z1 + 1, x, y, 24) for x, y in RODS], OpType.Subtract)


# printed dummy of the control board: rev A's outline and every hole, read from the board's own circuit.json
CIRCUIT_JSON = os.path.normpath(os.path.join(HERE, "..", "board-v2", "out", "circuit.json"))
DUMMY_HOLE_GROW = 0.3               # printed holes come out small: open each by this, so real leads go through
DUMMY_MARK_W, DUMMY_MARK_D = 0.5, 0.4   # engraved outlines: width and depth
DUMMY_TEXT_SCALE = 1.6              # the board's 1.2 mm silkscreen text is too small to print; refs only, larger


def _text_cs(s, x, y, size, rot=0.0, mirror=False):
    """Text as a CrossSection, centred on (x, y), size = cap height in mm."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    tp = TextPath((0, 0), s, size=size * 1.4, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    polys = [p for p in tp.to_polygons() if len(p) >= 3]
    cs = CrossSection([[tuple(pt) for pt in p] for p in polys], FillRule.EvenOdd)
    x0, y0, x1, y1 = cs.bounds()
    cs = cs.translate((-(x0 + x1) / 2, -(y0 + y1) / 2))
    if mirror:
        cs = cs.mirror((1, 0))
    return cs.rotate(rot).translate((x, y))


def dummy_board():
    """Rev A's board in plastic, 1.6 mm, in the board's place: its outline, rod holes and every through hole
    (opened 0.3 mm), with the parts' outlines and refs engraved on the front, J1's on the back, and a square round
    each pin 1 or + lead, like the board's square pads. For trying the cartridge and the parts before the board
    comes. Prints front face up."""
    j = json.load(open(CIRCUIT_JSON))
    board = next(e for e in j if e["type"] == "pcb_board")
    m = prism(CrossSection([[(p["x"], p["y"]) for p in board["outline"]]]), PCB_Z0, PCB_Z1)
    cuts = []
    for e in j:
        if e["type"] == "pcb_hole":
            cuts.append(cyl(e["hole_diameter"] / 2 + DUMMY_HOLE_GROW / 2, PCB_Z0 - 1, PCB_Z1 + 1, e["x"], e["y"], 32))
        elif e["type"] == "pcb_plated_hole":
            d = e.get("hole_diameter") or max(e.get("hole_width", 0), e.get("hole_height", 0))
            cuts.append(cyl(d / 2 + DUMMY_HOLE_GROW / 2, PCB_Z0 - 1, PCB_Z1 + 1, e["x"], e["y"], 24))
            if e["shape"] == "circular_hole_with_rect_pad":
                a = e["rect_pad_width"] / 2 + 0.3
                sq = CrossSection.square((2 * a, 2 * a), True)
                ring_cs = sq - sq.offset(-DUMMY_MARK_W, JoinType.Miter)
                cuts.append(prism(ring_cs.translate((e["x"], e["y"])), PCB_Z1 - DUMMY_MARK_D, PCB_Z1 + 1))
    src = {e["source_component_id"]: e["name"] for e in j if e["type"] == "source_component"}
    ref = {e["pcb_component_id"]: src.get(e["source_component_id"]) for e in j if e["type"] == "pcb_component"}
    marks = {"top": [], "bottom": []}
    for e in j:
        if e["type"] == "pcb_silkscreen_path":
            pts = [(p["x"], p["y"]) for p in e["route"]]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                L = math.hypot(x1 - x0, y1 - y0)
                if L < 1e-6:
                    continue
                seg = CrossSection.square((L + DUMMY_MARK_W, DUMMY_MARK_W), True).rotate(math.degrees(math.atan2(y1 - y0, x1 - x0)))
                marks[e["layer"]].append(seg.translate(((x0 + x1) / 2, (y0 + y1) / 2)))
        elif e["type"] == "pcb_silkscreen_text" and e["text"] == ref.get(e.get("pcb_component_id")):   # refs, not pin names
            p = e["anchor_position"]
            marks[e["layer"]].append(_text_cs(e["text"], p["x"], p["y"], e["font_size"] * DUMMY_TEXT_SCALE,
                                              e.get("ccw_rotation") or 0, mirror=e["layer"] == "bottom"))
    if marks["top"]:
        cuts.append(prism(CrossSection.batch_boolean(marks["top"], OpType.Add), PCB_Z1 - DUMMY_MARK_D, PCB_Z1 + 1))
    if marks["bottom"]:
        cuts.append(prism(CrossSection.batch_boolean(marks["bottom"], OpType.Add), PCB_Z0 - 1, PCB_Z0 + DUMMY_MARK_D))
    return Manifold.batch_boolean([m] + cuts, OpType.Subtract)


def xiao_socket():
    cx, cy = XIAO_C
    rows = [box(cx + s * 7.62 - 1.27, cy - 8.89, PCB_Z1, cx + s * 7.62 + 1.27, cy + 8.89, PCB_Z1 + HDR_H) for s in (-1, 1)]
    return rows[0] + rows[1]


def xiao_board():
    cx, cy = XIAO_C
    pins = [box(cx + s * 7.62 - 1.27, cy - 8.89, PCB_Z1 + HDR_H, cx + s * 7.62 + 1.27, cy + 8.89, XIAO_Z0) for s in (-1, 1)]
    board = box(cx - XIAO_W / 2, cy - XIAO_L / 2, XIAO_Z0, cx + XIAO_W / 2, cy + XIAO_L / 2, XIAO_Z0 + XIAO_T)
    return Manifold.batch_boolean([board] + pins, OpType.Add)


def xiao_metal():
    cx, cy = XIAO_C
    z = XIAO_Z0 + XIAO_T
    can = box(cx - 6.5, cy - 7.5, z, cx + 6.5, cy + 4.0, z + 2.4)
    usb = box(cx - 4.5, cy + XIAO_L / 2 - 7.0, z, cx + 4.5, cy + XIAO_L / 2 + 1.0, z + 3.2)
    return can + usb


def tb_led():
    """J2, Phoenix MKDS 1,5/3-5,08: screws toward the divider, wire entries toward +Y."""
    x, y = TB_LED_C
    return box(x - 7.62, y - 3.8, PCB_Z1, x + 7.62, y + 3.8, PCB_Z1 + 10.0)


def tb_in():
    """J1, Phoenix MSTBVA 2,5/2-G-5,08 on the back face, and its MSTB 2,5/2-ST-5,08 plug, wires out toward the gland.
    Only the part of the plug outside the header is modelled."""
    x, y = TB_IN_C
    header = box(x - 6.1, y - 4.3, PCB_Z0 - IN_HDR_H, x + 6.1, y + 4.3, PCB_Z0)
    plug = box(x - 5.08, y - 6.0, PCB_Z0 - IN_MATED, x + 5.08, y + 6.0, PCB_Z0 - IN_HDR_H)
    return header + plug


def _axial(x, y, length, d, along_y=False):
    """An axial part lying on the board, its body centred on (x, y)."""
    hx, hy = (d / 2, length / 2) if along_y else (length / 2, d / 2)
    return box(x - hx, y - hy, PCB_Z1 + 0.5, x + hx, y + hy, PCB_Z1 + 0.5 + d)


def power_parts():
    """The board's power side, on the front face: F1 polyfuse, D5 TVS, D1-D4 bridge, C1, U1 (5 V), D6, JP1, C3."""
    z = PCB_Z1
    parts = [
        box(12.0 - 3.7, -12.0 - 1.5, z, 12.0 + 3.7, -12.0 + 1.5, z + 12.7),          # F1 MF-R075
        _axial(26.35, -12.0, 7.6, 3.6),                                              # D5 P6KE20CA (DO-15)
        cyl(5.0, z, z + 13.5, 18.5, 11.0, 32),                                       # C1 470 uF, 10 x 12.5
        box(18.5 - 7.0, 22.0 - 3.8, z, 18.5 + 7.0, 22.0 + 3.8, z + 10.2),            # U1 TSR 2-2450N, 14 mm long
        _axial(10.5, 5.08, 5.2, 2.7, along_y=True),                                  # D6 1N5819
        box(24.54 - 3.8, -18.0 - 1.25, z, 24.54 + 3.8, -18.0 + 1.25, z + 11.5),      # JP1 header and shunt
        cyl(4.0, z, z + 12.5, 13.5, -21.0, 32),                                      # C3 330 uF, 8 x 11.5
    ]
    parts += [_axial(31.08, y, 5.2, 2.7) for y in (-6.0, -2.0, 2.0, 6.0)]           # D1-D4 1N5819 (DO-41)
    return Manifold.batch_boolean(parts, OpType.Add)


def logic_parts():
    """The board's logic side, on the front face: U2 74HCT125, R1, D7, C2, R4, J3 (NTC), R2, C4. (Q1, R3 and R5, the
    MR16 switch, aren't fitted in the bullets or rings builds.)"""
    z = PCB_Z1
    parts = [
        box(-25.0 - 3.3, -9.7, z + 0.5, -25.0 + 3.3, 9.7, z + 4.5),                   # U2 DIP-14
        _axial(-16.92, -24.0, 6.3, 2.5),                                             # R1 680 R
        _axial(-18.69, -26.8, 3.9, 1.7),                                             # D7 BAT43, the data clamp
        _axial(-17.0, 0.0, 6.3, 2.5, along_y=True),                                  # R4 10k, holds gate 2's input low
        _axial(-17.5, 11.0, 3.8, 2.5),                                               # C2 100 nF
        box(-27.0 - 3.7, 16.0 - 2.9, z, -27.0 + 3.7, 16.0 + 2.9, z + 9.8),            # J3 JST XH and its plug
        _axial(-18.0, 22.0, 6.3, 2.5),                                               # R2 10k
        _axial(-17.5, 16.5, 3.8, 2.5),                                               # C4 100 nF
    ]
    return Manifold.batch_boolean(parts, OpType.Add)


def antenna():
    x0, x1, y0, y1 = ANT
    return box(x0, y0, DIV_Z0 - 0.25, x1, y1, DIV_Z0)


def antenna_lead():
    cx, cy = XIAO_C
    z = XIAO_Z0 + XIAO_T + 0.7
    x0, _, y0, y1 = ANT
    yc = (y0 + y1) / 2                                  # the lead leaves the antenna's -X end
    return wire([(cx - 5.0, cy - 9.0, z), (cx - 11.0, cy - 9.0, z + 1.0), (x0 - 3.0, yc - 6.0, DIV_Z0 - 1.5),
                 (x0 + 0.5, yc, DIV_Z0 - 0.9)], r=0.6)


# ================================================================= lights
def bullet_bodies():
    parts = []
    for x, y in BULLETS:
        parts += [cyl(BUL_BODY_R, TAIL_Z, PLATE_Z, x, y, 48), cyl(BUL_FLANGE_R, PLATE_Z, PLATE_Z + BUL_FLANGE_T, x, y, 48)]
    return Manifold.batch_boolean(parts, OpType.Add)


def bullet_domes():
    z0 = PLATE_Z + BUL_FLANGE_T
    top = PLATE_Z + BUL_DOME_H
    parts = []
    for x, y in BULLETS:
        cap = Manifold.sphere(1.0, 48).scale((BUL_DOME_R, BUL_DOME_R, top - z0 - 2.0)).trim_by_plane((0, 0, 1), 0.0)
        parts += [cyl(BUL_DOME_R, z0, z0 + 2.0, x, y, 48), cap.translate((x, y, z0 + 2.0))]
    return Manifold.batch_boolean(parts, OpType.Add)


def bullet_cables():
    """The string's own cable: links between the tails in chain order, and the feed from the LED terminal block."""
    links = [wire([(x1, y1, TAIL_Z - 1.6), (x1, y1, LINK_Z), (x2, y2, LINK_Z), (x2, y2, TAIL_Z - 1.6)], r=1.5)
             for (x1, y1), (x2, y2) in zip(BULLETS, BULLETS[1:])]
    x0, y0 = BULLETS[0]
    hx, hy, _ = WIRE_HOLE
    lx, ly = TB_LED_C
    feed = wire([(lx, ly + 6.0, PCB_Z1 + 5.0), (hx, hy, PCB_Z1 + 12.0), (hx, hy, DIV_Z1 + 2.0), (hx, hy + 3, LINK_Z),
                 (x0, y0, LINK_Z), (x0, y0, TAIL_Z - 1.6)], r=1.5)
    return Manifold.batch_boolean(links + [feed], OpType.Add)


def ring_pcbs():
    parts = []
    for _, ri, ro in RINGS:
        parts.append(ring(ro, ri, PLATE_Z, PLATE_Z + RING_T, seg=96) if ri > 0 else cyl(ro, PLATE_Z, PLATE_Z + RING_T))
    return Manifold.batch_boolean(parts, OpType.Add)


def _ring_led_spots():
    for n, ri, ro in RINGS:
        rm = (ri + ro) / 2
        for k in range(n):
            a = 360.0 * k / n + 90
            yield (*polar(rm, a), a)


def ring_leds():
    led = Manifold.cube((LED_W, LED_W, LED_H), center=True)
    z = PLATE_Z + RING_T + LED_H / 2
    return Manifold.batch_boolean([led.rotate((0, 0, a)).translate((x, y, z)) for x, y, a in _ring_led_spots()], OpType.Add)


def ring_emitters():
    z = PLATE_Z + RING_T + LED_H
    return Manifold.batch_boolean([cyl(1.7, z, z + 0.2, x, y, 24) for x, y, _ in _ring_led_spots()], OpType.Add)


def ring_harness():
    """Behind the plate: the feed up from the divider, along under the ring pads, and up into each ring's hole."""
    hx, hy, _ = WIRE_HOLE
    lx, ly = TB_LED_C
    z = PLATE_Z - CUP_T - 3.0
    holes = [(0.0, 0.0)] + [polar((ri + ro) / 2, RING_HOLE_A) for _, ri, ro in RINGS[1:]]
    run = wire([(lx, ly + 6.0, PCB_Z1 + 5.0), (hx, hy, PCB_Z1 + 12.0), (hx, hy, DIV_Z1 + 2.0), (hx, hy, z - 6.0),
                holes[-1][:2] + (z,), (0.0, 0.0, z)], r=1.2)
    stubs = [wire([(x, y, z), (x, y, PLATE_Z - 1.1)], r=1.0) for x, y in holes]
    return Manifold.batch_boolean([run] + stubs, OpType.Add)


# ================================================================= the model
VARIANTS = [("bullets", "7 bullet pixels"), ("rings", "5 concentric rings")]
CARTRIDGE = ("tray", "sachets", "spacers", "pcb", "xiao", "tb", "power", "antenna", "divider", "cup", "collar",
             "rods", "lights", "cables")


def part(key, label, fn, frame, mat, ex, kind, note, variant=None, group=None, glow=0.0):
    return v1.part(key, label, fn, frame, mat, ex, kind, note, variant, group, glow)


EX_FRONT, EX_CART = 150.0, 60.0
PARTS = [
    part("body", "Body", body, "head", "printed", (0, 0, 0), "printed",
         "Hexagon, 82 mm across the flats inside a 104 mm flange. Closed back with the cable gland low and a breather vent "
         "high, 24 ribs round the light chamber, the toothed tilt tab, and a gasket groove and six M3 heat-set inserts in "
         "the flange. Print upright, back on the bed: the flange stands on a 45 degree chamfer, so nothing needs supports."),
    part("gasket", "Flange gasket, 2 mm cord", gasket, "head", "rubber", (0, 0, EX_FRONT - 10), "bought",
         "Seals the seat plate to the body. A 2 mm O-ring laid into the hex groove, or 2 mm silicone cord cut to length "
         "and the ends glued."),
    part("seat_plate", "Seat plate", seat_plate, "head", "printed", (0, 0, EX_FRONT), "printed",
         "Takes the glass in a counterbore with the O-ring in a groove under it, and sits on the flange gasket. Off with "
         "the bezel, it frees the whole hex opening so the cartridge slides out. Print back face down."),
    part("oring", f"O-ring {ORING_ID:g} x {ORING_CS:g}", oring, "head", "rubber", (0, 0, EX_FRONT + 15), "bought",
         "The glass seal, squeezed 25 %."),
    part("lens", f"Frosted glass {LENS_D:g} x {LENS_T:g}", lens, "head", "glass_frost", (0, 0, EX_FRONT + 30), "bought",
         "3.5 in round tempered glass, frosted (or sanded inside) so the lights read as one glow. Try the look first with "
         "the sample lens in translucent PETG.", glow=0.9),
    part("bezel", "Bezel", bezel, "head", "printed_accent", (0, 0, EX_FRONT + 45), "printed",
         "Holds the glass down on its O-ring. Six grooves underneath let rain run off the glass when the light points up. "
         "Print back face down."),
    part("screws", "M3 x 16 socket head x 6", screws, "head", "steel", (0, 0, EX_FRONT + 70), "bought",
         "Through the bezel and seat plate into the inserts; they clamp both seals at once, and sit outside them."),
    part("inserts", "M3 heat-set insert x 6", inserts, "head", "steel", (0, 0, 0), "bought",
         "4.6 mm OD x 5.7 mm (Ruthex-style), in 4.0 mm holes in the flange's corners."),
    part("gland", "Cable gland 1/4 in NPT", gland, "head", "nylon", (0, 0, -30), "bought",
         "Low in the back, the same gland as V1. The back is thinned to 2 mm round it so the locknut gets enough thread."),
    part("vent", "M12 breather vent", vent, "head", "nylon", (0, 0, -30), "bought",
         "M12 x 1.5 vent plug with a membrane: lets the head breathe as it warms and cools, so it doesn't pump damp air "
         "past the seals."),
    part("cable", "2-core cable", cable_in, "head", "wire_black", (0, 0, -30), "bought", None, group="cable_in"),
    part("cable_red", "2-core cable", cable_in_red, "head", "wire_red", (0, 0, -30), "bought", None, group="cable_in"),
    part("cable_black", "2-core cable", cable_in_black, "head", "wire_black", (0, 0, -30), "bought", None, group="cable_in"),
    # --- the cartridge
    part("tray", "Desiccant tray", tray, "head", "printed_light", (0, 0, EX_CART * 0.2), "printed",
         "Stands on the back wall, with collars round the gland and vent locknuts and room for two 5 g silica gel packs. "
         "Its four posts carry the PCB, with the rods' bottom nuts in their feet. Print floor down."),
    part("sachets", "Silica gel 5 g x 2", sachets, "head", "ceramic", (0, 0, EX_CART * 0.2), "bought",
         "Swap them when you have the cartridge out.", group="tray"),
    part("pcb", "Control board, rev A", pcb, "head", "pcb", (0, 0, EX_CART * 0.5), "made",
         "A hexagon 74 mm across the flats, across the tube; through-hole parts, Gerbers in "
         "hardware/board-v2. Only the input plug is on the back face; everything else faces the lights.",
         group="pcb"),
    part("tb_in", "Pluggable terminal block, 2-pole", tb_in, "head", "module", (0, 0, EX_CART * 0.5), "bought",
         "J1: 12 V in, either way round, right over the gland. Pull the plug before you slide the cartridge out.",
         group="pcb"),
    part("power", "Board power parts", power_parts, "head", "module", (0, 0, EX_CART * 0.5), "bought",
         "Polyfuse, TVS and bridge on the input, the 470 uF cap, the 2 A 5 V regulator, and the jumper that feeds the "
         "lights 12 V (bullets) or 5 V (rings).", group="pcb"),
    part("logic", "Board logic parts", logic_parts, "head", "module", (0, 0, EX_CART * 0.5), "bought",
         "74HCT125 level shifter for the data line, and the NTC socket for the cup's temperature.", group="pcb"),
    part("xiao_socket", "Female headers, 7-pin x 2", xiao_socket, "head", "nylon", (0, 0, EX_CART * 0.5), "bought",
         "The ESP32's socket.", group="xiao"),
    part("xiao", "XIAO ESP32-C6", xiao_board, "head", "pcb_black", (0, 0, EX_CART * 0.5), "bought",
         "Plugs into the socket, USB-C toward the top, so it can come out for flashing.", group="xiao"),
    part("xiao_metal", "XIAO ESP32-C6", xiao_metal, "head", "steel", (0, 0, EX_CART * 0.5), "bought", None, group="xiao"),
    part("tb_led", "Screw terminal block, 3-pole", tb_led, "head", "module", (0, 0, EX_CART * 0.5), "bought",
         "The lights' 3 wires: power, data, ground.", group="pcb"),
    part("spacers", "Spacers x 4", spacers, "head", "printed", (0, 0, EX_CART * 0.65), "printed",
         "Between the PCB and the divider, round the rods. Print upright."),
    part("antenna", "FPC antenna + U.FL lead", antenna, "head", "pcb_black", (0, 0, EX_CART * 0.8), "bought",
         "Molex 146153-0100, 34.9 x 9 mm. Stuck to the back of the divider, clear of the aluminium; its lead plugs into "
         "the XIAO's U.FL socket.",
         group="antenna"),
    part("antenna_lead", "FPC antenna + U.FL lead", antenna_lead, "head", "wire_black", (0, 0, EX_CART * 0.65), "bought",
         None, group="antenna"),
    part("divider", "Divider", divider, "head", "printed_light", (0, 0, EX_CART * 0.8), "printed",
         "8 mm slab between the PCB and light chambers, printed at 10 % infill so it insulates. Posts up to the cup. A hole "
         "for the LED wires and four small ones so the desiccant dries the light chamber too. Print back face down."),
    part("cup_bullets", "Aluminium cup", lambda: cup("bullets"), "head", "aluminium", (0, 0, EX_CART), "made",
         "1 mm aluminium, cut with the printed template and bent on the printed form: a hex plate with six flaps folded "
         "back, flared out a few degrees so they spring onto the walls; the heat goes out through the walls and ribs. "
         "Seven 12 mm holes for the bullets. Deburr every edge and hole before bending.", "bullets", "cup"),
    part("cup_rings", "Aluminium cup", lambda: cup("rings"), "head", "aluminium", (0, 0, EX_CART), "made",
         "1 mm aluminium, cut with the printed template and bent on the printed form. The rings stick to the plate with "
         "thermal tape, and each one's wires go through a deburred hole under its pads, sleeved where they pass the metal.",
         "rings", "cup"),
    part("rods", "M3 threaded rod x 4", rods, "head", "steel", (0, 0, EX_CART * 0.6), "bought",
         f"Cut to {ROD_Z1 - ROD_Z0:.0f} mm. They tie the tray, PCB, divider and cup together, with nuts in the tray's feet "
         "and on the cup plate.", group="rods"),
    part("rod_nuts", "M3 threaded rod x 4", rod_nuts, "head", "steel", (0, 0, EX_CART * 0.6), "bought", None, group="rods"),
    part("collar", "Light collar", collar, "head", "printed_light", (0, 0, EX_CART * 1.4), "printed",
         f"White sleeve from the cup to {COLLAR_PLAY:g} mm short of the seat plate: stops the cartridge sliding forward "
         "and walls in the light. Print either end down."),
    # --- the lights
    part("bullet_bodies", "12 mm bullet pixels x 7", bullet_bodies, "head", "printed_light", (0, 0, EX_CART), "bought",
         "WS2811, 12 V, clipped into the cup plate's 12 mm holes from the front.", "bullets", "bullets"),
    part("bullet_domes", "12 mm bullet pixels x 7", bullet_domes, "head", "led", (0, 0, EX_CART), "bought", None,
         "bullets", "bullets", glow=1.0),
    part("bullet_cables", "Bullet string cable", bullet_cables, "head", "wire_black", (0, 0, EX_CART * 0.9), "bought",
         "Links shortened to fit, and the feed from the LED terminal block through the divider.", "bullets"),
    part("ring_pcbs", "WS2812B concentric rings, 61 LEDs", ring_pcbs, "head", "pcb_black", (0, 0, EX_CART), "bought",
         "1 + 8 + 12 + 16 + 24, up to 66 mm across. Sizes are placeholders until the rings are in hand.", "rings", "rings"),
    part("ring_leds", "WS2812B concentric rings, 61 LEDs", ring_leds, "head", "led", (0, 0, EX_CART), "bought", None,
         "rings", "rings"),
    part("ring_emitters", "WS2812B concentric rings, 61 LEDs", ring_emitters, "head", "phosphor", (0, 0, EX_CART), "bought",
         None, "rings", "rings", glow=1.0),
    part("ring_harness", "Ring wiring", ring_harness, "head", "wire_black", (0, 0, EX_CART * 0.9), "bought",
         "From the LED terminal block through the divider, then up through the plate to each ring's pads.", "rings"),
    # --- V1's stake, knob and bolt
    part("stake", "Ground stake (V1)", v1.stake, "world", "printed_stake", (0, 0, 0), "printed",
         "V1's stake: toothed fork with 15 degree detents; the T-section spike prints flat."),
    part("knob", "Tilt knob (V1)", v1.knob, "world", "printed_accent", (-30, 0, 0), "printed",
         "Captive M6 nut. Loosen, set the angle, tighten."),
    part("bolt", "M6 x 35 bolt + nut", v1.bolt, "world", "steel", (-30, 0, 0), "bought", None),
]
CART_KEYS = ("tray", "sachets", "pcb", "tb_in", "power", "logic", "xiao_socket", "xiao", "xiao_metal", "tb_led", "spacers",
             "antenna", "antenna_lead", "divider", "cup_bullets", "cup_rings", "rods", "rod_nuts", "collar",
             "bullet_bodies", "bullet_domes", "bullet_cables", "ring_pcbs", "ring_leds", "ring_emitters", "ring_harness")
HOUSING_KEYS = ("body", "seat_plate", "bezel", "gland", "vent")


def in_variant(p, v):
    return p["variant"] is None or v in p["variant"]


def head_to_world(m, tilt_deg=0.0):
    return m.transform(np.array(HEAD_TO_WORLD, dtype=float)).rotate((tilt_deg, 0, 0))


def build():
    out = {}
    for p in PARTS:
        m = p["fn"]()
        st = m.status().name
        assert st == "NoError" and not m.is_empty(), (p["key"], st)
        out[p["key"]] = m
        print(f"  {p['key']:14s} tris {m.num_tri():7d}  vol {m.volume() / 1000:7.2f} cm3", file=sys.stderr)
    return out


def checks(parts):
    bad = []
    for v, _label in VARIANTS:
        head = [p for p in PARTS if p["frame"] == "head" and in_variant(p, v)]
        for i, a in enumerate(head):
            for b in head[i + 1:]:
                if a["group"] == b["group"]:
                    continue
                vol = (parts[a["key"]] ^ parts[b["key"]]).volume()
                if vol > 0.05:
                    bad.append(f"[{v}] {a['key']} x {b['key']}: {vol:.2f} mm3")
    # the head against the stake, and how high the head's lowest point is, over the tilt range
    stake = parts["stake"] + parts["knob"] + parts["bolt"]
    moving = Manifold.batch_boolean([parts[k] for k in HOUSING_KEYS], OpType.Add)
    for t in range(-15, 91, 15):
        w = head_to_world(moving, t)
        v = (w ^ stake).volume()
        low = w.bounding_box()[2] - GROUND_Z
        print(f"  tilt {t:3d} deg: head/stake overlap {v:6.2f} mm3, lowest point {low:5.1f} mm above the ground", file=sys.stderr)
        if v > 1.0:
            bad.append(f"tilt {t}: head hits stake ({v:.1f} mm3)")
        if low < 3.0:
            bad.append(f"tilt {t}: head within {low:.1f} mm of the ground")
    # the cartridge slides out of the front: its shadow along the axis stays inside the bore, and nothing of it
    # reaches the seat plate
    for v, _label in VARIANTS:
        cart = Manifold.batch_boolean([parts[k] for k in CART_KEYS if in_variant(next(p for p in PARTS if p["key"] == k), v)],
                                      OpType.Add)
        over = (cart.project() - bore_off(-0.2)).area()
        top = cart.bounding_box()[5]
        print(f"  [{v}] cartridge: {cart.volume() / 1000:.0f} cm3, {over:.2f} mm2 outside the bore - 0.2, "
              f"front {FRONT_Z - top:.1f} mm short of the seat plate", file=sys.stderr)
        if over > 0.01:
            bad.append(f"[{v}] the cartridge won't slide out: {over:.1f} mm2 of it is outside the bore")
        if top > FRONT_Z - 0.3:
            bad.append(f"[{v}] the cartridge could hold the seat plate off its gasket")
    # seals and fasteners
    sq = 100 * (1 - GROOVE_D / ORING_CS)
    floor = SEAT_Z - GROOVE_D - FRONT_Z
    head_z = BEZ_Z1 - CBORE_T
    bite = FRONT_Z - (head_z - SCREW_L)
    print(f"  seals: O-ring {ORING_ID:g} x {ORING_CS:g} at {sq:.0f} % squeeze, {floor:.1f} mm under its groove; "
          f"glass {LENS_D / 2 - BEZ_AP_R:.1f} mm under the bezel; gasket {_perimeter(bore_off(GASKET_OFF)):.0f} mm "
          f"(an O-ring of ID {_perimeter(bore_off(GASKET_OFF)) / math.pi - GROOVE_W:.0f} or so)", file=sys.stderr)
    print(f"  screws: {bite:.1f} mm into the flange, {INSERT_DEPTH - bite:.1f} mm spare in the hole; "
          f"rods {ROD_Z1 - ROD_Z0:.1f} mm", file=sys.stderr)
    if floor < 2.0:
        bad.append(f"seat plate only {floor:.1f} mm thick under the O-ring groove")
    if bite < INSERT_L or bite > INSERT_DEPTH - 0.5:
        bad.append(f"screws reach {bite:.1f} mm into the flange (insert {INSERT_L}, hole {INSERT_DEPTH})")
    # the glass's counterbore: plastic left to the screw holes and to the flange's flat edges
    cb_screw = INSERT_R - SCREW_D / 2 - CB_R
    cb_edge = BORE_AF / 2 + WALL + FLANGE_OUT - CB_R
    print(f"  glass: {LENS_D:g} mm in a {2 * CB_R:.1f} mm counterbore, {cb_screw:.1f} mm from the screw holes, "
          f"{cb_edge:.1f} mm from the seat plate's edge", file=sys.stderr)
    if cb_screw < 2.0 or cb_edge < 3.0:
        bad.append(f"the glass's counterbore leaves {cb_screw:.1f} mm to the screws, {cb_edge:.1f} mm to the edge")
    for x, y in corners(INSERT_R):        # the insert's wall to the gasket groove and to the flange's edge
        pt = CrossSection.circle(INSERT_D / 2 + 1.5, 32).translate((x, y))
        if (pt - FLANGE).area() > 0.01 or (pt ^ bore_off(GASKET_OFF + GROOVE_W / 2)).area() > 0.01:
            bad.append("less than 1.5 mm of wall round a heat-set insert")
            break
    # the bending form: the bent flaps clear its corner pads, there's wall round its inserts, and the flaps come off
    # it flared
    form = bending_form()
    bent = parts["cup_bullets"].translate((0, 0, FORM_H + CUP_T - PLATE_Z))
    pads = prism(bore_off(-0.3) - _flap_strips(0.0), FORM_H - FORM_PAD, FORM_H)
    if (vol := (bent ^ pads).volume()) > 0.05:
        bad.append(f"bending form: the bent flaps run into its corner pads, {vol:.2f} mm3")
    top = form.slice(FORM_H - 3.0)
    for x, y in RODS:
        pt = CrossSection.circle(INSERT_D / 2 + 1.5, 32).translate((x, y))
        if (pt - top - CrossSection.circle(INSERT_D / 2 + 0.05, 32).translate((x, y))).area() > 0.01:
            bad.append("less than 1.5 mm of wall round a heat-set insert in the bending form")
            break
    flare = math.tan(math.radians(FORM_DRAFT)) * (FLAP_L - BEND_R - CUP_T)
    print(f"  bending form: flaps come off it {flare:.1f} mm out at the tips before springback, "
          f"{CUP_OUT + flare - BORE_AF / 2:.1f} mm into the walls; screws {FORM_SCREW_L - CLAMP_T - CUP_T:.0f} mm into "
          f"the form", file=sys.stderr)
    # the printed bullet mount: clear of everything in the bullets light but the cup it stands in for, and inside
    # the bore
    mount = bullet_mount()
    for p in PARTS:
        if p["frame"] == "head" and in_variant(p, "bullets") and p["group"] != "cup":
            if (vol := (mount ^ parts[p["key"]]).volume()) > 0.05:
                bad.append(f"bullet mount x {p['key']}: {vol:.2f} mm3")
    if (mount.project() - bore_off(-0.2)).area() > 0.01:
        bad.append("the bullet mount reaches outside the bore")
    web = min(math.dist(a, b) for i, a in enumerate(BULLETS) for b in BULLETS[i + 1:]) - 2 * MOUNT_CB_R
    pocket = min(math.dist(r, b) for r in RODS for b in BULLETS) - MOUNT_CB_R - MOUNT_POCKET_R
    print(f"  bullet mount: {MOUNT_T:g} mm, {v1.PX_PANEL_T:g} mm at the holes; {web:.1f} mm between counterbores, "
          f"{pocket:.1f} mm from a counterbore to a post pocket", file=sys.stderr)
    if web < 1.2 or pocket < 1.2:
        bad.append(f"the bullet mount's counterbores leave {web:.1f} mm between them, {pocket:.1f} mm to the posts")
    # the dummy board: its outline is the model's board, so it fits the cartridge where the board does
    dummy = dummy_board()
    board = next(e for e in json.load(open(CIRCUIT_JSON)) if e["type"] == "pcb_board")
    outline, model_board = CrossSection([[(p["x"], p["y"]) for p in board["outline"]]]), bore_off(-1.0)
    diff = (outline ^ model_board).area() / (outline + model_board).area()
    holes = sum(1 for e in json.load(open(CIRCUIT_JSON)) if e["type"] in ("pcb_hole", "pcb_plated_hole"))
    print(f"  dummy board: {holes} holes, outline {100 * diff:.1f} % the model's board", file=sys.stderr)
    if (dummy.project() - bore_off(-0.2)).area() > 0.01 or diff < 0.97:
        bad.append(f"the dummy board's outline doesn't match the board's place ({100 * diff:.1f} %)")
    # fits on the bed
    for _plate, objs in print_plates(parts):
        for name, m, *_settings in objs:
            lo, hi = np.array(m.bounding_box()[:3]), np.array(m.bounding_box()[3:])
            if max(hi[:2] - lo[:2]) > v1.BED - 10:
                bad.append(f"{name} is {max(hi[:2] - lo[:2]):.0f} mm across: too big for the bed")
    return bad


# ================================================================= viewer
ASA_DENSITY = v1.ASA_DENSITY


def specs(parts, variant):
    printed = [p["key"] for p in PARTS if p["kind"] == "printed" and in_variant(p, variant)]
    grams = sum(parts[k].volume() for k in printed) / 1000 * ASA_DENSITY
    head_len = BEZ_Z1 + 15.5
    if variant == "bullets":
        light = ("Light", f"{len(BULLETS)} × 12 mm bullet pixels · WS2811, 12 V · on an aluminium cup")
    else:
        light = ("Light", f"{sum(n for n, _, _ in RINGS)} × WS2812B on 5 concentric rings · 5 V · on an aluminium cup")
    return [
        light,
        ("Control", "XIAO ESP32-C6 in a socket · ESPHome · FPC antenna"),
        ("Inside", "desiccant · PCB · divider · lights, on 4 rods; slides out the front"),
        ("Head", f"hex {BORE_AF + 2 * WALL:.0f} across flats, flange {BORE_AF + 2 * (WALL + FLANGE_OUT):.0f} · {head_len:.0f} mm long"),
        ("Lens", f"{LENS_D:g} × {LENS_T:g} mm glass · Ø{2 * SP_OPEN_R:.0f} clear · {LENS_GAP:.0f} mm in front of the lights"),
        ("Seals", f"O-ring {ORING_ID:g} × {ORING_CS:g} under the glass · 2 mm cord in the flange · 6 × M3"),
        ("Aim", f"−15° to 90° in {360 // v1.CROWN_N}° steps · V1's stake"),
        ("Print", f"{len(printed)} parts · ≈{grams:.0f} g ASA · no supports"),
    ]


def write_viewer(parts, path):
    model = {"head_to_world": HEAD_TO_WORLD, "ground_z": GROUND_Z, "gland_tip_head": [GLAND_XY[0], GLAND_XY[1], -15.5],
             "lens_top_head": LENS_TOP, "aperture_r": SP_OPEN_R,
             "variants": [{"key": v, "label": label, "specs": specs(parts, v), "pod": False} for v, label in VARIANTS],
             "parts": []}
    for p in PARTS:
        key = p["key"]
        grams = round(parts[key].volume() / 1000 * ASA_DENSITY) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "frame", "mat", "kind", "note", "variant", "group", "glow")}
                              | {"explode": p["ex"], "grams": grams, "mesh": v1.mesh_payload(parts[key])})
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*MODEL_JSON*/null" in tpl
    html = tpl.replace("/*MODEL_JSON*/null", json.dumps(model, separators=(",", ":"), ensure_ascii=False))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= previews
COLORS = {"printed": "#4b4239", "printed_light": "#d9d4c7", "printed_stake": "#3d443a", "printed_accent": "#b8742d",
          "glass": "#bfe3ee", "glass_frost": "#e8eeee", "rubber": "#151515", "aluminium": "#b9bcc0", "led": "#fff4d6",
          "ceramic": "#f1efe8", "nylon": "#202020", "steel": "#8d9096", "pcb": "#1f5a40", "module": "#2d4a6b",
          "wire_red": "#b3261e", "wire_black": "#2a2a2a", "wire_signal": "#d4a017", "pcb_black": "#1d1f1e",
          "phosphor": "#f2c14e"}
FRONT_KEYS = ("seat_plate", "oring", "lens", "bezel", "screws", "gasket")


def render_previews(parts):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = mesh.vert_properties[:, :3], mesh.tri_verts
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    tilt = 30
    shots = []
    for v, _label in VARIANTS:
        shots += [(v, "assembled", 0.0, 0.0), (v, "section", 0.0, 0.0), (v, "cartridge_out", 70.0, 150.0)]
    for v, name, front_out, cart_out in shots:
        pl = pv.Plotter(window_size=(1400, 1100))
        pl.set_background("#eef0ea")
        for p in PARTS:
            if not in_variant(p, v):
                continue
            m = parts[p["key"]]
            if p["frame"] == "head":
                if p["key"] in FRONT_KEYS:
                    m = m.translate((0, 0, front_out + cart_out))
                elif p["key"] in CART_KEYS:
                    m = m.translate((0, 0, cart_out))
                m = head_to_world(m, tilt)
            if name == "section":
                m = m.trim_by_plane((-1, 0, 0), 0.0)
                if m.is_empty():
                    continue
            op = {"glass": 0.35, "glass_frost": 0.6}.get(p["mat"], 1.0)
            if name == "cartridge_out" and p["mat"] == "glass_frost":
                op = 0.35
            pl.add_mesh(to_pv(m), color=COLORS[p["mat"]], opacity=op, smooth_shading=True, split_sharp_edges=True, specular=0.3)
        if name == "section":
            pl.camera_position = [(430, 15, 85), (0, 15, 55), (0, 0, 1)]
        elif name == "assembled":
            pl.camera_position = [(330, 400, 250), (0, 60, 30), (0, 0, 1)]
        else:
            pl.camera_position = [(470, 560, 380), (0, 190, 100), (0, 0, 1)]
        pl.screenshot(os.path.join(OUT, f"preview_{v}_{name}.png"))
        pl.close()


def render_bending():
    """out/preview_bending_form.png: the stack before bending (form, cut plate, clamp, screws), and a cup bent on
    the form with the press block against a flap."""
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = mesh.vert_properties[:, :3], mesh.tri_verts
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    form, clamp, press = bending_form(), bending_clamp(), press_block()
    screws = lambda z: Manifold.batch_boolean([cyl(1.5, z, z + FORM_SCREW_L, x, y, 24) + cyl(2.75, z + FORM_SCREW_L, z + FORM_SCREW_L + 3, x, y, 24)  # noqa: E731
                                                for x, y in RODS], OpType.Add)
    top = FORM_H
    dz = top - (PLATE_Z - CUP_T)
    press_at = press.rotate((90, 0, 0)).translate((0, -CUP_OUT - 0.05, top - (FLAP_L - CUP_T) / 2 - PRESS[1] / 2 + 15))
    scenes = [
        ("1  Plate on the form, clamp on top", [(form, "#c9cfc4"), (cup_flat("bullets").translate((0, 0, top + 14)), "#b9bec4"),
                                                  (clamp.translate((0, 0, top + 34)), "#e08a3c"), (screws(top + 48), "#555555")]),
        ("2  Each flap folded down onto the form's side", [(form, "#c9cfc4"), (cup("bullets").translate((0, 0, dz)), "#b9bec4"),
                                                            (clamp.translate((0, 0, top + CUP_T)), "#e08a3c"),
                                                            (screws(top + CUP_T + CLAMP_T - FORM_SCREW_L), "#555555"),
                                                            (press_at, "#5c8ac2")]),
    ]
    pl = pv.Plotter(shape=(1, 2), window_size=(2000, 1000), border=False)
    for i, (title, objs) in enumerate(scenes):
        pl.subplot(0, i)
        pl.set_background("#eef0ea")
        for m, col in objs:
            pl.add_mesh(to_pv(m), color=col, smooth_shading=True, split_sharp_edges=True, specular=0.3)
        pl.add_text(title, font_size=12, color="#333333")
        pl.camera_position = [(150, -230, 170), (0, 0, 32), (0, 0, 1)]
    pl.screenshot(os.path.join(OUT, "preview_bending_form.png"))
    pl.close()


def render_dummy():
    """out/preview_dummy_board.png: the dummy board's front and back."""
    import pyvista as pv
    pv.OFF_SCREEN = True
    mesh = dummy_board().translate((0, 0, -PCB_Z0)).to_mesh()
    v, f = mesh.vert_properties[:, :3], mesh.tri_verts
    m = pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())
    pl = pv.Plotter(shape=(1, 2), window_size=(2000, 1000), border=False)
    for i, (title, cam) in enumerate([("Front (toward the lights)", [(0, -1, 160), (0, 0, 0), (0, 1, 0)]),
                                      ("Back (J1, toward the gland)", [(0, -1, -160), (0, 0, 0), (0, 1, 0)])]):
        pl.subplot(0, i)
        pl.set_background("#eef0ea")
        pl.add_mesh(m, color="#2f6b45", smooth_shading=False, specular=0.2)
        pl.add_text(title, font_size=12, color="#333333")
        pl.camera_position = cam
    pl.screenshot(os.path.join(OUT, "preview_dummy_board.png"))
    pl.close()


def render_mount(parts):
    """out/preview_bullet_mount.png: the printed bullet mount from the front with the bullets in, and from behind
    on the divider's posts."""
    import pyvista as pv
    pv.OFF_SCREEN = True

    def to_pv(m):
        mesh = m.to_mesh()
        v, f = mesh.vert_properties[:, :3], mesh.tri_verts
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    mount, light = bullet_mount(), COLORS["printed_light"]
    posts = parts["divider"] ^ box(-50, -50, DIV_Z1 + 10, 50, 50, PLATE_Z + 5)
    top_nuts = parts["rod_nuts"] ^ box(-50, -50, PLATE_Z - 0.1, 50, 50, PLATE_Z + 10)
    flip = lambda m: m.rotate((180, 0, 0)).translate((0, 0, 2 * PLATE_Z))      # noqa: E731  seen from behind
    cam = [(110, -150, 300), (0, 0, 90), (0, 0, 1)]
    scenes = [
        ("Front: the bullets clip in from here", [(mount, light), (parts["bullet_bodies"], light),
                                                   (parts["bullet_domes"], "#f3e7b0"), (top_nuts, "#888888")], cam),
        ("Back: 1.5 mm at each hole, pockets over the divider's posts", [(flip(mount), light), (flip(posts), "#b8b2a6")], cam),
    ]
    pl = pv.Plotter(shape=(1, 2), window_size=(2000, 1000), border=False)
    for i, (title, objs, cam) in enumerate(scenes):
        pl.subplot(0, i)
        pl.set_background("#eef0ea")
        for m, col in objs:
            pl.add_mesh(to_pv(m), color=col, smooth_shading=True, split_sharp_edges=True, specular=0.3)
        pl.add_text(title, font_size=12, color="#333333")
        pl.camera_position = cam
    pl.screenshot(os.path.join(OUT, "preview_bullet_mount.png"))
    pl.close()


# ================================================================= print file
FIT_Z0 = FRONT_Z - 12.0
FIL_PLA, FIL_PETG = v1.FIL_PLA, v1.FIL_PETG
DIVIDER_PRINT = {"sparse_infill_density": "10%", "wall_loops": "2"}


def flange_test(body_m):
    """The body's flange on its own, with a short piece of the bore: tries the gasket, inserts, seat plate, glass
    and bezel in a short print before the whole body."""
    return (body_m ^ box(-70, -70, FIT_Z0, 70, 70, FRONT_Z + 1)).translate((0, 0, -FIT_Z0))


def print_plates(parts):
    """Each part on one plate. Plate 1 is quick and checks the front's fits; plate 7 is the cup's bending
    form; plate 8 is the sample lens in filament 2 (translucent PETG); plate 9 the printed bullet mount, in PETG;
    plate 10 the dummy control board."""
    down = lambda m: m.translate((0, 0, -m.bounding_box()[2]))      # noqa: E731
    sp = [ring(POST_R, ROD_HOLE_R, 0, DIV_Z0 - PCB_Z1, seg=48).translate((x, y, 0)) for x, y in RODS]
    return [
        ("1 Front fit test (flange, seat plate, bezel)", [
            ("Body flange (fit test only)", flange_test(parts["body"])),
            ("Seat plate", down(parts["seat_plate"])),
            ("Bezel", down(parts["bezel"])),
        ]),
        ("2 Body", [("Body", parts["body"])]),
        ("3 Cartridge", [
            ("Desiccant tray", down(parts["tray"])),
            ("Divider", down(parts["divider"]), DIVIDER_PRINT),
            ("Light collar", down(parts["collar"])),
        ] + [(f"Spacer {i + 1}", s) for i, s in enumerate(sp)]),
        ("4 Stake and knob (V1)", [
            ("Ground stake", parts["stake"].rotate((90, 0, 0))),
            ("Tilt knob", v1.knob_local()),
        ]),
        ("5 Cup template, bullets", [("Cup template, bullets", cup_template("bullets"))]),
        ("6 Cup template, rings", [("Cup template, rings", cup_template("rings"))]),
        ("7 Cup bending form", [
            ("Bending form", bending_form(), FORM_PRINT),
            ("Bending clamp", bending_clamp(), FORM_PRINT),
            ("Press block", press_block()),
        ]),
        ("8 Sample lens (translucent PETG)", [
            ("Sample lens", printed_lens(), {"extruder": FIL_PETG, **v1.LENS_PRINT}),
        ]),
        ("9 Bullet mount, stands in for the cup (PETG)", [
            ("Bullet mount", down(bullet_mount().rotate((180, 0, 0))), {"extruder": FIL_PETG}),
        ]),
        ("10 Dummy control board (rev A)", [("Dummy board", down(dummy_board()))]),
    ]


if __name__ == "__main__":
    parts = build()
    problems = checks(parts)
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    if "--quick" in sys.argv:
        sys.exit()
    if os.path.exists(os.path.join(HERE, "viewer_template.html")):
        write_viewer(parts, os.path.join(OUT, "spotlight_v2_viewer.html"))
    if "--seat-plate" in sys.argv:      # just the seat plate, to reprint it; the full print file is left alone
        sp = parts["seat_plate"]
        v1.write_3mf([(f"Seat plate, {LENS_D:g} mm glass", [("Seat plate", sp.translate((0, 0, -sp.bounding_box()[2])))])],
                     os.path.join(OUT, "spotlight_v2_seat_plate.3mf"), v1.PRINT_CONFIG)
    elif "--dummy-board" in sys.argv:   # just the printed dummy of the control board, front face up
        db = dummy_board()
        v1.write_3mf([("Dummy control board (rev A)", [("Dummy board", db.translate((0, 0, -db.bounding_box()[2])))])],
                     os.path.join(OUT, "spotlight_v2_dummy_board.3mf"), v1.PRINT_CONFIG)
        render_dummy()
    elif "--bullet-mount" in sys.argv:  # just the printed stand-in for the cup, front face down, in PETG
        bm = bullet_mount().rotate((180, 0, 0))
        v1.write_3mf([("Bullet mount (stands in for the cup)", [("Bullet mount", bm.translate((0, 0, -bm.bounding_box()[2])),
                                                                 {"extruder": FIL_PETG})])],
                     os.path.join(OUT, "spotlight_v2_bullet_mount.3mf"), v1.PRINT_CONFIG)
        render_mount(parts)
    else:
        v1.write_3mf(print_plates(parts), os.path.join(OUT, "spotlight_v2_pla_fit_check.3mf"), v1.PRINT_CONFIG)
    render_previews(parts)
    render_bending()
    v1.add_downloads(os.path.join(OUT, "spotlight_v2_viewer.html"))   # last: it lists the print files and BOM this run wrote
