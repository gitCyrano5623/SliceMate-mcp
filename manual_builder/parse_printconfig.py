"""
SYNOPSIS
    parse_printconfig.py v1.1.0 - extract all option definitions from PrusaSlicer's PrintConfig.cpp

PURPOSE
    Step 1 of the manual build. PrusaSlicer defines every setting in C++ like this:

        def = this->add("fill_density", coPercent);
        def->label = L("Fill density");
        def->category = L("Infill");
        def->tooltip = L("Density of internal infill, expressed in the range 0% - 100%.");
        def->sidetext = L("%");
        def->min = 0;
        def->max = 100;
        def->mode = comSimple;
        def->set_default_value(new ConfigOptionPercent(20));

    This script cuts the file into one block per add(...) call and reads the def->... attributes
    with regular expressions. It is a pragmatic text parser, not a C++ parser: good enough for the
    regular structure of PrintConfig.cpp, but check the printed samples after a version update.

USAGE
    python parse_printconfig.py PrintConfig.cpp defs.json

    Get the source of a given version (no full clone needed):
        git clone --filter=blob:none --no-checkout https://github.com/prusa3d/PrusaSlicer.git
        cd PrusaSlicer
        git show version_2.9.7:src/libslic3r/PrintConfig.cpp > PrintConfig.cpp

OUTPUT (defs.json)
    { "<key>": { "type": "Percent", "label": ..., "full_label": ..., "category": ..., "tooltip": ...,
                 "sidetext": <unit>, "min": ..., "max": ..., "mode": "simple|advanced|expert",
                 "ratio_over": <key a percent value refers to>, "default": <raw C++ default>,
                 "values": {enum_value: label} or [values] } }

LIMITS
    - Options defined in loops (e.g. machine_max_* per axis) are not found; build_manual.py adds them.
    - "default" is the raw C++ constructor argument; build_manual.py cleans it up.
"""
import json
import re
import sys

src = open(sys.argv[1], encoding="utf-8").read()
STR = r'"(?:[^"\\]|\\.)*"'  # one C string literal, with escaped quotes


def cstrings(fragment):
    """Concatenate all C string literals in fragment ("a" "b" -> ab) and unescape basic sequences.
    Handles L("...") wrappers and multi-line tooltips split over several literals."""
    parts = re.findall(STR, fragment, re.S)
    s = "".join(p[1:-1] for p in parts)
    return (s.replace(r"\n", "\n").replace(r"\"", '"').replace(r"\t", "\t").replace("\\\\", "\\")).strip()


def attr(block, name):
    """Raw right-hand side of 'def-><name> = ...;' inside one option block, or None."""
    m = re.search(r"def->" + name + r"\s*=\s*(.*?);\s*\n", block, re.S)
    return m.group(1).strip() if m else None


# Every option starts with: def = this->add("key", coType);  (or add_nullable for per-extruder overrides)
starts = [(m.start(), m.group(2), m.group(3)) for m in
          re.finditer(r'def\s*=\s*this->add(_nullable)?\(\s*"([A-Za-z0-9_]+)"\s*,\s*(co[A-Za-z]+)\s*\)', src)]
opts = {}
for i, (pos, key, typ) in enumerate(starts):
    # The block of an option reaches up to the next add(...) call.
    end = starts[i + 1][0] if i + 1 < len(starts) else len(src)
    block = src[pos:end]
    o = {"type": typ.replace("co", "")}  # coFloatOrPercent -> FloatOrPercent
    for name in ("label", "full_label", "category", "tooltip", "sidetext"):
        v = attr(block, name)
        if v and '"' in v:  # only literal strings (skip references to variables)
            o[name] = cstrings(v)
    for name in ("min", "max"):
        v = attr(block, name)
        if v:
            o[name] = v
    v = attr(block, "mode")
    if v:
        o["mode"] = v.replace("com", "").lower()  # comExpert -> expert
    v = attr(block, "ratio_over")
    if v:
        o["ratio_over"] = cstrings(v)
    m = re.search(r"set_default_value\(\s*new\s+ConfigOption\w+\s*(.*?)\)\s*;", block, re.S)
    if m:
        o["default"] = re.sub(r"\s+", " ", m.group(1)).strip().strip("()").strip()
    # Enum values: set_enum<T>({ {"value", L("Label")}, ... }) or set_enum_values({"a", "b"})
    m = re.search(r"set_enum(?:_values|_labels)?\s*<?[^>(]*>?\s*\((.*?)\)\s*;", block, re.S)
    if m:
        pairs = re.findall(r"\{\s*(" + STR + r")\s*,\s*(?:L\()?\s*(" + STR + r")", m.group(1))
        if pairs:
            o["values"] = {a[1:-1]: b[1:-1] for a, b in pairs}
        else:
            vals = re.findall(STR, m.group(1))
            if vals:
                o["values"] = [v[1:-1] for v in vals]
    opts.setdefault(key, o)  # first definition wins (some keys are re-added for CLI variants)

json.dump(opts, open(sys.argv[2], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("options:", len(opts))
# Spot checks: compare these with the PrusaSlicer GUI after a version update.
for k in ("fill_density", "fill_pattern", "ironing", "perimeters", "retract_length", "seam_position", "max_volumetric_speed"):
    print(k, json.dumps(opts.get(k), ensure_ascii=False)[:400])
