"""
The pixel insert's circuit as a netlist: every part's pins, the net each is on, and the board hole it lands in.

It's built from the board layout in spotlight.py (PX_DIP_PINS, PX_LEADS, PX_AXIAL, PX_BELOW), the data the 3D model,
the fit check and the build guide use, and it checks that every pin's net matches what its hole carries on the board.
The parts off the board (the cable, the XIAO and the five pixels) are joined by the wires that come up through the
card. The schematic signal-path page (pixel_schematic_v1.ts) is checked against this file, and the board signal-path
page (pixel_signal_paths.py) uses its holes.

Refs follow the V1 schematic: U1 R-78E, U2 XIAO, U3 74HCT125, C1 470 uF, C2 0.1 uF, R1 330 ohm, F1, D1-D4, J1 the
cable, P1-P5 the pixels.

Run:   ../../.venv/bin/python pixel_netlist.py   ->  out/pixel_netlist.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spotlight as S  # noqa: E402
import pixel_board_guide as G  # noqa: E402

OUT = os.path.join(HERE, "out", "pixel_netlist.json")
NET_NAMES = {"CBL": "Cable +, before the fuse", "AC1": "Cable +, fused", "AC2": "Cable −", "12V": "+12 V", "GND": "Ground",
             "5V": "+5 V", "D0": "Pixel data, 3.3 V", "DATA": "Pixel data, 5 V", "DIN": "Pixel data, after R1"}


def netlist():
    pins = {}   # "U3.1A" -> (net, hole or None)

    def add(pin, net, hole=None):
        assert pin not in pins, f"{pin} twice"
        pins[pin] = (net, hole)

    for p, h in S.PX_DIP_HOLES.items():
        net, name = S.PX_DIP_PINS[p]
        add(f"U3.{name}", net, h)
    for name, h in zip(("VIN", "GND", "VOUT"), S.PX_REG_PINS):
        add(f"U1.{name}", {"VIN": "12V", "GND": "GND", "VOUT": "5V"}[name], h)
    add("C1.POS", "12V", "D9"); add("C1.NEG", "GND", "B7")
    add("C2.1", "5V", "D8"); add("C2.2", "GND", "D7")
    add("F1.IN", "CBL", S.PX_FUSE_HOLES[0]); add("F1.OUT", "AC1", S.PX_FUSE_HOLES[1])
    for ref, a, b, band in S.PX_AXIAL:
        if band:   # a diode: the band end is the cathode
            add(f"{ref}.K", S.PX_AXIAL_NETS[band], band)
            other = a if band == b else b
            add(f"{ref}.A", S.PX_AXIAL_NETS[other], other)
        else:
            add(f"{ref}.1", S.PX_AXIAL_NETS[a], a); add(f"{ref}.2", S.PX_AXIAL_NETS[b], b)
    below = {what: (net, h) for net, h, what in S.PX_BELOW}
    for pin, what in (("J1.POS", "cable +"), ("J1.NEG", "cable -"), ("U2.5V", "XIAO 5V"), ("U2.GND", "XIAO GND"),
                      ("U2.D0", "XIAO D0"), ("P1.V12", "pixel +12 V"), ("P1.GND", "pixel ground"), ("P1.DIN", "pixel data")):
        net, h = below[what]
        add(pin, net, h)
    # the string: each pixel's DOUT to the next one's DIN, and its 12 V and ground from the string's own wires
    for i in range(2, 6):
        add(f"P{i}.V12", "12V"); add(f"P{i}.GND", "GND")
        add(f"P{i - 1}.DOUT", f"CHAIN{i - 1}"); add(f"P{i}.DIN", f"CHAIN{i - 1}")

    # every pin on the board must be in a hole that carries its net
    used = G.uses()
    for pin, (net, h) in pins.items():
        if h is not None:
            assert h in used, f"{pin}: hole {h} isn't used on the board"
            assert used[h][0] == net, f"{pin}: on {net}, but hole {h} carries {used[h][0]}"
    return pins


def main():
    pins = netlist()
    nets = {}
    for pin, (net, _) in pins.items():
        nets.setdefault(net, []).append(pin)
    names = dict(NET_NAMES, **{f"CHAIN{i}": f"Pixel data, P{i} to P{i + 1}" for i in range(1, 5)})
    doc = {
        "nets": [{"key": k, "name": names[k], "ports": sorted(v)} for k, v in nets.items()],
        "holes": {pin: h for pin, (_, h) in pins.items() if h},
    }
    with open(OUT, "w") as fh:
        json.dump(doc, fh, indent=1)
    print(f"{os.path.relpath(OUT, HERE)}: {len(pins)} pins in {len(nets)} nets, all matching the board's holes")


if __name__ == "__main__":
    main()
