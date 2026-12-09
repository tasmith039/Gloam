# Hall light

A night path along a hallway. Small round lights sit low in one wall, just above the skirting. Each is the step
light's lamp: its face, visor, opal lens and step board, printed in PETG and set in a 35 mm (1-3/8 in) hole in the
plasterboard. Each light is one pixel on a chain inside the stud wall, with warm white for walking and a dim amber
glow after dark.

An LD2410C radar at each end of the hall, in a printed pod at switch height, says someone's there. Radar sees someone
standing still as well as moving, so the lights don't go out on someone stopped at a door. The radars' OUT pins go to
the controller as the step light's PIRs do, and the firmware is the step light's. The lights come on one after
another from the end someone walks in at, stay on while either radar sees anyone, and go out the same way afterwards.
The controller is the V2 board in the eave lights' box, on the wall by a socket at one end, run from a 12 V plug-in
supply. Home Assistant sees the lights, the two radars and the settings through ESPHome over Thread, and the sweep runs
on the board without it.

**Status:** concept, designed 2026-12-08. Nothing is printed or bought yet. The PLA fit check and the PETG set are
sliced and ready. The step board's rev A passes its design-rule check but hasn't been ordered. The firmware passes
`esphome config` but hasn't been compiled. The light on the floor is worked out, not measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Hall light: 3D model](out/hall_light_viewer.html) | The hall at night. Walk it from either end and watch the lights follow; set the walking light, the glow, the step delay and the stay. Down-the-hall, from-above, light, close, in-the-wall and radar views, explode. | `out/hall_light_viewer.html` |
| [Hall light: hall planner](out/hall_planner.html) | Put in your hall, the cable and the LEDs. It charts the lux on the floor down the hall's middle and the volts down the chain, draws a walk through, and gives each light's spare volts, the checks, the cables to cut and the ESPHome lines. | `out/hall_planner.html` |
| [Hall light: build guide](out/hall_build_guide.html) | Eleven steps from planning to the first walk at night, with the wiring drawn out, the BOM, and a tick box per step. | `out/hall_build_guide.html` |

## The hall

The model is a 6.0 m hall, 1.0 m wide, with five lights 1.2 m apart and 600 mm in from each end. Their centres are
250 mm up, over a 120 mm skirting. The wall is 12.5 mm plasterboard on 38 × 89 mm studs at 600 mm, the first 150 mm
from the far end, so every light lands 150 mm or more from a stud.

At the defaults:

| | |
| --- | --- |
| On the floor down the middle, walking at 40 % | 2.5 to 6.2 lux |
| Glowing amber at 10 % | about 0.12 lux at the darkest |
| Each light, warm white at full | about 35 lm |
| The last light | 10.98 V, leaving 1.06 V across its WS2811 (it needs 0.8 V) |
| Every light full on | 5.3 W, the board and the radars included |
| Walking | 3.0 W |
| Dark | 2.0 W |

A 12 V 1 A plug-in supply runs it. The floor's light is worked out with each lamp as a Lambertian source facing out of
the wall, its upper half cut off by the visor and lost, summed over all the lights at points down the hall's middle.
A night path wants a few lux: enough to see the floor, little enough that eyes stay used to the dark.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Face, visor, carrier, back cap | The step light's own lamp. The face's tube goes into the hole, two #4 screws through the visor and flange into plasterboard plugs. Indoors the cap's O-ring can stay off. | PETG |
| Radar pod | A shell over an LD2410C, open at the back against the wall, its cable straight into the wall through a 10 mm hole. The radar sits on four ledges behind a 1.6 mm front it looks through. An ear top and bottom. | PETG, back down |
| Gauge | Stands on the skirting's top, its back on the wall: the hole saw's pilot and the two screws' holes, at the same height for every light. | PLA is fine |
| Box and lid | The eave lights' own, with the V2 board fitted for bullets: J2 drives the chain, J4 takes the radars. No cord in the rim indoors. | PETG |

**The chain in the wall.** It starts at the light nearest the box and runs along the wall in 3-core 22 AWG cable,
through 20 mm holes in the studs, 55 mm under the lights' centres. The holes are bored with a long flexible installer's
bit, in through each light's own hole, so no wall is opened. Light 1 is at the far end; the far radar is the firmware's
"foot" sensor and the near one, by the box, its "head".

**The radars.** An LD2410C runs on 5 V (J4's V5) and draws about 80 mA. Its OUT pin is 3.3 V, high while it sees
someone, so it goes straight to J4's D8 or D9. Radar goes through plasterboard, so each radar's range is set to 1.5 m
in HLK's app over Bluetooth: it sees its own end of the hall and not the room next door.

## Parametric

```bash
../../.venv/bin/python hall_light.py                                  # five lights, 1.2 m apart, a 1 m hall
../../.venv/bin/python hall_light.py --lights 7 --spacing 1.0         # a longer hall, the lights closer
../../.venv/bin/python hall_light.py --width 1.4 --height 300         # a wider hall, the lights higher
../../.venv/bin/python hall_light.py --skirting 170                   # a taller skirting
../../.venv/bin/python hall_light.py --quick                          # the checks only
```

A light over the skirting or in the sole plate, a light on a stud or too close to bore past it, a radar's or the box's
hole on a stud, the box over the skirting or a light, the radar not fitting its pod, too few volts at the last light,
the polyfuse, the supply, a long data feed, and under 1 lux anywhere down the hall's middle each get a `CHECK:` line.

The step board comes first: `npm install && npm run build` in `../step-light/board`. The model reads its outline and
parts through the step light's model.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/hall_light_pla_fit_check.3mf` (PLA) | 1 Fit check - one light, a pod and the gauge | 1 h 49 m | 69 g |
| `out/hall_light_petg_set.3mf` (PETG) | 1 Hall light - box | 7 h 41 m | 172 g |
| | 2 Hall light - lid | 3 h 1 m | 71 g |
| | 3 Hall light - faces and visors | 3 h 36 m | 74 g |
| | 4 Hall light - carriers, caps and pods | 2 h 15 m | 41 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08, for five lights. The PETG file uses the shared P2S
PETG settings (`../common/bambu_p2s_petg.config`). No supports.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/stairs.yaml` is the step light's sweep, shared. The hall sets its names: the light is "Hall lights", the
  radars "Hall, far end" and "Hall, near end", as occupancy sensors.
- `hall-light.yaml` is this hall: Thread only, five lights, 40 % walking, a 10 % glow, on for 30 s after anyone was
  last seen.

Copy the planner's ESPHome lines and your latitude and longitude into it, then flash it over USB the first time with
`esphome run hall-light.yaml`. It needs ESPHome 2026.11 or newer (base.yaml's OTA `encryption`).

## Files

| File | What it is |
| --- | --- |
| `hall_light.py` | The model, fit checks, the hall's sums, viewer, planner, BOM, print files and previews. It imports the step light's model for the lamp and `chain_plan()`, and the eave lights' for the box. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `hall_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `hall_planner_template.html` | The two pages' HTML, filled in by `hall_light.py`. Both copy the step light's sweep (`stairFrame()`, `motion()`), and the planner re-does `hall_plan()`, `floor_lux()` and the step light's `chain_plan()`: `tools/check_parity.py` checks them all. |
| `bom.csv` | What to buy: each light, each step board, the hall, the controller. `out/bom.md` adds the printed parts' weights. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **A solid wall.** This is for a stud wall. In brick or block the cable needs a chase, or the lights a housing on the
  skirting's face with the cable along its top.
- **Radar through walls.** Untried: someone in the next room may still show at 1.5 m. A pod with a foil-lined back
  would help.
- **The light.** Worked out, not measured. If the floor is too bright or too dim, the walking level is a slider in
  Home Assistant.
- **A light on each wall.** A wide hall could take a second row, offset: on the same chain, back along the other wall.
