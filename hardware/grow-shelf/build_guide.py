"""
Build guide for the grow light shelf: one page, from planning the shelf to the first day of light.

The numbers come from grow_shelf.py (the shelf, the bars, the clips, the box, the light sums) and bom.csv, and the
pictures are its out/preview_*.png renders, so render_previews() has to run first. grow_shelf.py calls write() at the
end of a full run; this file only lays the page out.

The look (CSS, the tick-box script and the small SVG helpers) is the eave lights' guide's, so the guides read as a set.

Run:   ../../.venv/bin/python grow_shelf.py   ->  ... out/grow_build_guide.html
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("eave_guide", os.path.join(HERE, "..", "eave-lights", "build_guide.py"))
eave = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eave)
esc, _t, _w, _fuse, _dot, fig = eave.esc, eave._t, eave._w, eave._fuse, eave._dot, eave.fig
V2_BOARD = eave.V2_BOARD                       # relative to an out/ folder, so it works from this guide's too


# ----------------------------------------------------------------- diagrams
def wiring_svg(E, P):
    """The box: each supply's + through its level's fuse to the feed, every − to the GND bus, the board's J4 to the
    driver, and the driver's OUTs back to the feeds' − cores."""
    W, H = 980, 560
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="Controller box wiring">']
    out.append('<rect x="196" y="20" width="770" height="520" rx="12" class="encl"/>')
    out.append(_t(950, 528, "Controller box", "lab hd mut", "end"))
    GND = 500
    out.append(_w([(240, GND), (900, GND)], "g", 'stroke-width="7"'))
    out.append(_t(244, GND + 26, "GND bus: WAGO 221-415", "lab sm", "start"))
    # supplies, outside, left
    for k in range(3):
        y = 70 + 130 * k
        out.append(f'<rect x="14" y="{y}" width="150" height="96" rx="8" class="blk"/>')
        out += [_t(89, y + 30, f"Supply {k + 1}", "lab hd"), _t(89, y + 50, P["supply"]["model"], "lab sm"),
                _t(89, y + 70, "plugs into the wall", "lab sm mut")]
        out.append(_w([(164, y + 30), (250 + 12 * k, y + 30)], "p"))
        out.append(_w([(164, y + 66), (226 - 8 * k, y + 66), (226 - 8 * k, GND)], "g"))
        out.append(f'<rect x="188" y="{y + 18}" width="16" height="60" rx="4" class="gland"/>')
    # supply 1's + bus and the fuses
    FY = 110
    xs = [300, 420, 540, 660]
    out.append(_w([(250, 100), (250, 60), (xs[1], 60), (xs[1], FY - 18)], "p"))
    out.append(_w([(250, 60), (xs[0], 60), (xs[0], FY - 18)], "p"))
    out.append(_t(258, 52, "supply 1's + bus: WAGO 221-415", "lab xs", "start"))
    out.append(_dot(250, 60))
    out.append(_w([(262, 230), (330, 230), (330, 160), (xs[2], 160), (xs[2], FY + 60)], "p"))
    out.append(_w([(274, 360), (360, 360), (360, 176), (xs[3], 176), (xs[3], FY + 60)], "p"))
    out.append(_fuse(xs[0], FY, "1 A"))
    for k, x in enumerate(xs[1:]):
        out.append(_fuse(x, FY if k == 0 else FY + 90, f"{P['fuse']:g} A"))
    # the board
    out.append('<rect x="250" y="270" width="150" height="150" rx="8" class="pcb"/>')
    out += [_t(325, 305, "V2 board", "lab hd inv"), _t(325, 323, "shelf build", "lab sm inv"),
            _t(325, 352, "J4: D3 D8 D9 D10", "lab xs inv"), _t(325, 368, "5V  GND", "lab xs inv"),
            _t(262, 290, "J1", "lab xs inv", "start")]
    out.append(_w([(xs[0], FY + 18), (xs[0], 150), (270, 150), (270, 270)], "p"))
    out.append(_w([(290, 420), (290, GND)], "g"))
    # the driver
    out.append('<rect x="470" y="300" width="230" height="130" rx="8" class="blk"/>')
    out += [_t(585, 330, "Driver (stripboard)", "lab hd"), _t(585, 350, "74HCT125 + 4 × IRLB8721", "lab sm"),
            _t(585, 368, "OUT1  OUT2  OUT3  OUT4", "lab xs mut"), _t(480, 418, "GND", "lab xs", "start")]
    for k in range(4):
        out.append(_w([(400, 335 + 12 * k), (470, 335 + 12 * k)], "d"))
    out.append(_w([(400, 395), (470, 395)], "p", 'stroke-width="2"'))
    out.append(_t(436, 328, "6 wires", "lab xs"))
    out.append(_w([(500, 430), (500, GND)], "g", 'stroke-width="6"'))
    out.append(_t(508, 470, "14 AWG source bus lead", "lab xs", "start"))
    # the feeds
    for k in range(3):
        x = 780 + 60 * k
        fx = xs[k + 1]
        fy = (FY if k == 0 else FY + 90) + 18
        out.append(_w([(fx, fy), (fx, 250 + 12 * k), (x - 6, 250 + 12 * k), (x - 6, 470)], "p"))
        out.append(_w([(560 + 40 * k, 300), (560 + 40 * k, 286 - 10 * k), (x + 6, 286 - 10 * k), (x + 6, 470)], "g"))
        out.append(f'<rect x="{x - 14}" y="470" width="28" height="18" rx="4" class="gland"/>')
        out.append(_t(x, 548 - 4, f"Level {k + 1}", "lab sm"))
    out.append(_t(840, 228, "+ from its fuse, − to its OUT", "lab xs mut"))
    out.append("</svg>")
    return "".join(out)


def driver_svg():
    """One channel of the driver; the other three are the same."""
    W, H = 980, 330
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="One channel of the MOSFET driver">']
    out.append('<rect x="20" y="40" width="120" height="70" rx="8" class="pcb"/>')
    out += [_t(80, 70, "V2 board", "lab hd inv"), _t(80, 90, "J4: D3", "lab sm inv")]
    out.append(_w([(140, 75), (330, 75)], "d"))
    out.append(_dot(240, 75))
    out.append(_w([(240, 75), (240, 160)], "d", 'stroke-width="2"'))
    out.append('<rect x="230" y="160" width="20" height="44" rx="3" class="blk"/>')
    out.append(_t(258, 188, "R5 10 k", "lab xs", "start"))
    out.append(_w([(240, 204), (240, 280)], "g", 'stroke-width="2"'))
    # the buffer
    out.append('<path d="M330,45 L330,105 L400,75 Z" class="blk"/>')
    out += [_t(352, 132, "U1 74HCT125", "lab sm"), _t(352, 150, "gate 1, 5 V", "lab xs mut"),
            _t(352, 30, "OE to GND", "lab xs mut")]
    out.append(_w([(400, 75), (470, 75)], "d"))
    out.append('<rect x="470" y="65" width="56" height="20" rx="3" class="blk"/>')
    out.append(_t(498, 58, "R1 100 Ω", "lab xs"))
    out.append(_w([(526, 75), (620, 75)], "d"))
    out.append(_dot(580, 75))
    out.append(_w([(580, 75), (580, 160)], "d", 'stroke-width="2"'))
    out.append('<rect x="570" y="160" width="20" height="44" rx="3" class="blk"/>')
    out.append(_t(598, 188, "R9 100 k", "lab xs", "start"))
    out.append(_w([(580, 204), (580, 280)], "g", 'stroke-width="2"'))
    # the MOSFET
    out.append('<rect x="620" y="40" width="110" height="100" rx="8" class="blk"/>')
    out += [_t(675, 72, "Q1", "lab hd"), _t(675, 92, "IRLB8721", "lab sm"), _t(675, 110, "on a heat sink", "lab xs mut"),
            _t(628, 70, "G", "lab xs", "start"), _t(722, 70, "D", "lab xs", "end"), _t(722, 132, "S", "lab xs", "end")]
    out.append(_w([(730, 60), (880, 60)], "g"))
    out.append(_t(820, 50, "OUT1: level 1's −", "lab sm"))
    out.append(_w([(730, 125), (760, 125), (760, 280)], "g", 'stroke-width="6"'))
    out.append(_w([(200, 280), (900, 280)], "g", 'stroke-width="6"'))
    out.append(_t(770, 300, "source bus, 14 AWG, to the GND WAGO", "lab sm", "start"))
    out.append(_w([(880, 120), (940, 120)], "p"))
    out.append(_t(860, 112, "level 1's + (from its fuse)", "lab xs mut", "end"))
    out.append('<rect x="880" y="40" width="60" height="100" rx="8" class="blk"/>')
    out += [_t(910, 85, "bars", "lab sm"), _t(910, 102, "level 1", "lab xs mut")]
    out.append("</svg>")
    return "".join(out)


def level_svg(E):
    """A level from below: bars in pairs, one lead per pair to the junction, the feed in."""
    W, H = 980, 300
    out = [f'<svg viewBox="0 0 {W} {H}" class="dia" role="img" aria-label="A level\'s bars wired in pairs to the junction">']
    n = E.BARS
    y0, dy = 50, 200 / max(1, n - 1)
    for k in range(n):
        y = y0 + k * dy
        out.append(f'<rect x="60" y="{y - 9:.1f}" width="640" height="18" rx="3" class="blk"/>')
        out.append(_t(380, y + 5, f"bar {k + 1}", "lab xs mut"))
    pairs = [list(range(k, min(k + 2, n))) for k in range(0, n, 2)]
    JX = 820
    out.append(f'<rect x="{JX - 40}" y="80" width="80" height="140" rx="8" class="blk"/>')
    out += [_t(JX, 106, "junction", "lab hd"), _t(JX, 236, "+ and − WAGOs", "lab xs mut")]
    for i, pr in enumerate(pairs):
        ya = y0 + pr[0] * dy
        yb = y0 + pr[-1] * dy
        if len(pr) == 2:
            out.append(_w([(700, ya - 3), (716, ya - 3), (716, yb - 3), (700, yb - 3)], "p", 'stroke-width="2.5"'))
            out.append(_w([(700, ya + 3), (722, ya + 3), (722, yb + 3), (700, yb + 3)], "g", 'stroke-width="2.5"'))
        jy = 126 + 22 * i
        out.append(_w([(700, yb - 3), (740, yb - 3), (740, jy - 3), (JX - 40, jy - 3)], "p", 'stroke-width="2.5"'))
        out.append(_w([(700, yb + 3), (746, yb + 3), (746, jy + 3), (JX - 40, jy + 3)], "g", 'stroke-width="2.5"'))
    out.append(_w([(JX + 40, 140), (950, 140)], "p"))
    out.append(_w([(JX + 40, 150), (950, 150)], "g"))
    out += [_t(940, 128, "feed from the box", "lab xs", "end")]
    out.append(_t(380, 290, "Seen from below, the box's end to the right. A jumper joins each pair at the junction's end; "
                            "one lead a pair goes to the junction.", "lab sm mut"))
    out.append("</svg>")
    return "".join(out)


# ----------------------------------------------------------------- the page
def bom_tables(E):
    rows = E.bom_rows()
    out = []
    for per, title in (("bar", "Per bar"), ("level", "Per lit level"), ("supply", "Per supply"),
                       ("controller", "Per controller"), ("driver", "The driver board")):
        sub = [r for r in rows if r["per"] == per]
        out.append(f"<h3>{title}</h3><div class=\"scroll\"><table><thead><tr><th>Item</th><th class=n>Qty</th>"
                   "<th>What to get</th><th class=n>≈ each</th><th>Notes</th></tr></thead><tbody>")
        for r in sub:
            usd = f"${r['approx_usd']}" if r["approx_usd"] else ""
            out.append(f"<tr><td>{esc(r['item'])}</td><td class=n>{esc(r['qty'])}</td><td>{esc(r['spec'])}"
                       f"<div class=mut>{esc(r['where'])}</div></td><td class=n>{usd}</td><td>{esc(r['notes'])}</td></tr>")
        out.append("</tbody></table></div>")
    return "".join(out)


def wire_numbers(E):
    """Which wire, counted from the front, each bar hangs on."""
    ys = E.mesh_ys()
    return [ys.index(y) + 1 for y in E.bar_ys()]


def steps(E, P):
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    wires = ", ".join(str(k) for k in wire_numbers(E))
    ja, jb = (E.mesh_ys().index(y) + 1 for y in E.junction_ys())
    clips = len(E.clip_xs())
    entries = "".join(f"<li><b>{k + 1}.</b> {esc(e)}</li>" for k, e in enumerate(E.ENTRIES))
    S = []
    S.append(("plan", "Plan the shelf", f"""
<p>Open the <a href="{esc(L['planner'])}">shelf planner</a> and put in your shelf, your strip and what you're growing.
It gives the bars per level, the light the plants get and the DLI, the brightness to run at, a supply and a fuse per
level, the parts to print and the ESPHome lines.</p>
<p>The default is a 48 × 24 in (1219 × 610 mm) four-shelf rack with its shelves {f0(E.SHELF_GAP / 25.4)} in apart.
The top shelf holds the box and the supplies, and the three below are lit. Each level has {E.BARS} bars of
{f0(E.BAR_L)} mm, {f0(P['watts'])} W in all, on a {P['supply']['model']}. With the plants' tops
{f0(E.PLANT_GAP)} mm under the LEDs, they get about {f0(P['ppfd'])} µmol/m²/s on average at full. That's a DLI of
about {P['dli']:.1f} over a {E.PHOTOPERIOD:g} h day. White side panels add about a fifth.</p>
<p class="note">These are estimates from the strip's watts and an assumed 1.8 µmol/J. Nothing has been measured on a
real shelf yet. Step 10 measures yours.</p>
<h3>Measure your shelf first</h3>
<ul class="check">
<li>The mesh wires run along the shelf (left to right), about {E.WIRE_D:g} mm thick and {E.MESH_PITCH:g} mm apart.
The clips' jaws are made for that. If yours differ, set <code>WIRE_D</code> and <code>MESH_PITCH</code> and run the
model again.</li>
<li>The trusses under the mesh are no deeper than {f0(E.TRUSS_D)} mm, so the bars hang clear of them.</li>
<li>The posts are 1 in (25.4 mm), for the post clips.</li>
</ul>"""))

    S.append(("print", "Print the parts", f"""
<div class="two">{fig(E, "preview_clip.png", "A bar clip on a shelf wire, holding the channel", "Bar clip: the jaw snaps onto a wire, and the channel snaps up into the cradle.")}
{fig(E, "preview_junction.png", "The junction clip on two wires with its WAGOs", "Junction clip: two jaws, two WAGO 221-415s.")}</div>
<ol>
<li><b>PLA fit check first:</b> <code>grow_shelf_pla_fit_check.3mf</code>. That's two bar clips, a junction clip, a
post clip and two risers on one plate. On your shelf, a clip should snap sideways onto a wire and stay put when you
pull down on it. A length of channel should snap up into two clips. Both WAGOs should push into the junction. The
risers should stack.</li>
<li><b>Then PETG:</b> <code>grow_shelf_petg_set.3mf</code>. That's {E.LEVELS * E.BARS * clips} bar clips, {E.LEVELS}
junction clips and {E.LEVELS} post clips on two plates, a plate of nine risers, then the box and the lid. The
bars reach about 40 °C, and PLA creeps under a steady load when it's warm.</li>
<li><b>Risers:</b> four go under each tray for each 25 mm step, so print the risers plate as often as you need. They're
away from the heat, so PLA is fine for them.</li>
<li>No supports. The clips print on their sides, the risers peg up, the box floor down and the lid face down.</li>
<li>Press the 12 heat-set inserts into the box: four in the corner bosses, four in the board's standoffs and four in
the driver's.</li>
</ol>"""))

    S.append(("board", "Build the V2 board, shelf build", f"""
<p>Follow the <a href="{V2_BOARD}">V2 board's build guide</a> with its MR16 column, and leave out Q1, R3, R5 and J2.
Only the board's power and the XIAO are used. The lights are switched on the driver instead.</p>
<ul>
<li>Fit J1 and its plug, F1, D1–D4, C1, U1 (the R-78E5.0-1.0), D6, the XIAO's headers, U2, C2 and R4.</li>
<li>D5, the TVS, is optional. JP1 can stay empty: nothing uses J2.</li>
<li>Solder six 150 mm wires into J4: <b>D3, D8, D9, D10</b>, a <b>5V</b> hole and a <b>GND</b> hole. Colour them,
or label both ends. They go to the driver's input header.</li>
</ul>
<p class="note">D3, D8, D9 and D10 switch levels 1 to 4. None of them is a strapping pin, so the XIAO boots the same
whatever the driver does. The driver's pull-downs keep every level off until the firmware runs.</p>"""))

    S.append(("driver", "Build the driver", f"""
<div class="fig wide">{driver_svg()}</div>
<p>One channel is drawn above; build four, one per level. They share U1, one 74HCT125 with its four gates, and the
source bus. The fourth channel is for a fourth level.</p>
<ol>
<li><b>Cut the board</b> to 80 × 56 mm and drill a 3.2 mm hole 4 mm in from each corner.</li>
<li><b>U1 in a socket</b>, with 100 nF across pins 14 (5 V) and 7 (GND). Tie its four OE pins (1, 4, 10, 13) to
GND, so every gate is always on.</li>
<li><b>Inputs:</b> a 6-pin header for the wires from J4. D3, D8, D9 and D10 go to the gates' inputs (pins 2, 5, 9,
12), each with 10 k to GND (R5–R8).</li>
<li><b>Gates:</b> each gate's output (pins 3, 6, 8, 11) goes through 100 Ω (R1–R4) to its MOSFET's gate, with
100 k from the gate to the source bus (R9–R12).</li>
<li><b>MOSFETs</b> stand in a row, 13 mm apart, each with a clip-on heat sink. A heat sink is live (it's on the
drain), so the four mustn't touch each other or anything else.</li>
<li><b>Heavy current.</b> The stripboard's tracks can't carry 8 A. Solder a 14 AWG bus wire along the four source
legs to the 2-pole GND terminal, and lay 14 AWG along each drain's track to its OUT terminal.</li>
<li><b>Cut the tracks</b> between channels and under U1, then check with a meter. No drain should touch the source
bus, and no input should touch 5 V.</li>
</ol>"""))

    S.append(("bars", "Make the bars", f"""
<p>{E.LEVELS * E.BARS} bars for the default rack, each a {f0(E.BAR_L)} mm length of 17 × 7 mm channel with
{f0(E.BAR_L - 12)} mm of strip inside.</p>
<ol>
<li>Wipe the inside of the channel with alcohol. Cut the strip at its marks, just short of the channel, peel the
backing and press it down along its whole length.</li>
<li><b>In pairs.</b> On one bar of each pair, solder a 2-core 18 AWG lead, about 300 mm, to the strip's + and −
pads at one end. Join its partner at the same end with a 120 mm jumper. Both strips are then fed from their own
ends, not through each other.</li>
<li>Sleeve the joints in heat-shrink. Drill a 5 mm hole in the end cap and bring the lead and the jumper out through
it. Push the caps on.</li>
<li>Test each pair on a 12 V supply before it goes up.</li>
</ol>"""))

    S.append(("hang", "Hang the bars", f"""
<div class="two">{fig(E, "preview_clip_end.png", "A bar clip from the end", f"End on: the bar hangs {f0(E.DROP)} mm under the wire, below the trusses, LEDs down.")}
{fig(E, "preview_level.png", "A level from below with its bars, clips and junction", "A level from below, near the box's end: the bars, their clips, the junction and the feed coming down the post.")}</div>
<ol>
<li><b>Which wires.</b> Count the mesh wires from the front, starting at 1. The bars hang on wires
<b>{wires}</b>, which spreads them evenly over the depth. The planner gives the wires for other bar counts.</li>
<li><b>Two clips per bar</b>, {f0(E.BAR_L / 2 - E.CLIP_IN)} mm each side of the shelf's centre, clear of the trusses.
Push each clip sideways onto its wire until it snaps over. Pull down on it: it shouldn't move.</li>
<li>Line each bar up under its two clips, the end with the lead toward the box's side (the right as you face the
shelf), and push it up until both cradles snap over it.</li>
<li>Put every level's bars up the same way round, with the leads at the right.</li>
</ol>"""))

    S.append(("level", "Wire each level", f"""
<div class="fig wide">{level_svg(E)}</div>
<ol>
<li>Snap the junction clip onto wires <b>{ja} and {jb}</b> from the front, at the right-hand end, past the bars'
ends. Push its two WAGO 221-415s up into the pockets, levers down: + at the back, − at the front.</li>
<li>Strip 11 mm of each pair's lead. Red goes to the + WAGO and black to the −. Lay the leads along a wire with
zip ties.</li>
<li>Run a 2-core 14 AWG feed from the box down the back right post. Hold it in a post clip per level, then lead it
under the shelf to the junction. + goes to the + WAGO, − to the − WAGO. Leave the box end loose for now.</li>
<li>Zip-tie across the junction's channel to hold the WAGOs in.</li>
</ol>"""))

    S.append(("box", "Wire the box", f"""
<div class="two">{fig(E, "preview_box_open.png", "The controller box, open", "Inside: the V2 board, the driver, two WAGOs and the fuses.")}
{fig(E, "preview_box_closed.png", "The controller box, closed", "Closed: the glands along the back, slots over the boards.")}</div>
<div class="fig wide">{wiring_svg(E, P)}</div>
<ol>
<li><b>The glands,</b> left to right from inside:<ol class="tight">{entries}</ol> Each is a strain relief. Tighten
it on its cable after the wiring is done.</li>
<li>Screw the V2 board and the driver to their standoffs, M3 × 6. Lay the WAGOs in their pockets and zip-tie the
fuse holders to the rack.</li>
<li><b>Supplies.</b> Cut each supply's DC plug off. If its lead has more than two cores, find + and − with a meter
before you cut. Bring each lead in through its gland. Every − goes to the GND bus. Supply 1's + goes to its + bus,
which feeds level 1's fuse and the board's 1 A fuse. Supplies 2 and 3 go straight into their levels' fuse holders,
in a butt splice.</li>
<li><b>Feeds.</b> Each fuse's outgoing lead joins its level's feed + core in a butt splice. Each feed's − core goes
to its OUT terminal on the driver.</li>
<li><b>Board and driver.</b> The board's 1 A fuse goes to J1 +, and J1 − to the GND bus. The six J4 wires go to the
driver's input header. The driver's 14 AWG source lead goes to the GND bus.</li>
<li>Leave every fuse out for now. Tie the box to the top shelf through its floor's slot pairs, with a zip tie round a
wire at each corner.</li>
</ol>
<p class="note">The GND bus joins the driver's ground to the board's through J4, which bypasses one of the board's
bridge diodes. That does no harm here, and keeps the gate drive's ground solid.</p>"""))

    S.append(("firmware", "Flash it and set the day", f"""
<p>The firmware is in the repository's <code>firmware/</code> folder: <code>grow-shelf.yaml</code> with
<code>packages/grow.yaml</code> (the day) and <code>packages/grow_level.yaml</code> (one per level). Copy the
planner's <code>packages:</code> lines into <code>grow-shelf.yaml</code>, add a <code>grow_shelf_api_key</code> to
<code>secrets.yaml</code>, and flash it over USB the first time: <code>esphome run grow-shelf.yaml</code>.</p>
<p>In Home Assistant, the controller shows:</p>
<ul>
<li><b>Level 1, Level 2, Level 3:</b> dimmable lights. Brightness is linear, so 60 % is 60 % of the light.</li>
<li><b>Lights on at, Day length, Sunrise fade:</b> the day. Each level fades up from the start time, and fades out so
it's dark when the day ends. Set the brightness each level runs at once; the day keeps it.</li>
<li><b>Follow the day:</b> on by default. Turn it off to run the levels by hand. Turning a level off by hand while it's
on holds until the next sunrise or sunset.</li>
<li><b>Each level's PPFD, DLI today and light today:</b> worked out from the planner's PPFD, or your PAR meter's, and
the brightness. They reset at midnight, and when the controller restarts.</li>
<li><b>Daytime:</b> on through the day.</li>
</ul>
<p class="note">The controller keeps the day on its own clock, which Home Assistant sets. If Home Assistant is down,
the lights still follow the day. After a power cut, they wait for the clock before coming back on.</p>"""))

    S.append(("light", "First light", f"""
<ol>
<li>Fit the board's 1 A fuse and plug in supply 1. The XIAO starts, joins Thread and shows up in Home Assistant.</li>
<li>Fit level 1's {P['fuse']:g} A fuse. Turn level 1 on at 10 %, then 100 %. Check every bar lights. If none do,
check that level's OUT wire and its − core.</li>
<li>Do the same for each level. Then run them all at full for half an hour. The channels get warm, about 40 °C.
The heat sinks should stay cool enough to touch.</li>
<li><b>Measure.</b> A PAR meter on the plants' tops at full, in the middle of a tray and at an end, tells you the real
PPFD. Put the middle-and-end average into each level's <code>ppfd</code> and flash again. A light meter app gives a
rough figure: lux ÷ 70 is about µmol/m²/s for white LEDs.</li>
<li><b>Height.</b> Start seedlings close: put the trays on risers so their tops are
{f0(E.PLANT_GAP)} mm under the LEDs. Take a riser step out as they grow, and move the shelf up a 1 in step when the
risers are all out. Watch for stretching (too little light) or bleached leaves (too much).</li>
<li>Set the day length and the brightness for your crop, and close the lid with its four screws.</li>
</ol>"""))

    S.append(("bom", "What to buy", bom_tables(E) + """
<p class="mut">The printed parts and their weights are in <code>out/bom.md</code>. The planner works out the counts
for your shelf.</p>"""))
    return S


def write(E, path):
    P = E.light_plan()
    S = steps(E, P)
    L = E.LINKS
    f0 = lambda v: f"{v:.0f}"  # noqa: E731
    glance = [
        (f"{E.LEVELS} × {E.BARS}", "levels × bars"),
        (f"{f0(P['watts'])} W", "a level at full"),
        (f"≈{f0(P['ppfd'])}", f"µmol/m²/s at {f0(E.PLANT_GAP)} mm"),
        (f"≈{P['dli']:.1f}", f"DLI over {E.PHOTOPERIOD:g} h"),
        (P["supply"]["model"], "a supply a level"),
        (f"{E.RISER[2]:.0f} mm", "a riser step"),
    ]
    toc = "".join(f'<li><a href="#{sid}">{esc(title)}</a></li>' for sid, title, _ in S)
    body = "".join(
        f'<section class="step" id="{sid}"><div class="step-head"><div><div class="n">Step {k + 1}</div><h2>{esc(title)}</h2></div>'
        f'<label class="donebox"><input type="checkbox"> Done</label></div>{content}</section>'
        for k, (sid, title, content) in enumerate(S))
    js = eave.JS.replace("eave-guide-v1", "grow-guide-v1")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Grow light shelf: build guide</title>
<style>{eave.CSS}
:root {{ --accent: #3f7d3a; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --accent: #7cc46f; }} }}
:root[data-theme="dark"] {{ --accent: #7cc46f; }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">Open lighting · grow light shelf</div>
  <h1>Grow light shelf: build guide</h1>
  <p class="lede">LED bars on printed clips under the shelves of an ordinary wire rack, lighting the seed trays below.
  A box on the top shelf holds the Spotlight V2 board and a four-channel MOSFET driver. Home Assistant runs it through
  ESPHome over Thread, and the controller keeps the day: the lights fade up and down on time, and it counts each
  level's hours and DLI.</p>
  <div class="links"><a href="{esc(L['viewer'])}">3D model</a><a href="{esc(L['planner'])}">Shelf planner</a>
  <a href="{V2_BOARD}">V2 board build guide</a></div>
</header>
{fig(E, "preview_rack.png", "The grow light shelf with trays on three levels", "Three lit levels, the box and the supplies on the top shelf.")}
<div class="glance">{"".join(f'<div><b>{a}</b><span>{esc(b)}</span></div>' for a, b in glance)}</div>
<div class="layout">
<nav class="toc" aria-label="Steps"><div class="prog"></div><ol>{toc}</ol></nav>
<main>{body}
<footer>Generated by <code>hardware/grow-shelf/grow_shelf.py</code> ({E.BARS} bars of {f0(E.BAR_L)} mm a level). Ticks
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
