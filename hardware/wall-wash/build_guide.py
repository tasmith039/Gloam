"""
Build guide for the wall wash: one page, from the wash planner to the first evening.

The numbers come from wall_wash.py (the head, the bracket, the light's sums, the cable) and bom.csv, and the pictures
are its out/preview_*.png renders, so render_previews() has to run first. wall_wash.py calls write() at the end of a
full run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python wall_wash.py   ->  ... out/wall_wash_build_guide.html
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _dot, fig = eave.esc, eave._t, eave._w, eave._dot, eave.fig


def wiring_svg(E, P):
    """The box's board to the head's rings: three cores, and the 12 V run in."""
    W, H = 900, 300
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The wiring from the box to the head">']
    # the box
    out.append('<rect x="40" y="60" width="300" height="180" rx="10" class="blk"/>')
    out.append(_t(190, 52, "eave lights' box", "lab hd"))
    out.append('<rect x="70" y="90" width="170" height="120" rx="6" class="pcb"/>')
    out.append(_t(155, 110, "V2 board", "lab sm"))
    out.append(_t(155, 128, "JP1 at 2-3: 5 V", "lab xs"))
    out.append('<rect x="250" y="110" width="60" height="80" rx="4" class="blk"/>')
    out.append(_t(280, 104, "J2", "lab sm"))
    for k, (lab, kind) in enumerate((("GND", "g"), ("DATA", "d"), ("LED+", "p"))):
        y = 128 + 22 * k
        out.append(_t(258, y + 4, lab, "lab xs", "start"))
        out.append(_w([(310, y), (560, y), (600, 150)], kind, 'stroke-width="3"'))
    out.append(_t(450, 112, f"3-core, {E.CABLE_AWG} AWG, ≈{P['cable_m']:.1f} m", "lab sm"))
    out.append(_t(450, 214, f"{P['drop']:.2f} V lost at {P['amps']:.1f} A", "lab xs mut"))
    # the head
    out.append('<circle cx="680" cy="150" r="80" class="blk"/>')
    for r in (10, 25, 40, 56, 70):
        out.append(f'<circle cx="680" cy="150" r="{r}" fill="none" stroke="var(--ndata)" stroke-width="2" opacity="0.7"/>')
    out.append(_t(680, 254, "the head: five rings, 61 LEDs", "lab sm"))
    out.append(_t(600, 140, "gland", "lab xs mut", "end"))
    # the run
    out.append(_w([(120, 300), (120, 240)], "p", 'stroke-width="4"'))
    out.append(_w([(150, 300), (150, 240)], "g", 'stroke-width="4"'))
    out.append(_t(165, 280, "12 V run in, to J1", "lab xs", "start"))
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


def steps(E, P):
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    o = P["origin"]
    tilt_txt = "straight down" if E.TILT == -90 else f"{-(E.TILT + 90):.0f}° toward the wall"
    S = []
    S.append(("plan", "Plan it", f"""
<p>Open the <a href="{esc(L['planner'])}">wash planner</a> and put in the height, the arm and the tilt. It draws the
light on the wall, says how much of it reaches the wall, what the cable loses and what the screws carry, and gives the
ESPHome settings.</p>
<p>The default has the pivot {E.MOUNT_H / 1000:.1f} m up and the arm {f0(E.ARM_L)} mm, tipped {tilt_txt}. At
{f0(100 * E.BRIGHT)} % the rings give about {f0(P['lumens'])} lm. The wall gets <b>{P['e_max']:.0f} lux</b> at best,
just under the bracket, and over {E.WASH_LUX:g} lux from {P['z_lo']:.1f} to {P['z_hi']:.1f} m up:
{100 * P['wall_share']:.0f} % of the light lands on the wall.</p>
<h3>Where it goes</h3>
<ul class="check">
<li>On a wall with texture worth showing: brick, stone, rough render, boards. On smooth paint a wash just shows the
hot spot.</li>
<li>High, under the eaves: 2.4 m and up keeps it out of reach and lets the fan open out.</li>
<li>Where four screws find solid masonry or wood. Not into render over foam alone.</li>
<li>With room for the eave lights' box on the wall about {E.BOX_DZ / 1000:.1f} m below and to one side, and the 12 V
run within reach of it.</li>
</ul>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_section.png", "The head cut through its middle", "The head cut through: the cup on its posts, the rings, the collar, the glass under the bezel.")}
{fig(E, "preview_exploded.png", "The head's parts pulled apart along its axis", "The head's parts in the order they go together.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>wall_wash_pla_fit_check.3mf</code>. That's the fork end, the body's back end and
the knob. Put the back end's tab in the fork with the M6 bolt and the knob: it should click round a tooth at a time
and lock when the knob's tight. Try the gland and the vent in their holes, and a heat-set insert in a post.</li>
<li><b>Then ASA:</b> <code>wall_wash_asa_set.3mf</code>. Plate 1 is the body (back face down), V2's seat plate, bezel
and collar, and the knob. Print the collar in white if you can: it walls in the light. Plate 2 is the bracket, arm-top
down, with five walls and 40 % infill: it carries the head. No supports.</li>
</ol>"""))

    S.append(("cup", "Make the cup", """
<p>The cup is V2's, rings build, made the same way: 1 mm aluminium cut from V2's rings template and bent on V2's form,
both in V2's print file (plates 6 and 7). Its README has the steps. Here the cup screws to four posts instead of
riding on V2's rods, through the same four holes.</p>
<ol>
<li>Cut, drill and bend the cup as V2's README says. Take the burrs off every hole: the rings' wires go through
them.</li>
<li>Stick the five rings to the plate with thermal tape, each ring's pads over its hole.</li>
<li>Sleeve each ring's wires in heat-shrink where they pass the metal, and chain the rings behind the plate: centre
out, DOUT to DIN.</li>
</ol>"""))

    S.append(("head", "Build the head", f"""
<ol>
<li>Press the ten M3 heat-set inserts: six into the flange's corners, four into the posts' tops.</li>
<li>Fit the gland (the back's hole nearer the tab) and the vent (the other), their locknuts inside, tight.</li>
<li>Pass the 3-core cable in through the gland. Leave enough inside to reach the rings with the cup out of the head:
about 150 mm.</li>
<li>Solder the cores to the first ring's pads: the cable's 5 V to +5V, ground to GND, data to DIN. Seal each joint
with heat-shrink.</li>
<li>Tape a silica gel pack to the back wall between the gland and the vent.</li>
<li>Lower the cup in, flaps first, and screw it to the posts with four M3 × 6 and washers. The flaps spring out
against the walls: that's how the heat gets out.</li>
<li>Drop the white collar in on the cup.</li>
<li>Lay the gasket cord in the flange's groove, the O-ring in the seat plate's, the glass in its counterbore, and
screw the bezel down through the seat plate with V2's six M3 × 16. Snug, evenly, in a star.</li>
</ol>
<p class="note">The head is {E.BEZ_Z1:.0f} mm deep to the bezel's face, where V2 is {E.v2.BEZ_Z1:.0f}: there's no
board in it. About {E.HEAD_G} g.</p>"""))

    S.append(("box", "Set up the box", f"""
<div class="fig wide">{wiring_svg(E, P)}</div>
<p>The board is in the eave lights' controller box: build the box from <code>hardware/eave-lights</code> and the
board from <code>hardware/board-v2</code>, with these differences:</p>
<ul>
<li><b>JP1 at 2-3:</b> J2 gets the board's 5 V, for the rings. At 1-2 it gets 12 V and burns them out. Check it with a
meter before the rings go on.</li>
<li><b>No light-chain fuses or WAGO bus</b> are needed: the rings take their power from J2. The 12 V run comes in on
J1.</li>
<li>The head's cable comes in through a floor gland to J2: ground, data, LED+.</li>
</ul>"""))

    S.append(("mount", "Put it up", f"""
{fig(E, "preview_light.png", "The light on its bracket on the wall", "The bracket on the wall, the head hanging from the fork, the cable along the arm.")}
<ol>
<li>Bolt the head's tab into the fork: the M6 bolt's head in the fork's hex pocket, the knob on the other side. Set it
{tilt_txt}, and tighten.</li>
<li>Hold the bracket on the wall with the arm level, and mark the four holes. Drill and plug them for No. 10 screws:
7 mm in brick or block.</li>
<li>Screw it up with four 50 mm stainless countersunk screws. With a {f0(E.HAND_N)} N pull on the head, each top screw
carries about {f0(P['per_screw'])} N: a plugged screw in brick holds about {f0(E.PULL_N)}.</li>
<li>Put the eave lights' box on the wall {E.BOX_DZ / 1000:.1f} m under the pivot and to one side, its glands down.</li>
</ol>"""))

    S.append(("cable", "Run the cable", f"""
<ol>
<li><b>A drip loop first.</b> Out of the gland, let the cable hang below it before it comes back up to the arm. Rain
runs down the cable to the loop's bottom and drips off there, not into the gland.</li>
<li>Along the arm's top, held by two cable ties through the arm's tunnels, then down the wall beside the plate, clipped
every 300 mm or so.</li>
<li>Under the box and up into its floor gland: a second drip loop. About {P['cable_m']:.1f} m in all.</li>
<li>To J2: GND, DATA, LED+, as the head's end.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>wall-wash.yaml</code> with
<code>packages/wash.yaml</code>. Put in your latitude and longitude, the planner's evening brightness, and a
<code>wall_wash_api_key</code> in <code>secrets.yaml</code>. Flash it over USB the first time:
<code>esphome run wall-wash.yaml</code>.</p>
<ul>
<li><b>Light:</b> the rings, capped at {E.LED_W_CAP:g} W, with Colour drift, Candle and Pulse effects.</li>
<li><b>Evening brightness</b>, <b>Lights off at</b> and <b>Follow the evening</b>: on a little after sunset in a warm
white, off at the time you set, on the board's own clock.</li>
<li><b>Next sunset</b>, and the board's temperature and Thread diagnostics.</li>
</ul>"""))

    S.append(("look", "Look at it at night", f"""
{fig(E, "preview_house.png", "The wall wash on a brick house wall", "High on the wall under the eaves, the box lower down.")}
<ol>
<li>On the first dark evening, stand back and look at the wall. It should be brightest just under the light and fade
down: a fan of light with every brick's edge showing.</li>
<li>Too bright by the bracket? Tip it a tooth away from the wall. Too little on the wall? A tooth toward it.</li>
<li>Set the brightness by eye. A wash wants less than you'd think: the wall is the light, not the lamp.</li>
<li>After a month, look for water: open the bezel and check the glass's inside and the silica gel.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>. The box's and the board's own parts
are in the eave lights' and the board's BOMs.</p>"""))
    return S


def write(E, path):
    P = E.wash_plan()
    S = steps(E, P)
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    glance = [
        (f"{P['origin'][2] / 1000:.1f} m", "up the wall"),
        (f"{P['e_max']:.0f} lux", "on the wall at best"),
        (f"{100 * P['wall_share']:.0f} %", "of the light on the wall"),
        (f"≈{f0(P['lumens'])} lm", f"at {f0(100 * E.BRIGHT)} %"),
        (f"{E.BEZ_Z1:.0f} mm", "deep: V2's is 126"),
        ("V2's front", "cup and rings"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "wash-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Wall wash: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #a3602a; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #f0b86e; }} }}
:root[data-theme="dark"] {{ --accent: #f0b86e; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · wall wash</div>
  <h1>Wall wash: build guide</h1>
  <p class="lede">A wide, shallow light high on a house wall, hung out on a bracket and tipped back, so it washes the
  wall below with a fan of light that shows its texture. The head is Spotlight V2's front, cup and rings on a body half
  as deep; the board is in the eave lights' box lower on the wall.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Wash planner</a></div>
</header>
{fig(E, "preview_house.png", "The wall wash on a brick house wall", "High on the wall, washing the brick below.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/wall-wash/wall_wash.py</code> (the pivot {E.MOUNT_H / 1000:.1f} m up, the arm
{f0(E.ARM_L)} mm). Ticks are kept in this browser only.</footer>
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
