// Hand-laid schematics, checked against a netlist. A board's script draws its sheet with these symbols (each pin ends
// where its wire lands), then calls finish(): the drawing's connections are worked out from the geometry (wire ends,
// T-junctions, rail labels and ground symbols with the same name) and must match the netlist pin for pin, or it fails.
// finish() then writes the pages from scripts/schematic-page.html: the schematic, and the same sheet with each signal
// traced hop by hop. Used by this board (scripts/schematic-page.ts) and by V1's pixel insert
// (hardware/spotlight-v1/pixel_schematic_v1.ts).
import { readFileSync, writeFileSync } from "node:fs"
import type { Signal } from "./signals.ts"

export type Pt = [number, number]
export const svg: string[] = []                                          // the drawing, in order
const pins = new Map<string, Pt>()                                // "R1.pin1" -> where its wire lands
const wires: { pts: Pt[] }[] = []
const flags: { name: string; at: Pt }[] = []                      // rail labels and ground symbols join by name
const partBox = new Map<string, [number, number, number, number]>()
const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!)
const f = (n: number) => +n.toFixed(2)

// ---------------------------------------------------------------- symbols
function group(ref: string, body: string, box: [number, number, number, number]) {
  partBox.set(ref, box)
  svg.push(`<g class="p" data-ref="${ref}">${body}<rect class="hit" x="${box[0]}" y="${box[1]}" width="${box[2] - box[0]}" height="${box[3] - box[1]}"/></g>`)
}
export function text(x: number, y: number, s: string, cls = "t", anchor = "start") {
  return `<text class="${cls}" x="${f(x)}" y="${f(y)}" text-anchor="${anchor}">${esc(s)}</text>`
}
// A two-pin part between pin1 and pin2 (in a straight line, 60 px apart): leads to a 30 px body in the middle.
export type Two = "res" | "cap" | "elec" | "diode" | "schottky" | "tvs" | "ptc"
export function two(ref: string, kind: Two, p1: Pt, p2: Pt, value: string, names: [string, string] = ["pin1", "pin2"], left = false) {
  const [x1, y1] = p1, [x2, y2] = p2, L = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / L, uy = (y2 - y1) / L
  const vx = -uy, vy = ux                                        // across the part
  const at = (a: number, b = 0): Pt => [x1 + ux * a + vx * b, y1 + uy * a + vy * b]
  const P = (...ps: Pt[]) => ps.map((p) => `${f(p[0])},${f(p[1])}`).join(" ")
  const a0 = (L - 30) / 2, a1 = a0 + 30
  let body = `<polyline class="s" points="${P(p1, at(a0))}"/><polyline class="s" points="${P(at(a1), p2)}"/>`
  if (kind === "res") {
    const z: Pt[] = [at(a0)]
    for (let i = 0; i < 6; i++) z.push(at(a0 + 2.5 + i * 5, i % 2 ? -6 : 6))
    z.push(at(a1)); body += `<polyline class="s" points="${P(...z)}"/>`
  } else if (kind === "cap" || kind === "elec") {
    const m = L / 2
    body = `<polyline class="s" points="${P(p1, at(m - 3))}"/><polyline class="s" points="${P(at(m + 3), p2)}"/>`
      + `<polyline class="s" points="${P(at(m - 3, -11), at(m - 3, 11))}"/>`
    body += kind === "cap" ? `<polyline class="s" points="${P(at(m + 3, -11), at(m + 3, 11))}"/>`
      : `<path class="s" d="M${P(at(m + 6, -11))} Q${P(at(m + 2, 0))} ${P(at(m + 6, 11))}"/>${text(...at(m - 10, -12), "+", "pm", "middle")}`
  } else if (kind === "ptc") {
    body += `<polygon class="s fillbg" points="${P(at(a0, -6), at(a1, -6), at(a1, 6), at(a0, 6))}"/>`
      + `<polyline class="s" points="${P(at(a0 - 3, 10), at(a0 + 6, 10), at(a1 + 3, -10))}"/>`
  } else {
    const m = L / 2, tri = (from: number, to: number) => `<polygon class="s fill" points="${P(at(from, -8), at(from, 8), at(to))}"/>`
      + `<polyline class="s" points="${P(at(to, -8), at(to, 8))}"/>`
    body += `<polyline class="s" points="${P(at(a0), at(a1))}"/>`
    if (kind === "tvs") body += tri(m - 12, m) + `<polygon class="s fill" points="${P(at(m + 12, -8), at(m + 12, 8), at(m))}"/>`
    else body += tri(m - 7, m + 7)
    if (kind === "schottky") body += `<polyline class="s" points="${P(at(m + 4, -8), at(m + 7, -8), at(m + 7, 8), at(m + 10, 8))}"/>`
  }
  const vert = Math.abs(uy) > 0.5, mid = at(L / 2)
  const lab = vert ? (left ? text(mid[0] - 16, mid[1] - 2, ref, "ref", "end") + text(mid[0] - 16, mid[1] + 12, value, "val", "end")
      : text(mid[0] + 16, mid[1] - 2, ref, "ref") + text(mid[0] + 16, mid[1] + 12, value, "val"))
    : text(mid[0], mid[1] - 16, ref, "ref", "middle") + text(mid[0], mid[1] + 24, value, "val", "middle")
  pins.set(`${ref}.${names[0]}`, p1); pins.set(`${ref}.${names[1]}`, p2)
  const ys = [y1, y2], lo = Math.min(x1, x2), hi = Math.max(x1, x2)
  group(ref, body + lab, [lo - (vert && left ? 40 : 14), Math.min(...ys) - (vert ? 0 : 14), hi + (vert && !left ? 40 : 14), Math.max(...ys) + (vert ? 0 : 14)])
}
// A box part with pins on its sides; each pin is a 20 px stub ending where its wire lands. A pin can stand for several
// of the part's pins that are joined anyway (J4's eight 3V3 holes).
export type BPin = { n: string | string[]; side: "l" | "r" | "t" | "b"; at: number; label?: string; num?: string }
export function chip(ref: string, x0: number, y0: number, x1: number, y1: number, title: string[], ps: BPin[], o: { titleAt?: Pt } = {}) {
  let body = `<rect class="s fillbg" x="${x0}" y="${y0}" width="${x1 - x0}" height="${y1 - y0}" rx="3"/>`
  for (const p of ps) {
    const names = [p.n].flat(), lab = p.label ?? names[0]
    let end: Pt, inner: Pt, anchor = "start"
    if (p.side === "l") { end = [x0 - 20, p.at]; inner = [x0 + 6, p.at + 4] }
    else if (p.side === "r") { end = [x1 + 20, p.at]; inner = [x1 - 6, p.at + 4]; anchor = "end" }
    else if (p.side === "t") { end = [p.at, y0 - 20]; inner = [p.at, y0 + 14]; anchor = "middle" }
    else { end = [p.at, y1 + 20]; inner = [p.at, y1 - 6]; anchor = "middle" }
    const base: Pt = p.side === "l" ? [x0, p.at] : p.side === "r" ? [x1, p.at] : p.side === "t" ? [p.at, y0] : [p.at, y1]
    body += `<polyline class="s" points="${end.join(",")} ${base.join(",")}"/>` + text(inner[0], inner[1], lab, "pin", anchor)
    if (p.num) body += text(p.side === "l" ? x0 - 4 : p.side === "r" ? x1 + 4 : p.at + 3, p.side === "t" ? y0 - 4 : p.side === "b" ? y1 + 12 : p.at - 3, p.num, "num", p.side === "l" ? "end" : "start")
    for (const n of names) pins.set(`${ref}.${n}`, end)
  }
  const [tx, ty] = o.titleAt ?? [(x0 + x1) / 2, y0 - 8]
  body += title.map((t, i) => text(tx, ty - (title.length - 1 - i) * 14, t, i ? "val" : "ref", "middle")).join("")
  group(ref, body, [x0 - 20, Math.min(y0, ty - title.length * 14) - 2, x1 + 20, Math.max(y1 + 20, ty + 4)])
}
export function wire(...pts: Pt[]) { wires.push({ pts }) }
export function rail(name: string, at: Pt, dir: "u" | "l" | "r" | "d") {      // a named rail label, with a 12 px stub
  flags.push({ name, at })
  const [x, y] = at, d: Pt = { u: [0, -1], d: [0, 1], l: [-1, 0], r: [1, 0] }[dir] as Pt
  const e: Pt = [x + d[0] * 12, y + d[1] * 12]
  const t = dir === "u" ? text(e[0], e[1] - 5, name, "rail", "middle") : dir === "d" ? text(e[0], e[1] + 14, name, "rail", "middle")
    : text(e[0] + d[0] * 5, e[1] + 4, name, "rail", dir === "l" ? "end" : "start")
  svg.push(`<g class="flag" data-flag="${name}"><polyline class="s" points="${x},${y} ${e.join(",")}"/>${t}</g>`)
}
export function gnd(at: Pt) {
  flags.push({ name: "GND", at })
  const [x, y] = at
  svg.push(`<g class="flag" data-flag="GND"><polyline class="s" points="${x},${y} ${x},${y + 8}"/><polyline class="s" points="${x - 10},${y + 8} ${x + 10},${y + 8}"/>`
    + `<polyline class="s" points="${x - 6},${y + 12} ${x + 6},${y + 12}"/><polyline class="s" points="${x - 2},${y + 16} ${x + 2},${y + 16}"/></g>`)
}
export function mosfet(ref: string, g: Pt, value: string) {         // N-channel, gate at g, drain 40 up, source 40 down
  const [x, y] = g, cx = x + 28, D: Pt = [x + 40, y - 40], S: Pt = [x + 40, y + 40]
  const body = `<polyline class="s" points="${x},${y} ${x + 22},${y}"/><polyline class="s" points="${x + 22},${y - 14} ${x + 22},${y + 14}"/>`
    + [-12, 0, 12].map((d) => `<polyline class="s" points="${cx},${y + d - 5} ${cx},${y + d + 5}"/>`).join("")
    + `<polyline class="s" points="${cx},${y - 12} ${x + 40},${y - 12} ${D.join(",")}"/>`
    + `<polyline class="s" points="${cx},${y + 12} ${x + 40},${y + 12} ${S.join(",")}"/>`
    + `<polyline class="s" points="${cx},${y} ${x + 40},${y} ${x + 40},${y + 12}"/>`
    + `<polygon class="s fill" points="${cx + 1},${y} ${cx + 8},${y - 4} ${cx + 8},${y + 4}"/>`
    + `<circle class="s" cx="${cx + 4}" cy="${y}" r="21" fill="none"/>`
    + text(x + 30, y + 44, ref, "ref", "end") + text(x + 30, y + 58, value, "val", "end")
  pins.set(`${ref}.G`, g); pins.set(`${ref}.D`, D); pins.set(`${ref}.S`, S)
  group(ref, body, [x - 30, y - 40, x + 50, y + 62])
}


export type Net = { key: string; name: string; ports: Set<string> }
export type Block = { name: string; refs: string[]; say: string }
export type Meta = { title: string; sub: string; sigTitle: string; sigSub: string; intro: string; note: string;
  links: { label: string; url: string }[]; sigLinks: { label: string; url: string }[] }
export function finish(o: { nets: Net[]; allPorts: string[]; source: string; signals: Signal[]; info: Record<string, { label: string; spec: string; note: string }>;
  blocks: Block[]; meta: Meta; W: number; H: number; template: string; outputs: [string, string][] }) {
  // ---------------------------------------------------------------- connectivity from the drawing
  const key = (p: Pt) => `${p[0]},${p[1]}`
  const parent = new Map<string, string>()
  const find = (k: string): string => { if (!parent.has(k)) parent.set(k, k); const p = parent.get(k)!; return p === k ? k : (parent.set(k, find(p)), parent.get(k)!) }
  const join = (a: string, b: string) => parent.set(find(a), find(b))
  const segs: { a: Pt; b: Pt }[] = wires.flatMap((w) => w.pts.slice(1).map((b, i) => ({ a: w.pts[i], b })))
  for (const s of segs) {
    if (s.a[0] !== s.b[0] && s.a[1] !== s.b[1]) throw new Error(`wire ${key(s.a)} - ${key(s.b)} isn't straight`)
    join(key(s.a), key(s.b))
  }
  const onSeg = (p: Pt, s: { a: Pt; b: Pt }) => (p[0] - s.a[0]) * (s.b[1] - s.a[1]) === (p[1] - s.a[1]) * (s.b[0] - s.a[0])
    && p[0] >= Math.min(s.a[0], s.b[0]) && p[0] <= Math.max(s.a[0], s.b[0]) && p[1] >= Math.min(s.a[1], s.b[1]) && p[1] <= Math.max(s.a[1], s.b[1])
  const ends = [...segs.flatMap((s) => [s.a, s.b]), ...pins.values(), ...flags.map((x) => x.at)]
  const junctions = new Set<string>()
  for (const p of ends) for (const s of segs) {
    if (!onSeg(p, s)) continue
    join(key(p), key(s.a))
    if (key(p) !== key(s.a) && key(p) !== key(s.b)) junctions.add(key(p))
  }
  const endCount = new Map<string, number>()
  for (const s of segs) for (const p of [s.a, s.b]) endCount.set(key(p), (endCount.get(key(p)) ?? 0) + 1)
  for (const [k, n] of endCount) if (n >= 3) junctions.add(k)
  for (const x of flags) join(key(x.at), `flag:${x.name}`)
  // every wire end lands somewhere: a pin, a flag, another wire, or a junction
  for (const s of segs) for (const p of [s.a, s.b]) {
    const k = key(p)
    if ([...pins.values()].some((q) => key(q) === k) || flags.some((x) => key(x.at) === k)) continue
    if ((endCount.get(k) ?? 0) >= 2 || segs.some((t) => t !== s && onSeg(p, t))) continue
    throw new Error(`a wire ends at ${k} with nothing there`)
  }

  // ---------------------------------------------------------------- check against the netlist
  const problems: string[] = []
  const inNets = new Set(o.nets.flatMap((n) => [...n.ports]))
  for (const p of o.allPorts) if (inNets.has(p) && !pins.has(p)) problems.push(`${p} is in the netlist but not drawn`)
  for (const p of pins.keys()) if (!inNets.has(p)) problems.push(`${p} is drawn but isn't in a net`)
  const netOfRoot = new Map<string, string>()                     // drawing's root -> netlist key
  for (const n of o.nets) {
    const roots = new Set([...n.ports].filter((p) => pins.has(p)).map((p) => find(key(pins.get(p)!))))
    if (roots.size > 1) problems.push(`${n.name} is split in the drawing: ${[...n.ports].join(" ")}`)
    for (const r of roots) {
      if (netOfRoot.has(r) && netOfRoot.get(r) !== n.key) problems.push(`the drawing joins ${n.name} to another net`)
      netOfRoot.set(r, n.key)
    }
  }
  if (problems.length) throw new Error(`the schematic doesn't match ${o.source}:\n  ${problems.join("\n  ")}`)
  const netKeyAt = (p: Pt) => netOfRoot.get(find(key(p)))!
  const wireNet = segs.map((s) => netKeyAt(s.a))
  const flagNet = flags.map((x) => netKeyAt(x.at))
  // distance along the drawing's wires from a hop's source pins; rail labels of a net join at no distance
  // distance along the drawing's wires from a hop's source pins; rail labels of a net join at no distance
  function flow(netKeys: Set<string>, from: string[]) {
    const ss = segs.map((s, i) => ({ ...s, i })).filter((s) => netKeys.has(wireNet[s.i]))
    const pts = new Map<string, number>()
    for (const s of ss) for (const p of [s.a, s.b]) pts.set(key(p), Infinity)
    for (const p of [...pins.values(), ...flags.map((x) => x.at)]) if (netKeys.has(netKeyAt(p))) pts.set(key(p), pts.get(key(p)) ?? Infinity)
    for (const f of from) pts.set(key(pins.get(f)!), 0)
    const L = (s: { a: Pt; b: Pt }) => Math.abs(s.b[0] - s.a[0]) + Math.abs(s.b[1] - s.a[1])
    // edges: wire pieces split at every point on them
    const edges: [string, string, number][] = []
    for (const s of ss) {
      const on = [...pts.keys()].map((k) => k.split(",").map(Number) as Pt).filter((p) => onSeg(p, s))
        .sort((p, q) => Math.hypot(p[0] - s.a[0], p[1] - s.a[1]) - Math.hypot(q[0] - s.a[0], q[1] - s.a[1]))
      for (let i = 0; i + 1 < on.length; i++) edges.push([key(on[i]), key(on[i + 1]), L({ a: on[i], b: on[i + 1] })])
    }
    const fl = flags.filter((x) => netKeys.has(netKeyAt(x.at)))
    for (const a of fl) for (const b of fl) if (a !== b && a.name === b.name) edges.push([key(a.at), key(b.at), 0])
    for (let changed = true; changed;) {
      changed = false
      for (const [a, b, l] of edges) {
        const da = pts.get(a)!, db = pts.get(b)!
        if (da + l < db - 1e-9) { pts.set(b, da + l); changed = true }
        if (db + l < da - 1e-9) { pts.set(a, db + l); changed = true }
      }
    }
    return edges.filter((e) => e[2] > 0).map(([a, b, l]) => {
      let [p, q] = [a, b].map((k) => k.split(",").map(Number))
      let d1 = pts.get(a)!, d2 = pts.get(b)!
      if (!isFinite(d1) && !isFinite(d2)) { d1 = 0; d2 = l } else if (!isFinite(d1)) d1 = d2 + l; else if (!isFinite(d2)) d2 = d1 + l
      if (d2 < d1) [p, q, d1, d2] = [q, p, d2, d1]
      return [p[0], p[1], q[0], q[1], f(d1), f(d2)]
    })
  }
  const netWithPort = (p: string) => {
    const n = o.nets.find((n) => n.ports.has(p))
    if (!n) throw new Error(`no net has ${p}`)
    return n.key
  }
  const signals = o.signals.map((s) => {
    const seen = new Set<string>()
    const hops = s.hops.map((h) => {
      const ks = new Set(h.at.map(netWithPort))
      const refs = [...new Set([...ks].flatMap((k) => [...o.nets.find((n) => n.key === k)!.ports].map((p) => p.split(".")[0])))]
      refs.forEach((r) => seen.add(r))
      return { say: h.say, nets: [...ks], refs, segs: flow(ks, h.from.filter((p) => ks.has(netWithPort(p)))) }
    })
    return { id: s.id, name: s.name, color: s.color, what: s.what, hops, refs: [...seen] }
  })

  // ---------------------------------------------------------------- the pages
  const wireSvg = segs.map((s, i) => `<line class="w" data-net="${wireNet[i]}" x1="${s.a[0]}" y1="${s.a[1]}" x2="${s.b[0]}" y2="${s.b[1]}"/>`).join("")
  const dots = [...junctions].map((k) => { const [x, y] = k.split(",").map(Number); return `<circle class="j" data-net="${netKeyAt([x, y])}" cx="${x}" cy="${y}" r="3.2"/>` }).join("")
  let fi = 0
  const body = svg.join("\n").replace(/<g class="flag" data-flag="[^"]*">/g, () => `<g class="flag" data-net="${flagNet[fi++]}">`)
  const drawing = `<svg id="sch" viewBox="0 0 ${o.W} ${o.H}" role="img" aria-label="${esc(o.meta.title)}">
<g id="wires">${wireSvg}${dots}</g>
${body}
<g id="flow"></g>
</svg>`
  const nets = o.nets.map((n) => ({ key: n.key, name: n.name, ports: [...n.ports].sort() }))
  const data = { nets, signals, info: o.info, blocks: o.blocks, meta: o.meta }
  const tpl = readFileSync(o.template, "utf8")
  for (const [mode, out] of o.outputs) {
    const html = tpl.replace("/*MODE*/", () => JSON.stringify(mode)).replace("/*DATA*/null", () => JSON.stringify(data))
      .replace("<!--SVG-->", () => drawing).replace("<!--TITLE-->", () => esc(mode === "signals" ? o.meta.sigTitle : o.meta.title))
    writeFileSync(out, html)
    console.log(`${out}: ${(html.length / 1e3).toFixed(0)} kB`)
  }
  console.log(`schematic matches ${o.source}: ${pins.size} pins in ${nets.length} nets, ${segs.length} wires, ${junctions.size} junctions`)
}
