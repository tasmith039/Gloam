# Landscape Spotlight

This is **V1**, the compact one-tube design, finished as a design on 2026-12-03.

Waterproof 12 V garden light. It has one housing and one seal: a printed body, bezel, glare
shroud, ground stake and tilt knob, with a bought glass lens and O-ring. One of three printed
inserts goes inside:

- **Ring insert**: an electronics sled plus a ring holder. A XIAO ESP32-C6 drives either ring
  type, controlled from Home Assistant (ESPHome over Thread, see [`firmware/`](../../firmware/README.md)). The light is a soft,
  wide wash, not a beam.
  - **RGBW ring**: SK6812, 16 pixels. Gives warm white or any colour.
  - **WW ring**: a plain 12 V warm-white LED ring, dimmable.
  The two rings use the same sled, holder, boards and most of the wiring.
- **Pixel insert**: a pixel sled plus a pixel bracket for five 12 mm bullet pixels (WS2811,
  12 V) cut from a string. Same boards as the ring insert, same soft wash, any colour.
- **MR16 insert**: a bulb carrier for a plain GU5.3 MR16 bulb. There are no electronics, and
  the bulb is on whenever the 12 V is.

There's also a **tee pod**: a sealed junction for where the 12 V run branches, with six
glands in its floor, two WAGO lever connectors inside and a one-piece domed lid that screws
over its neck. See Tee pod below.

**Status (2026-11-27):** concept 0.4. The 3D model, the viewer, a PLA fit-check print file
(`out/spotlight_pla_fit_check.3mf`), a bill of materials and ESPHome configs exist. The
PLA fit check is printed and fits well, except the gland: its hole was too small and the
back too thick for the locknut. The glands are 1/4 in NPT nylon ones (XHF), so the body now
has a 14.6 mm gland hole, a 2 mm spot in the back round it for the thick locknut, and 4 mm
side walls instead of 8 mm, so plate 2 needs printing again. The glass clips also came after the first print, so plate 1 does too.
Plate 3 is the pixel insert, which fits the body already printed. The tee pod (plate 4) is new and not printed yet; its top is now a one-piece
domed lid, so rain runs off.

**2026-12-03: the body is 50 % longer.** It's 36 mm longer (107.5 mm from the back to the front
face instead of 71.5), for room for wire and WAGOs behind the light engine. The lens, bezel,
shroud, ring, pixels and bulb all moved forward with the front, so the light looks the same; the
back wall, gland, tilt tab and the boards on the sleds' cards stayed where they were. The pixel
bracket lost its hood, and the bulb carrier's funnel now hangs from the tube wall. Plates 2 and
3 need printing again; plate 1 (the fit test) hasn't changed.

**2026-12-03: the pixel sled is a card that clips to the bracket.** The first print's sled
tube was cut off by hand, so the sled is now just its card, with rails along its edges that
ride the bore, and it prints flat. Its top end is an arrow that snaps through a slot in the
bracket's panel, so the bracket and card go in and out as one piece. The pixel holes are
12.0 mm (11.8 mm was still too tight), and the wires under the board come through four 6 mm
holes instead of 2.6 mm holes and slots. Plate 3 has both changes.

Open the viewer at
`out/spotlight_viewer.html` to:

- switch between the RGBW ring, WW ring, pixels, MR16 bulb and the tee pod
- orbit, explode, cut away and set the aim
- turn the lamp on, and pick a colour for the RGBW ring or the pixels

```bash
cd hardware/spotlight-v1 && ../../.venv/bin/python spotlight.py
```

This writes:

- `out/spotlight_viewer.html` (from `viewer_template.html`)
- `out/spotlight_pla_fit_check.3mf`, a Bambu Studio project for the P2S with PLA settings
  (see Printing)
- static previews (`out/preview_<rgbw|ww|pixel|mr16|tee>_<assembled|section>.png`)
- `out/bom.md` and `out/digikey_<rgbw|ww|pixel|mr16|tee>.csv`, the bill of materials (see
  Bill of materials)

It also prints interference checks: head parts against each other for each version, the
head against the stake at every 15° aim step, and the tee pod's parts against each other and
the stake.

The slicer settings come from `bambu_p2s_pla_petg.config`: filament 1 is Bambu PLA Basic,
filament 2 Bambu PETG Translucent (only the sample lens uses it). `make_bambu_config.py pla petg`
rebuilds it from the P2S project settings in `../common` and Bambu Studio's own
filament profiles; name one filament (`pla`, `asa`) for a single-filament file.

## How it seals

One face seal. A 57 x 2 mm O-ring sits in a groove (2.6 x 1.5 mm, 25 % squeeze) in the body's
lens seat. The threaded bezel clamps the 63.5 x 3 mm glass down onto it. The thread sits
outside the seal and never has to keep water out. The back is printed closed with the body,
and the only other opening is a 1/4 in NPT cable gland for a round cable. Six drain slots in the
bezel lip stop rain pooling on the glass when the light points up, and six weep ducts in the
body let out whatever gets past the glass edge (below).

**Glass clips.** Three snap clips in the body hold the glass in its seat while the bezel is
off, so it can't drop out when the head is tilted.
- Each clip is a finger cut free from the lens counterbore wall, with a hook that reaches
  0.5 mm over the glass edge.
- Fitting the glass: drop the O-ring in its groove and press the glass straight in. The 45°
  tops of the hooks push the clips out, and they snap back over the glass.
- Taking it out (to swap an insert): push one hook outward with a fingernail or a small
  screwdriver, and tip the glass out from under the other two.
- The hooks sit just above the glass on an unsqueezed O-ring, so it has a little play with the
  bezel off. A groove under the bezel lip clears them, and the lip clamps the glass inside
  them, right over the O-ring.
- Why the body and not the bezel: the bezel turns as it screws on. Anything on it that
  reached behind the glass would need a groove all the way round the seat, right where the
  O-ring groove's outer wall is.

**Weep ducts.** The bezel's drain slots carry rain off the glass, but they cross the glass
edge, so some water runs over it into the gap between the glass and the body rim, and into
the clip slots. That's outside the O-ring, so it can't get in, but the drains' floor is the
glass's top face. Without a way out, about 0.65 ml would sit there for good, down to the
clip slots' floors 7.5 mm below the rim, freezing in winter and growing algae.
- Six 4 mm slots run through the body's thread, one at each clip and one halfway between
  each pair. Each goes from the front face down past the bezel's lower edge. The bezel
  covers them, so each is a duct, and it ends 1.3 to 2.6 mm below the bezel on the 45° step
  under the thread. Water drips off there onto a fin or the tilt tab.
- At a clip, the duct opens the back of the clip's slot, with its floor just behind the
  finger. The duct is narrower than the finger, so the wall behind the finger's two ends
  still stops it bending more than 0.6 mm.
- Between clips, the duct opens the gap round the glass edge, 0.2 mm clear of the glass.
- The groove under the bezel lip (it clears the hooks) sits right over the glass edge and
  links all six ducts with the drains, so water on the rim has a real channel to run along,
  not just the thin gap.
- They run toward the back of the light, which is downhill at any aim above level. The one
  at the bottom (the tilt tab side) is also the lowest point of the rim at every aim short
  of straight up. Pointed straight up, the rim is level and each pocket drains down its
  nearest duct.
- What stays wet: the 0.3 mm gap round the glass edge holds a film of water by capillary
  action after rain. That's fine, since the O-ring keeps it out. Nothing deeper than that
  can stand anywhere on the wet side. `checks()` tests it: it splits the air outside the
  O-ring into connected pockets and fails if any of them doesn't reach below the bezel.

## Ring insert

```
12 V DC in (gland) -> input board: polyfuse, Schottky bridge, 470 uF
   |-- 12 V -> 5 V / 1 A regulator +--> XIAO ESP32-C6 (5 V pin) ---- Wi-Fi / Thread -> Home Assistant
   |                              |         |
   |                              |    driver board: 74HCT125 (+ TN0702 MOSFET for WW)
   |                              |         | data (RGBW)          | switched - (WW)
   |                              '--> 5 V -> RGBW ring            |
   '------------------------------------ 12 V -> WW ring + --------'
```

- **One insert, either ring.** An RGBW ring takes 5 V, ground and level-shifted data. A plain
  WW ring takes 12 V on its + and the MOSFET on its −. You solder only the two or three wires
  your ring needs, and set the matching light in ESPHome:
  - RGBW: an addressable RGBW light.
  - WW: a PWM monochromatic light.

  An addressable warm-white ring also works, wired like the RGBW.
- **Ring size.** The holder's deck has a pocket for rings up to 45 mm across
  (`RING_POCKET_D`). The 16-pixel SK6812 ring is 44.5 mm. The WW ring in the model is
  44 mm, as a placeholder until we pick a real one.
- **A wash, not a beam.** The ring sits about 20 mm behind a frosted lens, inside the holder's
  white printed walls, so it reads as one soft glow that spreads wide.
- **Heat.** Cap either ring at about 2 W in firmware (the ESPHome configs do). A full-white RGBW ring would draw about
  6 W, which is too much heat for a sealed head.
- **RGBW data.** 330 ohm in the data line (on the driver board) and 1000 uF across the ring's 5 V
  (on the regulator board, where its wires leave).
  The level shifter is there because the ring expects about 3.5 V for a high signal at 5 V,
  and the C6 puts out 3.3 V.
- **Power.** Stay on 12 V DC. Every smart version has the four-diode input bridge, so the
  cable's wires can go either way round. On the ring versions 12 V AC would also work with a
  1000 uF cap; the pixel board has no room for one that size. Keep the pixels on the board's
  12 V and ground, not the cable's: that keeps them behind the fuse and the bridge, and on the
  same ground as their data. The 12 V must stay on all the time, because the ESP32 does
  the switching; take any timer or photocell off the run.
- **Firmware.** ESPHome over Thread, in [`firmware/`](../../firmware/README.md). Thread is a mesh,
  so the lights relay for each other down a long run, and only the light nearest the house
  needs Wi-Fi. Flash over USB before closing the head; updates after that go over Thread.
  WLED doesn't support Thread.
- **Layout.** The sled stands on the back wall. Three boards cut from plain perfboard, laid out
  hole by hole in `spotlight.py` (`RB_BOARDS`, `RB_PARTS`, `RB_RUNS`, `RB_WIRES`), the data the
  3D model, its fit checks and the build guides all use. `rb_layout_check()` fails if a hole is
  used twice or hidden under a part, a run on the back skips a hole, or a net is broken or joined
  to another. **Build guides, hole by hole:**
  [RGBW](out/ring_board_guide_rgbw.html) and
  [WW](out/ring_board_guide_ww.html) (`ring_board_guide.py` →
  `out/ring_board_guide_rgbw.html`, `out/ring_board_guide_ww.html`).
  - Top face of its centre card: the XIAO, taped flat with its antenna toward the back, and
    above it the driver board (12 × 8 holes) with the 74HCT125 lying across the card. Gate 1
    lifts D0 to 5 V for both rings; the RGBW ring gets it through 330 Ω, the WW ring's TN0702
    through 100 Ω, with 10 kΩ holding the gate low while the XIAO boots.
  - Underside, side by side: the regulator board (5 × 11) with the R-78E standing, and the input
    board (5 × 11) with the polyfuse, the four 1N5819s and the 470 µF standing.
  - Two slots through the card beside the boards: 5 V and ground go up to the driver board on
    the −x side, and the ring's data (RGBW) or switched − (WW) comes down on the +x side. The
    driver board passes 5 V and ground on to the XIAO's pads.
  - The ring holder sits on the sled rim. Its deck has a slot for the ring wires.
  - The sled's two card slots moved with this layout (2026-12-07). Plate 2 of the PLA fit-check
    3MF has the new sled (about 4 h 31 min, 164 g in the Bambu CLI); reprint the sled from it
    before building a ring insert.
- **Damp.** Conformal-coat the boards and add a silica gel pack.

## Pixel insert

For 12 mm bullet pixels (WS2811, 12 V) cut from a string.

- **Why it has its own sled.** A bullet pixel is about 37 mm from dome to tail: a 30 mm body
  behind the flange, and 7 mm of flange and dome in front. That's too long to sit above the
  ring sled's centre card. So the pixel sled is a card on a chord near the top (+Y), with
  the electronics on its far face, and the pixels hang down through the rest of the bore.
  Rails along the card's two edges, on the pixel side, ride the bore. (The first print had a
  tube round it, which was cut off by hand.)
- **One whole perfboard, hole by hole.** Everything goes on a single 2 × 1.5 in (50.8 × 38.1
  mm) ElectroCookie mini board, uncut. Like a breadboard, each of its 17 columns has its A–E
  holes joined into one strip on the back and its F–J holes into another, so the layout is
  fixed hole by hole. **The [build guide](out/pixel_board_guide.html)
  shows every hole**; `pixel_board_guide.py` draws it from the layout in `spotlight.py`
  (`PX_LEADS`, `PX_BUSES`, `PX_WIRES`, `PX_BELOW`), the same data the 3D model and
  `px_layout_check()` use. That check fails if a hole is used twice or hidden under a part,
  if a strip ends up carrying two things, or if a connection is missing. Nothing needs
  cutting. Seen from the component side, with column 1 (the end toward the lens) on the left:
  - The XIAO is off the board, among the pixels (not placed yet); its 5 V, ground and D0 come
    up through the card into B8, J17 and J16.
  - The R-78E stands in E3–E5, marking toward row A, so its body leans over the centre gap,
    where the bore leaves the most height. If it rubs, it can lie flat into B3–B5 instead:
    same strips.
  - The bridge's four 1N5819s lie in rows G, H and J of columns 1–9. The polyfuse stands in
    G1–G2, between the cable's + (column 2, which comes up into I2) and the bridge (column 1).
  - The 74HCT125 straddles the centre gap in columns 11–17, notch toward column 17. Gate 1
    shifts the data; bare wire along G11–G14 grounds gate 2, and bare wire along A11–A17
    feeds pin 14 and turns gates 3 and 4 off.
  - The 470 µF (the 8 × 20 mm EEU-FR1E471L; a 10 mm one would hit the bore) lies over the
    bottom half of columns 10–17, with its leads in D9 and B7.
  - Columns 7, 8 and 9 (bottom half) are the ground, 5 V and 12 V strips.
  - The board sits on the card on its trimmed solder tails and thin tape, from just off the
    back wall to about 30 mm short of the bracket. Nothing of the sled is between it and the
    bore; its corners have 2.1 mm to the bore.
- **The polyfuse stands on the board.** Bourns gives the MF-R050 as up to 13.7 mm from its
  kinks to its top, and the model has about 9.7 mm under the body's bore there, so `checks()`
  flags it. A dry fit, with the sled slid into the body, went in, so the model is short of the
  real room there by at least 4–5 mm; that's unresolved, and the fuse's real height would show
  where. The build guide has you solder one lead and test-fit again on the finished board. If it rubs, a wire link goes in G1–G2
  and the fuse goes inline in the cable's + wire under the card, in heat-shrink.
- **Room above the board.** The board is 50.8 mm long, and since the body got 36 mm longer
  the sled has 81.5 mm between the body's back wall and the bracket. So the board ends about
  30 mm short of the bracket, and the card side above it is free for wire and WAGOs. (Before,
  the board's top end went up into a hood on the bracket.) The pixels' tails end just above
  the board's end, on the other side of the card, and the pixels stay 11 mm behind the glass.
- **Five pixels**, three over two, clip into 12.0 mm holes in the bracket's 1.5 mm panel from
  the front. Bullets are sold for a 12 mm hole in material up to 1.5 mm thick. On the P2S,
  12.3 mm holes printed too loose for these, and 11.3 mm and 11.8 mm too tight. The domes end
  about 11 mm behind the frosted
  lens, inside white walls, so they blend into one wash. Pixel positions are in `PX_POS`.
- **Why the pixels sit off-centre.** The pattern is 6.25 mm toward the bottom of the circle,
  away from the card. Each pixel's 30 mm body hangs behind the panel, and the top row's bodies
  have to clear the card. They have 4.25 mm, enough for the bullets' spring clips and a little
  play. The first print had only 1.25 mm, and the card showed through the top holes.
- **Clip.** The card's top end is a 6 mm arrow: two prongs, freed by slits 10 mm down into
  the card, go up through a slot by the edge of the bracket's panel and snap over its front
  face with 0.8 mm barbs. The bracket rests on the card's top edge either side of the arrow.
  So the bracket only sits one way (row of three toward the card), and the bracket, card and
  board go in and out of the body as one piece. Each prong flexes 0.5 mm in going through,
  about 1 % strain, which PLA, PETG and ASA all take. To take them apart, pinch the two tips
  together from the front. If it doesn't hold, glue it. Print the sled and bracket together:
  an older bracket has no slot through its panel.
- **Schematic.** [Pixel Light Schematic](pixel_schematic.html)
  (`pixel_schematic.html`) is the functional diagram: how the parts connect, with power and
  data lighting up as a colour change travels from Home Assistant to the pixels. It shows the
  normal circuit, with the four-diode bridge, for a plain board.
- **Signal paths.** Each signal (12 V in, 5 V, pixel data, ground) traced hop by hop, with dots
  moving the way it flows: [on the board](out/pixel_signal_paths.html)
  (`pixel_signal_paths.py` → `out/pixel_signal_paths.html`, over the build guide's drawing) and
  [on the schematic](out/pixel_schematic_signals.html) (`pixel_schematic_v1.ts`
  → `out/pixel_schematic_signals.html`, drawn with the V2 board's schematic tools). Both read
  `out/pixel_netlist.json`, which `pixel_netlist.py` builds from the board layout and checks
  hole by hole, and the signals in `signals_v1.json`. Run
  `../../.venv/bin/python pixel_netlist.py && ../../.venv/bin/python pixel_signal_paths.py && node pixel_schematic_v1.ts`.
- **Wiring.** The ring insert's circuit, less the MOSFET. Every wire from below comes up
  through the card into its hole:
  - The light's cable: + into I2, − into H9. The bridge makes either way round work.
  - The first pixel's cable ends under the card: 12 V into A9, ground into J11 and
    data into I10. R1 (330 Ω) is on the board, J15 to J10. Use the string's input end (arrows
    pointing away), and read the DI and GND pads inside the clear bullet rather than trusting
    the colours: on the first light's string, red is 12 V, green is data and white is ground.
  - The XIAO's lead: 5V into B8, GND into J17 and D0 into J16. D0 is the corner pad at the
    USB-C end, across from 5V.
  - Each one is pushed up from the pixel side through the card and into its board hole once
    the board is taped on. The card has one 6 mm hole per group, chamfered on the pixel side,
    so a wire only has to find the board's hole: I2; H9, I10 and J11 (one diagonal slot); A9
    and B8; J16 and J17 (`PX_CARD_HOLES`).
  - Data comes from the level shifter (5 V data, which 12 V WS2811 pixels like better than
    the C6's 3.3 V). The XIAO drives it from D0, as in `firmware/packages/pixel.yaml`.
  - In ESPHome it's an addressable RGB light (WS2811, 5 LEDs).
- **The string's links.** Pixel strings usually have about 100 mm of cable between pixels,
  and five pixels' worth won't fit tidily. Cut the links short and solder them (the model
  shows short links under the tails), or coil the spare in the 17 mm between the pixel tails
  and the back wall.
- **Heat.** Cap them at about 2 W in firmware like the rings; five 12 V pixels can draw
  around 3 W at full white.

## Will the boards fit?

The model has every board part at its real size, from the makers' figures, and `checks()`
fails if anything overlaps or comes within 0.4 mm of the body's bore. It counts the mounting:

- **Perfboard** sits on 1.5 mm of trimmed solder tails and tape, and is 1.6 mm thick. Its
  component side is 3.1 mm off the card.
- **The XIAO** is taped flat with 1 mm foam tape and wired to its pads, no headers. It's about
  5 mm over its USB-C socket (a retailer's figure; Seeed doesn't give one), so 6 mm off
  whatever it's taped to: the ring sled's card, or the pixel sled's perfboard.
- **The R-78E** is 11.6 × 8.5 × 10.4 mm, its pins 2.0 mm behind the marking face (RECOM's
  drawing). It stands on the ring sled's regulator board and in E3–E5 on the pixel sled's
  perfboard.
- **The 470 µF capacitor** stands on the ring sled's input board: the EEU-FR1E471, 10 × 12.5 mm.
  On the pixel sled it lies on the perfboard, and only the 8 mm-wide EEU-FR1E471L (8 × 20 mm)
  fits there.
- **The 74HCT125** is a DIP-14, up to 5.08 mm tall. The fuse is up to 13.7 mm tall standing,
  and about 4 mm folded flat.

| Sled | Part | Off the card | Room to the wall |
| --- | --- | ---: | ---: |
| Ring | XIAO | 6.0 mm | 9.7 mm |
| Ring | Driver (74HCT125, 0.1 µF standing) | 8.6 mm | 2.9 mm |
| Ring | Regulator (R-78E, RGBW's 1000 µF standing) | 14.6 mm | 10.9 mm |
| Ring | Input (fuse, bridge, 470 µF standing) | 16.8 mm | 8.2 mm |
| Pixel | The perfboard's corners | 3.1 mm | 2.1 mm |
| Pixel | 74HCT125, in the middle | 8.2 mm | 5.6 mm |
| Pixel | Bridge diodes, lying | 6.2 mm | 1.6 mm |
| Pixel | R-78E, standing in E3–E5 | 13.5 mm | −0.13 mm |
| Pixel | 470 µF lying | 11.6 mm | 0.70 mm |

The wall is the sled's tube for the ring sled, and the body's bore for the pixel sled, which
is just a card.

The pixel sled is the tight one: its board sits on the card's narrow side, and the parts
away from the middle come within 0.7 to 2 mm of the bore. Keep them no taller
than this: use 1 mm tape at most, trim the solder tails short, don't use a socket for the
74HCT125, and lay the capacitor flat on the board. The standing R-78E is the one part that
fails the check: its top edge on the marking side is 0.13 mm into the bore with the board on
1.5 mm of tails and tape, and 0.36 mm clear on 1 mm. The build guide has you solder one pin
and test-fit before the other two; if it rubs, lay it flat into B3–B5.
Measure your XIAO: if it's over 5 mm, solder it straight to the board's pads with no tape
under it, which gives it another millimetre.
- **Sizes are placeholders.** The body length (30 mm), flange (14.5 mm) and hole come from
  vendor listings. Measure one of your pixels and change the `PX_*` constants if they
  differ. Plate 3 of the PLA file is just the pixel sled and bracket, a quick print to
  check the clip fit.

## MR16 insert

Swap the sled and ring holder for the bulb carrier, and fit a clear lens. There are no
electronics, so this version suits a run on a timer or photocell.

## Tee pod

A sealed junction for where the 12 V run branches, so the splice sits in a sealed housing
instead of the soil.

- **What goes in:** three runs of 12/2 landscape wire: in, out and the branch. Split each
  figure-8 into its two conductors. Each conductor goes through its own 1/4 in NPT gland in the
  floor: six glands on a 47 mm circle. The floor is 2 mm thick, like the light's back round
  its gland, so the locknuts get enough thread; locknuts up to 19 mm across flats fit inside.
- **Inside:** two WAGO 221-413 lever connectors (three ports, 24 to 12 AWG) standing on end
  above the glands. One takes the marked conductor of all three runs (landscape wire marks
  one with ribs or print), the other the plain one. + and − are debossed under the floor on
  the matching sides. Crossing a conductor over shorts the transformer.
- **A one-piece domed lid:** the dome sits on a skirt that hangs over the pod's neck. The
  thread is inside the skirt (the light's thread profile on an 81 mm neck, about 3 turns),
  and the skirt carries on 8 mm below it to a drip edge, 2.8 mm clear of the pod's side.
  Rain runs off the dome and drips off that edge. The joint faces down, and water would
  have to climb up the skirt and past the thread to reach the seal. The lid stops on the
  pod's rim, so it seats firmly and can't be over-tightened.
- **The seal is under the dome:** a 75 × 2 O-ring in a groove round the top of the neck,
  above the thread. A smooth bore in the lid, above its thread, slides over it and squeezes
  it sideways by 25 % (a radial seal, like a flashlight's tail cap). The O-ring passes the
  lid's thread without touching it, and a 20° lead-in eases it into the bore. The squeeze
  doesn't depend on how tight the lid is, so it holds even if the lid backs off a little.
  Grease the O-ring lightly.
- **Why sideways rather than on top of the rim:** the lid prints standing on its drip edge,
  so a flat face on its underside for an O-ring to press against would be printed over
  air, on supports, and come out rough. (That version was modelled and sliced; it worked,
  with supports.) The neck's groove and the lid's bore both print as walls. Inside, the
  dome is a 45° cone up to a 38 mm flat bridge, so the lid needs no supports.
- **Mounting:** the same toothed tab on the same stake, knob and bolt, set to point straight
  up. The glands face down and the lid sheds rain, and anything that weeps past a
  gland collects on the floor below the WAGOs. In the model the gland tips are about 25 mm
  above the ground; drive the stake a little less deep if you can.
- **Sealing on split wire:** splitting leaves a ridge where the web was. Shave it off, or
  slip 25 mm of adhesive-lined heat-shrink over each conductor where it goes through its
  gland.
- **Wiring:** push each conductor up through its gland and out of the top, strip 11 mm, and
  clip the WAGOs on outside the pod. Push them in, tighten the glands from below with a deep
  socket, add a silica gel pack, fit the greased O-ring round the neck and screw on the
  lid until it stops.
- **Size:** Ø79 pod, Ø89 lid (Ø91 over its grip ribs), 98 mm to the top of the dome;
  about 165 g of ASA for the pod and lid.

## Parts

| Printed | Notes |
| --- | --- |
| Body | 4 mm wall below the thread with 9 short fins on it (4 mm deep, flush with the thread), closed back (2 mm round the gland), toothed tilt tab, three glass clips, six weep ducts through the thread. Print upright, back on the bed. |
| Bezel | Internal thread, drain slots, a groove under the lip for the glass clips. Print neck-down. |
| Glare shroud | Snaps over the bezel neck and turns, so the long side can face up. |
| Ground stake | Toothed fork, 24 teeth = 15° detents; T-section spike prints flat. |
| Tilt knob | Captive M6 nut. |
| Electronics sled (rings) | Tube plus centre card for the boards; 45° notch over the gland nut. Print upright. |
| Ring holder (rings) | Deck with a ring pocket and wire slot, plus white walls up to the lens. Print deck-down. |
| Pixel sled (pixels) | A card on a chord near the top, with rails along its edges that ride the bore and a whole 2 × 1.5 in perfboard on its far face; four 6 mm holes for the wires under the board, chamfered on the pixel side; an arrow on top that snaps through the bracket's panel. Print flat, board face down. |
| Pixel bracket (pixels) | 1.5 mm panel with five 12.0 mm clip holes for 12 mm bullet pixels, a slot by the edge for the sled's arrow, and white walls up to the lens. Print panel-down. |
| Bulb carrier (MR16) | Holds the bulb rim under a 45° lip; the socket stands on a 45° funnel that hangs from the tube wall, with room for wire behind it; six windows with pointed tops above the funnel and six below. Print back end down, no supports. |
| Tee pod (tee) | Six 1/4 in NPT gland holes in a 2 mm floor; a threaded neck with an O-ring groove above the thread; the same tilt tab. Print upright, floor on the bed. |
| Domed lid (tee) | One piece: a dome on a skirt with grip ribs, the internal thread, a smooth seal bore above it and a drip edge below. Print standing on the drip edge (let Bambu Studio add a brim in ASA). |

The bought parts are in the bill of materials below. The board sizes in the model are
placeholders.

## Bill of materials

`bom.csv` lists every bought part, which versions use it, and where to get it.
`spotlight.py` combines it with the printed parts from the model and writes, per light:

- `out/bom.md`: one section per version, with printed parts and grams, DigiKey parts, and
  parts from elsewhere.
- `out/digikey_<version>.csv`: a cart file for that version. Upload it on DigiKey (Upload a
  List, or BOM Manager), and set the build quantity to the number of lights. DigiKey matches
  each line by its DigiKey or manufacturer part number and shows live price and stock.

For a mix of lights, one cart file covers them all. Quantities add up, except the conformal
coating (one bottle does them all), and `--without` leaves out parts you're getting elsewhere:

```bash
../../.venv/bin/python spotlight.py cart pixel=2 rgbw=1 --without ring_rgbw
```

That writes `out/digikey_2pixel_1rgbw.csv`. It only reads `bom.csv`, so it's quick.

Electronics from DigiKey, per light. The regulator, level shifter, 0.1 µF capacitor and fuse
prices come from a DigiKey cart on 2026-11-19; the rest are rough, from search results.

| Version | DigiKey lines | About |
| --- | ---: | ---: |
| Pixels | 10 | $18 + coating |
| WW ring | 13 | $20 + coating |
| RGBW ring | 12 | $31 + coating |
| MR16 | 1 (the gland) | $3 |
| Tee pod | 2 (6 glands, 2 WAGOs) | $19 |

DigiKey ran out of the warm-white RGBW ring (Adafruit 2854) on 2026-11-19; Adafruit sells it
directly.

The glass, O-ring, bolt, cable splices, a WW ring and the MR16 parts come from elsewhere;
`out/bom.md` says what to get.

Part choices, all through-hole so they go on perfboard:

- **5 V regulator:** RECOM R-78E5.0-1.0, a 3-pin switching regulator. 1 A is plenty with the
  light capped at 2 W. It's in the model at its real size.
- **Level shifter:** SN74HCT125N (quad, DIP-14) in place of the single-gate SOT-23 part. One
  gate shifts the data. On the WW version a second gate drives the MOSFET at 5 V. The
  SN74AHCT125N has the same pinout and works too. A plain 74HC125 doesn't: it needs 3.5 V
  to read a high, and the XIAO gives 3.3 V.
- **MOSFET (WW):** TN0702N3-G (TO-92, 1.3 Ω at a 5 V gate) in place of the SOT-23 AO3400. It's
  rated 20 V, so it suits 12 V DC; a 12 V AC supply needs a 60 V part.
- **Input bridge:** four 1N5819 Schottky diodes on every smart version. On the pixel version
  they lie flat on the perfboard, in rows G, H and J of columns 1–9.
- **470 µF capacitor:** EEU-FR1E471 (10 × 12.5 mm) on the ring versions. The pixel version
  uses the EEU-FR1E471L (8 × 20 mm), which lies on its perfboard where the 10 mm one won't
  clear the bore.
- **O-ring:** EPDM or silicone, not nitrile, which cracks outdoors.
- **Cable:** round 2-core, about 3 to 6.5 mm across, so the gland can seal on it. Landscape
  figure-8 wire won't seal. Splice it to the run with gel-filled direct-bury connectors.
- **Tee pod:** six 1/4 in NPT glands (one per split conductor), two WAGO 221-413s and a 75 × 2
  O-ring for the lid (not the light's 57 × 2). The WAGOs have no DigiKey number in
  `bom.csv`; DigiKey's upload matches them by part number.

## Printing

- **ASA for the real parts.** It holds up to summer sun and heat better than PETG, and the
  P2S's enclosure keeps it from warping. Print the ring holder and pixel bracket in white.
- **PLA first, to check the fits.** PLA softens in the sun, so this set is for the fit check
  only. `out/spotlight_pla_fit_check.3mf` (0.20 mm Standard, no supports) has five plates.
  Plates 1 to 4 use filament 1, Bambu PLA Basic; plate 5 uses filament 2, Bambu PETG
  Translucent, so Bambu Studio heats and cools each plate for its own filament.
  1. **Fit test** (about 1 h 35 min, 49 g): the bezel, the glare shroud, and the body top:
     the top 16 mm of the body printed on its own. The body top isn't part of the light. It
     has the thread, glass clips, lens seat, O-ring groove and the tops of the weep ducts, so
     the fits that matter most can be tried without printing the whole body. Throw it away once
     they're right.
     - Clip the glass into the body top over the O-ring.
     - Screw the bezel on.
     - Hold it pointing up and pour water over the glass: it should run out of the drains
       and out from under the bezel, and none should stand in the clip slots.
     - Snap the shroud onto the bezel and turn it.
     - Try the inserts in the bore.
  2. **Body, ring and bulb inserts, stake** (about 3 h 30 min, 123 g before the body got
     longer; expect more now): the body, the ring
     sled and ring holder, the bulb carrier, the ground stake and the knob. Check the tilt
     teeth and detents, that the gland goes through the hole and its locknut gets a few
     full turns, and the inserts all the way down the bore. (The thinner walls save about
     45 g in solid ASA; at the PLA file's sparse infill they save much less.)
     - A bulb carrier printed before 2026-11-30 came out in two pieces: its funnel stopped
       2.4 mm short of the tube and sat loose inside it, so the socket could shift. Its
       flat lip and flat-topped windows also made Bambu Studio warn about a floating
       cantilever. Reprint it if you use the MR16 version.
  3. **Pixel insert** (about 36 min, 21 g for the first version; not re-sliced since): the
     pixel sled and bracket. Clip a pixel into the bracket, snap the bracket onto the sled's
     arrow, and check the top row's bodies clear the card, the pixel pushes in without
     forcing, and the arrow holds and lets go when you pinch its tips. Lay the perfboard on
     the card and slide the sled down the bore. Since 2026-12-03 the sled is a flat card,
     36 mm taller, that clips to the bracket, and the bracket has no hood, so they only fit
     the longer body: print plates 2 and 3 together.
  4. **Tee pod** (about 2 h 55 min, 103 g): the pod and its domed lid. Check your glands and
     locknuts in the floor holes, the lid's thread, and how the lid's bore feels going over
     the O-ring: it should get firm on the last turn, not bind.
  5. **Sample lens, translucent PETG** (about 35 min, 11 g): a printed stand-in for the glass.
     It's the same 3 mm thickness, 63.2 mm across, so it drops into the same seat, clips in
     under the same hooks (0.35 mm over its edge) and clamps on the same O-ring. Use it to see
     how well it blends the ring or pixels, and how much light it costs, before buying glass.
     - Load the translucent PETG for this plate: when you print it, map filament 2 to that
       spool (or AMS slot).
     - The lens has its own settings in the file: 100 % infill, so light goes through evenly
       and the disc itself is watertight, and concentric top and bottom faces.
     - Either face can go down onto the O-ring. A smooth plate gives a glossier, clearer face
       than the textured one; the texture still seals.
     - It's a test part. PETG yellows and hazes in sun over a few seasons, so glass or
       polycarbonate is still the plan for lights left outside.
- **Clearances in the model:**
  - Thread: 0.4 mm radial.
  - Lens and inserts: 0.3 mm radial (0.45 mm for the printed sample lens).
  - Glass clips: 0.5 mm hook over the glass, 0.45 mm print gap round each finger, 0.6 mm
    behind it to bend out (about 1.2 % strain, well inside what PLA and ASA take).
  - Tilt teeth: 0.2 mm play per side.
  - Shroud snap: 0.2 mm play per side.
  - Gland hole: 14.6 mm for a 1/4 in NPT thread, about 13.7 mm at its widest (13.0 mm was
    too tight), through a 2 mm wall so the 6.7 mm locknut gets enough thread. `GLAND_HOLE_D`
    and `GLAND_WALL` set them.
  - Chamfers of 0.4 to 0.5 mm where a part's first layer slides into something (insert
    bottoms, the shroud's lower inside edge, the gland hole).

  Change the constants at the top of `spotlight.py` if a fit is off.
- **Recheck in ASA.** ASA shrinks a little more than PLA, so try the thread and shroud snap
  again on the first ASA parts.
- **Solid body.** Print the body with 6+ walls and 100 % infill so the walls themselves don't
  leak. Nothing needs supports.

The weights in the viewer are for ASA (1.07 g/cm³).

## Existing designs (checked 2026-11-18)

No open-source printed light does what this one does: a sealed, aimable 12 V spotlight with
swappable inserts. The printed outdoor lights out there are open shells around light sources
that are already waterproof, with any controller in a box somewhere else:

- [Pixel Spotlight](https://makerworld.com/en/models/425556-pixel-spotlight) (MakerWorld,
  CC BY-NC-SA): small aimable spotlight for 12 mm bullet pixels. Open back, drain hole in the
  hood, parametric Fusion file. The closest match in shape.
- [landscape light](https://makerworld.com/en/models/1245630) (MakerWorld, CC BY): path light
  for 12 V pixel pucks on a PVC stem. ASA body, PLA lens.
- [LED Garden Lights](https://www.printables.com/model/445697-led-garden-lights-step-file-included)
  (Printables): spike lights around 22 mm waterproof indicator LEDs.
- [3D Printed Walkway Lantern](https://github.com/jimrushPersonal/3D-Printed-Walkway-Lantern)
  (GitHub, GPL-3.0): ESP32 + WLED lantern with outdoor NeoPixels, PETG.
- Thingiverse has a few MR16 housings (a garden light, a deck light, a worklight), none sealed
  with a lens and O-ring.

Home Assistant forum threads on low-voltage RGBW landscape lights end with bought fixtures
(Hue, Govee, reflashed Tuya floods) or WLED pixel strings, not a printed design.

The other route, if one controller per light turns out to be too much: waterproof 12 V pixel
pucks in a simple printed shell, with one WLED controller for the whole run at the power
supply.

## Open decisions

- Light engine: your 12 mm pixels, or buy a ring (RGBW or WW, and its exact size).
- Pixel sizes: measure one of your bullets (body length, flange) to replace the placeholders.
- Thread border router: the light nearest the house (`firmware/spotlight-border-router.yaml`), or one
  you already have.
- Lens: buy a 2.5" glass disc, or cut 1/8" polycarbonate. Print the PETG sample lens first
  to judge the frost.
- Mounting: stake only, or a flat deck/wall plate too.
- Size: the 50 mm MR16 sets the body at about 80 mm across. Dropping MR16 support would let
  the ring versions have a smaller head.

## Before printing

- Print the PLA fit-check file (plate 1 first, see Printing) and adjust the clearances.
- Then write the ASA file: `make_bambu_config.py asa`, plus per-part settings for a solid,
  watertight body.
- Ring or pixel insert: bench-test the boards with the actual ring or pixels, log the
  temperature at the 2 W cap, and check how well the frosted lens blends them, before printing
  the housing. Check the Thread signal between two lights at your widest gap too.
