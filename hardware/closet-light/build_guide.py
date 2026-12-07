"""
Build guide for the closet light: one page, from the planner to the first time the door opens.

The numbers come from closet_light.py (the body, the bar, the battery sums) and bom.csv, and the pictures are its
out/preview_*.png renders, so render_previews() has to run first. closet_light.py calls write() at the end of a full
run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python closet_light.py   ->  ... out/closet_build_guide.html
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
def _r(x, y, label, vertical=True, left=False):
    """A resistor (or a capacitor's box) with its label beside it."""
    if vertical:
        lab = _t(x - 14, y + 4, label, "lab xs", "end") if left else _t(x + 14, y + 4, label, "lab xs", "start")
        return f'<rect x="{x - 8}" y="{y - 20}" width="16" height="40" rx="3" class="blk"/>' + lab
    return f'<rect x="{x - 20}" y="{y - 8}" width="40" height="16" rx="3" class="blk"/>' + _t(x, y - 14, label, "lab xs")


def _gnd(x, y):
    """A ground symbol hanging from (x, y): this net is BAT−, the XIAO's GND."""
    return (_w([(x, y), (x, y + 12)], "g", 'stroke-width="2"')
            + "".join(_w([(x - w, y + 12 + 5 * k), (x + w, y + 12 + 5 * k)], "g", 'stroke-width="2"')
                      for k, w in enumerate((10, 6, 2))))


def wiring_svg(E):
    """Everything on and around the stripboard: the cell to the XIAO's battery pads, the boost module's ground
    through Q1, the strip's ground through Q2, the door's pull-up and the battery divider. Every ground symbol is the
    one net: BAT−, the XIAO's GND and the MOSFETs' sources."""
    W, H = 1000, 590
    T = 'stroke-width="2"'
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The closet light\'s wiring">']
    # the cell and the BAT+ rail
    out.append('<rect x="30" y="40" width="150" height="80" rx="10" class="blk"/>')
    out += [_t(105, 70, "18650, protected", "lab hd"), _t(105, 90, f"{E.CELL_MAH:.0f} mAh", "lab sm"),
            _t(105, 108, "in its holder", "lab xs mut")]
    out += [_w([(180, 70), (230, 70), (230, 150), (620, 150), (620, 200), (640, 200)], "p"), _dot(230, 150)]
    out += [_t(188, 62, "+", "lab sm", "start"), _w([(60, 120), (60, 138)], "g", T), _gnd(60, 138), _t(68, 134, "−", "lab sm", "start")]
    out.append(_t(400, 142, "BAT+, 3.0 to 4.2 V", "lab xs mut"))
    # the XIAO
    out.append('<rect x="260" y="200" width="200" height="220" rx="10" class="pcb"/>')
    out += [_t(360, 290, "XIAO ESP32-C6", "lab hd inv"), _t(360, 308, "USB-C charges the cell", "lab xs inv")]
    out += [_t(270, 244, "BAT+", "lab xs inv", "start"), _t(270, 258, "pads underneath", "lab xs inv", "start"),
            _t(270, 324, "3V3", "lab xs inv", "start"), _t(270, 404, "D1", "lab xs inv", "start"),
            _t(450, 254, "D0", "lab xs inv", "end"), _t(450, 354, "D2", "lab xs inv", "end"),
            _t(450, 394, "D3", "lab xs inv", "end"), _t(320, 412, "GND", "lab xs inv")]
    out.append(_w([(230, 150), (230, 240), (260, 240)], "p"))
    out += [_w([(320, 420), (320, 440)], "g", T), _gnd(320, 440)]
    # the door on D1: a 1 MΩ pull-up to 3V3, 100 nF to GND, the contact to GND
    out.append(_w([(260, 320), (110, 320), (110, 350)], "p", T + ' stroke-dasharray="5 4"'))
    out.append(_t(186, 312, "3V3", "lab xs mut"))
    out.append(_r(110, 370, "1 MΩ"))
    out.append(_w([(110, 390), (110, 455)], "d", T))
    out.append(_w([(260, 400), (220, 400), (220, 430), (110, 430)], "d", T))
    out += [_dot(110, 430), _dot(220, 430)]
    out.append(_w([(220, 430), (220, 445)], "d", T))
    out += [_r(220, 465, "100 nF"), _w([(220, 485), (220, 495)], "g", T), _gnd(220, 495)]
    out.append('<rect x="40" y="455" width="140" height="66" rx="8" class="blk"/>')
    out += [_t(110, 478, "MC-38", "lab hd"), _t(110, 496, "door contact", "lab xs mut"),
            _t(110, 512, "closed when shut", "lab xs mut")]
    out += [_w([(60, 521), (60, 535)], "g", T), _gnd(60, 535)]
    # the battery divider on D0
    out += [_dot(540, 150), _w([(540, 150), (540, 175)], "p", T), _r(540, 195, "1 MΩ")]
    out += [_w([(540, 215), (540, 270)], "d", T), _w([(460, 250), (590, 250), (590, 275)], "d", T), _dot(540, 250)]
    out += [_r(540, 290, "1 MΩ", left=True), _gnd(540, 310), _r(590, 295, "100 nF"), _gnd(590, 315)]
    out.append(_t(548, 172, "divider", "lab xs mut", "start"))
    # the boost module, its ground through Q1 on D2
    out.append('<rect x="640" y="175" width="170" height="100" rx="10" class="blk"/>')
    out += [_t(725, 226, "MT3608 boost", "lab hd"), _t(725, 244, "set to 5.0 V first", "lab sm"),
            _t(648, 204, "IN+", "lab xs", "start"), _t(802, 204, "OUT+", "lab xs", "end"),
            _t(694, 268, "IN−", "lab xs", "end"), _t(802, 268, "OUT− unused", "lab xs mut", "end")]

    def fet(x, y, name, what, gate_y, pin_y, via_x):
        """A MOSFET box at (x, y), its gate from a pin through 100 Ω, and its 100 k pull-down."""
        s = [f'<rect x="{x}" y="{y}" width="90" height="70" rx="8" class="blk"/>',
             _t(x + 45, y + 24, name, "lab hd"), _t(x + 45, y + 42, "IRLB8721", "lab xs"), _t(x + 45, y + 58, what, "lab xs mut"),
             _w([(460, pin_y), (via_x, pin_y), (via_x, gate_y), (x - 80, gate_y)], "d", T),
             _r(x - 60, gate_y, "100 Ω", vertical=False), _w([(x - 40, gate_y), (x, gate_y)], "d", T),
             _dot(x - 22, gate_y), _w([(x - 22, gate_y), (x - 22, gate_y + 20)], "d", T),
             _r(x - 22, gate_y + 40, "100 k", left=True), _gnd(x - 22, gate_y + 60),
             _w([(x + 45, y + 70), (x + 45, y + 82)], "g", 'stroke-width="3"'), _gnd(x + 45, y + 82)]
        return "".join(s)

    out.append(fet(680, 320, "Q1", "switches IN−", 355, 350, 470))
    out.append(_w([(700, 275), (700, 320)], "g", 'stroke-width="3"'))
    out.append(_t(708, 302, "IN− to Q1's drain", "lab xs mut", "start"))
    # the strip, its ground through Q2 on D3
    out.append('<rect x="820" y="40" width="150" height="90" rx="10" class="blk"/>')
    out += [_t(895, 70, "COB strip", "lab hd"), _t(895, 90, "5 V, in the bar", "lab sm"),
            _t(870, 118, "+", "lab sm"), _t(930, 118, "−", "lab sm")]
    out.append(_w([(810, 200), (870, 200), (870, 130)], "p"))
    out.append(_t(818, 192, "5 V", "lab xs mut", "start"))
    out.append(fet(880, 440, "Q2", "strip's −", 475, 390, 490))
    out.append(_w([(930, 130), (930, 440)], "g", 'stroke-width="3"'))
    out.append(_t(922, 300, "strip − to Q2's drain", "lab xs mut", "end"))
    out.append("</svg>")
    return "".join(out)


# ----------------------------------------------------------------- the page
def bom_tables(E):
    rows = E.bom_rows()
    out = []
    for per, title in (("light", "The light"), ("power", "Power"), ("board", "The stripboard"),
                       ("door", "The door contact"), ("fixing", "Fixing")):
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
    S = []
    S.append(("plan", "Plan it", f"""
<p>Open the <a href="{esc(L['planner'])}">battery planner</a> and put in your cell, your strip and how often the door
opens. It gives how long a charge lasts, where the charge goes, the light's lumens, and the ESPHome settings.</p>
<p>The default is a {f0(E.CH_L)} mm bar of {E.STRIP_W_PER_M:g} W/m COB strip at {f0(100 * P['bright'])} %, about
{f0(P['lumens'])} lm, on a {f0(E.CELL_MAH)} mAh cell. At {E.OPENS} openings a day of {f0(E.OPEN_S)} s it uses about
{P['mah_day']:.0f} mAh a day, so a charge lasts about <b>{f0(P['days'])} days</b>.</p>
<p class="note">That's an estimate. The awake current ({E.AWAKE_MA:g} mA) and the sleep current
(≈{f0(P['sleep_ua'])} µA) are the numbers that matter, and neither has been measured on a real light yet. Step 9
measures yours.</p>
<h3>Where it goes</h3>
<ul class="check">
<li>Under a shelf near the front, or on the ceiling just inside the door: the bar shines down over the clothes.</li>
<li>The door contact goes on the frame beside the door's latch edge, the magnet on the door. Its lead runs along the
walls to the body's USB end, so put the body at the end nearer the latch side.</li>
<li>Somewhere you can reach the USB-C at the body's end with a cable, to charge it every few months.</li>
</ul>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_closed.png", "The body with its lid on and the bar in its socket", "The body, closed: the bar in its socket, the tab and the ears for the screws.")}
{fig(E, "preview_inside.png", "The body with the lid off", "Inside: the stripboard and the XIAO, the boost module, the bulkhead and the cell.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>closet_light_pla_fit_check.3mf</code>. That's the body's two ends and the far
clip. Stand the XIAO on its pins in a scrap of stripboard and check its USB-C lines up with the port: a plug should go
fully home. Push your channel into the socket and through the far clip: snug, not tight.</li>
<li><b>Then PETG:</b> <code>closet_light_petg_set.3mf</code>, the body, the lid and the far clip on one plate.</li>
<li>No supports. The body prints floor down, the lid face down.</li>
<li>Press the two M3 heat-set inserts into the bulkhead and the nose.</li>
</ol>"""))

    S.append(("bar", "Make the bar", f"""
<ol>
<li>Cut the channel to <b>{f0(cut)} mm</b>: {f0(E.SOCKET)} mm of it goes into the body's socket. File the ends.</li>
<li>Wipe the inside with alcohol. Cut the strip at its marks to about {f0(E.strip_len())} mm, peel the backing and press
it down along the channel's floor, its pads at the socket end.</li>
<li>Solder a 2-core lead, about 300 mm, to the strip's + and − pads. Sleeve the joint.</li>
<li>Clip the diffuser in and push the end cap onto the far end.</li>
</ol>"""))

    S.append(("boost", "Set the boost module", """
<p class="note">Do this first, before it's wired to anything else. MT3608 modules come set to anything, often 12 V or
more, and that would kill the strip at once.</p>
<ol>
<li>Feed its IN+ and IN− from the cell in its holder, or any 3.7 to 5 V supply.</li>
<li>Put a meter on OUT+ and OUT−. Turn the trimmer until it reads <b>5.0 V</b>. Many need a lot of turns
anticlockwise to come down.</li>
<li>Disconnect it. A dab of nail varnish on the trimmer keeps it there.</li>
</ol>"""))

    S.append(("board", "Build the stripboard", f"""
<div class="fig wide">{wiring_svg(E)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>BAT+ and 5 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND (BAT−)</span><span><i class="sw" style="background:var(--ndata)"></i>Signals</span></div></div>
<p>Everything else is on a 58 × 20 mm piece of stripboard, 23 holes along and 8 across, with the XIAO on its pins at
one end.</p>
<ol>
<li><b>The battery leads first.</b> The XIAO's battery pads (BAT+ and BAT−) are on its underside, which faces the
stripboard. Solder two short red and black leads to them before the XIAO goes on: they come out under its edge to the
board's strips.</li>
<li><b>The XIAO</b> on its header pins, USB-C at the board's end, overhanging it by about a millimetre.</li>
<li><b>The MOSFETs</b> lie flat beside it, tabs down, legs bent down into the board: Q1 next to the XIAO, then Q2.
Each gets 100 Ω from its pin (D2 for Q1, D3 for Q2) to its gate, and 100 k from its gate to GND. The pull-downs keep
both off while the XIAO sleeps and its pins float.</li>
<li><b>The door:</b> 1 MΩ from 3V3 to D1, 100 nF from D1 to GND, and two holes for the contact's lead, D1 and GND.</li>
<li><b>The divider:</b> 1 MΩ from BAT+ to D0, 1 MΩ from D0 to GND, and 100 nF across the lower one. It costs about
2 µA.</li>
<li><b>Cut the strips</b> between the XIAO's two rows of pins and wherever the drawing has parts on the same strip
that shouldn't meet. Check with a meter: BAT+ mustn't touch GND, and D1 to GND should read 1 MΩ through the pull-up
and 3V3, not a short.</li>
<li>Drill the two holes for the posts, 2.2 mm.</li>
</ol>
<p class="note">Q1 switches the boost module's ground, so with the light off the module draws nothing. Its OUT− isn't
used: the strip's − goes to Q2, and Q2's source to GND. The two MOSFETs carry well under an amp here, so they need no
heat sinks.</p>"""))

    S.append(("assemble", "Put it together", f"""
{fig(E, "preview_usb_end.png", "The body's USB end with the XIAO's port lined up", "The USB end: the XIAO's USB-C at the port, the door lead's hole beside it.")}
<ol>
<li>The cell's holder on foam tape against the bulkhead. Its leads go through the notch at the bulkhead's foot:
red to the boost module's IN+ and the board's BAT+, black to GND.</li>
<li>The boost module on foam tape between its rails, trimmer up.</li>
<li>The bar's lead through the hole in the nose, then push the channel into its socket. A dab of silicone holds
it. Red to the boost module's OUT+, black to Q2's drain.</li>
<li>The stripboard onto its posts with two M2 × 6 screws, the XIAO's USB-C in its port.</li>
<li>The door contact's lead in through the hole beside the port, knotted inside, to D1 and GND.</li>
<li>Put the cell in, <b>the right way round</b>: + to the holder's red lead. The XIAO's charge LED shows through the
lid's pin hole while it's charging.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>closet-light.yaml</code> with
<code>packages/closet.yaml</code>. Put the planner's substitutions into <code>closet-light.yaml</code>, add a
<code>closet_light_api_key</code> to <code>secrets.yaml</code>, and flash it over USB the first time:
<code>esphome run closet-light.yaml</code>.</p>
<p>After a power-up or a reset it stays awake for five minutes, so Home Assistant can find it and you can add it. Then
it sleeps. In Home Assistant it shows:</p>
<ul>
<li><b>Door:</b> open or shut. <b>Light:</b> the strip. The brightness you set while it's on is the one it comes on at
next time.</li>
<li><b>Battery</b> (volts), <b>Battery level</b> (%) and <b>Battery low</b>, under 20 %.</li>
<li><b>Stay awake:</b> turn it on before an update over the air, and wait for the next check-in or open the door to
wake it. Turn it off after.</li>
</ul>
<p class="note">Between wake-ups it shows as unavailable: that's normal for a battery device in ESPHome. It wakes
every {E.CHECK_H:g} h on its own to report the battery.</p>"""))

    S.append(("mount", "Put it up", f"""
{fig(E, "preview_light.png", "The light under a closet shelf", "Under the shelf: the body at the latch end, the bar, the far clip, the door lead.")}
<ol>
<li>Hold the light under the shelf and mark the five screw holes: the tab, the two ears and the far clip's two.
Drill pilot holes, 2 mm.</li>
<li>Slide the far clip onto the bar's end first, then screw the body up, then the far clip.</li>
<li>Hook the lid's tongue under the USB end's wall, lower it, and fit its two M3 × 8 screws.</li>
<li><b>The door contact.</b> The switch half on the frame beside the door's latch edge, the magnet on the door, level
with it and no more than 15 mm away when the door is shut. Check with the light: it should come on within a few
centimetres of the door opening.</li>
<li>Run the lead along the walls in adhesive clips.</li>
</ol>"""))

    S.append(("measure", "Check it and measure it", f"""
{fig(E, "preview_sensor.png", "The door contact on the frame and the magnet on the door", "The door contact: the switch on the frame, the magnet on the door's inside face.")}
<ol>
<li>Open the door: the light comes on within half a second and fades up. Home Assistant shows the door open a few
seconds later, once the XIAO has joined Thread. Shut it: the light fades out, and the door shows shut.</li>
<li>Leave the door open: after {E.MAX_ON_MIN} minutes the light goes off. Shut the door: it wakes, reports, and
sleeps.</li>
<li><b>Measure the sleep current.</b> Take the cell out, and put a meter on its µA range in series between the cell
and the holder's + end, with a short wire. With the door shut it should read about {f0(P['sleep_ua'])} µA. Much
more means something's not asleep: the boost module (check Q1 is off), or the internal pull-up.</li>
<li><b>Measure the awake current.</b> Open the door with a USB power meter in the charging cable and the cell
charged: the meter shows the XIAO and the light together. Put both figures into the planner.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.battery_plan()
    S = steps(E, P)
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    glance = [
        (f"{f0(E.CH_L)} mm", "bar of COB strip"),
        (f"≈{f0(P['lumens'])} lm", f"at {f0(100 * P['bright'])} %"),
        (f"≈{f0(P['days'])} days", "a charge, estimated"),
        (f"≈{f0(P['sleep_ua'])} µA", "asleep"),
        ("18650", "one protected cell"),
        ("MC-38", "door contact"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "closet-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Closet light: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #9a5a1c; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #e6a55c; }} }}
:root[data-theme="dark"] {{ --accent: #e6a55c; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · closet light</div>
  <h1>Closet light: build guide</h1>
  <p class="lede">A battery light for a closet or a cabinet: a bar of warm-white LED strip from a small printed body
  under a shelf, woken by a magnetic contact on the door. One 18650 cell lasts months and charges through the XIAO's
  USB-C. Home Assistant sees the door, the light and the battery through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Battery planner</a></div>
</header>
{fig(E, "preview_closet.png", "The closet light under a closet shelf, the door open", "Under the shelf by the door, the contact on the frame.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/closet-light/closet_light.py</code> (a {f0(E.CH_L)} mm bar). Ticks are kept in
this browser only.</footer>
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
