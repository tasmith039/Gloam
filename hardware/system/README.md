# The whole system

Two pages that cover the whole yard rather than one light: a planner for the 12 V supply, its runs and the Thread
mesh, and every light's parts in one place. The [firmware page](../../firmware/out/firmware.html), from
`firmware/firmware_page.py`, goes with them.

**Status:** written 2026-12-08. The planner's sums are worked out, not measured on a real run. Nothing here has been
rain-tested.

## Pages

| Page | What it's for | File |
| --- | --- | --- |
| [System planner](out/system_planner.html) | Lay out your supply, its runs of landscape cable and the lights on them, and the lights with supplies or batteries of their own. It gives the volts at every light, each run's draw and fuse, the supply's load, the tee pods and cable to buy, and a picture of the Thread mesh: the border router, the routers and the sleepy battery lights. | `out/system_planner.html` |
| [Parts lists](out/parts.html) | A page per light (`parts.html#step-light`): its printed parts and what to buy, a rough total with a "how many" for each section, a CSV to download, and the DigiKey and Mouser upload files where the light has them. | `out/parts.html` |

## The planner's sums

- **Each light's draw** is its most: the firmware's power cap (`max_watts`) plus its control board, about 1 W. Five
  V1 bullets, an RGBW ring or seven V2 bullets are 3 W each; V2's rings 7 W; an MR16 5 W; a well light 6 W; a motion
  flood 7.5 W (two 3 W MR16s, its sensors and the board); a step light 1 W plus 0.7 W a step, and the paver and pond
  lights the same a light. The step, paver and pond lights each
  branch off the run once, at their box. The eave lights (81 W), house numbers (28 W) and hardscape light (33.5 W)
  have supplies of their own.
- **The volts.** A light draws its watts at 12 V. Each length of cable carries the current of every light past it,
  there and back. Landscape lighting's rule of thumb is to lose no more than 10 % on a run; under 9 V the bullets dim
  and a board's regulator may drop out.
- **The cable.** 16, 14, 12 or 10 AWG landscape cable, at 0.0132, 0.0083, 0.0052 and 0.0033 Ω a metre a core, and
  the usual limits of 150, 200, 250 and 300 W a run.
- **The fuse** for each run is the next blade fuse at least 25 % over its current, and no bigger than the cable takes.
- **The supply** should run at 80 % of its rating or less: Mean Well's LPV and HLG 12 V supplies, 36 to 192 W.
- **The mesh.** Every light with a board and a supply is a Thread router; battery lights are sleepy end devices that
  talk through a router. Thread keeps 32 routers at once.

At the default yard (two runs, ten lights on an LPV-60-12): 39.5 W on the run, 66 % of the supply, 11.06 V at the
far end of the worst run (7.8 % lost), and 12 routers with 6 sleepy lights.

The planner re-does `run_plan()` and `yard_plan()` in JavaScript; `tools/check_parity.py` checks the two agree, and
that the lights' draw matches the firmware's caps.

## Running it

```bash
../../.venv/bin/python system.py          # the planner
../../.venv/bin/python system.py --quick  # its checks only
../../.venv/bin/python parts.py           # the parts lists, from every project's out/bom.md
```

`parts.py` reads what the projects have generated, so run it after any project's BOM changes.

## Files

| File | What it is |
| --- | --- |
| `system.py` | The lights' draw, the cable, the supplies, the default yard, the sums, and the planner page. |
| `system_planner_template.html` | The planner's HTML and its JavaScript copy of the sums. |
| `parts.py` | Reads each project's `out/bom.md` and finds its cart files, and writes the parts page. |
| `parts_template.html` | The parts page's HTML. |
| `out/` | The two pages. |

## Still to decide

- **Measured draw.** The figures are the firmware's caps; a real light at a real brightness draws less. Once a few
  are built, measured figures would make the supply smaller.
- **Branches.** A run here is a line of stops. A tee pod can start a branch, which the planner treats as its own run
  from the supply; a branch partway along would drop less than that.
