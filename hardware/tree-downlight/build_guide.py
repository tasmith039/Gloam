"""
Build guide for the tree downlight: one page, from the moon planner to the first evening.

The numbers come from tree_downlight.py (the bracket, the light's sums, the straps) and bom.csv, and the pictures are
its out/preview_*.png renders, so render_previews() has to run first. tree_downlight.py calls write() at the end of a
full run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python tree_downlight.py   ->  ... out/downlight_build_guide.html
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _dot, fig = eave.esc, eave._t, eave._w, eave._dot, eave.fig


def strap_svg(E, P):
    """The saddle from above: the trunk, the pad, the saddle with its tunnel, and the strap round the tree."""
    W, H = 900, 380
    cx, cy, r = 330, 200, 140
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="A strap round the trunk through the saddle">']
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" class="blk"/>')
    out.append(_t(cx, cy + 4, f"trunk, {E.TRUNK_D:.0f} mm", "lab hd"))
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r + 10}" fill="none" stroke="var(--ndata)" stroke-width="4"/>')
    out.append(_t(cx - r - 18, cy - r + 10, "strap", "lab sm", "end"))
    out.append(f'<rect x="{cx + r + 6}" y="{cy - 60}" width="40" height="120" rx="6" class="pcb"/>')
    out.append(_t(cx + r + 26, cy - 70, "saddle", "lab sm"))
    out.append(f'<rect x="{cx + r + 1}" y="{cy - 64}" width="6" height="128" rx="2" fill="var(--ngnd)"/>')
    out.append(_t(cx + r - 4, cy + 84, "rubber pad", "lab xs mut", "end"))
    out.append(f'<rect x="{cx + r + 22}" y="{cy - 56}" width="7" height="112" rx="2" fill="var(--ndata)"/>')
    out.append(_t(cx + r + 58, cy + 4, "the strap goes through the tunnel", "lab xs", "start"))
    out.append(_w([(cx + r + 46, cy), (cx + r + 190, cy)], "p", 'stroke-width="6"'))
    out.append(f'<rect x="{cx + r + 190}" y="{cy - 22}" width="60" height="44" rx="6" class="blk"/>')
    out.append(_t(cx + r + 220, cy + 4, "fork", "lab sm"))
    out.append(_t(cx + r + 120, cy - 14, f"arm, {E.ARM_L:.0f} mm", "lab xs mut"))
    out.append(f'<rect x="{cx - r - 34}" y="{cy - 18}" width="22" height="36" rx="4" class="blk"/>')
    out.append(_t(cx - r - 40, cy + 34, "cam buckle", "lab xs mut", "end"))
    out.append(_t(cx, H - 18, f"About {P['strap_mm'] / 1000:.1f} m of strap each, and {P['tighter_mm_year']:.0f} mm tighter "
                              "every year the trunk grows", "lab xs mut"))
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
    S = []
    S.append(("plan", "Plan it", f"""
<p>Open the <a href="{esc(L['planner'])}">moon planner</a> and put in your tree, the height and the aim. It draws the
pool of light on the lawn, says how far out the snoot hides the glass, what the straps carry, and gives the ESPHome
settings.</p>
<p>The default is a {f0(E.TRUNK_D)} mm trunk with the pivot {E.MOUNT_H / 1000:.1f} m up, aimed
{E.TILT + 90:.0f}° out from straight down. At {f0(100 * E.BRIGHT)} % the rings give about {f0(P['lumens'])} lm: about
<b>{P['e_under']:.1f} lux</b> under the light and {P['area']:.0f} m² of lawn over {E.POOL_LUX:g} lux. A full moon is
about {E.MOON_LUX:g} lux.</p>
<h3>Where it goes</h3>
<ul class="check">
<li>High, with leafy branches between it and the lawn: they make the shadows. 5 m and up looks most like the moon.</li>
<li>On a trunk or a big upright limb at least 200 mm across, sound and alive. Not on a dead limb.</li>
<li>On the side of the tree you look at it from least: people see the pool, not the lamp.</li>
<li>With a ladder you can stand on safely, and someone to foot it. Working at height is the most dangerous part of
this light: if the tree needs a tall ladder, get a tree surgeon to hang it.</li>
</ul>"""))

    S.append(("head", "Build the V2 head", f"""
<p>The head is Spotlight V2 as it is, in its rings build: its own README has the whole build, and the board's has the
board. Two things differ here:</p>
<ul>
<li><b>Frosted glass.</b> The rings read as one soft glow, and the shadows come out softer.</li>
<li><b>The snoot takes the bezel's screws.</b> Use six M3 × {E.SCREW_L:.0f} in place of V2's × 16, through the snoot's
flange, the bezel and the seat plate into the inserts.</li>
</ul>
<p class="note">Pointing down, V2's gland and vent are at the top. The vent's membrane is made to face any way; the
drip loop in step 6 keeps the cable's water out of the gland. Check the gland's nut is tight.</p>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_bracket_print.png", "The bracket as it prints, arm-top down", "The bracket as it prints: on the arm's top and the saddle's top edge, the fork standing up.")}
{fig(E, "preview_snoot.png", "The snoot on V2's bezel", "The snoot on V2's bezel, held by the bezel's own screws.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>tree_downlight_pla_fit_check.3mf</code>. That's the fork end, a slice of the
saddle with one strap's tunnel, and the knob. Put V2's tab in the fork with the M6 bolt and the knob: it should click
round a tooth at a time and lock when the knob's tight. Thread a strap through the tunnel.</li>
<li><b>Then ASA:</b> <code>tree_downlight_asa_set.3mf</code>, the bracket, the snoot and the knob. Print the snoot in
black. No supports: the bracket prints arm-top down.</li>
<li>The bracket is printed denser than the rest (five walls, 40 %): it carries the head.</li>
</ol>"""))

    S.append(("ground", "Put it together on the ground", f"""
{fig(E, "preview_bracket.png", "The bracket on the trunk with its straps and pad", "The saddle on its pad, the straps through the tunnels, the knob on the fork.")}
<ol>
<li>Bolt the head's tab into the fork: the M6 bolt's head in the fork's hex pocket, the knob on the other side. Set
the aim, {E.TILT + 90:.0f}° out from down here, and tighten.</li>
<li>Thread both straps through the saddle's tunnels.</li>
<li>Cut the rubber pad 10 mm bigger than the saddle all round.</li>
<li>Wire the cable to V2's input plug, through its gland. Leave {P['cable_m']:.0f} m or so, to reach the foot of the
tree.</li>
<li>Try it all on the bench: power it, and add it to Home Assistant (step 7) before it goes up.</li>
</ol>"""))

    S.append(("hang", "Hang it", f"""
<div class="fig wide">{strap_svg(E, P)}</div>
<ol>
<li>Two people: one on the ladder, one footing it and handing things up. Take the head up already on the bracket.</li>
<li>Hold the pad against the trunk, the saddle on it, the arm level and pointing where the light should be.</li>
<li>Pass each strap round the trunk and through its cam buckle. Pull them firm, top one first: about
{f0(P['t_need'])} N each holds it with a margin of 3, and a firm pull on a buckle is several times that. Not a
ratchet: it's easy to crush the bark with one.</li>
<li>Check the arm is level and the head hangs clear of the bark and the branches near it.</li>
</ol>
<p class="note">The straps go round the tree; nothing goes into it. Let them out a notch every spring: the trunk's
girth grows about {f0(P['tighter_mm_year'])} mm a year at {E.GROWTH:g} mm on its diameter, and a strap left tight cuts
into the bark.</p>"""))

    S.append(("cable", "Run the cable", f"""
{fig(E, "preview_light.png", "The light hanging from its arm", "The head hanging from the fork, the cable in a drip loop under the gland, then along the arm.")}
<ol>
<li><b>The drip loop first.</b> Out of the gland, let the cable hang down below the gland before it comes back up to
the arm. Rain runs down the cable to the loop's bottom and drips off there, not into the gland.</li>
<li>Along the arm's top, held by two cable ties through the arm's tunnels.</li>
<li>Down the trunk on the side away from the path, held loosely every metre with a soft tree tie or a velcro strap.
Not cable ties round the trunk: they'd cut in as it grows.</li>
<li>At the foot, into a tee pod on the run.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>tree-downlight.yaml</code> with
<code>packages/moonlight.yaml</code>. Put in your latitude and longitude, the planner's evening brightness, and a
<code>tree_downlight_api_key</code> in <code>secrets.yaml</code>. Flash it over USB the first time, with the cartridge
out: <code>esphome run tree-downlight.yaml</code>.</p>
<ul>
<li><b>Light:</b> the rings, with the Breeze and Candle effects.</li>
<li><b>Evening brightness</b>, <b>Lights off at</b>, <b>Follow the evening</b> and <b>Breeze in the evening</b>: on a
little after sunset in a cool white, off at the time you set, on the board's own clock.</li>
<li><b>Next sunset</b>, and V2's own board temperature and Thread diagnostics.</li>
</ul>"""))

    S.append(("look", "Look at it at night", f"""
{fig(E, "preview_garden.png", "The garden with the downlight in the tree", "The tree from across the garden: the light high in it, aimed out over the bench.")}
<ol>
<li>On the first dark evening, walk round under the tree. You should see the pool and the shadows, not the glass:
from {P['hide_out']:.0f} m out, the snoot hides it. If it glares from where people sit, aim it straight down or
lengthen the snoot.</li>
<li>Set the brightness by eye: moonlight is less than you think. Most of the effect is the shadows.</li>
<li>Try the Breeze effect on a still night: the pool should stir, not flicker. Turn its depth down in the
firmware if it's too much.</li>
<li>Look at the straps after the first windy week, and every spring.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>. The head's own parts are in
Spotlight V2's BOM.</p>"""))
    return S


def write(E, path):
    P = E.moon_plan()
    S = steps(E, P)
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    glance = [
        (f"{P['origin'][2] / 1000:.1f} m", "up the tree"),
        (f"{P['e_under']:.1f} lux", "under it"),
        (f"{P['area']:.0f} m²", f"over {E.POOL_LUX:g} lux"),
        (f"≈{f0(P['lumens'])} lm", f"at {f0(100 * E.BRIGHT)} %"),
        ("2 straps", "nothing in the bark"),
        ("V2", "the head, as it is"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "downlight-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tree downlight: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #35598c; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #9fbbe8; }} }}
:root[data-theme="dark"] {{ --accent: #9fbbe8; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · tree downlight</div>
  <h1>Tree downlight: build guide</h1>
  <p class="lede">Spotlight V2, hung high in a tree and pointed down through the branches, so the lawn gets a soft pool
  of light with the leaves' shadows in it, as moonlight would. A printed bracket holds it out from the trunk on two
  straps: nothing goes into the bark. The board keeps a dusk schedule, and a Breeze effect stirs the pool.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Moon planner</a></div>
</header>
{fig(E, "preview_garden.png", "The tree downlight high in a tree over a bench", "High in the tree, aimed out over the bench.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/tree-downlight/tree_downlight.py</code> (a {f0(E.TRUNK_D)} mm trunk,
{E.MOUNT_H / 1000:.1f} m up). Ticks are kept in this browser only.</footer>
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
