# Closet light

A battery light for a closet or a cabinet. A bar of warm-white LED strip in aluminium channel runs from a small printed
body under a shelf. A magnetic contact on the door wakes it: the light fades on as the door opens and off as it shuts.
In between, the XIAO sleeps on a few microamps, so one 18650 cell lasts months. It charges through the XIAO's own
USB-C. Home Assistant sees the door, the light and the battery through ESPHome over Thread.

The light doesn't wait for Home Assistant. The door's contact wakes the XIAO and the light is on within half a second;
the XIAO joins Thread and reports while the door is open, and goes back to sleep once it shuts.

**Status:** concept, designed 2026-12-07. Nothing is printed or bought yet. The PLA fit check and the PETG set are
sliced and ready. The firmware passes `esphome config` but hasn't been compiled. The battery figures are worked out,
not measured: the awake and sleep currents are estimates.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Closet light: 3D model](out/closet_light_viewer.html) | A closet with the light under its shelf and the contact on the door frame. Open and shut the door to see the light fade on and off as the firmware does it. Closet, light, inside and door contact views, explode, lid off, dark. | `out/closet_light_viewer.html` |
| [Closet light: battery planner](out/battery_planner.html) | Put in the cell, the strip and how often the door opens. It gives how long a charge lasts, where a day's charge goes, the lumens, the current from the cell, the warnings and the ESPHome lines. | `out/battery_planner.html` |
| [Closet light: build guide](out/closet_build_guide.html) | Ten steps from planning to measuring the currents, with the wiring drawn out, the BOM, and a tick box per step. | `out/closet_build_guide.html` |

## The light

The model is a 300 mm bar under a shelf at 1.7 m, by the door of a walk-in closet. The body is 212 × 28.8 × 27.8 mm
with its tab and lid, so the whole light is about 500 mm long.

With 8 W/m 5 V COB strip at 70 % and a 3000 mAh cell:

| | At the defaults |
| --- | --- |
| Light | 2.3 W at full; 1.6 W and about 164 lm at 70 % |
| From the cell | 534 mA while it's lit, at 3.6 V through an 85 % boost module |
| Asleep | about 23 µA: the XIAO 15, the divider 2, the door's pull-up 3, the cell's protection 3 |
| A day | 31.9 mAh at six openings of 30 s: 26.7 lit, 4.2 awake, 0.4 check-ins, 0.6 asleep |
| A charge | about 80 days, from 85 % of the cell |

Most of the charge goes to the light, so a shorter bar or a lower brightness stretches it most: a 200 mm bar gets about
112 days. The XIAO's awake current (70 mA here, with Thread's radio on) and its sleep current are estimates; the build
guide's last step measures them, and the planner takes yours.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Body | The floor goes against the shelf. Holds the stripboard on two posts, the boost module between rails, and the cell's holder behind a bulkhead. The channel pushes into a socket at the far end. A tab at the USB end and two ears by the socket take #6 wood screws. The USB-C port and the door lead's hole are in the near end. | PETG, floor down |
| Lid | Faces the room. A tongue at the USB end hooks under the end wall; two M3 screws go into heat-set inserts in the bulkhead and the nose. A pin hole shows the XIAO's charge LED. | PETG, face down |
| Far clip | A sleeve with two screw ears that holds the channel's far end to the shelf. | PETG |

**The bar.** A 17 × 7 mm aluminium channel with an opal diffuser and an end cap, cut 12 mm longer than the bar to go
into the socket. The 5 V COB strip is stuck to its floor, 8 mm short of the end.

**Power.** One protected 18650 on the XIAO's BAT pads; the XIAO charges it from its USB-C. An MT3608 boost module set
to 5.0 V feeds the strip. Q1, an IRLB8721, switches the module's ground, so it draws nothing while the light is off.

**The board.** A 58 × 20 mm piece of stripboard holds the XIAO on its pins, Q1 and Q2 (the strip's PWM), their gate
resistors and pull-downs, the door's 1 MΩ pull-up and 100 nF, and the battery divider (two 1 MΩ and 100 nF on D0).

**The door.** An MC-38 wired contact, closed while its magnet is beside it. The door opening breaks it, D1 goes high
through the pull-up, and that wakes the XIAO.

## Parametric

```bash
../../.venv/bin/python closet_light.py                 # a 300 mm bar
../../.venv/bin/python closet_light.py --length 200    # a 200 mm bar for a cabinet
../../.venv/bin/python closet_light.py --quick         # the fit checks only
```

Over about 380 mm of 8 W/m strip, the strip wants more than the boost module's 3 W. The model says so in a `CHECK:`
line and the firmware's power cap holds the brightness down.

Other numbers to set once the parts are in hand:
- `CELL_MAH`, `AWAKE_MA` and the sleep currents are the battery sums. The planner takes yours.
- `STRIP_W_PER_M` and `LM_PER_W` are the strip.
- `CH_W` and `CH_H` are the channel, 17 × 7 mm. The socket and the far clip follow them.
- `HOLDER` is the cell's holder, 77.5 × 21 mm. Holders vary: check a protected cell fits yours.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/closet_light_pla_fit_check.3mf` (PLA) | 1 Fit check - USB end, socket end, far clip | 35 m | 15 g |
| `out/closet_light_petg_set.3mf` (PETG) | 1 Closet light - body, lid, far clip | 2 h 42 m | 58 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-07. The PETG file uses the shared P2S PETG settings
(`../common/bambu_p2s_petg.config`). It's indoors, so PETG is plenty: no ASA. The fit check is the body's two ends: the
USB-C port against the XIAO, and the channel's socket.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/closet.yaml` is the light's behaviour: deep sleep woken by the door, the light on at the last brightness
  set in Home Assistant, off after a few minutes if the door is left open, a check-in every 12 h to report the battery,
  and a "Stay awake" switch for updates over the air.
- `closet-light.yaml` is this light: Thread only, the battery on D0, the door on D1, the boost module on D2 and the
  strip on D3.

Copy the planner's ESPHome lines into it, then flash it over USB the first time with `esphome run closet-light.yaml`.
After a power-up it stays awake five minutes so Home Assistant can find it. It needs ESPHome 2026.11 or newer
(base.yaml's OTA `encryption`). Between wake-ups it shows as unavailable in Home Assistant: that's normal for a battery
device in ESPHome.

## Files

| File | What it is |
| --- | --- |
| `closet_light.py` | The model, fit checks, battery sums, viewer, planner, BOM, print files and previews. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `closet_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `battery_planner_template.html` | The two pages' HTML, filled in by `closet_light.py`. The planner re-does the battery sums in JavaScript: keep it in step with `battery_plan()`; `tools/check_parity.py` checks it. |
| `bom.csv` | What to buy: the light, power, the stripboard, the door contact and the fixings. `out/bom.md` adds the printed parts' weights. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The currents.** The days a charge rest on the XIAO's awake and sleep currents. Measure both on the first light.
- **Charging.** The XIAO charges at its own rate, about 100 mA, so a flat cell takes a day. A faster charger board
  would need room in the body.
- **Thread as a sleepy device.** The XIAO joins as a minimal Thread device each time it wakes. How long that takes
  sets the awake time; it may be quicker to stay attached as a sleepy end device. Not tried yet.
- **A cabinet version.** A shorter body with the contact built in, for a cabinet door that closes onto it, would save
  the lead.
