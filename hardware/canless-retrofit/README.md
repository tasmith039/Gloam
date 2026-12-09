# Can-less retrofit

Shop-bought can-less downlights, run on ESPHome so Home Assistant sees them with the rest of the lights, without a
cloud. There's nothing to print: the downlight stays as it is, and only its firmware changes, or its radio module.

- **A Tuya one** whose module is a Beken BK7231N or BK7231T (a CB2S, CB2L, CBU, WB2L, WB2S and the like) is
  reflashed in place, over the air with tuya-cloudcutter where its firmware allows, or over serial. A BK7231 has Wi-Fi
  and no Thread, so it stays on Wi-Fi.
- **A Bluetooth-only one**, or one on a chip ESPHome doesn't run on, has its module taken out and a Seeed XIAO
  ESP32-C6 wired to its pads in its place, driving the driver's two PWM inputs. It joins the Thread mesh as every other
  Gloam light does.

Either way, Home Assistant sees one light with brightness and colour temperature between the downlight's two whites,
and the wall switch still turns it on with Home Assistant down.

**Status:** concept, written 2026-12-08. Both firmware files pass `esphome config` (2026.8, with `min_version` taken
out for the check). Neither has been compiled or flashed onto a downlight, and the swap hasn't been tried.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [Can-less retrofit: guide](out/canless_guide.html) | Which route a downlight takes, by its module; reading a Tuya light's pins; flashing it over the air or over serial; the swap, step by step, with what to check first; the parts. A tick box per step. | `out/canless_guide.html` |

## The firmware

It's in the repository's [`firmware/`](../../firmware/README.md) folder:

| File | What it is |
| --- | --- |
| `packages/canless.yaml` | The light: a `cwww` light on two outputs the device file makes, `canless_warm` and `canless_cool`, with constant brightness (the two whites always add up to one's worth, so the driver isn't overdriven), a 600 ms transition, and `RESTORE_DEFAULT_ON`, so it comes back on with the wall switch. |
| `canless-tuya.yaml` | A Tuya BK7231N: `bk72xx` on `generic-bk7231n-qfn32-tuya`, `libretiny_pwm` outputs at 1 kHz on P26 (warm) and P24 (cool), Wi-Fi, the API with its key, OTA with the API key as its password, the Wi-Fi signal and a restart button. It stands alone, without `base.yaml`, which is the XIAO ESP32-C6's. |
| `canless-c6.yaml` | The swap: `base.yaml` and `thread.yaml`, `ledc` outputs at 1 kHz on D8 (warm) and D9 (cool). |

The pins in `canless-tuya.yaml` are only where many CB2L-based lights have them: each Tuya light keeps its own pin map
in its flash, and the guide says how to read it (tuya-cloudcutter's profile for the light, or ltchiptool's UPK2ESPHome
plugin on a flash dump). For a BK7231T, change the board to `generic-bk7231t-qfn32-tuya`.

Some downlights take brightness on one PWM pin and the colour on the other, not a warm and a cool white. For those,
swap the `cwww` light in `packages/canless.yaml` for ESPHome's `color_temperature` platform.

## Safety

The driver box holds mains. Every step is done unplugged, apart from measuring the module's supply for the swap, and
that only for someone who can work safely near live mains. A downlight whose module supply can't give about 100 mA
isn't a good one to swap: an ESP32-C6 on Thread draws far more than a Bluetooth module.

## What you need

`bom.csv`, also in `out/bom.md`: a 3.3 V USB serial adapter and fine wire to reflash over serial; a XIAO ESP32-C6, fine
wire, polyimide tape and heat-shrink to swap.

## Files

| File | What it is |
| --- | --- |
| `build_guide.py` | Writes the guide and `out/bom.md`. It reads the Tuya file's default pins and PWM frequency from `firmware/canless-tuya.yaml`, so the page says what the file does. It borrows the eave lights' guide for its styles and helpers. Run it with `../../.venv/bin/python build_guide.py`. |
| `bom.csv` | The parts, for each route. |
| `out/` | The guide and `bom.md`, generated. |

## Still to decide

- **Which downlights.** None has been tried. Lights sold under the same name change modules between batches, so a
  list of good ones would go stale; the guide goes by the module's label instead.
- **Other Tuya chips.** Newer Tuya lights have other chips (BK7238, LN882H, BL602 and more). LibreTiny is adding some;
  until ESPHome runs on one, it's the swap.
- **Grouping.** A room of downlights could be one light in Home Assistant, or in ESPHome over Thread with a group of
  their own. Not yet decided which.
