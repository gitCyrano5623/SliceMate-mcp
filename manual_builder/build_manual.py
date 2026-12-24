"""
SYNOPSIS
    build_manual.py v1.1.0 - build prusaslicer_manual.json for the PrusaSlicer Live MCP

PURPOSE
    Step 2 of the manual build. Merges four sources into one reference the MCP (and Claude) use to
    explain settings and to decide before changing them:

        defs.json            official definitions (parse_printconfig.py from PrintConfig.cpp)
        rules.py             enable conditions + warning dialogs (ConfigManipulation.cpp, Tab.cpp)
        notes.py             practical guidance by Claude (not official)
        settings_index.json  where each setting lives in the GUI (built by the MCP from the real app)

USAGE
    python parse_printconfig.py PrintConfig.cpp defs.json
    python build_manual.py --defs defs.json --index ..\\settings_index.json --out ..\\prusaslicer_manual.json
                           [--version 2.9.7]

    Run the MCP's rebuild_index tool (or "--cli index") first when PrusaSlicer was updated, so the
    GUI locations come from the installed version.

OUTPUT SCHEMA (see also "_about" inside the generated file)
    meta.prusaslicer   version the manual describes
    meta.sources       where each field comes from
    meta.general       general rules (rules.GENERAL)
    meta.warnings      warning dialogs (rules.WARNINGS)
    settings.<key>     label, type, mode, description, unit, builtin_default, category, min, max,
                       ratio_over, values, gui{tab,page}, enabled_when, controlled_by, affects,
                       warnings, claude_note, overrides, gui_access{kind,how}
    Every entry has either "gui" (an editable field exists) or "gui_access" (why not / how else).

CHECKS PRINTED AT THE END
    - note keys that are not settings (typos in notes.py)
    - GUI keys without a manual entry (new settings in a newer PrusaSlicer: extend this script)
"""
import argparse
import json
import re

import notes
import rules

ap = argparse.ArgumentParser(description="Build prusaslicer_manual.json")
ap.add_argument("--defs", default="defs.json")
ap.add_argument("--index", default="../settings_index.json")
ap.add_argument("--out", default="../prusaslicer_manual.json")
ap.add_argument("--version", default="2.9.7")
args = ap.parse_args()

defs = json.load(open(args.defs, encoding="utf-8"))
idx = json.load(open(args.index, encoding="utf-8"))

# GUI location per base key: the index stores per-extruder keys as 'retract_length[0]'.
gui = {}
for k, (tab, page) in idx["keys"].items():
    gui.setdefault(re.sub(r"\[\d+\]$", "", k), [tab, page])


def clean_default(o):
    """Readable built-in default. Enum defaults look like 'ipRectilinear' in C++:
    map them back to the enum value ('rectilinear'); other values are returned without braces."""
    d = o.get("default")
    if d is None:
        return None
    m = re.search(r"\((\w+)$", d) or re.search(r"^<\w+>\(?(\w+)", d)
    if o.get("type") == "Enum" and m and isinstance(o.get("values"), dict):
        name = re.sub(r"^[a-z]+", "", m.group(1)).lower()  # strip the C++ prefix (ip, sp, ...)
        for v in o["values"]:
            if v.replace("_", "").lower() == name:
                return v
    return d.strip("{} ")


# Reverse dependency map: which settings does a controlling setting grey out / enable?
affects = {}
for k, r in rules.R.items():
    for c in r["controlled_by"]:
        affects.setdefault(c, []).append(k)

# ---- 1. One entry per official option -------------------------------------------------------
manual = {}
for k, o in defs.items():
    e = {"label": o.get("full_label") or o.get("label"), "type": o.get("type"), "mode": o.get("mode", "simple"),
         "description": o.get("tooltip"), "unit": o.get("sidetext"), "builtin_default": clean_default(o)}
    if o.get("category"):
        e["category"] = o["category"]
    for f in ("min", "max", "ratio_over"):
        if o.get(f):
            e[f] = o[f]
    if o.get("values"):
        e["values"] = o["values"]
    if k in gui:
        e["gui"] = {"tab": gui[k][0], "page": gui[k][1]}
    if k in rules.R:
        e["enabled_when"] = rules.R[k]["enabled_when"]
        e["controlled_by"] = rules.R[k]["controlled_by"]
    if k in affects:
        e["affects"] = sorted(set(affects[k]))
    w = [x["title"] + ": " + x["trigger"] + " | Yes: " + x["yes"] + " | No: " + x["no"]
         for x in rules.WARNINGS if k in x["keys"]]
    if w:
        e["warnings"] = w
    if k in notes.NOTES:
        e["claude_note"] = notes.NOTES[k]
    manual[k] = {a: b for a, b in e.items() if b not in (None, "", [])}  # drop empty fields

# ---- 2. Filament overrides ------------------------------------------------------------------
# PrusaSlicer generates filament_<printer key> options at runtime from the printer's per-extruder
# options (e.g. filament_retract_length overrides retract_length); they are not in PrintConfig.cpp.
for k in list(gui):
    base = k[len("filament_"):] if k.startswith("filament_") else None
    if k not in manual and base in manual:
        e = dict(manual[base])
        e["label"] = "Filament override: " + (e.get("label") or base)
        e["gui"] = {"tab": gui[k][0], "page": gui[k][1]}
        e["overrides"] = base
        e["enabled_when"] = ("its checkbox on Filament / Filament Overrides is ticked; "
                             "otherwise the printer value " + base + " applies")
        e["controlled_by"] = [base]
        for f in ("affects", "warnings", "claude_note"):
            e.pop(f, None)
        if k in notes.NOTES:
            e["claude_note"] = notes.NOTES[k]
        manual[k] = e

# ---- 3. Machine limits per axis -------------------------------------------------------------
# Defined in a loop in PrintConfig.cpp (machine_max_<kind>_<axis>), so the parser misses them.
units = {"feedrate": "mm/s", "acceleration": "mm/s²", "jerk": "mm/s"}
for kind in ("feedrate", "acceleration", "jerk"):
    for ax in "xyze":
        k = f"machine_max_{kind}_{ax}"
        if k not in manual:
            e = {"label": f"Maximum {kind} {ax.upper()}", "type": "Floats", "mode": "advanced",
                 "description": f"Maximum {kind} of the {ax.upper()} axis "
                                "(column 1 normal mode, column 2 silent/stealth mode).",
                 "unit": units[kind], "category": "Machine limits",
                 "enabled_when": rules.R["machine_limits"]["enabled_when"],
                 "controlled_by": rules.R["machine_limits"]["controlled_by"]}
            if k in gui:
                e["gui"] = {"tab": gui[k][0], "page": gui[k][1]}
            manual[k] = e

# All machine limits share one enable rule (machine_limits_usage).
for k, e in manual.items():
    if k.startswith("machine_max_") and "enabled_when" not in e:
        e["enabled_when"] = rules.R["machine_limits"]["enabled_when"]
        e["controlled_by"] = rules.R["machine_limits"]["controlled_by"]

# ---- 4. Settings without a normal field: why, and how to reach them -------------------------
# The MCP answers these immediately instead of searching all pages (and failing after 25 s).
ACCESS = {
    "cli_only": (["align_xy", "center", "cut", "datadir", "dont_arrange", "duplicate", "duplicate_distance", "duplicate_grid",
                  "ensure_on_bed", "export_3mf", "export_gcode", "export_obj", "export_sla", "export_stl", "gcodeviewer", "help",
                  "help_fff", "help_sla", "ignore_nonexistent_config", "info", "load", "loglevel", "merge", "output", "rotate",
                  "rotate_x", "rotate_y", "save", "scale", "single_instance", "slice", "split", "sw_renderer", "threads",
                  "config_compatibility", "solid_layers", "solid_min_thickness"],
                 "command-line option only (prusa-slicer-console), not a setting in the GUI"),
    "internal": (["printer_model", "printer_variant", "printer_technology", "preset_name", "preset_names", "colorprint_heights",
                  "extrusion_axis", "extruder", "used_filament_compensation", "thumbnails_format"],
                 "managed internally by PrusaSlicer / profile metadata, no field to edit"),
    "dialog": ({"bed_shape": "Printer / General: 'Bed shape' Set... dialog",
                "bed_custom_model": "Printer / General: 'Bed shape' Set... dialog (custom model)",
                "bed_custom_texture": "Printer / General: 'Bed shape' Set... dialog (custom texture)",
                "filament_ramming_parameters": "Filament / Advanced: 'Ramming settings' dialog",
                "gcode_substitutions": "Print / Output options: G-code substitutions table",
                "wiping_volumes_matrix": "Plater: 'Purging volumes' dialog (multi-material)",
                "wiping_volumes_use_custom_matrix": "Plater: 'Purging volumes' dialog (multi-material)",
                "multimaterial_purging": "Plater: 'Purging volumes' dialog (multi-material)"},
               "only reachable through a dialog or table, not as a single field"),
    "mmu_only": (["cooling_tube_length", "cooling_tube_retraction", "extra_loading_move", "parking_pos_retraction",
                  "high_current_on_filament_swap"],
                 "Printer / 'Single extruder MM setup' page, only shown with single_extruder_multi_material = on"),
    "object_only": (["wipe_into_infill", "wipe_into_objects"],
                    "per-object setting (right-click object -> Add settings -> Wipe options), multi-material only"),
}
for kind, (keys, why) in ACCESS.items():
    items = keys.items() if isinstance(keys, dict) else [(k, None) for k in keys]
    for k, where in items:
        e = manual.setdefault(k, {"label": k})
        e["gui_access"] = {"kind": kind, "how": where or why}

# Everything else without a GUI location: SLA options or hidden ones (no field in FFF mode).
for k, e in manual.items():
    if "gui" not in e and "gui_access" not in e:
        e["gui_access"] = {"kind": "not_fff_gui",
                           "how": "no field in the FFF GUI (SLA/resin or other printer technology, or hidden internal option)"}

# ---- 5. Write --------------------------------------------------------------------------------
ABOUT = {
    "file": "prusaslicer_manual.json - reference for the PrusaSlicer Live MCP (read only at runtime)",
    "generated_by": "manual_builder/build_manual.py (run parse_printconfig.py first)",
    "how_the_mcp_uses_it": [
        "explain_setting / search_settings / manual_rules return entries from here",
        "locate(): keys with gui_access and no gui are answered at once (no GUI search)",
        "unknown keys get 'Did you mean' suggestions from settings.keys()",
        "set(): a greyed-out field is refused and enabled_when is returned as the reason",
        "load_index(): index keys that are not in this manual are ignored (GUI pseudo keys)"],
    "entry_fields": {
        "label": "GUI label (full_label if PrusaSlicer has one)",
        "type": "option type: Bool, Bools, Int, Ints, Float, Floats, Percent, FloatOrPercent, String, Enum, ...; "
                "plural = one value per extruder",
        "mode": "simple / advanced / expert: GUI mode in which the field is visible",
        "description": "official tooltip text",
        "unit": "text right of the field (mm, %, mm/s, ...)",
        "builtin_default": "PrusaSlicer's internal default, NOT the value of the selected profile",
        "category": "group in the official config",
        "min / max": "allowed range (as written in the source, may be a C++ constant)",
        "ratio_over": "percent values refer to this setting (e.g. a % of nozzle_diameter)",
        "values": "allowed values of an Enum: {value: GUI label}",
        "gui": "{tab, page} where the editable field is (from settings_index.json)",
        "enabled_when": "condition under which the field is editable; greyed out otherwise",
        "controlled_by": "settings in that condition",
        "affects": "settings whose enable condition uses this setting (reverse of controlled_by)",
        "warnings": "dialogs PrusaSlicer shows for this setting: 'Title: trigger | Yes: ... | No: ...'",
        "claude_note": "practical guidance by Claude, not official",
        "overrides": "filament_* override: the printer setting it replaces",
        "gui_access": "{kind, how} for settings without a normal field; kind = cli_only, internal, dialog, "
                      "mmu_only, object_only, not_fff_gui"},
    "rebuild": "see section Rebuilding the manual in README.md",
}
out = {"_about": ABOUT,
       "meta": {"prusaslicer": args.version, "sources": {
           "definitions": f"PrusaSlicer {args.version} source, src/libslic3r/PrintConfig.cpp (tag version_{args.version})",
           "dependencies": f"src/slic3r/GUI/ConfigManipulation.cpp and src/slic3r/GUI/Tab.cpp ({args.version})",
           "gui_location": f"MCP settings_index.json, read from the installed PrusaSlicer {args.version}",
           "claude_note": "practical FDM guidance by Claude (not official Prusa text)"},
           "general": rules.GENERAL, "warnings": rules.WARNINGS,
           "note_on_defaults": "builtin_default is PrusaSlicer's internal default, not the value of the selected profile"},
       "settings": manual}
json.dump(out, open(args.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

print("settings:", len(manual), "| with GUI location:", sum("gui" in v for v in manual.values()),
      "| with rules:", sum("enabled_when" in v for v in manual.values()),
      "| with notes:", sum("claude_note" in v for v in manual.values()))
print("note keys not in defs (typos?):", [k for k in notes.NOTES if k not in manual])
print("GUI keys without entry (new settings?):", [k for k in gui if k not in manual])
