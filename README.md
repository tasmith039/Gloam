# Gloam

Open, printable outdoor lights that join one Thread mesh and run in Home Assistant through ESPHome, and two indoor
lights and a garage one on the same firmware: a grow light shelf, a battery closet light and a parking guide. Each light is a parametric enclosure written in Python, an open control
board, and a shared set of ESPHome packages.

**Status:** early. These are concept designs. Parts of the spotlights have been printed and a pixel board has been
built and lit on the bench. Nothing here has been rain-tested, and the V2 board (ordered 2026-12-07) hasn't been
built yet. Treat every number as a starting point and check it against your own parts.

## The lights

| Light | What it is | Status | Folder |
| --- | --- | --- | --- |
| **Spotlight V1** | A compact one-tube garden spotlight: a threaded bezel holds the lens against an O-ring, on a tilting ground stake. One body takes an RGBW or warm-white ring, five bullet pixels, or an MR16 bulb. Hand-wired perfboard electronics, plus a sealed six-gland **tee pod** for splicing the 12 V run. | PLA fit checks printed; pixel board built and lit | [`hardware/spotlight-v1`](hardware/spotlight-v1/README.md) |
| **Spotlight V2** | A hexagonal body with a six-screw front and a cartridge that slides out: desiccant, board and light engine each in their own chamber. Seven bullets or five rings on a bent aluminium cup that carries the heat to the walls. | Concept model; nothing printed | [`hardware/spotlight-v2`](hardware/spotlight-v2/README.md) |
| **V2 control board** | One through-hole board for every light: a socketed XIAO ESP32-C6, a 12 V regulator and bridge, a level-shifted pixel output, a switched MR16 output, and a breakout of spare pins, I²C and power rails. Written in tscircuit, with Gerbers and BOMs. | Rev A laid out and reviewed; not ordered | [`hardware/board-v2`](hardware/board-v2/README.md) |
| **Eave lights** | Permanent lights under the soffit, like the commercial "permanent outdoor lights": 12 V bullets in printed pucks that click onto screwed-up bases, a spacing gauge, a sealed controller box, and a run planner for any length of eave. | Concept; sliced, nothing printed | [`hardware/eave-lights`](hardware/eave-lights/README.md) |
| **Lit house numbers** | Monoline digits lit by bullets along their centre lines, in six styles: face-lit, halo-lit, a street name lit through a stencil or in raised letters, a column on a post, and loose digits on studs. With a sign designer and a build guide. | Concept; sliced, nothing printed | [`hardware/house-numbers`](hardware/house-numbers/README.md) |
| **Grow light shelf** | Indoors: a seed-starting rack from a wire shelving unit, with LED bars on printed clips under each shelf. Each level is a dimmable light; the controller keeps the day length and sunrise fade on its own clock and counts each level's DLI. With a shelf planner and a build guide. | Concept; sliced, nothing printed | [`hardware/grow-shelf`](hardware/grow-shelf/README.md) |
| **Closet light** | Indoors, on one 18650 cell: a bar of warm-white strip under a shelf that fades on when the door opens, from a magnetic contact that wakes the XIAO out of deep sleep. A charge lasts months and tops up over USB-C. With a battery planner and a build guide. | Concept; sliced, nothing printed | [`hardware/closet-light`](hardware/closet-light/README.md) |
| **Garage parking guide** | A light bar on the garage's front wall that goes green, amber, then red as the car nears its stop, from an ultrasonic sensor at bumper height. The bar fills in towards the middle as the car closes in, and goes dark once it's parked. A button saves the stop. With a planner for the bar's height and a build guide. | Concept; sliced, nothing printed | [`hardware/parking-guide`](hardware/parking-guide/README.md) |
| **Solar path stake** | A path light with no cable to bury: a small panel on its lid charges one 18650, and at dusk six warm-white LEDs glow under its hood while the XIAO sleeps with the light's pin held on. The panel is its dusk sensor. With a solar planner for your winter sun and a build guide. | Concept; sliced, nothing printed | [`hardware/solar-stake`](hardware/solar-stake/README.md) |
| **Portable workshop light** | A battery work light for the bench, the car or the loft: high-CRI COB strip on a finned heat sink, in a head that tilts over a base of three 18650 cells. One button runs it with no network; in reach of Thread, Home Assistant sees the light, the battery and the heat. It dims itself when hot or low, charges from USB-C, and sticks to steel or screws onto a tripod. With a run-time planner and a build guide. | Concept; sliced, nothing printed | [`hardware/workshop-light`](hardware/workshop-light/README.md) |
| **Hardscape light** | A line of warm light under the cap of a garden wall: 12 V COB strip in an aluminium channel on printed clips, each wall a dimmable zone. The eave lights' box on the back of the wall holds the V2 board and the zones' MOSFETs, and keeps an evening schedule on its own clock: on after sunset, off at a set time. With a wall planner for the voltage drop and a build guide. | Concept; sliced, nothing printed | [`hardware/hardscape-light`](hardware/hardscape-light/README.md) |
| **Step light** | A small round light in each riser of a deck stair, on its own 28 mm step board: a WS2811 driving warm-white and amber 2835s, so each step is one pixel on a chain. PIR sensors at the foot and the head light the steps one after another the way you're walking, and after dark they glow amber. The eave lights' box under the deck holds the V2 board. With a stair planner for the chain's volts and the light on the treads, and a build guide. | Concept; board laid out, sliced, nothing made | [`hardware/step-light`](hardware/step-light/README.md) |
| **Well light** | Buried in the lawn and facing up, to light a tree from below: a printed can under walk-over toughened glass on an O-ring, a 12 V MR16 in a cradle that tilts toward the tree, and the V2 board in the can, which dims the lamp, turns it down when its back gets hot, and keeps a dusk schedule on its own clock. With an aim planner for the tilt and the light in the canopy, and a build guide. | Concept; sliced, nothing printed | [`hardware/well-light`](hardware/well-light/README.md) |
| **Paver light** | A printed brick that takes a paver's place in a path, its sealed cup under flush toughened glass, the step light's board in it: one pixel of warm white or amber each, chained along the path from the eave lights' box on the house wall. White of an evening, an amber glow late. With a path planner for the chain and the glass, and a build guide. | Concept; sliced, nothing printed | [`hardware/paver-light`](hardware/paver-light/README.md) |
| **Pond light** | Small lights on a pond's shelf, under the water: the step light's board cast solid in clear epoxy in a printed cup, on a knuckle that tilts toward a fountain, on a base weighed down with stainless washers. Chained to the eave lights' box on the bank, 12 V only in the water, with a ripple. With a pond planner for the light through the water and the ballast, and a build guide. | Concept; sliced, nothing printed | [`hardware/pond-light`](hardware/pond-light/README.md) |
| **Motion flood** | A twin-head light over a door or a drive: a sealed box on the wall with the V2 board, a PIR and a 24 GHz radar in its lid, and two finned heads with 12 V MR16s behind glass on arms that tilt and turn. After dark it comes on as someone walks up, stays on while they stand there, and drops back to a glow after they've gone, on its own; Home Assistant sees the motion, the presence and the distance. With a coverage planner for the light and the sensors' reach, and a build guide. | Concept; sliced, nothing printed | [`hardware/flood-light`](hardware/flood-light/README.md) |
| **Tree downlight** | Moonlighting: a V2 head with its five rings (61 pixels) and a printed snoot, strapped high in a tree and pointing down, so the light falls through the leaves and throws their shadows on the lawn. The ring sways gently in the evening, like light through moving leaves. A bracket with a pad, nylon straps and tree-safe ties. With a moon planner for the pool of light and the glare, and a build guide. | Concept; sliced, nothing printed | [`hardware/tree-downlight`](hardware/tree-downlight/README.md) |
| **Post cap light** | A lit cap for each post of a fence or a deck's rail: a lantern of white ASA under a hipped roof, on a base over a 4×4 or a 6×6, with four downlights washing the post. Five of the eave lights' 12 V bullets a cap, chained post to post on plugged links from the eave lights' box at the fence's end, with a Procession effect that walks a glow along the fence. With a fence planner for the chain's volts and the light at the posts' feet, and a build guide. | Concept; sliced, nothing printed | [`hardware/post-cap`](hardware/post-cap/README.md) |
| **Wall wash** | A wide, shallow light high on a house wall, on a bracket that tips it back toward the wall, so it washes the brick below in a fan of light. Spotlight V2's front, cup and five rings on a body half as deep, with the board in the eave lights' box lower down; the tree downlight's arm and V1's fork on a wall plate. With a wash planner for the light on the wall, the cable and the screws, and a build guide. | Concept; sliced, nothing printed | [`hardware/wall-wash`](hardware/wall-wash/README.md) |
| **Power box** | The yard's 12 V hub on the house wall, beside the Mean Well supply: four runs, each on its own fuse, an INA226 for the whole yard's current, power and energy, a blown-fuse sensor for each run, and V2's board as the Thread border router. Mains stays in the sealed supply. With a box planner for the fuses and the heat, and a build guide. | Concept; sliced, nothing printed | [`hardware/power-box`](hardware/power-box/README.md) |
| **Under-cabinet light** | Tunable white on a kitchen worktop: 12 V CCT COB strip in an aluminium channel under the wall cabinets, on printed clips that tilt it back toward the wall, so the doors' drop hides it from a standing height. A small printed box under the end cabinet holds the V2 board and two MOSFET modules, and a button in a printed pod works it without a phone. With a worktop planner for the light on the worktop and the backsplash, and a build guide. | Concept; sliced, nothing printed | [`hardware/cabinet-light`](hardware/cabinet-light/README.md) |
| **Desk lamp** | A tunable-white task lamp: two rows of 24 V CCT COB strip, CRI 90+, on an aluminium bar behind an opal diffuser, on two aluminium tubes with printed friction joints that hold where they're put. The weighted base holds a XIAO, two MOSFETs and a knob: turn to dim, push for on and off, push and turn for the colour. With a desk planner for the pose, the light on the desk, the joints and the tipping, and a build guide. | Concept; sliced, nothing printed | [`hardware/desk-lamp`](hardware/desk-lamp/README.md) |
| **Hall light** | A night path along a hallway: the step light's lamp in small holes low in one wall, one pixel each, chained inside the stud wall. An LD2410C radar at each end lights them one after another the way you're walking and keeps them on while you stand still; after dark they glow amber. The step light's firmware, the V2 board in the eave lights' box by a socket. With a hall planner for the light on the floor and the chain, and a build guide. | Concept; sliced, nothing printed | [`hardware/hall-light`](hardware/hall-light/README.md) |
| **Flashlight** | A printed 18650 torch in three builds: high-CRI white under a TIR optic, a 365 nm black light behind a ZWB2 filter, and a 405 nm UV resin cure light with a cure timer. Three AMC7135s on a XIAO's PWM, a side button, USB-C at the tail, the workshop light's heat and battery caps; asleep while it's off. With a torch planner for the run time, the heat, the UV dose and the eye's distance, and a build guide. | Concept; sliced, nothing printed | [`hardware/flashlight`](hardware/flashlight/README.md) |
| **Can-less retrofit** | Shop-bought can-less downlights run on ESPHome: a Tuya one on a BK7231 reflashed in place (Wi-Fi), a Bluetooth-only one with a XIAO ESP32-C6 swapped in for its module (Thread). Nothing printed: firmware and a guide. | Concept; not tried on a downlight | [`hardware/canless-retrofit`](hardware/canless-retrofit/README.md) |

[`hardware/common`](hardware/common/printfile.py) holds the print-file writer every model uses.

## How it fits together

- **Power.** Low-voltage 12 V DC from one outdoor supply, spliced with sealed tee pods. Each light's bridge rectifier
  lets the run's wires go either way round. The mains side is the supply's job. The [power box](hardware/power-box/README.md)
  meters the supply and fuses each run, with a sensor for each fuse. The
  [system planner](hardware/system/out/system_planner.html) works out the volts at each light, the supply and a fuse
  for each run.
- **Brain.** Each light has a Seeed XIAO ESP32-C6 running ESPHome.
- **Network.** The lights form a Thread mesh, so a run can go far beyond Wi-Fi's reach. One border router bridges it
  to your network: the power box, a Gloam spotlight set up as one, or an Apple TV, HomePod mini, Nest hub or Home Assistant's ZBT-2
  you already have. See [`firmware/`](firmware/README.md).
- **Light engines.** 12 V WS2811 bullet pixels, SK6812/WS2812B rings, plain 12 V warm-white rings, or a switched MR16.
  Addressable lights are power-capped in firmware so a sealed head stays inside its heat budget.
- **Making it.** Enclosures are parametric Python ([manifold3d](https://github.com/elalish/manifold)) that write Bambu
  Studio 3MF projects and plain 3MFs; the V2 board is [tscircuit](https://tscircuit.com).

## The pages

Every project writes self-contained HTML pages into its `out/` folder: 3D viewers with explode, cut-away and lights on,
build guides, planners, the board's 3D view, schematic and signal paths. Open them from disk, or serve the repository
(GitHub Pages works) and they link to each other.

[`index.html`](index.html) at the root puts them all in one window: a list of every page by project, with the chosen
page beside it, a filter (<kbd>/</kbd>) and previous and next (<kbd>[</kbd> <kbd>]</kbd>). Each page has its own
address, such as `index.html#/eave-lights/planner`. Serve the repository for the best of it:

```bash
python3 -m http.server 3044      # from the repository's root, then open http://localhost:3044/
```

Served, links between pages stay in the hub and the list follows them. Opened from disk it still works, but the
browser stops it following links inside a page, and the house numbers' 3D model shows one style (the full viewer
loads its models with `fetch`).

| Project | Pages |
| --- | --- |
| The whole system | [system planner](hardware/system/out/system_planner.html) (the supply, the runs, the volts at each light, fuses and the Thread mesh), [firmware](firmware/out/firmware.html) (what each package does, and a builder for a light's file), [parts lists](hardware/system/out/parts.html) (every light's parts, with the DigiKey and Mouser upload files) |
| Spotlight V1 | [3D model](hardware/spotlight-v1/out/spotlight_viewer.html), [pixel board guide](hardware/spotlight-v1/out/pixel_board_guide.html), ring board guides for the [RGBW](hardware/spotlight-v1/out/ring_board_guide_rgbw.html) and [WW](hardware/spotlight-v1/out/ring_board_guide_ww.html) rings, [schematic](hardware/spotlight-v1/pixel_schematic.html), signal paths [on the board](hardware/spotlight-v1/out/pixel_signal_paths.html) and [on the schematic](hardware/spotlight-v1/out/pixel_schematic_signals.html) |
| Spotlight V2 | [3D model](hardware/spotlight-v2/out/spotlight_v2_viewer.html) |
| V2 board | [3D board and build guide](hardware/board-v2/out/board_viewer.html), [schematic](hardware/board-v2/out/schematic.html), signal paths [on the board](hardware/board-v2/out/signal_flow.html) and [on the schematic](hardware/board-v2/out/schematic_signals.html) |
| Eave lights | [3D model](hardware/eave-lights/out/eave_lights_viewer.html), [run planner](hardware/eave-lights/out/run_planner.html), [build guide](hardware/eave-lights/out/eave_build_guide.html) |
| Lit house numbers | [3D model](hardware/house-numbers/out/viewer/index.html), [sign designer](hardware/house-numbers/out/sign_designer.html), [build guide](hardware/house-numbers/out/house_numbers_build_guide.html) |
| Grow light shelf | [3D model](hardware/grow-shelf/out/grow_shelf_viewer.html), [shelf planner](hardware/grow-shelf/out/shelf_planner.html), [build guide](hardware/grow-shelf/out/grow_build_guide.html) |
| Closet light | [3D model](hardware/closet-light/out/closet_light_viewer.html), [battery planner](hardware/closet-light/out/battery_planner.html), [build guide](hardware/closet-light/out/closet_build_guide.html) |
| Garage parking guide | [3D model](hardware/parking-guide/out/parking_guide_viewer.html), [planner](hardware/parking-guide/out/parking_planner.html), [build guide](hardware/parking-guide/out/parking_build_guide.html) |
| Solar path stake | [3D model](hardware/solar-stake/out/solar_stake_viewer.html), [solar planner](hardware/solar-stake/out/solar_planner.html), [build guide](hardware/solar-stake/out/solar_build_guide.html) |
| Portable workshop light | [3D model](hardware/workshop-light/out/workshop_light_viewer.html), [run-time planner](hardware/workshop-light/out/runtime_planner.html), [build guide](hardware/workshop-light/out/workshop_build_guide.html) |
| Hardscape light | [3D model](hardware/hardscape-light/out/hardscape_light_viewer.html), [wall planner](hardware/hardscape-light/out/wall_planner.html), [build guide](hardware/hardscape-light/out/hardscape_build_guide.html) |
| Step light | [3D model](hardware/step-light/out/step_light_viewer.html), [stair planner](hardware/step-light/out/stair_planner.html), [build guide](hardware/step-light/out/step_build_guide.html) |
| Well light | [3D model](hardware/well-light/out/well_light_viewer.html), [aim planner](hardware/well-light/out/aim_planner.html), [build guide](hardware/well-light/out/well_build_guide.html) |
| Paver light | [3D model](hardware/paver-light/out/paver_light_viewer.html), [path planner](hardware/paver-light/out/path_planner.html), [build guide](hardware/paver-light/out/paver_build_guide.html) |
| Pond light | [3D model](hardware/pond-light/out/pond_light_viewer.html), [pond planner](hardware/pond-light/out/pond_planner.html), [build guide](hardware/pond-light/out/pond_build_guide.html) |
| Motion flood | [3D model](hardware/flood-light/out/flood_light_viewer.html), [coverage planner](hardware/flood-light/out/flood_planner.html), [build guide](hardware/flood-light/out/flood_build_guide.html) |
| Tree downlight | [3D model](hardware/tree-downlight/out/tree_downlight_viewer.html), [moon planner](hardware/tree-downlight/out/moon_planner.html), [build guide](hardware/tree-downlight/out/downlight_build_guide.html) |
| Post cap light | [3D model](hardware/post-cap/out/post_cap_viewer.html), [fence planner](hardware/post-cap/out/fence_planner.html), [build guide](hardware/post-cap/out/post_cap_build_guide.html) |
| Wall wash | [3D model](hardware/wall-wash/out/wall_wash_viewer.html), [wash planner](hardware/wall-wash/out/wash_planner.html), [build guide](hardware/wall-wash/out/wall_wash_build_guide.html) |
| Power box | [3D model](hardware/power-box/out/power_box_viewer.html), [box planner](hardware/power-box/out/box_planner.html), [build guide](hardware/power-box/out/power_box_build_guide.html) |
| Under-cabinet light | [3D model](hardware/cabinet-light/out/cabinet_light_viewer.html), [worktop planner](hardware/cabinet-light/out/worktop_planner.html), [build guide](hardware/cabinet-light/out/cabinet_build_guide.html) |
| Desk lamp | [3D model](hardware/desk-lamp/out/desk_lamp_viewer.html), [desk planner](hardware/desk-lamp/out/desk_planner.html), [build guide](hardware/desk-lamp/out/desk_build_guide.html) |
| Hall light | [3D model](hardware/hall-light/out/hall_light_viewer.html), [hall planner](hardware/hall-light/out/hall_planner.html), [build guide](hardware/hall-light/out/hall_build_guide.html) |
| Flashlight | [3D model](hardware/flashlight/out/flashlight_viewer.html), [torch planner](hardware/flashlight/out/torch_planner.html), [build guide](hardware/flashlight/out/flashlight_build_guide.html) |
| Can-less retrofit | [guide](hardware/canless-retrofit/out/canless_guide.html) |

## Getting started

The models need Python 3 (they're run with 3.14):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cd hardware/house-numbers
../../.venv/bin/python house_numbers.py --quick      # the fit checks
../../.venv/bin/python house_numbers.py --gallery    # every style's print files, pages and previews
```

Each project's README lists its options. The board needs Node.js:

```bash
cd hardware/board-v2
npm install
npm run build      # Gerbers, BOM and the board's files in out/
```

The firmware needs ESPHome 2026.11 or newer: start with [`firmware/README.md`](firmware/README.md).

**Printing.** The 3MFs are Bambu Studio projects set up for a Bambu Lab P2S: PLA for the fit checks, then ASA (or
PETG) for outdoors. The grow shelf, the closet light, the parking guide and the other indoor lights print in PETG, and
so does the flashlight. Other slicers open them as plain 3MFs; check the walls, infill and supports for your printer.
`hardware/common/printfile.py` can write plain 3MF sheets for any bed size.

## Repository layout

```text
firmware/            ESPHome packages and an example config per light; secrets.example.yaml; the firmware page
hardware/
  common/            the print-file writer and base print settings
  spotlight-v1/      enclosure, perfboard guides, schematic, netlist, signal paths, BOM
  spotlight-v2/      enclosure
  board-v2/          the V2 control board (tscircuit): Gerbers, BOMs, board pages
  eave-lights/       pucks, gauge, controller box, run planner, build guide, BOM
  house-numbers/     six styles of lit sign, sign designer, build guide, BOM
  grow-shelf/        bar clips, junction, tray risers, controller box, shelf planner, build guide, BOM
  closet-light/      battery body, lid, far clip, battery planner, build guide, BOM
  parking-guide/     box, lid, sensor pod, far clip, planner, build guide, BOM
  solar-stake/       tub, lid, hood, post, spike, solar planner, build guide, BOM
  workshop-light/    base, head, arms, lid, hook, run-time planner, build guide, BOM
  hardscape-light/   channel clips, lead clips, box and bridge, wall planner, build guide, BOM
  step-light/        riser light, sensor pod, drilling gauge, the step board (tscircuit), stair planner, build guide, BOM
  well-light/        can, bezel, cradle, yoke, aim planner, build guide, BOM
  paver-light/       brick, bezel, carrier, path planner, build guide, BOM
  pond-light/        cup, fork, base, pond planner, build guide, BOM
  flood-light/       box, lid, arms, heads, cradles, bezels, coverage planner, build guide, BOM
  tree-downlight/    snoot, tree bracket, strap pad, moon planner, build guide, BOM
  post-cap/          base, riser, lantern, roof, fence planner, build guide, BOM
  wall-wash/         shallow body, wall bracket (and V2's front parts), wash planner, build guide, BOM
  power-box/         box, lid, box planner, build guide, BOM
  cabinet-light/     channel clips, controller box, button pod, worktop planner, build guide, BOM
  desk-lamp/         base, floor, yoke, joint lugs, knobs, head, desk planner, build guide, BOM
  hall-light/        the step light's lamp, radar pod, drilling gauge, hall planner, build guide, BOM
  flashlight/        body, head, bezel, button (white, black light, cure light), torch planner, build guide, BOM
  canless-retrofit/  the guide to running shop-bought can-less downlights on ESPHome (firmware only)
  system/            the system planner (the whole yard's run and mesh) and the parts lists for every light
docs/ideas.md        light types and pages worth adding
index.html           the hub: every page in one window
tools/               thread-dataset.mjs: a new Thread network dataset for a Gloam border router;
                     check_parity.py: checks the pages' and the firmware's copies of the models' sums
```

## Safety

This is a 12 V outdoor system. Fuse every run at the supply as each project's guide says, use a supply rated for
outdoor use, and leave mains wiring to an electrician where your code requires one. Only 12 V goes in a pond: the
pond light's supply is a safety isolating one, on a socket with an RCD (a GFCI). These designs come with no warranty:
you build and install them at your own risk.

## Still to do

- **A licence.** None is chosen yet, so for now the default copyright applies. A common split is CERN-OHL-S or
  CERN-OHL-W for the hardware, MIT or Apache-2.0 for code and firmware, and CC BY-SA 4.0 for docs and pictures.
- **Contributor files:** CONTRIBUTING, a code of conduct, issue templates, a changelog and a version scheme.
- **Source formats:** STEP and STL exports of the enclosures, and a KiCad export or netlist of the V2 board.
- **Parts:** the BOMs are DigiKey and Mouser in the US. LCSC and AliExpress alternates would help elsewhere.
- **Proving the hardware:** order and test the V2 board, print the V2 enclosure and make its cup, measure the power
  cap against real heat, and rain- and soak-test the seals.
- **Firmware:** prebuilt releases with a browser installer, group control on the mesh itself, and a look at Matter
  over Thread so Apple Home, Google Home and SmartThings can use the lights.
- **More lights:** path lights, a motion flood, post caps and more: see
  [docs/ideas.md](docs/ideas.md).
