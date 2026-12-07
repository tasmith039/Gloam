# Eave lights

An open alternative to Govee's Permanent Outdoor Lights. A run of addressable light points is fixed for good under
the soffit, just behind the fascia, aimed straight down, and Home Assistant runs it through ESPHome.

Each light point is a printed puck. A base screws to the soffit, and a cap slides onto it and clicks home. The cap
holds a 12 V WS2811 12 mm bullet, dome down, and the string's cable leaves through notches in both ends. A sealed box
on the wall below the eave holds the Spotlight V2 control board, the power buses and the fuses. A run planner works out
the strings, the supply, the power feeds and the firmware settings for any length of eave.

**Status:** concept, designed 2026-12-07. Nothing is printed or bought yet. The PLA fit check and the ASA batch are
sliced and ready.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Eave lights: 3D model](out/eave_lights_viewer.html) | The eave with four pucks, the box and the supply. Puck, box and gauge views, explode, cut-away, lights on with patterns, and the RGBW cap for later. | `out/eave_lights_viewer.html` |
| [Eave lights: run planner](out/run_planner.html) | Put in each stretch of eave. It gives points, strings, controllers, the supply, where each power feed joins with its fuse and wire, the voltage at every point, the data-lead advice, the ESPHome YAML and a shopping list. | `out/run_planner.html` |
| [Eave lights: build and install guide](out/eave_build_guide.html) | Fourteen steps from planning to the first power-up, with the box wiring, the run and the feed T drawn out, the BOM, and a tick box per step. | `out/eave_build_guide.html` |

The control board has its own pages: [Spotlight V2 board](../board-v2/out/board_viewer.html).

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Puck base | Two #6 stainless screws into wood. A 45° dovetail with two small bumps the cap clicks over. | ASA, soffit face down |
| Bullet cap | Holds the bullet in a 12 mm hole in 1.5 mm of plastic. The cable bends over the bullet's tail (8 mm radius) and out of both ends. Hangs 46 mm, 53 mm with the dome. | ASA, floor down |
| RGBW cap (later) | A 14 mm deep cap for a custom RGBW board, LED down behind a diffuser. Modelled to prove the base takes it. | Not printed yet |
| Cable clip | Snaps over the cable between caps, one #6 screw. One per span at 280 mm. | ASA, on an end |
| Spacing gauge | Slides onto the last base and clicks. Its two guides give the next base's pilot holes, one pitch along. Two pieces joined by a dovetail. | PLA is fine |
| Controller box | 200 × 128 × 67 mm with its lid, on the wall. A 2 mm cord in the rim and eight M3 screws into heat-set inserts seal it. Its floor has six 1/4 in NPT glands and an M12 vent. Inside: the V2 board on standoffs, two WAGO 221-415 buses and four ATM fuse holders. | ASA, back down |
| Box lid | Located by a plug in the opening. | ASA, face down |

**Wiring.** The supply comes into the +12 V and GND buses. Each output has its own fuse: the board (1 A), the run
start and up to two power feeds. Only DATA comes off the board's J2. The run's 12 V and GND come from the box's fuse
and bus, so the run's current never goes through the board. Feeds carry 12 V and GND only, into a T at a string joint.

**Data lead.** R1 on the board is 680 Ω up to 2 m from the box to the first bullet, and 220 Ω (0.6 W) up to 8 m.
Beyond that, move the box or add a null pixel.

## Parametric

`PITCH` is the distance between light points, centre to centre. It sets the spacing gauge, the clips per span, the
print batch and the scene. The strings' leads must be at least `PITCH + 20` mm.

```bash
../../.venv/bin/python eave_lights.py               # PITCH 280 mm: strings with 12 in (305 mm) leads
../../.venv/bin/python eave_lights.py --pitch 150   # everything in out/ for a 150 mm pitch
../../.venv/bin/python eave_lights.py --quick       # the fit checks only
```

Other numbers to set once a string is in hand:
- `CABLE_D` is the string's cable, 5.0 mm in the model. The notches and clips follow it.
- `BUL_HOLE_D` is the bullet's hole, 12.0 mm. That's what the P2S printed right for the spotlight's bullets.
- `DETENT_H` is how hard the cap clicks.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/eave_lights_pla_fit_check.3mf` (PLA) | 1 Two pucks, two clips and the gauge | 1 h 42 m | 58 g |
| | 2 Controller box | 4 h 13 m | 179 g |
| | 3 Box lid | 1 h 31 m | 74 g |
| `out/eave_lights_asa_batch.3mf` (ASA) | 1 Batch of 14 pucks: base, cap and clip each | 6 h 48 m | 191 g |
| | 2 Controller box | 4 h 20 m | 144 g |
| | 3 Box lid | 1 h 33 m | 60 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-07. The ASA file uses Bambu's ASA profile laid over the
P2S settings (`bambu_p2s_asa.config`, made with V1's `make_bambu_config.py`).

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/eave.yaml` is the eave package: a WS2811 strip on D0 with the power cap and effects.
- `eave-lights.yaml` is this controller: Thread only, 81 points, with Front and Garage partitions.

Copy the planner's settings into it, then build and flash it with `esphome run eave-lights.yaml` or from the ESPHome
dashboard. It needs ESPHome 2026.11 or newer (base.yaml's OTA `encryption`).

## Files

| File | What it is |
| --- | --- |
| `eave_lights.py` | The model, fit checks, viewer, planner, BOM, print files and previews. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `eave_lights.py` calls it. |
| `viewer_template.html`, `run_planner_template.html` | The two pages' HTML, filled in by `eave_lights.py`. |
| `bom.csv` | What to buy, per light point, controller, run and feed. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | Print settings for the ASA file. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The RGBW puck board.** SK6812 RGBW at 5 V, or WS2814 at 12 or 24 V, which suits long runs better. Its cap is
  modelled, so the bases already take it.
- **The soffit.** Vinyl, aluminium or wood, and where the nailer is. That decides the screws, or whether a batten goes
  up first.
- **The string.** Order one 50-bullet string with the right leads, then print the fit check against it: the hole, the
  cable notches, the clips.
