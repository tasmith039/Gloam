# Flashlight

A printed 18650 flashlight in three builds, which differ only in the head's front:
- **White:** a Luminus SST-20 at 4000 K and CRI 95 under a 20 mm TIR optic. A torch that shows colours as they are.
- **Black light:** a Nichia 365 nm LED in a smooth reflector behind a ZWB2 filter. The filter passes the UV and stops
  the violet a 365 nm LED also gives, so things that fluoresce glow in the dark: scorpions, stains, banknotes,
  minerals, a leak with UV dye in it.
- **Cure light:** a 405 nm LED in a reflector behind glass, with a cure timer. A press runs it for the set time, then
  turns it off. Most UV resins cure at 405 nm.

One 18650 in the body, charged by USB-C at the tail. The body twists off the head a quarter turn: a bayonet sealed by
an O-ring. In the head, a XIAO ESP32-C6 on a stripboard runs three AMC7135 regulators (350 mA each), switched on their
ground by an IRLB8721 for PWM, with a side button. The LED sits on a 20 mm star on a slice of aluminium round bar,
with an NTC in it.

The firmware is the workshop light's, for one cell. The button works with no network at all. The firmware dims the
light when it's hot or the cell is low, and it sleeps while it's off. Home Assistant sees it over Thread while it's
awake.

**Status:** concept, designed 2026-12-08. Nothing is printed or bought yet. The PLA fit check and the PETG set are
sliced and ready. The firmware hasn't been compiled. The emitters' figures are typical ones, not measured.
The seals haven't been tried in rain.

## UV and eyes

Don't look into either UV build, and don't point them at faces or pets. 365 nm barely shows, so the eye doesn't blink
or look away from it. Wear UV-blocking glasses (orange or yellow, rated for 365–405 nm) when you use them for more
than a moment. The planner gives the distance within which the beam's centre is over 1 mW/cm². That is ICNIRP's guide
for UV-A on the eye over about a quarter of an hour.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Flashlight: 3D model](out/flashlight_viewer.html) | The light on a bench, shining on a wall. Switch between the three builds, cut it in half, explode it, turn the lights off. | `out/flashlight_viewer.html` |
| [Flashlight: torch planner](out/torch_planner.html) | Pick the build and put in the cell and the regulators. It gives the run time, when the head gets hot and where it settles, the light at a distance, and for UV the dose, the cure time and the eye's distance. | `out/torch_planner.html` |
| [Flashlight: build guide](out/flashlight_build_guide.html) | Ten steps from picking the build to the first test, with the wiring drawn out, the BOM, and a tick box per step. | `out/flashlight_build_guide.html` |

## The numbers

At the defaults (a 3000 mAh cell, a 22 °C room):

| | White | Black light | Cure light |
| --- | --- | --- | --- |
| Current | 1.05 A (three AMC7135s) | 0.70 A (two) | 1.05 A (three) |
| Light | ≈267 lm, 1250 cd, 71 m throw | ≈510 mW of 365 nm, 0.17 mW/cm² at 1 m | ≈950 mW of 405 nm, 124 mW/cm² at 50 mm |
| In regulation | 165 min of 168 | 122 min of 254 | 144 min of 168 |
| Heat | 2.8 W: dims after 3 min, settles at 65 % | 1.8 W: dims after 8 min, settles at 91 % | 2.6 W: dims after 4 min, settles at 70 % |
| UV | | over 1 mW/cm² within 0.4 m | over 1 mW/cm² within 0.6 m; 1000 mJ/cm² in 8 s |

The 365 nm LED needs about 3.6 V at 0.7 A. The AMC7135s need 0.12 V more, so it falls out of regulation with about
half the cell left and dims with the cell after that. Asleep, it draws about 22 µA, and the cell loses about 3 % a
month on its own: it keeps a charge for about two years.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Body | 28 mm across. The USB-C charger's bay at the tail, its port through the end; the cell; the spigot with its O-ring groove and two bayonet lugs. Grip flutes. | PETG, tail down |
| Head | 30 mm across, 34 at the front. The bayonet's slots; the stripboard's bay on two ledges; the button's hole; the slug's bore and the optic's; three inserts in the front. | PETG, front down |
| Bezel | Holds the optic, or the reflector and the window, on an O-ring. Three M2 screws. | PETG |
| Button | A plunger through the head's wall on an O-ring, onto the sealed switch on the board. | PETG |

The light is 196 mm long. The printed parts are about 70 g of PETG.

## Parametric

```bash
../../.venv/bin/python flashlight.py                    # the white build
../../.venv/bin/python flashlight.py --emitter uv365    # the black light
../../.venv/bin/python flashlight.py --emitter uv405    # the cure light
../../.venv/bin/python flashlight.py --quick            # the fit checks and sums only
```

The printed parts are the same for all three. The emitter sets which build the pages open on, the previews and the
numbers printed. `EMITTERS` holds each LED's figures. `RTH` and `TAU`, the head's heat path and how quickly it warms,
are guesses: measure them on the first one.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/flashlight_pla_fit_check.3mf` (PLA) | 1 Fit check - joint, head front, bezel, button | 55 m | 23 g |
| `out/flashlight_petg_set.3mf` (PETG) | 1 Flashlight - body, head, bezel, button | 2 h 27 m | 46 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08. The PETG file uses `common/printfile.py`'s settings.
The fit check is the joint (both halves), the head's front, the bezel and the button. Twist the joint, press the
slug in and try the button before the full set.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/torch.yaml` is the light. It's the workshop light's firmware for one cell, with `workshop.h`'s heat and
  battery cap, a 15 kHz PWM for the AMC7135s, and a cure timer that only the cure light turns on.
- `flashlight.yaml`, `blacklight.yaml` and `cure-light.yaml` are the three builds.

Flash it over USB the first time with the body twisted off (`esphome run flashlight.yaml`); the XIAO's USB-C faces the
joint. It's a sleepy Thread end device. Turn on **Stay reachable** in Home Assistant before an update over the air.

## Files

| File | What it is |
| --- | --- |
| `flashlight.py` | The model, fit checks, the torch's sums, viewer, planner, BOM, print files and previews. It imports V1's model for its shapes and the print-file writer. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `flashlight.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `torch_planner_template.html` | The two pages' HTML, filled in by `flashlight.py`. The planner re-does `torch_plan()` in JavaScript: keep them in step; `tools/check_parity.py` checks it. |
| `bom.csv` | What to buy, for every build and for each one. `out/bom.md` adds the printed parts' weights. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The emitters' numbers.** The forward voltages and outputs are typical figures, rounded. Measure the current, the
  output and the heat on the first one.
- **A buck driver for the black light.** The 365 nm LED's forward voltage is near the cell's. A boost or buck-boost
  driver would keep it in regulation to the end, at the cost of a bigger board.
- **The seal.** O-rings at the joint, the bezel and the button, and a plug in the USB-C. Splash-proof is the aim;
  it hasn't been tried.
- **A pocket clip and a lanyard hole.** Not drawn yet.
