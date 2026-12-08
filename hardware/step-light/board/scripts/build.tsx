// Renders the step board, autoroutes it, and writes:
//   out/circuit.json, out/gerbers/*, out/step-board-gerbers.zip, out/pcb-top.svg/png, out/pcb-bottom.svg/png,
//   out/placement.json (for the step light's 3D model), out/bom-jlcpcb.csv and out/cpl-jlcpcb.csv (for an
//   assembled order)
// Run: npm run build
//
// Unlike the V2 board's build, it doesn't straighten the autorouter's traces: board-v2's straightener only knows
// through-hole pads, and on this board it ran traces over the surface-mount pads. Only the spikes go.
import fs from "node:fs"
import path from "node:path"
import { Circuit } from "tscircuit"
import { convertCircuitJsonToGerberFiles } from "circuit-json-to-gerber"
import { convertCircuitJsonToPcbSvg } from "circuit-to-svg"
import JSZip from "jszip"
import { Resvg } from "@resvg/resvg-js"
import Board, { LEDS } from "../index"

const SILK_MIN_STROKE = 0.15   // JLCPCB's thinnest silkscreen line
const OUT = path.join(import.meta.dirname, "..", "out")
fs.mkdirSync(path.join(OUT, "gerbers"), { recursive: true })

const circuit = new Circuit()
circuit.add(<Board />)
await circuit.renderUntilSettled()
const json: any[] = circuit.getCircuitJson()

// drop the autorouter's spikes (a point just past a corner where the trace doubles back)
let spikes = 0
for (const t of json.filter((e) => e.type === "pcb_trace")) {
  const r = t.route
  for (let i = 1; i + 1 < r.length; i++) {
    const a = r[i - 1], b = r[i], c = r[i + 1]
    if ([a, b, c].some((p) => p.route_type !== "wire") || a.layer !== b.layer || b.layer !== c.layer) continue
    const ux = b.x - a.x, uy = b.y - a.y, vx = c.x - b.x, vy = c.y - b.y
    const lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy)
    if (lu < 1e-6 || lv < 1e-6) continue
    if ((ux * vx + uy * vy) / (lu * lv) < -0.1 && Math.min(lu, lv) < 0.5) {
      r.splice(i, 1)
      i = Math.max(0, i - 2)
      spikes++
    }
  }
}
console.log(`removed ${spikes} trace spikes`)
fs.writeFileSync(path.join(OUT, "circuit.json"), JSON.stringify(json))

const errors = json.filter((e) => String(e.type).includes("error"))
const warnings = json.filter((e) => String(e.type).includes("warning"))
console.log(`components ${json.filter((e) => e.type === "source_component").length}, pcb traces ${json.filter((e) => e.type === "pcb_trace").length}, vias ${json.filter((e) => e.type === "pcb_via").length}`)
console.log(`errors ${errors.length}, warnings ${warnings.length}`)
for (const e of errors.slice(0, 40)) console.log("ERROR", e.type, e.message ?? "")
for (const w of warnings.slice(0, 20)) console.log("WARN ", w.type, w.message ?? "")

const files: Record<string, string> = convertCircuitJsonToGerberFiles(json as any)
for (const name of Object.keys(files).filter((n) => /SilkScreen/.test(n))) {
  files[name] = files[name].replace(/%ADD(\d+)C,([0-9.]+)\*%/g, (m, d, w) =>
    +w < SILK_MIN_STROKE ? `%ADD${d}C,${SILK_MIN_STROKE.toFixed(6)}*%` : m)
}
// The zip holds what the fab makes the board from; the paste layers go in too, for a stencil or an assembled order.
const zip = new JSZip()
const forFab = (name: string) => !/_Fab/.test(name)
for (const [name, body] of Object.entries(files)) {
  fs.writeFileSync(path.join(OUT, "gerbers", name), body)
  if (forFab(name)) zip.file(name, body)
}
fs.writeFileSync(path.join(OUT, "step-board-gerbers.zip"), await zip.generateAsync({ type: "nodebuffer" }))
console.log("gerber files:", Object.keys(files).join(", "))

fs.writeFileSync(path.join(OUT, "pcb-top.svg"), convertCircuitJsonToPcbSvg(json as any))
fs.writeFileSync(path.join(OUT, "pcb-bottom.svg"), convertCircuitJsonToPcbSvg(json as any, { layer: "bottom" } as any))
for (const name of ["pcb-top", "pcb-bottom"]) {
  const png = new Resvg(fs.readFileSync(path.join(OUT, `${name}.svg`), "utf8"), { fitTo: { mode: "width", value: 900 }, background: "#ffffff" }).render().asPng()
  fs.writeFileSync(path.join(OUT, `${name}.png`), png)
}

// where each part sits, for the 3D model, and the assembly files
const comps = json.filter((e) => e.type === "pcb_component")
const src = Object.fromEntries(json.filter((e) => e.type === "source_component").map((c) => [c.source_component_id, c]))
const placement = comps.map((c) => ({
  name: src[c.source_component_id]?.name, x: c.center.x, y: c.center.y, rotation: c.rotation, layer: c.layer,
  width: c.width, height: c.height,
}))
fs.writeFileSync(path.join(OUT, "placement.json"), JSON.stringify(placement, null, 2))

// JLCPCB's assembly BOM and pick-and-place (CPL). The LCSC part numbers are left for you to pick: choose a 2835 LED
// whose big pad is the anode, and check the rotations in JLCPCB's preview, which differ from maker to maker.
const PARTS: Record<string, { comment: string; footprint: string }> = {
  U1: { comment: "WS2811 LED driver", footprint: "SOP-8" },
  D1: { comment: "SS14 Schottky 40V 1A", footprint: "SMA" },
  R1: { comment: "2.7k 0805", footprint: "0805" },
  C1: { comment: "100nF 50V X7R 0805", footprint: "0805" },
  R2: { comment: "33R 0805", footprint: "0805" },
  R3: { comment: "33R 0805", footprint: "0805" },
  R4: { comment: "68R 0805", footprint: "0805" },
  R5: { comment: "47R 0805", footprint: "0805" },
  R6: { comment: "47R 0805", footprint: "0805" },
}
for (const l of LEDS)
  PARTS[l.name] = { comment: l.kind === "amber" ? "2835 LED amber 590nm" : "2835 LED warm white 2700K CRI90", footprint: "LED-2835" }
const groups = new Map<string, string[]>()
for (const [ref, p] of Object.entries(PARTS)) {
  const k = `${p.comment}|${p.footprint}`
  groups.set(k, [...(groups.get(k) ?? []), ref])
}
const bom = ["Comment,Designator,Footprint,LCSC Part #"]
for (const [k, refs] of groups) {
  const [comment, footprint] = k.split("|")
  bom.push(`"${comment}","${refs.join(",")}","${footprint}",`)
}
fs.writeFileSync(path.join(OUT, "bom-jlcpcb.csv"), bom.join("\n") + "\n")
const cpl = ["Designator,Mid X,Mid Y,Layer,Rotation"]
for (const p of placement.filter((p) => p.name && PARTS[p.name]))
  cpl.push(`${p.name},${p.x.toFixed(3)}mm,${p.y.toFixed(3)}mm,${p.layer === "bottom" ? "Bottom" : "Top"},${Math.round(p.rotation ?? 0)}`)
fs.writeFileSync(path.join(OUT, "cpl-jlcpcb.csv"), cpl.join("\n") + "\n")
console.log(`BOM ${groups.size} lines, CPL ${cpl.length - 1} parts`)
