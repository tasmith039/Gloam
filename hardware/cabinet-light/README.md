# Under-cabinet light

Tunable white light on a kitchen worktop, from under the wall cabinets. 12 V CCT COB strip, a warm white and a cool
white on one strip, sits in a 17 × 7 mm aluminium channel just behind the doors' bottom edge. Printed clips, one screw
each up into a cabinet's bottom, hold the channel tilted back toward the wall. The light lands on the worktop and the
backsplash, and the doors' 20 mm drop hides the strip from a standing height.

A small printed box under the end cabinet holds the V2 board (power and logic only) and two MOSFET modules, one for
each white. A 12 V plug-in supply lies in the cabinet, its lead down through a hole in the cabinet's bottom into the
box. A push button in a printed pod under the cabinet works it without a phone: press for on and off, hold to dim,
press twice to step the colour. Home Assistant sees one tunable-white light through ESPHome over Thread.

**Status:** concept, designed 2026-12-08. Nothing is printed or bought yet. The PLA fit check and the PETG set are
sliced and ready. The firmware passes `esphome config` but hasn't been compiled. The lux figures are worked out, not
measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Under-cabinet light: 3D model](out/cabinet_light_viewer.html) | Two wall cabinets over a worktop, the room dark. Set the brightness and the colour, take the doors and the box's lid off. Kitchen, under the cabinets, clip, box and worktop views, explode. | `out/cabinet_light_viewer.html` |
| [Under-cabinet light: worktop planner](out/worktop_planner.html) | Put in the cabinets, the gap, the worktop, the strip and the tilt. It draws the section with the beam and the sightlines, plots the lux across the worktop and up the wall, and gives the supply, the warnings and the ESPHome lines. | `out/worktop_planner.html` |
| [Under-cabinet light: build guide](out/cabinet_build_guide.html) | Nine steps from planning to the first evening, with the box's wiring drawn out, the BOM, and a tick box per step. | `out/cabinet_build_guide.html` |

The board is V2's ([its pages](../board-v2/out/board_viewer.html)).

## The kitchen

The model is two 600 mm wall cabinets, 320 mm deep, 500 mm over a 600 mm worktop, the doors hanging 20 mm below the
carcass. The channel's centre is 52 mm behind the carcass's front and 14 mm under it, tilted 20° back.

With 8 W/m CCT COB (95 lm/W) the strip is 1128 mm: 9.0 W and about 860 lm at full, whatever the colour. At full:

| Where | Lux |
| --- | ---: |
| The worktop's front edge (100 mm in) | 360 |
| The middle | 618 |
| The back (100 mm from the wall) | 596 |
| The middle, 50 mm from the run's end | 344 |
| The backsplash, 150 mm up | 472 |

300 lux is the least for a worktop; 500 is good for chopping. With the board it's 10.5 W: a Mean Well GST25A12 at
42 %. Standing 300 mm back from the worktop, eyes at 1.6 m, the doors hide the strip. On a stool, eyes at 1.15 m, the
lit diffuser shows; tilting it 25° back hides it, for about 290 lux at the front edge.

The lux is worked out with the strip as a line of Lambertian pieces, cut off by the channel past 60° from its axis,
summed at each point. A shiny worktop shows the strip's reflection whatever the tilt; the opal diffuser and COB keep it
a soft line, not dots.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Clip | A plate up against the cabinet's bottom, one 3.5 × 12 mm screw in front of a cradle tilted with the channel. The channel snaps up into the cradle past two lips. No more than 400 mm apart, clear of the sides between cabinets: four in the model. | PETG, on its side |
| Box | Under the end cabinet, two screws up through its floor. The V2 board on four 28 mm standoffs (J1's plug hangs under it), the two modules and a WAGO on the floor. The supply's panel jack and two grommets in its end. | PETG, mounting face down |
| Lid | Vented, a plug that locates it in the rim, four M3 screws into heat-set inserts. | PETG, flat |
| Button pod | A cup for a 12 mm push button, pointing down; two screws through its ears. Its lead leaves through a slot at the cabinet's side. | PETG, mounting face down |

**The bar.** One length of 17 × 7 mm channel with an opal diffuser and its own end caps, 12 mm longer than the strip.
The strip's 3-core lead (+, warm, cool) goes out through one end cap and along the cabinets' underside in adhesive
clips to the box.

**The box.** The V2 board is built with its power and logic only, as the grow shelf's. The jack feeds a 12 V WAGO and a
GND WAGO: the board's J1, the modules' VIN, and the strip's +. Each module's OUT− goes to one white's core, so the
strip's current never goes through the board. D3 (warm) and D8 (cool) on J4 drive the modules' PWM at 2 kHz, straight
from the XIAO's 3.3 V. The button is between D9 and GND.

**The supply.** A Mean Well GST plug-in, lying in the cabinet. A socket in the cabinet is tidiest; otherwise its mains
lead goes to one above the worktop. It's all 12 V outside the brick, so nothing here needs an electrician.

## Parametric

```bash
../../.venv/bin/python cabinet_light.py                          # 1200 mm of cabinets, 500 mm over the worktop
../../.venv/bin/python cabinet_light.py --run 2400 --gap 450     # four cabinets, a little lower
../../.venv/bin/python cabinet_light.py --tilt 30                # aimed further back
../../.venv/bin/python cabinet_light.py --quick                  # the fit checks only
```

The cabinets, the strip and the clips follow the run; the clip's cradle turns with the tilt (0 to 45°). The worktop
under 300 lux somewhere, the strip seen from a standing height, a module over its 5 A, a supply too small, and a clip on
a join each get a `CHECK:` line.

Other numbers to set once the parts are in hand:
- `CH_W`, `CH_H` and `CH_YC` are the channel and where it sits. The clip's cradle follows them.
- `CAB_D`, `DOOR_T` and `DOOR_DROP` are your cabinets. The lip is what hides the strip.
- `MOD` is the MOSFET module, 34 × 17 mm.
- `WPM`, `LM_PER_W` and `CUT_DEG` are the strip and the channel's cutoff. The planner takes yours too.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/cabinet_light_pla_fit_check.3mf` (PLA) | 1 Fit check - clip, pod and lid | 1 h 21 m | 48 g |
| `out/cabinet_light_petg_set.3mf` (PETG) | 1 Cabinet light - box and lid | 6 h 53 m | 151 g |
| | 2 Cabinet light - clips and pod | 56 m | 17 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08. The PETG file uses the shared P2S PETG settings
(`../common/bambu_p2s_petg.config`). It's indoors, so PETG is plenty. The fit check's lid is for the box's rim once the
box is printed; the clip and the pod are what to try first.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/cabinet.yaml` is the light's behaviour: a `cwww` light with constant brightness, the two whites on D3 and
  D8, and the button on D9 (press, hold, double press).
- `cabinet-light.yaml` is this light: Thread only.

Copy the planner's ESPHome lines into it, then flash it over USB the first time with `esphome run cabinet-light.yaml`.
It needs ESPHome 2026.11 or newer (base.yaml's OTA `encryption`). The button works without Home Assistant.

## Files

| File | What it is |
| --- | --- |
| `cabinet_light.py` | The model, fit checks, the light's sums, viewer, planner, BOM, print files and previews. It imports V2's model for the board in the box. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `cabinet_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `worktop_planner_template.html` | The two pages' HTML, filled in by `cabinet_light.py`. The planner re-does the sums in JavaScript: keep it in step with `cabinet_plan()`, `lux_at()`, `sightline()` and `mix()`; `tools/check_parity.py` checks it. |
| `bom.csv` | What to buy: the light, power, control and the fixings. `out/bom.md` adds the printed parts' weights. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The light.** Worked out, not measured. A light meter on the first build will say how far off the cutoff and the
  Lambertian guess are.
- **The modules at 3.3 V.** As the hardscape light's: driven straight from the XIAO. Under an amp each, they should
  stay cool.
- **Longer runs.** Past about 3 m a 12 V strip dims in the middle; feed it from both ends, or use a 24 V strip and
  supply. The modules and the board take 24 V and the firmware doesn't care.
- **Corners.** An L-shaped run is two channels joined by a short 3-core lead at the corner, on the same two modules.
- **A smaller box.** It's tall for J1's plug under the board. A board with J1 on the edge would halve it.
