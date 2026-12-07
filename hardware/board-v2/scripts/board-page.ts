// Writes out/board_viewer.html: the board in 3D with its build steps, as one page to publish.
//
// Both faces are drawn from out/circuit.json (copper, ground pour, pads, vias, silkscreen in tscircuit's stroke
// font), the same data the Gerbers come from. The parts are modelled in the page, from PARTS below and the pin
// positions in circuit.json. Run `npm run build` first; then `npm run page`.
import { readFileSync, writeFileSync } from "node:fs"
import { Resvg } from "@resvg/resvg-js"
import { SILK_MIN_STROKE, textLines, textStroke } from "./silk-text"

type P = { x: number; y: number; bulge?: number }
const cj: any[] = JSON.parse(readFileSync("out/circuit.json", "utf8"))
const of = (t: string) => cj.filter((e) => e.type === t)
const r3 = (n: number) => Math.round(n * 1000) / 1000

// ---------------------------------------------------------------- pins, by part
const src = new Map(of("source_component").map((e) => [e.source_component_id, e]))
const comp = new Map(of("pcb_component").map((e) => [e.pcb_component_id, e]))
const pcbPort = new Map(of("pcb_port").map((e) => [e.pcb_port_id, e]))
const srcPort = new Map(of("source_port").map((e) => [e.source_port_id, e]))
const pins: Record<string, { n: number; name: string; x: number; y: number; d: number; pad: number }[]> = {}
for (const h of of("pcb_plated_hole")) {
  const ref = src.get(comp.get(h.pcb_component_id).source_component_id).name
  const sp = srcPort.get(pcbPort.get(h.pcb_port_id)?.source_port_id)
  ;(pins[ref] ??= []).push({
    n: sp.pin_number, name: sp.name, x: r3(h.x), y: r3(h.y), d: h.hole_diameter ?? h.hole_width,
    pad: h.outer_diameter ?? h.rect_pad_width ?? h.outer_width,
  })
}
for (const k in pins) pins[k].sort((a, b) => a.n - b.n)

// ---------------------------------------------------------------- the board's faces
const board = of("pcb_board")[0]
const outline: P[] = board.outline
const M = 1
const box = {
  x0: Math.min(...outline.map((p) => p.x)) - M, x1: Math.max(...outline.map((p) => p.x)) + M,
  y0: Math.min(...outline.map((p) => p.y)) - M, y1: Math.max(...outline.map((p) => p.y)) + M,
}
const COL = { mask: "#174a2d", cu: "#2a6b42", pad: "#d6d7d1", drill: "#0d0f0e", silk: "#f4f3ec" }

const pt = (p: P) => `${r3(p.x)} ${r3(p.y)}`
function ring(vs: P[]) {
  // a closed ring; a vertex's bulge makes the edge after it an arc (4 atan|b| of turn, CCW when positive)
  let d = `M${pt(vs[0])}`
  for (let i = 0; i < vs.length; i++) {
    const a = vs[i], b = vs[(i + 1) % vs.length]
    if (a.bulge && Math.abs(a.bulge) > 1e-9) {
      const th = 4 * Math.atan(Math.abs(a.bulge)), ch = Math.hypot(b.x - a.x, b.y - a.y)
      const rad = ch / (2 * Math.sin(th / 2))
      d += `A${r3(rad)} ${r3(rad)} 0 ${th > Math.PI ? 1 : 0} ${a.bulge > 0 ? 1 : 0} ${pt(b)}`
    } else d += `L${pt(b)}`
  }
  return d + "Z"
}

function face(layer: "top" | "bottom") {
  const o: string[] = []
  const W = box.x1 - box.x0, H = box.y1 - box.y0
  o.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${r3(box.x0)} ${r3(-box.y1)} ${r3(W)} ${r3(H)}">`)
  o.push(`<g transform="scale(1,-1)">`)
  o.push(`<path fill="${COL.mask}" d="${ring(outline)}"/>`)
  for (const p of of("pcb_copper_pour").filter((p) => p.layer === layer)) {
    const b = p.brep_shape
    o.push(`<path fill="${COL.cu}" fill-rule="evenodd" d="${ring(b.outer_ring.vertices)}${b.inner_rings.map((r: any) => ring(r.vertices)).join("")}"/>`)
  }
  o.push(`<g stroke="${COL.cu}" stroke-linecap="round" fill="none">`)
  for (const t of of("pcb_trace")) {
    const r = t.route
    for (let i = 0; i + 1 < r.length; i++) {
      const a = r[i], b = r[i + 1]
      const lay = a.route_type === "via" ? a.to_layer : a.layer
      if (lay !== layer) continue
      o.push(`<path stroke-width="${a.width ?? b.width}" d="M${pt(a)}L${pt(b)}"/>`)
    }
  }
  o.push(`</g><g stroke="${COL.silk}" stroke-linecap="round" fill="none">`)
  for (const s of of("pcb_silkscreen_path").filter((s) => s.layer === layer))
    o.push(`<path stroke-width="${Math.max(SILK_MIN_STROKE, s.stroke_width)}" d="M${s.route.map(pt).join("L")}"/>`)
  for (const t of of("pcb_silkscreen_text").filter((t) => t.layer === layer)) {
    const d = textLines(t).map(([a, b, c, e]) => `M${a} ${b}L${c} ${e}`).join("")
    if (d) o.push(`<path stroke-width="${r3(textStroke(t.font_size))}" d="${d}"/>`)
  }
  o.push(`</g><g fill="${COL.pad}">`)
  for (const h of of("pcb_plated_hole")) {
    if (h.shape === "circle") o.push(`<circle cx="${r3(h.x)}" cy="${r3(h.y)}" r="${h.outer_diameter / 2}"/>`)
    else if (h.shape === "pill") {
      const w = h.outer_width, ht = h.outer_height
      o.push(`<rect x="${r3(h.x - w / 2)}" y="${r3(h.y - ht / 2)}" width="${w}" height="${ht}" rx="${Math.min(w, ht) / 2}"/>`)
    } else {
      const w = h.rect_pad_width, ht = h.rect_pad_height
      o.push(`<rect x="${r3(h.x - w / 2)}" y="${r3(h.y - ht / 2)}" width="${w}" height="${ht}"/>`)
    }
  }
  for (const v of of("pcb_via")) o.push(`<circle cx="${r3(v.x)}" cy="${r3(v.y)}" r="${v.outer_diameter / 2}"/>`)
  o.push(`</g><g fill="${COL.drill}">`)
  for (const h of [...of("pcb_plated_hole"), ...of("pcb_via"), ...of("pcb_hole")])
    o.push(`<circle cx="${r3(h.x)}" cy="${r3(h.y)}" r="${(h.hole_diameter ?? h.hole_width) / 2}"/>`)
  o.push(`</g></g></svg>`)
  return o.join("")
}

// ---------------------------------------------------------------- parts (kinds are modelled in the page)
const BAND = { black: "#1b1b1b", brown: "#6b3a1e", red: "#c62d22", orange: "#e5751f", yellow: "#e2c22a", blue: "#2f5fb5",
  grey: "#8a8a8a", gold: "#c9a43a" }
// styles: the lights a part is fitted for (all when missing); opt: the styles where it's optional
const PIX = ["bullets", "rings"], ALL = ["bullets", "rings", "mr16"]
const PARTS: Record<string, any>[] = [
  { key: "R1", kind: "resistor", label: "680 Ω resistor", spec: "0.6 W metal film, 0207 size",
    note: "In series with the data line. If a 12 V wire touches DATA, it holds the current to what U2 can take, and takes 0.21 W doing it.",
    body: "#d8c59c", bands: [BAND.blue, BAND.grey, BAND.brown, BAND.gold], styles: PIX },
  { key: "R4", kind: "resistor", label: "10 kΩ resistor", spec: "1/4 W, 5 %",
    note: "Holds U2's gate 2 input low, so the MR16 switch is off while the XIAO boots. Every build has it.",
    body: "#d8c59c", bands: [BAND.brown, BAND.black, BAND.orange, BAND.gold] },
  { key: "R3", kind: "resistor", label: "100 Ω resistor", spec: "1/4 W, 5 %", note: "Q1's gate resistor.",
    body: "#d8c59c", bands: [BAND.brown, BAND.black, BAND.brown, BAND.gold], styles: ["mr16"] },
  { key: "R5", kind: "resistor", label: "100 kΩ resistor", spec: "1/4 W, 5 %",
    note: "Holds Q1's gate low if U2 has no power or is out of its socket.",
    body: "#d8c59c", bands: [BAND.brown, BAND.black, BAND.yellow, BAND.gold], styles: ["mr16"] },
  { key: "R2", kind: "resistor", label: "10 kΩ resistor", spec: "1/4 W, 1 %", note: "The NTC divider.",
    body: "#5b8fcb", bands: [BAND.brown, BAND.black, BAND.black, BAND.red, BAND.brown], opt: ALL },
  ...["D1", "D2", "D3", "D4"].map((k) => ({ key: k, kind: "diode", label: "1N5819", spec: "1 A 40 V Schottky",
    note: "The bridge: 12 V in works either way round.", len: 5.2, dia: 2.7 })),
  { key: "D6", kind: "diode", label: "1N5819", spec: "1 A 40 V Schottky",
    note: "Feeds the XIAO from the 5 V rail, so USB can't back-feed it.", len: 5.2, dia: 2.7 },
  { key: "D7", kind: "diode", label: "BAT43", spec: "200 mA 30 V Schottky, glass",
    note: "Clamps the data line to 5 V, so a 12 V wire touching DATA can't push current into U2.", len: 3.9, dia: 1.7,
    glass: true, styles: PIX },
  { key: "D5", kind: "diode", label: "P6KE20CA", spec: "Bidirectional TVS", note: "Clamps spikes on the 12 V in.",
    len: 7.6, dia: 3.6, band: false, opt: ALL },
  { key: "C2", kind: "ceramic", label: "100 nF ceramic", spec: "5.08 mm leads", note: "Decouples U2." },
  { key: "C4", kind: "ceramic", label: "100 nF ceramic", spec: "5.08 mm leads", note: "Filters the NTC reading.", opt: ALL },
  { key: "U2", kind: "dip", label: "SN74HCT125N", spec: "DIP-14", note: "Lifts the XIAO's 3.3 V data to 5 V.",
    text: "SN74HCT125N" },
  { key: "Q1", kind: "to220flat", label: "Infineon IRLZ44NPBF", spec: "Logic-level MOSFET, TO-220",
    note: "Switches the MR16's negative side. Lies flat, metal tab up.", styles: ["mr16"] },
  { key: "U3S", pins: "U3", kind: "socket", label: "Female headers × 2", spec: "7-pin, 2.54 mm, 8.5 mm tall",
    note: "The XIAO's socket." },
  { key: "JP1", kind: "jumper", label: "3-pin header", spec: "2.54 mm",
    note: "Picks the lights' supply. A wire link in the right pair of holes does the same job." },
  { key: "J3", kind: "jst", label: "JST B2B-XH-A", spec: "2-pin XH", note: "The cup's 10k NTC plugs in here.", opt: ALL },
  { key: "J2", kind: "mkds", label: "Phoenix MKDS 1,5/3-5,08", spec: "3-pole screw terminal, in positions 1–3",
    note: "The lights: GND, DATA, LED+.", only: [1, 2, 3], styles: PIX },
  { key: "J2M", pins: "J2", kind: "mkds", label: "Phoenix MKDS 1,5/2-5,08", spec: "2-pole screw terminal, in positions 3–4",
    note: "The MR16: LED+ and SW-.", only: [3, 4], styles: ["mr16"] },
  { key: "C3", kind: "elec", label: "330 µF 25 V", spec: "8 × 11.5 mm", note: "On the lights' supply.", dia: 8, h: 11.5,
    styles: PIX, opt: ["bullets"] },
  { key: "C1", kind: "elec", label: "470 µF 25 V", spec: "10 × 12.5 mm", note: "On the 12 V rail.", dia: 10, h: 12.5 },
  { key: "F1", kind: "polyfuse", label: "Bourns MF-R075", spec: "0.75 A hold, 1.5 A trip", note: "Resettable fuse on the 12 V in." },
  { key: "U1", kind: "sip", label: "TRACO TSR 2-2450N", spec: "12 V to 5 V, 2 A", note: "7805 pinout. The rings need its 2 A.",
    text: "TRACO POWER\nTSR 2-2450N", w: 14, d: 7.6, h: 10.2, styles: ["rings"] },
  { key: "U1E", pins: "U1", kind: "sip", label: "RECOM R-78E5.0-1.0", spec: "12 V to 5 V, 1 A",
    note: "7805 pinout. Plenty for the XIAO and U2.", text: "RECOM\nR-78E5.0-1.0", w: 11.6, d: 8.5, h: 10.4,
    styles: ["bullets", "mr16"] },
  { key: "J1", kind: "header", side: "bottom", label: "Phoenix MSTBVA 2,5/2-G-5,08", spec: "Vertical header, back face",
    note: "12 V in, either way round." },
  { key: "J1P", pins: "J1", kind: "plug", side: "bottom", label: "Phoenix MSTB 2,5/2-ST-5,08", spec: "Plug",
    note: "On the light's cable; it pulls off toward the gland." },
  { key: "JPS", pins: "JP1", kind: "shunt", label: "Shunt", spec: "2.54 mm",
    note: "1–2: 12 V for the bullets or an MR16. 2–3: 5 V for the rings." },
  { key: "U3", kind: "xiao", label: "Seeed XIAO ESP32-C6", spec: "With its male pins", note: "USB-C toward the top edge." },
]
for (const p of PARTS) {
  p.pins = pins[p.pins ?? p.key]?.filter((q) => !p.only || p.only.includes(q.n))
  if (!p.pins?.length) throw new Error(`no pins for ${p.key}`)
}

// ---------------------------------------------------------------- build steps
// adds: the parts that go on; ring: pins to ring (ref.pin), by default every pin of the parts added; view: camera.
// text can be one string, or one per style. styles: the lights the step is for (all when missing). A step whose
// parts aren't fitted for the chosen light drops out of the list.
type T = string | Record<string, string>
const S = (title: string, adds: string[], view: string, text: T, ring?: string[], styles?: string[]) =>
  ({ title, adds, view, text, ring, styles })
const STEPS: any[] = [
  { phase: "Low parts first", text: "Pick your light under the picture: the list only shows its parts. Fit each part from the front, the face with the XIAO's outline, then solder it on the back and clip the leads to about 1 mm." },
  S("R1, 680 Ω", ["R1"], "top", "Bands blue, grey, brown, or blue, grey, black, black on a 5-band 1 % part. Lying flat at the bottom left, beside J2. Either way round."),
  S("R4, 10 kΩ", ["R4"], "top",
    "Bands brown, black, orange. Lying flat between U2 and the XIAO's socket, running up and down. Either way round. " +
    "Every build has it."),
  S("R3, 100 Ω", ["R3"], "top", "Bands brown, black, brown. Lying flat, running up and down, right of Q1's holes. Either way round."),
  S("R5, 100 kΩ", ["R5"], "top", "Bands brown, black, yellow. Lying flat, running up and down, left of U2. Either way round."),
  S("R2, 10 kΩ", ["R2"], "top", "Bands brown, black, black, red, brown. Lying flat at the top left. Either way round."),
  S("D1–D4, 1N5819", ["D1", "D2", "D3", "D4"], "top",
    "The bridge, on the right. Every band goes to the right, on the white bar printed beside the right-hand hole."),
  S("D6, 1N5819", ["D6"], "top", "Upright beside the XIAO's socket. The band goes to the top, on its printed bar."),
  S("D7, BAT43", ["D7"], "top",
    "The small glass diode, lying flat under R1. The band goes to the right, on its printed bar. Bend its leads gently: " +
    "the glass cracks if you bend them right at the body."),
  S("D5, P6KE20CA", ["D5"], "top", "The TVS, under the bridge. It works both ways, so either way round."),
  S("C2 and C4, 100 nF", ["C2", "C4"], "top", "Beside U2's top end. Either way round. C4 is only needed with the NTC."),
  S("U2, SN74HCT125N", ["U2"], "front",
    "Notch toward the top edge, so pin 1 is the square pad at its top left. A DIP-14 socket is fine: there's room."),
  S("Q1, IRLZ44N", ["Q1"], "front",
    "It lies flat over its printed outline, <strong>metal tab up</strong>. Bend the three legs down 90° about 3.5 mm " +
    "from the body so they drop into G, D and S, then solder and clip them."),
  { phase: "Sockets and connectors" },
  S("XIAO socket", ["U3S"], "front",
    "Push the two female headers into the board, push the XIAO's male pins into them, and lay the XIAO on top, " +
    "USB-C toward the top edge. Solder the XIAO's pins, then turn the board over and solder the headers. That keeps " +
    "everything square. Take the XIAO out again until the end."),
  S("JP1, 3-pin header", ["JP1"], "front", {
    bullets: "Short ends of the pins into the board, and leave the shunt off for now. Or skip the header and solder a wire link across 1–2.",
    rings: "Short ends of the pins into the board, and leave the shunt off for now. Or skip the header and solder a wire link across 2–3.",
    mr16: "Short ends of the pins into the board, and leave the shunt off for now. Or skip the header and solder a wire link across 1–2.",
  }),
  S("J3, JST XH", ["J3"], "front", "Match the printed outline. The NTC works either way round, so its plug can't go in wrong."),
  S("J2, 3-pole terminal", ["J2"], "front",
    "In positions 1–3: screws up, wire entries toward the XIAO. From the left: GND, DATA, LED+, as printed under it. " +
    "Position 4, SW-, stays empty."),
  S("J2, 2-pole terminal", ["J2M"], "front",
    "In positions 3–4, LED+ and SW-: screws up, wire entries toward the XIAO. Positions 1 and 2 stay empty."),
  { phase: "Tall parts" },
  S("C3, 330 µF", ["C3"], "front", "+ lead in the square pad, on the left. The stripe on its side (−) faces right."),
  S("C1, 470 µF", ["C1"], "front", "+ lead in the square pad, on the left, by the printed +. The stripe faces right."),
  S("F1, MF-R075", ["F1"], "front", "Either way round. Push it down to the kinks in its legs."),
  S("U1, TSR 2-2450N", ["U1"], "front",
    "Printed face toward the board's centre, so its pins run IN, ground, OUT from the left, as printed under them."),
  S("U1, R-78E5.0-1.0", ["U1E"], "front",
    "Printed face toward the board's centre, so its pins run IN, ground, OUT from the left, as printed under them. " +
    "The lights don't run from it, so its 1 A is plenty."),
  { phase: "The back" },
  S("J1, input header", ["J1"], "back",
    "On the back face: push its pins through from the back and solder them on the front. The plug comes off " +
    "toward the gland, so the opening faces away from the board."),
  { phase: "Check it" },
  S("Meter, power off", [], "front",
    "Ohms between C1's two leads (12 V and ground), then between U1's OUT and middle pins (5 V and ground). Both should " +
    "climb past a few hundred ohms as the meter charges the capacitors. A steady near-zero reading is a short.",
    ["C1.1", "C1.2", "U1.2", "U1.3"]),
  S("First power", ["J1P"], "front",
    "Plug in 12 V, either way round, with the supply's current limit at about 0.2 A. C1 should read about 11.2 V " +
    "(12 V less two diodes), U1's OUT 5.0 V, and the socket's 5 V pin, top right, about 4.7 V.",
    ["C1.1", "C1.2", "U1.3", "U3.14"]),
  { phase: "Finish" },
  S("Shunt on JP1", ["JPS"], "front", {
    bullets: "<strong>On 1–2, for 12 V.</strong> Skip this if you soldered a wire link.",
    rings: "<strong>On 2–3, for 5 V.</strong> Rings on 1–2 get 12 V and burn out. Skip this if you soldered a wire link.",
    mr16: "<strong>On 1–2, for 12 V.</strong> Skip this if you soldered a wire link.",
  }),
  S("XIAO ESP32-C6", ["U3"], "front", "Flash it over USB-C first, then push it into the socket, USB-C toward the top edge."),
  S("Wire it", [], "front",
    "Before the divider goes on: the lights' GND, DATA and LED+ into J2, left to right, and the NTC's plug into J3. " +
    "Both go up through the divider's wire hole, right above J2. The FPC antenna's lead clicks onto the XIAO's U.FL socket.",
    ["J2.1", "J2.2", "J2.3", "J3.1", "J3.2"], PIX),
  S("Wire it", [], "front",
    "Before the divider goes on: the bulb socket's two leads into J2's LED+ and SW-, either way round, and the NTC's " +
    "plug into J3 if you fitted one. They go up through the divider's wire hole, right above J2. The FPC antenna's " +
    "lead clicks onto the XIAO's U.FL socket. In ESPHome, D2 (GPIO2) high turns the bulb on.",
    ["J2.3", "J2.4", "J3.1", "J3.2"], ["mr16"]),
  { phase: "Later" },
  S("Spare pins, J4", [], "top",
    "Nothing to fit. The holes above the XIAO are for adding parts later. The row nearest the XIAO is its spare pins, " +
    "D3 to D10 (GPIO21, 22, 23, 16, 17, 19, 20, 18), all 3.3 V only. Then, going up: 3.3 V; the I²C bus, three SDA " +
    "on the left and three SCL on the right (D4 and D5 are the same two signals); ground; then 5 V on the left and " +
    "12 V on the right. Solder wires straight in: a header with Dupont leads stands too tall to fit under the divider.",
    pins.J4.map((q) => `J4.${q.n}`)),
]
let n = 0
const stepOf: Record<string, any> = {}
for (const s of STEPS) {
  if (s.title === undefined) continue
  s.id = ++n
  for (const k of s.adds) {
    if (stepOf[k]) throw new Error(`${k} added twice`)
    stepOf[k] = s
  }
}
for (const p of PARTS) {
  const s = stepOf[p.key]
  if (!s) throw new Error(`${p.key} has no build step`)
  if (s.styles && (p.styles ?? ALL).some((st: string) => !s.styles.includes(st))) throw new Error(`${p.key}'s step is for fewer lights`)
  p.sid = s.id
}
for (const st of ALL) {
  const fitted = PARTS.filter((p) => (p.styles ?? ALL).includes(st)).map((p) => p.key)
  console.log(`  ${st}: ${fitted.length} parts (${fitted.join(" ")})`)
}

const data = {
  board: { outline: outline.map((p) => [r3(p.x), r3(p.y)]), t: board.thickness, box,
    holes: [...of("pcb_plated_hole").map((h) => [r3(h.x), r3(h.y), (h.hole_diameter ?? h.hole_width) / 2, 1]),
      ...of("pcb_hole").map((h) => [r3(h.x), r3(h.y), h.hole_diameter / 2, 0])] },
  faces: Object.fromEntries((["top", "bottom"] as const).map((l) => {
    // drawn to PNG here: Safari won't upload a canvas that an SVG image was drawn into as a WebGL texture
    const png = new Resvg(face(l), { fitTo: { mode: "width", value: 3072 } }).render().asPng()
    writeFileSync(`out/board-face-${l}.png`, png)
    return [l, `data:image/png;base64,${Buffer.from(png).toString("base64")}`]
  })),
  parts: PARTS,
  steps: STEPS,
  ringOnly: { J4: pins.J4 },   // holes a step rings that no part fills
}
const tpl = readFileSync("scripts/board-page.html", "utf8")
if (!tpl.includes("/*DATA*/null")) throw new Error("template has no /*DATA*/null")
const html = tpl.replace("/*DATA*/null", () => JSON.stringify(data))
writeFileSync("out/board_viewer.html", html)
console.log(`out/board_viewer.html: ${(html.length / 1e3).toFixed(0)} kB, ${PARTS.length} parts, ${n} steps`)
