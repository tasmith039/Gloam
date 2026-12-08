"""
Build guide for the garage parking guide: one page, from the planner to the first time the car comes in.

The numbers come from parking_guide.py (the box, the bar, the plan) and bom.csv, and the pictures are its
out/preview_*.png renders, so render_previews() has to run first. parking_guide.py calls write() at the end of a full
run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python parking_guide.py   ->  ... out/parking_build_guide.html
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _dot, fig = eave.esc, eave._t, eave._w, eave._dot, eave.fig


# ----------------------------------------------------------------- the wiring
def wiring_svg(E):
    """The box: the jack to J1, J2 to the strip, and J4 to the sensor and the button. The board itself is built as
    its own guide says; only what's wired to it is drawn."""
    W, H = 1000, 520
    T = 'stroke-width="2"'
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The parking guide\'s wiring">']
    # the board
    out.append('<rect x="330" y="70" width="320" height="380" rx="14" class="pcb"/>')
    out += [_t(490, 240, "V2 control board", "lab hd inv"), _t(490, 260, "rings build · JP1 2–3 (5 V)", "lab xs inv"),
            _t(490, 278, "XIAO ESP32-C6", "lab xs inv")]
    # J1 and the jack
    out.append('<rect x="40" y="330" width="170" height="80" rx="10" class="blk"/>')
    out += [_t(125, 360, "DC jack", "lab hd"), _t(125, 378, "5.5 × 2.1 mm", "lab xs mut"),
            _t(125, 396, "from a 12 V supply", "lab xs mut")]
    out += [_w([(210, 355), (330, 355)], "p"), _w([(210, 385), (330, 385)], "g", T)]
    out += [_t(270, 347, "+ (centre)", "lab xs"), _t(270, 400, "−", "lab xs"),
            _t(340, 360, "J1", "lab sm inv", "start"), _t(340, 376, "12V DC IN", "lab xs inv", "start"),
            _t(340, 392, "either way round", "lab xs inv", "start")]
    # J2 and the strip
    out.append('<rect x="770" y="300" width="190" height="130" rx="10" class="blk"/>')
    out += [_t(865, 330, "WS2812B strip", "lab hd"), _t(865, 348, f"{E.PIXELS} pixels, in the bar", "lab xs mut"),
            _t(865, 366, "DIN end at the box", "lab xs mut")]
    for k, (pin, net, cls) in enumerate((("GND", "GND", "g"), ("DATA", "DIN", "d"), ("LED+", "5V", "p"))):
        y = 380 + 18 * k
        out += [_w([(650, y), (770, y)], cls, T if cls != "p" else ""), _t(640, y + 4, pin, "lab xs inv", "end"),
                _t(778, y + 4, net, "lab xs", "start")]
    out.append(_t(710, 440, "J2", "lab sm"))
    # J4: the sensor and the button
    out.append('<rect x="760" y="40" width="200" height="150" rx="10" class="blk"/>')
    out += [_t(860, 68, "Ultrasonic sensor", "lab hd"), _t(860, 86, "RCWL-1601 / HC-SR04P, 3.3 V", "lab xs mut"),
            _t(860, 104, "in the pod, on 4-core cable", "lab xs mut")]
    j4 = (("3V3", "VCC", "p"), ("D8", "Trig", "d"), ("D9", "Echo", "d"), ("GND", "GND", "g"))
    for k, (pin, sp, cls) in enumerate(j4):
        y = 120 + 16 * k
        out += [_w([(650, y), (760, y)], cls, T if cls != "p" else ""), _t(640, y + 4, pin, "lab xs inv", "end"),
                _t(768, y + 4, sp, "lab xs", "start")]
    out.append(_t(705, 108, "J4", "lab sm"))
    out.append('<rect x="40" y="90" width="170" height="80" rx="10" class="blk"/>')
    out += [_t(125, 120, "Push button", "lab hd"), _t(125, 138, "12 mm, normally open", "lab xs mut"),
            _t(125, 156, "hold 2 s: save the stop", "lab xs mut")]
    out += [_w([(210, 115), (330, 115)], "d", T), _w([(210, 145), (330, 145)], "g", T),
            _t(340, 119, "J4 D10", "lab xs inv", "start"), _t(340, 149, "J4 GND", "lab xs inv", "start")]
    out.append(_t(490, 480, "Solder J4's wires straight into its holes: there's no room for a header.", "lab xs mut"))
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
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    cut = E.CH_L + E.SOCKET
    car = E.CARS[1]
    S = []
    S.append(("plan", "Plan it", f"""
<p>Open the <a href="{esc(L['planner'])}">parking planner</a> and put in your car and your garage: the car's length,
its bumper, the bonnet's front edge and your eye height in the driver's seat, and how far your garage goes back. It
gives the stop, the bar's height, the sensor's height and the ESPHome settings.</p>
<p>The default is a {esc(car['label'].lower())} parked {f0(E.GAP)} mm from the wall. From the driver's seat at the
stop you see the wall from {f0(P['lo'])} to {f0(P['hi'])} mm up, so the bar goes at <b>{f0(E.BAR_Z)} mm</b>; the
sensor goes at <b>{f0(E.POD_Z)} mm</b>, the middle of the bumper. That leaves {f0(P['behind'])} mm behind the car in
a {E.GARAGE_D / 1000:g} m garage.</p>
<p class="note">Measure your car rather than trusting the presets. Sit in the driver's seat and have someone hold a
tape to the wall: the lowest mark you can see over the bonnet is the band's bottom.</p>
<h3>Where it goes</h3>
<ul class="check">
<li>The bar on the front wall, centred on where the car's middle will be. The box sits at its left end.</li>
<li>The sensor's pod below the bar's middle, at bumper height, square to the wall.</li>
<li>A mains socket within reach of the supply's lead, under or beside the box.</li>
</ul>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_closed.png", "The box with its lid on and the bar in its socket", "The box, closed: the jack and the button in the bottom wall, the bar in its socket.")}
{fig(E, "preview_pod.png", "The sensor pod from behind, the sensor in it", "The pod from behind: the sensor on its posts, the wires to the notch.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>parking_guide_pla_fit_check.3mf</code>. That's the box's bottom wall, its
socket corner, the pod and the far clip. Fit your jack and button in their holes and tighten their nuts; push your
channel into the socket and through the far clip; push your sensor's transducers through the pod's face.</li>
<li><b>Then PETG:</b> <code>parking_guide_petg_set.3mf</code>, the box, the lid, the pod and the far clip on one
plate.</li>
<li>No supports. The box prints floor down, the lid and the pod face down.</li>
<li>Press the eight M3 heat-set inserts in: four into the standoffs, four into the corner bosses.</li>
</ol>"""))

    S.append(("board", "Build the board", f"""
<p>Build the V2 board as its own guide says (<code>hardware/board-v2/README.md</code>), in the <b>rings</b> column:
the 2 A TSR 2-2450N for U1, C3, R1 and D7, and J2 as a 3-pole block. The strip runs on 5 V, so:</p>
<ol>
<li><b>Link JP1 2–3, for 5 V.</b> Linked 1–2, it would send 12 V to the strip and burn it out.</li>
<li>Leave J4 empty for now. Its wires go in once the board is in the box.</li>
<li>Power it from the 12 V supply before anything is on J2. The XIAO's socket's 5 V pin should read about 4.7 V,
and J2's LED+ about 5 V.</li>
</ol>
<p class="note">The board's 5 V regulator gives 2 A. The strip is capped in the firmware at {E.MAX_W:g} W, about
1.2 A, which leaves room for the XIAO.</p>"""))

    S.append(("bar", "Make the bar", f"""
<ol>
<li>Cut the channel to <b>{f0(cut)} mm</b>: {f0(E.SOCKET)} mm of it goes into the box's socket. File the ends.</li>
<li>Cut the strip at its marks after <b>{E.PIXELS} pixels</b> ({f0(E.STRIP_L)} mm). Keep the end the arrows point
away from: that's DIN, and it goes at the box.</li>
<li>Solder a 3-core lead, about 300 mm, to the strip's 5V, DIN and GND pads. Sleeve each joint.</li>
<li>Wipe the inside of the channel with alcohol, peel the strip's backing and press it down along the floor, its
pads {f0(E.SOCKET + 2)} mm in from the socket end, so the first pixel sits just outside the box.</li>
<li>Clip the diffuser in and push the end cap onto the far end.</li>
</ol>"""))

    S.append(("sensor", "Wire the sensor", f"""
{fig(E, "preview_pod_front.png", "The sensor pod on the wall at bumper height", "The pod on the wall: the transducers through its face, the lead up the wall in clips.")}
<p>Use a sensor that runs at 3.3 V (RCWL-1601, or one sold as HC-SR04P). Its echo is then 3.3 V, safe for the XIAO.
A plain HC-SR04 needs 5 V, and its echo would be 5 V too.</p>
<ol>
<li>Cut the 4-core cable to length: up the wall from the pod to the box, plus 300 mm. The model's run is about
{E.lead_length():.1f} m.</li>
<li>Solder it to the sensor's pins, with heat-shrink over each: <b>VCC</b>, <b>Trig</b>, <b>Echo</b>, <b>GND</b>. Note
which colour went where.</li>
<li>Bend the wires round behind the board, and push the sensor into the pod from the back, its transducers through
the face. A dab of hot glue on each of the four posts holds it.</li>
<li>Lead the cable out through the notch in the pod's top wall.</li>
</ol>"""))

    S.append(("box", "Wire the box", f"""
<div class="fig wide">{wiring_svg(E)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V, 5 V and 3.3 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>Signals</span></div></div>
<div class="two">{fig(E, "preview_inside.png", "Inside the box, the lid off", "Inside: the board on its standoffs, the wires to J2 and J4.")}
{fig(E, "preview_bottom.png", "The box's bottom wall", "The bottom wall: the button, the sensor's lead and the jack.")}</div>
<ol>
<li>Fit the jack and the button in the bottom wall and tighten their nuts: the jack on the right, the button on the
left.</li>
<li>Solder two leads to the jack, about 80 mm, and screw them into J1's plug. The board's bridge takes either
polarity, so it can't go in the wrong way round.</li>
<li>Screw the box to the wall now, before the board goes in: two #6 screws through its floor. See the next step but
one for where.</li>
<li>Push the bar's lead through the socket and the channel into it. Screw the lead into J2: GND, DATA (the strip's
DIN) and LED+ (its 5V).</li>
<li>Feed the sensor's cable in through the small hole in the bottom wall and tie a knot inside. Solder its four
wires into J4: VCC to a <b>3V3</b> hole, Trig to <b>D8</b>, Echo to <b>D9</b>, GND to a <b>GND</b> hole.</li>
<li>Two wires from the button: one to <b>D10</b>, one to another GND hole.</li>
<li>Fit the board onto the standoffs, J4 at the top, with four M3 × 6 screws.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>parking-guide.yaml</code> with
<code>packages/parking.yaml</code>. Put the planner's substitutions into <code>parking-guide.yaml</code>, add a
<code>parking_guide_api_key</code> to <code>secrets.yaml</code>, and flash it over USB the first time (lid off):
<code>esphome run parking-guide.yaml</code>. After that, updates go over the air.</p>
<p>In Home Assistant it shows:</p>
<ul>
<li><b>Parking guide:</b> the bar, as a light. It comes on with the Guide effect; off turns the guide off.</li>
<li><b>Distance</b> in cm, and <b>Car in</b>.</li>
<li><b>Stop</b>, <b>Guide starts</b>, <b>Amber stretch</b>, <b>Stay lit</b> and <b>Save stop here</b>, under the
device's configuration.</li>
</ul>
<p class="note">It's mains powered, so it joins Thread as a full device and can relay for other lights near the
garage.</p>"""))

    S.append(("mount", "Put it up", f"""
{fig(E, "preview_bar.png", "The bar on the wall, lit amber", "On the wall: the box at the left, the bar, the far clip at its end.")}
<ol>
<li>Mark the car's centre line on the front wall. The bar's middle goes on it, its centre line at
{f0(E.BAR_Z)} mm (or the planner's height for your car). The box's centre is <b>{f0(-E.BOX_WX)} mm</b> to the
left of the line.</li>
<li>Hold the box level there and mark its two floor holes. Drill, plug, and screw it up.</li>
<li>Slide the far clip onto the bar's end, push the bar into the socket, and screw the far clip to the wall.</li>
<li>The pod on the centre line with its transducers' centre at {f0(E.POD_Z)} mm: two screws through its ears.</li>
<li>Run the sensor's cable up the wall in adhesive clips to the box.</li>
<li>Fit the lid with its four M3 × 8 screws, and plug the supply in.</li>
</ol>"""))

    S.append(("stop", "Set the stop", f"""
{fig(E, "preview_driver.png", "The bar from the driver's seat, red at the stop", "From the driver's seat at the stop: the bar over the bonnet, all red.")}
<ol>
<li>Drive in slowly with someone watching the gap, and stop where you want the car to be.</li>
<li><b>Hold the button under the box for 2 seconds.</b> The bar flashes white: that distance is now the stop. (Or
press <b>Save stop here</b> in Home Assistant.)</li>
<li>Back out and drive in again. The bar lights green about {E.RANGE_CM / 100:g} m out, turns amber for the last
{f0(E.AMBER_CM)} cm, and goes all red at the stop.</li>
<li>Sit still for {E.IDLE_S} s: the bar goes dark. Open a door or walk past the sensor and it wakes.</li>
</ol>
<p class="note">If it doesn't see the car, check the Distance in Home Assistant as you drive in. A reading that
jumps about means the sound is glancing off: lower the pod onto the bumper's flattest part, or angle it square to
the bumper.</p>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>. The V2 board's own parts are in
<code>hardware/board-v2/bom.csv</code>.</p>"""))
    return S


def write(E, path):
    P = E.plan()
    S = steps(E, P)
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    glance = [
        (f"{E.PIXELS}", "WS2812B pixels in the bar"),
        (f"{f0(E.BAR_Z)} mm", "the bar's height"),
        (f"{f0(E.POD_Z)} mm", "the sensor's height"),
        (f"{f0(P['stop_cm'])} cm", "the stop, from the sensor"),
        ("V2 board", "rings build"),
        ("12 V", "plug-in supply"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "parking-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Garage parking guide: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #2f62a8; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #7fb0ff; }} }}
:root[data-theme="dark"] {{ --accent: #7fb0ff; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · parking guide</div>
  <h1>Garage parking guide: build guide</h1>
  <p class="lede">A light bar on the garage's front wall that shows how far the car has left to go: green, amber, then
  red at the stop. An ultrasonic sensor at bumper height measures it, and the V2 board drives the bar. Home Assistant
  sees the distance and whether the car is in, through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Parking planner</a></div>
</header>
{fig(E, "preview_garage.png", "The car parked in the garage, the bar red on the front wall", "Parked at the stop: the bar on the front wall, the sensor at bumper height.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/parking-guide/parking_guide.py</code> ({E.PIXELS} pixels, the bar at
{f0(E.BAR_Z)} mm). Ticks are kept in this browser only.</footer>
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
