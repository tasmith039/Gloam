"""
Write Bambu Studio project settings for one or more filaments: the P2S project settings from
../common/bambu_p2s_petg.config with Bambu Studio's own system filament profiles laid
over them. With several filaments, filament 1 is the first one named, and so on; a part picks its
filament with the per-object "extruder" setting in the 3MF.

Run:   ../../.venv/bin/python make_bambu_config.py pla        ->  bambu_p2s_pla.config
       ../../.venv/bin/python make_bambu_config.py asa        ->  bambu_p2s_asa.config
       ../../.venv/bin/python make_bambu_config.py pla petg   ->  bambu_p2s_pla_petg.config
Needs Bambu Studio in /Applications (it reads the system profiles from the app).
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "common", "bambu_p2s_petg.config")
PROFILES = "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/filament"
FILAMENTS = {"pla": "Bambu PLA Basic @BBL P2S", "asa": "Bambu ASA @BBL P2S 0.4 nozzle",
             "petg": "Bambu PETG Translucent @BBL P2S 0.4 nozzle"}
COLOURS = {"petg": "#BFE3EE"}        # only so a second filament shows up apart from the first in Bambu Studio
META = {"name", "inherits", "from", "setting_id", "instantiation", "type", "filament_id",
        "compatible_printers", "compatible_printers_condition", "compatible_prints",
        "compatible_prints_condition", "description"}
# Project settings that hold one value (or one per extruder variant) for each filament, besides
# everything in a filament profile. Taken from a two-or-more-filament P2S project Bambu Studio 2.8
# saved: these grow with the filament count there, the rest don't.
PER_FILAMENT = {
    "default_filament_colour", "enable_overhang_bridge_fan", "enable_pressure_advance", "filament_change_length_nc",
    "filament_colour", "filament_colour_type", "filament_ids", "filament_is_mixed", "filament_map",
    "filament_mixed_gradient", "filament_mixed_gradient_curve", "filament_mixed_gradient_per_part",
    "filament_multi_colour", "filament_nozzle_map", "filament_self_index", "filament_volume_map",
    "first_x_layer_part_fan_speed", "flush_volumes_vector", "ironing_fan_speed",
    "overhang_threshold_participating_cooling", "pre_start_fan_time", "pressure_advance",
}
FLUSH_MM3 = "280"                    # purge between two different filaments, if they ever share a plate


def load_profiles():
    by_name = {}
    for path in glob.glob(os.path.join(PROFILES, "*.json")):
        with open(path) as fh:
            p = json.load(fh)
        by_name[p.get("name")] = p
    return by_name


def resolve(name, by_name):
    """Merge a profile with everything it inherits from (parents first)."""
    p = by_name[name]
    merged = resolve(p["inherits"], by_name) if p.get("inherits") else {}
    merged.update(p)
    return merged


def single(kind, by_name):
    """(project settings with this one filament, the keys its profile sets)."""
    name = FILAMENTS[kind]
    fil = resolve(name, by_name)
    with open(BASE) as fh:
        cfg = json.load(fh)
    for key, val in fil.items():
        if key in META or key not in cfg or key == "filament_extruder_variant":
            continue                      # (the profile names one variant; the project lists all three, like Studio saves it)
        old = cfg[key]
        if isinstance(old, list) and isinstance(val, list) and len(val) == 1 and len(old) > 1:
            val = val * len(old)          # one value for every extruder variant
        cfg[key] = val
    cfg["filament_settings_id"] = [name]
    cfg["filament_ids"] = [fil["filament_id"]]
    if kind in COLOURS:
        cfg["filament_colour"] = cfg["filament_multi_colour"] = [COLOURS[kind]]
    return cfg, set(fil) - META


def combine(cfgs, profile_keys):
    """One project with every filament in cfgs, in order: per-filament lists end to end, the
    extruder-variant rows renumbered, and an n x n purge table. Everything else from the first."""
    out = dict(cfgs[0])
    per = (profile_keys | PER_FILAMENT | {"filament_settings_id"}) & {k for k, v in out.items() if isinstance(v, list)}
    for key in per:
        out[key] = [v for c in cfgs for v in c[key]]
    out["filament_self_index"] = [str(i + 1) for i, c in enumerate(cfgs) for _ in c["filament_self_index"]]
    n = len(cfgs)
    out["flush_volumes_matrix"] = ["0" if i == j else FLUSH_MM3 for i in range(n) for j in range(n)]
    return out


def main(kinds):
    by_name = load_profiles()
    built = [single(k, by_name) for k in kinds]
    cfg = combine([c for c, _ in built], set().union(*(keys for _, keys in built)))
    out = os.path.join(HERE, f"bambu_p2s_{'_'.join(kinds)}.config")
    with open(out, "w") as fh:
        json.dump(cfg, fh, indent=4)
    print(f"{' + '.join(FILAMENTS[k] for k in kinds)} -> {os.path.basename(out)}")
    for key in ("filament_type", "nozzle_temperature", "textured_plate_temp", "filament_max_volumetric_speed",
                "fan_max_speed", "filament_density", "filament_flow_ratio"):
        print(f"  {key} = {cfg[key]}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["pla"])
