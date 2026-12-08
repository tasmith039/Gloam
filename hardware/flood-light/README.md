# Motion flood

A twin-head light for over a door, a side gate or the drive, on the yard's 12 V run. A sealed box on the wall holds
the V2 board, built for the MR16, with a PIR and a 24 GHz radar in its lid. Two finned heads, each a 12 V MR16 LED
lamp behind 3 mm toughened glass, tilt and turn on printed arms either side of it. After dark it comes on when someone
walks up, stays on while they stand at the door (the radar sees someone standing still, which a PIR doesn't), and
drops back to a dim glow a minute after they've gone. The logic runs on the board, so it works with Home Assistant
down; Home Assistant sees the light, the motion, the presence and the distance through ESPHome over Thread.

It's a porch light that wakes up, about 500 lm, not a 2000 lm security flood: the V2 board's 0.75 A polyfuse holds the
two lamps to about 7 W between them.

**Status:** concept, designed 2026-12-08. Nothing is printed, ordered or bought yet. The PLA fit check and the ASA set
are sliced and ready. The firmware passes `esphome config` but hasn't been compiled. Nothing has been rain-tested, the
radar's reach through the lid hasn't been measured, and the heads' heat is a guess. The lux and the sensors' reach are
worked out, not measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Motion flood: 3D model](out/flood_light_viewer.html) | The light over a door, with the path up to it. Day, evening and late; press Walk up and someone comes up the path, the sensors see them and the light comes on. Tilt and splay the heads, take the lid off, explode it. Front, light, inside, head and path views. | `out/flood_light_viewer.html` |
| [Motion flood: coverage planner](out/flood_planner.html) | Put in the height, the lamps, the aim, the sensors' reach and the lead. It draws where the light lands and how bright, where the PIR and the radar see someone and where it comes on, plays a visit through the light's logic, and gives the watts, the volts, the heat, the warnings and the ESPHome lines. | `out/flood_planner.html` |
| [Motion flood: build guide](out/flood_build_guide.html) | Eleven steps from planning to the first night, with the wiring drawn out, the BOM, and a tick box per step. | `out/flood_build_guide.html` |

The controller is V2's ([its pages](../board-v2/out/board_viewer.html)).

## Over the door

The model's light is 2.4 m up, its heads 35° down and 15° out, with two 3 W, 60°, 250 lm MR16s:

| | |
| --- | --- |
| Where it comes on | 1.17 to 3.75 m out: the PIR sees someone from 1.17 to 3.75 m, the radar from 0.81 to 4.28 m, and it wants both |
| Light | about 223 cd a head on its axis; 11 lux where each head aims (3.4 m out), 16 at the door, 10 where it first sees someone |
| Power | 7.5 W on, 2.4 W at the evening's 15 % glow, 1.5 W waiting (the board and the sensors) |
| Volts | 0.63 A; 10.97 V at the lamps over 8 m of 16 AWG from the yard's run and the board's bridge |
| Heat | the heat cap holds the lamps to 90 % on a 30 °C night, their backs at about 62 °C (12 K a watt in a head is a guess) |

A sensor's zone is where someone 1 m tall comes into its cone (the PIR's is about 100° across, the radar's 120°) to
where they go out of its reach; the heads' light falls off from each axis as `0.5 ** ((angle / half beam) ** 2)`.

**How it decides.** After dark, the PIR brings it on, with the radar seeing someone within reach too (Need both): a
cat sets off the PIR alone, a car or a tree in the wind the radar alone. While it's on, either keeps it on. A minute
after the last sighting it drops back to the evening's glow, or goes off after "Lights off at". Daylight turns it off.
`flood_step()` in `flood_light.py` has the logic, and the viewer, the planner and the firmware do the same.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Box | 92 × 116 mm inside, 50 mm deep, screwed to the wall through its back. A rim with a groove for a 2 mm silicone cord and six M3 inserts; four standoffs for the board; a side boss either side with an M4 insert for an arm; three 1/4 in glands in the bottom wall. | ASA, back down, four walls |
| Lid | Seals on the cord. The PIR's lens goes through a hole at the bottom left; the radar sits in a pocket at the bottom right, behind a 1.2 mm window. | ASA, face down |
| Arm (2) | A post on the box's boss (the tilt, one M4) and a bar over the head (the splay, one M4 into the head's pad). The left is the right mirrored. | ASA, bar down |
| Head (2) | A finned can round the lamp, 63 mm across and 74 mm over the fins. A pad on top for the arm, a gland in the back for the lead, a seat and flange at the front with three M3 inserts. | ASA, back down, three walls |
| Cradle (2) | As the well light's: a band round the MR16, a lip its rim stops on, a clip behind it. | ASA, lip down |
| Bezel (2) | Clamps the glass through a 1 mm EPDM ring with three M3 × 10; its skirt stops on the flange, so the gasket is squeezed by a quarter. | ASA, face down |

**Inside the box.** The V2 board, built for the MR16 (Q1, R3 and R5 fitted, JP1 on 1-2), on its standoffs: the supply
into J1, both lamps across J2's LED+ and SW− through two WAGOs (so D2 dims them together), the NTC on the right lamp's
back into J3 on D1. On J4: the PIR on 3V3 with its output to D10, and the LD2410C on 5V with its UART on D8 and D9.

## Parametric

```bash
../../.venv/bin/python flood_light.py                          # 2.4 m up, 35° down, 15° out
../../.venv/bin/python flood_light.py --height 3000 --tilt 45  # higher, aimed steeper
../../.venv/bin/python flood_light.py --splay 0                # both heads straight out
../../.venv/bin/python flood_light.py --quick                  # the fit checks only
```

The tilt runs 0 to 60° and the splay −15 to 30°. The model checks the heads, their glands and bezels against the
box, the lid and the arms over that range, and against the wall. A lid that runs into the box or the parts inside, an
insert out of the rim, a gland that doesn't fit, a head's parts that don't, lamps short of volts or over the polyfuse,
sensors that never see anyone, and under 5 lux where they first do each get a `CHECK:` line.

Other numbers to set once the parts are in hand:
- `LAMP_W`, `LAMP_LM` and `BEAM` are the lamps; the planner has a few others.
- `PIR_M`, `RANGE_M` and `PERSON` are the PIR's reach, the radar's reach that counts and how tall someone is.
- `HOLD_S`, `NEED_BOTH` and `GLOW` are the logic; the firmware has the same, and they can be changed in Home
  Assistant.
- `RTH` is a head's warming, 12 K a watt: a guess until it's measured on the bench.
- `GLASS_R` and `GLASS_T` are the glass, 63 × 3 mm. The seat, the bezel and the head follow them.
- The PIR's lens and housing (`PIR_LENS_R`, `PIR_BODY_R`, `PIR_HOLE_R`) are drawn for the common AM312: measure yours.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/flood_light_pla_fit_check.3mf` (PLA) | 1 Fit check - head front, cradle, bezel and arm | 1 h 31 m | 45 g |
| | 2 Fit check - lid | 1 h 2 m | 45 g |
| `out/flood_light_asa_set.3mf` (ASA) | 1 Motion flood - box | 3 h 6 m | 110 g |
| | 2 Motion flood - lid and arms | 2 h 13 m | 53 g |
| | 3 Motion flood - heads | 4 h 11 m | 121 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08. The ASA file uses `bambu_p2s_asa.config`, the eave
lights' settings, with four walls and six top and bottom layers for the box, and three walls for the heads (set on
the objects in the file).

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/flood.yaml` is the light's behaviour: the lamps on D2 as one dimmable light, the PIR on D10, the LD2410C
  on a UART on D8 and D9, the logic every 200 ms, the evening glow (from dusk, worked out from the clock and your
  latitude and longitude, to a set time), and the well light's heat cap from the NTC on D1. The logic is in
  `packages/flood.h`, the heat cap in `packages/well.h`.
- `flood-light.yaml` is this light: Thread only, on the XIAO's built-in antenna.

In Home Assistant it shows the light; Motion, Presence, Distance and Someone there; Follow motion, Need both, Stays on
for, Reach, Evening glow and Lights off at; the lamp's temperature and the heat limit. A change to the light by hand
holds until the next time someone comes or goes; with Follow motion off, the light is left to Home Assistant.

Copy the planner's ESPHome lines and your latitude and longitude into it, then flash it over USB before the lid goes
on, with `esphome run flood-light.yaml`. It needs ESPHome 2026.11 or newer.

`flood_light.py`'s `flood_step()`, the viewer's and the planner's `floodStep()` and `flood::step()` in `flood.h` do
the same logic, and the planner re-does `cover_plan()`; `tools/check_parity.py` runs them side by side.

## Files

| File | What it is |
| --- | --- |
| `flood_light.py` | The model, fit checks, the coverage, power and heat sums, the logic, viewer, planner, BOM, print files and previews. It imports V1's model for the shared shapes, the MR16 and the 3MF writer, V2's for the board, and the well light's for the supply's numbers and the heat cap. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `flood_light.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `flood_planner_template.html` | The two pages' HTML, filled in by `flood_light.py`. Both re-do `flood_step()` as `floodStep()`, and the planner re-does `cover_plan()`, `zone()`, `lux_at()` and `head_steady()` in JavaScript: keep them in step. |
| `bom.csv` | What to buy: the box, the board, the sensors, the heads and the power. `out/bom.md` adds the printed parts' weights. |
| `bambu_p2s_asa.config` | The P2S ASA settings, a copy of the eave lights'. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **Rain.** Nothing here has been rain-tested. The box's cord, the PIR's hole in the lid and the heads' gaskets need a
  hose test before it goes up; the guide has one.
- **The radar through the lid.** 1.2 mm of ASA should pass 24 GHz with little loss, but its reach through the lid
  hasn't been measured. Rain and trees in the wind can show on a radar; wanting the PIR too is why.
- **Heat.** 12 K a watt on a lamp's back in a finned head is a guess. The NTC and the heat cap cover a wrong guess, but
  only one head has an NTC: the other is taken to run the same.
- **Brighter.** Two 3 W lamps is what the polyfuse allows. A brighter flood wants Q1 switching its own fused feed, not
  the board's, and a check of Q1's heat.
- **The lamps.** Some MR16s won't dim on PWM, or flicker. Try them on the bench first.
- **Glass.** 63 mm × 3 mm toughened discs are sold as downlight cover glasses; the size varies. Measure before printing
  the heads.
