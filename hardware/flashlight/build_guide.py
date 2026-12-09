"""
Build guide for the flashlight: one page for all three builds, from the torch planner to the first charge.

The numbers come from flashlight.py (torch_plan() for each emitter) and bom.csv, and the pictures are its
out/preview_*.png renders, so render_previews() has to run first. flashlight.py calls write() at the end of a full run.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python flashlight.py   ->  ... out/flashlight_build_guide.html
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _dot, fig = eave.esc, eave._t, eave._w, eave._dot, eave.fig


def wiring_svg(E):
    """The cell and its charger in the body; the JST; in the head, the XIAO, the divider, the button, the NTC, and
    the LED with its AMC7135s switched on their ground by the MOSFET."""
    W, H = 980, 470
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The flashlight wired">']
    # body
    out.append('<rect x="16" y="40" width="300" height="250" rx="14" class="blk" fill-opacity="0.35"/>')
    out.append(_t(166, 30, "the body", "lab sm mut"))
    out.append('<rect x="40" y="70" width="110" height="60" rx="6" class="pcb"/>')
    out.append(_t(95, 98, "TP4056", "lab sm inv"))
    out.append(_t(95, 116, "USB-C, protection", "lab xs inv"))
    out.append('<rect x="40" y="180" width="200" height="60" rx="26" class="blk"/>')
    out.append(_t(140, 215, "18650", "lab hd"))
    out.append(_w([(80, 130), (80, 180)], "p") + _w([(120, 130), (120, 160), (220, 160), (220, 180)], "g"))
    out.append(_t(60, 160, "B+", "lab xs", "end") + _t(228, 160, "B-", "lab xs", "start"))
    out.append(_w([(150, 85), (330, 85)], "p") + _w([(150, 110), (330, 110)], "g"))
    out.append(_t(240, 78, "OUT+", "lab xs") + _t(240, 126, "OUT-", "lab xs"))
    out.append('<rect x="330" y="70" width="26" height="56" rx="4" class="plug"/>')
    out.append(_t(343, 146, "JST-PH", "lab xs"))
    # head
    out.append('<rect x="370" y="20" width="594" height="430" rx="14" class="blk" fill-opacity="0.35"/>')
    out.append(_t(667, 14, "the head", "lab sm mut"))
    out.append(_w([(356, 85), (420, 85), (420, 60), (880, 60)], "p"))
    out.append(_w([(356, 110), (400, 110), (400, 420), (700, 420)], "g"))
    # XIAO
    out.append('<rect x="440" y="120" width="140" height="170" rx="8" class="pcb"/>')
    out.append(_t(510, 150, "XIAO", "lab hd inv"))
    out.append(_t(510, 168, "ESP32-C6", "lab xs inv"))
    for k, (pin, lab) in enumerate((("D0", "cell ÷ 2"), ("D1", "NTC"), ("D2", "button"), ("D3", "PWM"), ("D5", "NTC feed"))):
        y = 192 + 20 * k
        out.append(_t(450, y + 4, pin, "lab xs inv", "start") + _t(570, y + 4, lab, "lab xs inv", "end"))
    out.append(_w([(420, 60), (420, 140), (440, 140)], "p", 'stroke-width="2"'))
    out.append(_t(434, 132, "BAT+", "lab xs", "end"))
    # divider
    out.append(_w([(440, 196), (425, 196)], "d", 'stroke-width="2"'))
    out.append(_t(424, 186, "1M / 1M", "lab xs", "end"))
    # LED and driver
    out.append(f'<circle cx="880" cy="140" r="26" class="blk"/>')
    out.append(_t(880, 145, "LED", "lab sm"))
    out.append(_w([(880, 60), (880, 114)], "p"))
    for k in range(3):
        x = 790 + 40 * k
        out.append(f'<rect x="{x - 15}" y="210" width="30" height="40" rx="4" class="pcb"/>')
        out.append(_t(x, 234, "7135", "lab xs inv"))
        out.append(_w([(x, 210), (x, 190), (880, 190), (880, 166)], "p", 'stroke-width="2"'))
        out.append(_w([(x, 250), (x, 300), (790, 300)], "g", 'stroke-width="2"'))
    out.append(_t(830, 274, f"{E.CHIP_A * 3:.2f} A", "lab xs mut"))
    out.append('<rect x="700" y="300" width="70" height="80" rx="6" class="blk"/>')
    out.append(_t(735, 336, "IRLB", "lab sm"))
    out.append(_t(735, 352, "8721", "lab sm"))
    out.append(_w([(790, 300), (770, 320)], "g", 'stroke-width="2"'))
    out.append(_w([(735, 380), (735, 420)], "g"))
    out.append(_w([(580, 252), (650, 252), (650, 340), (700, 340)], "d", 'stroke-width="2"'))
    out.append(_t(655, 362, "gate", "lab xs mut", "start"))
    # button, NTC
    out.append('<rect x="460" y="330" width="60" height="40" rx="6" class="blk"/>')
    out.append(_t(490, 355, "button", "lab xs"))
    out.append(_w([(580, 232), (600, 232), (600, 350), (520, 350)], "d", 'stroke-width="2"'))
    out.append(f'<circle cx="930" cy="250" r="12" class="blk"/>')
    out.append(_t(930, 280, "NTC", "lab xs"))
    out.append(_w([(580, 212), (620, 212), (620, 100), (930, 100), (930, 238)], "d", 'stroke-width="2"'))
    out.append(_t(760, 94, "in the slug, beside the star", "lab xs mut"))
    out.append("</svg>")
    return "".join(out)


def bom_tables(E):
    rows = E.bom_rows()
    out = []
    for per, title in E.SECTIONS:
        sub = [r for r in rows if r["per"] == per]
        out.append(f"<h3>{title}</h3><div class=\"scroll\"><table><thead><tr><th>Item</th><th class=n>Qty</th>"
                   "<th>What to get</th><th class=n>≈ each</th><th>Notes</th></tr></thead><tbody>")
        for r in sub:
            usd = f"${r['approx_usd']}" if r["approx_usd"] else ""
            out.append(f"<tr><td>{esc(r['item'])}</td><td class=n>{esc(r['qty'])}</td><td>{esc(r['spec'])}"
                       f"<div class=mut>{esc(r['where'])}</div></td><td class=n>{usd}</td><td>{esc(r['notes'])}</td></tr>")
        out.append("</tbody></table></div>")
    return "".join(out)


def steps(E):
    L = E.LINKS
    P = {k: E.torch_plan(k) for k in E.EMITTERS}
    w, b, c = P["white"], P["uv365"], P["uv405"]
    S = []
    S.append(("plan", "Pick the build", f"""
<p>One body, one head, one board: the three builds differ only in the LED, its optic and the window. Open the
<a href="{esc(L['planner'])}">torch planner</a>, pick one, and it works out the run time, the heat and the light.</p>
<div class="scroll"><table><thead><tr><th>Build</th><th>LED</th><th class=n>Current</th><th>Light</th><th>Heat</th></tr></thead><tbody>
<tr><td>White</td><td>{esc(E.EMITTERS['white']['led'])}</td><td class=n>{w['i']:.2f} A</td><td>≈{w['lm']:.0f} lm, {w['cd']:.0f} cd</td><td>dims after {w['t_hot'] / 60:.0f} min, to {100 * w['cap']:.0f} %</td></tr>
<tr><td>Black light</td><td>{esc(E.EMITTERS['uv365']['led'])}</td><td class=n>{b['i']:.2f} A</td><td>≈{b['w_out'] * 1000:.0f} mW of 365 nm</td><td>dims after {b['t_hot'] / 60:.0f} min, to {100 * b['cap']:.0f} %</td></tr>
<tr><td>Cure light</td><td>{esc(E.EMITTERS['uv405']['led'])}</td><td class=n>{c['i']:.2f} A</td><td>≈{c['w_out'] * 1000:.0f} mW of 405 nm; {E.CURE_DOSE:g} mJ/cm² at {E.CURE_MM:g} mm in {c['cure_s']:.0f} s</td><td>dims after {c['t_hot'] / 60:.0f} min, to {100 * c['cap']:.0f} %</td></tr>
</tbody></table></div>
<p class="note">The LEDs' figures are typical, rounded from the makers' sheets. The first light's measurements are worth
more than these.</p>"""))

    S.append(("uv", "UV: eyes first", f"""
<ul class="check">
<li><b>Don't look into either UV build, and don't point them at faces or pets.</b> 365 nm barely shows, so the eye
doesn't blink or look away.</li>
<li>Wear UV-blocking glasses, orange or yellow, rated for 365–405 nm, when you use them for more than a moment.</li>
<li>The black light's beam is over {E.EYE_LIMIT:g} mW/cm² within {b['eye_m']:.1f} m of the front, the cure light's
within {c['eye_m']:.1f} m. That's ICNIRP's guide for UV-A on the eye over about a quarter of an hour.</li>
</ul>"""))

    S.append(("print", "Print the parts", f"""
{fig(E, "preview_print.png", "The printed parts as they print", "The body tail down, the head front down, the bezel and the button.")}
<ol>
<li><b>PLA fit check first:</b> <code>flashlight_pla_fit_check.3mf</code>. Twist the two halves of the joint
together a quarter turn with the O-ring on: firm, not stiff. Press the slug into the head's front, push the button
through its hole, and screw the bezel on.</li>
<li><b>Then PETG:</b> <code>flashlight_petg_set.3mf</code>. No supports. Dark PETG for the UV builds: a pale head
glows with stray UV.</li>
</ol>"""))

    S.append(("slug", "The slug and the LED", f"""
{fig(E, "preview_section.png", "The flashlight cut in half", "Cut in half: the cell and its charger in the body, the board in the head's bay, the slug, the star and the optic.")}
<ol>
<li>Cut a {E.SLUG_L:.0f} mm slice of {E.SLUG_D:.0f} mm aluminium bar. Face both ends flat. Drill two 2 mm holes
13 mm apart for the LED's wires, and a 2.4 mm hole 12 mm deep beside them for the NTC.</li>
<li>Glue the NTC in with thermal epoxy. Solder 60 mm of wire to the star's pads.</li>
<li>Paste the star on the slug, wires through the holes. Press the slug into the head's front till it sits on the lip.</li>
<li>The optic (or the reflector and the window) in front of it, the O-ring, then the bezel on three M2 screws into
inserts.</li>
</ol>"""))

    S.append(("board", "Build the board", f"""
<div class="fig wide">{wiring_svg(E)}</div>
<p>On a {E.BOARD[0]:.0f} × {E.BOARD[1]:.0f} mm piece of stripboard:</p>
<ul>
<li><b>On top:</b> the XIAO on short headers, its USB-C to the rear edge; the sealed switch at the front, on D2 with
1 MΩ to 3.3 V.</li>
<li><b>Underneath:</b> the IRLB8721 lying flat, its gate on D3 through 100 Ω with 100 kΩ to GND; the AMC7135s on
their adapters in parallel: their inputs on B+, their outputs together to the LED's -, their grounds to the MOSFET's
drain. The LED's + to B+.</li>
<li>The cell's divider: B+ → 1 MΩ → D0 → 1 MΩ → GND, 100 nF across the bottom. The NTC: D5 → 10 kΩ → D1 → NTC → GND.</li>
<li>B+ to the XIAO's BAT+ pad, GND to BAT-.</li>
</ul>
<p class="note">The black light uses two AMC7135s ({b['i']:.2f} A), the others three ({w['i']:.2f} A). Lift one leg
of a regulator to take it out.</p>"""))

    S.append(("body", "Wire the body", f"""
<ol>
<li>Solder the cell's tabs to the charger's B+ and B-, the charger at the tail end of the cell, its USB-C to the tail.</li>
<li>OUT+ and OUT- along the cell's side to the female JST-PH, which sits in the spigot's mouth.</li>
<li>Slide them into the body: the charger first, its USB-C into the tail's port.</li>
<li>Plug USB-C in: the charger's red LED means charging, blue (or green) full.</li>
</ol>"""))

    S.append(("close", "Close it up", f"""
{fig(E, "preview_exploded.png", "The flashlight exploded", "Exploded: the body with its cell, the head with its board, and the front.")}
<ol>
<li>Slide the board into the head's bay on its ledges, the switch under the button. Wire the LED's pair to it.</li>
<li>Flash it (next step) before the body goes on: the XIAO's USB-C faces the joint.</li>
<li>Grease the joint's O-ring, plug the JST in, push the body in with the lugs in the slots and turn it a quarter
turn.</li>
</ol>"""))

    S.append(("firmware", "Flash it", """
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>flashlight.yaml</code>,
<code>blacklight.yaml</code> or <code>cure-light.yaml</code>, each with <code>packages/torch.yaml</code>. Put an api
key in <code>secrets.yaml</code> and flash it over USB with the body off: <code>esphome run flashlight.yaml</code>.</p>
<ul>
<li><b>Press:</b> on or off. In the cure light, a press runs the cure timer (<b>Cure time</b> in Home Assistant).</li>
<li><b>Hold:</b> ramp, up one hold and down the next. <b>Double press:</b> flashes for the battery.</li>
<li>Home Assistant sees <b>Light</b>, <b>Battery</b>, <b>Battery level</b>, <b>Heat sink</b> and the brightness limit,
while it's awake. Off for ten minutes, it sleeps; a press wakes it.</li>
</ul>"""))

    S.append(("test", "Test it", f"""
{fig(E, "preview_front_" + E.EMITTER + ".png", "The head's front", "The front: the bezel, the optic or the window, the LED.")}
<ol>
<li>Measure the current at full with a meter in the cell's lead: about {w['i']:.2f} A ({b['i']:.2f} A for the black
light).</li>
<li>Run it at full and watch <b>Heat sink</b>: it should dim from {E.HOT_C:g} °C. If it's hot in the hand sooner,
lower <code>hot_c</code>.</li>
<li>Charge it to full and run it down once, to see the run time.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    S = steps(E)
    L = E.LINKS
    w = E.torch_plan("white")
    glance = [
        ("3 builds", "white, black light, cure"),
        (f"≈{w['lm']:.0f} lm", "white, CRI 95"),
        ("365 / 405 nm", "the UV builds"),
        ("One 18650", "USB-C at the tail"),
        ("One button", "no network needed"),
        (f"{E.FRONT_Z + E.BEZEL_T:.0f} mm", "long"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "flashlight-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Flashlight: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #2f6a8a; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #8cc8e6; }} }}
:root[data-theme="dark"] {{ --accent: #8cc8e6; }}
svg .inv {{ fill: #fff; }}
svg .plug {{ fill: var(--plug); }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · flashlight</div>
  <h1>Flashlight: build guide</h1>
  <p class="lede">A printed 18650 flashlight in three builds: a high-CRI white torch, a 365 nm black light and a 405 nm
  UV resin cure light. One button runs it with no network; Home Assistant sees its battery and its heat.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Torch planner</a></div>
</header>
{fig(E, "preview_light.png", "The flashlight", "The " + E.EMITTERS[E.EMITTER]["label"].lower() + " build.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/flashlight/flashlight.py</code>. Ticks are kept in this browser only.</footer>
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
