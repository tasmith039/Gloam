// The board's signals, hop by hop, for the signal-path pages (board and schematic). A hop lights the nets that hold
// its `at` ports, flowing away from its `from` ports. Ports are "<part>.<pin>" as out/circuit.json names them.
export type Hop = { at: string[]; from: string[]; say: string }
export type Signal = { id: string; name: string; color: string; what: string; hops: Hop[] }
export const SIGNALS: Signal[] = [
  { id: "in", name: "12 V in", color: "#e5484d", what: "The supply cable, through the fuse and the bridge to the 12 V rail.", hops: [
    { at: ["J1.A"], from: ["J1.A"], say: "The cable lands in J1's plug on the back face. One wire goes through F1, the resettable fuse." },
    { at: ["J1.B"], from: ["J1.B"], say: "The other wire goes straight to the bridge, and D5 clamps spikes across the two." },
    { at: ["F1.OUT"], from: ["F1.OUT"], say: "After F1, the bridge D1–D4 steers whichever wire is positive onto the 12 V rail, so the cable can go either way round." },
    { at: ["U1.VIN"], from: ["D1.pin2", "D2.pin2"], say: "The 12 V rail: C1 smooths it, and it feeds U1, JP1's 12 V pin and the breakout's 12V holes." },
  ] },
  { id: "v5", name: "5 V", color: "#f2a20c", what: "U1's 5 V rail, and the XIAO's feed through D6.", hops: [
    { at: ["U1.VOUT"], from: ["U1.VOUT"], say: "U1 turns 12 V into 5 V. The rail powers U2 (C2 decouples it), D7's clamp, JP1's 5 V pin and the breakout's 5V holes." },
    { at: ["U3.V5"], from: ["D6.pin2"], say: "D6 feeds the XIAO's 5 V pin, so a USB cable plugged into the XIAO can't push power back into the rail." },
  ] },
  { id: "led", name: "Lights' supply", color: "#d6409f", what: "What JP1 picks for the lights, out on J2's LED+.", hops: [
    { at: ["J2.LED_V"], from: ["JP1.LED_V"], say: "JP1's middle pin: the shunt joins it to 12 V (pins 1–2, bullets or an MR16) or 5 V (2–3, rings). C3 steadies it, and it leaves on J2's LED+." },
  ] },
  { id: "data", name: "LED data", color: "#3e8ef7", what: "The XIAO's D0, lifted to 5 V and sent to the lights.", hops: [
    { at: ["U3.D0"], from: ["U3.D0"], say: "The XIAO sends the LED data on D0, at 3.3 V." },
    { at: ["U2.Y1"], from: ["U2.Y1"], say: "U2's gate 1 sends it on at 5 V, which the lights read reliably. D7 clamps this line to the 5 V rail." },
    { at: ["J2.DATA"], from: ["R1.pin2"], say: "Through R1 (680 Ω), which limits the current if a 12 V wire ever touches DATA, and out on J2's DATA." },
  ] },
  { id: "mr16", name: "MR16 switch", color: "#a6e33a", what: "The XIAO's D2 turning a 12 V lamp on and off through Q1.", hops: [
    { at: ["U3.D2"], from: ["U3.D2"], say: "The XIAO's D2 turns the lamp on. R4 holds it low while the XIAO boots, so the lamp stays off." },
    { at: ["U2.Y2"], from: ["U2.Y2"], say: "U2's gate 2 drives a full 5 V. R5 holds Q1's gate low if U2 has no power or is out of its socket." },
    { at: ["Q1.G"], from: ["R3.pin2"], say: "Through R3 (100 Ω) to Q1's gate." },
    { at: ["J2.SW"], from: ["J2.SW"], say: "The lamp sits across J2's LED+ and SW-. Its current comes back in on SW- and Q1 lets it through to ground." },
  ] },
  { id: "ntc", name: "Temperature (NTC)", color: "#12a594", what: "The cup's thermistor, read by the XIAO on D1.", hops: [
    { at: ["R2.pin1"], from: ["U3.V3V3"], say: "The XIAO's own 3.3 V feeds R2 (10 kΩ), and the breakout's 3V3 holes." },
    { at: ["J3.NTC"], from: ["J3.NTC", "R2.pin2"], say: "R2 and the NTC on the cup make a divider. C4 filters it, and the XIAO reads the voltage on D1." },
  ] },
  { id: "j4", name: "Breakout (J4)", color: "#8e4ec6", what: "The XIAO's spare pins and its I²C bus, out to J4's holes.", hops: [
    { at: ["U3.D4", "U3.D5"], from: ["U3.D4", "U3.D5"], say: "The I²C bus: SDA on D4 and SCL on D5, each to three holes in J4's I²C row and its own hole in the D row." },
    { at: ["U3.D3", "U3.D6", "U3.D7", "U3.D8", "U3.D9", "U3.D10"], from: ["U3.D3", "U3.D6", "U3.D7", "U3.D8", "U3.D9", "U3.D10"],
      say: "The spare pins D3 and D6–D10, each to its own hole in J4's bottom row. All 3.3 V only." },
  ] },
  { id: "gnd", name: "Ground", color: "#8b8d98", what: "The return for everything: the back face's copper pour, and these traces.", hops: [
    { at: ["U2.GND"], from: ["D3.pin1", "D4.pin1"], say: "Ground starts at the bridge (D3 and D4) and is the copper pour over most of the back face. These traces join the parts that the pour doesn't reach directly." },
  ] },
]
