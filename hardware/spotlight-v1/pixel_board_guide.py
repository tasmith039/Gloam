"""
Build guide for the pixel insert's board: one ElectroCookie 2 x 1.5 in board, hole by hole.

Everything drawn here comes from the layout in spotlight.py (PX_LEADS, PX_BUSES, PX_WIRES, PX_BELOW,
px_routes, px_hole), the same data the 3D model and px_layout_check() use, so the picture, the hole
lists and the fit check can't disagree.

Run:   ../../.venv/bin/python pixel_board_guide.py   ->  out/pixel_board_guide.html
"""
import html
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spotlight as S  # noqa: E402

OUT = os.path.join(HERE, "out", "pixel_board_guide.html")
W, L = S.PX_BOARD_W, S.PX_BOARD_L
NETS = {  # net: (css class, name in the text)
    "12V": ("n12", "12 V"), "GND": ("ngnd", "ground"), "5V": ("n5", "5 V"),
    "D0": ("nd0", "XIAO data (3.3 V)"), "DATA": ("ndata", "pixel data (5 V)"), "DIN": ("ndata", "pixel data, after R1"),
    "AC1": ("nac", "cable, before the bridge"), "AC2": ("nac", "cable, before the bridge"),
    "CBL": ("ncbl", "cable +, before the fuse"),
}


def uv(x, z):
    """Card-local (x, z) to the drawing: u along the board from column 1 (the lens end), v across from row J's edge."""
    return S.PX_BOARD_Z1 - z, x + W / 2


def huv(h):
    return uv(*S.px_hole(h))


def f(n):
    return f"{n:.2f}".rstrip("0").rstrip(".")


def uses():
    """hole -> (net, what), exactly as px_layout_check() builds it."""
    u = {}
    for h, net, what in S.PX_LEADS:
        u[h] = (net, what)
    for net, hs in S.PX_BUSES:
        for h in hs:
            u[h] = (net, "bare bus" if not (net == "5V" and h == "A8") else "5 V bus, insulated end")
    for net, a, b in S.PX_WIRES:
        for h, other in ((a, b), (b, a)):
            if not h.startswith("XIAO:"):
                u[h] = (net, f"wire to {other.replace('XIAO:', 'XIAO ')}")
    for net, h, what in S.PX_BELOW:
        u[h] = (net, what + " (from below)")
    return u


# where each conductor from below is labelled, outside the board: hole -> (u, v, text)
CALLOUTS = {"I2": (8.6, -5.0, "cable +"), "H9": (20.5, -10.6, "cable −"), "I10": (28.0, -7.8, "pixel data"),
            "J11": (35.4, -5.0, "pixel ground"), "J16": (41.8, -10.6, "XIAO D0"), "J17": (49.6, -7.8, "XIAO GND"),
            "A9": (32.0, 46.5, "pixel 12 V"), "B8": (17.0, 46.5, "XIAO 5V")}


def leader_end(h):
    """Where the leader line from a hole meets its callout's text."""
    tu, tv, _ = CALLOUTS[h]
    return tu, tv + (0.6 if tv < 0 else -1.6)


ROUTE_KEY = {"A8-A11": "bus5", "cap+-D9": "cap", "cap--B7": "cap"}     # route -> the part it belongs to


def board_svg(step_of, rings):
    """The board with every part on it. step_of maps each part's key to the build step that adds it, and
    each part is a <g data-s=step data-k=key>, so the page can show the board as it is at any step;
    rings maps a step to the holes it works on, drawn as rings on top."""
    u_all = uses()
    strip_net = {}
    for h, (net, _) in u_all.items():
        strip_net[S.px_strip(h)] = net
    o = []
    add = o.append
    add('<svg class="board" viewBox="-9 -13 69 66" role="img" aria-labelledby="bt bd">')
    add('<title id="bt">Component side of the board, column 1 on the left</title>')
    add('<desc id="bd">Every part, wire and bus on the ElectroCookie board, by hole. Tinted strips show what each '
        'joined strip carries.</desc>')
    # ends
    add('<text class="end" x="-7.6" y="19" transform="rotate(-90 -7.6 19)">HOOD END · column 1</text>')
    add(f'<text class="end" x="{f(L + 7.9)}" y="19" transform="rotate(90 {f(L + 7.9)} 19)">BACK WALL · column 17</text>')
    # board
    add(f'<rect class="pcb" x="0" y="0" width="{f(L)}" height="{f(W)}" rx="2.2"/>')
    for cu, cv, r in ((1.6, 1.6, 1.1), (L - 1.6, 1.6, 1.1), (1.6, W - 1.6, 1.1), (L - 1.6, W - 1.6, 1.1),
                      (huv("F1")[0] - 1.4, W / 2, 1.6), (huv("F17")[0] + 1.4, W / 2, 1.6)):
        add(f'<circle class="mount" cx="{f(cu)}" cy="{f(cv)}" r="{r}"/>')
    # strips (the gold bars on the back), tinted by what they carry
    for c in range(1, 18):
        for half, rows in (("top", "JF"), ("bottom", "EA")):
            u0, v0 = huv(f"{rows[0]}{c}")
            _, v1 = huv(f"{rows[1]}{c}")
            net = strip_net.get((c, half))
            cls = f"strip {NETS[net][0]}" if net else "strip spare"
            add(f'<rect class="{cls}" x="{f(u0 - 0.95)}" y="{f(min(v0, v1) - 0.95)}" width="1.9" '
                f'height="{f(abs(v1 - v0) + 1.9)}" rx="0.95"/>')
    # holes and labels
    for c in range(1, 18):
        for r in S.PX_ROWS:
            cu, cv = huv(f"{r}{c}")
            add(f'<circle class="pad" cx="{f(cu)}" cy="{f(cv)}" r="0.78"/><circle class="drill" cx="{f(cu)}" cy="{f(cv)}" r="0.42"/>')
        cu, _ = huv(f"A{c}")
        add(f'<text class="lab" x="{f(cu)}" y="-1.2" text-anchor="middle">{c}</text>')
        add(f'<text class="lab" x="{f(cu)}" y="{f(W + 2.4)}" text-anchor="middle">{c}</text>')
    for r in S.PX_ROWS:
        _, cv = huv(f"{r}1")
        add(f'<text class="lab" x="-1.4" y="{f(cv + 0.5)}" text-anchor="end">{r}</text>')
        add(f'<text class="lab" x="{f(L + 1.4)}" y="{f(cv + 0.5)}">{r}</text>')

    # parts, each in a group tagged with the step that adds it
    def start(key):
        assert key in step_of, f"no build step adds {key}"
        add(f'<g data-s="{step_of[key]}" data-k="{key}">')

    def stop():
        add('</g>')

    def rect(cls, x0, x1, z0, z1, rx=0.4, extra=""):
        (ua, va), (ub, vb) = uv(x0, z1), uv(x1, z0)
        return f'<rect class="{cls}" x="{f(ua)}" y="{f(va)}" width="{f(ub - ua)}" height="{f(vb - va)}" rx="{rx}"{extra}/>'

    # 470 uF, lying, stripe (-) toward row A
    start("cap")
    cx0, cx1 = S.PX_CAP_X - 4.0, S.PX_CAP_X + 4.0
    add(rect("cap", cx0, cx1, S.PX_CAP_Z, S.PX_CAP_Z + S.PX_CAP_L - 0.5, rx=1.6))
    add(rect("capstripe", cx1 - 1.6, cx1 - 0.2, S.PX_CAP_Z + 1.2, S.PX_CAP_Z + S.PX_CAP_L - 1.7, rx=0.5))
    cu, cv = uv(S.PX_CAP_X - 0.9, S.PX_CAP_Z + S.PX_CAP_L / 2)
    add(f'<text class="ptxt" x="{f(cu)}" y="{f(cv + 0.5)}" text-anchor="middle">470 µF  8 × 20  (lying)</text>')
    for i in range(4):
        su, sv = uv(cx1 - 0.9, S.PX_CAP_Z + 3.5 + i * 4.3)
        add(f'<text class="stripe-minus" x="{f(su)}" y="{f(sv + 0.45)}" text-anchor="middle">−</text>')
    stop()
    # polyfuse standing in G1-G2, seen from above: the disc edge-on along row G
    start("fuse")
    fx0, fx1, fz0, fz1 = next(b for n, b, _ in S.PX_FOOTPRINTS if n == "polyfuse")
    add(rect("fusetop", fx0, fx1, fz0, fz1, rx=1.2))
    cu, cv = uv((fx0 + fx1) / 2, (fz0 + fz1) / 2)
    add(f'<text class="fusetxt" x="{f(cu)}" y="{f(cv + 0.35)}" text-anchor="middle">polyfuse</text>')
    stop()
    # 0.1 uF
    start("c01")
    x0, x1, z0, z1 = S.PX_C01
    add(rect("c01", x0, x1, z0, z1, rx=0.8))
    stop()
    # R-78E standing in E3-E5, seen from above: its marking face toward row A, its body over the centre gap
    start("reg")
    x0, x1, z0, z1 = S.PX_REG
    add(rect("reg", x0, x1, z0, z1, rx=0.3))
    (fa, fv), (fb, _) = uv(x1, z1), uv(x1, z0)
    add(f'<line class="regface" x1="{f(fa + 0.4)}" y1="{f(fv - 0.3)}" x2="{f(fb - 0.4)}" y2="{f(fv - 0.3)}"/>')
    for h, n in zip(S.PX_REG_PINS, "123"):
        hu, hv = huv(h)
        add(f'<rect class="regpin" x="{f(hu - 0.35)}" y="{f(hv - 0.125)}" width="0.7" height="0.25"/>')
        add(f'<text class="ptxt small" x="{f(hu)}" y="{f(hv - 0.75)}" text-anchor="middle">{n}</text>')
    cu = (fa + fb) / 2
    _, tv = uv(x0, 0)
    add(f'<text class="ptxt" x="{f(cu)}" y="{f(tv + 2.3)}" text-anchor="middle">R-78E</text>')
    add(f'<text class="ptxt small" x="{f(cu)}" y="{f(tv + 3.8)}" text-anchor="middle">standing</text>')
    add(f'<text class="regmark" x="{f(cu)}" y="{f(fv - 0.85)}" text-anchor="middle">marking side</text>')
    stop()
    # 74HCT125, notch toward column 17
    start("dip")
    add(rect("dip", -S.DIP_W / 2, S.DIP_W / 2, S.PX_DIP_Z, S.PX_DIP_Z + S.DIP_L, rx=0.4))
    nu, nv = uv(0, S.PX_DIP_Z)
    add(f'<path class="notch" d="M {f(nu)} {f(nv - 1.1)} A 1.1 1.1 0 0 0 {f(nu)} {f(nv + 1.1)}"/>')
    p1u, p1v = huv("F17")
    add(f'<circle class="pin1" cx="{f(p1u - 1.2)}" cy="{f(p1v + 1.0)}" r="0.42"/>')
    cu, cv = uv(0, S.PX_DIP_Z + S.DIP_L / 2)
    add(f'<text class="ptxt" x="{f(cu)}" y="{f(cv + 0.5)}" text-anchor="middle">74HCT125</text>')
    for p, h in S.PX_DIP_HOLES.items():
        hu, hv = huv(h)
        dv = 1.65 if h[0] == "F" else -1.15
        add(f'<text class="pinno" x="{f(hu)}" y="{f(hv + dv)}" text-anchor="middle">{p}</text>')
    stop()
    # the bridge's diodes and R1, lying flat; a band marks each diode's cathode
    for ref, a, b, band in S.PX_AXIAL:
        start(ref)
        p0, p1, r, legs = S.px_axial_geom(ref, a, b)
        for leg in legs:
            d = " ".join(("M" if i == 0 else "L") + " {} {}".format(*map(f, uv(x, z))) for i, (x, _, z) in enumerate(leg))
            add(f'<path class="leg" d="{d}"/>')
        (ua, va), (ub, vb) = uv(p0[0], p0[2]), uv(p1[0], p1[2])
        u0, u1 = min(ua, ub), max(ua, ub)
        cls = "res" if ref.startswith("R") else "diode"
        add(f'<rect class="{cls}" x="{f(u0)}" y="{f(va - r)}" width="{f(u1 - u0)}" height="{f(2 * r)}" rx="{f(r * 0.6)}"/>')
        if band:
            bu = ub if band == b else ua                        # the band sits at the cathode end of the body
            bu = bu - 0.9 if bu > (u0 + u1) / 2 else bu + 0.3
            add(f'<rect class="band" x="{f(bu)}" y="{f(va - r)}" width="0.6" height="{f(2 * r)}"/>')
        tu = (u0 + u1) / 2
        tv = va + (-r - 0.5 if ref != "R1" else -r - 0.5)
        add(f'<text class="axlab" x="{f(tu)}" y="{f(tv)}" text-anchor="middle">{ref}{" 330 Ω" if ref == "R1" else ""}</text>')
        stop()

    # wires: casing under colour, round ends
    def path(pts):
        return " ".join(("M" if i == 0 else "L") + f" {f(a)} {f(b)}" for i, (a, b) in enumerate(uv(x, z) for x, _, z in pts))
    for (net, a, b), pts in S.px_routes().items():
        cls = NETS[net][0]
        sleeve = " sleeve" if a == "cap-" else ""
        lead = " lead" if a.startswith("cap") else ""
        start(ROUTE_KEY.get(f"{a}-{b}", f"w:{a}-{b}"))
        add(f'<path class="wcase{lead}{sleeve}" d="{path(pts)}"/><path class="wire {cls}{lead}{sleeve}" d="{path(pts)}"/>')
        for h in (a, b):
            if h[0] in S.PX_ROWS and h[1:].isdigit():
                hu, hv = huv(h)
                add(f'<circle class="joint {cls}" cx="{f(hu)}" cy="{f(hv)}" r="0.55"/>')
        stop()
    # bare buses
    for net, hs in S.PX_BUSES:
        start("bus5" if net == "5V" else "busGND")
        bare = [h for h in hs if not (net == "5V" and h == "A8")]
        d = " ".join(("M" if i == 0 else "L") + " {} {}".format(*map(f, huv(h))) for i, h in enumerate(bare))
        add(f'<path class="bus" d="{d}"/>')
        for h in bare:
            hu, hv = huv(h)
            add(f'<circle class="solder" cx="{f(hu)}" cy="{f(hv)}" r="0.5"/>')
        stop()
    # conductors from below, with callouts outside the board
    for net, h, what in S.PX_BELOW:
        hu, hv = huv(h)
        cls = NETS[net][0]
        tu, tv, text = CALLOUTS[h]
        start(f"below:{h}")
        lu, lv = leader_end(h)
        add(f'<line class="leader" x1="{f(hu)}" y1="{f(hv)}" x2="{f(lu)}" y2="{f(lv)}"/>')
        add(f'<circle class="below {cls}" cx="{f(hu)}" cy="{f(hv)}" r="1.05"/>')
        add(f'<path class="below-x" d="M {f(hu - 0.55)} {f(hv - 0.55)} L {f(hu + 0.55)} {f(hv + 0.55)} '
            f'M {f(hu + 0.55)} {f(hv - 0.55)} L {f(hu - 0.55)} {f(hv + 0.55)}"/>')
        add(f'<text class="call" x="{f(tu)}" y="{f(tv)}" text-anchor="middle">{text} · {h}</text>')
        stop()
    # the holes each step works on, ringed on top while that step is showing
    for st, hs in rings.items():
        add(f'<g class="hl" data-s="{st}">')
        for h in hs:
            hu, hv = huv(h)
            add(f'<circle class="hlring" cx="{f(hu)}" cy="{f(hv)}" r="1.45"/>')
        add('</g>')
    add('</svg>')
    return "\n".join(o)


def under_svg():
    """Every conductor that comes up through the card into the board, from PX_BELOW, grouped by cable."""
    below = {h: (net, what) for net, h, what in S.PX_BELOW}
    groups = [("THE LIGHT'S CABLE, FROM THE GLAND", [("I2", "cable +", None), ("H9", "cable −", None)]),
              ("THE PIXEL STRING'S CABLE", [("A9", "pixel 12 V", None), ("J11", "pixel ground", None),
                                            ("I10", "pixel data", None)]),
              ("THE XIAO'S LEAD (THE XIAO ISN'T PLACED YET)", [("B8", "XIAO 5V pin", None), ("J17", "XIAO GND pin", None),
                                                              ("J16", "XIAO D0 pin", None)])]
    assert sorted(h for _, rows in groups for h, _, _ in rows) == sorted(below), "under_svg is missing a PX_BELOW wire"
    o, y = [], 0.0
    for title, rows in groups:
        o.append(f'<text class="grp" x="1" y="{f(y + 2.2)}">{html.escape(title)}</text>')
        y += 7.0
        for h, label, inline in rows:
            cls = NETS[below[h][0]][0]
            o.append(f'<text class="ulab" x="1" y="{f(y + 0.8)}">{html.escape(label)}</text>')
            o.append(f'<path class="wcase" d="M 34 {f(y)} L 96 {f(y)}"/><path class="wire {cls}" d="M 34 {f(y)} L 96 {f(y)}"/>')
            if inline == "polyfuse":
                o.append(f'<rect class="fuse" x="52" y="{f(y - 3)}" width="9" height="6" rx="1.2"/>')
                o.append(f'<text class="ulab small" x="56.5" y="{f(y + 5.6)}" text-anchor="middle">polyfuse MF-R050, in heat-shrink</text>')
            o.append(f'<path class="arrow {cls}" d="M 96 {f(y - 2)} L 99 {f(y)} L 96 {f(y + 2)} Z"/>')
            o.append(f'<text class="ulab strong" x="101" y="{f(y + 0.75)}">{h}</text>')
            y += 8.0 if inline else 6.5
        y += 1.5
    head = (f'<svg class="under" viewBox="0 0 120 {f(y)}" role="img" aria-labelledby="ut">'
            '<title id="ut">Wires that come up through the card, and the hole each one goes into</title>')
    return "\n".join([head] + o + ['</svg>'])


def pretty(t):
    return t.replace(" uF", " µF").replace(" ohm", " Ω").replace(" - ", " − ").replace("cable -", "cable −").replace("470 µF -", "470 µF −")


def hole(h, net):
    return f'<code class="h {NETS[net][0]}">{h}</code>'


def table():
    u = uses()
    rows = []
    for net in ("CBL", "AC1", "AC2", "12V", "GND", "5V", "D0", "DATA", "DIN"):
        cls, name = NETS[net]
        items = sorted(((h, what) for h, (n, what) in u.items() if n == net),
                       key=lambda t: (int(t[0][1:]), t[0][0]))
        cells = "".join(f'<li>{hole(h, net)} <span>{html.escape(pretty(w))}</span></li>' for h, w in items)
        title = {"AC1": "bridge input, + side (after the fuse)", "AC2": "cable − side, before the bridge"}.get(net, name)
        rows.append(f'<section class="netcard"><h3><span class="dot {cls}"></span>{html.escape(title)}</h3><ul>{cells}</ul></section>')
    return "\n".join(rows)


def is_hole(t):
    return t[:1] in S.PX_ROWS and t[1:].isdigit()


def st(part, sub, legs, how, changed=False, draw=(), ring=None, focus=None):
    """One build step: its part, the holes it goes from and to, and what it adds to the drawing (draw),
    which holes to ring (by default every hole in its legs) and which parts to light up (by default
    the ones it adds)."""
    if ring is None:
        ring = [t for a, b, _ in legs for t in (a, b) if t and is_hole(t)]
    return dict(part=part, sub=sub, legs=legs, how=how, changed=changed, draw=list(draw), ring=ring,
                focus=list(draw) if focus is None else focus)


def page():
    bad = S.px_layout_check()
    if bad:
        raise SystemExit("layout check failed: " + "; ".join(bad))
    u = uses()

    def H(h):
        return hole(h, u[h][0]) if h in u else f'<code class="h">{h}</code>'

    def end(t):
        return H(t) if is_hole(t) else f'<span class="src">{html.escape(t)}</span>'

    # the regulator's tight corner: its top edge on the marking side, against the body's bore
    x1 = S.PX_REG[1]
    def room(gap):
        return S.BORE_R - math.hypot(x1, S.PX_CARD_Y1 + gap + S.PERF_T + S.REG_H)
    r15, r10 = room(S.PERF_GAP), room(1.0)
    tight = (f"{abs(r15):.2f} mm into the bore with the board {S.PERF_GAP:g} mm off the card"
             if r15 < 0 else f"{r15:.2f} mm clear with the board {S.PERF_GAP:g} mm off the card")
    tight += f", and {r10:.2f} mm clear with it 1 mm off"

    plan = [
        "On the board, lowest parts first",
        st("74HCT125", "level shifter", [("F17", "F11", "pins 1–7"), ("E11", "E17", "pins 8–14")],
           "Across the centre gap, notch toward column 17, so pin 1 is in F17. No socket.", draw=["dip"],
           ring=[S.PX_DIP_HOLES[p] for p in range(1, 15)]),
        st("Bare tinned wire", "ground bus", [("G11", "G14", "")],
           "One piece, soldered in G11, G12, G13 and G14. It grounds the chip's spare gate 2.", draw=["busGND"],
           ring=["G11", "G12", "G13", "G14"]),
        st("Solid wire", "5 V bus", [("A8", "A17", "")],
           "Insulated from A8, along the board's edge past A9 and A10. Bare from A11, and soldered in every hole "
           "A11 to A17. It feeds pin 14 and turns gates 3 and 4 off.", draw=["bus5"],
           ring=["A8"] + [f"A{c}" for c in range(11, 18)]),
        st("1N5819, D1", "bridge", [("J1", "J5", "band at J5")],
           "Lying flat, its body over columns 2–4. It was J2 to J5; J1 makes room for the polyfuse on column 2.",
           changed=True, draw=["D1"]),
        st("1N5819, D3", "bridge", [("H6", "H1", "band at H1")],
           "Lying flat, its body over columns 3–5. It was H6 to H2, for the same reason.", changed=True, draw=["D3"]),
        st("1N5819, D2", "bridge", [("G9", "G5", "band at G5")],
           "Lying flat in row G. It was in row F; that row now stays clear for the 12 V wire beside the regulator.",
           changed=True, draw=["D2"]),
        st("1N5819, D4", "bridge", [("J6", "J9", "band at J9")],
           "Lying flat. Like D1, bend the leads right at the body.", draw=["D4"]),
        st("330 Ω resistor", "R1, pixel data", [("J15", "J10", "")],
           "Body along the board's top edge, just past row J, clear of the holes in between.", draw=["R1"]),
        st("0.1 µF ceramic", "on the 5 V", [("D7", "D8", "")], "Standing.", draw=["c01"]),
        st("Red wire", "12 V", [("A3", "C9", "")], "Along the row A edge.", draw=["w:A3-C9"]),
        st("Black wire", "ground", [("A4", "A7", "")], "Along the row A edge.", draw=["w:A4-A7"]),
        st("Orange wire", "5 V", [("A5", "C8", "")], "Along the row A edge.", draw=["w:A5-C8"]),
        st("Red wire", "12 V, bridge to the board", [("F5", "E9", "")],
           "Along row F over F6, F7 and F8, then across the centre gap into E9. It was G5 to E9; "
           "the regulator now stands on that route.", changed=True, draw=["w:F5-E9"]),
        st("Black wire", "ground, bridge to the chip", [("I6", "I11", "")],
           "Between rows H and I, past H9 and I10. It was G6 to I11; D2 now covers G6.", changed=True,
           draw=["w:I6-I11"]),
        st("Black wire", "ground, joins the halves", [("E7", "H11", "")],
           "Up over the end of the 74HCT125.", draw=["w:E7-H11"]),
        st("Black wire", "ground", [("H17", "H14", "")], "Arched over H15 and H16.", draw=["w:H17-H14"]),
        st("Trim the back", "", [],
           "Clip every lead flush, 1 mm or less. The board sits on these tails, and the lower it sits, the more "
           "room the regulator has."),
        "The tall parts",
        st("R-78E", "standing", [("E3", "", "pin 1, +in"), ("E4", "", "pin 2, ground"), ("E5", "", "pin 3, +5 V out")],
           "Marking toward row A, so the body leans back over the centre gap, its feet down on the board. Pin 1 is "
           "the left pin when you read the marking. Solder E4 only for now, and clip it.", changed=True,
           draw=["reg"]),
        st("Polyfuse", "MF-R050, standing", [("G2", "G1", "")],
           "Upright on its kinks, its face along row G, about 2 mm from the regulator's back. G2 is the cable side "
           "(I2's strip), G1 the bridge side. Solder G1 only for now.", changed=True, draw=["fuse"]),
        st("Test-fit", "", [],
           f"Sit the board on the card on its tape and slide the sled into the body. Two tight spots, both against "
           f"the body's bore. The regulator's top edge on the marking side: {tight}. The polyfuse's top: "
           "a dry fit with the sled in the body went in, but the board now sits on its tails "
           "and tape, a little higher, so check it again. If both clear, solder E3, E5 and G2 and clip them. If the regulator rubs, lay it flat: label up "
           "across columns 2–6, pins bent 90° into B3, B4 and B5, the same strips. If the fuse rubs, take it out, "
           "solder a wire link from G2 to G1, and put the fuse inline in the cable's + wire under the card, in "
           "heat-shrink.", changed=True, ring=["E3", "E5", "G1", "G2"], focus=["reg", "fuse"]),
        st("470 µF", "8 × 20 mm", [("D9", "", "+ lead"), ("B7", "", "− lead, sleeved")],
           "It has to be the 8 mm EEU-FR1E471L; a 10 mm one would hit the body's bore. Lay it over rows B–D of "
           "columns 10–17, stripe toward row A, leads toward column 9. Sleeve the − lead and run it over column 9. "
           "Clip both.", draw=["cap"]),
        st("Meter check", "power off", [],
           f"No short between {H('C9')} (12 V) and {H('A7')} (ground), or between {H('C8')} (5 V) and {H('A7')}. "
           f"Beeps: {H('E3')} to {H('C9')}, {H('E5')} to {H('C8')}, {H('E17')} (pin 14) to {H('C8')}, {H('F11')} "
           f"(pin 7) to {H('A7')}. On diode test, {H('I2')} to {H('C9')} and {H('H9')} to {H('C9')} each read about "
           "0.3 V one way and nothing the other.",
           ring=["C9", "A7", "C8", "E3", "E5", "E17", "F11", "I2", "H9"]),
        "Under the card, then mount it",
        st("Mount", "", [],
           "Tape the board to the card, column 1 toward the bracket. Push each wire below up through its hole in "
           "the card and the board, and solder it on top."),
        st("Light's cable", "from the gland", [("cable +", "I2", ""), ("cable −", "H9", "")],
           "Either way round: the bridge sorts it out.", draw=["below:I2", "below:H9"]),
        st("Pixel cable", "", [("pixel 12 V", "A9", ""), ("pixel ground", "J11", ""), ("pixel data", "I10", "")],
           "Use the string's input end: its arrows point away from the board. Wire colours vary between strings, so "
           "read the pads on the little board inside the first bullet (the body is clear): 12V or +, GND, and DI or "
           "DIN. On the first light's string, red is 12 V, green is data and white is ground. With data and ground "
           "swapped, the first pixel stays dark and the rest show random colours.", changed=True,
           draw=["below:A9", "below:J11", "below:I10"]),
        st("XIAO lead", "", [("XIAO 5V", "B8", ""), ("XIAO GND", "J17", ""), ("XIAO D0", "J16", "")],
           "The XIAO isn't placed yet, so leave its lead long. D0 is the corner pad at the USB-C end, across from "
           "5V. The firmware drives only D0; on another pad the level shifter's input floats and the pixels flicker "
           "on noise.", changed=True, draw=["below:B8", "below:J17", "below:J16"]),
        "First power",
        st("Power up", "bench supply", [],
           f"12 V, current limit about 0.3 A, either way round. {H('C8')} should read 5 V. With the XIAO flashed and "
           "on its lead, it should join Home Assistant and the pixels should answer. If they stay dark or show "
           "random colours, check the two steps before: the string's data and ground the right way round, its input "
           "end on the board, and the lead on D0.", ring=["C8"]),
    ]
    out, n, step_of, rings, focus = [], 0, {}, {}, {}
    for item in plan:
        if isinstance(item, str):
            out.append(f'<li class="phase"><h3>{html.escape(item)}</h3></li>')
            continue
        n += 1
        for k in item["draw"]:
            assert k not in step_of, f"{k} is added twice"
            step_of[k] = n
        rings[n] = item["ring"]
        focus[n] = item["focus"]
        legs_html = "".join(
            f'<div class="leg">{end(a)}' + (f'<span class="arr">→</span>{end(b)}' if b else "")
            + (f' <span class="what">{html.escape(w)}</span>' if w else "") + '</div>'
            for a, b, w in item["legs"]) or '<div class="leg none">—</div>'
        tag = '<span class="tag">changed</span>' if item["changed"] else ""
        sub_html = f'<span class="sub">{html.escape(item["sub"])}</span>' if item["sub"] else ""
        out.append(
            f'<li class="step{" changed" if item["changed"] else ""}" id="step-{n}" data-n="{n}"><div class="tick">'
            f'<input type="checkbox" id="s{n}" aria-label="Step {n} done"><label for="s{n}">{n}</label></div>'
            f'<div class="comp"><button class="goto" type="button" data-go="{n}" aria-label="Show step {n} on the board">'
            f'{html.escape(item["part"])}</button>{sub_html}{tag}</div>'
            f'<div class="legs">{legs_html}</div><p class="how">{item["how"]}</p></li>')
    board = board_svg(step_of, rings)
    return TEMPLATE.format(board=board, under=under_svg(), steps="\n".join(out), table=table(), nsteps=n,
                           focus=json.dumps(focus, separators=(",", ":")))


TEMPLATE = """<title>Pixel Light Board</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;600&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Sans+Condensed:wght@600;700&display=swap">
<style>
/* layout: one bench sheet; the board drawing full width first, then the build order beside the hole lists */
:root {{
  --bg: #f3f4f5; --surface: #ffffff; --fg: #1a1d21; --muted: #5b636d; --rule: #d9dde2; --accent: #a8740c;
  --pcb: #17191b; --pad: #c9a24a; --drill: #0c0d0e; --silk: #d8dadd;
  --n12: #d8392b; --ngnd: #1f2226; --ngnd-case: #a9afb6; --n5: #e8811c; --nd0: #2f73c9; --ndata: #e9b81f; --bus: #cfd3d8;
  --nac: #179c8c; --ncbl: #7a4fc4; --hl: #e0a000;
  --font: "IBM Plex Sans", "Helvetica Neue", Arial, sans-serif;
  --cond: "IBM Plex Sans Condensed", "Arial Narrow", Arial, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, Menlo, Consolas, monospace;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #111315; --surface: #1a1d20; --fg: #e6e8eb; --muted: #9aa3ad; --rule: #2d3237; --accent: #e0a93a;
  --pcb: #0b0c0d; --pad: #c9a24a; --drill: #050505; --silk: #c9ccd0;
  --n12: #ef5a4a; --ngnd: #2a2e33; --ngnd-case: #c3c9d0; --n5: #f39a3c; --nd0: #4d93e6; --ndata: #f2c93f; --bus: #d9dde2;
  --nac: #2bb5a4; --ncbl: #a283e6; --hl: #ffc23a; color-scheme: dark; }} }}
:root[data-theme="dark"] {{
  --bg: #111315; --surface: #1a1d20; --fg: #e6e8eb; --muted: #9aa3ad; --rule: #2d3237; --accent: #e0a93a;
  --pcb: #0b0c0d; --pad: #c9a24a; --drill: #050505; --silk: #c9ccd0;
  --n12: #ef5a4a; --ngnd: #2a2e33; --ngnd-case: #c3c9d0; --n5: #f39a3c; --nd0: #4d93e6; --ndata: #f2c93f; --bus: #d9dde2;
  --nac: #2bb5a4; --ncbl: #a283e6; --hl: #ffc23a; color-scheme: dark; }}
* {{ box-sizing: border-box; }}
body {{ background: var(--bg); color: var(--fg); font: 15px/1.55 var(--font); margin: 0; }}
.wrap {{ max-width: 1120px; margin: 0 auto; padding-block: 28px 64px;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }}
header {{ display: grid; gap: 6px; margin-bottom: 18px; }}
.eyebrow {{ font: 600 12px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }}
h1 {{ font: 700 clamp(28px, 4vw, 40px)/1.05 var(--cond); margin: 0; text-wrap: balance; letter-spacing: -.01em; }}
h2 {{ font: 700 22px/1.2 var(--cond); margin: 0 0 12px; letter-spacing: .005em; }}
h3 {{ font: 600 15px/1.3 var(--font); margin: 0; }}
.lede {{ max-width: 68ch; color: var(--muted); margin: 0; }}
.fig {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 10px; padding: 14px 14px 6px; }}
.scroll {{ overflow-x: auto; }}
svg.board {{ display: block; width: 100%; min-width: 760px; height: auto; }}
svg.under {{ display: block; width: 100%; min-width: 620px; height: auto; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 6px 18px; padding: 10px 2px 6px; font-size: 13px; color: var(--muted); }}
.legend span {{ display: inline-flex; align-items: center; gap: 7px; }}
.sw {{ width: 22px; height: 6px; border-radius: 3px; display: inline-block; }}
.swc {{ width: 12px; height: 12px; border-radius: 50%; display: inline-block; border: 2px solid currentColor; }}
.changes {{ margin: 22px 0 8px; display: grid; gap: 10px; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }}
.change {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 8px; padding: 12px 14px; }}
.change p {{ margin: 4px 0 0; color: var(--muted); font-size: 14px; }}
/* the stepper: the board as it is at one step, with the step beside it */
.stepper {{ display: grid; grid-template-columns: minmax(0, 1.75fr) minmax(270px, 1fr); gap: 18px; align-items: start; }}
@media (max-width: 900px) {{ .stepper {{ grid-template-columns: minmax(0, 1fr); }} }}
.stepper svg.board {{ min-width: 600px; }}
.panel {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 10px; padding: 14px 16px 12px;
  display: grid; gap: 12px; position: sticky; top: calc(env(safe-area-inset-top, 0px) + 12px); }}
@media (max-width: 900px) {{ .panel {{ position: static; }} }}
.count {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; flex-wrap: wrap; }}
.phase-name {{ font: 700 12.5px/1.2 var(--cond); letter-spacing: .1em; text-transform: uppercase; color: var(--accent); }}
.count-n {{ font: 600 13px/1 var(--mono); color: var(--muted); font-variant-numeric: tabular-nums; }}
.cap-body {{ display: grid; gap: 8px; min-height: 9.5em; }}
.cap-body .comp {{ padding: 0; flex-direction: row; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; }}
.cap-body .comp .goto {{ font-size: 19px; font-weight: 600; cursor: default; text-decoration: none; }}
.cap-body .legs {{ padding: 0; }}
.cap-body .how {{ padding: 0; }}
.ctl {{ display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 10px; align-items: center; }}
.ctl input[type=range] {{ width: 100%; accent-color: var(--accent); }}
.btn {{ font: 600 18px/1 var(--font); width: 46px; height: 40px; border-radius: 8px; border: 1px solid var(--accent);
  background: var(--accent); color: var(--surface); cursor: pointer; }}
.btn:disabled {{ opacity: .35; cursor: default; }}
.ctl2 {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }}
.donebox {{ display: inline-flex; gap: 7px; align-items: center; font-size: 14px; cursor: pointer; }}
.donebox input {{ accent-color: var(--accent); width: 16px; height: 16px; margin: 0; }}
.ghost {{ font: 600 13px/1 var(--font); color: var(--accent); background: none; border: 1px solid var(--rule);
  border-radius: 7px; padding: 8px 10px; cursor: pointer; }}
.btn:focus-visible, .ghost:focus-visible, .goto:focus-visible, .donebox input:focus-visible, .ctl input:focus-visible {{
  outline: 2px solid var(--accent); outline-offset: 2px; }}
.key {{ margin: 0; font-size: 12.5px; color: var(--muted); display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; }}
.k-now, .k-done {{ width: 14px; height: 14px; border-radius: 50%; display: inline-block; }}
.k-now {{ border: 2px solid var(--hl); }}
.k-done {{ background: var(--muted); opacity: .45; }}
svg.board [data-s].later {{ display: none; }}
svg.board [data-s].done {{ opacity: .55; }}
svg.board.all [data-s].done {{ opacity: 1; }}
svg.board .hl {{ display: none; }}
svg.board .hl.now {{ display: inline; }}
.hlring {{ fill: none; stroke: var(--hl); stroke-width: .42; }}
@media (prefers-reduced-motion: no-preference) {{
  svg.board .hl.now .hlring {{ animation: pulse 1.6s ease-in-out infinite; }}
  @keyframes pulse {{ 50% {{ stroke-opacity: .35; }} }}
}}
.goto {{ font: inherit; font-weight: 600; color: inherit; background: none; border: 0; padding: 0; text-align: left;
  cursor: pointer; text-decoration: underline; text-decoration-color: var(--rule); text-underline-offset: 3px; }}
.goto:hover {{ text-decoration-color: var(--accent); }}
ol.plan li.step.current {{ background: color-mix(in srgb, var(--hl) 12%, var(--surface)); }}
section.plan-sec {{ margin-top: 30px; }}
.plan-head {{ display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 6px 16px; margin-bottom: 10px; }}
.plan-head h2 {{ margin: 0; }}
.plan-head p {{ margin: 0; color: var(--muted); font-size: 13.5px; }}
.reset {{ font: 600 12px/1 var(--mono); color: var(--accent); background: none; border: 1px solid var(--rule);
  border-radius: 6px; padding: 6px 9px; cursor: pointer; }}
.reset:focus-visible, .tick input:focus-visible + label {{ outline: 2px solid var(--accent); outline-offset: 2px; }}
ol.plan {{ list-style: none; margin: 0; padding: 0; background: var(--surface); border: 1px solid var(--rule); border-radius: 10px; overflow: hidden; }}
ol.plan li.cols-head, ol.plan li.step {{ display: grid; grid-template-columns: 46px minmax(150px, 13rem) minmax(190px, 17rem) minmax(0, 1fr);
  column-gap: 16px; padding: 10px 16px 10px 12px; border-top: 1px solid var(--rule); align-items: start; }}
ol.plan li.cols-head {{ border-top: 0; font: 600 11px/1.2 var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--muted);
  padding-block: 9px 8px; background: var(--bg); }}
ol.plan li.phase {{ padding: 14px 16px 6px 12px; border-top: 1px solid var(--rule); background: var(--bg); }}
ol.plan li.phase h3 {{ font: 700 13px/1.2 var(--cond); letter-spacing: .1em; text-transform: uppercase; color: var(--accent); }}
.tick {{ position: relative; width: 30px; height: 30px; }}
.tick input {{ position: absolute; inset: 0; opacity: 0; margin: 0; cursor: pointer; }}
.tick label {{ display: grid; place-items: center; width: 30px; height: 30px; border-radius: 50%; cursor: pointer;
  border: 1.5px solid var(--accent); color: var(--accent); font: 600 13px/1 var(--mono); font-variant-numeric: tabular-nums; }}
.tick input:checked + label {{ background: var(--accent); color: var(--surface); }}
li.step:has(.tick input:checked) > :not(.tick) {{ opacity: .45; }}
.comp {{ display: flex; flex-direction: column; gap: 2px; padding-top: 4px; min-width: 0; }}
.sub {{ color: var(--muted); font-size: 13px; }}
.tag {{ align-self: flex-start; margin-top: 3px; font: 600 10.5px/1 var(--mono); letter-spacing: .06em; text-transform: uppercase;
  color: var(--accent); border: 1px solid var(--accent); border-radius: 4px; padding: 3px 5px 2px; }}
.legs {{ display: grid; gap: 6px; padding-top: 4px; min-width: 0; }}
.leg {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 6px; }}
.leg.none {{ color: var(--muted); }}
.arr {{ color: var(--muted); font-weight: 600; }}
.what {{ color: var(--muted); font-size: 13px; }}
.src {{ font-size: 13.5px; font-weight: 500; }}
.how {{ margin: 0; padding-top: 4px; max-width: 70ch; min-width: 0; }}
@media (max-width: 760px) {{
  ol.plan li.cols-head {{ display: none; }}
  ol.plan li.step {{ grid-template-columns: 40px minmax(0, 1fr); row-gap: 6px; }}
  ol.plan li.step > .comp, ol.plan li.step > .legs, ol.plan li.step > .how {{ grid-column: 2; }}
}}
.holes {{ margin-top: 30px; }}
.netcards {{ display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr)); align-items: start; }}
code.h {{ font: 600 12.5px/1 var(--mono); padding: 2px 6px 2px 5px; border-radius: 4px; background: var(--bg);
  border: 1px solid var(--rule); border-left: 4px solid var(--muted); white-space: nowrap; }}
code.h.n12 {{ border-left-color: var(--n12); }} code.h.ngnd {{ border-left-color: var(--ngnd-case); }}
code.h.n5 {{ border-left-color: var(--n5); }} code.h.nd0 {{ border-left-color: var(--nd0); }} code.h.ndata {{ border-left-color: var(--ndata); }}
.netcard {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 8px; padding: 12px 14px; }}
.netcard h3 {{ display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }}
.netcard ul {{ list-style: none; margin: 0; padding: 0; display: grid; gap: 5px; font-size: 13.5px; }}
.netcard li {{ display: grid; grid-template-columns: 56px minmax(0, 1fr); align-items: baseline; }}
.netcard li span {{ color: var(--muted); }}
.dot {{ width: 12px; height: 12px; border-radius: 50%; display: inline-block; }}
.dot.n12, .sw.n12 {{ background: var(--n12); }} .dot.ngnd, .sw.ngnd {{ background: var(--ngnd); box-shadow: 0 0 0 2px var(--ngnd-case) inset; }}
.dot.n5, .sw.n5 {{ background: var(--n5); }} .dot.nd0, .sw.nd0 {{ background: var(--nd0); }} .dot.ndata, .sw.ndata {{ background: var(--ndata); }}
.sw.bus {{ background: var(--bus); }} .dot.nac, .sw.nac {{ background: var(--nac); }}
code.h.nac {{ border-left-color: var(--nac); }} code.h.ncbl {{ border-left-color: var(--ncbl); }}
.dot.ncbl, .sw.ncbl {{ background: var(--ncbl); }}
.strip.ncbl {{ fill: var(--ncbl); opacity: .45; }} .below.ncbl {{ stroke: var(--ncbl); }}
.wire.ncbl {{ stroke: var(--ncbl); }} .arrow.ncbl {{ fill: var(--ncbl); }}
.fusetop {{ fill: #d29a2c; stroke: #f0c46a; stroke-width: .18; }}
.fusetxt {{ fill: #2a1d05; font: 600 .95px var(--font); }}
.note {{ font-size: 13.5px; color: var(--muted); margin: 10px 0 0; max-width: 72ch; }}
section.under-sec {{ margin-top: 30px; }}
/* the drawing */
.pcb {{ fill: var(--pcb); }}
.mount {{ fill: var(--bg); stroke: var(--pad); stroke-width: .35; }}
.silk {{ fill: var(--silk); font: 600 1.15px var(--mono); letter-spacing: .08px; opacity: .55; }}
.strip {{ stroke: none; }}
.strip.spare {{ fill: var(--pad); opacity: .14; }}
.strip.n12 {{ fill: var(--n12); opacity: .42; }} .strip.ngnd {{ fill: var(--ngnd-case); opacity: .30; }}
.strip.n5 {{ fill: var(--n5); opacity: .42; }} .strip.nac {{ fill: var(--nac); opacity: .45; }} .strip.nd0 {{ fill: var(--nd0); opacity: .45; }} .strip.ndata {{ fill: var(--ndata); opacity: .45; }}
.pad {{ fill: var(--pad); }} .drill {{ fill: var(--drill); }}
.lab {{ fill: var(--muted); font: 600 1.35px var(--mono); }}
.end {{ fill: var(--accent); font: 600 1.45px var(--mono); letter-spacing: .12px; text-anchor: middle; }}
.xiao {{ fill: #2b4a6a; fill-opacity: .9; stroke: #9cc2e8; stroke-width: .18; }}
.shield {{ fill: #8d9399; fill-opacity: .55; }}
.usb {{ fill: #b8bec5; stroke: #5d646b; stroke-width: .15; }}
.xpad {{ fill: #c9a24a; fill-opacity: .55; }}
.xpad.used {{ fill-opacity: 1; stroke: #fff; stroke-width: .18; }}
.padlab {{ fill: #ffffff; font: 600 1.15px var(--mono); }}
.reg {{ fill: #26292c; fill-opacity: .93; stroke: #8b939b; stroke-width: .2; }}
.regface {{ stroke: #e9ecef; stroke-width: .5; stroke-linecap: round; }}
.regpin {{ fill: #c9ced3; }}
.regmark {{ fill: #c9ced3; font: 500 .9px var(--font); }}
.dip {{ fill: #202224; stroke: #8b939b; stroke-width: .2; }}
.notch {{ fill: none; stroke: #8b939b; stroke-width: .2; }}
.pin1 {{ fill: #e9ecef; }}
.pinno {{ fill: #e9ecef; font: 600 .95px var(--mono); }}
.cap {{ fill: #34475f; stroke: #9fb3c9; stroke-width: .2; }}
.capstripe {{ fill: #c6d2df; fill-opacity: .75; }}
.stripe-minus {{ fill: #34475f; font: 700 1.3px var(--font); }}
.c01 {{ fill: #c9862a; stroke: #f0c27a; stroke-width: .15; }}
.leg {{ stroke: #c9ced3; stroke-width: .45; stroke-linecap: round; }}
.ptxt {{ fill: #f1f3f5; font: 600 1.45px var(--font); }}
.ptxt.small {{ font-size: 1.05px; font-weight: 500; fill: #d5d9dd; }}
.wcase {{ fill: none; stroke: #f4f5f6; stroke-width: 1.05; stroke-linecap: round; stroke-linejoin: round; opacity: .85; }}
.wire {{ fill: none; stroke-width: .72; stroke-linecap: round; stroke-linejoin: round; }}
.wcase.lead {{ stroke-width: .7; }} .wire.lead {{ stroke-width: .38; }}
.wcase.sleeve {{ stroke-width: 1.3; }} .wire.sleeve {{ stroke-width: 1.0; }}
.wire.n12 {{ stroke: var(--n12); }} .wire.ngnd {{ stroke: var(--ngnd); }} .wire.n5 {{ stroke: var(--n5); }}
.wire.nd0 {{ stroke: var(--nd0); }} .wire.ndata {{ stroke: var(--ndata); }} .wire.nac {{ stroke: var(--nac); }}
.joint {{ stroke: #f4f5f6; stroke-width: .18; }}
.joint.n12 {{ fill: var(--n12); }} .joint.ngnd {{ fill: var(--ngnd); }} .joint.n5 {{ fill: var(--n5); }} .joint.nd0 {{ fill: var(--nd0); }}
.bus {{ fill: none; stroke: var(--bus); stroke-width: .5; stroke-linecap: round; stroke-linejoin: round; }}
.solder {{ fill: var(--bus); stroke: #8b939b; stroke-width: .12; }}
.below {{ fill: var(--pcb); stroke-width: .42; }}
.below.n12 {{ stroke: var(--n12); }} .below.ngnd {{ stroke: var(--ngnd-case); }} .below.ndata {{ stroke: var(--ndata); }}
.below.nac {{ stroke: var(--nac); }} .below.n5 {{ stroke: var(--n5); }} .below.nd0 {{ stroke: var(--nd0); }}
.diode {{ fill: #26292c; stroke: #9aa1a8; stroke-width: .15; }} .band {{ fill: #e9ecef; }}
.res {{ fill: #c9b48a; stroke: #7d6b45; stroke-width: .15; }}
.axlab {{ fill: #e9ecef; font: 600 1.0px var(--mono); }}
.below-x {{ stroke: #f4f5f6; stroke-width: .22; }}
.leader {{ stroke: var(--muted); stroke-width: .14; stroke-dasharray: .5 .4; }}
.call {{ fill: var(--fg); font: 600 1.3px var(--font); }}
/* under the card */
.grp {{ fill: var(--accent); font: 600 1.9px var(--mono); letter-spacing: .15px; }}
.ulab {{ fill: var(--fg); font: 500 2.3px var(--font); }}
.ulab.small {{ font-size: 1.8px; fill: var(--muted); }}
.ulab.strong {{ font-weight: 600; font-family: var(--mono); font-size: 2.1px; }}
svg.under .wcase {{ stroke: var(--surface); stroke-width: 1.6; }}
svg.under .wire {{ stroke-width: 1.1; }}
svg.under .wire.ngnd {{ stroke: var(--fg); }}
.arrow.n12 {{ fill: var(--n12); }} .arrow.ngnd {{ fill: var(--fg); }} .arrow.ndata {{ fill: var(--ndata); }}
.arrow.nac {{ fill: var(--nac); }} .arrow.n5 {{ fill: var(--n5); }} .arrow.nd0 {{ fill: var(--nd0); }}
.fuse {{ fill: #e2b33c; stroke: #8a6a14; stroke-width: .25; }}
.diode {{ fill: #26292c; stroke: #8b939b; stroke-width: .2; }} .band {{ fill: #e9ecef; }}
.res {{ fill: #c9b48a; stroke: #7d6b45; stroke-width: .2; }}
@media (prefers-reduced-motion: no-preference) {{ .fig {{ transition: border-color .2s; }} }}
</style>

<div class="wrap">
<header>
  <div class="eyebrow">Landscape spotlight · pixel insert</div>
  <h1>Pixel Light Board</h1>
  <p class="lede">Everything for the pixel light but the XIAO, on one ElectroCookie 2 × 1.5 in board, hole by hole.
  Hold it as drawn: component side up, column 1 (the end toward the lens) on the left, row J at the top. On the back, every column's A–E holes
  are one strip and its F–J holes another; the drawing tints each strip by what it carries.</p>
</header>

<section class="stepper" id="stepper" aria-label="The board at each step">
  <div class="stage fig">
  <div class="scroll" id="stage">{board}</div>
  <div class="legend">
    <span><i class="sw n12"></i>12 V</span><span><i class="sw ngnd"></i>ground</span><span><i class="sw n5"></i>5 V</span>
    <span><i class="sw ncbl"></i>cable +, before the fuse</span><span><i class="sw nac"></i>cable, before the bridge</span><span><i class="sw nd0"></i>XIAO data, 3.3 V</span>
    <span><i class="sw ndata"></i>pixel data, 5 V</span>
    <span><i class="sw bus"></i>bare tinned wire, soldered at each dot</span>
    <span><i class="swc" style="color:var(--muted)"></i>a wire coming up from under the card</span>
  </div>
  </div>
  <div class="panel">
    <div class="count"><span id="phase" class="phase-name">On the board, lowest parts first</span>
      <span id="count" class="count-n">Step 1 of {nsteps}</span></div>
    <div id="cap" class="cap-body" aria-live="polite"></div>
    <div class="ctl">
      <button id="prev" type="button" class="btn" aria-label="Previous step">←</button>
      <input type="range" id="slider" min="1" max="{nsteps}" value="1" aria-label="Step">
      <button id="next" type="button" class="btn" aria-label="Next step">→</button>
    </div>
    <div class="ctl2">
      <label class="donebox" for="pdone"><input type="checkbox" id="pdone"> Done</label>
      <button id="all" type="button" class="ghost">Show the finished board</button>
    </div>
    <p class="key"><span class="k-now"></span>this step, its holes ringed <span class="k-done"></span>done already.
    Arrow keys step too.</p>
  </div>
</section>

<div class="changes">
  <div class="change"><h3>No hood</h3><p>The body is 36 mm longer now, so the board ends about 30 mm short of the
  bracket, with room above it for wire and WAGOs. The bracket has no hood to fit the board into.</p></div>
  <div class="change"><h3>Six-millimetre card holes</h3><p>The sled is a flat card now, and the wires under the board
  come up through four 6 mm holes, chamfered on the pixel side, instead of 2.6 mm holes and slots.</p></div>
  <div class="change"><h3>The R-78E stands up</h3><p>In E3, E4 and E5, marking toward row A, its body leaning back
  over the centre gap. B3–B5 are free unless it has to go flat.</p></div>
  <div class="change"><h3>D2 and two wires moved</h3><p>D2 is now G9 → G5, the 12 V wire F5 → E9 and the ground wire
  I6 → I11. The regulator stands on the old routes.</p></div>
  <div class="change"><h3>The XIAO is off the board</h3><p>It goes among the pixels, not placed yet. Its 5 V, ground
  and D0 come up through the card into B8, J17 and J16.</p></div>
  <div class="change"><h3>The polyfuse is on the board</h3><p>Standing in G1–G2. Cable + still comes up into I2, and
  D1 and D3 move a lead to J1 and H1. It cleared a dry fit in the body.</p></div>
</div>

<section class="plan-sec">
  <div class="plan-head">
    <h2>Every step</h2>
    <p>Tap a number to tick it off, or a part's name to show that step on the board. Ticks stay in this browser.
    <button class="reset" id="reset" type="button">Clear ticks</button></p>
  </div>
  <ol class="plan">
    <li class="cols-head" aria-hidden="true"><span>Step</span><span>Part</span><span>From → to</span><span>How</span></li>
{steps}
  </ol>
  <p class="note">Before you start, meter the strips if you like: A1 to E1 beeps, E1 to F1 doesn't. Hole chips are
  coloured by what they carry, as in the drawing.</p>
</section>

<section class="under-sec">
  <h2>Under the card</h2>
  <div class="fig"><div class="scroll">{under}</div></div>
  <p class="note">The card has one 6 mm hole per group, chamfered on the pixel side, so each wire only has to find
  its hole in the board: I2 on its own; H9, I10 and J11 in one diagonal slot; A9 and B8; J16 and J17 by the back
  wall.</p>
</section>

<section class="holes">
  <h2>What goes in each hole</h2>
  <div class="netcards">
{table}
  </div>
</section>
</div>

<script>
(() => {{
  const KEY = "pixel-board-ticks";
  const boxes = [...document.querySelectorAll(".tick input")];
  let saved = {{}};
  try {{ saved = JSON.parse(localStorage.getItem(KEY) || "{{}}") || {{}}; }} catch (e) {{ saved = {{}}; }}
  const save = () => {{
    const now = {{}};
    boxes.forEach(b => {{ if (b.checked) now[b.id] = 1; }});
    try {{ localStorage.setItem(KEY, JSON.stringify(now)); }} catch (e) {{}}
  }};
  boxes.forEach(b => {{ if (saved[b.id]) b.checked = true; b.addEventListener("change", save); }});
  document.getElementById("reset").addEventListener("click", () => {{ boxes.forEach(b => {{ b.checked = false; }}); save(); sync(); }});

  // the stepper
  const N = {nsteps}, FOCUS = {focus};
  const svg = document.querySelector("#stage svg.board");
  const parts = [...svg.querySelectorAll("[data-s]")];
  const slider = document.getElementById("slider"), cap = document.getElementById("cap");
  const prev = document.getElementById("prev"), next = document.getElementById("next");
  const allBtn = document.getElementById("all"), pdone = document.getElementById("pdone");
  let k = 1, all = false;
  try {{ k = Math.min(N, Math.max(1, parseInt(localStorage.getItem("pixel-board-step"), 10) || 1)); }} catch (e) {{}}
  function sync() {{ pdone.checked = !!document.getElementById("s" + k)?.checked; }}
  function show(n, keepAll) {{
    k = Math.min(N, Math.max(1, n));
    if (!keepAll) all = false;
    const focus = FOCUS[k] || [];
    svg.classList.toggle("all", all);
    parts.forEach(el => {{
      const s = +el.dataset.s, ring = el.classList.contains("hl");
      const later = all ? false : s > k;
      const now = !all && (ring ? s === k : focus.includes(el.dataset.k));
      el.classList.toggle("later", later && !ring);
      el.classList.toggle("now", now);
      el.classList.toggle("done", !later && !now && !ring);
    }});
    const row = document.getElementById("step-" + k);
    let ph = row.previousElementSibling;
    while (ph && !ph.classList.contains("phase")) ph = ph.previousElementSibling;
    document.getElementById("phase").textContent = all ? "Finished board" : (ph ? ph.textContent : "");
    document.getElementById("count").textContent = all ? "All " + N + " steps" : "Step " + k + " of " + N;
    cap.innerHTML = "";
    if (!all) ["comp", "legs", "how"].forEach(c => cap.appendChild(row.querySelector("." + c).cloneNode(true)));
    else cap.innerHTML = '<p class="how">Everything on the board, with the wires that come up from below.</p>';
    cap.querySelectorAll("button.goto").forEach(b => {{ b.tabIndex = -1; b.removeAttribute("aria-label"); }});
    slider.value = k;
    prev.disabled = !all && k === 1;
    next.disabled = !all && k === N;
    allBtn.textContent = all ? "Back to step " + k : "Show the finished board";
    document.querySelectorAll("li.step.current").forEach(li => li.classList.remove("current"));
    if (!all) row.classList.add("current");
    sync();
    try {{ localStorage.setItem("pixel-board-step", String(k)); }} catch (e) {{}}
  }}
  prev.addEventListener("click", () => show(all ? k : k - 1));
  next.addEventListener("click", () => show(all ? k : k + 1));
  slider.addEventListener("input", () => show(+slider.value));
  allBtn.addEventListener("click", () => {{ all = !all; show(k, true); }});
  pdone.addEventListener("change", () => {{
    const b = document.getElementById("s" + k);
    if (b) {{ b.checked = pdone.checked; save(); }}
  }});
  boxes.forEach(b => b.addEventListener("change", sync));
  document.querySelectorAll("ol.plan button.goto").forEach(b => b.addEventListener("click", () => {{
    show(+b.dataset.go);
    const top = document.getElementById("stepper").getBoundingClientRect().top;
    if (top < 0 || top > innerHeight * 0.5) {{
      const smooth = matchMedia("(prefers-reduced-motion: no-preference)").matches;
      document.getElementById("stepper").scrollIntoView({{ behavior: smooth ? "smooth" : "auto", block: "start" }});
    }}
  }}));
  document.addEventListener("keydown", e => {{
    const t = e.target;
    if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable) || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "ArrowRight") {{ show(all ? k : k + 1); e.preventDefault(); }}
    if (e.key === "ArrowLeft") {{ show(all ? k : k - 1); e.preventDefault(); }}
  }});
  show(k);
}})();
</script>
"""

if __name__ == "__main__":
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(page())
    print(f"wrote {os.path.relpath(OUT, HERE)}")
