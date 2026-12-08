"""
Build guide for the paver light: one page, from the path planner to the first night.

The numbers come from paver_light.py (the brick, the seat, the chain and the sums) and bom.csv, and the pictures are
its out/preview_*.png renders, so render_previews() has to run first. paver_light.py calls write() at the end of a full
run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python paver_light.py   ->  ... out/paver_build_guide.html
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
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The paver lights\' wiring">']
    out.append(_blk(20, 30, 170, 80, "12 V in", "the yard's run", "or a 12 V supply"))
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
    S = []
    S.append(("plan", "Plan it", f"""
<p>Count the lights and pick their spacing: each takes one paver's place, so the spacing is a whole number of pavers.
Measure the cable from where the box will go to the first light. Put them in the
<a href="{esc(L['planner'])}">path planner</a>: it gives the volts at each light, the power, the stress a heel puts on
the glass, and the cables to cut.</p>
<p>The model's path: {E.LIGHTS} lights {E.SPACING / 1000:g} m apart in the second row of a
{E.PATH_W / 1000:.1f} m path of 200 × 100 × 60 mm pavers. The last light gets {P['v_last']:.2f} V with every light full
on, and they take {P['full_w']:.1f} W.</p>
<p class="note">The brick is made for 200 × 100 × 60 mm pavers laid with 2 mm joints. For other pavers, change
<code>PAVER</code> and <code>PITCH</code> in <code>paver_light.py</code> and run it again.</p>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_parts.png", "A paver light's parts, apart", "From the top: the bezel and its screws, the gasket, the glass, the O-ring, the opal disc, the carrier, the step board and the brick, the glands under it.")}
{fig(E, "preview_under.png", "A paver light from underneath", "From underneath: the cells and ribs, the cup and its two glands.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>paver_light_pla_fit_check.3mf</code> holds the middle of a brick, a bezel and
a carrier. Press four M3 inserts into the seat. Lay the O-ring in its groove and the glass on it, then the gasket and
the bezel, and screw it down: the bezel's top should end flush with the brick's, the glass held firm. Screw the
carrier to the ribs and try the opal disc in its recess.</li>
<li><b>Then ASA:</b> <code>paver_light_asa_set.3mf</code>: the box, the lid, the bricks two to a plate, then the
bezels and carriers. The bricks print with three walls, so the cup's wall is solid.</li>
<li>No supports. The bricks print upright, their top bridged over the cells; the bezels and carriers top face
down.</li>
<li>Press in the heat-set inserts: four M3 round each seat, and the eave box's own.</li>
</ol>
<p class="note">Try each cup for leaks before anything goes in: plug the glands' holes with bolts and rubber washers,
fill the cup with water and leave it on newspaper overnight. A wet spot means a porous wall; print it again hotter or
with more walls.</p>"""))

    S.append(("board", "The step boards", f"""
<div class="fig wide">{wiring_svg(E, P)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>Data</span></div></div>
<ol>
<li>The boards are the step light's: order them from <code>hardware/step-light/board</code> (its Gerbers and parts
list are in its <code>out/</code>), one a light and a spare. Check the LEDs' pads: on most 2835s the big pad is the
anode.</li>
<li>Try each board on the bench before it goes in: 12 V on IN, and a V2 board or any WS2811 tester on the data.</li>
<li>Build the V2 board for bullets: JP1 on 1-2, so J2 gives the chain 12 V, and its 74HCT125 drives the data.</li>
</ol>"""))

    S.append(("light", "Put a light together", f"""
{fig(E, "preview_section.png", "A paver light cut in half, in its sand", "Cut in half: the glass on its O-ring, the bezel flush with the top, the opal disc on the carrier, the board under it, a gland in the cup's floor, the sand under all of it.")}
<ol>
<li>Fit the two 1/4 in glands in the cup's floor, their locknuts inside. The left is IN, the right OUT (looking at the
brick with its long side toward you).</li>
<li>Cut the cables to the planner's lengths. Pass each up through its gland, leaving 120 mm inside, and solder them to
the board's pads: + D − on IN from the box's side, the same on OUT to the next light.</li>
<li>Screw the board to the carrier's bosses, LEDs up, with two M2 × 6. Set the opal disc in the carrier's recess.</li>
<li>Screw the carrier to the cup's three ribs with three M2 × 8, folding the cable ends under it. Tighten the glands.</li>
<li>Light it from the box before you close it.</li>
</ol>"""))

    S.append(("firmware", "Flash the box", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>paver-light.yaml</code> with
<code>packages/glow_chain.yaml</code>. Put in the planner's substitutions (the number of lights and the two levels) and
your latitude and longitude (to a degree is plenty), add a <code>paver_light_api_key</code> to
<code>secrets.yaml</code>, and flash it over USB: <code>esphome run paver-light.yaml</code>.</p>
<p>In Home Assistant it shows:</p>
<ul>
<li><b>White</b> and <b>Amber</b>: the whole path, two lights.</li>
<li><b>Follow the evening:</b> on, White fades up to the <b>White brightness</b> a little after sunset, and at
<b>Lights off at</b> it fades out and Amber fades up to the <b>Amber glow</b> until dawn.</li>
<li><b>Next sunset</b>, as the box works it out.</li>
</ul>"""))

    S.append(("seal", "Close each light", f"""
{fig(E, "preview_light.png", "A paver light in the path", "Closed, flush with the paving.")}
<ol>
<li>Clean the groove and the glass. A thin film of silicone grease on the O-ring, then lay it in the groove.</li>
<li>Set the glass on it, centred, then the EPDM ring on its edge.</li>
<li>The bezel over it, its holes on the inserts. Four M3 × 8 button heads, tightened in a cross, a little at a time,
until the bezel's skirt stops on the counterbore's floor all round. Then the gasket is squeezed by a quarter and the
O-ring by about {(1 - E.GROOVE_D / E.ORING_CS) * 100:.0f} %, and the bezel is flush.</li>
<li><b>Leak test:</b> sink the closed light in a bucket for a day, the cables' ends out of the water. Open it and look
for water. It's the only test of the seal.</li>
</ol>
<p class="note">The glass is {2 * E.GLASS_R:.0f} × {E.GLASS_T:.0f} mm toughened. A heel on its middle (1 kN on a 25 mm
circle) stresses it to about {P['stress']:.0f} MPa, under the {P['allow']:.0f} MPa it's good for. It's for feet, not
wheels.</p>"""))

    S.append(("lay", "Lay them", f"""
{fig(E, "preview_path.png", "The path with its lights", f"{E.LIGHTS} lights in the path, the box on the house wall.")}
<ol>
<li>A new path: lay the sub-base and screed the sand as usual. An old one: lift the pavers where the lights go, and a
strip along the row to reach the sub-base.</li>
<li>Cut a channel in the sub-base along the lights' row, about {-E.CONDUIT_Z - E.PAVER[2] - E.SAND_T + 20:.0f} mm under
the sand, and lay 20 mm conduit in it from the wall to the last light. At each light, cut the conduit and bring the
cables up through the sand to the glands.</li>
<li>Pull the feed and the jumpers through the conduit before the lights go in, the cables' ends up through the sand
at each light.</li>
<li>Set each light on the screeded sand in a paver's place, the cables in the glands, its top a few mm proud of the
pavers round it. Tap it down with a rubber mallet on a board until it's level with them; never on the glass.</li>
<li>Sand the joints. Don't run a plate compactor over the lights: go round them, with a board between the plate and any
paver next to one.</li>
<li>Run the feed up the wall to the box in conduit, and in through its chain gland.</li>
</ol>"""))

    S.append(("check", "Check it", f"""
<ol>
<li>Turn White on from Home Assistant and walk the path: every light should be the same warm white. A light that's
dimmer than the rest, or yellow, is short of volts; the planner says why.</li>
<li>Watch the first evening's schedule: White at dusk, Amber at lights-off.</li>
<li>After the first heavy rain, look at the glass: drops on its underside mean a leak. Mist that clears is the cup
breathing.</li>
<li>Each spring, sweep the joints and look at the bezels' screws.</li>
</ol>
<p class="note">Nothing here has been rain-tested, nor left in standing water. To lift a light, take its bezel off
and pull it up by the cup's rim with two hooks; its cables slide in the conduit.</p>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.path_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (f"{E.LIGHTS} lights", f"{E.SPACING / 1000:g} m apart"),
        ("A paver's place", "200 × 100 × 60 mm"),
        (f"≈{P['lm_white']:.0f} lm", "warm white each, and amber"),
        ("Walk-over", f"{E.GLASS_T:.0f} mm toughened glass"),
        (f"{P['full_w']:.1f} W", "every light full"),
        ("Dusk to dawn", "on its own clock"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "paver-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Paver light: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #9a4f2e; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #e39a72; }} }}
:root[data-theme="dark"] {{ --accent: #e39a72; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · paver light</div>
  <h1>Paver light: build guide</h1>
  <p class="lede">Lights that take a paver's place in a path. A printed brick the size of a paver, a sealed cup under
  flush toughened glass, and the step light's board in it: warm white of an evening, an amber glow late. They chain
  along the path from the eave lights' box on the house wall, which keeps the schedule on its own clock. Home Assistant
  sees them through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Path planner</a></div>
</header>
{fig(E, "preview_path.png", "The path with its lights", "The path, the lights and the box.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/paver-light/paver_light.py</code> ({E.LIGHTS} lights, {E.SPACING / 1000:g} m apart).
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
