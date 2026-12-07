// The pixel insert's circuit (V1), drawn with the V2 board's schematic tools and checked pin by pin against
// out/pixel_netlist.json (made by pixel_netlist.py from the board layout). It writes
//   out/pixel_schematic_signals.html   the circuit with one signal lit at a time, hop by hop, moving the way it flows
// The plain V1 schematic is pixel_schematic.html.
// Run: ../../.venv/bin/python pixel_netlist.py && node pixel_schematic_v1.ts
import { readFileSync } from "node:fs"
import { join } from "node:path"
import { chip, finish, gnd, rail, two, wire, type Net } from "../board-v2/scripts/schematic-lib.ts"

const HERE = import.meta.dirname
// Power in: the cable on J1, F1, the bridge D1-D4, C1 on the 12 V rail.
chip("J1", 40, 100, 80, 280, ["J1", "the cable"], [{ n: "POS", side: "r", at: 120, label: "+" }, { n: "NEG", side: "r", at: 260, label: "−" }], { titleAt: [60, 92] })
wire([100, 120], [160, 120])
two("F1", "ptc", [160, 120], [240, 120], "polyfuse", ["IN", "OUT"])
wire([240, 120], [280, 120], [280, 170], [320, 170])
two("D1", "schottky", [320, 140], [320, 80], "1N5819", ["A", "K"])
two("D3", "schottky", [320, 260], [320, 200], "1N5819", ["A", "K"])
wire([320, 140], [320, 200])
two("D2", "schottky", [420, 140], [420, 80], "1N5819", ["A", "K"])
two("D4", "schottky", [420, 260], [420, 200], "1N5819", ["A", "K"])
wire([420, 140], [420, 200])
gnd([320, 260]); gnd([420, 260])
wire([100, 260], [150, 260], [150, 320], [500, 320], [500, 170], [420, 170])
wire([320, 80], [620, 80])
two("C1", "elec", [540, 100], [540, 160], "470 µF 25 V", ["POS", "NEG"])
wire([540, 80], [540, 100]); gnd([540, 160])
wire([580, 80], [580, 66]); rail("+12V", [580, 66], "u")
// 5 V: U1, C2.
chip("U1", 640, 60, 760, 140, ["U1", "R-78E5.0-1.0"], [{ n: "VIN", side: "l", at: 80, num: "1" }, { n: "VOUT", side: "r", at: 80, num: "3" }, { n: "GND", side: "b", at: 700, num: "2" }], { titleAt: [700, 112] })
gnd([700, 160])
wire([780, 80], [900, 80])
two("C2", "cap", [840, 100], [840, 160], "0.1 µF", ["1", "2"])
wire([840, 80], [840, 100]); gnd([840, 160])
rail("+5V", [900, 80], "r")
// The XIAO, the level shifter, R1 and the string.
chip("U2", 120, 380, 240, 480, ["U2", "XIAO ESP32-C6"], [{ n: "5V", side: "l", at: 400 }, { n: "GND", side: "l", at: 440 }, { n: "D0", side: "r", at: 400 }])
rail("+5V", [100, 400], "l"); gnd([100, 440])
chip("U3", 380, 380, 500, 500, ["U3", "74HCT125"], [
  { n: "1A", side: "l", at: 400, num: "2" }, { n: "1OE", side: "l", at: 430, label: "1OE", num: "1" },
  { n: ["2A", "2OE", "2Y"], side: "l", at: 470, label: "gate 2", num: "4–6" },
  { n: "1Y", side: "r", at: 400, num: "3" }, { n: ["3A", "3OE", "3Y", "4A", "4OE", "4Y"], side: "r", at: 470, label: "gates 3, 4", num: "8–13" },
  { n: "VCC", side: "t", at: 440, num: "14" }, { n: "GND", side: "b", at: 440, num: "7" }], { titleAt: [440, 450] })
wire([260, 400], [360, 400])
gnd([360, 430]); gnd([360, 470]); rail("+5V", [520, 470], "r"); rail("+5V", [440, 360], "u"); gnd([440, 520])
wire([520, 400], [560, 400])
two("R1", "res", [560, 400], [620, 400], "330 Ω", ["1", "2"])
wire([620, 400], [660, 400])
for (let i = 0; i < 5; i++) {
  const x0 = 680 + i * 110, x1 = x0 + 70, p = `P${i + 1}`
  chip(p, x0, 380, x1, 440, [p, "WS2811"], [
    { n: "DIN", side: "l", at: 400, label: "DI" }, ...(i < 4 ? [{ n: "DOUT", side: "r" as const, at: 400, label: "DO" }] : []),
    { n: "V12", side: "t", at: x0 + 35, label: "12V" }, { n: "GND", side: "b", at: x0 + 35, label: "GND" }], { titleAt: [x0 + 35, 522] })
  rail("+12V", [x0 + 35, 360], "u"); gnd([x0 + 35, 460])
}

// ---------------------------------------------------------------- the netlist, from the board layout
const doc = JSON.parse(readFileSync(join(HERE, "out/pixel_netlist.json"), "utf8"))
const nets: Net[] = doc.nets.map((n: any) => ({ key: n.key, name: n.name, ports: new Set(n.ports) }))
const info: Record<string, { label: string; spec: string; note: string }> = {
  J1: { label: "The light's cable", spec: "12 V DC landscape run, through the gland", note: "Its + and − wires come up through the card into I2 and H9. Either way round works." },
  F1: { label: "Polyfuse", spec: "Resettable fuse, 0.5 A hold", note: "Trips on a short and resets when it cools. Stands in G1–G2." },
  D1: { label: "Bridge diode", spec: "1N5819 Schottky", note: "One of four that make the cable's wires work either way round." },
  D2: { label: "Bridge diode", spec: "1N5819 Schottky", note: "One of four that make the cable's wires work either way round." },
  D3: { label: "Bridge diode", spec: "1N5819 Schottky", note: "One of four that make the cable's wires work either way round." },
  D4: { label: "Bridge diode", spec: "1N5819 Schottky", note: "One of four that make the cable's wires work either way round." },
  C1: { label: "Bulk capacitor", spec: "470 µF 25 V, EEU-FR1E471L (8 × 20 mm)", note: "Smooths the 12 V rail. Lies flat on the board, its − lead sleeved." },
  U1: { label: "5 V regulator", spec: "RECOM R-78E5.0-1.0", note: "A switching regulator, 12 V to 5 V. Stands in E3–E5." },
  C2: { label: "Decoupling capacitor", spec: "0.1 µF ceramic", note: "Across U3's supply, in D7–D8." },
  U2: { label: "XIAO ESP32-C6", spec: "Seeed Studio", note: "Runs ESPHome; talks to Home Assistant over Thread. Wired to the board through the card: 5V, GND and D0." },
  U3: { label: "Level shifter", spec: "SN74HCT125N", note: "Gate 1 lifts D0 to 5 V. Gate 2 is grounded; gates 3 and 4 are tied to 5 V." },
  R1: { label: "Data resistor", spec: "330 Ω, 1/4 W", note: "In the data line to the first pixel, lying in J10–J15." },
  ...Object.fromEntries([1, 2, 3, 4, 5].map((i) => [`P${i}`, { label: `Pixel ${i}`, spec: "12 mm WS2811 bullet, 12 V", note: i === 1 ? "The first in the chain: its 12 V, ground and data come up through the card." : "Chained from the pixel before; its 12 V and ground come along the string." }])),
}
finish({
  nets, allPorts: nets.flatMap((n) => [...n.ports]), source: "out/pixel_netlist.json",
  signals: JSON.parse(readFileSync(join(HERE, "signals_v1.json"), "utf8")), info, W: 1260, H: 560,
  template: join(HERE, "../board-v2/scripts/schematic-page.html"),
  outputs: [["signals", join(HERE, "out/pixel_schematic_signals.html")]],
  blocks: [
    { name: "Power in", refs: ["J1", "F1", "D1", "D2", "D3", "D4", "C1"], say: "The 12 V run comes in on the light's cable. F1 trips on a short, the bridge D1–D4 makes either wire the + one, and C1 smooths the rail." },
    { name: "5 V", refs: ["U1", "C2"], say: "U1 makes 5 V for U3 and the XIAO." },
    { name: "XIAO ESP32-C6", refs: ["U2"], say: "The brain. D0 sends the pixel data." },
    { name: "Level shifter", refs: ["U3"], say: "Gate 1 lifts the XIAO's 3.3 V data to 5 V." },
    { name: "Pixels", refs: ["R1", "P1", "P2", "P3", "P4", "P5"], say: "R1 feeds the first of five WS2811 bullets, chained data out to data in." },
  ],
  meta: {
    title: "Landscape Spotlight V1: pixel insert schematic", sub: "Concept 0.4 · drawn by hand and checked pin by pin against the board layout",
    sigTitle: "Landscape Spotlight V1: signals on the schematic", sigSub: "Pixel insert · each signal traced through the circuit, hop by hop, and the parts it passes through",
    intro: "Power comes in on the left and is fused, rectified and regulated; the data leaves the XIAO, is lifted to 5 V and runs down the string.",
    note: "",
    links: [{ label: "the V1 schematic", url: "../pixel_schematic.html" }],
    sigLinks: [{ label: "the V1 schematic", url: "../pixel_schematic.html" }, { label: "the same signals on the perfboard", url: "pixel_signal_paths.html" }],
  },
})
