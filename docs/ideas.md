# Ideas for more lights

Light types that would build on what exists: the same board family, the same firmware packages and the same 12 V
run. Designed so far: [Spotlight V1](../hardware/spotlight-v1/README.md), [Spotlight V2](../hardware/spotlight-v2/README.md),
the [eave lights](../hardware/eave-lights/README.md), the [lit house numbers](../hardware/house-numbers/README.md),
the [grow light shelf](../hardware/grow-shelf/README.md), the [closet light](../hardware/closet-light/README.md), the
[garage parking guide](../hardware/parking-guide/README.md), the [solar path stake](../hardware/solar-stake/README.md),
the [portable workshop light](../hardware/workshop-light/README.md), the
[hardscape light](../hardware/hardscape-light/README.md), the [step light](../hardware/step-light/README.md), the
[well light](../hardware/well-light/README.md), the [paver light](../hardware/paver-light/README.md), the
[pond light](../hardware/pond-light/README.md), the [motion flood](../hardware/flood-light/README.md), the
[under-cabinet light](../hardware/cabinet-light/README.md), the [desk lamp](../hardware/desk-lamp/README.md), the
[hall light](../hardware/hall-light/README.md), the [can-less retrofit](../hardware/canless-retrofit/README.md), the
[tree downlight](../hardware/tree-downlight/README.md), the [power box](../hardware/power-box/README.md), the
[flashlight](../hardware/flashlight/README.md) (white, a black light and a resin cure light), the
[post cap light](../hardware/post-cap/README.md) and the [wall wash](../hardware/wall-wash/README.md).

## Other types worth doing

| Type | What it is | Reuses |
| --- | --- | --- |
| **Path / bollard light** | A post 30–60 cm tall with a downward-facing hood. The most common landscape light after spots. | The V2 board, rings, the tee pod's gland pattern |
| **String / festoon controller** | A sealed controller box that drives a bought pixel string on the run. | The V2 board in a tee-pod-style box |
| **12 V porch sconce** | A wall lantern by the front door on the low-voltage run, so it joins the yard's scenes. | The V2 board and rings; a new diffuser body |
| **Narrow-beam spot** | A V2 variant with a 10–15° optic for flag poles and tall trees. | V2's body and cup; a new insert |
| **Gobo projector** | A pixel through a printed stencil and a lens, to throw patterns or seasonal shapes onto a wall or a driveway. | A V2 insert, the pixel firmware |

## Pages worth adding

Done so far: the [system planner](../hardware/system/out/system_planner.html), the
[firmware page](../firmware/out/firmware.html) and the [parts lists](../hardware/system/out/parts.html). What's left:

- **An install button.** The firmware page explains each package and writes a light's file, but there's no prebuilt
  firmware for ESP Web Tools to flash yet. It needs releases built in CI, with the names and keys set on first boot.
- **Carts for every light.** Only Spotlight V1 and the V2 board have DigiKey and Mouser part numbers; the other
  lights' parts lists say where to buy, not a part number. LCSC and AliExpress alternates would help outside the US.
- **System installation, drawn.** The planner works out a yard's runs and mesh. A page on how to lay and bury the
  cable, where tee pods go, and placing the border router would go with it.
- **Assembly:** photos of real builds, step by step. There are none yet.
