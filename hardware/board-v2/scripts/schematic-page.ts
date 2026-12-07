// The V2 board's schematic, laid out by hand block by block so it reads left to right: power in, 5 V, the XIAO, the
// level shifter, then the outputs (tscircuit's own out/schematic.svg is auto-placed and hard to follow). It's checked
// pin by pin against out/circuit.json, and written as two pages:
//   out/schematic.html          the schematic: pick a block, a part or a wire to see what it is and what it joins
//   out/schematic_signals.html  the same sheet with one signal lit at a time, hop by hop, moving the way it flows
// Run: npm run schematic (after npm run build and npm run page)
import { readFileSync } from "node:fs"
import { SIGNALS } from "./signals.ts"
import { chip, finish, gnd, mosfet, rail, svg, text, two, wire, type Net } from "./schematic-lib.ts"

// ---------------------------------------------------------------- the layout
// Power in: J1 -> F1 -> bridge D1-D4 (either polarity), D5 across the input; 12 V rail with C1.
chip("J1", 40, 100, 80, 240, ["J1", "12 V in"], [{ n: "A", side: "r", at: 120, num: "2" }, { n: "B", side: "r", at: 220, num: "1" }], { titleAt: [60, 92] })
wire([100, 120], [160, 120])
two("F1", "ptc", [160, 120], [240, 120], "MF-R075", ["IN", "OUT"])
wire([240, 120], [280, 120], [280, 170], [320, 170])
two("D5", "tvs", [280, 190], [280, 250], "P6KE20CA", undefined, true)
wire([280, 170], [280, 190])
two("D1", "schottky", [320, 140], [320, 80], "1N5819")
two("D3", "schottky", [320, 260], [320, 200], "1N5819")
wire([320, 140], [320, 200])
two("D2", "schottky", [420, 140], [420, 80], "1N5819")
two("D4", "schottky", [420, 260], [420, 200], "1N5819")
wire([420, 140], [420, 200])
gnd([320, 260]); gnd([420, 260])
wire([100, 220], [150, 220], [150, 340], [500, 340], [500, 170], [420, 170])
wire([280, 250], [280, 340])
wire([320, 80], [620, 80])
two("C1", "elec", [520, 100], [520, 160], "470 µF 25 V")
wire([520, 80], [520, 100]); gnd([520, 160])
wire([580, 80], [580, 66]); rail("+12V", [580, 66], "u")
// 5 V: U1, C2; D6 feeds the XIAO.
chip("U1", 640, 60, 760, 140, ["U1", "TSR 2-2450N"], [{ n: "VIN", side: "l", at: 80, num: "1" }, { n: "VOUT", side: "r", at: 80, num: "3" }, { n: "GND", side: "b", at: 700, num: "2" }], { titleAt: [700, 112] })
gnd([700, 160])
wire([780, 80], [880, 80])
two("C2", "cap", [840, 100], [840, 160], "100 nF")
wire([840, 80], [840, 100]); gnd([840, 160])
wire([800, 80], [800, 66]); rail("+5V", [800, 66], "u")
two("D6", "schottky", [880, 80], [940, 80], "1N5819")
rail("XIAO 5V", [940, 80], "r")
// The lights' supply: JP1 picks 12 V (1-2) or 5 V (2-3); C3; out on J2's LED+.
chip("JP1", 980, 160, 1010, 240, ["JP1"], [{ n: "V12", side: "l", at: 170, label: "", num: "1" }, { n: "V5", side: "l", at: 230, label: "", num: "3" }, { n: "LED_V", side: "r", at: 200, label: "", num: "2" }], { titleAt: [995, 152] })
svg.push(`<g class="shunt"><rect x="986" y="166" width="18" height="40" rx="4"/></g>`)
svg.push(text(995, 258, "shunt 1–2: 12 V", "val", "middle"), text(995, 272, "2–3: 5 V (rings)", "val", "middle"))
rail("+12V", [960, 170], "l"); rail("+5V", [960, 230], "l")
wire([1030, 200], [1130, 200], [1130, 220])
two("C3", "elec", [1130, 220], [1130, 280], "330 µF")
gnd([1130, 280])
wire([1050, 200], [1050, 340], [1080, 340])
chip("J2", 1100, 320, 1180, 580, ["J2", "to the lights"], [
  { n: "LED_V", side: "l", at: 340, label: "LED+" }, { n: "DATA", side: "l", at: 420, label: "DATA" },
  { n: "SW", side: "l", at: 480, label: "SW−" }, { n: "GND", side: "l", at: 560, label: "GND" }], { titleAt: [1140, 616] })
svg.push(text(1140, 640, "3-pole: LED+ DATA GND", "val", "middle"), text(1140, 654, "MR16 2-pole: LED+ SW−", "val", "middle"))
gnd([1080, 560])
// The XIAO, with the breakout J4 on its left.
chip("U3", 400, 400, 520, 700, ["U3", "XIAO ESP32-C6"], [
  { n: "V5", side: "l", at: 420, label: "5V" }, { n: "V3V3", side: "l", at: 460, label: "3V3" }, { n: "GND", side: "l", at: 500, label: "GND" },
  ...["D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10"].map((n, i) => ({ n, side: "l" as const, at: 540 + i * 20 })),
  { n: "D0", side: "r", at: 420 }, { n: "D2", side: "r", at: 480 }, { n: "D1", side: "r", at: 680 }])
rail("XIAO 5V", [380, 420], "l"); rail("+3V3", [380, 460], "l"); gnd([380, 500])
const many = (p: string, n: number) => Array.from({ length: n }, (_, i) => `${p}_${i + 1}`)
chip("J4", 120, 520, 220, 800, ["J4", "breakout holes"], [
  { n: "D3", side: "r", at: 540 }, { n: ["D4", ...many("SDA", 3)], side: "r", at: 560, label: "D4 SDA×3" },
  { n: ["D5", ...many("SCL", 3)], side: "r", at: 580, label: "D5 SCL×3" },
  ...["D6", "D7", "D8", "D9", "D10"].map((n, i) => ({ n, side: "r" as const, at: 600 + i * 20 })),
  { n: many("V33", 8), side: "r", at: 720, label: "3V3 ×8" }, { n: many("V5", 3), side: "r", at: 740, label: "5V ×3" },
  { n: many("V12", 3), side: "r", at: 760, label: "12V ×3" }, { n: many("GND", 8), side: "r", at: 780, label: "GND ×8" }])
for (let i = 0; i < 8; i++) wire([240, 540 + i * 20], [380, 540 + i * 20])
rail("+3V3", [240, 720], "r"); rail("+5V", [240, 740], "r"); rail("+12V", [240, 760], "r"); gnd([240, 780])
// The level shifter: gate 1 for the LED data, gate 2 for the MR16 switch; gates 3 and 4 tied off.
chip("U2", 680, 400, 800, 580, ["U2", "74HCT125"], [
  { n: "A1", side: "l", at: 420, num: "2" }, { n: "OE1", side: "l", at: 440, label: "OE1", num: "1" },
  { n: "A2", side: "l", at: 480, num: "5" }, { n: "OE2", side: "l", at: 500, label: "OE2", num: "4" },
  { n: "A3", side: "l", at: 530, num: "9" }, { n: "A4", side: "l", at: 550, num: "12" },
  { n: "Y1", side: "r", at: 420, num: "3" }, { n: "Y2", side: "r", at: 480, num: "6" },
  { n: "OE3", side: "r", at: 530, num: "10" }, { n: "OE4", side: "r", at: 550, num: "13" },
  { n: "VCC", side: "t", at: 740, num: "14" }, { n: "GND", side: "b", at: 740, num: "7" }], { titleAt: [740, 468] })
rail("+5V", [740, 380], "u"); gnd([740, 600])
gnd([660, 440]); gnd([660, 500])
wire([660, 530], [640, 530], [640, 550]); wire([660, 550], [640, 550]); gnd([640, 550])
wire([820, 530], [840, 530], [840, 550]); wire([820, 550], [840, 550]); rail("+5V", [840, 550], "d")
// LED data: XIAO D0 -> U2 gate 1 -> R1 -> J2 DATA, D7 clamping it to 5 V.
wire([540, 420], [660, 420])
wire([820, 420], [880, 420])
two("D7", "schottky", [860, 400], [860, 340], "BAT43")
wire([860, 420], [860, 400]); rail("+5V", [860, 340], "u")
two("R1", "res", [880, 420], [940, 420], "680 Ω")
wire([940, 420], [1080, 420])
// MR16 switch: XIAO D2 (R4 holds it low) -> U2 gate 2 -> R3 -> Q1's gate (R5 holds it low) -> J2 SW-.
wire([540, 480], [660, 480])
two("R4", "res", [590, 500], [590, 560], "10 kΩ", undefined, true)
wire([590, 480], [590, 500]); gnd([590, 560])
wire([820, 480], [860, 480], [860, 520], [900, 520])
two("R5", "res", [880, 540], [880, 600], "100 kΩ")
wire([880, 520], [880, 540]); gnd([880, 600])
two("R3", "res", [900, 520], [960, 520], "100 Ω")
mosfet("Q1", [990, 520], "IRLZ44N")
wire([960, 520], [990, 520])
wire([1030, 480], [1080, 480])
gnd([1030, 560])
// Temperature: 3V3 -> R2 -> the NTC on J3, C4 filtering, read on D1.
two("R2", "res", [660, 620], [660, 680], "10 kΩ")
rail("+3V3", [660, 620], "u")
wire([540, 680], [780, 680])
two("C4", "cap", [720, 680], [720, 740], "100 nF")
gnd([720, 740])
chip("J3", 800, 660, 860, 740, ["J3", "NTC"], [{ n: "NTC", side: "l", at: 680, num: "1" }, { n: "GND", side: "l", at: 720, num: "2" }], { titleAt: [830, 652] })
gnd([780, 720])

// ---------------------------------------------------------------- the netlist, from the board
const cj: any[] = JSON.parse(readFileSync("out/circuit.json", "utf8"))
const of = (t: string) => cj.filter((e) => e.type === t)
const comp = new Map(of("source_component").map((e) => [e.source_component_id, e]))
const sport = new Map(of("source_port").map((e) => [e.source_port_id, e]))
const pname = (id: string) => { const p: any = sport.get(id); return `${comp.get(p.source_component_id).name}.${p.name}` }
const netName = new Map(of("source_net").map((e) => [e.source_net_id, e.name]))
const boardNets = new Map<string, { key: string; name: string; ports: Set<string> }>()
for (const t of of("source_trace")) {
  const k = t.subcircuit_connectivity_map_key
  const n = boardNets.get(k) ?? { key: k, name: "", ports: new Set<string>() }
  for (const id of t.connected_source_port_ids) n.ports.add(pname(id))
  for (const id of t.connected_source_net_ids) n.name ||= netName.get(id)
  boardNets.set(k, n)
}
const allPorts = of("source_port").map((p) => pname(p.source_port_id))
const NAMES: Record<string, string> = { VIN_A: "Input A", VIN_B: "Input B", VIN_AF: "Input A, fused", V12: "+12 V", V5: "+5 V",
  XIAO_5V: "XIAO 5 V", LED_V: "Lights' supply (LED+)", DATA_DRV: "LED data, 5 V", SW_IN: "MR16 on (3.3 V)", GATE_DRV: "Q1 gate drive",
  LAMP_SW: "Lamp return (SW−)", V3V3: "+3.3 V", NTC: "NTC", SDA: "I²C SDA", SCL: "I²C SCL", GND: "Ground" }
// nets the board leaves unnamed, by a port they hold
const UNNAMED: Record<string, string> = { "U3.D0": "LED data, 3.3 V", "R1.pin2": "LED data out", "Q1.G": "Q1 gate" }
const nets: Net[] = [...boardNets.values()].map((n) => {
  const spare = [...n.ports].find((p) => /^U3\.D\d+$/.test(p) && [...n.ports].some((q) => q.startsWith("J4.")))
  const name = NAMES[n.name] ?? [...n.ports].map((p) => UNNAMED[p]).find(Boolean) ?? (spare ? `Spare ${spare.slice(3)}` : n.name)
  if (!name) throw new Error(`no name for the net ${[...n.ports].join(" ")}`)
  return { key: n.key, name, ports: n.ports }
})

// ---------------------------------------------------------------- parts' notes, from the build guide's data
const viewer = readFileSync("out/board_viewer.html", "utf8")
const dm = viewer.match(/<script>const DATA=(.*?);<\/script>/s)
if (!dm) throw new Error("out/board_viewer.html has no DATA: run npm run page first")
const REF: Record<string, string> = { U3S: "U3", J1P: "J1", JPS: "JP1", J2M: "J2", U1E: "U1" }
const info: Record<string, { label: string; spec: string; note: string }> = {}
for (const p of JSON.parse(dm[1]).parts) {
  const r = REF[p.key] ?? p.key
  if (!info[r] || p.key === r) info[r] = { label: p.label, spec: p.spec, note: p.note }
}
info.J4 ??= { label: "Breakout holes", spec: "2.54 mm holes, not fitted", note: "The XIAO's spare pins, its I²C bus and the 3.3, 5 and 12 V rails, for parts added later." }

// ---------------------------------------------------------------- the drawing, with each wire tagged by its net

finish({
  nets, allPorts, source: "out/circuit.json", signals: SIGNALS, info, W: 1220, H: 830, template: "scripts/schematic-page.html",
  outputs: [["schematic", "out/schematic.html"], ["signals", "out/schematic_signals.html"]],
  blocks: [
    { name: "Power in", refs: ["J1", "F1", "D1", "D2", "D3", "D4", "D5", "C1"], say: "The 12 V cable lands on J1. F1, a resettable fuse, trips on a short. The bridge D1–D4 makes the cable work either way round, and D5 clamps surges across the input. C1 smooths the 12 V rail." },
    { name: "5 V", refs: ["U1", "C2", "D6"], say: "U1, a switching regulator, makes 5 V from the 12 V rail for U2, the 5 V lights and the breakout. D6 feeds the XIAO, so a USB cable in the XIAO can't push power back." },
    { name: "Lights' supply", refs: ["JP1", "C3", "J2"], say: "JP1's shunt picks what the lights get on LED+: 12 V on pins 1–2 (bullets or an MR16) or 5 V on 2–3 (rings). C3 steadies it at the terminal." },
    { name: "XIAO ESP32-C6", refs: ["U3"], say: "The brain, in a socket. D0 sends LED data, D2 turns the MR16 on, D1 reads the NTC; the rest go to the breakout." },
    { name: "Level shifter", refs: ["U2"], say: "A 74HCT125 lifts the XIAO's 3.3 V signals to 5 V. Gate 1 carries the LED data and gate 2 drives Q1. Gates 3 and 4 are off (their OE tied to 5 V, inputs to ground)." },
    { name: "LED data", refs: ["R1", "D7"], say: "R1 (680 Ω) limits the current if 12 V ever touches DATA, and D7 clamps the driver side to the 5 V rail." },
    { name: "MR16 switch", refs: ["R4", "R3", "R5", "Q1"], say: "R4 keeps D2 low while the XIAO boots. R3 slows Q1's gate edges, and R5 holds the gate low if U2 is out. Q1 switches the lamp's return to ground." },
    { name: "Temperature", refs: ["R2", "C4", "J3"], say: "R2 and the cup's NTC make a divider off 3.3 V; C4 filters it and the XIAO reads it on D1." },
    { name: "Breakout", refs: ["J4"], say: "Holes for parts added later: the spare pins D3 and D6–D10, the I²C bus (D4 SDA, D5 SCL) and the 3.3, 5 and 12 V rails and ground. Not fitted by default." },
  ],
  meta: {
    title: "Spotlight V2 control board: schematic", sub: "Rev A · drawn by hand and checked pin by pin against the board's own netlist",
    sigTitle: "Spotlight V2 control board: signals on the schematic", sigSub: "Rev A · each signal traced through the circuit, hop by hop, and the parts it passes through",
    intro: "Power comes in on the left and is fused, rectified and regulated. The XIAO sits in the middle, the level shifter takes its signals up to 5 V, and the outputs leave on J2 at the right.",
    note: "Unused: U2's outputs Y3 and Y4.",
    links: [{ label: "3D board and build guide", url: "board_viewer.html" }, { label: "board signal paths", url: "signal_flow.html" }],
    sigLinks: [{ label: "the plain schematic", url: "schematic.html" }, { label: "the same signals on the copper", url: "signal_flow.html" }],
  },
})
