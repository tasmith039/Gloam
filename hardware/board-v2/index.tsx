// Landscape Spotlight V2 control board, rev A.
//
// A hexagon 74 mm across the flats that stands across the light's tube (see
// hardware/spotlight-v2). Through-hole parts, for hand soldering. +Y is the top of the light.
//
//  12 V in (either polarity) on a pluggable block on the BACK face, right over the cable gland
//   -> F1 polyfuse -> D5 bidirectional TVS -> D1-D4 Schottky bridge -> C1 -> V12
//  U1 12 V -> 5 V (TRACO TSR 2-2450N, 2 A; a TSR 2-2450 or an R-78E5.0-1.0 fits the same holes) -> V5
//  JP1 picks the lights' supply: 1-2 = 12 V (bullet pixels), 2-3 = 5 V (WS2812B rings) -> LED_V, C3
//  U3 XIAO ESP32-C6 in two 7-pin female headers, fed from V5 through D6 so USB can't back-feed the 5 V rail
//  U2 74HCT125 gate 1 lifts D0's 3.3 V data to 5 V -> R1 680 R -> J2 DATA. If a 12 V wire touches DATA, R1 holds
//   the current to 18 mA (U2's outputs are rated 35 mA) and D7 steers it into the 5 V rail, not U2's own clamp
//  J3 10k NTC on the aluminium cup -> divider with R2 -> D1 (ADC), C4 filters
//  Switched 12 V output for an MR16 or a plain 12 V LED: XIAO D2 -> U2 gate 2 (R4 holds it low) -> R3 -> Q1
//   (IRLZ44N, laid flat) -> J2 SW-. R5 holds the gate low if U2 is unpowered or out of its socket. The lamp goes
//   across J2's LED+ and SW-, with JP1 on 1-2.
//  J4 breakout above the XIAO for ad-hoc parts: the spare pins D3-D10, 3V3 (from the XIAO), an I2C bus row
//   (D4 = SDA, D5 = SCL), GND, 5 V and 12 V
//
// One board for every style: fit only the parts a style needs (see README.md, "What to fit").
import { boardOutline, ROD_HOLES } from "./lib/outline"
import { XiaoSocket } from "./lib/xiao"
import { To220Flat } from "./lib/to220"
import { Breakout, BreakoutBack, BREAKOUT_PINS } from "./lib/breakout"
import { BIG, endAt, startAt, TEXT, textWidth, TITLE } from "./lib/silk"
import { QrSilk } from "./lib/qr"

const POWER = "0.8mm"
const SIGNAL = "0.3mm"
const BREAKOUT = { x: 0, y: 28.46 }   // rows at y 23.38 (D3-D10), 25.92 (3V3), 28.46 (SDA, SCL), 31.0 (GND), 33.54 (5V, 12V)
const XIAO_NET = (net: string) => /^D\d+$/.test(net)   // a breakout hole wired straight to the XIAO pin of that name
// the footprints' own pin names are too small to read, so they're off ("_nopinlabels") and the useful ones are
// printed at full size below

// the board's date, printed beside its title on the back: change it with the rev
const DATE = "2026-12"
// The repository, printed on the back and in a QR code beside it. The code holds the address in capitals: QR codes
// store capitals, digits and a few marks in fewer bits, which keeps it to 25 x 25 squares. Web addresses ignore case
// in the scheme and host, and GitHub in the owner and repository names too.
const REPO = "github.com/tasmith039/Gloam"
const REPO_QR = `HTTPS://${REPO.toUpperCase()}`
// 25 squares and the quiet zone's 2 a side, 0.42 mm each: 12.2 mm, as big as fits between D6, the bridge, C1 and F1
const QR = { x: 18.25, y: 3.4, module: 0.42 }
// Parts printed with their value after their name ("R4 10k"), so the ones that look alike don't get swapped: where
// each sits, its rotation, how far its name stands off the body (along the part's own +Y), its value as printed, and
// how far the pair moves along its line from the middle of the part (C3's, clear of the via left of it).
const VALUED: Record<string, { x: number; y: number; rot: number; off: number; value: string; along?: number }> = {
  R1: { x: -16.92, y: -24, rot: 0, off: 1.5, value: "680" },
  R2: { x: -18, y: 22, rot: 0, off: 1.5, value: "10k" },
  R3: { x: -4, y: -10.4, rot: 90, off: 1.5, value: "100" },
  R4: { x: -17, y: 0, rot: 90, off: 1.5, value: "10k" },
  R5: { x: -32.3, y: -5.08, rot: 90, off: 1.5, value: "100k" },
  C1: { x: 18.5, y: 11, rot: 0, off: 6, value: "470u" },
  C2: { x: -17.5, y: 11, rot: 0, off: 1.5, value: "100n" },
  C3: { x: 13.5, y: -21, rot: 0, off: 5, value: "330u", along: 1 },
  C4: { x: -17.5, y: 16.5, rot: 0, off: 1.5, value: "100n" },
}
type Ref = "R1" | "R2" | "R3" | "R4" | "R5" | "C1" | "C2" | "C3" | "C4"
const PAIR_GAP = 0.9   // a little over a space, so the review's 0.7 mm between words holds
// name and value side by side, centred where the name stood: how far along the line each one's centre moves
const pairShift = (ref: Ref) => {
  const n = textWidth(ref), v = textWidth(VALUED[ref].value), w = n + PAIR_GAP + v, a = VALUED[ref].along ?? 0
  return { name: a - w / 2 + n / 2, value: a + w / 2 - v / 2 }
}
// the name's place, in the part's own frame (pcbSx offsets turn with the part)
const nameAt = (ref: Ref) => ({ "& silkscreentext": { pcbX: pairShift(ref).name, pcbY: VALUED[ref].off } })
const at = (ref: Ref) => ({ pcbX: VALUED[ref].x, pcbY: VALUED[ref].y, pcbRotation: VALUED[ref].rot || undefined,
  pcbSx: nameAt(ref) })
// the value's place on the board: along the reading direction from the name, which turns with the part
const valueAt = (ref: Ref) => {
  const { x, y, rot, off } = VALUED[ref], s = pairShift(ref).value
  return rot === 90 ? { pcbX: x - off, pcbY: y + s, pcbRotation: 90 } : { pcbX: x + s, pcbY: y + off }
}
// behind the XIAO: the pins in use, their ESP32-C6 GPIO numbers and what they do. The font's letters are all one
// width, so lines padded to one length line up. (D4 and D5, the I2C bus, are on the breakout with their numbers.)
// "GPIO0" reads as "GPIOO" in this font, so the numbers get a column of their own under a heading, as on the breakout.
const PIN_TABLE = ["XIAO GPIO     ", "D0      0 DATA", "D1      1 NTC ", "D2      2 SW  "]

export default () => (
  <board outline={boardOutline()} layers={2} thickness="1.6mm" fabricatorPreset="jlcpcb_economy" routeRemaining
    pcbStyle={{ viaPadDiameter: "0.8mm", viaHoleDiameter: "0.4mm" }}
    minViaPadDiameter="0.8mm" minViaHoleDiameter="0.4mm" minTraceWidth="0.3mm"
    minTraceToPadEdgeClearance="0.25mm" minBoardEdgeClearance="0.5mm" minTraceToHoleEdgeClearance="1mm"
    pcbSx={{ "& silkscreentext": { fontSize: TEXT } }}>
    {/* --- nets */}
    <net name="GND" isGroundNet nominalTraceWidth={POWER} />
    <net name="V12" isPowerNet nominalTraceWidth={POWER} />
    <net name="V5" isPowerNet nominalTraceWidth={POWER} />
    <net name="LED_V" isPowerNet nominalTraceWidth={POWER} />
    <net name="VIN_A" isPowerNet nominalTraceWidth={POWER} />
    <net name="VIN_AF" isPowerNet nominalTraceWidth={POWER} />
    <net name="VIN_B" isPowerNet nominalTraceWidth={POWER} />
    <net name="XIAO_5V" isPowerNet nominalTraceWidth={POWER} />
    <net name="LAMP_SW" isPowerNet nominalTraceWidth={POWER} />
    <net name="V3V3" isPowerNet nominalTraceWidth="0.5mm" />

    {/* --- the four M3 rods that hold the cartridge together (no copper under the 7 mm spacers that press here) */}
    {ROD_HOLES.map(([x, y], i) => (
      <hole key={i} name={`H${i + 1}`} pcbX={x} pcbY={y} diameter="3.4mm" />
    ))}
    {ROD_HOLES.map(([x, y], i) => (
      <keepout key={`kh${i}`} shape="circle" pcbX={x} pcbY={y} radius={3.8} layers={["top", "bottom"]} />
    ))}

    {/* --- input: 12 V either way round, on the back face */}
    <chip name="J1" layer="bottom" footprint="pinrow2_p5.08_id1.4_od2.6_nopinlabels" pcbX={0} pcbY={-20}
      pinLabels={{ pin1: "B", pin2: "A" }} manufacturerPartNumber="Phoenix MSTBVA 2,5/2-G-5,08" />
    <chip name="F1" footprint="pinrow2_p5.08_id1_od1.8_nopinlabels" pcbX={12} pcbY={-12}
      pinLabels={{ pin1: "IN", pin2: "OUT" }} manufacturerPartNumber="Bourns MF-R075" />
    <diode name="D5" footprint="axial_p12.7mm_id1.2_od2.2" pcbX={26.35} pcbY={-12}
      manufacturerPartNumber="P6KE20CA (bidirectional TVS)" />
    {/* bridge: D1, D2 to V12; D3, D4 from GND */}
    <diode name="D1" footprint="axial_p10.16mm_id1.1_od2" pcbX={31.08} pcbY={-6} manufacturerPartNumber="1N5819" />
    <diode name="D2" footprint="axial_p10.16mm_id1.1_od2" pcbX={31.08} pcbY={-2} manufacturerPartNumber="1N5819" />
    <diode name="D3" footprint="axial_p10.16mm_id1.1_od2" pcbX={31.08} pcbY={2} manufacturerPartNumber="1N5819" />
    <diode name="D4" footprint="axial_p10.16mm_id1.1_od2" pcbX={31.08} pcbY={6} manufacturerPartNumber="1N5819" />
    <capacitor name="C1" capacitance="470uF" polarized footprint="electrolytic_p5mm_d10mm_id1mm_od1.8mm"
      {...at("C1")} manufacturerPartNumber="Panasonic EEU-FR1E471 (25 V, 10 x 12.5)" />

    {/* --- 5 V. U1 sits 2.5 mm right of where rev A first had it, so a TSR 2-2450N's 14 mm case clears J4's header pins */}
    <chip name="U1" footprint="pinrow3_p2.54_id1.1_od1.9_nopinlabels" pcbX={18.5} pcbY={22}
      pinLabels={{ pin1: "VIN", pin2: "GND", pin3: "VOUT" }} manufacturerPartNumber="TRACO TSR 2-2450N" />
    <diode name="D6" footprint="axial_p10.16mm_id1.1_od2" pcbX={10.5} pcbY={5.08} pcbRotation={90}
      pcbSx={{ "& silkscreentext": { pcbX: 0, pcbY: -1.9 } }}
      manufacturerPartNumber="1N5819" />

    {/* --- the lights' supply and connector */}
    <chip name="JP1" footprint="pinrow3_p2.54_id1_od1.7_nopinlabels" pcbX={24.54} pcbY={-18}
      pcbSx={{ "& silkscreentext": { pcbX: 4.95, pcbY: 0 } }}
      pinLabels={{ pin1: "V12", pin2: "LED_V", pin3: "V5" }} manufacturerPartNumber="3-pin header + shunt" />
    <capacitor name="C3" capacitance="330uF" polarized footprint="electrolytic_p3.5mm_d8mm_id1mm_od1.8mm"
      {...at("C3")} manufacturerPartNumber="Panasonic EEU-FR1E331 (25 V, 8 x 11.5)" />
    {/* four positions: a 3-pole block in 1-3 for the pixel lights, a 2-pole block in 3-4 for an MR16 */}
    <chip name="J2" footprint="pinrow4_p5.08_id1.3_od2.5_nopinlabels" pcbX={0} pcbY={-29}
      pinLabels={{ pin1: "GND", pin2: "DATA", pin3: "LED_V", pin4: "SW" }}
      manufacturerPartNumber="Phoenix MKDS 1,5/3-5,08 or MKDS 1,5/2-5,08" />

    {/* --- switched 12 V output (MR16 or a plain 12 V LED) */}
    <To220Flat name="Q1" pcbX={-7.5} pcbY={-16.2} mpn="IRLZ44N (logic-level, laid flat)" />
    <resistor name="R3" resistance="100" footprint="axial_p10.16mm_id1_od1.8" {...at("R3")} />
    <resistor name="R4" resistance="10k" footprint="axial_p10.16mm_id1_od1.8" {...at("R4")} />
    {/* gate pull-down, on gate 2's output (R3 is only 100 R): Q1 stays off if U2 has no 5 V or isn't in its socket */}
    <resistor name="R5" resistance="100k" footprint="axial_p10.16mm_id1_od1.8" {...at("R5")} />

    {/* --- ESP32 and data */}
    <XiaoSocket name="U3" pcbX={0} pcbY={8} />
    <chip name="U2" footprint="dip14" pcbX={-25} pcbY={0} manufacturerPartNumber="SN74HCT125N"
      pcbSx={{ "& silkscreentext": { pcbX: 0, pcbY: 9.7 } }}
      pinLabels={{ pin1: "OE1", pin2: "A1", pin3: "Y1", pin4: "OE2", pin5: "A2", pin6: "Y2", pin7: "GND",
        pin8: "Y3", pin9: "A3", pin10: "OE3", pin11: "Y4", pin12: "A4", pin13: "OE4", pin14: "VCC" }} />
    <capacitor name="C2" capacitance="100nF" footprint="axial_p5.08mm_id0.9_od1.6" {...at("C2")} />
    <resistor name="R1" resistance="680" footprint="axial_p10.16mm_id1_od1.8" {...at("R1")} />
    {/* data clamp, under R1: from U2's side of R1 to 5 V, band (cathode) on the right */}
    <diode name="D7" footprint="axial_p7.62mm_id0.9_od1.6" pcbX={-18.69} pcbY={-26.8}
      pcbSx={{ "& silkscreentext": { pcbX: 6.4, pcbY: 0 } }}
      manufacturerPartNumber="BAT43-TAP (Schottky clamp)" />

    {/* --- breakout for ad-hoc parts (holes only) */}
    <Breakout name="J4" pcbX={BREAKOUT.x} pcbY={BREAKOUT.y} />

    {/* --- temperature */}
    <chip name="J3" footprint="jst2_xh" pcbX={-27} pcbY={16} pinLabels={{ pin1: "NTC", pin2: "GND" }}
      manufacturerPartNumber="JST B2B-XH-A" />
    <resistor name="R2" resistance="10k" footprint="axial_p10.16mm_id1_od1.8" {...at("R2")} />
    <capacitor name="C4" capacitance="100nF" footprint="axial_p5.08mm_id0.9_od1.6" {...at("C4")} />

    {/* --- connections: input and bridge */}
    <trace from=".J1 > .A" to="net.VIN_A" />
    <trace from=".J1 > .B" to="net.VIN_B" />
    <trace from=".F1 > .IN" to="net.VIN_A" />
    <trace from=".F1 > .OUT" to="net.VIN_AF" />
    <trace from=".D5 > .pin1" to="net.VIN_AF" />
    <trace from=".D5 > .pin2" to="net.VIN_B" />
    <trace from=".D1 > .anode" to="net.VIN_AF" />
    <trace from=".D1 > .cathode" to="net.V12" />
    <trace from=".D2 > .anode" to="net.VIN_B" />
    <trace from=".D2 > .cathode" to="net.V12" />
    <trace from=".D3 > .anode" to="net.GND" />
    <trace from=".D3 > .cathode" to="net.VIN_AF" />
    <trace from=".D4 > .anode" to="net.GND" />
    <trace from=".D4 > .cathode" to="net.VIN_B" />
    <trace from=".C1 > .pos" to="net.V12" />
    <trace from=".C1 > .neg" to="net.GND" />

    {/* 5 V */}
    <trace from=".U1 > .VIN" to="net.V12" />
    <trace from=".U1 > .GND" to="net.GND" />
    <trace from=".U1 > .VOUT" to="net.V5" />
    <trace from=".D6 > .anode" to="net.V5" />
    <trace from=".D6 > .cathode" to="net.XIAO_5V" />
    <trace from=".U3 > .V5" to="net.XIAO_5V" />
    <trace from=".U3 > .GND" to="net.GND" />

    {/* lights */}
    <trace from=".JP1 > .V12" to="net.V12" />
    <trace from=".JP1 > .V5" to="net.V5" />
    <trace from=".JP1 > .LED_V" to="net.LED_V" />
    <trace from=".C3 > .pos" to="net.LED_V" />
    <trace from=".C3 > .neg" to="net.GND" />
    <trace from=".J2 > .LED_V" to="net.LED_V" />
    <trace from=".J2 > .GND" to="net.GND" />

    {/* data: D0 -> gate 1 -> R1 -> J2; gate 2 drives Q1; gates 3 and 4 off (inputs low, outputs disabled) */}
    <trace from=".U2 > .VCC" to="net.V5" />
    <trace from=".U2 > .GND" to="net.GND" />
    <trace from=".C2 > .pin1" to="net.V5" />
    <trace from=".C2 > .pin2" to="net.GND" />
    <trace from=".U2 > .OE1" to="net.GND" />
    <trace from=".U3 > .D0" to=".U2 > .A1" thickness={SIGNAL} />
    <trace from=".U2 > .Y1" to="net.DATA_DRV" thickness={SIGNAL} />
    <trace from=".R1 > .pin1" to="net.DATA_DRV" thickness={SIGNAL} />
    <trace from=".D7 > .anode" to="net.DATA_DRV" thickness={SIGNAL} />
    <trace from=".D7 > .cathode" to="net.V5" thickness={SIGNAL} />
    <trace from=".R1 > .pin2" to=".J2 > .DATA" thickness={SIGNAL} />
    <trace from=".U2 > .A3" to="net.GND" />
    <trace from=".U2 > .A4" to="net.GND" />
    <trace from=".U2 > .OE2" to="net.GND" />
    <trace from=".U3 > .D2" to="net.SW_IN" thickness={SIGNAL} />
    <trace from=".U2 > .A2" to="net.SW_IN" thickness={SIGNAL} />
    <trace from=".R4 > .pin1" to="net.SW_IN" thickness={SIGNAL} />
    <trace from=".R4 > .pin2" to="net.GND" />
    <trace from=".U2 > .Y2" to="net.GATE_DRV" thickness={SIGNAL} />
    <trace from=".R3 > .pin1" to="net.GATE_DRV" thickness={SIGNAL} />
    <trace from=".R5 > .pin1" to="net.GATE_DRV" thickness={SIGNAL} />
    <trace from=".R5 > .pin2" to="net.GND" />
    <trace from=".R3 > .pin2" to=".Q1 > .G" thickness={SIGNAL} />
    <trace from=".Q1 > .S" to="net.GND" />
    <trace from=".Q1 > .D" to="net.LAMP_SW" />
    <trace from=".J2 > .SW" to="net.LAMP_SW" />
    <trace from=".U2 > .OE3" to="net.V5" />
    <trace from=".U2 > .OE4" to="net.V5" />

    {/* NTC: 3V3 - R2 - node - NTC - GND */}
    <trace from=".U3 > .V3V3" to="net.V3V3" />
    <trace from=".R2 > .pin1" to="net.V3V3" />
    <trace from=".R2 > .pin2" to="net.NTC" thickness={SIGNAL} />
    <trace from=".J3 > .NTC" to="net.NTC" thickness={SIGNAL} />
    <trace from=".C4 > .pin1" to="net.NTC" thickness={SIGNAL} />
    <trace from=".U3 > .D1" to="net.NTC" thickness={SIGNAL} />
    <trace from=".J3 > .GND" to="net.GND" />
    <trace from=".C4 > .pin2" to="net.GND" />

    {/* breakout: the rails, the I2C bus (D4, D5), and each other spare XIAO pin to its hole */}
    <trace from=".U3 > .D4" to="net.SDA" thickness={SIGNAL} />
    <trace from=".U3 > .D5" to="net.SCL" thickness={SIGNAL} />
    {BREAKOUT_PINS.map(([pin, net]) =>
      XIAO_NET(net) ? <trace key={pin} from={`.J4 > .${pin}`} to={`.U3 > .${net}`} thickness={SIGNAL} />
        : net === "SDA" || net === "SCL" ? <trace key={pin} from={`.J4 > .${pin}`} to={`net.${net}`} thickness={SIGNAL} />
        : <trace key={pin} from={`.J4 > .${pin}`} to={`net.${net}`} />,
    )}

    {/* ground pour on the back */}
    <copperpour layer="bottom" connectsTo="net.GND" clearance="0.4mm" padMargin="0.4mm" traceMargin="0.4mm" cutoutMargin="1.5mm"
      boardEdgeMargin="0.8mm" useThermalReliefs />

    {/* --- silkscreen */}
    <silkscreentext text="SPOTLIGHT V2 rev A" pcbX={-34.5} pcbY={0} pcbRotation={90} fontSize={TITLE} layer="bottom" />
    <BreakoutBack pcbX={BREAKOUT.x} pcbY={BREAKOUT.y} />
    {[["GND", -7.62], ["DATA", -2.54], ["LED+", 2.54], ["SW-", 7.62]].map(([t, x]) => (
      <silkscreentext key={t as string} text={t as string} pcbX={x as number} pcbY={-33.6} fontSize={BIG} />
    ))}
    {/* JP1: what each pin is (12V nudged left, clear of LED), and a table of which supply each light wants */}
    {[["12V", 21.55], ["LED", 24.54], ["5V", 27.08]].map(([t, x]) => (
      <silkscreentext key={`jp${t}`} text={t as string} pcbX={x as number} pcbY={-16.3} fontSize={TEXT} />
    ))}
    {[["12V", "bullet"], ["12V", "MR16"], ["5V", "ring"]].flatMap(([v, light], i) => [
      <silkscreentext key={`v${light}`} text={v} pcbX={endAt(22.3, v)} pcbY={-19.9 - 1.6 * i} fontSize={TEXT} />,
      <silkscreentext key={light} text={light} pcbX={startAt(23.3, light)} pcbY={-19.9 - 1.6 * i} fontSize={TEXT} />,
    ])}
    {/* U1's input and output, under it (the middle pin is ground) */}
    {[["IN", 15.96], ["OUT", 21.04]].map(([t, x]) => (
      <silkscreentext key={`u1${t}`} text={t as string} pcbX={x as number} pcbY={20.2} fontSize={TEXT} />
    ))}
    <silkscreentext text="NTC" pcbX={-27} pcbY={11.6} fontSize={TEXT} />
    <silkscreentext text="XIAO ESP32-C6 (USB up)" pcbX={0} pcbY={-3.5} fontSize={TEXT} />
    {/* cathode bands (the axial footprints don't mark them) */}
    {[-6, -2, 2, 6].map((y) => (
      <silkscreenpath key={`k${y}`} route={[{ x: 33.9, y: y - 1 }, { x: 33.9, y: y + 1 }]} strokeWidth="0.3mm" />
    ))}
    <silkscreenpath route={[{ x: 9.5, y: 7.9 }, { x: 11.5, y: 7.9 }]} strokeWidth="0.3mm" />
    <silkscreenpath route={[{ x: -16.9, y: -27.8 }, { x: -16.9, y: -25.8 }]} strokeWidth="0.3mm" />
    <silkscreentext text="12V DC IN, either way" pcbX={0} pcbY={-25.6} fontSize={TEXT} layer="bottom" />

    {/* each value after its part's name */}
    {(Object.keys(VALUED) as Ref[]).map((ref) => (
      <silkscreentext key={`val${ref}`} text={VALUED[ref].value} {...valueAt(ref)} fontSize={TEXT} />
    ))}

    {/* back: the date beside the title, and what the XIAO pins the board uses do, behind the XIAO */}
    <silkscreentext text={DATE} pcbX={-32.6} pcbY={6} pcbRotation={90} fontSize={TEXT} layer="bottom" />
    {PIN_TABLE.map((t, i) => (
      <silkscreentext key={t} text={t} pcbX={0} pcbY={13.8 - 1.8 * i} fontSize={TEXT} layer="bottom" />
    ))}
    {/* JLCPCB prints its order number where it finds this, instead of somewhere of its own choosing */}
    <silkscreentext text="JLCJLCJLCJLC" pcbX={-12} pcbY={-2.6} fontSize={BIG} layer="bottom" />

    {/* back, behind the bridge: the project's name and a QR code to the repository */}
    <QrSilk text={REPO_QR} pcbX={QR.x} pcbY={QR.y} module={QR.module} layer="bottom" />
    <silkscreentext text="GLOAM" pcbX={QR.x} pcbY={-4.6} fontSize="2mm" layer="bottom" />
    <silkscreentext text={REPO} pcbX={QR.x} pcbY={-8.4} fontSize={TEXT} layer="bottom" />
  </board>
)
