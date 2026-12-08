# Grow light shelf

A seed-starting rack from an ordinary chrome wire shelving unit. Full-spectrum white LED strip in aluminium channel
hangs on printed clips under each shelf and lights the trays on the shelf below. Each level is a dimmable light in Home
Assistant through ESPHome over Thread.

The controller keeps the day itself: when the lights come on, how long the day is and how long the sunrise and sunset
fades take. It follows that on its own clock, so the plants still get their day if Home Assistant is down. Each level
also counts its light hours and its daily light integral (DLI). A shelf planner works out the bars, the light at the
plants, the supplies, the fuses and the firmware settings for any shelf.

**Status:** concept, designed 2026-12-07. Nothing is printed or bought yet. The PLA fit check and the PETG set are
sliced and ready. The firmware passes `esphome config` but hasn't been compiled. The light figures are worked out, not
measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Grow light shelf: 3D model](out/grow_shelf_viewer.html) | The rack with three lit levels, the trays, the supplies and the box. Rack, level, clip, junction and box views, explode, cut-away, lights on, and a time-of-day slider that runs the schedule. | `out/grow_shelf_viewer.html` |
| [Grow light shelf: shelf planner](out/shelf_planner.html) | Put in the shelf, the strip and the crop. It gives the light over the trays as a map, the DLI, the brightness to run at, a supply and fuse per level, the warnings, the ESPHome lines and a shopping list. | `out/shelf_planner.html` |
| [Grow light shelf: build guide](out/grow_build_guide.html) | Eleven steps from planning to the first day, with the box wiring, the driver and a level drawn out, the BOM, and a tick box per step. | `out/grow_build_guide.html` |

The control board has its own pages: [Spotlight V2 board](../board-v2/out/board_viewer.html).

## The shelf

The model is a 48 × 24 in (1219 × 610 mm) unit with four shelves 12 in (305 mm) apart, which lights three levels. Each
level takes four 1020 trays. The shelves keep their 1 in (25.4 mm) steps, so `--gap` moves them; printed risers under
the trays bring small plants closer to the light in 25 mm steps.

With six 1000 mm bars of 14.4 W/m strip a level:

| | At the defaults |
| --- | --- |
| Power | 85 W a level, 7.1 A at 12 V, a 10 A fuse |
| Supply | A Mean Well GST160A12 a level, loaded to 62 % |
| Light at the plants | 156 µmol/m²/s on average at 150 mm, 50 at the tray ends, 196 at the most |
| DLI | 9.0 mol/m²/day over a 16 h day at full brightness |

The light is worked out with each bar as a line of Lambertian sources, a strip efficacy of 1.8 µmol/J and 5 % lost to
the channel. Measure it with a PAR meter once the shelf is up, and put the reading in the firmware.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Bar clip | Snaps sideways onto a shelf wire; the channel snaps up into its cradle. Hangs the bar 36 mm under the wire, 8 mm under the trusses. Two per bar, clear of the trusses. | PETG, on its side |
| Junction clip | Clips onto two wires past the bars' ends. Holds a + and a − WAGO 221-415, open at the bottom, with a zip-tie channel. The feed and each pair of bars meet there. | PETG |
| Post clip | Holds a level's feed to the back right post on the way down. | PETG |
| Tray riser | A hollow 56 mm square block, 25 mm a step, that stacks on a ring. Four under a tray per step. | PETG |
| Controller box | 230 × 152 mm, 64 mm tall with its lid, on the top shelf. Eight 1/4 in NPT glands in the back wall, zip-tie slots in the floor. Inside: the V2 board, the driver on standoffs, two WAGO buses and a rack of five ATM fuse holders. | PETG, floor down |
| Box lid | Located by a plug in the opening, four M3 screws into heat-set inserts. Vent slots let the warm air out. | PETG, face down |

**Bars.** Each bar is a 1 m length of 17 × 7 mm aluminium channel with the strip stuck to its floor, no diffuser.
Bars go in pairs: one has a lead to the junction, and a short jumper joins it to its partner.

**Wiring.** One plug-in 12 V supply a level, so there's no mains wiring. Each supply's + goes through its level's fuse
to that level's feed; every − meets on the GND bus. Supply 1 also feeds the board through a 1 A fuse. A 14 AWG feed
runs down the back right post to each level's junction.

**The driver.** The V2 board is fitted with its power and logic only (the "shelf build" in the BOM). Six wires from
its J4 breakout (D3, D8, D9, D10, 5 V and GND) go to a stripboard driver: a 74HCT125 lifts the PWM to 5 V for four
IRLB8721 logic-level MOSFETs, each on a heat sink and switching its level's − side, up to 8 A. Pull-downs keep the
lights off while the XIAO boots. The fourth channel is spare.

## Parametric

```bash
../../.venv/bin/python grow_shelf.py                     # 6 bars of 1000 mm, shelves 12 in apart
../../.venv/bin/python grow_shelf.py --bars 5 --gap 355.6  # five bars, shelves 14 in apart
../../.venv/bin/python grow_shelf.py --bar-length 900    # shorter bars for a narrower shelf
../../.venv/bin/python grow_shelf.py --quick             # the fit checks only
```

Other numbers to set once the shelf and strip are in hand:
- `WIRE_D` and `MESH_PITCH` are the shelf's mesh wire, 4.0 mm on a 25.4 mm pitch in the model. The clips follow them.
- `TRUSS_D` and `TRUSS_X` are the trusses under the shelf. The bars must hang below them.
- `STRIP_W_PER_M` and `EFFICACY` are the strip. The planner takes yours too.
- `FEED_D` is the feed cable, 7.5 mm for 2-core 14 AWG. The post clip follows it.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/grow_shelf_pla_fit_check.3mf` (PLA) | 1 Fit check - clips, junction, post clip, risers | 1 h 37 m | 62 g |
| `out/grow_shelf_petg_set.3mf` (PETG) | 1 Clips for 3 levels 1 of 2 | 4 h 7 m | 77 g |
| | 2 Clips for 3 levels 2 of 2 | 1 h 52 m | 34 g |
| | 3 Tray risers - print as often as needed | 9 h 20 m | 209 g |
| | 4 Controller box | 9 h 10 m | 203 g |
| | 5 Box lid | 3 h 39 m | 83 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-07. The PETG file uses the shared P2S PETG settings
(`../common/bambu_p2s_petg.config`). The risers' plate holds nine; print it as many times as the trays need. It's
indoors, so PETG is plenty: no ASA.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/grow.yaml` is the day: when the lights come on, the day length and the sunrise fade, as entities you can
  change in Home Assistant, and a "Follow the day" switch.
- `packages/grow_level.yaml` is one level: a dimmable light on a pin with its power cap, and its PPFD, light hours
  and DLI today. It's included once per level with `vars`.
- `grow-shelf.yaml` is this controller: Thread only, three levels on D3, D8 and D9.

Copy the planner's ESPHome lines into it, then build and flash it with `esphome run grow-shelf.yaml` or from the
ESPHome dashboard. It needs ESPHome 2026.11 or newer (base.yaml's OTA `encryption`).

## Files

| File | What it is |
| --- | --- |
| `grow_shelf.py` | The model, fit checks, light sums, viewer, planner, BOM, print files and previews. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `grow_shelf.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `shelf_planner_template.html` | The two pages' HTML, filled in by `grow_shelf.py`. The planner re-does the light sums in JavaScript: keep it in step with `ppfd_grid()` and `bar_ys()`; `tools/check_parity.py` checks it. |
| `bom.csv` | What to buy, per bar, level, supply, controller and driver. `out/bom.md` adds the printed parts' weights. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The shelf.** Wire shelving varies. Measure the mesh wire's diameter and spacing, and check the wires run along the
  shelf, before printing the set. The fit check is for that.
- **The strip.** The light figures rest on the strip's efficacy. Measure the PPFD at the plants with a PAR meter, or a
  light meter app as a rough guide, and correct the firmware's `ppfd`.
- **Reflective sides.** White panels or Mylar round a level raise the light at the tray ends by about a fifth. A
  printed clip for them would help.
- **A driver on the board.** The MOSFETs are on stripboard for now. A small add-on board for J4 would tidy the box.
