# Landscape Spotlight V2

The waterproof 12 V garden light, rebuilt round the V1 wish list. V1 (the compact one-tube design) is in
[`../spotlight-v1`](../spotlight-v1/README.md).

**Status (2026-12-03):** first concept model. It has the 3D model, a viewer
(`out/spotlight_v2_viewer.html`, online as [Landscape Spotlight V2](out/spotlight_v2_viewer.html)), previews and a PLA fit-check print file
(`out/spotlight_v2_pla_fit_check.3mf`). Nothing is printed yet. The control board (rev A) is designed and its
Gerbers are in [`hardware/board-v2`](../board-v2/README.md). It was ordered on 2026-12-07
and isn't built yet.

![Bullets, assembled](out/preview_bullets_assembled.png)

## What changed from V1

| Wish list | In V2 |
| --- | --- |
| Custom PCB | A hexagon 74 mm across the flats, standing across the tube. Through-hole parts, for hand soldering. One board for the bullets, the rings or a switched MR16: you fit only the parts your light needs. A breakout above the XIAO brings out its spare pins, an I²C bus and the 3.3, 5 and 12 V rails for parts added later. Rev A is designed: see [its README](../board-v2/README.md). |
| Terminal blocks | A pluggable 2-pole block for the 12 V in (back face, right over the gland) and a 3-pole screw block for the lights (front face). |
| Socket for the ESP | The XIAO ESP32-C6 plugs into two 7-pin female headers, so it comes out for flashing. |
| External antenna | An FPC antenna on the XIAO's U.FL socket, stuck to the back of the divider, behind the aluminium and with plastic all round. An SMA bulkhead in the back is still an option. |
| 7 bullets | Seven 12 mm WS2811 bullets in a hexagon at a 17 mm pitch. |
| Multiple rings | Five concentric WS2812B rings, 1 + 8 + 12 + 16 + 24 = 61 LEDs, up to 66 mm across. |
| Separate chambers | Desiccant, PCB and lights each get a chamber of their own. |

Size didn't matter, so the body grew: a hexagon 82 mm across the flats (76 inside), a 104 mm flange,
and 142 mm long from the gland cap to the bezel.

## Layout

The inside is cut across the tube in slices, like a sushi roll. Back to front:

| z (mm) | Slice |
| --- | --- |
| 0 – 4 | Back wall: cable gland low, M12 breather vent high |
| 4 – 18 | Desiccant tray: two 5 g silica gel packs, collars round the gland and vent locknuts |
| 18 – 51 | PCB chamber: the PCB at z 32, with the input plug behind it and every other part in front |
| 51 – 59 | Divider: 8 mm, printed at 10 % infill so it insulates |
| 59 – 98 | Light chamber: the aluminium cup, the bullets' bodies or the rings' wiring |
| 98 – 114 | Air in front of the lights, inside a white collar: 20 mm from the plate to the glass |
| 114 – 126 | Seat plate, glass and bezel, on the body's flange |

Everything from the tray to the collar is the **cartridge**. The tray, PCB, divider and cup are threaded on
four M3 rods (96.6 mm, cut from 100 mm) in the corners, with printed spacers between them, nuts in the tray's
feet and nuts on the cup plate. The collar sits loose in front.

To get it out: take out the six screws, lift off the bezel, glass and seat plate, pull the input plug off
the PCB, and slide the cartridge out of the front. The whole hex opening is free once the seat plate is off.

![Cartridge out](out/preview_bullets_cartridge_out.png)

## How it seals

Two face seals, both clamped by the same six M3 screws, which sit outside both of them:

1. **The glass.** An 88.9 × 3.2 mm (3.5 in × 1/8 in) tempered glass disc sits in an 89.5 mm counterbore in
   the seat plate, on a 70 × 2 mm O-ring in a groove (25 % squeeze, 2.6 mm of plate left under the groove). The
   glass stands 0.3 mm proud of the seat plate, so the bezel clamps the glass, not the plate. The bezel covers
   10.5 mm of the glass's edge, and the seat plate's opening leaves 67 mm clear. The counterbore leaves 6.5 mm of
   plastic to the screw holes and 7.2 mm to the plate's edge. (It was 3 in glass until 2026-12-04. Going to
   3.5 in changed only the seat plate's counterbore, so a light built for 3 in glass needs just a new seat plate.)
2. **The seat plate.** It sits on a 2 mm cord in a rounded-hex groove in the body's flange, 2.6 mm wide and
   1.5 mm deep. The groove's centre line is 283 mm long: cut silicone cord to that and glue the ends, or lay
   a 2 mm O-ring of about 88 mm ID into it.

The screws go through the bezel and seat plate into 4.6 × 5.7 mm brass heat-set inserts in the flange's
corners. An M3 × 16 reaches 6.9 mm into the flange; the holes are 9 mm deep. Six grooves under the bezel
let rain run off the glass when the light points up.

The back is printed closed with the body. The only openings are the 1/4 in NPT cable gland (the back is
thinned to 2 mm round it, as V1) and an M12 × 1.5 breather vent. The vent's membrane passes air but not
water, so the head doesn't draw damp air past the seals as it cools at night.

![Section](out/preview_bullets_section.png)

## Heat

The lights sit on a 1 mm aluminium plate, and its six flaps fold back and lie along the walls of the light
chamber. Heat goes from the lights into the plate, along the flaps into the walls, and out through the 24
ribs round the light chamber. The flaps are 28 mm long and 34 mm wide, and would stand 0.3 mm off the walls if
bent square, so the bending form leaves them flared out a little at the tips. That springs them onto the walls.

The divider between the light chamber and the PCB chamber is mostly air (10 % infill), so little of that heat
reaches the PCB. Still cap the power in firmware, and measure how hot the cup gets on the bench before
setting the limit. 61 WS2812Bs at full white would draw about 18 W, far more than the head can shed.

## Making the cup

Plates 5 and 6 of the print file are 1:1 templates of the cup's flat pattern, one for each light. Each is
127.6 mm across the flap tips, worked out for 1 mm aluminium bent to an inside radius of about 1 mm. Beside each
end of every flap is a slit that lets the flap bend without tearing the plate's corner. Each slit ends in a 3 mm
hole, so it can't start a crack, and the flaps' tip corners are rounded.

Plate 7 is the bending form: a hex block, a clamp plate and a press block. The block's top is flat out to where
the bends start, its top edge is rounded to the bends' 1 mm inside radius, and its sides lean out 2 degrees.
Print it in PETG or PLA with 5 walls, and press four M3 heat-set inserts into the holes in its top.

![Bending the cup on the form](out/preview_bending_form.png)

1. Lay the template on 1 mm soft aluminium (1050, or 5052-H32) and scribe round it.
2. Punch through its holes. Drill the rod holes 3.4 mm and the twelve relief holes at the slits' ends 3 mm.
   Drill the bullet holes and open them to 12 mm with a step drill, or drill the ring template's 4 mm wire holes.
3. Cut out the outline with snips, and cut each slit from the plate's edge into its relief hole.
4. Deburr every edge and hole, on both faces (see below). It's much harder once the flaps are up.
5. Lay the plate on the form front face up, its rod holes over the inserts. Put the clamp on top and screw it
   down with four M3 × 16 screws (borrow the bezel's). The notches on each flap's sides sit over the form's
   edge.
6. Fold each flap down over the edge with the press block: hold its face flat on the flap close to the bend and
   push the flap down and round. Then tap the flap flat against the form's side with the block.
7. Unscrew the clamp and lift the cup off. The flaps come off the form about 1 mm out at the tips, plus a little
   springback. When the cartridge goes in, the flap tips go first: squeeze them in a little as they enter the
   bore.

### Sharp edges

Snips and drills leave a burr, a thin lip of torn metal along every cut, and the burr is what cuts wires and
fingers. Take it off and the edge is safe to handle:

- **Cut edges**: file them flat, then draw the file along each edge at 45 degrees to round its corners over.
  Finish with 240 grit paper on a block. Soft aluminium files quickly.
- **Holes**: spin a countersink, or a drill bit two sizes up, by hand in each hole from both faces until the
  edge feels smooth to a fingertip.
- Wear gloves while cutting, deburring and bending.

Where the wires meet the metal:

- **Bullets**: each bullet's body fills its 12 mm hole, and its wires leave from the back of the body, so no
  wire touches a hole's edge.
- **Rings**: each ring's wires go through a 4 mm hole. This is the one place to protect. Deburr the hole, then
  slide a 10 mm piece of heat-shrink over the ring's wires so that it sits in the hole, and shrink it. Once the
  rings are on, put a dab of neutral-cure silicone on the back of each hole. It holds the wires still and covers
  the edge. Don't use the vinegar-smelling (acetic) kind: it corrodes copper and aluminium.
- **Everywhere else**: the plate's edge, the slits and the flaps are out at the walls. Tie the wires into one
  bundle down the middle of the chamber to the divider's wire hole, so none can rub on them while the cartridge
  goes in.

The cup isn't wired to anything. One nicked wire touching it does no harm: it would take two nicks on different
wires to short. The ring version's thermal tape also keeps the rings' back pads off the plate. If a nicked 12 V wire
touches the bullets' data wire, the board's data line survives it: R1 and D7 hold the current to what U2 can take.

## A printed bullet mount, until the cup's made

`out/spotlight_v2_bullet_mount.3mf` is the cup's plate in plastic, for trying the bullets before the aluminium is
in hand. It has the plate's outline, rod holes and front face, so the bullets, rod nuts and collar sit where they
would on the cup.

- It's 3 mm thick, for stiffness. A 15.5 mm counterbore behind each 12 mm hole leaves the 1.5 mm the bullets'
  clips are made for.
- Pockets in its back fit over the divider's four posts, so it sits at the cup's height. It's 1 mm thick under the
  rod nuts: snug them, don't crank them.
- Print it front face down, in PETG (it's set to filament 2), and in white if you have it, so the face behind
  the glass reflects. The bullets touch it, and PETG softens about 20 °C hotter than PLA. The 12 mm holes are the
  size that fit V1's bracket on the P2S; if PETG prints them tight, run a 12 mm drill through. About 37 min and
  10 g.
- It has no flaps, so the lights' heat stays in the light chamber's air instead of going out through the walls.
  Keep runs at full power short, and leave the firmware's power cap on for anything longer.

![The printed bullet mount](out/preview_bullet_mount.png)

## Lights

- **Bullets**: seven 12 V WS2811 bullet pixels clip into the plate's 12 mm holes from the front. Shorten the
  string's links to fit. The feed comes from the LED terminal block through the divider's wire hole.
- **Rings**: five WS2812B rings stuck to the plate with thermal tape. Each ring's wires go through a 4 mm
  hole under its pads, sleeved with heat-shrink where they pass the metal (see [Sharp edges](#sharp-edges)), and the rings are chained behind the plate. The ring sizes are placeholders until
  the rings are in hand. The rings run on 5 V from the board's 2 A regulator. Cap them at about 1.2 A in firmware
  (the board's README explains why).

![Rings, assembled](out/preview_rings_assembled.png)

## Parts

Printed (ASA for the real thing):

| Part | g (solid) | Notes |
| --- | --- | --- |
| Body | 183 | Closed back, ribs, tilt tab, flange with gasket groove and insert holes. Prints back down; the flange stands on a 45 degree chamfer. |
| Seat plate | 38 | Glass counterbore and O-ring groove. Prints back face down. |
| Bezel | 28 | Prints back face down. |
| Desiccant tray | 20 | Nut pockets in its feet. Prints floor down. |
| Divider | 45 | At 10 % infill (set in the print file), much less. Prints back face down, posts up. |
| Light collar | 7 | White. |
| Spacers × 4 | 2 | |
| Ground stake, tilt knob | 48 | V1's, unchanged. |

Bought or made:

- 88.9 × 3.2 mm (3.5 in × 1/8 in) round tempered glass, frosted (or sanded inside)
- O-ring 70 × 2 mm; 2 mm silicone cord (283 mm) or an O-ring of about 88 × 2 mm
- 6 × M3 × 16 socket head screws, 10 × M3 heat-set inserts (4.6 × 5.7 mm): 6 for the flange, 4 for the bending form
- 4 × M3 threaded rod, 100 mm, cut to 96.6 mm, and 8 × M3 nuts
- 1/4 in NPT cable gland (V1's), M12 × 1.5 breather vent with locknut
- 1 mm aluminium sheet, about 130 × 130 mm
- The control board and its parts: the BOM is in [its README](../board-v2/README.md)
- FPC 2.4 GHz antenna with a 100 mm U.FL lead: Molex 146153-0100 (34.9 × 9 mm). It fits
  between the two top rods' spacers, just past the XIAO's USB end. Any 2.4 GHz FPC up to 35 × 9 mm fits there.
- 7 × 12 mm WS2811 bullet pixels (12 V), or a 1/8/12/16/24 WS2812B concentric ring set
- 2 × 5 g silica gel packs, thermal tape (rings)
- Rings: heat-shrink to sleeve the wires, neutral-cure silicone
- V1's stake hardware: M6 × 35 bolt and nut
- At the supply, one per cable run: a weatherproof inline blade fuse holder and fuse, sized for the run (see the
  board's [Before you power it](../board-v2/README.md#before-you-power-it))

## Print file

`out/spotlight_v2_pla_fit_check.3mf`, a Bambu Studio project for the P2S, one plate each:

1. **Front fit test**: the body's top 12 mm (the flange) on its own, the seat plate and the bezel. Try the
   gasket, the inserts, the glass and O-ring, and the screws without printing the whole body.
2. **Body**
3. **Cartridge**: tray, divider (10 % infill), collar and four spacers
4. **Stake and knob** (V1's)
5. **Cup template, bullets**
6. **Cup template, rings**
7. **Cup bending form**: form, clamp and press block, 5 walls
8. **Sample lens** in translucent PETG (filament 2), to try the glow before buying glass
9. **Bullet mount** in PETG (filament 2): stands in for the cup until it's made
10. **Dummy control board**, rev A's outline and holes, to try the cartridge and parts before the board comes

The seat plate on plate 1 is for 3.5 in glass. The copy you saved from Bambu Studio on 2026-12-04, before plates 9
and 10 were added, is in `out/backup/`.

`out/spotlight_v2_seat_plate.3mf` has the seat plate on its own, to reprint it for 3.5 in glass: about 32 min and
21 g of PLA.

`out/spotlight_v2_bullet_mount.3mf` has the printed bullet mount, which stands in for the cup until it's made:
about 37 min and 10 g of PETG.

`out/spotlight_v2_dummy_board.3mf` is a printed dummy of the control board, rev A, for trying the cartridge and the
parts before the board comes: about 35 min and 9 g of PLA. It's read from the board's own
`hardware/board-v2/out/circuit.json`, so it follows the board if the board changes.

- 1.6 mm thick like the board, with its outline, the four rod holes and all 115 part holes, each opened 0.3 mm so
  real leads go through a printed hole.
- The front (toward the lights) has the parts' outlines and refs engraved, and a square round each pin 1 or +
  lead, where the board has its square pads. J1's ref is on the back, reading the right way from behind.
- Print it front face up. It goes on the rods in the board's place, with the spacers on top as usual.

![The dummy board, front and back](out/preview_dummy_board.png)

## Still to decide

- **The board's input plug**: check J1's height under the board with the parts in hand before fitting it, or leave
  J1 off and solder a pigtail into its holes. The board's README has the numbers.
- **Ring sizes**: check the concentric set's real sizes.
- **Antenna**: FPC behind the divider, or a true external antenna on an SMA bulkhead in the back.
- **Vent**: check the M12 vent's locknut (modelled at 17 mm across the flats) against the tray's collar.
- **Power cap**: measure what the cup and walls can shed.

## Files

- `spotlight_v2.py`: the model, checks, viewer, print file and previews. It imports V1's `spotlight.py` for
  the stake, knob, bolt, tilt tab, gland and the print-file writer.
- `viewer_template.html`: V1's viewer with V2's text.

```bash
../../.venv/bin/python spotlight_v2.py           # everything
../../.venv/bin/python spotlight_v2.py --quick   # build and checks only
../../.venv/bin/python spotlight_v2.py --seat-plate   # the seat plate's own print file, leaving the full one alone
../../.venv/bin/python spotlight_v2.py --bullet-mount # the printed bullet mount's print file and preview
../../.venv/bin/python spotlight_v2.py --dummy-board  # the printed dummy board's print file and preview
```

The checks cover interference between every pair of parts in each version, the head against the stake from
−15 to 90 degrees of tilt, that the cartridge fits through the bore and stops short of the seat plate, the
seals' squeeze, the screws' reach, the bending form (the bent flaps clear its corner pads, and there's wall
round its inserts), that the printed bullet mount clears everything but the cup it stands in for and leaves
plastic between its counterbores, that the dummy board's outline matches the board's place, and that every
print fits the bed.
