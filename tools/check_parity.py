"""Check that the sums copied out of the Python models agree with the Python.

Some numbers are worked out twice: once in a model's Python, and again in JavaScript in its planner or viewer, so the
page can redo them as you change the inputs. The parking guide's bar logic is also in its ESPHome package, in C++.
Copies drift. This runs each copy against the Python over a spread of inputs and says where they differ.

It reads the generated pages in each project's out/ folder, so it checks what's committed: regenerate first if a
template has changed. It needs node (22 or newer) and, for the firmware, clang++ or g++.

    .venv/bin/python tools/check_parity.py          # from the repository's root

It exits 1 if anything differs, and prints a PARITY: line for each difference.

What's covered:
- parking guide: guide_frame() against the viewer's and the planner's frame(), and the Guide effect's lambda in
  firmware/packages/parking.yaml; plan() against the planner's plan() for each car and a few gaps; the package's
  default substitutions against the model's constants.
- grow shelf: ppfd_grid() against the planner's grid() at a few heights and wall reflections, bar_ys() against
  barYs(), and light_plan() against the planner's plan() at the defaults.
- closet light: battery_plan() against the planner's plan() over a spread of openings, times and brightnesses.
- solar path stake: power_plan() against the planner's plan() over a spread of sun, glow, panels and nights;
  sun_elev() against the viewer's elev(); stake_step() against stake::step() in firmware/packages/solar_stake.h,
  compiled, over a spread of states and readings; the package's default substitutions against the model's constants.

- workshop light: run_plan() against the planner's plan() over a spread of brightnesses, rooms, strips, cells and heat
  sinks; brightness_cap() against workshop::cap() in firmware/packages/workshop.h, compiled, over a spread of
  temperatures, cell voltages and settings; the package's default substitutions against the model's constants.
- hardscape light: run_plan() against the planner's plan() over a spread of zones, strips, leads and brightnesses;
  the firmware's default substitutions against the model's.
- step light: chain_plan() against the planner's chainPlan() over a spread of steps, cables, LEDs and levels;
  stair_frame() and motion() against the viewer's and the planner's stairFrame() and motion(), and against
  firmware/packages/stairs.h, compiled, over walks up, down and both ways at once with a spread of steps, timings and
  levels; the firmware's default substitutions against the model's.
- well light: well_plan() against the aim planner's plan() over a spread of trees, lamps, tilts, leads and heat;
  heat_cap() against well::cap() in firmware/packages/well.h, compiled; the firmware's default substitutions.
- paver light: path_plan() against the path planner's pathPlan() (the step light's chain and the well light's
  plate_stress()) over a spread of paths, cables, levels, lenses and loads; glow_chain.yaml's defaults.
- pond light: pond_plan() against the pond planner's pondPlan() over a spread of ponds, cables, depths, tilts and
  waters; ripple() against the viewer's ripple() and glow::ripple() in firmware/packages/glow.h, compiled; the
  firmware's default substitutions.
- motion flood: cover_plan() against the coverage planner's coverPlan() over a spread of heights, aims, lamps,
  sensors and leads; flood_step() against the viewer's and the planner's floodStep() and flood::step() in
  firmware/packages/flood.h, compiled, over walks up and away, a cat, a car, dusk and the evening's end; the firmware's
  default substitutions and pins.
- under-cabinet light: cabinet_plan() against the worktop planner's cabinetPlan() over a spread of runs, gaps, tilts,
  strips, worktops and colours; the firmware's default substitutions and pins.
- desk lamp: desk_plan() against the desk planner's deskPlan() over a spread of arms, poses, tilts, strips and bases;
  the firmware's default substitutions and pins.
- hall light: hall_plan() against the hall planner's hallPlan() over a spread of halls, cables, LEDs and levels; its
  viewer's and planner's copies of the step light's sweep (in the step light's check); the firmware's defaults.
- post caps: fence_plan() against the fence planner's fencePlan() over a spread of fences, cables, feeds, caps and
  posts; procession() against the viewer's copy and postcap.h's (compiled); the firmware's default substitutions.
- wall wash: wash_plan() against the wash planner's washPlan() over a spread of heights, tilts, arms, brightnesses,
  walls, cables and fixings; the firmware's default substitutions.
- system planner: run_plan() and yard_plan() against the page's runPlan() and yardPlan() over a spread of runs,
  cables, lights, supplies and border routers; the lights' draw against the firmware's power caps.

Not covered: the house numbers' sign designer (its layout rules are in designer_template.html) and the eave lights'
run planner (its sums are only in JavaScript).
"""

import contextlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HW = os.path.join(ROOT, "hardware")
PROBLEMS = []


def problem(msg):
    PROBLEMS.append(msg)
    print(f"PARITY: {msg}")


# ================================================================= the models
def load_model(project, module):
    """Import a model as a library, at its defaults. The models build their parts when imported, which takes a second
    or two; their output files are only written under __main__."""
    d = os.path.join(HW, project)
    if d not in sys.path:
        sys.path.insert(0, d)
    argv = sys.argv
    sys.argv = [module + ".py"]
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return __import__(module)
    finally:
        sys.argv = argv


# ================================================================= reading the pages' JavaScript
def _skip_string(src, i):
    """src[i] opens a string; return the index after it closes. Template literals may hold ${...} with more code."""
    q = src[i]
    i += 1
    while i < len(src):
        c = src[i]
        if c == "\\":
            i += 2
            continue
        if c == q:
            return i + 1
        if q == "`" and src.startswith("${", i):
            i = _skip_block(src, i + 1)
            continue
        i += 1
    raise ValueError("unclosed string")


def _skip_block(src, i):
    """src[i] is an opening bracket; return the index after its match, skipping strings and comments."""
    depth = 0
    while i < len(src):
        c = src[i]
        if c in "'\"`":
            i = _skip_string(src, i)
            continue
        if src.startswith("//", i):
            i = src.index("\n", i)
            continue
        if src.startswith("/*", i):
            i = src.index("*/", i) + 2
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced brackets")


def js_function(src, name):
    """The source of a top-level `function name(...) {...}`."""
    m = re.search(rf"^function {name}\(", src, re.M)
    if not m:
        raise ValueError(f"no function {name}()")
    i = _skip_block(src, m.end() - 1)                    # the parameters, which may hold default values
    i = src.index("{", i)
    return src[m.start():_skip_block(src, i)]


def js_const(src, name):
    """The source of a top-level `const name = ...;`."""
    m = re.search(rf"^const {name} = ", src, re.M)
    if not m:
        raise ValueError(f"no const {name}")
    i = m.end()
    while src[i] != ";":
        i = _skip_block(src, i) if src[i] in "([{" else _skip_string(src, i) if src[i] in "'\"`" else i + 1
    return src[m.start():i + 1]


def js_json(src, name):
    """The JSON a generator put in `const name = {...}`."""
    m = re.search(rf"^const {name} = ", src, re.M)
    return json.JSONDecoder().raw_decode(src, m.end())[0]


def page(project, file):
    with open(os.path.join(HW, project, "out", file)) as fh:
        return fh.read()


HARNESS = r"""
import vm from 'node:vm';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const out = JSON.parse(input).map((code) => {
  try { return { ok: vm.runInNewContext(code, { structuredClone, Math, JSON }) }; }
  catch (e) { return { error: String(e && e.stack || e) }; }
});
process.stdout.write(JSON.stringify(out));
"""


def run_js(programs):
    """Run each program in a fresh context; each ends in an expression whose value comes back (as JSON)."""
    node = shutil.which("node")
    if not node:
        problem("node isn't on the PATH: the JavaScript copies weren't checked")
        return [None] * len(programs)
    wrapped = [f"{p}\n;JSON.stringify(__result)" for p in programs]
    r = subprocess.run([node, "--input-type=module", "-e", HARNESS], input=json.dumps(wrapped),
                       capture_output=True, text=True, check=True)
    out = []
    for i, res in enumerate(json.loads(r.stdout)):
        if "error" in res:
            problem(f"a JavaScript check failed to run: {res['error'].splitlines()[0]}")
            out.append(None)
        else:
            out.append(json.loads(res["ok"]))
    return out


# ================================================================= comparing
def close(a, b, rel=1e-9, abs_=1e-9):
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, rel, abs_) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k], rel, abs_) for k in a)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=rel, abs_tol=abs_)
    return a == b


def compare(what, want, got, rel=1e-9):
    """want and got: dicts of named results. Says which differ."""
    bad = [k for k in want if not close(want[k], got.get(k), rel)]
    for k in bad:
        problem(f"{what}: {k} is {got.get(k)!r}, the Python gives {want[k]!r}")
    return not bad


def compare_frames(what, cases, want, got, limit=4):
    """Lists of (colour, lit) per case."""
    bad = [(c, w, g) for c, w, g in zip(cases, want, got) if tuple(w) != tuple(g)]
    for c, w, g in bad[:limit]:
        problem(f"{what}: at {c} it shows {tuple(g)}, the Python {tuple(w)}")
    if len(bad) > limit:
        problem(f"{what}: and {len(bad) - limit} more of {len(cases)}")
    return not bad


# ================================================================= the parking guide
def frame_cases(stop, rng, amber, ok, over, max_cm):
    """Distances: a 1 cm sweep off the round numbers (so float rounding can't land on a threshold), and each side
    of every threshold."""
    ds = [0.13 + k for k in range(0, 470)]
    for t in (stop - over, stop + ok, stop + amber, stop + rng, max_cm):
        ds += [t - 0.05, t + 0.05]
    return sorted(d for d in ds if d > 0)


def parking():
    print("parking guide")
    pg = load_model("parking-guide", "parking_guide")
    viewer = page("parking-guide", "parking_guide_viewer.html")
    planner = page("parking-guide", "parking_planner.html")
    plan_js = js_json(planner, "PLAN")
    model = js_json(viewer, "MODEL")

    def py_frame(d, stop, rng, amber, n):
        c, lit = pg.guide_frame(d, stop, rng, amber, pg.OK_CM, pg.OVER_CM, n, flash_on=True)
        return ("off", 0) if c == "off" else (c, lit)

    configs = [(stop, rng, amber, n) for stop in (pg.plan()["stop_cm"], 35.5, 120.25) for rng in (250.0, 120.0, 340.0)
               for amber in (60.0, 25.0) for n in (30, 31, 12) if amber < rng]
    viewer_src = js_function(viewer, "frame")
    planner_src = js_function(planner, "frame")
    progs, want, all_cases = [], [], []
    for stop, rng, amber, n in configs:
        ds = frame_cases(stop, rng, amber, pg.OK_CM, pg.OVER_CM, pg.SENSOR_MAX_CM)
        all_cases.append(ds)
        want.append([py_frame(d, stop, rng, amber, n) for d in ds])
        g = dict(model["guide"], stop=stop, range=rng, amber=amber)
        progs.append(f"const G = {json.dumps(g)}; const N = {n}; let sim;\n{viewer_src}\n"
                     f"const __result = {json.dumps(ds)}.map((d) => {{ sim = {{ ref: null, movedAt: -1e9 }};"
                     f" const [c, lit] = frame(d, 250); return c === 'off' ? ['off', 0] : [c, lit]; }});")
        s = {"pixels": n, "range": rng, "amber": amber}
        progs.append(f"const PLAN = {json.dumps(plan_js)}; const S = {json.dumps(s)};\n{planner_src}\n"
                     f"const p = {{ stop: {stop}, start: {stop + rng} }};\n"
                     f"const __result = {json.dumps(ds)}.map((d) => {{ const [c, lit] = frame(d, p);"
                     f" return c === 'off' ? ['off', 0] : [c === 'flash' ? 'red' : c, lit]; }});")
    got = run_js(progs)
    for i, (stop, rng, amber, n) in enumerate(configs):
        label = f"stop {stop:g}, range {rng:g}, amber {amber:g}, {n} pixels"
        if got[2 * i] is not None:
            compare_frames(f"viewer frame(), {label}", all_cases[i], want[i], got[2 * i])
        if got[2 * i + 1] is not None:
            compare_frames(f"planner frame(), {label}", all_cases[i], want[i], got[2 * i + 1])

    firmware_frames(pg, configs, all_cases, want)

    # the planner's plan() against plan(), for each car at a few gaps
    plan_src = js_function(planner, "plan")
    progs, want_p, labels = [], [], []
    for car in pg.CARS:
        for gap in (400.0, 600.0, 900.0):
            py = pg.plan(car, gap)
            want_p.append({"lo": py["lo"], "hi": py["hi"], "suggest": py["suggest"], "stop": py["stop_cm"],
                           "start": py["start_cm"], "behind": py["behind"], "chW": py["channel_watts"],
                           "maxW": py["max_watts"]})
            s = {"gap": gap, "depth": pg.GARAGE_D, "length": car["length"], "range": pg.RANGE_CM,
                 "pixels": pg.PIXELS, "bonS": car["bonnet"][0], "bonH": car["bonnet"][1], "eyeS": car["eye"][0],
                 "eyeH": car["eye"][1], "hdrS": car["header"][0], "hdrH": car["header"][1]}
            progs.append(f"const PLAN = {json.dumps(plan_js)}; const S = {json.dumps(s)};\n{plan_src}\n"
                         f"const __result = plan();")
            labels.append(f"{car['key']} at {gap:g} mm")
    for label, w, g in zip(labels, want_p, run_js(progs)):
        if g is not None:
            compare(f"planner plan(), {label}", w, g)

    # the data the pages were generated with
    compare("planner's PLAN", {"pod_depth": pg.POD_DEPTH, "range": pg.RANGE_CM, "amber": pg.AMBER_CM, "ok": pg.OK_CM,
                               "over": pg.OVER_CM, "pixels": pg.PIXELS, "sensor_max": pg.SENSOR_MAX_CM}, plan_js)
    compare("viewer's MODEL.guide", {"stop": round(pg.plan()["stop_cm"], 1),       # shown to 0.1 cm "range": pg.RANGE_CM, "amber": pg.AMBER_CM,
                                     "ok": pg.OK_CM, "over": pg.OVER_CM, "idle": pg.IDLE_S, "move": pg.MOVE_CM,
                                     "max_cm": pg.SENSOR_MAX_CM}, model["guide"])


def substitutions(path):
    """A YAML file's substitutions block, as strings."""
    out, inside = {}, False
    for line in open(path):
        if re.match(r"^substitutions:", line):
            inside = True
            continue
        if inside:
            if line.strip() and not line.startswith(" "):
                break
            m = re.match(r"^\s+([a-z0-9_]+):\s*\"?([^\"#]*?)\"?\s*(#.*)?$", line)
            if m:
                out[m.group(1)] = m.group(2).strip()
    return out


CPP = r"""
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
struct Color {
  uint8_t r = 0, g = 0, b = 0;
  Color() {}
  Color(uint8_t r, uint8_t g, uint8_t b) : r(r), g(g), b(b) {}
  static const Color BLACK;
};
const Color Color::BLACK;
struct Strip {
  std::vector<Color> px;
  struct All { Strip *s; All &operator=(const Color &c) { for (auto &p : s->px) p = c; return *this; } };
  All all() { return All{this}; }
  int size() const { return (int) px.size(); }
  Color &operator[](int i) { return px[i]; }
};
struct Num { float state; };
static uint32_t g_now = 0;
static uint32_t millis() { return g_now; }
static Num ID_distance_cm, ID_stop_at, ID_guide_range, ID_amber_len, ID_idle_time;
static uint32_t ID_flash_until = 0, ID_moved_at = 0;
static float ID_move_ref = NAN;
#define id(x) ID_##x
static void effect(Strip &it) {
/*LAMBDA*/
}
int main() {
  float d, stop, range, amber;
  int n;
  while (scanf("%f %f %f %f %d", &d, &stop, &range, &amber, &n) == 5) {
    ID_distance_cm.state = d; ID_stop_at.state = stop; ID_guide_range.state = range; ID_amber_len.state = amber;
    ID_idle_time.state = 30; ID_moved_at = 1000; ID_flash_until = 0; g_now = 1250;    // moving; the flash's on half
    Strip it; it.px.resize(n, Color(1, 2, 3));
    effect(it);
    int lead = 0;
    while (lead < n && (it.px[lead].r || it.px[lead].g || it.px[lead].b)) lead++;
    const Color c = it.px[0];
    const char *name = lead == 0 ? "off" : c.r == 255 && c.g == 0 ? "red" : c.r == 255 && c.g == 140 ? "amber"
                     : c.r == 0 && c.g == 255 ? "green" : "unknown";
    printf("%s %d\n", name, lead == 0 ? 0 : std::min(lead, (n + 1) / 2));
  }
}
"""


def firmware_frames(pg, configs, all_cases, want):
    yaml_path = os.path.join(ROOT, "firmware", "packages", "parking.yaml")
    src = open(yaml_path).read()
    subs = substitutions(yaml_path)
    subs.update(substitutions(os.path.join(ROOT, "firmware", "parking-guide.yaml")))

    # the defaults against the model's
    num = {k: float(v) for k, v in subs.items() if re.fullmatch(r"-?[0-9.]+", v)}
    for k, py, tol in (("stop_cm", pg.plan()["stop_cm"], 0.5), ("range_cm", pg.RANGE_CM, 0), ("amber_cm", pg.AMBER_CM, 0),
                       ("ok_cm", pg.OK_CM, 0), ("over_cm", pg.OVER_CM, 0), ("idle_s", pg.IDLE_S, 0),
                       ("move_cm", pg.MOVE_CM, 0), ("pixel_count", pg.PIXELS, 0), ("max_watts", pg.MAX_W, 0),
                       ("brightness", pg.BRIGHT, 0), ("channel_watts", pg.plan()["channel_watts"], 1e-6)):
        if k not in num:
            problem(f"firmware: no {k} substitution")
        elif abs(num[k] - py) > tol + 1e-9:
            problem(f"firmware: {k} is {num[k]:g}, the model's is {py:g}")

    # the sensor gives up at its timeout, and the firmware then reads nothing
    m = re.search(r"timeout:\s*([0-9.]+)m\b", src)
    timeout_cm = float(m.group(1)) * 100 if m else None
    if timeout_cm is None:
        problem("firmware: the ultrasonic sensor has no timeout")
    elif not math.isclose(timeout_cm, pg.SENSOR_MAX_CM):
        problem(f"firmware: the sensor times out at {timeout_cm:g} cm, the model's limit is {pg.SENSOR_MAX_CM:g} cm")

    m = re.search(r"name: Guide\n(\s+)update_interval:.*\n\s+lambda: \|-\n((?:\1  .*\n|\s*\n)+)", src)
    if not m:
        problem("firmware: no Guide effect lambda in parking.yaml")
        return
    body = re.sub(r"\$\{(\w+)\}", lambda s: subs[s.group(1)], m.group(2))
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        problem("no C++ compiler on the PATH: the firmware's lambda wasn't checked")
        return
    with tempfile.TemporaryDirectory() as tmp:
        cpp, exe = os.path.join(tmp, "guide.cpp"), os.path.join(tmp, "guide")
        with open(cpp, "w") as fh:
            fh.write(CPP.replace("/*LAMBDA*/", body))
        r = subprocess.run([cxx, "-std=c++17", "-O1", "-o", exe, cpp], capture_output=True, text=True)
        if r.returncode:
            problem("firmware: the Guide lambda didn't compile in the check's stand-in:\n" + r.stderr[:2000])
            return
        lines = []
        for (stop, rng, amber, n), ds in zip(configs, all_cases):
            for d in ds:
                lines.append(f"{d if timeout_cm is None or d <= timeout_cm else 'nan'} {stop} {rng} {amber} {n}")
        r = subprocess.run([exe], input="\n".join(lines) + "\n", capture_output=True, text=True, check=True)
    got = [(c, int(lit)) for c, lit in (ln.split() for ln in r.stdout.split("\n") if ln)]
    k = 0
    for (stop, rng, amber, n), ds, w in zip(configs, all_cases, want):
        compare_frames(f"firmware Guide effect, stop {stop:g}, range {rng:g}, amber {amber:g}, {n} pixels", ds, w,
                       got[k:k + len(ds)])
        k += len(ds)


# ================================================================= the grow shelf
def grow():
    print("grow shelf")
    gs = load_model("grow-shelf", "grow_shelf")
    planner = page("grow-shelf", "shelf_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_const(planner, "FUSES"), js_const(planner, "DEF"),
                         js_const(planner, "sum"), js_function(planner, "meshYs"), js_function(planner, "barYs"),
                         js_function(planner, "grid"), js_function(planner, "plan")])
    cases = [(h, w) for h in (150.0, 250.0, 400.0) for w in (0.0, 0.7)]
    progs = [f"{prelude}\nconst S = Object.assign(structuredClone(DEF), {{ gap: {h}, walls: '{w}' }});\n"
             f"const p = plan(); const __result = {{ avg: p.avg, min: p.min, max: p.max, ys: p.ys }};"
             for h, w in cases]
    progs.append(f"{prelude}\nconst S = structuredClone(DEF);\nconst p = plan();\n"
                 f"const __result = {{ ppfd: p.full, min: p.min * p.maxPower, max: p.max * p.maxPower,"
                 f" dli: p.dliFull, watts: p.lw, amps: p.amps, fuse: p.fuse, max_power: p.maxPower,"
                 f" supply: p.pick.watts }};")
    got = run_js(progs)
    for (h, w), g in zip(cases, got):
        if g is None:
            continue
        E = gs.ppfd_grid(h=h, walls=w)
        compare(f"planner grid(), {h:g} mm under the bars, walls {w:g}",
                {"avg": float(E.mean()), "min": float(E.min()), "max": float(E.max()),
                 "ys": [float(y) for y in gs.bar_ys()]}, g)
    if got[-1] is not None:
        lp = gs.light_plan()
        compare("planner plan(), the defaults",
                {"ppfd": lp["ppfd"], "min": lp["min"], "max": lp["max"], "dli": lp["dli"], "watts": lp["watts"],
                 "amps": lp["amps"], "fuse": lp["fuse"], "max_power": lp["max_power"],
                 "supply": lp["supply"]["watts"]}, got[-1])


# ================================================================= the closet light
def closet():
    print("closet light")
    cl = load_model("closet-light", "closet_light")
    planner = page("closet-light", "battery_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_const(planner, "DEF"), js_function(planner, "plan")])
    cases = [(o, t, b) for o in (1, 6, 40) for t in (10.0, 30.0, 300.0) for b in (0.2, 0.7, 1.0)]
    progs = [f"{prelude}\nconst S = Object.assign(structuredClone(DEF), {{ openS: {t}, bright: {b * 100} }});\n"
             f"const __result = plan({o});" for o, t, b in cases]
    for (o, t, b), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = cl.battery_plan(o, t, b)
        compare(f"planner plan(), {o} openings of {t:g} s at {b:.0%}",
                {"w": py["watts"], "maxPower": py["max_power"], "b": py["bright"], "ledMa": py["led_ma"],
                 "sleepUa": py["sleep_ua"], "total": py["mah_day"], "days": py["days"], "lumens": py["lumens"],
                 "peakA": py["peak_a"], "day": py["day"]}, {**g, "day": g["day"]})


# ================================================================= the solar path stake
STAKE_CPP = r"""
#include <cstdio>
#include "solar_stake.h"
int main() {
  unsigned phase, dark, since, glow_s, day_s, night_s, every, enabled;
  float panel, cell, dusk, dawn, low;
  while (scanf("%u %u %u %f %f %f %f %f %u %u %u %u %u", &phase, &dark, &since, &panel, &cell, &dusk, &dawn, &low,
               &glow_s, &day_s, &night_s, &every, &enabled) == 13) {
    const stake::Settings k{dusk, dawn, low, glow_s, day_s, night_s, (uint16_t) every, enabled != 0};
    const stake::Step s = stake::step({(uint8_t) phase, (uint8_t) dark, (uint16_t) since}, panel, cell, k);
    printf("%u %u %u %d %d %u\n", s.next.phase, s.next.dark, s.next.since_report, s.glow, s.report, s.sleep_s);
  }
}
"""


def solar():
    print("solar path stake")
    st = load_model("solar-stake", "solar_stake")

    # the planner's sums
    planner = page("solar-stake", "solar_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_const(planner, "PANEL0"), js_const(planner, "DEF"),
                         js_function(planner, "glowMa"), js_function(planner, "plan")])
    cases = [(sun, glow, w, night) for sun in (0.4, 1.5, 5.5) for glow in (0.0, 5.0, 12.0) for w in (1.0, 2.0)
             for night in (9.0, 15.0)]
    progs = [f"{prelude}\nconst S = Object.assign(structuredClone(DEF), {{ sunH: {sun}, glowH: {glow}, panelW: {w}, "
             f"nightH: {night} }});\nconst __result = plan();" for sun, glow, w, night in cases]
    for (sun, glow, w, night), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = st.power_plan(sun, glow, w, night)
        compare(f"planner plan(), {sun:g} sun hours, {glow:g} h glow, {w:g} W, {night:g} h night",
                {"glowMa": py["glow_ma"], "glowLo": py["glow_lo"], "glowHi": py["glow_hi"], "lumens": py["lumens"],
                 "sleepUa": py["sleep_ua"], "day": py["day"], "total": py["mah_day"], "harvest": py["harvest"],
                 "balance": py["balance"], "nights": py["nights"], "paysH": py["pays_h"], "chargeMa": py["charge_ma"],
                 "refillDays": py["refill_days"]}, g, rel=1e-6)

    # the viewer's sun
    viewer = page("solar-stake", "solar_stake_viewer.html")
    model = js_json(viewer, "MODEL")
    hours = [h / 4 for h in range(0, 97)]
    prog = (f"const B = {json.dumps(model['behaviour'])};\n{js_function(viewer, 'elev')}\n"
            f"const __result = {json.dumps(hours)}.map(elev);")
    got = run_js([prog])[0]
    if got is not None:
        bad = [(h, a, b) for h, a, b in zip(hours, (st.sun_elev(h) for h in hours), got) if not close(a, b, 1e-6, 1e-3)]
        for h, a, b in bad[:3]:
            problem(f"viewer elev({h:g}) is {b!r}, the Python gives {a!r}")

    # the firmware's defaults
    yaml_path = os.path.join(ROOT, "firmware", "packages", "solar_stake.yaml")
    subs = substitutions(yaml_path)
    subs.update(substitutions(os.path.join(ROOT, "firmware", "solar-stake.yaml")))
    k = st.settings()
    want = {"glow_hours": st.GLOW_H, "dusk_v": st.DUSK_V, "dawn_v": st.DAWN_V, "low_v": st.LOW_V,
            "day_check_s": k["day_check_s"], "night_check_s": k["night_check_s"], "report_every": k["report_every"],
            "panel_ratio": sum(st.PANEL_DIV) / st.PANEL_DIV[1]}
    for name, py in want.items():
        if name not in subs:
            problem(f"firmware: no {name} substitution")
        elif not math.isclose(float(subs[name]), py, rel_tol=1e-3):
            problem(f"firmware: {name} is {subs[name]}, the model's is {py:g}")

    # the firmware's step() against the Python's
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        problem("no C++ compiler on the PATH: the stake's step() wasn't checked")
        return
    settings = [st.settings(), st.settings(glow_h=0), st.settings(enabled=False), st.settings(glow_h=11.5)]
    states = [(ph, d, n) for ph in (0, 1, 2, 7) for d in (0, 1, 2, 255) for n in (0, 5, 23, 24, 65535)]
    readings = [(pv, cv) for pv in (0.0, 1.49, 1.5, 1.51, 2.9, 3.0, 3.01, 6.8) for cv in (3.3, 3.45, 3.9)]
    rows = [(s, r, kk) for kk in settings for s in states for r in readings]
    with tempfile.TemporaryDirectory() as tmp:
        cpp, exe = os.path.join(tmp, "stake.cpp"), os.path.join(tmp, "stake")
        with open(cpp, "w") as fh:
            fh.write(STAKE_CPP)
        r = subprocess.run([cxx, "-std=c++17", "-O1", "-I", os.path.dirname(yaml_path), "-o", exe, cpp],
                           capture_output=True, text=True)
        if r.returncode:
            problem("firmware: solar_stake.h didn't compile in the check's stand-in:\n" + r.stderr[:2000])
            return
        lines = [f"{ph} {d} {n} {pv!r} {cv!r} {kk['dusk_v']} {kk['dawn_v']} {kk['low_v']} {kk['glow_s']} "
                 f"{kk['day_check_s']} {kk['night_check_s']} {kk['report_every']} {int(kk['glow_enabled'])}"
                 for (ph, d, n), (pv, cv), kk in rows]
        out = subprocess.run([exe], input="\n".join(lines) + "\n", capture_output=True, text=True, check=True).stdout
    bad = 0
    for ((ph, d, n), (pv, cv), kk), line in zip(rows, out.split("\n")):
        (nph, nd, nn), glow, report, sleep_s = st.stake_step((ph, d, n), pv, cv, kk)
        want_line = f"{nph} {nd} {nn} {int(glow)} {int(report)} {sleep_s}"
        if line != want_line:
            bad += 1
            if bad <= 4:
                problem(f"firmware step(): from {(ph, d, n)} at panel {pv:g} V, cell {cv:g} V it gives {line!r}, the "
                        f"Python {want_line!r}")
    if bad > 4:
        problem(f"firmware step(): and {bad - 4} more of {len(rows)}")
    if len(out.strip().split("\n")) != len(rows):
        problem("firmware step(): the stand-in didn't answer every case")


# ================================================================= the portable workshop light
WORKSHOP_CPP = r"""
#include <cmath>
#include <cstdio>
#include "workshop.h"
int main() {
  float t, v, hot, cut, floor_, low, low_cap, empty;
  while (scanf("%f %f %f %f %f %f %f %f", &t, &v, &hot, &cut, &floor_, &low, &low_cap, &empty) == 8) {
    const workshop::Settings k{hot, cut, floor_, low, low_cap, empty};
    printf("%.6f\n", workshop::cap(t < -999 ? NAN : t, v < -999 ? NAN : v, k));
  }
}
"""


def workshop():
    print("workshop light")
    ws = load_model("workshop-light", "workshop_light")

    # the planner's sums
    planner = page("workshop-light", "runtime_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_const(planner, "DEF"), js_function(planner, "heatCap"),
                         js_function(planner, "steady"), js_function(planner, "plan")])
    cases = [(b, amb, wpm, mah, rth) for b in (0.1, 0.5, 1.0) for amb in (10.0, 25.0, 40.0) for wpm in (8.0, 14.0, 24.0)
             for mah in (2500.0, 3500.0) for rth in (1.5, 3.0, 6.0)]
    progs = [f"{prelude}\nconst S = Object.assign(structuredClone(DEF), {{ ambient: {amb}, wpm: {wpm}, mah: {mah}, "
             f"rth: {rth} }});\nconst __result = plan({b});" for b, amb, wpm, mah, rth in cases]
    names = {"w_full": "wFull", "max_power": "maxPower", "b": "b", "b_eff": "bEff", "light_w": "lightW", "lumens": "lumens",
             "lux_1m": "lux1m", "pack_w": "packW", "pack_wh": "packWh", "run_h": "runH", "temp": "temp",
             "temp_raw": "tempRaw", "peak_a": "peakA", "sleep_ua": "sleepUa", "standby_mah": "standbyMah",
             "standby_days": "standbyDays", "reach_mah": "reachMah", "reach_days": "reachDays", "charge_h": "chargeH"}
    for (b, amb, wpm, mah, rth), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = ws.run_plan(b, amb, wpm, mah, rth)
        compare(f"planner plan(), {b:.0%} at {amb:g} °C, {wpm:g} W/m, {mah:g} mAh, {rth:g} K/W",
                {names[k]: v for k, v in py.items()}, g, rel=1e-6)

    # the firmware's defaults
    yaml_path = os.path.join(ROOT, "firmware", "packages", "workshop.yaml")
    subs = substitutions(yaml_path)
    subs.update(substitutions(os.path.join(ROOT, "firmware", "workshop-light.yaml")))
    k = ws.settings()
    want = {"hot_c": k["hot_c"], "cut_c": k["cut_c"], "hot_floor": k["hot_floor"], "low_v": k["low_v"],
            "low_cap": k["low_cap"], "empty_v": k["empty_v"], "cells": ws.CELLS,
            "pack_ratio": sum(ws.BATT_DIV) / ws.BATT_DIV[1]}
    for name, py in want.items():
        if name not in subs:
            problem(f"firmware: no {name} substitution")
        elif not math.isclose(float(subs[name]), py, rel_tol=1e-3):
            problem(f"firmware: {name} is {subs[name]}, the model's is {py:g}")

    # the firmware's cap() against brightness_cap()
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        problem("no C++ compiler on the PATH: the workshop light's cap() wasn't checked")
        return
    settings = [ws.settings(), ws.settings(hot_c=50.0, cut_c=70.0, hot_floor=0.1), ws.settings(low_v=3.4, low_cap=0.5)]
    temps = [None, -10.0, 25.0, 59.9, 60.0, 60.1, 67.5, 74.9, 75.0, 90.0]
    volts = [None, 2.9, 3.05, 3.06, 3.29, 3.3, 3.31, 4.2]
    rows = [(t, v, kk) for kk in settings for t in temps for v in volts]
    with tempfile.TemporaryDirectory() as tmp:
        cpp, exe = os.path.join(tmp, "workshop.cpp"), os.path.join(tmp, "workshop")
        with open(cpp, "w") as fh:
            fh.write(WORKSHOP_CPP)
        r = subprocess.run([cxx, "-std=c++17", "-O1", "-I", os.path.dirname(yaml_path), "-o", exe, cpp],
                           capture_output=True, text=True)
        if r.returncode:
            problem("firmware: workshop.h didn't compile in the check's stand-in:\n" + r.stderr[:2000])
            return
        lines = [f"{-1000 if t is None else t!r} {-1000 if v is None else v!r} {kk['hot_c']} {kk['cut_c']} {kk['hot_floor']} "
                 f"{kk['low_v']} {kk['low_cap']} {kk['empty_v']}" for t, v, kk in rows]
        out = subprocess.run([exe], input="\n".join(lines) + "\n", capture_output=True, text=True, check=True).stdout
    got = out.split()
    bad = 0
    for (t, v, kk), g in zip(rows, got):
        want_c = ws.brightness_cap(t, v, kk)
        if not math.isclose(float(g), want_c, abs_tol=2e-5):
            bad += 1
            if bad <= 4:
                problem(f"firmware cap(): at {t} °C and {v} V a cell it gives {g}, the Python {want_c:.6f}")
    if bad > 4:
        problem(f"firmware cap(): and {bad - 4} more of {len(rows)}")
    if len(got) != len(rows):
        problem("firmware cap(): the stand-in didn't answer every case")


# ================================================================= the well light
WELL_CPP = r"""
#include <cmath>
#include <cstdio>
#include "well.h"
int main() {
  float t, hot, cut, fl, off;
  while (scanf("%f %f %f %f %f", &t, &hot, &cut, &fl, &off) == 5) {
    const well::Settings k{hot, cut, fl, off};
    printf("%.7f\n", well::cap(t < -999 ? NAN : t, k));
  }
}
"""


def well_check():
    print("well light")
    wl = load_model("well-light", "well_light")

    # the planner's sums
    planner = page("well-light", "aim_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_function(planner, "heatCap"),
                         js_function(planner, "steady"), js_function(planner, "plan")])
    lamps = [(5.0, 450.0, 36.0), (7.0, 620.0, 60.0), (3.0, 250.0, 15.0)]
    cases = [dict(dist=d, hb=2.5, ht=6.0, rc=rc, rt=0.15, tilt=t, beam=beam, lm=lm, lamp_w=w, lead=lead, awg=awg,
                  ambient=amb, rth=rth, bright=b)
             for d in (0.5, 0.75, 1.5) for rc in (1.0, 2.0) for t in (0.0, 10.0, 25.0) for w, lm, beam in lamps
             for lead, awg in ((6.0, "16"), (25.0, "18")) for amb, rth, b in ((10.0, 3.0, 0.5), (35.0, 8.0, 1.0))]
    progs = [f"{prelude}\nconst __result = plan({json.dumps(c)});" for c in cases]
    for c, g in zip(cases, run_js(progs)):
        if g is not None:
            compare(f"planner plan(), {c}", wl.well_plan(**c), g, rel=1e-6)

    # the firmware's defaults
    yaml_path = os.path.join(ROOT, "firmware", "packages", "well.yaml")
    subs = substitutions(yaml_path)
    subs.update(substitutions(os.path.join(ROOT, "firmware", "well-light.yaml")))
    want = {"hot_c": wl.HOT_C, "cut_c": wl.CUT_C, "hot_floor": wl.HOT_FLOOR, "off_c": wl.OFF_C, "evening": wl.BRIGHT * 100}
    for name, py in want.items():
        if name not in subs:
            problem(f"well firmware: no {name} substitution")
        elif not math.isclose(float(subs[name]), py, rel_tol=1e-3):
            problem(f"well firmware: {name} is {subs[name]}, the model's is {py:g}")

    # the firmware's cap() against heat_cap()
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        problem("no C++ compiler on the PATH: the well light's cap() wasn't checked")
        return
    settings = [(wl.HOT_C, wl.CUT_C, wl.HOT_FLOOR, wl.OFF_C), (50.0, 70.0, 0.1, 80.0), (65.0, 80.0, 0.5, 90.0)]
    temps = [None, -10.0, 25.0, 49.9, 50.0, 59.9, 60.0, 60.1, 67.5, 74.9, 75.0, 79.9, 80.0, 84.9, 85.0, 95.0]
    rows = [(t, k) for k in settings for t in temps]
    with tempfile.TemporaryDirectory() as tmp:
        cpp, exe = os.path.join(tmp, "well.cpp"), os.path.join(tmp, "well")
        with open(cpp, "w") as fh:
            fh.write(WELL_CPP)
        r = subprocess.run([cxx, "-std=c++17", "-O1", "-I", os.path.dirname(yaml_path), "-o", exe, cpp],
                           capture_output=True, text=True)
        if r.returncode:
            problem("firmware: well.h didn't compile in the check's stand-in:\n" + r.stderr[:2000])
            return
        lines = [f"{-1000 if t is None else t!r} {k[0]} {k[1]} {k[2]} {k[3]}" for t, k in rows]
        out = subprocess.run([exe], input="\n".join(lines) + "\n", capture_output=True, text=True, check=True).stdout
    got = out.split()
    bad = 0
    for (t, k), g in zip(rows, got):
        want_c = wl.heat_cap(t, *k)
        if not math.isclose(float(g), want_c, abs_tol=2e-5):
            bad += 1
            if bad <= 4:
                problem(f"well firmware cap(): at {t} °C with {k} it gives {g}, the Python {want_c:.6f}")
    if bad > 4:
        problem(f"well firmware cap(): and {bad - 4} more of {len(rows)}")
    if len(got) != len(rows):
        problem("well firmware cap(): the stand-in didn't answer every case")


# ================================================================= the glow chain (the paver and pond lights)
def glow_defaults(what, device, want):
    subs = substitutions(os.path.join(ROOT, "firmware", "packages", "glow_chain.yaml"))
    subs.update(substitutions(os.path.join(ROOT, "firmware", device)))
    for name, py in want.items():
        if name not in subs:
            problem(f"{what} firmware: no {name} substitution")
        elif not math.isclose(float(subs[name]), py, rel_tol=1e-3):
            problem(f"{what} firmware: {name} is {subs[name]}, the model's is {py:g}")


def paver_check():
    print("paver light")
    pv = load_model("paver-light", "paver_light")
    planner = page("paver-light", "path_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_function(planner, "plateStress"),
                         js_function(planner, "chainPlan"), js_function(planner, "pathPlan")])
    lenses = {lens["key"]: lens for lens in pv.LENSES}
    cases = [(n, sp, feed, awg, w, a, lk, load) for n in (1, 6, 15) for sp in (0.4, 1.0, 2.2) for feed in (1.0, 6.0)
             for awg in ("20", "22") for w, a in ((0.6, 0.15), (1.0, 0.0)) for lk in ("glass6", "pc8", "acrylic8")
             for load in (500.0, 1000.0)]
    progs = []
    for n, sp, feed, awg, w, a, lk, load in cases:
        L = lenses[lk]
        progs.append(f"{prelude}\nconst __result = pathPlan({n}, {sp}, {feed}, {json.dumps(awg)}, {w}, {a}, {L['t']}, "
                     f"{L['allow']}, {L['nu']}, {load});")
    for (n, sp, feed, awg, w, a, lk, load), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        L = lenses[lk]
        py = pv.path_plan(n=n, spacing=sp, feed=feed, awg=awg, white=w, amber=a, t=L["t"], allow=L["allow"], nu=L["nu"],
                          load=load)
        compare(f"planner pathPlan(), {n} lights {sp} m apart, {feed} m feed, {awg} AWG, {lk}, {load:g} N", py, g, rel=1e-9)
    glow_defaults("paver", "paver-light.yaml", {"lights": pv.LIGHTS, "white": pv.WHITE * 100, "amber": pv.AMBER * 100})


GLOW_CPP = r"""
#include <cstdio>
#include "glow.h"
int main() {
  double t, period, depth;
  int i;
  while (scanf("%lf %d %lf %lf", &t, &i, &period, &depth) == 4) printf("%.12f\n", glow::ripple(t, i, period, depth));
}
"""


def pond_check():
    print("pond light")
    pd = load_model("pond-light", "pond_light")

    # the planner's sums
    planner = page("pond-light", "pond_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_function(planner, "chainPlan"),
                         js_function(planner, "pathM"), js_function(planner, "ballast"), js_function(planner, "pondPlan")])
    cases = [(n, sp, feed, awg, w, a, depth, tilt, k) for n in (1, 4, 12) for sp in (0.3, 0.6, 1.5) for feed in (2.0, 7.0)
             for awg in ("18", "22") for w, a in ((0.6, 0.15), (1.0, 0.5)) for depth in (120.0, 300.0, 700.0)
             for tilt in (0.0, 35.0, 60.0) for k in (0.5, 5.0)]
    progs = [f"{prelude}\nconst __result = pondPlan({n}, {sp}, {feed}, {json.dumps(awg)}, {w}, {a}, {depth}, {tilt}, {k});"
             for n, sp, feed, awg, w, a, depth, tilt, k in cases]
    for (n, sp, feed, awg, w, a, depth, tilt, k), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = pd.pond_plan(n=n, spacing=sp, feed=feed, awg=awg, white=w, amber=a, depth=depth, tilt_deg=tilt, k=k)
        compare(f"planner pondPlan(), {n} lights, {depth:g} mm down at {tilt:g}°, k {k}", py, g, rel=1e-9)

    # the ripple: the viewer's, and the firmware's glow.h
    viewer = page("pond-light", "pond_light_viewer.html")
    rows = [(t, i, per, dep) for t in (0.0, 123.0, 2500.0, 7000.0, 61234.5, 3.6e6) for i in range(5)
            for per, dep in ((pd.RIPPLE_MS, pd.RIPPLE_DEPTH), (3000.0, 0.8), (0.0, 0.3), (5000.0, 0.0))]
    progs = [f"{js_function(viewer, 'ripple')}\nconst __result = ripple({t}, {i}, {per}, {dep});" for t, i, per, dep in rows]
    for (t, i, per, dep), g in zip(rows, run_js(progs)):
        if g is not None and not math.isclose(g, pd.ripple(t, i, per, dep), rel_tol=1e-12, abs_tol=1e-12):
            problem(f"viewer ripple({t}, {i}, {per}, {dep}) is {g}, the Python {pd.ripple(t, i, per, dep)}")
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        problem("no C++ compiler on the PATH: glow.h's ripple() wasn't checked")
    else:
        inc = os.path.join(ROOT, "firmware", "packages")
        with tempfile.TemporaryDirectory() as tmp:
            cpp, exe = os.path.join(tmp, "glow.cpp"), os.path.join(tmp, "glow")
            with open(cpp, "w") as fh:
                fh.write(GLOW_CPP)
            r = subprocess.run([cxx, "-std=c++17", "-O1", "-I", inc, "-o", exe, cpp], capture_output=True, text=True)
            if r.returncode:
                problem("firmware: glow.h didn't compile in the check's stand-in:\n" + r.stderr[:2000])
            else:
                lines = [f"{t!r} {i} {per!r} {dep!r}" for t, i, per, dep in rows]
                got = subprocess.run([exe], input="\n".join(lines) + "\n", capture_output=True, text=True,
                                     check=True).stdout.split()
                if len(got) != len(rows):
                    problem("firmware ripple(): the stand-in didn't answer every case")
                for (t, i, per, dep), g in zip(rows, got):
                    if not math.isclose(float(g), pd.ripple(t, i, per, dep), abs_tol=1e-9):
                        problem(f"firmware ripple({t}, {i}, {per}, {dep}) is {g}, the Python {pd.ripple(t, i, per, dep)}")
    glow_defaults("pond", "pond-light.yaml", {"lights": pd.LIGHTS, "white": pd.WHITE * 100, "amber": pd.AMBER * 100,
                                              "ripple_ms": pd.RIPPLE_MS, "ripple_depth": pd.RIPPLE_DEPTH})


# ================================================================= the motion flood
FLOOD_CPP = r"""
#include <cstdio>
#include "flood.h"
int main() {
  double hold, rng, glow, full, t, dist;
  int both, n, pir, dark, evening;
  while (scanf("%lf %lf %d %lf %lf %d", &hold, &rng, &both, &glow, &full, &n) == 6) {
    const flood::Settings k{hold, rng, both != 0, glow, full};
    flood::State st;
    for (int i = 0; i < n; i++) {
      if (scanf("%lf %d %lf %d %d", &t, &pir, &dist, &dark, &evening) != 5) return 1;
      printf("%.9f %d\n", flood::step(st, t, pir != 0, dist, dark != 0, evening != 0, k), st.on ? 1 : 0);
    }
  }
}
"""


def flood_visits():
    """Sequences of ticks (t, pir, dist, dark, evening): walks up and away at a spread of speeds, someone standing
    still, a cat (the PIR alone), a car (the radar alone), dusk and dawn and the evening's end partway through."""
    seqs = []
    for seed in range(12):
        x = (seed * 7919) % 1000 / 1000.0
        ticks = []
        t = 0.0
        for k in range(600):
            t = round(t + 0.25 + 0.5 * ((k * 37 + seed * 11) % 7 == 0), 3)
            phase = (k + seed * 13) % 240
            if phase < 40:
                d = 9.0 - phase * (0.15 + 0.05 * x)
            elif phase < 120:
                d = 1.2 + 0.4 * x
            elif phase < 160:
                d = 1.2 + (phase - 120) * 0.2
            else:
                d = -1.0
            moving = phase < 40 or 120 <= phase < 160 or (phase % 17 == 0 and phase < 160)
            pir = moving and 0 <= d <= 4.0 + x
            if seed % 4 == 1 and 180 <= phase < 200:
                pir = True                                  # a cat: the PIR, no radar
            if seed % 4 == 2 and 200 <= phase < 220:
                d = 3.0 + x                                 # a car going by: the radar, no PIR
            dark = not (seed % 3 == 0 and 300 <= k < 380)
            evening = dark and not (seed % 5 == 3 and k > 450)
            ticks.append((t, pir, round(d, 4), dark, evening))
        seqs.append(ticks)
    return seqs


def flood_check():
    print("motion flood")
    fl = load_model("flood-light", "flood_light")

    # the planner's sums
    planner = page("flood-light", "flood_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_function(planner, "zone"),
                         js_function(planner, "luxAt"), js_function(planner, "heatCap"),
                         js_function(planner, "headSteady"), js_function(planner, "coverPlan")])
    lamps = [(3.0, 250.0, 60.0), (5.0, 420.0, 36.0), (7.0, 620.0, 60.0)]
    cases = [dict(h=h, tilt=tilt, splay=sp, beam=beam, lm=lm, lamp_w=w, heads=heads, pir_m=pir_m, rng=rng, person=1.0,
                  both=both, lead=lead, awg=awg, ambient=amb, rth=rth, glow=0.15)
             for h in (1.8, 2.4, 4.0) for tilt in (0.0, 20.0, 35.0, 60.0) for sp in (-10.0, 15.0)
             for w, lm, beam in lamps for heads in (1, 2) for pir_m, rng in ((4.0, 4.5), (6.0, 2.0))
             for both in (True, False) for lead, awg, amb, rth in ((8.0, "16", 30.0, 12.0), (25.0, "18", 40.0, 20.0))]
    progs = [f"{prelude}\nconst __result = coverPlan({json.dumps(c)});" for c in cases]
    bad = 0
    for c, g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = fl.cover_plan(**c)
        if not compare(f"planner coverPlan(), {c}", py, g, rel=1e-9):
            bad += 1
            if bad > 3:
                problem("planner coverPlan(): stopping after 4 cases")
                break
    d = plan_js["defaults"]
    for name, py in (("hold", fl.HOLD_S), ("rng", fl.RANGE_M), ("both", fl.NEED_BOTH), ("glow", fl.GLOW),
                     ("tilt", fl.TILT), ("splay", fl.SPLAY), ("h", fl.HEIGHT / 1000)):
        if d.get(name) != py:
            problem(f"planner: the default {name} is {d.get(name)!r}, the model's is {py!r}")

    # the logic: the viewer's and the planner's floodStep(), and the firmware's flood::step()
    settings = [(fl.HOLD_S, fl.RANGE_M, fl.NEED_BOTH, fl.GLOW, fl.FULL), (20.0, 3.0, False, 0.0, 0.8),
                (5.0, 6.0, True, 0.3, 1.0)]
    seqs = flood_visits()
    want = []
    for k in settings:
        for seq in seqs:
            st = {"on": False, "last": -1e9}
            rows = []
            for t, pir, dist, dark, evening in seq:
                lvl = fl.flood_step(st, t, pir, dist, dark, evening, hold=k[0], rng=k[1], both=k[2], glow=k[3], full=k[4])
                rows.append([lvl, st["on"]])
            want.append(rows)
    viewer = page("flood-light", "flood_light_viewer.html")
    for name, src in (("viewer", viewer), ("planner", planner)):
        fn = js_function(src, "floodStep")
        progs = [f"{fn}\nconst st = {{ on: false, last: -1e9 }};\nconst __result = {json.dumps(seq)}.map(([t, p, d, dk, ev]) "
                 f"=> [floodStep(st, t, p, d, dk, ev, {k[0]}, {k[1]}, {json.dumps(k[2])}, {k[3]}, {k[4]}), st.on]);"
                 for k in settings for seq in seqs]
        nbad = 0
        for i, g in enumerate(run_js(progs)):
            if g is not None and not close(want[i], g):
                nbad += 1
                if nbad <= 3:
                    j = next(j for j, (a, b) in enumerate(zip(want[i], g)) if not close(a, b))
                    problem(f"{name} floodStep(): case {i}, tick {j}: {g[j]}, the Python {want[i][j]}")
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        problem("no C++ compiler on the PATH: the flood's step() wasn't checked")
    else:
        inc = os.path.join(ROOT, "firmware", "packages")
        with tempfile.TemporaryDirectory() as tmp:
            cpp, exe = os.path.join(tmp, "flood.cpp"), os.path.join(tmp, "flood")
            with open(cpp, "w") as fh:
                fh.write(FLOOD_CPP)
            r = subprocess.run([cxx, "-std=c++17", "-O1", "-I", inc, "-o", exe, cpp], capture_output=True, text=True)
            if r.returncode:
                problem("firmware: flood.h didn't compile in the check's stand-in:\n" + r.stderr[:2000])
            else:
                lines = []
                for k in settings:
                    for seq in seqs:
                        lines.append(f"{k[0]!r} {k[1]!r} {int(k[2])} {k[3]!r} {k[4]!r} {len(seq)}")
                        lines += [f"{t!r} {int(p)} {dist!r} {int(dk)} {int(ev)}" for t, p, dist, dk, ev in seq]
                out = subprocess.run([exe], input="\n".join(lines) + "\n", capture_output=True, text=True,
                                     check=True).stdout.split("\n")
                flat = [r for rows in want for r in rows]
                if len([o for o in out if o]) != len(flat):
                    problem("firmware flood::step(): the stand-in didn't answer every tick")
                nbad = 0
                for i, (w, o) in enumerate(zip(flat, out)):
                    lvl, on = o.split()
                    if not math.isclose(float(lvl), w[0], abs_tol=1e-9) or bool(int(on)) != w[1]:
                        nbad += 1
                        if nbad <= 3:
                            problem(f"firmware flood::step(): tick {i} gives {o!r}, the Python {w}")
                if nbad > 3:
                    problem(f"firmware flood::step(): and {nbad - 3} more of {len(flat)}")

    # the firmware's defaults
    subs = substitutions(os.path.join(ROOT, "firmware", "packages", "flood.yaml"))
    subs.update(substitutions(os.path.join(ROOT, "firmware", "flood-light.yaml")))
    want_subs = {"hold_s": fl.HOLD_S, "range_m": fl.RANGE_M, "glow": fl.GLOW * 100, "full": fl.FULL * 100,
                 "hot_c": fl.HOT_C, "cut_c": fl.CUT_C, "hot_floor": fl.HOT_FLOOR, "off_c": fl.OFF_C}
    for name, py in want_subs.items():
        if name not in subs:
            problem(f"flood firmware: no {name} substitution")
        elif not math.isclose(float(subs[name]), py, rel_tol=1e-3):
            problem(f"flood firmware: {name} is {subs[name]}, the model's is {py:g}")
    if subs.get("need_both") != str(fl.NEED_BOTH).lower():
        problem(f"flood firmware: need_both is {subs.get('need_both')}, the model's is {fl.NEED_BOTH}")
    for pin, sub in (("pir", "pir_pin"), ("uart_tx", "radar_tx_pin"), ("uart_rx", "radar_rx_pin")):
        if subs.get(sub) != fl.PINS[pin]:
            problem(f"flood firmware: {sub} is {subs.get(sub)}, the model's is {fl.PINS[pin]}")


# ================================================================= the hardscape light
def hardscape():
    print("hardscape light")
    hs = load_model("hardscape-light", "hardscape_light")
    planner = page("hardscape-light", "wall_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_function(planner, "zonePlan"), js_function(planner, "plan")])
    zone_sets = [[(2.0, 2.3, False), (1.2, 5.0, False)], [(5.0, 10.0, False), (0.3, 0.0, True)],
                 [(4.0, 3.0, True), (8.0, 20.0, False)], [(0.5, 1.0, False), (3.0, 0.5, True)]]
    cases = [(zs, wpm, awg, rail, lmw, b) for zs in zone_sets for wpm in (6.0, 10.0, 14.4) for awg in ("18", "14")
             for rail in (0.0, 0.12, 0.3) for lmw in (100.0,) for b in (0.6, 1.0)]
    progs = []
    for zs, wpm, awg, rail, lmw, b in cases:
        zones = json.dumps([{"length": L, "feed": f, "both": both} for L, f, both in zs])
        progs.append(f"{prelude}\nconst __result = plan({zones}, {wpm}, {json.dumps(awg)}, {rail}, {lmw}, {b});")
    for (zs, wpm, awg, rail, lmw, b), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = hs.run_plan(zs, wpm, awg, rail, lmw, b)
        compare(f"planner plan(), {zs}, {wpm:g} W/m, {awg} AWG, rails {rail:g} Ω/m, at {b:.0%}", py, g, rel=1e-6)

    # the firmware's defaults
    subs = substitutions(os.path.join(ROOT, "firmware", "packages", "hardscape.yaml"))
    subs.update(substitutions(os.path.join(ROOT, "firmware", "hardscape-light.yaml")))
    pl = hs.run_plan()
    want = {"evening": hs.BRIGHT * 100, "zone_1_max": pl["zones"][0]["max_power"] * 100,
            "zone_2_max": pl["zones"][1]["max_power"] * 100}
    for name, py in want.items():
        if name not in subs:
            problem(f"firmware: no {name} substitution")
        elif not math.isclose(float(subs[name].rstrip("%")), py, rel_tol=1e-3):
            problem(f"firmware: {name} is {subs[name]}, the model's is {py:g}")


def cabinet_check():
    print("under-cabinet light")
    cb = load_model("cabinet-light", "cabinet_light")
    planner = page("cabinet-light", "worktop_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};"] +
                        [js_function(planner, f) for f in ("mix", "luxAt", "sightline", "cabinetPlan")])
    d = plan_js["defaults"]
    cases = []
    for run in (0.6, 1.2, 3.1):
        for gap in (0.45, 0.5, 0.6):
            for tilt in (0.0, 20.0, 35.0, 45.0):
                for wpm, lmw in ((8.0, 95.0), (12.0, 110.0)):
                    for top_d, ch_y, cct, b in ((0.6, d["ch_y"], 3500.0, 0.8), (0.65, -0.24, 2700.0, 0.3),
                                                (0.5, -0.29, 6500.0, 1.0)):
                        cases.append({"run": run, "gap": gap, "tilt": tilt, "wpm": wpm, "lmw": lmw, "bright": b,
                                      "cct": cct, "top_d": top_d, "ch_y": ch_y, "drop": d["drop"]})
    progs = [f"{prelude}\nconst __result = cabinetPlan({json.dumps(c)});" for c in cases]
    bad = 0
    for c, g in zip(cases, run_js(progs)):
        if g is None:
            continue
        if not compare(f"planner cabinetPlan(), {c}", cb.cabinet_plan(**c), g, rel=1e-9):
            bad += 1
            if bad > 4:
                problem("planner cabinetPlan(): stopping after five cases that differ")
                break
    if not math.isclose(plan_js["check"]["e_mid"], round(cb.cabinet_plan()["e_mid"], 2)):
        problem("planner: its check figure isn't the model's: regenerate it")

    # the firmware's defaults and pins
    subs = substitutions(os.path.join(ROOT, "firmware", "packages", "cabinet.yaml"))
    dev = substitutions(os.path.join(ROOT, "firmware", "cabinet-light.yaml"))
    want = {"warm_k": cb.WARM_K, "cool_k": cb.COOL_K, "cct": cb.CCT, "bright": cb.BRIGHT * 100}
    for src, sub in (("cabinet.yaml", subs), ("cabinet-light.yaml", dev)):
        for name, py in want.items():
            if name not in sub:
                problem(f"firmware: {src} has no {name} substitution")
            elif not math.isclose(float(sub[name]), py, rel_tol=1e-6):
                problem(f"firmware: {src}'s {name} is {sub[name]}, the model's is {py:g}")
    for name, pin in cb.PINS.items():
        if subs.get(f"{name}_pin") != pin:
            problem(f"firmware: cabinet.yaml's {name}_pin is {subs.get(name + '_pin')}, the model's is {pin}")


def desk_check():
    print("desk lamp")
    dk = load_model("desk-lamp", "desk_lamp")
    planner = page("desk-lamp", "desk_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};"] +
                        [js_function(planner, f) for f in ("ik", "jointHold", "mix", "luxAt", "tubeLen", "deskPlan")])
    d = plan_js["defaults"]
    cases = []
    for arm in (0.25, 0.33, 0.42):
        for reach, height in ((0.42, 0.42), (0.2, 0.55), (0.6, 0.3), (0.9, 0.4)):
            for tilt in (-20.0, 10.0, 45.0):
                for wpm, lmw, rows in ((12.0, 100.0, 2), (15.0, 95.0, 3)):
                    for base_g, cct, b in ((d["base_g"], 4000.0, 0.7), (900.0, 2700.0, 1.0)):
                        cases.append({"reach": reach, "height": height, "arm": arm, "tilt": tilt, "wpm": wpm, "lmw": lmw,
                                      "rows": rows, "bright": b, "cct": cct, "base_g": base_g, "head_g": d["head_g"]})
    progs = [f"{prelude}\nconst __result = deskPlan({json.dumps(c)});" for c in cases]
    bad = 0
    for c, g in zip(cases, run_js(progs)):
        if g is None:
            continue
        if not compare(f"planner deskPlan(), {c}", dk.desk_plan(**c), g, rel=1e-9):
            bad += 1
            if bad > 4:
                problem("planner deskPlan(): stopping after five cases that differ")
                break
    if not math.isclose(plan_js["check"]["under"], round(dk.desk_plan()["under"], 2)):
        problem("desk planner: its check figure isn't the model's: regenerate it")

    subs = substitutions(os.path.join(ROOT, "firmware", "packages", "desk.yaml"))
    dev = substitutions(os.path.join(ROOT, "firmware", "desk-lamp.yaml"))
    pl = dk.desk_plan()
    want = {"warm_k": dk.WARM_K, "cool_k": dk.COOL_K, "cct": dk.CCT, "bright": dk.BRIGHT * 100,
            "strip_max": math.floor(pl["cap"] * 100)}
    for src, sub in (("desk.yaml", subs), ("desk-lamp.yaml", dev)):
        for name, py in want.items():
            if name not in sub:
                problem(f"firmware: {src} has no {name} substitution")
            elif not math.isclose(float(sub[name].rstrip("%")), py, rel_tol=1e-6):
                problem(f"firmware: {src}'s {name} is {sub[name]}, the model's is {py:g}")
    for name, pin in dk.PINS.items():
        if subs.get(f"{name}_pin") != pin:
            problem(f"firmware: desk.yaml's {name}_pin is {subs.get(name + '_pin')}, the model's is {pin}")


# ================================================================= the step light
STAIRS_CPP = r"""
#include <cstdio>
#include "stairs.h"
int main() {
  int n, nops, dark;
  double step, fade, stay, walk, glow;
  while (scanf("%d %lf %lf %lf %lf %lf %d %d", &n, &step, &fade, &stay, &walk, &glow, &dark, &nops) == 8) {
    stairs::State s;
    for (int k = 0; k < nops; k++) {
      char kind;
      double t;
      int fb;
      scanf(" %c %lf %d", &kind, &t, &fb);
      if (kind == 'm') {
        stairs::motion(s, t, fb != 0, n, step, fade, stay);
        continue;
      }
      const unsigned a = dark ? stairs::to_byte(glow) : 0;
      for (int i = 0; i < n; i++) {
        const unsigned w = stairs::to_byte(walk * stairs::level(t, s, i, n, step, fade, stay));
        printf("%u,%u,%u ", a, w, w);
      }
      printf("\n");
    }
  }
}
"""

STAIR_WALKS = {
    "up": [("m", 0, 1), ("m", 500, 1), ("m", 1000, 1), ("m", 3000, 0), ("m", 3500, 0)],
    "down": [("m", 1000, 0), ("m", 1500, 0), ("m", 4000, 1)],
    "both ways": [("m", 0, 1), ("m", 200, 0), ("m", 9000, 0), ("m", 45000, 0), ("m", 45100, 1)],
    "back in the fade": [("m", 0, 1), ("m", 20100, 0), ("m", 20400, 1), ("m", 26000, 0)],
}


def stair_ops(walk, end=60000, every=97):
    """The walk's sightings, and a frame every `every` ms between them, in time order."""
    ops = [(t, 0, kind, fb) for kind, t, fb in walk]
    ops += [(t, 1, "f", 0) for t in range(0, end, every)]
    return [(kind, float(t), fb) for t, _, kind, fb in sorted(ops)]


def steps_check():
    print("step light")
    sl = load_model("step-light", "step_light")

    # the planner's chain sums
    planner = page("step-light", "stair_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};", js_function(planner, "chainPlan")])
    cases = [(n, feed, jump, awg, walk, glow, wvf, avf, run) for n in (1, 5, 11, 16) for feed, jump in ((1.0, 0.8), (4.0, 1.5))
             for awg in ("18", "22", "24") for walk, glow in ((0.6, 0.15), (1.0, 0.0)) for wvf, avf in ((2.9, 2.05), (3.1, 2.2))
             for run in (250.0,)]
    progs = [f"{prelude}\nconst __result = chainPlan({n}, {feed}, {jump}, {json.dumps(awg)}, {walk}, {glow}, {wvf}, {avf}, "
             f"{run}, 150, 400);" for n, feed, jump, awg, walk, glow, wvf, avf, run in cases]
    for (n, feed, jump, awg, walk, glow, wvf, avf, run), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = sl.chain_plan(n, feed, jump, awg, walk, glow, wvf, avf, run, 150.0, 400.0)
        compare(f"planner chainPlan(), {n} steps, {feed:g} m and {jump:g} m of {awg} AWG", py, g, rel=1e-6)

    # the sweep: the Python, the two pages and the firmware over the same walks
    settings = [(5, 150.0, 400.0, 20000.0, 0.6, 0.15, True), (1, 150.0, 400.0, 5000.0, 1.0, 0.5, True),
                (3, 0.0, 0.0, 5000.0, 0.05, 0.0, False), (12, 333.0, 250.0, 8000.0, 0.6, 0.15, True),
                (8, 1000.0, 1200.0, 20000.0, 0.73, 0.31, False)]
    rows = [(k, name, stair_ops(w)) for k in settings for name, w in STAIR_WALKS.items()]
    want = []
    for (n, step, fade, stay, walk, glow, dark), _, ops in rows:
        st, frames = {"t_on": -1e9, "up": True, "t_last": -1e9}, []
        for kind, t, fb in ops:
            if kind == "m":
                sl.motion(st, t, bool(fb), n, step, fade, stay)
            else:
                frames.append([list(p) for p in sl.stair_frame(t, st, n, walk, glow, dark, step, fade, stay)])
        want.append(frames)

    def check_frames(who, got):
        for ((n, step, fade, stay, walk, glow, dark), name, ops), w, g in zip(rows, want, got):
            if g is None:
                continue
            times = [t for kind, t, _ in ops if kind == "f"]
            bad = [(t, a, b) for t, a, b in zip(times, w, g) if a != b]
            if len(w) != len(g):
                problem(f"{who}, {n} steps walking {name}: {len(g)} frames, the Python {len(w)}")
            for t, a, b in bad[:2]:
                problem(f"{who}, {n} steps walking {name}, {step:g} ms a step: at {t:g} ms it gives {b}, the Python {a}")

    for project, file, label in (("step-light", "step_light_viewer.html", "viewer"), ("step-light", "stair_planner.html", "planner"),
                                 ("hall-light", "hall_light_viewer.html", "hall viewer"),
                                 ("hall-light", "hall_planner.html", "hall planner")):
        src = page(project, file)
        fns = "\n".join(js_function(src, f) for f in ("ramp", "stepLevel", "sweepDone", "motion", "toByte", "stairFrame"))
        progs = []
        for (n, step, fade, stay, walk, glow, dark), _, ops in rows:
            progs.append(f"{fns}\nconst st = {{ tOn: -1e9, up: true, tLast: -1e9 }}, out = [];\n"
                         f"for (const [k, t, fb] of {json.dumps(ops)}) {{\n"
                         f"  if (k === 'm') motion(st, t, !!fb, {n}, {step}, {fade}, {stay});\n"
                         f"  else out.push(stairFrame(t, st, {n}, {walk}, {glow}, {json.dumps(dark)}, {step}, {fade}, {stay}));\n"
                         f"}}\nconst __result = out;")
        check_frames(f"{label} stairFrame()", run_js(progs))

    # the firmware's defaults
    yaml_path = os.path.join(ROOT, "firmware", "packages", "stairs.yaml")
    for path in (yaml_path, os.path.join(ROOT, "firmware", "step-light.yaml")):
        subs = substitutions(path)
        want_subs = {"steps": sl.STEPS, "walk": sl.WALK * 100, "glow": sl.GLOW * 100, "step_ms": sl.STEP_MS,
                     "fade_ms": sl.FADE_MS, "stay_s": sl.STAY_S}
        for name, py in want_subs.items():
            if name not in subs:
                problem(f"firmware: no {name} substitution in {os.path.basename(path)}")
            elif not math.isclose(float(subs[name]), py, rel_tol=1e-3):
                problem(f"firmware: {name} is {subs[name]} in {os.path.basename(path)}, the model's is {py:g}")

    # the firmware's sweep
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        problem("no C++ compiler on the PATH: the step light's sweep wasn't checked")
        return
    with tempfile.TemporaryDirectory() as tmp:
        cpp, exe = os.path.join(tmp, "stairs.cpp"), os.path.join(tmp, "stairs")
        with open(cpp, "w") as fh:
            fh.write(STAIRS_CPP)
        r = subprocess.run([cxx, "-std=c++17", "-O1", "-I", os.path.dirname(yaml_path), "-o", exe, cpp],
                           capture_output=True, text=True)
        if r.returncode:
            problem("firmware: stairs.h didn't compile in the check's stand-in:\n" + r.stderr[:2000])
            return
        lines = []
        for (n, step, fade, stay, walk, glow, dark), _, ops in rows:
            lines.append(f"{n} {step!r} {fade!r} {stay!r} {walk!r} {glow!r} {int(dark)} {len(ops)} "
                         + " ".join(f"{kind} {t!r} {fb}" for kind, t, fb in ops))
        out = subprocess.run([exe], input="\n".join(lines) + "\n", capture_output=True, text=True, check=True).stdout
    frames = [[[int(v) for v in p.split(",")] for p in line.split()] for line in out.split("\n") if line.strip()]
    got, k = [], 0
    for w in want:
        got.append(frames[k:k + len(w)])
        k += len(w)
    check_frames("firmware level()", got)


def hall_check():
    print("hall light")
    hl = load_model("hall-light", "hall_light")
    planner = page("hall-light", "hall_planner.html")
    plan_js = js_json(planner, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(plan_js)};"] +
                        [js_function(planner, f) for f in ("chainPlan", "floorLux", "hallPlan")])
    cases = [(n, sp, w, h, feed, jump, awg, walk, glow, wvf, avf)
             for n in (1, 2, 5, 12) for sp, w in ((1200.0, 1000.0), (700.0, 1600.0), (2000.0, 900.0))
             for h in (180.0, 400.0) for feed, jump in ((0.8, 1.6), (4.0, 2.5)) for awg in ("22", "24")
             for walk, glow in ((0.4, 0.1), (1.0, 0.0)) for wvf, avf in ((2.9, 2.05), (3.1, 2.2))]
    progs = [f"{prelude}\nconst __result = hallPlan({n}, {sp}, {w}, {h}, {feed}, {jump}, {json.dumps(awg)}, {walk}, "
             f"{glow}, {wvf}, {avf}, 150, 400);" for n, sp, w, h, feed, jump, awg, walk, glow, wvf, avf in cases]
    bad = 0
    for c, g in zip(cases, run_js(progs)):
        if g is None:
            continue
        n, sp, w, h, feed, jump, awg, walk, glow, wvf, avf = c
        py = hl.hall_plan(n, sp, w, h, feed, jump, awg, walk, glow, wvf, avf, 150.0, 400.0)
        if not compare(f"planner hallPlan(), {n} lights {sp:g} mm apart in a {w:g} mm hall, {h:g} mm up", py, g, rel=1e-6):
            bad += 1
            if bad > 4:
                problem("planner hallPlan(): stopping after five cases that differ")
                break
    if not math.isclose(plan_js["check"]["lux_min"], round(hl.hall_plan()["lux_min"], 4)):
        problem("hall planner: its check figure isn't the model's: regenerate it")
    subs = substitutions(os.path.join(ROOT, "firmware", "hall-light.yaml"))
    want = {"steps": hl.LIGHTS, "walk": hl.WALK * 100, "glow": hl.GLOW * 100, "step_ms": hl.STEP_MS,
            "fade_ms": hl.FADE_MS, "stay_s": hl.STAY_S}
    for name, py in want.items():
        if name not in subs:
            problem(f"firmware: no {name} substitution in hall-light.yaml")
        elif not math.isclose(float(subs[name]), py, rel_tol=1e-3):
            problem(f"firmware: {name} is {subs[name]} in hall-light.yaml, the model's is {py:g}")
    pkg = substitutions(os.path.join(ROOT, "firmware", "packages", "stairs.yaml"))
    for name, sub in (("data", "signal_pin"), ("far", "foot_pin"), ("near", "head_pin")):
        if subs.get(sub, pkg.get(sub)) != hl.PINS[name]:
            problem(f"firmware: the hall light's {sub} is {subs.get(sub, pkg.get(sub))}, the model's is {hl.PINS[name]}")


# ================================================================= the system planner
def system_check():
    print("system planner")
    sy = load_model("system", "system")
    src = page("system", "system_planner.html")
    data = js_json(src, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(data)};"] + [js_function(src, f) for f in
                         ("stopW", "stopRouters", "stopTees", "pickFuse", "runPlan", "yardPlan")])
    keys = list(sy.LIGHTS)
    yards = [sy.YARD]
    for k, (awg, sup, border) in enumerate([("16", 0, "ha"), ("14", 2, "spotlight"), ("12", 5, "spotlight"),
                                            ("10", 3, "ha"), ("16", 1, "spotlight"), ("14", 2, "powerbox"),
                                            ("12", 0, "powerbox")]):
        runs = []
        for r in range(1 + k % 3):
            stops = [{"m": float(3 + (k * 7 + r * 5 + i * 11) % 40) + 0.5 * (i % 2), "light": keys[(k + r + i) % len(keys)],
                      "n": (k + i) % 6} for i in range(1 + (k + r) % 5)]
            runs.append({"name": f"Run {r}", "awg": awg if r != 1 else "14", "stops": stops})
        yards.append({"supply": sup, "border": border, "runs": runs,
                      "own": {"eave": k % 2, "numbers": 1, "hardscape": k % 3, "grow": 0, "parking": 1},
                      "sleepy": {"stake": k * 3, "closet": k % 2, "workshop": 0, "torch": k % 3}})
    progs = [f"{prelude}\nconst __result = yardPlan({json.dumps(y)});" for y in yards]
    for i, (y, g) in enumerate(zip(yards, run_js(progs))):
        if g is not None:
            compare(f"yardPlan(), yard {i}", sy.yard_plan(y), g, rel=1e-9)

    # the lights' draw against the firmware's caps
    fw = os.path.join(ROOT, "firmware")
    caps = {"v1_pixel": substitutions(os.path.join(fw, "packages", "pixel.yaml"))["max_watts"],
            "v1_rgbw": substitutions(os.path.join(fw, "packages", "rgbw.yaml"))["max_watts"],
            "v2_bullets": substitutions(os.path.join(fw, "spotlight-v2-bullets.yaml"))["max_watts"]}
    for k, cap in caps.items():
        if not math.isclose(sy.LIGHTS[k]["each_w"], float(cap) + sy.BOARD_W):
            problem(f"system: {k} draws {sy.LIGHTS[k]['each_w']} W, but its firmware caps it at {cap} W and the board")
    moon = float(substitutions(os.path.join(fw, "packages", "moonlight.yaml"))["max_watts"])
    if not math.isclose(sy.LIGHTS["moon"]["each_w"], moon + sy.BOARD_W):
        problem(f"system: the tree downlight draws {sy.LIGHTS['moon']['each_w']} W, but moonlight.yaml caps it at {moon:g} W")
    wash = float(substitutions(os.path.join(fw, "packages", "wash.yaml"))["max_watts"])
    if not math.isclose(sy.LIGHTS["wash"]["each_w"], wash + sy.BOARD_W):
        problem(f"system: the wall wash draws {sy.LIGHTS['wash']['each_w']} W, but wash.yaml caps it at {wash:g} W")
    pc_sub = substitutions(os.path.join(fw, "post-caps.yaml"))
    per_post = float(pc_sub["max_watts"]) / float(pc_sub["posts"])
    if not math.isclose(sy.LIGHTS["postcap"]["each_w"], per_post):
        problem(f"system: a post cap draws {sy.LIGHTS['postcap']['each_w']} W, but post-caps.yaml allows {per_post:g} W a post")
    pb = load_model("power-box", "power_box")
    if not math.isclose(sy.BOX_W, pb.BOARD_BR_W):
        problem(f"system: the power box draws {sy.BOX_W} W, its model {pb.BOARD_BR_W} W")
    fl = load_model("flood-light", "flood_light")
    if not math.isclose(sy.LIGHTS["flood"]["each_w"], fl.cover_plan()["w_full"]):
        problem(f"system: the motion flood draws {sy.LIGHTS['flood']['each_w']} W, its model {fl.cover_plan()['w_full']} W")
    for k, f in (("eave", "eave-lights.yaml"), ("numbers", "house-numbers.yaml")):
        cap = float(substitutions(os.path.join(fw, f))["max_watts"])
        if not math.isclose(sy.OWN[k]["w"], cap + sy.BOARD_W):
            problem(f"system: {k} draws {sy.OWN[k]['w']} W, but {f} caps it at {cap:g} W and the board")


# ================================================================= the tree downlight
MOON_CPP = r"""
#include <cstdio>
#include "moonlight.h"
int main() {
  float t, period, depth;
  while (scanf("%f %f %f", &t, &period, &depth) == 3) {
    for (int i = 0; i < moon::LEDS; i++) printf("%.7f ", moon::breeze(t, i, period, depth));
    printf("\n");
  }
}
"""


def fw_defaults(what, path_list, want, rel=1e-3):
    subs = {}
    for path in path_list:
        subs.update(substitutions(path))
    for name, py in want.items():
        if name not in subs:
            problem(f"{what}: no {name} substitution")
        elif not math.isclose(float(str(subs[name]).rstrip("%")), py, rel_tol=rel):
            problem(f"{what}: {name} is {subs[name]}, the model's is {py:g}")


def downlight_check():
    print("tree downlight")
    td = load_model("tree-downlight", "tree_downlight")

    # the planner's moonPlan()
    src = page("tree-downlight", "moon_planner.html")
    data = js_json(src, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(data)};", "const DEG = Math.PI / 180;"] +
                        [js_function(src, f) for f in ("headPt", "headDir", "lightOrigin", "overlap", "seen", "luxAt",
                                                       "eyeHidden", "moonPlan")])
    cases = [(h, t, b, lmw, sn, d) for h, t, b, lmw, sn, d in
             [(4500.0, -75.0, 0.6, 25.0, 45.0, 300.0), (3000.0, -90.0, 1.0, 30.0, 20.0, 200.0),
              (6000.0, -60.0, 0.3, 20.0, 70.0, 500.0), (5200.0, -45.0, 0.8, 25.0, 0.0, 350.0),
              (3800.0, -105.0, 0.5, 18.0, 60.0, 250.0)]]
    extra = (td.ARM_L, td.MU_BARK, td.HAND_N, td.GROWTH)
    progs = [f"{prelude}\nconst __result = moonPlan({h}, {t}, {b}, {lmw}, {sn}, {d}, {extra[0]}, {extra[1]}, {extra[2]}, "
             f"{extra[3]});" for h, t, b, lmw, sn, d in cases]
    for (h, t, b, lmw, sn, d), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = td.moon_plan(h, t, b, lmw, sn, d, *extra)
        compare(f"planner moonPlan(), {h:g} mm up at {t:g}°, {b:.0%}, a {sn:g} mm snoot", py,
                {k: g.get(k) for k in py}, rel=1e-6)

    # the viewer's breeze()
    times = [0.0, 0.37, 1.9, 3.5, 6.99, 11.2, 47.3]
    viewer = page("tree-downlight", "tree_downlight_viewer.html")
    model = js_json(viewer, "MODEL")
    vprelude = f"const MODEL = {{breeze: {json.dumps(model['breeze'])}}};\n{js_function(viewer, 'breeze')}"
    sets = [(td.BREEZE_S, td.BREEZE_DEPTH), (4.0, 0.6)]
    progs = [f"{vprelude}\nconst __result = breeze({t}, {p}, {dp});" for p, dp in sets for t in times]
    for (p_, dp, t), g in zip([(p, dp, t) for p, dp in sets for t in times], run_js(progs)):
        if g is not None and not close(td.breeze(t, p_, dp), g, rel=1e-9, abs_=1e-9):
            problem(f"viewer breeze(): at {t} s ({p_} s, {dp}) it differs from the Python")

    # the firmware's defaults and its breeze()
    fw = os.path.join(ROOT, "firmware")
    fw_defaults("firmware moonlight.yaml", [os.path.join(fw, "packages", "moonlight.yaml"),
                                            os.path.join(fw, "tree-downlight.yaml")],
                {"max_watts": td.LED_W_CAP, "breeze_s": td.BREEZE_S, "breeze_depth": td.BREEZE_DEPTH,
                 "evening": td.BRIGHT * 100, "ring_leds": len(td.breeze(0.0))})
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        problem("no C++ compiler on the PATH: moonlight.h wasn't checked")
        return
    rows = [(t, p, dp) for p, dp in sets for t in times]
    with tempfile.TemporaryDirectory() as tmp:
        cpp, exe = os.path.join(tmp, "moon.cpp"), os.path.join(tmp, "moon")
        with open(cpp, "w") as fh:
            fh.write(MOON_CPP)
        r = subprocess.run([cxx, "-std=c++17", "-O1", "-I", os.path.join(fw, "packages"), "-o", exe, cpp],
                           capture_output=True, text=True)
        if r.returncode:
            problem("firmware: moonlight.h didn't compile in the check's stand-in:\n" + r.stderr[:2000])
            return
        out = subprocess.run([exe], input="\n".join(f"{t} {p} {dp}" for t, p, dp in rows) + "\n",
                             capture_output=True, text=True, check=True).stdout.splitlines()
    if len(out) != len(rows):
        problem("firmware breeze(): the stand-in didn't answer every case")
    for (t, p, dp), line in zip(rows, out):
        got = [float(x) for x in line.split()]
        want = td.breeze(t, p, dp)
        if len(got) != len(want) or any(abs(a - b) > 2e-5 for a, b in zip(got, want)):
            problem(f"firmware breeze(): at {t} s ({p} s, {dp}) it differs from the Python")


# ================================================================= the power box
def powerbox_check():
    print("power box")
    pb = load_model("power-box", "power_box")
    src = page("power-box", "box_planner.html")
    data = js_json(src, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(data)};", js_function(src, "fuseFor"), js_function(src, "boxPlan")])
    cases = [(w, a, runs, awg, amb) for (w, a) in ((60.0, 5.0), (102.0, 8.5), (120.0, 10.0))
             for runs in ([30.0, 18.0, 24.0, 0.0], [5.0, 0.0, 0.0, 0.0], [45.0, 45.0, 30.0, 20.0], [12.5, 2.4, 60.0, 9.9])
             for awg in (12, 14, 16, 18) for amb in (15.0, 30.0, 45.0)]
    progs = [f"{prelude}\nconst __result = boxPlan({w}, {a}, {json.dumps(r)}, {awg}, {amb});" for w, a, r, awg, amb in cases]
    for (w, a, r, awg, amb), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = pb.box_plan(w, a, r, awg, amb)
        compare(f"planner boxPlan(), {w:g} W, runs {r}, {awg} AWG, {amb:g} °C", py, {k: g.get(k) for k in py}, rel=1e-6)
    fw = os.path.join(ROOT, "firmware")
    p0 = pb.box_plan()
    fw_defaults("firmware powerbox.yaml", [os.path.join(fw, "packages", "powerbox.yaml"), os.path.join(fw, "power-box.yaml")],
                {"shunt_ohms": pb.R_SHUNT, "max_amps": p0["max_a"], "divider": (pb.R_TOP + pb.R_BOT) / pb.R_BOT,
                 "blown_frac": pb.BLOWN_FRAC})


# ================================================================= the flashlight
def torch_check():
    print("flashlight")
    fl = load_model("flashlight", "flashlight")
    src = page("flashlight", "torch_planner.html")
    data = js_json(src, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(data)};"] +
                        [js_function(src, f) for f in ("ocvSoc", "steadyCap", "torchPlan")])
    cases = [(e, n, mah, amb, d, mm, dose) for e in fl.EMITTERS for n in (1, 2, 3, 4) for mah in (2000.0, 3000.0, 3500.0)
             for amb in (-5.0, 22.0, 38.0) for d in (0.3, 1.0, 5.0) for mm, dose in ((50.0, 1000.0), (20.0, 300.0))]
    progs = [f"{prelude}\nconst __result = torchPlan({json.dumps(e)}, {n}, {mah}, {amb}, {d}, {mm}, {dose});"
             for e, n, mah, amb, d, mm, dose in cases]
    for (e, n, mah, amb, d, mm, dose), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = fl.torch_plan(e, n, mah, amb, d, mm, dose)
        compare(f"planner torchPlan(), {e} on {n} chips, {mah:g} mAh, {amb:g} °C, {d:g} m", py,
                {k: g.get(k) for k in py}, rel=1e-6)
    fw = os.path.join(ROOT, "firmware")
    want = {"hot_c": fl.HOT_C, "cut_c": fl.CUT_C, "hot_floor": fl.HOT_FLOOR, "low_v": fl.LOW_V, "low_cap": fl.LOW_CAP,
            "empty_v": fl.EMPTY_V, "cells": 1}
    for dev, em in (("flashlight.yaml", "white"), ("blacklight.yaml", "uv365"), ("cure-light.yaml", "uv405")):
        cure = math.ceil(fl.torch_plan(em)["cure_s"]) if em == "uv405" else 0
        fw_defaults(f"firmware {dev}", [os.path.join(fw, "packages", "torch.yaml"), os.path.join(fw, dev)],
                    {**want, "cure_s": cure})


# ================================================================= the post caps
POSTCAP_CPP = r"""
#include <cstdio>
#include "postcap.h"
int main() {
  float t, period, glow;
  int posts;
  while (scanf("%f %d %f %f", &t, &posts, &period, &glow) == 4) {
    for (int i = 0; i < posts * postcap::POST_PIX; i++) printf("%.7f ", postcap::procession(t, i, posts, period, glow));
    printf("\n");
  }
}
"""


def postcap_check():
    print("post caps")
    pc = load_model("post-cap", "post_cap")

    # the planner's fencePlan()
    src = page("post-cap", "fence_planner.html")
    data = js_json(src, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(data)};"] +
                        [js_function(src, f) for f in ("bulR", "shade", "groundLux", "chainVolts", "fencePlan")])
    cases = [(n, sp, awg, fm, both, cap, ph, post, lm)
             for n, sp, awg, fm, both in ((8, 1.8, 18, 2.0, False), (1, 1.8, 18, 0.5, False), (12, 2.4, 18, 5.0, True),
                                          (20, 1.2, 14, 10.0, True), (5, 3.0, 20, 2.0, False), (2, 1.5, 22, 1.0, True))
             for cap, ph, post, lm in ((1.0, 1100.0, 89.0, 6.0), (0.5, 900.0, 140.0, 8.0), (0.8, 1500.0, 92.0, 4.0))]
    progs = [f"{prelude}\nconst __result = fencePlan({n}, {sp}, {awg}, {fm}, {str(both).lower()}, {cap}, {ph}, {post}, {lm});"
             for n, sp, awg, fm, both, cap, ph, post, lm in cases]
    for (n, sp, awg, fm, both, cap, ph, post, lm), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = pc.fence_plan(n, sp, awg, fm, both, cap, ph, post, lm)
        compare(f"planner fencePlan(), {n} posts {sp:g} m apart on {awg} AWG{', fed both ends' if both else ''}, a "
                f"{post:g} mm post", py, {k: g.get(k) for k in py}, rel=1e-6)

    # the viewer's procession()
    times = [0.0, 0.37, 1.2, 3.5, 6.99, 11.2, 47.3]
    viewer = page("post-cap", "post_cap_viewer.html")
    model = js_json(viewer, "MODEL")
    vprelude = (f"const MODEL = {{post_pix: {model['post_pix']}, lantern_pix: {model['lantern_pix']}, "
                f"proc: {json.dumps(model['proc'])}}};\n{js_function(viewer, 'procession')}")
    sets = [(4, pc.PROC_S, pc.PROC_GLOW), (9, 0.7, 0.0)]
    rows = [(t, n, p, gl) for n, p, gl in sets for t in times]
    progs = [f"{vprelude}\nconst __result = procession({t}, {n}, {p}, {gl});" for t, n, p, gl in rows]
    for (t, n, p, gl), g in zip(rows, run_js(progs)):
        if g is not None and not close(pc.procession(t, n, p, gl), g, rel=1e-9, abs_=1e-9):
            problem(f"viewer procession(): at {t} s ({n} posts, {p} s, {gl}) it differs from the Python")

    # the firmware's defaults and its procession()
    fw = os.path.join(ROOT, "firmware")
    p0 = pc.fence_plan()
    fw_defaults("firmware postcap.yaml", [os.path.join(fw, "packages", "postcap.yaml"), os.path.join(fw, "post-caps.yaml")],
                {"posts": pc.POSTS, "pixel_count": p0["pixels"], "channel_watts": p0["channel_w"],
                 "max_watts": p0["watts"], "procession_s": pc.PROC_S, "procession_glow": pc.PROC_GLOW})
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        problem("no C++ compiler on the PATH: postcap.h wasn't checked")
        return
    with tempfile.TemporaryDirectory() as tmp:
        cpp, exe = os.path.join(tmp, "postcap.cpp"), os.path.join(tmp, "postcap")
        with open(cpp, "w") as fh:
            fh.write(POSTCAP_CPP)
        r = subprocess.run([cxx, "-std=c++17", "-O1", "-I", os.path.join(fw, "packages"), "-o", exe, cpp],
                           capture_output=True, text=True)
        if r.returncode:
            problem("firmware: postcap.h didn't compile in the check's stand-in:\n" + r.stderr[:2000])
            return
        out = subprocess.run([exe], input="\n".join(f"{t} {n} {p} {gl}" for t, n, p, gl in rows) + "\n",
                             capture_output=True, text=True, check=True).stdout.splitlines()
    if len(out) != len(rows):
        problem("firmware procession(): the stand-in didn't answer every case")
    for (t, n, p, gl), line in zip(rows, out):
        got = [float(x) for x in line.split()]
        want = pc.procession(t, n, p, gl)
        if len(got) != len(want) or any(abs(a - b) > 1e-4 for a, b in zip(got, want)):
            problem(f"firmware procession(): at {t} s ({n} posts, {p} s, {gl}) it differs from the Python")
    for k, name in ((pc.POST_PIX, "POST_PIX"), (pc.LANTERN_PIX, "LANTERN"), (pc.PROC_W, "WIDTH"), (pc.PROC_LAG, "LAG")):
        m = re.search(rf"constexpr \w+ {name} = ([0-9.]+)f?;", open(os.path.join(fw, "packages", "postcap.h")).read())
        if not m or not math.isclose(float(m.group(1)), k):
            problem(f"firmware postcap.h: {name} isn't the model's {k:g}")


# ================================================================= the wall wash
def wash_check():
    print("wall wash")
    ww = load_model("wall-wash", "wall_wash")
    src = page("wall-wash", "wash_planner.html")
    data = js_json(src, "PLAN")
    prelude = "\n".join([f"const PLAN = {json.dumps(data)};"] +
                        [js_function(src, f) for f in ("headPt", "headDir", "lightOrigin", "wallLux", "groundLux",
                                                       "cableLen", "washPlan")])
    cases = [(h, t, a, b, lmw, wh, cm, awg, hn, pn)
             for h, t, a in ((2400.0, -105.0, 200.0), (3000.0, -90.0, 160.0), (2000.0, -120.0, 230.0), (4500.0, -135.0, 120.0))
             for b, lmw, wh in ((0.8, 25.0, 3300.0), (0.3, 50.0, 2600.0), (1.0, 18.0, 5200.0))
             for cm, awg, hn, pn in ((None, 20, 100.0, 400.0), (6.0, 22, 0.0, 100.0), (1.0, 18, 250.0, 800.0))]
    progs = [f"{prelude}\nconst __result = washPlan({h}, {t}, {a}, {b}, {lmw}, {wh}, {'null' if cm is None else cm}, "
             f"{awg}, {hn}, {pn});" for h, t, a, b, lmw, wh, cm, awg, hn, pn in cases]
    for (h, t, a, b, lmw, wh, cm, awg, hn, pn), g in zip(cases, run_js(progs)):
        if g is None:
            continue
        py = ww.wash_plan(h, t, a, b, lmw, wh, cm, awg, hn, pn)
        compare(f"planner washPlan(), {h:g} mm up at {t:g}° on a {a:g} mm arm, {b:.0%}, a {wh:g} mm wall", py,
                {k: g.get(k) for k in py}, rel=1e-6)
    fw = os.path.join(ROOT, "firmware")
    fw_defaults("firmware wash.yaml", [os.path.join(fw, "packages", "wash.yaml"), os.path.join(fw, "wall-wash.yaml")],
                {"max_watts": ww.LED_W_CAP, "evening": ww.BRIGHT * 100,
                 "ring_leds": sum(n for n, _ri, _ro in ww.v2.RINGS)})


def main():
    for check in (parking, grow, closet, solar, workshop, hardscape, steps_check, well_check, paver_check, pond_check,
                  flood_check, cabinet_check, desk_check, hall_check, downlight_check, powerbox_check, torch_check,
                  postcap_check, wash_check, system_check):
        try:
            check()
        except Exception as e:                            # a page or a model changed shape: say so, carry on
            problem(f"{check.__name__}: the check itself failed: {type(e).__name__}: {e}")
    if PROBLEMS:
        print(f"{len(PROBLEMS)} difference(s).")
        sys.exit(1)
    print("All copies agree with the Python.")


if __name__ == "__main__":
    main()
