"""
SYNOPSIS
    rules.py v1.0.0 - dependency rules and warning dialogs of PrusaSlicer 2.9.7 (data module)

PURPOSE
    Input for build_manual.py. Transcribed by hand from the PrusaSlicer sources:
      src/slic3r/GUI/ConfigManipulation.cpp  toggle_print_fff_options()  -> print settings greyed out
                                             update_print_fff_config()   -> warning dialogs (print)
      src/slic3r/GUI/Tab.cpp                 TabFilament / TabPrinter toggle_options() -> filament, printer

CONTENTS
    R         dict  setting key -> {"enabled_when": <condition text>, "controlled_by": [<keys>]}
                    A field is greyed out in PrusaSlicer while the condition is false.
                    build_manual.py also derives the reverse map ("affects") from it.
    WARNINGS  list  dialogs PrusaSlicer shows for invalid combinations:
                    {"title", "trigger", "yes": effect of Yes, "no": effect of No, "keys": [involved settings]}
    GENERAL   list  general rules that apply to many settings (plain sentences)

HOW TO UPDATE FOR A NEW PRUSASLICER VERSION
    1. Get the new sources:  git show version_X.Y.Z:src/slic3r/GUI/ConfigManipulation.cpp > ConfigManipulation.cpp
                             git show version_X.Y.Z:src/slic3r/GUI/Tab.cpp > Tab.cpp
    2. Diff them against the 2.9.7 files; look for toggle_field(...) and show_info / MessageDialog calls.
    3. Adjust the rule(...) calls and WARNINGS below, then run build_manual.py again.

CONVENTIONS
    Conditions use the setting keys and GUI values, e.g. "fill_density > 0", "ironing = on",
    "support_material_style = organic". Keep them short; they are shown to the user as they are.
"""

R = {}


def rule(keys, cond, controllers):
    """Register the same enable condition for several settings (one call per toggle_field group)."""
    for k in keys:
        R[k] = {"enabled_when": cond, "controlled_by": controllers}


# ---------- Print settings (ConfigManipulation::toggle_print_fff_options) ----------
rule(["extra_perimeters", "extra_perimeters_on_overhangs", "thin_walls", "overhangs", "seam_position",
      "staggered_inner_seams", "external_perimeters_first", "external_perimeter_extrusion_width",
      "perimeter_speed", "small_perimeter_speed", "external_perimeter_speed", "enable_dynamic_overhang_speeds"],
     "perimeters > 0", ["perimeters"])
rule([f"overhang_speed_{i}" for i in range(4)], "enable_dynamic_overhang_speeds = on", ["enable_dynamic_overhang_speeds"])
rule(["fill_pattern", "solid_infill_every_layers", "solid_infill_below_area", "infill_extruder",
      "infill_anchor_max", "automatic_infill_combination"], "fill_density > 0", ["fill_density"])
rule(["infill_every_layers"], "fill_density > 0 and automatic_infill_combination = off",
     ["fill_density", "automatic_infill_combination"])
rule(["automatic_infill_combination_max_layer_height"], "fill_density > 0 and automatic_infill_combination = on",
     ["fill_density", "automatic_infill_combination"])
rule(["infill_anchor"], "fill_density > 0 and infill_anchor_max > 0", ["fill_density", "infill_anchor_max"])
rule(["top_fill_pattern", "bottom_fill_pattern", "infill_first", "solid_infill_extruder",
      "solid_infill_extrusion_width", "solid_infill_speed"],
     "top_solid_layers > 0 or bottom_solid_layers > 0", ["top_solid_layers", "bottom_solid_layers"])
rule(["fill_angle", "bridge_angle", "infill_extrusion_width", "infill_speed", "bridge_speed", "over_bridge_speed"],
     "fill_density > 0 or any solid layers (top/bottom > 0)", ["fill_density", "top_solid_layers", "bottom_solid_layers"])
rule(["top_solid_min_thickness"], "spiral_vase = off and top_solid_layers > 0 and ensure_vertical_shell_thickness != disabled",
     ["spiral_vase", "top_solid_layers", "ensure_vertical_shell_thickness"])
rule(["bottom_solid_min_thickness"], "spiral_vase = off and bottom_solid_layers > 0 and ensure_vertical_shell_thickness != disabled",
     ["spiral_vase", "bottom_solid_layers", "ensure_vertical_shell_thickness"])
rule(["gap_fill_speed"], "perimeters > 0", ["perimeters"])
rule(["top_infill_extrusion_width", "top_solid_infill_speed"],
     "top_solid_layers > 0 (or spiral_vase with bottom layers)", ["top_solid_layers", "spiral_vase", "bottom_solid_layers"])
rule(["perimeter_acceleration", "infill_acceleration", "top_solid_infill_acceleration", "solid_infill_acceleration",
      "external_perimeter_acceleration", "bridge_acceleration", "first_layer_acceleration", "wipe_tower_acceleration"],
     "default_acceleration > 0", ["default_acceleration"])
rule(["skirt_height"], "skirts > 0 and draft_shield != enabled", ["skirts", "draft_shield"])
rule(["skirt_distance", "draft_shield", "min_skirt_length"], "skirts > 0", ["skirts"])
rule(["brim_width", "brim_separation"], "brim_type != no_brim", ["brim_type"])
rule(["perimeter_extruder"], "perimeters > 0 or brim enabled", ["perimeters", "brim_type"])
rule(["support_material_style", "support_material_pattern", "support_material_with_sheath", "support_material_spacing",
      "support_material_angle", "support_material_interface_pattern", "support_material_interface_layers",
      "dont_support_bridges", "support_material_extrusion_width", "support_material_contact_distance",
      "support_material_xy_spacing"], "support_material = on or raft_layers > 0", ["support_material", "raft_layers"])
rule(["support_material_threshold"], "supports active and support_material_auto = on", ["support_material", "support_material_auto"])
rule(["support_material_bottom_contact_distance"], "supports active and not soluble (contact distance > 0)",
     ["support_material", "support_material_contact_distance"])
rule(["support_material_closing_radius"], "supports active and support_material_style = snug", ["support_material_style"])
rule(["support_tree_angle", "support_tree_angle_slow", "support_tree_branch_diameter", "support_tree_branch_diameter_angle",
      "support_tree_branch_diameter_double_wall", "support_tree_tip_diameter", "support_tree_branch_distance",
      "support_tree_top_rate"], "support_material_style = organic and (support_material = on or support_material_enforce_layers > 0)",
     ["support_material_style", "support_material", "support_material_enforce_layers"])
rule(["support_material_bottom_interface_layers", "support_material_interface_spacing", "support_material_interface_extruder",
      "support_material_interface_speed", "support_material_interface_contact_loops"],
     "supports active and support_material_interface_layers > 0", ["support_material", "support_material_interface_layers"])
rule(["support_material_synchronize_layers"], "supports active and support_material_contact_distance = 0 (soluble)",
     ["support_material", "support_material_contact_distance"])
rule(["support_material_extruder"], "supports active or skirts > 0", ["support_material", "skirts"])
rule(["support_material_speed"], "supports active or brim or skirt", ["support_material", "brim_type", "skirts"])
rule(["raft_contact_distance"], "raft_layers > 0 and not soluble supports", ["raft_layers", "support_material_contact_distance"])
rule(["raft_expansion", "first_layer_acceleration_over_raft", "first_layer_speed_over_raft"], "raft_layers > 0", ["raft_layers"])
rule(["ironing_type", "ironing_flowrate", "ironing_spacing", "ironing_speed"], "ironing = on", ["ironing"])
rule(["standby_temperature_delta"], "ooze_prevention = on", ["ooze_prevention"])
rule(["wipe_tower_width", "wipe_tower_brim_width", "wipe_tower_cone_angle", "wipe_tower_extra_spacing", "wipe_tower_extra_flow",
      "wipe_tower_bridging", "wipe_tower_no_sparse_layers", "single_extruder_multi_material_priming"],
     "wipe_tower = on", ["wipe_tower"])
rule(["avoid_crossing_curled_overhangs"], "avoid_crossing_perimeters = off (mutually exclusive)", ["avoid_crossing_perimeters"])
rule(["avoid_crossing_perimeters"], "avoid_crossing_curled_overhangs = off (mutually exclusive)", ["avoid_crossing_curled_overhangs"])
rule(["avoid_crossing_perimeters_max_detour"], "avoid_crossing_perimeters = on", ["avoid_crossing_perimeters"])
rule(["wall_transition_length", "wall_transition_filter_deviation", "wall_transition_angle", "wall_distribution_count",
      "min_feature_size", "min_bead_width"], "perimeter_generator = arachne", ["perimeter_generator"])
R["thin_walls"] = {"enabled_when": "perimeters > 0 and perimeter_generator = classic (Arachne handles thin walls itself)",
                   "controlled_by": ["perimeters", "perimeter_generator"]}
rule(["scarf_seam_placement"], "spiral_vase = off", ["spiral_vase"])
rule(["scarf_seam_only_on_smooth", "scarf_seam_start_height", "scarf_seam_entire_loop", "scarf_seam_length",
      "scarf_seam_max_segment_length", "scarf_seam_on_inner_perimeters"],
     "spiral_vase = off and scarf_seam_placement != nowhere", ["spiral_vase", "scarf_seam_placement"])
rule(["interlocking_beam_width", "interlocking_orientation", "interlocking_beam_layer_count", "interlocking_depth",
      "interlocking_boundary_avoidance"], "interlocking_beam = on", ["interlocking_beam"])
rule(["mmu_segmented_region_max_width"], "interlocking_beam = off", ["interlocking_beam"])
rule(["mmu_segmented_region_interlocking_depth"], "interlocking_beam = off and mmu_segmented_region_max_width > 0",
     ["interlocking_beam", "mmu_segmented_region_max_width"])

# ---------- Filament settings (TabFilament::toggle_options) ----------
rule(["max_fan_speed", "fan_below_layer_time", "slowdown_below_layer_time", "min_print_speed", "cooling_slowdown_logic"],
     "cooling = on (Enable auto cooling)", ["cooling"])
rule(["min_fan_speed", "disable_fan_first_layers", "full_fan_speed_layer"], "cooling = on or fan_always_on = on",
     ["cooling", "fan_always_on"])
rule([f"overhang_fan_speed_{i}" for i in range(4)], "enable_dynamic_fan_speeds = on", ["enable_dynamic_fan_speeds"])
rule(["cooling_perimeter_transition_distance"], "cooling = on and cooling_slowdown_logic = consistent surface",
     ["cooling", "cooling_slowdown_logic"])
rule(["filament_multitool_ramming_volume", "filament_multitool_ramming_flow"], "filament_multitool_ramming = on",
     ["filament_multitool_ramming"])

# ---------- Printer settings (TabPrinter::toggle_options), per extruder ----------
rule(["toolchange_gcode", "single_extruder_multi_material"], "more than one extruder", ["extruders_count"])
rule(["silent_mode"], "gcode_flavor = Marlin (legacy or firmware)", ["gcode_flavor"])
rule(["retract_length"], "use_firmware_retraction = off", ["use_firmware_retraction"])
rule(["retract_lift"], "travel_ramping_lift = off", ["travel_ramping_lift"])
rule(["travel_max_lift", "travel_slope", "travel_lift_before_obstacle"], "travel_ramping_lift = on", ["travel_ramping_lift"])
rule(["retract_before_travel"], "retract_length > 0 or use_firmware_retraction = on", ["retract_length", "use_firmware_retraction"])
rule(["retract_lift_above", "retract_lift_below"], "Z lift active (retract_lift > 0, or travel_max_lift > 0 with ramping lift)",
     ["retract_lift", "travel_ramping_lift", "travel_max_lift"])
rule(["retract_speed", "deretract_speed", "retract_restart_extra", "wipe"],
     "retraction active (retract_length > 0) and use_firmware_retraction = off", ["retract_length", "use_firmware_retraction"])
R["retract_before_wipe"] = {"enabled_when": "retraction active, firmware retraction off and wipe = on",
                            "controlled_by": ["retract_length", "use_firmware_retraction", "wipe"]}
rule(["retract_length_toolchange"], "more than one extruder", ["extruders_count"])
rule(["retract_restart_extra_toolchange"], "more than one extruder and retract_length_toolchange > 0",
     ["extruders_count", "retract_length_toolchange"])
R["machine_limits"] = {"enabled_when": "machine_limits_usage != ignore (all machine_max_* fields; "
                       "machine_max_junction_deviation only with gcode_flavor = Marlin firmware; second column only with silent_mode)",
                       "controlled_by": ["machine_limits_usage", "gcode_flavor", "silent_mode"]}

# ---------- Warning dialogs (ConfigManipulation::update_print_fff_config, TabPrinter) ----------
WARNINGS = [
    {"title": "Infill", "trigger": "fill_density = 100% with a fill_pattern that is not allowed for top layers "
     "(allowed: rectilinear, aligned rectilinear, monotonic, monotonic lines, concentric, Hilbert, Archimedean, Octagram)",
     "yes": "fill_pattern -> rectilinear", "no": "fill_density back to the preset value",
     "keys": ["fill_density", "fill_pattern"]},
    {"title": "Spiral Vase", "trigger": "spiral_vase = on but not: perimeters = 1, top_solid_layers = 0, fill_density = 0, "
     "support_material off, support_material_enforce_layers = 0, thin_walls off",
     "yes": "sets all of these", "no": "spiral_vase -> off",
     "keys": ["spiral_vase", "perimeters", "top_solid_layers", "fill_density", "support_material", "thin_walls"]},
    {"title": "Wipe Tower", "trigger": "wipe_tower + supports (not organic) + contact distance 0 (soluble) without "
     "support_material_synchronize_layers", "yes": "synchronize layers on", "no": "wipe_tower -> off",
     "keys": ["wipe_tower", "support_material", "support_material_contact_distance", "support_material_synchronize_layers"]},
    {"title": "Wipe Tower", "trigger": "wipe_tower + non-soluble supports printed with another extruder "
     "(support_material_extruder or _interface_extruder != 0)", "yes": "both extruders -> 0", "no": "wipe_tower -> off",
     "keys": ["wipe_tower", "support_material_extruder", "support_material_interface_extruder"]},
    {"title": "Support Generator", "trigger": "support_material switched on while overhangs (Detect bridging perimeters) is off",
     "yes": "overhangs -> on", "no": "nothing changes", "keys": ["support_material", "overhangs"]},
    {"title": "Automatic extrusion widths calculation", "trigger": "automatic_extrusion_widths = on while any extrusion width != 0",
     "yes": "all 8 extrusion widths -> 0", "no": "automatic_extrusion_widths -> off",
     "keys": ["automatic_extrusion_widths", "extrusion_width", "first_layer_extrusion_width", "perimeter_extrusion_width",
              "external_perimeter_extrusion_width", "infill_extrusion_width", "solid_infill_extrusion_width",
              "top_infill_extrusion_width", "support_material_extrusion_width"]},
    {"title": "Layer height / First layer height", "trigger": "layer_height or first_layer_height = 0",
     "yes": "reset to 0.01 (OK only)", "no": "-", "keys": ["layer_height", "first_layer_height"]},
    {"title": "Firmware Retraction", "trigger": "use_firmware_retraction = on while wipe is on",
     "yes": "wipe -> off", "no": "use_firmware_retraction -> off", "keys": ["use_firmware_retraction", "wipe"]},
]

GENERAL = [
    "Filament Overrides page: each filament_* override only applies when its checkbox is ticked; otherwise the printer "
    "setting (e.g. retract_length on Printer / Extruder 1) is used.",
    "Per-extruder printer settings carry an index: retract_length[0] = extruder 1.",
    "Settings marked mode=expert are only visible in Expert mode.",
]
