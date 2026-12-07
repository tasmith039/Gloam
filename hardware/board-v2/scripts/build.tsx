// Renders the board, autoroutes it, and writes:
//   out/circuit.json, out/gerbers/*, out/spotlight-v2-gerbers.zip, out/pcb-top.svg, out/pcb-bottom.svg,
//   out/schematic.svg, out/placement.json (for the 3D model)
// Run: npm run build
import fs from "node:fs"
import path from "node:path"
import { Circuit } from "tscircuit"
import { convertCircuitJsonToGerberFiles } from "circuit-json-to-gerber"
import { convertCircuitJsonToPcbSvg, convertCircuitJsonToSchematicSvg } from "circuit-to-svg"
import JSZip from "jszip"
import { Resvg } from "@resvg/resvg-js"
import Board from "../index"
import { SILK_MIN_STROKE } from "./silk-text"
import { netPieces, straighten } from "./straighten"

const OUT = path.join(import.meta.dirname, "..", "out")
fs.mkdirSync(path.join(OUT, "gerbers"), { recursive: true })

const circuit = new Circuit()
circuit.add(<Board />)
await circuit.renderUntilSettled()
const json: any[] = circuit.getCircuitJson()

// The autorouter sometimes leaves a spike: a point a fraction of a millimetre past a corner, where the trace doubles
// back. That's an acid trap and a weak spot, so drop the point and let the trace run straight past it.
let spikes = 0
for (const t of json.filter((e) => e.type === "pcb_trace")) {
  const r = t.route
  for (let i = 1; i + 1 < r.length; i++) {
    const a = r[i - 1], b = r[i], c = r[i + 1]
    if ([a, b, c].some((p) => p.route_type !== "wire") || a.layer !== b.layer || b.layer !== c.layer) continue
    const ux = b.x - a.x, uy = b.y - a.y, vx = c.x - b.x, vy = c.y - b.y
    const lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy)
    if (lu < 1e-6 || lv < 1e-6) continue
    if ((ux * vx + uy * vy) / (lu * lv) < -0.1 && Math.min(lu, lv) < 0.5) {   // turns back by more than ~96 degrees
      r.splice(i, 1)
      i = Math.max(0, i - 2)
      spikes++
    }
  }
}
console.log(`removed ${spikes} trace spikes`)

// Straighten the autorouter's steps and jogs (see straighten.ts), keeping every clearance.
const piecesBefore = netPieces(json)
const straight = straighten(json)
console.log(`straightened the traces: ${straight.before} route points down to ${straight.after}, ${straight.squared} off-angle segments squared up`)
for (const [net, n] of netPieces(json))
  if (n > (piecesBefore.get(net) ?? 1)) throw new Error(`straightening split ${net} into ${n} pieces (was ${piecesBefore.get(net)})`)

// It also leaves the odd corner a few degrees short of square, which is an acid trap too. Cut each corner whose
// inside angle is under 90 degrees with a short chamfer, 0.3 mm along each leg: that makes two obtuse corners, and
// it stays inside the corner, so the trace doesn't move toward anything outside it.
const CHAMFER = 0.3
let chamfered = 0
for (const t of json.filter((e) => e.type === "pcb_trace")) {
  const r = t.route
  for (let i = 1; i + 1 < r.length; i++) {
    const a = r[i - 1], b = r[i], c = r[i + 1]
    if ([a, b, c].some((p) => p.route_type !== "wire") || a.layer !== b.layer || b.layer !== c.layer) continue
    const ux = a.x - b.x, uy = a.y - b.y, vx = c.x - b.x, vy = c.y - b.y
    const lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy)
    if (lu < 2 * CHAMFER || lv < 2 * CHAMFER) continue
    if ((ux * vx + uy * vy) / (lu * lv) <= 0) continue                      // 90 degrees or more inside: fine
    const at = (dx: number, dy: number, l: number) => ({ ...b, x: b.x + (dx / l) * CHAMFER, y: b.y + (dy / l) * CHAMFER })
    r.splice(i, 1, at(ux, uy, lu), at(vx, vy, lv))
    i++
    chamfered++
  }
}
console.log(`chamfered ${chamfered} acute trace corners`)
fs.writeFileSync(path.join(OUT, "circuit.json"), JSON.stringify(json))

const errors = json.filter((e) => String(e.type).includes("error"))
const warnings = json.filter((e) => String(e.type).includes("warning"))
const traces = json.filter((e) => e.type === "pcb_trace")
const vias = json.filter((e) => e.type === "pcb_via")
console.log(`components ${json.filter((e) => e.type === "source_component").length}, pcb traces ${traces.length}, vias ${vias.length}`)
console.log(`errors ${errors.length}, warnings ${warnings.length}`)
for (const e of errors.slice(0, 40)) console.log("ERROR", e.type, e.message ?? "")
for (const w of warnings.slice(0, 20)) console.log("WARN ", w.type, w.message ?? "")

const files: Record<string, string> = convertCircuitJsonToGerberFiles(json as any)
// The writer strokes silkscreen text at 9 % of its size (0.11 mm for 1.2 mm text) and draws outlines at their own
// 0.1 mm. JLCPCB's thinnest silkscreen line is 0.15 mm, so widen any thinner silkscreen aperture to that.
for (const name of Object.keys(files).filter((n) => /SilkScreen/.test(n))) {
  files[name] = files[name].replace(/%ADD(\d+)C,([0-9.]+)\*%/g, (m, d, w) =>
    +w < SILK_MIN_STROKE ? `%ADD${d}C,${SILK_MIN_STROKE.toFixed(6)}*%` : m)
}
// The zip holds only what the fab makes the board from. The fab layer (part outlines for assembly) and the paste
// layers (empty: every part is through-hole) stay in out/gerbers, so a fab can't mistake one for silkscreen.
const zip = new JSZip()
const forFab = (name: string) => !/_Fab|_Paste/.test(name)
for (const [name, body] of Object.entries(files)) {
  fs.writeFileSync(path.join(OUT, "gerbers", name), body)
  if (forFab(name)) zip.file(name, body)
}
fs.writeFileSync(path.join(OUT, "spotlight-v2-gerbers.zip"), await zip.generateAsync({ type: "nodebuffer" }))
console.log("gerber files:", Object.keys(files).join(", "))
console.log("in the zip:", Object.keys(files).filter(forFab).join(", "))

fs.writeFileSync(path.join(OUT, "pcb-top.svg"), convertCircuitJsonToPcbSvg(json as any))
try {
  fs.writeFileSync(path.join(OUT, "pcb-bottom.svg"), convertCircuitJsonToPcbSvg(json as any, { layer: "bottom" } as any))
} catch (e) {
  console.log("bottom svg:", String(e))
}
fs.writeFileSync(path.join(OUT, "schematic.svg"), convertCircuitJsonToSchematicSvg(json as any))
for (const name of ["pcb-top", "pcb-bottom", "schematic"]) {
  const f = path.join(OUT, `${name}.svg`)
  if (!fs.existsSync(f)) continue
  const png = new Resvg(fs.readFileSync(f, "utf8"), { fitTo: { mode: "width", value: 1400 }, background: "#ffffff" }).render().asPng()
  fs.writeFileSync(path.join(OUT, `${name}.png`), png)
}

// where each part sits, for the 3D model
const comps = json.filter((e) => e.type === "pcb_component")
const src = Object.fromEntries(json.filter((e) => e.type === "source_component").map((c) => [c.source_component_id, c]))
const placement = comps.map((c) => ({
  name: src[c.source_component_id]?.name, x: c.center.x, y: c.center.y, rotation: c.rotation, layer: c.layer,
  width: c.width, height: c.height,
}))
fs.writeFileSync(path.join(OUT, "placement.json"), JSON.stringify(placement, null, 2))
