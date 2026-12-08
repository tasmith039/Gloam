# Well light

A light buried in the lawn, facing up, to light a tree from below. A printed can, 175 mm deep, sits in a hole on a bed
of gravel; its top is a 110 mm round of 6 mm toughened glass on an O-ring, clamped by a printed bezel that stands 3 mm
proud of the turf. Inside, a 12 V MR16 LED lamp sits in a cradle that tilts toward the tree, and under it the V2 board,
built for the MR16, dims the lamp, watches its temperature through an NTC on its back, and keeps a dusk schedule on its
own clock. Home Assistant sees it as one dimmable light through ESPHome over Thread.

**Status:** concept, designed 2026-12-08. Nothing is printed, ordered or bought yet. The PLA fit check and the ASA set
are sliced and ready. The firmware passes `esphome config` but hasn't been compiled. Nothing has been rain-tested or
left in standing water, and the radio's reach from under the glass is untried. The lux, the heat and the glass's
stress are worked out, not measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Well light: 3D model](out/well_light_viewer.html) | The well in a lawn with the tree beyond it, at night. Turn the lamp up and down, change its tilt and watch the beam move up the canopy, cut the can in half. Garden, well, section, lamp and tree views, explode. | `out/well_light_viewer.html` |
| [Well light: aim planner](out/aim_planner.html) | Put in the tree (how far, how high the canopy), the lamp, the lead and the weather. It gives the tilt that centres the beam, how much of the canopy it fills and how bright it is there, the volts at the lamp, how warm the can gets and what the heat cap does, the warnings and the ESPHome lines. | `out/aim_planner.html` |
| [Well light: build guide](out/well_build_guide.html) | Nine steps from planning to the first night, with the wiring drawn out, the BOM, and a tick box per step. | `out/well_build_guide.html` |

The controller is V2's ([its pages](../board-v2/out/board_viewer.html)).

## The tree

The model's tree is 0.75 m from the well, its trunk 300 mm across, its canopy 4 m across from 2.5 m to 6 m up. A 5 W,
36°, 450 lm MR16 tilted 10° (the most the cradle allows is 15°):

| | |
| --- | --- |
| The beam | 2.8 m across halfway up the canopy, centred on it; it fills 71 % of the canopy's width, all of it in leaves |
| Light | about 1100 cd on the axis; 134 lux under the canopy and 23 at its top, at 80 % |
| Volts | 11.02 V at the lamp, over 6 m of 16 AWG from the yard's run and the board's bridge |
| Power | 6.0 W full on with the board, 5.0 W at the evening's 80 % |
| Heat | about 55 °C on the lamp's back at full, 50 °C at 80 %, on a 25 °C night (the can's 5 K a watt is a guess) |
| Glass | a heel on its middle (1 kN on a 25 mm circle) stresses it to about 36 MPa, of the 50 MPa allowed |

The tilt that centres the beam is `atan(distance / the canopy's middle height)`; past about 1.2 m from the trunk the
cradle can't lean far enough, and the planner says so.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Can | 90 mm bore, 4 mm wall, a 136 mm flange at the top with a 45° cone under it (so it prints without supports), the O-ring's groove and six M4 inserts. Four posts carry the board, three ribs the yoke, and a 1/4 in gland in the floor takes the lead. | ASA, upright, four walls |
| Bezel | Clamps the glass through a 1 mm EPDM ring. Six M4 × 12 button heads in a star; its skirt stops on the flange, so the gasket is squeezed by a quarter and the O-ring by about a quarter. | ASA, top face down |
| Cradle | A band round the MR16, a lip its rim stops on, a clip behind it, and two pins on the knuckle's axis. | ASA, lip down |
| Yoke | A ring on the three ribs and two arms the cradle's pins sit in; two M3 screws clamp the tilt. | ASA, ring down |

**Inside.** The V2 board, built for the MR16 (Q1, R3 and R5 fitted, JP1 on 1-2), on its four posts: the lead into J1,
the lamp across J2's LED+ and SW−, the NTC into J3 on D1. An FPC antenna is stuck to the can's wall near the top, on
the tree's side, into the XIAO's U.FL socket: under glass and in the ground the board's own antenna won't reach. A
silica gel pack lies on the floor.

**In the ground.** A hole 320 mm across and 340 mm deep, 168 mm of gravel under the can and round it, then soil and
turf. The lead goes to the yard's 12 V run in a trench, joined in gel-filled connectors.

## Parametric

```bash
../../.venv/bin/python well_light.py                   # the tree 0.75 m away, tilted to suit
../../.venv/bin/python well_light.py --dist 1.0        # further from the trunk
../../.venv/bin/python well_light.py --tilt 5          # a set tilt, not the best one
../../.venv/bin/python well_light.py --quick           # the fit checks only
```

The tilt follows the tree unless it's given. A lamp that runs into the can or the yoke at its tilt, a glass that
doesn't clear the bezel, an O-ring squeezed outside 15 to 30 %, a screw head off the skirt, a lamp short of volts or
too hot, a glass over its allowance, and a beam that misses most of the canopy each get a `CHECK:` line.

Other numbers to set once the parts are in hand:
- `GLASS_R` and `GLASS_T` are the glass, 110 × 6 mm. The bezel, the groove and the stress follow them.
- `ORING_ID` and `ORING_CS` are the O-ring, 95 × 2.5 mm. The groove follows them.
- `LAMP_W`, `LAMP_LM` and `BEAM` are the lamp; the planner has a few others.
- `RTH` is the can's warming, 5 K a watt: a guess until it's measured on the bench.
- `HOT_C`, `CUT_C`, `HOT_FLOOR` and `OFF_C` are the heat cap: dim from 60 °C on the lamp's back to 30 % at 75 °C, off at
  85 °C. The firmware has the same numbers.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/well_light_pla_fit_check.3mf` (PLA) | 1 Fit check - flange ring and cradle | 1 h 58 m | 78 g |
| | 2 Fit check - bezel and yoke | 1 h 23 m | 44 g |
| `out/well_light_asa_set.3mf` (ASA) | 1 Well light - can | 6 h 30 m | 245 g |
| | 2 Well light - bezel, cradle and yoke | 1 h 48 m | 41 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08. The ASA file uses `bambu_p2s_asa.config`, the eave
lights' settings, with four walls and six top and bottom layers for the can alone (set on the object in the file).

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/well.yaml` is the light's behaviour: the lamp on D2 as a dimmable light, the NTC on D1, the heat cap, and
  the evening (from dusk, worked out from the clock and your latitude and longitude, to a set time). The cap's sums are
  in `packages/well.h`.
- `well-light.yaml` is this light: Thread only, and the FPC antenna switched in.

Copy the planner's ESPHome lines and your latitude and longitude into it, then flash it over USB before the glass goes
on, with `esphome run well-light.yaml`. It needs ESPHome 2026.11 or newer.

`well_light.py`'s `heat_cap()` and `well.h` do the same sums, and the planner re-does `well_plan()`;
`tools/check_parity.py` runs them side by side.

## Files

| File | What it is |
| --- | --- |
| `well_light.py` | The model, fit checks, the aim, heat and glass sums, viewer, planner, BOM, print files and previews. It imports V2's model for the board and V1's for the shared shapes, the MR16 and the 3MF writer. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `well_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `aim_planner_template.html` | The two pages' HTML, filled in by `well_light.py`. The planner re-does `well_plan()`, `heat_cap()` and `steady()` in JavaScript: keep them in step. |
| `bom.csv` | What to buy: the top, the lamp, the control and the ground. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The P2S ASA settings, a copy of the eave lights'. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **Water.** Nothing here has been rain-tested or left in standing water. The glass sits on an O-ring and the lead
  comes in through a gland, but a well in a lawn spends winters wet; a can that breathes through its gland may pull
  in damp. The silica gel is a stopgap. Test it in a bucket for a day before it goes in the ground.
- **The can's print.** ASA with four walls should be watertight; a porous print isn't. The guide's overnight water test
  catches it.
- **Heat.** 5 K a watt for a can in damp soil is a guess. The NTC and the heat cap cover a wrong guess; the bench test
  in the guide gives the real figure.
- **The radio.** Under glass, in the ground, with the FPC antenna on the can's wall. Untried; a Thread router nearby
  helps.
- **The lamp.** Some MR16s won't dim on PWM, or flicker. Try one on the bench first.
- **Loads.** It's for feet. A mower's wheel or a car isn't allowed for.
