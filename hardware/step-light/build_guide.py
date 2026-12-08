"""
Build guide for the step light: one page, from the planner to the first walk up the stair.

The numbers come from step_light.py (the stair, the chain's sums, the cables) and bom.csv, and the pictures are its
out/preview_*.png renders and the step board's own renders in board/out, so render_previews() and the board's build
have to run first. step_light.py calls write() at the end of a full run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python step_light.py   ->  ... out/step_build_guide.html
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
    """12 V in, the fuse, the V2 board, the chain from the top step down, and the two sensors on J4."""
    W, H = 1000, 520
    T = 'stroke-width="2"'
    T3 = 'stroke-width="3"'
    n = E.STEPS
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The step light\'s wiring">']
    out.append(_blk(20, 30, 150, 70, "12 V in", "the yard's run", "through a gland"))
    out += [f'<rect x="210" y="45" width="56" height="24" rx="5" class="blk"/>', _t(238, 62, "1 A", "lab xs"),
            _w([(170, 57), (210, 57)], "p", T3), _w([(266, 57), (300, 57), (300, 120)], "p", T3),
            _w([(170, 85), (190, 85), (190, 150), (230, 150)], "g", T3)]
    out.append(_blk(230, 120, 200, 170, "V2 board", "fitted for bullets", "JP1 on 1-2", cls="pcb"))
    out += [_t(300, 140, "J1", "lab xs inv"), _t(426, 165, "J2 LED+", "lab xs inv", "end"),
            _t(426, 195, "J2 DATA", "lab xs inv", "end"), _t(426, 225, "J2 GND", "lab xs inv", "end"),
            _t(236, 255, "J4 3V3 · GND", "lab xs inv", "start"), _t(236, 280, "J4 D8 · D9", "lab xs inv", "start")]
    # the chain: the top step first
    x0, y0 = 520, 40
    shown = min(n, 4)
    for k in range(shown):
        y = y0 + k * 110
        step = n - k
        label = f"Step {step}" + (" (top)" if k == 0 else " (bottom)" if step == 1 else "")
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
        out.append(_t(x0 + 100, y0 + shown * 110 + 4, f"… {n - shown} more, the same way, to step 1", "lab xs mut"))
    out.append(_t(x0 + 290, y0 + 90, f"jumpers {E.jumper_m():.1f} m", "lab xs mut", "start"))
    # the sensors
    out.append(_blk(40, 360, 170, 70, "Foot PIR", "AM312, on the newel", "out to D8"))
    out.append(_blk(250, 360, 170, 70, "Head PIR", "AM312, on the deck's post", "out to D9"))
    out += [_w([(125, 360), (125, 330), (300, 330), (300, 290)], "d", T),
            _w([(335, 360), (335, 300), (320, 300), (320, 290)], "d", T),
            _w([(60, 430), (60, 460), (390, 460), (390, 430)], "g", 'stroke-width="1.5" stroke-dasharray="4 3"'),
            _t(225, 478, "each also on J4's 3V3 and GND", "lab xs mut")]
    out.append("</svg>")
    return "".join(out)


def board_png(name, alt, cap):
    """One of the step board's own renders, from board/out, inlined."""
    path = os.path.join(HERE, "board", "out", name)
    data = base64.b64encode(open(path, "rb").read()).decode()
    return (f'<figure class="fig"><img src="data:image/png;base64,{data}" alt="{esc(alt)}" loading="lazy">'
            f"<figcaption>{esc(cap)}</figcaption></figure>")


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
    n = E.STEPS
    S = []
    S.append(("plan", "Plan it", f"""
<p>Count the risers, measure a rise and a run, and work out where the box will go under the deck. Put them in the
<a href="{esc(L['planner'])}">stair planner</a>. It gives the volts that reach each step, the power, the light on each
tread, the cables to cut, and the ESPHome settings.</p>
<p>The model's stair: {n} risers of {E.RISE:.0f} mm on {E.RUN:.0f} mm runs, the top one the deck's fascia. With
3-core {E.CABLE_AWG} AWG, {P['v_last']:.2f} V reaches the last step, leaving {P['head_min']:.2f} V across the
WS2811's outputs (they need {E.OUT_MIN_V} V). It takes {P['full_w']:.1f} W with every step full on.</p>
<p class="note">The chain starts at the top step, the nearest to the box, and runs down. Each light has an IN cable from
the step above (or the box) and an OUT cable to the step below; the bottom one's OUT is left off.</p>"""))

    S.append(("boards", "Get the step boards", f"""
<div class="two">{board_png("pcb-top.png", "The step board's front", "The front: ten 2835s, warm white above and below, amber in the middle; the wire pads across the top.")}
{board_png("pcb-bottom.png", "The step board's back", "The back (drawn from the front, so its text reads mirrored): the WS2811, the diode and the resistors.")}</div>
<ol>
<li><b>Order them.</b> Upload <code>board/out/step-board-gerbers.zip</code> to JLCPCB or PCBWay: 2 layers, 1.6 mm.
Order {n} and a spare or two. For an assembled order, fill the LCSC part numbers into
<code>board/out/bom-jlcpcb.csv</code> and upload it with <code>cpl-jlcpcb.csv</code>; check the parts' rotations in
the fab's preview.</li>
<li><b>Or solder them.</b> The parts are big enough for an iron with a fine tip and flux. The back first: U1 (the
WS2811, its dot by pin 1), D1 (its band towards the R1 side, as the silkscreen shows), the six resistors and C1. Then
the LEDs on the front, each with its big pad (the anode) on the + mark's side.</li>
<li><b>Test each one.</b> Wire it to the box's J2 on the bench (step 8 says how), flash the firmware, and set the
Steps light to red, then green, then blue: the amber string, then each warm-white string, should light.</li>
</ol>
<p class="note">Rev A is laid out and passes its design-rule check; it hasn't been made yet.</p>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_parts.png", "One light, taken apart", "One light, from the front: the visor and its screws, the face, the lens, the carrier, the board, the back cap and its O-ring.")}
{fig(E, "preview_section.png", "One light in a riser, cut in half", "In the riser, cut in half: the lens against the flange, the board on the carrier 7 mm behind it, the cap closing the tube.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>step_light_pla_fit_check.3mf</code>, one light, a pod and the gauge. Drill a
{E.HOLE_D:g} mm hole in an offcut of your riser board and try the face in it. Drop a lens into its seat, screw a board
to the carrier, and slide the carrier in, its key in the bore's slot. The back cap should push in firmly with its
O-ring on.</li>
<li><b>Then ASA:</b> <code>step_light_asa_set.3mf</code>, four plates: the box, the lid, {n} faces and visors,
then {n} carriers and back caps and the two pods.</li>
<li>No supports. The faces print face down, the visors base down, the pods back down. Keep the PLA gauge: it's a
tool.</li>
<li>Press the heat-set inserts into the box: eight round the rim, four in the board's standoffs.</li>
</ol>"""))

    S.append(("drill", "Drill the risers", f"""
{fig(E, "preview_gauge.png", "The drilling gauge", "The gauge: its lip goes up under the nosing; the centre hole marks the Forstner bit's spur, the two small ones the screws.")}
<ol>
<li>Mark the stair's middle on each riser with a pencil line, square to the nosing.</li>
<li>Hold the gauge on the riser, its lip up under the nosing and its notches on the line. Drill the 3 mm centre
pilot and the two 2 mm screw pilots through it.</li>
<li>Drill each hole with a {E.HOLE_D:g} mm (1-3/8 in) Forstner bit, from the front, its spur in the pilot. Back the
riser with a block or drill from both sides, so it doesn't splinter out the back.</li>
<li>The top light goes in the fascia: drill on through the rim joist behind it, so its cables can come out under the
deck.</li>
<li>Drill a 12 mm hole through the rim joist low down, under the top tread, for the jumper to the step below and the
foot sensor's lead.</li>
</ol>
<p class="note">The gauge puts each hole's centre {E.RISE - E.TREAD_T - E.LIGHT_Z:.0f} mm under the nosing, so every
light sits the same. On a riser shallower than {2 * E.FL_R + 30:.0f} mm, the flange won't fit.</p>"""))

    S.append(("cables", "Run the cables", f"""
{fig(E, "preview_under.png", "Under the deck", "Under the deck: the box on the rim joist's back, the feed going into the top light's hole, the jumper going back out through the low hole to the step below.")}
<ol>
<li>Cut the 3-core cable: a {E.feed_m():.1f} m feed, {n - 1} jumpers of {E.jumper_m():.1f} m, and the sensor leads
({E.cut_m(E.sensor_path('bottom')):.1f} m from the foot, {E.cut_m(E.sensor_path('top')):.1f} m from the head).</li>
<li>Push the feed from under the deck through the top light's hole, so it comes out of the fascia with 150 mm to
spare.</li>
<li>For each jumper: push one end out through the upper step's hole from behind, and the other out through the hole
below it. The top light's jumper goes out through its hole in the rim joist and back in through the low one.</li>
<li>Staple the cables to the back of the risers or the stringers clear of the treads' screws, with a little slack at
each light.</li>
</ol>"""))

    S.append(("assemble", "Make each light", f"""
<ol>
<li><b>The lens.</b> Run a thin bead of neutral-cure silicone round the flange's back, inside the bore, and press the
lens in. Wipe off what squeezes into the window.</li>
<li><b>The cables.</b> Feed both cables through the back cap's holes (IN through the left hole as you look at the
cap's back, OUT through the right), then the O-ring over the cap. Strip 5 mm, tin, and solder each core to its pad
from the board's back: IN + D − on the left, OUT − D + on the right (the silkscreen says which). The bottom light has
no OUT.</li>
<li><b>The carrier.</b> Screw the board to the carrier, LEDs facing away from the bosses, with the two M2 × 6 screws.
Slide the carrier into the bore, its key in the slot at the top, until it stops on the lens.</li>
<li><b>Close it.</b> Push the back cap into the tube's end, its O-ring in. Seal round the cables where they leave the
cap with silicone, or with adhesive heat-shrink over the cap's boss.</li>
</ol>
<p class="note">Do one light at a time, with the cables already in its riser: the cables can't be fed through a
finished light.</p>"""))

    S.append(("fit", "Fit the lights", f"""
{fig(E, "preview_step.png", "Two step lights in their risers", "In the risers: each flange on the face, the visor over its top half.")}
<ol>
<li>Push each light into its hole, easing the cables back as it goes. The flange sits on the riser's face.</li>
<li>Lay the visor over the flange's top half, its hood out, and drive the two #4 × 3/4 in screws through both into
the pilots.</li>
<li>Pull the slack back gently from behind and staple it.</li>
</ol>"""))

    S.append(("box", "Wire the box and the sensors", f"""
<div class="fig wide">{wiring_svg(E, P)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>data and sensors</span></div></div>
{fig(E, "preview_pod.png", "A sensor pod", "A sensor pod on a post: the PIR's dome under its brow, a screw through each ear.")}
<ol>
<li><b>The board.</b> Build the V2 board fitted for bullets (its README's "What to fit"): JP1 on 1-2, so J2 gives the
chain 12 V; the 1 A R-78E5.0-1.0 for U1. Screw it to its standoffs.</li>
<li><b>The glands.</b> 12 V in through the second entry, the feed through the third, the foot sensor's lead through
the fourth and the head sensor's through the fifth. The vent in the first, plugs in the rest.</li>
<li><b>12 V.</b> From the yard's run to the WAGO buses, then through the 1 A fuse to the board's J1. It goes either way
round.</li>
<li><b>The chain.</b> The feed to J2: + to LED+, D to DATA, − to GND.</li>
<li><b>The sensors.</b> Each lead's three cores to J4: VCC to 3V3, GND to GND, OUT to D8 (the foot) or D9 (the head).
Solder the other end to the AM312's pins, cover the joints in heat-shrink, glue the PIR in its pod with its dome
through the hole, and screw the pods to the posts, facing away from the stair, about {E.POD_Z:.0f} mm up.</li>
<li><b>Mount it.</b> Screw the box to the rim joist's back by its ears, glands down. The cord in the rim's groove,
and the lid on with its eight screws.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>step-light.yaml</code> with
<code>packages/stairs.yaml</code>. Put the planner's substitutions and your latitude and longitude into
<code>step-light.yaml</code>, add a <code>step_light_api_key</code> to <code>secrets.yaml</code>, and flash it over
USB before the lid goes on: <code>esphome run step-light.yaml</code>.</p>
<p>In Home Assistant it shows:</p>
<ul>
<li><b>Steps:</b> the whole stair as one light, running its <b>Stairs</b> effect. Pick another effect, or turn it
off, and the sweep stops until Stairs is picked again.</li>
<li><b>Foot of the stairs</b> and <b>Head of the stairs:</b> the two sensors.</li>
<li><b>Walking brightness</b>, <b>Night glow</b>, <b>Step delay</b> and <b>Stay on</b>, and the switches <b>Only
after dark</b> and <b>Glow after dark</b>.</li>
</ul>"""))

    S.append(("check", "Walk it", f"""
<ol>
<li>After dark, every step should glow amber. Walk up: the steps should light one after another ahead of you, stay on
while you're on the deck, and go out from the bottom {E.STAY_S:.0f} s after the head sensor last saw you. Walk down:
the same, the other way.</li>
<li>With every step full on (white, full brightness, from Home Assistant), read the volts across the bottom light's
IN + and − pads from behind. The planner's figure is {P['v_last']:.2f} V.</li>
<li>Look down the stair from the deck: the visors should hide the LEDs.</li>
<li>If a sensor fires on its own, from passing cars or a warm wall in the sun, turn its pod a little down.</li>
</ol>
<p class="note">Nothing here has been rain-tested. After the first heavy rain, take a light out and look inside it.</p>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>. "Each" rows are a light or a
board: multiply by the steps.</p>"""))
    return S


def write(E, path):
    P = E.chain_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (f"{E.STEPS} steps", f"a pixel each, from the top down"),
        (f"≈{P['lux_walk']:.0f} lux", f"on a tread at {E.WALK * 100:.0f} %"),
        ("Amber", "glow after dark"),
        (f"{P['full_w']:.1f} W", "every step full on"),
        ("Two PIRs", "the foot and the head"),
        (f"{E.HOLE_D:g} mm", "one hole a riser"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "step-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Step light: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #8a5a1e; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #e3a95c; }} }}
:root[data-theme="dark"] {{ --accent: #e3a95c; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · step light</div>
  <h1>Step light: build guide</h1>
  <p class="lede">A small round light in each riser of a deck stair, each one a pixel on a chain. PIR sensors at the
  foot and the head light the steps one after another the way you're walking, and after dark they glow amber. The
  controller is the V2 board in the eave lights' box, under the deck; Home Assistant sees it through ESPHome over
  Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Stair planner</a></div>
</header>
{fig(E, "preview_stair.png", "The deck stair with a light in each riser", "The stair: a light in each riser, the top one in the deck's fascia, a sensor pod on the newel post.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/step-light/step_light.py</code> ({E.STEPS} steps of {E.RISE:.0f} mm). Ticks are
kept in this browser only.</footer>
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
