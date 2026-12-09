# Post cap light

A lit cap for the top of a fence post or deck post: a lantern of white ASA under a hipped roof, on a base that slides
over the post and shines down its four sides. Each cap is five of the eave lights' 12 V WS2811 bullets (one up into
the lantern, four down round the post), and the caps chain post to post on plugged links along the top rail, all run
from one eave lights' box at the end of the fence. A Procession effect walks a glow along the fence a post at a time.

It's sized for a 4×4 post (3.5 in (89 mm) across) and takes a 6×6 (5.5 in (140 mm)) with one number.

**Status:** concept, designed 2026-12-09. Nothing is printed or bought yet. The PLA fit check and the ASA set are sliced
and ready. The firmware passes `esphome config` on ESPHome 2026.8.2 (with the 2026.11-only
settings taken out of a scratch copy) but hasn't been compiled or run. The light's sums are
worked out, not measured, and nothing has been rain-tested.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Post cap: 3D model](out/post_cap_viewer.html) | A fence of four posts beside a path, each capped, with the eave box behind. Night on, the lanterns glow and the downlights wash the posts; the Procession runs as the firmware's does. Cut a cap away, explode it, hide the fence. | `out/post_cap_viewer.html` |
| [Post cap: fence planner](out/fence_planner.html) | Put in the posts, their spacing and height, the link cable and the cap. It gives the voltage at every cap, the light at the posts' feet, what to buy, and the ESPHome lines. | `out/fence_planner.html` |
| [Post cap: build guide](out/post_cap_build_guide.html) | Ten steps from planning to the first evening, with the chain drawn out, the BOM, and a tick box per step. | `out/post_cap_build_guide.html` |

## The light

The model sits on a 4×4 post 1.1 m tall, posts 1.8 m apart. With each bullet giving about 6 lm at full white:

| | At the defaults |
| --- | --- |
| On the ground | 1.57 lux at the post's foot, and 0.5 lux out to 0.69 m: a pool round each post, not a lit path |
| The domes | the base's shroud starts to hide a downlight's dome 17° under the level and hides it by 48°, so from the path you see the post lit, not the bullets |
| The lantern | about 3 lm through 1.2 mm of white ASA, 38 cd/m² on its sides: a glow, not a lamp |
| The chain | 8 posts, 40 bullets, 24.0 W at full white; 11.13 V at the far cap on 18 AWG links, 7.3 % down |

The sums are in `fence_plan()`. The ground's light is each downlight's lumens spread over a downward half-space, cut
by the shroud as the eye's angle is, from four points round the post. The chain's voltages are a ladder of the links'
resistance with each cap's current taken off at its post, fed from the box (and from the far end too, if the planner
asks for a second feed).

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Base | A plate on the post's end grain, a skirt 45 mm down round it and a shroud 26 mm out from it. Four bullets clip into the plate dome down, one over each face of the post. Two #8 screws hold it to the post; a slot in the back skirt takes the cables; weep holes let water out. | ASA, plate down |
| Riser | A box of 2.4 mm walls on the base, with a deck on top: the up bullet in its middle, a groove for the lantern round it, and solid corners for the rods. The wiring lives in it. | ASA, deck down |
| Lantern | A square box of 1.2 mm white (or natural) ASA, open at the bottom, standing in the deck's groove. | ASA, top down, solid |
| Roof | A 30° hipped roof with a 6 mm eave and a drip groove, hollow underneath at 45° so it prints without support. | ASA, eave down, 15 % infill |

Four M3 rods run from inserts in the base's corners up through the riser and the roof, with acorn nuts on top: they
clamp the stack together and hold the lantern in its groove. Take the nuts off to lift the roof and lantern; the riser
lifts off for the wiring.

**The chain.** Each cap's five bullets are a string of their own (cut from a string of 50 with 4 in (100 mm) leads),
with a waterproof pigtail soldered on each end. The caps plug together on 18 AWG links clipped along the top rail. The
data starts at the eave lights' box, on the back of the fence near the first post: its V2 board, in its bullets build,
drives the chain as it drives the eaves.

## Parametric

```bash
../../.venv/bin/python post_cap.py                            # a 4x4, 1.1 m tall, posts 1.8 m apart
../../.venv/bin/python post_cap.py --post 140                 # a 6x6
../../.venv/bin/python post_cap.py --post 92 --height 900     # a post that's 92 mm across, and lower
../../.venv/bin/python post_cap.py --posts 12 --spacing 2400  # the chain's sums for a longer fence
../../.venv/bin/python post_cap.py --quick                    # the fit checks and sums only
```

Measure your post: a "4×4" is 89 mm planed, but rough-sawn or pressure-treated ones can be 92 to 95. The base leaves
1 mm all round. Everything else (the shroud, the lantern, the roof, the rods) follows `--post`.

Other numbers to set:
- `BULLET_LM` is a bullet's light at full white. Pixel bullets mix it from RGB and the sellers rarely say; 6 lm is a
  guess. Measure one if you can.
- `LANTERN_TX` is how much light 1.2 mm of the lantern's ASA lets through. White and natural differ; print a test
  square.
- `CAP` is the firmware's power cap as a share of full white.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/post_cap_pla_fit_check.3mf` (PLA) | 1 Fit check - base side, deck corner, lantern corner | 1 h 5 m | 35 g |
| `out/post_cap_asa_set.3mf` (ASA) | 1 Post cap - base | 2 h 38 m | 92 g |
| | 2 Post cap - riser | 2 h 40 m | 88 g |
| | 3 Post cap - roof | 2 h 51 m | 101 g |
| | 4 Post cap - lantern (white or natural ASA) | 1 h 25 m | 41 g |

A cap is 9 h 34 m and 322 g of ASA. Times and weights are from Bambu Studio's CLI slice, 2026-12-09. The ASA file uses
`bambu_p2s_asa.config`; the roof is printed with 15 % infill and the lantern solid, with three walls, so it glows
evenly. Load white or natural ASA for plate 4. The fit check is the base's back side (a downlight's hole, an insert, the
cable slot and the skirt over the post's corner), a corner of the deck and a corner of the lantern to stand in it.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/postcap.yaml` is the light's behaviour: the chain of WS2811 bullets, power-capped; the Procession effect;
  Lanterns and Downlights, which light only that part of every cap; and the eave lights' twinkle, candle and wipes.
- `packages/postcap.h` is the Procession's sums, the same as `procession()` in `post_cap.py`; `tools/check_parity.py`
  compiles it and runs the two side by side, with the viewer's copy.
- `post-caps.yaml` is the fence: Thread only, set up for the planner's default of eight posts.

Put in the planner's lines for your fence, then flash it over USB the first time with `esphome run post-caps.yaml`.

## Files

| File | What it is |
| --- | --- |
| `post_cap.py` | The model, fit checks, light and chain sums, viewer, planner, BOM, print files and previews. It imports V1's model for its shapes and the eave lights' for the bullet's hole and the box. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `post_cap.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `fence_planner_template.html` | The two pages' HTML, filled in by `post_cap.py`. The planner re-does `fence_plan()` in JavaScript and the viewer re-does `procession()`: keep them in step; `tools/check_parity.py` checks both. |
| `bom.csv` | What to buy, per cap and per fence. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The ASA print settings. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The bullets' light.** 6 lm a bullet is a guess, and the ground's 1.6 lux rests on it. Measure one at full white.
- **The lantern's ASA.** White and natural ASA let through very different amounts. A brighter lantern wants thinner
  walls, but 1.2 mm is about as thin as stays square.
- **Water.** The roof sheds rain over the lantern and the base drains through its weep holes, but the gap between the
  lantern and the roof and the bullets' clips are open. Nothing here has been rain-tested.
- **Long fences.** On 18 AWG links at 1.8 m, nine caps stay within 10 %; at ten the far ones dim, and the planner
  says to feed the far end too (14 caps then stay within 8 %). Whether a 10 % drop shows on these bullets is a guess.
