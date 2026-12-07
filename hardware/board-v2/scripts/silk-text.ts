// tscircuit's vector silkscreen text, laid out exactly as circuit-json-to-gerber does it. Shared by the board page
// (which draws it) and the review (which measures it).
import { glyphAdvanceRatio, glyphWidthRatio, letterSpacingRatio, lineAlphabet, spaceWidthRatio, strokeWidthRatio }
  from "@tscircuit/alphabet"

const r3 = (n: number) => Math.round(n * 1000) / 1000

// JLCPCB wants silkscreen lines at least 0.15 mm wide. The Gerber writer strokes text at 9 % of its height (0.09 mm
// for 1 mm text), so scripts/build.tsx widens every thinner silkscreen line to this in the Gerbers.
export const SILK_MIN_STROKE = 0.15
export const textStroke = (fontSize: number) => Math.max(SILK_MIN_STROKE, fontSize * strokeWidthRatio)

export function textLines(t: any): [number, number, number, number][] {
  const fs = t.font_size, cap = fs * 0.7, sp = fs * letterSpacingRatio
  const adv = (c: string) => (c === " " ? fs * spaceWidthRatio : fs * ((glyphAdvanceRatio as any)[c] ?? glyphWidthRatio))
  const w = [...t.text].reduce((s, c) => s + adv(c), 0) + Math.max(0, t.text.length - 1) * sp
  let x = t.anchor_position.x, y = t.anchor_position.y
  const shift: Record<string, [number, number]> = {   // (x, y) shifts, in text widths and cap heights
    top_left: [0, 0], top_center: [-0.5, 0], top_right: [-1, 0], center_right: [0, -0.5], center_left: [-1, -0.5],
    bottom_left: [0, -1], bottom_center: [-0.5, -1], bottom_right: [-1, -1],
  }
  const [sx, sy] = shift[t.anchor_alignment] ?? [-0.5, -0.5]
  x += sx * w
  y += sy * cap
  const cx = x + w / 2, cy = y + cap / 2
  const mirror = t.is_mirrored ?? t.layer === "bottom"
  const rot = (((t.ccw_rotation ?? 0) * Math.PI) / 180) * (mirror ? -1 : 1)
  const tf = (px: number, py: number): [number, number] => {
    // rotate about the text's centre, then mirror it (bottom side), as the Gerber writer does
    const dx = px - cx, dy = py - cy
    const rx = dx * Math.cos(rot) - dy * Math.sin(rot), ry = dx * Math.sin(rot) + dy * Math.cos(rot)
    return [cx + (mirror ? -rx : rx), cy + ry]
  }
  const out: [number, number, number, number][] = []
  for (const c of t.text) {
    for (const s of (lineAlphabet as any)[c] ?? []) {
      const [a, b] = tf(x + s.x1 * cap, y + s.y1 * cap), [e, f] = tf(x + s.x2 * cap, y + s.y2 * cap)
      out.push([r3(a), r3(b), r3(e), r3(f)])
    }
    x += adv(c) + sp
  }
  return out
}
