# Landscape Spotlight V2: control board, rev A

The board inside the V2 spotlight ([`hardware/spotlight-v2`](../../hardware/spotlight-v2/README.md)).
It is a hexagon 74 mm across the flats that stands across the light's tube on the cartridge's four M3 rods. All the
parts are through-hole, so it can be soldered by hand. Designed in [tscircuit](https://tscircuit.com).

**One board for every style of light.** It has footprints for the bullet pixels, the WS2812B rings and a switched
MR16, and you fit only the parts your light needs. See [What to fit](#what-to-fit).

**Status (2026-12-08):** rev A is laid out and routed, and ten boards were ordered from JLCPCB on 2026-12-07. It
includes the switched output for an MR16 and a breakout of spare pins, an I²C bus and power rails for adding parts
later. It has been through a [design review](#design-review) for common PCB flaws. On 2026-12-07 the silkscreen
gained each part's value, a pin table, the project's name with a QR code to this repository, a date, and a place for
JLCPCB's order number (see [On the silkscreen](#on-the-silkscreen)); no copper moved. The boards on order have that
silkscreen. None is built yet.

**3D board and build guide:** [Spotlight V2 board](out/board_viewer.html). It shows the board in
3D, built up one step at a time with the holes for each step ringed, plus the parts list. Pick bullets, rings or MR16
under the picture, and it shows only that light's parts and steps. Made by `npm run page` from
`scripts/board-page.html`, as `out/board_viewer.html`.

**Schematic:** [Spotlight V2 board: schematic](out/schematic.html), drawn by hand block
by block, and [the same with each signal traced](out/schematic_signals.html). `npm run schematic`
writes both (`out/schematic.html`, `out/schematic_signals.html`) from `scripts/schematic-page.ts`, and fails if any pin
in the drawing isn't in the same net as on the board.

**Signal paths:** [Spotlight V2 board: signal paths](out/signal_flow.html).
`out/signal_flow.html` is the same board with one signal lit at a time: 12 V in, 5 V, the lights' supply, LED
data, the MR16 switch, the NTC, the breakout and ground. Each one's copper shows on both faces, with dots moving the way
it flows, hop by hop, and the parts it touches stay solid while the rest fade. Made by `npm run signals` from
`scripts/signal-page.html`, after `npm run page`.

| Front (faces the lights) | Back (faces the cable gland) |
| --- | --- |
| ![Front](out/pcb-top.png) | ![Back](out/pcb-bottom.png) |

The back render is drawn from the front, so its text reads mirrored. Ground is poured over the whole back.

## Circuit

```
12 V DC in, either way round (J1, back face)
  -> F1 polyfuse -> D5 bidirectional TVS -> D1-D4 Schottky bridge -> C1 470 uF -> V12
V12 -> U1 (TRACO TSR 2-2450N, 5 V, 2 A) -> V5
V5 -> D6 -> the XIAO's 5 V pin (so USB can't back-feed the 5 V rail while you flash it)
JP1 picks the lights' supply: 1-2 = 12 V (bullets), 2-3 = 5 V (rings) -> LED_V, C3 330 uF -> J2
XIAO D0 (3.3 V) -> U2 74HCT125 gate 1 (5 V) -> R1 680 R -> J2 DATA
  D7 (BAT43) from U2's side of R1 to V5: if a 12 V wire touches DATA, the current goes into the 5 V rail, not U2
XIAO D2 -> U2 gate 2 (R4 10k holds it low) -> R3 100 R -> Q1 IRLZ44N -> J2 SW-   (the MR16 switch)
  R5 100k from gate 2's output to GND holds Q1 off if U2 is unpowered or out of its socket
3V3 -> R2 10k -> D1 (ADC) -> J3 -> 10k NTC on the aluminium cup -> GND; C4 filters
J4 breakout: XIAO D3-D10, 3V3 (the XIAO's own), I2C (D4 = SDA, D5 = SCL), GND, V5 and V12 on a 2.54 mm grid
```

An MR16 goes across J2's LED+ and SW-, so Q1 switches its negative side. U2's last two gates have their inputs
grounded and their outputs switched off.

## What to fit

The board is the same for every light. Fit the parts in your light's column and leave the rest of the holes empty.

| Part | Bullets (12 V pixels) | Rings (5 V WS2812B) | MR16, switched |
| --- | --- | --- | --- |
| J1 and its plug, F1, D1–D4, C1 | Yes | Yes | Yes |
| U1, the 5 V regulator | R-78E5.0-1.0 (1 A) | TSR 2-2450N (2 A) | R-78E5.0-1.0 (1 A) |
| D6, U3 (XIAO and its headers), U2, C2, R4 | Yes | Yes | Yes |
| R1 and D7, the data resistor and its clamp | Yes | Yes | No |
| JP1 | Wire link, 1–2 | Wire link, 2–3 | Wire link, 1–2 |
| C3, 330 µF on the lights' feed | Optional | Yes | No |
| J2 | 3-pole block in positions 1–3 | 3-pole block in positions 1–3 | 2-pole block in positions 3–4 |
| Q1, R3 and R5, the MR16 switch | No | No | Yes |
| D5, the TVS | Optional | Optional | Optional |
| J3, R2 and C4, the NTC | Optional | Optional | Optional |
| J4, the breakout | No | No | No |

- **U1:** only the rings need the 2 A TSR 2-2450N. With the bullets or an MR16, the 5 V rail only feeds the XIAO and
  U2, and the 1 A R-78E5.0-1.0 has plenty to spare. Both fit the same holes. The TSR 2-2450N is the newer version
  of the TSR 2-2450 (same pinout, pitch and 2 A, about half the price), and the older one fits too. The N's case is
  14 mm long, so U1 sits 2.5 mm further right than it first did: the case clears header pins in all of J4's holes by
  about 1.3 mm.
- **JP1:** a wire link in the right pair of holes does the job. Fit the 3-pin header and a shunt instead if you might
  swap the lights later.
- **R4** stays in every build. It holds U2's gate 2 input low, so that gate's output is off while the XIAO boots, and
  so the input never floats when nothing drives it.
- **D5** is cheap surge protection for the input. It's worth fitting on a long run.
- **The NTC** lets the firmware dim the lights when the head gets hot. Without it, rely on the fixed power cap.
- **A plain 12 V LED** (a single-colour ring or strip) uses the MR16 column. It can dim, because Q1 can switch fast
  enough for PWM.
- **An MR16 that's on whenever the 12 V is** doesn't need the board at all. Join the bulb's socket leads to the cable
  with a WAGO, as on V1.
- **J4** is holes only, for parts you add later. See [Breakout for extra parts](#breakout-for-extra-parts).

## Before you power it

**Set JP1 for the lights you have.** 1-2 sends 12 V to J2 for the bullet pixels or an MR16, and 2-3 sends 5 V for
the WS2812B rings. With 1-2 linked, rings on J2 get 12 V and burn out. The silkscreen names each pin (12V, LED,
5V) and has a little table of which supply each light wants.

**12 V DC only.** The bridge takes either polarity, but not AC. A 12 V AC landscape transformer peaks at 17 V, and
higher when lightly loaded. That's at or past D5's 17.1 V standoff, so the TVS would conduct on every cycle and
overheat. The back face says
"12V DC IN".

**Power budget.** Three parts set the limit: U1 gives 2 A at 5 V, F1 holds 0.75 A at 12 V, and the 1N5819 bridge
diodes are 1 A parts. That's about 7 W for the lights, which is also about what the head can shed (see the V2
README's Heat section). The seven bullets draw about 2 W. Cap the rings at about 1.2 A in firmware. Keep an MR16 to
5 W or less: that's about 0.45 A, and F1 holds less than its 0.75 A when it's warm.

**Fuse each cable run at the supply.** F1 protects the board, and it resets itself, so a fault never means opening
the sealed head to change a fuse. It can't protect the cable, though: a short in the buried cable is between the
supply and F1. So fit a fuse at the supply end of each run, in a weatherproof inline blade fuse holder (ATO or mini
size), rated below what the run's wire can carry and above what its lights draw. Each light draws up to about 0.6 A,
so five lights on 16 AWG landscape cable take a 5 A fuse. Don't put a blade fuse on the board instead of F1: mini
blade fuses start at 2 A, more than the bridge's 1 A diodes can take, and changing one means opening the light.

## Parts

| Ref | Part | Notes |
| --- | --- | --- |
| J1 | Phoenix MSTBVA 2,5/2-G-5,08 (1755736), vertical header, and MSTB 2,5/2-ST-5,08 (1757019) plug | 12 V in. Fits on the **back** face. The plug's wires come out toward the gland. |
| F1 | Bourns MF-R075 | Resettable fuse: 0.75 A hold, 1.5 A trip |
| D5 | P6KE20CA | Bidirectional TVS, so either polarity works |
| D1–D4, D6 | 1N5819 | 1 A, 40 V Schottky. Any maker's through-hole one in DO-41 fits; not the SMD 1N5819W or 1N5819HW. |
| C1 | 470 µF 25 V, 10 × 12.5 mm, 5 mm lead pitch | e.g. Panasonic EEU-FR1E471 |
| C3 | 330 µF 25 V, 8 × 11.5 mm, 3.5 mm lead pitch | e.g. Panasonic EEU-FR1E331 |
| C2, C4 | 100 nF ceramic, 5 or 5.08 mm lead pitch | e.g. TDK FG28X7R1H104KNT06, or KEMET C322C104K5R5TA at about four times the price (not the KEMET C320, which has 2.54 mm leads) |
| R1 | 680 Ω, 0.6 W metal film, 0207 size (e.g. Vishay MBB 0207) | In series with the data line. It also limits the current if 12 V reaches DATA, and takes 0.21 W while it does, so not a 1/4 W part. |
| D7 | Vishay BAT43-TAP, DO-35 glass | Schottky clamp from the data line to 5 V. Bullets and rings. (Not the XIAO's D7 pin.) Any 30 V, 200 mA small-signal Schottky in DO-34 or DO-35 fits: the BAT85 was the first pick, but it's end of life. |
| R2 | 10 kΩ, 1/4 W, 1 % | NTC divider |
| U1 | TRACO TSR 2-2450N (rings) or RECOM R-78E5.0-1.0 (bullets, MR16) | 7805 pinout. 2 A or 1 A at 5 V. |
| U2 | SN74HCT125N | DIP-14. A socket is fine: there's room. |
| U3 | Seeed XIAO ESP32-C6, 2 × 7-pin female headers (2.54 mm, 8.5 mm tall, e.g. Sullins PPTC071LFBN-RC) | USB-C toward the top of the light. The XIAO comes with its two male headers. |
| R4 | 10 kΩ, 1/4 W | Holds U2's gate 2 input low |
| JP1 | A wire link, or a 3-pin 2.54 mm male header and a shunt | |
| J2 | Phoenix MKDS 1,5/3-5,08 (pixel lights) or MKDS 1,5/2-5,08 (MR16) | Four positions: GND, DATA, LED+, SW-. The 3-pole block goes in 1–3, the 2-pole in 3–4. |
| Q1 | Infineon IRLZ44NPBF, TO-220 | Logic-level MOSFET, 55 V. Lies flat, metal tab up. MR16 only. |
| R3 | 100 Ω, 1/4 W | Q1's gate resistor. MR16 only. |
| R5 | 100 kΩ, 1/4 W | Holds Q1's gate low when U2 isn't driving it. MR16 only. |
| J3 | JST B2B-XH-A, XHP-2 housing, 2 × SXH-001T-P0.6 crimps | A 10k NTC on the cup: Adafruit 372 (B 3950, 18 in leads) or Molex 215274-3607 (B 3964, 100 mm cable, so extend it). Set the firmware's B constant to match. |

The FPC antenna (Molex 146153-0100 in the V2 head) plugs into the XIAO's U.FL socket. It's listed with the light's
parts, not here.

### Buying the parts

`bom.csv` lists every part with its maker's part number, the lights it goes in and how many each board takes.
`npm run bom` turns it into a parts list for DigiKey and one for Mouser, for however many boards of each light you're
building:

```bash
npm run bom -- bullets=2 rings=1 mr16=0
```

The files are named for the boards, so that makes `out/bom-2-bullets-1-rings-digikey.csv` and
`out/bom-2-bullets-1-rings-mouser.csv`. Lists for one bullet light and one ring light are already there:
`out/bom-1-bullets-*.csv` and `out/bom-1-rings-*.csv`.

- **DigiKey:** upload the `-digikey.csv` file to a list in BOM Manager, then add the list to the cart.
- **Mouser:** upload the `-mouser.csv` file with the BOM Tool. Mouser doesn't sell two of DigiKey's parts, so its
  list swaps them: ST's 1N5819 for MCC's 1N5819-TP (the same part), and a Molex 215274-3607 NTC for the Adafruit 372.
  The Molex NTC's cable is 100 mm, a little short of J3, so splice about 100 mm of 26–24 AWG wire onto it, sleeve the
  joints, and crimp the XH contacts onto the new wire. Its B constant is 3964, not 3950.

Both match each line on the maker's part number, so most lines have no DigiKey or Mouser part number of their own.
The few that do were checked against the listing. The NTC (with J3, R2 and C4) and D5 are in by default: add `ntc=0`
or `tvs=0` to leave them out. `socket=1` adds a DIP socket for U2, and `jumper=1` adds a header and shunt for JP1 in
place of a wire link. The crimps come with four spares per order. `npm run bom` also checks that `bom.csv` and the
board list the same parts.

The part numbers were checked on 2026-12-04: each is in production, and each fits its holes. If one is out of stock,
`bom.csv`'s notes say what else fits. D7 is a BAT43 because the BAT85 it was drawn for has reached end of life.

## Building it

Fit only the parts your light needs (see [What to fit](#what-to-fit)).

1. Fit the lowest parts first: R1–R5, C2, C4, the diodes, then U2 or its socket. Each resistor's and capacitor's
   value is printed after its name ("R4 10k", "C2 100n"): R4 and R5 sit close together and are 10k and 100k.
2. **Diodes:** put each diode's band at the bar on the silkscreen. D1–D4 have their bars on the right. D6's bar is at
   its top, toward the XIAO. D7, the small glass one under R1, has its bar on the right. Bend its leads a little way
   from the body: the glass cracks if they're bent right at it.
3. **Polarity:** the electrolytics' + leads go in the square pads, next to the + on the silkscreen. U2's pin 1 is
   the square pad at the notch end.
4. Then fit JP1 (or its wire link), the XIAO headers, J3, C1, C3, U1, F1 and J2.
5. **Q1 (MR16 only)** lies flat over its outline, metal tab up. Bend its legs down 90° about 3.5 mm from the body,
   so they drop into the holes marked G, D, S.
6. **J1 goes on the back.** Push it through from the back face and solder it on the front.
7. Push the XIAO in with its USB-C toward the top edge (the end with the breakout's rows of holes).
8. **J2:** a 3-pole block goes in positions 1–3 (GND, DATA, LED+), and an MR16's 2-pole block in 3–4 (LED+, SW-).
   Wire J2 before you fit the divider. Its screws face the divider and its wire entries face the XIAO. The
   lights' wires and the NTC lead go up through the divider's wire hole, right above J2.

Check it before you fit the XIAO:

1. Put 12 V on J1, either way round.
2. C1 should read about 11.2 V. That's 12 V less the two bridge diodes.
3. U1's output should read 5.0 V.
4. The XIAO socket's 5 V pin should read about 4.7 V (5 V less D6).

## Firmware notes

The firmware is ESPHome.

| XIAO pin | GPIO | Use |
| --- | --- | --- |
| D0 | GPIO0 | LED data, through U2 |
| D1 | GPIO1 | NTC (ADC1) |
| D2 | GPIO2 | The MR16 switch, through U2 and Q1. High turns it on. |

The same table is printed on the back, behind the XIAO.

For an MR16, use a `gpio` output and a `binary` light: many LED MR16s flicker or ignore dimming on DC. For a plain
12 V LED, use a `ledc` output and a `monochromatic` light to dim it.

The V2 head uses an external antenna, so the XIAO ESP32-C6's RF switch has to be set at boot:

- GPIO3 low turns the switch on.
- GPIO14 high selects the U.FL socket.

Check both against Seeed's wiki before you rely on them.

## Breakout for extra parts

J4, above the XIAO, is 36 plated holes on a 2.54 mm grid for adding parts later, such as a sensor, a button, a relay
board or a second LED feed. Of the lights so far, only the grow light shelf uses it: D3, D8, D9, D10, 5V and GND go
to its four-channel MOSFET driver. Seen from the front, with the top of the light up:

```
 5V   5V   5V    5V | 12V    12V  12V  12V     <- top edge of the board
GND  GND  GND  GND  GND  GND  GND  GND
SDA  SDA  SDA   SDA | SCL    SCL  SCL  SCL     <- the I²C bus
3V3  3V3  3V3  3V3  3V3  3V3  3V3  3V3
 D3   D4   D5   D6   D7   D8   D9  D10         <- toward the XIAO
```

The 5 V and 12 V holes sit next to ground only. A slip there shorts them to ground, which F1 or U1's current limit
survives, instead of into the 3.3 V rail or a signal, which the XIAO wouldn't. The back is labelled too, with the
GPIO numbers under the pins.

| Hole | GPIO | Also |
| --- | --- | --- |
| D3 | GPIO21 | |
| D4 | GPIO22 | I²C SDA: the same signal as the three SDA holes |
| D5 | GPIO23 | I²C SCL: the same signal as the three SCL holes |
| D6 | GPIO16 | UART TX. It sends the boot log, so it toggles at power-up. |
| D7 | GPIO17 | UART RX |
| D8 | GPIO19 | SPI SCK |
| D9 | GPIO20 | SPI MISO |
| D10 | GPIO18 | SPI MOSI |

### Several parts on one pin

Some parts share pins and are picked out by an address, so you can hang several on the same wires.

- **I²C** (most small sensors: temperature and humidity, light level, displays, port expanders) shares SDA and SCL.
  The bus row gives four parts their own holes without splicing: three on the SDA and SCL holes, and one on D4 and
  D5. Each part also takes a 3.3 V hole and a ground hole. Two of the same sensor usually come with the same
  address and clash; many have a pin or jumper that changes it. Keep I²C wires short, well under a metre, so keep
  these parts in or right next to the light.
- **I²C pull-ups:** the bus needs one pull-up resistor on SDA and one on SCL, to 3.3 V. Most sensor boards have them
  already. If yours doesn't, stand a 4.7 kΩ resistor upright between an SDA hole and the 3.3 V hole right below it,
  and another between an SCL hole and the 3.3 V hole below that.
- **1-Wire** (DS18B20 temperature probes) works on any spare pin, D3 for example. Each probe has its own ID, so
  several can share the pin. They need one 4.7 kΩ pull-up to 3.3 V: stand it between D3 and the 3.3 V hole right
  above it. 1-Wire copes with long cables, so it suits probes outside the head. Join the probes' wires in a chain or
  at a splice, since there's one D3 hole.

### Limits

- **3.3 V only.** Every signal pin is 3.3 V. Never put 5 V or 12 V on one.
- **No analog inputs.** The ESP32-C6's ADC is on GPIO0–6, and none of these are. If you leave out the NTC, J3's
  pin 1 is D1 (GPIO1), an ADC input. Leave R2 out too, or it pulls D1 up to 3.3 V.
- **None are strapping pins,** so a part that pulls one high or low at power-up won't stop the XIAO booting.
- **3V3** comes from the XIAO's own regulator, which also runs its radio. Keep what you add to about 100 mA.
- **5V** comes from U1. With the bullets or an MR16, about 0.7 A of U1's 1 A is spare. With the rings, it comes out
  of the same 2 A as the LEDs.
- **12V** is the input after F1 and the bridge, so about 11.2 V. It shares F1's 0.75 A with the lights.
- **Everything counts toward the power budget.** The head sheds about 7 W in all (see [Power budget](#before-you-power-it)).
- **Height:** there's 17 mm between the board and the divider. A straight header with Dupont leads stands about
  22 mm, so it won't fit inside the light. Solder wires or the part's own leads straight into the holes, and keep
  headers for the bench.

In ESPHome, the I²C bus and a 1-Wire bus on D3 look like this:

```yaml
i2c:
  sda: GPIO22
  scl: GPIO23
  scan: true          # logs the address of every part it finds

one_wire:
  - platform: gpio
    pin: GPIO21
```

## On the silkscreen

**Front:** each part's name, with the value after it for the resistors and capacitors; the terminal blocks' and the
breakout's pins; JP1's pins and which supply each light wants; U1's IN and OUT; the diodes' bands, the electrolytics'
"+", and which way round the XIAO and Q1 go.

**Back:**

- The title and its date, "SPOTLIGHT V2 rev A" and "2026-12", down the left edge. Change `DATE` in `index.tsx` with
  the rev.
- The XIAO pins the board uses and their GPIO numbers, behind the XIAO, and the breakout's GPIO numbers.
- "GLOAM", the repository's address, and a QR code to it, behind the bridge diodes. The code is 12.2 mm square: 25 ×
  25 squares of 0.42 mm with a 2-square quiet zone, which is as big as fits between the pads there. Its light squares
  are printed and its dark ones left as bare mask, so it reads dark on light like any other code. It holds the address
  in capitals (`HTTPS://GITHUB.COM/TASMITH039/GLOAM`), which a QR code stores in fewer bits than lower case; GitHub
  ignores the case. `lib/qr.tsx` draws it with the `qrcode` package.
- `JLCJLCJLCJLC`, where JLCPCB prints its order number (see [Ordering](#ordering)).

**What's unproven:** the QR code reads back from a render of the Gerber, as seen from behind, even blurred to about
what a print does to its edges. Nobody has scanned one off a real board yet, and 0.42 mm squares are small for
silkscreen. If it won't scan, it costs nothing but space: the address is printed beside it.

## Ordering

Upload `out/spotlight-v2-gerbers.zip` to JLCPCB (or any fab that reads KiCad-named Gerbers). The board specs:

- 2 layers, 1.6 mm thick
- 85.1 × 74.0 mm
- Smallest hole: 0.4 mm (the vias)
- Thinnest trace: 0.3 mm. Power traces are 0.8 mm.
- Clearance: at least 0.25 mm
- Silkscreen: characters 0.84 mm tall, lines 0.15 mm wide

The board is well inside JLCPCB's standard rules, and the default options are fine, but one. Set **Remove Order
Number** to **Specify a location**: JLCPCB then prints its order number over the `JLCJLCJLCJLC` on the back, and not
wherever it finds room (which could be among the breakout's labels). The zip holds the nine files the
fab makes the board from: copper, mask and silkscreen for each face, the outline, and the plated and unplated drill
files. The fab layer (part outlines) and the paste layers (empty, as every part is through-hole) stay in `out/gerbers/`.
The Gerbers have been read back with [gerbonara](https://gitlab.com/gerbolyze/gerbonara), and it finds every layer,
both drill files and the outline.

## Files

| Path | What it is |
| --- | --- |
| `index.tsx` | The board: parts, placement, nets, silkscreen |
| `lib/outline.ts` | The hexagon and the rod holes. They match the 3D model's `bore_off(-1.0)` and `ROD_R`. |
| `lib/xiao.tsx` | The XIAO's socket footprint |
| `lib/to220.tsx` | Q1's footprint: a TO-220 laid flat, with its outline |
| `lib/breakout.tsx` | J4, the breakout: its holes, labels on both faces, and the keepouts that keep copper off the labels |
| `lib/silk.ts` | Silkscreen text sizes, and label widths for lining labels up |
| `lib/qr.tsx` | The QR code on the back, drawn in silkscreen strokes and mirrored to read from behind |
| `scripts/build.tsx` | Renders and autoroutes the board, tidies the traces, then writes everything in `out/` |
| `scripts/straighten.ts` | Straightens the autorouter's traces, keeping every clearance, and counts each net's pieces so the build can check none comes apart |
| `scripts/drc.ts` | Runs `@tscircuit/checks`' design rule checks on `out/circuit.json` |
| `scripts/review.ts`, `scripts/silk-text.ts` | The [design review](#design-review)'s checks, on `out/circuit.json` and the Gerbers. `silk-text.ts` lays out silkscreen text exactly as the Gerber writer does. |
| `scripts/board-page.ts`, `scripts/board-page.html` | Make the 3D board and build guide page, `out/board_viewer.html`, from `out/circuit.json`. The 3D parts and the steps are listed in `board-page.ts`. |
| `out/board_viewer.html`, `out/board-face-*.png` | The page, and the two faces it lays over the 3D board |
| `scripts/signal-page.ts`, `scripts/signal-page.html`, `out/signal_flow.html` | The signal-path page: each signal's traces from `out/circuit.json`, on the build guide's 3D board |
| `scripts/signals.ts` | The signals and their hops, shared by the board's and the schematic's signal pages |
| `scripts/schematic-page.ts`, `scripts/schematic-page.html`, `out/schematic.html`, `out/schematic_signals.html` | The hand-laid schematic, checked against `out/circuit.json`, and its signal-path version |
| `scripts/schematic-lib.ts` | The schematic drawing kit (parts, wires, flags, the netlist check, the flow and the page), also used by V1's `pixel_schematic_v1.ts` |
| `out/spotlight-v2-gerbers.zip` | The Gerbers and drill files for the fab. `out/gerbers/` has the same files, plus the fab and paste layers. |
| `out/pcb-top.png`, `out/pcb-bottom.png`, `out/schematic.png` | Renders, with SVGs alongside |
| `out/placement.json` | Each part's position, for the 3D model |
| `bom.csv` | Every part: maker's part number, refs, lights, quantity per board, notes |
| `scripts/bom.ts` | Makes a DigiKey and a Mouser parts list from `bom.csv` for a number of boards, named for them |
| `out/bom-1-bullets-*.csv`, `out/bom-1-rings-*.csv` | The parts lists for one bullet light and one ring light |

```bash
npm install
npm run build   # takes a minute or two: most of it is the autorouter
npm run drc
npm run review  # the design review's checks
npm run page    # the 3D board and build guide, after a build
npm run signals # the signal-path page, after npm run page
npm run schematic # the schematic pages, after npm run page
npm run bom -- bullets=2 rings=1   # parts lists for DigiKey and Mouser
```

The design rule checks report no errors. Of the 34 warnings, 30 are about pins that have no electrical type set.
Three are parts with no courtyard drawn (the XIAO socket, Q1 and the breakout), and one is net labels that overlap in
the schematic. Keepouts hold copper at least 4 mm from each rod's centre, clear of the 7 mm spacers that press on the
board there.

The checker measures a trace against a keepout's bounding box, so it treats the rods' round keepouts as squares. Since
U1 moved (2026-12-06), the trace from U1's OUT up to J4's 5V passes one corner of that square and is flagged, though
it's 0.72 mm clear of the circle. `scripts/drc.ts` measures any such finding again against the real circle and lists
it as a false positive instead of an error.

## Design review

Checked on 2026-12-04 against the flaws that fab and design-for-manufacture guides list most often
([Altium](https://resources.altium.com/p/preventing-top-dfm-errors-your-pcb-design),
[Autodesk](https://www.autodesk.com/products/fusion-360/blog/top-10-manufacturing-mistakes/),
[Siemens](https://blogs.sw.siemens.com/pcbflow/2020/03/16/4-less-obvious-pcb-dfm-violations/),
[JLCPCB](https://jlcpcb.com/blog/common-pcb-design-mistakes)) and against JLCPCB's standard 2-layer limits. The circuit
was also compared with the [QuinLED Dig-Uno](https://quinled.info/quinled-dig-uno/), a popular WLED controller, and
later with the [QuinLED Dig-Next-2](https://quinled.info/dig-next/), the
[Dig-Quad](https://quinled.info/quinled-dig-quad-pre-assembled-v3-1-specifications) and the
[Wasatch Pixels Advanced Eight](https://www.tindie.com/products/k7bbr/advanced-eight-port-led-controller-wpower-distro),
and with Adafruit's advice on [powering](https://learn.adafruit.com/adafruit-neopixel-uberguide/powering-neopixels) and
[level shifting](https://learn.adafruit.com/neopixel-levelshifter/shifting-levels) for NeoPixels.

`npm run review` repeats the board checks on the built board and fails if any check fails. Rev A passes 22 of its
23 checks; the other warns, as below:

| Check | Limit | Rev A |
| --- | --- | --- |
| Annular ring: plated holes, vias | 0.25 mm, 0.15 mm (JLCPCB) | 0.35 mm, 0.20 mm |
| Drilled hole to drilled hole | 0.5 mm | 0.63 mm |
| Copper to board edge | 0.3 mm | 1.4 mm |
| Copper to copper, different nets (pad-pad, trace-pad, trace-trace) | 0.2 mm | 0.44, 0.25, 0.25 mm |
| Vias to other nets' copper | 0.2 mm | 0.26 mm |
| Back ground pour to other nets' copper | 0.2 mm | 0.28 mm |
| Copper clear of the rod spacers | 3.5 mm from each rod's centre | 4.10 mm |
| Trace width for each net's current | IPC-2221, 1 oz copper, 10 °C rise | Every net has margin. The tightest is V5: 0.73 mm carries 1.89 A, for 1.5 A. |
| Acute corners (acid traps) | None sharper than 90° | None |
| Silkscreen character height, line width | 0.8 mm, 0.15 mm ([JLCPCB](https://jlcpcb.com/blog/pcb-silkscreen)) | 0.84 mm, 0.15 mm |
| Silkscreen clear of pads, the edge, outlines and other labels | 0.15 mm, 0.3 mm to the edge, 0.7 mm between labels on one line | Clear |
| Every silkscreen character has a glyph in the font | | Yes |
| The board's own silkscreen drawings (the QR code, the diodes' bands) clear of pads and the edge | 0.15 mm, 0.3 mm | 0.61 mm, 3.99 mm |
| Silkscreen clear of vias (only warns: the mask covers the vias, so silkscreen over one still prints) | 0.15 mm | D1's band crosses the via at (34.08, −5.12) |
| Ground pads joined to the back pour | All | 26 of 26 |

The Gerbers were read back with gerbonara and rendered, and the silkscreen checked by eye on both faces.

A last check before ordering (2026-12-04) went over what the scripts don't:

- **Every pin's net.** A netlist written by hand from the datasheets (XIAO, 74HCT125, the 7805 pinout, IRLZ44N, the
  terminal blocks, the breakout) matches the board's 27 nets pin for pin.
- **Polarity marks.** C1's and C3's "+" sit by their square pads, every diode's band is at its cathode, and D5 is
  bidirectional.
- **Holes and lead spacing.** Every drill is at least 0.2 mm over its part's lead, the terminal blocks get the hole
  sizes Phoenix asks for (1.4 and 1.3 mm), and each pitch matches its part: C1 5 mm, C3 3.5 mm, F1 5.08 mm, J3 2.5 mm.
- **The zip.** The drill files hold 127 plated holes and vias and 4 unplated rod holes, each at the size and place the
  board has them, and the outline is closed, 85.1 × 74.0 mm.

**Fixed in the review:**

- **Silkscreen too small to print.** Most labels were 0.4–0.7 mm tall, drawn with lines 0.05–0.13 mm wide. Now
  every label is 0.84 mm tall, and the build widens every silkscreen line in the Gerbers to 0.15 mm. The footprints'
  own pin names were far too small, so they're off. U1 (IN, OUT) and JP1 (12V, LED, 5V, with a table of which light
  wants which) get full-size labels instead. Labels sit at least a space apart, so neighbours don't run together,
  and none uses a colon: the font has no colon, so it printed as a gap.
- **Q1's gate could float.** U2 drives it, but with U2 unpowered or out of its socket nothing holds the gate. A
  floating gate can leave a MOSFET half on and hot, so it's standard to tie it down
  ([DigiKey](https://forum.digikey.com/t/mosfet-drive-topologies-in-power-switching-and-control/58584)). R5, 100 kΩ,
  now does that in MR16 builds.
- **Trace spikes.** The autorouter left a few points where a trace overshoots a corner by a fraction of a millimetre
  and doubles back. That's an acid trap, and a weak spot in the copper. The build removes them. It also cuts a
  0.3 mm chamfer into any corner it leaves a few degrees under 90°.
- **Stepped traces.** The autorouter works on a grid, so its traces were full of short steps and odd-angle jogs:
  236 of 439 segments were under 1 mm long. The build now straightens them (`scripts/straighten.ts`). Along each
  trace it replaces a chain of points with one straight segment, or an L of a straight and a 45° segment, wherever
  the new copper stays 0.25 mm from other nets' copper, 0.5 mm from the edge and clear of the keepouts. It keeps
  every point where the trace joins its net, and never leaves a corner under 90°. On the back, a trace may only move
  within the gap already cut for it in the ground pour, and any segment over 1 mm that's off by more than a degree
  becomes an L where one fits. That took rev A from 439 segments to 253, with 46 under 1 mm. The build then checks
  every net is still one piece of copper, and stops if one isn't.
- **12 V DC only.** The back now says so, and [Before you power it](#before-you-power-it) explains why.
- **A 12 V wire touching DATA.** QuinLED protects its data outputs: the Dig-Uno v4 has TVS diodes on them, and the
  Dig-Next-2 survives a short of up to 48 V on its data terminal. Rev A had no such protection. With the 12 V bullets,
  a nicked LED+ wire touching DATA pushed 36 mA into U2's output, past its 35 mA rating
  ([TI](https://www.ti.com/lit/gpn/SN74HCT125)), and 0.44 W into the 1/4 W R1. R1 is now 680 Ω, which holds that to 18
  mA and 0.21 W, and a 0.6 W part, so it runs well inside its rating in a hot light. When U2's output is high, D7 (a
  BAT43) takes the current into the 5 V rail, so U2's own clamp diode (rated 20 mA) doesn't. The rings run on 5 V, so
  a short there was always harmless. The bigger R1 slows the data's edges by about 30 ns on the short lead to the
  lights, well inside the pixels' timing.
- **No blade fuse.** QuinLED's and Wasatch's boards fuse each output with a replaceable blade fuse, because they sit
  in a box at the supply and feed long runs. This board is sealed in the light, so it keeps F1, which resets itself.
  The blade fuse goes at the supply end of the cable instead (see [Before you power it](#before-you-power-it)).

**Reviewed and left as they are:**

- **D5 against the 25 V parts.** The P6KE20CA clamps at up to 27.7 V at its full surge current
  ([DigiKey](https://www.digikey.com/en/products/detail/littelfuse-inc/P6KE20CA/285932)). That's above C1 and C3's
  25 V rating and near the R-78E's 28 V input limit. A surge that big on a 12 V landscape run is unlikely, and F1
  trips on a long one. For more margin, buy 35 V capacitors in the same sizes.
- **The data line.** It matches Adafruit's advice and the Dig-Uno: a 74HCT125 lifts the data to 5 V, with a series
  resistor (680 Ω, see above) and a big capacitor on the lights' supply. The Dig-Uno uses the 74AHCT125. Either is far
  faster than the pixels' 800 kHz. Adafruit suggests 500–1000 µF for long strips. C3 is 330 µF, with C1's 470 µF
  behind it. That's plenty for this light's few pixels on a short lead.
- **Moisture.** The head is sealed, but condensation is likely outdoors. An acrylic conformal coat over the finished
  board is cheap insurance ([Altium](https://resources.altium.com/p/circuit-design-tips-pcb-moisture-protection-humid-environments)).
  Keep it off the XIAO's socket, JP1, J1, J2, J3 and the breakout's holes.
- **The drill file.** gerbonara warns that a `G90` comes after the drill file's header. It still reads every hole.
- **Test points.** The breakout's 3V3, 5V, 12V and GND holes double as test points for every rail.

## Open questions

- **J1's height under the board.** The header stands 12 mm and the plug is 15 mm long. How deep the plug sits in the
  header is a guess (7 mm). That puts the plug's wire face 20 mm under the board, 3.3 mm above the gland's locknut,
  which leaves little room for the wires. Check it with the parts in hand before fitting J1. If it's too tight,
  try a smaller pluggable block, such as Phoenix's 3.81 mm MC 1,5 range, or leave J1 off and solder a short
  pigtail with an inline connector into its holes.
- **Power:** rev A is sized for about 7 W of lights. For the rings at full brightness, rev B would need a bigger
  regulator, fuse and bridge, and the head would need to shed more heat.
