# Firmware: ESPHome over Thread

Every Gloam light runs ESPHome on a Seeed XIAO ESP32-C6 and talks to Home Assistant over Thread. Thread is a mesh:
each light passes messages on to the lights beyond it. On a run longer than Wi-Fi reaches (400 ft, say), only the
light nearest the house needs Wi-Fi.

```text
Home Assistant --Wi-Fi-- border router light ~~Thread~~ light 2 ~~ light 3 ~~ ... end of the run
```

The border router is the bridge between Thread and your network. It can be a Gloam spotlight
(`spotlight-border-router.yaml`) or one you already have: an Apple TV, HomePod mini, Nest hub or Home Assistant's
ZBT-2. With one of those, every light is Thread only.

## Files

| File | What it is |
| --- | --- |
| `spotlight-border-router.yaml` | A spotlight that is also the border router: Wi-Fi plus Thread. Pixel insert. |
| `spotlight.yaml` | Every other spotlight: Thread only. Copy it to each light's own name. |
| `spotlight-v2-bullets.yaml` | A Spotlight V2 with seven bullets, capped at 2 W. Uses the FPC antenna on the XIAO's U.FL socket (`antenna: ALWAYS_ON`); not yet run with it. |
| `spotlight-v2-presence.yaml` | A test: the same light, coming on when you get home. Bluetooth hears your tag or phone, and ESPectre holds the light on while something moves. On Wi-Fi, not Thread. See [Coming home](#coming-home-a-test). |
| `eave-lights.yaml` | The [eave lights](../hardware/eave-lights/README.md) controller: 81 bullets with Front and Garage partitions. Take its numbers from the run planner. |
| `house-numbers.yaml` | The [lit house numbers](../hardware/house-numbers/README.md): a light per digit, and the street and backlight strips when the sign has them. Take its numbers from the sign designer. |
| `grow-shelf.yaml` | The [grow light shelf](../hardware/grow-shelf/README.md): three dimmable levels on D3, D8 and D9, with the day schedule. Take its numbers from the shelf planner. |
| `closet-light.yaml` | The [closet light](../hardware/closet-light/README.md): one 18650, the door contact on D1, the strip on D3, asleep between door openings. Take its numbers from the battery planner. |
| `parking-guide.yaml` | The [garage parking guide](../hardware/parking-guide/README.md): 30 pixels on D0, the ultrasonic sensor on D8 and D9, the stop button on D10. Take its numbers from the planner. |
| `solar-stake.yaml` | The [solar path stake](../hardware/solar-stake/README.md): one 18650 charged by its own panel, the cell on D0, the panel on D1, the light on D2, asleep nearly all the time. Take its numbers from the solar planner. |
| `workshop-light.yaml` | The [portable workshop light](../hardware/workshop-light/README.md): a 3S pack, a button on D2 that works with no network, the strip on D3 through a boost module switched by D4, the pack on D0 and the heat sink's NTC on D1, asleep between uses. Take its numbers from the run-time planner. |
| `hardscape-light.yaml` | The [hardscape light](../hardware/hardscape-light/README.md): two dimmable zones of strip under a wall's cap, on D3 and D8, with an evening schedule from sunset to a set time. Take its numbers from the wall planner, and set the latitude and longitude. |
| `step-light.yaml` | The [step light](../hardware/step-light/README.md): a step board in each riser, chained from the top step down on D0, a PIR at the foot of the stair on D8 and one at the head on D9. Take its numbers from the stair planner, and set the latitude and longitude. |
| `well-light.yaml` | The [well light](../hardware/well-light/README.md): an MR16 dimmed on D2 through the V2 board's Q1, an NTC on its back on D1, the FPC antenna switched in, and an evening schedule. Take the evening brightness from the aim planner, and set the latitude and longitude. |
| `paver-light.yaml` | The [paver light](../hardware/paver-light/README.md): a step board in each paver light, chained on D0, as two lights, White and Amber, on the evening's schedule. Take its numbers from the path planner, and set the latitude and longitude. |
| `pond-light.yaml` | The [pond light](../hardware/pond-light/README.md): step boards cast in epoxy on a pond's shelf, chained on D0, as White and Amber with a Ripple switch. Take its numbers from the pond planner, and set the latitude and longitude. |
| `flood-light.yaml` | The [motion flood](../hardware/flood-light/README.md): two MR16s dimmed together on D2 through the V2 board's Q1, an NTC on one lamp's back on D1, a PIR on D10 and an LD2410C radar on D8 and D9, with the light's logic on the board. Take its numbers from the coverage planner, and set the latitude and longitude. |
| `tree-downlight.yaml` | The [tree downlight](../hardware/tree-downlight/README.md): Spotlight V2's five rings (61 pixels) on D0, hung in a tree and pointing down, with the evening's schedule (on at dusk, off at a time) and a Breeze effect. Thread, as a router. Take its numbers from the moon planner. |
| `post-caps.yaml` | The [post caps](../hardware/post-cap/README.md): a chain of 12 V WS2811 bullets on D0, five to a fence post (four downlights, then the lantern), with a Procession effect. Thread only. Take its numbers from the fence planner. |
| `wall-wash.yaml` | The [wall wash](../hardware/wall-wash/README.md): Spotlight V2's five rings (61 pixels) on D0 in a shallow head on a house wall, the board in the eave lights' box, with the evening's schedule. Take its numbers from the wash planner, and set the latitude and longitude. |
| `power-box.yaml` | The [power box](../hardware/power-box/README.md): the yard's 12 V hub. The INA226 and the ADS1115 on I²C (D4, D5), the box's NTC on D1, and the border router (Wi-Fi and Thread). Take its numbers from the box planner. |
| `cabinet-light.yaml` | The [under-cabinet light](../hardware/cabinet-light/README.md): a 12 V CCT strip's warm and cool whites on D3 and D8 through two MOSFET modules, a push button on D9. Take its numbers from the worktop planner. |
| `desk-lamp.yaml` | The [desk lamp](../hardware/desk-lamp/README.md): a 24 V CCT strip's warm and cool whites on D8 and D9 through two MOSFETs at 20 kHz, a rotary encoder on D0 and D1 with its push on D2. Take its numbers from the desk planner. |
| `hall-light.yaml` | The [hall light](../hardware/hall-light/README.md): the step light's sweep (`packages/stairs.yaml`) on a chain of step boards low along a hall's wall, an LD2410C radar's OUT pin at each end on D8 and D9, with the hall's names. Take its numbers from the hall planner, and set the latitude and longitude. |
| `flashlight.yaml`, `blacklight.yaml`, `cure-light.yaml` | The [flashlight](../hardware/flashlight/README.md)'s three builds: one 18650, a button on D2 that works with no network, the AMC7135s switched on D3 at 15 kHz, the cell on D0 and the LED's NTC on D1, asleep between uses. The cure light's press runs its cure timer. Take their numbers from the torch planner. |
| `canless-tuya.yaml` | The [can-less retrofit](../hardware/canless-retrofit/README.md), reflashed: a Tuya downlight's BK7231N on Wi-Fi, standalone (no `base.yaml`), its two whites on `libretiny_pwm` pins read from its own Tuya config. |
| `canless-c6.yaml` | The can-less retrofit, swapped: a XIAO ESP32-C6 in place of a Bluetooth-only downlight's module, on Thread, its two whites on D8 and D9 to the driver's PWM inputs. |
| `firmware_page.py` | Writes [`out/firmware.html`](out/firmware.html) from the files here: what each package does, which a light picks, and a builder that writes a light's file and its secret. Rerun it after changing a file. |
| `secrets.example.yaml` | The secrets the files use. Copy it to `secrets.yaml` (git-ignored) and fill it in. |
| `packages/base.yaml` | Shared: the XIAO, the API, OTA, the antenna switch, the board's temperature. |
| `packages/thread.yaml`, `border_router.yaml` | The two network setups, with the Thread role and signal. |
| `packages/wifi.yaml` | Wi-Fi with no Thread, for the presence test only. |
| `packages/web.yaml` | The light's own web page at `http://<name>.local`, for testing a light on Wi-Fi. No password. |
| `packages/presence.yaml` | Coming home: the Bluetooth scan, ESPectre's movement sensing, and the arrival logic (Arrival lights, Arrival brightness, Stays on for, Only after dark). Uses Home Assistant's time and the `sun` component. |
| `packages/pixel.yaml`, `rgbw.yaml`, `ww.yaml` | One per spotlight light engine. Pick it in the light's file. |
| `packages/eave.yaml` | The eave lights' bullet chain: WS2811 on D0, any length, power-capped, with effects. |
| `packages/numbers.yaml` | The house numbers' chain: bullets, then any strip pixels, on D0. |
| `packages/grow.yaml` | The grow shelf's day: lights-on time, day length and sunrise fade as Home Assistant entities, kept on the controller's own clock. |
| `packages/grow_level.yaml` | One grow shelf level: a dimmable PWM light on a pin, capped at `max_power`, with its PPFD, light hours and DLI today. Included once per level with `vars`. |
| `packages/closet.yaml` | The closet light: deep sleep woken by the door, the strip and its boost module, the battery level, check-ins and a Stay awake switch for updates. |
| `packages/parking.yaml` | The parking guide: the ultrasonic sensor, the bar's Guide effect (green, amber, red, dark once parked), the stop as a number and a button, and a Car in sensor. |
| `packages/solar_stake.yaml`, `solar_stake.h` | The solar stake: dusk from the panel's voltage, the light held on through deep sleep for the glow, reports at dusk, the glow's end, dawn and every 6 h, Glow hours and Glow at dusk, the battery and the panel, and a Stay awake switch. The header holds `step()`, the decision each wake-up makes. |
| `packages/workshop.yaml`, `workshop.h` | The workshop light: the button (press, hold to dim, double press for the battery), the strip and its boost module, the pack and heat sink sensors, deep sleep woken by the button, check-ins and a Stay reachable switch. The header holds `cap()`, the brightness limit from the heat sink's temperature and the pack's voltage. |
| `packages/hardscape.yaml` | The hardscape light: two PWM zones, each capped at its `max_power`, and the evening: on as the sun goes down, off at the Lights off at time, at the Evening brightness, unless Follow the evening is off. Uses Home Assistant's time and the `sun` component. |
| `packages/stairs.yaml`, `stairs.h` | The step light: the chain as one light whose Stairs effect lights the steps in turn from the end someone came in at and puts them out in the same order, an amber glow after dark, the two PIRs, and Walking brightness, Night glow, Step delay, Stay on, Only after dark and Glow after dark. Uses Home Assistant's time and the `sun` component. The header holds the sweep's sums. The hall light uses it too, with its own names (`light_name`, `foot_name`, `head_name`, `sensor_class`). |
| `packages/well.yaml`, `well.h` | The well light: the lamp as a dimmable PWM light at a low frequency for an MR16's driver, the NTC's Lamp temperature, a Heat limit that turns the lamp down from 60 °C on its back and off at 85 °C, and the evening (Evening brightness, Lights off at, Follow the evening). Uses Home Assistant's time and the `sun` component. The header holds `cap()`, the heat limit. |
| `packages/glow_chain.yaml`, `glow.h` | The paver and pond lights: a chain of step boards painted from two lights, White and Amber, and the evening's schedule: White from dusk to Lights off at, then Amber until dawn, at White brightness and Amber glow, unless Follow the evening is off. Uses Home Assistant's time and the `sun` component. The header holds the ripple, the evening's phase and the byte sums. |
| `packages/glow_ripple.yaml` | The pond light's Ripple switch for the glow chain: each light's level drifts a little, a moment behind the one before. |
| `packages/flood.yaml`, `flood.h` | The motion flood: the lamps as one dimmable PWM light, the PIR (Motion), the radar (Presence and Distance), and the logic every 200 ms: on when the PIR and the radar both see someone after dark, held while either does, back to the Evening glow or off after Stays on for. Need both, Reach, Lights off at, Follow motion and Someone there, and the well light's heat limit. Uses Home Assistant's time and the `sun` component. The header holds `step()`, the logic. |
| `packages/moonlight.yaml`, `moonlight.h` | The tree downlight: the rings as one power-capped light, the evening's schedule from the sun, and the Breeze effect, each ring's pixels dimmed by a slow gust that sweeps across them (`moon::breeze()`). |
| `packages/postcap.yaml`, `postcap.h` | The post caps: the bullet chain, power-capped, with the Procession effect (a glow that walks along the fence a post at a time, each lantern then its downlights: `postcap::procession()`), Lanterns and Downlights, and the eave lights' twinkle, candle and wipe. |
| `packages/wash.yaml` | The wall wash: the rings as one power-capped light, the evening's schedule from the sun (in a warm white), and Colour drift, Candle and Pulse. |
| `packages/powerbox.yaml` | The power box: the INA226's current, voltage and power, energy today, the four runs' voltages from the ADS1115, a fuse problem sensor for each run, and the box's temperature. |
| `packages/torch.yaml` | The flashlight: the workshop light's button and caps (`workshop.h`) for one cell, the AMC7135s' PWM, and the cure timer, hidden unless the build sets `cure_s`. |
| `packages/cabinet.yaml` | The under-cabinet light: a tunable-white `cwww` light on two PWM outputs at 2 kHz with constant brightness, and the button (press for on and off, hold to dim, press twice to step the colour). |
| `packages/desk.yaml` | The desk lamp: a tunable-white `cwww` light at 20 kHz with constant brightness, capped at `strip_max`, and the knob: turn to dim, push for on and off, push and turn for the colour. |
| `packages/canless.yaml` | The can-less retrofit's light: a `cwww` light with constant brightness on the two outputs its device file makes, back on with the wall switch. |
| `packages/power_cap.h` | Keeps a light inside its power budget (see Power cap). |

## Setup

You need ESPHome 2026.11 or newer (border router mode is new): the
[ESPHome command line](https://esphome.io/guides/installing_esphome/), or the ESPHome dashboard, which Home Assistant
runs as the ESPHome Device Builder add-on.

1. **Secrets.** Copy `secrets.example.yaml` to `secrets.yaml` and fill it in.
   - `thread_tlv`: your Thread network's dataset. With a border router you already have, copy it from Home
     Assistant: Settings → Devices & services → Thread → Configure, then your preferred network's info. An Apple or
     Google network has to be synced into Home Assistant from the Companion app first.
   - Starting a new network with a Gloam border router? `node tools/thread-dataset.mjs` (from the repository's root)
     makes one.
   - One API key per light: `openssl rand -base64 32`.
   - In the Device Builder, these go in its own `esphome/secrets.yaml`, and the light files and `packages/` go in
     its `esphome/` folder.
2. **One file per light.** Copy `spotlight.yaml` to the light's name (for example `spotlight-4.yaml`), change `name`,
   `friendly_name` and the key's secret, and set the `light:` package to the light's engine.
3. **Check and install** before you seal the head, the border router first. The first install goes over USB:

   ```bash
   cd firmware
   esphome config spotlight-border-router.yaml
   esphome run spotlight-border-router.yaml
   ```

   Home Assistant then finds it under ESPHome and asks for its API key.
   - A board still on ESPHome Web's stock firmware can't take an encrypted upload over the air. For that first
     install over the air, add `ota_plaintext: "true"` to the light's substitutions, install, then take the line
     out and install again. Every install after that is encrypted.
   - Each Thread light joins the network when it boots and shows up in Home Assistant through the border router. If
     one doesn't appear, add it with its IPv6 address from its log.
4. **Updates** go over Thread after that. They're slower than over Wi-Fi: several minutes for a light at the far end,
   since each hop carries the whole file.

Home Assistant reaches the Thread lights over IPv6 routes that the border router advertises. Home Assistant OS
accepts those routes by default; a Docker install may need IPv6 route advertisements turned on for its host.

## Range

- Each light reports **Thread role** (leader, router or child) and **Thread signal** (signal strength to the light it
  relays through; only shown while it's a child).
- Before building the whole run, put two flashed lights at your widest gap and watch Thread signal. Around −85 dBm or
  better is comfortable; near −95 dBm it will drop out.
- For a gap that's too long:
  - Add a relay: a light, or a bare board in a spare head, partway across.
  - Or fit an external antenna on the XIAO's u.FL connector, inside the head, and set `antenna: ALWAYS_ON` in that
    light's file.

## Coming home: a test

`spotlight-v2-presence.yaml` turns a light on when you get home. Two things sense, and they do different jobs:

- **Bluetooth says who.** The light listens for a tag in the car or on your keys, or for your phone. Heard again after
  10 minutes away (`away_after`), and after dark, it turns the light on.
- **[ESPectre](https://esphome.io/components/espectre/) says whether anything is moving**, from how bodies disturb Wi-Fi's
  signals. It can't tell who, or a person from a branch, so it only holds the light on once Bluetooth has lit it.

ESPectre needs Wi-Fi, and ESPHome allows Wi-Fi beside Thread only on the border router. So this light is on Wi-Fi: it
leaves the mesh and doesn't relay for the others. Try it on a light the run doesn't depend on.

1. **Find the tag's identity.** An iBeacon tag has a UUID, in its app. A phone changes its Bluetooth address, so it needs
   its identity resolving key (`irk`). A plain tag may have a fixed address (`mac_address`). The light's file has a line
   for each. Put it in `secrets.yaml` as `arrival_beacon`.
2. **Place the light, then restart it** and keep still for about 10 s while ESPectre calibrates. About 3 to 8 m from the
   Wi-Fi access point is a good start.
3. **Check Sensing quality.** ESPectre wants about 70 %. Bluetooth takes time from it: a longer `ble_window` hears the tag
   sooner and senses worse.
4. **Check Tag 1 signal** from the drive and from indoors. If the tag fades in and out while you're at home, raise
   `away_after`. If it's heard from too far off, set `min_rssi`.
5. **Test by day** with Only after dark off: wait 10 minutes after a restart, take the tag out of range for longer than
   `away_after`, and come back.

Bluetooth tags can be copied, so use this for lights, not for locks or alarms.

## Power cap

A sealed spotlight head stays near 2 W (`max_watts`); the eave lights and house numbers cap at 80 % of their supply.

- **Pixels, RGBW ring, eave lights, house numbers:** ESPHome has no power limit for addressable LEDs, so
  `power_cap.h` works out the draw from each new setting. If it's over the cap, it turns the brightness down, and
  Home Assistant shows the lower brightness.
  - RGBW: warm white alone reaches full brightness (about 1.5 W). Full RGB plus white stops at about 68%.
  - Five pixels: full white stops at about 87%.
  - With an effect running, it assumes every channel is at full.
  - `channel_watts` is an estimate (one colour on every LED at full). Measure it on the bench and correct it.
- **WW ring:** set `ww_max_power` to 2 W divided by your ring's watts. A 2 W ring stays at 100%.
- **Grow shelf:** each level's `max_power` is the planner's cap: below 100% only when no GST supply covers the level at
  80%.
- **Closet light:** `max_power` caps the strip at the boost module's 3 W. The battery planner works it out; it's 100%
  up to about 380 mm of 8 W/m strip.
- **Parking guide:** `max_watts` caps the strip at 6 W, inside the board's 2 A regulator, and the guide runs at 50 %.
  At most the whole bar is lit in one colour, about 1.5 W at that brightness.

## Wiring the configs expect

- XIAO pad **D0** to the 74HCT125 on the driver board. Change `signal_pin` if you use another pad.
  - Pixels and RGBW: one gate drives the data line, through 330 ohm.
  - WW: the spare gate drives the TN0702's gate, through 100 ohm, with 10 k from the gate to ground.
- Grow shelf: XIAO pads **D3, D8, D9** (and **D10** for a fourth level) through the board's J4 to the shelf's own
  driver: a 74HCT125 and a logic-level MOSFET per level, at 2 kHz PWM.
- Closet light, on its own stripboard: **D0** the battery divider (two 1 MΩ), **D1** the door contact to GND with a
  1 MΩ pull-up to 3V3 (it wakes the XIAO, so it must be one of GPIO0 to 7), **D2** the gate of the MOSFET that switches
  the boost module, **D3** the strip's MOSFET at 2 kHz PWM. The cell is on the XIAO's BAT pads.
- Parking guide, on the V2 board: **D0** the strip through the board's level shifter and J2. On J4, **D8** the
  sensor's trigger, **D9** its echo, **D10** the stop button to GND (the internal pull-up), and the sensor's 3V3 and
  GND. The sensor must run at 3.3 V (RCWL-1601 or HC-SR04P), so its echo is safe for the XIAO.
- Solar stake, on its own stripboard: **D0** the cell's divider (two 1 MΩ), **D1** the panel's divider (1 MΩ over
  220 kΩ), **D2** the gate of the light's MOSFET, with a 100 k pull-down (it's held high through deep sleep, so it must
  be one of GPIO0 to 7). The cell is on the XIAO's BAT pads and the CN3791 charger's BAT terminals.
- Workshop light, on its own stripboard: **D0** the pack's divider (1 MΩ over 220 kΩ), **D1** the heat sink's 10 k NTC,
  fed through 10 kΩ from **D5** only while it's read, **D2** the button to GND with a 1 MΩ pull-up and 100 nF (it wakes
  the XIAO, so it must be one of GPIO0 to 7), **D3** the strip's MOSFET (Q2) at 20 kHz PWM, **D4** the MOSFET (Q1) that
  switches the boost module's ground. The XIAO runs from an MP1584 buck off the pack.
- Hardscape light, on the V2 board: **D3** and **D8** on J4 drive the two zones' MOSFET modules' PWM inputs at 1 kHz.
  The zones' current goes through the modules, not the board.
- Under-cabinet light, on the V2 board: **D3** and **D8** on J4 drive the warm and cool whites' MOSFET modules at
  2 kHz, **D9** the button to GND (the internal pull-up).
- Desk lamp, on its own stripboard: **D8** and **D9** the warm and cool whites' IRLB8721s at 20 kHz, each through
  100 Ω with a 10 kΩ pull-down; the encoder's A and B on **D0** and **D1** and its push on **D2**, to GND on the
  internal pull-ups.
- Hall light, on the V2 board: **D0** the chain through J2, as the step light; on J4, **D8** the far end's LD2410C OUT
  and **D9** the near end's, both radars on J4's V5 and GND.
- Tree downlight, on the V2 board in its head: **D0** the rings through the level shifter, as Spotlight V2.
- Post caps, on the V2 board in the eave lights' box: **D0** the bullet chain through the level shifter and J2, as the
  eave lights.
- Wall wash, on the V2 board in the eave lights' box with JP1 at 5 V: **D0** the rings through the level shifter and
  J2, and up a 3-core cable to the head.
- Power box, on the V2 board: on J4, **D4** (SDA) and **D5** (SCL) to the INA226 (0x40) and the ADS1115 (0x48), each
  run's 47k / 10k divider into the ADS1115's A0 to A3; **D1** the box's 10 k NTC from the board.
- Flashlight, on its own stripboard: **D0** the cell's divider (two 1 MΩ), **D1** the LED's 10 k NTC, fed through
  10 kΩ from **D5** only while it's read, **D2** the button to GND with a 1 MΩ pull-up (it wakes the XIAO), **D3** the
  IRLB8721's gate through 100 Ω with 100 kΩ to GND, on the AMC7135s' ground, at 15 kHz. The cell is on the XIAO's BAT
  pads, after the charger's protection.
- Can-less retrofit, swapped: **D8** and **D9** to the pads the old module's warm and cool PWM pins were on, the
  XIAO's 3V3 or 5V pin to the module's supply.
- `base.yaml` sets the XIAO's antenna switch (GPIO3 and GPIO14). Leave those pins free.

## What's been tested

- With ESPHome 2026.11.0, all three spotlight light types pass `esphome config`, and three builds compile cleanly: the
  pixel border router, an RGBW light and a WW light.
- A pixel spotlight has run as the border router, and a seven-bullet V2 test light over Thread through it.
- With ESPHome 2026.11.2, every file here passes `esphome config`, and so does `house-numbers.yaml` with the street and
  backlight partitions from its comment added. The eave lights and house numbers haven't been compiled or run on
  hardware yet.
- The grow shelf's `grow-shelf.yaml` passes `esphome config` on ESPHome 2026.8.2, with `min_version` and OTA
  `encryption` taken out of a scratch copy for that older version (2026-12-07). It hasn't been checked on 2026.11,
  compiled or run on hardware yet.
- The closet light's `closet-light.yaml` passes `esphome config` on ESPHome 2026.8.2 the same way (2026-12-07). It
  hasn't been checked on 2026.11, compiled or run on hardware, and its sleep and wake timing is untried.
- The parking guide's `parking-guide.yaml` passes `esphome config` and compiles on ESPHome 2026.8.2, the same way
  (2026-12-07). It hasn't been checked on 2026.11 or run on hardware, and the sensor hasn't been tried on a car.
- The solar stake's `solar-stake.yaml` passes `esphome config` and compiles on ESPHome 2026.8.2, the same way
  (2026-12-07). It hasn't been checked on 2026.11 or run on hardware: the light's pin held through deep sleep, the
  wake-up timing and the dusk threshold are untried. `tools/check_parity.py` compiles its `step()` on the desktop and
  checks it against the model's.
- The workshop light's `workshop-light.yaml` and the hardscape light's `hardscape-light.yaml` pass `esphome config` on
  ESPHome 2026.8.2, the same way (2026-12-08). Neither has been compiled, checked on 2026.11 or run on hardware: the
  button's wake-up, the NTC and the heat cap, and the evening schedule are untried. `tools/check_parity.py` compiles
  the workshop light's `cap()` on the desktop and checks it against the model's.
- The step light's `step-light.yaml` passes `esphome config` on ESPHome 2026.8.2, the same way (2026-12-08). It hasn't
  been compiled, checked on 2026.11 or run on hardware: the sensors, the sweep on real step boards and the dark test
  are untried. `tools/check_parity.py` compiles `stairs.h` on the desktop and checks its sweep against the model's.
- The well light's `well-light.yaml`, the paver light's `paver-light.yaml` and the pond light's `pond-light.yaml` pass
  `esphome config` on ESPHome 2026.8.2, the same way (2026-12-08). None has been compiled, checked on 2026.11 or run on
  hardware: the MR16's dimming, the NTC and the heat limit, the template outputs that paint the chain, the schedule and
  the ripple are untried. `tools/check_parity.py` compiles `well.h`'s `cap()` and `glow.h`'s `ripple()` on the
  desktop and checks them against the models'.
- The motion flood's `flood-light.yaml` passes `esphome config` on ESPHome 2026.8.2, the same way (2026-12-08). It
  hasn't been compiled, checked on 2026.11 or run on hardware: the PIR, the LD2410C over its UART, the logic on real
  sensors and the MR16s' dimming are untried. `tools/check_parity.py` compiles `flood.h`'s `step()` on the desktop and
  checks it against the model's.
- The under-cabinet light's `cabinet-light.yaml`, the desk lamp's `desk-lamp.yaml` and the hall light's
  `hall-light.yaml` pass `esphome config` on ESPHome 2026.8.2, the same way (2026-12-08); so does `step-light.yaml`
  with the names `stairs.yaml` now takes. None has been compiled, checked on 2026.11 or run on hardware: the button,
  the encoder, the CCT dimming and the radars' OUT pins are untried. `tools/check_parity.py` checks their defaults and
  pins against the models'.
- The can-less retrofit's `canless-tuya.yaml` and `canless-c6.yaml` pass `esphome config` on ESPHome 2026.8.2, the
  same way (2026-12-08). Neither has been compiled or flashed onto a downlight.
- The tree downlight's `tree-downlight.yaml` and the flashlight's `flashlight.yaml`, `blacklight.yaml` and
  `cure-light.yaml` pass `esphome config` on ESPHome 2026.8.2, the same way (2026-12-08). The power box's
  `power-box.yaml` needs 2026.11 for the border router, so on 2026.8.2 it passed with `thread.yaml` in its place. None
  has been compiled, checked on 2026.11 or run on hardware: the Breeze effect on real rings, the INA226, the ADS1115
  and the fuse sensors, the flashlight's button, AMC7135s and cure timer are untried. `tools/check_parity.py` compiles
  `moonlight.h`'s `breeze()` on the desktop and checks it against the model's; the flashlight's cap is `workshop.h`'s,
  which it already checks.
- The post caps' `post-caps.yaml` and the wall wash's `wall-wash.yaml` pass `esphome config` on ESPHome 2026.8.2, the
  same way (2026-12-09). Neither has been compiled, checked on 2026.11 or run on hardware: the Procession on real
  bullets and the rings in a shallow head are untried. `tools/check_parity.py` compiles `postcap.h`'s `procession()`
  on the desktop and checks it against the model's.
- The presence test's `spotlight-v2-presence.yaml` passes `esphome config` on ESPHome 2026.12.2 (2026-12-27); it compiled
  before `web.yaml` was added. The same packages have run on a seven-bullet V2 test board indoors: a computer
  advertising a service UUID in place of a tag lit it within about a second of arriving after dark, and it went off
  after Stays on for. Sensing quality averaged 67 % (55 to 76 %) beside the Bluetooth scan, just under the 70 % ESPectre
  wants, so Movement drops to unknown for a second or two at a time. It does switch on with people about, though how
  often it's a false alarm hasn't been measured. A phone is heard by its key from the floor above, at about -83 dBm. A
  phone's arrival, movement holding the light on, a real tag and a sealed head outdoors are untried. Every other file here passes `esphome config` on 2026.12.2 too.

WLED doesn't support Thread, so these are ESPHome lights only. Each light runs its effects on its own, so lights don't
animate in step with each other.
