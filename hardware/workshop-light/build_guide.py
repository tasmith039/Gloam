"""
Build guide for the portable workshop light: one page, from the planner to the first half-hour at full.

The numbers come from workshop_light.py (the base, the head, the battery and heat sums) and bom.csv, and the pictures
are its out/preview_*.png renders, so render_previews() has to run first. workshop_light.py calls write() at the end
of a full run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python workshop_light.py   ->  ... out/workshop_build_guide.html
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
def _r(x, y, label, vertical=True, left=False):
    """A resistor (or a capacitor's box) with its label beside it."""
    if vertical:
        lab = _t(x - 14, y + 4, label, "lab xs", "end") if left else _t(x + 14, y + 4, label, "lab xs", "start")
        return f'<rect x="{x - 8}" y="{y - 20}" width="16" height="40" rx="3" class="blk"/>' + lab
    return f'<rect x="{x - 20}" y="{y - 8}" width="40" height="16" rx="3" class="blk"/>' + _t(x, y - 14, label, "lab xs")


def _gnd(x, y):
    """A ground symbol hanging from (x, y): this net is the pack's P−, the XIAO's GND."""
    return (_w([(x, y), (x, y + 12)], "g", 'stroke-width="2"')
            + "".join(_w([(x - w, y + 12 + 5 * k), (x + w, y + 12 + 5 * k)], "g", 'stroke-width="2"')
                      for k, w in enumerate((10, 6, 2))))


def _blk(x, y, w, h, title, sub="", sub2="", cls="blk"):
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" class="{cls}"/>',
         _t(x + w / 2, y + h / 2 - (8 if sub else -4), title, "lab hd" + (" inv" if cls == "pcb" else ""))]
    if sub:
        s.append(_t(x + w / 2, y + h / 2 + 10, sub, "lab xs" + (" inv" if cls == "pcb" else " mut")))
    if sub2:
        s.append(_t(x + w / 2, y + h / 2 + 24, sub2, "lab xs" + (" inv" if cls == "pcb" else " mut")))
    return "".join(s)


def wiring_svg(E):
    """The pack, its BMS and charger, the two modules, and the stripboard. Every ground symbol is the one net: the
    BMS's P−, the XIAO's GND and the MOSFETs' sources."""
    W, H = 1000, 660
    T = 'stroke-width="2"'
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="The workshop light\'s wiring">']
    # the pack, the BMS, the charger
    out.append(_blk(30, 30, 150, 90, "3 × 18650", "in series, 9–12.6 V", "in the holder"))
    out.append(_blk(30, 160, 150, 80, "3S BMS", "B−, B1, B2, B+ to the cells"))
    out += [_w([(105, 120), (105, 160)], "p", 'stroke-width="3"'), _t(112, 144, "B− B1 B2 B+", "lab xs mut", "start")]
    out.append(_blk(30, 290, 150, 80, "USB-C 3S", "charger module", "to P+ and P−"))
    out += [_w([(180, 200), (230, 200), (230, 70), (560, 70)], "p", 'stroke-width="3"'), _dot(230, 200)]
    out.append(_t(236, 62, "P+, 9–12.6 V", "lab xs mut", "start"))
    out += [_w([(180, 320), (230, 320), (230, 200)], "p", T)]
    out += [_w([(105, 240), (105, 270)], "g", 'stroke-width="3"'), _t(112, 262, "P−", "lab xs mut", "start"),
            _w([(105, 370), (105, 390)], "g", T), _gnd(105, 390)]
    # the buck and the XIAO
    out.append(_blk(300, 110, 150, 70, "MP1584 buck", "set to 5.0 V first"))
    out += [_dot(330, 70), _w([(330, 70), (330, 110)], "p", T), _w([(420, 180), (420, 230)], "p", T),
            _t(428, 210, "5 V", "lab xs mut", "start"), _w([(375, 180), (375, 195)], "g", T), _gnd(375, 195)]
    out.append('<rect x="320" y="230" width="210" height="250" rx="10" class="pcb"/>')
    out += [_t(425, 330, "XIAO ESP32-C6", "lab hd inv"), _t(425, 348, "on the stripboard", "lab xs inv")]
    out += [_t(410, 250, "5V", "lab xs inv"), _t(330, 274, "D0", "lab xs inv", "start"), _t(330, 384, "D1", "lab xs inv", "start"),
            _t(330, 308, "D5", "lab xs inv", "start"), _t(330, 464, "D2", "lab xs inv", "start"),
            _t(520, 404, "D3", "lab xs inv", "end"), _t(520, 284, "D4", "lab xs inv", "end"), _t(520, 254, "3V3", "lab xs inv", "end"),
            _t(470, 472, "GND", "lab xs inv")]
    out += [_w([(470, 480), (470, 500)], "g", T), _gnd(470, 500)]
    # the battery divider on D0
    out += [_dot(260, 70), _w([(260, 70), (260, 230)], "p", T), _r(260, 250, "1 MΩ", left=True), _w([(260, 270), (260, 290)], "d", T),
            _w([(260, 270), (320, 270)], "d", T), _dot(260, 270), _r(260, 310, "220 k", left=True), _gnd(260, 330)]
    # the NTC on D1, fed from D5 through 10 k
    out += [_w([(320, 304), (280, 304), (280, 320)], "d", T), _r(280, 340, "10 k"),
            _w([(280, 360), (280, 440)], "d", T), _w([(320, 384), (280, 384)], "d", T), _dot(280, 384)]
    out.append('<rect x="200" y="440" width="96" height="44" rx="8" class="blk"/>')
    out += [_t(248, 460, "NTC 10k", "lab sm"), _t(248, 476, "on the fins", "lab xs mut")]
    out += [_w([(220, 484), (220, 500)], "g", T), _gnd(220, 500)]
    # the button on D2: a 1 MΩ pull-up, 100 nF to GND
    out += [_w([(320, 460), (310, 460), (310, 560)], "d", T), _dot(310, 540)]
    out.append('<rect x="255" y="560" width="110" height="50" rx="8" class="blk"/>')
    out += [_t(310, 582, "Button", "lab hd"), _t(310, 598, "to GND", "lab xs mut"), _w([(310, 610), (310, 618)], "g", T), _gnd(310, 618)]
    out += [_w([(310, 540), (390, 540)], "d", T), _r(410, 540, "1 MΩ to 3V3", vertical=False),
            _w([(310, 540), (180, 540), (180, 565)], "d", T), _r(180, 585, "100 nF", left=True), _gnd(180, 605)]
    # the boost, its ground through Q1 on D4
    out.append(_blk(600, 30, 170, 90, "XL6009 boost", "set to 24.0 V first"))
    out += [_w([(560, 70), (600, 70)], "p", T), _t(608, 54, "IN+", "lab xs", "start"), _t(762, 54, "OUT+", "lab xs", "end"),
            _t(608, 112, "IN−", "lab xs", "start")]

    def fet(x, y, name, what, pin_y, via_x):
        s = [f'<rect x="{x}" y="{y}" width="90" height="70" rx="8" class="blk"/>',
             _t(x + 45, y + 24, name, "lab hd"), _t(x + 45, y + 42, "IRLB8721", "lab xs"), _t(x + 45, y + 58, what, "lab xs mut"),
             _w([(530, pin_y), (via_x, pin_y), (via_x, y + 35), (x - 80, y + 35)], "d", T),
             _r(x - 60, y + 35, "100 Ω", vertical=False), _w([(x - 40, y + 35), (x, y + 35)], "d", T),
             _dot(x - 22, y + 35), _w([(x - 22, y + 35), (x - 22, y + 55)], "d", T),
             _r(x - 22, y + 75, "100 k", left=True), _gnd(x - 22, y + 95),
             _w([(x + 45, y + 70), (x + 45, y + 82)], "g", 'stroke-width="3"'), _gnd(x + 45, y + 82)]
        return "".join(s)

    out.append(fet(700, 200, "Q1", "switches IN−", 280, 560))
    out += [_w([(625, 120), (625, 160), (745, 160), (745, 200)], "g", 'stroke-width="3"'),
            _t(752, 184, "to Q1", "lab xs mut", "start")]
    # the strip, its − through Q2 on D3
    out.append(_blk(830, 160, 140, 90, "COB strip", "24 V, in the head"))
    out += [_w([(770, 70), (870, 70), (870, 160)], "p", 'stroke-width="3"'), _t(878, 100, "+", "lab sm", "start"),
            _t(940, 244, "−", "lab sm")]
    out.append(fet(830, 420, "Q2", "strip's −", 400, 580))
    out += [_w([(930, 250), (930, 300), (900, 300), (900, 420)], "g", 'stroke-width="3"'),
            _t(908, 330, "to Q2", "lab xs mut", "start")]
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
    half = E.run_plan(0.5)
    S = []
    S.append(("plan", "Plan it", f"""
<p>Open the <a href="{esc(L['planner'])}">run-time planner</a> and put in your cells, your strip and your heat sink.
It gives the hours a charge at each brightness, how hot the heat sink gets, how long it lasts asleep, and the ESPHome
settings.</p>
<p>The default is {E.ROWS} rows of {f0(E.ROW_L)} mm of {E.STRIP_W_PER_M:g} W/m 24 V COB strip: {P['w_full']:.1f} W and
about {f0(P['lumens'])} lm at full, about {f0(P['lux_1m'])} lux at a metre. Three {f0(E.CELL_MAH)} mAh cells run it
for about <b>{P['run_h']:.1f} h at full</b>, {half['run_h']:.1f} h at half. The heat sink settles near
{f0(P['temp'])} °C in a {E.AMBIENT:g} °C room.</p>
<p class="note">These are estimates. The heat sink's {E.RTH:g} K/W, the XIAO's awake current and the current while
it sleeps haven't been measured on a real light yet. Step 10 measures yours.</p>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_light.png", "The workshop light, head tilted down", "Built: the base, the arms and knobs, the head tilted down.")}
{fig(E, "preview_back.png", "The workshop light from behind", "From behind: the heat sink's fins, the head's lead into the lid.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>workshop_light_pla_fit_check.3mf</code>. That's the charger's end of the base,
the tripod nut's pocket, an arm, a knob and an end of the head's shell. Check your charger module's USB-C lines up
with the port, the 1/4-20 nut presses into its pocket, an M5 insert goes into the shell's boss, and an M5 bolt's
head into the knob.</li>
<li><b>Then PETG:</b> <code>workshop_light_petg_set.3mf</code>, two plates: the base and the lid, then the shell,
the bezel, the arms, the knobs and the hook.</li>
<li>No supports. The base prints floor down, the lid top face down, the shell and bezel front face down, the arms
on their outer faces.</li>
<li>Press in the heat-set inserts: four M4 in the base's corner columns, four M3 in the shell's front face and two
M5 in its bosses.</li>
</ol>"""))

    S.append(("modules", "Set the two modules", """
<p class="note">Do this first, before either is wired to anything else. These modules come set to anything. Too much
from the boost kills the strip; too much from the buck kills the XIAO.</p>
<ol>
<li><b>The XL6009 boost.</b> Feed its IN+ and IN− from any 9 to 12 V supply. Put a meter on OUT+ and OUT−, and turn
the trimmer until it reads <b>24.0 V</b>.</li>
<li><b>The MP1584 buck.</b> Feed it the same way and set it to <b>5.0 V</b>. If yours has a fixed 5 V pad, solder
it closed and cut the trimmer's trace as its listing says.</li>
<li>A dab of nail varnish on each trimmer keeps it there.</li>
</ol>"""))

    S.append(("pack", "Make the pack", f"""
<p class="note">Lithium cells in series store a lot of energy. Work on a clear bench, keep metal tools away from bare
terminals, and never short a cell. Use matched cells from one batch, all within 0.05 V of each other before they go
in.</p>
<ol>
<li>Check the holder is the series kind with your meter: from its − lead to its + lead it should show the three
cells' voltages added up, about {E.CELLS * 3.7:.0f} V.</li>
<li><b>The balance leads.</b> The BMS needs the joints between the cells. Solder a thin lead to each of the holder's
two joints if it doesn't have them: these go to the BMS's B1 and B2.</li>
<li>Solder the holder's − to the BMS's B−, its + to B+, the first joint to B1, the second to B2. Check the order
against your BMS's silkscreen: they vary.</li>
<li>The BMS's P− and the holder's + are the pack's output: P+ and P−. Two leads from each, about 100 mm, for the
charger, the board and the modules.</li>
</ol>"""))

    S.append(("board", "Build the stripboard", f"""
<div class="fig wide">{wiring_svg(E)}<div class="legend"><span><i class="sw" style="background:var(--n12)"></i>The pack, 5 V and 24 V</span>
<span><i class="sw" style="background:var(--ngnd)"></i>GND (P−)</span><span><i class="sw" style="background:var(--ndata)"></i>Signals</span></div></div>
<p>The XIAO and its few parts go on a 46 × 20 mm piece of stripboard, 18 holes along and 8 across.</p>
<ol>
<li><b>The XIAO</b> on its header pins at one end, its USB-C at the board's end.</li>
<li><b>The MOSFETs</b> stand at the other end, tabs toward the XIAO: Q1 then Q2. Each gets 100 Ω from its pin (D4 for
Q1, D3 for Q2) to its gate, and 100 k from its gate to GND. The pull-downs keep both off while the XIAO sleeps.</li>
<li><b>The battery divider:</b> 1 MΩ from P+ to D0, 220 kΩ from D0 to GND, and 100 nF across the 220 kΩ. A full
pack's 12.6 V reads 2.27 V, and it costs about 10 µA.</li>
<li><b>The NTC:</b> 10 kΩ from D5 to D1, and two holes for the NTC's leads, D1 and GND. D5 feeds the divider only
while the XIAO is awake.</li>
<li><b>The button:</b> 1 MΩ from 3V3 to D2, 100 nF from D2 to GND, and two holes for the button, D2 and GND.</li>
<li><b>Power:</b> the buck module's 5 V to the XIAO's 5V pin, its GND to GND. Not to the battery pads: the pack is
12 V.</li>
<li><b>Cut the strips</b> between the XIAO's two rows of pins and wherever parts on one strip shouldn't meet. Check
with a meter: P+ mustn't touch GND or 5V, and D2 to GND should read 1 MΩ through the pull-up and 3V3.</li>
<li>Drill the two holes for the posts, 2.2 mm.</li>
</ol>
<p class="note">Q1 switches the boost module's ground, so with the light off it draws nothing. Its OUT− isn't used: the
strip's − goes to Q2, and Q2's source to GND. At about 0.4 A on the 24 V side the MOSFETs need no heat sinks.</p>"""))

    S.append(("head", "Make the head", f"""
{fig(E, "preview_head.png", "The head taken apart", "The head: the bezel, the diffuser, the strip on the heat sink's face, the shell, the heat sink with the NTC.")}
<ol>
<li><b>The heat sink.</b> Drill four 2.5 mm holes 6 mm deep in the ends of its base plate, {abs(E.HS_SCREWS[0][1]):g} mm
either side of the middle and {abs(E.HS_SCREW_Y - E.HS_FACE):g} mm back from its flat face, and tap them M3. Try it in
the shell: it goes in from the back, fins out, its face against the ledges.</li>
<li><b>The strip.</b> Wipe the face with alcohol. Cut {E.ROWS} rows of {f0(E.ROW_L)} mm (or the nearest mark under)
and stick them across the face, {E.ROW_PITCH:g} mm apart, centred, pads all at one end.</li>
<li><b>The links.</b> Join the rows in parallel: every + to +, every − to −, with short wires in the 5 mm at the rows'
ends. Check with a meter that + and − don't touch.</li>
<li><b>The NTC.</b> Glue it between two fins near the lead's end with a dab of thermal epoxy.</li>
<li><b>The lead.</b> About 250 mm of 4-core: two to the strip's + and −, two to the NTC. It goes out through the hole
in the shell's floor.</li>
<li>Put the heat sink in and fit its four M3 × 10 screws through the shell's ends. Lay the diffuser in the bezel, and
screw the bezel on with four M3 × 10.</li>
</ol>"""))

    S.append(("base", "Put the base together", f"""
{fig(E, "preview_inside.png", "Inside the base, the lid off", "Inside: the charger at the near end, the BMS, the boost and buck modules, the stripboard, the button, the cells.")}
<ol>
<li><b>The floor.</b> Epoxy the four magnets into their pockets, all the same pole out, and the 1/4-20 nut into its
pocket, flush. Let it set.</li>
<li><b>The charger module</b> on its pad on foam tape, its USB-C in the port. Its output to P+ and P−.</li>
<li><b>The BMS</b> on foam tape by the charger, then the cell holder between its stops, empty.</li>
<li><b>The boost and buck modules</b> on foam tape, along the front wall.</li>
<li><b>The stripboard</b> onto its posts with two M2 × 6 screws. Wire it: P+ to the divider and the two modules'
IN+, the boost's IN− to Q1, its OUT+ to the head lead's +, the head lead's − to Q2, the NTC's two to their holes.</li>
<li><b>The button</b> through the front wall, its nut inside; its two leads to D2 and GND.</li>
<li>Put the cells in, <b>the right way round</b>, with the charger's USB-C plugged in: many BMS boards stay off until
they've seen a charger. P+ to P− should read 9 to 12.6 V.</li>
</ol>"""))

    S.append(("arms", "Fit the arms and the head", f"""
<ol>
<li>Feed the head's lead through the lid's hole and lay the lid on, its plug in the opening.</li>
<li>Stand an arm at each end, its foot on the lid, and fit two M4 × 16 screws through each foot and the lid into the
inserts. They hold the lid on too.</li>
<li>Glue an M5 × 25 bolt's head into each knob's pocket. Put an M5 nylon washer between each arm and the head's
boss, and screw the knobs in from outside.</li>
<li>Tighten the knobs until the head holds its tilt. It turns from straight up to straight down.</li>
</ol>"""))

    S.append(("firmware", "Flash it", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>workshop-light.yaml</code> with
<code>packages/workshop.yaml</code>. Put the planner's substitutions into <code>workshop-light.yaml</code>, add a
<code>workshop_light_api_key</code> to <code>secrets.yaml</code>, and flash it over USB the first time, with the lid
off: <code>esphome run workshop-light.yaml</code>.</p>
<p>After a power-up it stays awake for five minutes, so Home Assistant can find it. In Home Assistant it shows:</p>
<ul>
<li><b>Light:</b> on, off and brightness, the same as the button.</li>
<li><b>Battery</b> (volts), <b>Battery level</b> (%), <b>Heat sink</b> (°C) and <b>Brightness limit</b> (%), the most
the heat and the battery allow just now.</li>
<li><b>Stay reachable:</b> keeps it awake on Thread while it's off, so Home Assistant can turn it on. It costs the
standby: about {f0(P['reach_days'])} days instead of {f0(P['standby_days'])}.</li>
</ul>
<p class="note">Asleep, it shows as unavailable between check-ins: that's normal for a battery device in ESPHome. It
wakes every {E.CHECK_H:g} h on its own to report the battery, and whenever the button is pressed.</p>"""))

    S.append(("measure", "Check it and measure it", f"""
{fig(E, "preview_under.png", "The base from underneath", "Underneath: the four magnets and the tripod nut.")}
<ol>
<li><b>The button.</b> Press: on. Hold: it ramps up; let go and hold again: down. Double press: one to four flashes
for the battery. Press: off.</li>
<li><b>The heat.</b> Stand it in a room at a normal temperature, the head level, at full, for 30 minutes. Read the
Heat sink sensor: the planner's figure is {f0(P['temp'])} °C at {E.AMBIENT:g} °C. Work out your K/W as (the reading − the
room) ÷ (the strip's watts × 0.7), and put it in the planner.</li>
<li><b>The current asleep.</b> Turn it off and wait ten minutes for it to sleep. With a meter on its µA or mA range
in series with one of the pack's leads, it should read about {f0(P['sleep_ua'])} µA. Much more means something's
still on: check Q1 is off.</li>
<li><b>Charging.</b> A USB power meter in the charging cable shows what the charger takes; a flat pack takes about
{P['charge_h']:.1f} h.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>.</p>"""))
    return S


def write(E, path):
    P = E.run_plan()
    S = steps(E, P)
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    glance = [
        (f"≈{f0(P['lumens'])} lm", f"{P['w_full']:.1f} W of CRI 90+ COB"),
        (f"≈{P['run_h']:.1f} h", "at full, estimated"),
        (f"≈{f0(P['temp'])} °C", "the heat sink at full"),
        ("3S 18650", "USB-C charging"),
        ("1 button", "on, off, dim, battery"),
        ("Magnets", "and a 1/4-20 nut"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "workshop-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Portable workshop light: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #b4561a; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #f0954f; }} }}
:root[data-theme="dark"] {{ --accent: #f0954f; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · workshop light</div>
  <h1>Portable workshop light: build guide</h1>
  <p class="lede">A battery work light: a head of high-CRI COB strip on a finned heat sink, tilting on a base of three
  18650 cells. One button runs it with no network; in reach of Thread, Home Assistant sees the light, the battery and
  the heat sink's temperature. It charges from USB-C, sticks to steel and screws onto a tripod.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Run-time planner</a></div>
</header>
{fig(E, "preview_bench.png", "The workshop light on a bench, aimed at a vise", "On the bench, aimed at the work in the vise.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/workshop-light/workshop_light.py</code> ({E.ROWS} rows of strip). Ticks are kept
in this browser only.</footer>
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
