# Pond light

Small lights that stand on a pond's shelf under the water and shine up through it: at a fountain's jet, a stone or a
plant. Each is the step light's board (a WS2811, six warm-white LEDs and four amber, one pixel) cast solid in clear
epoxy in a printed cup, so there's no seal to fail. The cup tilts on a knuckle, an M5 bolt and a wing nut, over a
printed base that carries a stack of stainless washers to hold it down. The lights chain along the shelf, and the
chain runs out of the water, under the coping, to the eave lights' box on a post on the bank.

Only 12 V goes in the water. The supply is a safety isolating one on an outdoor socket with an RCD (a GFCI).

Home Assistant sees two lights, White and Amber, through ESPHome over Thread, and the box keeps a schedule on its own
clock: warm white from dusk until lights-off, then a dim amber glow until dawn. A Ripple switch moves each light's
level a little, a moment behind the one before, as light moves through moving water.

**Status:** concept, designed 2026-12-08. Nothing is printed, ordered or bought yet. The step board is the step light's
Rev A, which hasn't been made. The PLA fit check and the ASA set are sliced and ready. The firmware passes `esphome
config` but hasn't been compiled. Nothing has been under water. The light through the water and the ballast are worked
out, not measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Pond light: 3D model](out/pond_light_viewer.html) | A 3 × 2 m pond with a fountain's jet and four lights on its shelf, by day, of an evening and late, with the ripple. Set the white and the amber, change the lights' tilt, cut a light in half. Pond, light, section, box and from-the-bank views, explode. | `out/pond_light_viewer.html` |
| [Pond light: pond planner](out/pond_planner.html) | Put in the lights, the shelf's depth, the tilt, how clear the water is and the cable. It gives how much light gets out of the water, the volts at each light, the power, the epoxy to mix and the washers each light needs, the warnings and the ESPHome lines. | `out/pond_planner.html` |
| [Pond light: build guide](out/pond_build_guide.html) | Ten steps from planning to the first night, safety first, with the chain drawn out, the BOM, and a tick box per step. | `out/pond_build_guide.html` |

The step board is the step light's ([its pages](../step-light/README.md)), the box the eave lights'
([its pages](../eave-lights/README.md)) and the controller V2's ([its pages](../board-v2/out/board_viewer.html)).

## The pond

The model is a pond 3 × 2 m and 650 mm deep, lined, with a shelf 320 mm wide round its edge 300 mm under the surface,
and coping stones over the liner's edge. A fountain's jet rises 650 mm from its middle. Four lights stand on the shelf
along one long side, 0.6 m apart, tilted 35° toward the jet. The box is on a 70 mm post on the bank behind them.

With H05RN-F 3G0.75 rubber cable (18 AWG), a 3.0 m feed from the box and 1.2 m jumpers:

| | |
| --- | --- |
| Light | 35 lm of warm white and 6.8 lm of amber a light at full. In clear water about 88 % reaches the surface along a 250 mm path; in green water about 61 %, in murky water 29 % |
| Volts | 11.07 V at the first light, 11.05 V at the last, 1.13 V left across the WS2811's outputs (it needs 0.8 V) |
| Current | 0.24 A with every light full on, through the V2 board's 0.75 A polyfuse |
| Power | 3.8 W full on, 2.4 W of an evening at 60 % white, 1.3 W glowing amber at 15 %, 1.2 W dark |
| Epoxy | about 25 ml a light, 100 ml for four; mix a fifth more |
| Ballast | 4 penny washers a light: it weighs about 160 g under water, 330 g in the air |

Up to eleven lights work on the polyfuse; past that a second feed with its own fuse. These are glows: enough to pick out
a jet, a stone or a lily a metre away at night, not to flood the pond.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Cup | 48 mm across and 34 mm deep, its bore 34 mm. Two bosses hold the board, two holes in its floor take the cables, and a ring cut round the bore near the rim keys the resin in. A tab under it hangs on the knuckle. | ASA, rim up, solid |
| Fork | A plate that closes the washers' pocket, three M4 screws into the base, and the knuckle's two cheeks. The M5 bolt goes through the cheeks and the cup's tab; the wing nut sets the tilt, 0 to 60°. | ASA, plate down, solid |
| Base | A 112 mm flange, a pocket for up to six 50 mm penny washers on a post, six ribs, and three bosses with M4 inserts. Holes through the pocket's floor, the flange and the fork's plate let it flood. | ASA, flat, solid |
| Box and lid | The eave lights' box and lid, unchanged, on the post: the vent, 12 V in, the chain, and four spare entries. | ASA |

**Solid.** Every part that goes under water prints at 100 % infill (set on each object in the file). Air sealed in a
part floats it: a base printed at 15 % would hold more air than its washers can sink.

**The cast.** The board is screwed to the cup's bosses, the cables soldered on with their rubber jackets stripped back
40 mm inside, so the resin grips the cores' own insulation and water can't wick along under a jacket. The cup is then
filled with clear epoxy to a millimetre under its rim, 10 mm over the LEDs.

**The box.** The V2 board, fitted for bullets (JP1 on 1-2, so J2 gives the chain 12 V), on the eave box's standoffs.
12 V comes in through a 1 A fuse to J1. J2's LED+, DATA and GND feed the first light.

## Parametric

```bash
../../.venv/bin/python pond_light.py                          # four lights 0.6 m apart, 300 mm down, tilted 35°
../../.venv/bin/python pond_light.py --lights 3 --tilt 20     # fewer, more upright
../../.venv/bin/python pond_light.py --depth 400              # a deeper shelf
../../.venv/bin/python pond_light.py --quick                  # the fit checks only
```

`--spacing` sets the lights' spacing in metres. The pond's lights, the cables and the print plates follow. The board or
its parts running into the cup, too little resin over the LEDs, a cable's hole into the tab, the cup running into the
fork, the base or the bolt anywhere from −10° to 60°, too few washers in the pocket, a light off the shelf, a chain
that runs out of volts or over the polyfuse and a data feed over 5 m each get a `CHECK:` line.

Other numbers to set once the parts are in hand:
- `WASHER` is the washers: 50 mm across, a 14 mm hole, 3 mm thick. The pocket and the ballast follow it.
- `CABLE_D` is the cable, 6.6 mm. The cup's holes follow it.
- `HOLD_G` is the least a light should weigh under water, 150 g.
- `EPOXY_DENSITY` is your epoxy's, 1.15 g/ml.
- `WATERS` are the planner's waters and how much light they take a metre.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/pond_light_pla_fit_check.3mf` (PLA) | 1 Fit check - cup, base and fork | 3 h 59 m | 143 g |
| `out/pond_light_asa_set.3mf` (ASA) | 1 Pond light - box | 4 h 20 m | 144 g |
| | 2 Pond light - lid | 1 h 33 m | 60 g |
| | 3 Pond light - bases 1 to 4 | 7 h 21 m | 212 g |
| | 4 Pond light - forks and cups 1 to 4 | 8 h 59 m | 251 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08, for four lights. The ASA file uses
`bambu_p2s_asa.config`, the eave lights' settings, with 100 % infill for the lights' parts.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/glow_chain.yaml` is the behaviour, shared with the paver light: the chain painted from two lights, White
  and Amber, and the evening's schedule. `packages/glow_ripple.yaml` adds the Ripple switch. The sums are in
  `packages/glow.h`.
- `pond-light.yaml` is this light: Thread only, the chain on D0, four lights, the ripple 30 % deep.

Copy the planner's ESPHome lines and your latitude and longitude into it, then flash it over USB the first time with
`esphome run pond-light.yaml`. It needs ESPHome 2026.11 or newer.

`pond_light.py`'s `ripple()`, the viewer and `glow.h` do the same sums, and the planner re-does `pond_plan()`;
`tools/check_parity.py` runs them side by side.

## Files

| File | What it is |
| --- | --- |
| `pond_light.py` | The model, fit checks, the chain's, the water's and the ballast's sums, the ripple, viewer, planner, BOM, print files and previews. It imports the step light's model for the board and the chain's sums, the eave lights' for the box, and V1's for the shared shapes and the 3MF writer. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `pond_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `pond_planner_template.html` | The two pages' HTML, filled in by `pond_light.py`. The viewer re-does `ripple()`, the planner `pond_plan()`, in JavaScript: keep them in step. |
| `bom.csv` | What to buy: each light, each board, the pond, and the control. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The P2S ASA settings, a copy of the eave lights'. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **Under water for years.** Nothing here has been under water. How the epoxy, the ASA and the cable's jacket hold up,
  and whether water creeps in where the resin meets the cup's wall, isn't known. The key ring helps the grip; a primer
  on the ASA may be needed.
- **The epoxy.** Clear epoxies yellow in sunlight. A UV-stable casting resin, or a clear polyurethane, will last longer.
- **Brightness.** About 35 lm a light is a glow. A brighter board, more LEDs on the same WS2811 at a higher current, is
  a later job.
- **Algae** on the faces takes the light first. A wipe every few months is in the guide; how often it's needed isn't
  known.
- **A pump's current.** 160 g under water holds against a gentle flow. Right by a pump's outlet, or in a stream, add
  washers or pin the base down.
