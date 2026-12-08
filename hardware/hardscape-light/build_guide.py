"""
Build guide for the hardscape light: one page, from the planner to the first evening.

The numbers come from hardscape_light.py (the walls, the clips, the leads and the zones' sums) and bom.csv, and the
pictures are its out/preview_*.png renders, so render_previews() has to run first. hardscape_light.py calls write() at
the end of a full run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python hardscape_light.py   ->  ... out/hardscape_build_guide.html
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


def _fuse(x, y, label):
    return (f'<rect x="{x - 26}" y="{y - 11}" width="52" height="22" rx="5" class="blk"/>' + _t(x, y + 4, label, "lab xs"))


def wiring_svg(E, P):
    """The supply, the two buses, the fuses, the board, the two modules and the zones."""
    W, H = 1000, 560
    T = 'stroke-width="2"'
    T3 = 'stroke-width="3"'
    z1, z2 = P["zones"]
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The hardscape light\'s box wiring">']
    out.append(_blk(20, 40, 150, 80, P["supply"], "12 V, IP67", "outside the box"))
    out.append('<rect x="250" y="30" width="200" height="40" rx="8" class="blk"/>')
    out.append(_t(350, 55, "12 V bus (WAGO)", "lab sm"))
    out.append('<rect x="250" y="470" width="200" height="40" rx="8" class="blk"/>')
    out.append(_t(350, 495, "GND bus (WAGO)", "lab sm"))
    out += [_w([(170, 65), (250, 50)], "p", T3), _t(200, 48, "+", "lab sm"),
            _w([(170, 100), (210, 100), (210, 490), (250, 490)], "g", T3), _t(218, 300, "−", "lab sm", "start")]
    # the fuses
    fx = [300, 350, 400]
    labels = ["1 A", f"{z1['fuse']:g} A", f"{z2['fuse']:g} A"]
    for x, lab in zip(fx, labels):
        out += [_w([(x, 70), (x, 109)], "p", T), _fuse(x, 120, lab)]
    out += [_t(300, 152, "F1", "lab xs mut"), _t(350, 152, "F2", "lab xs mut"), _t(400, 152, "F3", "lab xs mut")]
    # the board
    out.append(_blk(40, 230, 150, 120, "V2 board", "power and logic", "the XIAO on it", cls="pcb"))
    out += [_w([(300, 131), (300, 190), (115, 190), (115, 230)], "p", T), _t(122, 214, "J1 +", "lab xs mut", "start"),
            _w([(80, 350), (80, 470), (250, 480)], "g", T), _t(88, 420, "J1 −", "lab xs mut", "start")]
    out += [_t(184, 270, "J4 D3", "lab xs inv", "end"), _t(184, 300, "J4 D8", "lab xs inv", "end"),
            _t(184, 330, "J4 GND", "lab xs inv", "end")]
    # the modules

    def module(x, y, name, fuse_x, pin_y, zone, z):
        s = [_blk(x, y, 190, 110, name, "AOD4184 module", f"≤ {E.MODULE_A:g} A"),
             _t(x + 8, y + 18, "VIN+", "lab xs", "start"), _t(x + 8, y + 98, "VIN−", "lab xs", "start"),
             _t(x + 182, y + 18, "OUT+", "lab xs", "end"), _t(x + 182, y + 98, "OUT−", "lab xs", "end"),
             _t(x + 95, y - 6, "PWM · GND", "lab xs mut"),
             _w([(fuse_x, 131), (fuse_x, y - 20 if fuse_x > 360 else y - 40), (x + 30, y - 20 if fuse_x > 360 else y - 40), (x + 30, y)], "p", T),
             _w([(x + 30, y + 110), (x + 30, y + 130), (450, 490)], "g", T),
             _w([(190, pin_y), (x - 30, pin_y), (x - 30, y + 55), (x, y + 55)], "d", T),
             _w([(x + 190, y + 25), (x + 260, y + 25)], "p", T3), _w([(x + 190, y + 85), (x + 260, y + 85)], "g", T3)]
        s.append(_blk(x + 260, y + 5, 150, 100, f"Zone {zone}", f"{z['w']:.0f} W strip", "its lead out of a gland"))
        return "".join(s)

    out.append(module(520, 160, "Q1, zone 1", 350, 266, 1, z1))
    out.append(module(520, 330, "Q2, zone 2", 400, 296, 2, z2))
    out += [_w([(190, 326), (480, 326), (480, 215), (520, 215)], "g", 'stroke-width="1.5" stroke-dasharray="4 3"'),
            _w([(480, 326), (480, 385), (520, 385)], "g", 'stroke-width="1.5" stroke-dasharray="4 3"'), _dot(480, 326)]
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
    z1, z2 = P["zones"]
    n = E.printed_count()
    S = []
    S.append(("plan", "Plan it", f"""
<p>Measure each wall under its cap, and the way a lead would go from each wall's end to where the box will be. Put
them in the <a href="{esc(L['planner'])}">wall planner</a>. It gives each zone's watts, how much dimmer the far end
is, a fuse a zone, the supply, and the ESPHome settings.</p>
<p>The model's walls: a seat wall with {E.Z1_L / 1000:.1f} m of strip (zone 1) and a return wall with
{E.Z2_L / 1000:.1f} m (zone 2), {E.STRIP_W_PER_M:g} W/m 12 V COB. That's {z1['w']:.0f} W and {z2['w']:.0f} W at full,
a {P['supply']}, and each far end at about {f0(z1['even'] * 100)} % and {f0(z2['even'] * 100)} % of its near end.</p>
<p class="note">A strip fed from one end is dimmer at the other. Under about 85 % it starts to show: feed that zone at
both ends, or use a heavier lead. The planner says which.</p>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_cap.png", "The channel under the cap, on its clips", "Under the cap: the clips on the wall's face, the channel snapped into them, lens down.")}
{fig(E, "preview_clip.png", "A cap clip with the channel in it", "A cap clip: its plate on the wall, the screw below the cradle, the channel held by two lips.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>hardscape_light_pla_fit_check.3mf</code>, a cap clip, a lead clip and the
bridge. Snap a short piece of your channel up into the clip: it should go in past the front lip with a click and not
rattle. Snap your lead into the lead clip.</li>
<li><b>Then ASA:</b> <code>hardscape_light_asa_set.3mf</code>, three plates: the box, the lid, then {n['cap clip']}
cap clips, {n['lead clip']} lead clips and the bridge.</li>
<li>No supports. The clips print on their sides, the box back down, the lid face down.</li>
<li>Press in the heat-set inserts: eight round the box's rim, four in the board's standoffs, two in the bridge's
bosses.</li>
</ol>"""))

    S.append(("clips", "Fit the clips", f"""
<ol>
<li>Under each cap, mark a level line on the wall's face {E.WALL_H - E.SCREW_Z:.0f} mm below the cap: the screws go
on it.</li>
<li>Mark a clip {E.END_GAP + 20:.0f} mm from each end of the strip's run and the rest evenly between, no more than
{E.CLIP_PITCH:.0f} mm apart: {len(E.clip_xs(0))} on zone 1's wall and {len(E.clip_xs(1))} on zone 2's. Keep each mark
20 mm clear of a joint.</li>
<li>Drill 5 mm, 45 mm deep, with a masonry bit, and tap in a nylon plug.</li>
<li>Hold each clip with its top against the cap's underside less 2 mm (a 2 mm packer helps), and drive its 4 × 40 mm
screw. Check them in a line with a straight edge.</li>
</ol>
<p class="note">If the cap overhangs by more or less than {E.CAP_OVER:.0f} mm, the channel's front should still be a
few millimetres in from the cap's edge. The clips' plates are 3 mm thick; a washer behind each moves it out.</p>"""))

    S.append(("bars", "Make each zone's bar", f"""
<ol>
<li>Cut each zone's channel {2 * E.CH_PAST:.0f} mm longer than its strip. Cut the strip at its nearest cut mark.</li>
<li>Solder the lead to the strip's pads at the end nearest the box's way, + to +, and cover each joint with
adhesive heat-shrink.</li>
<li>Wipe the channel's floor with alcohol and stick the strip along it, centred, {E.CH_PAST:.0f} mm in from each
end.</li>
<li>Drill one end cap for the lead, a snug fit. Thread the lead through it, fit both end caps with a bead of
silicone inside, and seal round the lead.</li>
<li>Slide the diffuser in.</li>
<li>Try the bar on a 12 V supply on the bench: every part of it should light.</li>
</ol>"""))

    S.append(("hang", "Hang the bars and run the leads", f"""
{fig(E, "preview_end.png", "The lead down the wall's end", "The lead: out of the end cap, down the wall's end and along its back, in lead clips.")}
<ol>
<li>Push each bar up into its clips, lens down, starting at the lead's end. The front lips click over the
channel's edge.</li>
<li>Take the lead round the wall's end under the cap, down the end, and along the back {E.LEAD_Z:.0f} mm above the
ground to the box's place. Fit a lead clip every {E.CLIP_PITCH:.0f} mm or so: drill 5 mm, plug, and a 4 × 30 mm
screw. The lead snaps in.</li>
<li>Leave 300 mm spare at the box: zone 1's lead is about {E.feed_m(0):.1f} m, zone 2's {E.feed_m(1):.1f} m.</li>
</ol>"""))

    S.append(("box", "Build the box", f"""
<div class="fig wide">{wiring_svg(E, P)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND</span><span><i class="sw" style="background:var(--ndata)"></i>PWM</span></div></div>
{fig(E, "preview_box.png", "Inside the box", "Inside: the board on the left, the WAGOs and the fuses, the bridge over the fuses with the two modules on it.")}
<ol>
<li><b>The board.</b> Build the V2 board with its power and logic only, as the grow shelf's: J1, F1, the bridge, U1,
D6 and the XIAO. Screw it to its standoffs.</li>
<li><b>The buses and fuses.</b> The two WAGOs in their pockets, the fuse holders in the rack with a zip tie each:
F1 (1 A) to the board's J1, F2 ({z1['fuse']:g} A) and F3 ({z2['fuse']:g} A) to the modules.</li>
<li><b>The glands.</b> The supply's lead in the second entry, zone 2 in the third, zone 1 in the fourth. The vent in the
first, blanking plugs in the rest.</li>
<li><b>The bridge.</b> Wire each module's VIN+ from its fuse and VIN− to the GND bus first, then screw the bridge on
its bosses with two M3 × 8 and stick the modules on it, a zip tie round each through the slots.</li>
<li><b>The zones.</b> Each zone's lead to its module's OUT+ and OUT−.</li>
<li><b>The PWM.</b> D3 on J4 to zone 1's module's PWM, D8 to zone 2's, and J4's GND to both modules' GND pins.</li>
</ol>
<p class="note">The zones' current goes from the fuses through the modules, never through the board: its F1 holds only
0.75 A.</p>"""))

    S.append(("mount", "Mount the box and the supply", f"""
{fig(E, "preview_back.png", "The box and the supply on the wall's back", "On the wall's back: the box, the supply beside it, the leads coming up into the glands.")}
<ol>
<li>Hold the box on the wall's back, glands down, and mark its four ears. Drill 6 mm, plug, and screw it on with
5 × 40 mm screws.</li>
<li>The supply beside it, its leads at the ends: its 12 V lead into the box's second gland, to the 12 V bus (+) and
the GND bus (−).</li>
<li>Its mains lead to an outdoor socket with a weatherproof plug, or have an electrician wire it where the code needs
one. Don't plug it in yet.</li>
<li>Lay the 2 mm cord in the rim's groove and screw the lid on, eight M3 × 10.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>hardscape-light.yaml</code> with
<code>packages/hardscape.yaml</code>. Put the planner's substitutions and your latitude and longitude (to a degree is
plenty) into <code>hardscape-light.yaml</code>, add a <code>hardscape_light_api_key</code> to
<code>secrets.yaml</code>, and flash it over USB before the lid goes on: <code>esphome run hardscape-light.yaml</code>.</p>
<p>In Home Assistant it shows:</p>
<ul>
<li><b>Zone 1</b> and <b>Zone 2:</b> dimmable lights.</li>
<li><b>Follow the evening:</b> on, the zones fade up a little after sunset to the <b>Evening brightness</b>, and out
at <b>Lights off at</b>.</li>
<li><b>Next sunset</b>, so you can see it worked out the right one.</li>
</ul>"""))

    S.append(("check", "Check it", f"""
<ol>
<li>Power it, and turn each zone on at full from Home Assistant.</li>
<li>With a meter, read the voltage across each strip's pads at the lead's end and at the far end. The planner's
figures are {z1['v_near']:.2f} and {z1['v_min']:.2f} V for zone 1, {z2['v_near']:.2f} and {z2['v_min']:.2f} V for
zone 2.</li>
<li>After half an hour at full, open the box and touch each module's MOSFET. Warm is fine; too hot to keep a finger on
means it wants a heat sink, or a lower <code>zone_max</code>.</li>
<li>From the patio, look along each wall at eye height: the cap should hide the channel.</li>
</ol>
<p class="note">Nothing here has been rain-tested. After the first heavy rain, open the box and look for water, and
check the end caps.</p>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.run_plan()
    S = steps(E, P)
    L = E.LINKS
    z1, z2 = P["zones"]
    glance = [
        (f"≈{z1['lm_m']:.0f} lm/m", f"warm-white COB at {E.BRIGHT * 100:.0f} %"),
        ("2 zones", f"{E.Z1_L / 1000:.1f} m and {E.Z2_L / 1000:.1f} m"),
        (f"{P['total_w']:.0f} W", f"at full, a {P['supply']}"),
        ("Hidden", "under the cap's overhang"),
        ("One screw", "a clip"),
        ("Dusk to 11 pm", "on its own clock"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "hardscape-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hardscape light: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #5f7330; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #b5cc7a; }} }}
:root[data-theme="dark"] {{ --accent: #b5cc7a; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · hardscape light</div>
  <h1>Hardscape light: build guide</h1>
  <p class="lede">A line of warm light under the cap of a garden wall, hidden by the cap's overhang. 12 V COB strip in
  aluminium channel on printed clips, two zones dimmed from the eave lights' box on the wall's back, and an evening
  schedule that runs on the box's own clock. Home Assistant sees each zone through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Wall planner</a></div>
</header>
{fig(E, "preview_patio.png", "The patio with the seat wall and the return wall", "The seat wall and its return round the patio, a bar under each cap.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/hardscape-light/hardscape_light.py</code> ({E.Z1_L:.0f} mm and {E.Z2_L:.0f} mm of
strip). Ticks are kept in this browser only.</footer>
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
