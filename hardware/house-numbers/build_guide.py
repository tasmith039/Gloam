"""
Build and install guide for the lit house numbers: one page for all six styles, from laying out the number to the
sign on the wall. A switcher at the top picks the style; steps a style doesn't need drop out of its list.

Each style's numbers come from its own run of house_numbers.py (guide_data(): the digits, the bullets and their chain,
the box, the print plates, a section through a digit) and from bom.csv. The pictures are out/preview_*.png, beside the
page, so render_previews() has to run first: house_numbers.py --gallery does all of it and calls write() at the end.
The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the two read as a set.

Run:   ../../.venv/bin/python house_numbers.py --gallery   ->  ... out/house_numbers_build_guide.html
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _dot = eave.esc, eave._t, eave._w, eave._dot
V2_BOARD = eave.V2_BOARD                       # relative to an out/ folder, so it works from this guide's too
NAMES = {"row-face": "Face-lit", "row-halo": "Halo-lit", "row-face-street-stencil-backlight": "Street, lit",
         "row-halo-street-raised": "Street, raised", "column-face-post": "On a post",
         "loose-street-raised": "Loose digits"}


def name(g):
    return NAMES.get(g["config"], g["label"])


def shot(src, alt, caption):
    return (f'<figure class="fig"><img class="shot" src="{esc(src)}" alt="{esc(alt)}" loading="lazy">'
            f'<figcaption>{caption}</figcaption></figure>')


def per(guides, fn):
    """A block that differs by style: one copy per style; the page shows the chosen one's."""
    return "".join(f'<div class="sv" data-s="{g["config"]}">{fn(g)}</div>' for g in guides)


# ----------------------------------------------------------------- diagrams
def wiring_svg(g):
    """The box: the supply's fused lead into two WAGOs; J1 from them; J2's DATA and the WAGOs' 12 V and GND out to the
    first bullet."""
    W, H = 980, 470
    pw = g["power"]
    where = "top gland" if g["box"][2] == "t" else "side gland"
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="Controller box wiring">',
           '<rect x="250" y="28" width="600" height="420" rx="12" class="encl"/>', _t(836, 438, "Controller box", "lab hd mut", "end"),
           '<rect x="14" y="180" width="140" height="120" rx="8" class="blk"/>',
           _t(84, 214, "12 V supply", "lab hd"), _t(84, 234, pw["supply"]["model"], "lab sm"), _t(84, 252, "IP67", "lab sm"),
           _t(84, 280, "mains: covered outlet", "lab sm mut"),
           _w([(154, 205), (320, 205), (320, 118)], "p"), _w([(154, 275), (320, 275), (320, 350)], "g"),
           eave._fuse(196, 205, f"{pw['fuse']:g} A"),
           '<rect x="242" y="190" width="16" height="100" rx="4" class="gland"/>', _t(250, 312, "floor gland: 12 V in", "lab sm")]
    for y, kind, label in ((78, "p", "WAGO 221-413: +12 V"), (350, "g", "WAGO 221-413: GND")):
        out += [f'<rect x="300" y="{y}" width="120" height="40" rx="6" class="blk"/>', _t(430, y + 25, label, "lab sm", "start")]
        py = y + 40 if kind == "p" else y
        out += [_dot(x, py) for x in (320, 360, 400)]
    out += ['<rect x="470" y="170" width="170" height="120" rx="6" class="pcb"/>',
            _t(555, 222, "V2 board", "lab hd inv"), _t(555, 240, "bullets build", "lab sm inv"),
            _t(498, 190, "J1 +", "lab xs inv", "start"), _t(498, 282, "J1 −", "lab xs inv", "start"),
            _t(632, 252, "J2 DATA", "lab xs inv", "end"),
            _w([(360, 118), (360, 140), (490, 140), (490, 170)], "p"), _w([(360, 350), (360, 320), (490, 320), (490, 290)], "g"),
            '<rect x="700" y="170" width="100" height="120" rx="6" class="blk"/>',
            _t(750, 212, "Run start", "lab hd"), _t(750, 230, "3-core", "lab sm"), _t(750, 248, "20 AWG", "lab sm mut"),
            _w([(640, 236), (700, 236)], "d"), _w([(400, 118), (400, 128), (750, 128), (750, 170)], "p"),
            _w([(400, 350), (400, 336), (750, 336), (750, 290)], "g"),
            _w([(800, 214), (930, 214)], "p"), _w([(800, 230), (930, 230)], "d"), _w([(800, 246), (930, 246)], "g"),
            '<rect x="842" y="190" width="16" height="80" rx="4" class="gland"/>', _t(850, 292, where, "lab sm"),
            _t(960, 200, f"to digit {g['order'][0] + 1}", "lab sm", "end"), _t(960, 270, "bullet 1", "lab sm mut", "end"),
            _t(550, 70, "Only DATA comes off the board: the string's 12 V and GND come straight off the WAGOs.", "lab sm mut"),
            "</svg>"]
    return "".join(out)


def layout_svg(g):
    """The sign from the front: its pieces, the digits, every bullet and strip pixel numbered in data order, the leads,
    and the jumpers to cut."""
    P = g["plan"]
    Y0 = P["ymin"]
    Wm, Hm = P["size"][0], P["size"][1] - Y0
    Wpx = 960
    k = min((Wpx - 40) / Wm, (1500 if P["layout"] == "column" else 900) / Hm)
    ox, oy = (Wpx - Wm * k) / 2, 24
    Hs = oy + Hm * k + 44
    X = lambda x: ox + x * k                       # noqa: E731
    Y = lambda y: oy + (P["size"][1] - y) * k      # noqa: E731
    path = lambda pts, closed=False: "M" + " L".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts) + (" Z" if closed else "")  # noqa: E731
    loose = P["layout"] == "loose"
    out = [f'<svg viewBox="0 0 {Wpx} {Hs:.0f}" class="dia" role="img" aria-label="{esc(name(g))}: the sign from the front, '
           'bullets numbered">']
    plq = "plq" if g["style"] == "face" else "plq light"
    for x0, y0, x1, y1, kind, _ in P["rects"]:
        cls = ("plq dark" if loose else "box") if kind == "box" else plq
        out.append(f'<rect x="{X(x0):.1f}" y="{Y(y1):.1f}" width="{(x1 - x0) * k:.1f}" height="{(y1 - y0) * k:.1f}" '
                   f'rx="{3 if kind == "box" else 0}" class="{cls}"/>')
        if kind == "box":
            out.append(_t(round(X((x0 + x1) / 2), 1), round(Y((y0 + y1) / 2) + 4, 1), "Box", "lab sm mut"))
    if "bar" in P:
        bx0, by0, bx1, by1 = P["bar"]
        out.append(f'<rect x="{X(bx0):.1f}" y="{Y(by1):.1f}" width="{(bx1 - bx0) * k:.1f}" height="{(by1 - by0) * k:.1f}" '
                   'class="plq dark"/>')
        for x in P["bar_cuts"][1:-1]:
            out.append(f'<line x1="{X(x):.1f}" y1="{Y(by1):.1f}" x2="{X(x):.1f}" y2="{Y(by0):.1f}" class="cutline"/>')
    dcls = "dgt" if (not loose and g["style"] == "face") else "dgt dark"
    for dg in P["digits"]:
        for pts, closed in dg["strokes"]:
            out.append(f'<path d="{path(pts, closed)}" class="{dcls}" style="stroke-width:{P["s"] * k:.1f}px"/>')
    tcls = "txt lit" if g["street_style"] == "stencil" else "txt"
    for strk in P["text"]:
        for pts, closed in strk:
            out.append(f'<path d="{path(pts, closed)}" class="{tcls}" style="stroke-width:{P["text_s"] * k:.1f}px"/>')
    if P["rule"]:
        x0, x1, y, t = P["rule"]
        out.append(f'<path d="{path([(x0 + t / 2, y), (x1 - t / 2, y)])}" class="{tcls}" style="stroke-width:{t * k:.1f}px"/>')
    for (a, b, kind, pts), l in zip(P["chain"], g["links"]):
        if kind == "strip":
            out.append(f'<path d="{path(pts)}" class="strip"/>')
            continue
        out.append(f'<path d="{path(pts)}" class="{"lead" if kind == "lead" and not l["cut"] else "jmp"}"/>')
        if l["cut"]:
            mid = pts[len(pts) // 2] if len(pts) > 2 else [(pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2]
            out.append(f'<text x="{X(mid[0]):.1f}" y="{Y(mid[1]) - 7:.1f}" class="cut" text-anchor="middle">'
                       f'{l["cut"]:.0f}</text>')
    n = 0
    r = min(10.0, max(4.0, 6.0 * k))
    for kd in g["order"]:
        for x, y in P["digits"][kd]["pixels"]:
            n += 1
            out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{r:.1f}" class="pxn"/>')
            if r >= 7:
                out.append(f'<text x="{X(x):.1f}" y="{Y(y) + 3.4:.1f}" class="pxt" text-anchor="middle">{n}</text>')
    for x, y in P["text_px"] + P["back_px"]:
        n += 1
        out.append(f'<rect x="{X(x) - 5:.1f}" y="{Y(y) - 5:.1f}" width="10" height="10" rx="2" class="spx"/>')
    out.append(_t(round(Wpx / 2), round(Hs - 12), f"{P['size'][0]:.0f} × {Hm:.0f} mm, from the front", "lab sm mut"))
    out.append("</svg>")
    return "".join(out)


def splice_svg():
    """A jumper between two digits: the string cut between them, a length of 3-core spliced in."""
    W, H = 960, 220
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="A jumper spliced between two digits">',
           '<circle cx="70" cy="110" r="26" class="px"/>', '<circle cx="890" cy="110" r="26" class="px"/>',
           _t(70, 160, "a digit's last bullet", "lab sm"), _t(70, 178, "(its out end)", "lab sm mut"),
           _t(890, 160, "the next one's first", "lab sm"), _t(890, 178, "(its in end)", "lab sm mut")]
    rows = [("p", 80, "12 V"), ("d", 110, "DATA"), ("g", 140, "GND")]
    for kind, y, label in rows:
        out += [_w([(96, y), (864, y)], kind), _t(300, y - 6, label, "lab xs", "start")]
    for x in (250, 710):
        for _, y, _ in rows:
            out.append(f'<rect x="{x - 14}" y="{y - 8}" width="28" height="16" rx="4" class="splice"/>')
    out += [_t(480, 200, "jumper: 3-core 20 AWG, cut to the length on the drawing", "lab sm"),
            _t(160, 200, "stub", "lab sm mut"), _t(800, 200, "stub", "lab sm mut"),
            _t(480, 34, "Data runs one way: a bullet's out end to the next one's in end. Keep each piece the right way round.",
               "lab sm mut"), "</svg>"]
    return "".join(out)


SEC_CLS = {"wall": "s-wall", "digit": "s-digit", "bullet": "s-bullet", "dome": "s-dome", "lead": "s-lead", "cap": "s-cap",
           "bar": "s-cap", "stud": "s-stud", "spacer": "s-cap", "strip": "s-strip", "diffuser": "s-digit",
           "backer": "s-digit", "letter": "s-cap"}
SEC_ORDER = ("wall", "tile", "backer", "strip", "diffuser", "spacer", "stud", "bar", "digit", "cap", "letter", "bullet",
             "dome", "lead")


def _section(E, g, S, z1, y0, y1, labels, rays, sid, aria, digit_cls="s-digit"):
    """A cut drawn side on: z (out from the wall) across, y up. labels: [((z, y), text)], leaders out to the right."""
    z0 = -E.WALL_T * 0.6
    k = min(6.0, 560 / (z1 - z0), 520 / (y1 - y0))
    ox, oy = 24, 22
    W, H = 960, oy + (y1 - y0) * k + 30
    X = lambda z: ox + (z - z0) * k             # noqa: E731
    Y = lambda y: oy + (y1 - y) * k             # noqa: E731
    out = [f'<svg viewBox="0 0 {W} {H:.0f}" class="dia" role="img" aria-label="{esc(aria)}">',
           f'<defs><clipPath id="clip-{sid}"><rect x="{X(z0):.1f}" y="{Y(y1):.1f}" width="{(z1 - z0) * k:.1f}" '
           f'height="{(y1 - y0) * k:.1f}"/></clipPath><marker id="arr-{sid}" viewBox="0 0 10 10" refX="8" refY="5" '
           'markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="ray-head"/>'
           f'</marker></defs><g clip-path="url(#clip-{sid})">']
    tile_cls = "s-tile-face" if g["style"] == "face" else "s-tile-halo"
    for nm in SEC_ORDER:
        polys = S["parts"].get(nm) or []
        if polys:
            d = " ".join("M" + " L".join(f"{X(z):.1f},{Y(y):.1f}" for z, y in p) + " Z" for p in polys)
            cls = tile_cls if nm == "tile" else (digit_cls if nm == "digit" else SEC_CLS[nm])
            out.append(f'<path d="{d}" class="{cls}" fill-rule="evenodd"/>')
    for r in rays:
        out.append(f'<path d="{"M" + " L".join(f"{X(z):.1f},{Y(y):.1f}" for z, y in r)}" class="ray" marker-end="url(#arr-{sid})"/>')
    out.append("</g>")
    out.append(f'<rect x="{X(z0):.1f}" y="{Y(y1):.1f}" width="{(z1 - z0) * k:.1f}" height="{(y1 - y0) * k:.1f}" class="frame"/>')
    lx = X(z1) + 24
    labels = sorted(labels, key=lambda l: Y(l[0][1]))
    ys = []
    for (_, y), _ in labels:
        t = max(Y(y), (ys[-1] + 24) if ys else oy + 8)
        ys.append(t)
    shift = max(0.0, ys[-1] - (H - 12)) if ys else 0.0
    for ((z, y), text), t in zip(labels, ys):
        t -= shift
        out += [f'<circle cx="{X(z):.1f}" cy="{Y(y):.1f}" r="3" class="anchor"/>',
                f'<path d="M{X(z):.1f},{Y(y):.1f} L{lx - 8:.1f},{t:.1f}" class="leader"/>',
                _t(round(lx), round(t + 4), text, "lab sm", "start")]
    out += [_t(round(X(z0) + 6), round(H - 10), "post" if g["mount"] == "post" else "wall", "lab xs mut", "start"),
            _t(round(X(z1) - 4), round(H - 10), "street →", "lab xs mut", "end"), "</svg>"]
    return "".join(out)


def section_svg(E, g):
    """A cut across a stroke through one bullet (house_numbers.section()), with the light's way out."""
    S = g["section"]
    py, hs, sid = S["py"], g["s"] / 2, g["config"]
    if g["layout"] == "loose":
        z1, y0, y1 = E.L_FRONT + 6, py - hs - 34, py + hs + 18
        dz = E.L_CLIP_Z - 3
        rays = [[(dz, py + 2 * s), (3, py + (hs + 4) * s), (E.L_GAP * 0.6, py + (hs + 30) * s)] for s in (1, -1)]
        labels = [((-E.WALL_T * 0.3, py + hs + 10), "Wall"),
                  ((E.L_FRONT - 1.5, py + 4), f"Dark face, {E.L_FRONT:.0f} mm off the wall"),
                  ((E.L_CLIP_Z + 1, py + 7.5), "Ribs hold the bullet, its dome toward the wall"),
                  ((E.L_GAP + 1, py - hs + 1), f"Open back, {E.L_GAP:.0f} mm off the wall: the light spreads round the digit")]
        return _section(E, g, S, z1, y0, y1, labels, rays, sid, "Section through a loose digit", "s-cap")
    z1, y0, y1 = E.FRONT + 6, py - hs - 30, py + hs + 16
    dz = E.TRAY_D + E.BUL_FLANGE_T + 4
    if g["style"] == "face":
        rays = [[(dz, py + o), (E.FRONT + 5, py + o * 3.5)] for o in (-2, 0, 2)]
        labels = [((E.FRONT - 0.5, py + 6), f"White digit: its {E.FACE_T:.0f} mm face glows"),
                  ((E.TRAY_D + 16, py + hs - 1.2), f"{E.DIGIT_WALL:.1f} mm sides, {E.DD:.0f} mm deep")]
        dc = "s-digit"
    else:
        rays = [[(dz, py + 2 * s), (E.FRONT - E.CAP_T - 3, py + (hs - 5) * s), (E.TRAY_D + E.HALO_GAP * 0.6, py + (hs + 2) * s),
                 (E.TRAY_D + 2, py + (hs + 18) * s)] for s in (1, -1)]
        labels = [((E.FRONT - 1, py + 5), "Dark cap: the digit reads dark by day"),
                  ((E.TRAY_D + E.HALO_GAP + 12, py + hs - 1.2), "White channel throws the light back"),
                  ((E.TRAY_D + E.HALO_GAP / 2, py - hs - 3), f"{E.HALO_GAP:.0f} mm gap: the light spills onto the plaque")]
        dc = "s-digit"
    labels += [((-E.WALL_T * 0.3, py + hs + 8), "Post" if g["mount"] == "post" else "Wall"),
               ((E.TRAY_D - E.SKIN_T / 2, py + hs + 8), f"Tile's {E.SKIN_T:.0f} mm face, {E.TRAY_D:.0f} mm off the wall"),
               ((E.TAIL_Z + 12, py), "Bullet: clips into its 12 mm hole from the front"),
               ((E.TAIL_Z - 6, py - 4), "Leads run behind the face")]
    return _section(E, g, S, z1, y0, y1, labels, rays, sid, f"Section through a {g['style']}-lit digit", dc)


def street_svg(E, g):
    """A cut through the street's first letter: the light box behind a stencil, or a raised letter's pins."""
    S = g["section_street"]
    if not S:
        return ""
    y0, y1 = S["y_range"]
    sid = g["config"] + "-st"
    if g["street_style"] == "stencil":
        sp = S["parts"].get("strip") or []
        ym = (sum(y for p in sp for _, y in p) / sum(len(p) for p in sp)) if sp else (y0 + y1) / 2
        labels = [((E.TRAY_D - E.SKIN_T / 2, (ym + y1) / 2), "The letter, cut through the tile's face"),
                  ((E.TRAY_D - E.SKIN_T - E.DIFF_T / 2, ym + 18), f"White diffuser, {E.DIFF_T} mm, glued behind the face"),
                  ((E.BACKER_T / 2, ym - 18), f"White backer on the wall, {E.BACKER_T} mm"),
                  ((E.BACKER_T + E.STRIP_T / 2, ym), "The strip on the backer, LEDs facing out")]
        rays = [[(E.BACKER_T + E.STRIP_T + 1, ym + 2 * s), (E.TRAY_D + 4, ym + 16 * s)] for s in (1, -1)]
        return _section(E, g, S, E.TRAY_D + 14, max(y0, ym - 40), min(y1, ym + 40), labels, rays, sid,
                        "Section through the lit street name")
    pins = [p for p in S["parts"].get("letter", []) if min(z for z, _ in p) < E.TRAY_D - 1]
    yp = (sum(y for p in pins for _, y in p) / sum(len(p) for p in pins)) if pins else (y0 + y1) / 2
    labels = [((E.TRAY_D + E.RAISE_T / 2, yp + 12), f"Raised letter, {E.RAISE_T:.0f} mm proud"),
              ((E.TRAY_D - E.SKIN_T - 1.5, yp), "Its pin, in a hole through the face, a dab of glue in it"),
              ((E.TRAY_D - E.SKIN_T / 2, yp - 12), f"The tile's {E.SKIN_T:.0f} mm face")]
    return _section(E, g, S, E.TRAY_D + 12, yp - 22, yp + 22, labels, [], sid, "Section through a raised letter")


# ----------------------------------------------------------------- tables
def bom_table(E, g):
    rows = []
    for r in E.bom_rows():
        q = E.bom_qty(r, g)
        if not q:
            continue
        usd = f"${r['approx_usd']}" if r["approx_usd"] else ""
        rows.append(f"<tr><td>{esc(r['item'])}</td><td class=n>{esc(q)}</td><td>{esc(r['spec'])}"
                    f"<div class=mut>{esc(r['where'])}</div></td><td class=n>{esc(usd)}</td><td>{esc(r['notes'])}</td></tr>")
    return ("<div class=\"scroll\"><table><thead><tr><th>Item</th><th class=n>Qty</th><th>What to get</th>"
            f"<th class=n>≈ each</th><th>Notes</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>")


def light_table(g):
    """Home Assistant's lights in data order: what each one is, its pixels, and the wiring after it."""
    jumps = {l["from"]: l for l in g["links"] if l["kind"] == "jumper"}
    by_name = {p[0]: p for p in g["partitions"]}
    seq = [f"Digit {k + 1}" for k in g["order"]] + [n for n in ("Street", "Backlight") if n in by_name]
    rows = []
    for nm in seq:
        _, a, b = by_name[nm]
        if nm.startswith("Digit"):
            shows, key = g["number"][int(nm.split()[1]) - 1], str(b + 1)
        else:
            shows, key = (g["street"] if nm == "Street" else "the wall"), ("street end" if nm == "Street" else None)
        j = jumps.get(key)
        if j:
            to = {"street": "the street strip", "backlight": "the backlight strip"}.get(j["to"], f"bullet {j['to']}")
            then = f"jumper, {j['cut']:.0f} mm, to {to}"
        else:
            then = "the end: seal it"
        sp = [l for l in g["links"] if l["kind"] == "splice" and nm.startswith("Digit") and a + 1 <= int(l["from"]) <= b]
        if sp:
            then += "; splice " + ", ".join(f"{l['cut']:.0f} mm after bullet {l['from']}" for l in sp)
        rows.append(f"<tr><td>{esc(nm)}</td><td>{esc(shows)}</td><td class=n>{b - a + 1}</td><td class=n>{a + 1}–{b + 1}</td>"
                    f"<td class=n>{a}–{b}</td><td>{esc(then)}</td></tr>")
    return ("<div class=\"scroll\"><table><thead><tr><th>Light</th><th>Shows</th><th class=n>Pixels</th>"
            "<th class=n>On the drawing</th><th class=n>In ESPHome</th><th>Then</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>")


def yaml_for(g):
    pw = g["power"]
    lines = ["substitutions:", f'  pixel_count: "{g["n_pix"]}"', f'  channel_watts: "{pw["channel_watts"]}"',
             f'  max_watts: "{pw["max_watts"]}"', "", "light:"]
    for nm, a, b in g["partitions"]:
        lines += ["  - platform: partition", f'    name: "{nm}"', "    segments:", "      - id: numbers",
                  f"        from: {a}", f"        to: {b}"]
    return "\n".join(lines)


# ----------------------------------------------------------------- steps
def steps(E, guides):
    L = E.LINKS
    every = [g["config"] for g in guides]
    only = lambda f: [g["config"] for g in guides if f(g)]   # noqa: E731
    plaque = only(lambda g: g["layout"] != "loose")
    S = []

    def step(sid, title, content, styles=None):
        S.append((sid, title, content, styles or every))

    step("design", "Lay out your number", f"""
<p>Open the <a href="{esc(L['designer'])}">sign designer</a>, type your number and pick a style. It draws the sign,
places the bullets along each digit's centre line, and works out the rest as you change it.</p>
<ul>
<li><b>Height.</b> 6 in (152 mm) is drawn here. Most codes ask for at least 4 in and a colour that stands out from the
wall; some ask for more on a house set well back. Check yours.</li>
<li><b>Stroke.</b> 24 mm. Much thinner than that and a bullet's flange won't fit between the digit's walls.</li>
<li><b>Styles.</b> Face-lit: white digits that glow, on a dark plaque. Halo-lit: dark digits standing off a light
plaque, the light spilling round them. A street name under a rule, lit through a stencil or in raised letters. A
strip under the plaque's lip that washes the wall. A column on a 4×4 post. Or loose halo digits on studs.</li>
<li><b>What you get back:</b> bullets per digit, strip pixels, the supply and fuse, the ESPHome lines, a print
estimate, the command that makes your print files, and a shopping list.</li>
</ul>
<p>Then make the print files and the viewer for your sign, for example:</p>
<pre><code>cd hardware/house-numbers
../../.venv/bin/python house_numbers.py --number 1407 --style halo --street "OAK ST" --street-style raised</code></pre>
<p class="note">This page is drawn for the model's placeholder number, 2468, with BIRCH LANE where there's a street
name. The designer gives the numbers for yours.</p>""")

    step("buy", "Get the parts", "<p>For this style's sign as drawn; the designer's shopping list counts them for your "
         "number. Prices are rough, in US dollars.</p>" + per(guides, lambda g: bom_table(E, g)))

    step("fit", "Print the fit check in PLA", """
<p><code>out/house_numbers_pla_fit_check.3mf</code> has five plates: samples for every style in one file. Print plate 1
in white PLA; it tells you most. The rest can be any colour.</p>
""" + shot("preview_fit.png", "The fit samples assembled", "Two sample tiles keyed together, a face-lit stroke on the "
           "left one and a halo stroke with its cap on the right.") + """
<ul class="check">
<li><b>Plate 1.</b> A bullet pushes into a sample tile's 12 mm hole from the front and its clips catch behind the
face. Loose or won't go: change <code>PX_HOLE_D</code> in <code>hardware/spotlight-v1/spotlight.py</code> and reprint.
The two tiles butt together, and a bowtie key pushes into the sockets across the seam from behind (too tight: raise
the last number in <code>KEY</code>). The face-lit stroke sits flat over its bullets on two #4 × 1/2 in screws; the
halo stroke stands on its posts on #4 × 3/4 in screws, and the cap's pins push into its face.</li>
<li><b>The glow.</b> In a dark room, light two bullets (any 12 V supply and a pixel tester, or the board once it's
built) and look at the face-lit stroke from across the room. You want the face to glow evenly enough to read, with no
hard spots. If the bullets show as dots, the white is too thin or too clear: try another white, or 1.2 mm
(<code>FACE_T</code>). The halo against the light sample tile should spread a hand's width round the stroke.</li>
<li><b>Plate 2: the street.</b> A stencil sample with its diffuser and backer, and a raised letter with its pins. The
diffuser drops in behind the face; the letter's pins push into their holes.</li>
<li><b>Plate 3: loose digits.</b> A stretch of channel with its rib, and spacers. A bullet clips into the rib, dome
toward the back, and a spacer slides over an M3 rod.</li>
<li><b>Plates 4 and 5: the box and lid.</b> The inserts go in, the cord sits in the groove, and the lid's six screws
pull it down evenly.</li>
</ul>""")

    def print_block(g):
        plates = "".join(f"<li>{esc(p)}</li>" for p in g["plates"])
        grams = ", ".join(f"{k.lower()} {v:.0f} g" for k, v in g["grams"].items())
        return (f"<p><code>out/{esc(g['asa'])}</code> carries Bambu Studio's ASA profile, with each plate's colour in "
                f"its name. Print with the door shut.</p><ol class=\"tight\">{plates}</ol>"
                f"<p class=\"mut\">About {sum(g['grams'].values()):.0f} g of ASA: {esc(grams)}.</p>")
    step("print", "Print the sign in ASA", per(guides, print_block) + """
<ul>
<li>Tiles, digits, caps, end caps, letters and the lid print face down, so the faces come out smooth; their first
layers are stepped in to hide the elephant's foot. The box prints on its back, keys and spacers flat. None needs
supports.</li>
<li><b>Colours.</b> Face-lit: white digits, the rest dark grey or black. Halo-lit: white digits, black or bronze caps, a
light grey or white plaque. Loose: everything dark. A digit that glows has to be a white that lets light through: the
fit check tells you.</li>
</ul>""")

    step("board", "Build the controller board", f"""
<p>The <a href="{V2_BOARD}">Spotlight V2 board</a>, built for bullets: JP1 linked 1-2, the R-78E regulator, and J2 as
a 3-pole block. Follow its own build guide.</p>
<ul>
<li><b>R1 stays 680 Ω.</b> The first bullet is close to the box, so the data line is short.</li>
<li>The NTC (J3) isn't needed here. Leave it off, or fit it and ignore it.</li>
<li>The board's fuse and bridge are for the board itself. The lights' current never goes through it.</li>
</ul>""")

    def box_dims(g):
        w, h, side = g["box"]
        return (f"<p>This style's box is {w:.0f} × {h:.0f} mm and {g['front']:.0f} mm deep, with the run start's gland in "
                f"its {'top' if side == 't' else 'side'}. Cut the cord to {g['groove'] + 10:.0f} mm.</p>")
    step("box", "Build the box", '<div class="two">' + shot("preview_box_open.png", "The controller box with its lid off",
         "Lid off: the board on its standoffs, the two WAGOs in their holder below it, the 12 V gland and the vent in the "
         "floor, and the run start's gland in the side.") +
         shot("preview_box_closed.png", "The controller box closed", "Closed: six M3 screws hold the lid.") + "</div>" +
         per(guides, box_dims) + """
<ol>
<li><b>Inserts.</b> Ten M3 heat-set inserts: six round the rim, four in the board's standoffs. Set them square, with
the iron at about 245 °C for ASA.</li>
<li><b>Floor.</b> The 1/4 in NPT gland goes in the left-hand hole (12 V in) and the M12 vent in the right-hand one. Run
a tap through if they're tight.</li>
<li><b>Run start.</b> The second gland goes in the side (the top, on a column). Its dome sits in the next piece's cable
port, out of sight.</li>
<li><b>Cord.</b> Press the 2 mm cord into the rim's groove and butt the ends together at the bottom.</li>
<li><b>WAGOs.</b> Two 221-413s lie in the holder's pockets, levers up: +12 V on the left, GND on the right.</li>
<li><b>Board.</b> Four M3 × 6 screws hold it on the standoffs. The two holes in the box's back stay clear for the wall
screws.</li>
</ol>""")

    def string_block(g):
        strips = []
        for l in g["links"]:
            if l["kind"] == "strip":
                n = g["text_px"] if l["from"] == "street" else g["back_px"]
                strips.append(f"<li><b>{'Street' if l['from'] == 'street' else 'Backlight'} strip:</b> {n} pixels, "
                              f"{n * 50} mm. Cut it on the copper pads after pixel {n}.</li>")
        legend = ('<div class="legend"><span><i class="sw" style="background:var(--muted)"></i>the string\'s own leads</span>'
                  '<span><i class="sw" style="background:var(--accent)"></i>jumpers and splices (cut lengths in mm)</span>'
                  + ('<span><i class="sw" style="background:var(--strip)"></i>strip</span>' if strips else "") + "</div>")
        return (f'<figure class="fig wide">{layout_svg(g)}{legend}</figure>' + light_table(g) +
                (f"<ul>{''.join(strips)}</ul>" if strips else ""))
    step("string", "Cut the string", per(guides, string_block) + """
<ol>
<li><b>Find the string's in end.</b> WS2811 strings run one way: the in end has the female pigtail, or an arrow on the
bullets points away from it. Bullet 1 is the one nearest the in end.</li>
<li><b>Count and cut</b> a piece for each digit, in the order above, cutting through the lead halfway to the next
bullet. Mark each piece's in end with tape. On a column, data starts at the bottom digit.</li>
<li><b>Jumpers.</b> Cut a length of 3-core for each jumper, to the lengths above. They're longer than the gap, to leave
room for the splices. A splice inside a digit is where the string's own lead is too short to reach the next bullet.</li>
<li><b>The run start</b> goes from the box's gland to the first bullet, plus about 150 mm inside the box to the WAGOs
and J2. The first digit keeps the string's in-end pigtail; the run start's mating pigtail plugs into it.</li>
</ol>""")

    step("bullets", "Fit the bullets and jumpers", shot("preview_tile_back.png", "A tile from behind with its bullets and leads",
         "A tile from behind (the digit reads backwards): the bullets' tails, the leads between them, the digit's screw "
         "holes, and the cable ports in the side walls.") + """
<ol>
<li><b>Lay the pieces face up</b> in order, the box first. The numbers on the drawing are the order the bullets go in.</li>
<li><b>Each digit:</b> feed its piece of string through from the front, in end first, and push each bullet into its
hole until its clips catch. The leads lie behind the face, tail to tail.</li>
<li><b>Jumpers:</b> pass each one through the cable ports in the two pieces' side walls, then splice it to the stubs:
12 V to 12 V, DATA to DATA, GND to GND. Solder, adhesive heat-shrink over each joint, then a bigger sleeve over all
three.</li>
</ol>
<figure class="fig wide">""" + splice_svg() + """<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>Data</span></div></figure>
<ul><li>The last digit's out end: cut it short and seal it with an adhesive heat-shrink end cap, unless a strip follows.</li>
<li>Check the colours of the string's cores before splicing: sellers don't agree on them.</li></ul>""", plaque)

    step("loose-bullets", "Fit the bullets into the loose digits", """
<ol>
<li><b>Each digit</b> lies face down. Push its bullets into the ribs inside the channel, <b>dome toward the open back</b>:
they light the wall, not the street. Their clips catch on the rib.</li>
<li><b>Leads</b> follow the channel's centre line between bullets, pressed in behind the ribs. Where the drawing shows a
splice, cut in a short jumper.</li>
<li><b>Down into the bar.</b> Each digit's first and last leads leave through the notch at its lowest point. The
jumpers between digits and the run start lie in the bar's channel.</li>
<li><b>Inserts.</b> An M3 heat-set insert in each stud boss: three per digit, two per bar piece.</li>
</ol>
<figure class="fig wide">""" + splice_svg() + "</figure>", only(lambda g: g["layout"] == "loose"))

    lit = [g for g in guides if g["street_style"] == "stencil" and g["layout"] != "loose"]
    step("lightbox", "Fit the street's light box", per(lit, lambda g: f'<figure class="fig">{street_svg(E, g)}<figcaption>'
         'Through a letter: the stencil in the face, the diffuser behind it, the strip on the backer.</figcaption></figure>') + """
<ol>
<li><b>Diffusers.</b> Glue each tile's white diffuser behind its stencil, inside the light box, with a thin bead of
clear silicone round its edge. Keep the silicone off the letters.</li>
<li><b>Backers.</b> Each tile's white backer sits on the wall side of its light box. The strip sticks to it, and it
throws the light forward.</li>
<li><b>Strip.</b> Clean the backers with alcohol and stick the strip along them, LEDs facing out, through the notches
in the seams between tiles. Its in end is at the right, where the jumper from the last digit arrives.</li>
<li>Seal the strip's far end with a silicone end cap.</li>
</ol>""", [g["config"] for g in lit])

    step("backlight", "Fit the backlight strip", """
<ol>
<li>The strip runs round the plaque's outside walls, under the face's 12 mm lip, <b>LEDs facing out</b> toward the wall.
It washes the wall, and you never see the strip itself.</li>
<li>Its in end comes through the small hole in the bottom wall, from the jumper after the last digit (or after the
street strip). Go round clockwise as you look at the front, and stop 40 mm short of where you started.</li>
<li>Stick it on cleaned walls, with a dab of silicone at the corners and every 150 mm where the adhesive won't hold.
Seal the far end with a silicone end cap.</li>
</ol>""", only(lambda g: g["backlight"]))

    step("digits", "Fit the digits", per([g for g in guides if g["layout"] != "loose"],
         lambda g: f'<figure class="fig">{section_svg(E, g)}<figcaption>Through a bullet: '
                   + ("the light goes straight out through the digit's 1 mm white face." if g["style"] == "face" else
                      "the dark cap blocks the front; the light bounces off the white inside and out of the gap onto the "
                      "plaque.") + "</figcaption></figure>") + """
<ul>
<li><b>Face-lit.</b> Lay the digit on the tile's face over its bullets: its outline follows the bullets' line. Turn the
tile over and drive three #4 × 1/2 in stainless screws through the face into the digit's bosses. Snug, not tight.</li>
<li><b>Halo-lit.</b> The digit stands on its three posts, with #4 × 3/4 in screws from behind. Then push the cap's pins
into the digit's face, with a dab of glue if they're loose.</li>
<li>Do this before the tiles are keyed together: the screws go in from the back.</li>
</ul>""", plaque)

    raised = [g for g in guides if g["street_style"] == "raised" and g["layout"] != "loose"]
    step("letters", "Fit the raised letters", per(raised, lambda g: f'<figure class="fig">{street_svg(E, g)}<figcaption>'
         "Through a letter: its pins in the face.</figcaption></figure>") + """
<ol>
<li>Dry-fit every letter and the rule's pieces. Their pins go into the holes through the tile's face, so they only go
one way.</li>
<li>A dab of exterior adhesive in each hole, then press the letter home. Wipe off what squeezes out.</li>
<li>The rule is cut where the tiles meet; each piece pins into its own tile.</li>
</ol>""", [g["config"] for g in raised])

    step("wire", "Wire the box", per(guides, lambda g: f'<figure class="fig wide">{wiring_svg(g)}</figure>') + """
<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>Data</span></div>
<ul>
<li><b>The supply</b> comes up through the floor gland, its + core through the inline fuse at the supply end, into the
first port of each WAGO.</li>
<li><b>J1</b> takes 12 V and GND from the WAGOs' second ports.</li>
<li><b>The run start</b> takes DATA from J2, and 12 V and GND from the WAGOs' third ports, out through its gland to
the first bullet.</li>
<li>Leave the fuse out for now. Leave a drip loop in the supply's lead outside the box.</li>
</ul>""")

    step("firmware", "Load the firmware", """
<p>The sign runs ESPHome on its XIAO ESP32-C6, like the spotlights. It joins your Thread network through a border
router (a Gloam spotlight set up as one, or an Apple TV, HomePod mini, Nest hub or Home Assistant's ZBT-2), so it needs
no Wi-Fi of its own. The files are in the repository's <code>firmware/</code> folder: <code>house-numbers.yaml</code>
is the sign, and <code>packages/numbers.yaml</code> is its bullets and strips.</p>
<ol>
<li>Copy the designer's ESPHome lines into <code>house-numbers.yaml</code>: <code>pixel_count</code>,
<code>channel_watts</code>, <code>max_watts</code>, and a partition for each digit and for any street or backlight
strip. For this style's sign as drawn:</li>
</ol>""" + per(guides, lambda g: f"<pre><code>{esc(yaml_for(g))}</code></pre>") + """
<ol start="2">
<li>Copy <code>secrets.example.yaml</code> to <code>secrets.yaml</code> and fill it in: the sign's API key and your
Thread network's dataset. <code>firmware/README.md</code> says where to find each.</li>
<li>Check it, then flash it over USB the first time:
<pre><code>cd firmware
esphome config house-numbers.yaml
esphome run house-numbers.yaml</code></pre>
Or add it to the ESPHome dashboard (Home Assistant's ESPHome Device Builder) and install it from there. After that it
updates over Thread.</li>
</ol>""")

    step("test", "Test it on the bench", """
<ol>
<li><b>Fuse in, lid off.</b> Plug the supply in. The board starts, joins Thread and shows up in Home Assistant as House
Numbers, with a light for each digit, and for the street and backlight if the sign has them.</li>
<li><b>Dim white.</b> Every bullet lights, in order from the first digit, then the strips. Dark from one pixel on: look
at that pixel's in end, or the splice before it. Dark from the first: the run start, R1, or the string's GND on the
WAGO.</li>
<li><b>Colours.</b> Set it red. If it shows green or blue, change <code>pixel_colors</code> in
<code>numbers.yaml</code> (GRB, BRG and so on). The strips must show red too: buy them in the bullets' colour order.</li>
<li><b>Each light</b> on and off on its own. If the wrong one lights, fix its partition's range.</li>
<li><b>Full white for ten minutes.</b> Feel the splices, the strips and the box: warm is fine, hot isn't. Then try the
Find-me flash effect.</li>
</ol>""")

    def mount_block(g):
        back = shot(f"preview_{g['config']}_back.png", f"{name(g)} from behind",
                    "From behind: each digit's open back, the bullets in their ribs, the studs and the bar."
                    if g["layout"] == "loose" else
                    "From behind: the bowtie keys at every seam, the bullets' tails and leads, and the jumpers through the ports.")
        if g["layout"] == "loose":
            return back + f"""
<ol>
<li><b>Mark the wall.</b> Tape a full-size print of the layout to the wall, level, and mark every stud through it:
{g['studs']} of them.</li>
<li><b>Drill</b> 5 mm holes, 32 mm deep, and blow them out.</li>
<li><b>Studs.</b> Cut {g['studs']} lengths of M3 rod, {g['stud_len']:.0f} mm each. Fill each hole with adhesive and push
a stud in 30 mm. Let it cure.</li>
<li><b>Spacers</b> over the studs, then the box (two #8 screws through its back), the bar's pieces, and the digits:
each one screws onto its studs by its inserts. The jumpers go into the bar's channel as you go.</li>
<li><b>Letters.</b> Drill 3.5 mm holes, 12 mm deep, for each letter's pins, with a dab of adhesive in each.</li>
<li><b>Supply</b> beside or below, plugged into a covered outdoor outlet (GFCI). Its lead goes into the box's floor
gland with a drip loop. Then the lid: six M3 × 10 screws in a cross pattern.</li>
</ol>"""
        if g["mount"] == "post":
            return back + f"""
<ol>
<li><b>The post.</b> A pressure-treated 4×4, set 600 mm deep in concrete or in a post anchor, plumb. Leave it long and
cut it level with the sign's top once the sign is up; the printed post cap keeps the rain off its end grain.</li>
<li><b>Keys.</b> Lay the box, tiles and end cap face down in a column and push the {g['n_keys']} bowtie keys into the
sockets across each seam. The post keeps them in.</li>
<li><b>Screws.</b> Hold the column on the post's face, its bottom about 420 mm off the ground. The box's two #8 screws
first, from inside, then the tiles' {g['n_ws']} #8 flat-head wood screws, snug.</li>
<li><b>Power.</b> Bury the supply's lead (direct-burial rated, or in conduit) from a covered outlet or a tee off the
landscape lights' 12 V run, and bring it up the back of the post into the floor gland with a drip loop.</li>
<li><b>Lid.</b> Six M3 × 10 screws in a cross pattern until the lid stops on its plug.</li>
</ol>"""
        return back + f"""
<ol>
<li><b>Keys.</b> Lay the box, tiles and end caps face down in order and push the {g['n_keys']} bowtie keys into the
sockets across each seam. The wall keeps them in.</li>
<li><b>Mark the wall.</b> Hold the sign up, level, and mark through the countersunk holes in the tiles' margins
({g['n_ws']} of them) and the box's two back holes. A second pair of hands helps: it's {g['size'][0]:.0f} mm long.</li>
<li><b>Anchors.</b> Drill for anchors to suit the wall. Brick or stucco: masonry anchors. Siding: screw a flat mounting
board to the wall first, so the plaque sits flat.</li>
<li><b>Screws.</b> The box's two #8 pan-heads first, from inside, with a dab of silicone under each head. Then the
tiles' #8 flat-heads, snug.</li>
<li><b>Supply.</b> Beside or below, plugged into a covered outdoor outlet (GFCI). Bring its lead up into the floor
gland with a drip loop. If the mains side needs more than a plug, get an electrician.</li>
<li><b>Lid.</b> The cord stays in its groove. Six M3 × 10 screws in a cross pattern until the lid stops on its plug.</li>
</ol>"""
    step("mount", "Put it up", per(guides, mount_block))

    step("ha", "Home Assistant", """
<p>Each digit is its own light, as are the street and backlight strips, and the whole sign is one more. Some ideas for
automations:</p>
<ul>
<li>On at sunset in warm white at about 40 %; off at sunrise, or down to 10 % after midnight.</li>
<li>The <b>Find-me flash</b> (red and white, half a second each) from a dashboard button, for a delivery or an
ambulance that can't find the house.</li>
<li>Holiday colours on the days you want them: the Holiday wipe, or a colour per digit, or the backlight in one colour
and the digits in white.</li>
<li>The doorbell at night: full white for a few minutes.</li>
</ul>
<p class="note">The firmware caps the total at 80 % of the supply's rating, so the supply never runs flat out.</p>""")
    return S


EXTRA_CSS = """
:root { --plq: #3a3e42; --plq-light: #d8d3c8; --dgt: #f1efe9; --strip: #3d8fd1; --s-wall: #b9b2a6; --s-face: #3a3e42;
  --s-halo: #d8d3c8; --s-digit: #f6f3ec; --s-bullet: #c9c9c2; --s-dome: #fff2c6; --s-lead: #26282a; --s-cap: #2a2724;
  --s-stud: #8c9196; --ray: #e0a020; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --plq: #2b2f33; --plq-light: #8f897e;
  --dgt: #e4e0d6; --s-wall: #6f6a62; --s-face: #4a4f55; --s-halo: #a9a398; --s-digit: #e7e3da; --s-bullet: #9da0a3;
  --s-dome: #f3e3a8; --s-lead: #0b0c0d; --s-cap: #141312; --s-stud: #b5b9bd; --ray: #f2c14a; } }
.styles { display: flex; flex-wrap: wrap; gap: 6px; margin: 12px 0 0; }
.styles button { font: 600 13px/1 var(--font); padding: 9px 13px; border-radius: 999px; border: 1px solid var(--rule);
  background: var(--surface); color: var(--fg); cursor: pointer; }
.styles button[aria-pressed="true"] { background: var(--accent); color: var(--bg); border-color: var(--accent); }
.sv { display: none; }
main { counter-reset: step; }
section.step { counter-increment: step; }
.step-head .n::before { content: "Step " counter(step); }
section.step.off, nav.toc li.off { display: none; }
figure.fig.wide svg.dia { min-width: 640px; }
td:first-child { white-space: nowrap; }
svg .plq { fill: var(--plq); stroke: var(--muted); stroke-width: 1; }
svg .plq.light { fill: var(--plq-light); }
svg .plq.dark { fill: #2a2724; }
svg .box { fill: var(--plq); stroke: var(--accent); stroke-width: 1.4; }
svg .cutline { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 3 2; }
svg .dgt { fill: none; stroke: var(--dgt); stroke-linecap: round; stroke-linejoin: round; }
svg .dgt.dark { stroke: #4a4540; }
svg .txt { fill: none; stroke: #4a4540; stroke-linecap: round; stroke-linejoin: round; }
svg .txt.lit { stroke: #f3e3a8; }
svg .lead { fill: none; stroke: var(--muted); stroke-width: 1.6; stroke-linejoin: round; }
svg .jmp { fill: none; stroke: var(--accent); stroke-width: 2.4; stroke-dasharray: 6 4; stroke-linejoin: round; }
svg .strip { fill: none; stroke: var(--strip); stroke-width: 5; opacity: .5; stroke-linejoin: round; }
svg .pxn { fill: #fbf8ef; stroke: #6b6f75; stroke-width: 1; }
svg .pxt { font: 600 9.5px var(--mono); fill: #1a1d21; }
svg .spx { fill: #cfe6fb; stroke: var(--strip); stroke-width: 1; }
svg .cut { font: 700 12px var(--mono); fill: var(--accent); paint-order: stroke; stroke: var(--surface); stroke-width: 3px; }
svg .s-wall { fill: var(--s-wall); }
svg .s-tile-face { fill: var(--s-face); }
svg .s-tile-halo { fill: var(--s-halo); }
svg .s-digit { fill: var(--s-digit); stroke: var(--muted); stroke-width: .6; }
svg .s-bullet { fill: var(--s-bullet); stroke: var(--muted); stroke-width: .6; }
svg .s-dome { fill: var(--s-dome); stroke: var(--muted); stroke-width: .6; }
svg .s-lead { fill: var(--s-lead); stroke: var(--muted); stroke-width: .4; }
svg .s-cap { fill: var(--s-cap); stroke: var(--muted); stroke-width: .8; }
svg .s-stud { fill: var(--s-stud); }
svg .s-strip { fill: var(--strip); }
svg .ray { fill: none; stroke: var(--ray); stroke-width: 2.2; stroke-dasharray: 5 3; }
svg .ray-head { fill: var(--ray); }
svg .frame { fill: none; stroke: var(--rule); stroke-width: 1; }
svg .anchor { fill: var(--fg); }
svg .leader { fill: none; stroke: var(--fg); stroke-width: .8; opacity: .7; }
"""

STYLE_JS = """
const STYLES = __STYLES__;
function pick(s) {
  if (!STYLES.includes(s)) s = STYLES[0];
  document.querySelectorAll('.sv').forEach((e) => { e.style.display = e.dataset.s === s ? 'block' : 'none'; });
  document.querySelectorAll('[data-only]').forEach((e) => e.classList.toggle('off', !e.dataset.only.split(' ').includes(s)));
  document.querySelectorAll('.styles button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.s === s)));
  localStorage.setItem('house-numbers-guide-style', s);
  sync();
}
document.querySelectorAll('.styles button').forEach((b) => b.addEventListener('click', () => {
  pick(b.dataset.s);
  history.replaceState(null, '', '#' + b.dataset.s);
}));
const h = decodeURIComponent(location.hash.slice(1));
pick(STYLES.includes(h) ? h : (localStorage.getItem('house-numbers-guide-style') || STYLES[0]));
"""


def page_js():
    """The eave guide's tick boxes, counting only the steps the chosen style shows; then the style switcher."""
    js = eave.JS.replace("eave-guide-v1", "house-numbers-guide-v1")
    old = "${done.size} of ${document.querySelectorAll('section.step').length} done"
    new = ("${[...document.querySelectorAll('section.step:not(.off)')].filter((s) => done.has(s.id)).length} of "
           "${document.querySelectorAll('section.step:not(.off)').length} done")
    assert old in js, "the eave guide's progress line changed"
    return js.replace(old, new)


def write(E, guides, path):
    S = steps(E, guides)
    L = E.LINKS
    every = {g["config"] for g in guides}

    def glance(g):
        items = [(f"{g['n_bul']}", "bullets: " + " + ".join(str(c) for c in g["per_digit"]))]
        if g["text_px"] or g["back_px"]:
            items.append((f"{g['text_px'] + g['back_px']}", "strip pixels"))
        items += [(f"{g['power']['watts']:.0f} W", f"at full white, on an {g['power']['supply']['model']}"),
                  (f"{g['size'][0]:.0f} × {g['size'][1]:.0f}", "mm, box and all"),
                  (f"{g['front']:.0f} mm", "off the " + ("post" if g["mount"] == "post" else "wall")),
                  (f"≈ {sum(g['grams'].values()) / 1000:.1f} kg", f"of ASA, on {len(g['plates'])} plates")]
        return "".join(f"<div><b>{esc(a)}</b><span>{esc(b)}</span></div>" for a, b in items)
    hero = per(guides, lambda g: shot(f"preview_{g['config']}_sign.png", name(g), esc(g["about"])) +
               f'<div class="glance">{glance(g)}</div>')
    only_attr = lambda st: "" if set(st) == every else f' data-only="{" ".join(st)}"'  # noqa: E731
    toc = "".join(f'<li{only_attr(st)}><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _, st in S)
    body = "".join(
        f'<section class="step" id="{sid}"{only_attr(st)}><div class="step-head"><div><div class="n"></div>'
        f'<h2>{esc(title)}</h2></div><label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for sid, title, content, st in S)
    buttons = "".join(f'<button type="button" data-s="{g["config"]}" aria-pressed="false">{esc(name(g))}</button>'
                      for g in guides)
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lit house numbers: build and install guide</title>
<style>{eave.CSS}{EXTRA_CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Gloam · open lighting · lit house numbers</div>
  <h1>Lit house numbers: build and install</h1>
  <p class="lede">Your house number, lit from inside so it reads from the street at night. 12 V WS2811 bullets sit
  along each digit's centre line under a printed digit, white and glowing or dark with a halo round it. A street name
  can go under a rule, lit through a stencil or in raised letters. A strip under the plaque's lip can wash the wall.
  The digits can stand in a column on a post, or loose on the wall. A box holds the Spotlight V2 board, and Home
  Assistant runs it through ESPHome over Thread, with a light for each digit.</p>
  <div class="links"><a href="{esc(L['designer'])}">Sign designer</a><a href="{esc(L['viewer'])}">3D model</a>
  <a href="{V2_BOARD}">V2 board build guide</a></div>
  <div class="styles" role="group" aria-label="Style">{buttons}</div>
</header>
{hero}
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/house-numbers/house_numbers.py --gallery</code> for 2468, with 6 in digits, in
six styles. Ticks are kept in this browser only.</footer>
</main>
</div>
</div>
<script>{page_js()}{STYLE_JS.replace("__STYLES__", json.dumps([g["config"] for g in guides]))}</script>
</body>
</html>
"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"  wrote {os.path.relpath(path, E.HERE)} ({os.path.getsize(path) / 1e3:.0f} kB)", file=sys.stderr)
