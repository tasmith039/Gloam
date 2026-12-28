"""
The firmware page: out/firmware.html. What each light's file and each package does, which packages each light picks,
and a builder that writes a light's file with your names, settings and network, and its secrets line.

It reads the YAML files in this folder and packages/: their opening comments, their substitutions and the packages
they include. So the page says what the files say: change a file, then rerun this.

Run (from this folder):   python3 firmware_page.py      ->  out/firmware.html
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
ROOT = os.path.dirname(HERE)

# The lights whose file doesn't name its project in its first comment.
PROJECT = {"spotlight.yaml": "spotlight-v1", "spotlight-border-router.yaml": "spotlight-v1",
           "spotlight-v2-bullets.yaml": "spotlight-v2",
           "spotlight-v2-presence.yaml": "spotlight-v2"}
SLEEPY = {"closet-light.yaml", "solar-stake.yaml", "workshop-light.yaml",    # end devices on a battery
          "flashlight.yaml", "blacklight.yaml", "cure-light.yaml"}


def header(lines):
    """The opening comment, as paragraphs."""
    paras, cur = [], []
    for line in lines:
        if not line.startswith("#"):
            break
        t = line[1:].strip()
        if not t:
            if cur:
                paras.append(" ".join(cur))
                cur = []
        else:
            cur.append(t)
    if cur:
        paras.append(" ".join(cur))
    return paras


def block(lines, name):
    """The lines of a top-level block."""
    out, inside = [], False
    for line in lines:
        if re.match(rf"^{name}:", line):
            inside = True
            continue
        if inside:
            if line.strip() and not line.startswith((" ", "#")):
                break
            out.append(line)
    return out


def substitutions(lines):
    subs = []
    for line in block(lines, "substitutions"):
        m = re.match(r"^\s{2}([a-z0-9_]+):\s*(.*?)\s*(?:#\s*(.*))?$", line)
        if m and not line.strip().startswith("#"):
            value = m.group(2).strip()
            if value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            subs.append({"key": m.group(1), "value": value, "note": (m.group(3) or "").strip()})
        elif subs and re.match(r"^\s+#\s*(.*)$", line) and len(line) - len(line.lstrip()) > 10:
            subs[-1]["note"] = (subs[-1]["note"] + " " + line.strip()[1:].strip()).strip()   # a note carried on
    return subs


def packages(lines):
    """The packages a light includes, in order, and the alternatives its comment offers."""
    out = []
    for line in block(lines, "packages"):
        for f in re.findall(r"packages/([a-z0-9_]+\.yaml)", line.split("#")[0]):
            alts = re.findall(r"packages/([a-z0-9_]+\.yaml)", line.split("#", 1)[1]) if "#" in line else []
            if f not in [p["file"] for p in out]:
                # included with vars (file: ...), its settings are the vars, not substitutions to add
                out.append({"file": f, "alts": alts, "vars": line.strip().startswith("file:")})
    return out


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def device(path):
    name = os.path.basename(path)
    text = read(path)
    lines = text.splitlines()
    about = header(lines)
    m = re.search(r"\(hardware/([a-z0-9-]+)\)", " ".join(about))
    project = m.group(1) if m else PROJECT.get(name)
    return {"file": name, "about": about, "subs": substitutions(lines), "packages": packages(lines), "text": text,
            "project": project, "sleepy": name in SLEEPY}


def package(path):
    name = os.path.basename(path)
    lines = read(path).splitlines()
    includes = re.findall(r"packages/([a-z0-9_]+\.h)", read(path))
    return {"file": name, "about": header(lines), "subs": substitutions(lines), "headers": includes}


def main():
    devices = [device(p) for p in sorted(glob.glob(os.path.join(HERE, "*.yaml")))
               if not os.path.basename(p).startswith("secrets")]
    pkgs = [package(p) for p in sorted(glob.glob(os.path.join(HERE, "packages", "*.yaml")))]
    names = {p["file"] for p in pkgs}
    for d in devices:
        for p in d["packages"]:
            for f in [p["file"]] + p["alts"]:
                if f not in names:
                    print(f"  CHECK: {d['file']} includes packages/{f}, which isn't there", file=sys.stderr)
        if d["project"] and not os.path.isdir(os.path.join(ROOT, "hardware", d["project"])):
            print(f"  CHECK: {d['file']} names hardware/{d['project']}, which isn't there", file=sys.stderr)
    readmes = {d["project"]: os.path.relpath(os.path.join(ROOT, "hardware", d["project"], "README.md"), OUT)
               for d in devices if d["project"]}
    data = {"devices": devices, "packages": pkgs, "readmes": readmes,
            "readme": os.path.relpath(os.path.join(HERE, "README.md"), OUT)}
    os.makedirs(OUT, exist_ok=True)
    page = read(os.path.join(HERE, "firmware_page_template.html"))
    page = page.replace("/*FIRMWARE_JSON*/null", json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    path = os.path.join(OUT, "firmware.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"  {len(devices)} lights, {len(pkgs)} packages; wrote {os.path.relpath(path, HERE)}", file=sys.stderr)


if __name__ == "__main__":
    main()
