# Step light

A small round light in each riser of a deck stair. Each one is a printed face with an opal lens in a 35 mm hole, a
visor over its top half, and a 28 mm step board behind the lens: a WS2811 driving two strings of warm-white 2835s and
one of amber. The step boards are chained, three wires from step to step, so each step is one pixel. PIR sensors in
printed pods on the newel post and the deck's post see someone coming from either end; the steps light one after
another the way they're walking, and go out in the same order once they've gone. After dark every step glows amber.

The control is the eave lights' box on the back of the deck's rim joist, with the V2 board built for bullets: J2 drives
the chain at 12 V, J4 takes the two sensors. Home Assistant sees the stair as one light through ESPHome over Thread,
and the sensors as two motion sensors.

**Status:** concept, designed 2026-12-08. Nothing is printed, ordered or bought yet. The step board (Rev A) is laid
out and passes tscircuit's design-rule check, but hasn't been made. The PLA fit check and the ASA set are sliced and
ready. The firmware passes `esphome config` but hasn't been compiled. Nothing has been rain-tested. The volts and the
light on the treads are worked out, not measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Step light: 3D model](out/step_light_viewer.html) | A five-step deck stair at night, a light in each riser. Walk up or down it and watch the steps follow; set the walking light, the glow, the step delay and how long they stay on; take the box's lid off. Stair, step, light, under-deck and deck views, explode. | `out/step_light_viewer.html` |
| [Step light: stair planner](out/stair_planner.html) | Put in your steps, rise and run, the cable, the LEDs and the timings. It gives the volts at each step and what's left for the WS2811, the current and power, the light on each tread, a sweep drawn out step by step, the cables to cut, the warnings and the ESPHome lines. | `out/stair_planner.html` |
| [Step light: build guide](out/step_build_guide.html) | Eleven steps from planning to the first walk up the stair, with the box's wiring drawn out, the BOM, and a tick box per step. | `out/step_build_guide.html` |

The box is the eave lights' ([its pages](../eave-lights/README.md)) and the controller is V2's
([its pages](../board-v2/out/board_viewer.html)).

## The stair

The model is a deck stair of five risers, 180 mm (7 in) rise and 280 mm (11 in) run, 900 mm wide, on two stringers.
The top riser is the deck's fascia, with the rim joist behind it. Each light is in the middle of its riser, its centre
80 mm above the riser's bottom edge, so 75 mm under the nosing.

With 3-core 22 AWG cable, a 1.0 m feed from the box to the top step and 0.8 m jumpers:

| | |
| --- | --- |
| Volts | 11.07 V at the top step, 11.02 V at the bottom, 1.10 V left across the WS2811's outputs (it needs 0.8 V) |
| Current | 0.30 A with every step full on, through the V2 board's 0.75 A polyfuse |
| Power | 4.5 W full on, 2.7 W walking at 60 %, 1.4 W glowing, 1.2 W dark (the boards and the XIAO) |
| Light | 35 lm of warm white and 6.8 lm of amber a step at full; about 76 lux on a tread walking, 3.7 lux glowing |
| Sweep | 1.0 s from the first step to the last at 150 ms a step |
| Sensors | leads of 3.4 m to the foot and 1.5 m to the head |

Up to eleven steps work on 22 AWG. Past that the polyfuse is the limit, not the volts: twelve or more steps want a
second feed with its own fuse, which isn't drawn. The lux figures assume 60 % of a step's light lands on a patch
600 mm wide on the tread below; read them as a guide.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Face | A 56 mm flange on the riser's face, a 26 mm window, and a tube through the 35 mm hole. The lens beds into the flange's back; a slot at the top of the bore keys the carrier. | ASA, face down |
| Visor | Over the flange's top half, its hood shading the LEDs from anyone on the deck. Two #4 × 3/4 in screws go through it and the flange into the riser. | ASA, base down |
| Carrier | A ring that holds the board 7 mm behind the lens, so the ten LEDs blur into one patch. Two M2 screws into its bosses; its key keeps the board upright. | ASA, flat |
| Back cap | Closes the tube's end with a 2 mm O-ring. The IN and OUT cables come through its two holes, sealed with silicone or adhesive heat-shrink. | ASA, flat |
| Sensor pod | Holds an AM312 PIR on a post, its dome under a brow, one #8 screw through each ear. | ASA, back down |
| Drilling gauge | Its lip goes up under the nosing and its notches on a line at the stair's middle; it marks the Forstner bit's centre and the two screw pilots, so every light sits the same. | PLA (a tool) |
| Box and lid | The eave lights' box and lid, unchanged. Seven 1/4 in NPT entries: the vent, 12 V in, the chain, the foot sensor, the head sensor and two spare. | ASA |

**The step board.** A 28 mm round board, two layers, in [`board/`](board/index.tsx) (tscircuit). On the front, ten
2835 LEDs: three warm white across the top, four amber across the middle, three warm white across the bottom, and six
wire pads along the top edge (IN +, D, − on the left, OUT −, D, + on the right). On the back, the WS2811, the SS14
diode that makes a board wired backwards safe, the 2.7 kΩ and 100 nF that feed the WS2811's own regulator from 12 V,
33 Ω on the data in and out, and the three strings' resistors (68 Ω amber, 47 Ω each white). Each output sinks a
steady 18.5 mA, so the strings' brightness doesn't change with the volts down the chain until they run out of room.
The red output drives the amber string; green and blue each drive a white one.

`npm install` then `npm run build` in `board/` writes the Gerbers (`board/out/step-board-gerbers.zip`), renders,
`placement.json` and JLCPCB's BOM and CPL files (the LCSC part numbers left for you to fill in). `npm run drc` runs the
design-rule check. The model reads the board's outline, holes and parts from `board/out/placement.json` at run time,
so build the board first.

**The box.** The V2 board, fitted for bullets (JP1 on 1-2, so J2 gives the chain 12 V), on the eave box's standoffs.
12 V comes in through a 1 A fuse to J1. J2's LED+, DATA and GND feed the top step. The two sensors' leads go to J4: 3V3,
GND, and their outputs to D8 (the foot) and D9 (the head).

**The supply.** Any 12 V, 1 A or more, outdoor rated: a garden-lighting run or a small IP67 supply.

## Parametric

```bash
../../.venv/bin/python step_light.py                                  # 5 steps, 180 mm rise, 280 mm run
../../.venv/bin/python step_light.py --steps 8 --rise 190 --run 260   # a taller stair
../../.venv/bin/python step_light.py --quick                          # the fit checks only
```

The stair, the deck, the cables and the print plates follow the steps. A board that doesn't fit its carrier, an LED
behind the flange, a light that runs into the stair's wood, a riser too shallow for the flange, a chain that runs out
of volts or over the polyfuse, and a data feed over 5 m each get a `CHECK:` line.

Other numbers to set once the parts are in hand:
- `HOLE_D` is the hole, 35 mm (a 1-3/8 in Forstner bit). The face's tube follows it.
- `RISER_T` and `TREAD_T` are the boards, 25 mm (5/4 decking). The tube's length follows `RISER_T`.
- `LIGHT_Z` is the hole's height above the riser's bottom edge, 80 mm. The gauge follows it.
- `CABLE_D` is the 3-core cable, 4.6 mm. The back cap's holes follow it.
- `PIR_DOME_R` is the AM312's dome. The pod's hole follows it.
- `STRINGS`, `CH_MA` and `AWG_OHM_M` are the LEDs, the WS2811 and the cable. The planner takes yours too.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/step_light_pla_fit_check.3mf` (PLA) | 1 Fit check - one light and the gauge | 1 h 46 m | 62 g |
| `out/step_light_asa_set.3mf` (ASA) | 1 Step light - box | 4 h 20 m | 144 g |
| | 2 Step light - lid | 1 h 33 m | 60 g |
| | 3 Step light - faces and visors | 2 h 31 m | 62 g |
| | 4 Step light - carriers, caps and pods | 2 h 5 m | 44 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08, for five steps. The ASA file uses
`bambu_p2s_asa.config`, the same settings as the eave lights'.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/stairs.yaml` is the light's behaviour: the chain as one light with its **Stairs** effect, the two sensors,
  the walking light, the glow, the step delay and the stay, and when it's dark (worked out from the clock, your
  latitude and longitude). The sweep's sums are in `packages/stairs.h`.
- `step-light.yaml` is this light: Thread only, the chain on D0, the foot sensor on D8, the head sensor on D9.

Copy the planner's ESPHome lines and your latitude and longitude (a degree is close enough) into it, then flash it
over USB the first time with `esphome run step-light.yaml`. It needs ESPHome 2026.11 or newer (base.yaml's OTA
`encryption`). Until the clock comes from Home Assistant it counts as dark, so the stair still lights.

`step_light.py`'s `stair_frame()`, the viewer, the planner and `stairs.h` all do the same sweep;
`tools/check_parity.py` runs them side by side.

## Files

| File | What it is |
| --- | --- |
| `step_light.py` | The model, fit checks, the chain's sums, the sweep, viewer, planner, BOM, print files and previews. It imports the eave lights' model for the box, the lid, the board's place in it and the glands, and V1's for the shared shapes and the 3MF writer. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `step_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `stair_planner_template.html` | The two pages' HTML, filled in by `step_light.py`. Both re-do the sweep, and the planner the chain's sums, in JavaScript: keep them in step with `stair_frame()`, `motion()` and `chain_plan()`. |
| `board/` | The step board in tscircuit: `index.tsx`, `scripts/build.tsx` (Gerbers, renders, placement, fab files), `scripts/drc.ts`. Its own `package.json`; run `npm install` first. |
| `bom.csv` | What to buy: each light, each board, the stair, and the control. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The P2S ASA settings, a copy of the eave lights'. |
| `out/`, `board/out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`; the board's Gerbers, renders and fab files. |

## Still to decide

- **Rain.** Nothing here has been rain-tested. The lens is bedded in silicone and the back cap has an O-ring, but a
  riser takes splashes and the tube's back is in the dark and damp under the stair. Potting the back cap's cable holes
  may be needed.
- **The step board.** Rev A hasn't been ordered. The LED footprint is a generic 2835's; check it against the LEDs you
  buy, and which pad is the anode, before ordering. The WS2811's 12 V supply through R1 is the datasheet's; check the
  chip stays cool.
- **The LEDs behind the lens.** 7 mm behind 2 mm of opal acrylic should blend ten LEDs into one patch, but it's
  untried. The carrier's height is one number (`BOARD_Z`) if it needs changing.
- **The sensors.** AM312s see about 3 m in a 100° cone. On a deck with traffic past the stair, they may need a
  narrower view: a longer brow on the pod, or a sensor with a Fresnel lens you can mask.
- **Glare.** The visor shades the LEDs from the deck. From the bottom of the stair looking up, the lit lenses face
  you; the amber glow is dim, but the walking light at 100 % may want turning down.
- **Longer stairs.** Past eleven steps, a second feed and fuse; the chain would split at the middle.
