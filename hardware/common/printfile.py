"""Print files for every Gloam model: pack parts onto as few build plates as fit, and write a Bambu Studio project
(one plate per sheet, with the project's printer, filament and process settings), or plain 3MF sheets for any slicer.

    import printfile as M
    M.write_3mf("out/parts.3mf", [("Lid", lid_manifold), ("Body", body, M.WATERTIGHT)])

BED is a Bambu Lab P2S's usable bed (256 x 256 less a margin). For another printer, pass bed= to write_3mf and
point BAMBU_CONFIG (or the config= argument) at your own project settings, or write plain 3MFs with bambu=False.
"""
import datetime
import json
import math
import os
import zipfile
from xml.sax.saxutils import escape

import numpy as np
from manifold3d import set_circular_segments

set_circular_segments(48)   # circles made without a segment count, from here on: the models' print files assume it

HERE = os.path.dirname(os.path.abspath(__file__))


def mesh_arrays(m):
    mesh = m.to_mesh()
    return (np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3],
            np.asarray(mesh.tri_verts, dtype=np.int64))


def write_stl(path, m):
    assert m.status().name == "NoError", (path, m.status())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    v, f = mesh_arrays(m)
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri
    with open(path, "wb") as fh:
        fh.write(b"gloam".ljust(80, b" "))
        fh.write(np.uint32(len(f)).tobytes())
        fh.write(rec.tobytes())


BED = 250.0   # usable bed: Bambu P2S is 256 x 256 (use 170 for an A1 mini)


def _pack(sizes, bed, gap):
    """Guillotine bin packing (best area fit, largest parts first, parts may turn 90 deg).
    sizes: list of (w, h). Returns [(sheet, x, y, turned)] per part."""
    order = sorted(range(len(sizes)), key=lambda k: -sizes[k][0] * sizes[k][1])
    sheets, out = [], [None] * len(sizes)   # sheets: list of free-rect lists
    for k in order:
        best = None
        for turned in (False, True):
            w, h = sizes[k][0] + gap, sizes[k][1] + gap
            if turned:
                w, h = h, w
            for si, free in enumerate(sheets):
                for fi, (fx, fy, fw, fh) in enumerate(free):
                    if w <= fw and h <= fh and (best is None or fw * fh < best[0]):
                        best = (fw * fh, si, fi, turned, w, h)
        if best is None:
            sheets.append([(gap, gap, bed - gap, bed - gap)])
            w, h = sizes[k][0] + gap, sizes[k][1] + gap
            turned = w > bed - gap   # a long part may only fit turned
            if turned:
                w, h = h, w
            best = (0, len(sheets) - 1, 0, turned, w, h)
        _, si, fi, turned, w, h = best
        fx, fy, fw, fh = sheets[si].pop(fi)
        out[k] = (si, fx, fy, turned)
        # split the leftover along the shorter side
        if fw - w > fh - h:
            sheets[si] += [(fx + w, fy, fw - w, fh), (fx, fy + h, w, fh - h)]
        else:
            sheets[si] += [(fx, fy + h, fw, fh - h), (fx + w, fy, fw - w, h)]
    return out, len(sheets)


# Bambu Studio project files: without them Studio warns "invalid config, load geometry
# data only" and cannot hold more than one build plate per file.
BAMBU_CONFIG = os.path.join(HERE, "bambu_p2s_petg.config")   # P2S, 0.4 nozzle, Bambu PETG, 0.20 mm Standard
BAMBU_APP = "BambuStudio-02.08.02.61"
PLATE_PITCH = 256 * 1.2     # Studio lays build plates out on a grid this far apart
WATERTIGHT = {"wall_loops": "4", "top_shell_layers": "5", "bottom_shell_layers": "5"}


def write_3mf(path, objects, bed=BED, gap=6.0, bambu=True):
    """objects: list of (name, manifold) or (name, manifold, {setting: value}) - the dict holds
    per-object slicer overrides such as WATERTIGHT. Parts are packed onto as few build plates
    as possible. bambu=True writes one Bambu Studio project with a plate per sheet; bambu=False
    writes plain geometry, extra sheets going to path_2.3mf ... Returns the number of plates."""
    meshes = []
    for name, m, *ov in objects:
        v, f = mesh_arrays(m)
        meshes.append((name, v - v.min(0), f, ov[0] if ov else {}))
    sizes = [(v[:, 0].max(), v[:, 1].max()) for _, v, _, _ in meshes]
    # tighten the gap between parts (down to 4 mm) if that saves a whole build plate
    spots, n = min((_pack(sizes, bed, g) for g in (gap, gap - 1, gap - 2)), key=lambda r: r[1])
    for k, (_, _, _, turned) in enumerate(spots):
        if turned:   # rotate 90 deg about Z, back to positive coordinates
            name, v, f, ov = meshes[k]
            v = np.c_[v[:, 1], -v[:, 0], v[:, 2]]
            meshes[k] = (name, v - v.min(0), f, ov)
    if bambu:
        _write_bambu_3mf(path, [(meshes[k], spots[k][:3]) for k in range(len(meshes))], n)
        return n

    for si in range(n):
        out = path if n == 1 else path.replace(".3mf", f"_{si + 1}.3mf")
        _write_3mf_sheet(out, [(meshes[k][:3], (x, y)) for k, (sj, x, y, _t) in enumerate(spots) if sj == si])
    return n


def _xml_mesh(v, f):
    vs = "".join(f'<vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in v)
    ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in f)
    return f"<mesh><vertices>{vs}</vertices><triangles>{ts}</triangles></mesh>"


_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
    '<Default Extension="png" ContentType="image/png"/><Default Extension="gcode" ContentType="text/x.gcode"/></Types>')
_REL = '<Relationship Target="{}" Id="rel-{}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
_RELS = ('<?xml version="1.0" encoding="UTF-8"?>'
         '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{}</Relationships>')
_NS = ('unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
       'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
       'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')


def _write_3mf_sheet(path, placed):
    """Plain 3MF (geometry only): placed = [((name, v, f), (x, y))]."""
    res, items = [], []
    for i, ((name, v, f), (px, py)) in enumerate(placed, start=1):
        res.append(f'<object id="{i}" name="{escape(name)}" type="model">{_xml_mesh(v, f)}</object>')
        items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {px:.2f} {py:.2f} 0"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(res)}</resources><build>{"".join(items)}</build></model>')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _CONTENT_TYPES)
        z.writestr("_rels/.rels", _RELS.format(_REL.format("/3D/3dmodel.model", 1)))
        z.writestr("3D/3dmodel.model", model)


def _write_bambu_3mf(path, placed, n_plates, config=None, plate_names=None):
    """Bambu Studio project: placed = [((name, v, f, overrides), (plate, x, y))], v already >= 0.
    Same layout Studio itself saves: one mesh file per object, plates in model_settings.config.
    config: project settings file (default BAMBU_CONFIG); plate_names: one per plate.
    overrides: per-object settings; "extruder" picks the object's filament (1-based, default 1)."""
    with open(config or BAMBU_CONFIG) as fh:
        project = json.load(fh)
    n_fil = len(project["filament_settings_id"])
    cols = math.ceil(math.sqrt(n_plates))
    today = datetime.date.today().isoformat()
    meta = {"Application": BAMBU_APP, "BambuStudio:3mfVersion": "1", "CreationDate": today,
            "ModificationDate": today, "Title": os.path.splitext(os.path.basename(path))[0]}
    res, items, rels, cfg_obj, assemble = [], [], [], [], []
    plates = [[] for _ in range(n_plates)]
    files = {}
    for k, ((name, v, f, ov), (plate, x, y)) in enumerate(placed):
        inner, outer = 2 * k + 1, 2 * k + 2
        c = (v.min(0) + v.max(0)) / 2      # Studio keeps meshes centred on their own origin
        t = (x + c[0] + (plate % cols) * PLATE_PITCH, y + c[1] - (plate // cols) * PLATE_PITCH, c[2])
        tf = f"1 0 0 0 1 0 0 0 1 {t[0]:.4f} {t[1]:.4f} {t[2]:.4f}"
        part = f"/3D/Objects/object_{outer}.model"
        files[part[1:]] = (f'<?xml version="1.0" encoding="UTF-8"?><model {_NS}>'
                           '<metadata name="BambuStudio:3mfVersion">1</metadata><resources>'
                           f'<object id="{inner}" p:UUID="{outer:08x}-81cb-4c03-9d28-80fed5dfa1dc" type="model">'
                           f'{_xml_mesh(v - c, f)}</object></resources><build/></model>')
        rels.append(_REL.format(part, k + 1))
        res.append(f'<object id="{outer}" p:UUID="{outer:08x}-61cb-4c03-9d28-80fed5dfa1dc" type="model">'
                   f'<components><component p:path="{part}" objectid="{inner}" '
                   f'p:UUID="{outer:04x}0000-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
                   '</components></object>')
        items.append(f'<item objectid="{outer}" p:UUID="{outer:08x}-b1ec-4553-aec9-835e5b724bb4" '
                     f'transform="{tf}" printable="1"/>')
        ov = dict(ov)
        fil = int(ov.pop("extruder", 1))
        assert 1 <= fil <= n_fil, f"{name}: filament {fil}, but the project has {n_fil}"
        extra = "".join(f'<metadata key="{key}" value="{escape(str(val))}"/>' for key, val in ov.items())
        cfg_obj.append(f'<object id="{outer}"><metadata key="name" value="{escape(name)}"/>'
                       f'<metadata key="extruder" value="{fil}"/>{extra}'
                       f'<part id="{inner}" subtype="normal_part"><metadata key="name" value="{escape(name)}"/>'
                       '<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/></part></object>')
        plates[plate].append(f'<model_instance><metadata key="object_id" value="{outer}"/>'
                             f'<metadata key="instance_id" value="0"/>'
                             f'<metadata key="identify_id" value="{100 + k}"/></model_instance>')
        assemble.append(f'<assemble_item object_id="{outer}" instance_id="0" transform="{tf}" offset="0 0 0"/>')
    cfg_plates = "".join(
        f'<plate><metadata key="plater_id" value="{i + 1}"/>'
        f'<metadata key="plater_name" value="{escape(plate_names[i]) if plate_names else ""}"/>'
        '<metadata key="locked" value="false"/><metadata key="filament_map_mode" value="Auto For Flush"/>'
        f'<metadata key="filament_maps" value="{" ".join(["1"] * n_fil)}"/>'
        f'<metadata key="filament_volume_maps" value="{" ".join(["0"] * n_fil)}"/>'
        f'{"".join(p)}</plate>' for i, p in enumerate(plates))
    model = (f'<?xml version="1.0" encoding="UTF-8"?><model {_NS}>'
             + "".join(f'<metadata name="{a}">{escape(b)}</metadata>' for a, b in meta.items())
             + f'<resources>{"".join(res)}</resources>'
             f'<build p:UUID="2c7c17d8-22b5-4d84-8835-1976022ea369">{"".join(items)}</build></model>')
    settings = ('<?xml version="1.0" encoding="UTF-8"?><config>' + "".join(cfg_obj) + cfg_plates
                + f'<assemble>{"".join(assemble)}</assemble></config>')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _CONTENT_TYPES)
        z.writestr("_rels/.rels", _RELS.format(_REL.format("/3D/3dmodel.model", 1)))
        z.writestr("3D/3dmodel.model", model)
        z.writestr("3D/_rels/3dmodel.model.rels", _RELS.format("".join(rels)))
        for name, text in files.items():
            z.writestr(name, text)
        z.writestr("Metadata/model_settings.config", settings)
        z.writestr("Metadata/project_settings.config", json.dumps(project, indent=4))
        z.writestr("Metadata/slice_info.config",
                   '<?xml version="1.0" encoding="UTF-8"?><config><header>'
                   '<header_item key="X-BBL-Client-Type" value="slicer"/>'
                   f'<header_item key="X-BBL-Client-Version" value="{BAMBU_APP.split("-")[1]}"/>'
                   '</header></config>')
