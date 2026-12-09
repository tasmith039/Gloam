# Tree downlight

Moonlighting: Spotlight V2, hung high in a tree and pointed down through the branches, so the lawn under it gets a soft
pool of light with the leaves' shadows in it, as moonlight would. A printed bracket holds the head out from the trunk on
two webbing straps, so nothing goes into the bark and the straps let out as the tree grows. V1's fork, upside down at
the arm's end, takes V2's toothed tab and sets the aim a tooth (15°) at a time. A snoot on V2's bezel hides the glass
from people under the tree. The board keeps a dusk schedule of its own, and a Breeze effect stirs the pool as light
through moving leaves does.

The head is V2 as it is, in its rings build (61 WS2812B on five rings), with frosted glass. Only the bracket and the
snoot are new.

**Status:** concept, designed 2026-12-08. Nothing is printed or bought yet. The PLA fit check and the ASA set are sliced
and ready. The firmware hasn't been compiled. The light's sums are worked out, not measured, and V2 hasn't been
rain-tested either way up.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Tree downlight: 3D model](out/tree_downlight_viewer.html) | A tree in a garden with the light high in it. Night on, the light casts the leaves' shadows on the lawn; the Breeze effect stirs them as the firmware does. Tilt it a tooth at a time, take the snoot off, hide the tree, explode the bracket. | `out/tree_downlight_viewer.html` |
| [Tree downlight: moon planner](out/moon_planner.html) | Put in the height, the aim, the brightness and the tree. It draws the lux on the lawn from above and from the side, says where the snoot hides the glass and what the straps carry, and gives the ESPHome lines. | `out/moon_planner.html` |
| [Tree downlight: build guide](out/downlight_build_guide.html) | Nine steps from planning to the first evening, with the strap drawn out, the BOM, and a tick box per step. | `out/downlight_build_guide.html` |

## The light

The model hangs on a 300 mm trunk, the pivot 4.5 m up and the arm 200 mm, aimed 15° out from straight down.

At 60 % of the rings' 6 W cap, mixing white from RGB at about 25 lm/W through frosted glass:

| | At the defaults |
| --- | --- |
| Light | about 76 lm, from 4.42 m up |
| On the lawn | 1.0 lux under the light and 1.2 at best: a few times a full moon (about 0.25 lux) |
| The pool | 15 m² over 0.5 lux |
| The glass | hidden by the 45 mm snoot from 8.9 m out, and 2.6 m toward the trunk |
| The straps | the head is about 480 g, 1.3 N·m on the saddle; each strap needs 28 N to hold it three times over, and a firm pull on a cam buckle is about five times that |

The sums are in `moon_plan()`: a Lambertian disc the size of the bezel's aperture, cut down by the snoot (the overlap
of the glass and the snoot's mouth, seen at an angle), over a 16 m lawn in 0.25 m steps. They don't count the leaves:
the real pool is broken up by their shadows, which is the point.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Bracket | One piece: a saddle, concave to the trunk, with two strap tunnels; an arm 200 mm out with a gusset under it and two tunnels for cable ties; V1's fork, upside down at the end. | ASA, arm-top down, five walls, 40 % |
| Snoot | A tube round V2's bezel, 45 mm long, on a flange that takes the bezel's six screws. Black inside and out. | ASA, flange down |
| Tilt knob | V1's knob, with the M6 nut in it. | ASA |

**The head.** Spotlight V2 in its rings build, with frosted glass and M3 × 20 bezel screws for the snoot. Build it from
[`hardware/spotlight-v2`](../spotlight-v2/README.md).

**The mount.** Two 25 mm polyester straps with cam buckles round the trunk, through the saddle, on a 3 mm EPDM pad.
Friction carries the weight; the top strap holds the moment. The trunk's girth grows about π × its growth a year, so
let them out each spring.

**The cable.** From V2's gland (at the top, with the head pointing down) in a drip loop, along the arm on two ties, down
the trunk on soft tree ties, to a tee pod on the run.

## Parametric

```bash
../../.venv/bin/python tree_downlight.py                          # a 300 mm trunk, 4.5 m up
../../.venv/bin/python tree_downlight.py --trunk 450 --height 6000
../../.venv/bin/python tree_downlight.py --tilt -90 --snoot 60    # straight down, a longer snoot
../../.venv/bin/python tree_downlight.py --quick                  # the fit checks and sums only
```

`--tilt` takes V1's teeth: -105 (15° toward the trunk), -90 (straight down) or -75 (15° out). Further out, the head
hits the arm; the model checks every tooth and says which are clear. `--arm` sets the arm from 120 to 230 mm.

Other numbers to set:
- `LM_PER_W` is the rings' white. WS2812B mix it from RGB; an RGBW ring's white chip gives about twice as much.
- `MU` and `HAND_N` are the pad's grip on bark and a firm pull on the buckle. The planner takes yours.
- `GROWTH` is the trunk's growth a year, mm on its diameter.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/tree_downlight_pla_fit_check.3mf` (PLA) | 1 Fit check - fork end, saddle slice, knob | 1 h 23 m | 48 g |
| `out/tree_downlight_asa_set.3mf` (ASA) | 1 Tree downlight - bracket, snoot, knob | 7 h 50 m | 299 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08. The ASA file uses `bambu_p2s_asa.config`; the bracket
is printed with five walls and 40 % infill, as it carries the head. The fit check is the fork with V2's tab and a strap
through a slice of the saddle.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/moonlight.yaml` is the light's behaviour: the rings, power-capped at 6 W; an evening schedule as the well
  light's (on a little after sunset in a cool white, off at a set time, on the board's own clock); and the Breeze
  effect.
- `packages/moonlight.h` is the Breeze effect's sums, the same as `breeze()` in `tree_downlight.py`;
  `tools/check_parity.py` compiles it and runs the two side by side.
- `tree-downlight.yaml` is this light: Thread only, a full Thread device that can route for the lights near it.

Put in your latitude and longitude and the planner's evening brightness, then flash it over USB the first time with
`esphome run tree-downlight.yaml`.

## Files

| File | What it is |
| --- | --- |
| `tree_downlight.py` | The model, fit checks, light and strap sums, viewer, planner, BOM, print files and previews. It imports V1's model for the fork, knob and bolt, and V2's for the head. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `tree_downlight.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `moon_planner_template.html` | The two pages' HTML, filled in by `tree_downlight.py`. The planner re-does `moon_plan()` in JavaScript and the viewer re-does `breeze()`: keep them in step; `tools/check_parity.py` checks both. |
| `bom.csv` | What to buy: the head, the mount and the cable. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The ASA print settings. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The rings' white.** WS2812B mix white from red, green and blue: about 25 lm/W, and not a lovely white. An RGBW
  ring with a cool white chip would be twice as bright on the same 6 W, and better. V2's ring holder takes either.
- **The weight in wind.** The head is about half a kilo, 300 mm out from the bark. The straps hold it many times over
  on a still day, but a tree moves: check it through the first windy season.
- **Water in V2 upside down.** Its gland and vent face up. The drip loop takes the cable's water away and the vent's
  membrane works any way up, but V2 hasn't been rain-tested either way.
- **Working at height.** Hanging it needs a ladder and two people. A higher tree is a job for a tree surgeon.
