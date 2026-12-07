// Straightens the autorouter's traces. It routes on a grid, so its traces carry short steps and odd-angle jogs.
// Along each trace, on one layer at a time, this replaces a chain of points with one straight segment, or with an L
// of a straight and a 45 degree segment, wherever the new copper keeps every clearance. Then it swaps any segment of
// 1 mm or more that runs off 0/45/90 degrees for such an L, again only where that's clear. Points where the trace meets
// another trace, a via or a pad of its own net stay put, so nothing comes unjoined. New segments run only at
// multiples of 45 degrees, and no corner is left sharper than 90.
//
// The ground pour on the back was cut round the traces as routed, so a back-face trace of another net may only move
// within the gap already cut for it.

type P = { x: number; y: number }
type Seg = { x1: number; y1: number; x2: number; y2: number }

export const CLEAR = { trace: 0.25, pad: 0.25, via: 0.25, keepout: 0.25, edge: 0.5, hole: 1.0, pour: 0.3 }

const segDist = (px: number, py: number, s: Seg) => {
  const dx = s.x2 - s.x1, dy = s.y2 - s.y1, L = dx * dx + dy * dy
  const t = L === 0 ? 0 : Math.max(0, Math.min(1, ((px - s.x1) * dx + (py - s.y1) * dy) / L))
  return Math.hypot(s.x1 + t * dx - px, s.y1 + t * dy - py)
}
const segSegDist = (a: Seg, b: Seg) => {
  const cr = (ax: number, ay: number, bx: number, by: number, cx: number, cy: number) => (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
  const d1 = cr(a.x1, a.y1, a.x2, a.y2, b.x1, b.y1), d2 = cr(a.x1, a.y1, a.x2, a.y2, b.x2, b.y2)
  const d3 = cr(b.x1, b.y1, b.x2, b.y2, a.x1, a.y1), d4 = cr(b.x1, b.y1, b.x2, b.y2, a.x2, a.y2)
  if (d1 * d2 < 0 && d3 * d4 < 0) return 0
  return Math.min(segDist(a.x1, a.y1, b), segDist(a.x2, a.y2, b), segDist(b.x1, b.y1, a), segDist(b.x2, b.y2, a))
}
// distance from a segment to an axis-aligned rectangle (0 if they touch)
const segRectDist = (s: Seg, cx: number, cy: number, w: number, h: number) => {
  const x0 = cx - w / 2, x1 = cx + w / 2, y0 = cy - h / 2, y1 = cy + h / 2
  const inside = (x: number, y: number) => x >= x0 && x <= x1 && y >= y0 && y <= y1
  if (inside(s.x1, s.y1) || inside(s.x2, s.y2)) return 0
  const sides: Seg[] = [{ x1: x0, y1: y0, x2: x1, y2: y0 }, { x1: x1, y1: y0, x2: x1, y2: y1 },
    { x1: x1, y1: y1, x2: x0, y2: y1 }, { x1: x0, y1: y1, x2: x0, y2: y0 }]
  return Math.min(...sides.map((e) => segSegDist(s, e)))
}
const inPoly = (x: number, y: number, v: P[]) => {
  let c = false
  for (let i = 0, j = v.length - 1; i < v.length; j = i++)
    if ((v[i].y > y) !== (v[j].y > y) && x < ((v[j].x - v[i].x) * (y - v[i].y)) / (v[j].y - v[i].y) + v[i].x) c = !c
  return c
}
const polyDist = (x: number, y: number, v: P[]) =>
  Math.min(...v.map((p, i) => segDist(x, y, { x1: p.x, y1: p.y, x2: v[(i + 1) % v.length].x, y2: v[(i + 1) % v.length].y })))
const insideAngle = (a: P, b: P, c: P) => {
  const ux = a.x - b.x, uy = a.y - b.y, vx = c.x - b.x, vy = c.y - b.y
  return (Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / (Math.hypot(ux, uy) * Math.hypot(vx, vy))))) * 180) / Math.PI
}
const same = (a: P, b: P, tol = 1e-3) => Math.hypot(a.x - b.x, a.y - b.y) < tol

export function straighten(json: any[]) {
  const of = (t: string) => json.filter((e) => e.type === t)
  const srcPort = new Map(of("source_port").map((p) => [p.source_port_id, p]))
  const pcbPort = new Map(of("pcb_port").map((p) => [p.pcb_port_id, p]))
  const srcTrace = new Map(of("source_trace").map((t) => [t.source_trace_id, t]))
  const gndKeys = new Set(of("source_net").filter((n) => n.is_ground || n.name === "GND").map((n) => n.subcircuit_connectivity_map_key))

  const pads = of("pcb_plated_hole").map((h) => {
    const rect = h.shape !== "circle"
    const w = h.outer_diameter ?? h.rect_pad_width ?? h.outer_width, ht = h.outer_diameter ?? h.rect_pad_height ?? h.outer_height
    return { net: srcPort.get(pcbPort.get(h.pcb_port_id)?.source_port_id)?.subcircuit_connectivity_map_key,
      x: h.x, y: h.y, w, h: ht, rect }
  })
  const vias = of("pcb_via").map((v) => ({ net: v.subcircuit_connectivity_map_key, x: v.x, y: v.y, r: v.outer_diameter / 2 }))
  const holes = of("pcb_hole").map((h) => ({ x: h.x, y: h.y, r: h.hole_diameter / 2 }))
  const keepouts = of("pcb_keepout")
  const outline: P[] = of("pcb_board")[0].outline
  const edges: Seg[] = outline.map((p, i) => ({ x1: p.x, y1: p.y, x2: outline[(i + 1) % outline.length].x, y2: outline[(i + 1) % outline.length].y }))
  const pour = of("pcb_copper_pour")[0]
  const cutouts = (pour ? pour.brep_shape.inner_rings.map((r: any) => r.vertices) : []).map((v: P[]) => ({ v,
    x0: Math.min(...v.map((p) => p.x)), x1: Math.max(...v.map((p) => p.x)), y0: Math.min(...v.map((p) => p.y)), y1: Math.max(...v.map((p) => p.y)) }))
  const pourOuter: P[] | undefined = pour?.brep_shape.outer_ring.vertices

  const traces = of("pcb_trace").map((t) => ({ t, net: srcTrace.get(t.source_trace_id)?.subcircuit_connectivity_map_key ?? t.pcb_trace_id }))

  // where each trace must keep a point: its ends, its vias, and wherever another trace of its net ends on it, or it
  // runs over a via or pad of its net
  const joins = (net: string, self: any) => {
    const out: P[] = []
    for (const { t, net: n } of traces) {
      if (n !== net || t === self) continue
      out.push(t.route[0], t.route[t.route.length - 1])
    }
    for (const v of vias) if (v.net === net) out.push(v)
    for (const p of pads) if (p.net === net) out.push(p)
    return out
  }
  const padTouches = (s: Seg, p: any) => (p.rect ? segRectDist(s, p.x, p.y, p.w, p.h) : segDist(p.x, p.y, s) - p.w / 2) <= 0

  // is a new segment on `layer`, `w` wide, of net `net`, clear of everything else?
  const clear = (s: Seg, layer: string, w: number, net: string, self: any) => {
    const half = w / 2
    for (const p of pads) {
      if (p.net === net) continue
      const d = p.rect ? segRectDist(s, p.x, p.y, p.w, p.h) : segDist(p.x, p.y, s) - p.w / 2
      if (d < half + CLEAR.pad) return false
    }
    for (const v of vias) if (v.net !== net && segDist(v.x, v.y, s) - v.r < half + CLEAR.via) return false
    for (const h of holes) if (segDist(h.x, h.y, s) - h.r < half + CLEAR.hole) return false
    for (const k of keepouts) {
      if (k.layers && !k.layers.includes(layer)) continue
      const d = k.shape === "circle" ? segDist(k.center.x, k.center.y, s) - k.radius : segRectDist(s, k.center.x, k.center.y, k.width, k.height)
      if (d < half + CLEAR.keepout) return false
    }
    for (const e of edges) if (segSegDist(s, e) < half + CLEAR.edge) return false
    for (const { t, net: n } of traces) {
      if (n === net) continue
      const r = t.route
      for (let i = 0; i + 1 < r.length; i++) {
        const a = r[i], b = r[i + 1]
        if (a.route_type !== "wire" || b.route_type !== "wire" || a.layer !== layer || b.layer !== layer) continue
        if (segSegDist(s, { x1: a.x, y1: a.y, x2: b.x, y2: b.y }) < half + Math.max(a.width, b.width) / 2 + CLEAR.trace) return false
      }
    }
    // on the back, another net's trace has to stay inside the gap cut for it in the ground pour
    if (layer === pour?.layer && !gndKeys.has(net)) {
      const L = Math.hypot(s.x2 - s.x1, s.y2 - s.y1), n = Math.max(2, Math.ceil(L / 0.1))
      for (let i = 0; i <= n; i++) {
        const x = s.x1 + ((s.x2 - s.x1) * i) / n, y = s.y1 + ((s.y2 - s.y1) * i) / n
        if (pourOuter && !inPoly(x, y, pourOuter)) continue
        const ring = cutouts.find((c) => x >= c.x0 && x <= c.x1 && y >= c.y0 && y <= c.y1 && inPoly(x, y, c.v))
        if (!ring || polyDist(x, y, ring.v) < half + CLEAR.pour) return false
      }
    }
    return true
  }

  // the ways to get from a to b at 0/45/90 degrees: straight, or an L with one 45 degree leg
  const paths = (a: P, b: P): P[][] => {
    const dx = b.x - a.x, dy = b.y - a.y, ax = Math.abs(dx), ay = Math.abs(dy), sx = Math.sign(dx), sy = Math.sign(dy)
    if (ax < 0.05 || ay < 0.05 || Math.abs(ax - ay) < 0.05) return [[a, b]]          // straight, or within a hair of it
    const d = Math.min(ax, ay)
    const diagFirst = { x: a.x + sx * d, y: a.y + sy * d }
    const straightFirst = ax > ay ? { x: b.x - sx * d, y: a.y } : { x: a.x, y: b.y - sy * d }
    return [[a, diagFirst, b], [a, straightFirst, b]]
  }

  let before = 0, after = 0, squared = 0
  for (const { t } of traces) before += t.route.length
  for (let pass = 0; pass < 4; pass++) {
    let changed = 0
    for (const tr of traces) {
      const { t, net } = tr
      const fixed = joins(net, t)
      // insert a point wherever another trace of this net ends partway along a segment of this one
      const r: any[] = []
      for (let i = 0; i < t.route.length; i++) {
        const a = t.route[i]
        r.push(a)
        const b = t.route[i + 1]
        if (!b || a.route_type !== "wire" || b.route_type !== "wire" || a.layer !== b.layer) continue
        const s = { x1: a.x, y1: a.y, x2: b.x, y2: b.y }
        const mids = fixed.filter((p) => segDist(p.x, p.y, s) < 1e-3 && !same(p, a) && !same(p, b))
          .map((p) => ({ p, k: Math.hypot(p.x - a.x, p.y - a.y) })).sort((u, v) => u.k - v.k)
        for (const { p } of mids) r.push({ ...a, x: p.x, y: p.y, start_pcb_port_id: undefined, end_pcb_port_id: undefined })
      }
      // pads of this net the trace runs over on its way, not the ones at its ends: keep the points beside them
      const ends = [r[0], r[r.length - 1]]
      const passed = pads.filter((pd) => pd.net === net && !ends.some((e) => padTouches({ x1: e.x, y1: e.y, x2: e.x, y2: e.y }, pd)))
      const keep = (i: number) => {
        const p = r[i]
        if (i === 0 || i === r.length - 1 || p.route_type !== "wire") return true
        if (r[i - 1].route_type !== "wire" || r[i + 1].route_type !== "wire") return true      // next to a via
        if (r[i - 1].layer !== p.layer || r[i + 1].layer !== p.layer) return true
        if (p.start_pcb_port_id || p.end_pcb_port_id) return true
        if (fixed.some((f) => same(f, p))) return true
        // a pad of this net the segments either side of it touch on the way
        return passed.some((pd) => (padTouches({ x1: r[i - 1].x, y1: r[i - 1].y, x2: p.x, y2: p.y }, pd)
          || padTouches({ x1: p.x, y1: p.y, x2: r[i + 1].x, y2: r[i + 1].y }, pd)))
      }
      // runs between kept points; inside a run every point can go
      const out: any[] = [r[0]]
      let i = 0
      while (i < r.length - 1) {
        let end = i + 1
        while (!keep(end)) end++
        if (end - i < 2 || r[i].route_type !== "wire" || r[end].route_type !== "wire" || r[i].layer !== r[end].layer) {
          for (let k = i + 1; k <= end; k++) out.push(r[k])
          i = end
          continue
        }
        // within this run, greedily jump as far ahead as a clear straight or L allows
        let a = i
        while (a < end) {
          let done = false
          for (let b = end; b > a + 1 && !done; b--) {
            const w = Math.max(...r.slice(a, b + 1).map((p: any) => p.width))
            for (const path of paths(r[a], r[b])) {
              if (path.length - 2 >= b - a - 1) continue                                   // no fewer points
              const segs = path.slice(1).map((q, k) => ({ x1: path[k].x, y1: path[k].y, x2: q.x, y2: q.y }))
              if (segs.some((s) => Math.hypot(s.x2 - s.x1, s.y2 - s.y1) < 1e-3)) continue
              if (!segs.every((s) => clear(s, r[a].layer, w, net, t))) continue
              const prev = out.length >= 2 && out[out.length - 2].route_type === "wire" && out[out.length - 2].layer === r[a].layer
                ? out[out.length - 2] : undefined
              const next = b + 1 < r.length && r[b + 1].route_type === "wire" && r[b + 1].layer === r[b].layer ? r[b + 1] : undefined
              const chain = [prev, ...path, next].filter(Boolean) as P[]
              let ok = true
              for (let k = 1; k + 1 < chain.length; k++) if (insideAngle(chain[k - 1], chain[k], chain[k + 1]) < 90 - 1e-6) ok = false
              if (!ok) continue
              for (const q of path.slice(1, -1)) out.push({ ...r[a], x: q.x, y: q.y, width: w, start_pcb_port_id: undefined, end_pcb_port_id: undefined })
              out.push(r[b])
              changed += b - a - 1 - (path.length - 2)
              a = b
              done = true
              break
            }
          }
          if (!done) { out.push(r[a + 1]); a++ }
        }
        i = end
      }
      t.route = out.map((p) => Object.fromEntries(Object.entries(p).filter(([, v]) => v !== undefined)))

      // then swap each segment of 1 mm or more that runs off 0/45/90 degrees for an L, where that's clear
      const rr = t.route
      for (let k = 0; k + 1 < rr.length; k++) {
        const a = rr[k], b = rr[k + 1]
        if (a.route_type !== "wire" || b.route_type !== "wire" || a.layer !== b.layer) continue
        const len = Math.hypot(b.x - a.x, b.y - a.y), m = ((((Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI) % 45) + 45) % 45
        if (len < 1 || Math.min(m, 45 - m) <= 1) continue
        if (passed.some((pd) => padTouches({ x1: a.x, y1: a.y, x2: b.x, y2: b.y }, pd))) continue
        const w = Math.max(a.width, b.width)
        const prev = k > 0 && rr[k - 1].route_type === "wire" && rr[k - 1].layer === a.layer ? rr[k - 1] : undefined
        const next = k + 2 < rr.length && rr[k + 2].route_type === "wire" && rr[k + 2].layer === b.layer ? rr[k + 2] : undefined
        for (const path of paths(a, b)) {
          if (path.length !== 3) continue
          const segs = path.slice(1).map((q, j) => ({ x1: path[j].x, y1: path[j].y, x2: q.x, y2: q.y }))
          if (segs.some((s) => Math.hypot(s.x2 - s.x1, s.y2 - s.y1) < 0.05)) continue
          if (!segs.every((s) => clear(s, a.layer, w, net, t))) continue
          const chain = [prev, ...path, next].filter(Boolean) as P[]
          let ok = true
          for (let j = 1; j + 1 < chain.length; j++) if (insideAngle(chain[j - 1], chain[j], chain[j + 1]) < 90 - 1e-6) ok = false
          if (!ok) continue
          const { start_pcb_port_id, end_pcb_port_id, ...rest } = a
          rr.splice(k + 1, 0, { ...rest, x: path[1].x, y: path[1].y, width: w })
          k++
          changed++
          squared++
          break
        }
      }
    }
    if (!changed) break
  }
  for (const { t } of traces) after += t.route.length
  return { before, after, squared }
}

// How many separate pieces of copper each net is in, from its pads, vias and trace segments (the pour aside). The
// build checks straightening never splits a net.
export function netPieces(json: any[]) {
  const of = (t: string) => json.filter((e) => e.type === t)
  const srcPort = new Map(of("source_port").map((p) => [p.source_port_id, p]))
  const pcbPort = new Map(of("pcb_port").map((p) => [p.pcb_port_id, p]))
  const srcTrace = new Map(of("source_trace").map((t) => [t.source_trace_id, t]))
  type F = { net: string; layers: string[]; kind: "seg" | "pad" | "via"; s?: Seg; w?: number; x?: number; y?: number; r?: number;
    rect?: boolean; pw?: number; ph?: number }
  const fs: F[] = []
  for (const h of of("pcb_plated_hole")) {
    const net = srcPort.get(pcbPort.get(h.pcb_port_id)?.source_port_id)?.subcircuit_connectivity_map_key
    if (!net) continue
    const w = h.outer_diameter ?? h.rect_pad_width ?? h.outer_width, ht = h.outer_diameter ?? h.rect_pad_height ?? h.outer_height
    fs.push({ net, layers: ["top", "bottom"], kind: "pad", x: h.x, y: h.y, rect: h.shape !== "circle", pw: w, ph: ht })
  }
  for (const v of of("pcb_via")) fs.push({ net: v.subcircuit_connectivity_map_key, layers: ["top", "bottom"], kind: "via", x: v.x, y: v.y, r: v.outer_diameter / 2 })
  for (const t of of("pcb_trace")) {
    const net = srcTrace.get(t.source_trace_id)?.subcircuit_connectivity_map_key ?? t.pcb_trace_id
    const r = t.route
    for (let i = 0; i + 1 < r.length; i++) {
      const a = r[i], b = r[i + 1]
      if (a.route_type === "via" || b.route_type === "via") {                      // a via in the route joins its layers
        const p = a.route_type === "via" ? a : b
        fs.push({ net, layers: ["top", "bottom"], kind: "via", x: p.x, y: p.y, r: 0.01 })
        continue
      }
      if (a.layer !== b.layer) continue
      fs.push({ net, layers: [a.layer], kind: "seg", s: { x1: a.x, y1: a.y, x2: b.x, y2: b.y }, w: Math.max(a.width, b.width) })
    }
  }
  const gap = (a: F, b: F): number => {
    if (a.kind !== "seg" && b.kind === "seg") return gap(b, a)
    if (a.kind === "seg" && b.kind === "seg") return segSegDist(a.s!, b.s!) - a.w! / 2 - b.w! / 2
    if (a.kind === "seg") {
      if (b.kind === "via") return segDist(b.x!, b.y!, a.s!) - b.r! - a.w! / 2
      return (b.rect ? segRectDist(a.s!, b.x!, b.y!, b.pw!, b.ph!) : segDist(b.x!, b.y!, a.s!) - b.pw! / 2) - a.w! / 2
    }
    const ra = a.kind === "via" ? a.r! : Math.max(a.pw!, a.ph!) / 2, rb = b.kind === "via" ? b.r! : Math.max(b.pw!, b.ph!) / 2
    return Math.hypot(a.x! - b.x!, a.y! - b.y!) - ra - rb
  }
  const pieces = new Map<string, number>()
  const byNet = new Map<string, F[]>()
  for (const f of fs) byNet.set(f.net, [...(byNet.get(f.net) ?? []), f])
  for (const [net, list] of byNet) {
    const parent = list.map((_, i) => i)
    const find = (i: number): number => (parent[i] === i ? i : (parent[i] = find(parent[i])))
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) {
      if (!list[i].layers.some((l) => list[j].layers.includes(l))) continue
      if (gap(list[i], list[j]) <= 1e-3) parent[find(i)] = find(j)
    }
    pieces.set(net, new Set(list.map((_, i) => find(i))).size)
  }
  return pieces
}
