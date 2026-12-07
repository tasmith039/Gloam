"""
The pixel insert's signals on the perfboard (V1): each signal from signals_v1.json traced over the real board, hop by
hop, with dots moving the way it flows along the strips, buses and wires that carry it.

The board is pixel_board_guide.board_svg(), the build guide's drawing, with every part on it. The conductors are the
same layout data (spotlight.py's strips, PX_BUSES, px_routes() and PX_BELOW), and each hop starts at the holes of its
pins from out/pixel_netlist.json, so the paths can't drift from the board. The same signals on the schematic are
out/pixel_schematic_signals.html (pixel_schematic_v1.ts).

Run:   ../../.venv/bin/python pixel_netlist.py && ../../.venv/bin/python pixel_signal_paths.py
       ->  out/pixel_signal_paths.html
"""
import heapq
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spotlight as S  # noqa: E402
import pixel_board_guide as G  # noqa: E402

OUT = os.path.join(HERE, "out", "pixel_signal_paths.html")
SCHEMATIC_SIGNALS_URL = "pixel_schematic_signals.html"
PART_KEY = {"C1": "cap", "C2": "c01", "F1": "fuse", "U1": "reg", "U3": "dip"}   # ref -> its group on the board


class Every(dict):
    """A step_of for board_svg that puts every part on the board."""
    def __contains__(self, k):
        return True

    def __missing__(self, k):
        return 0


def conductors():
    """Every piece of copper or wire as (node a, node b, [(u, v), ...]). Nodes are holes, the capacitor's leads
    ("cap+", "cap-"), and "call:<hole>", the far end of a conductor that comes up from below."""
    used = G.uses()
    edges = []
    strips = {}
    for h in used:
        strips.setdefault(S.px_strip(h), []).append(h)
    for hs in strips.values():
        hs.sort(key=lambda h: S.PX_ROWS.index(h[0]))
        for a, b in zip(hs, hs[1:]):
            edges.append((a, b, [G.huv(a), G.huv(b)]))
    for _, hs in S.PX_BUSES:
        for a, b in zip(hs, hs[1:]):
            edges.append((a, b, [G.huv(a), G.huv(b)]))
    for (_, a, b), pts in S.px_routes().items():
        edges.append((a, b, [G.uv(x, z) for x, _, z in pts]))
    for _, h, _ in S.PX_BELOW:
        edges.append((f"call:{h}", h, [G.leader_end(h), G.huv(h)]))
    return edges


def flow(edges, sources):
    """Distance from the sources along the conductors, then every piece as [u1, v1, u2, v2, d1, d2]."""
    adj = {}
    for i, (a, b, pts) in enumerate(edges):
        n = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
        adj.setdefault(a, []).append((b, n)); adj.setdefault(b, []).append((a, n))
    dist = {s: 0.0 for s in sources}
    q = [(0.0, s) for s in sources]
    while q:
        d, x = heapq.heappop(q)
        if d > dist.get(x, math.inf):
            continue
        for y, n in adj.get(x, ()):
            if d + n < dist.get(y, math.inf):
                dist[y] = d + n
                heapq.heappush(q, (d + n, y))
    segs = []
    for a, b, pts in edges:
        if a not in dist:
            continue
        da, db = dist[a], dist[b]
        total = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
        peak = (db + total - da) / 2           # where flow from a meets flow from b
        s0 = 0.0
        for p, q in zip(pts, pts[1:]):
            n = math.dist(p, q)
            if n == 0:
                continue
            cuts = [(0.0, p)]
            if s0 < peak < s0 + n:
                t = (peak - s0) / n
                cuts.append((peak - s0, (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)))
            cuts.append((n, q))
            for (l1, p1), (l2, p2) in zip(cuts, cuts[1:]):
                d1 = min(da + s0 + l1, db + total - s0 - l1)
                d2 = min(da + s0 + l2, db + total - s0 - l2)
                segs.append([round(v, 2) for v in (*p1, *p2, d1, d2)])
            s0 += n
    return segs


def main():
    doc = json.load(open(os.path.join(HERE, "out", "pixel_netlist.json")))
    holes = doc["holes"]
    net_of = {p: n["key"] for n in doc["nets"] for p in n["ports"]}
    below = {h for _, h, _ in S.PX_BELOW}
    signals = json.load(open(os.path.join(HERE, "signals_v1.json")))
    edges = conductors()
    out = []
    for sg in signals:
        hops, refs = [], set()
        for hop in sg["hops"]:
            srcs = [f"call:{holes[p]}" if holes[p] in below else holes[p] for p in hop["from"] if p in holes]
            segs = flow(edges, srcs) if srcs else []
            nets = {net_of[p] for p in hop["from"]}
            refs |= {p.split(".")[0] for n in doc["nets"] if n["key"] in nets for p in n["ports"]}
            refs |= {p.split(".")[0] for p in hop["at"]}
            hops.append({"say": hop["say"], "segs": segs, "rings": [[round(c, 2) for c in G.huv(h)] for h in sorted({holes[p] for p in hop["at"] if p in holes})]})
        keys = sorted({PART_KEY.get(r, r) for r in refs})
        out.append({"id": sg["id"], "name": sg["name"], "color": sg["color"], "what": sg["what"], "hops": hops, "parts": keys})
    board = G.board_svg(Every(), {})
    board = board.replace('<svg class="board"', '<svg class="board" id="board"', 1).replace("</svg>", '<g id="lines"></g><g id="rings"></g><g id="dots"></g></svg>')
    css = re.search(r"<style>(.*?)</style>", G.TEMPLATE, re.S).group(1).replace("{{", "{").replace("}}", "}")
    html = (PAGE.replace("/*GUIDE_CSS*/", css).replace("<!--BOARD-->", board)
            .replace("/*DATA*/null", json.dumps(out, ensure_ascii=False)).replace("SCHEMATIC_SIGNALS_URL", SCHEMATIC_SIGNALS_URL))
    with open(OUT, "w") as fh:
        fh.write(html)
    n = sum(len(h["segs"]) for s in out for h in s["hops"])
    print(f"{os.path.relpath(OUT, HERE)}: {len(html) // 1024} kB, {len(out)} signals, {n} pieces of path")


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Landscape Spotlight V1: signals on the board</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;600&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Sans+Condensed:wght@600;700&display=swap">
<style>
/*GUIDE_CSS*/
.sig-grid { display: grid; grid-template-columns: minmax(0, 1.9fr) minmax(280px, 1fr); gap: 18px; align-items: start; }
@media (max-width: 900px) { .sig-grid { grid-template-columns: minmax(0, 1fr); } }
.sig-grid svg.board { min-width: 600px; }
svg.board.dim [data-k] { opacity: .28; transition: opacity .2s; }
svg.board.dim [data-k].on { opacity: 1; }
svg.board.dim .strip { opacity: .12; }
#lines path { fill: none; stroke: var(--sig); stroke-width: .95; stroke-linecap: round; stroke-linejoin: round; opacity: .9; }
#dots circle { fill: #fff; stroke: var(--sig); stroke-width: .28; }
#rings circle { fill: none; stroke: var(--sig); stroke-width: .42; }
.sigs { display: flex; flex-wrap: wrap; gap: 8px; }
.sigbtn { font: 600 14px/1 var(--font); border: 1px solid var(--rule); background: var(--surface); color: var(--fg);
  border-radius: 999px; padding: 8px 12px; cursor: pointer; display: inline-flex; align-items: center; gap: 8px; }
.sigbtn i { width: 12px; height: 12px; border-radius: 50%; background: var(--c); display: inline-block; }
.sigbtn[aria-pressed="true"] { border-color: var(--c); box-shadow: inset 0 0 0 1px var(--c); }
.what { color: var(--muted); margin: 0; font-size: 14px; }
ol.hops { margin: 0; padding: 0; list-style: none; display: grid; gap: 6px; }
ol.hops button { all: unset; box-sizing: border-box; display: grid; grid-template-columns: 26px 1fr; gap: 8px; width: 100%;
  padding: 8px 10px; border-radius: 8px; border: 1px solid var(--rule); cursor: pointer; font-size: 14px; line-height: 1.45; }
ol.hops button b { font: 600 12px/22px var(--mono); text-align: center; border-radius: 50%; width: 22px; height: 22px;
  background: var(--sig); color: #fff; }
ol.hops button[aria-pressed="true"] { border-color: var(--sig); background: color-mix(in srgb, var(--sig) 9%, var(--surface)); }
ol.hops button.off { opacity: .55; }
ol.hops button:focus-visible, .sigbtn:focus-visible, .ghost:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.off-note { font-size: 12px; color: var(--muted); display: block; }
.hint { color: var(--muted); font-size: 13px; margin: 0; }
.hint a { color: var(--accent); }
</style></head><body>
<div class="wrap">
<header>
  <div class="eyebrow">Landscape Spotlight V1 · pixel insert</div>
  <h1>Signals on the board</h1>
  <p class="lede">Each signal traced over the real perfboard, hop by hop: the strips, buses and wires that carry it light up,
  and the dots move the way it flows. Pick a signal, then a hop to follow it on its own.</p>
</header>
<div class="sig-grid">
  <div class="fig"><div class="scroll"><!--BOARD--></div>
    <p class="hint" style="padding:8px 2px">Component side, column 1 (the hood end) on the left. Dashed leaders are wires that come
    up through the card from below. The same signals on <a href="SCHEMATIC_SIGNALS_URL">the schematic</a>.</p></div>
  <div class="panel">
    <div class="sigs" id="sigs"></div>
    <p class="what" id="what"></p>
    <div class="count"><span class="phase-name">Hops</span><button class="ghost" id="all">Show all</button></div>
    <ol class="hops" id="hops"></ol>
  </div>
</div>
</div>
<script>
const D = /*DATA*/null
const svg = document.getElementById("board"), lines = document.getElementById("lines"),
  dots = document.getElementById("dots"), rings = document.getElementById("rings")
const NS = "http://www.w3.org/2000/svg", GAP = 3.2, SPEED = 7
let cur = D.find(s => s.id === "data") || D[0], hop = -1, segs = []
const el = (t, a) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); return e }
function show() {
  document.documentElement.style.setProperty("--sig", cur.color)
  svg.classList.add("dim")
  svg.querySelectorAll("[data-k]").forEach(g => g.classList.toggle("on", cur.parts.includes(g.dataset.k)))
  const hs = hop < 0 ? cur.hops : [cur.hops[hop]]
  segs = hs.flatMap(h => h.segs)
  lines.replaceChildren(...segs.map(s => el("path", { d: `M${s[0]} ${s[1]}L${s[2]} ${s[3]}` })))
  rings.replaceChildren(...hs.flatMap(h => h.rings).map(([u, v]) => el("circle", { cx: u, cy: v, r: 1.45 })))
  document.querySelectorAll(".sigbtn").forEach(b => b.setAttribute("aria-pressed", b.dataset.id === cur.id))
  document.getElementById("what").textContent = cur.what
  const ol = document.getElementById("hops")
  ol.replaceChildren(...cur.hops.map((h, i) => {
    const li = document.createElement("li"), b = document.createElement("button")
    b.innerHTML = `<b>${i + 1}</b><span></span>`
    b.querySelector("span").textContent = h.say
    if (!h.segs.length) { b.classList.add("off"); const n = document.createElement("span"); n.className = "off-note"; n.textContent = "Off the board"; b.querySelector("span").append(n) }
    b.setAttribute("aria-pressed", i === hop)
    b.onclick = () => { hop = hop === i ? -1 : i; show() }
    li.append(b); return li
  }))
  document.getElementById("all").disabled = hop < 0
}
D.forEach(s => {
  const b = document.createElement("button"); b.className = "sigbtn"; b.dataset.id = s.id; b.style.setProperty("--c", s.color)
  b.innerHTML = "<i></i>"; b.append(s.name); b.onclick = () => { cur = s; hop = -1; show() }
  document.getElementById("sigs").append(b)
})
document.getElementById("all").onclick = () => { hop = -1; show() }
const still = matchMedia("(prefers-reduced-motion: reduce)").matches
function frame(t) {
  const ph = still ? 0 : (t / 1000 * SPEED) % GAP, out = []
  for (const [x1, y1, x2, y2, d1, d2] of segs) {
    if (d1 === d2) continue
    const lo = Math.min(d1, d2), hi = Math.max(d1, d2)
    for (let s = ph + Math.ceil((lo - ph) / GAP) * GAP; s <= hi; s += GAP) {
      const k = (s - d1) / (d2 - d1)
      out.push(el("circle", { cx: (x1 + (x2 - x1) * k).toFixed(2), cy: (y1 + (y2 - y1) * k).toFixed(2), r: .55 }))
    }
  }
  dots.replaceChildren(...out)
  if (!still) requestAnimationFrame(frame)
}
show(); requestAnimationFrame(frame)
</script></body></html>
"""

if __name__ == "__main__":
    main()
