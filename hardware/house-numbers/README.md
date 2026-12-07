# Lit house numbers

House numbers that read from the street at night, run by Home Assistant through ESPHome. The digits are monoline (one
even stroke with round ends), drawn from centre lines, so 12 V WS2811 bullets sit along each digit's centre line and
the stroke stays the same width all the way round. A box at one end holds the Spotlight V2 control board.

**Status:** concept, designed 2026-12-07. Nothing is printed or bought yet. Every style's print file slices cleanly,
and the firmware passes `esphome config`.

## Styles

One model makes all six. The pages and the gallery draw them for the placeholder number 2468, 6 in (152 mm) tall,
with BIRCH LANE where there's a street name.

| Style | What it is | Size | Bullets + strip | Supply |
| --- | --- | ---: | ---: | --- |
| Face-lit | White digits on a dark plaque. Each digit's 1 mm face glows. | 573 × 213 mm | 31 | LPV-35-12 |
| Halo-lit | Dark-capped white digits stand 12 mm off a light plaque; the light spills out round them. | 573 × 213 mm | 31 | LPV-35-12 |
| Street, lit | Face-lit, with a rule and the street name under the number, cut through the plaque as a stencil and lit from behind by a strip. A second strip under the plaque's 12 mm lip washes the wall. | 597 × 347 mm | 31 + 43 | LPV-100-12 |
| Street, raised | Halo-lit, with the street name in raised, unlit letters pinned to the plaque. | 573 × 316 mm | 31 | LPV-35-12 |
| On a post | Face-lit digits stacked in a column, the box at the foot, on a 4×4 post by the drive. | 152 × 953 mm | 31 | LPV-35-12 |
| Loose digits | No plaque. Each digit is a dark halo channel on studs, 20 mm off the wall, its bullets facing the wall. They stand on a bar that carries the wiring, with the street name in raised letters on the wall under it. | 645 × 239 mm | 31 | LPV-35-12 |

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Sign designer](out/sign_designer.html) | Type your number and street, pick a style and size. It draws the sign and places the bullets, then gives the counts, the supply and fuse, the ESPHome lines, a print estimate, the command for your print files and a shopping list. | `out/sign_designer.html` |
| [3D model](out/viewer/index.html) | All six styles: orbit, explode, lights on with effects, day and night, cut-away. `out/house_numbers_viewer.html` is the face-lit one in a single file that opens from disk. | `out/viewer/` |
| [Build and install guide](out/house_numbers_build_guide.html) | From laying out the number to the sign on the wall, with a switcher for the style. Each style gets its own drawings: the bullets numbered in data order with every jumper's cut length, sections through a digit and the street name, the box's wiring, its parts list and its ESPHome lines. | `out/house_numbers_build_guide.html` |

The control board has its own pages: [Spotlight V2 board](../board-v2/out/board_viewer.html).

## How it goes together

- **The plaque** is cut into tiles that fit the printer's bed, keyed together from behind with bowtie keys. End caps
  close it off. The bullets clip into 12 mm holes through the tiles' 3 mm face, 44 mm off the wall; their leads run
  behind the face, and jumpers pass from tile to tile through ports in the side walls.
- **Face-lit digits** are hollow white channels with a 1 mm face, screwed to the plaque from behind over their
  bullets. **Halo digits** stand on posts 12 mm off the plaque, with a dark cap pinned to the front.
- **The street name** is either a stencil through the face with a white diffuser behind it and a strip on a white
  backer (lit), or raised letters on pins (unlit). A **backlight** strip runs round the plaque's outside walls under a
  12 mm lip.
- **The chain.** One data line: the bullets digit after digit from the box, then the street strip, then the
  backlight. The string's own 80 mm leads reach most bullets; the rest get a spliced jumper, and the guide gives each
  one's cut length.
- **The box** holds the V2 board on standoffs and two WAGO 221-413s. The supply's fused lead comes up through a gland
  in its floor, beside an M12 vent. Only DATA comes off the board's J2: the string's 12 V and GND come straight off
  the WAGOs, so the lights' current never goes through the board. A 2 mm cord and six M3 screws seal the lid.
- **The supply** is a Mean Well LPV (IP67) sized to the sign, with an inline ATM fuse at its + output. The firmware caps
  the sign at 80 % of the supply's rating.

## Parametric

```bash
../../.venv/bin/python house_numbers.py                                   # "2468", 6 in digits, face-lit
../../.venv/bin/python house_numbers.py --number 1407 --style halo        # your number, halo digits
../../.venv/bin/python house_numbers.py --street "BIRCH LANE" --backlight # lit street name and backlight
../../.venv/bin/python house_numbers.py --street "OAK ST" --street-style raised
../../.venv/bin/python house_numbers.py --layout column --mount post      # a column on a 4x4 post
../../.venv/bin/python house_numbers.py --layout loose --street "BIRCH LANE"
../../.venv/bin/python house_numbers.py --quick                           # the fit checks only
../../.venv/bin/python house_numbers.py --gallery                         # all six styles, every page and preview
```

| Option | Default | What it sets |
| --- | --- | --- |
| `--number` | 2468 | The digits. |
| `--layout` | row | `row`, `column` or `loose`. |
| `--style` | face | `face` or `halo`, for digits on a plaque. Loose digits are always halo. |
| `--mount` | wall | `wall` or `post` (a column on a 4×4). |
| `--street` | none | A street name under the number. |
| `--street-style` | stencil | `stencil` (cut through and lit) or `raised` (unlit letters). |
| `--backlight` | off | The strip under the plaque's lip. |
| `--height` | 152.4 | A digit's height in mm. Codes usually ask for at least 4 in (102 mm). |
| `--stroke` | 24 | The stroke's width in mm. Much thinner and a bullet's flange won't fit between the walls. |
| `--pitch` | 38 | About how far apart the bullets sit along the centre line, in mm. |
| `--lead` | 80 | The string's lead between bullets, in mm: longer gaps get a spliced jumper. |

A run writes the 3MF, the previews, the viewer and the guide's data to `out/`. `BUL_HOLE_D` (12.0 mm, from the
spotlight's fit tests) and `FACE_T` (1.0 mm) are the two numbers to check against the fit print.

## Print files

| File | Plates | Time | Filament |
| --- | ---: | ---: | ---: |
| `out/house_numbers_pla_fit_check.3mf` (PLA) | 5 | 13 h 41 m | 578 g |
| `out/house_numbers_2468_row-face_asa.3mf` | 7 | 23 h 43 m | 799 g |
| `out/house_numbers_2468_row-halo_asa.3mf` | 9 | 24 h 7 m | 791 g |
| `out/house_numbers_2468_row-face-street-stencil-backlight_asa.3mf` | 11 | 38 h 11 m | 1324 g |
| `out/house_numbers_2468_row-halo-street-raised_asa.3mf` | 13 | 37 h 1 m | 1185 g |
| `out/house_numbers_2468_column-face-post_asa.3mf` | 10 | 30 h 49 m | 996 g |
| `out/house_numbers_2468_loose-street-raised_asa.3mf` | 6 | 22 h 51 m | 671 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-07. Each plate's name gives its colour. The fit check's
plate 1 (two sample tiles, a face-lit and a halo stroke, keys: 4 h 2 m, 165 g) tells you most; plates 2 and 3 are the
street and loose-digit samples, 4 and 5 the box and lid. The ASA files use Bambu's ASA profile laid over the P2S
settings (`bambu_p2s_asa.config`).

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/numbers.yaml` is the chain: WS2811 on D0, bullets then any strip pixels, with the power cap and effects
  (among them a red-and-white Find-me flash).
- `house-numbers.yaml` is the sign: Thread only, with a light per digit. Its comment shows the Street and Backlight
  partitions for a sign that has them.

Copy the designer's lines into it, then build and flash it with `esphome run house-numbers.yaml` or from the ESPHome
dashboard. It needs ESPHome 2026.11 or newer.

## Files

| File | What it is |
| --- | --- |
| `house_numbers.py` | The model for every style: glyphs, layout, the chain and its jumpers, fit checks, print files, previews, the viewer and designer pages, and the BOM. |
| `build_guide.py` | Lays out the build guide from each style's numbers and pictures; `--gallery` calls it. |
| `viewer_template.html`, `designer_template.html` | The two pages' HTML, filled in by `house_numbers.py`. |
| `bom.csv` | What to buy, per bullet, digit, tile, stud or sign, tagged by the styles that need it. `out/bom.md` adds the printed parts' weights per style. |
| `bambu_p2s_asa.config` | Print settings for the ASA files. |
| `out/` | Everything generated: the pages, previews, 3MFs and `bom.md`. `out/styles/` (git-ignored) holds the gallery's per-style dumps. |

## Still to decide

- **The white.** Whether 1 mm of white ASA glows evenly over bullets 38 mm apart, or needs 1.2 mm or a different
  white. The fit check answers it.
- **The string.** Order a 50-bullet string with 3 in leads and check its bullet against the 12 mm hole and its colour
  order against a strip's.
- **Solar.** Left out for now: every style runs on wired 12 V.
