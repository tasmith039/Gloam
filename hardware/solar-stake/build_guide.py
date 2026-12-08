"""
Build guide for the solar path stake: one page, from the planner to the first dusk.

The numbers come from solar_stake.py (the head, the post, the power budget) and bom.csv, and the pictures are its
out/preview_*.png renders, so render_previews() has to run first. solar_stake.py calls write() at the end of a full
run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python solar_stake.py   ->  ... out/solar_build_guide.html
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
    """A ground symbol hanging from (x, y): this net is BAT−, the XIAO's GND, the charger's IN− and BAT−."""
    return (_w([(x, y), (x, y + 12)], "g", 'stroke-width="2"')
            + "".join(_w([(x - w, y + 12 + 5 * k), (x + w, y + 12 + 5 * k)], "g", 'stroke-width="2"')
                      for k, w in enumerate((10, 6, 2))))


def wiring_svg(E):
    """The panel into the charger, the charger to the cell, the cell to the XIAO's battery pads, the two dividers, and
    the LEDs from BAT+ through the board's resistor and the MOSFET. Every ground symbol is the one net."""
    W, H = 1000, 560
    T = 'stroke-width="2"'
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The solar stake\'s wiring">']
    # the panel and the charger
    out.append('<rect x="30" y="30" width="150" height="80" rx="10" class="blk"/>')
    out += [_t(105, 60, "6 V panel", "lab hd"), _t(105, 80, f"{E.PANEL_W:g} W, on the lid", "lab sm"),
            _t(188, 52, "+", "lab sm", "start")]
    out += [_w([(180, 60), (280, 60)], "p"), _dot(230, 60)]
    out += [_w([(60, 110), (60, 128)], "g", T), _gnd(60, 128), _t(68, 124, "−", "lab sm", "start")]
    out.append('<rect x="280" y="30" width="170" height="100" rx="10" class="blk"/>')
    out += [_t(365, 74, "CN3791", "lab hd"), _t(365, 92, "solar charger", "lab sm"),
            _t(288, 56, "IN+", "lab xs", "start"), _t(442, 56, "BAT+", "lab xs", "end"),
            _t(288, 124, "IN−", "lab xs", "start"), _t(442, 124, "BAT−", "lab xs", "end")]
    out += [_w([(300, 130), (300, 142)], "g", T), _gnd(300, 142), _w([(430, 130), (430, 142)], "g", T), _gnd(430, 142)]
    # the cell, and the BAT+ rail
    out.append('<rect x="660" y="24" width="150" height="80" rx="10" class="blk"/>')
    out += [_t(735, 54, "18650, protected", "lab hd"), _t(735, 74, f"{E.CELL_MAH:.0f} mAh", "lab sm"),
            _t(735, 92, "in its holder", "lab xs mut"), _t(652, 52, "+", "lab sm", "end")]
    out += [_w([(830, 104), (830, 116)], "g", T), _gnd(830, 116), _t(822, 100, "−", "lab sm", "end")]
    out += [_w([(450, 60), (660, 60)], "p"), _dot(560, 60)]
    out.append(_w([(560, 60), (560, 170), (900, 170)], "p"))
    out += [_dot(660, 170), _dot(900, 170)]
    out.append(_t(740, 162, "BAT+, 3.0 to 4.2 V", "lab xs mut"))
    # the panel's divider on D1
    out += [_w([(230, 60), (230, 175)], "p", T), _r(230, 195, "1 MΩ", left=True)]
    out += [_w([(230, 215), (230, 270)], "d", T), _dot(230, 250), _w([(230, 250), (330, 250)], "d", T)]
    out += [_r(230, 290, "220 kΩ"), _gnd(230, 310), _w([(230, 250), (180, 250), (180, 275)], "d", T),
            _r(180, 295, "100 nF", left=True), _gnd(180, 315)]
    out.append(_t(238, 236, "panel", "lab xs mut", "start"))
    # the XIAO
    out.append('<rect x="330" y="210" width="200" height="230" rx="10" class="pcb"/>')
    out += [_t(430, 330, "XIAO ESP32-C6", "lab hd inv"), _t(430, 348, "asleep nearly always", "lab xs inv")]
    out += [_t(340, 254, "D1", "lab xs inv", "start"), _t(520, 254, "BAT+ pads", "lab xs inv", "end"),
            _t(520, 268, "underneath", "lab xs inv", "end"), _t(520, 314, "D0", "lab xs inv", "end"),
            _t(520, 404, "D2", "lab xs inv", "end"), _t(400, 432, "GND", "lab xs inv")]
    out.append(_w([(560, 170), (560, 250), (530, 250)], "p"))
    out += [_w([(400, 440), (400, 460)], "g", T), _gnd(400, 460)]
    # the cell's divider on D0
    out += [_w([(660, 170), (660, 190)], "p", T), _r(660, 210, "1 MΩ")]
    out += [_w([(660, 230), (660, 285)], "d", T), _dot(660, 260), _w([(660, 260), (600, 260), (600, 310), (530, 310)], "d", T)]
    out += [_r(660, 305, "1 MΩ", left=True), _gnd(660, 325), _w([(660, 260), (710, 260), (710, 285)], "d", T),
            _r(710, 305, "100 nF"), _gnd(710, 325)]
    out.append(_t(668, 188, "cell", "lab xs mut", "start"))
    # the light: BAT+ through the board's resistor, the LEDs, the MOSFET to GND
    out += [_w([(900, 170), (900, 185)], "p", T), _r(900, 205, f"{E.R_SET:g} Ω", left=True)]
    out.append(_w([(900, 225), (900, 250)], "p", T))
    out.append('<rect x="840" y="250" width="130" height="70" rx="10" class="blk"/>')
    out += [_t(905, 278, f"{E.LEDS} LEDs", "lab hd"), _t(905, 296, "5 V strip, on the core", "lab xs mut"),
            _t(848, 266, "+", "lab sm", "start"), _t(848, 314, "−", "lab sm", "start")]
    out.append(_w([(900, 320), (900, 400)], "g", 'stroke-width="3"'))
    out.append(_t(908, 362, "− to the drain", "lab xs mut", "start"))
    out.append('<rect x="855" y="400" width="90" height="70" rx="8" class="blk"/>')
    out += [_t(900, 424, "Q1", "lab hd"), _t(900, 442, "IRLB8721", "lab xs"), _t(900, 458, "held on asleep", "lab xs mut")]
    out += [_w([(900, 470), (900, 482)], "g", 'stroke-width="3"'), _gnd(900, 482)]
    out += [_w([(530, 400), (600, 400), (600, 435), (735, 435)], "d", T), _r(755, 435, "100 Ω", vertical=False),
            _w([(775, 435), (855, 435)], "d", T), _dot(820, 435), _w([(820, 435), (820, 455)], "d", T),
            _r(820, 475, "100 k", left=True), _gnd(820, 495)]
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
    S = []
    S.append(("plan", "Plan it", f"""
<p>Open the <a href="{esc(L['planner'])}">solar planner</a> and put in your panel, the sun where you live in the
darkest month, and how long the stake should glow. It gives what a day puts into the cell and what a night takes out,
how many dull days it rides through, the lumens, and the ESPHome settings.</p>
<p>The default is a {E.PANEL['label']} panel and six LEDs glowing {E.GLOW_H:g} h from dusk at about
{f0(P['glow_ma'])} mA, about {f0(P['lumens'])} lm. A night takes about {f0(P['mah_day'])} mAh. On a winter day of
{E.SUN_H:g} sun hours the panel puts back about {f0(P['harvest'])} mAh, and a full cell rides out
<b>{f0(P['nights'])} nights</b> with no sun at all.</p>
<p class="note">Those are estimates. The glow current, the XIAO's awake current ({E.AWAKE_MA:g} mA) and its sleep
current (≈{f0(P['sleep_ua'])} µA) haven't been measured on a real stake yet. Step 9 measures yours. Further north, a
winter day gives far less sun: the planner says how many hours of glow yours pays for.</p>
<h3>Where it goes</h3>
<ul class="check">
<li>In full sun from late morning to mid-afternoon in winter: not under trees, eaves or a hedge's shadow. The panel
works flat, but every hour of shade in the middle of the day costs a lot.</li>
<li>Within reach of a Thread router: a mains-powered Gloam light, or your border router. The stake is an end
device: it can't pass messages on for others.</li>
<li>Beside the path, about 1.5 to 2 m apart for a row. Each lights a pool about a metre across.</li>
</ul>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_head.png", "The stake's head with the panel on its lid", "The head: the panel in the lid's lip, the screws at the open corners, the hood below.")}
{fig(E, "preview_spike.png", "The spike with the post's end in its collar", "The spike: a cross of fins under the post's socket.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>solar_stake_pla_fit_check.3mf</code>. Lay your panel in the frame: it should
drop in with a little room all round for the silicone. Push the post end into the hood's socket and the spike's
collar: snug, not tight.</li>
<li><b>Then ASA:</b> <code>solar_stake_asa_set.3mf</code>. Plate 1 is the head (tub, lid, hood), plate 2 the post
and the spike. White ASA makes the hood a better reflector.</li>
<li>No supports. The tub prints floor down, the lid plate down, the hood and the spike upside down, and the post
upright: give it a brim, it's {f0(E.POST_L)} mm tall.</li>
<li>Press the M3 heat-set inserts in: four into the tub's corner posts from the top, two into the hood's core from
its flat face.</li>
</ol>"""))

    S.append(("light", "Make the light", f"""
{fig(E, "preview_under.png", "The hood from below, with the strip round its core", "Under the hood: the LEDs round the core, facing out at the skirt.")}
<ol>
<li>Cut {E.LEDS} LEDs of strip ({f0(E.LEDS * E.LED_PITCH)} mm) at its marks. Read the resistor beside an LED: 151 is
150 Ω. Put it in the planner.</li>
<li>Solder a 2-core lead, about 200 mm, to the + and − pads at one end. Sleeve the joint.</li>
<li>Feed the lead into the hole in the core's groove and up the bore, out through the hood's plate.</li>
<li>Peel the backing and wrap the strip round the groove, LEDs facing out. Its ends meet.</li>
</ol>
<p class="note">The LEDs face the skirt, not the path. The skirt hides them from anyone standing a few steps away, and
its white inside sends the light down. That costs some of it, but a bare LED at knee height glares.</p>"""))

    S.append(("board", "Build the stripboard", f"""
<div class="fig wide">{wiring_svg(E)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>BAT+ and the panel</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>Signals</span></div></div>
<p>Everything but the charger and the cell is on a {f0(E.BOARD[0])} × {f0(E.BOARD[1])} mm piece of stripboard,
18 holes along and 8 across, with the XIAO on its pins at one end.</p>
<ol>
<li><b>The battery leads first.</b> The XIAO's battery pads (BAT+ and BAT−) are on its underside, which faces the
stripboard. Solder two short red and black leads to them before the XIAO goes on.</li>
<li><b>The XIAO</b> on its header pins at the board's end, its USB-C facing into the tub.</li>
<li><b>The MOSFET</b> lies flat at the other end, legs bent down into the board. 100 Ω from D2 to its gate,
100 k from its gate to GND, its source to GND.</li>
<li><b>The light:</b> {E.R_SET:g} Ω from BAT+ to two holes for the strip's lead; the strip's − goes to the
MOSFET's drain.</li>
<li><b>The cell's divider:</b> 1 MΩ from BAT+ to D0, 1 MΩ from D0 to GND, and 100 nF across the lower one.</li>
<li><b>The panel's divider:</b> 1 MΩ from the panel's + to D1, 220 kΩ from D1 to GND, and 100 nF across the
220 kΩ. The panel's + also goes to the charger's IN+, so bring a short lead from the charger.</li>
<li><b>Cut the strips</b> between the XIAO's two rows of pins and wherever the drawing has parts on one strip that
shouldn't meet. Check with a meter: BAT+ mustn't touch GND.</li>
<li>Drill the two holes for the posts, 2.2 mm.</li>
</ol>
<p class="note">The light runs straight from the cell: there's no boost converter, so the glow is a little brighter
on a full cell and dimmer near empty, about {f0(P['glow_lo'])} to {f0(P['glow_hi'])} mA. A bigger resistor dims it
and stretches the budget.</p>"""))

    S.append(("assemble", "Put the head together", f"""
{fig(E, "preview_inside.png", "Inside the tub", "Inside: the stripboard and the XIAO, the charger, the hood's two screws, the cell in its holder.")}
<ol>
<li><b>The hood.</b> Feed the strip's lead up through the tub's floor. Put a dab of silicone round the hole and on
the hood's plate, line the hood up under the tub and fit its two M3 × 10 screws from inside, down into the core's
inserts.</li>
<li><b>The charger</b> on foam tape at the front right, the <b>cell's holder</b> on foam tape between its stops at
the back. A cable tie round the holder keeps the cell in.</li>
<li><b>The stripboard</b> onto its posts with two M2 × 6 screws. Wire the strip's lead, the cell, and the charger's
BAT+ and BAT− to it.</li>
<li><b>The panel's lead</b> down through the lid's hole, to the charger's IN+ and IN− and the board's divider. Leave
enough slack to lift the lid off beside the tub.</li>
<li>A silica gel sachet in a corner.</li>
</ol>
<p class="note">Put the cell in last, <b>the right way round</b>. Then check the charger: in daylight with the panel
connected, its charge LED should light.</p>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>solar-stake.yaml</code> with
<code>packages/solar_stake.yaml</code> and <code>packages/solar_stake.h</code>. Put the planner's substitutions into
<code>solar-stake.yaml</code>, add a <code>solar_stake_api_key</code> to <code>secrets.yaml</code>, and flash it
over USB the first time: <code>esphome run solar-stake.yaml</code>. It's easiest before the stripboard goes in.</p>
<p>After a power-up or a reset it stays awake for five minutes, so Home Assistant can find it and you can add it. Then
it sleeps. In Home Assistant it shows:</p>
<ul>
<li><b>Light:</b> on through the glow. <b>Glow hours</b> and <b>Glow at dusk</b>: how long, and whether.</li>
<li><b>Battery</b> (volts), <b>Battery level</b> (%), <b>Battery low</b> (under 20 %), <b>Panel</b> (volts) and
<b>State</b>: day, glowing or night.</li>
<li><b>Stay awake:</b> for an update over the air. Turn it on, and it stays awake from its next report (every
{E.REPORT_H:g} h in the day, and at dusk and dawn). Turn it off after.</li>
</ul>
<p class="note">Between reports it shows as unavailable: that's normal for a battery device in ESPHome. A cell under
{E.LOW_V:g} V at dusk skips the glow, so a dull spell can't run it flat.</p>"""))

    S.append(("seal", "Seal it", f"""
<ol>
<li>Run the foam gasket round the tub's rim, over the corner posts' inner edges, ends butted at a long side.</li>
<li>Run a bead of neutral-cure silicone round the lid's lip and a thick one round the panel's lead hole. Bed the panel
into it, pressing it down evenly, and wipe off what squeezes out. Let it cure for a day.</li>
<li>Seal the panel's lead where it comes through the lid from underneath too.</li>
<li>Close the lid with its four M3 × 10 screws, snug: just enough to squash the gasket evenly.</li>
</ol>
<p class="note">Nothing here has been rain-tested. The lid's lip is open at its corners so rain runs off the panel
rather than pooling round it. The hood's screw holes and the strip's lead hole are under the hood, out of the rain,
but seal them anyway.</p>"""))

    S.append(("install", "Put it in the ground", f"""
{fig(E, "preview_stake.png", "The stake beside the path", "The stake: the head on its post, the spike in the bed.")}
<ol>
<li>Push the spike into the ground beside the path until its collar sits on the soil. In hard ground, open a hole
with a long screwdriver first; don't hammer on the collar.</li>
<li>Push the post into the spike's collar, then the head onto the post.</li>
<li>Drill the post 2.5 mm through the hole in the core's side and fit the M3 × 8 locking screw, so the head can't be
lifted off by accident.</li>
<li>Turn the head so the panel faces the open sky. It's flat, so it needn't face anywhere in particular.</li>
</ol>"""))

    S.append(("measure", "Check it and measure it", f"""
<ol>
<li><b>The first dusk.</b> The stake reports to Home Assistant at dusk with the State as glowing, and the light comes
on within half an hour of dark. Home Assistant shows the Panel's voltage: if it lights too early or too late for you,
change <code>dusk_v</code>.</li>
<li>It reports again when the glow ends, {E.GLOW_H:g} h later, and in the morning.</li>
<li><b>Measure the glow.</b> With the head on the bench, a meter on its mA range in series with the cell's +, and the
light on (switch it on in Home Assistant with Stay awake on): that's the XIAO and the glow together. Then let it
sleep while it's glowing: that's the glow alone, about {f0(P['glow_ma'])} mA.</li>
<li><b>Measure the sleep current</b> the same way in the day, on the µA range, with the panel covered: about
{f0(P['sleep_ua'])} µA. Much more means something's awake: the charger, or the light's MOSFET.</li>
<li>Put your figures into the planner. Watch the Battery over the first few weeks: it should come back up by each
afternoon.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.power_plan()
    S = steps(E, P)
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    glance = [
        (f"{E.PANEL_W:g} W", "6 V panel on the lid"),
        (f"≈{f0(P['lumens'])} lm", f"for {E.GLOW_H:g} h from dusk"),
        (f"{f0(P['nights'])} nights", "with no sun, estimated"),
        (f"≈{f0(P['sleep_ua'])} µA", "asleep"),
        ("18650", "one protected cell"),
        (f"{f0(E.HEAD_Z0 + E.TOP_Z + E.BED_T + E.PT)} mm", "tall above the ground"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "solar-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Solar path stake: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #9a5a1c; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #e6a55c; }} }}
:root[data-theme="dark"] {{ --accent: #e6a55c; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · solar path stake</div>
  <h1>Solar path stake: build guide</h1>
  <p class="lede">A path light with no cable to bury: a small panel on its lid charges one 18650 cell by day, and at
  dusk six warm-white LEDs glow under its hood for hours while the XIAO sleeps. Home Assistant sees the battery, the
  panel and the light through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Solar planner</a></div>
</header>
{fig(E, "preview_path.png", "Three solar stakes along a garden path", "Three stakes along a path, about 1.7 m apart.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/solar-stake/solar_stake.py</code> (a {E.PANEL['label']} panel, a {f0(E.POST_L)} mm
post). Ticks are kept in this browser only.</footer>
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
