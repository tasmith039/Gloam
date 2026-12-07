// Writes out/signal_flow.html: the board in 3D with each signal's path lit up and moving, hop by hop, and the parts
// it passes through. Pick a signal (12 V in, 5 V, the lights' supply, LED data, the MR16 switch, the NTC, the
// breakout, ground) to see its copper on both faces, which way it flows, and what it touches.
//
// The copper is out/circuit.json's own traces, grouped into nets by tscircuit's connectivity map, and the flow runs
// outward from each hop's source pins along the traces. The board and the parts are the build guide's: their 3D code
// is taken from scripts/board-page.html and their data from out/board_viewer.html, so run `npm run page` first.
// Run: npm run signals
import { readFileSync, writeFileSync } from "node:fs"
import { SIGNALS } from "./signals"

const cj: any[] = JSON.parse(readFileSync("out/circuit.json", "utf8"))
const of = (t: string) => cj.filter((e) => e.type === t)
const r3 = (n: number) => Math.round(n * 1000) / 1000

// ---------------------------------------------------------------- the build guide's board, parts and 3D code
const viewer = readFileSync("out/board_viewer.html", "utf8")
const dm = viewer.match(/<script>const DATA=(.*?);<\/script>/s)
if (!dm) throw new Error("out/board_viewer.html has no DATA: run npm run page first")
const B = JSON.parse(dm[1])
const tpl = readFileSync("scripts/board-page.html", "utf8")
const A = "// ---------------------------------------------------------------- helpers (all in board mm)"
const Z = "// ---------------------------------------------------------------- parts, joints, rings, labels"
if (!tpl.includes(A) || !tpl.includes(Z)) throw new Error("scripts/board-page.html lost the markers round its 3D code")
const shared = tpl.slice(tpl.indexOf(A), tpl.indexOf(Z))

// One part per footprint: the TSR on U1 (not the R-78E), J2's 3-pole block (not the MR16's 2-pole), JP1's shunt on
// 1-2. A part's ref is the footprint it sits on.
const REF: Record<string, string> = { U3S: "U3", J1P: "J1", JPS: "JP1", J2M: "J2", U1E: "U1" }
const parts = B.parts.filter((p: any) => !["U1E", "J2M"].includes(p.key))
  .map((p: any) => ({ ...p, ref: REF[p.key] ?? p.key }))
const jps = parts.find((p: any) => p.key === "JPS"), jp1 = parts.find((p: any) => p.key === "JP1")
jps.at = [(jp1.pins[0].x + jp1.pins[1].x) / 2, jp1.pins[0].y]

// ---------------------------------------------------------------- nets: ports and copper
const srcComp = new Map(of("source_component").map((e) => [e.source_component_id, e.name]))
const srcPort = new Map(of("source_port").map((e) => [e.source_port_id, e]))
const portName = (id: string) => { const p: any = srcPort.get(id); return `${srcComp.get(p.source_component_id)}.${p.name}` }
const pcbPortOf = new Map(of("pcb_port").map((e) => [e.source_port_id, e]))
const netName = new Map(of("source_net").map((e) => [e.source_net_id, e.name]))
type Net = { key: string; names: Set<string>; ports: Map<string, [number, number]>; segs: any[] }
const nets = new Map<string, Net>()
const traceKey = new Map<string, string>()
for (const t of of("source_trace")) {
  const k = t.subcircuit_connectivity_map_key
  const n = nets.get(k) ?? { key: k, names: new Set(), ports: new Map(), segs: [] }
  for (const id of t.connected_source_port_ids) {
    const pp: any = pcbPortOf.get(id)
    if (pp) n.ports.set(portName(id), [pp.x, pp.y])
  }
  for (const id of t.connected_source_net_ids) n.names.add(netName.get(id))
  nets.set(k, n); traceKey.set(t.source_trace_id, k)
}
const keyOfNet = new Map([...nets.values()].flatMap((n) => [...n.names].map((nm) => [nm, n.key])))
let orphan = 0
for (const t of of("pcb_trace")) {
  const sn = t.connection_name && of("source_net").find((s) => s.source_net_id === t.connection_name)
  const k = traceKey.get(t.source_trace_id) ?? (sn && keyOfNet.get(sn.name))
  if (!k) { orphan++; continue }
  const r = t.route
  for (let i = 0; i + 1 < r.length; i++) {
    const a = r[i], b = r[i + 1]
    if (a.route_type === "wire" && b.route_type === "wire" && a.layer === b.layer)
      nets.get(k)!.segs.push({ a: [a.x, a.y], b: [b.x, b.y], layer: a.layer, w: a.width ?? 0.3 })
  }
}
if (orphan) throw new Error(`${orphan} traces belong to no net`)
const vias = of("pcb_via").map((v) => [v.x, v.y])
const netOf = (port: string) => {
  const n = [...nets.values()].find((n) => n.ports.has(port))
  if (!n) throw new Error(`no net has ${port}`)
  return n
}

// Distance along the copper from the hop's source pins, so the flow runs away from them. Points within 0.05 mm are
// one node; a via joins its layers (its two route ends are at the same point).
function flow(net: Net, from: string[]) {
  const nodes: [number, number][] = [], id = (p: number[]) => {
    let i = nodes.findIndex((q) => Math.hypot(q[0] - p[0], q[1] - p[1]) < 0.05)
    if (i < 0) { nodes.push([p[0], p[1]]); i = nodes.length - 1 }
    return i
  }
  const edges = net.segs.map((s) => ({ ...s, i: id(s.a), j: id(s.b), L: Math.hypot(s.b[0] - s.a[0], s.b[1] - s.a[1]) }))
  const dist = nodes.map(() => Infinity)
  for (const f of from) {
    const p = net.ports.get(f)
    if (!p) throw new Error(`${f} isn't in the net with ${[...net.ports.keys()][0]}`)
    nodes.forEach((q, i) => { if (Math.hypot(q[0] - p[0], q[1] - p[1]) < 0.05) dist[i] = 0 })
  }
  for (let changed = true; changed;) {      // Bellman-Ford: a few hundred edges at most
    changed = false
    for (const e of edges) {
      if (dist[e.i] + e.L < dist[e.j] - 1e-9) { dist[e.j] = dist[e.i] + e.L; changed = true }
      if (dist[e.j] + e.L < dist[e.i] - 1e-9) { dist[e.i] = dist[e.j] + e.L; changed = true }
    }
  }
  return edges.map((e) => {
    let [a, b, d1, d2] = [e.a, e.b, dist[e.i], dist[e.j]]
    if (!isFinite(d1) && !isFinite(d2)) d1 = 0, d2 = e.L            // copper the sources don't reach: still shown
    else if (!isFinite(d1)) d1 = d2 + e.L
    else if (!isFinite(d2)) d2 = d1 + e.L
    if (d2 < d1) [a, b, d1, d2] = [b, a, d2, d1]
    return [r3(a[0]), r3(a[1]), r3(b[0]), r3(b[1]), e.layer === "bottom" ? -1 : 1, e.w, r3(d1), r3(d2)]
  })
}

const data = {
  board: B.board, faces: B.faces, parts,
  vias: vias.map(([x, y]) => [r3(x), r3(y)]),
  signals: SIGNALS.map((s) => {
    const seen = new Set<string>()
    const hops = s.hops.map((h) => {
      const ns = [...new Set(h.at.map(netOf))]
      const segs = ns.flatMap((n) => flow(n, h.from.filter((f) => n.ports.has(f))))
      const refs = [...new Set(ns.flatMap((n) => [...n.ports.keys()].map((p) => p.split(".")[0])))]
      const ports = ns.flatMap((n) => [...n.ports].map(([k, [x, y]]) => [k, r3(x), r3(y)]))
      for (const r of refs) seen.add(r)
      return { say: h.say, nets: ns.map((n) => [...n.names][0] ?? "(unnamed)"), refs, ports, segs, from: h.from }
    })
    return { id: s.id, name: s.name, color: s.color, what: s.what, hops, refs: [...seen] }
  }),
}
for (const s of data.signals)
  console.log(`  ${s.name}: ${s.hops.reduce((n, h) => n + h.segs.length, 0)} trace segments; touches ${s.refs.join(" ")}`)

const page = readFileSync("scripts/signal-page.html", "utf8")
if (!page.includes("/*DATA*/null") || !page.includes("/*SHARED*/")) throw new Error("signal-page.html has no /*DATA*/null or /*SHARED*/")
const html = page.replace("/*DATA*/null", () => JSON.stringify(data)).replace("/*SHARED*/", () => shared)
writeFileSync("out/signal_flow.html", html)
console.log(`out/signal_flow.html: ${(html.length / 1e3).toFixed(0)} kB, ${data.signals.length} signals`)
