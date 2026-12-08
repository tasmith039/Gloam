# Garage parking guide

A light bar on the garage's front wall that shows how far the car has left to go. An ultrasonic sensor at bumper
height measures the gap; the bar goes green as the car comes in, amber over the last stretch, then red at the stop,
and flashes red if the car goes past it. The bar fills in from both ends towards the middle as the car closes in, so
it reads at a glance without the colour. Once the car has been still for 30 s the bar goes dark, so it isn't lit all
night.

It runs on the V2 control board in its rings build: the strip on J2's data line, the sensor and a button on J4. Home
Assistant sees the distance, whether a car is in, and the stop, through ESPHome over Thread. The guide itself runs on
the board, so it works with Home Assistant down.

**Status:** concept, designed 2026-12-07. Nothing is printed or bought yet, the V2 board (ordered 2026-12-07) hasn't
been built, and the sensor hasn't been tried on a car. The PLA fit check and the PETG set are sliced and ready. The
firmware compiles on ESPHome 2026.8.2 with the two 2026.11-only lines taken out (`min_version` and OTA `encryption`);
it hasn't run on hardware.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Garage parking guide: 3D model](out/parking_guide_viewer.html) | A garage with the bar on the front wall and the pod at bumper height. Drag the car in and watch the bar do what the firmware does; "Drive in" plays it. Garage, driver's seat, bar, inside and sensor views, explode, lid off, dark. | `out/parking_guide_viewer.html` |
| [Garage parking guide: planner](out/parking_planner.html) | Put in the car, the garage and where things go. It works out the stop, what of the wall the driver can see over the bonnet, a height for the bar, the sensor's reach, and the ESPHome lines. A side view draws the sight lines and the beam. | `out/parking_planner.html` |
| [Garage parking guide: build guide](out/parking_build_guide.html) | Ten steps from planning to setting the stop, with the wiring drawn out, the BOM, and a tick box per step. | `out/parking_build_guide.html` |

## The guide

The model is a family saloon (4.7 m) in a 6 m garage, parked 600 mm short of the front wall. The bar is 30 pixels,
500 mm long, at 1200 mm; the pod is at 450 mm on the car's centre line.

| | At the defaults |
| --- | --- |
| The stop | 58 cm from the sensor: the 600 mm gap less the pod's 19.6 mm depth |
| The guide starts | 308 cm out, 250 cm before the stop |
| Amber | the last 60 cm |
| Red | from 5 cm short of the stop; flashing red from 10 cm past it |
| Dark | after 30 s with the distance within 4 cm, and always past 4 m, the sensor's reach |
| The driver sees | 661 to 2389 mm up the wall at the stop, between the bonnet and the windscreen's top |
| Behind the car | 700 mm to the garage door |
| The strip | 3.0 W a colour at full; capped at 6.0 W, run at 50 % |

How many pixels are lit is `ceil(half × (1 − f))`, where `half` is half the pixels and `f` is how far through the
range the car is, so at least the middle pair is lit all the way in. The Python model (`guide_frame()`), the viewer,
the planner and `firmware/packages/parking.yaml` all do this the same way: keep them in step.
`tools/check_parity.py` checks the copies against the Python.

**Setting the stop.** Park where you want to stop and hold the button in the box's bottom wall for 2 s: the bar
flashes white and the distance becomes the stop. Home Assistant has a "Save stop here" button and number boxes for the
stop, the range, the amber stretch and how long it stays lit.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Box | On the wall at the bar's left end, two #6 screws through its floor. The V2 board sits on four standoffs with heat-set inserts. The DC jack, the button and the sensor's lead go through the bottom wall; the channel goes 12 mm into a socket in the right-hand wall. 100.8 × 92.8 × 46.4 mm with the lid. | PETG, floor down |
| Lid | Faces the room. A ring plug locates it; four M3 × 8 screws go into inserts in the corner bosses. | PETG, face down |
| Far clip | A sleeve the channel's far end slides through, screwed to the wall by two ears. | PETG |
| Sensor pod | Holds the sensor, its transducers through the face, the lead out of a notch in the top. Two screws through full-depth ears. 19.6 mm deep. | PETG, face down |

**The bar.** A 17 × 7 mm aluminium channel with an opal diffuser and an end cap, cut 520 mm for 30 pixels. The
WS2812B strip (60 a metre, 5 V) is stuck to its floor and wired back to J2 (GND, DATA, LED+).

**The board.** The V2 board's rings build: 12 V in on J1, U1 (TSR 2-2450N, 2 A) with JP1 linked 2-3 for 5 V on the
strip, R1, C3 and D7 on the data line. A 12 V plug-in supply feeds it through a panel jack.

**The sensor.** An HC-SR04-pattern ultrasonic sensor that runs at 3.3 V (RCWL-1601 / Adafruit 4007, or an HC-SR04P),
on J4: trigger on D8, echo on D9, 3V3 and GND. Not the plain 5 V HC-SR04: its echo would put 5 V on the XIAO. A 4-core
alarm cable runs down the wall to the pod. Ultrasonic works on any colour of paint and in the dark, which is why it
won over a time-of-flight sensor on J4's I²C.

**The button.** A 12 mm panel push button on D10 and GND, for saving the stop.

## Parametric

```bash
../../.venv/bin/python parking_guide.py                          # the defaults
../../.venv/bin/python parking_guide.py --pixels 40              # a 667 mm bar
../../.venv/bin/python parking_guide.py --bar-height 1400 --sensor-height 500 --gap 450
../../.venv/bin/python parking_guide.py --quick                  # the fit checks only
```

`--gap` is the front bumper to the wall when parked; the stop follows it. The planner suggests a bar height from the
car's bonnet, the driver's eye and the windscreen's top: put that in `--bar-height` to see it in the model.

Other numbers to set once the parts are in hand:
- `SR` and `POD_HOLE_R` are the sensor's board and the transducers' holes, 45 × 20 mm and 16.7 mm. Most HC-SR04 types share them;
  check yours against the PLA fit check.
- `JACK` and `BUTTON` are the panel jack's and button's holes, 11.2 and 12.2 mm.
- `MAX_W` and `BRIGHT` are the strip's power cap and brightness. Keep the firmware's `max_watts` the same.
- `RANGE_CM`, `AMBER_CM`, `OK_CM`, `OVER_CM` and `IDLE_S` are the guide's defaults; the firmware takes the same
  numbers as substitutions, and Home Assistant can change most of them.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/parking_guide_pla_fit_check.3mf` (PLA) | 1 Fit check - bottom wall, socket, pod, far clip | 1 h 18 m | 37 g |
| `out/parking_guide_petg_set.3mf` (PETG) | 1 Parking guide - box, lid, pod, far clip | 4 h 35 m | 99 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-07. The PETG file uses the shared P2S PETG settings
(`../common/bambu_p2s_petg.config`). A garage is sheltered, so PETG is enough: no ASA. The fit check is the box's
bottom wall (the jack's and button's holes), the channel's socket, the whole pod and the far clip.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/parking.yaml` is the guide: the ultrasonic sensor (median of five readings, every 100 ms), the bar's
  "Guide" effect, the button, the stop and its settings as number boxes, a "Car in" sensor and a throttled
  "Distance" for Home Assistant.
- `parking-guide.yaml` is this light: Thread, the strip on D0, the sensor on D8 and D9, the button on D10.

Copy the planner's ESPHome lines into it, then flash it over USB the first time with `esphome run parking-guide.yaml`.
It needs ESPHome 2026.11 or newer (base.yaml's OTA `encryption`).

## Files

| File | What it is |
| --- | --- |
| `parking_guide.py` | The model, fit checks, sight lines, guide logic, viewer, planner, BOM, print files and previews. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `parking_guide.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `parking_planner_template.html` | The two pages' HTML, filled in by `parking_guide.py`. Both re-do the guide's logic in JavaScript, and the planner the sight lines: keep them in step with `guide_frame()` and `sight()`; `tools/check_parity.py` checks them. |
| `bom.csv` | What to buy: the bar, the board and supply, the box's jack and button, the sensor and the fixings. `out/bom.md` adds the printed parts' weights. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The sensor on a real car.** A sloped or slatted grille can scatter the sound. Try it on the car before fixing the
  pod for good.
- **The floor.** The beam is about 30° wide. Mounted low, it might catch the floor far out; a short hood on the pod
  would narrow it. Not tried yet.
- **Cold garages.** Sound is slower in the cold: about 2 cm short at 0 °C over 3 m. The stop is set in the same
  garage, so it mostly cancels out. A temperature probe on J4 could correct it.
- **A time-of-flight sensor** on J4's I²C (a VL53L1X reads to 4 m) would be smaller, but dark paint and glass reflect
  it poorly, and ESPHome only has it as an outside component.
- **Two cars.** A second pod for the other bay would want two more pins on J4 and a second guide effect.
