// Gloam step board, rev A: the small round board inside each step light.
//
// A disc 28 mm across that sits behind the step light's lens, LEDs facing out (see hardware/step-light). The step
// lights are a chain: each board takes 12 V, ground and data from the one below it and passes them on to the next,
// so one controller (the V2 board in the eave lights' box) drives a whole stair, and each step is one pixel.
//
// Surface-mount, but in sizes an iron can manage: a SOIC-8, 0805 passives, an SMA diode and 2835 LEDs. The wires
// solder into plated holes. +Y is the top of the step light, behind its hood.
//
//  12 V in (IN +) -> straight through to OUT +, and through D1 (SS14, so a board wired backwards is safe) -> VL
//  VL -> R1 2.7k -> U1 VDD (the WS2811's own regulator), C1 100 nF to GND. U1's SET pin is left open: 800 kHz
//  IN D -> R2 33 R -> U1 DIN; U1 DOUT -> R3 33 R -> OUT D (the next step)
//  U1's three outputs sink a steady 18.5 mA each:
//   OUTR: VL -> R4 68 R  -> four amber LEDs (the night glow)
//   OUTG: VL -> R5 47 R  -> three warm-white LEDs
//   OUTB: VL -> R6 47 R  -> three warm-white LEDs
//  The resistors take the volts the LEDs don't, so U1 isn't left to burn them.

const POWER = "0.8mm"
const SIGNAL = "0.3mm"
const TEXT = "1.2mm"   // JLCPCB wants characters at least 0.8 mm tall; tscircuit's stand 0.7 x the size

export const BOARD_D = 28
// the wire pads: a row across the top, behind the hood. IN on the left, OUT on the right, mirrored, so the two +
// pads sit together in the middle, right over D1
export const PAD_Y = 10.5
export const PADS: [string, string, number][] = [
  ["IN_D", "D", -6.25], ["IN_G", "-", -3.75], ["IN_V", "+", -1.25],
  ["OUT_V", "+", 1.25], ["OUT_G", "-", 3.75], ["OUT_D", "D", 6.25],
]
// two M2 holes the step light's screws go through
export const HOLES: [number, number][] = [[-11.4, -3], [11.4, -3]]
// the LEDs on the front: warm white above and below, amber in the middle
const ROW_W1 = 5.2, ROW_A = 0, ROW_W2 = -5.2
export const LEDS: { name: string; x: number; y: number; kind: "amber" | "white" }[] = [
  ...[-4.5, 0, 4.5].map((x, i) => ({ name: `LED${i + 1}`, x, y: ROW_W1, kind: "white" as const })),
  ...[-6.75, -2.25, 2.25, 6.75].map((x, i) => ({ name: `LED${i + 4}`, x, y: ROW_A, kind: "amber" as const })),
  ...[-4.5, 0, 4.5].map((x, i) => ({ name: `LED${i + 8}`, x, y: ROW_W2, kind: "white" as const })),
]

function circle(d: number, n = 72) {
  return Array.from({ length: n }, (_, i) => {
    const a = (i / n) * 2 * Math.PI
    return { x: Math.round((d / 2) * Math.cos(a) * 1000) / 1000, y: Math.round((d / 2) * Math.sin(a) * 1000) / 1000 }
  })
}

// A 2835 LED (3.5 x 2.8 mm): the big pad is the anode on most makes. Check yours: the silkscreen + marks the anode.
const Led2835 = (p: { name: string; x: number; y: number; mpn: string }) => (
  <led name={p.name} pcbX={p.x} pcbY={p.y} manufacturerPartNumber={p.mpn}
    pcbSx={{ "& silkscreentext": { fontSize: "0.01mm" } }}
    footprint={
      <footprint>
        <smtpad portHints={["pin1"]} shape="rect" width="1.7mm" height="2.4mm" pcbX={-0.85} pcbY={0} />
        <smtpad portHints={["pin2"]} shape="rect" width="0.8mm" height="2.4mm" pcbX={1.45} pcbY={0} />
        <silkscreenpath route={[{ x: -2.3, y: -0.5 }, { x: -2.3, y: 0.5 }]} strokeWidth="0.15mm" />
      </footprint>
    } />
)

export default () => (
  <board outline={circle(BOARD_D)} layers={2} thickness="1.6mm" fabricatorPreset="jlcpcb_economy" routeRemaining
    pcbStyle={{ viaPadDiameter: "0.8mm", viaHoleDiameter: "0.4mm" }}
    minViaPadDiameter="0.8mm" minViaHoleDiameter="0.4mm" minTraceWidth="0.25mm"
    minTraceToPadEdgeClearance="0.2mm" minBoardEdgeClearance="0.5mm" minTraceToHoleEdgeClearance="0.5mm"
    pcbSx={{ "& silkscreentext": { fontSize: TEXT } }}>
    <net name="GND" isGroundNet nominalTraceWidth={POWER} />
    <net name="VBUS" isPowerNet nominalTraceWidth={POWER} />
    <net name="VL" isPowerNet nominalTraceWidth="0.5mm" />

    {HOLES.map(([x, y], i) => <hole key={i} name={`H${i + 1}`} pcbX={x} pcbY={y} diameter="2.2mm" />)}
    {HOLES.map(([x, y], i) => (
      <keepout key={`k${i}`} shape="circle" pcbX={x} pcbY={y} radius={2.3} layers={["top", "bottom"]} />
    ))}

    {/* --- the wire pads: plated holes for 22 AWG */}
    {PADS.map(([name, , x]) => (
      <chip key={name} name={name} pcbX={x} pcbY={PAD_Y} pinLabels={{ pin1: "W" }}
        manufacturerPartNumber="wire pad"
        pcbSx={{ "& silkscreentext": { fontSize: "0.01mm" } }}
        footprint={<footprint><platedhole portHints={["pin1"]} shape="circle" holeDiameter="1.0mm" outerDiameter="1.8mm" /></footprint>} />
    ))}

    {/* --- the front: ten LEDs */}
    {LEDS.map((l) => (
      <Led2835 key={l.name} name={l.name} x={l.x} y={l.y}
        mpn={l.kind === "amber" ? "2835 amber, 590 nm, 0.2 W" : "2835 warm white 2700 K, CRI 90, 0.2 W"} />
    ))}

    {/* --- the back: the driver and its parts */}
    <chip name="U1" layer="bottom" footprint="soic8" pcbX={0} pcbY={-0.6} manufacturerPartNumber="Worldsemi WS2811 (SOP-8)"
      pinLabels={{ pin1: "OUTR", pin2: "OUTG", pin3: "OUTB", pin4: "GND", pin5: "DOUT", pin6: "DIN", pin7: "SET", pin8: "VDD" }} />
    <diode name="D1" layer="bottom" footprint="sma" pcbX={0} pcbY={5.2} manufacturerPartNumber="SS14 (40 V, 1 A Schottky)" />
    <resistor name="R1" layer="bottom" resistance="2.7k" footprint="0805" pcbX={-6.5} pcbY={3.4} />
    <capacitor name="C1" layer="bottom" capacitance="100nF" footprint="0805" pcbX={-6.5} pcbY={0.6} />
    <resistor name="R2" layer="bottom" resistance="33" footprint="0805" pcbX={6.5} pcbY={3.4} />
    <resistor name="R3" layer="bottom" resistance="33" footprint="0805" pcbX={6.5} pcbY={0.6} />
    <resistor name="R4" layer="bottom" resistance="68" footprint="0805" pcbX={0} pcbY={-7.4} />
    <resistor name="R5" layer="bottom" resistance="47" footprint="0805" pcbX={-5.4} pcbY={-6.6} />
    <resistor name="R6" layer="bottom" resistance="47" footprint="0805" pcbX={5.4} pcbY={-6.6} />

    {/* --- power: straight through, and into the board through D1 */}
    <trace from=".IN_V > .W" to="net.VBUS" />
    <trace from=".OUT_V > .W" to="net.VBUS" />
    <trace from=".IN_G > .W" to="net.GND" />
    <trace from=".OUT_G > .W" to="net.GND" />
    <trace from=".D1 > .anode" to="net.VBUS" />
    <trace from=".D1 > .cathode" to="net.VL" />
    <trace from=".R1 > .pin1" to="net.VL" />
    <trace from=".R1 > .pin2" to="net.VDD" />
    <trace from=".U1 > .VDD" to="net.VDD" />
    <trace from=".C1 > .pin1" to="net.VDD" />
    <trace from=".C1 > .pin2" to="net.GND" />
    <trace from=".U1 > .GND" to="net.GND" />

    {/* --- data in and out */}
    <trace from=".IN_D > .W" to=".R2 > .pin1" thickness={SIGNAL} />
    <trace from=".R2 > .pin2" to=".U1 > .DIN" thickness={SIGNAL} />
    <trace from=".U1 > .DOUT" to=".R3 > .pin1" thickness={SIGNAL} />
    <trace from=".R3 > .pin2" to=".OUT_D > .W" thickness={SIGNAL} />

    {/* --- the three strings: VL, a resistor, the LEDs, U1's output */}
    <trace from=".R4 > .pin1" to="net.VL" />
    <trace from=".R4 > .pin2" to=".LED4 > .pin1" />
    <trace from=".LED4 > .pin2" to=".LED5 > .pin1" />
    <trace from=".LED5 > .pin2" to=".LED6 > .pin1" />
    <trace from=".LED6 > .pin2" to=".LED7 > .pin1" />
    <trace from=".LED7 > .pin2" to=".U1 > .OUTR" />
    <trace from=".R5 > .pin1" to="net.VL" />
    <trace from=".R5 > .pin2" to=".LED1 > .pin1" />
    <trace from=".LED1 > .pin2" to=".LED2 > .pin1" />
    <trace from=".LED2 > .pin2" to=".LED3 > .pin1" />
    <trace from=".LED3 > .pin2" to=".U1 > .OUTG" />
    <trace from=".R6 > .pin1" to="net.VL" />
    <trace from=".R6 > .pin2" to=".LED8 > .pin1" />
    <trace from=".LED8 > .pin2" to=".LED9 > .pin1" />
    <trace from=".LED9 > .pin2" to=".LED10 > .pin1" />
    <trace from=".LED10 > .pin2" to=".U1 > .OUTB" />

    {/* --- silkscreen, on the back where the wires go in */}
    {PADS.map(([name, label, x]) => (
      <silkscreentext key={`s${name}`} text={label} pcbX={x} pcbY={PAD_Y - 2.1} layer="bottom" />
    ))}
    <silkscreentext text="IN" pcbX={-5.5} pcbY={PAD_Y - 4.1} layer="bottom" />
    <silkscreentext text="OUT" pcbX={5.5} pcbY={PAD_Y - 4.1} layer="bottom" />
    <silkscreentext text="GLOAM STEP A" pcbX={0} pcbY={-10.6} layer="bottom" />
  </board>
)
