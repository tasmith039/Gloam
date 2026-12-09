"""
Build guide for the power box: one page, from the box planner to the first fuse test.

The numbers come from power_box.py (the box, box_plan()) and bom.csv, and the pictures are its out/preview_*.png
renders, so render_previews() has to run first. power_box.py calls write() at the end of a full run.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python power_box.py   ->  ... out/power_box_build_guide.html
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
    """Supply + through the INA226 to the + bus, a fuse to each run, the taps to the sense board; - straight to the
    - bus; the board on the bus, with I2C to both sensors."""
    W, H = 980, 560
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The power box wired">']
    # the supply
    out.append('<rect x="20" y="210" width="110" height="140" rx="8" class="blk"/>')
    out.append(_t(75, 270, "LPV", "lab hd"))
    out.append(_t(75, 290, "12 V", "lab sm mut"))
    out.append(_t(75, 372, "outside the box", "lab xs mut"))
    out.append(_dot(130, 240) + _dot(130, 320))
    # the INA226
    out.append('<rect x="200" y="200" width="120" height="80" rx="6" class="pcb"/>')
    out.append(_t(260, 236, "INA226", "lab hd inv"))
    out.append(_t(260, 256, f"{E.R_SHUNT * 1000:g} mΩ shunt", "lab xs inv"))
    out.append(_w([(130, 240), (200, 240)], "p"))
    # + bus
    out.append('<rect x="380" y="90" width="60" height="250" rx="6" class="blk"/>')
    out.append(_t(410, 80, "+ bus", "lab sm"))
    out.append(_w([(320, 240), (380, 240)], "p"))
    # - bus
    out.append('<rect x="380" y="400" width="520" height="40" rx="6" class="blk"/>')
    out.append(_t(640, 470, "- bus: the supply, each run's -, the board and the sense board", "lab sm"))
    out.append(_w([(130, 320), (160, 320), (160, 420), (380, 420)], "g"))
    # fuses and runs
    for k, r in enumerate(P["runs"]):
        y = 110 + 60 * k
        out.append(_w([(440, y), (520, y)], "p"))
        out.append(f'<rect x="522" y="{y - 9}" width="36" height="18" rx="3" class="fuse"/>'
                   f'<line x1="522" y1="{y}" x2="558" y2="{y}" class="fuse-link"/>' + _t(540, y - 14, f"{r['fuse']:g} A", "lab sm"))
        out.append(_w([(558, y), (860, y)], "p"))
        out.append(_dot(860, y))
        out.append(_t(872, y + 4, f"{E.RUNS[k][0]} +", "lab sm", "start"))
        out.append(_w([(860, y + 18), (880, y + 18), (880, 400)], "g", 'stroke-dasharray="4 4"'))
        # its tap
        out.append(_w([(600 + 18 * k, y), (600 + 18 * k, 330)], "d", 'stroke-width="2"'))
    out.append('<rect x="580" y="330" width="120" height="50" rx="6" class="pcb"/>')
    out.append(_t(640, 352, "ADS1115", "lab sm inv"))
    out.append(_t(640, 368, f"{E.R_TOP / 1000:g}k / {E.R_BOT / 1000:g}k each", "lab xs inv"))
    out.append(_t(905, 395, "each run's -", "lab xs mut", "end"))
    # the board
    out.append('<rect x="200" y="420" width="140" height="110" rx="10" class="pcb"/>')
    out.append(_t(270, 462, "V2 board", "lab hd inv"))
    out.append(_t(270, 482, "XIAO ESP32-C6", "lab xs inv"))
    out.append(_t(270, 498, "Wi-Fi + Thread", "lab xs inv"))
    out.append(_w([(410, 340), (410, 380), (350, 380), (350, 440), (340, 440)], "p"))
    out.append(_w([(380, 425), (360, 425), (360, 500), (340, 500)], "g"))
    out.append(_w([(260, 420), (260, 280)], "d", 'stroke-width="2"'))
    out.append(_w([(300, 420), (300, 400), (560, 400), (560, 360), (580, 360)], "d", 'stroke-width="2"'))
    out.append(_t(190, 350, "I²C from J4 (D4, D5)", "lab xs", "end"))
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
    name = E.SUPPLIES[E.SUPPLY][0]
    fz = ", ".join(f"{n} {r['fuse']:g} A" for (n, _), r in zip(E.RUNS, P["runs"]))
    S = []
    S.append(("plan", "Plan it", f"""
<p>Start with the <a href="{esc(L['system'])}">system planner</a>: it splits the yard into runs and says what each
draws. Put those watts in the <a href="{esc(L['planner'])}">box planner</a>. It sizes each run's fuse, checks the
supply and the cable, says how warm the box gets, and gives the ESPHome settings.</p>
<p>The default is an {name} with four runs: {fz}. That's {P['load_w']:.0f} W, {100 * P['frac']:.0f} % of the supply,
and about {P['inside_c']:.0f} °C inside the box on a {E.AMBIENT:g} °C day.</p>
<h3>Where it goes</h3>
<ul class="check">
<li>On a shaded wall near an outdoor GFCI outlet, and where the runs can go into the ground.</li>
<li>Within good Wi-Fi range of the house: the board is the border router, on Wi-Fi and Thread at once.</li>
<li>About a metre up, out of splash and strimmers, with the floor's glands facing down.</li>
</ul>
<p class="note">Mains never comes into this box: the LPV is sealed and plugs into the outlet. If there's no outdoor
GFCI outlet with an in-use cover, that's an electrician's job.</p>"""))

    S.append(("print", "Print the box", f"""
{fig(E, "preview_box_print.png", "The box as it prints, back down", "The box as it prints: back down, posts, the WAGO holder and the fuse rack printed in.")}
<ol>
<li><b>PLA fit check first:</b> <code>power_box_pla_fit_check.3mf</code>, a slice of the floor with three gland holes
and the vent's, a corner of the rim and a corner of the lid. Screw a gland in with its locknut, press an insert into
the rim, and try the cord in the groove.</li>
<li><b>Then ASA:</b> <code>power_box_asa_set.3mf</code>, the box on one plate and the lid on the other. No supports.
The gland holes print sideways: clean the top of each if it sags.</li>
</ol>"""))

    S.append(("inserts", "Inserts, glands and the vent", f"""
<ol>
<li>Heat-set the inserts: ten in the rim, four on the board's standoffs, two on the INA226's posts and four on the
sense board's.</li>
<li>Screw the nine glands into the floor from outside, the locknuts inside: two for each run (left to right, run 1 +,
run 1 -, …) and one, on the right, for the supply. The vent goes between them, second from the right.</li>
<li>Press the 2 mm cord into the rim's groove, about {E.groove_len() + 20:.0f} mm, its ends butted at the bottom.</li>
</ol>"""))

    S.append(("sense", "Build the sense board", f"""
<p>A {E.SENSE[0]:.0f} × {E.SENSE[1]:.0f} mm piece of stripboard holds the ADS1115 on a header, four dividers and a
5-way terminal for the taps:</p>
<ul>
<li>Each tap → {E.R_TOP / 1000:g} kΩ → the ADS1115's A0 (A1, A2, A3) → {E.R_BOT / 1000:g} kΩ → GND.</li>
<li>The ADS1115's VDD to 3.3 V and ADDR to GND (0x48); SDA and SCL to the board's J4.</li>
</ul>
<p>At 12 V each divider gives the ADS1115 {P['adc_v']:.2f} V, and it reads runs up to {P['max_run_v']:.0f} V. A
divider draws {P['divider_ma']:.2f} mA from its run.</p>"""))

    S.append(("wire", "Wire it", f"""
<div class="fig wide">{wiring_svg(E, P)}</div>
{fig(E, "preview_inside.png", "Inside the box with its lid off", "Inside: the board top left, the INA226 and the sense board, the WAGOs bottom left and the fuses beside them.")}
<ol>
<li>Screw the board, the INA226 and the sense board to their posts. Zip-tie the four fuse holders to the rack's ribs,
and put the WAGOs in their pockets: + bus above, - bus below, each pair linked by a short wire.</li>
<li>The supply's 12 V lead in through the right-hand gland: + to the INA226's IN+, - to the - bus.</li>
<li>The INA226's OUT+ to the + bus. Its own VCC to 3.3 V and GND to the - bus; SDA and SCL to J4.</li>
<li>From the + bus, a wire to each fuse holder; from each holder, out through its run's + gland. Each run's - in
through its - gland to the - bus.</li>
<li>Each fuse's load side to its tap on the sense board's terminal.</li>
<li>The board's 12 V input from the buses (J1), and the FPC antenna on the top wall, its lead to the XIAO's U.FL.</li>
</ol>
<p class="note">Check every connection with a meter before the supply goes on: a short from + to - on the board side
has no fuse in front of it but the LPV's own protection.</p>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>power-box.yaml</code> with
<code>packages/powerbox.yaml</code> and the border router package. Put in the planner's lines and a
<code>power_box_api_key</code> in <code>secrets.yaml</code>, with your Wi-Fi and Thread dataset. Flash it over USB:
<code>esphome run power-box.yaml</code>.</p>
<ul>
<li><b>Supply current, voltage, power</b> and <b>Energy today</b> (for the Energy dashboard).</li>
<li><b>Run 1–4 voltage</b> and <b>Run 1–4 fuse</b>, a problem sensor each.</li>
<li><b>Box temperature</b>, and the Thread network every light joins.</li>
</ul>
<p>If Home Assistant already has a Thread border router (a ZBT-2 or a HomePod), use <code>thread.yaml</code> in place
of <code>border_router.yaml</code>: the box then joins Thread like a light.</p>"""))

    S.append(("hang", "Put it on the wall", f"""
{fig(E, "preview_wall.png", "The power box and its supply on the house wall", "On the wall: the box, the LPV beside it, its plug in the outlet below, the runs going down into the ground.")}
<ol>
<li>Four #10 screws through the ears, into plugs. The LPV beside it, its DC end up, on two screws through its tabs.</li>
<li>The runs down the wall in a short conduit sleeve, into the ground.</li>
<li>Tighten every gland round its conductor, and screw the lid down evenly, all ten screws.</li>
</ol>"""))

    S.append(("test", "Test it", f"""
{fig(E, "preview_entries.png", "The floor's glands from below", "From below: eight run glands, the vent, and the supply's gland on the right.")}
<ol>
<li>Plug the LPV in. The board joins Wi-Fi and starts the Thread network; the supply's voltage should read about
12 V, and each run's the same.</li>
<li>Pull run 1's fuse. Within ten seconds <b>Run 1 fuse</b> goes on in Home Assistant. Put it back. Do each run.</li>
<li>Turn the lights on: the supply's power should be what the planner says, give or take the lights' own
estimates.</li>
<li>Make an automation that tells you when a fuse sensor goes on.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>. The board's own parts are in its
BOM in <code>hardware/board-v2</code>.</p>"""))
    return S


def write(E, path):
    P = E.box_plan()
    S = steps(E, P)
    L = E.LINKS
    glance = [
        (f"{P['load_w']:.0f} W", f"of {P['supply_w']:g} W"),
        ("4 runs", "a fuse each"),
        (f"{P['inside_c']:.0f} °C", "inside, hot day"),
        ("INA226", "power and energy"),
        ("Fuse alerts", "in Home Assistant"),
        ("Border router", "Wi-Fi + Thread"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "powerbox-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Power box: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #8a5a14; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #e2b263; }} }}
:root[data-theme="dark"] {{ --accent: #e2b263; }}
svg .inv {{ fill: #fff; }}
svg .fuse {{ fill: var(--surface); stroke: var(--muted); stroke-width: 1.5; }}
svg .fuse-link {{ stroke: var(--n12); stroke-width: 2; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · power box</div>
  <h1>Power box: build guide</h1>
  <p class="lede">The yard's 12 V hub. The supply comes in, is metered, and splits into four runs, each on its own
  fuse; Home Assistant sees the yard's power and energy and which fuse has blown. V2's board inside is the Thread
  border router for every light.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Box planner</a><a href="{esc(L['system'])}">System planner</a></div>
</header>
{fig(E, "preview_wall.png", "The power box beside its supply on a house wall", "On the wall, beside its supply.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/power-box/power_box.py</code> (an {E.SUPPLIES[E.SUPPLY][0]}, four runs). Ticks
are kept in this browser only.</footer>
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
