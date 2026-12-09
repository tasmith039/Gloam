# Desk lamp

A tunable-white task lamp for a desk or a bench. Its bar head holds two rows of 24 V CCT COB strip, a warm white and a
cool white on each, CRI 90+, on a 40 × 4 mm aluminium bar behind an opal diffuser. The head reaches over the desk on
two 10 mm aluminium tubes. Printed joints at the shoulder, the elbow and the head hold the tubes. Each joint is a
tongue between two cheeks with a fibre washer each side, clamped by a knob on an M5 bolt, so the arm stays where it's
put without springs.

The base is a weighted puck: about 1.6 kg of steel shot set in epoxy in a ring round the middle. In the middle are a
XIAO ESP32-C6 on a small stripboard with two logic-level MOSFETs, a buck module for 5 V, a DC jack at the back and a
rotary knob on top. Turn the knob to dim, push it for on and off, push and turn to change the colour. Home Assistant
sees one tunable-white light through ESPHome over Thread, and the knob works without it. A 24 V plug-in supply runs it.

**Status:** concept, designed 2026-12-08. Nothing is printed or bought yet. The PLA fit check and the PETG set are
sliced and ready. The firmware passes `esphome config` but hasn't been compiled. The lux, the joints' friction and the
heat are worked out, not measured.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Desk lamp: 3D model](out/desk_lamp_viewer.html) | The lamp on a desk over an open notebook. Move the lower arm, the upper arm and the head, set the brightness and the colour, open the base. Desk, side, head, base and from-above views, explode. | `out/desk_lamp_viewer.html` |
| [Desk lamp: desk planner](out/desk_planner.html) | Put in the arms, where you want the head and the strip. It draws the lamp from the side with its weight, maps the lux over the desk, and gives what each joint carries against what it holds, the tipping, the heat, the supply, the warnings and the ESPHome lines. | `out/desk_planner.html` |
| [Desk lamp: build guide](out/desk_build_guide.html) | Ten steps from planning to the first evening at the desk, with the base's wiring drawn out, the BOM, and a tick box per step. | `out/desk_build_guide.html` |

## The lamp

The model has two 330 mm arms, joint to joint. The head's joint is 420 mm forward of the base's centre and 420 mm over
the desk, so the lower arm stands at 67° and the upper at 9°. The light is tilted 10° toward you.

With 12 W/m CCT COB (100 lm/W), each row is 225 mm: 5.4 W and about 540 lm at full, whatever the colour. At full:

| | |
| --- | --- |
| Under the head | 1053 lux |
| Over an A3 sheet under the head | 504 lux at the least |
| The shoulder, the elbow, the head joint | 1.17, 0.81 and 0.07 N·m on them |
| What each joint holds | 3.12 N·m: 2.7× the worst |
| The whole lamp | 2241 g, its weight 49 mm forward of the base's centre: 57 % of the way to the edge |
| The bar | about 22 °C over the room |

With the electronics it's 6.0 W: a Mean Well GST18A24 at 33 %.

The lux is worked out with the strip as a line of Lambertian pieces, cut off by the head's lips past 70°, summed at
each point. A joint's hold is the friction of its two fibre washers' faces (μ 0.3, 3 to 10 mm radius) under an M5
bolt's clamp, with 0.8 N·m on the knob: firm by hand. The heat is the bar's open top and its underside in still air at
10 W/m²K. Past 30 °C over the room the firmware would cap the strip; at the defaults it doesn't need to.

## The parts

| Part | What it does | Printed in |
| --- | --- | --- |
| Base | A puck 170 mm across, 38 mm tall. A ring round the middle for the shot; a bay inside it for the electronics, with a tunnel through the ring for the jack; holes for the encoder and the head's lead. | PETG, upside down |
| Floor | Closes the base; four M3 screws into heat-set inserts; felt pads under it. | PETG, flat |
| Yoke | The shoulder's two cheeks on a foot, four M3 screws into the base's top. An M5 insert in the far cheek. | PETG, foot down |
| Tongue lug | Two: on the lower tube's shoulder end and the upper tube's elbow end. A socket for the tube, epoxied and pinned with an M3 screw. | PETG, on its side |
| Fork lug | Two: on the lower tube's elbow end and the upper tube's head end. Two cheeks, an M5 insert in the far one. | PETG, on its side |
| Head | A tray 250 mm long: the diffuser on lips round its window, the bar on ledges above, its top open to the air. The head joint's tongue on a stem at the back. | PETG, window down |
| Knob | Three, each holding an M5 bolt's head. | PETG, face down |

**The joints.** A tongue 10 mm thick between two 5 mm cheeks, a 20 mm fibre washer each side, an M5 × 25 bolt from
the knob through into the insert. The washers set the friction: fibre or leather, not nylon, which slips.

**The base.** The XIAO sits in sockets on a stripboard with two IRLB8721s: the warm white on D8, the cool on D9, each
through a 100 Ω gate resistor with a 10 kΩ pull-down. An MP1584 makes 5 V from the 24 V. The encoder's A and B go to
D0 and D1 and its switch to D2, on the XIAO's own pull-ups. The strip's + goes straight to the jack's 24 V.

## Parametric

```bash
../../.venv/bin/python desk_lamp.py                                        # 330 mm arms, the head 420 mm out
../../.venv/bin/python desk_lamp.py --arm 280 --reach 360 --height 380     # a shorter lamp
../../.venv/bin/python desk_lamp.py --tilt 30                              # the light tilted further toward you
../../.venv/bin/python desk_lamp.py --quick                                # the fit checks only
```

The pose comes from the reach and the height (elbow up); the tubes follow the arms' length. A pose out of reach, the
arm hitting itself, the base or the desk, under 500 lux over A3, a joint holding less than twice its load, the weight
past 80 % of the way to the base's edge, the head's heat cap and a supply too small each get a `CHECK:` line.

Other numbers to set once the parts are in hand:
- `TUBE_R`, `TUBE_T` and `SOCK_FIT` are the tube and its fit in the sockets.
- `MU`, `KNOB_NM` and `R_FACE` are the joints' friction: the fit check's joint is the way to find yours.
- `WPM`, `LM_PER_W` and `CUT_DEG` are the strip and the head's cutoff. The planner takes yours too.
- `SHOT_DENSITY` is the shot in its epoxy, 4.6 g/cm³.

## Print files

| File | Plate | Time | Filament |
| --- | --- | ---: | ---: |
| `out/desk_lamp_pla_fit_check.3mf` (PLA) | 1 Fit check - joint | 40 m | 15 g |
| `out/desk_lamp_petg_set.3mf` (PETG) | 1 Desk lamp - base | 5 h 32 m | 127 g |
| | 2 Desk lamp - floor and joints | 4 h 27 m | 92 g |
| | 3 Desk lamp - head | 2 h 7 m | 39 g |

Times and weights are from Bambu Studio's CLI slice, 2026-12-08. The PETG file uses the shared P2S PETG settings
(`../common/bambu_p2s_petg.config`). No supports, except under the head's tongue, where its boss overhangs the stem:
paint them on in Bambu Studio. The head is 250 mm so it fits the P2S's bed.

## Firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:
- `packages/desk.yaml` is the lamp's behaviour: a `cwww` light with constant brightness on D8 and D9 at 20 kHz, and
  the rotary encoder on D0, D1 and D2 (turn, push, push and turn).
- `desk-lamp.yaml` is this lamp: Thread only.

Copy the planner's ESPHome lines into it, then flash it over USB the first time with `esphome run desk-lamp.yaml`. It
needs ESPHome 2026.11 or newer (base.yaml's OTA `encryption`).

## Files

| File | What it is |
| --- | --- |
| `desk_lamp.py` | The model, the pose, fit checks, the light, joint, tipping and heat sums, viewer, planner, BOM, print files and previews. |
| `build_guide.py` | Lays out the build guide from the model's numbers and pictures; `desk_lamp.py` calls it. It borrows the eave lights' guide for its styles and helpers. |
| `viewer_template.html`, `desk_planner_template.html` | The two pages' HTML, filled in by `desk_lamp.py`. The planner re-does the sums in JavaScript: keep it in step with `desk_plan()`, `ik()`, `lux_at()`, `joint_hold()` and `mix()`; `tools/check_parity.py` checks it. |
| `bom.csv` | What to buy: the head, the arm, the base and control, and power. `out/bom.md` adds the printed parts' weights. |
| `out/` | Everything generated: the three pages, the previews, the 3MFs and `bom.md`. |

## Still to decide

- **The friction.** Worked out, not measured. If the fit check's joint won't hold the head's weight on a tube, try
  leather washers, or a third washer face with a split tongue.
- **A swivel.** The base turns on its felt. A turntable under the yoke would let the arm swing without moving the base.
- **The head's length.** 250 mm fits the P2S's bed. A longer head would print in two halves joined under the bar.
- **A clamp.** A desk clamp in place of the base, for a bench, would take the yoke's four screws.
