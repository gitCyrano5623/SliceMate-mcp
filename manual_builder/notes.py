"""
SYNOPSIS
    notes.py v1.0.0 - practical decision notes per setting (data module)

PURPOSE
    Input for build_manual.py: becomes the "claude_note" field of a manual entry.
    These are Claude's practical FDM recommendations, NOT official Prusa text, written for:
      Prusa CORE One+ (enclosed CoreXY), 0.4 mm HF nozzle, PrusaSlicer 2.9.7, mostly ASA/PETG/PLA.

FORMAT
    NOTES  dict  setting key -> one or two sentences: what it does in practice, typical values,
                 trade-offs, and pitfalls. Keys must exist in PrintConfig.cpp (build_manual.py
                 lists unknown keys so typos are caught).

HOW TO EXTEND
    Add "key": "text", grouped under the matching comment heading, then run build_manual.py.
    Keep notes printer-agnostic where possible; mention the printer where a value depends on it.
"""

NOTES = {
    # --- strength ---
    "perimeters": "Biggest lever for part strength (walls carry most bending/torsion load). Functional parts: 3-5; "
                  "load-bearing: 5+. More perimeters usually beat more infill for the same material.",
    "top_solid_layers": "Closed, stiff top surface; >= 5 at 0.2 mm (~1 mm) for functional parts, fewer causes pillowing at low infill.",
    "bottom_solid_layers": "Stiff base; 4-5 at 0.2 mm. Also reduces warping risk transfer from infill.",
    "fill_density": "Strength rises roughly linearly up to ~40-50 %, then mainly adds weight/time. Compression parts benefit from "
                    "high density; at 100 % only rectilinear-type patterns are allowed (PrusaSlicer warns otherwise).",
    "fill_pattern": "Gyroid: isotropic, good all-round strength, no crossing. Grid/Triangles: stiff but nozzle crosses lines. "
                    "Cubic/Adaptive Cubic: good 3D strength, faster. Lightning: only supports top surfaces, no strength. "
                    "At 100 % use Rectilinear (or Aligned/Concentric).",
    "infill_overlap": "Bond between infill and walls; 25-30 % improves strength, too high causes bulges on outer walls.",
    "infill_extrusion_width": "Wider lines (0.5 mm on 0.4 nozzle) bond better and print faster; also solid_infill_extrusion_width.",
    "external_perimeter_extrusion_width": "Changes dimensions of holes/pockets: keep stable once a fit is dialled in.",
    "ensure_vertical_shell_thickness": "Adds solid infill on sloped walls; keep enabled for watertight/strong parts.",
    # --- quality ---
    "layer_height": "0.2 mm standard; 0.1-0.15 for detail/curves, 0.25-0.3 for speed. Max ~75 % of nozzle diameter "
                    "(filament makers often state max 50 %).",
    "first_layer_height": "0.2 mm is forgiving for bed levelling; do not go below 0.15 on PEI.",
    "seam_position": "Aligned: one visible seam line, predictable. Rear: hides it at the back. Nearest: fastest, scattered. "
                     "Random: spreads zits, rough surface.",
    "external_perimeters_first": "Better dimensional accuracy outside, worse overhangs. Off for most prints.",
    "ironing": "Smooth top surfaces; slow, only worth it for visible flat tops. Requires top solid layers.",
    "top_fill_pattern": "Monotonic (Lines) gives the most uniform top surface.",
    "perimeter_generator": "Arachne: variable line width, better thin features/text; Classic: predictable, required for "
                           "'thin_walls' and some calibration prints.",
    "elefant_foot_compensation": "Shrinks the first layer outline; 0.2 mm typical. Affects fit of parts that sit on the bed.",
    "xy_size_compensation": "Scales outlines globally; prefer fixing fits in CAD (clearances) instead.",
    # --- speed / flow ---
    "max_volumetric_speed": "Print-level cap (0 = use filament value). Effective limit = min(print, filament). "
                            "Raise only with matching nozzle temperature and an HF nozzle.",
    "filament_max_volumetric_speed": "Material/hotend limit in mm3/s. Too high: under-extrusion, weak layers. "
                                     "Typical HF 0.4: PLA 20-25, PETG 12-15, ASA/ABS 15-18 (check maker data).",
    "extrusion_multiplier": "Flow calibration value; keep near 1.00 (many makers use 0.98). Raising it to 'gain strength' "
                            "mostly over-extrudes solid parts.",
    "default_acceleration": "0 disables the per-feature accelerations below it.",
    # --- temperature / cooling ---
    "temperature": "Higher nozzle temperature = better layer bonding (strength), but more stringing/ooze. "
                   "For engineering materials (ASA, PC, PCTG) the upper half of the maker's range is usually right.",
    "first_layer_temperature": "Often equal or slightly lower than other layers for ASA/ABS (less over-adhesion).",
    "bed_temperature": "ASA/ABS 100-110, PETG 80-90, PLA 55-65 on CORE One+.",
    "chamber_temperature": "CORE One+ heats the chamber via the bed; ASA/ABS 50-60 nominal. Higher = less warping.",
    "chamber_minimal_temperature": "Print waits until this chamber temperature is reached.",
    "cooling": "Auto cooling scales fan with layer time. PLA needs strong fan; ASA/ABS/PC little (0-15 %) for layer adhesion.",
    "min_fan_speed": "ASA/ABS: 0-10 %. PETG: 20-40 %. PLA: 100 % after first layers.",
    "max_fan_speed": "Upper bound when layers are short; keep low for ASA/ABS to avoid cracks.",
    "disable_fan_first_layers": "3-4 layers for good bed adhesion.",
    "slowdown_below_layer_time": "Small parts get slowed down to this layer time; printing several parts at once avoids it.",
    "bridge_fan_speed": "Higher improves bridges; for ASA keep moderate.",
    # --- adhesion ---
    "brim_type": "Use outer brim for ASA/ABS corners and small footprints; costs little.",
    "brim_width": "3-5 mm typical.",
    "brim_separation": "0.1 mm makes the brim easy to remove without marking the part.",
    "skirts": "Primes the nozzle; 1 loop is enough.",
    # --- supports ---
    "support_material": "Turn on only when needed; PrusaSlicer asks to enable 'Detect bridging perimeters'.",
    "support_material_style": "Organic: less material, easier removal on curved parts. Snug/Grid: flat overhangs.",
    "support_material_contact_distance": "0.2 mm for PLA/PETG; 0 means soluble supports (changes several dependencies).",
    # --- retraction ---
    "retract_length": "Direct drive: 0.6-1.0 mm typical (CORE One default ~0.7). Longer increases clog risk with TPU.",
    "filament_retract_length": "Per-filament override; only used when its checkbox on Filament Overrides is ticked.",
    "wipe": "Reduces seams/zits; not available with firmware retraction.",
    # --- misc ---
    "complete_objects": "Sequential printing: each object printed completely before the next. Short layer times "
                        "per object = better layer bonding; check collision clearance.",
    "spiral_vase": "Single wall vase mode; PrusaSlicer enforces 1 perimeter, no top layers, 0 % infill, no supports.",
    "wipe_tower": "Only relevant for multi-material / tool changes.",
    "variable_layer_height": "Not combinable with organic supports in 2.9.x.",
}
