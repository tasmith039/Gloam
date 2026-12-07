// Runs @tscircuit/checks' full DRC on out/circuit.json (written by scripts/build.tsx).
//
// The checker measures a trace against a keepout's bounding box, so a round keepout (the rods' and spacers') counts
// as a square, and a trace passing its corner diagonally is flagged though it's clear of the circle. Those findings
// are measured again here against the real circle: clear ones are listed as false positives, not errors.
import { readFileSync } from "node:fs"
import { runAllChecks } from "@tscircuit/checks"

const json: any[] = JSON.parse(readFileSync("out/circuit.json", "utf8"))
const found: any[] = await runAllChecks(json)

const keepouts = json.filter((e) => e.type === "pcb_keepout")
const ROUND_KEEPOUT = /pcb_keepout_(\d+)$/
function circleGap(e: any): number | null {
  const m = String(e.pcb_trace_error_id ?? "").match(ROUND_KEEPOUT)
  if (!m) return null
  const k = keepouts.find((k) => k.pcb_keepout_id === `pcb_keepout_${m[1]}`)
  const t = json.find((t) => t.type === "pcb_trace" && t.pcb_trace_id === e.pcb_trace_id)
  if (!k || k.shape !== "circle" || !t) return null
  let gap = Infinity
  const r = t.route
  for (let i = 0; i + 1 < r.length; i++) {
    const a = r[i], b = r[i + 1]
    if (a.route_type !== "wire" || b.route_type !== "wire" || !k.layers?.includes(a.layer)) continue
    const dx = b.x - a.x, dy = b.y - a.y, L = dx * dx + dy * dy
    const s = L ? Math.max(0, Math.min(1, ((k.center.x - a.x) * dx + (k.center.y - a.y) * dy) / L)) : 0
    gap = Math.min(gap, Math.hypot(a.x + s * dx - k.center.x, a.y + s * dy - k.center.y) - k.radius - (a.width ?? 0.3) / 2)
  }
  return gap
}

const falsePositives: string[] = []
const findings = found.filter((e) => {
  if (e.type !== "pcb_trace_error") return true
  const gap = circleGap(e)
  if (gap === null || gap <= 0) return true
  falsePositives.push(`${e.message}: ${gap.toFixed(2)} mm clear of the round keepout`)
  return false
})

const byType = new Map<string, number>()
for (const e of findings) byType.set(e.type, (byType.get(e.type) ?? 0) + 1)
console.log(`DRC: ${findings.length} findings`)
for (const [t, n] of byType) console.log(`  ${t}: ${n}`)
for (const e of findings) {
  if (/warning/.test(e.type) && process.argv[2] !== "-v") continue
  console.log(`${e.type}: ${e.message}`)
}
for (const f of falsePositives) console.log(`false positive (round keepout checked as a square): ${f}`)
process.exit(findings.some((e) => !/warning/.test(e.type)) ? 1 : 0)
