"""
Waterproof 12 V landscape light - concept model.

Printed: body (closed back, cooling fins, tilt tab), threaded bezel, rotating glare
shroud, ground stake with toothed fork, tilt knob, and one of three inserts:
  ring insert  - electronics sled + ring holder; takes an RGBW (SK6812) or a WW (12 V COB)
                 ring, driven by a XIAO ESP32-C6
  pixel insert - pixel sled + pixel bracket; five 12 mm bullet pixels (WS2811, 12 V) on the
                 same boards
  MR16 insert  - bulb carrier for a plain GU5.3 MR16 bulb
Also a tee pod: a sealed junction for a branch in the 12 V run, with six 1/4 in NPT glands in its
floor, two WAGO 221-413s inside and a one-piece domed lid that screws over its neck, hanging on
the same stake.
Bought: 63.5 x 3 mm (2.5") round glass lens (frosted for the rings), 57 x 2 mm O-ring,
1/4 in NPT cable gland, M6 x 35 bolt + nut, round 2-core cable, plus the ring and boards or the
MR16 bulb and socket.

How it seals: ONE face seal. The O-ring sits in a groove in the body's lens seat and the
bezel clamps the glass down onto it. The bezel thread sits outside that seal, so the
thread never has to keep water out. Three snap clips in the body hold the glass in its seat
while the bezel is off. The back is printed closed with the body; the only
other way in is the cable gland. Drain slots in the bezel lip stop rain pooling on the
glass when the light points up, and weep ducts through the body thread let out whatever runs
over the glass edge into the clip slots and the gap round the glass.

Coordinates: body parts are in the "head" frame (light axis +Z, back face at z = 0,
tilt tab at -Y). Stake parts are in the "world" frame (Z up, tilt axis = X through the
origin, light points +Y when level).

Run:   ../../.venv/bin/python spotlight.py   ->  out/spotlight_viewer.html, out/preview_*.png
"""
import base64
import glob
import json
import math
import os
import sys

import numpy as np
from manifold3d import CrossSection, Manifold, Mesh, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SEG = 128

# ---------------------------------------------------------------- bought parts
LENS_D, LENS_T = 63.5, 3.0          # 2.5" round tempered glass (or 1/8" polycarbonate)
ORING_ID, ORING_CS = 57.0, 2.0      # 57 x 2 mm O-ring, or 2 mm silicone cord glued into a ring
BULB_D, BULB_L = 50.0, 40.0         # MR16: rim diameter, rim face -> pin base
SOCKET = (20.0, 12.0, 11.0)         # GU5.3 ceramic socket (x, y, height)
GLAND_THREAD_D = 13.7              # 1/4 in NPT nylon cable gland (XHF ones): thread at its widest, by the hex
GLAND_AF, GLAND_NUT_T = 19.0, 6.7  # hex and locknut across flats, locknut thickness (Heyco's 1/4 NPT nylon locknut)
GLAND_HOLE_D = 14.6                 # on the bed, so allow for squish (13 mm was too tight on the first print)
GLAND_WALL = 2.0                    # wall left where a gland goes through, so its locknut gets enough thread
BOLT_HOLE_D = 6.5                   # M6

# ---------------------------------------------------------------- body
BACK_T = 4.0                        # closed back wall
BORE_R = 27.0                       # inside radius (carrier slides in)
BODY_R = 35.0                       # outside radius at the thread = thread root
WALL_R = BORE_R + 4.0               # 31: outside radius below the thread, a 4 mm wall; the fins stand on it
FIN_R = BODY_R                      # 35: fins stand 4 mm off the wall, flush with the thread root (were 8.5 mm, to r 39.5)
GLAND_SPOT_R = 13.0                 # inside the back, a spot this big is thinned to GLAND_WALL round the gland
THREAD_P, THREAD_H = 3.0, 1.2       # 45 deg flanks, prints upright without support
THREAD_CLR = 0.4                    # radial clearance in the bezel
CB_R = LENS_D / 2 + 0.3             # lens counterbore
GROOVE_RC = ORING_ID / 2 + ORING_CS / 2     # O-ring groove centre radius (29.5)
GROOVE_W, GROOVE_D = 2.6, 1.5       # 2 mm cord: 25 % squeeze, groove ~80 % full
LENS_PROUD = 0.5                    # glass stands above the body face so the bezel clamps it
PLENS_D = LENS_D - 0.3              # 63.2: printed sample lens; a printed outline comes out a little big

# stack-up along the light axis (head frame z)
# BODY_EXT: the body is 36 mm (50 %) longer than it has to be, for room for wire and WAGOs behind the
# light engine. Everything from the bulb socket forward sits that much further from the back wall;
# the back wall, gland, tilt tab and the boards on the sleds' cards stay where they were.
BODY_EXT = 36.0
SOCKET_Z0 = 16.0 + BODY_EXT                 # 52
PIN_BASE_Z = SOCKET_Z0 + SOCKET[2]          # 63
RIM_FACE_Z = PIN_BASE_Z + BULB_L            # 103  bulb rim face
LIP_T = 1.5
CARRIER_TOP = RIM_FACE_Z + LIP_T            # 104.5
SEAT_Z = CARRIER_TOP + 0.5                  # 105   lens seat / O-ring face
LENS_TOP = SEAT_Z + LENS_T                  # 108
FRONT_Z = LENS_TOP - LENS_PROUD             # 107.5 body front face
THREAD_Z0 = FRONT_Z - 11.5                  # 96   ~3.8 turns of thread
FIN_Z = (0.0, THREAD_Z0 - 4.0)             # fins start on the bed

# glass clips: three snap fingers cut out of the counterbore wall hold the glass in its seat
# while the bezel is off. Press the glass in from the front; push one hook outward to take it
# out. The clips can't go in the bezel: the bezel turns, so anything reaching behind the glass
# would need a groove all the way round, right where the O-ring groove's outer wall is.
CLIP_N, CLIP_W, CLIP_T = 3, 8.0, 1.2        # count, width along the wall, radial thickness
CLIP_RI = LENS_D / 2 + 0.15                 # finger inside face (31.9)
CLIP_TIP_R = LENS_D / 2 - 0.5               # hook reaches 0.5 mm over the glass edge
CLIP_GAP, CLIP_FLEX = 0.45, 0.6             # print gap round each finger; room behind it to bend out
CLIP_ROOT_Z = SEAT_Z - 5.0                  # 100
CLIP_CATCH_Z = LENS_TOP + (ORING_CS - GROOVE_D) + 0.3   # 108.8: clears the glass on an unsqueezed O-ring
CLIP_TOP = CLIP_CATCH_Z + 0.9                           # 45 deg lead-in on top of the hook
CLIP_STRAIN = 1.5 * CLIP_T * (LENS_D / 2 - CLIP_TIP_R) / (CLIP_CATCH_Z - CLIP_ROOT_Z) ** 2
assert CLIP_STRAIN < 0.02, CLIP_STRAIN       # PLA and ASA both take 2 % bending strain

# weep ducts: the bezel's drain slots carry rain off the glass, but some of it runs over the glass
# edge into the gap round it and the clip slots, outside the O-ring, and the drains' floor is the
# glass's top face, so none of that could get out again. Six slots through the thread, one at each
# clip and one halfway between, run from the front face down past the bezel's lower edge (the bezel
# covers them, so each is a duct) and out onto the 45 deg step below the thread. They run toward
# the back, which is downhill at any aim above level; the one at -Y is lowest until straight up.
WEEP_N, WEEP_W = 2 * CLIP_N, 4.0            # 4 mm is narrower than a clip finger, so the wall behind its ends still stops it bending too far
WEEP_Z0 = FIN_Z[1] + 0.5                    # 92.5: the cut stops just above the fin tops
WEEP_R_CLIP = CLIP_RI + CLIP_T + 0.1        # 33.2: at a clip, the duct's floor is just behind the finger
WEEP_R_RIM = CB_R - 0.1                     # 31.95: between clips it opens the counterbore, clear of the glass edge

# tilt tab / knuckle (head frame)
PIV_Y, PIV_Z = -50.0, 30.0       # low enough that the knob clears the body
TAB_T = 8.0
CROWN_RI, CROWN_RO = 4.0, 9.0
CROWN_BASE, CROWN_H, CROWN_N = 0.3, 0.8, 24        # 24 teeth = 15 deg detents
CROWN_PLAY = 0.2                                   # per side, teeth to teeth
GAP_HALF = TAB_T / 2 + 2 * CROWN_BASE + CROWN_H + CROWN_PLAY   # fork inner face (5.6)
CHEEK_T = 6.0

# bezel + shroud
BEZ_Z0 = THREAD_Z0 - 0.5
BEZ_TOP = LENS_TOP + 2.5
BEZ_R = BODY_R + THREAD_H + THREAD_CLR + 3.0       # 39.6
APERTURE_R = 28.5
NECK_R, NECK_IN_R, NECK_TOP = 38.0, 34.5, LENS_TOP + 12.0   # 1.6 mm shoulder: prints neck-down without support
SNAP_Z = LENS_TOP + 7.0
SNAP_GROOVE_H = 1.8             # groove for the shroud's 1.4 mm bumps: 0.2 mm play each side
SHROUD_TOP = LENS_TOP + 40.0    # long (top) side of the glare shroud

# print clearances
FOOT_C = 0.4                    # chamfer on edges that print on the bed and slide into something (elephant's foot)

# stake (world frame)
GROUND_Z = -50.0
STAKE_BOTTOM = -194.0


# ================================================================= helpers
def poly(pts):
    """CrossSection from one outline, either winding."""
    p = np.asarray(pts, dtype=float)
    area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return CrossSection([p if area > 0 else p[::-1].copy()])


def revolve(pts, seg=SEG):
    """Solid of revolution about Z from an (r, z) outline."""
    return poly(pts).revolve(seg)


def ring(r_out, r_in, z0, z1, seg=SEG):
    m = Manifold.cylinder(z1 - z0, r_out, circular_segments=seg)
    if r_in > 0:
        m = m - Manifold.cylinder(z1 - z0 + 2, r_in, circular_segments=seg).translate((0, 0, -1))
    return m.translate((0, 0, z0))


def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def sector(r, a0, a1, z0, z1, n=24):
    """Pie-slice prism from angle a0 to a1 (degrees)."""
    a = np.radians(np.linspace(a0, a1, n))
    pts = [(0, 0)] + [(r * math.cos(t), r * math.sin(t)) for t in a]
    return poly(pts).extrude(z1 - z0).translate((0, 0, z0))


def hexagon(af, h):
    return CrossSection.circle(af / math.sqrt(3), 6).extrude(h)


def foot_chamfer(r, z, c=FOOT_C, inner=False):
    """Cutter for a 45 deg chamfer on a round edge at radius r, height z, on a part printed
    with that face on the bed. Outer edges by default; inner=True for a bore."""
    if inner:
        return revolve([(0, z - 1), (r + c + 1, z - 1), (0, z + r + c)])
    return revolve([(r - c - 1, z - 1), (r + 1, z - 1), (r + 1, z + c + 1)])


# rows are output coords: (a, b, c) -> (x, y, z) = (c, a, b)
CYCLE = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], dtype=float)


def thread_solid(r_root, z0, z1, pitch=THREAD_P, depth=THREAD_H, n=100, per_turn=40):
    """Single-start right-hand thread (core included) between z0 and z1.
    The cross-section at height z is the base outline rotated by 360*z/pitch, so any
    two thread solids made here mesh with each other, wherever they start."""
    u = np.arange(n) / n
    flank = depth                                   # 45 deg flanks
    root = (pitch - 2 * flank) / 2
    h = np.interp(u * pitch, [0, root, root + flank, pitch - flank, pitch], [0, 0, depth, depth, 0])
    r = r_root + h
    cs = poly(np.c_[r * np.cos(2 * np.pi * u), r * np.sin(2 * np.pi * u)])
    cs = cs.rotate(360.0 * z0 / pitch)
    turns = (z1 - z0) / pitch
    return cs.extrude(z1 - z0, n_divisions=max(1, int(turns * per_turn)),
                      twist_degrees=360.0 * turns).translate((0, 0, z0))


def crown(r_in, r_out, base, h, teeth, peaks_at_zero=True, spt=8):
    """Face-serration ring (radial teeth), axis +Z, sitting on z = 0."""
    n = teeth * spt
    v, f = [], []
    for i in range(n):
        t = 2 * math.pi * i / n
        frac = (i / spt + (0.5 if peaks_at_zero else 0.0)) % 1.0
        z = base + h * (1 - abs(2 * frac - 1))
        c, s = math.cos(t), math.sin(t)
        v += [(r_in * c, r_in * s, 0), (r_out * c, r_out * s, 0), (r_in * c, r_in * s, z), (r_out * c, r_out * s, z)]
    for i in range(n):
        j = (i + 1) % n
        IB, OB, IT, OT = 4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3
        IBj, OBj, ITj, OTj = 4 * j, 4 * j + 1, 4 * j + 2, 4 * j + 3
        f += [(IT, OT, OTj), (IT, OTj, ITj),          # top
              (IB, OBj, OB), (IB, IBj, OBj),          # bottom
              (OB, OBj, OTj), (OB, OTj, OT),          # outer wall
              (IB, ITj, IBj), (IB, IT, ITj)]          # inner wall
    m = Manifold(Mesh(vert_properties=np.array(v, dtype=np.float32), tri_verts=np.array(f, dtype=np.uint32)))
    assert m.status().name == "NoError" and m.volume() > 0, m.status()
    return m


# ================================================================= printed parts
def body_thread(r=BODY_R, z0=THREAD_Z0, z1=FRONT_Z):
    """An external thread (the body's for the bezel, or the tee pod's neck for its lid), run in
    and out on 45 deg cones so the ends print cleanly."""
    th = thread_solid(r, z0, z1)
    rt = r + THREAD_H
    return th ^ revolve([(0, z0), (r, z0), (rt + 0.01, z0 + THREAD_H + 0.01),
                         (rt + 0.01, z1 - 1.0 - THREAD_H), (r + 0.2, z1 - 0.8), (0, z1 - 0.8)])


def seat_groove():
    return ring(GROOVE_RC + GROOVE_W / 2, GROOVE_RC - GROOVE_W / 2, SEAT_Z - GROOVE_D, SEAT_Z + 0.01)


def gland_hole(x=0.0, y=0.0):
    return (Manifold.cylinder(BACK_T + 2, GLAND_HOLE_D / 2, circular_segments=64).translate((0, 0, -1))
            + foot_chamfer(GLAND_HOLE_D / 2, 0.0, inner=True)).translate((x, y, 0))


def tilt_tab(piv_y, piv_z, y0, y1, z0, z1):
    """Tilt tab with toothed faces round the pivot, hulled onto a strip (y0..y1, z0..z1) buried
    in the wall. Its underside has to be on the bed or steeper than 45 deg to print upright."""
    cs = CrossSection.batch_hull([poly([(y0, z0), (y1, z0), (y1, z1), (y0, z1)]),
                                  CrossSection.circle(CROWN_RO, 64).translate((piv_y, piv_z))])
    tab = cs.extrude(TAB_T).translate((0, 0, -TAB_T / 2)).transform(CYCLE)
    cr = crown(CROWN_RI, CROWN_RO, CROWN_BASE, CROWN_H, CROWN_N, True).transform(CYCLE)
    cr = cr.translate((TAB_T / 2, piv_y, piv_z))
    return tab + cr + cr.mirror((1, 0, 0))


def pivot_hole(piv_y, piv_z):
    return Manifold.cylinder(40, BOLT_HOLE_D / 2, circular_segments=48, center=True).rotate((0, 90, 0)) \
        .translate((0, piv_y, piv_z))


def body():
    """A 4 mm wall below the thread, stepping out at 45 deg to the thread root under the thread."""
    shell = revolve([(0, 0), (WALL_R - 1.5, 0), (WALL_R, 1.5), (WALL_R, FIN_Z[1]), (BODY_R, FIN_Z[1] + BODY_R - WALL_R),
                     (BODY_R, FRONT_Z), (0, FRONT_Z)])
    # cooling fins (three left out at the bottom, where the tilt tab and knob are)
    fin_cs = poly([(WALL_R - 1, FIN_Z[0]), (WALL_R + 0.5, FIN_Z[0]), (FIN_R, FIN_Z[0] + FIN_R - WALL_R - 0.5),
                   (FIN_R, FIN_Z[1] - 1.5), (FIN_R - 1.5, FIN_Z[1]), (WALL_R - 1, FIN_Z[1])])
    fin = fin_cs.extrude(2.4).translate((0, 0, -1.2)).rotate((90, 0, 0))
    fins = [fin.rotate((0, 0, a)) for a in range(0, 360, 30) if a not in (240, 270, 300)]
    tab = tilt_tab(PIV_Y, PIV_Z, -36, -(BORE_R + 1), 0.0, PIV_Z + 18)        # from the bed: it stands 5 mm off the wall
    solid = Manifold.batch_boolean([shell, body_thread(), tab] + fins, OpType.Add)

    cavity = revolve([(0, BACK_T), (BORE_R, BACK_T), (BORE_R, SEAT_Z), (CB_R, SEAT_Z),
                      (CB_R, FRONT_Z + 1), (0, FRONT_Z + 1)])
    spot = Manifold.cylinder(BACK_T - GLAND_WALL + 1, GLAND_SPOT_R, circular_segments=SEG).translate((0, 0, GLAND_WALL))
    clip_cuts, clips = glass_clips()
    m = Manifold.batch_boolean([solid, cavity, spot, seat_groove(), gland_hole(), pivot_hole(PIV_Y, PIV_Z)]
                               + clip_cuts + [d for _, _, d in weep_ducts()], OpType.Subtract)
    return Manifold.batch_boolean([m] + clips, OpType.Add)


def weep_ducts():
    """[(angle, floor radius, cut)] for the body's weep ducts: flat-sided slots through the thread
    from the front face down to WEEP_Z0, every 60 deg starting at the top clip. A slot's floor runs
    into the 45 deg step below the thread, below the bezel's lower edge, so each one ends open."""
    out = []
    for i in range(WEEP_N):
        a = 90 + i * 360 / WEEP_N
        r0 = WEEP_R_CLIP if i % 2 == 0 else WEEP_R_RIM
        duct = ring(BODY_R + THREAD_H + 1, r0, WEEP_Z0, FRONT_Z + 1) ^ \
            box(0, -WEEP_W / 2, WEEP_Z0 - 1, 50, WEEP_W / 2, FRONT_Z + 2)
        out.append((a, r0, duct.rotate((0, 0, a))))
    return out


def glass_clips():
    """(cuts, fingers) for the body. Each finger stands in a slot cut into the counterbore wall,
    free on all sides down to CLIP_ROOT_Z, with a hook at the top that reaches over the glass."""
    half = math.degrees(CLIP_W / 2 / CLIP_RI)
    gap = math.degrees(CLIP_GAP / CLIP_RI)
    ro = CLIP_RI + CLIP_T
    finger = revolve([(CLIP_RI, CLIP_ROOT_Z - 0.01), (ro, CLIP_ROOT_Z - 0.01), (ro, CLIP_TOP),
                      (CLIP_TIP_R + (CLIP_TOP - CLIP_CATCH_Z - 0.2), CLIP_TOP), (CLIP_TIP_R, CLIP_CATCH_Z + 0.2),
                      (CLIP_TIP_R, CLIP_CATCH_Z), (CLIP_RI, CLIP_CATCH_Z)])
    slot = ring(ro + CLIP_FLEX, CLIP_RI - CLIP_GAP, CLIP_ROOT_Z, FRONT_Z + 1)
    cuts, fingers = [], []
    for i in range(CLIP_N):
        a = 90 + i * 360 / CLIP_N
        cuts.append(slot ^ sector(50, a - half - gap, a + half + gap, CLIP_ROOT_Z - 1, FRONT_Z + 2))
        fingers.append(finger ^ sector(50, a - half, a + half, CLIP_ROOT_Z - 1, CLIP_TOP + 1))
    return cuts, fingers


def bezel():
    ri = BODY_R + THREAD_CLR + 0.05
    neck_cone_z = LENS_TOP + 0.8 + (NECK_IN_R - APERTURE_R)
    b = revolve([(ri, BEZ_Z0), (BEZ_R - 0.8, BEZ_Z0), (BEZ_R, BEZ_Z0 + 0.8), (BEZ_R, BEZ_TOP - 0.8),
                 (BEZ_R - 0.8, BEZ_TOP), (NECK_R, BEZ_TOP), (NECK_R, NECK_TOP - 0.5), (NECK_R - 0.5, NECK_TOP),
                 (NECK_IN_R, NECK_TOP), (NECK_IN_R, neck_cone_z), (APERTURE_R, LENS_TOP + 0.8),
                 (APERTURE_R, LENS_TOP), (ri, LENS_TOP)])
    ribs = [box(BEZ_R - 0.5, -0.8, BEZ_Z0 + 1.5, BEZ_R + 1.2, 0.8, LENS_TOP - 0.5).rotate((0, 0, a))
            for a in np.arange(0, 360, 12)]
    b = Manifold.batch_boolean([b] + ribs, OpType.Add)
    cutter = thread_solid(BODY_R + THREAD_CLR, BEZ_Z0 - 1.0, LENS_TOP)
    lead_in = Manifold.cylinder(1.6, BODY_R + THREAD_H + THREAD_CLR + 0.8, BODY_R + THREAD_CLR,
                                circular_segments=SEG).translate((0, 0, BEZ_Z0 - 0.01))
    drains = [box(APERTURE_R - 1, -1.2, LENS_TOP - 0.01, BEZ_R + 2, 1.2, LENS_TOP + 1.0).rotate((0, 0, a))
              for a in range(30, 360, 60)]
    snap = ring(NECK_R + 1, NECK_R - 0.6, SNAP_Z - SNAP_GROOVE_H / 2, SNAP_Z + SNAP_GROOVE_H / 2)
    # groove in the lip for the glass clips; the bezel turns, so it goes all the way round, and
    # its 0.5 mm margins cover the bezel sitting off-centre on its thread clearance
    clip_groove = ring(CLIP_RI + CLIP_T + 0.5, CLIP_TIP_R - 0.5, LENS_TOP - 0.01, CLIP_TOP + 0.3)
    return Manifold.batch_boolean([b, cutter, lead_in, snap, clip_groove] + drains, OpType.Subtract)


def shroud():
    ri0 = NECK_R + 0.25
    z0, z1 = BEZ_TOP, SHROUD_TOP
    s = revolve([(ri0, z0), (ri0 + 2.2, z0), (ri0 + 2.2, NECK_TOP), (ri0 + 4.4, z1), (ri0 + 2.4, z1), (ri0, NECK_TOP)])
    # angled cut: long on top (+Y) for glare control, short underneath
    slope = math.degrees(math.atan((z1 - 2 - (NECK_TOP + 2)) / 84.0))
    cut = box(-100, -100, 0, 100, 100, 100).rotate((slope, 0, 0)).translate((0, 0, (z1 - 2 + NECK_TOP + 2) / 2))
    s = s - cut
    bumps = [Manifold.sphere(0.7, 24).translate((ri0 * math.cos(math.radians(a)), ri0 * math.sin(math.radians(a)), SNAP_Z))
             for a in (90, 210, 330)]
    s = Manifold.batch_boolean([s] + bumps, OpType.Add)
    notch = box(-4, -50, z0 - 1, 4, -30, z0 + 2.5)             # drain notch on the low side
    lead_in = foot_chamfer(ri0, z0, 0.5, inner=True)          # this end slides over the neck first
    return Manifold.batch_boolean([s, notch, lead_in], OpType.Subtract)


def carrier():
    """Tube that holds the bulb rim under its lip. The socket stands on the rim of a 45 deg
    funnel that hangs from the tube wall, with the room behind it, down to the back wall, left
    for wire. The lip's underside is a 45 deg cone that meets the bulb's outer edge, so the
    lip prints without overhang and centres the bulb. Windows with pointed tops lighten the tube,
    above and below the funnel. Prints funnel-down (back end on the bed) with no support."""
    ro, ri = BORE_R - 0.3, BULB_D / 2 + 0.4
    tube = ring(ro, ri, BACK_T, CARRIER_TOP)
    rb, lip_h = BULB_D / 2, CARRIER_TOP - RIM_FACE_Z
    lip = revolve([(ri + 0.1, RIM_FACE_Z - (ri + 0.1 - rb)), (ri + 0.1, CARRIER_TOP), (rb - lip_h, CARRIER_TOP)])
    rs = 8.0                       # wire hole; the socket's ends rest on the rim around it
    z1, t = SOCKET_Z0, 3.0                                   # t: horizontal wall thickness
    rw = ri + 0.05                                           # into the tube wall
    funnel = revolve([(rs, z1), (rs + t, z1), (rw, z1 - (rw - rs - t)), (rw, z1 - (rw - rs))])
    m = Manifold.batch_boolean([tube, lip, funnel], OpType.Add)
    # six windows in the tube above the funnel and six below it, with pointed (45 deg) tops: flat ones
    # left a 14 mm overhang in the curved wall that Bambu Studio flagged as a floating cantilever
    w = 14.0

    def window(z0, z1):
        return poly([(-w / 2, z0), (w / 2, z0), (w / 2, z1 - w / 2), (0, z1), (-w / 2, z1 - w / 2)])
    wins = [window(SOCKET_Z0 + 6.0, RIM_FACE_Z - 6.0), window(BACK_T + 5.0, z1 - (rw - rs) - 2.0)]
    windows = [win.extrude(20).translate((0, 0, 18)).transform(CYCLE).rotate((0, 0, a))
               for win in wins for a in range(30, 360, 60)]
    return Manifold.batch_boolean([m] + windows + [foot_chamfer(ro, BACK_T)], OpType.Subtract)


def stake():
    # the stake prints lying on its -Y face; the point at (-11, 4.56) flattens the bottom of
    # each cheek's round end into a 45 deg slope, so it needs no support
    cheek_cs = CrossSection.batch_hull([CrossSection.circle(11, 64), poly([(-11, -34), (11, -34), (11, -30), (-11, -30)]),
                                        poly([(-11, 0), (-10.9, 0), (-11, 11 * (math.sqrt(2) - 1))])])
    cheek = cheek_cs.extrude(CHEEK_T).transform(CYCLE)            # X from 0 to CHEEK_T
    cr = crown(CROWN_RI, CROWN_RO, CROWN_BASE, CROWN_H, CROWN_N, False).transform(CYCLE)   # teeth toward +X
    left = cheek.translate((-GAP_HALF - CHEEK_T, 0, 0)) + cr.translate((-GAP_HALF, 0, 0))
    right = left.mirror((1, 0, 0))
    xo = GAP_HALF + CHEEK_T
    base = box(-xo, -11, -44, xo, 11, -30)
    spike = (poly([(-11, -11), (11, -11), (11, -8), (2.2, -8), (2.2, 11), (-2.2, 11), (-2.2, -8), (-11, -8)])
             .extrude(-44 - STAKE_BOTTOM).translate((0, 0, STAKE_BOTTOM)))
    taper = Manifold.batch_hull([box(-12, -12, -144, 12, 12, -44), box(-0.5, -11, STAKE_BOTTOM, 0.5, -8, STAKE_BOTTOM + 0.5)])
    m = Manifold.batch_boolean([left, right, base, spike ^ taper], OpType.Add)
    hole = Manifold.cylinder(60, BOLT_HOLE_D / 2, circular_segments=48, center=True).rotate((0, 90, 0))
    head_pocket = hexagon(10.3, 3.01).rotate((0, 90, 0)).translate((xo - 3, 0, 0))
    return m - hole - head_pocket


KNOB_T = 16.0


def knob():
    return knob_local().rotate((0, -90, 0)).translate((-(GAP_HALF + CHEEK_T), 0, 0))     # local +Z -> world -X


def knob_local():
    """As printed: the face against the stake cheek on the bed, nut pocket on top."""
    k = Manifold.cylinder(KNOB_T, 14, circular_segments=96)
    k = k ^ revolve([(0, 0), (14, 0), (14, KNOB_T - 1.5), (12.5, KNOB_T), (0, KNOB_T)])
    scallops = [Manifold.cylinder(KNOB_T + 2, 3.6, circular_segments=48).translate((16.2 * math.cos(t), 16.2 * math.sin(t), -1))
                for t in np.radians(np.arange(0, 360, 45))]
    bore = Manifold.cylinder(KNOB_T + 2, 3.3, circular_segments=48).translate((0, 0, -1))
    nut = hexagon(10.2, 5.5).translate((0, 0, KNOB_T - 5.4))
    return Manifold.batch_boolean([k] + scallops + [bore, nut], OpType.Subtract)


# ================================================================= bought parts
def lens():
    return Manifold.cylinder(LENS_T, LENS_D / 2, circular_segments=SEG).translate((0, 0, SEAT_Z))


def printed_lens():
    """Sample lens printed in translucent PETG, the glass's size and thickness, to try the glow and
    the fits before buying glass. 0.15 mm under the glass's radius all round, so it still drops past
    the clip fingers if it prints a little big; the hooks still reach 0.35 mm over it. Prints flat,
    either face down; the bed edge is chamfered so elephant's foot doesn't catch on the seat."""
    disc = Manifold.cylinder(LENS_T, PLENS_D / 2, circular_segments=SEG)
    return (disc - foot_chamfer(PLENS_D / 2, 0.0)).translate((0, 0, SEAT_Z))


# per-object settings for the printed lens (Bambu Studio process keys): solid all through, so the
# light goes through evenly and no water gets in, and concentric outside faces for a round lens
LENS_PRINT = {"sparse_infill_density": "100%", "top_surface_pattern": "concentric",
              "bottom_surface_pattern": "concentric", "wall_loops": "2"}


def oring():
    cs = CrossSection.circle(1.0, 32).scale((GROOVE_W / 2, GROOVE_D / 2)).translate((GROOVE_RC, SEAT_Z - GROOVE_D / 2))
    return cs.revolve(SEG)


def bulb():
    z = PIN_BASE_Z
    shell = revolve([(0, 0), (8, 0), (8, 6), (16, 9), (23.8, 34), (24.2, 38.2), (25, 38.2), (25, 40),
                     (23.6, 40), (23.6, 39.3), (0, 39.3)])
    fin = poly([(7, 6), (16.2, 6), (24.0, 33.5), (7, 33.5)]).extrude(1.2).translate((0, 0, -0.6)).rotate((90, 0, 0))
    fins = [fin.rotate((0, 0, a)) for a in range(0, 360, 30)]
    pins = [Manifold.cylinder(6, 0.8, circular_segments=16).translate((x, 0, -6)) for x in (-2.65, 2.65)]
    return Manifold.batch_boolean([shell] + fins + pins, OpType.Add).translate((0, 0, z))


def bulb_face():
    return Manifold.cylinder(0.6, 23.4, circular_segments=SEG).translate((0, 0, PIN_BASE_Z + 38.8))


def socket():
    sx, sy, sh = SOCKET
    s = box(-sx / 2, -sy / 2, SOCKET_Z0, sx / 2, sy / 2, SOCKET_Z0 + sh)
    holes = [Manifold.cylinder(7, 1.1, circular_segments=16).translate((x, 0, SOCKET_Z0 + sh - 6.5)) for x in (-2.65, 2.65)]
    wires = [Manifold.cylinder(SOCKET_Z0 - 8.5 + 0.5, 0.9, circular_segments=16).translate((x, 0, 8.5)) for x in (-1.6, 1.6)]
    return Manifold.batch_boolean([s] + holes, OpType.Subtract) + Manifold.batch_boolean(wires, OpType.Add)


def gland():
    """1/4 in NPT gland on a GLAND_WALL-thick wall: body and dome cap outside, locknut inside, and
    a bore the cable runs through."""
    outer = hexagon(GLAND_AF, 5).translate((0, 0, -5))
    cap = revolve([(0, -15.5), (5.5, -15.5), (8.2, -13.2), (8.2, -5), (0, -5)], 64)
    thread = Manifold.cylinder(GLAND_WALL + GLAND_NUT_T, GLAND_THREAD_D / 2, circular_segments=64)
    nut = hexagon(GLAND_AF, GLAND_NUT_T).translate((0, 0, GLAND_WALL))
    bore = Manifold.cylinder(30, 3.3, circular_segments=32).translate((0, 0, -20))
    return Manifold.batch_boolean([outer, cap, thread, nut], OpType.Add) - bore


def bolt():
    xo = GAP_HALF + CHEEK_T
    head = hexagon(10, 4).rotate((0, 90, 0)).translate((xo - 3, 0, 0))
    shank = Manifold.cylinder(35, 3, circular_segments=32).rotate((0, -90, 0)).translate((xo - 3, 0, 0))
    nut = hexagon(10, 5).rotate((0, -90, 0)).translate((-(xo + KNOB_T - 5.4 - 0.4), 0, 0))
    return Manifold.batch_boolean([head, shank, nut], OpType.Add)


# ================================================================= light engines
# The housing and the seal never change. One of two inserts goes inside:
#  - Ring insert (RGBW or WW ring): a printed electronics sled standing on the back wall and
#    a printed ring holder on its rim. The boards are the same for both rings; only the ring
#    itself and the two or three wires up to it change.
#  - MR16 insert: the bulb carrier above. No electronics; on whenever the 12 V is on.
# +Y (head frame) is the top of the light.
SLED_TOP = CARRIER_TOP - 24.5               # 80: sled rim = ring holder deck underside
TUBE_RO, TUBE_RI = BORE_R - 0.3, 25.4
CARD_Y0, CARD_Y1 = 7.0, 9.0                 # sled centre card: XIAO + ring driver on top, buck + input below
RING_Z0 = SLED_TOP + 2.0                    # ring back face = holder deck top
RING_POCKET_D = 45.0                        # the deck pocket takes rings up to this diameter
RING_PADS_Y = -18.5                         # ring wires come up through the deck here
# RGBW: SK6812 16-pixel ring
RING_RI, RING_RO, RING_T = 31.75 / 2, 44.5 / 2, 1.6
RING_N, PIXEL, PIXEL_H, PIXEL_R = 16, 5.0, 1.6, 19.0
RGBW_PAD_X = {"gnd": -2.5, "5v": 0.0, "din": 2.5}
# WW: plain 12 V warm-white COB ring
COB_RI, COB_RO, COB_T = 18.0, 22.0, 1.5
COB_BAND = (19.0, 21.0)
WW_PAD_X = {"12v": -1.25, "sw": 1.25}


def through_y(cs, y0, y1):
    """Extrude an (x, z) outline along Y from y0 to y1."""
    return cs.extrude(y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))


def _card_slot(x0, x1, z, y0=CARD_Y0, y1=CARD_Y1, r=1.3):
    return through_y(CrossSection.batch_hull([CrossSection.circle(r, 24).translate((x, z)) for x in (x0, x1)]),
                     y0 - 1, y1 + 1)


def sled():
    """Tube standing on the back wall with a centre card for the boards; the ring holder sits
    on its rim. The notch clears the gland nut with 45 degree sides, so it prints upright."""
    tube = ring(TUBE_RO, TUBE_RI, BACK_T, SLED_TOP)
    card = box(-TUBE_RI - 0.5, CARD_Y0, BACK_T, TUBE_RI + 0.5, CARD_Y1, SLED_TOP - 0.5)
    card = card ^ Manifold.cylinder(SLED_TOP, TUBE_RI + 0.3, circular_segments=SEG)
    notch = through_y(poly([(-13, BACK_T - 1), (13, BACK_T - 1), (3, BACK_T + 10), (-3, BACK_T + 10)]), CARD_Y0 - 1, CARD_Y1 + 1)
    cuts = [notch] + [_card_slot(*s) for s in RB_SLOTS.values()] + [foot_chamfer(TUBE_RO, BACK_T)]
    return Manifold.batch_boolean([tube + card] + cuts, OpType.Subtract)


def ring_holder():
    """Deck with a pocket for the ring, plus a white tube up to the lens. Print deck-down."""
    deck = ring(TUBE_RO, 0, SLED_TOP, RING_Z0)
    tube = ring(TUBE_RO, TUBE_RI, RING_Z0 - 0.01, CARRIER_TOP)
    rp = RING_POCKET_D / 2
    ridge = ring(rp + 1.1, rp, RING_Z0 - 0.01, RING_Z0 + 1.2)
    slot = CrossSection.batch_hull([CrossSection.circle(1.5, 24).translate((x, RING_PADS_Y)) for x in (-3.5, 3.5)])
    slot = slot.extrude(10).translate((0, 0, SLED_TOP - 5))
    return Manifold.batch_boolean([Manifold.batch_boolean([deck, tube, ridge], OpType.Add), slot,
                                   foot_chamfer(TUBE_RO, SLED_TOP)], OpType.Subtract)


def lens_frost():
    return lens()


# --- RGBW ring
def ring_pcb():
    return ring(RING_RO, RING_RI, RING_Z0, RING_Z0 + RING_T, seg=96)


def _pixels(z0, z1, half):
    return Manifold.batch_boolean([box(PIXEL_R - half, -half, z0, PIXEL_R + half, half, z1).rotate((0, 0, 360.0 * i / RING_N))
                                   for i in range(RING_N)], OpType.Add)


def ring_pixels():                  # 5050 package bodies
    z = RING_Z0 + RING_T
    return _pixels(z, z + PIXEL_H, PIXEL / 2)


def ring_emitters():                # the lit windows on top of each pixel
    z = RING_Z0 + RING_T + PIXEL_H
    return _pixels(z - 0.01, z + 0.15, 1.9)


# --- WW ring
def cob_pcb():
    return ring(COB_RO, COB_RI, RING_Z0, RING_Z0 + COB_T, seg=96)


def cob_band():                     # the yellow phosphor strip
    z = RING_Z0 + COB_T
    return ring(COB_BAND[1], COB_BAND[0], z - 0.01, z + 0.7, seg=96)


# --- boards, at their real size
# Every board part is built "card-local" (x across the card, y out from the card face, z along the
# light) and put on a face of a sled's card with _on(). Perfboard sits on 1.5 mm of trimmed solder
# tails and tape; anything stuck straight to the card sits on 1 mm of foam tape. Part sizes are the
# makers' figures (maxima where they give them), so checks() proves the real parts fit.
TAPE = 1.0
PERF_GAP, PERF_T = 1.5, 1.6
PERF_TOP = PERF_GAP + PERF_T                 # 3.1: a perfboard's component side, out from the card
WIRE_D = PERF_TOP + 0.6                      # a wire lying on a perfboard
XIAO_W, XIAO_L, XIAO_PCB_T, XIAO_H = 17.8, 21.0, 1.2, 5.0   # Seeed: 21 x 17.8 mm; about 5 mm over its USB-C socket
XIAO_PAD_D = TAPE + XIAO_PCB_T + 0.6         # a wire soldered to one of its pads
REG_L, REG_W, REG_H = 11.6, 8.5, 10.4        # RECOM R-78E5.0-1.0, SIP3 body, L x W x H (datasheet); H includes its 0.51 standoffs
REG_PIN_IN, REG_PIN1_END = 2.0, 3.21         # its pin row is 2.0 mm behind the marking face; pin 1 is 3.21 mm in from its end
DIP_L, DIP_LEADS, DIP_W, DIP_H = 19.3, 7.62, 6.35, 5.08     # SN74HCT125N, DIP-14: body, lead span, body width, max seated height
TO92_W, TO92_T, TO92_H = 4.8, 3.8, 5.3       # TN0702N3-G body, laid flat on its board
FUSE_W, FUSE_T, FUSE_H, FUSE_DISC = 7.9, 3.1, 13.7, 10.0    # Bourns MF-R050: width, thickness, standing height, disc alone
CBULK_D, CBULK_L = 10.5, 13.0                # EEU-FR1E471 is 10 x 12.5 mm; with its sleeve
DIODE_D = 2.7                                # 1N5819, DO-41
SMALL_H, RES_D = 5.1, 2.5                    # the 0.1 uF ceramic standing; 1/4 W resistors lying
RING_TOP, RING_BOT = (CARD_Y1, 1), (CARD_Y0, -1)   # the ring card's faces: XIAO and driver; regulator and input board


def _blk(x0, x1, z0, z1, d0, d1):            # card-local box: x0..x1 across, z0..z1 along, d0..d1 out from the face
    return box(x0, d0, z0, x1, d1, z1)


def _perf(x0, x1, z0, z1):
    return _blk(x0, x1, z0, z1, PERF_GAP, PERF_TOP)


def _on(m, face):
    """A card-local part onto a card face: face = (y of the face, +1 or -1 for the way it faces)."""
    y, s = face
    return (m if s > 0 else m.mirror((0, 1, 0))).translate((0, y, 0))


def _pt(face, x, d, z):                      # a card-local point, for wires, in the head frame
    return (x, face[0] + face[1] * d, z)


def _xiao(xc, z0):
    """(board, metal, antenna), card-local: taped flat, antenna end at z0, USB-C socket at the far end."""
    d = TAPE + XIAO_PCB_T
    board = _blk(xc - XIAO_W / 2, xc + XIAO_W / 2, z0, z0 + XIAO_L, TAPE, d)
    metal = _blk(xc - 6.5, xc + 6.5, z0 + 6.1, z0 + 14.1, d, d + 2.4) + \
        _blk(xc - 4.5, xc + 4.5, z0 + 15.0, z0 + XIAO_L + 0.8, d, TAPE + XIAO_H)
    antenna = _blk(xc - 3.0, xc + 3.0, z0 + 0.8, z0 + 3.0, d, d + 1.0)
    return board, metal, antenna


def _dip(x0, z0, along_z):
    """DIP-14 on a perfboard, card-local, from the corner (x0, z0) of its lead span."""
    if along_z:
        leads = _blk(x0, x0 + DIP_LEADS, z0, z0 + DIP_L, PERF_TOP, PERF_TOP + 1.5)
        body = _blk(x0 + (DIP_LEADS - DIP_W) / 2, x0 + (DIP_LEADS + DIP_W) / 2, z0, z0 + DIP_L, PERF_TOP + 0.5, PERF_TOP + DIP_H)
    else:
        leads = _blk(x0, x0 + DIP_L, z0, z0 + DIP_LEADS, PERF_TOP, PERF_TOP + 1.5)
        body = _blk(x0, x0 + DIP_L, z0 + (DIP_LEADS - DIP_W) / 2, z0 + (DIP_LEADS + DIP_W) / 2, PERF_TOP + 0.5, PERF_TOP + DIP_H)
    return leads + body


def _cbulk_standing(xc, zc):                 # on a perfboard, its axis out from the card
    return Manifold.cylinder(CBULK_L, CBULK_D / 2, circular_segments=32).rotate((-90, 0, 0)).translate((xc, PERF_TOP, zc))


# the ring sled: the XIAO and the driver board on the card's top (+Y) face; the input board and the regulator
# board below, side by side. All three are cut from plain perfboard (0.1 in pitch, a pad round each hole and
# nothing joining them), so the layout is hole by hole: the parts' leads (RB_PARTS), the runs of bare wire or
# solder along the back that join holes (RB_RUNS), and the insulated wires between the boards, the cable, the
# XIAO and the ring (RB_WIRES). Each carries its net, and rb_layout_check() makes sure no hole is used twice
# or hidden under a part, every run steps from hole to next hole, and each net is one connected piece with
# no two nets joined. ring_board_guide.py draws the build guides from the same data.
#
# Every board is drawn and named as seen from its component side with the lens end up: rows A, B, ...
# from the lens end down toward the back wall, columns 1, 2, ... from left to right. On the underside the
# view's left is -x, on the top face it's +x, so the two underside boards sit side by side, the regulator
# board on the left, and the driver board's column 1 is on the XIAO's D0 side.
#   - Input board: the polyfuse standing in J1-J3, the bridge's four 1N5819s standing in rows F and H, the
#     470 uF standing over B-D. 12 V runs down column 2, ground down column 5.
#   - Regulator board: the R-78E standing in I3-I5, marking face toward the lens; 5 V runs up column 3, ground
#     up column 4. The RGBW ring's 1000 uF stands over B-D, and the ring's 5 V and ground leave from A3-A4.
#   - Driver board: the 74HCT125 lying across rows A-D in columns 3-9, pin 1 at the right; gate 1 lifts D0 to 5 V, gates 2 to
#     4 are tied off (2 to ground, 3 and 4 to 5 V) as on the pixel board. RGBW: 330 ohm along row E to the
#     ring's data. WW: 100 ohm along row E to the TN0702 lying below, 10 k from its gate to ground along column 1.
RING_XIAO_Z0 = 9.4
RB_BOARDS = {   # board: (face, x of column 1, x step per column, columns, z of row A, rows, name)
    "in": (RING_BOT, 4.27, 2.54, 5, 38.67, 11, "Input board"),
    "reg": (RING_BOT, -14.43, 2.54, 5, 38.67, 11, "Regulator board"),
    "drv": (RING_TOP, 12.7, -2.54, 12, 51.05, 8, "Driver board"),
}
RB_ROWS = "ABCDEFGHIJK"
RB_SLOTS = {"pwr": (-19.6, -18.4, 36.0), "out": (17.8, 19.2, 36.0)}   # through the card: 5 V and ground up; the ring's signal down
XIAO_PADS = {"D0": (8.0, 27.52), "5V": (-8.0, 27.52), "GND": (-8.0, 24.98)}   # card-local; 2.88 mm in from the USB end, 2.54 apart
RGBW_CAP_D, RGBW_CAP_L = 8.5, 11.5          # EEU-FR1A102B, 8 x 11.5 mm, with its sleeve


def rb_hole(h):
    """Card-local (x, z) of a ring-board hole such as "in:K1", and its face."""
    b, name = h.split(":")
    face, x1, dx, _, z_a, _, _ = RB_BOARDS[b]
    return x1 + dx * (int(name[1:]) - 1), z_a - 2.54 * RB_ROWS.index(name[0]), face


def rb_box(b):
    """A board's outline, card-local x0, x1, z0, z1: half a pitch round its outer holes."""
    face, x1, dx, cols, z_a, rows, _ = RB_BOARDS[b]
    xs = (x1, x1 + dx * (cols - 1))
    return min(xs) - 1.27, max(xs) + 1.27, z_a - 2.54 * (rows - 1) - 1.27, z_a + 1.27


# The parts: ref, kind, {pin: (hole, net)}, variants, what. Kinds and how they sit:
#   fuse    standing, its disc edge-on between its two leads
#   dstand  a 1N5819 standing, its body over pin "K" or "A" (the "body" key) and the other lead looped down
#   cap     an electrolytic standing, centred between its leads
#   reg     the R-78E standing, marking face toward the lens
#   dip     the 74HCT125 lying, pin 1 given, pins along the board's columns
#   cer     the 0.1 uF ceramic standing between its leads
#   res     a resistor lying flat between its leads, four holes apart
#   to92    the TN0702 lying flat on its back, leads in a row, its body toward the back wall
DIP_PIN_NET = {1: "GND", 2: "D0", 3: "DATA", 4: "GND", 5: "GND", 6: "GND", 7: "GND",
               8: "5V", 9: "5V", 10: "5V", 11: "5V", 12: "5V", 13: "5V", 14: "5V"}
DIP_PIN_NAME = {1: "1OE", 2: "1A", 3: "1Y", 4: "2OE", 5: "2A", 6: "2Y", 7: "GND",
                8: "3Y", 9: "3A", 10: "3OE", 11: "4Y", 12: "4A", 13: "4OE", 14: "VCC"}
BOTH = ("rgbw", "ww")
RB_PARTS = [
    ("F1", "fuse", {"IN": ("in:J1", "CBL"), "OUT": ("in:J3", "AC1")}, BOTH, "polyfuse"),
    ("D1", "dstand", {"K": ("in:H2", "12V"), "A": ("in:H3", "AC1"), "body": "K"}, BOTH, "1N5819"),
    ("D3", "dstand", {"K": ("in:H4", "AC1"), "A": ("in:H5", "GND"), "body": "A"}, BOTH, "1N5819"),
    ("D2", "dstand", {"K": ("in:F2", "12V"), "A": ("in:F3", "AC2"), "body": "K"}, BOTH, "1N5819"),
    ("D4", "dstand", {"K": ("in:F4", "AC2"), "A": ("in:F5", "GND"), "body": "A"}, BOTH, "1N5819"),
    ("C1", "cap", {"+": ("in:C2", "12V"), "-": ("in:C4", "GND")}, BOTH, "470 uF 25 V"),
    ("U1", "reg", {"VIN": ("reg:I5", "12V"), "GND": ("reg:I4", "GND"), "VOUT": ("reg:I3", "5V")}, BOTH, "R-78E5.0-1.0"),
    ("C3", "cap", {"+": ("reg:C3", "5V"), "-": ("reg:C4", "GND")}, ("rgbw",), "1000 uF 10 V"),
    ("U3", "dip", {f"{p}": (f"drv:{'A' if p > 7 else 'D'}{p - 5 if p > 7 else 10 - p}", DIP_PIN_NET[p]) for p in range(1, 15)},
     BOTH, "74HCT125"),
    ("C2", "cer", {"+": ("drv:A11", "5V"), "-": ("drv:B11", "GND")}, BOTH, "0.1 uF"),
    ("R1", "res", {"1": ("drv:E7", "DATA"), "2": ("drv:E3", "DIN")}, ("rgbw",), "330 ohm"),
    ("R2", "res", {"1": ("drv:E7", "DATA"), "2": ("drv:E3", "GATE")}, ("ww",), "100 ohm"),
    ("R3", "res", {"1": ("drv:E1", "GATE"), "2": ("drv:A1", "GND")}, ("ww",), "10 k"),
    ("Q1", "to92", {"D": ("drv:F3", "SW"), "G": ("drv:F4", "GATE"), "S": ("drv:F5", "GND")}, ("ww",), "TN0702"),
]
RB_RUNS = [   # (net, holes along the back, each next to the one before), variants
    ("CBL", ["in:K1", "in:J1"], BOTH),
    ("AC1", ["in:J3", "in:I3", "in:H3", "in:H4"], BOTH),
    ("AC2", ["in:G4", "in:F4", "in:F3"], BOTH),
    ("12V", ["in:G1", "in:G2", "in:H2"], BOTH),
    ("12V", ["in:G2", "in:F2", "in:E2", "in:D2", "in:C2"], BOTH),
    ("GND", ["in:K5", "in:J5", "in:I5", "in:H5", "in:G5", "in:F5", "in:E5", "in:D5", "in:C5", "in:C4"], BOTH),
    ("GND", ["in:C5", "in:B5", "in:A5"], BOTH),
    ("12V", ["in:E1", "in:E2"], ("ww",)),
    ("12V", ["reg:I5", "reg:H5", "reg:G5"], BOTH),
    ("GND", ["reg:I4", "reg:H4", "reg:G4", "reg:F4", "reg:E4", "reg:D4", "reg:C4", "reg:B4", "reg:A4", "reg:A5"], BOTH),
    ("5V", ["reg:I3", "reg:H3", "reg:G3", "reg:F3", "reg:E3"], BOTH),
    ("5V", ["reg:E3", "reg:D3", "reg:C3", "reg:B3", "reg:A3"], ("rgbw",)),
    ("5V", [f"drv:A{c}" for c in range(3, 13)] + ["drv:B12"], BOTH),                   # pins 8-14, the cap and the power wires
    ("GND", [f"drv:D{c}" for c in range(3, 7)], BOTH),                                  # pins 7-4
    ("GND", ["drv:D9", "drv:E9", "drv:F9", "drv:F8", "drv:F7", "drv:F6", "drv:E6", "drv:D6"], BOTH),   # pin 1 round to pin 4
    ("GND", ["drv:D9", "drv:D10", "drv:D11", "drv:C11", "drv:B11"], BOTH),
    ("GND", ["drv:D11", "drv:D12", "drv:C12"], BOTH),
    ("D0", ["drv:D8", "drv:E8"], BOTH),
    ("DATA", ["drv:D7", "drv:E7"], BOTH),
    ("DIN", ["drv:E3", "drv:E2"], ("rgbw",)),
    ("GATE", ["drv:E1", "drv:E2", "drv:E3", "drv:E4", "drv:F4"], ("ww",)),
    ("GND", ["drv:F5", "drv:F6"], ("ww",)),
    ("GND", ["drv:D3", "drv:D2", "drv:D1", "drv:C1", "drv:B1", "drv:A1"], ("ww",)),
    ("SW", ["drv:F3", "drv:F2"], ("ww",)),
]
# the wires: (key, net, colour, [from, waypoints..., to], variants, what). An end is a hole or one of the
# named ends below; a waypoint is (face, x, d, z) card-local, or ("slot", name, face) to pass through the
# card, or a head-frame point (x, y, z) for the ring end.
RB_ENDS = {   # off-board ends: what they are, and their net
    "cable+": "the cable's + wire", "cable-": "the cable's - wire",
    "xiao:D0": "XIAO D0", "xiao:5V": "XIAO 5V", "xiao:GND": "XIAO GND",
    "ring:5V": "ring 5V", "ring:GND": "ring GND", "ring:DIN": "ring DIN", "ring:+": "ring +", "ring:-": "ring -",
}
RB_END_NET = {"cable+": "CBL", "cable-": "AC2", "xiao:D0": "D0", "xiao:5V": "5V", "xiao:GND": "GND",
              "ring:5V": "5V", "ring:GND": "GND", "ring:DIN": "DIN", "ring:+": "12V", "ring:-": "SW"}
_B, _T = RING_BOT, RING_TOP
RB_WIRES = [
    ("cable_p", "CBL", "red", ["cable+", (_B, 1.2, 7.0, 9.0), (_B, 4.27, WIRE_D, 11.0), "in:K1"], BOTH,
     "the cable's + wire, from the gland"),
    ("cable_n", "AC2", "black", ["cable-", (_B, -1.2, 7.0, 9.5), (_B, 6.0, 8.0, 10.6), (_B, 17.3, 5.5, 11.0),
                                 (_B, 17.3, WIRE_D, 23.43), "in:G4"], BOTH,
     "the cable's - wire, round the board's right edge and in between D3 and D4"),
    ("v12_reg", "12V", "red", ["in:G1", "reg:G5"], BOTH, "12 V to the regulator board"),
    ("gnd_reg", "GND", "black", ["in:A5", (_B, 14.43, WIRE_D, 41.6), (_B, -4.27, WIRE_D, 41.6), "reg:A5"], BOTH,
     "ground to the regulator board, over the top of both boards"),
    ("v5_up", "5V", "red", ["reg:E2", (_B, -18.6, WIRE_D, 28.51), (_B, -18.6, WIRE_D, 34.6), ("slot", "pwr", -18.6),
                            (_T, -18.6, WIRE_D, 37.5), (_T, -17.0, WIRE_D, 51.05), "drv:A12"], BOTH,
     "5 V up through the card to the driver board"),
    ("gnd_up", "GND", "black", ["reg:E5", (_B, -2.6, WIRE_D, 28.51), (_B, -2.6, WIRE_D, 27.0), (_B, -19.4, WIRE_D, 27.0),
                                (_B, -19.4, WIRE_D, 34.6), ("slot", "pwr", -19.4), (_T, -19.4, WIRE_D, 37.5),
                                (_T, -17.6, WIRE_D, 43.43), "drv:D12"], BOTH,
     "ground up through the card to the driver board"),
    ("v5_xiao", "5V", "red", ["drv:B12", (_T, -17.4, WIRE_D, 48.51), (_T, -17.4, WIRE_D, 31.5), (_T, -8.0, XIAO_PAD_D + 0.4, 29.0),
                              "xiao:5V"], BOTH, "5 V down to the XIAO's 5V pad"),
    ("gnd_xiao", "GND", "black", ["drv:C12", (_T, -18.2, WIRE_D, 45.97), (_T, -18.2, WIRE_D, 30.0), (_T, -10.5, XIAO_PAD_D + 0.4, 25.0),
                                  "xiao:GND"], BOTH, "ground down to the XIAO's GND pad"),
    ("d0", "D0", "signal", ["xiao:D0", (_T, 8.0, 7.0, 29.5), (_T, 0.0, 8.8, 33.0), (_T, -5.08, 8.8, 38.0), "drv:E8"], BOTH,
     "the XIAO's D0 up to the driver board, arching over"),
    ("din", "DIN", "signal", ["drv:E2", (_T, 15.0, WIRE_D, 40.89), (_T, 18.5, WIRE_D, 38.0), ("slot", "out", 18.5),
                              (_B, 18.5, WIRE_D, 42.5), (2.5, RING_PADS_Y, SLED_TOP - 3.0), "ring:DIN"], ("rgbw",),
     "the ring's data, down through the card and up to the ring"),
    ("v5_ring", "5V", "red", ["reg:A3", (_B, -9.35, WIRE_D, 42.5), (0.0, RING_PADS_Y, SLED_TOP - 3.0), "ring:5V"], ("rgbw",),
     "5 V up to the ring"),
    ("gnd_ring", "GND", "black", ["reg:A4", (_B, -6.81, WIRE_D, 43.5), (-2.5, RING_PADS_Y, SLED_TOP - 3.0), "ring:GND"], ("rgbw",),
     "ground up to the ring"),
    ("v12_ring", "12V", "red", ["in:E1", (_B, 1.6, WIRE_D, 28.51), (_B, 1.6, WIRE_D, 43.0), (-1.25, RING_PADS_Y, SLED_TOP - 3.0),
                                "ring:+"], ("ww",), "12 V up to the ring's +"),
    ("sw_ring", "SW", "black", ["drv:F2", (_T, 15.0, WIRE_D, 38.35), (_T, 18.5, WIRE_D, 37.0), ("slot", "out", 18.5),
                                (_B, 18.5, WIRE_D, 42.5), (1.25, RING_PADS_Y, SLED_TOP - 3.0), "ring:-"], ("ww",),
     "the ring's -, from the MOSFET's drain, down through the card and up to the ring"),
]
# the wires are planned on the boards above: reg:E2 and reg:E5 take the power wires up, so they join the 5 V and
# ground runs too
RB_RUNS += [("5V", ["reg:E3", "reg:E2"], BOTH), ("GND", ["reg:E4", "reg:E5"], BOTH)]
RB_NET_NAMES = {"CBL": "cable +, before the fuse", "AC1": "cable +, fused", "AC2": "cable -", "12V": "12 V",
                "GND": "ground", "5V": "5 V", "D0": "XIAO data (3.3 V)", "DATA": "data, 5 V", "DIN": "ring data, after R1",
                "GATE": "MOSFET gate", "SW": "ring -, switched"}


def rb_in(v, variants):
    return v in variants


def rb_end_point(end):
    """A wire end in the head frame: a hole on a board, a XIAO pad, the gland, or a ring pad."""
    if ":" in end and end.split(":")[0] in RB_BOARDS:
        x, z, face = rb_hole(end)
        return _pt(face, x, WIRE_D + 0.05, z)          # the wire down at the hole; its end goes in
    if end.startswith("xiao:"):
        x, z = XIAO_PADS[end[5:]]
        return _pt(RING_TOP, x, XIAO_PAD_D, z)
    if end.startswith("cable"):
        return (1.2 if end == "cable+" else -1.2, 0.0, 4.6)
    x = {"ring:5V": RGBW_PAD_X["5v"], "ring:GND": RGBW_PAD_X["gnd"], "ring:DIN": RGBW_PAD_X["din"],
         "ring:+": WW_PAD_X["12v"], "ring:-": WW_PAD_X["sw"]}[end]
    return (x, RING_PADS_Y, RING_Z0 - 0.6)


def rb_wire_points(route):
    pts = []
    for w in route:
        if isinstance(w, str):
            pts.append(rb_end_point(w))
        elif w[0] == "slot":
            _, name, x = w
            z = RB_SLOTS[name][2]
            pts += [_pt(RING_BOT, x, 2.0, z), _pt(RING_TOP, x, 2.0, z)] if pts and pts[-1][1] < CARD_Y0 else \
                   [_pt(RING_TOP, x, 2.0, z), _pt(RING_BOT, x, 2.0, z)]
        elif len(w) == 4:
            face, x, d, z = w
            pts.append(_pt(face, x, d, z))
        else:
            pts.append(w)
    return pts


def rb_footprints(v):
    """Each part's outline on its board, card-local (x0, x1, z0, z1), and the holes it owns."""
    out = []
    for ref, kind, pins, variants, _ in RB_PARTS:
        if v not in variants:
            continue
        hs = [p[0] for k, p in pins.items() if k != "body"]
        xz = [rb_hole(h)[:2] for h in hs]
        xs, zs = [p[0] for p in xz], [p[1] for p in xz]
        xc, zc = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
        if kind == "fuse":
            box_ = (xc - FUSE_W / 2, xc + FUSE_W / 2, zc - FUSE_T / 2, zc + FUSE_T / 2)
        elif kind == "dstand":
            bx, bz, _ = rb_hole(pins[pins["body"]][0])
            box_ = (bx - DO41_D / 2, bx + DO41_D / 2, bz - DO41_D / 2, bz + DO41_D / 2)
        elif kind == "cap":
            r = (CBULK_D if ref == "C1" else RGBW_CAP_D) / 2
            box_ = (xc - r, xc + r, zc - r, zc + r)
        elif kind == "reg":
            box_ = (xc - REG_L / 2, xc + REG_L / 2, zc - (REG_W - REG_PIN_IN), zc + REG_PIN_IN)
        elif kind == "dip":
            box_ = (xc - DIP_L / 2, xc + DIP_L / 2, zc - DIP_W / 2, zc + DIP_W / 2)
        elif kind == "cer":
            box_ = (xc - 1.25, xc + 1.25, zc - 2.1, zc + 2.1)
        elif kind == "res":
            if max(zs) - min(zs) > max(xs) - min(xs):
                box_ = (xc - RES_D / 2, xc + RES_D / 2, zc - RES_L / 2, zc + RES_L / 2)
            else:
                box_ = (xc - RES_L / 2, xc + RES_L / 2, zc - RES_D / 2, zc + RES_D / 2)
        elif kind == "to92":
            box_ = (xc - TO92_W / 2, xc + TO92_W / 2, zc - 1.0 - TO92_H, zc - 1.0)
        out.append((ref, kind, box_, hs))
    return out


def rb_layout_check():
    """For each ring: no hole used twice or hidden under a part, every run steps from hole to next hole,
    every hole on one net, every net one connected piece and no two nets joined."""
    bad = []
    for v in BOTH:
        net_at, use = {}, {}

        def put(h, net, what):
            if net_at.setdefault(h, net) != net:
                bad.append(f"[{v}] {h}: {net_at[h]} and {net} ({what})")

        def occupy(h, what):
            if h in use:
                bad.append(f"[{v}] hole {h}: {use[h]} and {what}")
            use[h] = what
        for ref, kind, pins, variants, _ in RB_PARTS:
            if v in variants:
                for k, p in pins.items():
                    if k != "body":
                        put(p[0], p[1], f"{ref} {k}")
                        occupy(p[0], f"{ref} {k}")
        ends = {}
        for key, net, _, route, variants, _ in RB_WIRES:
            if v not in variants:
                continue
            for e in (route[0], route[-1]):
                if e.split(":")[0] in RB_BOARDS:
                    put(e, net, f"wire {key}")
                    occupy(e, f"wire {key}")
                else:
                    if RB_END_NET[e] != net:
                        bad.append(f"[{v}] wire {key}: {e} is {RB_END_NET[e]}, not {net}")
                    ends[e] = net
        parent = {}

        def find(n):
            parent.setdefault(n, n)
            while parent[n] != n:
                n = parent[n]
            return n

        def join(a, b):
            parent[find(a)] = find(b)
        for net, hs, variants in RB_RUNS:
            if v not in variants:
                continue
            for a, b in zip(hs, hs[1:]):
                (xa, za, _), (xb, zb, _) = rb_hole(a), rb_hole(b)
                if a.split(":")[0] != b.split(":")[0] or abs(math.hypot(xa - xb, za - zb) - 2.54) > 0.01:
                    bad.append(f"[{v}] run {a}-{b} isn't between neighbouring holes")
                join(a, b)
            for h in hs:
                put(h, net, f"{net} run")
        for key, net, _, route, variants, _ in RB_WIRES:
            if v in variants:
                join(route[0], route[-1])
        for ref, kind, box_, own in rb_footprints(v):
            x0, x1, z0, z1 = box_
            board = own[0].split(":")[0]
            for h, what in use.items():
                if h.split(":")[0] != board or h in own:
                    continue
                x, z, _ = rb_hole(h)
                if kind == "cap":
                    hit = math.hypot(x - (x0 + x1) / 2, z - (z0 + z1) / 2) < (x1 - x0) / 2 + 0.4
                else:
                    hit = x0 - 0.4 < x < x1 + 0.4 and z0 - 0.4 < z < z1 + 0.4
                if hit:
                    bad.append(f"[{v}] hole {h} ({what}) is under {ref}")
        nodes = dict(net_at, **ends)
        for net in sorted(set(nodes.values())):
            pieces = {find(n) for n, m in nodes.items() if m == net}
            if len(pieces) > 1:
                bad.append(f"[{v}] {net} is in {len(pieces)} separate pieces")
        for root in {find(n) for n in nodes}:
            nets = {m for n, m in nodes.items() if find(n) == root}
            if len(nets) > 1:
                bad.append(f"[{v}] nets {sorted(nets)} are joined")
        need = {"rgbw": ["cable+", "cable-", "xiao:D0", "xiao:5V", "xiao:GND", "ring:5V", "ring:GND", "ring:DIN"],
                "ww": ["cable+", "cable-", "xiao:D0", "xiao:5V", "xiao:GND", "ring:+", "ring:-"]}[v]
        bad += [f"[{v}] nothing wired to {e}" for e in need if e not in ends]
    return bad


def xiao_pcb():                     # Seeed XIAO ESP32-C6, taped to the card, antenna end toward the back
    return _on(_xiao(0.0, RING_XIAO_Z0)[0], RING_TOP)


def xiao_metal():
    return _on(_xiao(0.0, RING_XIAO_Z0)[1], RING_TOP)


def xiao_antenna():
    return _on(_xiao(0.0, RING_XIAO_Z0)[2], RING_TOP)


def _rb_pcb(b):
    x0, x1, z0, z1 = rb_box(b)
    return _on(_perf(x0, x1, z0, z1), RB_BOARDS[b][0])


def ringdrv_pcb():                  # driver board: level shifter, and the WW ring's MOSFET
    return _rb_pcb("drv")


def buck5_pcb():                    # regulator board, card underside
    return _rb_pcb("reg")


def inboard_pcb():                  # input board: polyfuse, bridge, 470 uF; card underside
    return _rb_pcb("in")


def _rb_part(ref, kind, box_, own):
    """One part's solid, card-local, from its outline on the board."""
    x0, x1, z0, z1 = box_
    xc, zc = (x0 + x1) / 2, (z0 + z1) / 2
    if kind == "fuse":
        return _blk(x0, x1, z0, z1, PERF_TOP + 0.5, PERF_TOP + FUSE_H)
    if kind == "dstand":
        return _blk(x0, x1, z0, z1, PERF_TOP + 0.5, PERF_TOP + 0.5 + DO41_L + 1.8)    # body, and its lead's loop on top
    if kind == "cap":
        d, l = (CBULK_D, CBULK_L) if ref == "C1" else (RGBW_CAP_D, RGBW_CAP_L)
        return Manifold.cylinder(l, d / 2, circular_segments=32).rotate((-90, 0, 0)).translate((xc, PERF_TOP, zc))
    if kind == "reg":
        return _blk(x0, x1, z0, z1, PERF_TOP, PERF_TOP + REG_H)
    if kind == "dip":
        return _dip(xc - DIP_L / 2, zc - DIP_LEADS / 2, False)
    if kind == "cer":
        return _blk(x0, x1, z0, z1, PERF_TOP + 0.4, PERF_TOP + 0.4 + SMALL_H)
    if kind == "res":
        return _blk(x0, x1, z0, z1, PERF_TOP + 0.4, PERF_TOP + 0.4 + RES_D)
    if kind == "to92":
        return _blk(x0, x1, z0, z1, PERF_TOP + 0.3, PERF_TOP + 0.3 + TO92_T)


def _rb_parts(refs, v):
    by_face = {}
    for ref, kind, box_, own in rb_footprints(v):
        if ref in refs:
            face = RB_BOARDS[own[0].split(":")[0]][0]
            by_face.setdefault(face, []).append(_rb_part(ref, kind, box_, own))
    return Manifold.batch_boolean([_on(Manifold.batch_boolean(ms, OpType.Add), f) for f, ms in by_face.items()], OpType.Add)


def ringdrv_parts():
    return _rb_parts({"U3", "C2"}, "rgbw")


def rgbw_drv_parts():
    return _rb_parts({"R1"}, "rgbw")


def ww_drv_parts():
    return _rb_parts({"R2", "R3", "Q1"}, "ww")


def buck5_parts():                  # the R-78E standing in I3-I5
    return _rb_parts({"U1"}, "rgbw")


def rgbw_cap():                     # the RGBW ring's 1000 uF, standing on the regulator board
    return _rb_parts({"C3"}, "rgbw")


def inboard_parts():
    return _rb_parts({"F1", "D1", "D2", "D3", "D4", "C1"}, "rgbw")


# --- wiring
def wire(pts, r=0.6, seg=12):
    balls = [Manifold.sphere(r, seg).translate(p) for p in pts]
    return Manifold.batch_boolean([Manifold.batch_hull([a, b]) for a, b in zip(balls, balls[1:])], OpType.Add)


def rb_wires(colour, v):
    ms = [wire(rb_wire_points(route)) for key, net, c, route, variants, _ in RB_WIRES
          if c == colour and variants == (BOTH if v == "both" else (v,))]
    return Manifold.batch_boolean(ms, OpType.Add)


def wires_red():
    return rb_wires("red", "both")


def wires_black():
    return rb_wires("black", "both")


def wires_signal():
    return rb_wires("signal", "both")


def rgbw_red():
    return rb_wires("red", "rgbw")


def rgbw_black():
    return rb_wires("black", "rgbw")


def rgbw_signal():
    return rb_wires("signal", "rgbw")


def ww_red():
    return rb_wires("red", "ww")


def ww_black():
    return rb_wires("black", "ww")


# ================================================================= pixel insert
# 12 mm bullet pixels (WS2811, 12 V) clip into a printed bracket. A bullet is ~37 mm from dome
# to tail, too long to sit above the ring sled's centre card, so the pixel sled moves the card
# to a chord near the top (+Y) with all the boards stacked on its far face, and the pixels hang
# down through the rest of the tube. The boards are the same as the ring insert's.
PX_CARD_Y0, PX_CARD_Y1 = 11.0, 13.0
PX_FRONT = SEAT_Z - 18.0                    # 87: bracket panel front face; the pixel flanges sit on it. Domes end
                                            # ~11 mm behind the lens so the frost blends them
PX_PANEL_T = 1.5                            # bullets clip into a 12 mm hole in material up to 1.5 mm thick
PX_SLED_TOP = PX_FRONT - PX_PANEL_T         # the bracket sits on the top edge of the pixel sled's card
PX_HOLE_D = 12.0                            # bullets are sold for a 12 mm hole; on a P2S 12.3 mm printed too loose, and 11.3 and 11.8 mm too tight
PX_BODY_R, PX_BODY_L = 5.5, 30.0            # body behind the flange: 11 mm, so it passes the hole (vendor: 30 mm body, 37 overall)
PX_FLANGE_R, PX_FLANGE_T = 7.25, 1.5
PX_DOME_R, PX_DOME_TOP = 5.5, PX_FRONT + 7.0
PX_TAIL_Z = PX_FRONT - PX_BODY_L
# rows of three and two, set toward -Y so the bodies hanging behind the panel stay clear of the card at +Y:
# 4.25 mm between the top row's bodies and the card, room for the bullets' spring clips and some play
PX_ROW_Y = (1.25, -13.75)
PX_POS = [(15.0, PX_ROW_Y[0]), (0.0, PX_ROW_Y[0]), (-15.0, PX_ROW_Y[0]), (-7.5, PX_ROW_Y[1]), (7.5, PX_ROW_Y[1])]   # in chain order
PX_LINK_Z = PX_TAIL_Z - 4.0                 # the cable links between pixels run under the tails
PX_FEED = [(PX_POS[0][0], PX_POS[0][1], PX_TAIL_Z - 0.5), (PX_POS[0][0], PX_POS[0][1], PX_LINK_Z),   # out of the first tail,
           (16.0, 6.8, PX_LINK_Z - 1.0), (16.0, 6.8, 21.6)]   # and back under the card to where its conductors split off
# The sled is just a card now: the tube was cut off the first print. Rails along its two edges, on
# the pixel side, ride the bore. Its top end is an arrow: two prongs go up through a slot in the bracket's
# panel and snap over its front face, so the bracket and card go in and out as one piece and the bracket
# only sits one way. Slits free the prongs 10 mm down into the card, so each flexes 0.5 mm in at about
# 1 % strain. To let go, pinch the two tips together from the front.
PX_RAIL_Y0 = PX_CARD_Y0 - 3.0              # the rails' inner edge
PX_CLIP_W = 6.0                            # the arrow's width through the panel
PX_CLIP_GAP, PX_CLIP_SLIT = 2.0, 1.0       # between the two prongs, and the slit outside each
PX_CLIP_BARB, PX_CLIP_LEAD = 0.8, 1.3      # how far each barb stands out, and its 45 degree lead-in
PX_CLIP_FLEX = 10.0                        # how far the slits run down into the card below the panel
PX_CLIP_CLR = 0.3                          # slot clearance each side
PX_CLIP_CATCH = PX_FRONT + 0.15            # the barbs' flat undersides, just off the panel's front face
assert PX_CLIP_GAP / 2 > PX_CLIP_BARB - PX_CLIP_CLR + 0.3, "the prongs can't flex in far enough"
assert PX_CLIP_W / 2 + PX_CLIP_BARB - PX_CLIP_LEAD > PX_CLIP_GAP / 2 + 1.0, "the prong tips would be too thin"
# one whole 2 x 1.5 in perfboard (ElectroCookie's mini board) on the card, from just off the back wall.
# Before the body got longer it reached past the bracket's panel into a hood on the bracket; now it
# ends about 30 mm short of the panel, and that room above it is for wire and WAGOs.
PX_BOARD_W, PX_BOARD_L = 38.1, 50.8
PX_BOARD_Z0 = BACK_T + 0.5                  # its bottom end, just off the body's back wall
PX_BOARD_Z1 = PX_BOARD_Z0 + PX_BOARD_L      # 55.3
assert PX_BOARD_Z1 + 5.0 < PX_SLED_TOP - PX_CLIP_FLEX, "the board would reach the clip's slits"


def pixel_sled():
    """A card standing on the back wall between the pixels and the bore, with rails along its edges
    that ride the bore. The boards are on its far face, the wires under them come through four roomy
    holes, and the pixel bracket sits on its top edge with the arrow snapped through its panel.
    Print flat, board face down."""
    y0, y1 = PX_CARD_Y0, PX_CARD_Y1
    card = box(-30, y0, BACK_T, 30, y1, PX_SLED_TOP) ^ Manifold.cylinder(PX_SLED_TOP, TUBE_RO, circular_segments=SEG)
    rails = ring(TUBE_RO, TUBE_RI, BACK_T, PX_SLED_TOP) ^ box(-30, PX_RAIL_Y0, BACK_T, 30, y0 + 0.01, PX_SLED_TOP)
    g, w, zb = PX_CLIP_GAP / 2, PX_CLIP_W / 2, PX_SLED_TOP - PX_CLIP_FLEX

    def slit(xc, r):                # round-bottomed, open at the card's top edge
        return through_y(CrossSection.batch_hull([CrossSection.circle(r, 24).translate((xc, z))
                                                  for z in (zb + r, PX_SLED_TOP + 2)]), y0 - 1, y1 + 1)

    def hole(hs, r=PX_CARD_HOLE_R, c=0.8):      # one hole round a group of wires, chamfered on the pixel side
        def cs(rr):
            return CrossSection.batch_hull([CrossSection.circle(rr, 32).translate(px_hole(h)) for h in hs])
        cone = Manifold.batch_hull([through_y(cs(r), y0 + c, y0 + c + 0.01), through_y(cs(r + c + 1), y0 - 1.01, y0 - 1)])
        return through_y(cs(r), y0 - 1, y1 + 1) + cone

    cuts = [slit(0.0, g), slit(w + PX_CLIP_SLIT / 2, PX_CLIP_SLIT / 2), slit(-w - PX_CLIP_SLIT / 2, PX_CLIP_SLIT / 2)]
    cuts += [hole(hs) for hs in PX_CARD_HOLES]
    m = Manifold.batch_boolean([card + rails] + cuts, OpType.Subtract)
    b, zc = PX_CLIP_BARB, PX_CLIP_CATCH
    prong = through_y(poly([(g, PX_SLED_TOP - 1), (w, PX_SLED_TOP - 1), (w, zc), (w + b, zc),
                            (w + b - PX_CLIP_LEAD, zc + PX_CLIP_LEAD), (g, zc + PX_CLIP_LEAD)]), y0, y1)
    return m + prong + prong.mirror((1, 0, 0))


def pixel_bracket():
    """Panel with five 12 mm clip holes and white walls up to the lens, and a slot through it by the
    edge for the arrow on the sled's card. Print panel-down."""
    panel = ring(TUBE_RO, 0, PX_SLED_TOP, PX_FRONT)
    wall = ring(TUBE_RO, TUBE_RI, PX_FRONT - 0.01, CARRIER_TOP)
    holes = [Manifold.cylinder(PX_PANEL_T + 2, PX_HOLE_D / 2, circular_segments=64).translate((x, y, PX_SLED_TOP - 1))
             for x, y in PX_POS]
    c = PX_CLIP_CLR
    slot = box(-PX_CLIP_W / 2 - c, PX_CARD_Y0 - c, PX_SLED_TOP - 1, PX_CLIP_W / 2 + c, PX_CARD_Y1 + c, PX_FRONT + 1)
    return Manifold.batch_boolean([panel + wall] + holes + [slot, foot_chamfer(TUBE_RO, PX_SLED_TOP)], OpType.Subtract)


def pixel_bodies():                 # body (through the hole) + flange on the panel
    parts = []
    for x, y in PX_POS:
        parts += [Manifold.cylinder(PX_BODY_L, PX_BODY_R, circular_segments=48).translate((x, y, PX_TAIL_Z)),
                  Manifold.cylinder(PX_FLANGE_T, PX_FLANGE_R, circular_segments=48).translate((x, y, PX_FRONT))]
    return Manifold.batch_boolean(parts, OpType.Add)


def pixel_domes():                  # the diffused domes that light up
    z0 = PX_FRONT + PX_FLANGE_T
    parts = []
    for x, y in PX_POS:
        cyl = Manifold.cylinder(2.0, PX_DOME_R, circular_segments=48).translate((x, y, z0))
        cap = Manifold.sphere(1.0, 48).scale((PX_DOME_R, PX_DOME_R, PX_DOME_TOP - z0 - 2.0))
        cap = cap.trim_by_plane((0, 0, 1), 0.0).translate((x, y, z0 + 2.0))
        parts += [cyl, cap]
    return Manifold.batch_boolean(parts, OpType.Add)


def pixel_cables():                 # the string's own cable: short links between tails, and the feed
    links = [wire([(x1, y1, PX_TAIL_Z - 0.5), (x1, y1, PX_LINK_Z), (x2, y2, PX_LINK_Z), (x2, y2, PX_TAIL_Z - 0.5)], r=1.5)
             for (x1, y1), (x2, y2) in zip(PX_POS, PX_POS[1:])]
    return Manifold.batch_boolean(links + [wire(PX_FEED, r=1.5)], OpType.Add)


# boards: one ElectroCookie 2 x 1.5 in board on the card's +Y face, the side away from the pixels.
# Its holes are in 17 columns along the sled and rows A..J across it, and on its back every column's
# A-E holes are joined into one strip and its F-J holes into another: 34 strips of five, like a
# breadboard. So the layout is hole by hole (PX_LEADS, PX_AXIAL, PX_BUSES, PX_WIRES, PX_BELOW, each
# with the net it carries), and px_layout_check() makes sure no strip carries two nets and every net
# is one connected piece. Seen from the component side with column 1 (the end toward the lens) on the left, row J is
# at the top (-X) and column 17 at the right, by the back wall. No strip needs cutting.
# The XIAO isn't on the board: it goes somewhere among the pixels (not placed yet), and its three
# wires (5 V, ground, D0) come up through the card into the board from below.
#   - The R-78E stands in E3-E5, marking toward row A, so its body leans over the centre gap: the
#     board's middle is where the bore leaves the most height.
#   - The 74HCT125 straddles the centre gap in columns 11-17, notch toward column 17.
#   - The 470 uF capacitor lies over the bottom half of columns 10-17, its leads in columns 7 and 9.
#   - The bridge's four 1N5819s lie in rows G, H and J of columns 1-9 (row F stays clear beside the
#     regulator); R1 lies along the board's top edge.
#   - Columns 7, 8 and 9 (bottom half) are the ground, 5 V and 12 V strips.
#   - The polyfuse stands in G1-G2, between the cable's + (column 2 top, which comes up into I2) and the
#     bridge's input (column 1 top). At its datasheet height (13.7 mm from its kinks) the model has it
#     through the body's bore, but a dry fit (sled in the body) went in: the model is short of
#     the real room by 4-5 mm there, cause unknown. checks() still flags it.
PX_FACE = (PX_CARD_Y1, 1)
PX_ROWS = "ABCDEFGHIJ"
PX_CAP_D, PX_CAP_L = 8.5, 20.5               # EEU-FR1E471L is 8 x 20 mm; with its sleeve. A 10 mm one won't clear the bore here
PX_CAP_X, PX_CAP_Z = 8.5, 7.0                # lying over rows B-D, its leads at the column-10 end
PX_DIP_Z = 7.55                              # its pins land on columns 17..11
PX_REG_PINS = ("E3", "E4", "E5")             # R-78E standing: +Vin, GND, +5 V out
PX_C01 = (5.05, 7.65, 31.7, 35.7)            # 0.1 uF ceramic standing in D7-D8
DO41_L, DO41_D = 5.2, 2.7                    # 1N5819 body
PX_FUSE_HOLES = ("G2", "G1")                 # polyfuse standing: cable + side, bridge side
RES_L = 6.3                                  # 1/4 W resistor body (RES_D across)


def px_hole(h):
    """Card-local (x, z) of a hole such as "J16"."""
    i, c = PX_ROWS.index(h[0]), int(h[1:])
    x = 3.81 + 2.54 * (4 - i) if i < 5 else -(3.81 + 2.54 * (i - 5))
    return x, PX_BOARD_Z1 - 5.08 - 2.54 * (c - 1)


def px_strip(h):
    return int(h[1:]), ("top" if h[0] in "FGHIJ" else "bottom")


def _px_reg_box():
    """The standing R-78E's footprint, x0, x1, z0, z1: marking face toward row A (+x), 2.0 mm in front of
    its pins, so the body reaches back over the centre gap; pin 1 (+Vin) at the column-1 end."""
    (xp, z1), (_, z3) = px_hole(PX_REG_PINS[0]), px_hole(PX_REG_PINS[2])
    x1 = xp + REG_PIN_IN
    ze = z1 + REG_PIN1_END
    return x1 - REG_W, x1, ze - REG_L, ze


PX_REG = _px_reg_box()                        # about (-2.69, 5.81, 36.75, 48.35)


# 74HCT125 (notch toward column 17): gate 1 shifts the data. Gate 2's input and enable are grounded,
# so its output sits low on the same ground bus; gates 3 and 4 are tied to 5 V, enable included, so
# their outputs are off and can share the 5 V bus.
PX_DIP_HOLES = {1: "F17", 2: "F16", 3: "F15", 4: "F14", 5: "F13", 6: "F12", 7: "F11",
                8: "E11", 9: "E12", 10: "E13", 11: "E14", 12: "E15", 13: "E16", 14: "E17"}
PX_DIP_PINS = {1: ("GND", "1OE"), 2: ("D0", "1A"), 3: ("DATA", "1Y"), 4: ("GND", "2OE"), 5: ("GND", "2A"),
               6: ("GND", "2Y"), 7: ("GND", "GND"), 8: ("5V", "3Y"), 9: ("5V", "3A"), 10: ("5V", "3OE"),
               11: ("5V", "4Y"), 12: ("5V", "4A"), 13: ("5V", "4OE"), 14: ("5V", "VCC")}
# the bridge (AC1 = column 2, + = column 5, - = column 6, AC2 = column 9, all top half) and R1, lying
# flat: ref, from, to, band (cathode) end. R1's body sits in the margin past row J.
PX_AXIAL = [("D1", "J1", "J5", "J5"), ("D3", "H6", "H1", "H1"), ("D2", "G9", "G5", "G5"), ("D4", "J6", "J9", "J9"),
            ("R1", "J15", "J10", None)]
PX_AXIAL_NETS = {"J1": "AC1", "J5": "12V", "H6": "GND", "H1": "AC1", "G9": "AC2", "G5": "12V", "J6": "GND", "J9": "AC2",
                 "J15": "DATA", "J10": "DIN"}
PX_LEADS = [(h, PX_DIP_PINS[p][0], f"74HCT125 pin {p} ({PX_DIP_PINS[p][1]})") for p, h in PX_DIP_HOLES.items()] + [
    ("E3", "12V", "R-78E pin 1, +Vin"), ("E4", "GND", "R-78E pin 2, GND"), ("E5", "5V", "R-78E pin 3, +5 V out"),
    ("D9", "12V", "470 uF +"), ("B7", "GND", "470 uF - (sleeved lead)"),
    ("D7", "GND", "0.1 uF"), ("D8", "5V", "0.1 uF"),
    (PX_FUSE_HOLES[0], "CBL", "polyfuse, cable side"), (PX_FUSE_HOLES[1], "AC1", "polyfuse, bridge side"),
] + [(h, PX_AXIAL_NETS[h], f"{ref} {'cathode' if h == band else ('anode' if band else 'lead')}")
     for ref, a, b, band in PX_AXIAL for h in (a, b)]
PX_BUSES = [("GND", ["G11", "G12", "G13", "G14"]),                         # bare wire, soldered at each hole
            ("5V", ["A8", "A11", "A12", "A13", "A14", "A15", "A16", "A17"])]  # insulated from A8 to A11, bare after
PX_WIRES = [  # insulated wires on the component side: net, from, to
    ("12V", "A3", "C9"), ("GND", "A4", "A7"), ("5V", "A5", "C8"), ("GND", "E7", "H11"), ("GND", "H17", "H14"),
    ("12V", "F5", "E9"), ("GND", "I6", "I11"),
]
PX_BELOW = [  # conductors that come up through the card into a hole: net, hole, what
    ("CBL", "I2", "cable +"), ("AC2", "H9", "cable -"),
    ("12V", "A9", "pixel +12 V"), ("GND", "J11", "pixel ground"), ("DIN", "I10", "pixel data"),
    ("5V", "B8", "XIAO 5V"), ("GND", "J17", "XIAO GND"), ("D0", "J16", "XIAO D0"),
]
# The wires under the board are pushed up from the pixel side through the card into the board's holes
# once the board is taped on. Each group of them gets one 6 mm hole (the first print's 2.6 mm
# ones were cut out by hand), chamfered on the pixel side, so a wire only has to find the board's hole.
PX_CARD_HOLE_R = 3.0
PX_CARD_HOLES = [("I2",), ("H9", "I10", "J11"), ("A9", "B8"), ("J16", "J17")]
assert sorted(h for g in PX_CARD_HOLES for h in g) == sorted(h for _, h, _ in PX_BELOW), "a wire under the board has no card hole"


def _axial_box(a, b, w):
    (xa, za), (xb, zb) = px_hole(a), px_hole(b)
    return min(xa, xb) - w / 2, max(xa, xb) + w / 2, min(za, zb), max(za, zb)


PX_FOOTPRINTS = [  # parts lying on the board: name, (x0, x1, z0, z1), holes of their own
    ("R-78E", PX_REG, PX_REG_PINS),
    ("470 uF", (PX_CAP_X - 3.6, PX_CAP_X + 3.6, PX_CAP_Z, PX_CAP_Z + PX_CAP_L), ()),   # where it's under 2 mm off the board
    ("0.1 uF", PX_C01, ("D7", "D8")),
    ("74HCT125", (-DIP_W / 2, DIP_W / 2, PX_DIP_Z, PX_DIP_Z + DIP_L), ()),
] + [(ref, _axial_box(a, b, DO41_D), (a, b)) for ref, a, b, band in PX_AXIAL if band] + [
    ("polyfuse", (lambda x, za, zb: (x - FUSE_T / 2, x + FUSE_T / 2, (za + zb) / 2 - FUSE_W / 2, (za + zb) / 2 + FUSE_W / 2))(
        px_hole(PX_FUSE_HOLES[0])[0], px_hole(PX_FUSE_HOLES[0])[1], px_hole(PX_FUSE_HOLES[1])[1]), PX_FUSE_HOLES)]


def px_layout_check():
    """The board's wiring, strip by strip: no hole used twice or hidden under a part, no strip
    carrying two nets, and every net one connected piece."""
    bad, uses = [], {}

    def use(h, net, what):
        if h in uses:
            bad.append(f"hole {h}: {uses[h][1]} and {what}")
        uses[h] = (net, what)
    for h, net, what in PX_LEADS:
        use(h, net, what)
    for net, holes in PX_BUSES:
        for h in holes:
            use(h, net, f"{net} bus")
    for net, a, b in PX_WIRES:
        for h in (a, b):
            use(h, net, f"{net} wire {a}-{b}")
    for net, h, what in PX_BELOW:
        use(h, net, what)
    for h, (net, what) in uses.items():
        x, z = px_hole(h)
        for name, (x0, x1, z0, z1), own in PX_FOOTPRINTS:
            if h not in own and x0 - 0.6 < x < x1 + 0.6 and z0 - 0.6 < z < z1 + 0.6:
                bad.append(f"hole {h} ({what}) is under the {name}")
    node_net = {}
    for h, (net, what) in uses.items():
        s = px_strip(h)
        if node_net.setdefault(s, net) != net:
            bad.append(f"strip {s[1]} of column {s[0]} carries {node_net[s]} and {net}")
    parent = {n: n for n in node_net}

    def find(n):
        while parent[n] != n:
            n = parent[n]
        return n
    links = [(px_strip(a), px_strip(b)) for _, a, b in PX_WIRES] + \
            [(px_strip(hs[0]), px_strip(h)) for _, hs in PX_BUSES for h in hs[1:]]
    for a, b in links:
        parent[find(a)] = find(b)
    for net in sorted(set(node_net.values())):
        pieces = {find(n) for n, v in node_net.items() if v == net}
        if len(pieces) > 1:
            bad.append(f"{net} is in {len(pieces)} separate pieces")
    for root in {find(n) for n in node_net}:
        nets = {v for n, v in node_net.items() if find(n) == root}
        if len(nets) > 1:
            bad.append(f"nets {sorted(nets)} are joined")
    return bad


def _top(h, d=WIRE_D):                      # card-local point over a hole, for a wire lying on the board
    x, z = px_hole(h)
    return x, d, z


def px_board():
    return _on(_blk(-PX_BOARD_W / 2, PX_BOARD_W / 2, PX_BOARD_Z0, PX_BOARD_Z1, PERF_GAP, PERF_TOP), PX_FACE)


def px_drv_parts():                 # the 74HCT125 across the centre gap
    return _on(_dip(-DIP_LEADS / 2, PX_DIP_Z, True), PX_FACE)


def px_buck5_parts():               # the R-78E standing in E3-E5, marking toward row A
    x0, x1, z0, z1 = PX_REG
    return _on(_blk(x0, x1, z0, z1, PERF_TOP, PERF_TOP + REG_H), PX_FACE)


def px_inboard_parts():             # the 470 uF lying over rows B-D, and the 0.1 uF standing in D7-D8
    cap = Manifold.cylinder(PX_CAP_L, PX_CAP_D / 2, circular_segments=32).translate((PX_CAP_X, PERF_TOP + PX_CAP_D / 2, PX_CAP_Z))
    x0, x1, z0, z1 = PX_C01
    return _on(cap + _blk(x0, x1, z0, z1, PERF_TOP + 0.4, PERF_TOP + 0.4 + SMALL_H), PX_FACE)


PX_R1_X = -16.4                     # R1's body, in the margin past row J


def px_axial_geom(ref, a, b):
    """(body end toward a, body end toward b, radius, [lead to a, lead to b]) of a lying axial part, card-local."""
    (xa, za), (xb, zb) = px_hole(a), px_hole(b)
    res = ref.startswith("R")
    blen, r = (RES_L, RES_D / 2) if res else (DO41_L, DO41_D / 2)
    x = PX_R1_X if res else xa
    zc, sgn = (za + zb) / 2, (1 if zb > za else -1)
    d = PERF_TOP + 0.4 + r
    p0, p1 = (x, d, zc - sgn * blen / 2), (x, d, zc + sgn * blen / 2)
    legs = [[end, (x, d, ze)] + ([(xe, d, ze)] if res else []) + [_top(h, PERF_TOP + 0.3)]
            for end, (xe, ze), h in ((p0, (xa, za), a), (p1, (xb, zb), b))]
    return p0, p1, r, legs


def px_bridge_parts():              # the four 1N5819s and R1, lying flat
    ms = []
    for ref, a, b, band in PX_AXIAL:
        p0, p1, r, legs = px_axial_geom(ref, a, b)
        ms.append(Manifold.cylinder(abs(p1[2] - p0[2]), r, circular_segments=24).translate((p0[0], p0[1], min(p0[2], p1[2]))))
        ms += [wire(leg, r=0.3) for leg in legs]
    return _on(Manifold.batch_boolean(ms, OpType.Add), PX_FACE)


def px_routes():
    """Component-side wire paths, card-local (x, d, z), keyed by (net, from, to): the PX_WIRES, the 5 V
    bus's insulated run and the 470 uF's two leads. The build guide draws these same paths."""
    hc = PERF_TOP + PX_CAP_D / 2
    cz = PX_CAP_Z + PX_CAP_L
    return {
        ("12V", "A3", "C9"): [_top("A3"), (16.8, WIRE_D, 44.5), (16.8, WIRE_D, 31.0), (10.6, WIRE_D, 30.7), _top("C9")],
        ("GND", "A4", "A7"): [_top("A4"), (15.4, WIRE_D, 41.4), (15.4, WIRE_D, 36.2), _top("A7")],
        ("5V", "A5", "C8"): [_top("A5"), (12.7, WIRE_D, 38.8), (12.7, WIRE_D, 33.4), (10.2, WIRE_D, 32.9), _top("C8")],
        ("GND", "E7", "H11"): [_top("E7"), (1.6, WIRE_D + 0.8, 33.0), (1.6, WIRE_D + 0.8, 29.0), (1.6, 9.4, 27.8),
                               (1.6, 9.4, 26.4), (-3.0, 9.4, 25.2), (-6.6, 5.0, 24.9), _top("H11")],
        ("GND", "H17", "H14"): [_top("H17"), (-8.89, WIRE_D + 1.2, 11.0), (-8.89, WIRE_D + 1.2, 16.2), _top("H14")],
        ("12V", "F5", "E9"): [_top("F5"), (-3.81, WIRE_D, 31.8), (-1.4, WIRE_D, 31.0), (2.2, WIRE_D, 30.3), _top("E9")],
        ("GND", "I6", "I11"): [_top("I6"), (-10.16, WIRE_D, 36.2), (-10.16, WIRE_D, 26.2), _top("I11")],
        ("5V", "A8", "A11"): [_top("A8"), (15.4, WIRE_D, 31.4), (15.4, WIRE_D, 25.8), _top("A11")],     # the bus's insulated run
        ("12V", "cap+", "D9"): [(PX_CAP_X - 1.75, hc, cz + 0.5), (PX_CAP_X - 1.75, hc, 28.3), _top("D9", PERF_TOP + 0.4)],
        ("GND", "cap-", "B7"): [(PX_CAP_X + 1.75, hc, cz + 0.7), (PX_CAP_X + 1.9, hc, 28.4), (11.9, PERF_TOP + 2.6, 30.5),
                                (11.9, PERF_TOP + 2.0, 33.6), _top("B7", PERF_TOP + 0.4)],     # sleeved, over column 9
    }


def _px_top_wires(net):
    """The component-side wires of one net."""
    ws = [wire(pts, r=0.35 if a == "cap+" else 0.6) for (n, a, b), pts in px_routes().items() if n == net]
    return _on(Manifold.batch_boolean(ws, OpType.Add), PX_FACE)


def px_bus_bare():                  # bare tinned wire: G11-G14 (ground) and A11-A17 (5 V)
    d = PERF_TOP + 0.35
    ws = [wire([_top(h, d) for h in hs if not (net == "5V" and h == "A8")], r=0.35) for net, hs in PX_BUSES]
    return _on(Manifold.batch_boolean(ws, OpType.Add), PX_FACE)


def px_w12():
    return _px_top_wires("12V")


def px_wgnd():
    return _px_top_wires("GND")


def px_w5():
    return _px_top_wires("5V")


# under the card: the cable's + wire runs from the gland up into I2, its - wire up into H9. The pixel cable's jacket ends under the card; its 12 V conductor goes up into A9,
# and its ground and data cross under the card, just above the pixel tails, to J11 and I10. The
# XIAO's lead (5 V, ground, D0) comes up into B8, J17 and J16; the XIAO itself isn't placed yet.
PX_SPLIT = (16.3, 8.9, 19.7)                                # the pixel cable's conductors leave its jacket here


def _below(h):                      # just under the board, over a hole, for a conductor coming up from below
    x, z = px_hole(h)
    return _pt(PX_FACE, x, 0.8, z)


def px_wires_red():                 # cable +, up into I2
    return wire([(1.2, 0, 4.6), (1.2, 0, 9.5), (-9.0, 8.4, 11.2), (-11.43, 9.6, 23.5), (-11.43, 9.6, 47.68), _below("I2")])


def px_wires_black():               # cable -, up into H9
    return wire([(-1.2, 0, 4.6), (-1.2, 0, 9.5), (-5.0, 8.6, 12.0), (-8.89, 9.6, 20.0), (-8.89, 9.6, 29.9), _below("H9")])


def px_fuse():                      # the MF-R050 standing in G2-G1 on its kinks: a round disc, 13.7 mm to its top
    (x, za), (_, zb) = px_hole(PX_FUSE_HOLES[0]), px_hole(PX_FUSE_HOLES[1])
    zc, r = (za + zb) / 2, FUSE_W / 2
    disc = Manifold.cylinder(FUSE_T, r, circular_segments=40).rotate((0, 90, 0)) \
        .translate((x - FUSE_T / 2, PERF_TOP + FUSE_H - r, zc))
    legs = [wire([(x, PERF_TOP + FUSE_H - 2 * r + 0.5, zc + s * 2.55), (x, PERF_TOP + 0.3, z)], r=0.26)
            for s, z in ((1 if zb < za else -1, za), (-1 if zb < za else 1, zb))]
    return _on(Manifold.batch_boolean([disc] + legs, OpType.Add), PX_FACE)


def px_feed_red():                  # pixel cable: 12 V up into A9
    return wire([PX_SPLIT, (14.4, 9.6, 23.0), (13.97, 9.8, 29.9), _below("A9")])


def px_feed_black():                # ground, across under the card and up into J11
    return wire([PX_SPLIT, (10.0, 9.5, 22.6), (-13.97, 9.5, 22.6), (-13.97, 9.6, 24.82), _below("J11")])


def px_feed_signal():               # data, across under the card and up into I10
    return wire([PX_SPLIT, (10.0, 8.5, 22.0), (-11.43, 8.5, 22.0), (-11.43, 9.6, 26.0), _below("I10")])


def px_xiao_lead():                 # the XIAO's three wires, from below the card (the XIAO isn't placed yet)
    return Manifold.batch_boolean([wire([(-13.97, 6.0, 9.58), _below("J17")]), wire([(-13.4, 6.0, 11.0), _below("J16")]),
                                   wire([(11.43, 8.0, 32.44), _below("B8")])], OpType.Add)


# ================================================================= tee pod
# A sealed junction for a tee in the landscape run. Three runs of 12/2 figure-8 wire come up
# from the ground and split into six single conductors, each through its own 1/4 in NPT gland in the
# floor. Inside, two WAGO 221-413 lever connectors join them: one takes the marked conductor
# of all three runs, the other the plain one. A one-piece domed lid screws over the pod's neck:
# its skirt hangs past the thread with a drip edge clear of the pod's side, and the O-ring is
# at the top of the neck, under the dome, so water would have to climb past the thread to reach
# it. It hangs upright on the same stake and knob, glands
# down, and anything that ever weeps past a gland collects on the floor below the WAGOs.
# Pod frame: like the head frame (axis +Z, floor on the bed at z = 0, tab at -Y).
POD_RO = 39.5                               # the light's old fin diameter, about the bezel's
POD_RI = POD_RO - 4.0                       # 4 mm wall, printed solid
POD_GLAND_R = 23.5                          # six glands 60 deg apart on this circle
NUT_R_MAX = GLAND_AF / math.sqrt(3)         # corner radius of the gland's locknut
POD_A = (300, 0, 60)                        # +X half: the marked conductor of each run, to WAGO A
POD_B = (240, 180, 120)                     # -X half: the plain one, to WAGO B (both in rising y order)
POD_RUNS = ((60, 120), (300, 240), (0, 180))    # (marked, plain) glands of each run
POD_PIV_Y, POD_PIV_Z = -55.0, CROWN_RO      # crown on the bed; far enough out that the pod clears the knob
POD_TAB_Z1 = 40.0
POD_TILT = 90                               # it hangs on the stake pointing straight up
WAGO_T, WAGO_W, WAGO_D = 8.4, 18.8, 18.6    # WAGO 221-413: thickness, width (3 ports), depth (wire entry to back)
WAGO_X, WAGO_Z = 7.2, 36.0                  # each stands on end, ports down: centre x (A +, B -), port face height
COND_R = 2.4                                # one insulated 12 AWG landscape conductor, about 4.8 mm across
# the top, from the original sketches: a domed lid whose skirt hangs over the neck, with the
# thread inside the skirt and a drip edge below it. The seal is at the top of the neck, under the
# dome: a 75 x 2 O-ring in a groove round the neck, squeezed sideways by a smooth bore in the lid
# (a radial seal, like a flashlight's tail cap). Both faces it seals on print as walls, and the
# squeeze doesn't depend on how tight the lid is, so it holds even if the lid backs off a little.
# (A face seal on top of the rim was tried: the lid's flat underside that presses it prints over
# air and needs supports.) The lid stops on the pod's rim. Inside, the dome is a 45 deg cone up
# to a flat bridge, so nothing needs supports.
POD_NECK_Z = 52.0                           # the neck starts: 45 deg out to the thread
POD_TH_R = POD_RO + 1.0                     # 40.5: thread root (the light's profile)
POD_TH_Z1 = 61.0                            # thread from POD_NECK_Z + 1 up to here
POD_BAND_R = 39.0                           # the band above the thread, with the O-ring groove
POD_RIM_Z = 72.0                            # the pod's top; the lid stops on it
POD_NECK_RI = POD_RI - 1.0                  # 34.5: the opening, 69 mm across
POD_ORING_ID, POD_ORING_CS = 75.0, 2.0
POD_SEAL_RG = 37.8                          # groove root: the O-ring stretched about 1 % so it stays put
POD_SEAL_Z, POD_SEAL_W = 67.0, 2.7          # groove floor and width at the root; 45 deg flank above
LID_SEAL_R = POD_SEAL_RG + 0.75 * POD_ORING_CS           # 39.3: the lid's seal bore, 25 % squeeze
LID_TH_RI = POD_TH_R + THREAD_CLR + 0.05                 # 40.95: the lid's thread, innermost
LID_TH_RO = POD_TH_R + THREAD_CLR + THREAD_H             # 42.1: and outermost
LID_TH_Z1 = POD_TH_Z1 + 0.5                 # then a 20 deg lead-in that eases the O-ring into the bore
LID_SEAL_Z0 = LID_TH_Z1 + (LID_TH_RI - LID_SEAL_R) / math.tan(math.radians(20))
LID_STOP_R = LID_SEAL_R - 1.2               # a 1.2 mm ledge at the top of the bore stops on the rim
LID_SKIRT_RI = LID_TH_RO + 0.2              # 42.3: below the thread the skirt clears the pod's thread
LID_SKIRT_Z = 44.0                          # the drip edge, 8 mm below the thread
LID_R = 44.5
LID_DOME_Z, LID_DOME_H = 70.0, 28.0         # the dome starts here and rises this much
LID_TOP = LID_DOME_Z + LID_DOME_H           # 98
LID_BRIDGE_R = 19.0                         # the cone stops here; the printer bridges the 38 mm across
LID_BRIDGE_Z = POD_RIM_Z + LID_STOP_R - LID_BRIDGE_R
LID_DOME_RS = (LID_R ** 2 + LID_DOME_H ** 2) / (2 * LID_DOME_H)      # the dome's sphere radius


def gland_xy(a):
    return POD_GLAND_R * math.cos(math.radians(a)), POD_GLAND_R * math.sin(math.radians(a))


def pod():
    """The tee pod as printed, floor on the bed."""
    shell = revolve([(0, 0), (POD_RO - 1.5, 0), (POD_RO, 1.5), (POD_RO, POD_NECK_Z), (POD_TH_R, POD_NECK_Z + 1),
                     (POD_TH_R, POD_TH_Z1), (POD_BAND_R, POD_TH_Z1 + POD_TH_R - POD_BAND_R), (POD_BAND_R, POD_RIM_Z),
                     (0, POD_RIM_Z)])
    tab = tilt_tab(POD_PIV_Y, POD_PIV_Z, -(POD_RO - 1.5), -(POD_RI + 1.0), 0.0, POD_TAB_Z1)
    neck_thread = body_thread(POD_TH_R, POD_NECK_Z + 1.0, POD_TH_Z1)
    solid = Manifold.batch_boolean([shell, neck_thread, tab], OpType.Add)
    cavity = revolve([(0, GLAND_WALL), (POD_RI, GLAND_WALL), (POD_RI, POD_NECK_Z - 3), (POD_NECK_RI, POD_NECK_Z - 2),
                      (POD_NECK_RI, POD_RIM_Z + 1), (0, POD_RIM_Z + 1)])
    top = POD_SEAL_Z + POD_SEAL_W
    groove = revolve([(POD_SEAL_RG, POD_SEAL_Z), (POD_BAND_R + 1, POD_SEAL_Z), (POD_BAND_R + 1, top + POD_BAND_R + 1 - POD_SEAL_RG),
                      (POD_SEAL_RG, top)])
    holes = [gland_hole(*gland_xy(a)) for a in POD_A + POD_B]
    # + and - debossed under the floor, on the side of each WAGO's glands
    marks = [box(4, -0.6, -1, 10, 0.6, 0.6), box(6.4, -3, -1, 7.6, 3, 0.6), box(-10, -0.6, -1, -4, 0.6, 0.6)]
    return Manifold.batch_boolean([solid, cavity, groove, pivot_hole(POD_PIV_Y, POD_PIV_Z)] + holes + marks,
                                  OpType.Subtract)


def pod_lid():
    """As printed, the drip edge on the bed: a skirt with grip ribs and the internal thread, a
    smooth seal bore above the thread, a ledge that stops on the rim, and the dome. Inside the
    dome a 45 deg cone rises from the ledge to a flat bridge."""
    rs, z0 = LID_DOME_RS, LID_SKIRT_Z
    dome = [(rs * math.sin(t), LID_TOP - rs + rs * math.cos(t)) for t in np.linspace(math.asin(LID_R / rs), 0, 41)]
    lid = revolve([(0, z0), (LID_R - FOOT_C, z0), (LID_R, z0 + FOOT_C)] + dome)
    rib = (poly([(LID_R - 0.5, z0), (LID_R + 1.2, z0), (LID_R + 1.2, LID_DOME_Z - 6.0), (LID_R - 0.5, LID_DOME_Z - 4.3)])
           .extrude(1.6).translate((0, 0, -0.8)).rotate((90, 0, 0)))
    lid = Manifold.batch_boolean([lid] + [rib.rotate((0, 0, a)) for a in range(0, 360, 12)], OpType.Add)
    inside = revolve([(0, z0 - 1), (LID_SKIRT_RI, z0 - 1), (LID_SKIRT_RI, POD_NECK_Z - (LID_SKIRT_RI - LID_TH_RI)),
                      (LID_TH_RI, POD_NECK_Z), (LID_TH_RI, LID_TH_Z1), (LID_SEAL_R, LID_SEAL_Z0), (LID_SEAL_R, POD_RIM_Z),
                      (LID_STOP_R, POD_RIM_Z), (LID_BRIDGE_R, LID_BRIDGE_Z), (0, LID_BRIDGE_Z)])
    cutter = thread_solid(POD_TH_R + THREAD_CLR, POD_NECK_Z - 1.5, LID_TH_Z1)
    return Manifold.batch_boolean([lid, inside, cutter], OpType.Subtract)


def pod_oring():
    """Squeezed between the groove's root and the lid's seal bore, resting on the groove floor."""
    a, b = (LID_SEAL_R - POD_SEAL_RG) / 2 - 0.01, 1.2      # radial and axial half-widths, squeezed
    cs = CrossSection.circle(1.0, 32).scale((a, b)).translate((POD_SEAL_RG + a, POD_SEAL_Z + b + 0.02))
    return cs.revolve(SEG)

def pod_glands():
    return Manifold.batch_boolean([gland().translate((*gland_xy(a), 0)) for a in POD_A + POD_B], OpType.Add)


def wago_ports(side):
    """(x, y) of WAGO A's (side +1) or B's (-1) three ports, in rising y order."""
    return [(side * WAGO_X, k * WAGO_W / 3) for k in (-1, 0, 1)]


def pod_wagos():
    return Manifold.batch_boolean([box(s * WAGO_X - WAGO_T / 2, -WAGO_W / 2, WAGO_Z, s * WAGO_X + WAGO_T / 2, WAGO_W / 2,
                                       WAGO_Z + WAGO_D) for s in (1, -1)], OpType.Add)


def pod_levers():
    """The orange levers, on each WAGO's outer face."""
    out = []
    for s in (1, -1):
        xf = s * (WAGO_X + WAGO_T / 2)
        for _x, y in wago_ports(s):
            out.append(box(min(xf, xf + 1.2 * s), y - 2.6, WAGO_Z + 3, max(xf, xf + 1.2 * s), y + 2.6, WAGO_Z + WAGO_D - 1))
    return Manifold.batch_boolean(out, OpType.Add)


def bezier(p0, p1, p2, p3, n=12):
    p0, p1, p2, p3 = (np.asarray(p, dtype=float) for p in (p0, p1, p2, p3))
    return [tuple((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)
            for t in np.linspace(0, 1, n)]


def _pod_conductors(angles, side):
    """Inside: from each gland up into its WAGO port."""
    out = []
    z0, z1 = BACK_T + COND_R + 0.2, WAGO_Z - COND_R - 0.2
    for a, (px, py) in zip(angles, wago_ports(side)):
        gx, gy = gland_xy(a)
        out.append(wire(bezier((gx, gy, z0), (gx, gy, z0 + 14), (px, py, z1 - 12), (px, py, z1), 14), r=COND_R, seg=16))
    return Manifold.batch_boolean(out, OpType.Add)


def pod_wires_a():
    return _pod_conductors(POD_A, 1)


def pod_wires_b():
    return _pod_conductors(POD_B, -1)


def pod_cables():
    """Outside: each run comes in under the ground as figure-8, splits, and its two conductors
    rise into their glands."""
    gz = GROUND_Z + POD_PIV_Z                           # the ground, in the pod frame (pointing straight up)
    tip, deep = -15.6 - COND_R, gz - 25
    out = []
    for (a, b), heading in zip(POD_RUNS, (90, 200, 0)):
        d = np.array([math.cos(math.radians(heading)), math.sin(math.radians(heading)), 0.0])
        n = np.array([-d[1], d[0], 0.0]) * COND_R
        (ax, ay), (bx, by) = gland_xy(a), gland_xy(b)
        mid = np.array([(ax + bx) / 2, (ay + by) / 2, deep])
        for (gx, gy), side in (((ax, ay), 1), ((bx, by), -1)):
            j = mid + side * n
            pts = bezier((gx, gy, tip), (gx, gy, gz + 5), (j[0], j[1], deep + 22), tuple(j), 12)
            out.append(wire(pts + [tuple(j + d * 40), tuple(j + d * 140)], r=COND_R, seg=16))
    return Manifold.batch_boolean(out, OpType.Add)


# pod frame -> world: pivot to the origin, then turned to point straight up
POD_TO_WORLD = [[-1, 0, 0, 0], [0, 0, 1, -POD_PIV_Z], [0, 1, 0, -POD_PIV_Y]]


def pod_to_world(m):
    return m.transform(np.array(POD_TO_WORLD, dtype=float)).rotate((POD_TILT, 0, 0))


# ================================================================= assembly
VARIANTS = [("rgbw", "RGBW ring"), ("ww", "WW ring"), ("pixel", "Pixels"), ("mr16", "MR16 bulb"), ("tee", "Tee pod")]
LIGHTS = ("rgbw", "ww", "pixel", "mr16")
RINGS = ("rgbw", "ww")
SMART = RINGS + ("pixel",)          # the versions with an ESP32 and a frosted lens


def part(key, label, fn, frame, mat, ex, kind, note, variant=None, group=None, glow=0.0):
    """frame: "head" or "world"; ex: explode offset in that frame; variant: None = every
    version, else the version keys it belongs to; group: parts that highlight and list together;
    glow: emissive when the lamp is on."""
    if isinstance(variant, str):
        variant = (variant,)
    return {"key": key, "label": label, "fn": fn, "frame": frame, "mat": mat, "ex": ex, "kind": kind,
            "note": note, "variant": variant, "group": group or key, "glow": glow}


SLED_EX = (0, 0, 35)
RING_EX = (0, 0, 70)
PX_EX = (0, 0, 80)
PARTS = [
    part("body", "Body", body, "head", "printed", (0, 0, 0), "printed",
         "Closed back, 9 short cooling fins (4 mm), toothed tilt tab, and three snap clips that hold the glass in when the bezel is off. "
         "Six weep ducts through the thread let water that runs over the glass edge back out below the bezel. "
         "Print upright, back on the bed.", LIGHTS),
    part("sled", "Electronics sled", sled, "head", "printed_light", SLED_EX, "printed",
         "Stands on the back wall. The boards stick to both faces of its centre card, and the ring holder sits on its rim. "
         "The same for both rings. Print upright.", RINGS),
    part("ring_holder", "Ring holder", ring_holder, "head", "printed_light", (0, 0, 90), "printed",
         "The ring lies in a pocket on its deck (rings up to 45 mm) with its wires up through the slot. White walls up to "
         "the lens help blend the light. Print deck-down.", RINGS),
    part("pixel_sled", "Pixel sled", pixel_sled, "head", "printed_light", SLED_EX, "printed",
         "A card that stands on the back wall near the top of the bore, with rails along its edges that ride the "
         "bore. A whole 2 x 1.5 in perfboard sits on its far face, and the wires under the board come up through four "
         "6 mm holes. Its top end is an arrow that snaps through a slot in the bracket's panel, so the two go in and "
         "out as one piece; pinch the arrow's tips together to let go. Print flat, board face down.", "pixel"),
    part("pixel_bracket", "Pixel bracket", pixel_bracket, "head", "printed_light", PX_EX, "printed",
         "Five 12 mm pixels clip into 12 mm holes in its 1.5 mm panel from the front. The sled's arrow snaps through "
         "the slot by the edge. White walls up to the lens. Print panel-down.",
         "pixel"),
    part("carrier", "Bulb carrier", carrier, "head", "printed_light", (0, 0, 95), "printed",
         "Replaces the sled and ring holder for an MR16. Holds the bulb rim under a 45 degree lip; the socket sits in "
         "a funnel that hangs from the tube wall, with room for wire behind it. Print back end down, no supports.", "mr16"),
    part("bezel", "Bezel", bezel, "head", "printed", (0, 0, 175), "printed",
         "Screws on and clamps the glass onto the O-ring. A groove under its lip clears the glass clips. Six drain slots in the lip.",
         LIGHTS),
    part("shroud", "Glare shroud", shroud, "head", "printed", (0, 0, 215), "printed",
         "Snaps over the bezel neck and turns freely, so the long side can face up.", LIGHTS),
    part("stake", "Ground stake", stake, "world", "printed_stake", (0, 0, 0), "printed",
         "Toothed fork with 15 degree detents; T-section spike prints flat."),
    part("knob", "Tilt knob", knob, "world", "printed_accent", (-30, 0, 0), "printed",
         "Captive M6 nut. Loosen, set the angle, tighten."),
    part("lens_frost", "Frosted lens 63.5 x 3", lens_frost, "head", "glass_frost", (0, 0, 150), "bought",
         "Frosted glass, or sand the inside of a clear one, so the ring or pixels read as one soft glow. To try the look "
         "first, print the sample lens in translucent PETG (plate 5 of the print file): same size, same seat.",
         SMART, glow=0.9),
    part("lens", "Glass lens 63.5 x 3", lens, "head", "glass", (0, 0, 150), "bought",
         "2.5 inch round tempered glass, or 1/8 inch polycarbonate.", "mr16"),
    part("oring", "O-ring 57 x 2", oring, "head", "rubber", (0, 0, 130), "bought",
         "The seal. Sits in the groove under the lens, squeezed 25 %.", LIGHTS),
    # --- the rings
    part("ring_pcb", "SK6812 RGBW ring, 16 px", ring_pcb, "head", "pcb_black", RING_EX, "bought",
         "44.5 mm, warm-white (3000 K) version. Takes 5 V, ground and data, with a 1000 µF cap across its power pads "
         "and 330 Ω in the data line.", "rgbw", "ring_rgbw"),
    part("ring_pixels", "SK6812 RGBW ring, 16 px", ring_pixels, "head", "ceramic", RING_EX, "bought", None, "rgbw", "ring_rgbw"),
    part("ring_emit", "SK6812 RGBW ring, 16 px", ring_emitters, "head", "led", RING_EX, "bought", None, "rgbw", "ring_rgbw", 3.0),
    part("cob_pcb", "WW ring, 12 V", cob_pcb, "head", "ceramic", RING_EX, "bought",
         "Plain warm-white COB LED ring about 44 mm across. Runs straight off 12 V; the MOSFET on the driver board dims it. "
         "An addressable warm-white ring wires up like the RGBW one instead.", "ww", "ring_ww"),
    part("cob_band", "WW ring, 12 V", cob_band, "head", "phosphor", RING_EX, "bought", None, "ww", "ring_ww", 2.6),
    # --- boards: the same three for both rings, with a few parts that differ
    part("xiao_pcb", "Seeed XIAO ESP32-C6", xiao_pcb, "head", "pcb", SLED_EX, "bought",
         "Wi-Fi 6, BLE, Thread and Zigbee. Top face of the sled, antenna toward the back.", RINGS, "xiao"),
    part("xiao_metal", "Seeed XIAO ESP32-C6", xiao_metal, "head", "steel", SLED_EX, "bought", None, RINGS, "xiao"),
    part("xiao_ant", "Seeed XIAO ESP32-C6", xiao_antenna, "head", "ceramic", SLED_EX, "bought", None, RINGS, "xiao"),
    part("ringdrv_pcb", "Driver board", ringdrv_pcb, "head", "pcb", SLED_EX, "bought",
         "Plain perfboard, 12 x 8 holes, above the XIAO. A 74HCT125 lifts the XIAO's data to 5 V; the ring build guide "
         "shows every hole.", RINGS, "ringdrv"),
    part("ringdrv_parts", "Driver board", ringdrv_parts, "head", "nylon", SLED_EX, "bought", None, RINGS, "ringdrv"),
    part("rgbw_drv_parts", "Driver board", rgbw_drv_parts, "head", "nylon", SLED_EX, "bought",
         "RGBW: 330 Ω in the data line to the ring.", "rgbw", "ringdrv"),
    part("ww_drv_parts", "Driver board", ww_drv_parts, "head", "nylon", SLED_EX, "bought",
         "WW: a TN0702 logic-level MOSFET switches the ring's minus, with 100 Ω to its gate and 10 kΩ holding it off "
         "while the ESP32 boots.", "ww", "ringdrv"),
    part("buck5_pcb", "Regulator board", buck5_pcb, "head", "pcb", SLED_EX, "bought",
         "12 V to 5 V, 1 A switching regulator (RECOM R-78E5.0-1.0) standing on plain perfboard, 5 x 11 holes. Powers "
         "the XIAO, the level shifter and an RGBW ring.", RINGS, "buck5"),
    part("buck5_parts", "Regulator board", buck5_parts, "head", "nylon", SLED_EX, "bought", None, RINGS, "buck5"),
    part("rgbw_cap", "Regulator board", rgbw_cap, "head", "nylon", SLED_EX, "bought",
         "RGBW: 1000 µF across the ring's 5 V, where its wires leave the board.", "rgbw", "buck5"),
    part("inboard_pcb", "Input board", inboard_pcb, "head", "pcb", SLED_EX, "bought",
         "Polyfuse, Schottky bridge and a 470 µF capacitor on plain perfboard, 5 x 11 holes. The bridge makes polarity "
         "not matter.", RINGS, "inboard"),
    part("inboard_parts", "Input board", inboard_parts, "head", "nylon", SLED_EX, "bought", None, RINGS, "inboard"),
    part("wires_red", "Hook-up wire", wires_red, "head", "wire_red", SLED_EX, "bought",
         "22 to 24 AWG silicone. Two wires (WW) or three (RGBW) go up through the deck to the ring.", RINGS, "wires"),
    part("wires_black", "Hook-up wire", wires_black, "head", "wire_black", SLED_EX, "bought", None, RINGS, "wires"),
    part("wires_sig", "Hook-up wire", wires_signal, "head", "wire_signal", SLED_EX, "bought", None, RINGS, "wires"),
    part("rgbw_red", "Hook-up wire", rgbw_red, "head", "wire_red", SLED_EX, "bought", None, "rgbw", "wires"),
    part("rgbw_black", "Hook-up wire", rgbw_black, "head", "wire_black", SLED_EX, "bought", None, "rgbw", "wires"),
    part("rgbw_sig", "Hook-up wire", rgbw_signal, "head", "wire_signal", SLED_EX, "bought", None, "rgbw", "wires"),
    part("ww_red", "Hook-up wire", ww_red, "head", "wire_red", SLED_EX, "bought", None, "ww", "wires"),
    part("ww_black", "Hook-up wire", ww_black, "head", "wire_black", SLED_EX, "bought", None, "ww", "wires"),
    # --- pixels, and the same boards moved onto the pixel sled's card
    part("px_bodies", "12 mm bullet pixels, 12 V", pixel_bodies, "head", "nylon", PX_EX, "bought",
         "Five WS2811 bullet pixels cut from a string, about 37 mm long. Shorten the cable links between them, or coil "
         "the spare under the pixels.", "pixel", "pixels"),
    part("px_domes", "12 mm bullet pixels, 12 V", pixel_domes, "head", "led", PX_EX, "bought", None, "pixel", "pixels", 3.0),
    part("px_cables", "12 mm bullet pixels, 12 V", pixel_cables, "head", "wire_black", PX_EX, "bought", None, "pixel", "pixels"),
    part("px_board", "Perfboard, 2 x 1.5 in", px_board, "head", "pcb_black", SLED_EX, "bought",
         "ElectroCookie's mini board, whole: 17 columns, each joined A-E and F-J on the back. Everything but the XIAO "
         "goes on it by hole; the build guide has the layout. It ends about 30 mm short of the bracket.", "pixel", "pxboard"),
    part("px_drv_parts", "Level shifter", px_drv_parts, "head", "nylon", SLED_EX, "bought",
         "74HCT125 across the centre gap in columns 11-17, notch toward column 17. Gate 1 sends 5 V data to the first "
         "pixel through R1; the other three are tied off.", "pixel", "ringdrv"),
    part("px_buck5_parts", "5 V regulator", px_buck5_parts, "head", "nylon", SLED_EX, "bought",
         "R-78E standing in E3 (+in), E4 (ground) and E5 (+5 V out), marking toward row A so it leans over the "
         "centre gap. Powers the XIAO and the level shifter; the pixels run straight off 12 V.", "pixel", "buck5"),
    part("px_inboard_parts", "Capacitors", px_inboard_parts, "head", "nylon", SLED_EX, "bought",
         "470 uF, 8 x 20 mm, lying over the bottom half of columns 10-17 with its leads in D9 (+) and B7 (-); "
         "0.1 uF standing in D7-D8.", "pixel", "inboard"),
    part("px_bridge", "Bridge and R1", px_bridge_parts, "head", "nylon", SLED_EX, "bought",
         "Four 1N5819s lying in the top half of columns 1-9, so the cable can go either way round; R1 (330 ohm) along "
         "the board's top edge from J15 to J10.", "pixel", "bridge"),
    part("px_bus", "Bare wire buses", px_bus_bare, "head", "steel", SLED_EX, "bought",
         "Tinned wire soldered along G11-G14 (ground) and A11-A17 (5 V): they tie off the level shifter's spare gates.",
         "pixel", "wires"),
    part("px_w12", "Hook-up wire, 12 V", px_w12, "head", "wire_red", SLED_EX, "bought",
         "Component-side wires, coloured by what they carry: red 12 V, black ground, orange 5 V.", "pixel", "wires"),
    part("px_wgnd", "Hook-up wire, ground", px_wgnd, "head", "wire_black", SLED_EX, "bought", None, "pixel", "wires"),
    part("px_w5", "Hook-up wire, 5 V", px_w5, "head", "wire_5v", SLED_EX, "bought", None, "pixel", "wires"),
    part("px_wires_red", "Cable +", px_wires_red, "head", "wire_red", SLED_EX, "bought",
         "Under the card: the cable's + wire goes up into I2 and its - wire into H9.", "pixel", "wires"),
    part("px_wires_black", "Cable -", px_wires_black, "head", "wire_black", SLED_EX, "bought", None, "pixel", "wires"),
    part("px_fuse", "Polyfuse", px_fuse, "head", "nylon", SLED_EX, "bought",
         "MF-R050 standing in G1-G2 on its kinks, between the cable + (I2) and the bridge (column 1). Test-fit the "
         "sled in the body before soldering both leads.", "pixel", "inboard"),
    part("px_feed_red", "Pixel cable", px_feed_red, "head", "wire_red", SLED_EX, "bought",
         "The pixel string's conductors: 12 V up into A9, ground into J11 and data into I10.", "pixel", "wires"),
    part("px_feed_black", "Pixel cable", px_feed_black, "head", "wire_black", SLED_EX, "bought", None, "pixel", "wires"),
    part("px_feed_sig", "Pixel cable", px_feed_signal, "head", "wire_signal", SLED_EX, "bought", None, "pixel", "wires"),
    part("px_xiao_lead", "Lead to the XIAO", px_xiao_lead, "head", "wire_d0", SLED_EX, "bought",
         "The XIAO's 5 V, ground and D0 come up through the card into B8, J17 and J16. The XIAO itself goes among the "
         "pixels; it isn't placed yet.", "pixel", "wires"),
    # --- MR16
    part("bulb", "MR16 LED bulb", bulb, "head", "aluminium", (0, 0, 95), "bought",
         "GU5.3, 12 V AC/DC, 3 to 5 W. Pick the beam angle you want.", "mr16"),
    part("bulb_face", "MR16 LED bulb", bulb_face, "head", "led", (0, 0, 95), "bought", None, "mr16", "bulb", 3.2),
    part("socket", "GU5.3 socket", socket, "head", "ceramic", (0, 0, 70), "bought",
         "Ceramic socket with silicone leads.", "mr16"),
    # --- shared hardware
    part("gland", "1/4 in NPT cable gland", gland, "head", "nylon", (0, 0, -30), "bought",
         "Seals round cable, about 3 to 6.5 mm. Its 14.6 mm hole goes through a 2 mm spot in the back, so the "
         "locknut, inside, gets enough thread.", LIGHTS),
    part("bolt", "M6 x 35 bolt + nut", bolt, "world", "steel", (30, 0, 0), "bought",
         "Hex head sits in a pocket so only the knob turns."),
    # --- tee pod: world frame, hanging on the stake pointing straight up
    part("pod", "Tee pod", lambda: pod_to_world(pod()), "world", "printed", (0, 0, 0), "printed",
         "Six 1/4 in NPT glands in the floor, a threaded neck with an O-ring groove above the thread, and the same toothed "
         "tab. + and − under the floor show which side takes which conductor. Print upright, floor on the bed.", "tee"),
    part("pod_lid", "Domed lid", lambda: pod_to_world(pod_lid()), "world", "printed", (0, 0, 70), "printed",
         "One piece. It screws over the neck, about 3 turns, and stops on the rim. The skirt hangs past the thread "
         "with a drip edge clear of the pod's side, and a smooth bore inside squeezes the O-ring. Print it standing "
         "on the drip edge.", "tee"),
    part("pod_oring", f"O-ring {POD_ORING_ID:g} x {POD_ORING_CS:g}", lambda: pod_to_world(pod_oring()), "world", "rubber",
         (0, 0, 30), "bought", "Round the top of the neck, under the dome. The lid's bore squeezes it sideways.", "tee"),
    part("pod_glands", "1/4 in NPT cable gland × 6", lambda: pod_to_world(pod_glands()), "world", "nylon", (0, 0, -35), "bought",
         "One per conductor. Locknuts up to 19 mm across flats fit inside. Tighten from below with a deep socket.", "tee"),
    part("pod_wagos", "WAGO 221-413 × 2", lambda: pod_to_world(pod_wagos()), "world", "ceramic", (0, 0, 0), "bought",
         "Lever connectors, 24 to 12 AWG. One joins the marked conductor of all three runs, the other the plain one.",
         "tee", "wagos"),
    part("pod_levers", "WAGO 221-413 × 2", lambda: pod_to_world(pod_levers()), "world", "printed_accent", (0, 0, 0),
         "bought", None, "tee", "wagos"),
    part("pod_wires_a", "12/2 landscape wire", lambda: pod_to_world(pod_wires_a()), "world", "wire_red", (0, 0, 0), "bought",
         "Three runs, each split into its two conductors. Red and black here only tell them apart: real landscape wire "
         "marks one conductor with ribs or print.", "tee", "landscape"),
    part("pod_wires_b", "12/2 landscape wire", lambda: pod_to_world(pod_wires_b()), "world", "wire_black", (0, 0, 0),
         "bought", None, "tee", "landscape"),
    part("pod_cables", "12/2 landscape wire", lambda: pod_to_world(pod_cables()), "world", "wire_black", (0, 0, -35),
         "bought", None, "tee", "landscape"),
]


def in_variant(p, v):
    return p["variant"] is None or v in p["variant"]

# head frame -> world at 0 deg tilt: x' -> -X, y' -> +Z, z' -> +Y, pivot to the origin
HEAD_TO_WORLD = [[-1, 0, 0, 0], [0, 0, 1, -PIV_Z], [0, 1, 0, -PIV_Y]]


def head_to_world(m, tilt_deg=0.0):
    w = m.transform(np.array(HEAD_TO_WORLD, dtype=float))
    return w.rotate((tilt_deg, 0, 0))


def build():
    out = {}
    for p in PARTS:
        m = p["fn"]()
        st = m.status().name
        assert st == "NoError" and not m.is_empty(), (p["key"], st)
        out[p["key"]] = m
        print(f"  {p['key']:13s} tris {m.num_tri():7d}  vol {m.volume() / 1000:7.2f} cm3", file=sys.stderr)
    return out


def checks(parts):
    """Interference checks: head parts against each other (for each light engine), and the
    head against the stake across the tilt range."""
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
    stake = parts["stake"] + parts["knob"] + parts["bolt"]
    moving = Manifold.batch_boolean([parts[k] for k in ("body", "bezel", "shroud", "gland")], OpType.Add)
    for t in range(-15, 91, 15):
        v = (head_to_world(moving, t) ^ stake).volume()
        print(f"  tilt {t:3d} deg: head/stake overlap {v:6.2f} mm3", file=sys.stderr)
        if v > 1.0:
            bad.append(f"tilt {t}: head hits stake ({v:.1f} mm3)")
    # the glass clips: the glass fits under the hooks on an unsqueezed O-ring, and can't lift past them
    # (and the same for the printed sample lens)
    rest = (ORING_CS - GROOVE_D) + 0.1                 # sitting on the O-ring with the bezel off
    lift = CLIP_CATCH_Z - LENS_TOP + 0.2               # pushed up past the hooks
    for name, glass in (("glass", parts["lens"]), ("printed lens", printed_lens())):
        for dz, want_hit in ((0.0, False), (rest, False), (lift, True)):
            hit = (parts["body"] ^ glass.translate((0, 0, dz))).volume() > 0.05
            print(f"  {name} raised {dz:.1f} mm: {'held by the clips' if hit else 'free'}", file=sys.stderr)
            if hit != want_hit:
                bad.append(f"glass clips: {name} raised {dz:.1f} mm should be {'held' if want_hit else 'free'}")
    # weep ducts: no dead ends on the wet side. Every pocket of air outside the O-ring, inside the
    # thread root and below the glass's top face (the gap round the glass edge, the clip slots, the
    # ducts) has to reach down below the bezel's lower edge, and each duct has to end there.
    wet = ring(BODY_R - 0.2, WALL_R + 0.1, WEEP_Z0 - 6, LENS_TOP) - parts["body"] - parts["lens"]
    pockets = [c for c in wet.decompose() if c.volume() > 0.05]
    trapped = [c for c in pockets if c.bounding_box()[2] > BEZ_Z0 - 0.5]
    print(f"  weep ducts: {WEEP_N} x {WEEP_W:.0f} mm, ending {BEZ_Z0 - (FIN_Z[1] + WEEP_R_CLIP - WALL_R):.1f} to "
          f"{BEZ_Z0 - (FIN_Z[1] + WEEP_R_RIM - WALL_R):.1f} mm below the bezel; {len(trapped)} of {len(pockets)} "
          f"wet-side pockets trapped", file=sys.stderr)
    for c in trapped:
        bad.append(f"weep: {c.volume():.0f} mm3 pocket with no way out (lowest at z {c.bounding_box()[2]:.1f})")
    for a, r0, _ in weep_ducts():
        if FIN_Z[1] + (r0 - WALL_R) > BEZ_Z0 - 1.0:     # where the duct's floor meets the 45 deg step
            bad.append(f"weep duct at {a:.0f} deg ends under the bezel")
    bad += [f"pixel board: {b}" for b in px_layout_check()]
    bad += [f"ring boards: {b}" for b in rb_layout_check()]
    # boards: every part on a sled's card stays 0.4 mm inside the body's bore (the pixel sled's wall is
    # cut away over its boards, so the bore is all that's left round their tallest parts)
    near_bore = ring(BORE_R + 5, BORE_R - 0.4, 0, FRONT_Z)
    for p in PARTS:
        if p["frame"] == "head" and p["group"] in ("xiao", "ringdrv", "buck5", "inboard", "wires", "pxboard", "bridge"):
            if (parts[p["key"]] ^ near_bore).volume() > 0.01:
                bad.append(f"{p['key']} comes within 0.4 mm of the body's bore")
    # the tee pod: its parts against each other and the stake, room for the biggest gland
    # locknuts, and how high its glands hang above the ground
    pod_parts = [p for p in PARTS if p["variant"] == ("tee",)]
    others = pod_parts + [p for p in PARTS if p["key"] in ("stake", "knob", "bolt")]
    for i, a in enumerate(pod_parts):
        for b in others[i + 1:]:
            if a["group"] != b["group"] and (vol := (parts[a["key"]] ^ parts[b["key"]]).volume()) > 0.05:
                bad.append(f"[tee] {a['key']} x {b['key']}: {vol:.2f} mm3")
    # the lid: the O-ring passes its thread freely and its seal bore covers the groove, its skirt
    # clears the pod's thread, the dome is thick enough over the bridge, and it stops on the rim
    if POD_SEAL_RG + POD_ORING_CS > LID_TH_RI - 0.5:
        bad.append("tee pod: the O-ring would drag on the lid's thread")
    if LID_SEAL_Z0 > POD_SEAL_Z - 0.5:
        bad.append("tee pod: the lid's seal bore doesn't reach below the O-ring groove")
    if LID_SKIRT_RI < POD_TH_R + THREAD_H + 0.4:
        bad.append("tee pod: the lid's skirt rubs on the pod's thread")
    wall = LID_TOP - LID_DOME_RS + math.sqrt(LID_DOME_RS ** 2 - LID_BRIDGE_R ** 2) - LID_BRIDGE_Z
    print(f"  tee pod lid: {2 * LID_BRIDGE_R:.0f} mm bridge, dome {wall:.1f} mm thick over its edge, "
          f"O-ring {100 * (1 - (LID_SEAL_R - POD_SEAL_RG) / POD_ORING_CS):.0f} % squeeze", file=sys.stderr)
    if wall < 2.5:
        bad.append(f"tee pod: the dome is only {wall:.1f} mm thick over the bridge")
    if (parts["pod"] ^ parts["pod_lid"].translate((0, 0, -0.3))).volume() < 0.05:
        bad.append("tee pod: the lid doesn't stop on the rim")
    if POD_GLAND_R + NUT_R_MAX > POD_RI - 0.5 or 2 * POD_GLAND_R * math.sin(math.pi / 6) < 2 * NUT_R_MAX + 0.5:
        bad.append("tee pod: no room for the 19 mm gland locknuts")
    lift = parts["pod_glands"].bounding_box()[2] - GROUND_Z
    print(f"  tee pod: gland tips {lift:.0f} mm above the ground", file=sys.stderr)
    return bad


# ================================================================= viewer export
def mesh_payload(m):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    f = np.asarray(mesh.tri_verts, dtype=np.uint32)
    lo, hi = v.min(0), v.max(0)
    span = np.maximum(hi - lo, 1e-6)
    q = np.round((v - lo) / span * 65535).astype(np.uint16)
    idx = f.astype(np.uint16) if len(v) < 65536 else f.astype(np.uint32)
    return {"lo": lo.round(4).tolist(), "span": span.round(4).tolist(), "n": int(len(v)),
            "pos": base64.b64encode(q.tobytes()).decode(), "idx": base64.b64encode(idx.tobytes()).decode(),
            "wide": bool(len(v) >= 65536)}


ASA_DENSITY = 1.07       # g/cm3; final parts are ASA, printed solid so they stay watertight


def specs(parts, variant):
    printed = [p["key"] for p in PARTS if p["kind"] == "printed" and in_variant(p, variant)]
    grams = sum(parts[k].volume() for k in printed) / 1000 * ASA_DENSITY
    if variant == "tee":
        return [
            ("Joins", "3 runs of 12/2 landscape wire, at a tee"),
            ("Inside", "2 × WAGO 221-413 lever connectors · 24–12 AWG"),
            ("Entries", "6 × 1/4 in NPT gland in the floor, facing down"),
            ("Pod", f"Ø{2 * POD_RO:.0f} × {LID_TOP:.0f} mm with the lid · lid Ø{2 * LID_R:.0f}"),
            ("Lid", "one piece · dome over a skirt with a drip edge · screws on, about 3 turns, stops on the rim"),
            ("Seal", f"{POD_ORING_ID:g} × {POD_ORING_CS:g} O-ring round the neck, under the dome · squeezed sideways, "
                     f"{100 * (1 - (LID_SEAL_R - POD_SEAL_RG) / POD_ORING_CS):.0f} %"),
            ("Mount", "the light's stake and knob, pointing straight up"),
            ("Print", f"{len(printed)} parts · ≈{grams:.0f} g ASA solid · no supports"),
        ]
    head_len = SHROUD_TOP - (-15.5)                      # shroud tip to gland cap
    head_dia = 2 * (NECK_R + 0.25 + 4.4)                 # shroud mouth
    stake_len = 11.0 - STAKE_BOTTOM
    smart = [("Control", "XIAO ESP32-C6 · ESPHome · Wi-Fi 6, Thread"),
             ("Power", "12 V DC, either polarity · capped near 2 W, <0.5 W idle")]
    if variant == "rgbw":
        engine = [("Light", "16 × SK6812 RGBW · warm white + colour · wide wash")] + smart
    elif variant == "ww":
        engine = [("Light", "12 V warm-white COB ring · dimmable · wide wash")] + smart
    elif variant == "pixel":
        engine = [("Light", f"{len(PX_POS)} × 12 mm bullet pixels · WS2811, 12 V · colour · wide wash")] + smart
    else:
        engine = [("Lamp", "MR16 LED · GU5.3 · 12 V AC/DC · 3–5 W"),
                  ("Control", "None: on whenever the 12 V is on")]
    return engine + [
        ("Head", f"Ø{head_dia:.0f} × {head_len:.0f} mm"),
        ("Lens", f"{LENS_D} × {LENS_T:g} mm glass · Ø{2 * APERTURE_R:.0f} clear · {CLIP_N} snap clips"),
        ("Seal", f"{ORING_ID:g} × {ORING_CS:g} O-ring · {100 * (1 - GROOVE_D / ORING_CS):.0f} % squeeze"),
        ("Thread", f"{THREAD_P:g} mm pitch · 45° flanks · {(FRONT_Z - THREAD_Z0) / THREAD_P:.1f} turns"),
        ("Aim", f"−15° to 90° in {360 // CROWN_N}° steps"),
        ("Stake", f"{stake_len:.0f} mm · {GROUND_Z - STAKE_BOTTOM:.0f} mm in the ground"),
        ("Print", f"{len(printed)} parts · ≈{grams:.0f} g ASA solid · no supports"),
    ]


def write_viewer(parts, path):
    model = {"head_to_world": HEAD_TO_WORLD, "ground_z": GROUND_Z, "gland_tip_head": [0, 0, -15.5],
             "lens_top_head": LENS_TOP, "aperture_r": APERTURE_R,
             "variants": [{"key": v, "label": label, "specs": specs(parts, v), "pod": v not in LIGHTS}
                          for v, label in VARIANTS],
             "parts": []}
    for p in PARTS:
        key = p["key"]
        grams = round(parts[key].volume() / 1000 * ASA_DENSITY) if p["kind"] == "printed" else None
        model["parts"].append({k: p[k] for k in ("key", "label", "frame", "mat", "kind", "note", "variant", "group", "glow")}
                              | {"explode": p["ex"], "grams": grams, "mesh": mesh_payload(parts[key])})
    tpl = open(os.path.join(HERE, "viewer_template.html")).read()
    assert "/*MODEL_JSON*/null" in tpl
    html = tpl.replace("/*MODEL_JSON*/null", json.dumps(model, separators=(",", ":"), ensure_ascii=False))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(html)
    print(f"  wrote {os.path.relpath(path, HERE)} ({len(html) / 1e6:.2f} MB)", file=sys.stderr)


# ================================================================= downloads in a viewer's panel
DL_START, DL_END = "<!--downloads-->", "<!--/downloads-->"
DL_ICON = ('<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M8 2v8m-3.5-3.5L8 10l3.5-3.5'
           'M3 13h10" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
           'stroke-linejoin="round"/></svg>')
DL_CSS = """<style>
.dl ul { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 6px; }
.dl a { display: inline-flex; align-items: center; gap: 7px; padding: 6px 10px; border-radius: 7px; font-size: 13px;
  border: 1px solid var(--line); background: var(--chip); color: var(--fg); text-decoration: none; }
.dl a:hover { border-color: var(--accent); }
.dl a svg { color: var(--accent); flex: none; }
.dl small { font: 400 11px/1 var(--font-mono, ui-monospace, monospace); color: var(--muted); }
.dl summary { cursor: pointer; font-size: 13px; color: var(--muted); margin-top: 14px; }
.dl details ul { margin-top: 8px; }
</style>"""


def _parts_page_lists():
    """The parts page's own lists (which lights use the V2 board, the carts' names), so the two agree."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("gloam_parts_page",
                                                  os.path.join(HERE, "..", "system", "parts.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _size(path):
    n = os.path.getsize(path)
    return f"{n / 1e6:.1f} MB" if n >= 1e5 else f"{max(1, round(n / 1e3))} kB"


def add_downloads(viewer_path, out=None):
    """Put a Downloads section under the header of a viewer's side panel: the project's print files (every out/*.3mf),
    its bill of materials (out/bom.md, and DigiKey carts where it has them) with a link to its page on the parts
    lists, and, for a light built on the V2 control board, the board's carts and Gerbers. It lists what is in out/
    when it runs, so call it last, after the run has written its print files and BOM. Running it again replaces the
    section. `out` is the project's out/ folder, if the viewer isn't in it (the house numbers' out/viewer/)."""
    from html import escape
    here = os.path.dirname(os.path.abspath(viewer_path))
    out = os.path.abspath(out or here)
    project = os.path.basename(os.path.dirname(out))
    hw = os.path.dirname(os.path.dirname(out))
    pp = _parts_page_lists()
    board = {key: b for key, _, b in pp.PROJECTS}.get(project, False)

    def rel(p):
        return os.path.relpath(p, here).replace(os.sep, "/")

    def link(path, label, download=True):
        size = f" <small>{_size(path)}</small>" if download else ""
        attr = " download" if download else ""
        return (f'<li><a href="{escape(rel(path))}"{attr}>{DL_ICON if download else ""}'
                f'<span>{escape(label)}</span>{size}</a></li>')

    stems = (os.path.basename(viewer_path).removesuffix("_viewer.html") + "_", project.replace("-", "_") + "_")
    prints = []
    for f in sorted(glob.glob(os.path.join(out, "*.3mf"))):
        name = os.path.basename(f)[:-4]
        name = next((name[len(s):] for s in stems if name.startswith(s)), name).replace("_", " ")
        name = " ".join(w.upper() if w in ("pla", "petg", "asa") else w for w in name.split())
        prints.append(link(f, name[:1].upper() + name[1:] + " · 3MF"))
    parts = []
    if os.path.exists(os.path.join(out, "bom.md")):
        parts.append(link(os.path.join(out, "bom.md"), "Bill of materials · Markdown"))
    for f in sorted(glob.glob(os.path.join(out, "digikey_*.csv"))):
        cart = os.path.basename(f)[len("digikey_"):-4]
        parts.append(link(f, f"DigiKey cart: {pp.V1_CARTS.get(cart, cart.replace('_', ', '))}"))
    page = os.path.join(hw, "system", "out", "parts.html")
    if os.path.exists(page):
        parts.append(f'<li><a href="{escape(rel(page))}#{project}"><span>All its parts, with prices →</span></a></li>')
    boards = []
    if board:
        bout = os.path.join(hw, "board-v2", "out")
        for cart, label in pp.BOARD_CARTS:
            for shop, shop_name in (("digikey", "DigiKey"), ("mouser", "Mouser")):
                f = os.path.join(bout, f"{cart}-{shop}.csv")
                if os.path.exists(f):
                    boards.append(link(f, f"{label}: {shop_name} cart"))
        boards += [link(f, "Gerbers · zip") for f in sorted(glob.glob(os.path.join(bout, "*-gerbers.zip")))]

    body = [DL_START, '<section class="dl">', DL_CSS, "<h2>Downloads</h2>"]
    if prints:
        body += ["<h3>Print files</h3>", "<ul>", *prints, "</ul>"]
    if parts:
        body += ["<h3>Parts</h3>", "<ul>", *parts, "</ul>"]
    if boards:   # open when the board's carts are the light's only BOM (V2 itself)
        body += ["<details>" if parts[:-1] else "<details open>", f"<summary>The V2 control board: carts and Gerbers ({len(boards)})</summary>",
                 "<ul>", *boards, "</ul>", "</details>"]
    body += ["</section>", DL_END]
    block = "\n".join(body)

    doc = open(viewer_path, encoding="utf-8").read()
    if DL_START in doc:
        a, b = doc.index(DL_START), doc.index(DL_END) + len(DL_END)
        doc = doc[:a] + block + doc[b:]
    else:
        panel = doc.index('<aside class="panel">')
        at = doc.index("</header>", panel) + len("</header>")
        doc = doc[:at] + "\n\n    " + block + doc[at:]
    with open(viewer_path, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print(f"  added downloads to {os.path.relpath(os.path.abspath(viewer_path), os.path.dirname(out))}: {len(prints)} print files, "
          f"{len(parts)} parts links, {len(boards)} board files", file=sys.stderr)


CART_HEADER = ["Digi-Key Part Number", "Manufacturer", "Manufacturer Part Number", "Quantity",
               "Customer Reference", "Description"]


def bom_rows():
    import csv
    return list(csv.DictReader(open(os.path.join(HERE, "bom.csv"), encoding="utf-8")))


def used_in(r, v):
    """Whether bom.csv row r is part of version v ("for" holds versions, "smart" or "all")."""
    tags = {"all": {k for k, _ in VARIANTS}, "smart": set(SMART), "light": set(LIGHTS)}
    return any(v in tags.get(t, {t}) for t in r["for"].split())


def from_digikey(r):
    return r["where"].startswith("DigiKey")


def write_cart(mix, path, without=()):
    """One DigiKey upload file for a set of lights, e.g. mix={"pixel": 2, "rgbw": 1}. Quantities
    add up over the lights, except consumables: one bottle of coating does them all. `without`
    leaves out bom.csv keys you're buying elsewhere."""
    import csv
    lines = []
    for r in bom_rows():
        if not from_digikey(r) or r["key"] in without:
            continue
        lights = sum(n for v, n in mix.items() if used_in(r, v))
        if lights:
            lines.append((r, int(r["qty"]) * (1 if r["section"] == "consumables" else lights)))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(CART_HEADER)
        for r, qty in lines:
            w.writerow([r["digikey_pn"], r["manufacturer"], r["mpn"], qty, f"spotlight-{r['key']}", r["item"]])
    cost = sum(qty * float(r["approx_usd"]) for r, qty in lines if r["approx_usd"])
    unpriced = [r["item"].lower() for r, _ in lines if not r["approx_usd"]]
    print(f"  wrote {os.path.relpath(path, HERE)}: {len(lines)} lines, about ${cost:.0f}"
          + (f" plus the {', '.join(unpriced)}" if unpriced else ""), file=sys.stderr)


def write_bom(parts, out_dir):
    """out/bom.md (per light, for each version) and out/digikey_<version>.csv, a cart file for
    DigiKey's upload tool. Bought parts come from bom.csv; printed parts and grams from the model."""
    import csv
    rows = bom_rows()

    def cell(s):
        return s.replace("|", "\\|")

    md = ["# Landscape Spotlight: bill of materials", "",
          "Generated by `spotlight.py` from `bom.csv` and the model. Quantities are for one light.",
          "Prices are rough (US dollars, looked up 2026-11-19); DigiKey shows live prices and stock",
          "when you upload the cart file for your version (`digikey_<version>.csv`).", ""]
    for v, label in VARIANTS:
        printed = [p for p in PARTS if p["kind"] == "printed" and in_variant(p, v)]
        dk = [r for r in rows if used_in(r, v) and from_digikey(r)]
        other = [r for r in rows if used_in(r, v) and not from_digikey(r)]
        grams = [(p["label"], parts[p["key"]].volume() / 1000 * ASA_DENSITY) for p in printed]
        cost = sum(int(r["qty"]) * float(r["approx_usd"]) for r in dk if r["approx_usd"])
        unpriced = [r["item"].lower() for r in dk if not r["approx_usd"]]
        md += [f"## {label}", "",
               f"Printed: {len(grams)} parts, about {sum(g for _, g in grams):.0f} g of ASA. "
               f"From DigiKey: {len(dk)} line{'s' * (len(dk) != 1)}, about ${cost:.0f}"
               + (f" plus the {', '.join(unpriced)}." if unpriced else "."), "",
               "| Printed part | ASA |", "| --- | ---: |"]
        md += [f"| {name} | {g:.0f} g |" for name, g in grams]
        md += ["", "| From DigiKey | Qty | Part | DigiKey | ≈ each | Notes |", "| --- | ---: | --- | --- | ---: | --- |"]
        md += [f"| {cell(r['item'])} | {r['qty']} | {cell(r['manufacturer'])} {cell(r['mpn'])} | "
               f"{r['digikey_pn'] or 'search the part number'} | {'$' + r['approx_usd'] if r['approx_usd'] else ''} | "
               f"{cell(r['notes'])} |" for r in dk]
        md += ["", "| Elsewhere | Qty | What to get | Where | Notes |", "| --- | ---: | --- | --- | --- |"]
        md += [f"| {cell(r['item'])} | {r['qty']} | {cell(r['spec'])} | {cell(r['where'])} | {cell(r['notes'])} |"
               for r in other]
        md.append("")
        with open(os.path.join(out_dir, f"digikey_{v}.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(CART_HEADER)
            for r in dk:
                w.writerow([r["digikey_pn"], r["manufacturer"], r["mpn"], r["qty"], f"spotlight-{r['key']}", r["item"]])
        print(f"  {label}: {len(dk)} DigiKey lines, about ${cost:.0f}; {len(other)} lines elsewhere", file=sys.stderr)
    with open(os.path.join(out_dir, "bom.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print(f"  wrote {os.path.relpath(os.path.join(out_dir, 'bom.md'), HERE)} and digikey_<version>.csv", file=sys.stderr)


def render_previews(parts):
    """Static PNGs (pyvista, off-screen) - assembled, and a section through the light axis."""
    import pyvista as pv
    pv.OFF_SCREEN = True
    colors = {"printed": "#4b4239", "printed_light": "#d9d4c7", "printed_stake": "#3d443a", "printed_accent": "#b8742d",
              "glass": "#bfe3ee", "rubber": "#151515", "aluminium": "#b9bcc0", "led": "#fff4d6",
              "ceramic": "#f1efe8", "nylon": "#202020", "steel": "#8d9096", "pcb": "#1f5a40", "module": "#2d4a6b",
              "wire_red": "#b3261e", "wire_black": "#2a2a2a", "wire_signal": "#d4a017", "wire_5v": "#e0791a", "wire_d0": "#2f6fb3",
              "pcb_black": "#1d1f1e", "glass_frost": "#e8eeee",
              "phosphor": "#f2c14e"}

    def to_pv(m):
        v, f = m.to_mesh().vert_properties[:, :3], m.to_mesh().tri_verts
        return pv.PolyData(np.asarray(v, dtype=float), np.c_[np.full(len(f), 3), f].ravel())

    tilt = 30
    for v, _label in VARIANTS:
        for name, clip in (("assembled", False), ("section", True)):
            pl = pv.Plotter(window_size=(1400, 1100))
            pl.set_background("#eef0ea")
            for p in PARTS:
                if not in_variant(p, v):
                    continue
                m = parts[p["key"]]
                w = head_to_world(m, tilt) if p["frame"] == "head" else m
                if clip:
                    w = w.trim_by_plane((-1, 0, 0), 0.0)        # keep x < 0
                    if w.is_empty():
                        continue
                op = {"glass": 0.35, "glass_frost": 0.7}.get(p["mat"], 1.0)
                pl.add_mesh(to_pv(w), color=colors[p["mat"]], opacity=op, smooth_shading=True, split_sharp_edges=True,
                            specular=0.3)
            if v in LIGHTS:
                pl.camera_position = [(330, -280, 170), (0, 45, 30), (0, 0, 1)] if not clip else [(420, 55, 55), (0, 55, 30), (0, 0, 1)]
            else:
                pl.camera_position = [(230, -330, 120), (0, -55, 12), (0, 0, 1)] if not clip else [(330, -55, 30), (0, -55, 25), (0, 0, 1)]
            pl.screenshot(os.path.join(OUT, f"preview_{v}_{name}.png"))
            pl.close()


# ================================================================= print files
FIT_Z0 = THREAD_Z0 - 2.0        # the thread + seal test ring is the body above this
BED = 256.0                     # Bambu P2S
PART_GAP = 8.0


def thread_test(body_m):
    """The top of the body on its own: thread, glass clips, lens seat, O-ring groove and a short
    piece of the bore. It isn't part of the light. It lets the bezel, glass and seal fits be
    tried in a short print before printing the whole body."""
    return (body_m ^ box(-60, -60, FIT_Z0, 60, 60, CLIP_TOP + 1)).translate((0, 0, -FIT_Z0))


# the print file's filaments, from make_bambu_config.py pla petg: 1 Bambu PLA Basic, 2 Bambu PETG Translucent
PRINT_CONFIG = os.path.join(HERE, "bambu_p2s_pla_petg.config")
FIL_PLA, FIL_PETG = 1, 2


def print_plates(parts):
    """[(plate name, [(object name, manifold in its print pose)])]. Plate 1 is quick and
    checks the fits that matter most; plate 2 is the rest of the light; plate 3 is the pixel
    insert, which also fits a body printed before the glass clips; plate 4 is the tee pod and
    its lid; plate 5 is the sample lens, in filament 2 (translucent PETG). Each part is on one plate.
    Bambu Studio refuses names with any of <>:/\\|?*" in them."""
    return [
        ("1 Fit test (thread, glass clips, seal, shroud snap)", [
            ("Body top (fit test only)", thread_test(parts["body"])),
            ("Bezel", parts["bezel"].rotate((180, 0, 0))),          # neck down
            ("Glare shroud", parts["shroud"]),
        ]),
        ("2 Body, ring and bulb inserts, stake", [
            ("Body", parts["body"]),                                # back on the bed
            ("Electronics sled", parts["sled"]),
            ("Ring holder", parts["ring_holder"]),                  # deck down
            ("Bulb carrier", parts["carrier"]),                     # back end down
            ("Ground stake", parts["stake"].rotate((90, 0, 0))),    # -Y face on the bed
            ("Tilt knob", knob_local()),
        ]),
        ("3 Pixel insert (sled and bracket)", [
            ("Pixel sled", parts["pixel_sled"].rotate((-90, 0, 0))),  # flat, board face down
            ("Pixel bracket", parts["pixel_bracket"]),              # panel down
        ]),
        ("4 Tee pod (pod and lid)", [
            ("Tee pod", pod()),                                     # floor on the bed
            ("Pod lid", pod_lid()),                                 # drip edge down
        ]),
        ("5 Sample lens (translucent PETG)", [
            ("Sample lens", printed_lens().translate((0, 0, -SEAT_Z)), {"extruder": FIL_PETG, **LENS_PRINT}),
        ]),
    ]


def write_3mf(plates, path, config):
    """One Bambu Studio project, one build plate per entry in plates, parts centred on each.
    Each object is (name, manifold) or (name, manifold, {Bambu Studio setting: value})."""
    sys.path.insert(0, os.path.join(HERE, "..", "common"))
    import printfile as M         # imported late: it changes manifold's default circle segments
    bad = set('<>:/\\|?*"')
    for name in [p for p, _ in plates] + [o[0] for _, objs in plates for o in objs]:
        assert not bad & set(name), f"Bambu Studio won't open a name with {''.join(sorted(bad & set(name)))}: {name!r}"
    placed = []
    for pi, (pname, objs) in enumerate(plates):
        meshes = []
        for name, m, *settings in objs:               # (name, manifold[, per-object settings])
            v, f = M.mesh_arrays(m)
            meshes.append([name, v - v.min(0), f, settings[0] if settings else {}])
        spots, n = M._pack([(v[:, 0].max(), v[:, 1].max()) for _, v, _, _ in meshes], M.BED, PART_GAP)
        assert n == 1, f"{pname}: needs {n} build plates"
        for mesh, (_s, _x, _y, turned) in zip(meshes, spots):
            if turned:
                v = mesh[1]
                v = np.c_[v[:, 1], -v[:, 0], v[:, 2]]
                mesh[1] = v - v.min(0)
        lo = np.min([(x, y) for _s, x, y, _t in spots], axis=0)
        hi = np.max([(x + mesh[1][:, 0].max(), y + mesh[1][:, 1].max()) for mesh, (_s, x, y, _t) in zip(meshes, spots)], axis=0)
        shift = BED / 2 - (lo + hi) / 2
        for mesh, (_s, x, y, _t) in zip(meshes, spots):
            placed.append((tuple(mesh), (pi, x + shift[0], y + shift[1])))
        print(f"  {pname}: {len(objs)} parts, {hi[0] - lo[0]:.0f} x {hi[1] - lo[1]:.0f} mm", file=sys.stderr)
    M._write_bambu_3mf(path, placed, len(plates), config=config, plate_names=[p for p, _ in plates])
    print(f"  wrote {os.path.relpath(path, HERE)}", file=sys.stderr)


def cart_main(args):
    """python spotlight.py cart pixel=2 rgbw=1 [--without ring_rgbw]"""
    import argparse
    versions = [k for k, _ in VARIANTS]
    ap = argparse.ArgumentParser(prog="spotlight.py cart",
                                 description="Write one DigiKey upload file for a set of lights.")
    ap.add_argument("mix", nargs="+", metavar="VERSION=COUNT", help=f"versions: {', '.join(versions)}")
    ap.add_argument("--without", nargs="+", default=[], metavar="KEY",
                    help="bom.csv keys to leave out, for parts you're buying elsewhere")
    a = ap.parse_args(args)
    mix = {}
    for item in a.mix:
        v, _, n = item.partition("=")
        if v not in versions or not n.isdigit() or int(n) < 1:
            ap.error(f"{item!r}: expected VERSION=COUNT with VERSION one of {', '.join(versions)}")
        mix[v] = mix.get(v, 0) + int(n)
    keys = {r["key"] for r in bom_rows()}
    for k in a.without:
        if k not in keys:
            ap.error(f"--without {k}: not a key in bom.csv")
    name = "_".join(f"{n}{v}" for v, n in mix.items())
    write_cart(mix, os.path.join(OUT, f"digikey_{name}.csv"), a.without)


if __name__ == "__main__":
    if sys.argv[1:2] == ["cart"]:
        cart_main(sys.argv[2:])
        sys.exit()
    parts = build()
    problems = checks(parts)
    for p in problems:
        print("  CHECK:", p, file=sys.stderr)
    write_viewer(parts, os.path.join(OUT, "spotlight_viewer.html"))
    write_bom(parts, OUT)
    write_3mf(print_plates(parts), os.path.join(OUT, "spotlight_pla_fit_check.3mf"), PRINT_CONFIG)
    render_previews(parts)
    add_downloads(os.path.join(OUT, "spotlight_viewer.html"))   # last: it lists the print files and BOM this run wrote
