"""
Build guide for the under-cabinet light: one page, from the planner to the first evening.

The numbers come from cabinet_light.py (the cabinets, the clips, the box and cabinet_plan()) and bom.csv, and the
pictures are its out/preview_*.png renders, so render_previews() has to run first. cabinet_light.py calls write() at
the end of a full run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python cabinet_light.py   ->  ... out/cabinet_build_guide.html
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _dot, fig = eave.esc, eave._t, eave._w, eave._dot, eave.fig


# ----------------------------------------------------------------- diagrams
def _blk(x, y, w, h, title, sub="", sub2="", cls="blk"):
    inv = " inv" if cls == "pcb" else ""
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" class="{cls}"/>',
         _t(x + w / 2, y + h / 2 - (8 if sub else -4), title, "lab hd" + inv)]
    if sub:
        s.append(_t(x + w / 2, y + h / 2 + 10, sub, "lab xs" + (inv or " mut")))
    if sub2:
        s.append(_t(x + w / 2, y + h / 2 + 24, sub2, "lab xs" + (inv or " mut")))
    return "".join(s)


def wiring_svg(E, P):
    """The supply's jack, the two buses, the board, the two modules, the strip's three pads and the button."""
    W, H = 1000, 540
    T = 'stroke-width="2"'
    T3 = 'stroke-width="3"'
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The under-cabinet light\'s box wiring">']
    out.append(_blk(20, 30, 160, 80, P["supply"], "12 V plug-in", "in the cabinet"))
    out.append('<rect x="250" y="30" width="200" height="40" rx="8" class="blk"/>')
    out.append(_t(350, 55, "12 V bus (WAGO)", "lab sm"))
    out.append('<rect x="250" y="470" width="200" height="40" rx="8" class="blk"/>')
    out.append(_t(350, 495, "GND bus (WAGO)", "lab sm"))
    out += [_w([(180, 55), (250, 50)], "p", T3), _t(212, 44, "jack +", "lab xs"),
            _w([(180, 95), (210, 95), (210, 490), (250, 490)], "g", T3), _t(218, 450, "jack −", "lab xs", "start")]
    # the board
    out.append(_blk(40, 210, 150, 120, "V2 board", cls="pcb"))
    out.append(_t(60, 232, "power, logic", "lab xs inv", "start"))
    out += [_w([(300, 70), (300, 170), (115, 170), (115, 210)], "p", T), _t(122, 194, "J1 +", "lab xs mut", "start"),
            _w([(80, 330), (80, 470), (250, 485)], "g", T), _t(88, 410, "J1 −", "lab xs mut", "start")]
    out += [_t(184, 250, "J4 D3", "lab xs inv", "end"), _t(184, 272, "J4 D8", "lab xs inv", "end"),
            _t(184, 298, "J4 GND", "lab xs inv", "end"), _t(184, 322, "J4 D9", "lab xs inv", "end")]

    def module(x, y, name, pin_y):
        return "".join([
            _blk(x, y, 190, 100, name, "AOD4184 module", f"≤ {E.MODULE_A:g} A"),
            _t(x + 8, y + 18, "VIN+", "lab xs", "start"), _t(x + 8, y + 90, "VIN−", "lab xs", "start"),
            _t(x + 182, y + 90, "OUT−", "lab xs", "end"),
            _w([(400, 70), (400, y - 18), (x + 30, y - 18), (x + 30, y)], "p", T),
            _w([(x + 30, y + 100), (x + 30, y + 118), (440, 470)], "g", T),
            _w([(190, pin_y), (x - 40, pin_y), (x - 40, y + 50), (x, y + 50)], "d", T)])
    out.append(module(520, 140, "Q1, warm white", 242))
    out.append(module(520, 320, "Q2, cool white", 268))
    out += [_w([(190, 294), (470, 294), (470, 205), (520, 205)], "g", 'stroke-width="1.5" stroke-dasharray="4 3"'),
            _w([(470, 294), (470, 385), (520, 385)], "g", 'stroke-width="1.5" stroke-dasharray="4 3"'), _dot(470, 294)]
    # the strip
    out.append(_blk(800, 150, 170, 250, "CCT strip", f"{P['length'] * 1000:.0f} mm", f"{P['w']:.1f} W at full"))
    out += [_t(808, 176, "+", "lab sm", "start"), _t(808, 236, "warm", "lab xs", "start"), _t(808, 386, "cool", "lab xs", "start")]
    out += [_w([(350, 30), (350, 14), (780, 14), (780, 172), (800, 172)], "p", T3),
            _w([(710, 230), (800, 232)], "w", T3), _w([(710, 410), (760, 410), (760, 382), (800, 382)], "c", T3)]
    # the button
    out.append(_blk(800, 440, 170, 70, "Push button", "under the cabinet"))
    out += [_w([(190, 318), (230, 318), (230, 520), (780, 520), (780, 470), (800, 470)], "d", T),
            _w([(800, 495), (460, 495)], "g", 'stroke-width="1.5"'), _t(630, 512, "D9 and GND", "lab xs mut")]
    out.append("</svg>")
    return "".join(out)


# ----------------------------------------------------------------- the page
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
    n = E.printed_count()
    xs = E.clip_xs()
    S = []
    S.append(("plan", "Plan it", f"""
<p>Measure the run of the wall cabinets, the gap from the worktop to their underside, and the worktop's depth. Put
them in the <a href="{esc(L['planner'])}">worktop planner</a> with your strip. It gives the light across the worktop
and up the wall, whether you'll see the strip standing or on a stool, the supply, and the ESPHome settings.</p>
<p>The model: {E.RUN_L / 1000:.1f} m of cabinets {E.GAP:.0f} mm over a {E.TOP_D:.0f} mm worktop, and
{P['length'] * 1000:.0f} mm of {E.WPM:g} W/m CCT COB tilted {E.TILT:g}° back. That's {P['w']:.1f} W at full on a
{P['supply']}, about {P['e_front']:.0f} lux at the worktop's front edge, {P['e_mid']:.0f} in the middle and
{P['e_wall']:.0f} on the backsplash.</p>
<p class="note">The tilt trades the front of the worktop for the wall. Straight down lights the front best but a
stool at the worktop sees the strip; tilted back, more goes on the backsplash and the doors hide it.</p>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_clip.png", "A clip holding the channel", "A clip: its plate up against the cabinet's bottom, the screw in front, the channel tilted back in its cradle.")}
{fig(E, "preview_pod.png", "The button pod", "The button pod: a cup for a 12 mm push button, two ears for its screws.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>cabinet_light_pla_fit_check.3mf</code>: a clip, the button pod and the lid.
Snap a short piece of your channel up into the clip: it should go past the lips with a click and not rattle. Push your
button into the pod.</li>
<li><b>Then PETG:</b> <code>cabinet_light_petg_set.3mf</code>, two plates: the box and the lid, then {n['clip']}
clips and the pod.</li>
<li>No supports. The clips print on their sides so their lips flex along the layers; the box and the pod print
mounting face down.</li>
<li>Press in the heat-set inserts: four in the box's bosses, four in the board's standoffs.</li>
</ol>"""))

    S.append(("bar", "Make the bar", f"""
<ol>
<li>Cut the channel {E.CH_X[1] - E.CH_X[0]:.0f} mm long, {2 * E.CH_PAST:.0f} mm longer than the strip, and the strip
at its nearest cut mark to {P['length'] * 1000:.0f} mm.</li>
<li>Solder the 3-core lead to the strip's pads at the box's end: + to +, and note which core goes to the warm white
and which to the cool. Cover each joint with heat-shrink.</li>
<li>Wipe the channel's floor with alcohol and stick the strip along it, centred, {E.CH_PAST:.0f} mm in from each
end.</li>
<li>Drill one end cap for the lead, thread it through, fit both end caps, and slide the diffuser in.</li>
<li>Try it on the supply on the bench: + to +, then each white's core to −. Both whites should light along the whole
strip.</li>
</ol>"""))

    S.append(("clips", "Fit the clips", f"""
{fig(E, "preview_under.png", "Under the cabinets, doors off", "Under the cabinets with the doors off: the clips, the channel tilted back, the box and the button pod at the ends.")}
<ol>
<li>On the cabinets' underside, mark a line {abs(E.SCREW_Y + E.CAB_D):.0f} mm back from the carcass's front edge
(not the doors'): the clips' screws go on it.</li>
<li>Mark the clips along it: {", ".join(f"{x:.0f}" for x in xs)} mm from the run's left end. Keep each clear of the
sides between two cabinets: the screw has to go into a cabinet's bottom, not a join.</li>
<li>Drill a 2 mm pilot 10 mm deep at each mark, hold the clip's plate flat with its cradle toward the wall, and drive
a 3.5 × 12 mm screw through it.</li>
<li>Push the bar up into the clips, lens down, starting at the lead's end. Each clip's lips click over the channel's
edges.</li>
</ol>
<p class="note">The clips hold the channel {E.TILT:g}° back. For another angle, rerun the model with
<code>--tilt</code>: the clip's cradle turns with it.</p>"""))

    S.append(("box", "Build the box", f"""
<div class="fig wide">{wiring_svg(E, P)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>signal</span>
<span><i class="sw" style="background:var(--nw)"></i>warm −</span><span><i class="sw" style="background:var(--nc)"></i>cool −</span></div></div>
{fig(E, "preview_box.png", "Inside the box", "Inside: the board on its standoffs, the two modules and the WAGO, the jack and grommets in the end.")}
<ol>
<li><b>The board.</b> Build the V2 board with its power and logic only, as the grow shelf's: J1, F1, the bridge, U1,
D6 and the XIAO. Screw it to its standoffs.</li>
<li><b>The jack and grommets.</b> The panel jack in the end's top hole, the grommets in the other two.</li>
<li><b>The buses.</b> A WAGO for 12 V and one for GND: the jack, the board's J1, and each module's VIN+ and VIN−.</li>
<li><b>The modules.</b> On foam tape on the floor: the warm white's on D3, the cool's on D8. J4's GND to both modules'
GND pins.</li>
<li><b>The strip.</b> Its lead in through the middle grommet: + to the 12 V bus, the warm core to Q1's OUT−, the cool
to Q2's OUT−.</li>
<li><b>The button.</b> Its lead through the bottom grommet: one core to J4's D9, the other to GND.</li>
</ol>
<p class="note">The strip's current goes through the modules, never through the board: its F1 holds only 0.75 A.</p>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>cabinet-light.yaml</code> with
<code>packages/cabinet.yaml</code>. Put the planner's substitutions into <code>cabinet-light.yaml</code>, add a
<code>cabinet_light_api_key</code> to <code>secrets.yaml</code>, and flash it over USB before the lid goes on:
<code>esphome run cabinet-light.yaml</code>.</p>
<p>In Home Assistant it shows <b>Light</b>: brightness and colour temperature from {E.WARM_K:.0f} K to
{E.COOL_K:.0f} K. The button: press for on and off, hold to dim (it turns round each hold), press twice for the next
colour.</p>"""))

    S.append(("mount", "Mount the box and the button", f"""
<ol>
<li>Hold the box under the end cabinet, the jack's end toward the supply's hole, and screw it up through the floor
with two 3.5 × 16 mm screws.</li>
<li>Drill a 12 mm hole through the cabinet's bottom above the jack, {abs(E.CORD_HOLE[1]):.0f} mm from the wall, and
feed the supply's plug down through it. Lay the supply in the cabinet and plug it in.</li>
<li>Screw the button pod up under the cabinet near the other end, where a hand finds it, with its lead's slot toward
the wall.</li>
<li>Run the strip's and the button's leads along the underside in adhesive clips, every 300 mm or so.</li>
<li>Screw the lid on, four M3 × 8.</li>
</ol>"""))

    S.append(("check", "Check it", f"""
<ol>
<li>Turn it on from the button, then from Home Assistant. Slide the colour from warm to cool: the brightness should
stay the same.</li>
<li>With a light meter app at the worktop's middle at full: the planner's figure is {P['e_mid']:.0f} lux. A phone
reads low or high by a third; it's the spread across the worktop that matters.</li>
<li>Stand at the worktop and look up: the doors' lip should hide the strip. Sit on a stool there and look again.</li>
<li>After an hour at full, touch the channel: warm is fine.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.cabinet_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (f"{P['e_mid']:.0f} lux", "mid-worktop at full"),
        (f"{E.WARM_K:.0f}–{E.COOL_K:.0f} K", "one tunable white"),
        (f"{P['total_w']:.1f} W", f"at full, a {P['supply']}"),
        ("Hidden", "behind the doors' lip"),
        ("One screw", "a clip"),
        ("A button", "for when the phone's elsewhere"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "cabinet-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Under-cabinet light: build guide</title>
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
  <div class="eyebrow">Open lighting · under-cabinet light</div>
  <h1>Under-cabinet light: build guide</h1>
  <p class="lede">Tunable white light on a kitchen worktop. A 12 V CCT strip in aluminium channel on printed clips under
  the wall cabinets, tilted back so the doors hide it; a small box with the V2 board and two MOSFET modules; a push
  button for on, off, dimming and colour. Home Assistant sees one light through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Worktop planner</a></div>
</header>
{fig(E, "preview_kitchen.png", "The kitchen with the light under the wall cabinets", "The wall cabinets, the strip under them, the worktop lit.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/cabinet-light/cabinet_light.py</code> ({E.RUN_L:.0f} mm of cabinets,
{E.GAP:.0f} mm up). Ticks are kept in this browser only.</footer>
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
