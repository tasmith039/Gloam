"""
Build guide for the motion flood: one page, from the coverage planner to the first night.

The numbers come from flood_light.py (the box, the heads, the aim and the sums) and bom.csv, and the pictures are its
out/preview_*.png renders, so render_previews() has to run first. flood_light.py calls write() at the end of a full
run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python flood_light.py   ->  ... out/flood_build_guide.html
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
    """The run, the board, the two lamps through the WAGOs, the NTC, and the sensors on J4."""
    W, H = 1000, 500
    T = 'stroke-width="2"'
    T3 = 'stroke-width="3"'
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The motion flood\'s wiring">']
    out.append(_blk(20, 40, 170, 90, "The yard's run", "12 V, 2-core", f"{E.LEAD_M:g} m of {E.LEAD_AWG} AWG"))
    out.append(_blk(330, 150, 250, 210, "V2 board", "MR16 build", "JP1 on 1-2 · Q1 fitted", cls="pcb"))
    out += [_w([(190, 70), (260, 70), (260, 190), (330, 190)], "p", T3),
            _w([(190, 105), (240, 105), (240, 230), (330, 230)], "g", T3),
            _t(338, 194, "J1 +", "lab xs inv", "start"), _t(338, 234, "J1 −", "lab xs inv", "start")]
    out.append(_blk(660, 30, 130, 70, "WAGO +", "both lamps' +"))
    out.append(_blk(660, 120, 130, 70, "WAGO −", "both lamps' −"))
    out += [_w([(580, 180), (630, 180), (630, 65), (660, 65)], "p", T), _t(572, 184, "J2 LED+", "lab xs inv", "end"),
            _w([(580, 210), (645, 210), (645, 155), (660, 155)], "g", T), _t(572, 214, "J2 SW−", "lab xs inv", "end")]
    out.append(_blk(840, 30, 140, 70, "Left head", f"MR16, {E.LAMP_W:g} W"))
    out.append(_blk(840, 120, 140, 70, "Right head", f"MR16, {E.LAMP_W:g} W", "the NTC on its back"))
    out += [_w([(790, 55), (840, 55)], "p", T), _w([(790, 75), (815, 75), (815, 140), (840, 140)], "p", T),
            _w([(790, 145), (825, 145), (825, 85), (840, 85)], "g", T), _w([(790, 165), (840, 165)], "g", T)]
    out += [_w([(580, 250), (900, 250), (900, 190)], "d", T), _t(572, 254, "J3 (D1)", "lab xs inv", "end"),
            _t(906, 230, "the NTC's pair", "lab xs mut", "start")]
    out.append(_blk(660, 300, 150, 80, "PIR", "AM312, on 3V3", "lens through the lid"))
    out.append(_blk(660, 400, 150, 80, "Radar", "LD2410C, on 5V", "behind the lid's window"))
    out += [_w([(580, 300), (620, 300), (620, 330), (660, 330)], "d", T), _t(572, 304, f"J4 {E.PINS['pir']}", "lab xs inv", "end"),
            _w([(580, 330), (600, 330), (600, 430), (660, 430)], "d", T), _t(572, 334, f"J4 {E.PINS['uart_tx']} → RX", "lab xs inv", "end"),
            _w([(580, 345), (590, 345), (590, 450), (660, 450)], "d", T), _t(572, 349, f"J4 {E.PINS['uart_rx']} ← TX", "lab xs inv", "end")]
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
<p>Decide where it goes: over the door, a side gate or the drive, with the yard's 12 V run in reach. Put the height,
your lamps and how you'll aim them in the <a href="{esc(L['planner'])}">coverage planner</a>. It shows where the
light lands and how bright, where the sensors see someone coming, the watts and the volts, and plays a visit through
the light's logic.</p>
<p>The model's light: {E.HEIGHT / 1000:.1f} m up, the heads {E.TILT:g}° down and {E.SPLAY:g}° out. It comes on for
someone {P['t_near']:.1f} to {P['t_far']:.1f} m out, gives about {P['e_far']:.0f} lux where it first sees them and
{P['e_aim']:.0f} lux where the heads aim, and draws {P['w_full']:.1f} W at full.</p>
<p class="note">It's a porch light that wakes up, about {2 * E.LAMP_LM:.0f} lm, not a 2000 lm security flood: the V2
board's {E.F1_HOLD_A} A polyfuse holds the lamps to about 7 W between them. That's plenty to see a face and a key by,
and it doesn't light up the neighbours.</p>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_head.png", "A head's parts, apart", "A head, apart: the bezel and its screws, the glass, the gasket, the lamp in its cradle, the head and its gland.")}
{fig(E, "preview_section.png", "A head cut in half", "A head cut in half: the glass on its gasket, the lamp in its cradle, the socket, the gland in the back.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>flood_light_pla_fit_check.3mf</code> holds a slice of a head's front, a cradle,
a bezel and an arm, then the lid. Press three M3 inserts into the slice; set a lamp in the cradle and the cradle in the
slice, the gasket and a glass on the seat, and screw the bezel down: its skirt should stop on the flange with the glass
held firm. Try an M4 bolt through the arm's post. Push the PIR's lens through the lid's hole and the radar into its
pocket.</li>
<li><b>Then ASA:</b> <code>flood_light_asa_set.3mf</code>, three plates: the box; the lid and both arms; both heads
with their cradles and bezels. The box is the seal, so the file prints it with four walls and six layers top and
bottom.</li>
<li>No supports. The box prints back down, the lid face down, the arms bar down, the heads back down.</li>
<li>Press in the heat-set inserts: six M3 in the rim, four M3 in the standoffs, an M4 in each side boss; in each head,
an M4 in the pad on top and three M3 in the flange.</li>
</ol>
<p class="note">Try the box for leaks before anything goes in: plug the three gland holes with bolts and rubber
washers, fill it with water and leave it on newspaper overnight.</p>"""))

    S.append(("board", "Build the board", f"""
<div class="fig wide">{wiring_svg(E, P)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>12 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND and the switched side</span><span><i class="sw" style="background:var(--ndata)"></i>Signal</span></div></div>
<ol>
<li>Build the V2 board for the MR16: Q1 (the IRLZ44N, laid flat), R3 and R5, JP1 on 1-2, and J3 for the NTC. Both
lamps go across J2's LED+ and SW−, through the two WAGOs: Q1 switches their negative side, so D2 dims them
together.</li>
<li>Solder four short leads to J4 for the radar (5V, GND, {E.PINS['uart_tx']}, {E.PINS['uart_rx']}) and three for
the PIR (3V3, GND, {E.PINS['pir']}), or fit header pins and use Dupont leads. J4's map is in the board's README.</li>
</ol>
<p class="note">The radar wants 5 V, and its TX is 3.3 V, so it goes straight to the XIAO. The PIR runs on 3.3 V.</p>"""))

    S.append(("box", "The box on the wall", f"""
{fig(E, "preview_inside.png", "Inside the box, the lid off", "Inside: the board on its standoffs, the two WAGOs, the PIR and the radar in the bay under it, the three glands in the bottom wall.")}
<ol>
<li>Mark the box's four holes on the wall over the door, the box's centre {E.BOX_Z / 1000 - E.ARM_Y / 1000:.2f} m
up (the heads' pivots at {E.HEIGHT / 1000:.1f} m). Drill and plug them, and screw the box on with four #8 screws, before
the board goes in.</li>
<li>Fit the three glands in the bottom wall, their locknuts inside.</li>
<li>Bring the supply up the wall in clips, in through the middle gland, and to J1's plug: + to +. Leave 120 mm
inside.</li>
<li>Screw the board to the standoffs with four M3 × 6, J4 up.</li>
</ol>"""))

    S.append(("sensors", "The sensors in the lid", f"""
<ol>
<li>Push the PIR's lens out through the lid's hole from inside, until its housing is against the lid. A ring of
neutral-cure silicone round the lens, outside, seals it; let it cure.</li>
<li>Lay the radar in its pocket, its antennas (the plain side with the patch tracks) toward the lid's face, its pins
down toward the board. Two dabs of hot glue on its corners hold it.</li>
<li>Bring their leads to J4 as wired. Keep the radar's leads away from the PIR's: the PIR is easy to upset.</li>
</ol>
<p class="note">The radar sees through the lid's {E.WINDOW_T:g} mm window. Don't paint over the window or put metal
in front of it.</p>"""))

    S.append(("heads", "The heads", f"""
<ol>
<li>Try both lamps on the bench first, on a V2 board or a plain PWM dimmer. Some MR16s dim smoothly; some flicker, or
only go on and off. Pick ones that dim.</li>
<li>Fit a gland in each head's back. Pass a 450 mm length of 4-core cable through each, and wire two cores to a GU5.3
socket's leads. On the right head, the other two go to the NTC, taped to its lamp's back with aluminium tape.</li>
<li>Push each lamp into its cradle until its rim is against the lip, and spring the retaining clip into the groove
behind it. Push the socket onto its pins.</li>
<li>Slide the cradle into the head, down to its shoulder. The gasket on the seat, the glass on it, then the bezel:
three M3 × 10, tightened round a little at a time until its skirt stops on the flange.</li>
</ol>"""))

    S.append(("arms", "The arms and the aim", f"""
{fig(E, "preview_light.png", "The flood on the wall", f"On the wall: the heads {E.TILT:g}° down and {E.SPLAY:g}° out, their leads looping down into the box's glands.")}
<ol>
<li>Put each head under its arm's bar: an M4 × 16 and a washer through the bar into the pad's insert, snug enough to
hold but still turn. Splay it {E.SPLAY:g}° out, the gland toward the wall.</li>
<li>Hold each arm's post on its side boss and put an M4 × 16 through it into the boss's insert. The left arm is the
mirror of the right one.</li>
<li>Tilt the heads {E.TILT:g}° down (a phone's level app on a glass) and tighten both screws on each side.</li>
<li>Loop each head's lead down below the box, so rain drips off the bottom of the loop, and up into its gland. Lamp
cores to the WAGOs; the right head's NTC pair to J3's plug.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>flood-light.yaml</code> with
<code>packages/flood.yaml</code>. Put in your latitude and longitude (to a degree is plenty) and the planner's
substitutions, add a <code>flood_light_api_key</code> to <code>secrets.yaml</code>, and flash it over USB before the
lid goes on: <code>esphome run flood-light.yaml</code>.</p>
<p>In Home Assistant it shows:</p>
<ul>
<li><b>Light:</b> both lamps, dimmable. Turned on by hand, it stays as you set it until the next time someone comes or
goes.</li>
<li><b>Motion</b> (the PIR), <b>Presence</b> and <b>Distance</b> (the radar), and <b>Someone there</b>: on while the
light's logic has it on, for automations.</li>
<li><b>Follow motion:</b> off, the light is left to Home Assistant. <b>Need both</b>, <b>Stays on for</b>, <b>Reach</b>
and <b>Evening glow</b> set the logic; <b>Lights off at</b> ends the evening's glow.</li>
<li><b>Lamp temperature</b> and <b>Heat limit</b>, as the well light's.</li>
</ul>
<p class="note">With the lid off, walk toward it and watch <b>Distance</b>: it should follow you to about
{E.RANGE_M:g} m. The LD2410C's own gates can be tuned with HLKRadarTool if trees or a road set it off.</p>"""))

    S.append(("close", "Close it", f"""
<ol>
<li>Lay the silicone cord in the rim's groove, the ends butted and glued with a drop of sealant.</li>
<li>Put the lid on, the PIR's lens at the bottom left, and tighten its six M3 × 10 screws round, a little at a time,
until it's down on the rim all the way round.</li>
<li>Hose it, from above and the sides, as rain would come, the light on. Open it and look for water.</li>
</ol>"""))

    S.append(("check", "Check it", f"""
{fig(E, "preview_front.png", "The flood over the door", "Over the door, on the yard's run.")}
<ol>
<li>After dark, walk up the path. It should come on {P['t_far']:.1f} m or so out, stay on while you stand at the door,
and drop back to the glow a minute after you've gone.</li>
<li>If it comes on for cars or for the neighbour's cat, shorten <b>Reach</b>, or tilt the box's view by tilting the
heads less (the sensors face straight out). If it misses people, lengthen it.</li>
<li>Watch the lamp's temperature on the first warm night. If it reaches 60 °C, the heat limit starts to turn the lamps
down.</li>
</ol>
<p class="note">Nothing here has been rain-tested, and the radar's reach through the lid hasn't been measured.</p>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.cover_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (f"2 × {E.LAMP_W:g} W MR16", f"≈{2 * E.LAMP_LM:.0f} lm, {E.BEAM:g}°"),
        ("PIR and radar", "on for someone walking up"),
        (f"{P['t_near']:.1f}–{P['t_far']:.1f} m", "where it comes on"),
        (f"≈{P['e_far']:.0f} lux", "where it first sees someone"),
        (f"{P['w_full']:.1f} W", f"full; {P['w_idle']:.1f} W waiting"),
        ("Heat cap", "from 60 °C on a lamp"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "flood-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Motion flood: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #5f7330; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #b5cc7a; }} }}
:root[data-theme="dark"] {{ --accent: #b5cc7a; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · motion flood</div>
  <h1>Motion flood: build guide</h1>
  <p class="lede">A twin-head light for over a door or a drive, on the yard's 12 V run. A sealed box holds the V2 board,
  a PIR and a 24 GHz radar; two finned heads hold 12 V MR16 lamps behind glass. It comes on when someone walks up after
  dark and stays on while they stand there, on its own; Home Assistant sees it through ESPHome over Thread.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Coverage planner</a></div>
</header>
{fig(E, "preview_light.png", "The motion flood on the wall", "The motion flood on the wall, its heads tilted and splayed.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/flood-light/flood_light.py</code> ({E.HEIGHT:.0f} mm up, the heads {E.TILT:g}°
down and {E.SPLAY:g}° out). Ticks are kept in this browser only.</footer>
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
