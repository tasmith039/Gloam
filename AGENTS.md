# Gloam: notes for coding agents

Gloam is a set of open, printable outdoor lights that run in Home Assistant through ESPHome over Thread. Each light is
a parametric enclosure in Python (manifold3d), an open control board (tscircuit), and shared ESPHome packages. Start
with [README.md](README.md); each project's README has its options, parts and status.

## This repository is public

Nothing tied to one person's setup goes in. That means:
- No keys, tokens, passwords, Wi-Fi names or Thread datasets. Firmware uses the generic secrets in
  `firmware/secrets.example.yaml` (`wifi_ssid`, `wifi_password`, `thread_tlv`, `<name>_api_key`). `secrets.yaml` is
  git-ignored: never commit it.
- No real device names, home paths (`/Users/...`), IP addresses, hostnames, or deploy scripts for one Home Assistant
  install. Installs are `esphome run` or the ESPHome dashboard.
- No links to private pages (claude.ai artifacts, private repos). Pages link to each other by relative path.
- No 3MFs saved by Bambu Studio itself: they carry the account's `DesignerUserId`. Only commit the 3MFs the scripts write.
- No real addresses. Signs use the placeholder number 2468 and the street BIRCH LANE.
- No "the user's ..." comments. Write comments about the design, not about who asked for it.

Before committing, scan what `git add -A --dry-run` would add, including inside 3MFs (they're zip files), for any of
the above.

## Layout and environment

```text
hardware/common/        printfile.py (Bambu Studio / 3MF writer) and the base print settings
hardware/spotlight-v1/  V1 enclosure (spotlight.py), perfboard guides, netlist, schematic, signal paths
hardware/spotlight-v2/  V2 enclosure (spotlight_v2.py)
hardware/board-v2/      V2 control board in tscircuit (index.tsx, lib/, scripts/)
hardware/eave-lights/   eave_lights.py, build_guide.py, run planner
hardware/house-numbers/ house_numbers.py, build_guide.py, sign designer
hardware/grow-shelf/    grow_shelf.py, build_guide.py, shelf planner (indoors, PETG)
hardware/closet-light/  closet_light.py, build_guide.py, battery planner (indoors, PETG, one 18650)
hardware/parking-guide/ parking_guide.py, build_guide.py, planner (a garage, PETG, an ultrasonic sensor on J4)
hardware/solar-stake/   solar_stake.py, build_guide.py, solar planner (outdoors, ASA, a panel and one 18650)
hardware/workshop-light/ workshop_light.py, build_guide.py, run-time planner (PETG, a 3S 18650 pack, a button)
hardware/hardscape-light/ hardscape_light.py, build_guide.py, wall planner (outdoors, ASA, strip under a wall cap)
hardware/step-light/    step_light.py, build_guide.py, stair planner, board/ (its own tscircuit step board)
hardware/well-light/    well_light.py, build_guide.py, aim planner (in the lawn, ASA, an MR16 under walk-over glass)
hardware/paver-light/   paver_light.py, build_guide.py, path planner (a brick in a path, the step board under glass)
hardware/pond-light/    pond_light.py, build_guide.py, pond planner (under water, the step board cast in epoxy)
hardware/flood-light/   flood_light.py, build_guide.py, coverage planner (over a door, ASA, two MR16s, a PIR and a radar)
hardware/cabinet-light/ cabinet_light.py, build_guide.py, worktop planner (indoors, PETG, a CCT strip under wall cabinets)
hardware/desk-lamp/     desk_lamp.py, build_guide.py, desk planner (indoors, PETG, a CCT bar head on a friction arm)
hardware/hall-light/    hall_light.py, build_guide.py, hall planner (indoors, PETG, the step light's lamp in a stud wall)
hardware/tree-downlight/ tree_downlight.py, build_guide.py, moon planner (V2 hung in a tree, pointing down, with a snoot)
hardware/post-cap/      post_cap.py, build_guide.py, fence planner (a lit cap on each fence post, the eave lights' bullets)
hardware/wall-wash/     wall_wash.py, build_guide.py, wash planner (V2's front and rings in a shallow head on a wall bracket)
hardware/power-box/     power_box.py, build_guide.py, box planner (ASA, by the supply: fuses, a meter, the border router)
hardware/flashlight/    flashlight.py, build_guide.py, torch planner (PETG, one 18650: white, black light, cure light)
hardware/canless-retrofit/ build_guide.py only (shop-bought downlights on ESPHome: firmware and a guide, nothing printed)
hardware/system/        system.py (the system planner: the yard's supply, runs and mesh), parts.py (every light's parts)
firmware/               ESPHome packages/, an example config per light, firmware_page.py (the firmware page)
tools/                  thread-dataset.mjs, check_parity.py
docs/ideas.md           light types and pages worth adding
index.html              the hub: every project's pages in one window
```

- **Python:** one venv at the repo root (`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`; run
  with Python 3.14). Run every script from its own folder as `../../.venv/bin/python <script>.py`: they find their
  neighbours by relative path.
- **Node:** 22 or newer. `hardware/board-v2` needs `npm install` first. `spotlight-v1/pixel_schematic_v1.ts` runs with
  plain `node` (TypeScript type stripping) and imports `board-v2/scripts/schematic-lib.ts`.
- **ESPHome:** 2026.11 or newer (Thread border router mode and OTA `encryption`). Older versions fail on `min_version`.

## How the projects depend on each other

Change a shared piece and rerun everything that uses it.

- `spotlight-v1/spotlight.py` is a library as well as a model: V2, the eave lights, the house numbers, the grow shelf, the
  parking guide, the solar stake, the workshop light, the hardscape light, the step light, the well, paver and pond
  lights, the motion flood, the under-cabinet light, the desk lamp, the hall light, the tree downlight, the power box,
  the flashlight, the post cap light and the wall wash all `import spotlight as v1` for
  shapes, the cable gland, the viewer payload, `PX_HOLE_D` (the 12 mm bullet hole) and `write_3mf`.
  Each model calls its `add_downloads()` last, which puts a Downloads section under the viewer panel's header: the
  project's `out/*.3mf`, its `out/bom.md` and carts, a link to its parts page, and the control board's carts and
  Gerbers for the lights `system/parts.py`'s `PROJECTS` marks as built on the board (it reads that list and the cart
  names from there). It lists what is in `out/` when it runs, so a new print file shows up on the next run.
- `spotlight-v2/spotlight_v2.py` is imported by the eave lights, house numbers, grow shelf, parking guide, hardscape light,
  under-cabinet light and power box for the control board's 3D parts, by the tree downlight for the whole head, by the
  wall wash for the head's front (seat plate, glass, seals, bezel, screws, inserts), the cup, the rings and the collar,
  which it moves back onto its own shallow body, and by the workshop light, the desk lamp and the post cap light for
  the heat-set insert's hole.
  The parts' positions are copied by hand from `board-v2/out/placement.json` (the constants after "electronics: the
  control board"), so update them when a part moves on the board. The printed dummy board reads its outline and holes
  from `board-v2/out/circuit.json` at run time, so build the board first. `board-v2/lib/outline.ts` must match V2's
  bore and rod positions.
- `eave-lights/eave_lights.py` is imported by the hardscape light, the step light, the paver and pond lights, the
  hall light, the post cap light and the wall wash for its controller box, lid, glands and the board's place in the
  box (and by the post cap light for the bullet's hole and clips), so a change to the eave box moves theirs too.
- `step-light/step_light.py` is imported by the paver and pond lights for the step board (its outline, parts and pads)
  and `chain_plan()`, and by the hall light for the whole lamp and `chain_plan()`, so build the step board first, and
  a change to the board or the chain's sums moves them too.
  `well-light/well_light.py` is imported by the paver light for `plate_stress()` and the glass's allowance. The well
  light imports V2's model for the board in its can.
- `step-light/step_light.py` reads its step board's outline, holes and parts from `step-light/board/out/` at run time,
  so build the board first (`npm install && npm run build` in `step-light/board`, which has its own `package.json`).
- `house-numbers/build_guide.py` loads `eave-lights/build_guide.py` for its CSS, tick-box script and SVG helpers. It
  asserts on the eave script's progress line, so a change there can break the house numbers' guide.
  `grow-shelf/build_guide.py`, `closet-light/build_guide.py`, `parking-guide/build_guide.py`,
  `solar-stake/build_guide.py`, `workshop-light/build_guide.py`, `hardscape-light/build_guide.py`,
  `step-light/build_guide.py` and the well, paver and pond lights', the motion flood's, the under-cabinet light's, the
  desk lamp's, the hall light's, the can-less retrofit's, the tree downlight's, the power box's, the flashlight's,
  the post cap light's and the wall wash's guides load it the same way, for the same helpers.
  `hardscape_light.py`, `step_light.py`, `paver_light.py`, `pond_light.py`, `flood_light.py`, `hall_light.py`,
  `post_cap.py` and `wall_wash.py` put their own folder first on `sys.path` (and drop any `build_guide` already
  imported) before `import build_guide`, because the eave lights' or the well light's folder is on the path too and
  holds a `build_guide.py` of its own.
- `grow-shelf/shelf_planner_template.html` re-does `grow_shelf.py`'s light sums (`ppfd_grid()`, `bar_ys()`) in
  JavaScript. Keep the two in step: at the defaults both give 156 µmol/m²/s. `closet-light/battery_planner_template.html`
  re-does `battery_plan()` the same way, `solar-stake/solar_planner_template.html` re-does `power_plan()` (145 mAh
  a day at the defaults), `workshop-light/runtime_planner_template.html` re-does `run_plan()` (2.6 h at full
  brightness at the defaults), and `hardscape-light/wall_planner_template.html` re-does `run_plan()` and `zone_plan()`
  (33.5 W on an LPV-60-12 at the defaults).
- The workshop light's heat and battery cap is in two places: `brightness_cap()` in `workshop_light.py` and
  `workshop::cap()` in `firmware/packages/workshop.h`. Change one, change both.
- The solar stake's wake-up logic is in two places: `stake_step()` in `solar_stake.py` (which drives the viewer's day)
  and `stake::step()` in `firmware/packages/solar_stake.h`. Change one, change both. The viewer also re-does
  `sun_elev()`.
- The parking guide's bar logic is in four places: `guide_frame()` in `parking_guide.py`, the viewer's and the
  planner's `frame()` in their templates, and the Guide effect's lambda in `firmware/packages/parking.yaml`. The
  planner also re-does `sight()`. Change one, change all four: at the defaults the stop is 58 cm and the driver sees
  661 to 2389 mm of the wall.
- The step light's sweep is in four places: `stair_frame()`, `motion()` and their helpers in `step_light.py`, the
  viewer's and the planner's `stairFrame()` and `motion()`, and `firmware/packages/stairs.h`. The planner also re-does
  `chain_plan()` as `chainPlan()` (11.02 V at the last of five steps at the defaults). Change one, change all four,
  and the hall light's two copies.
- The well light's heat cap is in two places: `heat_cap()` in `well_light.py` and `well::cap()` in
  `firmware/packages/well.h`. Its aim planner re-does `well_plan()`, `heat_cap()` and `steady()`.
- The paver light's path planner re-does `path_plan()` (the step light's `chain_plan()` and the well light's
  `plate_stress()`) as `pathPlan()`: 10.89 V at the last of six lights at the defaults, and 27 MPa in the glass.
- The pond light's ripple is in three places: `ripple()` in `pond_light.py`, the viewer's `ripple()` and
  `glow::ripple()` in `firmware/packages/glow.h`. Its planner re-does `pond_plan()`, `path_m()` and `ballast()` (four
  washers a light at the defaults). Change one, change all. `glow_chain.yaml` is shared by the paver and pond lights.
- `flood-light/flood_light.py` imports V2's model for the board in its box and `well-light/well_light.py` for the
  supply's and the lamp's constants and `heat_cap()`; its firmware uses the well light's `well.h` for the heat cap. The motion
  flood's logic is in four places: `flood_step()` in `flood_light.py`, the viewer's and the planner's `floodStep()`,
  and `flood::step()` in `firmware/packages/flood.h`. The planner also re-does `cover_plan()`, `zone()`, `lux_at()` and
  `head_steady()` (on for 1.17 to 3.75 m out, 11.3 lux at the aim, at the defaults). Change one, change all.
- `cabinet-light/worktop_planner_template.html` re-does `cabinet_plan()`, `lux_at()`, `sightline()` and `mix()` (618 lux
  in the worktop's middle at the defaults), and `desk-lamp/desk_planner_template.html` re-does `desk_plan()`, `ik()`,
  `lux_at()`, `joint_hold()` and `mix()` (1053 lux under the head, 2.7× on the joints at the defaults). Their
  firmware's defaults and pins (`packages/cabinet.yaml`, `packages/desk.yaml`) are checked against the models too.
- `hall-light/hall_light.py` imports the step light's model for its lamp (face, visor, lens, carrier, cap and board)
  and `chain_plan()`, and the eave lights' for the box. Its firmware is the step light's `packages/stairs.yaml`, with
  the names set in `hall-light.yaml`. Its viewer and planner copy the step light's sweep too (`stairFrame()`,
  `motion()`), so the sweep is in six places; the planner also re-does `hall_plan()` and `floor_lux()` (2.5 to 6.2 lux
  down the hall's middle at the defaults).
- `tree-downlight/moon_planner_template.html` re-does `moon_plan()` and its helpers (`lightOrigin()`, `luxAt()`,
  `eyeHidden()`; 1.01 lux under the light and 15.2 m² over 0.5 lux at the defaults). The Breeze effect is in three
  places: `breeze()` in `tree_downlight.py`, the viewer's `breeze()` and `moon::breeze()` in
  `firmware/packages/moonlight.h`. Change one, change all three. The model imports V2's for the head; a change to V2's
  rings or its tilting fork moves the downlight too.
- `post-cap/fence_planner_template.html` re-does `fence_plan()` and its helpers (`bulR()`, `shade()`, `groundLux()`,
  `chainVolts()`; 11.13 V at the last of eight caps and 1.57 lux at a post's foot at the defaults). The Procession
  effect is in three places: `procession()` in `post_cap.py`, the viewer's `procession()` and `postcap::procession()` in
  `firmware/packages/postcap.h`. Change one, change all three. `post-caps.yaml`'s defaults are checked against
  `fence_plan()`.
- `wall-wash/wash_planner_template.html` re-does `wash_plan()` and its helpers (`lightOrigin()`, `wallLux()`,
  `groundLux()`, `cableLen()`; 237 lux on the wall at best and 57 % of the light on it at the defaults). The model's
  bracket is the tree downlight's arm, copied, not imported: change one, look at the other. Its firmware,
  `packages/wash.yaml`, is the tree downlight's evening schedule without the Breeze; its defaults are checked against
  the model.
- `power-box/box_planner_template.html` re-does `box_plan()` and `fuse_for()` (73.3 W, fuses of 4, 2, 3 and 2 A at the
  defaults). `packages/powerbox.yaml`'s `shunt_ohms`, `max_amps`, `divider` and `blown_frac` are checked against the
  model. The box's own draw is `BOX_W` in `system.py`.
- `flashlight/torch_planner_template.html` re-does `torch_plan()`, `ocv_soc()` and `steady_cap()` (267 lm, 2.75 h in
  regulation, settling at 65 % at the defaults). The flashlight's firmware, `packages/torch.yaml`, uses the workshop
  light's `workshop.h` for its heat and battery cap, so a change to `workshop::cap()` changes the flashlight too; its
  defaults and the cure light's `cure_s` are checked against the model.
- `system/system_planner_template.html` re-does `system.py`'s `run_plan()` and `yard_plan()`. Its lights' draw is
  the firmware's power caps (`max_watts`) plus the board: change a cap, change `LIGHTS` or `OWN` in `system.py`.
- `system/parts.py` reads every project's `out/bom.md`, and `firmware/firmware_page.py` reads every YAML file in
  `firmware/`: rerun them after regenerating a project's BOM or changing a firmware file, or the pages go stale.
- `tools/check_parity.py` runs each of those copies against the Python over a spread of inputs (the firmware's lambda
  compiled with a C++ stand-in), from the generated pages in `out/`. Run it after changing any of them, or the Python
  they copy, and regenerate first: `.venv/bin/python tools/check_parity.py` from the root. It needs `node` and
  `clang++` or `g++`, prints a `PARITY:` line for each difference and exits 1 if there are any. It doesn't cover the
  house numbers' designer.
- `common/printfile.py` calls `set_circular_segments(48)` when it's imported, which changes the default resolution of
  any circle made afterwards without an explicit segment count. The models import it partway through a run, as the
  originals did. Don't move that import without checking the 3MFs come out the same.

## Generated files

Everything in each project's `out/` folder is generated and committed: viewers, guides, planners, previews, 3MFs,
BOMs, Gerbers. Edit the generator or its `*_template.html`, never the output, then regenerate.

| Project | Checks only | Everything |
| --- | --- | --- |
| spotlight-v1 | none: a run always writes `out/` | `spotlight.py`, then `pixel_board_guide.py`, `ring_board_guide.py`, `pixel_netlist.py && pixel_signal_paths.py` |
| spotlight-v2 | `spotlight_v2.py --quick` | `spotlight_v2.py` |
| board-v2 | `npm run drc`, `npm run review` | `npm run build`, then `page`, `signals`, `schematic`, `bom` |
| eave-lights | `eave_lights.py --quick` | `eave_lights.py` |
| house-numbers | `house_numbers.py --quick` | `house_numbers.py --gallery` (all six styles, the pages, previews and guide) |
| grow-shelf | `grow_shelf.py --quick` | `grow_shelf.py` |
| closet-light | `closet_light.py --quick` | `closet_light.py` |
| parking-guide | `parking_guide.py --quick` | `parking_guide.py` |
| solar-stake | `solar_stake.py --quick` | `solar_stake.py` |
| workshop-light | `workshop_light.py --quick` | `workshop_light.py` |
| hardscape-light | `hardscape_light.py --quick` | `hardscape_light.py` |
| step-light | `step_light.py --quick`; `npm run drc` in `board/` | `npm run build` in `board/`, then `step_light.py` |
| well-light | `well_light.py --quick` | `well_light.py` |
| paver-light | `paver_light.py --quick` | `paver_light.py` (after the step board's build) |
| pond-light | `pond_light.py --quick` | `pond_light.py` (after the step board's build) |
| flood-light | `flood_light.py --quick` | `flood_light.py` |
| cabinet-light | `cabinet_light.py --quick` | `cabinet_light.py` |
| desk-lamp | `desk_lamp.py --quick` | `desk_lamp.py` |
| hall-light | `hall_light.py --quick` | `hall_light.py` (after the step board's build) |
| tree-downlight | `tree_downlight.py --quick` | `tree_downlight.py` |
| post-cap | `post_cap.py --quick` | `post_cap.py` |
| wall-wash | `wall_wash.py --quick` | `wall_wash.py` |
| power-box | `power_box.py --quick` | `power_box.py` |
| flashlight | `flashlight.py --quick` | `flashlight.py` (each `--emitter` writes the same print files) |
| canless-retrofit | none | `build_guide.py` (after a change to `firmware/canless-tuya.yaml`) |
| system | `system.py --quick` | `system.py`, then `parts.py` (after every project's BOM) |
| firmware | none | `python3 firmware_page.py` (from `firmware/`) |

- Every model prints a `CHECK:` line to stderr for each fit problem; read them, don't rely on the exit code. The eave
  lights' and house numbers' `--quick` exit 1 on a problem; V2's `--quick` always exits 0; V1 has no `--quick` (any
  run regenerates its `out/`, which should come out the same if nothing changed). V1 prints four known CHECK lines
  (the pixel board's parts against the body's bore); its comments explain why the model is short there. Everything
  else passes clean.
- `house_numbers.py --gallery` runs each style in its own process (`--dump out/styles`, git-ignored) and then builds
  the viewer, designer, BOM and guide from the dumps. The designer page re-implements the layout rules in JavaScript:
  keep `designer_template.html` in step with the Python layout code.
- Page links between a project's pages are set in its `LINKS` and resolved relative to `out/`. Check them by serving
  the repo (`python3 -m http.server 3044` from the root) and opening the pages; they also open from disk.
- The root `index.html` is the hub that shows every page in one window. It is written by hand, not generated: its
  `PROJECTS` list names each page and its path, so add, rename or move a page there too, and in the README's table of
  pages. A page that needs serving (it uses `fetch`) can name a `file` to show instead when the hub is opened from disk.
- The viewers load three.js from jsdelivr (pinned to 0.160.0). Everything else is inline.

## Print files

- `write_3mf` packs parts onto as few plates as fit a Bambu Lab P2S bed and writes a Bambu Studio project with the
  settings in the project's `bambu_p2s_*.config` (made by `spotlight-v1/make_bambu_config.py`). PLA fit checks come
  first, then ASA for outdoors.
- Regenerate the 3MF whenever a printed part changes, and slice it to check it:
  `/Applications/BambuStudio.app/Contents/MacOS/BambuStudio --slice 0 --outputdir <dir> <file>.3mf`
  (the `Invalid T command (T65535)` log lines are harmless). Each plate's G-code header has the time and weight; the
  READMEs record them, so update those tables too.
- Plate and object names must not contain `< > : / \ | ? * "`, or Bambu Studio won't open the file.

## Firmware

- `firmware/packages/` is shared; each light's YAML sets substitutions and picks packages. The power cap
  (`packages/power_cap.h`) limits addressable lights in software, so keep `channel_watts` and `max_watts` honest.
- Thread diagnostics live in `thread.yaml` and `border_router.yaml`, not `base.yaml`, so `wifi.yaml` can go without them.
  Only the presence test uses `wifi.yaml`: ESPectre needs Wi-Fi, and ESPHome refuses Wi-Fi beside Thread without
  `border_router`.
- To validate, copy `secrets.example.yaml` to `secrets.yaml` with random keys (`openssl rand -base64 32`; ESPHome
  rejects the all-zeros key) and run `esphome config <file>.yaml` for every file. Do it in a scratch copy, or delete
  `secrets.yaml` afterwards.
- `firmware/README.md` says what has been tested and how. Don't claim a config has compiled or run on hardware unless
  it has.

## Writing the docs

- Plain English, short sentences, British spelling as the existing docs use it (colour, centre, aluminium).
- Millimetres first, inches in brackets where people buy by the inch (6 in (152 mm) digits, 1/4 in NPT glands).
- Say what is unproven: nothing here has been rain-tested, and the V2 board was ordered on 2026-12-07 but hasn't
  been built. Status lines carry a date.
- Each project's README has the same parts: what it is, status, pages, parts, options, print files (with sliced
  times and weights), firmware, files, still to decide.

## Not decided yet

There is no licence. Don't add one, or headers claiming one, until the owner picks it.
