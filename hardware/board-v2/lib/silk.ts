// Silkscreen text sizes. tscircuit's characters stand 0.7 x the font size, and JLCPCB wants them at least 0.8 mm
// tall, so nothing goes below 1.2 mm (0.84 mm characters). The Gerber writer strokes text at 9 % of its size;
// scripts/build.tsx widens those strokes to JLCPCB's 0.15 mm minimum line.
import { glyphAdvanceRatio, glyphWidthRatio, letterSpacingRatio, spaceWidthRatio } from "@tscircuit/alphabet"

export const TEXT = "1.2mm"
export const BIG = "1.4mm"     // the connector's wiring labels
export const TITLE = "1.6mm"

// The width the Gerber writer gives a label. Its anchor names are back to front (its "center_left" ends the text at
// the anchor), so every label here is centred, and these line one up on an edge instead.
export const textWidth = (text: string, size = TEXT) => {
  const fs = parseFloat(size)
  const adv = (c: string) => fs * (c === " " ? spaceWidthRatio : ((glyphAdvanceRatio as any)[c] ?? glyphWidthRatio))
  return [...text].reduce((w, c) => w + adv(c), 0) + Math.max(0, text.length - 1) * fs * letterSpacingRatio
}
export const startAt = (x: number, text: string, size = TEXT) => x + textWidth(text, size) / 2
export const endAt = (x: number, text: string, size = TEXT) => x - textWidth(text, size) / 2
