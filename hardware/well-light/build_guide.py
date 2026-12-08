"""
Build guide for the well light: one page, from the aim planner to the first night.

The numbers come from well_light.py (the can, the seal, the aim and the sums) and bom.csv, and the pictures are its
out/preview_*.png renders, so render_previews() has to run first. well_light.py calls write() at the end of a full run;
this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python well_light.py   ->  ... out/well_build_guide.html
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
    """The run, the lead, the board, the lamp and the NTC."""
    W, H = 1000, 420
    T = 'stroke-width="2"'
    T3 = 'stroke-width="3"'
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The well light\'s wiring">']
    out.append(_blk(20, 40, 170, 90, "The yard's run", "12 V, 2-core", "a gel-filled tee"))
    out.append(_blk(330, 150, 250, 170, "V2 board", "MR16 build", "JP1 on 1-2 · Q1 fitted", cls="pcb"))
    out += [_w([(190, 70), (260, 70), (260, 190), (330, 190)], "p", T3), _t(268, 120, f"{E.LEAD_M:g} m lead", "lab xs mut", "start"),
            _w([(190, 105), (240, 105), (240, 230), (330, 230)], "g", T3),
            _t(338, 194, "J1 +", "lab xs inv", "start"), _t(338, 234, "J1 −", "lab xs inv", "start")]
    out.append(_blk(760, 60, 200, 90, "MR16 lamp", f"{E.LAMP_W:g} W, GU5.3", "in its socket"))
    out += [_w([(580, 180), (700, 180), (700, 90), (760, 90)], "p", T), _t(572, 184, "J2 LED+", "lab xs inv", "end"),
            _w([(580, 210), (720, 210), (720, 125), (760, 125)], "g", T), _t(572, 214, "J2 SW−", "lab xs inv", "end"),
            _t(712, 160, "Q1 switches the − side", "lab xs mut", "start")]
    out.append(_blk(760, 250, 200, 80, "NTC, 10k", "taped to the lamp's back"))
    out += [_w([(580, 280), (760, 280)], "d", T), _t(572, 284, "J3 (D1)", "lab xs inv", "end"),
            _w([(580, 300), (740, 300), (740, 310), (760, 310)], "g", T)]
    out.append(_blk(40, 260, 210, 90, "FPC antenna", "on the can's wall, at the top", "to the XIAO's U.FL"))
    out.append(_w([(250, 300), (330, 300)], "d", 'stroke-width="1.5" stroke-dasharray="4 3"'))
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
    g = E.glass_check()
    S = []
    S.append(("plan", "Plan it", f"""
<p>Measure how far the trunk is from where the well will go, and roughly how high the canopy starts and stops. Put
them, and your lamp, in the <a href="{esc(L['planner'])}">aim planner</a>. It gives the tilt that centres the beam in
the canopy, how much of it the beam fills and how bright it is there, the volts at the lamp, and how warm the can will
get.</p>
<p>The model's tree: {E.DIST / 1000:.2f} m out, its canopy from {E.CANOPY_B / 1000:.1f} to {E.CANOPY_T / 1000:.1f} m
up. A {E.LAMP_W:g} W, {E.BEAM:g}° MR16 tilted {E.TILT:g}° fills about {P['cover'] * 100:.0f} % of it and gives about
{P['lux']:.0f} lux under the canopy at {E.BRIGHT * 100:.0f} %.</p>
<p class="note">Put the well {E.DIST / 1000 - E.TRUNK_R / 1000:.1f} m or so out from the trunk, clear of the big roots.
Closer, the beam only grazes the bark; much further, the cradle can't tilt far enough to reach the canopy.</p>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_parts.png", "The well light's parts, apart", "From the top: the bezel, the gasket and the glass, the O-ring, the cradle and the lamp, the yoke, the board and the can.")}
{fig(E, "preview_section.png", "The well light cut in half, in the ground", "Cut in half: the glass on its O-ring, the lamp tilted in its cradle, the board on its posts, the gland in the floor, the gravel round it.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>well_light_pla_fit_check.3mf</code> holds a slice of the can's flange, the
bezel, the cradle and the yoke. Press two M4 inserts into the slice. Lay the O-ring in its groove and the glass on it,
then the gasket and the bezel, and screw it down: the bezel's skirt should stop on the flange with the glass held
firm. Push the lamp into the cradle up to its lip, and the cradle's pins into the yoke's arms.</li>
<li><b>Then ASA:</b> <code>well_light_asa_set.3mf</code>, two plates: the can, then the bezel, the cradle and the
yoke. The can is the seal, so the file prints it with four walls and six layers top and bottom.</li>
<li>No supports. The can prints upright, the bezel top face down, the cradle lip down, the yoke ring down.</li>
<li>Press in the heat-set inserts: six M4 in the flange, four M3 in the posts and three M3 in the ribs.</li>
</ol>
<p class="note">Before anything goes in, try the can for leaks: plug the gland's hole with a bolt and a rubber washer,
fill the can with water and leave it on newspaper overnight. Any wet spot means a porous wall; print it again with more
walls or hotter.</p>"""))

    S.append(("board", "Build the board", f"""
<div class="fig wide">{wiring_svg(E, P)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND and the switched side</span><span><i class="sw" style="background:var(--ndata)"></i>Signal</span></div></div>
{fig(E, "preview_board.png", "The board on its posts in the can", "The board on its four posts, the gland and the silica gel under it.")}
<ol>
<li>Build the V2 board for the MR16: with Q1 (the IRLZ44N, laid flat), R3 and R5, and JP1 on 1-2. The lamp goes
across J2's LED+ and SW−: Q1 switches its negative side, so D2 dims it.</li>
<li>Fit the 1/4 in gland in the can's floor, its locknut inside. Pass the lead up through it, leaving 150 mm inside,
and wire it to J1's plug: + to +.</li>
<li>Put the silica gel pack on the floor, then screw the board to its posts with four M3 × 6, J1 down.</li>
<li>Stick the FPC antenna to the can's wall near the top on the tree's side (the side the lamp will lean), and plug
its lead into the XIAO's U.FL socket.</li>
</ol>"""))

    S.append(("lamp", "The lamp, the cradle and the yoke", f"""
{fig(E, "preview_top.png", "The well from above, through the glass", "From above: the lamp in its cradle, tilted toward the tree, inside the bezel.")}
<ol>
<li>Try the lamp on the bench first: 12 V through a V2 board, or a plain PWM dimmer. Some MR16s dim smoothly; some
flicker, or only go on and off. Pick one that dims.</li>
<li>Push the lamp into the cradle until its rim is against the lip, and spring the retaining clip into the groove
behind it.</li>
<li>Tape the NTC to the lamp's back with aluminium tape, and push the socket onto its pins.</li>
<li>Screw the yoke's ring to the three ribs (three M3 × 8). Set the cradle's pins in its arms and put an M3 × 8 and a
washer into each pin, finger tight.</li>
<li>Tilt the cradle to {E.TILT:g}° (the planner's tilt) toward the antenna's side, which is the tree's, and tighten
the two screws. A printed angle gauge, or a phone's level app on the lamp's face, sets it.</li>
<li>The socket's leads to J2's LED+ and SW−, and the NTC's plug into J3.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>well-light.yaml</code> with
<code>packages/well.yaml</code>. Put in your latitude and longitude (to a degree is plenty) and the planner's
evening brightness, add a <code>well_light_api_key</code> to <code>secrets.yaml</code>, and flash it over USB before
the glass goes on: <code>esphome run well-light.yaml</code>.</p>
<p>In Home Assistant it shows:</p>
<ul>
<li><b>Light:</b> the lamp, dimmable.</li>
<li><b>Lamp temperature</b>, from the NTC, and <b>Heat limit</b>: the most the firmware lets it be just now.</li>
<li><b>Follow the evening:</b> on, the lamp fades up a little after sunset to the <b>Evening brightness</b>, and out
at <b>Lights off at</b>.</li>
</ul>
<p class="note">Leave it on at full on the bench, the can closed, for an hour, and watch the temperature. It's the only
way to know the can's real K a watt; put it in the planner.</p>"""))

    S.append(("seal", "Close it", f"""
<ol>
<li>Clean the flange's groove and the glass. A thin film of silicone grease on the O-ring, then lay it in the
groove.</li>
<li>Set the glass on it, centred, then the EPDM ring on the glass's edge.</li>
<li>The bezel over it, its screws' holes on the inserts. Six M4 × 12 button heads, tightened in a star, a little at a
time, until the skirt stops on the flange all the way round. They stop there: the gasket is then squeezed by a
quarter, and the O-ring by about {(1 - E.GROOVE_D / E.ORING_CS) * 100:.0f} %.</li>
<li><b>Leak test:</b> sink the closed light in a bucket of water, the cable's end out of it, for a day. Then open it
and look for water. Do this before it goes in the ground; it's the only test of the seal.</li>
</ol>
<p class="note">The glass is {2 * E.GLASS_R:.0f} × {E.GLASS_T:.0f} mm toughened. A heel on its middle (1 kN on a 25
mm circle) stresses it to about {g['stress']:.0f} MPa, under the {g['allow']:.0f} MPa it's good for. It isn't for
cars or for a ride-on mower's wheel.</p>"""))

    S.append(("dig", "Dig it in", f"""
{fig(E, "preview_garden.png", "The well light in the lawn, the tree beyond", f"In the lawn, {E.DIST / 1000:.2f} m from the trunk.")}
<ol>
<li>Dig a hole {2 * E.GRAVEL_R:.0f} mm across and {-E.GRAVEL_Z:.0f} mm deep where the planner put it. In clay, go
deeper and add more gravel: the water has to have somewhere to go.</li>
<li>Put {E.CAN_BOT - E.GRAVEL_Z:.0f} mm of gravel in the bottom and firm it.</li>
<li>Run the lead in a trench to the yard's run, at least 150 mm down, and join it to the run in gel-filled
connectors.</li>
<li>Stand the can on the gravel, the antenna toward the tree, its bezel {E.BEZ_TOP:.0f} mm above the lawn. Check the
lamp still points at the tree.</li>
<li>Fill round it with gravel to {E.LAWN_T:.0f} mm under the lawn, then soil and turf up to the bezel.</li>
</ol>"""))

    S.append(("check", "Check it", f"""
<ol>
<li>At dusk, turn it on from Home Assistant and look at the tree. Loosen the cradle's screws through the glass's
opening if the aim needs changing; that means taking the bezel off, so get it right on the bench.</li>
<li>Watch the lamp's temperature on the first warm night. If it reaches 60 °C, the heat limit starts to turn it down.</li>
<li>After the first heavy rain, look through the glass for drops on its underside. Mist that clears as it warms is
the can breathing; standing water means a leak.</li>
<li>Each spring, take the bezel off, change the silica gel, and look at the O-ring.</li>
</ol>
<p class="note">Nothing here has been rain-tested, nor left in standing water. The radio's reach from under the glass
is untested too: if the light drops off the mesh, a mains-powered Thread router nearby will help.</p>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.well_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (f"{E.LAMP_W:g} W MR16", f"≈{E.LAMP_LM:.0f} lm, {E.BEAM:g}°"),
        (f"Tilts {E.MAX_TILT:g}°", "toward the tree"),
        (f"≈{P['lux']:.0f} lux", f"under the canopy at {E.BRIGHT * 100:.0f} %"),
        ("Walk-over", f"{E.GLASS_T:.0f} mm toughened glass"),
        ("Heat cap", "from 60 °C on the lamp"),
        ("Dusk to 11 pm", "on its own clock"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "well-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Well light: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #5f7330; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #b5cc7a; }} }}
:root[data-theme="dark"] {{ --accent: #b5cc7a; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · well light</div>
  <h1>Well light: build guide</h1>
  <p class="lede">A light buried in the lawn, facing up, to light a tree from below. A printed can under walk-over
  glass, a 12 V MR16 that tilts toward the tree, and the V2 board, which dims it, watches its temperature and keeps a
  dusk schedule on its own clock. Home Assistant sees it through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Aim planner</a></div>
</header>
{fig(E, "preview_section.png", "The well light cut in half, in the ground", "The well light in its gravel, cut in half.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/well-light/well_light.py</code> (a tree {E.DIST:.0f} mm away, tilted {E.TILT:g}°).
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
