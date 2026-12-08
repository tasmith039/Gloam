"""
Build guide for the pond light: one page, from the pond planner to the first night.

The numbers come from pond_light.py (the cup, the base, the chain and the sums) and bom.csv, and the pictures are
its out/preview_*.png renders, so render_previews() has to run first. pond_light.py calls write() at the end of a full
run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python pond_light.py   ->  ... out/pond_build_guide.html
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
    """The supply, the box, the feed and the chain of step boards."""
    W, H = 1000, 380
    T = 'stroke-width="2"'
    T3 = 'stroke-width="3"'
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The pond lights\' wiring">']
    out.append(_blk(20, 30, 170, 80, "12 V supply", "safety isolating", "on an RCD (GFCI)"))
    out.append(_blk(240, 20, 220, 150, "V2 board", "bullet build", "JP1 on 1-2", cls="pcb"))
    out += [_w([(190, 60), (240, 60)], "p", T3), _w([(190, 90), (240, 90)], "g", T3),
            _t(248, 64, "J1 +", "lab xs inv", "start"), _t(248, 94, "J1 −", "lab xs inv", "start")]
    xs = [520, 690, 860]
    labels = ["Light 1", "Light 2", f"Light {E.LIGHTS}"]
    out.append(_t(448, 128, "J2", "lab xs inv", "end"))
    prev = 460
    for k, x in enumerate(xs):
        out.append(_blk(x - 60, 230, 120, 100, labels[k], "step board", "IN · OUT"))
        y = 250
        x0 = prev if k else 460
        bend = (x0 + x - 60) / 2
        for col, dy in (("p", 0), ("d", 20), ("g", 40)):
            pts = [(x0, 120 + dy), (x - 80 - (20 - dy), 120 + dy), (x - 80 - (20 - dy), y + dy), (x - 60, y + dy)] if k == 0 else \
                [(x0, y + dy), (x - 60, y + dy)]
            out.append(_w(pts, col, T))
        if k == 0:
            out.append(_t(bend + 40, 112, f"feed, {E.feed_m():.1f} m", "lab xs mut"))
        elif k == 1:
            out.append(_t((x0 + x - 60) / 2, 225, f"{E.jumper_m():.1f} m", "lab xs mut"))
        else:
            out.append(_t((x0 + x - 60) / 2, 225, "…", "lab hd mut"))
        prev = x + 60
    out.append(_t(500, 368, "Each board: + D − in on IN, the same out on OUT. 12 V and GND pass straight through; the data is made fresh.", "lab xs mut"))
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
    B = E.ballast()
    S = []
    S.append(("plan", "Plan it", f"""
<p>Find a shelf for the lights: flat, 200 to 400 mm down, near what you want to light. Measure the cable from where
the box will go, on a post on the bank, to the first light. Put them in the <a href="{esc(L['planner'])}">pond
planner</a> with how clear the water is: it gives how much light gets out of the water, the volts at each light, the
epoxy to mix, the washers, and the cables to cut.</p>
<p>The model's pond: {E.LIGHTS} lights {E.SPACING / 1000:g} m apart on a shelf {E.DEPTH:.0f} mm down, tilted
{E.TILT:g}° at a fountain's jet. In clear water about {P['through'] * 100:.0f} % of each light's
{P['lm_white']:.0f} lm gets out; in green water much less.</p>
<p class="note">These are glows: about 35 lm of warm white a light, enough to pick out a jet, a stone or a lily a metre
away at night, not to flood the pond.</p>"""))

    S.append(("safety", "Only 12 V in the water", """
<ul>
<li>The box and its 12 V supply stay on the bank, out of reach of the water. The supply is a <b>safety isolating</b>
one (it says so on its label), plugged into an outdoor socket with an <b>RCD</b> (a GFCI). Many pond pumps' safety
transformers have a spare 12 V outlet.</li>
<li>Turn the supply off before a hand goes in the pond, and before you lift a light out.</li>
<li>Where the rules ask for it (in the UK, Part P for a new outdoor circuit), have an electrician fit the socket.</li>
</ul>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_parts.png", "A pond light's parts, apart", "From the top: the epoxy, the board, the cup, the bolt, the fork and its screws, the washers and the base.")}
{fig(E, "preview_light.png", "A pond light, tilted on its knuckle", f"Put together, tilted {E.TILT:g}°.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>pond_light_pla_fit_check.3mf</code> holds a cup, a base and a fork. Press the
three M4 inserts into the base, stack the washers in its pocket, and screw the fork on. Bolt the cup between the
cheeks and try the tilt from upright to 60°. Screw a board to the cup's bosses.</li>
<li><b>Then ASA:</b> <code>pond_light_asa_set.3mf</code>: the box, the lid, then each pair of lights' parts. They
print <b>solid</b> (100 % infill, set in the file): any air left inside a part under water floats it.</li>
<li>No supports. The cups print rim up, the bases flat, the forks plate down.</li>
</ol>"""))

    S.append(("board", "The step boards", f"""
<div class="fig wide">{wiring_svg(E, P)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>Data</span></div></div>
<ol>
<li>The boards are the step light's: order them from <code>hardware/step-light/board</code>, one a light and a spare.
Check the LEDs' pads: on most 2835s the big pad is the anode.</li>
<li>Build the V2 board for bullets: JP1 on 1-2, so J2 gives the chain 12 V, and its 74HCT125 drives the data.</li>
</ol>"""))

    S.append(("cast", "Wire and cast each light", f"""
{fig(E, "preview_section.png", "A pond light cut in half on its shelf", "Cut in half: the board cast in the cup, the cables through its floor, the knuckle, the washers in the base.")}
<ol>
<li>Cut the cables to the planner's lengths. Pass each through its hole in the cup's floor from underneath, IN on the
left and OUT on the right (the tab toward you), with a piece of lined heat-shrink on it.</li>
<li>Strip the jacket back 40 mm inside the cup, so the resin seals round the cores' own insulation: water can wick
along under a jacket, never through solid resin. Solder the cores to the board's pads: + D − on IN from the box's
side, the same on OUT to the next light.</li>
<li>Screw the board to the cup's two bosses, LEDs up, with two M2 × 6. <b>Light every board from the box now</b>: once
the resin is in, nothing can be changed.</li>
<li>Shrink the heat-shrink over each cable where it leaves the cup's floor, and seal the holes from underneath with a
dab of the epoxy, thickened, or silicone. Let it set.</li>
<li>Stand the cups level, rims up. Mix the epoxy (about {P['resin_ml']:.0f} ml a light, a fifth over) slowly, and pour
it down the cup's side, not on the LEDs, to a millimetre under the rim: about {E.RESIN_OVER:.0f} mm over the LEDs. Burst
any bubbles with a warm air gun held well back. Leave it to cure as long as its maker says, then a day more.</li>
</ol>
<p class="note">Clear epoxies yellow in sunlight over the years. Under water and at night it matters less; a UV-stable
casting resin lasts longer.</p>"""))

    S.append(("assemble", "Put each light together", f"""
<ol>
<li>Stack {B['need']} washers on the base's post, in its pocket. With them it weighs about {B['wet_g']:.0f} g under water,
{B['air_g']:.0f} g in the air.</li>
<li>Screw the fork onto the base with three M4 × 10, over the washers.</li>
<li>Bolt the cup's tab between the fork's cheeks with the M5 × 30, a washer each side, and the wing nut. Set the tilt
and tighten it by hand.</li>
</ol>"""))

    S.append(("firmware", "Flash the box", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>pond-light.yaml</code> with
<code>packages/glow_chain.yaml</code> and <code>glow_ripple.yaml</code>. Put in the planner's substitutions (the
number of lights, the two levels and the ripple) and your latitude and longitude, add a
<code>pond_light_api_key</code> to <code>secrets.yaml</code>, and flash it over USB: <code>esphome run
pond-light.yaml</code>.</p>
<p>In Home Assistant it shows:</p>
<ul>
<li><b>White</b> and <b>Amber</b>: the whole pond, two lights.</li>
<li><b>Follow the evening:</b> on, White fades up to the <b>White brightness</b> a little after sunset, and at
<b>Lights off at</b> it fades out and Amber fades up to the <b>Amber glow</b> until dawn.</li>
<li><b>Ripple:</b> each light's level drifts a little, a moment behind the one before.</li>
</ul>"""))

    S.append(("place", "Put them in", f"""
{fig(E, "preview_pond.png", "The pond with its lights", f"{E.LIGHTS} lights on the shelf, the box on its post.")}
<ol>
<li>Set the post on the bank, half a metre or so back from the coping, and screw the box to its pond side, its glands
down.</li>
<li>Run the feed from the box down the post, across the bank in a shallow trench, under the coping and down the
liner to the shelf. Never through the liner.</li>
<li>Turn the supply off. Lower each light onto the shelf by its base, not its cable, and turn it to face what it
lights. Lay the jumpers along the shelf's back, against the liner.</li>
<li>Feed the chain's cable into the box through its gland, to J2: + D −. Turn the supply on.</li>
</ol>"""))

    S.append(("check", "Check it", f"""
<ol>
<li>At dusk, turn White on from Home Assistant and look from where you'll sit. Turn the supply off before you reach in
to change a tilt.</li>
<li>Watch the first evening's schedule: White at dusk, Amber at lights-off.</li>
<li>Every few months, lift the lights out (supply off) and wipe the faces: algae on them takes the light first.</li>
</ol>
<p class="note">Nothing here has been tested under water. How the epoxy, the ASA and the cable's jacket hold up over
years isn't known yet.</p>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.pond_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (f"{E.LIGHTS} lights", f"{E.DEPTH:.0f} mm down"),
        ("Cast solid", "the board in clear epoxy"),
        (f"≈{P['lm_white']:.0f} lm", "warm white each, and amber"),
        (f"Tilts to {E.MAX_TILT:.0f}°", "on a knuckle"),
        ("12 V only", "in the water, on an RCD"),
        ("Dusk to dawn", "on its own clock, with a ripple"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "pond-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pond light: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #2f6f7e; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #7cc3d2; }} }}
:root[data-theme="dark"] {{ --accent: #7cc3d2; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · pond light</div>
  <h1>Pond light: build guide</h1>
  <p class="lede">Small lights on a pond's shelf, under the water, shining up through it. The step light's board cast
  solid in clear epoxy in a printed cup, on a knuckle that tilts, on a base weighed down with stainless washers. They
  chain from the eave lights' box on a post on the bank, which keeps the schedule on its own clock. Only 12 V goes in
  the water. Home Assistant sees them through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Pond planner</a></div>
</header>
{fig(E, "preview_pond.png", "The pond with its lights", "The pond, the lights on their shelf, and the box on its post.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/pond-light/pond_light.py</code> ({E.LIGHTS} lights, {E.DEPTH:.0f} mm down, tilted {E.TILT:g}°).
Ticks are kept in this browser only.</footer>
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
