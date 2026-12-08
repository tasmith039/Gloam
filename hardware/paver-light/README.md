# Paver light

A light that takes one paver's place in a path. It's a printed brick the size of a 200 × 100 × 60 mm paver, less its
joint, ribbed underneath like a hollow block and laid on the same sand bed as the pavers round it. In its middle is a
sealed cup under a 64 mm round of 6 mm toughened glass, held flush with the paving by a printed bezel on an O-ring.
In the cup is the step light's board behind an opal disc: a WS2811, six warm-white LEDs and four amber, so each paver
light is one pixel. The lights chain along the path, three wires from one to the next in a conduit under the bedding.

The control is the eave lights' box on the house wall at the path's head, with the V2 board built for bullets: J2
drives the chain. Home Assistant sees two lights, White and Amber, through ESPHome over Thread, and the box keeps a
schedule on its own clock: warm white from dusk until lights-off, then a dim amber glow until dawn.

**Status:** concept, designed 2026-12-08. Nothing is printed, ordered or bought yet. The step board is the step light's
Rev A, which hasn't been made. The PLA fit check and the ASA set are sliced and ready. The firmware passes `esphome
config` but hasn't been compiled. Nothing has been rain-tested or walked on. The volts and the glass's stress are worked
out, not measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Paver light: 3D model](out/paver_light_viewer.html) | A brick path from a house wall with six lights in it, by day, of an evening and late. Set the white and the amber, cut a light in half, take the box's lid off. Path, light, section, box and down-the-path views, explode. | `out/paver_light_viewer.html` |
| [Paver light: path planner](out/path_planner.html) | Put in the lights, their spacing, the cable and the glass. It gives the volts at each light and what's left for the WS2811, the power through the night, how hard a heel presses on each kind of lens, the cables to cut, the warnings and the ESPHome lines. | `out/path_planner.html` |
| [Paver light: build guide](out/paver_build_guide.html) | Nine steps from planning to the first night, with the chain drawn out, the BOM, and a tick box per step. | `out/paver_build_guide.html` |

The step board is the step light's ([its pages](../step-light/README.md)), the box the eave lights'
([its pages](../eave-lights/README.md)) and the controller V2's ([its pages](../board-v2/out/board_viewer.html)).

## The path

The model is a path 1.2 m wide of 200 × 100 × 60 mm pavers in stretcher bond, on 30 mm of sand and 100 mm of
compacted sub-base, from a house wall. Six lights are in the second row, 1 m apart, the first 0.6 m from the wall.

With 3-core 22 AWG cable, a 1.6 m feed from the box down the wall to the first light, and 1.4 m jumpers:

| | |
| --- | --- |
| Volts | 11.04 V at the first light, 10.89 V at the last, 0.97 V left across the WS2811's outputs (it needs 0.8 V) |
| Current | 0.35 A with every light full on, through the V2 board's 0.75 A polyfuse |
| Power | 5.2 W full on, 3.1 W of an evening at 60 % white, 1.5 W glowing amber at 15 %, 1.3 W dark |
| Light | 35 lm of warm white and 6.8 lm of amber a light at full: a marker, not a floodlight |
| Glass | a heel on its middle (1 kN on a 25 mm circle) stresses 6 mm toughened glass to about 27 MPa, of the 50 MPa allowed |

Up to eight lights 1 m apart work on 22 AWG; past that the last ones run short of volts. 20 AWG, or the box in the
path's middle feeding both ways, go further. The planner works it out.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Brick | 198 × 98 × 60 mm with a 3 mm chamfer round its top, like a paver: a 5 mm top, 3 mm walls, ribs across and along it, open underneath to the sand. In its middle, a counterbore for the bezel, the O-ring's groove and four M3 inserts, then a 45° cone down to the cup: 50 mm across inside, its floor at the brick's bottom with two 1/4 in glands, IN and OUT, down into the sand. | ASA, upright, three walls |
| Bezel | An 80 mm ring flush with the brick's top, its window 48 mm. It clamps the glass through a 1 mm EPDM ring on four M3 × 8 button heads; its skirt stops on the counterbore's floor, so the gasket is squeezed by a quarter and the O-ring by about a quarter. | ASA, top face down |
| Carrier | A ring on three ribs in the cup, three M2 screws: the 30 mm opal disc in a recess on top, the step board on two bosses underneath, 7 mm under the disc. | ASA, top face down |
| Box and lid | The eave lights' box and lid, unchanged, on the house wall: the vent, 12 V in, the chain, and four spare entries. | ASA |

**The step board.** The step light's 28 mm board, made from [`../step-light/board`](../step-light/board/index.tsx):
a WS2811, the SS14 that makes a board wired backwards safe, two strings of three warm-white 2835s and one of four amber.
Each output sinks a steady 18.5 mA. The red output drives the amber; green and blue the two whites.

**The box.** The V2 board, fitted for bullets (JP1 on 1-2, so J2 gives the chain 12 V), on the eave box's standoffs.
12 V comes in through a 1 A fuse to J1. J2's LED+, DATA and GND feed the first light.

## Parametric

```bash
../../.venv/bin/python paver_light.py                          # six lights, 1.0 m apart
../../.venv/bin/python paver_light.py --lights 8 --spacing 1.4 # a longer path
../../.venv/bin/python paver_light.py --quick                  # the fit checks only
```

`--feed` sets the feed's length in metres for the sums, if it isn't the model's. A light must take a whole paver's
place, so the spacing is a whole number of pavers. The path, the cables and the print plates follow the lights. A glass
that doesn't clear the bezel, an O-ring squeezed outside 15 to 30 %, a screw head off the skirt, the board, its parts,
the opal disc or the glands running into the brick or the carrier, a light that doesn't sit in a paver's place, a chain
that runs out of volts or over the polyfuse, a glass over its allowance and a data feed over 5 m each get a `CHECK:`
line.

Other numbers to set once the parts are in hand:
- `PAVER` and `PITCH` are your pavers and their joint: 198 × 98 × 60 mm on a 200 × 100 mm pitch.
- `GLASS_R` and `GLASS_T` are the glass, 64 × 6 mm. The bezel, the groove and the stress follow them.
- `ORING_ID` and `ORING_CS` are the O-ring, 54 × 2 mm. The groove follows them.
- `LENSES` are the planner's lens choices: toughened glass, polycarbonate and acrylic, with their allowed stresses.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/paver_light_pla_fit_check.3mf` (PLA) | 1 Fit check - seat, bezel and carrier | 2 h 49 m | 107 g |
| `out/paver_light_asa_set.3mf` (ASA) | 1 Paver light - box | 4 h 20 m | 144 g |
| | 2 Paver light - lid | 1 h 33 m | 60 g |
| | 3 Paver light - bricks 1 and 2 | 10 h 4 m | 432 g |
| | 4 Paver light - bricks 3 and 4 | 10 h 6 m | 432 g |
| | 5 Paver light - bricks 5 and 6 | 10 h 7 m | 432 g |
| | 6 Paver light - bezels and carriers 1 to 4 | 2 h 19 m | 56 g |
| | 7 Paver light - bezels and carriers 5 to 6 | 1 h 13 m | 28 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08, for six lights. The ASA file uses
`bambu_p2s_asa.config`, the eave lights' settings, with three walls for the bricks (set on each object in the file), so
the cup's wall prints solid.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/glow_chain.yaml` is the behaviour, shared with the pond light: the chain painted from two lights, White and
  Amber, and the evening's schedule (dusk, worked out from the clock and your latitude and longitude, then a set
  lights-off time, then dawn). Its sums are in `packages/glow.h`.
- `paver-light.yaml` is this light: Thread only, the chain on D0, six lights.

Copy the planner's ESPHome lines and your latitude and longitude into it, then flash it over USB the first time with
`esphome run paver-light.yaml`. It needs ESPHome 2026.11 or newer.

The planner re-does `path_plan()`, the step light's `chain_plan()` and the well light's `plate_stress()`;
`tools/check_parity.py` runs them side by side.

## Files

| File | What it is |
| --- | --- |
| `paver_light.py` | The model, fit checks, the chain's and the glass's sums, viewer, planner, BOM, print files and previews. It imports the step light's model for the board and the chain's sums, the well light's for `plate_stress()`, the eave lights' for the box, and V1's for the shared shapes and the 3MF writer. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `paver_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `path_planner_template.html` | The two pages' HTML, filled in by `paver_light.py`. The planner re-does `path_plan()` in JavaScript: keep it in step. |
| `bom.csv` | What to buy: each light, each board, the path, and the control. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The P2S ASA settings, a copy of the eave lights'. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **Water.** Nothing here has been rain-tested. The glass sits on an O-ring and the cables come in through glands, but
  water stands on a path, and the cup sits in damp sand. The guide's bucket test is the only check of the seal.
- **Loads.** It's for a garden path, people on foot. A printed brick isn't for a drive, and the glass hasn't been
  tried under a wheel. How the brick's ribs carry a heel on its edge, beside the glass, isn't worked out.
- **Grip.** Wet glass is slippery. A frosted or textured glass would help, at the cost of some light.
- **ASA in the ground.** It stands up to sun; how it does in damp sand for years, under frost, isn't known.
- **Lifting a light.** The cables slide in the conduit, but a light set in jointing sand is hard to get a grip on. A
  pair of slots in the bezel for a lifting key may be worth adding.
