"""
Build guide for the hall light: one page, from the planner to the first walk down the hall at night.

The numbers come from hall_light.py (the hall, hall_plan(), the cables) and bom.csv, and the pictures are its
out/preview_*.png renders and the step board's own renders in ../step-light/board/out, so render_previews() and the
board's build have to run first. hall_light.py calls write() at the end of a full run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python hall_light.py   ->  ... out/hall_build_guide.html
"""
import base64
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _dot, fig = eave.esc, eave._t, eave._w, eave._dot, eave.fig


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
    """The plug-in supply, the fuse, the V2 board, the chain from the box's end, and the two radars on J4."""
    W, H = 1000, 520
    T = 'stroke-width="2"'
    T3 = 'stroke-width="3"'
    n = E.LIGHTS
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The hall light\'s wiring">']
    out.append(_blk(20, 30, 150, 70, "12 V 1 A", "plug-in supply", "through a gland"))
    out += ['<rect x="210" y="45" width="56" height="24" rx="5" class="blk"/>', _t(238, 62, "1 A", "lab xs"),
            _w([(170, 57), (210, 57)], "p", T3), _w([(266, 57), (300, 57), (300, 120)], "p", T3),
            _w([(170, 85), (190, 85), (190, 150), (230, 150)], "g", T3)]
    out.append(_blk(230, 120, 200, 170, "V2 board", "fitted for bullets", "JP1 on 1-2", cls="pcb"))
    out += [_t(300, 140, "J1", "lab xs inv"), _t(426, 165, "J2 LED+", "lab xs inv", "end"),
            _t(426, 195, "J2 DATA", "lab xs inv", "end"), _t(426, 225, "J2 GND", "lab xs inv", "end"),
            _t(236, 255, "J4 V5 · GND", "lab xs inv", "start"), _t(236, 280, "J4 D8 · D9", "lab xs inv", "start")]
    x0, y0 = 520, 40
    shown = min(n, 4)
    for k in range(shown):
        y = y0 + k * 110
        light = n - k
        label = f"Light {light}" + (" (by the box)" if k == 0 else " (the far end)" if light == 1 else "")
        out.append(_blk(x0, y, 200, 80, label, "step board", "IN on the left, OUT on the right"))
        if k == 0:
            out += [_w([(430, 160), (470, 160), (470, y + 20), (x0, y + 20)], "p", T),
                    _w([(430, 190), (480, 190), (480, y + 40), (x0, y + 40)], "d", T),
                    _w([(430, 220), (490, 220), (490, y + 60), (x0, y + 60)], "g", T),
                    _t(x0 + 100, y - 8, f"feed {E.feed_m():.1f} m", "lab xs mut")]
        else:
            py = y - 110
            out += [_w([(x0 + 200, py + 20), (x0 + 240, py + 20), (x0 + 240, y - 10), (x0 - 20, y - 10), (x0 - 20, y + 20), (x0, y + 20)], "p", T),
                    _w([(x0 + 200, py + 40), (x0 + 250, py + 40), (x0 + 250, y - 16), (x0 - 28, y - 16), (x0 - 28, y + 40), (x0, y + 40)], "d", T),
                    _w([(x0 + 200, py + 60), (x0 + 260, py + 60), (x0 + 260, y - 22), (x0 - 36, y - 22), (x0 - 36, y + 60), (x0, y + 60)], "g", T)]
    if n > shown:
        out.append(_t(x0 + 100, y0 + shown * 110 + 4, f"… {n - shown} more, the same way, to light 1", "lab xs mut"))
    out.append(_t(x0 + 290, y0 + 90, f"jumpers {E.jumper_m():.1f} m", "lab xs mut", "start"))
    out.append(_blk(40, 360, 170, 70, "Far-end radar", "LD2410C", "OUT to D8"))
    out.append(_blk(250, 360, 170, 70, "Near-end radar", "LD2410C", "OUT to D9"))
    out += [_w([(125, 360), (125, 330), (300, 330), (300, 290)], "d", T),
            _w([(335, 360), (335, 300), (320, 300), (320, 290)], "d", T),
            _w([(60, 430), (60, 460), (390, 460), (390, 430)], "g", 'stroke-width="1.5" stroke-dasharray="4 3"'),
            _t(225, 478, "each also on J4's V5 (5 V) and GND", "lab xs mut")]
    out.append("</svg>")
    return "".join(out)


def board_png(name, alt, cap):
    path = os.path.join(HERE, "..", "step-light", "board", "out", name)
    data = base64.b64encode(open(path, "rb").read()).decode()
    return (f'<figure class="fig"><img src="data:image/png;base64,{data}" alt="{esc(alt)}" loading="lazy">'
            f"<figcaption>{esc(cap)}</figcaption></figure>")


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
    n = E.LIGHTS
    S = []
    S.append(("plan", "Plan it", f"""
<p>Measure the hall, find the studs in the wall you'll use (a stud finder, or a magnet on the plasterboard's screws),
and pick a socket at one end for the box. Put the hall in the <a href="{esc(L['planner'])}">hall planner</a>. It gives
the light on the floor, the volts that reach each light, the power, the cables to cut and the ESPHome settings.</p>
<p>The model's hall: {E.HALL_L / 1000:.1f} m long and {E.HALL_W / 1000:.1f} m wide, {n} lights {E.SPACING / 1000:g} m
apart, {E.LIGHT_Z:.0f} mm up. At {E.WALK * 100:.0f} % that's {P['lux_min']:.1f} to {P['lux_max']:.1f} lux on the floor
down the middle: a night path, enough to see by without waking your eyes. With 3-core {E.step.CABLE_AWG} AWG the last
light gets {P['v_last']:.2f} V, leaving {P['head_min']:.2f} V across its WS2811 (it needs {E.step.OUT_MIN_V} V).</p>
<p class="note">Each light wants to be at least 80 mm from a stud's middle, so the flexible bit can get round it. The
chain starts at the light nearest the box; light 1 is at the far end.</p>"""))

    S.append(("boards", "Get the step boards", f"""
<div class="two">{board_png("pcb-top.png", "The step board's front", "The front: ten 2835s, warm white above and below, amber in the middle; the wire pads across the top.")}
{board_png("pcb-bottom.png", "The step board's back", "The back (drawn from the front, so its text reads mirrored): the WS2811, the diode and the resistors.")}</div>
<p>The hall light uses the step light's board. Order {n} and a spare from <code>step-light/board/out</code>, or solder
them: the step light's guide says how. Test each one on the bench before it goes in the wall.</p>
<p class="note">Rev A is laid out and passes its design-rule check; it hasn't been made yet.</p>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_section.png", "One light in the plasterboard, cut in half", "In the plasterboard, cut in half: the lens against the flange, the board on the carrier behind it, the cap closing the tube.")}
{fig(E, "preview_pod.png", "A radar pod, cut away", "A radar pod, cut away: the LD2410C on its ledges behind the 1.6 mm front, a screw through each ear.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>hall_light_pla_fit_check.3mf</code>, one light, a radar pod and the gauge. Cut a
{E.HOLE_D:g} mm hole in an offcut of plasterboard and try the face in it. The LD2410C should drop onto the pod's four
ledges.</li>
<li><b>Then PETG:</b> <code>hall_light_petg_set.3mf</code>, four plates: the box, the lid, {n} faces and visors,
then {n} carriers and back caps and the two pods.</li>
<li>No supports. Keep the PLA gauge: it's a tool.</li>
<li>Press the heat-set inserts into the box: eight round the rim, four in the board's standoffs.</li>
</ol>"""))

    S.append(("drill", "Cut the holes", f"""
{fig(E, "preview_gauge.png", "The drilling gauge", "The gauge: its ledge stands on the skirting; the middle hole is the hole saw's pilot, the small ones the screws.")}
<ol>
<li>Mark each light's centre on the skirting's top with a pencil, {E.SPACING / 1000:g} m apart.</li>
<li>Stand the gauge on the skirting, its notch on the mark, its back on the wall. Drill the 3 mm middle pilot and the
two screws' holes through it.</li>
<li>Cut each light's hole with a {E.HOLE_D:g} mm (1-3/8 in) hole saw, its drill in the pilot. Open the two screws'
holes to 5 mm for the plugs, unless there's a stud behind one.</li>
<li>Drill a 10 mm hole at each radar's place, {E.POD_Z:.0f} mm up and about {E.POD_IN:.0f} mm in from each end, and a
24 mm hole under where the box will go.</li>
</ol>
<p class="note">The gauge puts each hole's centre {E.LIGHT_Z - E.SKIRT_H:.0f} mm above the skirting's top. For a
different skirting, run the model with <code>--skirting</code>.</p>"""))

    S.append(("cables", "Run the cables in the wall", f"""
{fig(E, "preview_wall.png", "Inside the wall", "Inside the wall, its back skin left off: the cables through the studs from light to light, the radars' leads dropping down the cavity to the box.")}
<ol>
<li>Cut the 3-core cable: a {E.feed_m():.1f} m feed, {n - 1} jumpers of {E.jumper_m():.1f} m, and the radar leads
({E.cut_m(E.sensor_path('far')):.1f} m from the far end, {E.cut_m(E.sensor_path('near')):.1f} m from the near).</li>
<li>For each gap between lights: put a long flexible installer's bit in through one light's hole, bend it along the
wall, and bore through each stud between the two, about {E.LIGHT_Z - E.RUN_Z:.0f} mm under the lights' centres. Hook
the jumper to the bit's tip and pull it back through as the bit comes out.</li>
<li>The feed: from the hole under the box to the nearest light, the same way.</li>
<li>Each radar's lead: drop it down the cavity from its 10 mm hole, fish it out through the nearest light's hole or
the box's, and along with the chain.</li>
<li>Leave 150 mm out of each hole.</li>
</ol>
<p class="note">Cable in a wall that carries mains has to keep to your country's wiring rules. This is 12 V, but keep
it apart from mains cables, and don't run it through a mains back box.</p>"""))

    S.append(("assemble", "Make each light", f"""
<ol>
<li><b>The lens.</b> A thin bead of silicone round the flange's back, inside the bore, and press the lens in.</li>
<li><b>The cables.</b> Feed both cables through the back cap's holes (IN through the left as you look at the cap's
back, OUT through the right). Strip 5 mm, tin, and solder each core to its pad on the board: IN + D − on the left, OUT
− D + on the right. Light 1, at the far end, has no OUT.</li>
<li><b>The carrier.</b> Screw the board to the carrier with the two M2 × 6 screws and slide it into the bore, its key
in the slot at the top.</li>
<li><b>Close it.</b> Push the back cap into the tube's end. Indoors the O-ring can stay off.</li>
</ol>"""))

    S.append(("fit", "Fit the lights", f"""
{fig(E, "preview_light.png", "Lights above the skirting", "Above the skirting: each flange on the wall, the visor over its top half.")}
<ol>
<li>Push the plugs into the screws' holes.</li>
<li>Push each light into its hole, easing the cables back into the wall as it goes.</li>
<li>Lay the visor over the flange's top half, its hood out, and drive the two #4 × 3/4 in screws through both into the
plugs.</li>
</ol>"""))

    S.append(("box", "Wire the box and the radars", f"""
<div class="fig wide">{wiring_svg(E, P)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V and 5 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>data and sensors</span></div></div>
<ol>
<li><b>The board.</b> Build the V2 board fitted for bullets (its README's "What to fit"): JP1 on 1-2, so J2 gives the
chain 12 V. Screw it to its standoffs.</li>
<li><b>The glands.</b> 12 V in through the second entry, the chain through the third, the far radar's lead through the
fourth and the near radar's through the fifth. Plugs in the rest and in the vent's hole.</li>
<li><b>12 V.</b> Cut the plug-in supply's plug off, split its lead, and bring it in to the WAGO buses (+ is usually
the core with the white stripe: check with a meter), then through the 1 A fuse to the board's J1.</li>
<li><b>The chain.</b> The feed to J2: + to LED+, D to DATA, − to GND.</li>
<li><b>The radars.</b> Each lead's three cores to J4: one to V5, one to GND, one to D8 (the far end) or D9 (the near
end). At the pod, solder them to the LD2410C's VCC, GND and OUT pins, cover the joints in heat-shrink, sit the radar
on the pod's ledges with its antenna side to the front and a dab of hot-melt at each end.</li>
<li><b>Set the radars' range.</b> With power on, open HLK's app on a phone, find each LD2410C over Bluetooth, and set
its farthest gate for moving and still targets to 1 (1.5 m). Then the pods go on the wall, a screw through each ear
into plugs.</li>
<li><b>Mount the box</b> on the wall over the 24 mm hole, glands down, its ears into a stud or plasterboard fixings.
The lid on with its eight screws; no cord is needed indoors.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is the step light's: <code>hall-light.yaml</code> in the repository's <code>firmware/</code> folder,
with <code>packages/stairs.yaml</code>. Put the planner's substitutions and your latitude and longitude into
<code>hall-light.yaml</code>, add a <code>hall_light_api_key</code> to <code>secrets.yaml</code>, and flash it over USB
before the lid goes on: <code>esphome run hall-light.yaml</code>.</p>
<p>In Home Assistant it shows:</p>
<ul>
<li><b>Hall lights:</b> the lights as one, running the <b>Stairs</b> effect (the step light's name for the sweep). Pick
another effect, or turn it off, and the sweep stops until Stairs is picked again.</li>
<li><b>Hall, far end</b> and <b>Hall, near end:</b> the two radars, as occupancy.</li>
<li><b>Walking brightness</b>, <b>Night glow</b>, <b>Step delay</b> and <b>Stay on</b>, and the switches <b>Only
after dark</b> and <b>Glow after dark</b>.</li>
</ul>"""))

    S.append(("check", "Walk it", f"""
<ol>
<li>After dark, every light should glow a faint amber. Walk in at the far end: the lights should come on one after
another ahead of you, and go out from the far end {E.STAY_S:.0f} s after the near radar last saw you.</li>
<li>Stand still at either end: the lights should stay on.</li>
<li>Have someone walk about in the next room: if a radar sees them through the wall, shorten its range in the app.</li>
<li>With every light full on (white, full brightness, from Home Assistant), read the volts across light 1's IN + and −
pads. The planner's figure is {P['v_last']:.2f} V.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>. "Each" rows are a light or a
board: multiply by the lights.</p>"""))
    return S


def write(E, path):
    P = E.hall_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (f"{E.LIGHTS} lights", f"{E.SPACING / 1000:g} m apart, a pixel each"),
        (f"{P['lux_min']:.1f}–{P['lux_max']:.1f} lux", f"on the floor at {E.WALK * 100:.0f} %"),
        ("Amber", "glow after dark"),
        (f"{P['full_w']:.1f} W", "every light full on"),
        ("Two radars", "they see you standing still"),
        (f"{E.HOLE_D:g} mm", "one hole a light"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "hall-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hall light: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #8a5a1e; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #e3a95c; }} }}
:root[data-theme="dark"] {{ --accent: #e3a95c; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · hall light</div>
  <h1>Hall light: build guide</h1>
  <p class="lede">A night path along a hallway: the step light's lamp in small holes low in one wall, one pixel each on
  a chain inside the wall. A radar at each end lights them one after another the way you're walking, and keeps them on
  while you stand still; after dark they glow amber. The controller is the V2 board in the eave lights' box by a
  socket; Home Assistant sees it through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Hall planner</a></div>
</header>
{fig(E, "preview_hall.png", "The hall with its lights", "The hall: the lights low in one wall, a radar pod at each end, the box by the socket at the near end.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/hall-light/hall_light.py</code> ({E.LIGHTS} lights in a {E.HALL_L / 1000:.1f} m
hall). Ticks are kept in this browser only.</footer>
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
