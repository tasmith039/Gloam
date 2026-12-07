// Reviews the built board (out/circuit.json and out/gerbers/) for common PCB flaws, against JLCPCB's standard
// 2-layer limits and IPC-2221's trace-current rule. Run `npm run build` first; then `npm run review`.
// It prints one line per check (PASS, WARN or FAIL) and exits 1 if anything fails.
import { readFileSync } from "node:fs"
import { lineAlphabet } from "@tscircuit/alphabet"
import { SILK_MIN_STROKE, textLines, textStroke } from "./silk-text"
import { ROD_HOLES } from "../lib/outline"

const cj: any[] = JSON.parse(readFileSync("out/circuit.json", "utf8"))
const of = (t: string) => cj.filter((e) => e.type === t)
const f2 = (n: number) => n.toFixed(2)

// ---------------------------------------------------------------- limits
const JLC = {
  pthRing: 0.25,        // annular ring round a plated through-hole
  viaRing: 0.15,
  holeGap: 0.5,         // drilled hole edge to drilled hole edge
  copperEdge: 0.3,      // copper to the board edge (our own DRC rule is 0.5)
  copperGap: 0.2,       // copper to copper, different nets (ours is 0.25 to pads)
  silkHeight: 0.8,      // character height, absolute; 1.0 recommended
  silkStroke: SILK_MIN_STROKE,
  silkToPad: 0.15,
  silkToEdge: 0.3,
}
const SILK_GAP = 0.15   // between separate labels, and between a label and an outline, so each reads on its own
const WORD_GAP = 0.7    // between labels side by side on one line: less than a space and they read as one word
const SPACER_R = 3.5    // the printed spacers round the rods press on the board
// the most current each net carries, in amps (see README, Power budget)
const CURRENT: Record<string, number> = {
  VIN_A: 0.75, VIN_AF: 0.75, VIN_B: 0.75, V12: 0.75, LED_V: 1.5, V5: 1.5, LAMP_SW: 0.5, XIAO_5V: 0.5, V3V3: 0.1,
}

// ---------------------------------------------------------------- results
const rows: [string, string, string][] = []
const check = (name: string, ok: boolean | "warn", detail: string) =>
  rows.push([ok === true ? "PASS" : ok === "warn" ? "WARN" : "FAIL", name, detail])

// ---------------------------------------------------------------- nets
const netByKey = new Map<string, string>()
for (const n of of("source_net")) netByKey.set(n.subcircuit_connectivity_map_key, n.name)
const netOf = (key?: string) => (key ? netByKey.get(key) ?? key.replace(/.*connectivity_/, "sig_") : "?")
const srcPort = new Map(of("source_port").map((p) => [p.source_port_id, p]))
const pcbPort = new Map(of("pcb_port").map((p) => [p.pcb_port_id, p]))
const srcTrace = new Map(of("source_trace").map((t) => [t.source_trace_id, t]))
const srcComp = new Map(of("source_component").map((c) => [c.source_component_id, c]))
const pcbComp = new Map(of("pcb_component").map((c) => [c.pcb_component_id, c]))
const refOf = (pcbComponentId: string) => srcComp.get(pcbComp.get(pcbComponentId)?.source_component_id)?.name ?? "?"

type Pad = { ref: string; net: string; x: number; y: number; r: number; w: number; h: number; hole: number; rect: boolean }
const pads: Pad[] = of("pcb_plated_hole").map((h) => {
  const sp = srcPort.get(pcbPort.get(h.pcb_port_id)?.source_port_id)
  const rect = h.shape !== "circle"
  const w = h.outer_diameter ?? h.rect_pad_width ?? h.outer_width, ht = h.outer_diameter ?? h.rect_pad_height ?? h.outer_height
  return { ref: refOf(h.pcb_component_id), net: netOf(sp?.subcircuit_connectivity_map_key), x: h.x, y: h.y,
    r: Math.max(w, ht) / 2, w, h: ht, hole: h.hole_diameter ?? h.hole_width, rect }
})
const vias = of("pcb_via").map((v) => ({ net: netOf(v.subcircuit_connectivity_map_key), x: v.x, y: v.y, r: v.outer_diameter / 2,
  hole: v.hole_diameter }))
type Seg = { net: string; layer: string; w: number; x1: number; y1: number; x2: number; y2: number; name: string }
const segs: Seg[] = []
const traceRoutes: { name: string; pts: any[] }[] = []
for (const t of of("pcb_trace")) {
  const st = srcTrace.get(t.source_trace_id)
  const net = netOf(st?.subcircuit_connectivity_map_key), name = st?.display_name ?? t.pcb_trace_id
  const r = t.route
  traceRoutes.push({ name, pts: r })
  for (let i = 0; i + 1 < r.length; i++) {
    const a = r[i], b = r[i + 1]
    if (a.route_type !== "wire" || b.route_type !== "wire" || a.layer !== b.layer) continue
    segs.push({ net, layer: a.layer, w: a.width, x1: a.x, y1: a.y, x2: b.x, y2: b.y, name })
  }
}

// ---------------------------------------------------------------- geometry
function segDist(px: number, py: number, s: { x1: number; y1: number; x2: number; y2: number }) {
  const dx = s.x2 - s.x1, dy = s.y2 - s.y1, L = dx * dx + dy * dy
  const t = L === 0 ? 0 : Math.max(0, Math.min(1, ((px - s.x1) * dx + (py - s.y1) * dy) / L))
  return Math.hypot(s.x1 + t * dx - px, s.y1 + t * dy - py)
}
function segSegDist(a: Seg, b: Seg) {
  const cross = (ax: number, ay: number, bx: number, by: number, cx: number, cy: number) => (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
  const d1 = cross(a.x1, a.y1, a.x2, a.y2, b.x1, b.y1), d2 = cross(a.x1, a.y1, a.x2, a.y2, b.x2, b.y2)
  const d3 = cross(b.x1, b.y1, b.x2, b.y2, a.x1, a.y1), d4 = cross(b.x1, b.y1, b.x2, b.y2, a.x2, a.y2)
  if (d1 * d2 < 0 && d3 * d4 < 0) return 0
  return Math.min(segDist(a.x1, a.y1, b), segDist(a.x2, a.y2, b), segDist(b.x1, b.y1, a), segDist(b.x2, b.y2, a))
}
// distance from a point to a pad's copper edge (rect pads as their real rectangle)
function padDist(px: number, py: number, p: Pad) {
  if (!p.rect) return Math.hypot(px - p.x, py - p.y) - p.r
  const dx = Math.max(Math.abs(px - p.x) - p.w / 2, 0), dy = Math.max(Math.abs(py - p.y) - p.h / 2, 0)
  return Math.hypot(dx, dy)
}
const outline: { x: number; y: number }[] = of("pcb_board")[0].outline
const edges = outline.map((p, i) => ({ x1: p.x, y1: p.y, x2: outline[(i + 1) % outline.length].x, y2: outline[(i + 1) % outline.length].y }))
const edgeDist = (x: number, y: number) => Math.min(...edges.map((e) => segDist(x, y, e)))

// ---------------------------------------------------------------- 1. drills and annular rings
{
  const rings = pads.map((p) => ({ p, ring: (Math.min(p.w, p.h) - p.hole) / 2 })).sort((a, b) => a.ring - b.ring)
  const worst = rings[0]
  check("Annular ring, plated holes", worst.ring >= JLC.pthRing,
    `smallest ${f2(worst.ring)} mm (${worst.p.ref}, ${worst.p.hole} mm hole in a ${Math.min(worst.p.w, worst.p.h)} mm pad); JLCPCB ${JLC.pthRing}`)
  const vr = Math.min(...vias.map((v) => v.r - v.hole / 2))
  check("Annular ring, vias", vr >= JLC.viaRing, `${f2(vr)} mm; JLCPCB ${JLC.viaRing}`)
  const holes = [...pads.map((p) => ({ x: p.x, y: p.y, r: p.hole / 2, n: p.ref })), ...vias.map((v) => ({ x: v.x, y: v.y, r: v.hole / 2, n: "via" })),
    ...of("pcb_hole").map((h) => ({ x: h.x, y: h.y, r: h.hole_diameter / 2, n: "rod hole" }))]
  let g = 99, gp = ""
  for (let i = 0; i < holes.length; i++) for (let j = i + 1; j < holes.length; j++) {
    const d = Math.hypot(holes[i].x - holes[j].x, holes[i].y - holes[j].y) - holes[i].r - holes[j].r
    if (d < g) { g = d; gp = `${holes[i].n} / ${holes[j].n}` }
  }
  check("Drilled hole to drilled hole", g >= JLC.holeGap, `closest ${f2(g)} mm edge to edge (${gp}); JLCPCB ${JLC.holeGap}`)
  const sizes = [...new Set(pads.map((p) => p.hole))].sort((a, b) => a - b)
  check("Drill sizes", sizes.every((s) => Math.abs(s * 20 - Math.round(s * 20)) < 1e-6), `${sizes.join(", ")} mm (all on JLCPCB's 0.05 mm steps)`)
}

// ---------------------------------------------------------------- 2. copper clearances
{
  let e = 99, en = ""
  for (const p of pads) { const d = edgeDist(p.x, p.y) - p.r; if (d < e) { e = d; en = p.ref } }
  for (const v of vias) { const d = edgeDist(v.x, v.y) - v.r; if (d < e) { e = d; en = "a via" } }
  for (const s of segs) for (const ed of edges) {
    const d = Math.min(segDist(ed.x1, ed.y1, s), segDist(ed.x2, ed.y2, s), segDist(s.x1, s.y1, ed), segDist(s.x2, s.y2, ed)) - s.w / 2
    if (d < e) { e = d; en = s.name }
  }
  check("Copper to board edge", e >= JLC.copperEdge, `closest ${f2(e)} mm (${en}); JLCPCB ${JLC.copperEdge}`)

  let pp = 99, ppn = ""
  for (let i = 0; i < pads.length; i++) for (let j = i + 1; j < pads.length; j++) {
    const a = pads[i], b = pads[j]
    if (a.net === b.net) continue
    const d = Math.hypot(a.x - b.x, a.y - b.y) - a.r - b.r
    if (d < pp) { pp = d; ppn = `${a.ref} ${a.net} / ${b.ref} ${b.net}` }
  }
  check("Pad to pad, different nets", pp >= JLC.copperGap, `closest ${f2(pp)} mm (${ppn}); JLCPCB ${JLC.copperGap}`)

  let tp = 99, tpn = ""
  for (const s of segs) for (const p of pads) {
    if (p.net === s.net) continue
    const d = segDist(p.x, p.y, s) - s.w / 2 - (p.rect ? Math.min(p.w, p.h) / 2 : p.r)
    if (d < tp) { tp = d; tpn = `${s.name} / ${p.ref} ${p.net}` }
  }
  check("Trace to pad, different nets", tp >= JLC.copperGap, `closest ${f2(tp)} mm (${tpn}); JLCPCB ${JLC.copperGap}`)

  let tt = 99, ttn = ""
  for (let i = 0; i < segs.length; i++) for (let j = i + 1; j < segs.length; j++) {
    const a = segs[i], b = segs[j]
    if (a.net === b.net || a.layer !== b.layer) continue
    const d = segSegDist(a, b) - a.w / 2 - b.w / 2
    if (d < tt) { tt = d; ttn = `${a.name} / ${b.name}` }
  }
  check("Trace to trace, different nets", tt >= JLC.copperGap, `closest ${f2(tt)} mm (${ttn}); JLCPCB ${JLC.copperGap}`)

  let rd = 99, rn = ""
  for (const [rx, ry] of ROD_HOLES) {
    for (const s of segs) { const d = segDist(rx, ry, s) - s.w / 2; if (d < rd) { rd = d; rn = s.name } }
    for (const v of vias) { const d = Math.hypot(v.x - rx, v.y - ry) - v.r; if (d < rd) { rd = d; rn = "a via" } }
    for (const p of pads) { const d = Math.hypot(p.x - rx, p.y - ry) - p.r; if (d < rd) { rd = d; rn = p.ref } }
  }
  check("Copper clear of the rod spacers", rd >= SPACER_R, `closest ${f2(rd)} mm from a rod's centre (${rn}); spacer radius ${SPACER_R}`)
}

// ---------------------------------------------------------------- 3. traces
{
  // IPC-2221, outer layer, 1 oz (35 µm) copper, 10 °C rise: I = 0.048 dT^0.44 A^0.725, A in mil²
  const amps = (wmm: number) => 0.048 * Math.pow(10, 0.44) * Math.pow((wmm / 0.0254) * 1.378, 0.725)
  const narrow = new Map<string, Seg>()
  for (const s of segs) if (!narrow.has(s.net) || s.w < narrow.get(s.net)!.w) narrow.set(s.net, s)
  const short: string[] = []
  const lines: string[] = []
  for (const [net, need] of Object.entries(CURRENT)) {
    const s = narrow.get(net)
    if (!s) continue
    const can = amps(s.w)
    lines.push(`${net} ${s.w} mm = ${f2(can)} A for ${need} A`)
    if (can < need) short.push(net)
  }
  check("Trace width for current (IPC-2221, 10 °C rise)", short.length === 0, lines.join("; "))

  // acid traps: a trace that turns back on itself by more than 90° (the router's right angles come out up to a
  // degree off, from rounding, so allow 1°)
  const acute: string[] = []
  for (const { name, pts } of traceRoutes) {
    for (let i = 1; i + 1 < pts.length; i++) {
      const a = pts[i - 1], b = pts[i], c = pts[i + 1]
      if ([a, b, c].some((p) => p.route_type !== "wire") || a.layer !== b.layer || b.layer !== c.layer) continue
      const ux = b.x - a.x, uy = b.y - a.y, vx = c.x - b.x, vy = c.y - b.y
      const lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy)
      if (lu < 0.05 || lv < 0.05) continue
      const turn = (Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / (lu * lv)))) * 180) / Math.PI
      if (turn > 91) acute.push(`${name} at (${f2(b.x)}, ${f2(b.y)})`)
    }
  }
  check("Acute trace corners (acid traps)", acute.length === 0, acute.length ? acute.join("; ") : "no corner sharper than 90°")
}

// ---------------------------------------------------------------- 4. silkscreen
{
  const texts = of("pcb_silkscreen_text")
  const small = texts.filter((t) => t.font_size * 0.7 < JLC.silkHeight - 1e-6)
  check("Silkscreen character height", small.length === 0,
    small.length === 0 ? `all at least ${JLC.silkHeight} mm` :
      `${small.length} of ${texts.length} under ${JLC.silkHeight} mm: ` +
      [...new Map(small.map((t) => [`${t.text}@${refOf(t.pcb_component_id)}`, t])).values()].slice(0, 12)
        .map((t) => `"${t.text}" ${f2(t.font_size * 0.7)}`).join(", ") + (small.length > 12 ? ", ..." : ""))
  const gbr = ["F_SilkScreen.gbr", "B_SilkScreen.gbr"].map((n) => readFileSync(`out/gerbers/${n}`, "utf8"))
  const used = new Set<number>()
  for (const g of gbr) {
    const ap = new Map([...g.matchAll(/%ADD(\d+)C,([0-9.]+)\*%/g)].map((m) => [m[1], +m[2]]))
    for (const m of g.matchAll(/^D(\d+)\*$/gm)) if (ap.has(m[1])) used.add(ap.get(m[1])!)
  }
  const thin = [...used].filter((d) => d < JLC.silkStroke - 1e-9)
  check("Silkscreen line width in the Gerbers", thin.length === 0,
    thin.length ? `lines as thin as ${Math.min(...thin)} mm; JLCPCB ${JLC.silkStroke}` : `thinnest ${Math.min(...used)} mm; JLCPCB ${JLC.silkStroke}`)

  const clipped: string[] = []
  for (const t of texts) {
    const half = textStroke(t.font_size) / 2
    let worst = 99
    for (const [x1, y1, x2, y2] of textLines(t)) for (const p of pads) {
      const near = Math.min(padDist(x1, y1, p), padDist(x2, y2, p), padDist((x1 + x2) / 2, (y1 + y2) / 2, p)) - half
      if (near < worst) worst = near
    }
    if (worst < JLC.silkToPad) clipped.push(`"${t.text}" (${t.layer}, ${f2(worst)} mm)`)
  }
  check("Silkscreen clear of pads", clipped.length === 0 ? true : "warn",
    clipped.length ? `${clipped.length} labels within ${JLC.silkToPad} mm of a pad, so the fab trims them: ${clipped.join(", ")}` : "every label clears the pads")

  // labels against each other, the outlines and the board edge
  type Line = { x1: number; y1: number; x2: number; y2: number; w: number; layer: string; id: string }
  const box = (ls: Line[]) => [Math.min(...ls.flatMap((l) => [l.x1, l.x2])), Math.min(...ls.flatMap((l) => [l.y1, l.y2])),
    Math.max(...ls.flatMap((l) => [l.x1, l.x2])), Math.max(...ls.flatMap((l) => [l.y1, l.y2]))]
  const labels = texts.map((t, i) => {
    const w = textStroke(t.font_size)
    const ls = textLines(t).map(([x1, y1, x2, y2]) => ({ x1, y1, x2, y2, w, layer: t.layer, id: `"${t.text}"` }))
    return { t, ls, bb: box(ls), id: `"${t.text}"`, i }
  })
  const outlines: Line[] = []
  for (const p of of("pcb_silkscreen_path")) for (let i = 0; i + 1 < p.route.length; i++)
    outlines.push({ x1: p.route[i].x, y1: p.route[i].y, x2: p.route[i + 1].x, y2: p.route[i + 1].y,
      w: Math.max(SILK_MIN_STROKE, p.stroke_width ?? 0.1), layer: p.layer, id: `${refOf(p.pcb_component_id)} outline` })
  const gap = (a: Line, b: Line) => segSegDist(a as any, b as any) - a.w / 2 - b.w / 2
  const near = (bb: number[], l: Line, m: number) =>
    Math.max(l.x1, l.x2) > bb[0] - m && Math.min(l.x1, l.x2) < bb[2] + m && Math.max(l.y1, l.y2) > bb[1] - m && Math.min(l.y1, l.y2) < bb[3] + m
  const sameLine = (a: number[], b: number[]) => a[1] < b[3] && b[1] < a[3]   // their rows of characters overlap
  const crowded: string[] = []
  for (const a of labels) {
    for (const b of labels) {
      if (b.i <= a.i || b.t.layer !== a.t.layer) continue
      const need = sameLine(a.bb, b.bb) ? WORD_GAP : SILK_GAP
      let d = 99
      for (const la of a.ls) if (near(b.bb, la, need + 0.5)) for (const lb of b.ls) d = Math.min(d, gap(la, lb))
      if (d < need) crowded.push(`${a.id} / ${b.id} ${f2(d)} mm (${a.t.layer}, wanted ${need})`)
    }
    let d = 99, with_ = ""
    for (const o of outlines) {
      if (o.layer !== a.t.layer || !near(a.bb, o, 1)) continue
      for (const la of a.ls) { const g = gap(la, o); if (g < d) { d = g; with_ = o.id } }
    }
    if (d < SILK_GAP) crowded.push(`${a.id} / ${with_} ${f2(d)} mm (${a.t.layer})`)
  }
  check("Silkscreen labels clear of each other and the outlines", crowded.length === 0,
    crowded.length ? crowded.join("; ") :
      `labels on one line at least ${WORD_GAP} mm apart, everything else at least ${SILK_GAP} mm`)
  const missing = texts.filter((t) => [...t.text].some((c) => c !== " " && !(c in lineAlphabet)))
  check("Silkscreen characters the font can draw", missing.length === 0,
    missing.length ? `no glyph in: ${missing.map((t) => `"${t.text}"`).join(", ")}` : "every character has a glyph")
  let ed = 99, edn = ""
  for (const a of labels) for (const l of a.ls) {
    const d = Math.min(edgeDist(l.x1, l.y1), edgeDist(l.x2, l.y2)) - l.w / 2
    if (d < ed) { ed = d; edn = a.id }
  }
  check("Silkscreen to board edge", ed >= JLC.silkToEdge, `closest ${f2(ed)} mm (${edn}); wanted ${JLC.silkToEdge}`)

  // The board's own drawings (the cathode bars and the QR code, not the footprints' outlines) against the pads and the
  // edge: the fab trims silkscreen off bare copper, which would break up the code. Then drawings and labels against
  // the vias, which only warns: the mask covers the vias, so silkscreen over one still prints, if a little rough.
  const drawn: Line[] = []
  for (const p of of("pcb_silkscreen_path").filter((p) => !p.pcb_component_id)) for (let i = 0; i + 1 < p.route.length; i++)
    drawn.push({ x1: p.route[i].x, y1: p.route[i].y, x2: p.route[i + 1].x, y2: p.route[i + 1].y,
      w: Math.max(SILK_MIN_STROKE, p.stroke_width ?? 0.1), layer: p.layer, id: "drawing" })
  const along = (l: Line, f: (x: number, y: number) => void) => {
    const n = Math.max(1, Math.ceil(Math.hypot(l.x2 - l.x1, l.y2 - l.y1) / 0.05))
    for (let k = 0; k <= n; k++) f(l.x1 + ((l.x2 - l.x1) * k) / n, l.y1 + ((l.y2 - l.y1) * k) / n)
  }
  let dp = 99, dpn = "", de = 99
  for (const l of drawn) along(l, (x, y) => {
    for (const p of pads) { const g = padDist(x, y, p) - l.w / 2; if (g < dp) { dp = g; dpn = `${p.ref} pad at (${f2(p.x)}, ${f2(p.y)})` } }
    de = Math.min(de, edgeDist(x, y) - l.w / 2)
  })
  check("Silkscreen drawings clear of pads", dp >= JLC.silkToPad, `closest ${f2(dp)} mm (${dpn}); wanted ${JLC.silkToPad}`)
  check("Silkscreen drawings to board edge", de >= JLC.silkToEdge, `closest ${f2(de)} mm; wanted ${JLC.silkToEdge}`)
  const overVias = new Set<string>()
  for (const l of [...drawn, ...labels.flatMap((a) => a.ls)]) along(l, (x, y) => {
    for (const v of vias) if (Math.hypot(x - v.x, y - v.y) - v.r - l.w / 2 < JLC.silkToPad) overVias.add(`${l.id} at (${f2(v.x)}, ${f2(v.y)})`)
  })
  check("Silkscreen clear of vias", overVias.size === 0 ? true : "warn",
    overVias.size ? `over or next to a via: ${[...overVias].join(", ")}` : `every drawing and label at least ${JLC.silkToPad} mm away`)
}

// ---------------------------------------------------------------- 5. ground pour
{
  const pour = of("pcb_copper_pour")[0]
  const inside = (x: number, y: number, vs: { x: number; y: number }[]) => {
    let c = false
    for (let i = 0, j = vs.length - 1; i < vs.length; j = i++)
      if ((vs[i].y > y) !== (vs[j].y > y) && x < ((vs[j].x - vs[i].x) * (y - vs[i].y)) / (vs[j].y - vs[i].y) + vs[i].x) c = !c
    return c
  }
  const gnd = pads.filter((p) => p.net === "GND")
  // a pad is joined to the pour if copper sits just outside its edge, all round or on its spokes
  const joined = gnd.filter((p) => {
    for (let a = 0; a < 360; a += 15) {
      const x = p.x + (p.r + 0.15) * Math.cos((a * Math.PI) / 180), y = p.y + (p.r + 0.15) * Math.sin((a * Math.PI) / 180)
      if (inside(x, y, pour.brep_shape.outer_ring.vertices) && !pour.brep_shape.inner_rings.some((r: any) => inside(x, y, r.vertices))) return true
    }
    return false
  })
  const loose = gnd.filter((p) => !joined.includes(p)).map((p) => p.ref)
  check("Ground pads joined to the back pour", loose.length === 0 ? true : "warn",
    `${joined.length} of ${gnd.length}` + (loose.length ? `; joined by traces instead: ${[...new Set(loose)].join(", ")}` : ""))
}

// ---------------------------------------------------------------- 6. vias, and the pour against other nets
{
  // vias against other nets' traces (on either face) and pads
  let vd = 99, vn = ""
  for (const v of vias) {
    for (const s of segs) {
      if (s.net === v.net) continue
      const d = segDist(v.x, v.y, s) - v.r - s.w / 2
      if (d < vd) { vd = d; vn = `via (${f2(v.x)}, ${f2(v.y)}) ${v.net} / ${s.name}` }
    }
    for (const p of pads) {
      if (p.net === v.net) continue
      const d = padDist(v.x, v.y, p) - v.r
      if (d < vd) { vd = d; vn = `via (${f2(v.x)}, ${f2(v.y)}) ${v.net} / ${p.ref} ${p.net}` }
    }
  }
  check("Vias clear of other nets' copper", vd >= JLC.copperGap, `closest ${f2(vd)} mm (${vn}); JLCPCB ${JLC.copperGap}`)

  // the back pour is ground: every other net's copper on the back (pads, vias, traces) must sit in a gap cut for it,
  // at least the copper gap from the pour's edge
  const pour = of("pcb_copper_pour")[0]
  const inPoly = (x: number, y: number, vs: { x: number; y: number }[]) => {
    let c = false
    for (let i = 0, j = vs.length - 1; i < vs.length; j = i++)
      if ((vs[i].y > y) !== (vs[j].y > y) && x < ((vs[j].x - vs[i].x) * (y - vs[i].y)) / (vs[j].y - vs[i].y) + vs[i].x) c = !c
    return c
  }
  const ringSegs = (vs: { x: number; y: number }[]) => vs.map((p, i) => ({ x1: p.x, y1: p.y, x2: vs[(i + 1) % vs.length].x, y2: vs[(i + 1) % vs.length].y }))
  const outer = pour.brep_shape.outer_ring.vertices
  const rings = pour.brep_shape.inner_rings.map((r: any) => ({ v: r.vertices, e: ringSegs(r.vertices) }))
  const outerE = ringSegs(outer)
  // the edges of pour copper nearest a point: the gap it sits in, or the pour's outline if it's outside the pour
  const edgesAt = (x: number, y: number) => {
    if (!inPoly(x, y, outer)) return outerE
    const ring = rings.find((r: any) => inPoly(x, y, r.v))
    return ring ? ring.e : null                      // null: the point is in the pour's copper
  }
  let pd = 99, pn = "", shorts: string[] = []
  const note = (d: number, what: string) => { if (d < pd) { pd = d; pn = what } }
  for (const p of pads) {
    if (p.net === "GND") continue
    const e = edgesAt(p.x, p.y)
    if (!e) { shorts.push(`${p.ref} ${p.net}`); continue }
    for (const ed of e) {
      const d = p.rect ? Math.min(...[[ed.x1, ed.y1], [ed.x2, ed.y2]].map(([x, y]) => padDist(x, y, p)), ...[
        [p.x - p.w / 2, p.y - p.h / 2], [p.x + p.w / 2, p.y - p.h / 2], [p.x + p.w / 2, p.y + p.h / 2], [p.x - p.w / 2, p.y + p.h / 2],
      ].map(([x, y]) => segDist(x, y, ed))) : segDist(p.x, p.y, ed) - p.r
      note(d, `${p.ref} ${p.net}`)
    }
  }
  for (const v of vias) {
    if (v.net === "GND") continue
    const e = edgesAt(v.x, v.y)
    if (!e) { shorts.push(`via ${v.net}`); continue }
    for (const ed of e) note(segDist(v.x, v.y, ed) - v.r, `via (${f2(v.x)}, ${f2(v.y)}) ${v.net}`)
  }
  for (const s of segs) {
    if (s.net === "GND" || s.layer !== pour.layer) continue
    const L = Math.hypot(s.x2 - s.x1, s.y2 - s.y1), n = Math.max(1, Math.ceil(L / 0.5))
    for (let i = 0; i <= n; i++) {
      const x = s.x1 + ((s.x2 - s.x1) * i) / n, y = s.y1 + ((s.y2 - s.y1) * i) / n
      const e = edgesAt(x, y)
      if (!e) { shorts.push(s.name); break }
      for (const ed of e) note(segSegDist(s, { ...ed, net: "", layer: "", w: 0, name: "" }) - s.w / 2, s.name)
    }
  }
  check("Back pour clear of other nets' copper", shorts.length === 0 && pd >= JLC.copperGap,
    shorts.length ? `touches: ${[...new Set(shorts)].join(", ")}` : `closest ${f2(pd)} mm (${pn}); JLCPCB ${JLC.copperGap}`)
}

// ---------------------------------------------------------------- report
const w = Math.max(...rows.map((r) => r[1].length))
for (const [s, n, d] of rows) console.log(`${s}  ${n.padEnd(w)}  ${d}`)
const fails = rows.filter((r) => r[0] === "FAIL").length, warns = rows.filter((r) => r[0] === "WARN").length
console.log(`\n${rows.length} checks: ${rows.length - fails - warns} pass, ${warns} warn, ${fails} fail`)
process.exit(fails ? 1 : 0)
