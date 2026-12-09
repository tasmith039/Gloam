# Power box

The yard's 12 V hub. A sealed ASA box on the house wall, beside a Mean Well LPV supply, where the supply's 12 V is
metered and split into four runs, each on its own fuse. An INA226 on the + side gives Home Assistant the whole yard's
current, voltage, power and energy a day. A sense board taps each run after its fuse into an ADS1115, so a blown fuse
shows as a problem sensor, by name. Spotlight V2's control board in the box reads them both over I²C, and is the
system's Thread border router: on Wi-Fi and Thread at once, so Home Assistant can reach every light.

Mains never comes into the printed box. The LPV is sealed and has its own mains lead to an outdoor GFCI outlet with an
in-use cover; only its 12 V lead comes in, through a gland.

**Status:** concept, designed 2026-12-08. Nothing is printed or bought yet. The PLA fit check and the ASA set are sliced
and ready. The firmware hasn't been compiled. The box's heat is worked out, not measured, and the box hasn't been
rain-tested.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Power box: 3D model](out/power_box_viewer.html) | The box on a house wall beside its LPV, the outlet below and the runs going into the ground. Take the lid off, explode it, and blow a fuse to see which run it is. Wall, box, inside and entries views. | `out/power_box_viewer.html` |
| [Power box: box planner](out/box_planner.html) | Put in the supply and each run's watts. It sizes each fuse to the lights and the cable, checks the supply, says how warm the box gets, and gives the ESPHome lines. | `out/box_planner.html` |
| [Power box: build guide](out/power_box_build_guide.html) | Nine steps from planning to the first fuse test, with the wiring drawn out, the BOM, and a tick box per step. | `out/power_box_build_guide.html` |

## The numbers

The model's yard is three runs and a spare on an LPV-100-12: 30 W on the front bed, 18 W on the path and 24 W at the
back, as the system planner's yard.

| | At the defaults |
| --- | --- |
| Load | 73 W with the box itself (V2's board as border router, 1.3 W): 72 % of the LPV's 102 W, 6.1 A |
| Fuses | 4 A, 2 A, 3 A and 2 A: the next ATM size over 1.25 × each run's current, never under 2 A, never over the cable's |
| Meter | the INA226 on a 2 mΩ shunt, set to 10.2 A: 0.31 mA a step; 12 mV across the shunt at 6.1 A |
| Fuse sensing | 47k / 10k dividers: 2.1 V at 12 V, readable to 23 V; a run under 6 V has lost its fuse |
| Heat | about 2.1 W inside, +2.8 K: 33 °C inside on a 30 °C day, in the shade |

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Box | 224 × 150 × 70 mm inside. Ten entries in the floor (eight run glands, a vent, the supply's gland); posts for V2's board, the INA226 and the sense board; a WAGO holder; a fuse rack; a groove for the cord in the rim; four ears. | ASA, back down |
| Lid | Plugs into the opening and seals on the cord; ten M3 screws into inserts; a recess for a label. | ASA, face down |

**Inside.** V2's control board on four standoffs; a 20 A INA226 module with its 2 mΩ shunt; a stripboard sense
board with an ADS1115 module, four dividers and a terminal; four WAGO 221-415s (two linked for +, two for -); four
inline ATM fuse holders on the rack; an FPC antenna on the top wall.

**Entries.** Landscape cable is a figure-8 pair, which a round gland can't seal round. As at V1's tee pod, each run's
pair is split and each conductor gets its own 1/4 in NPT gland. The LPV's round 12 V lead takes the ninth, and an M12
breathable vent the tenth hole.

## Parametric

```bash
../../.venv/bin/python power_box.py                  # an LPV-100-12
../../.venv/bin/python power_box.py --supply 150     # an LPV-150-12 (or 60)
../../.venv/bin/python power_box.py --quick          # the fit checks and sums only
```

`RUNS` and `CABLE_AWG` set the runs and their cable; the planner takes yours. `RTH_BOX` is the box's heat path, a
guess for an ASA box this size in still air: measure it on the first one.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/power_box_pla_fit_check.3mf` (PLA) | 1 Fit check - floor entries, rim corner, lid corner | 1 h 15 m | 42 g |
| `out/power_box_asa_set.3mf` (ASA) | 1 Power box - box | 6 h 13 m | 221 g |
| | 2 Power box - lid | 2 h 32 m | 100 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08. The ASA file uses `bambu_p2s_asa.config`. The fit
check is a gland's locknut in the floor, an insert in the rim and the cord in its groove under the lid.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/powerbox.yaml` is the box: the INA226 (current, voltage, power, energy today), the ADS1115's four run
  voltages, a fuse problem sensor for each run, and the box's temperature on the board's NTC.
- `power-box.yaml` is this box: with `border_router.yaml`, it's the yard's Thread border router. If Home Assistant
  already has one, use `thread.yaml` instead.

Copy the planner's lines into it, then flash it over USB the first time with `esphome run power-box.yaml`.

## Files

| File | What it is |
| --- | --- |
| `power_box.py` | The model, fit checks, the box's sums, viewer, planner, BOM, print files and previews. It imports V1's model for the glands and V2's for the board, the inserts and the vent. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `power_box.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `box_planner_template.html` | The two pages' HTML, filled in by `power_box.py`. The planner re-does `box_plan()` in JavaScript: keep them in step; `tools/check_parity.py` checks it. |
| `bom.csv` | What to buy: the power, the box and what goes inside. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The ASA print settings. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **Wi-Fi and Thread on one radio.** The XIAO ESP32-C6 shares one radio between them in ESPHome's border router mode.
  How it copes with a yard of thirty lights hasn't been tried. A ZBT-2 on Home Assistant is the fall-back.
- **More runs.** The ADS1115 reads four. A second at 0x49 would read eight, with a bigger box for the fuses and glands.
- **The box's heat in sun.** 1.3 K a watt is for shade. On a sunny wall the sun adds far more than the parts do.
- **A main switch.** A relay on J4 could switch the whole yard. Not in this version: each light already dims itself.
