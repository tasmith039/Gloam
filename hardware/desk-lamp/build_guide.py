"""
Build guide for the desk lamp: one page, from the planner to the first evening at the desk.

The numbers come from desk_lamp.py (the arm, the pose, desk_plan()) and bom.csv, and the pictures are its
out/preview_*.png renders, so render_previews() has to run first. desk_lamp.py calls write() at the end of a full run;
this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python desk_lamp.py   ->  ... out/desk_build_guide.html
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _dot, fig = eave.esc, eave._t, eave._w, eave._dot, eave.fig


def _blk(x, y, w, h, title, sub="", cls="blk"):
    inv = " inv" if cls == "pcb" else ""
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" class="{cls}"/>',
         _t(x + w / 2, y + h / 2 - (6 if sub else -4), title, "lab hd" + inv)]
    if sub:
        s.append(_t(x + w / 2, y + h / 2 + 12, sub, "lab xs" + (inv or " mut")))
    return "".join(s)


def wiring_svg(E, P):
    """The jack, the buck, the XIAO, the two MOSFETs, the encoder and the strip's three cores."""
    W, H = 1000, 470
    T = 'stroke-width="2"'
    T3 = 'stroke-width="3"'
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The desk lamp\'s base wiring">']
    out.append(_blk(20, 30, 150, 70, "DC jack", f"24 V, a {P['supply']}"))
    out.append(_blk(250, 30, 150, 70, "MP1584", "set to 5.0 V first"))
    out.append(_blk(250, 170, 170, 150, "XIAO ESP32-C6", "on the stripboard", cls="pcb"))
    out += [_t(414, 205, "D8", "lab xs inv", "end"), _t(414, 235, "D9", "lab xs inv", "end"),
            _t(256, 205, "D0", "lab xs inv", "start"), _t(256, 235, "D1", "lab xs inv", "start"),
            _t(256, 265, "D2", "lab xs inv", "start"), _t(256, 295, "5V · GND", "lab xs inv", "start")]
    out.append(_blk(530, 160, 150, 60, "Q1 IRLB8721", "warm white"))
    out.append(_blk(530, 260, 150, 60, "Q2 IRLB8721", "cool white"))
    out.append(_blk(800, 120, 170, 240, "The head", f"{P['w']:.1f} W at full"))
    out += [_t(808, 146, "+", "lab sm", "start"), _t(808, 196, "warm", "lab xs", "start"), _t(808, 296, "cool", "lab xs", "start")]
    out.append(_blk(40, 190, 140, 110, "Encoder", "EC11, push"))
    out.append('<rect x="250" y="400" width="420" height="36" rx="8" class="blk"/>' + _t(460, 423, "GND (the stripboard's ground strip)", "lab sm"))
    # 24 V
    out += [_w([(170, 55), (250, 55)], "p", T3), _w([(210, 55), (210, 12), (780, 12), (780, 142), (800, 142)], "p", T3),
            _t(500, 8, "24 V to the strip's +", "lab xs mut")]
    out += [_w([(325, 100), (325, 170)], "p", T), _t(332, 140, "5 V", "lab xs", "start")]
    out += [_w([(95, 100), (95, 380), (300, 380), (300, 400)], "g", T3), _t(102, 360, "jack −", "lab xs", "start")]
    # gates and drains
    out += [_w([(420, 200), (530, 190)], "d", T), _t(475, 188, "100 Ω", "lab xs mut"),
            _w([(420, 230), (480, 230), (480, 290), (530, 290)], "d", T)]
    out += [_w([(680, 190), (800, 192)], "w", T3), _w([(680, 290), (800, 292)], "c", T3)]
    out += [_w([(605, 220), (605, 400)], "g", T), _w([(605, 320), (605, 330)], "g", T), _t(612, 360, "sources", "lab xs mut", "start")]
    out += [_w([(380, 320), (380, 400)], "g", T)]
    # the encoder
    out += [_w([(180, 215), (250, 205)], "d", T), _w([(180, 240), (250, 235)], "d", T), _w([(180, 265), (250, 265)], "d", T),
            _w([(110, 300), (110, 380)], "g", T), _t(118, 330, "C, sw", "lab xs mut", "start")]
    out.append("</svg>")
    return "".join(out)


def bom_tables(E):
    rows = E.bom_rows()
    out = []
    for per, title in E.BOM_SECTIONS:
        sub = [r for r in rows if r["per"] == per]
        out.append(f"<h3>{title}</h3><div class=\"scroll\"><table><thead><tr><th>Item</th><th class=n>Qty</th>"
                   "<th>What to get</th><th class=n>≈ each</th><th>Notes</th></tr></thead><tbody>")
        for r in sub:
            usd = f"${r['approx_usd']}" if r["approx_usd"] else ""
            out.append(f"<tr><td>{esc(r['item'])}</td><td class=n>{esc(r['qty'])}</td><td>{esc(r['spec'])}"
                       f"<div class=mut>{esc(r['where'])}</div></td><td class=n>{usd}</td><td>{esc(r['notes'])}</td></tr>")
        out.append("</tbody></table></div>")
    return "".join(out)


def steps(E, P):
    L = E.LINKS
    S = []
    S.append(("plan", "Plan it", f"""
<p>Measure where you want the head: how far out from where the base will stand, and how high over the desk. Put them
in the <a href="{esc(L['planner'])}">desk planner</a> with your arms' length and your strip. It gives the light over the
desk, what each joint carries against what it holds, whether it tips, how warm the head runs, the supply and the
ESPHome settings.</p>
<p>The model: two {E.ARM_L:.0f} mm arms, the head {E.REACH:.0f} mm out and {E.HEIGHT:.0f} mm up. That's about
{P['under']:.0f} lux under the head at full and {P['lo']:.0f} at the least over an A3 sheet; the worst joint carries
{max(P['t_shoulder'], P['t_elbow'], P['t_head']):.2f} N·m and holds {P['hold']:.2f}; the lamp's weight is
{P['tip'] * 100:.0f} % of the way to the base's edge.</p>"""))

    S.append(("fit", "Print the fit check", f"""
{fig(E, "preview_joint.png", "An elbow joint", "An elbow: the fork on the lower tube, the tongue on the upper, a fibre washer each side, the knob on the bolt.")}
<ol>
<li><b>PLA:</b> <code>desk_lamp_pla_fit_check.3mf</code>, a tongue lug, a fork lug and a knob.</li>
<li>Push a short piece of your tube into each socket: snug, not forced. Press an M5 insert into the fork's far cheek
(the side without the knob), and an M5 × 25 bolt's head into the knob.</li>
<li>Put the tongue between the cheeks with a fibre washer each side, and the bolt through into the insert. Tighten the
knob firmly by hand, hang about {E.MASS['head'] + 80:.0f} g on a {E.ARM_L:.0f} mm piece of tube from the tongue, and
see that it holds level.</li>
</ol>
<p class="note">If it slips, the washers are too smooth: fibre or leather, not nylon. If it's stiff and jerky, a
little less on the knob.</p>"""))

    S.append(("print", "Print the set", f"""
<ol>
<li><b>PETG:</b> <code>desk_lamp_petg_set.3mf</code>, two plates: the base and its floor, then the head, the yoke,
two tongue lugs, two fork lugs and three knobs.</li>
<li>No supports. The base prints upside down, the head on its window, the lugs on their sides.</li>
<li>Press in the inserts: four M3 in the base's floor bosses and four on its top for the yoke, four M3 in the head's
corners, and an M5 in the yoke's and each fork lug's far cheek.</li>
</ol>"""))

    S.append(("arm", "Make the arm", f"""
<ol>
<li>Cut two tubes {E.tube_len():.0f} mm long and deburr them.</li>
<li>Epoxy a tongue lug onto one end of each tube and a fork lug onto the other, the tongue and the cheeks in line
(lay them on a flat table while it sets). The lower tube's fork and the upper tube's fork both point the same way as
the tongue.</li>
<li>Once it's set, drill 3.2 mm through each socket's cross hole and the tube, and put an M3 × 16 through with a
nut.</li>
</ol>"""))

    S.append(("head", "Build the head", f"""
{fig(E, "preview_head.png", "The head from below", "The head: the shell, the diffuser on its lips, the bar with the two rows over it.")}
<ol>
<li>Drill the bar: four 3.4 mm holes, countersunk, 8 mm from the ends and 5 mm from the sides.</li>
<li>Wipe the bar's underside with alcohol and stick the two rows along it, {E.ROW_PITCH:g} mm apart, centred.</li>
<li>Link them at one end with short wires, + to +, warm to warm, cool to cool. Solder the 3-core lead to the other
row at the stem's end and note which core is which.</li>
<li>Drop the diffuser into the shell onto its lips, thread the lead out through the hole by the stem, lay the bar on
its ledges, strips down, and screw it in with four M3 × 8.</li>
</ol>"""))

    S.append(("base", "Build the base", f"""
<div class="fig wide">{wiring_svg(E, P)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>24 V and 5 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>signal</span>
<span><i class="sw" style="background:var(--nw)"></i>warm −</span><span><i class="sw" style="background:var(--nc)"></i>cool −</span></div></div>
{fig(E, "preview_base.png", "Inside the base", "Inside the base, cut away: the shot in its ring, the stripboard and the XIAO, the buck, the encoder under the top.")}
<ol>
<li><b>The shot.</b> With the base upside down, pour the shot into the ring round the bay to 4 mm below the floor's
rim, then flood it with thin epoxy and let it set level.</li>
<li><b>The stripboard.</b> The XIAO's sockets, the two IRLB8721s, a 100 Ω from D8 and D9 to each gate and a 10 kΩ from
each gate to ground. Their sources to ground.</li>
<li><b>The buck.</b> Set it to 5.0 V on the bench first, then its input from the jack and its output to the XIAO's
5V pin.</li>
<li><b>The encoder</b> through the top with its nut, the knob on it. A and B to D0 and D1, the switch to D2, the common
pins to ground.</li>
<li><b>The jack</b> in the back: + to the buck and to the strip's + core, − to ground.</li>
<li><b>The head's lead</b> in through the hole in front of the yoke: warm to Q1's drain, cool to Q2's.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>desk-lamp.yaml</code> with
<code>packages/desk.yaml</code>. Put the planner's substitutions into <code>desk-lamp.yaml</code>, add a
<code>desk_lamp_api_key</code> to <code>secrets.yaml</code>, and flash it over USB before the floor goes on:
<code>esphome run desk-lamp.yaml</code>.</p>
<p>The knob: turn to dim, push for on and off, push and turn for the colour. In Home Assistant it's one <b>Light</b>
with brightness and colour temperature from {E.WARM_K:.0f} K to {E.COOL_K:.0f} K.</p>"""))

    S.append(("assemble", "Put it together", f"""
{fig(E, "preview_side.png", "The lamp from the side", "From the side: the shoulder on the base, the elbow, the head over the desk.")}
<ol>
<li>Screw the floor on with four M3 × 8 and stick the felt pads under it.</li>
<li>Screw the yoke onto the base's top with four M3 × 10.</li>
<li>The lower tube's tongue into the yoke, a washer each side, the bolt through from the knob. Then the upper tube's
tongue into the lower tube's fork, and the head's tongue into the upper tube's fork, the same way.</li>
<li>Run the lead along the tubes' undersides in clips, with a loop of slack at each joint so it doesn't pull as the
arm moves.</li>
<li>Set the arm to the pose and tighten each knob until it holds.</li>
</ol>"""))

    S.append(("check", "Check it", f"""
<ol>
<li>Push the knob: it should come on at {E.BRIGHT * 100:.0f} % and {E.CCT:.0f} K. Turn it each way, then push and turn.</li>
<li>Reach the head out as far as you'll use it and let go: the arm should stay, and the base stay flat.</li>
<li>After an hour at full, touch the bar's top: warm, not hot. The planner's figure is {P['rise']:.0f} °C over the
room.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.desk_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (f"{P['under']:.0f} lux", "under the head at full"),
        (f"{E.WARM_K:.0f}–{E.COOL_K:.0f} K", "CRI 90+, one tunable white"),
        (f"{P['w']:.1f} W", f"a {P['supply']}"),
        ("Three joints", f"each holds {P['margin']:.1f}× its load"),
        (f"{P['mass'] / 1000:.1f} kg", "most of it shot in the base"),
        ("A knob", "turn, push, push and turn"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "desk-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Desk lamp: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #8a6a2e; --nw: #e0a84a; --nc: #6aa7ff; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #e0b56a; }} }}
:root[data-theme="dark"] {{ --accent: #e0b56a; }}
.ww {{ stroke: var(--nw); }} .wc {{ stroke: var(--nc); }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · desk lamp</div>
  <h1>Desk lamp: build guide</h1>
  <p class="lede">A tunable-white task lamp: a bar head of 24 V CCT strip on two aluminium tubes, printed friction
  joints, and a weighted base with a XIAO and a knob. Home Assistant sees one light through ESPHome over Thread; the
  knob works without it.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Desk planner</a></div>
</header>
{fig(E, "preview_desk.png", "The lamp on a desk", "The lamp on a desk, its head over an open notebook.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/desk-lamp/desk_lamp.py</code> ({E.ARM_L:.0f} mm arms). Ticks are kept in this
browser only.</footer>
</main>
</div>
</div>
<script>{js}</script>
</body>
</html>
"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"  wrote {os.path.relpath(path, E.HERE)} ({os.path.getsize(path) / 1e6:.2f} MB)", file=sys.stderr)
