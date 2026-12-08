# Hardscape light

A line of warm light under the cap of a garden wall. 12 V COB strip in a 17 × 7 mm aluminium channel sits just under
the cap's overhang, lens down, so it washes the wall's face and the paving in front without being seen from a standing
height. Printed clips hold the channel, one plug and screw each into the wall's face. Each wall is a zone, dimmed on
its own.

The control is the eave lights' box on the back of the wall, with the V2 board (power and logic only) and the two
zones' MOSFET modules on a printed bridge over the fuses. A 12 V IP67 supply sits beside it. Home Assistant sees each
zone as a dimmable light through ESPHome over Thread, and the box keeps an evening schedule on its own clock: on a
little after sunset, off at a set time.

**Status:** concept, designed 2026-12-08. Nothing is printed or bought yet. The PLA fit check and the ASA set are
sliced and ready. The firmware passes `esphome config` but hasn't been compiled. Nothing has been rain-tested. The
voltage drop figures are worked out, not measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Hardscape light: 3D model](out/hardscape_light_viewer.html) | A seat wall and its return round a patio, at night, a bar under each cap. Dim each zone, turn the night off, take the box's lid off. Patio, under the cap, clip, box and corner views, explode. | `out/hardscape_light_viewer.html` |
| [Hardscape light: wall planner](out/wall_planner.html) | Put in each zone's strip and lead. It gives the watts and amps, the voltage along each zone and how much dimmer its far end is, the lumens a metre, a fuse a zone, the supply, the warnings and the ESPHome lines. | `out/wall_planner.html` |
| [Hardscape light: build guide](out/hardscape_build_guide.html) | Ten steps from planning to the first evening, with the box's wiring drawn out, the BOM, and a tick box per step. | `out/hardscape_build_guide.html` |

The box is the eave lights' ([its pages](../eave-lights/README.md)) and the board is V2's
([its pages](../board-v2/out/board_viewer.html)).

## The walls

The model is a seat wall with 2.0 m of strip (zone 1) and a return wall at a right angle with 1.2 m (zone 2), both
600 mm tall, of 400 × 200 × 300 mm blocks under a 50 mm cap that overhangs each face by 30 mm. The box is on the seat
wall's back, 600 mm from its end.

With 10 W/m 12 V COB and 18 AWG leads:

| | Zone 1 | Zone 2 |
| --- | --- | --- |
| Strip | 2.0 m, 20 W, 1.67 A at full | 1.2 m, 12 W, 1.00 A at full |
| Lead | 2.3 m | 5.0 m, round the far end and the corner |
| Voltage | 11.84 V at the lead's end, 11.64 V at the far end | 11.79 V, 11.72 V |
| Far end | 93 % of the near end's brightness | 97 % |
| Light | about 550 lm a metre at 60 % | about 550 lm a metre |
| Fuse | 3 A | 2 A |

All of it, with the board, is 34 W at full: a Mean Well LPV-60-12 loaded to 56 %. Of an evening at 60 % it's about
21 W.

The voltage drop is worked out with the strip's rails at 0.12 Ω a metre there and back, and the strip's brightness
going with the voltage over 9 V. The planner shows when a zone wants feeding at both ends. Measure the voltage at both
ends of each strip once it's up; the build guide's last step says how.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Cap clip | Screws to the wall's face with one 4 mm screw in a plug, its top 2 mm under the cap. The channel snaps up into its cradle past a lip at the front; two lips hold the channel's edges, clear of the lens. No more than 450 mm apart: six on zone 1, four on zone 2. | ASA, on its side |
| Lead clip | Holds a zone's lead to the wall's end and back, one screw each. The lead snaps in. Thirteen in the model. | ASA, on its side |
| Box | The eave lights' box, with two bosses added for the bridge. Seven 1/4 in NPT entries in its floor: the vent, the supply, zone 2, zone 1 and three spare. | ASA, back down |
| Lid | The eave lights' lid, eight M3 screws, a 2 mm cord in the rim. | ASA, face down |
| Bridge | A plate on the two bosses over the fuses, two M3 screws. Carries the two MOSFET modules on foam tape with a zip tie each. | ASA, plate down |

**The bars.** Each zone is one length of 17 × 7 mm channel with an opal diffuser, cut 10 mm longer than its strip,
with the channel's own end caps. The lead goes out through one end cap, sealed with silicone.

**The box.** The V2 board is built with its power and logic only, as the grow shelf's. F1 (1 A) feeds it from the
12 V bus. F2 and F3 feed the two MOSFET modules' VIN+, and their VIN− go to the GND bus. Each module's OUT+ and OUT−
go to its zone's lead, so the zones' current never goes through the board. D3 and D8 on J4 drive the modules' PWM
inputs at 1 kHz, straight from the XIAO's 3.3 V.

**The supply.** A Mean Well LPV, IP67, beside the box. Its 12 V lead comes into the box's second gland. Its mains lead
goes to an outdoor socket with a weatherproof plug, or is wired by an electrician where the code needs one.

## Parametric

```bash
../../.venv/bin/python hardscape_light.py                            # 2000 mm and 1200 mm of strip
../../.venv/bin/python hardscape_light.py --zone1 3000 --zone2 600   # a longer seat wall, a short return
../../.venv/bin/python hardscape_light.py --quick                    # the fit checks only
```

The walls follow the strips. The model works out each lead's length from its path, and the clips' and lead clips'
count. A zone whose far end drops under 85 %, a zone over the module's 5 A and a supply that won't fit each get a
`CHECK:` line.

Other numbers to set once the parts are in hand:
- `CH_W`, `CH_H` and `CH_Y` are the channel, 17 × 7 mm. The clip's cradle follows them.
- `CAP_OVER` is the cap's overhang, 30 mm. The channel's front should stay a few millimetres in from it.
- `LEAD_D` is the leads' cable, 6 mm. The lead clips follow it.
- `MOD` is the MOSFET module, 34 × 17 mm. The bridge's slots follow it.
- `STRIP_W_PER_M`, `LM_PER_W` and `RAIL_OHM_M` are the strip. The planner takes yours too.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/hardscape_light_pla_fit_check.3mf` (PLA) | 1 Fit check - cap clip, lead clip, bridge | 27 m | 11 g |
| `out/hardscape_light_asa_set.3mf` (ASA) | 1 Hardscape light - box | 4 h 28 m | 146 g |
| | 2 Hardscape light - lid | 1 h 33 m | 60 g |
| | 3 Hardscape light - clips and bridge | 1 h 33 m | 30 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08. The ASA file uses `bambu_p2s_asa.config`, the same
settings as the eave lights' and the solar stake's.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/hardscape.yaml` is the light's behaviour: the two zones, and the evening, from dusk (worked out from the
  clock, your latitude and longitude) to "Lights off at". It acts only when the evening starts or ends, so a zone set
  by hand holds until the next change.
- `hardscape-light.yaml` is this light: Thread only, zone 1 on D3, zone 2 on D8.

Copy the planner's ESPHome lines and your latitude and longitude (a degree is close enough) into it, then flash it
over USB the first time with `esphome run hardscape-light.yaml`. It needs ESPHome 2026.11 or newer (base.yaml's OTA
`encryption`). The clock comes from Home Assistant; once it's set, the evening runs without it.

## Files

| File | What it is |
| --- | --- |
| `hardscape_light.py` | The model, fit checks, voltage drop sums, viewer, planner, BOM, print files and previews. It imports the eave lights' model for the box, the lid, the board's place in it and the glands. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `hardscape_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `wall_planner_template.html` | The two pages' HTML, filled in by `hardscape_light.py`. The planner re-does the sums in JavaScript: keep it in step with `zone_plan()` and `run_plan()`; `tools/check_parity.py` checks it. |
| `bom.csv` | What to buy: the light, power and the box, control, and the fixings. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The P2S ASA settings, a copy of the eave lights'. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **Rain.** Nothing here has been rain-tested. The strip should be an IP65 one, and the end caps are sealed, but water
  running under the cap may find the lead's hole. A drip groove under the cap, if the stone has none, would help.
- **The modules at 3.3 V.** The AOD4184 modules are driven straight from the XIAO's 3.3 V. That's enough for a few
  amps; check how warm they get at full on the first build. If they run hot, the grow shelf's 74HCT125 driver is the
  fix.
- **Steps.** The same clip fits under a step's nosing. A step zone, with the lead down the riser, is the next thing
  to model.
- **More zones.** D9 and D10 on J4 are free. A third and fourth module would want a second bridge, over the WAGOs.
