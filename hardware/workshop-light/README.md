# Portable workshop light

A battery work light for the bench, the car or the loft. A head of high-CRI COB strip on a finned aluminium heat sink
tilts between two arms on a base that holds three 18650 cells. One button runs it with no network at all: press for on
and off, hold to dim, double press to see the battery. In reach of Thread, Home Assistant sees the light, the battery
and the heat sink's temperature through ESPHome. It charges from USB-C, sticks to steel with four magnets in its floor,
and screws onto a camera tripod or hangs from a printed hook.

The firmware guards it two ways. Over 60 °C on the heat sink it dims, down to a quarter at 75 °C. As the pack runs
down it caps the brightness, then turns the light off before the cells are flat. Between uses the XIAO sleeps and the
button wakes it.

**Status:** concept, designed 2026-12-07. Nothing is printed or bought yet. The PLA fit check and the PETG set are
sliced and ready. The firmware passes `esphome config` but hasn't been compiled. The run times and the heat sink's
temperature are worked out, not measured: the heat sink's K/W and the currents are estimates.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Workshop light: 3D model](out/workshop_light_viewer.html) | The light on a bench, aimed at a vise. Change the brightness and the tilt, and turn the room dark to see what it lights. Bench, light, inside, head and underneath views, explode, lid off. | `out/workshop_light_viewer.html` |
| [Workshop light: run-time planner](out/runtime_planner.html) | Put in the cells, the strip and the heat sink. It gives the hours a charge at each brightness, how hot the heat sink gets, the days asleep, the charging time, the checks and the ESPHome lines. | `out/runtime_planner.html` |
| [Workshop light: build guide](out/workshop_build_guide.html) | Eleven steps from planning to measuring the heat and the currents, with the wiring drawn out, the BOM, and a tick box per step. | `out/workshop_build_guide.html` |

## The light

The base is 191 × 73 × 47 mm, and the head's pivot is 89 mm above the floor. The head is 163 × 69 × 36 mm and turns
from straight up to straight down.

With five 140 mm rows of 14 W/m 24 V COB strip and three 3000 mAh cells:

| | Full | Half | A quarter |
| --- | --- | --- | --- |
| Light | 9.8 W, about 930 lm | 4.9 W, about 470 lm | 2.5 W, about 230 lm |
| At 1 m | about 300 lux | about 150 lux | about 75 lux |
| A charge | about 2.6 h | about 5.2 h | about 10 h |
| The heat sink | about 46 °C | about 35 °C | about 30 °C |

These are in a 25 °C room. The pack holds 29 Wh to use, from 90 % of three cells at 3.6 V. The heat sink's 3 K/W is an
estimate for a 150 × 60 × 25 mm finned profile standing in still air; the build guide's last step measures yours, and
the planner takes it.

Asleep it takes about 355 µA: the buck module most of it (250 µA), then the XIAO, the charger, the BMS and the divider.
That's about 310 days on the shelf before the cells are flat. A smaller buck module with a lower quiescent current is
the thing to change if that matters. With **Stay reachable** on, it stays awake on Thread so Home Assistant can turn it
on: about a week.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Base | Holds the cells in their holder, the BMS, the charger, the boost and buck modules and the stripboard. The USB-C port is in the left end, the button in the front wall. Four magnets and a 1/4-20 nut are in the floor; four M4 inserts in the corner columns. | PETG, floor down |
| Lid | Closes the base. The head's lead comes through its middle. The arms' feet screw through it into the base's inserts, so they hold it on. | PETG, top face down |
| Arms (2) | Stand on the lid and carry the head on M5 bolts. Each has a counterbore for the knob's hub. | PETG, outer face down |
| Knobs (2) | An M5 × 25 bolt's head glued into each. Tightened, they hold the head's tilt against nylon washers. | PETG |
| Shell | The head's body. The heat sink goes in from the back, fins out; two M5 inserts in its end bosses take the knobs' bolts. | PETG, front face down |
| Bezel | Holds the diffuser over the strip with four M3 screws. | PETG, front face down |
| Hook | Bolts onto the tripod nut with a 1/4-20 bolt, for hanging the light from a nail, a rafter or a shelf; the head tilts down to the work. | PETG, flat |

**The head.** A 150 × 60 mm aluminium heat sink with a 5 mm base and 24 fins 20 mm tall. Five rows of 24 V COB strip
are stuck across its face, 11.2 mm apart and linked in parallel. A 10 k NTC is glued between two fins. A 2 mm opal
acrylic diffuser sits in the bezel.

**Power.** Three 18650s in series (9 to 12.6 V) in a holder, with a 3S BMS. A USB-C 3S charger module charges them at
about 1 A, so a flat pack takes about 3.5 h. An XL6009 boost module set to 24 V feeds the strip; Q1 switches its
ground, so it draws nothing while the light is off. An MP1584 buck module set to 5 V feeds the XIAO.

**The board.** A 46 × 20 mm piece of stripboard holds the XIAO on its pins, Q1 and Q2 (the strip's PWM, at 20 kHz),
their gate resistors and pull-downs, the battery divider (1 MΩ and 220 k on D0), the NTC's 10 k from D5, and the
button's 1 MΩ pull-up and 100 nF on D2.

## Parametric

```bash
../../.venv/bin/python workshop_light.py              # five rows of strip
../../.venv/bin/python workshop_light.py --rows 3     # three rows: dimmer, cooler, 4.3 h at full
../../.venv/bin/python workshop_light.py --quick      # the fit checks only
```

The heat sink's face takes five rows at most; six run into the shell, and the model says so in a `CHECK:` line.

Other numbers to set once the parts are in hand:
- `CELL_MAH`, `USABLE`, `XIAO_MA` and `SLEEP_UA` are the battery sums. The planner takes yours.
- `STRIP_W_PER_M`, `LM_PER_W` and `ROW_L` are the strip.
- `HS_L`, `HS_H`, `HS_BASE`, `HS_FIN` and `RTH` are the heat sink. The shell and the bezel follow its size.
- `HOLDER` is the cell holder, 77.5 × 60.5 × 21 mm. Holders vary.
- `HOT_C` and `CUT_C` are where the firmware starts to dim and where it gets to a quarter.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/workshop_light_pla_fit_check.3mf` (PLA) | 1 Fit check - charger end, tripod nut, arm, knob, shell end | 1 h 29 m | 44 g |
| `out/workshop_light_petg_set.3mf` (PETG) | 1 Workshop light - base and lid | 5 h 52 m | 131 g |
| | 2 Workshop light - head, arms, knobs, hook | 2 h 48 m | 54 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-07. The PETG file uses the shared P2S PETG settings
(`../common/bambu_p2s_petg.config`). PETG is plenty for the heat sink's 46 °C: the shell only touches the heat sink at
its ledges and screws. Leave it out of a hot car, where it could pass PETG's softening point.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/workshop.yaml` is the light's behaviour: the button (press, hold to ramp, double press for the battery),
  the heat and battery cap, deep sleep after ten minutes off, a check-in every 12 h, and a "Stay reachable" switch.
- `packages/workshop.h` is the cap's sums, the same as `brightness_cap()` in `workshop_light.py`.
- `workshop-light.yaml` is this light: Thread only, the battery on D0, the NTC on D1 (fed from D5), the button on D2,
  the strip on D3 and the boost module on D4.

Copy the planner's ESPHome lines into it, then flash it over USB the first time with `esphome run workshop-light.yaml`.
After a power-up it stays awake five minutes so Home Assistant can find it. It needs ESPHome 2026.11 or newer
(base.yaml's OTA `encryption`).

## Files

| File | What it is |
| --- | --- |
| `workshop_light.py` | The model, fit checks, run and heat sums, viewer, planner, BOM, print files and previews. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `workshop_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `runtime_planner_template.html` | The two pages' HTML, filled in by `workshop_light.py`. The planner re-does the run and heat sums in JavaScript: keep it in step with `run_plan()`; `tools/check_parity.py` checks it. |
| `bom.csv` | What to buy: the head, power, the stripboard, the mounts and the fixings. `out/bom.md` adds the printed parts' weights. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The heat sink.** 3 K/W is a guess for this size of profile. Measure it at full on the first light; if it runs hot,
  a deeper profile or a lower `max_power` are the fixes.
- **The buck module's standby.** Most of the asleep current is the MP1584's. A low-quiescent regulator (an LDO from
  the pack won't do at 12 V) would stretch the shelf life a lot.
- **Charging while lit.** The charger module and the boost share the pack. Running at full while charging works but
  slows the charge; nothing stops it yet.
- **A floodlight head.** A wider heat sink with more rows, on the same base, for a car bay or a loft.
