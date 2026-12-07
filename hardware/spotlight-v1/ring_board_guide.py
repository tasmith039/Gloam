"""
Build guides for the ring insert's three perfboards: one page for the RGBW ring, one for the WW ring.

Everything comes from the layout in spotlight.py (RB_BOARDS, RB_PARTS, RB_RUNS, RB_WIRES), the data the 3D model
and its fit checks use, and rb_layout_check() has to pass first: no hole used twice or hidden under a part, every
run between neighbouring holes, every net one piece. Each page has a map of the sled's card with the boards and
wires where they go, a step-by-step build over the three boards (parts lowest first, then the runs on the back, then
the wires), each board seen from the back for the solder runs, and the hole and wire lists.

Run:   ../../.venv/bin/python ring_board_guide.py   ->  out/ring_board_guide_rgbw.html, out/ring_board_guide_ww.html
"""
import html
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spotlight as S  # noqa: E402
import pixel_board_guide as G  # noqa: E402

NET_CLS = {"CBL": "ncbl", "AC1": "nac", "AC2": "nac", "12V": "n12", "GND": "ngnd", "5V": "n5", "D0": "nd0",
           "DATA": "ndata", "DIN": "ndata", "GATE": "ngate", "SW": "nsw"}
WIRE_CLS = {"red": "wred", "black": "wblack", "signal": "wsig"}
BOARD_ORDER = ("in", "reg", "drv")
RING = {"rgbw": "RGBW", "ww": "WW"}
PRETTY = {"uF": "µF", "ohm": "Ω"}
LINKS = {"pixel": "pixel_board_guide.html", "model": "spotlight_viewer.html"}


def pretty(t):
    for a, b in PRETTY.items():
        t = t.replace(a, b)
    return t.replace(" - ", " − ").replace("ring -", "ring −").replace("- wire", "− wire")


def f(n):
    return f"{n:.2f}".rstrip("0").rstrip(".")


def short(h):
    return h.split(":")[1]


def bname(h):
    return S.RB_BOARDS[h.split(":")[0]][6]


class Layout:
    """One ring's boards: the parts, runs and wires it has, and what every hole carries."""

    def __init__(self, v):
        self.v = v
        self.parts = [p for p in S.RB_PARTS if v in p[3]]
        self.runs = [r for r in S.RB_RUNS if v in r[2]]
        self.wires = [w for w in S.RB_WIRES if v in w[4]]
        self.foot = {ref: (kind, box, own) for ref, kind, box, own in S.rb_footprints(v)}
        self.hole = {}   # hole -> (net, what)
        for ref, kind, pins, _, val in self.parts:
            for k, p in pins.items():
                if k != "body":
                    self.hole[p[0]] = (p[1], self.pin_name(ref, kind, k, val))
        for key, net, _, route, _, what in self.wires:
            for e, other in ((route[0], route[-1]), (route[-1], route[0])):
                if e.split(":")[0] in S.RB_BOARDS:
                    self.hole[e] = (net, f"wire to {self.end_name(other)}")
        for net, hs, _ in self.runs:
            for h in hs:
                self.hole.setdefault(h, (net, "run on the back"))

    @staticmethod
    def pin_name(ref, kind, k, val):
        if kind == "dip":
            return f"{ref} pin {k} ({S.DIP_PIN_NAME[int(k)]})"
        if kind == "dstand":
            return f"{ref} {'cathode (band)' if k == 'K' else 'anode'}"
        if kind == "cap" or kind == "cer":
            return f"{ref} {'+' if k == '+' else '−'}" if kind == "cap" else f"{ref}"
        if kind == "reg":
            return f"{ref} pin {dict(VIN=1, GND=2, VOUT=3)[k]} ({k})"
        if kind == "to92":
            return f"{ref} {dict(D='drain', G='gate', S='source')[k]}"
        if kind == "fuse":
            return f"{ref} {'cable side' if k == 'IN' else 'bridge side'}"
        return f"{ref}"

    @staticmethod
    def end_name(e):
        if e.split(":")[0] in S.RB_BOARDS:
            return f"{bname(e).split()[0].lower()} {short(e)}"
        return pretty(S.RB_ENDS[e]).replace("the cable's ", "cable ").replace(" wire", "")


# ---------------------------------------------------------------- drawing one board
def board_view(b):
    """(u, v) on the drawing for card-local (x, z): component side up, lens end at the top."""
    face, x1, dx, cols, z_a, rows, _ = S.RB_BOARDS[b]
    x0b, x1b, z0b, z1b = S.rb_box(b)
    s = 1 if face == S.RING_BOT else -1
    left = x0b if s > 0 else x1b

    def uv(x, z, back=False):
        u = s * (x - left)
        if back:
            u = (x1b - x0b) - u
        return u, z1b - z
    return uv, x1b - x0b, z1b - z0b


def board_svg(L, b, step_of, back=False):
    uv, W, H = board_view(b)
    face, x1, dx, cols, z_a, rows, name = S.RB_BOARDS[b]
    pad_l, pad_t, pad_r, pad_b = 9.0, 4.5, 9.0, 3.0
    o = []
    add = o.append
    add(f'<svg class="rb{" back" if back else ""}" data-board="{b}" viewBox="{f(-pad_l)} {f(-pad_t)} {f(W + pad_l + pad_r)} '
        f'{f(H + pad_t + pad_b)}" role="img" aria-label="{name}, {"seen from the back" if back else "component side"}">')
    add(f'<rect class="pcb" x="0" y="0" width="{f(W)}" height="{f(H)}" rx="1"/>')

    def hxy(h):
        x, z, _ = S.rb_hole(h)
        return uv(x, z, back)
    # holes and their labels
    for r in range(rows):
        for c in range(1, cols + 1):
            h = f"{b}:{S.RB_ROWS[r]}{c}"
            u, v = hxy(h)
            add(f'<circle class="pad" cx="{f(u)}" cy="{f(v)}" r=".78"/><circle class="drill" cx="{f(u)}" cy="{f(v)}" r=".38"/>')
        u, v = hxy(f"{b}:{S.RB_ROWS[r]}1")
        u2, _ = hxy(f"{b}:{S.RB_ROWS[r]}{cols}")
        add(f'<text class="lab" x="{f(min(u, u2) - 2.3)}" y="{f(v + .5)}" text-anchor="middle">{S.RB_ROWS[r]}</text>')
    for c in range(1, cols + 1):
        u, _ = hxy(f"{b}:A{c}")
        add(f'<text class="lab" x="{f(u)}" y="-1.6" text-anchor="middle">{c}</text>')
    add(f'<text class="end" x="{f(W / 2)}" y="-3.3" text-anchor="middle">↑ LENS END</text>')
    # runs on the back
    for i, (net, hs, _) in enumerate(L.runs):
        if hs[0].split(":")[0] != b:
            continue
        d = " ".join(("M" if j == 0 else "L") + " {} {}".format(*map(f, hxy(h))) for j, h in enumerate(hs))
        add(f'<g data-s="{step_of[("run", b)]}" data-k="run"><path class="run {NET_CLS[net]}" d="{d}"/>'
            + "".join(f'<circle class="runjoint" cx="{f(hxy(h)[0])}" cy="{f(hxy(h)[1])}" r=".55"/>' for h in hs) + '</g>')
    # parts
    for ref, kind, pins, _, val in L.parts:
        own = [p[0] for k, p in pins.items() if k != "body"]
        if own[0].split(":")[0] != b:
            continue
        add(f'<g data-s="{step_of[ref]}" data-k="{ref}" class="{"ghost" if back else ""}">')
        _, box, _ = L.foot[ref]
        x0, x1_, z0, z1 = box
        (ua, va), (ub, vb) = uv(x0, z1, back), uv(x1_, z0, back)
        ul, ur, vt, vbm = min(ua, ub), max(ua, ub), min(va, vb), max(va, vb)
        uc, vc = (ul + ur) / 2, (vt + vbm) / 2
        lab = f'<text class="ptxt" x="{f(uc)}" y="{f(vc + .45)}" text-anchor="middle">{ref}</text>'
        if kind == "cap":
            r = (ur - ul) / 2
            minus = hxy(pins["-"][0])
            ang = math.atan2(minus[1] - vc, minus[0] - uc)
            sx, sy = uc + math.cos(ang) * r * .72, vc + math.sin(ang) * r * .72
            add(f'<circle class="ecap" cx="{f(uc)}" cy="{f(vc)}" r="{f(r)}"/>'
                f'<circle class="ecapstripe" cx="{f(sx)}" cy="{f(sy)}" r="{f(r * .22)}"/>'
                f'<text class="ptxt" x="{f(uc)}" y="{f(vc - .2)}" text-anchor="middle">{ref}</text>'
                f'<text class="ptxt small" x="{f(uc)}" y="{f(vc + 1.4)}" text-anchor="middle">{pretty(val)}</text>'
                f'<text class="pm" x="{f(sx)}" y="{f(sy + .5)}" text-anchor="middle">−</text>')
        elif kind == "dstand":
            bu, bv = hxy(pins[pins["body"]][0])
            other = "A" if pins["body"] == "K" else "K"
            lu, lv = hxy(pins[other][0])
            add(f'<path class="loop" d="M {f(bu)} {f(bv)} Q {f((bu + lu) / 2)} {f((bv + lv) / 2 - 2.2)} {f(lu)} {f(lv)}"/>'
                f'<circle class="diode" cx="{f(bu)}" cy="{f(bv)}" r="1.35"/>')
            if pins["body"] == "K":
                add(f'<circle class="band" cx="{f(bu)}" cy="{f(bv)}" r="1.35"/><circle class="diode" cx="{f(bu)}" cy="{f(bv)}" r=".8"/>')
            add(f'<text class="axlab" x="{f(bu)}" y="{f(bv - 1.75)}" text-anchor="middle">{ref}</text>')
        elif kind == "dip":
            add(f'<rect class="dip" x="{f(ul)}" y="{f(vt)}" width="{f(ur - ul)}" height="{f(vbm - vt)}" rx=".4"/>')
            p1u, p1v = hxy(pins["1"][0])
            nu = ur if p1u > uc else ul
            sweep = 1 if nu == ur else 0
            add(f'<path class="notch" d="M {f(nu)} {f(vc - 1.1)} A 1.1 1.1 0 0 {sweep} {f(nu)} {f(vc + 1.1)}"/>')
            add(f'<circle class="pin1" cx="{f(p1u + (-1.1 if p1u > uc else 1.1))}" cy="{f(p1v - 1.3)}" r=".4"/>')
            add(f'<text class="ptxt" x="{f(uc)}" y="{f(vc + .5)}" text-anchor="middle">74HCT125</text>')
            for k, p in pins.items():
                pu, pv = hxy(p[0])
                add(f'<text class="pinno" x="{f(pu)}" y="{f(pv + (1.75 if pv > vc else -1.15))}" text-anchor="middle">{k}</text>')
        elif kind == "reg":
            add(f'<rect class="reg" x="{f(ul)}" y="{f(vt)}" width="{f(ur - ul)}" height="{f(vbm - vt)}" rx=".3"/>'
                f'<line class="regface" x1="{f(ul + .4)}" y1="{f(vt + .3)}" x2="{f(ur - .4)}" y2="{f(vt + .3)}"/>'
                f'<text class="regmark" x="{f(uc)}" y="{f(vt + 1.25)}" text-anchor="middle">marking side</text>'
                f'<text class="ptxt" x="{f(uc)}" y="{f(vbm - 1.0)}" text-anchor="middle">R-78E  {ref}</text>')
            for k, n in (("VIN", "1"), ("GND", "2"), ("VOUT", "3")):
                pu, pv = hxy(pins[k][0])
                add(f'<text class="pinno" x="{f(pu)}" y="{f(pv + 1.65)}" text-anchor="middle">{n}</text>')
        elif kind == "fuse":
            add(f'<rect class="fuse" x="{f(ul)}" y="{f(vt)}" width="{f(ur - ul)}" height="{f(vbm - vt)}" rx="1.2"/>'
                f'<text class="fusetxt" x="{f(uc)}" y="{f(vc + .35)}" text-anchor="middle">{ref}</text>')
        elif kind == "cer":
            add(f'<rect class="cer" x="{f(ul)}" y="{f(vt)}" width="{f(ur - ul)}" height="{f(vbm - vt)}" rx="1"/>'
                f'<text class="ptxt" x="{f(uc)}" y="{f(vc + .4)}" text-anchor="middle">{ref}</text>')
        elif kind == "res":
            add(f'<rect class="res" x="{f(ul)}" y="{f(vt)}" width="{f(ur - ul)}" height="{f(vbm - vt)}" rx=".7"/>')
            for k, p in pins.items():
                pu, pv = hxy(p[0])
                add(f'<line class="leg" x1="{f(pu)}" y1="{f(pv)}" x2="{f(min(max(pu, ul), ur))}" y2="{f(min(max(pv, vt), vbm))}"/>')
            vert = vbm - vt > ur - ul
            if vert:
                add(f'<text class="axlab" x="{f(ur + .5)}" y="{f(vc + .4)}">{ref} {pretty(val)}</text>')
            else:
                add(f'<text class="axlab" x="{f(uc)}" y="{f(vt - .5)}" text-anchor="middle">{ref} {pretty(val)}</text>')
        elif kind == "to92":
            add(f'<rect class="to92" x="{f(ul)}" y="{f(vt)}" width="{f(ur - ul)}" height="{f(vbm - vt)}" rx=".5"/>'
                f'<text class="ptxt" x="{f(uc)}" y="{f(vc - .1)}" text-anchor="middle">{ref}</text>'
                f'<text class="ptxt small" x="{f(uc)}" y="{f(vc + 1.4)}" text-anchor="middle">flat side up</text>')
            for k, p in pins.items():
                pu, pv = hxy(p[0])
                add(f'<line class="leg" x1="{f(pu)}" y1="{f(pv)}" x2="{f(pu)}" y2="{f(vt)}"/>'
                    f'<text class="pinno" x="{f(pu)}" y="{f(pv - 1.15)}" text-anchor="middle">{k}</text>')
        for k, p in pins.items():
            if k != "body":
                pu, pv = hxy(p[0])
                add(f'<circle class="lead" cx="{f(pu)}" cy="{f(pv)}" r=".5"/>')
        if kind not in ("cap", "dstand", "dip", "reg", "fuse", "cer", "res", "to92"):
            add(lab)
        add('</g>')
    # wire ends, with where they go
    for key, net, colour, route, _, what in L.wires:
        for e, other in ((route[0], route[-1]), (route[-1], route[0])):
            if e.split(":")[0] != b:
                continue
            u, v = hxy(e)
            col = int(short(e)[1:])
            edge = "l" if col == 1 else ("r" if col == cols else "")
            if back:
                edge = {"l": "r", "r": "l"}.get(edge, "")
            if edge == "l":
                tx, ty, anc, d = -1.2, v + .35, "end", f"M {f(u)} {f(v)} L -.9 {f(v)}"
            elif edge == "r":
                tx, ty, anc, d = W + 1.2, v + .35, "start", f"M {f(u)} {f(v)} L {f(W + .9)} {f(v)}"
            else:
                tx, ty, anc, d = u, v - 1.4, "middle", ""
            add(f'<g data-s="{step_of[("wire", key)]}" data-k="w:{key}">' + (f'<path class="wlead" d="{d}"/>' if d else "") +
                f'<circle class="wend {WIRE_CLS[colour]}" cx="{f(u)}" cy="{f(v)}" r=".95"/>'
                f'<text class="wtag" x="{f(tx)}" y="{f(ty)}" text-anchor="{anc}">{html.escape(L.end_name(other))}</text></g>')
    # the holes each step works on, ringed while it shows
    add('<g class="rings"></g>')
    add('</svg>')
    return "\n".join(o)


# ---------------------------------------------------------------- the card map
def card_map(L):
    """Both faces of the sled's card, as you'd see each one, with the XIAO, the boards, the slots and the wires."""
    out = []
    zmin, zmax, xr = S.BACK_T, 60.0, 25.0
    for face, title, s in ((S.RING_TOP, "Top face: the XIAO and the driver board", -1),
                           (S.RING_BOT, "Underside: the regulator and input boards", 1)):
        W, H = 2 * xr, zmax - zmin

        def uv(x, z):
            return s * x + xr, zmax - z
        o = [f'<figure class="mapfig"><figcaption>{title}</figcaption>'
             f'<svg class="map" viewBox="-3 -4 {f(W + 6)} {f(H + 9)}" role="img" aria-label="{title}">']
        o.append(f'<rect class="card" x="0" y="0" width="{f(W)}" height="{f(H)}" rx="2"/>')
        o.append(f'<text class="end" x="{f(W / 2)}" y="-1.2" text-anchor="middle">↑ LENS END · the card goes on to the ring holder</text>')
        o.append(f'<text class="end" x="{f(W / 2)}" y="{f(H + 3.6)}" text-anchor="middle">BACK WALL · cable gland ↓</text>')
        o.append(f'<text class="end" x="1" y="{f(H / 2)}" transform="rotate(-90 1 {f(H / 2)})" text-anchor="middle">'
                 f'{"+x · D0 side" if s < 0 else "−x"}</text>')
        if face == S.RING_TOP:
            (ua, va), (ub, vb) = uv(S.XIAO_W / 2, S.RING_XIAO_Z0), uv(-S.XIAO_W / 2, S.RING_XIAO_Z0 + S.XIAO_L)
            o.append(f'<rect class="xiao" x="{f(min(ua, ub))}" y="{f(min(va, vb))}" width="{f(abs(ub - ua))}" height="{f(abs(vb - va))}" rx="1"/>'
                     f'<text class="maptxt" x="{f((ua + ub) / 2)}" y="{f((va + vb) / 2)}" text-anchor="middle">XIAO</text>'
                     f'<text class="maptxt small" x="{f((ua + ub) / 2)}" y="{f((va + vb) / 2 + 2.4)}" text-anchor="middle">USB-C toward the lens</text>')
            for pad, (x, z) in S.XIAO_PADS.items():
                u, v = uv(x, z)
                o.append(f'<circle class="xpad" cx="{f(u)}" cy="{f(v)}" r=".7"/><text class="maptxt small" x="{f(u + (1.4 if s * x > 0 else -1.4))}" '
                         f'y="{f(v + .5)}" text-anchor="{"start" if s * x > 0 else "end"}">{pad}</text>')
        for b in BOARD_ORDER:
            if S.RB_BOARDS[b][0] != face:
                continue
            x0, x1, z0, z1 = S.rb_box(b)
            (ua, va), (ub, vb) = uv(x0, z1), uv(x1, z0)
            o.append(f'<rect class="mapboard" x="{f(min(ua, ub))}" y="{f(min(va, vb))}" width="{f(abs(ub - ua))}" height="{f(abs(vb - va))}" rx=".6"/>')
            for ref, (kind, box, own) in L.foot.items():
                if own[0].split(":")[0] != b:
                    continue
                bx0, bx1, bz0, bz1 = box
                (pa, qa), (pb, qb) = uv(bx0, bz1), uv(bx1, bz0)
                cls = "mappart"
                if kind == "cap":
                    o.append(f'<circle class="{cls}" cx="{f((pa + pb) / 2)}" cy="{f((qa + qb) / 2)}" r="{f(abs(pb - pa) / 2)}"/>')
                else:
                    o.append(f'<rect class="{cls}" x="{f(min(pa, pb))}" y="{f(min(qa, qb))}" width="{f(abs(pb - pa))}" height="{f(abs(qb - qa))}" rx=".4"/>')
            o.append(f'<text class="maptxt b" x="{f((ua + ub) / 2)}" y="{f(min(va, vb) - 1.0)}" text-anchor="middle">{S.RB_BOARDS[b][6].replace(" board", "")}</text>')
        for name, (sx0, sx1, sz) in S.RB_SLOTS.items():
            (ua, va), (ub, _) = uv(sx0, sz), uv(sx1, sz)
            o.append(f'<rect class="slot" x="{f(min(ua, ub) - 1.3)}" y="{f(va - 1.3)}" width="{f(abs(ub - ua) + 2.6)}" height="2.6" rx="1.3"/>')
        # wires: the parts of each route on this face (ring ends are past the card's top end, on the underside)
        for key, net, colour, route, _, what in L.wires:
            pts = S.rb_wire_points(route)
            segs, cur = [], []
            for p in pts:
                on = (p[1] > S.CARD_Y1 + 0.5) if face == S.RING_TOP else (p[1] < S.CARD_Y0 - 0.5)
                if on:
                    cur.append(p)
                elif cur:
                    segs.append(cur)
                    cur = []
            if cur:
                segs.append(cur)
            for sg in segs:
                d = " ".join(("M" if i == 0 else "L") + " {} {}".format(*map(f, uv(min(max(p[0], -xr + .5), xr - .5),
                                                                                    min(p[2], zmax - .5)))) for i, p in enumerate(sg))
                o.append(f'<path class="mapwire {WIRE_CLS[colour]}" d="{d}"><title>{html.escape(pretty(what))}</title></path>')
        if face == S.RING_BOT:
            u, v = uv(0, zmax - 0.5)
            o.append(f'<text class="maptxt small" x="{f(u)}" y="{f(v + 2.6)}" text-anchor="middle">↑ to the ring, through the deck</text>')
        o.append('</svg></figure>')
        out.append("\n".join(o))
    return "\n".join(out)


# ---------------------------------------------------------------- steps
def steps(L):
    v = L.v
    P = {p[0]: p for p in L.parts}
    out = []

    def add(board, title, how, keys, ring, phase):
        out.append(dict(board=board, title=title, how=how, keys=keys, ring=ring, phase=phase))

    def holes(ref):
        return [p[0] for k, p in P[ref][2].items() if k != "body"]

    def H(h):
        net = L.hole.get(h, ("", ""))[0]
        return f'<code class="h {NET_CLS.get(net, "")}">{short(h)}</code>'
    add("in", "Cut the three boards",
        "From plain 0.1 in perfboard (pads only, nothing joined), cut along the hole rows: the input board and the "
        "regulator board each 5 holes by 11, the driver board 12 by 8. One 50 × 70 mm board does all three. Sand the "
        "edges flat. Hold each one as drawn: component side up, lens end at the top.", [], [], "Boards")
    add("in", "Polyfuse F1, standing",
        f"Legs in {H('in:J1')} and {H('in:J3')}, the disc edge-on along row J. Either way round. Push it down to its "
        "kinks; it's the tallest part on the board.", ["F1"], holes("F1"), "Input board")
    for ref in ("D1", "D2", "D3", "D4"):
        pins = P[ref][2]
        body = pins["body"]
        other = "A" if body == "K" else "K"
        band = "band (cathode) down against the board" if body == "K" else "band (cathode) at the top, its lead looped down"
        add("in", f"{ref} 1N5819, standing",
            f"Body over {H(pins[body][0])}, {band}; the {'anode' if other == 'A' else 'cathode'} lead loops over into "
            f"{H(pins[other][0])}. Keep the body upright so it clears its neighbours.", [ref], holes(ref), "Input board")
    add("in", "C1 470 µF, standing",
        f"+ in {H('in:C2')}, − in {H('in:C4')}: the stripe faces column 5. Its 5 mm leads are two holes apart.",
        ["C1"], holes("C1"), "Input board")
    add("in", "The runs on the back",
        "Turn the board over and join the holes along each line with bare tinned wire, soldered at every hole it "
        "passes (or, for two neighbours, a solder bridge). The back view below shows them as you'll see them. "
        "Trim every lead first. Column 2 is 12 V, column 5 ground; check nothing touches across.",
        [("run", "in")], [], "Input board")
    add("reg", "U1 R-78E, standing",
        f"Pin 1 (+Vin) in {H('reg:I5')}, pin 2 (GND) in {H('reg:I4')}, pin 3 (+5 V) in {H('reg:I3')}, the marking "
        "side toward the lens end. The body sits over the bottom rows.", ["U1"], holes("U1"), "Regulator board")
    if v == "rgbw":
        add("reg", "C3 1000 µF, standing",
            f"+ in {H('reg:C3')}, − in {H('reg:C4')}: the stripe faces column 4. Bend its 3.5 mm leads in to the "
            "holes, 0.1 in apart. It steadies the ring's 5 V where its wires leave.", ["C3"], holes("C3"), "Regulator board")
    add("reg", "The runs on the back",
        "Column 3 is 5 V, column 4 ground, column 5 12 V for the regulator's input. Ground also runs along row A to "
        "A5, where it comes in from the input board." + (" 5 V runs up column 3 to A3 for the ring." if v == "rgbw" else ""),
        [("run", "reg")], [], "Regulator board")
    add("drv", "U3 74HCT125, lying",
        f"Across rows A and D in columns 3–9, notch to the right: pin 1 in {H('drv:D9')}, pin 7 in {H('drv:D3')}, "
        f"pin 8 in {H('drv:A3')}, pin 14 in {H('drv:A9')}. Solder it straight to the board, no socket: the top "
        "face is the tight side.", ["U3"], holes("U3"), "Driver board")
    add("drv", "C2 0.1 µF, standing",
        f"In {H('drv:A11')} and {H('drv:B11')}, right beside pin 14. Either way round.", ["C2"], holes("C2"), "Driver board")
    if v == "rgbw":
        add("drv", "R1 330 Ω, lying",
            f"From {H('drv:E7')} (gate 1's output) to {H('drv:E3')}, flat on the board along row E. Its other end is "
            "the ring's data.", ["R1"], holes("R1"), "Driver board")
    else:
        add("drv", "R2 100 Ω, lying",
            f"From {H('drv:E7')} (gate 1's output) to {H('drv:E3')}, flat along row E.", ["R2"], holes("R2"), "Driver board")
        add("drv", "R3 10 kΩ, lying",
            f"From {H('drv:E1')} to {H('drv:A1')}, flat along column 1. It holds the MOSFET off while the XIAO boots.",
            ["R3"], holes("R3"), "Driver board")
        add("drv", "Q1 TN0702, lying",
            f"Drain in {H('drv:F3')}, gate in {H('drv:F4')}, source in {H('drv:F5')}: bend its legs 90° and lay it on "
            "its back toward the bottom edge. Check the pin order on the datasheet against your part before soldering.",
            ["Q1"], holes("Q1"), "Driver board")
    add("drv", "The runs on the back",
        "Row A is 5 V (gates 3 and 4 tied off, like the pixel board); pins 4–7 are ground, and pin 1 joins them round "
        "rows E and F. Pins 2 and 3 each drop to row E for their wire and resistor." +
        (" On the WW board the gate runs along row E to F4, and column 1 is ground for R3." if v == "ww" else ""),
        [("run", "drv")], [], "Driver board")
    order = ["cable_p", "cable_n", "v12_reg", "gnd_reg", "v5_up", "gnd_up", "v5_xiao", "gnd_xiao", "d0"] + \
            (["din", "v5_ring", "gnd_ring"] if v == "rgbw" else ["v12_ring", "sw_ring"])
    W = {w[0]: w for w in L.wires}
    add("in", "Stick the boards to the card",
        "Underside: the input board on the +x side and the regulator board on the −x side, their top edges level, "
        "on 1 mm foam tape over trimmed solder tails. Top face: the XIAO, antenna toward the back wall, and the driver "
        "board just above it. The map at the top shows where.", [], [], "Wiring")
    for key in order:
        _, net, colour, route, _, what = W[key]
        a, z = route[0], route[-1]
        ends = [e for e in (a, z) if e.split(":")[0] in S.RB_BOARDS]
        board = ends[0].split(":")[0] if ends else "drv"
        col = {"red": "Red", "black": "Black", "signal": "Signal-colour"}[colour]
        length = sum(math.dist(p, q) for p, q in zip(S.rb_wire_points(route), S.rb_wire_points(route)[1:])) + 15
        if key == "v5_xiao":
            note = " Leave this one off until the power test below."
        elif key == "gnd_xiao":
            note = " Leave it off with the 5 V one."
        else:
            note = ""
        add(board, f"Wire: {pretty(what).split(',')[0]}",
            f"{col}, about {5 * round(length / 5):.0f} mm: {html.escape(L.end_name(a))} to {html.escape(L.end_name(z))}. "
            f"{html.escape(pretty(what)).capitalize()}.{note}", [("wire", key)], ends, "Wiring")
    add("reg", "Power test, XIAO off",
        "Before the XIAO's 5V and GND wires go on: put 12 V on the cable either way round (a bench supply with the current "
        "limited to 0.2 A). The regulator board's column 3 should read 5.0 V to column 4, the driver board's row A 5.0 V "
        "to D3, and nothing gets warm. Then power off and solder the XIAO's two wires.", [], ["reg:E2", "reg:E5"], "Test")
    add("drv", "Flash, test and coat",
        "Flash the XIAO over USB with the " + ("rgbw" if v == "rgbw" else "ww") + ".yaml ESPHome config, then put it "
        "back on 12 V and turn the light on from Home Assistant. When it works, brush conformal coating over all "
        "three boards, keeping it off the XIAO's USB socket.", [], [], "Test")
    return out


# ---------------------------------------------------------------- the page
def page(v):
    bad = S.rb_layout_check()
    if bad:
        raise SystemExit("ring layout check failed: " + "; ".join(bad))
    L = Layout(v)
    st = steps(L)
    step_of = {}
    for i, s in enumerate(st, 1):
        for k in s["keys"]:
            step_of[k] = i
    boards = "\n".join(f'<figure class="bfig" data-board="{b}"><figcaption>{S.RB_BOARDS[b][6]} · '
                       f'{"top face" if S.RB_BOARDS[b][0] == S.RING_TOP else "underside"}</figcaption>'
                       f'{board_svg(L, b, step_of)}</figure>' for b in BOARD_ORDER)
    backs = "\n".join(f'<figure class="bfig"><figcaption>{S.RB_BOARDS[b][6]}, from the back</figcaption>'
                      f'{board_svg(L, b, {k: 0 for k in step_of}, back=True)}</figure>' for b in BOARD_ORDER)
    # hole tables
    tables = []
    for b in BOARD_ORDER:
        rows = sorted((h for h in L.hole if h.startswith(b + ":")), key=lambda h: (S.RB_ROWS.index(short(h)[0]), int(short(h)[1:])))
        tr = "".join(f'<tr><td><code class="h {NET_CLS[L.hole[h][0]]}">{short(h)}</code></td><td>{html.escape(pretty(S.RB_NET_NAMES[L.hole[h][0]]))}</td>'
                     f'<td>{html.escape(pretty(L.hole[h][1]))}</td></tr>' for h in rows)
        tables.append(f'<div class="tbl"><h3>{S.RB_BOARDS[b][6]}</h3><table><thead><tr><th>Hole</th><th>Net</th><th>What</th></tr></thead>'
                      f'<tbody>{tr}</tbody></table></div>')
    wires = "".join(
        f'<tr><td><i class="wsw {WIRE_CLS[c]}"></i></td><td>{html.escape(L.end_name(r[0]))}</td><td>{html.escape(L.end_name(r[-1]))}</td>'
        f'<td>{html.escape(pretty(S.RB_NET_NAMES[n]))}</td>'
        f'<td class="num">{5 * round((sum(math.dist(p, q) for p, q in zip(S.rb_wire_points(r), S.rb_wire_points(r)[1:])) + 15) / 5):.0f}</td></tr>'
        for k, n, c, r, _, what in L.wires)
    parts = "".join(f'<li><b>{ref}</b> {html.escape(pretty(val))} · {bname(next(p[0] for kk, p in pins.items() if kk != "body")).lower()}</li>'
                    for ref, kind, pins, _, val in L.parts)
    data = [dict(board=s["board"], title=s["title"], how=s["how"], phase=s["phase"],
                 ring=[[*board_view(h.split(":")[0])[0](*S.rb_hole(h)[:2])] for h in s["ring"]]) for s in st]
    css = re.search(r"<style>(.*?)</style>", G.TEMPLATE, re.S).group(1).replace("{{", "{").replace("}}", "}")
    other = "ww" if v == "rgbw" else "rgbw"
    return (PAGE.replace("/*GUIDE_CSS*/", css).replace("<!--MAP-->", card_map(L)).replace("<!--BOARDS-->", boards)
            .replace("<!--BACKS-->", backs).replace("<!--TABLES-->", "\n".join(tables)).replace("<!--WIRES-->", wires)
            .replace("<!--PARTS-->", parts).replace("/*DATA*/null", json.dumps(data, ensure_ascii=False))
            .replace("{RING}", RING[v]).replace("{OTHER}", RING[other]).replace("__NSTEPS__", str(len(st)))
            .replace("{INTRO}", INTRO[v]).replace("{OTHER_URL}", f"OTHER_URL_{other.upper()}")
            .replace("{PIXEL_URL}", LINKS["pixel"]).replace("{MODEL_URL}", LINKS["model"]))


INTRO = {
    "rgbw": "For the 16-pixel SK6812 RGBW ring. The XIAO's D0 is lifted to 5 V by the 74HCT125 and goes to the ring's "
            "data through 330 Ω; the regulator feeds the ring 5 V with 1000 µF across it.",
    "ww": "For a plain 12 V warm-white ring. The ring's + takes 12 V from the input board, and a TN0702 MOSFET on the "
          "driver board switches its − to dim it, driven by the XIAO's D0 through the 74HCT125.",
}
PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ring Light Boards · {RING}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;600&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Sans+Condensed:wght@600;700&display=swap">
<style>
/*GUIDE_CSS*/
:root { --ngate: #b04fc4; --nsw: #6b7280; --wred: #d8392b; --wblack: #2a2e33; --wsig: #e9b81f; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --wblack: #c3c9d0; } }
:root[data-theme="dark"] { --wblack: #c3c9d0; }
.maps { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; margin: 0 0 22px; }
.mapfig, .bfig { margin: 0; background: var(--surface); border: 1px solid var(--rule); border-radius: 10px; padding: 10px 12px 6px; }
.mapfig figcaption, .bfig figcaption { font: 600 13px/1.3 var(--font); color: var(--muted); margin-bottom: 4px; }
svg.map { display: block; width: 100%; height: auto; }
.card { fill: color-mix(in srgb, var(--fg) 6%, var(--surface)); stroke: var(--rule); stroke-width: .3; }
.xiao { fill: #1d5c3a; stroke: #0f3a24; stroke-width: .3; } .xpad { fill: var(--pad); }
.mapboard { fill: var(--pcb); opacity: .85; } .mappart { fill: #8b939b; opacity: .8; }
.slot { fill: var(--bg); stroke: var(--muted); stroke-width: .25; stroke-dasharray: .6 .4; }
.maptxt { fill: var(--fg); font: 500 1.7px var(--font); } .maptxt.small { font-size: 1.3px; fill: var(--muted); } .maptxt.b { font-size: 1.3px; }
.xiao + .maptxt { fill: #fff; } .maptxt.b { font-weight: 600; }
.mapwire { fill: none; stroke-width: .7; stroke-linecap: round; stroke-linejoin: round; }
.mapwire.wred, .wend.wred { stroke: var(--wred); } .mapwire.wblack, .wend.wblack { stroke: var(--wblack); } .mapwire.wsig, .wend.wsig { stroke: var(--wsig); }
.end { fill: var(--muted); font: 600 1.25px var(--mono); letter-spacing: .08em; }
.boards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; align-items: start; }
#boards { grid-template-columns: minmax(0, 1fr); }
#boards .bfig { display: none; } #boards .bfig.on { display: block; }
#boards.all { grid-template-columns: repeat(3, minmax(0, 1fr)); } #boards.all .bfig { display: block; }
#boards .bfig[data-board="in"] svg.rb, #boards .bfig[data-board="reg"] svg.rb { max-width: 430px; margin: 0 auto; }
#boards.all .bfig svg.rb { max-width: none; }
@media (max-width: 1000px) { .boards { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 640px) { .boards { grid-template-columns: minmax(0, 1fr); } }

svg.rb { display: block; width: 100%; height: auto; }
svg.rb .lab { fill: var(--silk); font: 500 1.2px var(--mono); } .bfig svg.rb .lab { fill: var(--muted); }
svg.rb .end { font-size: 1.1px; }
.run { fill: none; stroke: #c8ccd1; stroke-width: .75; stroke-linecap: round; stroke-linejoin: round; stroke-dasharray: 1.1 .5; }
svg.back .run { stroke-dasharray: none; stroke-width: 1.0; }
.run.n12 { stroke: var(--n12); } .run.ngnd { stroke: var(--ngnd-case); } .run.n5 { stroke: var(--n5); } .run.nac { stroke: var(--nac); }
.run.ncbl { stroke: var(--ncbl); } .run.nd0 { stroke: var(--nd0); } .run.ndata { stroke: var(--ndata); } .run.ngate { stroke: var(--ngate); } .run.nsw { stroke: var(--nsw); }
.runjoint { fill: #e6e8ea; }
.lead { fill: #f4f5f6; stroke: #333; stroke-width: .15; }
.ghost { opacity: .28; }
.ecap { fill: #2b4b7e; stroke: #9db3d6; stroke-width: .25; } .ecapstripe { fill: #d4dbe6; } .pm { fill: #2b4b7e; font: 700 1.3px var(--font); }
.diode { fill: #26292c; stroke: #8b939b; stroke-width: .2; } .band { fill: #e9ecef; }
.loop { fill: none; stroke: #b9bec4; stroke-width: .3; }
.dip { fill: #1f2226; stroke: #6b737b; stroke-width: .2; } .notch { fill: none; stroke: #9aa3ad; stroke-width: .25; } .pin1 { fill: #9aa3ad; }
.reg { fill: #2c2f33; stroke: #6b737b; stroke-width: .2; } .regface { stroke: #e9b81f; stroke-width: .3; }
.regmark { fill: #e9b81f; font: 600 .9px var(--font); }
.fuse { fill: #e2b33c; stroke: #8a6a14; stroke-width: .25; } .fusetxt { fill: #3b2c05; font: 600 1px var(--font); }
.cer { fill: #d98a2b; stroke: #8a5414; stroke-width: .2; }
.res { fill: #c9b48a; stroke: #7d6b45; stroke-width: .2; } .leg { stroke: #c0c4c9; stroke-width: .3; }
.to92 { fill: #1f2226; stroke: #6b737b; stroke-width: .2; }
.ptxt { fill: #f4f5f6; font: 600 1.2px var(--font); } .ptxt.small { font-size: .85px; font-weight: 500; }
.axlab { fill: #f4f5f6; font: 600 1.05px var(--font); paint-order: stroke; stroke: var(--pcb); stroke-width: .35; }
.pinno { fill: #c9ccd0; font: 500 .85px var(--mono); }
.wend { fill: var(--pcb); stroke-width: .5; }
.wtag { fill: var(--fg); font: 600 1.05px var(--font); paint-order: stroke; stroke: var(--surface); stroke-width: .35; }
.wlead { stroke: var(--muted); stroke-width: .15; stroke-dasharray: .4 .3; }
svg.rb [data-s].later { display: none; }
svg.rb [data-s].done { opacity: .5; }
svg.rb.all [data-s].done { opacity: 1; }
.hlring { fill: none; stroke: var(--hl); stroke-width: .42; }
@media (prefers-reduced-motion: no-preference) { .hlring { animation: pulse 1.6s ease-in-out infinite; } }
@keyframes pulse { 50% { stroke-width: .8; } }
.panel h3 { font: 700 20px/1.2 var(--cond); }
.how { color: var(--fg); font-size: 14.5px; margin: 0; }
.how code.h, td code.h { font: 600 12.5px var(--mono); padding: 1px 5px; border-radius: 4px; background: color-mix(in srgb, var(--fg) 8%, transparent); }
code.h.n12 { box-shadow: inset 0 -2px var(--n12); } code.h.ngnd { box-shadow: inset 0 -2px var(--ngnd-case); }
code.h.n5 { box-shadow: inset 0 -2px var(--n5); } code.h.nac { box-shadow: inset 0 -2px var(--nac); } code.h.ncbl { box-shadow: inset 0 -2px var(--ncbl); }
code.h.nd0 { box-shadow: inset 0 -2px var(--nd0); } code.h.ndata { box-shadow: inset 0 -2px var(--ndata); }
code.h.ngate { box-shadow: inset 0 -2px var(--ngate); } code.h.nsw { box-shadow: inset 0 -2px var(--nsw); }
.sec { margin-top: 30px; }
.tbls { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; }
table { border-collapse: collapse; width: 100%; font-size: 13.5px; }
th, td { text-align: left; padding: 5px 8px; border-bottom: 1px solid var(--rule); vertical-align: top; }
th { font: 600 12px var(--mono); color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
td.num { text-align: right; font-variant-numeric: tabular-nums; }
.wsw { display: inline-block; width: 18px; height: 5px; border-radius: 3px; }
.wsw.wred { background: var(--wred); } .wsw.wblack { background: var(--wblack); } .wsw.wsig { background: var(--wsig); }
ul.parts { columns: 2; padding-left: 18px; margin: 0; font-size: 14px; }
.note { color: var(--muted); font-size: 14px; max-width: 75ch; }
.note a, .lede a { color: var(--accent); }
.legend .sw.n12 { background: var(--n12); } .legend .sw.ngnd { background: var(--ngnd-case); } .legend .sw.n5 { background: var(--n5); }
.legend .sw.nac { background: var(--nac); } .legend .sw.ncbl { background: var(--ncbl); } .legend .sw.nd0 { background: var(--nd0); }
.legend .sw.ndata { background: var(--ndata); } .legend .sw.ngate { background: var(--ngate); } .legend .sw.nsw { background: var(--nsw); }
</style></head><body>
<div class="wrap">
<header>
  <div class="eyebrow">Landscape spotlight · ring insert · {RING}</div>
  <h1>Ring Light Boards · {RING}</h1>
  <p class="lede">{INTRO} Three small boards cut from plain perfboard, hole by hole, from the same layout as the
  <a href="{MODEL_URL}">3D model</a>, whose fit checks they pass. The <a href="{OTHER_URL}">{OTHER} ring's guide</a>
  uses the same boards with a few different parts.</p>
</header>

<section aria-label="Where everything goes">
<h2>Where everything goes</h2>
<div class="maps"><!--MAP--></div>
</section>

<section class="stepper" aria-label="The boards at each step">
  <div>
    <div class="boards" id="boards"><!--BOARDS--></div>
    <div class="legend">
      <span><i class="sw n12"></i>12 V</span><span><i class="sw ngnd"></i>ground</span><span><i class="sw n5"></i>5 V</span>
      <span><i class="sw ncbl"></i>cable +, before the fuse</span><span><i class="sw nac"></i>cable, before the bridge</span>
      <span><i class="sw nd0"></i>XIAO data</span><span><i class="sw ndata"></i>data, 5 V</span>
      <span><i class="sw ngate"></i>MOSFET gate</span><span><i class="sw nsw"></i>ring −, switched</span>
      <span>Dashed: a run on the back, seen through the board. Ringed dots: wire ends, labelled with where they go.</span>
    </div>
  </div>
  <div class="panel">
    <div class="count"><span id="phase" class="phase-name"></span><span id="count" class="count-n"></span></div>
    <div class="cap-body" aria-live="polite"><h3 id="title"></h3><p class="how" id="how"></p></div>
    <div class="ctl">
      <button id="prev" type="button" class="btn" aria-label="Previous step">←</button>
      <input type="range" id="slider" min="1" max="__NSTEPS__" value="1" aria-label="Step">
      <button id="next" type="button" class="btn" aria-label="Next step">→</button>
    </div>
    <div class="ctl2"><button id="all" type="button" class="ghost">Show the finished boards</button></div>
  </div>
</section>

<section class="sec" aria-label="The backs">
<h2>From the back, for the runs</h2>
<p class="note">Each board turned over left to right, the way you'll hold it to solder the runs. Join the holes along each
line with bare tinned wire (22 AWG, solid), soldered at every hole it passes; for two neighbouring holes a solder bridge
is enough. Parts are shown faintly where they sit on the other side.</p>
<div class="boards"><!--BACKS--></div>
</section>

<section class="sec" aria-label="Parts">
<h2>Parts on the boards</h2>
<ul class="parts"><!--PARTS--></ul>
<p class="note">Plus the XIAO ESP32-C6, the ring and the hook-up wire. Every part and its DigiKey number is in the
bill of materials (bom.csv). The <a href="{PIXEL_URL}">pixel board's guide</a> is the same idea on a striped board.</p>
</section>

<section class="sec" aria-label="Wires">
<h2>Wires</h2>
<table><thead><tr><th></th><th>From</th><th>To</th><th>Net</th><th class="num">About, mm</th></tr></thead><tbody><!--WIRES--></tbody></table>
<p class="note">Lengths follow the model's routes, plus 15 mm for stripping and slack. 22 AWG silicone wire. The power
pair and the ring's signal pass through the card's two slots; the ring's wires go up through the slot in the ring
holder's deck.</p>
</section>

<section class="sec" aria-label="Every hole">
<h2>Every hole</h2>
<div class="tbls"><!--TABLES--></div>
</section>
</div>
<script>
(() => {
  const D = /*DATA*/null, N = D.length
  const svgs = [...document.querySelectorAll("#boards svg.rb")], figs = [...document.querySelectorAll("#boards .bfig")]
  const slider = document.getElementById("slider")
  let k = 1, all = false
  function show(n) {
    k = Math.max(1, Math.min(N, n)); slider.value = k
    const s = D[k - 1]
    document.getElementById("phase").textContent = s.phase
    document.getElementById("count").textContent = `Step ${k} of ${N}`
    document.getElementById("title").textContent = s.title
    document.getElementById("how").innerHTML = s.how
    svgs.forEach(svg => {
      svg.classList.toggle("all", all)
      svg.querySelectorAll("[data-s]").forEach(g => {
        const t = +g.dataset.s
        g.classList.toggle("later", !all && t > k)
        g.classList.toggle("done", !all && t < k)
      })
      const rings = svg.querySelector(".rings")
      rings.replaceChildren()
      if (!all && svg.dataset.board === s.board) s.ring.forEach(([u, v]) => {
        const c = document.createElementNS("http://www.w3.org/2000/svg", "circle")
        c.setAttribute("class", "hlring"); c.setAttribute("cx", u); c.setAttribute("cy", v); c.setAttribute("r", 1.45)
        rings.append(c)
      })
    })
    figs.forEach(f => f.classList.toggle("on", all || f.dataset.board === s.board))
    document.getElementById("boards").classList.toggle("all", all)
    document.getElementById("prev").disabled = k === 1
    document.getElementById("next").disabled = k === N
    document.getElementById("all").textContent = all ? "Back to the steps" : "Show the finished boards"
  }
  document.getElementById("prev").onclick = () => { all = false; show(k - 1) }
  document.getElementById("next").onclick = () => { all = false; show(k + 1) }
  slider.oninput = () => { all = false; show(+slider.value) }
  document.getElementById("all").onclick = () => { all = !all; show(k) }
  document.addEventListener("keydown", e => {
    if (e.target.closest("input, textarea")) return
    if (e.key === "ArrowRight") { all = false; show(k + 1) }
    if (e.key === "ArrowLeft") { all = false; show(k - 1) }
  })
  show(1)
})()
</script></body></html>
"""

OUT = {v: os.path.join(HERE, "out", f"ring_board_guide_{v}.html") for v in RING}
URLS = {"RGBW": "ring_board_guide_rgbw.html", "WW": "ring_board_guide_ww.html"}


def main():
    for v in RING:
        doc = page(v)
        for k, url in URLS.items():
            doc = doc.replace(f"OTHER_URL_{k}", url)
        with open(OUT[v], "w") as fh:
            fh.write(doc)
        print(f"{os.path.relpath(OUT[v], HERE)}: {len(doc) // 1024} kB")


if __name__ == "__main__":
    main()
