// Turns bom.csv into parts lists to upload to DigiKey and Mouser, for however many boards of each light you're building.
// The files are named for the boards, e.g. for bullets=2 rings=1:
//   out/bom-2-bullets-1-rings-digikey.csv  for DigiKey's BOM Manager (or the cart's "upload a list")
//   out/bom-2-bullets-1-rings-mouser.csv   for Mouser's BOM Tool
// Run: npm run bom -- bullets=2 rings=1 mr16=0 ntc=1 tvs=1 socket=0 jumper=0
//   bullets, rings, mr16: how many boards of each light (default 2, 1, 0)
//   ntc:    the NTC and its parts, J3, R2 and C4 (default on)
//   tvs:    D5, the input's TVS diode (default on)
//   socket: a DIP-14 socket for U2 (default off)
//   jumper: a 3-pin header and shunt for JP1, in place of a wire link (default off)
// Both sites match each row on the manufacturer's part number, so a row needs no distributor part number. Where
// bom.csv has one, it's checked: DigiKey's from an earlier cart or its listing, Mouser's from its listing.
// A row whose "only" column says digikey or mouser goes in that site's list alone, for a part the other doesn't sell.
const SITES = ["digikey", "mouser"] as const
import fs from "node:fs"
import path from "node:path"

const HERE = path.join(import.meta.dirname, "..")
const OUT = path.join(HERE, "out")
const STYLES = ["bullets", "rings", "mr16"] as const

// ------------------------------------------------------------------- arguments
const args: Record<string, number> = { bullets: 2, rings: 1, mr16: 0, ntc: 1, tvs: 1, socket: 0, jumper: 0 }
for (const a of process.argv.slice(2)) {
  const m = a.match(/^(\w+)=(\d+)$/)
  if (!m || !(m[1] in args)) throw new Error(`don't know "${a}": use ${Object.keys(args).map((k) => `${k}=N`).join(" ")}`)
  args[m[1]] = +m[2]
}
const boards = STYLES.reduce((n, s) => n + args[s], 0)
if (!boards) throw new Error("no boards: give bullets=N, rings=N or mr16=N")

// ------------------------------------------------------------------- bom.csv
function parseCsv(text: string): string[][] {
  const rows: string[][] = []
  let row: string[] = [], field = "", quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { field += '"'; i++ }
      else if (c === '"') quoted = false
      else field += c
    } else if (c === '"') quoted = true
    else if (c === ",") { row.push(field); field = "" }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && text[i + 1] === "\n") i++
      row.push(field); field = ""
      if (row.some((f) => f !== "")) rows.push(row)
      row = []
    } else field += c
  }
  row.push(field)
  if (row.some((f) => f !== "")) rows.push(row)
  return rows
}

const [head, ...body] = parseCsv(fs.readFileSync(path.join(HERE, "bom.csv"), "utf8"))
const items = body.map((r) => Object.fromEntries(head.map((h, i) => [h, (r[i] ?? "").trim()])))

// Every part on the board is in bom.csv, and every ref in bom.csv is on the board (J4 is holes only; the NTC is off it).
const circuit = path.join(OUT, "circuit.json")
if (fs.existsSync(circuit)) {
  const onBoard = new Set<string>(JSON.parse(fs.readFileSync(circuit, "utf8"))
    .filter((e: any) => e.type === "source_component").map((e: any) => e.name))
  const inBom = new Set(items.flatMap((it) => it.refs.split(/\s+/)))
  const missing = [...onBoard].filter((r) => r !== "J4" && !inBom.has(r))
  const extra = [...inBom].filter((r) => r !== "NTC" && !onBoard.has(r))
  if (missing.length || extra.length)
    throw new Error(`bom.csv and the board disagree: not in bom.csv ${missing.join(" ") || "-"}; not on the board ${extra.join(" ") || "-"}`)
}

// ------------------------------------------------------------------- quantities
type Line = { qty: number; mpn: string; manufacturer: string; description: string; refs: string[]; digikey: string; mouser: string }
function linesFor(site: (typeof SITES)[number]): Line[] {
  const lines = new Map<string, Line>()
  for (const it of items) {
    const styles = it.styles === "all" ? [...STYLES] : it.styles.split(/\s+/)
    for (const s of styles) if (!STYLES.includes(s as any)) throw new Error(`${it.key}: no style "${s}"`)
    if (it.option && !(it.option in args)) throw new Error(`${it.key}: no option "${it.option}"`)
    if (it.only && !SITES.includes(it.only as any)) throw new Error(`${it.key}: no site "${it.only}"`)
    if (it.only && it.only !== site) continue
    if (it.option && !args[it.option]) continue
    const n = +it.per_board * styles.reduce((t, s) => t + args[s], 0)
    if (!n) continue
    // rows with the same part (C2 and C4) become one line
    const l = lines.get(it.mpn) ?? { qty: 0, mpn: it.mpn, manufacturer: it.manufacturer, description: it.description, refs: [],
      digikey: it.digikey_pn, mouser: it.mouser_pn }
    if (!lines.has(it.mpn)) l.qty += +it.extra || 0
    l.qty += n
    for (const r of it.refs.split(/\s+/)) if (!l.refs.includes(r)) l.refs.push(r)
    lines.set(it.mpn, l)
  }
  return [...lines.values()]
}
const lines = { digikey: linesFor("digikey"), mouser: linesFor("mouser") }

// ------------------------------------------------------------------- files
// Plain ASCII, so neither site's upload trips over a character it doesn't expect.
const ascii = (s: string) => s.replace(/Ω/g, "ohm").replace(/[µμ]/g, "u").replace(/×/g, "x").replace(/[–—]/g, "-")
  .replace(/°/g, " deg").replace(/[^\x20-\x7e]/g, "")
const cell = (v: string | number) => { const s = ascii(String(v)); return /[",]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s }
const csv = (rows: (string | number)[][]) => rows.map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n"
const ref = (l: Line) => `SPOT-V2 ${l.refs.join(" ")}`.slice(0, 48)   // DigiKey's customer reference takes 48 characters

const name = `bom-${STYLES.filter((s) => args[s]).map((s) => `${args[s]}-${s}`).join("-")}`
const files = { digikey: `${name}-digikey.csv`, mouser: `${name}-mouser.csv` }
fs.mkdirSync(OUT, { recursive: true })
fs.writeFileSync(path.join(OUT, files.digikey), csv([
  ["Quantity", "Manufacturer Part Number", "Manufacturer", "Digi-Key Part Number", "Description", "Customer Reference"],
  ...lines.digikey.map((l) => [l.qty, l.mpn, l.manufacturer, l.digikey, l.description, ref(l)]),
]))
fs.writeFileSync(path.join(OUT, files.mouser), csv([
  ["Mfr Part Number", "Manufacturer", "Mouser Part Number", "Quantity", "Description", "Customer Part Number"],
  ...lines.mouser.map((l) => [l.mpn, l.manufacturer, l.mouser, l.qty, l.description, ref(l)]),
]))

const on = Object.entries(args).filter(([k, v]) => !STYLES.includes(k as any) && v).map(([k]) => k)
console.log(`${boards} board${boards === 1 ? "" : "s"}: ${STYLES.map((s) => `${args[s]} ${s}`).join(", ")}; with ${on.join(", ") || "no options"}`)
for (const l of lines.digikey) console.log(`  ${String(l.qty).padStart(3)} × ${l.mpn.padEnd(22)} ${l.refs.join(" ").padEnd(16)} ${ascii(l.description)}`)
// the parts that differ between the two lists
const mpns = (site: keyof typeof lines) => new Set(lines[site].map((l) => l.mpn))
for (const l of lines.mouser.filter((l) => !mpns("digikey").has(l.mpn)))
  console.log(`  Mouser: ${l.qty} × ${l.mpn} (${l.manufacturer}) for ${l.refs.join(" ")}, in place of ` +
    lines.digikey.filter((d) => !mpns("mouser").has(d.mpn) && d.refs.join() === l.refs.join()).map((d) => d.mpn).join(", "))
for (const site of SITES)
  console.log(`${site}: ${lines[site].length} lines, ${lines[site].reduce((t, l) => t + l.qty, 0)} parts -> out/${files[site]}`)
