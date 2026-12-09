# Wall wash

A wide, shallow light high on a house wall, hung out from it on a bracket and tipped back, so it washes the wall below
with a fan of light that shows the brick or render's texture. The head is Spotlight V2's front end on a new, shallow
body: V2's seat plate, frosted glass, O-ring, gasket, bezel and screws, its aluminium cup and its five WS2812B rings, as
V2 has them, on a body 62 mm deep to the bezel's face where V2's is 126. It's shallow because the control board isn't in
it: the board is in the eave lights' controller box lower on the wall, with JP1 at 5 V (its rings build), and a short
3-core cable takes the rings' 5 V, ground and data up to the head.

The bracket is the tree downlight's, with a wall plate where the saddle was: an arm 200 mm out with a gusset under it,
on four screws, and V1's fork upside down at its end. The head hangs from the fork on V2's toothed tab and tips toward
the wall a tooth (15°) at a time.

**Status:** concept, designed 2026-12-09. Nothing is printed or bought yet. The PLA fit check and the ASA set are sliced
and ready. The firmware passes `esphome config` on ESPHome 2026.8.2 (with the 2026.11-only
settings taken out of a scratch copy) but hasn't been compiled or run. The light's sums are
worked out, not measured, and nothing has been rain-tested.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Wall wash: 3D model](out/wall_wash_viewer.html) | A brick house wall with the light high on it and the box below. Night on, the wall lights up in the colour you pick; tip the head a tooth at a time, cut it in half, explode it, hide the wall. | `out/wall_wash_viewer.html` |
| [Wall wash: wash planner](out/wash_planner.html) | Put in the height, the arm, the tilt and the brightness. It draws the lux on the wall face on and the beam from the side, says how much of the light reaches the wall, what the cable loses and what the screws carry, and gives the ESPHome lines. | `out/wash_planner.html` |
| [Wall wash: build guide](out/wall_wash_build_guide.html) | Ten steps from planning to the first evening, with the wiring drawn out, the BOM, and a tick box per step. | `out/wall_wash_build_guide.html` |

## The light

The model has the pivot 2.4 m up, the arm 200 mm, tipped 15° toward the wall. At 80 % of the rings' 6 W cap, mixing
white from RGB at about 25 lm/W through frosted glass:

| | At the defaults |
| --- | --- |
| Light | about 102 lm, from 2.34 m up and 252 mm off the wall |
| On the wall | 237 lux at best, just under the light; over 5 lux from 1.2 to 2.4 m up, 1.5 m wide |
| Down the wall | about 100 lux at 2 m up, 12 at 1.5 m, 3 at 1 m and 1.3 at 0.5 m |
| Where it goes | 57 % of the light on the wall, 35 % on the ground in front |
| The cable | about 2.3 m of 20 AWG from the box; 0.15 V lost at 1 A, so the rings get 4.85 V |
| The bracket | the head about 324 g; with a 100 N pull on it, each top screw carries 114 N, a quarter of a plugged screw's hold in brick |

From 250 mm out the light grazes: it's brightest right under the bracket and fans out and fades down the wall, and every
brick's edge throws a shadow. It isn't an even sheet of light; the planner shows how height, arm and tilt change that.

The sums are in `wash_plan()`: a Lambertian source the size of the bezel's aperture on the head's axis, over a 6 m wide
wall and 4 m of ground in front, in 0.1 m steps. They don't count light bounced off the wall or the ground.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Body | The shallow hex shell: V2's flange, gasket groove and six inserts at the front; four posts inside for the cup, with an insert in each; the gland and vent in the back; V2's ribs and tilt tab. 126 g solid. | ASA, back face down |
| Seat plate, bezel, collar | V2's own: the glass's seat and O-ring groove, the clamp over it, and the white sleeve that walls in the light. | ASA, back face down (the collar white) |
| Bracket | One piece: the wall plate with four countersunk holes, the arm, a gusset under it, two tie tunnels, and V1's fork upside down at the end. | ASA, arm-top down, five walls, 40 % |
| Tilt knob | V1's knob, with the M6 nut in it. | ASA |

**The head.** V2's glass, seals, screws and inserts, and its cup, bent from 1 mm aluminium on V2's form from its rings
template (V2's print file, plates 6 and 7). The cup screws to the body's four posts through the holes V2's rods go
through. The rings stick to the cup with thermal tape, as in V2.

**The box.** The eave lights' controller box, with the V2 board in it and JP1 at 2-3, so J2 gives the rings 5 V. The
12 V run comes in on J1. Build it from [`hardware/eave-lights`](../eave-lights/README.md) and the board from
[`hardware/board-v2`](../board-v2/README.md).

## Parametric

```bash
../../.venv/bin/python wall_wash.py                            # the pivot 2.4 m up, the arm 200 mm
../../.venv/bin/python wall_wash.py --height 3000 --arm 160
../../.venv/bin/python wall_wash.py --tilt -120                # 30° toward the wall
../../.venv/bin/python wall_wash.py --quick                    # the fit checks and sums only
```

`--tilt` takes V1's teeth: -90 (straight down), -105, -120 or -135 (15°, 30° or 45° toward the wall). Past that, the
head hits the fork; the model checks every tooth against the bracket and the wall and says which are clear. `--arm`
sets the arm from 120 to 230 mm.

Other numbers to set:
- `LM_PER_W` is the rings' white. WS2812B mix it from RGB; an RGBW ring's white chip gives about twice as much.
- `PULL_N` is a plugged screw's hold. 400 N is a fair figure in brick or block; in render over foam it's far less.
- `BOX_X` and `BOX_DZ` put the box on the wall, and set the cable's length.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/wall_wash_pla_fit_check.3mf` (PLA) | 1 Fit check - fork end, body back, knob | 2 h 21 m | 68 g |
| `out/wall_wash_asa_set.3mf` (ASA) | 1 Wall wash - body, seat plate, bezel, collar, knob | 3 h 46 m | 101 g |
| | 2 Wall wash - bracket | 5 h 20 m | 196 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-09. The ASA file uses `bambu_p2s_asa.config`; the bracket
is printed with five walls and 40 % infill, as it carries the head. The fit check is the fork end, the body's back end
up to the cup (the tab, the gland's and vent's holes, the posts and their inserts) and the knob. The eave lights' box is
printed from its own files.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/wash.yaml` is the light's behaviour: the rings, power-capped at 6 W; an evening schedule as the tree
  downlight's (on a little after sunset in a warm white, off at a set time, on the board's own clock); and Colour drift,
  Candle and Pulse effects.
- `wall-wash.yaml` is this light: Thread only, the board in the eave lights' box.

Put in your latitude and longitude and the planner's evening brightness, then flash it over USB the first time with
`esphome run wall-wash.yaml`.

## Files

| File | What it is |
| --- | --- |
| `wall_wash.py` | The model, fit checks, light, cable and bracket sums, viewer, planner, BOM, print files and previews. It imports V1's model for the fork, knob, bolt and gland, V2's for the head's front, cup and rings, and the eave lights' for the box. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `wall_wash.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `wash_planner_template.html` | The two pages' HTML, filled in by `wall_wash.py`. The planner re-does `wash_plan()` in JavaScript: keep them in step; `tools/check_parity.py` checks. |
| `bom.csv` | What to buy: the head, the bracket, the box and the cable. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The ASA print settings. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The hot patch by the bracket.** From 250 mm out, the wall just under the light gets many times what it gets a metre
  down. A visor on the bezel's wall side would shade it and even the fan out; it isn't drawn yet.
- **The rings' white.** WS2812B mix white from red, green and blue: about 25 lm/W, and not a lovely white. RGBW rings
  would give a better white and about twice the light on the same 6 W.
- **Heat in a shallow head.** The cup carries the rings' heat to the walls as in V2, but there's less wall and no
  divider's worth of air here. Cap it at 6 W, and measure the cup's temperature on the bench before trusting that.
- **Water.** The gland and vent face up as it hangs, as the tree downlight's do. The drip loop keeps the cable's water
  away and the vent works any way up, but nothing here has been rain-tested.
- **The box for one light.** The eave lights' box is big for one head. A smaller box for one board would suit, and so
  would a box that already runs other lights on the same wall.
