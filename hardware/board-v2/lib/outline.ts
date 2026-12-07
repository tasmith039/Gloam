// The board's outline and rod holes, matching hardware/spotlight-v2/spotlight_v2.py:
// the body's bore is a hexagon 76 mm across the flats (flats at top and bottom, corners rounded r 2),
// and the board is that shrunk by 1 mm all round: 74 mm across the flats, corners r 1.
export const BOARD_AF = 74
export const CORNER_R = 1
export const ROD_R = 37
export const ROD_HOLES: [number, number][] = [60, 120, 240, 300].map((a) => [
  round(ROD_R * Math.cos((a * Math.PI) / 180)),
  round(ROD_R * Math.sin((a * Math.PI) / 180)),
])

function round(v: number) {
  return Math.round(v * 1000) / 1000
}

export function boardOutline(af = BOARD_AF, rc = CORNER_R, segs = 6) {
  // corner centres sit on a hexagon (af - 2 rc) across the flats; corners at 0, 60, ... deg
  const rCentre = (af / 2 - rc) / Math.cos(Math.PI / 6)
  const pts: { x: number; y: number }[] = []
  for (let k = 0; k < 6; k++) {
    const a = (k * 60 * Math.PI) / 180
    const cx = rCentre * Math.cos(a)
    const cy = rCentre * Math.sin(a)
    for (let s = 0; s <= segs; s++) {
      const t = a - Math.PI / 6 + (s / segs) * (Math.PI / 3)
      pts.push({ x: round(cx + rc * Math.cos(t)), y: round(cy + rc * Math.sin(t)) })
    }
  }
  return pts
}
