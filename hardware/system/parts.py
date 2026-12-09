"""
Every light's parts in one place: out/parts.html, a page per light (parts.html#step-light) with its printed parts,
what to buy, a rough total, a CSV to download, and the distributors' upload files where a light has them.

It reads each project's generated out/bom.md, so it lists what that project's own BOM lists: regenerate a project,
then rerun this. DigiKey's and Mouser's BOM tools take the CSVs in spotlight-v1/out and board-v2/out as carts; the
other lights' parts come from hardware stores and online shops, so their lists say where, not a part number.

Run:   ../../.venv/bin/python parts.py       ->  out/parts.html
"""
import glob
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")

# In the hub's order. "board": the light is built on the V2 control board, which has its own BOM and carts.
PROJECTS = [
    ("spotlight-v1", "Spotlight V1", False),
    ("spotlight-v2", "Spotlight V2", True),
    ("eave-lights", "Eave lights", True),
    ("house-numbers", "Lit house numbers", True),
    ("grow-shelf", "Grow light shelf", True),
    ("closet-light", "Closet light", False),
    ("parking-guide", "Garage parking guide", True),
    ("solar-stake", "Solar path stake", False),
    ("workshop-light", "Portable workshop light", False),
    ("hardscape-light", "Hardscape light", True),
    ("step-light", "Step light", True),
    ("well-light", "Well light", True),
    ("paver-light", "Paver light", True),
    ("pond-light", "Pond light", True),
    ("flood-light", "Motion flood", True),
    ("tree-downlight", "Tree downlight", True),
    ("post-cap", "Post cap light", True),
    ("wall-wash", "Wall wash", True),
    ("power-box", "Power box", True),
    ("cabinet-light", "Under-cabinet light", True),
    ("desk-lamp", "Desk lamp", False),
    ("hall-light", "Hall light", True),
    ("flashlight", "Flashlight", False),
    ("canless-retrofit", "Can-less retrofit", False),
]

V1_CARTS = {"pixel": "the pixels", "rgbw": "the RGBW ring", "ww": "the warm-white ring", "mr16": "the MR16 bulb",
            "tee": "a tee pod", "2pixel_1rgbw": "two pixel lights and an RGBW ring"}
PICK_ONE = {"spotlight-v1"}         # its BOM's sections are versions of the light: you build one of them

BOARD_CARTS = [("bom-1-bullets", "One board, the bullets build"), ("bom-1-rings", "One board, the rings build"),
               ("bom-2-bullets-1-rings", "Three boards: two bullets builds and one rings")]


def inline(text):
    """The little markdown the BOMs use: `code`, **bold** and [links](url)."""
    t = html.escape(text, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    return t


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_md(path):
    """A bom.md as {title, intro, sections: [{title, blocks: [{p} or {table: {head, rows, right}}]}]}."""
    lines = open(path, encoding="utf-8").read().splitlines()
    doc = {"title": "", "intro": [], "sections": []}
    cur, para, i = None, [], 0

    def flush():
        if para:
            text = inline(" ".join(para))
            (cur["blocks"].append({"p": text}) if cur else doc["intro"].append(text))
            para.clear()

    while i < len(lines):
        line = lines[i]
        if line.startswith("# "):
            doc["title"] = line[2:].strip()
        elif line.startswith("## "):
            flush()
            cur = {"title": line[3:].strip(), "blocks": []}
            doc["sections"].append(cur)
        elif line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1]):
            flush()
            head = cells(line)
            right = [c.endswith(":") for c in cells(lines[i + 1])]
            rows = []
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([inline(c) for c in cells(lines[i])])
                i += 1
            block = {"table": {"head": head, "rows": rows, "right": right}}
            if cur is None:
                cur = {"title": "", "blocks": []}
                doc["sections"].append(cur)
            cur["blocks"].append(block)
            continue
        elif line.startswith("|") and cur and cur["blocks"] and "table" in cur["blocks"][-1] \
                and len(cells(line)) == len(cur["blocks"][-1]["table"]["head"]):
            flush()                                     # a row set apart from its table, as the house numbers' power
            cur["blocks"][-1]["table"]["rows"].append([inline(c) for c in cells(line)])
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
        i += 1
    flush()
    return doc


def rel(path):
    return os.path.relpath(path, OUT).replace(os.sep, "/")


def project_data(key, name, board):
    d = os.path.join(HW, key)
    md = os.path.join(d, "out", "bom.md")
    entry = {"key": key, "name": name, "readme": rel(os.path.join(d, "README.md")), "board": board, "carts": [],
             "pick_one": key in PICK_ONE}
    if os.path.exists(md):
        entry["bom"] = parse_md(md)
        entry["source"] = f"hardware/{key}/out/bom.md"
    else:
        entry["bom"] = None
    for f in sorted(glob.glob(os.path.join(d, "out", "digikey_*.csv"))):
        stem = os.path.basename(f)[len("digikey_"):-4]
        entry["carts"].append({"label": f"DigiKey: {V1_CARTS.get(stem, stem.replace('_', ', '))}", "href": rel(f)})
    return entry


def board_carts():
    out = []
    for stem, label in BOARD_CARTS:
        for shop in ("digikey", "mouser"):
            f = os.path.join(HW, "board-v2", "out", f"{stem}-{shop}.csv")
            if os.path.exists(f):
                out.append({"label": f"{label}: {'DigiKey' if shop == 'digikey' else 'Mouser'}", "href": rel(f)})
    return out


def write_page(path):
    data = {"projects": [project_data(*p) for p in PROJECTS], "board_carts": board_carts(),
            "board_readme": rel(os.path.join(HW, "board-v2", "README.md"))}
    missing = [p["key"] for p in data["projects"] if p["bom"] is None and p["key"] != "spotlight-v2"]
    for k in missing:
        print(f"  CHECK: {k} has no out/bom.md: regenerate it", file=sys.stderr)
    with open(os.path.join(HERE, "parts_template.html"), encoding="utf-8") as fh:
        page = fh.read()
    page = page.replace("/*PARTS_JSON*/null", json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page)
    n = sum(len(b["table"]["rows"]) for p in data["projects"] if p["bom"] for s in p["bom"]["sections"]
            for b in s["blocks"] if "table" in b)
    print(f"  {len(data['projects'])} lights, {n} lines; wrote {os.path.relpath(path, HERE)}", file=sys.stderr)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write_page(os.path.join(OUT, "parts.html"))
