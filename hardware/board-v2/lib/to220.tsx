// A TO-220 MOSFET laid flat, metal tab UP: its legs bend down 90 degrees, 3.5 mm out from the body, into a column
// of holes at 2.54 mm. The body lies toward -X. It's laid flat because standing it's taller than the 17 mm between
// the board and the divider. Seen from the top, with the tab up, the holes read G, D, S from +Y down.
import { TEXT } from "./silk"

const PINS: [string, number][] = [["G", 2.54], ["D", 0], ["S", -2.54]]
const BODY = { x0: -19.1, x1: -3.5, y: 5.1, plastic: -12.7 }   // 9.2 mm of plastic, then 6.4 mm of tab

export const To220Flat = (props: { name: string; pcbX: number; pcbY: number; mpn: string }) => {
  const { x0, x1, y, plastic } = BODY
  return (
    <chip
      name={props.name}
      pcbX={props.pcbX}
      pcbY={props.pcbY}
      manufacturerPartNumber={props.mpn}
      pinLabels={Object.fromEntries(PINS.map(([label], i) => [`pin${i + 1}`, label]))}
      footprint={
        <footprint>
          {PINS.map(([_, py], i) => (
            <platedhole
              key={i}
              portHints={[`pin${i + 1}`]}
              pcbX={0}
              pcbY={py}
              shape={i === 0 ? "circular_hole_with_rect_pad" : "circle"}
              holeDiameter="1.2mm"
              outerDiameter="2.1mm"
              {...(i === 0 ? { rectPadWidth: "2.1mm", rectPadHeight: "2.1mm" } : {})}
            />
          ))}
          <silkscreenpath route={[{ x: x1, y }, { x: x0, y }, { x: x0, y: -y }, { x: x1, y: -y }, { x: x1, y }]} />
          <silkscreenpath route={[{ x: plastic, y }, { x: plastic, y: -y }]} />
          {PINS.map(([label, py]) => (
            <silkscreentext key={label} text={label} pcbX={-2.4} pcbY={py} fontSize={TEXT} />
          ))}
          <silkscreentext text={props.name} pcbX={-8.1} pcbY={2.2} fontSize={TEXT} />
          <silkscreentext text="tab up" pcbX={-8.1} pcbY={0} fontSize={TEXT} />
          <silkscreentext text="MR16 only" pcbX={-8.1} pcbY={-2.2} fontSize={TEXT} />
        </footprint>
      }
    />
  )
}
