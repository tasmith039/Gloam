# Ideas for more lights

Light types that would build on what exists: the same board family, the same firmware packages and the same 12 V
run. Designed so far: [Spotlight V1](../hardware/spotlight-v1/README.md), [Spotlight V2](../hardware/spotlight-v2/README.md),
the [eave lights](../hardware/eave-lights/README.md) and the [lit house numbers](../hardware/house-numbers/README.md).

## Next up: a portable workshop light (battery)

A handheld or stand-mounted work light that runs on a power-tool battery or 18650 cells.

- **Light.** A high-CRI (90+) COB or LED panel in a printed body with an aluminium heat spreader; a tilting head, a
  magnet, a hook and a 1/4-20 tripod thread.
- **Power.** A tool-battery adapter (18–20 V) or a 2S/3S 18650 pack with a protection board, a buck converter, a
  low-voltage cutoff and a battery gauge on an ADC pin.
- **Control.** Works with no network: a button for on, off and brightness. The XIAO adds Home Assistant control and
  a battery level when it's in range; Wi-Fi sleeps, or Thread or BLE keeps the drain low.
- **Reuses.** The warm-white ring's MOSFET driver (PWM dimming), the XIAO and ESPHome packages, the printing setup.
  New: battery management, a button UI, heat.

## Other types worth doing

| Type | What it is | Reuses |
| --- | --- | --- |
| **Motion / presence flood** | A security flood with a PIR or mmWave sensor, so it lights on approach and reports presence to Home Assistant. | The V2 board (spare GPIO and I²C on J4), the flood body |
| **Under-cabinet / shelf strip** | Indoor 12 V or 24 V strip lighting with a small controller, for a workbench or a kitchen. | The firmware's strip config, the warm-white MOSFET driver |
| **Path / bollard light** | A post 30–60 cm tall with a downward-facing hood. The most common landscape light after spots. | The V2 board, rings, the tee pod's gland pattern |
| **Well (in-ground) light** | Buried and facing up, for trees and walls. Needs IP67, a drain and a walk-over lid. | The V2 board, cup and seals; it's the hardest seal |
| **Wall wash / flood** | A wide, shallow flood on a wall bracket. | The V2 rings, cup and seal; a new body |
| **Step / deck light** | A small face that mounts flush in a riser. Needs a smaller board, likely SMD or a one-pixel version. | Firmware; a new mini board |
| **Downlight / moonlight** | Hangs in a tree and points down: a spot with a strap mount. | V2 as it is, plus a new mount |
| **Hardscape / paver light** | A slim strip under a wall cap. | The firmware's strip config |
| **String / festoon controller** | A sealed controller box that drives a bought pixel string on the run. | The V2 board in a tee-pod-style box |
| **Indoor can-less retrofit** | Smart can-less downlights flashed to ESPHome: reflash the Tuya (BK7231N) ones in place, swap an ESP32 into the Bluetooth-only ones. | ESPHome packages |
| **Power / hub box** | Holds the supply, the main fuse and a mains-powered border router, so no light has to be the router. | The tee pod, the V2 board |
| **Post cap light** | A printed cap for fence, deck-rail or gate posts (4×4 at 3.5 in, 6×6 at 5.5 in) that glows down and out. | The eave puck's bullet mount, the V2 run |
| **Solar path stake** | A battery and a small panel, so there's no cable to bury. It sleeps by day and lights at dusk. The power budget is the hard part. | The workshop light's battery work, the path light's body |
| **12 V porch sconce** | A wall lantern by the front door on the low-voltage run, so it joins the yard's scenes. | The V2 board and rings; a new diffuser body |
| **Narrow-beam spot** | A V2 variant with a 10–15° optic for flag poles and tall trees. | V2's body and cup; a new insert |
| **Gobo projector** | A pixel through a printed stencil and a lens, to throw patterns or seasonal shapes onto a wall or a driveway. | A V2 insert, the pixel firmware |
| **Pond / fountain light** | Fully submersible (IP68) with potted electronics. The hardest seal of all, so it comes last. | The V2 board; a new potted body |
| **Garage parking guide** | A light bar on the garage wall that goes green, amber, then red as the car nears its stop. | A distance sensor on J4's I²C, a short pixel strip |
| **Bench / desk task lamp** | Tunable white, high CRI (90+), on a printed articulated arm. | The workshop light, the warm-white MOSFET driver |
| **Stair / hallway night path** | Low amber lights that come on ahead of you at night, from presence sensors. | The motion flood's sensor, the strip firmware |
| **Grow light shelf** | A full-spectrum strip on a schedule for seedlings, with Home Assistant tracking the hours. | The under-cabinet strip's controller |
| **Closet / cabinet light** | Battery-powered and switched by a door sensor, sleeping in between; no wiring. | The workshop light's battery work |

## Pages worth adding

- **System and installation:** the whole yard in one picture: the supply, the 12 V run with its gauge and length, the
  tee pods, the lights, the Thread mesh and the border router, with a voltage-drop and power-budget calculator. This
  is what a new builder needs first.
- **Firmware:** what each ESPHome package does and which ones a light picks, with an install button. ESP Web Tools
  can flash a XIAO from the browser.
- **Bill of materials:** one page per light, with DigiKey and Mouser carts and their alternates.
- **Assembly:** photos of real builds, step by step. There are none yet.
