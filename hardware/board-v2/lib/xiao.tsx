// Seeed XIAO ESP32-C6 on two 7-pin female headers (2.54 mm pitch, rows 15.24 mm apart), seen from the top
// with its USB-C end toward +Y. Left column top to bottom: D0..D6; right column bottom to top: D7..D10,
// 3V3, GND, 5V.
import { TEXT } from "./silk"
const PINS: [string, number, number][] = [
  ["D0", -7.62, 7.62], ["D1", -7.62, 5.08], ["D2", -7.62, 2.54], ["D3", -7.62, 0],
  ["D4", -7.62, -2.54], ["D5", -7.62, -5.08], ["D6", -7.62, -7.62],
  ["D7", 7.62, -7.62], ["D8", 7.62, -5.08], ["D9", 7.62, -2.54], ["D10", 7.62, 0],
  ["V3V3", 7.62, 2.54], ["GND", 7.62, 5.08], ["V5", 7.62, 7.62],
]
export const XIAO_PINS = PINS

export const XiaoSocket = (props: { name: string; pcbX: number; pcbY: number }) => (
  <chip
    name={props.name}
    pcbX={props.pcbX}
    pcbY={props.pcbY}
    manufacturerPartNumber="Seeed XIAO ESP32-C6 on 2 x 7-pin female headers"
    pinLabels={Object.fromEntries(PINS.map(([label], i) => [`pin${i + 1}`, label]))}
    footprint={
      <footprint>
        {PINS.map(([_, x, y], i) => (
          <platedhole
            key={i}
            portHints={[`pin${i + 1}`]}
            pcbX={x}
            pcbY={y}
            shape={i === 0 ? "circular_hole_with_rect_pad" : "circle"}
            holeDiameter="1.0mm"
            outerDiameter="1.7mm"
            {...(i === 0 ? { rectPadWidth: "1.7mm", rectPadHeight: "1.7mm" } : {})}
          />
        ))}
        <silkscreenpath route={[{ x: -8.9, y: 10.5 }, { x: 8.9, y: 10.5 }, { x: 8.9, y: -10.5 }, { x: -8.9, y: -10.5 }, { x: -8.9, y: 10.5 }]} />
        <silkscreentext text="USB" pcbX={0} pcbY={9.2} fontSize={TEXT} />
      </footprint>
    }
  />
)
