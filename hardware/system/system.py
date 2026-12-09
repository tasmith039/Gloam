"""
The whole yard: the 12 V supply, its runs of landscape cable, the lights on them, and the Thread mesh they make.

It writes out/system_planner.html, a planner page: lay out your runs and lights, and it works out the volts at each
light, the power, the supply, a fuse for each run, and how the lights make a Thread mesh. The page re-does
run_plan() and yard_plan() in JavaScript; tools/check_parity.py checks the two agree.

The lights' draw comes from the firmware's power caps (max_watts in firmware/packages/pixel.yaml, rgbw.yaml and
firmware/spotlight-v2-bullets.yaml) plus the control board, the step board or MR16 at full for the step, paver, pond
and well lights, and from the projects' own planners for the lights with a supply of their own. They're the most each light can draw, so the sums are the worst case.

Run:   ../../.venv/bin/python system.py       ->  out/system_planner.html
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

SUPPLY_V = 12.0
BOARD_W = 1.0                     # a control board and its XIAO, on Thread
BOX_W = 1.3                       # the power box: V2's board as the border router, on Wi-Fi and Thread, and its meters
STEP_W = SUPPLY_V * (3 * 18.5 + 3.5) / 1000     # one step board full on (hardware/step-light)
MR16_W = 5.0                      # the well light's lamp (hardware/well-light)
FLOOD_W = 2 * 3.0 + 0.5           # the motion flood's two 3 W MR16s and its PIR and radar (hardware/flood-light)
POSTCAP_W = 5 * 0.6               # a post cap's five bullets at full white (hardware/post-cap)

# Landscape cable: each core's resistance, and the usual limit on what one run of it carries.
AWG = {
    "16": {"ohm": 0.0132, "max_w": 150.0, "label": "16/2 landscape cable"},
    "14": {"ohm": 0.0083, "max_w": 200.0, "label": "14/2 landscape cable"},
    "12": {"ohm": 0.0052, "max_w": 250.0, "label": "12/2 landscape cable"},
    "10": {"ohm": 0.0033, "max_w": 300.0, "label": "10/2 landscape cable"},
}
SUPPLIES = [("Mean Well LPV-35-12", 36.0), ("Mean Well LPV-60-12", 60.0), ("Mean Well LPV-100-12", 102.0),
            ("Mean Well LPV-150-12", 120.0), ("Mean Well HLG-185H-12", 156.0), ("Mean Well HLG-240H-12", 192.0)]
FUSES = [1.0, 2.0, 3.0, 4.0, 5.0, 7.5, 10.0, 15.0, 20.0, 25.0, 30.0]    # blade fuses, amps
FUSE_MARGIN = 1.25                # a fuse at least this much over the run's current
LOAD_MAX = 0.8                    # load a supply to 80 % at most
DROP_WARN = 0.10                  # more than 10 % lost on a run dims its far lights
V_MIN = 9.0                       # under this the bullets go dim and a board may brown out
MAX_ROUTERS = 32                  # Thread keeps 32 routers at once; the rest wait as end devices

# The lights that go on the yard's run. each_w is a light (or for the step light, a step); fixed_w is once per stop.
# routers: Thread routers a stop adds, per light or once. A chain is a box with one board feeding a string of step
# boards: it branches off the run once, however many it has.
LIGHTS = {
    "v1_pixel": {"name": "Spotlight V1, pixels", "project": "spotlight-v1", "chain": False, "unit": "light", "each_w": 2.0 + BOARD_W,
                 "fixed_w": 0.0, "routers_each": 1, "routers_fixed": 0, "spot": True,
                 "why": "five bullets capped at 2 W (pixel.yaml), and the board"},
    "v1_rgbw": {"name": "Spotlight V1, RGBW ring", "project": "spotlight-v1", "chain": False, "unit": "light", "each_w": 2.0 + BOARD_W,
                "fixed_w": 0.0, "routers_each": 1, "routers_fixed": 0, "spot": True,
                "why": "the ring capped at 2 W (rgbw.yaml), and the board"},
    "v1_ww": {"name": "Spotlight V1, warm-white ring", "project": "spotlight-v1", "chain": False, "unit": "light", "each_w": 2.0 + BOARD_W,
              "fixed_w": 0.0, "routers_each": 1, "routers_fixed": 0, "spot": True,
              "why": "a ring set to 2 W (ww.yaml), and the board"},
    "v1_mr16": {"name": "Spotlight V1, MR16 bulb", "project": "spotlight-v1", "chain": False, "unit": "light", "each_w": 5.0,
                "fixed_w": 0.0, "routers_each": 0, "routers_fixed": 0, "spot": False,
                "why": "a 5 W bulb, on whenever the run is; no board, so not on the mesh"},
    "v2_bullets": {"name": "Spotlight V2, bullets", "project": "spotlight-v2", "chain": False, "unit": "light", "each_w": 2.0 + BOARD_W,
                   "fixed_w": 0.0, "routers_each": 1, "routers_fixed": 0, "spot": True,
                   "why": "seven bullets capped at 2 W (spotlight-v2-bullets.yaml), and the board"},
    "v2_rings": {"name": "Spotlight V2, rings", "project": "spotlight-v2", "chain": False, "unit": "light", "each_w": 6.0 + BOARD_W,
                 "fixed_w": 0.0, "routers_each": 1, "routers_fixed": 0, "spot": True,
                 "why": "five rings capped at 1.2 A at 5 V (the board's README), and the board"},
    "step": {"name": "Step light", "project": "step-light", "chain": True, "unit": "step", "each_w": STEP_W, "fixed_w": BOARD_W,
             "routers_each": 0, "routers_fixed": 1, "spot": False,
             "why": "each step board full on, and the V2 board in the box"},
    "well": {"name": "Well light", "project": "well-light", "chain": False, "unit": "light", "each_w": MR16_W + BOARD_W,
             "fixed_w": 0.0, "routers_each": 1, "routers_fixed": 0, "spot": False,
             "why": "a 5 W MR16 at full, and the board in its can"},
    "paver": {"name": "Paver lights", "project": "paver-light", "chain": True, "unit": "light", "each_w": STEP_W,
              "fixed_w": BOARD_W, "routers_each": 0, "routers_fixed": 1, "spot": False,
              "why": "each brick's step board full on, and the V2 board in the box"},
    "pond": {"name": "Pond lights", "project": "pond-light", "chain": True, "unit": "light", "each_w": STEP_W,
             "fixed_w": BOARD_W, "routers_each": 0, "routers_fixed": 1, "spot": False,
             "why": "each light's step board full on, and the V2 board in the box"},
    "flood": {"name": "Motion flood", "project": "flood-light", "chain": False, "unit": "light", "each_w": FLOOD_W + BOARD_W,
              "fixed_w": 0.0, "routers_each": 1, "routers_fixed": 0, "spot": False,
              "why": "two 3 W MR16s full on, the PIR and the radar, and the board in its box"},
    "moon": {"name": "Tree downlight", "project": "tree-downlight", "chain": False, "unit": "light", "each_w": 6.0 + BOARD_W,
             "fixed_w": 0.0, "routers_each": 1, "routers_fixed": 0, "spot": False,
             "why": "the ring capped at 6 W (moonlight.yaml), and the board in its head"},
    "postcap": {"name": "Post caps", "project": "post-cap", "chain": True, "unit": "post", "each_w": POSTCAP_W,
                "fixed_w": BOARD_W, "routers_each": 0, "routers_fixed": 1, "spot": False,
                "why": "each cap's five bullets at full white (postcap.yaml), and the V2 board in the eave lights' box"},
    "wash": {"name": "Wall wash", "project": "wall-wash", "chain": False, "unit": "light", "each_w": 6.0 + BOARD_W,
             "fixed_w": 0.0, "routers_each": 1, "routers_fixed": 0, "spot": False,
             "why": "the rings capped at 6 W (wash.yaml), and the board in the eave lights' box"},
}

# Lights with a supply of their own, on the mesh: their most at full, from their own planners.
OWN = {
    "eave": {"name": "Eave lights", "project": "eave-lights", "w": 80.0 + BOARD_W,
             "why": "81 bullets capped at 80 W on an LPV-100-12 (eave-lights.yaml)"},
    "numbers": {"name": "Lit house numbers", "project": "house-numbers", "w": 27.0 + BOARD_W,
                "why": "capped at 27 W on an LPV-35-12 (house-numbers.yaml)"},
    "hardscape": {"name": "Hardscape light", "project": "hardscape-light", "w": 33.5,
                  "why": "two zones of strip at full on an LPV-60-12 (its wall planner)"},
    "grow": {"name": "Grow light shelf", "project": "grow-shelf", "w": 0.0, "indoors": True,
             "why": "indoors, on its own supply"},
    "parking": {"name": "Garage parking guide", "project": "parking-guide", "w": 0.0, "indoors": True,
                "why": "in the garage, on a 12 V plug-in supply"},
    "cabinet": {"name": "Under-cabinet light", "project": "cabinet-light", "w": 0.0, "indoors": True,
                "why": "in the kitchen, on a 12 V plug-in supply"},
    "desk": {"name": "Desk lamp", "project": "desk-lamp", "w": 0.0, "indoors": True,
             "why": "on a desk, on a 24 V plug-in supply"},
    "hall": {"name": "Hall light", "project": "hall-light", "w": 0.0, "indoors": True,
             "why": "in a hall, on a 12 V plug-in supply"},
    "canless": {"name": "Can-less downlight, swapped", "project": "canless-retrofit", "w": 0.0, "indoors": True,
                "why": "a XIAO in its driver, on the mains; the reflashed Tuya ones are on Wi-Fi, not the mesh"},
}

# Lights on batteries: sleepy end devices, which need a router (or the border router) in reach.
SLEEPY = {
    "stake": {"name": "Solar path stake", "project": "solar-stake", "why": "a panel and one 18650"},
    "closet": {"name": "Closet light", "project": "closet-light", "why": "one 18650, indoors"},
    "workshop": {"name": "Portable workshop light", "project": "workshop-light", "why": "a 3S pack; it travels"},
    "torch": {"name": "Flashlight", "project": "flashlight", "why": "one 18650; white, a black light or a cure light"},
}

BORDER = {"spotlight": "A spotlight on the run (spotlight-border-router.yaml)",
          "powerbox": "The power box, by the supply (power-box.yaml)",
          "ha": "Home Assistant's own (a ZBT-2 or another Thread radio)"}

# The yard in the model: a front bed of spotlights, and a run past the deck stair to the back.
YARD = {
    "supply": 1,
    "border": "spotlight",
    "runs": [
        {"name": "Front beds", "awg": "14", "stops": [
            {"m": 6.0, "light": "v1_pixel", "n": 1}, {"m": 4.0, "light": "v2_bullets", "n": 2},
            {"m": 7.0, "light": "v2_bullets", "n": 1}, {"m": 5.0, "light": "v1_mr16", "n": 2}]},
        {"name": "Deck and back", "awg": "16", "stops": [
            {"m": 12.0, "light": "step", "n": 5}, {"m": 9.0, "light": "v1_ww", "n": 2},
            {"m": 14.0, "light": "v2_rings", "n": 1}]},
    ],
    "own": {"eave": 1, "numbers": 1, "hardscape": 0, "grow": 1, "parking": 1},
    "sleepy": {"stake": 4, "closet": 1, "workshop": 1},
}


# ================================================================= the sums
def stop_w(stop):
    L = LIGHTS[stop["light"]]
    n = max(0, int(stop["n"]))
    return n * L["each_w"] + (L["fixed_w"] if n > 0 else 0.0)


def stop_routers(stop):
    L = LIGHTS[stop["light"]]
    n = max(0, int(stop["n"]))
    return n * L["routers_each"] + (L["routers_fixed"] if n > 0 else 0)


def stop_tees(stop):
    """Lights that each branch off the run: a chain is one branch, however long."""
    L = LIGHTS[stop["light"]]
    n = max(0, int(stop["n"]))
    return (1 if n > 0 else 0) if L["chain"] else n


def pick_fuse(amps):
    for f in FUSES:
        if f >= amps * FUSE_MARGIN:
            return f
    return None


def run_plan(run):
    """One run of cable from the supply, its stops in order. Each light draws its watts at 12 V; each length of cable
    loses the current of every light past it, there and back."""
    cable = AWG[run["awg"]]
    stops = run["stops"]
    ws = [stop_w(s) for s in stops]
    amps = [w / SUPPLY_V for w in ws]
    v, out, length = SUPPLY_V, [], 0.0
    for i, s in enumerate(stops):
        seg_a = sum(amps[i:])
        v -= 2 * cable["ohm"] * s["m"] * seg_a
        length += s["m"]
        out.append({"w": ws[i], "a": amps[i], "v": v, "drop": (SUPPLY_V - v) / SUPPLY_V, "at_m": length})
    watts = sum(ws)
    total_a = watts / SUPPLY_V
    v_min = out[-1]["v"] if out else SUPPLY_V
    fuse = pick_fuse(total_a)
    tees = sum(stop_tees(s) for s in stops)
    return {
        "stops": out, "watts": watts, "amps": total_a, "length": length, "v_min": v_min,
        "drop": (SUPPLY_V - v_min) / SUPPLY_V, "drop_ok": (SUPPLY_V - v_min) / SUPPLY_V <= DROP_WARN,
        "v_ok": v_min >= V_MIN, "wire_ok": watts <= cable["max_w"], "fuse": fuse,
        "fuse_ok": fuse is not None and fuse * SUPPLY_V <= cable["max_w"] * FUSE_MARGIN,
        "tees": max(0, tees - 1), "routers": sum(stop_routers(s) for s in stops),
    }


def yard_plan(yard=None):
    yard = YARD if yard is None else yard
    runs = [run_plan(r) for r in yard["runs"]]
    run_w = sum(r["watts"] for r in runs)
    box_w = BOX_W if yard["border"] == "powerbox" else 0.0     # the power box runs off the supply, before the runs
    supply_name, supply_w = SUPPLIES[yard["supply"]]
    load = (run_w + box_w) / supply_w
    suggest = None
    for i, (_, w) in enumerate(SUPPLIES):
        if run_w + box_w <= w * LOAD_MAX:
            suggest = i
            break
    own_w = sum(OWN[k]["w"] * n for k, n in yard["own"].items())
    own_n = sum(n for n in yard["own"].values())
    sleepy = sum(yard["sleepy"].values())
    run_routers = sum(r["routers"] for r in runs)
    routers = run_routers + own_n
    spots = sum(s["n"] for r in yard["runs"] for s in r["stops"] if LIGHTS[s["light"]]["spot"])
    own_br = yard["border"] in ("ha", "powerbox")                # a border router that isn't one of the lights
    border_ok = own_br or spots > 0
    cable = {}
    for r, p in zip(yard["runs"], runs):
        cable[r["awg"]] = cable.get(r["awg"], 0.0) + p["length"]
    return {
        "runs": runs, "run_w": run_w, "supply": supply_name, "supply_w": supply_w, "load": load,
        "supply_ok": load <= LOAD_MAX, "suggest": suggest, "box_w": box_w, "own_w": own_w,
        "all_w": run_w + box_w + own_w,
        "routers": routers, "run_routers": run_routers, "sleepy": sleepy, "routers_ok": routers <= MAX_ROUTERS,
        "border_ok": border_ok, "parents_ok": sleepy == 0 or routers > 0 or own_br,
        "tees": sum(p["tees"] for p in runs), "cable": cable,
        "ok": all(p["v_ok"] and p["wire_ok"] and p["fuse_ok"] for p in runs) and load <= LOAD_MAX and border_ok,
    }


# ================================================================= the page
def write_planner(path):
    data = {"supply_v": SUPPLY_V, "board_w": BOARD_W, "awg": AWG, "supplies": [{"name": n, "w": w} for n, w in SUPPLIES],
            "fuses": FUSES, "fuse_margin": FUSE_MARGIN, "load_max": LOAD_MAX, "drop_warn": DROP_WARN, "v_min": V_MIN,
            "max_routers": MAX_ROUTERS, "box_w": BOX_W, "lights": LIGHTS, "own": OWN, "sleepy": SLEEPY, "border": BORDER,
            "yard": YARD}
    with open(os.path.join(HERE, "system_planner_template.html"), encoding="utf-8") as fh:
        page = fh.read()
    page = page.replace("/*PLANNER_JSON*/null", json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"  wrote {os.path.relpath(path, HERE)}", file=sys.stderr)


def checks():
    bad = []
    p = yard_plan()
    for r, rp in zip(YARD["runs"], p["runs"]):
        if not rp["v_ok"]:
            bad.append(f"{r['name']}: {rp['v_min']:.2f} V at its far end, under {V_MIN:g} V")
        if not rp["wire_ok"]:
            bad.append(f"{r['name']}: {rp['watts']:.0f} W, over {AWG[r['awg']]['max_w']:.0f} W for {r['awg']} AWG")
        if not rp["fuse_ok"]:
            bad.append(f"{r['name']}: no fuse fits")
    if not p["supply_ok"]:
        bad.append(f"supply: {p['load']:.0%} loaded")
    if not p["border_ok"]:
        bad.append("mesh: a spotlight is to be the border router, but there's none on the runs")
    for k, L in LIGHTS.items():
        if not os.path.isdir(os.path.join(HERE, "..", L["project"])):
            bad.append(f"{k}: no project folder {L['project']}")
    return bad


def main():
    os.makedirs(OUT, exist_ok=True)
    for b in checks():
        print("  CHECK:", b, file=sys.stderr)
    if "--quick" in sys.argv:
        return
    p = yard_plan()
    for r, rp in zip(YARD["runs"], p["runs"]):
        print(f"  {r['name']}: {rp['watts']:.1f} W, {rp['amps']:.2f} A on {r['awg']} AWG, {rp['length']:.0f} m, "
              f"{rp['v_min']:.2f} V at the end ({rp['drop']:.1%} lost), a {rp['fuse']:g} A fuse", file=sys.stderr)
    print(f"  the supply: {p['run_w']:.1f} W on a {p['supply']} ({p['load']:.0%}); {p['own_w']:.0f} W more on their own "
          f"supplies; {p['routers']} routers and {p['sleepy']} sleepy lights on the mesh; {p['tees']} tee pods",
          file=sys.stderr)
    write_planner(os.path.join(OUT, "system_planner.html"))


if __name__ == "__main__":
    main()
