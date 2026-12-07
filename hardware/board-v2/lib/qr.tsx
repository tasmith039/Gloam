// A QR code in silkscreen. The light squares and the quiet zone round them are printed and the dark squares are left
// as bare solder mask, so it reads as an ordinary dark-on-light code. Each row's light squares are drawn as strokes
// one square wide, stopped half a square short of each end so the round ends land on the square's edges.
//
// Gerbers draw every layer as seen from the top, so on the back the columns are mirrored here to read the right way
// round from behind.
import QRCode from "qrcode"

export const QR_QUIET = 2   // light squares round the code; the standard asks for 4, phones read 2 easily
const QR_OVERLAP = 0.02     // each row's strokes a hair wider than the row, so no seam can open between rows

// The code's squares, row by row from the top as it is read, true for dark.
export const qrModules = (text: string): boolean[][] => {
  const { modules } = QRCode.create(text, { errorCorrectionLevel: "M" })
  return Array.from({ length: modules.size }, (_, r) => Array.from({ length: modules.size }, (_, c) => !!modules.get(r, c)))
}

// [x1, x2, y] for each stroke, in board millimetres, centred on (cx, cy): the light runs, quiet zone included.
export const qrStrokes = (text: string, cx: number, cy: number, module: number, layer: "top" | "bottom") => {
  const dark = qrModules(text)
  const n = dark.length + 2 * QR_QUIET
  const isDark = (r: number, c: number) => dark[r - QR_QUIET]?.[c - QR_QUIET] ?? false
  const side = n * module
  const out: [number, number, number][] = []
  for (let r = 0; r < n; r++) {
    const y = cy + side / 2 - (r + 0.5) * module
    for (let c = 0; c < n; ) {
      if (isDark(r, c)) { c++; continue }
      let e = c
      while (e + 1 < n && !isDark(r, e + 1)) e++
      // read columns c..e; on the back they run right to left across the board
      const [a, b] = layer === "bottom" ? [n - 1 - e, n - 1 - c] : [c, e]
      const x0 = cx - side / 2 + a * module, x1 = cx - side / 2 + (b + 1) * module
      out.push([x0 + module / 2, Math.max(x0 + module / 2 + 0.001, x1 - module / 2), y])
      c = e + 1
    }
  }
  return { strokes: out, side, modules: dark.length }
}

export const QrSilk = (props: { text: string; pcbX: number; pcbY: number; module: number; layer: "top" | "bottom" }) => {
  const { strokes } = qrStrokes(props.text, props.pcbX, props.pcbY, props.module, props.layer)
  return (
    <>
      {strokes.map(([x1, x2, y], i) => (
        <silkscreenpath key={i} layer={props.layer} strokeWidth={`${props.module + QR_OVERLAP}mm`}
          route={[{ x: x1, y }, { x: x2, y }]} />
      ))}
    </>
  )
}
