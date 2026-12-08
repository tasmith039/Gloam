# Solar path stake

A path light with no cable to bury. A small 6 V panel on its lid charges one 18650 cell through a CN3791 solar
charger module. At dusk the XIAO turns the light on and goes back into deep sleep with the light's pin held on, so six
warm-white LEDs glow under the hood for hours while the XIAO draws microamps. The hood hides the LEDs and throws their
light down onto the path. Home Assistant sees the battery, the panel and the light through ESPHome over Thread, each
time the stake wakes to report.

The power budget is the hard part, so everything here is built around it. The panel is the light sensor: by day the
XIAO wakes every 15 minutes, reads the panel's voltage and sleeps again without starting the radio. The light runs
straight from the cell through one resistor, with no boost converter, so it costs only what the LEDs take.

**Status:** concept, designed 2026-12-07. Nothing is printed or bought yet. The PLA fit check and the ASA set are
sliced and ready. The firmware passes `esphome config` and compiles, but hasn't run on hardware: holding the light's
pin on through deep sleep is the key thing to try first. The power figures are worked out, not measured. Nothing has
been rain-tested.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Solar path stake: 3D model](out/solar_stake_viewer.html) | Three stakes along a garden path. Slide or play the time of day to see the sun go down and the stake glow when the firmware would light it, with what it's doing at each moment. Path, stake, inside and under-the-hood views, explode, lid off. | `out/solar_stake_viewer.html` |
| [Solar path stake: solar planner](out/solar_planner.html) | Put in the panel, your winter sun and how long it should glow. It gives what a day puts in and a night takes out, how many dull days it rides through, how many hours of glow your sun pays for, the lumens, the warnings and the ESPHome lines. | `out/solar_planner.html` |
| [Solar path stake: build guide](out/solar_build_guide.html) | Ten steps from planning to measuring the currents, with the wiring drawn out, the BOM, and a tick box per step. | `out/solar_build_guide.html` |

## The stake

The model is a 125 × 75 mm head on a 240 mm post, standing 295 mm above the ground with a 150 mm spike below. The
LEDs are 249 mm up.

With a 6 V 1 W panel, six LEDs of 5 V 2835 strip and a 3000 mAh cell:

| | At the defaults |
| --- | --- |
| Light | ≈10 lm at ≈29 mA, 5 h from dusk; 20 to 41 mA as the cell runs from 3.4 to 4.15 V |
| Asleep | about 28 µA: the XIAO 15, the cell's divider 2, its protection 3, the charger's drain in the dark 8 (a guess) |
| A day | 145 mAh: 143 the glow, 1.3 reports, 0.4 looking for dusk, 0.7 asleep |
| Into the cell | ≈264 mAh on a winter day of 1.5 sun hours (a flat panel, around 40 to 45° N); ≈176 mA in full sun |
| No sun | about 18 nights from a full cell |

Nearly all of it is the glow, so the glow's hours and the board's resistor set how far the panel goes. At 1.5 sun
hours the panel pays for about 9 h of glow a night. Further north the winter sun is far less: at 50° N a December day
gives about 0.7 sun hours, enough for about 4 h. The planner works it out for yours.

The panel's watts, the share that reaches the cell (65 %), the XIAO's awake and sleep currents and the charger's drain
are estimates. The build guide's last step measures the currents, and the planner takes yours.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Tub | The head's box. Holds the cell's holder between two stops, the charger module and the stripboard on two posts. Four corner posts take the lid's heat-set inserts. The floor has the strip lead's hole and the hood's two screw holes. | ASA, floor down |
| Lid | A flat plate with a lip the panel is bedded in on silicone. The lip is open at the corners, so rain runs off; the lid's four M3 screws sit there, over a foam gasket on the tub's rim. The panel's lead comes down through a hole under it. | ASA, plate down |
| Hood | Screws up under the tub's floor with two M3 screws from inside. Its skirt hides the LEDs from anyone a step or two away; its core carries the strip in a groove, takes the post in a socket, and has the strip's lead up its bore. | ASA (white), upside down |
| Post | A 25 mm tube, 20 mm into the hood and into the spike. A locking screw through the core's side holds the head on. | ASA, upright with a brim |
| Spike | A cross of fins under a collar with the post's socket. The socket's floor is a cone, so it prints with no bridge, and a drain lets out rain that runs down the post. | ASA, socket down |

**The light.** Six LEDs of 5 V 2835 strip (60 a metre, a resistor beside each) once round the hood's core, facing the
skirt. They run straight from the cell: BAT+ through a 10 Ω resistor on the board, the LEDs and their own resistors,
then the MOSFET to ground. Each LED takes (cell − Vf) ÷ (its resistor + 6 × 10 Ω).

**Power.** The panel into a CN3791 charger module for 6 V panels, which holds the panel near its best voltage and
charges one protected 18650 to 4.2 V. The cell feeds the XIAO's BAT pads.

**The board.** A 46 × 20 mm piece of stripboard holds the XIAO on its pins, the light's IRLB8721 with its 100 Ω gate
resistor and 100 k pull-down, the 10 Ω light resistor, and two dividers with 100 nF each: 1 MΩ + 1 MΩ for the cell
on D0, 1 MΩ + 220 kΩ for the panel on D1. The light's gate is on D2: it's one of the ESP32-C6's low-power pins, which
can be held through deep sleep.

## Parametric

```bash
../../.venv/bin/python solar_stake.py                 # a 1 W panel, a 240 mm post
../../.venv/bin/python solar_stake.py --panel 2       # a 2 W panel (136 x 110 mm): a bigger head, twice the winter charge
../../.venv/bin/python solar_stake.py --post 180      # a shorter stake
../../.venv/bin/python solar_stake.py --quick         # the fit checks only
```

The head follows the panel. With the 2 W panel the head's three parts no longer fit one plate, so the ASA file has a
plate each. A post over 250 mm won't fit the P2S: the model says so in a `CHECK:` line.

Other numbers to set once the parts are in hand:
- `PANELS` holds the panels' sizes and watts. Measure yours: the lid's lip is made for it.
- `R_LED` (the strip's own resistor, marked on it), `R_SET` (the board's), `LED_VF` and `LM_PER_W` are the light.
- `CELL_MAH`, `AWAKE_MA`, `CHECK_MA` and the sleep currents are the budget. `SUN_H` and `NIGHT_H` are the winter day
  it's checked against. The planner takes yours.
- `CHARGER` is the CN3791 module, 40 × 26 mm. Modules vary: check yours fits beside the board.
- `HOLDER` is the cell's holder, 77.5 × 21 mm. Check a protected cell fits yours.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/solar_stake_pla_fit_check.3mf` (PLA) | 1 Fit check - panel frame, hood socket, spike collar, post end | 59 m | 29 g |
| `out/solar_stake_asa_set.3mf` (ASA) | 1 Solar stake head - tub, lid, hood | 3 h 9 m | 104 g |
| | 2 Solar stake - post and spike | 4 h 35 m | 52 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-07. The ASA file uses the same P2S ASA settings as the
eave lights (`bambu_p2s_asa.config`). The fit check is the lid's frame (lay the panel in it) and the post's fit in the
hood's socket and the spike's collar. The post is 240 mm tall and thin: give it a brim.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/solar_stake.yaml` is the stake's behaviour: dusk from the panel, the glow held through deep sleep, the
  night and morning checks, reports at dusk, the glow's end, dawn and every 6 h by day, Glow hours and Glow at dusk
  in Home Assistant, the battery and the panel, and a "Stay awake" switch for updates over the air.
- `packages/solar_stake.h` is the decision each wake-up makes, `step()`, with nothing of ESPHome in it, and the held
  pin. `solar_stake.py` has the same logic as `stake_step()`, and `tools/check_parity.py` compiles the header and runs
  the two side by side.
- `solar-stake.yaml` is this stake: Thread only, the cell on D0, the panel on D1, the light on D2.

Copy the planner's ESPHome lines into it, then flash it over USB the first time with `esphome run solar-stake.yaml`.
After a power-up it stays awake five minutes so Home Assistant can find it. It needs ESPHome 2026.11 or newer
(base.yaml's OTA `encryption`). Between reports it shows as unavailable in Home Assistant: that's normal for a battery
device in ESPHome. A cell under 3.45 V at dusk skips the glow, so a dull spell can't run it flat.

## Files

| File | What it is |
| --- | --- |
| `solar_stake.py` | The model, fit checks, power budget, the firmware's day in Python, viewer, planner, BOM, print files and previews. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `solar_stake.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `solar_planner_template.html` | The two pages' HTML, filled in by `solar_stake.py`. The planner re-does the power sums in JavaScript: keep it in step with `power_plan()`. The viewer re-does `sun_elev()`. `tools/check_parity.py` checks both. |
| `bambu_p2s_asa.config` | The P2S ASA settings, as the eave lights'. |
| `bom.csv` | What to buy: the light, power, the stripboard and the fixings. `out/bom.md` adds the printed parts' weights. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The held pin.** The glow is cheap because the XIAO sleeps through it with D2 held high. The ESP32-C6 is meant to
  hold its low-power pins through deep sleep, but it hasn't been tried on this board. If it doesn't hold, the fallback
  is to stay awake through the glow with the radio off, which costs far more.
- **Winter.** The budget is checked against 1.5 sun hours on a flat panel. A panel tilted to the south catches much
  more of a low winter sun; a tilting lid would help further north, or the 2 W panel.
- **Charging in the cold.** Li-ion cells mustn't be charged below freezing. The CN3791 has a pin for a thermistor;
  whether a module wires one varies. Where winters freeze, fit one, or bring the head in.
- **Dusk.** How the panel's voltage falls at dusk depends on the panel and the charger's load on it. `dusk_v` is a
  first guess: Home Assistant shows the panel's voltage, so set it from what yours reads.
- **The seal.** A foam gasket under the lid and silicone under the panel. Nothing here has been rain-tested.
- **Thread as a sleepy device.** The stake joins as a minimal Thread device each time it reports. Staying attached as
  a sleepy end device might cost less. Not tried yet.
