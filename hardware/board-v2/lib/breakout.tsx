// Breakout for ad-hoc parts, above the XIAO: 5 rows of 2.54 mm holes, 8 columns. Seen from the top, from the
// XIAO up:
//   the eight spare XIAO pins (D3-D10)
//   8 x 3.3 V
//   the I2C bus: 3 x SDA and 3 x SCL, with a gap between them (D4 and D5 are the same two signals)
//   8 x GND
//   3 x 5 V and 3 x 12 V, with a gap between them
// So an I2C part gets its own SDA, SCL, 3.3 V and ground holes, a pull-up can stand between a bus hole and the 3.3 V
// hole below it (or between D3 and the 3.3 V hole above it, for 1-Wire), and the 5 V and 12 V holes sit next to
// ground only. Nothing here is fitted for any of the lights.
import { TEXT } from "./silk"

export const P = 2.54
const col = (i: number) => (i - 3.5) * P
export const ROW = { gpio: -2 * P, v33: -P, i2c: 0, gnd: P, top: 2 * P }

// spare XIAO pins in board order: the XIAO name, the ESP32-C6 GPIO, the net, and what it's also good for
export const GPIO: [string, number, string, string][] = [
  ["D3", 21, "D3", ""], ["D4", 22, "SDA", "SDA"], ["D5", 23, "SCL", "SCL"], ["D6", 16, "D6", "TX"],
  ["D7", 17, "D7", "RX"], ["D8", 19, "D8", ""], ["D9", 20, "D9", ""], ["D10", 18, "D10", ""],
]

type Pin = [string, string, number, number]   // [port name, net, x, y]
export const BREAKOUT_PINS: Pin[] = [
  ...GPIO.map(([d, , net], i): Pin => [d, net, col(i), ROW.gpio]),
  ...[0, 1, 2, 3, 4, 5, 6, 7].map((i): Pin => [`V33_${i + 1}`, "V3V3", col(i), ROW.v33]),
  ...[0, 1, 2].map((i): Pin => [`SDA_${i + 1}`, "SDA", col(i), ROW.i2c]),
  ...[5, 6, 7].map((i): Pin => [`SCL_${i - 4}`, "SCL", col(i), ROW.i2c]),
  ...[0, 1, 2, 3, 4, 5, 6, 7].map((i): Pin => [`GND_${i + 1}`, "GND", col(i), ROW.gnd]),
  ...[0, 1, 2].map((i): Pin => [`V5_${i + 1}`, "V5", col(i), ROW.top]),
  ...[5, 6, 7].map((i): Pin => [`V12_${i - 4}`, "V12", col(i), ROW.top]),
]

const LABEL_X = col(0) - 2.9   // row names, left of the block
// under the D names, what else those pins do: D4 and D5 are the I2C bus (named in full on their own row), D6 and D7
// the UART. Spread out so separate labels don't read as one word.
const ALT: [string, number][] = [["I2C", (col(1) + col(2)) / 2], ["TX", col(3)], ["RX", col(4)]]
// [text, x, y]: row names on the left, and pairs of names in the gaps, each beside its own holes
const LABELS: [string, number, number][] = [
  ["5V", -1.75, ROW.top], ["12V", 1.55, ROW.top],
  ["SDA", -1.5, ROW.i2c], ["SCL", 1.5, ROW.i2c],
  ["GND", LABEL_X, ROW.gnd], ["3V3", LABEL_X, ROW.v33],
]

export const Breakout = (props: { name: string; pcbX: number; pcbY: number }) => (
  <chip
    name={props.name}
    pcbX={props.pcbX}
    pcbY={props.pcbY}
    manufacturerPartNumber="2.54 mm holes for ad-hoc parts (not fitted)"
    pinLabels={Object.fromEntries(BREAKOUT_PINS.map(([label], i) => [`pin${i + 1}`, label]))}
    footprint={
      <footprint>
        {BREAKOUT_PINS.map(([_, __, x, y], i) => (
          <platedhole key={i} portHints={[`pin${i + 1}`]} pcbX={x} pcbY={y} shape="circle"
            holeDiameter="1.0mm" outerDiameter="1.7mm" />
        ))}
        {LABELS.map(([t, x, y]) => (
          <silkscreentext key={t} text={t} pcbX={x} pcbY={y} fontSize={TEXT} />
        ))}
        {GPIO.map(([d], i) => (
          <silkscreentext key={d} text={d} pcbX={col(i)} pcbY={ROW.gpio - 1.55} fontSize={TEXT} />
        ))}
        {ALT.map(([t, x]) => (
          <silkscreentext key={t} text={t} pcbX={x} pcbY={ROW.gpio - 2.65} fontSize={TEXT} />
        ))}
      </footprint>
    }
  />
)

// Board-level extras: the same labels on the back, with the GPIO numbers that ESPHome wants in place of the XIAO
// names, and keepouts under the labels so no trace or via lands on them.
export const BreakoutBack = (props: { pcbX: number; pcbY: number }) => {
  const at = (x: number, y: number) => ({ pcbX: props.pcbX + x, pcbY: props.pcbY + y })
  const both = ["top", "bottom"]
  return (
    <>
      {LABELS.map(([t, x, y]) => (
        <silkscreentext key={`b${t}`} text={t} {...at(x, y)} layer="bottom" fontSize={TEXT} />
      ))}
      {/* keep copper off the labels, and nothing between the 5 V / 12 V holes and the ground row */}
      <keepout shape="rect" {...at(0, ROW.top)} width={5.4} height={1.6} layers={both} />
      <keepout shape="rect" {...at(0, ROW.i2c)} width={5.4} height={1.6} layers={both} />
      <keepout shape="rect" {...at(LABEL_X, ROW.gnd)} width={3.2} height={1.6} layers={both} />
      <keepout shape="rect" {...at(LABEL_X, ROW.v33)} width={3.2} height={1.6} layers={both} />
      <keepout shape="rect" {...at(0, (ROW.top + ROW.gnd) / 2)} width={8 * P} height={0.5} layers={both} />
      {GPIO.map(([d, gpio], i) => (
        <silkscreentext key={d} text={String(gpio)} {...at(col(i), ROW.gpio - 1.55)} layer="bottom" fontSize={TEXT} />
      ))}
      <silkscreentext text="GPIO" {...at(0, ROW.gpio - 2.75)} layer="bottom" fontSize={TEXT} />
    </>
  )
}
