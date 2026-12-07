"""
Build and install guide for the eave lights: one page, from planning the run to the first power-up.

The numbers come from eave_lights.py (the pitch, the gauge, the box, the print batch) and bom.csv, and the pictures
are its out/preview_*.png renders, so render_previews() has to run first. eave_lights.py calls write() at the end of a
full run; this file only lays the page out.

Run:   ../../.venv/bin/python eave_lights.py   ->  ... out/eave_build_guide.html
"""
import base64
import html
import math
import os
import sys

V2_BOARD = "../../board-v2/out/board_viewer.html"
COL = {"p": "var(--n12)", "g": "var(--ngnd)", "d": "var(--ndata)"}


def esc(s):
    return html.escape(str(s), quote=True)


def img(E, name, alt, cls="shot"):
    with open(os.path.join(E.OUT, name), "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode()
    return f'<img class="{cls}" src="data:image/png;base64,{b64}" alt="{esc(alt)}" loading="lazy">'


def fig(E, name, alt, caption):
    return f'<figure class="fig">{img(E, name, alt)}<figcaption>{caption}</figcaption></figure>'


# ----------------------------------------------------------------- diagrams
def _t(x, y, s, cls="lab", anchor="middle"):
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{esc(s)}</text>'


def _w(pts, kind, extra=""):
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    return f'<path d="{d}" class="w w{kind}" {extra}/>'


def _fuse(x, y, label):
    return (f'<rect x="{x - 9}" y="{y - 18}" width="18" height="36" rx="3" class="fuse"/>'
            f'<line x1="{x}" y1="{y - 18}" x2="{x}" y2="{y + 18}" class="fuse-link"/>'
            + _t(x + 16, y + 4, label, "lab sm", "start"))


def _dot(x, y):
    return f'<circle cx="{x}" cy="{y}" r="4.5" class="port"/>'


def wiring_svg(E):
    """The box: supply into two WAGO buses, a fuse to each output, the board's data to the run start."""
    W, H = 960, 500
    BUS_P, BUS_G = 80, 430
    X0 = 260
    cols = [("board", 410, "1 A"), ("run", 580, "run"), ("f1", 730, "feed 1"), ("f2", 870, "feed 2")]
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="Controller box wiring">']
    out.append(f'<rect x="215" y="28" width="735" height="452" rx="12" class="encl"/>')
    out.append(_t(934, 470, "Controller box", "lab hd mut", "end"))
    # the supply, outside
    out.append('<rect x="18" y="190" width="150" height="120" rx="8" class="blk"/>')
    out += [_t(93, 225, "12 V supply", "lab hd"), _t(93, 246, "Mean Well LPV / HLG", "lab sm"),
            _t(93, 264, "IP67, beside the box", "lab sm"), _t(93, 290, "mains: covered outlet", "lab sm mut")]
    out.append(_w([(168, 215), (X0, 215), (X0, BUS_P)], "p"))
    out.append(_w([(168, 285), (X0, 285), (X0, BUS_G)], "g"))
    out.append('<rect x="207" y="200" width="16" height="100" rx="4" class="gland"/>')
    out.append(_t(215, 322, "hole 2: 12 V in", "lab sm"))
    # the buses
    out.append(_w([(X0, BUS_P), (cols[-1][1] + 30, BUS_P)], "p", 'stroke-width="7"'))
    out.append(_w([(X0, BUS_G), (cols[-1][1] + 30, BUS_G)], "g", 'stroke-width="7"'))
    out.append(_t(X0 + 4, BUS_P - 16, "+12 V bus: WAGO 221-415, five ports", "lab sm", "start"))
    out.append(_t(X0 + 4, BUS_G + 30, "GND bus: WAGO 221-415, five ports", "lab sm", "start"))
    out += [_dot(X0, BUS_P), _dot(X0, BUS_G)]
    for key, x, fl in cols:
        out += [_dot(x, BUS_P), _dot(x, BUS_G)]
        out.append(_w([(x, BUS_P), (x, 200)], "p"))
        out.append(_fuse(x, 140, fl))
    # the board
    out.append('<rect x="345" y="200" width="135" height="110" rx="6" class="pcb"/>')
    out += [_t(412, 238, "V2 board", "lab hd inv"), _t(412, 256, "bullets build", "lab sm inv"),
            _t(398, 218, "J1 +", "lab xs inv", "end"), _t(398, 302, "J1 −", "lab xs inv", "end"),
            _t(474, 282, "J2 DATA", "lab xs inv", "end")]
    out.append(_w([(410, 310), (410, BUS_G)], "g"))
    # the run start
    out.append('<rect x="545" y="200" width="80" height="110" rx="6" class="blk"/>')
    out += [_t(585, 238, "Run start", "lab hd"), _t(585, 256, "3-core", "lab sm"), _t(585, 272, "hole 3", "lab sm mut")]
    out.append(_w([(480, 282), (545, 282)], "d"))
    out.append(_w([(580, 310), (580, BUS_G)], "g"))
    for x, g in ((730, 4), (870, 5)):
        out.append(f'<rect x="{x - 40}" y="200" width="80" height="110" rx="6" class="blk"/>')
        out += [_t(x, 238, f"Feed {g - 3}", "lab hd"), _t(x, 256, "2-core", "lab sm"), _t(x, 272, f"hole {g}", "lab sm mut")]
        out.append(_w([(x, 310), (x, BUS_G)], "g"))
    out.append(_t(585, 352, "to the first bullet", "lab sm mut"))
    out.append(_t(800, 352, "to string joints the planner picks", "lab sm mut"))
    out.append("</svg>")
    return "".join(out)


def run_svg(E):
    """A run: the box, the run-start lead, strings joined end to end, a feed at a joint."""
    W, H = 960, 250
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="One run with a power feed">']
    out.append('<rect x="18" y="80" width="96" height="70" rx="8" class="blk"/>')
    out += [_t(66, 112, "Box", "lab hd"), _t(66, 132, "on the wall", "lab sm mut")]
    y = 110
    strings = [(170, 410, "String 1"), (430, 670, "String 2"), (690, 930, "String 3")]
    out.append(_w([(114, 104), (170, 104)], "p"))
    out.append(_w([(114, 110), (170, 110)], "d"))
    out.append(_w([(114, 116), (170, 116)], "g"))
    out.append(_t(142, 92, "run start", "lab xs"))
    for k, (a, b, name) in enumerate(strings):
        out.append(f'<line x1="{a}" y1="{y}" x2="{b}" y2="{y}" class="cable"/>')
        n = 9
        for i in range(n):
            x = a + 14 + (b - a - 28) * i / (n - 1)
            out.append(f'<circle cx="{x:.1f}" cy="{y}" r="7" class="px"/>')
        out.append(_t((a + b) / 2, y - 22, name, "lab sm"))
        if k < len(strings) - 1:
            out.append(f'<rect x="{b - 2}" y="{y - 7}" width="24" height="14" rx="3" class="joint"/>')
    # a feed into the joint between strings 2 and 3
    jx = 680
    out.append(_w([(114, 140), (140, 140), (140, 200), (jx - 4, 200), (jx - 4, y + 9)], "p"))
    out.append(_w([(114, 146), (134, 146), (134, 206), (jx + 4, 206), (jx + 4, y + 9)], "g"))
    out.append(_t(400, 226, "Feed 1: 12 V and GND only, into a T at a string joint", "lab sm"))
    out.append(_t(jx + 14, 164, "T", "lab hd", "start"))
    out.append(_t(560, 46, "Data runs through every bullet in turn. Power can come in at any joint, so the far end", "lab sm mut"))
    out.append(_t(560, 64, "gets the same 12 V as the start, near enough.", "lab sm mut"))
    out.append("</svg>")
    return "".join(out)


def tee_svg(E):
    """A feed T: two pigtails spliced through, the feed's two cores joined in."""
    W, H = 960, 270
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="Power injection T">']
    rows = [("p", 70, "12 V"), ("d", 110, "DATA"), ("g", 150, "GND")]
    out.append('<rect x="40" y="48" width="74" height="124" rx="10" class="plug"/>')
    out.append('<rect x="846" y="48" width="74" height="124" rx="10" class="plug"/>')
    out += [_t(77, 196, "mates with string k's", "lab sm"), _t(77, 214, "out end", "lab sm"),
            _t(883, 196, "mates with string k+1's", "lab sm"), _t(883, 214, "in end", "lab sm")]
    for kind, yy, name in rows:
        out.append(_w([(114, yy), (846, yy)], kind))
        out.append(_t(130, yy - 8, name, "lab xs", "start"))
    for kind, yy, _ in rows:
        if kind != "d":
            out.append(f'<rect x="466" y="{yy - 9}" width="28" height="18" rx="4" class="splice"/>')
    out.append(_w([(480, 150), (480, 200), (530, 200), (530, 232)], "g"))
    out.append(_w([(480, 70), (480, 30), (640, 30), (640, 214), (550, 214), (550, 232)], "p"))
    out.append('<rect x="518" y="232" width="44" height="30" rx="5" class="gland"/>')
    out += [_t(574, 252, "feed cable from the box (2-core)", "lab sm", "start"),
            _t(290, 200, "adhesive heat-shrink over each splice,", "lab sm mut"),
            _t(290, 218, "then one big sleeve over the lot", "lab sm mut")]
    out.append("</svg>")
    return "".join(out)


# ----------------------------------------------------------------- the page
def bom_tables(E):
    rows = E.bom_rows()
    out = []
    for per, title in (("point", "Per light point"), ("controller", "Per controller"), ("run", "Per run"),
                       ("feed", "Per power feed")):
        sub = [r for r in rows if r["per"] == per]
        out.append(f"<h3>{title}</h3><div class=\"scroll\"><table><thead><tr><th>Item</th><th class=n>Qty</th>"
                   "<th>What to get</th><th class=n>≈ each</th><th>Notes</th></tr></thead><tbody>")
        for r in sub:
            usd = f"${r['approx_usd']}" if r["approx_usd"] else ""
            out.append(f"<tr><td>{esc(r['item'])}</td><td class=n>{esc(r['qty'])}</td><td>{esc(r['spec'])}"
                       f"<div class=mut>{esc(r['where'])}</div></td><td class=n>{usd}</td><td>{esc(r['notes'])}</td></tr>")
        out.append("</tbody></table></div>")
    return "".join(out)


def numbers(E):
    gauge = [p.bounding_box() for p in E.spacing_gauge()]
    gl = [b[3] - b[0] for b in gauge]
    bb = E.box_body().bounding_box()
    cap = E.bullet_cap().bounding_box()
    dome = E.bullet_dome().bounding_box() if hasattr(E, "bullet_dome") else cap
    return {
        "pitch": E.PITCH, "lead": E.PITCH + E.LEAD_SLACK, "clips": E.clips_per_span(), "gauge": gl,
        "cap_h": -cap[2], "hang": -min(cap[2], dome[2]), "box": (bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2] + E.LID_T),
        "cord": E.groove_len(), "batch": E.batch_count(), "fascia": E.FASCIA_IN, "guide_d": E.GAUGE_GUIDE_D,
        "g_base": E.grams(E.puck_base()), "g_cap": E.grams(E.bullet_cap()), "g_clip": E.grams(E.cable_clip()),
        "g_box": E.grams(E.box_body()) + E.grams(E.lid()),
    }


def steps(E, N):
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    clips = N["clips"]
    clip_txt = ("no clips: the caps are close enough to hold the cable" if clips == 0 else
                f"{clips} clip{'s' if clips > 1 else ''} in each span between caps")
    gauge_txt = " and ".join(f"{f0(g)}" for g in N["gauge"])
    entries = "".join(f"<li><b>{k + 1}.</b> {esc(e)}</li>" for k, e in enumerate(E.ENTRIES))
    S = []

    S.append(("plan", "Plan the runs", f"""
<p>Open the <a href="{esc(L['planner'])}">run planner</a> and put in each stretch of eave: its length, and whether it
carries on from the last one (round a corner, over the garage) or starts at its own box. Measure along the soffit
where the pucks go, {f0(N['fascia'])} mm in from the fascia, corner to corner.</p>
<ul>
<li><b>Pitch.</b> This build is drawn for {f0(N['pitch'])} mm between light points. Another pitch means rerunning
<code>eave_lights.py --pitch …</code>: the gauge, the clips and the print batch follow it. The strings' leads must be at
least {f0(N['lead'])} mm.</li>
<li><b>Where the box goes.</b> On the wall below the eave, near a covered outdoor outlet. Put in its drop to the
soffit and how far along the wall it is from the run's start: the planner sizes the run-start lead and says what R1
has to be.</li>
<li><b>What you get back:</b> strings and points per run, the supply, where each power feed joins and the fuse and
wire size for it, the voltage at every point, the ESPHome settings, and a shopping list.</li>
</ul>
<p class="note">One box handles the run start and two feeds. If the planner wants more, split the eave into two
controllers.</p>"""))

    S.append(("buy", "Get the parts", f"""
<p>Quantities per light point, per controller, per run and per power feed. The planner's shopping list adds them up
for your eaves. Prices are rough, in US dollars.</p>{bom_tables(E)}"""))

    S.append(("fit", "Print the fit check in PLA", f"""
<p><code>out/eave_lights_pla_fit_check.3mf</code>, three plates, PLA Basic. Try every fit before printing a run in ASA:
the bullets and the cable are the parts that vary from seller to seller.</p>
<div class="two">{fig(E, "preview_puck_exploded.png", "A puck pulled apart", "Base, cap and bullet. The base screws up; the cap slides on and clicks.")}
{fig(E, "preview_puck_section.png", "Section through a puck under the soffit", f"The cable bends over the bullet's tail and leaves through both end notches. The cap hangs {f0(N['cap_h'])} mm, the dome to {f0(N['hang'])} mm.")}</div>
<ul class="check">
<li>A bullet pushes up into the cap's 12 mm hole from below and its clips catch. If it's loose or won't go, change
<code>BUL_HOLE_D</code> and reprint.</li>
<li>Your string's cable lies in the end notches without being pinched. The model says {E.CABLE_D:.1f} mm: measure
yours and change <code>CABLE_D</code> if it's different.</li>
<li>A cap slides onto a base and clicks home. Too stiff: lower <code>DETENT_H</code>. Too loose: raise it.</li>
<li>A cable clip snaps over the cable and holds it.</li>
<li>The gauge's pieces push together, it slides onto a base and clicks, and its guide holes land {f0(N['pitch'])} mm
along.</li>
<li>The box: the inserts go in, the cord sits in the groove, the lid's plug drops into the opening and the eight
screws pull it down evenly.</li>
</ul>"""))

    S.append(("asa", "Print the pucks in ASA", f"""
<p><code>out/eave_lights_asa_batch.3mf</code> carries Bambu's ASA profile. Print with the door shut.</p>
<ul>
<li><b>Plate 1</b> is {N['batch']} pucks: a base, a cap and {clips} clip{'s' if clips != 1 else ''} each. Print it as
many times as the planner says.</li>
<li><b>Plates 2 and 3</b> are the box and its lid. Print them once for each controller.</li>
</ul>
<ul>
<li>Bases print soffit face down, caps floor down, clips on an end and the box on its back. The lid prints face
down. None needs supports.</li>
<li>About {N['g_base']:.1f} g a base, {N['g_cap']:.1f} g a cap, {N['g_clip']:.1f} g a clip and
{f0(N['g_box'])} g for the box and lid.</li>
<li>White or a colour close to the soffit's. The cap is all that shows from the street.</li>
<li>The gauge can stay PLA: it's a tool, not part of the house.</li>
</ul>"""))

    S.append(("board", "Build the controller board", f"""
<p>The <a href="{V2_BOARD}">Spotlight V2 board</a>, built as for bullets: JP1 linked 1-2, the R-78E regulator, and
J2 as a 3-pole block. Follow its own build guide, with one change: R1 depends on the data lead.</p>
<ul>
<li><b>First bullet within 2 m of the box:</b> R1 is the 680 Ω the board's BOM lists.</li>
<li><b>2 to 8 m:</b> fit 220 Ω, 0.6 W, in R1's place. D7 still protects the data line.</li>
<li><b>Further:</b> move the box closer, or put a spare bullet (a "null pixel") near the box to boost the data, and
start the count one later.</li>
<li>The NTC (J3) isn't needed here; leave it off or fit it and ignore it.</li>
</ul>"""))

    S.append(("box", "Build the box", f"""
<div class="two">{fig(E, "preview_box_open.png", "The controller box with its lid off", "Lid off: the board on its standoffs (left), the two WAGO buses and four fuse holders (right).")}
{fig(E, "preview_box_closed.png", "The controller box closed on the wall", f"{f0(N['box'][0])} × {f0(N['box'][1])} × {f0(N['box'][2])} mm with its lid. Glands and the vent face down.")}</div>
<ol>
<li><b>Inserts.</b> Twelve M3 heat-set inserts: eight round the rim, four in the board's standoffs. Set them square
with the iron at about 245 °C for ASA.</li>
<li><b>Floor.</b> The seven holes in the floor, left to right as you face the box on the wall:<ul class="tight">{entries}</ul>
Run a 1/4 in NPT tap through the gland holes if they're tight, and an M12 × 1.5 tap through the vent's.
Fit the vent, a gland in each hole you need, and plugs in the spare ones.</li>
<li><b>Cord.</b> Cut the 2 mm cord to {f0(N['cord'])} mm, press it into the rim's groove, and butt the ends
together at the bottom.</li>
<li><b>Buses and fuses.</b> The two WAGO 221-415s lie in the holder's pockets, levers out. The four fuse holders sit
between the rack's ribs, each with a zip tie.</li>
<li><b>Board.</b> Four M3 × 6 screws hold it on the standoffs, J2 toward the floor.</li>
</ol>"""))

    S.append(("wire", "Wire the box", f"""
<div class="fig wide">{wiring_svg(E)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>Data</span></div></div>
<ul>
<li><b>The supply</b> comes in through hole 2 into the first port of each bus. 16 AWG up to 100 W, 14 AWG above.</li>
<li><b>Each output has its own fuse</b> from the +12 V bus. The 1 A board fuse feeds J1's plug. The other three are
spliced onto the run start's and the feeds' 12 V cores. The planner gives each fuse's rating.</li>
<li><b>Only DATA comes off the board.</b> The run start's 12 V comes from its fuse and its GND from the GND bus, so
the run's current never goes through the board.</li>
<li><b>Feeds carry no data,</b> only 12 V and GND, 2-core cable sized by the planner.</li>
<li>Leave the fuses out for now. Leave a drip loop under every cable outside the box.</li>
</ul>"""))

    S.append(("firmware", "Load the firmware", f"""
<p>The eave controller runs ESPHome on its XIAO ESP32-C6, like the spotlights. It joins your Thread network through
its border router (a Gloam spotlight set up as one, or an Apple TV, HomePod mini, Nest hub or Home Assistant's ZBT-2),
so it needs no Wi-Fi of its own. The files are in the repository's <code>firmware/</code> folder:
<code>eave-lights.yaml</code> is the light, and <code>packages/eave.yaml</code> is the package it shares with any later
eave controller.</p>
<ol>
<li>Copy the planner's ESPHome settings into <code>eave-lights.yaml</code>: <code>pixel_count</code>,
<code>channel_watts</code>, <code>max_watts</code> and a partition for each stretch. For a second controller, copy it
to its own name.</li>
<li>Copy <code>secrets.example.yaml</code> to <code>secrets.yaml</code> and fill it in: the light's API key and your
Thread network's dataset. In Home Assistant: Settings → Devices &amp; services → Thread → Configure, then your network's
info.</li>
<li>Check it, then flash it over USB the first time:
<pre><code>esphome config eave-lights.yaml
esphome run eave-lights.yaml</code></pre>
Or add it to the ESPHome dashboard (Home Assistant's ESPHome Device Builder) and use Install there. After that it
updates over Thread.</li>
<li><code>max_watts</code> caps the total brightness so the supply never runs past its rating. The planner sets it
from the supply and its headroom.</li>
</ol>"""))

    S.append(("mount-box", "Mount the box and supply", f"""
<ul>
<li>On the wall under the eave, glands down, out of the rain's path. Two #8 screws through each ear, and the
supply's own tabs beside it.</li>
<li>The supply plugs into a covered outdoor outlet (GFCI). If the mains side needs anything more than a plug, get an
electrician.</li>
<li>Bring the run-start lead and the feeds up the wall to the soffit in a neat bundle, clipped every 300 mm or so. Each
one gets a drip loop below its gland.</li>
</ul>"""))

    S.append(("bases", "Fix the bases with the gauge", f"""
{fig(E, "preview_gauge.png", "The spacing gauge on a base", f"The gauge on the last base: drill through its two guides for the next one, {f0(N['pitch'])} mm along. {len(N['gauge'])} pieces, {gauge_txt} mm, joined with dovetails.")}
<ol>
<li><b>Mark the line.</b> Snap a chalk line {f0(N['fascia'])} mm in from the fascia, along the whole run. The bases'
screws go on it.</li>
<li><b>All the bases point the same way.</b> The end with the two little bumps faces along the run, away from the
start. The caps slide on from the start side.</li>
<li><b>The first base</b> goes where the run starts. Two #6 stainless screws, into wood: the soffit's nailer, a
batten, or solid wood. Not bare vinyl or aluminium.</li>
<li><b>Each next base:</b> slide the gauge onto the last base from the far side, back toward the start, until it
clicks. Line its V notches up with the chalk. Drill the two pilot holes through its guides ({N['guide_d']:.1f} mm
guides; a 3/32 in bit in softwood), take the gauge off, and screw the next base up.</li>
<li>At a corner or a gap, start a new line and a new first base. The planner's jumper length covers the cable
between.</li>
</ol>"""))

    S.append(("hang", "Fit the bullets and caps", f"""
{fig(E, "preview_puck.png", "Pucks under the soffit with the cable between them", f"Caps on their bases, the cable clipped to the soffit between them: {clip_txt}.")}
<ol>
<li><b>On the ground,</b> push each bullet up into a cap from below, dome down, until its clips catch. Bend its leads
up over the tail and out through the two end notches.</li>
<li><b>Start at the run's start.</b> Slide the first cap onto its base, moving it along the run, until it clicks
home. Then the next one, and so on. The lead between two caps should lie flat against the soffit, not hang.</li>
<li><b>Clip the cable</b> between caps: {clip_txt}, with one #6 × 3/4 in screw each.</li>
<li><b>Joints between strings</b> land between two caps. Push the pigtails together hard, so the seal seats, and clip
both sides of the joint.</li>
<li><b>The last bullet's tail:</b> leave its pigtail capped, or cut it and seal the end with adhesive heat-shrink.</li>
</ol>"""))

    S.append(("feeds", "Add the power feeds", f"""
<div class="fig wide">{run_svg(E)}</div>
<div class="fig wide">{tee_svg(E)}</div>
<ul>
<li>The planner picks which string joints get a feed. Each one is a T made from a male and a female pigtail, spliced
straight through, with the feed's 12 V and GND spliced into those two cores. Data goes straight through.</li>
<li>Seal each splice with adhesive heat-shrink, then the whole T in a larger sleeve. Clip it to the soffit beside
the joint.</li>
<li>Run the feed cable back to the box along the soffit and down the wall with the others. Its fuse goes in that
feed's holder.</li>
</ul>"""))

    S.append(("power", "Power up and test", f"""
<ol>
<li><b>No fuses in yet.</b> Plug the supply in and measure the bus: 12.0 to 12.4 V. On an HLG, set it with the
adjuster.</li>
<li><b>Fit the board's 1 A fuse.</b> The controller starts, joins Thread and shows up in Home Assistant as Eave
Lights.</li>
<li><b>Fit the run-start fuse.</b> Turn it on dim white. Every bullet should light, in order from the start. If
they're dark or flickering from the first one on, check the data wire, R1 and that the run's GND is on the bus.</li>
<li><b>Colours.</b> Run the Holiday wipe effect. If red and green are swapped, change <code>pixel_colors</code> in the
light's file (GRB, BRG and so on) and update it.</li>
<li><b>Fit the feed fuses.</b> Turn everything up to full white for a few minutes. Measure the voltage at the far end
of each stretch, and check it's no lower than the planner's figure. Feel the splices and fuse holders: warm is fine,
hot isn't.</li>
<li><b>Close the lid.</b> The cord stays in its groove. Tighten the eight screws in a cross pattern until the lid
stops on its plug.</li>
</ol>"""))

    S.append(("later", "Later: the RGBW puck board", f"""
{fig(E, "preview_rgbw_puck_section.png", "The RGBW cap on a base", "The RGBW cap: the same base, a 14 mm deep cap and a printed diffuser.")}
<p>The bases stay up. When the RGBW board exists, its low cap slides onto the same bases. Pick the RGBW type in the
planner for its power and feeds, and switch the firmware's channel colours to RGBW. A 24 V version (WS2814) halves the
current, so it needs fewer feeds. It needs a 24 V supply and the V2 board's input range checked first.</p>"""))
    return S


CSS = """
:root {
  --bg: #f3f4f5; --surface: #ffffff; --fg: #1a1d21; --muted: #5b636d; --rule: #d9dde2; --accent: #a8740c;
  --n12: #d8392b; --ngnd: #1f2226; --ndata: #e9b81f; --pcb: #1f5a3a; --plug: #3a3f45;
  --font: "IBM Plex Sans", "Helvetica Neue", Arial, sans-serif;
  --cond: "IBM Plex Sans Condensed", "Arial Narrow", Arial, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg: #111315; --surface: #1a1d20; --fg: #e6e8eb; --muted: #9aa3ad; --rule: #2d3237; --accent: #e0a93a;
  --n12: #ef5a4a; --ngnd: #c3c9d0; --ndata: #f2c93f; --pcb: #24704a; --plug: #4a5058; color-scheme: dark; } }
:root[data-theme="dark"] {
  --bg: #111315; --surface: #1a1d20; --fg: #e6e8eb; --muted: #9aa3ad; --rule: #2d3237; --accent: #e0a93a;
  --n12: #ef5a4a; --ngnd: #c3c9d0; --ndata: #f2c93f; --pcb: #24704a; --plug: #4a5058; color-scheme: dark; }
* { box-sizing: border-box; }
body { background: var(--bg); color: var(--fg); font: 15px/1.6 var(--font); margin: 0; }
.wrap { max-width: 1080px; margin: 0 auto; padding-block: 28px 72px;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
header { display: grid; gap: 8px; margin-bottom: 20px; }
.eyebrow { font: 600 12px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }
h1 { font: 700 clamp(28px, 4vw, 40px)/1.05 var(--cond); margin: 0; text-wrap: balance; letter-spacing: -.01em; }
h2 { font: 700 23px/1.2 var(--cond); margin: 0; letter-spacing: .005em; }
h3 { font: 600 15px/1.3 var(--font); margin: 18px 0 8px; }
.lede { max-width: 70ch; color: var(--muted); margin: 0; }
a { color: var(--accent); }
.links { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px; }
.links a { font: 600 13px/1 var(--font); text-decoration: none; border: 1px solid var(--rule); background: var(--surface);
  padding: 9px 12px; border-radius: 8px; }
.glance { display: grid; gap: 10px; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); margin: 18px 0 8px; }
.glance div { background: var(--surface); border: 1px solid var(--rule); border-radius: 8px; padding: 10px 12px; }
.glance b { display: block; font: 700 20px/1.2 var(--cond); font-variant-numeric: tabular-nums; }
.glance span { color: var(--muted); font-size: 13px; }
.layout { display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 28px; align-items: start; margin-top: 22px; }
@media (max-width: 860px) { .layout { grid-template-columns: minmax(0, 1fr); } nav.toc { position: static; } }
nav.toc { position: sticky; top: 14px; background: var(--surface); border: 1px solid var(--rule); border-radius: 10px;
  padding: 10px 6px; }
nav.toc ol { list-style: none; margin: 0; padding: 0; counter-reset: s; }
nav.toc li { counter-increment: s; }
nav.toc a { display: flex; gap: 8px; align-items: baseline; padding: 5px 8px; border-radius: 6px; color: var(--fg);
  text-decoration: none; font-size: 14px; }
nav.toc a::before { content: counter(s); font: 600 12px/1 var(--mono); color: var(--muted); min-width: 1.4em; }
nav.toc a.done { color: var(--muted); text-decoration: line-through; }
nav.toc a:hover { background: var(--bg); }
nav.toc .prog { font: 600 12px/1 var(--mono); color: var(--muted); padding: 8px 8px 4px; }
section.step { background: var(--surface); border: 1px solid var(--rule); border-radius: 12px; padding: 18px 20px 14px;
  margin-bottom: 16px; scroll-margin-top: 14px; }
.step-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap;
  margin-bottom: 10px; }
.step-head .n { font: 600 12px/1 var(--mono); color: var(--accent); letter-spacing: .08em; text-transform: uppercase; }
.donebox { display: inline-flex; gap: 7px; align-items: center; font-size: 13.5px; color: var(--muted); cursor: pointer; }
.donebox input { accent-color: var(--accent); width: 16px; height: 16px; margin: 0; }
section.step.is-done { opacity: .72; }
p, li { max-width: 78ch; }
ul, ol { padding-left: 1.3em; }
li { margin: 4px 0; }
ul.tight li { margin: 0; }
ul.check { list-style: none; padding-left: 0; }
ul.check li { padding-left: 1.6em; position: relative; }
ul.check li::before { content: ""; position: absolute; left: 0; top: .35em; width: 12px; height: 12px;
  border: 1.5px solid var(--muted); border-radius: 3px; }
.note { border-left: 3px solid var(--accent); padding: 4px 0 4px 12px; color: var(--muted); }
.mut { color: var(--muted); font-size: 13px; }
code { font: 13px/1.4 var(--mono); background: var(--bg); padding: 1px 5px; border-radius: 4px; }
pre { background: var(--bg); border: 1px solid var(--rule); border-radius: 8px; padding: 10px 12px; overflow-x: auto; }
pre code { background: none; padding: 0; }
.two { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 12px; margin: 6px 0 12px; }
figure.fig, div.fig { margin: 6px 0 12px; background: var(--bg); border: 1px solid var(--rule); border-radius: 10px;
  padding: 10px; }
.fig.wide { overflow-x: auto; }
img.shot { display: block; width: 100%; height: auto; border-radius: 6px; background: #fff; }
figcaption { font-size: 13.5px; color: var(--muted); padding: 8px 2px 0; }
svg.dia { display: block; width: 100%; min-width: 680px; height: auto; }
svg .encl { fill: none; stroke: var(--muted); stroke-width: 1.5; stroke-dasharray: 6 5; }
svg .blk { fill: var(--surface); stroke: var(--muted); stroke-width: 1.5; }
svg .pcb { fill: var(--pcb); stroke: none; }
svg .plug { fill: var(--plug); }
svg .gland { fill: var(--muted); opacity: .55; }
svg .fuse { fill: var(--surface); stroke: var(--fg); stroke-width: 1.5; }
svg .fuse-link { stroke: var(--fg); stroke-width: 1.2; }
svg .splice { fill: none; stroke: var(--muted); stroke-width: 1.5; }
svg .port { fill: var(--surface); stroke: var(--fg); stroke-width: 1.5; }
svg .w { fill: none; stroke-width: 3.5; stroke-linejoin: round; stroke-linecap: round; }
svg .wp { stroke: var(--n12); } svg .wg { stroke: var(--ngnd); } svg .wd { stroke: var(--ndata); }
svg .cable { stroke: var(--muted); stroke-width: 4; }
svg .px { fill: #f5f2e8; stroke: var(--muted); stroke-width: 1.2; }
svg .joint { fill: var(--plug); }
svg .lab { fill: var(--fg); font: 500 13px var(--font); }
svg .lab.hd { font: 700 14.5px var(--cond); }
svg .lab.sm { font-size: 12px; }
svg .lab.xs { font-size: 11px; }
svg .lab.mut { fill: var(--muted); }
svg .lab.inv { fill: #f2f4f2; }
.legend { display: flex; flex-wrap: wrap; gap: 6px 18px; padding: 8px 2px 0; font-size: 13px; color: var(--muted); }
.legend span { display: inline-flex; align-items: center; gap: 7px; }
.sw { width: 22px; height: 6px; border-radius: 3px; display: inline-block; }
.scroll { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: 13.5px; min-width: 640px; }
th, td { text-align: left; vertical-align: top; padding: 7px 8px; border-bottom: 1px solid var(--rule); }
th { font: 600 12px/1.2 var(--font); color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
footer { color: var(--muted); font-size: 13px; margin-top: 24px; }
"""

JS = """
const KEY = 'eave-guide-v1';
const done = new Set(JSON.parse(localStorage.getItem(KEY) || '[]'));
function sync() {
  document.querySelectorAll('section.step').forEach(s => {
    const on = done.has(s.id);
    s.classList.toggle('is-done', on);
    s.querySelector('.donebox input').checked = on;
    const a = document.querySelector(`nav.toc a[href="#${s.id}"]`);
    if (a) a.classList.toggle('done', on);
  });
  document.querySelector('.prog').textContent = `${done.size} of ${document.querySelectorAll('section.step').length} done`;
}
document.querySelectorAll('.donebox input').forEach(cb => cb.addEventListener('change', () => {
  const id = cb.closest('section').id;
  cb.checked ? done.add(id) : done.delete(id);
  localStorage.setItem(KEY, JSON.stringify([...done]));
  sync();
}));
sync();
"""


def write(E, path):
    N = numbers(E)
    S = steps(E, N)
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    glance = [
        (f"{f0(N['pitch'])} mm", "between light points"),
        (f"≥ {f0(N['lead'])} mm", "lead between bullets"),
        (f"{f0(N['hang'])} mm", "below the soffit, dome and all"),
        (f"{N['clips']}", "cable clips per span"),
        (f"{N['batch']}", "pucks per ASA plate"),
        (f"{f0(N['box'][0])}×{f0(N['box'][1])}", "box on the wall, mm"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Eave lights: build and install guide</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · eave lights</div>
  <h1>Permanent eave lights: build and install</h1>
  <p class="lede">A run of 12 V WS2811 bullets under the soffit, just behind the fascia, aimed down. Each bullet sits in
  a printed puck: a base screwed to the soffit, and a cap that slides on and clicks. A sealed box on the wall holds the
  Spotlight V2 board and the fuses, and Home Assistant runs it through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Run planner</a>
  <a href="{V2_BOARD}">V2 board build guide</a></div>
</header>
{fig(E, "preview_eave.png", "Eave lights on a house at night", "Four pucks on the eave, the box and supply on the wall below.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/eave-lights/eave_lights.py</code> (pitch {f0(N['pitch'])} mm). Ticks are kept in
this browser only.</footer>
</main>
</div>
</div>
<script>{JS}</script>
</body>
</html>
"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"  wrote {os.path.relpath(path, E.HERE)} ({os.path.getsize(path) / 1e6:.2f} MB)", file=sys.stderr)
