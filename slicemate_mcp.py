# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "mcp>=1.2,<2",
#   "winrt-runtime", "winrt-Windows.Foundation", "winrt-Windows.Foundation.Collections",
#   "winrt-Windows.Media.Ocr", "winrt-Windows.Graphics.Imaging",
#   "winrt-Windows.Storage.Streams", "winrt-Windows.Globalization",
# ]
# ///
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 gitCyrano5623
"""
SYNOPSIS
    SliceMate-mcp v2.7.3 (formerly PrusaSlicer Live MCP): a slicing assistant for PrusaSlicer, unofficial
    Reads and writes settings of the project currently open in PrusaSlicer 2.9.x
    (Windows), live, via Win32 messages. No mouse, no keyboard focus, no files.

HOW IT WORKS
    - Field -> setting key mapping: tooltip text "parameter name : <key>"
    - Text fields: WM_SETTEXT + Enter; dropdown popups closed via the arrow button
    - Checkboxes: state read from a background image of the control, BM_CLICK
    - Choice lists: open the list, find the entry by OCR, click once (wheel only as fallback)
    - Dialog guard: any PrusaSlicer dialog stops all input immediately and is reported
    - Tabs: simulated click on the top bar items; pages: TVM_SELECTITEM
    - Presets: open the list (arrow button), read entries with Windows OCR (local),
      scroll with the mouse wheel, click the matching line, verify the field text
    - Every write is read back and reported (before / after / ok)
    - Settings index (settings_index.json): key -> tab + page, built once, self-correcting
    - Menu bar: read via GetMenu, commands sent as WM_COMMAND (risky ones need confirm=true)
    - Manual (prusaslicer_manual.json): official 2.9.8 definitions, dependency rules, GUI location, notes
    - Greyed-out fields and multi-line G-code fields are reported and never written
    - Slicing: posted click on 'Slice now', results read from the sidebar (time, filament, cost)
      once the 'Sliced Info' box is filled (polled: it appears only after the G-code export step)
    - Snapshots: all values saved to snapshots/<name>.json, diffed and restored on request;
      pages equal to the saved preset come from preset_cache.json (only orange pages read live)
    - Batches: written in dependency order; known PrusaSlicer warning dialogs announced first
    - Preset changes: orange lock / back-arrow icons beside each field read from the page image
    - Reset to preset: posted click on PrusaSlicer's own back arrow, value and icon read back
    - Object transform: position / scale / size of the selected object via the Object manipulation
      fields (typed + Enter, confirm needed, read back); menu states refreshed via WM_INITMENUPOPUP
    - GUI mode: read by OCR, switched via the mode popup; hidden settings switch up temporarily
    - Recipes: named value sets in recipes/<name>.json, applied as batches (dry run first)
    - Plater objects: object list by OCR, selected object's geometry and mesh info as text
    - Printer status: PrusaLink HTTP API on the local network (prusalink.json, read only)
    - Variant comparison: slice several setting variants, compare, restore the originals
    - Screenshots: PrintWindow of the 3D canvas / preview, scaled by GDI, returned as PNG
    - Printer control: upload G-code, start / pause / resume / stop / delete via PrusaLink,
      (no code is issued while a Windows switch hides notifications), only with "printer_control": true in prusalink.json, confirm=true (the user's OK) and a
      one-time code shown as a Windows notification on the PC (the user types it into the chat)
    - G-code post-processing: pause / filament change / temperature at a layer or height
    - Print monitoring: PrusaLink polled until the state changes or the job ends
    - Project backups: copy of the saved .3mf + settings snapshot (saving only with confirm)
    - Self-check: every GUI assumption tested and reported (after PrusaSlicer updates)
    - Feedback store: print results with presets + key settings in print_feedback.jsonl
    - Mesh analysis: geometry from the saved .3mf (pure Python): volume, overhangs, bed contact,
      support estimate, stability, open edges
    - Orientation: candidates scored by support volume / height / bed contact; optional rotate
    - Object settings: per-object / part / layer-range overrides read from the saved .3mf, and
      existing overrides read / changed / removed live via the object list (OCR + posted click)
    - Global settings are always read and written on the settings tabs, never on the Plater
      sidebar (which also shows per-object overrides with the same keys)
    - Printer camera: one frame of the Buddy3D RTSP stream via ffmpeg (no shell, no window), PNG
    - G-code risk report: streaming parser of the exported ASCII G-code + small rule classes
      (flow, machine limits, warping, bridges by free span over the layer below, layer time),
      findings with layer / Z / line
    - Toolpath metrics: time / length / filament per feature from the same parser, next to
      PrusaSlicer's own estimate
    - Print cost (#41): filament + electricity of a G-code; PRICE_KWH (0.339 EUR / kWh) is a script
      variable, power per material from Prusa's CORE One figures
    - Height ranges / layer height profile (#40): written into a COPY of the project .3mf in
      PrusaSlicer's own format (the GUI way needs clicks); optional headless slice checks the heights
    - Project copies (project_edit): painted supports / seams / fuzzy skin in PrusaSlicer's own triangle
      format, project settings and new per-object settings, written into a COPY of the .3mf
    - Cutting / splitting (model_cut, model_split): own mesh cutter with caps and pin holes, self-check
      (closed parts, volumes add up), new STL files in models/
    - Calibration (calibration_build / _read): towers for max flow, temperature and pressure advance,
      ironing tiles; the values per step are written into the sliced G-code and measured again
    - Guided calibration (calibration_cycle / _result / _finish): one session per filament and nozzle, every
      test printed with the results so far, at the end a new filament preset checked by a control print
    - Series planner (series_plan): plates, start times, night, deadline, filament
    - Project copies opened in a new PrusaSlicer window (project_open), window choice (prusaslicer_window)
    - Spools (spools.json): remaining weight, enough for a print?, booked only on request
    - New filament presets (filament_preset_create): full copy + changes, checked by PrusaSlicer's CLI,
      new files only, confirm needed (the only write into PrusaSlicer's folders)
    - Calibration preset (calibration_preset): a new filament starts as a copy of a base filament with the
      values of its data sheet, version 0.1.0 in the notes; every calibration result is written into it
      (0.1.1, 0.1.2 ...), calibration_finish makes it 1.0.0 = calibrated
    - Model picture (#42): .stl / .3mf drawn with a depth buffer in pure Python, paint in colour
    - Printability check (#39): thin walls (< nozzle, < 2 x nozzle) and small islands from mesh cuts
      (scanline intervals + morphological opening with a disk, pure Python), with Z range and place
    - Layer picture (#38): one layer drawn from the G-code toolpaths in PrusaSlicer's preview
      colours, the layer below in grey; no GUI (the preview slider cannot be moved without focus)
    - Slicing files without the GUI: prusa-slicer-console with a temporary data folder, a complete
      .ini (post_process emptied, ASCII forced), output in slices/; every slice is verified against
      the request (#37: changes + forced values must be in the G-code's config block)
    - Preflight (#35): before a print starts, printer idle, filament and nozzle as in the file, risk
      report of this exact file version; a blocker stops printer_upload(start=True) before any code
    - Profile recommendation (#36): purpose -> material (your presets first), print preset family for
      your printer variant, key settings with reasons; proposal only, live values compared
    - Printables: search, model details, download on request (unofficial GraphQL API, urllib only,
      free models only, confirm=true after the user's OK, Printables file hosts only, no overwrite)
    - Plate builder: several models + copies packed on the bed by the MCP (the 2.9.7 CLI crashes on
      --merge with arranging), written as a project 3MF with the complete config; optional CLI slice
    - Filament database: PrusaSlicer's vendor bundles (inheritance resolved) + user filament presets
    - Print file inspection: presets, key settings, estimates, objects, thumbnails of a .gcode / .3mf,
      plus whether the risk report ran on exactly this file version (also shown by printer_upload)
    - .ini profiles: complete config of an export / .3mf / .ini + converted changes, written to
      profiles/, read back by PrusaSlicer's own CLI (headless, temporary data folder)
    - Defect diagnosis: curated table defect -> causes -> setting changes (keys checked against the
      manual), current values read live, a proposed batch (dry run, never applied here)

USAGE
    MCP server (stdio):  uv run slicemate_mcp.py
    CLI tests:           uv run slicemate_mcp.py --cli status
                         uv run slicemate_mcp.py --cli pages print
                         uv run slicemate_mcp.py --cli page print "Infill"
                         uv run slicemate_mcp.py --cli get fill_density
                         uv run slicemate_mcp.py --cli show fill_density [seconds]   (learning mode: frame)
                         uv run slicemate_mcp.py --cli set fill_angle 45 --dry-run
                         uv run slicemate_mcp.py --cli presets filament
                         uv run slicemate_mcp.py --cli preset filament "My PETG" [--dry-run]
                         uv run slicemate_mcp.py --cli explain fill_pattern
                         uv run slicemate_mcp.py --cli menu
                         uv run slicemate_mcp.py --cli slice | sliceinfo
                         uv run slicemate_mcp.py --cli snap <name> [--full] | snaps | diff <name> [other]
                         uv run slicemate_mcp.py --cli restore <name> [--dry-run]
                         uv run slicemate_mcp.py --cli cam [max_width]
                         uv run slicemate_mcp.py --cli start [wait_s]
                         uv run slicemate_mcp.py --cli reset <key> [tab] [--dry-run]
                         uv run slicemate_mcp.py --cli transform '{"position": {"x": 120}}' [--confirm]
                         uv run slicemate_mcp.py --cli risk [file.gcode] [max_flow]
                         uv run slicemate_mcp.py --cli metrics [file.gcode]
                         uv run slicemate_mcp.py --cli diagnose stringing [--no-live]
                         uv run slicemate_mcp.py --cli ini my_profile [base.gcode] fill_density=20%
                         uv run slicemate_mcp.py --cli inspect [file.gcode|file.3mf]
                         uv run slicemate_mcp.py --cli filaments prusament pla variant="COREONE HF0.4"
                         uv run slicemate_mcp.py --cli slicefile part.stl [config] fill_density=20%
                         uv run slicemate_mcp.py --cli plate a.stl:3 b.stl [export=gcode] [config=..]
                         uv run slicemate_mcp.py --cli preflight [file.gcode]
                         uv run slicemate_mcp.py --cli layer 47 | layer z=12.4 [file=x.gcode]
                         uv run slicemate_mcp.py --cli printability [part.stl] [nozzle=0.4]
                         uv run slicemate_mcp.py --cli cost [file.gcode] [power_w=90] [price_kwh=0.339]
                         uv run slicemate_mcp.py --cli ranges 0-2 layer_height=0.1 fill_density=40% [--slice]
                         uv run slicemate_mcp.py --cli edit '{"paint": [{"kind": "seam", "region": {"facing": "back"}}]}' [--slice]
                         uv run slicemate_mcp.py --cli cut part.stl axis=x parts=2 pins=2 [--plate] | split part.stl
                         uv run slicemate_mcp.py --cli spool save name="ePLA grey" gross_g=640 loaded=on | spool check prints=5
                         uv run slicemate_mcp.py --cli newfilament "My ePLA HF0.6" "Old preset" temperature=225 [--confirm]
                         uv run slicemate_mcp.py --cli calib max_flow temperature=225 | calib read z=31
                         uv run slicemate_mcp.py --cli calib cycle start level=quick | calib cycle build | calib result z=31
                         uv run slicemate_mcp.py --cli calib finish name="My ePLA 0.6" [--confirm]
                         uv run slicemate_mcp.py --cli series 14 deadline=15:00 sleep_from=00:30 sleep_to=07:00 done=2
                         uv run slicemate_mcp.py --cli open slices/copy.3mf [--confirm] | open windows
                         uv run slicemate_mcp.py --cli model [file.3mf] [view=iso_back] [object=0]
                         uv run slicemate_mcp.py --cli verify [file.gcode] fill_density=20% seam_position=Rear
                         uv run slicemate_mcp.py --cli recommend strong [material=PETG] [--no-live]
                         uv run slicemate_mcp.py --cli printables spool holder [order=popular] [free]
                         uv run slicemate_mcp.py --cli pmodel 3161 | pdownload 3161 [file] [--confirm]

MULTI-MONITOR
    Works on any monitor (also left of / above the primary one, mixed DPI scaling).
    A minimized PrusaSlicer window is restored without taking the focus (only for GUI work).

LIMITS
    Windows only, FFF printers only. Only settings that have a field in the GUI.
    Values are typed as shown in the GUI (e.g. "100%", "Gyroid", "on"/"off").

FILES (same folder; with SLICEMATE_DATA set, all but the program, manual and tests live there)
    slicemate_mcp.py   this server (single file, PEP 723 dependencies above, run with uv)
    settings_index.json       key -> [tab, page]; written by the server, safe to delete (rebuilt in ~30 s)
    preset_cache.json         values of pages that equal the saved preset (fast snapshots); safe to delete
    snapshots/                saved value snapshots (snapshot_save), one JSON file per name
    screenshots/              last screenshot per view (screenshot tool), camera.png (printer_camera)
    backups/                  project backups (*.3mf copies, project_backup)
    print_feedback.jsonl      print results, one JSON line each (print_feedback_save)
    recipes/                  named value sets (recipe_save), one JSON file per name
    downloads/printables/     files from printables_download (on request), one folder per model
    profiles/                 generated PrusaSlicer .ini files (ini_profile); loaded only by the user
    slices/                   G-code from slice_file, plates (.3mf) from plate_build; never overwritten
    prusalink.json            optional, created by the user: printer host, camera_rtsp (no password)
    prusaslicer_manual.json   reference per setting; generated by manual_builder/, read only here
    test_live.py              offline + live reversible tests (uv run ... python test_live.py)
    manual_builder/           scripts that generate prusaslicer_manual.json from the PrusaSlicer sources
    README.md                 setup, Claude app config, tool list, maintenance, version history
    docs/                     technical documentation (Markdown)
                              + measuring plan of the shrinkage test (PDF, shown by calibration_build)

CODE MAP (top to bottom; "# ====" = module part, "# ----" = section inside Slicer)
     0. Constants              USER SETTINGS (edit here), files and folders, fixed values and
                               tables, runtime state; then to_float() / dec_point() (numbers)
     1. Manual helpers         manual(), manual_entry(), suggest_keys(), search_manual()   - no GUI
     2. Win32 declarations     ctypes argtypes/restype for user32 / gdi32 / kernel32 (64-bit safe)
     3. Window helpers         text, rect, shown, enabled, children, click/key/wheel posting,
                               capture / capture_fit (PrintWindow), png_bytes (PNG encoder)
     4. OCR                    ocr_lines(): Windows.Media.Ocr on a PrintWindow image, rows merged,
                               optional fix for highlighted list rows; norm() / similar() matching
     5. Remote                 scratch memory inside PrusaSlicer for TTM_/TVM_ messages
     6. Slicer                 one session per tool call, sections in this order:
          field discovery (tooltips) . tabs and pages . GUI mode (Beginner/Normal/Expert)
          settings index + locate . reading . dialogs and popups . dropdown lists (OCR)
          writing + get / set . slicing and slice results . snapshots (save / diff / restore,
          preset page cache)
          dependency-aware batches (plan, dialog pre-check, apply) . per-object overrides live
          mesh analysis / orientation (saved .3mf) . project backups . self-check
          print feedback store . screenshot . variant comparison . object transform . Plater objects
          . recipes
          preset changes (orange icons) . reset to preset (back arrow) . presets (OCR lists)
          . menu bar (WM_COMMAND)
     7. PrusaLink              link_status / link_files / link_upload / link_control / link_wait,
                               prusalink_request() (Credential Manager digest auth or API key),
                               control_policy() / control_gate() / show_notification() (one-time codes),
                               notifications_state() / reg_dword() (toast switches checked first),
                               upload_timeout_s() / upload_status() (size-based timeout, background uploads)
        Start                  find_prusaslicer_exe(), start_prusaslicer() (only if not running, empty),
                               job_info() (job object: survives a Claude app restart?)
        Camera                 camera_url(), find_ffmpeg(), ffmpeg_frame(), camera_snapshot()
        CLI slicing            slice_command(), slice_file(), slice_status() (SLICE_JOBS)
        Verified slicing       verify_config(), verify_slice() (in _slice_finish), gcode_verify()
        Preflight              preflight() (used by link_upload with start)
        Printables             printables_query(), printables_search(), printables_model(),
                               printables_download() (plan without confirm)
        Plate builder          read_stl(), load_models(), bed_rect(), arrange_shelf(), write_plate_3mf(),
                               plate_build()
        Filament database      filament_profiles() (bundles + user presets, cached), filament_search()
        Profile recommendation PURPOSES (table), match_purpose(), print_presets(), current_variant(),
                               pick_preset(), recommend_profile(), profile_recommend() (live read)
        Print file inspection  inspect_print_file(), _gcode_summary(); RISK_SEEN / risk_check_of()
        .ini profiles          read_config_file(), to_ini_value(), ini_profile(), validate_ini() (CLI read-back)
        Defect diagnosis       DEFECTS (table), match_defect(), propose_value(), diagnose_defect(),
                               diagnose_print() (feedback + live values via Slicer.read_keys)
     8. G-code post-processing ascii_gcode(), gcode_layers(), gcode_postprocess() (writes _pp copy)
        G-code risk analysis   gcode_config(), gcode_moves() (streaming Move tuples), rule classes
                               FlowRule / SpeedRule / AccelRule / WarpRule / BridgeRule / LayerTimeRule,
                               gcode_risk_report(); _scan_gcode() (shared loop), gcode_estimates(),
                               MetricsCollector, gcode_toolpath_metrics()
        Layer picture          count_layers(), layer_moves(), arc_points(), render_layer(), layer_image()
     9. Mesh (pure Python)     read_3mf(), mesh_stats(), suggest_orientation(), object_settings_3mf()
        Print cost (#41)       PRICE_KWH (user setting, EUR / kWh incl. VAT), POWER_W, print_power_w(), print_cost()
        Height ranges (#40)    parse_ranges_xml(), ranges_xml(), plan_layer_ranges(), layer_heights_seen(),
                               check_range_heights(), layer_ranges_project() (writes a project COPY)
        Printability (#39)     cut_segments(), scan_rows(), disk_open() (interval opening), row_regions(),
                               thin_regions_at(), printability_check(), printability()
        Retraction, shrinkage (#44)  retraction_posts(), set_retractions(), measure_retractions(), shrinkage_part(),
                               measure_outline(), shrinkage_from(); problem mode: PROBLEM_TESTS in diagnose_defect()
        Learning mode (#46)    into_view(), frame_box(), SettingFrame (frame window), Slicer.show()
    10. build_server()         MCP tools (thin wrappers, wrapped by graceful() or _link())
    11. cli()                  the same functions from the command line, for tests

DEVELOPER GUIDE (read this first when you take the code further)
    Big picture
        Claude (or any MCP client) --stdio--> build_server() tools --> plain functions / Slicer
        methods --> (a) Win32 messages to the running PrusaSlicer window, (b) files (G-code, 3MF,
        ini, JSON next to this script), (c) PrusaLink HTTP on the local network, (d) PrusaSlicer's
        own console program (prusa-slicer-console.exe) in an isolated data folder.
        Everything is one file on purpose: uv runs it directly (PEP 723 header above), there is
        nothing to install or build, and a user can read and audit the whole thing.

    Life of a tool call (example: set_setting("fill_density", "20%"))
        1. build_server() registered set_setting(); the @graceful wrapper turns NotRunning,
           KeyError, ValueError, RuntimeError, FileNotFoundError into {"ok": False, "error": ...}.
        2. GUI_LOCK is taken: only one GUI operation at a time, or two calls would interleave
           their posted clicks and keys.
        3. Slicer() finds the main window (class wxWindowNR, title "... PrusaSlicer-2.9.7 ...").
           A Slicer object lives for ONE call: PrusaSlicer recreates controls on every page
           switch, so window handles are never cached between calls.
        4. locate(key): settings_index.json says on which tab / page the key lives; switch_tab()
           and select_page() show it; field_map() reads the tooltips of all visible controls
           ("... parameter name : fill_density") and returns the control for the key.
        5. write(): text fields get WM_SETTEXT + Enter, checkboxes BM_CLICK, choice lists are
           opened, read by OCR and clicked once. guard() checks for a PrusaSlicer dialog before
           and after every input and stops at once if one appears (DialogOpen).
        6. read() reads the value back; the result reports before / after / ok.

    The GUI automation toolbox (what each technique is for)
        SendMessage / PostMessage     all input. Never SetCursorPos, SendInput or focus changes.
        Tooltip windows (TTM_*)       map a control to its setting key; the texts live in
                                      PrusaSlicer's memory, so Remote() allocates scratch memory
                                      inside the PrusaSlicer process (VirtualAllocEx) for the
                                      structs the messages fill in.
        Tree view (TVM_*)             the page list on the settings tabs (select a page).
        PrintWindow                   background pictures of windows (also behind other windows,
                                      also on other monitors): checkbox state, icons, OCR input.
        Windows OCR (winrt)           text that is drawn, not stored in a control: dropdown lists,
                                      the object list, the mode button. Local, no cloud.
        Colours in pictures           orange labels / icons = values that differ from the preset.
        WM_COMMAND                    menu commands by id (read from the menu bar with GetMenu).
    Known traps (each one cost a debugging session, see ideas.log for the stories)
        - DPI: coordinates are physical pixels; indents and thresholds are compared in logical
          pixels (value / (dpi / 96)). Small text on 100-125 % monitors is enlarged before OCR.
        - Selected list rows are drawn white on grey or black on blue; _fix_selection() turns
          them into dark text on white, and OCR may then report a text angle: unskew_rect().
        - A field shown greyed out is never written (it would have no effect).
        - The Plater sidebar shows per-object overrides with the same keys as the global
          settings: global values are always read and written on the settings tabs.
        - PrusaSlicer may stop drawing its 3D view (plain white, also on screen); screenshot()
          says so instead of returning a white picture as the model.
        - Python's float() ignores regional settings; to_float() / dec_point() handle 0,2.

    Files and formats the code works with
        settings_index.json   key -> [tab, page] (cache, rebuilt when PrusaSlicer changes)
        prusaslicer_manual.json  definitions, dependencies and GUI places of 589 settings
        snapshots/, recipes/, backups/, profiles/, slices/, previews/, screenshots/ (outputs)
        .gcode                PrusaSlicer's '; key = value' config block and summary at the end;
                              ';LAYER_CHANGE', ';Z:', ';TYPE:', ';WIDTH:' markers in the body
        .3mf                  zip: 3D/3dmodel.model (meshes, build items), Metadata/Slic3r_PE.config
                              (config), Slic3r_PE_model.config (volumes, modifiers), layer ranges
                              and layer height profile files (see the #40 section)
        prusalink.json        printer host, camera, switches (password only in Credential Manager)

    Adding a feature (the pattern every feature in this file follows)
        1. A plain function (or Slicer method) that returns a dict, with a docstring and comments
           that explain WHY, not only what. Constants go to the blocks at the top.
        2. A thin @mcp.tool() wrapper in build_server(); its docstring is what Claude reads.
        3. A CLI command in cli() for quick manual tests.
        4. An offline test in test_live.py (simulated data) and a reversible live test.
        5. Version bump, README tool table and history, ideas.log.

DESIGN RULES (keep them when extending)
    - Never move the real mouse or take the focus: only Send/PostMessage to PrusaSlicer windows.
    - Never answer a PrusaSlicer dialog: guard() raises DialogOpen, the user decides.
    - Never open or switch projects in the user's window. project_open (user decision 2026-12-24) opens
      copies written by SliceMate in a NEW window, with confirm=True. prusaslicer_start is the only tool that launches PrusaSlicer:
      only on demand (a task that needs PrusaSlicer), only when it is not running, always empty
      (no file argument); its window may take the focus. Nothing starts it automatically.
    - Read back every write and report before/after/ok; refuse greyed-out and multi-line fields.
    - Look handles up fresh: PrusaSlicer destroys and recreates page controls on every page switch.
    - Risky menu commands need confirm=True, which Claude only sends after the user said yes.
    - PrusaSlicer's own folders are read only, with two exceptions (user decisions 2026-12-24 and 2026-12-26):
      filament_preset_create / calibration_preset add NEW filament preset files with confirm=True, and a
      calibration updates the preset that calibration_preset made for it (version line in its notes): old
      file kept, checked by PrusaSlicer's CLI, not while PrusaSlicer is open. No other preset is ever changed.
    - Every tool returns a dict; errors are {"ok": False, "error": ...}, never an exception.

USER SETTINGS (edit here)
    All configurable values and every other module-level constant are declared at the top of the
    script, in four blocks: USER SETTINGS (edit here), VERSION / FILES AND FOLDERS, FIXED VALUES AND
    TABLES, RUNTIME STATE. Classes only refer to them (e.g. Slicer.SHOT_DIR = SHOT_DIR).
    PRICE_KWH = 0.339      electricity price per kWh incl. VAT (EUR, 33.9 ct), used by print_cost and
                           compare_variants when no price is given
    POWER_W                average printer power per filament type (W); POWER_W_OTHER for the rest
    Numbers: tool and CLI arguments accept a decimal comma or point ('0,2' = '0.2', see to_float /
    dec_point); PrusaSlicer files always use the point.

EXTENDING
    New tool:      add a Slicer method, then a @mcp.tool() @graceful function in build_server();
                   the docstring of the tool function is what Claude sees as the tool description.
    New safe menu: add the lower-case path prefix to Slicer.MENU_SAFE (only for view/info commands).
    New field kind: extend field_of(), read() and write(); add a round-trip test to test_live.py.
    New G-code rule: a class with feed(move) and result() (finding dict or None), added to the
                   rules list in gcode_risk_report(); add a synthetic case to make_gcode() in test_live.py.

AFTER A PRUSASLICER UPDATE
    1. uv run slicemate_mcp.py --cli status      (warning if the manual is for another version)
    2. The index rebuilds itself on first use (version is part of settings_index.json).
    3. uv run ... python test_live.py                   (all tests must pass; they restore every change)
    4. If needed, regenerate the manual (manual_builder/README in README.md) and set MANUAL_VERSION.
    Most likely to break: tooltip text format ('parameter name : key'), top bar layout (TAB_ORDER),
    colours of the checkbox image (check_state), preset combo geometry (preset_combo).
"""
import collections
import ctypes
import ctypes.wintypes as wt
import difflib
import json
import math
import os
import re
import shutil
import struct
import sys
import threading
import time
from pathlib import Path

# =============================================================================================
# USER SETTINGS (edit here)
# =============================================================================================
# Every value the user may want to change sits in this block. Decimal POINT in the code
# (0.339, not 0,339); arguments given to the tools or the CLI may use a decimal comma.

# ---------------- PrusaPATuner (patuner_results) ----------------
# Address of a PrusaPATuner (CNC Kitchen) that runs on THIS PC. SliceMate only reads there: it lists the
# saved runs and lets PATuner analyse them again. It never starts a measurement.
PATUNER_URL = "http://127.0.0.1:8765"
# Max-flow runs of PATuner that differ by more than this share of their median get a warning.
PATUNER_FLOW_SPREAD = 0.15

# ---------------- cost per print (print_cost, compare_variants) ----------------
# Electricity price per kWh incl. VAT, in the currency of the filament profiles (EUR).
# User setting 2026-11-29: 33.9 ct / kWh. Used whenever a call gives no price.
PRICE_KWH = 0.339
# Average printer power while printing, in W, per filament type (PrusaSlicer's filament_type).
# Prusa states 90 W (PLA settings) and 110 W (ABS settings) for the CORE One [S27]; the other
# values are MCP estimates from the bed / nozzle / chamber temperatures of the material and can be
# replaced by own measurements (e.g. a smart plug). A call with power_w wins.
POWER_W = {
    "PLA": 90.0,     # Prusa figure
    "PETG": 100.0,   # estimate: hotter bed (80-90 C) than PLA
    "PCTG": 100.0,   # estimate, like PETG
    "FLEX": 90.0,    # estimate: TPU / TPE print slowly on a PLA-like bed
    "ABS": 110.0,    # Prusa figure
    "ASA": 110.0,    # estimate: prints like ABS
    "HIPS": 110.0,   # estimate, like ABS
    "PC": 120.0,     # estimate: bed 110 C, warm chamber
    "PA": 120.0,     # estimate: nylon, hot bed and chamber
    "PP": 100.0,     # estimate
}
POWER_W_OTHER = 100.0  # any filament type not listed above
POWER_W_PRUSA = ("PLA", "ABS")  # entries above that are Prusa's own figures (named so in the result)

# ---------------- G-code risk report ----------------
# Fallback max volumetric flow (mm3/s) when the profile sets none. MCP defaults, deliberately
# conservative and reported as such; the profile value (filament_max_volumetric_speed) wins.
FLOW_FALLBACK = {"PLA": 15.0, "PETG": 10.0, "ASA": 15.0, "ABS": 15.0, "PC": 10.0, "PA": 10.0,
                 "TPU": 3.0, "FLEX": 3.0}
FLOW_FALLBACK_OTHER = 12.0

# ---------------- printer control: one-time code ----------------
# Printer actions (upload, start, pause, resume, stop, delete) need, in this order:
#   1. "printer_control": true in prusalink.json   (missing / false = every action refused)
#   2. confirm=true                                  (Claude only after the user's OK)
#   3. the one-time code, unless "control_code": false in prusalink.json. The code is shown ONLY
#      as a Windows notification on the PC, never returned to Claude: the user types it into the
#      chat, which proves they saw exactly this action. Bound to the action's fingerprint, valid
#      CODE_TTL_S, single use, CODE_MAX_TRIES wrong attempts.
# The CLI (a person at the terminal) needs the switch and --confirm, but no code.
CODE_TTL_S = 300
CODE_MAX_TRIES = 3

# ---------------- uploads to the printer ----------------
# PrusaLink over Wi-Fi is slow (PrusaSlicer itself needed ~3 min for 5.1 MB on 2026-11-28,
# ~29 KB/s), and urllib's digest auth sends the body twice (first try without auth -> 401 -> resend).
# A fixed 120 s timeout therefore failed for 5 MB. Big files go to a background thread so the call
# returns before the Claude bridge gives up (~140 s); printer_upload_status reports the outcome.
UPLOAD_RATE_KBS = 15          # pessimistic transfer rate for the timeout (about half the measured one)
UPLOAD_BACKGROUND_KB = 1024   # files above this upload in the background

# ---------------- camera, PrusaSlicer program, slicing, downloads ----------------
CAMERA_PORT = 554
CAMERA_TIMEOUT_S = 15  # hard limit for the whole ffmpeg run (connect + first key frame)
# Where prusaslicer_start looks for PrusaSlicer (first existing path wins).
PRUSASLICER_EXE = [r"%ProgramFiles%\Prusa3D\PrusaSlicer\prusa-slicer.exe",
                   r"%ProgramFiles(x86)%\Prusa3D\PrusaSlicer\prusa-slicer.exe",
                   r"%LOCALAPPDATA%\Programs\Prusa3D\PrusaSlicer\prusa-slicer.exe"]
SLICE_INFO_WAIT_S = 120  # max wait for the 'Sliced Info' box after slicing ended (G-code export step)
CACHE_MAX_ENTRIES = 40   # preset cache: oldest identities are dropped beyond this
PRINTABLES_MAX_MB = 500  # largest single download from Printables

# ---------------- printability check ----------------
PRINT_RES = 0.05  # mm between scanlines (wall widths are judged to about +-0.05 mm); coarser for big parts
THIN_MAX_ROWS = 4000  # cap of scanlines per cut (big parts get a coarser PRINT_RES)


# ---------------- cutting and spools (model_cut, spool_check) ----------------
# Clearance of a pin hole in mm (hole diameter = pin diameter + PIN_GAP).
PIN_GAP = 0.2
# Grams that must stay on the spool after a print (purging, filament left in the tube).
SPOOL_RESERVE_G = 10.0
# Safety margin below the measured flow limit (calibration_read): 0.12 = 12 %.
CALIB_MARGIN = 0.12


# =============================================================================================
# VERSION, FILES AND FOLDERS
# =============================================================================================
# By default everything the server reads or writes lives next to this script, so the folder can be
# moved or renamed as a whole. The environment variable SLICEMATE_DATA moves all user files to another
# folder (used by the MCPB bundle: an update replaces the program folder, never the data folder); only
# the manual always stays next to the script. Output folders are created on first use. The
# Slicer class refers to the *_DIR / *_FILE names below as class attributes (tests redirect them).
VERSION = "2.7.3"
MANUAL_VERSION = "2.9.8"  # PrusaSlicer version the bundled manual was generated from
APP_DIR = Path(__file__).parent
DATA_DIR = Path(os.environ["SLICEMATE_DATA"].strip()).expanduser() if os.environ.get("SLICEMATE_DATA", "").strip() else APP_DIR
INDEX_FILE = DATA_DIR / "settings_index.json"
MANUAL_FILE = APP_DIR / "prusaslicer_manual.json"
MEASURING_PLAN = APP_DIR / "docs" / "Shrinkage_Test_Measuring_Plan.pdf"  # for the shrinkage test, drawn for its default size

# Written into settings_index.json on every save, so the file explains itself.
INDEX_ABOUT = {
    "file": "settings_index.json - where each setting lives in the PrusaSlicer GUI (cache, safe to delete)",
    "written_by": "slicemate_mcp.py: build_index() (full walk, ~30 s) and _remember() (one correction)",
    "fields": {
        "keys": "setting key -> [tab, page]; tab = print | filament | printer, page = name in the page tree. "
                "Per-extruder keys carry an index: retract_length[0] = extruder 1",
        "pages": "tab -> page names in tree order, as seen during the last full walk",
        "prusaslicer": "PrusaSlicer version the index belongs to; another version triggers a rebuild",
        "updated": "local time of the last write"},
    "notes": ["Only keys that exist in prusaslicer_manual.json are used (GUI pseudo keys such as "
              "Normal_legend are skipped).",
              "If a setting is not at the recorded place, the MCP searches once and corrects the entry."],
}

PRUSALINK_FILE = Path(os.environ.get("PRUSALINK_CONFIG") or DATA_DIR / "prusalink.json")
CRED_NAME = "PrusaLink"
LAYER_DIR = DATA_DIR / "previews"
PROFILE_DIR = DATA_DIR / "profiles"
SLICE_DIR = DATA_DIR / "slices"
# model_cut / model_split: one folder with STL files per run
MODEL_DIR = DATA_DIR / "models"
# calibration_build: test G-codes with their step lists (.json)
CALIB_DIR = DATA_DIR / "calibration"
# calibration_preset: what was given for a new filament preset (data sheet values, ranges, versions)
PRESET_DIR = CALIB_DIR / "presets"
# filament_preset_update: the preset file as it was before each change (<name>_v<version>_<time>.ini)
PRESET_VERSIONS_DIR = PRESET_DIR / "versions"
# spool_save / spool_use: the user's spools (the version before the last change is kept as .bak)
SPOOL_FILE = DATA_DIR / "spools.json"
PRINTABLES_DIR = DATA_DIR / "downloads" / "printables"

# Slicer.SNAP_DIR: one JSON file per snapshot
SNAP_DIR = DATA_DIR / "snapshots"

# Preset page cache (fast captures): a page whose tree label is NOT orange holds exactly the
# saved preset's values, so its values can be reused as long as that preset is unchanged.
# Key = preset identity (see _preset_identity); orange pages are always read live.
PRESET_CACHE = DATA_DIR / "preset_cache.json"

# Slicer.BACKUP_DIR: copies of the saved project (+ settings snapshot)
BACKUP_DIR = DATA_DIR / "backups"

# Slicer.FEEDBACK_FILE: one JSON line per print result
FEEDBACK_FILE = DATA_DIR / "print_feedback.jsonl"

# Slicer.SHOT_DIR: last picture per view
SHOT_DIR = DATA_DIR / "screenshots"

# Slicer.RECIPE_DIR: recipes/<name>.json
RECIPE_DIR = DATA_DIR / "recipes"

if DATA_DIR != APP_DIR:  # separate data folder: start with the included index and recipes, never overwrite
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not INDEX_FILE.exists() and (APP_DIR / INDEX_FILE.name).exists():
        shutil.copyfile(APP_DIR / INDEX_FILE.name, INDEX_FILE)
    if not RECIPE_DIR.exists() and (APP_DIR / RECIPE_DIR.name).is_dir():
        shutil.copytree(APP_DIR / RECIPE_DIR.name, RECIPE_DIR)


# =============================================================================================
# FIXED VALUES AND TABLES
# =============================================================================================
# Not meant to be edited by users: Win32 message numbers, PrusaSlicer GUI facts (tab order, menu
# items that are safe to run), regular expressions, knowledge tables (DEFECTS for the diagnosis,
# PURPOSES for the profile recommendation), protocol details (PrusaLink, Printables, 3MF names).
# When PrusaSlicer changes its GUI, the values here are the first place to look (see also
# 'AFTER A PRUSASLICER UPDATE' in the header and Slicer.self_check()).
_DEC_COMMA = re.compile(r"^\s*(-?\d+),(\d+)\s*(%|mm|\u00b0c|ct)?\s*$", re.I)

# Window messages / constants
WM_SETTEXT, WM_GETTEXT, WM_GETTEXTLENGTH = 0x0C, 0x0D, 0x0E

WM_KEYDOWN, WM_KEYUP, WM_CHAR, WM_COMMAND = 0x100, 0x101, 0x102, 0x111

WM_INITMENUPOPUP = 0x117

WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_MOUSEWHEEL = 0x200, 0x201, 0x202, 0x20A

BM_CLICK = 0xF5
ES_MULTILINE = 0x0004

# Tooltip (TTM_) and tree-view (TVM_) messages: the only way to read field keys and page names.
TTM_GETTOOLCOUNT, TTM_ENUMTOOLSW, TTM_GETTEXTW = 0x40D, 0x43A, 0x438

TVM_GETNEXTITEM, TVM_SELECTITEM, TVM_GETITEMW, TVM_GETITEMRECT = 0x110A, 0x110B, 0x113E, 0x1104

TVGN_ROOT, TVGN_NEXT, TVGN_CHILD, TVGN_CARET = 0, 1, 4, 9

SW_SHOWNOACTIVATE = 4
PROCESS_VM_ACCESS = 0x0008 | 0x0010 | 0x0020 | 0x0400  # VM_OPERATION | VM_READ | VM_WRITE | QUERY_INFO

# Top bar order in FFF mode (Plater, Print Settings, Filaments, Printers, Printables, Prusa Connect)
TAB_ORDER = ["plater", "print", "filament", "printer"]
TAB_ALIASES = {"plater": "plater", "print": "print", "print settings": "print",
               "filament": "filament", "filaments": "filament",
               "printer": "printer", "printers": "printer"}

# German words too: values may come straight from a German chat ('ja', 'an').
TRUE_WORDS = ("1", "true", "on", "yes", "ja", "an")
_GLYPH = re.compile(r"^(?:[^\w]+|[v>])$")  # expand arrow ('v', '>') or an icon read as a symbol
# User choice of the PrusaSlicer window (several may be open); None = first in z-order.
TARGET = {"pid": int(os.environ["SLICEMATE_PID"]) if os.environ.get("SLICEMATE_PID", "").isdigit() else None}
NOT_RUNNING = {"ok": False, "prusaslicer_running": False,
               "message": "PrusaSlicer is not open. Only if the user's current task needs PrusaSlicer "
                          "(settings, slicing, preview, objects): call prusaslicer_start, then ask the user to "
                          "open the project. Never start it just to check something."}

PP_DEFAULTS = {"pause": "M601", "color_change": "M600"}

# Materials that shrink strongly while cooling: PCTG / PETG do not match (no separator after PC / PE).
WARP_MATERIAL = re.compile(r"^(ABS|ASA|PC|PA\d*|PP|HIPS)([-_ +].*)?$", re.I)
MIN_FLOW_LEN = 0.5   # mm: shorter moves give noisy flow values (rounding of E in the file)
TOLERANCE = 1.05     # 5 %: rounding in the G-code must not raise findings
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}

# Parameter letters of a move, lower case mapped to upper (PrusaSlicer writes upper case).
_LETTER = {c: c for c in "XYZEFIJ"} | {c.lower(): c for c in "XYZEFIJ"}
LAYER_COLORS = {
    "Perimeter": (255, 230, 77), "External perimeter": (255, 125, 56), "Overhang perimeter": (0, 0, 255),
    "Internal infill": (176, 48, 41), "Solid infill": (150, 84, 204), "Top solid infill": (240, 64, 64),
    "Ironing": (255, 140, 105), "Bridge infill": (77, 128, 186), "Gap fill": (255, 255, 255),
    "Skirt/Brim": (0, 135, 110), "Skirt": (0, 135, 110), "Support material": (0, 255, 0),
    "Support material interface": (0, 128, 0), "Wipe tower": (179, 227, 171)}

LAYER_OTHER = (94, 209, 148)

LAYER_BG, LAYER_BELOW = (40, 40, 40), (105, 105, 105)

INTERNAL_OBJECT_KEYS = {"name", "volume_type", "matrix", "extruder", "modifier", "mmu_segmentation", "source_file",
                        "source_object_id", "source_volume_id", "source_offset_x", "source_offset_y", "source_offset_z",
                        "source_in_inches", "source_in_meters", "convert_from_meters", "convert_from_imperial_units"}

# PowerShell AppUserModelID: lets Windows PowerShell 5.1 show toasts without registering an app.
TOAST_APP_ID = "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe"
TOAST_PS = (
    "$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime];"
    "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent("
    "[Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
    "$t = $x.GetElementsByTagName('text');"
    "$null = $t.Item(0).AppendChild($x.CreateTextNode($env:MCP_TOAST_TITLE));"
    "$null = $t.Item(1).AppendChild($x.CreateTextNode($env:MCP_TOAST_TEXT));"
    "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($env:MCP_TOAST_APP)"
    ".Show([Windows.UI.Notifications.ToastNotification]::new($x))")

# Where Windows keeps the switches that silence toasts (all HKCU, DWORD, missing = default "on"):
#   global switch (Settings > System > Notifications), the group policy "Turn off toast notifications",
#   and the per-app switch of the sender we use (Windows PowerShell's AppUserModelID).
# Why: on 2026-11-28 (T1) toasts were off globally, PowerShell's Show() still exited with 0, so the
# first one-time code was invisible and no warning reached the user. Show() cannot report this.
NOTIFY_SWITCHES = (
    (r"Software\Microsoft\Windows\CurrentVersion\PushNotifications", "ToastEnabled", 0,
     "Windows notifications are switched off (Settings > System > Notifications)"),
    (r"Software\Policies\Microsoft\Windows\CurrentVersion\PushNotifications", "NoToastApplicationNotification", 1,
     "toast notifications are switched off by a group policy (Turn off toast notifications)"),
    (r"Software\Microsoft\Windows\CurrentVersion\Notifications\Settings" + "\\" + TOAST_APP_ID, "Enabled", 0,
     "notifications of Windows PowerShell (the sender of the code) are switched off "
     "(Settings > System > Notifications > Windows PowerShell)"),
)

PREFLIGHT_IDLE = ("IDLE", "FINISHED", "STOPPED", "READY")
PRINTER_END_STATES = ("FINISHED", "STOPPED", "ERROR", "ATTENTION", "PAUSED", "IDLE")
DEFECTS = {
    "stringing": {
        "aliases": ["strings", "oozing", "hairs", "cobweb", "faeden", "faden", "f\u00e4den", "haare", "hair"],
        "looks_like": "thin threads between separate parts of the print",
        "causes": [
            {"cause": "nozzle too hot: the filament runs out during travels",
             "check": "print a temperature tower; stay inside the maker's range",
             "changes": [{"key": "temperature", "dir": "down", "step": 5}]},
            {"cause": "retraction too short or too slow",
             "check": "the filament profile may override it (Filament Overrides > filament_retract_length)",
             "changes": [{"key": "retract_length", "dir": "up", "step": 0.2},
                         {"key": "retract_speed", "dir": "up", "step": 5}]},
            {"cause": "long travels over open space",
             "changes": [{"key": "avoid_crossing_perimeters", "dir": "on"}, {"key": "wipe", "dir": "on"}]},
            {"cause": "moist filament (popping sounds, rough surface, steam)",
             "manual": "dry the filament in a filament dryer at the maker's temperature, store it with desiccant"},
        ]},
    "warping": {
        "aliases": ["corners lift", "lifting", "curling corners", "detached corners"],
        "looks_like": "corners or edges of the first layers lift off the bed",
        "causes": [
            {"cause": "too little bed contact at the corners",
             "changes": [{"key": "brim_width", "dir": "set", "value": "5"}]},
            {"cause": "part cools too fast or unevenly (ASA / ABS / PC / PA)",
             "check": "keep the enclosure closed and preheated; gcode_risk_report rates warping before printing",
             "changes": [{"key": "chamber_minimal_temperature", "dir": "up", "step": 5},
                         {"key": "max_fan_speed", "dir": "down", "step": 10}]},
            {"cause": "bed too cool",
             "changes": [{"key": "first_layer_bed_temperature", "dir": "up", "step": 5},
                         {"key": "bed_temperature", "dir": "up", "step": 5}]},
            {"cause": "large flat area with sharp corners, dirty sheet",
             "manual": "round sharp corners or add mouse ears; wash the sheet with dish soap and warm water, then IPA"},
        ]},
    "poor_adhesion": {
        "aliases": ["not sticking", "adhesion", "first layer", "detached", "loose first layer", "haftung"],
        "looks_like": "the first layer does not stick or comes loose during the print",
        "causes": [
            {"cause": "grease or dust on the print sheet",
             "manual": "wash the sheet with dish soap and warm water, dry it, do not touch the surface"},
            {"cause": "first layer printed too fast",
             "changes": [{"key": "first_layer_speed", "dir": "down", "step": 5}]},
            {"cause": "first layer too cool",
             "changes": [{"key": "first_layer_temperature", "dir": "up", "step": 5},
                         {"key": "first_layer_bed_temperature", "dir": "up", "step": 5}]},
            {"cause": "small contact area",
             "changes": [{"key": "brim_width", "dir": "set", "value": "5"}]},
            {"cause": "nozzle too far from the bed",
             "manual": "check the first layer on the printer (clean nozzle tip, first layer calibration)"},
        ]},
    "under_extrusion": {
        "aliases": ["gaps", "thin walls", "missing lines", "weak infill", "holes in walls"],
        "looks_like": "thin or missing lines, gaps between perimeters, porous walls",
        "causes": [
            {"cause": "flow above what the hotend can melt",
             "check": "gcode_risk_report shows the peak volumetric flow per feature",
             "changes": [{"key": "filament_max_volumetric_speed", "dir": "down", "step": 2}]},
            {"cause": "nozzle too cold for the speed",
             "changes": [{"key": "temperature", "dir": "up", "step": 5}]},
            {"cause": "extrusion multiplier too low or wrong filament diameter",
             "check": "measure the filament (1.75 mm) and do a flow calibration before changing it",
             "changes": [{"key": "extrusion_multiplier", "dir": "up", "step": 0.02},
                         {"key": "filament_diameter", "dir": "check"}]},
            {"cause": "partial clog, worn nozzle, filament tangled on the spool",
             "manual": "cold pull or nozzle change; check the spool runs freely"},
        ]},
    "over_extrusion": {
        "aliases": ["blobby", "too much material", "rough top", "bulging"],
        "looks_like": "rough, bulging surfaces, blobs, dimensions too large",
        "causes": [
            {"cause": "extrusion multiplier too high or filament thicker than set",
             "check": "measure the filament diameter at several points",
             "changes": [{"key": "extrusion_multiplier", "dir": "down", "step": 0.02},
                         {"key": "filament_diameter", "dir": "check"}]},
            {"cause": "nozzle too hot",
             "changes": [{"key": "temperature", "dir": "down", "step": 5}]},
        ]},
    "elephant_foot": {
        "aliases": ["elefant foot", "first layer bulge", "flared bottom"],
        "looks_like": "the lowest layers bulge outwards",
        "causes": [
            {"cause": "first layer squished wide",
             "changes": [{"key": "elefant_foot_compensation", "dir": "up", "step": 0.1}]},
            {"cause": "bed too hot: the lower layers stay soft",
             "changes": [{"key": "bed_temperature", "dir": "down", "step": 5}]},
            {"cause": "nozzle too close on the first layer",
             "manual": "check the first layer height on the printer (first layer calibration)"},
        ]},
    "sagging_bridges": {
        "aliases": ["bridges", "droopy bridges", "bridge sag", "bridging"],
        "looks_like": "bridge lines hang down or break between their anchors",
        "causes": [
            {"cause": "too little cooling on bridges",
             "changes": [{"key": "bridge_fan_speed", "dir": "set", "value": "100"}]},
            {"cause": "bridge too fast or too much material",
             "changes": [{"key": "bridge_speed", "dir": "down", "step": 5},
                         {"key": "bridge_flow_ratio", "dir": "down", "step": 0.1}]},
            {"cause": "span too long for a free bridge",
             "check": "gcode_risk_report rates the free span of every bridge",
             "changes": [{"key": "thick_bridges", "dir": "on"}, {"key": "support_material", "dir": "on"}]},
        ]},
    "curling_overhangs": {
        "aliases": ["overhangs", "curling", "drooping overhang", "rough overhang"],
        "looks_like": "overhanging edges curl up or droop and get rough",
        "causes": [
            {"cause": "overhangs printed at normal speed",
             "changes": [{"key": "overhangs", "dir": "on"}, {"key": "enable_dynamic_overhang_speeds", "dir": "on"}]},
            {"cause": "too little cooling on overhangs",
             "changes": [{"key": "enable_dynamic_fan_speeds", "dir": "on"},
                         {"key": "max_fan_speed", "dir": "up", "step": 10}]},
            {"cause": "overhang too steep for the layer height",
             "changes": [{"key": "layer_height", "dir": "down", "step": 0.05},
                         {"key": "support_material", "dir": "on"}]},
        ]},
    "zits_blobs": {
        "aliases": ["zits", "blobs", "seam", "pimples", "visible seam"],
        "looks_like": "small bumps on the outer wall, a visible seam line",
        "causes": [
            {"cause": "seams spread over the surface",
             "changes": [{"key": "seam_position", "dir": "set", "value": "Rear"}]},
            {"cause": "pressure left in the nozzle at the end of a perimeter",
             "changes": [{"key": "wipe", "dir": "on"}, {"key": "retract_length", "dir": "up", "step": 0.1}]},
            {"cause": "slight over-extrusion",
             "changes": [{"key": "extrusion_multiplier", "dir": "down", "step": 0.02}]},
        ]},
    "top_surface_gaps": {
        "aliases": ["pillowing", "holes in top", "rough top surface", "top gaps"],
        "looks_like": "holes or bumps in the top surface over sparse infill",
        "causes": [
            {"cause": "too few top layers",
             "changes": [{"key": "top_solid_layers", "dir": "up", "step": 1},
                         {"key": "top_solid_min_thickness", "dir": "up", "step": 0.2}]},
            {"cause": "too little support from the infill",
             "changes": [{"key": "fill_density", "dir": "up", "step": 5}]},
            {"cause": "top layers cool too slowly (PLA)",
             "changes": [{"key": "max_fan_speed", "dir": "up", "step": 10}]},
            {"cause": "smoother finish wanted",
             "changes": [{"key": "ironing", "dir": "on"}]},
        ]},
    "ringing": {
        "aliases": ["ghosting", "ripples", "echo", "waves near corners"],
        "looks_like": "repeated ripples on the walls after corners or holes",
        "causes": [
            {"cause": "outer walls printed fast with high acceleration",
             "changes": [{"key": "external_perimeter_speed", "dir": "down", "step": 10},
                         {"key": "external_perimeter_acceleration", "dir": "down", "step": 500}]},
            {"cause": "mechanics: loose belts, wobbly stand",
             "manual": "check belt tension and that the printer stands firmly; the firmware's input shaper handles the rest"},
        ]},
    "weak_layers": {
        "aliases": ["layer separation", "delamination", "splits", "cracks", "weak part", "breaks between layers"],
        "looks_like": "layers split apart or the part breaks along a layer",
        "causes": [
            {"cause": "nozzle too cold for good layer bonding",
             "changes": [{"key": "temperature", "dir": "up", "step": 5}]},
            {"cause": "too much cooling (ASA / ABS / PETG)",
             "changes": [{"key": "max_fan_speed", "dir": "down", "step": 15}]},
            {"cause": "thin walls for the load",
             "changes": [{"key": "perimeters", "dir": "up", "step": 1}]},
            {"cause": "draft or open enclosure",
             "manual": "close the enclosure and keep the printer out of drafts"},
        ]},
    "bulging_corners": {
        "aliases": ["corner bulge", "bulging corner", "fat corners", "rounded corners", "corners bulge", "dicke ecken"],
        "looks_like": "corners stick out or are rounded, the seam has a gap or a blob",
        "causes": [
            {"cause": "pressure advance does not fit filament, nozzle and temperature",
             "check": "bulging = value too low, rounded with gaps = too high",
             "manual": "calibrate pressure advance (M572 in the start G-code of the filament)"},
            {"cause": "slight over-extrusion",
             "changes": [{"key": "extrusion_multiplier", "dir": "down", "step": 0.01}]},
            {"cause": "corners printed too hot",
             "changes": [{"key": "temperature", "dir": "down", "step": 5}, {"key": "slowdown_below_layer_time", "dir": "up", "step": 3}]},
        ]},
    "wrong_dimensions": {
        "aliases": ["dimension", "too small", "too large", "shrink", "inaccurate", "does not fit", "tolerance", "schrumpf"],
        "looks_like": "the part does not have the size of the model",
        "causes": [
            {"cause": "walls too thick or too thin: the same error on small and large parts",
             "check": "measure a small and a large part: same error = this cause",
             "changes": [{"key": "xy_size_compensation", "dir": "check"}, {"key": "extrusion_multiplier", "dir": "check"}]},
            {"cause": "shrinkage: the error grows with the size (ASA / ABS / PA more than PLA)",
             "changes": [{"key": "filament_shrinkage_compensation_xy", "dir": "check"}, {"key": "filament_shrinkage_compensation_z", "dir": "check"}]},
            {"cause": "only the bottom edge is too wide",
             "changes": [{"key": "elefant_foot_compensation", "dir": "up", "step": 0.1}]},
        ]},
    "layer_shift": {
        "aliases": ["shifted layers", "offset layers", "skipped steps"],
        "looks_like": "the upper part is shifted sideways against the lower part",
        "causes": [
            {"cause": "nozzle hit a curled-up part or an obstacle",
             "check": "look for curled overhangs below the shift (see curling_overhangs)",
             "changes": [{"key": "retract_lift", "dir": "up", "step": 0.2}]},
            {"cause": "travels too fast for the mechanics",
             "changes": [{"key": "travel_speed", "dir": "down", "step": 20}]},
            {"cause": "mechanics: belts, pulleys, obstruction",
             "manual": "check belts and pulleys, nothing blocks the gantry; the printer may report a crash detection"},
        ]},
}

FILAMENT_FIELDS = ("filament_vendor", "filament_type", "temperature", "first_layer_temperature", "bed_temperature",
                   "first_layer_bed_temperature", "chamber_temperature", "chamber_minimal_temperature",
                   "filament_max_volumetric_speed", "filament_density", "filament_cost", "filament_spool_weight",
                   "filament_diameter", "filament_soluble", "filament_abrasive")

PURPOSES = {
    "strong": {
        "words": ("strong", "strength", "functional", "load", "mechanical", "sturdy", "robust", "stabil", "fest"),
        "materials": ("PETG", "ASA", "PC", "PLA"),
        "why_material": "PETG / ASA are tougher and less brittle than PLA; PC is the strongest but needs the "
                        "enclosure and a hot bed; PLA is stiff but brittle and softens at about 55 C",
        "preset": ("STRUCTURAL", 0.20),
        "settings": [("perimeters", "4", "strength comes mostly from the walls, not from infill (Prusa)"),
                     ("top_solid_layers", "5", "thicker skin carries load on the top face"),
                     ("bottom_solid_layers", "4", "same for the bottom face"),
                     ("fill_density", "25%", "more infill helps against compression"),
                     ("fill_pattern", "Gyroid", "strength in all directions, no crossing over the same spot")],
        "notes": ["Orient the part so the load does not pull the layers apart (orientation_suggest).",
                  "Layer adhesion is the weak axis of every FDM print."]},
    "outdoor": {
        "words": ("outdoor", "outside", "uv", "sun", "weather", "garden", "car", "draussen", "aussen", "garten"),
        "materials": ("ASA", "PETG"),
        "why_material": "ASA is UV and weather resistant and keeps its shape in summer heat; PETG is a "
                        "simpler second choice but fades and creeps in strong sun; PLA softens at about 55 C",
        "preset": ("STRUCTURAL", 0.20),
        "settings": [("perimeters", "3", "a dense outer shell keeps water out of the infill"),
                     ("top_solid_layers", "5", "closed, weather-tight top"),
                     ("fill_density", "20%", "enough for parts that live outside")],
        "notes": ["ASA needs the closed enclosure (CORE One: keep the door closed, preheat the chamber).",
                  "gcode_risk_report rates the warping risk before printing."]},
    "flexible": {
        "words": ("flexible", "flex", "soft", "tpu", "rubber", "elastic", "gummi", "weich"),
        "materials": ("FLEX",),
        "why_material": "TPU / TPE (PrusaSlicer type FLEX) bends and absorbs shocks; the shore hardness "
                        "(e.g. 90A, 98A) decides how soft the part is",
        "preset": ("BALANCED", 0.20),
        "settings": [("perimeters", "3", "walls define how stiff a flexible part feels"),
                     ("fill_density", "15%", "less infill = softer part"),
                     ("fill_pattern", "Gyroid", "springs evenly in all directions")],
        "notes": ["Speed is limited by the filament profile's max volumetric speed; keep it.",
                  "Dry TPU before printing; it takes up moisture quickly."]},
    "visual": {
        "words": ("visual", "quality", "pretty", "detail", "decor", "decoration", "display", "figure", "look",
                  "schoen", "deko"),
        "materials": ("PLA",),
        "why_material": "PLA prints the finest details and the cleanest surfaces with little warping",
        "preset": ("BALANCED", 0.15),
        "settings": [("seam_position", "Rear", "seam on the back side, out of view"),
                     ("fill_density", "15%", "decor parts need little infill"),
                     ("top_solid_layers", "6", "thin layers need more of them for a closed top")],
        "notes": ["For the finest detail there is the 0.10mm FAST DETAIL preset (much longer print).",
                  "Ironing smooths flat tops (Print Settings > Ironing), at the cost of time."]},
    "draft": {
        "words": ("draft", "prototype", "test", "quick", "rough", "fit", "entwurf"),
        "materials": ("PLA",),
        "why_material": "PLA is cheap, fast and forgiving for test parts",
        "preset": ("DRAFT", 0.28),
        "settings": [("perimeters", "2", "Prusa profiles never go below two walls"),
                     ("fill_density", "10%", "just enough to hold the top"),
                     ("top_solid_layers", "3", "fewer top layers at a thick layer height")],
        "notes": ["Draft layers show steps on curved surfaces; check fit, not looks."]},
    "vase": {
        "words": ("vase", "spiral", "lamp", "lampshade", "vase mode", "vasen"),
        "materials": ("PLA", "PETG"),
        "why_material": "PLA for looks, PETG when it must hold water or be less brittle",
        "preset": ("BALANCED", 0.20),
        "settings": [("perimeters", "1", "vase mode prints one continuous wall"),
                     ("top_solid_layers", "0", "the top stays open"),
                     ("fill_density", "0%", "no infill in vase mode"),
                     ("support_material", "off", "vase mode cannot print supports"),
                     ("support_material_enforce_layers", "0", "no enforced support layers"),
                     ("thin_walls", "off", "vase mode needs it off"),
                     ("spiral_vase", "on", "last: with the values above set first PrusaSlicer has nothing to "
                                          "correct and shows no question")],
        "notes": ["A single wall is fragile; use a larger nozzle or a wider extrusion width for strength.",
                  "If PrusaSlicer still asks about the vase settings, the MCP stops and you answer it."]},
    "speed": {
        "words": ("speed", "fast", "faster", "quickly", "schnell"),
        "materials": ("PLA", "PETG"),
        "why_material": "PLA takes the highest volumetric flow; PETG when the part must be tougher",
        "preset": ("SPEED", 0.25),
        "settings": [("perimeters", "2", "fewer walls, less time"),
                     ("fill_density", "10%", "infill is the largest time share in most parts")],
        "notes": ["The SPEED presets already raise speeds and accelerations; the limit is the filament's "
                  "max volumetric speed."]},
}

MATERIAL_ALIASES = {"TPU": "FLEX", "TPE": "FLEX", "ABS": "ABS", "PETG": "PETG", "PCTG": "PCTG"}
INSPECT_KEYS = ("printer_model", "printer_settings_id", "print_settings_id", "filament_settings_id",
                "nozzle_diameter", "filament_type", "layer_height", "first_layer_height", "perimeters",
                "top_solid_layers", "bottom_solid_layers", "fill_density", "fill_pattern", "support_material",
                "support_material_auto", "support_material_buildplate_only", "brim_width", "temperature",
                "first_layer_temperature", "bed_temperature", "chamber_temperature", "complete_objects")

_NUM = re.compile(r"-?\d+(?:\.\d+)?%?$")
_VECTOR_NUMERIC = ("Floats", "Ints", "Percents", "FloatsOrPercents", "Bools")
SLICE_MODELS = (".stl", ".3mf", ".obj", ".step", ".stp", ".amf")
SLICE_FORCED = {"post_process": "", "binary_gcode": "0"}
PLATE_MODELS = (".stl", ".3mf")
CORE_NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
RANGES_FILE = "Metadata/Prusa_Slicer_layer_config_ranges.xml"
HEIGHTS_FILE = "Metadata/Slic3r_PE_layer_heights_profile.txt"

# Settings PrusaSlicer offers inside a height range (object list > range > Add settings).
RANGE_CATEGORIES = {"layers and perimeters", "infill", "ironing", "fuzzy skin", "extrusion width", "extruders"}

# Entries of a PrusaSlicer project .3mf (names as in PrusaSlicer's 3mf.cpp)
MODEL_FILE = "3D/3dmodel.model"
MODEL_CONFIG_FILE = "Metadata/Slic3r_PE_model.config"
PROJECT_CONFIG_FILE = "Metadata/Slic3r_PE.config"
SLIC3RPE_NS = "http://schemas.slic3r.org/3mf/2017/06"
_XML_ATTR = re.compile(r'([\w:]+)="([^"]*)"')

# project_edit: kind -> (triangle attribute, version metadata, {mode: state}); first mode = default
PAINT_KINDS = {
    "supports": ("slic3rpe:custom_supports", "slic3rpe:FdmSupportsPaintingVersion", {"enforce": 1, "block": 2, "clear": 0}),
    "seam": ("slic3rpe:custom_seam", "slic3rpe:SeamPaintingVersion", {"enforce": 1, "block": 2, "clear": 0}),
    "fuzzy_skin": ("slic3rpe:fuzzy_skin", "slic3rpe:FuzzySkinPaintingVersion", {"on": 1, "clear": 0})}
PAINT_STATE_NAMES = {k: {s: m for m, s in v[2].items()} for k, v in PAINT_KINDS.items()}
PAINT_MAX_SPLITS = 200000  # stops a tiny resolution on a huge surface
# Directions seen from the front of the printer (front = towards the user = -Y).
FACINGS = {"front": (0, -1, 0), "back": (0, 1, 0), "left": (-1, 0, 0), "right": (1, 0, 0), "up": (0, 0, 1), "down": (0, 0, -1)}

# Settings an object may override: PrintObjectConfig + PrintRegionConfig of PrusaSlicer 2.9.8
# (PrintConfig.hpp); everything else (temperatures, skirt ...) only exists for the whole print.
OBJECT_KEYS = frozenset("""
automatic_infill_combination automatic_infill_combination_max_layer_height bottom_fill_pattern
bottom_solid_layers bottom_solid_min_thickness bridge_angle bridge_flow_ratio bridge_speed brim_separation
brim_type brim_width dont_support_bridges elefant_foot_compensation enable_dynamic_overhang_speeds
ensure_vertical_shell_thickness external_perimeter_extrusion_width external_perimeter_speed
external_perimeters_first extra_perimeters extra_perimeters_on_overhangs extrusion_width fill_angle
fill_density fill_pattern first_layer_acceleration_over_raft first_layer_speed_over_raft fuzzy_skin
fuzzy_skin_point_dist fuzzy_skin_thickness gap_fill_enabled gap_fill_speed infill_anchor infill_anchor_max
infill_every_layers infill_extruder infill_extrusion_width infill_only_where_needed infill_overlap
infill_speed interface_shells interlocking_beam interlocking_beam_layer_count interlocking_beam_width
interlocking_boundary_avoidance interlocking_depth interlocking_orientation ironing ironing_flowrate
ironing_spacing ironing_speed ironing_type layer_height min_bead_width min_feature_size
mmu_segmented_region_interlocking_depth mmu_segmented_region_max_width only_one_perimeter_first_layer
over_bridge_speed overhang_speed_0 overhang_speed_1 overhang_speed_2 overhang_speed_3 overhangs
perimeter_extruder perimeter_extrusion_width perimeter_generator perimeter_speed perimeters
raft_contact_distance raft_expansion raft_first_layer_density raft_first_layer_expansion raft_layers
scarf_seam_entire_loop scarf_seam_length scarf_seam_max_segment_length scarf_seam_on_inner_perimeters
scarf_seam_only_on_smooth scarf_seam_placement scarf_seam_start_height seam_position
seam_preferred_direction seam_preferred_direction_jitter slice_closing_radius slicing_mode
small_perimeter_speed solid_infill_below_area solid_infill_every_layers solid_infill_extruder
solid_infill_extrusion_width solid_infill_speed staggered_inner_seams support_material
support_material_angle support_material_auto support_material_bottom_contact_distance
support_material_bottom_interface_layers support_material_buildplate_only support_material_closing_radius
support_material_contact_distance support_material_enforce_layers support_material_extruder
support_material_extrusion_width support_material_interface_contact_loops
support_material_interface_extruder support_material_interface_layers support_material_interface_pattern
support_material_interface_spacing support_material_interface_speed support_material_pattern
support_material_spacing support_material_speed support_material_style support_material_synchronize_layers
support_material_threshold support_material_with_sheath support_material_xy_spacing support_tree_angle
support_tree_angle_slow support_tree_branch_diameter support_tree_branch_diameter_angle
support_tree_branch_diameter_double_wall support_tree_branch_distance support_tree_tip_diameter
support_tree_top_rate thick_bridges thin_walls top_fill_pattern top_infill_extrusion_width
top_one_perimeter_type top_solid_infill_speed top_solid_layers top_solid_min_thickness
wall_distribution_count wall_transition_angle wall_transition_filter_deviation wall_transition_length
wipe_into_infill wipe_into_objects xy_size_compensation
""".split())

# model_image: view -> (right, up, towards the viewer) as unit vectors; colours as RGB
_S2, _S3, _S6 = 2 ** -0.5, 3 ** -0.5, 6 ** -0.5
VIEWS = {"iso": ((_S2, _S2, 0), (-_S6, _S6, 2 * _S6), (_S3, -_S3, _S3)),
         "iso_back": ((-_S2, -_S2, 0), (_S6, -_S6, 2 * _S6), (-_S3, _S3, _S3)),
         "front": ((1, 0, 0), (0, 0, 1), (0, -1, 0)), "back": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
         "left": ((0, -1, 0), (0, 0, 1), (-1, 0, 0)), "right": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
         "top": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "bottom": ((-1, 0, 0), (0, 1, 0), (0, 0, -1))}
MODEL_COLOR = (200, 200, 205)
PAINT_COLORS = {("supports", 1): (60, 110, 255), ("supports", 2): (235, 60, 60), ("seam", 1): (40, 190, 90),
                ("seam", 2): (245, 150, 30), ("fuzzy_skin", 1): (170, 90, 220)}
MODEL_MAX_TRIS = 400000

# model_cut / model_split
CUT_MAX_TRIS = 600000
SPLIT_MAX_PARTS = 60
PIN_SIDES = 32  # corners of a pin and its hole

# Checkbox writes: longest wait for the redraw; pause between two readings while restoring values
CHECK_WAIT_S = 8.0
RESTORE_PAUSE_S = 1.2

# calibration_build
CALIB_BASE_H = 4.0      # mm below the first step (adhesion, start of the flow)
CALIB_MAX_FLOW = 60
CALIB_MAX_TEMP = 300    # deg C
CALIB_MAX_PA = 0.5      # s (M572 S), highest value a test may contain
CALIB_READ = {
    "max_flow": "Measure from the bed: small ridges mark the steps. Look for the height where the wall turns matt or rough, "
                "gets thin or shows gaps; everything below is fine. No change at all = limit not reached.",
    "temperature": "Compare the steps from the bed upwards: strings in the gap, sagging of the bridge, the nose overhang, gloss, and "
                   "how well layers hold (try to break a pillar). Note the height of the best step.",
    "pressure_lines": "Leave the print on the bed. Every line is printed slow, fast, slow; the ticks above and below show where the speed "
                      "changes, look there. Too low = thin or broken where it gets fast, a thick blob where it gets slow again. Too high = the "
                      "opposite: thick where it gets fast, thin or a gap where it gets slow. Best = the line with the same width all along. Its "
                      "number is the value in thousandths: 18 = 0.018.",
    "pressure_advance": "Look at the corners and at the seam (middle of the back wall); small ridges mark the steps. Too low = corners bulge, "
                        "gaps at the seam; too high = corners rounded or with gaps, wall thin before or after them. Note the height where the "
                        "corners are sharpest. Corners rough at all heights = heat, use the line test (pressure_lines).",
    "flow_tiles": "Count the notches in the front edge (tile 1 = one notch). Look at the top surfaces with light from the side and run a "
                  "finger over them. Too little = fine gaps between the lines, too much = rough, with ridges and material pushed up. Best = closed "
                  "and smooth. If several look the same, take the one with the least material that is still closed.",
    "flow_blocks": "Count the notches in the front edge (block 1 = one notch); they run down the whole side. Leave the rafts on. LOOK first, "
                   "with light from the side. Too little = the lines stand apart, with fine gaps. Too much = beads or ridges pushed up along the "
                   "edges, a blob in the corner where the infill starts, notches rounded off, side walls that bulge. Best = closed and even, "
                   "the single lines still just visible, sharp notches. Feel only after that: a slightly overfilled block can feel the "
                   "smoothest, almost ironed, because the surplus is smeared flat, so never choose by touch alone. The middle block is a "
                   "multiplier of 1.0; the last block has the value your filament preset holds now. The steps are coarse on purpose: "
                   "fine_test of the reading gives the finer row.",
    "retraction": "Leave the hairs on it. Look at the gap between the two posts against a light background. Grooves mark the sections, count from "
                  "the bottom (1 = lowest). Best = the LOWEST section without hairs, not the highest value: too much retraction causes gaps after "
                  "travels and can clog the nozzle. All sections alike = retraction is not the reason (moist filament, too hot): tile = 0.",
    "shrinkage": "Let it cool on the bed, remove the brim, wait 10 minutes. X arm = one bar on it, Y arm = two bars. Measure with a caliper, 6 mm or more "
                 "above the table, turn it a little and take the SMALLEST value, in this order: 1 X long, 2 X short (block, along the X arm), 3 Y long, "
                 "4 Y short (block, along the Y arm), 5 Z tall post, 6 Z post at the end of the X arm, 7 Z post at the end of the Y arm, 8 width of the "
                 "post on the X arm (across it), 9 width of the post on the Y arm (across it). Without the tall post leave out 5 to 7.",
    "ironing": "Count the notches in the front edge (tile 1 = one notch, front view). Look for the smoothest tile without ridges, "
               "scratches or smeared edges.",
    "first_layer": "One layer only. Leave it on the bed and count the notches in the front edge (tile 1 = one notch). Look at the surface with "
                   "light from the side. Too little = single lines with gaps between them, they come off easily. Too much = rough, with ridges, "
                   "thin see-through spots or scratches from the nozzle. Best = closed and smooth, the lines just touch. If two look the same, "
                   "take the one with less material. The nozzle height is the same for all tiles, only the amount differs."}
# Calibration session: tests per level, in this order (each one needs the results before it).
CALIB_LEVELS = {
    "quick": ("temperature", "pressure_advance"),
    "standard": ("temperature", "max_flow", "pressure_advance", "flow"),
    "thorough": ("temperature", "max_flow", "pressure_advance", "pressure_advance_fine", "flow", "flow_fine", "ironing"),
    # One test only, everything else stays as it is.
    "temperature": ("temperature",), "max_flow": ("max_flow",), "pressure_advance": ("pressure_advance",), "flow": ("flow",),
    "ironing": ("ironing",), "retraction": ("retraction",), "shrinkage": ("shrinkage",), "first_layer": ("first_layer",),
    # Same filament in another colour: only what a colour changes is tested again, the rest is taken over (like = ...).
    "recheck": ("temperature", "flow"),
    "complete": ("temperature", "max_flow", "pressure_advance", "pressure_advance_fine", "flow", "flow_fine", "ironing", "retraction", "shrinkage",
                 "first_layer")}
CALIB_ORDER = CALIB_LEVELS["complete"]  # every test, in the order they depend on each other
# Results that belong into the filament preset (pressure advance goes into its start G-code).
CALIB_VALUES = ("temperature", "filament_max_volumetric_speed", "extrusion_multiplier", "filament_retract_length",
                "filament_shrinkage_compensation_xy", "filament_shrinkage_compensation_z")
CALIB_READING = 0.04    # mm, assumed error of one caliper reading on a printed part (95 %)
# Problem mode: which tests help with a defect (diagnose_print), most useful first.
PROBLEM_TESTS = {
    "stringing": (("retraction", "finds the shortest retraction without hairs"), ("temperature", "a hot nozzle oozes more")),
    "under_extrusion": (("max_flow", "the nozzle may not melt fast enough"), ("flow", "too little filament everywhere")),
    "over_extrusion": (("flow", "too much filament"),),
    "sagging_bridges": (("temperature", "the tower has a bridge at every step"),),
    "curling_overhangs": (("temperature", "the tower has an overhang at every step"),),
    "zits_blobs": (("pressure_advance", "pressure left at the end of a line makes blobs"), ("retraction", "blobs where a travel starts or ends")),
    "bulging_corners": (("pressure_advance", "matches the pressure in the nozzle to the speed"), ("flow", "too much filament shows at corners first")),
    "top_surface_gaps": (("flow", "too little filament leaves gaps between the lines"), ("ironing", "for the finish, when the surface is closed")),
    "weak_layers": (("temperature", "break the posts of the tower: which step holds best?"), ("max_flow", "too fast for the nozzle = cold, weak layers")),
    "wrong_dimensions": (("flow", "do this first: walls too thick or too thin"), ("shrinkage", "true shrinkage in X, Y and Z")),
    "poor_adhesion": (("first_layer", "shows whether the first layer is pressed on enough"),),
    "elephant_foot": (("first_layer", "a first layer that is pressed on too much widens the foot"),)}
# Pressure advance test: (nozzle up to mm, end, step), start 0; about twice Prusa's PLA values for that nozzle.
CALIB_PA_RANGE = ((0.25, 0.18, 0.015), (0.3, 0.12, 0.01), (0.4, 0.06, 0.005), (0.6, 0.039, 0.003), (9.9, 0.026, 0.002))
CALIB_WHY = {
    "temperature": "best nozzle temperature: strings, bridges, overhangs, layer strength",
    "max_flow": "how much filament per second the nozzle can melt",
    "pressure_advance": "clean corners: pressure in the nozzle matched to speed changes",
    "pressure_advance_fine": "the same test in smaller steps around the first result",
    "flow": "right amount of filament: closed top surfaces, true dimensions",
    "flow_fine": "the same tiles in steps of 0.5 %",
    "ironing": "smoothest top surface (a print setting, not part of the filament preset)",
    "retraction": "no hairs between separate parts, with as little retraction as possible",
    "shrinkage": "true dimensions of large parts (needs a caliper, about 2 h with the tall post)",
    "first_layer": "is the first layer pressed on right? (one layer, a few minutes; a printer setting, not part of the filament preset)"}
# Which test measures a step of the guided calibration (default: the one with the same name). Lines on the bed
# instead of the tower: on the tower heat rounded the corners from 9 mm on (first real print, 2026-12-24).
CALIB_KIND = {"pressure_advance": "pressure_lines", "pressure_advance_fine": "pressure_lines", "flow": "flow_tiles", "flow_fine": "flow_tiles"}
CALIB_FLOW_FINE = {"start": -1.5, "end": 1.5, "step": 0.5}  # % around the result of the first flow test

# Flow blocks (kind flow_blocks): thick solid blocks, each on its own raft, printed one after another.
# height = thickness of a block (mm), raft_layers = layers between bed and block, step = default change of the
# flow per block (%), margin = added to the head clearance radius between two blocks (mm), edge = distance of a
# raft to the edge of the bed (mm), max = most blocks in one test, side = edge length of a block (mm).
CALIB_BLOCK = {"height": 5.0, "raft_layers": 4, "step": 5.0, "margin": 2.0, "edge": 3.0, "max": 9, "side": 26.0}
CALIB_SUPPORT = ("Support material", "Support material interface")  # features a raft is made of
# Settings of a filament preset by name, used when the selected presets cannot be read (filament_keys), and
# the entries of a preset that are no print settings.
FILAMENT_BY_NAME = ("temperature", "first_layer_temperature", "bed_temperature", "first_layer_bed_temperature", "chamber_temperature",
                    "chamber_minimal_temperature", "idle_temperature", "extrusion_multiplier", "cooling", "fan_always_on", "min_fan_speed",
                    "max_fan_speed", "bridge_fan_speed", "disable_fan_first_layers", "full_fan_speed_layer", "fan_below_layer_time",
                    "slowdown_below_layer_time", "min_print_speed", "start_filament_gcode", "end_filament_gcode", "enable_dynamic_fan_speeds",
                    "overhang_fan_speed_0", "overhang_fan_speed_1", "overhang_fan_speed_2", "overhang_fan_speed_3")
FILAMENT_META = ("inherits", "alias", "renamed_from", "filament_settings_id", "compatible_printers", "compatible_printers_condition",
                 "compatible_prints", "compatible_prints_condition")
CALIB_LINES = {"slow": 20.0, "fast": 40.0, "pitch": 6.5, "slow_speed": 20, "max_speed": 150, "flow_share": 0.8}  # mm, mm/s
# Digits next to the lines: polylines in a 1 x 1 box (x to the right, y up).
CALIB_DIGITS = {
    "0": (((0, 0), (1, 0), (1, 1), (0, 1), (0, 0)),), "1": (((.5, 0), (.5, 1)),), "2": (((0, 1), (1, 1), (1, .5), (0, .5), (0, 0), (1, 0)),),
    "3": (((0, 1), (1, 1), (1, 0), (0, 0)), ((.2, .5), (1, .5))), "4": (((0, 1), (0, .5), (1, .5)), ((1, 1), (1, 0))),
    "5": (((1, 1), (0, 1), (0, .5), (1, .5), (1, 0), (0, 0)),), "6": (((1, 1), (0, 1), (0, 0), (1, 0), (1, .5), (0, .5)),),
    "7": (((0, 1), (1, 1), (1, 0)),), "8": (((0, .5), (0, 0), (1, 0), (1, 1), (0, 1), (0, .5), (1, .5)),),
    "9": (((1, .5), (0, .5), (0, 1), (1, 1), (1, 0), (0, 0)),)}
# Calibration preset (calibration_preset): versions in the filament notes. blank = copy of the base without any
# data, data = values of the data sheet in; each calibration step raises the last number (0.1.1, 0.1.2 ...);
# final = all steps done and the control print fits.
PRESET_VERSIONS = {"blank": "0.0.1", "data": "0.1.0", "final": "1.0.0"}
PRESET_VERSION_LINE = "SliceMate preset v"  # start of a version line in the filament notes
PRESET_TEMP_STEP = 5  # deg C: rounding of the middle of a data sheet range (only used when the base preset has no value)
# Fields of a data sheet with one value -> (filament setting, unit for the notes).
PRESET_DATA = {"density": ("filament_density", "g/cm3"), "diameter": ("filament_diameter", "mm"), "cost_per_kg": ("filament_cost", "per kg"),
               "spool_weight": ("filament_spool_weight", "g"), "max_flow": ("filament_max_volumetric_speed", "mm3/s"),
               "chamber": ("chamber_temperature", "deg C")}
# Temperature ranges of a data sheet -> (setting, its first-layer setting, name in the notes).
PRESET_RANGES = {"nozzle": ("temperature", "first_layer_temperature", "nozzle"), "bed": ("bed_temperature", "first_layer_bed_temperature", "bed")}
CALIB_PA_MARK = "; SliceMate calibration"  # ends the line filament_preset_create adds to the start G-code
# Names of the calibrated values in the report (calibration_report).
CALIB_NAMES = {"temperature": "Nozzle temperature (deg C)", "filament_max_volumetric_speed": "Max volumetric flow (mm3/s)",
               "pressure_advance": "Pressure advance (s)", "extrusion_multiplier": "Extrusion multiplier",
               "filament_retract_length": "Retraction length (mm)", "filament_shrinkage_compensation_xy": "Shrinkage compensation XY (%)",
               "filament_shrinkage_compensation_z": "Shrinkage compensation Z (%)"}
# The only paths patuner_call may ask PATuner for: its settings, the lists of saved runs and their analysis.
PATUNER_PATHS = re.compile(r"/api/(config|runs|flow/runs|runs/run_\d+\.npz/analyse|flow/runs/flow_\d+\.npz/analyse)")
PRINTABLES_API = "https://api.printables.com/graphql/"
PRINTABLES_MEDIA = "https://media.printables.com/"
PRINTABLES_WEB = "https://www.printables.com/model/"
PRINTABLES_FILE_HOSTS = ("files.printables.com", "media.printables.com")
PRINTABLES_ORDER = ("best_match", "popular", "rating", "latest", "makes_count")
PRINTABLES_FILE_TYPES = {"stls": "stl", "gcodes": "gcode", "slas": "sla", "otherFiles": "other"}
PRINTABLES_NOTE = "Printables via its unofficial web API: results as the website shows them, the API may change"
_P_SEARCH = """query SearchModels($query: String!, $limit: Int, $ordering: SearchChoicesEnum) {
  searchPrints2(query: $query, printType: print, limit: $limit, ordering: $ordering) { totalCount items {
    id name slug likesCount downloadCount makesCount ratingAvg ratingCount datePublished price premium nsfw
    license { name } category { name } tags { name } image { filePath } user { publicUsername } } } }"""

_P_DETAIL = """query ModelDetail($id: ID!) { print(id: $id) {
  id name slug summary description datePublished downloadCount likesCount makesCount ratingAvg price premium nsfw
  printDuration numPieces weight nozzleDiameters layerHeights filesType license { name abbreviation }
  category { path { name } } tags { name } materials { name } printer { name } user { publicUsername }
  images { filePath } stls { id name fileSize } gcodes { id name fileSize } slas { id name fileSize }
  otherFiles { id name fileSize } } }"""

# Slicer.MODES: GUI mode names
MODES = ["beginner", "normal", "expert"]          # GUI names, low to high

# Slicer.MANUAL_MODE
MANUAL_MODE = {"simple": 0, "advanced": 1, "expert": 2}  # manual 'mode' -> rank

# Slicer.MULTILINE_PREVIEW
MULTILINE_PREVIEW = 5  # lines shown for G-code / notes fields

# Slicer.SKIP_LINES
SKIP_LINES = ("system presets", "user presets", "add/remove", "add / remove", "template",
              "incompatible", "physical printer")

# Slicer.INFILL_100_OK (dependency-aware batches)
# Patterns PrusaSlicer accepts at 100 % infill without asking to switch to Rectilinear.
INFILL_100_OK = ("rectilinear", "alignedrectilinear", "monotonic", "monotoniclines", "concentric",
                 "hilbertcurve", "archimedeanchords", "octagramspiral")

# Slicer.FEEDBACK_KEYS
FEEDBACK_KEYS = ("layer_height", "perimeters", "top_solid_layers", "bottom_solid_layers", "fill_density",
                 "fill_pattern", "temperature", "bed_temperature", "support_material", "brim_width")

# Feedback insights (#46): a rating from FEEDBACK_GOOD up counts as good, down to FEEDBACK_POOR as poor;
# a setting value or an issue is only named when it was seen in at least FEEDBACK_MIN_PRINTS prints.
FEEDBACK_GOOD = 4
FEEDBACK_POOR = 2
FEEDBACK_MIN_PRINTS = 2

# Default settings of the headless tools (#50): True = the presets selected in PrusaSlicer (print, filament,
# printer from %APPDATA%\PrusaSlicer, merged into SELECTED_FILE); False = the newest export, as before 2.7.1.
CONFIG_FROM_PRESETS = True
SELECTED_FILE = PROFILE_DIR / "_selected_presets.ini"
PRESET_KINDS = ("printer", "filament", "print")

# Stand check (#47): lean angle in degrees (how far a part can tilt before its centre of mass leaves
# the outline of what touches the bed) below which printability_check reports a high / medium finding.
STAND_HIGH_DEG = 8.0
STAND_MEDIUM_DEG = 15.0

# Plate fill (#48): plate_fill never tries more copies than this.
PLATE_FILL_MAX = 100

# Strength by load (#49): PrusaSlicer values per level, and what each kind of load changes
# (added to the level's numbers; 'pattern' replaces the infill pattern). MCP guidance, not official values.
STRENGTH_LEVELS = {"light": {"perimeters": 3, "top_solid_layers": 4, "bottom_solid_layers": 3, "fill_density": 15},
                   "firm": {"perimeters": 4, "top_solid_layers": 5, "bottom_solid_layers": 4, "fill_density": 25},
                   "heavy": {"perimeters": 6, "top_solid_layers": 6, "bottom_solid_layers": 5, "fill_density": 40}}
STRENGTH_LOADS = {
    "any": {"words": ("any", "all", "mixed", "general", "unknown"), "pattern": "Gyroid", "change": {},
            "why": "load from changing directions: Gyroid is equally stiff in all directions",
            "orient": None},
    "press": {"words": ("press", "pressure", "compression", "weight", "clamp", "stack", "druck"), "pattern": "Cubic",
              "change": {"top_solid_layers": 1, "bottom_solid_layers": 1, "fill_density": 10},
              "why": "pressing load goes in through the top and bottom faces and is carried by the infill: thicker faces, denser Cubic infill",
              "orient": "let the load press onto the layers (from the top), not sideways against thin walls"},
    "bend": {"words": ("bend", "bending", "lever", "hook", "bracket", "arm", "biegung"), "pattern": "Gyroid",
             "change": {"perimeters": 1},
             "why": "in bending the outer skin carries the stress, like the flanges of a beam: one more wall helps more than infill",
             "orient": "lay the long side flat on the bed, so the layers run along the arm and not across it"},
    "pull": {"words": ("pull", "tension", "hang", "hanging", "tie", "zug"), "pattern": "Gyroid",
             "change": {"perimeters": 1},
             "why": "a pulling load is carried by continuous lines: more walls; infill adds little",
             "orient": "the pull must run along the layers: across the layers a print holds only a fraction of it"},
    "twist": {"words": ("twist", "torsion", "torque", "shaft", "knob", "drehung"), "pattern": "Gyroid",
              "change": {"perimeters": 2},
              "why": "twisting is carried almost only by the outer shell: two more walls",
              "orient": "print the axis of rotation upright only for short parts; a long shaft lying down keeps its layers along the axis"},
    "impact": {"words": ("impact", "shock", "hit", "drop", "knock", "schlag"), "pattern": "Gyroid",
               "change": {"perimeters": 1},
               "why": "a knock is spread by tough walls and a pattern without straight break lines: one more wall, Gyroid",
               "orient": "avoid thin necks across the layers; PETG or ASA take a knock better than PLA"}}

# Slicer.MANIP_LABELS: rows of the Object manipulation panel
MANIP_LABELS = {"position": "Position", "scale": "Scale factors", "size": "Size"}

# Slicer.MENU_SAFE (menu bar)
# Only view changes / tab switches / info windows run without confirmation.
MENU_SAFE = ("window/plater tab", "window/print settings tab", "window/filament settings tab",
             "window/printer settings tab", "window/3d", "window/preview", "window/shape gallery",
             "window/compare presets", "window/print host upload queue",
             "view/", "edit/select all", "edit/deselect all", "edit/search", "edit/copy",
             "help/keyboard shortcuts", "help/show tip of the day", "help/about prusaslicer",
             "help/system info", "file/g-code preview", "file/(re)slice now")

# BridgeRule.CELL
BRIDGE_CELL = 1.0      # mm, occupancy grid of the layer below

# BridgeRule.STEP
BRIDGE_STEP = 0.5      # mm, sampling step when marking the layer below (2 samples per cell)

# BridgeRule.PROBE
BRIDGE_PROBE = 0.25    # mm, sampling step along a bridge line


# =============================================================================================
# RUNTIME STATE (one server process)
# =============================================================================================
# One GUI operation at a time: concurrent tool calls would interleave inputs in PrusaSlicer.
GUI_LOCK = threading.RLock()
_MANUAL = None
_OCR = {"pool": None, "engine": None}  # one OCR thread + engine per process
RISK_SEEN = {}  # file_version() -> short result of the last risk report (this server process only)
_PENDING_CODES = {}  # fingerprint -> {"code", "expires", "tries"}; lives as long as the server process
UPLOADS = {}                  # file name -> upload record of this server process (newest per name)
_FIL_CACHE = {}  # base folder -> (mtimes key, list of profiles)
SLICE_JOBS = {}  # job id -> record (this server process only)


# =============================================================================================
# Numbers independent of regional settings (decimal comma or point)
# =============================================================================================
# PrusaSlicer files always use a decimal POINT and the comma as list separator ('0.4,0.4' = two
# extruders). Input from people (tool arguments, CLI, German Windows) and OCR text may carry a
# decimal COMMA ('0,2', '33,9'). Python's float() ignores the Windows locale (point only), so the
# conversion is explicit: a single value may use either separator; lists are never touched.


def dec_point(v):
    """'0,2' -> '0.2', '15,5 %' -> '15.5%' for ONE number with a decimal comma; anything else
    (a list such as '0.4,0.4', text, numbers with a point) is returned unchanged as text."""
    t = str(v).strip()
    m = _DEC_COMMA.match(t)
    return f"{m.group(1)}.{m.group(2)}{(m.group(3) or '').lower()}" if m else t


def to_float(v, name="value"):
    """Float from a number or a text with decimal comma or point ('0,339', '0.339', '1.234,5',
    '1,234.5', '15 %', '0.2 mm'). Raises ValueError with the name for anything else."""
    if isinstance(v, bool):
        raise ValueError(f"{name}: not a number: {v!r}")
    if isinstance(v, (int, float)):
        return float(v)
    t = re.sub(r"[\s\u00a0\u202f']", "", str(v or ""))
    t = re.sub(r"(?i)(%|mm|\u00b0c|ct|eur|w|kwh)$", "", t)
    if "," in t and "." in t:
        # Both present: the LAST one is the decimal separator, the other groups thousands.
        dec = "," if t.rfind(",") > t.rfind(".") else "."
        t = t.replace("." if dec == "," else ",", "").replace(",", ".")
    elif t.count(",") == 1:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        raise ValueError(f"{name}: not a number: {v!r} (use 0.2 or 0,2)") from None


# =============================================================================================
# Manual (offline reference, no PrusaSlicer needed)
# =============================================================================================
# prusaslicer_manual.json is the offline reference of every setting: type, unit, limits, enum
# values, the GUI place (tab / page), 'enabled_when' dependencies and notes. It is generated from
# PrusaSlicer's own option definitions (manual_builder/), loaded lazily once per process and used
# for explanations, typo suggestions, value conversion (to_ini_value) and the dependency order of
# batches. Nothing here needs a running PrusaSlicer.


def manual():
    """Combined reference: official 2.9.8 definitions + dependency rules + GUI location + notes.
    Loaded once per process from prusaslicer_manual.json next to this script."""
    # Lazy load: the manual is ~1 MB of JSON and only needed by tools that look keys up.
    global _MANUAL
    if _MANUAL is None:
        if not MANUAL_FILE.exists():
            raise FileNotFoundError(f"Manual file missing: {MANUAL_FILE}")
        _MANUAL = json.loads(MANUAL_FILE.read_text(encoding="utf-8"))
    return _MANUAL


def manual_entry(key):
    """Look up a setting; 'retract_length[0]' falls back to 'retract_length'. Returns (key, entry)."""
    st = manual()["settings"]
    # Try the exact key first, then without the extruder index ('retract_length[0]' -> 'retract_length').
    for k in (key, re.sub(r"\[\d+\]$", "", key)):
        if k in st:
            return k, st[k]
    return None, None


def suggest_keys(key, n=4):
    """Close key names for typos (difflib), else a word search."""
    import difflib
    # Typo first (fill_densty -> fill_density); if nothing is close, treat the input as words to search.
    close = difflib.get_close_matches(key, list(manual()["settings"]), n=n, cutoff=0.7)
    return close or [r["key"] for r in search_manual(key.replace("_", " "), n)]


def search_manual(query, limit=10):
    """Rank settings by query words in key (x3), label (x2), description/category/notes (x1);
    bonus when all words occur."""
    # Split the query into words; single letters are noise.
    words = [w for w in re.split(r"\W+", query.lower()) if len(w) > 1]
    hits = []
    for k, e in manual()["settings"].items():
        # All searchable text of one setting in one lower-case string.
        hay = " ".join(str(e.get(f, "")) for f in ("label", "description", "category", "claude_note")).lower()
        sc = sum(3 for w in words if w in k.lower()) + sum(2 for w in words if w in str(e.get("label", "")).lower()) \
            + sum(1 for w in words if w in hay)
        if sc and all(w in (k.lower() + " " + hay) for w in words):
            sc += 5
        if sc:
            hits.append((sc, k, e))
    # Best score first; the summary is cut so a search result stays small.
    hits.sort(key=lambda h: -h[0])
    return [{"key": k, "label": e.get("label"), "where": e.get("gui"), "summary": (e.get("description") or "")[:160]}
            for _, k, e in hits[:limit]]


# =============================================================================================
# Win32 API declarations (64-bit). Explicit argtypes avoid truncated handles/pointers.
# =============================================================================================
# ctypes needs exact argument and return types on 64-bit Windows: without them handles and
# pointers are passed as 32-bit ints and get truncated (random failures, hard to debug). Add a
# declaration here before calling any new user32 / gdi32 / kernel32 function.
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
try:
    # Per-monitor DPI aware v2: window rectangles in physical pixels on every monitor.
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception:
    pass

# Without argtypes ctypes passes handles as 32-bit ints, which breaks on 64-bit Windows.
HWND, VP = wt.HWND, ctypes.c_void_p
EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, HWND, wt.LPARAM)
user32.EnumWindows.argtypes = [EnumProc, wt.LPARAM]
user32.EnumChildWindows.argtypes = [HWND, EnumProc, wt.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [HWND, ctypes.POINTER(wt.DWORD)]
user32.GetClassNameW.argtypes = [HWND, wt.LPWSTR, ctypes.c_int]
user32.SendMessageW.argtypes = [HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.SendMessageW.restype = wt.LPARAM
user32.PostMessageW.argtypes = [HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.IsWindowVisible.argtypes = [HWND]
user32.IsWindow.argtypes = [HWND]
user32.IsWindowEnabled.argtypes = [HWND]
user32.IsIconic.argtypes = [HWND]
user32.RedrawWindow.argtypes = [HWND, ctypes.c_void_p, ctypes.c_void_p, wt.UINT]
user32.ShowWindow.argtypes = [HWND, ctypes.c_int]
user32.GetParent.argtypes = [HWND]
user32.GetParent.restype = HWND
user32.GetWindowRect.argtypes = [HWND, ctypes.POINTER(wt.RECT)]
user32.GetClientRect.argtypes = [HWND, ctypes.POINTER(wt.RECT)]
user32.GetWindowLongW.argtypes = [HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.GetDpiForWindow.argtypes = [HWND]
user32.GetDpiForWindow.restype = wt.UINT
user32.PrintWindow.argtypes = [HWND, VP, wt.UINT]
user32.GetDC.argtypes = [HWND]
user32.GetDC.restype = VP
user32.ReleaseDC.argtypes = [HWND, VP]
user32.GetMenu.argtypes = [HWND]
user32.GetMenu.restype = VP
user32.GetMenuItemCount.argtypes = [VP]
user32.GetMenuStringW.argtypes = [VP, wt.UINT, wt.LPWSTR, ctypes.c_int, wt.UINT]
user32.GetSubMenu.argtypes = [VP, ctypes.c_int]
user32.GetSubMenu.restype = VP
user32.GetMenuItemID.argtypes = [VP, ctypes.c_int]
user32.GetMenuItemID.restype = wt.UINT
user32.GetMenuState.argtypes = [VP, wt.UINT, wt.UINT]
user32.GetMenuState.restype = wt.UINT
# GDI: memory device contexts and bitmaps for PrintWindow captures.
gdi32.CreateCompatibleDC.argtypes = [VP]
gdi32.CreateCompatibleDC.restype = VP
gdi32.CreateCompatibleBitmap.argtypes = [VP, ctypes.c_int, ctypes.c_int]
gdi32.CreateCompatibleBitmap.restype = VP
gdi32.SelectObject.argtypes = [VP, VP]
gdi32.SelectObject.restype = VP
gdi32.DeleteObject.argtypes = [VP]
gdi32.DeleteDC.argtypes = [VP]
gdi32.GetDIBits.argtypes = [VP, VP, wt.UINT, wt.UINT, VP, VP, wt.UINT]
gdi32.StretchBlt.argtypes = [VP, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                             VP, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.DWORD]
gdi32.SetStretchBltMode.argtypes = [VP, ctypes.c_int]
user32.ClientToScreen.argtypes = [HWND, ctypes.POINTER(wt.POINT)]
# kernel32: memory inside the PrusaSlicer process (see class Remote).
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = VP
kernel32.VirtualAllocEx.argtypes = [VP, VP, ctypes.c_size_t, wt.DWORD, wt.DWORD]
kernel32.VirtualAllocEx.restype = VP
kernel32.VirtualFreeEx.argtypes = [VP, VP, ctypes.c_size_t, wt.DWORD]
kernel32.WriteProcessMemory.argtypes = [VP, VP, VP, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
kernel32.ReadProcessMemory.argtypes = [VP, VP, VP, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
kernel32.CloseHandle.argtypes = [VP]
# Learning mode: the frame drawn around a setting (class SettingFrame).
WndProc = ctypes.WINFUNCTYPE(wt.LPARAM, HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
user32.DefWindowProcW.argtypes = [HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.DefWindowProcW.restype = wt.LPARAM
user32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_int, HWND, VP, VP, VP]
user32.CreateWindowExW.restype = HWND
user32.DestroyWindow.argtypes = [HWND]
user32.SetWindowPos.argtypes = [HWND, HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
user32.SetWindowRgn.argtypes = [HWND, VP, wt.BOOL]
user32.SetLayeredWindowAttributes.argtypes = [HWND, wt.DWORD, ctypes.c_ubyte, wt.DWORD]
user32.WindowFromPoint.argtypes = [wt.POINT]
user32.WindowFromPoint.restype = HWND
user32.PeekMessageW.argtypes = [ctypes.POINTER(wt.MSG), HWND, wt.UINT, wt.UINT, wt.UINT]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]
gdi32.CreateRectRgn.argtypes = [ctypes.c_int] * 4
gdi32.CreateRectRgn.restype = VP
gdi32.CombineRgn.argtypes = [VP, VP, VP, ctypes.c_int]
gdi32.CreateSolidBrush.argtypes = [wt.DWORD]
gdi32.CreateSolidBrush.restype = VP
kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = VP


def truthy(value):
    """'on', 'true', '1', 'yes', 'ja' -> True. Used for checkbox values."""
    return str(value).strip().lower() in TRUE_WORDS


# =============================================================================================
# Basic window helpers
# =============================================================================================
# Small, stateless helpers on window handles (hwnd): text, class name, rectangle, visibility,
# enabled state, child windows, and POSTED input (click, key, wheel) that goes into PrusaSlicer's
# message queue without touching the real mouse or keyboard. Also the picture tools: capture()
# and capture_fit() (PrintWindow into a memory bitmap), png_bytes() (a minimal PNG encoder, so no
# image library is needed), and the OCR pipeline (ocr_lines, _fix_selection, unskew_rect,
# classify_object_rows) that turns window pictures into text rows with positions.
def cls(h):
    """Window class name (Edit, Button, wxWindowNR, SysTreeView32, ...)."""
    b = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(h, b, 64)
    return b.value


def text(h):
    """Full window text of another process' control (no length limit)."""
    # Ask for the length first, so long texts (G-code fields) are not cut at a fixed buffer size.
    n = user32.SendMessageW(h, WM_GETTEXTLENGTH, 0, 0)
    b = ctypes.create_unicode_buffer(max(1, n) + 1)
    user32.SendMessageW(h, WM_GETTEXT, len(b), ctypes.addressof(b))
    return b.value


def rect(h):
    """Window rectangle in physical screen pixels (may be negative on a left/upper monitor)."""
    r = wt.RECT()
    user32.GetWindowRect(h, ctypes.byref(r))
    return r


def client_size(h):
    """Client area (inside border) in physical pixels: the coordinate space for click()."""
    r = wt.RECT()
    user32.GetClientRect(h, ctypes.byref(r))
    return r.right, r.bottom


def shown(h):
    """Visible AND has a real size (hidden tabs keep visible-flagged 0x0 windows)."""
    if not h or not user32.IsWindow(h) or not user32.IsWindowVisible(h):
        return False
    r = rect(h)
    return (r.right - r.left) > 0 and (r.bottom - r.top) > 0


def is_enabled(h):
    """Field usable? Check the control and its direct parent (combo boxes disable the parent only)."""
    p = user32.GetParent(h)
    return bool(user32.IsWindowEnabled(h)) and (not p or bool(user32.IsWindowEnabled(p)))


def is_multiline(h):
    """Multi-line edit (Custom G-code, Notes): Enter would insert a line break."""
    return cls(h) == "Edit" and bool(user32.GetWindowLongW(h, -16) & ES_MULTILINE)


def children(parent):
    """All descendant windows (recursive)."""
    out = []
    cb = EnumProc(lambda h, l: out.append(h) or True)
    user32.EnumChildWindows(parent, cb, 0)
    return out


def top_windows(pid):
    """Top-level windows of a process (main window, popups, dialogs, tooltip windows)."""
    out = []

    def f(h, l):
        """EnumWindows callback: collect windows of the given process."""
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid:
            out.append(h)
        return True
    user32.EnumWindows(EnumProc(f), 0)
    return out


def click(h, x, y):
    """Simulated left click at CLIENT coordinates of h, posted to h only (real mouse untouched)."""
    # lParam packs x (low word) and y (high word) of the click position.
    lp = ((y & 0xFFFF) << 16) | (x & 0xFFFF)
    user32.PostMessageW(h, WM_MOUSEMOVE, 0, lp)
    # Down and up are separated by a short pause, otherwise wx may not register a click.
    user32.PostMessageW(h, WM_LBUTTONDOWN, 1, lp)
    time.sleep(0.12)
    user32.PostMessageW(h, WM_LBUTTONUP, 0, lp)


def key(h, vk, sc):
    """Posted key press (no focus needed). Enter also gets a WM_CHAR so wx sees EVT_TEXT_ENTER."""
    # lParam as Windows builds it: repeat count 1 + scan code; key-up adds the previous-state and transition bits.
    user32.PostMessageW(h, WM_KEYDOWN, vk, 1 | (sc << 16))
    if vk == 0x0D:
        user32.PostMessageW(h, WM_CHAR, vk, 1 | (sc << 16))
    user32.PostMessageW(h, WM_KEYUP, vk, 0xC0000001 | (sc << 16))


def wheel(h, notches):
    """Posted mouse wheel over the centre of h. notches > 0 = down. lParam is SCREEN coordinates,
    masked to 16 bit so negative coordinates (monitor left of primary) work."""
    r = rect(h)
    x, y = (r.left + r.right) // 2, (r.top + r.bottom) // 2
    # 120 = one wheel notch; negative = towards the user = scroll down.
    delta = (-120 * notches) & 0xFFFF
    user32.PostMessageW(h, WM_MOUSEWHEEL, delta << 16, ((y & 0xFFFF) << 16) | (x & 0xFFFF))


def capture(h, scale=1):
    """Background image of a window via PrintWindow (works on any monitor, behind other windows).
    scale > 1 enlarges it (HALFTONE) for OCR on low-DPI monitors. Returns (w, h, BGRA bytes)."""
    r = rect(h)
    w, hh = r.right - r.left, r.bottom - r.top
    if w <= 0 or hh <= 0:
        raise RuntimeError("control has no visible size (cannot capture)")
    # Screen DC only as a template for compatible memory DCs; nothing is read from the screen.
    sdc = user32.GetDC(None)
    mdc = gdi32.CreateCompatibleDC(sdc)
    bmp = gdi32.CreateCompatibleBitmap(sdc, w, hh)
    try:
        old = gdi32.SelectObject(mdc, bmp)
        user32.PrintWindow(h, mdc, 2)  # PW_RENDERFULLCONTENT
        gdi32.SelectObject(mdc, old)
        # Optional enlargement: Windows OCR misses small text on 100-125 % monitors.
        if scale > 1:
            W, H = w * scale, hh * scale
            bdc = gdi32.CreateCompatibleDC(sdc)
            big = gdi32.CreateCompatibleBitmap(sdc, W, H)
            old2 = gdi32.SelectObject(bdc, big)
            old1 = gdi32.SelectObject(mdc, bmp)
            gdi32.SetStretchBltMode(bdc, 4)  # HALFTONE
            gdi32.StretchBlt(bdc, 0, 0, W, H, mdc, 0, 0, w, hh, 0x00CC0020)  # SRCCOPY
            gdi32.SelectObject(mdc, old1)
            gdi32.SelectObject(bdc, old2)
            gdi32.DeleteDC(bdc)
            gdi32.DeleteObject(bmp)
            bmp, w, hh = big, W, H
        bih = struct.pack("<iiiHHiiiiii", 40, w, -hh, 1, 32, 0, 0, 0, 0, 0, 0)  # 32-bit, top-down
        bi = ctypes.create_string_buffer(bih, 44)
        px = ctypes.create_string_buffer(w * hh * 4)
        gdi32.GetDIBits(mdc, bmp, 0, hh, px, bi, 0)
        return w, hh, px.raw
    finally:
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mdc)
        user32.ReleaseDC(None, sdc)


def capture_fit(h, max_w=1600):
    """PrintWindow image of h scaled down (GDI HALFTONE) to at most max_w pixels wide.
    Returns (w, h, BGRA bytes)."""
    r = rect(h)
    w, hh = r.right - r.left, r.bottom - r.top
    if w <= 0 or hh <= 0:
        raise RuntimeError("window has no visible size (cannot capture)")
    # Only ever scale down (screenshots for Claude), never up.
    k = min(1.0, max_w / w)
    W, H = max(1, int(w * k)), max(1, int(hh * k))
    sdc = user32.GetDC(None)
    mdc, bdc = gdi32.CreateCompatibleDC(sdc), gdi32.CreateCompatibleDC(sdc)
    bmp, small = gdi32.CreateCompatibleBitmap(sdc, w, hh), gdi32.CreateCompatibleBitmap(sdc, W, H)
    try:
        o1 = gdi32.SelectObject(mdc, bmp)
        user32.PrintWindow(h, mdc, 2)  # PW_RENDERFULLCONTENT (also OpenGL canvases)
        o2 = gdi32.SelectObject(bdc, small)
        gdi32.SetStretchBltMode(bdc, 4)  # HALFTONE = smooth downscale
        gdi32.StretchBlt(bdc, 0, 0, W, H, mdc, 0, 0, w, hh, 0x00CC0020)
        gdi32.SelectObject(mdc, o1)
        gdi32.SelectObject(bdc, o2)
        bi = ctypes.create_string_buffer(struct.pack("<iiiHHiiiiii", 40, W, -H, 1, 32, 0, 0, 0, 0, 0, 0), 44)
        px = ctypes.create_string_buffer(W * H * 4)
        gdi32.GetDIBits(bdc, small, 0, H, px, bi, 0)
        return W, H, px.raw
    finally:
        gdi32.DeleteObject(bmp)
        gdi32.DeleteObject(small)
        gdi32.DeleteDC(mdc)
        gdi32.DeleteDC(bdc)
        user32.ReleaseDC(None, sdc)


def png_bytes(w, h, bgra):
    """Minimal PNG encoder (RGB, zlib) for BGRA pixel data; no Pillow needed."""
    import zlib
    # PNG rows: one filter byte (0 = none) + RGB triples; BGRA is reordered and alpha dropped.
    rows = bytearray()
    for y in range(h):
        line = bgra[y * w * 4:(y + 1) * w * 4]
        rows += b"\0"
        rgb = bytearray(w * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = line[2::4], line[1::4], line[0::4]
        rows += rgb

    def chunk(t, d):
        """PNG chunk: length, type, data, CRC32."""
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + chunk(b"IEND", b""))


def _fix_selection(raw, w, hh):
    """Selected list rows sit on a coloured band that OCR reads badly or not at all. Two looks
    exist (seen 2026-11-28): white text on a neutral grey band (list without focus) and black text
    on a light blue band (204, 232, 255; list with focus). A band = consecutive pixel rows whose
    median brightness is 190-235; its median colour tells the look (grey = white text). The band
    is then turned into dark text on white with the grey levels kept (anti-aliasing): a hard
    threshold left only the stroke centres ('Infill' read as 'infiii' or not at all), and a
    per-pixel-row polarity let the dark icon erase the text's ascenders."""
    raw = bytearray(raw)

    def med(y, ch):
        """Median of channel ch (0 B, 1 G, 2 R) over every 8th pixel of pixel row y."""
        v = sorted(raw[y * w * 4 + ch:(y + 1) * w * 4:4 * 8])
        return v[len(v) // 2] if v else 255
    y = 0
    while y < hh:
        if not 190 <= med(y, 1) <= 235:
            y += 1
            continue
        y1 = y
        while y1 < hh and 190 <= med(y1, 1) <= 235:
            y1 += 1
        cols = [(med(r, 2), med(r, 1), med(r, 0)) for r in range(y, y1)]
        R, G, B = (sorted(c[k] for c in cols)[len(cols) // 2] for k in range(3))
        white_text = abs(R - B) < 16  # neutral grey band; the focused band is clearly blue
        for r in range(y, y1):
            for x in range(w):
                i = (r * w + x) * 4
                gv = raw[i + 1]
                if white_text:  # invert and stretch: background -> 255, white text -> 0
                    v = 255 if gv <= G else max(0, 255 - int((gv - G) * 255 / max(1, 255 - G)))
                else:           # stretch: background -> 255, dark text stays dark
                    v = min(255, int(gv * 255 / max(1, G)))
                raw[i] = raw[i + 1] = raw[i + 2] = v
        y = y1
    return bytes(raw)


def unskew_rect(rect, angle, w, h):
    """OCR word rectangle (x, y, width, height) from the deskewed frame back to the image: Windows OCR
    reports rectangles rotated about the image centre when OcrResult.text_angle is not 0. Found
    2026-11-29: after _fix_selection two selected object rows got text_angle -2.3 deg and came back
    32 px right / 16 px up, so both objects looked indented (level 1). The centre is rotated by the
    angle (image coordinates, y down); size stays."""
    if not angle:
        return rect
    x, y, rw, rh = rect
    cx, cy = w / 2, h / 2
    px, py = x + rw / 2 - cx, y + rh / 2 - cy
    a = math.radians(angle)
    qx, qy = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)
    return (qx + cx - rw / 2, qy + cy - rh / 2, rw, rh)


def row_text_left(words):
    """Left x of the first real word of an OCR row [(x, text)]: the expand arrow and icons that
    OCR reads as 'v' / '>' / symbols are skipped (they made every list row look like level 0)."""
    ws = sorted(words)
    for i, (x, t) in enumerate(ws):
        if not (_GLYPH.match(t.strip()) and i < len(ws) - 1):
            return x
    return ws[0][0] if ws else 0


def classify_object_rows(rows, sc, cats):
    """Object list rows [(text, cx, cy, text_left)] -> [{text, level, kind, object, cx, cy[, range]}].
    Indent (logical px, text after arrow / icon): objects ~14, children ~36. Layer ranges are not
    indented further than their 'Layers' row, so they are recognised by name: 'Layers' = level 1
    (kind layers), 'Range a-b (mm)' = level 2 (kind layer range), settings rows after a range =
    level 3, kind settings, with 'range'. Order in PrusaSlicer: object settings, parts, Layers."""
    import difflib
    out, obj, cur_range = [], -1, None
    for t, cx, cy, lx in rows:
        t = re.sub(r"^(?:[v>\u203a\u00bb<]|[^\w\s(]+)\s+", "", t.strip()).strip()  # arrow / icon glyph
        child = lx / sc > 26
        rm = re.match(r"^range\s+([\d.]+)\s*-\s*([\d.]+)", t, re.I)
        if not child:
            obj, cur_range = obj + 1, None
            out.append({"text": t, "level": 0, "kind": "object", "object": obj, "cx": cx, "cy": cy})
            continue
        if t.lower() == "layers":
            row = {"text": t, "level": 1, "kind": "layers"}
        elif rm:
            cur_range = f"Range {rm.group(1)}-{rm.group(2)} mm"
            row = {"text": cur_range, "level": 2, "kind": "layer range", "min_z": float(rm.group(1)),
                   "max_z": float(rm.group(2))}
        elif t.lower() in cats or difflib.get_close_matches(t.lower(), list(cats), n=1, cutoff=0.8):
            # Close match: one misread letter (OCR 'lnfill') must not turn a settings group into a part.
            name = t if t.lower() in cats else difflib.get_close_matches(t.lower(), list(cats), n=1, cutoff=0.8)[0].title()
            row = {"text": name, "level": 3 if cur_range else 1, "kind": "settings"}
            if cur_range:
                row["range"] = cur_range
        else:
            cur_range = None  # a part after the ranges would be unusual; never attach it to a range
            row = {"text": t, "level": 1, "kind": "part / modifier / painting"}
        out.append({**row, "object": obj, "cx": cx, "cy": cy})
    return out


def ocr_lines(h, with_left=False, fix_selection=False):
    """Windows OCR (local, built into Windows) on a window image.
    Returns [(row_text, cx, cy)] in client/window coordinates of h, one entry per visual row;
    with_left=True returns (row_text, cx, cy, left_x); fix_selection=True also reads highlighted
    (selected) rows of lists."""
    import asyncio
    import concurrent.futures
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode
    from winrt.windows.storage.streams import DataWriter
    dpi = user32.GetDpiForWindow(h) or 96
    k = 2 if dpi < 144 else 1  # small text on 100-125 % monitors: enlarge for OCR
    w, hh, raw = capture(h, k)
    if fix_selection:
        raw = _fix_selection(raw, w, hh)
    raw = bytearray(raw)
    raw[3::4] = b"\xff" * (len(raw) // 4)  # opaque alpha, PrintWindow leaves it undefined
    # Hand the pixels to WinRT as a SoftwareBitmap (BGRA8), the input format of OcrEngine.
    dw = DataWriter()
    dw.write_bytes(bytes(raw))
    bmp = SoftwareBitmap.create_copy_from_buffer(dw.detach_buffer(), BitmapPixelFormat.BGRA8, w, hh,
                                                 BitmapAlphaMode.PREMULTIPLIED)
    def in_thread():
        # Runs on the persistent OCR thread (own event loop, works inside the MCP server's
        # running loop too). The engine is created once on that thread and reused.
        """Runs on the persistent OCR thread: create the engine once, recognise one bitmap."""
        if _OCR["engine"] is None:
            try:
                from winrt.runtime import init_apartment, MTA
                init_apartment(MTA)
            except Exception:
                pass
            _OCR["engine"] = OcrEngine.try_create_from_user_profile_languages()
        engine = _OCR["engine"]
        if engine is None:
            raise RuntimeError("Windows OCR is not available (no OCR language installed)")

        async def run():
            return await engine.recognize_async(bmp)
        return asyncio.run(run())
    # WinRT async calls need their own thread with an event loop; one worker thread is reused for all calls.
    if _OCR["pool"] is None:
        _OCR["pool"] = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="ocr")
    res = _OCR["pool"].submit(in_thread).result(timeout=60)

    # Collect each OCR line with its bounding box (x0, x1, y0, y1) from the word rectangles.
    # When the engine detects a text angle, its rectangles are in the deskewed frame (rotated about
    # the image centre); they are rotated back first (unskew_rect).
    angle = res.text_angle or 0.0
    segs = []
    for line in res.lines:
        words = list(line.words)
        if not words:
            continue
        rects = [unskew_rect((wd.bounding_rect.x, wd.bounding_rect.y, wd.bounding_rect.width,
                              wd.bounding_rect.height), angle, w, hh) for wd in words]
        x0 = min(r[0] for r in rects)
        x1 = max(r[0] + r[2] for r in rects)
        y0 = min(r[1] for r in rects)
        y1 = max(r[1] + r[3] for r in rects)
        segs.append([x0, x1, y0, y1, line.text.strip(), [(r[0], wd.text) for r, wd in zip(rects, words)]])
    # OCR splits one list row at underscores / wide gaps: merge segments with the same row centre.
    segs.sort(key=lambda g: ((g[2] + g[3]) / 2, g[0]))
    rows = []
    for g in segs:
        cy, hgt = (g[2] + g[3]) / 2, max(1, g[3] - g[2])
        if rows and abs(cy - rows[-1]["cy"]) < hgt * 0.6:
            rows[-1]["parts"].append(g)
        else:
            rows.append({"cy": cy, "parts": [g]})
    out = []
    # Join the parts of each visual row left to right and convert back to unscaled coordinates.
    for r in rows:
        parts = sorted(r["parts"], key=lambda g: g[0])
        txt = parts[0][4]
        for g in parts[1:]:
            # No space at underscores: preset names such as 'Prusament_PETG' come back split at the '_'.
            txt += g[4] if g[4].startswith("_") or txt.endswith("_") else " " + g[4]
        x0, x1 = min(g[0] for g in parts), max(g[1] for g in parts)
        row = (txt, int((x0 + x1) / 2 / k), int(r["cy"] / k))
        # left_x = first real word (not the expand arrow or an icon glyph): the indent of the text.
        out.append(row + (int(row_text_left([w_ for g in parts for w_ in g[5]]) / k),) if with_left else row)
    return out


def norm(t):
    """Compare-friendly name: lower case, alphanumerics only, '(modified)' removed,
    common OCR confusions folded (o/0, i/l/1)."""
    t = re.sub(r"[^a-z0-9]", "", t.lower().replace("(modified)", ""))
    # Applied to BOTH sides of a comparison, so a digit/letter mix-up by OCR still compares equal.
    return t.translate(str.maketrans({"o": "0", "i": "1", "l": "1"}))


def similar(a, b):
    """Match score 0..1 of list entry a against wanted name b.
    Full-name match wins; a shorter wanted name may also match inside a longer entry (max 0.97)."""
    import difflib
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    full = difflib.SequenceMatcher(None, na, nb).ratio()
    # Short wanted names would match inside almost any long entry: whole-name match only.
    if len(nb) < 6 or len(nb) >= len(na):
        return full
    # Best match of the wanted name against every window of the same length inside the entry.
    part = max(difflib.SequenceMatcher(None, na[i:i + len(nb)], nb).ratio()
               for i in range(len(na) - len(nb) + 1))
    # A partial match is capped below 1.0, so an exact full-name match always wins.
    return full if full >= part else 0.97 * part


class Remote:
    """Scratch memory INSIDE the PrusaSlicer process. Tooltip and tree-view texts can only be
    fetched with pointers valid in the owner process (TTM_GETTEXT, TVM_GETITEM)."""
    def __init__(self, pid, size=16384):
        """Open PrusaSlicer with VM rights and reserve a read/write scratch block of 'size' bytes."""
        # Same user, same integrity level: no admin rights needed to open PrusaSlicer's memory.
        self.hp = kernel32.OpenProcess(PROCESS_VM_ACCESS, False, pid)
        if not self.hp:
            raise RuntimeError("Cannot open PrusaSlicer process (access denied?)")
        self.mem = kernel32.VirtualAllocEx(self.hp, None, size, 0x3000, 0x04)  # MEM_COMMIT|RESERVE, RW
        if not self.mem:
            kernel32.CloseHandle(self.hp)
            raise RuntimeError("Cannot allocate memory in PrusaSlicer process")
        self.size = size

    def write(self, off, data):
        """Copy bytes into the scratch block at offset off (structs we pass by pointer)."""
        assert off + len(data) <= self.size
        buf = ctypes.create_string_buffer(bytes(data), len(data))
        n = ctypes.c_size_t()
        kernel32.WriteProcessMemory(self.hp, self.mem + off, buf, len(data), ctypes.byref(n))

    def read(self, off, size):
        """Copy bytes back out of the scratch block (results PrusaSlicer wrote there)."""
        assert off + size <= self.size
        buf = ctypes.create_string_buffer(size)
        n = ctypes.c_size_t()
        kernel32.ReadProcessMemory(self.hp, self.mem + off, buf, size, ctypes.byref(n))
        return buf.raw

    def close(self):
        """Free the scratch block and the process handle (always call, use try/finally)."""
        kernel32.VirtualFreeEx(self.hp, self.mem, 0, 0x8000)  # MEM_RELEASE
        kernel32.CloseHandle(self.hp)


# =============================================================================================
# PrusaSlicer session
# =============================================================================================
# class Slicer = one connection to the running PrusaSlicer for ONE tool call. Its sections (each
# starts with '# ---------------- name') follow the way a person would use the GUI: find a field,
# switch tab / page, read, write, slice, look at results, then the bigger features built on top
# (snapshots, batches, object settings, presets, menus). Methods starting with '_' are building
# blocks; the public ones are what build_server() exposes. Rules for every method: call
# self.guard() around inputs, never cache window handles across page switches, read back what
# was written, restore the user's tab / page / GUI mode when a method only had to look.
# =============================================================================================
# Learning mode: a frame around a setting (#46)
# =============================================================================================
# "Where is this setting?": Slicer.show() opens the tab and page, scrolls the field into view and
# draws a frame around it for a few seconds. Nothing in PrusaSlicer is changed. The frame is a
# window of its own with a real hole (window region), never takes the focus, lets clicks through,
# follows the field when the window moves, and ends when the user leaves the page.
def settings_page(h, top):
    """The scrolling page panel of a field: the parent of its group box (the group boxes move with the page)."""
    p = user32.GetParent(h)
    while p and p != top:
        if cls(p) == "Button":  # wx group box
            return user32.GetParent(p)
        p = user32.GetParent(p)
    return top


def view_clip(h, top):
    """Visible part of the screen for h: the overlap of its page and everything around it."""
    p, box = settings_page(h, top), None
    while p:
        r = rect(p)
        b = (r.left, r.top, r.right, r.bottom)
        box = b if box is None else (max(box[0], b[0]), max(box[1], b[1]), min(box[2], b[2]), min(box[3], b[3]))
        if p == top:
            break
        p = user32.GetParent(p)
    return box


def into_view(h, top):
    """Scroll the settings page until h is visible. True if it is visible at the end."""
    scroller = settings_page(h, top)
    for _ in range(120):
        r, c = rect(h), view_clip(h, top)
        # A field higher than the page (G-code) only needs its top edge visible.
        above, below = r.top < c[1] + 4, min(r.bottom, r.top + c[3] - c[1] - 8) > c[3] - 4
        if not above and not below:
            return True
        if scroller == top or not user32.GetWindowLongW(scroller, -16) & 0x00200000:  # WS_VSCROLL
            return False
        far = (c[1] - r.top if above else r.bottom - c[3]) > (c[3] - c[1])
        user32.SendMessageW(scroller, 0x0115, (0 if above else 1) + (2 if far else 0), 0)  # WM_VSCROLL line / page
        time.sleep(0.03)
        if rect(h).top == r.top:
            return False  # end of the page
    return False


def frame_box(h, top, unit=None):
    """Screen box (left, top, right, bottom) of the field with label and unit, cut to the visible page."""
    z = (user32.GetDpiForWindow(h) or 96) / 96
    r, parent = rect(h), user32.GetParent(h)
    # The edit field sits in a slightly larger panel (PrusaSlicer draws the rounded box there).
    while parent and parent != top:
        p = rect(parent)
        if p.right - p.left > r.right - r.left + 60 * z or p.bottom - p.top > r.bottom - r.top + 24 * z:
            break
        r, parent = p, user32.GetParent(parent)
    row = rect(parent) if parent and parent != top else r
    left, unit_w = row.left, round((8 * len(unit) + 10) * z) if unit else 0
    right = r.right + unit_w
    # Label and unit are painted, not windows: they fill the space to the neighbour fields in the same line.
    for c in children(parent) if row is not r else []:
        q = rect(c)
        if user32.GetParent(c) != parent or not shown(c) or not q.top < (r.top + r.bottom) // 2 < q.bottom:
            continue
        if q.right <= r.left and q.left > row.left + 40 * z:  # not the "use this override" box before the label
            left = max(left, q.right + max(unit_w, round(4 * z)))
        elif q.left >= r.right:
            right = min(right, q.left - round(4 * z))
    pad, clip = round(5 * z), view_clip(h, top)
    return (max(left - pad, clip[0]), max(r.top - pad, clip[1]), min(right + pad, clip[2]), min(r.bottom + pad, clip[3]))


class SettingFrame:
    """Frame window around one field, shown by its own thread for some seconds. One frame at a time."""
    COLOR = 0x5A00FF  # 0xBBGGRR: strong pink-red, not used by PrusaSlicer itself
    _active = None
    _proc = None

    def __init__(self, h, top, seconds, unit=None):
        self.h, self.top, self.seconds, self.unit = h, top, seconds, unit
        self.stop, self.drawn, self.error = threading.Event(), threading.Event(), None
        if SettingFrame._active:
            SettingFrame._active.stop.set()
        SettingFrame._active = self
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @classmethod
    def _class(cls_):
        """Register the window class once (background = frame colour, so nothing has to be painted)."""
        if cls_._proc is None:
            class WNDCLASS(ctypes.Structure):
                _fields_ = [("style", wt.UINT), ("proc", WndProc), ("cls_extra", ctypes.c_int), ("wnd_extra", ctypes.c_int),
                            ("instance", VP), ("icon", VP), ("cursor", VP), ("brush", VP), ("menu", wt.LPCWSTR), ("name", wt.LPCWSTR)]
            cls_._proc = WndProc(lambda h, msg, w, l: user32.DefWindowProcW(h, msg, w, l))  # must stay referenced
            wc = WNDCLASS(proc=cls_._proc, instance=kernel32.GetModuleHandleW(None),
                          brush=gdi32.CreateSolidBrush(cls_.COLOR), name="SliceMateFrame")
            user32.RegisterClassW(ctypes.byref(wc))
        return "SliceMateFrame"

    def _covered(self, box):
        """True while another program lies over the field (the frame must not float on top of it)."""
        w = user32.WindowFromPoint(wt.POINT((box[0] + box[2]) // 2, (box[1] + box[3]) // 2))
        pid, own = wt.DWORD(), wt.DWORD()
        user32.GetWindowThreadProcessId(w, ctypes.byref(pid))
        user32.GetWindowThreadProcessId(self.top, ctypes.byref(own))
        return pid.value != own.value

    def _run(self):
        """Create, blink, follow and close the frame (a window belongs to the thread that made it)."""
        w = None
        try:
            # Topmost, click-through, layered, no taskbar button, never active.
            w = user32.CreateWindowExW(0x8 | 0x20 | 0x80000 | 0x80 | 0x08000000, self._class(), "SliceMate frame",
                                       0x80000000, 0, 0, 1, 1, None, None, kernel32.GetModuleHandleW(None), None)
            if not w:
                raise RuntimeError(f"frame window could not be created (error {ctypes.get_last_error()})")
            user32.SetLayeredWindowAttributes(w, 0, 255, 2)
            t0, last, visible, msg = time.monotonic(), None, False, wt.MSG()
            while not self.stop.is_set() and time.monotonic() - t0 < self.seconds:
                while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                    user32.DispatchMessageW(ctypes.byref(msg))
                if not shown(self.h):
                    if user32.IsWindow(self.h) and user32.IsIconic(self.top):
                        user32.ShowWindow(w, 0)
                        visible = False
                        time.sleep(0.1)
                        continue
                    break  # the user went to another page or closed PrusaSlicer
                box, t = frame_box(self.h, self.top, self.unit), time.monotonic() - t0
                # It blinks the whole time (0.4 s on, 0.2 s off), then it is gone.
                want = t % 0.6 < 0.4 and box[2] - box[0] > 10 and box[3] - box[1] > 10 and not self._covered(box)
                if want and box != last:
                    b = max(3, round(4 * (user32.GetDpiForWindow(self.h) or 96) / 96))
                    bw, bh = box[2] - box[0], box[3] - box[1]
                    outer, inner = gdi32.CreateRectRgn(0, 0, bw + 2 * b, bh + 2 * b), gdi32.CreateRectRgn(b, b, b + bw, b + bh)
                    gdi32.CombineRgn(outer, outer, inner, 4)  # RGN_DIFF: outside minus inside = only the frame
                    gdi32.DeleteObject(inner)
                    user32.SetWindowPos(w, None, box[0] - b, box[1] - b, bw + 2 * b, bh + 2 * b, 0x10 | 0x4)  # no activate, keep order
                    user32.SetWindowRgn(w, outer, True)  # Windows owns the region from here on
                    last = box
                if want != visible:
                    user32.ShowWindow(w, 8 if want else 0)  # show without activating / hide
                    visible = want
                    if want:
                        self.box = box
                        self.drawn.set()
                time.sleep(0.05)
        except Exception as e:
            self.error = str(e)
        finally:
            if w:
                user32.DestroyWindow(w)
            self.drawn.set()


class NotRunning(RuntimeError):
    """PrusaSlicer main window not found."""


class DialogOpen(RuntimeError):
    """PrusaSlicer shows a dialog: all input stops, the user decides."""


def gui_language_problem(titles):
    """Message when the menu bar of PrusaSlicer is not English (titles = its top-level menus), else None. The tools find
    buttons, tabs and tooltips by their English texts ('Slice now', 'parameter name : key'), so another interface
    language fails in unclear ways. No titles = menu bar not readable (start-up): no verdict."""
    if not titles or "File" in titles or "Help" in titles:
        return None
    return ("PrusaSlicer's interface is not set to English (menu bar: " + ", ".join(titles[:6]) + "). SliceMate finds buttons and "
            "settings by their English texts and does not work in other languages. Tell the user: in PrusaSlicer open the "
            "second-last menu (Configuration) > Language, choose English and restart PrusaSlicer.")


class Slicer:
    """One short-lived connection to the running PrusaSlicer. Create per tool call:
    window handles change whenever PrusaSlicer rebuilds a page."""

    def __init__(self, gui=True):
        """Connect to the running PrusaSlicer; gui=False skips restoring a minimized window (read-only calls)."""
        self.main, self.pid = self._find_main()
        self.index = None          # settings_index.json, loaded lazily
        self.index_built = False   # True if this call had to build the index first
        self.restored = False      # True if a minimized window was restored
        self.last_method = None    # 'list' / 'wheel' for the last choice write
        self._mode_was = None      # GUI mode before an automatic switch to a higher mode
        problem = gui_language_problem(self.menu_titles())
        if problem:
            raise RuntimeError(problem)  # every tool reports it instead of failing somewhere in the GUI
        if gui and user32.IsIconic(self.main):
            # Minimized windows are not drawn: restore WITHOUT activating / stealing focus.
            user32.ShowWindow(self.main, SW_SHOWNOACTIVATE)
            time.sleep(1.0)
            self.restored = True

    def menu_titles(self):
        """Top-level names of the menu bar ('File', 'Edit', ...), [] when there is no menu bar (yet)."""
        bar, out = user32.GetMenu(self.main), []
        for i in range(max(0, user32.GetMenuItemCount(bar)) if bar else 0):
            buf = ctypes.create_unicode_buffer(128)
            user32.GetMenuStringW(bar, i, buf, 128, 0x400)  # MF_BYPOSITION
            name = buf.value.split("\t")[0].replace("&", "").strip()
            if name:
                out.append(name)
        return out

    @staticmethod
    def _find_main():
        """(window, pid) to work with: the one chosen with prusaslicer_window / project_open, else the
        first in z-order (usually the one used last)."""
        found = Slicer._windows()
        if not found:
            raise NotRunning("PrusaSlicer is not running (no main window found)")
        return next((w for w in found if w[1] == TARGET["pid"]), found[0])

    @staticmethod
    def _windows():
        """[(window, pid)] of all main windows: class wxWindowNR, title '... PrusaSlicer-<ver> based on
        Slic3r'. The standalone G-code viewer is excluded."""
        found = []

        def f(h, l):
            """EnumWindows callback: PrusaSlicer main window (wxWindowNR, 'PrusaSlicer-' title, not the G-code viewer)."""
            t = text(h)
            if cls(h) == "wxWindowNR" and "PrusaSlicer-" in t and "G-code" not in t and user32.IsWindowVisible(h):
                p = wt.DWORD()
                user32.GetWindowThreadProcessId(h, ctypes.byref(p))
                found.append((h, p.value))
            return True
        user32.EnumWindows(EnumProc(f), 0)
        return found

    def version(self):
        """PrusaSlicer version from the window title, e.g. '2.9.7' (index and manual are tied to it)."""
        m = re.search(r"PrusaSlicer-([\d.]+)", text(self.main))
        return m.group(1) if m else "unknown"

    def status(self):
        """Project name, unsaved-changes flag (* in title), shown page, DPI, version check."""
        # Title format: '[*]<project> - PrusaSlicer-2.9.7 based on Slic3r'; '*' = unsaved changes.
        title = text(self.main)
        # A fresh start shows only 'PrusaSlicer-2.9.7 based on Slic3r' (no ' - '): there is no project
        # yet, not even 'Untitled' (seen on the real start test T6, 2026-11-28).
        name = title.split(" - PrusaSlicer")[0] if " - PrusaSlicer" in title else None
        st = {"title": title, "project": name.lstrip("*") if name else None, "modified": bool(name and name.startswith("*")),
              "current_page": self.current_page(), "monitor_dpi": user32.GetDpiForWindow(self.main),
              "prusaslicer_version": self.version(), "mcp_version": VERSION}
        if self.version() != MANUAL_VERSION:
            st["warning"] = (f"Manual was made for PrusaSlicer {MANUAL_VERSION}, running {self.version()}: "
                             "descriptions/dependencies may differ; the index rebuilds itself.")
        others = [text(h) for h, p in self._windows() if p != self.pid]
        if others:
            st["other_windows"] = others  # the tools work with 'project'; prusaslicer_window switches
        if self.restored:
            st["note"] = "PrusaSlicer was minimized and has been restored (without taking focus)"
        return st

    # ---------------- field discovery ----------------
    # How a setting key is turned into a window: every PrusaSlicer field has a tooltip that ends
    # with 'parameter name : <key>'. field_map() walks all tooltip windows of the process and
    # returns key -> controls that are VISIBLE now; field_of() picks the control type to drive.
    def field_map(self):
        """key -> [(hwnd, class)] for all VISIBLE controls, read from the tooltips:
        every PrusaSlicer field tooltip ends with 'parameter name : <key>'."""
        # wx keeps several tooltip windows, each with tools for many controls, also for pages not shown;
        # hence the shown() filter below: only controls visible right now are operable.
        tips = [h for h in top_windows(self.pid) if cls(h) == "tooltips_class32"]
        rm = Remote(self.pid)
        res = {}
        try:
            for tip in tips:
                cnt = user32.SendMessageW(tip, TTM_GETTOOLCOUNT, 0, 0)
                for i in range(cnt):
                    # TOOLINFOW (64-bit, 72 bytes): cbSize@0, hwnd@8, uId@16 (= control hwnd), lpszText@48
                    ti = bytearray(72)
                    # Two steps per tool: TTM_ENUMTOOLSW fills the struct (which control), TTM_GETTEXTW the text.
                    struct.pack_into("<I", ti, 0, 72)
                    rm.write(0, ti)
                    if not user32.SendMessageW(tip, TTM_ENUMTOOLSW, i, rm.mem):
                        continue
                    ti = bytearray(rm.read(0, 72))
                    # uId holds the control's window handle (TTF_IDISHWND tools, as wx creates them).
                    ctl = struct.unpack_from("<Q", ti, 16)[0]
                    if not shown(ctl):
                        continue
                    struct.pack_into("<Q", ti, 48, rm.mem + 72)  # text buffer behind the struct
                    rm.write(0, ti)
                    rm.write(72, b"\0" * 8192)
                    user32.SendMessageW(tip, TTM_GETTEXTW, 4096, rm.mem)
                    s = rm.read(72, 8192).decode("utf-16-le", "ignore").split("\0")[0]
                    # The tooltip text ends with 'parameter name : <key>' (PrusaSlicer adds it for every option).
                    m = re.search(r"parameter name\s*:\s*(\S+)", s)
                    if m:
                        res.setdefault(m.group(1), []).append((ctl, cls(ctl)))
        finally:
            rm.close()
        return res

    @staticmethod
    def field_of(entries):
        """Pick the control to operate for a key: Edit (text / editable combo) > Button (checkbox)
        > wxWindowNR (custom-drawn choice list)."""
        # An editable combo has an Edit child AND a wxWindowNR with the same key: the Edit is the reliable path.
        for want, kind in (("Edit", "edit"), ("Button", "check"), ("wxWindowNR", "choice")):
            for h, c in entries:
                if c == want:
                    return h, kind
        return None, None

    # ---------------- tabs and pages ----------------
    # The top bar (Plater, Print Settings, Filaments, Printers) is custom drawn: its buttons have no
    # titles, so their order from the left identifies them (TAB_ORDER). Pages are items of a tree
    # view selected with TVM_SELECTITEM. view_state() / restore_view() put the user's tab and page
    # back after a method only had to look somewhere else.
    def tab_items(self):
        """Top bar tab buttons (custom drawn 'panel' windows inside the 'control' bar), left to right."""
        bar = next((h for h in children(self.main) if text(h) == "control" and shown(h)), None)
        if not bar:
            return []
        # The tab buttons have no titles (all 'panel'): their order from the left is the only identifier.
        items = [h for h in children(bar) if user32.GetParent(h) == bar and text(h) == "panel" and shown(h)]
        return sorted(items, key=lambda h: rect(h).left)

    def switch_tab(self, tab):
        """Show a main tab (plater / print / filament / printer, aliases allowed) by a posted click.
        Returns the normalised tab name. Fields of a tab exist only while it is shown."""
        tab = TAB_ALIASES.get(tab.lower(), tab.lower())
        if tab not in TAB_ORDER:
            raise ValueError(f"Unknown tab '{tab}'. Use: {', '.join(TAB_ORDER)}")
        items = self.tab_items()
        if len(items) < 4:
            raise RuntimeError("Top bar tabs not found")
        # Position in the top bar = tab (Plater, Print, Filament, Printer, then extra tabs we never use).
        h = items[TAB_ORDER.index(tab)]
        w, hh = client_size(h)
        click(h, w // 2, hh // 2)
        time.sleep(0.9)
        return tab

    def current_tree(self):
        """Page tree of the settings tab currently shown (None on the Plater)."""
        trees = [h for h in children(self.main) if cls(h) == "SysTreeView32" and shown(h)]
        return trees[0] if trees else None

    def pages(self, tree=None):
        """[(item_handle, page_name)] of a page tree, breadth first (includes sub pages)."""
        tree = tree or self.current_tree()
        if not tree:
            return []
        rm = Remote(self.pid, 4096)
        out = []
        try:
            # Start with all top-level items, then append children as they are visited (breadth first).
            queue, item = [], user32.SendMessageW(tree, TVM_GETNEXTITEM, TVGN_ROOT, 0)
            while item:
                queue.append(item)
                item = user32.SendMessageW(tree, TVM_GETNEXTITEM, TVGN_NEXT, item)
            i = 0
            while i < len(queue):
                it = queue[i]
                i += 1
                # TVITEMW (64-bit, 56 bytes): mask@0, hItem@8, pszText@24, cchTextMax@32
                tv = bytearray(56)
                # Text buffer lives behind the struct (offset 128) in the remote scratch memory.
                struct.pack_into("<IxxxxQ", tv, 0, 1, it)  # TVIF_TEXT
                struct.pack_into("<Qi", tv, 24, rm.mem + 128, 200)
                rm.write(0, tv)
                rm.write(128, b"\0" * 400)
                user32.SendMessageW(tree, TVM_GETITEMW, 0, rm.mem)
                out.append((it, rm.read(128, 400).decode("utf-16-le", "ignore").split("\0")[0]))
                ch = user32.SendMessageW(tree, TVM_GETNEXTITEM, TVGN_CHILD, it)
                while ch:
                    queue.append(ch)
                    ch = user32.SendMessageW(tree, TVM_GETNEXTITEM, TVGN_NEXT, ch)
        finally:
            rm.close()
        return out

    def current_page(self):
        """Name of the selected page in the shown settings tab, or 'plater'."""
        tree = self.current_tree()
        if not tree:
            return "plater"
        # TVGN_CARET = the selected item; its name comes from the page list.
        sel = user32.SendMessageW(tree, TVM_GETNEXTITEM, TVGN_CARET, 0)
        return next((n for it, n in self.pages(tree) if it == sel), None)

    def select_page(self, name):
        """Select a page of the shown tab (PrusaSlicer creates its fields only now)."""
        tree = self.current_tree()
        if not tree:
            raise RuntimeError("No settings tab is shown (switch to print/filament/printer first)")
        for it, n in self.pages(tree):
            if n.lower() == name.lower():
                # Selecting the tree item is enough: PrusaSlicer reacts like a user click and builds the page.
                user32.SendMessageW(tree, TVM_SELECTITEM, TVGN_CARET, it)
                time.sleep(0.8)
                return n
        raise ValueError(f"Page '{name}' not found")

    def view_state(self):
        """Remember tree + page shown now, to restore the user's view after a long walk."""
        return self.current_tree(), self.current_page()

    def restore_view(self, state, trees_by_tab):
        """Go back to a view_state(). trees_by_tab maps tab -> tree handle seen during a walk,
        which tells which tab the remembered tree belongs to. Best effort, never raises."""
        tree, page = state
        try:
            if tree is None:
                self.switch_tab("plater")
                return
            # Every settings tab has its own tree control: the remembered handle identifies the tab.
            tab = next((t for t, tr in trees_by_tab.items() if tr == tree), None)
            if tab:
                self.switch_tab(tab)
                if page:
                    self.select_page(page)
        except Exception:
            pass  # best effort only

    # ---------------- GUI mode (Beginner / Normal / Expert) ----------------
    # The mode button is the second panel from the right in the top bar ("Expert mode").
    # A click opens a standard Win32 popup menu (#32768): Beginner, separator, Normal, separator,
    # Expert. It is driven by posted Down / Enter / Escape keys; nothing in the project changes.
    MODES = MODES  # value in the constants block at the top
    MANUAL_MODE = MANUAL_MODE  # value in the constants block at the top

    def _mode_panel(self):
        """Top bar panel of the mode button (second from the right), or None."""
        bar = next((h for h in children(self.main) if text(h) == "control" and shown(h)), None)
        panels = sorted([h for h in children(bar) if user32.GetParent(h) == bar and text(h) == "panel"
                         and shown(h)], key=lambda h: rect(h).left) if bar else []
        return panels[-2] if len(panels) >= 2 else None

    def current_mode(self):
        """'beginner' / 'normal' / 'expert' from the mode button (OCR), None if not readable."""
        p = self._mode_panel()
        # The button draws its label ('Expert mode') as an image: OCR is the only way to read it.
        words = " ".join(t for t, _, _ in ocr_lines(p)).lower() if p else ""
        return next((md for md in self.MODES if md in words), None)

    def _popup_menus(self):
        """Visible Win32 popup menus (#32768) of any process: the mode menu when it is open."""
        found = []

        def f(h, l):
            """EnumWindows callback: collect visible popup menus."""
            if cls(h) == "#32768" and user32.IsWindowVisible(h):
                found.append(h)
            return True
        user32.EnumWindows(EnumProc(f), 0)
        return found

    def set_mode(self, mode):
        """Switch the GUI mode (affects which fields are shown, not the project). Verified by OCR."""
        mode = mode.lower()
        if mode not in self.MODES:
            raise ValueError(f"mode must be one of {self.MODES}")
        if self.current_mode() == mode:
            return mode
        self.guard("before switching mode")
        p = self._mode_panel()
        w, hh = client_size(p)
        click(p, w // 2, hh // 2)
        # Wait up to 2 s for the popup menu to appear (it is a separate top-level window).
        menu = None
        for _ in range(20):
            time.sleep(0.1)
            ms = self._popup_menus()
            if ms:
                menu = ms[0]
                break
        if not menu:
            raise RuntimeError("mode menu did not open")
        for _ in range(self.MODES.index(mode) + 1):  # first Down selects 'Beginner'
            user32.PostMessageW(menu, WM_KEYDOWN, 0x28, 0)  # VK_DOWN (separators are skipped)
            time.sleep(0.08)
        user32.PostMessageW(menu, WM_KEYDOWN, 0x0D, 0)  # Enter
        time.sleep(1.2)  # PrusaSlicer rebuilds the pages
        # Menu still open (Enter not processed): close it, otherwise it would swallow the next click.
        if self._popup_menus():
            user32.PostMessageW(self._popup_menus()[0], WM_KEYDOWN, 0x1B, 0)
        got = self.current_mode()
        if got != mode:
            raise RuntimeError(f"mode switch failed (now '{got}')")
        return got

    def _ensure_mode_for(self, key):
        """If key needs a higher mode than the current one, switch up and remember the old mode."""
        _, e = manual_entry(key)
        # The manual records the lowest GUI mode that shows each setting (simple / advanced / expert).
        need = self.MANUAL_MODE.get((e or {}).get("mode", "simple"), 0)
        cur = self.current_mode()
        if cur is None or self.MODES.index(cur) >= need:
            return False
        # Remember only the FIRST mode of this call, so several switches still restore the user's mode.
        if self._mode_was is None:
            self._mode_was = cur
        self.set_mode(self.MODES[need])
        return True

    def restore_mode(self):
        """Back to the mode the user had before this call (if it was switched)."""
        if self._mode_was:
            try:
                self.set_mode(self._mode_was)
            finally:
                self._mode_was = None

    # ---------------- persistent settings index: key -> (tab, page) ----------------
    # settings_index.json remembers where each key lives (tab, page), so a lookup costs one page
    # switch instead of a walk over all pages. build_index() walks everything once (~30 s); if a key
    # is not found at the recorded place, locate() searches once and _remember() corrects the entry.
    # Hidden fields (Beginner / Normal mode) are found by switching the GUI mode up temporarily.
    def load_index(self):
        """Index for the running PrusaSlicer version, or None (missing / other version)."""
        try:
            d = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
            if d.get("prusaslicer") == self.version():
                # Drop keys the manual does not know (older index files may still hold GUI pseudo keys).
                d["keys"] = {k: v for k, v in d["keys"].items() if manual_entry(k)[1] is not None}
                return d
        except Exception:
            pass
        return None

    def save_index(self, d):
        """Atomic write (temp file + replace): a crash never leaves a broken index."""
        d["_about"] = INDEX_ABOUT
        d["prusaslicer"] = self.version()
        d["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
        tmp = INDEX_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1, sort_keys=True), encoding="utf-8")
        os.replace(tmp, INDEX_FILE)

    def build_index(self):
        """Walk all pages of print / filament / printer once and record where each setting lives.
        The user's tab/page is restored afterwards."""
        t0 = time.time()
        start = self.view_state()
        # Visit every page of the three settings tabs; first page seen for a key wins.
        keys, pages_seen, trees = {}, {}, {}
        for t in ("print", "filament", "printer"):
            self.switch_tab(t)
            trees[t] = self.current_tree()
            names = [n for _, n in self.pages()]
            pages_seen[t] = names
            for p in names:
                self.select_page(p)
                for k in self.field_map():
                    if manual_entry(k)[1] is not None:  # skip GUI-only pseudo keys (legends, counters)
                        keys.setdefault(k, [t, p])
        d = {"keys": keys, "pages": pages_seen}
        self.save_index(d)
        self.index = d
        self.restore_view(start, trees)
        return {"settings": len(keys), "pages": {t: len(v) for t, v in pages_seen.items()},
                "seconds": round(time.time() - t0, 1), "file": str(INDEX_FILE)}

    def _remember(self, key, t, p):
        """Correct one index entry after a search found the setting elsewhere."""
        d = self.index or {"keys": {}, "pages": {}}
        if d["keys"].get(key) != [t, p]:
            d["keys"][key] = [t, p]
            self.save_index(d)
            self.index = d

    @staticmethod
    def _variants(key):
        """retract_length <-> retract_length[0]: per-extruder keys appear with or without index."""
        base = re.sub(r"\[\d+\]$", "", key)
        return [key, base] if base != key else [key, key + "[0]"]

    def _visible(self, key):
        """(hwnd, kind) of key on the SETTINGS page shown right now (any key variant), or (None, None).
        Fields on the Plater do not count: its sidebar shows global quick fields AND per-object
        overrides with the same keys, so global reads / writes always go to the settings tabs."""
        if self.current_tree() is None:
            return None, None
        fm = self.field_map()
        for k in self._variants(key):
            h, kind = self.field_of(fm.get(k, []))
            if h:
                return h, kind
        return None, None

    def locate(self, key, tab=None):
        """Find the field for key. Order:
        1. visible right now
        2. manual says there is no field (dialog / CLI / SLA / typo) -> answer immediately
        3. index -> jump to tab + page
        4. search all pages (only after a PrusaSlicer change) and correct the index."""
        h, kind = self._visible(key)
        if h:
            return h, kind
        mk, me = manual_entry(key)
        if me and "gui_access" in me and "gui" not in me:
            raise KeyError(f"'{mk}' has no editable field in PrusaSlicer: {me['gui_access']['how']}")
        if me is None:
            raise KeyError(f"'{key}' is not a PrusaSlicer {MANUAL_VERSION} setting. "
                           f"Did you mean: {', '.join(suggest_keys(key)) or '-'}?")
        if self.index is None:
            self.index = self.load_index()
            if self.index is None:
                self.build_index()  # first use or new PrusaSlicer version
                self.index_built = True
        # An explicit tab restricts the search (e.g. a key that exists on two tabs).
        want_tab = TAB_ALIASES.get(tab.lower(), tab.lower()) if tab else None
        # Step 3: jump to the recorded tab + page and look again.
        loc = next((self.index["keys"][k] for k in self._variants(key) if k in self.index["keys"]), None)
        if loc and (not want_tab or want_tab == loc[0]):
            try:
                self.switch_tab(loc[0])
                self.select_page(loc[1])
                h, kind = self._visible(key)
                if h:
                    return h, kind
            except ValueError:
                pass  # page renamed / missing: fall through to search
            # Field not shown on its page: probably hidden by the GUI mode (e.g. Normal mode).
            try:
                if self._ensure_mode_for(key):
                    self.switch_tab(loc[0])
                    self.select_page(loc[1])
                    h, kind = self._visible(key)
                    if h:
                        return h, kind
            except (ValueError, RuntimeError):
                pass
        # Last resort: walk every page (slow, ~30 s). Only happens when the index is wrong;
        # _remember() corrects it, so the next call jumps straight to the right page.
        for t in ([want_tab] if want_tab else ["print", "filament", "printer"]):
            self.switch_tab(t)
            for it, p in self.pages():
                self.select_page(p)
                h, kind = self._visible(key)
                if h:
                    self._remember(key, t, p)
                    return h, kind
        raise KeyError(f"Setting '{key}' not found in the GUI (Expert mode? hidden by another setting?)")

    def where(self, key):
        """Index lookup only, no GUI interaction."""
        if self.index is None:
            self.index = self.load_index()
        keys = (self.index or {}).get("keys", {})
        k = next((v for v in self._variants(key) if v in keys), None)
        return {"key": k, "tab": keys[k][0], "page": keys[k][1]} if k else {"key": key, "known": False}

    # ---------------- reading ----------------
    # Values are read from the control itself (text of an edit field or choice) or, for checkboxes,
    # from a picture of the box (check_state): wx draws them, so there is no BM_GETCHECK state.
    @staticmethod
    def check_state(h):
        """PrusaSlicer checkboxes are owner-drawn (BM_GETCHECK is always 0): count orange pixels.
        Off ~15 % (frame only), on ~58 % (filled box); threshold 35 %, size/DPI independent."""
        w, hh, raw = capture(h)
        orange = sum(1 for i in range(0, len(raw), 4)
                     if raw[i + 2] > 200 and 70 < raw[i + 1] < 170 and raw[i] < 90)
        return orange / max(1, w * hh) > 0.35

    MULTILINE_PREVIEW = MULTILINE_PREVIEW  # value in the constants block at the top

    def read(self, h, kind, full=False):
        """Current value as shown. Multi-line fields return a short preview unless full=True."""
        if kind == "check":
            return "on" if self.check_state(h) else "off"
        t = text(h)
        if not full and kind == "edit" and is_multiline(h):
            lines = t.splitlines()
            if len(lines) > self.MULTILINE_PREVIEW:
                t = "\n".join(lines[:self.MULTILINE_PREVIEW]) + f"\n... ({len(lines)} lines in total)"
        return t

    # ---------------- dialogs and popups ----------------
    # The safety net of every input: any visible top-level PrusaSlicer window other than the main
    # window that has a title or a button counts as a dialog. guard() raises DialogOpen, the caller
    # stops sending input and reports the dialog (title, buttons). The user answers it, never we.
    def popups(self):
        """Visible dropdown lists (top-level wxWindowNR titled 'panel')."""
        # PrusaSlicer's dropdown lists are top-level windows of their own (not combo children), all titled 'panel'.
        return {h for h in top_windows(self.pid)
                if h != self.main and cls(h) == "wxWindowNR" and text(h) == "panel" and user32.IsWindowVisible(h)}

    def dialogs(self):
        """Visible top-level PrusaSlicer windows that are dialogs: other than the main window,
        dropdown popups and tooltips, AND with a title or at least one button. Untitled windows
        without buttons are notifications / helper windows (e.g. after slicing), not questions."""
        out = []
        for h in top_windows(self.pid):
            if h == self.main or not user32.IsWindowVisible(h):
                continue
            c = cls(h)
            if c in ("tooltips_class32", "IME", "MSCTFIME UI") or (c == "wxWindowNR" and text(h) == "panel"):
                continue
            if not text(h).strip() and not any(cls(x) == "Button" for x in children(h)):
                continue
            out.append(h)
        return out

    def dialog_info(self):
        """Title and button texts of every open dialog, for the user to decide (never clicked by us)."""
        out = []
        for d in self.dialogs():
            # '&' marks the keyboard shortcut in button texts ('&Yes'): removed for readability.
            btns = [text(c) for c in children(d) if cls(c) == "Button" and text(c)]
            out.append({"title": text(d), "buttons": [b.replace("&", "") for b in btns], "class": cls(d)})
        return out

    def guard(self, where):
        """Stop immediately if PrusaSlicer shows a dialog; never answer it ourselves."""
        info = self.dialog_info()
        if info:
            raise DialogOpen(f"PrusaSlicer shows a dialog ({where}): {info}")

    # ---------------- dropdown lists (choices and presets) ----------------
    # Choice fields and preset combos open a custom-drawn popup list. Its entries are read by OCR
    # (they are not real list items), scrolled with posted wheel messages and clicked once on the
    # wanted entry. Ambiguous names (several matches) are refused rather than guessed.
    def _list_of(self, combo):
        """The visible popup list belonging to combo: directly below or above it, same left edge.
        (PrusaSlicer reuses popup windows, so 'new window' detection is not reliable.)"""
        cr = rect(combo)
        for p in self.popups():
            r = rect(p)
            near_v = abs(r.top - cr.bottom) <= 12 or abs(r.bottom - cr.top) <= 12
            if near_v and abs(r.left - cr.left) <= 12:
                return p
        return None

    def _open_list(self, combo):
        """Open the dropdown of combo by clicking its arrow button; returns the popup window.
        Raises RuntimeError if no list appears within ~4 s."""
        pop = self._list_of(combo)
        if pop:
            return pop  # already open
        w, hh = client_size(combo)
        click(combo, w - 20, hh // 2)  # arrow button at the right edge
        for _ in range(25):
            time.sleep(0.15)
            pop = self._list_of(combo)
            if pop:
                return pop
        raise RuntimeError("List did not open")

    def _close_list(self, combo, pop):
        """Close a list without selecting: click the arrow button again (Escape is ignored)."""
        if pop and user32.IsWindowVisible(pop):
            w, hh = client_size(combo)
            click(combo, w - 20, hh // 2)
            time.sleep(0.5)

    def _scroll(self, pop, notches):
        """Scroll a list: notches > 0 = down. Scrolling never selects an entry."""
        r = rect(pop)
        x, y = (r.left + r.right) // 2, (r.top + r.bottom) // 2
        step = -120 if notches > 0 else 120
        for _ in range(abs(notches)):
            user32.PostMessageW(pop, WM_MOUSEWHEEL, (step & 0xFFFF) << 16, ((y & 0xFFFF) << 16) | (x & 0xFFFF))
            time.sleep(0.05)
        time.sleep(0.5)

    SKIP_LINES = SKIP_LINES  # value in the constants block at the top

    def _visible_entries(self, pop):
        """OCR rows of a list without separators / section headers."""
        out = []
        # Skip separators ('----'), section headers and the 'Add/Remove presets' entry.
        for t, cx, cy in ocr_lines(pop):
            tl = t.strip().lower()
            if len(tl) < 2 or set(tl) <= set("-_ ") or any(k in tl for k in self.SKIP_LINES):
                continue
            out.append((t.strip(), cx, cy))
        return out

    def _walk_list(self, pop, target=None):
        """Scroll top to bottom collecting all entries; with target, score every entry.
        Returns (best_text or None, all_texts, [(score, text)] >= 0.85 sorted)."""
        self._scroll(pop, -80)
        # Started at the top (80 notches up covers any list); small steps below keep consecutive
        # views overlapping, so no entry is skipped.
        seen, prev, scores = [], None, {}
        for _ in range(60):
            entries = self._visible_entries(pop)
            for e in entries:
                if e[0] not in seen:
                    seen.append(e[0])
                    if target:
                        scores[e[0]] = similar(e[0], target)
            sig = tuple(e[0] for e in entries)
            if sig == prev:
                break  # list did not move: end reached
            prev = sig
            self._scroll(pop, 3)
        if not target:
            return None, seen, []
        # 0.85 tolerates OCR typos, but not a different preset of the same family ('PETG' vs 'PETG HF').
        cands = sorted(((sc, t) for t, sc in scores.items() if sc >= 0.85), reverse=True)
        return (cands[0][1] if cands else None), seen, cands

    def _bring_into_view(self, pop, entry_text):
        """Scroll until entry_text is visible; returns (text, cx, cy) for the click."""
        self._scroll(pop, -80)
        prev = None
        for _ in range(60):
            entries = self._visible_entries(pop)
            for e in entries:
                if e[0] == entry_text or norm(e[0]) == norm(entry_text):
                    return e
            sig = tuple(e[0] for e in entries)
            if sig == prev:
                break
            prev = sig
            self._scroll(pop, 3)
        return None

    @staticmethod
    def _ambiguous(cands):
        """Two candidates within 0.02 and no exact full-name match -> ambiguous."""
        if not cands:
            return False
        top = cands[0][0]
        return len([t for sc, t in cands if top - sc < 0.02]) > 1 and top < 0.99

    def _choice_via_list(self, h, value):
        """Open the choice list, find the entry by OCR, click it ONCE (no intermediate values,
        so PrusaSlicer warnings for values in between cannot occur). None = list unusable."""
        pop = self._open_list(h)
        try:
            # Read the whole list first, then decide: avoids clicking a near match while scrolling.
            best, _, cands = self._walk_list(pop, value)
            if not best:
                return None
            if self._ambiguous(cands):
                raise ValueError(f"ambiguous value '{value}', candidates: {[t for _, t in cands[:6]]}")
            # The walk ended at the bottom: scroll back until the chosen entry is visible again.
            hit = self._bring_into_view(pop, best)
            if not hit:
                return None
            click(pop, hit[1], hit[2])
            for _ in range(20):  # wait until the list has really closed
                time.sleep(0.1)
                if not user32.IsWindowVisible(pop):
                    break
            pop = None
        finally:
            if pop:
                self._close_list(h, pop)
        time.sleep(0.5)
        return text(h)

    # ---------------- writing ----------------
    # write() drives one control (edit, check, choice); _set() wraps it with every safety step:
    # locate, compare with the current value (no needless write), refuse greyed-out and multi-line
    # fields, write, read back, report. same() compares the way PrusaSlicer shows values
    # ('100%' = '100', '0.2' = '0.20', '0,2' = '0.2').
    def write(self, h, kind, value):
        """Write one value. Raises DialogOpen as soon as PrusaSlicer shows a dialog."""
        self.guard("before writing")
        value = str(value).strip()
        if kind == "edit":
            if is_multiline(h):
                raise ValueError("multi-line field (G-code / notes): edit it in PrusaSlicer, not via the MCP")
            # WM_SETTEXT only changes the text; PrusaSlicer takes the value on Enter (EVT_TEXT_ENTER).
            buf = ctypes.create_unicode_buffer(value)
            user32.SendMessageW(h, WM_SETTEXT, 0, ctypes.addressof(buf))
            key(h, 0x0D, 0x1C)  # Enter commits the value (Tab only changes the display!)
            time.sleep(0.8)
            self.guard("after writing")
            parent = user32.GetParent(h)
            pop = self._list_of(parent) if parent else None
            if pop:  # Enter on an editable combo opens its list: close it via the arrow button
                self._close_list(parent, pop)
            return text(h)
        if kind == "check":
            want = truthy(value)
            if self.check_state(h) != want:
                # Clicked only if the state differs: BM_CLICK toggles, it does not set.
                user32.PostMessageW(h, BM_CLICK, 0, 0)
                time.sleep(0.4)
                # Poll instead of one fixed wait: a busy PrusaSlicer (just sliced, big project) redraws
                # the box late, and the state is read from the picture. A fixed 1 s read the OLD state
                # (2026-12-23: 'ironing' reported as failed, then switched on after all).
                t_end = time.time() + CHECK_WAIT_S
                while True:
                    self.guard("after clicking")
                    user32.RedrawWindow(h, None, None, 0x0101)  # RDW_INVALIDATE | RDW_UPDATENOW
                    if self.check_state(h) == want or time.time() > t_end:
                        break
                    time.sleep(0.3)
            return "on" if self.check_state(h) else "off"
        if kind == "choice":
            if text(h).lower() == value.lower():
                return text(h)
            try:
                got = self._choice_via_list(h, value)
            except RuntimeError:
                got = None  # list did not open: fall back to wheel stepping
            self.guard("after selecting")
            if got is not None:
                self.last_method = "list"
                return got
            # Fallback: step with the wheel; every step is a real value change, so check dialogs each time.
            self.last_method = "wheel"
            # Step down first; at the end of the list turn round once and step up.
            target, direction = value.lower(), 1
            for _ in range(80):
                cur = text(h)
                if cur.lower() == target:
                    return cur
                wheel(h, direction)
                time.sleep(0.35)
                self.guard("while stepping through the list")
                if text(h) == cur:  # end of list reached
                    if direction == -1:
                        break
                    direction = -1
            return text(h)
        raise ValueError(f"Unsupported field kind '{kind}'")

    @staticmethod
    def same(a, b):
        """Value equality as PrusaSlicer shows it: case/space-insensitive; numbers compared
        numerically with optional '%' or 'mm' ('100%' == '100', '0.2' == '0.20')."""
        # A decimal comma ('0,2' from a German input or display) is the same number as '0.2'.
        na, nb = (re.sub(r"\s", "", dec_point(x).lower()) for x in (a, b))
        if na == nb:
            return True
        # Only single numbers are compared numerically; '0.4,0.4' style lists must match as text.
        fa, fb = re.findall(r"-?\d+\.?\d*", na), re.findall(r"-?\d+\.?\d*", nb)
        if len(fa) != 1 or len(fb) != 1:
            return False
        ra, rb = re.sub(r"[\d.\-]", "", na), re.sub(r"[\d.\-]", "", nb)
        # same number; units must match, or one side has none ('5%' != '5mm')
        return abs(float(fa[0]) - float(fb[0])) < 1e-9 and (ra == rb or "" in (ra, rb)) and {ra, rb} <= {"", "%", "mm"}

    def _matches(self, kind, actual, wanted):
        """Does the read-back value equal the requested one (checkbox: on/off, else same())?"""
        return actual == ("on" if truthy(wanted) else "off") if kind == "check" else self.same(actual, wanted)

    TAB_LABELS = {"print": "Print Settings", "filament": "Filaments", "printer": "Printers"}  # as in the top bar of 2.9.8

    def show(self, key, tab=None, seconds=5, switch_mode=False):
        """Learning mode: open the page of a setting and draw a frame around it. Changes no value and
        stays on the page. A setting hidden by the GUI mode is only reported, unless switch_mode."""
        k, e = manual_entry(key)
        need, cur = self.MANUAL_MODE.get((e or {}).get("mode", "simple"), 0), self.current_mode()
        if e and "gui" in e and cur and self.MODES.index(cur) < need:
            if not switch_mode:
                return {"ok": False, "key": k, "label": e.get("label"), "hidden_in_mode": cur, "needs_mode": self.MODES[need],
                        "error": f"'{e.get('label') or k}' is hidden in {cur} mode; it needs {self.MODES[need]} mode",
                        "next": "ask the user: switch the mode with the button at the top right, or repeat with switch_mode=true "
                                "(the mode then stays switched)"}
            self.set_mode(self.MODES[need])
        h, kind = self.locate(key, tab)
        # In front of other windows, but without taking the keyboard focus: topmost and back.
        for z in (-1, -2):
            user32.SetWindowPos(self.main, z, 0, 0, 0, 0, 0x1 | 0x2 | 0x10)
        if not into_view(h, self.main):
            time.sleep(0.2)
            if not into_view(h, self.main):
                raise RuntimeError(f"'{key}' was found, but could not be scrolled into view")
        page = self.current_page()
        shown_tab = self.where(key).get("tab")
        seconds = max(3, min(float(seconds), 60))
        f = SettingFrame(h, self.main, seconds, (e or {}).get("unit"))
        f.drawn.wait(3)
        r = {"ok": f.error is None and hasattr(f, "box"), "key": k or key, "label": (e or {}).get("label"),
             "path": " > ".join(x for x in (self.TAB_LABELS.get(shown_tab), page, (e or {}).get("label")) if x),
             "value": self.read(h, kind), "enabled": is_enabled(h), "frame_seconds": seconds, "changed": "nothing",
             "description": (e or {}).get("description"), "unit": (e or {}).get("unit")}
        if (e or {}).get("claude_note"):
            r["claude_note"] = e["claude_note"]
        if not r["enabled"]:
            # Overrides on the filament tab have their own check box in front of the label.
            r["enabled_when"] = ("tick the box in front of the label first (without it the printer's value is used)"
                                 if page == "Filament Overrides" else
                                 (e or {}).get("enabled_when") or "greyed out: another setting switches it off")
        if not r["ok"]:
            r["error"] = f.error or "the page is open, but the frame could not be shown (PrusaSlicer covered by another window?)"
        self.frame = f
        return r

    def get(self, key, tab=None):
        """Read one setting; switches the GUI mode up if needed and always switches it back."""
        try:
            return self._get(key, tab)
        finally:
            self.restore_mode()

    def _get(self, key, tab=None):
        """Read one setting (navigating to its page if needed). Returns value, page, enabled,
        and multiline for G-code / notes fields (value is then a short preview)."""
        h, kind = self.locate(key, tab)
        r = {"key": key, "type": kind, "value": self.read(h, kind), "page": self.current_page(),
             "enabled": is_enabled(h)}
        if is_multiline(h):
            r["multiline"] = True
        if self.index_built:
            r["note"] = "settings index was built first (one-time, about 30 s)"
        if self._mode_was:
            r["mode_note"] = f"field is hidden in {self._mode_was} mode; switched to expert for this call and back"
        return r

    def set(self, key, value, tab=None, dry_run=False):
        """Write one setting (see _set); adds a mode_note if a hidden field needed a mode switch, then restores the mode."""
        try:
            r = self._set(key, value, tab, dry_run)
            if self._mode_was:
                r["mode_note"] = f"field is hidden in {self._mode_was} mode; switched up for this call and back"
            return r
        finally:
            self.restore_mode()

    def _set(self, key, value, tab=None, dry_run=False):
        """Set one value and verify it by reading it back. Never writes greyed-out or multi-line
        fields; stops at the first PrusaSlicer dialog."""
        h, kind = self.locate(key, tab)
        if kind == "edit":
            # '0,2' (regional settings) -> '0.2' for numeric fields; PrusaSlicer itself wants a point
            # and would ask about a comma in a dialog. Lists and text fields stay as they are.
            _, e = manual_entry(key)
            if (e or {}).get("type", "").rstrip("s") in ("Float", "Int", "Percent", "FloatOrPercent"):
                value = dec_point(value)
        before = self.read(h, kind)
        res = {"key": key, "type": kind, "page": self.current_page(), "before": before, "requested": str(value)}
        # Already at the wanted value: no write, so no needless change marker and no chance of a dialog.
        if self._matches(kind, before, value) and not dry_run:
            res.update(after=before, ok=True, note="already set", enabled=is_enabled(h))
            return res
        # Greyed out: writing would be pointless (and PrusaSlicer may ignore it); report what enables it.
        if not is_enabled(h):
            _, e = manual_entry(key)
            res.update(ok=False, enabled=False, error="field is greyed out in PrusaSlicer (has no effect right now)",
                       enabled_when=(e or {}).get("enabled_when"))
            return res
        if kind == "edit" and is_multiline(h):
            res.update(ok=False, error="multi-line field (G-code / notes): read only via the MCP, edit it in PrusaSlicer")
            return res
        if dry_run:
            res["dry_run"] = True
            return res
        self.last_method = None
        try:
            self.write(h, kind, value)
        except DialogOpen as e:
            res.update(ok=False, dialog_open=True, dialogs=self.dialog_info(), error=str(e),
                       note="Stopped. Answer the dialog in PrusaSlicer; no further input was sent.")
            return res
        h2, kind2 = self.locate(key, tab)  # handles may change after a write
        after = self.read(h2, kind2)
        res.update(after=after, ok=self._matches(kind, after, value), modified=self.status()["modified"])
        if kind == "choice":
            res["method"] = self.last_method or "list"
        return res

    def page_settings(self, tab=None, page=None):
        """All settings with a field on one page: {key: {type, value, enabled}}."""
        if tab:
            self.switch_tab(tab)
        if page:
            self.select_page(page)
        out = {}
        for k, entries in sorted(self.field_map().items()):
            h, kind = self.field_of(entries)
            if h:
                out[k] = {"type": kind, "value": self.read(h, kind), "enabled": is_enabled(h)}
        return {"page": self.current_page(), "settings": out}

    # ---------------- slicing and slice results (Plater sidebar) ----------------
    # After slicing, the Plater sidebar shows a "Sliced Info" box with plain Static texts:
    # label at the left ("Used Filament (m)"), value at the same height further right ("2.89").
    # Multi-line pairs exist: "Estimated printing time:\n - normal mode\n - stealth mode" / "\n25m\n29m".
    def _sidebar_statics(self):
        """Visible Static texts right of the 3D canvas: [(top, left, text, hwnd)] sorted top-down."""
        canvas = next((h for h in children(self.main) if cls(h) == "wxGLCanvas" and shown(h)), None)
        x0 = rect(canvas).right if canvas else 0
        out = [(rect(h).top, rect(h).left, text(h), h) for h in children(self.main)
               if cls(h) == "Static" and shown(h) and rect(h).left >= x0]
        return sorted(out)

    def _slice_button(self):
        """The big action button at the bottom of the sidebar: 'Slice now' before slicing,
        'Export G-code' (or 'Send to printer') once the slice is valid."""
        btns = [h for h in children(self.main) if cls(h) == "Button" and shown(h)
                and text(h).strip() in ("Slice now", "Export G-code", "Export to SD card / Flash drive")]
        return min(btns, key=lambda h: rect(h).left) if btns else None

    @staticmethod
    def duration_s(t):
        """'1d 2h 5m 10s' / '25m' -> seconds (int), None if not a duration."""
        parts = re.findall(r"(\d+)\s*([dhms])", t or "")
        if not parts:
            return None
        mult = {"d": 86400, "h": 3600, "m": 60, "s": 1}
        return sum(int(n) * mult[u] for n, u in parts)

    def slice_info(self, with_weight=True):
        """Read the 'Sliced Info' box. Returns {"sliced": False} when the plate has no valid slice
        (never sliced, or invalidated by a settings change)."""
        self.switch_tab("plater")
        sts = self._sidebar_statics()
        # The 'Sliced Info' box starts at its first known label; everything above belongs to other boxes.
        starts = [top for top, _, t, _ in sts if t.strip().lower().startswith(("used filament", "used material",
                                                                              "cost", "estimated printing time"))]
        if not starts:
            return {"sliced": False, "note": "no valid slice on the plate (slice first)"}
        sts = [x for x in sts if x[0] >= min(starts) - 6]  # only the 'Sliced Info' block
        # A label is any Static that has a value Static at the same height further right.
        pairs = {}
        for top, left, t, h in sts:
            if not t.strip():
                continue
            # Values sit in a column well right of the labels: +100 px keeps a label from pairing with itself.
            val = next((vt for vtop, vleft, vt, _ in sts
                        if abs(vtop - top) <= 6 and vleft > left + 100 and vt.strip()), None)
            if val is None:
                continue
            labels = [x.strip(" -:") for x in t.split("\n")]
            values = [x.strip() for x in val.split("\n")]
            if not any(values):
                continue  # label without a value (e.g. weight when the filament has no density)
            if len(labels) > 1 and len(labels) == len(values) and not values[0]:
                # heading without value + sub items ("Estimated printing time" / normal / stealth)
                pairs[labels[0]] = {labels[i]: values[i] for i in range(1, len(labels)) if values[i]}
            else:
                # value lines belong to label lines; extra lines get numbered
                # ("Used Filament (g)" 8.63 / "(including spool)" 163.63)
                for i, v in enumerate(values):
                    if v:
                        lab = labels[0] if i == 0 else (f"{labels[0]} {labels[i]}" if i < len(labels) else f"{labels[0]} ({i})")
                        pairs[lab] = v
        # No known label: the box shows something else (e.g. an error), treat as not sliced.
        known = [k for k in pairs if k.lower().startswith(("used filament", "estimated printing time", "cost"))]
        if not known:
            return {"sliced": False, "note": "no valid slice on the plate (slice first)"}
        # Map the raw label/value pairs to stable field names; 'raw' is kept for anything not mapped.
        info = {"sliced": True, "raw": pairs}
        num = self._num  # first number in the text
        for k, v in pairs.items():
            kl = k.lower()
            if kl.startswith("used filament (m)") and isinstance(v, str):
                info["filament_m"] = num(v)
            elif kl.startswith("used filament (mm") and isinstance(v, str):
                info["filament_mm3"] = num(v)
            elif kl.startswith("used filament (g)") and "spool" in kl and isinstance(v, str):
                info["filament_g_incl_spool"] = num(v)
            elif kl.startswith("used filament (g)") and isinstance(v, str):
                nums = re.findall(r"\d+(?:[.,]\d+)?", v)  # '8.63 (163.63)' = filament (with spool); ',' too
                if nums:
                    info["filament_g"] = to_float(nums[0])
                if len(nums) > 1:
                    info["filament_g_incl_spool"] = to_float(nums[1])
            elif kl.startswith("cost") and isinstance(v, str):
                info["cost"] = num(v)
            elif kl.startswith("estimated printing time"):
                modes = v if isinstance(v, dict) else {"normal mode": v}
                info["time"] = {m.replace(" mode", ""): {"text": t, "seconds": self.duration_s(t)}
                                for m, t in modes.items()}
        if with_weight and "filament_g" not in info and info.get("filament_mm3"):
            # PrusaSlicer shows no weight here: compute it from volume x filament density (g/cm3).
            try:
                # mm3 / 1000 = cm3; x density (g/cm3) = grams.
                dens = num(self.get("filament_density", "filament")["value"])
                if dens:
                    info["filament_g"] = round(info["filament_mm3"] / 1000 * dens, 2)
                    info["filament_g_source"] = f"computed: volume x filament_density {dens} g/cm3"
            except Exception:
                pass
            self.switch_tab("plater")
        return info

    SLICE_INFO_WAIT_S = SLICE_INFO_WAIT_S  # value in the constants block at the top

    def slice(self, wait_s=300):
        """Slice the plate (posted click on 'Slice now') and wait for the result.
        Slicing does not change the project; it can take minutes for big plates."""
        self.guard("before slicing")
        self.switch_tab("plater")
        btn = self._slice_button()
        if btn is None:
            return {"ok": False, "error": "slice button not found (empty plate?)"}
        t0 = time.time()
        # Otherwise the plate is already sliced (button reads 'Export G-code'): just read the results.
        if text(btn).strip() == "Slice now":
            if not is_enabled(btn):
                return {"ok": False, "error": "'Slice now' is disabled (empty plate or invalid objects)"}
            user32.PostMessageW(btn, BM_CLICK, 0, 0)
            # Poll every 0.5 s; a dialog during slicing (e.g. an error) stops the wait at once.
            done = False
            while time.time() - t0 < wait_s:
                time.sleep(0.5)
                self.guard("while slicing")
                b = self._slice_button()
                # Finished when the button turns from 'Slice now' into 'Export G-code'.
                if b is not None and text(b).strip() != "Slice now":
                    done = True
                    break
            if not done:
                return {"ok": False, "error": f"slicing did not finish within {wait_s} s "
                        "(still running, or PrusaSlicer reports a slicing error on the plate)"}
        # The button changes when slicing ends, but the 'Sliced Info' box is filled only after the
        # G-code export step (time estimates). On a heavy plate (2026-11-28: 486k facets + supports)
        # that took longer than the old fixed 0.8 s, so a valid slice was reported as missing. Poll
        # the box instead, for the rest of wait_s but at most SLICE_INFO_WAIT_S.
        info, until = {}, time.time() + max(2.0, min(self.SLICE_INFO_WAIT_S, wait_s - (time.time() - t0)))
        while True:
            time.sleep(0.5)
            self.guard("while waiting for the slice results")
            info = self.slice_info()
            if info.get("sliced") or time.time() > until:
                break
        info.update(ok=info.get("sliced", False), seconds=round(time.time() - t0, 1))
        return info

    # ---------------- snapshots: save all values, diff, restore ----------------
    # A snapshot is every value of every page at one moment (capture_all), saved as JSON. diff and
    # restore work on those files; restore writes back only what differs, in dependency order.
    SNAP_DIR = SNAP_DIR  # value in the constants block at the top

    PRESET_CACHE = PRESET_CACHE  # value in the constants block at the top
    CACHE_MAX_ENTRIES = CACHE_MAX_ENTRIES  # value in the constants block at the top

    def _preset_identity(self, tab, presets, mode):
        """Cache key for one tab: its preset (name, user .ini and vendor bundle times), the other
        tabs' preset names (field visibility can depend on them), PrusaSlicer version, GUI mode."""
        base = Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
        clean = {t: n.replace(" (modified)", "").strip() for t, n in presets.items()}
        user = base / tab / f"{clean[tab]}.ini"
        vendor = base / "vendor"
        # A saved user preset or a vendor profile update changes the time stamps, so the key.
        um = user.stat().st_mtime_ns if user.exists() else 0
        vm = max((f.stat().st_mtime_ns for f in vendor.glob("*.ini")), default=0) if vendor.is_dir() else 0
        others = "|".join(f"{t}={clean[t]}" for t in sorted(clean) if t != tab)
        return f"{tab}|{clean[tab]}|{um}|{vm}|{others}|{self.version()}|{mode}"

    @staticmethod
    def plan_pages(pages, orange, cached, modified):
        """(read_live, from_cache) page lists. Orange pages are always read live; on a modified
        preset without any orange label seen, every page is read (label colours not detected)."""
        if modified and not orange:
            return list(pages), []
        live = [p for p in pages if p in orange or p not in cached]
        return live, [p for p in pages if p not in live]

    @classmethod
    def _cache_load(cls):
        """{"entries": {identity: {"pages": {page: {key: value dict}}, "used": time}}}; empty if missing / broken."""
        try:
            d = json.loads(cls.PRESET_CACHE.read_text(encoding="utf-8"))
            return d if isinstance(d.get("entries"), dict) else {"entries": {}}
        except Exception:
            return {"entries": {}}

    @classmethod
    def _cache_save(cls, cache):
        """Write the cache atomically, keeping the CACHE_MAX_ENTRIES most recently used identities."""
        ents = sorted(cache["entries"].items(), key=lambda kv: -kv[1].get("used", 0))[:cls.CACHE_MAX_ENTRIES]
        d = {"_about": "SliceMate-mcp preset page cache: values of pages that equalled the saved preset "
                       "(safe to delete, rebuilt by the next snapshot)", "entries": dict(ents)}
        tmp = cls.PRESET_CACHE.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, cls.PRESET_CACHE)

    def _read_page_values(self, tab, page):
        """{key: {tab, page, type, value, enabled[, multiline]}} of every field on the shown page."""
        out = {}
        for k, entries in self.field_map().items():
            if manual_entry(k)[1] is None:
                continue  # GUI pseudo keys (legends, counters)
            h, kind = self.field_of(entries)
            if h:
                v = {"tab": tab, "page": page, "type": kind, "value": self.read(h, kind, full=True),
                     "enabled": is_enabled(h)}
                if is_multiline(h):
                    v["multiline"] = True
                out[k] = v
        return out

    def capture_all(self, fast=True):
        """Read every setting with a GUI field on all pages of print / filament / printer. fast:
        pages that equal the saved preset come from the preset page cache (seconds instead of
        30-45 s once the cache is filled); fast=False reads every page. View restored.
        Returns {"presets": {tab: name}, "values": {key: {...}}, "capture": statistics}."""
        t0 = time.time()
        start = self.view_state()
        trees, values = {}, {}
        # All preset names first: each tab's cache key also contains the other tabs' presets.
        presets = {t: text(self.preset_combo(t)) for t in ("print", "filament", "printer")}
        mode = self.current_mode() if fast else None
        fast = fast and mode is not None  # unknown GUI mode: no safe cache key, read everything
        cache = self._cache_load() if fast else {"entries": {}}
        stats = {"fast": fast, "pages_read": 0, "pages_cached": 0}
        for t in ("print", "filament", "printer"):
            self.switch_tab(t)
            trees[t] = self.current_tree()
            pages = [p for _, p in self.pages()]
            modified = "(modified)" in presets[t]
            ent = {"pages": {}}
            orange = set()
            if fast:
                ent = cache["entries"].setdefault(self._preset_identity(t, presets, mode), {"pages": {}})
                ent["used"] = time.time()
                # Only a modified preset can have orange pages; the tree colours are read once per tab.
                orange = set(self._modified_pages(trees[t])) if modified else set()
            live, cached = self.plan_pages(pages, orange, ent["pages"], modified) if fast else (pages, [])
            for p in pages:
                if p in cached:
                    vals = ent["pages"][p]
                    stats["pages_cached"] += 1
                else:
                    self.select_page(p)
                    vals = self._read_page_values(t, p)
                    stats["pages_read"] += 1
                    # Only pages known to equal the saved preset may be reused later.
                    if fast and p not in orange and not (modified and not orange):
                        ent["pages"][p] = vals
                # A key shown on several pages is recorded once (first page in tree order).
                for k, v in vals.items():
                    values.setdefault(k, v)
        if fast:
            self._cache_save(cache)
        self.restore_view(start, trees)
        stats["seconds"] = round(time.time() - t0, 1)
        return {"presets": presets, "values": values, "capture": stats}

    @classmethod
    def _snap_path(cls, name):
        """snapshots/<name>.json with unsafe characters replaced."""
        safe = re.sub(r"[^\w\-. ]", "_", name).strip() or "snapshot"
        return cls.SNAP_DIR / f"{safe}.json"

    def snapshot_save(self, name, note="", full=False):
        """Save all current values of the open project to snapshots/<name>.json (full=True: read
        every page instead of using the preset page cache)."""
        t0 = time.time()
        data = self.capture_all(fast=not full)
        st = self.status()
        data.update(_about="SliceMate-mcp snapshot: all GUI setting values of one moment",
                    name=name, note=note, project=st["project"], modified=st["modified"],
                    prusaslicer=self.version(), created=time.strftime("%Y-%m-%d %H:%M:%S"))
        self.SNAP_DIR.mkdir(exist_ok=True)
        # Atomic write: temp file, then replace (a crash never leaves a half-written snapshot).
        p = self._snap_path(name)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, p)
        return {"ok": True, "name": name, "file": str(p), "settings": len(data["values"]),
                "presets": data["presets"], "capture": data["capture"], "seconds": round(time.time() - t0, 1)}

    @classmethod
    def snapshot_load(cls, name):
        """Load a snapshot by name; KeyError lists the existing ones."""
        p = cls._snap_path(name)
        if not p.exists():
            raise KeyError(f"snapshot '{name}' not found; existing: {[s['name'] for s in cls.snapshot_list()]}")
        return json.loads(p.read_text(encoding="utf-8"))

    @classmethod
    def snapshot_list(cls):
        """Saved snapshots with date, project, presets, note and number of settings (no GUI)."""
        out = []
        for p in sorted(cls.SNAP_DIR.glob("*.json")) if cls.SNAP_DIR.exists() else []:
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                out.append({"name": d.get("name", p.stem), "created": d.get("created"), "project": d.get("project"),
                            "note": d.get("note", ""), "presets": d.get("presets"), "settings": len(d.get("values", {}))})
            except Exception:
                out.append({"name": p.stem, "error": "unreadable"})
        return out

    def _diff(self, a, b):
        """Differences between two captures a (old) and b (new)."""
        changes = []
        # Union of keys: a key only in one capture (e.g. hidden by another mode) is reported too.
        for k in sorted(set(a["values"]) | set(b["values"])):
            va, vb = a["values"].get(k), b["values"].get(k)
            if va and vb and self._matches(va["type"], vb["value"], va["value"]):
                continue
            src = vb or va
            changes.append({"key": k, "tab": src["tab"], "page": src["page"],
                            "old": va["value"] if va else None, "new": vb["value"] if vb else None,
                            **({"multiline": True} if src.get("multiline") else {})})
        presets = {t: {"old": a["presets"].get(t), "new": b["presets"].get(t)} for t in a["presets"]
                   if norm(a["presets"].get(t, "")) != norm(b["presets"].get(t, ""))}
        return {"preset_changes": presets, "changes": changes, "count": len(changes)}

    def snapshot_diff(self, name, other=None):
        """Compare snapshot 'name' with snapshot 'other', or with the live project (other=None)."""
        a = self.snapshot_load(name)
        b = self.snapshot_load(other) if other else self.capture_all()
        res = self._diff(a, b)
        res.update(old=name, new=other or "live project")
        return res

    def snapshot_restore(self, name, dry_run=False):
        """Write the snapshot's values back where the live project differs (dependency order).
        Presets are not switched automatically: a different preset is reported first."""
        snap = self.snapshot_load(name)
        live = self.capture_all()
        d = self._diff(snap, live)
        if d["preset_changes"]:
            return {"ok": False, "preset_changes": d["preset_changes"],
                    "error": "a different preset is selected now; select the snapshot's preset first "
                             "(select_preset), then restore again"}
        # Write back the snapshot ('old') value; multi-line G-code fields are never written by the MCP.
        todo = {c["key"]: c["old"] for c in d["changes"] if c["old"] is not None and not c.get("multiline")}
        skipped = [c["key"] for c in d["changes"] if c.get("multiline") or c["old"] is None]
        # Restoring goes through apply_batch, so the same dependency order and dialog checks apply.
        res = self.apply_batch(todo, dry_run=dry_run) if todo else {"ok": True, "results": [], "plan": []}
        res.update(snapshot=name, differences=d["count"], skipped=skipped)
        if not todo:
            res["note"] = "live project already matches the snapshot"
        return res

    # ---------------- dependency-aware batches ----------------
    # Values in a batch are written so that controlling settings come first (ironing before
    # ironing_speed) and so that known PrusaSlicer warning dialogs are avoided or announced
    # BEFORE anything is written.
    INFILL_100_OK = INFILL_100_OK  # value in the constants block at the top

    @staticmethod
    def _num(v):
        """First number in a GUI value ('100%' -> 100.0, '8.63 (163.63)' -> 8.63), None if there is none."""
        # Decimal point or comma ('0,2' on regional settings); the first number only ('0.4,0.4' -> 0.4).
        m = re.search(r"-?\d+(?:[.,]\d+)?", str(v or ""))
        return to_float(m.group(0)) if m else None

    def _triggers(self):
        """(name, keys involved, test(state) -> message or None). Mirrors the dialogs listed in
        manual_rules (ConfigManipulation.cpp); state values are as the GUI shows them."""
        # Short helpers for the tests below: number, on/off, pattern name reduced to letters.
        n, on = self._num, lambda v: truthy(v)
        pat = lambda v: re.sub(r"[^a-z]", "", str(v or "").lower())
        return [
            ("Infill", ("fill_density", "fill_pattern"),
             lambda s: f"fill_density 100% with pattern '{s['fill_pattern']}' (PrusaSlicer asks to switch to Rectilinear)"
             if n(s["fill_density"]) == 100 and pat(s["fill_pattern"]) not in self.INFILL_100_OK else None),
            ("Spiral Vase", ("spiral_vase", "perimeters", "top_solid_layers", "fill_density", "support_material", "thin_walls"),
             lambda s: "spiral_vase on needs perimeters 1, top layers 0, infill 0%, no supports, thin walls off"
             if on(s["spiral_vase"]) and not (n(s["perimeters"]) == 1 and n(s["top_solid_layers"]) == 0
                                             and n(s["fill_density"]) == 0 and not on(s["support_material"])
                                             and not on(s["thin_walls"])) else None),
            ("Support Generator", ("support_material", "overhangs"),
             lambda s: "support_material on while 'Detect bridging perimeters' (overhangs) is off"
             if on(s["support_material"]) and not on(s["overhangs"]) else None),
            ("Firmware Retraction", ("use_firmware_retraction", "wipe"),
             lambda s: "use_firmware_retraction on while wipe is on"
             if on(s["use_firmware_retraction"]) and on(s["wipe"]) else None),
            ("Layer height", ("layer_height", "first_layer_height"),
             lambda s: "layer height 0 is not allowed"
             if n(s["layer_height"]) == 0 or n(s["first_layer_height"]) == 0 else None),
        ]

    def plan_batch(self, settings):
        """Order a batch and simulate known warning dialogs. Returns (ordered keys, warnings).
        Order: controllers before dependents (manual controlled_by), then tab/page to save
        navigation. If a step would trigger a dialog, that key is moved later; what still
        triggers is returned as a warning."""
        # Work on base keys (without [n]); 'base' maps them back to the keys as the caller wrote them.
        base = {re.sub(r"\[\d+\]$", "", k): k for k in settings}
        # deps: for each batch key, the batch keys that control it (from the manual's controlled_by).
        deps = {}
        for b in base:
            _, e = manual_entry(b)
            deps[b] = [c for c in (e or {}).get("controlled_by", []) if c in base and c != b]
        depth = {}

        def d(k, seen=()):
            """Dependency depth of a batch key: longest controlled_by chain inside the batch (cycle-safe)."""
            if k in depth:
                return depth[k]
            if k in seen:
                return 0  # cycle guard
            depth[k] = 1 + max((d(c, seen + (k,)) for c in deps[k]), default=-1)
            return depth[k]
        idx = (self.index or self.load_index() or {"keys": {}, "pages": {}})
        tab_rank = {"print": 0, "filament": 1, "printer": 2}

        def loc(b):
            """(tab rank, page position) of a key from the index, for navigation-friendly ordering."""
            l = next((idx["keys"][v] for v in self._variants(base[b]) if v in idx["keys"]), None)
            if not l:
                return (9, 99)
            pages = idx.get("pages", {}).get(l[0], [])
            return (tab_rank.get(l[0], 9), pages.index(l[1]) if l[1] in pages else 99)
        # Controllers first (lower depth), then by tab and page position to keep navigation short.
        order = sorted(base, key=lambda b: (d(b), loc(b)))

        # Only triggers that involve a key of this batch matter.
        trig = [t for t in self._triggers() if set(t[1]) & set(base)]
        warnings = []
        if trig:
            state = {}
            for _, keys, _ in trig:  # current values only for keys a trigger needs
                for k in keys:
                    if k not in state:
                        try:
                            state[k] = self.get(k)["value"]
                        except Exception:
                            state[k] = None

            def simulate(seq):
                """Apply the batch in order to a copy of the state; first warning dialog hit as (step, name, message) or None."""
                st = dict(state)
                for i, b in enumerate(seq):
                    st[b] = settings[base[b]]
                    for name, keys, test in trig:
                        if b in keys:
                            msg = None
                            try:
                                msg = test(st)
                            except Exception:
                                pass
                            if msg:
                                return i, name, msg
                return None
            # At most one move per key: either the order avoids every dialog, or the rest is reported.
            for _ in range(len(order)):
                hit = simulate(order)
                if not hit:
                    break
                i, name, msg = hit
                if i == len(order) - 1:  # already last: cannot be avoided by order
                    warnings.append({"dialog": name, "at": base[order[i]], "message": msg})
                    break
                # Move the key that triggers to the end and simulate again: later values in the batch
                # (e.g. a new fill_pattern) may make the state valid before it is written.
                order.append(order.pop(i))
        return [base[b] for b in order], warnings

    def apply_batch(self, settings, tab=None, dry_run=False, ignore_warnings=False):
        """Write several settings in dependency order with read-back. Known warning dialogs are
        announced before anything is written (unless ignore_warnings). Stops at the first failure."""
        plan, warnings = self.plan_batch(settings)
        res = {"plan": plan}
        if warnings:
            res["warnings"] = warnings
            if not ignore_warnings and not dry_run:
                res.update(ok=False, results=[], error="this batch would make PrusaSlicer show a dialog; "
                           "nothing was written. Adjust the values or confirm with ignore_warnings=true.")
                return res
        # Controllers come first in the plan. Exception: a controller switched OFF / to zero
        # (ironing=off, perimeters=0, fill_density=0%) would grey out its dependents, so those
        # are written first while still editable.
        def switches_off(v):
            """Does this value switch a controller off (off / false / none / 0)?"""
            return str(v).strip().lower() in ("off", "false", "no", "none") or self._num(v) == 0
        # dependents: for each key, the batch keys it controls.
        dependents = {k: [d for d in plan if d != k and re.sub(r"\[\d+\]$", "", k) in
                          (manual_entry(d)[1] or {}).get("controlled_by", [])] for k in plan}
        out, done = [], set()

        def one(k):
            """set() one batch key; exceptions become a failed result instead of aborting the batch."""
            try:
                return self.set(k, settings[k], tab, dry_run)
            except NotRunning:
                raise
            except Exception as e:
                return {"key": k, "ok": False, "error": str(e).strip("\"'")}
        failed = False
        for k in plan:
            if k in done:
                continue
            for d in (dependents[k] if switches_off(settings[k]) else []):
                if d in done:
                    continue
                r = one(d)
                if r.get("enabled") is False:
                    continue  # greyed out now: written after its controller
                out.append(r)
                done.add(d)
                if r.get("dialog_open") or not r.get("ok", r.get("dry_run", False)):
                    failed = True
                    break
            if failed:
                break
            r = one(k)
            # Dry run: a field greyed out NOW may be enabled by a controller written earlier in the batch,
            # so it is reported as 'would be written' instead of as an error.
            if dry_run and r.get("enabled") is False:
                _, e = manual_entry(k)
                earlier = [c for c in (e or {}).get("controlled_by", []) if c in done]
                if earlier:
                    r.pop("ok", None)
                    r.pop("error", None)
                    r.update(dry_run=True, note=f"greyed out now; enabled by {', '.join(earlier)} earlier in this batch")
            out.append(r)
            done.add(k)
            if r.get("dialog_open") or not r.get("ok", r.get("dry_run", False)):
                break
        res["order_written"] = [r["key"] for r in out]
        res.update(results=out, ok=len(out) == len(plan) and all(r.get("ok", r.get("dry_run", False)) for r in out))
        return res

    # ---------------- per-object settings, live (existing overrides) ----------------
    # Object list rows (OCR): objects at the left edge; below an object, indented rows for parts,
    # modifiers and SETTINGS GROUPS named after a category ("Speed", "Infill", ...). Selecting a
    # settings row shows its overrides in the sidebar under "Object Settings to modify", as normal
    # fields with 'parameter name' tooltips, each with a remove button at its left. The global quick
    # fields (fill_density, brim, support) at the top of the sidebar are never used here.
    def _object_rows(self):
        """OCR rows of the Plater object list: text, level (object / child), kind (object, settings, part), object index, click position."""
        self.switch_tab("plater")
        dv = next((h for h in children(self.main) if cls(h) == "wxDataView" and shown(h)), None)
        if not dv:
            raise RuntimeError("object list not found")
        # fix_selection: the selected row (white on grey) would otherwise be missing from the OCR result.
        rows = [r for r in ocr_lines(dv, with_left=True, fix_selection=True) if r[0].strip()]
        if not rows:
            return dv, []
        # Scale factor monitor DPI / 96: indents are compared in logical (96 DPI) pixels.
        sc = (user32.GetDpiForWindow(self.main) or 96) / 96
        # A child row whose text is a setting category is a settings group; anything else is a part.
        cats = {str(e.get("category", "")).lower() for e in manual()["settings"].values() if e.get("category")}
        # Group names shown as settings rows that are not spelled like a manual category.
        cats |= {"speed", "infill", "layers and perimeters", "support material", "extruders", "skirt and brim",
                 "advanced", "fuzzy skin", "ironing", "seam", "output options", "multiple extruders"}
        return dv, classify_object_rows(rows, sc, cats)

    def _override_fields(self):
        """{key: (hwnd, kind, remove_button)} of the overrides shown under 'Object Settings to modify'."""
        # The header 'Object Settings to modify' is a Button; overrides are the fields below it.
        # 'Object Settings to modify', 'Part Settings to modify' or 'Layer range Settings to modify'.
        head = next((h for h in children(self.main) if cls(h) == "Button" and shown(h)
                     and "settings to modify" in text(h).lower()), None)
        if not head:
            return {}
        hr = rect(head)
        # Remove buttons: untitled Buttons below the header, at the left edge of the override block.
        btns = [b for b in children(self.main) if cls(b) == "Button" and shown(b) and not text(b).strip()
                and rect(b).top > hr.top and rect(b).left < hr.left + 80]
        out = {}
        for k, entries in self.field_map().items():
            # Only controls inside the block: fill_density also has the global quick field at the top
            # of the sidebar, which field_of() would pick first (override then missing, 2026-11-28).
            inside = [(h_, c_) for h_, c_ in entries if rect(h_).top > hr.top and hr.left <= rect(h_).left <= hr.right]
            h, kind = self.field_of(inside)
            if h:
                fr = rect(h)
                rb = min(btns, key=lambda b: abs((rect(b).top + rect(b).bottom) / 2 - (fr.top + fr.bottom) / 2), default=None)
                # Nearest button must be on the same row (within 30 px), else it belongs to another field.
                if rb is not None and abs((rect(rb).top + rect(rb).bottom) / 2 - (fr.top + fr.bottom) / 2) > 30:
                    rb = None
                out[k] = (h, kind, rb)
        return out

    def _select_row(self, dv, row):
        """Select one object-list row with a posted click (selection only), then check for dialogs."""
        click(dv, row["cx"], row["cy"])
        time.sleep(0.9)
        self.guard("after selecting in the object list")

    def object_overrides_live(self, obj=None):
        """Per-object overrides as PrusaSlicer shows them now (incl. unsaved), for one object
        index or all. Only changes the selection in the object list."""
        dv, rows = self._object_rows()
        res = {}
        for r in rows:
            if r["kind"] != "settings" or (obj is not None and r["object"] != obj):
                continue
            self._select_row(dv, r)
            vals = {k: {"type": kind, "value": self.read(h, kind)} for k, (h, kind, _) in self._override_fields().items()}
            name = next(x["text"] for x in rows if x["level"] == 0 and x["object"] == r["object"])
            gname = f"{r['range']} > {r['text']}" if r.get("range") else r["text"]  # layer range settings
            res.setdefault(r["object"], {"object": name, "groups": {}})["groups"][gname] = vals
        return {"ok": True, "objects": list(res.values()), "rows": [{k: v for k, v in r.items() if k not in ("cx", "cy")} for r in rows]}

    def object_setting_set(self, obj, key, value, dry_run=False):
        """Change an EXISTING per-object override of object index obj (0-based, as listed),
        verified by read-back. New overrides are added in PrusaSlicer (right-click > Add settings)."""
        dv, rows = self._object_rows()
        # An object can have several settings groups (Speed, Infill, ...): find the one holding the key.
        groups = [r for r in rows if r["kind"] == "settings" and r["object"] == obj]
        if not any(r["level"] == 0 and r["object"] == obj for r in rows):
            raise ValueError(f"object index {obj} not found ({sum(r['level'] == 0 for r in rows)} objects)")
        for g in groups:
            self._select_row(dv, g)
            f = self._override_fields()
            k = next((v for v in self._variants(key) if v in f), None)
            if not k:
                continue
            h, kind, _ = f[k]
            before = self.read(h, kind)
            res = {"object": obj, "group": g["text"], "key": k, "type": kind, "before": before, "requested": str(value)}
            if dry_run:
                return {**res, "dry_run": True}
            if self._matches(kind, before, value):
                return {**res, "after": before, "ok": True, "note": "already set"}
            self.write(h, kind, value)
            self._select_row(dv, g)  # the sidebar is rebuilt after a write
            h2 = self._override_fields().get(k, (None,))[0]
            after = self.read(h2, kind) if h2 else None
            return {**res, "after": after, "ok": after is not None and self._matches(kind, after, value),
                    "modified": self.status()["modified"]}
        raise KeyError(f"object {obj} has no override for '{key}'"
                       + (f" (settings groups: {[g['text'] for g in groups]})" if groups else " (no per-object settings)")
                       + ". Add it in PrusaSlicer: right-click the object > Add settings.")

    def object_setting_remove(self, obj, key, confirm=False):
        """Remove an existing per-object override (the object then uses the global value again).
        Needs confirm=True; undo with Ctrl+Z in PrusaSlicer."""
        dv, rows = self._object_rows()
        for g in [r for r in rows if r["kind"] == "settings" and r["object"] == obj]:
            self._select_row(dv, g)
            f = self._override_fields()
            k = next((v for v in self._variants(key) if v in f), None)
            if not k:
                continue
            h, kind, rb = f[k]
            res = {"object": obj, "group": g["text"], "key": k, "value": self.read(h, kind)}
            if rb is None:
                raise RuntimeError("remove button not found")
            if not confirm:
                return {**res, "ok": False, "needs_confirmation": True,
                        "note": "the object then uses the global value. Ask the user, then repeat with confirm=true."}
            w, hh = client_size(rb)
            click(rb, w // 2, hh // 2)
            time.sleep(1.0)
            self.guard("after removing an override")
            # Verify by re-reading the sidebar: the key must have disappeared.
            gone = all(k not in self._override_fields() for _ in [0])
            return {**res, "ok": gone, "removed": gone, "modified": self.status()["modified"]}
        raise KeyError(f"object {obj} has no override for '{key}'")

    # ---------------- mesh analysis / orientation (from the saved project) ----------------
    # These methods read geometry from the SAVED project file, never from the GUI (pure Python on
    # the 3MF). A project with unsaved changes is analysed in its last saved state, and the result
    # says so. Only orientation_suggest(apply=True, confirm=True) touches the GUI (it rotates).
    def _project_meshes(self):
        """(path, objects, note) from the saved .3mf; note warns when the project has unsaved changes."""
        p = self.project_path()
        if p is None:
            raise FileNotFoundError("project file not found: save the project first (the analysis reads the saved .3mf)")
        objs = read_3mf(p)
        st = self.status()
        note = ("project has unsaved changes: the analysis shows the last SAVED geometry"
                if st["modified"] else None)
        return p, objs, note

    def _overhang_deg(self):
        """Support threshold of the print profile in degrees; 45 when it is 0 (automatic)."""
        try:
            v = self._num(self.get("support_material_threshold", "print")["value"])
            return v if v and v > 0 else 45.0  # 0 = automatic in PrusaSlicer; 45 deg is the usual rule
        except Exception:
            return 45.0

    def mesh_analysis(self):
        """Geometry of every object in the saved project: size, volume, surface, bed contact,
        overhangs (vs. the support threshold), support volume estimate, stability, open edges."""
        path, objs, note = self._project_meshes()
        deg = self._overhang_deg()
        out = []
        for i, o in enumerate(objs):
            st = mesh_stats(o["triangles"], deg)
            st.update(index=i, name=o["name"], printable=o["printable"])
            if o["skipped_triangles"]:
                st["modifier_triangles_ignored"] = o["skipped_triangles"]
            # Plain-language hints from the figures; thresholds are rules of thumb, not PrusaSlicer values.
            hints = []
            if st.get("open_or_nonmanifold_edges"):
                hints.append(f"{st['open_or_nonmanifold_edges']} open / non-manifold edges: repair the mesh (Fix by Windows repair)")
            if st.get("overhang_share_pct", 0) > 5 and st.get("support_volume_est_mm3", 0) > 0:
                hints.append("noticeable overhangs: try orientation_suggest, or supports")
            if st.get("stability") and st["stability"] > 1.5:
                hints.append("tall on a small footprint: brim recommended, check stability")
            if st.get("bed_contact_mm2", 0) < 50:
                hints.append("small bed contact: adhesion risk, brim recommended")
            st["hints"] = hints
            out.append(st)
        return {"ok": True, "project_file": str(path), "overhang_threshold_deg": deg, "objects": out,
                **({"note": note} if note else {})}

    def orientation_suggest(self, index=0, apply=False, confirm=False):
        """Rank orientations of object 'index' (support volume, height, bed contact). apply=True
        rotates the selected object in PrusaSlicer via 'Rotate (relative)' (needs confirm=True;
        undo with Ctrl+Z in PrusaSlicer). Only for plates with a single object."""
        path, objs, note = self._project_meshes()
        if not (0 <= index < len(objs)):
            raise ValueError(f"object index 0-{len(objs) - 1}")
        rows = suggest_orientation(objs[index]["triangles"], self._overhang_deg())
        res = {"ok": True, "object": objs[index]["name"], "ranking": rows, "best": rows[0],
               "note": "score: 60 % support volume, 25 % height, 15 % bed contact (lower is better)"
                       + (f"; {note}" if note else "")}
        if not apply:
            return res
        best = rows[0]
        if best["orientation"] == "current":
            res["applied"] = False
            res["note2"] = "the current orientation is already the best"
            return res
        # The rotation fields act on the SELECTED object; with one object the selection is unambiguous.
        if len(objs) != 1:
            raise ValueError("apply only works with a single object on the plate (selection is ambiguous)")
        if note:
            raise ValueError("save the project first: the ranking must match the current geometry")
        if not confirm:
            res.update(ok=False, needs_confirmation=True,
                       note2=f"rotates the object by X {best['rotate_x_deg']} / Y {best['rotate_y_deg']} degrees. "
                             "Ask the user, then repeat with apply=true, confirm=true.")
            return res
        self.guard("before rotating")
        self.switch_tab("plater")
        canvas = next((h for h in children(self.main) if cls(h) == "wxGLCanvas" and shown(h)), None)
        x0 = rect(canvas).right if canvas else 0
        lab = next((h for h in children(self.main) if cls(h) == "Static" and shown(h)
                    and text(h).strip().startswith("Rotate") and rect(h).left >= x0), None)
        if not lab:
            raise RuntimeError("'Rotate (relative)' fields not found: select the object on the plate first")
        top = rect(lab).top
        # The X / Y / Z edit fields sit on the same row as the 'Rotate' label, left to right.
        edits = sorted([h for h in children(self.main) if cls(h) == "Edit" and shown(h)
                        and abs(rect(h).top - top) <= 8 and rect(h).left > rect(lab).left], key=lambda h: rect(h).left)
        if len(edits) != 3:
            raise RuntimeError("rotation fields not found")
        # Only X and Y are rotated (Z rotation does not change supports); each value committed with Enter.
        for h, val in ((edits[0], best["rotate_x_deg"]), (edits[1], best["rotate_y_deg"])):
            if abs(val) < 1e-6:
                continue
            buf = ctypes.create_unicode_buffer(f"{val:g}")
            user32.SendMessageW(h, WM_SETTEXT, 0, ctypes.addressof(buf))
            key(h, 0x0D, 0x1C)
            time.sleep(1.0)
            self.guard("after rotating")
        info = self.selected_object_info()
        z = self._num((info["manipulation"].get("Size [World]") or {}).get("z"))
        res.update(applied=True, size_after=info["manipulation"].get("Size [World]"),
                   # Plausibility check: the new Z size must match the height the ranking predicted.
                   height_ok=z is not None and abs(z - best["height_mm"]) < 0.5,
                   modified=self.status()["modified"], undo="Ctrl+Z in PrusaSlicer, or rotate back")
        return res

    # ---------------- project safety: backup copies of the saved project ----------------
    # project_backup() copies the SAVED .3mf (plus a settings snapshot) into backups/; saving the
    # project first is a risky menu command and therefore needs confirm=true.
    BACKUP_DIR = BACKUP_DIR  # value in the constants block at the top

    def project_path(self):
        """Path of the open project's .3mf: the [recent_projects] entry of PrusaSlicer.ini whose
        file name matches the window title. None for a never-saved project."""
        name = self.status()["project"]
        ini = Path(os.environ.get("APPDATA", "")) / "PrusaSlicer" / "PrusaSlicer.ini"
        try:
            # PrusaSlicer exposes no API for the open file: the title holds only the name, the full path
            # comes from the recent-projects list (the open project is always in it once saved).
            t = ini.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return None
        # Entries look like '1 = C:\path\file.3mf'; the section ends at the next '[...]' header.
        sec = t.split("[recent_projects]", 1)[1] if "[recent_projects]" in t else ""
        for m in re.finditer(r"^\s*\d+\s*=\s*(.+?)\s*$", sec.split("\n[", 1)[0], re.M):
            p = Path(m.group(1))
            if p.stem == name and p.exists():
                return p
        return None

    def project_backup(self, save_first=False, confirm=False, note=""):
        """Copy the saved .3mf to backups/<name>_<timestamp>.3mf and save a settings snapshot.
        Unsaved changes are only in PrusaSlicer's memory: with save_first=True the project is saved
        first (File/Save Project), which needs confirm=True because it overwrites the .3mf."""
        import shutil
        st = self.status()
        src = self.project_path()
        if src is None:
            return {"ok": False, "error": "project file not found (never saved, or not in PrusaSlicer's recent projects)"}
        res = {"project": st["project"], "file": str(src), "unsaved_changes": st["modified"]}
        if save_first and st["modified"]:
            if not confirm:
                res.update(ok=False, needs_confirmation=True,
                           note="Saving overwrites the .3mf with the current state. Ask the user, then repeat with confirm=true.")
                return res
            # Same as Ctrl+S by the user; confirm was already given by the caller.
            r = self.run_menu("File/Save Project", confirm=True)
            time.sleep(1.5)
            if not r.get("ok") or self.status()["modified"]:
                res.update(ok=False, error="saving did not complete", save=r)
                return res
            res["saved"] = True
        # Timestamped copy: backups never overwrite each other.
        stamp = time.strftime("%Y%m%d-%H%M%S")
        self.BACKUP_DIR.mkdir(exist_ok=True)
        dst = self.BACKUP_DIR / f"{src.stem}_{stamp}{src.suffix}"
        shutil.copy2(src, dst)
        # The snapshot also holds UNSAVED values, which the .3mf copy does not.
        snap = self.snapshot_save(f"backup_{src.stem}_{stamp}", note or "project backup")
        res.update(ok=True, backup=str(dst), size_kb=round(dst.stat().st_size / 1024, 1), snapshot=snap["name"])
        if st["modified"] and not res.get("saved"):
            res["note"] = ("the .3mf copy is the last SAVED state; the current unsaved values are in the snapshot "
                           f"'{snap['name']}' (snapshot_restore brings them back)")
        return res

    @classmethod
    def backup_list(cls):
        """Project backups in backups/, newest first (no GUI)."""
        files = sorted(cls.BACKUP_DIR.glob("*.3mf"), key=lambda p: -p.stat().st_mtime) if cls.BACKUP_DIR.exists() else []
        return [{"file": str(p), "name": p.name, "size_kb": round(p.stat().st_size / 1024, 1),
                 "created": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p.stat().st_mtime))} for p in files]

    # ---------------- self-check (after PrusaSlicer or MCP updates) ----------------
    # self_check() tests every GUI assumption this file relies on (main window, tooltips, tabs,
    # page tree, mode button, preset combos, menu bar, OCR) and reports each one. Run it after a
    # PrusaSlicer update before trusting any write; write_test=True also does one reversible write.
    def self_check(self, write_test=False):
        """Check every GUI assumption the MCP relies on and report pass / fail per item.
        Read only, except write_test=True: fill_angle is changed and restored once."""
        t0 = time.time()
        checks = []

        def c(name, fn):
            """Run one self-check item and record ok / info (exceptions count as failed)."""
            try:
                ok, info = fn()
            except Exception as e:
                ok, info = False, f"{type(e).__name__}: {e}"
            checks.append({"check": name, "ok": bool(ok), "info": info})
        start = self.view_state()
        # Each check is one named assumption; an exception inside a check counts as a failure, not a crash.
        ver = self.version()
        c("version matches manual", lambda: (ver == MANUAL_VERSION, f"PrusaSlicer {ver}, manual {MANUAL_VERSION}"))
        idx = self.load_index()
        c("settings index for this version", lambda: (idx is not None, f"{len((idx or {}).get('keys', {}))} keys"
                                                     if idx else "missing or other version (rebuilds on first use)"))
        c("top bar tabs (4)", lambda: (len(self.tab_items()) >= 4, f"{len(self.tab_items())} tabs"))
        trees = {}
        for t, key in (("print", "layer_height"), ("filament", "temperature"), ("printer", "nozzle_diameter")):
            def tab_check(t=t):
                """Self-check of one settings tab: page tree present with more than 3 pages."""
                self.switch_tab(t)
                trees[t] = self.current_tree()
                return bool(trees[t]) and len(self.pages()) > 3, f"{len(self.pages())} pages"
            c(f"{t}: page tree", tab_check)
            c(f"{t}: field tooltips ('parameter name : key')", lambda key=key: (self.get(key)["value"] != "", f"{key} = {self.get(key)['value']}"))
            c(f"{t}: preset field", lambda t=t: (bool(text(self.preset_combo(t))), text(self.preset_combo(t))))
        c("checkbox image detection", lambda: (self.get("ironing")["value"] in ("on", "off"), self.get("ironing")["value"]))
        c("choice field", lambda: (bool(self.get("fill_pattern")["value"]), self.get("fill_pattern")["value"]))
        c("menu bar", lambda: (len(self.menu_items()) > 30, f"{len(self.menu_items())} entries"))
        c("GUI mode (OCR)", lambda: (self.current_mode() in self.MODES, self.current_mode()))
        c("Windows OCR", lambda: (len(ocr_lines(self.tab_items()[0])) >= 0, "engine available"))
        c("sliced info / slice button", lambda: (self._slice_button() is not None or self.switch_tab("plater") and self._slice_button() is not None,
                                                 text(self._slice_button()) if self._slice_button() else "not found"))
        c("no dialog open", lambda: (not self.dialogs(), self.dialog_info()))
        if write_test:
            def wt_():
                """Self-check write test: change fill_angle, read back, restore."""
                orig = self.get("fill_angle")["value"]
                r1 = self.set("fill_angle", "31" if orig != "31" else "32")
                r2 = self.set("fill_angle", orig)
                return r1.get("ok") and r2.get("ok"), f"{orig} -> {r1.get('after')} -> {r2.get('after')}"
            c("write + read-back + restore", wt_)
        self.restore_view(start, trees)
        failed = [x for x in checks if not x["ok"]]
        return {"ok": not failed, "passed": len(checks) - len(failed), "total": len(checks), "failed": failed,
                "checks": checks, "seconds": round(time.time() - t0, 1), "mcp_version": VERSION,
                "advice": None if not failed else "see README 'After a PrusaSlicer update'; rebuild_index for index "
                                                  "problems, regenerate the manual for a new version"}

    # ---------------- feedback store: print results ----------------
    # print_feedback.jsonl: one line per real print result (rating, issues, presets, key settings),
    # used by diagnose_print to see whether a defect happened before with similar settings.
    FEEDBACK_FILE = FEEDBACK_FILE  # value in the constants block at the top
    FEEDBACK_KEYS = FEEDBACK_KEYS  # value in the constants block at the top

    def feedback_save(self, rating, notes="", adhesion=None, strength=None, surface=None, issues=None,
                      recipe=None, capture_settings=True):
        """Append one print result (1-5 ratings) with presets and key settings of the open project."""
        for k, v in (("rating", rating), ("adhesion", adhesion), ("strength", strength), ("surface", surface)):
            if v is not None and not (1 <= int(v) <= 5):
                raise ValueError(f"{k} must be 1-5")
        st = self.status()
        e = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "project": st["project"], "rating": int(rating),
             "adhesion": adhesion, "strength": strength, "surface": surface, "issues": issues or [],
             "notes": notes, "recipe": recipe}
        # Only presets + a few key settings: enough to compare prints later without a 45 s full capture.
        if capture_settings:
            start = self.view_state()
            trees = {}
            e["presets"] = {}
            for t in ("print", "filament", "printer"):
                e["presets"][t] = text(self.preset_combo(t))
                trees[t] = self.current_tree()
            e["settings"] = {}
            for k in self.FEEDBACK_KEYS:
                try:
                    e["settings"][k] = self.get(k)["value"]
                except Exception:
                    pass
            self.restore_view(start, trees)
        # JSON Lines: one result per line, append only; empty fields are left out.
        with open(self.FEEDBACK_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps({k: v for k, v in e.items() if v not in (None, [], "")}, ensure_ascii=False) + "\n")
        return {"ok": True, "saved": e, "file": str(self.FEEDBACK_FILE)}

    @classmethod
    def feedback_list(cls, query=None, limit=20):
        """Saved print results, newest first, optionally filtered by any text (no GUI)."""
        if not cls.FEEDBACK_FILE.exists():
            return []
        rows = [json.loads(l) for l in cls.FEEDBACK_FILE.read_text(encoding="utf-8").splitlines() if l.strip()]
        if query:
            q = query.lower()
            rows = [r for r in rows if q in json.dumps(r, ensure_ascii=False).lower()]
        return rows[-limit:][::-1]

    def read_keys(self, keys):
        """{key: value} of several settings (read only); keys without a field are left out. The
        user's tab and page are restored afterwards (as in feedback_save)."""
        start = self.view_state()
        out = {}
        for k in keys:
            try:
                out[k] = self.get(k)["value"]
            except Exception:
                pass  # hidden for this printer / not in the GUI: the diagnosis shows it without a value
        trees = {}
        for t in ("print", "filament", "printer"):
            self.switch_tab(t)
            trees[t] = self.current_tree()
        self.restore_view(start, trees)
        return out

    # ---------------- screenshot ----------------
    # Pictures for Claude to look at, taken in the background with PrintWindow (no focus change).
    SHOT_DIR = SHOT_DIR  # value in the constants block at the top

    def screenshot(self, view="current", max_w=1600):
        """PNG of PrusaSlicer in the background: view = '3d' (Plater 3D view), 'preview'
        (sliced layer preview; slices first if needed), 'window' (whole main window) or
        'current' (the 3D canvas if the Plater is shown, else the whole window).
        Also saved as screenshots/<view>.png. Returns (png_bytes, info)."""
        view = view.lower()
        # 3D view / preview are switched via the Window menu (WM_COMMAND), like Ctrl+5 / Ctrl+6.
        if view in ("3d", "preview"):
            self.switch_tab("plater")
            it, _ = self.find_menu("Window/3D" if view == "3d" else "Window/Preview")
            if it:
                user32.PostMessageW(self.main, WM_COMMAND, it["id"], 0)
                time.sleep(1.0)
            if view == "preview" and not self.slice_info(with_weight=False).get("sliced"):
                self.slice()
                user32.PostMessageW(self.main, WM_COMMAND, it["id"], 0)
                time.sleep(1.0)
        canvas = next((h for h in children(self.main) if cls(h) == "wxGLCanvas" and shown(h)), None)
        target = self.main if view == "window" or not canvas else canvas
        w, hh, raw = capture_fit(target, max_w)
        data = png_bytes(w, hh, raw)
        self.SHOT_DIR.mkdir(exist_ok=True)
        path = self.SHOT_DIR / f"{view}.png"
        path.write_bytes(data)
        info = {"view": view, "width": w, "height": hh, "file": str(path), "page": self.current_page()}
        # 2026-11-29 (full suite): the 3D canvas was plain white on the real screen too (PrusaSlicer
        # had stopped drawing it); a picture of one colour is said, not passed off as the model.
        g = raw[1::4 * 61]
        if target is canvas and g and max(g) - min(g) < 4:
            info["blank"] = True
            info["warning"] = ("the 3D canvas is a single colour: PrusaSlicer is not drawing it (check the screen; "
                               "restarting PrusaSlicer usually fixes it). The picture shows no model.")
        return data, info

    # ---------------- variant comparison (slice several setting variants) ----------------
    # compare_variants() slices the open project once per variant (each starts from the original
    # values), reads time / filament / cost from the sidebar and restores every touched setting at
    # the end, also after errors, so the project ends as it started.
    def compare_variants(self, variants, baseline=True, power_w=None, price_kwh=None, wait_s=300):
        """Slice the plate once per variant and compare time / filament / weight / cost.
        variants = {"name": {key: value, ...}, ...}. Every touched setting is restored to its
        original value at the end (also after errors), so the project ends as it started.
        power_w + price_kwh add an electricity estimate (energy = power x print time)."""
        t0 = time.time()
        # Every key touched by any variant; all of them are read now and restored at the end.
        keys = sorted({k for v in variants.values() for k in v})
        orig = {k: self.get(k)["value"] for k in keys}  # original values of every touched key
        rows, errors = [], []

        def row(name, info, values):
            """One comparison row from slice info: time, filament, cost, optional energy and electricity cost."""
            t = (info.get("time") or {}).get("normal", {})
            r = {"variant": name, "values": values, "time": t.get("text"), "time_s": t.get("seconds"),
                 "filament_g": info.get("filament_g"), "filament_m": info.get("filament_m"),
                 "cost": info.get("cost")}
            if power_w and t.get("seconds"):
                kwh = power_w * t["seconds"] / 3600 / 1000
                r["energy_kwh"] = round(kwh, 3)
                if price_kwh:
                    r["electricity_cost"] = round(kwh * price_kwh, 2)
                    r["total_cost"] = round((r["cost"] or 0) + r["electricity_cost"], 2)
            return r
        try:
            if baseline:
                info = self.slice(wait_s)
                if info.get("ok"):
                    rows.append(row("baseline (current)", info, {k: orig[k] for k in keys}))
                else:
                    errors.append({"variant": "baseline", "error": info.get("error") or info.get("note")})
            for name, vals in variants.items():
                # each variant starts from the original values, plus its own changes
                full = {k: vals.get(k, orig[k]) for k in keys}
                b = self.apply_batch(full)
                if not b.get("ok"):
                    errors.append({"variant": name, "error": b.get("error") or "write failed",
                                   "warnings": b.get("warnings"),
                                   "failed": [r for r in b.get("results", []) if not r.get("ok")][:2]})
                    continue
                info = self.slice(wait_s)
                if info.get("ok"):
                    rows.append(row(name, info, vals))
                else:
                    errors.append({"variant": name, "error": info.get("error") or info.get("note")})
        finally:
            # finally: the originals are written back even if a variant failed, and checked twice.
            restore = self.restore_values(orig)
        # Deltas in % against the baseline row, if it was sliced.
        base = rows[0] if baseline and rows and rows[0]["variant"].startswith("baseline") else None
        if base:
            for r in rows[1:]:
                for f in ("time_s", "filament_g", "cost"):
                    if r.get(f) is not None and base.get(f):
                        r[f + "_delta_pct"] = round((r[f] - base[f]) / base[f] * 100, 1)
        st = self.status()
        res = {"ok": not errors and restore["ok"], "rows": rows, "errors": errors,
               "restored": restore["ok"], "modified": st["modified"],
               "seconds": round(time.time() - t0, 1),
               "note": "time = normal mode; deltas relative to the baseline"}
        if not restore["ok"]:
            res["not_restored"] = restore["wrong"]
            res["warning"] = ("SETTINGS NOT RESTORED: tell the user at once and set these back before slicing or printing: "
                              + ", ".join(f"{k} = {v['should_be']}" for k, v in restore["wrong"].items()))
        return res

    def restore_values(self, orig, rounds=5):
        """Write values back and prove it: every key is read again, and only two complete, correct
        readings in a row count. Unlike apply_batch one failing key does not stop the others. Returns
        {'ok', 'wrong': {key: {'is', 'should_be'}}}."""
        wrong, clean = {}, 0
        for n in range(rounds):
            if n:
                time.sleep(RESTORE_PAUSE_S)  # a late reaction of PrusaSlicer must show up in the next reading
            wrong = {}
            for k, v in orig.items():
                try:
                    g = self.get(k)
                    if not self._matches(g["type"], g["value"], v):
                        wrong[k] = {"is": g["value"], "should_be": v}
                except NotRunning:
                    raise
                except Exception as e:
                    wrong[k] = {"is": f"not readable: {e}", "should_be": v}
            if not wrong:
                clean += 1
                if clean == 2:
                    return {"ok": True, "wrong": {}}
                continue
            clean = 0
            todo = {k: orig[k] for k in wrong}
            try:
                b = self.apply_batch(todo, ignore_warnings=True)
                for k in todo:
                    if k not in b.get("order_written", []):  # the batch stopped before this one
                        self.set(k, orig[k])
            except NotRunning:
                raise
            except Exception:
                pass  # e.g. an open dialog: the next reading reports what is still wrong
        return {"ok": False, "wrong": wrong} if wrong else {"ok": True, "wrong": {}}

    # ---------------- Plater: objects on the plate (read only) ----------------
    # The object list is a custom-drawn wxDataView: names are read by OCR (indent = level:
    # objects, then parts / modifiers / painted regions / settings). The sidebar below it shows
    # the SELECTED object: 'Object manipulation' (Edit fields per axis) and 'Info' (Static texts).
    def selected_object_info(self):
        """Position / rotation / scale / size and info (size, volume, facets, errors) of the
        object currently selected on the plate, as PrusaSlicer shows them."""
        self.switch_tab("plater")
        canvas = next((h for h in children(self.main) if cls(h) == "wxGLCanvas" and shown(h)), None)
        x0 = rect(canvas).right if canvas else 0
        # All labels and edit fields of the sidebar (right of the 3D canvas): (top, left, class, text).
        ctl = [(rect(h).top, rect(h).left, cls(h), text(h)) for h in children(self.main)
               if shown(h) and rect(h).left >= x0 and cls(h) in ("Static", "Edit")]
        statics = [c for c in ctl if c[2] == "Static"]
        manip, info = {}, {}
        # A label ends with ':'; three Edit fields in its row = x / y / z, else a Static value = info line.
        for top, left, _, t in statics:
            lab = t.strip()
            if not lab.endswith(":"):
                continue
            row = sorted([c for c in ctl if abs(c[0] - top) <= 8 and c[1] > left], key=lambda c: c[1])
            edits = [c[3] for c in row if c[2] == "Edit"]
            if len(edits) == 3:
                manip[lab.rstrip(":")] = dict(zip("xyz", edits))
            else:
                val = next((c[3] for c in row if c[2] == "Static" and c[3].strip() and not c[3].strip().endswith(":")), None)
                if val:
                    info[lab.rstrip(":")] = val.strip()
        status = next((t for _, _, _, t in statics if "error" in t.lower() or "repaired" in t.lower()), None)
        if status:
            info["status"] = status.strip()
        # Labels of the global quick fields higher up in the sidebar are not object info.
        drop = ("Print settings", "Filament", "Printer", "Supports", "Infill", "Brim")
        info = {k: v for k, v in info.items() if k not in drop}
        return {"selected": bool(manip or info), "manipulation": manip, "info": info,
                "note": "units as shown (mm, %, degrees); rotation is relative"}

    # ---------------- Plater: move / scale / size the selected object ----------------
    # The 'Object manipulation' panel has one row of X / Y / Z edit fields per label: Position (mm,
    # object centre), Rotate (relative), Scale factors (%), Size (mm). A value is committed with Enter,
    # like typing it; PrusaSlicer takes an undo snapshot per change (Edit > Undo reverts it).
    MANIP_LABELS = MANIP_LABELS  # value in the constants block at the top

    @staticmethod
    def transform_plan(position=None, scale=None, size=None):
        """Validated list of (group, axis, value) writes. position = {x, y} mm, scale = % (number =
        uniform, or {axis: %}), size = {axis: mm}. Raises ValueError for unsafe or ambiguous input."""
        if scale is not None and size is not None:
            raise ValueError("give either scale or size, not both (they change the same thing)")
        plan = []
        for group, vals in (("position", position), ("scale", scale), ("size", size)):
            if vals is None:
                continue
            if group == "scale" and not isinstance(vals, dict):
                vals = {"x": vals, "_uniform": True}  # one number = uniform: X is written, Y / Z follow
            for ax, v in vals.items():
                if ax == "_uniform":
                    continue
                ax = str(ax).lower()
                if ax not in ("x", "y", "z"):
                    raise ValueError(f"{group}: unknown axis '{ax}' (x, y, z)")
                if group == "position" and ax == "z":
                    raise ValueError("position z is not set: PrusaSlicer keeps objects on the bed "
                                     "(a lower Z would sink and cut the object)")
                v = to_float(v, f"{group} {ax}")
                if group != "position" and not 0 < v <= 100000:
                    raise ValueError(f"{group} {ax} must be > 0")
                plan.append((group, ax, v, bool(vals.get("_uniform"))))
        if not plan:
            raise ValueError("nothing to change: give position, scale or size")
        return plan

    def _manip_fields(self):
        """{'position' | 'scale' | 'size': {'x': hwnd, 'y': ..., 'z': ...}} of the Object manipulation panel."""
        canvas = next((h for h in children(self.main) if cls(h) == "wxGLCanvas" and shown(h)), None)
        x0 = rect(canvas).right if canvas else 0
        side = [h for h in children(self.main) if shown(h) and rect(h).left >= x0]
        out = {}
        for lab in (h for h in side if cls(h) == "Static"):
            t = text(lab).strip().rstrip(":")
            group = next((g for g, pre in self.MANIP_LABELS.items() if t.startswith(pre)), None)
            if not group or group in out:
                continue
            top = rect(lab).top
            # Three Edit fields on the label's row, left to right = X, Y, Z.
            edits = sorted([h for h in side if cls(h) == "Edit" and abs(rect(h).top - top) <= 8
                            and rect(h).left > rect(lab).left], key=lambda h: rect(h).left)
            if len(edits) == 3:
                out[group] = dict(zip("xyz", edits))
        return out

    def _manip_values(self):
        """{'position': {'x': '125', ...}, 'scale': ..., 'size': ...} as shown now."""
        return {g: {ax: text(h).strip() for ax, h in f.items()} for g, f in self._manip_fields().items()}

    def object_transform(self, index=None, position=None, scale=None, size=None, confirm=False):
        """Move (X / Y), scale (%) or size (mm) the selected object, or object 'index' (0-based, as in
        the object list, selected first). Needs confirm=True; every axis is read back."""
        plan = self.transform_plan(position, scale, size)
        self.switch_tab("plater")
        name = None
        if index is not None:
            dv, rows = self._object_rows()
            row = next((r for r in rows if r["level"] == 0 and r["object"] == index), None)
            if row is None:
                raise ValueError(f"object index {index} not found ({sum(r['level'] == 0 for r in rows)} objects)")
            self._select_row(dv, row)
            name = row["text"]
        fields = self._manip_fields()
        if not all(g in fields for g in self.MANIP_LABELS):
            raise RuntimeError("Object manipulation fields not found: select ONE object on the plate first")
        before = self._manip_values()
        res = {"object": name, "before": before,
               "planned": [{"field": g, "axis": ax, "value": v} for g, ax, v, _ in plan]}
        if not confirm:
            res.update(ok=False, needs_confirmation=True,
                       note="Changes the object on the plate. Ask the user, then repeat with confirm=true "
                            "(undo: Edit > Undo in PrusaSlicer).")
            return res
        self.guard("before transforming")
        writes = 0  # each committed field = one PrusaSlicer undo step
        for g, ax, v, uniform in plan:
            self._manip_write(g, ax, v)
            writes += 1
            if uniform:
                # Uniform-scaling lock off: Y and Z did not follow X, so they are written as well.
                now = self._manip_values()["scale"]
                for other in "yz":
                    if not self.same(now[other], f"{v:g}"):
                        self._manip_write(g, other, v)
                        writes += 1
        after = self._manip_values()
        checks = [{"field": g, "axis": ax, "requested": v, "after": after[g][ax],
                   "ok": abs((self._num(after[g][ax]) or 0) - v) <= max(0.02, abs(v) * 1e-3)}
                  for g, ax, v, _ in plan]
        res.update(after=after, checks=checks, ok=all(c["ok"] for c in checks), fields_written=writes,
                   modified=self.status()["modified"], undo=f"Edit > Undo in PrusaSlicer, {writes} step(s)")
        if not res["ok"] and any(g != "position" for g, *_ in plan):
            res["note"] = ("a later field changed an earlier one: PrusaSlicer's uniform-scaling lock is on "
                           "(per-axis scale / size needs the lock opened in Object manipulation)")
        return res

    def _manip_write(self, group, axis, value):
        """Type one value into an Object manipulation field and commit it with Enter, then check for dialogs."""
        h = self._manip_fields()[group][axis]  # fresh handle: the panel may rebuild after a change
        buf = ctypes.create_unicode_buffer(f"{value:g}")
        user32.SendMessageW(h, WM_SETTEXT, 0, ctypes.addressof(buf))
        key(h, 0x0D, 0x1C)
        time.sleep(0.9)
        self.guard(f"after setting {group} {axis}")

    def plater_objects(self):
        """Rows of the object list (OCR, incl. the selected row) with level and kind, plus details
        of the selected object."""
        _, rows = self._object_rows()
        items = [{"name": r["text"], "level": r["level"], "kind": r["kind"], "object": r["object"]} for r in rows]
        return {"ok": True, "objects": sum(1 for i in items if i["level"] == 0), "rows": items,
                "selected": self.selected_object_info(),
                "note": "names read with OCR; long names may be cut by the list width"}

    # ---------------- recipes: named sets of values ----------------
    # recipes/<name>.json = {"name", "description", "settings": {key: value}, "created", "source"}.
    # Applying a recipe is a normal dependency-aware batch (plan, dialog pre-check, read-back).
    RECIPE_DIR = RECIPE_DIR  # value in the constants block at the top

    @classmethod
    def _recipe_path(cls, name):
        """recipes/<name>.json with unsafe characters replaced."""
        safe = re.sub(r"[^\w\-. ]", "_", name).strip() or "recipe"
        return cls.RECIPE_DIR / f"{safe}.json"

    @classmethod
    def recipe_list(cls):
        """Saved recipes with description, source and values (no GUI)."""
        out = []
        for p in sorted(cls.RECIPE_DIR.glob("*.json")) if cls.RECIPE_DIR.exists() else []:
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                out.append({"name": d.get("name", p.stem), "description": d.get("description", ""),
                            "settings": d.get("settings", {}), "source": d.get("source", "")})
            except Exception:
                out.append({"name": p.stem, "error": "unreadable"})
        return out

    @classmethod
    def recipe_load(cls, name):
        """Load a recipe by name; KeyError lists the existing ones."""
        p = cls._recipe_path(name)
        if not p.exists():
            raise KeyError(f"recipe '{name}' not found; existing: {[r['name'] for r in cls.recipe_list()]}")
        return json.loads(p.read_text(encoding="utf-8"))

    @classmethod
    def recipe_save(cls, name, settings, description="", source="user"):
        """Save a recipe. Every key must be a known setting (typos are refused with suggestions)."""
        bad = {k: suggest_keys(k) for k in settings if manual_entry(k)[1] is None}
        if bad:
            raise KeyError(f"unknown settings in recipe: {bad}")
        cls.RECIPE_DIR.mkdir(exist_ok=True)
        # Values stored as strings in GUI notation, exactly as set_setting takes them.
        d = {"_about": "SliceMate-mcp recipe: a named set of setting values (GUI notation)",
             "name": name, "description": description, "source": source,
             "created": time.strftime("%Y-%m-%d %H:%M:%S"), "settings": {k: str(v) for k, v in settings.items()}}
        p = cls._recipe_path(name)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, p)
        return {"ok": True, "name": name, "file": str(p), "settings": d["settings"]}

    def recipe_from_snapshot(self, name, snapshot, description=""):
        """Turn 'what changed since snapshot X' into a recipe (single-line fields only)."""
        d = self.snapshot_diff(snapshot)
        vals = {c["key"]: c["new"] for c in d["changes"] if c["new"] is not None and not c.get("multiline")}
        if not vals:
            return {"ok": False, "error": f"no changes since snapshot '{snapshot}'"}
        return self.recipe_save(name, vals, description or f"changes since snapshot {snapshot}",
                                source=f"snapshot {snapshot}")

    def recipe_apply(self, name, dry_run=False, ignore_warnings=False):
        """Apply a recipe as a dependency-aware batch (apply_batch); dry_run shows the plan only."""
        r = self.recipe_load(name)
        res = self.apply_batch(r["settings"], dry_run=dry_run, ignore_warnings=ignore_warnings)
        res.update(recipe=name, description=r.get("description", ""))
        return res

    # ---------------- what differs from the saved preset / system preset ----------------
    # PrusaSlicer 2.9 draws two icons left of every field directly on the page (no child windows):
    #   lock  (left icon):  orange OPEN lock   = value differs from the system (vendor) preset
    #   arrow (right icon): orange BACK ARROW  = value differs from the last saved preset
    # Unchanged values show a grey lock / white bullet. Page names in the tree turn orange
    # when the page holds changes, so only those pages are opened.
    @staticmethod
    def _orange(r, g, b):
        """PrusaSlicer's accent orange (modified-value icons, checkboxes)?"""
        return r > 200 and 70 < g < 170 and b < 90

    def _orange_share(self, img, x0, x1, y0, y1):
        """Share of orange pixels in a rectangle of a captured image (w, h, BGRA)."""
        W, H, raw = img
        n = c = 0
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                i = (y * W + x) * 4
                n += 1
                c += self._orange(raw[i + 2], raw[i + 1], raw[i])
        return c / max(1, n)

    def _modified_pages(self, tree):
        """Page names whose tree label is drawn orange (page contains unsaved changes)."""
        # One capture of the whole main window; item rectangles are converted to its coordinates.
        mr = rect(self.main)
        img = capture(self.main)
        rm = Remote(self.pid, 64)
        out = []
        try:
            for it, name in self.pages(tree):
                # TVM_GETITEMRECT: the item handle goes in, the RECT (l, t, r, b) comes back in the same buffer.
                rm.write(0, struct.pack("<Q", it) + b"\0" * 8)
                # wParam 1 = rectangle of the label text only (no icon / indent).
                if not user32.SendMessageW(tree, TVM_GETITEMRECT, 1, rm.mem):
                    continue  # item not visible (collapsed / scrolled out): check it anyway
                l, t, r, b = struct.unpack("<iiii", rm.read(0, 16))
                pt = wt.POINT(l, t)
                user32.ClientToScreen(tree, ctypes.byref(pt))
                x0, y0 = pt.x - mr.left, pt.y - mr.top
                # Text strokes are thin: 3 % orange pixels in the label box already means an orange label.
                if self._orange_share(img, x0, x0 + (r - l), y0, y0 + (b - t)) > 0.03:
                    out.append(name)
        finally:
            rm.close()
        return out

    @staticmethod
    def icon_zones(field_left, top, bottom, dpi=96):
        """(arrow, lock) icon rectangles (x0, x1, y0, y1) left of a field, in the same coordinates
        as the field's left / top / bottom. Measured at 96 DPI, scaled to the monitor's DPI."""
        sc = (dpi or 96) / 96
        # Back arrow right next to the field, lock icon further left (PrusaSlicer 2.9 layout).
        return ((field_left - int(24 * sc), field_left - int(2 * sc), top, bottom),
                (field_left - int(48 * sc), field_left - int(26 * sc), top, bottom))

    def _field_icons(self, h, img, mr):
        """Orange share of the (arrow, lock) icons of field h in a main-window image; > 0.08 = orange."""
        fr = rect(h)
        zones = self.icon_zones(fr.left - mr.left, fr.top - mr.top, fr.bottom - mr.top,
                                user32.GetDpiForWindow(self.main))
        return tuple(self._orange_share(img, *z) for z in zones)

    def _page_changes(self, img, mr):
        """Fields on the shown page with orange lock / arrow icons."""
        out = []
        for k, entries in sorted(self.field_map().items()):
            if manual_entry(k)[1] is None:
                continue
            h, kind = self.field_of(entries)
            if not h:
                continue
            # 8 % orange pixels in an icon zone = the icon is drawn orange.
            arrow, lock = self._field_icons(h, img, mr)
            if arrow > 0.08 or lock > 0.08:
                out.append({"key": k, "value": self.read(h, kind), "differs_from_saved": arrow > 0.08,
                            "differs_from_system": lock > 0.08})
        return out

    def preset_changes(self, tabs=None, include_system=False):
        """Settings that differ from the selected preset as last saved (orange arrow), per tab.
        include_system=True also lists values that only differ from the system preset (user
        presets based on a Prusa profile). Only pages marked orange in the tree are opened."""
        t0 = time.time()
        start = self.view_state()
        trees, res = {}, {}
        for t in (tabs or ["print", "filament", "printer"]):
            t = TAB_ALIASES.get(t.lower(), t.lower())
            preset = text(self.preset_combo(t))
            tree = self.current_tree()
            trees[t] = tree
            # Only pages with an orange tree label are opened (fast); fallback below if colours are not seen.
            pages = self._modified_pages(tree)
            if "(modified)" in preset and not pages:
                pages = [n for _, n in self.pages(tree)]  # tree colours not detected: check all
            items = []
            for p in pages:
                self.select_page(p)
                time.sleep(0.2)
                img = capture(self.main)
                for c in self._page_changes(img, rect(self.main)):
                    if c["differs_from_saved"] or include_system:
                        c["page"] = p
                        items.append(c)
            res[t] = {"preset": preset.replace(" (modified)", ""), "modified": "(modified)" in preset,
                      "pages_checked": pages, "changes": items}
        self.restore_view(start, trees)
        return {"tabs": res, "count": sum(len(v["changes"]) for v in res.values()),
                "seconds": round(time.time() - t0, 1),
                "note": "differs_from_saved = orange back arrow, differs_from_system = orange open lock"}

    # ---------------- reset one setting to the saved preset (orange back arrow) ----------------
    # PrusaSlicer's own back arrow left of a field restores the value of the preset as last saved.
    # The icons are drawn by the options panel the field sits on (no child window of their own),
    # so the click is posted to that panel at the arrow's centre; the panel handles it like a real
    # click. Nothing is typed, so the value is exactly the preset's (no rounding, no OCR).
    def reset(self, key, tab=None, dry_run=False):
        """Reset one setting to the saved preset (see _reset); hidden fields switch the GUI mode up and back."""
        try:
            r = self._reset(key, tab, dry_run)
            if self._mode_was:
                r["mode_note"] = f"field is hidden in {self._mode_was} mode; switched up for this call and back"
            return r
        finally:
            self.restore_mode()

    def _reset(self, key, tab=None, dry_run=False):
        """Click the orange back arrow of key's field, then read back value and icon. Refuses
        greyed-out and multi-line fields; stops at the first PrusaSlicer dialog."""
        h, kind = self.locate(key, tab)
        before = self.read(h, kind)
        res = {"key": key, "type": kind, "page": self.current_page(), "before": before}
        if not is_enabled(h):
            res.update(ok=False, enabled=False, error="field is greyed out in PrusaSlicer (has no effect right now)")
            return res
        if kind == "edit" and is_multiline(h):
            res.update(ok=False, error="multi-line field (G-code / notes): reset it in PrusaSlicer")
            return res
        mr = rect(self.main)
        arrow, _ = self._field_icons(h, capture(self.main), mr)
        if arrow <= 0.08:
            # Grey bullet instead of the orange arrow: the value already equals the saved preset.
            res.update(ok=True, after=before, differs_from_saved=False, note="already equals the saved preset")
            return res
        res["differs_from_saved"] = True
        if dry_run:
            res["dry_run"] = True
            return res
        fr = rect(h)
        x0, x1, y0, y1 = self.icon_zones(fr.left, fr.top, fr.bottom, user32.GetDpiForWindow(self.main))[0]
        sx, sy = (x0 + x1) // 2, (y0 + y1) // 2  # screen coordinates of the arrow centre
        # The first ancestor whose rectangle contains the arrow is the panel that draws it
        # (the field itself, and the inner parts of combo boxes, lie right of the icon).
        target = user32.GetParent(h)
        while target:
            r = rect(target)
            if r.left <= sx < r.right and r.top <= sy < r.bottom:
                break
            target = user32.GetParent(target)
        if not target:
            res.update(ok=False, error="panel with the back arrow not found")
            return res
        origin = wt.POINT(0, 0)
        user32.ClientToScreen(target, ctypes.byref(origin))
        click(target, sx - origin.x, sy - origin.y)
        time.sleep(0.5)
        try:
            # Resetting can trigger the same warning dialogs as typing a value (e.g. 100 % + Gyroid).
            self.guard("after reset")
        except DialogOpen as e:
            res.update(ok=False, dialog_open=True, dialogs=self.dialog_info(), error=str(e),
                       note="Stopped. Answer the dialog in PrusaSlicer; no further input was sent.")
            return res
        h2, kind2 = self.locate(key, tab)  # handles may change after the value changed
        after = self.read(h2, kind2)
        still, _ = self._field_icons(h2, capture(self.main), rect(self.main))
        res.update(after=after, ok=still <= 0.08, modified=self.status()["modified"])
        if still > 0.08:
            res["error"] = "back arrow still orange: PrusaSlicer did not take the click"
        return res

    # ---------------- presets (print / filament / printer) ----------------
    # Preset combos (print / filament / printer) sit on the settings tabs and in the Plater sidebar.
    # The list is read by OCR, the wanted preset clicked, the combo text verified. Switching a preset
    # can open PrusaSlicer's 'unsaved changes' dialog: guard() stops there and the user decides.
    def preset_combo(self, tab):
        """Preset field at the top of a settings tab: the widest text-bearing wxWindowNR above the
        page tree."""
        self.switch_tab(tab)
        tree = self.current_tree()
        top = rect(tree).top if tree else 10 ** 6
        # The width separates the preset combo from smaller custom-drawn controls above the tree.
        min_w = int(260 * (user32.GetDpiForWindow(self.main) or 96) / 144)  # ~390 px at 216 DPI
        cands = []
        # Candidates: wide, text-bearing custom controls above the page tree; the topmost widest one wins.
        for h in children(self.main):
            if cls(h) != "wxWindowNR" or not shown(h):
                continue
            t = text(h)
            r = rect(h)
            if t in ("", "panel", "control") or r.top >= top or (r.right - r.left) < min_w:
                continue
            cands.append((r.top, -(r.right - r.left), h))
        if not cands:
            raise RuntimeError(f"Preset field on tab '{tab}' not found")
        return sorted(cands)[0][2]

    def list_presets(self, tab):
        """Names offered in the preset list of a tab (read by OCR, list closed again, nothing selected)."""
        combo = self.preset_combo(tab)
        pop = self._open_list(combo)
        try:
            _, seen, _ = self._walk_list(pop)
        finally:
            self._close_list(combo, pop)
        return {"tab": tab, "current": text(combo), "presets": seen,
                "note": "names read with Windows OCR; small spelling differences are possible"}

    def select_preset(self, tab, name, dry_run=False):
        """Select a preset by (partial) name. Refuses ambiguous names; leaves any
        'unsaved changes' dialog to the user."""
        combo = self.preset_combo(tab)
        before = text(combo)
        res = {"tab": tab, "before": before, "requested": name}
        if self.dialogs():
            res.update(ok=False, dialog_open=True, dialogs=self.dialog_info(),
                       error="PrusaSlicer already shows a dialog; nothing was changed")
            return res
        if norm(before) == norm(name) and not dry_run:
            res.update(after=before, ok=True, note="already selected")
            return res
        pop = self._open_list(combo)
        try:
            best, _, cands = self._walk_list(pop, name)
            if not best:
                res.update(ok=False, error="preset not found in the list (check name / printer compatibility)")
                return res
            if self._ambiguous(cands):
                res.update(ok=False, error="name is ambiguous, please use the full preset name",
                           candidates=[t for _, t in cands[:6]])
                return res
            res["matched"] = best
            if dry_run:
                res["dry_run"] = True
                return res
            hit = self._bring_into_view(pop, best)
            if not hit:
                res.update(ok=False, error="matched entry could not be scrolled into view")
                return res
            click(pop, hit[1], hit[2])
            pop = None
        finally:
            if pop:
                self._close_list(combo, pop)
        # Selecting a preset reloads the tab; PrusaSlicer may ask about unsaved changes now.
        time.sleep(1.5)
        if self.dialogs():
            res.update(ok=False, dialog_open=True, dialogs=self.dialog_info(),
                       note="PrusaSlicer shows a dialog (e.g. unsaved changes). Answer it in PrusaSlicer, then check again.")
            return res
        import difflib
        after = text(combo)
        # Compared with the OCR-matched entry, which may differ slightly from the real name: 0.9, not equality.
        exact = difflib.SequenceMatcher(None, norm(after), norm(res["matched"])).ratio()
        res.update(after=after, ok=exact >= 0.9, modified=self.status()["modified"])
        return res

    # ---------------- menu bar (File, Edit, Window, View, Configuration, Help) ----------------
    MENU_SAFE = MENU_SAFE  # value in the constants block at the top

    @staticmethod
    def _clean(t):
        """Menu text without accelerator ('&', '\\tCtrl+S'), LTR marks and ellipsis character."""
        return t.split("\t")[0].replace("&", "").replace("‪", "").replace("…", "...").strip()

    def menu_items(self):
        """Flat list of menu entries: path ('File/Export/Export G-code...'), id, enabled, checked."""
        out = []

        def walk(menu, prefix, depth):
            """Recursive menu walk: collect leaf entries with path, id, enabled, checked."""
            n = user32.GetMenuItemCount(menu)
            for i in range(max(0, n)):
                buf = ctypes.create_unicode_buffer(512)
                user32.GetMenuStringW(menu, i, buf, 512, 0x400)  # MF_BYPOSITION
                st = user32.GetMenuState(menu, i, 0x400)
                name = self._clean(buf.value)
                if not name:
                    continue  # separator
                # Sub menu: recurse (depth limit as a guard); leaf: record the command id for WM_COMMAND.
                sub = user32.GetSubMenu(menu, i)
                path = f"{prefix}/{name}" if prefix else name
                if sub and depth < 4:
                    walk(sub, path, depth + 1)
                else:
                    out.append({"path": path, "id": user32.GetMenuItemID(menu, i),
                                "enabled": not (st & 0x3), "checked": bool(st & 0x8)})  # MF_GRAYED|DISABLED, MF_CHECKED
        bar = user32.GetMenu(self.main)
        if not bar:
            raise RuntimeError("Menu bar not found")
        # wx enables / disables items (Undo, Redo, Paste ...) only when a menu opens. WM_INITMENUPOPUP
        # runs those update handlers without showing the menu, so the states read below are current.
        for i in range(max(0, user32.GetMenuItemCount(bar))):
            sub = user32.GetSubMenu(bar, i)
            if sub:
                user32.SendMessageW(self.main, WM_INITMENUPOPUP, sub, i)
        walk(bar, "", 0)
        return out

    def find_menu(self, path):
        """Fuzzy path match on the last path parts ('View/Top', 'Export Config', typos ok)."""
        # Compare only the last path parts: 'Export G-code' finds 'File/Export/Export G-code...'.
        want = [norm(x) for x in re.split(r"[/>]", path) if x.strip()]
        best, score = None, 0.0
        for it in self.menu_items():
            parts = [norm(x) for x in it["path"].split("/")]
            if len(parts) < len(want):
                continue
            tail = parts[-len(want):]
            sc = sum(similar(a, b) for a, b in zip(tail, want)) / len(want)
            if sc > score:
                best, score = it, sc
        return (best, score) if score >= 0.85 else (None, score)

    def run_menu(self, path, confirm=False):
        """Send a menu command as WM_COMMAND. Risky commands need confirm=True (user's OK)."""
        it, score = self.find_menu(path)
        if not it:
            return {"ok": False, "error": f"menu item '{path}' not found"}
        res = {"item": it["path"], "id": it["id"]}
        if not it["enabled"]:
            res.update(ok=False, error="menu item is disabled right now")
            return res
        safe = any(it["path"].lower().startswith(p) for p in self.MENU_SAFE)
        if not safe and not confirm:
            res.update(ok=False, needs_confirmation=True,
                       note="This menu command can change, save, load, send or close something. "
                            "Ask the user, then call again with confirm=true.")
            return res
        if self.dialogs():
            res.update(ok=False, dialog_open=True, dialogs=self.dialog_info(),
                       error="PrusaSlicer already shows a dialog; nothing was run")
            return res
        user32.PostMessageW(self.main, WM_COMMAND, it["id"], 0)  # no menu opening needed
        time.sleep(1.2)
        res["ok"] = True
        d = self.dialog_info()
        if d:
            res.update(dialog_open=True, dialogs=d, note="A dialog/window opened; it is left for the user.")
        return res


# =============================================================================================
# Printer status via PrusaLink (local network, read only, no PrusaSlicer needed)
# =============================================================================================
# prusalink.json in the data folder (default: next to this script) holds only the printer address: {"host": "192.168.1.50"}.
# The password lives in the Windows Credential Manager (encrypted with the user's Windows
# login via DPAPI, never in a file or chat). Stored once by the user at a hidden prompt:
#     cmdkey /generic:PrusaLink /user:maker /pass
# (cmdkey asks for the password without echoing it). For an API key instead of digest auth:
#     cmdkey /generic:PrusaLink /user:apikey /pass        (enter the key at the prompt)
# Optional key in prusalink.json: "credential" (other Credential Manager name). A plain
# "password" / "api_key" in the file still works but is reported as insecure.
# The printer shows user and password under Settings > Network > PrusaLink.


class CREDENTIALW(ctypes.Structure):
    """Win32 CREDENTIALW struct (wincred.h) as returned by CredReadW; only UserName and the blob are used."""
    _fields_ = [("Flags", wt.DWORD), ("Type", wt.DWORD), ("TargetName", wt.LPWSTR),
                ("Comment", wt.LPWSTR), ("LastWritten", wt.FILETIME), ("CredentialBlobSize", wt.DWORD),
                ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)), ("Persist", wt.DWORD),
                ("AttributeCount", wt.DWORD), ("Attributes", ctypes.c_void_p),
                ("TargetAlias", wt.LPWSTR), ("UserName", wt.LPWSTR)]


def read_credential(target):
    """(user, secret) of a generic Windows credential, or None. Uses CredReadW (advapi32);
    the secret is only held in memory for the request."""
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    advapi32.CredReadW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ctypes.POINTER(ctypes.POINTER(CREDENTIALW))]
    advapi32.CredFree.argtypes = [ctypes.c_void_p]
    pc = ctypes.POINTER(CREDENTIALW)()
    if not advapi32.CredReadW(target, 1, 0, ctypes.byref(pc)):  # CRED_TYPE_GENERIC
        return None
    try:
        c = pc.contents
        # cmdkey stores the secret as UTF-16; CredFree wipes Windows' copy right after.
        blob = bytes(c.CredentialBlob[:c.CredentialBlobSize])
        return c.UserName or "", blob.decode("utf-16-le", "ignore")
    finally:
        advapi32.CredFree(pc)


def prusalink_get(path, timeout=5):
    """GET http://<host><path>; returns parsed JSON (or {} for 204)."""
    body, _ = prusalink_request("GET", path, timeout=timeout)
    return json.loads(body) if body else {}


def prusalink_request(method, path, data=None, headers=None, timeout=5):
    """HTTP request to PrusaLink with digest auth (Credential Manager) or API key.
    Returns (body bytes, status). Raises urllib errors (HTTPError carries the status)."""
    # Standard library only (urllib): no extra dependency for the printer features.
    import urllib.request
    if not PRUSALINK_FILE.exists():
        raise FileNotFoundError(f"PrusaLink is not configured: create {PRUSALINK_FILE} with "
                                '{"host": "<printer IP>"} and store the password with '
                                "'cmdkey /generic:PrusaLink /user:maker /pass' (hidden prompt)")
    cfg = json.loads(PRUSALINK_FILE.read_text(encoding="utf-8"))
    # PrusaLink serves plain HTTP on the local network.
    url = "http://" + cfg["host"].replace("http://", "").rstrip("/") + path
    handlers = []
    headers = {"Accept": "application/json", **(headers or {})}
    # Credential order: clear text in the file (legacy, warned about), else the Credential Manager.
    user, secret = cfg.get("user", "maker"), cfg.get("password")
    api_key = cfg.get("api_key")
    if not (secret or api_key):
        name = cfg.get("credential", CRED_NAME)
        cred = read_credential(name)
        if cred is None:
            raise FileNotFoundError(f"No password found: store it once in the Windows Credential Manager "
                                    f"with 'cmdkey /generic:{name} /user:maker /pass' (hidden prompt)")
        user, secret = cred
        # User name 'apikey' marks the stored secret as an API key instead of a password.
        if user.lower() == "apikey":
            api_key, secret = secret, None
    if api_key:
        headers["X-Api-Key"] = api_key
    else:
        # PrusaLink uses HTTP digest auth: the password itself never goes over the network.
        pm = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        pm.add_password(None, url, user or "maker", secret or "")
        handlers.append(urllib.request.HTTPDigestAuthHandler(pm))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with opener.open(req, timeout=timeout) as resp:
        return resp.read(), resp.status


# =============================================================================================
# G-code post-processing (offline, files only; never changes the original file)
# =============================================================================================
# PrusaSlicer marks every layer with ";LAYER_CHANGE" / ";Z:<top of layer>" / ";HEIGHT:<h>".
# An action for layer N (1-based) or height z is inserted right after the marker lines of that
# layer, i.e. BEFORE the layer is printed: everything up to the previous layer is finished.
# For z the target layer is the first one whose top Z is above z (the part is complete up to z,
# e.g. the top of a magnet pocket). Prusa firmware: M601 = pause, M600 = filament change.


def gcode_layers(lines):
    """[(layer_no, z, insert_index)] from PrusaSlicer layer markers."""
    out, n = [], 0
    for i, ln in enumerate(lines):
        if ln.startswith(";LAYER_CHANGE"):
            n += 1
            z, j = None, i + 1
            # The marker comments directly follow ;LAYER_CHANGE: stop at the first command or after 6 lines.
            while j < len(lines) and lines[j].startswith(";") and j < i + 6:
                if lines[j].startswith(";Z:"):
                    z = float(lines[j][3:].strip())
                j += 1
            out.append((n, z, j))
    return out


def ascii_gcode(path):
    """Path of an existing ASCII G-code file; raises FileNotFoundError, or ValueError for binary
    G-code (.bgcode) with the ways out. Shared by post-processing and the risk report."""
    src = Path(path)
    if not src.exists():
        raise FileNotFoundError(f"file not found: {src}")
    # Binary G-code consists of compressed blocks ('GCDE' magic), text tools cannot read or edit it.
    # Only 4 bytes are read: exports can be several hundred MB.
    with open(src, "rb") as fh:
        magic = fh.read(4)
    if src.suffix.lower() == ".bgcode" or magic == b"GCDE":
        raise ValueError("binary G-code (.bgcode) cannot be read as text. Options: (1) export as ASCII "
                         ".gcode (Preferences > Other > 'Use binary G-code when the printer supports it' = off, "
                         "or Printer Settings > General > Supports binary G-code = off), or (2) install "
                         "a bgcode converter library (needs the user's approval).")
    return src


def gcode_postprocess(path, actions, output=None, pause_gcode=None, color_change_gcode=None):
    """Insert actions into an ASCII G-code file and write <name>_pp.gcode (or output).
    actions: [{"type": "pause" | "color_change" | "temperature", "layer": n | "z": mm,
               "temp": deg (temperature), "bed": true (bed instead of nozzle), "message": text}]"""
    src = ascii_gcode(path)
    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    layers = gcode_layers(lines)
    if not layers:
        raise ValueError("no ';LAYER_CHANGE' markers found: not a PrusaSlicer G-code?")
    # The printer profile's own pause / colour change G-code wins over the Prusa defaults.
    cmds = {"pause": pause_gcode or PP_DEFAULTS["pause"], "color_change": color_change_gcode or PP_DEFAULTS["color_change"]}
    # Resolve every action to a layer first (all errors before any change), then insert.
    plan = []
    for a in actions:
        kind = a.get("type")
        if kind not in ("pause", "color_change", "temperature"):
            raise ValueError(f"unknown action type '{kind}' (pause, color_change, temperature)")
        if "layer" in a:
            hit = next((L for L in layers if L[0] == int(a["layer"])), None)
        elif "z" in a:
            hit = next((L for L in layers if L[1] is not None and L[1] > float(a["z"]) + 1e-6), None)
        else:
            raise ValueError("each action needs 'layer' or 'z'")
        if hit is None:
            raise ValueError(f"layer / height not in the file: {a} (layers 1-{layers[-1][0]}, top Z {layers[-1][1]})")
        msg = a.get("message") or {"pause": "Paused by MCP", "color_change": "Filament change",
                                   "temperature": "Temperature change"}[kind]
        if kind == "temperature":
            if "temp" not in a:
                raise ValueError("temperature action needs 'temp'")
            code = [f"M140 S{int(a['temp'])}" if a.get("bed") else f"M104 S{int(a['temp'])}"]
        else:
            code = [f"M117 {msg}", cmds[kind]]
        # Marked block, so the inserted lines are easy to find in the file.
        block = [f"; ---- MCP post-processing: {kind} before layer {hit[0]} (Z {hit[1]}) ----"] + code + ["; ----"]
        plan.append({"type": kind, "layer": hit[0], "z": hit[1], "insert_at_line": hit[2] + 1, "gcode": code,
                     "_idx": hit[2], "_block": block})
    for p in sorted(plan, key=lambda p: -p["_idx"]):  # insert bottom-up so indices stay valid
        lines[p["_idx"]:p["_idx"]] = p["_block"]
    dst = Path(output) if output else src.with_name(src.stem + "_pp" + src.suffix)
    if dst.resolve() == src.resolve():
        raise ValueError("output must not overwrite the original file")
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"ok": True, "input": str(src), "output": str(dst), "layers": layers[-1][0], "top_z": layers[-1][1],
            "inserted": [{k: v for k, v in p.items() if not k.startswith("_")} for p in sorted(plan, key=lambda p: p["_idx"])]}


# =============================================================================================
# G-code risk analysis (offline, ASCII .gcode only; streaming, read only)
# =============================================================================================
# gcode_moves() walks the file line by line and yields one Move per G0/G1/G2/G3 or pure E move,
# tagged with layer, Z and feature (PrusaSlicer comments ;LAYER_CHANGE / ;Z: / ;HEIGHT: /
# ;TYPE: / ;WIDTH:). Large exports (hundreds of MB) are never held in memory. The settings come
# from the '; prusaslicer_config = begin ... end' block that PrusaSlicer appends to every export.
# Each risk rule is a small class with feed(move) and result(); #29 (toolpath metrics) can reuse
# gcode_moves() the same way.
Move = collections.namedtuple("Move", "line layer z feature kind x y dx dy dz de f length width height arc",
                              defaults=(None,))
# line = 1-based line number; kind = "move", or "M204 P.. T.." for an acceleration command (no
# motion, see AccelRule); x / y = end position; dx/dy/dz/de = deltas (de relative, also in M82 mode); f = mm/min;
# length = 3D path length in mm (arcs included); width / height = last ;WIDTH: / ;HEIGHT: values;
# arc = (i, j, clockwise) for G2 / G3 (centre offsets, for drawing the curve), else None.


def gcode_config(path, tail_bytes=1 << 20):
    """{key: value} of the '; prusaslicer_config' block at the end of a PrusaSlicer export
    (read from the last tail_bytes only). Empty dict if the block is missing."""
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        fh.seek(max(0, size - tail_bytes))
        tail = fh.read().decode("utf-8", "replace")
    i = tail.find("; prusaslicer_config = begin")
    if i < 0:
        return {}
    cfg = {}
    for ln in tail[i:].splitlines()[1:]:
        if ln.startswith("; prusaslicer_config = end"):
            break
        k, sep, v = ln[2:].partition(" = ")
        if sep:
            cfg[k.strip()] = v.strip()
    return cfg


def cfg_num(cfg, key, default=None):
    """First number of a config value ('1.75,1.75' -> 1.75, '45%' -> 45.0), else default."""
    m = re.match(r"\s*(-?[\d.]+)", str(cfg.get(key, "")))
    # Per-extruder settings are comma lists; the risk rules look at extruder 1.
    return float(m.group(1)) if m else default


def _arc_len(x0, y0, x1, y1, i, j, cw):
    """Length of a G2 (cw) / G3 arc from (x0, y0) to (x1, y1) around (x0 + i, y0 + j)."""
    cx, cy = x0 + i, y0 + j
    r = math.hypot(i, j)
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    # Sweep in the arc's direction, in (0, 2 pi]; equal start and end means a full circle.
    sweep = (a0 - a1) if cw else (a1 - a0)
    sweep %= 2 * math.pi
    if sweep < 1e-9:
        sweep = 2 * math.pi
    return r * sweep


def gcode_moves(lines, stats=None):
    """Generator of Move tuples from an iterable of G-code lines (see Move). Handles G90/G91,
    M82/M83, G92, G28, arcs (I/J) and PrusaSlicer's layer and feature comments. stats (dict)
    receives the number of lines read ("lines") when the generator is exhausted."""
    # Hot loop (tens of millions of lines for big exports): locals instead of globals / attributes.
    letter, hypot, sqrt = _LETTER, math.hypot, math.sqrt
    n = 0
    x = y = z = e = 0.0
    f = 0.0
    abs_xyz, abs_e = True, False      # Prusa defaults: G90 + M83 (relative E)
    layer, lz, feature, width, height = 0, 0.0, "Custom", 0.0, 0.0
    for n, raw in enumerate(lines, 1):
        if raw[:1] == ";":
            # Markers drive layer / feature; all other comments are skipped quickly.
            if raw.startswith(";LAYER_CHANGE"):
                layer += 1
            elif raw.startswith(";Z:"):
                lz = float(raw[3:])
            elif raw.startswith(";TYPE:"):
                feature = raw[6:].strip()
            elif raw.startswith(";WIDTH:"):
                width = float(raw[7:])
            elif raw.startswith(";HEIGHT:"):
                height = float(raw[8:])
            continue
        c = raw.find(";")
        code = (raw[:c] if c >= 0 else raw).split()
        if not code:
            continue
        cmd = code[0].upper()
        if cmd in ("G0", "G1", "G2", "G3"):
            p = {}
            for t in code[1:]:
                k = letter.get(t[0])
                if k:
                    try:
                        p[k] = float(t[1:])
                    except ValueError:
                        pass
            if "F" in p:
                f = p["F"]
            nx = (p["X"] if abs_xyz else x + p["X"]) if "X" in p else x
            ny = (p["Y"] if abs_xyz else y + p["Y"]) if "Y" in p else y
            nz = (p["Z"] if abs_xyz else z + p["Z"]) if "Z" in p else z
            de = 0.0
            if "E" in p:
                # M82 (absolute E): the delta to the previous E is what is extruded.
                de = (p["E"] - e) if abs_e else p["E"]
                e = p["E"] if abs_e else e + p["E"]
            dx, dy, dz = nx - x, ny - y, nz - z
            arc = None
            if cmd in ("G2", "G3") and ("I" in p or "J" in p):
                arc = (p.get("I", 0.0), p.get("J", 0.0), cmd == "G2")
                xy = _arc_len(x, y, nx, ny, arc[0], arc[1], arc[2])
                length = hypot(xy, dz)
            else:
                length = sqrt(dx * dx + dy * dy + dz * dz)
            x, y, z = nx, ny, nz
            if length > 0 or de != 0:
                yield Move(n, layer, lz, feature, "move", x, y, dx, dy, dz, de, f, length, width, height, arc)
        elif cmd == "G90":
            abs_xyz = True
        elif cmd == "G91":
            abs_xyz = False
        elif cmd == "M82":
            abs_e = True
        elif cmd == "M83":
            abs_e = False
        elif cmd == "G92":
            for t in code[1:]:
                k, v = t[0].upper(), t[1:]
                if k == "E":
                    e = float(v or 0)
                elif k == "X":
                    x = float(v or 0)
                elif k == "Y":
                    y = float(v or 0)
                elif k == "Z":
                    z = float(v or 0)
        elif cmd == "G28":
            # After homing the real position is the machine's home; the next move is not a path.
            x = y = z = 0.0
        elif cmd == "M204":
            # Acceleration commands are passed on as a pseudo move with length 0 (see AccelRule).
            yield Move(n, layer, lz, feature, "M204 " + " ".join(code[1:]), x, y, 0, 0, 0, 0, f, 0.0, width, height)
    if stats is not None:
        stats["lines"] = n


def _printing(m):
    """True for an extruding move of the print itself (not start / end G-code, not a wipe)."""
    return m.de > 0 and m.length > 0 and m.layer > 0 and m.feature != "Custom"


def _where(m, **extra):
    """Location of a finding: layer, Z, line, feature (+ extra values)."""
    return {"layer": m.layer, "z": m.z, "line": m.line, "feature": m.feature, **extra}


class FlowRule:
    """Volumetric flow (mm3/s) above the filament limit, per feature."""
    name = "volumetric_flow"

    def __init__(self, limit, source, fil_area):
        """limit in mm3/s, source = where the limit comes from, fil_area = filament cross-section mm2."""
        self.limit, self.source, self.area = limit, source, fil_area
        self.hits, self.worst, self.by_feature, self.peak = 0, None, collections.Counter(), 0.0

    def feed(self, m):
        """Check one move: flow = extruded filament volume / move time (nominal, no acceleration)."""
        if not _printing(m) or m.f <= 0 or math.hypot(m.dx, m.dy) < MIN_FLOW_LEN:
            return
        flow = m.de * self.area * (m.f / 60.0) / m.length
        self.peak = max(self.peak, flow)
        if flow > self.limit * TOLERANCE:
            self.hits += 1
            self.by_feature[m.feature] += 1
            if self.worst is None or flow > self.worst["flow_mm3_s"]:
                self.worst = _where(m, flow_mm3_s=round(flow, 1), speed_mm_s=round(m.f / 60.0, 1))

    def result(self):
        """Finding dict or None."""
        if not self.hits:
            return None
        sev = "high" if self.worst["flow_mm3_s"] > self.limit * 1.25 else "medium"
        return {"rule": self.name, "severity": sev, "count": self.hits,
                "title": f"Volumetric flow above {self.limit:g} mm3/s ({self.source})",
                "worst": self.worst, "by_feature": dict(self.by_feature.most_common()),
                "evidence": f"{self.hits} moves, peak {self.worst['flow_mm3_s']} mm3/s at layer "
                            f"{self.worst['layer']} (Z {self.worst['z']}, line {self.worst['line']})",
                "advice": "Lower the speed of the listed features, or set Filament > Advanced > Max volumetric "
                          "speed so PrusaSlicer caps it; under-extrusion and weak layers are the risk."}


class SpeedRule:
    """Axis feedrates above the machine limits (machine_max_feedrate_x / y / z / e)."""
    name = "machine_feedrate"

    def __init__(self, limits):
        """limits = {"x": mm/s, "y": ..., "z": ..., "e": ...}; axes without a limit are skipped."""
        self.limits = {k: v for k, v in limits.items() if v}
        self.hits, self.worst, self.by_axis = 0, None, collections.Counter()

    def feed(self, m):
        """Compare each axis component of the move's speed with its limit."""
        # Start / end G-code is not rated (Prusa's own moves there rely on firmware clamping).
        if m.kind != "move" or m.f <= 0 or m.layer == 0 or m.feature == "Custom":
            return
        v = m.f / 60.0
        # Speed per mm of path; a pure retract / unretract (length 0) moves E at F itself.
        k = v / m.length if m.length > 0 else None
        for ax, lim in self.limits.items():
            # Checked first against the cheap bound v (no axis is faster than the move itself).
            if v <= lim * TOLERANCE:
                continue
            if k is None:
                sp = v if ax == "e" else 0.0
            else:
                sp = k * abs({"x": m.dx, "y": m.dy, "z": m.dz, "e": m.de}[ax])
            if sp > lim * TOLERANCE:
                self.hits += 1
                self.by_axis[ax] += 1
                ratio = sp / lim
                if self.worst is None or ratio > self.worst["_ratio"]:
                    self.worst = _where(m, axis=ax, speed_mm_s=round(sp, 1), limit_mm_s=lim, _ratio=ratio)

    def result(self):
        """Finding dict or None."""
        if not self.hits:
            return None
        w = {k: v for k, v in self.worst.items() if k != "_ratio"}
        return {"rule": self.name, "severity": "low", "count": self.hits,
                "title": "Feedrate above the machine limits", "worst": w, "by_axis": dict(self.by_axis),
                "evidence": f"{self.hits} moves, worst {w['axis'].upper()} {w['speed_mm_s']} mm/s vs limit "
                            f"{w['limit_mm_s']} mm/s at layer {w['layer']} (line {w['line']})",
                "advice": ("The firmware clamps these moves, so the print is slower than estimated. "
                           + ("For Z: Print Settings > Speed > Travel > Z travel speed (travel_speed_z); at 0 "
                              "PrusaSlicer lifts Z at the XY travel speed." if "z" in self.by_axis else
                              "Lower the speeds or check Printer Settings > Machine limits."))}


class AccelRule:
    """M204 accelerations above machine_max_acceleration_extruding / _travel / _retracting."""
    name = "machine_acceleration"

    def __init__(self, limits):
        """limits = {"P": extruding, "S": extruding, "T": travel, "R": retracting} in mm/s2."""
        self.limits = {k: v for k, v in limits.items() if v}
        self.hits, self.worst = 0, None

    def feed(self, m):
        """Only the M204 pseudo moves from gcode_moves() are looked at."""
        if not m.kind.startswith("M204") or m.layer == 0 or m.feature == "Custom":
            return
        for t in m.kind.split()[1:]:
            k = t[:1].upper()
            try:
                val = float(t[1:])
            except ValueError:
                continue
            lim = self.limits.get(k)
            if lim and val > lim * TOLERANCE:
                self.hits += 1
                if self.worst is None or val / lim > self.worst["_ratio"]:
                    self.worst = {"layer": m.layer, "z": m.z, "line": m.line, "param": k,
                                  "accel_mm_s2": val, "limit_mm_s2": lim, "_ratio": val / lim}

    def result(self):
        """Finding dict or None."""
        if not self.hits:
            return None
        w = {k: v for k, v in self.worst.items() if k != "_ratio"}
        return {"rule": self.name, "severity": "low", "count": self.hits,
                "title": "Acceleration above the machine limits", "worst": w,
                "evidence": f"M204 {w['param']}{w['accel_mm_s2']:g} vs limit {w['limit_mm_s2']:g} mm/s2 "
                            f"(layer {w['layer']}, line {w['line']})",
                "advice": "The firmware clamps it; check Print Settings > Speed > Acceleration control."}


class WarpRule:
    """Warping risk: shrinking material + large first layer + no brim (chamber as context)."""
    name = "warping"

    def __init__(self, material, brim_mm, chamber_c, printer):
        """material = filament_type, brim_mm = brim_width, chamber_c = chamber temperature, printer = model."""
        self.material, self.brim, self.chamber, self.printer = material, brim_mm, chamber_c, printer
        self.box = [math.inf, math.inf, -math.inf, -math.inf]
        self.area = 0.0
        self.first = None

    def feed(self, m):
        """Collect the first layer's object footprint (bounding box, extruded area)."""
        # Skirt / brim are left out: the footprint of the part itself decides the warping risk.
        if m.layer == 1 and _printing(m) and m.feature != "Skirt/Brim":
            b, x0, y0 = self.box, m.x - m.dx, m.y - m.dy
            b[0], b[1] = min(b[0], m.x, x0), min(b[1], m.y, y0)
            b[2], b[3] = max(b[2], m.x, x0), max(b[3], m.y, y0)
            self.area += m.length * (m.width or 0.45)
            self.first = self.first or m

    def result(self):
        """Finding dict or None (only for shrinking materials with a footprint of 50 mm and more)."""
        if not self.first or not WARP_MATERIAL.match(self.material or ""):
            return None
        span = max(self.box[2] - self.box[0], self.box[3] - self.box[1])
        if span < 50 or self.brim > 0:
            return None
        # A chamber temperature in the profile (heated / preheated enclosure) lowers the level by one.
        level = 2 if span >= 100 else 1
        level -= (self.chamber or 0) > 0
        sev = {2: "high", 1: "medium"}.get(level, "low")
        size = f"{self.box[2] - self.box[0]:.0f} x {self.box[3] - self.box[1]:.0f} mm"
        return {"rule": self.name, "severity": sev, "count": 1,
                "title": f"Warping risk: {self.material} without brim, first layer {size}",
                "worst": {"layer": 1, "z": self.first.z, "line": self.first.line,
                          "footprint_mm": size, "first_layer_area_mm2": round(self.area),
                          "chamber_temperature_c": self.chamber, "printer_model": self.printer},
                "evidence": f"filament_type {self.material}, brim_width 0, first layer footprint {size} "
                            f"(~{self.area:.0f} mm2 extruded), chamber temperature {self.chamber or 0} C",
                "advice": "Add a brim (Print Settings > Skirt and brim), keep the enclosure closed and "
                          "preheated, consider rounding sharp corners; large flat parts lift at the corners."}


class BridgeRule:
    """Long unsupported bridge spans: per layer the bridge line with the longest free span.
    PrusaSlicer writes ';TYPE:Bridge infill' both for bridges over air and for internal bridges
    over sparse infill (no own feature type in 2.9), so the line length alone gave false findings
    (2026-11-28: 118.6 mm on the reindeer export, all over 10 % grid infill). The free span is the
    longest stretch of the line with no extrusion of the layer below under it."""
    name = "bridges"
    CELL = BRIDGE_CELL  # value in the constants block at the top
    STEP = BRIDGE_STEP  # value in the constants block at the top
    PROBE = BRIDGE_PROBE  # value in the constants block at the top

    def __init__(self, warn=20.0, high=40.0):
        """warn / high = free span thresholds in mm."""
        self.warn, self.high = warn, high
        self.layers = {}          # layer -> (free_span, move) of the worst bridge line
        self.supported = set()    # layers with a long bridge line that is supported below (internal bridge)
        self.layer, self.z = 0, None
        self.cur = []             # extrusion segments (x0, y0, x1, y1) of the current layer
        self.prev = None          # segments of the layer below; None = bed (first layer of an object)
        self.grid = None          # occupancy set of self.prev, built only when a layer has a bridge

    def _new_layer(self, m):
        """Shift the current layer down. A lower Z than before = the next object of a sequential
        print starts on the bed, so there is no layer below."""
        self.prev = None if self.z is None or m.z < self.z - 1e-6 else self.cur
        self.cur, self.grid, self.layer, self.z = [], None, m.layer, m.z

    def _build_grid(self):
        """Cells (CELL mm) touched by any extrusion of the layer below. Built lazily: most layers
        have no bridge, so most layers never pay for it."""
        g, c, step, off = set(), self.CELL, self.STEP, 10000.0  # offset: int() floors positives only
        for x0, y0, x1, y1 in self.prev:
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step) + 1)
            for i in range(n + 1):
                t = i / n
                g.add((int((x0 + (x1 - x0) * t + off) / c), int((y0 + (y1 - y0) * t + off) / c)))
        return g

    def free_span(self, x0, y0, x1, y1):
        """Longest stretch (mm) of the line with no support cell under it or next to it (3 x 3
        neighbourhood: the extrusion width and the grid rounding count as support)."""
        if self.prev is None:
            return 0.0  # first layer of an object: lies on the bed
        if self.grid is None:
            self.grid = self._build_grid()
        g, c, off = self.grid, self.CELL, 10000.0
        length = math.hypot(x1 - x0, y1 - y0)
        n = max(1, math.ceil(length / self.PROBE))
        best, run_start = 0.0, None
        for i in range(n + 1):
            t = i / n
            cx, cy = int((x0 + (x1 - x0) * t + off) / c), int((y0 + (y1 - y0) * t + off) / c)
            held = any((cx + a, cy + b) in g for a in (-1, 0, 1) for b in (-1, 0, 1))
            pos = t * length
            if held:
                run_start = None
            else:
                run_start = pos if run_start is None else run_start
                best = max(best, pos - run_start)
        return best

    def feed(self, m):
        """Collect the layer's extrusions; rate every bridge line by its free span."""
        if m.layer != self.layer:
            self._new_layer(m)
        if not _printing(m):
            return
        x0, y0 = m.x - m.dx, m.y - m.dy
        self.cur.append((x0, y0, m.x, m.y))
        if "bridge" in m.feature.lower() and m.length >= self.warn:
            # Short lines cannot have a long free span: only long ones are probed (cheap).
            span = self.free_span(x0, y0, m.x, m.y)
            if span < self.warn:
                self.supported.add(m.layer)
            cur = self.layers.get(m.layer)
            if span >= self.warn and (cur is None or span > cur[0]):
                self.layers[m.layer] = (span, m)

    def result(self):
        """Finding dict or None."""
        long = sorted(self.layers.values(), key=lambda sm: -sm[0])
        if not long:
            return None
        span, w = long[0]
        return {"rule": self.name, "severity": "high" if span >= self.high else "medium", "count": len(long),
                "title": f"Long unsupported bridges (free span >= {self.warn:g} mm) on {len(long)} layer(s)",
                "worst": _where(w, free_span_mm=round(span, 1), length_mm=round(w.length, 1)),
                "layers": [{"layer": mv.layer, "z": mv.z, "free_span_mm": round(sp, 1), "length_mm": round(mv.length, 1)}
                           for sp, mv in long[:10]],
                "evidence": f"bridge line {w.length:.1f} mm at layer {w.layer} (Z {w.z}, line {w.line}) has "
                            f"{span:.1f} mm without any extrusion of the layer below under it",
                "advice": "Add supports or turn the part so the span is shorter; bridge speed, flow and fan "
                          "(Filament > Cooling) decide whether long bridges sag."}


class LayerTimeRule:
    """Layers whose estimated time is below slowdown_below_layer_time (cooling)."""
    name = "layer_time"

    def __init__(self, min_s):
        """min_s = slowdown_below_layer_time of the filament (0 = rule off)."""
        self.min_s = min_s or 0
        self.t = collections.defaultdict(float)
        self.z, self.line = {}, {}

    def feed(self, m):
        """Add the move's nominal time (length / speed, pure E moves: |E| / speed) to its layer."""
        if m.layer == 0 or m.f <= 0 or m.kind != "move":
            return
        self.t[m.layer] += (m.length or abs(m.de)) / (m.f / 60.0)
        self.z.setdefault(m.layer, m.z)
        self.line.setdefault(m.layer, m.line)  # first move of the layer, to find it in the file

    def result(self):
        """Finding dict or None."""
        if self.min_s <= 0:
            return None
        short = sorted(((t, n) for n, t in self.t.items() if t < self.min_s), key=lambda x: x[0])
        if not short:
            return None
        t, n = short[0]
        return {"rule": self.name, "severity": "high" if t < self.min_s / 2 else "medium", "count": len(short),
                "title": f"{len(short)} layer(s) faster than {self.min_s:g} s",
                "worst": {"layer": n, "z": self.z[n], "line": self.line[n], "estimated_s": round(t, 1)},
                "layers": [{"layer": n2, "z": self.z[n2], "estimated_s": round(t2, 1)} for t2, n2 in short[:10]],
                "evidence": f"shortest layer {n} (Z {self.z[n]}): ~{t:.1f} s, cooling target {self.min_s:g} s "
                            "(estimate without acceleration, so the real time is somewhat longer)",
                "advice": "Small layers get too little cooling time: print several copies at once, lower "
                          "Filament > Cooling > Min print speed, or add a cooling tower."}


def _scan_gcode(src, collectors):
    """Stream the file once through gcode_moves() and every collector's feed(); returns
    (layers, top_z, lines). Raises ValueError if the file has no PrusaSlicer layer markers."""
    layers, top_z, stats = 0, 0.0, {}
    feeds = [c.feed for c in collectors]  # bound methods once, not per move
    with open(src, encoding="utf-8", errors="replace") as fh:
        for m in gcode_moves(fh, stats):
            if m.layer > layers:
                layers = m.layer
            if m.z > top_z:
                top_z = m.z
            for feed in feeds:
                feed(m)
    if layers == 0:
        raise ValueError("no ';LAYER_CHANGE' markers found: not a PrusaSlicer G-code?")
    return layers, top_z, stats.get("lines", 0)


def gcode_estimates(path, tail_bytes=1 << 20):
    """PrusaSlicer's own summary lines at the end of an export ('; estimated printing time
    (normal mode) = 1h 2m', '; filament used [g] = 12.3', ...) as {name: value}."""
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        fh.seek(max(0, size - tail_bytes))
        tail = fh.read().decode("utf-8", "replace")
    out = {}
    for m in re.finditer(r"^; ((?:total )?filament used \[\w+\]|estimated printing time \([^)]*\)|"
                         r"estimated first layer printing time \([^)]*\)) = (.+)$", tail, re.M):
        out[m.group(1)] = m.group(2).strip()
    return out


class MetricsCollector:
    """Per-feature path length, nominal time, filament and move count (toolpath metrics, #29)."""

    def __init__(self, fil_area, compensation=1.0):
        """fil_area = filament cross-section in mm2 (volume = E length x area); compensation =
        the printer's used_filament_compensation (PrusaSlicer scales its statistics by it)."""
        self.area, self.comp = fil_area, compensation
        self.rows = collections.defaultdict(lambda: {"moves": 0, "length_mm": 0.0, "time_s": 0.0, "filament_mm": 0.0})

    def feed(self, m):
        """Book the move under its feature; non-extruding moves of the print are travel / retract."""
        if m.kind != "move" or m.f <= 0:
            return
        if m.layer == 0 or m.feature == "Custom":
            name = "Start / end G-code"
        elif m.de > 0 and m.length > 0:
            name = m.feature
        elif m.length > 0:
            name = "Travel"  # includes wipes (move with negative E)
        else:
            name = "Retract / unretract"
        r = self.rows[name]
        r["moves"] += 1
        r["length_mm"] += m.length
        r["time_s"] += (m.length or abs(m.de)) / (m.f / 60.0)
        # Material = extrusion while moving. An unretract (E without motion) only refills what the
        # retract took back, so it counts as time, never as filament (else ~20 % too much).
        if m.de > 0 and m.length > 0:
            r["filament_mm"] += m.de

    def result(self, density):
        """Rows sorted by time, with %, mm3 and g (density in g/cm3). Filament = used filament as
        PrusaSlicer reports it: G-code E x used_filament_compensation; gcode_e_m = E as written."""
        total_t = sum(r["time_s"] for r in self.rows.values()) or 1
        out = []
        for name, r in sorted(self.rows.items(), key=lambda kv: -kv[1]["time_s"]):
            used = r["filament_mm"] * self.comp
            mm3 = used * self.area
            out.append({"feature": name, "moves": r["moves"], "length_m": round(r["length_mm"] / 1000, 2),
                        "time_s": round(r["time_s"]), "time_pct": round(100 * r["time_s"] / total_t, 1),
                        "gcode_e_m": round(r["filament_mm"] / 1000, 3),
                        "filament_m": round(used / 1000, 3), "filament_mm3": round(mm3),
                        "filament_g": round(mm3 * density / 1000, 2) if density else None})
        return out


def gcode_toolpath_metrics(path):
    """Time, path length and material per move type of an ASCII PrusaSlicer G-code, with
    PrusaSlicer's own estimate for comparison. Read only."""
    t0 = time.time()
    src = ascii_gcode(path)
    cfg = gcode_config(src)
    dia = cfg_num(cfg, "filament_diameter", 1.75)
    density = cfg_num(cfg, "filament_density", 0) or None
    # Printer profiles can scale the reported filament use (CORE One: 0.95, matching a firmware that
    # extrudes less than commanded); PrusaSlicer's statistics include it, the E values do not.
    comp = cfg_num(cfg, "used_filament_compensation", 1.0) or 1.0
    col = MetricsCollector(math.pi * (dia / 2) ** 2, comp)
    layers, top_z, n_lines = _scan_gcode(src, [col])
    rows = col.result(density)
    total = {"time_s": sum(r["time_s"] for r in rows), "length_m": round(sum(r["length_m"] for r in rows), 2),
             "gcode_e_m": round(sum(r["gcode_e_m"] for r in rows), 3), "used_filament_compensation": comp,
             "filament_m": round(sum(r["filament_m"] for r in rows), 3),
             "filament_g": round(sum(r["filament_g"] or 0 for r in rows), 2) if density else None}
    est = gcode_estimates(src)
    ps_time = Slicer.duration_s(est.get("estimated printing time (normal mode)", "")) if est else None
    ps_g = cfg_num(est, "filament used [g]") if est else None
    cmp = {"prusaslicer_time_s": ps_time, "prusaslicer_filament_g": ps_g}
    if ps_time:
        # Nominal time ignores acceleration, so it is shorter; the ratio shows by how much.
        cmp["time_ratio"] = round(total["time_s"] / ps_time, 2)
    if ps_g and total["filament_g"]:
        cmp["filament_ratio"] = round(total["filament_g"] / ps_g, 3)
    return {"ok": True, "file": str(src), "lines": n_lines, "layers": layers, "top_z": top_z,
            "filament_type": (cfg.get("filament_type") or "").split(";")[0] or None,
            "features": rows, "total": total, "prusaslicer": cmp, "estimates": est,
            "seconds": round(time.time() - t0, 1),
            "notes": ["time = nominal (length / feedrate, no acceleration); PrusaSlicer's estimate includes "
                      "acceleration and is the better total, the split per feature is what this adds",
                      "filament = G-code E x used_filament_compensation (printer profile; CORE One 0.95), "
                      "as in PrusaSlicer's statistics; gcode_e_m = E as written in the file",
                      "g needs filament_density in the profile"]}


def file_version(path):
    """'path|size|mtime_ns': identifies one exact version of a file (a re-export changes it)."""
    p = Path(path).resolve()
    st = p.stat()
    return f"{p}|{st.st_size}|{st.st_mtime_ns}"


def risk_check_of(path):
    """Short result of the risk report for exactly this file version, or a note that none ran."""
    r = RISK_SEEN.get(file_version(path))
    return r or {"checked": None, "note": "no risk report for this file version yet (gcode_risk_report)"}


def gcode_risk_report(path, max_flow=None, bridge_warn=20.0, bridge_high=40.0):
    """Risk findings for an ASCII PrusaSlicer G-code: volumetric flow, machine feedrate and
    acceleration limits, warping, long bridges, short layer times. Read only."""
    t0 = time.time()
    src = ascii_gcode(path)
    cfg = gcode_config(src)
    material = (cfg.get("filament_type") or "").split(";")[0].split(",")[0].strip()
    dia = cfg_num(cfg, "filament_diameter", 1.75)
    # Flow limit priority: explicit argument, filament profile, print profile, MCP fallback table.
    if max_flow:
        limit, source = to_float(max_flow, "max_flow"), "given"
    elif cfg_num(cfg, "filament_max_volumetric_speed", 0) > 0:
        limit, source = cfg_num(cfg, "filament_max_volumetric_speed"), "filament_max_volumetric_speed"
    elif cfg_num(cfg, "max_volumetric_speed", 0) > 0:
        limit, source = cfg_num(cfg, "max_volumetric_speed"), "max_volumetric_speed"
    else:
        key = next((k for k in FLOW_FALLBACK if material.upper().startswith(k)), None)
        limit = FLOW_FALLBACK.get(key, FLOW_FALLBACK_OTHER)
        source = f"MCP fallback for {material or 'unknown material'} (profile sets none)"
    rules = [FlowRule(limit, source, math.pi * (dia / 2) ** 2),
             SpeedRule({a: cfg_num(cfg, f"machine_max_feedrate_{a}") for a in "xyze"}),
             AccelRule({"P": cfg_num(cfg, "machine_max_acceleration_extruding"),
                        "S": cfg_num(cfg, "machine_max_acceleration_extruding"),
                        "T": cfg_num(cfg, "machine_max_acceleration_travel"),
                        "R": cfg_num(cfg, "machine_max_acceleration_retracting")}),
             WarpRule(material, cfg_num(cfg, "brim_width", 0),
                      cfg_num(cfg, "chamber_temperature", 0) or cfg_num(cfg, "chamber_minimal_temperature", 0),
                      cfg.get("printer_model")),
             BridgeRule(bridge_warn, bridge_high),
             LayerTimeRule(cfg_num(cfg, "slowdown_below_layer_time", 0))]
    layers, top_z, n_lines = _scan_gcode(src, rules)
    findings = [f for f in (r.result() for r in rules) if f]
    findings.sort(key=lambda f: SEVERITY_ORDER[f["severity"]])
    flow_rule = rules[0]
    # Remember the outcome for exactly this file version (T1 idea: the upload and the file
    # inspection show whether the risk check ran on what is about to be printed).
    RISK_SEEN[file_version(src)] = {
        "checked": time.strftime("%Y-%m-%d %H:%M:%S"),
        "summary": {sv: sum(1 for f in findings if f["severity"] == sv) for sv in ("high", "medium", "low")},
        "findings": [f"{f['severity']}: {f['title']}" for f in findings]}
    return {"ok": True, "file": str(src), "size_mb": round(src.stat().st_size / 1e6, 1), "lines": n_lines,
            "layers": layers, "top_z": top_z, "filament_type": material or None,
            "limits": {"max_flow_mm3_s": limit, "max_flow_source": source,
                       "peak_flow_mm3_s": round(flow_rule.peak, 1),
                       "machine_max_feedrate_mm_s": rules[1].limits, "cooling_min_layer_s": rules[5].min_s},
            "config_found": bool(cfg),
            "summary": {s: sum(1 for f in findings if f["severity"] == s) for s in ("high", "medium", "low")},
            "findings": findings, "seconds": round(time.time() - t0, 1),
            # Layers whose long bridge lines rest on the layer below (internal bridges): not rated.
            "bridges_supported_layers": len(rules[4].supported - set(rules[4].layers)),
            "notes": ["Speeds and times are nominal (no acceleration), as in PrusaSlicer's cooling logic.",
                      "Start / end G-code (;TYPE:Custom) and wipes are not rated.",
                      "Bridges are rated by their free span over the layer below, not by the line length "
                      "(internal bridges over sparse infill are supported)."]}


# =============================================================================================
# Layer picture from the G-code (#38): one layer drawn top-down, coloured by feature, no GUI
# =============================================================================================
# Why from the G-code and not the GUI preview (decided 2026-11-29): the preview's layer slider
# would need keys while PrusaSlicer has no focus (unreliable) or a click (not allowed); the
# G-code holds every extrusion path anyway, works with headless slices and with PrusaSlicer
# closed. Colours follow PrusaSlicer's preview legend (approximate RGB values).


def count_layers(path):
    """Number of ';LAYER_CHANGE' markers of an ASCII G-code (byte scan in 8 MB blocks)."""
    n, tail = 0, b""
    with open(path, "rb") as fh:
        while True:
            blk = fh.read(8 << 20)
            if not blk:
                break
            buf = tail + blk
            n += buf.count(b";LAYER_CHANGE")
            # The last 12 bytes (one less than the marker) start the next block: a marker split at the
            # block border is counted there, and a whole marker can never be counted twice.
            tail = buf[-12:]
    return n


def arc_points(x0, y0, x1, y1, i, j, cw, step_deg=8.0):
    """Points of a G2 (cw) / G3 arc from (x0, y0) to (x1, y1) around (x0 + i, y0 + j), end included."""
    cx, cy = x0 + i, y0 + j
    r = math.hypot(i, j)
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    sweep = (a0 - a1) if cw else (a1 - a0)
    sweep %= 2 * math.pi
    if sweep < 1e-9:
        sweep = 2 * math.pi
    n = max(2, int(math.degrees(sweep) / step_deg) + 1)
    sign = -1 if cw else 1
    return [(cx + r * math.cos(a0 + sign * sweep * k / n), cy + r * math.sin(a0 + sign * sweep * k / n))
            for k in range(1, n)] + [(x1, y1)]


def _paths(moves):
    """[(feature, width, [(x, y), ...])] polylines of extruding moves (arcs as short segments)."""
    out = []
    for m in moves:
        x0, y0 = m.x - m.dx, m.y - m.dy
        pts = [(x0, y0)] + (arc_points(x0, y0, m.x, m.y, *m.arc) if m.arc else [(m.x, m.y)])
        out.append((m.feature, m.width or 0.45, pts))
    return out


def render_layer(cur, below=(), width_px=1000, margin_mm=3.0):
    """BGRA picture of one layer: moves of the layer (cur) in feature colours over the layer below
    (grey, thinner). Fitted to the bounding box of both plus a margin, Y up as seen from above.
    Returns (w, h, bgra, info) with info = scale (px per mm) and the box in mm."""
    # 1. Turn moves into polylines (arcs become short segments), 2. fit the picture to the layer
    # and the one below, 3. draw the layer below first (grey, thin) so the current layer covers it.
    pc, pb = _paths(cur), _paths(below)
    pts = [p for _, _, ps in pc + pb for p in ps]
    if not pts:
        raise ValueError("no extrusion on this layer")
    x0, x1 = min(p[0] for p in pts) - margin_mm, max(p[0] for p in pts) + margin_mm
    y0, y1 = min(p[1] for p in pts) - margin_mm, max(p[1] for p in pts) + margin_mm
    # Scale = pixels per mm from the width; very tall parts are capped at 3 x the width (and the
    # scale shrinks to fit), so a tall thin object does not produce a huge image.
    sc = (width_px - 1) / max(1e-6, x1 - x0)
    h = max(1, min(int((y1 - y0) * sc) + 1, 3 * width_px))
    sc = min(sc, (h - 1) / max(1e-6, y1 - y0)) if h == 3 * width_px else sc
    w = width_px
    # The picture is a flat BGRA byte array (the format png_bytes expects); rows[] caches one
    # pre-coloured pixel row per (colour, thickness) so stamping is a single slice assignment.
    buf = bytearray(bytes((LAYER_BG[2], LAYER_BG[1], LAYER_BG[0], 255)) * (w * h))
    rows = {}

    def stamp(px, py, t, col):
        """Square of t x t pixels centred on (px, py), clipped; one slice per pixel row."""
        key = (col, t)
        if key not in rows:
            rows[key] = bytes((col[2], col[1], col[0], 255)) * t
        xa = int(px - t / 2 + 0.5)
        xb = min(w, xa + t)
        xa = max(0, xa)
        if xa >= xb:
            return
        seg = rows[key][: (xb - xa) * 4]
        ya = int(py - t / 2 + 0.5)
        for yy in range(max(0, ya), min(h, ya + t)):
            o = (yy * w + xa) * 4
            buf[o:o + len(seg)] = seg

    def draw(paths, colour_of, thin):
        """Thick polylines by stamping squares every 0.7 px along each segment."""
        for feat, wd, ps in paths:
            t = max(1, int(round(wd * sc / (2 if thin else 1))))
            col = colour_of(feat)
            for (ax, ay), (bx, by) in zip(ps, ps[1:]):
                ax, ay, bx, by = (ax - x0) * sc, (y1 - ay) * sc, (bx - x0) * sc, (y1 - by) * sc
                n = max(1, int(math.hypot(bx - ax, by - ay) / 0.7))
                for k in range(n + 1):
                    stamp(ax + (bx - ax) * k / n, ay + (by - ay) * k / n, t, col)
    draw(pb, lambda f: LAYER_BELOW, True)
    draw(pc, lambda f: LAYER_COLORS.get(f, LAYER_OTHER), False)
    return w, h, bytes(buf), {"px_per_mm": round(sc, 2), "box_mm": [round(v, 1) for v in (x0, y0, x1, y1)]}


def layer_moves(path, layer=None, z=None):
    """(layer number, z, moves of that layer, moves of the layer below, total layers): extruding
    moves of the print only (no start / end G-code). layer = 1-based as in PrusaSlicer's slider;
    z = the first layer at or above that height; neither = the middle layer. Stops reading after
    the layer (low layers of a big file are quick)."""
    # Counting ';LAYER_CHANGE' first is a fast byte scan; it gives the range check and the default
    # (middle) layer without parsing the whole file.
    total = count_layers(path)
    if total == 0:
        raise ValueError("no ';LAYER_CHANGE' markers: not a PrusaSlicer G-code (or binary)")
    if layer is None and z is None:
        layer = max(1, total // 2)
    if layer is not None and not 1 <= int(layer) <= total:
        raise ValueError(f"layer must be 1-{total}")
    target, lz = (int(layer) if layer is not None else None), None
    zf = to_float(z, "z") if z is not None else None
    cur, prev, cur_layer, prev_layer = [], [], None, None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for m in gcode_moves(fh):
            if not _printing(m):
                continue
            if target is None and m.z >= zf - 1e-6:
                target = m.layer
            if target is not None and m.layer > target:
                break
            # Keep only two layers in memory: the current one and the one before it.
            if m.layer != cur_layer:
                prev, prev_layer, cur, cur_layer = cur, cur_layer, [], m.layer
            cur.append(m)
            lz = m.z
    if target is None or cur_layer != target:
        raise ValueError(f"no printed layer at or above z = {z} mm" if layer is None else
                         f"layer {target} has no extrusion")
    return target, lz, cur, (prev if prev_layer == target - 1 else []), total


def layer_image(file=None, layer=None, z=None, width=1000, below=True):
    """PNG of one layer of an ASCII G-code (newest export by default), seen from above, coloured
    by feature as in PrusaSlicer's preview, the layer below in grey (below=True). Also returns
    extruded length (mm) per feature on that layer. Saved as previews/<file>_L<layer>.png. Read only, no GUI."""
    src = ascii_gcode(file or latest_gcode())
    t0 = time.time()
    n, lz, cur, prev, total = layer_moves(src, layer, z)
    w, h, bgra, info = render_layer(cur, prev if below else (), max(300, min(int(width), 2400)))
    png = png_bytes(w, h, bgra)
    LAYER_DIR.mkdir(exist_ok=True)
    out = LAYER_DIR / f"{_safe_name(src.stem)[:80]}_L{n}.png"
    out.write_bytes(png)
    feats = collections.Counter()
    for m in cur:
        feats[m.feature] += m.length
    tot = sum(feats.values()) or 1
    legend = {f: {"length_mm": round(v, 1), "share_pct": round(100 * v / tot, 1),
                  "colour_rgb": LAYER_COLORS.get(f, LAYER_OTHER)} for f, v in feats.most_common()}
    return png, {"ok": True, "file": str(src), "layer": n, "layers": total, "z": lz,
                 "layer_height": cur[0].height if cur else None, "features": legend, "image": str(out),
                 "size_px": [w, h], **info, "below": "layer below in grey" if below and prev else None,
                 "seconds": round(time.time() - t0, 1)}


# =============================================================================================
# Mesh analysis + orientation suggestion (offline, from the SAVED project .3mf; pure Python)
# =============================================================================================
# 3MF = zip; 3D/3dmodel.model holds <object><mesh><vertices>/<triangles>, objects may reference
# others via <components>. <build><item transform="m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32">
# places them (x' = x*m00 + y*m10 + z*m20 + m30, ...). Metadata/Slic3r_PE_model.config tells which
# triangle ranges are modifiers / blockers / enforcers: only ModelPart volumes are geometry.
def _mat(t):
    """3MF transform string (12 numbers, 4x3 row-major) -> list; identity if missing."""
    v = [float(x) for x in t.split()] if t else [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]
    return v


def _apply(m, p):
    """Apply a 3MF 4x3 transform to point p (x' = x*m00 + y*m10 + z*m20 + m30, ...)."""
    x, y, z = p
    return (x * m[0] + y * m[3] + z * m[6] + m[9], x * m[1] + y * m[4] + z * m[7] + m[10],
            x * m[2] + y * m[5] + z * m[8] + m[11])


def _mul(a, b):
    """Transform a then b (both 3MF 4x3 matrices)."""
    # Rotation part: 3x3 product; translation part: a's offset transformed by b.
    r = []
    for i in range(3):
        for j in range(3):
            r.append(sum(a[i * 3 + k] * b[k * 3 + j] for k in range(3)))
    t = _apply(b, (a[9], a[10], a[11]))
    return r + list(t)


def read_3mf(path):
    """[{name, triangles: [(p1, p2, p3)] in world mm, parts, skipped_volumes}] per build item."""
    import zipfile
    import xml.etree.ElementTree as ET
    z = zipfile.ZipFile(path)
    # 3MF core namespace: every element name in the model XML carries it.
    ns = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
    roots = {}

    def model(name):
        """Parse a model XML part of the 3MF once and cache it."""
        if name not in roots:
            roots[name] = ET.fromstring(z.read(name.lstrip("/")))
        return roots[name]
    main = "3D/3dmodel.model"
    # volume types per object (PrusaSlicer): {object id: [(first, last, type)]}
    vols = {}
    try:
        cfg = ET.fromstring(z.read("Metadata/Slic3r_PE_model.config"))
        for o in cfg.iter("object"):
            lst = []
            for v in o.iter("volume"):
                typ = next((m.get("value") for m in v.iter("metadata") if m.get("key") == "volume_type"), "ModelPart")
                lst.append((int(v.get("firstid")), int(v.get("lastid")), typ))
            vols[o.get("id")] = lst
    except KeyError:
        pass
    objects = {}

    def obj_tris(fname, oid, m):
        """World-space triangles of object oid (own mesh + components), skipping modifier volumes."""
        root = model(fname)
        o = next(o for o in root.iter(ns + "object") if o.get("id") == oid)
        name = o.get("name") or oid
        mesh = o.find(ns + "mesh")
        tris, skipped = [], 0
        if mesh is not None:
            # Vertices transformed to world coordinates once; triangles then refer to them by index.
            vs = [(float(v.get("x")), float(v.get("y")), float(v.get("z"))) for v in mesh.iter(ns + "vertex")]
            vs = [_apply(m, p) for p in vs]
            ranges = vols.get(oid) if fname == main else None
            for i, t in enumerate(mesh.iter(ns + "triangle")):
                if ranges:
                    typ = next((r[2] for r in ranges if r[0] <= i <= r[1]), "ModelPart")
                    if typ != "ModelPart":
                        skipped += 1
                        continue
                tris.append((vs[int(t.get("v1"))], vs[int(t.get("v2"))], vs[int(t.get("v3"))]))
        # Components: other objects (also in other model files) placed with their own transform.
        comps = o.find(ns + "components")
        if comps is not None:
            for c in comps.iter(ns + "component"):
                path_ = c.get("{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path") or fname
                t2, n2, s2 = obj_tris(path_.lstrip("/"), c.get("objectid"), _mul(_mat(c.get("transform")), m))
                tris += t2
                skipped += s2
        return tris, name, skipped
    out = []
    # One result per build item (= object on the plate).
    for item in model(main).iter(ns + "item"):
        tris, name, skipped = obj_tris(main, item.get("objectid"), _mat(item.get("transform")))
        out.append({"name": name, "triangles": tris, "skipped_triangles": skipped,
                    "printable": item.get("printable", "1") == "1"})
    return out


def _rot(tris, R):
    """Rotate triangles with 3x3 matrix R (rows) and drop them onto the bed (z min = 0)."""
    rt = [tuple((R[0][0] * p[0] + R[0][1] * p[1] + R[0][2] * p[2], R[1][0] * p[0] + R[1][1] * p[1] + R[1][2] * p[2],
                 R[2][0] * p[0] + R[2][1] * p[1] + R[2][2] * p[2]) for p in t) for t in tris]
    zmin = min(p[2] for t in rt for p in t)
    return [tuple((p[0], p[1], p[2] - zmin) for p in t) for t in rt]


def mesh_stats(tris, overhang_deg=45.0, bed_eps=0.05, edges=True):
    """Geometry figures of a triangle list (mm). Overhang = downward face flatter than
    overhang_deg from horizontal (PrusaSlicer's support threshold logic), not lying on the bed."""
    import math
    if not tris:
        return {"triangles": 0}
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    zmin = min(zs)
    # A downward face is an overhang if its normal is closer to straight down than cos(threshold).
    lim = math.cos(math.radians(overhang_deg))
    vol = area = bed = over = support = 0.0
    cz = 0.0
    for a, b, c in tris:
        # Normal = cross product of two edges; its length = 2 x triangle area.
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        dbl = math.sqrt(nx * nx + ny * ny + nz * nz)
        if dbl == 0:
            continue
        ar = dbl / 2
        area += ar
        # Signed volume of the tetrahedron (origin, a, b, c); summed over a closed mesh = its volume.
        v6 = (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]))
        vol += v6 / 6
        cz += v6 / 6 * (a[2] + b[2] + c[2]) / 4  # signed tetra centroid z (apex at origin)
        nzu = nz / dbl
        if nzu < -lim:  # facing down, flatter than the threshold
            zc = (a[2] + b[2] + c[2]) / 3
            # Lying on the bed: bed contact, not an overhang.
            if max(a[2], b[2], c[2]) - zmin <= bed_eps:
                bed += ar * -nzu
            else:
                over += ar
                support += ar * -nzu * (zc - zmin)  # projected area x height above the bed
    res = {"triangles": len(tris),
           "size_mm": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - zmin, 2)],
           "volume_mm3": round(abs(vol), 1), "surface_mm2": round(area, 1),
           "bed_contact_mm2": round(bed, 1), "overhang_mm2": round(over, 1),
           "overhang_share_pct": round(over / area * 100, 1) if area else 0,
           "support_volume_est_mm3": round(support, 0),
           "center_of_mass_z_mm": round(cz / vol - zmin, 2) if vol else None}
    if bed:
        # Centre-of-mass height relative to the footprint: > 1.5 = tall and narrow, easy to knock over.
        res["stability"] = round(res["center_of_mass_z_mm"] / math.sqrt(bed), 2) if res["center_of_mass_z_mm"] else None
    # Edge count per undirected edge (sorted vertex pair).
    if edges:
        cnt = {}
        # Rounded so shared vertices with tiny float differences still match.
        key = lambda p: (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        for t in tris:
            k = [key(p) for p in t]
            for i in range(3):
                e = (k[i], k[(i + 1) % 3]) if k[i] < k[(i + 1) % 3] else (k[(i + 1) % 3], k[i])
                cnt[e] = cnt.get(e, 0) + 1
        # In a closed (watertight) mesh every edge belongs to exactly two triangles.
        bad = sum(1 for v in cnt.values() if v != 2)
        res["open_or_nonmanifold_edges"] = bad
        res["watertight"] = bad == 0
    return res


def orientation_candidates(tris):
    """Rotations to try: current, 6 axis faces down, and the largest flat face down."""
    import math
    I = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    rx = lambda d: [[1, 0, 0], [0, math.cos(math.radians(d)), -math.sin(math.radians(d))],
                    [0, math.sin(math.radians(d)), math.cos(math.radians(d))]]
    ry = lambda d: [[math.cos(math.radians(d)), 0, math.sin(math.radians(d))], [0, 1, 0],
                    [-math.sin(math.radians(d)), 0, math.cos(math.radians(d))]]
    # The (x, y) degrees are what PrusaSlicer's 'Rotate (relative)' fields need to reach the candidate.
    cands = [("current", I, (0, 0)), ("upside down (X 180)", rx(180), (180, 0)), ("X +90", rx(90), (90, 0)),
             ("X -90", rx(-90), (-90, 0)), ("Y +90", ry(90), (0, 90)), ("Y -90", ry(-90), (0, -90))]
    # largest flat face: sum triangle areas per rounded normal, put that normal straight down
    acc = {}
    for a, b, c in tris:
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        L = math.sqrt(sum(x * x for x in n))
        if L == 0:
            continue
        # Normals rounded to 0.01, so all triangles of one flat face land in the same bucket.
        k = tuple(round(x / L, 2) for x in n)
        acc[k] = acc.get(k, 0) + L / 2
    if acc:
        n = max(acc, key=acc.get)
        L = math.sqrt(sum(x * x for x in n)) or 1
        nx, ny, nz = (x / L for x in n)
        # Rotation X(a) then Y(b) taking n to (0, 0, -1). X(a): z' = y sin a + z cos a, so
        # (sin a, cos a) = -(ny, nz) / |(ny, nz)| makes y' = 0, z' = -|(ny, nz)|; then Y(b) with
        # (sin b, cos b) = (nx, -z') turns (nx, 0, z') into (0, 0, -1). The former signs
        # (atan2(ny, -nz), b = -b) left a 45 deg tilted face standing on its edge (T2, 2026-11-29).
        a = math.degrees(math.atan2(-ny, -nz)) if abs(ny) > 1e-9 or nz > 0 else 0.0
        n1z = ny * math.sin(math.radians(a)) + nz * math.cos(math.radians(a))
        b = math.degrees(math.atan2(nx, -n1z))
        R = [[sum(ry(b)[i][k] * rx(a)[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        cands.append(("largest flat face down", R, (round(a, 1), round(b, 1))))
    return cands


def suggest_orientation(tris, overhang_deg=45.0):
    """Score each candidate: estimated support volume first, then height (print time), then
    bed contact (adhesion). Lower score = better."""
    rows = []
    for name, R, (ax, ay) in orientation_candidates(tris):
        st = mesh_stats(_rot(tris, R), overhang_deg, edges=False)
        rows.append({"orientation": name, "rotate_x_deg": round(ax, 1), "rotate_y_deg": round(ay, 1),
                     "height_mm": st["size_mm"][2], "overhang_mm2": st["overhang_mm2"],
                     "support_volume_est_mm3": st["support_volume_est_mm3"], "bed_contact_mm2": st["bed_contact_mm2"],
                     "stability": st.get("stability")})
    # Each criterion is normalised to 0..1 by the worst candidate, then weighted.
    sv = max(r["support_volume_est_mm3"] for r in rows) or 1
    hh = max(r["height_mm"] for r in rows) or 1
    bc = max(r["bed_contact_mm2"] for r in rows) or 1
    for r in rows:
        r["score"] = round(0.6 * r["support_volume_est_mm3"] / sv + 0.25 * r["height_mm"] / hh
                           + 0.15 * (1 - r["bed_contact_mm2"] / bc), 3)
    # same orientation found twice (e.g. largest face = an axis face): keep the first
    uniq = []
    for r in sorted(rows, key=lambda r: r["score"]):
        if not any(abs(u["height_mm"] - r["height_mm"]) < 0.05 and abs(u["overhang_mm2"] - r["overhang_mm2"]) < 1
                   and abs(u["bed_contact_mm2"] - r["bed_contact_mm2"]) < 1 for u in uniq):
            uniq.append(r)
    return uniq


def object_settings_3mf(path):
    """Per-object, per-part and per-layer-range setting overrides stored in a project .3mf,
    each with the project's global value for comparison (read only)."""
    import zipfile
    import xml.etree.ElementTree as ET
    z = zipfile.ZipFile(path)
    glob = {}
    try:
        for ln in z.read("Metadata/Slic3r_PE.config").decode("utf-8", "ignore").splitlines():
            # The project's global config is stored as '; key = value' lines.
            m = re.match(r"^; (\w+) = (.*)$", ln)
            if m:
                glob[m.group(1)] = m.group(2)
    except KeyError:
        pass

    def overrides(node, typ):
        """Setting overrides of one object / volume / range node, each with global value and label."""
        out = {}
        # Only setting metadata of the given level; internal keys (name, matrix, source_*) are skipped.
        for md in node.findall("metadata"):
            k = md.get("key")
            if md.get("type") == typ and k not in INTERNAL_OBJECT_KEYS and not k.startswith("source_"):
                e = manual_entry(k)[1] or {}
                out[k] = {"value": md.get("value"), "global": glob.get(k), "label": e.get("label")}
        return out
    objs = []
    try:
        cfg = ET.fromstring(z.read("Metadata/Slic3r_PE_model.config"))
    except KeyError:
        return {"ok": True, "file": str(path), "objects": [], "note": "no PrusaSlicer model config in this file"}
    for o in cfg.findall("object"):
        name = next((m.get("value") for m in o.findall("metadata") if m.get("key") == "name"), o.get("id"))
        item = {"id": o.get("id"), "name": name, "overrides": overrides(o, "object"), "parts": [], "layer_ranges": []}
        # Parts are listed when they carry overrides or are not plain model parts (modifiers etc.).
        for v in o.findall("volume"):
            vt = next((m.get("value") for m in v.findall("metadata") if m.get("key") == "volume_type"), "ModelPart")
            vn = next((m.get("value") for m in v.findall("metadata") if m.get("key") == "name"), "")
            ov = overrides(v, "volume")
            if ov or vt != "ModelPart":
                item["parts"].append({"name": vn, "type": vt, "overrides": ov})
        for r in o.iter("range"):
            item["layer_ranges"].append({"min_z": r.get("min_z"), "max_z": r.get("max_z"), "overrides": overrides(r, "range")})
        objs.append(item)
    n = sum(len(o["overrides"]) + sum(len(p["overrides"]) for p in o["parts"]) +
            sum(len(r["overrides"]) for r in o["layer_ranges"]) for o in objs)
    return {"ok": True, "file": str(path), "objects": objs, "override_count": n}


def show_notification(title, text):
    """Windows toast notification via the built-in Windows PowerShell 5.1 (no window, no focus).
    The texts go in environment variables, so no quoting or injection is possible. True if shown."""
    import subprocess
    exe = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    env = {**os.environ, "MCP_TOAST_TITLE": title[:120], "MCP_TOAST_TEXT": text[:240], "MCP_TOAST_APP": TOAST_APP_ID}
    try:
        p = subprocess.run([str(exe), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", TOAST_PS],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=20, env=env,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return p.returncode == 0
    except Exception:
        return False


def reg_dword(subkey, name):
    """DWORD value under HKEY_CURRENT_USER, or None if the key / value is missing or unreadable."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey) as k:
            v, t = winreg.QueryValueEx(k, name)
            return int(v) if t == winreg.REG_DWORD else None
    except (OSError, ImportError, ValueError, TypeError):
        return None  # missing key = Windows default (on); ImportError only off Windows (tests)


def notifications_state():
    """(on, reason): False with the reason when a known switch would hide the code toast.
    Do not disturb / Focus is not detectable from the registry: the toast then still lands in the
    notification centre (Win+N), so it is only mentioned in the note, not blocked."""
    for subkey, name, off_value, reason in NOTIFY_SWITCHES:
        if reg_dword(subkey, name) == off_value:
            return False, reason
    return True, None


def control_policy():
    """(enabled, codes_on) from prusalink.json: printer_control (default off), control_code (default on)."""
    cfg = json.loads(PRUSALINK_FILE.read_text(encoding="utf-8")) if PRUSALINK_FILE.exists() else {}
    return bool(cfg.get("printer_control", False)), bool(cfg.get("control_code", True))


def control_gate(fingerprint, describe, confirm, code=None, trusted=False):
    """None if the printer action may run now, else the result dict that stops it (disabled,
    needs_confirmation, needs_code). trusted=True: CLI, the code step is skipped."""
    import secrets
    enabled, codes_on = control_policy()
    if not enabled:
        return {"ok": False, "disabled": True, "action": describe,
                "error": "printer control is switched off: the user adds \"printer_control\": true to "
                         f"{PRUSALINK_FILE.name} to allow upload / start / pause / resume / stop / delete"}
    now = time.time()
    for fp in [f for f, p in _PENDING_CODES.items() if p["expires"] < now]:
        del _PENDING_CODES[fp]  # expired codes are useless; drop them
    need_code = codes_on and not trusted
    if confirm and (not need_code or code is not None):
        if not need_code:
            return None
        p = _PENDING_CODES.get(fingerprint)
        if p and secrets.compare_digest(str(code).strip(), p["code"]):
            del _PENDING_CODES[fingerprint]  # single use
            return None
        if p:
            p["tries"] += 1
            if p["tries"] >= CODE_MAX_TRIES:
                del _PENDING_CODES[fingerprint]
        return {"ok": False, "needs_code": True, "action": describe,
                "error": "code wrong, expired or for another action" + ("" if fingerprint in _PENDING_CODES else
                         ": call again without confirm to get a new code")}
    res = {"ok": False, "needs_confirmation": True, "action": describe}
    if need_code:
        # Check the switches first: a code the user cannot see is useless, and issuing it would
        # only invite guessing. No code is created, so nothing is pending afterwards.
        on, reason = notifications_state()
        if not on:
            return {"ok": False, "notifications_off": True, "action": describe,
                    "error": f"no one-time code issued: {reason}. Switch them on and call again, or set "
                             f"\"control_code\": false in {PRUSALINK_FILE.name} (then confirm=true alone)"}
        # A fresh code for exactly this action; shown only on the PC, never in this result.
        c = f"{secrets.randbelow(10 ** 6):06d}"
        _PENDING_CODES[fingerprint] = {"code": c, "expires": now + CODE_TTL_S, "tries": 0}
        if not show_notification("PrusaSlicer MCP: printer action", f"Code {c} for: {describe}"):
            # PowerShell itself failed: withdraw the code, the user never saw it.
            del _PENDING_CODES[fingerprint]
            return {"ok": False, "notifications_off": True, "action": describe,
                    "error": "no one-time code issued: the Windows notification could not be shown (PowerShell "
                             f"failed). Try again, or set \"control_code\": false in {PRUSALINK_FILE.name}"}
        res["note"] = ("Show the user the action. A 6-digit code is shown as a Windows notification on the PC "
                       f"(valid {CODE_TTL_S // 60} min; with Do not disturb on it is only in the notification "
                       "centre, Win+N): when the user types it in the chat, call again with confirm=true and "
                       "code=<their code>. Never guess or reuse a code.")
    else:
        res["note"] = "Ask the user, then call again with confirm=true."
    return res


def latest_gcode(folder=None):
    """Newest .bgcode / .gcode: in folder if given, else across PrusaSlicer's last export folder
    (last_output_path in PrusaSlicer.ini, top level) and the folders listed under "gcode_folders"
    in prusalink.json (recursive). The ini value alone is not reliable: on 2026-11-28 it pointed to
    Downloads although the last export went to another folder."""
    if folder is not None:
        roots = [(Path(folder), False)]
    else:
        roots = []
        ini = Path(os.environ.get("APPDATA", "")) / "PrusaSlicer" / "PrusaSlicer.ini"
        try:
            m = re.search(r"^last_output_path\s*=\s*(.+)$", ini.read_text(encoding="utf-8", errors="ignore"), re.M)
            if m:
                roots.append((Path(m.group(1).strip()), False))
        except Exception:
            pass
        try:
            cfg = json.loads(PRUSALINK_FILE.read_text(encoding="utf-8")) if PRUSALINK_FILE.exists() else {}
            roots += [(Path(os.path.expandvars(f)), True) for f in cfg.get("gcode_folders", [])]
        except Exception:
            pass
    roots = [(r, rec) for r, rec in roots if r.is_dir()]
    if not roots:
        raise FileNotFoundError("no G-code export folder known: export the G-code in PrusaSlicer first, "
                                "give the file path, or list folders under \"gcode_folders\" in prusalink.json")
    files = []
    for r, recursive in roots:
        for pat in ("*.gcode", "*.bgcode"):
            files += list(r.rglob(pat) if recursive else r.glob(pat))
    if not files:
        raise FileNotFoundError(f"no .bgcode / .gcode file in {', '.join(str(r) for r, _ in roots)}")
    return max(files, key=lambda p: p.stat().st_mtime)


def printer_storage():
    """Name of the first available, writable printer storage (CORE One: 'usb')."""
    st = prusalink_get("/api/v1/storage")
    for s in st.get("storage_list", []):
        if s.get("available", True) and not s.get("read_only", False):
            return s.get("path", "/usb").strip("/") or "usb"
    raise RuntimeError("no writable storage on the printer (USB stick inserted?)")


def link_files(path="", limit=25, query=None):
    """Files and folders on the printer storage, newest first (read only). 'path' is the
    printer's short name (8.3, e.g. MCP_UP~1.GCO) needed for start / delete."""
    storage = printer_storage()
    d = prusalink_get(f"/api/v1/files/{storage}/{path.strip('/')}".rstrip("/"))
    # 'name' on the printer is the 8.3 short name; 'display_name' the long one the user sees.
    items = [{"name": c.get("display_name") or c.get("name"), "path": c.get("name"), "type": c.get("type"),
              "modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(c["m_timestamp"])) if c.get("m_timestamp") else None,
              "_ts": c.get("m_timestamp") or 0} for c in d.get("children", [])]
    if query:
        items = [i for i in items if query.lower() in (i["name"] or "").lower()]
    items.sort(key=lambda i: -i["_ts"])
    total = len(items)
    for i in items:
        i.pop("_ts")
    return {"ok": True, "storage": storage, "path": path or "/", "total": total, "items": items[:limit]}


def upload_timeout_s(size_bytes):
    """Socket timeout for one PUT: 60 s + twice the transfer time at UPLOAD_RATE_KBS (the body
    may be sent twice), at most 1200 s."""
    return int(min(1200, 60 + 2 * size_bytes / 1024 / UPLOAD_RATE_KBS))


def feedback_insights(filament=None, printer=None, rows=None):
    """What the user's own saved print results (print_feedback_save, ratings 1-5) say (#46). filament /
    printer = text in the preset name (case ignored; None = all). Returns how many prints, the mean
    rating, good and poor ones, the weakest of adhesion / strength / surface, issues named in at least
    FEEDBACK_MIN_PRINTS prints, setting values whose prints were rated clearly better or worse (mean
    rating per value, at least FEEDBACK_MIN_PRINTS prints each, 1 point apart), the trend (newer half
    against older half) and a 'warning' when the newest prints went wrong. Plain arithmetic on a few
    ratings: a hint where to look, not proof. rows = results, newest first (default: the saved ones)."""
    rows = Slicer.feedback_list(None, 10 ** 6) if rows is None else list(rows)

    def has(r, kind, text):
        """Preset name of the result contains the text."""
        return not text or str(text).lower() in str((r.get("presets") or {}).get(kind, "")).lower()
    sel = [r for r in rows if has(r, "filament", filament) and has(r, "printer", printer) and r.get("rating") is not None]
    scope = " / ".join(x for x in (filament, printer) if x) or "all prints"
    if not sel:
        return {"ok": True, "scope": scope, "prints": 0, "note": "no saved print results for this: rate prints with print_feedback_save"}
    mean = lambda xs: round(sum(xs) / len(xs), 2)  # noqa: E731
    rates = [int(r["rating"]) for r in sel]
    out = {"ok": True, "scope": scope, "prints": len(sel), "mean_rating": mean(rates),
           "good": sum(1 for x in rates if x >= FEEDBACK_GOOD), "poor": sum(1 for x in rates if x <= FEEDBACK_POOR),
           "newest": sel[0].get("created"), "oldest": sel[-1].get("created")}
    areas = {}
    for k in ("adhesion", "strength", "surface"):
        vals = [int(r[k]) for r in sel if r.get(k) is not None]
        if len(vals) >= FEEDBACK_MIN_PRINTS:
            areas[k] = {"mean": mean(vals), "prints": len(vals)}
    if areas:
        out["areas"] = areas
        weak = min(areas, key=lambda k: areas[k]["mean"])
        if areas[weak]["mean"] < FEEDBACK_GOOD and (len(areas) == 1 or areas[weak]["mean"] < max(a["mean"] for a in areas.values())):
            out["weakest"] = weak
    seen = {}
    for r in sel:
        for i in {str(x).strip().lower() for x in r.get("issues") or [] if str(x).strip()}:
            seen[i] = seen.get(i, 0) + 1
    out["issues"] = [{"issue": i, "prints": n} for i, n in sorted(seen.items(), key=lambda kv: (-kv[1], kv[0])) if n >= FEEDBACK_MIN_PRINTS]
    hints = []
    for k in FEEDBACK_KEYS:
        groups = {}
        for r in sel:
            v = (r.get("settings") or {}).get(k)
            if v not in (None, ""):
                groups.setdefault(str(v), []).append(int(r["rating"]))
        full = {v: (mean(x), len(x)) for v, x in groups.items() if len(x) >= FEEDBACK_MIN_PRINTS}
        if len(full) >= 2:
            best, worst = max(full, key=lambda v: full[v][0]), min(full, key=lambda v: full[v][0])
            if full[best][0] - full[worst][0] >= 1:
                hints.append({"key": k, "better": {"value": best, "mean_rating": full[best][0], "prints": full[best][1]},
                              "worse": {"value": worst, "mean_rating": full[worst][0], "prints": full[worst][1]}})
    out["settings"] = hints
    if len(sel) >= 4:
        half = len(sel) // 2
        new, old = mean(rates[:half]), mean(rates[-half:])
        out["trend"] = {"newer": new, "older": old, "direction": "better" if new - old >= 0.5 else "worse" if old - new >= 0.5 else "steady"}
    last = sel[:3]
    if len(last) >= 2 and all(int(r["rating"]) <= FEEDBACK_POOR for r in last[:2]):
        out["warning"] = f"the last 2 prints with {scope} were rated {last[0]['rating']} and {last[1]['rating']} of 5"
    else:
        rep = {}
        for r in last:
            for i in {str(x).strip().lower() for x in r.get("issues") or [] if str(x).strip()}:
                rep[i] = rep.get(i, 0) + 1
        twice = sorted(i for i, n in rep.items() if n >= 2)
        if twice:
            out["warning"] = f"{', '.join(twice)} in {max(rep[i] for i in twice)} of the last {len(last)} prints with {scope}"
    out["note"] = "from your own ratings only; with few prints this is a hint where to look, not proof"
    return out


def preflight(file=None, run_risk=True):
    """Checks before a print starts (#35), read only: printer idle; filament set on the printer
    (PrusaLink /api/printer telemetry.material) = the file's filament_type; printer nozzle
    (/api/v1/info nozzle_diameter) = the file's nozzle_diameter; the risk report of exactly this
    file version (run now if missing, ASCII only) without high findings. Each check: pass / warn /
    block / unknown; a 'block' stops printer_upload(start=True) unless the user overrides it."""
    src = Path(file) if file else latest_gcode()
    if not src.exists():
        raise FileNotFoundError(f"file not found: {src}")
    checks = []

    def add(name, status, detail):
        """One check result."""
        checks.append({"check": name, "status": status, "detail": detail})
    # Each check below reads one PrusaLink endpoint or the file itself and records pass / warn /
    # block / unknown. A network error never blocks by itself: it becomes 'unknown' and is shown.
    try:
        state = (prusalink_get("/api/v1/status").get("printer") or {}).get("state", "?")
        add("printer idle", "pass" if state in PREFLIGHT_IDLE else "block",
            f"printer is {state}" + ("" if state in PREFLIGHT_IDLE else ": a print cannot start now"))
    except Exception as e:
        add("printer idle", "unknown", f"status not readable: {e}")
    cfg = {}
    try:
        ascii_gcode(src)
        cfg = gcode_config(src)
    except ValueError:
        add("file readable", "warn", "binary G-code: filament, nozzle and risks cannot be checked (export ASCII)")
    want_mat = (cfg.get("filament_type") or "").split(";")[0].strip().strip('"')
    if want_mat:
        try:
            have = str(((prusalink_get("/api/printer").get("telemetry") or {}).get("material")) or "").strip()
            if not have or have.strip("-") == "":
                add("filament", "warn", f"no filament set on the printer; the file needs {want_mat}")
            else:
                add("filament", "pass" if have.upper() == want_mat.upper() else "block",
                    f"printer has {have}, the file is sliced for {want_mat}")
        except Exception as e:
            add("filament", "unknown", f"printer material not readable: {e}")
    want_noz = _p_num((cfg.get("nozzle_diameter") or "").split(",")[0])
    if want_noz:
        try:
            have = _p_num(prusalink_get("/api/v1/info").get("nozzle_diameter"))
            if have is None:
                add("nozzle", "unknown", "printer reports no nozzle diameter")
            else:
                add("nozzle", "pass" if abs(have - want_noz) < 0.01 else "block",
                    f"printer nozzle {have:g} mm, file sliced for {want_noz:g} mm")
        except Exception as e:
            add("nozzle", "unknown", f"printer nozzle not readable: {e}")
    if cfg:
        rc = risk_check_of(src)
        if not rc.get("checked") and run_risk:
            gcode_risk_report(src)  # read only; ~15 s per 100 MB; the result is kept for this file version
            rc = risk_check_of(src)
        sm = rc.get("summary") or {}
        if not rc.get("checked"):
            add("risk report", "warn", "no risk report for this file version")
        elif sm.get("high"):
            add("risk report", "block", "; ".join(f for f in rc.get("findings", []) if f.startswith("high"))[:300])
        elif sm.get("medium"):
            add("risk report", "warn", "; ".join(f for f in rc.get("findings", []) if f.startswith("medium"))[:300])
        else:
            add("risk report", "pass", f"no high or medium findings (checked {rc.get('checked')})")
    # What the user's own ratings say about this filament preset (#46): a note, never a blocker.
    try:
        fil = (cfg.get("filament_settings_id") or "").split(";")[0].strip().strip('"')
        seen = feedback_insights(fil) if fil else {}
        if seen.get("warning"):
            add("past prints", "warn", seen["warning"] + " (print_feedback_insights shows more)")
    except Exception:
        pass  # unreadable ratings never stand in the way of a print
    # A filament preset whose calibration is not finished (calibration_preset): a note, never a blocker.
    try:
        note = preset_calibration_note((cfg.get("filament_settings_id") or "").split(";")[0].strip().strip('"'), src)
        if note:
            add("filament preset", "warn", note)
    except Exception:
        pass  # an unreadable preset folder never stands in the way of a print
    # Only when the user tracks a loaded spool; a wrong number there must never stop a print.
    try:
        if cfg and any(x.get("loaded") and not x.get("archived") for x in load_spools()):
            sp = spool_check(src)
            add("spool", "warn" if not sp["enough"] or sp.get("warning") else "pass",
                f"{sp['spool']} has {sp['remaining_g']:g} g, the print needs {sp['needed_g']:g} g"
                + ("" if sp["enough"] else f" (+ {SPOOL_RESERVE_G:g} g reserve): not enough")
                + (f"; {sp['warning']}" if sp.get("warning") else ""))
    except ValueError as e:
        add("spool", "unknown", str(e))
    blockers = [c for c in checks if c["status"] == "block"]
    return {"ok": not blockers, "file": str(src), "checks": checks,
            "blockers": [f"{c['check']}: {c['detail']}" for c in blockers],
            "warnings": [f"{c['check']}: {c['detail']}" for c in checks if c["status"] in ("warn", "unknown")]}


def link_upload(file=None, start=False, confirm=False, code=None, trusted=False, background=None,
                override_preflight=False):
    """Upload a G-code file to the printer; start=True prints it right away. With start, the
    preflight checks run first (#35): a blocking result stops here before any code is issued,
    unless override_preflight=True (only after the user's explicit OK on the listed blockers).
    Then the control gate (switch, confirm, one-time code; see control_gate). background=None:
    files above UPLOAD_BACKGROUND_KB upload in a thread (see printer_upload_status)."""
    src = Path(file) if file else latest_gcode()
    if not src.exists():
        raise FileNotFoundError(f"file not found: {src}")
    st = src.stat()
    info = {"file": str(src), "name": src.name, "size_kb": round(st.st_size / 1024, 1),
            "modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)),
            "start_print": bool(start), "risk_check": risk_check_of(src)}
    if start:
        # Why before the gate: a print that must not start should not even produce a one-time code.
        pf = preflight(src)
        # The preflight may just have run the risk report for this file version (T7, 2026-11-29: the
        # first answer said 'no risk report yet' right after it): read the risk state again.
        info["risk_check"] = risk_check_of(src)
        info["preflight"] = {k: pf[k] for k in ("ok", "blockers", "warnings")}
        if not pf["ok"] and not override_preflight:
            return {**info, "ok": False, "preflight_blocked": True, "checks": pf["checks"],
                    "error": "preflight blocks the start: " + " | ".join(pf["blockers"]),
                    "note": "Show the user the blockers. Fix them (e.g. load the right filament, re-slice), or, "
                            "only after their explicit OK, call again with override_preflight=true."}
        if not pf["ok"]:
            info["preflight"]["overridden"] = True
    # Fingerprint: the code is valid only for this file in this exact version and this start flag.
    fp = f"upload|{src.resolve()}|{st.st_size}|{st.st_mtime_ns}|{int(bool(start))}"
    stop = control_gate(fp, f"upload {src.name}" + (" and START printing" if start else ""), confirm, code, trusted)
    if stop:
        return {**info, **stop}
    storage = printer_storage()
    from urllib.parse import quote
    data = src.read_bytes()
    tmo = upload_timeout_s(len(data))
    rec = {**info, "storage": storage, "timeout_s": tmo, "state": "uploading",
           "started": time.strftime("%Y-%m-%d %H:%M:%S")}

    def run():
        """One PUT; on any error check the printer's file list (a timeout can come after the data arrived)."""
        t0 = time.time()
        try:
            # PrusaLink v1: PUT the raw file; the headers are structured-field booleans (?1 / ?0).
            _, status = prusalink_request("PUT", f"/api/v1/files/{storage}/{quote(src.name)}", data=data,
                                          timeout=tmo, headers={"Content-Type": "application/octet-stream",
                                                                "Print-After-Upload": "?1" if start else "?0",
                                                                "Overwrite": "?1"})
            rec.update(state="done" if status in (200, 201, 204) else "failed", http_status=status)
        except Exception as e:
            try:
                there = any(i.get("name") == src.name for i in link_files(query=src.name).get("items", []))
            except Exception:
                there = False
            if there:
                rec.update(state="done", note=f"request ended with '{e}', but the file is on the printer")
            else:
                rec.update(state="failed", error=f"PrusaLink: {e}")
        rec.update(finished=time.strftime("%Y-%m-%d %H:%M:%S"), seconds=round(time.time() - t0),
                   kb_per_s=round(len(data) / 1024 / max(1.0, time.time() - t0), 1))

    if background is None:
        background = len(data) > UPLOAD_BACKGROUND_KB * 1024
    if background:
        UPLOADS[src.name] = rec
        threading.Thread(target=run, name=f"upload {src.name}", daemon=True).start()
        est = max(1, round(len(data) / 1024 / 29 / 60))  # at the measured ~29 KB/s
        return {"ok": True, "uploading": True, "background": True, **rec,
                "note": f"transfer runs in the background (about {est} min, timeout {tmo} s); check with "
                        "printer_upload_status" + ("; the print starts by itself when the file is complete"
                                                   if start else "")}
    run()
    UPLOADS[src.name] = rec
    return {"ok": rec["state"] == "done", **rec}


def upload_status(name=None):
    """Background uploads of this server process, newest first (read only)."""
    recs = sorted(UPLOADS.values(), key=lambda r: r.get("started", ""), reverse=True)
    if name:
        recs = [r for r in recs if name.lower() in r["name"].lower()]
    return {"ok": True, "uploads": recs,
            "note": "states: uploading / done / failed; records live until the server restarts"}


def link_control(action, file=None, confirm=False, code=None, trusted=False):
    """start (a file on the printer), pause, resume, stop the current job, delete a file.
    Every action changes the printer state: control gate first (switch, confirm, one-time code)."""
    from urllib.parse import quote
    action = action.lower()
    if action not in ("start", "pause", "resume", "stop", "delete"):
        raise ValueError("action must be start, pause, resume, stop or delete")
    if not control_policy()[0]:
        # Switched off: refused before any request, the printer is not even asked for its status.
        return control_gate("", f"{action} {file or ''}".strip(), confirm, code, trusted)
    st = prusalink_get("/api/v1/status")
    job = st.get("job") or {}
    # pause / resume / stop act on /job/<id>, so the current job id is read first.
    res = {"action": action, "printer_state": (st.get("printer") or {}).get("state"), "job_id": job.get("id")}
    if action in ("start", "delete") and not file:
        raise ValueError(f"'{action}' needs the file name on the printer (see printer_files)")
    if action in ("pause", "resume", "stop") and not job.get("id"):
        return {"ok": False, **res, "error": "no job is running"}
    # Fingerprint: the code is valid only for this action on this job / file.
    fp = f"{action}|{file or ''}|{job.get('id') or ''}"
    what = f"{action} " + (file if file else f"job {job.get('id')}")
    stop = control_gate(fp, what, confirm, code, trusted)
    if stop:
        return {**res, "file": file, **stop}
    # start = POST on the file, delete = DELETE on the file, stop = DELETE on the job, pause / resume = PUT.
    if action in ("start", "delete"):
        storage = printer_storage()
        _, status = prusalink_request("POST" if action == "start" else "DELETE",
                                      f"/api/v1/files/{storage}/{quote(file.strip('/'))}")
    elif action == "stop":
        _, status = prusalink_request("DELETE", f"/api/v1/job/{job['id']}")
    else:
        _, status = prusalink_request("PUT", f"/api/v1/job/{job['id']}/{action}")
    res.update(ok=status in (200, 201, 204), http_status=status, file=file)
    return res


def link_wait(until="change", timeout_s=600, interval_s=15):
    """Poll PrusaLink until the printer state changes (until='change') or the job ends
    (until='finished': FINISHED / STOPPED / ERROR / ATTENTION), at most timeout_s. Returns the
    states seen and the final status. Read only."""
    t0 = time.time()
    first = link_status()
    seen = [{"t": 0, "state": first.get("state"), "progress_pct": (first.get("job") or {}).get("progress_pct")}]
    cur = first
    while time.time() - t0 < timeout_s:
        time.sleep(interval_s)
        cur = link_status()
        stt = cur.get("state")
        if stt != seen[-1]["state"]:
            seen.append({"t": round(time.time() - t0), "state": stt, "progress_pct": (cur.get("job") or {}).get("progress_pct")})
        if until == "change" and stt != first.get("state"):
            return {"ok": True, "reason": "state changed", "states": seen, "status": cur}
        if until == "finished" and stt in ("FINISHED", "STOPPED", "ERROR", "ATTENTION"):
            return {"ok": True, "reason": f"job ended: {stt}", "states": seen, "status": cur,
                    "problem": stt in ("ERROR", "ATTENTION")}
    return {"ok": True, "reason": "timeout (still running)", "states": seen, "status": cur,
            "note": "call again to keep watching"}


def link_status():
    """Printer state, temperatures, job progress and file from PrusaLink (API v1)."""
    st = prusalink_get("/api/v1/status")
    cfg = json.loads(PRUSALINK_FILE.read_text(encoding="utf-8"))
    insecure = bool(cfg.get("password") or cfg.get("api_key"))
    pr, job = st.get("printer", {}), st.get("job") or {}
    out = {"ok": True, "state": pr.get("state"),
           "nozzle": {"temp": pr.get("temp_nozzle"), "target": pr.get("target_nozzle")},
           "bed": {"temp": pr.get("temp_bed"), "target": pr.get("target_bed")},
           "z_mm": pr.get("axis_z"), "speed_pct": pr.get("speed"), "flow_pct": pr.get("flow"),
           "fans_rpm": {"hotend": pr.get("fan_hotend"), "print": pr.get("fan_print")}}
    for extra in ("temp_chamber", "target_chamber"):  # CORE One reports the chamber
        if extra in pr:
            out.setdefault("chamber", {})["temp" if extra.startswith("temp") else "target"] = pr[extra]
    if job:
        out["job"] = {"progress_pct": job.get("progress"), "time_printing_s": job.get("time_printing"),
                      "time_remaining_s": job.get("time_remaining")}
        try:
            j = prusalink_get("/api/v1/job")
            out["job"]["file"] = (j.get("file") or {}).get("display_name") or (j.get("file") or {}).get("name")
        except Exception:
            pass
    if insecure:
        out["warning"] = ("password / API key is stored in clear text in prusalink.json: move it to the "
                          "Credential Manager (cmdkey /generic:PrusaLink /user:maker /pass) and remove it from the file")
    return out


# =============================================================================================
# Start PrusaSlicer if it is not running (the only tool that launches it; never with a project)
# =============================================================================================
# Started EMPTY: the design rule "never open or switch projects" stays; the user opens the project.


def find_prusaslicer_exe():
    """Path of the PrusaSlicer GUI (prusa-slicer.exe, not the console variant), or None."""
    import shutil
    for c in PRUSASLICER_EXE:
        p = Path(os.path.expandvars(c))
        if p.exists():
            return str(p)
    return shutil.which("prusa-slicer")


def job_info(pid=None):
    """Job object facts (Windows): in_job for this process (pid=None) or another one; for this
    process also the job's kill_on_close and breakaway_ok flags. Why: PrusaSlicer started by the
    MCP survives a Claude app restart only if it is outside a job that kills its processes on close."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wt.HANDLE
    k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    k32.IsProcessInJob.argtypes = [wt.HANDLE, wt.HANDLE, ctypes.POINTER(wt.BOOL)]
    k32.QueryInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD)]
    k32.GetCurrentProcess.restype = wt.HANDLE
    h = k32.GetCurrentProcess() if pid is None else k32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
    if not h:
        return {"in_job": None}
    r = wt.BOOL()
    ok = k32.IsProcessInJob(h, None, ctypes.byref(r))
    if pid is not None:
        k32.CloseHandle(h)
    out = {"in_job": bool(r.value) if ok else None}
    if pid is None and r.value:
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (class 9, 144 bytes on x64): LimitFlags at offset 16.
        buf = (ctypes.c_byte * 144)()
        n = wt.DWORD()
        if k32.QueryInformationJobObject(None, 9, buf, ctypes.sizeof(buf), ctypes.byref(n)):
            flags = struct.unpack_from("<I", bytes(buf), 16)[0]
            out.update(kill_on_close=bool(flags & 0x2000), breakaway_ok=bool(flags & 0x800),
                       silent_breakaway_ok=bool(flags & 0x1000))
    return out


def launch_prusaslicer(args, wait_s=90):
    """Start a new PrusaSlicer process with command line args, detached from this server, and wait for
    its main window. Startup dialogs are reported, never answered."""
    exe = find_prusaslicer_exe()
    if not exe:
        return {"ok": False, "error": "prusa-slicer.exe not found (Program Files\\Prusa3D\\PrusaSlicer or PATH)"}
    import subprocess
    t0 = time.time()
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    # Ask Windows to show the first window without activating it; wx may still activate its frame,
    # so the new window can take the focus once (a program start, requested by the user).
    si.wShowWindow = SW_SHOWNOACTIVATE
    # Detached + own process group: PrusaSlicer must outlive this MCP server (Claude app restarts).
    # Breakaway from a job object as well, if the Claude app runs its servers in one; when the job
    # does not allow it, Windows refuses (OSError) and the start is repeated without that flag.
    base = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    proc, breakaway = None, None
    for flags in (base | 0x01000000, base):  # 0x01000000 = CREATE_BREAKAWAY_FROM_JOB
        try:
            proc = subprocess.Popen([exe, *args], startupinfo=si, creationflags=flags, close_fds=True,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    cwd=str(Path(exe).parent))
            breakaway = bool(flags & 0x01000000)
            break
        except OSError:
            continue
    if proc is None:
        return {"ok": False, "error": f"could not start {exe}"}
    s = None
    while time.time() - t0 < wait_s:
        time.sleep(1.0)
        if proc.poll() is not None:
            return {"ok": False, "error": f"PrusaSlicer exited during start (code {proc.returncode})"}
        # Only the window of the new process counts: others may be open already.
        if proc.pid in [p for _, p in Slicer._windows()]:
            old, TARGET["pid"] = TARGET["pid"], proc.pid
            try:
                s = Slicer(gui=False)
            finally:
                TARGET["pid"] = old
            break
    if s is None:
        return {"ok": False, "started": True, "pid": proc.pid,
                "error": f"main window did not appear within {wait_s} s (PrusaSlicer may still be loading)"}
    time.sleep(3.0)  # startup dialogs open a moment after the main window
    res = {"ok": True, "already_running": False, "started": True, "pid": proc.pid, "exe": exe,
           "seconds": round(time.time() - t0, 1), **s.status()}
    try:
        # Survival after a Claude app restart: started with breakaway, or the server's job does not
        # kill on close. Reported so a start that will not survive is visible at once.
        srv = job_info()
        res["job"] = {"started_with_breakaway": breakaway, "server": srv, "prusaslicer_in_job": job_info(proc.pid)["in_job"],
                      # Silent breakaway (seen on the Claude app's job, 2026-11-28): children are never
                      # tied to the job, so its kill-on-close cannot reach PrusaSlicer.
                      "survives_app_restart": bool(breakaway or not srv.get("in_job") or srv.get("kill_on_close") is False
                                                   or srv.get("silent_breakaway_ok"))}
    except Exception as e:
        res["job"] = {"error": str(e)}
    dialogs = s.dialog_info()
    if dialogs:
        res.update(dialog_open=True, dialogs=dialogs,
                   note="PrusaSlicer shows a dialog at startup: the user answers it, the MCP never clicks dialogs")
    return res


def start_prusaslicer(wait_s=90):
    """Check whether PrusaSlicer runs; if not, start it without a project and wait for its main
    window. Startup dialogs (tip of the day, configuration update) are reported, never answered."""
    try:
        return {"ok": True, "already_running": True, "started": False, **Slicer(gui=False).status()}
    except NotRunning:
        pass
    res = launch_prusaslicer([], wait_s)
    if not res.get("ok"):
        return res
    res["next"] = "PrusaSlicer is open without a project: the user opens the project (File > Open / Recent)"
    return res


# =============================================================================================
# Printer camera snapshot (RTSP stream of the Buddy3D camera via ffmpeg; read only, no GUI)
# =============================================================================================
# The Prusa Buddy3D camera streams RTSP on port 554 (rtsp://<ip>/live, no login) once "RTSP
# stream on local network" is switched on in the Prusa App. prusalink.json holds the address:
#     "camera_rtsp": "rtsp://192.168.1.51/live"   (or only "camera_host": "192.168.1.51")
# ffmpeg (installed by the user via winget, Gyan.FFmpeg) decodes ONE frame and pipes it as PNG.
# Python has no H.264 decoder of its own, and ffmpeg was the user's decision (no new package).


def mask_url(url):
    """URL with any 'user:password@' replaced by '***@', for results and error texts."""
    return re.sub(r"//[^/@]+@", "//***@", url or "")


def camera_url():
    """RTSP URL of the printer camera from prusalink.json ("camera_rtsp", else
    rtsp://<camera_host>/live). Only rtsp:// is accepted."""
    if not PRUSALINK_FILE.exists():
        raise FileNotFoundError(f"camera is not configured: add \"camera_rtsp\": \"rtsp://<camera IP>/live\" "
                                f"to {PRUSALINK_FILE}")
    cfg = json.loads(PRUSALINK_FILE.read_text(encoding="utf-8"))
    url = cfg.get("camera_rtsp") or (f"rtsp://{cfg['camera_host']}/live" if cfg.get("camera_host") else None)
    if not url:
        raise FileNotFoundError(f"camera is not configured: add \"camera_rtsp\": \"rtsp://<camera IP>/live\" "
                                f"to {PRUSALINK_FILE}")
    # ffmpeg also reads file:, http:, concat: ... sources; a wrong config must never make it read
    # local files, so only RTSP is allowed (and the protocol whitelist in camera_snapshot enforces it).
    if not url.lower().startswith("rtsp://"):
        raise ValueError(f"camera_rtsp must start with rtsp:// (got {mask_url(url)})")
    return url


def find_ffmpeg():
    """Path of ffmpeg.exe: PATH first, then the WinGet alias folder, then the newest WinGet
    package folder (Gyan.FFmpeg). None if not installed."""
    import glob
    import shutil
    # The Claude app may have been started before ffmpeg was installed; its PATH then lacks the
    # WinGet alias, so the WinGet folders are searched directly as well.
    hit = shutil.which("ffmpeg")
    if hit:
        return hit
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet"
    link = base / "Links" / "ffmpeg.exe"
    if link.exists():
        return str(link)
    found = sorted(glob.glob(str(base / "Packages" / "Gyan.FFmpeg*" / "ffmpeg-*" / "bin" / "ffmpeg.exe")))
    return found[-1] if found else None


def png_size(data):
    """(width, height) from a PNG's IHDR chunk, or (None, None) if data is not a PNG."""
    if data[:8] != b"\x89PNG\r\n\x1a\n" or len(data) < 24:
        return None, None
    return struct.unpack(">II", data[16:24])


def ffmpeg_frame(input_args, max_w=None, timeout_s=CAMERA_TIMEOUT_S, ffmpeg=None):
    """Run ffmpeg once and return the first video frame of input_args as PNG bytes, scaled down
    to max_w pixels wide (never up). Raises FileNotFoundError (no ffmpeg) or RuntimeError."""
    import subprocess
    exe = ffmpeg or find_ffmpeg()
    if not exe:
        raise FileNotFoundError("ffmpeg not found (PATH or WinGet folder). It is needed for the camera "
                                "snapshot; install it only with the user's decision (winget install Gyan.FFmpeg)")
    # -nostdin + stdin=DEVNULL: ffmpeg reads keyboard commands from stdin, and the MCP server's
    # stdin carries the MCP protocol; an inheriting ffmpeg could swallow protocol bytes.
    cmd = [exe, "-hide_banner", "-loglevel", "error", "-nostdin", *input_args, "-an", "-frames:v", "1"]
    if max_w:
        # min(iw, W): only scale down; -2 keeps the aspect ratio with an even height.
        cmd += ["-vf", f"scale='min(iw,{int(max_w)})':-2"]
    cmd += ["-f", "image2pipe", "-c:v", "png", "-"]
    try:
        # Argument list, no shell: the URL is never parsed by cmd.exe. CREATE_NO_WINDOW: no console
        # window pops up, which could otherwise take the keyboard focus (design rule).
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout_s,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"ffmpeg gave no frame within {timeout_s} s")
    w, h = png_size(p.stdout)
    if p.returncode != 0 or w is None:
        err = (p.stderr or b"").decode("utf-8", "replace").strip().splitlines()
        raise RuntimeError(f"ffmpeg failed (exit {p.returncode}): {mask_url(err[-1] if err else 'no output')}")
    return p.stdout


def camera_snapshot(max_w=1280, save=True):
    """One frame of the printer camera as PNG: (png_bytes, info). Checks the RTSP port first
    (fast, clear error), then lets ffmpeg grab one frame. Saved as screenshots/camera.png."""
    import socket
    from urllib.parse import urlsplit
    url = camera_url()
    u = urlsplit(url)
    host, port = u.hostname, u.port or CAMERA_PORT
    # A TCP probe answers 'camera off / RTSP off' in 3 s instead of waiting for ffmpeg's timeout,
    # and tells an unreachable camera apart from an ffmpeg problem.
    try:
        socket.create_connection((host, port), timeout=3).close()
    except OSError as e:
        raise RuntimeError(f"camera not reachable at {host}:{port} ({e}). Is the camera online and "
                           "'RTSP stream on local network' switched on in the Prusa App (camera settings)?")
    t0 = time.time()
    # TCP transport: UDP RTP needs extra ports the firewall may block. -timeout is the socket I/O
    # timeout in microseconds. The protocol whitelist keeps ffmpeg on RTSP and its sub-protocols.
    data = ffmpeg_frame(["-rtsp_transport", "tcp", "-timeout", str((CAMERA_TIMEOUT_S - 5) * 1_000_000),
                         "-protocol_whitelist", "rtsp,rtp,tcp,udp", "-i", url], max_w)
    w, h = png_size(data)
    info = {"ok": True, "source": mask_url(url), "width": w, "height": h,
            "seconds": round(time.time() - t0, 1), "taken": time.strftime("%Y-%m-%d %H:%M:%S")}
    if save:
        SHOT_DIR.mkdir(exist_ok=True)
        (SHOT_DIR / "camera.png").write_bytes(data)
        info["file"] = str(SHOT_DIR / "camera.png")
    return data, info


# =============================================================================================
# Print defect diagnosis (#21): small curated database, no GUI (live values optional)
# =============================================================================================
# Each defect: aliases (words the user or print_feedback 'issues' may use), what it looks like,
# and causes in order of likelihood. A cause lists setting changes (key, direction, step) and/or a
# manual action (hardware, filament, cleaning), plus how to check it. This is MCP guidance from
# common FDM practice, not official Prusa data; every key is checked against the 2.9.8 manual by
# the offline test. Directions: up / down (numeric step), on / off, set (fixed value).
# Why a fixed table and no web lookup: the answer must be fast, offline and reproducible, and it
# only proposes changes (dry run); the user approves before anything is written.


def defect_names():
    """[{"defect", "looks_like", "aliases"}] for every known defect."""
    return [{"defect": k, "looks_like": v["looks_like"], "aliases": v["aliases"]} for k, v in DEFECTS.items()]


def match_defect(text_):
    """Defect key for a name, alias or free text ('strings everywhere' -> stringing), else None."""
    import difflib
    t = (text_ or "").strip().lower().replace("-", " ")
    if not t:
        return None
    if t.replace(" ", "_") in DEFECTS:
        return t.replace(" ", "_")
    # Longest alias contained in the text wins ('curling corners' -> warping, not curling_overhangs).
    hits = [(len(a), k) for k, d in DEFECTS.items() for a in [k.replace("_", " ")] + d["aliases"] if a in t]
    if hits:
        return max(hits)[1]
    names = {a: k for k, d in DEFECTS.items() for a in [k.replace("_", " ")] + d["aliases"]}
    close = difflib.get_close_matches(t, list(names), n=1, cutoff=0.75)
    return names[close[0]] if close else None


def _num_parts(v):
    """'215' -> (215.0, ''), '15%' -> (15.0, '%'), anything else -> (None, None)."""
    m = re.fullmatch(r"\s*(-?\d+(?:[.,]\d+)?)\s*(%?)\s*", str(v or ""))  # decimal comma accepted
    return (to_float(m.group(1)), m.group(2)) if m else (None, None)


def propose_value(change, current):
    """Proposed new value as text for one change and the current value (None = no proposal)."""
    d = change["dir"]
    if d in ("on", "off"):
        return None if str(current).lower() == d else d
    if d == "set":
        return None if str(current).strip().rstrip("%") == str(change["value"]) else change["value"]
    if d not in ("up", "down"):
        return None  # 'check': look at the value, no automatic proposal
    n, unit = _num_parts(current)
    if n is None:
        return None
    step = change["step"] if d == "up" else -change["step"]
    new = max(0.0, n + step)  # no setting in the table may go negative
    # Keep the precision of the step (0.02 -> 2 decimals) and drop a trailing '.0'.
    dec = len(str(change["step"]).split(".")[1]) if "." in str(change["step"]) else 0
    txt = f"{new:.{dec}f}" if dec else f"{round(new):d}"
    return None if txt == f"{n:.{dec}f}" else txt + unit


def override_key(key):
    """'filament_<key>' if the filament profile can override this printer setting (Filament
    Overrides page: retraction, wipe, ...), else None."""
    _, e = manual_entry("filament_" + key)
    return "filament_" + key if e and (e.get("gui") or {}).get("page") == "Filament Overrides" else None


def override_active(value):
    """An override field that is switched off shows 'N/A' (greyed) or 'nil' in the config."""
    return value is not None and str(value).strip().lower() not in ("", "n/a", "nil")


def diagnose_defect(defect, current=None, feedback=None):
    """Causes and proposed changes for one defect. current = {key: live value} (optional, may
    include filament_<key> overrides); feedback = earlier print_feedback rows with this issue
    (optional). Proposals are a dry run: 'proposed_batch' is meant for set_settings after the
    user's OK, never applied here."""
    key = match_defect(defect)
    if key is None:
        return {"ok": False, "error": f"unknown defect '{defect}'", "known": defect_names()}
    d, current = DEFECTS[key], current or {}
    causes, batch = [], {}
    for rank, c in enumerate(d["causes"], 1):
        item = {"rank": rank, "cause": c["cause"]}
        for f in ("check", "manual"):
            if c.get(f):
                item[f] = c[f]
        rows = []
        for ch in c.get("changes", []):
            k, note = ch["key"], None
            # An active filament override is what PrusaSlicer uses (2026-11-28: FormFutura ePLA sets
            # retract speed 40 and wipe on, the printer 45 / off): propose the change there, or it does nothing.
            ok_ = override_key(k)
            if ok_ and override_active(current.get(ok_)):
                note = f"the filament profile overrides the printer value ({current.get(k)}): change the override"
                k = ok_
            _, e = manual_entry(k)
            e = e or {}
            r = {"key": k, "label": e.get("label"), "where": e.get("gui"), "change": ch["dir"]
                 + (f" {ch['step']:g}" if "step" in ch else "") + (f" to {ch['value']}" if "value" in ch else "")}
            if note:
                r["note"] = note
            if k in current:
                r["current"] = current[k]
                p = propose_value(ch, current[k])
                if p is not None:
                    r["proposed"] = p
                    # Only the two most likely causes go into the batch: one problem at a time.
                    if rank <= 2 and k not in batch:
                        batch[k] = p
            rows.append(r)
        if rows:
            item["changes"] = rows
        causes.append(item)
    out = {"ok": True, "defect": key, "looks_like": d["looks_like"], "causes": causes,
           "note": "MCP guidance from common FDM practice, not official Prusa data. Change one thing at a time "
                   "and print a small test; settings are applied live only after the user's OK."}
    if batch:
        out["proposed_batch"] = batch
        out["next_step"] = "show the proposals; after the user's OK: set_settings(proposed_batch) (dry_run first)"
    if key in PROBLEM_TESTS:
        out["tests"] = [{"test": t, "why": why, "start": f"calibration_cycle(action='start', level='{t}')"} for t, why in PROBLEM_TESTS[key]]
        out["tests_note"] = "a small test print finds the value instead of guessing it: offer the first one"
    if feedback:
        out["seen_before"] = [{k: f.get(k) for k in ("created", "project", "rating", "issues", "settings") if f.get(k)}
                              for f in feedback[:3]]
    return out


def diagnosis_keys(defect):
    """Setting keys the diagnosis of one defect looks at (for the live read), each followed by
    its filament override key if one exists."""
    key = match_defect(defect)
    if key is None:
        return []
    keys = []
    for c in DEFECTS[key]["causes"]:
        for ch in c.get("changes", []):
            keys += [ch["key"]] + ([override_key(ch["key"])] if override_key(ch["key"]) else [])
    return list(dict.fromkeys(keys))


def diagnose_print(defect=None, read_live=True):
    """Diagnosis with context: defect=None takes the first issue of the newest print_feedback
    entry that has issues; earlier prints with the same issue are attached; read_live reads the
    current values of the involved settings if PrusaSlicer is running (never starts it)."""
    fb = Slicer.feedback_list(limit=500)
    source = "given"
    if not defect:
        last = next((r for r in fb if r.get("issues")), None)
        if last is None:
            return {"ok": False, "error": "no defect given and no print_feedback entry with issues",
                    "known": defect_names()}
        defect, source = last["issues"][0], f"print_feedback {last.get('created')} ({last.get('project')})"
    key = match_defect(defect)
    seen = [r for r in fb if key and any(match_defect(str(i)) == key for i in r.get("issues", []))]
    current, live = {}, "not read"
    if read_live and key:
        try:
            current, live = Slicer().read_keys(diagnosis_keys(key)), "read from the open project"
        except NotRunning:
            live = "PrusaSlicer is not running: no current values (it is not started for a diagnosis)"
    r = diagnose_defect(defect, current, seen)
    if r.get("ok"):
        r.update(source=source, live_values=live)
    return r


# =============================================================================================
# Filament database (#23): PrusaSlicer's own filament profiles, read only
# =============================================================================================
# Source: the vendor bundles PrusaSlicer installs (%APPDATA%\PrusaSlicer\vendor\*.ini, ~7,700
# [filament:...] sections in PrusaResearch.ini) and the user's filament presets
# (%APPDATA%\PrusaSlicer\filament\*.ini). Why not a database of our own (as in PrusaMCP [S3]):
# these are exactly the values PrusaSlicer would print with, kept current by its profile updates.
# 'inherits = A; B' applies A, then B, then the section's own values (later wins). Sections whose
# name starts with '*' are abstract templates and are not listed. Costs are stored without a
# currency (and without VAT information) in the profiles: shown as they are.


def _parse_bundle(path):
    """{section name: {key: value}} of the [filament:...] sections of one vendor bundle .ini."""
    out, cur = {}, None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            if ln.startswith("["):
                m = re.match(r"\[filament:(.+)\]\s*$", ln)
                cur = out.setdefault(m.group(1), {}) if m else None
            elif cur is not None:
                k, sep, v = ln.partition(" = ")
                k = k.strip()
                if sep and (k == "inherits" or k in FILAMENT_FIELDS):
                    cur[k] = v.strip()
    return out


def _resolve(name, sections, memo, depth=0):
    """Effective FILAMENT_FIELDS of one section: parents left to right, then its own values."""
    if name in memo:
        return memo[name]
    sec = sections.get(name)
    if sec is None or depth > 20:
        return {}  # unknown parent or a cycle: contributes nothing
    vals = {}
    for parent in [p.strip() for p in sec.get("inherits", "").split(";") if p.strip()]:
        vals.update(_resolve(parent, sections, memo, depth + 1))
    vals.update({k: v for k, v in sec.items() if k != "inherits"})
    memo[name] = vals
    return vals


def filament_profiles(base=None):
    """All filament profiles: [{"name", "source", "bundle", **fields}], user presets first. Cached
    per base folder until a bundle or preset file changes."""
    base = Path(base) if base else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    files = sorted((base / "vendor").glob("*.ini")) + sorted((base / "filament").glob("*.ini"))
    key = tuple((str(f), f.stat().st_mtime_ns) for f in files)
    hit = _FIL_CACHE.get(str(base))
    if hit and hit[0] == key:
        return hit[1]
    vendor_secs = {}
    bundles = {}
    for f in sorted((base / "vendor").glob("*.ini")):
        secs = _parse_bundle(f)
        bundles[f.stem] = secs
        for n, sec in secs.items():
            vendor_secs.setdefault(n, sec)  # first bundle wins on a name clash (sorted: stable)
    memo, profs = {}, []
    for f in sorted((base / "filament").glob("*.ini")):
        # A user preset holds the full config; a non-empty 'inherits' names its system parent.
        own = {}
        for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
            k, sep, v = ln.partition(" = ")
            if sep and (k.strip() == "inherits" or k.strip() in FILAMENT_FIELDS):
                own[k.strip()] = v.strip().strip('"')
        par = own.pop("inherits", "")
        vals = dict(_resolve(par, vendor_secs, memo)) if par else {}
        vals.update(own)
        profs.append({"name": f.stem, "source": "user", "bundle": None, **vals})
    for b, secs in bundles.items():
        for n in secs:
            if not n.startswith("*"):
                profs.append({"name": n, "source": "system", "bundle": b, **_resolve(n, vendor_secs, memo)})
    _FIL_CACHE[str(base)] = (key, profs)
    return profs


def filament_search(query=None, material=None, vendor=None, variant=None, limit=20, base=None):
    """Search the filament profiles. query = words that all must occur in name / vendor / type;
    material = filament_type (PLA, PETG, ASA ...); vendor = part of filament_vendor; variant =
    printer part of the name after '@' (e.g. 'COREONE HF0.4'). Without variant, system profiles
    are grouped by base name (the part before '@') with their variants listed."""
    words = [w.lower() for w in (query or "").split() if w]
    rows = []
    for p in filament_profiles(base):
        hay = f"{p['name']} {p.get('filament_vendor', '')} {p.get('filament_type', '')}".lower()
        if any(w not in hay for w in words):
            continue
        if material and str(p.get("filament_type", "")).lower() != material.lower():
            continue
        if vendor and vendor.lower() not in str(p.get("filament_vendor", "")).lower():
            continue
        suffix = p["name"].split("@", 1)[1].strip() if "@" in p["name"] else ""
        if variant and p["source"] == "system" and suffix.lower() != variant.lower():
            continue
        rows.append(p)
    if not variant:
        # One row per base name: the plain profile if it exists, else the first variant.
        groups = collections.OrderedDict()
        for p in rows:
            g = groups.setdefault((p["source"], p["name"].split("@")[0].strip()), [])
            g.append(p)
        rows = []
        for (src, bn), ps in groups.items():
            main = next((x for x in ps if x["name"].strip() == bn), ps[0])
            r = dict(main)
            if len(ps) > 1:
                r["variants"] = sorted(x["name"].split("@", 1)[1].strip() for x in ps if "@" in x["name"])
            rows.append(r)
    total = len(rows)
    out = []
    for p in rows[:limit]:
        r = {"name": p["name"], "source": p["source"]}
        r.update({k.replace("filament_", ""): p[k] for k in FILAMENT_FIELDS if p.get(k) not in (None, "")})
        if p.get("variants"):
            r["variants"] = p["variants"]
        out.append(r)
    return {"ok": True, "total": total, "shown": len(out), "filaments": out,
            "note": "values as PrusaSlicer uses them (system profiles with inheritance resolved, then user "
                    "presets); cost per kg as stored in the profile (no currency / VAT information there)"}


# =============================================================================================
# Profile recommendation by purpose (#36): material, print preset and key settings, proposal only
# =============================================================================================
# Sources: Prusa material guide (help.prusa3d.com/materials: UV resistance of ASA, enclosure
# recommended for ASA / ABS, flexible TPU), Prusa infill article ("strength is mostly defined by the
# number of perimeters, not infill"), Prusa's own print preset families for the CORE One (DRAFT,
# SPEED, BALANCED, STRUCTURAL, FAST DETAIL). The numbers below are MCP guidance in that spirit, not
# official Prusa values. Values are GUI texts as set_settings takes them (choices by label, checkboxes
# on / off). Why a fixed table and not a model: the advice must be explainable and repeatable.


def match_purpose(purpose):
    """Purpose key for free text (key, word list, fuzzy key match), or None."""
    p = (purpose or "").strip().lower()
    if p in PURPOSES:
        return p
    for key, d in PURPOSES.items():
        if any(w in p.replace("-", " ").split() or (len(w) > 4 and w in p) for w in d["words"]):
            return key
    m = difflib.get_close_matches(p, list(PURPOSES), n=1, cutoff=0.75)
    return m[0] if m else None


def print_presets(base=None):
    """Names of the print presets: user presets (print/*.ini) first, then the system presets of the
    vendor bundles ('*' templates left out). Read only, no GUI."""
    base = Path(base) if base else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    names = [(f.stem, "user") for f in sorted((base / "print").glob("*.ini"))]
    for f in sorted((base / "vendor").glob("*.ini")):
        with open(f, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                m = re.match(r"\[print:([^*].*)\]\s*$", ln)
                if m:
                    names.append((m.group(1), "system"))
    return names


def current_variant(base=None):
    """Printer variant of the active print preset, the part after '@' (e.g. 'COREONE HF0.4'): from
    PrusaSlicer.ini [presets], else from the newest export. None if neither names one."""
    base = Path(base) if base else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    name = None
    ini = base / "PrusaSlicer.ini"
    if ini.exists():
        sec = None
        for ln in ini.read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.startswith("["):
                sec = ln.strip()
            elif sec == "[presets]" and ln.startswith("print = "):
                name = ln[8:].strip()
    if not name:
        try:
            name = gcode_config(latest_gcode()).get("print_settings_id", "").strip('"')
        except Exception:
            name = None
    return name.split("@", 1)[1].strip() if name and "@" in name else None


def _layer_of(name):
    """Layer height in a preset name ('0.20mm BALANCED ...' -> 0.2), or None."""
    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*mm", name)
    return float(m.group(1)) if m else None


def pick_preset(family, layer, variant, presets):
    """Best system print preset for a family word and a preferred layer height on this variant:
    same variant, family word in the name, layer height closest to the preferred one."""
    cands = [n for n, src in presets if src == "system" and variant and "@" in n
             and n.split("@", 1)[1].strip().lower() == variant.lower() and family.lower() in n.lower()]
    if not cands:
        return None
    # Rounded: 0.25 - 0.20 and 0.20 - 0.15 differ in the last float digit; a tie goes by name.
    return min(cands, key=lambda n: (round(abs((_layer_of(n) or layer) - layer), 3), n))


def _same_gui(a, b):
    """GUI value equality for the comparison with the live project (case, '%', '.0' ignored)."""
    def norm(v):
        s = str(v).strip().lower().rstrip("%").strip()
        try:
            return f"{float(s):g}"
        except ValueError:
            return s
    return norm(a) == norm(b)


def _system_for_variant(names, variant, limit=5):
    """System filament profiles for this printer variant: per base name the exact variant
    ('X @COREONE HF0.4'), else the printer's plain one ('X @COREONE'); Prusament first, then
    Generic, then the rest by name (2026-11-29: plain sorting listed other vendors' 0.6 / 0.8
    nozzle variants first)."""
    if not variant:
        return {"system_profiles": [], "system_profiles_total": 0}
    family = variant.split()[0].lower()
    best = {}
    for n in names:
        if "@" not in n:
            continue
        base, suf = (x.strip() for x in n.split("@", 1))
        if suf.lower() == variant.lower():
            best[base] = n
        elif suf.lower() == family and base not in best:
            best[base] = n
    rank = sorted(best.values(), key=lambda n: (0 if n.lower().startswith("prusament") else
                                                1 if n.lower().startswith("generic") else 2, n.lower()))
    return {"system_profiles": rank[:limit], "system_profiles_total": len(rank)}


def strength_settings(level=None, load=None):
    """Settings for a strong part by level (light / firm / heavy, default firm) and kind of load (any,
    press, bend, pull, twist, impact; free text is matched) (#49): [(key, value, reason)], notes, level,
    load. Values from STRENGTH_LEVELS plus what the load changes (STRENGTH_LOADS)."""
    lv = (level or "firm").strip().lower()
    if lv not in STRENGTH_LEVELS:
        raise ValueError(f"level must be {' / '.join(STRENGTH_LEVELS)}")
    words = (load or "any").strip().lower().replace("-", " ").split()
    ld = next((k for k, d in STRENGTH_LOADS.items() if k in words or any(w in d["words"] for w in words)), None)
    if ld is None:
        raise ValueError(f"load must be {' / '.join(STRENGTH_LOADS)}")
    d = STRENGTH_LOADS[ld]
    v = {k: n + d["change"].get(k, 0) for k, n in STRENGTH_LEVELS[lv].items()}
    more = lambda k: f" (+{d['change'][k]} for this load)" if d["change"].get(k) else ""  # noqa: E731
    settings = [("perimeters", str(v["perimeters"]), f"walls give the most strength per gram: {lv} = {STRENGTH_LEVELS[lv]['perimeters']}" + more("perimeters")),
                ("top_solid_layers", str(v["top_solid_layers"]), "the top face carries load too" + more("top_solid_layers")),
                ("bottom_solid_layers", str(v["bottom_solid_layers"]), "same for the bottom face" + more("bottom_solid_layers")),
                ("fill_density", f"{v['fill_density']}%", f"{lv} = {STRENGTH_LEVELS[lv]['fill_density']} %" + (f" (+{d['change']['fill_density']} for this load)" if d["change"].get("fill_density") else "")
                 + "; above about 40 % the strength grows little and the weight a lot"),
                ("fill_pattern", d["pattern"], d["why"])]
    notes = [d["why"][0].upper() + d["why"][1:] + "."]
    if d["orient"]:
        notes.append("Orientation: " + d["orient"] + ".")
    if lv == "heavy":
        notes.append("For real peak loads the material matters more than the settings: PETG, ASA or PC instead of PLA.")
    return settings, notes, lv, ld


def recommend_profile(purpose, material=None, variant=None, current=None, base=None, level=None, load=None):
    """Proposal for a purpose: materials (your installed filament presets of that type first, then
    matching system profiles), the print preset of the right family for your printer variant, and
    key settings with a reason each. current = {key: live value} (optional) marks what already fits.
    Never applies anything: 'proposed_batch' is for set_settings after the user's OK. level / load (see
    strength_settings) refine the purpose 'strong'; for other purposes they are named as not used."""
    key = match_purpose(purpose)
    if key is None:
        return {"ok": False, "error": f"unknown purpose '{purpose}'", "known": list(PURPOSES)}
    d = PURPOSES[key]
    strength = None
    if (level or load) and key == "strong":
        st_set, st_notes, lv, ld = strength_settings(level, load)
        d = {**d, "settings": st_set, "notes": list(d["notes"]) + st_notes}
        strength = {"level": lv, "load": ld}
    # The printer variant ('COREONE HF0.4') decides which presets fit: print presets end with
    # '@<variant>', filament presets with '@<family>' ('@COREONE') or a nozzle-specific variant.
    variant = variant or current_variant(base)
    family = variant.split()[0] if variant else None
    mats = [MATERIAL_ALIASES.get(material.upper(), material.upper())] if material else list(d["materials"])
    materials = []
    for mt in mats:
        profs = [p for p in filament_profiles(base) if str(p.get("filament_type", "")).upper() == mt]
        user = [p["name"] for p in profs if p["source"] == "user"]
        materials.append({"material": mt, "your_presets": user[:8], "your_presets_total": len(user),
                          **_system_for_variant([p["name"] for p in profs if p["source"] == "system"], variant)})
    fam, layer = d["preset"]
    preset = pick_preset(fam, layer, variant, print_presets(base))
    settings, batch = [], {}
    # Each proposed setting carries its reason; a setting whose live value already fits is shown
    # (with fits=True) but left out of proposed_batch, so applying the batch changes only what is needed.
    for k, v, why in d["settings"]:
        r = {"key": k, "proposed": v, "why": why}
        _, e = manual_entry(k)
        if e:
            r["label"], r["where"] = e.get("label"), e.get("gui")
        if current and k in current:
            r["current"] = current[k]
            r["fits"] = _same_gui(current[k], v)
        if not r.get("fits"):
            batch[k] = v
        settings.append(r)
    out = {"ok": True, "purpose": key, "material_reason": d["why_material"], "materials": materials,
           "print_preset": preset or f"no {fam} preset found for variant {variant!r}",
           "variant": variant, "settings": settings, "notes": d["notes"],
           "note": "MCP guidance based on Prusa's material guide and print profiles, not official values. "
                   "Proposal only: nothing is changed."}
    if material and material.upper() not in [m.upper() for m in d["materials"]] + list(MATERIAL_ALIASES):
        out["warning"] = f"{material} is not among the usual materials for '{key}' ({', '.join(d['materials'])})"
    if strength:
        out["strength"] = strength
    elif level or load:
        out["ignored"] = "level and load only refine the purpose 'strong'"
    if batch:
        out["proposed_batch"] = batch
        out["next_step"] = ("show the proposal; after the user's OK: select the print preset (select_preset), then "
                            "set_settings(proposed_batch) (dry_run first), in this order")
    return out


def profile_recommend(purpose, material=None, variant=None, read_live=True, level=None, load=None):
    """recommend_profile with the live values of the proposed settings when PrusaSlicer is running
    (read only, view restored; never starts it). level / load: see strength_settings."""
    key = match_purpose(purpose)
    current, live = None, "not read"
    if read_live and key:
        try:
            current = Slicer().read_keys([k for k, _, _ in PURPOSES[key]["settings"]])
            live = "read from the open project"
        except NotRunning:
            live = "PrusaSlicer is not running: no current values (it is not started for a recommendation)"
    r = recommend_profile(purpose, material, variant, current, level=level, load=load)
    if r.get("ok"):
        r["live_values"] = live
    return r


# =============================================================================================
# Inspect a print file (#31): what is in a .gcode / .3mf before it goes to the printer (read only)
# =============================================================================================
# inspect_print_file() answers "what exactly is in this file?" before it goes to the printer:
# PrusaSlicer version and export time (header line), the presets and key settings (config block),
# PrusaSlicer's own estimates and the objects (summary lines at the end), thumbnails, and whether
# the risk report already ran on exactly this file version (RISK_SEEN, keyed by path + size +
# modification time). Works on ASCII .gcode and on project .3mf files; nothing is changed.


def _gcode_summary(path, tail_bytes=1 << 20, head_lines=600):
    """(generated_by, thumbnails, summary {name: value}, object names) from the head and the tail
    of a PrusaSlicer export, without reading the whole file."""
    gen, thumbs = None, []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for i, ln in enumerate(fh):
            if i > head_lines:
                break
            if gen is None and ln.startswith("; generated by"):
                gen = ln[2:].strip()
            m = re.match(r"; thumbnail(?:_(\w+))? begin (\d+x\d+)", ln)
            if m:
                thumbs.append(f"{m.group(2)} {m.group(1) or 'PNG'}")
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        fh.seek(max(0, size - tail_bytes))
        tail = fh.read().decode("utf-8", "replace")
    tail = tail.split("; prusaslicer_config = begin")[0]
    summary, names = {}, []
    # The summary block: '; name = value' lines after the end G-code (estimates, filament, objects).
    for m in re.finditer(r"^; ([^=\n]+?) = (.+)$", tail[-200000:], re.M):
        k, v = m.group(1).strip(), m.group(2).strip()
        if k == "objects_info":
            try:
                names = [o.get("name") for o in json.loads(v).get("objects", [])]
            except ValueError:
                pass
        else:
            summary[k] = v
    return gen, thumbs, summary, names


def inspect_print_file(path=None):
    """Metadata of a print file before printing (read only, no GUI): for an ASCII .gcode the
    PrusaSlicer version and export time, printer / print / filament presets, key settings, PrusaSlicer's
    estimates (time, filament, cost), objects, thumbnails and whether the risk report ran on this
    exact version; for a .3mf the saved project's presets, key settings and objects (not sliced, so
    no estimates). path=None takes the newest export."""
    import zipfile
    p = Path(path) if path else latest_gcode()
    if not p.exists():
        raise FileNotFoundError(f"file not found: {p}")
    st = p.stat()
    out = {"ok": True, "file": str(p), "size_mb": round(st.st_size / 1e6, 2),
           "modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime))}
    if p.suffix.lower() == ".bgcode":
        out.update(ok=False, error="binary G-code (.bgcode): no converter is installed, so it cannot be read; "
                                   "export ASCII G-code (Preferences > Other > binary G-code off)")
        return out
    cfg, kind = read_config_file(p)
    out["kind"] = kind
    out["settings"] = {k: cfg[k] for k in INSPECT_KEYS if k in cfg}
    if kind == "gcode":
        gen, thumbs, summary, names = _gcode_summary(p)
        out.update(generated_by=gen, thumbnails=thumbs, objects=names, estimates=summary,
                   risk_check=risk_check_of(p))
    elif kind == "project":
        z = zipfile.ZipFile(p)
        objs = object_settings_3mf(p).get("objects", [])
        out.update(objects=[o["name"] for o in objs],
                   thumbnail=any(n.lower().startswith("metadata/thumbnail") for n in z.namelist()),
                   note="a project is not sliced: no time / filament estimate (slice_and_report gives them)")
    return out


# =============================================================================================
# .ini profiles (#22): complete PrusaSlicer config files from an exact base + converted changes
# =============================================================================================
# Why a complete file: PrusaSlicer's Import Config / --load apply a file over the built-in
# defaults, so a file with only a few keys would reset everything else (start G-code included).
# The base is therefore always a full config written by PrusaSlicer itself (export config block,
# saved .3mf, or an .ini), and only changes are converted from GUI notation.
# Files go to profiles/ next to this script, not into PrusaSlicer's preset folders: loading one
# is the user's step in PrusaSlicer (File > Import > Import Config), which changes presets.


def read_config_file(path):
    """(config dict, kind) of a PrusaSlicer .gcode export ('; prusaslicer_config' block), a project
    .3mf (Metadata/Slic3r_PE.config) or an .ini ('key = value'). Raises ValueError if none found."""
    p = Path(path)
    suf = p.suffix.lower()
    if suf == ".3mf":
        import zipfile
        try:
            text_ = zipfile.ZipFile(p).read("Metadata/Slic3r_PE.config").decode("utf-8", "replace")
        except KeyError:
            raise ValueError(f"{p.name} has no PrusaSlicer config (Metadata/Slic3r_PE.config)")
        cfg = {m.group(1): m.group(2) for m in re.finditer(r"^; (\w+) = (.*?)\r?$", text_, re.M)}
        kind = "project"
    elif suf in (".gcode", ".bgcode"):
        cfg, kind = gcode_config(ascii_gcode(p), tail_bytes=4 << 20), "gcode"
    else:
        cfg = {}
        for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
            k, sep, v = ln.partition(" = ")
            if sep and not ln.startswith(("#", ";")):
                cfg[k.strip()] = v.strip()
        kind = "ini"
    if not cfg:
        raise ValueError(f"no PrusaSlicer config found in {p}")
    return cfg, kind


def to_ini_value(key, value, base_value):
    """(ini text, None) for a GUI-notation value ('on', 'Rear', '15%', '0.8', key[i] elements),
    or (None, reason) when it cannot be converted safely. base_value = the value in the base
    config (needed for per-extruder lists)."""
    m = re.fullmatch(r"(\w+)\[(\d+)\]", key)
    name, idx = (m.group(1), int(m.group(2))) if m else (key, None)
    _, e = manual_entry(name)
    if not e:
        return None, "not a PrusaSlicer setting"
    if base_value is None:
        return None, "not in the base config"
    t, v = e.get("type", ""), str(value).strip()
    if "\n" in v:
        return None, "multi-line field: kept from the base"
    if t in ("Bool", "Bools"):
        b = {"on": "1", "true": "1", "1": "1", "yes": "1", "off": "0", "false": "0", "0": "0", "no": "0"}.get(v.lower())
        if b is None:
            return None, f"not an on / off value: {v}"
        v = b
    elif t == "Enum":
        vals = e.get("values") or {}
        hit = next((k for k, lab in vals.items() if v.lower() in (k.lower(), str(lab).lower())), None)
        if hit is None:
            return None, f"not one of {', '.join(vals.values())}"
        return hit, None
    elif t.rstrip("s") in ("Float", "Int", "Percent", "FloatOrPercent"):
        v = dec_point(v)  # one value (also one element of a list): a decimal comma means the point
        if not _NUM.match(v):
            return None, f"not a number: {v}"
    else:
        return None, f"type {t} is not converted (only numbers, on / off and choices)"
    if t in _VECTOR_NUMERIC:
        # Per-extruder list: replace one element (default extruder 1), keep the others.
        parts = str(base_value).split(",")
        i = idx or 0
        if i >= len(parts):
            return None, f"extruder index {i} not in the base ({len(parts)} extruder(s))"
        parts[i] = v
        return ",".join(parts), None
    return v, None


def _same_value(a, b):
    """True if two config texts are equal, also numerically per list element ('0.70' = '0.7',
    '45' = '45.0'), so a GUI rounding is not reported as a change."""
    pa, pb = str(a).split(","), str(b).split(",")
    if len(pa) != len(pb):
        return False
    for x, y in zip(pa, pb):
        x, y = x.strip(), y.strip()
        if x == y:
            continue
        if _NUM.match(x) and _NUM.match(y) and x.endswith("%") == y.endswith("%") \
                and abs(float(x.rstrip("%")) - float(y.rstrip("%"))) < 1e-9:
            continue
        return False
    return True


def _safe_name(name):
    """File-system safe profile name (same rule as snapshots)."""
    return re.sub(r"[^\w\-. ]", "_", str(name)).strip() or "profile"


def selected_presets(base_dir=None):
    """{printer, filament, print: name} of the presets selected in PrusaSlicer ([presets] in PrusaSlicer.ini)."""
    base = Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    ini = base / "PrusaSlicer.ini"
    if not ini.exists():
        raise FileNotFoundError(f"PrusaSlicer.ini not found in {base}")
    names, sec = {}, None
    for ln in ini.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.startswith("["):
            sec = ln.strip()
        elif sec == "[presets]":
            k, sep, v = ln.partition("=")
            if sep and k.strip() in PRESET_KINDS and v.strip():
                names[k.strip()] = v.strip()
    missing = [k for k in PRESET_KINDS if k not in names]
    if missing:
        raise ValueError(f"no {' / '.join(missing)} preset selected in PrusaSlicer.ini")
    return names


def preset_files(kind, name, base_dir):
    """Files a preset is read from: the user's <kind>/<name>.ini, else all vendor bundles."""
    user = Path(base_dir) / kind / f"{name}.ini"
    return [user] if user.exists() else sorted((Path(base_dir) / "vendor").glob("*.ini"))


def full_preset(kind, name, base_dir):
    """(all settings, 'user' / 'system') of a print / filament / printer preset: a user preset (its .ini
    holds the full config) or a system preset of the vendor bundles with its parents resolved (_resolve)."""
    files = preset_files(kind, name, base_dir)
    if len(files) == 1 and files[0].parent.name == kind:
        cfg = {}
        for ln in files[0].read_text(encoding="utf-8", errors="replace").splitlines():
            k, sep, v = ln.partition(" =")
            if sep and not ln.startswith("#"):
                cfg[k.strip()] = v[1:] if v.startswith(" ") else v
        return cfg, "user"
    secs = {}
    for f in files:
        cur = None
        with open(f, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                if ln.startswith("["):
                    hit = re.match(r"\[" + kind + r":(.+)\]\s*$", ln)
                    cur = secs.setdefault(hit.group(1), {}) if hit and hit.group(1) not in secs else None
                elif cur is not None and not ln.startswith(("#", ";")):
                    k, sep, v = ln.rstrip("\r\n").partition("=")
                    if sep:
                        cur[k.strip()] = v.strip()
    if name not in secs or name.startswith("*"):
        raise ValueError(f"{kind} preset not found in PrusaSlicer's folder: {name}")
    return _resolve(name, secs, {}), "system"


def selected_config(base_dir=None, complete=True, filament=None, out=None):
    """Path of one .ini (SELECTED_FILE) with the settings of the printer, filament and print preset that are
    selected in PrusaSlicer, read from its own folder (#50): user presets from <kind>/<name>.ini, system
    presets from the vendor bundles with their parents. complete=True lets PrusaSlicer's CLI load and save
    the file once (headless, temporary data folder), which fills in every setting the presets leave at its
    default. The file is written again only when the selection or one of the preset files changed. Saved
    presets only: a change that is not saved in the open project is not in it. filament = another filament
    preset than the selected one, out = another file (a preset-first calibration uses both)."""
    import hashlib
    base = Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    names = selected_presets(base)
    if filament:
        names["filament"] = filament
    target = Path(out) if out else SELECTED_FILE
    seen = sorted({(str(f), int(f.stat().st_mtime), f.stat().st_size) for kind in PRESET_KINDS for f in preset_files(kind, names[kind], base)})
    stamp = hashlib.sha1(json.dumps([names, seen, bool(complete)], sort_keys=True).encode()).hexdigest()[:16]
    mark = f"# presets: {stamp}"
    if target.exists():
        with open(target, encoding="utf-8", errors="replace") as fh:
            if mark in [fh.readline().strip() for _ in range(3)]:
                return target
    merged, sources = {}, []
    for kind in PRESET_KINDS:
        cfg, src = full_preset(kind, names[kind], base)
        merged.update({k: v for k, v in cfg.items() if k not in ("inherits", "alias", "renamed_from") and not k.startswith("compatible_")})
        sources.append(f"{kind} = {names[kind]} ({src})")
    for kind in PRESET_KINDS:
        merged[f"{kind}_settings_id"] = names[kind]
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text("\n".join(f"{k} = {merged[k]}" for k in sorted(merged)) + "\n", encoding="utf-8")
    done = "not completed (presets only)"
    exe = find_prusaslicer_console() if complete else None
    if exe:
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            back = Path(td) / "full.ini"
            try:
                p = subprocess.run([exe, "--datadir", str(Path(td) / "data"), "--load", str(tmp), "--save", str(back)],
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=90,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                if p.returncode == 0 and back.exists():
                    merged = {**read_config_file(back)[0], **{f"{kind}_settings_id": names[kind] for kind in PRESET_KINDS}}
                    done = f"completed by {Path(exe).name}"
            except (subprocess.TimeoutExpired, OSError, ValueError):
                pass  # the presets' own values are enough to slice; PrusaSlicer fills in the defaults
    head = [f"# generated by SliceMate-mcp {VERSION} on {time.strftime('%Y-%m-%d %H:%M:%S')}: presets selected in PrusaSlicer, {done}",
            mark, "# " + "; ".join(sources)]
    tmp.write_text("\n".join(head + [f"{k} = {merged[k]}" for k in sorted(merged)]) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    return target


def default_config():
    """Settings the headless tools start from when no config is named: the presets selected in PrusaSlicer
    (selected_config, CONFIG_FROM_PRESETS). When they cannot be read, the newest export as before 2.7.1;
    every result names the file it used ('config' / 'base')."""
    if CONFIG_FROM_PRESETS:
        try:
            return selected_config()
        except Exception:
            pass  # no PrusaSlicer folder, nothing selected, preset missing: fall back
    return latest_gcode()


def ini_profile(name, base=None, overrides=None, snapshot=None, validate=True, out_dir=None):
    """Write profiles/<name>.ini: the complete config of base (file path; None = the presets selected
    in PrusaSlicer, see default_config)
    plus a snapshot's values and then overrides ({key: GUI value}), converted to ini notation.
    validate=True lets PrusaSlicer's own CLI read the file back (headless, temporary data dir).
    Never touches PrusaSlicer's presets or the running window."""
    src = Path(base) if base else default_config()
    cfg, kind = read_config_file(src)
    out = dict(cfg)
    changed, skipped = [], []

    def apply(k, v, origin):
        """Convert one value and record the change or the reason it was skipped."""
        bk = re.sub(r"\[\d+\]$", "", k)
        new, why = to_ini_value(k, v, out.get(bk))
        if new is None:
            skipped.append({"key": k, "value": v, "from": origin, "reason": why})
        elif not _same_value(new, out.get(bk)):
            changed.append({"key": bk, "base": cfg.get(bk), "new": new, "from": origin})
            out[bk] = new
    if snapshot:
        snap = Slicer.snapshot_load(snapshot)
        for k, rec in sorted(snap.get("values", {}).items()):
            if rec.get("multiline"):
                continue  # G-code / notes: the base keeps PrusaSlicer's exact text
            apply(k, rec.get("value"), f"snapshot {snapshot}")
    for k, v in (overrides or {}).items():
        apply(k, v, "overrides")
    # A text field the snapshot shows unchanged is not worth reporting as skipped.
    skipped = [s for s in skipped if not (s["from"].startswith("snapshot") and
                                          str(s["value"]).strip() == str(cfg.get(s["key"], "")).strip())]
    d = Path(out_dir) if out_dir else PROFILE_DIR
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{_safe_name(name)}.ini"
    head = [f"# generated by SliceMate-mcp {VERSION} on {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"# base: {src} ({kind}, {len(cfg)} keys)" + (f", snapshot: {snapshot}" if snapshot else "")
            + (f", overrides: {len(overrides)}" if overrides else ""),
            "# load in PrusaSlicer: File > Import > Import Config (or prusa-slicer --load <file>)"]
    tmp = path.with_suffix(".tmp")
    # Sorted 'key = value' lines like PrusaSlicer's own .ini files; atomic replace.
    tmp.write_text("\n".join(head + [f"{k} = {out[k]}" for k in sorted(out)]) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    res = {"ok": True, "file": str(path), "base": str(src), "base_kind": kind, "keys": len(out),
           "changed": changed, "skipped": skipped,
           "note": "Load it in PrusaSlicer yourself (File > Import > Import Config): that replaces the "
                   "current settings with modified presets; the MCP never loads it."}
    if validate:
        res["validation"] = validate_ini(path, {c["key"]: c["new"] for c in changed})
        res["ok"] = res["validation"].get("ok", False) or res["validation"].get("skipped", False)
    return res


def find_prusaslicer_console():
    """prusa-slicer-console.exe next to the GUI executable (the CLI variant), or None."""
    gui = find_prusaslicer_exe()
    c = Path(gui).with_name("prusa-slicer-console.exe") if gui else None
    return str(c) if c and c.exists() else None


def validate_ini(path, expect=None, timeout=90):
    """Let PrusaSlicer's CLI load the .ini and save it again (--load / --save, headless,
    --datadir in a temporary folder so no user setting or preset is read or written). ok = it
    loaded, and every expected {key: value} came back the same."""
    import subprocess
    import tempfile
    exe = find_prusaslicer_console()
    if not exe:
        return {"ok": False, "skipped": True, "reason": "prusa-slicer-console.exe not found: not validated"}
    with tempfile.TemporaryDirectory() as td:
        back = Path(td) / "readback.ini"
        try:
            p = subprocess.run([exe, "--datadir", str(Path(td) / "data"), "--load", str(path), "--save", str(back)],
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"PrusaSlicer CLI did not finish within {timeout} s"}
        msg = (p.stderr or p.stdout or b"").decode("utf-8", "replace").strip()[-400:]
        if p.returncode != 0 or not back.exists():
            return {"ok": False, "exit_code": p.returncode, "error": "PrusaSlicer could not load the file", "output": msg}
        cfg, _ = read_config_file(back)
        diff = {k: {"written": v, "read_back": cfg.get(k)} for k, v in (expect or {}).items() if cfg.get(k) != v}
        return {"ok": not diff, "loaded_keys": len(cfg), "checked": len(expect or {}), "differences": diff,
                "by": Path(exe).name}


def profile_list():
    """Generated .ini files in profiles/, newest first."""
    if not PROFILE_DIR.exists():
        return []
    fs = sorted(PROFILE_DIR.glob("*.ini"), key=lambda p: -p.stat().st_mtime)
    return [{"name": p.stem, "file": str(p), "kb": round(p.stat().st_size / 1024, 1),
             "modified": time.strftime("%Y-%m-%d %H:%M", time.localtime(p.stat().st_mtime))} for p in fs]


# =============================================================================================
# Slicing files without the GUI (#25): PrusaSlicer's own CLI, isolated from the user's setup
# =============================================================================================
# prusa-slicer-console.exe slices an STL / 3MF / OBJ / STEP with a complete config (.ini built by
# ini_profile from an export, a project or an .ini, plus changes). Isolation, why each part:
#   --datadir <temp>      no user preset, no PrusaSlicer.ini is read or written, and the GUI's
#                         'single instance' setting cannot hand the job to the running PrusaSlicer
#   post_process = (empty) a profile may name scripts that run after export: never run them here
#   binary_gcode = 0      the CLI would write binary G-code when the printer supports it; the MCP's
#                         G-code tools read ASCII only
# Output goes to slices/ (new unique name, never overwritten); the user's project is not touched.


def verify_config(cfg, expected):
    """Compare the config block of a produced G-code with what was asked for (#37). cfg = {key:
    value} from gcode_config; expected = {key: ini value}. Returns ok, checked, matched, mismatches
    [{key, expected, actual}] and missing (keys not in the block, e.g. a binary G-code)."""
    def unq(v):
        """Text values may be quoted in one place and not in the other."""
        v = str(v).strip()
        return v[1:-1] if len(v) >= 2 and v[0] == v[-1] == '"' else v
    matched, bad, missing = [], [], []
    for k, want in expected.items():
        if k not in cfg:
            missing.append(k)
        elif _same_value(unq(cfg[k]), unq(want)):
            matched.append(k)
        else:
            bad.append({"key": k, "expected": want, "actual": cfg[k]})
    return {"ok": not bad and not missing, "checked": len(expected), "matched": matched,
            "mismatches": bad, "missing": missing}


def verify_slice(gcode, changed, forced=None, extra=None):
    """verify_config for a CLI slice: the converted changes ([{key, new}] as ini_profile returns
    them), the forced values and extra expectations; also checks that the file is ASCII. Why: the
    CLI may silently drop or clamp a value (an unknown or out-of-range key), and a slice that does
    not contain what was asked for must not reach the printer unnoticed."""
    expected = {c["key"]: c["new"] for c in changed or []}
    expected.update(forced or {})
    expected.update(extra or {})
    try:
        ascii_gcode(Path(gcode))
    except ValueError:
        return {"ok": False, "checked": len(expected), "matched": [], "mismatches": [],
                "missing": list(expected), "error": "binary G-code: its config cannot be checked"}
    return verify_config(gcode_config(gcode), expected)


def gcode_verify(file=None, expected=None):
    """Does a G-code (newest export by default) contain these settings? expected = {key: value}
    in GUI notation as for set_settings ('on', 'Rear', '15%', 'temperature[0]'); converted with the
    file's own config as base. Read only."""
    src = Path(file) if file else latest_gcode()
    if not src.exists():
        raise FileNotFoundError(f"file not found: {src}")
    if not expected:
        raise ValueError("expected settings missing, e.g. {\"fill_density\": \"20%\"}")
    try:
        ascii_gcode(src)
    except ValueError:
        return {"ok": False, "file": str(src), "error": "binary G-code: export ASCII to check its settings"}
    cfg = gcode_config(src)
    if not cfg:
        return {"ok": False, "file": str(src), "error": "no PrusaSlicer config block in this file"}
    want, skipped = {}, []
    for k, v in expected.items():
        bk = re.sub(r"\[\d+\]$", "", k)
        ini, why = to_ini_value(k, v, cfg.get(bk))
        if ini is None:
            skipped.append({"key": k, "value": v, "reason": why})
        else:
            want[bk] = ini
    r = verify_config(cfg, want)
    r.update(file=str(src), generated_by=next((ln for ln in _head_lines(src) if "generated by" in ln), None))
    if skipped:
        r["skipped"] = skipped
        r["ok"] = False
    return r


def _head_lines(path, n=3):
    """First n lines of a text file (the 'generated by PrusaSlicer' line)."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        return [fh.readline().strip() for _ in range(n)]


def _force_ini(path, forced):
    """Set raw ini values in a generated .ini (replace the line or append it)."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    seen = set()
    for i, ln in enumerate(lines):
        k = ln.partition(" = ")[0].strip()
        if k in forced and not ln.startswith("#"):
            lines[i] = f"{k} = {forced[k]}"  # 'post_process = ' (empty), as PrusaSlicer writes it
            seen.add(k)
    lines += [f"{k} = {v}" for k, v in forced.items() if k not in seen]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def slice_command(exe, datadir, ini, model, out, copies=1, scale=None, rotate_z=None, dont_arrange=False):
    """Argument list for prusa-slicer-console (no shell). copies > 1 = --duplicate (PrusaSlicer
    arranges them); scale = factor or 'n%'; rotate_z = degrees around Z; dont_arrange = keep the
    positions of a prepared plate (plate_build)."""
    cmd = [exe, "--datadir", str(datadir), "--load", str(ini), "--export-gcode", "--output", str(out), "--loglevel", "1"]
    if dont_arrange:
        cmd.append("--dont-arrange")
    if copies and int(copies) > 1:
        cmd += ["--duplicate", str(int(copies))]
    if scale not in (None, "", 1, "1", "100%"):
        cmd += ["--scale", str(scale)]
    if rotate_z not in (None, 0, "0"):
        cmd += ["--rotate", str(to_float(rotate_z, "rotate_z"))]
    return cmd + [str(model)]


def _slice_finish(job):
    """Collect the result of a finished CLI run (output file, estimates, log tail), clean up."""
    import shutil
    rec = SLICE_JOBS[job]
    p = rec.pop("_proc")
    rec["exit_code"] = p.returncode
    rec["seconds"] = round(time.time() - rec["_t0"], 1)
    try:
        log = Path(rec["_log"]).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        log = ""
    out = Path(rec["output"])
    if p.returncode == 0 and out.exists():
        rec.update(state="done", ok=True, size_mb=round(out.stat().st_size / 1e6, 2),
                   estimates=gcode_estimates(out))
        # #37: the produced G-code must contain every converted change and the forced values.
        v = verify_slice(out, rec.get("changed"), rec.get("forced"), rec.get("_expect"))
        rec["verified"] = v
        if not v["ok"]:
            rec.update(ok=False, error="the G-code does not contain every requested value (see verified); "
                                       "do not print it before checking")
    else:
        rec.update(state="failed", ok=False, error="PrusaSlicer CLI failed", log=log[-800:])
    shutil.rmtree(rec.pop("_tmp"), ignore_errors=True)  # temp ini + data dir of this run
    for k in [k for k in rec if k.startswith("_")]:
        rec.pop(k)
    return rec


def slice_status(job=None):
    """State of CLI slicing jobs (running / done / failed); finished ones are completed here."""
    for j, rec in list(SLICE_JOBS.items()):
        if rec.get("state") == "running" and rec["_proc"].poll() is not None:
            _slice_finish(j)
    jobs = [{"job": j, **{k: v for k, v in r.items() if not k.startswith("_")}} for j, r in SLICE_JOBS.items()
            if job in (None, j)]
    return {"ok": True, "jobs": jobs[::-1]}


def slice_file(model, config=None, overrides=None, copies=1, scale=None, rotate_z=None, out=None, wait_s=100,
               dont_arrange=False, expect=None):
    """Slice a model file headless with PrusaSlicer's CLI. config = .gcode export / .3mf / .ini / a
    profiles/ name (None: the model itself if it is a .3mf, else the newest export); overrides in
    GUI notation as in ini_profile. Waits up to wait_s; longer runs continue in the background
    (slice_file_status). Writes only slices/<name>.gcode. The result is verified against the
    request (#37: 'verified'); expect = more {key: ini value} to check (plate_build)."""
    import subprocess
    import tempfile
    exe = find_prusaslicer_console()
    if not exe:
        raise FileNotFoundError("prusa-slicer-console.exe not found (it is installed with PrusaSlicer)")
    mp = Path(model)
    if not mp.exists():
        raise FileNotFoundError(f"model not found: {mp}")
    if mp.suffix.lower() not in SLICE_MODELS:
        raise ValueError(f"not a model file ({', '.join(SLICE_MODELS)}): {mp.name}")
    if config is None:
        base = mp if mp.suffix.lower() == ".3mf" else default_config()
    elif not Path(config).exists() and (PROFILE_DIR / f"{_safe_name(config)}.ini").exists():
        base = PROFILE_DIR / f"{_safe_name(config)}.ini"
    else:
        base = Path(config)
    if out:
        dest = Path(out)
        if dest.suffix.lower() != ".gcode" or dest.exists():
            raise ValueError("out must be a new .gcode file (existing files are never overwritten)")
    else:
        SLICE_DIR.mkdir(exist_ok=True)
        dest = SLICE_DIR / f"{_safe_name(mp.stem)}_{time.strftime('%Y%m%d_%H%M%S')}.gcode"
    tmp = tempfile.mkdtemp(prefix="mcp_slice_")
    prof = ini_profile("slice", str(base), overrides, validate=False, out_dir=tmp)
    _force_ini(prof["file"], SLICE_FORCED)
    cmd = slice_command(exe, Path(tmp) / "data", prof["file"], mp, dest, copies, scale, rotate_z, dont_arrange)
    log = Path(tmp) / "cli.log"
    with open(log, "w", encoding="utf-8") as lf:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    job = f"{mp.stem}-{int(time.time() * 1000) % 10 ** 8}"
    SLICE_JOBS[job] = {"state": "running", "model": str(mp), "config": str(base), "output": str(dest),
                       "changed": prof["changed"], "skipped": prof["skipped"], "forced": SLICE_FORCED,
                       "started": time.strftime("%H:%M:%S"), "_proc": proc, "_t0": time.time(), "_tmp": tmp,
                       "_log": str(log), "_expect": expect}
    try:
        proc.wait(timeout=max(1, wait_s))
    except subprocess.TimeoutExpired:
        return {"ok": True, "job": job, "state": "running",
                "note": f"still slicing after {wait_s} s: ask slice_file_status later", "output": str(dest)}
    return {"job": job, **_slice_finish(job)}


# =============================================================================================
# Printability check (#39): thin walls and small features from the mesh (pure Python)
# =============================================================================================
# Method: the mesh is cut at sampled heights; each cut is turned into scanline intervals (rows
# every RES mm, exact x crossings, even-odd rule, so no polygon assembly is needed). A morphological
# opening with a disk of radius thr / 2 (erosion, then dilation, row by row on intervals: row dy is
# shrunk / grown by sqrt(r^2 - dy^2)) keeps everything at least thr wide; what the opening removes is
# thinner than thr. Corner residues of a right angle are tiny (0.21 r^2) and filtered by area; sharp
# tips remain and are real. Thresholds: thinner than the nozzle = may be dropped or printed too wide
# (high), thinner than 2 x nozzle = one line per side or less, weak (medium). Small islands (cut area
# below 2 x nozzle squared x 4) are reported as small features. Rules of thumb in the spirit of
# PrusaSlicer's Arachne wall generator (min_bead_width 85 % of the nozzle), not PrusaSlicer's own check.


def cut_segments(tris, z):
    """Segments [(x0, y0, x1, y1)] where the plane Z = z cuts the triangles (closed mesh assumed)."""
    out = []
    for t in tris:
        above = [p[2] > z for p in t]
        if all(above) or not any(above):
            continue
        pts = []
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if (a[2] > z) != (b[2] > z):
                k = (z - a[2]) / (b[2] - a[2])
                pts.append((a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1])))
        if len(pts) == 2:
            out.append((pts[0][0], pts[0][1], pts[1][0], pts[1][1]))
    return out


def scan_rows(segs, y0, res, n_rows):
    """Inside intervals per row: rows[k] = [(xa, xb), ...] at y = y0 + (k + 0.5) * res (even-odd)."""
    cross = [[] for _ in range(n_rows)]
    for x0, ya, x1, yb in segs:
        if ya == yb:
            continue
        if ya > yb:
            x0, ya, x1, yb = x1, yb, x0, ya
        # Rows whose centre line y0 + (k + 0.5) * res lies between the segment's ends: each gets one
        # crossing x. Horizontal segments never cross a row centre and are skipped above.
        k0 = max(0, math.ceil((ya - y0) / res - 0.5))
        k1 = min(n_rows - 1, math.ceil((yb - y0) / res - 0.5) - 1)
        for k in range(k0, k1 + 1):
            y = y0 + (k + 0.5) * res
            cross[k].append(x0 + (y - ya) * (x1 - x0) / (yb - ya))
    rows = []
    for c in cross:
        c.sort()
        rows.append([(c[i], c[i + 1]) for i in range(0, len(c) - 1, 2) if c[i + 1] > c[i]])
    return rows


def _merge(iv):
    """Union of intervals, sorted and joined where they touch."""
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def _intersect(p, q):
    """Intersection of two sorted interval lists."""
    out, i, j = [], 0, 0
    while i < len(p) and j < len(q):
        a, b = max(p[i][0], q[j][0]), min(p[i][1], q[j][1])
        if a < b:
            out.append((a, b))
        if p[i][1] < q[j][1]:
            i += 1
        else:
            j += 1
    return out


def _subtract(p, q):
    """p minus q (sorted interval lists)."""
    out = []
    for a, b in p:
        cur = a
        for c, d in q:
            if d <= cur or c >= b:
                continue
            if c > cur:
                out.append((cur, c))
            cur = max(cur, d)
        if cur < b:
            out.append((cur, b))
    return out


def disk_open(rows, r, res):
    """Morphological opening of row intervals with a disk of radius r mm (erosion, then dilation)."""
    n, k = len(rows), int(r / res)
    # reach[d] = half width of the disk at a row offset d: erosion shrinks each interval of row
    # y + d by it and intersects all rows; dilation grows them back. Together: an opening.
    reach = [math.sqrt(max(0.0, r * r - (d * res) ** 2)) for d in range(k + 1)]
    ero = []
    for y in range(n):
        cur = None
        for d in range(-k, k + 1):
            yy = y + d
            if not 0 <= yy < n:
                cur = []
                break
            s = reach[abs(d)]
            shr = [(a + s, b - s) for a, b in rows[yy] if b - a > 2 * s]
            cur = shr if cur is None else _intersect(cur, shr)
            if not cur:
                break
        ero.append(cur or [])
    out = [[] for _ in range(n)]
    for y, iv in enumerate(ero):
        if not iv:
            continue
        for d in range(-k, k + 1):
            yy = y + d
            if 0 <= yy < n:
                s = reach[abs(d)]
                out[yy].extend((a - s, b + s) for a, b in iv)
    return [_merge(o) for o in out]


def row_regions(rows, y0, res):
    """Connected regions of row intervals (overlapping in x between neighbouring rows):
    [{area_mm2, box [x0, y0, x1, y1], cx, cy}]."""
    parent = {}

    def find(a):
        """Union-find root with path halving."""
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    prev = []
    for y, iv in enumerate(rows):
        cur = []
        for i, (a, b) in enumerate(iv):
            node = (y, i)
            parent[node] = node
            for (pa, pb), pn in prev:
                if pa < b and a < pb:
                    parent[find(node)] = find(pn)
            cur.append(((a, b), node))
        prev = cur
    reg = {}
    for y, iv in enumerate(rows):
        yc = y0 + (y + 0.5) * res
        for i, (a, b) in enumerate(iv):
            r = reg.setdefault(find((y, i)), {"area": 0.0, "x0": a, "x1": b, "y0": yc, "y1": yc, "sx": 0.0, "sy": 0.0})
            w = (b - a) * res
            r["area"] += w
            r["sx"] += (a + b) / 2 * w
            r["sy"] += yc * w
            r["x0"], r["x1"] = min(r["x0"], a), max(r["x1"], b)
            r["y0"], r["y1"] = min(r["y0"], yc), max(r["y1"], yc)
    return [{"area_mm2": r["area"], "box": [r["x0"], r["y0"] - res / 2, r["x1"], r["y1"] + res / 2],
             "cx": r["sx"] / r["area"], "cy": r["sy"] / r["area"]} for r in reg.values() if r["area"] > 0]


def thin_regions_at(tris, z, nozzle, res=PRINT_RES):
    """Findings of one cut: thin regions (severity high < nozzle, medium < 2 x nozzle) and small
    islands, each with area, box and centre in mm."""
    segs = cut_segments(tris, z)
    if not segs:
        return []
    ys = [s[1] for s in segs] + [s[3] for s in segs]
    y0, y1 = min(ys) - 2 * nozzle, max(ys) + 2 * nozzle
    res = max(res, (y1 - y0) / THIN_MAX_ROWS)
    n = int((y1 - y0) / res) + 1
    rows = scan_rows(segs, y0, res, n)
    out, seen = [], [[] for _ in range(n)]
    # Two passes: thinner than the nozzle (high), then thinner than 2 x nozzle (medium). What the
    # first pass already reported is subtracted ('seen') so a place is not reported twice.
    for sev, thr in (("high", nozzle), ("medium", 2 * nozzle)):
        r = thr / 2
        rest = [_subtract(_subtract(a, b), s) for a, b, s in zip(rows, disk_open(rows, r, res), seen)]
        for g in row_regions(rest, y0, res):
            bx = g["box"]
            # Right-angle corner residues are about 0.21 r^2: keep regions clearly above that.
            if g["area_mm2"] >= 0.6 * r * r and max(bx[2] - bx[0], bx[3] - bx[1]) >= r:
                out.append({"kind": "thin wall", "severity": sev, "thinner_than_mm": round(thr, 2), **g})
        seen = [_merge(s + x) for s, x in zip(seen, rest)]  # a high region is not reported again as medium
    small = 4 * (2 * nozzle) ** 2
    for g in row_regions(rows, y0, res):
        if g["area_mm2"] < small:
            out.append({"kind": "small island", "severity": "medium", "thinner_than_mm": None, **g})
    for f in out:
        f.update(z=round(z, 2), area_mm2=round(f["area_mm2"], 2), box=[round(v, 1) for v in f["box"]],
                 cx=round(f["cx"], 1), cy=round(f["cy"], 1))
    return out


def hull_2d(points):
    """Convex outline (counter-clockwise) of 2D points; fewer than 3 different points come back as they are."""
    pts = sorted({(round(x, 3), round(y, 3)) for x, y in points})
    if len(pts) < 3:
        return pts

    def half(seq):
        """One side of the outline (monotone chain)."""
        out = []
        for p in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out
    lower, upper = half(pts), half(pts[::-1])
    return lower[:-1] + upper[:-1]


def stand_check(tris, bed_eps=0.05):
    """How safely a closed mesh stands on the bed (#47), from geometry alone: the exact centre of mass
    (signed tetrahedra), the outline of everything that touches the bed (convex outline of the vertices
    within bed_eps of the lowest point) and the lean angle: how far the part can tilt before its centre
    of mass leaves that outline. Below STAND_HIGH_DEG / STAND_MEDIUM_DEG a finding is reported. Bed
    adhesion and the forces of the nozzle are not part of it. None for an empty or open mesh."""
    if not tris:
        return None
    vol = cx = cy = cz = 0.0
    for a, b, c in tris:
        v6 = (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]))
        vol += v6
        cx += v6 * (a[0] + b[0] + c[0])
        cy += v6 * (a[1] + b[1] + c[1])
        cz += v6 * (a[2] + b[2] + c[2])
    if abs(vol) < 1e-6:
        return None
    cx, cy, cz = cx / (4 * vol), cy / (4 * vol), cz / (4 * vol)
    zmin = min(p[2] for t in tris for p in t)
    zmax = max(p[2] for t in tris for p in t)
    foot = hull_2d([(p[0], p[1]) for t in tris for p in t if p[2] <= zmin + bed_eps])
    height = cz - zmin
    out = {"centre_height_mm": round(height, 1), "height_mm": round(zmax - zmin, 1)}
    if len(foot) < 3:
        out.update(margin_mm=0.0, lean_deg=0.0, severity="high",
                   advice="touches the bed only in a point or a line: turn a flat face down, or print with supports and a brim")
        return out
    # Smallest distance from the centre of mass (seen from above) to an edge of the contact outline;
    # negative = the centre lies outside, the part would not stand by itself.
    margin = None
    for i, p in enumerate(foot):
        q = foot[(i + 1) % len(foot)]
        ln = math.hypot(q[0] - p[0], q[1] - p[1])
        if ln < 1e-9:
            continue
        dist = ((q[0] - p[0]) * (cy - p[1]) - (q[1] - p[1]) * (cx - p[0])) / ln
        margin = dist if margin is None else min(margin, dist)
    margin = margin or 0.0
    lean = math.degrees(math.atan2(margin, max(height, 1e-6))) if margin > 0 else 0.0
    xs, ys = [p[0] for p in foot], [p[1] for p in foot]
    out.update(margin_mm=round(margin, 1), lean_deg=round(lean, 1), contact_mm=[round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)])
    if margin <= 0:
        out.update(severity="high", advice="the centre of mass is outside the contact area: the part would fall over by itself; "
                                           "turn it, or it needs supports under the overhanging side")
    elif lean < STAND_HIGH_DEG:
        out.update(severity="high", advice=f"tall and narrow (it tips at {lean:.0f} degrees): add a brim, print it lying down, or slow down the upper part")
    elif lean < STAND_MEDIUM_DEG:
        out.update(severity="medium", advice=f"rather narrow for its height (it tips at {lean:.0f} degrees): a brim makes it safer")
    else:
        out["severity"] = None
    return out


def printability_check(objects, nozzle=0.4, step=None):
    """Thin walls and small features of meshes: objects = [{name, triangles}] (world mm). Cuts every
    `step` mm (default: height / 50, at least 0.5 mm, first cut 0.1 mm above the bed); findings of
    neighbouring cuts at the same place are merged into one with a Z range."""
    t0 = time.time()
    res_out = []
    for idx, o in enumerate(objects):
        tris = o["triangles"]
        if not tris:
            continue
        zmin = min(p[2] for t in tris for p in t)
        zmax = max(p[2] for t in tris for p in t)
        st = step or max(0.5, (zmax - zmin) / 50)
        zs, z = [], zmin + 0.1
        while z < zmax - 0.05:
            zs.append(z)
            z += st
        # Each triangle goes only to the cuts it spans (one pass), not every cut over all triangles.
        buckets = [[] for _ in zs]
        for t in tris:
            lo, hi = min(p[2] for p in t), max(p[2] for p in t)
            k0 = max(0, math.ceil((lo - zs[0]) / st)) if zs else 0
            for k in range(k0, len(zs)):
                if zs[k] > hi:
                    break
                buckets[k].append(t)
        merged = []
        for z, part in zip(zs, buckets):
            for f in thin_regions_at(part, z + 1e-4, nozzle):
                zf = f.pop("z")
                hit = next((m for m in merged if m["kind"] == f["kind"] and m["severity"] == f["severity"]
                            and m["z_to"] >= zf - st * 1.5 and abs(m["cx"] - f["cx"]) < 2 and abs(m["cy"] - f["cy"]) < 2), None)
                if hit:
                    hit.update(z_to=zf, cuts=hit["cuts"] + 1, area_mm2=max(hit["area_mm2"], f["area_mm2"]))
                else:
                    merged.append({**f, "z_from": zf, "z_to": zf, "cuts": 1})
        merged.sort(key=lambda m: (m["severity"] != "high", -m["cuts"] * m["area_mm2"]))
        res_out.append({"index": idx, "name": o.get("name"), "height_mm": round(zmax - zmin, 1), "cuts": len(zs),
                        "step_mm": round(st, 2), "findings": merged[:30], "findings_total": len(merged),
                        "summary": {s: sum(1 for m in merged if m["severity"] == s) for s in ("high", "medium")},
                        "stand": stand_check(tris)})
    return {"ok": True, "nozzle_mm": nozzle, "objects": res_out, "seconds": round(time.time() - t0, 1),
            "rules": {"high": f"thinner than the nozzle ({nozzle} mm): may be dropped or printed too wide",
                      "medium": f"thinner than 2 x nozzle ({2 * nozzle:g} mm): one line per side or less, weak; "
                                f"small island: cut area below {4 * (2 * nozzle) ** 2:g} mm2",
                      "stand": f"stand = how far the part can tilt before its centre of mass leaves the area that touches the bed: "
                               f"below {STAND_HIGH_DEG:g} degrees high, below {STAND_MEDIUM_DEG:g} medium (geometry only, bed adhesion not counted; "
                               f"not part of 'summary')"},
            "note": "MCP rule of thumb from mesh cuts (not PrusaSlicer's own check); a sharp tip or a thin fin "
                    "shows up as a thin wall. Check the place with gcode_layer_image after slicing."}


def printability(file=None, nozzle=None, step=None):
    """printability_check for a model file (.stl / .3mf) or, without file, the saved project of the
    open PrusaSlicer (read only, no GUI input). nozzle: from the file's / project's config, else the
    newest export, else 0.4 mm."""
    note = None
    if file:
        p = Path(file)
        if not p.exists():
            raise FileNotFoundError(f"file not found: {p}")
        objs = [{"name": n, "triangles": t} for n, t in load_models(p)]
    else:
        p, objs, note = Slicer(gui=False)._project_meshes()
    if nozzle is None:
        cfg = {}
        try:
            cfg = read_config_file(p)[0] if p.suffix.lower() == ".3mf" else {}
        except Exception:
            cfg = {}
        if not cfg.get("nozzle_diameter"):
            try:
                cfg = read_config_file(default_config())[0]
            except Exception:
                cfg = {}
        nozzle = cfg_num(cfg, "nozzle_diameter", 0.4) or 0.4
    r = printability_check(objs, to_float(nozzle, "nozzle"), to_float(step, "step") if step is not None else None)
    r["file"] = str(p)
    if note:
        r["warning"] = note
    return r


# =============================================================================================
# Plate builder (#33): several models and copies arranged on the bed, as a project 3MF
# =============================================================================================
# Why our own arranging: PrusaSlicer 2.9.7's CLI crashes (0xC0000005) on --merge whenever it
# arranges (tested 2026-11-28 with 2 and 3 inputs, with and without --load); with --dont-arrange
# it works but keeps every object where it is, and a CLI --export-3mf contains no config. So the
# MCP packs the instances itself (shelf packing by bounding box, PrusaSlicer's 6 mm default gap)
# and writes a real 3MF: one object per model, one build item per copy, the complete config in
# Metadata/Slic3r_PE.config. For G-code that 3MF goes to the CLI with --dont-arrange.


def read_stl(path):
    """Triangles [(p1, p2, p3)] of a binary or ASCII STL (pure Python)."""
    data = Path(path).read_bytes()
    if len(data) >= 84:
        n = struct.unpack_from("<I", data, 80)[0]
        if 84 + 50 * n == len(data):  # binary: 80-byte header, count, 50 bytes per facet
            out = []
            for i in range(n):
                v = struct.unpack_from("<12f", data, 84 + 50 * i)
                out.append((v[3:6], v[6:9], v[9:12]))
            return out
    vs = [tuple(float(x) for x in m.groups()) for m in
          re.finditer(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)]
    if not vs or len(vs) % 3:
        raise ValueError(f"not a readable STL: {Path(path).name}")
    return [tuple(vs[i:i + 3]) for i in range(0, len(vs), 3)]


def load_models(path):
    """[(name, triangles)] of an .stl (one model) or a .3mf (one model per build item)."""
    p = Path(path)
    if p.suffix.lower() == ".stl":
        return [(p.stem, read_stl(p))]
    if p.suffix.lower() == ".3mf":
        return [(f"{p.stem} {it['name']}" if it["name"] else p.stem, it["triangles"]) for it in read_3mf(p)]
    raise ValueError(f"plate models must be {' / '.join(PLATE_MODELS)}: {p.name}")


def bed_rect(cfg):
    """(xmin, ymin, xmax, ymax) of the printable bed from bed_shape ('0x0,250x0,250x220,0x220')."""
    try:
        pts = [tuple(float(c) for c in p.split("x")) for p in cfg.get("bed_shape", "").split(",")]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)
    except (ValueError, IndexError):
        return 0.0, 0.0, 250.0, 220.0  # CORE One size as a last resort


def arrange_shelf(sizes, bed, spacing=6.0, margin=2.0):
    """Bed positions (lower-left corner of each bounding box) for [(width, depth)] in input order:
    rows filled left to right, deepest items first, the whole block centred on the bed, at least
    margin mm from the bed edge (an object touching the edge counts as outside in PrusaSlicer).
    Raises ValueError when the items do not fit."""
    x0, y0, x1, y1 = bed[0] + margin, bed[1] + margin, bed[2] - margin, bed[3] - margin
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0]))
    pos, x, y, row_d, rows_w = {}, 0.0, 0.0, 0.0, 0.0
    for i in order:
        w, d = sizes[i]
        if w > x1 - x0 or d > y1 - y0:
            raise ValueError(f"item {i + 1} ({w:.0f} x {d:.0f} mm) is larger than the bed")
        if x > 0 and x + w > x1 - x0:  # next row
            y += row_d + spacing
            x, row_d = 0.0, 0.0
        pos[i] = (x, y)
        x += w + spacing
        row_d = max(row_d, d)
        rows_w = max(rows_w, x - spacing)
    total_d = y + row_d
    if total_d > y1 - y0:
        raise ValueError(f"the items do not fit on the bed ({total_d:.0f} mm deep, bed {y1 - y0:.0f} mm): "
                         "fewer copies or a smaller spacing")
    # Centre the block: PrusaSlicer's own arrange also keeps the group in the middle of the bed.
    ox, oy = x0 + (x1 - x0 - rows_w) / 2, y0 + (y1 - y0 - total_d) / 2
    return [(pos[i][0] + ox, pos[i][1] + oy) for i in range(len(sizes))]


def write_plate_3mf(path, objects, items, config):
    """3MF with objects [(name, triangles at the origin)], build items [(object index, tx, ty)]
    and the complete config ({key: value}) as Metadata/Slic3r_PE.config ('; key = value')."""
    import zipfile
    from xml.sax.saxutils import quoteattr
    parts = [f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="{CORE_NS}">',
             f' <metadata name="Application">SliceMate-mcp {VERSION}</metadata>', " <resources>"]
    for oid, (name, tris) in enumerate(objects, 1):
        index, verts, faces = {}, [], []
        for t in tris:
            f = []
            for p in t:
                k = (round(p[0], 5), round(p[1], 5), round(p[2], 5))  # shared vertices once
                if k not in index:
                    index[k] = len(verts)
                    verts.append(k)
                f.append(index[k])
            faces.append(f)
        parts.append(f'  <object id="{oid}" name={quoteattr(name)} type="model"><mesh><vertices>')
        parts += [f'<vertex x="{x:g}" y="{y:g}" z="{z:g}"/>' for x, y, z in verts]
        parts.append("</vertices><triangles>")
        parts += [f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in faces]
        parts.append("</triangles></mesh></object>")
    parts.append(" </resources>\n <build>")
    parts += [f'  <item objectid="{o + 1}" transform="1 0 0 0 1 0 0 0 1 {tx:.4f} {ty:.4f} 0" printable="1"/>'
              for o, tx, ty in items]
    parts.append(" </build>\n</model>\n")
    cfg_txt = f"; generated by SliceMate-mcp {VERSION}\n" + "".join(f"; {k} = {config[k]}\n" for k in sorted(config))
    ctypes_xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
                  'content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
                  'relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing'
                  '-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            'relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/'
            '3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    tmp = Path(str(path) + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ctypes_xml)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", "\n".join(parts))
        z.writestr("Metadata/Slic3r_PE.config", cfg_txt)
    os.replace(tmp, path)


def plate_build(models, config=None, overrides=None, spacing=6.0, name=None, export="3mf", wait_s=100, out_dir=None):
    """Arrange several models (+ copies) on the bed and write slices/<name>.3mf with the complete
    config (export='3mf'), or also slice it headless (export='gcode', see slice_file). models =
    ["a.stl", {"file": "b.stl", "copies": 3}, ...]; config / overrides as in slice_file."""
    import tempfile
    if export not in ("3mf", "gcode"):
        raise ValueError("export must be '3mf' or 'gcode'")
    entries = [{"file": m_, "copies": 1} if isinstance(m_, str) else dict(m_) for m_ in models or []]
    if not entries:
        raise ValueError("no models given")
    objects, inst, summary = [], [], []
    for e in entries:
        p = Path(e["file"])
        if not p.exists():
            raise FileNotFoundError(f"model not found: {p}")
        n = int(e.get("copies", 1))
        if not 1 <= n <= 100:
            raise ValueError(f"copies must be 1-100: {p.name}")
        for nm, tris in load_models(p):
            if not tris:
                continue
            mins = [min(q[k] for t in tris for q in t) for k in range(3)]
            maxs = [max(q[k] for t in tris for q in t) for k in range(3)]
            # Each model at the origin, standing on Z = 0; the build items place the copies.
            moved = [tuple(tuple(q[k] - mins[k] for k in range(3)) for q in t) for t in tris]
            used = {o[0] for o in objects}
            nm2 = nm if nm not in used else f"{nm} ({len(objects) + 1})"
            objects.append((nm2, moved))
            size = (maxs[0] - mins[0], maxs[1] - mins[1])
            inst += [(len(objects) - 1, size)] * n
            summary.append({"name": nm2, "copies": n, "size_mm": [round(maxs[k] - mins[k], 1) for k in range(3)]})
    base = Path(config) if config and Path(config).exists() else \
        (PROFILE_DIR / f"{_safe_name(config)}.ini" if config else default_config())
    tmp = tempfile.mkdtemp(prefix="mcp_plate_")
    prof = ini_profile("plate", str(base), overrides, validate=False, out_dir=tmp)
    _force_ini(prof["file"], SLICE_FORCED)
    cfg, _ = read_config_file(prof["file"])
    bed = bed_rect(cfg)
    pos = arrange_shelf([s for _, s in inst], bed, spacing)
    folder = Path(out_dir) if out_dir else SLICE_DIR
    folder.mkdir(parents=True, exist_ok=True)
    stem = _safe_name(name or "_".join(s["name"] for s in summary)[:60])
    dest = folder / f"{stem}_{time.strftime('%Y%m%d_%H%M%S')}.3mf"
    write_plate_3mf(dest, objects, [(o, x, y) for (o, _), (x, y) in zip(inst, pos)], cfg)
    area = sum(s[0] * s[1] for _, s in inst) / ((bed[2] - bed[0]) * (bed[3] - bed[1]))
    res = {"ok": True, "file": str(dest), "objects": summary, "instances": len(inst), "bed_mm": bed,
           "bed_area_used_pct": round(area * 100, 1), "config": str(base), "changed": prof["changed"],
           "skipped": prof["skipped"], "forced": SLICE_FORCED,
           "note": "open the .3mf in PrusaSlicer yourself (File > Open project) to check or print it; "
                   "the MCP never opens it"}
    if str(cfg.get("complete_objects", "0")).strip() == "1" and len(inst) > 1:
        res["warning"] = (f"sequential printing (complete_objects) is on: the parts are only {spacing:g} mm apart and PrusaSlicer's command line "
                          "does not check whether the print head collides with finished parts. Check the plate in PrusaSlicer before printing")
    if export == "gcode":
        # The changes live in the plate's ini already: hand them over so the slice is verified too.
        res["slice"] = slice_file(dest, prof["file"], None, wait_s=wait_s, dont_arrange=True,
                                  out=dest.with_suffix(".gcode") if out_dir else None,
                                  expect={c["key"]: c["new"] for c in prof["changed"]})
        res["ok"] = res["slice"].get("ok", False)
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    return res


def plate_fill(model, config=None, overrides=None, spacing=6.0, max_copies=None, slice=True, wait_s=600):
    """How many copies of a model fit on the bed, and what one part costs on a full plate (#48). The count
    comes from the same row packing plate_build uses (bounding boxes, no rotation), with room for the brim
    between the copies and for brim and skirt at the bed edge. slice=True then slices one copy and the full
    plate headless (plate_build, positions kept) and compares time and filament per part; a plate that
    fails to slice is tried with one copy less (three times). The full plate stays as a project .3mf in
    slices/. Nothing is opened, nothing is printed. config / overrides as in slice_file."""
    import shutil
    import tempfile
    p = Path(model)
    if not p.exists():
        raise FileNotFoundError(f"model not found: {p}")
    limit = PLATE_FILL_MAX if max_copies is None else int(max_copies)
    if not 1 <= limit <= PLATE_FILL_MAX:
        raise ValueError(f"max_copies must be 1-{PLATE_FILL_MAX}")
    sizes = []
    for _, tris in load_models(p):
        if tris:
            sizes.append(tuple(max(q[k] for t in tris for q in t) - min(q[k] for t in tris for q in t) for k in range(2)))
    if not sizes:
        raise ValueError(f"no printable object in {p.name}")
    base = Path(config) if config and Path(config).exists() else \
        (PROFILE_DIR / f"{_safe_name(config)}.ini" if config else default_config())
    tmp = tempfile.mkdtemp(prefix="mcp_fill_")
    try:
        prof = ini_profile("fill", str(base), overrides, validate=False, out_dir=tmp)
        cfg, _ = read_config_file(prof["file"])
        bed = bed_rect(cfg)
        brim = cfg_num(cfg, "brim_width", 0) or 0
        skirt = (cfg_num(cfg, "skirt_distance", 0) or 0) + 2 if (cfg_num(cfg, "skirts", 0) or 0) > 0 else 0
        gap, edge = max(to_float(spacing, "spacing"), 2 * brim + 1), 2 + brim + skirt
        sequential = str(cfg.get("complete_objects", "0")).strip() == "1"
        if sequential:  # one part after the other: the print head needs its clearance around each finished part
            gap = max(gap, cfg_num(cfg, "extruder_clearance_radius", 0) or 0)
        count = 0
        for n in range(1, limit + 1):
            try:
                arrange_shelf(sizes * n, bed, gap, edge)
            except ValueError:
                break
            count = n
        res = {"ok": count > 0, "file": str(p), "copies": count, "parts_per_copy": len(sizes), "bed_mm": bed, "spacing_mm": round(gap, 1),
               "edge_mm": round(edge, 1), "limit_reached": count == limit, "config": str(base),
               "note": "count from bounding boxes in rows, without turning the part: turning it or nesting by hand can fit more"}
        if not count:
            res["error"] = "not even one copy fits on the bed with this brim and skirt"
            return res
        if sequential:
            res["warning"] = (f"sequential printing (complete_objects) is on: counted with {gap:g} mm between the copies (head clearance), and not sliced, "
                              "because PrusaSlicer's command line does not check whether the print head would collide with finished parts. "
                              "Arrange and check such a plate in PrusaSlicer, or pass overrides = {'complete_objects': '0'} to compare a normal plate")
            res["compared"] = False
            return res
        if not slice:
            return res

        def figures(n, folder=None):
            """Seconds and grams of a sliced plate with n copies, or the reason why there are none."""
            r = plate_build([{"file": str(p), "copies": n}], config, overrides, gap, f"{p.stem}_x{n}", "gcode", wait_s, folder)
            sl = r.get("slice") or {}
            est = sl.get("estimates") or {}
            t = Slicer.duration_s(est.get("estimated printing time (normal mode)", "")) if est else None
            if not t:
                return None, r, ("still slicing: job " + str(sl.get("job")) if sl.get("state") == "running" else str(sl.get("error") or sl.get("log_tail") or "no estimate in the result")[:200])
            grams = sum(to_float(x, "filament") for x in str(est.get("filament used [g]", "0")).split(",") if x.strip())
            return {"seconds": int(t), "grams": round(grams, 2)}, r, None
        one, _, why = figures(1, tmp)
        if not one:
            res.update(compared=False, reason=f"one copy: {why}")
            return res
        full, tried = None, []
        for n in range(count, max(1, count - 3), -1):
            full, built, why = figures(n)
            tried.append(n)
            if full:
                per_s, per_g = full["seconds"] / n, full["grams"] / n
                res.update(copies=n, compared=True, plate_file=built["file"], single=one,
                           full_plate={**full, "per_part_seconds": round(per_s), "per_part_grams": round(per_g, 2)},
                           time_saved_per_part_pct=round((1 - per_s / one["seconds"]) * 100, 1),
                           filament_saved_per_part_pct=round((1 - per_g / one["grams"]) * 100, 1) if one["grams"] else None)
                break
            if why.startswith("still slicing"):
                break
        if not full:
            res.update(compared=False, reason=f"{tried[-1]} copies: {why}")
        res["tried"] = tried
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# =============================================================================================
# Cost per print incl. electricity (#41)
# =============================================================================================
# Settings: PRICE_KWH, POWER_W, POWER_W_OTHER, POWER_W_PRUSA in USER SETTINGS at the top.


def print_power_w(material):
    """(average power in W, source) for a filament type from POWER_W (TPU / TPE = FLEX)."""
    m = str(material or "").split(";")[0].strip().strip('"').upper()
    m = MATERIAL_ALIASES.get(m, m)
    if m in POWER_W:
        src = "Prusa figure" if m in POWER_W_PRUSA else "POWER_W in the script (MCP estimate unless changed)"
        return POWER_W[m], f"{src} for {m}"
    return POWER_W_OTHER, "POWER_W_OTHER in the script (material not listed)"


def print_cost(file=None, power_w=None, price_kwh=None):
    """Cost of one print from an ASCII G-code (newest export by default): filament (grams from
    PrusaSlicer's summary x filament_cost per kg of the profile) + electricity (power x estimated
    print time x price per kWh). price_kwh defaults to PRICE_KWH, power_w to the material's value.
    Read only."""
    src = ascii_gcode(file or latest_gcode())
    est, cfg = gcode_estimates(src), gcode_config(src)
    t_txt = est.get("estimated printing time (normal mode)")
    secs = Slicer.duration_s(t_txt)
    if not secs:
        raise ValueError("no print time estimate in this G-code (not a PrusaSlicer export?)")
    grams = cfg_num({"g": est.get("total filament used [g]") or est.get("filament used [g]", "")}, "g")
    # Per extruder: '19.99' or '19.99,25.00'; a single-material print uses the first one.
    per_kg = cfg_num(cfg, "filament_cost")
    material = (cfg.get("filament_type") or "").split(";")[0]
    if power_w is None:
        power_w, p_src = print_power_w(material)
    else:
        power_w, p_src = to_float(power_w, "power_w"), "given"
    price = PRICE_KWH if price_kwh is None else to_float(price_kwh, "price_kwh")
    # Energy (kWh) = average power (W) x time (h) / 1000.
    kwh = power_w * secs / 3600 / 1000
    fil = round(grams / 1000 * per_kg, 2) if grams is not None and per_kg else None
    elec = round(kwh * price, 2)
    return {"ok": True, "file": str(src), "material": material or None, "print_time": t_txt, "print_time_s": secs,
            "filament_g": grams, "filament_cost_per_kg": per_kg, "filament_cost": fil,
            "power_w": power_w, "power_source": p_src, "energy_kwh": round(kwh, 3),
            "price_kwh": price, "price_source": "given" if price_kwh is not None else "PRICE_KWH in the script",
            "electricity_cost": elec, "total_cost": round((fil or 0) + elec, 2),
            "note": "currency as in the filament profiles (EUR assumed), prices incl. VAT as entered; time is "
                    "PrusaSlicer's estimate (normal mode), heat-up included, idle time before / after not"
                    + ("" if fil is not None else "; no filament_cost in the profile: filament cost unknown")}


# =============================================================================================
# Height ranges and layer height profile (#40): written into a COPY of a project .3mf
# =============================================================================================
# Why a copy and not the open project: ranges are added through the object list's context menu
# and the variable layer height tool is an ImGui panel inside the 3D view; both need real clicks
# (not allowed). PrusaSlicer stores both in the project file, so the MCP writes them there and the
# user opens the copy. Formats as PrusaSlicer's own 3MF writer (src/libslic3r/Format/3mf.cpp):
#   Metadata/Prusa_Slicer_layer_config_ranges.xml: <objects><object id="N"><range min_z max_z>
#       <option opt_key="key">value</option>...   (N = 1-based model object index)
#   Metadata/Slic3r_PE_layer_heights_profile.txt: 'object_id=N|z;h;z;h;...' one line per object
#       (more than 4 values, an even count).


def parse_ranges_xml(text):
    """{object id: [(min_z, max_z, {opt_key: value})]} of a layer config ranges XML."""
    import xml.etree.ElementTree as ET
    out = {}
    if not text:
        return out
    for ob in ET.fromstring(text).findall("object"):
        rs = []
        for r in ob.findall("range"):
            rs.append((float(r.get("min_z")), float(r.get("max_z")),
                       {o.get("opt_key"): (o.text or "") for o in r.findall("option")}))
        out[int(ob.get("id"))] = rs
    return out


def ranges_xml(ranges):
    """Layer config ranges XML from {object id: [(min_z, max_z, {key: value})]} (PrusaSlicer layout)."""
    from xml.sax.saxutils import escape, quoteattr
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<objects>"]
    for oid in sorted(ranges):
        lines.append(f' <object id="{oid}">')
        for lo, hi, opts in sorted(ranges[oid]):
            lines.append(f'  <range min_z="{lo:g}" max_z="{hi:g}">')
            lines += [f"   <option opt_key={quoteattr(k)}>{escape(str(v))}</option>" for k, v in opts.items()]
            lines.append("  </range>")
        lines.append(" </object>")
    lines.append("</objects>")
    return "\n".join(lines) + "\n"


def heights_profile_lines(text):
    """{object id: line} of an existing layer heights profile file."""
    out = {}
    for ln in (text or "").splitlines():
        m = re.match(r"object_id=(\d+)\|", ln)
        if m:
            out[int(m.group(1))] = ln
    return out


def _range_value(key, value, cfg):
    """(ini value, None) for a setting allowed in a height range, or (None, reason)."""
    _, e = manual_entry(key)
    if not e:
        return None, "not a PrusaSlicer setting"
    if str(e.get("category", "")).lower() not in RANGE_CATEGORIES or key.startswith("first_layer"):
        return None, (f"not allowed in a height range (category {e.get('category')}); allowed: "
                      + ", ".join(sorted(RANGE_CATEGORIES)))
    return to_ini_value(key, value, cfg.get(key, e.get("builtin_default", "")))


def plan_layer_ranges(cfg, height, ranges=None, layer_heights=None, existing=()):
    """Check and convert the request against the project config: ranges = [{min_z, max_z,
    settings: {key: GUI value}}], layer_heights = [[z, h], ...]. Returns (ranges [(lo, hi, opts)],
    profile values [z, h, ...] or None, errors). Every range gets extruder and layer_height (as the
    GUI adds them); layer heights must lie within the printer's min / max layer height."""
    errors, out = [], []
    lo_lh = cfg_num(cfg, "min_layer_height", 0.07) or 0.07
    hi_lh = cfg_num(cfg, "max_layer_height", 0.0) or 0.75 * (cfg_num(cfg, "nozzle_diameter", 0.4) or 0.4)
    base_lh = cfg.get("layer_height", "0.2")

    def lh_ok(h, where):
        """Layer height inside the printer's limits."""
        if not lo_lh - 1e-9 <= h <= hi_lh + 1e-9:
            errors.append(f"{where}: layer height {h:g} mm outside the printer's {lo_lh:g}-{hi_lh:g} mm")
    for i, r in enumerate(ranges or []):
        try:
            lo, hi = to_float(r["min_z"], "min_z"), to_float(r["max_z"], "max_z")
        except (KeyError, TypeError, ValueError):
            errors.append(f"range {i + 1}: min_z and max_z (mm) are needed")
            continue
        if not 0 <= lo < hi:
            errors.append(f"range {i + 1}: needs 0 <= min_z < max_z")
            continue
        if lo >= height:
            errors.append(f"range {i + 1}: starts above the object ({height:g} mm)")
        opts = {"extruder": "0", "layer_height": base_lh}
        for k, v in (r.get("settings") or {}).items():
            ini, why = _range_value(k, v, cfg)
            if ini is None:
                errors.append(f"range {i + 1}: {k}: {why}")
            else:
                opts[k] = ini
        lh_ok(float(opts["layer_height"]), f"range {i + 1}")
        for a, b, _ in list(existing) + out:
            if lo < b and a < hi:
                errors.append(f"range {i + 1} ({lo:g}-{hi:g} mm) overlaps {a:g}-{b:g} mm")
        out.append((lo, hi, opts))
    prof = None
    if layer_heights:
        pts = sorted((to_float(z, "layer_heights z"), to_float(h, "layer_heights h")) for z, h in layer_heights)
        if len(pts) < 3:
            errors.append("layer_heights needs at least 3 points [z, h] (PrusaSlicer reads more than 4 values)")
        for z, h in pts:
            lh_ok(h, f"layer_heights at z {z:g}")
        prof = [v for p in pts for v in p]
    return out, prof, errors


def layer_heights_seen(gcode):
    """[(z, height)] of the layers of an ASCII G-code (';Z:' and ';HEIGHT:' after ';LAYER_CHANGE')."""
    out, z, want = [], None, False
    with open(gcode, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            if ln.startswith(";LAYER_CHANGE"):
                want, z = True, None
            elif want and ln.startswith(";Z:"):
                z = float(ln[3:])
            elif want and ln.startswith(";HEIGHT:") and z is not None:
                out.append((z, float(ln[8:])))
                want = False
    return out


def check_range_heights(seen, ranges):
    """Per range with a layer height: the heights PrusaSlicer used for layers inside it (ok when the
    requested height is among them; other objects of the plate keep their own heights)."""
    out = []
    for lo, hi, opts in ranges:
        want = float(opts["layer_height"])
        hs = sorted({round(h, 3) for z, h in seen if lo + 1e-6 < z <= hi + 1e-6})
        out.append({"range_mm": [lo, hi], "layer_height": want, "heights_used": hs,
                    "ok": any(abs(h - want) < 0.006 for h in hs)})
    return out


def layer_ranges_project(ranges=None, layer_heights=None, object_index=0, source=None, name=None,
                         slice=False, wait_s=110):
    """Write a COPY of a project .3mf (default: the open project's saved file) with height ranges
    and / or a layer height profile for one object (0-based as in plater_objects). The copy goes to
    slices/<name>_ranges_<time>.3mf, never over an existing file; the open project is not touched.
    slice=True slices the copy headless and checks the layer heights per range in the G-code."""
    import zipfile
    if not ranges and not layer_heights:
        raise ValueError("give ranges and / or layer_heights")
    note = None
    if source:
        src = Path(source)
        if not src.exists() or src.suffix.lower() != ".3mf":
            raise ValueError("source must be an existing project .3mf")
    else:
        sl = Slicer(gui=False)
        src = sl.project_path()
        if src is None:
            raise FileNotFoundError("project file not found: save the project first")
        if sl.status()["modified"]:
            note = "the open project has unsaved changes: the copy is made from the last SAVED file"
    # Objects, not build items: with copies on the plate the two lists differ (fixed in 2.1.0).
    objs, placed = project_model(src)[1], read_3mf(src)
    if not 0 <= int(object_index) < len(objs):
        raise ValueError(f"object_index must be 0-{len(objs) - 1}")
    # PrusaSlicer numbers model objects from 1 in these files (object id = index in the model + 1).
    oid = int(object_index) + 1
    tris = placed[objs[int(object_index)]["item"]]["triangles"]
    zs = [p[2] for t in tris for p in t]
    height = max(zs) - min(zs) if zs else 0.0
    cfg, _ = read_config_file(src)
    zin = zipfile.ZipFile(src)
    names = zin.namelist()
    old = parse_ranges_xml(zin.read(RANGES_FILE).decode("utf-8", "replace")) if RANGES_FILE in names else {}
    # Check everything BEFORE writing: an invalid request leaves no half-written copy behind.
    new, prof, errors = plan_layer_ranges(cfg, height, ranges, layer_heights, old.get(oid, []))
    if errors:
        return {"ok": False, "errors": errors, "source": str(src)}
    if new:
        old[oid] = old.get(oid, []) + new
    prof_lines = heights_profile_lines(zin.read(HEIGHTS_FILE).decode("utf-8", "replace")) if HEIGHTS_FILE in names else {}
    if prof:
        prof_lines[oid] = f"object_id={oid}|" + ";".join(f"{v:f}" for v in prof)
    SLICE_DIR.mkdir(exist_ok=True)
    dest = SLICE_DIR / f"{_safe_name(name or src.stem)}_ranges_{time.strftime('%Y%m%d_%H%M%S')}.3mf"
    if dest.exists():
        raise ValueError(f"{dest.name} exists (never overwritten)")
    # Write to a .tmp file and rename at the end: an interrupted run never leaves a broken .3mf.
    tmp = Path(str(dest) + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        # Everything else is copied unchanged (meshes, config, modifiers, paint data, thumbnails).
        for it in zin.infolist():
            if it.filename not in (RANGES_FILE, HEIGHTS_FILE):
                zout.writestr(it, zin.read(it.filename))
        if old:
            zout.writestr(RANGES_FILE, ranges_xml(old))
        if prof_lines:
            zout.writestr(HEIGHTS_FILE, "".join(ln + "\n" for _, ln in sorted(prof_lines.items())))
    zin.close()
    os.replace(tmp, dest)
    res = {"ok": True, "file": str(dest), "source": str(src), "object": objs[int(object_index)]["name"],
           "object_height_mm": round(height, 2), "ranges_added": [{"min_z": a, "max_z": b, "settings": o}
                                                                   for a, b, o in new],
           "layer_height_profile": prof, "note": "open it with project_open (new window, after the user's OK) or File > Open project"}
    if note:
        res["warning"] = note
    if slice:
        r = slice_file(dest, None, None, wait_s=wait_s, dont_arrange=True)
        res["slice"] = {k: r.get(k) for k in ("ok", "state", "job", "output", "error", "verified") if k in r}
        if r.get("state") == "done" and r.get("output"):
            chk = check_range_heights(layer_heights_seen(r["output"]), new)
            res["slice"]["range_check"] = chk
            res["ok"] = bool(r.get("ok")) and all(c["ok"] for c in chk)
        elif not r.get("ok"):
            res["ok"] = False
    return res


# =============================================================================================
# Project copies: painting, settings, per-object settings (v2.1.0)
# =============================================================================================
# What PrusaSlicer 3.0's built-in MCP server does live (paint, change the project), done for 2.9
# within the design rules: 2.9 has no interface for the painting tools and the object context menu,
# and the MCP never clicks into the 3D view. So, like layer_ranges_project, the change is written
# into a COPY of the saved project .3mf; the user opens the copy.
#
# Paint format (checked in PrusaSlicer 2.9.8: TriangleSelector.cpp serialize / deserialize /
# perform_split, Model.cpp FacetsAnnotation, 3mf.cpp): one attribute per <triangle>, a hex string
# read from its END, one nibble per node, depth first. Nibble xxyy: yy = 0 is a leaf with state xx
# (0 none, 1 enforcer / fuzzy skin, 2 blocker, 3 = extended colour state, more nibbles follow);
# yy = 1..3 is a triangle split on that many sides (yy + 1 children, stored last child first), xx =
# its special side. Splits written here always use 3 sides (four equal children); paint made in
# PrusaSlicer (also 1 and 2 side splits, colours) is read and kept.
# A node in memory: an int (leaf state) or (sides, special side, [children]).


def _mid(a, b):
    """Midpoint of two 3D points."""
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)


def split_children(tri, sides, special):
    """Child triangles in PrusaSlicer's order (perform_split) for a triangle split on 1-3 sides."""
    a, b, c = (tri[(special + k) % 3] for k in range(3))
    if sides == 1:
        m = _mid(b, c)
        return [(a, b, m), (m, c, a)]
    if sides == 2:
        m1, m2 = _mid(a, b), _mid(a, c)
        return [(a, m1, m2), (m1, b, m2), (b, c, m2)]
    ab, bc, ca = _mid(a, b), _mid(b, c), _mid(c, a)
    return [(a, ab, ca), (ab, b, bc), (bc, c, ca), (ab, bc, ca)]


def decode_paint(text):
    """Node of a paint attribute string ('' = unpainted leaf 0)."""
    if not text:
        return 0
    nib = [int(ch, 16) for ch in reversed(text)]
    pos = 0

    def take():
        """Next nibble of the stream."""
        nonlocal pos
        if pos >= len(nib):
            raise ValueError(f"broken paint data: {text[:40]}")
        pos += 1
        return nib[pos - 1]

    def node():
        """One node (recursive; children are stored in reverse order)."""
        code = take()
        sides, xx = code & 3, code >> 2
        if sides == 0:
            if xx < 3:
                return xx
            n = take()  # extended states 3-16 (one more nibble) or 17-255 (0b1110 + two nibbles)
            return n + 3 if n != 14 else 17 + take() + (take() << 4)
        return sides, xx, [node() for _ in range(sides + 1)][::-1]
    return node()


def encode_paint(node):
    """Paint attribute string of a node ('' for an unpainted leaf)."""
    nib = []

    def put(n):
        """Append one node's nibbles."""
        if isinstance(n, int):
            if n < 3:
                nib.append(n << 2)
            elif n < 17:
                nib.extend((12, n - 3))
            else:
                nib.extend((12, 14, (n - 17) & 15, (n - 17) >> 4))
        else:
            sides, xx, kids = n
            nib.append(sides | xx << 2)
            for k in reversed(kids):
                put(k)
    if node == 0:
        return ""
    put(node)
    return "".join("%X" % n for n in reversed(nib))


def paint_leaves(node, tri):
    """[(state, triangle)] of all leaves of a node."""
    if isinstance(node, int):
        return [(node, tri)]
    out = []
    for k, t in zip(node[2], split_children(tri, node[0], node[1])):
        out += paint_leaves(k, t)
    return out


def _area(t):
    """Area of a 3D triangle."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
    ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    return math.sqrt((uy * vz - uz * vy) ** 2 + (uz * vx - ux * vz) ** 2 + (ux * vy - uy * vx) ** 2) / 2


def paint_region(region):
    """Checked region: {'box': [(lo, hi)] * 3, 'dir': unit vector or None, 'cos': limit, 'overhang':
    cos limit or None}. Conditions are combined with AND; an unknown key or an empty region is an error."""
    r = dict(region or {})
    box = []
    for ax in "xyz":
        v = r.pop(ax, None)
        if v is None:
            box.append((-math.inf, math.inf))
            continue
        if not isinstance(v, (list, tuple)) or len(v) != 2:
            raise ValueError(f"region {ax} must be [from, to] in mm")
        lo, hi = to_float(v[0], ax), to_float(v[1], ax)
        if not lo < hi:
            raise ValueError(f"region {ax}: from must be smaller than to")
        box.append((lo, hi))
    facing, angle, over, whole = r.pop("facing", None), r.pop("angle", 30), r.pop("overhang", None), r.pop("all", False)
    if r:
        raise ValueError(f"unknown region key(s): {', '.join(r)} (known: x, y, z, facing, angle, overhang, all)")
    vec = None
    if facing is not None:
        vec = FACINGS.get(str(facing).lower()) if isinstance(facing, str) else tuple(to_float(v, "facing") for v in facing)
        ln = math.sqrt(sum(v * v for v in vec)) if vec and len(vec) == 3 else 0
        if not ln:
            raise ValueError(f"facing must be one of {', '.join(FACINGS)} or a direction [x, y, z]")
        vec = tuple(v / ln for v in vec)
    angle = to_float(angle, "angle")
    if not 0 < angle <= 180:
        raise ValueError("angle must be above 0 and at most 180 degrees")
    if over is not None:
        over = to_float(over, "overhang")
        if not 0 < over < 90:
            raise ValueError("overhang must be between 0 and 90 degrees (as the support threshold)")
        over = math.cos(math.radians(over))
    if vec is None and over is None and not whole and all(lo == -math.inf and hi == math.inf for lo, hi in box):
        raise ValueError("empty region: give x / y / z, facing or overhang, or all=true for the whole object")
    return {"box": box, "dir": vec, "cos": math.cos(math.radians(angle)), "overhang": over}


def _faces_region(tri, reg, bottom, flip):
    """Direction part of a region for one whole mesh triangle (its children share the normal)."""
    if reg["dir"] is None and reg["overhang"] is None:
        return True
    a, b, c = tri
    u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    ln = math.sqrt(sum(x * x for x in n))
    if ln == 0:
        return False
    n = [x / ln * flip for x in n]
    if reg["dir"] is not None and sum(p * q for p, q in zip(n, reg["dir"])) < reg["cos"] - 1e-9:
        return False
    if reg["overhang"] is not None:
        # Same rule as mesh_stats: downward, flatter than the threshold, not lying on the bed.
        if n[2] >= -reg["overhang"] or max(p[2] for p in tri) - bottom <= 0.05:
            return False
    return True


def paint_node(node, tri, box, state, res, budget):
    """Node after painting the part of tri inside box with state. A triangle that is partly inside is
    split until its edges are shorter than res (mm); there its centre decides."""
    inside = True
    for ax, (lo, hi) in enumerate(box):
        vals = (tri[0][ax], tri[1][ax], tri[2][ax])
        a, b = min(vals), max(vals)
        # Only touching the border (a == hi, flat triangle excluded) paints nothing.
        if a > hi or b < lo or (a < b and (a >= hi or b <= lo)):
            return node
        inside = inside and a >= lo - 1e-9 and b <= hi + 1e-9
    if inside or node == state:
        return state
    leaf = isinstance(node, int)
    if leaf and max(math.dist(tri[0], tri[1]), math.dist(tri[1], tri[2]), math.dist(tri[2], tri[0])) <= res:
        c = [(tri[0][i] + tri[1][i] + tri[2][i]) / 3 for i in range(3)]
        return state if all(lo <= c[i] <= hi for i, (lo, hi) in enumerate(box)) else node
    budget[0] -= 1
    if budget[0] < 0:
        raise ValueError(f"painting needs more than {PAINT_MAX_SPLITS} splits: use a larger resolution (mm) or region")
    sides, xx, kids = (3, 0, [node] * 4) if leaf else node
    new = [paint_node(k, t, box, state, res, budget) for k, t in zip(kids, split_children(tri, sides, xx))]
    # Four equal leaves are one unsplit triangle again (keeps the file small).
    return new[0] if isinstance(new[0], int) and all(n == new[0] for n in new) else (sides, xx, new)


def project_model(path):
    """(model XML text, [{id, name, transforms, item}]) of a project .3mf: the objects in PrusaSlicer's order
    (model file order, objects without a build item are dropped), copies as several transforms; item = index of the first copy in read_3mf()."""
    import zipfile
    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(path) as z:
        raw = z.read(MODEL_FILE)
        cfg = ET.fromstring(z.read(MODEL_CONFIG_FILE)) if MODEL_CONFIG_FILE in z.namelist() else ()
    # PrusaSlicer keeps the object names in its model config, other programs in the model itself.
    named = {o.get("id"): md.get("value") for o in cfg for md in o.findall("metadata") if md.get("key") == "name"}
    root, ns = ET.fromstring(raw), "{" + CORE_NS + "}"
    items, first = {}, {}
    for n, it in enumerate(root.iter(ns + "item")):
        items.setdefault(it.get("objectid"), []).append(_mat(it.get("transform")))
        first.setdefault(it.get("objectid"), n)
    objs = [{"id": o.get("id"), "name": named.get(o.get("id")) or o.get("name") or o.get("id"), "transforms": items[o.get("id")],
             "item": first[o.get("id")]}
            for o in root.iter(ns + "object") if o.get("id") in items]
    return raw.decode("utf-8"), objs


def _object_span(xml, oid):
    """(start, end) of the <object id="oid"> element in the model XML text."""
    m = re.search(r'<object\b(?=[^>]*\sid="%s")[^>]*>' % re.escape(str(oid)), xml)
    if not m:
        raise ValueError(f"object {oid} not found in the model file")
    return m.start(), xml.index("</object>", m.end()) + len("</object>")


def object_mesh(xml, oid):
    """(vertices, [(v1, v2, v3)], attribute dicts) of one object in its own coordinates."""
    a, b = _object_span(xml, oid)
    part = xml[a:b]
    attrs = lambda tag: [dict(_XML_ATTR.findall(m.group(1))) for m in re.finditer(r"<%s\b([^>]*?)/?>" % tag, part)]
    vs = [(float(v["x"]), float(v["y"]), float(v["z"])) for v in attrs("vertex")]
    ts = attrs("triangle")
    if not ts:
        raise ValueError(f"object {oid} has no mesh of its own (components): open and save it in PrusaSlicer first")
    return vs, [(int(t["v1"]), int(t["v2"]), int(t["v3"])) for t in ts], ts


def _part_ranges(cfg_xml, oid):
    """Triangle ranges [(first, last)] of the model parts of an object (modifiers, support blockers
    and other helper volumes are left out); None = the whole mesh is one part."""
    import xml.etree.ElementTree as ET
    if not cfg_xml:
        return None
    for o in ET.fromstring(cfg_xml).findall("object"):
        if o.get("id") == str(oid) and o.findall("volume"):
            out = []
            for v in o.findall("volume"):
                md = {m.get("key"): m.get("value") for m in v.findall("metadata")}
                if md.get("volume_type", "ModelPart") == "ModelPart" and md.get("modifier") != "1":
                    out.append((int(v.get("firstid")), int(v.get("lastid"))))
            return out
    return None


def paint_object(xml, cfg_xml, obj, jobs, res):
    """(new model XML, report) with the paint jobs applied to one object. Regions are in plate
    coordinates of the object's first copy; paint belongs to the mesh, so all copies get it."""
    vs, faces, attrs = object_mesh(xml, obj["id"])
    m = obj["transforms"][0]
    world = [_apply(m, p) for p in vs]
    parts = _part_ranges(cfg_xml, obj["id"])
    ok = [parts is None or any(a <= i <= b for a, b in parts) for i in range(len(faces))]
    bottom = min((world[k][2] for i, f in enumerate(faces) if ok[i] for k in f), default=0.0)
    # A mirrored object has inside-out normals in plate coordinates.
    det = m[0] * (m[4] * m[8] - m[5] * m[7]) - m[1] * (m[3] * m[8] - m[5] * m[6]) + m[2] * (m[3] * m[7] - m[4] * m[6])
    flip, budget, report = (-1 if det < 0 else 1), [PAINT_MAX_SPLITS], []
    for job in jobs:
        attr, painted, n = PAINT_KINDS[job["kind"]][0], 0.0, 0
        for i, f in enumerate(faces):
            tri = (world[f[0]], world[f[1]], world[f[2]])
            if not ok[i] or not _faces_region(tri, job["region"], bottom, flip):
                continue
            old = decode_paint(attrs[i].get(attr, ""))
            new = paint_node(old, tri, job["region"]["box"], job["state"], res, budget)
            if new != old:
                n += 1
                attrs[i][attr] = encode_paint(new)
            # Area inside the region that has the wanted state now (also where it had it before).
            for st, t in paint_leaves(new, tri):
                c = [(t[0][k] + t[1][k] + t[2][k]) / 3 for k in range(3)]
                if st == job["state"] and all(lo - 1e-6 <= c[k] <= hi + 1e-6 for k, (lo, hi) in enumerate(job["region"]["box"])):
                    painted += _area(t)
        report.append({"kind": job["kind"], "mode": job["mode"], "area_mm2": round(painted, 1), "triangles_changed": n})
    # Write back: only the paint attributes of this object's triangles change, in file order.
    a, b = _object_span(xml, obj["id"])
    it, names = iter(attrs), [PAINT_KINDS[k][0] for k in {j["kind"] for j in jobs}]

    def sub(mt):
        """One <triangle/> with its new paint attributes."""
        at, s = next(it), mt.group(0)
        for name in names:
            s = re.sub(r'\s%s="[^"]*"' % name, "", s)
            if at.get(name):
                s = re.sub(r"\s*/>$", f' {name}="{at[name]}"/>', s)
        return s
    part = re.sub(r"<triangle\b[^>]*/>", sub, xml[a:b])
    xml = xml[:a] + part + xml[b:]
    head = re.search(r"<model\b[^>]*>", xml)
    tag = head.group(0)
    if "xmlns:slic3rpe" not in tag:
        tag = tag[:-1] + f' xmlns:slic3rpe="{SLIC3RPE_NS}">'
    for k in sorted({j["kind"] for j in jobs}):
        if PAINT_KINDS[k][1] not in xml:
            tag += f'\n <metadata name="{PAINT_KINDS[k][1]}">1</metadata>'
    return xml[:head.start()] + tag + xml[head.end():], report


def _object_config(cfg_xml, xml, obj, changes):
    """Model config XML with changes {key: ini value} set on one object (value None = removed).
    A file without that object (plate_build projects) gets an entry with its whole mesh as one part."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(cfg_xml) if cfg_xml else ET.Element("config")
    o = next((x for x in root.findall("object") if x.get("id") == obj["id"]), None)
    if o is None:
        last = len(object_mesh(xml, obj["id"])[1]) - 1
        o = ET.SubElement(root, "object", {"id": obj["id"], "instances_count": str(len(obj["transforms"]))})
        ET.SubElement(o, "metadata", {"type": "object", "key": "name", "value": obj["name"]})
        v = ET.SubElement(o, "volume", {"firstid": "0", "lastid": str(last)})
        ET.SubElement(v, "metadata", {"type": "volume", "key": "name", "value": obj["name"]})
        ET.SubElement(v, "metadata", {"type": "volume", "key": "volume_type", "value": "ModelPart"})
    for k, val in changes.items():
        md = next((x for x in o.findall("metadata") if x.get("key") == k), None)
        if val is None:
            if md is not None:
                o.remove(md)
        elif md is not None:
            md.set("value", val)
        else:
            o.insert(len(o.findall("metadata")), ET.Element("metadata", {"type": "object", "key": k, "value": val}))
    ET.indent(root, " ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def project_source(source=None):
    """(path, warning or None) of the project to copy: a given .3mf or the open project's saved file."""
    if source:
        src = Path(source)
        if not src.exists() or src.suffix.lower() != ".3mf":
            raise ValueError("source must be an existing project .3mf")
        return src, None
    sl = Slicer(gui=False)
    src = sl.project_path()
    if src is None:
        raise FileNotFoundError("project file not found: save the project first")
    return src, ("the open project has unsaved changes: the copy is made from the last SAVED file"
                 if sl.status()["modified"] else None)


def write_project_copy(src, dest, changed):
    """Copy of a .3mf with some entries replaced or added ({entry name: text}); everything else is
    copied unchanged. Never over an existing file; .tmp + rename, so no half-written copy remains."""
    import zipfile
    if Path(dest).exists():
        raise ValueError(f"{Path(dest).name} exists (never overwritten)")
    Path(dest).parent.mkdir(exist_ok=True)
    tmp, left = Path(str(dest) + ".tmp"), dict(changed)
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            zout.writestr(it, left.pop(it.filename) if it.filename in left else zin.read(it.filename),
                          compress_type=zipfile.ZIP_DEFLATED)
        for name, text_ in left.items():
            zout.writestr(name, text_)
    os.replace(tmp, dest)


def project_edit(paint=None, settings=None, object_settings=None, object_index=0, source=None, name=None,
                 resolution=0.5, slice=False, wait_s=110):
    """Write a COPY of a project .3mf (default: the open project's saved file) with painted supports /
    seams / fuzzy skin, changed project settings and per-object settings. paint = [{kind, mode,
    region}]; settings = {key: GUI value}; object_settings = {key: GUI value or None to remove} for
    object_index. The copy goes to slices/<name>_edit_<time>.3mf; the open project is not touched."""
    import zipfile
    if not (paint or settings or object_settings):
        raise ValueError("give paint, settings and / or object_settings")
    src, note = project_source(source)
    cfg, _ = read_config_file(src)
    xml, objs = project_model(src)
    if not 0 <= int(object_index) < len(objs):
        raise ValueError(f"object_index must be 0-{len(objs) - 1}")
    obj, res = objs[int(object_index)], to_float(resolution, "resolution")
    if not 0.1 <= res <= 10:
        raise ValueError("resolution must be 0.1-10 mm")
    # 1. Check everything before writing: an invalid request leaves no copy behind.
    errors, jobs, new_cfg, new_obj = [], [], {}, {}
    for i, p in enumerate(paint or [], 1):
        kind = str(p.get("kind", "")).lower()
        if kind not in PAINT_KINDS:
            errors.append(f"paint {i}: kind must be one of {', '.join(PAINT_KINDS)}")
            continue
        modes = PAINT_KINDS[kind][2]
        mode = str(p.get("mode") or next(iter(modes))).lower()
        if mode not in modes:
            errors.append(f"paint {i}: mode for {kind} must be one of {', '.join(modes)}")
            continue
        try:
            jobs.append({"kind": kind, "mode": mode, "state": modes[mode], "region": paint_region(p.get("region"))})
        except ValueError as e:
            errors.append(f"paint {i}: {e}")
    for k, v in (settings or {}).items():
        ini, why = to_ini_value(k, v, cfg.get(re.sub(r"\[\d+\]$", "", k)))
        if ini is None:
            errors.append(f"{k}: {why}")
        else:
            new_cfg[re.sub(r"\[\d+\]$", "", k)] = ini
    for k, v in (object_settings or {}).items():
        if k not in OBJECT_KEYS:
            errors.append(f"{k}: not a setting an object can have of its own")
        elif v is None:
            new_obj[k] = None
        else:
            ini, why = to_ini_value(k, v, cfg.get(k))
            if ini is None:
                errors.append(f"{k}: {why}")
            else:
                new_obj[k] = ini
    if errors:
        return {"ok": False, "errors": errors, "source": str(src)}
    # 2. Build the changed entries.
    with zipfile.ZipFile(src) as z:
        names = z.namelist()
        cfg_xml = z.read(MODEL_CONFIG_FILE).decode("utf-8") if MODEL_CONFIG_FILE in names else None
        cfg_txt = z.read(PROJECT_CONFIG_FILE).decode("utf-8")
    changed, out = {}, {"ok": True, "source": str(src), "object": obj["name"]}
    if jobs:
        changed[MODEL_FILE], out["painted"] = paint_object(xml, cfg_xml, obj, jobs, res)
        if len(obj["transforms"]) > 1:
            out["copies"] = f"the object has {len(obj['transforms'])} copies: all share the paint"
        empty = [f"paint {i}" for i, r in enumerate(out["painted"], 1) if r["area_mm2"] == 0]
        if empty:
            return {"ok": False, "errors": [f"{e}: no surface of {obj['name']} in this region" for e in empty],
                    "object_box_mm": _object_box(xml, obj), "source": str(src)}
    if new_cfg:
        for k, v in new_cfg.items():
            # A function as replacement: values may contain backslashes.
            cfg_txt = re.sub(r"^; %s = .*?(?=\r?$)" % k, lambda _: f"; {k} = {v}", cfg_txt, count=1, flags=re.M)
        changed[PROJECT_CONFIG_FILE] = cfg_txt
        out["settings"] = {k: {"before": cfg[k], "after": v} for k, v in new_cfg.items()}
    if new_obj:
        changed[MODEL_CONFIG_FILE] = _object_config(cfg_xml, xml, obj, new_obj)
        out["object_settings"] = {k: ("removed" if v is None else v) for k, v in new_obj.items()}
    stem = f"{_safe_name(name or src.stem)}_edit_{time.strftime('%Y%m%d_%H%M%S')}"
    dest, n = SLICE_DIR / f"{stem}.3mf", 2
    while dest.exists():  # a second copy within the same second
        dest, n = SLICE_DIR / f"{stem}_{n}.3mf", n + 1
    write_project_copy(src, dest, changed)
    out.update(file=str(dest), note="open it with project_open (new window, after the user's OK) or File > Open project")
    # 3. Hints for paint that would have no effect with the project's settings.
    hints = [note] if note else []
    eff = {**cfg, **new_cfg, **{k: v for k, v in new_obj.items() if v is not None}}
    if any(j["kind"] == "supports" and j["mode"] == "enforce" for j in jobs) and eff.get("support_material") != "1":
        hints.append("supports are off (support_material): painted supports are ignored; add settings "
                     "support_material=on and support_material_auto=off for painted supports only")
    if hints:
        out["warnings"] = hints
    if slice:
        r = slice_file(dest, None, None, wait_s=wait_s, dont_arrange=True, expect=new_cfg or None)
        out["slice"] = {k: r.get(k) for k in ("ok", "state", "job", "output", "error", "verified", "estimates") if k in r}
        out["ok"] = bool(r.get("ok"))
    return out


def _object_box(xml, obj):
    """Box of an object's first copy on the plate: {x: [from, to], y: ..., z: ...} in mm."""
    ps = [_apply(obj["transforms"][0], p) for p in object_mesh(xml, obj["id"])[0]]
    return {ax: [round(min(p[i] for p in ps), 2), round(max(p[i] for p in ps), 2)] for i, ax in enumerate("xyz")}


# =============================================================================================
# Model picture without the GUI (#42)
# =============================================================================================
# Orthographic view with a depth buffer in pure Python: triangles are projected, filled row by row
# and shaded by the angle between their normal and the viewer. With a project .3mf the painted areas
# are drawn in their own colours, so a project_edit result can be checked before opening it.


def model_triangles(path, object_index=None, paint=True):
    """[(triangle in plate mm, colour)] of an .stl or project .3mf plus the object names."""
    p = Path(path)
    if p.suffix.lower() != ".3mf":
        return [(t, MODEL_COLOR) for _, tr in load_models(p) for t in tr], [p.stem]
    import zipfile
    out, xml, objs = [], *project_model(p)
    with zipfile.ZipFile(p) as z:
        cfg_xml = z.read(MODEL_CONFIG_FILE).decode("utf-8") if MODEL_CONFIG_FILE in z.namelist() else None
    if object_index is not None and not 0 <= int(object_index) < len(objs):
        raise ValueError(f"object_index must be 0-{len(objs) - 1}")
    for i, o in enumerate(objs):
        if object_index is not None and i != int(object_index):
            continue
        try:
            vs, faces, attrs = object_mesh(xml, o["id"])
        except ValueError:  # components (files of other programs): geometry only, no paint
            return [(t, MODEL_COLOR) for x in read_3mf(p) for t in x["triangles"]], [x["name"] for x in objs]
        parts = _part_ranges(cfg_xml, o["id"])
        for m in o["transforms"]:
            w = [_apply(m, v) for v in vs]
            for k, f in enumerate(faces):
                if parts is not None and not any(a <= k <= b for a, b in parts):
                    continue
                tri, at = (w[f[0]], w[f[1]], w[f[2]]), attrs[k]
                kinds = [kd for kd, v in PAINT_KINDS.items() if at.get(v[0])] if paint else []
                if not kinds:
                    out.append((tri, MODEL_COLOR))
                else:
                    # Every kind's leaves are drawn; painted ones lie on top (see the depth offset below).
                    out.append((tri, MODEL_COLOR))
                    for kd in kinds:
                        out += [(t, PAINT_COLORS[(kd, st)]) for st, t in paint_leaves(decode_paint(at[PAINT_KINDS[kd][0]]), tri)
                                if (kd, st) in PAINT_COLORS]
    return out, [o["name"] for i, o in enumerate(objs) if object_index is None or i == int(object_index)]


def render_model(tris, view="iso", width=800, margin=12):
    """(w, h, bgra) orthographic picture of [(triangle, (r, g, b))]; view = a name from VIEWS."""
    if view not in VIEWS:
        raise ValueError(f"view must be one of {', '.join(VIEWS)}")
    if not tris:
        raise ValueError("no geometry to draw")
    right, up, eye = VIEWS[view]
    dot = lambda p, q: p[0] * q[0] + p[1] * q[1] + p[2] * q[2]
    pr = [([(dot(p, right), dot(p, up), dot(p, eye)) for p in t], c) for t, c in tris]
    x0, x1 = min(p[0] for t, _ in pr for p in t), max(p[0] for t, _ in pr for p in t)
    y0, y1 = min(p[1] for t, _ in pr for p in t), max(p[1] for t, _ in pr for p in t)
    sc = (width - 2 * margin) / max(1e-6, x1 - x0, (y1 - y0) / 1.5)
    w, h = width, max(2 * margin + 1, int((y1 - y0) * sc) + 2 * margin)
    ox = (w - (x1 - x0) * sc) / 2
    buf = bytearray(bytes((LAYER_BG[2], LAYER_BG[1], LAYER_BG[0], 255)) * (w * h))
    depth = [-math.inf] * (w * h)
    for t, col in pr:
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln == 0 or abs(nz) < 1e-9 * ln:
            continue  # seen edge-on
        # Light slightly from the upper left; both sides are lit (open or flipped meshes stay visible).
        s = 1 if nz > 0 else -1
        light = 0.5 + 0.5 * max(0.0, (-0.35 * nx + 0.45 * ny + 0.82 * nz) * s / ln)
        px = bytes((int(col[2] * light), int(col[1] * light), int(col[0] * light), 255))
        lift = 0.02 if col != MODEL_COLOR and nz > 0 else 0.0  # paint lies on the same surface: draw it on top
        sx = [(p[0] - x0) * sc + ox for p in t]
        sy = [(y1 - p[1]) * sc + margin for p in t]
        # Depth as a plane over the picture: z = z0 + gx * x + gy * y.
        gx, gy = -nx / nz / sc, ny / nz / sc
        z0 = az - gx * sx[0] - gy * sy[0] + lift
        for yy in range(max(0, math.ceil(min(sy) - 0.5)), min(h - 1, math.floor(max(sy) - 0.5)) + 1):
            yc, xs = yy + 0.5, []
            for i in range(3):
                ya, yb = sy[i], sy[(i + 1) % 3]
                if (ya <= yc) != (yb <= yc):
                    xs.append(sx[i] + (yc - ya) / (yb - ya) * (sx[(i + 1) % 3] - sx[i]))
            if len(xs) != 2:
                continue
            xa, xb = max(0, math.ceil(min(xs) - 0.5)), min(w - 1, math.floor(max(xs) - 0.5))
            o, z = yy * w + xa, z0 + gx * (xa + 0.5) + gy * yc
            for k in range(o, o + xb - xa + 1):
                if z > depth[k]:
                    depth[k] = z
                    buf[k * 4:k * 4 + 4] = px
                z += gx
    return w, h, bytes(buf)


def model_image(file=None, view="iso", object_index=None, width=800, paint=True):
    """PNG of an .stl / project .3mf (default: the open project's saved file) without the GUI, with
    painted supports / seams / fuzzy skin in colour. Saved as previews/<file>_<view>.png. Read only."""
    if file:
        src, note = Path(file), None
        if not src.exists() or src.suffix.lower() not in (".stl", ".3mf"):
            raise ValueError("file must be an existing .stl or .3mf")
    else:
        src, note = project_source()
        note = note and "shown is the last SAVED state of the open project"
    t0 = time.time()
    tris, names = model_triangles(src, object_index, paint)
    if len(tris) > MODEL_MAX_TRIS:
        raise ValueError(f"{len(tris)} triangles: too many for the built-in renderer (limit {MODEL_MAX_TRIS}); use screenshot")
    w, h, bgra = render_model(tris, str(view).lower(), max(200, min(int(width), 1600)))
    png = png_bytes(w, h, bgra)
    LAYER_DIR.mkdir(exist_ok=True)
    out = LAYER_DIR / f"{_safe_name(src.stem)[:80]}_{str(view).lower()}.png"
    out.write_bytes(png)
    seen = {c for _, c in tris}
    legend = {f"{k} {PAINT_STATE_NAMES[k][s]}": list(c) for (k, s), c in PAINT_COLORS.items() if c in seen}
    res = {"ok": True, "file": str(src), "objects": names, "view": str(view).lower(), "triangles": len(tris),
           "image": str(out), "size_px": [w, h], "paint_colours_rgb": legend, "seconds": round(time.time() - t0, 1)}
    if note:
        res["warning"] = note
    return png, res


# =============================================================================================
# Cutting and splitting models (v2.2.0)
# =============================================================================================
# PrusaSlicer's CLI cuts only at one Z height and its GUI cut tool needs clicks in the 3D view, so
# the cut is done here on the mesh: every triangle crossed by the plane is divided, the open cut is
# closed with a cap (ear clipping, no vertex is dropped, so the edges still match), and optional pin
# holes are part of that cap. Each part is checked before anything is written: watertight, and the
# volumes of the parts plus the holes add up to the original. A model that is not watertight is refused.


def _pkey(p):
    """Vertex key: STL files repeat shared vertices, tiny float differences must not split them."""
    return round(p[0], 5), round(p[1], 5), round(p[2], 5)


def _signed_area(ps):
    """Signed area of a 2D polygon (positive = counter-clockwise)."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ps, ps[1:] + ps[:1])) / 2


def _in_poly(pt, segs):
    """Even-odd test of a 2D point against segments [((x, y), (x, y))]."""
    x, y, inside = pt[0], pt[1], False
    for (ax, ay), (bx, by) in segs:
        if (ay > y) != (by > y) and x < (y - ay) / (by - ay) * (bx - ax) + ax:
            inside = not inside
    return inside


def _seg_dist(pt, segs):
    """Smallest distance of a 2D point to segments."""
    best = math.inf
    for (ax, ay), (bx, by) in segs:
        dx, dy = bx - ax, by - ay
        ln = dx * dx + dy * dy
        t = 0.0 if ln == 0 else max(0.0, min(1.0, ((pt[0] - ax) * dx + (pt[1] - ay) * dy) / ln))
        best = min(best, math.hypot(ax + t * dx - pt[0], ay + t * dy - pt[1]))
    return best


def _cross2(a, b, c):
    """Twice the signed area of the 2D triangle a, b, c."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _sees(a, p, c, q):
    """True if q lies on the solid side of corner p (neighbours a before, c after; solid on the left)."""
    left_in, left_out = _cross2(a, p, q) > 0, _cross2(p, c, q) > 0
    return (left_in and left_out) if _cross2(a, p, c) > 0 else (left_in or left_out)


def _touch(p, q, a, b):
    """True if segment p-q meets edge a-b anywhere except in a shared end point."""
    if (max(a[0], b[0]) < min(p[0], q[0]) or min(a[0], b[0]) > max(p[0], q[0]) or
            max(a[1], b[1]) < min(p[1], q[1]) or min(a[1], b[1]) > max(p[1], q[1])):
        return False
    d1, d2, d3, d4 = _cross2(p, q, a), _cross2(p, q, b), _cross2(a, b, p), _cross2(a, b, q)
    if a in (p, q) or b in (p, q):
        # Shared end point: only an edge lying along the bridge is in the way.
        o, e = (b, a) if a in (p, q) else (a, b)
        far = q if e == p else p
        return d1 == 0 and d2 == 0 and (o[0] - e[0]) * (far[0] - e[0]) + (o[1] - e[1]) * (far[1] - e[1]) > 0
    return (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0) or (d1 == 0 or d2 == 0) and (d3 > 0) != (d4 > 0)


def triangulate(outer, holes):
    """Triangles [(i, j, k)] (indices into outer + holes, counter-clockwise) of a 2D polygon: outer
    counter-clockwise, holes clockwise. Every given vertex is used, so the result closes a cut
    without T-junctions. Holes are joined to the nearest visible vertex, then ears are clipped."""
    pts = list(outer)
    ring = list(range(len(outer)))
    starts = []
    for h in holes:
        starts.append(list(range(len(pts), len(pts) + len(h))))
        pts += h
    todo = sorted(starts, key=lambda ix: -max(pts[i][0] for i in ix))
    while todo:
        idx = todo.pop(0)
        k = max(range(len(idx)), key=lambda n: pts[idx[n]][0])
        hole = idx[k:] + idx[:k]
        hp = pts[hole[0]]
        # The bridge may not touch any edge: neither the joined outline nor holes still to come.
        edges = [(pts[a], pts[b]) for lp in [ring, hole] + todo for a, b in zip(lp, lp[1:] + lp[:1])]
        for n in sorted(range(len(ring)), key=lambda n: math.dist(pts[ring[n]], hp)):
            p = pts[ring[n]]
            if _sees(pts[ring[n - 1]], p, pts[ring[(n + 1) % len(ring)]], hp) and \
                    not any(_touch(hp, p, a, b) for a, b in edges):
                ring = ring[:n + 1] + hole + [hole[0]] + ring[n:]
                break
        else:
            raise ValueError("cut outline could not be closed (hole outside its outline)")
    # Ear clipping on a linked ring; only reflex corners can lie inside an ear.
    n = len(ring)
    nxt, prv = [(i + 1) % n for i in range(n)], [(i - 1) % n for i in range(n)]
    P = [pts[i] for i in ring]
    conv = lambda i: _cross2(P[prv[i]], P[i], P[nxt[i]])
    reflex = {i for i in range(n) if conv(i) <= 0}
    out, i, left, misses = [], 0, n, 0
    while left > 3:
        a, b, c = prv[i], i, nxt[i]
        ear = i not in reflex
        if ear:
            pa, pb, pc = P[a], P[b], P[c]
            x0, x1 = min(pa[0], pb[0], pc[0]), max(pa[0], pb[0], pc[0])
            y0, y1 = min(pa[1], pb[1], pc[1]), max(pa[1], pb[1], pc[1])
            for r in reflex:
                p = P[r]
                if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and p != pa and p != pb and p != pc and \
                        _cross2(pa, pb, p) >= 0 and _cross2(pb, pc, p) >= 0 and _cross2(pc, pa, p) >= 0:
                    ear = False
                    break
            # Bridge ends exist twice at the same place: the new edge a-c must run inside the solid at
            # exactly these two copies, not at their twins.
            ear = ear and _sees(P[prv[a]], pa, P[nxt[a]], pc) and _sees(P[prv[c]], pc, P[nxt[c]], pa)
        # After a full round without an ear only flat corners are left: clip one to keep the edges.
        if not ear and misses > left:
            flat = min(reflex or {i}, key=lambda r: abs(conv(r)))
            a, b, c = prv[flat], flat, nxt[flat]
            ear = True
        if ear:
            out.append((ring[a], ring[b], ring[c]))
            nxt[a], prv[c] = c, a
            reflex.discard(b)
            for r in (a, c):
                (reflex.add if conv(r) <= 0 else reflex.discard)(r)
            left, misses, i = left - 1, 0, c
        else:
            misses, i = misses + 1, c
    return out + [(ring[prv[i]], ring[i], ring[nxt[i]])]


def plane_section(tris, ax, pos):
    """2D segments of a mesh cut by the plane coordinate[ax] = pos (no vertex may lie on it)."""
    u, v = (ax + 1) % 3, (ax + 2) % 3
    segs = []
    for t in tris:
        d = [p[ax] - pos for p in t]
        if (d[0] > 0) == (d[1] > 0) == (d[2] > 0):
            continue
        hit = []
        for i in range(3):
            a, b, da, db = t[i], t[(i + 1) % 3], d[i], d[(i + 1) % 3]
            if (da > 0) != (db > 0):
                f = da / (da - db)
                hit.append((a[u] + f * (b[u] - a[u]), a[v] + f * (b[v] - a[v])))
        if len(hit) == 2:
            segs.append(tuple(hit))
    return segs


def _free_plane(tris, ax, pos):
    """Cut position without mesh vertices on it (moved in 0.3 micrometre steps if needed)."""
    near = sorted(p[ax] for t in tris for p in t if abs(p[ax] - pos) < 0.01)
    for k in range(40):
        for s in (1, -1):
            q = round(pos + s * k * 3e-4, 4)
            if all(abs(c - q) > 2e-4 for c in near):
                return q
    raise ValueError(f"no usable cut plane near {pos:g} mm: choose another position")


def pin_positions(tris, ax, pos, segs, count, radius, depth, wall=1.2):
    """Up to count 2D centres for pin holes: inside the cut face and inside the solid down to depth
    on both sides, at least wall mm from every surface, spread as far apart as possible."""
    if not segs:
        return []
    need = radius + wall
    xs, ys = [p[0] for s in segs for p in s], [p[1] for s in segs for p in s]
    step = max((max(xs) - min(xs)), (max(ys) - min(ys))) / 40 or 1.0
    levels = [segs] + [plane_section(tris, ax, _free_plane(tris, ax, pos + s * depth * f))
                       for s in (1, -1) for f in (0.35, 0.7, 1.0)]
    # The hole's end needs a wall as well: the last level lies wall mm deeper.
    levels += [plane_section(tris, ax, _free_plane(tris, ax, pos + s * (depth + wall))) for s in (1, -1)]
    good = []
    for i in range(1, int((max(xs) - min(xs)) / step) + 1):
        for j in range(1, int((max(ys) - min(ys)) / step) + 1):
            c = (min(xs) + (i - 0.5) * step, min(ys) + (j - 0.5) * step)
            if all(_in_poly(c, lv) and _seg_dist(c, lv) >= need for lv in levels):
                good.append(c)
    if not good:
        return []
    # First pin: the point farthest from the middle of all candidates; then always the farthest one.
    mx, my = sum(c[0] for c in good) / len(good), sum(c[1] for c in good) / len(good)
    if count == 1:
        return [min(good, key=lambda c: math.dist(c, (mx, my)))]
    out = [max(good, key=lambda c: math.dist(c, (mx, my)))]
    while len(out) < count:
        c = max(good, key=lambda g: min(math.dist(g, o) for o in out))
        if min(math.dist(c, o) for o in out) < 2 * radius + wall:
            break
        out.append(c)
    return out


def cut_mesh(tris, ax, pos, pins=0, pin_r=1.6, pin_depth=5.0):
    """(lower triangles, upper triangles, info) of a closed mesh cut at coordinate[ax] = pos (ax 0-2)."""
    pos = _free_plane(tris, ax, pos)
    u, v = (ax + 1) % 3, (ax + 2) % 3
    low, up, step = [], [], {}
    cut = {}

    def cross(a, b):
        """Point on edge a-b in the plane; the same object for both triangles of the edge."""
        ka, kb = _pkey(a), _pkey(b)
        if kb < ka:
            a, b, ka, kb = b, a, kb, ka
        if (ka, kb) not in cut:
            f = (pos - a[ax]) / (b[ax] - a[ax])
            # Rounded: points closer than the check's tolerance become one point, not a hairline gap.
            q = [round(a[i] + f * (b[i] - a[i]), 4) for i in range(3)]
            q[ax] = pos
            cut[(ka, kb)] = tuple(q)
        return cut[(ka, kb)]
    for t in tris:
        side = [p[ax] > pos for p in t]
        if side[0] == side[1] == side[2]:
            (up if side[0] else low).append(t)
            continue
        # Rotate so that a is alone on its side; orientation stays.
        k = next(i for i in range(3) if side[i] != side[(i + 1) % 3] and side[i] != side[(i + 2) % 3])
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        p, q = cross(a, b), cross(a, c)
        one, two = (up, low) if side[k] else (low, up)
        if p == q:
            two.append((p, b, c))  # the corner is thinner than the rounding: nothing left of it
            continue
        one.append((a, p, q))
        two += [(p, b, c), (p, c, q)]
        # Cap edges of the lower part run against its triangle's own edge on the cut.
        s, e = (p, q) if side[k] else (q, p)
        step.setdefault(_pkey(s), []).append((s, e))
    loops = []
    while step:
        s0 = next(iter(step))
        ring, key = [], s0
        while key in step:
            s, e = step[key].pop()
            if not step[key]:
                del step[key]
            ring.append(s)
            key = _pkey(e)
            if key == s0:
                break
        if key != s0 or len(ring) < 3:
            raise ValueError("the cut outline is not closed: the model is not watertight")
        loops.append(ring)
    if not loops:
        raise ValueError(f"the plane at {pos:g} mm does not cut the model")
    flat = lambda ring: [(p[u], p[v]) for p in ring]
    segs = [(a, b) for r in map(flat, loops) for a, b in zip(r, r[1:] + r[:1])]
    centres = pin_positions(tris, ax, pos, segs, pins, pin_r, pin_depth) if pins else []
    outers = [[r, []] for r in loops if _signed_area(flat(r)) > 0]
    inner = [r for r in loops if _signed_area(flat(r)) <= 0]
    for cx, cy in centres:  # a pin hole is one more hole of the cap (clockwise)
        ring = []
        for n in range(PIN_SIDES):
            w = -2 * math.pi * n / PIN_SIDES
            q = [0.0, 0.0, 0.0]
            q[u], q[v], q[ax] = cx + pin_r * math.cos(w), cy + pin_r * math.sin(w), pos
            ring.append(tuple(q))
        inner.append(ring)
        for part, sg in ((low, -1), (up, 1)):
            deep = [tuple(c + (sg * pin_depth if i == ax else 0) for i, c in enumerate(p)) for p in ring]
            mid = [0.0, 0.0, 0.0]
            mid[u], mid[v], mid[ax] = cx, cy, pos + sg * pin_depth
            for n in range(PIN_SIDES):
                a, b, c, d = ring[n], ring[(n + 1) % PIN_SIDES], deep[(n + 1) % PIN_SIDES], deep[n]
                new = [(b, a, d), (b, d, c), (c, d, tuple(mid))]
                part += new if sg < 0 else [(y, x, z) for x, y, z in new]
    for h in inner:
        # Smallest outline around the hole owns it (nested parts).
        hit = [o for o in outers if _in_poly(flat(h)[0], list(zip(flat(o[0]), flat(o[0])[1:] + flat(o[0])[:1])))]
        if not hit:
            raise ValueError("cut outline with a hole outside the solid: the model is not a clean solid")
        min(hit, key=lambda o: _signed_area(flat(o[0])))[1].append(h)
    area = 0.0
    for o, hs in outers:
        pts = [p for r in [o] + hs for p in r]
        area += _signed_area(flat(o)) + sum(_signed_area(flat(h)) for h in hs)
        for i, j, k in triangulate(flat(o), [flat(h) for h in hs]):
            low.append((pts[i], pts[j], pts[k]))
            up.append((pts[j], pts[i], pts[k]))
    return low, up, {"position": round(pos, 4), "cut_area_mm2": round(area, 1), "pins": len(centres)}


def split_mesh(tris):
    """Unconnected bodies of a mesh as triangle lists, biggest first. A cavity (closed shell facing
    inwards) stays with the body around it."""
    parent = {}

    def find(k):
        """Root of a vertex set (path halving)."""
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    keys = [[_pkey(p) for p in t] for t in tris]
    for ks in keys:
        for k in ks:
            parent.setdefault(k, k)
        a = find(ks[0])
        for k in ks[1:]:
            parent[find(k)] = a
    groups = {}
    for t, ks in zip(tris, keys):
        groups.setdefault(find(ks[0]), []).append(t)
    vol = lambda ts: sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                         + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in ts) / 6
    box = lambda ts: [(min(p[i] for t in ts for p in t), max(p[i] for t in ts for p in t)) for i in range(3)]
    info = [(g, vol(g), box(g)) for g in groups.values()]
    bodies = sorted(([list(g), v, b] for g, v, b in info if v > 0), key=lambda x: x[1])
    for g, v, b in info:
        if v <= 0:
            own = next((x for x in bodies if all(x[2][i][0] <= b[i][0] and b[i][1] <= x[2][i][1] for i in range(3))), None)
            if own is None:
                bodies.append([list(g), abs(v), b])
            else:
                own[0] += g
    return [x[0] for x in sorted(bodies, key=lambda x: -x[1])]


def write_stl(path, tris):
    """Binary STL (new file only; .tmp + rename)."""
    if Path(path).exists():
        raise ValueError(f"{Path(path).name} exists (never overwritten)")
    out = bytearray(b"SliceMate-mcp".ljust(80, b" ") + struct.pack("<I", len(tris)))
    for a, b, c in tris:
        ux, uy, uz, vx, vy, vz = (b[0] - a[0], b[1] - a[1], b[2] - a[2], c[0] - a[0], c[1] - a[1], c[2] - a[2])
        n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        ln = math.sqrt(sum(x * x for x in n)) or 1.0
        out += struct.pack("<12fH", *(x / ln for x in n), *a, *b, *c, 0)
    tmp = Path(str(path) + ".tmp")
    tmp.write_bytes(out)
    os.replace(tmp, path)


def _model_source(file, object_index):
    """(name, triangles) of one model: .stl, or an object of a .3mf (default: the open project's
    saved file). Triangles in plate coordinates."""
    if file:
        src = Path(file)
        if not src.exists() or src.suffix.lower() not in PLATE_MODELS:
            raise ValueError("file must be an existing .stl or .3mf")
    else:
        src, _ = project_source()
    if src.suffix.lower() == ".stl":
        return src.stem, read_stl(src)
    objs, placed = project_model(src)[1], read_3mf(src)
    if not 0 <= int(object_index) < len(objs):
        raise ValueError(f"object_index must be 0-{len(objs) - 1}")
    o = objs[int(object_index)]
    return Path(o["name"]).stem, placed[o["item"]]["triangles"]


def _write_parts(name, kind, parts, plate, config, extra=()):
    """Write the parts as STL files into a new folder models/<name>_<kind>_<time>/, optionally also
    a project .3mf with all parts packed on the bed (plate_build)."""
    stem = f"{_safe_name(name)[:60]}_{kind}_{time.strftime('%Y%m%d_%H%M%S')}"
    out, n = MODEL_DIR / stem, 2
    while out.exists():
        out, n = MODEL_DIR / f"{stem}_{n}", n + 1
    out.mkdir(parents=True)
    files, models = [], []
    for i, (ts, st) in enumerate(parts, 1):
        f = out / f"{_safe_name(name)[:60]}_part{i}.stl"
        write_stl(f, ts)
        files.append({"file": str(f), "size_mm": st["size_mm"], "volume_mm3": st["volume_mm3"]})
        models.append(str(f))
    res = {"ok": True, "folder": str(out), "parts": files}
    for fname, ts, copies in extra:
        write_stl(out / fname, ts)
        models.append({"file": str(out / fname), "copies": copies})
        res["pin_file"] = str(out / fname)
    if plate:
        # The parts are written already: a bed that is too small is a note, not a failure.
        try:
            r = plate_build(models, config=config, name=stem)
            res["plate"] = r.get("file") or r
        except (ValueError, FileNotFoundError) as e:
            res["plate_error"] = str(e)
    return res


def model_cut(file=None, axis="z", positions=None, parts=None, object_index=0, pins=0, pin_diameter=3.0,
              pin_depth=5.0, plate=False, config=None):
    """Cut a model with planes across axis x / y / z at positions (mm from the object's lower side on
    that axis) or into parts equal pieces; every cut gets up to pins matching holes on both sides for
    pins of pin_diameter (hole + PIN_GAP), reaching pin_depth into each part. New STL files only."""
    ax = {"x": 0, "y": 1, "z": 2}.get(str(axis).lower())
    if ax is None:
        raise ValueError("axis must be x, y or z")
    if (positions is None) == (parts is None):
        raise ValueError("give either positions (mm from the lower side) or parts (number of equal pieces)")
    pins, dia, deep = int(pins), to_float(pin_diameter, "pin_diameter"), to_float(pin_depth, "pin_depth")
    if not 0 <= pins <= 12 or not 1 <= dia <= 20 or not 1 <= deep <= 50:
        raise ValueError("pins 0-12, pin_diameter 1-20 mm, pin_depth 1-50 mm")
    name, tris = _model_source(file, object_index)
    if len(tris) > CUT_MAX_TRIS:
        raise ValueError(f"{len(tris)} triangles: too many to cut here (limit {CUT_MAX_TRIS})")
    whole = mesh_stats(tris)
    if not whole.get("watertight"):
        raise ValueError(f"the model is not watertight ({whole.get('open_or_nonmanifold_edges')} open or shared edges): "
                         "repair it first (PrusaSlicer: right-click the object > Fix by Windows repair algorithm)")
    lo, size = min(p[ax] for t in tris for p in t), whole["size_mm"][ax]
    if parts is not None:
        if not 2 <= int(parts) <= 20:
            raise ValueError("parts must be 2-20")
        cuts = [size * k / int(parts) for k in range(1, int(parts))]
    else:
        cuts = sorted(to_float(p, "position") for p in (positions if isinstance(positions, (list, tuple)) else [positions]))
    if not cuts or any(not 0.2 <= c <= size - 0.2 for c in cuts) or any(b - a < 0.2 for a, b in zip(cuts, cuts[1:])):
        raise ValueError(f"cut positions must lie between 0.2 and {size - 0.2:.2f} mm (object size on {axis}: {size:g} mm)")
    rad, done, info, rest = (dia + PIN_GAP) / 2, [], [], tris
    for c in cuts:
        low, rest, i = cut_mesh(rest, ax, lo + c, pins, rad, deep)
        done.append(low)
        info.append({**i, "position": round(c, 3)})
    done.append(rest)
    # Self-check: closed parts whose volumes add up (a wrong cap would show here).
    stats = [mesh_stats(d) for d in done]
    hole = PIN_SIDES / 2 * math.sin(2 * math.pi / PIN_SIDES) * rad * rad * deep * 2 * sum(i["pins"] for i in info)
    total = sum(s["volume_mm3"] for s in stats) + hole
    if not all(s["watertight"] for s in stats) or abs(total - whole["volume_mm3"]) > max(1.0, whole["volume_mm3"] * 1e-4):
        raise ValueError("the cut parts failed the self-check (not closed or wrong volume): nothing was written; "
                         "try a slightly different position or fewer pins")
    n_pins, extra = sum(i["pins"] for i in info), []
    if n_pins:
        ring = [(dia / 2 * math.cos(2 * math.pi * k / PIN_SIDES), dia / 2 * math.sin(2 * math.pi * k / PIN_SIDES)) for k in range(PIN_SIDES)]
        ln, pin = 2 * deep - 0.6, []
        for (ax_, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
            pin += [((ax_, ay, 0.0), (bx, by, 0.0), (bx, by, ln)), ((ax_, ay, 0.0), (bx, by, ln), (ax_, ay, ln)),
                    ((0.0, 0.0, 0.0), (bx, by, 0.0), (ax_, ay, 0.0)), ((0.0, 0.0, ln), (ax_, ay, ln), (bx, by, ln))]
        extra = [("pin.stl", pin, n_pins)]
    res = _write_parts(name, "cut", list(zip(done, stats)), plate, config, extra)
    res.update(model=name, axis=str(axis).lower(), cuts=info, self_check="all parts watertight, volumes add up")
    if n_pins:
        res["pins"] = {"needed": n_pins, "diameter_mm": dia, "length_mm": round(2 * deep - 0.6, 2), "hole_diameter_mm": 2 * rad}
    short = [i["position"] for i in info if i["pins"] < pins]
    if short:
        res["warning"] = f"not enough solid material for {pins} pins at {', '.join(f'{p:g}' for p in short)} mm: see cuts"
    return res


def model_split(file=None, object_index=0, plate=False, config=None):
    """Split a model into its unconnected bodies, one STL each. New files only."""
    name, tris = _model_source(file, object_index)
    if len(tris) > CUT_MAX_TRIS:
        raise ValueError(f"{len(tris)} triangles: too many to split here (limit {CUT_MAX_TRIS})")
    bodies = split_mesh(tris)
    if len(bodies) == 1:
        return {"ok": False, "error": f"{name} is one connected body: use model_cut to divide it"}
    if len(bodies) > SPLIT_MAX_PARTS:
        return {"ok": False, "error": f"{len(bodies)} separate bodies (limit {SPLIT_MAX_PARTS}): probably loose triangles; "
                                      "repair the model first"}
    return {**_write_parts(name, "split", [(b, mesh_stats(b)) for b in bodies], plate, config), "model": name}


# =============================================================================================
# Spool tracking (v2.2.0): what is left on a spool, is it enough for this print
# =============================================================================================
# PrusaLink knows only the material, not the spool or its weight, and the OpenPrintTag is not
# reachable over it. So the remaining weight lives in spools.json: set from the scale (spool with
# filament minus the empty spool) or directly, reduced by spool_use after a print. Nothing is ever
# deducted automatically: a failed or cancelled print would falsify the number.


def load_spools():
    """List of spools (empty if there is no file yet)."""
    if not SPOOL_FILE.exists():
        return []
    try:
        return json.loads(SPOOL_FILE.read_text(encoding="utf-8"))["spools"]
    except (ValueError, KeyError, TypeError):
        raise ValueError(f"{SPOOL_FILE.name} is damaged: not changed; restore {SPOOL_FILE.name}.bak or fix it by hand")


def store_spools(spools):
    """Write spools.json (previous version kept as .bak, .tmp + rename)."""
    about = "SliceMate-mcp: filament spools (spool_save / spool_use); weights in grams, remaining_g without the empty spool"
    tmp = Path(str(SPOOL_FILE) + ".tmp")
    tmp.write_text(json.dumps({"_about": about, "spools": spools}, indent=1, ensure_ascii=False), encoding="utf-8")
    if SPOOL_FILE.exists():
        os.replace(SPOOL_FILE, str(SPOOL_FILE) + ".bak")
    os.replace(tmp, SPOOL_FILE)


def find_spool(spools, spool=None):
    """One spool by id or name words; None = the loaded one. Clear error when missing or ambiguous."""
    act = [s for s in spools if not s.get("archived")]
    if spool in (None, ""):
        hit = [s for s in act if s.get("loaded")]
        if not hit:
            raise ValueError("no spool is marked as loaded: name one or set it with spool_save(spool=..., loaded=true)")
        return hit[0]
    q = str(spool).strip().lower()
    hit = [s for s in spools if str(s["id"]) == q.lstrip("#")] or [s for s in act if s["name"].lower() == q] or \
          [s for s in act if all(w in f"{s['name']} {s.get('color') or ''} {s.get('material') or ''}".lower() for w in q.split())]
    if len(hit) != 1:
        raise ValueError((f"no spool matches '{spool}'" if not hit else f"'{spool}' matches several spools")
                         + ": " + (", ".join(f"#{s['id']} {s['name']}" for s in (hit or act)) or "none saved yet"))
    return hit[0]


def spool_view(s):
    """Spool for the answer: without the full history, with percent and last use."""
    out = {k: v for k, v in s.items() if k != "history" and v not in (None, "")}
    if s.get("full_g"):
        out["remaining_pct"] = round(100 * s["remaining_g"] / s["full_g"])
    if s.get("history"):
        out["last_entry"] = s["history"][-1]
    return out


def spool_save(name=None, spool=None, profile=None, material=None, color=None, full_g=None, remaining_g=None,
               gross_g=None, empty_spool_g=None, price=None, loaded=None, location=None, notes=None, archived=None):
    """Add a spool (name) or change one (spool = id / name). profile = a PrusaSlicer filament preset
    that fills material and empty spool weight. gross_g = weight on the scale incl. the spool."""
    spools = load_spools()
    num = lambda v, n: None if v is None else to_float(v, n)
    vals = {"full_g": num(full_g, "full_g"), "empty_spool_g": num(empty_spool_g, "empty_spool_g"), "price": num(price, "price")}
    if any(v is not None and v < 0 for v in vals.values()):
        raise ValueError("weights and price must not be negative")
    if remaining_g is not None and gross_g is not None:
        raise ValueError("give remaining_g or gross_g, not both")
    if profile:
        p = next((x for x in filament_profiles() if x["name"].lower() == profile.lower()), None)
        if p is None:
            raise ValueError(f"filament preset not found: {profile} (see filament_search)")
        profile, material = p["name"], material or p.get("filament_type")
        if vals["empty_spool_g"] is None and p.get("filament_spool_weight") not in (None, "", "0"):
            vals["empty_spool_g"] = to_float(p["filament_spool_weight"], "filament_spool_weight")
    if spool is None:
        if not name:
            raise ValueError("a new spool needs a name (or give spool = id / name of an existing one)")
        if any(s["name"].lower() == name.lower() and not s.get("archived") for s in spools):
            raise ValueError(f"a spool named '{name}' exists: change it with spool='{name}' or use another name")
        s = {"id": max((x["id"] for x in spools), default=0) + 1, "name": name, "full_g": 1000.0, "history": []}
        s["created"] = time.strftime("%Y-%m-%d")
        spools.append(s)
        new = True
    else:
        s, new = find_spool(spools, spool), False
        if name:
            s["name"] = name
    for k, v in {**vals, "profile": profile, "material": material, "color": color, "location": location, "notes": notes,
                 "archived": archived}.items():
        if v is not None:
            s[k] = v
    rest = num(remaining_g, "remaining_g")
    if gross_g is not None:
        if s.get("empty_spool_g") is None:
            raise ValueError("gross_g needs the weight of the empty spool: give empty_spool_g (or a profile that has it)")
        rest = to_float(gross_g, "gross_g") - s["empty_spool_g"]
    if rest is None and new:
        rest = s["full_g"]
    if rest is not None:
        if not -0.01 <= rest <= max(s["full_g"], 1) * 1.1:
            raise ValueError(f"remaining weight {rest:g} g does not fit a {s['full_g']:g} g spool: check the numbers")
        if not new and abs(rest - s["remaining_g"]) > 0.05:
            s["history"].append({"date": time.strftime("%Y-%m-%d %H:%M"), "what": "corrected",
                                 "from_g": round(s["remaining_g"], 1), "to_g": round(rest, 1)})
        s["remaining_g"] = round(max(0.0, rest), 1)
    if loaded is not None or s.get("archived"):
        s["loaded"] = bool(loaded) and not s.get("archived")
        if s["loaded"]:  # one nozzle: only one spool can be loaded
            for o in spools:
                if o is not s:
                    o["loaded"] = False
    store_spools(spools)
    return {"ok": True, "new": new, "spool": spool_view(s)}


def spool_list(query=None, include_archived=False):
    """Spools, the loaded one first, then by name."""
    words = (query or "").lower().split()
    rows = [s for s in load_spools() if (include_archived or not s.get("archived"))
            and all(w in " ".join(str(v) for k, v in s.items() if k != "history").lower() for w in words)]
    rows.sort(key=lambda s: (not s.get("loaded"), s["name"].lower()))
    return {"ok": True, "count": len(rows), "total_g": round(sum(s["remaining_g"] for s in rows), 1),
            "spools": [spool_view(s) for s in rows]}


def gcode_grams(file=None):
    """(path, grams of one print, material) from PrusaSlicer's summary in an ASCII G-code."""
    src = ascii_gcode(file or latest_gcode())
    est, cfg = gcode_estimates(src), gcode_config(src)
    g = cfg_num({"g": est.get("total filament used [g]") or est.get("filament used [g]", "")}, "g")
    if not g:
        raise ValueError("no filament weight in this G-code: give grams instead")
    return src, g, (cfg.get("filament_type") or "").split(";")[0].strip().strip('"')


def spool_check(file=None, spool=None, prints=1, grams=None):
    """Is the spool enough for prints x this file (default: loaded spool, newest export)? Reserve:
    SPOOL_RESERVE_G for purging and what stays in the tube. Read only."""
    s, prints = find_spool(load_spools(), spool), int(prints)
    if prints < 1:
        raise ValueError("prints must be at least 1")
    src, one, mat = (None, to_float(grams, "grams"), "") if grams is not None else gcode_grams(file)
    need, have = one * prints, s["remaining_g"]
    res = {"ok": True, "spool": f"#{s['id']} {s['name']}", "remaining_g": have, "per_print_g": round(one, 1),
           "prints": prints, "needed_g": round(need, 1), "reserve_g": SPOOL_RESERVE_G,
           "enough": have >= need + SPOOL_RESERVE_G, "left_after_g": round(have - need, 1),
           "prints_possible": max(0, int((have - SPOOL_RESERVE_G) // one)) if one > 0 else None}
    if src:
        res["file"] = str(src)
    if mat and s.get("material") and mat.upper() != str(s["material"]).upper():
        res["warning"] = f"the file is sliced for {mat}, the spool is {s['material']}"
    return res


def spool_use(spool=None, file=None, grams=None, prints=1, note=None, dry_run=False):
    """Deduct finished prints from a spool (default: loaded spool, newest export). Call it after the
    print really happened; the same file may be booked again (several plates), the answer says how often."""
    spools = load_spools()
    s, prints = find_spool(spools, spool), int(prints)
    if prints < 1:
        raise ValueError("prints must be at least 1")
    src, one, mat = (None, to_float(grams, "grams"), "") if grams is not None else gcode_grams(file)
    if one <= 0:
        raise ValueError("grams must be above 0")
    used, before = one * prints, s["remaining_g"]
    name = src.name if src else None
    booked = sum(h.get("prints", 1) for h in s["history"] if name and h.get("file") == name)
    res = {"ok": True, "spool": f"#{s['id']} {s['name']}", "used_g": round(used, 1), "before_g": before,
           "after_g": round(max(0.0, before - used), 1), "prints": prints, "file": name}
    if booked:
        res["note"] = f"this file was already booked {booked} time(s) on this spool"
    if used > before + 0.05:
        res["warning"] = f"more than the spool had ({before:g} g): set to 0; weigh the spool and correct it with spool_save"
    if mat and s.get("material") and mat.upper() != str(s["material"]).upper():
        return {"ok": False, "error": f"the file is sliced for {mat}, the spool is {s['material']}: name the right spool"}
    if dry_run:
        return {**res, "dry_run": True}
    s["remaining_g"] = res["after_g"]
    s["history"].append({k: v for k, v in {"date": time.strftime("%Y-%m-%d %H:%M"), "what": "print", "used_g": res["used_g"],
                                           "prints": prints, "file": name, "note": note}.items() if v is not None})
    store_spools(spools)
    return res


# =============================================================================================
# New filament presets (v2.2.0)
# =============================================================================================
# PrusaSlicer reads user presets from %APPDATA%\PrusaSlicer\filament\<name>.ini at its start: each file
# holds the complete filament config (missing keys would become built-in defaults, Preset.cpp
# load_presets). So a new preset is always a full copy of an existing one plus changes. User decision
# 2026-12-24: this is the only place where SliceMate writes into PrusaSlicer's folders; only NEW files,
# confirm needed, checked by PrusaSlicer's own CLI first; existing presets are never changed.


def full_filament(name, base_dir):
    """(all settings, parent name for 'inherits', kind) of a user or system filament preset."""
    user = {f.stem.lower(): f for f in (base_dir / "filament").glob("*.ini")}
    if name.lower() in user:
        cfg = {}
        for ln in user[name.lower()].read_text(encoding="utf-8").splitlines():
            k, sep, v = ln.partition(" =")
            if sep and not ln.startswith("#"):
                cfg[k.strip()] = v[1:] if v.startswith(" ") else v
        return cfg, cfg.get("inherits", ""), "user"
    secs = {}
    for f in sorted((base_dir / "vendor").glob("*.ini")):
        cur = None
        with open(f, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                if ln.startswith("["):
                    m = re.match(r"\[filament:(.+)\]\s*$", ln)
                    cur = secs.setdefault(m.group(1), {}) if m and m.group(1) not in secs else None
                elif cur is not None and not ln.startswith(("#", ";")):
                    k, sep, v = ln.rstrip("\r\n").partition("=")
                    if sep:
                        cur[k.strip()] = v.strip()
    hit = next((n for n in secs if n.lower() == name.lower() and not n.startswith("*")), None)
    if hit is None:
        near = difflib.get_close_matches(name, [n for n in secs if not n.startswith("*")] + [f.stem for f in user.values()], 4, 0.5)
        raise ValueError(f"filament preset not found: {name}" + (f"; similar: {', '.join(near)}" if near else ""))
    # _resolve merges the parents; keys that only the bundle uses are not part of a preset.
    cfg = {k: v for k, v in _resolve(hit, secs, {}).items() if k not in ("alias", "renamed_from", "inherits")}
    return cfg, hit, "system"


def _preset_value(key, value, cfg):
    """(ini text, None) or (None, reason) for one filament setting."""
    _, e = manual_entry(key)
    if key == "filament_colour":
        return (str(value).upper(), None) if re.fullmatch(r"#[0-9A-Fa-f]{6}", str(value)) else (None, "must be #RRGGBB")
    if key in ("filament_type", "filament_vendor"):
        v = str(value).strip()
        return (v, None) if re.fullmatch(r"[\w .+\-]{1,60}", v) else (None, "letters, digits, space, . + - only")
    if not e or (e.get("gui") or {}).get("tab") != "filament" and key not in cfg:
        return None, "not a filament setting"
    return to_ini_value(key, value, cfg.get(key, e.get("builtin_default")))


def add_pressure_advance(gcode, value, nozzle_mm, high_flow=None):
    """(start_filament_gcode in ini notation with a line for this nozzle at its end, that line). The preset's
    own text stays as it is: Prusa writes M572 in several forms, some nested, and the last M572 wins. A
    line from an earlier calibration of the same nozzle is replaced. high_flow None = unknown to the config."""
    value, nozzle_mm = to_float(value, "pressure_advance"), to_float(nozzle_mm, "nozzle")
    if not 0 <= value <= CALIB_MAX_PA:
        raise ValueError(f"pressure advance must be 0-{CALIB_MAX_PA}")
    cond = f"nozzle_diameter[filament_extruder_id]=={nozzle_mm:g}"
    if high_flow is not None:
        cond += f" and {'' if high_flow else '!'}nozzle_high_flow[filament_extruder_id]"
    line = f"{{if {cond}}}M572 S{value:g}{{endif}} {CALIB_PA_MARK}"
    g = str(gcode or "").strip()
    g = g[1:-1] if len(g) > 1 and g[0] == g[-1] == '"' else g.replace("\\", "\\\\").replace('"', '\\"')
    g = re.sub(r"(?:\\n)?" + re.escape(f"{{if {cond}}}M572 S") + r"[\d.]+" + re.escape(f"{{endif}} {CALIB_PA_MARK}"), "", g)
    return f'"{g}{"" if not g or g.endswith(chr(92) + "n") else chr(92) + "n"}{line}"', line


def filament_preset_create(name, base, changes=None, notes=None, confirm=False, base_dir=None, pressure_advance=None, check=None):
    """New user filament preset <name> = complete copy of base (user or system preset) + changes
    (GUI values) + notes. Without confirm only the plan. Never overwrites or changes a preset.
    pressure_advance = (value, nozzle mm, high flow yes / no / None): one more line in the start G-code.
    check(config) runs before anything is written and may stop it with {"ok": False, ...}."""
    root = Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    folder = root / "filament"
    if not folder.is_dir():
        raise FileNotFoundError(f"PrusaSlicer's filament preset folder not found: {folder}")
    name = str(name).strip()
    # Characters PrusaSlicer itself refuses in preset names, and its own suffix.
    if not name or len(name) > 120 or re.search(r'[<>\[\]:/\\|?*"\x00-\x1f]', name) or name.endswith((".", "(modified)")):
        raise ValueError('preset name must not be empty or contain < > [ ] : / \\ | ? * " (nor end with "." or "(modified)")')
    if name.lower() in {p["name"].strip().lower() for p in filament_profiles(root)}:
        raise ValueError(f"a filament preset named '{name}' exists already: choose another name (nothing is overwritten)")
    cfg, parent, kind = full_filament(base, root)
    new, errors, diff = dict(cfg), [], {}
    for k, v in (changes or {}).items():
        k = re.sub(r"\[0\]$", "", k)
        ini, why = _preset_value(k, v, cfg)
        if ini is None:
            errors.append(f"{k}: {why}")
        elif not _same_value(ini, cfg.get(k, "")):
            new[k], diff[k] = ini, {"base": cfg.get(k), "new": ini}
    if errors:
        return {"ok": False, "errors": errors}
    expect = {k: d["new"] for k, d in diff.items()}
    added = None
    if pressure_advance is not None:
        new["start_filament_gcode"], added = add_pressure_advance(cfg.get("start_filament_gcode"), *pressure_advance)
        expect["start_filament_gcode"] = new["start_filament_gcode"]
    if notes is not None:
        t = str(notes).replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "\\n")
        new["filament_notes"] = f'"{t}"'
    new.update(inherits=parent, filament_settings_id='""')
    plan = {"name": name, "base": base, "base_kind": kind, "changes": diff, "file": str(folder / f"{name}.ini")}
    if added:
        plan["added_to_start_gcode"] = added
    if not confirm:
        return {"ok": True, "needs_confirmation": True, **plan,
                "note": "nothing written yet: show the plan, then call again with confirm=true after the user's OK"}
    text_ = f"# generated by SliceMate-mcp {VERSION} on {time.strftime('%Y-%m-%d at %H:%M:%S')}\n" + \
            "".join(f"{k} = {new[k]}\n" for k in sorted(new))
    # Check a temporary copy with PrusaSlicer's CLI before the preset folder is touched.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        t = Path(td) / "preset.ini"
        t.write_text(text_, encoding="utf-8", newline="\n")
        chk = validate_ini(t, expect)
    if not chk.get("ok") and not chk.get("skipped"):
        return {"ok": False, "error": "PrusaSlicer did not accept the preset: nothing written", "validation": chk, **plan}
    tested = check(new) if check else {}
    if not tested.get("ok", True):
        return {**tested, "error": f"{tested.get('error')}: preset not written", **plan}
    with open(folder / f"{name}.ini", "x", encoding="utf-8", newline="\n") as fh:  # "x": fails if the file exists
        fh.write(text_)
    return {"ok": True, **tested, **plan, "validation": chk,
            "note": "PrusaSlicer shows the new preset after its next start; save the open project first"}


# =============================================================================================
# Calibration tests (v2.3.0): max flow, temperature, ironing; pressure advance (v2.5.0)
# =============================================================================================
# One file per test, sliced headless with the user's own config (newest export by default) and then
# adjusted per height: the flow tower gets a new speed for every step (flow = speed x cross-section,
# computed from PrusaSlicer's own extrusion, never by a printer-wide M220 that could stay active), the
# temperature tower an M104, the pressure advance tower an M572. Ironing uses per-object settings instead. Every step is measured again in
# the finished file, and a .json with the steps is written next to it for calibration_read.


def loft(rings):
    """Closed mesh from horizontal rings [(z, [(x, y), ...])] with equal point counts (counter-clockwise)."""
    out = []
    for (z0, a), (z1, b) in zip(rings, rings[1:]):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            out += [((*a[i], z0), (*a[j], z0), (*b[j], z1)), ((*a[i], z0), (*b[j], z1), (*b[i], z1))]
    for (z, r), up in ((rings[0], False), (rings[-1], True)):
        for i, j, k in triangulate(r, []):
            t = ((*r[i], z), (*r[j], z), (*r[k], z))
            out.append(t if up else t[::-1])
    return out


def box_tris(x0, y0, z0, x1, y1, z1):
    """Closed box."""
    r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return loft([(z0, r), (z1, r)])


def rounded_rect(w, d, r, grow=0.0, seg=8):
    """Counter-clockwise outline of a rounded rectangle around (0, 0), grown outwards by grow."""
    out = []
    for cx, cy, a0 in ((w / 2 - r, -d / 2 + r, -90), (w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            out.append((cx + (r + grow) * math.cos(a), cy + (r + grow) * math.sin(a)))
    return out


def _steps(start, end, step, what):
    """[start, start +- step, ..., end] (2 to 16 values)."""
    a, b, s = to_float(start, "start"), to_float(end, "end"), abs(to_float(step, "step"))
    if s == 0 or a == b:
        raise ValueError(f"{what}: start and end must differ and step must not be 0")
    n = int(abs(b - a) / s + 1e-6) + 1
    if not 2 <= n <= 16:
        raise ValueError(f"{what}: {n} steps; 2 to 16 are possible (change start / end / step)")
    return [round(a + (s if b > a else -s) * k, 4) for k in range(n)]


def flow_tower(n, step_h):
    """Mesh of the flow tower: single-wall loop 110 x 40 mm, a small ridge at every step border."""
    rings, z = [(0.0, 0.0)], CALIB_BASE_H
    for k in range(n):
        # The ridge marks where step k begins (45 degrees, printable without support).
        rings += [(z - 0.6, 0.0), (z, 0.6), (z + 0.6, 0.0)]
        z += step_h
    rings.append((z, 0.0))
    return loft([(h, rounded_rect(110, 40, 12, g)) for h, g in rings]), z


def pressure_tower(n, step_h):
    """Mesh of the pressure advance tower: 90 x 50 mm box with sharp corners, a small ridge at every step border."""
    rings, z = [(0.0, 0.0)], CALIB_BASE_H
    for k in range(n):
        # Smaller than on the flow tower: a wider ridge makes the slicer fill the wall there.
        rings += [(z - 0.4, 0.0), (z, 0.4), (z + 0.4, 0.0)]
        z += step_h
    rings.append((z, 0.0))
    return loft([(h, [(-45 - g, -25 - g), (45 + g, -25 - g), (45 + g, 25 + g), (-45 - g, 25 + g)]) for h, g in rings]), z


def frame(w, d, t, h):
    """Mesh of a flat rectangular frame (outer size w x d, bar width t)."""
    ring = lambda x, y: [(-x, -y), (x, -y), (x, y), (-x, y)]
    a, b, out = ring(w / 2, d / 2), ring(w / 2 - t, d / 2 - t), []

    def quad(p, q, r_, s):
        out.extend([(p, q, r_), (p, r_, s)])
    for i in range(4):
        j = (i + 1) % 4
        quad((*a[i], h), (*a[j], h), (*b[j], h), (*b[i], h))  # top
        quad((*b[i], 0), (*b[j], 0), (*a[j], 0), (*a[i], 0))  # bottom
        quad((*a[i], 0), (*a[j], 0), (*a[j], h), (*a[i], h))  # outside
        quad((*b[j], 0), (*b[i], 0), (*b[i], h), (*b[j], h))  # inside
    return out


def pressure_lines(vals, cx, cy, z, area, per_mm, fast, accel, retract, speeds, hop=0.6):
    """(G-code lines, [(x0, y, value)]) of the pressure advance line test around (cx, cy): one line per value,
    slow - fast - slow, its value in thousandths next to it, ticks at the speed changes. per_mm = filament
    per mm of line; starts and ends retracted, relative E."""
    c, out, rows = CALIB_LINES, [], []
    travel, back, forth = speeds
    total = 2 * c["slow"] + c["fast"]
    x0, y0 = cx - (total + 15) / 2, cy - (len(vals) - 1) * c["pitch"] / 2

    def draw(points, speed):
        """One stroke; speed = one value or one per part."""
        sp = speed if isinstance(speed, (list, tuple)) else [speed] * (len(points) - 1)
        (px, py), rest = points[0], points[1:]
        out.extend([f"G1 X{px:.3f} Y{py:.3f} F{travel * 60:.0f}", f"G1 Z{z:g} F720", f"G1 E{retract:g} F{forth * 60:.0f}"])
        for (x, y), v in zip(rest, sp):
            out.append(f"G1 X{x:.3f} Y{y:.3f} E{math.hypot(x - px, y - py) * per_mm:.5f} F{v * 60:.0f}")
            px, py = x, y
        out.extend([f"G1 E-{retract:g} F{back * 60:.0f}", f"G1 Z{z + hop:g} F720"])
    # Marked as walls, so that the layer picture and the risk report see the lines too.
    out += [";TYPE:External perimeter", f";WIDTH:{(area - math.pi * z * z / 4) / z + z:.3f}", f"M204 P{accel:g}", f"G1 Z{z + hop:g} F720"]
    ya, yb = y0 - 5, y0 + (len(vals) - 1) * c["pitch"] + 5
    for x in (x0 + c["slow"], x0 + c["slow"] + c["fast"]):
        for y in (ya, yb):
            draw([(x, y - 1.7), (x, y + 1.7)], c["slow_speed"])
    for k, v in enumerate(vals):
        y = y0 + k * c["pitch"]
        label = f"{round(v * 1000)}"
        out.append(f"M572 S{v:g} ; SliceMate line {label}")
        draw([(x0, y), (x0 + c["slow"], y), (x0 + c["slow"] + c["fast"], y), (x0 + total, y)], [c["slow_speed"], fast, c["slow_speed"]])
        rows.append((x0, y, v))
        for i, ch in enumerate(label):
            for line in CALIB_DIGITS[ch]:
                draw([(x0 + total + 4 + 4.0 * i + 2.6 * a, y - 2.2 + 4.4 * b) for a, b in line], c["slow_speed"])
    return out, rows


def insert_lines(src, dest, block):
    """Copy a sliced G-code with block after the last printed layer, before the end G-code. The pressure advance
    of the start G-code is set again after it (else 0) if the end G-code does not."""
    lines = Path(src).read_text(encoding="utf-8", errors="replace").split("\n")
    top = next(i for i, ln in enumerate(lines) if ln.startswith(";LAYER_CHANGE"))
    moves = [i for i, ln in enumerate(lines) if re.match(r"G[123] [^;]*[XY][^;]*E\.?\d", ln)]
    at = next((i for i in range(moves[-1], len(lines)) if lines[i].startswith(";TYPE:Custom")), None)
    if at is None:
        raise ValueError("end G-code not found in the sliced file")
    own = [ln[5:].split(";")[0].strip() for ln in lines[:top] if ln.startswith("M572 ")]
    # At this point the slicer has retracted; the block starts and ends the same way.
    if not any(ln.startswith("M572 ") for ln in lines[at:]):
        block = block + [f"M572 {own[-1] if own else 'S0'} ; SliceMate: value from before the test"]
    Path(dest).write_text("\n".join(lines[:at] + block + lines[at:]), encoding="utf-8", newline="\n")


def measure_lines(path, rows, fil_area):
    """[(pressure advance, [(length, speed, mm2)])] that the finished file really prints for rows (x0, y, value)."""
    got, pa, moves = [[set(), []] for _ in rows], None, {}
    total = 2 * CALIB_LINES["slow"] + CALIB_LINES["fast"]
    with open(path, encoding="utf-8", errors="replace") as fh:
        text_ = fh.read().split("\n")
    for m in gcode_moves(text_):
        moves[m.line] = m
    for n, ln in enumerate(text_, 1):
        if ln.startswith("M572 "):
            q = re.search(r" S([\d.]+)", ln.split(";")[0])
            pa = float(q.group(1)) if q else pa
        m = moves.get(n)
        if m is None or m.de <= 0 or m.length < 5 or abs(m.dy) > 1e-6:
            continue
        for (x0, y, _), g in zip(rows, got):
            if abs(m.y - y) < 0.01 and x0 - 0.01 <= m.x - m.dx and m.x <= x0 + total + 0.01:
                g[0].add(pa)
                g[1].append((round(m.length, 2), round(m.f / 60, 1), round(m.de * fil_area / m.length, 4)))
    return [(next(iter(a)) if len(a) == 1 else None, b) for a, b in got]


def temperature_tower(n, step_h):
    """Mesh of the temperature tower: two pillars on a foot, per step a bridge between them (its top is
    the end of the step) and a nose with a 45-degree overhang; the gap shows stringing. The bodies
    overlap instead of touching, so each is a clean solid and the slicer joins them."""
    top = CALIB_BASE_H + n * step_h
    out = box_tris(-25, -7, 0, 25, 7, CALIB_BASE_H)
    out += box_tris(-22, -5, 1, -12, 5, top) + box_tris(12, -5, 1, 22, 5, top)
    for k in range(n):
        z = CALIB_BASE_H + (k + 1) * step_h
        out += box_tris(-13, -4.9, z - 1.5, 13, 4.9, z - 0.01)
        foot, wide = [(-22.3, -4), (-21, -4), (-21, 4), (-22.3, 4)], [(-26, -4), (-21, -4), (-21, 4), (-26, 4)]
        out += loft([(z - 5.3, foot), (z - 1.6, wide), (z - 1.0, wide)])
    return out, top


def ironing_tile(number, h=3.0):
    """Tile 26 x 26 x h mm with <number> notches in the front edge, so it can be told apart."""
    pts = [(0.0, 0.0)]
    for k in range(number):
        x = 2.0 + k * 2.6
        pts += [(x, 0.0), (x, 1.2), (x + 1.2, 1.2), (x + 1.2, 0.0)]
    pts += [(26.0, 0.0), (26.0, 26.0), (0.0, 26.0)]
    return loft([(0.0, pts), (h, pts)])


def cut_box(x0, y0, x1, y1, z1, z0=0.0, k=1.5, c=0.8):
    """Closed box from z0 to z1 with chamfered upright corners (k) and a chamfered top edge (c), on the bed also the
    bottom one. z0 > 0: it stands inside another body, so the two share no corner."""
    def ring(i):
        a, b, d, e = x0 + i, y0 + i, x1 - i, y1 - i
        return [(a + k, b), (d - k, b), (d, b + k), (d, e - k), (d - k, e), (a + k, e), (a, e - k), (a, b + k)]
    return loft(([(0.0, ring(c)), (c, ring(0))] if z0 == 0 else [(z0, ring(0))]) + [(z1 - c, ring(0)), (z1, ring(c))])


def retraction_posts(n, step_h, gap=30.0, side=12.0):
    """Two posts on a foot, a groove at the start of every section. The nozzle crosses the gap in every layer."""
    top = CALIB_BASE_H + n * step_h
    x, w = gap / 2, gap / 2 + side
    out = box_tris(-w - 6, -11, 0, w + 6, 11, CALIB_BASE_H)
    for a, b in ((-w, -x), (x, w)):
        out += box_tris(a + 0.4, -side / 2 + 0.4, 1, b - 0.4, side / 2 - 0.4, top)
        for i in range(n):
            z = CALIB_BASE_H + i * step_h
            out += box_tris(a, -side / 2, z + 0.4, b, side / 2, z + step_h)
    return out, top


def shrinkage_part(size=140.0, tall=120.0):
    """L with 15 mm wide arms, tested 2026-12-25: a 20 mm block on every arm (short measure), 20 mm high posts at the
    ends, a tall post with ribs in the corner. Long minus short cancels the constant error of the walls. Every measured
    face is 15 mm high or more (the slider of a caliper needs 5 mm above the table) with 25 mm free beside the blocks.
    Returns (mesh, position of the blocks)."""
    a = round((45 + size - 15 - 20) / 2, 1)


    def ell(i, k=1.5, w=15):  # outline of the L, i = inwards
        n = size - i
        return [(i + k, i), (n - k, i), (n, i + k), (n, w - i - k), (n - k, w - i), (w - i, w - i), (w - i, n - k), (w - i - k, n),
                (i + k, n), (i, n - k), (i, i + k)]
    out = loft([(0.0, ell(0.8)), (0.8, ell(0)), (4.2, ell(0)), (5.0, ell(0.8))])
    out += cut_box(a, 1, a + 20, 29, 15) + cut_box(1, a, 29, a + 20, 15)
    out += cut_box(size - 15, 0, size, 15, 20, 1.0) + cut_box(0, size - 15, 15, size, 20, 1.5) + cut_box(0, 0, 15, 15, tall or 20, 2.0)
    if tall:
        for f in (lambda x, y: (x, y), lambda x, y: (y, x)):
            low, up = [[f(x, y) for x, y in ((12, 4), (e, 4), (e, 11), (12, 11))] for e in (45, 15)]
            if f(1, 0) == (0, 1):  # mirrored: keep the outline counter-clockwise
                low, up = low[::-1], up[::-1]
            out += loft([(4.0, low), (5.0, low), (35.0, up)])
    # Marks on top of the arms: one bar = X, two bars = Y.
    m = (a + 20 + size - 15) / 2
    out += box_tris(m - 1, 4, 4, m + 1, 11, 5.6)
    for d in (-3, 3):
        out += box_tris(4, m + d - 1, 4, 11, m + d + 1, 5.6)
    return out, a


def retraction_events(lines):
    """[(z, [line numbers that pull back], pulled mm, line number that gives back or None)] of the print itself (relative E,
    without start and end G-code). A wipe pulls back in several moves, they belong together."""
    out, cur, z, on = [], None, 0.0, False
    for i, ln in enumerate(lines):
        if ln.startswith(";Z:"):
            z, on = float(ln[3:]), True
        elif on and ln.startswith(";TYPE:Custom"):
            break
        elif on and ln[:2] in ("G1", "G2", "G3"):
            q = re.match(r"G[123] (?:[^;]*? )?E(-?\d*\.?\d+)", ln)
            e = float(q.group(1)) if q else 0.0
            if e < 0:
                cur = cur or [z, [], 0.0, None]
                cur[1].append(i)
                cur[2] -= e
            elif e > 0 and cur:
                cur[3] = i
                out.append(tuple(cur))
                cur = None
    return out + ([tuple(cur)] if cur else [])


def set_retractions(src, dest, bands):
    """Copy a sliced G-code; every retraction that starts inside a band (z_from, z_to, mm) gets that length, pulled
    back and given back alike. Paths, speeds and the printed filament stay."""
    lines = Path(src).read_text(encoding="utf-8", errors="replace").split("\n")
    put = lambda i, f: lines.__setitem__(i, re.sub(r"E(-?\d*\.?\d+)", lambda q: f"E{f(float(q.group(1))):.5f}", lines[i], count=1))
    for z, back, mm, give in retraction_events(lines):
        v = next((v for a, b, v in bands if a < z <= b + 1e-6), None)
        if v is None:
            continue
        for i in back:
            put(i, lambda e: e * v / mm)
        if give is not None:
            put(give, lambda e: e - mm + v)  # keeps an extra amount set in the profile
    Path(dest).write_text("\n".join(lines), encoding="utf-8", newline="\n")


def measure_retractions(path, bands):
    """Per band (length, number of retractions) found in the file; length None if they are not all alike."""
    got = [collections.Counter() for _ in bands]
    for z, back, mm, give in retraction_events(Path(path).read_text(encoding="utf-8", errors="replace").split("\n")):
        i = next((i for i, (a, b, _) in enumerate(bands) if a < z <= b + 1e-6), None)
        if i is not None:
            got[i][round(mm, 3)] += 1
    return [(next(iter(c)) if len(c) == 1 else None, sum(c.values())) for c in got]


def measure_outline(path, x0, y0, size, block):
    """Sizes of the sliced shrinkage part in the order of the reading: outer edge of the outer walls 7 to 13 mm above
    the bed, heights = last printed layer there."""
    box = {k: [9e9, -9e9] for k in ("xl", "xs", "yl", "ys", "wx", "wy")}
    top = {"tall": 0.0, "px": 0.0, "py": 0.0}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for m in gcode_moves(fh):
            if not _printing(m) or m.feature == "Skirt/Brim":
                continue
            x, y = m.x - x0, m.y - y0
            for k, inside in (("tall", x < 15 and y < 15), ("px", x > size - 15), ("py", y > size - 15)):
                if inside:
                    top[k] = max(top[k], m.z)
            if m.feature != "External perimeter" or not 7 < m.z < 13:
                continue
            for px, py in ((x, y), (x - m.dx, y - m.dy)):
                for k, v, inside in (("xl", px, py < 15), ("yl", py, px < 15), ("xs", px, py > 16 and px > 30), ("ys", py, px > 16 and py > 30),
                                     ("wx", py, px > size - 15), ("wy", px, py > size - 15)):
                    if inside:
                        box[k][0], box[k][1] = min(box[k][0], v - m.width / 2), max(box[k][1], v + m.width / 2)
    s = {k: b - a for k, (a, b) in box.items()}
    return [round(v, 3) for v in (s["xl"], s["xs"], s["yl"], s["ys"], top["tall"], top["px"], top["py"], s["wx"], s["wy"])]


def shrinkage_from(values, size, tall):
    """Shrinkage in % from caliper values (order as in CALIB_READ). Long minus short per axis. The blocks read too large
    easily (caliper at an angle, seam); if they do not fit the posts, the posts are the short measure."""
    v = [None if x is None else to_float(x, "values") for x in values]
    n, short = 9 if tall else 6, 6 if tall else 4
    if len(v) not in (short, n) or any(x is None for x in v):
        raise ValueError(f"values: {short} or {n} numbers in the order of the instructions" + ("" if tall else " (without 5 to 7)"))
    if tall:
        z, xy, w = v[4:7], v[:4], v[7:9] if len(v) == 9 else None
    else:
        z, xy, w = None, v[:4], v[4:6] if len(v) == 6 else None
    want = [size, 20, size, 20] + ([tall, 20] if tall else [])
    for x, t in zip(xy + (z[:2] if z and len(z) > 1 else z or []), want):
        if abs(x - t) > max(1.0, 0.03 * t):
            raise ValueError(f"{x:g} mm does not fit the target {t:g} mm: check the order of the values")
    out, notes = {}, []
    # The width of the X arm post is measured in Y and the other way round.
    for ax, long_, block, post in (("X", xy[0], xy[1], w and w[1]), ("Y", xy[2], xy[3], w and w[0])):
        ref, t = block, 20.0
        if post and abs((block - 20) - (post - 15)) > 0.08:
            ref, t = post, 15.0
            notes.append(f"{ax}: the block ({block:g}) does not fit the post ({post:g}), the post was used; measure the block again and take the "
                         "smallest value")
        out[ax] = ((size - t) - (long_ - ref)) / (size - t) * 100
        out[ax + "_range"] = CALIB_READING * math.sqrt(2) / (size - t) * 100
    if z:
        ref = sum(z[1:]) / len(z[1:])
        out["Z"] = ((tall - 20) - (z[0] - ref)) / (tall - 20) * 100
        out["Z_range"] = CALIB_READING * math.sqrt(2) / (tall - 20) * 100
        if len(z) > 2 and abs(z[1] - z[2]) > 0.05:
            notes.append(f"the two short posts differ ({z[1]:g} / {z[2]:g}): brim left on the bottom?")
    xy_val = (out["X"] + out["Y"]) / 2
    xy_rng = max(out["X_range"] / math.sqrt(2), abs(out["X"] - out["Y"]) / 2)
    rows = [{"direction": "XY", "shrinkage_pct": round(xy_val, 2), "range_95": [round(xy_val - xy_rng, 2), round(xy_val + xy_rng, 2)],
             "X": round(out["X"], 2), "Y": round(out["Y"], 2)}]
    if z:
        rows.append({"direction": "Z", "shrinkage_pct": round(out["Z"], 2), "range_95": [round(out["Z"] - out["Z_range"], 2), round(out["Z"] + out["Z_range"], 2)]})
    if abs(out["X"] - out["Y"]) > 0.15:
        notes.append("X and Y differ clearly: that points to the printer or the measuring, PrusaSlicer has only one value for both")
    settings = {}
    for row, key in zip(rows, ("filament_shrinkage_compensation_xy", "filament_shrinkage_compensation_z")):
        # Only what the caliper really shows: with 0 inside the range the compensation stays off.
        proven = row["range_95"][0] > 0
        row["recommended"] = f"{row['shrinkage_pct'] if proven else 0:g}%"
        row["why"] = "clearly measured" if proven else "part is not smaller than the model" if row["shrinkage_pct"] <= 0 else "within the accuracy of the caliper: leave it off"
        settings[key] = row["recommended"]
    return rows, settings, notes


def rewrite_steps(src, dest, bands, kind, fil_area):
    """Copy a sliced tower with the values of bands [(z_from, z_to, value)] applied. flow: the speed
    lines ('G1 F...') of the walls; temperature: M104, pressure_advance: M572 at the first layer of a band.
    After a pressure advance test the file's own value (else 0) is set again if its end G-code does not."""
    # Pass 1: filament per mm of the walls, per layer (needed to turn a flow into a speed).
    per_mm = {}
    if kind == "max_flow":
        acc = {}
        with open(src, encoding="utf-8", errors="replace") as fh:
            for m in gcode_moves(fh):
                if _printing(m) and "erimeter" in m.feature and m.length > 2:
                    a = acc.setdefault(m.layer, [0.0, 0.0])
                    a[0] += m.de
                    a[1] += m.length
        per_mm = {k: v[0] / v[1] * fil_area for k, v in acc.items()}
    band_of = lambda z: next((i for i, (a, b, _) in enumerate(bands) if a < z <= b + 1e-6), None)
    layer, feat, cur, last, wait = 0, "", None, None, False
    own_pa, reset = "S0", kind != "pressure_advance"
    with open(src, encoding="utf-8", errors="replace") as fh, open(dest, "x", encoding="utf-8", newline="\n") as out:
        for ln in fh:
            if ln.startswith(";LAYER_CHANGE"):
                layer += 1
            elif ln.startswith(";TYPE:"):
                feat = ln[6:].strip()
            elif ln.startswith(";Z:"):
                cur, wait = band_of(float(ln[3:])), True
            elif kind == "max_flow" and cur is not None and "erimeter" in feat and re.match(r"G1 F[\d.]+\s*(;.*)?$", ln):
                area = per_mm.get(layer)
                if area:
                    ln = f"G1 F{bands[cur][2] / area * 60:.0f}\n"
            out.write(ln)
            if wait and kind == "temperature" and cur is not None and cur != last:
                out.write(f"M104 S{bands[cur][2]:g} ; SliceMate step {cur + 1}\n")
                last = cur
            elif wait and kind == "pressure_advance" and cur is not None and cur != last:
                out.write(f"M572 S{bands[cur][2]:g} ; SliceMate step {cur + 1}\n")
                last = cur
            elif not reset and ln.startswith("M572 "):
                own_pa, reset = (ln[5:].split(";")[0].strip(), False) if last is None else (own_pa, True)
            elif not reset and last is not None and ln.startswith("; filament used [mm]"):
                out.write(f"M572 {own_pa} ; SliceMate: value from before the test\n")
                reset = True
            wait = False
        if not reset:
            out.write(f"M572 {own_pa} ; SliceMate: value from before the test\n")


def scale_tiles(src, dest, boxes, factors, first_layer=False):
    """Copy a sliced G-code with the extruded amount inside each box (x0, y0, x1, y1) times its factor, from the
    second layer on (the first one must stick the same everywhere); first_layer=True: only in the first layer
    (first layer test). Speeds, paths, heights and retractions stay."""
    lines = Path(src).read_text(encoding="utf-8", errors="replace").split("\n")
    for m in gcode_moves(lines):
        if (m.layer != 1 if first_layer else m.layer < 2) or m.de <= 0 or not (m.dx or m.dy):
            continue
        i = next((k for k, b in enumerate(boxes) if b[0] <= m.x <= b[2] and b[1] <= m.y <= b[3]), None)
        if i is not None:
            code, c, note = lines[m.line - 1].partition(";")
            lines[m.line - 1] = re.sub(r"E(\d*\.?\d+)", lambda q: f"E{float(q.group(1)) * factors[i]:.5f}", code) + c + note
    Path(dest).write_text("\n".join(lines), encoding="utf-8", newline="\n")


def sequential_slots(cfg, size, grow=0.0):
    """Places for parts of size (w, d) that are printed one after another (complete_objects): lower left
    corners (x, y) in reading order, back row first, left to right. Between two parts stays the head's
    clearance radius of the print settings plus CALIB_BLOCK['margin']; grow = what a raft or brim adds on
    each side, kept CALIB_BLOCK['edge'] away from the edge of the bed. PrusaSlicer's command line does not
    check collisions of the head with finished parts (seen 2026-12-26), so the places are set here."""
    radius = cfg_num(cfg, "extruder_clearance_radius", 0) or 0
    if radius <= 0:
        raise ValueError("printing one part after another needs Print Settings > Output options > Extruder clearance radius")
    bed, (w, d), keep = bed_rect(cfg), size, 2 * (CALIB_BLOCK["edge"] + grow)
    px, py = w + radius + CALIB_BLOCK["margin"], d + radius + CALIB_BLOCK["margin"]
    count = lambda room, part, pitch: int((room - part) / pitch + 1e-9) + 1 if room >= part else 0
    cols, rows = count(bed[2] - bed[0] - keep, w, px), count(bed[3] - bed[1] - keep, d, py)
    ox = (bed[0] + bed[2] - ((cols - 1) * px + w)) / 2
    oy = (bed[1] + bed[3] - ((rows - 1) * py + d)) / 2
    return [(ox + c * px, oy + (rows - 1 - r) * py) for r in range(rows) for c in range(cols)]


def scale_blocks(src, dest, boxes, factors):
    """Copy a sliced G-code with the extruded amount of the part inside each box (x0, y0, x1, y1) times its
    factor, in every layer of the part. Its raft (CALIB_SUPPORT) stays as sliced, so every block stands on the
    same base. Speeds, paths, heights and retractions stay."""
    lines = Path(src).read_text(encoding="utf-8", errors="replace").split("\n")
    for m in gcode_moves(lines):
        if not m.layer or m.de <= 0 or not (m.dx or m.dy) or m.feature in CALIB_SUPPORT or m.feature in ("Custom", "Skirt/Brim"):
            continue
        i = next((k for k, b in enumerate(boxes) if b[0] <= m.x <= b[2] and b[1] <= m.y <= b[3]), None)
        if i is not None:
            code, c, note = lines[m.line - 1].partition(";")
            lines[m.line - 1] = re.sub(r"E(\d*\.?\d+)", lambda q: f"E{float(q.group(1)) * factors[i]:.5f}", code) + c + note
    Path(dest).write_text("\n".join(lines), encoding="utf-8", newline="\n")


def measure_blocks(path, boxes):
    """Per box: (filament of the raft, filament of the part, first line, last line of its extrusions, top Z)."""
    out = [[0.0, 0.0, None, None, 0.0] for _ in boxes]
    with open(path, encoding="utf-8", errors="replace") as fh:
        for m in gcode_moves(fh):
            if m.layer and m.de > 0 and (m.dx or m.dy) and m.feature not in ("Custom", "Skirt/Brim"):
                i = next((k for k, b in enumerate(boxes) if b[0] <= m.x <= b[2] and b[1] <= m.y <= b[3]), None)
                if i is not None:
                    o = out[i]
                    o[m.feature not in CALIB_SUPPORT] += m.de
                    o[2], o[3], o[4] = m.line if o[2] is None else o[2], m.line, max(o[4], m.z)
    return [tuple(o) for o in out]


def filament_keys(cfg):
    """Names of the settings in cfg that belong to the filament preset: exactly those of the filament preset selected in
    PrusaSlicer when the presets are read (CONFIG_FROM_PRESETS), else by name (filament_*, FILAMENT_BY_NAME)."""
    if CONFIG_FROM_PRESETS:
        try:
            base = Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
            own = {k for k in full_preset("filament", selected_presets(base)["filament"], base)[0] if k in cfg}
            if own:
                return own - set(FILAMENT_META)
        except Exception:
            pass  # no presets to read: by name
    return {k for k in cfg if k.startswith("filament_") or k in FILAMENT_BY_NAME} - set(FILAMENT_META)


def filament_changes(before, after, keys):
    """{setting: [value before, value after]} for the filament settings that differ between two configs. Numbers are
    compared as numbers ("0.2" = ".2"), everything else as text."""
    out = {}
    for k in sorted(keys):
        a, b = str(before.get(k, "")).strip(), str(after.get(k, "")).strip()
        if a != b:
            try:
                same = [float(x) for x in a.split(",")] == [float(x) for x in b.split(",")]
            except ValueError:
                same = False
            if not same:
                out[k] = [a, b]
    return out


def blocks_one_by_one(measured):
    """True when every box was printed completely before the next one started (sequential printing)."""
    spans = sorted((o[2], o[3]) for o in measured if o[2] is not None)
    return len(spans) == len(measured) and all(a[1] < b[0] for a, b in zip(spans, spans[1:]))


def first_layer_offset(percent, layer_h):
    """Change of the Z offset (mm) that presses a first layer of layer_h on as much as percent more filament
    does: the same amount in a lower gap. More filament = nozzle closer = negative."""
    return round(layer_h * (1 / (1 + percent / 100) - 1), 3)


def measure_tiles(path, boxes):
    """[(filament of the first layer, filament of the other layers)] in mm per box."""
    out = [[0.0, 0.0] for _ in boxes]
    with open(path, encoding="utf-8", errors="replace") as fh:
        for m in gcode_moves(fh):
            if m.layer and m.de > 0 and (m.dx or m.dy):
                i = next((k for k, b in enumerate(boxes) if b[0] <= m.x <= b[2] and b[1] <= m.y <= b[3]), None)
                if i is not None:
                    out[i][m.layer > 1] += m.de
    return out


def set_pressure_advance(path, value):
    """Print a sliced ASCII G-code with this pressure advance: the M572 lines before the first layer get
    the value; without one it is added there and set back to 0 at the end."""
    lines = Path(path).read_text(encoding="utf-8", errors="replace").split("\n")
    top = next(i for i, ln in enumerate(lines) if ln.startswith(";LAYER_CHANGE"))
    own = [i for i in range(top) if lines[i].startswith("M572 ")]
    for i in own:
        lines[i] = f"M572 S{value:g} ; SliceMate: calibration result"
    if not own:
        end = next((i for i, ln in enumerate(lines) if ln.startswith("; filament used [mm]")), len(lines))
        lines.insert(end, "M572 S0 ; SliceMate: back to the default")
        lines.insert(top, f"M572 S{value:g} ; SliceMate: calibration result")
    Path(path).write_text("\n".join(lines), encoding="utf-8", newline="\n")


def measure_steps(path, bands, kind, fil_area):
    """What the finished file really does per band: median wall flow (mm3/s) and speed, or the
    temperature / pressure advance active there (None if a band has several pressure advance values)."""
    got = [[] for _ in bands]
    band_of = lambda z: next((i for i, (a, b, _) in enumerate(bands) if a < z <= b + 1e-6), None)
    if kind == "pressure_advance":  # the value that is active at every printed move of a band
        z, val = None, None
        with open(path, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                if ln.startswith(";Z:"):
                    z = float(ln[3:])
                elif ln.startswith("M572 "):
                    m = re.search(r" S([\d.]+)", ln.split(";")[0])
                    val = float(m.group(1)) if m else val
                elif z is not None and re.match(r"G[123] [^;]*[XY][^;]*E\.?\d", ln) and band_of(z) is not None:
                    if val not in got[band_of(z)]:
                        got[band_of(z)].append(val)
        return [(g[0], None) if len(g) == 1 else (None, None) for g in got]
    if kind == "temperature":
        z = None
        with open(path, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                if ln.startswith(";Z:"):
                    z = float(ln[3:])
                elif ln.startswith("M104 S") and z is not None and band_of(z) is not None:
                    got[band_of(z)].append((float(re.match(r"M104 S([\d.]+)", ln).group(1)), None))
    else:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for m in gcode_moves(fh):
                i = band_of(m.z) if _printing(m) and "erimeter" in m.feature and m.length > 5 and m.f else None
                if i is not None:
                    got[i].append((m.de * fil_area * m.f / 60 / m.length, m.f / 60))
    return [sorted(g)[len(g) // 2] if g else (None, None) for g in got]


def calibration_build(kind, start=None, end=None, step=None, temperature=None, config=None, step_height=None,
                      speeds=None, flows=None, wait_s=110, found=None):
    """Write a ready-to-print calibration G-code: kind = max_flow (mm3/s, default 15-35 in 2.5 steps),
    temperature (deg C, default hot to cold around the config's value), pressure_advance (M572 S in s,
    default range by nozzle, 0-0.06 for 0.4 mm; pressure_lines = numbered lines on the bed, pressure_advance =
    tower), flow_tiles (numbered solid tiles with -6 to +6 % filament), flow_blocks (thick solid blocks on rafts, printed one
    after another, 5 % steps, as many as fit with the head clearance; step_height = thickness), retraction (two posts, mm rise per section),
    shrinkage (L to measure with a caliper; end = arm length, default 140 mm, start = tall post, default 120 mm, 0 = without),
    first_layer (one-layer tiles with -10 to +10 % filament; the nozzle height is never changed) or
    ironing (tiles: speeds x flows). Returns file, steps with heights and how to read the print.
    found = results of earlier tests that this one is printed with (see calib_found)."""
    kind = {"flow": "max_flow", "temp": "temperature", "pa": "pressure_lines", "lines": "pressure_lines", "pressure_tower": "pressure_advance", "tiles": "flow_tiles", "blocks": "flow_blocks", "flow_precise": "flow_blocks", "stringing": "retraction", "first": "first_layer", "firstlayer": "first_layer"}.get(str(kind).lower(), str(kind).lower())
    if kind not in ("max_flow", "temperature", "pressure_lines", "pressure_advance", "flow_tiles", "flow_blocks", "retraction", "shrinkage", "ironing", "first_layer"):
        raise ValueError("kind must be max_flow, temperature, pressure_lines, pressure_advance (tower), flow_tiles, flow_blocks, retraction, shrinkage, first_layer or ironing")
    base = Path(config) if config and Path(config).exists() else \
        (PROFILE_DIR / f"{_safe_name(config)}.ini" if config else default_config())
    cfg, _ = read_config_file(base)
    first = lambda key, d: cfg_num({key: str(cfg.get(key, "")).split(",")[0]}, key, d)
    # The newest export may belong to another nozzle (found 2026-12-24: a 0.4 mm file in Downloads while
    # the printer has 0.6 mm). A calibration with the wrong nozzle would give a wrong limit.
    want, have, nozzle_check = first("nozzle_diameter", 0.4), None, "printer not reachable: nozzle not compared"
    try:
        have = _p_num(prusalink_get("/api/v1/info").get("nozzle_diameter"))
    except Exception:
        pass
    if have is not None:
        if abs(have - want) > 0.01:
            return {"ok": False, "error": f"the settings come from {base.name}, sliced for a {want:g} mm nozzle, but the printer has {have:g} mm: "
                                          "give config = a G-code / .3mf / .ini sliced for the installed nozzle", "config": str(base)}
        nozzle_check = f"printer and settings: {have:g} mm"
    fil_area = math.pi * (first("filament_diameter", 1.75) / 2) ** 2
    if kind == "flow_blocks":  # only the presets count: nothing of a running calibration, no own temperature
        if temperature is not None:
            raise ValueError("flow_blocks always prints with the temperature of the filament preset; change it there")
        found = {}
    found = dict(found or {})
    if temperature is None:
        temperature = found.get("temperature")
    temp = to_float(temperature, "temperature") if temperature is not None else first("temperature", 215)
    if not 170 <= temp <= CALIB_MAX_TEMP:
        raise ValueError(f"temperature must be 170-{CALIB_MAX_TEMP} deg C")
    # Nothing may slow the test down or add material of its own.
    common = {"ironing": "off", "support_material": "off", "complete_objects": "off", "raft_layers": "0",
              "fuzzy_skin": "None", "skirts": "0", "brim_width": "4", "spiral_vase": "off"}
    common = {k: v for k, v in common.items() if k in cfg}
    plan = {"kind": kind, "config": str(base), "nozzle_check": nozzle_check, "filament": (cfg.get("filament_settings_id") or "").strip('"'),
            "nozzle_mm": first("nozzle_diameter", 0.4), "layer_height_mm": first("layer_height", 0.2)}
    objects, per_object, slots, grow, h = [], {}, None, 0.0, to_float(step_height, "step_height") if step_height is not None else None
    if h is not None and not 4 <= h <= 20:
        raise ValueError("step_height must be 4-20 mm")
    if kind == "max_flow":
        vals = _steps(15 if start is None else start, 35 if end is None else end, 2.5 if step is None else step, "max_flow")
        if vals[0] > vals[-1] or not 2 <= vals[0] or vals[-1] > CALIB_MAX_FLOW:
            raise ValueError(f"max_flow must rise, within 2-{CALIB_MAX_FLOW} mm3/s")
        h = h or 6.0
        mesh, top = flow_tower(len(vals), h)
        objects = [("flow_tower", mesh)]
        over = {**common, "spiral_vase": "on", "perimeters": "1", "top_solid_layers": "0", "fill_density": "0%", "thin_walls": "off",
                "bottom_solid_layers": "3", "filament_max_volumetric_speed": "0", "max_volumetric_speed": "0",
                "slowdown_below_layer_time": "0", "enable_dynamic_overhang_speeds": "off", "temperature": f"{temp:g}"}
        # Thick, wide lines: the melt limit is a volume per second, so the same flow is reached at a
        # moderate speed and the printer's acceleration does not hide the result.
        noz = first("nozzle_diameter", 0.4)
        lh = round(min(0.5 * noz, first("max_layer_height", 0) or 0.75 * noz), 2)
        width = f"{1.25 * noz:.2f}"
        over.update(layer_height=f"{lh:g}", external_perimeter_extrusion_width=width, perimeter_extrusion_width=width)
        plan["layer_height_mm"], plan["line_width_mm"] = lh, float(width)
        if temperature is not None:
            over["first_layer_temperature"] = f"{temp:g}"
    elif kind == "temperature":
        hot, cold = min(CALIB_MAX_TEMP, temp + 15), max(170, temp - 20)
        vals = _steps(hot if start is None else start, cold if end is None else end, 5 if step is None else step, "temperature")
        if min(vals) < 170 or max(vals) > CALIB_MAX_TEMP:
            raise ValueError(f"temperatures must be 170-{CALIB_MAX_TEMP} deg C")
        h = h or 8.0
        if h < 7:
            raise ValueError("the temperature tower needs a step_height of at least 7 mm")
        mesh, top = temperature_tower(len(vals), h)
        objects = [("temperature_tower", mesh)]
        over = {**common, "temperature": f"{vals[0]:g}", "first_layer_temperature": f"{vals[0]:g}"}
    elif kind in ("pressure_advance", "pressure_lines"):
        now = active_pressure_advance(base, cfg)
        lo, hi, inc = pressure_range(plan["nozzle_mm"], now)
        plan["current_pressure_advance"] = now
        if start is not None or end is not None:  # own range: a step that fits it
            lo, hi = lo if start is None else to_float(start, "start"), hi if end is None else to_float(end, "end")
            inc = max(0.001, math.ceil((hi - lo) / 13 * 1000 - 1e-6) / 1000)
        vals = _steps(lo, hi, inc if step is None else step, "pressure_advance")
        if vals[0] > vals[-1] or vals[0] < 0 or vals[-1] > CALIB_MAX_PA:
            raise ValueError(f"pressure_advance must rise, within 0-{CALIB_MAX_PA}")
    if kind == "pressure_lines":
        if any(abs(v * 1000 - round(v * 1000)) > 1e-6 for v in vals):
            raise ValueError("line test: start and step must be multiples of 0.001 (the lines are numbered in thousandths)")
        noz = plan["nozzle_mm"]
        lh = first("first_layer_height", 0.2)
        lh = lh if 0.1 <= lh <= 0.75 * noz else round(0.4 * noz, 2)
        plan["layer_height_mm"] = lh
        size = (2 * CALIB_LINES["slow"] + CALIB_LINES["fast"] + 27, (len(vals) - 1) * CALIB_LINES["pitch"] + 25)
        objects = [("frame", frame(*size, 3 * noz, lh))]
        # Printed on the bed, but at the temperature of the other layers: that is what the value is for.
        over = {**common, "brim_width": "0", "first_layer_height": f"{lh:g}", "temperature": f"{temp:g}", "first_layer_temperature": f"{temp:g}",
                "perimeters": "2", "fill_density": "0%", "seam_position": "Rear"}
    elif kind == "pressure_advance":
        h = h or 5.0
        mesh, top = pressure_tower(len(vals), h)
        objects = [("pressure_tower", mesh)]
        # The user's own speeds, line widths and layer height stay: the corners must look as in a real print.
        over = {**common, "perimeters": "2", "top_solid_layers": "0", "bottom_solid_layers": "3", "fill_density": "0%", "seam_position": "Rear",
                "extra_perimeters": "off", "extra_perimeters_on_overhangs": "off", "ensure_vertical_shell_thickness": "Disabled",
                "scarf_seam_placement": "Nowhere", "enable_dynamic_overhang_speeds": "off", "temperature": f"{temp:g}"}
        if temperature is not None:
            over["first_layer_temperature"] = f"{temp:g}"
    elif kind == "flow_tiles":
        vals = _steps(-6 if start is None else start, 6 if end is None else end, 2 if step is None else step, "flow_tiles")
        if vals[0] > vals[-1] or vals[0] < -20 or vals[-1] > 20 or len(vals) > 9:
            raise ValueError("flow_tiles: change of the flow in %, rising, within -20 to 20, at most 9 tiles")
        if first("use_relative_e_distances", 1) != 1:
            raise ValueError("flow_tiles needs relative E distances (Printer Settings > General)")
        plan["extrusion_multiplier"] = to_float(found.get("extrusion_multiplier") or first("extrusion_multiplier", 1), "extrusion_multiplier")
        lh = plan["layer_height_mm"]
        tall = round(first("first_layer_height", 0.2) + max(5, math.ceil(1.2 / lh)) * lh, 3)
        objects = [(f"tile_{i}", ironing_tile(i, tall)) for i in range(1, len(vals) + 1)]
        # Solid, so that a wrong amount adds up to the top; the top surface itself as in the user's prints.
        over = {**common, "brim_width": "0", "temperature": f"{temp:g}", "fill_density": "100%", "fill_pattern": "Rectilinear",
                "top_solid_layers": "3", "bottom_solid_layers": "3"}
        # The slicer's flow limit does not count the multiplier: the fullest tile runs above it (seen 2026-12-26: 21.4 at a limit of 20).
        limit = to_float(found.get("filament_max_volumetric_speed") or first("filament_max_volumetric_speed", 0), "filament_max_volumetric_speed")
        fullest = plan["extrusion_multiplier"] * (1 + vals[-1] / 100)
        if limit and fullest > 1:
            plan["flow_note"] = (f"the fullest tile ({fullest:.4g}) can reach {limit * fullest:.1f} mm3/s, above the filament's limit of {limit:g}: "
                                 "as a real print with that multiplier would. The risk report names it; a rough top there can come from the limit")
    elif kind == "flow_blocks":
        if first("use_relative_e_distances", 1) != 1:
            raise ValueError("flow_blocks needs relative E distances (Printer Settings > General)")
        # Only the presets count here (user's rule of 2026-12-26): no value of a running calibration, no own temperature.
        temp = first("temperature", 215)
        h = h or CALIB_BLOCK["height"]
        if h > 10:
            raise ValueError("flow_blocks: step_height = thickness of a block, 4-10 mm")
        lh, rafts = plan["layer_height_mm"], CALIB_BLOCK["raft_layers"]
        # Sequential printing: the parts must stay below the gantry, and apart by the head's clearance radius.
        tall, clear = round(h + (rafts + 2) * max(lh, 0.3), 2), first("extruder_clearance_height", 0)
        if not clear or tall >= clear:
            raise ValueError(f"flow_blocks: a block with its raft is about {tall:g} mm tall, the extruder clearance height of the print settings is {clear:g} mm")
        grow = first("raft_expansion", 1.5) + first("raft_first_layer_expansion", 3)  # how far the raft reaches beyond the block (measured in a real slice)
        slots = sequential_slots(cfg, (CALIB_BLOCK["side"], CALIB_BLOCK["side"]), grow)
        fit = min(len(slots), CALIB_BLOCK["max"])
        radius = first("extruder_clearance_radius", 0)
        # The row is built around a multiplier of 1.0, whatever the preset holds; the last place belongs to the block
        # with the preset's own value (user's rule of 2026-12-26). Values = deviation from 1.0 in %.
        mult_now = to_float(first("extrusion_multiplier", 1), "extrusion_multiplier")
        room = fit - 1
        if start is None and end is None:
            inc, n = abs(to_float(step, "step")) if step is not None else CALIB_BLOCK["step"], room if room % 2 else room - 1  # odd: 1.0 in the middle
            if n < 3 or inc == 0:
                raise ValueError(f"flow_blocks: only {fit} blocks fit on this bed with a clearance radius of {radius:g} mm; at least 4 are needed (use flow_tiles)")
            vals = [round(inc * (k - (n - 1) / 2), 4) for k in range(n)]
        else:
            vals = _steps(-10 if start is None else start, 10 if end is None else end, CALIB_BLOCK["step"] if step is None else step, "flow_blocks")
            if len(vals) > room:
                raise ValueError(f"flow_blocks: {len(vals)} blocks wanted, {room} fit beside the block with the preset's value, on this bed with a clearance "
                                 f"radius of {radius:g} mm (printed one after another)")
        if vals[0] > vals[-1] or vals[0] < -20 or vals[-1] > 20:
            raise ValueError("flow_blocks: deviation from a multiplier of 1.0 in %, rising, within -20 to 20")
        mult_set = [round(1 + v / 100, 4) for v in vals] + [mult_now]  # the multiplier every block is printed with
        vals = vals + [round((mult_now - 1) * 100, 4)]
        plan["extrusion_multiplier"] = mult_now
        plan.update(block_mm=h, raft_layers=rafts, places=fit, clearance_radius_mm=radius, sequential=True, reference_block=len(vals), multipliers=mult_set)
        objects = [(f"block_{i}", ironing_tile(i, h)) for i in range(1, len(vals) + 1)]
        # Solid and thick, so that a wrong amount adds up to the top; on a raft, so that the first layer and the
        # Z offset have no part in it; one after another, as single parts are printed. Speeds, cooling, widths
        # and the top surface are the user's own.
        # None of these is a setting of the filament preset; the finished file is compared with the preset (filament_changes).
        over = {**common, "brim_width": "0", "fill_density": "100%", "fill_pattern": "Rectilinear", "perimeters": "1",
                "top_solid_layers": "3", "bottom_solid_layers": "3", "complete_objects": "on", "raft_layers": str(rafts)}
        # A raft gap above the support gap makes PrusaSlicer report an "empty layer" under every block (real slice, 2026-12-26).
        gap_raft, gap_support = first("raft_contact_distance", 0.1), first("support_material_contact_distance", 0.2)
        if gap_support and gap_raft > gap_support:
            over["raft_contact_distance"] = f"{gap_support:g}"
        # The filament's own flow limit stays: a block above 1.0 then runs above it, exactly as a print with that multiplier
        # would (the slicer's limit does not count the multiplier; real slice of 2026-12-26: 1.111 at a limit of 20 = 22.2 mm3/s).
        limit = first("filament_max_volumetric_speed", 0)
        if limit and max(mult_set) > 1:
            plan["flow_note"] = (f"the fullest block ({max(mult_set):g}) can reach {limit * max(mult_set):.1f} mm3/s, above the filament's limit of {limit:g}: "
                                 "as a real print with that multiplier would. The risk report names it; a rough top there can come from the limit")
    elif kind == "retraction":
        if first("use_relative_e_distances", 1) != 1 or first("use_firmware_retraction", 0) == 1:
            raise ValueError("retraction needs relative E distances and no firmware retraction (Printer Settings > General)")
        now = next((x for x in (cfg_num(cfg, "filament_retract_length"), first("retract_length", 0.7)) if x is not None), 0.7)
        plan["current_retraction"] = now
        inc = to_float(step, "step") if step is not None else 0.2 if now <= 2 else 0.5
        lo = max(inc, round(now - inc, 2)) if start is None else to_float(start, "start")
        vals = _steps(lo, lo + 6 * inc if end is None else end, inc, "retraction")
        cap = 2.5 if now <= 2 else 8.0  # direct drive: long retractions pull soft filament into the cold end
        if vals[0] > vals[-1] or vals[0] < 0 or vals[-1] > cap:
            raise ValueError(f"retraction must rise, within 0-{cap:g} mm for this printer")
        h = h or 4.0
        mesh, top = retraction_posts(len(vals), h)
        objects = [("retraction_posts", mesh)]
        over = {**common, "brim_width": "0", "temperature": f"{temp:g}", "avoid_crossing_perimeters": "off"}
    elif kind == "shrinkage":
        size, tall = 140.0 if end is None else to_float(end, "end"), 120.0 if start is None else to_float(start, "start")
        if not 100 <= size <= 200 or tall and not 60 <= tall <= 220:
            raise ValueError("shrinkage: end = arm length 100-200 mm, start = height of the tall post 60-220 mm or 0")
        bed = bed_rect(cfg)
        if size + 24 > min(bed[2] - bed[0], bed[3] - bed[1]):
            raise ValueError(f"an arm length of {size:g} mm does not fit the bed")
        mesh, block = shrinkage_part(size, tall)
        plan.update(arm_mm=size, tall_mm=tall)
        objects = [("shrinkage_part", mesh)]
        over = {**common, "brim_width": "10", "temperature": f"{temp:g}", "filament_shrinkage_compensation_xy": "0%",
                "filament_shrinkage_compensation_z": "0%", "xy_size_compensation": "0"}
    elif kind == "first_layer":
        vals = _steps(-10 if start is None else start, 10 if end is None else end, 5 if step is None else step, "first_layer")
        if vals[0] > vals[-1] or vals[0] < -20 or vals[-1] > 20 or not 3 <= len(vals) <= 9:
            raise ValueError("first_layer: change of the filament amount in %, rising, within -20 to 20, 3 to 9 tiles")
        if first("use_relative_e_distances", 1) != 1:
            raise ValueError("first_layer needs relative E distances (Printer Settings > General)")
        lh = first("first_layer_height", 0.2)
        if not 0.1 <= lh <= 0.75 * plan["nozzle_mm"]:
            raise ValueError("first_layer needs a first layer height in mm (not in %), between 0.1 mm and 75 % of the nozzle")
        plan.update(layer_height_mm=lh, z_offset=first("z_offset", 0))
        # One layer, printed exactly as the user's first layer: height, width, speed and temperature stay.
        objects = [(f"tile_{i}", ironing_tile(i, lh)) for i in range(1, len(vals) + 1)]
        over = {**common, "brim_width": "0", "bottom_solid_layers": "1", "top_solid_layers": "1"}
    elif kind == "ironing":
        sp = [to_float(v, "speeds") for v in (speeds or (30, 60, 90))]
        fl = [to_float(v, "flows") for v in (flows or (10, 15, 20))]
        if not all(5 <= v <= 300 for v in sp) or not all(2 <= v <= 50 for v in fl) or not 2 <= len(sp) * len(fl) <= 9:
            raise ValueError("ironing: speeds 5-300 mm/s, flows 2-50 %, 2 to 9 tiles (speeds x flows)")
        vals = [(s, f) for f in fl for s in sp]
        objects = [(f"tile_{i}", ironing_tile(i)) for i in range(1, len(vals) + 1)]
        per_object = {i: {"ironing_speed": f"{s:g}", "ironing_flowrate": f"{f:g}%"} for i, (s, f) in enumerate(vals)}
        over = {**common, "ironing": "on", "ironing_type": "All top surfaces", "temperature": f"{temp:g}", "brim_width": "0"}
    for k in ("filament_max_volumetric_speed", "extrusion_multiplier"):  # a test's own value wins (max_flow lifts the limit)
        if k in found:
            over = {k: found[k], **over}
    if found.get("filament_retract_length") is not None and kind != "retraction":
        over["filament_retract_length"] = f"{found['filament_retract_length']:g}"
    over = {k: v for k, v in over.items() if k in cfg}
    # 1. Project with the test bodies in the middle of the bed.
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="mcp_calib_"))
    try:
        prof = ini_profile("calib", str(base), over, validate=False, out_dir=tmp)
        bad = [s for s in prof["skipped"] if s["from"] == "overrides"]
        if bad:
            raise ValueError("config values not accepted: " + "; ".join(f"{s['key']}: {s['reason']}" for s in bad))
        _force_ini(prof["file"], SLICE_FORCED)
        full, _ = read_config_file(prof["file"])
        placed = []
        for nm, ts in objects:
            x0, y0 = min(p[0] for t in ts for p in t), min(p[1] for t in ts for p in t)
            placed.append((nm, [tuple((p[0] - x0, p[1] - y0, p[2]) for p in t) for t in ts]))
        sizes = [(max(p[0] for t in ts for p in t), max(p[1] for t in ts for p in t)) for _, ts in placed]
        if kind == "flow_blocks":  # one after another: places with the head clearance between them
            pos = slots[:len(placed)]
        elif kind in ("ironing", "flow_tiles", "first_layer"):  # keep the reading order: rows = flow, columns = speed
            bed, cols, pitch = bed_rect(full), len(sp) if kind == "ironing" else min(4, len(placed)), 32.0
            rows = -(-len(placed) // cols)
            ox = (bed[0] + bed[2] - (cols * pitch - 6)) / 2
            oy = (bed[1] + bed[3] - (rows * pitch - 6)) / 2
            pos = [(ox + (i % cols) * pitch, oy + (rows - 1 - i // cols) * pitch) for i in range(len(placed))]
        else:
            pos = arrange_shelf(sizes, bed_rect(full))
        proj = tmp / "calib.3mf"
        write_plate_3mf(proj, placed, [(i, x, y) for i, (x, y) in enumerate(pos)], full)
        if per_object:
            xml, objs = project_model(proj)
            conf = None
            for i, ch in per_object.items():
                conf = _object_config(conf, xml, objs[i], {k: to_ini_value(k, v, full.get(k))[0] for k, v in ch.items()})
            write_project_copy(proj, tmp / "calib2.3mf", {MODEL_CONFIG_FILE: conf})
            proj = tmp / "calib2.3mf"
        raw = tmp / "raw.gcode"
        r = slice_file(proj, None, None, wait_s=wait_s, dont_arrange=True, out=str(raw))
        if not r.get("ok") or r.get("state") != "done":
            return {"ok": False, "error": "slicing the test failed: " + str(r.get("error") or r.get("note") or r.get("verified")), "slice": r}
        # 2. Values per height, then the finished file is measured.
        CALIB_DIR.mkdir(exist_ok=True)
        dest = CALIB_DIR / f"{kind}_{_safe_name(plan['filament'])[:40]}_{time.strftime('%Y%m%d_%H%M%S')}.gcode"
        steps = []
        if found.get("pressure_advance") is not None and kind != "pressure_advance":
            set_pressure_advance(raw, found["pressure_advance"])
        if kind == "ironing":
            shutil.copyfile(raw, dest)
            seen = {}
            with open(dest, encoding="utf-8", errors="replace") as fh:
                for m in gcode_moves(fh):
                    if m.feature == "Ironing" and _printing(m) and m.f:
                        i = next((k for k, ((x, y), (w, d)) in enumerate(zip(pos, sizes)) if x - 1 <= m.x <= x + w + 1 and y - 1 <= m.y <= y + d + 1), None)
                        if i is not None:
                            seen.setdefault(i, collections.Counter())[round(m.f / 60)] += m.length
            for i, (s, f) in enumerate(vals):
                real = seen[i].most_common(1)[0][0] if i in seen else None
                steps.append({"tile": i + 1, "ironing_speed": s, "ironing_flowrate": f, "measured_speed": real, "ok": real is not None and abs(real - s) <= 1})
        elif kind == "flow_tiles":
            boxes = [(x - 1, y - 1, x + w + 1, y + d + 1) for (x, y), (w, d) in zip(pos, sizes)]
            scale_tiles(raw, dest, boxes, [1 + v / 100 for v in vals])
            for i, (v, a, b) in enumerate(zip(vals, measure_tiles(raw, boxes), measure_tiles(dest, boxes))):
                got = (b[1] / a[1] - 1) * 100 if a[1] else None
                steps.append({"tile": i + 1, "value": v, "extrusion_multiplier": round(plan["extrusion_multiplier"] * (1 + v / 100), 4),
                              "measured": None if got is None else round(got, 2), "ok": got is not None and abs(got - v) < 0.1 and abs(a[0] - b[0]) < 1e-6})
        elif kind == "flow_blocks":
            g = grow + 3
            boxes = [(x - g, y - g, x + w + g, y + d + g) for (x, y), (w, d) in zip(pos, sizes)]
            scale_blocks(raw, dest, boxes, [w / mult_now for w in mult_set])  # the file is sliced with the preset's multiplier
            before, after = measure_blocks(raw, boxes), measure_blocks(dest, boxes)
            apart = blocks_one_by_one(after)
            plan["one_by_one"] = apart
            written = read_config_file(dest)[0] or {}
            keys = filament_keys(cfg)
            absent = sorted(k for k in keys if k not in written)  # a setting this PrusaSlicer version does not write (or know)
            drift = filament_changes(cfg, written, keys - set(absent))
            plan["filament_settings"] = {"preset": plan["filament"], "compared": len(keys) - len(absent), "changed": drift, **({"not_in_file": absent} if absent else {})}
            same = not drift and len(keys) > len(absent)  # nothing differs, and there was something to compare
            for i, (v, a, b) in enumerate(zip(vals, before, after)):
                got = (b[1] / a[1] * mult_now - 1) * 100 if a[1] else None  # measured multiplier, as deviation from 1.0
                steps.append({"tile": i + 1, "value": v, "extrusion_multiplier": mult_set[i],
                              "measured": None if got is None else round(got, 2), "raft_mm": round(a[0], 1),
                              "ok": got is not None and abs(got - v) < 0.1 and a[0] > 0 and abs(a[0] - b[0]) < 1e-6 and apart and same,
                              **({"reference": True} if i == len(vals) - 1 else {})})
        elif kind == "first_layer":
            boxes = [(x - 1, y - 1, x + w + 1, y + d + 1) for (x, y), (w, d) in zip(pos, sizes)]
            scale_tiles(raw, dest, boxes, [1 + v / 100 for v in vals], first_layer=True)
            for i, (v, a, b) in enumerate(zip(vals, measure_tiles(raw, boxes), measure_tiles(dest, boxes))):
                got = (b[0] / a[0] - 1) * 100 if a[0] else None
                steps.append({"tile": i + 1, "value": v, "z_offset_change": first_layer_offset(v, lh), "measured": None if got is None else round(got, 2),
                              "ok": got is not None and abs(got - v) < 0.1 and abs(a[1] - b[1]) < 1e-6})
        elif kind == "pressure_lines":
            wall = [m for m in gcode_moves(raw.read_text(encoding="utf-8", errors="replace").split("\n")) if m.layer == 1 and _printing(m)
                    and "erimeter" in m.feature and m.length > 20]
            if not wall:
                raise ValueError("the frame of the line test was not sliced as expected")
            per_mm = sum(m.de for m in wall) / sum(m.length for m in wall)  # PrusaSlicer's own amount for this line
            area = per_mm * fil_area
            limit = first("filament_max_volumetric_speed", 0) or first("max_volumetric_speed", 0) or 15
            fast = max(40, math.floor(min(CALIB_LINES["max_speed"], CALIB_LINES["flow_share"] * limit / area, first("external_perimeter_speed", 0) or 999)))
            val = lambda k, d: next((x for x in (first("filament_" + k, 0), first(k, 0)) if x > 0), d)
            bed = bed_rect(full)
            block, rows = pressure_lines(vals, (bed[0] + bed[2]) / 2, (bed[1] + bed[3]) / 2, lh, area, per_mm, fast,
                                         first("external_perimeter_acceleration", 0) or first("default_acceleration", 0) or 1500, val("retract_length", 0.7),
                                         (min(200, first("travel_speed", 150) or 150), val("retract_speed", 35), val("deretract_speed", 25)))
            insert_lines(raw, dest, block)
            plan.update(slow_speed=CALIB_LINES["slow_speed"], fast_speed=fast)
            want = [(CALIB_LINES["slow"], CALIB_LINES["slow_speed"]), (CALIB_LINES["fast"], fast), (CALIB_LINES["slow"], CALIB_LINES["slow_speed"])]
            for v, (got, parts) in zip(vals, measure_lines(dest, rows, fil_area)):
                ok = got is not None and abs(got - v) < 1e-6 and [p[:2] for p in parts] == want and all(abs(p[2] - area) < 0.02 * area for p in parts)
                steps.append({"value": v, "tile": round(v * 1000), "measured": got, "ok": ok})
        elif kind == "retraction":
            bands = [(CALIB_BASE_H + k * h, CALIB_BASE_H + (k + 1) * h, v) for k, v in enumerate(vals)]
            set_retractions(raw, dest, bands)
            printed = [sum(m.de for m in gcode_moves(f.read_text(encoding="utf-8", errors="replace").split("\n")) if _printing(m)) for f in (raw, dest)]
            same = abs(printed[0] - printed[1]) < 0.01
            for i, ((a, b, v), (got, count)) in enumerate(zip(bands, measure_retractions(dest, bands)), 1):
                steps.append({"tile": i, "value": v, "z_from": round(a, 2), "z_to": round(b, 2), "measured": got, "retractions": count,
                              "ok": same and got is not None and abs(got - v) < 0.002 and count >= h / plan["layer_height_mm"] / 2})
        elif kind == "shrinkage":
            shutil.copyfile(raw, dest)
            names = ("X long", "X short (block)", "Y long", "Y short (block)", "Z tall post", "Z post on the X arm", "Z post on the Y arm",
                     "width of the X arm post", "width of the Y arm post")
            want = (size, 20, size, 20, tall, 20, 20, 15, 15)
            for i, (nm, t, got) in enumerate(zip(names, want, measure_outline(dest, *pos[0], size, block)), 1):
                if tall or i not in (5, 6, 7):
                    steps.append({"no": i, "what": nm, "target": t, "measured": got, "ok": abs(got - t) <= (0.75 * plan["layer_height_mm"] if i in (5, 6, 7) else 0.05)})
        else:
            bands = [(CALIB_BASE_H + k * h, CALIB_BASE_H + (k + 1) * h, v) for k, v in enumerate(vals)]
            rewrite_steps(raw, dest, bands, kind, fil_area)
            for (a, b, v), (got, speed) in zip(bands, measure_steps(dest, bands, kind, fil_area)):
                st = {"value": v, "z_from": round(a, 2), "z_to": round(b, 2), "measured": None if got is None else round(got, 4 if kind == "pressure_advance" else 2),
                      "ok": got is not None and abs(got - v) <= (1e-6 if kind == "pressure_advance" else max(0.3, v * 0.03))}
                if speed:
                    st["speed_mm_s"] = round(speed)
                    acc = first("external_perimeter_acceleration", 0) or first("perimeter_acceleration", 0) or first("default_acceleration", 0)
                    if acc:  # part of the 86 mm straight wall that runs at the full speed
                        st["full_speed_pct"] = max(0, round(100 * (1 - speed ** 2 / acc / 86)))
                steps.append(st)
        if not all(s["ok"] for s in steps):
            os.remove(dest)  # our own file, just written: a wrong test must not be printed
            return {"ok": False, "error": "self-check failed: the file does not contain the wanted steps; nothing was kept", "steps": steps,
                    **({"filament_settings": plan["filament_settings"]} if plan.get("filament_settings") else {})}
        est, summ = _gcode_summary(dest)[2], {}
        for k in ("estimated printing time (normal mode)", "total filament used [g]"):
            summ[k] = est.get(k)
        info = {**plan, "printed_with": found, "test_temperature": None if kind == "temperature" else temp, "steps": steps, "created": time.strftime("%Y-%m-%d %H:%M")}
        Path(str(dest) + ".json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out = {"ok": True, "file": str(dest), **info, "estimates": summ, "read": CALIB_READ[kind],
           "note": "check it with gcode_layer_image, print it like any other G-code; then calibration_read"}
    out.update(measuring_plan(info))
    if kind == "pressure_lines":
        out["note"] += ". One layer, takes a few minutes including heating"
        out["estimates_note"] = "without the lines, they add about a minute"
    if kind == "retraction":
        out["note"] += ". Print this file as it is: slicing the model again would remove the different lengths"
    if kind == "flow_blocks":
        out["note"] += (". Print this file as it is: the blocks are printed one after another, each on its own raft, and slicing the model "
                        "again would lose the different amounts. The places keep the head clearance of the print settings")
        out["reference_note"] = (f"the row is built around a multiplier of 1.0 (the middle block); block {info['reference_block']}, the last one, has the "
                                 f"value of the filament preset ({info['extrusion_multiplier']:g}), for comparison")
    if kind == "first_layer":
        out["note"] += ". One layer, a few minutes. Print this file as it is; the nozzle height is the same for all tiles"
    if kind == "max_flow":
        out["note"] += ". The risk report / preflight will flag the flow: that is the purpose of this test"
        out["estimates_note"] = "time from before the speed steps: the real print is faster"
        fast = [s for s in steps if s.get("full_speed_pct", 100) < 40]
        if fast:
            out["warning"] = (f"from {fast[0]['value']:g} mm3/s on, less than 40 % of the long walls reach the full flow "
                              "(acceleration): judge the middle of the long walls")
    return out


def calibration_read(file=None, z=None, tile=None, values=None):
    """Turn the look of a printed test into a setting: max_flow: z = height (mm) where the wall starts to
    look bad (None = all good); temperature, pressure_advance: z = height of the best step; pressure_lines: tile = number of the best
    line; ironing, first_layer: tile = best tile; retraction: tile = lowest section without hairs, 0 = all alike; shrinkage: values = caliper readings."""
    if file:
        p = Path(file)
        p = p if p.suffix == ".json" else Path(str(p) + ".json")
    else:
        fs = sorted(CALIB_DIR.glob("*.gcode.json"), key=lambda f: f.stat().st_mtime)
        if not fs:
            raise FileNotFoundError("no calibration test yet: build one with calibration_build")
        p = fs[-1]
    if not p.exists():
        raise FileNotFoundError(f"no step list for this file: {p.name}")
    t = json.loads(p.read_text(encoding="utf-8"))
    steps, kind = t["steps"], t["kind"]
    res = {"ok": True, "test": p.name[:-5], "kind": kind, "filament": t["filament"], "nozzle_mm": t["nozzle_mm"]}
    if kind == "ironing":
        s = next((s for s in steps if tile is not None and s["tile"] == int(tile)), None)
        if s is None:
            raise ValueError(f"tile must be 1-{len(steps)} (number of notches in the front edge)")
        return {**res, "settings": {"ironing": "on", "ironing_speed": f"{s['ironing_speed']:g}", "ironing_flowrate": f"{s['ironing_flowrate']:g}"}}
    if kind == "first_layer":
        s = next((s for s in steps if tile is not None and s["tile"] == int(tile)), None)
        if s is None:
            raise ValueError(f"tile must be 1-{len(steps)} (number of notches in the front edge)")
        now = float(t.get("z_offset") or 0)
        if s["value"] == 0:
            return {**res, "best": s, "settings": {}, "note": "the first layer is right as it is: nothing to change"}
        new = round(now + s["z_offset_change"], 3)
        res.update(best=s, settings={"z_offset": f"{new:g}"}, z_offset_before=now,
                   note=f"the best tile has {s['value']:+g} % filament. The same effect for every print: Printer Settings > General > Z offset = {new:g} mm "
                        f"(now {now:g}). It is a printer setting, not part of the filament preset: apply it only after the user's OK and check with a new test. "
                        "A lower value brings the nozzle closer to the bed")
        if s in (steps[0], steps[-1]):
            res["note"] = ("best at the end of the range: the first layer is clearly off. Check first that nozzle and sheet are clean and the sheet "
                           "fits the preset; then repeat the test. ") + res["note"]
        return res
    if kind in ("flow_tiles", "flow_blocks"):
        s = next((s for s in steps if tile is not None and s["tile"] == int(tile)), None)
        if s is None:
            raise ValueError(f"tile must be 1-{len(steps)} (number of notches in the front edge)")
        res.update(best=s, settings={"extrusion_multiplier": f"{s['extrusion_multiplier']:g}"}, test_temperature=t.get("test_temperature"),
                   note="valid for this filament and nozzle")
        ramp = [x for x in steps if not x.get("reference")]  # without the block that has the preset's own value
        gap, blocks = ramp[1]["value"] - ramp[0]["value"], kind == "flow_blocks"
        span = (len(ramp) - 1) * gap if blocks else 6 * gap
        if s in (ramp[0], ramp[-1]):
            up = s is ramp[-1]
            nxt = {"start": s["value"] if up else s["value"] - span, "end": s["value"] + span if up else s["value"], "step": gap}
            if blocks:  # a test may not leave -20 to +20 %
                nxt["start"], nxt["end"] = max(-20.0, nxt["start"]), min(20.0, nxt["end"])
            res["note"] = "best at the end of the range, the real value may be beyond it"
            if nxt["start"] < nxt["end"]:
                res.update(repeat=True, next_test=nxt)
                res["note"] += ": run next_test" + (" (kind flow_blocks)" if blocks else "")
            else:
                res["note"] += ", but the test cannot go further than 20 %: check nozzle, filament diameter and extruder first"
        else:
            moved = abs(s["extrusion_multiplier"] / t["extrusion_multiplier"] - 1) * 100 if blocks and t.get("extrusion_multiplier") else abs(s["value"])
            if s.get("reference"):
                res["note"] += "; this is the value the filament preset already has"
            if moved >= 3:
                res["note"] += "; the flow changes by 3 % or more: check pressure advance once more afterwards"
            if blocks and gap > 2:
                res["fine_test"] = {"kind": "flow_blocks", "start": max(-20.0, s["value"] - 4), "end": min(20.0, s["value"] + 4), "step": 2}
                res["note"] += "; coarse steps: fine_test builds the finer row around this value (optional)"
        return res
    if kind == "shrinkage":
        if not values:
            raise ValueError("give values = the caliper readings in the order of the instructions")
        rows, settings, notes = shrinkage_from(values, t["arm_mm"], t["tall_mm"])
        return {**res, "shrinkage": rows, "settings": settings, "notes": notes,
                "note": f"estimate from one part, +-{CALIB_READING:g} mm per reading. PrusaSlicer prints whole layers: Z changes a part only from about "
                        "half a layer of correction on"}
    zz = None if z is None else to_float(z, "z")
    if zz is not None and "z_to" in steps[-1] and not 0 <= zz <= steps[-1]["z_to"] + 0.5:
        raise ValueError(f"z must be 0-{steps[-1]['z_to']:g} mm")
    if kind == "retraction":
        if tile is not None and int(tile) == 0:
            return {**res, "best": None, "settings": {}, "note": "all sections alike: retraction is not the reason, it stays as it is. Dry the filament first, "
                                                                "then try a temperature tower"}
        s = next((s for s in steps if (s["tile"] == int(tile) if tile is not None else zz is not None and zz <= s["z_to"])), None)
        if s is None:
            raise ValueError(f"tile must be 1-{len(steps)} (section from the bottom), or 0 if all sections look alike")
        res.update(best=s, settings={"filament_retract_length": f"{s['value']:g}"}, test_temperature=t.get("test_temperature"), before=t.get("current_retraction"),
                   note="Filaments > Filament Overrides: the box in front of Retraction length must be ticked. Valid for this filament and temperature")
        if s is steps[0]:
            res["note"] += "; already the shortest one is clean, an even shorter one may do"
        return res
    if kind in ("temperature", "pressure_advance", "pressure_lines"):
        if kind == "pressure_lines":
            s = next((s for s in steps if tile is not None and s["tile"] == int(tile)), None)
            if s is None:
                raise ValueError("tile must be the number printed next to the best line: " + ", ".join(str(x["tile"]) for x in steps))
        elif zz is None:
            raise ValueError("give z = the height (mm from the bed) of the best looking step")
        else:
            s = next((s for s in steps if zz <= s["z_to"]), steps[-1])
        if kind != "temperature":
            # No PrusaSlicer setting: the value belongs into the filament's start G-code.
            v, gap = s["value"], round(steps[1]["value"] - steps[0]["value"], 4)
            res.update(best=s, settings={}, pressure_advance=v, start_filament_gcode=f"M572 S{v:g}", test_temperature=t.get("test_temperature"),
                       note="valid for this filament, nozzle and temperature; not a normal setting: it belongs into the start G-code of the filament preset")
            if v == steps[-1]["value"]:
                res["repeat"] = True
                res["next_test"] = {"start": v, "end": round(v + 8 * gap, 4), "step": gap}
                res["note"] = "best at the end of the range, the real value may be higher: run next_test. " + res["note"]
            elif gap > 0.003:
                res["next_test"] = {"start": round(max(0, v - gap), 4), "end": round(v + gap, 4), "step": round(max(0.001, gap / 5), 4)}
                res["note"] = "optional: next_test is a finer test around this value. " + res["note"]
            return res
        return {**res, "best": s, "settings": {"temperature": f"{s['value']:g}"}}
    good = [s for s in steps if zz is None or s["z_to"] <= zz + 0.3]
    if not good:
        return {**res, "ok": False, "error": f"already the first step ({steps[0]['value']:g} mm3/s) looks bad: build a test with a lower "
                                             "start, and check nozzle, temperature and dry filament first"}
    top = good[-1]["value"]
    safe = math.floor(top * (1 - CALIB_MARGIN) * 2) / 2
    res.update(last_good_mm3_s=top, recommended_mm3_s=safe, margin_pct=round(CALIB_MARGIN * 100),
               settings={"filament_max_volumetric_speed": f"{safe:g}"}, test_temperature=t.get("test_temperature"),
               note="valid for this filament, nozzle and temperature; apply it with set_settings or keep it with filament_preset_create")
    if zz is None:
        res["note"] = "no limit found: the real one is higher (build a test with a higher end). " + res["note"]
    return res


# =============================================================================================
# Calibration session (v2.5.0): the tests in the right order, for one filament and nozzle
# =============================================================================================
# One JSON file per filament and nozzle in calibration/sessions/, next to a copy of the settings the
# session started with (so later exports cannot change the basis of a running calibration). A step is
# built, then read; its result goes into every later test (calib_found). A new result of an early step
# makes the later ones outdated, because they were printed with the old value. Nothing is printed and no
# PrusaSlicer setting is changed here.


def calib_session_file(filament, nozzle_mm, high_flow=False):
    """Path of the session file for this filament and nozzle."""
    return CALIB_DIR / "sessions" / f"{_safe_name(filament)[:80]}_{nozzle_mm:g}mm{'_HF' if high_flow else ''}.json"


def calib_session_store(s):
    """Write the session (previous version kept as .bak, .tmp + rename)."""
    p = calib_session_file(s["filament"], s["nozzle_mm"], s["high_flow"])
    s["updated"] = time.strftime("%Y-%m-%d %H:%M")
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    if p.exists():
        os.replace(p, str(p) + ".bak")
    os.replace(tmp, p)


def calib_sessions():
    """All sessions, the last used one first."""
    out = []
    for f in sorted((CALIB_DIR / "sessions").glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True):
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
            s["results"], s["filament"], s["nozzle_mm"], s["high_flow"], s["level"]
        except (ValueError, KeyError, TypeError):
            raise ValueError(f"{f.name} is damaged: not changed; restore {f.name}.bak or delete it")
        out.append(s)
    return out


def pressure_range(nozzle_mm, now=None):
    """(start, end, step) of the pressure advance test for this nozzle; wider when the current value would
    be in the upper part of it (flexible filaments)."""
    end, step = next((e, st) for n, e, st in CALIB_PA_RANGE if nozzle_mm <= n + 1e-6)
    if now and now > 0.75 * end:
        step = math.ceil(now * 2 / 13 * 1000 - 1e-6) / 1000
        end = round(min(CALIB_MAX_PA, step * 13), 4)
    return 0, end, step


def active_pressure_advance(path, cfg):
    """Pressure advance (M572 S) a file prints with: from the start of a G-code, else from the filament's
    start G-code for the config's nozzle: a plain number, Prusa's list per nozzle or the line of a
    calibration, the last one wins. None = unknown."""
    if Path(path).suffix.lower() == ".gcode":
        val = None
        with open(path, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                if ln.startswith(";LAYER_CHANGE"):
                    return val
                m = re.match(r"M572 [^;]*S([\d.]+)", ln)
                val = float(m.group(1)) if m else val
    noz = str(cfg.get("nozzle_diameter", "")).split(",")[0]
    hf = {"1": True, "0": False}.get(str(cfg.get("nozzle_high_flow", "")).split(",")[0])
    if not re.fullmatch(r"[\d.]+", noz):
        return None
    same, val = lambda x: abs(float(x) - float(noz)) < 1e-6, None
    d = r"\{(?:els)?if nozzle_diameter\[\w+\]==([\d.]+)"
    for m in re.finditer(d + r"(?: and (!?)nozzle_high_flow\[\w+\])?\}M572 S([\d.]+)\{endif\}|M572 S(\{if .*?\{endif\})|M572 S(\d*\.?\d+)",
                         str(cfg.get("start_filament_gcode", ""))):
        if m.group(1):
            if same(m.group(1)) and (m.group(2) is None or hf is (m.group(2) == "")):
                val = float(m.group(3))
        elif m.group(4):
            hit = next((v for n, v in re.findall(d + r"\}([\d.]+)", m.group(4)) if same(n)), None)
            other = re.search(r"\{else\}([\d.]+)", m.group(4))
            val = float(hit) if hit else float(other.group(1)) if other else None
        else:
            val = float(m.group(5))
    return val


def calib_session_start(level="standard", config=None, filament=None, restart=False, like=None):
    """Session for the filament and nozzle of config (default: newest export): the existing one is
    continued (level None = as it was), else a new one. restart=True starts again, the old file is kept.
    like = another filament's session (same nozzle): its results are taken over; those of this level's steps
    count as 'copied' until their own test is read (same filament in another colour)."""
    if level is not None and level not in CALIB_LEVELS:
        raise ValueError(f"level must be {', '.join(CALIB_LEVELS)}")
    # A filament preset made by calibration_preset: its calibration works from the presets (preset first).
    own = None if config or not (filament or CONFIG_FROM_PRESETS) else preset_first(filament)
    base = Path(config) if config else preset_first_config(own["name"]) if own else default_config()
    cfg, _ = read_config_file(base)
    one = lambda key: str(cfg.get(key, "")).split(",")[0].strip().strip('"')
    name = str(own["name"] if own else filament or str(cfg.get("filament_settings_id", "")).split(";")[0].strip().strip('"')).strip()
    if not name:
        raise ValueError(f"{base.name} does not name a filament preset: give filament = its name")
    nozzle, hf = to_float(one("nozzle_diameter") or 0.4, "nozzle_diameter"), {"1": True, "0": False}.get(one("nozzle_high_flow"))
    p = calib_session_file(name, nozzle, hf)
    old = next((s for s in calib_sessions() if calib_session_file(s["filament"], s["nozzle_mm"], s["high_flow"]) == p), None)
    ref = None
    if like:
        ref = calib_pick(like)
        if calib_session_file(ref["filament"], ref["nozzle_mm"], ref["high_flow"]) == p:
            raise ValueError("like must name the calibration of ANOTHER filament")
        if abs(ref["nozzle_mm"] - nozzle) > 1e-6 or bool(ref["high_flow"]) != bool(hf):
            raise ValueError(f"'{ref['filament']}' was calibrated with a {ref['nozzle_mm']:g} mm{' high flow' if ref['high_flow'] else ''} nozzle, "
                             f"this filament is sliced for {nozzle:g} mm{' high flow' if hf else ''}: results cannot be taken over")
        if old and not restart and old.get("like") != ref["filament"]:
            raise ValueError(f"a calibration of '{name}' exists already: action='restart' with like starts it again from '{ref['filament']}'")
    if old and not restart:
        if level and old["level"] != level:
            old["level"] = level
            calib_session_store(old)
        return old
    p.parent.mkdir(parents=True, exist_ok=True)
    if old:
        # Not *.json any more: kept for reference, never continued by accident.
        os.replace(p, p.with_name(f"{p.stem}_{time.strftime('%Y%m%d_%H%M%S')}.old"))
    ini = ini_profile(p.stem, str(base), validate=False, out_dir=p.parent)["file"]
    s = {"version": 1, "filament": name, "nozzle_mm": nozzle, "high_flow": hf, "level": level or "standard", "config": ini, "config_from": str(base),
         "created": time.strftime("%Y-%m-%d %H:%M"), "before": {"temperature": one("temperature"),
         "filament_max_volumetric_speed": one("filament_max_volumetric_speed"), "extrusion_multiplier": one("extrusion_multiplier"), "pressure_advance": active_pressure_advance(base, cfg)},
         "tests": {}, "results": {}, "history": []}
    if own:
        s.update(preset_first=True, presets={k: one(f"{k}_settings_id") for k in PRESET_KINDS}, preset_version=own["version"])
        note = preset_nozzle_note(full_filament(own["name"], Path(os.environ.get("APPDATA", "")) / "PrusaSlicer")[0], nozzle, hf)
        if note:
            s["preset_warning"] = note
    if ref:
        s["like"] = ref["filament"]
        for st, r_ in ref["results"].items():
            if r_.get("status") == "done" and r_.get("values"):
                s["results"][st] = {"status": "copied" if st in CALIB_LEVELS[s["level"]] else "done", "values": dict(r_["values"]),
                                    "copied_from": ref["filament"], "date": r_.get("date")}
            elif r_.get("status") == "skipped":
                s["results"][st] = {"status": "skipped", "values": {}, "reason": r_.get("reason", ""), "copied_from": ref["filament"]}
    calib_session_store(s)
    return s


def calib_steps(s):
    """[(step, status)]: done, skipped, outdated (an earlier result changed), printing (test built) or open."""
    out = []
    for st in CALIB_LEVELS[s["level"]]:
        r_ = s["results"].get(st)
        out.append((st, r_["status"] if r_ else "printing" if st in s["tests"] else "open"))
    return out


def calib_next(s):
    """The next step that needs something, None = all done."""
    return next((st for st, state in calib_steps(s) if state not in ("done", "skipped")), None)


def calib_found(s, before=None):
    """Results that a test is printed with: all valid ones, or only those of the steps before one. 'copied' ones
    (taken over from another filament, own test still open) count until their own test replaces them."""
    out = {}
    for st in CALIB_ORDER:
        if st == before:
            break
        r_ = s["results"].get(st)
        if r_ and r_["status"] in ("done", "copied"):
            out.update(r_["values"])
    return out


def calib_store_external(s, step, values, source, **detail):
    """Take over a result that was not read from a SliceMate test print (PATuner). Later results become
    outdated when the value has changed; returns the outdated steps."""
    old = s["results"].get(step)
    changed = calib_outdate(s, step) if not old or old.get("values") != values else []
    s["results"][step] = {"status": "done", "values": values, "source": source, "date": time.strftime("%Y-%m-%d %H:%M"), **detail}
    s["tests"].pop(step, None)
    s["history"].append({"step": step, "source": source, "values": values, "date": s["results"][step]["date"], **detail})
    return changed


def calib_outdate(s, step):
    """Results and unread tests of the steps after this one no longer fit; returns the outdated steps."""
    out = []
    for st in CALIB_ORDER[CALIB_ORDER.index(step) + 1:]:
        if s["results"].get(st, {}).get("status") == "done":
            s["results"][st]["status"] = "outdated"
            out.append(st)
        s["tests"].pop(st, None)
    return out


def calib_session_build(s, test=None, **options):
    """Build a test of the cycle (default: the next one) with the results so far; options as in
    calibration_build. A repeated or finer pressure advance test uses the range the last reading asked for."""
    test = test or calib_next(s)
    if test is None:
        return {"ok": False, "error": "all steps of this level are done: name a test to repeat it, or choose a higher level"}
    if test not in CALIB_ORDER:
        raise ValueError(f"test must be {', '.join(CALIB_ORDER)}")
    if test == "pressure_advance_fine" and s["results"].get("pressure_advance", {}).get("status") != "done":
        return {"ok": False, "error": "the finer pressure advance test needs a valid result of the first one"}
    if test == "flow_fine" and s["results"].get("flow", {}).get("status") != "done":
        return {"ok": False, "error": "the finer flow test needs a valid result of the first one"}
    if test in ("flow", "flow_fine") and not {"start", "end", "step"} & set(options):
        options.update((s["tests"].get(test) or {}).get("next_test") or (CALIB_FLOW_FINE if test == "flow_fine" else {}))
    if test.startswith("pressure_advance") and not {"start", "end", "step"} & set(options):
        options.update((s["tests"].get(test) or {}).get("next_test") or {})
        if test == "pressure_advance_fine" and "start" not in options:
            options.update(s["results"]["pressure_advance"].get("next_test") or {})
    sheet = None
    if s.get("preset_first"):
        up = calib_preset_sync(s, "results so far")
        if not up.get("ok"):
            return {"ok": False, "step": test, "error": "the filament preset does not have the results of the calibration yet: " + str(s.get("preset_pending")),
                    **({"close_prusaslicer": True} if up.get("close_prusaslicer") else {})}
        why = calib_preset_refresh(s)
        if why:
            return {"ok": False, "error": why, "step": test}
        # The temperature test covers the range of the data sheet (hot to cold) unless a range is asked for.
        sheet = preset_record(s["filament"]).get("ranges", {}).get("temperature")
        if test == "temperature" and sheet and sheet[1] - sheet[0] >= 10 and not {"start", "end"} & set(options):
            options.update(start=sheet[1], end=sheet[0])
        else:
            sheet = None
    found = calib_found(s, test)
    if s["results"].get(test, {}).get("status") == "copied":  # test around the value of the other filament
        found.update(s["results"][test]["values"])
    out = calibration_build(CALIB_KIND.get(test, test), config=s["config"], found=found, **options)
    if out.get("ok"):
        s["tests"][test] = {"file": out["file"], "built": time.strftime("%Y-%m-%d %H:%M")}
        calib_session_store(s)
        if s.get("preset_first"):
            out = {**out, "sliced_with": s["presets"]}
        if sheet:
            out["range_note"] = f"range of the data sheet ({sheet[0]:g}-{sheet[1]:g} deg C); start / end give another one"
    return {**out, "step": test}


def calib_test_kinds(test):
    """Kinds of test files that can answer a step of the cycle."""
    kinds = {CALIB_KIND.get(test, test), test[:-5] if test.endswith("_fine") else test}
    return kinds | {"flow_blocks"} if "flow_tiles" in kinds else kinds  # the blocks answer the same question as the tiles


def calib_test_fits(s, test, t):
    """Why a test file (its step list t) does not fit this step of the session; None when it fits."""
    if t.get("kind") not in calib_test_kinds(test):
        return f"is a {t.get('kind')} test, not one for {test}"
    if t.get("filament") != s["filament"]:
        return f"was built for {t.get('filament')}, this calibration is for {s['filament']}"
    if abs(to_float(t.get("nozzle_mm") or 0, "nozzle_mm") - s["nozzle_mm"]) > 1e-6:
        return f"was built for a {t.get('nozzle_mm')} mm nozzle, this calibration is for {s['nozzle_mm']:g} mm"
    return None


def calib_test_files(s, test):
    """Test files in calibration/ that fit a step of the session (kind, filament, nozzle), newest first."""
    out = []
    for p in sorted(CALIB_DIR.glob("*.gcode.json"), key=lambda f: f.stat().st_mtime, reverse=True):
        try:
            t = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(t, dict) and calib_test_fits(s, test, t) is None:
            out.append({"file": str(p)[:-5], "created": t.get("created")})
    return out


def calib_adopt_test(s, test, file):
    """Take a test that was built outside the session (calibration_build) into it. Only the same kind of
    test, filament and nozzle; the file stays as it is (sliced with its own settings)."""
    p = Path(file)
    p = Path(str(p)[:-5]) if p.suffix == ".json" else p
    side = Path(str(p) + ".json")
    if not side.exists():
        raise FileNotFoundError(f"no step list for this file: {side.name}")
    t = json.loads(side.read_text(encoding="utf-8"))
    why = calib_test_fits(s, test, t)
    if why:
        raise ValueError(f"{p.name} {why}")
    s["tests"][test] = {"file": str(p), "built": t.get("created") or time.strftime("%Y-%m-%d %H:%M"), "adopted": True}
    return s["tests"][test]


def calib_session_read(s, z=None, tile=None, test=None, values=None, file=None):
    """Take over the reading of a printed test (default: the next step's). Later results become outdated
    when the value has changed. file = a test for this step that was built outside the session: it is taken
    into the session when kind, filament and nozzle fit."""
    test = test or calib_next(s)
    built = s["tests"].get(test)
    if file and test and Path(str(file)[:-5] if str(file).endswith(".json") else file) != Path((built or {}).get("file") or "."):
        built = calib_adopt_test(s, test, file)
    if not built:
        out = {"ok": False, "error": f"no test built for {test}" if test else "no test is waiting for a reading"}
        fits = calib_test_files(s, test) if test else []
        if fits:
            out["test_files"] = fits[:3]
            out["hint"] = "a fitting test was built outside this calibration: if it is the one the user printed, call again with file = its path"
        return out
    readings = values
    r_ = calibration_read(built["file"], z, tile, values)
    if not r_.get("ok"):
        return {**r_, "step": test}
    if r_.get("repeat"):  # best value at the end of the range: the test stays open
        built["next_test"] = r_["next_test"]
        calib_session_store(s)
        return {**r_, "step": test, "stored": False}
    values = {k: to_float(v, k) if k in CALIB_VALUES else v for k, v in r_["settings"].items()}
    if "pressure_advance" in r_:
        values["pressure_advance"] = r_["pressure_advance"]
    old = s["results"].get(test)
    rec = {"status": "done", "values": values, "test": built["file"], "date": time.strftime("%Y-%m-%d %H:%M")}
    if built.get("adopted"):
        rec["adopted"] = True
    if test == "pressure_advance" and r_.get("next_test"):
        rec["next_test"] = r_["next_test"]
    changed = calib_outdate(s, test) if not old or old.get("values") != values else []
    s["results"][test] = rec
    if test == "pressure_advance":
        if not r_.get("next_test"):
            s["results"]["pressure_advance_fine"] = {"status": "skipped", "values": {}, "reason": "the first test was already fine enough"}
        elif s["results"].get("pressure_advance_fine", {}).get("status") == "skipped":
            del s["results"]["pressure_advance_fine"]
    s["history"].append({"step": test, "z": z, "tile": tile, **({"readings": list(readings)} if readings else {}), "values": values, "test": Path(built["file"]).name, "date": rec["date"]})
    calib_session_store(s)
    out = {**r_, "step": test, "stored": True, "outdated": changed, "next": calib_next(s)}
    if s.get("preset_first"):
        out["preset_update"] = calib_preset_sync(s, f"{test} test")
    if built.get("adopted"):
        out["taken_over"] = "test built outside the calibration: it was sliced with its own settings, not with the results so far"
    return out


def calib_session_skip(s, test=None):
    """Leave a test out: the setting stays as it is in the preset."""
    test = test or calib_next(s)
    if test not in CALIB_LEVELS[s["level"]]:
        raise ValueError(f"test must be {', '.join(CALIB_LEVELS[s['level']])}")
    had = s["results"].get(test, {}).get("status") == "done"
    changed = calib_outdate(s, test) if had else []
    for st in (test, test + "_fine") if test in ("pressure_advance", "flow") else (test,):
        s["results"][st] = {"status": "skipped", "values": {}, "reason": "user"}
        s["tests"].pop(st, None)
    calib_session_store(s)
    return {"ok": True, "step": test, "outdated": [st for st in changed if s["results"][st]["status"] == "outdated"], "next": calib_next(s)}


def calib_pick(filament=None):
    """The session to work with: the last used one, or the one whose name contains filament."""
    ss = calib_sessions()
    if filament:
        key = lambda s: calib_session_file(s["filament"], s["nozzle_mm"], s["high_flow"]).stem.lower()
        hits = [s for s in ss if str(filament).lower() in (key(s), s["filament"].lower())] or [s for s in ss if str(filament).lower() in key(s)]
        if len(hits) > 1:
            raise ValueError("several calibrations fit, name one: " + ", ".join(key(s) for s in hits))
        ss = hits
    if not ss:
        raise ValueError("no calibration session" + (f" for '{filament}'" if filament else "") + ": start one with calibration_cycle(action='start')")
    return ss[0]


def calib_preset_diff(s, preset):
    """{key: (value the tests are printed with, value of the saved preset)} where the two differ."""
    real, _ = read_config_file(s["config"])
    out = {}
    for k in ("temperature", "first_layer_temperature", "filament_max_volumetric_speed", "extrusion_multiplier"):
        a, b = (str(c.get(k, "")).split(",")[0] for c in (real, preset))
        if a and b and not _same_value(a, b):
            out[k] = (a, b)
    return out


def measuring_plan(info):
    """Where the printable measuring plan is, for the result of a shrinkage test (info = its step list). Nothing for other
    tests or when the file is missing."""
    if info.get("kind") != "shrinkage" or not MEASURING_PLAN.exists():
        return {}
    arm, tall = info.get("arm_mm", 140), info.get("tall_mm", 120)
    out = {"measuring_plan": str(MEASURING_PLAN)}
    if not tall:
        out["measuring_plan_note"] = "tell the user: this part has no tall post, leave out 5 to 7 on the plan" + (f"; X and Y long are {arm:g} mm" if arm != 140 else "")
    elif (arm, tall) != (140, 120):
        out["measuring_plan_note"] = f"tell the user: the plan shows the default size, here X and Y long are {arm:g} mm and Z long is {tall:g} mm"
    return out


def calib_view(s):
    """State of a session in plain terms: what is done, what comes next and what to do for it."""
    steps = [{"test": st, "status": state, **({"result": s["results"][st]["values"]} if s["results"].get(st, {}).get("values") else {})}
             for st, state in calib_steps(s)]
    out = {"ok": True, "filament": s["filament"], "nozzle": f"{s['nozzle_mm']:g} mm" + (" high flow" if s["high_flow"] else ""), "level": s["level"],
           "steps": steps, "progress": f"{sum(x['status'] in ('done', 'skipped') for x in steps)} of {len(steps)}", "updated": s["updated"]}
    nxt = calib_next(s)
    if nxt is None:
        out["next"] = ("all tests done: calibration_finish checks the preset with a control print and makes it its final version" if s.get("preset_first") else
                       "all tests done: calibration_finish shows before / after and creates the preset")
    elif nxt in s["tests"]:
        out["next"] = f"print {nxt} (only after the user's OK) and look at it, then calibration_result"
        made = Path(s["tests"][nxt]["file"] + ".json")
        info = json.loads(made.read_text(encoding="utf-8")) if made.exists() else {"kind": CALIB_KIND.get(nxt, nxt)}
        out["file"], out["read"] = s["tests"][nxt]["file"], CALIB_READ[info["kind"]]
        out.update(measuring_plan(info))
    else:
        out["next"], out["why"] = f"calibration_cycle(action='build') makes the {nxt} test", CALIB_WHY[nxt]
    if s.get("preset"):
        out["preset"] = s["preset"]
    if s.get("preset_first"):
        out["preset_first"] = {"filament_preset": s["filament"], "version": s.get("preset_version"),
                               **{k: v for k, v in s.get("presets", {}).items() if k != "filament"},
                               "note": "every result is written into this filament preset (new version, old file kept); the tests are sliced with the printer and "
                                       "print preset selected in PrusaSlicer and this filament preset as it is saved"}
        if s.get("preset_warning"):
            out["preset_warning"] = s["preset_warning"] + " (tell the user before building a test)"
        if s.get("preset_pending"):
            out["preset_pending"] = s["preset_pending"] + " (the result is safe in the calibration; the preset gets it before the next test)"
    if s.get("like"):
        level = CALIB_LEVELS[s["level"]]
        out["like"] = s["like"]
        out["reused"] = [{"test": st, "status": r_["status"], "result": r_["values"]} for st in CALIB_ORDER
                         for r_ in [s["results"].get(st)] if r_ and r_.get("copied_from") and r_.get("values") and st not in level]
        if any(x["status"] == "outdated" for x in out["reused"]):
            out["reused_note"] = (f"a result differs from '{s['like']}': the outdated values no longer fit this filament. They are not used; "
                                  "test them with level standard or complete")
        if any(x["status"] == "copied" for x in out["steps"]):
            out["copied_note"] = f"'copied' = value of '{s['like']}', used until this filament's own test is read"
    return out


def calibration_cycle(action="status", level=None, config=None, filament=None, test=None, start=None, end=None, step=None, base_dir=None, like=None):
    """Guided calibration: status | start (or continue) | restart | build | skip. like = filament of another
    session whose results are taken over (start / restart; default level then: recheck)."""
    if action == "status" and not calib_sessions():
        return {"ok": True, "sessions": [], "next": "calibration_cycle(action='start')", "levels": CALIB_LEVELS}
    if action in ("start", "restart"):
        # Without a level a running session keeps its own.
        if like:
            s = calib_session_start(level or "recheck", config, filament, action == "restart", like)
        else:
            s = calib_session_start(level or "standard", config, filament, action == "restart") if level or action == "restart" else \
                calib_session_start(None, config, filament)
        out = calib_view(s)
        try:
            diff = calib_preset_diff(s, full_filament(s["filament"], Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer")[0])
        except (OSError, ValueError):
            diff = {}  # preset renamed, or only in the project: calibration_finish asks for a base
        if diff:
            out["preset_differs"] = {k: {"tests": a, "saved_preset": b} for k, (a, b) in diff.items()}
            out["preset_note"] = "the project was not printed with the saved preset: tell the user before printing. The tests and the new preset use the values of 'tests'"
        return out
    if action not in ("status", "build", "skip"):
        raise ValueError("action must be status, start, restart, build or skip")
    s = calib_pick(filament)
    if action == "build":
        out = calib_session_build(s, test, **{k: v for k, v in (("start", start), ("end", end), ("step", step)) if v is not None})
        return {**out, "session": calib_view(s)} if out.get("ok") else out
    if action == "skip":
        out = calib_session_skip(s, test)
        return {**calib_view(s), "skipped": out["step"], "outdated": out["outdated"]}
    out = calib_view(s)
    others = [f"{x['filament']}, {x['nozzle_mm']:g} mm" for x in calib_sessions() if x["created"] != s["created"] or x["filament"] != s["filament"]
              or x["nozzle_mm"] != s["nozzle_mm"]]
    return {**out, **({"other_sessions": others} if others else {})}


def calibration_result(z=None, tile=None, test=None, filament=None, values=None, file=None):
    """Take over what the user saw on the printed test of the running session. file = a test built outside
    the session (calibration_build) that the user printed."""
    s = calib_pick(filament)
    out = calib_session_read(s, z, tile, test, values, file)
    out.pop("settings", None)
    return {**out, "session": calib_view(s)} if out.get("ok") else out


def calib_control(s, preset, values):
    """Slice a 40 x 40 x 10 mm control block with the new preset's values and look into the file: does it
    really print with the results? The G-code stays in calibration/ as a last test print."""
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="mcp_calib_"))
    try:
        cfg, _ = read_config_file(s["config"])
        cfg.update({k: v for k, v in preset.items() if k in cfg and k not in ("inherits", "filament_settings_id") and not k.startswith("compatible_")})
        bed = bed_rect(cfg)
        proj = tmp / "control.3mf"
        write_plate_3mf(proj, [("control", box_tris(0, 0, 0, 40, 40, 10))], [(0, (bed[0] + bed[2]) / 2 - 20, (bed[1] + bed[3]) / 2 - 20)], cfg)
        CALIB_DIR.mkdir(exist_ok=True)
        dest = CALIB_DIR / f"control_{_safe_name(s['filament'])[:40]}_{time.strftime('%Y%m%d_%H%M%S')}.gcode"
        r_ = slice_file(proj, None, None, wait_s=110, dont_arrange=True, out=str(dest))
        if not r_.get("ok") or r_.get("state") != "done":
            return {"ok": False, "error": "slicing the control print failed: " + str(r_.get("error") or r_.get("note") or r_.get("verified"))}
        real, _ = read_config_file(dest)
        got = {k: active_pressure_advance(dest, {}) if k == "pressure_advance" else to_float(str(real.get(k, "")).split(",")[0] or -1, k) for k in values}
        if any(got[k] is None or abs(got[k] - v) > 1e-6 for k, v in values.items()):
            os.remove(dest)  # our own file, just written
            return {"ok": False, "error": f"the control print does not contain the results (expected {values}, found {got})"}
        return {"ok": True, "control_print": str(dest), "control_values": got}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def calibration_finish(name=None, base=None, confirm=False, filament=None, spool=None, base_dir=None):
    """Before / after of the session and, with confirm, the new filament preset (default: a copy of the
    filament's own preset), checked with a sliced control print. spool = tracked spool that gets it."""
    s = calib_pick(filament)
    if s.get("preset_first"):  # the calibration's own preset becomes the final version, no second preset
        if name or base:
            raise ValueError("this calibration works on its own filament preset: name / base are not used, the preset itself gets the final version")
        return calib_preset_finish(s, confirm, spool, base_dir)
    found = calib_found(s)
    keys = (*CALIB_VALUES[:3], "pressure_advance", *(k for k in CALIB_VALUES[3:] if k in found))
    values = {k: found[k] for k in keys if k in found}
    missing = [st for st, state in calib_steps(s) if state not in ("done", "skipped", "copied")]
    copied = [st for st, state in calib_steps(s) if state == "copied"]
    if not values:
        return {"ok": False, "error": "no result yet: nothing to save", "missing": missing}
    num = lambda v: None if v in (None, "") else float(v)
    if s["before"].get("pressure_advance") is None:  # sessions of v2.5.0 did not read it from the preset text
        s["before"]["pressure_advance"] = active_pressure_advance(s["config"], read_config_file(s["config"])[0])
    if "extrusion_multiplier" not in s["before"]:  # sessions before v2.6.0
        s["before"]["extrusion_multiplier"] = str(read_config_file(s["config"])[0].get("extrusion_multiplier", "")).split(",")[0]
    for k in keys[4:]:  # retraction and shrinkage: 'nil' = the filament does not override the printer
        v = str(read_config_file(s["config"])[0].get(k, "")).split(",")[0].strip().rstrip("%")
        s["before"].setdefault(k, v if re.fullmatch(r"-?[\d.]+", v) else "")
    table = [{"setting": k, "before": num(s["before"].get(k)), "after": values.get(k, "unchanged")} for k in keys]
    out = {"filament": s["filament"], "nozzle": calib_view(s)["nozzle"], "results": table}
    if missing:
        out["warning"] = "not finished or outdated, not included: " + ", ".join(missing)
    if copied:
        out["copied_note"] = f"taken over from '{s.get('like')}' without an own test: " + ", ".join(copied)
    if "ironing" in found:
        out["print_settings"] = {k: found[k] for k in ("ironing", "ironing_speed", "ironing_flowrate")}
        out["print_settings_note"] = "ironing belongs to the print settings: apply with set_settings if wanted"
    if "z_offset" in found:
        out["printer_settings"] = {"z_offset": found["z_offset"]}
        out["printer_settings_note"] = "from the first layer test; belongs to the printer settings (General > Z offset): apply with set_settings if wanted"
    if spool is not None:
        find_spool(load_spools(), spool)  # a wrong name must not be found out after the preset is written
    base = base or s["filament"]
    cfg = full_filament(base, Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer")[0]
    # The tests were printed with the session's settings. A project may have changed the saved preset (found
    # 2026-12-24: project 225 deg C, preset 215), so what was not measured comes from the session, not the preset.
    diff = calib_preset_diff(s, cfg)
    own = {k: to_float(a, k) for k, (a, b) in diff.items()}
    if "temperature" in values:
        # The first layer keeps its distance to the other layers.
        real, _ = read_config_file(s["config"])
        t0, t1 = (to_float(str(real.get(k, "")).split(",")[0] or values["temperature"], k) for k in ("temperature", "first_layer_temperature"))
        own["first_layer_temperature"] = min(CALIB_MAX_TEMP, values["temperature"] + t1 - t0)
    want = {**own, **values}
    changes = {k: f"{v:g}" + ("%" if "shrinkage" in k else "") for k, v in want.items() if k != "pressure_advance"}
    taken = {k: {"preset": b, "calibrated_with": a} for k, (a, b) in diff.items()
             if k not in values and not (k == "first_layer_temperature" and "temperature" in values)}
    if taken:
        out["taken_from_project"] = taken
        out["taken_note"] = "the tests were printed with these values, the saved preset has others: the new preset gets the ones of the tests"
    hf = " HF" if s["high_flow"] else ""
    name = name or f"{base.split('@')[0].strip()} calibrated {s['nozzle_mm']:g}{hf}"
    told = ", ".join(f"{k.replace('_', ' ')} {v:g}{'%' if 'shrinkage' in k else ''}" for k, v in values.items())
    old_notes = str(cfg.get("filament_notes", "")).strip()
    old_notes = (old_notes[1:-1] if old_notes[:1] == '"' else old_notes).replace("\\n", "\n").replace('\\"', '"').replace("\\\\", "\\")
    notes = (old_notes + "\n" if old_notes else "") + f"SliceMate calibration {time.strftime('%Y-%m-%d')}, {s['nozzle_mm']:g} mm{hf} nozzle: {told}"
    pa = (values["pressure_advance"], s["nozzle_mm"], s["high_flow"]) if "pressure_advance" in values else None
    p = filament_preset_create(name, base, changes, notes, confirm, base_dir, pa, lambda new: calib_control(s, new, want))
    out = {**p, **out}
    if p.get("ok") and confirm:
        s["preset"] = name
        calib_session_store(s)
        if spool is not None:
            out["spool"] = spool_save(spool=spool, profile=name)["spool"]
    return out


# =============================================================================================
# Calibration preset (v2.7.3): the filament preset comes first and grows with the calibration
# =============================================================================================
# A calibration starts with a NEW filament preset: a complete copy of a base filament of the same type with the
# values of the maker's data sheet. Each state has a version line in the preset's notes (PRESET_VERSIONS), so
# the file itself says how far it is; 1.0.0 = calibrated. What was given is also kept next to the calibration
# sessions (PRESET_DIR/<name>.json): the ranges are the limits of the later tests.


def notes_plain(cfg):
    """Filament notes of a preset as plain text (ini notation undone)."""
    t = str(cfg.get("filament_notes", "")).strip()
    t = t[1:-1] if len(t) > 1 and t[0] == t[-1] == '"' else t
    return re.sub(r"\\(.)", lambda mt: "\n" if mt.group(1) == "n" else mt.group(1), t)


def preset_versions(notes):
    """[{version, date, text}] of the version lines in filament notes, oldest first. The last one counts."""
    out = []
    for ln in str(notes).splitlines():
        mt = re.match(re.escape(PRESET_VERSION_LINE) + r"(\d+\.\d+\.\d+), (\d{4}-\d{2}-\d{2}): (.*)$", ln.strip())
        if mt:
            out.append({"version": mt.group(1), "date": mt.group(2), "text": mt.group(3)})
    return out


def preset_data_values(data, cfg):
    """(changes in GUI notation, texts for the notes, ranges, warnings) from the fields of a data sheet.
    A range keeps the value of the base preset when it lies inside (the base is tuned for its nozzle), else it
    takes the nearest limit; without a number in the base, the middle (rounded to PRESET_TEMP_STEP). The first
    layer keeps the distance it has in the base preset, but stays inside the range."""
    data = dict(data or {})
    known = {*PRESET_DATA, "type", "drying", "settings", *(f"{r}{e}" for r in PRESET_RANGES for e in ("", "_min", "_max"))}
    if set(data) - known:
        raise ValueError(f"unknown data sheet field(s): {', '.join(sorted(set(data) - known))}; known: {', '.join(sorted(known))}")
    one = lambda key: str(cfg.get(key, "")).split(",")[0].strip()
    changes, told, ranges, warn = {}, [], {}, []
    for field, (key, first, word) in PRESET_RANGES.items():
        lo, hi = (data.get(f"{field}_min", data.get(field)), data.get(f"{field}_max", data.get(field)))
        if lo is None and hi is None:
            continue
        lo, hi = (to_float(v, f"{field} temperature") for v in (hi if lo is None else lo, lo if hi is None else hi))
        if not 0 <= lo <= hi <= CALIB_MAX_TEMP:
            raise ValueError(f"{field} temperature: {lo:g}-{hi:g} deg C is not a range of 0-{CALIB_MAX_TEMP}")
        own = float(one(key)) if re.fullmatch(r"[\d.]+", one(key)) else None
        value = min(hi, max(lo, math.floor((lo + hi) / 2 / PRESET_TEMP_STEP + 0.5) * PRESET_TEMP_STEP if own is None else own))
        changes[key] = f"{value:g}"
        text_ = f"{word} {value:g} deg C" if hi == lo else f"{word} {lo:g}-{hi:g} deg C (" + (
            f"set {value:g}" if own is None else f"base value {value:g} kept" if own == value else f"set {value:g}, the base has {own:g}")
        if own is not None and re.fullmatch(r"[\d.]+", one(first)):
            start = min(hi, max(lo, value + float(one(first)) - own))
            changes[first] = f"{start:g}"
            text_ += f", first layer {start:g}" if start != value else ""
        told.append(text_ + (")" if hi > lo else ""))
        ranges[key] = [lo, hi]
    for field, (key, unit) in PRESET_DATA.items():
        if data.get(field) is not None:
            v = to_float(data[field], field)
            changes[key] = f"{v:g}"
            told.append(f"{field.replace('_', ' ')} {v:g} {unit}")
    if data.get("drying"):
        told.append("drying: " + " ".join(str(data["drying"]).split())[:120])
    for k, v in (data.get("settings") or {}).items():
        changes[re.sub(r"\[0\]$", "", str(k))] = str(v)
        told.append(f"{k} {v}")
    kind = " ".join(str(data.get("type") or "").split())
    if kind and kind.lower() != one("filament_type").lower():
        warn.append(f"the data sheet says {kind}, the base is a {one('filament_type') or 'filament without type'} preset: cooling, speeds and "
                    f"everything the data sheet does not name come from the base, so choose a base of the same type")
    return changes, told, ranges, warn


def preset_record(name):
    """What calibration_preset kept for a filament preset (PRESET_DIR/<name>.json): data, ranges, versions. {} if none."""
    want = _safe_name(name).lower()
    for f in sorted(PRESET_DIR.glob("*.json")) if PRESET_DIR.exists() else []:
        if f.stem.lower() == want:
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return {}
            return d if isinstance(d, dict) else {}
    return {}


def calibration_preset(name, base, data=None, vendor=None, colour=None, source=None, confirm=False, base_dir=None):
    """NEW filament preset for a calibration: complete copy of base + the values of a data sheet = version
    0.1.0 (without data 0.0.1). Without confirm only the plan. Never overwrites or changes a preset."""
    root = Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    cfg = full_filament(base, root)[0]
    changes, told, ranges, warn = preset_data_values(data, cfg)
    if vendor:
        changes["filament_vendor"] = " ".join(str(vendor).split())
    colour = " ".join(str(colour or "").split())
    if re.fullmatch(r"#[0-9A-Fa-f]{6}", colour):
        changes["filament_colour"] = colour
    elif colour:
        told.append(f"colour {colour[:40]}")
    old = notes_plain(cfg)
    before = preset_versions(old)
    version = PRESET_VERSIONS["data" if data or before else "blank"]
    if before:
        told.insert(0, f"copy of '{base}' at v{before[-1]['version']}, its values are taken over until they are verified")
        ranges = {**preset_record(base).get("ranges", {}), **ranges}  # the data sheet of the base still sets the limits
    src = " ".join(str(source or "").split())[:200]
    text_ = (f"data sheet{f' ({src})' if src else ''}: " if data else "") + "; ".join(told) if data or before else f"copy of '{base}', no data yet"
    line = f"{PRESET_VERSION_LINE}{version}, {time.strftime('%Y-%m-%d')}: {text_}"
    p = filament_preset_create(name, base, changes, (old + "\n" if old else "") + line, confirm, base_dir)
    if not p.get("ok"):
        return p
    out = {**p, "version": version, "version_line": line, "ranges": ranges}
    if warn:
        out["warnings"] = warn
    if not confirm:
        return out
    PRESET_DIR.mkdir(parents=True, exist_ok=True)
    rec = PRESET_DIR / f"{_safe_name(p['name'])}.json"
    rec.write_text(json.dumps({"name": p["name"], "base": base, "created": time.strftime("%Y-%m-%d %H:%M"), "source": src, "data": data or {},
                               "ranges": ranges, "versions": [{"version": version, "date": time.strftime("%Y-%m-%d"), "text": text_}]},
                              indent=1, ensure_ascii=False), encoding="utf-8")
    return {**out, "record": str(rec), "next": f"calibration_cycle(action='start', filament='{p['name']}') starts its calibration; the printer "
            "and print preset come from the selection in PrusaSlicer"}


def preset_first(filament=None, base_dir=None):
    """{name, version, file} when the filament preset (default: the one selected in PrusaSlicer) is one of the
    user's own with a SliceMate version line (made by calibration_preset), else None."""
    root = Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    try:
        name = str(filament or selected_presets(root)["filament"]).strip()
        hit = next((f for f in (root / "filament").glob("*.ini") if f.stem.lower() == name.lower()), None)
        vs = preset_versions(notes_plain(full_filament(hit.stem, root)[0])) if hit else []
    except (OSError, ValueError):
        return None
    return {"name": hit.stem, "version": vs[-1]["version"], "file": str(hit)} if vs else None


def preset_first_config(name, base_dir=None):
    """Settings file for the tests of a preset-first calibration: the printer and print preset that are
    selected in PrusaSlicer and the filament preset <name> as it is saved now."""
    return selected_config(base_dir, True, filament=name, out=PRESET_DIR / f"{_safe_name(name)}_settings.ini")


def preset_nozzle_note(cfg, nozzle_mm, high_flow):
    """Text when a filament preset's own condition names another nozzle than the printer preset has, else None.
    Only the plain forms nozzle_diameter[0]==X and [!]nozzle_high_flow[0] are read; anything else says nothing."""
    cond = str(cfg.get("compatible_printers_condition", ""))
    sizes = sorted({float(x) for x in re.findall(r"nozzle_diameter\[0\]\s*==\s*(\d+(?:\.\d+)?)", cond)})
    flow = re.search(r"(!\s*)?nozzle_high_flow\[0\]", cond)
    wrong_size = bool(sizes) and not any(abs(x - nozzle_mm) < 1e-6 for x in sizes)
    wrong_flow = flow is not None and high_flow is not None and bool(flow.group(1)) == bool(high_flow)
    if not (wrong_size or wrong_flow):
        return None
    made = (" / ".join(f"{x:g}" for x in sizes) + " mm " if sizes else "") + ("" if flow is None else "standard flow " if flow.group(1) else "high flow ")
    return (f"the filament preset is made for a {made}nozzle, the printer preset selected in PrusaSlicer has {nozzle_mm:g} mm"
            f"{' high flow' if high_flow else ''}: select the matching printer preset, or make the filament preset from a base for this nozzle")


def calib_preset_refresh(s, base_dir=None):
    """Preset-first calibration: take the settings of the next test from the presets as they are saved now (printer
    and print preset selected in PrusaSlicer, the calibration's own filament preset). Returns the reason when
    that cannot be done, None when it is done."""
    own = preset_first(s["filament"], base_dir)
    if own is None:
        return f"the filament preset '{s['filament']}' is not in PrusaSlicer's folder any more, or its notes lost the SliceMate version line"
    try:
        base = preset_first_config(own["name"], base_dir)
    except (OSError, ValueError) as e:
        return f"the presets selected in PrusaSlicer could not be read: {e}"
    cfg, _ = read_config_file(base)
    one = lambda key: str(cfg.get(key, "")).split(",")[0].strip().strip('"')
    nozzle, hf = to_float(one("nozzle_diameter") or 0.4, "nozzle_diameter"), {"1": True, "0": False}.get(one("nozzle_high_flow"))
    if abs(nozzle - s["nozzle_mm"]) > 1e-6 or bool(hf) != bool(s["high_flow"]):
        return (f"the printer preset selected in PrusaSlicer ('{one('printer_settings_id')}') has a {nozzle:g} mm{' high flow' if hf else ''} nozzle, "
                f"this calibration is for {s['nozzle_mm']:g} mm{' high flow' if s['high_flow'] else ''}: select its printer preset in PrusaSlicer first")
    p = calib_session_file(s["filament"], s["nozzle_mm"], s["high_flow"])
    s["config"] = ini_profile(p.stem, str(base), validate=False, out_dir=p.parent)["file"]
    s["presets"], s["preset_version"] = {k: one(f"{k}_settings_id") for k in PRESET_KINDS}, own["version"]
    root = Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    note = preset_nozzle_note(full_filament(own["name"], root)[0], nozzle, hf)
    s.pop("preset_warning", None)
    if note:
        s["preset_warning"] = note
    return None


def slicer_open():
    """Is a PrusaSlicer main window open? It reads presets only when it starts and writes them back when the
    user saves one, so a preset must not be changed underneath it."""
    try:
        return bool(Slicer._windows())
    except Exception:
        return False


def preset_final(version):
    """True for a version that calibration_finish set: 1.0.0, 1.1.0 ... (a change afterwards gives 1.0.1)."""
    a, _, c = (int(x) for x in str(version).split("."))
    return a >= 1 and c == 0


def preset_next_version(versions, final=False):
    """Version after the last line of preset_versions: a calibration step raises the last number (a blank copy
    starts at 0.1.1), the finish gives PRESET_VERSIONS['final'] and after that the next middle number."""
    a, b, c = (int(x) for x in (versions[-1]["version"] if versions else PRESET_VERSIONS["blank"]).split("."))
    if final:
        return PRESET_VERSIONS["final"] if a == 0 else f"{a}.{b + 1}.0"
    return "0.1.1" if (a, b) == (0, 0) else f"{a}.{b}.{c + 1}"


def filament_preset_update(name, changes, text_, pressure_advance=None, final=False, base_dir=None):
    """Change a filament preset that calibration_preset made (it has a version line; no other preset is ever
    changed): changes in GUI notation, pressure_advance = (value, nozzle mm, high flow) as one line of the start
    G-code, text_ = what the new version line says. The file before the change is kept in PRESET_VERSIONS_DIR,
    the new one is checked by PrusaSlicer's CLI first and replaces the old one in one step. Not while
    PrusaSlicer is open."""
    root = Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    own = preset_first(name, root)
    if own is None:
        raise ValueError(f"'{name}' is not a filament preset made by calibration_preset (no version line in its notes): it is not changed")
    if slicer_open():
        return {"ok": False, "close_prusaslicer": True, "error": "PrusaSlicer is open: it would not see the change and could write its old values back. "
                "Ask the user to save the project and close PrusaSlicer, then repeat"}
    path = Path(own["file"])
    cfg = full_filament(own["name"], root)[0]
    new, errors, diff = dict(cfg), [], {}
    for k, v in (changes or {}).items():
        ini, why = _preset_value(k, v, cfg)
        if ini is None:
            errors.append(f"{k}: {why}")
        elif not _same_value(ini, cfg.get(k, "")):
            new[k], diff[k] = ini, {"before": cfg.get(k), "new": ini}
    if errors:
        return {"ok": False, "errors": errors}
    expect = {k: d["new"] for k, d in diff.items()}
    if pressure_advance is not None:
        new["start_filament_gcode"], added = add_pressure_advance(cfg.get("start_filament_gcode"), *pressure_advance)
        if new["start_filament_gcode"] != cfg.get("start_filament_gcode"):
            diff["pressure_advance"] = {"new": pressure_advance[0], "line": added}
            expect["start_filament_gcode"] = new["start_filament_gcode"]
    notes = notes_plain(cfg)
    versions = preset_versions(notes)
    version = preset_next_version(versions, final)
    line = f"{PRESET_VERSION_LINE}{version}, {time.strftime('%Y-%m-%d')}: {' '.join(str(text_).split())}"
    t = (notes + "\n" + line).replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "\\n")
    new["filament_notes"] = f'"{t}"'
    body = f"# generated by SliceMate-mcp {VERSION} on {time.strftime('%Y-%m-%d at %H:%M:%S')}\n" + "".join(f"{k} = {new[k]}\n" for k in sorted(new))
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        probe = Path(td) / "preset.ini"
        probe.write_text(body, encoding="utf-8", newline="\n")
        chk = validate_ini(probe, expect)
    if not chk.get("ok") and not chk.get("skipped"):
        return {"ok": False, "error": "PrusaSlicer did not accept the changed preset: nothing written", "validation": chk, "changes": diff}
    PRESET_VERSIONS_DIR.mkdir(parents=True, exist_ok=True)
    keep = PRESET_VERSIONS_DIR / f"{_safe_name(own['name'])}_v{own['version']}_{time.strftime('%Y%m%d_%H%M%S')}.ini"
    n = 1
    while keep.exists():  # two changes within one second
        n += 1
        keep = keep.with_name(f"{keep.stem.split('__')[0]}__{n}.ini")
    shutil.copy2(path, keep)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(body, encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    rec = preset_record(own["name"]) or {"name": own["name"], "versions": []}
    rec.setdefault("versions", []).append({"version": version, "date": time.strftime("%Y-%m-%d"), "text": " ".join(str(text_).split()), "before": keep.name})
    PRESET_DIR.mkdir(parents=True, exist_ok=True)
    (PRESET_DIR / f"{_safe_name(own['name'])}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"ok": True, "name": own["name"], "version": version, "version_before": own["version"], "changes": diff, "file": str(path),
            "before_kept": str(keep), "validation": chk, "version_line": line}


def calib_preset_sync(s, why, base_dir=None):
    """Preset-first calibration: write the valid results of the session into its filament preset where the
    preset still has other values (new version, old file kept). The first layer temperature keeps its distance
    to the temperature. Nothing differs = nothing written. A failure (PrusaSlicer open, value refused) is kept
    in the session as 'preset_pending' and tried again before the next test."""
    root = Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    own = preset_first(s["filament"], root)
    if own is None:
        out = {"ok": False, "error": f"the filament preset '{s['filament']}' is not in PrusaSlicer's folder any more, or its notes lost the SliceMate version line"}
    else:
        cfg = full_filament(own["name"], root)[0]
        num = lambda key: str(cfg.get(key, "")).split(",")[0].strip().rstrip("%")
        differs = lambda key, v: not re.fullmatch(r"-?\d*\.?\d+", num(key)) or abs(float(num(key)) - v) > 1e-9
        found, changes, told, pa = calib_found(s), {}, [], None
        for k in CALIB_VALUES:
            if k in found and differs(k, found[k]):
                changes[k] = f"{found[k]:g}" + ("%" if "shrinkage" in k else "")
                told.append(f"{k.replace('filament_', '').replace('_', ' ')} {changes[k]}")
                if k == "temperature" and re.fullmatch(r"\d*\.?\d+", num(k)) and re.fullmatch(r"\d*\.?\d+", num("first_layer_temperature")):
                    first = min(CALIB_MAX_TEMP, found[k] + float(num("first_layer_temperature")) - float(num(k)))
                    changes["first_layer_temperature"] = f"{first:g}"
                    told.append(f"first layer {first:g}")
        if "pressure_advance" in found:
            hf = s["high_flow"]
            now = active_pressure_advance("preset.ini", {**cfg, "nozzle_diameter": f"{s['nozzle_mm']:g}", "nozzle_high_flow": "" if hf is None else "1" if hf else "0"})
            if now is None or abs(now - found["pressure_advance"]) > 1e-9:
                pa = (found["pressure_advance"], s["nozzle_mm"], hf)
                told.append(f"pressure advance {found['pressure_advance']:g} ({s['nozzle_mm']:g} mm{' high flow' if hf else ''} nozzle)")
        if not told:
            out = {"ok": True, "version": own["version"], "changes": {}, "note": "the preset already has the results"}
        else:
            late = [st for st, state in calib_steps(s) if state == "outdated"]
            out = filament_preset_update(own["name"], changes, f"{why}: " + ", ".join(told) + (f"; now outdated, test again: {', '.join(late)}" if late else ""),
                                         pa, False, base_dir)
    if out.get("ok"):
        s.pop("preset_pending", None)
        s["preset_version"] = out["version"]
    else:
        s["preset_pending"] = out.get("error") or "; ".join(out.get("errors", []))
    calib_session_store(s)
    return out


def calib_preset_finish(s, confirm=False, spool=None, base_dir=None):
    """End of a preset-first calibration: every step of the level done or left out, the preset has the results,
    a sliced control print contains them: then the preset becomes PRESET_VERSIONS['final'] (after a later
    change 1.1.0 ...). No second preset is created."""
    root = Path(base_dir) if base_dir else Path(os.environ.get("APPDATA", "")) / "PrusaSlicer"
    found = calib_found(s)
    keys = (*CALIB_VALUES[:3], "pressure_advance", *(k for k in CALIB_VALUES[3:] if k in found))
    num = lambda v: None if v in (None, "") else float(v)
    out = {"filament": s["filament"], "nozzle": calib_view(s)["nozzle"],
           "results": [{"setting": k, "before": num(s["before"].get(k)), "after": found.get(k, "unchanged")} for k in keys]}
    if "ironing" in found:
        out["print_settings"] = {k: found[k] for k in ("ironing", "ironing_speed", "ironing_flowrate")}
        out["print_settings_note"] = "ironing belongs to the print settings: apply with set_settings if wanted"
    if "z_offset" in found:
        out["printer_settings"] = {"z_offset": found["z_offset"]}
        out["printer_settings_note"] = "from the first layer test; belongs to the printer settings (General > Z offset): apply with set_settings if wanted"
    own = preset_first(s["filament"], root)
    if own is None:
        return {**out, "ok": False, "error": f"the filament preset '{s['filament']}' is not in PrusaSlicer's folder any more, or its notes lost the SliceMate version line"}
    versions = preset_versions(notes_plain(full_filament(own["name"], root)[0]))
    target = preset_next_version(versions, True)
    out["version"] = {"now": own["version"], "after": target}
    states = calib_steps(s)
    missing = [f"{st} ({'taken over, not tested' if state == 'copied' else state})" for st, state in states if state not in ("done", "skipped")]
    if missing:
        return {**out, "ok": False, "error": f"version {target} needs every step of level '{s['level']}': still to do: {', '.join(missing)}. "
                "Finish them, or leave one out with calibration_cycle(action='skip') when the user wants that"}
    if not any(k in found for k in keys):
        return {**out, "ok": False, "error": "no result yet: nothing to check"}
    if spool is not None:
        find_spool(load_spools(), spool)  # a wrong name must not be found out after the preset is written
    if not confirm:
        if preset_final(own["version"]) and not s.get("preset_pending") and s.get("preset") == own["name"] and s.get("preset_final") == own["version"]:
            return {**out, "ok": True, "version": own["version"], "note": f"the preset is version {own['version']} already and nothing changed since"}
        return {**out, "ok": True, "needs_confirmation": True,
                "note": f"nothing written yet: show the table and ask. With confirm=true a control print is sliced and checked for the values, then the "
                        f"preset becomes version {target}; no other preset is created"}
    up = calib_preset_sync(s, "results of the calibration", base_dir)
    if not up.get("ok"):
        return {**out, **up}
    why = calib_preset_refresh(s, base_dir)
    if why:
        return {**out, "ok": False, "error": why}
    cfg = full_filament(own["name"], root)[0]
    ctl = calib_control(s, cfg, {k: found[k] for k in keys if k in found})
    if not ctl.get("ok"):
        return {**out, **ctl, "error": f"{ctl.get('error')}: the preset stays version {s.get('preset_version')}"}
    left = [st for st, state in states if state == "skipped"]
    told = ", ".join(f"{k.replace('filament_', '').replace('_', ' ')} {found[k]:g}{'%' if 'shrinkage' in k else ''}" for k in keys if k in found)
    hf = " high flow" if s["high_flow"] else ""
    fin = filament_preset_update(own["name"], {}, f"calibrated (level {s['level']}, {s['nozzle_mm']:g} mm{hf} nozzle, control print checked): {told}"
                                 + (f"; left out: {', '.join(left)}" if left else ""), None, True, base_dir)
    if not fin.get("ok"):
        return {**out, **fin, **{k: v for k, v in ctl.items() if k != "ok"}}
    s["preset"], s["preset_version"], s["preset_final"] = own["name"], fin["version"], fin["version"]
    calib_session_store(s)
    out = {**out, **fin, **{k: v for k, v in ctl.items() if k != "ok"},
           "note": f"'{own['name']}' is version {fin['version']} now: calibrated. PrusaSlicer shows the values after its next start; the control print can be printed as a last test"}
    if spool is not None:
        out["spool"] = spool_save(spool=spool, profile=own["name"])["spool"]
    return out


def preset_calibration_note(filament, file):
    """Text for the pre-print check when the file's filament preset is one made by calibration_preset whose
    calibration is not finished; None otherwise, and for a calibration test (it has a step list next to it)."""
    own = preset_first(filament) if filament else None
    if own is None or preset_final(own["version"]) or Path(str(file) + ".json").exists():
        return None
    return (f"'{own['name']}' is version {own['version']}: its calibration is not finished (calibration_cycle shows what is open; "
            f"{PRESET_VERSIONS['final']} or a later x.y.0 = calibrated)")


# =============================================================================================
# PrusaPATuner results (v2.6.5): pressure advance and max flow measured with the load cell
# =============================================================================================
# PATuner (CNC Kitchen) measures both values without a test print and keeps every run as a file. Its web
# page runs on this PC; SliceMate asks it for the list of runs and lets it analyse the newest ones again.
# Nothing else is called: no start, no cancel, no settings. The address must be this PC.


def patuner_call(path, post=False, timeout=90):
    """JSON answer of the local PATuner for one of the reading paths (PATUNER_PATHS)."""
    import urllib.error
    import urllib.parse
    import urllib.request
    if urllib.parse.urlsplit(PATUNER_URL).hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("PATUNER_URL must be an address of this PC (127.0.0.1)")
    if not PATUNER_PATHS.fullmatch(path):
        raise ValueError(f"not a reading path of PATuner: {path}")
    req = urllib.request.Request(PATUNER_URL.rstrip("/") + path, data=b"" if post else None, method="POST" if post else "GET")
    try:
        # No proxy: the address is this PC.
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout) as r_:
            return json.loads(r_.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise RuntimeError(f"PATuner does not answer at {PATUNER_URL} ({e}). Start PATuner on this PC first; SliceMate only reads its saved runs")


def patuner_results(hours=24, filament=None, apply=False, runs=3):
    """Pressure advance and max flow from the newest PATuner runs (at most runs each, not older than hours).
    Several runs at the same temperature: pressure advance = their mean, max flow = their median (until 2.7.1: the
    lowest, which let one low outlier decide). apply=True
    stores them in the calibration session (default: the last used one) as results of pressure_advance and max_flow."""
    hours, now = to_float(hours, "hours"), time.time()
    if not 0 < hours <= 24 * 30:
        raise ValueError("hours must be 0-720")
    conf = patuner_call("/api/config")

    def recent(path, prefix):
        """Newest saved runs of one kind, newest first."""
        rs = [r_ for r_ in patuner_call(path).get("runs", []) if re.fullmatch(prefix + r"_\d+\.npz", str(r_.get("filename", "")))
              and now - float(r_.get("mtime_unix") or 0) <= hours * 3600]
        return sorted(rs, key=lambda r_: r_["mtime_unix"], reverse=True)[:runs]

    def row(r_, key, value, lo, hi):
        """One run in plain terms; a value outside lo-hi counts as not found."""
        ok = isinstance(value, (int, float)) and lo <= value <= hi
        return {"run": r_["filename"], "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(r_["mtime_unix"])),
                "temperature": r_.get("nozzle_temp") or None, "label": r_.get("filament_label") or None, key: round(value, 4) if ok else None}
    pa, flow = [], []
    for r_ in recent("/api/runs", "run"):
        a = patuner_call(f"/api/runs/{r_['filename']}/analyse", post=True).get("analysis") or {}
        pa.append({**row(r_, "pressure_advance", a.get("bd_k_opt"), 0, CALIB_MAX_PA), "range": a.get("bd_k_range")})
    for r_ in recent("/api/flow/runs", "flow"):
        a = patuner_call(f"/api/flow/runs/{r_['filename']}/analyse", post=True).get("analysis") or {}
        flow.append(row(r_, "max_flow", a.get("recommended_max_flow"), 2, CALIB_MAX_FLOW))
    out = {"ok": True, "source": f"PrusaPATuner at {PATUNER_URL}", "patuner_nozzle_mm": conf.get("nozzle_diameter"), "hours": hours}
    found = {}
    for key, rows, unit in (("pressure_advance", pa, "s"), ("max_flow", flow, "mm3/s")):
        good = [x for x in rows if x[key] is not None]
        # Only runs at the temperature of the newest one belong together.
        same = [x for x in good if x["temperature"] is None or good[0]["temperature"] is None or abs(x["temperature"] - good[0]["temperature"]) <= 1]
        if not same:
            out[key] = {"value": None, "runs": rows, "note": f"no run with a result in the last {hours:g} h"}
            continue
        vs = [x[key] for x in same]
        mid = sorted(vs)[len(vs) // 2] if len(vs) % 2 else sum(sorted(vs)[len(vs) // 2 - 1:len(vs) // 2 + 1]) / 2
        value = round(sum(vs) / len(vs), 3) if key == "pressure_advance" else math.floor(mid * 2 + 1e-9) / 2
        found[key] = (value, same[0]["temperature"])
        out[key] = {"value": value, "unit": unit, "temperature": same[0]["temperature"], "from_runs": len(same), "runs": rows,
                    "how": "mean of the runs, rounded to 0.001" if key == "pressure_advance" else
                           "median of the runs, rounded down to 0.5; PATuner's own safety margin is already in it"}
        if key == "max_flow" and len(vs) > 1 and max(vs) - min(vs) > PATUNER_FLOW_SPREAD * mid:
            out[key]["warning"] = (f"the runs differ by {max(vs) - min(vs):.1f} mm3/s ({min(vs):g} to {max(vs):g}): "
                                   "repeat the measurement before using the median")
        if key == "pressure_advance" and max(vs) - min(vs) > 0.006:
            out[key]["warning"] = f"the runs differ by {max(vs) - min(vs):.3f}: repeat the measurement before using the mean"
        if len(good) > len(same):
            out[key]["note"] = "runs at another temperature were left out"
    if not found:
        return {**out, "ok": False, "error": f"PATuner has no run with a result in the last {hours:g} h"}
    if not apply:
        out["next"] = "show the values to the user; apply=true stores them in the calibration session (after the user's OK)"
        return out
    s = calib_pick(filament)
    noz = conf.get("nozzle_diameter")
    if isinstance(noz, (int, float)) and abs(noz - s["nozzle_mm"]) > 0.01:
        return {**out, "ok": False, "error": f"PATuner is set to a {noz:g} mm nozzle, the calibration of '{s['filament']}' is for {s['nozzle_mm']:g} mm: nothing stored"}
    temp = calib_found(s).get("temperature") or to_float(s["before"].get("temperature") or 0, "temperature")
    warn = [f"{k.replace('_', ' ')} was measured at {t:g} deg C, the calibration prints at {temp:g}" for k, (_, t) in found.items() if t and temp and abs(t - temp) > 5]
    outdated, stored = [], {}
    for key, step, name in (("max_flow", "max_flow", "filament_max_volumetric_speed"), ("pressure_advance", "pressure_advance", "pressure_advance")):
        if key in found:
            detail = {"runs": [x["run"] for x in out[key]["runs"] if x[key] is not None], "measured_at": found[key][1]}
            outdated += calib_store_external(s, step, {name: found[key][0]}, "PATuner", **detail)
            stored[step] = found[key][0]
    if "pressure_advance" in stored:
        s["results"]["pressure_advance_fine"] = {"status": "skipped", "values": {}, "reason": "measured with the load cell (PATuner)"}
        s["tests"].pop("pressure_advance_fine", None)
    calib_session_store(s)
    if s.get("preset_first"):
        out["preset_update"] = calib_preset_sync(s, "measured with PATuner")
    out.update(stored=stored, outdated=[st for st in dict.fromkeys(outdated) if s["results"].get(st, {}).get("status") == "outdated"], session=calib_view(s))
    if "temperature" in CALIB_LEVELS[s["level"]] and s["results"].get("temperature", {}).get("status") != "done":
        out["note"] = "the temperature test of this calibration is still open: a new temperature makes these two values outdated, read PATuner again then"
    if warn:
        out["warning"] = "; ".join(warn) + ": pressure advance falls and the flow limit rises with the temperature, measure again at the right one"
    return out


# =============================================================================================
# Calibration report (v2.6.5): one page per filament
# =============================================================================================


def calibration_report(filament=None, write=True):
    """The session as a Markdown page: values before / after, every test with status, result and source, all
    readings. write=True keeps it in calibration/reports/ under a new name (nothing is overwritten)."""
    s = calib_pick(filament)
    found, view = calib_found(s), calib_view(s)
    show = lambda v: "" if v in (None, "") else f"{v:g}" if isinstance(v, (int, float)) else str(v)
    L = [f"# Filament calibration: {s['filament']}", "", f"Report v1.0.0, written {time.strftime('%Y-%m-%d %H:%M')} by SliceMate-mcp v{VERSION}.", "",
         "| | |", "|---|---|", f"| Filament preset | {s['filament']} |", f"| Nozzle | {view['nozzle']} |", f"| Level | {s['level']} |",
         f"| Started | {s['created']} |", f"| Last change | {s.get('updated', '')} |", f"| Progress | {view['progress']} tests |"]
    if s.get("like"):
        L.append(f"| Based on | {s['like']} (results taken over) |")
    if s.get("preset"):
        L.append(f"| New preset | {s['preset']} |")
    L += ["", "## Values", "", "| Setting | Before | After |", "|---|---|---|"]
    for k, nm in CALIB_NAMES.items():
        if k in found or s["before"].get(k) not in (None, ""):
            L.append(f"| {nm} | {show(s['before'].get(k))} | {show(found[k]) if k in found else 'unchanged'} |")
    extra = {k: found[k] for k in ("ironing_speed", "ironing_flowrate", "z_offset") if k in found}
    if extra:
        L += ["", "Not part of the filament preset: " + ", ".join(f"{k.replace('_', ' ')} {show(v)}" for k, v in extra.items()) + "."]
    L += ["", "## Tests", "", "| Test | Status | Result | Source | Date |", "|---|---|---|---|---|"]
    for st in CALIB_ORDER:
        r_ = s["results"].get(st)
        if not r_ and st not in CALIB_LEVELS[s["level"]]:
            continue
        state = r_["status"] if r_ else "printing" if st in s["tests"] else "open"
        vals = ", ".join(f"{k.replace('filament_', '').replace('_', ' ')} {show(v)}" for k, v in (r_ or {}).get("values", {}).items())
        src = "" if not r_ else f"taken over from {r_['copied_from']}" if r_.get("copied_from") else r_.get("source") or \
            (Path(r_["test"]).name if r_.get("test") else r_.get("reason", ""))
        L.append(f"| {st.replace('_', ' ')} | {state} | {vals} | {src} | {(r_ or {}).get('date') or ''} |")
    if s["history"]:
        L += ["", "## Readings", "", "| Date | Test | Reading | Result |", "|---|---|---|---|"]
        for h in s["history"]:
            read = h.get("source") or ", ".join(x for x in (f"height {h['z']:g} mm" if h.get("z") is not None else "", f"tile / line {h['tile']}" if h.get("tile") is not None else "",
                                                        "caliper " + " / ".join(show(v) for v in h["readings"]) if h.get("readings") else "") if x)
            L.append(f"| {h.get('date', '')} | {h['step'].replace('_', ' ')} | {read} | {', '.join(f'{k} {show(v)}' for k, v in h.get('values', {}).items())} |")
    notes = [f"Not finished or outdated: {', '.join(st.replace('_', ' ') for st, state in calib_steps(s) if state not in ('done', 'skipped'))}."
             if any(state not in ("done", "skipped") for _, state in calib_steps(s)) else "All tests of this level are done or skipped.",
             "Valid for this filament, this nozzle and this printer."]
    L += ["", "## Notes", ""] + [f"- {n}" for n in notes] + [""]
    text_ = "\n".join(L)
    out = {"ok": True, "filament": s["filament"], "markdown": text_}
    if write:
        folder = CALIB_DIR / "reports"
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / f"{calib_session_file(s['filament'], s['nozzle_mm'], s['high_flow']).stem}_{time.strftime('%Y%m%d_%H%M%S')}.md"
        with open(dest, "x", encoding="utf-8", newline="\n") as fh:  # 'x': never over an existing report
            fh.write(text_)
        out["file"] = str(dest)
    return out


# =============================================================================================
# Series planner (v2.3.0): n pieces, several plates, nights and a deadline
# =============================================================================================
# A plate can only be started when somebody is there to clear the bed; a running plate may go on
# through the night. That is the whole model: start = previous end + change time, moved to the next
# waking time if it falls into the night.


def _clock(text_, now, what):
    """Datetime of 'HH:MM' (next time it comes up), 'tomorrow HH:MM', 'YYYY-MM-DD HH:MM' or 'now'."""
    from datetime import datetime, timedelta
    t = str(text_).strip().lower()
    if t == "now":
        return now
    m = re.fullmatch(r"(tomorrow\s+)?(\d{1,2})[:.](\d{2})", t)
    try:
        if m:
            d = now.replace(hour=int(m.group(2)), minute=int(m.group(3)), second=0, microsecond=0)
            if m.group(1):
                return d + timedelta(days=1)
            return d if d >= now - timedelta(minutes=1) else d + timedelta(days=1)
        return datetime.fromisoformat(t.replace("t", " "))
    except ValueError:
        raise ValueError(f"{what}: use HH:MM, 'tomorrow HH:MM' or YYYY-MM-DD HH:MM (got '{text_}')")


def _minutes(t):
    """Minutes since midnight of 'HH:MM'."""
    m = re.fullmatch(r"(\d{1,2})[:.](\d{2})", str(t).strip())
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise ValueError(f"sleep times must be HH:MM (got '{t}')")
    return int(m.group(1)) * 60 + int(m.group(2))


def series_schedule(plates, minutes, first, change, sleep):
    """[(start, end)] of plates prints of minutes each; no start between sleep = (from, to) minutes of day."""
    from datetime import timedelta
    out, t = [], first
    for _ in range(plates):
        if sleep:
            a, b = sleep
            now = t.hour * 60 + t.minute
            if (a <= now < b) if a < b else (now >= a or now < b):
                wake = t.replace(hour=b // 60, minute=b % 60, second=0, microsecond=0)
                t = wake if wake > t else wake + timedelta(days=1)
        e = t + timedelta(minutes=minutes)
        out.append((t, e))
        t = e + timedelta(minutes=change)
    return out


def series_plan(pieces, file=None, per_plate=None, minutes=None, grams=None, start="now", deadline=None, done=0,
                change_min=10, heatup_min=5, sleep_from=None, sleep_to=None, after_current=False, spool=None, now=None):
    """Plan a series: number of plates, start times, end, filament, and whether the deadline holds.
    Time, weight and pieces per plate come from the G-code (default: newest export) unless given."""
    from datetime import datetime, timedelta
    now = now or datetime.now().replace(second=0, microsecond=0)
    left = int(pieces) - int(done)
    if int(pieces) < 1 or int(done) < 0 or left < 1:
        raise ValueError("nothing left to print: check pieces and done")
    src, one, mat = None, None if grams is None else to_float(grams, "grams"), ""
    if minutes is None or per_plate is None or one is None:
        try:
            src = ascii_gcode(file or latest_gcode())
            _, _, summ, names = _gcode_summary(src)
            if minutes is None:
                minutes = (Slicer.duration_s(summ.get("estimated printing time (normal mode)")) or 0) / 60
            per_plate = per_plate or len(names) or None
            if one is None:
                one = gcode_grams(src)[1]
        except (ValueError, FileNotFoundError):
            if minutes is None or per_plate is None:
                raise
    if not minutes or not per_plate:
        raise ValueError("print time or pieces per plate not readable from the G-code: give minutes and per_plate")
    run = to_float(minutes, "minutes") + to_float(heatup_min, "heatup_min")
    change, per_plate = to_float(change_min, "change_min"), int(per_plate)
    plates = -(-left // per_plate)
    if plates > 200:
        raise ValueError(f"{plates} plates: too many for one plan")
    if (sleep_from is None) != (sleep_to is None):
        raise ValueError("give both sleep_from and sleep_to")
    sleep = (_minutes(sleep_from), _minutes(sleep_to)) if sleep_from is not None else None
    if sleep and sleep[0] == sleep[1]:
        raise ValueError("sleep_from and sleep_to must differ")
    first, notes = _clock(start, now, "start"), []
    if after_current:
        job = (link_status().get("job") or {}).get("time_remaining_s")
        if job:
            free = now + timedelta(minutes=round(job / 60) + change)
            first = max(first, free)
            notes.append(f"printer is busy until about {(now + timedelta(seconds=job)):%H:%M}")
    plan = series_schedule(plates, run, first, change, sleep)
    fmt = lambda t: f"{t:%a %d.%m. %H:%M}"
    res = {"ok": True, "pieces_left": left, "per_plate": per_plate, "plates": plates, "minutes_per_plate": round(run),
           "schedule": [{"plate": i, "start": fmt(a), "end": fmt(b), "pieces_done": min(int(pieces), int(done) + i * per_plate)}
                        for i, (a, b) in enumerate(plan, 1)],
           "finished": fmt(plan[-1][1]), "file": str(src) if src else None}
    if deadline:
        dl = _clock(deadline, first, "deadline")
        spare = (dl - plan[-1][1]).total_seconds() / 60
        res.update(deadline=fmt(dl), in_time=spare >= 0, spare_min=round(spare))
        if spare < 0:
            # The slowest plate that would still make it (same start times rule), to the minute.
            ok = [m for m in range(5, int(run)) if series_schedule(plates, m, first, change, sleep)[-1][1] <= dl]
            res["in_time_pieces"] = min(left, per_plate * sum(1 for _, b in plan if b <= dl)) + int(done)
            res["needed_minutes_per_plate"] = round(max(ok) - to_float(heatup_min, "heatup_min")) if ok else None
            notes.append("in time only with a shorter print time per plate, more pieces per plate or an earlier start"
                         if ok else "not possible in time, even with very short prints")
    if one:
        res["filament_g"] = round(one * plates, 1)
        try:
            if spool is not None or any(s.get("loaded") and not s.get("archived") for s in load_spools()):
                c = spool_check(None, spool, plates, one)
                res["spool"] = {k: c[k] for k in ("spool", "remaining_g", "enough", "prints_possible")}
        except ValueError as e:
            notes.append(f"spool: {e}")
    if notes:
        res["notes"] = notes
    return res


# =============================================================================================
# Opening project copies in PrusaSlicer (v2.3.0)
# =============================================================================================
# User decision 2026-12-24: SliceMate may open the copies it wrote, after an OK. It always uses a NEW
# PrusaSlicer window: the open project stays as it is, saved or not. PrusaSlicer then asks itself how
# to load the file ("Load project file"); as with every dialog, the user answers it.


def project_open(file, confirm=False, wait_s=60, extra=()):
    """Open a SliceMate project copy (slices/ or backups/) in a new PrusaSlicer window and make that
    window the one the other tools work with."""
    p = Path(file)
    if not p.is_absolute() and not p.exists():
        p = SLICE_DIR / p.name
    if not p.exists() or p.suffix.lower() != ".3mf":
        raise ValueError(f"no project .3mf: {file}")
    if not any(p.resolve().is_relative_to(d.resolve()) for d in (SLICE_DIR, BACKUP_DIR) if d.exists()):
        raise ValueError("only project copies written by SliceMate (slices/, backups/) are opened; open other projects in PrusaSlicer yourself")
    others = list_windows()
    if not confirm:
        return {"ok": True, "needs_confirmation": True, "file": str(p), "note": "opens a new PrusaSlicer window"
                + (f"; the open project '{others[0]['project']}' stays open and unchanged" if others else "") + ": ask the user, then confirm=true"}
    r = launch_prusaslicer([*extra, str(p)], wait_s)
    if not r.get("ok"):
        return r
    select_window(pid=r["pid"])
    dialogs = Slicer(gui=False).dialog_info()
    return {**r, "file": str(p), "dialog_open": bool(dialogs), "dialogs": dialogs, "windows": list_windows(),
            "next": "In the new window choose 'Open as project' and OK (the MCP never answers dialogs). The tools now work with the "
                    "new window; switch back with prusaslicer_window"}


def list_windows():
    """All PrusaSlicer main windows: [{pid, project, modified, title, active}] in z-order."""
    out = []
    for h, pid in Slicer._windows():
        t = text(h)
        n = t.split(" - PrusaSlicer")[0] if " - PrusaSlicer" in t else ""
        out.append({"pid": pid, "project": n.lstrip("*") or None, "modified": n.startswith("*"), "title": t, "active": False})
    for i, w in enumerate(out):
        w["active"] = w["pid"] == TARGET["pid"] or (i == 0 and TARGET["pid"] not in [x["pid"] for x in out])
    return out


def select_window(project=None, pid=None):
    """Make one PrusaSlicer window the target of all tools (words of its title, or pid)."""
    ws = list_windows()
    if not ws:
        raise NotRunning("PrusaSlicer is not running (no main window found)")
    if pid is None and project:
        words = project.lower().split()
        hit = [w for w in ws if all(x in w["title"].lower() for x in words)]
        if len(hit) != 1:
            raise ValueError(f"'{project}' matches {len(hit)} windows: " + "; ".join(f"{w['title']} (pid {w['pid']})" for w in ws))
        pid = hit[0]["pid"]
    if pid is not None:
        if int(pid) not in [w["pid"] for w in ws]:
            raise ValueError(f"no PrusaSlicer window with pid {pid}")
        TARGET["pid"] = int(pid)
    return {"ok": True, "windows": list_windows()}


# =============================================================================================
# Printables (#24): search, model details, download on request (unofficial GraphQL API)
# =============================================================================================
# The user chose an own local version (2026-11-29) over Prusa's official MCP connector. The API
# (https://api.printables.com/graphql/, introspection disabled) is the one the website uses; its
# fields were found by probing (2026-11-29) and may change: every failure becomes a clean error
# naming the API, never a crash. Standard library only (urllib). Downloads need confirm=true after
# the user's OK, only free models, only from Printables' file host, never overwrite, size-capped.


def printables_query(query, variables=None, timeout=20):
    """POST one GraphQL query; returns its data. Raises RuntimeError with the reason (network,
    HTTP, GraphQL error) so the tools answer {'ok': false, 'error': ...}."""
    import urllib.error
    import urllib.request
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(PRINTABLES_API, data=body, method="POST", headers={
        "User-Agent": f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) PrusaSlicer-Live-MCP/{VERSION}",
        "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            res = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            res = json.loads(e.read().decode("utf-8", "replace"))  # GraphQL errors come with HTTP 400
        except ValueError:
            raise RuntimeError(f"Printables API answered HTTP {e.code}")
    except (urllib.error.URLError, OSError) as e:
        raise RuntimeError(f"Printables not reachable: {getattr(e, 'reason', e)}")
    except ValueError:
        raise RuntimeError("Printables API sent no JSON (the API may have changed)")
    if res.get("errors"):
        raise RuntimeError(f"Printables API: {res['errors'][0].get('message', '?')[:200]} (unofficial API, may have changed)")
    return res.get("data") or {}


def printables_id(model):
    """Model id from an id or a model link ('https://www.printables.com/model/3161-3d-benchy')."""
    m_ = re.search(r"/model/(\d+)", str(model)) or re.fullmatch(r"\s*(\d+)\s*", str(model))
    if not m_:
        raise ValueError(f"not a Printables model id or link: {model}")
    return m_.group(1)


def _p_num(v, nd=None):
    """Number from an API value (the real API sends ratingAvg and file sizes as strings, seen
    2026-11-29): float, rounded to nd places; None when missing or not numeric."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return round(f, nd) if nd is not None else f


def _p_lic(lic):
    """License name with Printables' em dashes as commas ('Creative Commons, Attribution')."""
    n = (lic or {}).get("name")
    return re.sub(r"\s*\u2014\s*", ", ", n).strip(", ") if n else None


def _p_url(pid, slug):
    """Web link of a model."""
    return f"{PRINTABLES_WEB}{pid}-{slug}" if slug else f"{PRINTABLES_WEB}{pid}"


def _p_media(path):
    """Full image link from a filePath."""
    return PRINTABLES_MEDIA + path.lstrip("/") if path else None


def _html_text(html_, limit=1500):
    """Plain text of an HTML description (tags removed, entities decoded), shortened."""
    import html as _h
    t = re.sub(r"<(br|/p|/li|/h\d)\s*/?>", "\n", str(html_ or ""), flags=re.I)
    t = _h.unescape(re.sub(r"<[^>]+>", "", t))
    t = re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()
    return t if len(t) <= limit else t[:limit].rsplit(" ", 1)[0] + " ..."


def printables_search(query, limit=10, ordering="best_match", free_only=False, include_nsfw=False):
    """Search models. ordering: best_match / popular / rating / latest / makes_count. NSFW models are
    hidden unless include_nsfw; free_only drops Store (price) and Club (premium) models."""
    if ordering not in PRINTABLES_ORDER:
        raise ValueError(f"ordering must be one of {', '.join(PRINTABLES_ORDER)}")
    if not str(query or "").strip():
        raise ValueError("no search words given")
    limit = max(1, min(int(limit), 50))
    # Ask for more when filtering, so the result still has 'limit' rows where possible.
    want = limit if include_nsfw and not free_only else min(limit * 3, 60)
    d = printables_query(_P_SEARCH, {"query": str(query), "limit": want, "ordering": ordering})["searchPrints2"]
    rows = []
    for it in d.get("items") or []:
        paid, club = bool(_p_num(it.get("price"))), bool(it.get("premium"))
        if (it.get("nsfw") and not include_nsfw) or (free_only and (paid or club)):
            continue
        rows.append({"id": it["id"], "name": it.get("name"), "url": _p_url(it["id"], it.get("slug")),
                     "author": (it.get("user") or {}).get("publicUsername"), "likes": it.get("likesCount"),
                     "downloads": it.get("downloadCount"), "makes": it.get("makesCount"),
                     "rating": _p_num(it.get("ratingAvg"), 2) or None, "ratings": it.get("ratingCount"),
                     "license": _p_lic(it.get("license")), "category": (it.get("category") or {}).get("name"),
                     "tags": [t["name"] for t in (it.get("tags") or [])][:6], "image": _p_media((it.get("image") or {}).get("filePath")),
                     "published": (it.get("datePublished") or "")[:10], "paid": paid, "club": club})
        if len(rows) >= limit:
            break
    return {"ok": True, "query": query, "ordering": ordering, "total": d.get("totalCount"), "shown": len(rows),
            "models": rows, "note": PRINTABLES_NOTE}


def printables_model(model):
    """Details of one model (id or link): text, files with size, print data, license, images."""
    pid = printables_id(model)
    p = printables_query(_P_DETAIL, {"id": pid}).get("print")
    if not p:
        raise ValueError(f"Printables model {pid} not found (deleted, private or wrong id)")
    files = [{"id": f["id"], "name": f.get("name"), "type": PRINTABLES_FILE_TYPES[k],
              "mb": round((_p_num(f.get("fileSize")) or 0) / 1e6, 2)}
             for k in PRINTABLES_FILE_TYPES for f in (p.get(k) or [])]
    lic = p.get("license") or {}
    return {"ok": True, "id": p["id"], "name": p.get("name"), "url": _p_url(p["id"], p.get("slug")),
            "slug": p.get("slug"), "author": (p.get("user") or {}).get("publicUsername"),
            "summary": p.get("summary"), "description": _html_text(p.get("description")),
            "published": (p.get("datePublished") or "")[:10], "downloads": p.get("downloadCount"),
            "likes": p.get("likesCount"), "makes": p.get("makesCount"),
            "rating": _p_num(p.get("ratingAvg"), 2) or None,
            "license": _p_lic(lic), "license_short": lic.get("abbreviation"),
            "category": " > ".join(c.get("name", "") for c in ((p.get("category") or {}).get("path") or [])),
            "tags": [t["name"] for t in (p.get("tags") or [])],
            "print": {k: v for k, v in {"duration_min": p.get("printDuration"), "pieces": p.get("numPieces"),
                                        "weight_g": p.get("weight"), "nozzles_mm": p.get("nozzleDiameters"),
                                        "layer_heights_mm": p.get("layerHeights"),
                                        "materials": [x["name"] for x in (p.get("materials") or [])],
                                        "printer": (p.get("printer") or {}).get("name")}.items() if v},
            "paid": bool(_p_num(p.get("price"))), "club": bool(p.get("premium")), "nsfw": bool(p.get("nsfw")),
            "files": files, "images": [_p_media(i.get("filePath")) for i in (p.get("images") or [])][:4],
            "note": PRINTABLES_NOTE}


def printables_download(model, files=None, confirm=False, out_dir=None):
    """Download model files (default: all STL files; files = names or ids) into
    downloads/printables/<id>-<slug>/. Without confirm only the plan comes back (ask the user, then
    confirm=true). Free models only, only from Printables' file hosts, existing files are kept.
    If Printables asks for its browser check (bot protection), the result is blocked=True with the model
    link: the user downloads in the browser. The check is never bypassed or retried."""
    import urllib.parse
    import urllib.request
    det = printables_model(model)
    if det["paid"] or det["club"]:
        return {"ok": False, "error": "this is a paid Store / Club model: download it on printables.com yourself",
                "url": det["url"]}
    pick = [f for f in det["files"] if f["type"] == "stl"] if not files else \
        [f for f in det["files"] if f["name"] in files or str(f["id"]) in [str(x) for x in files]]
    if not pick:
        return {"ok": False, "error": "no matching files", "files": det["files"]}
    total = sum(f["mb"] for f in pick)
    if total > PRINTABLES_MAX_MB:
        return {"ok": False, "error": f"{total:.0f} MB is more than the {PRINTABLES_MAX_MB} MB limit: choose files"}
    folder = Path(out_dir) if out_dir else PRINTABLES_DIR / _safe_name(f"{det['id']}-{det.get('slug') or 'model'}")
    plan = [{"name": f["name"], "type": f["type"], "mb": f["mb"],
             "exists": (folder / _safe_name(Path(f["name"]).name)).exists()} for f in pick]
    base = {"model": det["name"], "url": det["url"], "license": det["license"], "author": det["author"],
            "folder": str(folder), "files": plan, "total_mb": round(total, 2)}
    if not confirm:
        return {"ok": False, "needs_confirmation": True, **base,
                "note": "Show the user the files and the license; download only after their OK (confirm=true)."}
    folder.mkdir(parents=True, exist_ok=True)
    done, blocked = [], False
    for f, pl in zip(pick, plan):
        dest = folder / _safe_name(Path(f["name"]).name)
        if pl["exists"]:
            done.append({"name": f["name"], "skipped": "already there (never overwritten)", "path": str(dest)})
            continue
        if blocked:  # one refusal counts for all files: no further requests
            done.append({"name": f["name"], "error": "not requested: Printables asks for a browser check"})
            continue
        q = ('mutation { getDownloadLink(id: "%s", printId: "%s", fileType: %s, source: model_detail) '
             '{ ok output { link } errors { messages } } }') % (int(f["id"]), int(det["id"]), f["type"])
        r = printables_query(q).get("getDownloadLink") or {}
        if not r.get("ok") and "turnstile" in str(r.get("errors")).lower():
            blocked = True
            done.append({"name": f["name"], "error": "Printables asks for a browser check (bot protection): no download link"})
            continue
        link = ((r.get("output") or {}).get("link")) or ""
        host = urllib.parse.urlparse(link).hostname or ""
        # Only Printables' own file host over https: a changed API must not send us elsewhere.
        if not r.get("ok") or not link.startswith(("https://", "http://127.0.0.1")) or host not in PRINTABLES_FILE_HOSTS:
            done.append({"name": f["name"], "error": f"no usable download link ({(r.get('errors') or [{}])[0] or host or 'empty'})"})
            continue
        tmp = dest.with_suffix(dest.suffix + ".part")
        req = urllib.request.Request(link, headers={"User-Agent": f"PrusaSlicer-Live-MCP/{VERSION}"})
        n = 0
        try:
            with urllib.request.urlopen(req, timeout=max(30, int(f["mb"] * 4))) as resp, open(tmp, "wb") as out:
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    n += len(chunk)
                    if n > PRINTABLES_MAX_MB * 1e6:
                        raise RuntimeError("download larger than the limit: stopped")
                    out.write(chunk)
        except Exception as e:
            tmp.unlink(missing_ok=True)  # no half file left behind
            done.append({"name": f["name"], "error": f"download failed: {e}"})
            continue
        os.replace(tmp, dest)
        done.append({"name": f["name"], "path": str(dest), "mb": round(n / 1e6, 2)})
    if blocked:
        return {"ok": False, "blocked": True, **base, "downloaded": done,
                "error": "Printables only gives out this download after a check in the browser",
                "note": f"Give the user the link: open {det['url']} in the browser and download the files there."}
    ok = all("error" not in d for d in done)
    return {"ok": ok, **base, "downloaded": done,
            "note": "Files are on disk; open them in PrusaSlicer yourself (Import STL / Open project)." if ok
            else "Not every file was downloaded, see 'error' per file."}


# =============================================================================================
# MCP server
# =============================================================================================
# build_server() registers every tool with FastMCP. The wrappers stay thin on purpose: they only
# convert arguments, take GUI_LOCK where the GUI is used, and call the functions above, so the same
# logic is reachable from cli() and from test_live.py. The DOCSTRING of each wrapper is what the
# MCP client (Claude) reads as the tool description: keep it precise about what is read only,
# what changes something and which confirmation a risky tool needs. Tools that return pictures
# (screenshot, camera, layer image) return [Image, json] instead of a dict and handle errors
# themselves. Printer tools go through _link(), which adds the PrusaLink configuration checks.
def build_server():
    """Create the FastMCP server with all tools. Each tool opens a fresh Slicer session,
    because window handles change between calls."""
    import functools
    import logging
    from mcp.server.fastmcp import FastMCP
    logging.getLogger("mcp").setLevel(logging.WARNING)  # keep stderr quiet (Claude app shows it)
    mcp = FastMCP("slicemate", log_level="WARNING")

    def graceful(fn):
        """Serialize GUI access and turn every failure into a clear result instead of a server error."""
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            """Hold the GUI lock for the whole call and convert exceptions into result dicts."""
            with GUI_LOCK:
                try:
                    return fn(*a, **kw)
                except NotRunning:
                    return dict(NOT_RUNNING)
                except KeyError as e:
                    return {"ok": False, "error": str(e).strip("\"'")}
                except (ValueError, RuntimeError, FileNotFoundError) as e:
                    return {"ok": False, "error": str(e)}
        return wrapper

    @mcp.tool()
    @graceful
    def prusaslicer_status() -> dict:
        """Is PrusaSlicer open? Project name, unsaved-changes flag, page shown, version check."""
        st = Slicer().status()
        st["prusaslicer_running"] = True
        st["data_folder"] = str(DATA_DIR)
        return st

    @mcp.tool()
    @graceful
    def prusaslicer_start(wait_s: int = 90) -> dict:
        """Start PrusaSlicer ONLY when the user's current task needs it (changing or reading
        settings, slicing, preview, objects) and it is not running. Never call it just to check
        status, and not for tasks that work without PrusaSlicer (printer status / control, camera,
        G-code risk report or metrics, snapshots list, manual lookups). If it already runs, only its
        status is returned. Otherwise it starts WITHOUT a project (the user opens the project) and
        waits until the window is ready (~10-30 s). Startup dialogs are reported, never answered.
        The new window may take the keyboard focus once."""
        return start_prusaslicer(max(15, min(wait_s, 300)))

    @mcp.tool()
    @graceful
    def list_pages(tab: str = "print") -> dict:
        """List the pages of a settings tab (print, filament, printer). Switches PrusaSlicer to that tab."""
        s = Slicer()
        s.switch_tab(tab)
        return {"tab": tab, "pages": [n for _, n in s.pages()]}

    @mcp.tool()
    @graceful
    def list_page_settings(tab: str | None = None, page: str | None = None) -> dict:
        """Read all settings (key, type, value, enabled) on the shown page, optionally switching tab/page first."""
        return Slicer().page_settings(tab, page)

    @mcp.tool()
    @graceful
    def get_setting(key: str, tab: str | None = None) -> dict:
        """Read one setting by its PrusaSlicer key (e.g. fill_density): value, page, enabled (greyed out?)."""
        return Slicer().get(key, tab)

    @mcp.tool()
    @graceful
    def set_setting(key: str, value: str, tab: str | None = None, dry_run: bool = False) -> dict:
        """Set one setting live in the open project, then read it back.
        value as shown in the GUI: '100%', '0.5', 'Gyroid', 'on'/'off'. dry_run=True only reports.
        Greyed-out and multi-line (G-code) fields are refused; a PrusaSlicer dialog stops everything."""
        return Slicer().set(key, value, tab, dry_run)

    @mcp.tool()
    @graceful
    def set_settings(settings: dict[str, str], tab: str | None = None, dry_run: bool = False,
                     ignore_warnings: bool = False) -> dict:
        """Set several settings live (key -> value), each verified by read-back.
        Written in dependency order (e.g. ironing before ironing_speed); the result shows the plan.
        Known PrusaSlicer warning dialogs (100% infill pattern, spiral vase, supports, firmware
        retraction) are checked FIRST: if one would appear, nothing is written and 'warnings'
        explains it; tell the user, then repeat with ignore_warnings=true only if they agree.
        dry_run=True returns plan + warnings without writing. Stops at the first error or dialog."""
        return Slicer().apply_batch(settings, tab, dry_run, ignore_warnings)

    @mcp.tool()
    @graceful
    def rebuild_index() -> dict:
        """Rebuild the settings index (where each setting lives: tab + page). Takes about 30 s and
        restores the user's view. Normally automatic (first use, PrusaSlicer update, misses)."""
        return Slicer().build_index()

    @mcp.tool()
    @graceful
    def where_is(key: str) -> dict:
        """Look up in the index on which tab/page a setting lives (no switching in PrusaSlicer)."""
        return Slicer(gui=False).where(key)

    @mcp.tool()
    @graceful
    def show_setting(key: str, tab: str | None = None, seconds: int = 5, switch_mode: bool = False) -> dict:
        """Learning mode: SHOW the user where a setting is. Use it for "where do I find ...?", "show me ...",
        "I can't find ...". Opens the tab and page in PrusaSlicer, scrolls to the setting and draws a red
        frame around it (label, field, unit) that blinks for 5 seconds (seconds = 3-60); returns path, value and description. Changes NOTHING:
        explain the setting in simple words and let the user change it (set_setting only if they ask).
        Unknown key: use search_settings first. A setting hidden by the Beginner / Normal mode is only
        reported; switch_mode=true (after the user's OK) switches the mode and leaves it switched."""
        return Slicer().show(key, tab, seconds, switch_mode)

    @mcp.tool()
    @graceful
    def explain_setting(key: str, include_current: bool = False) -> dict:
        """Reference for one setting (PrusaSlicer 2.9.8): label, description, unit, range, allowed values,
        built-in default, tab/page, enabled_when + controlled_by + affects (dependencies), warning dialogs,
        claude_note (practical guidance, not official). include_current=True also reads the live value
        and whether the field is enabled right now (needs PrusaSlicer open)."""
        k, e = manual_entry(key)
        if not e:
            return {"ok": False, "error": f"unknown setting '{key}'", "did_you_mean": suggest_keys(key)}
        out = {"key": k, **e}
        if include_current:
            try:
                g = Slicer().get(key)
                out["current"] = {"value": g["value"], "enabled": g["enabled"]}
            except NotRunning:
                out["current"] = dict(NOT_RUNNING)
            except Exception as ex:
                out["current"] = {"error": str(ex).strip("\"'")}
        return out

    @mcp.tool()
    @graceful
    def search_settings(query: str, limit: int = 10) -> dict:
        """Find settings by words (key, label, description, notes), e.g. 'seam', 'bridge fan', 'retraction'."""
        return {"query": query, "results": search_manual(query, limit)}

    @mcp.tool()
    @graceful
    def manual_rules() -> dict:
        """General rules and all warning dialogs PrusaSlicer 2.9.8 shows for invalid combinations."""
        m = manual()["meta"]
        return {"general": m["general"], "warnings": m["warnings"], "sources": m["sources"]}

    @mcp.tool()
    @graceful
    def list_menu() -> dict:
        """List PrusaSlicer's menu bar entries (path like 'View/Top', enabled, checked)."""
        items = Slicer(gui=False).menu_items()
        return {"items": items, "count": len(items)}

    @mcp.tool()
    @graceful
    def run_menu(path: str, confirm: bool = False) -> dict:
        """Run a menu command, e.g. 'View/Top', 'Window/Print Settings Tab', 'File/Export/Export G-code'.
        View/tab/info commands run directly. Anything that can change, save, load, send, close or
        start something returns needs_confirmation: ask the user first, then repeat with confirm=true."""
        return Slicer().run_menu(path, confirm)

    @mcp.tool()
    @graceful
    def list_presets(tab: str = "filament") -> dict:
        """List the presets offered in a tab's preset list (print, filament, printer). Read only."""
        return Slicer().list_presets(tab)

    @mcp.tool()
    @graceful
    def select_preset(tab: str, name: str, dry_run: bool = False) -> dict:
        """Select a preset (print, filament or printer) in the open project, then verify.
        Ambiguous names are refused with a candidate list. If PrusaSlicer asks about unsaved
        changes, the dialog is left for the user to answer."""
        return Slicer().select_preset(tab, name, dry_run)

    @mcp.tool()
    def gcode_layer_image(layer: int | None = None, z: float | None = None, file: str | None = None,
                          width: int = 1000, below: bool = True):
        """Picture of ONE layer of a G-code (newest export by default) drawn from the toolpaths, seen
        from above, coloured like PrusaSlicer's preview (outer wall orange, inner yellow, infill dark
        red, solid purple, top red, bridges blue, supports green), the layer below in grey. layer =
        1-based as in the slider, or z in mm; neither = middle layer. Plus extruded mm per feature. No GUI
        needed (works while PrusaSlicer is closed); pairs with gcode_risk_report findings (layer / z)."""
        from mcp.server.fastmcp import Image
        try:
            png, info = layer_image(file, layer, z, width, below)
            return [Image(data=png, format="png"), json.dumps(info)]
        except Exception as e:
            return json.dumps({"ok": False, "error": str(e)})

    @mcp.tool()
    def screenshot(view: str = "current", max_width: int = 1600):
        """Picture of PrusaSlicer, taken in the background (no focus change): view = '3d'
        (Plater 3D view), 'preview' (sliced layer preview, slices first if needed), 'window'
        (whole window) or 'current'. Use it to look at the model, supports or the preview."""
        # Not @graceful: this tool returns an image plus text, not a dict.
        from mcp.server.fastmcp import Image
        with GUI_LOCK:
            try:
                data, info = Slicer().screenshot(view, max(400, min(max_width, 2400)))
                return [Image(data=data, format="png"), json.dumps(info)]
            except NotRunning:
                return json.dumps(NOT_RUNNING)
            except Exception as e:
                return json.dumps({"ok": False, "error": str(e)})

    @mcp.tool()
    @graceful
    def compare_variants(variants: dict[str, dict[str, str]], baseline: bool = True,
                         power_w: float | None = None, price_kwh: float | None = None) -> dict:
        """Compare setting variants by slicing each: print time, filament (g, m), cost, and with
        power_w also energy and electricity cost (price_kwh default: PRICE_KWH in the script); deltas in %
        against the current settings (baseline). Example: {"3 walls": {"perimeters": "3"}, "5 walls":
        {"perimeters": "5"}}. All touched settings are restored afterwards. Takes about 10-30 s per variant."""
        # The user's tariff (PRICE_KWH) applies whenever a power is given and no price.
        price = price_kwh if price_kwh is not None else (PRICE_KWH if power_w else None)
        return Slicer().compare_variants(variants, baseline, power_w, price)

    @mcp.tool()
    @graceful
    def printer_status() -> dict:
        """Live status of the printer via PrusaLink on the local network (read only): state,
        nozzle / bed / chamber temperatures, Z, speed, fans, job progress, remaining time, file.
        Needs prusalink.json with the printer host, and the password in the Windows Credential
        Manager (cmdkey /generic:PrusaLink /user:maker /pass). Never ask the user for the password."""
        try:
            return link_status()
        except FileNotFoundError as e:
            return {"ok": False, "configured": False, "error": str(e)}
        except Exception as e:
            return {"ok": False, "error": f"PrusaLink not reachable: {e}"}

    # PrusaLink tools run without GUI_LOCK: they never touch PrusaSlicer, so a long printer_wait
    # does not block the GUI tools.
    def _link(fn, *a, **kw):
        """Run a PrusaLink function; map missing config, HTTP 409 (file busy) and other errors to clean results."""
        try:
            return fn(*a, **kw)
        except FileNotFoundError as e:
            return {"ok": False, "error": str(e)}
        except Exception as e:
            code = getattr(e, "code", None)
            if code == 409:
                return {"ok": False, "http_status": 409, "error": "PrusaLink: file is busy",
                        "note": "the printer is printing it, or shows its print preview on the display "
                                "(after an upload): leave the preview on the printer (Back), then try again"}
            return {"ok": False, "error": f"PrusaLink: {e}", **({"http_status": code} if code else {})}

    @mcp.tool()
    def printer_files(path: str = "", limit: int = 25, query: str | None = None) -> dict:
        """List files and folders on the printer's storage (USB) via PrusaLink, newest first;
        query filters by name. 'path' of an item = the printer's short name, used for start / delete.
        Read only."""
        return _link(link_files, path, limit, query)

    @mcp.tool()
    def printer_upload_status(name: str | None = None) -> dict:
        """State of printer uploads started by printer_upload (uploading / done / failed, duration,
        KB/s, HTTP status). Files over 1 MB upload in the background, so check here after an
        upload. Read only, no PrusaSlicer needed."""
        return upload_status(name)

    @mcp.tool()
    def printer_upload(file: str | None = None, start: bool = False, confirm: bool = False,
                       code: str | None = None, override_preflight: bool = False) -> dict:
        """Upload a G-code file to the printer via PrusaLink. file=None takes the newest
        .bgcode/.gcode from PrusaSlicer's last export folder. start=True prints it right away.
        Needs "printer_control": true in prusalink.json. Without confirm it only reports file, size,
        date and start flag, and a one-time code appears as a Windows notification on the user's PC
        (never in this result). Show the user the action; call again with confirm=true and
        code=<the code the user typed> ONLY after they gave it. Never guess a code. Files over
        1 MB upload in the background (PrusaLink manages ~30 KB/s): the call returns at once with
        uploading=true; follow it with printer_upload_status. With start=true the preflight checks
        run first (filament, nozzle, printer idle, risk report): a blocker stops the call before any
        code exists; override_preflight=true only after the user explicitly accepted the blockers."""
        return _link(link_upload, file, start, confirm, code, override_preflight=override_preflight)

    @mcp.tool()
    def printer_control(action: str, file: str | None = None, confirm: bool = False,
                        code: str | None = None) -> dict:
        """Printer job control via PrusaLink: start (file on the printer), pause, resume, stop
        (current job), delete (file on the printer). Needs "printer_control": true in prusalink.json.
        Without confirm nothing happens and a one-time code appears as a Windows notification on the
        user's PC (never in this result): show the user the action, then repeat with confirm=true and
        code=<the code the user typed>. Never guess a code. Stopping a print cannot be undone."""
        return _link(link_control, action, file, confirm, code)

    @mcp.tool()
    def printer_camera(max_width: int = 1280):
        """Picture from the printer camera (Prusa Buddy3D, RTSP) as PNG: one frame, taken in about
        2-4 s, also saved as screenshots/camera.png. Use it to look at the print bed, the first layer
        or a running print. Needs "camera_rtsp" in prusalink.json, ffmpeg installed, and the RTSP
        stream switched on in the Prusa App. Read only."""
        # No GUI_LOCK: the camera never touches PrusaSlicer. Not @graceful: returns image + text.
        from mcp.server.fastmcp import Image
        try:
            data, info = camera_snapshot(max(160, min(max_width, 1920)))
            return [Image(data=data, format="png"), json.dumps(info)]
        except FileNotFoundError as e:
            return json.dumps({"ok": False, "configured": False, "error": str(e)})
        except Exception as e:
            return json.dumps({"ok": False, "error": mask_url(str(e))})

    @mcp.tool(name="gcode_risk_report")
    def gcode_risk_report_tool(file: str | None = None, max_flow: float | None = None) -> dict:
        """Risk check of an exported ASCII G-code BEFORE printing (read only, no GUI): volumetric
        flow above the filament limit, feedrates / accelerations above the machine limits, warping
        (ASA / ABS / PC / PA with a large first layer and no brim), long unsupported bridge spans
        (free span over the layer below; internal bridges over infill are not rated), layers faster
        than the cooling time. Each finding has severity, layer, Z, line and evidence. file=None takes
        the newest export; max_flow (mm3/s) overrides the profile limit. Large files take a while
        (about 15 s per 100 MB)."""
        # No GUI_LOCK: only the file is read, so GUI tools are not blocked meanwhile.
        try:
            return gcode_risk_report(file or latest_gcode(), max_flow)
        except (FileNotFoundError, ValueError, OSError) as e:
            return {"ok": False, "error": str(e)}

    @mcp.tool(name="gcode_toolpath_metrics")
    def gcode_toolpath_metrics_tool(file: str | None = None) -> dict:
        """Where the print time and material go, from an exported ASCII G-code (read only, no GUI):
        per feature (perimeters, infill, bridges, support, travel, retracts, start / end G-code) the
        path length, nominal time and share, filament (m, mm3, g) and move count, plus totals next to
        PrusaSlicer's own time / weight estimate. file=None takes the newest export."""
        try:
            return gcode_toolpath_metrics(file or latest_gcode())
        except (FileNotFoundError, ValueError, OSError) as e:
            return {"ok": False, "error": str(e)}

    @mcp.tool(name="gcode_postprocess")
    @graceful
    def gcode_postprocess_tool(actions: list[dict], file: str | None = None, output: str | None = None) -> dict:
        """Insert a pause (M601), filament change (M600) or temperature change into an exported
        ASCII G-code file, before a given layer ("layer": n) or above a height ("z": mm, the part is
        complete up to that height, e.g. a magnet pocket). Writes <name>_pp.gcode next to it; the
        original is never changed. file=None takes the newest export. Uses the printer profile's
        pause / color change G-code when PrusaSlicer is open. .bgcode files are explained, not edited.
        Example actions: [{"type": "pause", "z": 8.0, "message": "Insert magnets"}]"""
        src = file or str(latest_gcode())
        pause = color = None
        try:
            s = Slicer()
            pause = s.get("pause_print_gcode", "printer")["value"].strip() or None
            color = s.get("color_change_gcode", "printer")["value"].strip() or None
        except Exception:
            pass  # PrusaSlicer closed or field hidden: Prusa defaults M601 / M600
        return gcode_postprocess(src, actions, output, pause, color)

    @mcp.tool()
    def printer_wait(until: str = "change", timeout_s: int = 600, interval_s: int = 15) -> dict:
        """Watch the printer via PrusaLink: returns when its state changes (until='change') or the
        job ends (until='finished': FINISHED, STOPPED, ERROR, ATTENTION), or after timeout_s
        (max 1800). Reports the states seen, progress and the final status. Read only."""
        return _link(link_wait, until, max(30, min(timeout_s, 1800)), max(5, interval_s))

    @mcp.tool()
    @graceful
    def project_backup(save_first: bool = False, confirm: bool = False, note: str = "") -> dict:
        """Backup before larger changes: copies the saved .3mf to backups/<name>_<time>.3mf and saves
        a settings snapshot (also holds unsaved values). save_first=True saves the project first,
        which overwrites the .3mf and needs confirm=true (ask the user)."""
        return Slicer().project_backup(save_first, confirm, note)

    @mcp.tool()
    @graceful
    def backup_list() -> dict:
        """List project backups (backups/*.3mf), newest first."""
        return {"backups": Slicer.backup_list(),
                "note": "open a backup in PrusaSlicer via File > Open Project (not done automatically)"}

    @mcp.tool()
    @graceful
    def self_check(write_test: bool = False) -> dict:
        """Check all GUI assumptions of the MCP (version, index, tabs, page trees, tooltips, preset
        fields, checkbox / choice detection, menu, mode, OCR, slice button, dialogs). Use after a
        PrusaSlicer update. Read only unless write_test=true (fill_angle changed and restored)."""
        return Slicer().self_check(write_test)

    @mcp.tool()
    @graceful
    def print_feedback_save(rating: int, notes: str = "", adhesion: int | None = None, strength: int | None = None,
                            surface: int | None = None, issues: list[str] | None = None,
                            recipe: str | None = None) -> dict:
        """Record the result of a print (ratings 1-5: overall, adhesion, strength, surface; issues like
        'stringing', 'warping'; notes) together with the open project's presets and key settings.
        Basis for later recommendations; see print_feedback_list."""
        return Slicer().feedback_save(rating, notes, adhesion, strength, surface, issues, recipe)

    @mcp.tool()
    @graceful
    def print_feedback_list(query: str | None = None, limit: int = 20) -> dict:
        """Saved print results, newest first; query filters by any text (material, project, issue)."""
        return {"feedback": Slicer.feedback_list(query, limit)}

    @mcp.tool(name="print_feedback_insights")
    @graceful
    def print_feedback_insights_tool(filament: str | None = None, printer: str | None = None) -> dict:
        """What the user's own saved print results (print_feedback_save) show for a filament preset
        (text in its name; default all) and optionally a printer preset: number of prints, mean rating,
        the weakest of adhesion / strength / surface, issues seen more than once, setting values whose
        prints were rated clearly better or worse, the trend and a warning when the newest prints went
        wrong. Read only, no AI, no GUI; with few prints it is a hint, not proof: say so."""
        return feedback_insights(filament, printer)

    @mcp.tool(name="slice_file")
    @graceful
    def slice_file_tool(model: str, config: str | None = None, overrides: dict[str, str] | None = None,
                        copies: int = 1, scale: str | None = None, rotate_z: float | None = None,
                        wait_s: int = 100) -> dict:
        """Slice a model file (.stl / .3mf / .obj / .step) WITHOUT the GUI, with PrusaSlicer's own CLI
        in an isolated data folder (the running PrusaSlicer and the open project are not touched).
        config = an export .gcode, a .3mf, an .ini or a profiles/ name (default: the model's own
        config if .3mf, else the newest export); overrides in GUI notation ({"fill_density": "20%"});
        copies (arranged by PrusaSlicer), scale ('120%' or factor), rotate_z (degrees). Post-process
        scripts never run; output is ASCII G-code in slices/. Longer than wait_s: slice_file_status.
        The G-code is verified: 'verified' lists every requested value found or missing; ok is false
        when one is missing or different (do not print it then)."""
        return slice_file(model, config, overrides, copies, scale, rotate_z, None, min(int(wait_s), 120))

    @mcp.tool(name="gcode_verify")
    @graceful
    def gcode_verify_tool(expected: dict[str, str], file: str | None = None) -> dict:
        """Does a G-code (newest export by default) really contain these settings? expected in GUI
        notation as for set_settings ({"fill_density": "20%", "seam_position": "Rear"}), compared with
        the file's config block: matched, mismatches (expected / actual), missing, skipped (not
        convertible). Read only; use it after an export from the GUI or before printing."""
        return gcode_verify(file, expected)

    @mcp.tool(name="print_preflight")
    @graceful
    def print_preflight_tool(file: str | None = None) -> dict:
        """Checks before printing a file (read only, nothing is sent to print): printer idle, filament
        set on the printer = the file's filament type, printer nozzle = the file's nozzle, risk report
        of exactly this file version without high findings (run now if missing). printer_upload with
        start=true runs the same checks and stops on a blocker. file=None takes the newest export."""
        return preflight(file)

    @mcp.tool(name="printables_search")
    @graceful
    def printables_search_tool(query: str, limit: int = 10, ordering: str = "best_match", free_only: bool = False,
                               include_nsfw: bool = False) -> dict:
        """Search 3D models on Printables.com (unofficial web API, read only): name, link, author,
        likes, downloads, makes, rating, license, category, tags, image, paid / club flags.
        ordering = best_match / popular / rating / latest / makes_count; free_only drops Store and
        Club models; NSFW models are hidden unless include_nsfw."""
        return printables_search(query, limit, ordering, free_only, include_nsfw)

    @mcp.tool(name="printables_model")
    @graceful
    def printables_model_tool(model: str) -> dict:
        """Details of one Printables model (id or link, read only): summary, description text, files
        with size (STL / G-code / SLA / other), print data (time, pieces, weight, nozzles, layer
        heights, materials, printer), license, tags, images."""
        return printables_model(model)

    @mcp.tool(name="printables_download")
    @graceful
    def printables_download_tool(model: str, files: list[str] | None = None, confirm: bool = False) -> dict:
        """Download files of a FREE Printables model (default: all STL files; files = names or ids)
        into downloads/printables/<id>-<name>/. Without confirm only the plan (files, sizes, license):
        show it and download only after the user's OK with confirm=true. Never overwrites; 500 MB limit.
        blocked=true means Printables wants a browser check: give the user the model link, do not retry."""
        return printables_download(model, files, confirm)

    @mcp.tool(name="plate_build")
    @graceful
    def plate_build_tool(models: list, config: str | None = None, overrides: dict[str, str] | None = None,
                         spacing: float = 6.0, name: str | None = None, export: str = "3mf", wait_s: int = 100) -> dict:
        """Put several models and copies on one bed WITHOUT the GUI: models = ["a.stl", {"file":
        "b.stl", "copies": 3}] (.stl / .3mf), arranged by the MCP (rows, spacing mm, centred, checked
        against the bed size of the config) and written as a project slices/<name>.3mf with the
        complete config (config / overrides as in slice_file). export='gcode' also slices it headless
        (positions kept). The user opens the .3mf in PrusaSlicer; the MCP never opens it."""
        return plate_build(models, config, overrides, spacing, name, export, min(int(wait_s), 120))

    @mcp.tool(name="plate_fill")
    @graceful
    def plate_fill_tool(model: str, config: str | None = None, overrides: dict[str, str] | None = None,
                        spacing: float = 6.0, max_copies: int | None = None, slice: bool = True, wait_s: int = 40) -> dict:
        """How many copies of one model (.stl / .3mf) fit on the bed, and the print time and filament
        per part on a full plate against a single print (headless, PrusaSlicer's CLI; nothing is opened
        or printed). The count uses the MCP's row packing without turning the part, with room for brim
        and skirt. slice=false gives the count only. A slice that is still running after wait_s comes
        back as 'reason' with its job: read it with slice_file_status and work out time / copies.
        The full plate is kept as a project .3mf (plate_file) the user can open. Settings: config, else
        the presets selected in PrusaSlicer (result 'config'). With sequential printing on it only counts
        (with the head clearance) and does not slice: pass that warning on."""
        return plate_fill(model, config, overrides, spacing, max_copies, slice, min(int(wait_s), 50))

    @mcp.tool()
    @graceful
    def slice_file_status(job: str | None = None) -> dict:
        """State of slice_file jobs (running / done / failed, output, estimates); read only."""
        return slice_status(job)

    @mcp.tool(name="filament_search")
    @graceful
    def filament_search_tool(query: str | None = None, material: str | None = None, vendor: str | None = None,
                             variant: str | None = None, limit: int = 20) -> dict:
        """Filament database from PrusaSlicer's own profiles (vendor bundles + the user's filament
        presets, read only, no GUI): temperatures (nozzle, bed, first layer, chamber), max volumetric
        speed, density, cost per kg, spool weight. query = words in name / vendor / type; material =
        PLA, PETG, ASA ...; vendor; variant = printer part after '@' (e.g. 'COREONE HF0.4' for the
        CORE One HF 0.4 nozzle). Without variant, variants are grouped under their base name."""
        return filament_search(query, material, vendor, variant, limit)

    @mcp.tool(name="profile_recommend")
    @graceful
    def profile_recommend_tool(purpose: str, material: str | None = None, variant: str | None = None,
                               read_live: bool = True, level: str | None = None, load: str | None = None) -> dict:
        """Recommendation by purpose (strong, outdoor, flexible, visual, draft, vase, speed; free text
        is matched): material with the reason and your installed filament presets of that type, the
        print preset of the right family for your printer variant (from PrusaSlicer.ini, e.g.
        'COREONE HF0.4'), key settings with a reason each and, with read_live, which already fit in
        the open project (read only, view restored, never starts PrusaSlicer). Proposal only: show it,
        then after the user's OK select_preset + set_settings(proposed_batch), dry_run first.
        For 'strong' ask how the part is loaded: level = light / firm / heavy and load = any / press /
        bend / pull / twist / impact (free text is matched) adapt walls, faces, infill and add advice on
        the orientation; for one object of several use object_setting_set with these values."""
        return profile_recommend(purpose, material, variant, read_live, level, load)

    @mcp.tool(name="inspect_print_file")
    @graceful
    def inspect_print_file_tool(file: str | None = None) -> dict:
        """What is in a print file before it goes to the printer (read only, no GUI): for an ASCII
        .gcode the PrusaSlicer version and export time, printer / print / filament presets, key
        settings (layer height, walls, infill, supports, brim, temperatures), PrusaSlicer's estimates
        (time normal / silent, filament m / g, cost), object names, thumbnails and whether the risk
        report ran on this exact file version; for a .3mf the saved presets, key settings and objects.
        file=None takes the newest export."""
        return inspect_print_file(file)

    @mcp.tool(name="ini_profile")
    @graceful
    def ini_profile_tool(name: str, base: str | None = None, overrides: dict[str, str] | None = None,
                         snapshot: str | None = None, validate: bool = True) -> dict:
        """Write a complete PrusaSlicer config file profiles/<name>.ini (not a preset, nothing is
        loaded): base = an exported .gcode, a saved .3mf or an .ini (None = newest export; 'project'
        = the saved .3mf of the open project), then a snapshot's values and overrides on top, written
        as in the GUI ({"fill_density": "20%", "ironing": "on", "seam_position": "Rear"}). Text fields
        are not converted (reported as skipped). validate=True: PrusaSlicer's CLI reads the file back
        headless (temporary data folder). The user loads it: File > Import > Import Config."""
        if base == "project":
            base = Slicer(gui=False).project_path()
            if not base:
                return {"ok": False, "error": "the open project was never saved: save it, or give an export as base"}
        return ini_profile(name, base, overrides, snapshot, validate)

    @mcp.tool()
    @graceful
    def ini_profile_list() -> dict:
        """Generated .ini files in profiles/ (newest first), read only."""
        return {"profiles": profile_list(), "folder": str(PROFILE_DIR)}

    @mcp.tool(name="diagnose_print")
    @graceful
    def diagnose_print_tool(defect: str | None = None, read_live: bool = True) -> dict:
        """Diagnose a print defect (stringing, warping, poor_adhesion, under_extrusion, over_extrusion,
        elephant_foot, sagging_bridges, curling_overhangs, zits_blobs, top_surface_gaps, ringing,
        weak_layers, layer_shift, bulging_corners, wrong_dimensions; free text and aliases work). Use it whenever the
        user has a problem with a print ("I have hairs", "it does not fit"). Likely causes in order, the settings
        involved with page, current value and a proposed value, manual checks, and a proposed_batch
        for set_settings; tests = calibration prints that find the right value (offer the first one before
        guessing). Read only: nothing is changed; apply only after the user's OK.
        defect=None uses the issues of the newest print_feedback entry. read_live=False skips
        reading the open project. Never starts PrusaSlicer."""
        return diagnose_print(defect, read_live)

    @mcp.tool()
    @graceful
    def object_overrides(object_index: int | None = None) -> dict:
        """Per-object setting overrides as PrusaSlicer shows them NOW (includes unsaved changes):
        object list rows with level and kind, and per object the settings groups with their values.
        Only changes the selection in the object list."""
        return Slicer().object_overrides_live(object_index)

    @mcp.tool()
    @graceful
    def object_setting_set(object_index: int, key: str, value: str, dry_run: bool = False) -> dict:
        """Change an EXISTING per-object override live (object_index 0-based as in object_overrides),
        verified by read-back. A NEW override: project_edit(object_settings=...) in a project copy, or live
        by the user in PrusaSlicer (right-click > Add settings)."""
        return Slicer().object_setting_set(object_index, key, value, dry_run)

    @mcp.tool()
    @graceful
    def object_setting_remove(object_index: int, key: str, confirm: bool = False) -> dict:
        """Remove a per-object override so the object uses the global value again. Needs confirm=true
        (ask the user first); undo with Ctrl+Z in PrusaSlicer."""
        return Slicer().object_setting_remove(object_index, key, confirm)

    @mcp.tool()
    @graceful
    def object_settings(file: str | None = None) -> dict:
        """Per-object / per-part / per-layer-range setting overrides of the open project (its saved
        .3mf) or of a given .3mf file, each with the global value and label. Read only. New
        overrides are added in PrusaSlicer itself (right-click object > Add settings)."""
        if file:
            return object_settings_3mf(file)
        s = Slicer(gui=False)
        p = s.project_path()
        if p is None:
            return {"ok": False, "error": "project file not found: save the project first"}
        r = object_settings_3mf(p)
        if s.status()["modified"]:
            r["note"] = "project has unsaved changes: shown is the last SAVED state"
        return r

    @mcp.tool()
    @graceful
    def mesh_analysis() -> dict:
        """Analyse the models of the open project (from its saved .3mf, read only): size, volume,
        surface, bed contact area, overhang area and share (vs. the support threshold), estimated
        support volume, center-of-mass height and stability, open / non-manifold edges, hints."""
        return Slicer(gui=False).mesh_analysis()

    @mcp.tool(name="print_cost")
    @graceful
    def print_cost_tool(file: str | None = None, power_w: float | None = None, price_kwh: float | None = None) -> dict:
        """Cost of one print from a G-code (newest export by default), read only: filament (grams x the
        profile's cost per kg) + electricity (average power x estimated print time x price per kWh).
        price_kwh defaults to PRICE_KWH in the script (0.339 = 33.9 ct incl. VAT, user setting);
        power_w defaults to Prusa's CORE One figures (PLA 90 W, ABS / ASA 110 W, others 100 W estimate)."""
        return print_cost(file, power_w, price_kwh)

    @mcp.tool(name="layer_ranges_project")
    @graceful
    def layer_ranges_project_tool(ranges: list[dict] | None = None, layer_heights: list[list[float]] | None = None,
                                  object_index: int = 0, source: str | None = None, name: str | None = None,
                                  slice: bool = False) -> dict:
        """Height ranges and / or a variable layer height profile for one object, written into a NEW
        COPY of the project .3mf (default: the open project's saved file) in slices/; the open project is
        never changed or opened (the GUI way needs clicks). ranges = [{"min_z": 0, "max_z": 2, "settings":
        {"layer_height": "0.1", "fill_density": "40%"}}] (layers, infill, ironing, fuzzy skin, extrusion
        width settings); layer_heights = [[z, h], ...] (at least 3 points). object_index as in
        plater_objects. slice=true slices the copy headless and checks the layer heights per range.
        The user opens the copy himself."""
        return layer_ranges_project(ranges, layer_heights, object_index, source, name, slice)

    @mcp.tool(name="project_edit")
    @graceful
    def project_edit_tool(paint: list[dict] | None = None, settings: dict[str, str] | None = None,
                          object_settings: dict[str, str | None] | None = None, object_index: int = 0,
                          source: str | None = None, name: str | None = None, resolution: float = 0.5,
                          slice: bool = False) -> dict:
        """Paint supports / seam / fuzzy skin, change project settings and ADD per-object settings, all
        written into a NEW COPY of the project .3mf (default: the open project's SAVED file) in slices/;
        the open project is never changed or opened, the user opens the copy himself.
        paint = [{"kind": "supports" | "seam" | "fuzzy_skin", "mode": "enforce" (default) | "block" |
        "clear" (fuzzy_skin: "on" | "clear"), "region": {...}}]. Region conditions are combined (AND):
        "x" / "y" / "z": [from, to] in mm on the plate, "facing": front | back | left | right | up | down
        or [x, y, z] with "angle" (max deviation, default 30), "overhang": threshold in degrees (downward
        faces, not on the bed), "all": true. Example seam at the back: {"kind": "seam", "region":
        {"facing": "back", "x": [118, 122]}}. resolution = finest paint triangle in mm.
        settings = project-wide, object_settings = only object object_index (as in plater_objects; null
        removes one), GUI values. slice=true slices the copy headless and verifies the settings.
        Check the paint with model_image(file=...) before telling the user to open it."""
        return project_edit(paint, settings, object_settings, object_index, source, name, resolution, slice)

    @mcp.tool(name="model_image")
    def model_image_tool(file: str | None = None, view: str = "iso", object_index: int | None = None,
                         width: int = 800, paint: bool = True):
        """Picture of a model without the GUI (.stl / project .3mf, default the open project's SAVED
        .3mf): view = iso | iso_back | front | back | left | right | top | bottom, one object or all.
        Painted areas in colour: supports enforced blue / blocked red, seam enforced green / blocked
        orange, fuzzy skin purple. Use it to check a project_edit copy. Read only, works while
        PrusaSlicer is closed; for the live 3D view use screenshot."""
        from mcp.server.fastmcp import Image
        try:
            png, info = model_image(file, view, object_index, width, paint)
            return [Image(data=png, format="png"), json.dumps(info)]
        except Exception as e:
            return json.dumps({"ok": False, "error": str(e)})

    @mcp.tool(name="model_cut")
    @graceful
    def model_cut_tool(file: str | None = None, axis: str = "z", positions: list[float] | None = None,
                       parts: int | None = None, object_index: int = 0, pins: int = 0, pin_diameter: float = 3.0,
                       pin_depth: float = 5.0, plate: bool = False, config: str | None = None) -> dict:
        """Cut a model into pieces (e.g. too big for the bed) with planes across axis x / y / z. Give
        positions = mm from the object's lower side on that axis, or parts = number of equal pieces.
        pins = matching holes per cut for gluing (placed where enough solid material is; a pin.stl to
        print is written too; pin_depth = depth into each part). file = .stl / .3mf (object_index), default
        the open project's SAVED file. Writes new STL files to models/<name>_cut_<time>/ only after a
        self-check (parts closed, volumes add up); plate=true also packs them into a project .3mf with
        the newest export's settings (or config). Parts keep their orientation. The original stays as it is."""
        return model_cut(file, axis, positions, parts, object_index, pins, pin_diameter, pin_depth, plate, config)

    @mcp.tool(name="model_split")
    @graceful
    def model_split_tool(file: str | None = None, object_index: int = 0, plate: bool = False,
                         config: str | None = None) -> dict:
        """Split a model into its unconnected bodies (biggest first), one new STL each in
        models/<name>_split_<time>/; plate=true also packs them into a project .3mf. file = .stl / .3mf,
        default the open project's SAVED file. To divide ONE connected body use model_cut."""
        return model_split(file, object_index, plate, config)

    @mcp.tool(name="spool_save")
    @graceful
    def spool_save_tool(name: str | None = None, spool: str | None = None, profile: str | None = None,
                        material: str | None = None, color: str | None = None, full_g: float | None = None,
                        remaining_g: float | None = None, gross_g: float | None = None,
                        empty_spool_g: float | None = None, price: float | None = None, loaded: bool | None = None,
                        location: str | None = None, notes: str | None = None, archived: bool | None = None) -> dict:
        """Add a filament spool (name; 1000 g full unless full_g is given) or change one (spool = id or
        name). profile = PrusaSlicer filament preset: fills material and empty spool weight. Remaining
        weight: remaining_g (filament only) or gross_g (spool on the scale, empty spool is subtracted).
        loaded=true marks the spool in the printer (only one). archived=true hides an empty one. price =
        paid price incl. VAT. Use only values the user gave; never guess a weight."""
        return spool_save(name, spool, profile, material, color, full_g, remaining_g, gross_g, empty_spool_g, price,
                          loaded, location, notes, archived)

    @mcp.tool(name="spool_list")
    @graceful
    def spool_list_tool(query: str | None = None, include_archived: bool = False) -> dict:
        """Tracked filament spools with remaining grams, the loaded one first; query filters by words. Read only."""
        return spool_list(query, include_archived)

    @mcp.tool(name="spool_check")
    @graceful
    def spool_check_tool(file: str | None = None, spool: str | None = None, prints: int = 1,
                         grams: float | None = None) -> dict:
        """Is the filament enough? Compares prints x the G-code's weight (newest export by default, or
        grams) with a spool (default: the loaded one) incl. a reserve; also how many prints are possible.
        Read only. print_preflight does this for the loaded spool automatically (warning only)."""
        return spool_check(file, spool, prints, grams)

    @mcp.tool(name="spool_use")
    @graceful
    def spool_use_tool(spool: str | None = None, file: str | None = None, grams: float | None = None, prints: int = 1,
                       note: str | None = None, dry_run: bool = False) -> dict:
        """Deduct FINISHED prints from a spool (default: loaded spool, newest export; or grams). Call it
        only when the user says the print is done or asks to book it, never automatically. For an aborted
        print ask for the weight or let the user weigh the spool (spool_save gross_g). The answer says
        when the same file was booked before."""
        return spool_use(spool, file, grams, prints, note, dry_run)

    @mcp.tool(name="filament_preset_create")
    @graceful
    def filament_preset_create_tool(name: str, base: str, changes: dict[str, str] | None = None, notes: str | None = None,
                                    confirm: bool = False) -> dict:
        """Create a NEW filament preset in PrusaSlicer: complete copy of base (user or system preset, exact
        name, see filament_search) with changes in GUI notation, e.g. {"temperature": "225",
        "filament_max_volumetric_speed": "20"}, and optional notes. Without confirm only the plan is
        returned: show it and ask; confirm=true after the user's OK. Checked by PrusaSlicer's CLI first,
        never overwrites or changes an existing preset. PrusaSlicer shows it after its next start."""
        return filament_preset_create(name, base, changes, notes, confirm)

    @mcp.tool(name="project_open")
    @graceful
    def project_open_tool(file: str, confirm: bool = False) -> dict:
        """Open a project copy written by SliceMate (project_edit, layer_ranges_project, plate_build,
        model_cut plate, backups) in a NEW PrusaSlicer window; the open project stays untouched, saved or
        not. Without confirm only the plan: ask the user, then confirm=true. PrusaSlicer asks how to load
        the file: the user chooses 'Open as project' (never answered here). Afterwards the tools work with
        the new window; prusaslicer_window switches back."""
        return project_open(file, confirm)

    @mcp.tool(name="prusaslicer_window")
    @graceful
    def prusaslicer_window_tool(project: str | None = None, pid: int | None = None) -> dict:
        """List the open PrusaSlicer windows, or choose the one all tools work with (words of its title,
        or pid). Only needed when several are open; prusaslicer_status then lists other_windows."""
        return select_window(project, pid)

    @mcp.tool(name="calibration_build")
    @graceful
    def calibration_build_tool(kind: str, start: float | None = None, end: float | None = None, step: float | None = None,
                               temperature: float | None = None, config: str | None = None, step_height: float | None = None,
                               speeds: list[float] | None = None, flows: list[float] | None = None) -> dict:
        """Ready-to-print calibration G-code for the user's filament and nozzle (settings from the newest
        export, or config). kind = max_flow (tower, flow rises per step; default 15-35 mm3/s in 2.5 steps;
        temperature = nozzle temperature for the test), temperature (tower with bridge, overhang and gap;
        default +15 to -20 deg C around the preset in 5s), pressure_lines (numbered lines on the bed, slow - fast -
        slow, one M572 value each, default range by nozzle: 0-0.06 for 0.4 mm, 0-0.039 for 0.6 mm; the recommended pressure
        advance test), pressure_advance (the same values as a tower with sharp corners), flow_tiles (numbered solid tiles
        with -6 to +6 % filament, for the extrusion multiplier; no scale needed; the quick test), flow_blocks (the precise test for the same
        value: 5 mm thick solid blocks with notches, each on its own raft so the first layer has no influence, printed one after another
        with the head clearance of the print settings between them; always with the filament preset's own settings and the user's own
        speeds (no value of a running calibration, no temperature argument; the finished file is compared with the preset); the row is built around a
        multiplier of 1.0, NOT around the current value: default 0.90 to 1.10 in 5 % steps, as many blocks as fit safely, and the last
        block always has the value of the filament preset; start / end / step = deviation from 1.0 in %; about 1 hour with heating and 30 g for six;
        step_height = thickness 4-10 mm),
        retraction (two posts with a gap, 7 sections, retraction
        rises in 0.2 mm steps from just below the current value; against hairs), shrinkage (L-shaped part to measure with a caliper in X, Y, Z;
        end = arm length, default 140 mm for a 150 mm caliper; start = tall post, default 120 mm = about 2 h, 0 = X and Y only, about 45 min)
        first_layer (one-layer tiles with -10 to +10 % filament in 5 % steps: is the first layer pressed on right? The nozzle height is
        never changed by the test) or ironing (tiles, speeds x flows in %, max. 9).
        Refused when the config's nozzle differs from the printer's. The steps are measured in the finished
        file. Nothing is printed or sent. Tell the user which config / filament it is based on. Tell the user how to read
        the print ('read'), then use calibration_read."""
        return calibration_build(kind, start, end, step, temperature, config, step_height, speeds, flows)

    @mcp.tool(name="calibration_read")
    @graceful
    def calibration_read_tool(file: str | None = None, z: float | None = None, tile: int | None = None,
                              values: list[float] | None = None) -> dict:
        """Turn a printed calibration test (default: the newest) into settings. max_flow: z = height in mm
        where the wall starts to look bad (omit if all is good) -> recommended limit with safety margin.
        temperature: z = height of the best step. pressure_lines: tile = number printed next to the most even line; pressure_advance: z = height with the
        sharpest corners; flow_tiles / flow_blocks: tile = best tile or block -> extrusion multiplier (flow_blocks: fine_test = the finer row around it, optional); first_layer: tile = best tile -> nothing to change, or a Z offset for the printer settings. Pressure advance gives an M572 value (belongs into the filament's start G-code) and a finer next_test. ironing: tile = best tile (number of notches).
        retraction: tile = LOWEST section without hairs, counted from the bottom, 0 = all sections alike. shrinkage: values = the caliper
        readings in mm in the order of 'read' (6 or 9; without the tall post 4 or 6) -> shrinkage with range and what to enter. Use only
        what the user saw. Apply with set_settings or keep it with filament_preset_create (after OK)."""
        return calibration_read(file, z, tile, values)

    @mcp.tool(name="calibration_cycle")
    @graceful
    def calibration_cycle_tool(action: str = "status", level: str | None = None, config: str | None = None, filament: str | None = None,
                               test: str | None = None, start: float | None = None, end: float | None = None,
                               step: float | None = None, like: str | None = None) -> dict:
        """Guided filament calibration, test after test, each one printed with the results so far; one session per
        filament and nozzle, can be continued days later. action: status (where are we, what is next), start (new
        or continue; settings from the presets selected in PrusaSlicer or config; filament = a preset made with calibration_preset:
        then every test is sliced with the selected printer and print preset and this filament preset as it is saved, see
        preset_first in the answer; level = quick: temperature + pressure advance,
        standard: + max flow + flow, thorough: + finer pressure advance and flow + ironing, complete: + retraction and shrinkage; or one
        single test by its name: temperature, max_flow, pressure_advance, flow, ironing, retraction, shrinkage, first_layer; complete also ends with
        first_layer). Same filament in another colour: start with like = filament of the finished calibration (same nozzle): its results are taken
        over and only temperature and flow are tested again (level recheck); a different temperature makes the taken-over pressure advance and
        max flow outdated. build (next test, or test = its name
        to repeat one; start / end / step change its range), skip (leave a test out), restart (from the beginning,
        only when the user wants it). Before start ask which level (not if the user named one test), and tell the user which filament and nozzle it
        is based on; preset_differs = say so before printing. Building prints nothing. Printing is separate: print_preflight and printer_upload, each print
        only after the user's OK. Then explain in simple words how to read the print ('read')."""
        return calibration_cycle(action, level, config, filament, test, start, end, step, like=like)

    @mcp.tool(name="calibration_result")
    @graceful
    def calibration_result_tool(z: float | None = None, tile: int | None = None, test: str | None = None,
                                filament: str | None = None, values: list[float] | None = None, file: str | None = None) -> dict:
        """Enter what the user saw on the printed test of the calibration session (default: the test that is
        waiting). temperature: z = height in mm of the best step. pressure_advance: tile = number printed next to the
        most even line (z = height only for a tower). max_flow: z = height where the
        wall starts to look bad (omit only if the user says all is good). flow, ironing, first_layer: tile = best tile (notches).
        retraction: tile = lowest section without hairs (0 = all alike). shrinkage: values = caliper readings in the order of 'read'. Only the
        user's own observation, never a guess. stored=false: the best value was at the end of the range, build the
        test again. outdated = results that no longer fit and need a new test. session.next = what comes next.
        file = only for a test that was built with calibration_build outside the session and printed (error
        'no test built' with test_files): its path; it must be for the same filament and nozzle.
        preset_update (calibration of a preset made by calibration_preset): the result was written into that filament
        preset as its next version, tell the user the version; ok=false with close_prusaslicer: the result is kept, ask
        the user to save the project and close PrusaSlicer, the preset gets it before the next test."""
        return calibration_result(z, tile, test, filament, values, file)

    @mcp.tool(name="calibration_preset")
    @graceful
    def calibration_preset_tool(name: str, base: str, data: dict | None = None, vendor: str | None = None, colour: str | None = None,
                                source: str | None = None, confirm: bool = False) -> dict:
        """First step for a NEW filament: creates its own filament preset as a complete copy of base (a generic or
        similar filament of the SAME type for this printer and nozzle, exact name, see filament_search) with the
        values of the maker's data sheet = version 0.1.0; without data version 0.0.1 (blank copy). The calibration
        then works on this preset. name = e.g. 'Maker Type Colour @printer nozzle'. data = only what the data
        sheet or the user really says, never a guess: nozzle_min / nozzle_max and bed_min / bed_max (deg C; the
        base's value stays when it lies inside the range, else the nearest limit is set; the first layer keeps its
        distance; one value: nozzle / bed),
        density (g/cm3), diameter (mm), cost_per_kg, spool_weight (g), max_flow (mm3/s), chamber (deg C), drying
        (text, for the notes), type (compared with the base, warning if different), settings = {filament
        setting: GUI value} for anything else. vendor = maker; colour = '#RRGGBB' (preview colour) or a name (notes
        only); source = name or address of the data sheet. Without confirm only the plan: show the values and the
        version line, ask, then confirm=true. Checked by PrusaSlicer's CLI, never overwrites or changes a preset;
        the version and what was given stand in the preset's notes. PrusaSlicer shows it after its next start.
        Then calibration_cycle(action='start', filament=name): every result is written into this preset (0.1.1,
        0.1.2 ...) and calibration_finish makes it 1.0.0. PrusaSlicer should stay closed during the calibration:
        it reads presets only at its start."""
        return calibration_preset(name, base, data, vendor, colour, source, confirm)

    @mcp.tool(name="calibration_finish")
    @graceful
    def calibration_finish_tool(name: str | None = None, base: str | None = None, confirm: bool = False,
                                filament: str | None = None, spool: str | None = None) -> dict:
        """End of the calibration: results before / after and a NEW filament preset (copy of the filament's preset or
        base) with them. Without confirm only the plan: show the table, the name and any warning, ask, then
        confirm=true. Pressure advance is added as one line at the end of the filament's start G-code and only
        works for the calibrated nozzle. Before writing, a control block is sliced and checked for the values; its
        G-code (control_print) can be printed as a last test. No existing preset is changed. spool = tracked spool
        (id / name) that gets the preset. PrusaSlicer shows the preset after its next start.
        Calibration of a preset made by calibration_preset: no new preset; every step must be done or left out, then
        with confirm=true the control print is checked and that preset itself becomes version 1.0.0 (name / base are
        not used); a later change gives 1.0.1 and the next finish 1.1.0."""
        return calibration_finish(name, base, confirm, filament, spool)

    @mcp.tool(name="patuner_results")
    @graceful
    def patuner_results_tool(hours: float = 24, apply: bool = False, filament: str | None = None) -> dict:
        """Results of PrusaPATuner (CNC Kitchen's load cell tool, must run on this PC): pressure advance and max
        flow from its newest saved runs (not older than hours), without a test print. Read only: SliceMate never
        starts or stops a measurement there. Several runs at one temperature: pressure advance = mean, max flow =
        the median. Without apply only the values: show them, with any warning. apply=true (after the user's OK)
        stores them in the calibration session (default: the last used one, or filament) as results of
        pressure_advance and max_flow; later results that no longer fit are listed in outdated. PATuner not
        running = clear error: ask the user to start it."""
        return patuner_results(hours, filament, apply)

    @mcp.tool(name="calibration_report")
    @graceful
    def calibration_report_tool(filament: str | None = None) -> dict:
        """One-page report of a filament calibration (default: the last used session) as Markdown: values before /
        after, every test with status, result and source, all readings. The file is kept in calibration/reports/
        under a new name; 'markdown' is its text, show it to the user or give the file path."""
        return calibration_report(filament)

    @mcp.tool(name="series_plan")
    @graceful
    def series_plan_tool(pieces: int, file: str | None = None, per_plate: int | None = None, minutes: float | None = None,
                         grams: float | None = None, start: str = "now", deadline: str | None = None, done: int = 0,
                         change_min: float = 10, heatup_min: float = 5, sleep_from: str | None = None,
                         sleep_to: str | None = None, after_current: bool = False, spool: str | None = None) -> dict:
        """Plan a series: plates needed, start and end times, filament, deadline in time or not (then: which
        print time per plate would be needed). Print time, weight and pieces per plate come from the G-code
        (default newest export: name the file to the user, it may be another model) unless given. Times: 'HH:MM', 'tomorrow HH:MM', 'YYYY-MM-DD HH:MM', 'now'.
        sleep_from / sleep_to: no plate starts then, a running one goes on. after_current=true waits for the
        running print; count the pieces on that plate in done. done = pieces already finished. Checks the loaded spool if one is tracked. Read only."""
        return series_plan(pieces, file, per_plate, minutes, grams, start, deadline, done, change_min, heatup_min,
                           sleep_from, sleep_to, after_current, spool)

    @mcp.tool(name="printability_check")
    @graceful
    def printability_check_tool(file: str | None = None, nozzle: float | None = None, step: float | None = None) -> dict:
        """Thin walls and small features before slicing (read only, pure Python on the mesh): walls
        thinner than the nozzle (high: may be dropped) or than 2 x nozzle (medium: one line per side,
        weak), small islands; each with Z range, place (centre / box in mm) and area. file = .stl /
        .3mf, default the open project's SAVED .3mf; nozzle from its config; step = cut distance
        (default height / 50). Look at a finding after slicing with gcode_layer_image(z=...).
        Each object also has 'stand': how far it can tilt before it falls (lean_deg), with a severity
        and advice for tall, narrow or overhanging parts (geometry only)."""
        return printability(file, nozzle, step)

    @mcp.tool()
    @graceful
    def orientation_suggest(index: int = 0, apply: bool = False, confirm: bool = False) -> dict:
        """Rank orientations of an object (current, 6 faces down, largest flat face down) by
        estimated support volume, height and bed contact. apply=true + confirm=true rotates the
        selected object in PrusaSlicer to the best one (single-object plates; ask the user first)."""
        return Slicer().orientation_suggest(index, apply, confirm)

    @mcp.tool()
    @graceful
    def object_transform(index: int | None = None, position: dict[str, float] | None = None,
                         scale: float | dict[str, float] | None = None, size: dict[str, float] | None = None,
                         confirm: bool = False) -> dict:
        """Move, scale or resize an object on the plate via PrusaSlicer's Object manipulation fields.
        index = object (0-based, as in plater_objects; None = the selected one). position = {"x": mm,
        "y": mm} (object centre; Z is never set), scale = percent (one number = uniform, or
        {"x": 120}), size = {"x": mm, ...} (with PrusaSlicer's uniform lock on, the other axes follow).
        Without confirm=true it only shows current and planned values: ask the user first. Every axis
        is read back. Undo: Edit > Undo in PrusaSlicer."""
        return Slicer().object_transform(index, position, scale, size, confirm)

    @mcp.tool()
    @graceful
    def plater_objects() -> dict:
        """Read only: objects on the plate (object list rows via OCR, with level: object or
        part / modifier / painted region), plus position, rotation, scale, size, volume, facets and
        mesh errors of the currently selected object."""
        return Slicer().plater_objects()

    @mcp.tool()
    @graceful
    def recipe_list() -> dict:
        """List saved recipes (named sets of setting values) with description and values."""
        return {"recipes": Slicer.recipe_list()}

    @mcp.tool()
    @graceful
    def recipe_save(name: str, settings: dict[str, str] | None = None, description: str = "",
                    from_snapshot: str | None = None) -> dict:
        """Save a recipe: either explicit settings {key: value} (GUI notation), or
        from_snapshot=<snapshot name> to store everything changed since that snapshot."""
        if from_snapshot:
            return Slicer().recipe_from_snapshot(name, from_snapshot, description)
        if not settings:
            return {"ok": False, "error": "give settings or from_snapshot"}
        return Slicer.recipe_save(name, settings, description)

    @mcp.tool()
    @graceful
    def recipe_apply(name: str, dry_run: bool = True, ignore_warnings: bool = False) -> dict:
        """Apply a recipe to the open project as a dependency-aware batch. Default dry_run=True
        shows the plan and current values first; show it to the user, then call with
        dry_run=false. Dialog warnings stop the batch before anything is written."""
        return Slicer().recipe_apply(name, dry_run, ignore_warnings)

    @mcp.tool()
    @graceful
    def gui_mode(mode: str | None = None) -> dict:
        """Read or set PrusaSlicer's GUI mode: beginner, normal or expert (only changes which fields
        are visible, not the project). get/set_setting switch up automatically when a setting is
        hidden and switch back afterwards."""
        s = Slicer()
        before = s.current_mode()
        if mode:
            s.set_mode(mode)
        return {"ok": True, "before": before, "mode": s.current_mode()}

    @mcp.tool()
    @graceful
    def preset_changes(tabs: list[str] | None = None, include_system: bool = False) -> dict:
        """What differs from the saved presets: for print / filament / printer (or the given tabs),
        every setting whose value differs from the preset as last saved (PrusaSlicer's orange back
        arrow), with page and current value. include_system=True also lists values that differ
        only from the Prusa system preset. Read only; the user's view is restored."""
        return Slicer().preset_changes(tabs, include_system)

    @mcp.tool()
    @graceful
    def slice_and_report(wait_s: int = 300) -> dict:
        """Slice the plate in PrusaSlicer (same as 'Slice now') and return the results:
        filament_m, filament_mm3, filament_g (computed from density if not shown), cost,
        time {normal, stealth} with text and seconds. Does not change or save the project."""
        return Slicer().slice(wait_s)

    @mcp.tool()
    @graceful
    def read_slice_info() -> dict:
        """Read the current 'Sliced Info' without slicing. sliced=false if there is no valid slice
        (e.g. a setting was changed since): then use slice_and_report."""
        return Slicer().slice_info()

    @mcp.tool()
    @graceful
    def reset_setting(key: str, tab: str | None = None, dry_run: bool = False) -> dict:
        """Put ONE setting back to the value of the preset as last saved, with PrusaSlicer's own
        orange back arrow left of the field (live in the open project; the preset file is not
        touched). Reports before / after / ok; 'already equals the saved preset' when there is
        nothing to reset. dry_run=True only reports whether it differs. Greyed-out and G-code
        fields are refused; a PrusaSlicer dialog stops it. Use preset_changes to list candidates."""
        return Slicer().reset(key, tab, dry_run)

    @mcp.tool()
    @graceful
    def snapshot_save(name: str, note: str = "", full: bool = False) -> dict:
        """Save ALL current setting values and presets of the open project as a named snapshot
        (the user's view is restored). Pages that equal the saved preset come from the preset page
        cache, so it takes seconds once the cache is filled (first run 30-45 s). full=true reads
        every page live. Use before a tuning session."""
        return Slicer().snapshot_save(name, note, full)

    @mcp.tool()
    @graceful
    def snapshot_list() -> dict:
        """List saved snapshots (name, created, project, presets, note). No PrusaSlicer needed."""
        return {"snapshots": Slicer.snapshot_list()}

    @mcp.tool()
    @graceful
    def snapshot_diff(name: str, other: str | None = None) -> dict:
        """Differences between snapshot 'name' and the live project (other omitted, ~30-45 s)
        or another snapshot: changed values (old/new, tab, page) and preset changes."""
        return Slicer(gui=other is None).snapshot_diff(name, other)

    @mcp.tool()
    @graceful
    def snapshot_restore(name: str, dry_run: bool = False) -> dict:
        """Undo: write the snapshot's values back where the live project differs, in dependency
        order, each verified. Show the user snapshot_diff first. Presets are not switched; a
        different preset is reported. Multi-line fields are listed as skipped."""
        return Slicer().snapshot_restore(name, dry_run)

    return mcp


# =============================================================================================
# Command line (for tests without the Claude app)
# =============================================================================================
# cli() exposes the same functions for a terminal: 'uv run slicemate_mcp.py --cli <command> ...'.
# It is the quickest way to try a change without restarting the Claude app, and the tests use the
# same functions. Arguments are 'key=value' pairs or plain words; numbers may use a decimal comma
# (to_float). Results are printed as JSON. Risky commands need --confirm, but no one-time code:
# a person at the terminal is present by definition.
def cli(args):
    """Command line front end with the same functions as the tools (see USAGE); prints JSON."""
    dry = "--dry-run" in args
    confirm = "--confirm" in args
    # Flags are removed from the positional arguments; the commands check them in sys.argv.
    args = [a for a in args if a not in ("--dry-run", "--confirm", "--system", "--start", "--save", "--write", "--apply",
                                         "--full")]
    cmd = args[0] if args else "status"
    try:
        with GUI_LOCK:
            # Printer and file commands first: they need no PrusaSlicer window.
            if cmd == "printer":
                try:
                    r = link_status()
                except Exception as e:
                    r = {"ok": False, "error": str(e)}
            elif cmd == "wait":  # wait [change|finished] [timeout_s]
                try:
                    r = link_wait(args[1] if len(args) > 1 else "change", int(args[2]) if len(args) > 2 else 600)
                except Exception as e:
                    r = {"ok": False, "error": str(e)}
            elif cmd in ("pfiles", "upload", "control"):  # printer files / upload [file] [--start] / control <action> [file]
                try:
                    if cmd == "pfiles":
                        r = link_files(args[1] if len(args) > 1 else "")
                    elif cmd == "upload":
                        # trusted: a person typed this in a terminal, so no one-time code (switch + --confirm stay).
                        # background=False: the CLI waits for the whole transfer (no bridge time limit).
                        r = link_upload(args[1] if len(args) > 1 else None, "--start" in sys.argv, confirm,
                                        trusted=True, background=False,
                                        override_preflight="--override-preflight" in sys.argv)
                    else:
                        r = link_control(args[1], args[2] if len(args) > 2 else None, confirm, trusted=True)
                except Exception as e:
                    r = {"ok": False, "error": str(e)}
            elif cmd == "start":  # start [wait_s]: start PrusaSlicer (empty) if it is not running
                r = start_prusaslicer(int(args[1]) if len(args) > 1 else 90)
            elif cmd == "cam":  # cam [max_width]: camera snapshot to screenshots/camera.png
                try:
                    r = camera_snapshot(int(args[1]) if len(args) > 1 else 1280)[1]
                except Exception as e:
                    r = {"ok": False, "error": mask_url(str(e))}
            elif cmd == "preflight":  # preflight [file]: checks before printing (read only)
                r = preflight(args[1] if len(args) > 1 else None)
            elif cmd == "printables":  # printables <words> [order=popular] [limit=10] [free]
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                words = [a for a in args[1:] if "=" not in a and a != "free"]
                r = printables_search(" ".join(words), int(kv.get("limit", 10)), kv.get("order", "best_match"), "free" in args[1:])
            elif cmd == "pmodel":  # pmodel <id|link>
                r = printables_model(args[1])
            elif cmd == "pdownload":  # pdownload <id|link> [file names ...] [--confirm]
                r = printables_download(args[1], [a for a in args[2:] if a != "--confirm"] or None, "--confirm" in sys.argv)
            elif cmd == "plate":  # plate a.stl[:copies] b.stl[:copies] [config=..] [export=gcode] [key=value]
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                ms = [{"file": a.rsplit(":", 1)[0], "copies": int(a.rsplit(":", 1)[1])}
                      if re.search(r":\d+$", a) else a for a in args[1:] if "=" not in a]
                special = {k: kv.pop(k) for k in ("config", "export", "spacing", "name") if k in kv}
                r = plate_build(ms, special.get("config"), kv or None, to_float(special.get("spacing", 6), "spacing"),
                                special.get("name"), special.get("export", "3mf"), wait_s=3600)
            elif cmd == "slicefile":  # slicefile <model> [config] [key=value ...]: headless CLI slice
                ov = dict(a.split("=", 1) for a in args[2:] if "=" in a)
                conf = next((a for a in args[2:] if "=" not in a), None)
                r = slice_file(args[1], conf, ov or None, wait_s=3600)
            elif cmd == "layer":  # layer [n] [z=12.4] [file=..] [width=1000]: PNG of one layer from the G-code
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                num = next((a for a in args[1:] if a.isdigit()), None)
                r = layer_image(kv.get("file"), int(num) if num else None,
                                to_float(kv["z"], "z") if "z" in kv else None, int(kv.get("width", 1000)))[1]
            elif cmd == "cost":  # cost [file.gcode] [power_w=90] [price_kwh=0.339]
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                r = print_cost(next((a for a in args[1:] if "=" not in a), None),
                               to_float(kv["power_w"], "power_w") if "power_w" in kv else None,
                               to_float(kv["price_kwh"], "price_kwh") if "price_kwh" in kv else None)
            elif cmd == "ranges":  # ranges <min_z>-<max_z> key=value ... [object=0] [source=x.3mf] [--slice]
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a and not a.startswith(("object=", "source=")))
                sp = dict(a.split("=", 1) for a in args[1:] if a.startswith(("object=", "source=")))
                lo, hi = args[1].split("-", 1)
                r = layer_ranges_project([{"min_z": lo, "max_z": hi, "settings": kv}], None, int(sp.get("object", 0)),
                                         sp.get("source"), None, "--slice" in args)
            elif cmd == "edit":  # edit '{"paint": [...], "settings": {...}}' [source=x.3mf] [--slice]
                sp = dict(a.split("=", 1) for a in args[2:] if "=" in a)
                r = project_edit(**json.loads(args[1]), source=sp.get("source"), slice="--slice" in args)
            elif cmd == "cut":  # cut [file] axis=x parts=2 | positions=50,120 [pins=2] [--plate]
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                r = model_cut(next((a for a in args[1:] if "=" not in a and not a.startswith("--")), None), kv.get("axis", "z"),
                              kv["positions"].split(",") if "positions" in kv else None,
                              int(kv["parts"]) if "parts" in kv else None, int(kv.get("object", 0)), int(kv.get("pins", 0)),
                              kv.get("pin_diameter", 3.0), kv.get("pin_depth", 5.0), "--plate" in args, kv.get("config"))
            elif cmd == "split":  # split [file] [object=0] [--plate]
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                r = model_split(next((a for a in args[1:] if "=" not in a and not a.startswith("--")), None),
                                int(kv.get("object", 0)), "--plate" in args, kv.get("config"))
            elif cmd == "spool":  # spool list | save name="x" loaded=on ... | check [prints=3] | use [prints=1]
                kv = dict(a.split("=", 1) for a in args[2:] if "=" in a)
                for k in ("loaded", "archived"):
                    if k in kv:
                        kv[k] = truthy(kv[k])
                r = {"list": spool_list, "save": spool_save, "check": spool_check, "use": spool_use}[args[1]](**kv)
            elif cmd == "newfilament":  # newfilament "name" "base preset" key=value ... [--confirm]
                r = filament_preset_create(args[1], args[2], dict(a.split("=", 1) for a in args[3:] if "=" in a), None,
                                           "--confirm" in args)
            elif cmd == "calib":  # calib max_flow [start=15 end=35 step=2.5 temperature=225] | calib read [z=31] [tile=5]
                kv = dict(a.split("=", 1) for a in args[2:] if "=" in a)
                for k in ("speeds", "flows", "values"):  # calib read values=139.95,20.12,...
                    if k in kv:
                        kv[k] = kv[k].split(",")
                if args[1] == "cycle":  # calib cycle start level=quick | calib cycle build | calib cycle
                    r = calibration_cycle(args[2] if len(args) > 2 and "=" not in args[2] else "status", **kv)
                elif args[1] == "result":  # calib result z=31 [file=calibration\\first_layer_x.gcode]
                    r = calibration_result(**kv)
                elif args[1] == "finish":  # calib finish [name="..."] [--confirm]
                    r = calibration_finish(confirm="--confirm" in args, **kv)
                elif args[1] == "preset":  # calib preset "Maker PLA White" "Generic PLA @COREONE HF0.6" nozzle_min=200 nozzle_max=230 [vendor=..] [colour=..] [--confirm]
                    kv = dict(a.split("=", 1) for a in args[4:] if "=" in a)
                    top = {k: kv.pop(k) for k in ("vendor", "colour", "source") if k in kv}
                    r = calibration_preset(args[2], args[3], kv or None, confirm="--confirm" in args, **top)
                elif args[1] == "report":  # calib report [filament=...]
                    r = calibration_report(**kv)
                elif args[1] == "patuner":  # calib patuner [hours=24] [filament=...] [--apply]
                    r = patuner_results(to_float(kv.pop("hours", 24), "hours"), apply="--apply" in sys.argv, **kv)
                else:
                    r = calibration_read(**kv) if args[1] == "read" else calibration_build(args[1], **kv)
            elif cmd == "series":  # series 14 deadline=15:00 sleep_from=00:30 sleep_to=07:00 done=2 [--after]
                kv = dict(a.split("=", 1) for a in args[2:] if "=" in a)
                r = series_plan(args[1], after_current="--after" in args, **kv)
            elif cmd == "open":  # open slices/x.3mf [--confirm] | open windows
                r = select_window() if args[1] == "windows" else project_open(args[1], "--confirm" in args)
            elif cmd == "model":  # model [file.3mf|.stl] [view=iso] [object=0] [width=800]: PNG without the GUI
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                r = model_image(next((a for a in args[1:] if "=" not in a), None), kv.get("view", "iso"),
                                int(kv["object"]) if "object" in kv else None, int(kv.get("width", 800)))[1]
            elif cmd == "insights":  # insights [filament words] [printer=...]: what the saved print ratings show
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                r = feedback_insights(" ".join(a for a in args[1:] if "=" not in a) or None, kv.get("printer"))
            elif cmd == "fill":  # fill part.stl [config=..] [spacing=6] [max=20] [--count] [key=value]: copies per plate
                kv = dict(a.split("=", 1) for a in args[2:] if "=" in a)
                special = {k: kv.pop(k) for k in ("config", "spacing", "max") if k in kv}
                r = plate_fill(args[1], special.get("config"), kv or None, to_float(special.get("spacing", 6), "spacing"),
                               int(special["max"]) if "max" in special else None, "--count" not in args, 3600)
            elif cmd == "printability":  # printability [file.stl|.3mf] [nozzle=0.4] [step=0.5]
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                r = printability(next((a for a in args[1:] if "=" not in a), None),
                                 to_float(kv["nozzle"], "nozzle") if "nozzle" in kv else None,
                                 to_float(kv["step"], "step") if "step" in kv else None)
            elif cmd == "verify":  # verify [file.gcode] key=value ...: are these settings in the G-code?
                ov = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                r = gcode_verify(next((a for a in args[1:] if "=" not in a), None), ov)
            elif cmd == "filaments":  # filaments [words] [material=PLA] [vendor=x] [variant="COREONE HF0.4"]
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                r = filament_search(" ".join(a for a in args[1:] if "=" not in a) or None, kv.get("material"),
                                    kv.get("vendor"), kv.get("variant"), int(kv.get("limit", 20)))
            elif cmd == "recommend":  # recommend <purpose words> [material=ASA] [variant="COREONE HF0.4"] [--no-live]
                kv = dict(a.split("=", 1) for a in args[1:] if "=" in a)
                words = " ".join(a for a in args[1:] if "=" not in a and not a.startswith("--"))
                r = profile_recommend(words, kv.get("material"), kv.get("variant"), "--no-live" not in args, kv.get("level"), kv.get("load"))
            elif cmd == "inspect":  # inspect [file]: metadata of a .gcode / .3mf (newest export by default)
                r = inspect_print_file(args[1] if len(args) > 1 else None)
            elif cmd == "ini":  # ini <name> [base] [key=value ...]: write profiles/<name>.ini (validated)
                ov = dict(a.split("=", 1) for a in args[2:] if "=" in a)
                base = next((a for a in args[2:] if "=" not in a), None)
                r = ini_profile(args[1], base, ov or None)
            elif cmd == "diagnose":  # diagnose [defect words] [--no-live]: print defect diagnosis
                words = [a for a in args[1:] if a != "--no-live"]
                r = diagnose_print(" ".join(words) or None, "--no-live" not in sys.argv)
            elif cmd == "risk":  # risk [file] [max_flow]: G-code risk report (newest export by default)
                try:
                    r = gcode_risk_report(args[1] if len(args) > 1 else latest_gcode(),
                                          to_float(args[2], "max_flow") if len(args) > 2 else None)
                except Exception as e:
                    r = {"ok": False, "error": str(e)}
            elif cmd == "metrics":  # metrics [file]: toolpath metrics (newest export by default)
                try:
                    r = gcode_toolpath_metrics(args[1] if len(args) > 1 else latest_gcode())
                except Exception as e:
                    r = {"ok": False, "error": str(e)}
            elif cmd == "pp":  # pp <file> '<actions json>'
                try:
                    r = gcode_postprocess(args[1], json.loads(args[2]))
                except Exception as e:
                    r = {"ok": False, "error": str(e)}
            elif cmd == "explain":
                k, e = manual_entry(args[1])
                r = {"key": k, **e} if e else {"error": "unknown", "did_you_mean": suggest_keys(args[1])}
            elif cmd == "search":
                r = search_manual(" ".join(args[1:]))
            else:
                # Read-only commands do not restore a minimized PrusaSlicer window.
                s = Slicer(gui=cmd not in ("where", "menu", "snaps", "recipes"))
                if cmd == "status":
                    r = s.status()
                elif cmd == "pages":
                    s.switch_tab(args[1] if len(args) > 1 else "print")
                    r = [n for _, n in s.pages()]
                elif cmd == "page":
                    r = s.page_settings(args[1], args[2] if len(args) > 2 else None)
                elif cmd == "get":
                    r = s.get(args[1], args[2] if len(args) > 2 else None)
                elif cmd == "set":
                    r = s.set(args[1], args[2], args[3] if len(args) > 3 else None, dry)
                elif cmd == "reset":  # reset <key> [tab] [--dry-run]: back to the saved preset value
                    r = s.reset(args[1], args[2] if len(args) > 2 else None, dry)
                elif cmd == "menu":
                    r = s.menu_items()
                elif cmd == "run":
                    r = s.run_menu(args[1], confirm)
                elif cmd == "index":
                    r = s.build_index()
                elif cmd == "where":
                    r = s.where(args[1])
                elif cmd == "show":
                    r = s.show(args[1], seconds=float(args[2]) if len(args) > 2 else 5, switch_mode=confirm)
                    print(json.dumps(r, indent=2, ensure_ascii=False), flush=True)
                    if hasattr(s, "frame"):
                        s.frame.thread.join()  # the frame lives in this process
                    return
                elif cmd == "presets":
                    r = s.list_presets(args[1] if len(args) > 1 else "filament")
                elif cmd == "preset":
                    r = s.select_preset(args[1], args[2], dry)
                elif cmd == "compare":  # compare '{"a": {"perimeters": "3"}, "b": {...}}'
                    r = s.compare_variants(json.loads(args[1]))
                elif cmd == "shot":  # shot [3d|preview|window|current]
                    r = s.screenshot(args[1] if len(args) > 1 else "current")[1]
                elif cmd == "backup":  # backup [--save --confirm]
                    r = s.project_backup("--save" in sys.argv, confirm)
                elif cmd == "check":  # check [--write]
                    r = s.self_check("--write" in sys.argv)
                elif cmd == "feedback":  # feedback <rating> [notes]
                    r = s.feedback_save(int(args[1]), " ".join(args[2:]))
                elif cmd == "objlive":  # objlive [index]
                    r = s.object_overrides_live(int(args[1]) if len(args) > 1 else None)
                elif cmd == "objset":  # objset <index> <key> <value> [--dry-run]
                    r = s.object_setting_set(int(args[1]), args[2], args[3], dry)
                elif cmd == "objremove":  # objremove <index> <key> [--confirm]
                    r = s.object_setting_remove(int(args[1]), args[2], confirm)
                elif cmd == "objsettings":  # objsettings [file.3mf]
                    r = object_settings_3mf(args[1]) if len(args) > 1 else object_settings_3mf(s.project_path())
                elif cmd == "mesh":
                    r = s.mesh_analysis()
                elif cmd == "orient":  # orient [index] [--apply --confirm]
                    r = s.orientation_suggest(int(args[1]) if len(args) > 1 else 0, "--apply" in sys.argv, confirm)
                elif cmd == "transform":  # transform '<json {"position":..,"scale":..,"size":..,"index":..}>' [--confirm]
                    t = json.loads(args[1])
                    r = s.object_transform(t.get("index"), t.get("position"), t.get("scale"), t.get("size"), confirm)
                elif cmd == "objects":
                    r = s.plater_objects()
                elif cmd == "recipes":
                    r = Slicer.recipe_list()
                elif cmd == "recipe":  # recipe <name> [--dry-run]
                    r = s.recipe_apply(args[1], dry_run=dry)
                elif cmd == "mode":
                    r = {"before": s.current_mode(), "mode": s.set_mode(args[1]) if len(args) > 1 else s.current_mode()}
                elif cmd == "changes":
                    r = s.preset_changes(args[1:] or None, "--system" in sys.argv)
                elif cmd == "slice":
                    r = s.slice()
                elif cmd == "sliceinfo":
                    r = s.slice_info()
                elif cmd == "snap":  # snap <name> [note] [--full]
                    r = s.snapshot_save(args[1], " ".join(args[2:]), "--full" in sys.argv)
                elif cmd == "snaps":
                    r = s.snapshot_list()
                elif cmd == "diff":
                    r = s.snapshot_diff(args[1], args[2] if len(args) > 2 else None)
                elif cmd == "restore":
                    r = s.snapshot_restore(args[1], dry)
                elif cmd == "batch":  # batch key=value key=value [--dry-run]
                    r = s.apply_batch(dict(a.split("=", 1) for a in args[1:]), dry_run=dry)
                else:
                    r = {"error": f"unknown command {cmd}"}
    except NotRunning:
        r = NOT_RUNNING
    except (KeyError, ValueError, RuntimeError) as e:
        r = {"ok": False, "error": str(e).strip("\"'")}
    # ASCII output: the Windows console code page cannot print every character.
    print(json.dumps(r, indent=2, ensure_ascii=True))


# Entry point: --version, --cli <command ...> for tests, otherwise the MCP server on stdio.
if __name__ == "__main__":
    if "--version" in sys.argv:
        print(f"SliceMate-mcp v{VERSION}")
    elif "--cli" in sys.argv:
        cli(sys.argv[sys.argv.index("--cli") + 1:])
    else:
        build_server().run()
