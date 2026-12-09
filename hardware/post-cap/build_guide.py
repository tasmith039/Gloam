"""
Build guide for the post cap light: one page, from the fence planner to the first evening.

The numbers come from post_cap.py (the cap, the chain's sums, the light) and bom.csv, and the pictures are its
out/preview_*.png renders, so render_previews() has to run first. post_cap.py calls write() at the end of a full run;
this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python post_cap.py   ->  ... out/post_cap_build_guide.html
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _dot, fig = eave.esc, eave._t, eave._w, eave._dot, eave.fig


def chain_svg(E):
    """One cap from above: the four downlights round the post, the lantern's bullet in the middle, and the order the
    data goes through them, from the link in to the link out."""
    W, H = 900, 420
    cx, cy, s = 330, 205, 1.55
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The order of the five bullets in a cap">']
    hw = E.W / 2 * s
    out.append(f'<rect x="{cx - hw}" y="{cy - hw}" width="{2 * hw}" height="{2 * hw}" rx="8" class="blk"/>')
    hp = E.POST / 2 * s
    out.append(f'<rect x="{cx - hp}" y="{cy - hp}" width="{2 * hp}" height="{2 * hp}" rx="3" class="pcb"/>')
    out.append(_t(cx, cy - hp + 16, f"post, {E.POST:.0f} mm", "lab xs mut"))
    pts = [(x, -y) for x, y in E.DOWN]                       # +Y (the path) down the page
    names = ["1 back", "2 right", "3 front", "4 left"]
    for (x, y), n in zip(pts, names):
        px, py = cx + x * s, cy + y * s
        out.append(f'<circle cx="{px}" cy="{py}" r="11" fill="var(--ndata)"/>')
        dx = 0 if x == 0 else (34 if x > 0 else -34)
        dy = 0 if y == 0 else (30 if y > 0 else -24)
        out.append(_t(px + dx, py + dy + 4, n, "lab sm", "middle"))
    out.append(f'<circle cx="{cx}" cy="{cy}" r="11" fill="var(--n12)"/>')
    out.append(_t(cx, cy + 30, "5 lantern, up", "lab sm"))
    route = [(cx - 40, cy - hw - 40), (cx - 10, cy - hp + 4)] + [(cx + x * s, cy + y * s) for x, y in pts] + \
            [(cx, cy), (cx + 30, cy - hp + 4), (cx + 40, cy - hw - 40)]
    out.append(_w(route, "d", 'stroke-dasharray="6 4"'))
    out.append(_t(cx - 48, cy - hw - 46, "link in", "lab xs", "end"))
    out.append(_t(cx + 48, cy - hw - 46, "link out", "lab xs", "start"))
    out.append(_t(cx, cy - hw - 14, "the back face: the cables come up here", "lab xs mut"))
    out.append(_t(cx, cy + hw + 26, "the front: the path", "lab xs mut"))
    x0 = 640
    for k, line in enumerate(["The data goes in at the link in,", "round the four downlights from the back,",
                              "up to the lantern, and out to the next", "cap. Each bullet's arrow points the",
                              "way the data goes."]):
        out.append(_t(x0, 150 + 22 * k, line, "lab sm", "start"))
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
    S = []
    S.append(("plan", "Plan it", f"""
<p>Open the <a href="{esc(L['planner'])}">fence planner</a> and put in your posts: how many, how far apart, how tall,
and the cable between them. It gives the volts at every cap, the power, the light on the path, what to buy, and the
ESPHome settings.</p>
<p>The default is {E.POSTS} {E.size_name()} posts {E.SPACING / 1000:.1f} m apart, {E.POST_H / 1000:.2f} m tall, on
18 AWG links: {P['pixels']} bullets, {P['watts']:.0f} W at full white, and <b>{P['v_min']:.2f} V</b> at the far cap,
{100 * P['drop']:.1f} % down. Each cap puts about {P['lux_foot']:.1f} lux at its post's foot.</p>
<h3>Before you start</h3>
<ul class="check">
<li>Measure a post. A 4×4 is 89 mm (3.5 in) on paper; treated posts swell and shrink. The skirt allows 1 mm a side.
For anything else, run <code>post_cap.py --post</code> with yours.</li>
<li>Decide which face is the back: the cables come up it. The side away from the path.</li>
<li>Pick where the eave lights' box goes: on the back of the fence near the first post, with the 12 V run or a
supply of its own beside it.</li>
</ul>"""))

    S.append(("print", "Print the parts", f"""
{fig(E, "preview_exploded.png", "A post cap taken apart", "Bottom to top: the base and its downlights, the riser, the lantern's bullet, the lantern and the roof, with the rods.")}
<ol>
<li><b>PLA fit check first:</b> <code>post_cap_pla_fit_check.3mf</code>. It's the base's back side, a corner of the riser's
deck and a corner of the lantern. Push a bullet into each hole: the spring clips should catch with a click. Put the base's
corner on your post: it should slide on without forcing. Stand the lantern's corner in the deck's groove.</li>
<li><b>Then ASA:</b> <code>post_cap_asa_set.3mf</code>, a plate each for the base, the riser and the roof in a dark
ASA, and one for the lantern in white or natural ASA. The lantern prints with three lines to a wall and a solid top:
it has to glow evenly. No supports anywhere.</li>
<li>Press an M3 insert into each of the base's four corners, from the plate's top.</li>
</ol>"""))

    S.append(("bullets", "Make up the bullets", f"""
<div class="fig wide">{chain_svg(E)}</div>
<ol>
<li>Cut a string of 50 into tens of five: cut the lead halfway between bullets. Ten caps a string.</li>
<li>On each five, solder a pigtail on each end: the female plug where the data comes in (the first bullet's arrow
points away from it), the male where it goes out. Adhesive-lined heat-shrink over each joint.</li>
<li>Try each five on the bench with the box before it goes up: a bad joint is easier to find now.</li>
</ol>
<p class="note">Keep the arrows straight: the data goes in at the link in, round the downlights from the back, up to
the lantern and out. Five bullets in the wrong order still light, but the Procession effect looks wrong.</p>"""))

    S.append(("base", "Fit the base", f"""
{fig(E, "preview_section.png", "A post cap cut in half", "Cut through the middle: the post's end grain under the plate, the downlights in the overhang, the riser, the lantern's bullet and the lantern.")}
<ol>
<li>Cut the post's top square and level. If it's been in the weather, let it dry.</li>
<li>Run the link cables up the post's back face. They go up the slot in the skirt, side by side.</li>
<li>Put a dab of exterior construction adhesive on the post's top, drop the base over it with the slot on the back,
the cables through the slot and the plate, and drive the two #8 screws into the end grain.</li>
<li>Push the four downlights up through their holes from underneath, domes down, the first one at the back, until
the clips catch.</li>
</ol>"""))

    S.append(("wire", "Wire the cap", f"""
<ol>
<li>Plug the link in into the five's female plug, and the five's male plug into the link out.</li>
<li>Lay the leads round inside the plate, over the bullets' tails, and the plugs at the back.</li>
<li>Push the fifth bullet down through the riser's deck from the top, dome up, until it clicks.</li>
<li>Lower the riser over the base, its corners over the inserts, the leads inside it.</li>
</ol>"""))

    S.append(("top", "The lantern and the roof", f"""
{fig(E, "preview_cap.png", "A finished post cap", "A cap on its post: the roof, the lantern between the rods, the riser and the base.")}
<ol>
<li>Screw the four M3 rods, {E.ROD_L} mm, into the inserts through the riser's corners. Lock each with two nuts
against each other while you turn it in, then take them off.</li>
<li>Stand the lantern in the deck's groove, then lower the roof onto the rods, the lantern's top in its pocket.</li>
<li>A washer and an acorn nut on each rod. Snug them down evenly, a little at a time: they clamp the lantern. Not
tight: it's thin.</li>
</ol>"""))

    S.append(("chain", "The chain and the box", f"""
{fig(E, "preview_fence.png", "A fence of post caps", "The fence: a cap on every post, the links along the top rail, the box on the back by the first post.")}
<ol>
<li>Between posts, run each link along the top of the top rail on cable clips, and up the next post's back face.</li>
<li>Build the eave lights' box as its own guide says, the V2 board in its bullets build. Its run-start cable goes to
the first cap's link in. If it's over 2 m, fit the board's R1 at 220 R.</li>
<li>If the planner wants the far end fed, run a 14 AWG pair from the box's spare feed to the last cap, and join its
12 V and ground to the last five's, not its data.</li>
<li>Fuse each feed at the box as the eave lights' box does.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>post-caps.yaml</code> with
<code>packages/postcap.yaml</code>. Put in the planner's lines (the posts, the bullets and the power cap) and a
<code>post_caps_api_key</code> in <code>secrets.yaml</code>, then flash it over USB the first time:
<code>esphome run post-caps.yaml</code>.</p>
<ul>
<li><b>Light:</b> the whole fence, with the eave lights' effects and three of its own: <b>Procession</b>,
<b>Lanterns only</b> and <b>Downlights only</b>.</li>
<li>The power cap keeps the fence under {P['watts']:.0f} W, whatever's set.</li>
</ul>"""))

    S.append(("look", "Look at it at night", f"""
<ol>
<li>On the first dark evening, walk the path. You should see the light on the path and the lanterns' glow, not the
bullets' domes: the shroud hides them past {E.SHADE_CUT:.0f}° off straight down.</li>
<li>Set a warm colour and a brightness by eye: a path light is less than you think.</li>
<li>Try the Procession effect, and set its speed to taste in the firmware (<code>procession_s</code>).</li>
<li>Look inside one cap after the first heavy rain: it should be damp at most, and drained.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>. The box's own parts are in the eave
lights' BOM.</p>"""))
    return S


def write(E, path):
    P = E.fence_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (E.size_name(), f"{E.POST:.0f} mm posts"),
        ("5 bullets", "a cap: 4 down, 1 up"),
        (f"{P['lux_foot']:.1f} lux", "at the post's foot"),
        (f"{P['w_post']:.1f} W", "a cap at full white"),
        (f"{P['v_min']:.1f} V", f"at the last of {E.POSTS}"),
        ("Not sealed", "it drains"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "post-cap-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Post cap light: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #8a5a2b; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #e0b07a; }} }}
:root[data-theme="dark"] {{ --accent: #e0b07a; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · post cap light</div>
  <h1>Post cap light: build guide</h1>
  <p class="lede">A lit cap for the posts of a fence, a deck's rail or a gate. Five of the eave lights' 12 V bullets
  light it: four under the overhang throw light down the post and onto the path, and one glows up into a translucent
  lantern. The caps chain from post to post on waterproof plugs, run by the eave lights' box.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Fence planner</a></div>
</header>
{fig(E, "preview_fence.png", "A fence with a lit cap on every post", "A cap on every post, chained along the top rail.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/post-cap/post_cap.py</code> (a {E.size_name()} post, {E.POSTS} posts
{E.SPACING / 1000:.1f} m apart). Ticks are kept in this browser only.</footer>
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
